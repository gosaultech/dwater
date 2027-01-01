# damned_waters/tools/citygen/dam.py
"""Purpose: the Dam, laid out and dressed to docs/room_standard.md. The funfair was up when the sirens went, so the army called
everybody here and queued them for the buses between a wheel and a roundabout. The buses never left. The wheel has stopped, but
its ring of lights is still on, and the water has laid a second one over the square. Reads the room's file for its story (ids, texts,
items, who's in it), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/dam.py

The way through: in from the Rokin by the gap in the army's concrete; the roundabout; west along the palace to the church, or north
to the department store; the field hospital under the monument, and the buses behind it. Damrak is chained shut.

ELI5: a birthday party where the grown-ups were suddenly told to stand in lines. Nobody turned the music off.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import LAMP, interactable, light, loose
from thorbeckeplein import WATER, hero

W, D = 90.0, 70.0
COLD, WARM, BULBS, FLOODS = [0.72, 0.86, 1.0], [1.0, 0.72, 0.42], [1.0, 0.74, 0.44], [1.0, 0.8, 0.5]
WHEEL, WHEEL_YAW = (20.0, 22.0), 35          # the approved Rokin views see it, the roundabout and the free-fall tower: they stay put
MOLEN = (40.0, 47.0)
TOWER = (14.0, 55.0)
MAST = (59.6, 15.6)                          # the army's lamps: the square's one main light
MAST_2 = (59.0, 55.6)
MONUMENT = (74.5, 36.0)
KERK, ZWERM = 16.0, 43.8                     # the two doors on the north side (x)
WEST = 12.4                                  # how far the palace's lane reaches (x)


def ground():
    setts = {"ph": "cobblestone_floor_04", "tint": [0.36, 0.34, 0.33], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    out = [{"name": n, "min": a, "max": b, "y": -0.012, "swell": 0.028, "material": m} for n, a, b, m in (
        ("palace_side", [0.0, 0.0], [5.0, D], slabs), ("square", [5.0, 5.0], [44.0, D], setts), ("road", [44.0, 5.0], [56.0, D], clinker), ("east", [56.0, 5.0], [W, D], setts), ("north_side", [5.0, 0.0], [W, 5.0], slabs))]
    out += [{"name": "kerb_stone", "min": [4.93, 5.0], "max": [5.07, D], "y": 0.012, "material": kerb}, {"name": "kerb_stone", "min": [5.0, 4.93], "max": [W, 5.07], "y": 0.012, "material": kerb},
            {"name": "kerb_stone", "min": [43.93, 5.0], "max": [44.07, D], "y": 0.012, "material": kerb}, {"name": "kerb_stone", "min": [55.93, 5.0], "max": [56.07, D], "y": 0.012, "material": kerb}]
    return out + [{"name": "under_n", "min": [-14.0, -30.0], "max": [W + 14.0, 0.0], "y": -0.07, "material": clinker}, {"name": "under_s", "min": [-14.0, D], "max": [W + 14.0, D + 24.0], "y": -0.07, "material": clinker},
                  {"name": "under_w", "min": [-14.0, 0.0], "max": [0.0, D], "y": -0.07, "material": slabs}, {"name": "under_nw", "min": [-44.0, -14.0], "max": [-14.0, 10.0], "y": -0.07, "material": clinker}, {"name": "under_e", "min": [W, 0.0], "max": [W + 14.0, D], "y": -0.07, "material": slabs}]


def fronts(o):
    """The rows, by which way they look and where they begin: brick to the standard, nearly every window dark, three shops still lit."""
    f = {(q["facing"], round(q.get("x0", q.get("z0", 0)))): q for q in o["facades"]}
    zwerm, hotel = f["south", 33], f["west", 4]
    look = {("south", 26): ("medieval_red_brick", [0.6, 0.5, 0.46]), ("south", 33): ("red_brick_03", [0.5, 0.45, 0.42]), ("south", 56): ("dark_brick_wall", [0.68, 0.62, 0.58]), ("south", 82): ("red_brick_03", [0.55, 0.48, 0.45]),
            ("west", 0): ("dark_brick_wall", [0.66, 0.6, 0.56]), ("west", 4): ("dark_brick_wall", [0.72, 0.66, 0.6]), ("west", 66): ("medieval_red_brick", [0.55, 0.46, 0.42]),
            ("north", 8): ("dark_brick_wall", [0.7, 0.64, 0.6]), ("north", 16): ("medieval_red_brick", [0.58, 0.48, 0.44]), ("north", 25): ("red_brick_03", [0.54, 0.48, 0.45]),
            ("north", 60): ("red_brick_03", [0.52, 0.46, 0.44]), ("north", 70): ("medieval_red_brick", [0.56, 0.46, 0.42]), ("north", 80): ("dark_brick_wall", [0.7, 0.64, 0.6])}
    for i, (at, (brick, tint)) in enumerate(look.items()):
        q = f[at]
        q.update(brick=brick, tint=tint, lit=0.05)
        q["fine"] = {"arch": "segment" if i % 3 == 0 else "flat", "stone": i % 2 == 1, "pipe": ["r"], "drawn": 0.6, "broken": 0.22}
        if q.get("shop"):
            q["shop"].update(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False)
            if q["shop"].get("awning"):
                q["shop"].update(awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], awning_fallen=0.8)
    zwerm["fine"].update(broken=0.08, lit={"11": ["fireplace", 0.3], "16": ["warm_bar", 0.35], "23": ["fireplace", 0.25]})
    zwerm["shop"].update(glow=0.8, power=90.0, sign_strength=1.6, frame=[0.045, 0.034, 0.022])            # (its Christmas windows: they run off the emergency set)
    hotel["fine"].update(lit={"20": ["fireplace", 0.3], "41": ["small_empty_room_2", 0.3]}, sheets=[{"u": 22.0, "v": 11.0, "text": "WATER?"}])
    hotel["shop"].update(sign_strength=1.8, glow=0.9, power=110.0, frame=[0.03, 0.026, 0.02])
    f["north", 16]["shop"].update(smashed=[0, 2], frame=[0.05, 0.018, 0.014])
    f["north", 25]["shop"].update(glow=0.7, power=55.0, sign_strength=1.2, frame=[0.05, 0.03, 0.014])
    f["north", 60]["shop"].update(smashed=[1], frame=[0.04, 0.03, 0.02])
    f["south", 26]["shop"].update(smashed=[0], frame=[0.014, 0.022, 0.05])
    f["south", 56]["fine"].update(sheets=[{"u": 2.9, "v": 7.4, "text": "GEEN PLAATS|MEER"}])
    back = lambda z0, z1, seed, gable, brick, tint, lit: {"facing": "east", "storeys": [4.4, 3.6, 3.4, 3.1], "bays": 3, "gable": gable, "seed": seed, "lit": 0.05, "z0": z0, "z1": z1, "x": -30.0, "stoop": 0.0, "door_bay": 1, "brick": brick, "tint": tint,
                                                          "fine": {"arch": "flat", "stone": True, "drawn": 0.5, "broken": 0.2, "lit": lit}}
    return [q for q in o["facades"] if q["seed"] not in (941, 942, 943)] + [back(-14.0, -6.1, 941, "step", "dark_brick_wall", [0.7, 0.64, 0.6], {"4": ["warm_bar", 0.4]}), back(-6.0, 1.6, 942, "neck", "medieval_red_brick", [0.58, 0.48, 0.44], {"5": ["fireplace", 0.4]}),      # (what stands at the end of the lane between the palace and the church)
                           back(1.7, 10.0, 943, "bell", "red_brick_03", [0.54, 0.48, 0.45], {"3": ["small_empty_room_2", 0.35], "8": ["warm_bar", 0.4]})]


def dam(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/dam.json \u2014 RoomSpec for De Dam (the city, district 4: the Dam): the evacuation point the army made of a funfair. The Royal Palace with a bedsheet over its "
                  "balcony, the Nieuwe Kerk with lamps burning low behind its great window, the Ferris wheel stopped with its lights on and doubled in the water, a roundabout, the field hospital under the National "
                  "Monument, the buses that never left, and the suitcases still standing in their lanes. Every business name is made up, the landmarks keep theirs. Laid out by tools/citygen/dam.py. "
                  "Outdoor: no walls or roof of its own (street.py, damplein.py and fair.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.35
    o["ground"], o["facades"] = ground(), fronts(o)
    o["tracks"] = [{"from": [50.0, D + 16.0], "to": [50.0, 26.0], "y": 0.0, "poles": False}, {"from": [50.0, 26.0], "to": [72.0, 6.0], "y": 0.0, "poles": False}, {"from": [72.0, 6.0], "to": [72.0, -20.0], "y": 0.0}]
    o["rows"] = []
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, D - 0.3]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, w, h=0.72: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    block = lambda x, z, yaw=0, **k: {"type": "jerseyblok", "pos": [x, 0.0, z], "yaw": yaw, "size": [3.0, 0.85, 0.6], **k}
    queue = lambda x, z, yaw, n, seed, w=6.0: loose("koffers", [x, 0.0, z], [w, 0.7, 1.1], yaw, count=n, seed=seed)
    shut = lambda x, z, w, d, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.4, d]}
    wire = lambda x, z, w, yaw, seed: {"type": "prikkeldraad", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 0.9, 0.9], "seed": seed}
    tent = lambda x, z, yaw: hero("legertent", [x, -0.02, z], yaw, [8.7, 2.8, 6.2], scale=1.4)
    bus = lambda x, z, yaw: {"type": "bus", "pos": [x, 0.0, z], "yaw": yaw, "size": [12.0, 3.1, 2.55], "board": "EVACUATIE", "hero": True}
    s["props"] = [
        # ── what the square always had ──
        {"type": "paleis_dam", "pos": [0.0, 0.0, 64.0], "yaw": 90, "size": [58.0, 24.0, 40.0], "sheet": "EVACUATIEPUNT|DAM", "seed": 7, "collide": False, "lamps": 260.0, "lit": {"17": ["fireplace", 0.35], "30": ["warm_bar", 0.4]}},
        {"type": "nieuwe_kerk", "pos": [6.0, 0.0, 0.0], "yaw": 0, "size": [20.0, 22.0, 36.0], "door": [10.0, 1.8, 2.6], "collide": False},
        {"type": "dam_monument", "pos": [MONUMENT[0], 0.0, MONUMENT[1]], "yaw": -90, "size": [16.0, 22.0, 16.0], "candles": 120, "groups": 12},
        # ── the fair ──
        {"type": "ferris_wheel", "pos": [WHEEL[0], 0.0, WHEEL[1]], "yaw": WHEEL_YAW, "size": [18.0, 32.0, 5.0], "seed": 3, "colours": ["white", "blue"], "name": "REUZENRAD", "steel": {"color": [0.3, 0.31, 0.32], "rough": 0.42, "metal": 0.7, "rust": 0.25, "grime": 0.8},
         "cabin": [0.16, 0.024, 0.02]},
        {"type": "opstap", "pos": [25.0, 0.0, 29.6], "yaw": WHEEL_YAW, "size": [5.4, 0.9, 2.4], "power": 60.0},
        {"type": "drop_tower", "pos": [TOWER[0] + 1.2, 0.0, TOWER[1] - 0.6], "yaw": 20, "size": [5.0, 46.0, 5.0], "name": "VRIJE VAL", "stopped": 0.62, "plates": True},
        {"type": "draaimolen", "pos": [MOLEN[0], 0.0, MOLEN[1]], "yaw": 0, "size": [11.0, 6.4, 11.0], "seed": 6, "power": 300.0},
        {"type": "fair_stall", "pos": [30.4, 0.0, 55.6], "yaw": 0, "size": [5.0, 2.8, 2.6], "kind": "oliebollen", "seed": 12},
        {"type": "fair_stall", "pos": [13.4, 0.0, 35.6], "yaw": -90, "size": [5.0, 2.8, 2.6], "kind": "zuurstok", "seed": 13},
        # ── the wheel's fence, and the lanes the army made of the rest ──
        hek(17.4, 13.0, 0, 10.0), hek(26.2, 13.6, -14, 7.5, down=[1]), hek(WEST, 18.0, 90, 10.0), hek(WEST, 28.0, 88, 10.0), bags(WEST + 0.1, 39.7, 90, 3.8), hek(WEST, 45.2, 91, 7.5), hek(WEST + 0.2, 51.4, 90, 5.0),
        shut(20.4, 22.0, 15.0, 17.0), hek(28.2, 27.2, 90, 2.5), hek(27.6, 35.3, 88, 12.5), hek(31.4, 41.3, 0, 7.5), hek(18.6, 57.6, 0, 7.5), hek(25.0, 57.0, 6, 5.0), hek(33.8, 56.4, -8, 2.5), hek(40.1, 56.4, 1, 10.0), hek(45.4, 54.5, 90, 3.8), hek(36.1, 17.2, 19.5, 17.5),
        # ── the Christmas tree's foot: the water had the tree out of it (it lies in the Kalverstraat) ──
        {"type": "boomvoet", "pos": [46.4, 0.0, 31.8], "yaw": 20, "size": [2.0, 1.1, 2.0], "seed": 24},
        # ── the queue for the buses: they put their cases down, and that is where the cases are ──
        queue(47.4, 60.4, 82, 13, 21), queue(52.6, 53.0, 86, 12, 22), queue(48.6, 41.0, 88, 9, 24, 5.0), queue(38.0, 30.6, 40, 9, 25, 5.0), queue(33.6, 25.4, 16, 12, 61, 7.0), queue(40.4, 25.6, 100, 12, 62, 7.0), queue(35.2, 35.4, 12, 12, 63, 7.0), queue(31.0, 30.6, 95, 9, 64, 5.0), queue(42.2, 34.0, 76, 9, 65, 5.0), queue(43.4, 66.2, 20, 7, 66, 3.6), queue(67.4, 49.6, 4, 12, 26, 7.0), queue(76.0, 50.4, -3, 11, 27, 6.5), queue(7.6, 50.6, 86, 7, 28, 4.6), queue(23.6, 65.0, 8, 8, 29, 5.0),
        hek(56.0, 45.0, 90, 5.0), hek(46.0, 28.0, 88, 5.0, down=[0]), loose("hero", [48.4, 0.0, 57.6], [0.4, 0.35, 0.4], 30, name="teddybeer"), loose("ballon", [47.3, 0.0, 58.9], [0.3, 1.7, 0.3], 0, high=1.7),
        # ── the entrance: the way in is a gap in concrete ──
        hek(60.2, 61.0, 90, 7.5), bags(60.0, 67.2, 90, 5.0), block(36.0, 68.6, 4), wire(36.4, 67.6, 3.4, 4, 3),
        # ── the field hospital ──
        tent(62.4, 19.0, 90), tent(63.2, 27.4, 88), {"type": "hulppost", "pos": [55.6, 0.0, 31.2], "yaw": 74, "size": [1.9, 0.8, 0.8], "seed": 5, "litter": [0.2, 1.5], "power": 90.0},
        loose("opgebaard", [63.4, 0.0, 35.2], [5.4, 0.4, 2.0], 90, count=5, seed=14), hero("ambulance", [66.4, -0.05, 45.3], 174, [5.35, 2.4, 2.0]), bags(57.6, 24.0, 90, 5.0),
        # ── the buses that never left ──
        bus(69.4, 56.0, 180), bus(82.2, 56.4, 178), hek(61.6, 54.1, 0, 7.5), hek(57.8, 55.4, 90, 3.6), hek(58.6, 57.3, 0, 3.6), bags(84.6, 50.8, 90, 8.0), hek(84.4, 45.0, 92, 5.0), hek(83.4, 43.6, 0, 2.5), {"type": "evac_board", "pos": [66.3, 0.0, 54.7], "yaw": -70, "size": [1.4, 2.1, 0.3], "to": "CENTRAAL", "arrow": "right"},
        # ── Damrak, chained shut ──
        bags(62.0, 0.7, 90, 1.5), hek(64.6, 1.4, 0, 5.0), hek(70.0, 1.5, 2, 5.0), hek(75.2, 1.3, -2, 5.0), hek(80.2, 1.4, 0, 5.0), block(64.0, 3.4, 4, text="DICHT"), block(67.4, 3.0, -5), block(71.0, 3.3, 3), wire(65.6, 4.6, 6.0, 3, 5), hero("truck_cargo", [67.6, -0.05, 9.0], 96, [6.7, 2.8, 2.4]), bags(65.8, 13.6, 4, 3.0),
        bags(55.6, 14.4, 0, 8.4, 0.8), hek(66.0, 11.4, 80, 2.5), hero("light_tower_site", [MAST[0], 0.0, MAST[1]], 200, [1.6, 5.0, 1.6], scale=1.3), hero("light_tower_site", [MAST_2[0], 0.0, MAST_2[1]], 60, [1.6, 5.0, 1.6]),
        # ── by the shop, by the church ──
        {"type": "jam", "pos": [29.6, 0.0, 2.2], "yaw": 4, "size": [4.0, 1.15, 2.4], "seed": 71, "chairs": 14, "tables": 3},
        # (an army lamp on its sandbags, shining in at De Zwerm's window: it is the light inside the store too)
        bags(35.0, 3.1, 4, 2.0, 0.5), hero("light_tower_site", [35.0, 0.0, 3.9], 180, [1.2, 2.6, 1.2], scale=0.6), *[loose("bulb", [35.0 + 0.2 * k, 2.42, 3.62], [0.15, 0.12, 0.15], color=COLD, strength=40.0) for k in (-1, 0, 1)], loose("noveenkaarsen", [13.6, 0.0, 1.0], [2.0, 0.2, 0.7], 0, count=22, seed=9, out=0.4), loose("noveenkaarsen", [18.4, 0.0, 1.0], [2.0, 0.2, 0.7], 0, count=22, seed=10, out=0.5),
        {"type": "bank", "pos": [36.6, 0.0, 13.0], "yaw": 180, "size": [1.8, 0.85, 0.5]},
    ]
    s["props"] += [drift(x, z, w, d, 200 + i, yaw) for i, (x, z, w, d, yaw) in enumerate((
        (52.0, 65.0, 6.0, 4.4, 10), (44.6, 62.6, 5.0, 3.2, -8), (54.0, 57.4, 5.0, 3.4, 4), (48.6, 48.6, 5.0, 3.6, 12), (52.4, 37.4, 6.0, 4.0, -10), (47.0, 30.6, 5.0, 3.4, 0), (51.6, 21.4, 6.0, 4.0, 8), (46.4, 9.6, 6.0, 4.0, -6), (57.4, 8.4, 5.0, 3.4, 10),
        (37.0, 21.4, 6.0, 4.4, 14), (33.4, 33.6, 5.0, 3.6, -12), (38.6, 5.4, 5.0, 3.2, 0), (24.6, 7.4, 6.0, 3.6, 8), (10.6, 7.2, 6.0, 3.6, -8), (5.6, 18.4, 4.6, 5.0, 0), (7.4, 28.4, 4.6, 5.0, 10), (5.4, 38.6, 4.4, 5.0, -6), (7.8, 60.4, 5.0, 4.0, 0),
        (17.4, 65.0, 6.0, 4.0, 10), (31.6, 63.6, 6.0, 4.0, -10), (59.8, 38.4, 5.0, 4.0, 6), (61.6, 48.0, 6.0, 4.0, -6), (72.0, 48.2, 6.0, 3.0, 4), (79.4, 49.6, 5.0, 3.4, -8)))]
    o["lamps"], o["lamp_power"] = [[4.0, 9.0], [30.0, 4.4], [58.0, 4.4], [40.6, 38.6], [86.0, 4.0], [87.0, 34.0], [58.0, 66.0], [32.0, 68.6], [5.2, 57.6], [5.2, 33.0]], 130.0
    o["rooftop_signs"] = [{"at": [44.5, 22.6, -1.5], "text": "DE ZWERM", "color": [1.0, 0.82, 0.4], "size": 2.0, "yaw": 0.0}]

    s["lights"] = [
        # The main one: the army's mast at the hospital, low and hard across the square. Everything between it and the palace throws a shadow at the palace.
        light("spot", [MAST[0] - 0.5, 6.4, MAST[1] + 0.6], COLD, 60000, 5.0, 60.0, look_at=[30.0, 0.6, 47.0], spot_angle=84, blend=0.4, radius=0.07, unseen=True, people_power=9000.0),
        light("spot", [MAST_2[0] + 0.3, 4.9, MAST_2[1] - 0.5], COLD, 15000, 4.0, 40.0, look_at=[74.0, 5.0, 38.0], spot_angle=88, blend=0.5, radius=0.06, unseen=True, people_power=4000.0),     # the second: the monument, the sides of the buses
        light("spot", [MAST[0] + 0.4, 6.4, MAST[1] - 0.6], COLD, 17000, 4.0, 40.0, look_at=[70.0, 1.6, -2.0], spot_angle=92, blend=0.4, radius=0.07, unseen=True, people_power=4000.0),      # the same mast's other head, on Damrak's barrier
        light("spot", [66.2, 1.1, 5.4], FLOODS, 3600, 4.0, 26.0, look_at=[50.0, 0.4, 9.6], spot_angle=62, blend=0.6, radius=0.05, unseen=True),                             # the truck by the barrier: its lamps left on
        # Against it: what the fair left burning.
        light("spot", [WHEEL[0] + 1.6, 17.0, WHEEL[1] + 2.4], BULBS, 19500, 3.0, 46.0, look_at=[WHEEL[0] + 16.0, 0.0, WHEEL[1] + 10.0], spot_angle=82, blend=0.8, radius=0.12, unseen=True),       # the ring of lamps, on the ground in front of it
        light("spot", [WHEEL[0] - 1.6, 17.0, WHEEL[1] - 2.4], BULBS, 5000, 3.0, 40.0, look_at=[WHEEL[0] - 6.0, 0.0, WHEEL[1] - 16.0], spot_angle=110, blend=0.8, radius=0.12, unseen=True),        # and behind it, by the church
        light("spot", [35.0, 2.4, 3.5], COLD, 2600, 3.0, 12.0, look_at=[37.0, 1.6, -1.0], spot_angle=100, blend=0.6, radius=0.06, unseen=True),                                    # the one at De Zwerm's window
        *[light("point", [x, 2.45, 56.0], [1.0, 0.86, 0.66], 60, 1.5, 7.0, radius=0.3, unseen=True) for x in (66.4, 70.4, 73.2)],                                                 # the first bus: its lights still on
        light("spot", [63.1, 0.95, 55.2], [1.0, 0.92, 0.78], 1500, 3.0, 20.0, look_at=[50.0, 0.0, 50.6], spot_angle=60, blend=0.6, radius=0.06, unseen=True),                  # and its lamps
        light("area", [88.6, 3.2, 40.0], [1.0, 0.8, 0.55], 420, 3.0, 16.0, look_at=[82.0, 0.2, 42.0], size=5.0, unseen=True),                                                 # the hotel's awning
        light("point", [30.4, 2.1, 56.6], WARM, 160, 2.5, 10.0, radius=0.05, unseen=True),                                                                                 # the oliebollen stall
        light("point", [16.0, 1.9, 1.1], LAMP, 260, 2.5, 11.0, radius=0.04, unseen=True),                                                                                      # the lamp over the church's door
        light("area", [ZWERM, 2.9, 1.0], [1.0, 0.82, 0.58], 260, 2.5, 12.0, look_at=[ZWERM, 0.2, 5.0], size=2.6, unseen=True),                                                # De Zwerm's door
        light("area", [58.6, 2.6, 31.0], [0.86, 0.95, 1.0], 160, 2.0, 10.0, look_at=[62.0, 0.4, 35.0], size=1.6, unseen=True),                                               # the hospital's own
        light("area", [66.4, 1.2, 36.0], [1.0, 0.5, 0.2], 90, 2.0, 9.0, look_at=[72.0, 2.6, 36.0], size=5.0, unseen=True),                                                   # the candles, on the monument's foot
    ]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees and no other view gets.
    for shot, x, z, tx, tz, power in (("a", 56.0, 73.0, 51.0, 63.0, 460.0), ("b", 55.0, 60.0, 50.0, 46.0, 460.0), ("c", 43.0, 64.0, 28.0, 63.0, 460.0), ("w", 21.0, 61.0, 7.0, 65.0, 1056.0), ("d", 8.4, 58.0, 6.0, 46.0, 1056.0), ("n", 9.4, 38.0, 7.0, 24.0, 1056.0),
                                      ("e", 30.0, 10.0, 16.0, 5.0, 1056.0), ("f", 53.0, 11.0, 42.0, 6.0, 1056.0), ("g", 49.0, 11.0, 59.0, 6.0, 1056.0), ("h", 49.6, 34.0, 50.0, 22.0, 460.0), ("i", 55.0, 52.0, 61.0, 40.0, 440.0), ("j", 61.0, 50.6, 74.0, 48.6, 420.0), ("k", 27.0, 26.0, 36.0, 30.0, 600.0)):
        s["lights"].append(dict(light("area", [x, 4.6, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 9, "glow": [[256, 1.0], [318, 0.4]], "moon": [290, 0.42], "light": 0.38}}
    s["render"] = {"exposure": 0.95, "reach": 80.0, "beyond": 0.35, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 30.0, "depth": 220.0, "strength": 0.34}},
                   "air": 0.0007, "air_box": [[0.3, -0.3, 0.3], [W - 0.3, 14.0, D + 12.0]]}
    s["fx"] = [{"kind": "strobe", "pos": [60.2, 2.5, 43.6], "color": [0.1, 0.3, 1.0], "rate": 1.4, "seed": 5}]

    zoned = lambda i, pos, look, fov, lo, hi, pr=1, **k: {"id": i, "pos": pos, "look_at": look, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False, **k}
    s["shots"] = [
        zoned("a", [58.6, 1.5, 78.0], [39.0, 5.6, 44.0], 46, [40.0, 55.4], [60.0, D]),                       # in: the roundabout, the wheel, the palace, the church
        zoned("b", [58.0, 1.4, 62.6], [43.0, 4.8, 36.0], 46, [43.4, 30.0], [57.4, 56.0]),                    # past the horses, the wheel over them
        zoned("c", [48.0, 1.5, 65.0], [22.0, 3.0, 61.6], 46, [17.0, 56.0], [40.0, D]),                       # west: the stall, the tower, the palace's corner
        zoned("w", [25.4, 1.45, 60.6], [5.0, 2.4, 65.6], 46, [0.0, 55.0], [17.0, D]),                        # to the Kalverstraat
        zoned("d", [4.6, 1.4, 64.4], [7.6, 4.4, 36.0], 46, [0.0, 29.0], [13.0, 55.4]),                       # along the palace
        zoned("n", [10.4, 1.4, 42.0], [9.0, 5.4, 6.0], 46, [0.0, 13.0], [13.0, 29.0]),                       # the church's window at the end of it
        zoned("e", [34.0, 1.5, 11.4], [11.0, 4.2, 3.0], 46, [0.0, 0.0], [26.0, 13.4]),                       # the church's door
        zoned("f", [57.0, 1.5, 11.6], [36.0, 3.6, 4.4], 46, [26.0, 0.0], [49.0, 14.0]),                      # De Zwerm, its windows still dressed
        zoned("g", [42.0, 1.5, 11.4], [62.0, 2.8, 4.6], 46, [49.0, 0.0], [66.0, 14.8]),                      # Damrak, shut
        zoned("h", [49.4, 1.5, 38.6], [50.4, 4.6, 8.0], 46, [44.0, 14.0], [60.0, 30.2]),                     # north, the way to the shop
        zoned("i", [54.4, 1.45, 56.2], [63.6, 4.4, 33.0], 46, [57.0, 25.0], [68.0, 53.8]),                   # the hospital, the monument over it
        zoned("j", [54.0, 1.4, 51.4], [80.0, 3.4, 48.8], 46, [59.5, 44.0], [85.0, 55.2], 2),                    # the buses
        zoned("k", [16.0, 16.0, 30.6], [39.0, 0.0, 28.6], 51, [27.0, 14.0], [44.0, 42.0]),                   # THE high one: out of a gondola, over the lanes
    ]
    interactable(s, "palace", pos=[3.2, 1.0, 40.0], radius=2.6)
    interactable(s, "wheel", pos=[29.4, 1.0, 24.0], radius=2.4)
    interactable(s, "carousel", pos=[46.6, 1.0, 48.0], radius=2.0)
    interactable(s, "buses", pos=[74.0, 1.0, 53.6], radius=2.2)
    interactable(s, "monument", pos=[65.4, 1.0, 37.0], radius=2.2)
    interactable(s, "damrak", pos=[62.4, 1.0, 4.4], radius=2.6)
    interactable(s, "shells_truck", pos=[64.6, 0.0, 9.6], radius=1.2)
    interactable(s, "first_aid_field", pos=[55.6, 0.78, 31.2], radius=1.3)
    interactable(s, "ammo_bus", pos=[78.6, 0.0, 53.2], radius=1.2)
    if not any(i["id"] == "koffers" for i in s["interactables"]):
        s["interactables"].append({"id": "koffers", "kind": "examine", "pos": [49.0, 1.0, 59.0], "radius": 1.8,
                                   "text": "Suitcases, in line, a step apart. They were told to leave them where they stood and somebody would bring them after. All of them believed it."})
    for i, p in (("bij_het_rad", [32.0, 0.0, 22.0]), ("in_de_rij", [54.6, 0.0, 50.0]), ("bij_de_bus", [80.0, 0.0, 47.6]), ("in_het_veldhospitaal", [59.6, 0.0, 37.0]), ("bij_de_draaimolen", [47.6, 0.0, 37.0])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
                e.pop("pos0", None)
    s["dead"] = [{"pos": [9.6, -0.012, 24.4], "yaw": 30, "variant": 1, "prone": True, "blood": 0.4}, {"pos": [56.4, -0.012, 61.4], "yaw": 200, "variant": 0, "prone": True, "blood": 0.5}, {"pos": [71.6, -0.012, 47.0], "yaw": 100, "variant": 2, "prone": True, "blood": 0.6}]
    return s


house.MAKERS["dam"] = dam

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["dam"])
