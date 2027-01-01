# damned_waters/tools/dev/tests/test_standard.py
# Purpose: the gates every place goes through (tools/dev/standard.py): every place passes every one, and each
# gate catches what it is there for.
import copy
import json
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import standard  # noqa: E402

PARLOUR = json.loads((standard.ROOMS / "voorkamer.json").read_text())


def failed(spec, outdoors=False):
    return [g.say for g in standard.plan(spec, outdoors) if not g.ok]


class Approved(unittest.TestCase):
    def test_every_approved_place_passes_every_gate(self):
        for r in standard.APPROVED:
            gates, views = standard.measure(r)
            self.assertGreater(len(views), 1, r)
            self.assertEqual([g.say for g in gates if not g.ok], [], r)

    def test_no_old_rooms_are_left(self):
        """Every room is approved, or named here as waiting for the user's word (and passes the gates all the same)."""
        waiting = {"politiepost", "metro_rokin", "nieuwe_kerk", "hotel_bar", "badkamer"}
        self.assertEqual({p.stem for p in standard.ROOMS.glob("*.json")} - set(standard.APPROVED), waiting)
        for r in waiting:
            self.assertEqual([g.say for g in standard.measure(r)[0] if not g.ok], [], r)


class Plan(unittest.TestCase):
    def test_a_camera_in_the_corner_of_the_ceiling(self):
        s = copy.deepcopy(PARLOUR)
        for c in s["shots"]:
            c["pos"][1], c["look_at"][1] = 3.7, 0.4
        self.assertEqual(failed(s), ["the lens at eye height", "looking across, not down"])

    def test_one_high_view_on_purpose_is_allowed(self):
        s = copy.deepcopy(PARLOUR)
        s["shots"][2]["pos"][1] = 4.4
        self.assertEqual(failed(s), [])

    def test_a_lit_ceiling(self):
        s = copy.deepcopy(PARLOUR)
        s["lights"] = [{"kind": "area", "pos": [3, 3.3, 3], "blender_power": 90}]
        self.assertEqual(failed(s), ["one hard main light", "soft light only fills"])

    def test_a_dry_room_nobody_was_in(self):
        s = copy.deepcopy(PARLOUR)
        s.pop("flood")
        s["interactables"] = []
        self.assertEqual(failed(s), ["the water was here", "something to read in it"])


class Pictures(unittest.TestCase):
    def _view(self, near_left, warm=True, cold=True):
        a = np.full((90, 160, 3), 6, np.uint8)
        a[10:60, 20:60] = (210, 150, 80) if warm else (150, 150, 150)
        a[10:60, 90:130] = (90, 130, 200) if cold else (150, 150, 150)
        d = np.full((180, 320), 12.0, np.float32)
        if near_left:
            d[:, :70] = 1.5
        return standard.picture(Image.fromarray(a), d, False)

    def test_an_empty_foreground_is_caught(self):
        bad = {g.say: g.ok for g in standard.pictures({"a": self._view(False), "b": self._view(True)}, False)}
        self.assertFalse(bad["something within 3 m of the lens"])
        self.assertTrue({g.say: g.ok for g in standard.pictures({"b": self._view(True)}, False)}["something within 3 m of the lens"])

    def test_one_colour_of_light_is_caught(self):
        ok = lambda **k: {g.say: g.ok for g in standard.pictures({"a": self._view(True, **k)}, False)}["warm meets cold"]  # noqa: E731
        self.assertTrue(ok())
        self.assertFalse(ok(cold=False))
        self.assertFalse(ok(warm=False))


if __name__ == "__main__":
    unittest.main()
