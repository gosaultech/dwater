# damned_waters/tools/citygen/damrak_noord.py
"""Purpose: the north half of Damrak, laid out and dressed to docs/room_standard.md. The basin of the tour boats, and across it the old
houses that stand straight up out of the water and lean every way on their piles. Half their windows are lit. In every window that is
lit there is somebody, standing still, looking at you. Reads the room's file for its story (ids, texts, items, who's in it), replaces
its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/damrak_noord.py

The way through: up from the Beurs along the quay; the pontoon and the last boat; the hotel's door; the barriers dragged apart, and
Centraal across the way.

ELI5: a theatre seen from the stage. The house is full, the lights are up, and nobody claps.
"""
from __future__ import annotations

import random
import sys

import canal_house as house
from canal_house import LAMP, interactable, light, loose
from thorbeckeplein import WATER, hero

W, D = 20.0, 90.0
CANAL, FAR = -0.35, 38.0                     # the water in the basin; the houses' own line across it (x)
COLD, WARM = [0.72, 0.86, 1.0], [1.0, 0.72, 0.42]
HOTEL, PONTOON = 31.8042, 46.0               # the hotel's door, the way onto the boat (z)
GAP = 10.4                                   # where the barriers were dragged apart (x)
ROOMS = ("warm_bar", "fireplace", "small_empty_room_2", "warm_restaurant_night")


def ground():
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    quay = {"ph": "brick_pavement_02", "tint": [0.4, 0.365, 0.345], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    out = [{"name": n, "min": a, "max": b, "y": -0.012, "swell": 0.028, "material": m} for n, a, b, m in (
        ("pavement_w", [0.0, 0.0], [4.0, D], slabs), ("road", [4.0, 0.0], [14.0, D], clinker), ("quay", [14.0, 0.0], [W, D], quay))]
    out += [{"name": "kerb_stone", "min": [x - 0.07, 0.0], "max": [x + 0.07, D], "y": 0.012, "material": kerb} for x in (4.0, 14.0)]
    return out + [{"name": "under_n", "min": [-14.0, -30.0], "max": [W, 0.0], "y": -0.07, "material": clinker}, {"name": "under_s", "min": [-14.0, D], "max": [W, D + 24.0], "y": -0.07, "material": clinker},
                  {"name": "under_w", "min": [-14.0, 0.0], "max": [0.0, D], "y": -0.07, "material": slabs}]


def across():
    """The far bank: narrow, tall, no two upright, their feet in the water. Every lit window has its one."""
    r = random.Random(1625)
    bricks = (("medieval_red_brick", [0.6, 0.5, 0.45]), ("dark_brick_wall", [0.74, 0.68, 0.62]), ("red_brick_03", [0.56, 0.48, 0.44]), ("medieval_red_brick", [0.5, 0.4, 0.36]))
    gables, out, z, n = ("neck", "step", "bell", "cornice", "spout", "neck", "step"), [], -20.0, 0
    while z < D + 2:
        wide = r.uniform(5.6, 7.4)
        storeys = [4.0, 3.5, 3.2, 3.0] + ([2.8] if r.random() < 0.45 else [])
        brick, tint = bricks[n % 4]
        f = {"facing": "west", "z0": round(z, 2), "z1": round(z + wide, 2), "x": FAR, "storeys": storeys, "bays": 3, "gable": gables[n % 7], "gable_h": round(r.uniform(3.2, 4.4), 2), "seed": 1900 + n, "lit": 0.05, "brick": brick, "tint": tint,
             "lean": round(r.uniform(0.6, 3.2), 2), "tilt": round((-1) ** n * r.uniform(0.5, 1.9), 2), "stoop": 0.0, "door_bay": 1}
        windows = 3 * len(storeys) - 1                         # (the ground floor has a door in the middle of it)
        lit = sorted(r.sample(range(windows), round(windows * r.uniform(0.4, 0.62)))) if -6 < z < D - 4 else []
        f["fine"] = {"arch": "segment" if n % 2 else "flat", "stone": n % 3 == 0, "pipe": ["r"], "drawn": 0.0, "broken": 0.1, "lit": {str(i): [ROOMS[r.randrange(4)], round(r.uniform(1.3, 2.4), 2)] for i in lit},
                     "who": {str(i): r.randrange(6) for i in lit}}
        out.append(f)
        z, n = z + wide + 0.05, n + 1
    return out


def fronts(o):
    near = [q for q in o["facades"] if q["facing"] == "east"]
    look = ("dark_brick_wall", [0.68, 0.62, 0.58]), ("medieval_red_brick", [0.56, 0.47, 0.43]), ("red_brick_03", [0.55, 0.48, 0.45])
    for i, q in enumerate(near):
        q["brick"], q["tint"] = look[i % 3][0], list(look[i % 3][1])
        q["lit"] = 0.05
        q["fine"] = {"arch": "segment" if i % 3 == 1 else "flat", "stone": i % 2 == 0, "pipe": ["r"], "drawn": 0.6, "broken": 0.22, "pipe_gone": 1 if i == 5 else None}
        if q.get("shop"):
            q["shop"].update(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False)
            if q["shop"].get("awning"):
                q["shop"].update(awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]] if i % 2 else [[0.014, 0.036, 0.022], [0.095, 0.088, 0.058]], awning_fallen=0.6 + 0.2 * (i % 4))
            if i in (2, 4, 7, 9):
                q["shop"]["smashed"] = [i % 3]
    centraal, hotel, tickets, zeeman = near[0], near[3], near[6], near[5]
    hotel["shop"].update(glow=0.85, power=100.0, sign_strength=1.8, frame=[0.03, 0.026, 0.02])            # (the door he can go in by)
    tickets["shop"].update(glow=0.5, power=40.0, sign_strength=1.4, frame=[0.014, 0.022, 0.05])
    zeeman["shop"].update(glow=0.4, power=30.0, frame=[0.05, 0.03, 0.014])
    centraal["fine"].update(lit={"5": ["small_empty_room_2", 0.3]}, sheets=[{"u": 5.0, "v": 7.9, "text": "GEEN PLAATS|MEER"}])
    near[8]["fine"].update(sheets=[{"u": 3.6, "v": 7.0, "text": "BOOT?"}])
    near[1]["fine"].update(ivy=[0.4, 2.8, 9.0])
    return near + across()


def damrak_noord(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/damrak_noord.json \u2014 RoomSpec for Damrak (the city, district 6: Damrak): the north half of Damrak, along the basin: the tour boats at their pontoons, one of them half under; across the "
                  "water the old houses leaning on their piles, somebody standing in every window that is lit; hotels and shops on the street side; and ahead Centraal Station. Every business name is made up, the landmarks "
                  "keep theirs. Laid out by tools/citygen/damrak_noord.py. Outdoor: no walls or roof of its own (street.py, gevel.py and waterkant.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.35
    o["ground"], o["facades"] = ground(), fronts(o)
    o["canals"] = [{"axis": "z", "x": W, "side": 1, "width": FAR - W, "water": CANAL, "along": [-24.0, 96.0], "ends": "b", "far_quay": 0.3, "far_furniture": False, "far_houses": False, "fine": True, "solid": True, "surface": {"manor": "gracht"}}]
    o["tracks"] = [{"from": [x, D + 10.0], "to": [x, -20.0], "y": 0.0, "poles": False} for x in (8.5, 11.5)]
    o["rows"] = []
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.2], [W - 0.2, D]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, w, h=0.72: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    queue = lambda x, z, yaw, n, seed, w=6.0: loose("koffers", [x, 0.0, z], [w, 0.7, 1.1], yaw, count=n, seed=seed)
    bike = lambda x, z, yaw, roll=0.0: loose("bike", [x, 0.03 if roll else -0.02, z], [1.8, 1.1, 0.5], yaw, **({"roll": roll} if roll else {}))
    rail = lambda z, w: {"type": "railing", "pos": [W - 0.25, 0.0, z], "yaw": 90, "size": [w, 1.05, 0.1]}
    s["props"] = [
        # ── the water's edge, and what's tied up at it ──
        rail(19.0, 38.0), rail(71.0, 37.2), {"type": "sandbags", "pos": [19.4, 0, 39.6], "yaw": 90, "size": [3.2, 0.72, 0.45]}, {"type": "sandbags", "pos": [19.4, 0, 43.2], "yaw": 92, "size": [3.4, 0.72, 0.45]},
        loose("glass_boat", [24.6, CANAL - 0.62, 18.0], [16.0, 2.6, 3.9], 90, name="JACOBA", lamps=0.0), loose("glass_boat", [25.2, CANAL - 1.5, 70.0], [16.0, 2.6, 3.9], 84, name="WILLEMIEN", lamps=0.0, roll=13),
        *[loose("mooring", [19.6, 0.55, z], [0.1, 0.1, 0.1], 0, to=[22.9, 0.9 + CANAL, z + dz], sag=0.35, round=0.12) for z, dz in ((12.0, 1.4), (24.4, -1.6), (64.0, 1.4))],
        *[{"type": "bollard", "pos": [19.55, 0.0, z], "size": [0.2, 0.9, 0.2]} for z in (12.0, 24.4, 40.9, 48.4, 64.0, 76.0)],
        # ── the queue for the last boat ──
        queue(17.0, 52.4, 84, 11, 51, 7.0), queue(15.8, 41.0, 98, 7, 52, 4.6), {"type": "evac_board", "pos": [15.0, 0.0, 47.6], "yaw": 62, "size": [1.4, 2.1, 0.3], "to": "CENTRAAL", "arrow": "up"}, hek(13.9, 50.4, 88, 5.0), hek(14.0, 38.4, 92, 5.0, down=[1]),
        loose("hero", [17.7, 0.0, 46.6], [0.4, 0.35, 0.4], -40, name="teddybeer"), loose("ballon", [18.6, 0.0, 48.6], [0.3, 1.7, 0.3], 0, high=1.6), loose("paraplus", [16.6, WATER, 60.6], [4.0, 0, 5.0], 0, count=4, seed=5),
        {"type": "bank", "pos": [18.4, 0.0, 34.6], "yaw": 90, "size": [1.8, 0.85, 0.5]}, {"type": "bank", "pos": [18.4, 0.0, 60.6], "yaw": 90, "size": [1.8, 0.85, 0.5]}, {"type": "bank", "pos": [18.4, 0.0, 79.4], "yaw": 90, "size": [1.8, 0.85, 0.5]},
        # ── the road ──
        {"type": "politieauto", "pos": [7.4, -0.05, 30.0], "yaw": 100, "size": [4.7, 1.5, 1.8]}, hero("wreck_wagon", [10.6, -0.05, 74.4], 70, [4.2, 1.5, 1.8]), {"type": "jam", "pos": [1.7, 0.0, 57.4], "yaw": 86, "size": [4.0, 1.15, 2.4], "seed": 95, "chairs": 14, "tables": 3},
        {"type": "rubble", "pos": [1.5, 0, 66.4], "yaw": 88, "size": [4.6, 0.7, 2.4], "seed": 49, "beams": 4}, {"type": "jam", "pos": [1.8, 0.0, 85.4], "yaw": 84, "size": [3.8, 1.15, 2.4], "seed": 96, "chairs": 12, "tables": 2},
        queue(6.2, 14.0, 78, 10, 53, 6.0), queue(12.6, 11.0, 96, 9, 54, 5.6), bike(1.2, 40.6, 10), bike(1.7, 41.4, 160, 78), bike(18.7, 28.6, 92), bike(18.6, 30.4, 86), bike(17.6, 84.4, 30, 80),
        hek(16.0, 86.6, 41, 10.0), bags(15.4, 85.4, 38, 3.0), bags(1.2, 88.3, 0, 2.4), bags(1.2, 89.5, 0, 2.4), hek(2.3, 88.9, 90, 1.5),
        # ── the end of the street: two of the barriers dragged apart ──
        hek(3.6, 1.6, 0, 7.4), hek(16.4, 1.7, 0, 7.4), hek(8.4, 2.8, 58), hek(12.4, 3.1, -52), {"type": "prikkeldraad", "pos": [3.8, 0.0, 2.8], "yaw": 2, "size": [6.0, 0.9, 0.9], "seed": 8}, {"type": "prikkeldraad", "pos": [17.0, 0.0, 2.9], "yaw": -2, "size": [5.4, 0.9, 0.9], "seed": 9},
        bags(1.9, 5.6, 4, 3.4), {"type": "evac_board", "pos": [14.6, 0.0, 7.0], "yaw": 14, "size": [1.4, 2.1, 0.3], "to": "CENTRAAL", "arrow": "up"}, hero("light_tower_site", [17.6, 0.0, 6.0], 200, [1.6, 5.0, 1.6], scale=1.15),
    ]
    s["props"] += [drift(x, z, w, d, 400 + i, yaw) for i, (x, z, w, d, yaw) in enumerate((
        (6.4, 84.0, 6.0, 4.0, 8), (14.6, 80.0, 6.0, 4.0, -6), (8.0, 69.0, 6.0, 4.4, 10), (16.0, 67.4, 5.0, 4.0, 0), (6.6, 58.6, 6.0, 4.4, -8), (12.0, 50.0, 5.0, 4.0, 6), (5.4, 44.0, 5.0, 4.0, -10), (16.6, 44.6, 4.0, 3.0, 0),
        (10.6, 35.4, 6.0, 4.0, 12), (4.0, 24.4, 5.0, 4.0, -6), (12.4, 21.6, 6.0, 4.4, 8), (8.6, 8.4, 6.0, 4.0, 0), (16.6, 15.6, 5.0, 4.0, -10)))]
    houses = [f for f in o["facades"] if f["facing"] == "west"]
    s["props"] += [{"type": "brandmuur", "pos": [FAR + 0.33, CANAL, f["z0"] - 0.55], "yaw": 0, "size": [0.56, max(sum(f["storeys"]) + 2.2, sum(g["storeys"]) - CANAL + 0.1), 1.9], "collide": False}
                   for g, f in zip(houses, houses[1:])]      # (more to the south of each gap: that is the side a lit room shows from)
    o["lamps"], o["lamp_power"] = [[3.6, 78.0], [3.6, 56.0], [3.6, 20.0], [15.0, 68.0], [15.0, 26.0]], 130.0

    s["lights"] = [
        # The main one: the army's mast at the barriers, down the length of the street. It takes the fronts from the side and puts everything between them and you in the dark.
        light("spot", [17.2, 5.5, 6.4], COLD, 46000, 5.0, 70.0, look_at=[7.0, 1.2, 46.0], spot_angle=84, blend=0.4, radius=0.06, unseen=True, people_power=8000.0),
        light("spot", [7.9, 0.64, 32.2], [1.0, 0.95, 0.86], 2600, 4.0, 22.0, look_at=[10.4, 0.2, 48.0], spot_angle=58, blend=0.6, radius=0.05, unseen=True),                    # the police car's lamps
        # Against it: what falls out of all those windows, across the water and up to your feet.
        light("spot", [36.6, 9.0, 40.0], WARM, 5200, 3.0, 50.0, look_at=[15.0, 0.0, 44.0], spot_angle=100, blend=0.8, radius=0.12, unseen=True, people_power=2600.0),
        light("spot", [36.6, 9.0, 74.0], WARM, 4200, 3.0, 50.0, look_at=[14.0, 0.0, 74.0], spot_angle=90, blend=0.8, radius=0.12, unseen=True, people_power=2600.0),
        light("area", [0.6, 2.6, HOTEL], [1.0, 0.8, 0.55], 220, 2.4, 11.0, look_at=[5.0, 0.4, HOTEL], size=2.6, unseen=True),                                                  # the hotel's door
        light("area", [0.6, 2.6, 56.0], [1.0, 0.86, 0.66], 110, 2.0, 9.0, look_at=[5.0, 0.4, 56.0], size=2.4, unseen=True),                                                   # the ticket office
        light("point", [19.4, 1.0, 43.6], LAMP, 70, 3.0, 9.0, radius=0.03, unseen=True),                                                                                    # the lantern at the pontoon
    ]
    s["props"] += [loose("hero", [19.4, 0.72, 43.6], [0.2, 0.35, 0.2], 30, name="hurricane_lamp"), loose("bulb", [19.4, 0.87, 43.6], [0.04, 0.06, 0.04], color=LAMP, strength=22.0),
                   *[loose("bulb", [17.6 + 0.34 * k, 5.4, 6.3 - 0.12 * k], [0.26, 0.22, 0.26], color=COLD, strength=55.0) for k in (-1, 0, 1)]]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees and no other view gets.
    for shot, x, z, tx, tz, power in (("a", 6.6, 90.0, 10.0, 79.0, 460.0), ("b", 5.4, 69.0, 10.0, 58.0, 460.0), ("p", 11.6, 56.0, 17.0, 47.0, 420.0), ("d", 5.6, 48.0, 9.0, 36.0, 460.0), ("f", 10.2, 27.0, 9.6, 12.0, 440.0)):
        s["lights"].append(dict(light("area", [x, 4.4, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 9, "glow": [[256, 1.0], [318, 0.4]], "moon": [290, 0.42], "light": 0.38}}
    s["render"] = {"exposure": 0.95, "reach": 80.0, "beyond": 0.35, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 26.0, "depth": 200.0, "strength": 0.34}},
                   "air": 0.0012, "air_box": [[0.2, -0.3, -12.0], [FAR - 0.6, 12.0, D + 6.0]]}
    s["fx"] = [{"kind": "strobe", "pos": [7.2, 1.6, 30.2], "color": [0.1, 0.3, 1.0], "rate": 1.64, "seed": 11}]

    zoned = lambda i, pos, look, fov, lo, hi, pr=1, **k: {"id": i, "pos": pos, "look_at": look, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False, **k}
    s["shots"] = [
        zoned("a", [3.4, 1.5, 95.6], [14.4, 4.0, 66.0], 46, [0.0, 67.0], [W, D]),                 # in: the quay, the boat that's going down, the first of the houses
        zoned("b", [1.4, 1.4, 76.4], [16.6, 4.2, 49.0], 46, [0.0, 42.6], [W, 67.0]),              # THE picture: all of them
        zoned("p", [11.8, 1.4, 59.4], [20.8, 2.7, 44.0], 46, [13.4, 38.2], [W + 0.6, 54.6], 2),    # the pontoon, the last boat, the windows over it
        zoned("d", [2.0, 1.4, 51.4], [9.4, 3.2, 24.0], 46, [0.0, 18.2], [W, 43.0]),             # the police car, the hotel
        zoned("f", [11.2, 1.4, 32.8], [10.0, 4.4, 0.0], 46, [0.0, 0.0], [W, 18.6]),              # Centraal
    ]
    interactable(s, "houses", pos=[18.4, 1.0, 57.0], radius=2.0, text="The old houses across the water, leaning on each other like drunks at closing time. Lights on in half the windows. Somebody in every one of them. You raise a hand. So do they.")
    interactable(s, "shells_police", pos=[5.4, 0.0, 31.6], radius=1.1)
    interactable(s, "station", pos=[6.6, 1.0, 4.4], radius=2.2)
    for i, p in (("op_de_kade", [16.0, 0.0, 33.0]), ("bij_de_bagage", [8.8, 0.0, 12.6])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
                e.pop("pos0", None)
    s["dead"] = [{"pos": [9.6, -0.012, 62.6], "yaw": 40, "variant": 1, "prone": True, "blood": 0.45}, {"pos": [11.4, -0.012, 24.4], "yaw": 210, "variant": 0, "prone": True, "blood": 0.5}]
    return s


house.MAKERS["damrak_noord"] = damrak_noord

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["damrak_noord"])
