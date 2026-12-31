# damned_waters/tools/citygen/tests/test_rondvaartboot.py
# Purpose: the last boat's layout (tools/citygen/rondvaartboot.py): over the plank, aft and forward between the tables, a life jacket on
# the seats, a camera on every step.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import rondvaartboot as boat  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("rondvaartboot", "from_damrak")


class RondvaartbootTests(unittest.TestCase):
    def test_he_can_walk_it_from_the_last_table_to_the_wheel(self):
        for name, x, z in (("the plank", 0.4, boat.DOOR), ("aft", boat.MID, 3.0), ("the wheel", 3.6, 15.4)):
            self.assertTrue(W.near(x, z, 0.7), name)

    def test_nobody_walks_through_a_table(self):
        for z, side in boat.tables():
            self.assertFalse(W.near(boat.MID + side * 1.4, z, 0.3), (z, side))

    def test_the_vests_lie_on_seats(self):
        vests = [p for p in W.made["props"] if p.get("name") == "life_vest" and p["pos"][1] > 0.3]
        self.assertGreater(len(vests), 20)
        for v in vests:
            self.assertGreater(abs(v["pos"][0] - boat.MID), boat.AISLE)

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.002 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.06, c)
            self.assertGreater(middle, 0.085, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_one_light_and_one_against_it(self):
        lights = sorted((l for l in W.made["lights"] if l["blender_power"]), key=lambda l: -l["blender_power"])
        self.assertEqual((lights[0]["kind"], lights[0]["color"]), ("spot", boat.COLD))
        self.assertTrue(all(l["color"] == boat.WARM for l in lights[1:]))


if __name__ == "__main__":
    unittest.main()
