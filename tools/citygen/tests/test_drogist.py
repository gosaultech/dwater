# damned_waters/tools/citygen/tests/test_drogist.py
# Purpose: Drogisterij van der Linden (tools/citygen/drogist.py): the way round the fallen shelves is open, a camera has him all the way,
# each shelf leans further than the one before it, and the candles burn under the gaper's chin.
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import drogist as shop  # noqa: E402
from shop_checks import ShopChecks  # noqa: E402


class DrogistTests(ShopChecks, unittest.TestCase):
    room = "drogist"
    shut = ((5.0, 3.5), (1.75, 3.7))                        # the shelves, the counter

    def test_the_shelves_fell_like_dominoes(self):
        leans = [p["lean"] for p in self.W.made["props"] if p["type"] == "gondel"]
        self.assertEqual(leans, sorted(leans))
        self.assertGreater(leans[-1], 60)

    def test_the_candles_light_him_from_below(self):
        g = next(p for p in self.W.made["props"] if p["type"] == "gaper")
        self.assertLess(shop.FLAME[1], g["pos"][1])
        self.assertLess(abs(shop.FLAME[2] - g["pos"][2]), 0.3)


if __name__ == "__main__":
    unittest.main()
