# damned_waters/tools/citygen/juwelier.py
"""Purpose: Juwelier Goudsmit on the Kalverstraat, laid out and dressed to docs/art_direction.md. The strongroom stands open with its
lamp on and every drawer out, and its light comes across the whole shop, over glass. Against it the army's lamp through the shop window,
past the velvet necks that stood in it, and throws them, headless, down the floor. Every clock on the wall has stopped at 02:14, and they
all hung above the water. Reads the room's file for its story, replaces its set, writes it to DW_ROOMS. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/juwelier.py

ELI5: a jewel box with the lid off and only the light left in it.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose

W, D, H = 8.0, 8.5, 3.9
DOOR = 2.67                          # z of the way in, on the west wall
LIES = 0.01                          # m: the water still on the floor
VAULT = 2.75                         # z of the strongroom's door, on the east wall: straight in from the street
VAULT_W, VAULT_H, VAULT_D = 1.2, 2.05, 1.3
WARM, LAMP, STREET = [1.0, 0.7, 0.4], [1.0, 0.6, 0.28], [0.62, 0.78, 1.0]
STOPPED = [2, 14]                    # the canal house's grandfather clock stopped then too


def juwelier(s):
    s["_file"] = ("damned_waters/game/data/rooms/juwelier.json \u2014 RoomSpec for Juwelier Goudsmit (the city, district 5: the Kalverstraat): a jeweller's in night-blue silk and mahogany, its strongroom open and lit and "
                  "empty, the cases put in, the velvet necks in the window bare, every clock stopped at 02:14. Its front wall is the street's shopfront (\"facade\": the street builds it); its door is the street's. "
                  "Every business name is made up. Laid out by tools/citygen/juwelier.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"wainscot": 1.0, "crown": 3.24, "water": LIES, "paint": {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.26, 0.17], "gloss": 0.7, "bloom": 0.45, "scale": 0.9, "rot": 1.5708, "bevel": 0.003},
                  "hanging": {"manor": "damask", "color": [0.016, 0.026, 0.075], "figure": [0.05, 0.075, 0.16]}, "ceiling": {"kind": "coffers", "grid": [3, 3], "drop": 0.28},
                  "floor": {"kind": "marble", "slab": 0.5, "materials": [{"manor": "marble", "color": [0.5, 0.47, 0.41], "vein": [0.24, 0.21, 0.17], "rough": 0.12}, {"manor": "marble", "color": [0.4, 0.36, 0.3], "vein": [0.62, 0.55, 0.44], "veins": 0.6, "rough": 0.12}]}}
    s["walls"]["east"] = {"openings": [{"kind": "niche", "center": VAULT, "width": VAULT_W, "height": VAULT_H}]}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    clock = lambda kind, x, y, z, size, yaw, **k: loose("wandklok", [x, y, z], size, yaw, case=kind, time=STOPPED, **k)
    s["props"] = [
        loose("portaal", [0.1, 0.0, DOOR], [1.48, 2.27, 0.24], 90),
        # ── the strongroom, its door swung back against the north ──
        loose("kluis", [W, 0.0, VAULT], [VAULT_W, VAULT_H, VAULT_D], -90, ajar=98), solid(7.35, 1.98, 1.4, 0.5, 2.0),
        # ── the counter, and the bench behind it ──
        {"type": "toonkast", "pos": [5.2, 0.0, 6.35], "yaw": -90, "size": [3.5, 1.0, 0.66], "smashed": ["top", "front", "left"], "stock": "sieraad", "seed": 4},
        {"type": "horlogebank", "pos": [7.62, 0.0, 6.2], "yaw": -90, "size": [2.5, 0.9, 0.66]}, loose("werklamp", [7.55, 0.9, 6.05], [0.3, 0.5, 0.2], 180, aim=30),
        {"type": "hero", "name": "draaistoel", "pos": [6.55, 0.0, 6.75], "yaw": 150, "collide": False}, solid(6.6, 6.8, 1.3, 0.9),
        # ── the case in the middle of the floor, and the window ──
        {"type": "toonkast", "pos": [3.0, 0.0, 5.75], "yaw": 8, "size": [2.0, 0.98, 0.62], "smashed": ["front", "right"], "stock": "sieraad", "seed": 7},
        loose("halsbuste", [2.28, 0.982, 5.68], [0.34, 0.5, 0.24], -18, pearls=True),
        {"type": "etalage", "pos": [0.62, 0.0, 6.05], "yaw": 90, "size": [4.0, 0.5, 0.75], "busts": 7, "down": [2, 5], "seed": 3},
        {"type": "toonkast", "pos": [3.4, 0.0, 0.42], "yaw": 0, "size": [3.4, 1.0, 0.6], "smashed": ["front", "top"], "stock": "sieraad", "seed": 12},
        loose("halsbuste", [2.55, 1.0, 0.4], [0.3, 0.44, 0.22], 14), loose("halsbuste", [4.6, 1.0, 0.42], [0.3, 0.42, 0.22], -20),
        # ── glass, boxes ──
        loose("scherven", [2.9, 0.0, 4.9], [3.0, 0.0, 1.7], 0, count=1100, seed=1), loose("scherven", [4.4, 0.0, 6.2], [1.0, 0.0, 3.2], 0, count=700, seed=2), loose("scherven", [3.4, 0.0, 1.25], [3.2, 0.0, 1.0], 0, count=700, seed=3),
        loose("ringdoosjes", [3.9, 0.0, 4.3], [1.9, 0.0, 1.2], 0, count=13, seed=5), loose("ringdoosjes", [6.1, 0.0, 3.3], [1.2, 0.0, 0.9], 0, count=7, seed=6),
        loose("ringdoosjes", [7.4, 0.947, 7.05], [0.6, 0.0, 0.05], -90, count=7, row=True, shut=5),
        {"type": "hero", "name": "sieraden", "pos": [4.55, 0.012, 4.75], "yaw": 24, "collide": False, "scale": 0.8},
        # ── the clocks ──
        clock("regulateur", 7.98, 1.5, 4.55, [0.36, 1.25, 0.18], -90), clock("schijf", 7.98, 2.02, 5.2, [0.44, 0.44, 0.06], -90), clock("schijf", 7.98, 1.5, 5.12, [0.3, 0.3, 0.05], -90, brass=True), clock("regulateur", 7.98, 1.42, 5.72, [0.32, 1.35, 0.17], -90),
        clock("schijf", 7.98, 2.1, 6.4, [0.62, 0.62, 0.07], -90), clock("schijf", 7.98, 1.6, 6.32, [0.34, 0.34, 0.05], -90), clock("regulateur", 7.98, 1.45, 7.05, [0.34, 1.2, 0.17], -90), clock("schijf", 7.98, 1.95, 7.65, [0.4, 0.4, 0.05], -90, brass=True),
        clock("regulateur", 5.9, 1.4, 0.02, [0.38, 1.4, 0.18], 0),
        # ── what the water left ──
        loose("papers", [4.6, 0.0, 3.0], [2.4, 0.02, 1.4], 0, count=7, seed=31), loose("papers", [6.3, 0.0, 5.3], [0.8, 0.02, 2.2], 0, count=6, seed=32),
        loose("flotsam", [1.7, LIES, 4.2], [1.4, 0.02, 1.6], 0, count=40, planks=0, seed=33), loose("flotsam", [2.4, LIES, 7.6], [3.0, 0.02, 0.9], 0, count=50, planks=0, seed=34),
    ]
    s["lights"] = [
        light("spot", [-6.5, 3.4, 8.6], STREET, 42000, 6.0, 14.0, look_at=[3.6, 0.3, 5.0], spot_angle=38, radius=0.08, stand_in=[-1.0, 2.6, 6.8], shadow=4.0, unseen=True),       # the army's lamp in the Kalverstraat, through the window
        light("spot", [W + 0.7, 1.86, VAULT], WARM, 3000, 3.6, 11.0, look_at=[4.6, 0.0, 3.3], spot_angle=130, blend=0.3, radius=0.05, stand_in=[7.6, 1.9, VAULT], shadow=2.4, unseen=True),      # the strongroom's own, out through its door
        light("point", [W + 1.0, 1.9, VAULT], WARM, 45, 0.0, 3.0, radius=0.05, unseen=True),                                   # and round the inside of it
        light("spot", [7.42, 1.3, 6.05], LAMP, 90, 0.9, 5.0, look_at=[7.42, 0.8, 6.3], spot_angle=140, blend=0.5, radius=0.03, unseen=True),       # the bench lamp, on the bench
        light("point", [7.3, 1.45, 6.05], LAMP, 16, 0.5, 4.0, radius=0.04, unseen=True),
    ]
    s["world"] = {"color": [0.012, 0.015, 0.022], "strength": 1.2}
    s["render"] = {"exposure": 1.15, "air": 0.002, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [1.35, 1.5, 7.5], [4.5, 1.2, 2.1], 58, [0.0, 0.0], [W, 4.45]),                  # over the necks in the window, to the strongroom
        shot("b", [7.45, 1.65, 3.75], [1.2, 1.05, 5.5], 58, [0.0, 4.45], [5.3, D], 2),               # from its door, back at the street
        shot("c", [6.5, 1.95, 8.25], [6.75, 0.8, 3.5], 58, [5.3, 4.2], [W, D], 3),                # behind the counter: the clocks
    ]
    interactable(s, "safe", pos=[7.3, 1.0, 2.9], radius=1.2)
    interactable(s, "under_counter", pos=[5.8, 1.0, 5.6], radius=1.0)
    interactable(s, "ammo_counter", pos=[5.8, 0.02, 6.2], radius=0.9)
    if not any(i["id"] == "klokken" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "klokken", "kind": "examine", "pos": [7.2, 1.0, 5.1], "radius": 1.1,
             "text": "Nine clocks, and every one of them has stopped at fourteen minutes past two. The water never came near them."},
            {"id": "ringen", "kind": "examine", "pos": [7.1, 1.0, 6.4], "radius": 1.2,
             "text": "Seven ring boxes in a row on the bench, set down one by one by someone who took his time. Six are open and empty. The seventh is shut, and inside is a card: M. & P., 14 juni. Collected."}]
    s["dead"] = []
    return s


house.MAKERS["juwelier"] = juwelier

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["juwelier"])
