# damned_waters/tools/citygen/thorbeckeplein.py
"""Purpose: Thorbeckeplein, laid out and dressed to docs/art_direction.md. The terraces were full when the
canal came over the quay: it set a glass canal boat down among the plane trees, and somebody moored it to
Thorbecke. Reads the room's file for its story (ids, texts, items, who's in it), replaces its set, and writes
it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/thorbeckeplein.py

The way through: in from the Herengracht (south-west), up the hotel's side, round a fallen plane tree by way
of the terrace, up the east road past Bar Zeven, and out to Rembrandtplein past the army's truck.

ELI5: a stage with one path of light across it, and something to look at beside every step.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import FLAME, LAMP, TOWER, interactable, light, loose, ph

WATER = 0.015               # m: what still stands in the square: over your soles by the canal, puddles by the end
CANAL = -0.35
PINK = [1.0, 0.12, 0.42]    # the club's neon
BULBS = [1.0, 0.7, 0.36]    # the terrace's strings of lights
W, D = 24.0, 64.0
SHORE = 22.0                # z: past here, toward the canal, the ground drops


def hero(name, pos, yaw, size, **k):
    return {"type": "hero", "name": name, "pos": pos, "yaw": yaw, "size": size, **k}


def ground():
    """All of it under water, deepest by the canal, a few high bricks standing out at the far end; granite kerbs between road and terrace."""
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    terrace = {"ph": "herringbone_brick", "tint": [0.42, 0.37, 0.345], "rot": 90, "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.32, 0.31, 0.3], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    out = []
    for part, z0, z1, y, swell in (("n", 0.0, SHORE + 5.0, -0.012, 0.026), ("s", SHORE + 5.0, 66.0, -0.042, 0.014)):
        for name, x0, x1, m in (("pavement_w", 0.0, 3.0, slabs), ("road_w", 3.0, 7.5, clinker), ("strip", 7.5, 16.5, terrace), ("road_e", 16.5, 21.0, clinker), ("pavement_e", 21.0, 24.0, slabs)):
            g = {"name": f"{name}_{part}", "min": [x0, z0], "max": [x1, z1], "y": y, "material": dict(m, puddles=0.0 if swell else 0.36, puddle_scale=0.8)}
            out.append(dict(g, swell=swell) if swell else g)
        for x in (3.0, 7.5, 16.5, 21.0):
            out.append({"name": "kerb_stone", "min": [x - 0.07, z0], "max": [x + 0.07, z1], "y": max(y, -0.025) + 0.016, "material": kerb})
    out.append({"name": "quay_w", "min": [-40.0, 63.9], "max": [0.0, 66.0], "y": 0.0, "material": terrace})
    out.append({"name": "quay_e", "min": [24.0, 63.9], "max": [60.0, 66.0], "y": 0.0, "material": terrace})
    out.append({"name": "under_w", "min": [-40.0, 0.0], "max": [0.0, 63.9], "y": -0.07, "material": slabs})
    out.append({"name": "under_e", "min": [24.0, 0.0], "max": [60.0, 63.9], "y": -0.07, "material": slabs})
    return out


def fronts(o):
    """Who still has light: the hotel's lobby, the club's tubes, Bar Zeven. The rest went dark at the tide."""
    by = {(f["facing"], round(f["z0"])): f for f in o["facades"] if "z0" in f}
    dark = dict(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False)
    for f in by.values():
        f["lit"] = 0.05
        if f.get("shop"):
            f["shop"].update(dark)
    look = {("east", 0): ("dark_brick_wall", [0.62, 0.58, 0.55]), ("east", 10): ("medieval_red_brick", [0.5, 0.44, 0.42]), ("east", 19): ("red_brick_03", [0.52, 0.47, 0.45]), ("east", 37): ("dark_brick_wall", [0.72, 0.66, 0.6]),
            ("east", 48): ("medieval_red_brick", [0.6, 0.5, 0.45]), ("west", 0): ("dark_brick_wall", [0.55, 0.52, 0.5]), ("west", 9): ("red_brick_03", [0.5, 0.45, 0.43]), ("west", 18): ("medieval_red_brick", [0.52, 0.45, 0.42]),
            ("west", 36): ("red_brick_03", [0.56, 0.5, 0.47]), ("west", 46): ("dark_brick_wall", [0.66, 0.6, 0.56]), ("west", 55): ("medieval_red_brick", [0.5, 0.45, 0.42])}
    for k, (brick, tint) in look.items():
        by[k].update(brick=brick, tint=tint)
    by[("west", 27)].update(paint={"color": [0.085, 0.105, 0.09], "rough": 0.7, "noise": 0.3, "noise_scale": 3.0})
    for f in by.values():                      # no pale paint: their own colours, gone dark
        if f.get("shop"):
            f["shop"]["frame"] = [round(min(c, 0.04 + 0.06 * c), 4) if max(f["shop"].get("frame", [0])) > 0.12 else c for c in f["shop"].get("frame", [0.015, 0.03, 0.022])]
    west, east = lambda z: by[("east", z)], lambda z: by[("west", z)]
    west(0)["shop"].update(smashed=[0], awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], awning_fallen=1.1)
    west(10)["shop"].update(neon=True, sign_strength=6.0, sign=PINK, glow=0.05, power=5.0, light=[1.0, 0.12, 0.3], room="warm_bar")
    west(19)["shop"].update(awning_fallen=1.5, smashed=[0, 2], awning=[[0.014, 0.036, 0.022], [0.095, 0.088, 0.058]])
    for z, side in ((37, west), (9, east), (46, east), (55, east)):
        if side(z).get("shop", {}).get("awning"):
            side(z)["shop"]["awning"] = [[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]]
    west(28).update(lit=0.3, brick="dark_brick_wall", tint=[0.6, 0.56, 0.53])
    west(37)["shop"].update(glow=0.1, power=3.0, awning_fallen=0.5)
    west(48).update(lit=0.16)
    west(48)["shop"].update(glow=0.9, power=60.0, sign_strength=2.0)
    east(0)["shop"].update(shutter=1.0, tag="GEEN BIER GEEN BROOD")
    east(9)["shop"].update(smashed=[1], awning_fallen=1.2)
    east(18)["shop"].update(neon=True, sign_strength=5.0, glow=0.26, power=18.0, window_neon=True)
    east(27).update(lean=3.4, tilt=1.8, lit=0.0)
    east(36)["shop"].update(awning_fallen=0.9, awning=[[0.014, 0.036, 0.022], [0.095, 0.088, 0.058]])
    east(46)["shop"].update(smashed=[0, 1])
    for i, f in enumerate(f for f in o["facades"] if f.get("by") != "square"):        # each of them built to be looked at (tools/blender/gevel.py)
        f["fine"] = {"arch": "segment" if i % 3 else "flat", "stone": i % 3 == 0, "pipe": ["r"], "drawn": 0.65, "broken": 0.22, "pipe_gone": 1 if i % 4 == 1 else None}
    west(28)["fine"].update(ajar=52.0, lit={"6": ["small_empty_room_2", 0.35]}, ivy=[0.3, 3.0, 9.0], sheets=[{"u": 7.1, "v": 7.0, "text": "3 KINDEREN|HIER"}])
    east(27)["fine"].update(sheets=[{"u": 4.5, "v": 6.9, "text": "WATER?"}])
    west(48)["fine"].update(lit={"6": ["warm_bar", 0.3]})
    return o["facades"]


def tree(x, z, seed, **k):
    return {"type": "plane_tree", "pos": [x, 0.0, z], "size": [0.5, 13.0, 0.5], "seed": seed, "depth": 6, "leaves": 3, "leaf_color": [0.4, 0.27, 0.07], **k}


def thorbeckeplein(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/thorbeckeplein.json \u2014 RoomSpec for Thorbeckeplein (the city storey): the short wide street of bars, clubs and "
                  "restaurants between the Herengracht and Rembrandtplein, its middle a strip of plane trees and terraces. Every business name is made up. "
                  "Laid out by tools/citygen/thorbeckeplein.py. Outdoor: no walls or roof of its own (street.py and city.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.5
    o["ground"] = ground()
    o["facades"] = fronts(o)
    o["canal"].update(water=CANAL, lit=0.35, far_span=[-50.0, 80.0], far_lamp_power=0.0)
    o["facades"] = [f for f in o["facades"] if f.get("by") != "square"] + [
        {"by": "square", "facing": "north", "x0": 23.0, "x1": 31.0, "z": 96.7, "storeys": [3.9, 3.4, 3.2, 2.9], "bays": 3, "gable": "neck", "gable_h": 3.6, "seed": 77, "burning": True, "lit": 0.0,
         "brick": "medieval_red_brick", "tint": [0.6, 0.52, 0.48]}]
    for r in o["rows"]:
        r.update(lit=0.08, shops=0.0)
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, 65.85]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.35], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    # ── the canal's end: the boat, and Thorbecke, who has it by the rope ──
    boat = dict(type="glass_boat", pos=[17.1, -0.06, 47.2], yaw=117.0, roll=4.5, size=[16.0, 2.6, 3.9], name="JACOBA", broken=[3, 4], broken_side=-1, seed=4, lamps=60.0, power=320.0)
    s["props"] = [
        boat,
        {"type": "monument", "pos": [11.2, 0.0, 57.4], "yaw": 180, "size": [1.25, 5.3, 1.25], "name": "THORBECKE", "plinth": 2.3},
        loose("mooring", [11.2, 1.95, 56.78], [0.1, 0.1, 0.1], 0, to=[13.5, 1.45, 41.4], sag=0.55, round=1.25, post=[0.0, 0.62], turns=4),
        
        
        # (from the stern to Thorbecke to the quay, and from the bow to the far fronts: no way behind the boat)
        {"type": "rubble", "pos": [15.8, 0, 56.6], "yaw": 14, "size": [6.8, 0.9, 1.9], "seed": 23, "beams": 8}, {"type": "sandbags", "pos": [12.2, 0, 61.2], "yaw": 86, "size": [5.6, 0.72, 0.4]},
        {"type": "rubble", "pos": [14.6, 0, 52.4], "yaw": 80, "size": [6.0, 0.8, 3.0], "seed": 31, "beams": 7},
        {"type": "rubble", "pos": [16.0, 0, 38.9], "yaw": 32, "size": [4.2, 0.8, 1.7], "seed": 29, "beams": 6}, {"type": "sandbags", "pos": [22.7, 0, 36.0], "yaw": 4, "size": [2.8, 0.72, 0.4]},
        {"type": "light_tower", "pos": [21.6, 0.0, 61.2], "yaw": -140, "size": [1.6, 7.4, 1.2]},
        loose("spill", [6.0, WATER, 65.9], [11.0, 0.4, 0.1], 0), loose("spill", [17.8, WATER, 65.9], [11.0, 0.4, 0.1], 0),
        hero("wreck_wagon", [19.4, -0.12, 36.6], 28, [4.2, 1.45, 1.8]),
        
        {"type": "jam", "pos": [9.2, 0.0, 56.8], "yaw": 15, "size": [2.6, 1.15, 2.4], "seed": 3, "chairs": 13, "tables": 3},
        {"type": "jam", "pos": [9.7, 0.0, 44.7], "yaw": 40, "size": [2.6, 1.0, 2.2], "seed": 8, "chairs": 10, "tables": 2},
        {"type": "jam", "pos": [12.4, 0.0, 44.6], "yaw": 64, "size": [3.4, 1.2, 1.7], "seed": 12, "chairs": 12, "tables": 2},
        {"type": "jam", "pos": [1.5, 0.0, 47.6], "yaw": 5, "size": [2.2, 0.9, 1.9], "seed": 21, "chairs": 8, "tables": 1},
        # ── the hotel and the restaurant: its chairs out in the road ──
        loose("sandbags", [0.55, 0, 50.6], [3.2, 0.5, 0.35], 90),
        {"type": "bistro", "pos": [2.0, 0.0, 41.4], "size": [0.7, 0.75, 0.7], "chairs": 3, "over": [1], "turn": 40},
        {"type": "bistro", "pos": [1.6, 0.0, 45.2], "size": [0.7, 0.75, 0.7], "chairs": 2, "turn": 10, "lit": True},
        # somebody still keeps a lamp for them on number 28's step
        loose("hero", [0.72, 0.76, 31.75], [0.2, 0.35, 0.2], 30, name="hurricane_lamp"), loose("bulb", [0.72, 0.9, 31.75], [0.03, 0.05, 0.03], color=FLAME, strength=60.0),
        # ── the plane tree that came down across the road, into number 28, and what the canal piled on it ──
        {"type": "plane_tree", "pos": [8.8, 0.15, 20.8], "yaw": 84, "pitch": -66, "size": [0.62, 13.0, 0.62], "seed": 317, "depth": 7, "leaves": 5, "leaf_color": [0.4, 0.27, 0.07], "collide": False},
        {"type": "rubble", "pos": [4.5, 0, 20.6], "yaw": 0, "size": [9.8, 1.0, 2.2], "seed": 19, "beams": 12},
        loose("hero", [5.2, 0.55, 22.0], [0.5, 0.9, 0.5], 200, name="bistro_chair", roll=60), loose("hero", [2.4, 0.5, 22.1], [0.5, 0.9, 0.5], 75, name="bistro_chair", roll=-70, pitch=20),
        # ── the terrace under the lights ──
        {"type": "bistro", "pos": [10.6, 0.0, 33.2], "size": [0.7, 0.75, 0.7], "chairs": 2, "turn": 200, "lit": True, "glasses": 3},
        {"type": "bistro", "pos": [13.6, 0.0, 25.6], "size": [0.7, 0.75, 0.7], "chairs": 3, "turn": 70, "lit": True},
        {"type": "bistro", "pos": [12.0, 0.0, 22.0], "size": [0.7, 0.75, 0.7], "chairs": 3, "over": [0, 2], "turn": 15},
        {"type": "bistro", "pos": [13.4, 0.0, 17.2], "size": [0.7, 0.75, 0.7], "chairs": 3, "over": [1], "turn": 100, "lit": True},
        hero("patio_heater", [12.2, 0.0, 28.2], 20, [0.5, 2.25, 0.5]), hero("patio_heater", [11.4, 0.0, 18.0], 65, [0.5, 2.25, 0.5]),
        loose("hero", [10.6, 0.27, 15.6], [0.5, 2.25, 0.5], 150, name="patio_heater", roll=90),
        hero("parasol", [15.4, 0.0, 22.0], 200, [0.6, 2.6, 0.6], collide=False),
        # ── the east road: Bar Zeven, a wreck, and the army at the end of it ──
        hero("wreck_blue", [21.4, -0.05, 27.6], 97, [3.75, 1.5, 1.75]),
        {"type": "bistro", "pos": [22.3, 0.0, 20.6], "size": [0.7, 0.75, 0.7], "chairs": 2, "turn": 130, "lit": True},
        {"type": "rubble", "pos": [22.6, 0, 12.2], "yaw": 80, "size": [2.6, 0.7, 2.6], "seed": 37, "beams": 3},
        {"type": "sandbags", "pos": [1.4, 0, 1.5], "yaw": 5, "size": [2.7, 0.72, 0.4]},
        ph("trashbag", [23.2, -0.02, 16.9], 30, 1.0), ph("trashbag", [22.8, -0.02, 16.2], 200, 0.9),
        hero("truck_cargo", [18.9, -0.1, 3.9], -96, [6.6, 2.8, 2.4]),
        loose("bulb", [18.13, 1.16, 7.06], [0.17, 0.17, 0.17], color=TOWER, strength=70.0), loose("bulb", [19.6, 1.16, 7.22], [0.17, 0.17, 0.17], color=TOWER, strength=70.0),
        {"type": "light_tower", "pos": [16.2, 0.0, 1.1], "yaw": -28, "size": [1.6, 7.2, 1.2]},
        {"type": "sandbags", "pos": [14.0, 0, 5.0], "yaw": 8, "size": [4.4, 0.72, 0.4]}, {"type": "sandbags", "pos": [22.6, 0, 6.4], "yaw": -14, "size": [2.8, 0.72, 0.4]},
        loose("hero", [15.0, 0.0, 3.2], [1.9, 0.3, 0.6], 86, name="corpse_bag"), loose("hero", [14.2, 0.0, 3.0], [1.9, 0.3, 0.6], 94, name="corpse_bag"), loose("hero", [13.4, 0.0, 3.3], [1.9, 0.3, 0.6], 83, name="corpse_bag"),
        {"type": "kiosk", "pos": [9.4, 0.0, 1.9], "yaw": 180, "size": [2.6, 3.2, 2.6], "name": "TABAK \u00b7 KRANTEN"},
        {"type": "evac_board", "pos": [8.5, 0.0, 5.9], "yaw": 168, "size": [2.0, 1.8, 0.8], "to": "CENTRAAL", "arrow": "up", "after": True},
        # ── the corner by the club ──
        loose("sandbags", [0.55, 0, 14.0], [2.6, 0.5, 0.35], 90),
        {"type": "bistro", "pos": [2.0, 0.0, 6.2], "size": [0.7, 0.75, 0.7], "chairs": 3, "over": [0], "turn": 50},
        tree(9.5, 4.6, 309), tree(14.6, 12.2, 316, size=[0.24, 9.0, 0.24]), tree(9.5, 13.0, 311), tree(14.9, 28.6, 320), tree(9.4, 45.4, 319), tree(14.7, 60.4, 328),
        {"type": "bike", "pos": [1.3, -0.02, 36.4], "yaw": 82, "size": [1.8, 1.1, 0.5]}, {"type": "bike", "pos": [7.9, -0.02, 62.9], "yaw": 8, "size": [1.8, 1.1, 0.5]},
    ]
    s["props"] += [{"type": "bollard", "pos": [x, 0.0, z], "size": [0.2, 0.9, 0.2]} for x, z in ((2.9, 62.6), (5.0, 63.4), (7.2, 63.6), (16.6, 63.5), (19.0, 63.4), (7.4, 0.9), (16.4, 9.2))]
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    s["props"] += [drift(4.6, 60.2, 6.0, 3.0, 1), drift(9.4, 54.8, 4.6, 3.0, 2, 20), drift(13.2, 51.4, 3.6, 4.2, 3), drift(4.4, 49.4, 4.8, 3.2, 4, -10), drift(9.6, 42.4, 3.6, 4.6, 5), drift(3.6, 38.0, 5.0, 3.0, 6, 14),
                   drift(4.2, 31.6, 6.4, 2.6, 7), drift(12.6, 34.6, 5.0, 2.6, 8, -8), drift(18.4, 31.8, 4.0, 3.2, 9), drift(19.0, 22.0, 3.6, 4.4, 10), drift(12.0, 24.0, 5.0, 3.0, 11), drift(17.8, 13.6, 3.6, 3.6, 12),
                   drift(4.6, 22.4, 4.4, 3.4, 13), drift(4.8, 12.6, 4.4, 3.6, 14), drift(11.4, 9.4, 4.0, 2.6, 15), loose("flotsam", [8.0, CANAL, 68.0], [12.0, 0, 2.6], 4, seed=16)]

    # ── the strings: up between the trees as far as the boat, which took the rest down with it ──
    up = lambda x0, z0, x1, z1, sag=0.7: [[x0, 4.2, z0], [x1, 4.2, z1], sag, 0.45]
    o["strings"] = [q for z in (4.0, 12.0, 20.0, 28.0) for q in (up(9.5, z, 14.6, z, 0.45), up(9.5, z, 14.6, z + 8.0), up(14.6, z, 9.5, z + 8.0))][:-1] + \
                   [[[14.8, 4.2, 28.6], [14.4, 2.42, 41.8], 0.5, 0.45], [[14.4, 2.42, 41.8], [11.4, 0.03, 44.4], 0.25, 0.4], [[14.8, 4.2, 28.6], [16.6, 0.03, 33.4], 0.45, 0.4]]
    o["lamps"], o["lamp_power"] = [[7.8, 38.6], [16.2, 14.6], [2.0, 63.2]], 150.0

    s["lights"] = [
        light("spot", [21.0, 7.1, 60.6], TOWER, 9000, 17, 26.0, look_at=[9.6, 2.2, 55.2], spot_angle=58, radius=0.12, shadow=5.0),
        light("spot", [15.9, 6.9, 1.7], TOWER, 7800, 15, 22.0, look_at=[9.4, 0.0, 10.8], spot_angle=88, radius=0.12, shadow=4.0, unseen=True),       # the army's own floodlight, over its end of the square
        light("spot", [18.35, 1.25, 7.45], TOWER, 2600, 13, 26.0, look_at=[14.8, 0.0, 20.0], spot_angle=48, radius=0.07, shadow=3.0),
        light("spot", [19.75, 1.25, 7.45], TOWER, 1500, 0.0, 20.0, look_at=[19.4, 0.0, 21.0], spot_angle=46, radius=0.07),
        light("spot", [2.6, 7.0, 62.6], TOWER, 1900, 0.0, 20.0, look_at=[0.0, 4.2, 47.0], spot_angle=52, radius=0.08, unseen=True),            # along the hotel's side: every brick has its shadow
        light("spot", [21.6, 7.2, 38.6], TOWER, 4200, 0.0, 20.0, look_at=[24.0, 4.4, 24.0], spot_angle=56, radius=0.08, unseen=True),         # and along Bar Zeven's
        light("spot", [3.4, 6.4, 1.2], TOWER, 3400, 0.0, 18.0, look_at=[0.6, 2.4, 13.0], spot_angle=56, radius=0.08, unseen=True),            # and the club's
        light("spot", [3.4, 7.0, 40.6], TOWER, 2300, 0.0, 18.0, look_at=[0.0, 4.6, 28.0], spot_angle=54, radius=0.08, unseen=True),            # along number 28 and the coffeeshop
        light("point", [0.72, 0.95, 31.75], FLAME, 85, 1.8, 5.0, radius=0.02, flicker=True), light("point", [-1.3, 1.9, 30.9], FLAME, 60, 0.0, 4.0, radius=0.15, unseen=True),       # number 28: its step, its hall
        light("spot", [5.4, 7.4, -1.6], TOWER, 5200, 9.0, 24.0, look_at=[4.7, 0.0, 12.0], spot_angle=64, radius=0.12, shadow=4.0, unseen=True),      # down the club's road, from Rembrandtplein: you see where you walk
        light("point", [1.0, 3.3, 14.0], PINK, 260, 2.4, 9.0, radius=0.5, unseen=True),
        light("point", [22.9, 3.2, 22.6], [1.0, 0.3, 0.55], 170, 1.6, 8.0, radius=0.5, unseen=True),
        light("point", [12.2, 1.5, 28.2], FLAME, 110, 1.6, 6.0, radius=0.06, flicker=True, unseen=True),
        light("point", [11.4, 1.5, 18.0], FLAME, 110, 1.6, 6.0, radius=0.06, flicker=True, unseen=True),
        light("point", [12.0, 3.7, 24.0], BULBS, 120, 1.0, 11.0, radius=0.6, unseen=True),
        light("point", [12.0, 3.7, 10.0], BULBS, 90, 0.9, 11.0, radius=0.6, unseen=True),
        light("point", [27.0, 7.0, 91.0], [1.0, 0.4, 0.1], 9000, 5.0, 60.0, radius=1.0, flicker=True, unseen=True),       # the house on fire across the canal
        light("area", [13.0, 17.0, 34.0], [0.66, 0.78, 1.0], 1500, 0.5, 60.0, look_at=[9.0, 0.0, 30.0], size=16.0),       # an army flare, over the roofs
        light("point", [16.4, 1.75, 46.0], LAMP, 0, 1.4, 8.0, people_power=170.0),
        dict(light("area", [0.35, 1.6, 52.8], LAMP, 0.0, 0.0, 9.0, look_at=[6.0, 1.0, 52.8]), people_power=240.0),
        dict(light("area", [23.6, 1.6, 22.6], LAMP, 0.0, 0.0, 9.0, look_at=[17.0, 1.0, 22.6]), people_power=200.0),
    ]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees.
    for x, z, tx, tz, power in ((10.6, 46.4, 5.0, 58.0, 520.0), (3.4, 32.6, 7.4, 43.0, 1000.0), (10.4, 35.4, 4.0, 28.0, 700.0), (9.0, 19.4, 15.6, 29.0, 1000.0),
                                (13.0, 5.6, 17.0, 17.0, 560.0), (6.4, 13.4, 13.0, 4.0, 700.0), (5.2, 0.4, 3.6, 10.0, 700.0)):
        s["lights"].append(dict(light("area", [x, 4.4, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.016, "camera": 0.05, "tint": [0.62, 0.66, 0.86], "rotation": 120,
                "storm": {"seed": 9, "glow": [[72, 1.0], [118, 0.45], [262, 0.7]], "moon": [148, 0.42], "light": 0.85}}
    s["render"] = {"exposure": 1.05, "reach": 64.0, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.05, 0.034, 0.03], "start": 26.0, "depth": 260.0, "strength": 0.34}},
                   "air": 0.0019, "air_box": [[0.4, 0.05, 6.0], [23.8, 7.6, 63.0]]}
    s["fx"] = []

    zoned = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        zoned("a", [4.6, 1.8, 41.0], [8.2, 2.5, 57.4], 43, [0.0, 50.6], [W, D]),                 # in from the canal: Thorbecke, his rope, the far bank
        zoned("b", [2.0, 2.5, 26.6], [9.4, 1.5, 44.0], 41, [0.0, 37.0], [W, 51.0]),              # the boat, lit, lying in the trees
        zoned("c", [12.2, 1.55, 38.9], [3.0, 2.25, 27.0], 50, [0.0, 21.0], [9.4, 37.2], 2),        # number 28 and the fallen tree, by the heater's light
        zoned("d", [7.2, 1.7, 17.8], [15.6, 1.35, 29.4], 50, [8.8, 23.4], [W, 37.6]),            # the terrace, its heaters burning for nobody
        zoned("e", [13.4, 2.2, 3.6], [17.9, 1.3, 17.0], 56, [9.2, 11.2], [W, 24.4]),             # up the east road, into the headlamps
        zoned("f", [4.6, 2.5, 15.2], [13.6, 1.3, 3.2], 54, [5.6, 0.0], [W, 11.6]),               # the army's end, and the way on
        zoned("g", [4.3, 2.6, -5.0], [3.6, 1.5, 12.5], 46, [0.0, 0.0], [9.2, 20.0]),             # the corner by the club
    ]
    interactable(s, "terraces", pos=[13.6, 1.0, 25.6], text="Glasses half full, a jacket over a chair. The heaters are still burning for nobody.")
    interactable(s, "shells_terrace", pos=[10.6, 0.78, 33.2])
    interactable(s, "ammo_kiosk", pos=[11.6, 0.05, 4.2])
    interactable(s, "groene_vlinder", text="Coffeeshop Groene Vlinder. The door's in the street and the menu board is under it. It still says what's in today.")
    if not any(i["id"] == "thorbecke" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "thorbecke", "kind": "examine", "pos": [10.4, 1.0, 56.2], "radius": 1.7,
             "text": "Thorbecke. He wrote the constitution; tonight he's a mooring post. Somebody took four turns round him with the boat's rope and tied it off properly."},
            {"id": "jacoba", "kind": "examine", "pos": [13.0, 1.0, 45.0], "radius": 2.0,
             "text": "The Jacoba, out of Rondvaart de Zevensprong. A lamp on every table, and every lamp lit. There are handprints on the inside of the glass, up to the roof."}]
    for i, at in (("op_het_terras", [14.4, 0.0, 31.2]), ("bij_de_club", [2.8, 0.0, 12.4]), ("in_de_deur", [5.2, 0.0, 40.0])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = at
    s["dead"] = [{"pos": [0.5, -0.042, 55.6], "yaw": 92.0, "variant": 1, "prone": False, "sitting": True, "blood": 0.35}, {"pos": [20.8, -0.012, 13.8], "yaw": 62, "variant": 0, "prone": True, "blood": 0.5}]
    s["spawns"]["from_rembrandtplein"] = {"pos": [6.0, 0.0, 3.6], "yaw": 180}
    return s


house.MAKERS["thorbeckeplein"] = thorbeckeplein

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["thorbeckeplein"])
