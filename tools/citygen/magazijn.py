# damned_waters/tools/citygen/magazijn.py
"""Purpose: the stockroom behind Souvenirs Klompen, laid out and dressed to docs/art_direction.md. Somebody lived up on the racking, above
the water, with a child: cartons for a stair, a bed of flattened boxes, a torch still burning whose light comes down through the mesh shelves
and bars the floor. The child's clogs, the pair missing from the shop, stand side by side at the foot of the stair. Reads the room's file for
its story, replaces its set, writes it to DW_ROOMS. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/magazijn.py

ELI5: a den on the top bunk, with the torch left on.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose

W, D, H = 4.0, 7.95, 3.6
DOOR = 1.4                           # z of the shop's door, on the east wall
LIES = 0.01                          # m: the water still on the floor
BED = 2.36                           # m: the shelf they slept on, out of the flood's reach
TORCH, NIGHT = [1.0, 0.84, 0.6], [0.6, 0.76, 1.0]


def magazijn(s):
    s["_file"] = ("damned_waters/game/data/rooms/magazijn.json \u2014 RoomSpec for Magazijn (the city, district 6: Damrak): the souvenir shop's stockroom: steel racking to the ceiling, a bed made on top of it above the "
                  "waterline, a stair of cartons, a torch still on, a child's clogs. Every business name is made up. Laid out by tools/citygen/magazijn.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"wainscot": 1.2, "crown": 3.12, "water": LIES, "paint": {"manor": "paint", "color": [0.1, 0.115, 0.1]}, "hanging": None, "plaster": {"manor": "lime"},
                  "beams": {"count": 4, "depth": 0.22, "width": 0.16, "corbels": False}, "floor": {"kind": "planks"}}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    s["props"] = [
        # ── the racking: the bed on the west one, stock on the east ──
        {"type": "stelling", "pos": [0.36, 0.0, 4.85], "yaw": 90, "size": [5.4, 3.2, 0.62], "shelves": [0.12, 0.85, 1.6, BED], "bare": [3], "stock": 0.8, "seed": 1},
        {"type": "stelling", "pos": [3.68, 0.0, 5.3], "yaw": -90, "size": [4.6, 2.5, 0.56], "shelves": [0.12, 0.8, 1.5, 2.2], "stock": 0.7, "seed": 2},
        loose("bovenbed", [0.36, BED + 0.012, 3.5], [2.0, 0.3, 0.6], 90), loose("beer", [0.5, BED + 0.012, 4.72], [0.3, 0.34, 0.3], 62),
        loose("zaklamp", [0.3, BED + 0.012, 5.05], [0.1, 0.1, 0.3], 66, aim=6), loose("dozen", [0.36, BED + 0.012, 7.2], [0.5, 0.7, 0.5], 0, count=2, seed=9, open=0.0),
        # ── the stair of cartons, the clogs at its foot ──
        loose("trapdozen", [1.0, 0.0, 3.3], [0.62, 1.7, 1.9], 180), solid(0.98, 3.3, 0.66, 1.95, 1.2),
        loose("kinderklompen", [1.08, 0.012, 4.5], [0.2, 0.1, 0.2], 90),
        # ── what came down ──
        {"type": "hero", "name": "steekwagen", "pos": [1.5, 0.0, 7.45], "yaw": 160, "collide": False}, solid(1.5, 7.45, 1.0, 0.8),
        loose("dozen", [2.9, 0.0, 0.42], [1.5, 1.1, 0.6], 0, count=7, seed=5), solid(3.0, 0.4, 1.6, 0.7), loose("dozen", [0.5, 0.0, 0.45], [0.7, 1.5, 0.6], 0, count=7, seed=6, open=0.1), solid(0.5, 0.4, 0.8, 0.7, 1.5),
        loose("klompen_los", [2.2, 0.0, 5.0], [1.4, 0.0, 3.6], 0, count=11, seed=7), loose("papers", [2.2, 0.0, 3.2], [1.4, 0.02, 2.4], 0, count=8, seed=61), loose("flotsam", [2.2, LIES, 6.4], [1.6, 0.02, 1.6], 0, count=40, planks=1, seed=62),
        loose("flotsam", [1.9, LIES, 1.3], [2.0, 0.02, 1.0], 0, count=30, planks=0, seed=63), loose("kaarten", [2.3, 0.0, 4.2], [1.2, 0.0, 2.0], 0, count=24, seed=4),
        loose("ehbo_kast", [0.7, 0.95, 6.75], [0.4, 0.5, 0.15], 90, ajar=70),
        loose("daklicht", [2.35, H - 0.26, 6.5], [1.0, 0.1, 1.3], 0),
    ]
    s["lights"] = [
        light("spot", [0.42, BED + 0.075, 5.1], TORCH, 1300, 4.4, 9.0, look_at=[2.7, 0.0, 5.0], spot_angle=86, blend=0.35, radius=0.012, unseen=True, shadow=2.4),       # the torch: down through the mesh it lies on
        light("point", [0.62, BED + 0.4, 4.6], TORCH, 45, 0.6, 3.5, radius=0.05, unseen=True),                                                                      # what it leaves round the bed
        light("spot", [2.35, H - 0.3, 6.5], NIGHT, 520, 2.4, 8.0, look_at=[2.3, 0.0, 5.9], spot_angle=110, blend=0.4, radius=0.12, unseen=True, shadow=2.4),             # the night, down through the rooflight
        light("spot", [3.7, 2.5, 1.0], NIGHT, 160, 1.0, 5.0, look_at=[1.2, 0.4, 1.6], spot_angle=90, blend=0.5, radius=0.1, unseen=True),                           # and over the shop's door
    ]
    s["world"] = {"color": [0.012, 0.015, 0.022], "strength": 0.9}
    s["render"] = {"exposure": 1.2, "air": 0.004, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [2.75, 1.5, 7.55], [1.5, 1.45, 2.2], 58, [0.0, 0.0], [W, 4.6]),                 # up the aisle: the bed, the stair, the door
        shot("b", [2.25, 1.75, 0.65], [1.75, 1.25, 6.2], 58, [0.0, 4.6], [W, D], 2),               # from the door, down it
    ]
    interactable(s, "first_aid_box", pos=[0.9, 1.1, 6.75], radius=1.0)
    if not any(i["id"] == "bovenbed" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "bovenbed", "kind": "examine", "pos": [1.5, 1.0, 3.2], "radius": 1.0,
             "text": "Cartons stacked for a stair, a bed on the top shelf where the water never came. Two hollows in the blanket, one of them small. The torch is still on, so they can't be long gone."},
            {"id": "kinderklompen", "kind": "examine", "pos": [1.3, 0.3, 4.5], "radius": 0.9,
             "text": "A child's clogs, painted with windmills, set side by side at the foot of the stair. The pair missing from the shop. You take your shoes off when you're home."}]
    s["dead"] = []
    return s


house.MAKERS["magazijn"] = magazijn

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["magazijn"])
