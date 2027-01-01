# damned_waters/tools/citygen/tests/test_damrak_noord.py
# Purpose: the north Damrak's layout (tools/citygen/damrak_noord.py): from the Beurs to the station, the hotel and the last boat, the
# watchers across the water, a camera on every step.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import damrak_noord as street  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("damrak_noord", "from_stationsplein")


class DamrakNoordTests(unittest.TestCase):
    def test_there_is_a_way_through(self):
        for name, x, z in (("the hotel", 0.8, street.HOTEL), ("the last boat", 19.4, street.PONTOON), ("the station", street.GAP, 0.6), ("south", 10.0, 89.4)):
            self.assertTrue(W.near(x, z, 0.8), name)

    def test_the_barriers_are_open_only_where_they_were_dragged_apart(self):
        self.assertEqual([i * 0.25 for i, j in W.way if 1.5 <= j * 0.25 <= 1.75 and abs(i * 0.25 - street.GAP) > 2.8], [])

    def test_somebody_stands_in_every_lit_window_across_the_water_and_in_no_other(self):
        houses = [f for f in W.made["outdoor"]["facades"] if f["facing"] == "west"]
        self.assertGreater(sum(len(f["fine"]["who"]) for f in houses), 40)
        for f in houses:
            self.assertEqual(set(f["fine"]["who"]), set(f["fine"]["lit"]), f["seed"])

    def test_the_old_houses_lean_every_way(self):
        tilts = [f["tilt"] for f in W.made["outdoor"]["facades"] if f["facing"] == "west"]
        self.assertTrue(min(tilts) < -0.4 and max(tilts) > 0.4)
        self.assertTrue(all(a * b < 0 for a, b in zip(tilts, tilts[1:])))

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
        self.assertEqual((lights[0]["kind"], lights[0]["color"]), ("spot", street.COLD))
        self.assertGreater(lights[0]["blender_power"], 3 * lights[1]["blender_power"])
        self.assertTrue(any(l["kind"] == "point" and l["color"][0] > 1.8 * l["color"][2] for l in lights))


if __name__ == "__main__":
    unittest.main()
