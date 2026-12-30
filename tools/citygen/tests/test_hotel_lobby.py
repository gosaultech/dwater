# damned_waters/tools/citygen/tests/test_hotel_lobby.py
# Purpose: the lobby of the Grand Hotel de Keizerskroon (tools/citygen/hotel_lobby.py): the way from the door to the desk, the lift, the
# luggage and the foot of the stairs is open, nobody gets behind the desk, into the lift or up the stairs, a camera has him all the way.
import copy
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import hotel_lobby  # noqa: E402, F401
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("hotel_lobby", "from_street")


class HotelLobbyTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_nobody_gets_behind_the_desk_or_up_the_stairs_or_out_through_the_lift(self):
        for x, z in ((11.3, 8.2), (9.0, 14.0), (6.0, -0.4)):
            self.assertFalse(W.near(x, z, 0.4), (x, z))
        self.assertNotIn("door", [o["kind"] for o in W.made["walls"]["north"]["openings"]])

    def test_as_many_keys_are_gone_as_there_are_guests_upstairs(self):
        (keys,) = [p for p in W.made["props"] if p["type"] == "sleutelkast"]
        self.assertEqual(keys["gone"], 14)
        self.assertIn("Fourteen", next(i["text"] for i in W.made["interactables"] if i["id"] == "keys"))

    def test_the_chandelier_lies_under_the_hole_it_left(self):
        c, m = W.made["manor"]["ceiling"], W.made["bounds"]["max"]
        rose = [(k + 0.5) * m[i] / c["grid"][i] for i, k in enumerate(c["torn"])]
        (fallen,) = [p for p in W.made["props"] if p["type"] == "kristallen"]
        self.assertLess(math.hypot(fallen["pos"][0] - rose[0], fallen["pos"][2] - rose[1]), 0.5)

    def test_every_free_column_stands_where_two_beams_cross_and_stops_him(self):
        c, m = W.made["manor"]["ceiling"], W.made["bounds"]["max"]
        free = [p for p in W.made["props"] if p["type"] == "zuil" and not p.get("half")]
        self.assertGreaterEqual(len(free), 2)
        for p in free:
            for i, v in enumerate((p["pos"][0], p["pos"][2])):
                self.assertAlmostEqual(v / (m[i] / c["grid"][i]) % 1.0, 0.0, places=6)
            self.assertFalse(W.near(p["pos"][0], p["pos"][2], 0.4))

    def test_the_lift_can_be_seen_past_the_columns(self):
        """From view a: nothing that stands up to the ceiling is in line with it."""
        (x, _, z), lift = W.made["shots"][0]["pos"], hotel_lobby.LIFT
        for p in W.made["props"]:
            if p["type"] == "zuil" and not p.get("half"):
                px, _, pz = p["pos"]
                if pz < z:
                    across = x + (lift - x) * (z - pz) / z          # where the line to the lift is, at the column's depth
                    self.assertGreater(abs(px - across), 0.9)

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.01 * len(W.way), W.lost()[:12])

    def test_he_stands_big_enough_in_every_picture(self):
        for c, (least, middle) in W.tall().items():
            self.assertGreater(least, 0.11, c)
            self.assertGreater(middle, 0.17, c)

    def test_the_dead_are_where_they_can_be_seen(self):
        self.assertEqual(W.bodies(), [])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
