# damned_waters/tools/citygen/rembrandtplein.py
"""Purpose: Rembrandtplein, laid out and dressed to docs/art_direction.md. The one square where the power never went:
the neon still burns, the great screen still shows its advert, tram 4 stands at its stop with every light on, and the evacuation that was queued up for it is
gone. The east side has fallen into the garage under it, with a police car. Reads the room's file for its story (ids, texts,
items, who's in it), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins
canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/rembrandtplein.py

The way through: in from Thorbeckeplein (south), up the queue's lanes to Rembrandt, along the lit side of the tram to
its nose, and west down its headlamps into the Reguliersbreestraat; Grand Cafe de Lantaarn is on the corner.

ELI5: a fairground after closing time where nobody turned the lights off, or came back.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import FLAME, LAMP, interactable, light, loose, ph
from thorbeckeplein import BULBS, WATER, hero, tree

W, D = 60.0, 50.0
TUBE = [0.82, 1.0, 0.94]    # the tram's own light: cold, a little green
RED, PINK, CYAN = [1.0, 0.07, 0.04], [1.0, 0.1, 0.42], [0.08, 0.7, 1.0]
GOLD, VIOLET, GREEN, COLD = [1.0, 0.5, 0.08], [0.5, 0.2, 1.0], [0.12, 1.0, 0.3], [0.74, 0.88, 1.0]
HOLE = (43.0, 17.0, 56.0, 31.0)       # x0, z0, x1, z1: what fell in
EAST = 42.6                           # as far that way as he gets


def ground():
    """Wet paving from front to front: clinkers on the roads, slabs on the square, a strip of asphalt under the rails;
    and no ground at all where the hole is (the hole brings its own)."""
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    plaza = {"ph": "brick_pavement_02", "tint": [0.42, 0.38, 0.36], "wet": 0.95, "puddles": 0.0}
    bed = {"ph": "cobblestone_floor_04", "tint": [0.3, 0.3, 0.31], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    x0, z0, x1, z1 = HOLE
    out = []
    for name, a, b, m in (("pavement_n", [0.0, 0.0], [W, 3.4], slabs), ("road_n", [0.0, 3.4], [W, 5.7], clinker), ("bed", [0.0, 5.7], [W, 8.3], bed), ("road_s", [0.0, 8.3], [W, 12.4], clinker),
                          ("pavement_w", [0.0, 12.4], [6.4, D], slabs), ("road_w", [6.4, 12.4], [11.0, D], clinker), ("square_w", [11.0, 12.4], [x0, D], plaza),
                          ("road_e1", [x0, 12.4], [W, z0], clinker), ("road_e2", [x1, z0], [W, z1], clinker), ("road_e3", [x0, z1], [W, D], clinker)):
        out.append({"name": name, "min": a, "max": b, "y": -0.012, "swell": 0.026, "material": m})
    for a, b in (([0.0, 3.33], [W, 3.47]), ([6.33, 12.4], [6.47, D]), ([10.93, 12.4], [11.07, D]), ([11.0, 12.33], [x0, 12.47])):
        out.append({"name": "kerb_stone", "min": a, "max": b, "y": 0.012, "material": kerb})
    for name, a, b in (("under_s", [0.0, D], [W, D + 14.0]), ("under_w", [-14.0, -4.0], [0.0, D]), ("under_e", [W, -4.0], [W + 14.0, D])):
        out.append({"name": name, "min": a, "max": b, "y": -0.07, "material": clinker})     # (below any dip in the next street's paving, or it shows through it, black)
    return out


def fronts(o):
    """The east side is all tubes. The north and the west have what light the customers left on."""
    o["facades"] = [f for f in o["facades"] if f["facing"] != "west" or round(f["z0"]) not in (10, 19)]             # (two houses gone for the club with the screen)
    by = {(f["facing"], round(f["z0"] if "z0" in f else f["x0"])): f for f in o["facades"]}
    west, east, north, south = (lambda q, side=side: by[(side, q)] for side in ("east", "west", "south", "north"))
    look = {("dark_brick_wall", (0.6, 0.56, 0.53)): (west(10), north(23), south(0)), ("medieval_red_brick", (0.52, 0.45, 0.42)): (west(22), east(0), east(38), north(14), south(44)),
            ("red_brick_03", (0.52, 0.47, 0.45)): (west(31), north(0), north(46), south(52)), ("dark_brick_wall", (0.7, 0.64, 0.6)): (west(40), east(29), north(37), south(10))}
    for (brick, tint), fs in look.items():
        for f in fs:
            f.update(brick=brick, tint=list(tint), lit=0.05)
            f.pop("paint", None)
            if f.get("shop", {}).get("name"):
                c = f["shop"].get("frame", [0.02, 0.03, 0.03])
                f["shop"].update(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False, frame=[round(min(q, 0.04 + 0.06 * q), 4) if max(c) > 0.12 else q for q in c])
    east(0)["shop"].update(name="KARAOKE BAR DE STER", blade="KARAOKE")
    for q, sign, seed in ((0, CYAN, 1), (29, GOLD, 4), (38, VIOLET, 5)):       # the night side: its names are signs of their own (tools/blender/reclame.py)
        east(q)["shop"].update(neon=False, sign=sign, sign_strength=1.0, glow=0.35, power=26.0, window_neon=False, light=sign, smashed=[seed % 3])
        east(q)["shop"].pop("blade", None)
        east(q)["lit"] = 0.12
    west(10)["shop"].update(glow=1.6, power=130.0, sign_strength=2.4, party=6, door_bay=3, awning=None, smashed=[])
    west(22)["shop"].update(awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], awning_fallen=1.2, smashed=[0])
    west(31)["shop"].update(awning=[[0.014, 0.036, 0.022], [0.095, 0.088, 0.058]], awning_fallen=0.4)
    west(40)["shop"].update(neon=True, sign=GREEN, sign_strength=6.0, glow=0.1, power=10.0)
    north(0)["shop"].update(glow=0.55, power=30.0, sign_strength=1.6, smashed=[1])
    north(14)["shop"].update(awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], awning_fallen=0.8)
    north(23)["shop"].update(glow=0.5, power=30.0, sign_strength=1.6)
    north(37)["shop"].update(smashed=[0, 2])
    north(46)["shop"].update(glow=0.25, power=12.0, sign_strength=1.2)
    near = [west(10), west(22), west(31), north(0), north(14), north(23), north(37), north(46), east(0), east(29), east(38)]
    for i, f in enumerate(near):               # built to be looked at (tools/blender/gevel.py)
        f["fine"] = {"arch": "segment" if i % 3 else "flat", "stone": i % 3 == 0, "pipe": ["r"], "drawn": 0.6, "broken": 0.2, "pipe_gone": 1 if i % 4 == 1 else None}
    for f in (south(0), south(10), south(44), south(52)):
        f.pop("fine", None)
    west(22)["fine"].update(sheets=[{"u": 4.4, "v": 7.4, "text": "TRAM 4|KWAM NIET"}])
    west(10)["fine"].update(lit={"7": ["warm_bar", 0.3]})
    north(14)["fine"].update(ivy=[0.4, 3.4, 9.5])
    north(23)["fine"].update(lit={"6": ["small_empty_room_2", 0.3], "7": ["small_empty_room_2", 0.3]})
    east(0)["fine"].update(lit={"2": ["warm_bar", 0.3]})
    east(29)["fine"].update(lit={str(i): [[0.34, 0.05, 1.0], 2.6] for i in (0, 1, 2, 4)})                       # a violet lamp in every window, as they do
    east(38)["fine"].update(lit={str(i): [[0.5, 0.04, 0.85], 1.8] for i in (5, 6, 8)})
    return o["facades"]


def rembrandtplein(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/rembrandtplein.json \u2014 RoomSpec for Rembrandtplein (the city storey): the square of big caf\u00e9s and clubs round "
                  "the painter on his plinth, neon on the fronts, a tram stopped at its stop with its lights on and its doors open, the east side fallen in. "
                  "Every business name is made up. The power is still on; nobody is there. Laid out by tools/citygen/rembrandtplein.py. "
                  "Outdoor: no walls or roof of its own (street.py and city.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    o["ground"], o["parks"] = ground(), []
    o["facades"] = fronts(o)
    o["tracks"] = [{"from": [-14.0, 7.0], "to": [74.0, 7.0], "y": 0.0}]
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, D]], "water_hole": list(HOLE), "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=7.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, line, count, seed, wide=1.0: loose("koffers", [x, 0.0, z], [line, 0.7, wide], yaw, count=count, seed=seed)
    s["props"] = [
        # ── tram 4: the last one. It never left ──
        {"type": "city_tram", "pos": [36.0, 0.0, 7.0], "yaw": 0, "size": [30.0, 3.4, 2.5], "board": "4  CENTRAAL", "number": "2041", "open": [0, 1], "jammed": [2], "dark": [4], "gone": [[2, 1, 0], [4, 1, 2]], "power": 420.0, "seed": 4},
        {"type": "halte", "pos": [36.6, 0.0, 9.95], "yaw": 0, "size": [11.0, 0.2, 2.5], "board": "4  CENTRAAL", "shelter": 1.6, "post": -4.2, "gone": [1], "power": 26.0},
        # the way round behind it is shut: the army's flood wall, and the bicycles the water stacked on it
        {"type": "sandbags", "pos": [23.4, 0, 2.7], "yaw": 88, "size": [5.6, 0.95, 0.45]}, {"type": "sandbags", "pos": [24.0, 0, 2.4], "yaw": 92, "size": [4.6, 0.6, 0.45]},
        {"type": "bike", "pos": [22.3, -0.02, 1.4], "yaw": 62, "size": [1.8, 1.1, 0.5]}, {"type": "bike", "pos": [22.6, 0.02, 3.6], "yaw": 100, "size": [1.8, 1.1, 0.5]}, loose("bike", [22.0, 0.05, 2.6], [1.8, 1.1, 0.5], 80, roll=70),
        # ── the painter ──
        {"type": "monument", "pos": [30.0, 0.0, 26.0], "yaw": 0, "size": [1.45, 6.0, 1.45], "name": "REMBRANDT", "plinth": 3.0, "figure": "statue_painter", "sink": 0.125, "turn": 0, "letters": 0.17},
        # ── the queue: two lanes of barriers to the front door of the tram, and what people were told to leave ──
        hek(24.0, 17.2, 90), hek(24.0, 24.8, 90, down=[2]), hek(23.2, 28.7, 4, 2.5), hek(28.4, 17.6, 90, down=[1], ribbon=-3.2),
        bags(26.2, 17.4, 84, 8.6, 15, 3, 1.7), bags(29.4, 13.2, 6, 3.4, 5, 5),
        # ── the hole ──
        {"type": "kuil", "pos": [(HOLE[0] + HOLE[2]) / 2, 0.0, (HOLE[1] + HOLE[3]) / 2], "size": [HOLE[2] - HOLE[0], 0.1, HOLE[3] - HOLE[1]], "deep": 4.2, "seed": 3, "level": -0.012, "water": WATER, "sewer": 200, "drain": 250, "cables": 215,
         "cars": [["wreck_blue", -1.9, -8.9, -84], ["wreck_wagon", 2.4, -9.3, 95], ["wreck_wagon", -9.0, -1.4, 4]],
         "material": {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}},
        loose("politieauto", [51.2, -2.5, 24.6], [4.7, 1.5, 1.8], 208, roll=-40, pitch=-7),
        hek(EAST, 13.0, 90, ribbon=2.0), hek(EAST, 20.6, 90, down=[1]), hek(EAST, 28.2, 90, down=[0, 2]),
        {"type": "rubble", "pos": [43.0, 0, 33.6], "yaw": 84, "size": [4.6, 0.8, 1.7], "seed": 29, "beams": 6},
        # ── the south side: the flower stall, benches, the trees; the corral the queue came in by ──
        {"type": "kiosk", "pos": [39.6, 0.0, 45.6], "yaw": -90, "size": [2.6, 3.2, 2.6], "name": "BLOEMEN"},
        hek(36.6, 48.9, 94, 2.8), hek(37.6, 47.3, 8, 2.4), hek(38.2, 43.5, 14, 2.5), {"type": "sandbags", "pos": [39.4, 0, 41.4], "yaw": 38, "size": [5.4, 0.72, 0.45]}, {"type": "sandbags", "pos": [42.2, 0, 37.8], "yaw": 78, "size": [4.4, 0.72, 0.45]},
        hek(26.6, 46.2, 90, ribbon=-1.0), hek(24.6, 40.0, 122, 5.0), {"type": "jam", "pos": [22.4, 0.0, 36.2], "yaw": 78, "size": [3.6, 1.15, 2.4], "seed": 8, "chairs": 13, "tables": 2}, hek(22.6, 31.6, 90, 5.4, down=[1]),
        # and across the west side of the square, from the lanes to the terraces
        hek(20.4, 14.4, 6), {"type": "jam", "pos": [15.0, 0.0, 15.4], "yaw": 20, "size": [3.4, 1.1, 2.2], "seed": 3, "chairs": 12, "tables": 3}, hek(11.6, 16.6, 12, 5.0), hek(9.2, 21.2, 90), {"type": "jam", "pos": [7.6, 0.0, 25.6], "yaw": 30, "size": [3.6, 1.1, 2.2], "seed": 5, "chairs": 11, "tables": 2},
        hek(4.2, 25.8, 2, 5.0), {"type": "jam", "pos": [0.9, 0.0, 25.7], "yaw": 5, "size": [2.4, 1.2, 2.2], "seed": 21, "chairs": 12, "tables": 3},
        hek(30.6, 40.8, 90, 5.0), hek(30.4, 34.2, 90, 5.0, down=[0]), dict(bags(28.8, 39.6, 88, 9.0, 13, 7, 1.6), side=-84), dict(bags(32.0, 44.6, 70, 4.0, 5, 9), side=-62),
        {"type": "evac_board", "pos": [35.0, 0.0, 34.4], "yaw": -4, "size": [2.0, 1.8, 0.8], "to": "CENTRAAL", "arrow": "up", "after": True},
        tree(25.4, 30.2, 401), tree(36.6, 19.4, 402), tree(37.4, 34.6, 403), tree(14.6, 21.4, 404), tree(16.4, 35.0, 405), tree(11.6, 44.0, 406), tree(47.6, 39.6, 407), tree(22.8, 45.6, 408),
        {"type": "bench", "pos": [33.6, 0.0, 28.6], "yaw": 90, "size": [1.8, 0.85, 0.5]},
        # ── the terrace of De Lantaarn ──
        {"type": "bistro", "pos": [2.6, 0.0, 16.0], "size": [0.7, 0.75, 0.7], "chairs": 3, "over": [1], "turn": 40, "lit": True},
        {"type": "bistro", "pos": [2.4, 0.0, 18.2], "size": [0.7, 0.75, 0.7], "chairs": 3, "turn": 10}, {"type": "bistro", "pos": [2.7, 0.0, 21.6], "size": [0.7, 0.75, 0.7], "chairs": 3, "over": [0, 2], "turn": 80, "lit": True},
        hero("parasol", [5.0, 0.0, 20.0], 200, [0.6, 2.6, 0.6], collide=False), hero("patio_heater", [3.2, 0.0, 24.3], 20, [0.5, 2.25, 0.5]),
        hero("wreck_blue", [17.6, -0.05, 20.4], 24, [3.75, 1.5, 1.75]),
        # ── the way out west ──
        {"type": "sandbags", "pos": [1.7, 0, 0.9], "yaw": 6, "size": [3.2, 0.72, 0.4]}, {"type": "bike", "pos": [9.6, -0.02, 1.0], "yaw": 6, "size": [1.8, 1.1, 0.5]}, {"type": "bike", "pos": [11.5, -0.02, 1.1], "yaw": -8, "size": [1.8, 1.1, 0.5]},
        # ── the tubes ──
        {"type": "schermclub", "pos": [60.0, 0.0, 19.52], "yaw": -90, "size": [18.9, 16.2, 6.0], "name": "NEONZAAL", "power": 1700.0, "strength": 2.5, "collide": False},
        loose("neonnaam", [59.6, 7.45, 5.0], [5.0, 1.3, 0.2], -90, text="De Ster", high=1.2, color=[1.0, 0.05, 0.12], light=160.0), loose("bakletters", [59.6, 11.05, 5.0], [4.0, 0.6, 0.2], -90, text="KARAOKE", high=0.52, gap=1.4, color=[0.12, 0.72, 1.0], strength=7.0, light=800.0),
        loose("lampensnoer", [59.72, 4.75, 5.0], [9.6, 9.6, 0.1], -90, rows=[0.0, 3.55, 6.9, 10.1], light=60.0, seed=2),
        loose("neonnaam", [59.6, 7.15, 33.5], [6.0, 1.0, 0.2], -90, text="Het Gouden Kalf", font="sacramento", high=1.0, color=GOLD, tray=[0.06, 0.035, 0.006], light=640.0), loose("bakletters", [59.6, 10.7, 33.5], [4.0, 0.5, 0.2], -90, text="BAR \u00b7 GRILL", high=0.42, gap=1.2, color=GREEN, strength=5.0, dead=[8]),
        loose("bakletters", [59.6, 7.62, 44.0], [9.0, 1.1, 0.2], -90, text="MAANLICHT", font="limelight", high=1.12, gap=1.06, color=[0.42, 0.14, 1.0], strength=7.5, dead=[6], light=620.0),
        loose("markies", [59.7, 3.75, 5.0], [9.2, 0.75, 2.7], -90, text="DE STER", cloth=[0.13, 0.012, 0.016], light=60.0, seed=1), loose("markies", [59.7, 3.7, 33.5], [8.4, 0.75, 2.8], -90, text="HET GOUDEN KALF", cloth=[0.012, 0.035, 0.022], torn=0.42, light=70.0, seed=2),
        loose("markies", [59.7, 3.85, 44.0], [11.2, 0.8, 3.0], -90, text="MAANLICHT", cloth=[0.016, 0.015, 0.018], light=90.0, glow=[0.6, 0.2, 1.0], seed=3),
    ]
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    s["props"] += [drift(33.0, 45.0, 5.0, 3.0, 1), drift(24.6, 39.6, 4.6, 3.0, 2, 20), drift(34.0, 38.6, 4.0, 3.6, 3), drift(38.6, 31.0, 4.6, 3.4, 4, -10), drift(27.0, 31.0, 4.0, 3.0, 5), drift(34.6, 23.0, 4.6, 3.0, 6, 14),
                   drift(22.0, 24.4, 5.0, 3.2, 7), drift(31.6, 13.8, 5.2, 2.6, 8, -8), drift(39.4, 14.4, 4.0, 2.8, 9), drift(19.4, 10.4, 5.0, 2.6, 10), drift(12.6, 17.0, 4.4, 3.6, 11), drift(6.6, 11.4, 4.6, 2.6, 12), drift(4.4, 3.0, 5.0, 2.6, 13), drift(14.0, 4.0, 5.0, 2.4, 14)]
    s["props"] += [{"type": "bollard", "pos": [x, 0.0, z], "size": [0.2, 0.9, 0.2]} for x, z in ((0.5, 9.6), (1.9, 9.9), (3.4, 10.1), (26.2, 49.6), (38.0, 49.6))]
    o["strings"] = [[[0.5, 3.7, 10.8], [5.0, 3.0, 16.0], 0.35, 0.45], [[5.0, 3.0, 16.0], [0.5, 3.7, 21.4], 0.35, 0.45], [[0.5, 3.7, 21.4], [5.4, 3.0, 26.0], 0.4, 0.45], [[5.4, 3.0, 26.0], [0.5, 3.7, 31.0], 0.4, 0.45]]
    o["lamps"], o["lamp_power"] = [[13.6, 14.6], [20.2, 31.0], [38.2, 27.0], [26.2, 47.4]], 150.0
    o["rooftop_signs"] = [{"at": [62.5, 16.4, 43.6], "text": "ZILVERMEEUW BIER", "font": "bebas", "wide": 0.42, "color": RED, "size": 1.7, "yaw": -90.0, "strength": 9.0},
                          {"at": [62.5, 15.4, 33.4], "text": "De Waterbode", "font": "pirata", "wide": 0.46, "color": [1.0, 0.62, 0.16], "size": 1.7, "yaw": -90.0, "strength": 7.0}, {"at": [30.0, 16.8, -1.5], "text": "GRAND CAF\u00c9", "color": GOLD, "size": 1.3, "yaw": 0.0}]

    s["lights"] = [
        light("spot", [20.7, 0.95, 6.35], TUBE, 4000, 14, 26.0, look_at=[3.0, 0.4, 5.6], spot_angle=58, blend=1.0, radius=0.06, shadow=3.0),       # its headlamps, down the way out
        light("spot", [20.7, 0.95, 7.65], TUBE, 4000, 0.0, 26.0, look_at=[3.0, 0.4, 7.8], spot_angle=58, blend=1.0, radius=0.06),
        light("area", [26.4, 1.7, 8.7], TUBE, 260, 2.6, 9.0, look_at=[26.4, 0.4, 13.0], size=1.6),                                        # what falls out of its doors
        light("area", [36.0, 1.8, 8.5], TUBE, 170, 2.2, 10.0, look_at=[36.0, 0.6, 14.0], size=3.0),
        light("point", [56.6, 5.0, 43.5], VIOLET, 700, 2.2, 22.0, radius=0.8, unseen=True), light("point", [56.8, 5.0, 33.4], GOLD, 480, 0.0, 18.0, radius=0.8, unseen=True), light("point", [56.8, 5.0, 24.0], RED, 760, 2.6, 24.0, radius=0.8, unseen=True),
        light("point", [56.8, 5.0, 14.4], PINK, 700, 2.2, 22.0, radius=0.8, unseen=True), light("point", [56.8, 4.6, 5.0], CYAN, 560, 0.0, 18.0, radius=0.8, unseen=True),
        light("area", [58.4, 15.6, 24.0], RED, 2600, 0.8, 50.0, look_at=[34.0, 0.0, 26.0], size=9.0),                                      # the beer sign, over everything
        light("point", [48.6, -2.6, 26.0], [1.0, 0.9, 0.72], 0, 1.2, 9.0, radius=0.12), light("point", [52.0, -0.6, 24.2], [0.2, 0.45, 1.0], 0, 1.0, 9.0, radius=0.3),      # (the car's own, for the engine: the plate's are in the prop)
        light("spot", [53.6, 6.0, 34.0], COLD, 1500, 0.0, 26.0, look_at=[47.0, -1.0, 19.0], spot_angle=48, radius=0.1, unseen=True),        # raking over the lip and down the far side
        light("spot", [3.4, 7.4, 27.6], TUBE, 2600, 0.0, 20.0, look_at=[0.0, 4.4, 15.0], spot_angle=66, blend=1.0, radius=0.08, unseen=True),        # raking along the west fronts
        light("spot", [19.0, 7.4, 3.2], TUBE, 3000, 0.0, 22.0, look_at=[5.0, 5.0, 0.0], spot_angle=66, blend=1.0, radius=0.08, unseen=True),          # and the north
        light("point", [3.2, 1.5, 24.3], FLAME, 110, 1.6, 6.0, radius=0.06, flicker=True, unseen=True),
        light("area", [0.5, 1.7, 13.0], LAMP, 260, 1.8, 8.0, look_at=[5.0, 0.6, 13.6], size=2.4),                                           # the birthday's window
        light("spot", [37.2, 7.0, 53.0], [0.74, 0.88, 1.0], 11000, 3.0, 34.0, look_at=[30.0, 0.4, 36.0], spot_angle=54, radius=0.12, shadow=3.0, unseen=True),      # the army's floodlight, still on the queue
        light("point", [3.4, 2.7, 18.0], BULBS, 110, 0.8, 9.0, radius=0.5, unseen=True),
        light("area", [28.0, 18.0, 30.0], [0.62, 0.74, 1.0], 1300, 0.5, 60.0, look_at=[28.0, 0.0, 26.0], size=16.0),                        # the flare, over the roofs
    ]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees.
    for x, z, tx, tz, power in ((33.0, 53.0, 32.0, 44.0, 420.0), (48.6, 29.6, 40.0, 23.0, 1300.0), (21.4, 40.6, 28.0, 32.0, 560.0), (20.6, 29.0, 29.0, 21.0, 420.0), (40.4, 16.0, 30.0, 11.0, 380.0), (9.0, 13.6, 17.0, 8.0, 380.0), (8.4, 23.0, 3.0, 15.0, 380.0), (5.4, 15.8, 1.6, 12.0, 300.0)):
        s["lights"].append(dict(light("area", [x, 4.4, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 14, "cloud": [[0.005, 0.0095, 0.0165], [0.024, 0.036, 0.052]], "glow": [[0, 0.9, [0.55, 0.045, 0.07]], [40, 0.4, [0.3, 0.06, 0.3]], [180, 0.35, [0.5, 0.17, 0.05]], [270, 0.35]], "moon": [305, 0.42], "light": 0.95}}
    s["render"] = {"exposure": 1.05, "reach": 64.0, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 22.0, "depth": 190.0, "strength": 0.34}},
                   "air": 0.0022, "air_box": [[0.4, 0.05, 0.6], [58.5, 8.6, 49.5]]}
    s["fx"] = [{"kind": "strobe", "pos": [50.3, -1.3, 25.0], "color": [0.1, 0.3, 1.0], "rate": 1.64, "seed": 16},
               {"kind": "screen", "pos": [59.33, 11.82, 19.52], "size": 17.0, "high": 6.95, "yaw": -90.0, "color": [0.8, 0.35, 0.6], "radius": 26.0, "amount": 0.4, "seed": 4}]       # (the great screen: it has fits)

    zoned = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        dict(zoned("a", [32.0, 2.1, 57.0], [31.2, 2.9, 26.0], 42, [20.0, 29.4], [44.0, D]), clear=[[29.4, 52.2, 2.4], [28.5, 56.2, 1.7], [29.5, 54.9, 1.6], [36.2, 51.4, 1.8]]),            # in: the queue's lanes, Rembrandt black against the tram
        zoned("i", [19.4, 2.3, 42.4], [35.0, 3.0, 24.0], 46, [20.0, 28.4], [34.8, 38.4], 2),          # across the lanes: his back, the painter's, and all the tubes there are
        dict(zoned("b", [53.4, 4.4, 31.6], [44.4, -0.7, 21.2], 53, [36.0, 15.4], [44.0, 30.6]), least=0.1),         # from over the hole: the car, its lights going round, and him at the edge
        zoned("c", [18.6, 1.5, 28.4], [31.4, 2.9, 21.0], 48, [22.0, 14.6], [37.2, 29.8]),          # Rembrandt, close, the tram lit behind him
        zoned("d", [46.4, 2.1, 17.2], [28.4, 1.5, 8.7], 45, [22.4, 8.0], [44.0, 16.0]),          # along its side: the hands on the windows
        zoned("e", [3.6, 1.5, 15.2], [18.0, 1.7, 6.0], 46, [8.6, 0.0], [24.0, 16.2]),             # its nose, its headlamps, him against them
        zoned("f", [6.8, 2.2, 29.1], [2.6, 1.6, 13.0], 50, [0.0, 10.4], [11.0, 26.0]),            # the terrace under its bulbs
        zoned("h", [5.0, 1.55, 15.4], [-0.6, 1.35, 11.4], 46, [0.0, 10.6], [3.6, 14.0], 2),          # the birthday in the window
        zoned("g", [-4.2, 2.1, 5.4], [12.0, 1.5, 6.6], 48, [0.0, 0.0], [10.0, 11.0]),             # out, his back to the light
    ]
    interactable(s, "statue", pos=[30.0, 1.0, 27.9], radius=1.7)
    interactable(s, "tram", pos=[26.25, 1.0, 9.0], radius=1.6)
    interactable(s, "shells_tram", pos=[27.4, 0.06, 9.4])
    interactable(s, "lantaarn", pos=[0.9, 1.0, 12.8], radius=1.7)
    interactable(s, "first_aid_kiosk", pos=[36.4, 0.9, 44.6])
    if not any(i["id"] == "politieauto" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "politieauto", "kind": "examine", "pos": [42.4, 1.0, 24.6], "radius": 1.8,
             "text": "The street fell into the garage under it and took a police car along. The lights are still going round. The belts are cut, both of them."},
            {"id": "koffers", "kind": "examine", "pos": [26.2, 0.8, 16.6], "radius": 1.5,
             "text": "One bag each, they were told. Then: no bags. Every one of these has a name and a street on it."}]
    for i, at in (("op_het_plein", [33.6, 0.0, 24.4]), ("bij_de_tram", [32.0, 0.0, 13.6]), ("op_het_terras_2", [4.6, 0.0, 22.8]), ("voor_de_club", [12.0, 0.0, 5.2])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = at
                e.pop("pos0", None)
    s["dead"] = [{"pos": [34.6, 0.2, 10.5], "yaw": 180.0, "variant": 1, "prone": False, "sitting": True, "blood": 0.35}, {"pos": [31.6, -0.012, 19.6], "yaw": 62, "variant": 0, "prone": True, "blood": 0.5}]
    return s


house.MAKERS["rembrandtplein"] = rembrandtplein

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["rembrandtplein"])
