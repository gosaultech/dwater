# damned_waters/tools/citygen/tests/test_station_noord.py
# Purpose: Station Noord (tools/citygen/station_noord.py): he stays on the platform, a camera has him all the way to the gates, there are as many
# beds as the text says, and the water stands between the ground they stand on and their blankets.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import station_noord as place  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("station_noord", "from_metro")


class StationNoordTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.01 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.09, c)
            self.assertGreater(middle, 0.115, c)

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

    def test_there_are_as_many_beds_as_he_counts(self):
        fields = [p for p in W.made["props"] if p["type"] == "veldbedden"]
        self.assertEqual(sum(int(p["size"][0] / 1.5) * int(p["size"][2] / 2.9) for p in fields), 180)
        self.assertEqual(sum("used" in p for p in fields), 1)
        self.assertIn("hundred and eighty", next(i["text"] for i in W.made["interactables"] if i["id"] == "bedden"))

    def test_the_water_is_over_the_ground_and_under_the_blankets(self):
        for p in W.made["props"]:
            if p["type"] == "waterspiegel":
                self.assertTrue(place.FIELD + 0.1 < p["pos"][1] < min(0.0, place.FIELD + 0.44))

    def test_he_never_leaves_the_platform(self):
        self.assertTrue(all(place.EDGE[0] <= i * 0.25 <= place.EDGE[1] for i, _ in W.way))


if __name__ == "__main__":
    unittest.main()
