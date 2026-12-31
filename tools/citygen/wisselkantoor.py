# damned_waters/tools/citygen/wisselkantoor.py
"""Purpose: the exchange office on the Damrak, laid out and dressed to docs/art_direction.md. A wall of bullet-proof glass, starred by
whatever was to hand and printed with the hands of the people who couldn't get in; a cashier's lamp still on behind it throws the cracks and
the palms, huge, over the empty queue. Above it the rates go on changing. Reads the room's file for its story, replaces its set, writes it to
DW_ROOMS. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/wisselkantoor.py

ELI5: a lit aquarium, and everybody was on the wrong side of it.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose

W, D, H = 7.0, 7.95, 3.8
DOOR = 5.445                         # z of the way in, on the east wall
GLASS = 2.6                          # x of the cashiers' glass; it runs from the north wall to the gate
GATE = 5.7                           # z where the glass stops
LIES = 0.01                          # m: the water still on the floor
LAMP = (0.98, 1.4, 3.75)             # the lamp still on behind it
WARM, STREET = [1.0, 0.64, 0.32], [0.46, 0.68, 1.0]
STARS = [[-1.95, 1.62, 0.44], [-1.2, 1.36, 0.24], [0.05, 1.5, 0.4], [1.45, 1.86, 0.46], [2.3, 1.5, 0.3]]      # (along the glass, up it, how far the cracks run)


def wisselkantoor(s):
    s["_file"] = ("damned_waters/game/data/rooms/wisselkantoor.json \u2014 RoomSpec for Wisselkantoor (the city, district 6: Damrak): an exchange office: the cashiers' bullet-proof glass starred and hand-printed, a lamp "
                  "on behind it, the rates still changing over it, the safe open. Its front wall is the street's shopfront (\"facade\": the street builds it); its door is the street's. "
                  "Every business name is made up. Laid out by tools/citygen/wisselkantoor.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"wainscot": 1.05, "crown": 3.16, "water": LIES, "paint": {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.3, 0.19], "gloss": 0.6, "bloom": 0.4, "scale": 0.9, "rot": 1.5708, "bevel": 0.003},
                  "hanging": None, "plaster": {"manor": "paint", "color": [0.3, 0.335, 0.32]}, "ceiling": {"kind": "coffers", "grid": [2, 3], "drop": 0.26},
                  "floor": {"kind": "marble", "slab": 0.6, "materials": [{"manor": "marble", "color": [0.46, 0.44, 0.38], "vein": [0.22, 0.2, 0.16], "rough": 0.12}, {"manor": "marble", "color": [0.05, 0.07, 0.06], "vein": [0.3, 0.32, 0.28], "veins": 0.6, "rough": 0.12}]}}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    hero = lambda name, x, y, z, yaw=0, **k: {"type": "hero", "name": name, "pos": [x, y, z], "yaw": yaw, "collide": False, **k}
    s["props"] = [
        loose("portaal", [W - 0.1, 0.0, DOOR], [1.37, 2.27, 0.24], -90),
        # ── the glass, the board over it ──
        {"type": "kassaglas", "pos": [GLASS, 0.0, GATE / 2], "yaw": 90, "size": [GATE - 0.02, 2.5, 0.62], "slots": 3, "hands": 24, "reach": [0.06, 0.34, 1.3, 2.1], "stars": STARS, "seed": 2},
        loose("koersbord", [GLASS + 0.02, 2.56, 2.5], [2.7, 0.98, 0.14], 90), loose("nummerbord", [GLASS + 0.02, 2.56, 4.72], [0.62, 0.34, 0.12], 90, text="148"),
        # ── behind it: the desk, the lamp, the tills, the safe ──
        {"type": "winkelbank", "pos": [0.42, 0.0, 3.3], "yaw": 90, "size": [3.0, 0.9, 0.7], "wood": {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.3, 0.19], "gloss": 0.5, "scale": 0.9, "bevel": 0.002}},
        loose("werklamp", [0.5, 0.9, 3.75], [0.3, 0.5, 0.2], 0, aim=-40, color=[0.02, 0.05, 0.07]),
        hero("draaistoel", 1.12, 0.0, 3.55, 130), solid(1.1, 3.55, 0.5, 0.5), hero("draaistoel", 2.0, 0.0, 1.0, 40), solid(2.0, 1.0, 0.55, 0.55),
        {"type": "kluisje", "pos": [0.5, 0.0, 0.55], "yaw": 60, "size": [0.78, 1.35, 0.72], "ajar": 112},
        loose("geldlade", [0.42, 0.9, 2.5], [0.42, 0.1, 0.4], 82, seed=1), loose("geldlade", [1.15, 0.0, 4.5], [0.42, 0.1, 0.4], 30, seed=2), loose("geldlade", [3.6, 0.0, 6.6], [0.42, 0.1, 0.4], -40, seed=3),
        {"type": "winkelbank", "pos": [0.9, 0.0, 7.55], "yaw": 180, "size": [1.7, 0.74, 0.7], "wood": {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.3, 0.19], "gloss": 0.5, "scale": 0.9, "bevel": 0.002}},
        # ── the queue ──
        loose("wachtlint", [0, 0, 0], [0.1, 1.0, 0.1], 0, posts=[[4.1, 0.9, 0], [4.1, 2.3, 0], [4.15, 3.6, 0], [4.7, 4.3, 118]]), solid(4.1, 2.25, 0.36, 2.9),
        loose("wachtlint", [0, 0, 0], [0.1, 1.0, 0.1], 0, posts=[[5.45, 0.8, 0], [5.45, 2.1, 0], [5.9, 3.2, 200]]), solid(5.45, 1.45, 0.36, 1.6),
        {"type": "vitrine_folders", "pos": [6.72, 0.0, 2.4], "yaw": -90, "size": [2.6, 0.95, 0.42]},
        # ── on the floor ──
        loose("biljetten", [3.6, 0.0, 4.9], [2.4, 0.0, 2.2], 0, count=90, seed=1), loose("biljetten", [1.2, 0.0, 4.9], [1.2, 0.0, 3.0], 0, count=60, seed=2), loose("biljetten", [4.9, 0.0, 2.6], [1.4, 0.0, 3.0], 0, count=40, seed=3),
        loose("biljetten", [0.6, 0.9, 3.0], [0.5, 0.0, 1.2], 0, count=12, seed=4), loose("scherven", [3.3, 0.0, 2.9], [0.8, 0.0, 3.4], 0, count=500, seed=9), loose("papers", [5.0, 0.0, 6.6], [2.0, 0.02, 1.4], 0, count=9, seed=71),
        loose("koffers", [5.6, 0.0, 7.3], [1.6, 0.7, 0.8], 0, count=4, seed=3), solid(5.6, 7.4, 1.8, 0.8), loose("flotsam", [3.8, LIES, 7.3], [1.8, 0.02, 0.9], 0, count=50, planks=0, seed=72), loose("flotsam", [6.0, LIES, 1.0], [1.2, 0.02, 1.0], 0, count=30, planks=0, seed=73),
    ]
    x, y, z = LAMP
    s["lights"] = [
        light("spot", [x, y, z], WARM, 1400, 3.6, 10.0, look_at=[3.4, 1.7, 1.2], spot_angle=140, blend=0.3, radius=0.012, unseen=True, shadow=0.9),            # the cashier's lamp, out through the glass
        light("point", [x - 0.1, y - 0.2, z], WARM, 34, 0.9, 4.0, radius=0.04, unseen=True),                                                                 # and round behind it
        light("area", [GLASS + 0.2, 3.02, 2.5], [1.0, 0.42, 0.1], 34, 0.6, 5.0, look_at=[4.6, 0.6, 2.9], size=1.6, unseen=True),                                # the board of rates
        light("spot", [13.6, 3.6, -1.0], STREET, 46000, 4.6, 14.0, look_at=[3.4, 0.3, 5.4], spot_angle=40, radius=0.08, stand_in=[7.6, 2.5, 2.6], shadow=4.0, unseen=True),       # the lamps on the Damrak, through the window
    ]
    s["world"] = {"color": [0.01, 0.017, 0.03], "strength": 1.5}
    s["render"] = {"exposure": 1.15, "air": 0.0016, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [6.35, 1.4, 7.2], [3.0, 1.65, 2.2], 58, [2.6, 0.0], [W, 4.2]),                   # the glass, the rates, what the lamp throws
        shot("b", [1.6, 1.75, 0.55], [3.75, 1.1, 5.6], 58, [0.0, 4.2], [W, D], 2),                 # through it from the cashiers' side, to the street
        shot("c", [1.85, 1.75, 7.5], [1.25, 1.05, 1.4], 56, [0.0, 0.0], [2.6, 4.2], 3),            # behind the glass, to the safe
    ]
    interactable(s, "safe", pos=[1.3, 1.0, 1.2], radius=1.3)
    interactable(s, "rates", pos=[3.6, 1.0, 3.6], radius=1.4)
    interactable(s, "ammo_guard", pos=[1.0, 0.78, 7.2], radius=1.0)
    if not any(i["id"] == "nummer" for i in s["interactables"]):
        s["interactables"].append({"id": "nummer", "kind": "examine", "pos": [4.9, 0.5, 5.2], "radius": 1.0,
                                   "text": "The display says 148. On the floor, torn off and trodden flat, are 149 to 163."})
    s["dead"] = []
    return s


house.MAKERS["wisselkantoor"] = wisselkantoor

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["wisselkantoor"])
