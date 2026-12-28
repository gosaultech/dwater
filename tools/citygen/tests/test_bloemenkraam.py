# damned_waters/tools/citygen/tests/test_bloemenkraam.py
# Purpose: stall four from inside (tools/citygen/bloemenkraam.py): room to walk between the buckets and the bench,
# everything within reach, no walls of its own, and as many wreaths as the story counts.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import bloemenkraam  # noqa: E402, F401
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("bloemenkraam", "from_street")


class BloemenkraamTests(unittest.TestCase):
    def test_he_can_get_about(self):
        for x, z in ((3.5, 4.0), (1.4, 2.6), (4.6, 3.2)):
            self.assertTrue(W.near(x, z, 0.5), (x, z))
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertEqual(W.lost(), [])

    def test_the_glass_is_the_markets(self):
        self.assertFalse(W.made["outdoor"]["rain"])
        self.assertNotIn("bloemenkas", {p["type"] for p in W.made["props"]})

    def test_the_story_counts_the_wreaths_right(self):
        done = [p for p in W.made["props"] if p["type"] == "krans"]
        self.assertEqual(len(done), 10)
        self.assertIn("Ten wreaths", next(i["text"] for i in W.made["interactables"] if i["id"] == "kransen"))

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
