# damned_waters/tools/characters/tests/test_faces.py
"""Purpose: his expressions (tools/characters/faces.py): a point goes with the skin it lies on and not with the skin behind it, a
mesh made finer keeps its shape and has no gaps, lids swing shut over the ball and never through it, and the shipped file holds
every move the engine knows."""
from __future__ import annotations

import re
import struct
import sys
import types
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
import faces  # noqa: E402

REPO = HERE.parents[3]


class Carrying(unittest.TestCase):
    def test_a_point_goes_with_the_skin_it_faces_like(self):
        V = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 0.001], [1, 0, 0.001], [0, 1, 0.001]], float)      # two lips, a millimetre apart
        N = np.array([[0, 0, -1]] * 3 + [[0, 0, 1]] * 3, float)
        tris = np.array([[0, 1, 2], [3, 4, 5]])
        P = np.array([[0.2, 0.2, 0.0008], [0.2, 0.2, 0.0002]])
        tri, w = faces.carry(P, np.array([[0, 0, -1.0], [0, 0, 1.0]]), V, N, tris, near=2)
        self.assertEqual(tri.tolist(), [0, 1])                                # each the one that looks its way, though the other is nearer
        np.testing.assert_allclose((V[tris[tri]] * w[..., None]).sum(1)[:, :2], P[:, :2], atol=1e-9)


class Finer(unittest.TestCase):
    def part(self):
        g = np.linspace(0, 0.03, 5)
        P = np.array([[x, y, 0.0] for y in g for x in g])
        q = [(r * 5 + c, r * 5 + c + 1, r * 5 + c + 6, r * 5 + c + 5) for r in range(4) for c in range(4)]
        T = np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))], np.uint16)
        n = len(P)
        return types.SimpleNamespace(pos=P, nrm=np.tile([0, 0, -1.0], (n, 1)), col=np.full((n, 4), 200, np.uint8), mat=np.full(n, 100, np.uint8), region=np.zeros(n, np.uint8),
                                     joints=np.tile(np.array([4, 5, 0, 0], np.uint8), (n, 1)), weights=np.tile([0.75, 0.25, 0, 0], (n, 1)), aux=None, uv=P[:, :2].copy(), tris=T)

    def test_it_keeps_its_shape_and_has_no_gaps(self):
        p = self.part()
        while faces.finer(p, [(np.array([0.015, 0.015, 0]), 0.012)], 0.003):
            pass
        a, b, c = (p.pos[p.tris[:, k].astype(int)] for k in range(3))
        self.assertAlmostEqual(float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2), 0.03 ** 2, places=9)
        self.assertGreater(len(p.pos), 60)
        E = np.sort(np.concatenate([p.tris[:, [0, 1]], p.tris[:, [1, 2]], p.tris[:, [2, 0]]]).astype(int), axis=1)
        u, n = np.unique(E, axis=0, return_counts=True)
        rim = lambda q: (np.abs(q[:, :2]) < 1e-9) | (np.abs(q[:, :2] - 0.03) < 1e-9)  # noqa: E731
        alone = u[n == 1]
        self.assertTrue((rim(p.pos[alone[:, 0]]) & rim(p.pos[alone[:, 1]])).any(1).all())         # an edge with one side is the sheet's own
        self.assertEqual(int(n.max()), 2)
        np.testing.assert_allclose(p.uv, p.pos[:, :2], atol=1e-9)
        np.testing.assert_allclose(p.weights.sum(1), 1, atol=1e-6)


class Lids(unittest.TestCase):
    def test_they_swing_shut_and_the_brow_stays(self):
        a, s = np.meshgrid(np.radians(np.r_[np.arange(-60, -14, 2), np.arange(16, 75, 2)]), np.radians(np.arange(-50, 51, 4)))
        a, s = a.ravel(), s.ravel()
        R = 0.0150
        P = R * np.stack([np.cos(a) * np.sin(s), np.sin(a), -np.cos(a) * np.cos(s)], -1)          # skin on the ball, open from -16 to +16 degrees
        up, low, _ = faces.lids(P, np.zeros(3), 0.0145)
        edge = (a > 0) & (a < np.radians(17)) & (np.abs(s) < 0.3)
        self.assertTrue((up[edge] > np.radians(24)).all())                     # the edge comes all the way down
        self.assertTrue((up[a > np.radians(66)] < np.radians(1)).all())        # the fold stays put
        self.assertTrue((low[a > 0] == 0).all() and (up[a < np.radians(-20)] == 0).all())
        t = -up[edge]
        y, z = P[edge, 1] * np.cos(t) - P[edge, 2] * np.sin(t), P[edge, 1] * np.sin(t) + P[edge, 2] * np.cos(t)     # (as character_face.cpp turns it)
        self.assertTrue((y < P[edge, 1] - 0.004).all())
        np.testing.assert_allclose(np.sqrt(P[edge, 0] ** 2 + y ** 2 + z ** 2), R, atol=1e-9)       # on the ball all the way


class Mouth(unittest.TestCase):
    def test_each_corner_gets_its_own_half(self):
        x = np.array([-0.02, -0.001, 0.0, 0.02])
        d = np.ones((4, 3))
        left, right = faces.half("smile_l", x, d), faces.half("smile_r", x, d)
        np.testing.assert_allclose(left + right, d)                                # together what it was
        self.assertEqual((left[0, 0], left[3, 0]), (1, 0))                          # (his left is -x)
        np.testing.assert_array_equal(faces.half("grimace", x, d), d)

    def test_points_on_one_spot_move_as_one(self):
        P = np.array([[0, 0, 0], [0, 0, 0], [0.01, 0, 0]], float)
        (d,) = faces.welded(P, np.array([[1, 0, 0], [0, 1, 0], [2, 2, 2]], float))
        np.testing.assert_allclose(d, [[0.5, 0.5, 0], [0.5, 0.5, 0], [2, 2, 2]])

    def test_only_the_lining_of_the_mouth_goes_in(self):
        q = np.array([[0.0, -0.074, -0.02]] * 2 + [[0.0, 0.0, -0.02]])
        N = np.array([[0, 0, -1.0], [0, 0, 1.0], [0, 0, 1.0]])
        d = faces.lining(q, N)
        np.testing.assert_allclose(d, [[0, 0, 0], [0, 0, 0.0025], [0, 0, 0]], atol=1e-9)


class Shipped(unittest.TestCase):
    def test_the_file_has_every_move_the_engine_knows(self):
        names = re.search(r"MOVE_NAME\[MOVES\] = \{(.*?)\};", (REPO / "engine/include/dw/face.hpp").read_text(), re.S).group(1)
        engine = set(re.findall(r'"(\w+)"', names))
        lids = {n for n in engine if n.startswith(("lid_", "squint_"))}
        self.assertEqual(set(faces.UNITS), engine - lids)                       # (the lids swing: they come after)
        b = (REPO / "engine/assets/characters/survivor.face").read_bytes()
        self.assertEqual(b[:4], b"DWF1")
        self.assertEqual(struct.unpack_from("<I", b, 4)[0], len(faces.UNITS) + 1)       # (and "own", how his face differs from the plain one)
        self.assertIn(b"\x03own", b)
        for n in faces.UNITS:
            self.assertIn(n.encode(), b)


if __name__ == "__main__":
    unittest.main()
