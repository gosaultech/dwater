# damned_waters/tools/citygen/tests/test_centraal_hal.py
# Purpose: the hall of Centraal Station (tools/citygen/centraal_hal.py): the way from the square to the escalators is open and goes through the
# gates, a camera has him all the way, the train comes in through the window that is broken for it.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import centraal_hal as place  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("centraal_hal", "from_square")


class CentraalHalTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.01 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.09, c)
            self.assertGreater(middle, 0.115, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_every_view_has_its_own_lamp_on_him(self):
        lamps = [l for l in W.made["lights"] if "for_shot" in l]
        self.assertEqual({l["for_shot"] for l in lamps}, {c["id"] for c in W.made["shots"]})
        self.assertTrue(all(l["blender_power"] == 0.0 and l["people_power"] > 0 for l in lamps))      # (never in the picture)

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in W.spec["interactables"]}, {i["id"] for i in W.made["interactables"]})
        self.assertEqual([e["id"] for e in W.spec["enemies"]], [e["id"] for e in W.made["enemies"]])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_the_way_on_goes_through_the_gap_in_the_gates(self):
        across = [i * 0.25 for i, j in W.way if abs(j * 0.25 - place.GATES) < 0.2]
        self.assertTrue(across)
        self.assertTrue(all(9.0 < x < 14.4 for x in across), sorted(set(across)))

    def test_the_train_lines_up_with_the_window_it_broke(self):
        import math
        (t,) = [p for p in W.made["props"] if p["type"] == "treinstel"]
        a = math.radians(-t["yaw"])
        at_wall = t["pos"][0] - math.cos(a) / math.sin(a) * t["pos"][2]                    # where its middle line crosses the north wall (z = 0)
        self.assertLess(abs(at_wall - place.HOLE), 0.8)

    def test_the_main_light_is_the_trains_own_lamps(self):
        x, y, z = W.made["lights"][0]["pos"]
        self.assertLess(abs(x - place.NOSE[0]) + abs(z - place.NOSE[1]), 2.0)
        self.assertLess(y, 2.0)


if __name__ == "__main__":
    unittest.main()
