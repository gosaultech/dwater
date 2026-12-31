# damned_waters/tools/citygen/metro_rokin.py
"""Purpose: the ticket hall of the metro under the Rokin, laid out and dressed to docs/room_standard.md. The escalators run down into black
water, up to the third step, and the station's lamps are still on under it: the light in here comes up out of the water, in a net, over the
ceiling. At the head of the stairs stand nine pairs of shoes, side by side, and a lantern somebody left for them. Reads the room's file for
its story (ids, texts, items, who's in it), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins
canal_house.MAKERS. The pieces are tools/blender/metrohal.py's, the walls zakelijk.py's.

  DW_ROOMS=<dir>/ python3 tools/citygen/metro_rokin.py

ELI5: an indoor pool at night with only the underwater lamps on, and everybody's shoes along the edge.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph

W, D, H = 16.0, 9.95, 5.0
DOOR = 4.1958                        # the way in from the street (z, on the west wall)
WELL = (8.0, 1.2, 8.8)               # the stairs down: from this x to the east wall, between these z
BRIM = -0.5                          # how far under the floor the water stands: the third step
GATES = 6.75                         # x of the gate line
ROW = (8.0, 7.85)                    # the shoes
WATER, STREET, FLAME = [0.62, 1.0, 0.86], [0.62, 0.78, 1.0], [1.0, 0.56, 0.24]


def metro_rokin(s):
    s["_file"] = ("damned_waters/game/data/rooms/metro_rokin.json \u2014 RoomSpec for Metrostation Rokin (the city, district 3: Rokin): the way down to the metro under Rokin: ticket machines, the gate line shut on red, and "
                  "beyond it the escalators, stopped, running down into water that has risen to the third step, its lamps still on under there. Not this way: Centraal. Its front wall is the street's shopfront (\"facade\": "
                  "the street builds it); its door is the street's. Every business name is made up. Laid out by tools/citygen/metro_rokin.py.")
    s.update(style="zakelijk", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    x0, z0, z1 = WELL
    s["manor"] = {"dado": 3.7, "water": 0.006, "water_box": [[0.0, 0.0], [x0 - 0.28, D]], "front_top": 3.86, "floor_rects": [[0.0, 0.0, x0 - 0.3, D]],
                  "tile": {"manor": "tegel", "size": [0.9, 0.45], "color": [0.3, 0.33, 0.31], "gap": 0.004}, "wall": {"manor": "beton"}, "trim": {"color": [0.03, 0.032, 0.036], "rough": 0.4, "metal": 0.5, "noise": 0.3, "bevel": 0.0},
                  "floor": {"slab": 0.6, "materials": [{"manor": "terrazzo", "color": [0.045, 0.046, 0.05]}, {"manor": "terrazzo", "color": [0.058, 0.059, 0.062]}]},
                  "ceiling": {"beams": 5, "along": "x", "drop": 0.34, "wide": 0.3, "material": {"manor": "beton"}, "pipes": [[2.0, 0.07], [2.22, 0.03], [7.9, 0.09]]}}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    machine = lambda x, on: {"type": "kaartautomaat", "pos": [x, 0.0, 0.34], "yaw": 0, "size": [0.82, 1.85, 0.6], "on": on}
    side = {"manor": "tegel", "size": [0.9, 0.45], "color": [0.3, 0.33, 0.31], "gap": 0.004}
    hero = lambda name, x, z, yaw, y=0.0, **k: {"type": "hero", "name": name, "pos": [x, y, z], "yaw": yaw, "collide": False, **k}
    s["props"] = [
        # ── the stairs down, the walls either side of them ──
        loose("roltrapput", [x0, 0.0, (z0 + z1) / 2], [z1 - z0, H, W - x0 - 0.1], -90, brim=BRIM, seed=7),
        *[loose("block", [(x0 + W) / 2, 0.0, z], [W - x0, H, w], 0, material=side) for z, w in ((z0 / 2 - 0.01, z0 - 0.02), ((z1 + D) / 2 + 0.01, D - z1 - 0.02))],
        loose("metronaam", [x0 - 0.17, 4.28, 5.0], [5.2, 0.62, 0.05], -90, text="ROKIN", slipped=3),
        solid(GATES, D / 2, 1.5, D, 1.2),
        # ── the gates, shut; one wing pulled off ──
        loose("poortjes", [GATES, 0.0, D / 2], [D - 0.04, 1.02, 1.35], -90, lanes=9, broken=[5], seed=3, ajar={"5": 74}),
        # ── what they left at the edge ──
        loose("schoenenrij", [ROW[0], 0.003, ROW[1]], [1.75, 0.0, 0.3], -90, pairs=5, seed=5), loose("schoenenrij", [ROW[0], 0.003, 2 * 5.0 - ROW[1]], [1.75, 0.0, 0.3], -90, pairs=5, seed=8), hero("hurricane_lamp", ROW[0] - 0.3, 7.2, 30), loose("bulb", [ROW[0] - 0.3, 0.13, 7.2], [0.03, 0.07, 0.03], 0, color=[1.0, 0.5, 0.16], strength=40.0),
        # ── the machines ──
        machine(1.5, False), machine(2.42, False), machine(3.34, True),
        loose("bank", [2.35, 0.0, 7.75], [2.4, 0.46, 0.5], 172), solid(2.0, 8.6, 3.9, 2.2, 0.5),
        loose("jerseyblok", [0.62, 0.0, 6.6], [2.0, 0.85, 0.6], 88), solid(0.62, 6.6, 0.7, 2.1),
        loose("koffers", [4.9, 0.0, 8.9], [2.2, 0.7, 1.2], 12, count=5, seed=23), solid(4.9, 9.1, 2.4, 1.4, 0.7),
        ph("wheelchair_01", [5.15, 0.0, 1.0], 148, 1.0, [0.7, 0.9, 0.9]), ph("security_camera_01", [0.4, 3.6, 0.3], 135, 1.0), ph("lifebuoy", [5.5, 0.02, 6.6], 20, 1.0),
        loose("paraplus", [4.4, 0.0, 6.9], [0.4, 0.0, 0.4], 0, count=0, put=[[0.0, 0.0, 40, 107, 0.42, 1.0, ""]]),
        # ── what the water left ──
        loose("papers", [3.6, 0.0, 5.4], [3.4, 0.02, 3.4], 0, count=16, seed=51), loose("papers", [2.4, 0.0, 2.2], [3.0, 0.02, 1.8], 0, count=9, seed=52),
        loose("flotsam", [5.0, 0.006, 4.4], [2.2, 0.02, 5.0], 0, count=90, planks=0, seed=53), loose("flotsam", [1.2, 0.006, 5.6], [1.8, 0.02, 2.4], 0, count=50, planks=0, seed=54),
        loose("flotsam", [8.75, BRIM + 0.01, 5.0], [0.7, 0.02, 6.6], 0, count=60, planks=0, seed=55),
    ]
    s["lights"] = [
        light("spot", [11.4, -0.75, 4.4], WATER, 6000, 4.0, 16.0, look_at=[4.6, 4.4, 4.9], spot_angle=104, blend=0.5, radius=0.02, shadow=3.0, unseen=True, stand_in=[8.6, 0.2, 4.6], water={"scale": 9.0, "depth": 0.7}, people_power=2600),     # the station's lamps, up through the water
        light("spot", [13.6, -0.8, 6.4], WATER, 900, 0.0, 9.0, look_at=[15.8, 2.6, 4.6], spot_angle=130, blend=0.6, radius=0.03, unseen=True, water={"scale": 6.0, "depth": 0.85, "seed": 3.0}),                                         # and on the wall over it
        light("spot", [-7.0, 3.6, 8.6], STREET, 30000, 6.0, 14.0, look_at=[4.6, 0.6, 2.4], spot_angle=36, radius=0.1, stand_in=[-1.2, 2.8, 6.6], shadow=5.0, unseen=True, people_power=12000),                                          # the army's lamp on the Rokin
        light("point", [ROW[0] - 0.3, 0.2, 7.2], FLAME, 60, 1.0, 4.0, radius=0.02, flicker=True, unseen=True),                                                                                                                 # the lantern
    ]
    s["world"] = {"color": [0.01, 0.013, 0.015], "strength": 0.6}
    s["render"] = {"exposure": 1.1, "air": 0.004, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = [{"kind": "flicker", "pos": [ROW[0], 0.3, 7.25], "amount": 0.2, "radius": 2.5, "seed": 9}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [0.4, 1.6, 9.65], [7.0, 1.12, 2.0], 57, [0.0, 0.0], [6.4, D]),                 # across the hall to the light under the stairs
        shot("b", [12.0, 1.5, 8.1], [6.5, 0.2, 5.9], 50, [4.3, 0.0], [6.4, D], 2),                 # from over the water, up the escalators: the shoes, and him behind the gates
    ]
    s.pop("floor_holes", None)
    s["pits"] = [[WELL[0], WELL[1], W, WELL[2]]]                     # where the street's slab stops (house.dug)
    interactable(s, "escalators", pos=[6.0, 1.0, 4.975], radius=1.6)
    interactable(s, "dressing_machines", pos=[3.95, 0.0, 1.2], radius=0.9)
    if not any(i["id"] == "schoenen" for i in s["interactables"]):
        s["interactables"].append({"id": "schoenen", "kind": "examine", "pos": [6.0, 0.6, 7.0], "radius": 1.0,
                                   "text": "Ten pairs of shoes along the top step, laces tucked in. A child's among them. Someone left a lantern burning so they could find them again."})
    for e in s["enemies"]:
        if e["id"] == "op_de_roltrap":
            e["pos"] = [4.6, 0.0, 4.4]
    s["dead"] = []
    s.pop("materials", None)
    return s


house.MAKERS["metro_rokin"] = metro_rokin

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["metro_rokin"])
