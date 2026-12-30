# damned_waters/tools/art/tests/test_fire.py
"""Purpose: the boat's fire (tools/art/brand.py burns it, tools/art/vuur.py films it): the air never piles up, hot gas goes up
and burns out, the film lines up with the street's own lens, its loop has no join, what lies below the waterline is a mirror
image, and the colours are the shader's."""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
import brand  # noqa: E402
import vuur  # noqa: E402

SHOT = {"id": "t", "pos": [3.3, 2.7, 48.4], "look_at": [-0.7, -0.4, 40.4], "fov": 46}
BOX = {"low": [-12.0, -6.5, 0.0], "size": [24.0, 13.0, 25.0], "shape": [24, 13, 25], "fps": 24}


class Burning(unittest.TestCase):
    def test_the_air_never_piles_up(self):
        air = brand.Air((24, 20, 28), 0.25)
        rng = np.random.default_rng(2)
        air.v = brand.eddies(air.n, air.h, rng) + rng.standard_normal((3, *air.n)).astype(np.float32) * 0.3
        air.settle()
        once = air.v.copy()
        air.settle()
        np.testing.assert_allclose(once, air.v, atol=2e-4)                    # (nothing left to take out)
        u, v, w = (air._to(a, i == 2) for i, a in enumerate(once))
        w = np.concatenate([np.zeros_like(w[:, :, :1]), w[:, :, :-1]], 2)
        div = 1j * air.kx * u + 1j * air.ky * v + air.kz * w
        self.assertLess(np.abs(div[1:-1, 1:-1, 1:-1]).max(), 1e-2 * np.abs(w).max() * float(air.kz.max()))

    def test_it_burns_upwards_and_burns_out(self):
        with tempfile.TemporaryDirectory() as t:
            brand.main(["--out", t, "--cell", "0.6", "--size", "15,9,16", "--frames", "4", "--warm", "46", "--steps", "1", "--long", "7", "--aft", "0"])
            files = sorted(Path(t).glob("f_*.npz"))
            box = json.loads((Path(t) / "box.json").read_text())
            z = np.load(files[-1])
            flame, smoke = (z[k].astype(float) * float(z[k + "_top"]) / 255 for k in ("flame", "smoke"))
        self.assertEqual(len(files), 4)
        self.assertEqual(list(flame.shape), list(box["shape"]))
        h = box["size"][2] / box["shape"][2]
        up = lambda a: float((a.sum((0, 1)) * (np.arange(a.shape[2]) + 0.5) * h).sum() / a.sum())  # noqa: E731
        self.assertTrue(np.isfinite(flame).all() and flame.max() > 0.5)
        self.assertGreater(up(smoke), up(flame) + 1.0)                         # the smoke is what's left, higher up
        self.assertLess(flame[:, :, -4:].max(), 0.1)                           # no flame reaches the lid


class Filming(unittest.TestCase):
    def test_the_tank_stands_where_the_boat_does(self):
        tank = vuur.Tank(BOX, [-10.6, -1.0, 25.0], 78.0, 0.6)
        q = np.random.default_rng(1).uniform(-5, 5, (40, 3))
        np.testing.assert_allclose(tank.inside(tank.outside(q)), q, atol=1e-9)
        bow = tank.outside(np.array([[8.0, 0.0, 0.0]]))[0]                     # its x is the prop's: at yaw 78 the bow points north (-z)
        self.assertLess(bow[2], 25.0 - 7)
        self.assertAlmostEqual(bow[1], -0.4)

    def test_a_pixel_looks_where_the_lens_does(self):
        cam = vuur.camera(SHOT)
        mid = vuur.project(np.array([SHOT["look_at"]], float), cam)[0]
        np.testing.assert_allclose(mid[:2], [0.5, 0.5], atol=1e-9)
        p, r, u, f, t = cam
        edge = vuur.project((p + f * 10 + u * 10 * t)[None], cam)[0]            # the top of the picture, straight up from the middle
        np.testing.assert_allclose(edge[:2], [0.5, 0.0], atol=1e-9)

    def test_it_only_films_what_the_view_can_see(self):
        tank = vuur.Tank(BOX, [-10.6, -1.0, 25.0], 78.0, 0.6)
        rect = vuur.fit(tank, vuur.camera(SHOT), -0.35, 1e9)
        self.assertTrue(0 <= rect[0] < rect[2] <= 1 and 0 <= rect[1] < rect[3] <= 1)
        away = dict(SHOT, look_at=[10.6, 0, 60.0])
        self.assertIsNone(vuur.fit(tank, vuur.camera(away), -0.35, 1e9))

    def test_a_film_keeps_to_what_shows_and_to_its_budget(self):
        a = np.zeros((40, 60, 3))
        a[10:20, 30:45, 0] = 0.5
        b = np.zeros((40, 60, 3))
        b[30:32, 5:8, 2] = 0.1
        got = vuur.trim([a, b], [0.0, 0.0, 0.6, 0.8])
        np.testing.assert_allclose(got, [0.04, 0.18, 0.46, 0.66], atol=1e-9)     # both frames' marks, a cell round them
        self.assertIsNone(vuur.trim([np.zeros((4, 4, 3))], [0, 0, 1, 1]))
        w, h = vuur.cut([0, 0, 1, 1], 1.6, 150000)
        self.assertLess(w * h, 165000)
        self.assertEqual(vuur.cut([0, 0, 0.1, 0.1], 1.6, 150000), (128, 72))

    def test_a_sheet_holds_every_frame(self):
        frames = [np.full((8, 16), (i / 9) ** 2) for i in range(10)]
        got, cols, rows = vuur.sheet(frames)
        self.assertGreaterEqual(cols * rows, 10)
        self.assertEqual(got.shape, (rows * 8, cols * 16))
        for i in range(10):                                  # each in its place, as its square root
            self.assertAlmostEqual(got[i // cols * 8 + 4, i % cols * 16 + 8] / 255, i / 9, delta=0.003)

    def test_puffs_eat_the_edge_and_join_up_with_themselves(self):
        hard = tuple(vuur.puffs((12, 12, n), 0.5, i) for i, n in enumerate((24, 12)))
        soot = np.ones((12, 12, 40), np.float32)
        self.assertEqual(max(vuur.billow(soot, 0.5, 0.0, hard, 0.8)[q].max() for q in (0, -1, np.s_[:, 0], np.s_[:, :, -1])), 0)   # it never ends at the glass
        a, b, half = (vuur.billow(soot, 0.5, turn, hard, 0.8) for turn in (0.0, 1.0, 0.5))
        np.testing.assert_allclose(a, b)                     # once round: back where it began
        self.assertGreater(np.abs(a - half).max(), 0.1)
        thin = vuur.billow(np.concatenate([soot[:6], soot[6:] * 0.15]), 0.5, 0.0, hard, 0.8)
        self.assertGreater(a[6:, :, 25:].mean(), 0.05)
        self.assertLess(thin[6:, :, 25:].mean(), 0.2 * a[6:, :, 25:].mean())       # where it was thin, little is left

    def test_a_billow_glows_underneath(self):
        soot = np.zeros((1, 1, 40))
        soot[0, 0, 10:20] = 2.0
        lit = vuur.underlit(soot, 0.2)[0, 0]
        self.assertGreater(lit[10], 0.6)
        self.assertLess(lit[19], 0.1)
        self.assertAlmostEqual(lit[35], 1.0)                 # (well above it: only the light's own way there counts)

    def test_nothing_burns_on_the_water_beside_her(self):
        tank = vuur.Tank({"low": [-10, -5, 0], "size": [20, 10, 4], "shape": [20, 10, 8]}, [0, 0, 0], 0.0, 0.0)
        out = vuur.overboard(tank, [-8, -2, -2, 8, 2, 0.6])
        self.assertTrue(out[0, 5, 0] and out[10, 0, 0])
        self.assertFalse(out[10, 5, 0] or out[0, 5, 3] or out[10, 0, 3])       # in her, or over the rail: that burns

    def test_the_hull_stands_before_the_fire_in_the_water(self):
        hull = np.array([[-8, -2, -2], [8, 2, 0.6]], float)
        o = np.array([[0.0, 6, 0], [0, 6, 0]])
        d = np.array([[0, -1, 0.02], [0, -0.8, 0.6]])        # one skims the water into the side, one climbs over it
        got = vuur.clears(o, d, hull)
        self.assertAlmostEqual(got[0], 4.0)
        self.assertEqual(got[1], np.inf)

    def test_flames_hide_nothing_and_smoke_does(self):
        tank = vuur.Tank(BOX, [0, 0, 0], 0.0, 0.0)
        shape = tuple(BOX["shape"])
        V = {"glow": np.zeros(shape, np.float32), "soot": np.zeros(shape, np.float32), "lit": np.zeros(shape, np.float32)}
        V["glow"][10:14, 5:8, 2:6] = 1.0
        V["soot"][10:14, 5:8, 12:18] = 2.0
        o, d = np.array([[0.0, -20.0, 4.0], [0.0, -20.0, 15.0], [0.0, -20.0, 23.0]]), np.array([[0.0, 1.0, 0.0]] * 3)
        got = vuur.march(tank, V, o, d, 0.25, np.full(3, 0.5))
        self.assertGreater(got[0, 0], 1.5)
        self.assertAlmostEqual(got[0, 2], 1.0, places=6)
        self.assertLess(got[1, 2], 0.05)
        np.testing.assert_allclose(got[2], [0, 0, 1], atol=1e-9)

    def test_the_loop_has_no_join(self):
        with tempfile.TemporaryDirectory() as t:
            for j in range(20):                                                # a tank that brightens steadily: cut there, it would jump
                a = np.full((4, 4, 4), 200, np.uint8)
                np.savez_compressed(Path(t) / f"f_{j:03d}.npz", flame=a, flame_top=0.02 * (j + 1), smoke=a, smoke_top=0.1 * (j + 1))
            soot = [float(vuur.volume(Path(t), k, 14, 6)["soot"].max()) for k in range(14)]
        steps = np.abs(np.diff(soot + soot[:1]))
        self.assertLess(steps.max(), 0.25 * (max(soot) - min(soot)) + 0.02)
        lean = vuur.ripples(np.array([[1.3, 4.2]]), 0.0), vuur.ripples(np.array([[1.3, 4.2]]), 1.0)
        np.testing.assert_allclose(*lean, atol=1e-9)

    def test_the_colours_are_the_shaders(self):
        glsl = (HERE.parents[3] / "engine" / "src" / "shaders.cpp").read_text()
        glsl = glsl[glsl.index("const char* VUUR_FS"):]
        glsl = glsl[:glsl.index('})";')]
        want = [tuple(float(v) for v in m) for m in re.findall(r"vec3\((\d\.\d+), (\d\.\d+), (\d\.\d+)\)", glsl)]
        src = (HERE.parents[1] / "vuur.py").read_text()
        have = [tuple(float(v) for v in m) for m in re.findall(r"np\.array\(\[(\d\.\d+), (\d\.\d+), (\d\.\d+)\]\)", src[src.index("def colour"):])]
        self.assertEqual([c for c in have if any(c)], want)
        dark, bright = (vuur.colour(np.array([e, 0.0, 0.0]), np.array([0.1, 0.1, 0.1])) for e in (0.0, 0.95))
        np.testing.assert_allclose(dark, 0.1, atol=1e-6)
        self.assertTrue(bright[0] > bright[1] > bright[2] > 0.5)


if __name__ == "__main__":
    unittest.main()
