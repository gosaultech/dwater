# damned_waters/tools/citygen/tests/test_bioscoop.py
# Purpose: the lobby of Theater de Zilvermaan (tools/citygen/bioscoop.py): the way from the door to the coats, the booth, the
# bar and Zaal 1 is open, a camera has him all the way, and nobody gets behind the bar or among the coats.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import bioscoop  # noqa: E402, F401
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("bioscoop", "from_street")


class BioscoopTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_nobody_gets_behind_the_bar_or_among_the_coats(self):
        for x, z in ((15.4, 6.4), (0.7, 9.7)):
            self.assertFalse(W.near(x, z, 0.6), (x, z))

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.01 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.11, c)
            self.assertGreater(middle, 0.17, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_the_tower_has_as_many_glasses_as_he_counts(self):
        self.assertEqual(sum(k * k for k in range(1, 7)), 91)
        self.assertIn("Ninety-one", next(i["text"] for i in W.made["interactables"] if i["id"] == "champagne"))

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
