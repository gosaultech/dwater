# damned_waters/tools/citygen/tests/test_rokin_noord.py
# Purpose: the north Rokin's layout (tools/citygen/rokin_noord.py): a way through from the south to the Dam's gap with the police
# post and the metro's hall on it, nobody into the metro's mouth, the ground cut where the water is, a camera on every step.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import rokin_noord as street  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("rokin_noord", "from_rokin_zuid")


class RokinNoordTests(unittest.TestCase):
    def test_there_is_a_way_through(self):
        for name, x, z in (("the Dam", 12.8, 0.8), ("back south", 13.0, 79.2), ("the police post", 25.2, street.POLICE), ("the metro's hall", 25.2, street.METRO)):
            self.assertTrue(W.near(x, z, 0.7), name)

    def test_only_the_gap_gets_you_through_the_armys_line(self):
        self.assertTrue(all(street.GAP - 2.0 < i * 0.25 < street.GAP + 2.0 for i, j in W.way if abs(j * 0.25 - 4.25) < 0.1), [i * 0.25 for i, j in W.way if abs(j * 0.25 - 4.25) < 0.1])

    def test_nobody_walks_on_the_metros_water(self):
        x0, z0, x1, z1 = street.HOLE
        self.assertFalse([1 for i, j in W.way if x0 < i * 0.25 < x1 and z0 < j * 0.25 < z1])

    def test_the_ground_is_open_where_the_water_is_and_nowhere_else(self):
        x0, z0, x1, z1 = street.HOLE
        slabs = [g for g in W.made["outdoor"]["ground"] if g.get("swell")]
        covered = lambda x, z: sum(g["min"][0] < x < g["max"][0] and g["min"][1] < z < g["max"][1] for g in slabs)
        for i in range(52):
            for j in range(160):
                x, z = i * 0.5 + 0.23, j * 0.5 + 0.21
                self.assertEqual(covered(x, z), 0 if x0 < x < x1 and z0 < z < z1 else 1, (x, z))

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.002 * len(W.way), W.lost()[:12])

    def test_left_and_right_never_swap(self):
        for c in W.made["shots"]:
            self.assertLess(c["look_at"][2], c["pos"][2] - 5.0, c["id"])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.08, c)
            self.assertGreater(middle, 0.11, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_the_doors_are_where_the_fronts_have_them(self):
        doors = [o["center"] for o in W.made["walls"]["east"]["openings"] if o["kind"] == "door"]
        for z, d in zip((street.METRO, street.POLICE), doors):
            self.assertAlmostEqual(d, z, 1)

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in W.spec["interactables"]}, {i["id"] for i in W.made["interactables"]})
        self.assertEqual([e["id"] for e in W.spec["enemies"]], [e["id"] for e in W.made["enemies"]])


if __name__ == "__main__":
    unittest.main()
