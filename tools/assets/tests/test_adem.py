# damned_waters/tools/assets/tests/test_adem.py
# Purpose: the tram's fogged windows and its boards (tools/art/adem.py): painter and builder agree on the files' names,
# the fog has been wiped but not away, it tiles, and a board lights the dots of its words and no more.
import re
import sys
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "art"))
import adem  # noqa: E402


class AdemTests(unittest.TestCase):
    def test_both_ends_use_the_same_name(self):
        rule = lambda f: re.search(r"led_\{(sum\(.+?\))\}\.png", (REPO / f).read_text(encoding="utf-8")).group(1).replace("k['text']", "text")
        self.assertEqual(rule("tools/blender/tram.py"), rule("tools/art/adem.py"))

    def test_the_fog_is_thick_and_wiped_through(self):
        a = np.asarray(adem.fog(), float) / 255
        self.assertEqual(a.shape, (int(adem.TALL * adem.PX), int(adem.WIDE * adem.PX)))
        self.assertGreater(a.mean(), 0.35)
        self.assertGreater((a < 0.12).mean(), 0.02)              # clear, where hands went
        self.assertGreater(a[-80:].mean(), a[:80].mean())        # it lies thickest at the sill
        self.assertLess(np.abs(a[:, 0] - a[:, -1]).mean(), 0.05)  # and its ends meet

    def test_a_board_lights_its_words(self):
        on = lambda t: (np.asarray(adem.board(t)) > 200).mean()
        self.assertGreater(on("4  CENTRAAL"), 0.08)
        self.assertLess(on("4  CENTRAAL"), 0.4)
        self.assertLess(on(" "), 0.001)


if __name__ == "__main__":
    unittest.main()
