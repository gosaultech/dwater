# damned_waters/tools/citygen/tests/test_kalversteeg.py
# Purpose: the Kalversteeg (tools/citygen/kalversteeg.py): the lane is open from end to end past the kitchen's door, he can't walk into the
# kitchen, its strip of wall fits between its neighbours, a camera has him all the way.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import kalversteeg  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("kalversteeg", "from_muntplein")


class KalversteegTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_the_lane_is_open_from_end_to_end(self):
        self.assertTrue(W.near(0.4, 2.0, 0.5))
        self.assertTrue(W.near(20.4, 1.7, 0.5))

    def test_the_wall_with_the_door_fills_the_gap_between_the_fronts(self):
        west, east = sorted(W.made["outdoor"]["facades"], key=lambda f: f["x0"])
        self.assertAlmostEqual(west["x1"], kalversteeg.KITCHEN - kalversteeg.WIDE / 2)
        self.assertAlmostEqual(east["x0"], kalversteeg.KITCHEN + kalversteeg.WIDE / 2)

    def test_nobody_walks_into_the_kitchen(self):
        self.assertFalse(any(j < 0 for _, j in W.way))

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.02 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.09, c)
            self.assertGreater(middle, 0.13, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
