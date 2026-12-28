# damned_waters/tools/citygen/tests/test_thorbeckeplein.py
# Purpose: Thorbeckeplein's layout (tools/citygen/thorbeckeplein.py): there is one way through it, from the
# Herengracht to Rembrandtplein, wide enough to walk; the ground behind the boat is shut off; everything to
# pick up, read or fight stands where he can get at it, and some camera sees every step of the way.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import canal_house  # noqa: E402
import thorbeckeplein  # noqa: E402
from walked import Walk  # noqa: E402
from test_canal_house import framed, inside  # noqa: E402

SPEC = json.loads((canal_house.ROOMS / "thorbeckeplein.json").read_text(encoding="utf-8"))
MADE = canal_house.make(copy.deepcopy(SPEC))
STEP, BODY = 0.25, 0.36                    # the grid he's walked over, and half his width
SOLID = [p for p in MADE["props"] if p.get("collide", True) and p.get("size")]


def free(x, z):
    (x0, z0), (x1, z1) = MADE["bounds"]["min"], MADE["bounds"]["max"]
    return x0 + BODY < x < x1 - BODY and z0 < z < z1 - BODY and not any(inside(p, x, z, BODY) for p in SOLID)


def flood(x, z):
    at = (round(x / STEP), round(z / STEP))
    seen, todo = {at}, [at]
    while todo:
        i, j = todo.pop()
        for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if q not in seen and free(q[0] * STEP, q[1] * STEP):
                seen.add(q)
                todo.append(q)
    return seen


WAY = flood(*(MADE["spawns"]["from_herengracht"]["pos"][k] for k in (0, 2)))
near = lambda x, z, r: any((i * STEP - x) ** 2 + (j * STEP - z) ** 2 < r * r for i, j in WAY)


class ThorbeckepleinTests(unittest.TestCase):
    def test_what_lies_under_a_street_never_shows_through_the_next_ones_paving(self):
        """(Rembrandtplein's slab came up through the dips in this square's road: black, for no lamp here lights it.)"""
        import by_hand
        ground = [g for r in by_hand.ROOMS for g in (json.loads((canal_house.ROOMS / f"{r}.json").read_text(encoding="utf-8")).get("outdoor") or {}).get("ground", [])]
        under = [g["y"] for g in ground if g["name"].startswith("under_")]
        self.assertTrue(under)
        self.assertLess(max(under), min(g["y"] - g["swell"] for g in ground if g.get("swell")))

    def test_there_is_a_way_through(self):
        x, _, z = MADE["spawns"]["from_rembrandtplein"]["pos"]
        self.assertTrue(near(x, z, 0.4))
        self.assertTrue(any(j * STEP < 0.5 for _, j in WAY), "out to Rembrandtplein")
        self.assertTrue(near(0.5, 61.0, 0.5), "back to the Herengracht")

    def test_nobody_gets_behind_the_boat(self):
        for x, z in ((21.5, 45.0), (18.0, 61.0), (22.0, 57.0)):
            self.assertFalse(near(x, z, 0.5), (x, z))

    def test_everything_he_needs_is_in_reach(self):
        for i in MADE["interactables"]:
            self.assertTrue(near(i["pos"][0], i["pos"][2], i["radius"] * 0.9), i["id"])
        for e in MADE["enemies"]:
            self.assertTrue(near(e["pos"][0], e["pos"][2], 0.3), e["id"])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in Walk("thorbeckeplein", "from_herengracht").tall().items():
            self.assertGreater(least, 0.08, c)
            self.assertGreater(middle, 0.11, c)

    def test_a_camera_sees_every_step(self):
        zones = [(c["zone"]["min"], c["zone"]["max"]) for c in MADE["shots"]]
        for i, j in WAY:
            x, z = i * STEP, j * STEP
            self.assertTrue(any(a[0] <= x <= b[0] and a[1] <= z <= b[1] for a, b in zones), (x, z))

    def test_he_is_in_the_picture_at_every_step(self):
        lost = 0
        for i, j in WAY:
            x, z = i * STEP, j * STEP
            seen = [c for c in MADE["shots"] if all(c["zone"]["min"][k] <= v <= c["zone"]["max"][k] for k, v in enumerate((x, z)))]
            lost += not any(framed(c, x, z) for c in seen)
        self.assertLess(lost, 0.002 * len(WAY))      # (a corner behind a table)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(Walk("thorbeckeplein", "from_herengracht").bodies(), [])

    def test_no_camera_stands_in_anything(self):
        for c in MADE["shots"]:
            for p in SOLID:
                if p["pos"][1] + p["size"][1] > c["pos"][1]:
                    self.assertFalse(inside(p, c["pos"][0], c["pos"][2], 0.15), (c["id"], p["type"]))

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(MADE))), json.dumps(MADE))

    def test_the_story_is_all_still_there(self):
        self.assertLessEqual({i["id"] for i in SPEC["interactables"]}, {i["id"] for i in MADE["interactables"]})
        self.assertEqual([e["id"] for e in SPEC["enemies"]], [e["id"] for e in MADE["enemies"]])


if __name__ == "__main__":
    unittest.main()
