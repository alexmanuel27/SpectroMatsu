"""Outer-layer topology, drill geometry, pad nets and catalog rotation checks for A4."""
import csv
from collections import Counter, defaultdict
from itertools import combinations
from math import ceil, cos, dist, hypot, radians, sin
from pathlib import Path
import re
from statistics import mean

from layout import blocks, ground_planes, ground_ties, inside, name, numbers, pads, point

ROOT = Path(__file__).resolve().parent
PLANES = {'AV5', 'VSW', 'GND'}
REAR_DIGITAL = {'CLK', 'CS5_N', 'CS_N', 'EOS', 'EOS5', 'LAMP', 'SCK', 'SCL', 'ST', 'ST5', 'TRG'}


def side(p, a, b):
    # KiCad coordinates are in mm. Round the cross product to suppress float noise.
    return round((p[0]-a[0])*(b[1]-a[1]) - (p[1]-a[1])*(b[0]-a[0]), 10)


def separation(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = ((p[0]-a[0])*dx + (p[1]-a[1])*dy)/(dx*dx + dy*dy)
    t = max(0, min(1, t))
    return dist(p, (a[0]+t*dx, a[1]+t*dy))


def intersection(a, b, c, d):
    """Allow a shared endpoint. Flag an interior T, a crossing or any overlap."""
    if {a, b} == {c, d}:
        return 'duplicate'
    if side(a, c, d)*side(b, c, d) < 0 and side(c, a, b)*side(d, a, b) < 0:
        return 'crossing'
    for p, u, v in ((a, c, d), (b, c, d), (c, a, b), (d, a, b)):
        if p not in (u, v) and separation(p, u, v) < 1e-6:
            return 'overlap' if side(a, c, d) == side(b, c, d) == 0 else 'unsplit junction'
    return None


def topology(net, edges, lands, vias, through):
    # Explicit vertices are required even at intentional T junctions. For the
    # projection check, both outer layers are considered in the same XY frame.
    layers = defaultdict(set)
    graph = defaultdict(set)
    for a, b, layer, width in edges:
        assert a != b and layer in ('F.Cu', 'B.Cu'), (net, a, b, layer)
        dx, dy = abs(b[0]-a[0]), abs(b[1]-a[1])
        assert min(dx, dy, abs(dx-dy)) < 1e-6 and width >= .15, (net, a, b)
        for p, q in ((a, b), (b, a)):
            layers[p].add(layer)
            graph[p].add(q)
    for (a, b, la, wa), (c, d, lb, wb) in combinations(edges, 2):
        issue = intersection(a, b, c, d)
        assert not issue, (net, issue, la, lb, a, b, c, d)
        if la != lb or {a, b} & {c, d}:
            continue
        # A short bend can make two consecutive corners part of one stroke.
        # Check non-neighboring copper too, so near-parallel duplicates fail.
        if any(graph[p] & {c, d} for p in (a, b)):
            continue
        gap = min(separation(a, c, d), separation(b, c, d),
                  separation(c, a, b), separation(d, a, b)) - (wa+wb)/2
        assert gap >= .25-1e-6, (net, 'nonadjacent copper', gap, a, b, c, d)
    assert vias <= set(graph), (net, 'unused via', vias-set(graph))
    for p, neighbors in graph.items():
        if len(layers[p]) > 1:
            assert p in vias | through, (net, 'unjoined layer change', p)
        if p in vias and net not in PLANES:
            assert len(layers[p]) == 2, (net, 'unused transition', p)
        if len(neighbors) == 1:
            assert p in lands or (net in PLANES and p in vias), (net, 'stub', p)
        if len(neighbors) == 2 and p not in lands | vias:
            a, b = neighbors
            assert side(p, a, b) != 0, (net, 'redundant vertex', p)
    # Plane connections are omitted here. Each surface tree must have useful
    # terminals. Multiple local returns into a common plane are intentional.
    remaining = set(graph)
    trees = 0
    while remaining:
        trees += 1
        visited = set()
        stack = [next(iter(remaining))]
        while stack:
            p = stack.pop()
            if p not in visited:
                visited.add(p)
                stack.extend(graph[p] - visited)
        assert sum(len(graph[p]) for p in visited) == 2*(len(visited)-1), (net, 'cycle')
        assert visited & lands, (net, 'no pads')
        if net in PLANES:
            assert visited & (vias | through), (net, 'no plane connection')
        remaining -= visited
    if net not in PLANES:
        assert trees == 1 and lands <= set(graph), (net, 'incomplete', lands-set(graph))
    else:
        assert lands <= set(graph) | through, (net, 'unrouted SMD')


def rear_references(board, edges, vias, ties):
    """Sample B.Cu logic centerlines against the saved In2 fill, allowing own antipads."""
    gnd = ground_planes(board)['In2.Cu']
    rear = {n: [(a, b) for a, b, layer, _ in group if layer == 'B.Cu']
            for n, group in edges.items() if any(e[2] == 'B.Cu' for e in group)}
    assert set(rear) == REAR_DIGITAL | {'BOOST', 'LDO_IN', 'V33'}
    header = {p: ref for ref, (_, p) in pads(board) if ref.startswith(('A1.', 'J1.'))}

    def clearance(p, q):
        # A1.1 is square. The remaining digital header pads are round.
        ref = header.get(q)
        if ref == 'A1.1':
            return hypot(*(max(0, abs(x-y)-.85) for x, y in zip(p, q))) <= .23
        radius = (.85 if ref.startswith('A1.') else .75) if ref else .30
        return dist(p, q) <= radius + .23  # 0.22 mm clearance plus polygon rounding

    rows = []
    for net in sorted(REAR_DIGITAL):
        endpoints = {p for pair in rear[net] for p in pair if p in vias[net] or p in header}
        assert len(endpoints) == 2, (net, endpoints)
        for a, b in rear[net]:
            steps = ceil(dist(a, b)/.025)
            for i in range(steps+1):
                p = tuple(u + (v-u)*i/steps for u, v in zip(a, b))
                if not any(clearance(p, q) for q in endpoints):
                    assert inside(gnd, *p), (net, 'gap in In2 reference', p)
        for p in sorted(endpoints):
            nearest = min(dist(p, q) for q in ties)
            assert nearest <= 2.6, (net, 'distant ground tie', p, nearest)
            rows.append(f'{net:10} {header.get(p, "via"):7} {p[0]:9.4f} {p[1]:9.4f} {nearest:9.3f}')
    return rows


def board_audit(board, pinout):
    assert not blocks(board, 'arc'), 'Extend the routing audit before using copper arcs'
    lands, through, vias = (defaultdict(set) for _ in range(3))
    edges = defaultdict(list)
    padlist = list(pads(board))
    counts = Counter(k for k, _ in padlist)
    expected = {f'{ref}.{i}': n for ref, seq in pinout.items()
                for i, n in enumerate(seq.split(), 1)}
    assert counts == Counter(expected.keys()) + Counter({'J3.MP': 2})
    expected['J3.MP'] = 'GND'
    for key, (n, p) in padlist:
        assert expected[key] == ('-' if n.startswith('unconnected-') else n), (key, n)
        lands[n].add(p)
    # Both J3 shell tabs have the same pad identifier. Keep both physical pads.
    patterns = dict(A1=(1.15, 14), J1=(.8, 14), J2=(1.1, 2))
    holes = []
    min_ring = float('inf')
    centers = dict(padlist)
    for fp in blocks(board, 'footprint'):
        ref = name(fp, 'property "Reference"')
        th = re.findall(r'\n\t\t\(pad "[^"]+" thru_hole .*?\n\t\t\)', fp, re.S)
        diameter, count = patterns.get(ref, (None, 0))
        assert len(th) == count, ref
        for pad in th:
            key = ref + '.' + name(pad, 'pad')
            n, p = centers[key]
            through[n].add(p)
            assert numbers(pad, 'drill') == (diameter,), key
            ring = (min(numbers(pad, 'size')) - diameter)/2
            assert ring >= .2, (key, ring)
            min_ring = min(min_ring, ring)
            holes.append((p, diameter))
    for via in blocks(board, 'via'):
        p = point(*numbers(via, 'at'))
        net = name(via, 'net')
        assert numbers(via, 'size') == (.6,) and numbers(via, 'drill') == (.3,)
        vias[net].add(p)
        holes.append((p, .3))
    gaps = defaultdict(list)
    for (p, x), (q, y) in combinations(holes, 2):
        kind = 'via-via' if max(x, y) == .3 else 'PTH-PTH' if min(x, y) > .3 else 'via-PTH'
        gaps[kind].append(dist(p, q) - (x+y)/2)
    for kind, floor in [('via-via', .2), ('PTH-PTH', .45), ('via-PTH', .25)]:
        assert min(gaps[kind]) >= floor-1e-6, kind
    for s in blocks(board, 'segment'):
        a, b = [point(*numbers(s, f)) for f in ('start', 'end')]
        edges[name(s, 'net')].append((a, b, name(s, 'layer'), numbers(s, 'width')[0]))
    assert set(edges) == {n for n in lands if not n.startswith('unconnected-')}
    assert set(vias) <= set(edges)
    ties, dedicated = ground_ties(board)
    returns = rear_references(board, edges, vias, ties)
    rows = []
    for net, group in sorted(edges.items()):
        routed = vias[net] - dedicated if net == 'GND' else vias[net]
        topology(net, group, lands[net], routed, through[net])
        length = sum(dist(a, b) for a, b, _, _ in group)
        rows.append(f'{net:12}{len(group):8}{len(vias[net]):7}{length:12.3f}')
    segments = blocks(board, 'segment')
    length = sum(dist(numbers(s, 'start'), numbers(s, 'end')) for s in segments)
    silk = blocks(board, 'gr_text')
    height = min(numbers(t, 'size')[0] for t in silk)
    stroke = min(numbers(t, 'thickness')[0] for t in silk)
    assert height >= 1.016 and stroke >= .15
    return [
        'Astra A4  /  Routing and fabrication checks',
        f'{len(pinout)} components, {len(padlist)} physical pads including both J3 shell tabs.',
        f'{len(edges)} routed nets, {len(segments)} segments, {len(holes)-30} vias, {length:.3f} mm of tracks.',
        'No same-net centerline crossings, overlaps, hidden junctions or duplicate tracks.',
        'Front and rear projections checked together. Layer changes use a via or PTH.',
        'No track cycles, dangling ends, unused vias or redundant collinear splits.',
        'Planes are excluded from the cycle check. Local parallel returns are intentional.',
        f'{len(ties)} ground vias join In1 to In2, including {len(dedicated)} dedicated stitching vias.',
        'Each of the four zones has a single filled polygon. Minimum GND fill setting 0.36 mm.',
        f'Minimum component annular ring {min_ring:.3f} mm. Via annular ring 0.150 mm.',
        f'Board text height at least {height:.2f} mm, stroke at least {stroke:.2f} mm.',
        'Nominal hole diameters in mm    A1 1.15    J1 0.80    J2 1.10',
        'Minimum nominal drill edge gaps in mm',
        *[f'  {k:10} {min(v):.3f}' for k, v in sorted(gaps.items())],
        '', 'Net         Segments   Vias   Length mm', *rows,
        '', 'Rear digital centerlines over In2 GND, sampled every 0.025 mm or less.',
        'Own via and header clearances excluded. BOOST sense, LDO_IN and V33 excluded.',
        'Nearest via joining both grounds, center to center. Local layout target 2.60 mm.',
        'Net        End          X mm      Y mm    Tie mm', *returns]


def centered(points):
    cx = mean(x for x, _ in points.values())
    cy = mean(y for _, y in points.values())
    return {k: (x-cx, y-cy) for k, (x, y) in points.items()}


def check_rotation(land, catalog, angle, reversible):
    # Catalog coordinates are in the fitted-side view with positive Y down.
    assert land.keys() == catalog.keys()
    def error(degrees):
        s, c = sin(radians(degrees)), cos(radians(degrees))
        return max(dist((x*c+y*s, y*c-x*s), land[k]) for k, (x, y) in catalog.items())
    errors = [error(angle + a) for a in (0, 90, 180, 270)]
    valid = min(errors[0], errors[2]) if reversible else errors[0]
    # Pad lengths and row spacing differ between IPC and supplier footprints.
    # This is an orientation check only, separate from solder joint tolerances.
    assert valid < .25 and abs(valid-min(errors)) < 1e-6, (angle, errors)


def audit_assembly(board, pinout, cpl, parts, review):
    report = board_audit(board, pinout)
    catalog = defaultdict(dict)
    with (ROOT/'catalog-pads.csv').open() as stream:
        for r in csv.DictReader(stream):
            catalog[r['Part']][r['Pin']] = float(r['X_mm']), float(r['Y_mm'])
    actual = dict(pads(board))
    report.extend(['', 'Fitted-side orientations checked against catalog pad numbering.',
                   'R, C and L may rotate by 180 degrees. A1 is fitted by hand.',
                   'Ref    Part        Side     CPL degrees'])
    assert {r[0] for r in cpl} == set(pinout)-{'A1'}
    for ref, x, y, angle, side_name in sorted(cpl):
        code = parts[ref]['URL'].split('/')[-1]
        rear = ref in ('J1', 'J2')
        assert side_name == ('Bottom' if rear else 'Top')
        land = {k.split('.')[1]: (-u if rear else u, v) for k, (_, (u, v)) in actual.items()
                if k.startswith(ref+'.') and not k.endswith('.MP')}
        check_rotation(centered(land), catalog[code], angle, ref[0] in 'RCL')
        report.append(f'{ref:7}{code:12}{side_name:9}{angle:4}')
    (review/'routing.txt').write_text('\n'.join(report)+'\n')


def check_drills(board, drill):
    """Match the Excellon tool and actual coordinate for every via and component hole."""
    origin = numbers(board, 'aux_axis_origin')
    def key(pos, diameter):
        return round(pos[0] - origin[0], 3), round(origin[1] - pos[1], 3), diameter
    expected = Counter(key(numbers(v, 'at'), numbers(v, 'drill')[0]) for v in blocks(board, 'via'))
    for pad, (_, pos) in pads(board):
        drill_mm = {'A1': 1.15, 'J1': .8, 'J2': 1.1}.get(pad.split('.')[0])
        if drill_mm:
            expected[key(pos, drill_mm)] += 1
    assert 'METRIC' in drill
    tools = {}
    actual = Counter()
    for line in drill.splitlines():
        if line.startswith('T') and 'C' in line:
            tool, diameter = line.split('C')
            tools[tool] = float(diameter)
        elif line.startswith('T'):
            active = tools[line]
        elif line.startswith('X'):
            x, y = line[1:].split('Y')
            actual[float(x), float(y), active] += 1
    assert expected == actual, (expected-actual, actual-expected)
