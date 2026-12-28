# damned_waters/tools/characters/tests/test_posing.py
"""Purpose: the poses the set builder gives the game's people: joints turn about themselves, and take what hangs on them along."""
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
import dwc  # noqa: E402
import posing  # noqa: E402

CAST = HERE.parents[3] / "engine" / "assets" / "characters"


class Posing(unittest.TestCase):
    def setUp(self):
        self.ch = dwc.read(CAST / "woman_dress.dwc")
        self.rest = np.asarray(self.ch.joints, float)

    def at(self, joint, pose):
        i = posing.JOINTS.index(joint)
        R, t = posing.frames(self.rest, pose)
        return R[i] @ self.rest[i] + t[i]

    def test_the_joints_are_the_engine_s(self):
        import rig
        self.assertEqual(posing.JOINTS, rig.ENGINE_JOINTS)
        self.assertEqual(posing.PARENT, rig.ENGINE_PARENT)
        self.assertEqual(len(self.rest), len(posing.JOINTS))

    def test_no_pose_is_the_rest_pose(self):
        R, t = posing.frames(self.rest, {})
        p = self.ch.parts[0]
        np.testing.assert_allclose(posing.bend(p.pos, p.joints, p.weights, R, t), p.pos, atol=2e-3)

    def test_a_shoulder_turns_about_itself_and_takes_the_hand_along(self):
        up = {"sho_l": [("x", 90)]}
        np.testing.assert_allclose(self.at("sho_l", up), self.rest[posing.JOINTS.index("sho_l")], atol=1e-9)
        a, b = self.rest[posing.JOINTS.index("wri_l")], self.at("wri_l", up)
        self.assertGreater(b[1], a[1] + 0.3)                  # (the arm has come up...)
        self.assertLess(b[2], a[2] - 0.3)                     # (...and out in front of her: she faces -z)
        np.testing.assert_allclose(self.at("wri_r", up), self.rest[posing.JOINTS.index("wri_r")], atol=1e-9)

    def test_limbs_keep_their_length(self):
        pose = {"chest": [("y", 20)], "sho_r": [("x", 120), ("z", 15)], "elb_r": [("x", 40)]}
        i, j = (posing.JOINTS.index(n) for n in ("elb_r", "wri_r"))
        self.assertAlmostEqual(np.linalg.norm(self.at("elb_r", pose) - self.at("wri_r", pose)), np.linalg.norm(self.rest[i] - self.rest[j]), places=6)

    def test_a_joint_that_isn_t_there_is_said(self):
        with self.assertRaises(KeyError):
            posing.frames(self.rest, {"tail": [("x", 5)]})


if __name__ == "__main__":
    unittest.main()
