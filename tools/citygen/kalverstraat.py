# damned_waters/tools/citygen/kalverstraat.py
"""Purpose: the Kalverstraat, laid out and dressed to docs/art_direction.md. The street organ floated off its pitch, came down the busiest
shopping street in the country with its lamps on and stuck fast across it; its music, a book of punched card, trails out of it down the water.
Before it the jeweller's, put in; after it the gun shop, emptied; a van that tried to drive out; the druggist's cross; and at the end the
Singel, with the flower stalls still lit. Reads the room's file for its story (ids, texts, items, who's in it), replaces its set, and writes
it to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/kalverstraat.py

The way through: in from the Dam (north), down past the organ by its west end, out by the alley at the bottom left. Every camera looks
south, so left (the east side) and right never swap.

ELI5: a parade that got stuck, and everybody went home but the band.
"""
from __future__ import annotations

import sys

import canal_house as house
import catastrophe
from canal_house import interactable, light, loose, ph
from thorbeckeplein import WATER, hero

W, D = 8.0, 139.4
COLD, MOON, WARM, BULB = [0.74, 0.88, 1.0], [0.62, 0.76, 1.0], [1.0, 0.7, 0.4], [1.0, 0.68, 0.34]
GREEN, ALARM, XENON = [0.12, 1.0, 0.36], [1.0, 0.46, 0.06], [0.88, 0.95, 1.0]
ORGAN = (4.75, 50.6)                     # where it stuck (x, z): its west end leaves a gap, its east end is against the shop
VAN = (5.2, 90.6)
JEWELLER, GUNS, DRUGGIST = 32.67, 67.05, 102.18      # the doors he can go in by (z)


def ground():
    """Klinkers from front to front, a gutter of granite down either side: there's no pavement, it's all for walking."""
    clinker = {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}
    slabs = {"ph": "square_concrete_pavers", "tint": [0.34, 0.33, 0.325], "wet": 0.95, "puddles": 0.0}
    kerb = {"ph": "large_sandstone_blocks", "tint": [0.15, 0.15, 0.155], "scale": 1.0, "wet": 0.9}
    out = [{"name": n, "min": a, "max": b, "y": -0.012, "swell": q, "material": m} for n, a, b, m, q in (("side_w", [0.0, -0.31], [1.5, D + 0.3], slabs, 0.02), ("street", [1.5, -0.31], [6.5, D + 0.3], clinker, 0.028), ("side_e", [6.5, -0.31], [W, D + 0.3], slabs, 0.02))]
    out += [{"name": "gutter", "min": [x - 0.11, -0.31], "max": [x + 0.11, D + 0.3], "y": -0.008, "material": kerb} for x in (1.5, 6.5)]
    return out + [{"name": "under_e", "min": [W, -2.0], "max": [W + 12.0, D], "y": -0.07, "material": slabs}, {"name": "under_w", "min": [-12.0, -2.0], "max": [0.0, D], "y": -0.07, "material": slabs}]


def fronts(o):
    """Thirty-four shops. Most have their shutters down or their glass in; the few still lit are the ones a picture needs."""
    by = {(f["facing"], round(f["z0"])): f for f in o["facades"]}
    west, east = (lambda q, side=side: by[(side, q)] for side in ("east", "west"))          # (as he walks south: west on his right)
    red, green, blue, ochre = [[0.1, 0.02, 0.016], [0.105, 0.094, 0.072]], [[0.014, 0.036, 0.022], [0.095, 0.088, 0.058]], [[0.014, 0.022, 0.05], [0.1, 0.092, 0.075]], [[0.1, 0.05, 0.012], [0.1, 0.092, 0.075]]
    bricks = [("dark_brick_wall", [0.62, 0.58, 0.55]), ("medieval_red_brick", [0.52, 0.45, 0.42]), ("red_brick_03", [0.54, 0.49, 0.46]), ("dark_brick_wall", [0.72, 0.66, 0.6]), ("medieval_red_brick", [0.46, 0.4, 0.38])]
    for i, f in enumerate(o["facades"]):
        brick, tint = bricks[(i * 3 + (f["facing"] == "west")) % 5]
        f.update(brick=brick, tint=tint, lit=0.05, lean=0.0 if f["shop"].get("enter") else round(0.25 + 0.12 * (i % 3), 2))
        f.pop("paint", None)
        c = f["shop"].get("frame", [0.02, 0.03, 0.03])
        f["shop"].update(glow=0.0, power=0.0, sign_strength=0.05, neon=False, window_neon=False, frame=[round(min(q, 0.04 + 0.06 * q), 4) if max(c) > 0.12 else q for q in c])
        for q in ("shutter", "tag", "smashed", "awning", "awning_fallen"):
            f["shop"].pop(q, None)
        f["fine"] = {"arch": "segment" if i % 3 else "flat", "stone": i % 3 == 0, "pipe": ["r"], "drawn": 0.6, "broken": 0.2, "pipe_gone": 1 if i % 6 == 1 else None}
    west(0)["shop"]["name"], west(0)["shop"]["blade"] = "MODEHUIS KADE", "KADE"
    for f, fell, cloth in ((west(8), 0.9, blue), (west(34), 0.4, ochre), (west(70), 1.2, red), (west(85), 0.3, green), (west(124), 0.8, red), (east(7), 1.1, green), (east(39), 0.5, red), (east(63), 0.4, green), (east(79), 0.9, ochre), (east(107), 1.0, blue), (east(124), 0.4, green)):
        f["shop"].update(awning=cloth, awning_fallen=fell)
    for f, how, words in ((west(0), 0.62, ""), (west(24), 1.0, "GESLOTEN"), (west(43), 1.0, ""), (west(78), 1.0, "NAAR CENTRAAL"), (west(105), 1.0, ""), (west(133), 0.7, ""), (east(0), 1.0, ""), (east(23), 1.0, "WATER"), (east(55), 1.0, ""), (east(71), 0.55, ""),
                          (east(88), 1.0, "TE LAAT"), (east(97), 1.0, ""), (east(115), 1.0, "HOGEROP"), (east(133), 1.0, "")):
        f["shop"].update(shutter=how)
    for f, gone in ((east(7), [0, 1]), (east(14), [1]), (west(17), [2]), (west(34), [0]), (west(52), [1]), (east(47), [0, 2]), (west(85), [2]), (west(114), [0]), (east(107), [1])):
        f["shop"]["smashed"] = gone
    east(30)["shop"].update(glow=0.5, power=40.0, sign_strength=1.6, smashed=[0, 2], frame=[0.03, 0.028, 0.026])
    west(60)["shop"].update(glow=0.45, power=36.0, sign_strength=1.3, smashed=[2], frame=[0.016, 0.03, 0.022])
    west(70)["shop"].update(glow=0.5, power=30.0, sign_strength=1.2)
    west(96)["shop"].update(glow=0.4, power=34.0, sign_strength=1.4, cross=True, frame=[0.012, 0.05, 0.03])
    west(124)["shop"].update(glow=0.55, power=36.0, sign_strength=1.4)
    west(8)["fine"].update(sheets=[{"u": 4.4, "v": 7.4, "text": "WIJ ZIJN|OP HET DAK"}])
    east(63)["fine"].update(ivy=[0.3, 2.8, 9.5])
    west(105)["fine"].update(lit={"4": ["fireplace", 0.35]})
    east(39)["fine"].update(lit={"5": ["warm_bar", 0.35]}, sheets=[{"u": 3.4, "v": 7.3, "text": "HOOR JE HET|OOK?"}])
    for f in (west(124), west(133)):          # (the end of the row: the flower market sees round it, so walls go up under the roofs)
        f["sides"] = True
    return o["facades"]


def kalverstraat(s):
    o = s["outdoor"]
    s["_file"] = ("damned_waters/game/data/rooms/kalverstraat.json \u2014 RoomSpec for Kalverstraat (the city, district 5: the Kalverstraat): the city's busiest shopping street, from the Dam south to the Singel: a street organ stuck across it "
                  "with its lamps still burning and its music trailing away on the water, a jeweller's put in by looters, a gun shop, a chemist's; the alley through to Muntplein near its end. Every business name is made up. "
                  "Laid out by tools/citygen/kalverstraat.py. Outdoor: no walls or roof of its own (street.py and city.py build it).")
    s["lighting"] = "physical"
    o["tide"], s["flood"], o["ruin"] = house.FLOOD, house.FLOOD, 0.4
    o["ground"], o["facades"] = ground(), fronts(o)
    s["manor"] = {"water": WATER, "water_box": [[0.0, 0.0], [W, D]], "film": {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018}}

    hek = lambda x, z, yaw=0, w=2.5, **k: {"type": "hek", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, 1.1, 0.5], **k}
    bags = lambda x, z, yaw, w, h=0.72: {"type": "sandbags", "pos": [x, 0, z], "yaw": yaw, "size": [w, h, 0.45]}
    bike = lambda x, z, yaw, roll=0.0: loose("bike", [x, -0.02 + (0.05 if roll else 0), z], [1.8, 1.1, 0.5], yaw, **({"roll": roll} if roll else {}))
    drift = lambda x, z, w, d, seed, yaw=0: loose("flotsam", [x, WATER, z], [w, 0, d], yaw, seed=seed)
    jam = lambda x, z, yaw, w, d, seed, chairs, tables=2, h=1.1: {"type": "jam", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d], "seed": seed, "chairs": chairs, "tables": tables}
    pop = lambda x, z, who, yaw, **k: {"type": "hero", "name": f"pop_{who}", "pos": [x, k.pop("y", 0.0), z], "yaw": yaw, "collide": False, **k}
    s["props"] = [
        # ── in from the Dam: the sales came out through the glass ──
        jam(1.5, 9.2, 80, 3.0, 1.9, 41, 9), bike(7.0, 4.4, 86), bike(7.1, 5.6, 80, 74), loose("koffers", [5.9, 0.0, 12.4], [2.6, 0.7, 1.2], 70, count=6, seed=6), loose("boeken", [6.4, WATER, 10.8], [2.6, 0.0, 4.4], 6, count=46, seed=2),
        pop(1.2, 13.6, "v1", 96, y=0.16, roll=88), pop(2.3, 14.4, "m4", 40, y=0.16, roll=88),
        # ── the jeweller's ──
        {"type": "licensed", "model": "moped", "pos": [3.4, 0.0, 26.8], "yaw": 64, "size": [1.8, 1.1, 0.7]}, loose("broken_glass", [6.9, 0.0, 34.0], [2.2, 0.02, 5.0], 0, seed=5), loose("broken_glass", [7.0, 0.0, 32.0], [1.8, 0.02, 2.6], 0, seed=6), hek(2.0, 22.6, 84, 5.0, down=[1]), bags(1.0, 29.6, 86, 2.6),
        # ── the organ ──
        {"type": "draaiorgel", "pos": [ORGAN[0], -0.04, ORGAN[1]], "yaw": 164, "size": [3.5, 3.0, 1.25], "name": "DE WATERLELIE", "list": 3, "nod": -2, "seed": 12},
        loose("orgelboek", [0.0, 0.0, 0.0], [0.1, 0.1, 0.1], 0, **{"from": [3.0, 1.15, 51.4], "y": 0.035, "path": [[2.5, 52.4], [2.0, 54.0], [2.9, 56.0], [4.4, 57.4], [4.8, 59.6], [3.8, 61.8], [2.9, 64.0], [3.3, 66.6]]}),
        jam(6.9, 52.6, 78, 3.4, 2.0, 43, 12, 3, 1.35), jam(4.6, 52.7, 8, 2.8, 1.5, 47, 9, 2, 1.0), jam(6.9, 48.5, 60, 2.0, 1.4, 44, 6, 1), bike(5.4, 48.7, 12, 78), loose("koffers", [6.7, 0.0, 44.6], [2.0, 0.7, 1.1], 80, count=4, seed=9),
        ph("wheelchair_01", [2.0, 0.0, 44.4], 150, size=[0.7, 0.9, 1.0]),
        # ── the gun shop ──
        hek(4.9, 72.6, 10, 5.0, down=[0]), bags(1.0, 71.4, 84, 3.0, 0.9), ph("wooden_crate_01", [1.2, 0.0, 63.8], 24, size=[0.9, 0.5, 0.6]), ph("ammo_box", [1.9, 0.0, 65.2], 60), loose("broken_glass", [1.0, 0.0, 65.0], [1.8, 0.02, 3.0], 0, seed=8),
        jam(6.8, 66.4, 86, 3.2, 1.8, 51, 10), jam(1.4, 76.6, 88, 3.4, 1.9, 52, 11, 3),
        # ── the van that tried ──
        {"type": "licensed", "model": "van_sprinter", "pos": [VAN[0], -0.05, VAN[1]], "yaw": 78, "size": [5.9, 2.5, 2.0], "color": [0.42, 0.44, 0.44]}, loose("bulb", [5.16, 0.82, 87.24], [0.17, 0.13, 0.17], color=XENON, strength=26.0), loose("bulb", [6.59, 0.82, 87.54], [0.17, 0.13, 0.17], color=XENON, strength=26.0),
        pop(1.0, 84.0, "v4", 84), pop(1.5, 84.8, "m6", 110), loose("koffers", [2.4, 0.0, 92.6], [2.2, 0.7, 1.2], 20, count=5, seed=14), ph("cardboard_box_01", [2.0, 0.0, 88.2], 30), ph("cardboard_box_01", [2.6, 0.0, 87.6], 75),
        # ── the druggist's ──
        hek(6.6, 103.6, 86, 5.0), bags(1.0, 98.6, 88, 2.4, 0.9), bags(1.0, 105.4, 92, 2.6, 0.9), loose("koffers", [6.4, 0.0, 99.4], [1.8, 0.7, 1.0], 86, count=4, seed=22), ph("medical_box", [2.0, 0.0, 100.6], 20), bike(7.1, 108.8, 88), bike(7.0, 110.2, 82, 76),
        # ── down to the Singel ──
        jam(6.7, 117.4, 88, 3.4, 1.9, 61, 11, 3), jam(1.3, 121.8, 92, 2.8, 1.7, 62, 8), bike(1.1, 113.2, 86), bike(1.2, 114.6, 92, 80), hek(3.2, 129.4, 6, 5.0, down=[1]), bags(6.8, 128.6, 2, 2.2), {"type": "evac_board", "pos": [1.6, 0.0, 132.4], "yaw": 150, "size": [2.0, 1.8, 0.8], "to": "CENTRAAL", "arrow": "up", "after": True},
        bags(3.0, 138.5, 1, 5.0), {"type": "railing", "pos": [4.0, 0.0, 139.2], "yaw": 0, "size": [8.0, 1.05, 0.1]}, loose("koffers", [2.0, 0.0, 136.4], [2.2, 0.7, 1.2], 12, count=5, seed=17), {"type": "bank", "pos": [0.7, 0.0, 135.0], "yaw": 90, "size": [1.8, 0.85, 0.5]},
    ]
    s["props"] += [drift(x, z, 4.4, 3.4, 20 + i, yaw) for i, (x, z, yaw) in enumerate(((4.6, 5.0, 8), (3.4, 17.0, -10), (4.6, 24.0, 6), (4.0, 33.6, 12), (3.4, 41.0, -8), (4.6, 46.6, 4), (4.6, 58.0, 10), (5.0, 64.0, -6), (4.0, 74.4, 8), (3.4, 82.4, -8), (2.6, 90.0, 10),
                                                                                       (4.2, 98.0, 0), (4.4, 106.6, 9), (3.6, 115.6, -7), (4.6, 124.4, 6), (4.6, 133.6, -8)))]
    west = lambda z, text, w, h, y=0.9, seed=1, color=(0.9, 0.88, 0.84): catastrophe.spray(0.0, y, z, 90, w, h, text, color=color, seed=seed, out=0.125)       # (on a roller shutter: rolluik.FACE)
    east = lambda z, text, w, h, y=0.9, seed=1, color=(0.9, 0.88, 0.84): catastrophe.spray(W, y, z, -90, w, h, text, color=color, seed=seed, out=0.125)
    s["props"] += [west(27.4, "GESLOTEN", 2.6, 0.7, seed=11), east(26.4, "WATER", 2.0, 0.8, seed=12, color=(0.3, 0.55, 0.8)), west(80.4, "NAAR\nCENTRAAL", 2.6, 1.3, 0.7, 13), east(91.2, "TE LAAT", 2.6, 0.9, 0.9, 14, (0.75, 0.06, 0.04)), east(118.2, "HOGEROP", 2.8, 0.9, 0.9, 15)]
    garland = lambda z, sag=0.7: {"type": "garland", "pos": [4.0, 0.0, z], "yaw": 0, "size": [8.0, 6.6, 0.1], "collide": False, "color": [1.0, 0.72, 0.4], "sag": sag}
    s["props"] += [garland(z) for z in (19.0, 40.0, 61.0, 80.0, 96.0, 112.0, 127.0)]                # what still hangs: the power's on
    s["props"] += [{"type": "snoer_af", "pos": [0.0, 0.0, 0.0], "path": [[0.3, 6.4, 28.0], [2.4, 2.0, 28.6], [3.6, 0.06, 29.4], [4.8, 0.05, 30.6], [5.0, 0.05, 32.0]], "seed": 3, "collide": False}, {"type": "snoer_af", "pos": [0.0, 0.0, 0.0], "path": [[7.7, 6.4, 72.0], [6.2, 2.4, 73.0], [5.0, 0.06, 74.2], [3.6, 0.05, 75.0], [2.6, 0.05, 76.6]], "seed": 4, "collide": False}]
    o["lamps"], o["lamp_power"] = [[0.6, 21.0], [7.4, 56.4], [0.6, 93.4], [7.4, 121.4]], 130.0

    s["lights"] = [
        # The organ's own: its lamps, and what they lay on the water before it.
        light("spot", [4.5, 2.7, 48.7], BULB, 1500, 4.6, 20.0, look_at=[3.6, 0.0, 41.0], spot_angle=120, blend=0.8, radius=0.1, shadow=3.0, unseen=True),
        # Behind everything: the army's lamp on the far quay of the Singel, straight up the street into the lens. The fronts, the wires and whoever stands there are cut out of it.
        light("spot", [5.4, 6.4, 158.0], COLD, 90000, 4.0, 90.0, look_at=[3.4, 1.6, 118.0], spot_angle=20, blend=0.5, radius=0.1, stand_in=[5.2, 5.0, 141.0], shadow=6.0, unseen=True),
        # The van's lamps, up the street at whoever comes.
        light("spot", [5.13, 0.9, 87.0], XENON, 2600, 4.0, 24.0, look_at=[3.3, 0.4, 74.0], spot_angle=46, blend=0.5, radius=0.05, shadow=3.0, unseen=True),
        light("spot", [6.56, 0.9, 87.3], XENON, 2600, 0.0, 24.0, look_at=[4.4, 0.4, 74.0], spot_angle=46, blend=0.5, radius=0.05, unseen=True),
        # The jeweller's alarm: a lamp going round over the door.
        light("spot", [7.4, 3.3, JEWELLER - 0.6], ALARM, 520, 2.4, 12.0, look_at=[3.4, 0.0, 27.0], spot_angle=110, blend=0.7, radius=0.05, unseen=True),
        light("spot", [0.7, 3.5, DRUGGIST - 1.6], GREEN, 420, 2.2, 11.0, look_at=[4.4, 0.0, 97.6], spot_angle=130, blend=0.7, radius=0.08, unseen=True),                 # the druggist's cross
        light("spot", [0.35, 2.3, GUNS + 0.6], WARM, 420, 2.0, 10.0, look_at=[4.4, 0.0, 64.6], spot_angle=100, blend=0.6, radius=0.06, unseen=True),                     # the gun shop, open
    ]
    for z, x, tx, power in ((1.5, 0.8, 7.8, 2000), (13.0, 7.4, 0.2, 2600), (39.0, 0.8, 7.8, 2300), (70.5, 7.2, 0.2, 2600), (104.0, 0.9, 7.8, 2300), (124.0, 7.2, 0.2, 2300)):      # the moon, through gaps in the roofs: raking one side at a time, always toward the lens
        s["lights"].append(light("spot", [x, 13.5, z + 9.0], MOON, power * 9, 1.4, 34.0, look_at=[tx, 3.0, z], spot_angle=52, blend=0.5, radius=0.1, unseen=True))

    # What a film crew would do: a soft light on him from over each lens, which the set never sees and no other view gets.
    for shot, x, z, tx, tz, power in (("a", 5.0, -3.6, 4.0, 8.0, 460.0), ("b", 3.0, 13.6, 4.4, 24.0, 340.0), ("c", 5.0, 28.6, 3.8, 40.0, 340.0), ("d", 1.6, 49.0, 3.2, 58.0, 300.0), ("e", 5.6, 59.0, 3.2, 70.0, 340.0), ("f", 4.0, 74.4, 3.6, 84.0, 340.0),
                                      ("g", 5.4, 92.6, 3.6, 102.0, 340.0), ("h", 3.4, 109.0, 4.4, 118.0, 340.0), ("i", 2.6, 121.6, 4.4, 132.0, 340.0)):
        s["lights"].append(dict(light("area", [x, 4.4, z], [0.8, 0.87, 1.0], 0.0, 0.0, 15.0, look_at=[tx, 1.0, tz]), people_power=power, for_shot=shot))

    s["sky"] = {"hdri": "kloofendal_overcast_puresky", "strength": 0.015, "camera": 0.05, "tint": [0.55, 0.68, 0.95], "rotation": 120,
                "storm": {"seed": 31, "cloud": [[0.006, 0.0095, 0.016], [0.028, 0.035, 0.05]], "glow": [[90, 1.0, [0.8, 0.26, 0.08]], [60, 0.4, [0.5, 0.17, 0.06]]], "moon": [100, 0.5], "light": 0.7}}
    s["render"] = {"exposure": 1.05, "reach": 64.0, "bloom": {"threshold": 0.9, "strength": 0.4, "size": 0.6, "haze": {"color": [0.03, 0.036, 0.05], "start": 18.0, "depth": 150.0, "strength": 0.27}},
                   "air": 0.0017, "air_box": [[0.2, 0.05, -4.0], [7.8, 9.6, D + 22.0]]}
    s["fx"] = [{"kind": "flicker", "pos": [ORGAN[0], 2.4, ORGAN[1] - 0.8], "radius": 7.0, "amount": 0.12, "seed": 7}, {"kind": "flash", "pos": [7.5, 3.3, JEWELLER - 0.6], "color": ALARM, "every": 1.4, "radius": 8.0, "seed": 4}]

    zoned = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        zoned("a", [5.6, 1.45, -5.6], [3.6, 2.9, 16.0], 44, [0.0, 0.0], [W, 15.0]),                 # in: all of it, garland after garland, the organ's lamps far off
        zoned("b", [2.0, 1.4, 9.6], [5.2, 2.5, 32.0], 44, [0.0, 15.0], [W, 30.4]),                 # the jeweller's, its lamp going round
        zoned("c", [5.9, 1.4, 25.6], [4.0, 1.75, 49.0], 34, [0.0, 30.4], [W, 50.0]),                # the organ
        zoned("d", [1.25, 1.4, 47.0], [5.0, 1.7, 64.0], 50, [0.0, 50.0], [W, 63.4]),                # past its end; its music going on without it
        zoned("e", [6.6, 1.45, 56.6], [2.6, 2.1, 74.0], 46, [0.0, 63.4], [W, 76.6]),               # the gun shop
        zoned("f", [2.2, 1.3, 71.4], [4.4, 2.0, 90.0], 46, [0.0, 76.6], [W, 91.4]),                # the van, looking at him
        zoned("g", [2.2, 1.5, 86.9], [4.1, 2.1, 105.0], 48, [0.0, 91.4], [W, 106.6]),       # the cross
        zoned("h", [2.0, 1.4, 101.6], [4.9, 2.3, 122.0], 46, [0.0, 106.6], [W, 121.0]),            # on, into the light
        zoned("i", [2.4, 1.45, 115.6], [4.8, 1.9, 139.0], 46, [0.0, 121.0], [W, D]),               # the Singel; the alley, lit, on the left
    ]
    interactable(s, "shutters", pos=[4.0, 1.0, 83.0], radius=1.8)
    interactable(s, "shells_street", pos=[2.4, 0.0, 84.6])
    if not any(i["id"] == "draaiorgel" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "draaiorgel", "kind": "examine", "pos": [3.2, 1.0, 48.4], "radius": 1.6,
             "text": "De Waterlelie. A hundred and ten years on the same corner, and tonight it went for a walk. Nobody's at the wheel. The lamps are on, the drums are wet, and every so often one of the pipes breathes out."},
            {"id": "orgelboek", "kind": "examine", "pos": [3.4, 1.0, 58.6], "radius": 1.6,
             "text": "The organ's book, unfolded down the street. Every hole is a note. If you follow them with your finger you can hear it: Tulpen uit Amsterdam. The last ten metres have been punched by hand."},
            {"id": "bestelbus", "kind": "examine", "pos": [3.4, 1.0, 88.6], "radius": 1.5,
             "text": "A delivery van, nose to the Dam, lamps on. He'd got forty metres. The driver's belt is still done up."}]
    for i, at in (("voor_de_etalage", [6.0, 0.0, 35.6]), ("in_de_straat_2", [4.0, 0.0, 80.0]), ("bij_de_steeg", [4.6, 0.0, 131.6])):
        for e in s["enemies"]:
            if e["id"] == i:
                e["pos"] = at
    s["dead"] = [{"pos": [3.9, -0.012, 69.6], "yaw": 256, "variant": 1, "prone": True, "blood": 0.5}, {"pos": [0.45, -0.012, 62.4], "yaw": 90.0, "variant": 0, "prone": False, "sitting": True, "blood": 0.35}, {"pos": [5.5, -0.012, 122.2], "yaw": 40, "variant": 2, "prone": True, "blood": 0.4}]
    return s


house.MAKERS["kalverstraat"] = kalverstraat

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["kalverstraat"])
