# damned_waters/tools/characters/tests/test_head.py
"""Purpose: tests for head.py and gltf.py: a glTF's parts come out where its scene puts them; the reshaping is even on both sides and
folds nothing; the mouth is cut right through and the two lips are told apart; beard, brows and lips keep to their own places; and the
head that ships is one skin whose lips lie closed on each other and can part."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
import dwc  # noqa: E402
import gltf  # noqa: E402
import head  # noqa: E402

SHIPPED = HERE.parents[3] / "engine" / "assets" / "characters"


def spots(x, y, z=20.0):
    return np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), z), -1)


def sheet(n=9, m=7):
    """A flat square of skin, x -1..1, y -1..1."""
    x, y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing="ij")
    P = np.stack([x.ravel(), y.ravel(), np.zeros(n * m)], 1)
    T = [t for i in range(n - 1) for j in range(m - 1) for a in [i * m + j] for t in ([a, a + m, a + 1], [a + 1, a + m, a + m + 1])]
    return P, np.array(T), [i * m + m // 2 for i in range(n)]


class Gltf(unittest.TestCase):
    def test_parts_are_where_the_scene_puts_them(self):
        pos = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], "<f4")
        nrm, uv, idx = np.array([[0, 0, 1]] * 3, "<f4"), np.array([[0, 0], [1, 0], [0, 1]], "<f4"), np.array([0, 1, 2], "<u2")
        blob = pos.tobytes() + nrm.tobytes() + uv.tobytes() + idx.tobytes()
        views, at = [], 0
        for a in (pos, nrm, uv, idx):
            views.append({"buffer": 0, "byteOffset": at, "byteLength": a.nbytes})
            at += a.nbytes
        acc = [{"bufferView": i, "componentType": c, "count": 3, "type": t} for i, (c, t) in enumerate(((5126, "VEC3"), (5126, "VEC3"), (5126, "VEC2"), (5123, "SCALAR")))]
        g = {"buffers": [{"uri": "b.bin"}], "bufferViews": views, "accessors": acc, "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3}]}],
             "nodes": [{"children": [1], "scale": [2, 2, 2]}, {"name": "part", "mesh": 0, "translation": [0, 0, 5], "rotation": [0, 2 ** -0.5, 0, 2 ** -0.5]}], "scenes": [{"nodes": [0]}]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "b.bin").write_bytes(blob)
            (Path(d) / "s.gltf").write_text(json.dumps(g))
            (m,) = gltf.read(Path(d) / "s.gltf")
        self.assertEqual(m.name, "part")
        np.testing.assert_allclose(m.pos, [[0, 0, 10], [0, 0, 8], [0, 2, 10]], atol=1e-6)      # turned a quarter, moved, then twice the size
        np.testing.assert_allclose(m.nrm[0], [1, 0, 0], atol=1e-6)


class Shape(unittest.TestCase):
    def test_both_sides_get_the_same_and_nothing_folds(self):
        rng = np.random.default_rng(1)
        q = rng.uniform([-1.2, -1.9, -1.5], [1.2, 1.5, 0.6], (4000, 3))
        a, b = head.shape(q), head.shape(q * [-1, 1, 1])
        np.testing.assert_allclose(a, b * [-1, 1, 1], atol=1e-12)
        e = 1e-5
        J = np.stack([(head.shape(q + e * d) - a) / e for d in np.eye(3)], -1)
        self.assertGreater(np.linalg.det(J).min(), 0.3)                          # (nowhere pressed flat or turned inside out)
        self.assertLess(np.abs(a - q).max(), 0.30)

    def test_a_ball_s_middle_is_found_from_its_front(self):
        rng = np.random.default_rng(2)
        d = rng.normal(size=(60, 3))
        d[:, 2] = np.abs(d[:, 2])
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        np.testing.assert_allclose(head.centre(d * 0.25 + [1, 2, 3]), [1, 2, 3], atol=1e-9)


class Mouth(unittest.TestCase):
    def test_the_cut_goes_right_through_and_only_there(self):
        P, T, line = sheet()
        same = np.arange(len(P))
        new, twin = head.opened(P, T, same, line)
        self.assertEqual(sorted(twin), line[1:-1])                               # its ends hold together
        Q = np.concatenate([P, P[sorted(twin, key=twin.get)]])
        low, high = Q[new][:, :, 1].mean(1) < 0, Q[new][:, :, 1].mean(1) > 0
        self.assertTrue(np.isin(new[low], list(twin.values())).any())
        self.assertFalse(np.isin(new[high], list(twin.values())).any())          # the new points are the lower side's
        self.assertFalse(np.isin(new[low], line[1:-1]).any())
        shared = set(new[low].ravel()) & set(new[high].ravel())
        self.assertEqual(shared, {line[0], line[-1]})

    def test_finer_keeps_flat_things_flat_and_round_things_round(self):
        P, T, _ = sheet()
        N = np.tile([0.0, 0, 1], (len(P), 1))
        Q, _, _, t = head.finer(P, N, P[:, :2], T)
        self.assertEqual(len(t), 4 * len(T))
        self.assertLess(np.abs(Q[:, 2]).max(), 1e-12)
        d = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1.0]])
        Q, *_ = head.finer(d, d, d[:, :2], np.array([[0, 1, 2]]))
        self.assertGreater(np.linalg.norm(Q[3:], axis=1).min(), 0.88)           # (a flat split would give 0.71)

    def test_teeth_end_level_and_keep_their_length(self):
        y = np.linspace(0, 0.018, 50)
        for up in (True, False):
            a = y if up else -y
            b = head.bitten(a, up)
            self.assertLess(np.ptp(b[y < 0.0036]), 0.0006)
            np.testing.assert_allclose(b[y > 0.0081], a[y > 0.0081], atol=1e-9)
            self.assertTrue((np.diff(np.abs(b)) > 0).all())

    def test_each_thing_grows_in_its_own_place(self):
        x, y = np.meshgrid(np.linspace(-60, 60, 121), np.linspace(-125, 35, 161))
        q = spots(x, y, 25.0)
        self.assertLess((head.beard(q) * head.lips(q)).max(), 0.15)              # no beard on his lips
        self.assertGreater(head.lips(spots(0, -70)), 0.9)
        self.assertGreater(head.beard(spots(0, -100)), 0.7)
        self.assertGreater(head.beard(spots(0, -54, 30.0)), 0.3)
        self.assertEqual(head.beard(spots([0, 30, 0], [-20, -20, 30])).max(), 0)
        self.assertGreater(head.brow(spots(34, 23)), 0.8)
        self.assertEqual(head.brow(spots([0, 32], [21, 5])).max(), 0)


class Shipped(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = dwc.read(SHIPPED / "survivor.dwc")
        cls.by = {p.name: p for p in cls.ch.parts}

    def test_he_has_one_head_with_its_own_maps(self):
        h = self.by["head"]
        self.assertTrue((h.mat == head.MAT).all())
        eyes = np.mean([self.by[f"eye_{s}"].pos.mean(0) for s in "lr"], 0)
        self.assertLess(self.by["body"].pos[:, 1].max(), eyes[1] - 0.09)         # nothing of the old one is left above his collar
        self.assertLess(h.pos[:, 1].min(), eyes[1] - 0.13)                       # and the new neck reaches into it
        for n in ("color", "facing", "surface"):
            self.assertTrue((SHIPPED / f"survivor_head_{n}.png").exists(), n)
        np.testing.assert_allclose(h.weights.sum(1), 1, atol=1e-4)

    def test_his_lips_lie_closed_and_can_part(self):
        b = (SHIPPED / "survivor.face").read_bytes()
        for n in (b"mouth_open", b"lips_part", b"smile_l", b"head"):
            self.assertIn(n, b)
        h = self.by["head"]
        eyes = np.mean([self.by[f"eye_{s}"].pos.mean(0) for s in "lr"], 0)
        q = np.asarray(h.pos, float) - eyes
        rim = np.nonzero((np.abs(q[:, 0]) < 0.02) & (np.abs(q[:, 1] + 0.0675) < 0.006) & (q[:, 2] < -0.008) & (q[:, 2] > -0.030))[0]
        _, n = np.unique(np.round(q[rim] * 1e6), axis=0, return_counts=True)
        self.assertGreater((n >= 2).sum(), 8)                                    # two edges, on the same spots


if __name__ == "__main__":
    unittest.main()
