# damned_waters/tools/blender/rondvaart.py
# Purpose: the last trip: a saloon boat big enough to walk through (Blender side). It is canalboat.glass_boat, built longer, wider and
# higher, with a way in through its flank and an aisle he fits in; and on the outside of its windows, all along both sides, hands.
#   {"type": "salonboot", "pos": .., "yaw": .., "name": .., "hands": per window, "seed": ..}
# Local x runs along it (the bow at +x), z across; y 0 is the flat of its bottom, its sole lies SOLE above that.
#
# ELI5: the same recipe in a bigger tin.
import math
import random

import builders
import canalboat
import kit
import metro

SIZE = {"L": 22.0, "B": 2.4, "BAY": 1.1, "AFT": -8.25, "FORE": 7.15, "SHOULDER": 7.2, "STERN": 8.2}
SOLE, EAVE, LEAN = 0.75, 2.72, 0.13
DOOR = (-0.55, 0.55, 1)                 # amidships, on its +z side
AISLE = 0.56                            # half as wide as the way between the tables


def salonboot(root, p, w, h, d):
    was = {k: getattr(canalboat, k) for k in SIZE}
    for k, v in SIZE.items():
        setattr(canalboat, k, v)
    try:
        canalboat.glass_boat(root, dict({"sole": SOLE, "eave": EAVE, "aisle": AISLE, "doorway": DOOR, "line": "RONDVAART"}, **p), w, h, d)
        wood = builders.material({"manor": "wood", "ph": "dark_wood", "tint": [0.62, 0.44, 0.32], "gloss": 0.6, "scale": 1.0, "bevel": 0.002})
        for x in (canalboat.AFT + 0.03, canalboat.FORE - 0.03):              # the panelling under its end windows
            top, half = canalboat.sheer(x) + 0.1, canalboat.beam(x) - 0.3
            for k in range(5):
                z = -half + 2 * half * (k + 0.5) / 5
                kit.soft(root, "paneel", (x, (SOLE + top) / 2, z), (0.05, top - SOLE, 2 * half / 5 - 0.012), wood, 0.012, 2)
        for ob in root.children:                 # (he shows through its windows, and the hands on them show in front of him)
            if ob.type == "MESH" and any(m and m.name.startswith("boat_glass") for m in ob.data.materials):
                ob["see_through"] = True
        handen(root, random.Random(p.get("seed", 4) + 90), p.get("hands", 7))
    finally:
        for k, v in was.items():
            setattr(canalboat, k, v)


def handen(root, r, many):
    """Hands on the glass. Low ones mostly, as from the water, reaching up; and every one of them on the outside."""
    skin = builders.material({"manor": "beslagen"})
    n = round((canalboat.FORE - canalboat.AFT) / canalboat.BAY)
    for s in (-1, 1):
        for i in range(n):
            x = canalboat.AFT + canalboat.BAY * (i + 0.5)
            if s == DOOR[2] and DOOR[0] < x < DOOR[1]:
                continue
            low, side = canalboat.sheer(x) + 0.13, canalboat.beam(x) - 0.27
            heap, high = metro.Heap(), EAVE - low
            for _ in range(max(1, round(r.gauss(many, many * 0.4)))):
                y = min(high - 0.2, 0.1 + r.expovariate(2.4))
                metro.hand(heap, r.uniform(-0.4, 0.4), y, 0.0, r.gauss(0, 0.32), r.uniform(0.86, 1.06), r, r.uniform(0.12, min(0.5, y + 0.05)) if r.random() < 0.6 else 0.0)
            before = set(root.children)
            heap.build(root, "handen", skin)
            for ob in set(root.children) - before:
                ob.location = builders.g2b((x, low, s * (side + 0.008)))
                ob.rotation_euler = (math.atan2(LEAN, high) * s, 0, 0)      # (it leans in with its pane)


kit.PROPS.update({"salonboot": salonboot})
