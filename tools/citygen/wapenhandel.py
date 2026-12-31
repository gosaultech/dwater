# damned_waters/tools/citygen/wapenhandel.py
"""Purpose: Wapenhandel de Jager on the Kalverstraat, laid out and dressed to docs/art_direction.md. Somebody lifted the stag down off the
wall, stood it on the counter and left a storm lantern burning in front of it: its antlers go up over the whole empty gun rack, thrice as
big as they are. The street's cold lamp comes in at the window behind. In rows under the lantern, a receipt for each gun he gave away.
Reads the room's file for its story, replaces its set, writes it to DW_ROOMS. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/wapenhandel.py

ELI5: a hand held up to a candle, and the wolf it makes on the bedroom wall.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose

W, D, H = 9.0, 9.6, 3.9
DOOR = 7.05                          # z of the way in, on the east wall
LIES = 0.01                          # m: the water still on the floor
OIL, STREET = [1.0, 0.56, 0.24], [0.62, 0.78, 1.0]
LAMP = (4.0, 1.12, 3.72)             # the lantern's flame
STAG = (2.62, 4.2)                  # x, z of the stag on the counter
OAK = {"manor": "wood", "ph": "dark_wood", "tint": [0.56, 0.42, 0.3], "gloss": 0.55, "bloom": 0.4, "scale": 0.9, "rot": 1.5708, "bevel": 0.003}


def wapenhandel(s):
    s["_file"] = ("damned_waters/game/data/rooms/wapenhandel.json \u2014 RoomSpec for Wapenhandel de Jager (the city, district 5: the Kalverstraat): a hunting shop in oak and green, twenty-two of its twenty-four guns "
                  "given away and a receipt written for each; the stag stood on the counter with a lantern before it. Its front wall is the street's shopfront (\"facade\": the street builds it); its door is the street's. "
                  "Every business name is made up. Laid out by tools/citygen/wapenhandel.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="wood")
    s["manor"] = {"wainscot": 1.0, "crown": 3.36, "water": LIES, "paint": OAK, "hanging": {"manor": "damask", "color": [0.026, 0.05, 0.03], "figure": [0.06, 0.09, 0.05]}, "plaster": {"manor": "lime"},
                  "beams": {"count": 6, "depth": 0.24, "width": 0.2, "corbels": True}, "floor": {"kind": "planks"}}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    hero = lambda name, x, y, z, yaw=0, **k: {"type": "hero", "name": name, "pos": [x, y, z], "yaw": yaw, "collide": False, **k}
    s["props"] = [
        loose("portaal", [W - 0.1, 0.0, DOOR], [1.4, 2.27, 0.24], -90),
        # ── the rack, the counter, the stag and its lantern ──
        {"type": "geweerrek", "pos": [0.02, 0.0, 3.7], "yaw": 90, "size": [4.5, 2.5, 0.45], "left": [15, 16], "collide": False}, solid(0.27, 3.7, 0.54, 4.5, 2.5),
        {"type": "winkelbank", "pos": [2.72, 0.0, 3.7], "yaw": 90, "size": [4.6, 1.02, 0.72], "wood": dict(OAK, rot=0.0)},
        loose("beest", [STAG[0], 1.02, STAG[1]], [1.0, 1.1, 1.0], 90, name="hertenkop", tint=[0.5, 0.36, 0.25], scale=0.86),
        loose("bonnen", [2.75, 1.022, 2.6], [1.5, 0.0, 0.62], 90, count=22, across=8),
        {"type": "toonkast", "pos": [4.2, 0.0, 3.1], "yaw": 90, "size": [2.6, 0.92, 0.62], "glass": 0.24, "smashed": ["front"], "wood": dict(OAK, rot=0.0), "cloth": [0.03, 0.075, 0.042], "seed": 21},
        hero("hurricane_lamp", LAMP[0], 0.925, LAMP[2], 40),
        loose("patronen", [4.25, 0.925, 2.5], [0.8, 0.0, 0.5], 0, count=34, boxes=4, seed=3),
        # ── the north wall: his cartridges ──
        {"type": "patroonwand", "pos": [5.6, 1.02, 0.03], "yaw": 0, "size": [3.6, 1.9, 0.34], "seed": 5, "collide": False}, {"type": "winkelbank", "pos": [5.6, 0.0, 0.32], "yaw": 0, "size": [3.7, 1.0, 0.55], "wood": dict(OAK, rot=0.0)},
        loose("patronen", [5.4, 1.0, 0.42], [2.4, 0.0, 0.2], 0, count=40, boxes=7, seed=8), hero("bosuil", 7.75, 1.0, 0.5, -20) , {"type": "winkelbank", "pos": [7.85, 0.0, 0.42], "yaw": 0, "size": [0.7, 1.0, 0.6], "wood": dict(OAK, rot=0.0)},
        # ── the window, and the fox on its box ──
        {"type": "winkelbank", "pos": [8.3, 0.0, 3.0], "yaw": -90, "size": [4.4, 0.55, 0.9], "wood": dict(OAK, rot=0.0)}, loose("koffers", [8.3, 0.55, 3.6], [0.6, 0.4, 1.0], 0, count=2, seed=8),
        {"type": "winkelbank", "pos": [4.85, 0.0, 7.95], "yaw": 20, "size": [2.1, 0.62, 0.62], "wood": dict(OAK, rot=0.0)}, hero("vos", 5.4, 0.62 - 0.085, 7.75, 150, scale=0.62),
        # ── the south wall: the targets, the boar ──
        *(loose("schietschijf", [x, y, D - 0.03], [q, q, 0.01], 180 + t, holes=n, seed=i) for i, (x, y, q, n, t) in enumerate(((3.9, 1.35, 0.52, 9, 0), (4.55, 1.42, 0.52, 14, 0), (5.2, 1.33, 0.52, 6, 0), (4.2, 1.98, 0.52, 11, 0), (4.88, 2.02, 0.52, 7, 0)))),
        hero("zwijnskop", 6.3, 1.95, D - 0.4, 180),
        {"type": "toonkast", "pos": [4.4, 0.0, D - 0.42], "yaw": 180, "size": [2.8, 0.92, 0.6], "glass": 0.24, "smashed": ["front", "top"], "wood": dict(OAK, rot=0.0), "cloth": [0.03, 0.075, 0.042], "seed": 22},
        {"type": "patroonwand", "pos": [1.5, 0.0, D - 0.02], "yaw": 180, "size": [2.6, 2.7, 0.4], "seed": 9, "bare": 0.35},
        # ── torn boxes, cartridges, what the water left ──
        loose("patronen", [5.2, 0.0, 7.9], [2.0, 0.0, 1.2], 0, count=170, boxes=12, seed=11), loose("patronen", [3.7, 0.0, 5.4], [0.9, 0.0, 1.8], 0, count=90, boxes=5, seed=12), loose("patronen", [1.5, 0.0, 5.9], [1.0, 0.0, 1.4], 0, count=70, boxes=5, seed=13),
        loose("patronen", [6.6, 0.0, 4.3], [1.8, 0.0, 2.6], 0, count=120, boxes=6, seed=14), loose("scherven", [5.4, 0.0, 3.9], [1.0, 0.0, 2.4], 0, count=600, seed=5), loose("scherven", [8.0, 0.0, 4.9], [1.2, 0.0, 1.8], 0, count=600, seed=6), loose("scherven", [4.4, 0.0, 8.6], [2.4, 0.0, 0.7], 0, count=500, seed=7),
        loose("papers", [6.4, 0.0, 6.4], [2.6, 0.02, 1.6], 0, count=7, seed=41), loose("papers", [1.5, 0.0, 3.0], [1.0, 0.02, 3.0], 0, count=7, seed=42),
        loose("flotsam", [7.2, LIES, 8.8], [2.6, 0.02, 1.0], 0, count=60, planks=1, seed=43), loose("flotsam", [6.9, LIES, 1.3], [2.0, 0.02, 1.0], 0, count=50, planks=0, seed=44),
    ]
    x, y, z = LAMP
    s["lights"] = [
        light("spot", [x, y, z], OIL, 3000, 5.0, 11.0, look_at=[0.0, 2.1, 4.8], spot_angle=150, blend=0.25, radius=0.012, unseen=True, shadow=2.6),        # the lantern: at the stag, and the wall behind it
        light("point", [x + 0.05, y + 0.02, z], OIL, 300, 1.6, 7.0, radius=0.02, unseen=True),                                                          # and round itself
        light("spot", [14.0, 3.5, 0.4], STREET, 30000, 5.0, 14.0, look_at=[4.6, 0.3, 5.6], spot_angle=40, radius=0.08, stand_in=[9.6, 2.5, 2.9], shadow=4.0, unseen=True),      # the army's lamp in the Kalverstraat, through the window
    ]
    s["world"] = {"color": [0.012, 0.015, 0.022], "strength": 1.4}
    s["render"] = {"exposure": 1.15, "air": 0.0025, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [7.2, 1.4, 8.3], [2.2, 1.6, 3.1], 57, [2.3, 0.0], [W, 4.7]),                  # over the case, to the stag and what it throws on the wall
        shot("b", [1.0, 1.75, 0.8], [4.35, 1.05, 6.7], 58, [0.0, 4.7], [W, D], 2),                   # along the rack to the door, the antlers against the street
        shot("c", [1.35, 1.8, 8.75], [1.6, 1.15, 2.6], 56, [0.0, 0.0], [2.3, 5.2], 3),               # behind the counter
    ]
    interactable(s, "racks", pos=[1.1, 1.0, 3.6], radius=1.2)
    interactable(s, "shells_counter", pos=[2.75, 1.04, 5.7], radius=1.1)
    interactable(s, "ammo_case", pos=[4.7, 0.0, 7.4], radius=1.0)
    for i in s["interactables"]:
        if i["id"] == "racks":
            i["text"] = "Twenty-four places, and the baize has kept the shape of every gun. Two are still here, chained through the guards. No key. No use to you anyway."
    if not any(i["id"] == "bonnen" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "bonnen", "kind": "examine", "pos": [3.0, 1.0, 2.6], "radius": 1.2,
             "text": "Twenty-two receipts, laid out in rows. A number, a name, his stamp. Where the price should be he has written the same word every time: geleend. Lent."},
            {"id": "hert", "kind": "examine", "pos": [3.2, 1.0, 4.3], "radius": 1.0,
             "text": "He took the stag down off the wall, stood it on the counter and put a lantern in front of it. From the street it must have looked as if something was still in here, and big."}]
    s["dead"] = []
    return s


house.MAKERS["wapenhandel"] = wapenhandel

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["wapenhandel"])
