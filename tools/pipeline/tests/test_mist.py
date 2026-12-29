# damned_waters/tools/pipeline/tests/test_mist.py
# Purpose: a view's mist map (tools/pipeline/mist.py): what goes in comes out, who stands far off in it goes pale and who
# stands close doesn't, and it travels to the game with the plates and leaves with them.
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import depth_pack  # noqa: E402
import mist  # noqa: E402


class MistTests(unittest.TestCase):
    def setUp(self):
        self.light = np.zeros((mist.H, mist.W, 3))
        self.light[70:90, 100:160] = (0.3, 0.32, 0.36)            # a headlamp's beam
        self.depth = np.full((mist.H, mist.W), 0.5)                # the set 32 m off, of a reach of 64
        self.map = mist.pack(self.light, self.depth)

    def test_far_off_in_the_beam_is_pale_and_close_by_is_not(self):
        black = np.zeros(3)
        near, half, far, wall = (mist.over(black, self.map[80, 130], d, 64.0) for d in (4.0, 16.0, 29.0, 40.0))
        self.assertLess(near.max(), 0.01)
        self.assertLess(half.max(), 0.05)
        self.assertGreater(far.min(), 0.2)
        np.testing.assert_allclose(wall, (0.3, 0.32, 0.36), atol=0.004)      # (never more than hangs there)

    def test_out_of_the_beam_nothing_changes(self):
        self.assertEqual(mist.over(np.full(3, 0.1), self.map[10, 10], 30.0, 64.0).tolist(), [0.1] * 3)

    def test_a_plates_depth_shrinks_to_the_maps_size(self):
        self.assertEqual(mist.shrink(np.full((1152, 2048), 0.25)).shape, (mist.H, mist.W))
        with self.assertRaises(ValueError):
            mist.shrink(np.zeros((1000, 2048)))

    def test_the_grain_goes_and_a_statues_outline_stays(self):
        light, depth = np.full((mist.H, mist.W, 3), 0.2), np.full((mist.H, mist.W), 0.5)
        light[40:110, 100:120], depth[40:110, 100:120] = 0.0, 0.1            # a statue near the lens, dark against the beam
        rough = light * np.random.default_rng(1).uniform(0.2, 1.8, (mist.H, mist.W, 1))
        out = mist.smooth(rough, depth)
        self.assertLess(out[10:30, 20:90].std(), 0.2 * rough[10:30, 20:90].std())
        self.assertAlmostEqual(out[10:30, 20:90].mean(), 0.2, delta=0.01)
        self.assertLess(out[50:100, 101:119].max(), 0.01)
        self.assertGreater(out[50:100, 94:99].min(), 0.12)

    def test_it_goes_to_the_game_with_the_plates_and_is_pruned_with_them(self):
        with tempfile.TemporaryDirectory() as t:
            src, dst = Path(t) / "src", Path(t) / "game" / "assets" / "rooms" / "r"
            src.mkdir()
            Image.new("RGB", (64, 36)).save(src / "a_color.png")
            Image.fromarray(np.zeros((36, 64), np.uint16)).save(src / "a_depth16.png")
            Image.fromarray(self.map, "RGBA").save(src / "a_mist.png")
            depth_pack.process_room(src, dst, Path(t) / "game")
            self.assertTrue((dst / "a_mist.png").exists())
            depth_pack.prune(dst, {"shots": []})
            self.assertFalse(list(dst.glob("a_*")))


if __name__ == "__main__":
    unittest.main()
