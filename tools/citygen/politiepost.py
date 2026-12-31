# damned_waters/tools/citygen/politiepost.py
"""Purpose: the police post on the Rokin, laid out and dressed to docs/room_standard.md. They gave out the rifles and left. In the corridor
of cells behind the bars a searchlight still stands on its stool, and somebody has turned it round: it shines out, and lays the bars across
the whole office. Against it the bulb over the empty rifle racks, and the army's cold lamp in from the street. Reads the room's file for
its story (ids, texts, items, who's in it), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins
canal_house.MAKERS. The pieces are tools/blender/bureau.py's, the walls zakelijk.py's.

  DW_ROOMS=<dir>/ python3 tools/citygen/politiepost.py

ELI5: a lock-up turned inside out: the light is in the cells, and you're the one standing behind the bars' shadow.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph

W, D, H = 10.0, 9.95, 3.6
DOOR = 2.6375                        # the way in from the street (z, on the west wall)
GATE, WIDE = 2.0, 2.4                # the bars, on the east wall: their middle and width
COUNTER = (4.0, 5.2)                 # x of its middle; how far it comes from the north wall
CAGE = (7.3, 7.2)                    # the armoury: from here to the south-east corner
LAMP = [11.6, 1.12, 1.15]             # the searchlight in the corridor
BULB, STREET, HOT = [1.0, 0.62, 0.3], [0.62, 0.78, 1.0], [0.9, 0.96, 1.0]


def politiepost(s):
    s["_file"] = ("damned_waters/game/data/rooms/politiepost.json \u2014 RoomSpec for Politiepost Rokin (the city, district 3: Rokin): the police post on Rokin: a waiting room, the front counter behind its glass, desks, "
                  "and in the corner the armoury cage, stood open and empty; behind bars the corridor of cells, a searchlight still burning in it. Its front wall is the street's shopfront (\"facade\": the street builds "
                  "it); its door is the street's. Every business name is made up. Laid out by tools/citygen/politiepost.py.")
    s.update(style="zakelijk", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"dado": 1.5, "water": 0.006, "tile": {"manor": "tegel", "color": [0.36, 0.34, 0.25]}, "course": {"manor": "tegel", "color": [0.02, 0.05, 0.085]}, "wall": {"manor": "lime", "color": [0.4, 0.4, 0.34]},
                  "trim": {"manor": "paint", "color": [0.03, 0.05, 0.075]}, "floor": {"slab": 0.3, "materials": [{"manor": "terrazzo", "color": [0.085, 0.085, 0.078]}, {"manor": "terrazzo", "color": [0.17, 0.165, 0.145]}]},
                  "ceiling": {"beams": 3, "along": "x", "drop": 0.3, "material": {"manor": "lime", "color": [0.36, 0.35, 0.31]}, "pipes": [[1.05, 0.045], [1.22, 0.022], [8.9, 0.045]]}}
    (east,) = s["walls"]["east"]["openings"]
    east.update(kind="niche", center=GATE, width=WIDE, height=2.5)                # (bars: nothing he can walk through)
    hero = lambda name, x, z, yaw, y=0.0, **k: {"type": "hero", "name": name, "pos": [x, y, z], "yaw": yaw, "collide": False, **k}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    lade = lambda x, z, w, h, d, yaw=0, **k: loose("ladekast", [x, 0.0, z], [w, h, d], yaw, **k)
    made = lambda kind, x, z, w, h, d, yaw=0, **k: {"type": kind, "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d], **k}
    cx, long_ = COUNTER
    gx, gz = CAGE
    files = [([0, 0, 0.75, 0.3], 0), ([0.9, 0, 0, 0], 0), ([0, 0.5, 0, 0.95], 0), ([0, 0, 0, 0], 0)]
    s["props"] = [
        # ── the front counter, and who waited at it ──
        made("loket", cx, long_ / 2, long_, 1.08, 0.72, -90, seed=3, glass=[-2.55, 1.35], cracked=2, cap=True, phone=0.6, piles=[-0.9, 1.6]),
        loose("wachtbank", [1.45, 0.0, 8.25], [2.2, 0.8, 0.55], 172), loose("wachtbank", [2.75, 0.27, 8.75], [2.2, 0.8, 0.55], 24, pitch=-90), solid(1.9, 8.8, 4.0, 2.0, 0.5),
        loose("vermistwand", [2.0, 0.42, 0.1], [2.9, 1.75, 0.1], 0, count=66, seed=21),
        # ── the bars, the corridor behind them ──
        loose("tralies", [W + 0.06, 0.0, GATE], [WIDE, 2.5, 0.1], -90), loose("cellengang", [W + 0.12, 0.0, GATE], [WIDE, 2.75, 5.6], -90, stand=[LAMP[2] - GATE, LAMP[1], W - LAMP[0]], aim=[0.62, -0.1, 1.0]),
        loose("emaille", [W - 0.02, 2.72, GATE], [0.62, 0.19, 0.02], -90, text="CELLEN"),
        # ── the office: two desks, one shoved out of line; the files gone through ──
        made("werkplek", 5.95, 6.6, 1.6, 0.76, 0.8, 160, seed=4, turn=34, screen_x=0.42, tray=-0.5, phone=-0.12, drawers=[0, 0, 0, 0, 0.26, 0]), hero("bankers_lamp", 5.915, 6.375, 60, 0.76), made("werkplek", 6.95, 3.5, 1.6, 0.76, 0.8, -74, seed=8, turn=16, drawers=[0, 0.3, 0, 0, 0, 0]),
        ph("dining_chair_02", [7.55, 0.0, 5.35], 160, 1.0, roll=88), solid(7.6, 5.4, 0.8, 0.6, 0.5),
        *[lade(5.4 + 0.49 * i, 0.68, 0.47, 1.35, 0.62, 0, seed=i + 1, out=o) for i, (o, _) in enumerate(files)], solid(6.1, 0.8, 2.0, 1.1, 1.3),
        *[lade(4.9 + 0.49 * i, D - 0.66, 0.47, 1.35, 0.62, 180, seed=11 + i, out=[0, 0, 0, 0]) for i in range(4)], solid(5.9, 8.85, 2.8, 2.2, 1.3),      # (behind the camera: nobody walks there)
        loose("wandkaart", [W - 0.03, 1.15, 4.75], [1.7, 1.35, 0.04], -90),
        # ── the armoury ──
        loose("kooiwand", [(gx + W) / 2, 0.0, gz], [W - gx, 2.6, 0.06], 0, door=[-0.55, 1.15, 172], hinge="right"), solid((8.7 + W) / 2, gz - 0.12, W - 8.7, 0.34, 2.0), made("kooiwand", gx, (gz + D) / 2, D - gz, 2.6, 0.06, 90),
        loose("wapenrek", [8.4, 0.0, D - 0.4], [2.3, 1.55, 0.36], 180, seed=6), solid(8.4, D - 0.2, 2.3, 0.4, 1.5), solid(W - 0.3, 8.27, 0.66, 1.9), loose("emaille", [8.55, 2.0, D - 0.02], [0.86, 0.19, 0.02], 180, text="WAPENKAMER"),
        *[lade(W - 0.63, z, 0.6, 1.03, 0.6, -90, seed=20 + i, out=o) for i, (z, o) in enumerate(((7.65, [0, 0.8]), (8.27, [0, 0]), (8.89, [0.5, 0])))],
        ph("ammo_box", [9.65, 1.03, 7.6], 70, 1.0), ph("ammo_box", [7.62, 0.0, 9.25], 24, 1.0), ph("wooden_crate_02", [9.7, 0.0, 9.5], 84, 0.8),
        loose("bulb", [8.55, 2.3, 8.4], [0.06, 0.1, 0.06], 0), loose("tl_snoer", [8.55, 2.4, 8.4], [0.1, H - 2.4, 0.1], 0),
        # ── overhead: every tube dead, one let go ──
        loose("tl_bak", [2.2, 3.0, 4.98], [1.5, 0.1, 0.24], 90, up=0.6), loose("tl_bak", [7.0, 3.0, 2.6], [1.5, 0.1, 0.24], 90, up=0.6, loose=38), loose("tl_bak", [7.0, 3.0, 5.6], [1.5, 0.1, 0.24], 90, up=0.6),
        ph("korean_fire_extinguisher_01", [4.75, 0.0, 9.7], 160, 1.0), ph("security_camera_01", [9.8, 3.0, 5.9], -60, 1.0),
        loose("zaklamp", [3.05, 0.0, 5.88], [0.06, 0.06, 0.28], -35),
        # ── what the water left ──
        loose("papers", [6.4, 0.0, 5.2], [2.6, 0.02, 2.6], 0, count=17, seed=41), loose("papers", [8.6, 0.0, 3.4], [2.2, 0.02, 2.6], 0, count=11, seed=42), loose("papers", [2.0, 0.0, 4.6], [2.6, 0.02, 3.6], 0, count=13, seed=43),
        loose("flotsam", [8.9, 0.006, 4.6], [1.8, 0.02, 2.4], 0, count=54, planks=0, seed=44), loose("flotsam", [1.6, 0.006, 6.2], [2.6, 0.02, 2.6], 0, count=70, planks=0, seed=45),
    ]
    s["lights"] = [
        light("spot", LAMP, HOT, 2600, 4.0, 14.0, look_at=[5.6, 0.5, 5.2], spot_angle=100, blend=0.35, radius=0.011, shadow=5.0, unseen=True),               # the searchlight among the cells, out through the bars
        light("spot", [-7.0, 3.4, 7.4], STREET, 42000, 6.0, 14.0, look_at=[3.4, 0.5, 2.6], spot_angle=36, radius=0.1, stand_in=[-1.2, 2.7, 5.2], shadow=5.0, unseen=True, people_power=16000),      # the army's lamp on the Rokin
        light("spot", [2.98, 0.13, 5.98], [1.0, 0.7, 0.4], 1500, 0.8, 6.0, look_at=[1.5, 0.45, 8.3], spot_angle=112, blend=0.7, radius=0.03, unseen=True),              # a torch on the floor, on the benches
        light("point", [8.55, 2.32, 8.4], BULB, 190, 1.8, 5.0, radius=0.035, unseen=True),                                                           # the bulb over the empty racks
        light("point", [5.915, 1.06, 6.375], [1.0, 0.72, 0.4], 14, 0.6, 3.0, radius=0.04, unseen=True),                                                 # the lamp somebody left on
    ]
    s["world"] = {"color": [0.012, 0.014, 0.019], "strength": 0.6}
    s["render"] = {"exposure": 1.1, "air": 0.004, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = [{"kind": "flicker", "pos": [8.55, 2.3, 8.4], "amount": 0.14, "radius": 3.0, "seed": 4}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [4.95, 1.5, 8.5], [8.9, 1.0, 2.9], 51, [4.2, 0.0], [W, 7.7]),               # over the desk to the bars, the cage at the right
        shot("b", [3.6, 1.55, 9.7], [1.45, 0.3, 2.0], 60, [0.0, 0.0], [4.9, D], 0),             # the way in, along the counter
        shot("c", [7.75, 1.6, 4.5], [8.55, 1.02, 9.5], 47, [gx, gz + 0.1], [W, D], 2),            # through the mesh and its open door: the empty racks
    ]
    interactable(s, "armoury", pos=[8.4, 1.0, 8.3], radius=1.4)
    interactable(s, "shells_armoury", pos=[9.62, 1.05, 8.3], radius=1.1)
    interactable(s, "ammo_armoury", pos=[9.62, 1.05, 8.9], radius=1.1)
    interactable(s, "back_office", pos=[9.6, 1.0, GATE], radius=1.0)
    if not any(i["id"] == "zoeklicht" for i in s["interactables"]):
        s["interactables"].append({"id": "zoeklicht", "kind": "examine", "pos": [8.2, 1.0, 3.6], "radius": 1.0,
                                   "text": "They stood a searchlight in there to watch the doors. It isn't watching the doors now. The gate is chained from this side. Somebody on the other side turned it round."})
    for e in s["enemies"]:
        if e["id"] == "de_agent":
            e["pos"] = [5.6, 0.0, 3.4]
    s["dead"] = []
    s.pop("materials", None)
    return s


house.MAKERS["politiepost"] = politiepost

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["politiepost"])
