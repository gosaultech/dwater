# damned_waters/tools/citygen/hotel_lobby.py
"""Purpose: the lobby of the Grand Hotel de Keizerskroon on the Rokin, laid out and dressed to docs/art_direction.md. The great
chandelier came down and lies in the water under the hole it left in the plaster, most of it still burning. One bulb tore out of it
and burns on the floor at the end of its wire: the one hard light, that throws a chair's back up the red silk three times its size.
From the street the army's lamp comes in low, cold, across the marble. The keys are on their hooks, the lift has stopped between floors, and on the stairs the fourteen who
stayed have built a wall of beds. Reads the room's file for its story (ids, texts, items, who's in it), replaces its set, and writes it
to DW_ROOMS (or over the game's own). Idempotent. Joins canal_house.MAKERS.

  DW_ROOMS=<dir>/ python3 tools/citygen/hotel_lobby.py

ELI5: a ballroom with the lights lying on the floor.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph

W, D, H = 12.0, 14.95, 4.6
DOOR = 8.1925                        # the way in from the street (z, on the west wall)
LIES = 0.012                         # m: the water still on the floor
FALLEN = (5.9, 7.4)                  # where the chandelier lies: under the rose it hung from, in the middle of the room
LAMP = [5.2, 0.0, 5.75]              # one bulb torn out of it, still on its wire: the hard light in here
LIFT = 6.0                           # x, on the north wall, at the end of the axis
DESK = 7.1                           # z of its middle, along the east wall
BAY = (W / 3, D / 5)                 # one coffer of the ceiling; the columns stand where its beams cross
WARM, STREET, FIRE = [1.0, 0.66, 0.34], [0.62, 0.78, 1.0], [1.0, 0.5, 0.2]


def hotel_lobby(s):
    s["_file"] = ("damned_waters/game/data/rooms/hotel_lobby.json \u2014 RoomSpec for Grand Hotel de Keizerskroon (the city, district 3: Rokin): the lobby of a grand hotel on Rokin: black and white marble, "
                  "walnut and red silk, its chandelier fallen and still burning, the desk with its wall of keys, a cage lift between floors, stairs shut with beds. Its front wall is the street's shopfront (\"facade\": the "
                  "street builds it); its door is the street's. Every business name is made up. Laid out by tools/citygen/hotel_lobby.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"wainscot": 1.1, "crown": 3.88, "water": LIES, "paint": {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.34, 0.23], "gloss": 0.6, "scale": 0.9, "rot": 1.5708, "bevel": 0.003},
                  "hanging": {"manor": "damask", "color": [0.115, 0.011, 0.015], "figure": [0.235, 0.05, 0.036]}, "ceiling": {"kind": "coffers", "grid": [3, 5], "drop": 0.34, "torn": [1, 2]}, "floor": {"kind": "marble", "slab": 0.6, "materials": [{"manor": "marble", "color": [0.66, 0.63, 0.57], "vein": [0.26, 0.24, 0.22], "rough": 0.14}, {"manor": "marble", "color": [0.02, 0.02, 0.022], "vein": [0.42, 0.38, 0.32], "veins": 0.55, "rough": 0.1}]}}
    (north,) = [o for o in s["walls"]["north"]["openings"]]
    north.update(kind="niche", center=LIFT, width=1.6, height=2.5)               # (the lift's shaft: a hole in the wall, nothing he can walk through)
    hero = lambda name, x, z, yaw, y=0.0, **k: {"type": "hero", "name": name, "pos": [x, y, z], "yaw": yaw, "collide": False, **k}
    solid = lambda x, z, w, d, h=1.0, yaw=0: {"type": "collider", "pos": [x, 0.0, z], "yaw": yaw, "size": [w, h, d]}
    tall = H - 0.34
    column = lambda x, z: [loose("zuil", [x, 0.0, z], [0.44, tall, 0.44]), solid(x, z, 0.6, 0.6, 2.0)]
    halved = lambda x, z, yaw: loose("zuil", [x, 0.0, z], [0.4, tall, 0.4], yaw, half=True)
    s["props"] = [
        loose("kristallen", [FALLEN[0], 0.0, FALLEN[1]], [3.0, 1.6, 3.0], 70, lit=0.72, tilt=[34, 10], seed=5, power=3.0), solid(*FALLEN, 2.2, 2.2), loose("losse_lamp", LAMP, [0.1, 0.1, 0.1], 0, to=[FALLEN[0], 0.55, FALLEN[1]]),
        loose("stucwerk", [FALLEN[0] + 0.5, 0.0, FALLEN[1] + 0.35], [2.5, 0.2, 2.2], 30, seed=14),
        # ── the hall's own bones ──
        loose("portaal", [0.1, 0.0, DOOR], [1.335, 2.27, 0.24], 90),                                   # (the game hangs its door in it)
        *column(BAY[0], BAY[1]), *column(2 * BAY[0], BAY[1]), *column(BAY[0], 4 * BAY[1]),
        *[halved(x, 0.06, 0) for x in (BAY[0], 2 * BAY[0])], *[halved(W - 0.06, k * BAY[1], -90) for k in (1, 4)],
        # ── the desk ──
        {"type": "receptie", "pos": [10.05, 0.0, DESK], "yaw": -90, "size": [5.2, 1.12, 0.75]}, solid(11.3, DESK, 1.4, 5.2, 2.0),
        loose("sleutelkast", [11.77, 1.0, DESK - 0.5], [3.6, 1.9, 0.2], -90, gone=14, seed=9), hero("fauteuil", 11.0, 8.2, -60),
        # ── the lift, and the stairs ──
        loose("kooilift", [LIFT, 0.0, 0.0], [1.6, 2.5, 1.5], 0, up=1.25, over=1.24, power=900.0),
        {"type": "statietrap", "pos": [7.9, 0.0, 13.95], "yaw": 0, "size": [5.0, 2.4, 1.9], "steps": 14, "landing": 1.6, "flip": True}, loose("bedden", [9.6, 1.98, 13.9], [1.85, 1.9, 0.8], -90, seed=3), loose("bedden", [10.5, 2.4, 14.0], [1.7, 1.7, 0.8], -84, seed=8),
        # ── the chairs, where the water spun them round the light: what throws the shadows ──
        hero("fauteuil", 6.24, 4.0, 172), hero("fauteuil", 7.9, 6.3, -60), hero("fauteuil", 3.9, 6.9, 110, 0.36, roll=88), solid(6.24, 4.0, 0.7, 0.7), solid(7.9, 6.3, 0.7, 0.7), solid(3.9, 6.9, 0.9, 0.7),
        hero("clubstoel", 3.2, 4.7, 60), solid(3.2, 4.7, 0.9, 0.9), hero("clubstoel", 5.55, 10.55, 48), solid(5.55, 10.55, 0.9, 0.9), hero("chesterfield", 9.3, 2.0, -40), solid(9.3, 2.0, 1.9, 1.0, 1.0, -40),
        ph("vintage_grandfather_clock_01", [11.72, 0.0, 3.9], -90, 1.05, [0.5, 2.3, 0.4]),
        {"type": "hero", "name": "grand_piano", "pos": [2.0, 0.0, 1.8], "yaw": 146, "size": [1.6, 1.0, 1.7]}, solid(1.9, 1.5, 2.6, 2.0),
        # ── who was meant to be leaving: three cases by the desk, packed and labelled ──
        hero("koffer_leer", 6.6, 9.75, 34), hero("koffer_leer", 6.57, 9.72, 48, 0.235), hero("koffer_leer", 5.75, 9.6, 18), solid(6.4, 9.8, 1.2, 0.9, 0.5),
        {"type": "kofferkar", "pos": [2.0, 0.0, 10.9], "yaw": 64, "size": [1.25, 1.75, 0.65], "seed": 4}, loose("koffers", [2.2, 0.0, 13.0], [3.0, 0.7, 1.2], 8, count=7, seed=17), solid(2.1, 13.2, 3.2, 1.6),
        # ── the walls ──
        ph("ornate_mirror_01", [2.1, 1.45, 0.05], 0, 1.5), ph("hanging_picture_frame_02", [11.97, 2.3, 1.7], -90, 1.3, roll=9, tint=[0.4, 0.26, 0.12]), ph("fancy_picture_frame_02", [4.2, 2.3, 14.92], 180, 1.5),
        *[loose("wandlamp", [x, 2.3, z], [0.5, 0.3, 0.25], yaw, power=w) for x, z, yaw, w in ((3.1, 0.03, 0, 3), (11.0, 0.03, 0, 0), (11.97, 10.4, -90, 0), (2.6, 14.92, 180, 0))],
        # ── what the water left ──
        loose("papers", [8.3, 0.0, 9.9], [1.9, 0.02, 2.6], 0, count=11, seed=31), loose("papers", [8.0, 0.0, 6.6], [2.0, 0.02, 2.6], 0, count=9, seed=36), loose("papers", [3.0, 0.0, 8.6], [2.6, 0.02, 2.0], 0, count=7, seed=32),
        loose("flotsam", [7.4, LIES, 9.9], [2.2, 0.02, 1.4], 0, count=46, planks=0, seed=35), loose("flotsam", [1.6, LIES, 8.2], [2.4, 0.02, 2.4], 0, count=80, planks=0, seed=33), loose("flotsam", [8.4, LIES, 3.4], [2.6, 0.02, 1.6], 0, count=40, planks=0, seed=34),
    ]
    s["lights"] = [
        light("spot", [LAMP[0], 0.4, LAMP[2]], WARM, 1200, 3.6, 13.0, look_at=[6.8, 3.0, 0.0], spot_angle=168, blend=0.3, radius=0.045, shadow=2.6, unseen=True),     # the chandelier, from the floor: hard, up the walls
        light("spot", [-7.0, 3.5, 3.4], STREET, 42000, 8.0, 14.0, look_at=[6.6, 0.2, 9.0], spot_angle=40, radius=0.1, stand_in=[-1.2, 2.8, 6.2], shadow=5.0, unseen=True),                 # the army's lamp on the Rokin, in through the front
        light("spot", [LIFT, 3.2, -0.6], WARM, 900, 0.8, 7.0, look_at=[LIFT, 0.0, 2.6], spot_angle=62, radius=0.08, unseen=True),           # the lift's own lamp, out through its gate and down on the floor
        light("point", [10.0, 1.42, DESK + 1.75], [1.0, 0.72, 0.4], 26, 0.7, 3.5, radius=0.04, unseen=True),                                   # the lamp somebody left on, on the desk
        light("spot", [7.0, 1.0, 8.8], WARM, 130, 0.8, 9.0, look_at=[8.4, 0.9, 11.0], spot_angle=130, blend=0.6, radius=0.05, unseen=True),                            # and its other half, on the desk and the stairs
        light("point", [5.3, 1.6, 13.1], WARM, 50, 0.6, 5.0, radius=0.12, unseen=True),                                                       # the globe on the newel
        light("spot", [0.35, 2.3, 12.9], FIRE, 1500, 0.8, 12.0, look_at=[9.0, 1.4, 10.8], spot_angle=58, radius=0.1, flicker=True, unseen=True),   # the tour boat burning on the Rokin, in on the beds
        light("spot", [-7.0, 3.5, 0.4], STREET, 42000, 0.0, 12.0, look_at=[5.2, 0.5, 2.0], spot_angle=26, radius=0.1, unseen=True),        # the tower's second head: along the lift's wall
        light("spot", [-7.0, 3.5, 10.4], STREET, 75000, 0.0, 12.0, look_at=[7.6, 0.9, 12.6], spot_angle=28, radius=0.1, unseen=True, people_power=14000),     # and its third: the foot of the stairs
    ]
    s["world"] = {"color": [0.012, 0.014, 0.019], "strength": 0.6}
    s["render"] = {"exposure": 1.15, "air": 0.0028, "beyond": 0.45, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = [{"kind": "sparks", "pos": [FALLEN[0], 4.15, FALLEN[1]], "every": 5.5, "seed": 7}, {"kind": "flicker", "pos": [FALLEN[0], 0.6, FALLEN[1]], "amount": 0.18, "radius": 6.0, "seed": 6}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [9.1, 1.3, 12.2], [6.75, 1.95, 2.4], 54, [2.4, 0.0], [W, 9.6]),              # past the desk, over the fallen light, to the lift
        shot("b", [11.0, 1.65, 2.2], [5.4, 1.4, 9.25], 58, [0.0, 3.0], [W, D], 0),              # the way in, the stairs and what's on them
        shot("c", [10.7, 1.7, 3.5], [5.9, 1.3, 0.5], 46, [0.0, 0.0], [8.4, 3.0], 2),              # at the lift, over the sofa, the street beyond
        shot("d", [3.6, 1.3, 10.3], [8.6, 2.0, 13.9], 50, [4.4, 11.6], [W, D], 2),              # from the foot of the stairs, up at what shuts them
    ]
    interactable(s, "first_aid_reception", pos=[9.95, 1.13, 7.9], radius=1.1)
    interactable(s, "keys", pos=[9.3, 1.0, 6.4], radius=1.2, text="A wall of keys. Fourteen hooks are empty. The register is open at tonight's page; the last guest signed in at 22:51.")
    interactable(s, "lift", pos=[LIFT, 1.0, 0.9], radius=1.2, text="The lift has stopped between floors with its light on. Something inside it is knocking, slowly. It knocks back when you do.")
    interactable(s, "luggage", pos=[3.4, 1.0, 11.4], radius=1.4)
    if not any(i["id"] == "trap" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "trap", "kind": "examine", "pos": [5.6, 1.0, 12.5], "radius": 1.5,
             "text": "They took the beds apart to shut the stairs. Fourteen people, says the sheet outside. You call up. Somebody up there stops breathing, and doesn't answer."},
            {"id": "kroonluchter", "kind": "examine", "pos": [5.6, 0.8, 8.7], "radius": 1.4,
             "text": "Four hundred kilos of Bohemian crystal. It came down in one piece and half of it is still lit. You can hear the water boiling very quietly round the lamps."}]
    for e in s["enemies"]:
        if e["id"] == "de_portier":
            e["pos"] = [8.6, 0.0, 5.6]
    s["dead"] = [{"pos": [6.0, 0.0, 12.2], "yaw": 200, "variant": 1, "prone": True, "blood": 0.35}]
    return s


house.MAKERS["hotel_lobby"] = hotel_lobby

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["hotel_lobby"])
