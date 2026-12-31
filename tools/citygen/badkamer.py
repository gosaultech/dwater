# damned_waters/tools/citygen/badkamer.py
"""Purpose: the bathroom under the roof of Marit's house, laid out and dressed to docs/room_standard.md. No flood comes this high. The bath is full
to the roll of its rim, black and perfectly still, and there is hair on the water; wet feet go to it over the tiles, and none come back. The
roof light's glass has gone and the searchlight from the canal comes in through it, onto the bath. Reads the room's file for its story (ids,
texts), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS. Its walls and pieces are
tools/blender/badhuis.py's.

  DW_ROOMS=<dir>/ python3 tools/citygen/badkamer.py

ELI5: a held breath. Everything in here is waiting for one drop to fall.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph

W, D, H = 4.6, 5.4, 4.1
EAVE = 1.1
BATH = (2.05, 3.45)                  # its middle; it lies along z, its taps to the north
GLASS = {"side": "east", "center": 2.55, "width": 1.3, "from": 1.25, "to": 2.6}      # the roof light: along the ridge, and up the slope
COLD, FLAME, CANDLE = [0.62, 0.78, 1.0], [1.0, 0.45, 0.14], [1.0, 0.58, 0.24]


def light_through(aim, back=9.0):
    """Where a lamp has to hang outside to come through the middle of the roof light onto `aim`."""
    slope = ((W / 2) ** 2 + (H - EAVE) ** 2) ** 0.5
    up = (GLASS["from"] + GLASS["to"]) / 2 / slope
    pane = (W - W / 2 * up, EAVE + (H - EAVE) * up, GLASS["center"])
    d = [p - a for p, a in zip(pane, aim)]
    n = sum(v * v for v in d) ** 0.5
    return [round(p + v / n * back, 3) for p, v in zip(pane, d)]


def badkamer(s):
    s["_file"] = ("damned_waters/game/data/rooms/badkamer.json \u2014 RoomSpec for the bathroom under the roof of the canal house: tiled knee walls, the roof's timber overhead, a roof light with its glass gone, and a bath "
                  "full to the rim with black still water. Storey 2, not reachable yet (the stairs are blocked by the fallen wardrobe). Single source of truth for Blender (render) and the engine (collision, cameras, things). "
                  "Units: metres, Y up, north = -Z; placed in the house at \"origin\". Laid out by tools/citygen/badkamer.py.")
    s.update(style="zolder", flood=0.03, height=H, lighting="physical", footsteps="marble")
    s["roof"] = {"axis": "z", "eave": EAVE, "collar": 2.55, "trusses": [1.45, 3.6, 4.95], "material": {"ph": "roof_planks", "tint": [0.5, 0.42, 0.35]}, "timber": {"ph": "dark_wood", "tint": [0.42, 0.31, 0.22], "scale": 0.6}, "skylights": [GLASS]}
    s["manor"] = {"dado": 1.43, "water": 0.004}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    bx, bz = BATH
    s["props"] = [
        loose("volbad", [bx, 0.0, bz], [1.72, 0.63, 0.8], -90, hair=True, head=0.34, seed=5), solid(bx, bz, 0.84, 1.8, 0.65),
        loose("voetsporen", [0.0, 0.0, 0.0], [1.0, 0.0, 1.0], 0, path=[[3.35, 0.75], [3.3, 1.7], [3.05, 2.7], [2.72, 3.6]], step=0.4, seed=3),
        loose("hemd", [3.35, 0.0, 4.25], [0.62, 0.1, 0.74], 20),
        loose("wastafel", [1.05, 0.0, 0.02], [0.62, 0.86, 0.5], 0), solid(1.05, 0.3, 0.7, 0.6), ph("ornate_mirror_01", [1.05, 1.12, 0.05], 0, 0.9, fit=[0.62, 0.86, 0.08]),
        loose("geiser", [2.02, 1.32, 0.02], [0.34, 0.95, 0.34], 0), solid(2.02, 0.2, 0.4, 0.4, 0.3),
        loose("handdoekrek", [0.6, 0.0, 2.3], [0.72, 0.95, 0.35], 76), solid(0.6, 2.3, 0.45, 0.8),
        ph("wooden_stool_01", [1.1, 0.0, 3.05], 20, 1.0, fit=[0.36, 0.36, 0.36]), solid(1.1, 3.05, 0.4, 0.4, 0.4), *[loose("stompkaars", [x, 0.352, z], [0.06, h, 0.06], 0, seed=i) for i, (x, z, h) in enumerate(((1.06, 3.0, 0.11), (1.17, 3.09, 0.06), (1.04, 3.14, 0.035)))],
        ph("wooden_bucket_01", [0.62, 0.0, 4.75], 30, 1.0, fit=[0.38, 0.4, 0.38]), ph("jug_01", [1.1, 0.0, 4.65], 0, 1.0, fit=[0.2, 0.3, 0.2]), solid(0.75, 4.75, 1.0, 0.5, 0.4),
        loose("scherven", [3.75, 0.0, 2.7], [1.0, 0.0, 1.3], 0, count=36, seed=6),
        loose("flotsam", [4.1, 0.004, 3.0], [0.6, 0.02, 1.8], 0, count=22, planks=0, seed=7),
    ]
    aim = [bx + 0.1, 0.62, bz + 0.05]
    s["lights"] = [
        light("spot", light_through(aim), COLD, 30000, 6.0, 14.0, look_at=aim, spot_angle=24, blend=0.2, radius=0.07, stand_in=[3.3, 2.9, 2.6], shadow=3.0, unseen=True, people_power=9000),      # the searchlight over the canal, in at the roof, onto the bath
        light("spot", light_through([3.1, 0.0, 1.75]), COLD, 17000, 0.0, 14.0, look_at=[3.1, 0.0, 1.75], spot_angle=14, blend=0.3, radius=0.07, unseen=True),                                      # and its edge, down on the tiles where somebody walked
        light("point", [2.02, 1.46, 0.62], FLAME, 26, 0.8, 3.5, radius=0.04, unseen=True),                                                                                            # the geyser's flame
        light("point", [1.09, 0.55, 3.06], CANDLE, 30, 0.8, 3.5, radius=0.03, flicker=True, unseen=True),                                                                               # the candles by the bath
    ]
    s["world"] = {"color": [0.012, 0.016, 0.026], "strength": 0.8}
    s["render"] = {"exposure": 1.1, "air": 0.006, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = [{"kind": "flicker", "pos": [1.09, 0.6, 3.06], "amount": 0.16, "radius": 1.6, "seed": 4}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [1.6, 1.5, 0.78], [2.5, 0.62, 3.6], 60, [0.0, 1.6], [W, D]),              # past the towel, over the bath, to the window
        shot("b", [1.0, 1.3, 5.1], [2.55, 1.05, 0.9], 62, [0.0, 0.0], [W, 2.2], 2),             # low over the rim, back to the door
    ]
    interactable(s, "bath", pos=[bx + 0.75, 0.7, bz], radius=1.0)
    s["dead"] = []
    s.pop("materials", None)
    return s


house.MAKERS["badkamer"] = badkamer

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["badkamer"])
