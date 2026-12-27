# damned_waters/tools/assets/tests/test_zilvermaan.py
# Purpose: the picture palace's artwork (tools/art/zilvermaan.py): everything the builder hangs is painted, the tile
# meets itself on all sides, and the marquee says what it should with only the letters gone that the wind had.
import re
import sys
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "art"))
import zilvermaan as z  # noqa: E402


class ZilvermaanTests(unittest.TestCase):
    def test_everything_the_builder_hangs_is_painted(self):
        built = (REPO / "tools/blender/paleis.py").read_text(encoding="utf-8")
        painted = (REPO / "tools/art/zilvermaan.py").read_text(encoding="utf-8")
        for name in set(re.findall(r'"(zm_[a-z_]+)', built)):
            self.assertIn(f'"{name}"' if name != "zm_affiche" else "zm_affiche{i}", painted)

    def test_the_tile_meets_itself(self):
        for im in z.tile(256):
            a = np.asarray(im, float) / (65535 if im.mode.startswith("I") else 255)
            step = np.abs(np.diff(a, axis=0)).mean(), np.abs(np.diff(a, axis=1)).mean()
            self.assertLess(np.abs(a[0] - a[-1]).mean(), 3 * step[0])
            self.assertLess(np.abs(a[:, 0] - a[:, -1]).mean(), 3 * step[1])

    def test_only_the_letters_the_wind_had_are_gone(self):
        ink = lambda im: (np.asarray(im.convert("L"), float) < 70).mean()
        whole, torn = (z.board([(z.FILM, z.INK)], 4.0, 0.5, 5, gone, 60) for gone in ((), (3, 7)))
        self.assertGreater(ink(whole), 0.05)
        self.assertLess(ink(torn), ink(whole) * 0.95)
        self.assertGreater(ink(torn), ink(whole) * 0.6)

    def test_the_moon_is_whole_and_leaded(self):
        glass, lead = z.window(320, 350)
        self.assertEqual(glass.size, lead.size)
        l = np.asarray(lead, float) / 255
        self.assertGreater(l.mean(), 0.05)
        self.assertLess(l.mean(), 0.75)


if __name__ == "__main__":
    unittest.main()
