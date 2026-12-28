# damned_waters/tools/dev/tests/test_pictures.py
# Purpose: the two checks a new street's pictures go through: cameras.py says what the citygen tests say, only faster, and its nudge finds
# him without crossing the road; beside.py puts the approved picture on top, at the same size, and tells a flat picture from a lit one.
import random
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import beside  # noqa: E402
import cameras  # noqa: E402
from test_canal_house import framed  # noqa: E402

CAM = {"id": "a", "pos": [0.0, 1.8, 12.0], "look_at": [0.0, 1.6, 0.0], "fov": 44, "zone": {"min": [-4, 0], "max": [4, 8]}}


class CameraTests(unittest.TestCase):
    def test_it_says_what_the_layout_tests_say(self):
        r = random.Random(4)
        spots = np.array([(r.uniform(-14, 14), r.uniform(-20, 14)) for _ in range(400)])
        self.assertEqual([bool(b) for b in cameras.lost(CAM, spots)], [not framed(CAM, x, z) for x, z in spots])

    def test_the_nudge_finds_him_and_stays_near(self):
        spots = np.array([(x, z) for x in np.arange(-4.6, 4.7, 0.5) for z in np.arange(0, 7.6, 0.5)])
        self.assertGreater(cameras.lost(CAM, spots).sum(), 0)
        q = cameras.nudge(CAM, spots)
        self.assertEqual(cameras.lost(q, spots).sum(), 0)
        self.assertLess(float(np.linalg.norm(np.array(q["pos"]) - CAM["pos"])), 3.0)

    def test_it_knows_how_far_off_a_camera_stands(self):
        self.assertAlmostEqual(cameras.off(CAM), 8.04, 2)


class BesideTests(unittest.TestCase):
    def test_the_approved_one_is_on_top_at_the_same_size(self):
        out = beside.pair(Image.new("RGB", (64, 36), (200, 0, 0)), Image.new("RGB", (2048, 1152), (0, 200, 0)))
        self.assertEqual(out.size, (1280, 1448))
        self.assertEqual((out.getpixel((600, 300)), out.getpixel((600, 1100))), ((0, 200, 0), (200, 0, 0)))

    def test_it_can_tell_flat_grey_from_light_and_dark(self):
        flat = beside.look(Image.new("RGB", (640, 360), (60, 60, 62)))
        a = np.zeros((360, 640, 3), np.uint8)
        a[:, 420:] = (235, 180, 120)
        lit = beside.look(Image.fromarray(a))
        self.assertGreater(lit["contrast"], flat["contrast"] + 0.2)
        self.assertGreater(flat["middling grey"], 0.9)
        self.assertLess(lit["middling grey"], 0.1)


if __name__ == "__main__":
    unittest.main()
