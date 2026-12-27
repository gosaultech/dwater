# damned_waters/tools/citygen/tests/walked.py
# Purpose: walk a room's spec on paper: every spot he can reach from a door, whether a camera covers it, and whether
# he's in that camera's picture there. Shared by the tests of the streets laid out by hand.
#
# ELI5: pour water in at the door and see where it runs; those are the places a player can stand.
import copy
import json

import math

import canal_house
import catastrophe
from test_canal_house import framed, inside

STEP, BODY = 0.25, 0.36                    # the grid he's walked over, and half his width


class Walk:
    def __init__(self, room, start):
        self.spec = json.loads((canal_house.ROOMS / f"{room}.json").read_text(encoding="utf-8"))
        self.made = canal_house.make(copy.deepcopy(self.spec))
        self.solid = [p for p in self.made["props"] if p.get("collide", True) and p.get("size")]
        x, _, z = self.made["spawns"][start]["pos"]
        at = (round(x / STEP), round(z / STEP))
        self.way, todo = {at}, [at]
        while todo:
            i, j = todo.pop()
            for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if q not in self.way and self.free(q[0] * STEP, q[1] * STEP):
                    self.way.add(q)
                    todo.append(q)

    def free(self, x, z):
        (x0, z0), (x1, z1) = self.made["bounds"]["min"], self.made["bounds"]["max"]
        return x0 < x < x1 and z0 < z < z1 and not any(inside(p, x, z, BODY) for p in self.solid)

    def near(self, x, z, r):
        return any((i * STEP - x) ** 2 + (j * STEP - z) ** 2 < r * r for i, j in self.way)

    def cameras(self, x, z):
        return [c for c in self.made["shots"] if all(c["zone"]["min"][k] <= v <= c["zone"]["max"][k] for k, v in enumerate((x, z)))]

    def unseen(self):
        """Spots he can stand on that no camera's zone holds."""
        return [(i * STEP, j * STEP) for i, j in self.way if not self.cameras(i * STEP, j * STEP)]

    def lost(self):
        """Spots where whichever camera has him doesn't have all of him in its picture."""
        return [(i * STEP, j * STEP) for i, j in self.way if not any(framed(c, i * STEP, j * STEP) for c in self.cameras(i * STEP, j * STEP))]

    def bodies(self):
        """What's wrong with where the dead are: out of every picture, in something, or off the ground. (On a tram stop's
        island is on something, not in it.)"""
        wrong = []
        for b in self.made.get("dead", []):
            x, y, z = b["pos"]
            on = [p for p in self.solid if p["type"] == "halte" and inside(p, x, z, 0.0)]
            if not catastrophe._seen(self.made, x, y + 0.4, z):
                wrong.append(("nobody sees", b["pos"]))
            if any(inside(p, x, z, -0.12) for p in self.solid if p not in on):
                wrong.append(("in a", [p["type"] for p in self.solid if inside(p, x, z, -0.12)], b["pos"]))
            if self.made.get("outdoor") and not on and abs(y - catastrophe.ground_y(self.made, x, z)) > 0.02:
                wrong.append(("off the ground", b["pos"]))
        return wrong

    def out_of_reach(self):
        far = [i["id"] for i in self.made["interactables"] if not self.near(i["pos"][0], i["pos"][2], i["radius"] * 0.9)]
        return far + [e["id"] for e in self.made["enemies"] if not self.near(e["pos"][0], e["pos"][2], 0.3)]

    def buried_cameras(self):
        return [(c["id"], p["type"]) for c in self.made["shots"] for p in self.solid if p["pos"][1] + p["size"][1] > c["pos"][1] and inside(p, c["pos"][0], c["pos"][2], 0.15)]

    def tall(self):
        """How big he is in each camera's picture (share of its height), over every spot of its zone he can reach."""
        out = {}
        for c in self.made["shots"]:
            (x0, z0), (x1, z1) = c["zone"]["min"], c["zone"]["max"]
            f = [a - b for a, b in zip(c["look_at"], c["pos"])]
            n = math.sqrt(sum(v * v for v in f))
            size = []
            for i, j in self.way:
                x, z = i * STEP, j * STEP
                if x0 <= x <= x1 and z0 <= z <= z1:
                    depth = sum((a - b) * v / n for a, b, v in zip((x, 0.9, z), c["pos"], f))
                    size.append(1.8 / depth / (2 * math.tan(math.radians(c["fov"]) / 2)) if depth > 0 else 0.0)
            size.sort()
            out[c["id"]] = (size[len(size) // 20], size[len(size) // 2])       # (nearly the smallest, and the middle)
        return out
