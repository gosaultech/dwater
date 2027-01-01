# damned_waters/tools/citygen/tests/test_catastrophe.py
# Purpose: the catastrophe pass (catastrophe.py) tells each street's story without getting in his
# way: the derailed tram stays off the lanes he walks, the big debris too, everything stands on open
# floor, nothing by a lens hides him from any shot; it runs twice to the same street and leaves the
# streets with no story yet alone; every decal it names is the one decals.py will draw.
import copy
import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "assets"))
import barricades  # noqa: E402
import cameras  # noqa: E402
import canal_cellars  # noqa: E402, F401  (adds the basement to its makers)
import by_hand  # noqa: E402
import catastrophe  # noqa: E402
import decals  # noqa: E402

ROOMS = Path(__file__).resolve().parents[3] / "game" / "data" / "rooms"
BY_HAND = set(by_hand.ROOMS)    # rooms laid out by hand after this pass: it would no longer leave them as they are
FX = {"fire", "film", "blaze", "smoke", "sparks", "strobe", "flash", "flicker", "screen"}      # what engine/src/game_fx.cpp plays


def room(rid):
    return json.loads((ROOMS / f"{rid}.json").read_text())


def in_lane(x, z, rid, grow=0.0):
    return any(x0 - grow < x < x1 + grow and z0 - grow < z < z1 + grow for x0, z0, x1, z1 in barricades.LANES.get(rid, []))


class Catastrophe(unittest.TestCase):
    def test_it_runs_twice_to_the_same_street_and_leaves_the_others(self):
        for rid in sorted((catastrophe.ACTIVE | catastrophe.AUTO) - BY_HAND):
            spec = room(rid)
            again = catastrophe.slumped(catastrophe.foreground(cameras.apply(catastrophe.leavings(barricades.apply(catastrophe.apply(copy.deepcopy(spec)))))))
            self.assertEqual(json.dumps(spec, sort_keys=True), json.dumps(again, sort_keys=True), rid)
        other = room("voorkamer")   # (the canal house: no story, ever)
        self.assertEqual(json.dumps(catastrophe.apply(copy.deepcopy(other)), sort_keys=True), json.dumps(other, sort_keys=True))
        self.assertNotIn("fx", other)

    def test_a_derailed_tram_stands_in_sections_from_the_rails_out(self):
        """(On a street of the test's own: the Rokin, where it stood, is laid out by hand now.)"""
        tram = {"type": "tram", "pos": [12.0, 0.0, 50.0], "yaw": 90, "size": [29.0, 3.4, 2.4]}
        spec = {"id": "rokin_zuid", "props": [tram]}
        props, _, _ = catastrophe.rokin_zuid(spec)
        self.assertFalse(tram.get("collide", True))   # (its sections stand in for it)
        secs = catastrophe.tram_sections(tram, True)
        self.assertEqual(len(secs), 5)                # (the Amsterdam car's five)
        self.assertAlmostEqual(secs[0][0], 12.0, places=3)      # the back still on the rails
        off = [abs(x - 12.0) for x, _, _, _ in secs]
        self.assertEqual(off, sorted(off))            # each further off them than the one behind it
        self.assertGreater(off[-1], 2.0)
        for (x0, z0, _, a), (x1, z1, _, b) in zip(secs, secs[1:]):
            self.assertLess(math.hypot(x1 - x0, z1 - z0), (a + b) / 2 + 1.5)      # and still coupled to it
        sections = [p for p in props if p["type"] == "tram_section"]
        self.assertEqual(len(sections), 5)
        self.assertTrue(all(p.get("collide", True) for p in sections))

    def test_what_the_night_left_lies_where_it_has_a_reason(self):
        """Not a scatter: on open floor, nothing on anything else, no street litter indoors, nothing put
        by a lens for its own sake, and every bin by a lamp or against something the water hit."""
        street = {"ph:bark_debris_01", "ph:dry_branches_medium_01", "ph:old_tyre", "ph:compost_bag_02", "ph:cement_bag"}
        for rid in sorted(catastrophe.DRESSED - BY_HAND):
            spec = room(rid)
            xs, zs, ok = cameras.open_floor({**spec, "props": [p for p in spec["props"] if not p.get("catastrophe")]})
            left = [p for p in spec["props"] if p.get("catastrophe_drift")]
            self.assertFalse([p for p in spec["props"] if p.get("catastrophe_fg")], rid)
            if spec.get("outdoor"):
                self.assertTrue(left, rid)
            stops = [(p["pos"][0], p["pos"][2], p["size"][0] / 2, p["size"][2] / 2, math.radians(p.get("yaw", 0.0)))
                     for p in spec["props"] if p["type"] in catastrophe.STOPS and "size" in p]
            lamps = (spec.get("outdoor") or {}).get("lamps", [])
            for n, p in enumerate(left):
                x, _, z = p["pos"]
                i = int(np.argmin(np.abs(xs - x)))
                k = int(np.argmin(np.abs(zs - z)))
                self.assertTrue(ok[max(i - 1, 0):i + 2, max(k - 1, 0):k + 2].any(), (rid, p))   # (against a thing: its spot rounds into the next cell)
                for q in left[n + 1:]:
                    self.assertGreater(math.hypot(x - q["pos"][0], z - q["pos"][2]), 0.35, (rid, p, q))
                if not spec.get("outdoor"):
                    self.assertNotIn(p["model"], street, (rid, p))
                if p["model"] == "ph:metal_trash_can" or p["model"] in catastrophe.BINS:
                    by_lamp = any(math.hypot(x - lx, z - lz) < 1.6 for lx, lz in lamps)
                    by_stop = any(cameras._in_box(np.array([x]), np.array([z]), b, 1.6)[0] for b in stops)
                    self.assertTrue(by_lamp or by_stop, (rid, p))

    def test_nothing_by_a_lens_hides_him(self):
        for rid in sorted(catastrophe.ACTIVE | catastrophe.AUTO):
            spec = room(rid)
            fg = [p for p in spec["props"] if p.get("catastrophe_fg")]
            for p in fg:
                self.assertFalse(in_lane(p["pos"][0], p["pos"][2], rid), p)
            box = [(p["pos"][0], p["pos"][2], 0.45, 0.45, 0.0, 0.0, 1.0, "fg") for p in fg]
            fx_, fz_, floor = cameras.floor_grid(spec)
            FX, FZ = np.meshgrid(fx_, fz_, indexing="ij")
            for s in spec["shots"]:
                (a, b), (c, d) = s["zone"]["min"], s["zone"]["max"]
                sel = floor & (FX >= a) & (FX <= c) & (FZ >= b) & (FZ <= d)
                pts = np.stack([FX[sel], np.full(sel.sum(), 1.45), FZ[sel]], axis=1)
                if len(pts) and box:
                    self.assertLessEqual(cameras._segment_hits(np.array(s["pos"], float), pts, box).mean(), 0.02, (rid, s["id"]))

    def test_the_dead_lie_in_the_street_not_in_a_wall(self):
        for rid in sorted((catastrophe.ACTIVE | catastrophe.AUTO) - BY_HAND):       # (those: walked.Walk.bodies)
            spec = room(rid)
            self.assertTrue(spec.get("dead"), rid)
            xs, zs, ok = cameras.open_floor(spec)
            (bx0, bz0), (bx1, bz1) = spec["bounds"]["min"], spec["bounds"]["max"]
            for b in spec["dead"]:
                x, y, z = b["pos"]
                if y < -0.5:   # (afloat: over the water, west of the quay)
                    self.assertLess(x, bx0 + 0.5, b)
                    continue
                self.assertTrue(bx0 < x < bx1 and bz0 < z < bz1, b)
                i = int(np.argmin(np.abs(xs - x)))
                k = int(np.argmin(np.abs(zs - z)))
                self.assertTrue(ok[max(i - 1, 0):i + 2, max(k - 1, 0):k + 2].any(), (rid, b))
                self.assertAlmostEqual(y, catastrophe.ground_y(spec, x, z), 3, (rid, b))   # on its pavement, not sunk in it

    def test_the_seated_dead_sit_against_a_wall_or_a_car_facing_away(self):
        seated = 0
        for rid in sorted((catastrophe.ACTIVE | catastrophe.AUTO) - BY_HAND):       # (those: walked.Walk.bodies)
            spec = room(rid)
            for b in [b for b in spec.get("dead", []) if b.get("sitting")]:
                seated += 1
                x, y, z = b["pos"]
                fx, fz = math.sin(math.radians(b["yaw"])), math.cos(math.radians(b["yaw"]))
                behind = (x - fx * 0.45, z - fz * 0.45)   # what its back rests on
                walls = [fa for fa in spec.get("outdoor", {}).get("facades", [])
                         if (fa.get("facing") in ("west", "east") and abs(behind[0] - fa["x"]) < 0.15 and fa["z0"] <= z <= fa["z1"])
                         or (fa.get("facing") in ("north", "south") and abs(behind[1] - fa["z"]) < 0.15 and fa["x0"] <= x <= fa["x1"])]
                cars = [p for p in spec["props"] if p["type"] in ("vehicle", "bus") and "size" in p and cameras._in_box(
                    np.array([behind[0]]), np.array([behind[1]]),
                    (p["pos"][0], p["pos"][2], p["size"][0] / 2, p["size"][2] / 2, math.radians(p.get("yaw", 0.0))), 0.15)[0]]
                self.assertTrue(walls or cars, (rid, b))
                self.assertTrue(catastrophe._seen(spec, x, y + 0.6, z), (rid, b))
        if not seated:
            self.skipTest("every room is laid out by hand")

    def test_its_decals_and_its_fx_are_ones_the_tools_know(self):
        for rid in sorted(catastrophe.ACTIVE | catastrophe.AUTO):
            spec = room(rid)
            for p in spec["props"]:
                if "decal" in p:
                    self.assertEqual(p["decal"]["id"], decals.decal_id(p["decal"]))
                    self.assertIn(p["decal"]["style"], decals.STYLES)
            kinds = [f["kind"] for f in spec.get("fx", [])]
            if rid in catastrophe.ACTIVE:   # (a hand-told street has its live effects; one told by rule has them where it left a beacon or a fire)
                self.assertTrue(kinds, rid)
            self.assertTrue(set(kinds) <= FX, kinds)


if __name__ == "__main__":
    unittest.main()
