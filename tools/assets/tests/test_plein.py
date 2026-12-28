# damned_waters/tools/assets/tests/test_plein.py
# Purpose: the lettering of Rembrandtplein (tools/art/plein.py): the great screen says its piece, with only some of it
# dead, and every typeface the sign shop names (tools/blender/reclame.py) is in the box with its licence.
import re
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "art"))
import plein  # noqa: E402


class PleinTests(unittest.TestCase):
    def setUp(self):
        self.plain = Image.new("RGB", (1408, 602), (170, 40, 60))
        self.shown = np.asarray(plein.screen(self.plain, 1), float)

    def test_most_of_it_still_works(self):
        dead = (self.shown.max(-1) < 12).mean()
        self.assertGreater(dead, 0.02)
        self.assertLess(dead, 0.2)

    def test_it_says_goodbye_and_warns(self):
        white = (self.shown.min(-1) > 200)
        self.assertGreater(white[60:300, 60:720].mean(), 0.15)               # TOT ZIENS
        low = self.shown[-60:]
        self.assertGreater(((low[..., 0] > 180) & (low[..., 2] < 90)).mean(), 0.08)        # the warning, amber, along its foot

    def test_every_typeface_is_in_the_box(self):
        named = re.findall(r'"([a-z]+/[A-Za-z]+-Regular\.ttf)"', (REPO / "tools/blender/reclame.py").read_text(encoding="utf-8"))
        self.assertGreater(len(named), 3)
        for f in named:
            p = REPO / "tools/assets/fonts" / f
            self.assertTrue(p.exists(), f)
            self.assertTrue(any((p.parent / q).exists() for q in ("OFL.txt", "LICENSE.txt")), f)

    def test_the_police_read_the_right_way(self):
        a = np.asarray(plein.police(), float)
        self.assertGreater(a[:, :600].mean(), 20)
        self.assertGreater(a[:, 600:].mean(), 20)


if __name__ == "__main__":
    unittest.main()
