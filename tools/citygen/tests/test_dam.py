# damned_waters/tools/citygen/tests/test_dam.py
# Purpose: the Dam's layout (tools/citygen/dam.py): a way from the Rokin to the Kalverstraat, the church and the department store,
# Damrak shut, the ground whole, the landmarks where the Rokin's approved pictures have them, a camera on every step.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import dam as square  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("dam", "from_rokin")


class DamTests(unittest.TestCase):
    def test_there_is_a_way_through(self):
        for name, x, z in (("back to the Rokin", 47.0, 69.2), ("the Kalverstraat", 5.4, 69.2), ("the church", square.KERK, 0.8), ("the department store", square.ZWERM, 0.8)):
            self.assertTrue(W.near(x, z, 0.7), name)

    def test_damrak_is_shut(self):
        self.assertFalse(W.near(72.0, 0.8, 6.0))

    def test_the_ground_is_whole(self):
        slabs = [g for g in W.made["outdoor"]["ground"] if g.get("swell")]
        for i in range(90):
            for j in range(70):
                x, z = i + 0.23, j + 0.21
                self.assertEqual(sum(g["min"][0] < x < g["max"][0] and g["min"][1] < z < g["max"][1] for g in slabs), 1, (x, z))

    def test_the_landmarks_stay_where_the_rokin_sees_them(self):
        at = {p["type"]: p["pos"] for p in W.made["props"]}
        self.assertEqual(at["ferris_wheel"], [20.0, 0.0, 22.0])
        self.assertEqual(at["draaimolen"], [40.0, 0.0, 47.0])
        self.assertEqual((at["paleis_dam"], at["nieuwe_kerk"]), ([0.0, 0.0, 64.0], [6.0, 0.0, 0.0]))

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.002 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.055, c)
            self.assertGreater(middle, 0.07 if c == "k" else 0.095, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_one_light_and_what_the_fair_left_on(self):
        lights = sorted((l for l in W.made["lights"] if l["blender_power"]), key=lambda l: -l["blender_power"])
        self.assertEqual((lights[0]["kind"], lights[0]["color"]), ("spot", square.COLD))
        self.assertGreater(lights[0]["blender_power"], 3 * lights[1]["blender_power"])
        self.assertTrue(any(l["color"][0] > 1.8 * l["color"][2] and l["blender_power"] >= 1000 for l in lights))


if __name__ == "__main__":
    unittest.main()
