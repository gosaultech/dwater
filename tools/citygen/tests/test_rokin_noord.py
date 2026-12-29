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

    def test_the_flood_wall_holds_the_water_and_everybody_in_it(self):
        mouth = next(p for p in W.made["props"] if p["type"] == "metromond")
        wide, _, long = mouth["size"]
        gate = mouth["gate"]
        self.assertLess(gate["brim"], gate["high"])
        self.assertGreater(gate["brim"], 1.0)                      # (over the street, or there is nothing to see behind the glass)
        for q in gate["crowd"]:
            x, back = q["at"]
            self.assertLess(abs(x), wide / 2 - 0.3, q)             # (nobody through the glass)
            self.assertTrue(-long < back < -0.3, q)
            self.assertLess(q["high"], gate["brim"], q)

    def test_one_light_and_one_against_it(self):
        lights = sorted((l for l in W.made["lights"] if l["blender_power"]), key=lambda l: -l["blender_power"])
        x0, z0, x1, z1 = street.HOLE
        self.assertTrue(x0 < lights[0]["pos"][0] < x1 and z0 < lights[0]["pos"][2] < z1)      # (the strongest is the station's own, under its water)
        self.assertGreater(lights[0]["color"][1], lights[0]["color"][0])
        self.assertTrue(any(l["color"][0] > 2 * l["color"][1] and l["blender_power"] >= 500 for l in lights))
        self.assertFalse([l for l in lights if l["pos"][1] > 9.0], "a light over the roofs washes the street to one grey")

    def test_the_picture_of_the_mouth_has_something_near_the_lens(self):
        import math
        g = next(s for s in W.made["shots"] if s["id"] == "g")
        (x, y, z), (lx, ly, lz) = g["pos"], g["look_at"]
        self.assertTrue(1.2 <= y <= 2.0)
        ahead = math.atan2(lx - x, z - lz)
        half = math.atan(math.tan(math.radians(g["fov"] / 2)) * 16 / 9)
        near = [b for b in street.BROLLIES if 2.0 < math.hypot(b[0] - x, b[1] - z) < 7.0 and abs(math.atan2(b[0] - x, z - b[1]) - ahead) < half]
        self.assertTrue(any(b[6] == "red" for b in near), near)
        self.assertGreaterEqual(len(near), 3)

    def test_the_two_halves_water_meets_and_never_overlaps(self):
        import rokin_zuid  # noqa: F401
        south = canal_house.make(json.loads((HERE.parents[3] / "game/data/rooms/rokin_zuid.json").read_text(encoding="utf-8")))
        edge = 0.15                                           # (manor.film lays each sheet this much wider than its box)
        ours, theirs = W.made["manor"]["water_box"][1][1] + edge, south["manor"]["water_box"][0][1] + street.D - edge
        self.assertAlmostEqual(ours, theirs, 3)               # (two sheets one on the other: light goes through both, twice, and the road is black)

    def test_every_view_has_its_own_lamp_on_him(self):
        shots, lamps = {c["id"] for c in W.made["shots"]}, [l for l in W.made["lights"] if "for_shot" in l]
        self.assertEqual({l["for_shot"] for l in lamps}, shots)
        self.assertTrue(all(l["blender_power"] == 0.0 and l["people_power"] > 0 for l in lamps))      # (never in the picture)
        self.assertFalse([l for l in W.made["lights"][:4] if "for_shot" in l])                        # (those have their shadows measured)

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in W.spec["interactables"]}, {i["id"] for i in W.made["interactables"]})
        self.assertEqual([e["id"] for e in W.spec["enemies"]], [e["id"] for e in W.made["enemies"]])


if __name__ == "__main__":
    unittest.main()
