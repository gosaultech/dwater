# damned_waters/tools/assets/tests/test_munt.py
# Purpose: the paint of the helicopter and the relief of the bell (tools/art/munt.py): the sheet covers the whole of the
# machine, both its sides read the right way round, and the bell's pattern joins up with itself.
import sys
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "art"))
import heli_sheet as sheet  # noqa: E402
import munt  # noqa: E402


class MuntTests(unittest.TestCase):
    def test_every_part_has_its_own_piece_of_the_sheet(self):
        seen = {}
        for part in sheet.ROWS:
            lo, hi = (sheet.LOW, sheet.LOW + sheet.HIGH) if part in ("port", "starboard") else (-sheet.WIDE / 2, sheet.WIDE / 2)
            for y in (sheet.Y0 + 0.01, 0.0, sheet.Y0 + sheet.LONG - 0.01):
                for a in (lo + 0.01, (lo + hi) / 2, hi - 0.01):
                    u, v = sheet.place(part, y, a)
                    self.assertTrue(0 <= u <= 1 and 0 <= v <= 1, (part, y, a, u, v))
                    seen.setdefault(part, []).append(v)
        spans = sorted((min(v), max(v)) for v in seen.values())
        for (_, top), (low, _) in zip(spans, spans[1:]):
            self.assertLess(top, low)

    def test_both_sides_read_from_left_to_right(self):
        nose, tail = sheet.place("port", -5.0, 2.0)[0], sheet.place("port", 5.0, 2.0)[0]
        self.assertLess(nose, tail)                                      # (from its left you see its nose on your left)
        nose, tail = sheet.place("starboard", -5.0, 2.0)[0], sheet.place("starboard", 5.0, 2.0)[0]
        self.assertGreater(nose, tail)

    def test_it_is_yellow_lettered_and_marked(self):
        paint, marks = munt.helicopter(1024)
        self.assertEqual(paint.size, marks.size)
        a, m = np.asarray(paint, float), np.asarray(marks, float)
        self.assertGreater(((a[..., 0] > 150) & (a[..., 2] < 60)).mean(), 0.75)
        self.assertGreater((a.max(-1) < 40).mean(), 0.002)               # its lettering
        for c in range(3):
            self.assertGreater(m[..., c].std(), 1.0)

    def test_the_bell_meets_itself(self):
        a = np.asarray(munt.bell(1024), float)
        step = np.abs(np.diff(a, axis=1)).mean()
        self.assertLess(np.abs(a[:, 0] - a[:, -1]).mean(), 3 * step)
        self.assertGreater(a.std(), 20)


if __name__ == "__main__":
    unittest.main()
