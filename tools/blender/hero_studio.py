# damned_waters/tools/blender/hero_studio.py
# Purpose: look hard at the street's close-up props before they go into a picture: each on the wet clinker in
# the street's own light (a cold lamp behind, a warm one in front), one image a prop.
#   blender -b --factory-startup -P tools/blender/hero_studio.py -- <out dir> [name ...]
# ELI5: the lay-by where the props truck is unloaded and everything is looked over under the real lamps.
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "pipeline"), str(HERE.parents[1] / "assets")]
import builders  # noqa: E402
import canalboat  # noqa: E402, F401  (its props)
import kit  # noqa: E402
import manor  # noqa: E402

PALEIS = [{"type": "facade", "facing": "south", "x0": -7.975, "x1": 7.975, "z": 0.0, "storeys": [4.6, 3.6, 3.4, 3.2], "bays": 4, "gable": "cornice", "seed": 313, "lean": 0.0,
           "shop": {"name": "KASSA", "kind": "cinema", "door_bay": 3, "enter": True}, "deco": {"palace": True, "height": 15.5, "tower_w": 3.2, "blade": 0, "dead": [3, 7], "power": 420.0}}]
MUSEUM = [{"type": "facade", "facing": "south", "x0": -11.0, "x1": 11.0, "z": 0.0, "storeys": [5.0, 4.0, 4.0], "bays": 5, "gable": "cornice", "seed": 707, "lean": 0.0,
           "classic": {"fine": True, "height": 17.0, "name": "ALLARD PIERSON", "banners": [1, 3], "torn": 3, "lit": {"4": ["small_empty_room_2", 0.4], "8": ["small_empty_room_2", 0.35]}}}]
KUIL = {"type": "kuil", "pos": [0, 0, 0], "size": [13.0, 0.1, 14.0], "deep": 4.2, "seed": 3, "level": -0.012, "sewer": 200, "drain": 250, "cables": 215, "cars": [["wreck_blue", -1.9, -8.9, -84], ["wreck_white", 2.0, -9.3, 95], ["wreck_wagon", -9.0, -1.4, 4]]}
SHOTS = {   # name: (props, what to look at, how far off, which way round, how high)
    "ambulance": ([{"type": "hero", "name": "ambulance", "pos": [0, 0, 0], "yaw": 0}], (0.2, 1.05, 0), 9.2, 38, 1.7),
    "ambulance_back": ([{"type": "hero", "name": "ambulance", "pos": [0, 0, 0], "yaw": 180}], (0.2, 1.05, 0), 9.2, 38, 1.7),
    "wreck_blue": ([{"type": "hero", "name": "wreck_blue", "pos": [0, 0, 0], "yaw": 0}], (0, 0.6, 0), 6.6, 38, 1.5),
    "wreck_wagon": ([{"type": "hero", "name": "wreck_wagon", "pos": [0, 0, 0], "yaw": 0}], (0, 0.6, 0), 7.0, 38, 1.5),
    "wreck_white": ([{"type": "hero", "name": "wreck_white", "pos": [0, 0, 0], "yaw": 0}], (0, 0.6, 0), 7.0, 38, 1.5),
    "dead": ([{"type": "hero", "name": "corpse_bag", "pos": [0, 0, -0.5], "yaw": 8}, {"type": "hero", "name": "corpse_bag", "pos": [0.1, 0, 0.35], "yaw": 176}], (0, 0.15, 0), 3.4, 40, 1.3),
    "sandbags": ([{"type": "sandbags", "pos": [0, 0, 0], "size": [2.6, 0.56, 0.35]}], (0, 0.25, 0), 3.6, 60, 1.2),
    "posts": ([{"type": "bollard", "pos": [x, 0, 0.1 * x], "size": [0.2, 0.9, 0.2], "yaw": 40} for x in (-0.6, 0.0, 0.6)], (0, 0.5, 0), 2.6, 60, 1.0),
    "flotsam": ([{"type": "flotsam", "pos": [0, 0.004, 0], "size": [4.0, 0, 2.6], "seed": 16}], (0, 0, 0), 4.2, 60, 1.7),
    "elm": ([{"type": "elm", "pos": [0, 0, 0], "size": [0.55, 13.0, 0.55], "seed": 23, "depth": 4}], (0, 1.9, 0), 6.0, 60, 1.6),
    "tower": ([{"type": "light_tower", "pos": [0, 0, 0], "yaw": 0, "size": [1.6, 7.4, 1.2], "color": [0.1, 0.105, 0.06]}], (0, 1.4, 0), 8.0, 38, 1.7),
    "boat": ([{"type": "glass_boat", "pos": [0, -0.04, 0], "yaw": 0, "roll": 4, "size": [16.0, 2.6, 3.9], "broken": [5, 6]}], (0.6, 1.0, 0), 15.0, 52, 1.9),
    "boat_bow": ([{"type": "glass_boat", "pos": [0, -0.04, 0], "yaw": 0, "size": [16.0, 2.6, 3.9]}], (4.2, 1.2, 0.6), 7.0, 30, 1.7),
    "truck": ([{"type": "hero", "name": "truck_cargo", "pos": [0, -0.04, 0], "yaw": 0, "size": [6.7, 2.8, 2.4]}], (0, 1.3, 0), 12.0, 38, 1.7),
    "truck_front": ([{"type": "hero", "name": "truck_cargo", "pos": [0, -0.04, 0], "yaw": 0, "size": [6.7, 2.8, 2.4]}], (2.0, 1.3, 0), 7.0, 14, 1.6),
    "bord": ([{"type": "evac_board", "pos": [0, 0, 0], "yaw": 40, "size": [2.0, 1.9, 0.8], "to": "CENTRAAL", "arrow": "up"}], (0, 0.95, 0), 4.4, 60, 1.4),
    "tram": ([{"type": "city_tram", "pos": [0, 0, 0], "yaw": 0, "size": [30.0, 3.4, 2.4], "board": "4  CENTRAAL", "open": [0], "jammed": [1]}], (-9.5, 1.5, 0), 13.0, 140, 1.7),
    "tram_doors": ([{"type": "city_tram", "pos": [0, 0, 0], "yaw": 0, "size": [30.0, 3.4, 2.4], "board": "4  CENTRAAL", "open": [0], "jammed": [1], "gone": [[0, 1, 2]]}], (-9.2, 1.4, 1.2), 6.5, 78, 1.65),
    "halte": ([{"type": "halte", "pos": [0, 0, 0], "yaw": 180, "size": [12.0, 0.2, 2.6], "board": "4  CENTRAAL", "shelter": -1.0, "post": 3.6}], (0.0, 1.4, 0), 10.0, 60, 1.7),
    "heli": ([{"type": "helikopter", "pos": [0, 0, 0], "yaw": 0, "size": [17.0, 4.4, 3.6], "lamp": 1.0}], (-0.8, 2.2, 0), 25.0, 58, 3.4),
    "heli_nose": ([{"type": "helikopter", "pos": [0, 0, 0], "yaw": 0, "size": [17.0, 4.4, 3.6], "lamp": 1.0}], (4.6, 1.5, 0.6), 7.5, 38, 1.6),
    "heli_tail": ([{"type": "helikopter", "pos": [0, 0, 0], "yaw": 0, "size": [17.0, 4.4, 3.6]}], (0.8, 1.9, 0.6), 7.6, 84, 3.6),
    "blad": ([{"type": "rotorblad", "pos": [-3.0, 0.02, 0], "yaw": 12, "size": [6.6, 0.1, 0.5]}], (0, 0.2, 0), 7.0, 60, 1.6),
    "munt": ([{"type": "munttoren", "pos": [0, 0, 0], "yaw": 0, "size": [7.0, 36.0, 7.0], "struck": 20.0, "sheets": [{"side": "z", "at": 0.2, "text": "41 MENSEN|HIERBOVEN"}, {"side": "x", "at": 0.3, "text": "HELP"}]}], (0, 15.5, 0), 34.0, 40, 3.0),
    "bloemenkas": ([{"type": "bloemenkas", "pos": [0, 0, 0], "yaw": 0, "size": [7.0, 4.0, 4.6], "name": "TULPEN \u00b7 BOLLEN", "stock": ["rood", "wit", "nacht"], "seed": 3}], (0, 1.55, 0), 9.5, 62, 1.9),
    "emmers": ([{"type": "bloemenkas", "pos": [0, 0, 0], "yaw": 0, "size": [7.0, 4.0, 4.6], "name": "TULPEN", "stock": ["rood", "wit", "vlam", "nacht"], "seed": 3}], (-1.2, 0.85, 0), 2.7, 70, 1.35),
    "krans": ([{"type": "krans", "pos": [-0.35, 0.34, 0], "yaw": 0, "size": [0.62, 0.62, 0.15], "seed": 1, "pitch": -12}, {"type": "krans", "pos": [0.4, 0.34, 0], "yaw": 0, "size": [0.62, 0.62, 0.15], "seed": 2, "done": 0.6, "pitch": -12}], (0, 0.34, 0), 2.2, 84, 0.8),
    "werkbank": ([{"type": "werkbank", "pos": [0, 0, 0], "yaw": 0, "size": [1.7, 0.92, 0.72]}], (0, 0.95, 0), 2.6, 70, 1.65),
    "opgebaard": ([{"type": "opgebaard", "pos": [0, 0, 0], "yaw": 0, "size": [5.0, 0.4, 2.0], "count": 4, "risen": [2], "seed": 2}, {"type": "bloemenzee", "pos": [0, 0.004, 1.8], "size": [6.0, 0, 2.6], "seed": 3},
                   {"type": "noveenkaarsen", "pos": [0, 0, 1.15], "size": [4.4, 0.2, 0.3], "count": 9, "seed": 4}], (0, 0.2, 0.2), 6.0, 66, 1.9),
    "bos": ([{"type": "opgebaard", "pos": [0, 0, 0], "yaw": 0, "size": [2.4, 0.4, 2.0], "count": 2, "seed": 5}], (0, 0.25, 0), 2.4, 60, 1.1),
    "klok": ([{"type": "klok", "pos": [0, 0, 0], "yaw": 20, "size": [1.6, 1.5, 1.6]}, {"type": "krater", "pos": [0.1, 0, 0], "size": [3.9, 0.4, 3.7]}], (0.1, 0.6, 0), 4.6, 100, 1.5),
    "museum": (MUSEUM, (0.0, 8.2, 0), 32.0, 70, 1.7),
    "museum_deur": (MUSEUM, (0.0, 2.5, 0), 12.0, 80, 1.7),
    "museum_kroon": (MUSEUM, (-4.0, 12.4, 0), 13.0, 62, 9.0),
    "beelden": ([{"type": "hero", "name": q, "pos": [x, 0, 0], "yaw": y} for q, x, y in (("caryatid", -1.6, 0), ("gladiator", 0.8, 0))] + [{"type": "hero", "name": "marble_lion", "pos": [-0.6, 0, 1.6], "yaw": 0}], (-0.3, 1.0, 0), 7.0, 80, 1.6),
    "kisten": ([{"type": "hero", "name": "mummiekist", "pos": [0, 0, -0.4], "yaw": 0}, {"type": "hero", "name": "mummiekist_rood", "pos": [0.2, 0, 0.5], "yaw": 180}, {"type": "hero", "name": "zuilkrater", "pos": [-1.3, 0, 0.4], "yaw": 0},
                {"type": "hero", "name": "wachtamfoor", "pos": [-1.7, 0, -0.2], "yaw": 0}, {"type": "hero", "name": "thoth_pillar", "pos": [1.45, 0, 0.5], "yaw": 0}, {"type": "hero", "name": "marble_prince", "pos": [1.5, 0, 0.95], "yaw": 0}], (0, 0.35, 0.2), 4.6, 74, 1.7),
    "krat": ([{"type": "krat", "pos": [-0.7, 0, 0], "yaw": 14, "size": [0.95, 1.0, 0.8], "holds": "zuilkrater", "wool": 0.4, "sit": 0.36, "lid": -1, "no": "APM 09019", "seed": 3}, {"type": "krat", "pos": [0.7, 0, -0.3], "yaw": -10, "size": [0.8, 1.35, 0.8], "open": False, "no": "APM 07701", "seed": 5}], (0, 0.5, 0), 4.0, 74, 1.4),
    "beeldkar": ([{"type": "beeldkar", "pos": [0, 0, 0], "yaw": 0, "size": [1.9, 0.3, 0.95], "holds": "marble_lion", "straps": [[-0.3, 0.72, 0.2], [0.35, 0.6, 0.2]]}], (0, 0.5, 0), 4.6, 60, 1.4),
    "lakens": ([{"type": "lakentouw", "pos": [0, 0, 0], "size": [0.3, 3.4, 0.3], "high": 3.4}, {"type": "loopplank", "pos": [-1.4, 0.1, 1.0], "to": [1.6, 0.7, 1.6]}, {"type": "taxilicht", "pos": [1.2, 0.8, 0.6], "yaw": 20, "size": [0.5, 0.18, 0.2]}], (0, 1.4, 0), 5.6, 80, 1.6),
    "metro": ([{"type": "metromond", "pos": [0, 0, 0], "size": [6.4, 3.3, 13.0], "seed": 5}], (0, -0.6, 0), 15.0, 78, 5.2),
    "metro_m": ([{"type": "metromond", "pos": [0, 0, 0], "size": [6.4, 3.3, 13.0], "seed": 5, "who_x": 1.7, "led": 6.0, "murk": 0.1, "glow": 0.0035, "power": 2.4}], (-0.1, -1.4, 2.0), 13.1, 82, 5.3),     # (as the street's own camera has it)
    "metro_diep": ([{"type": "metromond", "pos": [0, 0, 0], "size": [6.4, 3.3, 13.0], "seed": 5}], (0, -2.2, -1.0), 9.5, 84, 3.6),
    "vitrine_rokin": ([{"type": "metromond", "pos": [0, 0, 0], "size": [6.4, 3.3, 13.0], "seed": 5}], (0, -0.4, 3.2), 3.4, 84, 1.9),
    "koningin": ([{"type": "hero", "name": "koningin", "pos": [0, 0, 0], "yaw": 40}], (0, 1.9, 0), 9.6, 60, 1.6),
    "koningin_hoofd": ([{"type": "hero", "name": "koningin", "pos": [0, -1.6, 0], "yaw": 40}], (0, 1.75, 0), 3.4, 60, 1.6),
    "vermistwand": ([{"type": "vermistwand", "pos": [0, 0, 0], "size": [6.0, 2.3, 0.12], "count": 110}, {"type": "noveenkaarsen", "pos": [0, 0, 0.7], "size": [5.0, 0.2, 0.7], "count": 26, "seed": 4}], (0, 1.1, 0), 6.0, 76, 1.6),
    "paraplus": ([{"type": "paraplus", "pos": [0, 0, 0], "size": [6.0, 0, 4.0], "count": 9, "red": 1, "seed": 3}, {"type": "schoenen", "pos": [0, 0, 1.4], "size": [4.0, 0, 1.6], "count": 9, "seed": 2}], (0, 0.2, 0), 6.4, 70, 1.7),
    "kristallen": ([{"type": "kristallen", "pos": [0, 0, 0], "size": [2.6, 1.5, 2.6], "tilt": [34, 10], "seed": 5}], (0, 0.5, 0), 5.2, 70, 1.5),
    "receptie": ([{"type": "receptie", "pos": [0, 0, 0.8], "size": [4.0, 1.12, 0.75]}, {"type": "sleutelkast", "pos": [0, 1.05, -1.2], "size": [3.2, 1.7, 0.2]}], (0, 1.3, 0), 6.0, 74, 1.7),
    "sleutels": ([{"type": "sleutelkast", "pos": [0, 0.6, 0], "size": [3.2, 1.7, 0.2]}], (0.2, 1.4, 0), 2.2, 78, 1.6),
    "kooilift": ([{"type": "kooilift", "pos": [0, 0, 0], "size": [1.6, 2.5, 1.5]}, {"type": "kofferkar", "pos": [1.9, 0, 0.8], "yaw": -20, "size": [1.25, 1.75, 0.65]}], (0.4, 1.4, 0), 6.0, 74, 1.6),
    "statietrap": ([{"type": "statietrap", "pos": [0, 0, 0], "size": [5.0, 2.4, 1.9]}, {"type": "bedden", "pos": [1.7, 2.0, 0.1], "yaw": -90, "size": [2.0, 1.8, 0.8]}], (0, 1.5, 0), 8.4, 62, 2.0),
    "bank": ([{"type": "bank", "pos": [0, 0, 0], "yaw": 24, "size": [1.8, 0.9, 0.6]}], (0, 0.45, 0), 3.4, 66, 1.3),
    "hulppost": ([{"type": "hulppost", "pos": [0, 0, -0.5], "yaw": 0, "size": [1.9, 0.9, 0.8]}, {"type": "ballon", "pos": [1.7, 0, -0.4], "high": 1.7}], (0.2, 0.5, 0.2), 4.6, 72, 1.6),
    "wegversperring": ([{"type": "jerseyblok", "pos": [-1.4, 0, 0], "yaw": 6, "size": [3.0, 0.85, 0.6], "text": "DAM = DOOD"}, {"type": "jerseyblok", "pos": [1.9, 0, -0.2], "yaw": -9, "size": [3.0, 0.85, 0.6]}, {"type": "prikkeldraad", "pos": [0.2, 0, 1.1], "yaw": 4, "size": [5.0, 0.9, 0.9]}], (0, 0.45, 0.3), 6.6, 70, 1.5),
    "kuil": ([KUIL, {"type": "politieauto", "pos": [1.7, -2.5, 0.6], "size": [4.2, 1.5, 1.8], "yaw": 208, "roll": -40, "pitch": -7}], (-1.2, -1.6, -1.6), 13.0, 52, 4.6),
    "kuil_rand": ([KUIL], (3.2, -1.2, -2.0), 9.6, 86, 4.4),          # (its far ledge, from where the game's camera stands)
    "schermclub": ([{"type": "schermclub", "pos": [0, 0, 0], "yaw": 0, "size": [18.9, 16.2, 6.0], "power": 900.0}], (0, 7.6, 0), 31.0, 66, 3.0),
    "neon": ([{"type": "neonnaam", "pos": [-2.2, 1.9, 0], "size": [4, 1.4, 0.2], "text": "De Ster", "high": 1.2, "light": 60.0}, {"type": "bakletters", "pos": [-2.2, 1.0, 0], "size": [4, 0.6, 0.2], "text": "KARAOKE", "high": 0.42, "gap": 1.3, "color": [0.8, 0.88, 1.0]},
              {"type": "neonnaam", "pos": [2.6, 1.9, 0], "size": [4, 1.4, 0.2], "text": "Het Gouden Kalf", "font": "sacramento", "high": 0.9, "color": [1.0, 0.55, 0.12], "tray": [0.06, 0.035, 0.006], "light": 50.0},
              {"type": "markies", "pos": [2.6, 1.6, 0], "size": [5.0, 0.7, 2.4], "text": "HET GOUDEN KALF", "torn": 0.4, "light": 40.0}], (0.2, 1.6, 0), 9.6, 80, 1.7),
    "politieauto": ([{"type": "politieauto", "pos": [0, 0, 0], "size": [4.2, 1.5, 1.8], "yaw": 0}], (0.1, 0.75, 0), 7.0, 48, 1.7),
    "rembrandt": ([{"type": "monument", "pos": [0, 0, 0], "size": [1.45, 6.0, 1.45], "name": "REMBRANDT", "plinth": 3.0, "figure": "statue_painter", "sink": 0.125, "turn": 0, "letters": 0.17}], (0, 3.6, 0), 11.0, 66, 1.7),
    "rembrandt_head": ([{"type": "monument", "pos": [0, -3, 0], "size": [1.45, 6.0, 1.45], "name": "REMBRANDT", "plinth": 3.0, "figure": "statue_painter", "sink": 0.125, "turn": 0, "letters": 0.17}], (0, 2.3, 0), 3.0, 66, 2.3),
    "showcar": ([{"type": "hero", "name": "showcar", "pos": [0, 0, 0], "yaw": 0}], (0, 0.6, 0), 8.0, 38, 1.5),
    "showcar_face": ([{"type": "hero", "name": "showcar", "pos": [0, 0, 0], "yaw": 0}], (2.2, 0.75, 0), 3.4, 14, 0.9),
    "paleis": (PALEIS, (0.0, 6.6, 0), 24.0, 62, 1.6),
    "paleis_deur": (PALEIS, (-1.0, 3.0, 0), 11.0, 72, 1.5),
    "paleis_top": (PALEIS, (0.0, 13.0, 0), 22.0, 70, 9.0),
    "loper": ([{"type": "loper", "pos": [0, 0, 0], "path": [[-3.6, -2.6], [-2.2, -1.2], [0.2, -0.6], [2.4, 0.4], [3.4, 2.6]], "wide": 1.9, "float": 0.045, "seed": 4}, {"type": "koord", "pos": [0, 0, 0], "posts": [[-2.6, 0.7], [-1.0, 1.1], [0.6, 1.5], [2.0, 2.5]], "down": [3], "slack": [2]},
               {"type": "statief", "pos": [1.3, 0, -2.0], "yaw": -20}, {"type": "statief", "pos": [2.9, 0, -1.4], "yaw": 40, "down": True}, {"type": "trapje", "pos": [0.4, 0, -2.4], "yaw": 15}, {"type": "trapje", "pos": [-1.0, 0, 2.2], "yaw": 70, "down": True}], (0, 0.45, 0), 6.6, 74, 1.7),
    "schijnwerper": ([{"type": "schijnwerper", "pos": [-0.9, 0, 0], "yaw": 24, "tilt": 22}, {"type": "schijnwerper", "pos": [1.4, 0, 0.4], "yaw": -60, "tilt": 40, "beam": 0, "down": True}], (0, 1.1, 0), 7.0, 66, 1.4),
    "koffers": ([{"type": "koffers", "pos": [0, 0, 0], "size": [5.0, 0.7, 1.4], "count": 11, "seed": 3}], (0, 0.3, 0), 5.0, 66, 1.4),
    "bar": ([{"type": "bar", "pos": [0, 0, 0], "size": [4.2, 1.12, 0.7]}], (0, 1.35, 0), 5.2, 70, 1.7),
    "kassahuisje": ([{"type": "kassahuisje", "pos": [0, 0, 0], "size": [2.2, 3.3, 2.2]}], (0, 1.6, 0), 6.0, 60, 1.6),
    "zaaldeur": ([{"type": "zaaldeur", "pos": [0, 0, 0], "size": [1.8, 2.4, 0.2], "film": 1.0, "hands": True}, {"type": "wandlamp", "pos": [1.9, 1.7, 0], "size": [0.5, 0.3, 0.25]}, {"type": "ezel", "pos": [-2.0, 0, 0.5], "size": [1.0, 2.1, 0.9], "yaw": 20}], (0, 1.45, 0), 5.4, 74, 1.55),
    "garderobe": ([{"type": "garderobe", "pos": [0, 0, 0], "size": [3.6, 1.05, 0.6]}], (0, 1.4, -0.4), 5.4, 74, 1.7),
    "grand_piano": ([{"type": "hero", "name": "grand_piano", "pos": [0, 0, 0], "yaw": 0}], (0, 0.75, 0), 4.6, 60, 1.5),
    "ladenkast": ([{"type": "ladenkast", "pos": [0, 0, 0], "size": [5.0, 3.5, 0.55], "name": "ANNO 1784"}], (0, 1.85, 0), 7.2, 74, 1.7),
    "ladenkast_dicht": ([{"type": "ladenkast", "pos": [0, 0, 0], "size": [5.0, 3.5, 0.55], "name": "ANNO 1784"}], (0.1, 2.2, 0), 3.0, 62, 1.75),
    "toonbank": ([{"type": "toonbank", "pos": [0, 0, 0], "size": [3.6, 1.0, 0.7]}], (0, 0.95, 0), 4.0, 64, 1.6),
    "vitrine": ([{"type": "vitrine", "pos": [0, 0, 0], "size": [2.5, 2.5, 0.42], "broken": [1]}, {"type": "laatjes", "pos": [0.2, 0, 1.4], "size": [2.4, 0.2, 1.0], "count": 4}, {"type": "doosjes", "pos": [0, 0, 1.3], "size": [2.6, 0, 1.4], "count": 34},
                 {"type": "ehbo_kast", "pos": [1.75, 1.3, -0.2], "size": [0.45, 0.55, 0.16]}], (0.1, 1.0, 0.4), 5.4, 70, 1.6),
    "leaves": ([{"type": "plane_tree", "pos": [0, -4.6, 0], "size": [0.4, 7.0, 0.4], "seed": 317, "depth": 4, "leaves": 5, "leaf_color": [0.4, 0.27, 0.07]}], (0, 1.0, 0), 5.0, 60, 1.5),
    "hek": ([{"type": "hek", "pos": [0, 0, 0], "yaw": 20, "size": [5.0, 1.1, 0.5], "down": [1], "ribbon": -2.0}], (0, 0.5, 0), 5.0, 60, 1.5),
    "feest": ([{"type": "feest", "pos": [0, 0, 0], "size": [3.0, 0.8, 1.4]}], (0, 0.95, 0), 4.0, 74, 1.6),
    "statue": ([{"type": "hero", "name": "statue_scholar", "pos": [0, 0, 0], "yaw": -90}], (0, 1.75, 0), 7.4, 60, 1.6),
    "terrace": ([{"type": "hero", "name": "bistro_chair", "pos": [-0.7, 0, 0.2], "yaw": 30}, {"type": "hero", "name": "patio_heater", "pos": [0.5, 0, -0.5], "yaw": 0}, {"type": "hero", "name": "life_vest", "pos": [-0.1, 0, 0.7], "yaw": 40},
                 {"type": "hero", "name": "bistro_chair", "pos": [0.9, 0, 0.4], "yaw": 200}], (0, 1.1, 0), 5.6, 60, 1.4),
    "monument": ([{"type": "monument", "pos": [0, 0, 0], "name": "THORBECKE", "size": [1.25, 5.3, 1.25]}, {"type": "mooring", "pos": [0.7, 1.9, 0.0], "to": [5.0, 1.0, -2.0], "round": 1.25, "post": [-0.7, 0.0]},
                  {"type": "hero", "name": "life_vest", "pos": [0.8, 0.64, 0.75], "yaw": 60, "size": [0.5, 0.6, 0.3]}], (0, 2.7, 0), 11.0, 66, 1.6),
    "bistro": ([{"type": "bistro", "pos": [0, 0, 0], "size": [0.7, 0.75, 0.7], "lit": True, "over": [1]}, {"type": "bistro", "pos": [1.6, 0, -0.8], "size": [0.7, 0.75, 0.7], "chairs": 2}], (0.4, 0.55, 0), 4.2, 60, 1.35),
    "parasol": ([{"type": "hero", "name": "parasol", "pos": [0, 0, 0], "yaw": 0}], (0, 1.2, 0), 8.0, 50, 1.7),
    "stucwerk": ([{"type": "stucwerk", "pos": [0, 0, 0.6], "size": [2.6, 0.2, 2.2]}, {"type": "zuil", "pos": [-1.7, 0, -1.6], "size": [0.44, 4.26, 0.44]}, {"type": "hero", "name": "fauteuil", "pos": [1.4, 0, -0.8]}], (0, 1.9, 0), 7.4, 74, 1.6),
    "hotelstoelen": ([{"type": "hero", "name": "fauteuil", "pos": [-1.5, 0, 0]}, {"type": "hero", "name": "clubstoel", "pos": [-0.3, 0, 0]}, {"type": "hero", "name": "koffer_leer", "pos": [0.9, 0, 0.5]}, {"type": "hero", "name": "chesterfield", "pos": [1.6, 0, -1.4]}, {"type": "hero", "name": "zuil_goud", "pos": [-2.6, 0, -1.2]}], (0, 0.9, 0), 7.0, 74, 1.6),
    "etalage": ([{"type": "hero", "name": f"pop_{q}", "pos": [-3.0 + 0.72 * i - 5.0 * (i > 6), 0, 0.0 - 1.4 * (i > 6)], "yaw": -90} for i, q in enumerate(("v1", "v2", "v3", "v4", "v5", "m1", "m3", "m4", "m5", "m6", "m7"))], (-0.6, 0.95, 0), 7.0, 74, 1.5),
    "parfumbar": ([{"type": "parfumbar", "pos": [0, 0, 0], "size": [3.0, 1.05, 2.4]}, {"type": "spiegellamp", "pos": [0.5, 1.05, 0.95], "yaw": 20}, {"type": "flesjes", "pos": [0.2, 0, 1.9], "size": [1.6, 0, 0.7]}], (0.1, 0.8, 0.8), 3.6, 66, 1.55),
    "watertrap": ([{"type": "watertrap", "pos": [3.4, 0, 0], "size": [1.0, 5.5, 2.5], "ceiling": 5.4}], (0, 1.6, 0), 9.5, 30, 1.6),
    "kledingrek": ([{"type": "kledingrek", "pos": [0, 0, 0], "size": [1.8, 1.7, 0.5]}, {"type": "hero", "name": "kassa_oud", "pos": [1.4, 0, 0.3], "yaw": -90}], (0, 0.9, 0), 4.0, 66, 1.5),
    "beeldschermen": ([{"type": "beeldschermen", "pos": [0, 0, 0], "size": [2.4, 2.05, 0.5], "grid": [4, 2], "dead": [2], "views": {"5": "game/assets/rooms/warenhuis/a_color.png"}}], (0, 1.4, 0), 3.6, 80, 1.5),
    "wacht": ([{"type": "wachtkast", "pos": [-0.75, 0, 0], "size": [1.0, 1.95, 0.45]}, {"type": "bureaustoel", "pos": [0.75, 0, 0.5], "yaw": 150, "coat": "hang_9"}], (0, 0.95, 0), 4.2, 66, 1.5),
    "draaiorgel": ([{"type": "draaiorgel", "pos": [0, 0, 0], "yaw": 0, "size": [3.3, 2.95, 1.25]}, {"type": "orgelboek", "pos": [0, 0, 0], "from": [1.5, 1.3, -0.5], "path": [[2.1, 0.3], [1.9, 1.3], [0.6, 1.9], [-1.4, 1.7], [-2.6, 2.6]]}], (0.1, 1.5, 0.4), 7.6, 74, 1.7),
    "hangers": ([{"type": "hero", "name": f"hang_{q}", "pos": [-2.4 + 0.7 * i, 0, 0], "yaw": 0} for i, q in enumerate((1, 2, 5, 6, 8, 9, 12, 13))], (0, 0.6, 0), 6.6, 74, 1.5),
    "kerstboom": ([{"type": "kerstboom", "pos": [-6.5, 0, 0], "yaw": 0, "size": [14.0, 1.0, 5.2]}], (-1.0, 1.0, 0.6), 11.0, 60, 1.7),
    "achterdeur": ([{"type": "achterdeur", "pos": [0, 0, 0], "yaw": 0, "size": [3.2, 5.0, 3.0], "brick": {"ph": "medieval_red_brick", "tint": [0.5, 0.43, 0.4]}}, {"type": "afzuigkanaal", "pos": [1.2, 0, 0], "yaw": 0, "size": [0.45, 5.0, 0.4]}, {"type": "bierfusten", "pos": [-2.0, 0, 0.6], "yaw": 0, "size": [1.3, 0.6, 0.9]}], (0, 1.3, 0), 5.2, 76, 1.6),
    "keuken": ([{"type": "hero", "name": "keuken", "pos": [0, 0, 0], "yaw": -90}], (0, 1.1, 0), 4.4, 74, 1.5),
    "barge": ([{"type": "hero", "name": "barge", "pos": [0, -1.0, 0], "yaw": 0}], (0, 1.4, 0), 27.0, 38, 4.0),
}


def shoot(name, out):
    props, at, far, az, high = SHOTS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for cache in (builders, kit):
        for v in vars(cache).values():
            if isinstance(v, dict) and v and all(isinstance(q, bpy.types.ID) for q in v.values() if q is not None) and any(v.values()):
                v.clear()
    import hero_props
    hero_props._LIB.clear()
    builders.FLOOD, builders.OUTDOOR = 0.35, True
    hole = next((q["size"] for q in props if q["type"] in ("kuil", "metromond")), None)       # (it brings its own piece of road)
    for k, (lo, hi) in enumerate([([-14, -14], [14, 14])] if not hole else [([-14, -14], [-hole[0] / 2, 14]), ([hole[0] / 2, -14], [14, 14]), ([-hole[0] / 2, -14], [hole[0] / 2, -hole[2] / 2]), ([-hole[0] / 2, hole[2] / 2], [hole[0] / 2, 14])]):
        manor.sunk(f"road{k}", lo, hi, -0.016, 0.014, builders.material({"ph": "herringbone_brick", "tint": [0.62, 0.6, 0.62], "wet": 0.9, "puddles": 0.0}))
        builders.box_aabb("film", (lo[0], -0.02, lo[1]), (hi[0], 0.0, hi[1]), builders.material({"manor": "film", "tint": [0.42, 0.4, 0.31], "ripple": 0.09, "rain": 1.0, "rough": 0.03, "mud": 0.06}))
    for p in props:
        if p["type"] == "facade":                # (a whole front: street.py's own keys)
            import street
            street.facade(dict(p), random.Random(p.get("seed", 1)))
            continue
        builders.build_prop(dict(p), 8.0)
    sc = bpy.context.scene
    w = bpy.data.worlds.new("night")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.024, 0.034, 1)
    sc.world = w
    R = far / 7.0
    for pos, col, power, size in (((-5 * R, -5.5 * R, 5 * R), (0.72, 0.86, 1.0), 1500 * R * R, 0.5 * R), ((5 * R, 5 * R, 2.6 * R), (1.0, 0.62, 0.32), 420 * R * R, 0.6 * R), ((-6 * R, 6 * R, 6 * R), (0.5, 0.6, 0.9), 160 * R * R, 4 * R)):
        L = bpy.data.lights.new("lamp", "AREA")
        L.energy, L.color, L.size = power, col, size
        o = bpy.data.objects.new("lamp", L)
        sc.collection.objects.link(o)
        o.location = (pos[0], -pos[1], pos[2])
        o.rotation_euler = (Vector((at[0], -at[2], at[1])) - o.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.cameras.new("lens")
    cam.angle = math.radians(38)
    co = bpy.data.objects.new("lens", cam)
    sc.collection.objects.link(co)
    a = math.radians(az)
    co.location = (at[0] + far * math.cos(a), -(at[2] + far * math.sin(a)), high)
    co.rotation_euler = (Vector((at[0], -at[2], at[1])) - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 20, True
    sc.render.resolution_x, sc.render.resolution_y = 960, 600
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.7
    sc.render.filepath = str(Path(out) / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print(f"[studio] {name}")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    for nm in args[1:] or SHOTS:
        shoot(nm, args[0])
