# damned_waters/tools/citygen/tests/test_souvenirwinkel.py
# Purpose: Souvenirs Klompen (tools/citygen/souvenirwinkel.py): from the street to the stockroom's door the way is open, the clogs hang over
# his head and not in his face, the lamp lies under them, and one child's pair is missing.
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import souvenirwinkel as shop  # noqa: E402
from shop_checks import ShopChecks  # noqa: E402


class SouvenirwinkelTests(ShopChecks, unittest.TestCase):
    room = "souvenirwinkel"
    shut = ((3.0, 4.6), (3.9, 0.4))                         # the table, the rack

    def of(self, kind):
        return [p for p in self.W.made["props"] if p["type"] == kind]

    def test_the_way_to_the_stockroom_is_open(self):
        self.assertTrue(self.W.near(0.8, shop.BACK, 0.3))

    def test_the_clogs_hang_over_his_head_and_over_the_lamp(self):
        skies = self.of("klompenhemel")
        self.assertGreater(min(q["pos"][1] for q in skies), 1.85)
        self.assertGreater(sum(q["count"] for q in skies), 70)
        self.assertLess(shop.LAMP[1], 0.5)

    def test_a_childs_pair_is_missing(self):
        self.assertEqual(self.of("klompenrek")[0]["gone"], 1)


if __name__ == "__main__":
    unittest.main()
