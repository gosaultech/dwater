# damned_waters/tools/characters/tests/test_hairs.py
"""Purpose: tests for hairs.py: the map is unwrapped to the right spots of the skin, hairs run on over the seams of the map, taper and cover
no more than they cross, and they grow where they are told to."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hairs  # noqa: E402

SIZE = 96
POS = np.array([[0, 0, 0], [0.05, 0, 0], [0.05, 0.05, 0], [0, 0.05, 0]], float)      # five centimetres of skin on the whole map
UV = np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float)
TRIS = np.array([[0, 1, 2], [0, 2, 3]])


def sheet():
    return hairs.unwrap(POS, UV, TRIS, SIZE, np.ones(4, bool), np.tile([0.0, 0, -2], (4, 1)))


class Hairs(unittest.TestCase):
    def test_a_pixel_knows_where_on_the_skin_it_is(self):
        P, N, hit = sheet()
        self.assertTrue(hit.all())
        np.testing.assert_allclose(P[SIZE // 2, SIZE // 4], [0.05 * (24.5 / 96), 0.05 * (1 - 48.5 / 96), 0], atol=1e-6)
        np.testing.assert_allclose(N[10, 10], [0, 0, -1], atol=1e-6)                         # and which way it faces, as a direction

    def test_a_hair_crosses_from_one_patch_of_the_map_to_the_next(self):
        a = np.stack(np.meshgrid(np.arange(20) * 0.0005, np.arange(9) * 0.0005, [0.0], indexing="ij"), -1).reshape(-1, 3)
        P = np.concatenate([a[a[:, 0] < 0.005], a[a[:, 0] >= 0.005]])                         # (two patches, one after the other)
        cover, tone = hairs.comb(P, len(P), np.array([[0.001, 0.002, 0]]), np.array([[0.008, 0, 0]]), np.zeros((1, 3)), np.array([0.0004]), np.array([0.7]))
        on = np.abs(P[:, 1] - 0.002) < 1e-6
        along = P[on][:, 0]
        self.assertGreater(cover[on][(along > 0.0015) & (along < 0.0065)].min(), 0.1)        # no gap where they meet
        self.assertGreater(cover[on][np.argmin(np.abs(along - 0.002))], 1.5 * cover[on][np.argmin(np.abs(along - 0.0085))])      # it tapers
        self.assertLess(cover[np.abs(P[:, 1] - 0.002) > 0.0012].max(), 0.02)
        self.assertAlmostEqual(tone[on][5], 0.7, delta=0.01)

    def test_they_grow_where_they_are_told_to(self):
        P, _, hit = sheet()
        col = np.full((SIZE, SIZE, 3), 150.0)
        thick = np.zeros((SIZE, SIZE))
        thick[40:56, 10:86] = 1
        hairs.grow(col, P, hit, thick, lambda p: np.tile([1.0, 0, 0], (len(p), 1)), 2.0, 0.004, 0.0003, 3, 0.1)
        self.assertLess(col[42:54, 20:76].mean(), 110)
        self.assertGreater(col[:34].mean(), 149)
        self.assertGreater(col[62:].mean(), 149)


if __name__ == "__main__":
    unittest.main()
