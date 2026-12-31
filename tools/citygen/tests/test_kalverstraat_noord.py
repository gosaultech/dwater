# damned_waters/tools/citygen/tests/test_kalverstraat_noord.py
# Purpose: the Kalverstraat's north end (tools/citygen/kalverstraat_noord.py): the tree lies across the square, he gets round its foot and
# not through it, and out to the Kalverstraat; a camera has him all the way.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import kalverstraat_noord  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("kalverstraat_noord", "from_dam")


class KalverstraatNoordTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_nobody_walks_through_the_tree(self):
        for t in (0.1, 0.3, 0.5, 0.7, 0.9):
            x, z = kalverstraat_noord.along(t)
            self.assertFalse(W.near(x, z, 0.3), t)

    def test_he_gets_round_its_foot_and_out_to_the_kalverstraat(self):
        x, z = kalverstraat_noord.along(-0.14)
        self.assertTrue(W.near(x, z, 0.5))
        self.assertTrue(W.near(4.0, 24.2, 0.5))

    def test_the_tree_stays_inside_the_square(self):
        for t in (0.0, 1.0):
            x, z = kalverstraat_noord.along(t)
            self.assertTrue(2.0 < x < 20.0 and 2.0 < z < 22.6)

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
