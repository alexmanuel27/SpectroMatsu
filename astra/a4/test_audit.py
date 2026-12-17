"""Fault injection for the A4 routing and placement checks."""
from pathlib import Path
import unittest

from audit import board_audit, check_rotation, intersection, topology
from layout import blocks, ground_ties, name
from release import PINOUT


class RoutingTests(unittest.TestCase):
    def test_release(self):
        board_audit(Path(__file__).with_name('astra.kicad_pcb').read_text(), PINOUT)

    def test_one_sided_stitch(self):
        board = Path(__file__).with_name('astra.kicad_pcb').read_text()
        # Move a trackless via into an area with only In1 GND.
        bad = board.replace('(at 107.43 84.95)', '(at 110 81)')
        with self.assertRaisesRegex(AssertionError, 'missing In2 ground'):
            ground_ties(bad)

    def test_crossed_split(self):
        board = Path(__file__).with_name('astra.kicad_pcb').read_text()
        # Divert a point of the rear ST trace onto the AV5 feed.
        seg = next(s for s in blocks(board, 'segment')
                   if name(s, 'net') == 'ST' and name(s, 'layer') == 'B.Cu'
                   and '110.83 105.65' in s)
        bad = board.replace(seg, seg.replace('110.83 105.65', '109.10 105.50'))
        with self.assertRaisesRegex(AssertionError, 'gap in In2 reference'):
            board_audit(bad, PINOUT)

    def test_intersections(self):
        self.assertEqual(intersection((0, 0), (2, 2), (0, 2), (2, 0)), 'crossing')
        self.assertEqual(intersection((0, 0), (0, 2), (0, 1), (0, 3)), 'overlap')
        self.assertEqual(intersection((0, 0), (1, 0), (1, 0), (0, 0)), 'duplicate')
        self.assertEqual(intersection((0, 0), (2, 0), (1, 0), (1, 1)), 'unsplit junction')
        self.assertIsNone(intersection((0, 0), (1, 0), (1, 0), (1, 1)))

    def test_both_layers(self):
        a, b, c = (0, 0), (2, 0), (2, 2)
        edges = [(a, b, 'F.Cu', .2), (b, c, 'B.Cu', .2)]
        topology('CLK', edges, {a, c}, {b}, set())
        with self.assertRaisesRegex(AssertionError, 'unjoined'):
            topology('CLK', edges, {a, c}, set(), set())
        with self.assertRaisesRegex(AssertionError, 'crossing'):
            topology('CLK', edges + [((1, -1), (1, 1), 'B.Cu', .2)], {a, c}, {b}, set())

    def test_loop_and_stub(self):
        a, b, c = (0, 0), (2, 0), (2, 2)
        edges = [(a, b, 'F.Cu', .2), (b, c, 'F.Cu', .2)]
        with self.assertRaisesRegex(AssertionError, 'cycle'):
            topology('MISO', edges + [(c, a, 'F.Cu', .2)], {a, c}, set(), set())
        with self.assertRaisesRegex(AssertionError, 'stub'):
            topology('MISO', edges, {a, b}, set(), set())

    def test_rotation(self):
        pair = {'1': (-1, 0), '2': (1, 0)}
        check_rotation(pair, pair, 180, True)
        with self.assertRaises(AssertionError):
            check_rotation(pair, pair, 180, False)
        with self.assertRaises(AssertionError):
            check_rotation(pair, pair, 90, True)


if __name__ == '__main__':
    unittest.main()
