# damned_waters/tools/citygen/rondvaartboot.py
"""Purpose: Rondvaart 14, the last boat at the pontoon on Damrak, laid out and dressed to docs/room_standard.md. The half past midnight
trip: a lamp still burning on every table, the glasses poured, a life jacket on every seat that nobody put on. And all along the
windows, on the outside, hands. Reads the room's file for its story (ids, texts, items, who's in it), replaces its set, and writes it to
DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/rondvaartboot.py

The way through: over the plank, in amidships; aft to the last tables, forward to the wheel and the first-aid box; out again.

ELI5: an aquarium at closing time, seen from the wrong side of the glass.
"""
from __future__ import annotations

import math
import sys

import canal_house as house
from canal_house import interactable, light, loose

W, D, H = 6.2, 18.6, 4.0
MID, DOOR = 4.0, 10.0                     # the boat's own middle: across (x), along (z)
SOLE = 0.75                               # its sole over the flat of its bottom (rondvaart.py): that is what lies at 0 here
AFT, FORE, HALF = DOOR - 8.25, DOOR + 7.15, 2.13        # its cabin: from, to (z), half across
AISLE = 0.56
WATER = 0.05                              # what has come in: over the laces
COLD, WARM = [0.66, 0.82, 1.0], [1.0, 0.62, 0.3]


def tables():
    """Where the tables stand, as the boat's builder sets them: (z, side): -1 west, 1 east."""
    out = []
    for side in (-1, 1):
        x = -8.25 + 0.75
        while x < 7.15 - 2.2:
            if side == -1 and x - 0.3 < 0.55 and x + 1.74 > -0.55:
                x = 0.55 + 0.3
                continue
            out.append((round(DOOR + x + 0.72, 3), side))
            x += 1.62
    return out


def rondvaartboot(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/rondvaartboot.json \u2014 RoomSpec for Rondvaart 14 (the city, district 6: Damrak): a glass-roofed saloon boat tied up at its pontoon on the Damrak basin, the half past midnight trip: "
                  "a lamp on every table, a life jacket on every seat, and on the outside of every window, hands. Its lights are on; nobody is there. Every business name is made up. Laid out by tools/citygen/rondvaartboot.py. "
                  "Outdoor: no walls of its own (rondvaart.py builds the boat).")
    s["lighting"], s["flood"], s["footsteps"] = "physical", house.FLOOD, "wood"
    o.update(ground=[], lamps=[], rain=False, lamp_power=0.0)
    s["manor"] = {"water": WATER, "water_box": [[MID - HALF + 0.05, AFT + 0.05], [MID + HALF - 0.05, FORE - 0.05]], "film": {"manor": "film", "tint": [0.36, 0.33, 0.27], "ripple": 0.05, "rain": 0.0, "rough": 0.02, "mud": 0.05}}
    s["walls"] = {"west": {"openings": [{"kind": "passage", "center": DOOR, "width": 1.6, "height": 3.0}]}}

    solid = lambda x0, z0, x1, z1, h=1.0: {"type": "collider", "pos": [round((x0 + x1) / 2, 3), 0.0, round((z0 + z1) / 2, 3)], "yaw": 0, "size": [round(x1 - x0, 3), h, round(z1 - z0, 3)]}
    west, east = MID - AISLE, MID + AISLE
    vests = []
    for i, (z, side) in enumerate(tables()):
        for k, dz in enumerate((-0.52, 0.52)):
            if (i * 5 + k * 3) % 7 == 0:                          # (a seat here and there has none: those are on the floor)
                continue
            vests.append(loose("hero", [round(MID + side * (1.0 + 0.55 * ((i + k) % 2)), 2), 0.43, round(z + dz, 2)], [0.45, 0.2, 0.4], (i * 67 + k * 180) % 360, name="life_vest"))
    s["props"] = [
        {"type": "salonboot", "pos": [MID, -SOLE, DOOR], "yaw": -90, "size": [22.0, 3.4, 4.9], "name": "DE LAATSTE", "lamps": 9.0, "power": 26.0, "hands": 8, "seed": 14, "collide": False},
        # ── what he can't walk through: the seats, the flank, the ends, the wheel ──
        solid(0.0, 0.0, west, AFT + 0.3), solid(east, 0.0, W, AFT + 0.3), solid(west, 0.0, east, AFT + 0.1), solid(1.5, AFT, west, DOOR - 0.6), solid(1.5, DOOR + 0.6, west, 16.0), solid(east, AFT, W, 14.9), solid(5.0, 14.9, W, 16.0),
        solid(4.2, 15.9, W, 18.6), solid(0.0, FORE - 0.4, 4.4, 18.6), solid(1.5, 15.9, 2.2, FORE), solid(0.0, 0.0, 1.5, 8.6), solid(0.0, 11.4, 1.5, 18.6),
        # ── the plank, the ropes ──
        {"type": "loopplank", "pos": [-0.9, 0.0, DOOR], "to": [1.95, 0.05, DOOR], "yaw": 0, "size": [2.8, 0.1, 1.2], "collide": False}, loose("mooring", [-0.7, 0.55, 4.9], [0.1, 0.1, 0.1], 0, to=[1.75, 0.5, 2.4], sag=0.2, round=0.12), loose("mooring", [-0.7, 0.55, 12.4], [0.1, 0.1, 0.1], 0, to=[1.75, 0.5, 15.6], sag=0.25, round=0.12),
        # ── what they left ──
        *vests, loose("hero", [3.8, WATER - 0.02, 7.2], [0.45, 0.2, 0.4], 40, name="life_vest"), loose("hero", [4.2, WATER - 0.02, 12.6], [0.45, 0.2, 0.4], 200, name="life_vest"), loose("hero", [4.3, 0.02, 5.1], [0.4, 0.35, 0.4], 160, name="teddybeer"),
        loose("hero", [3.75, 0.01, 11.5], [0.4, 0.3, 0.2], 70, name="herenschoen"), loose("koffers", [3.0, 0.0, 15.2], [1.3, 0.7, 0.6], 86, count=2, seed=71), loose("flotsam", [MID, WATER, 6.0], [1.0, 0, 6.0], 0, count=26, planks=0, seed=81), loose("flotsam", [MID, WATER, 13.0], [1.0, 0, 5.0], 0, count=22, planks=0, seed=82),
        loose("ballon", [4.95, 0.7, 4.72], [0.3, 1.2, 0.3], 0, high=1.2),
    ]
    s["lights"] = [
        # The main one: the army's mast on the quay, in through the glass and its hands, over the tables, onto the far seats and the floor.
        light("spot", [-9.0, 5.6, 15.5], COLD, 9000, 3.0, 30.0, look_at=[4.4, 0.2, 9.4], spot_angle=66, blend=0.25, radius=0.05, unseen=True, people_power=1500.0),
        # Against it: the lamps on the tables.
        *[light("point", [round(MID + side * 1.32, 2), 0.98, z], WARM, 7.0, 0.7, 3.0, radius=0.05, unseen=True) for z, side in tables() if round(z * 10) % 2 == 0 or z > 12],
    ]
    for shot, x, y, z, tx, tz, power in (("p", 0.0, 2.6, 13.6, 1.2, 10.0, 90.0), ("a", 3.9, 1.85, 12.2, 4.0, 6.0, 140.0), ("f", 3.9, 1.85, 6.6, 4.0, 13.0, 140.0), ("w", 6.6, 2.4, 12.4, 3.6, 15.2, 160.0)):
        s["lights"].append(dict(light("area", [x, y, z], [1.0, 0.8, 0.62], 0.0, 0.0, 9.0, look_at=[tx, 0.9, tz]), people_power=power, for_shot=shot))
    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.012, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120, "storm": {"seed": 9, "glow": [[256, 1.0], [318, 0.4]], "moon": [290, 0.42], "light": 0.3}}
    s["render"] = {"exposure": 1.15, "reach": 60.0, "beyond": 0.35, "bloom": {"threshold": 1.0, "strength": 0.34, "size": 0.5, "haze": {"color": [0.03, 0.036, 0.05], "start": 16.0, "depth": 160.0, "strength": 0.4}}}
    s["fx"] = [{"kind": "flicker", "pos": [5.3, 1.0, 6.5], "amount": 0.2, "radius": 3.0, "seed": 5}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("p", [-2.6, 1.5, 15.6], [2.4, 1.1, 8.6], 50, [-0.6, 8.0], [2.2, 12.0], 2),                  # over the plank: all of it lit, and the hands
        shot("a", [3.72, 1.5, 14.6], [4.25, 0.85, 4.0], 52, [2.2, 0.0], [W, 9.4]),                       # aft: the tables, a lamp on each
        shot("f", [4.28, 1.5, 3.6], [3.8, 0.85, 14.0], 52, [2.2, 9.4], [W, 14.4]),                       # forward: the wheel
        shot("w", [7.7, 1.25, 11.4], [3.2, 0.95, 15.6], 50, [2.2, 14.4], [W, D], 2),                    # from the water, in between the hands: him
    ]
    interactable(s, "boat", pos=[1.2, 1.0, 10.0], radius=1.3)
    interactable(s, "first_aid_boat", pos=[4.4, 0.9, 15.75], radius=1.1)
    if not any(i["id"] == "handen" for i in s["interactables"]):
        s["interactables"].append({"id": "handen", "kind": "examine", "pos": [4.3, 1.0, 5.6], "radius": 1.3,
                                   "text": "Handprints, all down the glass, both sides, hundreds. You rub at one with your sleeve. It doesn't come off. It's on the outside."})
    for e in s["enemies"]:
        if e["id"] == "de_schipper":
            e["pos"], e["yaw"] = [3.95, 0.0, 15.3], 0
    s["dead"] = [{"pos": [4.0, 0.0, 3.6], "yaw": 176, "variant": 1, "prone": True, "blood": 0.35}]
    return s


house.MAKERS["rondvaartboot"] = rondvaartboot

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["rondvaartboot"])
