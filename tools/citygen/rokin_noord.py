# damned_waters/tools/citygen/rokin_noord.py
"""Purpose: the north half of Rokin, laid out and dressed to docs/art_direction.md. The water didn't come over the quay here: it
came up out of the metro, with everything that was down there. The station's mouth stands in the middle of the street, full to
the brim, its lamps still on. Queen Wilhelmina rides past it; people pinned their missing to the police post; at the end the army shut
the way to the Dam, and then it wasn't there any more. Reads the room's file for its story (ids, texts, items, who's in it),
replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/rokin_noord.py

The way through: in from the south Rokin past the last of the basin; the queen; the metro's mouth on the left, the wall of names
and the police post on the right; the metro's hall; the army's concrete, one block shoved aside; the Dam.

ELI5: a drain that ran the wrong way. What came up it is all round it: umbrellas, shoes, and whoever was holding them.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import LAMP, interactable, light, loose
from thorbeckeplein import WATER, hero

W, D = 26.0, 80.0
CANAL = -0.35
COLD, WARM, GREEN, BLUE = [0.74, 0.88, 1.0], [1.0, 0.72, 0.42], [0.5, 1.0, 0.8], [0.08, 0.28, 1.0]
STATION, FIRE = [0.76, 1.0, 0.9], [1.0, 0.4, 0.1]                   # the street's one main light, and the one against it
MOUTH = (8.6, 23.0)                          # the metro's stairs: their middle (x, z)
PIT = (6.4, 13.0)                            # how wide, how long
HOLE = (MOUTH[0] - PIT[0] / 2 - 0.02, MOUTH[1] - PIT[1] / 2, MOUTH[0] + PIT[0] / 2 + 0.02, MOUTH[1] + PIT[1] / 2)
METRO, POLICE = 16.2458, 32.6875             # the two doors in the row (z)
QUEEN = (3.4, 45.0)
# Who came up to the flood wall and found it shut: (x, how far behind the glass) from the middle of the mouth, and which way they look.
CROWD = [{"who": "woman_dress", "pose": "glas", "at": [-0.36, -0.5], "yaw": 184, "seed": 3, "high": 1.1, "hair": 4}, {"who": "pieter", "pose": "haak", "at": [0.72, -0.4], "yaw": 174, "seed": 4, "high": 1.16},
         {"who": "office_worker", "pose": "glas", "at": [-2.3, -0.56], "yaw": 166, "seed": 7, "high": 1.06}, {"who": "office_worker", "pose": "drijft", "at": [2.5, -0.75], "yaw": 74, "seed": 5, "high": 1.12},
         {"who": "woman_dress", "pose": "hangt", "at": [0.12, -2.7], "yaw": 205, "seed": 6, "high": 0.92, "hair": 3}, {"who": "pieter", "pose": "drijft", "at": [-1.2, -4.0], "yaw": 140, "seed": 8, "high": 1.12},
         {"who": "pieter", "pose": "hangt", "at": [2.3, -4.6], "yaw": 150, "seed": 9, "high": 0.8}, # (and she hangs between the lamps and the row across the street: her shadow goes up the fronts, seven metres of it)
         {"who": "woman_dress", "pose": "roept", "at": [-2.85, -7.3], "yaw": 60, "seed": 10, "high": 1.15, "hair": 2},
         {"who": "office_worker", "pose": "haak", "at": [2.6, -7.06], "yaw": -70, "seed": 13, "high": 1.15}]      # (his goes up the other side, by the metro's hall)
LOOSE = (11.8, 49.4)                         # her floodlight, torn off its foot, lying in the road and still on (x, z)
HALOGEN = [1.0, 0.88, 0.7]
GAP = 14.1                                   # the block that was shoved aside (x)


# The umbrellas round the mouth, one by one: [x, z, yaw, roll, how high, scale, colour]. The red one is a child's.
BROLLIES = [[4.75, 31.4, 205, 109, 0.31, 0.78, "red"], [7.5, 31.9, 110, 188, 0.7, 1.0, ""], [2.7, 29.9, 200, 104, 0.42, 1.0, ""], [9.3, 31.6, 300, 176, 0.7, 0.95, ""], [1.4, 27.4, 60, 185, 0.7, 1.0, ""],
            [4.0, 25.2, 10, 110, 0.42, 1.0, ""], [2.2, 21.6, 140, 174, 0.7, 1.0, ""], [11.9, 34.6, 75, 101, 0.42, 1.0, ""], [-1.2, 30.4, 250, 183, 0.7, 1.0, ""]]


ROOF = ["lamel", "spant", "ligger", "dakbalk", "kabel", "kabelgoot", "dakglas", "lamel_los", "wier"]      # (so near the station's lamps that they would burn out)


def ground():
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    quay = {"ph": "brick_pavement_02", "tint": [0.4, 0.365, 0.345], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    x0, z0, x1, z1 = HOLE
    out = [{"name": n, "min": a, "max": b, "y": -0.012, "swell": 0.028, "material": m} for n, a, b, m in (
        ("quay_s", [0.0, 40.0], [6.0, D], quay), ("quay_n", [-6.0, 0.0], [x0, 40.0], quay), ("road_s", [6.0, 40.0], [22.0, D], clinker), ("road_n", [x0, 0.0], [x1, z0], clinker), ("road_m", [x0, z1], [x1, 40.0], clinker),
        ("road_e", [x1, 0.0], [22.0, 40.0], clinker), ("pavement_e", [22.0, 0.0], [W, D], slabs))]
    out += [{"name": "kerb_stone", "min": [21.93, 0.0], "max": [22.07, D], "y": 0.012, "material": kerb}, {"name": "kerb_stone", "min": [5.93, 40.0], "max": [6.07, D], "y": 0.012, "material": kerb}]
    return out + [{"name": "under_e", "min": [W, -4.0], "max": [W + 14.0, D + 4.0], "y": -0.07, "material": slabs}, {"name": "under_w", "min": [-46.0, -4.0], "max": [-6.0, 40.0], "y": -0.07, "material": slabs}, {"name": "under_s", "min": [-18.0, D], "max": [W, D + 18.0], "y": -0.07, "material": clinker}, {"name": "under_n", "min": [-6.0, -30.0], "max": [W, 0.0], "y": -0.07, "material": clinker}]


def fronts(o):
    by = {round(f["z0"]): f for f in o["facades"] if f["facing"] == "west"}
    mode, metro, books, police, house1, cafe, cigars, change = (by[q] for q in (0, 12, 22, 30, 40, 48, 58, 66))
    look = ((mode, "red_brick_03", [0.52, 0.47, 0.45]), (metro, "dark_brick_wall", [0.62, 0.58, 0.55]), (books, "medieval_red_brick", [0.52, 0.45, 0.42]), (police, "dark_brick_wall", [0.72, 0.66, 0.6]), (house1, "red_brick_03", [0.5, 0.46, 0.44]),
            (cafe, "medieval_red_brick", [0.5, 0.43, 0.4]), (cigars, "dark_brick_wall", [0.66, 0.61, 0.57]), (change, "red_brick_03", [0.56, 0.5, 0.47]))
    dark = dict(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False)
    for i, (f, brick, tint) in enumerate(look):
        f.update(brick=brick, tint=tint, lit=0.05)
        f["fine"] = {"arch": "segment" if i % 3 else "flat", "stone": i % 2 == 0, "pipe": ["r"], "drawn": 0.6, "broken": 0.24, "pipe_gone": 1 if i == 4 else None}
        if f.get("shop") and f is not metro:
            f["shop"].update(dark)
    metro["shop"].update(glow=0.9, power=120.0, frame=[0.03, 0.032, 0.036])                     # (the hall he goes into: its door is the lit one)
    mode["shop"].update(awning=None, smashed=[0, 2], frame=[0.02, 0.02, 0.024])
    books["shop"].update(awning=[[0.014, 0.036, 0.022], [0.095, 0.088, 0.058]], awning_fallen=1.2, smashed=[1], frame=[0.012, 0.03, 0.022])
    police["shop"].update(glow=0.55, power=60.0, sign_strength=2.4, sign=[0.55, 0.75, 1.0], frame=[0.014, 0.022, 0.05])
    cafe["shop"].update(awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], awning_fallen=0.9, smashed=[0], frame=[0.05, 0.018, 0.014])
    cafe["shop"].update(glow=0.7, power=55.0)
    cigars["shop"].update(glow=0.8, power=70.0, sign_strength=1.3, frame=[0.05, 0.03, 0.014])
    change["shop"].update(smashed=[1, 2], frame=[0.02, 0.03, 0.03])
    house1["fine"].update(sheets=[{"u": 3.0, "v": 7.0, "text": "GEEN PLAATS|MEER"}])
    books["fine"].update(ivy=[0.4, 2.8, 9.0])
    change["fine"].update(lit={"7": ["small_empty_room_2", 0.35]})
    mode["fine"].update(lit={"9": ["fireplace", 0.3]})
    name = lambda text, kind, room, door, **k: {"name": text, "kind": kind, "room": room, "sign": [0.95, 0.84, 0.62], "frame": [0.014, 0.03, 0.026], "font": "DejaVuSerif-Bold.ttf", "glow": 0.0, "power": 0.0,
                                                "sign_strength": 0.05, "door_bay": door, "neon": False, "window_neon": False, **k}
    row = lambda z0, z1, seed, brick, tint, storeys, bays, gable, shop, **k: {"facing": "east", "storeys": storeys, "bays": bays, "gable": gable, "seed": seed, "lit": 0.05, "z0": z0, "z1": z1, "x": -6.0, "stoop": 0.0,
                                                                              "brick": brick, "tint": tint, **({"shop": shop} if shop else {"door_bay": 1, "stoop": 0.5}), **k}
    west = [row(0.05, 9.5, 811, "medieval_red_brick", [0.6, 0.52, 0.48], [4.4, 3.5, 3.3, 3.0], 4, "cornice", None, burning="flames"),
            row(9.55, 18.0, 812, "medieval_red_brick", [0.62, 0.4, 0.34], [4.3, 3.4, 3.2, 2.9], 3, "neck", name("KLOKKENMAKER VAN TIJN", "souvenir", "fireplace", 1, frame=[0.02, 0.012, 0.007]), gable_h=3.8),
            row(18.05, 27.4, 813, "red_brick_03", [0.6, 0.41, 0.36], [4.4, 3.4, 3.2, 3.0], 3, "step", name("RISTORANTE DA PIETRO", "restaurant", "warm_restaurant_night", 1, glow=0.3, power=16.0, sign_strength=0.5, frame=[0.05, 0.018, 0.014],
                awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], awning_fallen=0.6), gable_h=3.6),
            row(27.45, 38.0, 814, "dark_brick_wall", [0.7, 0.64, 0.6], [4.2, 3.6, 3.4, 3.1], 4, "cornice", None, sides=True)]
    for i, f in enumerate(west[1:], 1):
        f["fine"] = {"arch": "flat" if i % 2 else "segment", "stone": i % 2 == 1, "pipe": ["r"], "drawn": 0.6, "broken": 0.22, "pipe_gone": 1 if i == 1 else None}
    west[3]["fine"].update(lit={"6": ["small_empty_room_2", 0.3]}, ivy=[0.4, 3.4, 10.0])
    west[1]["fine"].update(sheets=[{"u": 4.2, "v": 7.2, "text": "BOOT?"}])
    return [mode, metro, books, police, house1, cafe, cigars, change, *west]


def rokin_noord(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/rokin_noord.json \u2014 RoomSpec for Rokin (the city, district 3: Rokin): the north half of Rokin: the head of the basin and Queen Wilhelmina on her horse, "
                  "the metro's mouth full to the brim with its lamps on, the police post and its wall of the missing, an aid post, and across the end of the street an army checkpoint, abandoned. "
                  "Every business name is made up, the landmarks keep theirs. Laid out by tools/citygen/rokin_noord.py. Outdoor: no walls or roof of its own (street.py, city.py and metro.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    o["ground"], o["facades"] = ground(), fronts(o)
    o["tracks"] = [{"from": [16.6, D + 16.0], "to": [16.6, -20.0], "y": 0.0}]                 # (its masts clear of the lens)
    o["canals"][0].update(water=CANAL, far_lamp_power=0.0, lit=0.12, solid=True, fine=True, paint=0.0, shops=0.0, surface={"manor": "gracht"})
    o["rows"] = []
    s["manor"] = {"water": WATER, "water_box": [[-6.0, 0.0], [W, D - 0.3]], "water_hole": [round(q, 2) for q in HOLE], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, w, h=0.72: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    bike = lambda x, z, yaw, roll=0.0: loose("bike", [x, -0.02 + (0.05 if roll else 0), z], [1.8, 1.1, 0.5], yaw, **({"roll": roll} if roll else {}))
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    brollies = lambda x, z, w, d, count, seed, **k: loose("paraplus", [x, WATER, z], [w, 0, d], 0, count=count, seed=seed, **k)
    shoes = lambda x, z, w, d, count, seed: loose("schoenen", [x, 0.0, z], [w, 0, d], 0, count=count, seed=seed)
    block = lambda x, z, yaw=0, **k: {"type": "jerseyblok", "pos": [x, 0.0, z], "yaw": yaw, "size": [3.0, 0.85, 0.6], **k}
    shut = lambda x, z, w, d, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.4, d]}
    mx, mz = MOUTH
    s["props"] = [
        # ── the metro's mouth, and what came up out of it ──
        {"type": "metromond", "pos": [mx, 0.0, mz], "yaw": 0, "size": [PIT[0], 3.3, PIT[1]], "name": "ROKIN", "seed": 5, "who_x": 1.7, "led": 5.0, "lamps": 4.0, "murk": 0.16, "glow": 0.13, "power": 1.6, "collide": False, "roof_on": [], "gate": {"high": 1.3, "brim": 1.2, "jets": [[-1.22, 0.5, -0.5, 1.3]], "crowd": CROWD}}, shut(mx, mz, PIT[0] + 0.5, PIT[1] + 0.2),
        loose("paraplus", [0.0, WATER, 0.0], [1.0, 0, 1.0], 0, count=0, put=BROLLIES), bags(6.3, 30.05, 2, 2.3, 0.3), bags(11.0, 30.1, -3, 2.0, 0.42), brollies(14.6, 25.0, 3.4, 9.0, 7, 4), brollies(13.0, 41.6, 8.0, 6.0, 7, 5), brollies(12.4, 53.0, 9.0, 8.0, 5, 6), brollies(13.0, 67.0, 10.0, 8.0, 3, 7), brollies(12.0, 12.4, 8.0, 5.0, 5, 8),
        shoes(8.8, 31.6, 5.0, 2.6, 16, 2), shoes(5.9, 31.7, 1.9, 1.3, 7, 11), shoes(14.4, 28.6, 3.0, 4.0, 8, 5), shoes(12.0, 38.6, 6.0, 4.0, 7, 7),
        # ── the queen ──
        {"type": "sokkel", "pos": [QUEEN[0], 0.0, QUEEN[1]], "yaw": 0, "size": [2.0, 0.85, 3.6], "name": "WILHELMINA"}, loose("hero", [QUEEN[0], 0.82, QUEEN[1]], [1.5, 3.75, 3.4], 24, name="koningin"),
        loose("bulb", [LOOSE[0], 0.17, LOOSE[1]], [0.2, 0.2, 0.2], color=WARM, strength=30.0), bike(9.7, 58.2, 30, 76), bike(10.9, 57.3, 100, 82), bike(8.4, 59.0, 160, 78), loose("ballon", [QUEEN[0] + 0.66, 2.0, QUEEN[1] + 0.1], [0.3, 1.6, 0.3], 0, high=1.5),
        {"type": "bank", "pos": [4.6, 0.0, 53.4], "yaw": -90, "size": [1.8, 0.85, 0.5]}, {"type": "bank", "pos": [4.6, 0.0, 61.0], "yaw": -90, "size": [1.8, 0.85, 0.5]},
        {"type": "railing", "pos": [0.25, 0.0, 60.0], "yaw": 90, "size": [40.0, 1.05, 0.1]}, {"type": "railing", "pos": [0.25, 0.0, 34.5], "yaw": 90, "size": [11.0, 1.05, 0.1]},
        {"type": "muurreclame", "pos": [-10.86, 0.0, 38.06], "yaw": 0, "size": [9.7, 15.25, 0.3], "from": 0.2, "collide": False},
        # ── the police post: everybody somebody was looking for ──
        {"type": "vermistwand", "pos": [25.1, 0.0, 39.3], "yaw": -90, "size": [9.8, 2.3, 0.14], "count": 430, "seed": 8}, loose("noveenkaarsen", [24.3, 0.0, 39.2], [8.6, 0.2, 0.9], -90, count=46, seed=4, out=0.45), {"type": "bollard", "pos": [22.0, 0.0, 36.2], "size": [0.2, 0.9, 0.2]},
        {"type": "rubble", "pos": [24.3, 0, 48.0], "yaw": 88, "size": [6.4, 0.8, 3.0], "seed": 41, "beams": 5}, {"type": "politieauto", "pos": [20.2, -0.05, 47.4], "yaw": 65, "size": [4.7, 1.5, 1.8]}, bags(25.0, 30.4, 90, 2.6), hek(23.4, 29.2, 8, 5.0),
        # ── the aid post ──
        {"type": "hulppost", "pos": [17.6, 0.0, 29.2], "yaw": 12, "size": [1.9, 0.8, 0.8], "litter": [0.2, 1.5], "seed": 3, "power": 90.0}, hek(19.9, 27.4, 74, 5.0),
        # ── the south end: they came this far for a tram ──
        {"type": "jam", "pos": [23.6, 0.0, 53.6], "yaw": 86, "size": [4.0, 1.15, 2.6], "seed": 63, "chairs": 15, "tables": 3}, hero("wreck_white", [18.4, -0.05, 61.6], -118, [3.95, 1.5, 1.8]), *[loose("bulb", [x, 0.62, z], [0.13, 0.13, 0.13], color=HALOGEN, strength=13.0) for x, z in ((16.98, 62.98), (18.02, 63.52))], hek(21.8, 60.4, 89, 12.5), hek(23.9, 66.8, 3, 5.0, down=[1]), hek(21.2, 76.2, 87, 7.5), bags(23.7, 72.3, 2, 4.8), hek(4.6, 76.2, 88, 7.5),
        loose("koffers", [15.5, 0.0, 69.2], [5.6, 0.7, 1.2], 87, count=12, seed=9), shut(15.5, 69.2, 1.3, 5.4), {"type": "hek", "pos": [17.6, 0.0, 54.0], "yaw": 14, "size": [2.5, 1.1, 0.5], "down": [0]}, loose("koffers", [8.2, 0.0, 43.0], [2.0, 0.7, 1.2], 24, count=4, seed=21), brollies(12.2, 65.0, 3.4, 2.6, 3, 14), {"type": "jam", "pos": [2.5, 0.0, 70.6], "yaw": -8, "size": [3.2, 1.15, 2.8], "seed": 69, "chairs": 13, "tables": 3}, bike(4.9, 67.6, 84), bike(4.8, 73.6, 96), bike(8.6, 75.6, 20, 74),
        # ── the army's line, and the one block out of place ──
        block(1.6, 4.2, 2), block(4.7, 4.0, -3), block(7.9, 4.3, 3), block(10.7, 4.1, -2, text="DAM = DOOD"), block(15.6, 2.4, 58), block(17.6, 4.4, 1), block(20.7, 4.2, -3), block(24.2, 4.3, 2),
        loose("prikkeldraad", [5.2, 0.0, 2.6], [9.0, 0.9, 0.9], 1, seed=3), loose("prikkeldraad", [21.4, 0.0, 2.7], [8.0, 0.9, 0.9], -2, seed=4), loose("prikkeldraad", [9.4, 0.0, 6.6], [3.4, 0.8, 0.9], 24, seed=6), {"type": "prikkeldraad", "pos": [10.4, 0.0, 1.4], "yaw": 84, "size": [3.0, 0.9, 0.9], "seed": 7}, {"type": "prikkeldraad", "pos": [17.6, 0.0, 1.4], "yaw": 96, "size": [3.0, 0.9, 0.9], "seed": 8},
        hero("truck_cargo", [4.4, -0.05, 9.4], 6, [6.7, 2.8, 2.4]), bags(22.0, 5.5, 0, 8.0), hek(18.8, 9.0, 84, 5.0), hek(20.6, 11.5, 3, 5.0), bags(1.0, 9.6, 2, 2.2), hek(8.6, 6.6, 86, 5.0), hero("light_tower_site", [18.3, 0.0, 1.5], 215, [1.6, 5.0, 1.6]), {"type": "rubble", "pos": [24.4, 0, 9.6], "yaw": 88, "size": [4.2, 0.7, 2.0], "seed": 39, "beams": 4},
        loose("hero", [12.0, 0.85, 4.06], [0.2, 0.35, 0.2], 30, name="hurricane_lamp"), loose("bulb", [12.0, 1.0, 4.06], [0.04, 0.06, 0.04], color=LAMP, strength=22.0),
        *[loose("bulb", [18.05 + 0.34 * k, 4.72, 1.85 + 0.2 * k], [0.24, 0.2, 0.24], color=COLD, strength=55.0) for k in (-1, 0, 1)],      # (its lamps, seen: they face up the street)
        {"type": "prikkeldraad", "pos": [10.9, 0.0, 12.4], "yaw": 12, "size": [3.6, 0.95, 0.9], "seed": 11},
        loose("opgebaard", [2.6, 0.0, 17.6], [3.6, 0.4, 2.0], 90, count=3, seed=11),
    ]
    s["props"] += [drift(12.0, 74.4, 5.4, 3.4, 91), drift(14.6, 63.4, 5.0, 3.2, 92, 12), drift(8.4, 56.0, 5.0, 3.0, 93, -9), drift(17.0, 51.0, 5.0, 3.0, 94), drift(9.0, 45.6, 5.0, 3.2, 95, 8), drift(17.6, 40.0, 5.0, 3.0, 96), drift(6.6, 34.0, 5.2, 3.2, 97, -12),
                   drift(20.6, 22.0, 4.4, 3.0, 98), drift(15.6, 14.0, 5.0, 3.0, 99, 10), drift(12.6, 8.4, 5.0, 3.0, 100), drift(2.6, 27.0, 4.0, 3.4, 101, -6), drift(9.6, 78.6, 6.4, 4.4, 102), drift(12.4, 58.0, 6.4, 4.6, 103, 10), drift(13.4, 36.8, 6.0, 4.4, 104, -10), drift(9.2, 51.6, 6.0, 4.4, 105), drift(13.6, 18.4, 5.4, 4.4, 106, 8), drift(2.8, 21.0, 4.4, 4.4, 107)]
    s["props"] += [{"type": "elm", "pos": [4.6, 0.0, z], "size": [0.5, 12.5, 0.5], "seed": n, "depth": 6} for z, n in ((66.0, 44), (57.0, 45))]
    s["props"] += [{"type": "bollard", "pos": [6.0, 0.0, z], "size": [0.2, 0.9, 0.2]} for z in (77.0, 74.6, 64.0, 57.4, 55.0, 41.6)]
    o["lamps"], o["lamp_power"] = [[1.5, 77.0], [6.5, 56.6], [1.2, 40.6], [23.2, 60.0], [23.2, 25.4], [1.2, 13.6]], 150.0

    s["lights"] = [
        # The main one: the station's own lamps, under its own water. Low and hard, so the roof cuts it off along the fronts and whoever stands in it is thrown up the brick four times his size.
        light("spot", [mx, -0.3, mz + 0.9], [0.8, 1.0, 0.9], 72000, 5.0, 26.0, look_at=[-6.0, 5.4, mz - 8.2], spot_angle=46, spare=ROOF, blend=0.6, radius=0.03, shadow=3.0, unseen=True, water={"scale": 27.0, "depth": 0.36}),
        light("spot", [mx, -0.3, mz + 0.4], STATION, 72000, 5.0, 26.0, look_at=[W, 4.8, mz - 6.0], spot_angle=58, blend=0.6, radius=0.03, unseen=True, spare=ROOF, water={"scale": 27.0, "depth": 0.36, "seed": 3.0}),   # the station again, out of its other side: the metro's hall, the bookshop
        light("spot", [17.5, 0.62, 63.3], HALOGEN, 1700, 4.0, 22.0, look_at=[14.4, 0.0, 77.0], spot_angle=80, blend=0.6, radius=0.04, unseen=True),                          # the wreck's lamps, on the queue for a tram that never came
        light("spot", [21.2, 0.66, 45.2], [1.0, 0.95, 0.86], 3000, 4.0, 18.0, look_at=[25.0, 1.5, 36.6], spot_angle=60, blend=0.5, radius=0.04, unseen=True),               # the police car's, along the names
        light("spot", [mx - 0.2, 1.08, mz + 2.4], STATION, 2200, 5.0, 20.0, look_at=[mx - 1.6, -0.6, mz + 11.0], spot_angle=96, blend=0.8, radius=0.05, shadow=3.0, unseen=True),
        light("spot", [mx - 0.4, 0.5, mz + 2.2], STATION, 110, 0.0, 6.0, look_at=[mx - 0.4, 4.0, mz + 2.4], spot_angle=130, blend=0.6, radius=0.03, unseen=True, water={"scale": 5.0, "depth": 0.92, "seed": 4.0}),   # and what the water makes of it on the roof
        light("spot", [6.4, 0.95, 28.7], STATION, 800, 0.0, 8.0, look_at=[4.75, 0.3, 31.4], spot_angle=30, blend=0.7, radius=0.05, unseen=True),                 # through the child's umbrella
        # The one against it: the house on fire at the end of the row.
        light("point", [-3.0, 5.0, 3.4], FIRE, 700, 6.0, 44.0, radius=0.8, flicker=True, unseen=True),
        light("spot", [LOOSE[0], 0.24, LOOSE[1]], WARM, 30000, 4.0, 22.0, look_at=[-9.4, 6.4, 38.0], spot_angle=46, blend=0.5, radius=0.03, unseen=True, spare=["blok", "trede"], people_power=2200.0),      # the queen's floodlight: horse and rider up the blank wall behind her
        light("spot", [17.0, 0.62, 63.1], HALOGEN, 5200, 4.0, 30.0, look_at=[12.4, 0.5, 90.0], spot_angle=19, blend=0.7, radius=0.04, unseen=True, also=["rokin_zuid"]),            # (one of them straight down the road, to whoever comes in)
        light("point", [12.3, 1.06, 4.75], LAMP, 70, 3.0, 9.0, radius=0.03, unseen=True),                                                                      # the lantern somebody left on the concrete, by the gap
        light("spot", [18.1, 4.7, 1.7], COLD, 2300, 4.0, 24.0, look_at=[12.6, 0.0, 8.4], spot_angle=70, blend=0.5, radius=0.06, unseen=True),                              # the army's, from behind its own line
        light("area", [24.4, 0.55, 39.3], [1.0, 0.42, 0.16], 60, 2.2, 8.0, look_at=[25.2, 1.2, 39.3], size=6.0, unseen=True),                     # the candles, on the names
        light("area", [24.8, 2.5, POLICE], [0.6, 0.78, 1.0], 160, 1.8, 10.0, look_at=[17.0, 0.4, POLICE], size=2.8),                             # the police post
        light("area", [24.8, 2.6, METRO], [0.8, 0.95, 1.0], 160, 2.0, 11.0, look_at=[16.0, 0.4, METRO], size=3.0),                               # the metro's hall
        light("area", [mx, 3.0, mz + PIT[1] / 2 + 0.25], [0.85, 0.94, 1.0], 26, 1.2, 6.0, look_at=[mx, 0.6, mz + PIT[1] / 2 + 0.05], size=2.6, unseen=True),   # what its name throws down on their hands
    ]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees and no other view gets.
    for shot, x, z, tx, tz, power in (("a", 12.6, 82.0, 12.6, 72.0, 460.0), ("b", 15.5, 69.0, 11.0, 58.0, 460.0), ("c", 12.0, 57.0, 8.5, 46.0, 440.0), ("q", 9.0, 54.0, 5.6, 47.0, 260.0), ("p", 17.5, 55.0, 21.0, 46.0, 420.0), ("d", 11.4, 44.0, 8.0, 34.0, 460.0), ("m", 9.0, 36.6, 8.8, 31.0, 140.0),
                                      ("e", 17.0, 45.0, 21.0, 34.0, 420.0), ("f", 17.8, 35.0, 16.0, 24.0, 420.0), ("g", 5.4, 34.0, 2.8, 23.0, 360.0), ("n", 15.0, 25.0, 16.0, 14.0, 440.0), ("h", 13.0, 15.4, 13.0, 5.0, 440.0)):
        s["lights"].append(dict(light("area", [x, 4.6, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 9, "glow": [[256, 1.0], [318, 0.4]], "moon": [290, 0.42], "light": 0.38}}
    s["render"] = {"exposure": 0.95, "reach": 64.0, "beyond": 0.35, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 22.0, "depth": 190.0, "strength": 0.34}},
                   "air": 0.0026, "air_box": [[-15.5, -0.3, -12.0], [25.7, 10.0, 90.0]]}
    s["fx"] = [{"kind": "blaze", "pos": [-5.3, y, 4.7], "radius": 9.0, "seed": i} for i, y in enumerate((4.5, 10.0))] + [{"kind": "smoke", "pos": [-6.6, 15.5, 4.0], "size": 4.5, "seed": 9}, {"kind": "strobe", "pos": [20.4, 1.6, 47.0], "color": [0.1, 0.3, 1.0], "rate": 1.64, "seed": 16}]

    zoned = lambda i, pos, look, fov, lo, hi, pr=1, **k: {"id": i, "pos": pos, "look_at": look, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False, **k}
    s["shots"] = [
        zoned("a", [12.3, 1.5, 90.2], [12.6, 2.5, 62.0], 46, [0.0, 64.6], [W, D]),                    # in: the street's whole length, one umbrella
        zoned("b", [17.6, 1.45, 75.8], [9.6, 2.3, 53.0], 46, [0.0, 52.0], [W, 65.0]),                # toward the queen, the blue light on her
        zoned("c", [12.6, 1.4, 63.0], [7.6, 2.8, 42.0], 46, [0.0, 38.4], [17.5, 53.0]),                 # her, the balloon, the green beyond
        zoned("q", [9.4, 1.0, 55.0], [2.4, 3.3, 42.5], 46, [2.0, 44.6], [9.4, 50.0], 2),          # up at her
        zoned("d", [11.4, 1.5, 46.9], [6.2, 2.1, 26.0], 46, [0.0, 29.0], [15.4, 39.0]),              # the green light in the road
        zoned("m", [9.0, 4.7, 37.6], [8.5, -0.5, 26.6], 52, [4.8, 29.2], [13.2, 33.2], 2),              # the mouth: down the escalators, and who's there
        zoned("p", [15.9, 1.45, 58.8], [21.4, 1.9, 42.0], 46, [16.5, 41.0], [W, 53.0]),               # behind the police car: its blue light, its lamps along the wall
        zoned("e", [15.2, 1.4, 50.4], [22.4, 1.8, 36.5], 46, [14.8, 27.0], [W, 41.5]),               # the wall of names, the post
        zoned("f", [17.8, 1.5, 36.4], [18.4, 2.4, 14.0], 46, [5.8, 18.6], [W, 29.2]),               # past the mouth, the metro's hall
        zoned("g", [6.0, 1.35, 36.0], [4.75, 2.3, 18.1], 46, [0.0, 8.0], [5.8, 29.3], clear=[[-2.5, -3.0, 6.5], [-4.6, 4.7, 4.0]]),                # THE picture: the mouth, brim-full, and what its light does to the row
        zoned("n", [13.5, 1.4, 31.2], [18.3, 2.7, 11.0], 46, [5.8, 9.2], [W, 19.2]),                 # the metro's hall, his shadow by its door, the army's line beyond
        zoned("h", [13.2, 1.2, 15.8], [13.7, 2.0, 0.0], 46, [0.0, 0.0], [W, 9.6]),                   # out: the army's line, the gap in it
    ]
    interactable(s, "wilhelmina", pos=[5.6, 1.0, 44.2], radius=1.8, text="Queen Wilhelmina on her horse. She came back over the sea once and walked in across a line of flour. Someone has tied a child's balloon to her stirrup.")
    interactable(s, "checkpoint", pos=[11.0, 1.0, 5.6], radius=2.4, text="The army's line across the end of Rokin. Concrete, wire, lamps, and no army. One of the blocks has been pushed aside. It weighs two tonnes. It was pushed from the Dam's side.")
    interactable(s, "aid_post", pos=[15.6, 1.0, 29.8], radius=1.6)
    interactable(s, "dressing_aid", pos=[16.9, 0.78, 29.2], radius=1.2)
    interactable(s, "shells_van", pos=[18.6, 0.0, 48.8], radius=1.0)
    if not any(i["id"] == "metromond" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "metromond", "kind": "examine", "pos": [9.6, 1.0, 30.4], "radius": 2.0,
             "text": "Rokin station, line 52. They shut the flood wall to keep the canal out. It came up from below. Behind the glass it stands a metre over the street, and the lamps are on all the way down. The handprints are on the inside."},
            {"id": "vermistwand", "kind": "examine", "pos": [23.4, 1.0, 38.6], "radius": 1.9,
             "text": "Missing. Missing. Missing. The rain has washed the faces off, all of them, and left the names. The candles are the kind that burn nine days."}]
    for i, p in (("bij_de_koningin", [8.6, 0.0, 49.0]), ("bij_de_ambulance", [15.4, 0.0, 22.0])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
                e.pop("pos0", None)
    s["dead"] = [{"pos": [17.0, -0.012, 36.4], "yaw": 40, "variant": 1, "prone": True, "blood": 0.4}, {"pos": [14.6, -0.012, 60.6], "yaw": 160, "variant": 0, "prone": True, "blood": 0.5}]
    return s


house.MAKERS["rokin_noord"] = rokin_noord

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["rokin_noord"])
