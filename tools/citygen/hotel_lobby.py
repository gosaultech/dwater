# damned_waters/tools/citygen/hotel_lobby.py
"""Purpose: the lobby of the Grand Hotel de Keizerskroon on the Rokin, laid out and dressed to docs/art_direction.md. The great
chandelier came down and lies in the water, half of it still burning, so the light in here comes from the floor and every chair
throws its legs up the walls. The keys are on their hooks, the lift has stopped between floors, and on the stairs the fourteen who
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
FALLEN = (5.5, 6.3)                  # where the chandelier lies
LIFT = 8.0                           # x, on the north wall
WINE = [0.3, 0.075, 0.07]            # what the chairs are covered in
WARM, STREET, FIRE = [1.0, 0.66, 0.34], [0.62, 0.78, 1.0], [1.0, 0.5, 0.2]


def hotel_lobby(s):
    s["_file"] = ("damned_waters/game/data/rooms/hotel_lobby.json \u2014 RoomSpec for Grand Hotel de Keizerskroon (the city, district 3: Rokin): the lobby of a grand hotel on Rokin: black and white marble, "
                  "walnut and red silk, its chandelier fallen and still burning, the desk with its wall of keys, a cage lift between floors, stairs shut with beds. Its front wall is the street's shopfront (\"facade\": the "
                  "street builds it); its door is the street's. Every business name is made up. Laid out by tools/citygen/hotel_lobby.py.")
    s.update(style="manor", flood=house.FLOOD, height=H, lighting="physical", footsteps="marble")
    s["manor"] = {"wainscot": 1.3, "crown": 4.12, "water": LIES, "paint": {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.34, 0.23], "gloss": 0.6, "scale": 0.9, "rot": 1.5708, "bevel": 0.003},
                  "hanging": {"manor": "damask", "color": [0.105, 0.012, 0.014], "figure": [0.22, 0.05, 0.035]}, "beams": {"count": 5, "depth": 0.24, "width": 0.26}, "floor": {"kind": "marble", "slab": 0.6}}
    (north,) = [o for o in s["walls"]["north"]["openings"]]
    north.update(kind="niche", center=LIFT, width=1.6, height=2.5)               # (the lift's shaft: a hole in the wall, nothing he can walk through)
    s["props"] = [
        {"type": "kristallen", "pos": [FALLEN[0], 0.0, FALLEN[1]], "yaw": 20, "size": [2.3, 1.4, 2.3], "lit": 0.6, "roll": 36, "pitch": 10, "seed": 5, "collide": False}, {"type": "collider", "pos": [FALLEN[0], 0.0, FALLEN[1]], "yaw": 20, "size": [1.9, 1.0, 1.9]},
        {"type": "rubble", "pos": [FALLEN[0] + 0.3, 0.0, FALLEN[1] - 0.5], "yaw": 30, "size": [1.6, 0.22, 1.3], "seed": 14, "beams": 0, "collide": False},
        # ── the desk ──
        {"type": "receptie", "pos": [10.05, 0.0, 8.2], "yaw": -90, "size": [4.4, 1.12, 0.75]}, {"type": "collider", "pos": [11.3, 0.0, 8.2], "yaw": 0, "size": [1.4, 2.0, 4.4]},
        loose("sleutelkast", [11.77, 1.0, 8.2], [3.2, 1.7, 0.2], -90, gone=14, seed=9), ph("GreenChair_01", [11.0, 0.0, 9.3], -70, 1.0),
        # ── the lift, and the stairs ──
        loose("kooilift", [LIFT, 0.0, 0.0], [1.6, 2.5, 1.5], 0, up=1.25, over=1.48),
        {"type": "statietrap", "pos": [7.9, 0.0, 13.95], "yaw": 0, "size": [5.0, 2.4, 1.9], "steps": 14, "landing": 1.6, "flip": True}, loose("bedden", [9.6, 1.98, 13.9], [1.85, 1.9, 0.8], -90, seed=3), loose("bedden", [10.5, 2.4, 14.0], [1.7, 1.7, 0.8], -84, seed=8),
        # ── who was meant to be leaving ──
        {"type": "kofferkar", "pos": [2.7, 0.0, 10.9], "yaw": 64, "size": [1.25, 1.75, 0.65], "seed": 4}, loose("koffers", [2.5, 0.0, 12.6], [3.2, 0.7, 1.4], 8, count=8, seed=17), {"type": "collider", "pos": [2.3, 0.0, 12.9], "size": [3.6, 1.0, 1.9]},
        {"type": "hero", "name": "grand_piano", "pos": [2.3, 0.0, 1.9], "yaw": 146, "size": [1.6, 1.0, 1.7]}, {"type": "collider", "pos": [2.1, 0.0, 1.5], "size": [2.6, 1.0, 2.0]},
        ph("Sofa_01", [2.5, 0.0, 5.4], 84, 1.1, [1.85, 0.95, 0.8], tint=WINE), ph("ArmChair_01", [5.0, 0.0, 3.4], -160, 1.0, [0.8, 1.05, 0.8], tint=WINE), ph("ArmChair_01", [7.6, 0.0, 10.5], 20, 1.0, [0.9, 0.8, 0.9], roll=-86, tint=WINE),
        ph("side_table_tall_01", [3.7, 0.0, 4.4], 0, 1.0, [0.38, 0.8, 0.38]), ph("coffee_table_round_01", [5.4, 0.42, 9.4], 0, 1.0, roll=172), ph("GreenChair_01", [4.4, 0.0, 10.9], -30, 1.0, [0.62, 1.05, 0.62]),
        ph("vintage_grandfather_clock_01", [11.72, 0.0, 4.9], -90, 1.05, [0.5, 2.3, 0.4]), ph("ClassicConsole_01", [5.2, 0.0, 0.3], 0, 1.0, [1.5, 0.9, 0.5]), ph("ornate_mirror_01", [5.2, 1.5, 0.05], 0, 1.5), ph("antique_ceramic_vase_01", [5.6, 0.92, 0.3], 0, 0.7),
        ph("potted_plant_01", [11.3, 0.0, 0.9], 0, 1.25), ph("potted_plant_01", [0.8, 0.0, 14.1], 90, 1.2), ph("potted_plant_01", [10.6, 0.0, 11.4], 200, 1.15, roll=-82), {"type": "collider", "pos": [11.3, 0.0, 0.8], "size": [1.1, 1.0, 1.2]},
        ph("fancy_picture_frame_01", [2.3, 2.1, 0.03], 0, 1.4), ph("hanging_picture_frame_02", [11.97, 2.3, 2.9], -90, 1.3, roll=9, tint=[0.4, 0.26, 0.12]), ph("fancy_picture_frame_02", [4.2, 2.5, 14.92], 180, 1.5),
        *[loose("wandlamp", [x, 2.35, z], [0.5, 0.3, 0.25], yaw) for x, z, yaw in ((3.7, 0.03, 0), (6.6, 0.03, 0), (9.6, 0.03, 0), (11.97, 5.8, -90), (11.97, 10.6, -90), (2.6, 14.92, 180))],
        loose("papers", [8.2, 0.0, 7.2], [2.4, 0.02, 3.4], 0, count=16, seed=31), loose("papers", [3.4, 0.0, 8.2], [3.4, 0.02, 2.2], 0, count=10, seed=32),
        loose("flotsam", [1.6, LIES, 8.2], [2.4, 0.02, 2.4], 0, count=80, planks=0, seed=33), loose("flotsam", [8.4, LIES, 3.2], [2.6, 0.02, 2.0], 0, count=40, planks=0, seed=34), loose("flotsam", [7.2, LIES, 12.2], [2.6, 0.02, 1.2], 0, count=40, planks=0, seed=35),
    ]
    s["lights"] = [
        light("point", [FALLEN[0], 0.62, FALLEN[1]], WARM, 210, 3.6, 13.0, radius=0.3, shadow=2.6, unseen=True),                        # the chandelier, from the floor
        light("point", [LIFT, 3.1, -0.8], WARM, 0, 1.0, 5.0, radius=0.1, unseen=True),                                                     # the lift's own lamp (it lights itself)
        light("spot", [LIFT, 3.2, -0.6], WARM, 420, 0.8, 7.0, look_at=[LIFT, 0.0, 2.6], spot_angle=62, radius=0.08, unseen=True),           # and out through its gate, down on the floor
        light("point", [10.0, 1.42, 9.7], [0.5, 1.0, 0.55], 5, 0.5, 3.5, radius=0.08, unseen=True),                                           # the desk's green lamp
        light("area", [0.5, 2.4, 5.0], STREET, 170, 1.6, 10.0, look_at=[6.0, 0.2, 5.4], size=2.4, unseen=True),                              # the army's lamps, in through the front
        light("spot", [0.4, 2.6, 11.6], FIRE, 260, 0.8, 12.0, look_at=[9.0, 1.4, 12.6], spot_angle=54, radius=0.3, flicker=True, unseen=True),   # and the boat on fire, on the stairs
        light("point", [5.3, 1.6, 13.1], WARM, 26, 0.6, 5.0, radius=0.12, unseen=True),                                                       # the globe on the newel
    ]
    s["world"] = {"color": [0.012, 0.014, 0.019], "strength": 0.6}
    s["render"] = {"exposure": 1.2, "air": 0.007, "bloom": {"threshold": 1.1, "strength": 0.34, "size": 0.55}}
    s["fx"] = [{"kind": "sparks", "pos": [FALLEN[0], 4.15, FALLEN[1]], "every": 5.5, "seed": 7}, {"kind": "flicker", "pos": [FALLEN[0], 0.6, FALLEN[1]], "amount": 0.18, "radius": 6.0, "seed": 6}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [0.75, 1.75, 11.6], [7.0, 1.2, 3.0], 58, [0.0, 0.0], [W, 8.6]),               # over the fallen light: the keys, the lift
        shot("b", [0.8, 1.85, 2.9], [7.4, 1.25, 12.0], 58, [0.0, 7.0], [W, D]),                 # the desk, the stairs and what's on them
        shot("c", [6.4, 1.5, 4.4], [8.7, 1.5, 0.0], 58, [6.6, 0.0], [10.6, 2.8], 2),              # at the lift
    ]
    interactable(s, "first_aid_reception", pos=[9.95, 1.13, 9.0], radius=1.1)
    interactable(s, "keys", pos=[9.2, 1.0, 7.4], radius=1.2, text="A wall of keys. Fourteen hooks are empty. The register is open at tonight's page; the last guest signed in at 22:51.")
    interactable(s, "lift", pos=[LIFT, 1.0, 0.9], radius=1.2, text="The lift has stopped between floors with its light on. Something inside it is knocking, slowly. It knocks back when you do.")
    interactable(s, "luggage", pos=[3.6, 1.0, 11.4], radius=1.4)
    if not any(i["id"] == "trap" for i in s["interactables"]):
        s["interactables"] += [
            {"id": "trap", "kind": "examine", "pos": [5.6, 1.0, 12.5], "radius": 1.5,
             "text": "They took the beds apart to shut the stairs. Fourteen people, says the sheet outside. You call up. Somebody up there stops breathing, and doesn't answer."},
            {"id": "kroonluchter", "kind": "examine", "pos": [4.6, 0.8, 7.8], "radius": 1.4,
             "text": "Four hundred kilos of Bohemian crystal. It came down in one piece and half of it is still lit. You can hear the water boiling very quietly round the lamps."}]
    for e in s["enemies"]:
        if e["id"] == "de_portier":
            e["pos"] = [8.6, 0.0, 5.0]
    s["dead"] = [{"pos": [6.0, 0.0, 12.2], "yaw": 200, "variant": 1, "prone": True, "blood": 0.35}]
    return s


house.MAKERS["hotel_lobby"] = hotel_lobby

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["hotel_lobby"])
