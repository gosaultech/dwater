# damned_waters/tools/citygen/tests/test_afdruk.py
# Purpose: the handprints on the cashiers' glass: five fingers, bare joints, and nothing at the picture's edge (it would show as a pane of its own).
#
# ELI5: hold the stamp up to the light before it goes on the letter.
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
import afdruk  # noqa: E402

PX = 500.0


class Print(unittest.TestCase):
    def test_nothing_at_the_edges(self):
        for seed in range(4):
            a = afdruk.afdruk(seed, 0.3, PX)
            self.assertLess(max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()), 0.02)

    def test_four_fingers_side_by_side(self):
        a = afdruk.afdruk(1, 0.0, PX)
        rows = a[int((afdruk.UP - 0.10) * PX):int((afdruk.UP - 0.05) * PX)].max(axis=0) > 0.3
        self.assertEqual(int(np.sum(np.diff(rows.astype(int)) == 1)), 4)

    def test_the_hollow_of_the_hand_hardly_prints(self):
        a = afdruk.afdruk(2, 0.0, PX)
        spot = lambda x, y: a[int((afdruk.UP - y) * PX) - 3:int((afdruk.UP - y) * PX) + 3, int((x + afdruk.WIDE / 2) * PX) - 3:int((x + afdruk.WIDE / 2) * PX) + 3].mean()
        self.assertLess(spot(0.002, 0.002), 0.5 * spot(-0.022, -0.02))

    def test_it_only_smears_when_it_slid(self):
        low = lambda drag: afdruk.afdruk(3, drag, PX)[int((afdruk.UP + 0.09) * PX):].sum()
        self.assertEqual(low(0.0), 0.0)
        self.assertGreater(low(0.3), 20.0)


if __name__ == "__main__":
    unittest.main()
