# damned_waters/tools/citygen/canal_cellars.py
"""Purpose: what lies under the canal house, laid out and dressed to docs/art_direction.md: the souterrain, the
flooded cellar and the water gate's tunnel, on the way from the house to the street. Works as canal_house.py does (and through it):
reads a room's file for its story, replaces its set, writes it to DW_ROOMS.

  DW_ROOMS=<dir>/ python3 tools/citygen/canal_cellars.py [room ...]

ELI5: the same stage manager as upstairs, sent down with a lamp.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import FLAME, LAMP, TOWER, interactable, light, loose, ph

STANDS = 0.28            # m: the water that never drained out of the cellar and the tunnel
FULL = 2.0               # m: how high it stood down here (nearly to the beams)


def kelder(s):
    """The cellar: brick vaults on oak beams, bins of wine with the best ones gone, casks, a lamp still burning on
    its hook. Black water to the knee; the canal's gate at the end, and cold light through its bars."""
    W, D, H = 4.4, 8.2, 2.5
    s.update(style="cellar", flood=FULL, height=H, lighting="physical", manor={"water": STANDS}, water={"y": STANDS},
             cellar={"water": STANDS, "vaults": {"count": 6, "rise": 0.2}, "wall": {"lime": 0.72}})
    s["walls"] = {"south": {"openings": [{"kind": "door", "style": "grate", "center": 2.2, "width": 1.6, "height": 1.9, "hinge": "left"}]},
                  "north": {"openings": [{"kind": "door", "center": 2.2, "width": 0.9, "height": 2.05, "hinge": "left"}]}}
    s.pop("ceiling_beams", None)
    pier = lambda x: {"type": "brick_pier", "pos": [x, 0.0, 4.1], "size": [0.42, 2.08, 0.42], "water": STANDS}
    s["props"] = [
        pier(1.4), pier(3.0),
        {"type": "wine_bins", "pos": [4.13, 0.0, 2.55], "yaw": -90, "size": [2.35, 1.86, 0.52], "bays": 3, "tiers": 2, "full": 0.8, "water": STANDS, "seed": 3},
        {"type": "wine_bins", "pos": [0.24, 0.0, 2.75], "yaw": 90, "size": [1.6, 1.86, 0.46], "bays": 2, "tiers": 2, "full": 0.42, "water": STANDS, "seed": 8},
        ph("wine_barrel_01", [0.4, 0.0, 5.6], 141, 1.0, [0.6, 0.9, 0.6]),
        {"type": "still", "pos": [0.5, 0.0, 4.72], "yaw": 90, "size": [0.75, 0.94, 0.95], "scale": 1.2},
        ph("wine_barrel_01", [3.95, 0.0, 5.3], 235, 1.0, [0.6, 0.9, 0.6]),
        {"type": "still", "pos": [3.92, 0.0, 6.15], "yaw": -90, "size": [0.75, 0.94, 0.95], "scale": 1.2},
        ph("wooden_crate_01", [3.8, 0.0, 0.62], 0, 1.0, [0.7, 0.6, 0.7]), ph("wooden_crate_01", [3.86, 0.6, 0.58], -160, 0.85, [0.5, 0.45, 0.5]),
        ph("wooden_crate_02", [0.45, 0.02, 7.55], 24, 0.8, pitch=9, roll=-6),          # (afloat in the corner)
        loose("lantern", [0.72, 2.08, 1.367], [0.2, 0.6, 0.2], drop=0.14),
        loose("flotsam", [3.3, STANDS + 0.004, 7.3], [1.6, 0.02, 1.2], 0, count=60, planks=2, seed=11),
        loose("flotsam", [0.9, STANDS + 0.004, 6.7], [1.1, 0.02, 1.4], 0, count=50, planks=1, seed=12),
        loose("bar_shadow", [2.2, 0.0, D + 0.13], [1.6, 1.9, 0.05]),
    ]
    s["lights"] = [
        light("spot", [2.95, 2.32, 15.4], TOWER, 6500, 26, 14.0, look_at=[1.75, 0.12, 3.6], spot_angle=22, radius=0.06, stand_in=[2.2, 1.6, 8.6], shadow=5.0, unseen=True),
        light("point", [0.72, 1.76, 1.367], FLAME, 34, 1.6, 6.0, radius=0.018, flicker=True),
        light("area", [2.2, 2.1, 7.4], [0.55, 0.7, 0.86], 16, 0.7, 6.0, look_at=[2.2, 0.2, 3.0], size=1.6),
        light("area", [2.2, 2.2, 0.6], [0.8, 0.72, 0.6], 7, 0.3, 5.0, look_at=[2.2, 0.3, 4.5], size=1.4),
    ]
    s["world"] = {"color": [0.012, 0.016, 0.02], "strength": 0.8}
    s["render"] = {"exposure": 1.75, "air": 0.0065, "bloom": {"threshold": 1.2, "strength": 0.3, "size": 0.55}}
    s["shots"] = [
        {"id": "a", "pos": [2.35, 1.78, 0.28], "look_at": [2.3, 0.72, 6.6], "fov": 58, "zone": {"min": [0.0, 0.0], "max": [W, 4.6]}, "priority": 1, "zoom": 1.0, "film_fills": False},
        {"id": "b", "pos": [3.7, 0.95, 7.8], "look_at": [1.45, 1.02, 0.8], "fov": 54, "zone": {"min": [0.0, 4.3], "max": [W, D]}, "priority": 1, "zoom": 1.0, "film_fills": False}]
    return s


def waterpoort(s):
    """The tunnel to the canal, and the reason the house is still standing: the flood door is shut, with the whole
    Herengracht leaning on it. Steps up to the street, the floodlight coming down them with the water."""
    s.update(style="cellar", flood=FULL, height=2.8, lighting="physical", manor={"water": STANDS}, water={"y": STANDS},
             cellar={"water": STANDS, "tunnel": {"spring": 1.6}, "wall": {"lime": 0.2}})
    s["walls"] = {"north": {"openings": [{"kind": "door", "style": "grate", "center": 1.2, "width": 1.6, "height": 1.9, "hinge": "left"}]},
                  "south": {"openings": []},
                  "east": {"openings": [{"kind": "door", "style": "grate", "center": 6.6, "width": 1.0, "height": 2.0, "hinge": "left", "stairs": "up", "steps": 11, "rise": 0.27}]}}
    for k in ("vault", "exterior", "sky"):
        s.pop(k, None)
    s["props"] = [
        {"type": "flood_door", "pos": [1.2, 0.0, 7.9], "yaw": 180, "size": [1.86, 2.1, 0.3], "water": STANDS, "collide": False},
        {"type": "rowing_boat", "pos": [0.66, -0.2, 3.9], "yaw": 87, "roll": 7, "size": [3.3, 0.55, 1.15]},
        ph("wooden_crate_01", [1.85, 0.06, 1.9], 33, 1.0, pitch=5), ph("wine_barrel_01", [2.02, 0.02, 7.4], 70, 0.9, roll=6),
        loose("lantern", [2.12, 2.3, 2.7], [0.2, 0.6, 0.2], drop=0.2),
        loose("flotsam", [1.75, STANDS + 0.004, 6.9], [1.0, 0.02, 1.4], 0, count=80, planks=2, seed=21),
        loose("flotsam", [1.7, STANDS + 0.004, 3.6], [1.0, 0.02, 2.6], 0, count=50, planks=1, seed=22),
    ]
    s["lights"] = [
        light("spot", [10.2, 6.9, 6.75], TOWER, 20000, 30, 14.0, look_at=[1.3, 0.5, 6.4], spot_angle=20, radius=0.08, stand_in=[4.6, 3.0, 6.7], shadow=5.0),
        light("point", [2.1, 1.93, 2.7], FLAME, 70, 1.4, 6.0, radius=0.018, flicker=True),
        light("area", [1.3, 2.3, 6.4], [0.55, 0.7, 0.86], 45, 0.7, 6.0, look_at=[1.0, 0.6, 1.0], size=1.0),
    ]
    s["world"] = {"color": [0.012, 0.016, 0.026], "strength": 0.9}
    s["render"] = {"exposure": 1.3, "air": 0.01, "bloom": {"threshold": 1.2, "strength": 0.3, "size": 0.55}}
    s["shots"] = [
        {"id": "a", "pos": [1.5, 1.62, 0.35], "look_at": [1.12, 0.95, 7.9], "fov": 54, "zone": {"min": [0.0, 0.0], "max": [2.4, 4.5]}, "priority": 1, "zoom": 1.0, "film_fills": False},
        {"id": "b", "pos": [0.42, 1.5, 7.25], "look_at": [1.62, 0.78, 0.2], "fov": 60, "zone": {"min": [0.0, 4.5], "max": [2.4, 7.9]}, "priority": 1, "zoom": 1.0, "film_fills": False}]
    interactable(s, "mouth", text="The flood door, shut and barred. The whole canal is leaning on the other side. Something out there leans on it too.")
    return s


def souterrain(s):
    """The half-basement they did up: plaster, a concrete floor, an oak stair, a steel window onto the light well.
    They sandbagged the glass and stood a pump by it. Out there, in the rain, somebody is standing up to the shins."""
    W, D, H = 4.6, 7.0, 2.9
    s.update(style="cellar", flood=house.FLOOD, height=H, lighting="physical", manor={"water": 0.004},
             cellar={"finish": "plaster", "water": 0.004, "beams": {"count": 3}, "hole": [3.45, 0.0, 4.6, 2.5],
                     "well": {"depth": 1.6, "top": 4.2, "water": 0.12, "falls": 5}})
    s["walls"] = {"west": {"openings": [{"kind": "window", "steel_grid": True, "grid": [4, 3], "center": 2.6, "width": 2.6, "sill": 0.15, "height": 2.35, "missing": [[1, 0]]}]},
                  "south": {"openings": [{"kind": "door", "center": 2.3, "width": 0.9, "height": 2.1, "hinge": "right"}]}}
    for k in ("exterior", "ceiling_beams"):
        s.pop(k, None)
    s["props"] = [
        {"type": "oak_stair", "pos": [3.98, 0.0, 1.78], "yaw": 0, "size": [0.95, H, 3.3], "rail_side": -1, "solid": True},
        {"type": "plinth", "pos": [1.0, 0.0, 2.6], "size": [0.42, 1.0, 0.42]}, ph("marble_bust_01", [1.0, 1.0, 2.6], 90),
        loose("hung_picture", [4.6, 1.6, 5.1], [1.5, 1.08, 0.05], -90, image="frozen_river"),
        ph("industrial_wall_sconce", [0.04, 1.85, 5.9], 90), ph("industrial_wall_sconce", [4.56, 1.85, 6.4], -90),
        loose("sandbags", [0.2, 0.0, 2.5], [2.3, 0.36, 0.3], 90),
        ph("wooden_bucket_01", [0.42, 0.0, 4.35], 30, 1.0),
        ph("ArmChair_01", [3.75, 0.0, 5.25], -118, 1.0, [0.8, 1.05, 0.8]),
        loose("towels", [2.3, 0.0, 6.86], [1.1, 0.12, 0.2], 180),
        loose("papers", [2.4, 0, 4.4], [2.2, 0.02, 2.2], 0, count=10, seed=14),
        loose("flotsam", [1.5, 0.006, 3.3], [2.2, 0.02, 2.4], 0, count=70, planks=0, seed=15),
        ph("bark_debris_01", [0.75, 0.0, 1.1], 40, 0.6),
    ]
    s["lights"] = [
        light("spot", [-4.0, 9.6, 1.9], TOWER, 60000, 30, 14.0, look_at=[0.35, 0.3, 3.15], spot_angle=20, radius=0.1, stand_in=[-0.9, 3.2, 2.4], shadow=5.0),
        light("point", [0.24, 1.9, 5.9], LAMP, 26, 1.2, 6.0, radius=0.03),
        light("point", [4.36, 1.9, 6.4], LAMP, 20, 1.0, 6.0, radius=0.03),
        light("area", [-0.95, 4.0, 2.8], [0.55, 0.68, 0.95], 90, 1.2, 7.0, look_at=[-0.6, 0.0, 2.8], size=1.4),
        light("area", [2.4, 2.6, 1.0], [0.62, 0.74, 1.0], 24, 0.3, 6.0, look_at=[2.4, 0.2, 5.0], size=1.4),
        light("point", [4.0, 4.6, 1.1], LAMP, 30, 0.4, 5.0, radius=0.1),      # (the hall's lamp, down the stairwell)
    ]
    s["world"] = {"color": [0.014, 0.018, 0.026], "strength": 1.0}
    s["render"] = {"exposure": 1.6, "air": 0.009, "bloom": {"threshold": 1.2, "strength": 0.3, "size": 0.55}}
    s["shots"] = [
        {"id": "a", "pos": [2.75, 1.72, 6.65], "look_at": [2.0, 0.98, 1.0], "fov": 56, "zone": {"min": [0.0, 0.0], "max": [W, 4.7]}, "priority": 1, "zoom": 1.0, "film_fills": False},
        {"id": "b", "pos": [0.5, 2.15, 0.45], "look_at": [2.75, 0.85, 6.4], "fov": 56, "zone": {"min": [0.0, 4.3], "max": [W, D]}, "priority": 1, "zoom": 1.0, "film_fills": False}]
    interactable(s, "lightwell", text="The light well. The street is coming down the far wall and the drain has given up. Someone is standing in it with his face to the glass. He isn't knocking.")
    return s


house.MAKERS.update(kelder=kelder, waterpoort=waterpoort, souterrain=souterrain)

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["souterrain", "kelder", "waterpoort"])
