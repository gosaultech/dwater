# damned_waters/tools/citygen/rokin_zuid.py
"""Purpose: the south half of Rokin, laid out and dressed to docs/art_direction.md. The Allard Pierson tried to get its
collection to Centraal by tour boat. The boat took six stone women and went down at the quay with her lamps on; what was still on
its way to her stands about in the street. Reads the room's file for its story (ids, texts, items, who's in it), replaces its
set, and writes it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/rokin_zuid.py

The way through: in from the Muntplein (south), between the museum's open doors and the drowned boat; past a gladiator on a
trolley with a taxi's lamps behind him; the hotel with sheets knotted down its front (its lobby is a room), a
painted coffin afloat beside the boat that never sailed; north, toward the Dam.

ELI5: a removal van's day gone wrong, except that everything in the van is a god.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import FLAME, LAMP, interactable, light, loose
from thorbeckeplein import WATER, hero

W, D = 26.0, 80.0
CANAL = -0.35                        # the basin, brim full
COLD, WARM, GREEN = [0.74, 0.88, 1.0], [1.0, 0.74, 0.46], [0.5, 0.95, 0.74]
XENON, FIRELIGHT = [0.86, 0.94, 1.0], [1.0, 0.44, 0.15]      # the taxi's headlamps; a boat burning
HEADLAMPS = ((15.62, 0.62, 45.72), (16.98, 0.62, 45.5))
MUSEUM, STEPS = 69.0, 22.75          # the middle of its front (z), where its steps end (x)
HOTEL = 27.2425                      # the hotel's door (z)
BOAT = [-2.75, -2.42, 62.0]          # the one that went down: the flat of her bottom, amidships
BURNING = (-10.6, 25.0)              # the third boat, adrift
GAP = (62.4, 72.4)                   # where they took the railing out for the gangway, and to swing the women aboard


def ground():
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    quay = {"ph": "brick_pavement_02", "tint": [0.4, 0.365, 0.345], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    out = [{"name": n, "min": a, "max": b, "y": -0.012, "swell": q, "material": m} for n, a, b, m, q in (("quay", [0.0, 0.0], [6.0, D], quay, 0.018), ("road", [6.0, 0.0], [22.0, D], clinker, 0.028), ("pavement_e", [22.0, 0.0], [W, D], slabs, 0.028))]      # (a flatter quay: seen from above, its high stones stood out of the water like plates)
    out += [{"name": "kerb_stone", "min": [x - 0.07, 0.0], "max": [x + 0.07, D], "y": 0.012, "material": kerb} for x in (6.0, 22.0)]
    return out + [{"name": "under_e", "min": [W, -4.0], "max": [W + 14.0, D + 4.0], "y": -0.07, "material": slabs}, {"name": "under_s", "min": [-18.0, D], "max": [W, D + 18.0], "y": -0.07, "material": clinker}]


def fronts(o):
    """The row down the east side: the ticket office, the diamond cutter's, the hotel, two houses, the caf\u00e9, the museum."""
    by = {round(f["z0"]): f for f in o["facades"]}
    tickets, stones, hotel, house1, cafe, house2, museum = (by[q] for q in (0, 10, 19, 34, 42, 50, 58))
    look = ((tickets, "dark_brick_wall", [0.62, 0.58, 0.55]), (stones, "medieval_red_brick", [0.52, 0.45, 0.42]), (hotel, "red_brick_03", [0.56, 0.5, 0.47]), (house1, "dark_brick_wall", [0.72, 0.66, 0.6]),
            (cafe, "medieval_red_brick", [0.5, 0.43, 0.4]), (house2, "red_brick_03", [0.5, 0.46, 0.44]))
    dark = dict(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False)
    for i, (f, brick, tint) in enumerate(look):
        f.update(brick=brick, tint=tint, lit=0.05)
        f["fine"] = {"arch": "segment" if i % 3 else "flat", "stone": i % 2 == 0, "pipe": ["r"], "drawn": 0.6, "broken": 0.24, "pipe_gone": 1 if i == 3 else None}
        if f.get("shop"):
            f["shop"].update(dark)
    tickets["shop"].update(awning=[[0.1, 0.04, 0.012], [0.1, 0.092, 0.075]], awning_fallen=1.1, frame=[0.014, 0.022, 0.05], smashed=[0])
    stones["shop"].update(smashed=[1, 3], frame=[0.02, 0.02, 0.024])
    hotel["shop"].update(glow=0.9, power=120.0, sign_strength=2.4, frame=[0.06, 0.04, 0.022])
    hotel["fine"].update(sheets=[{"u": 9.0, "v": 8.05, "text": "14 LEVEND|2e VERD."}], lit={"8": ["fireplace", 0.4], "9": ["small_empty_room_2", 0.35], "14": ["small_empty_room_2", 0.2]}, broken=0.12)
    cafe["shop"].update(glow=0.45, power=30.0, sign_strength=1.3, frame=[0.05, 0.018, 0.014], awning=[[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], awning_fallen=0.5)
    house1["fine"].update(ivy=[0.4, 3.0, 9.5])
    house2["fine"].update(sheets=[{"u": 3.6, "v": 7.4, "text": "WIJ ZIJN|GEZWOMMEN"}])
    museum["classic"] = {"fine": True, "height": 17.0, "name": "ALLARD PIERSON", "bays": 5, "ground": 5.0, "banners": [1, 3], "torn": 3, "hall": 0.36,
                         "lit": {"0": ["small_empty_room_2", 0.35], "6": ["small_empty_room_2", 0.45], "11": ["small_empty_room_2", 0.25]}}
    return [tickets, stones, hotel, house1, cafe, house2, museum]


def rokin_zuid(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/rokin_zuid.json \u2014 RoomSpec for Rokin (the city, district 3: Rokin): the south half of Rokin, the main road north to the Dam and Centraal: "
                  "the basin along its west side, a tour boat sunk at the quay with six caryatids standing on her deck, the Allard Pierson museum with its doors open and its plinths empty, a grand hotel. "
                  "Every business name is made up; the museum is the real one. Laid out by tools/citygen/rokin_zuid.py. Outdoor: no walls or roof of its own (street.py, city.py and museum.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    o["ground"], o["facades"] = ground(), fronts(o)
    o["tracks"] = [{"from": [14.0, D + 4.0], "to": [14.0, -4.0], "y": 0.0}]
    o["canals"][0].update(water=CANAL, far_lamp_power=0.0, lit=0.12, solid=True, fine=True, paint=0.0, shops=0.0, surface={"manor": "gracht", "lamps": [[-2.75, 57.0, 1.6, 2.0], [-2.75, 60.6, 1.8, 3.2], [-2.75, 64.4, 1.8, 3.4], [-2.9, 68.4, 1.5, 2.6]]})
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, D + 18.0]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, w, h=0.72: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    bike = lambda x, z, yaw, roll=0.0: loose("bike", [x, -0.02 + (0.05 if roll else 0), z], [1.8, 1.1, 0.5], yaw, **({"roll": roll} if roll else {}))
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    krat = lambda x, z, yaw, w, h, d, no, **k: {"type": "krat", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d], "no": no, **k}
    rail = lambda z0, z1: {"type": "railing", "pos": [0.25, 0.0, round((z0 + z1) / 2, 2)], "yaw": 90, "size": [round(z1 - z0, 2), 1.05, 0.1]}
    vrouw = lambda x, z, yaw, y=-1.28, **k: loose("hero", [x, y, z], [0.7, 2.3, 0.6], yaw, name="caryatid", **k)
    s["props"] = [
        # ── the boat that went down, and who's still standing on her ──
        {"type": "glass_boat", "pos": BOAT, "yaw": -90, "roll": 5, "pitch": -2.5, "size": [16.0, 2.6, 3.9], "name": "MINERVA", "line": "RONDVAART DE GULDEN BOCHT", "broken": [2, 3], "lamps": 26.0, "collide": False},
        vrouw(-2.0, 68.3, 86), vrouw(-3.5, 68.9, 102), vrouw(-2.5, 66.9, 92), vrouw(-3.9, 67.2, 70, roll=-13),
        {"type": "loopplank", "pos": [0.9, 0.05, 63.6], "yaw": 0, "to": [-3.4, -0.75, 63.9], "wide": 1.05, "size": [4.4, 0.4, 1.1], "collide": False},
        {"type": "mooring", "pos": [0.5, 0.75, 53.6], "to": [-1.4, -0.6, 54.8], "sag": 0.1, "collide": False},
        # ── moving day: from the steps to the gangway ──
        krat(20.9, 65.0, 78, 0.95, 1.0, 0.8, "APM 09019", holds="zuilkrater", wool=0.4, sit=0.36, lid=-1, seed=3), krat(21.2, 75.4, 96, 0.9, 1.5, 0.9, "APM 07701", open=False, seed=5), krat(20.1, 76.2, 84, 0.8, 1.1, 0.8, "APM 07702", open=False, seed=6),
        krat(19.7, 63.7, 60, 0.75, 1.25, 0.75, "APM 16290", holds="wachtamfoor", wool=0.36, sit=0.24, seed=8),
        {"type": "beeldkar", "pos": [16.4, 0.0, 78.2], "yaw": 214, "size": [2.5, 0.3, 1.2], "holds": "marble_lion", "scale": 1.35, "straps": [[-0.35, 0.74, 0.2], [0.35, 0.62, 0.2]], "seed": 2},
        {"type": "beeldkar", "pos": [8.7, 0.0, 61.9], "yaw": 158, "size": [2.0, 0.3, 0.8], "holds": "mummiekist_rood", "straps": [[-0.4, 0.42, 0.28]], "seed": 4},
        krat(5.4, 69.4, -52, 0.7, 1.2, 0.7, "APM 07955", holds="thoth_pillar", wool=0.5, sit=0.4, lid=1, seed=9), krat(2.3, 57.0, -94, 1.0, 0.8, 0.8, "APM 08801", open=False, seed=10), krat(3.9, 56.6, -86, 0.8, 1.35, 0.8, "APM 08802", open=False, seed=11),
        krat(22.2, 73.5, 88, 0.9, 0.9, 0.9, "APM 07703", open=False, seed=7), hek(19.0, 77.3, 86, 5.0), hek(23.2, 74.4, 3, 5.4), hek(21.5, 61.4, 89, 7.5), hek(23.9, 57.5, 2, 5.0), krat(22.1, 65.5, 84, 0.8, 0.8, 0.7, "APM 07704", open=False, seed=13), {"type": "evac_board", "pos": [9.2, 0.0, 73.2], "yaw": 6, "size": [2.0, 1.8, 0.8], "to": "CENTRAAL", "arrow": "up", "after": True},
        bags(21.4, 78.9, 4, 3.0), bags(2.6, 77.6, -4, 4.8, 0.72), hek(6.9, 76.4, 90, 7.5), bags(3.4, 71.2, 1, 6.6),      # (their fence, along the quay: nobody was to get near the gangway)
        # ── the gladiator: they meant to push him all the way ──
        {"type": "beeldkar", "pos": [13.2, 0.0, 52.0], "yaw": 100, "size": [2.1, 0.3, 1.15], "holds": "gladiator", "turn": 270, "straps": [[0.0, 1.25, 0.3]], "seed": 6},
        krat(15.2, 54.9, 24, 0.8, 0.7, 0.7, "APM 01884", holds="marble_prince", wool=0.42, sit=0.18, lid=1, seed=12), bike(7.4, 55.2, 84, 74),
        # ── the taxi, and the caf\u00e9's chairs ──
        hero("wreck_wagon", [16.0, -0.05, 43.6], -80, [4.2, 1.45, 1.8]), {"type": "taxilicht", "pos": [16.0, 1.4, 43.5], "yaw": -80, "size": [0.5, 0.18, 0.2], "collide": False}, *[loose("bulb", list(q), [0.13, 0.13, 0.13], color=XENON, strength=8.0) for q in HEADLAMPS],
        {"type": "jam", "pos": [24.0, 0.0, 47.6], "yaw": 84, "size": [3.4, 1.15, 2.4], "seed": 61, "chairs": 14, "tables": 3},
        # ── the hotel: they were told to wait for the army ──
        bags(25.2, HOTEL - 3.3, 90, 4.4), bags(25.2, HOTEL + 3.4, 90, 4.4),
        {"type": "lakentouw", "pos": [25.92, 0.0, 22.8], "yaw": -90, "size": [0.3, 9.2, 0.3], "high": 9.2, "foot": 0.7, "thick": 1.5, "collide": False},
        loose("koffers", [23.4, 0.0, 31.8], [4.0, 0.7, 1.3], 86, count=11, seed=6), loose("koffers", [20.7, 0.0, 28.8], [2.0, 0.7, 1.0], 12, count=4, seed=14), loose("koffers", [23.6, 0.0, 20.8], [2.6, 0.7, 1.1], 96, count=5, seed=8), loose("koffers", [16.4, 0.0, 37.6], [2.4, 0.7, 1.1], 24, count=5, seed=10),
        # ── the boat that never sailed, and the coffin that did ──
        {"type": "glass_boat", "pos": [-3.0, -0.98, 25.6], "yaw": 90, "roll": 1, "size": [16.0, 2.6, 3.9], "name": "JUNO", "line": "RONDVAART DE GULDEN BOCHT", "broken": [5], "seed": 9, "collide": False},
        {"type": "glass_boat", "pos": [BURNING[0], -1.02, BURNING[1]], "yaw": 78, "roll": -4, "size": [16.0, 2.6, 3.9], "name": "CERES", "line": "", "broken": list(range(10)), "lamps": 0.0, "color": [0.012, 0.011, 0.01], "seed": 12, "burning": True, "collide": False},      # the one that caught fire
        {"type": "mooring", "pos": [0.5, 0.75, 18.2], "to": [-1.5, 0.45, 19.2], "sag": 0.16, "collide": False}, {"type": "mooring", "pos": [0.5, 0.75, 33.4], "to": [-1.4, 0.2, 32.4], "sag": 0.14, "collide": False},
        loose("hero", [-1.6, CANAL - 0.23, 43.0], [1.92, 0.56, 0.53], 62, name="mummiekist", roll=5, pitch=-3),
        {"type": "pier", "pos": [0.0, 0.0, 15.0], "yaw": 90, "size": [5.0, 0.4, 2.2], "sign": "RONDVAARTEN", "collide": False},
        # ── the north end: a line that was meant to hold ──
        hek(9.6, 5.0, 3, 7.5, down=[1]), hek(22.1, 4.2, 88, 7.5), hek(24.2, 8.4, 4, 5.0, down=[1]), bags(3.4, 4.6, 0, 4.6), hero("light_tower_site", [23.4, 0.0, 2.4], 215, [1.6, 5.0, 1.6]), *[loose("bulb", [round(23.15 + 0.34 * k, 2), 4.72, round(2.75 + 0.2 * k, 2)], [0.24, 0.2, 0.24], color=COLD, strength=55.0) for k in (-1, 0, 1)],
        bike(15.4, 17.4, 58, 78), hero("wreck_blue", [9.2, -0.05, 14.8], 68, [3.75, 1.5, 1.75]), {"type": "rubble", "pos": [24.0, 0, 11.6], "yaw": 88, "size": [7.0, 0.8, 3.6], "seed": 37, "beams": 6}, {"type": "jam", "pos": [2.5, 0.0, 11.6], "yaw": 8, "size": [3.2, 1.15, 2.8], "seed": 67, "chairs": 13, "tables": 3}, bike(4.9, 9.4, 82), bike(4.8, 14.2, 96), hek(2.7, 9.0, 3, 5.0), bags(2.8, 9.6, 2, 4.8),
        {"type": "bank", "pos": [4.6, 0.0, 44.6], "yaw": -90, "size": [1.8, 0.85, 0.5]}, {"type": "bank", "pos": [4.6, 0.0, 49.6], "yaw": -90, "size": [1.8, 0.85, 0.5]},
        *({"type": "elm", "pos": [4.6, 0.0, z], "size": [0.5, 12.5, 0.5], "seed": n, "depth": 6} for z, n in ((55.0, 41), (36.6, 42), (21.0, 43))),
        rail(0.0, GAP[0]), rail(GAP[1], D),
    ]
    s["props"] += [{"type": "collider", "pos": [24.4, 0.0, MUSEUM + q * 2.85], "yaw": 0, "size": [3.1, 1.4, 0.7]} for q in (-1, 1)] + [{"type": "collider", "pos": [25.3, 0.0, MUSEUM], "yaw": 0, "size": [1.5, 1.4, 6.4]}, {"type": "collider", "pos": [0.2, 0.0, sum(GAP) / 2], "yaw": 90, "size": [GAP[1] - GAP[0], 1.4, 0.3]}]
    s["props"] += [drift(8.4, 68.4, 5.0, 3.2, 72, 12), drift(18.6, 69.6, 4.6, 3.0, 73, -9), drift(17.4, 57.0, 5.0, 3.2, 75, 8), drift(9.4, 48.6, 5.0, 3.0, 76), drift(14.6, 43.0, 5.2, 3.2, 77, -12),
                   drift(21.6, 37.0, 4.4, 3.0, 78), drift(10.4, 36.4, 5.0, 3.0, 79, 10), drift(20.6, 27.4, 4.6, 3.0, 80), drift(14.6, 20.0, 5.0, 3.0, 82), drift(15.0, 11.4, 5.0, 3.0, 83, 14), drift(8.0, 2.6, 4.6, 2.6, 84), drift(7.0, 71.0, 6.4, 5.0, 85, -20), drift(6.6, 64.6, 5.6, 4.0, 86, 14), drift(7.0, 45.4, 6.2, 4.6, 87, -8), drift(7.6, 54.4, 6.0, 4.2, 89, 10),
                   drift(8.4, 33.0, 6.2, 4.6, 90, -14), drift(4.2, 27.4, 5.0, 4.4, 91), drift(12.6, 24.6, 6.4, 4.4, 93)]
    s["props"] += [{"type": "bollard", "pos": [6.0, 0.0, z], "size": [0.2, 0.9, 0.2]} for z in (77.0, 74.6, 72.2, 56.6, 54.2, 46.6, 34.0, 31.6, 20.4, 18.0, 8.2)]
    o["lamps"], o["lamp_power"] = [[1.5, 16.2], [1.5, 40.6], [1.5, 54.6], [1.5, 79.0], [23.2, 12.2], [23.2, 54.0]], 150.0

    fx, fz = BURNING
    s["lights"] = [
        # The gladiator's: the taxi's headlamps, hard, straight at his back.
        light("spot", list(HEADLAMPS[0]), XENON, 8000, 5.0, 24.0, look_at=[12.2, 1.3, 55.0], spot_angle=44, blend=0.6, radius=0.04, shadow=3.0, unseen=True),
        # The hotel's: a tour boat burning across the water. Its light comes over low and aslant, so the elm on the quay lies across the front, branch by branch.
        light("spot", [fx + 1.4, 2.6, fz - 6.8], FIRELIGHT, 64000, 4.0, 46.0, look_at=[W, 6.4, HOTEL + 0.3], spot_angle=42, blend=0.6, radius=0.09, flicker=True, unseen=True, spare=["air"]),
        # The north end's: the army's lamps.
        light("spot", [23.0, 4.7, 3.0], COLD, 4200, 4.0, 30.0, look_at=[13.0, 0.0, 15.0], spot_angle=60, blend=0.6, radius=0.06, shadow=3.0, unseen=True),
        # The south end's: the museum's own, out of its open doors and down the steps.
        light("spot", [25.2, 2.5, MUSEUM], WARM, 6000, 3.4, 26.0, look_at=[6.0, 0.2, MUSEUM - 1.4], spot_angle=44, blend=0.5, radius=0.07, shadow=3.0, unseen=True),      # one long shaft of it over the road, to the gangway
        light("area", [25.0, 2.6, MUSEUM], WARM, 420, 0.0, 13.0, look_at=[14.0, 0.0, MUSEUM - 1.0], size=2.2, unseen=True),
        light("spot", list(HEADLAMPS[1]), XENON, 1300, 0.0, 24.0, look_at=[19.4, 0.9, 58.0], spot_angle=44, blend=0.6, radius=0.04, unseen=True),
    ]
    for z, power in ((60.2, 2600), (64.2, 3000), (73.8, 2800)):                                                                   # its floodlights, at the columns' feet; the fourth was knocked over (below)
        s["lights"].append(light("spot", [21.9, 0.3, z], WARM, power, 0.7, 18.0, look_at=[25.7, 9.6, z + (0.3 if z < 69 else -0.3)], spot_angle=66, blend=0.8, radius=0.06, unseen=True))
    s["lights"] += [
        light("spot", [-0.7, -0.3, 70.4], GREEN, 240, 0.0, 9.0, look_at=[-3.0, 1.3, 67.9], spot_angle=78, radius=0.05, unseen=True, water={"scale": 9.0, "depth": 0.5}),      # the drowned boat's lamps, up through the water at the women
        light("spot", [-5.4, -0.3, 66.2], GREEN, 150, 0.0, 9.0, look_at=[-2.9, 1.2, 68.0], spot_angle=84, radius=0.05, unseen=True, water={"scale": 9.0, "depth": 0.5, "seed": 2.0}),
        light("spot", [18.3, 0.24, 80.6], WARM, 420, 0.0, 8.0, look_at=[16.3, 1.0, 78.2], spot_angle=60, blend=0.5, radius=0.05, unseen=True),                          # on its side in the road, at the lion's flank
        light("area", [-2.6, 0.5, 66.0], GREEN, 0, 1.8, 12.0, look_at=[5.0, 1.0, 62.0], size=5.0),
        light("spot", [1.5, 4.6, 40.6], WARM, 1500, 0.0, 12.0, look_at=[-1.6, -0.3, 43.0], spot_angle=32, blend=0.6, radius=0.05, unseen=True),       # the quay lamp, on the painted face
        light("spot", [1.6, 4.3, 40.7], WARM, 1100, 0.0, 9.0, look_at=[3.0, 0.0, 43.4], spot_angle=128, blend=1.0, radius=0.12, unseen=True, spare=["air"]),      # and what it lays on the stones he leans over from
        light("point", [fx, 1.9, fz - 1.0], FIRELIGHT, 4200, 2.6, 40.0, radius=0.8, unseen=True),                                                # the fire on its own boat and the water round it
        light("spot", [9.6, 0.4, 76.2], WARM, 160, 0.0, 6.0, look_at=[9.2, 1.2, 73.2], spot_angle=60, radius=0.05, unseen=True),
        light("area", [24.6, 2.6, HOTEL], LAMP, 300, 2.2, 11.0, look_at=[16.0, 0.4, HOTEL], size=3.2),                                           # the hotel's lobby
        light("area", [25.4, 1.9, 46.0], LAMP, 110, 1.0, 8.0, look_at=[19.0, 0.5, 46.0], size=2.6),                                             # the caf\u00e9
        light("area", [-1.2, 1.2, 25.6], LAMP, 60, 0.9, 8.0, look_at=[4.0, 0.4, 25.6], size=5.0),                                                 # the boat that floats, every table lit
    ]
    # What a film crew would do: a soft light on him from over each lens, which the set never sees and no other view gets.
    for shot, x, z, tx, tz, power in (("a", 12.0, 82.0, 13.0, 72.0, 460.0), ("b", 4.0, 74.0, 14.0, 66.0, 460.0), ("c", 8.0, 73.0, 5.0, 62.0, 420.0), ("d", 11.0, 64.0, 15.0, 54.0, 440.0), ("k", 10.6, 57.6, 13.6, 50.6, 260.0), ("e", 10.4, 52.0, 17.0, 42.0, 420.0),
                                      ("g", 7.0, 55.0, 4.4, 45.0, 440.0), ("j", 4.0, 46.4, 2.6, 40.0, 200.0), ("f", 12.0, 40.0, 18.0, 28.0, 440.0), ("i", 7.4, 37.0, 4.0, 25.0, 420.0), ("n", 15.6, 29.0, 15.4, 17.0, 440.0), ("h", 14.0, 20.0, 13.0, 7.0, 440.0)):
        s["lights"].append(dict(light("area", [x, 4.6, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 9, "glow": [[256, 1.0], [318, 0.4]], "moon": [290, 0.42], "light": 0.38}}      # (the north half's sky)
    s["render"] = {"exposure": 0.95, "reach": 64.0, "beyond": 0.35, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 22.0, "depth": 190.0, "strength": 0.34}},
                   "air": 0.0026, "air_box": [[-15.5, -0.3, -6.0], [25.7, 10.0, 90.0]]}
    s["fx"] = [{"kind": "fire", "pos": [BURNING[0], 0.7, BURNING[1] + q], "size": z, "seed": n} for n, (q, z) in enumerate(((-4.6, 1.5), (-1.6, 2.5), (1.8, 2.0), (4.6, 1.3)))] + [
               {"kind": "smoke", "pos": [BURNING[0], 3.0, BURNING[1]], "size": 3.4, "seed": 9}, {"kind": "flicker", "pos": [16.0, 1.55, 43.5], "radius": 3.0, "amount": 0.3, "seed": 3}]

    zoned = lambda i, pos, look, fov, lo, hi, pr=1, **k: {"id": i, "pos": pos, "look_at": look, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False, **k}
    s["shots"] = [
        zoned("a", [9.6, 1.35, 85.0], [16.3, 3.2, 66.0], 46, [0.0, 69.0], [W, D]),                       # in: a lion on a trolley, black against the museum's lit doors
        zoned("b", [-5.4, 1.2, 74.2], [6.6, 2.7, 62.0], 46, [8.0, 61.0], [W, 70.5], least=0.1),            # from the water: him between the stone women and the way they came
        zoned("c", [7.8, 1.45, 73.0], [-0.6, 0.6, 60.6], 46, [0.0, 50.4], [8.4, 71.4]),                  # the quay: her roof, her lamps, who's still aboard
        zoned("d", [10.4, 1.35, 66.6], [18.6, 2.1, 46.2], 46, [7.8, 46.4], [W, 61.6]),                   # up the street past a painted coffin, a figure in a car's lamps
        zoned("k", [10.5, 1.0, 58.6], [14.4, 1.9, 48.6], 46, [8.2, 46.8], [18.6, 54.2], 2),               # the gladiator
        zoned("e", [9.7, 1.4, 54.6], [17.1, 2.3, 42.2], 46, [8.8, 34.6], [W, 47.6]),                    # past his shoulder: the taxi, the caf\u00e9
        zoned("f", [11.1, 1.4, 42.7], [18.6, 4.2, 25.0], 46, [8.9, 19.6], [W, 35.8]),                   # the hotel, the trees across it, the sheets down its front
        zoned("g", [6.5, 1.4, 54.2], [-0.6, 0.6, 37.2], 46, [0.0, 34.4], [8.8, 50.6]),                  # the coffin, face up, and the fire it came past
        zoned("j", [3.3, 2.7, 48.4], [-0.7, -0.4, 40.4], 46, [0.0, 37.0], [4.6, 44.4], 2),                # leaning over it
        zoned("i", [7.6, 1.45, 38.8], [0.9, 0.9, 23.4], 46, [0.0, 10.4], [9.4, 34.4]),                 # the boat that never sailed, every table lit
        zoned("n", [20.6, 1.3, 33.2], [17.4, 2.3, 13.0], 46, [8.0, 9.6], [W, 21.0]),                     # on: the car in the road, the army's lamps
        zoned("h", [13.6, 1.45, 22.4], [12.0, 2.3, 0.0], 46, [0.0, 0.0], [W, 10.4]),                      # out: north, into them
    ]
    interactable(s, "museum", pos=[22.4, 1.0, MUSEUM], radius=2.0, text="The Allard Pierson. They carried out seven thousand years in one night, the gods first. The plinths are still lit. Every label is still there.")
    interactable(s, "boats", pos=[1.3, 1.0, 63.6], radius=1.7, text="The Minerva, a tour boat. Six stone women aboard and she went down at her rope. The lamps are on under the water. Four of the women are still standing.")
    interactable(s, "taxi", pos=[17.9, 1.0, 43.8], radius=1.5, text="The meter's still running. 214 euro. The keys are in it. The back seat is soaked, and there's a hotel key on it: 2e verdieping.")
    interactable(s, "ammo_taxi", pos=[18.2, 0.06, 45.6])
    interactable(s, "evac_board", pos=[9.4, 1.0, 74.8], radius=1.5)
    if not any(i["id"] == "gladiator" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "gladiator", "kind": "examine", "pos": [12.4, 1.0, 54.2], "radius": 1.8,
             "text": "A fighter, strapped to a trolley. The label says marble, first century BC. In the taxi's lights you'd have sworn he moved."},
            {"id": "mummiekist", "kind": "examine", "pos": [1.2, 1.0, 42.6], "radius": 1.7,
             "text": "A coffin, afloat, face up. Ankh-Khonsu, doorkeeper of the temple of Amun. It rides low, as if there were somebody in it. There isn't supposed to be."},
            {"id": "hotel_lakens", "kind": "examine", "pos": [24.4, 1.0, 22.4], "radius": 1.3,
             "text": "Sheets, knotted together, down from the second floor. They stop a metre short. The last one is torn, not cut."}]
    for i, p in (("bij_de_boten", [4.2, 0.0, 27.0]), ("bij_de_tram", [16.8, 0.0, 57.0])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = p
                e.pop("pos0", None)
    s["dead"] = [{"pos": [18.0, -0.012, 28.2], "yaw": 250, "variant": 2, "prone": True, "blood": 0.5}, {"pos": [25.55, -0.012, 41.4], "yaw": -90.0, "variant": 0, "prone": False, "sitting": True, "blood": 0.35},
                 {"pos": [10.8, -0.012, 58.0], "yaw": 160, "variant": 1, "prone": True, "blood": 0.4}]
    return s


house.MAKERS["rokin_zuid"] = rokin_zuid

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["rokin_zuid"])
