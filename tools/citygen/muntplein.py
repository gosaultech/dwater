# damned_waters/tools/citygen/muntplein.py
"""Purpose: Muntplein, laid out and dressed to docs/art_direction.md. The army shut Rokin, so people climbed the
Munttoren and rang its great bell for help. A helicopter came; its rotor went through the lantern, and it came down in the
square, and so did the bell. Reads the room's file for its story (ids, texts, items, who's in it), replaces its set, and
writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/muntplein.py

The way through: in from the Reguliersbreestraat (east) with the wreck's lamp in his face; round its nose is the army's
line across Rokin (north); between its tail and the tower the alley to the Kalverstraat (north-west); past the bell and
the tower's door, the Bloemenmarkt (south-west).

ELI5: a table with a clock on it that somebody walked into. Everything on the floor came off the clock.
"""
from __future__ import annotations

import math
import sys

import canal_house as house
from canal_house import FLAME, LAMP, interactable, light, loose
from thorbeckeplein import WATER, hero

W, D = 44.0, 36.0
COLD, AMBER, BLUE = [0.74, 0.88, 1.0], [1.0, 0.62, 0.34], [0.08, 0.28, 1.0]
HELI = dict(pos=[25.2, 0.0, 8.4], yaw=-17.0, heel=40.0, dip=2.5)
BELL = (13.2, 22.6)
TOWER = (5.0, 17.0)


def on_heli(x, y, z):
    """Where a spot on the helicopter (its own metres, standing level) ended up in the square."""
    a, b, c = (math.radians(q) for q in (HELI["heel"], HELI["dip"], HELI["yaw"]))
    y, z = y * math.cos(a) + z * math.sin(a), z * math.cos(a) - y * math.sin(a)      # rolled onto its left side (-z)
    x, y = x * math.cos(b) + y * math.sin(b), y * math.cos(b) - x * math.sin(b)
    px, _, pz = HELI["pos"]
    return [round(px + x * math.cos(c) + z * math.sin(c), 2), round(max(0.1, y), 2), round(pz - x * math.sin(c) + z * math.cos(c), 2)]


def ground():
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    plaza = {"ph": "brick_pavement_02", "tint": [0.42, 0.38, 0.36], "wet": 0.95, "puddles": 0.0}
    bed = {"ph": "cobblestone_floor_04", "tint": [0.3, 0.3, 0.31], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    out = []
    for name, a, b, m in (("tower_foot", [0.0, 0.0], [16.0, 24.6], plaza), ("road_n", [16.0, 0.0], [30.6, 24.6], clinker), ("bed", [30.6, 0.0], [33.4, 24.6], bed), ("road_e", [33.4, 0.0], [40.6, 24.6], clinker),
                          ("pavement_e", [40.6, 0.0], [W, 24.6], slabs), ("road_s", [0.0, 24.6], [W, 32.2], clinker), ("pavement_s", [0.0, 32.2], [W, D], slabs)):
        out.append({"name": name, "min": a, "max": b, "y": -0.012, "swell": 0.03, "material": m})
    for a, b in (([15.93, 0.0], [16.07, 24.6]), ([0.0, 24.53], [16.0, 24.67]), ([40.53, 0.0], [40.67, 24.6]), ([0.0, 32.13], [W, 32.27])):
        out.append({"name": "kerb_stone", "min": a, "max": b, "y": 0.012, "material": kerb})
    out.append({"name": "under_s", "min": [0.0, D], "max": [W, D + 12.0], "y": -0.07, "material": clinker})
    return out


def fronts(o):
    """The two on the east side by the street, and the row along the south: their windows out of the rotor's way, or not."""
    old = {round(f["z0"]): f for f in o["facades"] if f["facing"] == "west"}
    cafe, delft = old[0], old[24]
    row = lambda x0, x1, seed, brick, tint, storeys, bays, gable, shop: {"facing": "north", "storeys": storeys, "bays": bays, "gable": gable, "seed": seed, "lit": 0.05, "x0": x0, "x1": x1, "z": D, "stoop": 0.0,
                                                                         "brick": brick, "tint": tint, "shop": shop}
    name = lambda text, kind, room, door, **k: {"name": text, "kind": kind, "room": room, "sign": [0.9, 0.84, 0.7], "frame": [0.02, 0.035, 0.03], "font": "DejaVuSerif-Bold.ttf", "glow": 0.0, "power": 0.0,
                                                "sign_strength": 0.05, "door_bay": door, "neon": False, "window_neon": False, **k}
    cafe.update(brick="medieval_red_brick", tint=[0.52, 0.45, 0.42], lit=0.05)
    cafe["shop"].update(glow=1.3, power=95.0, sign_strength=2.0, neon=False, frame=[0.05, 0.018, 0.014], smashed=[1], awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], awning_fallen=0.6)
    delft.update(brick="dark_brick_wall", tint=[0.6, 0.56, 0.53], lit=0.05)
    delft["shop"].update(glow=0.0, power=0.0, sign_strength=0.05, neon=False, frame=[0.014, 0.022, 0.05], awning=[[0.014, 0.022, 0.06], [0.095, 0.088, 0.075]], awning_fallen=1.0, smashed=[0, 2])
    south = [row(0.05, 10.4, 411, "red_brick_03", [0.52, 0.47, 0.45], [4.3, 3.5, 3.3, 3.0], 3, "cornice", name("LEDERWAREN VAN DER ZEE", "souvenir", "small_empty_room_2", 1, smashed=[0])),
             row(10.45, 21.0, 412, "dark_brick_wall", [0.7, 0.64, 0.6], [4.4, 3.6, 3.3, 3.0], 4, "cornice", name("KOFFIEHUIS DE STUIVER", "cafe", "warm_bar", 2, glow=0.35, power=16.0, sign_strength=1.0)),
             row(21.05, 31.4, 413, "medieval_red_brick", [0.5, 0.43, 0.4], [4.2, 3.4, 3.2, 2.8], 3, "bell", name("SIGAREN \u00b7 DE RIJKSDAALDER", "souvenir", "fireplace", 1)),
             row(31.45, 43.95, 414, "red_brick_03", [0.5, 0.46, 0.44], [4.5, 3.6, 3.4, 3.1], 4, "cornice", name("MUZIEKHANDEL ALLEGRO", "books", "unfinished_office_night", 1, smashed=[3]))]
    for i, f in enumerate([cafe, delft, *south]):
        f["fine"] = {"arch": "segment" if i % 3 else "flat", "stone": i % 2 == 0, "pipe": ["r"], "drawn": 0.55, "broken": 0.34, "pipe_gone": 1 if i % 3 == 1 else None}
    delft["fine"].update(sheets=[{"u": 5.0, "v": 7.6, "text": "NIET NAAR|DE DAM"}])
    south[1]["fine"].update(ivy=[0.4, 2.6, 8.5])
    south[3]["fine"].update(lit={"6": ["small_empty_room_2", 0.3]})
    return [cafe, delft, *south]


def muntplein(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/muntplein.json \u2014 RoomSpec for Muntplein (the city storey): the square over the water where the Singel begins and "
                  "Rokin runs north, the Munttoren on its corner with its clock stopped at 11:47, its lantern broken open, the helicopter that did it lying in the square "
                  "and the great bell gone through the paving. Every business name is made up. Laid out by tools/citygen/muntplein.py. "
                  "Outdoor: no walls or roof of its own (street.py, city.py and landmarks.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    o["ground"], o["parks"], o["rows"] = ground(), [], []
    o["facades"] = fronts(o)
    o["tracks"] = [dict(t, y=-0.018, poles=False) for t in o["tracks"]]          # let into the bricks; the wire hangs from the fronts
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, D]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=7.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, line, count, seed, wide=1.0: loose("koffers", [x, 0.0, z], [line, 0.7, wide], yaw, count=count, seed=seed)
    wall = lambda x, z, w, yaw=0, h=0.95: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    shut = lambda x, z, w, d, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.4, d]}
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    at = on_heli
    s["props"] = [
        # ── the tower, and what it lost ──
        {"type": "munttoren", "pos": [TOWER[0], 0.0, TOWER[1]], "size": [7.0, 36.0, 7.0], "yaw": 0, "struck": 20.0, "sheets": [{"side": "z", "at": 0.2, "text": "41 MENSEN|HIERBOVEN"}, {"side": "x", "at": 0.3, "text": "HELP"}]},
        {"type": "klok", "pos": [BELL[0], 0.0, BELL[1]], "yaw": 35, "size": [1.9, 1.5, 1.9], "wide": 1.6, "lean": 34, "sink": 0.32, "seed": 6, "collide": False},
        {"type": "krater", "pos": [BELL[0], 0.0, BELL[1]], "size": [3.9, 0.4, 3.7], "seed": 4, "collide": False}, shut(BELL[0], BELL[1], 2.9, 2.7, 35),
        wall(2.0, 21.4, 4.4, -3, 0.72), hek(1.3, 12.4, 4, 2.5), wall(7.6, 21.5, 2.4, 9, 0.72), bags(5.4, 23.4, 4, 5.0, 9, 3, 1.1),
        # ── the helicopter ──
        {"type": "helikopter", "pos": HELI["pos"], "yaw": HELI["yaw"], "size": [17.0, 4.4, 3.6], "heel": HELI["heel"], "dip": HELI["dip"], "lamp": 1.0, "cabin": 90.0, "seed": 11, "collide": False},
        shut(*at(1.5, 1.6, 0.0)[::2], 11.6, 4.6, HELI["yaw"]), shut(*at(-7.0, 2.0, 0.5)[::2], 6.4, 2.4, HELI["yaw"] + 24),
        loose("rotorblad", [18.6, 0.04, 28.6], [6.6, 0.1, 0.5], 24, long=6.4, bend=0.01), {"type": "rubble", "pos": [10.6, 0, 9.6], "yaw": 60, "size": [2.6, 0.5, 1.6], "seed": 12, "beams": 4},
        # ── the army's line across Rokin, and where it was pushed flat ──
        wall(20.9, 0.7, 5.6), wall(26.4, 0.8, 5.4, 2), wall(36.0, 0.8, 5.4, -3), wall(41.4, 0.7, 5.2), wall(20.6, 0.95, 4.4, 1, 0.5), wall(41.6, 1.0, 4.0, -2, 0.5),
        hek(22.6, 1.9, 3, 7.5, down=[1]), hek(38.4, 2.2, -5, 7.5, down=[0]), hek(30.4, 3.4, 28, 2.5, down=[0]), hek(17.4, 2.7, 84, 5.0), hek(25.1, 2.6, 96, 2.5), hek(41.8, 12.6, 8, 5.0), hek(39.2, 9.8, 92, 5.0), hek(42.7, 24.5, 4, 2.5), hek(37.9, 29.6, 24, 5.0),
        hero("light_tower_site", [38.4, 0.0, -1.6], 200, [1.6, 5.0, 1.6], collide=False),
        {"type": "evac_board", "pos": [35.4, 0.0, 4.6], "yaw": 8, "size": [2.0, 1.8, 0.8], "to": "CENTRAAL", "arrow": "up", "after": True},
        # ── what the water made of the caf\u00e9's terrace ──
        {"type": "jam", "pos": [41.5, 0.0, 5.3], "yaw": 86, "size": [4.4, 1.2, 2.6], "seed": 14, "chairs": 16, "tables": 4}, hero("parasol", [41.4, 0.0, 9.6], 40, [0.6, 2.6, 0.6], collide=False),
        # ── the queue to the tower's door: everybody who couldn't leave ──
        hek(33.4, 26.6, -3), hek(21.2, 25.7, 5, 7.5, down=[2]), hek(27.6, 30.8, 2, 5.0, down=[1]), hek(16.4, 30.6, -6, 5.0),
        bags(29.4, 28.2, 3, 5.0, 9, 5, 1.4), bags(21.4, 29.0, -4, 5.0, 8, 7, 1.4),
        {"type": "kiosk", "pos": [34.6, 0.0, 32.0], "yaw": 180, "size": [2.6, 3.2, 2.6], "name": "TABAK"}, wall(37.9, 31.0, 5.0, 8, 0.72), wall(33.4, 34.6, 3.0, 88, 0.72),
        hero("wreck_wagon", [41.7, -0.05, 26.5], 14, [4.2, 1.5, 1.8]), {"type": "bench", "pos": [24.4, 0.0, 33.8], "yaw": 180, "size": [1.8, 0.85, 0.5]},
        {"type": "bike", "pos": [12.2, -0.02, 34.6], "yaw": 6, "size": [1.8, 1.1, 0.5]}, {"type": "bike", "pos": [14.1, -0.02, 34.5], "yaw": -9, "size": [1.8, 1.1, 0.5]}, loose("bike", [16.0, 0.05, 34.2], [1.8, 1.1, 0.5], 20, roll=74),
        # ── the two waters: parapets, and a gap in one ──
        {"type": "railing", "pos": [0.25, 0.0, 8.6], "yaw": 90, "size": [9.6, 1.05, 0.1]}, {"type": "railing", "pos": [0.25, 0.0, 22.4], "yaw": 90, "size": [3.4, 1.05, 0.1]},
        {"type": "railing", "pos": [9.0, 0.0, 0.25], "yaw": 0, "size": [18.0, 1.05, 0.1]},
    ]
    s["props"] += [drift(35.6, 21.4, 5.0, 3.0, 1), drift(27.4, 17.2, 5.2, 3.0, 2, 10), drift(19.6, 20.4, 5.0, 3.4, 3), drift(11.0, 27.6, 5.0, 3.0, 4, -8), drift(4.0, 30.4, 5.0, 3.0, 5), drift(14.0, 12.6, 4.6, 3.4, 6, 20), drift(5.6, 6.0, 5.4, 3.4, 7),
                   drift(37.6, 6.6, 4.6, 3.4, 8), drift(28.6, 3.0, 5.0, 2.4, 9), drift(25.4, 31.6, 5.0, 2.6, 10), drift(36.0, 29.6, 5.0, 2.8, 11)]
    s["props"] += [{"type": "bollard", "pos": [x, 0.0, z], "size": [0.2, 0.9, 0.2]} for x, z in ((1.1, 24.9), (2.7, 25.0), (18.4, 1.0), (18.4, 2.8))]
    o["lamps"], o["lamp_power"] = [[12.4, 8.4], [18.2, 33.0], [39.4, 14.6], [27.6, 25.2], [31.0, 31.9], [2.4, 6.6]], 150.0

    nose, engine, tail = at(6.4, 1.0, 0.45), at(1.4, 3.6, -0.1), at(-9.4, 3.2, 0.0)
    s["lights"] = [
        light("spot", nose, COLD, 5200, 14, 26.0, look_at=[43.0, 0.3, 17.4], spot_angle=40, radius=0.06, shadow=3.0),                    # its landing light, along the water to the street
        light("point", [engine[0], engine[1] + 0.5, engine[2]], FLAME, 520, 3.4, 13.0, radius=0.35, flicker=True, unseen=True),            # what still burns in its engines
        light("point", at(0.6, 2.4, 1.9), AMBER, 90, 1.2, 7.0, radius=0.3, unseen=True),                                                   # its cabin lamp, out through the door
        light("spot", [38.2, 5.2, -1.2], COLD, 9000, 3.0, 26.0, look_at=[27.0, 0.6, 9.0], spot_angle=58, radius=0.1, shadow=3.0, unseen=True),      # the army's lamps, still on the line
        light("area", [33.0, 3.4, -9.0], BLUE, 520, 1.0, 18.0, look_at=[32.0, 1.0, 6.0], size=2.0, unseen=True),
        light("spot", [14.6, 0.5, 24.8], [1.0, 0.8, 0.56], 700, 0.0, 9.0, look_at=[13.2, 0.9, 22.4], spot_angle=70, radius=0.12, unseen=True),        # one of the tower's floodlights, knocked round to the bell
        light("area", [41.6, 1.7, 7.0], LAMP, 260, 1.8, 9.0, look_at=[36.0, 0.5, 8.0], size=3.0),                                          # the caf\u00e9
        light("area", [15.6, 1.9, 34.6], LAMP, 70, 0.8, 7.0, look_at=[15.6, 0.4, 30.0], size=2.4),
        light("spot", [9.4, 0.5, 26.4], [1.0, 0.82, 0.6], 2600, 1.6, 24.0, look_at=[5.0, 11.0, 20.5], spot_angle=60, radius=0.12, unseen=True),       # up the front of the tower: the sheet, the door
        light("spot", [49.6, 3.9, 19.4], [1.0, 0.86, 0.68], 420, 0.0, 9.0, look_at=[45.9, 0.9, 22.2], spot_angle=50, radius=0.12, unseen=True),      # the cinema's canopy, behind the lens, on the board in the street
        light("spot", [30.0, 7.4, 33.4], COLD, 2600, 0.0, 24.0, look_at=[14.0, 4.6, 36.0], spot_angle=54, radius=0.08, unseen=True),       # raking along the south row
    ]
    for x, z, tx, tz, power in ((47.0, 23.0, 37.0, 18.0, 420.0), (41.6, -3.0, 34.0, 5.0, 420.0), (9.6, 29.0, 20.0, 20.0, 560.0), (19.0, 27.0, 12.0, 18.0, 420.0), (0.0, -1.0, 9.0, 7.0, 760.0), (-3.0, 33.0, 6.0, 29.0, 420.0), (42.0, 34.6, 28.0, 29.0, 1000.0)):
        s["lights"].append(dict(light("area", [x, 4.4, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 31, "cloud": [[0.005, 0.0095, 0.0165], [0.024, 0.036, 0.052]], "glow": [[0, 0.5, [0.5, 0.17, 0.05]], [90, 0.45, [0.5, 0.13, 0.04]], [270, 0.55, [0.42, 0.06, 0.12]]], "moon": [215, 0.42], "light": 0.95}}
    s["render"] = {"exposure": 1.05, "reach": 64.0, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 22.0, "depth": 190.0, "strength": 0.34}},
                   "air": 0.0026, "air_box": [[0.4, 0.05, 0.6], [43.5, 9.6, 35.5]]}
    s["fx"] = [{"kind": "fire", "pos": engine, "size": 1.2, "seed": 3}, {"kind": "smoke", "pos": [engine[0], engine[1] + 1.2, engine[2]], "size": 2.4, "seed": 4},
               {"kind": "strobe", "pos": tail, "color": [1.0, 0.05, 0.03], "rate": 0.8, "seed": 21}, {"kind": "strobe", "pos": [35.0, 1.6, -7.0], "color": [0.1, 0.3, 1.0], "rate": 1.55, "seed": 70},
               {"kind": "sparks", "pos": [31.0, 0.05, 14.4], "every": 3.1, "seed": 8}]

    zoned = lambda i, pos, look, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": look, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        zoned("a", [50.4, 1.6, 21.9], [22.0, 6.4, 13.8], 46, [27.6, 11.6], [W, 25.5]),        # in: its lamp in his face, the clock over it stopped
        zoned("b", [41.6, 2.5, -3.0], [28.4, 1.8, 9.2], 50, [24.9, 0.0], [40.4, 13.0]),           # on the army's line: him, the wreck, its engines burning
        zoned("c", [10.0, 1.4, 30.2], [25.4, 3.2, 9.4], 50, [15.0, 6.6], [28.8, 26.4]),       # all of it from the side: its belly, its door open on a lit cabin
        zoned("d", [17.4, 1.1, 28.4], [8.2, 6.2, 14.6], 53, [7.6, 11.4], [16.2, 26.4]),        # the bell, and where it came from
        zoned("e", [-4.2, 2.3, 0.9], [12.6, 1.6, 8.0], 53, [0.0, 0.0], [17.6, 13.8]),          # its broken tail, from the alley
        zoned("f", [-5.8, 2.3, 33.4], [9.6, 2.8, 27.6], 50, [0.0, 20.4], [16.4, D]),           # the tower's door, the sheet over it
        zoned("g", [43.6, 5.8, 35.4], [20.0, 0.6, 21.4], 50, [16.0, 25.2], [40.0, D]),            # over the queue: the whole of it
    ]
    interactable(s, "munttoren", pos=[5.2, 1.0, 21.9], radius=1.9, text="The Munttoren. Its clock stopped at 11:47. Forty-one people climbed it and rang for help. The door is wedged from inside, and nobody answers. "
                 "What's left of the carillon still tries its tune every quarter hour.")
    interactable(s, "rokin", pos=[28.4, 1.0, 1.8], radius=1.7)
    interactable(s, "police_belt", pos=[33.6, 0.05, 2.4])
    interactable(s, "singel", pos=[0.9, 1.0, 9.0], radius=1.5)
    if not any(i["id"] == "helikopter" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "helikopter", "kind": "examine", "pos": [round(q, 2) for q in (29.4, 1.0, 13.6)], "radius": 2.2,
             "text": "Coastguard, R-11. It came for the people in the tower. The stretcher is still half out of its door. Both pilots' belts are undone."},
            {"id": "klok", "kind": "examine", "pos": [11.0, 1.0, 24.0], "radius": 1.9,
             "text": "The great bell. VIVOS VOCO, MORTVOS PLANGO: I call the living, I mourn the dead. They rang it all night. The dead came too."}]
    for i, p in (("op_de_munt", [21.0, 0.0, 17.0]), ("bij_de_toren", [9.8, 0.0, 26.6])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
                e.pop("pos0", None)
    s["spawns"]["from_rokin"]["pos"] = [32.5, 0.0, 2.0]          # in through the gap, clear of the barrier that was pushed flat
    s["dead"] = [{"pos": [2.4, -0.012, 23.4], "yaw": 20, "variant": 1, "prone": False, "sitting": True, "blood": 0.35}, {"pos": [24.6, -0.012, 15.4], "yaw": 62, "variant": 0, "prone": True, "blood": 0.6}]
    return s


house.MAKERS["muntplein"] = muntplein

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["muntplein"])
