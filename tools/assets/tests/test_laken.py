# damned_waters/tools/assets/tests/test_laken.py
# Purpose: the bed sheets hung from the windows (tools/art/laken.py): the painter and the house-front kit
# (tools/blender/gevel.py) agree on a sheet's file name, and its words are there to be read.
import json
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "art"))
import laken  # noqa: E402

WORDS = laken.asked()


class LakenTests(unittest.TestCase):
    def test_both_ends_use_the_same_name(self):
        rule = lambda f: re.search(r"laken_\{(sum\(.+?\))\}\.png", (REPO / f).read_text(encoding="utf-8")).group(1).replace("k['text']", "text")
        self.assertEqual(rule("tools/blender/gevel.py"), rule("tools/art/laken.py"))

    def test_the_words_are_painted_and_fit_the_sheet(self):
        for text in ("HELP|4 PERS.", "3 KINDEREN|HIER", "WATER?"):
            im = laken.paint(text)
            ink = sum(im.histogram()[200:]) / (im.width * im.height)
            self.assertGreater(ink, 0.05, text)
            x0, _, x1, _ = im.getbbox()
            self.assertTrue(x0 > 4 and x1 < im.width - 4, text)

    def test_every_sign_in_the_city_gets_its_words(self):
        for f in laken.ROOMS.glob("*.json"):
            for p in json.loads(f.read_text(encoding="utf-8")).get("props", []):
                if p["type"] == "evac_board":
                    self.assertTrue(any(t.endswith("|" + p.get("to", "CENTRAAL")) for t in WORDS), (f.name, p))


if __name__ == "__main__":
    unittest.main()
