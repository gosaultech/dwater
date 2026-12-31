# damned_waters/tools/dev/tests/test_hidden.py
"""Purpose: tools/dev/hidden.py tells a man in the open from a man behind something."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hidden  # noqa: E402

SHOT = {"pos": [0, 1.4, 0], "look_at": [0, 1.4, 10], "fov": 45}


class HiddenTests(unittest.TestCase):
    def test_nothing_in_between(self):
        self.assertEqual(hidden.seen_part(SHOT, np.full((90, 160), 50.0), 0.0, 8.0), 1.0)

    def test_behind_a_wall(self):
        self.assertEqual(hidden.seen_part(SHOT, np.full((90, 160), 5.0), 0.0, 8.0), 0.0)

    def test_behind_a_low_fence_his_head_shows(self):
        depth = np.full((90, 160), 50.0)
        depth[45:] = 5.0
        self.assertTrue(0.0 < hidden.seen_part(SHOT, depth, 0.0, 8.0) < 0.5)

    def test_left_and_right_are_told_apart(self):
        depth = np.full((90, 160), 50.0)
        depth[:, :80] = 5.0                     # a wall on the picture's left; looking to +z, +x lies on the left
        self.assertEqual((hidden.seen_part(SHOT, depth, 2.0, 8.0), hidden.seen_part(SHOT, depth, -2.0, 8.0)), (0.0, 1.0))


if __name__ == "__main__":
    unittest.main()
