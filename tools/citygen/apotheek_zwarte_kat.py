# damned_waters/tools/citygen/apotheek_zwarte_kat.py
"""Purpose: Apotheek de Zwarte Kat, laid out and dressed to docs/art_direction.md: a chemist's that looks as it did in 1890,
because the customers like it; then the last customers of all came through. The theatre's light falls in from across the
street, the green cross with it, and somebody left the lamp on. Works as canal_house.py does (and through it).

  DW_ROOMS=<dir>/ python3 tools/citygen/apotheek_zwarte_kat.py

ELI5: the oldest shop in the street, the morning after a sale.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import LAMP, interactable, light, loose, ph

W, D, H = 9.45, 9.0, 4.0
GREEN, GOLD = [0.16, 1.0, 0.34], [1.0, 0.72, 0.4]
LIES = 0.012


def apotheek(s):
    s["_file"] = ("damned_waters/game/data/rooms/apotheek.json \u2014 RoomSpec for Apotheek de Zwarte Kat (the city, district 2: the Munt): an old chemist's off the Reguliersbreestraat, looted. "
                  "Its front wall is the street's (\"facade\": the street builds it); its door is the street's. Every business name is made up. Laid out by tools/citygen/apotheek_zwarte_kat.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble",
             manor={"wainscot": 1.05, "crown": 3.62, "water": LIES, "hanging": None, "paint": {"manor": "paint", "color": [0.055, 0.105, 0.078]}, "plaster": {"manor": "lime"},
                    "beams": {"count": 3, "depth": 0.2, "width": 0.2, "corbels": False}, "floor": {"kind": "marble", "slab": 0.45}, "film": {"manor": "film", "tint": [0.88, 0.89, 0.83], "ripple": 0.045, "mud": 0.008}})
    for k in ("ceiling_beams", "exterior"):
        s.pop(k, None)
    s["props"] = [
        loose("portaal", [5.4625, 0.0, 8.9], [1.405, 2.27, 0.24], 180),                                   # (the game hangs its door in it)
        {"type": "ladenkast", "pos": [4.72, 0.0, 0.3], "size": [5.2, 3.5, 0.55], "name": "ANNO 1784", "open": 12, "gone": 7, "seed": 4},
        {"type": "toonbank", "pos": [4.5, 0.0, 2.65], "size": [4.2, 1.0, 0.7]},
        {"type": "vitrine", "pos": [0.23, 0.0, 4.9], "yaw": 90, "size": [3.7, 2.5, 0.42], "broken": [1, 4], "seed": 1}, {"type": "vitrine", "pos": [9.22, 0.0, 5.6], "yaw": -90, "size": [3.1, 2.5, 0.42], "broken": [3, 4], "seed": 2},
        loose("ehbo_kast", [8.3, 1.25, 0.03], [0.5, 0.6, 0.17], 0, ajar=62),
        ph("gallinera_chair", [8.95, 0.0, 2.9], -80, 1.0, [0.55, 1.0, 0.55]), ph("gallinera_chair", [6.05, 0.0, 6.55], 150, 1.0, [0.55, 1.0, 0.55]),
        {"type": "sandbags", "pos": [3.0, 0.0, 8.3], "yaw": 4, "size": [2.6, 0.62, 0.45]}, {"type": "sandbags", "pos": [8.0, 0.0, 8.35], "yaw": -3, "size": [2.2, 0.62, 0.45]},
        loose("laatjes", [4.2, 0.0, 4.5], [3.4, 0.2, 1.4], 0, count=5, seed=2), loose("laatjes", [6.9, 0.0, 1.5], [0.9, 0.2, 0.9], 0, count=2, seed=3),
        loose("doosjes", [1.9, 0.0, 5.4], [3.0, 0.0, 3.2], 0, count=48, seed=1), loose("doosjes", [7.2, 0.0, 5.4], [3.2, 0.0, 3.2], 0, count=52, seed=2), loose("doosjes", [4.8, 0.0, 3.9], [3.4, 0.0, 1.6], 0, count=26, seed=3),
        loose("papers", [4.9, 0.0, 6.6], [3.6, 0.02, 2.4], 0, count=12, seed=31), loose("papers", [2.4, 0.0, 1.6], [1.4, 0.02, 1.0], 0, count=5, seed=32),
        loose("flotsam", [5.3, LIES, 7.9], [2.6, 0.02, 1.4], 0, count=70, planks=0, seed=33), loose("flotsam", [2.0, LIES, 7.2], [2.0, 0.02, 1.4], 0, count=40, planks=0, seed=34),
        ph("mantel_clock_01", [6.2, 1.0, 2.5], 172, 1.0),
    ]
    s["lights"] = [
        light("spot", [3.6, 3.0, 10.9], GOLD, 24000, 22, 14.0, look_at=[4.6, 0.6, 3.4], spot_angle=66, radius=0.1, shadow=3.0, unseen=True, people_power=7000),        # the marquee, in from across the street
        light("spot", [0.7, 3.5, 10.4], GREEN, 2600, 3.5, 11.0, look_at=[5.0, 0.4, 4.4], spot_angle=60, radius=0.1, unseen=True),                   # the shop's own cross
        light("point", [3.55, 1.32, 2.61], LAMP, 58, 2.0, 6.0, radius=0.05, unseen=True),                                                        # the lamp on the counter
        light("area", [0.7, 2.3, 4.9], [0.86, 1.0, 0.92], 0, 0.5, 4.0, look_at=[3.0, 0.6, 4.9], size=2.4, unseen=True),
        light("area", [8.7, 2.3, 5.6], [0.86, 1.0, 0.92], 0, 0.5, 4.0, look_at=[6.4, 0.6, 5.6], size=2.4, unseen=True),
        light("area", [4.7, 3.7, 4.6], [0.62, 0.76, 0.9], 50, 0.9, 9.0, look_at=[4.7, 0.0, 4.0], size=3.6, unseen=True),
        light("spot", [4.5, 3.4, 1.9], [0.75, 0.9, 1.0], 150, 0.0, 4.0, look_at=[4.72, 2.25, 0.2], spot_angle=34, radius=0.04, unseen=True),       # a cold edge on the cat
    ]
    s["world"] = {"color": [0.014, 0.019, 0.02], "strength": 0.9}
    s["render"] = {"exposure": 1.1, "air": 0.008, "bloom": {"threshold": 1.1, "strength": 0.32, "size": 0.55}}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [7.9, 1.4, 8.25], [5.2, 1.4, 1.0], 58, [0.0, 0.0], [W, 6.3]),                # the drawers, the cat in its niche, the lamp
        shot("b", [1.05, 2.55, 1.5], [5.7, 0.8, 7.9], 60, [0.0, 5.5], [W, D]),                  # in at the door, the street's gold behind him
        shot("c", [1.1, 1.7, 1.75], [8.4, 1.2, 1.35], 52, [3.8, 0.0], [W, 2.2], 2),              # behind the counter
    ]
    interactable(s, "ehbo_case", pos=[8.3, 1.5, 0.45], radius=1.1)
    interactable(s, "first_aid_counter", pos=[3.0, 1.02, 2.6], radius=1.0)
    interactable(s, "dispensary", pos=[4.4, 1.0, 1.0], radius=1.4, text="Two hundred drawers, and the only ones that are out have red labels. Whoever it was knew what they came for.")
    interactable(s, "back_door", pos=[0.9, 1.0, 0.35], radius=1.0)
    if not any(i["id"] == "zwarte_kat" for i in s["interactables"]):
        s["interactables"].append({"id": "zwarte_kat", "kind": "examine", "pos": [5.2, 1.6, 0.9], "radius": 1.3,
                                   "text": "The black cat. It's sat there since 1784, through eleven chemists. They took the morphine and left it exactly where it was."})
    for e in s["enemies"]:
        if e["id"] == "de_apotheker":
            e["pos"] = [5.9, 0.0, 1.45]
    s["dead"] = []
    return s


house.MAKERS["apotheek"] = apotheek

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["apotheek"])
