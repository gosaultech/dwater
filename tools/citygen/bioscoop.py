# damned_waters/tools/citygen/bioscoop.py
"""Purpose: the lobby of Theater de Zilvermaan on the night of its premiere, laid out and dressed to
docs/art_direction.md: a moon of milk glass over a moon laid in the floor, and the water between them; the bar with its
tower of champagne nobody touched; the coats on their numbers; a piano; and Zaal 1, chained from the inside, with the film still
running. Works as canal_house.py does (and through it): reads the room's file for its story, replaces its set.

  DW_ROOMS=<dir>/ python3 tools/citygen/bioscoop.py

ELI5: the party on the other side of the door from the street outside.
"""
from __future__ import annotations

import sys

import canal_house as house
from canal_house import interactable, light, loose, ph

W, D, H = 15.95, 14.0, 6.3
SEARCH = [0.7, 0.85, 1.0]                 # the searchlight across the street, knocked round to shine in at the doors
MOON, GOLD, FILM = [0.8, 0.88, 1.0], [1.0, 0.64, 0.32], [0.58, 0.76, 1.0]
VELVET = [0.085, 0.028, 0.022]              # the chairs, as they were before the water
LIES = 0.012             # m: the water still standing on the floor


def bioscoop(s):
    s["_file"] = ("damned_waters/game/data/rooms/bioscoop.json \u2014 RoomSpec for Theater de Zilvermaan (the city, district 2: the Munt): the picture palace's lobby on the night of "
                  "a premiere. Its front wall is the street's (\"facade\": the street builds it); its door is the street's. Every business name is made up. Laid out by tools/citygen/bioscoop.py.")
    s.update(style="deco", flood=house.FLOOD, height=H, lighting="physical", deco={"moon": [7.98, 7.0], "water": LIES, "film": {"manor": "film", "tint": [0.86, 0.85, 0.78], "ripple": 0.045, "rough": 0.015, "mud": 0.012}}, manor={"water": LIES}, footsteps="marble")
    s["props"] = [
        loose("deurlijst", [7.2292, 0.0, 0.1], [1.42, 2.27, 0.2], 0),                                  # (the game hangs its door in it)
        {"type": "kassahuisje", "pos": [8.0, 0.0, 11.5], "yaw": 0, "size": [2.2, 3.3, 2.2], "open": 5},
        loose("zaaldeur", [5.0, 0.0, 13.97], [1.8, 2.4, 0.2], 180, text="ZAAL 1", film=1.0, hands=True), loose("zaaldeur", [11.0, 0.0, 13.97], [1.8, 2.4, 0.2], 180, text="ZAAL 2"),
        {"type": "bar", "pos": [14.4, 0.0, 6.4], "yaw": -90, "size": [4.2, 1.12, 0.7], "tower_at": 0.35}, {"type": "collider", "pos": [15.35, 0.0, 6.4], "size": [1.2, 1.4, 4.4]},
        {"type": "garderobe", "pos": [1.75, 0.0, 9.7], "yaw": 90, "size": [3.8, 1.05, 0.6], "room": 1.38}, {"type": "collider", "pos": [0.75, 0.0, 9.7], "size": [1.5, 2.0, 3.9]},
        # who was let in, and where they were meant to stand
        loose("loper", [0.0, 0.0, 0.0], [0.1, 0.1, 0.1], 0, path=[[7.23, 0.12], [6.5, 1.9], [4.7, 4.2], [4.05, 7.4], [4.5, 10.6], [5.0, 13.6]], wide=1.7, float=0.022, seed=11),
        loose("koord", [0.0, 0.0, 0.0], [0.1, 1.0, 0.1], 0, posts=[[8.7, 1.3], [8.5, 2.9], [7.5, 4.3], [6.2, 5.2]], down=[2], slack=[1]),
        loose("koord", [0.0, 0.0, 0.0], [0.1, 1.0, 0.1], 0, posts=[[5.6, 1.4], [4.4, 2.3], [2.9, 3.6]], slack=[1]),
        {"type": "ezel", "pos": [2.0, 0.0, 1.5], "yaw": 38, "size": [0.9, 2.0, 0.8], "art": "zm_affiche0"}, {"type": "ezel", "pos": [12.3, 0.0, 1.3], "yaw": -24, "size": [0.9, 2.0, 0.8], "art": "zm_affiche1"},
        {"type": "hero", "name": "grand_piano", "pos": [14.2, 0.0, 12.0], "yaw": 214, "size": [1.6, 1.0, 2.2]}, {"type": "collider", "pos": [14.6, 0.0, 13.0], "size": [2.7, 1.0, 2.0]},
        ph("ArmChair_01", [11.75, 0.0, 2.45], 118, 1.0, [0.8, 1.05, 0.8], tint=VELVET), ph("ArmChair_01", [10.95, 0.0, 3.3], 150, 1.0, [0.8, 1.05, 0.8], tint=VELVET), ph("side_table_tall_01", [15.4, 0.0, 1.7], 0, 1.0, [0.38, 0.8, 0.38]),
        {"type": "collider", "pos": [15.1, 0.0, 1.7], "size": [1.7, 1.0, 3.4]},
        *[loose("wandlamp", [x, 2.05, z], [0.5, 0.3, 0.25], yaw, power=w) for x, z, yaw, w in ((0.03, 2.33, 90, 0), (0.03, 7.0, 90, 0), (0.03, 11.66, 90, 9), (15.92, 2.33, -90, 0), (15.92, 9.33, -90, 9), (15.92, 11.66, -90, 0), (2.28, 13.97, 180, 0), (13.67, 13.97, 180, 7))],
        loose("papers", [7.6, 0.0, 6.2], [4.4, 0.02, 3.4], 0, count=13, seed=21), loose("papers", [11.2, 0.0, 9.4], [3.6, 0.02, 3.0], 0, count=9, seed=22), loose("papers", [5.0, 0.0, 12.2], [2.6, 0.02, 1.6], 0, count=8, seed=23),
        loose("flotsam", [7.4, LIES, 1.5], [3.6, 0.02, 1.6], 0, count=70, planks=0, seed=24), loose("flotsam", [12.6, LIES, 8.6], [2.6, 0.02, 1.8], 0, count=36, planks=0, seed=25),
    ]
    s["lights"] = [
        light("point", [7.98, 4.35, 7.0], MOON, 45, 1.6, 14.0, radius=0.9, shadow=2.0, unseen=True),                                      # the moon
        light("area", [7.98, 5.0, 7.0], GOLD, 25, 0.8, 14.0, look_at=[7.98, 0.0, 7.0], size=7.0, unseen=True),                            # the rings and the coves round it
        light("area", [14.0, 1.9, 6.4], GOLD, 45, 1.6, 7.0, look_at=[10.0, 0.7, 6.4], size=2.6, unseen=True),                              # the bar
        light("spot", [4.55, 1.55, 13.8], FILM, 900, 2.6, 13.0, look_at=[4.0, 0.0, 7.2], spot_angle=46, radius=0.05, flicker=True, unseen=True),       # Zaal 1, out through its two round windows
        light("spot", [5.45, 1.55, 13.8], FILM, 900, 0.0, 13.0, look_at=[6.8, 0.0, 7.4], spot_angle=46, radius=0.05, flicker=True, unseen=True),
        light("spot", [11.4, 2.1, -7.5], SEARCH, 30000, 9.0, 16.0, look_at=[7.2, 0.3, 7.0], spot_angle=50, radius=0.08, stand_in=[8.6, 2.0, -0.6], shadow=4.0, unseen=True, people_power=5000),
        light("spot", [8.6, 2.4, -7.5], SEARCH, 16000, 0.0, 16.0, look_at=[14.2, 1.5, 5.6], spot_angle=16, radius=0.08, unseen=True, people_power=2500),     # (what of it finds the champagne)     # in through the doors, every bar of them down the floor
        light("point", [8.42, 1.35, 11.16], GOLD, 0, 1.0, 5.0, radius=0.1, unseen=True),                                      # the ticket girl's lamp
        light("point", [13.5, 2.5, 7.0], [1.0, 0.86, 0.62], 26, 0.0, 4.0, radius=0.1, unseen=True),                                      # and one for the tower
    ]
    s["world"] = {"color": [0.014, 0.017, 0.024], "strength": 0.7}
    s["render"] = {"exposure": 1.05, "air": 0.0075, "bloom": {"threshold": 1.0, "strength": 0.35, "size": 0.55}}
    s["fx"] = [{"kind": "flicker", "pos": [5.0, 1.4, 13.4], "amount": 0.55, "radius": 5.0, "seed": 9}]
    shot = lambda i, pos, at, fov, lo, hi, pr=1: {"id": i, "pos": pos, "look_at": at, "fov": fov, "zone": {"min": lo, "max": hi}, "priority": pr, "zoom": 1.0, "film_fills": False}
    s["shots"] = [
        shot("a", [9.9, 1.4, 0.35], [7.9, 1.3, 12.0], 56, [0.0, 4.6], [12.8, D]),             # the moon, twice; the booth; the light under Zaal 1
        shot("b", [15.3, 1.65, 8.4], [9.5, 1.2, 2.8], 50, [0.0, 0.0], [W, 6.8]),               # in from the street, its lights behind him
        shot("c", [8.9, 1.35, 2.6], [13.6, 0.95, 8.2], 52, [10.4, 5.2], [W, D], 2),              # the bar and its tower
        shot("d", [9.0, 1.45, 7.7], [3.4, 1.1, 12.5], 54, [0.0, 7.6], [6.0, D], 2),              # Zaal 1 and the coats
    ]
    interactable(s, "cloakroom", pos=[2.6, 1.0, 10.4], radius=1.3)
    interactable(s, "ammo_cloakroom", pos=[1.85, 1.07, 8.6], radius=1.1)
    interactable(s, "zaal", pos=[5.0, 1.0, 13.4], radius=1.5, text="Zaal 1. Chained shut from the inside. The film is still running; you can hear the music. There are hands against the glass. They don't move.")
    interactable(s, "booth", pos=[8.0, 1.0, 10.2], radius=1.4)
    if not any(i["id"] == "champagne" for i in s["interactables"]):
        s["interactables"].append({"id": "champagne", "kind": "examine", "pos": [13.8, 1.1, 6.2], "radius": 1.5,
                                   "text": "Ninety-one glasses, poured for the interval. The water stopped halfway up the bar. Not one of them has been touched."})
    for e in s["enemies"]:
        if e["id"] == "de_suppoost":
            e["pos"] = [11.2, 0.0, 9.2]
    s["dead"] = [{"pos": [13.55, 0.0, 3.6], "yaw": 262, "variant": 1, "prone": False, "sitting": True, "blood": 0.4}]
    return s


house.MAKERS["bioscoop"] = bioscoop

if __name__ == "__main__":
    house.main(sys.argv[1:] or ["bioscoop"])
