# damned_waters/tools/citygen/nieuwe_kerk.py
"""Purpose: the Nieuwe Kerk on the Dam, laid out and dressed to docs/room_standard.md. Four hundred slept here. The army's lamps stand
outside; one comes in through a tall window and lays its tracery over the camp beds. At the far end the great organ breathes on its
gallery with a lamp still burning in it, and by the door lies the register, its last page one word. Reads the room's file for its story
(ids, texts, items, who's in it), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins
canal_house.MAKERS. Its walls are tools/blender/kerk.py's. Drawn without the square outside (DW_SKIP=dam,warenhuis,beveiliging): nothing
of it is seen from in here.

  DW_ROOMS=<dir>/ python3 tools/citygen/nieuwe_kerk.py

ELI5: a hospital ward inside a stone forest at night, with somebody asleep at the organ. Or something.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph

W, D, H = 20.0, 36.0, 22.0
PIERS, BAY = (5.0, 15.0), 6.0
SOUTH = 34.8                         # the front wall's inside (the square builds it 1.2 m thick)
DOOR = 10.0
SCREEN = 7.0                         # z of the brass choir screen
DESK = (3.6, 27.2)                   # the register's table
TOWER = [32.0, 14.0, 18.6]           # the army's lamp, outside the east windows
COLD, WARM, FLAME = [0.62, 0.78, 1.0], [1.0, 0.62, 0.3], [1.0, 0.5, 0.2]


def beds():
    """Every camp bed: [x, z, yaw, state], in rows down the nave and along the east aisle (their heads to -z before the turn)."""
    west = [(7.1, 10.0, "leeg"), (7.0, 11.25, "stil"), (7.15, 12.5, "leeg"), (7.0, 13.75, "leeg"), (7.1, 19.0, "stil"), (7.0, 23.3, "leeg"), (7.15, 24.5, "leeg")]
    east = [(13.0, 10.0, "leeg"), (12.9, 11.25, "leeg"), (13.1, 12.5, "stil"), (13.0, 13.75, "leeg"), (12.9, 15.0, "leeg"), (13.0, 16.25, "stil"), (13.1, 17.5, "leeg"), (13.0, 18.75, "leeg"), (12.9, 23.3, "stil"), (13.0, 24.5, "leeg"), (13.1, 25.75, "leeg"), (12.95, 27.0, "leeg")]
    side = [(18.85, z, k) for z, k in ((9.4, "leeg"), (10.65, "leeg"), (11.9, "stil"), (13.15, "leeg"), (14.4, "leeg"), (15.65, "leeg"), (16.9, "stil"), (18.1, "leeg"), (19.25, "kaal"), (20.4, "leeg"), (21.65, "stil"), (22.9, "leeg"), (24.15, "leeg"), (25.4, "leeg"), (26.65, "stil"), (27.9, "leeg"), (29.15, "leeg"))]
    out = [[x, z, 90, k] for x, z, k in west] + [[x, z, -90, k] for x, z, k in [*east, *side]]
    out += [[1.3, z, 90, k] for z, k in ((9.6, "leeg"), (10.85, "stil"), (12.1, "leeg"), (13.35, "stil"), (14.6, "leeg"), (15.85, "leeg"), (17.1, "stil"), (18.35, "leeg"))]
    return out + [[3.2, 21.9, 70, "om"], [4.3, 23.1, 24, "om"], [2.2, 23.6, 80, "leeg"], [13.6, 28.3, 40, "om"], [16.4, 33.2, -20, "kaal"], [17.9, 33.0, -8, "om"], [12.9, 32.6, 66, "leeg"]]


def nieuwe_kerk(s):
    s["_file"] = ("damned_waters/game/data/rooms/nieuwe_kerk.json \u2014 RoomSpec for De Nieuwe Kerk (the city, district 4: the Dam): the Nieuwe Kerk inside, made an emergency shelter: camp beds down the nave and the aisles under "
                  "pointed arcades and a wooden vault, the register and the first aid post by the door, the brass choir screen standing open, the great organ behind it with its painted shutters; most of the beds empty, some not. Its "
                  "front wall is the street's (\"facade\": the street builds it); its door is the street's. Laid out by tools/citygen/nieuwe_kerk.py.")
    s.update(style="kerk", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"piers": list(PIERS), "bay": BAY, "south": SOUTH, "door": [DOOR, 1.8, 2.6], "water": 0.006, "broken": 0.36, "glow": 0.5,
                  "graves": [[9.4, 21.9, 0, 0], [10.9, 25.2, 0, 1], [8.9, 12.2, 0, 2], [16.7, 13.6, 0, 1], [4.0, 31.6, 0, 3], [16.9, 20.6, 0, 0], [9.9, 5.4, 0, 2]]}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    hero = lambda name, x, z, yaw, y=0.0, **k: {"type": "hero", "name": name, "pos": [x, y, z], "yaw": yaw, "collide": False, **k}
    bord = lambda x, y, z, yaw, seed, w=1.15: loose("rouwbord", [x, y, z], [w, w, 0.06], yaw, seed=seed)
    # (each pier's mourning board hangs on the side a camera sees)
    s["props"] = [
        loose("veldbedden", [0.0, 0.0, 0.0], [20.0, 0.5, 36.0], 0, beds=beds(), seed=4),
        *[solid(x, z, 1.15, 1.15, 7.0) for x in PIERS for z in (0.3, 6.0, 12.0, 18.0, 24.0, 30.0, 34.7)],
        # ── what the beds shut: the rows, and the west aisle, blocked with what was thrown over ──
        solid(6.6, 11.7, 2.9, 5.6, 0.6), solid(6.6, 19.0, 2.3, 1.2, 0.6), solid(6.6, 23.9, 2.9, 2.4, 0.6), solid(13.75, 14.4, 3.7, 10.0, 0.6), solid(13.75, 25.1, 3.7, 5.0, 0.6), solid(18.9, 19.5, 2.2, 22.4, 0.6),
        solid(2.6, 22.2, 5.4, 6.4, 0.8), solid(4.9, 9.0, 0.8, 5.4, 1.0), solid(4.9, 15.0, 0.8, 5.4, 1.0), solid(4.9, 3.2, 1.0, 6.0, 3.0), solid(15.1, 3.2, 1.0, 6.0, 3.0), solid(0.5, 27.6, 1.0, 5.2, 0.9),
        solid(16.5, 33.0, 7.6, 3.6, 0.8), solid(13.7, 28.4, 1.8, 1.8, 0.8), solid(17.5, 1.3, 5.0, 2.6, 0.9),
        # ── the pews, shoved out of the way between the piers to make room for the beds ──
        *[loose("kerkbank", [x, 0.0, z], [n, 0.98, 0.5], yaw, seed=i) for i, (x, z, n, yaw) in enumerate(((15.05, 15.0, 4.4, 90), (15.0, 9.9, 1.9, 92), (15.0, 25.9, 1.9, 88), (4.95, 9.0, 4.4, -90), (4.95, 15.0, 4.4, -88), (13.7, 3.9, 2.4, -96), (12.9, 6.35, 2.6, 176), (17.3, 0.9, 3.6, 4), (17.6, 1.9, 3.6, -7), (7.5, 26.75, 2.4, 85)))], solid(7.5, 26.75, 0.7, 2.45, 0.9),
        solid(12.75, 4.9, 3.3, 3.6, 0.9),
        # ── the end wall, either side of the way in ──
        solid((DOOR - 0.95) / 2, (SOUTH + D) / 2, DOOR - 0.95, D - SOUTH, 6.0), solid((W + DOOR + 0.95) / 2, (SOUTH + D) / 2, W - DOOR - 0.95, D - SOUTH, 6.0),
        # ── the choir: the screen with its gate let go, the organ on its gallery ──
        loose("koorhek", [10.0, 0.0, SCREEN], [9.0, 3.4, 0.5], 0, gate=2.3, open=[74, 52]), solid(7.1, SCREEN, 3.5, 0.6, 3.4), solid(12.9, SCREEN, 3.5, 0.6, 3.4),
        loose("orgel", [10.0, 0.0, 0.0], [8.8, 16.2, 3.0], 0, shut=34), *[solid(10.0 + x, 2.65, 0.9, 0.9, 5.0) for x in (-3.9, -1.9, 1.9, 3.9)], solid(10.0, 1.0, 10.0, 2.0, 5.0),
        loose("balgen", [10.0, 0.0, 0.28], [5.2, 0.55, 1.75], 0, open=[25, 8, 17]),
        ph("wooden_stool_01", [8.7, 0.0, 3.3], 20, 1.0), hero("hurricane_lamp", 8.7, 3.3, 10, 0.47, scale=1.5), hero("hurricane_lamp", 11.0, 2.45, 60, 0.0, scale=1.5),
        # ── the pulpit, on the west pier in the middle of the nave ──
        loose("preekstoel", [6.35, 0.0, 17.9], [1.6, 5.6, 1.6], 180), solid(6.2, 16.6, 1.9, 4.4, 3.0),
        # ── by the door: the register, the first aid post ──
        {"type": "registertafel", "pos": [DESK[0], 0.0, DESK[1]], "yaw": 0, "size": [1.7, 0.76, 0.8], "seed": 2, "turn": -8, "lamp": [-0.62, -0.18]}, ph("dining_chair_02", [3.3, 0.0, 26.1], 158, 1.0), ph("wheelchair_01", [1.75, 0.0, 26.75], 130, 1.0), solid(2.2, 26.1, 3.2, 1.0, 0.8),
        loose("krabbel", [5.0, 0.95, 24.0 + 0.44], [0.62, 1.15, 0.0], 0, rows=10, seed=5, round=0.44, thick=0.006), loose("krabbel", [W - 0.02, 0.75, 14.6], [6.4, 2.1, 0.0], -90, rows=9, seed=21, thick=0.012, wild=0.3), loose("krabbel", [2.5, 0.75, SOUTH - 0.02], [3.4, 2.2, 0.0], 180, rows=11, seed=8, thick=0.009, wild=0.3),
        loose("hulppost", [2.9, 0.0, 30.9], [1.9, 0.8, 0.8], 168, litter=[-0.35, -1.6], seed=3, power=70.0), solid(2.9, 30.9, 2.0, 0.9, 0.8), solid(2.9, 32.6, 2.6, 0.9, 0.5),
        ph("korean_fire_extinguisher_01", [5.75, 0.0, 30.2], 30, 1.0),
        # ── overhead ──
        loose("kroonluchter", [10.0, 7.6, 12.0], [2.5, 1.9, 2.5], 8, chain=7.3), loose("kroonluchter", [10.0, 7.6, 18.0], [2.5, 1.9, 2.5], 31, chain=7.3, roll=3),
        bord(5.62, 4.4, 24.0, 90, 1), bord(14.38, 4.4, 12.0, -90, 2), bord(14.38, 4.4, 18.0, -90, 3, 1.3), bord(5.62, 4.6, 12.0, 90, 4), bord(14.38, 4.3, 24.0, -90, 5), bord(15.62, 4.2, 12.0, 90, 6), bord(15.62, 4.2, 24.0, 90, 7), bord(5.0, 4.4, 29.38, 180, 8), bord(7.0, 4.3, SOUTH - 0.03, 180, 11, 1.5), bord(13.0, 4.3, SOUTH - 0.03, 180, 12, 1.5), bord(4.38, 4.2, 30.0, -90, 9),
        # ── what four hundred people bring, and leave ──
        hero("koffer_leer", 8.35, 14.4, 24), hero("koffer_leer", 11.6, 20.0, 70), hero("koffer_leer", 17.35, 14.0, -20), hero("koffer_leer", 17.4, 23.4, 40), solid(8.4, 14.4, 0.6, 0.5, 0.5),
        loose("koffers", [16.2, 0.0, 31.2], [2.2, 0.6, 0.8], 10, count=5, seed=12), loose("koffers", [6.6, 0.0, 26.6], [1.6, 0.6, 0.7], 80, count=4, seed=7), solid(6.6, 26.6, 0.9, 1.6, 0.5),
        loose("schoenenrij", [8.3, 0.0, 23.9], [1.2, 0.0, 0.4], 90, pairs=3, seed=3), loose("schoenenrij", [11.7, 0.0, 12.0], [2.4, 0.0, 0.4], -90, pairs=5, seed=4), loose("schoenenrij", [17.6, 0.0, 11.4], [2.0, 0.0, 0.4], -90, pairs=4, seed=6),
        loose("noveenkaarsen", [8.15, 0.0, 7.55], [1.3, 0.1, 0.35], 0, count=11, seed=3, out=0.3), loose("noveenkaarsen", [12.1, 0.0, 7.6], [1.5, 0.1, 0.35], 0, count=13, seed=5, out=0.3),
        loose("noveenkaarsen", [17.45, 0.0, 21.7], [0.35, 0.1, 0.6], 0, count=6, seed=9, out=0.2, power=9.0), loose("noveenkaarsen", [17.45, 0.0, 12.0], [0.35, 0.1, 0.7], 0, count=6, seed=12, out=0.2, power=9.0),
        loose("papers", [10.0, 0.0, 16.0], [2.6, 0.02, 7.0], 0, count=22, seed=41), loose("papers", [9.6, 0.0, 29.0], [4.6, 0.02, 5.0], 0, count=26, seed=42), loose("papers", [16.8, 0.0, 17.0], [1.8, 0.02, 9.0], 0, count=16, seed=43), loose("papers", [10.0, 0.0, 4.9], [5.0, 0.02, 2.2], 0, count=12, seed=44),
        loose("flotsam", [10.0, 0.006, 24.0], [4.0, 0.02, 4.0], 0, count=80, planks=0, seed=45), loose("flotsam", [16.8, 0.006, 26.0], [1.8, 0.02, 6.0], 0, count=60, planks=0, seed=46), loose("flotsam", [4.0, 0.006, 29.2], [3.0, 0.02, 2.0], 0, count=50, planks=0, seed=47),
    ]
    beam = lambda pos, at, power, angle, **k: light("spot", pos, COLD, power, k.pop("energy", 0.0), 40.0, look_at=at, spot_angle=angle, radius=0.1, unseen=True, **k)
    s["lights"] = [
        beam(TOWER, [15.0, 3.4, 14.0], 420000, 24, energy=8.0, blend=0.2, stand_in=[17.4, 5.0, 14.6], shadow=6.0, people_power=60000),       # the tower outside, through one window, over the beds
        *[beam([25.0, 19.0, z0], [18.2, 0.4, z1], 200000, 13, blend=0.2) for z0, z1 in ((5.6, 9.5), (25.0, 19.0), (30.6, 26.3))],            # its other heads, steep, in at the aisle's windows on the beds under them
        beam([8.0, 34.0, 56.0], [10.0, 5.0, 30.6], 520000, 14, blend=0.2),                                                                # the one on the Dam, down through the great window over the door
        beam([42.0, 27.0, 24.2], [5.4, 9.6, 19.6], 420000, 9, blend=0.2),                                                                 # and one high up, in at a window under the vault and across the nave
        light("spot", [10.4, 6.25, 2.7], [1.0, 0.72, 0.42], 5200, 1.6, 14.0, look_at=[9.9, 10.6, 0.9], spot_angle=132, blend=0.7, radius=0.05, unseen=True),   # the lamp on the organ's gallery
        light("point", [DESK[0] - 0.62, 1.06, DESK[1] - 0.18], WARM, 150, 1.6, 6.0, radius=0.035, unseen=True, people_power=45),                             # the lamp by the register
        light("point", [8.7, 0.74, 3.3], WARM, 210, 1.2, 6.0, radius=0.035, unseen=True),                                                    # the lamp on the organist's stool
        light("point", [11.0, 0.27, 2.45], WARM, 190, 1.2, 6.0, radius=0.035, unseen=True),                                                  # and one stood on the floor in front of the bellows
        light("point", [10.2, 0.32, 7.7], FLAME, 34, 0.8, 5.0, radius=0.09, flicker=True, unseen=True),                                    # the candles at the screen
    ]
    s["world"] = {"color": [0.012, 0.015, 0.021], "strength": 0.6}
    s["render"] = {"exposure": 1.1, "air": 0.0035, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = [{"kind": "flicker", "pos": [10.2, 0.3, 7.7], "amount": 0.16, "radius": 3.0, "seed": 4}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [8.5, 1.1, 28.3], [10.1, 3.2, 9.0], 52, [5.4, 10.4], [15.3, 25.0]),                # up the nave, over the beds, to the organ
        shot("b", [14.6, 1.55, 22.6], [7.2, 2.35, 31.6], 50, [5.4, 25.0], [15.2, D]),                 # the way in, the great window over it
        shot("c", [0.9, 1.5, 24.0], [3.5, 1.1, 29.4], 52, [0.0, 25.0], [5.4, SOUTH]),               # the register, the first aid post
        shot("d", [14.15, 1.3, 6.3], [8.6, 1.6, 2.3], 58, [5.4, 2.0], [13.0, SCREEN], 2),          # under the organ, behind the screen
        shot("e", [6.6, 1.25, 13.5], [11.2, 1.4, 6.2], 55, [5.4, 6.4], [15.3, 10.4], 2),          # the screen, its candles
        shot("f", [16.5, 1.6, 21.4], [18.3, 2.3, 8.5], 46, [15.0, 2.0], [W, 17.6]),                 # the east aisle, up
        shot("g", [15.8, 1.3, 12.8], [17.9, 1.7, 25.5], 52, [15.0, 17.6], [W, 32.0]),                  # the east aisle, down
    ]
    interactable(s, "first_aid_post", pos=[3.5, 0.92, 30.6], radius=1.0)
    interactable(s, "dressing_bed", pos=[17.7, 0.48, 16.5], radius=0.9)
    interactable(s, "register", pos=[3.8, 1.0, 27.6], radius=1.2)
    interactable(s, "organ", pos=[10.0, 1.0, 4.4], radius=1.8)
    s["dead"] = []
    s.pop("materials", None)
    return s


house.MAKERS["nieuwe_kerk"] = nieuwe_kerk

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["nieuwe_kerk"])
