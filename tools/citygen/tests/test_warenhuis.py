# damned_waters/tools/citygen/tests/test_warenhuis.py
# Purpose: the ground floor of Warenhuis de Zwerm (tools/citygen/warenhuis.py): the way from the Dam to the staff's doors is open between
# the mannequins, nobody walks through one or up the running stairs, the list on the till counts right, a camera has him all the way.
import copy
import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import warenhuis  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("warenhuis", "from_dam")
STANDING = warenhuis.RANKS + warenhuis.STRAYS


class WarenhuisTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_nobody_walks_through_a_mannequin_or_up_the_stairs(self):
        for x, z, *_ in STANDING:
            self.assertFalse(W.near(x, z, 0.3), (x, z))
        self.assertFalse(W.near(warenhuis.FOOT - 5, warenhuis.STAIRS, 0.6))

    def test_the_list_on_the_till_is_one_short(self):
        text = next(i["text"] for i in W.made["interactables"] if i["id"] == "etalage")
        listed, counted = (int(n) for n in re.findall(r"\d+", text))
        stood = [p for p in W.made["props"] if p["type"] == "hero" and p["name"].startswith("pop_")]
        self.assertEqual((listed, counted), (len(stood), len(stood) + 1))
        self.assertIn("bij_de_parfum", [e["id"] for e in W.made["enemies"]])      # (the one too many)

    def test_no_mannequin_wears_a_real_brand(self):
        self.assertNotIn("pop_m2", [p.get("name") for p in W.made["props"]])

    def test_every_free_column_stands_where_two_beams_cross(self):
        for p in W.made["props"]:
            if p["type"] == "zuil" and not p.get("half"):
                for v, step in ((p["pos"][0], warenhuis.BX), (p["pos"][2], warenhuis.BZ)):
                    self.assertAlmostEqual((v / step + 0.5) % 1.0, 0.5, places=6)

    def test_the_stairs_go_up_through_the_open_coffer(self):
        (i, j), = W.made["manor"]["ceiling"]["open"]
        head = warenhuis.FOOT - 0.4 * warenhuis.STEPS                 # (a step runs 0.4 m)
        self.assertLess(head, (i + 1) * warenhuis.BX)
        self.assertTrue(j * warenhuis.BZ < warenhuis.STAIRS < (j + 1) * warenhuis.BZ)

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.01 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.11, c)
            self.assertGreater(middle, 0.17, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
