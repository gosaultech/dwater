# damned_waters/tools/citygen/tests/test_muntplein.py
# Purpose: Muntplein's layout (tools/citygen/muntplein.py): its three ways out reachable round the wreck and the bell,
# everything he needs within reach, a camera on every step, and nothing left standing where the picture shows otherwise.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import muntplein  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("muntplein", "from_reguliersbreestraat")


class MuntpleinTests(unittest.TestCase):
    def test_every_way_out_is_open(self):
        for name, x, z in (("the Bloemenmarkt", 1.2, 30.0), ("Rokin", 31.0, 1.8), ("the Kalverstraat", 1.8, 2.0), ("the Reguliersbreestraat", 42.5, 18.7)):
            self.assertTrue(W.near(x, z, 0.5), name)

    def test_he_cannot_walk_through_the_wreck_or_the_bell(self):
        for x in (-3.0, 0.0, 3.0, 5.5):
            p = muntplein.on_heli(x, 1.5, 0.0)
            self.assertFalse(W.near(p[0], p[2], 0.8), (x, p))
        self.assertFalse(W.near(*muntplein.BELL, 0.9))
        self.assertFalse(W.near(*muntplein.TOWER, 2.5))

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.002 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.07, c)
            self.assertGreater(middle, 0.10, c)      # (from the window over the queue he's small, and meant to be)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_the_paving_covers_the_square_once(self):
        ground = [g for g in W.made["outdoor"]["ground"] if g["name"] != "kerb_stone"]
        for i in range(88):
            for j in range(72):
                x, z = (i + 0.5) / 2, (j + 0.5) / 2
                on = [g["name"] for g in ground if g["min"][0] <= x < g["max"][0] and g["min"][1] <= z < g["max"][1]]
                self.assertEqual(len(on), 1, (x, z, on))

    def test_the_fire_is_on_the_wreck(self):
        fire = next(f for f in W.made["fx"] if f["kind"] == "fire")
        x, _, z = fire["pos"]
        self.assertLess(abs(x - muntplein.HELI["pos"][0]) + abs(z - muntplein.HELI["pos"][2]), 6.0)
        self.assertGreater(fire["pos"][1], 1.0)

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in W.spec["interactables"]}, {i["id"] for i in W.made["interactables"]})
        self.assertEqual([e["id"] for e in W.spec["enemies"]], [e["id"] for e in W.made["enemies"]])


if __name__ == "__main__":
    unittest.main()
