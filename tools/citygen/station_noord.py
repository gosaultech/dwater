# damned_waters/tools/citygen/station_noord.py
"""Purpose: Station Noord, the end of line 52 and of the game, laid out and dressed to docs/room_standard.md. The army got everything ready for the
thousands who were coming: a hundred and eighty beds, made up, in rows. The water has come up between them and stands perfectly still, a hand
under the blankets. Nobody has slept in any of them but one. Reads the room's file for its story (ids, texts), replaces its set, and writes
it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/station_noord.py

ELI5: a table laid for a party, seen through the window the morning after nobody came.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import TOWER, interactable, light, loose

W, D = 18.0, 56.0
EDGE = (4.6, 13.4)                           # the platform (x)
MIRROR = -0.1                                # m: the water, a hand under the platform's edge
FIELD = -0.4                                 # m: the ground the beds stand on
TRAIN = (3.05, 28.2)                          # the train he came on: its middle (x, z), nose north
LONG = 34.9
BACK = 39.6                                  # z: past here the roof has come down
WARM = [1.0, 0.7, 0.4]
SEA = 700.0   # how far the water runs, metres


def station_noord(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/station_noord.json \u2014 RoomSpec for Station Noord (line 52's last stop): a platform between two flooded tracks, the train he came on, and beside it, in still black water "
                  "under the army's floodlights, a field of camp beds made up for thousands who never came. Laid out by tools/citygen/station_noord.py. Outdoor (street.py builds the ground; noord.py the beds).")
    s["lighting"], s["flood"] = "physical", house.FLOOD
    o["tide"] = house.FLOOD
    slabs = {"ph": "square_concrete_pavers", "tint": [0.22, 0.22, 0.222], "wet": 0.95, "puddles": 0.45, "puddle_scale": 0.8}
    dark = {"color": [0.05, 0.05, 0.048], "rough": 0.9}
    x0, x1 = EDGE
    o["ground"] = [{"name": "perron", "min": [x0, -4.0], "max": [x1, 60.0], "y": 0.0, "material": slabs}, {"name": "perron_base", "min": [x0, -4.0], "max": [x1, 60.0], "y": -0.5, "material": dark},
                   {"name": "bodem_w", "min": [-60.0, -60.0], "max": [x0, 110.0], "y": -1.4, "material": dark}, {"name": "bodem_e", "min": [x1, -60.0], "max": [110.0, 110.0], "y": -1.4, "material": dark}]
    o["rows"] = [{"from": -40.0, "to": 100.0, "line": -44.0, "facing": "east", "lit": 0.03, "shops": 0.0, "solid": True}, {"from": -40.0, "to": 100.0, "line": 74.0, "facing": "west", "lit": 0.03, "shops": 0.0, "solid": True}]
    o["lamps"], o["lamp_power"] = [], 0.0
    hero = lambda name, x, z, yaw, y=0.0, **k: loose("hero", [x, y, z], k.pop("size", [1.0, 1.0, 1.0]), yaw, name=name, **k)
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    cases = lambda x, z, yaw, w, count, seed: loose("koffers", [x, 0.0, z], [w, 0.7, 0.9], yaw, count=count, seed=seed)
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, 0.004, z], [w, 0, d], yaw, seed=seed, planks=0, count=60)
    beds = lambda cx, cz, w, d, seed, **k: loose("veldbedden", [cx, FIELD, cz], [w, 0.44, d], 0, seed=seed, **k)
    s["props"] = [
        # ── the water, both sides, and the beds in it ──
        # (it runs on for 700 m: a sheet that stops sooner has an edge, and the sky shows smeared under it)
        *[loose("waterspiegel", [x, MIRROR, z], [w, 0.0, d], 0, ripple=0.035) for x, z, w, d in (
            (x1 + SEA / 2, 24.0, SEA, 2 * SEA), (x0 - SEA / 2, 24.0, SEA, 2 * SEA), ((x0 + x1) / 2, -4.0 - SEA / 2, x1 - x0, SEA), ((x0 + x1) / 2, 60.0 + SEA / 2, x1 - x0, SEA))],
        beds(20.6, 6.0, 9.0, 46.0, 5, used=33, gone=[12]), beds(32.0, 6.0, 9.0, 46.0, 6, gone=[40, 61]),
        solid(x0 / 2, D / 2, x0, D), solid((x1 + W) / 2, D / 2, W - x1, D),
        # ── the train he came on ──
        loose("metrotrein", [TRAIN[0], 0.0, TRAIN[1]], [LONG, 3.6, 3.0], 90, cars=[{"open": {"l": 0.85, "r": 0.85}, "tubes": 7.0, "color": [1.0, 0.8, 0.55], "head": 30.0}, {"open": {"l": 0.85, "r": 0.85}, "tubes": 7.0, "color": [1.0, 0.8, 0.55], "head": 6.0, "head_color": [1.0, 0.03, 0.02]}]),
        *[loose("platform_edge", [x, 0.0, 28.0], [64.0, 0.01, 1.0], yaw) for x, yaw in ((x0 + 0.5, -90), (x1 - 0.5, 90))],
        # ── the roof over the platform, down at its south end ──
        loose("perronkap", [9.0, 0.0, 18.0], [42.0, 4.4, 9.4], 90, seed=4, on=0.3), *[solid(9.0, z, 0.5, 0.5, 4.0) for z in (-2.0, 8.0, 18.0, 28.0, 38.0)],
        loose("rubble", [9.0, 0.0, 43.2], [8.6, 1.7, 6.0], 4, seed=12, beams=16), solid(9.0, BACK + 1.0, 9.0, 1.4), hek(6.6, BACK, 4, 2.5), hek(11.4, BACK - 0.1, -6, 2.5, down=[0]),
        # ── what stands ready on the platform ──
        {"type": "trestle_table", "pos": [11.6, 0.0, 8.6], "yaw": -86, "size": [2.4, 0.76, 0.8], "laptops": 0}, hero("hurricane_lamp", 11.6, 8.0, 30, 0.76), loose("bulb", [11.6, 0.9, 8.0], [0.04, 0.06, 0.04], color=WARM, strength=24.0),
        loose("schoenen", [12.4, 0.0, 21.0], [1.0, 0, 9.0], 0, count=20, seed=5), cases(7.4, 33.4, 86, 4.0, 6, 3), cases(11.9, 28.0, 92, 5.0, 7, 5), cases(7.0, 12.0, 95, 4.0, 5, 8),
        {"type": "bank", "pos": [10.0, 0.0, 24.0], "yaw": 84, "size": [1.8, 0.85, 0.5]}, loose("kinderwagens", [12.75, 0.0, 11.55], [1.0, 1.0, 1.0], 0, put=[[0, 0, 196, 0]]), solid(12.75, 11.55, 0.7, 0.8), cases(7.2, 17.7, 104, 1.8, 4, 11),
        # ── close to the lens: what was carried out for them and never handed round ──
        *[{"type": "licensed", "model": m, "pos": [x, 0.0, z], "yaw": yaw, "size": [0.6, 1.07 if "bin" in m else 0.5, 0.7]} for m, x, z, yaw in (("bin_green", 11.25, 37.95, 20), ("bin_blue", 13.0, 23.9, 100))],
        {"type": "camp_bed", "pos": [10.45, 0.0, 11.9], "yaw": 6, "size": [0.75, 0.44, 1.95], "seed": 8}, {"type": "camp_bed", "pos": [9.35, 0.0, 11.7], "yaw": -3, "size": [0.75, 0.44, 1.95], "seed": 9},
        # ── the way out ──
        {"type": "ticket_gates", "pos": [6.1, 0.0, 1.6], "yaw": 0, "size": [2.8, 1.1, 0.3]}, {"type": "ticket_gates", "pos": [11.9, 0.0, 1.6], "yaw": 0, "size": [2.8, 1.1, 0.3]}, loose("wall_sign", [9.0, 3.5, 2.6], [3.2, 0.5, 0.03], 0, text="NOORD", panel={"color": [0.02, 0.05, 0.16], "rough": 0.4}, color=[1.0, 1.0, 1.0], glow=1.6),
        {"type": "sandbags", "pos": [12.2, 0, 3.6], "yaw": 86, "size": [2.6, 0.72, 0.45]}, {"type": "evac_board", "pos": [6.0, 0.0, 6.4], "yaw": 14, "size": [1.8, 1.8, 0.7], "to": "OPVANG", "arrow": "up"},
        # ── the army's lamps, out in the water behind the beds, and what it came in ──
        loose("light_tower", [38.6, FIELD, 2.0], [1.6, 7.4, 1.2], -80), loose("light_tower", [39.0, FIELD, 24.0], [1.6, 7.4, 1.2], -100),
        loose("hero", [44.0, FIELD - 0.2, 10.0], [6.7, 2.8, 2.4], 84, name="truck_cargo"), loose("hero", [44.6, FIELD - 0.2, 17.6], [6.7, 2.8, 2.4], 92, name="truck_cargo"), loose("bus", [43.0, FIELD - 0.2, -8.0], [12.0, 3.2, 2.6], 80),
        loose("aid_post", [44.0, FIELD, 32.0], [6.0, 3.4, 6.0], -90, military=True, seed=6), loose("hero", [15.6, MIRROR - 0.3, 25.4], [1.0, 0.5, 0.5], 20, name="life_vest"),
    ]
    s["props"] += [drift(10.6, 35.0, 4.0, 5.0, 1), drift(6.6, 25.0, 3.4, 6.0, 2), drift(11.6, 13.0, 3.0, 5.0, 3), drift(8.0, 6.0, 5.0, 4.0, 4), drift(10.6, 19.0, 4.0, 5.0, 5)]
    s["fx"] = [{"kind": "flicker", "pos": [9.0, 4.0, 10.0], "amount": 0.14, "radius": 6.0, "seed": 5}]      # one of the tubes is going
    s["lights"] = [
        # The main one: the army's tower behind the beds. Low and hard over the water: every blanket has a bright edge and a black side toward him.
        light("spot", [38.2, 6.6, 2.4], TOWER, 26000, 8.0, 46.0, look_at=[13.0, 0.0, 12.0], spot_angle=92, blend=0.5, radius=0.09, shadow=4.0, unseen=True),
        light("spot", [38.6, 6.6, 23.6], TOWER, 24000, 4.0, 46.0, look_at=[14.0, 0.0, 27.0], spot_angle=92, blend=0.5, radius=0.09, unseen=True),
        # The one against it: the train, that would still take him back.
        *[light("area", [4.35, 2.1, z], WARM, 140, 2.0 if k % 2 else 0.0, 8.0, look_at=[9.0, 0.0, z], size=1.2, unseen=True) for k, z in enumerate((15.2, 20.3, 25.4, 30.9, 36.0, 41.1))],
        light("point", [11.6, 1.05, 8.0], WARM, 90, 2.4, 8.0, radius=0.03, unseen=True),
        light("spot", [9.0, 4.3, -3.0], TOWER, 1200, 3.0, 14.0, look_at=[9.0, 0.0, 5.0], spot_angle=80, blend=0.6, radius=0.08, unseen=True),                                 # and one over the way out
    ]
    for shot, x, z, tx, tz, power in (("a", 14.0, 9.0, 11.0, 17.0, 200.0), ("b", 6.0, 19.6, 10.0, 11.0, 200.0), ("c", 11.8, 38.0, 7.6, 29.0, 200.0), ("d", 10.8, 20.6, 8.4, 33.0, 200.0), ("e", 10.4, 12.6, 9.0, 4.0, 200.0)):
        s["lights"].append(dict(light("area", [x, 3.8, z], [0.85, 0.9, 1.0], 0.0, 0.0, 14.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))
    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.034, "tint": [0.55, 0.68, 0.95], "rotation": 40, "storm": {"seed": 11, "glow": [[96, 0.6], [200, 0.5]], "moon": [70, 0.4], "light": 0.35}}
    s["render"] = {"exposure": 1.0, "reach": 70.0, "bloom": {"threshold": 0.95, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 24.0, "depth": 170.0, "strength": 0.2}}, "air": 0.0019, "air_box": [[-6.0, -0.1, -20.0], [50.0, 9.0, 60.0]]}
    s["fx"] = []
    shot = lambda i, pos, at, fov, lo, hi, pr=1, **k: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False, **k}
    s["shots"] = [
        shot("a", [22.0, 0.72, 8.2], [9.0, 1.45, 18.4], 44, [4.6, 12.6], [13.4, 22.6]),            # THE picture: from between the beds, across the water, at him and the lit train
        shot("b", [5.3, 1.35, 20.4], [13.2, 1.0, 5.0], 58, [4.6, 8.0], [13.4, 12.6]),              # along the platform, the whole field of them
        shot("c", [12.8, 1.45, 38.8], [7.6, 1.5, 22.0], 54, [4.6, 22.6], [13.4, 35.2]),            # off the train
        shot("d", [11.8, 1.4, 22.8], [7.6, 1.5, 40.0], 54, [4.6, 35.2], [13.4, 39.6]),             # the end of the roof
        shot("e", [12.2, 1.4, 13.4], [8.4, 2.0, 0.0], 54, [4.6, 0.0], [13.4, 8.0]),                 # the gates
    ]
    interactable(s, "train_back", pos=[5.0, 1.0, 36.0])
    interactable(s, "the_end", text="Noord. The army's floodlights are on over the bus station: tents pitched, trucks parked in rows, and beds, made up, as far as the lamps reach. The water stands between them without a ripple. Nobody. Not a soldier, not one of the "
                                    "thousands who came this way tonight.\n\nOut on the IJ a ship's horn sounds, once, and stops.")
    if not any(i["id"] == "bedden" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "bedden", "kind": "examine", "pos": [12.8, 0.8, 18.6], "radius": 1.6,
             "text": "A hundred and eighty beds. Every blanket squared, every sheet turned down, a paper tag on each with a name and a time from Centraal's list. One has been slept in. The tag on that one has been torn off."}]
    s["dead"] = []
    s["spawns"]["from_metro"] = {"pos": [6.0, 0.0, 30.9], "yaw": -90}
    return s


house.MAKERS["station_noord"] = station_noord

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["station_noord"])
