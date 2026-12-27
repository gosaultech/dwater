# damned_waters/tools/citygen/tests/test_apotheek.py
# Purpose: Apotheek de Zwarte Kat (tools/citygen/apotheek_zwarte_kat.py): both ways round the counter open, everything in
# reach, a camera on every step; and its lettering (tools/art/apotheek.py) fits the drawers it goes on.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent), str(HERE.parents[2] / "art")]
import apotheek as lettering  # noqa: E402  (tools/art)
import apotheek_zwarte_kat  # noqa: E402, F401
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("apotheek", "from_street")


class ApotheekTests(unittest.TestCase):
    def test_he_can_go_round_the_counter_both_ways(self):
        for x, z in ((1.6, 2.6), (7.4, 2.6), (4.4, 1.4)):
            self.assertTrue(W.near(x, z, 0.4), (x, z))

    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLess(len(W.lost()), 0.01 * len(W.way), W.lost()[:12])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))

    def test_there_is_a_label_for_every_place_on_the_sheet(self):
        self.assertEqual(len(lettering.NAMES), lettering.COLS * lettering.ROWS)
        self.assertEqual(len(set(lettering.NAMES)), len(lettering.NAMES))
        self.assertTrue(lettering.POISON <= set(lettering.NAMES))
        built = (HERE.parents[2] / "blender" / "apotheek.py").read_text(encoding="utf-8")
        red = tuple(sorted(lettering.NAMES.index(n) for n in lettering.POISON))
        self.assertIn(f"RED = {red}", built)                 # (the builder knows which ones they are)
        self.assertEqual(len(lettering.MADE_UP), 12)


if __name__ == "__main__":
    unittest.main()
