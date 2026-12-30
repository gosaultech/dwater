# damned_waters/tools/citygen/tests/test_rokin_zuid.py
# Purpose: the south Rokin's layout (tools/citygen/rokin_zuid.py): a way through from the Muntplein to the hotel's door and the
# north, nobody up the museum's steps or into the basin, everything within reach, a camera on every step.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import rokin_zuid as street  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("rokin_zuid", "from_muntplein")


class RokinZuidTests(unittest.TestCase):
    def test_there_is_a_way_through(self):
        for name, x, z in (("north", 13.0, 0.8), ("back to the Muntplein", 13.0, 79.2), ("the hotel's door", 25.2, street.HOTEL)):
            self.assertTrue(W.near(x, z, 0.6), name)

    def test_nobody_gets_inside_the_museum_or_into_the_basin(self):
        self.assertFalse(W.near(25.4, street.MUSEUM, 1.0))
        self.assertTrue(all(i * 0.25 > 0.3 for i, _ in W.way))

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
            self.assertGreater(middle, 0.09 if c == "b" else 0.11, c)      # (b is the picture of the place: the women, the museum, him between)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_the_hotels_door_is_where_its_front_has_it(self):
        (door,) = [o for o in W.made["walls"]["east"]["openings"] if o["kind"] == "door"]
        self.assertAlmostEqual(door["center"], street.HOTEL, 2)

    def test_the_museum_stands_where_the_collider_and_the_steps_do(self):
        (m,) = [f for f in W.made["outdoor"]["facades"] if f.get("classic")]
        self.assertAlmostEqual((m["z0"] + m["z1"]) / 2, street.MUSEUM)

    def test_the_boat_is_down_and_her_lamps_are_under_the_water(self):
        lamps = W.made["outdoor"]["canals"][0]["surface"]["lamps"]
        for x, z, far, strength in lamps:
            self.assertLess(abs(x - street.BOAT[0]), 1.0)
            self.assertLess(abs(z - street.BOAT[2]), 7.0)
        self.assertLess(street.BOAT[1] + 1.3, street.CANAL)           # (her tables, under)
        self.assertGreater(street.BOAT[1] + 2.55, street.CANAL)       # (her roof, not)

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_each_part_has_a_light_of_its_own_and_none_hangs_over_the_roofs(self):
        lights = W.made["lights"]
        self.assertFalse([l for l in lights if l["pos"][1] > 9.0], "a light over the roofs washes the street to one grey")
        cold, warm = lights[0]["color"], lights[1]["color"]
        self.assertGreater(cold[2], cold[0])                          # the taxi's headlamps, against
        self.assertGreater(warm[0], 2 * warm[1])                      # the boat on fire
        self.assertEqual(lights[1]["spare"], ["air"])                 # (a fire throws no projector's beam)
        (boat,) = [p for p in W.made["props"] if p["type"] == "glass_boat" and p.get("burning")]
        self.assertLess(abs(lights[1]["pos"][2] - boat["pos"][2]), 8.0)      # (its light comes from the boat: she's sixteen metres long)

    def test_every_view_has_its_own_lamp_on_him(self):
        shots, lamps = {c["id"] for c in W.made["shots"]}, [l for l in W.made["lights"] if "for_shot" in l]
        self.assertEqual({l["for_shot"] for l in lamps}, shots)
        self.assertTrue(all(l["blender_power"] == 0.0 and l["people_power"] > 0 for l in lamps))      # (never in the picture)
        self.assertFalse([l for l in W.made["lights"][:4] if "for_shot" in l])                        # (those have their shadows measured)

    def test_the_boat_burns_on_film_in_every_view_that_sees_her(self):
        (boat,) = [p for p in W.made["props"] if p["type"] == "glass_boat" and p.get("burning")]
        (fire,) = [f for f in W.made["fx"] if f["kind"] == "film"]
        self.assertEqual([fire["pos"][0], fire["pos"][2], fire["yaw"]], [boat["pos"][0], boat["pos"][2], boat["yaw"]])
        plates = HERE.parents[3] / "game" / "assets" / "rooms" / "rokin_zuid"
        seen = []
        for reel in sorted(plates.glob("*_vuur.json")):               # (tools/art/vuur.py)
            r, shot = json.loads(reel.read_text()), reel.name.split("_")[0]
            seen.append(shot)
            self.assertEqual(len(r["bright"]), r["frames"], shot)
            for part, sheet in (("flame", "vlam"), ("smoke", "rook")):
                self.assertGreaterEqual(r[part]["cols"] * r[part]["rows"], r["frames"], shot)
                self.assertTrue((plates / f"{shot}_{sheet}.jpg").exists(), shot)
        self.assertEqual(seen, ["a", "c", "g", "i", "j"])

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in W.spec["interactables"]}, {i["id"] for i in W.made["interactables"]})
        self.assertEqual([e["id"] for e in W.spec["enemies"]], [e["id"] for e in W.made["enemies"]])


if __name__ == "__main__":
    unittest.main()
