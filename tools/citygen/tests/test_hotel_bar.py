# damned_waters/tools/citygen/tests/test_hotel_bar.py
# Purpose: the bar of the Hotel de IJ (tools/citygen/hotel_bar.py): round the glasses on the floor and in behind the counter is open,
# nobody treads on them, the light comes in from the street, a camera has him all the way.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import hotel_bar  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("hotel_bar", "from_street")


class HotelBarTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_round_to_the_table_and_in_behind_the_bar(self):
        for x, z in ((10.0, 5.7), (5.0, 3.5), (2.2, 5.6), (4.2, 1.0)):
            self.assertTrue(W.near(x, z, 0.5), (x, z))

    def test_nobody_treads_on_the_glasses(self):
        x, z, w, d = hotel_bar.RING
        self.assertFalse(any(abs(i * 0.25 - x) < w / 2 and abs(j * 0.25 - z) < d / 2 for i, j in W.way))

    def test_the_lamp_stands_in_the_street(self):
        self.assertGreater(W.made["lights"][0]["pos"][0], hotel_bar.W + 3)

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
