# damned_waters/tools/citygen/bloemenkraam.py
"""Purpose: stall four of the Bloemenmarkt, from inside: a glasshouse on a barge where somebody went on making funeral
wreaths until nobody was left to order one. Its frame and its glass are the street's (tools/citygen/bloemenmarkt.py);
this is what stands in it. Works as canal_house.py does (and through it).

  DW_ROOMS=<dir>/ python3 tools/citygen/bloemenkraam.py

ELI5: a lit greenhouse at night, with the work still on the bench.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph
from thorbeckeplein import WATER

W, D = 7.0, 4.5
WARM, MOON = [1.0, 0.7, 0.42], [0.55, 0.7, 1.0]


def bloemenkraam(s):
    s["_file"] = ("damned_waters/game/data/rooms/bloemenkraam.json \u2014 RoomSpec for stall four of the Bloemenmarkt (the city storey): inside a glasshouse on a barge in the Singel, a florist's "
                  "bench with a wreath half made on it, the finished ones hung round the glass. Laid out by tools/citygen/bloemenkraam.py. Its frame, roof and front are the "
                  "market's: \"outdoor\" with no rain, so no walls of its own are built.")
    s.update(lighting="physical", flood=0.05, footsteps="wood", height=2.8)
    s["outdoor"] = {"rain": False, "tide": house.FLOOD, "ground": [], "lamps": [], "facades": [], "rows": [], "window_rooms": ["warm_bar"]}
    for k in ("exterior", "ceiling_beams", "manor", "style"):
        s.pop(k, None)
    wreath = lambda x, y, z, yaw, seed, colour="wit", **k: loose("krans", [x, y, z], [0.62, 0.62, 0.15], yaw, seed=seed, colour=colour, **k)
    s["props"] = [
        {"type": "emmers", "pos": [3.0, 0.01, 1.2], "size": [4.4, 1.3, 1.5], "yaw": 0, "steps": [[0.0, 0.3], [0.3, -0.06], [0.6, -0.42], [0.9, -0.78]], "stock": ["wit", "nacht", "rood"], "seed": 41},
        {"type": "werkbank", "pos": [5.95, 0.01, 2.2], "size": [1.7, 0.92, 0.72], "yaw": -90, "power": 190.0, "seed": 1},
        ph("gallinera_chair", [5.0, 0.01, 2.5], 74, 1.0, [0.55, 1.0, 0.55]),
        loose("droogbloemen", [3.5, 2.5, 4.5], [6.8, 0.3, 4.4], 0, count=54, seed=6),
        # the finished ones: along the glass at the west end, and what there was no nail left for
        wreath(0.17, 1.42, 1.5, 90, 11), wreath(0.17, 1.46, 2.25, 90, 12, "rood", text="VOOR ALTIJD"), wreath(0.17, 1.4, 3.0, 90, 13, "nacht"), wreath(0.17, 2.12, 1.9, 90, 14, "wit", text="VOOR OMA"), wreath(0.17, 2.1, 2.64, 90, 15, "wit"),
        wreath(0.3, 0.36, 3.5, 78, 16, "rood", pitch=-16), wreath(0.42, 0.36, 2.7, 84, 17, "wit", pitch=-18), wreath(0.62, 0.36, 3.0, 70, 18, "wit", pitch=-22, text="PAPA"),
        wreath(6.83, 1.5, 3.55, -90, 19, "wit"), wreath(6.83, 1.48, 1.0, -90, 20, "nacht"),
        {"type": "collider", "pos": [0.4, 0.0, 3.1], "size": [0.8, 0.8, 1.6]},
        loose("bloemenzee", [3.4, 0.014, 2.9], [5.6, 0, 2.6], 0, seed=9, stock=["wit", "rood"], petals=26, tulips=9), loose("flotsam", [5.0, 0.012, 2.9], [2.4, 0, 1.8], 0, count=46, planks=0, seed=10),
        loose("noveenkaarsen", [1.7, 0.01, 3.9], [1.3, 0.2, 0.3], 0, count=6, seed=8, out=0.2, power=3.0),
    ]
    s["lights"] = [
        light("point", [5.8, 1.45, 2.1], WARM, 0, 3.0, 6.0, radius=0.06),                                                              # (the clamp lamp: the plate's is in the prop)
        light("area", [3.3, 2.45, 2.7], WARM, 130, 1.2, 6.0, look_at=[3.0, 0.0, 2.2], size=1.6, unseen=True),
        light("spot", [9.4, 3.3, -7.2], MOON, 15000, 4.0, 18.0, look_at=[2.6, 0.7, 2.4], spot_angle=46, radius=0.08, shadow=3.0, unseen=True, people_power=7000),        # a boat's searchlight, off the Singel and in through the glass
        light("point", [1.7, 0.35, 3.8], [1.0, 0.16, 0.05], 8, 0.8, 3.0, radius=0.1, flicker=True, unseen=True),
    ]
    s["world"] = {"color": [0.014, 0.019, 0.03], "strength": 0.9}
    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 44, "cloud": [[0.005, 0.0095, 0.0165], [0.024, 0.036, 0.052]], "glow": [[270, 0.8, [0.5, 0.17, 0.05]], [90, 0.4, [0.3, 0.06, 0.14]]], "moon": [100, 0.42], "light": 0.95}}
    s["render"] = {"exposure": 1.25, "air": 0.006, "bloom": {"threshold": 1.0, "strength": 0.34, "size": 0.55}}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [6.55, 1.95, 4.2], [1.7, 1.0, 1.4], 60, [0.0, 0.0], [3.9, D]),               # in at the door: the buckets, the wreaths
        shot("b", [0.75, 1.75, 4.15], [5.6, 0.95, 1.7], 58, [3.7, 0.0], [W, D]),                 # her bench, the Singel behind it
    ]
    interactable(s, "dressing", pos=[5.7, 0.97, 2.9], radius=1.1)
    interactable(s, "tin", pos=[5.7, 1.0, 1.6], radius=1.0)
    interactable(s, "window", pos=[5.2, 1.0, 0.9], radius=1.5)
    if not any(i["id"] == "kransen" for i in s["interactables"]):
        s["interactables"].append({"id": "kransen", "kind": "examine", "pos": [0.9, 1.2, 2.2], "radius": 1.4,
                                   "text": "RUST ZACHT. VOOR OMA. PAPA. Ten wreaths done, the eleventh on the bench. The order book says thirty. No names after the ninth, only numbers."})
    s["dead"] = []
    return s


house.MAKERS["bloemenkraam"] = bloemenkraam

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["bloemenkraam"])
