# damned_waters/tools/citygen/tests/test_metro_rokin.py
# Purpose: the metro's ticket hall (tools/citygen/metro_rokin.py): from the street door to the machines and the gates is open, nobody gets
# past the gates, the light comes up from under the water, a camera has him all the way.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import metro_rokin  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("metro_rokin", "from_street")


class MetroRokinTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_nobody_gets_past_the_gates(self):
        self.assertTrue(W.near(5.75, 5.0, 0.4))
        self.assertFalse(any(i * 0.25 > metro_rokin.GATES - 0.7 for i, _ in W.way))

    def test_the_lamp_is_under_the_water_and_shines_up(self):
        lamp = W.made["lights"][0]
        self.assertLess(lamp["pos"][1], metro_rokin.BRIM)
        self.assertGreater(lamp["look_at"][1], 3.0)

    def test_the_shoes_stand_between_the_gates_and_the_water(self):
        self.assertTrue(metro_rokin.GATES + 0.5 < metro_rokin.ROW[0] < metro_rokin.WELL[0] + 0.3)

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.01 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.11, c)
            self.assertGreater(middle, 0.17, c)

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
