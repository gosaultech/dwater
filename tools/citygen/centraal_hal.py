# damned_waters/tools/citygen/centraal_hal.py
"""Purpose: the hall of Centraal Station, laid out and dressed to docs/room_standard.md. The 23:47 came off its viaduct, in through the great
window over PERRONS 1 - 7, and lies nose down across the gates with its headlamps still on. Everybody who queued to be written down is
gone; the escalators under METRO 52 are the only thing still lit for you. Reads the room's file for its story (ids, texts, items, who's
in it), replaces its set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/centraal_hal.py

ELI5: a church hall with a train in it, and one lit staircase at the far end.
"""
from __future__ import annotations

import math
import sys

import canal_house as house
from canal_house import interactable, light, loose

W, D, H = 24.0, 36.0, 11.0
LIES = 0.012
HOLE = 4.7                                    # x of the window it came in by
NOSE = (7.6, 16.4)                            # where its buffers came to rest (x, z)
YAW, DIP, LONG = 79.0, -13.5, 19.1            # it heads south and a little east, nose down
HEAD, WARM, AMBER = [0.9, 0.95, 1.0], [1.0, 0.62, 0.3], [1.0, 0.45, 0.08]
GATES = 17.6                                  # z of the ticket gates; the way through them is in the middle


def centraal_hal(s):
    s["_file"] = ("damned_waters/game/data/rooms/centraal_hal.json \u2014 RoomSpec for Centraal Station, the hall: brick and sandstone arches, iron trusses, the line of ticket gates, and a train that came in through the "
                  "window over the platforms' stairs. Every shop's name is made up. Laid out by tools/citygen/centraal_hal.py (walls and roof: tools/blender/stationshal.py).")
    s.update(style="stationshal", lighting="physical", flood=house.FLOOD, height=H)
    s["materials"].update(floor={"ph": "terrazzo_tiles", "tint": [0.34, 0.33, 0.31], "rough": 0.25, "wet": 0.95, "puddles": 0.25, "puddle_scale": 0.7}, ceiling={"ph": "dark_wood", "tint": [0.3, 0.23, 0.18], "scale": 0.5})
    hero = lambda name, x, z, yaw, y=0.0, **k: loose("hero", [x, y, z], k.pop("size", [1.0, 1.0, 1.0]), yaw, name=name, **k)
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    cases = lambda x, z, yaw, w, count, seed: loose("koffers", [x, 0.0, z], [w, 0.7, 1.0], yaw, count=count, seed=seed)
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, 0.004, z], [w, 0, d], yaw, seed=seed, count=60)
    wall = lambda pos, yaw, w, seed, holes, **k: loose("halwand", pos, [w, H, 0.6], yaw, seed=seed, holes=holes, **k)
    shop = lambda x, name, **k: {"x": x, "w": 4.0, "top": 5.0, "kind": "winkel", "name": name, **k}
    pair = lambda x: [{"x": x - 1.3, "w": 1.9, "sill": 6.0, "top": 8.8, "kind": "raam"}, {"x": x + 1.3, "w": 1.9, "sill": 6.0, "top": 8.8, "kind": "raam"}]
    bays = (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0)
    a = math.radians(YAW)
    back = [NOSE[0] - math.cos(a) * LONG / 2, NOSE[1] - math.sin(a) * LONG / 2]                       # the middle of the carriage, on the floor plan
    s["props"] = [
        # ── the walls: north (the platforms, the metro), south (the square), west and east (the shops) ──
        wall([W / 2, 0.0, 0.0], 0, W, 4, [{"x": HOLE - W / 2, "w": 4.8, "sill": 2.9, "top": 8.9, "kind": "gat"}, {"x": 0.0, "w": 4.4, "top": 5.2, "kind": "open"}, shop(8.0, "PERRONS 8 - 15"), *pair(8.0)],
             words=[{"text": "PERRONS 1 - 7", "x": HOLE - W / 2, "y": 2.15, "tall": 0.4}]),
        wall([W / 2, 0.0, D - 1.25], 180, W, 5, [{"x": 0.0, "w": 5.2, "top": 8.5, "kind": "open"}, {"x": -7.5, "w": 3.0, "sill": 2.6, "top": 8.2, "kind": "raam"}, {"x": 7.5, "w": 3.0, "sill": 2.6, "top": 8.2, "kind": "raam"}], back=0.25),
        wall([0.0, 0.0, D / 2], 90, D, 6, [shop(bays[0], "LOKETTEN"), shop(bays[1], "BAGAGE"), shop(bays[2], "BLOEMEN"), shop(bays[3], "KOFFIE \u00b7 BROOD"), shop(bays[4], "KRANTEN"), shop(bays[5], "SIGAREN"), *[q for x in bays for q in pair(x)]]),
        wall([W, 0.0, D / 2], -90, D, 7, [shop(bays[0], "BOEKEN"), shop(bays[1], "STROOPWAFELS"), shop(bays[2], "DROGIST", up=1.1), shop(bays[3], "WISSELKANTOOR"), shop(bays[4], "KAARTEN", up=0.5), shop(bays[5], "WACHTKAMER"), *[q for x in bays for q in pair(x)]]),
        # ── the train ──
        loose("treinstel", [back[0], 0.0, back[1]], [LONG, 3.8, 2.9], -YAW, dip=DIP, head=70.0, roll=6.0), solid(NOSE[0] - 1.9, 9.2, 3.6, 16.0, 2.6, 90 - YAW),
        {"type": "rubble", "pos": [3.6, 0.0, 2.2], "yaw": 5, "size": [6.4, 1.7, 4.2], "seed": 41, "beams": 14, "brick": "red_bricks_04"}, loose("rubble", [8.6, 0.0, 17.0], [4.4, 0.7, 2.6], 20, seed=43, beams=7), loose("rubble", [5.0, 0.0, 17.8], [4.0, 0.8, 2.6], -10, seed=44, beams=6), solid(4.6, 17.6, 9.2, 1.6),
        # ── the gates it went through ──
        {"type": "ticket_gates", "pos": [18.9, 0.0, GATES], "yaw": 0, "size": [9.8, 1.1, 0.3]}, loose("ticket_gates", [10.6, 0.0, 19.2], [2.0, 1.1, 0.3], 28), solid(10.4, 18.6, 1.6, 1.6),
        # ── the way on: down, under the one line still lit ──
        *[loose("escalator", [x, 0.0, -0.3], [1.4, 5.5, 9.0], 0) for x in (11.2, 12.8)], *[{"type": "block", "pos": [x, -6.5, -5.0], "size": [0.3, 11.5, 9.4], "collide": False, "material": {"ph": "worn_plaster_wall", "tint": [0.4, 0.4, 0.38]}} for x in (9.65, 14.35)],
        {"type": "block", "pos": [12.0, 5.2, -5.0], "size": [5.0, 0.3, 9.4], "collide": False}, {"type": "block", "pos": [12.0, -6.5, -9.85], "size": [5.0, 11.8, 0.3], "collide": False},
        loose("departure_board", [12.0, 5.75, 0.5], [4.4, 1.0, 0.2], 0, hang=0.6, title="METRO 52", rows=[["00:30", "NOORD", "1", "STAAT KLAAR"]]),
        loose("departure_board", [12.6, 5.9, 21.0], [6.4, 2.0, 0.3], 0, hang=2.6, both=True, title="VERTREK", rows=[["23:41", "SCHIPHOL", "4", "RIJDT NIET"], ["23:47", "HAARLEM", "2", "RIJDT NIET"], ["23:52", "UTRECHT", "7", "RIJDT NIET"], ["00:04", "ALKMAAR", "5", "RIJDT NIET"]]),
        # ── who was here: the queue to be written down ──
        {"type": "trestle_table", "pos": [6.0, 0.0, 30.5], "yaw": 0, "size": [2.4, 0.76, 0.8], "laptops": 0}, ph_clip(6.6, 30.4), hero("hurricane_lamp", 5.2, 30.6, 30, 0.76), loose("bulb", [5.2, 0.9, 30.6], [0.04, 0.06, 0.04], color=WARM, strength=24.0),
        hek(10.0, 27.4, 88, 7.5), hek(14.4, 28.4, 91, 5.0, down=[1]), cases(11.0, 27.0, 90, 7.0, 13, 3), cases(13.6, 23.4, 84, 4.0, 6, 9), loose("schoenen", [12.4, 0.0, 29.0], [3.0, 0, 6.0], 0, count=18, seed=5), loose("paraplus", [13.0, 0.0, 26.0], [9.0, 0, 12.0], 0, count=5, seed=8),
        {"type": "lockers", "pos": [0.55, 0.0, 26.0], "yaw": 90, "size": [4.0, 2.0, 0.6], "open": 0.5}, *[{"type": "ticket_machine", "pos": [23.2, 0.0, 24.6 + 1.1 * k], "yaw": -90 + (0, 6, -14)[k], "size": [0.8, 1.7, 0.5]} for k in range(3)],
        # ── the ones who were to wait: made up in rows, one of them slept in ──
        *[{"type": "camp_bed", "pos": [18.1 + 1.12 * k, 0.0, 32.6], "yaw": (0, 4, -3, 0, 7)[k], "size": [0.7, 0.42, 1.9]} for k in range(5)], hek(19.8, 30.0, 1, 5.0, down=[0]), {"type": "evac_board", "pos": [17.3, 0.0, 30.9], "yaw": -26, "size": [1.8, 1.8, 0.7], "to": "METRO 52", "arrow": "left"}, hero("hurricane_lamp", 18.4, 31.0, 50), loose("bulb", [18.4, 0.14, 31.0], [0.04, 0.06, 0.04], color=WARM, strength=24.0),
        {"type": "sandbags", "pos": [7.6, 0, 34.2], "yaw": 3, "size": [3.4, 0.72, 0.45]}, {"type": "sandbags", "pos": [17.2, 0, 34.2], "yaw": -4, "size": [3.0, 0.72, 0.45]},
        {"type": "jam", "pos": [21.7, 0.0, 12.6], "yaw": 4, "size": [4.4, 1.15, 9.0], "seed": 63, "chairs": 26, "tables": 6}, {"type": "jam", "pos": [22.0, 0.0, 20.8], "yaw": -5, "size": [4.0, 1.15, 4.6], "seed": 65, "chairs": 14, "tables": 3}, {"type": "jam", "pos": [17.15, 0.0, 12.72], "yaw": 12, "size": [1.8, 1.2, 2.2], "seed": 67, "chairs": 7, "tables": 1}, *[{"type": "licensed", "model": m, "pos": [x, 0.0, z], "yaw": yaw, "size": [0.6, 1.07, 0.7]} for m, x, z, yaw in (("bin_blue", 12.35, 17.9, 80), ("rubbish_bag", 12.65, 18.9, 10), ("bin_green", 8.95, 23.35, 100), ("bin_blue", 17.6, 32.0, 165))], cases(13.95, 32.8, 12, 1.0, 3, 31), {"type": "sandbags", "pos": [16.05, 0, 32.15], "yaw": -12, "size": [2.5, 1.06, 0.45]}, cases(18.2, 14.4, 20, 3.0, 6, 12), hek(17.9, 4.2, 89, 7.5, down=[1]), hek(21.2, 7.9, 2, 6.0),
        {"type": "evac_board", "pos": [16.55, 0.0, 4.7], "yaw": -30, "size": [1.8, 1.8, 0.7], "to": "METRO 52", "arrow": "left"},
    ]
    s["props"] += [drift(12.6, 31.0, 5.0, 5.0, 1), drift(7.0, 25.0, 5.0, 4.0, 2), drift(17.0, 25.0, 6.0, 4.0, 3), drift(13.4, 14.0, 5.0, 4.0, 4), drift(12.0, 6.0, 4.0, 5.0, 5), drift(19.0, 5.0, 5.0, 4.0, 6), drift(12.0, 20.0, 4.0, 3.0, 7)]
    nx, nz = NOSE
    s["lights"] = [
        # The main one: the train's own headlamps, a metre off the floor, through what's left of the gates.
        light("spot", [nx + 0.75, 1.15, nz + 0.6], HEAD, 9000, 7.0, 26.0, look_at=[15.0, 0.6, 33.0], spot_angle=92, blend=0.5, radius=0.045, shadow=3.0, unseen=True),
        light("spot", [nx - 0.75, 1.05, nz + 0.6], HEAD, 3600, 0.0, 22.0, look_at=[2.6, 1.4, 30.0], spot_angle=64, blend=0.6, radius=0.045, unseen=True),
        light("spot", [2.0, 10.0, -9.0], [0.62, 0.74, 1.0], 16000, 3.0, 26.0, look_at=[9.0, 0.0, 11.0], spot_angle=48, blend=0.5, radius=0.1, unseen=True),                          # what the storm lets in through the hole after it
        light("spot", [12.0, 3.4, -1.6], [0.95, 0.96, 0.9], 900, 3.0, 13.0, look_at=[12.0, 0.0, 5.6], spot_angle=100, blend=0.7, radius=0.08, unseen=True),                            # up from the metro
        light("point", [12.0, 5.3, 1.0], AMBER, 160, 1.6, 8.0, radius=0.2, unseen=True),
        light("point", [5.2, 1.12, 30.6], WARM, 800, 3.0, 12.0, radius=0.03, unseen=True),                                                                                       # the table where they wrote the names
        light("point", [18.4, 0.34, 31.0], WARM, 380, 2.0, 9.0, radius=0.03, unseen=True),                                                                                      # set down by the bed that was slept in
        light("spot", [12.0, 5.6, 39.5], [0.72, 0.86, 1.0], 2600, 2.0, 16.0, look_at=[12.4, 0.0, 30.0], spot_angle=58, blend=0.6, radius=0.08, unseen=True),
        light("spot", [12.6, 9.7, 34.3], [1.0, 0.93, 0.8], 9000, 0.0, 32.0, look_at=[7.2, 2.7, 14.6], spot_angle=26, blend=0.5, radius=0.05, unseen=True),                             # the square's own floodlight, in after him
    ]
    for shot, x, z, tx, tz, power in (("a", 14.6, 32.6, 12.4, 24.0, 200.0), ("b", 10.6, 25.4, 12.4, 33.0, 200.0), ("c", 9.2, 24.6, 4.6, 30.0, 170.0), ("d", 14.2, 24.6, 19.0, 28.0, 200.0), ("e", 14.6, 13.6, 12.4, 5.0, 200.0), ("f", 17.4, 5.4, 14.0, 13.0, 200.0)):
        s["lights"].append(dict(light("area", [x, 4.2, z], [0.85, 0.9, 1.0], 0.0, 0.0, 14.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))
    s["world"] = {"color": [0.010, 0.012, 0.017], "strength": 0.5}
    s["render"] = {"exposure": 1.12, "air": 0.0015, "beyond": 0.5, "bloom": {"threshold": 1.0, "strength": 0.38, "size": 0.55}}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1, **k: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False, **k}
    s["shots"] = [
        shot("a", [15.1, 1.22, 34.0], [8.9, 2.9, 14.0], 50, [0.0, 18.4], [W, 31.2], 0),              # THE picture: the train in the hall
        shot("b", [13.48, 1.2, 16.45], [12.0, 2.5, 36.0], 42, [8.0, 28.4], [16.2, D], 2),              # the way in, the square's light behind him
        shot("c", [10.55, 1.34, 23.65], [3.0, 1.2, 31.6], 54, [0.0, 23.8], [9.6, D]),                 # the names, the lockers
        shot("d", [13.1, 1.3, 22.45], [20.4, 1.2, 31.4], 56, [16.2, 23.0], [W, D]),                  # the beds
        shot("e", [16.4, 1.35, 13.8], [11.2, 2.7, 0.0], 54, [6.4, 0.0], [17.8, 9.4]),                # the metro, the flank of the train
        shot("f", [18.6, 1.5, 3.4], [11.0, 1.9, 16.6], 56, [8.0, 8.6], [W, 18.6]),                  # back along the train to the gates
    ]
    interactable(s, "board", pos=[12.6, 1.0, 21.6], radius=1.4)
    interactable(s, "perrons", pos=[9.4, 1.0, 5.0], radius=1.6, text="The way through to the platforms, shuttered and padlocked. Sprayed across it: TREINEN RIJDEN NIET. One did.")
    interactable(s, "registration", pos=[6.0, 0.8, 31.2])
    interactable(s, "rounds_locker", pos=[1.2, 0.9, 27.0])
    interactable(s, "shells_hall", pos=[18.4, 0.0, 21.0])
    interactable(s, "first_aid_desk", pos=[5.6, 0.8, 30.7])
    if not any(i["id"] == "trein" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "trein", "kind": "examine", "pos": [9.6, 1.0, 14.6], "radius": 1.7,
             "text": "The 23:47 to Haarlem. It got as far as the end of the viaduct. The driver's window is unbroken and the seat is wet. Every coat in the first carriage is still on its hook."}]
    for i, p in (("bij_de_kiosk", [15.4, 0.0, 9.6]), ("bij_de_poortjes", [14.6, 0.0, 15.6]), ("op_het_veldbed", [15.6, 0.0, 30.4])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
    s["dead"] = [{"pos": [13.4, 0.0, 19.4], "yaw": 40, "variant": 1, "prone": True, "blood": 0.4}, {"pos": [16.8, 0.0, 3.0], "yaw": 200, "variant": 0, "prone": False, "blood": 0.5}]
    return s


def ph_clip(x, z):
    return house.ph("clipboard", [x, 0.78, z], 15, 1.0)


house.MAKERS["centraal_hal"] = centraal_hal

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["centraal_hal"])
