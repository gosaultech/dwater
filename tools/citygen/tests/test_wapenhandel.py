# damned_waters/tools/citygen/tests/test_wapenhandel.py
# Purpose: Wapenhandel de Jager (tools/citygen/wapenhandel.py): the way from the street round behind the counter is open, a camera has him
# all the way, the stag stands between the lantern and the rack so its shadow falls there, and the receipts and the guns add up.
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import wapenhandel as shop  # noqa: E402
from shop_checks import ShopChecks  # noqa: E402


class WapenhandelTests(ShopChecks, unittest.TestCase):
    room = "wapenhandel"
    shut = ((2.72, 3.7), (4.2, 3.1), (0.2, 3.7))          # the counter, the case, the rack

    def of(self, kind):
        return [p for p in self.W.made["props"] if p["type"] == kind]

    def test_a_receipt_for_every_gun_that_is_gone(self):
        (rack,), (slips,) = self.of("geweerrek"), self.of("bonnen")
        self.assertEqual(slips["count"], 24 - len(rack["left"]))

    def test_the_stags_shadow_falls_on_the_rack_and_the_wall_beside_it(self):
        x, _, z = shop.LAMP
        far = x / (x - shop.STAG[0])                         # how many times as big it is on the wall at x 0
        self.assertGreater(far, 2.6)
        (rack,) = self.of("geweerrek")
        self.assertLess(abs(z + (shop.STAG[1] - z) * far - (rack["pos"][2] + rack["size"][0] / 2)), 1.0)


if __name__ == "__main__":
    unittest.main()
