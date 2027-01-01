# damned_waters/tools/citygen/hotel_bar.py
"""Purpose: the bar of the Hotel de IJ on the Damrak, laid out and dressed to docs/room_standard.md. Somebody has been here with every glass
the hotel owns, filled each to the brim with canal water, and set them down on the floor in rings, on the tables, along the counter. The
army's lamp on the Damrak comes in low through the front and burns in all of them at once. Reads the room's file for its story (ids, texts,
items, who's in it), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS. The pieces
are tools/blender/hotelbar.py's.

  DW_ROOMS=<dir>/ python3 tools/citygen/hotel_bar.py

ELI5: a hundred candles on a church floor, only they're glasses of water, and the flame is one lamp outside.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph

W, D, H = 12.0, 9.95, 3.6
DOOR = 5.7542                        # the way in from the street (z, on the east wall)
RING = (5.7, 5.65, 5.0, 3.0)         # the glasses on the floor: their middle, how wide, how deep
TOOG = (4.7, 2.05, 8.4)              # the counter: its middle, and its length
PEAR = [6.5, 1.98, 2.0]              # the one lamp over it that still burns
STREET, WARM = [0.62, 0.78, 1.0], [1.0, 0.66, 0.34]


def hotel_bar(s):
    s["_file"] = ("damned_waters/game/data/rooms/hotel_bar.json \u2014 RoomSpec for Hotel de IJ, the bar (the city, district 5: Damrak): a hotel's bar in mahogany and green, one lamp still on over the counter; every glass in the "
                  "house stands on the floor in rings, on the tables and along the bar, filled to the brim with canal water. Its front wall is the street's shopfront (\"facade\": the street builds it); its door is the "
                  "street's. Every business name is made up. Laid out by tools/citygen/hotel_bar.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="wood")
    s["manor"] = {"wainscot": 1.15, "water": 0.006, "paint": {"manor": "wood", "ph": "dark_wood", "tint": [0.62, 0.33, 0.2], "gloss": 0.6, "scale": 0.9, "rot": 1.5708, "bevel": 0.003},
                  "hanging": {"manor": "damask", "color": [0.018, 0.055, 0.04], "figure": [0.05, 0.12, 0.075]}}
    hero = lambda name, x, z, yaw, y=0.0, **k: {"type": "hero", "name": name, "pos": [x, y, z], "yaw": yaw, "collide": False, **k}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    glas = lambda x, y, z, w, d, n, seed, **k: loose("glazen", [x, y, z], [w, 0.0, d], 0, count=n, seed=seed, **k)
    rx, rz, rw, rd = RING
    tx, tz, tw = TOOG
    s["props"] = [
        # ── the glasses ──
        loose("glazen", [rx, 0.0, rz], [rw, 0.0, rd], 0, rings=11, gap=[-9, 9], step=0.15, seed=4), *[loose("stompkaars", [rx + x, 0.0, rz + z], [w, h, w], 0, seed=i) for i, (x, z, w, h) in enumerate(((0.0, 0.0, 0.07, 0.17), (0.085, 0.03, 0.06, 0.1)))], solid(rx, rz, rw + 0.1, rd + 0.1, 0.2),
        glas(tx - 2.2, 1.12, tz + 0.04, 3.0, 0.5, 74, 11), glas(tx + 1.0, 1.12, tz + 0.08, 0.7, 0.34, 12, 12, mix=["borrel", "coupe"]), glas(tx + 3.5, 1.12, tz + 0.04, 1.2, 0.46, 26, 13),
        # ── the bar ──
        loose("buffet", [tx, 0.0, 0.03], [tw, 3.15, 0.42], 0, seed=6, bays=6), solid(tx, 0.24, tw, 0.5, 2.0),
        {"type": "toog", "pos": [tx, 0.0, tz], "yaw": 0, "size": [tw, 1.12, 0.7], "tap": 0.55, "ice": 2.9},
        ph("plastic_crate_02", [1.7, 0.0, 1.1], 4, 1.0), ph("plastic_crate_02", [2.35, 0.0, 1.2], -12, 1.0), ph("plastic_crate_02", [1.72, 0.3, 1.12], 12, 1.0), ph("cardboard_box_01", [3.0, 0.0, 1.05], 30, 1.0), solid(1.75, 1.1, 3.5, 1.2, 0.7),
        *[{"type": "barkruk", "pos": [x, 0.0, z], "yaw": 0, "size": [0.4, 0.78, 0.4]} for x, z in ((2.2, 2.78), (3.35, 2.74), (6.0, 2.8), (7.9, 2.76))], loose("barkruk", [0.75, 0.2, 3.7], [0.4, 0.78, 0.4], 64, roll=90), solid(0.6, 3.7, 0.9, 0.7, 0.4),
        *[loose("hanglamp", [x, 1.96, 2.0], [0.42, 0.26, 0.42], 0, drop=H - 1.96 - 0.26, on=x == PEAR[0]) for x in (2.3, 4.4, PEAR[0], 8.4)],
        # ── the tables: two glasses that aren't water, and the ones that are ──
        ph("round_wooden_table_01", [2.0, 0.0, 7.75], 0, 1.0, [1.0, 0.7, 1.0], fit=[1.02, 0.67, 1.02]), loose("tweeglazen", [2.0, 0.672, 7.75], [0.36, 0.1, 0.3], -30), hero("clubstoel", 0.95, 7.1, 60), solid(0.95, 7.1, 0.9, 0.9), hero("clubstoel", 1.55, 8.95, 172), solid(1.55, 8.95, 0.95, 0.95),
        ph("round_wooden_table_01", [8.45, 0.0, 7.85], 20, 1.0, [1.0, 0.7, 1.0], fit=[1.02, 0.67, 1.02]), glas(8.45, 0.672, 7.85, 0.9, 0.9, 56, 21, round=True), hero("fauteuil", 10.55, 9.2, 215), solid(10.55, 9.2, 0.7, 0.7), hero("fauteuil", 8.75, 9.0, 130), solid(8.75, 9.0, 0.7, 0.7),
        hero("chesterfield", 5.2, 8.85, 176), hero("clubstoel", 3.35, 8.75, 158), hero("clubstoel", 7.2, 8.6, 212), solid(5.35, 8.85, 5.6, 2.4), ph("round_wooden_table_01", [11.1, 0.0, 2.7], 50, 1.0, [1.0, 0.7, 1.0], fit=[1.02, 0.67, 1.02]), glas(11.1, 0.672, 2.7, 0.9, 0.9, 56, 22, round=True), hero("fauteuil", 11.3, 1.6, 10), solid(11.3, 1.6, 0.7, 0.7),
        # ── the walls ──
        ph("ornate_mirror_01", [0.05, 1.5, 5.3], 90, 1.4), ph("fancy_picture_frame_02", [5.2, 2.3, D - 0.03], 180, 1.5), ph("hanging_picture_frame_02", [2.2, 2.2, D - 0.03], 180, 1.3, roll=5), ph("hanging_picture_frame_02", [8.2, 2.2, D - 0.03], 180, 1.3),
        *[loose("wandlamp", [x, 2.2, D - 0.03], [0.5, 0.3, 0.25], 180, power=0) for x in (3.6, 6.8)], ph("potted_plant_04", [0.5, 0.0, 9.5], 40, 1.0), ph("vintage_grandfather_clock_01", [0.28, 0.0, 6.2], 90, 1.0, [0.5, 2.3, 0.4]),
        # ── what the water left ──
        loose("papers", [9.6, 0.0, 5.4], [2.0, 0.02, 2.6], 0, count=9, seed=31), loose("papers", [4.6, 0.0, 7.9], [3.4, 0.02, 0.7], 0, count=8, seed=32), loose("flotsam", [10.0, 0.006, 4.4], [2.4, 0.02, 2.6], 0, count=56, planks=0, seed=33), loose("flotsam", [2.0, 0.006, 5.0], [1.6, 0.02, 2.4], 0, count=46, planks=0, seed=34),
    ]
    s["lights"] = [
        light("spot", [19.5, 3.1, 8.4], STREET, 80000, 6.0, 15.0, look_at=[5.2, 0.25, 4.7], spot_angle=34, radius=0.09, stand_in=[13.1, 2.3, 6.5], shadow=5.0, unseen=True, people_power=16000),     # the army's lamp on the Damrak, low across the glasses
        light("spot", PEAR, WARM, 620, 1.8, 7.0, look_at=[PEAR[0], 0.0, PEAR[2] + 0.12], spot_angle=128, blend=0.35, radius=0.035, shadow=2.0, unseen=True),                                      # the lamp over the counter that's still on
        light("spot", [19.5, 3.1, 1.6], STREET, 42000, 0.0, 15.0, look_at=[7.0, 0.9, 1.4], spot_angle=18, radius=0.09, unseen=True),                                                       # its second head: along the bottles
        light("point", [RING[0], 0.24, RING[1]], [1.0, 0.6, 0.28], 260, 1.4, 5.0, radius=0.02, flicker=True, unseen=True),                                                                       # the candle in the middle of the glasses
    ]
    s["world"] = {"color": [0.012, 0.014, 0.019], "strength": 0.6}
    s["render"] = {"exposure": 1.3, "air": 0.0011, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = [{"kind": "flicker", "pos": PEAR, "amount": 0.1, "radius": 2.5, "seed": 5}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [10.5, 1.1, 7.9], [4.5, 1.05, 3.3], 47, [0.0, 2.4], [8.8, D]),                   # over the glasses to the bar
        shot("b", [0.8, 1.15, 8.1], [8.8, 0.9, 4.8], 47, [8.5, 0.0], [W, D], 0),                  # the way in, through them, against the light
        shot("c", [0.8, 1.6, 0.95], [6.8, 1.0, 1.35], 48, [0.0, 0.0], [9.3, 1.75], 2),            # behind the bar
    ]
    interactable(s, "glasses", pos=[2.3, 1.0, 7.2], radius=1.2)
    interactable(s, "porter", pos=[7.6, 1.0, 1.1], radius=1.0)
    interactable(s, "rounds_ice_bin", pos=[7.6, 0.9, 1.3], radius=0.9)
    if not any(i["id"] == "ringen" for i in s["interactables"]):
        s["interactables"].append({"id": "ringen", "kind": "examine", "pos": [8.6, 0.4, 5.6], "radius": 1.1,
                                   "text": "Every glass in the hotel, filled to the brim and set down in rings. Hundreds. You hold your breath without knowing why. The water in all of them is trembling, very slightly, in time."})
    for e in s["enemies"]:
        if e["id"] == "de_barman":
            e["pos"] = [4.2, 0.0, 1.0]
    s["dead"] = []
    s.pop("materials", None)
    return s


house.MAKERS["hotel_bar"] = hotel_bar

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["hotel_bar"])
