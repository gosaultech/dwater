# damned_waters/tools/citygen/tests/test_bloemenmarkt.py
# Purpose: the Bloemenmarkt's layout (tools/citygen/bloemenmarkt.py): the way down the aisle and into stall four, the
# dead where he can't walk over them, a camera on every step, and as many sheets as the story counts.
import copy
import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import bloemenmarkt  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("bloemenmarkt", "from_muntplein")
ROWS = [p for p in W.made["props"] if p["type"] == "opgebaard"]


class BloemenmarktTests(unittest.TestCase):
    def test_the_way_is_open(self):
        for name, x, z in (("back to the Muntplein", 68.5, 6.0), ("stall four", 30.5, 1.0), ("the barriers", 5.6, 5.4)):
            self.assertTrue(W.near(x, z, 0.6), name)

    def test_he_walks_over_nobody(self):
        for p in ROWS:
            self.assertFalse(W.near(p["pos"][0], p["pos"][2], 0.7), p["pos"])
        self.assertFalse(W.near(bloemenmarkt.SUNK, -1.0, 0.8))

    def test_the_story_counts_the_sheets_right(self):
        numbers = {"Thirty": 30, "Fourteen": 14}
        text = next(i["text"] for i in W.made["interactables"] if i["id"] == "opgebaard")
        laid, flat = (numbers[w] for w in re.findall(r"Thirty|Fourteen", text))
        self.assertEqual(sum(p["count"] for p in ROWS), laid)
        self.assertEqual(sum(len(p["risen"]) for p in ROWS), flat)
        for p in ROWS:
            self.assertLess(max(p["risen"]), p["count"])

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.004 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.08, c)
            self.assertGreater(middle, 0.11, c)

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in W.spec["interactables"]}, {i["id"] for i in W.made["interactables"]})
        self.assertEqual([e["id"] for e in W.spec["enemies"]], [e["id"] for e in W.made["enemies"]])


if __name__ == "__main__":
    unittest.main()
