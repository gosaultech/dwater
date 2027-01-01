# damned_waters/tools/citygen/drogist.py
"""Purpose: Drogisterij van der Linden on the Kalverstraat, laid out and dressed to docs/art_direction.md. The shop's gaper, a carved fool
with his mouth wide and his tongue out, hangs over the counter; people out of medicine have lit candles under him, and they throw him up the
wall and over the ceiling. In front of him the shelves have gone over like dominoes. Reads the room's file for its story, replaces its set,
writes it to DW_ROOMS. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/drogist.py

ELI5: a torch held under a face, by a whole congregation.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose

W, D, H = 9.0, 9.0, 3.9
DOOR = 6.18                          # z of the way in, on the east wall
LIES = 0.01                          # m: the water still on the floor
HEAD = (0.95, 3.7)                   # x, z of the gaper
FLAME = (1.62, 1.2, 3.62)            # where the candles' light comes from
CANDLE, STREET = [1.0, 0.56, 0.24], [0.62, 0.78, 1.0]
CREAM = {"manor": "paint", "color": [0.3, 0.29, 0.22]}


def drogist(s):
    s["_file"] = ("damned_waters/game/data/rooms/drogist.json \u2014 RoomSpec for Drogisterij van der Linden (the city, district 5: the Kalverstraat): a chemist's in cream and green; its carved gaper made a saint of, "
                  "candles under him, the shelves gone over like dominoes. Its front wall is the street's shopfront (\"facade\": the street builds it); its door is the street's. "
                  "Every business name is made up. Laid out by tools/citygen/drogist.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"wainscot": 1.25, "crown": 3.4, "water": LIES, "paint": {"manor": "paint", "color": [0.05, 0.12, 0.085]}, "hanging": None, "plaster": {"manor": "lime"}, "beams": {"count": 4, "depth": 0.22, "width": 0.2, "corbels": True},
                  "floor": {"kind": "marble", "slab": 0.42, "materials": [{"manor": "marble", "color": [0.46, 0.44, 0.38], "vein": [0.22, 0.2, 0.16], "rough": 0.12}, {"manor": "marble", "color": [0.05, 0.08, 0.06], "vein": [0.3, 0.32, 0.28], "veins": 0.6, "rough": 0.12}]}}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    wood = {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.33, 0.21], "gloss": 0.6, "scale": 0.9, "bevel": 0.002}
    rack = lambda z, lean, name, seed: {"type": "gondel", "pos": [5.0, 0.0, z], "yaw": 0, "size": [2.7, 1.55, 0.66], "lean": lean, "name": name, "seed": seed, "collide": False}
    s["props"] = [
        loose("portaal", [W - 0.1, 0.0, DOOR], [1.58, 2.27, 0.24], -90),
        # ── the saint, his counter, his candles ──
        loose("gaper", [HEAD[0], 1.72, HEAD[1]], [1.0, 1.36, 1.3], 84),
        {"type": "winkelbank", "pos": [1.75, 0.0, 3.7], "yaw": 90, "size": [3.4, 1.0, 0.72], "wood": wood},
        loose("altaar", [1.66, 1.002, 3.7], [1.5, 0.0, 0.42], 90, count=26, seed=1), loose("altaar", [2.45, 0.0, 3.75], [1.7, 0.0, 0.38], 90, count=20, seed=2), solid(2.42, 3.75, 0.46, 1.7, 0.3),
        solid(0.95, 2.2, 1.0, 0.3), solid(0.95, 5.25, 1.0, 0.3),                      # (nobody goes behind it: that's his)
        {"type": "hero", "name": "kassa_winkel", "pos": [1.72, 1.0, 5.05], "yaw": -160, "collide": False}, loose("noveenkaarsen", [2.75, 0.0, 2.35], [0.6, 0.2, 0.7], 0, count=6, seed=3, power=0),
        # ── the wall behind, and the side walls: brown bottles ──
        {"type": "drogistkast", "pos": [0.02, 0.0, 1.35], "yaw": 90, "size": [2.5, 2.9, 0.34], "seed": 1, "paint": CREAM}, {"type": "drogistkast", "pos": [0.02, 0.0, 6.1], "yaw": 90, "size": [2.5, 2.9, 0.34], "seed": 2, "paint": CREAM},
        {"type": "drogistkast", "pos": [5.2, 0.0, 0.02], "yaw": 0, "size": [3.8, 2.9, 0.34], "seed": 3, "paint": CREAM, "full": 0.35}, {"type": "drogistkast", "pos": [4.6, 0.0, D - 0.02], "yaw": 180, "size": [4.4, 2.9, 0.34], "seed": 4, "paint": CREAM, "full": 0.45},
        # ── the shelves, gone over one into the next ──
        rack(1.3, 17, "ZEEP", 1), rack(2.3, 31, "HOEST", 2), rack(3.3, 46, "VERBAND", 3), rack(4.35, 72, "BABY", 4), solid(5.0, 3.35, 2.7, 4.9, 1.5),
        # ── what flew off them ──
        loose("flesjes", [5.0, 0.0, 6.9], [3.0, 0.0, 1.2], 0, count=110, seed=1), loose("flesjes", [3.2, 0.0, 5.4], [1.2, 0.0, 2.4], 0, count=70, seed=2), loose("flesjes", [7.1, 0.0, 3.6], [1.2, 0.0, 3.6], 0, count=80, seed=3), loose("flesjes", [2.9, 0.0, 1.4], [1.4, 0.0, 1.4], 0, count=40, seed=4), loose("flesjes", [7.2, 0.0, 6.4], [1.6, 0.0, 1.0], 0, count=40, seed=6),
        loose("scherven", [5.2, 0.0, 6.9], [3.4, 0.0, 1.4], 0, count=600, seed=14), loose("scherven", [7.9, 0.0, 2.4], [1.2, 0.0, 2.8], 0, count=500, seed=15), loose("papers", [3.4, 0.0, 7.6], [2.2, 0.02, 1.2], 0, count=8, seed=81),
        loose("flotsam", [7.6, LIES, 8.0], [1.8, 0.02, 1.0], 0, count=50, planks=0, seed=82), loose("flotsam", [1.4, LIES, 7.9], [1.4, 0.02, 1.0], 0, count=40, planks=0, seed=83),
        # ── the window ──
        {"type": "winkelbank", "pos": [8.35, 0.0, 2.7], "yaw": -90, "size": [4.6, 0.5, 0.85], "wood": wood}, loose("flesjes", [8.35, 0.5, 2.7], [0.6, 0.0, 3.4], 0, count=50, seed=5),
    ]
    x, y, z = FLAME
    s["lights"] = [
        light("spot", [x, y, z], CANDLE, 900, 4.2, 9.0, look_at=[0.0, 3.0, 3.8], spot_angle=150, blend=0.3, radius=0.03, unseen=True, shadow=1.2, people_power=1400),             # the candles on the counter, up under his chin
        light("point", [2.6, 0.32, 3.75], CANDLE, 170, 1.6, 7.0, radius=0.05, unseen=True, people_power=600),                                                                   # the ones on the floor
        light("spot", [14.4, 3.5, 0.2], STREET, 30000, 5.0, 14.0, look_at=[4.2, 0.4, 5.2], spot_angle=40, radius=0.08, stand_in=[9.6, 2.5, 2.8], shadow=4.0, unseen=True),       # the army's lamp in the Kalverstraat, along the shelves
    ]
    s["world"] = {"color": [0.012, 0.015, 0.022], "strength": 1.0}
    s["render"] = {"exposure": 1.15, "air": 0.0025, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [3.75, 1.5, 8.15], [2.15, 1.52, 3.0], 58, [0.0, 0.0], [6.7, 5.0]),                  # past the fallen shelves, to the saint
        shot("b", [0.95, 1.75, 1.0], [5.2, 1.05, 6.8], 58, [0.0, 5.0], [W, D], 2),                  # past his ear, to the door
        shot("c", [7.45, 1.55, 8.4], [6.7, 1.05, 2.4], 56, [6.7, 0.0], [W, 5.0], 3),               # along the window, the dominoes end on
    ]
    interactable(s, "gaper", pos=[2.6, 1.0, 3.6], radius=1.3)
    interactable(s, "dressing_shelf", pos=[5.2, 0.3, 6.6], radius=1.0)
    interactable(s, "dressing_counter", pos=[1.9, 1.02, 5.2], radius=1.0)
    interactable(s, "first_aid_back", pos=[7.2, 0.0, 0.9], radius=0.9)
    for i in s["interactables"]:
        if i["id"] == "gaper":
            i["text"] = "The gaper, the chemist's carved fool, tongue out for his pill, eyes rolled up. Someone has hung a rosary on him. Someone else lit the first candle, and then there was a queue."
    s["dead"] = []
    return s


house.MAKERS["drogist"] = drogist

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["drogist"])
