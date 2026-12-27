# damned_waters/tools/assets/tests/test_coats.py
# Purpose: the scissors that cut the hall's coats out of other people's walls (tools/art/coats.py): the
# wall is found and made true, only the coat inside the cut is kept, a maker's mark is painted out.
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "art"))
import coats  # noqa: E402


def sheet(x0, y0, x1, y1, z, step=0.02):
    """A flat patch of small triangles at height z."""
    xs, ys = np.arange(x0, x1 + 1e-9, step), np.arange(y0, y1 + 1e-9, step)
    P = np.array([(x, y, z) for x in xs for y in ys])
    n = len(ys)
    T = [t for i in range(len(xs) - 1) for j in range(n - 1) for k in [i * n + j] for t in ((k, k + n, k + 1), (k + 1, k + n, k + n + 1))]
    return P, np.array(T)


def scene(*patches):
    """Patches (points, triangles, colour) as one mesh."""
    P, T, C, n = [], [], [], 0
    for p, t, c in patches:
        P.append(p), T.append(t + n), C.append(np.tile(c, (len(t), 1)))
        n += len(p)
    return np.concatenate(P), np.concatenate(T), np.concatenate(C)


CREAM, NAVY = (210, 200, 180), (20, 22, 40)


class Scissors(unittest.TestCase):
    def test_a_leaning_wall_is_made_true(self):
        n = np.array([0.1, 0.05, 1.0])
        n /= np.linalg.norm(n)
        r = np.random.default_rng(3)
        xy = r.uniform(-1, 1, (4000, 2))
        wall = np.c_[xy, 0.4 - (xy @ n[:2]) / n[2] + r.normal(0, 0.002, 4000)]
        crowd = r.uniform((-0.5, -0.5, 0.5), (0.5, 0.5, 0.9), (1500, 3))
        c, got = coats.wall_plane(np.r_[wall, crowd], np.ones(5500))
        self.assertGreater(got @ n, 0.9999)
        self.assertLess(np.abs(coats.hang_true(wall, c, got)[:, 2]).max(), 0.015)
        self.assertGreater(coats.hang_true(crowd, c, got)[:, 2].min(), 0.0)

    def test_inside_the_cut(self):
        ell = [(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)]
        x, y = np.array([0.5, 1.5, 1.5, -0.1]), np.array([1.5, 0.5, 1.5, 0.5])
        self.assertEqual(coats.inside(ell, x, y).tolist(), [True, True, False, False])

    def test_a_saw_toothed_edge_is_hemmed(self):
        P, T = sheet(0, 0, 0.4, 0.4, 0.1)
        m = P[T].mean(1)
        T = T[m[:, 0] < 0.3 + 0.02 * (np.floor(m[:, 1] / 0.02) % 2)]                      # (its right edge in teeth)
        row = lambda T, y: T[np.abs(P[T].mean(1)[:, 1] - y) < 0.01]
        rough = lambda Q, T: np.ptp([Q[row(T, y)][:, :, 0].max() for y in np.arange(0.11, 0.3, 0.02)])
        Q, S = coats.hem(P, T, T)
        self.assertLess(rough(Q, S), 0.35 * rough(P, T))
        self.assertGreater(coats.areas(Q, S).sum(), 0.8 * coats.areas(P, T).sum())
        inner = (P[:, 0] < 0.17) & (P[:, 0] > 0.13) & (np.abs(P[:, 1] - 0.2) < 0.05)
        self.assertLess(np.abs(Q - P)[inner].max(), 0.004)                                 # (the cloth away from it stays put)

    def test_only_the_coat_is_cut_out(self):
        coat, wall = sheet(-0.2, -1, 0.2, 0, 0.2), sheet(-1, -1.5, 1, 0.5, 0.0, 0.05)
        crumb, guess = sheet(0.24, -0.1, 0.28, -0.06, 0.1), (np.array([(-0.2, -1, 0.2), (0.2, -1, 0.2), (0.0, -1.3, 0.1)]), np.array([(0, 2, 1)]))
        P, T, C = scene((*coat, NAVY), (*wall, CREAM), (*crumb, NAVY), (*guess, NAVY))
        spec = {"round": [(-0.3, 0.1), (0.3, 0.1), (0.3, -1.4), (-0.3, -1.4)]}
        self.assertEqual(coats.cut(P, T, C, T, spec).tolist(), list(range(len(coat[1]))))
        self.assertLess(len(coats.cut(P, T, C, T, dict(spec, round=[(-0.3, 0.1), (0.3, 0.1), (0.3, -0.5), (-0.3, -0.5)]))), len(coat[1]) * 0.6)

    def test_a_patch_of_wall_goes_and_a_lit_fold_stays(self):
        P, T, _ = scene((*sheet(-0.2, -1, 0.2, 0, 0.2), NAVY))
        m = P[T].mean(1)
        C = np.tile((118, 100, 78), (len(T), 1))
        patch, fold = (m[:, 1] < -0.8), (np.abs(m[:, 1] + 0.3) < 0.011) & (np.abs(m[:, 0]) < 0.011)
        C[patch | fold] = (170, 150, 120)
        kept = coats.cut(P, T, C, T, {"round": [(-1, 1), (1, 1), (1, -2), (-1, -2)], "wall": (140, 80)})
        self.assertTrue(fold.any() and fold[kept].sum() == fold.sum())
        self.assertFalse(patch[kept].any())

    def test_a_mark_is_painted_out(self):
        px = np.zeros((120, 120, 3), np.uint8)
        px[:] = (230, 150, 30)
        px[50:56, 40:80] = 250          # the name
        out = coats.unmark(px, np.array([[(0.25, 0.25), (0.75, 0.25), (0.75, 0.75)], [(0.25, 0.25), (0.75, 0.75), (0.25, 0.75)]]))
        self.assertLess(np.abs(out[45:62, 38:82].astype(int) - (230, 150, 30)).max(), 4)
        self.assertTrue((px[52, 60] == 250).all())          # (the scan's own picture is left alone)

    def test_reads_a_scan(self):
        with tempfile.TemporaryDirectory() as d:
            P, U, T = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0)], np.float32), np.array([(0, 0), (1, 0), (0, 1)], np.float32), np.array([0, 1, 2], np.uint32)
            (Path(d) / "scene.bin").write_bytes(P.tobytes() + U.tobytes() + T.tobytes())
            view = [{"buffer": 0, "byteOffset": o, "byteLength": n} for o, n in ((0, 36), (36, 24), (60, 12))]
            acc = [{"bufferView": i, "componentType": t, "count": 3, "type": k} for i, (t, k) in enumerate(((5126, "VEC3"), (5126, "VEC2"), (5125, "SCALAR")))]
            up = [1, 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0, 5, 0, 0, 1]           # (a quarter turn about x, and five metres off)
            (Path(d) / "scene.gltf").write_text(json.dumps({"scenes": [{"nodes": [0]}], "nodes": [{"matrix": up, "children": [1]}, {"mesh": 0}], "accessors": acc, "bufferViews": view,
                                                            "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "indices": 2}]}], "images": [{"uri": "a.jpg"}]}))
            p, u, t, pic = coats.read_gltf(d)
        self.assertEqual(p.round(6).tolist(), [[5, 0, 0], [6, 0, 0], [5, 0, -1]])
        self.assertEqual((u.shape, t.tolist(), pic.name), ((3, 2), [[0, 1, 2]], "a.jpg"))

    def test_every_coat_names_a_scan_in_the_ledger(self):
        ledger = json.loads((REPO / "tools" / "assets" / "models.json").read_text())
        for k, c in coats.COATS.items():
            self.assertIn(c["scan"], ledger, k)
            self.assertIn(ledger[c["scan"]]["licence"], ("CC BY 4.0", "CC0 1.0"))
            self.assertIn((0.0, 0.0), c["pegs"], k)


if __name__ == "__main__":
    unittest.main()
