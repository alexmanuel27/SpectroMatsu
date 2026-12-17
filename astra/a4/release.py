"""Rebuild Astra A4 fabrication and placement files from KiCad 10. Standard library only."""
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from layout import check_layout
from audit import audit_assembly, check_drills

ROOT = Path(__file__).resolve().parent
SCH = ROOT / 'astra.kicad_sch'
PCB = ROOT / 'astra.kicad_pcb'
REVIEW = ROOT / 'review'
ORDER = ROOT / 'order'
# CCW correction from the KiCad footprint to the catalog pad numbering.
# These apply only to the exact part numbers listed, viewed from the fitted side.
CORRECTIONS = {
    'C398358': 270, 'C2670133': 180, 'C155176': 270, 'C68245': 180,
    'C99269': 270, 'C2149796': 180, 'C2932326': 270, 'C109382': 180,
    'C236266': 270, 'C160404': 0, 'C8598': 0, 'C57269': 0, 'C88171': 0,
}
# Pins are listed in package order. A dash requires an isolated, unconnected pin.
PINOUT = {
    'A1': 'EOS CLK ST CS_N SDA SCL TRG LAMP SCK MISO POWER V33 GND VBUS',
    'J1': 'AV5 GND - - AV5 CLK5 GND ST5 TRG5 - - - EOS5 VIDEO',
    'J2': 'LED_K VSW', 'J3': 'GND V33 SDA SCL',
    'U1': 'BUF GND VIDEO BUF AV5',
    'U2': 'VA_ADC GND AIN SCK5 SDATA CS5_N',
    'U3': 'GND CLK CLK_DRV GND ST ST_DRV GND CS5_N CS_N GND SCK_DRV SCK GND VLOGIC',
    'U4': 'TRG5 MISO EOS5 GND EOS SDO5 TRG V33',
    'U5': 'SCL GND - GND V33 SDA', 'U6': 'VBUS GND POWER - VSW VSW',
    'U7': 'SW GND FB VSW VSW -', 'U8': 'LDO_IN GND LDO_IN BYP AV5',
    'U9': 'LED_K - - - GND LAMP VSW ISET',
    'D1': 'BOOST SW', 'L1': 'VSW SW',
    'L2': 'BOOST LF', 'R20': 'LF LDO_IN', 'C17': 'BYP GND',
    'D2': 'LDO_IN AV5', 'R22': 'AV5 GND', 'R21': 'AV5 VLOGIC',
    'R19': 'SDATA SDO5',
    'R18': 'AV5 VA_ADC',
    'C1': 'AV5 GND', 'C2': 'AV5 GND', 'C3': 'AV5 GND', 'C4': 'AIN GND',
    'C5': 'VA_ADC GND', 'C6': 'VA_ADC GND', 'C7': 'VLOGIC GND',
    'C8': 'V33 GND', 'C9': 'V33 GND', 'C10': 'VBUS GND', 'C11': 'VSW GND',
    'C12': 'BOOST GND', 'C13': 'AV5 GND', 'C14': 'VSW GND',
    'C15': 'LDO_IN GND', 'C16': 'VA_ADC GND',
    'R5': 'CLK GND', 'R6': 'ST GND', 'R7': 'CS_N GND', 'R8': 'SCK GND',
    'R9': 'TRG5 GND', 'R10': 'EOS5 GND', 'R11': 'SDO5 GND',
    'R12': 'V33 SDA', 'R13': 'V33 SCL', 'R14': 'POWER GND',
    'R1': 'BUF AIN', 'R2': 'CLK_DRV CLK5', 'R3': 'ST_DRV ST5',
    'R4': 'SCK_DRV SCK5', 'R15': 'BOOST FB', 'R16': 'FB GND', 'R17': 'ISET GND',
}


def run(*args):
    subprocess.run(['kicad-cli', *args], cwd=ROOT, check=True)


def check_nets(tree):
    pins = {}
    for net in tree.findall('nets/net'):
        name = net.get('name')
        nodes = net.findall('node')
        if name.startswith('unconnected-'):
            assert len(nodes) == 1
            name = '-'
        for node in nodes:
            pins[node.get('ref'), node.get('pin')] = name.lstrip('/')
    for ref, seq in PINOUT.items():
        for i, expected in enumerate(seq.split(), 1):
            assert pins[ref, str(i)] == expected, (ref, i, expected)
    assert pins['J3', 'MP'] == 'GND'
    assert set(pins) == {(ref, str(i)) for ref, seq in PINOUT.items()
                         for i in range(1, len(seq.split()) + 1)} | {('J3', 'MP')}


def write_table(file, headers, rows):
    with file.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(headers)
        writer.writerows(rows)


def placement(ref, part, p):
    x, y = float(p['PosX']), float(p['PosY'])
    angle = float(p['Rot'])
    assert angle % 90 == 0
    if ref in ('J1', 'J2'):
        # Rear socket origin is its center. EH is located at pin 1 in KiCad.
        assert (part, angle) == {'J1': ('C72126', 180), 'J2': ('C265281', -90)}[ref]
        assert p['Side'] == 'bottom'
        if ref == 'J2':
            y -= 1.25
        angle = 0 if ref == 'J1' else 270
    else:
        assert p['Side'] == 'top'
        if ref[0] not in 'RC':
            angle += CORRECTIONS[part]
    assert 0 < x < 30 and 0 < y < 35
    return [ref, f'{x:.4f}', f'{y:.4f}', int(angle % 360), p['Side'].title()]


def assembly(tmp):
    run('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', tmp/'nets.xml', SCH)
    tree = ET.parse(tmp/'nets.xml')
    check_nets(tree)
    check_layout(PCB, REVIEW)
    run('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm',
        '--use-drill-file-origin', '-o', tmp/'pos.csv', PCB)
    with (tmp/'pos.csv').open() as stream:
        positions = {p['Ref']: p for p in csv.DictReader(stream)}
    with (ROOT/'parts.csv').open() as stream:
        groups = list(csv.DictReader(stream))
    comps = {c.get('ref'): c for c in tree.findall('components/comp')}
    pcb_fields = {}
    for block in PCB.read_text().split('\n\t(footprint "')[1:]:
        props = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', block))
        pcb_fields[props['Reference']] = props
    used = set()
    for g in groups:
        refs = g['Designator'].split(',')
        assert int(g['Quantity']) == len(refs)
        assert int(g['Stock']) >= 5 * len(refs) and int(g['Presale']) >= 5 * len(refs)
        assert g['URL'] == 'https://jlcpcb.com/partdetail/' + g['Part']
        for ref in refs:
            assert ref not in used
            used.add(ref)
            c, p = comps[ref], positions[ref]
            for key in ('MPN', 'URL'):
                assert c.findtext(f'fields/field[@name="{key}"]') == g[key] == pcb_fields[ref][key], ref
            assert g['Value'] == c.findtext('value') == p['Val'], ref
            assert g['Footprint'] == c.findtext('footprint').split(':')[1] == p['Package'], ref
            assert g['Assembly'] == ('Module' if ref == 'A1' else
                                     'Rear TH' if ref in ('J1', 'J2') else 'Top SMT')
    expected = {'R1': '33R', 'C4': '100p', 'C5': '100n', 'C6': '1u',
                'R17': '6k2', 'R19': '100R', 'R15': '20k', 'R16': '2k', 'C11': '22u', 'C12': '22u',
                'L2': '1uH', 'R20': '1R', 'C15': '10u', 'C13': '10u', 'C17': '10n',
                'R22': '2k', 'R21': '1R', 'C7': '1u', 'R18': '1R', 'C16': '10u'}
    for ref, value in expected.items():
        assert comps[ref].findtext('value') == value, ref
    assert used == set(positions) == set(comps) == set(pcb_fields) == set(PINOUT)
    assert len(used) == 56 and len(groups) == 30
    for folder, include_rear in [('top-only', False), ('with-rear', True)]:
        path = ORDER / folder
        path.mkdir(parents=True, exist_ok=True)
        bom, cpl = [], []
        for g in groups:
            if g['Assembly'] == 'Module' or (not include_rear and g['Assembly'] == 'Rear TH'):
                continue
            bom.append([g[k] for k in ('Value', 'Designator', 'Footprint', 'Part')])
            for ref in g['Designator'].split(','):
                cpl.append(placement(ref, g['Part'], positions[ref]))
        assert len(cpl) == (55 if include_rear else 53)
        if include_rear:
            audit_assembly(PCB.read_text(), PINOUT, cpl, pcb_fields, REVIEW)
        write_table(path/'BOM.csv', ['Comment', 'Designator', 'Footprint', 'JLCPCB Part #'], bom)
        write_table(path/'CPL.csv', ['Designator', 'Mid X', 'Mid Y', 'Rotation', 'Layer'], cpl)


def fabrication(tmp):
    fab = tmp / 'fab'
    fab.mkdir()
    run('pcb', 'export', 'gerbers', '--use-drill-file-origin', '--check-zones',
        '--subtract-soldermask', '--no-x2', '--no-netlist', '--layers',
        'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts',
        '-o', str(fab)+'/', PCB)
    run('pcb', 'export', 'drill', '--drill-origin', 'plot', '--excellon-units', 'mm',
        '-o', str(fab)+'/', PCB)
    layers = [f for f in fab.iterdir() if f.suffix != '.gbrjob']
    assert {f.suffix[1:] for f in layers} == set('gtl g1 g2 gbl gts gbs gtp gto gbo gm1 drl'.split())
    assert len(layers) == 11 and all(f.stat().st_size for f in layers)
    assert json.loads((fab/'astra-job.gbrjob').read_text())['GeneralSpecs']['LayerNumber'] == 4
    drill = (fab/'astra.drl').read_text()
    check_drills(PCB.read_text(), drill)
    for f in layers:
        if f.suffix != '.drl':
            assert f.read_text().strip().endswith('M02*')
    with zipfile.ZipFile(ORDER/'astra-a4-gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(layers):
            z.write(f, f.name)


def main():
    if not __debug__:
        raise SystemExit('Run without -O so validation is enabled.')
    REVIEW.mkdir(exist_ok=True)
    run('sch', 'erc', '--exit-code-violations', '-o', REVIEW/'erc.txt', SCH)
    run('pcb', 'drc', '--refill-zones', '--schematic-parity', '--exit-code-violations',
        '-o', REVIEW/'drc.txt', PCB)
    run('sch', 'export', 'pdf', '-o', REVIEW/'schematic.pdf', SCH)
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        assembly(Path(temp))
        fabrication(Path(temp))
    files = [PCB, SCH, ROOT/'catalog-pads.csv', ROOT/'Astra.kicad_sym', ROOT/'fp-lib-table', ROOT/'sym-lib-table',
             *sorted((ROOT/'Astra.pretty').glob('*.kicad_mod')), ROOT/'astra.kicad_pro', ROOT/'parts.csv', ORDER/'astra-a4-gerbers.zip',
             *sorted(ORDER.glob('*/*.csv'))]
    (REVIEW/'SHA256SUMS').write_text(''.join(
        f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(ROOT)}\n'
        for path in files))
    print('Astra A4 passed. Review stock, rotations and bench limits before ordering.')


if __name__ == '__main__':
    main()
