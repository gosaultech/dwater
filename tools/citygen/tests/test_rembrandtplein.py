# damned_waters/tools/citygen/tests/test_rembrandtplein.py
# Purpose: Rembrandtplein's layout (tools/citygen/rembrandtplein.py): the way through from Thorbeckeplein to the
# Reguliersbreestraat, the hole and the back of the tram shut off, everything he needs within reach, a camera on every step,
# and the ground and its hole meeting without a gap.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import rembrandtplein  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("rembrandtplein", "from_thorbeckeplein")


class RembrandtpleinTests(unittest.TestCase):
    def test_there_is_a_way_through(self):
        self.assertTrue(W.near(2.5, 5.0, 0.4), "out to the Reguliersbreestraat")
        self.assertTrue(W.near(32.0, 49.0, 0.6), "back to Thorbeckeplein")

    def test_nobody_gets_where_the_picture_ends(self):
        for name, x, z in (("the hole", 49.5, 24.0), ("behind the tram", 34.0, 3.0), ("the east side", 52.0, 40.0), ("the south-west", 8.0, 36.0), ("the tram's tail", 50.0, 12.0)):
            self.assertFalse(W.near(x, z, 1.5), name)

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.002 * len(W.way), W.lost()[:12])      # (a corner behind a table)

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.08, c)
            self.assertGreater(middle, 0.11, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_the_paving_goes_round_the_hole_and_nowhere_else(self):
        ground = [g for g in W.made["outdoor"]["ground"] if g["name"] != "kerb_stone"]
        x0, z0, x1, z1 = rembrandtplein.HOLE
        for i in range(120):
            for j in range(100):
                x, z = (i + 0.5) / 2, (j + 0.5) / 2
                on = [g["name"] for g in ground if g["min"][0] <= x < g["max"][0] and g["min"][1] <= z < g["max"][1]]
                self.assertEqual(len(on), 0 if x0 < x < x1 and z0 < z < z1 else 1, (x, z, on))

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in W.spec["interactables"]}, {i["id"] for i in W.made["interactables"]})
        self.assertEqual([e["id"] for e in W.spec["enemies"]], [e["id"] for e in W.made["enemies"]])


if __name__ == "__main__":
    unittest.main()
