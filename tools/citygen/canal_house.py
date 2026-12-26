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
        light("area", [1.6, 3.3, 1.2], [0.8, 0.86, 1.0], 55, 0.0, 6.0, look_at=[3.8, 0.0, 5.2], size=2.4),   # (what comes back off the walls behind the lens)
        light("area", [3.34, 3.2, 7.2], [0.5, 0.62, 0.9], 45, 0.0, 6.0, look_at=[3.34, 0.4, 3.0], size=3.0),
    ]
    s["world"] = {"color": [0.016, 0.02, 0.032], "strength": 2.2}
    s["render"] = {"exposure": 1.2, "air": 0.055, "bloom": {"threshold": 1.2, "strength": 0.3, "size": 0.55}}
    s["shots"] = [{"id": "a", "pos": [1.05, 1.8, 0.5], "look_at": [4.4, 0.98, 5.1], "fov": 48, "zone": {"min": [0.0, 1.55], "max": [6.68, 7.43]}, "priority": 1}] + \
                 [x for x in s["shots"] if x["id"] != "a"]
    interactable(s, "note_marit", pos=[3.62, 0.83, 2.6])
    interactable(s, "cellar_key", pos=[5.76, 1.27, 2.32])
    return s


MAKERS = {"voorkamer": voorkamer}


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
