# damned_waters/tools/citygen/bloemenmarkt.py
"""Purpose: the Bloemenmarkt, laid out and dressed to docs/art_direction.md. The army laid its dead along the shopfronts;
the flower sellers covered them with everything they had, and lit grave candles. Half of the sheets are lying flat now.
Reads the room's file for its story (ids, texts, items, who's in it), replaces its set, and writes it to DW_ROOMS (or over
the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/bloemenmarkt.py

The way through: in from the Muntplein (east), between the glasshouses on the Singel and the rows of the dead, past stall
four (a room of its own), to the barriers at the Koningsplein end.

ELI5: a church aisle, with a market down one side of it.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import LAMP, interactable, light, loose
from thorbeckeplein import WATER, hero

W, D = 70.0, 12.0
CANDLE, GROW, COLD, WARM = [1.0, 0.16, 0.05], [1.0, 0.1, 0.55], [0.74, 0.88, 1.0], [1.0, 0.68, 0.36]
# The stalls, west to east: (middle, name, what's in it, how far its shutter is down, its light, its panes broken)
STALLS = [(4.0, "BLOEMEN \u00b7 BOLLEN", ["wit", "roze"], 0.0, 0.0, 0.5), (11.5, "TULPEN", ["rood", "vlam"], 0.62, 60.0, 0.14), (19.0, "BOLLEN \u00b7 ZADEN", ["wit", "nacht", "rood"], 0.0, 95.0, 0.14),
          (38.0, "TULPEN \u00b7 ROZEN", ["rood", "nacht", "wit"], 0.0, 95.0, 0.12), (45.5, "BLOEMEN", ["wit", "roze"], 0.0, 0.0, 0.16), (60.5, "BOLLEN", ["rood", "vlam", "wit"], 0.3, 85.0, 0.12)]
SUNK = 53.0                               # the one that went down at its moorings, its lamps still on


def ground():
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    out = [{"name": name, "min": a, "max": b, "y": -0.012, "swell": 0.028, "material": m} for name, a, b, m in
           (("quay", [0.0, 0.0], [W, 2.9], slabs), ("street", [0.0, 2.9], [W, 7.9], clinker), ("pavement_s", [0.0, 7.9], [W, D], slabs))]
    out += [{"name": "kerb_stone", "min": a, "max": b, "y": 0.012, "material": kerb} for a, b in (([0.0, 2.83], [W, 2.97]), ([0.0, 7.83], [W, 7.97]))]
    return out + [{"name": "street_on", "min": [-40.0, 0.0], "max": [0.0, D], "y": -0.02, "material": clinker}]


def fronts(o):
    look = (("dark_brick_wall", [0.6, 0.56, 0.53]), ("medieval_red_brick", [0.52, 0.45, 0.42]), ("red_brick_03", [0.52, 0.47, 0.45]), ("dark_brick_wall", [0.7, 0.64, 0.6]))
    for i, f in enumerate(o["facades"]):
        brick, tint = look[i % 4]
        f.update(brick=brick, tint=list(tint), lit=0.05)
        f.pop("paint", None)
        if f.get("shop"):
            c = f["shop"].get("frame", [0.02, 0.03, 0.03])
            f["shop"].update(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False, frame=[round(min(q, 0.04 + 0.06 * q), 4) if max(c) > 0.12 else q for q in c], smashed=[i % 3] if i % 2 else [])
            for k in ("awning", "awning_fallen"):
                f["shop"].pop(k, None)
        f["fine"] = {"arch": "segment" if i % 3 else "flat", "stone": i % 3 == 0, "pipe": ["r"], "drawn": 0.6, "broken": 0.2, "pipe_gone": 1 if i % 4 == 1 else None}
    by = {round(f["x0"]): f for f in o["facades"]}
    by[33]["shop"].update(glow=0.5, power=26.0, sign_strength=1.4)                                      # the caf\u00e9 left its lamps on
    by[33]["shop"].update(awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], awning_fallen=0.9)
    by[58]["shop"].update(glow=0.4, power=30.0, sign_strength=1.6)
    by[17]["fine"].update(ivy=[0.4, 3.0, 9.0])
    by[50]["fine"].update(sheets=[{"u": 3.9, "v": 7.4, "text": "WIJ LEVEN NOG|3 HOOG"}])
    by[24]["fine"].update(lit={"6": ["fireplace", 0.3]})
    return o["facades"]


def bloemenmarkt(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/bloemenmarkt.json \u2014 RoomSpec for the Bloemenmarkt (the city storey): the floating flower market on the Singel, its glasshouses "
                  "still lit, and along the shopfronts the dead the army laid out there under sheets and tulips. Every business name is made up. Laid out by "
                  "tools/citygen/bloemenmarkt.py. Outdoor: no walls or roof of its own (street.py and city.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    o["ground"] = ground()
    o["facades"] = fronts(o)
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, D]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=7.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    row = lambda x, n, seed, risen, z=9.6, **k: {"type": "opgebaard", "pos": [x, 0.0, z], "yaw": 180, "size": [round(n * 1.18, 2), 0.35, 2.0], "count": n, "risen": risen, "seed": seed, **k}
    candles = lambda x, z, w, n, seed, d=0.35, out=0.35: loose("noveenkaarsen", [x, 0.0, z], [w, 0.2, d], 0, count=n, seed=seed, out=out)
    sea = lambda x, z, w, d, seed, stock, yaw=0, **k: loose("bloemenzee", [x, WATER, z], [w, 0, d], yaw, seed=seed, stock=stock, **k)
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    s["props"] = [{"type": "bloemenkas", "pos": [x, 0.0, 0.0], "yaw": 0, "size": [7.0, 3.6, 4.6], "name": name, "stock": stock, "shut": shut, "power": power, "broken": broken, "seed": 20 + i, "collide": False, **({"grow": 120.0} if x == 45.5 else {})}
                  for i, (x, name, stock, shut, power, broken) in enumerate(STALLS)]
    s["props"] += [{"type": "collider", "pos": [x, 0.0, -0.1], "size": [7.2, 1.5, 2.7]} for x, *_ in STALLS]          # (its buckets, its crates)
    s["props"] += [
        {"type": "bloemenkas", "pos": [30.5, 0.0, 0.0], "yaw": 0, "size": [7.0, 3.6, 4.8], "name": "KRAAM 4 \u00b7 BLOEMEN", "shut": 0.96, "enter": [-0.9, 0.9], "power": 60.0, "broken": 0.05, "seed": 30, "collide": False},
        loose("bloemenkas", [SUNK, -1.55, -0.6], [7.0, 3.6, 4.6], 4, roll=13, pitch=9, name="CACTUSSEN", stock=["wit"], power=130.0, broken=0.4, seed=31),
        # ── the dead, heads to the houses ──
        row(17.6, 6, 2, [1, 4]), row(26.4, 6, 3, [0, 2, 3, 5]), row(40.4, 7, 4, [2, 5]), row(50.4, 6, 5, [0, 1, 3, 4, 5]), row(64.6, 5, 6, [2]),
        candles(17.6, 8.35, 6.6, 9, 1), candles(26.4, 8.3, 6.6, 7, 2, out=0.6), candles(40.4, 8.35, 7.8, 11, 3), candles(50.4, 8.3, 6.6, 7, 4, out=0.55), candles(64.6, 8.35, 5.6, 11, 5), candles(31.4, 9.5, 1.5, 12, 6, 1.4, 0.2),
        # ── what they were brought here on, and what was going to come next ──
        hero("wreck_wagon", [7.6, -0.05, 8.9], 8, [4.2, 1.5, 1.8]), loose("hero", [10.9, 0.0, 9.9], [1.9, 0.3, 0.6], 84, name="corpse_bag"), loose("hero", [11.9, 0.0, 9.8], [1.9, 0.3, 0.6], 95, name="corpse_bag"),
        loose("hero", [12.9, 0.0, 9.9], [1.9, 0.3, 0.6], 88, name="corpse_bag"), {"type": "collider", "pos": [11.9, 0.0, 9.9], "size": [3.0, 0.5, 2.1]},
        # ── the Koningsplein end: shut, and leaned on from the other side ──
        hek(3.6, 7.0, 78), hek(67.3, 2.7, 1), hek(3.0, 2.9, 96, 5.0, down=[1]), {"type": "sandbags", "pos": [4.4, 0, 9.2], "yaw": 84, "size": [5.0, 0.95, 0.45]}, {"type": "sandbags", "pos": [2.3, 0, 5.4], "yaw": 88, "size": [4.6, 0.72, 0.45]},
        hero("truck_cargo", [-5.6, 0.0, 3.6], 96, [7.6, 3.0, 2.6], collide=False), hero("light_tower_site", [-4.4, 0.0, 8.6], 160, [1.6, 5.0, 1.6], collide=False), hero("wreck_blue", [-9.0, 0.0, 9.6], 60, [4.2, 1.5, 1.8], collide=False),      # the army's lorry across it
        {"type": "jam", "pos": [34.0, 0.0, 10.7], "yaw": 8, "size": [3.4, 1.15, 2.0], "seed": 12, "chairs": 11, "tables": 3},
        {"type": "bike", "pos": [69.0, -0.02, 11.2], "yaw": -7, "size": [1.8, 1.1, 0.5]}, loose("bike", [60.0, 0.04, 10.8], [1.8, 1.1, 0.5], 24, roll=78),
        {"type": "railing", "pos": [66.9, 0.0, 0.25], "yaw": 0, "size": [5.8, 1.05, 0.1]}, {"type": "railing", "pos": [24.7, 0.0, 0.25], "yaw": 0, "size": [4.2, 1.05, 0.1]}, {"type": "railing", "pos": [53.0, 0.0, 0.3], "yaw": 2, "size": [7.2, 1.05, 0.1]},
        {"type": "sandbags", "pos": [64.2, 0, 1.9], "yaw": 88, "size": [1.9, 0.72, 0.45]}, {"type": "bench", "pos": [24.6, 0.0, 1.1], "yaw": 0, "size": [1.8, 0.85, 0.5]},
    ]
    s["props"] += [sea(62.0, 6.4, 9.0, 4.6, 1, ["rood", "wit"]), sea(53.0, 5.6, 8.0, 5.0, 2, ["wit", "roze"], 6), sea(44.0, 6.2, 9.0, 4.4, 3, ["rood", "nacht", "wit"]), sea(35.0, 5.4, 8.0, 5.0, 4, ["wit", "rood"], -5), sea(26.0, 6.0, 9.0, 4.6, 5, ["rood", "nacht"]),
                   sea(17.0, 6.2, 9.0, 4.4, 6, ["wit", "rood", "vlam"]), sea(8.6, 5.0, 7.0, 4.6, 7, ["rood"], 0, petals=50)]
    s["props"] += [drift(57.0, 3.0, 5.0, 2.0, 1), drift(41.0, 3.4, 5.0, 2.0, 2), drift(21.6, 3.2, 5.0, 2.2, 3), drift(11.0, 7.0, 4.6, 2.4, 4), drift(68.0, 6.4, 4.0, 3.4, 5)]
    o["lamps"], o["lamp_power"] = [[12.6, 7.4], [34.2, 7.5], [56.0, 7.4], [66.4, 2.6]], 130.0

    s["lights"] = [light("area", [x, 1.9, 0.5], WARM, 150 if power else 0, 2.0 if power else 0.0, 7.0, look_at=[x, 0.4, 4.6], size=5.0) for x, _, _, _, power, _ in STALLS if power]        # what falls out of the stalls
    s["lights"] += [
        light("area", [45.5, 1.9, 0.5], GROW, 200, 2.2, 8.0, look_at=[45.5, 0.4, 4.8], size=5.0),
        light("area", [30.5, 1.6, 0.4], WARM, 110, 1.6, 6.0, look_at=[30.5, 0.2, 4.0], size=1.4),
        light("point", [SUNK, -0.5, -2.2], [0.5, 1.0, 0.75], 300, 1.2, 8.0, radius=0.6, unseen=True),                                      # under water, still lit
        light("area", [38.0, 1.8, 11.6], LAMP, 90, 1.0, 7.0, look_at=[38.0, 0.4, 7.0], size=3.0), light("area", [64.0, 1.9, 11.6], LAMP, 110, 1.0, 8.0, look_at=[64.0, 0.4, 7.0], size=4.0),
        light("spot", [71.6, 2.5, 2.6], COLD, 9000, 3.0, 30.0, look_at=[50.0, 0.2, 8.8], spot_angle=44, radius=0.08, shadow=3.0, unseen=True),      # a searchlight on the Muntplein, stood on the ground: in at the end of the market and low over the sheets
        light("spot", [-4.2, 5.0, 8.2], COLD, 5200, 3.5, 20.0, look_at=[9.0, 0.2, 6.0], spot_angle=64, radius=0.1, shadow=3.0, unseen=True),      # its lamps, in his face
        light("spot", [66.0, 9.8, 0.6], COLD, 1800, 0.0, 26.0, look_at=[52.0, 4.6, 12.0], spot_angle=56, radius=0.08, unseen=True), light("spot", [30.0, 9.8, 0.6], COLD, 1800, 0.0, 26.0, look_at=[16.0, 4.6, 12.0], spot_angle=56, radius=0.08, unseen=True),      # raking along the houses
        light("area", [-9.0, 3.0, 2.0], [0.08, 0.28, 1.0], 420, 1.0, 16.0, look_at=[2.0, 1.0, 5.0], size=2.0, unseen=True),
        light("point", [71.5, 3.0, 4.0], [1.0, 0.4, 0.1], 300, 1.4, 14.0, radius=0.5, flicker=True, unseen=True),                              # the wreck burning on the Muntplein
    ]
    s["lights"] += [light("point", [x, 0.3, z], CANDLE, 14, 0.9, 4.0, radius=0.12, flicker=True, unseen=True) for x, z in ((15.4, 8.3), (19.6, 8.3), (27.0, 8.2), (31.4, 9.4), (38.2, 8.3), (42.6, 8.3), (50.6, 8.2), (63.0, 8.3), (66.2, 8.3))]
    for x, z, tx, tz, power in ((72.0, 8.6, 63.0, 5.0, 380.0), (50.0, 9.6, 58.0, 5.0, 380.0), (54.0, 7.0, 46.0, 5.0, 380.0), (28.0, 7.6, 37.0, 5.0, 380.0), (36.0, 7.2, 27.0, 5.0, 380.0), (10.0, 7.6, 18.0, 5.0, 380.0), (18.0, 7.0, 9.0, 5.0, 380.0)):
        s["lights"].append(dict(light("area", [x, 4.2, z], [0.8, 0.87, 1.0], 0.0, 0.0, 14.0, look_at=[tx, 1.0, tz]), people_power=power))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 44, "cloud": [[0.005, 0.0095, 0.0165], [0.024, 0.036, 0.052]], "glow": [[270, 0.8, [0.5, 0.17, 0.05]], [90, 0.4, [0.3, 0.06, 0.14]]], "moon": [100, 0.42], "light": 0.95}}
    s["render"] = {"exposure": 1.05, "reach": 64.0, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 22.0, "depth": 170.0, "strength": 0.34}},
                   "air": 0.002, "air_box": [[0.4, 0.05, 0.4], [69.5, 8.6, 11.6]]}
    s["fx"] = [{"kind": "strobe", "pos": [-5.6, 3.1, 1.6], "color": [0.1, 0.3, 1.0], "rate": 1.55, "seed": 71}]

    zoned = lambda i, pos, look, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": look, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        zoned("a", [74.4, 1.5, 9.7], [54.0, 1.5, 4.4], 46, [56.6, 0.0], [W, D]),              # in: the aisle, all its candles
        zoned("b", [66.6, 1.3, 7.0], [50.0, 1.5, 3.2], 46, [44.4, 0.0], [58.0, D]),            # the stall that went down, its lamps on
        zoned("c", [28.6, 1.2, 6.2], [44.0, 1.5, 4.2], 48, [34.6, 0.0], [45.8, D]),           # back the way he came: the wreck burning at the end of it
        zoned("d", [44.6, 2.2, 6.9], [28.0, 0.9, 4.4], 46, [24.6, 0.0], [36.0, D]),           # stall four, and the flat sheets
        zoned("e", [8.4, 1.3, 3.4], [24.0, 1.0, 7.0], 48, [14.6, 0.0], [26.0, D]),            # over the bags: the row that got up
        zoned("f", [22.4, 2.3, 6.9], [4.0, 1.2, 4.6], 46, [0.0, 0.0], [16.0, D]),             # the end of it
    ]
    interactable(s, "stalls", pos=[19.0, 1.0, 1.6], radius=1.7)
    interactable(s, "koningsplein", pos=[5.0, 1.0, 5.4], radius=1.8)
    interactable(s, "kraam", pos=[32.3, 1.0, 1.0], radius=1.1)
    if not any(i["id"] == "opgebaard" for i in s["interactables"]):
        s["interactables"] += [{"id": "opgebaard", "kind": "examine", "pos": [42.0, 0.6, 7.9], "radius": 1.9,
                                "text": "Thirty of them, heads to the houses, a number on a string at every foot. The army laid them out. The flower sellers did the rest. Fourteen of the sheets are lying flat."}]
    for i, p in (("tussen_de_kramen", [48.4, 0.0, 4.6]), ("op_de_kade", [15.6, 0.0, 5.4])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
                e.pop("pos0", None)
    s["dead"] = []
    s["spawns"]["from_bloemenkraam"]["pos"] = [30.5, 0.0, 1.0]
    return s


house.MAKERS["bloemenmarkt"] = bloemenmarkt

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["bloemenmarkt"])
