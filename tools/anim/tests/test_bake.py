# damned_waters/tools/anim/tests/test_bake.py
# Purpose: the motion-capture bake (tools/anim): a BVH is read and posed as written, angles come back
# from the rig's rotations exactly, the capture's turns read correctly for a rig facing the other
# way, the mirrored loop is symmetric, and setting the average lean leaves the legs swinging as
# they did. Synthetic data: no dataset needed.
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bake_mocap  # noqa: E402
import bvh  # noqa: E402

TINY = """HIERARCHY
ROOT Hips
{
 OFFSET 0 0 0
 CHANNELS 6 Xposition Yposition Zposition Yrotation Xrotation Zrotation
 JOINT LeftHip
 {
  OFFSET 10 0 0
  CHANNELS 3 Yrotation Xrotation Zrotation
  JOINT LeftKnee
  {
   OFFSET 0 -40 0
   CHANNELS 3 Yrotation Xrotation Zrotation
   End Site
   {
    OFFSET 0 -40 0
   }
  }
 }
}
MOTION
Frames: 2
Frame Time: 0.5
0 90 0 0 0 0 0 0 0 0 0 0
0 90 10 0 0 0 0 30 0 0 0 0
"""


def _ankle(rows, col, side, s):
    """Where a leg's ankle and knee are, from the pelvis (the rig's axes)."""
    at = lambda n: bake_mocap.from_euler_yxz(rows[:, col[n]:col[n] + 3])  # noqa: E731
    P, flip = at("J_PELVIS"), np.array([s, 1, 1])
    T = P @ at(f"J_HIP_{side}")
    S = T @ at(f"J_KNE_{side}")
    knee = P @ np.array([bake_mocap.HIP * s, 0, 0]) + T @ (bake_mocap.THIGH * flip)
    return knee + S @ (bake_mocap.SHIN * flip), knee


class BakeTests(unittest.TestCase):
    def test_a_bvh_is_read_and_posed_as_written(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "tiny.bvh"
            p.write_text(TINY)
            m = bvh.read(p)
            self.assertEqual([j.name for j in m.joints], ["Hips", "LeftHip", "LeftKnee"])
            self.assertAlmostEqual(m.frame_time, 0.5)
            G, P = bvh.forward_kinematics(m)
            np.testing.assert_allclose(P[0, 2], [10, 50, 0], atol=1e-9)        # standing: the knee 40 below the hip
            # frame 2: the hip turned 30 degrees about +x, which swings a hanging leg toward -z (back,
            # for the capture facing +z: the rig, facing -z, reads it as forward with x flipped)
            np.testing.assert_allclose(P[1, 2], [10, 90 - 40 * math.cos(math.radians(30)), 10 - 40 * math.sin(math.radians(30))], atol=1e-9)

    def test_angles_come_back_from_the_rigs_rotation(self):
        rng = np.random.default_rng(3)
        e = rng.uniform(-1.2, 1.2, size=(50, 3))
        np.testing.assert_allclose(bake_mocap.euler_yxz(bake_mocap.from_euler_yxz(e)), e, atol=1e-9)

    def test_a_turn_seen_from_the_rig_facing_the_other_way(self):
        # Seen from behind (a half turn about y), a swing about x or z is the opposite one; about y the same.
        A = bake_mocap.A
        for axis, e_src, e_rig in ((bvh.rx, [0.3, 0, 0], [-0.3, 0, 0]), (bvh.ry, [0, 0.3, 0], [0, 0.3, 0]), (bvh.rz, [0, 0, 0.3], [0, 0, -0.3])):
            R = bake_mocap.from_euler_yxz(np.array(e_src))
            np.testing.assert_allclose(bake_mocap.euler_yxz(A @ R @ A), e_rig, atol=1e-9)

    def test_the_mirrored_loop_is_symmetric(self):
        n, cols = 64, 3 + 3 * len(bake_mocap.JOINTS)
        rng = np.random.default_rng(5)
        rows = rng.normal(0, 0.2, size=(n, cols))
        sym = bake_mocap.symmetric(rows)
        names = [j for j, _ in bake_mocap.JOINTS]
        hl, hr = 3 + 3 * names.index("J_HIP_L"), 3 + 3 * names.index("J_HIP_R")
        # The right hip now does what the left did half a loop before, its y and z turned round.
        np.testing.assert_allclose(sym[:, hr:hr + 3], np.roll(sym[:, hl:hl + 3], -n // 2, axis=0) * [1, -1, -1], atol=1e-12)
        np.testing.assert_allclose(sym[:, 0], -np.roll(sym[:, 0], -n // 2), atol=1e-12)   # the pelvis sways one way, then the other

    def test_a_knee_is_a_hinge_that_points_the_way_he_goes(self):
        # A run as the actor's skeleton has it: thighs turned out, knees bending askew.
        n, ph = 32, np.linspace(0, 2 * np.pi, 32, endpoint=False)
        rows = np.zeros((n, 3 + 3 * len(bake_mocap.JOINTS)))
        col = {k: 3 + 3 * i for i, (k, _) in enumerate(bake_mocap.JOINTS)}
        for side, s, at in (("L", 1, 0.0), ("R", -1, np.pi)):
            rows[:, col[f"J_HIP_{side}"]:][:, :3] = np.stack([0.4 + 0.4 * np.sin(ph + at), s * np.full(n, 0.33), s * np.full(n, 0.2)], 1)
            rows[:, col[f"J_KNE_{side}"]:][:, :3] = np.stack([-0.9 + 0.5 * np.cos(ph + at), s * 0.3 * np.sin(ph), s * 0.2 * np.cos(ph)], 1)
        ankle = lambda r, side, s: _ankle(r, col, side, s)  # noqa: E731
        new = bake_mocap.hinged(rows, 0.05)
        for side, s in (("L", -1), ("R", 1)):
            was, now = ankle(rows, side, s), ankle(new, side, s)
            np.testing.assert_allclose(now[0][:, 1:], was[0][:, 1:], atol=0.004)            # the foot goes the same way, fore and aft and up
            self.assertAlmostEqual(float((s * now[0][:, 0]).mean()), 0.05, delta=0.004)      # close to his middle line
            knee, foot = now[1], now[0]
            self.assertLess(np.abs(s * knee[:, 0] - 0.5 * (bake_mocap.HIP + s * foot[:, 0])).max(), 0.05)      # and the knee between the two, not out to the side
            self.assertGreater(np.abs(s * was[1][:, 0] - 0.5 * (bake_mocap.HIP + s * was[0][:, 0])).max(), 0.05)
            pin = bake_mocap.from_euler_yxz(new[:, col[f"J_KNE_{side}"]:][:, :3])[:, 0, 0]
            self.assertGreater(pin.min(), math.cos(math.radians(5)))                         # a hinge: its pin stays across the leg
        np.testing.assert_allclose(bake_mocap.hinged(new, 0.05)[:, :3 + 3 * 5], new[:, :3 + 3 * 5])
        with tempfile.TemporaryDirectory() as d:                                             # and what's baked is only ever done once
            p = Path(d) / "clips.inc"
            row = ", ".join(["0.10000f"] * rows.shape[1])
            p.write_text("// head\n" + "".join(f"\nconst float CLIP_{n.upper()}[] = {{\n" + f"    {row},\n" * 8 + "};\n" for n in bake_mocap.TRACK))
            self.assertEqual(bake_mocap.reset_legs(p), list(bake_mocap.TRACK))
            once = p.read_text()
            self.assertIn(bake_mocap.HINGED, once)
            self.assertEqual(bake_mocap.reset_legs(p), [])
            self.assertEqual(p.read_text(), once)

    def test_setting_the_lean_leaves_the_legs_where_they_swing(self):
        n, cols = 64, 3 + 3 * len(bake_mocap.JOINTS)
        rng = np.random.default_rng(7)
        rows = rng.normal(0, 0.2, size=(n, cols))
        out = bake_mocap.posture(rows, -8, -6)
        names = [j for j, _ in bake_mocap.JOINTS]
        c = {k: 3 + 3 * names.index(k) for k in names}
        trunk = out[:, c["J_PELVIS"]] + out[:, c["J_SPINE"]] + out[:, c["J_CHEST"]]
        self.assertAlmostEqual(float(trunk.mean()), math.radians(-8), places=9)
        gaze = trunk + out[:, c["J_NECK"]] + out[:, c["J_HEAD"]]
        self.assertAlmostEqual(float(gaze.mean()), math.radians(-6), places=9)
        for hip in ("J_HIP_L", "J_HIP_R"):   # pelvis + hip (the leg's swing in the world) unchanged
            np.testing.assert_allclose(out[:, c["J_PELVIS"]] + out[:, c[hip]], rows[:, c["J_PELVIS"]] + rows[:, c[hip]], atol=1e-12)
        np.testing.assert_allclose(np.diff(out, axis=0), np.diff(rows, axis=0), atol=1e-12)   # the motion itself untouched


class ArmsAndFaces(unittest.TestCase):
    def _col(self):
        return {n: 3 + 3 * k for k, (n, _) in enumerate(bake_mocap.JOINTS)}

    def test_squared_he_faces_where_he_goes_and_moves_as_before(self):
        rng = np.random.default_rng(1)
        rows = rng.normal(0, 0.05, (64, 3 + 3 * len(bake_mocap.JOINTS))) + 0.2
        r, col = bake_mocap.square(rows), self._col()
        face = sum(r[:, col[n] + 1] for n in ("J_PELVIS", "J_SPINE", "J_CHEST", "J_NECK", "J_HEAD"))
        self.assertAlmostEqual(face.mean(), 0, places=9)
        self.assertAlmostEqual(sum(r[:, col[n] + 2] for n in ("J_PELVIS", "J_SPINE", "J_CHEST")).mean(), 0, places=9)
        np.testing.assert_allclose(np.diff(r[:, col["J_NECK"]:col["J_NECK"] + 3], axis=0), np.diff(rows[:, col["J_NECK"]:col["J_NECK"] + 3], axis=0), atol=1e-12)

    def test_a_loop_mirrored_twice_is_itself(self):
        rows = np.random.default_rng(2).normal(0, 0.3, (64, 3 + 3 * len(bake_mocap.JOINTS)))
        np.testing.assert_allclose(bake_mocap.mirrored(bake_mocap.mirrored(rows)), rows, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
