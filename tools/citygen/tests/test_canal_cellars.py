# damned_waters/tools/citygen/tests/test_canal_cellars.py
# Purpose: the rooms under the canal house (canal_cellars.py) keep the game's story while their sets change:
# the same ids, items and doors; no spot, spawn or enemy inside something solid; a way through each room for him;
# the lamps where their light is; and running the generator on its own output changes nothing.
import collections
import copy
import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1]), str(HERE.parents[2] / "pipeline")]
import canal_cellars  # noqa: E402
import canal_house  # noqa: E402
import roomspec  # noqa: E402
from test_canal_house import framed, inside  # noqa: E402

ROOMS = ("souterrain", "kelder", "waterpoort")
BASE = {r: json.loads((canal_house.ROOMS / f"{r}.json").read_text(encoding="utf-8")) for r in ROOMS}
MADE = {r: canal_house.make(copy.deepcopy(BASE[r])) for r in ROOMS}
BODY = 0.27      # m: how wide of a thing his middle has to pass


def walk(s, a, b, near, step=0.1):
    """Can he get from a to within `near` metres of b (x, z) round everything solid?"""
    (x0, z0), (x1, z1) = s["bounds"]["min"], s["bounds"]["max"]
    free = lambda x, z: x0 + BODY <= x <= x1 - BODY and z0 + BODY <= z <= z1 - BODY and not any(inside(p, x, z, BODY) for p in s["props"])
    cell = lambda p: (round(p[0] / step), round(p[1] / step))
    todo, seen, goal = collections.deque([cell(a)]), {cell(a)}, b
    while todo:
        i, j = todo.popleft()
        if (i * step - goal[0]) ** 2 + (j * step - goal[1]) ** 2 < near ** 2:
            return True
        for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if q not in seen and free(q[0] * step, q[1] * step):
                seen.add(q)
                todo.append(q)
    return False


class CanalCellarTests(unittest.TestCase):
    def test_the_specs_are_valid(self):
        for r, s in MADE.items():
            self.assertEqual(roomspec.validate(s), [], r)

    def test_the_story_is_kept(self):
        strip = lambda s: {i["id"]: {k: v for k, v in i.items() if k not in ("pos", "peek", "radius", "text")} for i in s["interactables"]}
        for r in ROOMS:
            self.assertEqual(strip(MADE[r]), strip(BASE[r]), r)
            self.assertEqual(MADE[r]["spawns"], BASE[r]["spawns"], r)
            self.assertEqual(MADE[r]["enemies"], BASE[r]["enemies"], r)

    def test_nobody_stands_inside_anything(self):
        for r, s in MADE.items():
            spots = [("spawn " + k, v["pos"]) for k, v in s["spawns"].items()] + [(e["id"], e["pos"]) for e in s["enemies"]]
            for name, (x, _, z) in spots:
                for p in s["props"]:
                    self.assertFalse(inside(p, x, z, 0.05), f"{r}: {name} in {p['type']} {p.get('model', '')}")

    def test_he_can_reach_every_door_and_thing(self):
        for r, s in MADE.items():
            start = next(iter(s["spawns"].values()))["pos"]
            for i in s["interactables"]:
                self.assertTrue(walk(s, (start[0], start[2]), (i["pos"][0], i["pos"][2]), i["radius"]), f"{r}: {i['id']}")

    def test_every_lamp_hangs_where_its_light_is(self):
        for r, s in MADE.items():
            for p in s["props"]:
                if p["type"] == "lantern":
                    self.assertTrue(any(q["kind"] == "point" and abs(q["pos"][0] - p["pos"][0]) < 0.05 and abs(q["pos"][2] - p["pos"][2]) < 0.05 for q in s["lights"]), r)

    def test_he_is_in_the_picture_wherever_he_stands(self):
        """Each camera films the far half of the room, not the half it hangs in."""
        for r, s in MADE.items():
            (x0, z0), (x1, z1) = s["bounds"]["min"], s["bounds"]["max"]
            for i in range(int((x1 - x0) / 0.3)):
                for j in range(int((z1 - z0) / 0.3)):
                    x, z = x0 + 0.36 + i * 0.3, z0 + 0.36 + j * 0.3
                    if x > x1 - 0.36 or z > z1 - 0.36 or any(inside(p, x, z, 0.34) for p in s["props"]):
                        continue
                    seen = [c for c in s["shots"] if all(c["zone"]["min"][k] <= v <= c["zone"]["max"][k] for k, v in enumerate((x, z)))]
                    self.assertTrue(any(framed(c, x, z, crop=1.15) for c in seen), (r, x, z))

    def test_the_props_and_pictures_exist(self):
        src = (HERE.parents[2] / "blender" / "cellar.py").read_text(encoding="utf-8")
        ours = set(re.findall(r'"(\w+)": \w+[,}\n]', src[src.index("PROPS = {"):]))
        ledger = json.loads((HERE.parents[2] / "assets" / "photos.json").read_text(encoding="utf-8"))
        elsewhere = {"model", "flotsam", "sandbags", "towels", "papers", "hung_picture"}
        for r, s in MADE.items():
            self.assertLessEqual({p["type"] for p in s["props"]}, ours | elsewhere, r)
            for p in s["props"]:
                if "image" in p:
                    self.assertIn(p["image"], ledger, r)

    def test_running_it_again_changes_nothing(self):
        for r, s in MADE.items():
            self.assertEqual(canal_house.make(copy.deepcopy(s)), s, r)


if __name__ == "__main__":
    unittest.main()
