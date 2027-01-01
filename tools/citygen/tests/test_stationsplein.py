# damned_waters/tools/citygen/tests/test_stationsplein.py
# Purpose: Stationsplein (tools/citygen/stationsplein.py): the only way to the station is the cut through the wave of bicycles, a camera has him
# all the way, everything he needs is in reach, and the lamp that throws the wave on the station lies where it can.
import copy
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import stationsplein as square  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("stationsplein", "from_damrak")


class StationspleinTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_the_cut_is_the_only_way_through_the_wave(self):
        _, _, z0, z1 = square.WAVE
        across = {i * 0.25 for i, j in W.way if abs(j * 0.25 - (z0 + z1) / 2) < 0.1}
        self.assertTrue(across)
        self.assertTrue(all(square.CUT[0] - 0.3 < x < square.CUT[1] + 0.3 for x in across), sorted(across))

    def test_he_stays_on_the_square(self):
        for x, z in ((8.0, 34.0), (62.0, 36.0), (12.0, 8.0), (52.0, 8.0), (22.0, 54.0), (50.0, 54.0)):
            self.assertFalse(W.near(x, z, 1.0), (x, z))

    def test_the_gap_in_the_bicycles_is_the_gap_he_walks_through(self):
        wave = max((p for p in W.made["props"] if p["type"] == "fietsgolf"), key=lambda p: p["count"])
        turned = sorted(wave["pos"][0] - x for x in wave["gap"])          # (it's turned half round, so its left is our right)
        for a, b in zip(turned, square.CUT):
            self.assertAlmostEqual(a, b, 3)

    def test_the_lamp_lies_lower_than_the_wave_and_looks_at_the_station(self):
        lamp = max(W.made["lights"], key=lambda l: l["blender_power"])
        x, y, z = lamp["pos"]
        self.assertLess(y, 1.0)
        reach = y + (0.7 * square.CREST - y) * z / (z - square.WAVE[2])           # how high on the station (z = 0) the crest's shadow comes
        self.assertTrue(8.0 < reach < 20.0, reach)
        self.assertLessEqual(lamp["radius"], 0.12)
        self.assertLess(math.hypot(x - square.FALLEN[0], z - square.FALLEN[1]), 1.0)

    def test_a_camera_has_him_at_every_step(self):
        self.assertLess(len(W.unseen()), 4)
        self.assertLess(len(W.lost()), 0.02 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.08, c)
            self.assertGreater(middle, 0.11, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_every_view_has_its_own_lamp_on_him(self):
        lamps = [l for l in W.made["lights"] if "for_shot" in l]
        self.assertEqual({l["for_shot"] for l in lamps}, {c["id"] for c in W.made["shots"]})
        self.assertTrue(all(l["blender_power"] == 0.0 and l["people_power"] > 0 for l in lamps))      # (never in the picture)

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in W.spec["interactables"]}, {i["id"] for i in W.made["interactables"]})
        self.assertEqual([e["id"] for e in W.spec["enemies"]], [e["id"] for e in W.made["enemies"]])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
