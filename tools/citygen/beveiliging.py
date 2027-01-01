# damned_waters/tools/citygen/beveiliging.py
"""Purpose: the guards' room of department store de Zwerm, behind the staff's door, laid out and dressed to docs/art_direction.md: a wall
of tube screens, most of them snow, one of them the flooded second floor with something walking through it; the chair a guard pushed back,
his coat still on it, its shadow thrown down the room by the brightest screen; the cabinet with the batons gone. Reads the room's file for
its story (ids, texts, items), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/beveiliging.py

ELI5: somebody left the television on, and the programme is about you.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph

W, D, H = 5.0, 8.0, 3.0
LIES = 0.01                              # m: the water still on the floor
WALL = {"grid": (5, 3), "w": 4.0, "h": 2.32, "from": 0.8, "z": 0.34}      # the screens: how many, and how the rack stands
BRIGHT = 7                               # the screen that lights the room (counted from the top left): the second floor
COLD, WARM, EXIT = [0.62, 0.86, 1.0], [1.0, 0.62, 0.3], [0.3, 1.0, 0.55]
GREEN = {"manor": "paint", "color": [0.075, 0.12, 0.095], "rough": 0.42}
VIEWS = {"1": "etalage", "5": "parfum", "7": "tweede", "13": "hier", "9": "deuren"}      # tools/art/camera/<name>.png (tools/art/camera.py)
DEAD = [3, 10]


def screen(k):
    """Where the middle of screen k's glass is in the room (x, y, z)."""
    cols, rows = WALL["grid"]
    cw, ch = WALL["w"] / cols, (WALL["h"] - WALL["from"]) / rows
    return W / 2 - WALL["w"] / 2 + (k % cols + 0.5) * cw, WALL["from"] + (rows - 1 - k // cols) * ch + 0.24, WALL["z"] + 0.25


def beveiliging(s):
    s["_file"] = ("damned_waters/game/data/rooms/beveiliging.json \u2014 RoomSpec for Beveiliging (the city, district 4: the Dam): the guards' room of department store de Zwerm: a wall of tube screens, one of them the flooded "
                  "second floor, a pushed-back chair, the cabinet with the batons gone. Every business name is made up. Laid out by tools/citygen/beveiliging.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"wainscot": 1.25, "crown": 2.72, "water": LIES, "paint": GREEN, "hanging": {"ph": "damaged_plaster", "tint": [0.62, 0.6, 0.5], "sat": 0.4, "rough": 0.8},
                  "beams": {"count": 3, "depth": 0.2, "width": 0.2, "corbels": False, "material": {"manor": "paint", "color": [0.36, 0.35, 0.3], "rough": 0.5}, "boards": {"ph": "damaged_plaster", "tint": [0.5, 0.48, 0.42]}},
                  "floor": {"kind": "marble", "slab": 0.31, "materials": [{"ph": "old_linoleum_flooring_01", "tint": [0.62, 0.6, 0.5], "rough": 0.3}, {"ph": "old_linoleum_flooring_01", "tint": [0.12, 0.16, 0.14], "rough": 0.3}]}}
    for o in s["walls"]["south"]["openings"]:
        o["style"], o["overdoor"] = "manor", False
    hero = lambda name, x, z, yaw, y=0.0, **k: {"type": "hero", "name": name, "pos": [x, y, z], "yaw": yaw, "collide": False, **k}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    bx, by, bz = screen(BRIGHT)
    s["props"] = [
        # ── what he looked at ──
        {"type": "beeldschermen", "pos": [W / 2, 0.0, WALL["z"]], "yaw": 0, "size": [WALL["w"], WALL["h"], 0.5], "grid": list(WALL["grid"]), "from": WALL["from"], "dead": DEAD, "seed": 8, "strength": 1.9,
         "views": {k: f"tools/art/camera/{v}.png" for k, v in VIEWS.items()}},
        ph("metal_office_desk", [2.25, 0.0, 1.16], 180), solid(2.25, 1.16, 1.5, 0.72, 0.76),
        hero("bankers_lamp", 2.86, 1.12, 0, 0.755), ph("clipboard", [2.42, 0.76, 1.24], 20), ph("can_rusted", [1.72, 0.76, 1.3], 40), loose("papers", [2.3, 0.757, 1.16], [0.8, 0.01, 0.4], 0, count=4, seed=3),
        # ── the chair he got up from ──
        {"type": "bureaustoel", "pos": [2.75, 0.0, 2.55], "yaw": 152, "size": [0.62, 1.1, 0.62], "coat": "hang_9"},
        # ── what they took, and what they missed ──
        {"type": "wachtkast", "pos": [W - 0.26, 0.0, 5.0], "yaw": -90, "size": [1.0, 1.95, 0.45], "open": [128, 78]}, ph("ammo_box", [W - 0.32, 0.47, 5.25], -70, 0.8),
        ph("steel_frame_shelves_01", [W - 0.28, 0.0, 2.6], -90, size=[1.1, 2.14, 0.5]), ph("cardboard_box_01", [W - 0.3, 0.12, 2.4], -80, 0.7), ph("old_gas_mask", [W - 0.34, 1.0, 2.85], -110), ph("portable_searchlight", [W - 0.4, 0.0, 3.55], -140), ph("Megaphone_01", [W - 0.32, 1.0, 2.35], -60),
        # ── the wall they hung their coats on, and sat under ──
        loose("coats", [0.0, 0.0, 3.55], [1.5, 1.72, 0.2], 90, seed=2), ph("wooden_stool_01", [0.4, 0.0, 5.35], 20, size=[0.36, 0.5, 0.36]), ph("rubber_boots", [0.35, 0.0, 4.5], 70), ph("wall_clock", [0.04, 2.1, 2.3], 90),
        ph("plastic_monobloc_chair_01", [0.75, 0.0, 6.5], 60, tip=90), solid(0.7, 6.5, 0.8, 0.8, 0.5), ph("trashbag", [4.45, 0.0, 7.2], 30), solid(4.45, 7.2, 0.6, 0.6, 0.5),
        # ── over it all ──
        loose("leidingen", [0.0, 0.0, 4.0], [7.9, 0, 0], 90, pipes=[[2.5, 0.12, 0.045, 0], [2.36, 0.09, 0.022, 1], [2.28, 0.08, 0.016, 2]]), loose("leidingen", [W, 0.0, 4.0], [7.9, 0, 0], -90, pipes=[[2.52, 0.1, 0.035, 1], [2.4, 0.08, 0.018, 0]]),
        ph("mounted_fluorescent_lights", [2.5, 2.72, 4.6], 90), ph("security_camera_01", [0.2, 2.35, 7.8], 135), loose("exit_sign", [2.5, 2.42, 7.92], [0.42, 0.17, 0.07], 180),
        # ── what the water left ──
        loose("papers", [2.6, 0.0, 4.4], [3.0, 0.02, 3.4], 0, count=15, seed=31), loose("flotsam", [1.6, LIES, 5.0], [2.6, 0.02, 3.6], 0, count=70, planks=0, seed=61), loose("flotsam", [3.6, LIES, 3.4], [1.8, 0.02, 2.4], 0, count=40, planks=0, seed=62),
    ]
    s["lights"] = [
        light("spot", [bx, by, bz + 0.06], COLD, 760, 7.0, 10.0, look_at=[2.7, 0.35, 5.6], spot_angle=118, blend=0.7, radius=0.1, stand_in=[bx, by, bz + 0.1], shadow=4.0, unseen=True, people_power=260),     # camera 3: the second floor
        light("point", [2.86, 1.06, 1.18], WARM, 64, 1.4, 5.0, radius=0.03, unseen=True),                                  # the lamp on his desk
        light("spot", [2.5, 2.3, 7.75], EXIT, 26, 0.7, 4.0, look_at=[2.5, 0.0, 6.6], spot_angle=130, blend=0.6, radius=0.05, unseen=True),
        light("area", [2.5, 1.9, 0.95], COLD, 34, 0.5, 6.0, look_at=[2.5, 0.8, 6.0], size=1.6, unseen=True),                # the other screens
    ]
    s["world"] = {"color": [0.01, 0.012, 0.016], "strength": 0.5}
    # What a film crew would do: a soft light on him from over each lens, which the set never sees and no other view gets.
    for shot, x, z, tx, tz, power in (("a", 3.0, 6.3, 2.3, 3.0, 52.0), ("b", 1.3, 1.2, 2.4, 5.6, 110.0)):
        s["lights"].append(dict(light("area", [x, 2.35, z], [0.8, 0.87, 1.0], 0.0, 0.0, 9.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))
    s["render"] = {"exposure": 1.5, "air": 0.0024, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = [{"kind": "flicker", "pos": [bx, by, bz], "amount": 0.1, "radius": 6.0, "seed": 5}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [3.25, 1.3, 6.5], [2.3, 1.3, 0.6], 47, [0.0, 0.0], [W, 4.6]),                     # what the door opens on: the chair against the screens
        shot("b", [1.25, 1.5, 0.95], [3.2, 1.1, 7.6], 56, [0.0, 3.6], [W, D], 2),                      # from the screens: whoever comes in
    ]
    interactable(s, "monitors", pos=[2.5, 1.0, 1.5], radius=1.2)
    interactable(s, "staff_pass", pos=[2.0, 0.76, 1.36])
    interactable(s, "cabinet", pos=[4.1, 1.0, 5.0], radius=1.2)
    if not any(i["id"] == "camera_5" for i in s["interactables"]):
        s["interactables"].append({"id": "camera_5", "kind": "examine", "pos": [3.6, 1.0, 1.5], "radius": 0.9,
                                   "text": "Camera 5: this room, from the corner over the door. The desk, the lamp, the chair. The picture is a few minutes behind. There is somebody standing in it, facing the screens, and it isn't you."})
    return s


house.MAKERS["beveiliging"] = beveiliging

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["beveiliging"])
