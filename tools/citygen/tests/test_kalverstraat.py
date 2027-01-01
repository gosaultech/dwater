# damned_waters/tools/citygen/tests/test_kalverstraat.py
# Purpose: the Kalverstraat (tools/citygen/kalverstraat.py): there is one way past the organ and it is wide enough, the music leaves by
# that way, every shop he goes into can be reached, no real brand hangs over a door, a camera has him all the way and always looks south.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import kalverstraat  # noqa: E402
import canal_house  # noqa: E402
from walked import STEP, Walk  # noqa: E402

W = Walk("kalverstraat", "from_noord")


class KalverstraatTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_there_is_one_way_past_the_organ_on_its_west_end(self):
        z = round(kalverstraat.ORGAN[1] / STEP)
        xs = sorted(i * STEP for i, j in W.way if j == z)
        self.assertGreater(len(xs) * STEP, 0.9)
        self.assertLess(xs[-1], 3.4)

    def test_he_gets_to_the_alley_and_back_from_every_shop(self):
        for name in W.made["spawns"]:
            x, _, z = W.made["spawns"][name]["pos"]
            self.assertTrue(W.near(x, z, 0.4), name)

    def test_the_music_comes_out_of_the_organ(self):
        (book,) = [p for p in W.made["props"] if p["type"] == "orgelboek"]
        x, _, z = book["from"]
        self.assertLess(abs(x - kalverstraat.ORGAN[0]), 2.0)
        self.assertLess(abs(z - kalverstraat.ORGAN[1]), 1.0)

    def test_no_name_over_a_door_is_a_real_one(self):
        names = " ".join(f["shop"]["name"] + " " + f["shop"].get("blade", "") for f in W.made["outdoor"]["facades"])
        self.assertNotIn("H&", names)

    def test_every_camera_looks_south(self):
        for c in W.made["shots"]:
            self.assertGreater(c["look_at"][2] - c["pos"][2], 10.0, c["id"])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.012 * len(W.way), W.lost()[:12])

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
