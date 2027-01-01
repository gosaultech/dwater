# damned_waters/tools/citygen/tests/test_magazijn.py
# Purpose: the souvenir shop's stockroom (tools/citygen/magazijn.py): he can walk it from the shop's door to the first aid box, a camera has
# him all the way, the bed is above the flood's line, and the torch lies on the bed's own shelf.
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import magazijn as shop  # noqa: E402
from shop_checks import ShopChecks  # noqa: E402


class MagazijnTests(ShopChecks, unittest.TestCase):
    room, start = "magazijn", "from_winkel"
    shut = ((0.36, 4.85), (3.68, 5.3), (0.98, 3.3))         # the racking, the stair

    def test_they_slept_above_the_water(self):
        bed, torch = (next(p for p in self.W.made["props"] if p["type"] == t) for t in ("bovenbed", "zaklamp"))
        self.assertGreater(bed["pos"][1], self.W.made["flood"] + 1.0)
        self.assertLess(abs(torch["pos"][1] - shop.BED), 0.05)

    def test_the_clogs_are_out_of_his_way_and_where_he_can_see_them(self):
        c = next(p for p in self.W.made["props"] if p["type"] == "kinderklompen")
        self.assertTrue(self.W.near(c["pos"][0], c["pos"][2], 0.9))


if __name__ == "__main__":
    unittest.main()
