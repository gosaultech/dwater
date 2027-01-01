# damned_waters/tools/citygen/tests/test_beveiliging.py
# Purpose: the guards' room of de Zwerm (tools/citygen/beveiliging.py): everything in it is in reach round the desk and the chair, the
# brightest screen is the one the text is about and stands clear, every picture on a screen exists, a camera has him all the way.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import beveiliging  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("beveiliging", "from_warenhuis")
(RACK,) = [p for p in W.made["props"] if p["type"] == "beeldschermen"]


class BeveiligingTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_the_main_light_stands_before_the_screen_it_comes_from(self):
        lamp, (x, y, z) = W.made["lights"][0], beveiliging.screen(beveiliging.BRIGHT)
        self.assertAlmostEqual(lamp["pos"][0], x)
        self.assertTrue(0 < lamp["pos"][2] - z < 0.12)
        self.assertIn(str(beveiliging.BRIGHT), RACK["views"])
        self.assertNotIn(beveiliging.BRIGHT, RACK["dead"])

    def test_every_picture_on_a_screen_is_there(self):
        for path in RACK["views"].values():
            self.assertTrue((REPO / path).is_file(), path)

    def test_the_pass_lies_on_the_desk(self):
        x, y, z = next(i["pos"] for i in W.made["interactables"] if i["id"] == "staff_pass")
        (desk,) = [p for p in W.made["props"] if p.get("model") == "ph:metal_office_desk"]
        self.assertLess(abs(x - desk["pos"][0]), 0.65)
        self.assertLess(abs(z - desk["pos"][2]), 0.36)
        self.assertAlmostEqual(y, 0.76, places=2)

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.01 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.15, c)
            self.assertGreater(middle, 0.25, c)

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
