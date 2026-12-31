# damned_waters/tools/citygen/kalversteeg.py
"""Purpose: the Kalversteeg, laid out and dressed to docs/art_direction.md: the lane behind the restaurants, from the Kalverstraat along the
Singel to Muntplein. A kitchen's back door stands propped open and its light falls straight across the only way through; inside, a pan is
still on the flame. Reads the room's file for its story (ids, texts, items), replaces its set, and writes it to DW_ROOMS (or over the game's
own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/kalversteeg.py

ELI5: the one lit window in a dark alley, and you have to walk through it.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph
from thorbeckeplein import WATER, hero

W, D = 20.8, 3.4
KITCHEN, WIDE = 9.2, 3.2                 # the middle of the back door (x), and the strip of wall it stands in
WARM, COLD, BLUE = [1.0, 0.72, 0.42], [0.72, 0.86, 1.0], [0.2, 0.42, 1.0]
BRICK = {"ph": "medieval_red_brick", "tint": [0.5, 0.43, 0.4]}


def kalversteeg(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/kalversteeg.json \u2014 RoomSpec for Kalversteeg (the city, district 5: the Kalverstraat): the narrow lane from the Kalverstraat along the Singel's quay through to Muntplein: "
                  "a restaurant's back door propped open, its kitchen's light across the wet stones, a pan burning dry on the gas; the flower market's stalls across the water. Every business name is made up. "
                  "Laid out by tools/citygen/kalversteeg.py. Outdoor: no walls or roof of its own (street.py, city.py and steeg.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    clinker = {"ph": "herringbone_brick", "tint": [0.36, 0.335, 0.33], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    o["ground"] = [{"name": "alley", "min": [0.0, 0.0], "max": [W, 3.2], "y": -0.012, "swell": 0.03, "material": clinker}, {"name": "quay_stone", "min": [0.0, 3.2], "max": [W, 3.7], "y": 0.02, "material": kerb},
                   {"name": "under_n", "min": [0.0, -12.0], "max": [W, 0.0], "y": -0.07, "material": clinker}]
    base = {"facing": "south", "storeys": [4.0, 3.2, 3.0, 2.8], "gable": "cornice", "lit": 0.05, "z": 0.0, "stoop": 0.0, "lean": 0.0}
    o["facades"] = [dict(base, seed=1395, x0=0.0, x1=KITCHEN - WIDE / 2, bays=2, door_bay=1, brick="dark_brick_wall", tint=[0.62, 0.58, 0.55], fine={"arch": "segment", "stone": False, "pipe": ["r"], "drawn": 0.6, "broken": 0.2, "pipe_gone": None}),
                    dict(base, seed=1396, x0=KITCHEN + WIDE / 2, x1=W, bays=3, door_bay=2, brick="red_brick_03", tint=[0.52, 0.47, 0.44], fine={"arch": "flat", "stone": True, "pipe": ["l"], "drawn": 0.6, "broken": 0.24, "pipe_gone": 1, "lit": {"4": ["small_empty_room_2", 0.3]}})]
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, 3.2]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    bike = lambda x, z, yaw, roll=0.0: loose("bike", [x, -0.02 + (0.05 if roll else 0), z], [1.8, 1.1, 0.5], yaw, **({"roll": roll} if roll else {}))
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    box = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    s["props"] = [
        # ── the kitchen ──
        {"type": "achterdeur", "pos": [KITCHEN, 0.0, 0.0], "yaw": 0, "size": [WIDE, 13.0, 3.2], "brick": BRICK, "hang": -1, "open": 122, "stove": 0.25, "collide": False},
        {"type": "brander", "pos": [KITCHEN + 0.02, 0.925, -2.95], "yaw": 0, "size": [0.3, 0.3, 0.3], "collide": False}, {"type": "afzuigkanaal", "pos": [KITCHEN + 1.2, 0.0, 0.0], "yaw": 0, "size": [0.46, 12.6, 0.4], "from": 2.9, "collide": False},
        box(KITCHEN - 0.95, 0.42, 0.9, 0.8, 1.6), ph("plastic_crate_02", [KITCHEN - 1.0, 0.0, 0.98], 14), ph("plastic_crate_02", [KITCHEN - 1.02, 0.29, 1.0], 22), box(KITCHEN - 1.0, 1.0, 0.6, 0.45, 0.6),
        # ── put out for the van ──
        {"type": "bierfusten", "pos": [5.6, 0.0, 0.55], "yaw": 0, "size": [1.3, 0.6, 0.9], "count": 6, "seed": 3}, hero("wheelie_bin", [3.7, 0.0, 0.5], -90, [0.6, 1.1, 0.7]), hero("wheelie_bin", [2.9, 0.0, 0.55], -78, [0.6, 1.1, 0.7]),
        ph("trashbag", [4.4, 0.0, 0.55], 50), ph("trashbag", [4.55, 0.0, 0.95], 140, 0.9), box(4.45, 0.7, 0.6, 0.8, 0.5), ph("wooden_crate_01", [12.0, 0.0, 0.42], 6, size=[0.9, 0.5, 0.6]), ph("wooden_crate_02", [12.05, 0.45, 0.44], 20), ph("cardboard_box_01", [12.9, 0.0, 0.5], 40),
        ph("wooden_stool_01", [10.5, 0.0, 0.62], 30, size=[0.36, 0.5, 0.36]), ph("can_rusted", [10.5, 0.5, 0.6], 0),        # (where the cook smoked)
        bike(16.6, 0.5, 178), bike(17.9, 0.55, 172), bike(1.4, 2.75, 4, 74), bike(14.4, 2.8, 186),
        {"type": "railing", "pos": [W / 2, 0.0, 3.3], "yaw": 0, "size": [W, 1.0, 0.1]}, ph("lifebuoy", [7.6, 0.55, 3.24], 180),
        drift(3.4, 2.0, 4.4, 1.8, 21), drift(8.6, 2.2, 4.0, 1.8, 22, 6), drift(14.0, 1.8, 4.6, 1.8, 23, -5), drift(18.8, 2.0, 3.4, 1.8, 24),
    ]
    o["lamps"], o["lamp_power"] = [], 0.0

    s["lights"] = [
        light("spot", [KITCHEN + 0.1, 2.42, -2.1], WARM, 2600, 6.0, 9.0, look_at=[KITCHEN - 0.05, 0.0, 2.3], spot_angle=100, blend=0.4, radius=0.06, stand_in=[KITCHEN, 2.1, -0.5], shadow=3.0, unseen=True, people_power=900),     # the kitchen's lamp, out through the door and across the stones
        light("point", [KITCHEN - 0.2, 2.3, -1.6], WARM, 90, 1.0, 6.0, radius=0.05, unseen=True),                           # and what it does to the tiles
        light("point", [KITCHEN + 0.02, 1.0, -2.9], BLUE, 5, 0.2, 2.0, radius=0.03, unseen=True),                          # the gas
        light("spot", [27.0, 4.6, 3.0], COLD, 5200, 2.4, 30.0, look_at=[11.0, 0.4, 1.4], spot_angle=34, blend=0.5, radius=0.08, stand_in=[21.6, 3.6, 2.7], shadow=4.0, unseen=True),      # Muntplein, down the lane at him
        light("spot", [-3.6, 5.4, 6.0], COLD, 2400, 1.0, 16.0, look_at=[5.0, 1.8, 0.0], spot_angle=46, blend=0.6, radius=0.08, unseen=True),       # the Singel end, raking the brick
    ]
    for shot, x, z, tx, tz, power in (("a", 0.4, 2.4, 7.0, 1.6, 220.0), ("k", 11.6, 2.8, 9.0, 1.6, 70.0), ("b", 8.4, 2.6, 15.0, 1.6, 220.0)):
        s["lights"].append(dict(light("area", [x, 3.6, z], [0.8, 0.87, 1.0], 0.0, 0.0, 12.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))
    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 31, "cloud": [[0.006, 0.0095, 0.016], [0.028, 0.035, 0.05]], "glow": [[90, 1.0, [0.8, 0.26, 0.08]], [60, 0.4, [0.5, 0.17, 0.06]]], "moon": [100, 0.5], "light": 0.7}}
    s["render"] = {"exposure": 1.1, "reach": 64.0, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 18.0, "depth": 150.0, "strength": 0.3}}, "air": 0.004, "air_box": [[-4.0, 0.05, 0.05], [28.0, 8.0, 3.6]]}
    s["fx"] = [{"kind": "flicker", "pos": [KITCHEN, 1.4, -1.4], "radius": 4.0, "amount": 0.14, "seed": 9}]
    zoned = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        zoned("a", [-3.4, 1.35, 2.55], [10.0, 1.6, 1.1], 40, [0.0, 0.0], [7.7, D]),                  # in: drums, bins, and the light across the way
        zoned("k", [13.2, 1.5, 3.05], [8.6, 1.15, -0.9], 50, [7.7, 0.0], [10.2, D], 2),               # in it; the pan
        zoned("b", [5.7, 1.4, 2.7], [20.8, 2.0, 1.2], 42, [10.2, 0.0], [W, D]),                      # on, to Muntplein
    ]
    interactable(s, "kitchen", pos=[KITCHEN, 1.0, 1.1], radius=1.2)
    s["dead"] = []
    return s


house.MAKERS["kalversteeg"] = kalversteeg

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["kalversteeg"])
