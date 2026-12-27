# damned_waters/tools/citygen/tests/test_reguliersbreestraat.py
# Purpose: Reguliersbreestraat's layout (tools/citygen/reguliersbreestraat.py): a way through from Rembrandtplein to the Munt
# with the carpet and the two doors on it, the press pen shut, everything within reach, a camera on every step.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import reguliersbreestraat as street  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("reguliersbreestraat", "from_rembrandtplein")


class ReguliersbreestraatTests(unittest.TestCase):
    def test_there_is_a_way_through(self):
        for name, x, z in (("out to the Munt", 0.8, 5.0), ("back to Rembrandtplein", 69.4, 5.0), ("the theatre's door", street.DOOR, 9.4), ("the apotheek's", street.APO, 0.6)):
            self.assertTrue(W.near(x, z, 0.6), name)

    def test_nobody_gets_into_the_press_pen(self):
        self.assertFalse(W.near(17.0, 1.4, 0.8))

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.002 * len(W.way), W.lost()[:12])

    def test_left_and_right_never_swap(self):
        for c in W.made["shots"]:
            self.assertLess(c["look_at"][0], c["pos"][0] - 5.0, c["id"])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.08, c)
            self.assertGreater(middle, 0.11, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_the_doors_are_where_the_fronts_have_them(self):
        for side, x in (("north", street.APO), ("south", street.DOOR)):
            (door,) = [o for o in W.made["walls"][side]["openings"] if o["kind"] == "door"]
            self.assertAlmostEqual(door["center"], x, 1)
        self.assertEqual([f["shop"]["name"] for f in W.made["outdoor"]["facades"] if f.get("shop", {}).get("enter")], ["APOTHEEK DE ZWARTE KAT", "KASSA"])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in W.spec["interactables"]}, {i["id"] for i in W.made["interactables"]})
        self.assertEqual([e["id"] for e in W.spec["enemies"]], [e["id"] for e in W.made["enemies"]])


if __name__ == "__main__":
    unittest.main()
