# damned_waters/tools/characters/tests/test_hairs.py
"""Purpose: tests for hairs.py: the map is unwrapped to the right spots of the body, hairs cover the pixels they cross and no more, and
combing washes the specks out, keeps the hair where it stood and touches nothing else."""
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
    return hairs.unwrap(POS, UV, TRIS, SIZE, np.ones(4, bool))


class Combing(unittest.TestCase):
    def test_a_pixel_knows_where_on_the_skin_it_is(self):
        P, J, hit = sheet()
        self.assertTrue(hit.all())
        np.testing.assert_allclose(P[SIZE // 2, SIZE // 4], [0.05 * (24.5 / 96), 0.05 * (1 - 48.5 / 96), 0], atol=1e-6)
        np.testing.assert_allclose(J[10, 10] @ [0.01, 0, 0], [SIZE / 5, 0], atol=1e-3)       # a centimetre along x: a fifth of the map
        np.testing.assert_allclose(J[10, 10] @ [0, 0.01, 0], [0, -SIZE / 5], atol=1e-3)

    def test_a_hair_covers_what_it_crosses(self):
        cover, tone = hairs.comb((20, 20), np.array([[4.0, 10.0]]), np.array([[[4.0, 0], [8, 0], [12, 0]]]), np.array([1.0]), np.array([200.0]))
        self.assertGreater(cover[9:11, 6].sum(), 0.5)
        self.assertLess(cover[9:11, 14].sum(), cover[9:11, 6].sum())                         # it tapers
        self.assertEqual(cover[:7].sum() + cover[13:].sum(), 0)
        self.assertAlmostEqual(tone[10, 6], 200 / 255, delta=0.02)

    def test_specks_become_hairs_where_they_stood(self):
        P, J, _ = sheet()
        rng = np.random.default_rng(1)
        col = np.full((SIZE, SIZE, 3), (150, 95, 70), np.uint8)
        col[(rng.random((SIZE, SIZE)) < 0.4) & (np.abs(np.arange(SIZE) - 48)[:, None] < 8)] = 12          # a band of black dots
        maps = {"color": col.copy(), "facing": rng.integers(90, 160, (SIZE, SIZE, 3)).astype(np.uint8), "surface": np.full((SIZE, SIZE, 3), 120, np.uint8)}
        before = maps["facing"].copy()
        where = np.zeros((SIZE, SIZE), bool)
        where[30:66, 6:90] = True
        hairs.groom(maps, P, J, where, lambda p: np.tile([1.0, 0, 0], (len(p), 1)), 400, 0.008, 0.0006, 3, 0.3)
        lum = maps["color"].astype(float).mean(-1)
        self.assertLess(lum[44:52, 20:76].mean(), 80)                                        # dark where it was
        self.assertGreater(lum[32:35, 20:76].mean(), 95)                         # and bare skin above it
        np.testing.assert_array_equal(maps["color"][:25], col[:25])                          # nothing touched further off
        row = lambda a: np.abs(np.diff(a[42:54, 20:76].astype(float).mean(-1), axis=1)).mean()  # noqa: E731
        self.assertLess(row(maps["color"]), 0.6 * row(col))                                  # along the way they lie: strokes, not dots
        self.assertLess(maps["facing"][44:52, 30:60].std(), 0.7 * before[44:52, 30:60].std())


if __name__ == "__main__":
    unittest.main()
