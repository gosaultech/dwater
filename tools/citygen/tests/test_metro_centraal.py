# damned_waters/tools/citygen/tests/test_metro_centraal.py
# Purpose: line 52's platform (tools/citygen/metro_centraal.py): he can get on at every open door and off at no other edge, a camera has him
# all the way, there are as many pushchairs as the text says, the drowned train's nose is where its lamp is.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import metro_centraal as place  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("metro_centraal", "from_hal")


class MetroCentraalTests(unittest.TestCase):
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

    def test_he_can_get_on_at_every_open_door_and_nowhere_else(self):
        doors = [i for i in W.made["interactables"] if i.get("board")]
        self.assertEqual(sorted(i["pos"][2] for i in doors), sorted(place.DOORS))
        self.assertEqual({i["target_room"] for i in doors}, {"station_noord"})
        self.assertFalse(any(x * 0.25 < 3.6 or x * 0.25 > 12.4 for x, _ in W.way))          # (and nobody off the platform's edge)

    def test_there_are_nine_pushchairs_and_one_that_fell(self):
        (row,) = [p for p in W.made["props"] if p["type"] == "kinderwagens"]
        self.assertEqual([q[3] for q in row["put"]].count(0), 9)
        self.assertEqual(len(row["put"]), 10)
        self.assertIn("Nine", next(i["text"] for i in W.made["interactables"] if i["id"] == "kinderwagens"))

    def test_the_main_light_is_the_drowned_trains_own(self):
        lamp = max((l for l in W.made["lights"] if "water" not in l), key=lambda l: l["blender_power"])
        self.assertGreater(lamp["pos"][1], place.BLACK)
        self.assertLess(abs(lamp["pos"][0] - place.NOSE[0]) + abs(lamp["pos"][2] - place.NOSE[1]), 2.0)


if __name__ == "__main__":
    unittest.main()
