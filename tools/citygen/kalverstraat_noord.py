# damned_waters/tools/citygen/kalverstraat_noord.py
"""Purpose: the Kalverstraat's north end, where it opens on the Dam, laid out and dressed to docs/art_direction.md. The Dam's Christmas tree
came round the corner on the water with its lamps on and lay down across the little square, its star against the fashion house; you go
round its sawn end. Reads the room's file for its story (ids, texts, who's in it), replaces its set, and writes it to DW_ROOMS (or over the
game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/kalverstraat_noord.py

The way through: in from the Dam (northeast), round the foot of the tree by the east side, out down the Kalverstraat (southwest).

ELI5: somebody else's party, lying on its side in your way.
"""
from __future__ import annotations

import math
import sys

import canal_house as house
from canal_house import interactable, light, loose, ph
from thorbeckeplein import WATER, hero

W, D = 22.0, 24.6
COLD, MOON, LAMP, GOLD = [0.74, 0.88, 1.0], [0.62, 0.76, 1.0], [1.0, 0.66, 0.32], [1.0, 0.72, 0.36]
FOOT, TIP = (17.4, 15.6), (2.6, 9.4)     # the tree: its sawn end, its top (x, z)
LONG, YAW = math.dist(FOOT, TIP), math.degrees(math.atan2(-(TIP[1] - FOOT[1]), TIP[0] - FOOT[0]))


def along(t, off=0.0):
    """A spot beside the tree: t from its foot to its top, off metres to its south."""
    dx, dz = (TIP[0] - FOOT[0]) / LONG, (TIP[1] - FOOT[1]) / LONG
    return FOOT[0] + dx * LONG * t + dz * off, FOOT[1] + dz * LONG * t - dx * off


def fronts(o):
    red, green = [[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], [[0.014, 0.036, 0.022], [0.095, 0.088, 0.058]]
    look = {1301: ("dark_brick_wall", [0.62, 0.58, 0.55]), 1302: ("medieval_red_brick", [0.52, 0.45, 0.42]), 1303: ("red_brick_03", [0.54, 0.49, 0.46]), 1304: ("dark_brick_wall", [0.72, 0.66, 0.6]), 1305: ("medieval_red_brick", [0.46, 0.4, 0.38])}
    by = {f["seed"]: f for f in o["facades"]}
    for i, (seed, (brick, tint)) in enumerate(look.items()):
        f = by[seed]
        f.update(brick=brick, tint=tint, lit=0.05, lean=0.0)
        c = f["shop"].get("frame", [0.02, 0.03, 0.03])
        f["shop"].update(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False, frame=[round(min(q, 0.04 + 0.06 * q), 4) if max(c) > 0.12 else q for q in c])
        for q in ("shutter", "tag", "smashed", "awning", "awning_fallen"):
            f["shop"].pop(q, None)
        f["fine"] = {"arch": "segment" if i % 3 else "flat", "stone": i % 2 == 0, "pipe": ["r"], "drawn": 0.6, "broken": 0.2, "pipe_gone": None}
    by[1301]["shop"].update(glow=0.5, power=44.0, sign_strength=1.6, awning=red, awning_fallen=0.7)
    by[1302]["shop"].update(smashed=[2, 3], frame=[0.03, 0.028, 0.026])
    by[1303]["shop"].update(shutter=1.0)
    by[1304]["shop"].update(shutter=0.6)
    by[1305]["shop"].update(awning=green, awning_fallen=1.0, smashed=[1])
    by[1305]["fine"].update(lit={"5": ["fireplace", 0.35]})
    return o["facades"]


def kalverstraat_noord(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/kalverstraat_noord.json \u2014 RoomSpec for Kalverstraat (the city, district 5: the Kalverstraat): the Kalverstraat's north end, where it opens on the Dam beside the palace: a little square of "
                  "shops with the Dam's Christmas tree lying across it, its lamps still on. Every business name is made up, the landmarks keep theirs. "
                  "Laid out by tools/citygen/kalverstraat_noord.py. Outdoor: no walls or roof of its own (street.py, city.py and kerstboom.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    o["ground"] = [{"name": "square", "min": [1.6, 1.6], "max": [20.4, D], "y": -0.012, "swell": 0.03, "material": clinker}, {"name": "side_w", "min": [0.0, 0.0], "max": [1.6, D], "y": -0.012, "swell": 0.02, "material": slabs}, {"name": "side_e", "min": [20.4, 0.0], "max": [W, D], "y": -0.012, "swell": 0.02, "material": slabs},
                   {"name": "side_n", "min": [1.6, 0.0], "max": [20.4, 1.6], "y": -0.012, "swell": 0.02, "material": slabs}, {"name": "gutter", "min": [1.5, 1.5], "max": [1.72, D], "y": -0.008, "material": kerb}, {"name": "gutter", "min": [20.28, 1.5], "max": [20.5, D], "y": -0.008, "material": kerb},
                   {"name": "gutter", "min": [1.72, 1.5], "max": [20.28, 1.72], "y": -0.008, "material": kerb}, {"name": "under_w", "min": [-12.0, 0.0], "max": [0.0, D], "y": -0.07, "material": slabs}, {"name": "under_e", "min": [W, 0.0], "max": [W + 12.0, D], "y": -0.07, "material": slabs}]
    o["facades"] = fronts(o)
    s["manor"] = {"water": WATER, "water_box": [[0.0, -4.0], [W, D]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, w, h=0.72: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    bike = lambda x, z, yaw, roll=0.0: loose("bike", [x, -0.02 + (0.05 if roll else 0), z], [1.8, 1.1, 0.5], yaw, **({"roll": roll} if roll else {}))
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    jam = lambda x, z, yaw, w, d, seed, chairs, tables=2, h=1.1: {"type": "jam", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d], "seed": seed, "chairs": chairs, "tables": tables}
    s["props"] = [
        # ── the tree ──
        {"type": "kerstboom", "pos": [FOOT[0], 0.0, FOOT[1]], "yaw": round(YAW, 2), "size": [round(LONG, 2), 1.0, 5.2], "seed": 4, "lamps": 560, "collide": False},
        *[{"type": "collider", "pos": [round(along(t)[0], 2), 0.0, round(along(t)[1], 2)], "yaw": round(YAW, 2), "size": [round(LONG * 0.2, 2), 2.0, round(4.6 * (1 - t) + 0.7, 2)]} for t in (0.1, 0.3, 0.5, 0.7, 0.9)],
        # ── the caf\u00e9's terrace, driven into its corner ──
        jam(3.0, 3.0, 40, 3.8, 2.6, 41, 13, 3, 1.3), jam(10.6, 2.0, 4, 3.4, 1.8, 42, 9), ph("planter_box_01", [6.8, 0.0, 1.5], 4, size=[0.92, 1.0, 0.42]),
        # ── the line that was meant to hold the Dam ──
        hek(14.9, 1.5, 4, 2.5), hek(20.6, 3.0, 84, 5.0, down=[1]), bags(21.2, 7.6, 88, 3.4, 0.9), {"type": "evac_board", "pos": [13.6, 0.0, 4.4], "yaw": 40, "size": [2.0, 1.8, 0.8], "to": "CENTRAAL", "arrow": "up", "after": True},
        # ── what it swept along ──
        {"type": "licensed", "model": "moped", "pos": [19.8, 0.0, 20.6], "yaw": 116, "size": [1.8, 1.1, 0.7]}, loose("koffers", [15.2, 0.0, 21.4], [3.2, 0.7, 1.4], 14, count=8, seed=6), loose("koffers", [6.4, 0.0, 15.8], [2.4, 0.7, 1.1], 60, count=5, seed=9),
        bike(21.3, 12.6, 88), bike(21.2, 13.9, 94, 78), jam(12.6, 23.4, 4, 4.0, 1.8, 47, 11, 3), bags(9.6, 23.8, 88, 1.4), bike(1.0, 19.4, 88), bike(1.1, 20.8, 92),
        {"type": "bank", "pos": [18.6, 0.0, 23.9], "yaw": 180, "size": [1.8, 0.85, 0.5]}, loose("broken_glass", [1.0, 0.0, 12.0], [1.8, 0.02, 5.0], 0, seed=5),
    ]
    s["props"] += [drift(x, z, 5.0, 3.4, 20 + i, yaw) for i, (x, z, yaw) in enumerate(((17.6, 5.6, 8), (9.6, 5.4, -10), (19.0, 11.4, 80), (17.0, 19.6, 6), (10.6, 19.4, -8), (4.2, 18.0, 10), (4.0, 22.6, 80)))]
    s["props"] += [{"type": "garland", "pos": [4.0, 0.0, 23.2], "yaw": 0, "size": [8.0, 6.6, 0.1], "collide": False, "color": [1.0, 0.72, 0.4], "sag": 0.7},
                   {"type": "snoer_af", "pos": [0.0, 0.0, 0.0], "path": [[21.7, 6.2, 17.2], [20.2, 2.2, 17.8], [19.0, 0.06, 18.6], [17.2, 0.05, 19.0], [16.0, 0.05, 20.2]], "seed": 3, "collide": False}]
    o["lamps"], o["lamp_power"] = [[8.4, 21.2], [1.2, 6.4]], 170.0

    mx, mz = along(0.45)
    s["lights"] = [
        # The Dam: the army's lamp beyond the barrier, over the tree and through it.
        light("spot", [19.6, 7.4, -13.0], COLD, 90000, 4.6, 44.0, look_at=[10.0, 0.6, 14.0], spot_angle=44, blend=0.5, radius=0.1, stand_in=[18.6, 6.0, -1.0], shadow=6.0, unseen=True),
        light("spot", [-1.0, 13.0, 27.0], MOON, 26000, 0.8, 34.0, look_at=[14.0, 3.0, 24.0], spot_angle=50, blend=0.5, radius=0.1, unseen=True),       # the moon along the bookshop's front
        light("area", [mx + 0.6, 2.9, mz + 1.6], LAMP, 280, 2.4, 9.0, look_at=[mx + 1.4, 0.0, mz + 5.0], size=5.0, unseen=True),                       # the tree's own lamps, on the water before it and whoever stands there
        light("area", [mx - 0.8, 2.9, mz - 1.8], LAMP, 260, 1.8, 9.0, look_at=[mx - 1.6, 0.0, mz - 5.0], size=5.0, unseen=True),
        light("spot", [21.0, 13.5, 27.0], MOON, 24000, 0.8, 40.0, look_at=[3.0, 3.4, 3.0], spot_angle=40, blend=0.5, radius=0.1, unseen=True),        # and across the square, onto the caf\u00e9
        light("spot", [16.4, 1.4, 8.4], LAMP, 420, 1.0, 9.0, look_at=[13.6, 1.0, 4.4], spot_angle=52, blend=0.7, radius=0.1, unseen=True),                  # and on the board nobody followed
        light("spot", [4.0, 3.2, 1.2], GOLD, 900, 1.2, 8.0, look_at=[5.0, 0.0, 4.4], spot_angle=120, blend=0.7, radius=0.06, unseen=True),               # the caf\u00e9
        light("spot", [4.6, 5.8, 38.0], GOLD, 3200, 1.2, 30.0, look_at=[4.4, 0.0, 22.0], spot_angle=36, blend=0.6, radius=0.1, unseen=True),                 # the Kalverstraat's garlands, the way on
    ]
    for shot, x, z, tx, tz, power in (("a", 20.4, -0.4, 16.6, 5.0, 220.0), ("b", 20.0, 22.0, 18.0, 12.0, 300.0), ("c", 15.0, 18.6, 6.0, 20.4, 300.0), ("d", 12.0, 7.6, 7.0, 4.0, 260.0)):
        s["lights"].append(dict(light("area", [x, 4.4, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))
    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 31, "cloud": [[0.006, 0.0095, 0.016], [0.028, 0.035, 0.05]], "glow": [[90, 1.0, [0.8, 0.26, 0.08]], [60, 0.4, [0.5, 0.17, 0.06]]], "moon": [100, 0.5], "light": 0.7}}
    s["render"] = {"exposure": 1.3, "reach": 64.0, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 20.0, "depth": 170.0, "strength": 0.34}}, "air": 0.0028, "air_box": [[0.3, 0.05, -10.0], [21.7, 9.6, 36.0]]}
    s["fx"] = [{"kind": "flicker", "pos": [mx, 1.6, mz], "radius": 6.0, "amount": 0.08, "seed": 7}]
    zoned = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        zoned("a", [21.0, 1.5, -1.3], [10.8, 2.3, 13.2], 52, [12.0, 0.0], [W, 11.0]),               # in from the Dam: all of the tree, and whoever walks up to it
        zoned("b", [21.0, 1.4, 4.6], [15.4, 1.7, 22.0], 50, [14.4, 11.0], [W, D], 2),                  # round its foot
        zoned("c", [20.8, 1.4, 15.4], [3.6, 2.4, 22.6], 46, [0.0, 11.0], [17.0, D]),                # past it, to the Kalverstraat
        zoned("d", [19.4, 1.5, 7.4], [4.0, 2.3, 3.6], 46, [0.0, 0.0], [12.0, 11.0]),                # the caf\u00e9; its star
    ]
    interactable(s, "palace_side", pos=[12.6, 1.0, 3.0], radius=1.8)
    if not any(i["id"] == "kerstboom" for i in s["interactables"]):
        x, z = along(0.05, 2.9)
        s["interactables"].append({"id": "kerstboom", "kind": "examine", "pos": [round(x, 2), 1.0, round(z, 2)], "radius": 2.0,
                                   "text": "The Dam's Christmas tree, a week early. They'd just finished the lamps. It floated round the corner standing up, somebody has written on a shutter, and then it got tired. There's a glove in the branches. It moves, when you don't."})
    for e in s["enemies"]:
        if e["id"] == "op_de_hoek":
            e.update(pos=[8.0, 0.0, 20.2], yaw=60)
    s["dead"] = [{"pos": [19.4, -0.012, 9.6], "yaw": 150, "variant": 2, "prone": True, "blood": 0.45}]
    return s


house.MAKERS["kalverstraat_noord"] = kalverstraat_noord

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["kalverstraat_noord"])
