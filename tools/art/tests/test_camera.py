# damned_waters/tools/art/tests/test_camera.py
# Purpose: the guards' screens (tools/art/camera.py): the picture is grey and full of contrast whatever went in, the same frame every
# time, and its lens bows without losing the middle.
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import camera  # noqa: E402


class CameraTests(unittest.TestCase):
    def setUp(self):
        x = np.linspace(20, 60, 640)[None, :].repeat(480, 0)          # (a dim room)
        self.raw = Image.fromarray(np.stack([x, x * 0.5, x * 0.2], -1).astype(np.uint8))

    def test_a_dim_room_fills_the_screen_from_black_to_white(self):
        a = np.asarray(camera.frame(self.raw, "", ""))
        self.assertEqual((a.ndim, a.shape[::-1]), (2, camera.SIZE))
        self.assertGreater(int(np.percentile(a, 98)) - int(np.percentile(a, 2)), 150)

    def test_the_same_every_time(self):
        self.assertEqual(camera.frame(self.raw, "CAM 1", "23:41").tobytes(), camera.frame(self.raw, "CAM 1", "23:41").tobytes())

    def test_the_lens_keeps_the_middle_where_it_was(self):
        a = np.zeros((101, 101))
        a[50, 50] = 1.0
        self.assertGreater(camera.bowed(a)[50, 50], 0.95)


if __name__ == "__main__":
    unittest.main()
