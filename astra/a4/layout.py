"""Geometry checks for the single-sheet Astra A4 design saved by KiCad 10."""
from collections import Counter, defaultdict
from heapq import heappop, heappush
from math import cos, dist, hypot, radians, sin
import re

# These are local layout targets, in mm. Each path must use front copper only.
# Endpoints are pad centers. The graph deliberately requires explicit vertices.
PATHS = [
    ('U2.5', 'R19.1', 3.0), ('R19.2', 'U4.6', 13.0), ('R19.2', 'R11.1', 6.0),
    ('U8.1', 'C15.1', 2.25), ('U8.5', 'C13.1', 2.1),
    ('U8.4', 'C17.1', 2.4), ('U8.1', 'U8.3', 4.0),
    ('C12.1', 'L2.1', 2.2), ('L2.2', 'R20.1', 1.9), ('R20.2', 'C15.1', 2.3),
    ('R21.2', 'C7.1', 1.8),
    ('U7.3', 'R15.2', 2.1), ('U7.1', 'L1.2', 2.5), ('U7.1', 'D1.2', 2.5),
    ('D1.1', 'C12.1', 1.9), ('J1.1', 'C1.1', 2.1), ('J1.5', 'C2.1', 2.9),
    ('J1.14', 'U1.3', 3.9), ('U1.5', 'C3.1', 2.1), ('U1.1', 'R1.1', 2),
    ('R1.2', 'U2.3', 2), ('U2.3', 'C4.1', 2), ('U2.1', 'C5.1', 1.6),
    ('U2.1', 'C6.1', 3.2), ('U2.1', 'C16.1', 5.2), ('R18.2', 'C16.1', 2.1),
    ('U3.14', 'C7.1', 2.8), ('U4.8', 'C8.1', 1.7), ('U9.7', 'C14.1', 2.5)
]


def blocks(board, kind):
    return re.findall(r'\n\t\(' + kind + r'\b.*?\n\t\)', board, re.S)


def numbers(item, key):
    return tuple(map(float, re.search(r'\(' + key + r' ([-.0-9 ]+)\)', item)[1].split()))


def name(item, key):
    return re.search(r'\(' + key + r' "/?([^"]*)"', item)[1]


def ground_planes(board):
    """Return the two filled GND polygons, including KiCad's retraced hole edges."""
    zones = blocks(board, 'zone')
    expected = {('In1.Cu', 'GND'), ('In2.Cu', 'GND'), ('In2.Cu', 'AV5'), ('In2.Cu', 'VSW')}
    assert len(zones) == len(expected)
    assert {(name(z, 'layer'), name(z, 'net')) for z in zones} == expected
    planes = {}
    for z in zones:
        assert z.count('(filled_polygon') == 1 and '(island_removal_mode 0)' in z
        if name(z, 'net') == 'GND':
            assert numbers(z, 'min_thickness')[0] >= .36
            coords = re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', z.split('(filled_polygon')[1])
            pts = [(float(a), float(b)) for a, b in coords]
            planes[name(z, 'layer')] = list(zip(pts, pts[1:] + pts[:1]))
    return planes


def inside(edges, x, y):
    return sum(1 for (a, b), (c, d) in edges
               if (b > y) != (d > y) and x < a + (c-a)*(y-b)/(d-b)) % 2 == 1


def ground_ties(board):
    """Check copper around each 0.30 mm drill, inside the 0.60 mm via land."""
    planes = ground_planes(board)
    gnd = {numbers(v, 'at') for v in blocks(board, 'via') if name(v, 'net') == 'GND'}
    ends = {numbers(s, k) for s in blocks(board, 'segment') if name(s, 'net') == 'GND'
            for k in ('start', 'end')}
    ring = [(.23*cos(radians(a)), .23*sin(radians(a))) for a in range(0, 360, 30)]
    contacts = {layer: {(x, y) for x, y in gnd
                        if all(inside(poly, x+dx, y+dy) for dx, dy in ring)}
                for layer, poly in planes.items()}
    assert contacts['In1.Cu'] == gnd, 'Missing via connection to the main ground plane'
    ties = contacts['In2.Cu']
    dedicated = gnd - ends
    assert dedicated <= ties, ('unused via, missing In2 ground', dedicated - ties)
    return ties, dedicated


def point(x, y):
    return round(x, 5), round(y, 5)


def pads(board):
    for fp in blocks(board, 'footprint'):
        ref = name(fp, 'property "Reference"')
        x, y, *rot = numbers(fp, 'at')
        theta = radians(rot[0] if rot else 0)
        # Bottom-side pad local coordinates are already reflected in a saved board.
        for pad in re.findall(r'\n\t\t\(pad .*?\n\t\t\)', fp, re.S):
            u, v, *_ = numbers(pad, 'at')
            pos = point(x + u*cos(theta) + v*sin(theta), y - u*sin(theta) + v*cos(theta))
            yield ref+'.'+name(pad, 'pad'), (name(pad, 'net'), pos)


def length(graph, start, end):
    queue = [(0.0, start)]
    seen = set()
    while queue:
        mm, p = heappop(queue)
        if p == end:
            return mm
        if p not in seen:
            seen.add(p)
            for q in graph[p]:
                heappush(queue, (mm + dist(p, q), q))
    raise ValueError(f'No direct front track between {start} and {end}. Inspect vertices.')


def drill_clearance(board):
    """Minimum distance between via drills and SMT pad bounding boxes, even on one net."""
    vias = [(numbers(v, 'at'), numbers(v, 'drill')[0]/2) for v in blocks(board, 'via')]
    closest = (float('inf'), '')
    for fp in blocks(board, 'footprint'):
        ref = name(fp, 'property "Reference"')
        for pad in re.findall(r'\n\t\t\(pad .*?\n\t\t\)', fp, re.S):
            if ' smd ' not in pad:
                continue
            key = ref + '.' + name(pad, 'pad')
            # Repeated mechanical pad names need the individual centers.
            ox, oy, *rot = numbers(fp, 'at')
            theta = radians(rot[0] if rot else 0)
            u, v, *angle = numbers(pad, 'at')
            x = ox + u*cos(theta) + v*sin(theta)
            y = oy - u*sin(theta) + v*cos(theta)
            w, h = numbers(pad, 'size')
            assert not angle or angle[0] % 90 == 0
            if angle and angle[0] % 180:
                w, h = h, w
            for (a, b), radius in vias:
                gap = hypot(max(0, abs(a-x)-w/2), max(0, abs(b-y)-h/2)) - radius
                assert gap >= .20 - 1e-6, (key, a, b, gap)
                closest = min(closest, (gap, key))
    return closest


def check_layout(file, review):
    board = file.read_text()
    pin = dict(pads(board))
    # Mechanical keying checks, viewed from the front with USB down.
    for i in range(7):
        x = 122.62 - 2.54*i
        assert pin[f'J1.{1+i}'][1] == point(x, 91.01)
        assert pin[f'J1.{14-i}'][1] == point(x, 83.39)
    assert pin['J2.1'] == ('LED_K', (127.05, 104.35))
    assert pin['J2.2'] == ('VSW', (127.05, 106.85))
    assert pin['A1.1'] == ('EOS', (107.22, 112.37))
    assert pin['A1.14'] == ('VBUS', (122.46, 112.37))
    ties, dedicated = ground_ties(board)
    vias = Counter(name(v, 'net') for v in blocks(board, 'via'))
    sensitive = {'VIDEO', 'BUF', 'AIN', 'FB', 'SW', 'VA_ADC', 'SDATA', 'SDO5', 'BYP', 'LF', 'VLOGIC'}
    assert not sensitive.intersection(vias)
    assert vias['BOOST'] == vias['LDO_IN'] == 2
    gap, closest = drill_clearance(board)
    graph = defaultdict(lambda: defaultdict(set))
    for segment in blocks(board, 'segment'):
        layer, net = name(segment, 'layer'), name(segment, 'net')
        assert layer in ('F.Cu', 'B.Cu')
        if net in sensitive:
            assert layer == 'F.Cu', net
        if layer == 'F.Cu':
            a, b = point(*numbers(segment, "start")), point(*numbers(segment, "end"))
            graph[net][a].add(b)
            graph[net][b].add(a)
    report = ['Astra A4   |   Front copper paths between pad centers',
              f'In1 GND with {vias["GND"]} ground vias. In2 GND, AV5 and VSW. No inner tracks.',
              f'{len(ties)} vias join the ground layers, including {len(dedicated)} dedicated stitches.',
              f'Minimum via drill clearance to an SMT land envelope {gap:.3f} mm at {closest}.',
              'BOOST sense and the D2 return each use a rear trace. SW and FB stay on front copper.',
              'Layout targets are engineering checks. They do not predict noise or stability.',
              '', 'From      To        Net           mm    Limit (mm)']
    for src, dst, limit in PATHS:
        net, start = pin[src]
        assert pin[dst][0] == net
        mm = length(graph[net], start, pin[dst][1])
        assert mm <= limit, (src, dst, mm, limit)
        report.append(f'{src:10}{dst:10}{net:10}{mm:6.3f}    {limit:6.2f}')
    (review/'paths.txt').write_text('\n'.join(report)+'\n')
