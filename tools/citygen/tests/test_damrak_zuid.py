# damned_waters/tools/citygen/tests/test_damrak_zuid.py
# Purpose: the south Damrak's layout (tools/citygen/damrak_zuid.py): from the department store to the exchange's gate, both shops and
# the basin, the Dam chained off, nobody behind the trailer, a camera on every step.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import damrak_zuid as street  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("damrak_zuid", "from_warenhuis")


class DamrakZuidTests(unittest.TestCase):
    def test_there_is_a_way_through(self):
        for name, x, z in (("the store", 0.8, street.STORE), ("the exchange", 19.4, street.GATE), ("the souvenirs", 0.8, street.SOUVENIRS), ("the money changer", 0.8, street.CHANGE), ("the basin", 8.0, 0.6)):
            self.assertTrue(W.near(x, z, 0.7), name)

    def test_the_dam_is_shut(self):
        self.assertFalse([1 for _, j in W.way if j * 0.25 > 69.4])

    def test_the_trailers_doors_face_the_gate(self):
        truck = next(p for p in W.made["props"] if p["type"] == "koelwagen")
        self.assertEqual(truck["yaw"], -90)
        self.assertLess(truck["pos"][2] + truck["size"][0] / 2, street.GATE - 2.5)      # (room to stand between them)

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

    def test_one_light_and_one_against_it(self):
        lights = sorted((l for l in W.made["lights"] if l["blender_power"]), key=lambda l: -l["blender_power"])
        self.assertEqual((lights[0]["kind"], lights[0]["color"]), ("spot", street.COLD))
        self.assertGreater(lights[0]["blender_power"], 3 * lights[1]["blender_power"])
        self.assertTrue(any(l["kind"] == "point" and l["color"][0] > 1.8 * l["color"][2] for l in lights))


if __name__ == "__main__":
    unittest.main()
