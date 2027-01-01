# damned_waters/tools/citygen/beurs_zaal.py
"""Purpose: the great hall of the Beurs van Berlage, laid out and dressed to docs/room_standard.md. The army counted Amsterdam's dead
here, in rows, each with a number, until twelve past three. The floor is full from arcade to arcade; candles stand between them, the
registration's lamp is still on, and one of the wrappings was opened from the inside. Reads the room's file for its story (ids,
texts, items, who's in it), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/beurs_zaal.py

The way through: in by the gate at the south end, past the registration, up the middle between the rows, and into the cross-aisles.

ELI5: a library where every shelf is full and nobody has borrowed anything. Except from one shelf.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import LAMP, interactable, light, loose

W, D, H = 22.0, 44.0, 16.5
LIES = 0.014
GATE = 41.25
MOON, WARM, HALOGEN = [0.62, 0.8, 1.0], [1.0, 0.66, 0.34], [1.0, 0.84, 0.62]
FIELDS = ((2.2, 8.0), (9.9, 15.0), (17.0, 22.1), (24.1, 29.3))    # the rows, block by block (z), with an aisle across between them
SIDES = (6.4, 15.6)                                              # each side of the middle: its rows' middle (x)
OPENED = (7.9, 16.0)


def beurs_zaal(s):
    s["_file"] = ("damned_waters/game/data/rooms/beurs_zaal.json \u2014 RoomSpec for Beurs van Berlage (the city, district 6: Damrak): the great hall of the exchange, its brick arcades and gallery, its roof of iron and glass, as "
                  "the army's mortuary: rows of the dead in builder's film from side to side, each with a number, candles between them, the registration by the gate. One of them is empty. Every business name is made up. "
                  "Laid out by tools/citygen/beurs_zaal.py; its architecture is tools/blender/beurszaal.py.")
    s["style"], s["lighting"], s["flood"] = "manor", "physical", house.FLOOD
    s["height"] = H
    s["manor"] = {"wainscot": 0.4, "crown": H - 0.3, "water": LIES, "hanging": None, "plaster": {"manor": "gevelsteen", "ph": "red_brick_03", "tint": [0.74, 0.58, 0.44]}, "ceiling": {"kind": "open"},
                  "paint": {"color": [0.1, 0.085, 0.065], "rough": 0.6},
                  "floor": {"kind": "marble", "slab": 0.92, "materials": [{"manor": "marble", "color": [0.27, 0.245, 0.2], "vein": [0.15, 0.13, 0.11], "rough": 0.3}, {"manor": "marble", "color": [0.17, 0.16, 0.145], "vein": [0.26, 0.24, 0.2], "veins": 0.4, "rough": 0.3}]}}
    solid = lambda x, z, w, d, h=0.6, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    drift = lambda x, z, w, d, seed: loose("flotsam", [x, LIES, z], [w, 0.02, d], 0, count=60, planks=0, seed=seed)
    candles = lambda x, z, w, n, seed, yaw=0, out=0.35: loose("noveenkaarsen", [x, 0.0, z], [w, 0.2, 0.3], yaw, count=n, seed=seed, out=out, power=5.0)
    s["props"] = [{"type": "beurshal", "pos": [W / 2, 0.0, D / 2], "yaw": 0, "size": [W, H, D], "door": GATE, "collide": False}, solid(0.5, 19.4, 1.0, 38.8, 3.0), solid(0.5, 43.6, 1.0, 0.8, 3.0), solid(W - 0.5, D / 2, 1.0, D, 3.0), solid(W / 2, 0.2, W, 0.4, 3.0), solid(W / 2, D - 0.2, W, 0.4, 3.0)]
    first = 1
    for k, (z0, z1) in enumerate(FIELDS):
        for j, x in enumerate(SIDES):
            n = round((z1 - z0) / 0.86)
            gone = {(2, 0): [[0, 2]], (3, 1): [[0, 0]]}.get((k, j), [])
            s["props"] += [{"type": "baren", "pos": [x, 0.0, (z0 + z1) / 2], "yaw": 0, "size": [6.2, 0.4, z1 - z0], "rows": n, "abreast": 3, "gone": gone, "from": first, "seed": 20 + 2 * k + j}]
            first += n * 3
    s["props"] += [
        # (screens out of the first-aid post, pulled round the ones who still had family with them: something close by the lens in a, b and c)
        *[loose("scherm", [x, 0.0, z], [w, 1.85, 0.5], yaw, leaves=k, seed=q) for x, z, w, yaw, k, q in ((18.62, 40.66, 1.5, 62, 2, 3), (11.8, 38.3, 1.6, 104, 2, 5), (9.5, 20.1, 1.7, 86, 2, 8))],
        loose("leeg", [OPENED[0], 0.012, OPENED[1]], [2.0, 0.3, 0.95], 8),
        candles(9.75, 26.6, 4.4, 13, 1, 90), candles(12.25, 26.2, 4.0, 10, 2, 90), candles(9.75, 19.4, 3.8, 9, 3, 90), candles(12.25, 19.8, 4.2, 12, 4, 90), candles(9.8, 12.4, 3.6, 7, 5, 90), candles(12.2, 12.6, 3.6, 8, 6, 90), candles(12.3, 5.0, 3.6, 7, 7, 90),
        candles(4.4, 16.4, 2.0, 6, 8), candles(15.4, 23.6, 3.0, 8, 9),
        # ── the registration: two tables by the gate, a lamp, a laptop on 03:12, everybody's shoes ──
        {"type": "trestle_table", "pos": [3.0, 0.0, 35.0], "yaw": 90, "size": [1.8, 0.76, 0.8], "seed": 5}, {"type": "trestle_table", "pos": [3.0, 0.0, 37.1], "yaw": 90, "size": [1.8, 0.76, 0.8], "seed": 6, "laptops": 0},
        loose("hero", [3.0, 0.76, 36.35], [0.2, 0.35, 0.2], 30, name="hurricane_lamp"), loose("bulb", [3.0, 0.91, 36.35], [0.04, 0.06, 0.04], color=LAMP, strength=24.0),
        loose("schoenen", [6.6, 0.0, 33.6], [5.2, 0, 1.0], 0, count=30, seed=9), loose("koffers", [16.7, 0.0, 37.4], [11.4, 0.7, 1.3], 88, count=20, seed=31), solid(16.7, 37.4, 11.4, 1.2, 0.7, 88),
        {"type": "army_crate", "pos": [2.2, 0.0, 30.6], "yaw": 90, "size": [1.0, 0.5, 0.6]}, {"type": "army_crate", "pos": [19.0, 0.0, 31.9], "yaw": 6, "size": [1.0, 0.5, 0.6]}, {"type": "army_crate", "pos": [20.2, 0.0, 32.0], "yaw": -8, "size": [1.0, 0.5, 0.6]}, solid(19.3, 32.0, 4.0, 0.7, 0.5), {"type": "jam", "pos": [19.3, 0.0, 37.6], "yaw": 3, "size": [4.6, 1.15, 2.2], "seed": 91, "chairs": 16, "tables": 3},
        {"type": "rubble", "pos": [2.1, 0, 7.4], "yaw": 86, "size": [3.4, 0.7, 2.3], "seed": 47, "beams": 3}, {"type": "rubble", "pos": [19.9, 0, 7.4], "yaw": 94, "size": [3.4, 0.7, 2.3], "seed": 48, "beams": 3},
        {"type": "baren", "pos": [13.0, 0.0, 38.4], "yaw": 64, "size": [2.1, 0.4, 2.6], "rows": 3, "abreast": 1, "from": 160, "seed": 41}, solid(13.0, 38.4, 2.0, 2.6, 0.5, 64),        # (they stopped carrying here)
        {"type": "hero", "name": "light_tower_site", "pos": [11.0, 0.0, 1.4], "yaw": 0, "size": [1.6, 3.2, 1.6], "scale": 0.8},
        loose("papers", [4.8, 0.0, 36.6], [2.4, 0.02, 3.0], 0, count=16, seed=51), loose("papers", [9.0, 0.0, 39.6], [3.0, 0.02, 2.0], 0, count=9, seed=52),
        drift(2.2, 25.0, 1.6, 7.0, 61), drift(20.0, 18.0, 1.4, 8.0, 62), drift(11.0, 31.6, 5.0, 2.6, 63), drift(11.0, 22.0, 1.8, 5.0, 64), drift(8.0, 41.6, 6.0, 2.4, 65), drift(2.4, 9.0, 1.4, 6.0, 66),
    ]
    for (z0, z1) in FIELDS:
        s["props"] += [solid(x, (z0 + z1) / 2, 6.3, z1 - z0 + 0.1) for x in SIDES]
    # (and when the hall was full they went on, up to the desk)
    late = ((14.7, 32.9, 4.2, 5, 2, 210, 43), (7.4, 31.5, 4.2, 3, 2, 230, 44))
    s["props"] += [{"type": "baren", "pos": [x, 0.0, z], "yaw": 0, "size": [w, 0.4, n * 0.86], "rows": n, "abreast": k, "from": a, "seed": q} for x, z, w, n, k, a, q in late] + [solid(x, z, w + 0.1, n * 0.86) for x, z, w, n, k, a, q in late]
    s["lights"] = [
        # The main one: the army's mast on the roofs across the street, down through the glass. The iron lays its ribs across the rows and up the far arcade.
        light("spot", [-7.0, 34.0, 15.0], MOON, 62000, 5.0, 60.0, look_at=[13.5, 0.0, 24.0], spot_angle=66, blend=0.15, radius=0.1, shadow=3.0, unseen=True, people_power=5500.0),
        # The builder's lamp at the far end, on its last petrol: from behind all of them, along the floor.
        light("spot", [11.0, 1.25, 1.7], HALOGEN, 5200, 3.0, 40.0, look_at=[11.0, 0.3, 24.0], spot_angle=104, blend=0.7, radius=0.06, unseen=True, people_power=2200.0),
        # Against them: the lamp on the register.
        light("point", [3.0, 1.0, 36.35], LAMP, 620, 1.4, 11.0, radius=0.03, unseen=True),
        light("spot", [-3.6, 4.6, GATE - 2.0], [0.72, 0.86, 1.0], 9000, 2.0, 18.0, look_at=[8.0, 0.0, GATE - 2.4], spot_angle=60, blend=0.4, radius=0.07, unseen=True),           # the street's, in at the gate
        *[light("point", [x, 0.32, z], WARM, 40, 0.7, 5.0, radius=0.12, unseen=True) for x, z in ((9.9, 26.6), (12.1, 19.8), (9.9, 12.4), (12.1, 5.0), (4.6, 16.4))],
    ]
    for shot, x, y, z, tx, tz, power in (("a", 17.0, 3.6, 41.0, 6.0, 37.0, 300.0), ("b", 12.4, 3.4, 34.0, 10.8, 26.0, 300.0), ("c", 11.0, 4.0, 18.0, 11.0, 8.0, 320.0), ("d", 3.0, 3.0, 20.0, 7.0, 16.0, 220.0), ("e", 18.0, 3.4, 32.0, 19.0, 24.0, 300.0), ("w", 3.6, 3.4, 30.0, 2.2, 21.0, 300.0)):
        s["lights"].append(dict(light("area", [x, y, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))
    s["world"] = {"color": [0.012, 0.016, 0.024], "strength": 0.7}
    s["render"] = {"exposure": 1.2, "air": 0.0045, "beyond": 0.45, "bloom": {"threshold": 1.0, "strength": 0.34, "size": 0.55}}
    s["fx"] = [{"kind": "flicker", "pos": [11.0, 1.3, 1.7], "amount": 0.12, "radius": 9.0, "seed": 3}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [19.6, 1.5, 43.0], [5.0, 2.0, 35.6], 50, [0.0, 31.0], [17.0, D]),                 # in at the gate: the register's lamp, the first of them
        shot("b", [10.3, 1.3, 40.4], [11.4, 3.3, 12.0], 50, [2.8, 15.0], [19.2, 33.6]),        # THE picture: up the middle, the rows either side, the lamp behind them all
        shot("c", [10.2, 1.4, 21.4], [11.8, 3.6, 0.0], 50, [2.8, 0.0], [19.2, 15.0]),           # the far end
        shot("d", [4.6, 0.85, 19.6], [8.4, 1.0, 13.6], 50, [3.4, 15.0], [9.9, 17.0], 2),          # the one that was opened
        shot("w", [2.4, 1.5, 36.2], [2.1, 2.6, 8.0], 50, [0.8, 0.0], [3.3, 31.0]),                # down the west arcade
        shot("e", [19.9, 1.5, 35.4], [19.8, 2.6, 8.0], 50, [18.7, 0.0], [21.2, 33.0]),            # and the east
    ]
    interactable(s, "open_bag", pos=[OPENED[0], 1.0, OPENED[1]], radius=1.2)
    interactable(s, "registration", pos=[4.2, 1.0, 35.2], radius=1.4)
    interactable(s, "first_aid_desk", pos=[3.0, 0.76, 37.4], radius=1.2)
    if not any(i["id"] == "gang_leeg" for i in s["interactables"]):
        s["interactables"].append({"id": "gang_leeg", "kind": "examine", "pos": [6.6, 1.0, 33.0], "radius": 1.6,
                                   "text": "Shoes, in pairs, in a line, laces tucked in. A soldier did this, at the end, when there was nothing left to be done for them. The last pair is army boots."})
    for i, p in (("in_de_rij", [5.4, 0.0, 16.0]), ("op_de_schragen", [14.2, 0.0, 23.1])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
    s["dead"] = [{"pos": [19.8, 0.0, 12.0], "yaw": 20, "variant": 1, "prone": True, "blood": 0.35}]
    return s


house.MAKERS["beurs_zaal"] = beurs_zaal

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["beurs_zaal"])
