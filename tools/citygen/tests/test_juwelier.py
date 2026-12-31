# damned_waters/tools/citygen/tests/test_juwelier.py
# Purpose: Juwelier Goudsmit (tools/citygen/juwelier.py): the way from the street to the strongroom and round behind the counter is open,
# nobody walks into the vault, a camera has him all the way, and the clocks say what the text says.
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import juwelier  # noqa: E402, F401
from shop_checks import ShopChecks  # noqa: E402


class JuwelierTests(ShopChecks, unittest.TestCase):
    room = "juwelier"
    shut = ((8.6, 2.75), (0.6, 6.0))                        # the strongroom, the window

    def test_every_clock_stopped_at_the_same_minute_and_the_text_counts_them(self):
        clocks = [p for p in self.W.made["props"] if p["type"] == "wandklok"]
        self.assertEqual({tuple(c["time"]) for c in clocks}, {(2, 14)})
        self.assertEqual(len(clocks), 9)
        self.assertGreater(min(c["pos"][1] for c in clocks), self.W.made["flood"])

    def test_the_strongroom_is_seen_from_the_street_door(self):
        (v,) = self.W.made["walls"]["east"]["openings"]
        self.assertEqual(v["kind"], "niche")
        self.assertLess(abs(v["center"] - juwelier.DOOR), 0.3)


if __name__ == "__main__":
    unittest.main()
