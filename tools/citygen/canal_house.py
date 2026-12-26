# damned_waters/tools/citygen/canal_house.py
"""Purpose: the vertical slice's rooms (the canal house and the Herengracht outside it), laid out and
dressed to docs/art_direction.md. Reads a room's file for its story (ids, texts, items, who's in it),
replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent.

  DW_ROOMS=<dir>/ python3 tools/citygen/canal_house.py [room ...]

ELI5: the stage manager's plan for one house: where every chair stands, and where every light hangs.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ROOMS = REPO / "game" / "data" / "rooms"
OUT = Path(os.environ.get("DW_ROOMS", str(ROOMS)))
FLOOD = 0.6              # m: how high the water stood in the house, and in the street outside it
FILM = 0.0025            # m: what still lies on the floors
LAMP = [1.0, 0.55, 0.24]     # a silk shade
FLAME = [1.0, 0.56, 0.24]
TOWER = [0.72, 0.86, 1.0]    # the army's floodlight on the quay: the house's one cold light
SOAK = {}                # (a model's own materials take the room's wear)


def ph(model, pos, yaw=0.0, scale=1.0, size=None, **k):
    """A scanned piece, wet to the line like everything else; solid only if it's given a size."""
    p = {"type": "model", "model": f"ph:{model}", "pos": pos, "yaw": yaw, "scale": scale, "weather": SOAK, **k}
    if size:
        p["size"] = size
    else:
        p["collide"] = False
    return p


def loose(kind, pos, size, yaw=0.0, **k):
    return {"type": kind, "pos": pos, "size": size, "yaw": yaw, "collide": False, **k}


def light(kind, pos, color, power, energy, reach, **k):
    return {"kind": kind, "pos": pos, "color": color, "blender_power": power, "godot_energy": energy, "range": reach, **k}


def without(props, *kinds):
    return [p for p in props if p["type"] not in kinds]


def interactable(spec, iid, **changes):
    for i in spec["interactables"]:
        if i["id"] == iid:
            i.update(changes)
            return i
    raise KeyError(f"{spec['id']}: no '{iid}'")


def drop(spec, *iids):
    spec["interactables"] = [i for i in spec["interactables"] if i["id"] not in iids]


# ── The front parlour ────────────────────────────────────────────────────────────
def voorkamer(s):
    """Marit's parlour. They had an evening's warning: the carpet rolled up, the good chairs, the books
    and the ship on the table, the sofa stood on bricks. Then the canal came in over the sills."""
    W, D, H = 6.68, 7.43, 3.85
    velvet = {"manor": "velvet", "color": [0.23, 0.115, 0.022]}
    s.update(style="manor", flood=FLOOD, height=H,
             manor={"wainscot": 0.9, "crown": 3.42, "water": FILM, "beams": {"count": 5},
                    "peel": [{"side": "west", "u": 4.1, "v": 1.75, "w": 0.8, "h": 1.0}]})
    win = dict(kind="window", width=1.3, sill=0.42, height=2.72)
    s["walls"] = {"south": {"openings": [dict(win, center=1.15, shutter=[80, 58]), dict(win, center=3.34, tape=True),
                                          dict(win, center=5.53, missing=[[1, 0, True], [2, 1, True]], shutter=[74, 80])]},
                  "east": {"openings": [{"kind": "door", "center": 5.6, "width": 0.95, "height": 2.45, "hinge": "left", "style": "manor"}]}}
    s.pop("ceiling_beams", None)
    p = [
        {"type": "chimneypiece", "pos": [6.28, 0, 2.6], "yaw": -90, "size": [2.9, H, 0.8], "crown": 3.42, "picture_value": 1.7},
        {"type": "kussenkast", "pos": [0.42, 0, 2.55], "yaw": 90, "size": [2.0, 2.4, 0.74]},
        {"type": "bolpoot", "pos": [4.1, 0, 1.95], "yaw": 90, "size": [1.95, 0.8, 1.0]},
        ph("ArmChair_01", [5.2, 0, 4.55], -150, 1.0, [0.8, 1.05, 0.8]),
        ph("GreenChair_01", [2.35, 0.33, 6.3], 205, 1.0, [0.9, 0.7, 0.9], roll=-88),
        # what they saved, on the table
        loose("carpet_roll", [4.37, 0.8, 1.9], [2.35, 0.27, 0.27], 88, tail=0.0),
        ph("GreenChair_01", [4.2, 1.87, 1.4], 200, 1.0, pitch=0, roll=180),
        ph("dutch_ship_medium", [5.79, 1.24, 3.24], -90, fit=[0.62, 0.6, 0.24]),
        loose("book_stack", [3.74, 0.8, 1.62], [0.2, 0.4, 0.28], 14, count=8, seed=3),
        loose("book_stack", [3.82, 0.8, 1.27], [0.2, 0.3, 0.28], -20, count=5, seed=5),
        ph("standing_picture_frame_01", [3.72, 0.8, 2.02], -70, 1.0),
        ph("standing_picture_frame_02", [3.7, 0.8, 2.8], -120, 0.8),
        loose("pleated_lamp", [3.76, 0.8, 2.32], [0.42, 0.6, 0.42], 0, strength=3.2, color=[1.0, 0.5, 0.17]),
        # the mantel
        ph("mantel_clock_01", [5.8, 1.24, 2.6], -90, 1.2),
        ph("ceramic_vase_02", [5.79, 1.24, 1.78], 0, 0.9),
        {"type": "candlestick", "pos": [5.77, 1.24, 2.1], "size": [0.11, 0.5, 0.11], "collide": False},
        {"type": "candlestick", "pos": [5.8, 1.24, 1.95], "size": [0.11, 0.42, 0.11], "collide": False},
        {"type": "candlestick", "pos": [5.79, 1.24, 2.93], "size": [0.11, 0.46, 0.11], "collide": False},
        # the kaststel on the cupboard
        ph("ceramic_vase_02", [0.42, 2.4, 2.55], 0, 1.35), ph("ceramic_vase_01", [0.4, 2.4, 1.95], 0, 0.95), ph("ceramic_vase_01", [0.4, 2.4, 3.15], 40, 0.95),
        # the sofa on its bricks
        ph("Sofa_01", [0.62, 0.115, 5.3], 90, 1.15, [1.85, 0.95, 0.78]),
        loose("bricks", [0.32, 0, 4.55], [0.2, 0.11, 0.2]), loose("bricks", [0.86, 0, 4.57], [0.2, 0.11, 0.2], 8, seed=2),
        loose("bricks", [0.32, 0, 6.06], [0.2, 0.11, 0.2], 3, seed=3), loose("bricks", [0.88, 0, 6.03], [0.2, 0.11, 0.2], -6, seed=4),
        ph("throw_pillows_01", [0.6, 0.62, 5.75], 80, 0.7, tint=[0.35, 0.4, 0.5]),
        # what the water left
        loose("papers", [3.5, 0, 4.7], [2.6, 0.02, 1.9], 0, count=15, seed=1),
        loose("papers", [5.0, 0, 6.6], [2.2, 0.02, 1.0], 0, count=12, seed=2),
        loose("papers", [1.9, 0, 3.4], [1.4, 0.02, 1.8], 0, count=12, seed=3),
        ph("dry_branches_medium_01", [4.7, 0.0, 6.95], 20, 0.8),
        ph("bark_debris_01", [5.6, 0.0, 6.9], 80, 0.8), ph("bark_debris_01", [3.0, 0.0, 5.75], 190, 0.5),
        ph("wooden_bucket_01", [2.95, 0, 6.9], 40, 1.0, [0.32, 0.35, 0.32]),
        ph("rubber_boots", [6.38, 0, 4.78], -60, 1.0),
        loose("towels", [6.32, 0, 6.5], [1.0, 0.13, 0.2], 78),
        loose("book_stack", [5.05, 0, 3.35], [0.2, 0.1, 0.28], 40, count=2, seed=9, grow=1.1),
        # the writing desk
        {"type": "desk", "pos": [2.6, 0.0, 0.42], "yaw": 0, "size": [1.4, 0.78, 0.62], "typewriter": True},
        ph("gallinera_chair", [2.72, 0, 1.18], 158, 1.0, [0.55, 1.0, 0.55]),
    ]
    rod = 3.24
    for c in (1.15, 3.34, 5.53):   # a pair of velvet curtains to each window (the wall faces north: local x runs the other way)
        for k, side in ((-1, "right"), (1, "left")):
            q = loose("drape", [round(c + k * 0.74, 3), 0, D - 0.17], [0.58, rod, 0.17], 180, side=side, tie=1.05, material=velvet)
            if k < 0:
                q.update(rod=2.2, rod_x=-0.74)
            p.append(q)
    s["props"] = p
    s["lights"] = [
        light("spot", [4.7, 7.4, 15.8], TOWER, 70000, 46, 15.0, look_at=[3.4, 0.6, 5.6], spot_angle=42, radius=0.1, stand_in=[4.2, 4.8, 11.7], shadow=9.0),
        light("point", [3.76, 1.2, 2.32], LAMP, 45, 2.0, 7.0, radius=0.05),
        light("point", [5.77, 1.83, 2.1], FLAME, 2.4, 0.3, 4.0, radius=0.012, flicker=True),
        light("point", [5.79, 1.79, 2.93], FLAME, 2.4, 0.3, 4.0, radius=0.012, flicker=True),
        light("area", [1.6, 3.3, 1.2], [0.8, 0.86, 1.0], 60, 1.1, 8.0, look_at=[3.8, 0.0, 5.2], size=2.4),   # (what comes back off the walls behind the lens)
        light("area", [3.34, 3.2, 7.2], [0.5, 0.62, 0.9], 45, 0.0, 6.0, look_at=[3.34, 0.4, 3.0], size=3.0),
    ]
    s["world"] = {"color": [0.016, 0.02, 0.032], "strength": 2.2}
    s["render"] = {"exposure": 1.2, "air": 0.009, "bloom": {"threshold": 1.2, "strength": 0.3, "size": 0.55}}
    s["shots"] = [{"id": "a", "pos": [1.05, 1.8, 0.5], "look_at": [4.4, 0.98, 5.1], "fov": 48, "zone": {"min": [0.0, 1.55], "max": [6.68, 7.43]}, "priority": 1}] + \
                 [x for x in s["shots"] if x["id"] != "a"]
    interactable(s, "note_marit", pos=[3.62, 0.83, 2.6])
    interactable(s, "cellar_key", pos=[5.76, 1.27, 2.32])
    return s


# ── The entrance hall ────────────────────────────────────────────────────────────
def gang(s):
    """The hall: marble and Delft to the waterline and past it, the stair with a cupboard come down it, the
    family's coats still on their pegs, sandbags against a door that held the water and not much else."""
    W, D, H = 2.1, 10.0, 3.6
    s.update(style="manor", flood=FLOOD, height=H,
             manor={"wainscot": 1.17, "tiles": True, "crown": 3.3, "water": FILM, "hanging": None,
                    "plaster": {"manor": "lime"}, "beams": {"count": 13, "depth": 0.13, "width": 0.13, "corbels": False},
                    "floor": {"kind": "marble", "slab": 0.42}})
    s["walls"] = {"south": {"openings": [{"kind": "door", "style": "front", "center": 1.05, "width": 1.12, "height": 3.16}]},
                  "west": {"openings": [{"kind": "door", "center": 8.17, "width": 0.95, "height": 2.45, "hinge": "right", "style": "manor", "overdoor": False},
                                        {"kind": "door", "center": 1.2, "width": 0.9, "height": 2.3, "hinge": "left", "style": "manor", "overdoor": False}]},
                  "north": {"openings": [{"kind": "door", "center": 0.6, "width": 0.8, "height": 2.05, "style": "manor", "overdoor": False}]}}
    for k in ("ceiling_beams", "exterior"):
        s.pop(k, None)
    s["props"] = [
        {"type": "staircase", "pos": [1.655, 0, 3.55], "yaw": 0, "size": [0.85, H, 3.3], "rail_side": -1, "missing": [9, 10, 11, 13]},
        ph("painted_wooden_cabinet_02", [1.62, 3.05, 2.55], 180, 0.78, pitch=-128, roll=6),
        ph("vintage_grandfather_clock_01", [1.86, 0, 6.3], -90, 1.0, [0.5, 2.2, 0.4]),
        loose("coats", [0.0, 0, 6.5], [1.5, 1.78, 0.2], 90, count=4, seed=2),
        ph("rubber_boots", [0.2, 0, 5.75], 70, 1.0), ph("rubber_boots", [0.22, 0, 6.2], 100, 0.72),
        ph("ornate_mirror_01", [2.075, 1.35, 7.55], -90, 1.25),
        ph("side_table_tall_01", [1.86, 0, 7.55], 0, 1.05, [0.38, 0.8, 0.38]),
        ph("antique_ceramic_vase_01", [1.86, 0.8, 7.55], 0, 0.62),
        ph("ClassicConsole_01", [0.24, 0, 3.6], 90, 0.8, [1.23, 0.76, 0.47]),
        ph("lantern_chandelier_01", [1.05, 2.66, 7.2], 20, 0.8, shadow=False),
        loose("bulb", [1.05, 2.83, 7.2], [0.06, 0.1, 0.06], color=[1.0, 0.6, 0.28], strength=60.0),
        loose("sandbags", [1.05, 0, 9.72], [1.5, 0.42, 0.3], 180),
        loose("papers", [1.0, 0, 7.6], [1.5, 0.02, 3.0], 0, count=14, seed=4),
        loose("papers", [0.9, 0, 5.2], [1.0, 0.02, 1.6], 0, count=6, seed=6),
        ph("bark_debris_01", [1.75, 0, 9.1], 60, 0.5), ph("dry_branches_medium_01", [0.4, 0, 9.0], 110, 0.55),
        ph("fancy_picture_frame_01", [0.012, 1.72, 2.4], 90, 1.0), ph("hanging_picture_frame_02", [0.018, 1.85, 5.0], 90, 0.8),
    ]
    s["lights"] = [
        light("point", [1.05, 2.86, 7.2], [1.0, 0.58, 0.27], 48, 1.8, 6.0, radius=0.05, flicker=True),
        light("spot", [0.1, 7.0, 18.6], TOWER, 60000, 34, 14.0, look_at=[1.05, 1.2, 7.6], spot_angle=26, radius=0.08, stand_in=[0.6, 4.4, 13.6], shadow=6.0),
        light("area", [1.0, 3.2, 3.4], [0.62, 0.74, 1.0], 70, 1.2, 7.0, look_at=[0.9, 0.4, 7.0], size=1.2),
        light("spot", [0.55, 3.3, 1.5], [0.55, 0.68, 1.0], 120, 0.4, 5.0, look_at=[0.6, 0.0, 0.05], spot_angle=80),
    ]
    s["world"] = {"color": [0.018, 0.022, 0.032], "strength": 1.4}
    s["render"] = {"exposure": 1.0, "air": 0.011, "bloom": {"threshold": 1.2, "strength": 0.3, "size": 0.55}}
    b = {"id": "b", "pos": [0.46, 1.52, 4.05], "look_at": [1.1, 1.08, 9.6], "fov": 52, "zone": {"min": [0.0, 5.8], "max": [2.1, 10.0]}}
    s["shots"] = [b if x["id"] == "b" else x for x in s["shots"]]
    return s


# ── The Herengracht ──────────────────────────────────────────────────────────────
def herengracht(s):
    """The quay outside. The army stood a floodlight here to watch the water and left it burning at the
    house's front; past it the canal runs to a bridge whose lamps still come on every night at dusk."""
    o = s["outdoor"]
    o["tide"] = FLOOD
    s["flood"] = FLOOD
    house = next(f for f in o["facades"] if f.get("skin_below"))
    u = lambda c: c + 0.30   # (from the parlour's own measure to the front's)
    house["holes"] = [{"u0": u(c) - 0.65, "u1": u(c) + 0.65, "v0": 0.42, "v1": 3.14, "stone": True} for c in (1.15, 3.34, 5.53)] + \
                     [{"u0": 7.77, "u1": 8.89, "v0": 0.0, "v1": 3.16, "stone": True}]
    house["lit"] = 0.0
    o["canal"]["x"] = [-75.0, 100.0]
    o["canal"]["lit"] = 0.34
    o["bridges"] = [b for b in o["bridges"] if b["x0"] > 0] + [
        {"x0": -47.0, "x1": -40.0, "z0": 8.7, "z1": 33.7, "hump": 1.3, "water": -1.6, "deck": {"ph": "cobblestone_02", "tint": [0.4, 0.4, 0.42]},
         "arches": [[14.7, 5.0, 1.5], [21.2, 6.0, 1.9], [27.7, 5.0, 1.5]]}]
    o["rows"] = [{"from": -75.0, "to": -14.2, "line": 0.0, "facing": "south", "lit": 0.3}]
    s["props"] = [p for p in s["props"] if not (p["type"] == "elm" and p["pos"][0] == 24.5) and p.get("model") != "ph:covered_car"
                  and p.get("model") != "ph:outdoor_table_chair_set_01"]
    s["props"] += [
        {"type": "elm", "pos": [29.3, 0.0, 7.75], "size": [0.55, 13.0, 0.55], "seed": 23, "depth": 7},
        {"type": "light_tower", "pos": [17.7, 0.0, 7.7], "yaw": 180, "size": [1.6, 7.4, 1.2]},
        {"type": "vehicle", "pos": [10.4, -0.1, 5.4], "yaw": 84, "size": [1.8, 1.45, 4.2], "model": "car_v70"},
        loose("sandbags", [20.7, 0, 0.55], [2.6, 0.56, 0.35], 0),
        loose("sandbags", [15.4, 0, 0.5], [6.4, 0.42, 0.35], 0),
    ]
    s["lights"] = [l for l in s["lights"] if l["kind"] != "spot"]
    s["lights"][0]["blender_power"] = 0.2
    s["lights"].insert(0, light("spot", [17.7, 7.4, 7.7], TOWER, 26000, 14, 13.0, look_at=[18.2, 1.0, 0.6], spot_angle=74, radius=0.1, shadow=4.0))
    s["render"] = {"exposure": 1.1, "bloom": {"threshold": 0.9, "strength": 0.35, "size": 0.55, "haze": {"color": [0.03, 0.04, 0.06], "start": 14.0, "depth": 80.0, "strength": 0.62}},
                   "air": 0.012, "air_box": [[11.0, 0.05, 0.05], [25.0, 8.6, 9.5]]}
    c = {"id": "c", "pos": [33.0, 2.7, 9.9], "look_at": [15.5, 2.35, 5.3], "fov": 40, "zone": {"min": [8.5, 0.0], "max": [24.0, 8.7]}, "priority": 1}
    s["shots"] = [c if x["id"] == "c" else x for x in s["shots"]]
    return s


MAKERS = {"voorkamer": voorkamer, "gang": gang, "herengracht": herengracht}


def write(spec, out=None):
    out = out or OUT
    out.mkdir(parents=True, exist_ok=True)
    f = out / f"{spec['id']}.json"
    f.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return f


def main(argv=None):
    for rid in (argv if argv is not None else sys.argv[1:]) or MAKERS:
        spec = json.loads((ROOMS / f"{rid}.json").read_text(encoding="utf-8"))
        print("[house]", write(MAKERS[rid](spec)))


if __name__ == "__main__":
    main()
