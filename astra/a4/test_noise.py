"""Synthetic checks of scan parsing, temporal noise and block averaging."""
from io import StringIO
from math import sqrt
import unittest
from noise import read_scans, stats


def row(pixel=1500, mode='RAW'):
    return mode + (','+str(pixel))*288 + '\n'


class NoiseTest(unittest.TestCase):
    def test_constant_spectrum(self):
        scans = [list(range(900, 1188))]*32
        self.assertEqual(stats(scans, 1)[1:4], (0, 0, 0))

    def test_common_variation(self):
        mode, scans = read_scans(StringIO((row(1501, 'DC')+row(1499, 'DC'))*64))
        self.assertEqual(mode, 'DC')
        for metric in stats(scans, 1)[1:4]:
            self.assertAlmostEqual(metric, sqrt(128/127))
        for group in (4, 16):
            self.assertEqual(stats(scans, group)[1:4], (0, 0, 0))

    def test_local_variation(self):
        scans = [[1000]*288 for _ in range(2)]
        scans[0][91] += 12
        self.assertAlmostEqual(stats(scans, 1)[1], .5)
        self.assertEqual(stats(scans, 1)[2], 0)

    def test_reject_bad_frames(self):
        for bad in (row(), row()+row(4096), row()+row(mode='DC'), row()+'RAW,1,2',
                    row()+'ERROR power off\n'+row(), row()+'OFF\nON\n'+row()):
            with self.assertRaises(ValueError):
                read_scans(StringIO(bad))


if __name__ == '__main__':
    unittest.main()
