# damned_waters/tools/dev/tests/test_motion_report.py
# Purpose: tests for motion_report.py: a foot in the air doesn't slide, one on the ground does, a steady joint isn't jerked and a snapped one is.
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import motion_report as mr  # noqa: E402


class Feet(unittest.TestCase):
    def test_only_a_foot_on_the_ground_slides(self):
        ankle = np.array([[0, 0.10, 0], [0, 0.10, 0.01], [0, 0.20, 0.10], [0, 0.20, 0.20], [0, 0.10, 0.30], [0, 0.10, 0.32]])
        np.testing.assert_allclose(mr.slides(ankle), [0, 0.01, 0, 0, 0, 0.02], atol=1e-9)


class Jerks(unittest.TestCase):
    def test_steady_is_smooth_and_a_snap_is_not(self):
        at = np.zeros((20, 3))
        at[:, 0] = np.arange(20) * 0.02
        self.assertLess(mr.jerks(at).max(), 1e-6)
        at[10:, 0] += 0.1
        self.assertAlmostEqual(mr.jerks(at).max(), 6.0, places=5)


class Muzzle(unittest.TestCase):
    def test_a_barrel_at_his_own_foot_is_caught_and_one_past_it_is_not(self):
        n = np.zeros((1, 3))
        at = {"hip_l": n + [-0.1, 0.95, 0], "knee_l": n + [-0.1, 0.5, 0], "ankle_l": n + [-0.1, 0.1, 0],
              "hip_r": n + [0.1, 0.95, 0], "knee_r": n + [0.1, 0.5, 0], "ankle_r": n + [0.1, 0.1, 0], "muzzle": n + [0.1, 1.0, -0.5]}
        down = lambda v: np.array([v]) / np.linalg.norm(v)  # noqa: E731
        at["bore"] = down([0, -0.9, 0.5])                   # back at the right shin
        self.assertLess(mr.own_legs(at, np.array([0]))[0], 0)
        self.assertEqual(mr.own_legs(at, np.array([-1]))[0], np.inf)
        at["bore"] = down([0, -0.6, -0.8])                  # at the ground ahead
        self.assertGreater(mr.own_legs(at, np.array([0]))[0], 0.2)


if __name__ == "__main__":
    unittest.main()
