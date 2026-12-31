# damned_waters/tools/citygen/tests/test_badkamer.py
# Purpose: the bathroom under the roof (tools/citygen/badkamer.py): the way to the bath is open, the wet feet walk where he can and stop at
# the bath, the light comes in through the roof light and lands on the water, a camera has him all the way.
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import badkamer  # noqa: E402
import canal_house  # noqa: E402
from walked import Walk  # noqa: E402

W = Walk("badkamer", "from_landing")


class BadkamerTests(unittest.TestCase):
    def test_everything_he_needs_is_in_reach(self):
        self.assertEqual(W.out_of_reach(), [])

    def test_the_wet_feet_go_to_the_bath_and_stop(self):
        (path,) = [p["path"] for p in W.made["props"] if p["type"] == "voetsporen"]
        for x, z in path:
            self.assertTrue(W.near(x, z, 0.4), (x, z))
        self.assertLess(abs(path[-1][0] - badkamer.BATH[0]), 0.75)

    def test_the_light_comes_through_the_roof_onto_the_water(self):
        lamp = W.made["lights"][0]
        p, a = lamp["pos"], lamp["look_at"]
        roof = lambda x: badkamer.EAVE + (badkamer.H - badkamer.EAVE) * (badkamer.W - x) / (badkamer.W / 2)
        on = min((tuple(p[k] + (a[k] - p[k]) * t / 500 for k in range(3)) for t in range(501)), key=lambda q: abs(q[1] - roof(q[0])))
        self.assertLess(abs(on[2] - badkamer.GLASS["center"]), 0.1)
        self.assertLess(abs(a[0] - badkamer.BATH[0]), 0.3)

    def test_a_camera_has_him_at_every_step(self):
        self.assertEqual(W.unseen(), [])
        self.assertLessEqual(len(W.lost()), 0.02 * len(W.way), W.lost()[:12])

    def test_no_camera_stands_in_anything(self):
        self.assertEqual(W.buried_cameras(), [])

    def test_run_twice_it_is_the_same(self):
        self.assertEqual(json.dumps(canal_house.make(copy.deepcopy(W.made))), json.dumps(W.made))


if __name__ == "__main__":
    unittest.main()
