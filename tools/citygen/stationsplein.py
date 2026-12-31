# damned_waters/tools/citygen/stationsplein.py
"""Purpose: Stationsplein, laid out and dressed to docs/room_standard.md. The IJ came through the station and took the bicycles with it,
all of them, and broke against the trams: a wave of a thousand bicycles stands across the square, over a tram with its lamps still
on, and somebody has cut a way through it. Reads the room's file for its story (ids, texts, items, who's in it), replaces its set, and
writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/stationsplein.py

The way through: in from Damrak (south), up between the fences of the queue, west to the buses or east to the aid tent, through the cut
in the wave, and across the army's yard to the station's middle arch.

ELI5: a fence of thorns round a castle, and one gap in it.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import LAMP, TOWER, interactable, light, loose

W, D = 70.0, 63.6
LIP = 67.0                                   # (paving, water and rails run on under the lens in Damrak: stopped at D they end in a step)
WATER = 0.015
WAVE = (14.0, 52.0, 16.0, 22.0)              # x0, x1, z0, z1: it breaks toward Damrak, so its steep side is the south one
CUT = (32.35, 34.85)                         # the way somebody cut through it (x)
CREST = 7.4                                  # (what its crest swings about; the real top is some 5 m)
FALLEN = (39.7, 31.6)                        # the army's floodlight, over on its side and still on (x, z)
WARM = [1.0, 0.6, 0.27]


def hero(name, pos, yaw, size, **k):
    return {"type": "hero", "name": name, "pos": pos, "yaw": yaw, "size": size, **k}


def ground():
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    return [{"name": "plein", "min": [0.0, 0.0], "max": [W, 40.0], "y": -0.012, "swell": 0.028, "material": slabs},
            {"name": "hendrikkade", "min": [0.0, 40.0], "max": [W, LIP], "y": -0.012, "swell": 0.028, "material": clinker},
            {"name": "kerb_stone", "min": [0.0, 39.93], "max": [W, 40.07], "y": 0.012, "material": kerb},
            {"name": "under_w", "min": [-45.0, -1.6], "max": [0.0, D], "y": -0.07, "material": slabs}, {"name": "under_e", "min": [W, -1.6], "max": [115.0, D], "y": -0.07, "material": slabs}]


def stationsplein(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/stationsplein.json \u2014 RoomSpec for Stationsplein (the city, district 7: Centraal): the square before Centraal Station, the trams' terminus, buses left where "
                  "they stood, the army's checkpoint, and across all of it a wave of a thousand bicycles that the flood threw against a tram. Every business name is made up, the landmarks keep theirs. "
                  "Laid out by tools/citygen/stationsplein.py. Outdoor (street.py, city.py, tram.py and centraal.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    o["ground"] = ground()
    o["tracks"] = [{"from": a, "to": b, "y": 0.0, "head": 0.019, **k} for a, b, k in (([34.6, LIP], [34.6, 32.0], {"poles": False}), ([34.6, 32.0], [25.0, 24.6], {"poles": False}), ([25.0, 24.6], [-30.0, 24.6], {}), ([26.0, 19.0], [-30.0, 19.0], {}))]
    for r in o["rows"]:
        r.update(lit=0.07, shops=0.0)
    o["far_solid"] = True                     # (Damrak's houses are seen end on from the station's door)
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, LIP]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.36], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, w, h=0.72: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    bike = lambda x, z, yaw, roll=0.0: loose("bike", [x, -0.02 + (0.05 if roll else 0), z], [1.8, 1.1, 0.5], yaw, **({"roll": roll} if roll else {}))
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    cases = lambda x, z, yaw, w, count, seed: loose("koffers", [x, 0.0, z], [w, 0.7, 1.2], yaw, count=count, seed=seed)
    block = lambda x, z, yaw=0, **k: {"type": "jerseyblok", "pos": [x, 0.0, z], "yaw": yaw, "size": [3.0, 0.85, 0.6], **k}
    shut = lambda x0, z0, x1, z1: {"type": "collider", "pos": [(x0 + x1) / 2, 0.0, (z0 + z1) / 2], "size": [x1 - x0, 1.4, z1 - z0]}
    x0, x1, z0, z1 = WAVE
    mid = (x0 + x1) / 2
    s["props"] = [
        {"type": "stationsgevel", "pos": [-20.0, 0.0, -1.5], "yaw": 0, "size": [110.0, 18.0, 40.0], "arch_open": True, "encloses": ["centraal_hal"], "collide": False, "seed": 9},
        # ── the wave, the tram in it, the cut ──
        {"type": "fietsgolf", "pos": [mid, 0.0, (z0 + z1) / 2], "yaw": 180, "size": [x1 - x0, CREST, z1 - z0], "count": 2300, "seed": 7, "gap": [mid - CUT[1], mid - CUT[0]], "collide": False},
        shut(x0, z0 + 0.6, CUT[0] - 0.25, z1), shut(CUT[1] + 0.25, z0 + 0.6, x1, z1),
        {"type": "city_tram", "pos": [10.4, 0.0, 18.8], "yaw": 180, "size": [30.0, 3.4, 2.5], "board": "4  CENTRAAL", "number": "2063", "open": [0], "dark": [], "gone": [[1, 1, 0]], "power": 520.0, "seed": 6},
        {"type": "fietsgolf", "pos": [20.4, 0.0, 23.4], "yaw": 180, "size": [13.0, 1.3, 3.6], "count": 120, "seed": 19, "collide": False}, shut(13.8, 21.6, 26.4, 24.7),      # (what ran on past it)
        bike(31.0, 23.4, 160, 80), bike(36.6, 23.2, 30, 78), bike(38.9, 24.0, 100, 82), bike(28.4, 23.8, 60, 76), bike(36.2, 14.6, 70, 82), bike(31.3, 14.4, 130, 78), bike(24.2, 23.6, 15, 80),
        loose("betonschaar", [34.62, 0.02, 23.3], [0.9, 0.1, 0.3], 28),
        # ── east of it: a bus on the end of the wave, the aid tent ──
        {"type": "bus", "pos": [58.2, 0.0, 19.2], "yaw": 7, "size": [12.0, 3.2, 2.6]}, hek(53.4, 23.8, 88, 2.5), {"type": "rubble", "pos": [65.4, 0, 21.4], "yaw": 20, "size": [4.6, 0.9, 3.0], "seed": 31, "beams": 6},
        {"type": "aid_post", "pos": [56.6, 0.0, 28.2], "yaw": -90, "size": [6.0, 3.2, 5.0], "covered": 2, "seed": 5},
        hero("ambulance", [55.6, -0.05, 34.6], 80, [5.35, 2.4, 2.0]), hek(48.6, 38.9, 2, 12.5, down=[1]), hek(54.6, 39.0, 88, 5.0),
        *[loose("hero", [x, 0.0, z], [1.9, 0.3, 0.6], y, name="corpse_bag") for x, z, y in ((50.2, 24.2, 6), (50.3, 25.1, -3), (50.1, 26.0, 4))],
        # ── the fallen lamp: it lies right across the square, so east is round the end of it ──
        loose("hero", [FALLEN[0] + 0.2, 0.75, FALLEN[1] - 4.6], [1.6, 5.0, 1.6], 180, name="light_tower_site", pitch=-84), shut(FALLEN[0] - 0.7, z1 - 0.4, FALLEN[0] + 0.9, FALLEN[1] + 0.4), bags(FALLEN[0] + 0.3, 23.6, 80, 3.0, 0.5),
        *[loose("bulb", [FALLEN[0] - 0.34 * k, 0.55 + 0.06 * k, FALLEN[1] + 0.05 * k], [0.24, 0.24, 0.2], color=TOWER, strength=55.0) for k in (-1, 0, 1)],
        # ── the queue: two fences from Damrak to the trams, and everything it was carrying ──
        hek(28.9, 57.0, 88, 12.5, down=[1]), hek(28.6, 45.8, 89, 10.0), hek(41.6, 57.0, 93, 12.5, down=[3]), hek(42.0, 45.4, 91, 11.0, down=[0]),
        cases(31.0, 54.0, 86, 9.0, 16, 3), cases(39.4, 50.6, 95, 7.0, 12, 5), cases(32.0, 41.0, 100, 6.0, 10, 8), cases(30.4, 30.6, 60, 5.0, 8, 12), cases(37.4, 33.8, 20, 3.0, 5, 14), cases(35.6, 7.4, 88, 7.0, 9, 15),
        loose("paraplus", [35.0, WATER, 46.0], [12.0, 0, 26.0], 0, count=8, seed=21), loose("schoenen", [33.6, 0.0, 27.0], [6.0, 0, 5.0], 0, count=22, seed=5), loose("schoenen", [34.0, 0.0, 12.0], [5.0, 0, 5.0], 0, count=12, seed=6),
        {"type": "evac_board", "pos": [38.2, 0.0, 57.6], "yaw": -14, "size": [2.0, 1.8, 0.8], "to": "CENTRAAL", "arrow": "up"},
        # ── the west side: the bus that never left, a wreck, the stop ──
        {"type": "bus", "pos": [15.6, 0.0, 37.6], "yaw": 84, "size": [12.0, 3.2, 2.6]}, hero("wreck_blue", [20.4, -0.05, 40.4], 20, [3.75, 1.5, 1.75]), hek(25.4, 41.0, 3, 7.5, down=[1]), {"type": "rubble", "pos": [18.0, 0, 42.6], "yaw": 10, "size": [5.4, 0.9, 3.0], "seed": 41, "beams": 8},
        {"type": "halte", "pos": [8.6, 0.0, 27.4], "yaw": 0, "size": [13.0, 0.2, 2.5], "board": "4  CENTRAAL", "shelter": 1.6, "post": -4.2, "gone": [1], "power": 26.0}, hek(15.9, 28.2, 88, 7.5),
        # ── closed off: west and east of the entrance ──
        hek(27.6, 63.0, 0, 5.0), hek(43.4, 63.0, 0, 5.0), {"type": "rubble", "pos": [46.0, 0, 57.0], "yaw": 80, "size": [9.0, 0.9, 3.4], "seed": 43, "beams": 9}, {"type": "rubble", "pos": [25.6, 0, 55.6], "yaw": 94, "size": [10.0, 0.9, 3.4], "seed": 44, "beams": 9}, hek(46.6, 46.4, 84, 7.5),
        # ── the army's yard before the arch ──
        block(29.6, 2.6, 4), block(26.4, 2.4, -5), block(40.6, 2.6, -4, text="NIET MEER"), block(43.8, 2.4, 6), bags(29.8, 5.0, 82, 3.4), bags(40.4, 5.2, 97, 3.4),
        loose("prikkeldraad", [27.4, 0.0, 1.2], [6.0, 0.9, 0.9], 2, seed=3), loose("prikkeldraad", [43.0, 0.0, 1.2], [6.0, 0.9, 0.9], -2, seed=4),
        hero("truck_cargo", [21.4, -0.05, 9.6], 96, [6.7, 2.8, 2.4]), {"type": "trestle_table", "pos": [26.4, 0.0, 10.6], "yaw": 20, "size": [2.0, 0.76, 0.8]}, loose("hero", [26.0, 0.76, 10.5], [0.2, 0.35, 0.2], 30, name="hurricane_lamp"), loose("bulb", [26.0, 0.9, 10.5], [0.04, 0.06, 0.04], color=LAMP, strength=24.0),
        hek(43.6, 9.3, 89, 15.0, down=[2]), hero("wreck_wagon", [46.0, -0.05, 9.6], 80, [4.2, 1.45, 1.8]), hek(19.0, 8.6, 90, 15.0, down=[3]),
        shut(18.7, 0.0, 19.3, 16.8), shut(53.0, 21.6, 54.0, 25.4), shut(16.4, 40.4, 19.4, 41.6), shut(41.6, 38.4, 45.4, 39.4), shut(43.3, 0.0, 43.9, 16.8), shut(28.0, 62.2, 29.3, D), shut(41.1, 62.2, 42.4, D),       # (no way round the end of a fence)
        loose("hero", [41.6, 0.0, 7.4], [1.9, 0.3, 0.6], 86, name="corpse_bag"), loose("hero", [42.5, 0.0, 7.6], [1.9, 0.3, 0.6], 94, name="corpse_bag"),
    ]
    s["props"] += [drift(35.0, 58.0, 6.4, 4.4, 1), drift(33.0, 48.4, 6.0, 4.4, 2, 10), drift(37.0, 41.0, 6.0, 4.0, 3, -9), drift(24.4, 38.0, 6.0, 4.4, 4), drift(20.6, 30.0, 5.4, 4.0, 5, 8), drift(28.0, 27.0, 6.0, 3.6, 6), drift(39.0, 26.4, 6.4, 3.6, 7, -12), drift(48.6, 31.0, 5.4, 4.4, 8),
                   drift(52.0, 37.0, 5.0, 3.4, 9, 10), drift(33.8, 24.8, 4.4, 3.0, 10), drift(34.4, 12.6, 6.0, 4.0, 11), drift(27.0, 7.6, 4.6, 4.0, 12), drift(39.0, 11.0, 5.6, 4.0, 13, 8), drift(34.6, 3.6, 4.6, 3.6, 14)]
    s["props"] += [{"type": "bollard", "pos": [x, 0.0, z], "size": [0.2, 0.9, 0.2]} for x, z in ((31.6, 0.7), (38.4, 0.7), (30.4, 62.4), (40.4, 62.4))]
    o["lamps"], o["lamp_power"] = [[24.0, 49.0], [47.6, 43.4], [26.4, 14.2], [44.0, 14.4], [12.4, 31.0]], 0.0

    fx, fz = FALLEN
    s["lights"] = [
        # The main one: the army's floodlight, knocked over and still on. It lies lower than the wheels, so the wave stands on the front of the station three storeys tall, and so does he.
        light("spot", [fx - 0.1, 0.6, fz - 0.25], TOWER, 60000, 9.0, 46.0, look_at=[31.4, 9.0, 0.0], spot_angle=112, blend=0.35, radius=0.04, shadow=4.0, unseen=True),
        # The one against it: the lamps in the hall, through the only arch the army left open.
        light("spot", [35.0, 5.0, -4.6], WARM, 9000, 7.0, 26.0, look_at=[34.6, 0.0, 9.0], spot_angle=74, blend=0.6, radius=0.12, shadow=3.0, unseen=True),
        light("point", [35.0, 5.6, -1.4], WARM, 1100, 2.0, 10.0, radius=0.2, unseen=True),
        light("point", [26.0, 1.0, 10.5], LAMP, 90, 2.4, 8.0, radius=0.03, unseen=True),                          # the army's table
        light("spot", [56.6, 2.7, 28.2], WARM, 3400, 3.0, 18.0, look_at=[51.0, 0.0, 28.6], spot_angle=110, blend=0.7, radius=0.08, shadow=2.0, unseen=True),      # the tent
        light("spot", [17.6, 2.3, 36.0], [0.9, 0.95, 1.0], 2400, 3.0, 18.0, look_at=[23.0, 0.0, 34.0], spot_angle=110, blend=0.7, radius=0.1, unseen=True),        # the bus's own doors
        light("spot", [33.8, 7.0, 71.0], TOWER, 4200, 4.0, 24.0, look_at=[35.0, 0.0, 55.0], spot_angle=62, blend=0.6, radius=0.08, unseen=True),                   # in from Damrak, over his shoulder
    ]
    # What still moves: the ambulance's beacon, the floodlight failing, the tram's wire spitting where the wave pulled at it.
    s["fx"] = [{"kind": "strobe", "pos": [55.6, 2.5, 34.6], "color": [0.1, 0.3, 1.0], "rate": 1.7, "seed": 11}, {"kind": "flicker", "pos": [fx, 0.7, fz], "amount": 0.1, "radius": 9.0, "seed": 4},
               {"kind": "sparks", "pos": [25.0, 5.8, 24.6], "every": 6.5, "seed": 8}]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees and no other view gets.
    for shot, x, z, tx, tz, power in (("a", 35.6, 66.0, 35.0, 56.0, 460.0), ("i", 32.0, 53.0, 35.0, 43.0, 460.0), ("b", 36.6, 39.0, 34.0, 29.0, 420.0), ("c", 28.4, 42.0, 22.0, 33.0, 460.0), ("d", 43.6, 42.6, 50.0, 31.0, 460.0), ("e", 32.0, 29.0, 34.0, 20.0, 300.0),
                                      ("f", 38.6, 14.6, 35.0, 4.0, 360.0), ("g", 35.0, 11.0, 26.0, 8.0, 400.0), ("h", 36.0, 1.0, 34.0, 11.0, 360.0)):
        s["lights"].append(dict(light("area", [x, 4.6, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 9, "glow": [[256, 1.0], [318, 0.4]], "moon": [290, 0.42], "light": 0.38}}
    s["render"] = {"exposure": 1.3, "reach": 64.0, "beyond": 0.35, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 22.0, "depth": 190.0, "strength": 0.34}},
                   "air": 0.0026, "air_box": [[8.0, -0.3, 0.0], [64.0, 12.0, 70.0]]}

    zoned = lambda i, pos, look, fov, lo, hi, pr=1, **k: {"id": i, "pos": pos, "look_at": look, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False, **k}
    s["shots"] = [
        zoned("a", [36.4, 1.5, 68.2], [34.0, 4.2, 40.0], 48, [0.0, 50.0], [W, D]),                 # in from Damrak: the queue's fences, the wave, the station over it
        zoned("i", [31.0, 1.3, 56.0], [36.8, 4.4, 30.0], 52, [28.4, 37.4], [41.9, 50.2]),          # between the fences, the lamp on the ground ahead
        zoned("b", [36.6, 1.0, 41.0], [31.0, 5.0, 18.0], 48, [28.4, 23.8], [39.2, 37.6]),          # THE picture: the wave, and what it throws on the station
        zoned("c", [29.2, 1.4, 44.4], [19.6, 2.3, 24.0], 50, [0.0, 22.0], [28.6, 47.0]),           # the west side: the tram running into it, the bus
        zoned("d", [40.8, 1.4, 42.8], [50.4, 1.9, 24.0], 50, [38.8, 22.0], [W, 41.6], 2),             # the east side: past the fallen lamp to the tent
        zoned("e", [31.4, 1.3, 31.0], [34.6, 3.2, 10.0], 50, [28.4, 16.2], [39.2, 24.0]),          # the cut
        zoned("f", [38.8, 1.4, 16.4], [34.8, 3.4, 0.0], 48, [29.9, 0.0], [W, 8.0]),               # the arch
        zoned("g", [37.0, 1.4, 11.0], [22.0, 2.0, 7.8], 54, [0.0, 0.0], [30.0, 16.4]),             # the truck, the table, the notice
        zoned("h", [37.6, 1.4, 0.9], [34.2, 3.4, 20.0], 50, [29.9, 7.8], [W, 16.4]),          # looking back: the wave against its own light
    ]
    interactable(s, "notice", pos=[26.6, 0.8, 11.0])
    interactable(s, "shells_truck", pos=[24.0, 0.0, 6.2])
    interactable(s, "first_aid_tent", pos=[53.2, 0.0, 28.8])
    interactable(s, "rounds_bus", pos=[18.4, 0.0, 35.6])
    interactable(s, "station", pos=[35.0, 1.0, 3.4])
    if not any(i["id"] == "fietsgolf" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "fietsgolf", "kind": "examine", "pos": [30.4, 1.0, 24.0], "radius": 1.8,
             "text": "Bicycles. Every one that was ever parked at Centraal, and a tram somewhere underneath. The water picked them all up together and put them all down together. One bell is still ringing. It must be the wind."},
            {"id": "doorgang", "kind": "examine", "pos": [34.6, 0.6, 23.6], "radius": 1.5,
             "text": "Somebody cut a way through, frame by frame, and left the bolt cutters. The cuts are bright. The grips are still warm."}]
    for i, p in (("bij_de_tram", [21.0, 0.0, 29.0]), ("op_het_plein", [48.0, 0.0, 30.0]), ("bij_de_poort", [35.0, 0.0, 10.4])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
                e.pop("pos0", None)
    s["dead"] = [{"pos": [36.4, -0.012, 27.4], "yaw": 40, "variant": 1, "prone": True, "blood": 0.4}, {"pos": [31.6, -0.012, 8.4], "yaw": 160, "variant": 0, "prone": True, "blood": 0.5}, {"pos": [47.6, -0.012, 27.0], "yaw": 250, "variant": 2, "prone": True, "blood": 0.3}]
    return s


house.MAKERS["stationsplein"] = stationsplein

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["stationsplein"])
