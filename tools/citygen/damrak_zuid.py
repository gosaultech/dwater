# damned_waters/tools/citygen/damrak_zuid.py
"""Purpose: the south half of Damrak, laid out and dressed to docs/room_standard.md. The army made the old exchange a mortuary and it
filled up; so they backed a refrigerated trailer against the gate, and that filled up too. Its doors stand open, its lamp is on and
the cold rolls out of it over the water. Behind it the tram to Centraal waits with its doors open and coats on its seats. Reads the
room's file for its story (ids, texts, items, who's in it), replaces its set, and writes it to DW_ROOMS (or over the game's own).
Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/damrak_zuid.py

The way through: out of the department store by the chained barriers; the gate of the Beurs, the trailer; north beside the tram, past
the souvenir shop and the money changer, to the basin.

ELI5: a kitchen where the fridge was full, so they brought a second fridge, and then they ran out of people to shut the door.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import LAMP, interactable, light, loose
from thorbeckeplein import WATER, hero

W, D = 20.0, 70.0
COLD, WARM, FRIDGE = [0.72, 0.86, 1.0], [1.0, 0.72, 0.42], [0.78, 0.93, 1.0]
STORE, SOUVENIRS, CHANGE, GATE = 64.025, 14.495, 22.495, 53.5    # the doors (z)
TRUCK = (16.6, 44.6)                         # the trailer: its middle, its doors to the south, to the gate
TRAM = (11.5, 21.0)
MAST = (13.9, 38.6)


def ground():
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    out = [{"name": n, "min": a, "max": b, "y": -0.012, "swell": 0.028, "material": m} for n, a, b, m in (
        ("pavement_w", [0.0, 0.0], [4.0, D], slabs), ("road", [4.0, 0.0], [16.0, D], clinker), ("pavement_e", [16.0, 0.0], [W, D], slabs))]
    out += [{"name": "kerb_stone", "min": [x - 0.07, 0.0], "max": [x + 0.07, D], "y": 0.012, "material": kerb} for x in (4.0, 16.0)]
    return out + [{"name": "under_n", "min": [-14.0, -30.0], "max": [W, 0.0], "y": -0.07, "material": clinker}, {"name": "under_s", "min": [-14.0, D], "max": [W + 14.0, D + 24.0], "y": -0.07, "material": clinker},
                  {"name": "under_w", "min": [-14.0, 0.0], "max": [0.0, D], "y": -0.07, "material": slabs}, {"name": "under_e", "min": [W, 0.0], "max": [W + 14.0, D], "y": -0.07, "material": slabs}]


def fronts(o):
    f = {(q["facing"], round(q["z0"])): q for q in o["facades"]}
    hotel, klompen, change, friet, nevel, kaas, pannen, zwerm = (f["east", z] for z in (0, 9, 17, 25, 33, 42, 50, 58))
    look = ((hotel, "dark_brick_wall", [0.68, 0.62, 0.58]), (klompen, "medieval_red_brick", [0.56, 0.47, 0.43]), (change, "red_brick_03", [0.55, 0.48, 0.45]), (friet, "dark_brick_wall", [0.7, 0.64, 0.6]), (nevel, "medieval_red_brick", [0.52, 0.45, 0.42]),
            (kaas, "red_brick_03", [0.56, 0.49, 0.46]), (pannen, "medieval_red_brick", [0.58, 0.46, 0.42]), (zwerm, "red_brick_03", [0.5, 0.45, 0.42]), (f["west", 60], "dark_brick_wall", [0.66, 0.6, 0.56]))
    for i, (q, brick, tint) in enumerate(look):
        q.update(brick=brick, tint=tint, lit=0.05)
        q["fine"] = {"arch": "segment" if i % 3 == 1 else "flat", "stone": i % 2 == 0, "pipe": ["r"], "drawn": 0.6, "broken": 0.22, "pipe_gone": 1 if i == 3 else None}
        if q.get("shop"):
            q["shop"].update(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False)
            if q["shop"].get("awning"):
                q["shop"].update(awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]] if i % 2 else [[0.014, 0.036, 0.022], [0.095, 0.088, 0.058]], awning_fallen=0.7 + 0.2 * (i % 3))
    klompen["shop"].update(glow=0.85, power=90.0, sign_strength=1.4, frame=[0.014, 0.022, 0.05])       # (the two he can go into are lit)
    change["shop"].update(glow=0.6, power=60.0, sign_strength=1.6, frame=[0.03, 0.03, 0.03])
    nevel["shop"].update(neon=True, glow=0.35, power=30.0, sign_strength=1.0, frame=[0.012, 0.03, 0.022])        # (its sign is on its own fuse)
    friet["shop"].update(smashed=[0, 2], frame=[0.05, 0.018, 0.014])
    kaas["shop"].update(smashed=[2], frame=[0.05, 0.03, 0.014])
    pannen["shop"].update(smashed=[0], frame=[0.04, 0.03, 0.02])
    hotel["shop"].update(sign_strength=1.0, glow=0.3, power=20.0, frame=[0.03, 0.026, 0.02])
    hotel["fine"].update(lit={"6": ["small_empty_room_2", 0.3]}, sheets=[{"u": 4.4, "v": 7.6, "text": "WATER?"}])
    zwerm["fine"].update(lit={"7": ["fireplace", 0.3]})
    pannen["fine"].update(sheets=[{"u": 2.6, "v": 7.2, "text": "BOOT?"}])
    nevel["fine"].update(ivy=[0.4, 2.8, 9.0])
    return o["facades"]


def damrak_zuid(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/damrak_zuid.json \u2014 RoomSpec for Damrak (the city, district 6: Damrak): the south half of Damrak, from the Dam's chained barriers to the basin. The Beurs van Berlage along the "
                  "east side, its clock tower over the gate; the army's mortuary is inside, and a refrigerated trailer stands backed up to it, open, full. The tram to Centraal beside it with its doors open; shops and "
                  "hotels opposite. Every business name is made up, the landmarks keep theirs. Laid out by tools/citygen/damrak_zuid.py. Outdoor: no walls or roof of its own (street.py, beurspand.py and tram.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.35
    o["ground"], o["facades"] = ground(), fronts(o)
    o["tracks"] = [{"from": [8.5, D + 10.0], "to": [8.5, -20.0], "y": 0.0, "poles": False}, {"from": [11.5, D + 10.0], "to": [11.5, -20.0], "y": 0.0, "poles": False}]
    o["rows"] = []
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.2], [W, D]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, w, h=0.72: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    queue = lambda x, z, yaw, n, seed, w=6.0: loose("koffers", [x, 0.0, z], [w, 0.7, 1.1], yaw, count=n, seed=seed)
    shut = lambda x, z, w, d, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.4, d]}
    s["props"] = [
        {"type": "beurspand", "pos": [W, 0.0, 0.0], "yaw": -90, "size": [59.5, 17.0, 26.0], "sign": "MORTUARIUM", "clock": [0, 47], "collide": False, "lit": {"24": ["small_empty_room_2", 0.35], "37": ["unfinished_office_night", 0.3]}},
        # ── the trailer, and the gate it was backed up to ──
        {"type": "koelwagen", "pos": [TRUCK[0], 0.0, TRUCK[1]], "yaw": -90, "size": [9.0, 3.85, 2.5], "power": 90.0, "fallen": [0, 1, 1]},
        loose("hero", [16.9, 0.02, 50.6], [1.9, 0.4, 0.7], 62, name="corpse_bag"), loose("hero", [18.6, 0.02, 48.4], [1.9, 0.4, 0.7], 96, name="corpse_bag"),
        bags(18.7, 50.9, 78, 1.9, 0.95), bags(18.7, 56.4, 100, 1.9, 0.95), hek(14.6, 57.8, 8, 5.0), hek(18.4, 58.2, -6, 2.5, down=[0]), {"type": "prikkeldraad", "pos": [14.8, 0.0, 58.8], "yaw": 6, "size": [4.6, 0.9, 0.9], "seed": 6},
        hero("light_tower_site", [MAST[0], 0.0, MAST[1]], 20, [1.6, 5.0, 1.6], scale=1.15), hek(16.6, 38.2, 2, 6.9), bags(13.6, 41.6, 88, 4.6), hek(14.5, 43.9, 6, 1.7), hek(18.9, 44.4, 0, 2.2), bags(13.5, 36.9, 60, 2.0),
        # ── the way to the Dam: chained ──
        hek(5.0, 69.2, 0, 10.0), hek(15.0, 69.3, 1, 10.0), {"type": "jerseyblok", "pos": [6.2, 0.0, 67.6], "yaw": 3, "size": [3.0, 0.85, 0.6]}, {"type": "jerseyblok", "pos": [9.8, 0.0, 67.9], "yaw": -4, "size": [3.0, 0.85, 0.6], "text": "DICHT"},
        {"type": "jerseyblok", "pos": [12.9, 0.0, 67.3], "yaw": 2, "size": [3.0, 0.85, 0.6]}, bags(17.2, 65.7, 25, 6.2), hek(2.4, 66.4, -4, 5.0), {"type": "rubble", "pos": [18.2, 0, 61.6], "yaw": 88, "size": [4.6, 0.7, 2.4], "seed": 44, "beams": 4},
        # ── the tram to Centraal ──
        {"type": "hek", "pos": [11.5, 0.0, 1.6], "yaw": 90, "size": [3.1, 1.1, 0.5]}, {"type": "hek", "pos": [11.9, 0.0, 4.6], "yaw": 97, "size": [2.8, 1.1, 0.5]},      # (behind the tram nobody could see him)
        {"type": "city_tram", "pos": [TRAM[0], 0.0, TRAM[1]], "yaw": -90, "size": [30.0, 3.4, 2.5], "board": "24  CENTRAAL", "number": "2068", "open": [0, 1, 3], "jammed": [2], "dark": [4], "gone": [[4, 1, 2]], "power": 420.0, "seed": 11},
        queue(8.4, 34.8, 82, 9, 41, 5.0), queue(8.9, 26.6, 88, 8, 42, 4.6), queue(8.8, 13.4, 90, 7, 43, 4.6), queue(5.4, 59.8, 70, 8, 44, 5.0), loose("hero", [9.6, 0.02, 22.6], [0.4, 0.3, 0.2], 40, name="herenschoen"), loose("hero", [7.6, 0.0, 31.2], [0.4, 0.35, 0.4], 100, name="teddybeer"),
        # ── what stands about on the west side ──
        hero("wreck_blue", [6.4, -0.05, 48.6], 82, [3.75, 1.45, 1.7]), {"type": "jam", "pos": [1.7, 0.0, 29.6], "yaw": 86, "size": [4.4, 1.15, 2.4], "seed": 81, "chairs": 16, "tables": 4}, {"type": "rubble", "pos": [1.4, 0, 46.0], "yaw": 88, "size": [4.4, 0.7, 2.2], "seed": 45, "beams": 4},
        loose("bike", [1.3, 0.03, 37.6], [1.8, 1.1, 0.5], 20, roll=78), loose("bike", [2.1, 0.03, 38.9], [1.8, 1.1, 0.5], 120, roll=82),
        {"type": "bank", "pos": [2.9, 0.0, 9.0], "yaw": 90, "size": [1.8, 0.85, 0.5]}, {"type": "jam", "pos": [1.8, 0.0, 4.6], "yaw": 80, "size": [3.4, 1.15, 2.4], "seed": 82, "chairs": 10, "tables": 2},
        # ── the north end: by the tram's nose, the pavement along the Beurs is fenced ──
        hek(16.4, 7.0, 0, 7.4), bags(16.4, 5.8, 2, 5.0),
    ]
    s["props"] += [drift(x, z, w, d, 300 + i, yaw) for i, (x, z, w, d, yaw) in enumerate((
        (6.0, 63.6, 5.0, 4.0, 8), (12.4, 62.0, 6.0, 4.0, -6), (13.0, 54.6, 5.0, 3.4, 10), (17.4, 53.4, 3.6, 3.0, 0), (9.0, 52.4, 5.0, 3.4, -10), (4.0, 55.6, 4.0, 3.6, 4), (6.8, 42.4, 5.0, 4.0, 12), (3.4, 34.8, 4.6, 3.6, -8), (6.4, 28.4, 5.0, 4.0, 6),
        (4.6, 19.6, 5.0, 4.0, -10), (7.4, 11.8, 5.0, 4.0, 8), (10.0, 2.8, 6.0, 3.6, 0), (15.6, 3.2, 5.0, 3.2, 10)))]
    o["lamps"], o["lamp_power"] = [[3.6, 6.0], [3.6, 24.6], [3.6, 43.4], [3.6, 64.6], [17.6, 13.0], [17.6, 27.0]], 130.0

    s["lights"] = [
        # The main one: the army's mast behind the trailer, low and hard, down the street towards the Dam. It makes a black shape of the trailer and lays it on the water in front of you.
        light("spot", [MAST[0] - 0.4, 5.5, MAST[1] + 0.5], COLD, 42000, 5.0, 50.0, look_at=[11.0, 0.4, 60.0], spot_angle=92, blend=0.4, radius=0.06, unseen=True, people_power=7000.0),
        light("spot", [TRUCK[0], 3.3, TRUCK[1] + 3.0], FRIDGE, 1500, 4.0, 14.0, look_at=[TRUCK[0] + 0.3, 0.0, 54.4], spot_angle=84, blend=0.8, radius=0.1, unseen=True),       # what falls out of the trailer, on the gate's step
        light("spot", [TRAM[0], 0.95, 5.6], [1.0, 0.96, 0.88], 5200, 4.0, 30.0, look_at=[9.0, 0.6, -10.0], spot_angle=52, blend=0.6, radius=0.05, unseen=True),                   # the tram's own lamps, on the way it never went
        light("spot", [8.6, 2.0, 30.0], [1.0, 0.95, 0.84], 1500, 3.0, 14.0, look_at=[2.0, 0.4, 25.0], spot_angle=110, blend=0.7, radius=0.1, unseen=True),                        # out of its open doors, across to the shops
        light("spot", [8.6, 2.0, 12.6], [1.0, 0.95, 0.84], 1500, 3.0, 14.0, look_at=[2.0, 0.4, 14.6], spot_angle=110, blend=0.7, radius=0.1, unseen=True),
        # Against it: a lamp over the gate, a shop, a lantern on the concrete.
        light("point", [18.7, 6.3, GATE], LAMP, 260, 3.0, 12.0, radius=0.05, unseen=True),
        light("area", [0.5, 2.6, SOUVENIRS], [1.0, 0.8, 0.55], 180, 2.2, 10.0, look_at=[5.0, 0.4, SOUVENIRS], size=2.4, unseen=True),
        light("area", [0.5, 2.6, CHANGE], [1.0, 0.86, 0.66], 140, 2.0, 9.0, look_at=[5.0, 0.4, CHANGE], size=2.2, unseen=True),
        light("area", [0.6, 2.6, STORE], [1.0, 0.8, 0.55], 200, 2.2, 10.0, look_at=[5.0, 0.3, STORE], size=2.0, unseen=True),
        light("point", [9.8, 1.06, 67.8], LAMP, 70, 3.0, 9.0, radius=0.03, unseen=True),
    ]
    s["props"] += [loose("hero", [9.8, 0.85, 67.9], [0.2, 0.35, 0.2], 30, name="hurricane_lamp"), loose("bulb", [9.8, 1.0, 67.9], [0.04, 0.06, 0.04], color=LAMP, strength=22.0),
                   *[loose("bulb", [MAST[0] - 0.2 + 0.36 * k, 5.4, MAST[1] + 0.35], [0.26, 0.22, 0.26], color=COLD, strength=55.0) for k in (-1, 0, 1)]]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees and no other view gets.
    for shot, x, z, tx, tz, power in (("a", 5.0, 72.0, 9.0, 63.0, 460.0), ("b", 9.6, 59.0, 15.0, 52.0, 400.0), ("c", 2.4, 59.0, 5.6, 46.0, 460.0), ("d", 2.6, 37.0, 6.0, 26.0, 440.0), ("e", 3.0, 20.0, 7.0, 9.0, 440.0)):
        s["lights"].append(dict(light("area", [x, 4.4, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 9, "glow": [[256, 1.0], [318, 0.4]], "moon": [290, 0.42], "light": 0.38}}
    s["render"] = {"exposure": 0.95, "reach": 64.0, "beyond": 0.35, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 22.0, "depth": 190.0, "strength": 0.34}},
                   "air": 0.0011, "air_box": [[0.2, -0.3, -12.0], [W - 0.2, 12.0, D + 6.0]]}
    s["fx"] = []

    zoned = lambda i, pos, look, fov, lo, hi, pr=1, **k: {"id": i, "pos": pos, "look_at": look, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False, **k}
    s["shots"] = [
        zoned("a", [4.2, 2.1, 75.6], [11.7, 4.2, 50.0], 46, [0.0, 57.0], [W, D]),                       # out of the store: the barriers, the tower over the gate, the light behind the trailer
        zoned("b", [8.6, 1.3, 60.6], [16.6, 2.3, 48.6], 46, [6.4, 44.0], [W + 0.4, 57.4], 2),            # THE picture: the trailer, open, and the gate
        zoned("c", [1.7, 1.4, 62.4], [7.4, 2.7, 40.0], 46, [0.0, 33.0], [13.4, 57.0]),                   # north, the tram's tail, the shops
        zoned("d", [2.9, 1.4, 40.4], [7.0, 2.4, 18.0], 46, [0.0, 16.0], [10.4, 33.0]),                   # along its open doors: the money changer
        zoned("e", [3.0, 1.4, 23.6], [8.4, 2.6, 0.0], 46, [0.0, 0.0], [W, 16.0]),                        # the souvenir shop, the tram's nose, the basin beyond
    ]
    interactable(s, "barriers", pos=[8.0, 1.0, 66.4], radius=2.6)
    interactable(s, "beurs", pos=[17.8, 1.0, 53.5], radius=2.2)
    interactable(s, "tram", pos=[9.4, 1.0, 22.6], radius=1.8)
    interactable(s, "ammo_taxi", pos=[8.0, 0.0, 49.0], radius=1.0)
    if not any(i["id"] == "koelwagen" for i in s["interactables"]):
        s["interactables"].append({"id": "koelwagen", "kind": "examine", "pos": [15.4, 1.0, 51.2], "radius": 1.8,
                                   "text": "KOEL \u00b7 VERS. It carried vegetables until Tuesday. They are three high on both sides, all the way to the fan, and someone has written a number on each. One of the racks is empty. Nothing was carried out of it."})
    for i, p in (("bij_de_tram", [6.4, 0.0, 30.4]), ("bij_de_hekken", [11.6, 0.0, 61.0])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
                e.pop("pos0", None)
    s["dead"] = [{"pos": [3.8, -0.012, 36.2], "yaw": 200, "variant": 2, "prone": True, "blood": 0.5}, {"pos": [6.8, -0.012, 7.4], "yaw": 60, "variant": 0, "prone": True, "blood": 0.45}]
    return s


house.MAKERS["damrak_zuid"] = damrak_zuid

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["damrak_zuid"])
