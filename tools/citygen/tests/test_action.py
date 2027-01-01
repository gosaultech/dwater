# damned_waters/tools/citygen/tests/test_action.py
# Purpose: who attacks him and what he finds to fight them with (action.py): the spots still fit the rooms as they are laid out.
import copy
import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import action  # noqa: E402
import by_hand  # noqa: E402
import canal_house  # noqa: E402

SPOTS = json.loads(action.SPOTS.read_text(encoding="utf-8"))
ROOMS = {r: json.loads((canal_house.ROOMS / f"{r}.json").read_text(encoding="utf-8")) for r in by_hand.ROOMS}


class Action(unittest.TestCase):
    def test_every_planned_room_exists_and_has_its_spots(self):
        self.assertFalse(set(action.PLAN) - set(ROOMS))
        for room, plan in action.PLAN.items():
            got = SPOTS[room]
            self.assertEqual(len(got.get("enemies", [])), len(plan.get("roam", "")) + len(plan.get("lie", "")), room)
            self.assertEqual(len(got.get("find", [])), len(plan.get("find", [])), room)
            self.assertEqual([f["waves"] for f in got.get("fights", [])], [f["waves"] for f in plan.get("fights", [])], room)

    def test_no_storey_holds_more_than_the_game_lets_in(self):
        up = Counter()
        for r, s in ROOMS.items():
            up[s["storey"]] += sum(e["kind"] in action.KINDS.values() for e in s["enemies"]) + sum(len(w["who"]) for f in s.get("fights", []) for w in f["waves"])
        self.assertLessEqual(max(up.values()), action.MOST, up)
        self.assertGreater(sum(up.values()), 250)

    def test_there_is_one_canal_prince_and_he_keeps_the_train(self):
        where = [(r, f) for r, s in ROOMS.items() for f in s.get("fights", []) for w in f["waves"] if action.KINDS["p"] in w["who"]]
        self.assertEqual([r for r, _ in where], ["metro_centraal"])
        self.assertIn("board_train_4", where[0][1]["holds"])

    def test_what_a_fight_holds_is_in_the_room_and_it_says_why(self):
        for r, s in ROOMS.items():
            for f in s.get("fights", []):
                self.assertFalse(set(f.get("holds", [])) - {i["id"] for i in s["interactables"]}, r)
                self.assertEqual(bool(f.get("holds")), bool(f.get("hold_text")), r)

    def test_nobody_waits_in_a_doorway_and_no_bottle_shuts_one(self):
        for r, s in ROOMS.items():
            small = min(s["bounds"]["max"][0], s["bounds"]["max"][-1]) < 9
            for kind, spots, least in (("drowned", [(e["pos"][0], e["pos"][2]) for e in s["enemies"] if e.get("by") == "action"], 1.0 if small else 3.0),
                                       ("bottle", s.get("gas", []), 1.5)):
                for at in spots:
                    near = min(math.dist(at, (q["pos"][0], q["pos"][2])) for q in s["spawns"].values())
                    self.assertGreater(near, least, (r, kind, at))

    def test_twice_is_once(self):
        for r in ("dam", "metro_centraal", "gang"):
            once = action.apply(copy.deepcopy(ROOMS[r]), SPOTS)
            self.assertEqual(once, action.apply(copy.deepcopy(once), SPOTS), r)
            self.assertEqual(once, ROOMS[r], f"{r}: run build_city.py")

    def test_plenty_to_shoot_with(self):
        for r in action.PLAN:
            if action.crowd(r) > 6:
                lies = {i.get("item") for i in ROOMS[r]["interactables"] if i["kind"] == "pickup"}
                self.assertFalse({"handgun_ammo", "shotgun_shells"} - lies, r)


if __name__ == "__main__":
    unittest.main()
