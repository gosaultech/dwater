# damned_waters/tools/citygen/tests/test_politiepost.py
# Purpose: the police post (tools/citygen/politiepost.py): from the street door round the counter to the bars and into the armoury's cage is
# open, nobody gets behind the bars, the searchlight stands behind them and shines out, a camera has him all the way.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import politiepost  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("politiepost", "from_street")


class PolitiepostTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_nobody_gets_in_among_the_cells(self):
        self.assertNotIn("door", [o["kind"] for o in W.made["walls"]["east"]["openings"]])
        self.assertTrue(W.near(9.3, politiepost.GATE, 0.4))

    def test_the_cage_is_walked_into_by_its_door(self):
        self.assertTrue(W.near(8.4, 8.6, 0.4))
        self.assertFalse(W.near(politiepost.CAGE[0], 8.4, 0.3))

    def test_the_searchlight_shines_out_through_the_bars(self):
        lamp = W.made["lights"][0]
        self.assertGreater(lamp["pos"][0], politiepost.W)
        self.assertLess(lamp["look_at"][0], politiepost.W)
        t = (politiepost.W - lamp["pos"][0]) / (lamp["look_at"][0] - lamp["pos"][0])
        z = lamp["pos"][2] + t * (lamp["look_at"][2] - lamp["pos"][2])
        self.assertLess(abs(z - politiepost.GATE), politiepost.WIDE / 2)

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
