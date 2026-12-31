# damned_waters/tools/citygen/warenhuis.py
"""Purpose: department store de Zwerm on the Dam, laid out and dressed to docs/art_direction.md. When the looting began the staff
pulled every mannequin in the building down to the ground floor, put its coat on and stood it in the window, so it would look as if there were people in.
The army's lamp on the Dam comes in between them and throws them across the marble. One mirror lamp still burns on the perfume counter, and the
floor above is emptying itself down the escalators. Reads the room's file for its story (ids, texts, items, who's in it), replaces its
set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/warenhuis.py

ELI5: scarecrows in evening wear, and one of them breathes.
"""
from __future__ import annotations

import random
import sys

import canal_house as house
from canal_house import interactable, light, loose, ph

W, D, H = 23.0, 20.0, 5.5
GRID = (5, 4)                            # the ceiling's coffers; the columns stand where its beams cross
BX, BZ = W / GRID[0], D / GRID[1]
LIES = 0.012                             # m: the water still on the floor
DOOR = 10.8                              # x: the way in off the Dam, in the south front
BAR = (2 * BX, 2 * BZ)                   # the perfume counter, round its column
FOOT, STAIRS = 15.2, 2.35                # the escalators: their foot (x), their middle (z); they rise to the west
STEPS = 27
HANGING = {"manor": "damask", "color": [0.045, 0.062, 0.05], "figure": [0.12, 0.13, 0.085]}
COLD, WARM, EXIT = [0.62, 0.8, 1.0], [1.0, 0.66, 0.36], [0.3, 1.0, 0.55]
# Who stands in the window: (x, z, which, yaw off facing the glass). Two ranks, shoulder to shoulder, a gap at the door.
RANKS = [(1.5, 18.5, "m1", 4), (2.5, 18.35, "v2", -8), (3.4, 18.6, "m5", 2), (4.4, 18.4, "m6", 10), (5.3, 18.55, "v1", -4), (6.3, 18.4, "m3", 3), (7.2, 18.6, "v4", 8), (8.2, 18.4, "m3", -6), (2.1, 17.2, "v5", 5), (3.9, 17.3, "m7", -3), (5.8, 17.15, "v3", 9),
         (13.4, 18.5, "v1", -6), (14.4, 18.35, "m4", 5), (15.3, 18.6, "v5", 3), (16.3, 18.4, "m1", -9), (17.2, 18.55, "m7", 4), (18.2, 18.4, "v2", 6), (19.1, 18.6, "m3", -4), (20.2, 18.4, "v4", 2), (15.0, 17.2, "m5", 12), (19.7, 17.25, "m3", -8)]
# And those who don't stand where they were put: they have come away from the glass, and look at the stairs.
STRAYS = [(13.0, 14.0, "v3", 168), (14.3, 12.6, "m6", 200), (5.42, 12.4, "v2", 150), (15.9, 10.6, "v1", 176), (17.5, 13.2, "m4", 215)]
DOWN = [(8.0, 15.9, "m3", 70), (16.4, 7.3, "v4", 205)]          # (two went over)


def warenhuis(s):
    s["_file"] = ("damned_waters/game/data/rooms/warenhuis.json \u2014 RoomSpec for Warenhuis de Zwerm (the city, district 2: the Dam): a department store's ground floor: pale marble, walnut and brass, the perfume counter round its "
                  "column with one lamp left on, water running down the stopped escalators, and in the window every mannequin in the building, in its coat. Its front wall is the street's shopfront (\"facade\": the street "
                  "builds it); its door is the street's. Every business name is made up. Laid out by tools/citygen/warenhuis.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"wainscot": 1.0, "crown": 4.72, "water": LIES, "paint": {"manor": "wood", "ph": "dark_wood", "tint": [0.46, 0.34, 0.25], "gloss": 0.6, "scale": 0.9, "rot": 1.5708, "bevel": 0.003},
                  "hanging": HANGING, "ceiling": {"kind": "coffers", "grid": list(GRID), "drop": 0.34, "open": [[1, 0]]},
                  "floor": {"kind": "marble", "slab": 0.75, "materials": [{"manor": "marble", "color": [0.6, 0.55, 0.47], "vein": [0.3, 0.25, 0.2], "rough": 0.13}, {"manor": "marble", "color": [0.045, 0.075, 0.06], "vein": [0.4, 0.42, 0.34], "veins": 0.6, "rough": 0.1}]}}
    for side, o in ((q, o) for q in ("north", "east") for o in s["walls"][q]["openings"]):
        o["style"], o["overdoor_picture"] = "manor", HANGING; o.pop("overdoor", None)
    hero = lambda name, x, z, yaw, y=0.0, **k: {"type": "hero", "name": name, "pos": [x, y, z], "yaw": yaw, "collide": False, **k}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    tall = H - 0.34
    column = lambda i, j: [loose("zuil", [i * BX, 0.0, j * BZ], [0.5, tall, 0.5]), solid(i * BX, j * BZ, 0.68, 0.68, 2.0)]
    half = lambda x, z, yaw: loose("zuil", [x, 0.0, z], [0.44, tall, 0.44], yaw, half=True)
    r = random.Random(12)
    pop = lambda x, z, who, yaw: [hero(f"pop_{who}", x, z, yaw + r.gauss(0, 2)), solid(x, z, 0.5, 0.5, 1.7)]
    s["props"] = [
        # ── what the floor above is doing ──
        loose("watertrap", [FOOT, 0.0, STAIRS], [1.0, H, 2.5], 0, steps=STEPS, led=1.6, ceiling=H - 0.05, shaft=[BX + 0.19 - FOOT, 2 * BX - 0.19 - FOOT, 0.19 - STAIRS, BZ - 0.19 - STAIRS]), solid(FOOT - 4.6, STAIRS, 11.0, 2.9, 2.0),
        # ── the bones ──
        *[p for i, j in ((1, 1), (2, 1), (3, 1), (4, 1), (4, 2), (1, 3), (2, 3), (3, 3), (4, 3)) for p in column(i, j)], loose("zuil", [BAR[0], 0.0, BAR[1]], [0.5, tall, 0.5]),
        *[half(0.06, j * BZ, 90) for j in (1, 2, 3)], *[half(W - 0.06, j * BZ, -90) for j in (1, 2, 3)],
        # ── perfume ──
        {"type": "parfumbar", "pos": [BAR[0], 0.0, BAR[1]], "yaw": 0, "size": [4.6, 1.05, 3.2], "bottles": 0.72, "seed": 6, "dark": [90]}, loose("spiegellamp", [BAR[0] + 1.35, 1.05, BAR[1] + 1.3], [0.4, 0.55, 0.25], 28),
        hero("kassa_oud", BAR[0] - 1.2, BAR[1] + 1.28, 90, 1.05), loose("flesjes", [BAR[0] + 2.9, 0.0, BAR[1] + 2.2], [1.9, 0, 1.3], 0, count=13, seed=5),
        # ── the window ──
        *[p for x, z, who, off in RANKS for p in pop(x, z, who, -90 + off)], *[p for x, z, who, off in STRAYS for p in pop(x, z, who, -90 + off)],
        *[hero(f"pop_{who}", x, z, yaw, 0.2, roll=88) for x, z, who, yaw in DOWN], *[solid(x, z, 0.9, 0.9, 0.5) for x, z, *_ in DOWN],
        # ── coats: what they didn't get round to ──
        *[loose("kledingrek", [x, 0.0, z], [w, 1.72, 0.5], yaw, seed=n) for n, (x, z, w, yaw) in enumerate(((20.9, 13.0, 1.9, 96), (2.0, 8.2, 1.9, 82), (2.7, 12.3, 1.9, 104), (1.5, 14.6, 2.6, 6), (20.6, 9.3, 1.7, 70)))],
        *[solid(x, z, w, 0.6, 1.6, yaw) for x, z, w, yaw in ((20.9, 13.0, 1.9, 96), (2.0, 8.2, 1.9, 82), (2.7, 12.3, 1.9, 104), (1.5, 14.6, 2.6, 6), (20.6, 9.3, 1.7, 70))],
        hero("chesterfield", 18.6, 6.4, 24), solid(18.6, 6.4, 1.9, 1.0, 1.0, 24), hero("koffer_leer", 12.6, 15.6, 40), hero("koffer_leer", 12.3, 16.1, 100), solid(12.4, 15.9, 0.9, 0.9, 0.4),
        ph("ornate_mirror_01", [W - 0.05, 1.3, 7.4], -90, 1.7), ph("ornate_mirror_01", [0.05, 1.3, 12.4], 90, 1.7),
        *[loose("wandlamp", [x, 2.4, z], [0.5, 0.3, 0.25], yaw, power=w) for x, z, yaw, w in ((17.4, 0.03, 0, 3), (0.03, 7.4, 90, 0), (W - 0.03, 12.5, -90, 0))],
        loose("portaal", [DOOR, 0.0, D - 0.1], [1.335, 2.27, 0.24], 180),                                   # (the game hangs its door in it)
        *[loose("block", at, size, yaw, material=HANGING) for at, size, yaw in (([20.5, 2.98, 0.016], [1.2, 1.64, 0.02], 0), ([W - 0.016, 3.08, 2.0], [1.3, 1.54, 0.02], -90))],      # (the hanging goes on over the doors)
        loose("exit_sign", [20.5, 2.46, 0.08], [0.42, 0.17, 0.07], 0), {"type": "wall_sign", "pos": [W - 0.04, 2.62, 2.0], "size": [1.0, 0.2, 0.03], "yaw": -90, "text": "PERSONEEL", "collide": False, "panel": {"color": [0.03, 0.03, 0.03], "rough": 0.4}, "color": [0.8, 0.7, 0.5], "glow": 0.5},
        # ── what the water left ──
        loose("papers", [11.6, 0.0, 14.8], [3.4, 0.02, 3.2], 0, count=16, seed=41), loose("papers", [16.6, 0.0, 9.2], [3.0, 0.02, 3.4], 0, count=14, seed=42), loose("papers", [5.0, 0.0, 14.6], [3.0, 0.02, 2.6], 0, count=9, seed=43),
        *[loose("flotsam", [x, LIES, z], [w, 0.02, d], 0, count=n, planks=0, seed=50 + i) for i, (x, z, w, d, n) in enumerate(((16.8, 3.0, 3.0, 3.2, 90), (12.2, 13.8, 3.6, 2.4, 60), (6.0, 14.6, 3.4, 2.4, 60), (17.6, 10.6, 3.0, 3.0, 60), (21.4, 3.6, 2.0, 2.4, 40), (2.6, 15.4, 2.6, 1.8, 40)))],
    ]
    s["lights"] = [
        light("spot", [2.2, 1.35, 22.6], COLD, 60000, 14.0, 26.0, look_at=[12.4, 1.8, 7.0], spot_angle=74, radius=0.1, stand_in=[3.4, 1.4, 20.7], shadow=6.0, unseen=True, people_power=60000),      # the army's lamp on the Dam, low on its sandbags: it throws them life size and larger over the walls
        light("spot", [BAR[0] + 1.35, 1.42, BAR[1] + 1.42], WARM, 420, 2.6, 10.0, look_at=[BAR[0] + 3.4, 0.5, BAR[1] + 4.6], spot_angle=150, blend=0.6, radius=0.04, unseen=True, people_power=140),        # the mirror lamp
        light("point", [BAR[0] + 0.7, 1.75, BAR[1] + 0.9], WARM, 60, 0.6, 5.0, radius=0.05, unseen=True),                                                        # and what it does to the column behind it
        light("spot", [6.4, 7.0, STAIRS], WARM, 42000, 5.0, 13.0, look_at=[15.6, 0.0, STAIRS + 0.4], spot_angle=44, blend=0.5, radius=0.08, unseen=True),              # a lamp still on upstairs: down the water
        light("spot", [20.5, 2.36, 0.5], EXIT, 90, 1.2, 6.0, look_at=[20.3, 0.0, 2.6], spot_angle=120, blend=0.6, radius=0.05, unseen=True),                       # the way out for the staff
        light("spot", [17.4, 2.4, 0.4], WARM, 260, 1.4, 7.0, look_at=[19.6, 0.4, 3.4], spot_angle=130, blend=0.6, radius=0.05, unseen=True),                        # the bracket by it, still on
    ]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees and no other view gets.
    for shot, x, z, tx, tz, power in (("a", 16.6, 15.8, 11.0, 8.6, 220.0), ("b", 12.8, 7.2, 10.6, 16.0, 220.0), ("c", 21.0, 3.8, 13.0, 3.0, 200.0), ("d", 7.0, 15.6, 3.6, 7.4, 220.0), ("e", 15.2, 6.2, 20.0, 2.2, 190.0), ("f", 21.2, 4.0, 19.8, 11.0, 200.0)):
        s["lights"].append(dict(light("area", [x, 3.3, z], [0.8, 0.87, 1.0], 0.0, 0.0, 14.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))
    s["world"] = {"color": [0.012, 0.015, 0.02], "strength": 0.6}
    s["render"] = {"exposure": 1.1, "air": 0.0018, "beyond": 0.6, "bloom": {"threshold": 1.1, "strength": 0.32, "size": 0.55}}
    s["fx"] = [{"kind": "flicker", "pos": [17.4, 2.4, 0.3], "amount": 0.2, "radius": 5.0, "seed": 3}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [17.0, 1.45, 16.7], [9.9, 1.85, 3.8], 52, [6.9, 5.6], [18.0, 13.6]),               # through them, over the lamp, to the stairs and the water
        shot("b", [13.2, 1.35, 6.4], [10.3, 1.75, 19.0], 52, [0.0, 13.0], [18.0, D], 0),              # the way in: all of them against the light
        shot("c", [21.55, 1.42, 3.93], [11.4, 1.95, 1.8], 46, [6.9, 0.0], [18.0, 5.6], 2),                # the foot of the stairs, and what comes down them
        shot("d", [7.5, 1.4, 16.5], [2.5, 1.5, 4.6], 52, [0.0, 0.0], [6.9, 13.4], 2),                # behind the counter, the stairs from under
        shot("e", [14.4, 1.3, 6.5], [20.9, 0.85, 1.0], 47, [18.0, 0.0], [W, 6.4], 3),                  # the staff's doors, their shadows over them
        shot("f", [21.6, 1.5, 3.2], [19.4, 1.4, 17.0], 52, [17.4, 5.6], [W, D], 2),                   # the east aisle, the glass at its end
    ]
    interactable(s, "escalators", pos=[16.0, 1.0, 2.8], radius=1.6)
    interactable(s, "perfume", pos=[BAR[0] + 1.2, 1.0, BAR[1] + 2.2], radius=1.3)
    if not any(i["id"] == "etalage" for i in s["interactables"]):
        s["interactables"].append({"id": "etalage", "kind": "examine", "pos": [12.5, 1.0, 17.4], "radius": 1.5,
                                   "text": "Every mannequin in the building, brought down and stood in the window in its coat, so it would look as if somebody was in. A list on the till: 28, ticked off one by one. You count them. You count them again. There are 29."})
    for e in s["enemies"]:
        if e["id"] == "bij_de_parfum":
            e.update(pos=[15.2, 0.0, 14.6], yaw=200)             # (among them, and as still as they are)
    s["dead"] = [{"pos": [19.6, 0.0, 4.2], "yaw": 40, "variant": 0, "prone": True, "blood": 0.35}]
    return s


house.MAKERS["warenhuis"] = warenhuis

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["warenhuis"])
