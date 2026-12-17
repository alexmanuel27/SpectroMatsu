"""Optional raster checks of the A4 inner layers. Requires NumPy and SciPy."""
from pathlib import Path
import re

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve

from layout import blocks, ground_ties, name, numbers, pads

ROOT = Path(__file__).resolve().parent


def copper(board, layer, net, scale):
    """Rasterize the saved zone, then subtract actual drill diameters."""
    zone, = [z for z in blocks(board, 'zone') if (name(z, 'layer'), name(z, 'net')) == (layer, net)]
    _, fill = zone.split('(filled_polygon')
    pts = np.array(re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', fill), dtype=float)
    # Even-odd fill cancels retraced edges to holes, avoiding false copper bridges.
    u, v = pts.T
    a, b = np.roll(pts, -1, axis=0).T
    x = (np.arange(30*scale)+.5)/scale + 100
    y = (np.arange(35*scale)+.5)/scale + 80
    mask = np.zeros((len(y), len(x)), dtype=bool)
    for row, h in enumerate(y):
        hits = (v > h) != (b > h)
        cuts = u[hits] + (a[hits]-u[hits])*(h-v[hits])/(b[hits]-v[hits])
        mask[row] = np.searchsorted(np.sort(cuts), x) % 2
    x, y = np.meshgrid(x, y)
    drills = [(numbers(v, 'at'), numbers(v, 'drill')[0]) for v in blocks(board, 'via')]
    holes = {'A1': 1.15, 'J1': .80, 'J2': 1.10}
    drills.extend((p, holes[ref[:2]]) for ref, (_, p) in pads(board) if ref[:2] in holes)
    for (a, b), diameter in drills:
        i, j = round((b-80)*scale), round((a-100)*scale)
        ix = np.s_[max(0,i-scale):i+scale, max(0,j-scale):j+scale]
        mask[ix] &= (x[ix]-a)**2 + (y[ix]-b)**2 > (diameter/2)**2
    return mask, x, y


def ground_width(board, layer, contacts):
    """Check for detached lobes after eroding the filled, drilled ground by 0.18 mm."""
    scale = 80
    mask, _, _ = copper(board, layer, 'GND', scale)
    core = ndimage.distance_transform_edt(mask) > .18*scale
    labels, _ = ndimage.label(core)
    areas = np.bincount(labels.ravel())[1:]/scale**2
    main = areas.argmax()+1
    assert (areas >= .1).sum() == 1, (layer, 'separate ground lobes', areas[areas >= .1])
    reach = ndimage.distance_transform_edt(labels != main)/scale
    worst = max(reach[int((y-80)*scale), int((x-100)*scale)] for x, y in contacts)
    assert worst < .55, (layer, 'check access to ground core', worst)
    print(f'{layer}   {len(contacts)} vias    Max distance from drill center to main core {worst:.3f} mm')


def av5_drop(board, scale):
    """Square resistor mesh. Each output carries 50 mA separately, with U8 via at 0 V."""
    mask, x, y = copper(board, 'In2.Cu', 'AV5', scale)
    labels, _ = ndimage.label(mask)
    mask = labels == np.bincount(labels.ravel())[1:].argmax()+1
    nodes = np.full(mask.shape, -1, dtype=int)
    nodes[mask] = np.arange(mask.sum())
    pairs = np.vstack([np.column_stack((nodes.ravel(), np.roll(nodes, -1, axis=i).ravel()))
                       for i in (0, 1)])
    a, b = pairs[(pairs >= 0).all(axis=1)].T
    graph = sparse.coo_matrix((np.ones(len(a)), (a, b)), shape=(mask.sum(),)*2)
    laplacian = sparse.csgraph.laplacian(graph + graph.T).tocsc()
    pin = dict(pads(board))
    supply = [numbers(v, 'at') for v in blocks(board, 'via') if name(v, 'net') == 'AV5']
    def nearest(ref):
        return min(supply, key=lambda p: sum((a-b)**2 for a, b in zip(p, pin[ref][1])))
    def land(p, radius):
        samples = (x[mask]-p[0])**2 + (y[mask]-p[1])**2 <= radius**2
        assert samples.any()
        return samples
    free = ~land(nearest('U8.5'), .30)
    loads = [land(pin['J1.1'][1], .75), land(pin['J1.5'][1], .75), land(nearest('R18.1'), .30)]
    current = np.column_stack([.05*load/load.sum() for load in loads])
    voltage = np.zeros_like(current)
    voltage[free] = spsolve(laplacian[free,:][:,free], current[free]) * 1.72e-8/15e-6
    mv = [1000*voltage[load, i].mean() for i, load in enumerate(loads)]
    print(f'{scale:2} cells/mm   J1.1 {mv[0]:.3f} mV    J1.5 {mv[1]:.3f} mV    R18 feed {mv[2]:.3f} mV')


if __name__ == '__main__':
    board = (ROOT/'astra.kicad_pcb').read_text()
    ties, _ = ground_ties(board)
    print('Ground after nominal drills and 0.18 mm edge erosion at 80 cells/mm')
    ground_width(board, 'In1.Cu', {numbers(v, 'at') for v in blocks(board, 'via') if name(v, 'net') == 'GND'})
    ground_width(board, 'In2.Cu', ties)
    print('AV5 sheet only, 15 um copper at 1.72e-8 ohm m, 50 mA to each load separately')
    for scale in (16, 24):
        av5_drop(board, scale)
