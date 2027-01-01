# damned_waters/tools/citygen/souvenirwinkel.py
"""Purpose: Souvenirs Klompen on the Damrak, laid out and dressed to docs/art_direction.md. Clogs by the hundred hang in pairs on strings from
the beams, toes down. A display lamp has been knocked over and still burns on the floor under them, and what it throws on the wall is a crowd,
hanged by the heels of its shoes. Reads the room's file for its story, replaces its set, writes it to DW_ROOMS. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/souvenirwinkel.py

ELI5: a mobile over a cot, lit from the wrong side.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose

W, D, H = 9.0, 7.95, 3.7
DOOR, BACK = 5.445, 1.4              # z of the way in (east wall) and of the stockroom's door (west wall)
LIES = 0.01                          # m: the water still on the floor
LAMP = (5.75, 0.24, 4.5)             # the lamp on the floor
WARM, STREET = [1.0, 0.68, 0.38], [0.62, 0.78, 1.0]
PINE = {"manor": "wood", "ph": "dark_wood", "tint": [0.66, 0.5, 0.34], "gloss": 0.35, "bloom": 0.4, "scale": 0.9, "rot": 1.5708, "bevel": 0.003}


def souvenirwinkel(s):
    s["_file"] = ("damned_waters/game/data/rooms/souvenirwinkel.json \u2014 RoomSpec for Souvenirs \u00b7 Klompen (the city, district 6: Damrak): a souvenir shop, clogs by the hundred hanging from its beams over a lamp that has "
                  "fallen and still burns; snow globes, cheeses, postcards; the stockroom behind. Its front wall is the street's shopfront (\"facade\": the street builds it); its door is the street's. "
                  "Every business name is made up. Laid out by tools/citygen/souvenirwinkel.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="wood")
    s["manor"] = {"wainscot": 0.95, "crown": 3.2, "water": LIES, "paint": {"manor": "paint", "color": [0.045, 0.085, 0.15]}, "hanging": None, "plaster": {"manor": "lime"},
                  "beams": {"count": 7, "depth": 0.24, "width": 0.18, "corbels": False}, "floor": {"kind": "planks"}}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    bench = lambda x, z, yaw, w, h=0.9, d=0.62: {"type": "winkelbank", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d], "wood": dict(PINE, rot=0.0)}
    s["props"] = [
        loose("portaal", [W - 0.1, 0.0, DOOR], [1.37, 2.27, 0.24], -90),
        # ── over his head ──
        loose("klompenhemel", [4.4, 1.92, 1.55], [5.4, H - 0.3 - 1.92, 1.3], 0, count=34, seed=4, clear=[[-2.9, -0.15, 0.6]]),      # (close to the walls, so what they throw falls there and not on the ceiling)
        loose("klompenhemel", [1.35, 1.92, 4.1], [1.0, H - 0.3 - 1.92, 3.6], 0, count=20, seed=5),
        loose("klompenhemel", [4.9, 1.98, 3.7], [4.6, H - 0.3 - 1.98, 2.8], 0, count=30, seed=6, clear=[[0.85, 0.8, 0.8]]),
        # ── the rack, the lamp ──
        {"type": "klompenrek", "pos": [3.9, 0.0, 0.03], "yaw": 0, "size": [4.2, 1.65, 0.85], "gone": 1},
        {"type": "collider", "pos": [LAMP[0], 0.0, LAMP[2]], "yaw": 0, "size": [0.8, 0.4, 0.8]}, loose("spotje", [LAMP[0], 0.0, LAMP[2]], [0.2, 0.2, 0.3], 62, aim=34),
        # ── the counter ──
        bench(6.7, 7.1, 180, 2.6, 1.0, 0.66), {"type": "hero", "name": "kassa_winkel", "pos": [5.8, 1.0, 7.1], "yaw": 90, "collide": False}, loose("sneeuwbollen", [7.0, 1.0, 6.98], [1.3, 0.0, 0.3], 0, count=13, seed=2),
        bench(8.32, 2.3, -90, 4.1, 0.5, 0.9), loose("sneeuwbollen", [8.4, 0.5, 1.3], [1.3, 0.0, 0.5], -90, count=12, seed=5), loose("kazen", [8.4, 0.5, 2.7], [0.6, 0.0, 0.9], 0, count=5, seed=6), loose("klompen_los", [8.4, 0.5, 3.6], [0.5, 0.0, 0.8], 0, count=6, seed=9),      # (the window)
        # ── tables in the middle: globes, cheeses ──
        bench(3.0, 4.6, 8, 1.9, 0.74, 0.85), loose("sneeuwbollen", [3.0, 0.74, 4.72], [1.6, 0.0, 0.4], 8, count=15, seed=1), loose("kazen", [2.8, 0.74, 4.42], [0.9, 0.0, 0.2], 8, count=3, seed=7),
        {"type": "kaartenmolen", "pos": [0.95, 0.0, 6.95], "yaw": 0, "size": [0.46, 1.75, 0.46], "seed": 1}, {"type": "kaartenmolen", "pos": [7.3, 0.0, 0.6], "yaw": 0, "size": [0.46, 1.75, 0.46], "seed": 2, "turned": 40},
        {"type": "stelling", "pos": [3.6, 0.0, 7.6], "yaw": 180, "size": [2.8, 2.1, 0.5], "shelves": [0.12, 0.75, 1.4, 2.0], "stock": 0.55, "seed": 3},
        # ── on the floor ──
        loose("kazen", [2.2, 0.0, 6.0], [2.0, 0.0, 1.0], 0, count=6, seed=2), loose("kazen", [6.9, 0.0, 2.6], [1.2, 0.0, 1.0], 0, count=4, seed=3), loose("klompen_los", [4.6, 0.0, 3.0], [4.2, 0.0, 2.6], 0, count=20, seed=5), loose("klompen_los", [5.2, 0.0, 6.2], [3.6, 0.0, 1.0], 0, count=9, seed=6),
        loose("kaarten", [4.2, 0.0, 5.7], [4.4, 0.0, 1.6], 0, count=60, seed=1), loose("kaarten", [7.2, 0.0, 3.4], [1.6, 0.0, 2.4], 0, count=26, seed=2), loose("scherven", [7.9, 0.0, 3.2], [1.4, 0.0, 2.2], 0, count=500, seed=8),
        loose("papers", [2.0, 0.0, 2.6], [1.8, 0.02, 1.6], 0, count=6, seed=51), loose("flotsam", [7.6, LIES, 1.0], [1.6, 0.02, 1.0], 0, count=40, planks=0, seed=52), loose("flotsam", [1.0, LIES, 5.2], [1.0, 0.02, 1.8], 0, count=40, planks=0, seed=53),
        loose("dozen", [0.55, 0.0, 3.1], [0.7, 1.3, 1.2], 0, count=6, seed=4), solid(0.55, 3.1, 0.8, 1.4, 1.2), solid(0.55, 7.4, 1.1, 1.1),
    ]
    x, y, z = LAMP
    s["lights"] = [
        light("spot", [x, y, z], WARM, 1700, 5.0, 12.0, look_at=[2.4, 2.3, 1.2], spot_angle=128, blend=0.3, radius=0.02, unseen=True, shadow=2.6),             # the lamp on the floor, up through the clogs
        light("spot", [15.5, 3.6, -1.5], STREET, 30000, 5.0, 14.0, look_at=[4.6, 0.3, 5.2], spot_angle=40, radius=0.08, stand_in=[9.6, 2.5, 2.2], shadow=4.0, unseen=True),        # the lamps on the Damrak, through the window
        light("point", [x + 0.1, y + 0.3, z + 0.1], WARM, 150, 1.4, 7.0, radius=0.06, unseen=True),                                                                       # what spills round it
    ]
    s["world"] = {"color": [0.012, 0.015, 0.022], "strength": 0.9}
    s["render"] = {"exposure": 1.15, "air": 0.0025, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [8.15, 1.3, 7.3], [3.2, 1.55, 1.9], 58, [0.0, 0.0], [W, 4.7]),                  # under the clogs, at what they throw on the wall
        shot("b", [0.75, 1.65, 0.75], [5.0, 1.15, 5.7], 58, [0.0, 4.7], [W, D], 2),                 # from the stockroom's door, the clogs against the street
    ]
    interactable(s, "clogs", pos=[4.6, 1.0, 1.1], radius=1.4)
    interactable(s, "dressing_till", pos=[6.4, 1.0, 6.9], radius=1.2)
    if not any(i["id"] == "sneeuwbollen" for i in s["interactables"]):
        s["interactables"].append({"id": "sneeuwbollen", "kind": "examine", "pos": [3.0, 0.9, 4.6], "radius": 1.3,
                                   "text": "Snow globes. A row of canal houses standing in water up to their gables, and white stuff coming down on them for ever. Seven euro fifty."})
    s["dead"] = []
    return s


house.MAKERS["souvenirwinkel"] = souvenirwinkel

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["souvenirwinkel"])
