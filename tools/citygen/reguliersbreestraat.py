# damned_waters/tools/citygen/reguliersbreestraat.py
"""Purpose: Reguliersbreestraat, laid out and dressed to docs/art_direction.md. Premiere night at Theater de Zilvermaan:
the marquee burns, the searchlights are still up in the clouds, the star's car stands at the red carpet with its lamps
on, and the water has been through all of it. At the end of the street, the Munt tower. Reads the room's file for its
story (ids, texts, items, who's in it), replaces its set, and writes it to DW_ROOMS (or over the game's own).
Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/reguliersbreestraat.py

The way through: in from Rembrandtplein (east), past the hotel where they were told to wait and the club that is under
water, up the carpet between the car and the marquee, by the apotheek and the press pen, out through the bookshop's
stock to the Munt (west). Every camera looks west, so left and right never swap.

ELI5: a party stopped at the moment the photograph was taken, then left out in the rain.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph
from rembrandtplein import CYAN, GOLD, GREEN, PINK, RED
from thorbeckeplein import WATER, hero

W, D = 70.0, 10.0
SILVER, AMBER = [0.6, 0.8, 1.0], [1.0, 0.7, 0.38]
DOOR, APO = 21.28, 22.01              # x: the theatre's open door (on z = D), the apotheek's (on z = 0)


def ground():
    """Clinkers and two rails under a skin of water, slabs along the fronts, kerbs of granite."""
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    out = [{"name": n, "min": a, "max": b, "y": -0.012, "swell": 0.026, "material": m} for n, a, b, m in (("pavement_n", [0.0, 0.0], [W, 2.0], slabs), ("road", [0.0, 2.0], [W, 8.0], clinker), ("pavement_s", [0.0, 8.0], [W, D], slabs))]
    return out + [{"name": "kerb_stone", "min": [0.0, z - 0.07], "max": [W, z + 0.07], "y": 0.01, "material": kerb} for z in (2.0, 8.0)] + [
        {"name": "under_n", "min": [-4.0, -14.0], "max": [W + 4.0, 0.0], "y": -0.07, "material": slabs}, {"name": "under_s", "min": [-4.0, D], "max": [W + 4.0, D + 16.0], "y": -0.07, "material": slabs}]


def fronts(o):
    """What still burns: the theatre, the chemist's cross, the club's tubes, a room over the hotel."""
    by = {(f["facing"], round(f["x0"])): f for f in o["facades"]}
    right, left = (lambda q, side=side: by[(side, q)] for side in ("south", "north"))        # (as he walks west)
    dark = dict(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False)
    look = {("dark_brick_wall", (0.62, 0.58, 0.55)): (right(0), right(34), left(8), left(55)), ("medieval_red_brick", (0.52, 0.45, 0.42)): (right(9), right(44), left(0), left(38)),
            ("red_brick_03", (0.52, 0.47, 0.45)): (right(26), right(61), left(47)), ("dark_brick_wall", (0.72, 0.66, 0.6)): (right(17), right(52), left(30), left(63))}
    for (brick, tint), fs in look.items():
        for i, f in enumerate(fs):
            f.update(brick=brick, tint=list(tint), lit=0.05, lean=f.get("lean", 0.0) if f.get("shop", {}).get("enter") else 0.5)
            f.pop("paint", None)
            if f.get("shop"):
                c = f["shop"].get("frame", [0.02, 0.03, 0.03])
                f["shop"].update(dark, frame=[round(min(q, 0.04 + 0.06 * q), 4) if max(c) > 0.12 else q for q in c])
                f["shop"].pop("smashed", None)
    red, green, blue = [[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], [[0.014, 0.036, 0.022], [0.095, 0.088, 0.058]], [[0.014, 0.022, 0.05], [0.1, 0.092, 0.075]]
    right(61)["shop"].update(awning=red, awning_fallen=0.6)
    right(52)["shop"].update(glow=0.75, power=45.0, sign_strength=1.8)
    right(34)["shop"].update(awning=green, awning_fallen=1.3, smashed=[0, 2])
    right(26)["shop"].update(awning=None, smashed=[2])
    right(17)["shop"].update(glow=0.6, power=60.0, sign_strength=1.4, cross=True, frame=[0.012, 0.05, 0.03], name="APOTHEEK DE ZWARTE KAT")
    right(9)["shop"].update(awning=blue, awning_fallen=1.0, smashed=[1])
    right(0)["shop"].update(glow=0.2, power=10.0)
    left(63)["shop"].update(neon=True, sign=GREEN, sign_strength=5.0, awning=green, awning_fallen=0.5)
    left(55)["shop"].update(shutter=1.0, tag="GELD IS NAT")
    left(47)["shop"].update(awning=red, awning_fallen=1.2, smashed=[1])
    left(38)["shop"].update(neon=True, sign=PINK, sign_strength=7.0, window_neon=True, glow=0.12, power=16.0, light=PINK)
    left(30)["shop"].update(awning=red, awning_fallen=0.4, smashed=[0])
    left(0)["shop"].update(awning=green, awning_fallen=1.1, smashed=[0, 1, 3])
    left(14)["shop"].update(name="KASSA")
    left(14)["deco"] = {"palace": True, "height": 15.5, "tower_w": 3.2, "name": "ZILVERMAAN", "blade": 0, "dead": [3, 7], "power": 430.0, "tiles": {"ph": "rectangular_facade_tiles", "tint": [0.2, 0.34, 0.32], "scale": 1.0}}
    plain = [f for f in o["facades"] if not f.get("deco")]
    for i, f in enumerate(plain):              # built to be looked at (tools/blender/gevel.py)
        f["fine"] = {"arch": "segment" if i % 3 else "flat", "stone": i % 3 == 0, "pipe": ["r"], "drawn": 0.62, "broken": 0.22, "pipe_gone": 1 if i % 4 == 1 else None}
    right(52)["fine"].update(lit={"5": ["small_empty_room_2", 0.35], "10": ["warm_bar", 0.25]}, sheets=[{"u": 4.4, "v": 7.6, "text": "KAMER 12|HELP"}])
    right(44)["fine"].update(ivy=[0.3, 3.2, 10.0])
    left(8)["fine"].update(sheets=[{"u": 3.0, "v": 6.8, "text": "WATER?"}])
    return o["facades"]


def reguliersbreestraat(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/reguliersbreestraat.json \u2014 RoomSpec for Reguliersbreestraat (the city storey): the narrow street of shops, snack bars and clubs from "
                  "Rembrandtplein to the Munt, a tram line down it, and on its south side a picture palace on the night of a premiere. Every business name is made up. "
                  "Laid out by tools/citygen/reguliersbreestraat.py. Outdoor: no walls or roof of its own (street.py and city.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    o["ground"], o["facades"] = ground(), fronts(o)
    o["tracks"] = [{"from": [-4.0, 6.6], "to": [W + 4.0, 6.6], "y": -0.018}]
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, D]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, w, h=0.72: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    bike = lambda x, z, yaw, roll=0.0: loose("bike", [x, -0.02 + (0.05 if roll else 0), z], [1.8, 1.1, 0.5], yaw, **({"roll": roll} if roll else {}))
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    s["props"] = [
        # ── in from the square: a car the river parked, and what it packed in behind it ──
        hero("wreck_wagon", [61.6, -0.05, 2.7], 164, [4.2, 1.45, 1.8]), {"type": "jam", "pos": [57.4, 0.0, 1.3], "yaw": 8, "size": [2.6, 1.1, 1.9], "seed": 41, "chairs": 11, "tables": 2, "boards": 3},
        bike(64.5, 9.2, 4), bike(66.4, 9.3, -6), bike(64.0, 1.2, 40, 78),
        hek(69.3, 8.75, 62), bike(68.3, 9.3, 12, 74),                       # (what shut the street to cars: pushed aside, a bike under it)
        # ── the hotel: they were told to wait in the lobby ──
        bags(56.8, 0.55, 2, 2.4), loose("koffers", [53.2, 0.0, 1.0], [2.8, 0.7, 1.0], 4, count=7, seed=6),
        # ── the club: twelve steps down, the water starts at the third ──
        {"type": "jam", "pos": [49.0, 0.0, 8.3], "yaw": -12, "size": [3.4, 1.15, 2.2], "seed": 43, "chairs": 12, "tables": 3}, bike(46.2, 9.1, 8), bike(44.6, 9.2, -5), bike(45.4, 8.9, 14, 66), hek(44.9, 7.6, 88, down=[0]),
        hero("wreck_blue", [44.0, -0.05, 2.2], 12, [3.75, 1.5, 1.75]), {"type": "rubble", "pos": [39.6, 0, 1.2], "yaw": 4, "size": [4.6, 0.7, 1.7], "seed": 37, "beams": 5},
        # ── the premiere: the carpet floated down the street and lay down again; her car never left ──
        {"type": "loper", "pos": [0.0, 0.0, 0.0], "path": [[DOOR + 0.1, 9.75], [DOOR + 0.2, 8.2], [22.6, 6.6], [25.6, 6.0], [29.2, 6.5], [32.6, 6.0], [35.4, 4.4], [37.6, 4.5]], "wide": 2.2, "float": 0.04, "seed": 5, "collide": False},
        hero("showcar", [29.4, -0.06, 2.75], -9, [5.3, 1.6, 2.0]),
        loose("koord", [0.0, 0.0, 0.0], [0.1, 1.0, 0.1], 0, posts=[[23.0, 9.3], [23.3, 8.3], [24.9, 7.75], [26.6, 7.85], [28.4, 8.3]], down=[4], slack=[2]),
        loose("koord", [0.0, 0.0, 0.0], [0.1, 1.0, 0.1], 0, posts=[[19.5, 9.3], [19.3, 8.1], [18.4, 7.2]], down=[2], slack=[1]),
        {"type": "schijnwerper", "pos": [32.4, 0.0, 8.7], "yaw": 208, "tilt": 20, "beam": 95.0, "size": [1.1, 1.6, 1.0], "seed": 3},
        {"type": "schijnwerper", "pos": [12.6, 0.0, 8.5], "yaw": 72, "tilt": 26, "beam": 95.0, "size": [1.1, 1.6, 1.0], "seed": 8},
        # the press pen, across from the doors: they left at a run, one of the flashes hasn't noticed
        hek(16.6, 2.75, 2, 5.2, down=[1]), hek(19.25, 1.4, 90), hek(13.9, 1.4, 90),
        loose("statief", [17.7, 0.0, 1.9], [0.5, 1.7, 0.5], 14), loose("statief", [16.3, 0.0, 1.7], [0.5, 1.7, 0.5], 24, high=1.6, flash=False), loose("statief", [14.9, 0.0, 2.0], [0.5, 1.7, 0.5], 30, down=True),
        loose("trapje", [18.6, 0.0, 1.1], [0.5, 0.95, 0.7], 10), loose("trapje", [15.4, 0.0, 1.0], [0.5, 0.95, 0.7], 100, down=True),
        # ── the apotheek kept its step dry for an hour or so ──
        {"type": "jam", "pos": [28.2, 0.0, 0.85], "yaw": 4, "size": [3.8, 1.05, 1.6], "seed": 51, "chairs": 12, "tables": 2},
        bags(24.6, 0.6, 0, 2.6, 0.95), bags(20.1, 0.55, 90, 1.0, 0.6),
        # ── out by the bookshop ──
        loose("boeken", [6.6, WATER, 7.2], [7.5, 0.0, 3.6], 8, count=95, seed=2), loose("boeken", [3.0, WATER, 4.6], [5.0, 0.0, 3.0], -14, count=34, seed=7), loose("boeken", [11.5, WATER, 6.0], [4.0, 0.0, 2.6], 30, count=22, seed=9),
        {"type": "jam", "pos": [8.4, 0.0, 1.5], "yaw": 4, "size": [3.2, 1.1, 2.0], "seed": 47, "chairs": 10, "tables": 2}, bags(3.0, 1.0, 10, 3.0), bike(11.2, 1.0, 30, 72),
        {"type": "evac_board", "pos": [1.6, 0.0, 8.5], "yaw": 70, "size": [2.0, 1.8, 0.8], "to": "CENTRAAL", "arrow": "up", "after": True},
    ]
    s["props"] += [drift(65.6, 5.6, 5.0, 3.2, 21), drift(58.6, 5.4, 5.0, 2.8, 22, 10), drift(51.6, 4.6, 5.0, 3.0, 23, -8), drift(45.4, 5.0, 4.4, 2.6, 24), drift(39.0, 7.8, 4.6, 2.6, 25, 12), drift(34.0, 2.4, 4.0, 2.6, 26), drift(25.4, 3.9, 4.6, 2.2, 27, -6),
                   drift(19.6, 5.4, 4.6, 2.8, 28), drift(14.0, 5.6, 5.0, 3.2, 29, 9), drift(8.0, 4.4, 5.0, 2.8, 30), drift(2.6, 6.4, 4.4, 3.0, 31)]
    s["props"] += [{"type": "bollard", "pos": [x, 0.0, z], "size": [0.2, 0.9, 0.2]} for x, z in ((68.6, 2.0), (66.4, 2.0), (68.6, 8.0), (51.0, 2.0), (48.6, 2.0), (36.4, 8.0), (38.6, 8.0), (10.2, 8.0), (5.4, 2.0), (0.8, 2.0))]
    o["strings"] = [[[x, 7.2, 0.4], [x, 7.2, 9.6], 0.7, 0.4] for x in (38.5, 47.0, 57.0)]
    o["lamps"], o["lamp_power"] = [[65.0, 1.7], [41.0, 8.4], [6.4, 1.7]], 150.0

    s["lights"] = [
        light("spot", [32.0, 0.62, 2.0], AMBER, 700, 5.0, 22.0, look_at=[44.0, 0.0, 3.0], spot_angle=36, radius=0.07, shadow=3.0),         # her car's lamps, up the street at whoever comes
        light("spot", [31.9, 0.62, 3.35], AMBER, 700, 0.0, 22.0, look_at=[44.0, 0.0, 4.6], spot_angle=36, radius=0.07),
        light("area", [36.6, 2.6, 2.4], SILVER, 110, 0.0, 9.0, look_at=[31.6, 0.8, 2.6], size=0.9),
        light("area", [22.0, 3.2, 8.4], [1.0, 0.78, 0.48], 0, 4.2, 14.0, look_at=[22.0, 0.0, 6.4], size=6.0),                               # under the marquee (its own lamps light the set)
        light("point", [16.4, 2.7, 1.2], [1.0, 0.95, 0.88], 46, 0.6, 6.0, radius=0.12, unseen=True), light("point", [32.4, 2.0, 8.6], SILVER, 0, 1.4, 8.0, radius=0.3, unseen=True), light("point", [12.6, 2.0, 8.4], SILVER, 0, 1.4, 8.0, radius=0.3, unseen=True),
        light("point", [16.9, 3.7, 0.9], [0.1, 1.0, 0.3], 0, 1.3, 7.0, radius=0.4, unseen=True),                                              # the chemist's cross
        light("point", [42.6, 2.4, 8.3], PINK, 260, 2.2, 12.0, radius=0.5, unseen=True),                                                     # the club's tubes
        light("area", [56.4, 1.7, 0.6], [1.0, 0.7, 0.4], 170, 1.6, 9.0, look_at=[56.4, 0.4, 4.0], size=3.0),                                   # the hotel's lobby
        light("spot", [70.5, 6.6, 8.6], CYAN, 1500, 0.8, 30.0, look_at=[58.0, 3.2, 0.2], spot_angle=60, radius=0.2, unseen=True),             # the square's tubes, round the corner
        light("spot", [50.0, 7.6, 9.2], [0.82, 0.92, 1.0], 2200, 0.0, 26.0, look_at=[36.0, 5.0, 0.0], spot_angle=54, radius=0.1, unseen=True),  # raking along the right-hand fronts
        light("spot", [12.0, 7.6, 8.9], [0.82, 0.92, 1.0], 1700, 0.0, 22.0, look_at=[2.0, 5.0, 0.0], spot_angle=54, radius=0.1, unseen=True),
        light("spot", [-4.0, 9.0, 3.0], [1.0, 0.62, 0.34], 4200, 1.0, 40.0, look_at=[14.0, 0.0, 6.6], spot_angle=50, radius=0.1, unseen=True),     # what burns behind the Munt, down the street
    ]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees.
    for x, z, tx, tz, power in ((67.6, 6.4, 60.0, 5.4, 260.0), (56.0, 3.4, 48.0, 5.4, 260.0), (43.4, 6.6, 35.0, 5.4, 260.0), (32.4, 5.0, 25.0, 7.0, 260.0), (23.6, 4.6, 15.0, 4.8, 260.0), (12.4, 5.6, 4.0, 5.0, 260.0)):
        s["lights"].append(dict(light("area", [x, 4.4, z], [0.8, 0.87, 1.0], 0.0, 0.0, 14.0, look_at=[tx, 1.0, tz]), people_power=power))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 23, "cloud": [[0.006, 0.0095, 0.016], [0.028, 0.035, 0.05]], "glow": [[180, 1.5, [0.8, 0.24, 0.07]], [215, 0.5, [0.5, 0.17, 0.06]], [0, 0.5, [0.35, 0.05, 0.2]]], "moon": [300, 0.5], "light": 0.95}}
    s["render"] = {"exposure": 1.05, "reach": 64.0, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.036, 0.036, 0.046], "start": 20.0, "depth": 170.0, "strength": 0.36}},
                   "air": 0.0024, "air_box": [[-6.0, 0.05, 0.3], [74.0, 9.6, 9.7]]}
    s["fx"] = [{"kind": "flash", "pos": [17.75, 1.72, 2.0], "color": [1.0, 0.94, 0.85], "every": 7.0, "radius": 13.0, "seed": 4}]

    zoned = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        zoned("a", [76.0, 1.5, 8.6], [60.0, 4.2, 3.9], 46, [54.6, 0.0], [W, D]),             # in: the whole street, the marquee and its beams, the tower at the end of it
        zoned("b", [60.4, 1.5, 2.9], [44.0, 2.3, 6.4], 46, [42.8, 0.0], [56.0, D]),            # by the hotel, the club's pink in the water
        zoned("c", [48.2, 1.25, 7.0], [29.0, 2.5, 4.9], 42, [29.4, 0.0], [44.0, D]),           # her car, looking at him; the carpet between them
        zoned("d", [35.6, 1.55, 4.1], [22.4, 4.0, 9.2], 60, [22.2, 0.0], [30.6, D]),          # the front of the theatre, all of it
        zoned("e", [27.4, 1.7, 8.9], [16.6, 1.75, 0.6], 50, [13.6, 0.0], [23.4, 6.0], 2),      # from under the marquee: the cross, the press pen
        zoned("f", [28.4, 1.5, 6.4], [13.0, 2.4, 7.2], 48, [8.2, 0.0], [23.4, D]),             # past the doors, the second light
        zoned("g", [17.6, 1.6, 7.3], [0.0, 4.2, 4.4], 48, [0.0, 0.0], [9.4, D]),               # out: books, and the tower
    ]
    if not any(i["id"] == "showcar" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "showcar", "kind": "examine", "pos": [31.2, 1.0, 4.2], "radius": 1.6,
             "text": "Vera Lindt's car. The engine's under water and the lamps won't go out. There's a glove on the seat, and the door on the far side is open."},
            {"id": "perskooi", "kind": "examine", "pos": [18.6, 1.0, 3.2], "radius": 1.5,
             "text": "The press pen. One of the cameras still works. The last pictures on it are of the theatre's doors, shut, and hands flat on the inside of the glass."},
            {"id": "club_kelder", "kind": "examine", "pos": [42.6, 1.0, 8.6], "radius": 1.7,
             "text": "Club De Kelder. Twelve steps down. The water starts at the third, and the lights are still on under it."},
            {"id": "boekhandel", "kind": "examine", "pos": [5.0, 1.0, 8.0], "radius": 1.7,
             "text": "The whole shop came out through the window. Atlases float. Poetry goes straight down."}]
    interactable(s, "zilvermaan", pos=[18.88, 1.0, 9.2], radius=1.7, text="Theater de Zilvermaan. The premiere of De Zondvloed, sold out, nine o'clock. The doors stand open, and there's still music playing.")
    interactable(s, "shells_snackbar", pos=[34.8, 0.06, 1.3])
    for i, at in (("in_de_straat", [39.6, 0.0, 5.6]), ("bij_de_snackbar", [26.4, 0.0, 6.4])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = at
    s["dead"] = [{"pos": [31.6, -0.012, 6.9], "yaw": 240, "variant": 2, "prone": True, "blood": 0.5}, {"pos": [50.4, -0.012, 0.52], "yaw": 4.0, "variant": 1, "prone": False, "sitting": True, "blood": 0.35}]
    return s


house.MAKERS["reguliersbreestraat"] = reguliersbreestraat

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["reguliersbreestraat"])
