# damned_waters/tools/citygen/metro_centraal.py
"""Purpose: line 52's platform under Centraal Station, laid out and dressed to docs/room_standard.md. On one side the last train north
stands lit, warm and empty with every door open. On the other the one before it lies nose up in a flooded track with a headlamp
still on. Between them somebody has parked nine pushchairs in a row. Reads the room's file for its story (ids, texts, items, who's in it),
replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/metro_centraal.py

ELI5: two trains, a good one and a bad one, and the row of coats that says who got on.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose

W, D = 16.0, 64.0
BLACK = -0.38                                # m: the water in the tracks
TRAIN = (2.1, 36.6)                          # the waiting train's middle (x, z); its nose is north
LONG = 34.9
DOORS = [23.6, 28.7, 33.8, 39.3, 44.4, 49.5]   # z of its doorways (tools/blender/lijn52.py: 5.0, -0.1 and -5.2 from each carriage's middle)
DEAD = (13.9, 27.6)                          # the drowned one: its nose is south and out of the water
NOSE = (13.9, 44.6)                          # where that puts its lamps
WARM, HEAD, UNDER = [1.0, 0.7, 0.4], [0.86, 0.94, 1.0], [0.62, 1.0, 0.86]
PRAMS = [[0.0, 0.62 * k, 90 + (-7, 4, -3, 8, -5, 2, 11, -4, 6)[k], 0] for k in range(9)]


def metro_centraal(s):
    s["_file"] = ("damned_waters/game/data/rooms/metro_centraal.json \u2014 RoomSpec for Metro 52, Centraal: the platform deep under the station: the last train north, lit and empty, its doors open; "
                  "a drowned one across from it; nine pushchairs. Laid out by tools/citygen/metro_centraal.py.")
    s["lighting"], s["flood"] = "physical", house.FLOOD
    concrete = {"ph": "concrete_wall_004", "tint": [0.4, 0.42, 0.42], "scale": 0.4, "wet": 0.4, "grime": 1.0, "streaks": 1.0}
    s["materials"] = {"floor": {"ph": "granite_tile", "tint": [0.26, 0.265, 0.27], "rough": 0.22, "wet": 0.95, "puddles": 0.3, "puddle_scale": 0.7}, "wall": concrete, "ceiling": concrete, "pit": {"color": [0.05, 0.055, 0.055], "rough": 0.8}, "skirting": None}
    s["vault"] = {"spring": 4.2, "axis": "z", "material": concrete}
    s["water"] = {"y": BLACK}
    dark = {"color": [0.004, 0.005, 0.006], "rough": 1.0}
    hero = lambda name, x, z, yaw, y=0.0, **k: loose("hero", [x, y, z], k.pop("size", [1.0, 1.0, 1.0]), yaw, name=name, **k)
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    cases = lambda x, z, yaw, w, count, seed: loose("koffers", [x, 0.0, z], [w, 0.7, 0.9], yaw, count=count, seed=seed)
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, 0.004, z], [w, 0, d], yaw, seed=seed, planks=0, count=50)
    sign = lambda x, z, yaw: loose("wall_sign", [x, 2.5, z], [4.0, 0.5, 0.03], yaw, text="CENTRAAL STATION", panel={"color": [0.02, 0.05, 0.16], "rough": 0.4}, color=[1.0, 1.0, 1.0], glow=1.2)
    s["props"] = [
        # ── the two trains ──
        loose("metrotrein", [TRAIN[0], 0.0, TRAIN[1]], [LONG, 3.6, 3.0], 90, cars=[{"open": {"l": 0.85, "r": 0.85}, "tubes": 7.0, "color": [1.0, 0.86, 0.66], "head": 6.0}, {"open": {"l": 0.85, "r": 0.85}, "tubes": 7.0, "color": [1.0, 0.86, 0.66], "head": 6.0, "head_color": [1.0, 0.03, 0.02]}]),
        loose("metrotrein", [DEAD[0], -1.75, DEAD[1]], [LONG, 3.6, 3.0], -90, pitch=5.4, roll=-7.0, cars=[{"open": {"l": 0.3, "r": 0.5}, "tubes": 0.02, "head": 60.0, "head_color": HEAD}, {"tubes": 0.02}]),
        solid(1.8, D / 2, 3.6, D), solid(14.2, D / 2, 3.6, D),
        loose("trackbed", [1.8, -1.45, D / 2], [D, 0.5, 3.4], -90),
        *[loose("platform_edge", [x, 0.0, D / 2], [D, 0.01, 1.0], yaw) for x, yaw in ((4.1, -90), (11.9, 90))],
        # ── who was here: nine of them, side by side, brakes on; one fell over later ──
        loose("kinderwagens", [8.7, 0.0, 39.4], [1.0, 1.0, 5.6], 0, put=PRAMS + [[1.1, 6.1, 30, 88]]), solid(8.7, 41.9, 1.0, 5.8),
        loose("ballon", [8.62, 0.0, 39.5], [0.3, 1.6, 0.3], 0, high=2.1),
        # ── the stairs ──
        loose("escalator", [7.2, 5.2, 72.8], [1.4, 5.2, 8.5], 0), loose("escalator", [8.8, 5.2, 72.8], [1.4, 5.2, 8.5], 0), {"type": "block", "pos": [6.05, 0.0, 68.6], "size": [0.3, 9.0, 8.6], "material": concrete, "collide": False}, {"type": "block", "pos": [9.95, 0.0, 68.6], "size": [0.3, 9.0, 8.6], "material": concrete, "collide": False},
        loose("departure_board", [8.0, 3.1, 53.4], [3.0, 0.7, 0.18], 0, hang=8.0, both=True, title="METRO 52", rows=[["00:30", "NOORD", "1", "STAAT KLAAR"]]),
        # ── the queue that never formed: what they put down when the doors opened ──
        cases(6.6, 56.6, 80, 5.0, 8, 3), cases(10.6, 58.0, 95, 4.0, 6, 5), cases(5.4, 35.0, 88, 3.0, 4, 8), cases(10.6, 30.2, 92, 5.0, 8, 12), cases(6.6, 27.0, 84, 3.4, 5, 14), solid(10.7, 30.2, 0.9, 4.6, 0.7),
        loose("schoenen", [5.4, 0.0, 40.6], [2.0, 0, 8.0], 0, count=16, seed=5), loose("schoenen", [5.2, 0.0, 26.0], [1.6, 0, 6.0], 0, count=10, seed=6), loose("paraplus", [9.0, 0.0, 52.0], [6.0, 0, 12.0], 0, count=5, seed=4),
        {"type": "bank", "pos": [8.0, 0.0, 35.6], "yaw": 90, "size": [1.8, 0.85, 0.5]}, {"type": "bank", "pos": [8.6, 0.0, 24.6], "yaw": 90, "size": [1.8, 0.85, 0.5]}, {"type": "evac_board", "pos": [5.0, 0.0, 59.8], "yaw": 28, "size": [1.7, 1.8, 0.6], "to": "NOORD", "arrow": "left"},
        cases(9.8, 61.9, 70, 1.4, 4, 21), *[{"type": "licensed", "model": m, "pos": [x, 0.0, z], "yaw": yaw, "size": [0.6, 1.07, 0.7], "collide": m != "rubbish_bag"} for m, x, z, yaw in (("bin_green", 11.7, 62.0, 200), ("bin_blue", 11.8, 61.15, 168), ("rubbish_bag", 11.0, 61.0, 30), ("bin_green", 10.5, 39.0, 100), ("bin_green", 6.95, 52.6, 14), ("box_large", 7.85, 53.1, -28), ("rubbish_bag", 7.2, 53.5, 80))], cases(10.9, 38.7, 80, 1.4, 4, 27), cases(4.5, 53.7, 80, 1.6, 4, 23),       # (what stands close to the lens)
        # ── the tunnels, black ──
        *[{"type": "block", "pos": [x, -1.6, z], "size": [w, 9.0, d], "material": m, "collide": False} for end, sgn in ((0.0, -1), (D, 1)) for x, z, w, d, m in ((8.0, end + sgn * 13.0, 18.0, 0.4, dark), *[(e, end + sgn * 6.6, 0.3, 12.4, concrete) for e in ((-0.4, 4.0, 12.0, 16.4))])],
        # ── the end of it: the north half has gone ──
        hek(6.3, 21.0, 3, 5.0, down=[1]), hek(10.6, 20.8, -4, 5.0), loose("rubble", [8.0, 0.0, 17.6], [8.4, 1.6, 5.0], 5, seed=12, beams=9), solid(8.0, 19.8, 9.0, 2.0),
        *[sign(15.96, z, -90) for z in (26.0, 48.0, 58.0)], *[loose("strip_light", [0.12, 4.0, z], [6.0, 0.1, 0.2], 90, glow=0.0, power=0.0) for z in (26.0, 42.0, 56.0)],
        loose("hero", [6.4, 0.0, 58.4], [0.2, 0.35, 0.2], 30, name="hurricane_lamp"), loose("bulb", [6.4, 0.15, 58.4], [0.04, 0.06, 0.04], color=WARM, strength=24.0),
    ]
    s["props"] += [drift(9.0, 57.0, 4.0, 4.0, 1), drift(6.4, 49.0, 4.0, 5.0, 2), drift(10.6, 47.0, 2.0, 5.0, 3), drift(10.0, 35.0, 3.0, 5.0, 4), drift(6.6, 30.0, 4.0, 4.0, 5), drift(8.6, 23.0, 5.0, 2.6, 6)]

    s["lights"] = [
        # The main one: the drowned train's headlamp, just clear of the water, down the length of the platform.
        light("spot", [NOSE[0] - 0.9, 0.45, NOSE[1] + 0.35], HEAD, 9000, 6.0, 26.0, look_at=[7.4, 0.5, 60.0], spot_angle=84, blend=0.5, radius=0.04, shadow=3.0, unseen=True),
        # its other one, under the water: what the water makes of it goes over the vault
        light("spot", [NOSE[0] + 0.2, -0.9, NOSE[1] + 1.2], UNDER, 16000, 4.0, 20.0, look_at=[7.0, 9.0, NOSE[1] - 5.0], spot_angle=100, blend=0.6, radius=0.03, unseen=True, water={"scale": 14.0, "depth": 0.7}),
        *[light("area", [3.3, 2.1, z], WARM, 95, 1.6 if k % 2 else 0.0, 7.0, look_at=[7.5, 0.0, z], size=1.2, unseen=True) for k, z in enumerate(DOORS)],                      # the one that's waiting, out of every door
        light("spot", [9.4, 6.2, 15.4], [0.7, 0.84, 1.0], 3800, 3.0, 16.0, look_at=[8.4, 0.0, 26.0], spot_angle=78, blend=0.6, radius=0.05, unseen=True),                          # down through the hole at the north end, over the rubble
        light("point", [6.4, 0.35, 58.4], WARM, 420, 2.0, 7.0, radius=0.03, unseen=True),
        light("spot", [8.0, 6.4, 71.6], [0.9, 0.95, 1.0], 8500, 3.0, 16.0, look_at=[8.0, 0.0, 61.0], spot_angle=60, blend=0.7, radius=0.08, unseen=True),                            # down the escalators, from the hall
    ]
    for shot, x, z, tx, tz, power in (("a", 10.0, 62.0, 7.6, 54.0, 160.0), ("b", 5.2, 50.6, 9.0, 42.0, 160.0), ("c", 10.6, 38.0, 6.4, 28.0, 160.0), ("d", 6.0, 53.0, 8.4, 62.0, 160.0)):
        s["lights"].append(dict(light("area", [x, 3.6, z], [0.85, 0.9, 1.0], 0.0, 0.0, 14.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))
    s["world"] = {"color": [0.010, 0.013, 0.016], "strength": 0.5}
    s["render"] = {"exposure": 1.25, "air": 0.004, "bloom": {"threshold": 1.0, "strength": 0.4, "size": 0.55}}
    s["fx"] = []

    shot = lambda i, pos, at, fov, lo, hi, pr=1, **k: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False, **k}
    s["shots"] = [
        shot("a", [10.9, 1.35, 63.4], [7.0, 1.7, 44.0], 54, [3.6, 48.0], [12.4, 60.4]),            # THE picture: both trains, and what stands between them
        shot("b", [4.6, 1.3, 51.6], [9.5, 1.3, 38.0], 54, [3.6, 34.6], [12.4, 48.0]),              # the pushchairs, the dead one behind them
        shot("c", [9.6, 1.28, 40.45], [5.8, 1.45, 25.0], 52, [3.6, 20.0], [12.4, 34.6]),            # along the open doors
        shot("d", [5.6, 1.4, 51.6], [8.7, 1.9, 64.0], 54, [3.6, 58.6], [12.4, D], 2),               # the way he came
    ]
    interactable(s, "train", pos=[4.4, 1.0, 36.4], radius=1.3)
    interactable(s, "shells_platform", pos=[9.9, 0.0, 33.4])
    interactable(s, "med_platform", pos=[6.6, 0.0, 52.4])
    for k, z in ((1, DOORS[4]), (2, DOORS[2]), (3, DOORS[0])):
        interactable(s, f"board_train_{k}", pos=[3.95, 1.0, z])
    if not any(i["id"] == "kinderwagens" for i in s["interactables"]):
        first = next(i for i in s["interactables"] if i["id"] == "board_train_1")
        s["interactables"] += [dict(first, id=f"board_train_{k}", pos=[3.95, 1.0, z]) for k, z in ((4, DOORS[5]), (5, DOORS[3]), (6, DOORS[1]))]      # (every door is open)
        s["interactables"] += [
            {"id": "kinderwagens", "kind": "examine", "pos": [7.6, 0.8, 41.6], "radius": 1.5,
             "text": "Nine pushchairs, in a row, brakes on. There was no room for them on the last train but one, so people folded back the blankets and carried what was in them. The last train but one is behind you."},
            {"id": "wrak", "kind": "examine", "pos": [11.4, 0.8, 46.6], "radius": 1.5,
             "text": "The 00:10 to Noord. It came back. The lamp is still on, and there is somebody in the cab with their back to you."}]
    for i, p in (("op_het_perron", [9.4, 0.0, 26.6]), ("bij_de_bank", [6.6, 0.0, 23.2]), ("uit_het_water", [11.6, 0.0, 37.0])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
    s["dead"] = [{"pos": [10.2, 0.0, 51.4], "yaw": 40, "variant": 1, "prone": True, "blood": 0.4}]
    return s


house.MAKERS["metro_centraal"] = metro_centraal

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["metro_centraal"])
