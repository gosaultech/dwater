# damned_waters/tools/characters/tests/test_hairs.py
"""Purpose: tests for hairs.py: the map is unwrapped to the right spots of the body, hairs lie on the skin across the seams of the map and
cover no more than they cross, new paint reaches past a patch's edge but not onto its neighbours, softening keeps to its patch, and the
shapes of lips, brows and beard keep clear of each other."""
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


def spots(x, y, z=-34.0):
    return np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), z), -1)


class Grooming(unittest.TestCase):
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

    def test_paint_reaches_past_its_patch_but_not_onto_another(self):
        hit = np.zeros((40, 40), bool)
        hit[10:20, 10:20] = True
        maps = {"color": np.where(hit[..., None], 200, 10).astype(np.uint8) * np.ones(3, np.uint8)}
        other = (np.array([[22, 5], [30, 5], [30, 35], [22, 35]]) / 40.0, np.array([[0, 1, 2], [0, 2, 3]]))
        hairs.bled(maps, hit, [other])
        self.assertEqual(maps["color"][15, 21, 0], 200)
        self.assertEqual(maps["color"][15, 24, 0], 10)                                       # another's
        self.assertEqual(maps["color"][15, 8, 0], 200)
        self.assertEqual(maps["color"][15, 4, 0], 10)

    def test_softening_keeps_to_its_patch(self):
        patches = np.zeros((20, 40), int)
        patches[:, :19], patches[:, 21:] = 1, 2
        a = np.where(patches == 1, 100.0, np.where(patches == 2, 200.0, 0.0))[..., None]
        got = hairs.blurred(a, patches, 2.0)[..., 0]
        np.testing.assert_allclose(got[patches == 1], 100, atol=1e-6)
        np.testing.assert_allclose(got[patches == 2], 200, atol=1e-6)

    def test_lips_brows_and_beard_are_where_they_belong(self):
        up, low = hairs.lips(spots(0, [-67, -78, -95]))
        np.testing.assert_allclose(up, [1, 0, 0], atol=0.05)
        np.testing.assert_allclose(low, [0, 1, 0], atol=0.05)
        x, y = np.meshgrid(np.linspace(-60, 60, 121), np.linspace(-125, 30, 156))
        q = spots(x, y)
        up, low = hairs.lips(q)
        self.assertLess((hairs.beard(q) * np.clip(up + low, 0, 1)).max(), 0.12)              # no beard on his lips
        self.assertEqual(hairs.beard(spots(0, -86)).max() < 0.35, True)                      # nor right against the lower one
        self.assertGreater(hairs.beard(spots(0, -105)), 0.5)
        self.assertEqual(hairs.beard(spots([0, 30], [-30, 0])).max(), 0)
        self.assertGreater(hairs.brow(spots(30, 21.5)), 0.8)
        self.assertEqual(hairs.brow(spots([0, 30, 30], [20, 10, 33])).max(), 0)              # two of them, and clear of the eye

    def test_what_lies_behind_the_lips_is_found(self):
        q = np.concatenate([spots(np.linspace(-20, 20, 60), -72.0, -35.0), spots(np.linspace(-20, 20, 60), -72.0, -25.0)])
        deep = hairs.behind(q, np.ones(120, bool))
        self.assertLess(deep[:60].max(), 0.1)
        self.assertGreater(deep[60:].min(), 9.9)


if __name__ == "__main__":
    unittest.main()
