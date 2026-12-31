# damned_waters/tools/citygen/tests/test_wisselkantoor.py
# Purpose: the exchange office (tools/citygen/wisselkantoor.py): from the street he can get round the glass to the safe, a camera has him all
# the way, the lamp burns behind the glass so its cracks fall on the queue's side, and the rates are given by ISO code.
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import wisselkantoor as shop  # noqa: E402
from shop_checks import ShopChecks  # noqa: E402


class WisselkantoorTests(ShopChecks, unittest.TestCase):
    room = "wisselkantoor"
    shut = ((2.6, 3.0), (0.42, 3.3))                        # the glass, the desk

    def test_he_gets_behind_the_glass(self):
        self.assertTrue(self.W.near(1.6, 2.5, 0.4))

    def test_the_lamp_is_behind_the_glass_and_every_star_is_on_it(self):
        self.assertLess(shop.LAMP[0], shop.GLASS)
        glass = next(p for p in self.W.made["props"] if p["type"] == "kassaglas")
        for u, v, r in shop.STARS:
            self.assertLess(abs(u), glass["size"][0] / 2)
            self.assertTrue(1.02 < v < glass["size"][1])

    def test_the_hands_fall_bigger_than_life_on_the_north_wall(self):
        glass = next(p for p in self.W.made["props"] if p["type"] == "kassaglas")
        x, y, z = shop.LAMP
        for u in glass["reach"][:2]:
            at = glass["pos"][2] - u * glass["size"][0]     # (yaw 90: along the glass is north)
            far = z / (z - at)                              # lamp to wall over lamp to hand
            self.assertTrue(1.2 < far < 4.0, far)
            self.assertLess(x + (shop.GLASS - x) * far, shop.W + 8.0)

    def test_the_rates_are_by_iso_code(self):
        src = (HERE.parents[2] / "blender" / "wisselkantoor.py").read_text(encoding="utf-8")
        codes = re.findall(r'\("([A-Z]+)", "[\d,]+", "[\d,]+"\)', src)
        self.assertGreaterEqual(len(codes), 6)
        self.assertTrue(all(len(c) == 3 for c in codes))


if __name__ == "__main__":
    unittest.main()
