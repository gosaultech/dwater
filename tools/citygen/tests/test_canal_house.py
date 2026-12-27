# damned_waters/tools/citygen/tests/test_canal_house.py
# Purpose: the vertical slice's rooms (canal_house.py) keep the game's story while their sets change:
# the same ids, texts and doors; every room at the one waterline; no spot or spawn inside something
# solid; and running the generator on its own output changes nothing.
import copy
import json
import math
import re
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parents[2] / "pipeline")]
import canal_house  # noqa: E402
import roomspec  # noqa: E402

ROOMS = ("voorkamer", "gang", "bibliotheek", "herengracht")      # (what lies under them: test_canal_cellars.py)
BASE = {r: json.loads((canal_house.ROOMS / f"{r}.json").read_text(encoding="utf-8")) for r in ROOMS}
MADE = {r: canal_house.make(copy.deepcopy(BASE[r])) for r in BASE}


def inside(p, x, z, grow=0.0):
    """Is (x, z) in a solid prop's footprint?"""
    if p.get("collide", True) is False or "size" not in p:
        return False
    a, (w, _, d) = math.radians(p.get("yaw", 0.0)), p["size"]
    dx, dz = x - p["pos"][0], z - p["pos"][2]
    lx, lz = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a)
    return abs(lx) < w / 2 + grow and abs(lz) < d / 2 + grow


def framed(c, x, z, crop=1.03):
    """Is all of him in this camera's picture, stood at (x, z)? (His boots may go under its edge by `crop`.)"""
    e = np.array(c["pos"], float)
    f = np.array(c["look_at"]) - e
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0])
    r /= np.linalg.norm(r)
    u, t = np.cross(r, f), math.tan(math.radians(c["fov"]) / 2)
    for h in (0.02, 1.8):
        d = np.array([x, h, z]) - e
        w = d @ f
        if w < 0.2 or abs(d @ r) / w / t > 16 / 9 or not -crop < (d @ u) / w / t < 1.0:
            return False
    return True


class CanalHouseTests(unittest.TestCase):
    def test_the_specs_are_valid(self):
        for r, s in MADE.items():
            self.assertEqual(roomspec.validate(s), [], r)

    def test_the_story_is_kept(self):
        for r in BASE:
            strip = lambda s: {i["id"]: {k: v for k, v in i.items() if k not in ("pos", "peek", "radius")} for i in s["interactables"]}
            made, base = strip(MADE[r]), strip(BASE[r])
            self.assertEqual({k: made.get(k) for k in base}, base, r)      # (it may add something to look at: the wall map)
            self.assertEqual(MADE[r]["spawns"], BASE[r]["spawns"], r)

    def test_the_things_close_to_the_lens_are_in_the_ledger(self):
        # Each "hero" prop is something hero_slim.py unpacks, from a model in the ledger fetched with its full textures.
        src = (HERE.parents[2] / "blender" / "hero_slim.py").read_text(encoding="utf-8")
        things = dict(re.findall(r'"(\w+)": dict\(key="(\w+)"', src))
        ledger = json.loads((HERE.parents[2] / "assets" / "models.json").read_text(encoding="utf-8"))
        used = {p["name"] for s in MADE.values() for p in s["props"] if p["type"] == "hero"}
        self.assertTrue(used)
        for name in used:
            self.assertIn(name, things)
            self.assertTrue(ledger[things[name]].get("full"), name)

    def test_every_picture_on_a_wall_exists(self):
        # A mantel's picture is one we paint (tools/art/dutch.py) or one in the photo ledger, never a missing file.
        ours = set(re.findall(r'\("(\w+)", ', (HERE.parents[2] / "art" / "dutch.py").read_text(encoding="utf-8")))
        ledger = set(json.loads((HERE.parents[2] / "assets" / "photos.json").read_text(encoding="utf-8")))
        for r, s in MADE.items():
            for p in s["props"]:
                if p["type"] == "chimneypiece":
                    self.assertIn(p.get("image", "dike_breach"), ours | ledger, r)

    def test_one_waterline(self):
        self.assertEqual({s["flood"] for s in MADE.values()}, {canal_house.FLOOD})

    def test_nobody_starts_inside_the_furniture(self):
        for r, s in MADE.items():
            for name, sp in s["spawns"].items():
                hit = [p["type"] for p in s["props"] if p["pos"][1] < 1.0 and inside(p, sp["pos"][0], sp["pos"][2], 0.25)]
                self.assertEqual(hit, [], f"{r}/{name}")
            for e in s.get("enemies", []):
                hit = [p["type"] for p in s["props"] if p["pos"][1] < 1.0 and inside(p, e["pos"][0], e["pos"][2], 0.2)]
                self.assertEqual(hit, [], f"{r}/{e['id']}")

    def test_the_doorways_line_up(self):
        w = {r: MADE[r]["walls"] for r in ("voorkamer", "gang")}
        ours = w["voorkamer"]["east"]["openings"][0]["center"] + MADE["voorkamer"]["origin"][1]
        theirs = w["gang"]["west"]["openings"][0]["center"] + MADE["gang"]["origin"][1]
        self.assertAlmostEqual(ours, theirs, places=2)

    def test_the_street_front_has_the_parlours_windows(self):
        front = next(f for f in MADE["herengracht"]["outdoor"]["facades"] if f.get("skin_below"))
        street = MADE["herengracht"]["origin"][0] + front["x0"]
        for op, hole in zip(MADE["voorkamer"]["walls"]["south"]["openings"], front["holes"]):
            self.assertAlmostEqual(MADE["voorkamer"]["origin"][0] + op["center"], street + (hole["u0"] + hole["u1"]) / 2, places=2)

    def test_twice_is_the_same_as_once(self):
        for r in MADE:
            self.assertEqual(canal_house.make(copy.deepcopy(MADE[r])), MADE[r], r)


if __name__ == "__main__":
    unittest.main()
