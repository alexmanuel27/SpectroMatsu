"""Check corrected SpectroMatsu connections and socket. Design: Ing. Alex M. Rivera."""
from pathlib import Path
import json
import math
import heapq
from collections import defaultdict
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

folder = Path(__file__).resolve().parent
stem = folder / 'sensorboard_spectrometer_rev0'
cli = shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'


def parse(text):
    tokens = iter(re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text))

    def item(token):
        if token != '(':
            return json.loads(token) if token.startswith('"') else token
        values = []
        for token in tokens:
            if token == ')':
                return values
            values.append(item(token))
        raise ValueError('Unclosed KiCad expression')

    result = item(next(tokens))
    assert next(tokens, None) is None
    return result


def fields(node, key):
    return [v for v in node if isinstance(v, list) and v and v[0] == key]


def field(node, key):
    return next(iter(fields(node, key)), None)


with tempfile.TemporaryDirectory() as work:
    work = Path(work)
    commands = [
        ['sch', 'erc', '--format', 'json', '-o', str(work / 'erc.json'), str(stem.with_suffix('.kicad_sch'))],
        ['sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(work / 'nets.xml'), str(stem.with_suffix('.kicad_sch'))],
        ['pcb', 'drc', '--schematic-parity', '--format', 'json', '-o', str(work / 'drc.json'), str(stem.with_suffix('.kicad_pcb'))],
    ]
    for args in commands:
        result = subprocess.run([cli, *args], capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
    erc = json.loads((work / 'erc.json').read_text())
    violations = [v for sheet in erc['sheets'] for v in sheet['violations']]
    assert not violations, violations
    drc = json.loads((work / 'drc.json').read_text())
    for key in ['violations', 'unconnected_items', 'schematic_parity']:
        assert not drc[key], (key, drc[key])
    tree = ET.parse(work / 'nets.xml')
    nets = {(p.get('ref'), p.get('pin')): n.get('name')
            for n in tree.findall('./nets/net') for p in n.findall('node')}

    def net(ref, pin):
        return nets[(ref, str(pin))]

    def joined(*pins):
        assert len({net(*p) for p in pins}) == 1, pins

    assert net('U2', 1) == net('U2', 3) == net('U10', 8) == 'V_SPEC'
    assert net('U2', 2) == net('U2', 5) == 'GND'
    assert net('U2', 8).startswith('unconnected-')
    joined(('U2', 10), ('U5', 1))
    joined(('U5', 3), ('U5', 4), ('U10', 4))
    joined(('U2', 7), ('U1', 15))
    assert net('U1', 10) == net('U13', 2) == net('R17', 2) == 'SHIFT_EN'
    assert net('U13', 1) == 'GND' and net('U13', 3) == '5V'
    assert net('R17', 1) == '+3V3'
    assert net('U3', 7).startswith('unconnected-')  # GPIO21 remains touch reset
    assert net('U7', 7) == '5V' and net('U7', 5) == 'GND'
    joined(('U7', 8), ('R6', 1))
    assert net('U7', 6) == 'PWM_LED' and net('U7', 2).startswith('unconnected-')
    assert net('L2', 1) == net('U11', 9) == '+3.7V'
    joined(('L2', 2), ('U11', 4), ('U11', 5), ('U11', 6), ('U11', 7), ('C8', 2))
    joined(('U11', 8), ('C8', 1))
    joined(('U11', 18), ('R19', 1), ('C18', 1))
    joined(('U9', 7), ('R18', 1), ('C15', 1))
    assert net('U9', 9) == net('U9', 10) == '5V'
    for cap, device, pin in [('C22', 'U1', 2), ('C23', 'U1', 19),
                             ('C24', 'U11', 9), ('C25', 'U11', 14),
                             ('C26', 'U9', 1), ('C27', 'U6', 8), ('C28', 'U4', 8)]:
        joined((cap, 1), (device, pin))
        assert net(cap, 2) == 'GND'

footprint = parse((folder / 'SpectroMatsu.pretty/C12880MA_MillMax16_SMD.kicad_mod').read_text())
pads = {p[1]: p for p in fields(footprint, 'pad') if p[1]}
assert set(pads) == {str(n) for n in range(1, 11)}
for top, bottom in [(10, 1), (9, 2), (8, 3), (7, 4), (6, 5)]:
    a, b = field(pads[str(top)], 'at'), field(pads[str(bottom)], 'at')
    assert abs(float(a[1]) - float(b[1])) < 1e-6
    assert abs(float(b[2]) - float(a[2]) - 10.2108) < 1e-6
for pad in pads.values():
    assert [float(v) for v in field(pad, 'size')[1:]] == [1.5494, 3.5056]
# Inspect the actual PCB as well as the library: two copper layers and the correct socket.
board = parse(stem.with_suffix('.kicad_pcb').read_text())
copper = [v for v in field(board, 'layers')[1:] if isinstance(v, list) and v[2] == 'signal']
assert {v[1] for v in copper} == {'F.Cu', 'B.Cu'}, copper
fps = {next(p[2] for p in fields(f, 'property') if p[1] == 'Reference'): f
       for f in fields(board, 'footprint')}
assert fps['U2'][1] == 'SpectroMatsu:C12880MA_MillMax16_SMD'
assert field(fps['U2'], 'layer')[1] == 'F.Cu'


def pad_position(ref, number):
    fp = fps[ref]
    pad = next(p for p in fields(fp, 'pad') if p[1] == str(number))
    origin = field(fp, 'at')
    local = field(pad, 'at')
    angle = math.radians(float(origin[3]) if len(origin) > 3 else 0)
    x, y = map(float, local[1:3])
    return (round(float(origin[1]) + x*math.cos(angle) + y*math.sin(angle), 5),
            round(float(origin[2]) - x*math.sin(angle) + y*math.cos(angle), 5))


def front_path(ref, pin, cap, max_length):
    # These bypass/COMP paths must stay short and entirely on the front face.
    start, target = pad_position(ref, pin), pad_position(cap, 1)
    code = next(n[1] for n in fields(board, 'net') if n[2] == net(ref, pin).replace('/', '{slash}'))
    graph = defaultdict(list)
    for segment in fields(board, 'segment'):
        if field(segment, 'net')[1] != code or field(segment, 'layer')[1] != 'F.Cu':
            continue
        a = tuple(round(float(v), 5) for v in field(segment, 'start')[1:])
        b = tuple(round(float(v), 5) for v in field(segment, 'end')[1:])
        distance = math.dist(a, b)
        graph[a].append((b, distance))
        graph[b].append((a, distance))
    queue, best = [(0, start)], {start: 0}
    while queue:
        distance, node = heapq.heappop(queue)
        if distance != best[node]:
            continue
        if node == target:
            assert distance <= max_length, (ref, cap, distance, max_length)
            print(f'  {ref}.{pin} -> {cap}.1: {distance:.2f} mm, F.Cu')
            return
        for adjacent, length in graph[node]:
            candidate = distance + length
            if candidate < best.get(adjacent, math.inf):
                best[adjacent] = candidate
                heapq.heappush(queue, (candidate, adjacent))
    raise AssertionError(f'No direct front-side path: {ref}.{pin} to {cap}.1')


front_path('U11', 18, 'R19', 4.5)
front_path('U5', 5, 'C19', 2.5)
front_path('U1', 2, 'C22', 3.0)
front_path('U1', 19, 'C23', 5.5)
front_path('U11', 9, 'C24', 2.5)
front_path('U11', 14, 'C25', 2.0)
front_path('U9', 1, 'C26', 3.0)
print('PASS: ERC, DRC, schematic parity, critical connections, local bypasses and two-layer socket layout.')
print('Bench validation still required: regulator startup/noise and ADS1115 spectral acquisition.')
