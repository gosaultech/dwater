# damned_waters/tools/citygen/tests/test_nieuwe_kerk.py
# Purpose: the Nieuwe Kerk (tools/citygen/nieuwe_kerk.py): from the door up the nave, through the screen to the organ, and round by the east
# aisle is open; the beds shut the west one; the hard light comes in from outside; a camera has him all the way.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import nieuwe_kerk  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("nieuwe_kerk", "from_dam")


class NieuweKerkTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_through_the_screen_and_round_by_the_aisle(self):
        for x, z in ((10.0, 12.0), (10.0, 5.0), (16.6, 8.0), (16.6, 27.0), (3.6, 28.6)):
            self.assertTrue(W.near(x, z, 0.5), (x, z))

    def test_the_beds_shut_the_west_aisle(self):
        self.assertFalse(any(i * 0.25 < 4.5 and j * 0.25 < 22 for i, j in W.way))

    def test_he_walks_through_no_bed(self):
        inside = [(x, z) for x, z, *_ in nieuwe_kerk.beds() if W.near(x, z, 0.3)]
        self.assertEqual(inside, [])

    def test_the_lamp_stands_outside_and_comes_in_over_the_sill(self):
        lamp = W.made["lights"][0]
        (x, y, z), (a, b, c) = lamp["pos"], lamp["look_at"]
        t = (nieuwe_kerk.W - x) / (a - x)
        self.assertGreater(x, nieuwe_kerk.W)
        self.assertTrue(3.5 < y + (b - y) * t < 10.0)
        self.assertLess(abs(z + (c - z) * t - 15.0), 1.5)               # the middle of the third bay

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.01 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.1, c)
            self.assertGreater(middle, 0.15, c)

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
