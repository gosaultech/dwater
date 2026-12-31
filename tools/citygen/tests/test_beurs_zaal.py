# damned_waters/tools/citygen/tests/test_beurs_zaal.py
# Purpose: the exchange's hall (tools/citygen/beurs_zaal.py): a way round every field of the dead, nobody treading on them, one of
# the wrappings empty, a camera on every step.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import beurs_zaal as hall  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("beurs_zaal", "from_damrak")


class BeursZaalTests(unittest.TestCase):
    def test_there_is_a_way_through(self):
        for name, x, z in (("the gate", 0.6, hall.GATE), ("the middle", 11.0, 12.0), ("the west arcade", 2.0, 20.0), ("the east arcade", 20.0, 20.0), ("the empty one", 6.6, 16.0)):
            self.assertTrue(W.near(x, z, 0.7), name)

    def test_nobody_treads_on_the_dead(self):
        for p in (p for p in W.made["props"] if p["type"] == "baren" and not p["yaw"]):
            (x, _, z), (w, _, d) = p["pos"], p["size"]
            self.assertFalse([1 for i, j in W.way if abs(i * 0.25 - x) < w / 2 and abs(j * 0.25 - z) < d / 2], p["pos"])

    def test_every_one_of_them_has_a_number_of_their_own(self):
        taken = []
        for p in (p for p in W.made["props"] if p["type"] == "baren"):
            taken += range(p["from"], p["from"] + p["rows"] * p["abreast"])
        self.assertEqual(len(taken), len(set(taken)))
        self.assertGreater(len(taken), 130)

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.002 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.07, c)
            self.assertGreater(middle, 0.1, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_the_main_light_comes_through_the_roof(self):
        lights = sorted((l for l in W.made["lights"] if l["blender_power"]), key=lambda l: -l["blender_power"])
        x, y, z = lights[0]["pos"]
        self.assertGreater(y, hall.H)
        a = lights[0]["look_at"]
        self.assertGreater(y + (a[1] - y) * -x / (a[0] - x), hall.H)       # (over the west wall, not through it)


if __name__ == "__main__":
    unittest.main()
