# damned_waters/tools/characters/tests/test_gunfit.py
# Purpose: the reshaping of the licensed guns to the measure his hands were fitted to (gunfit.py): it must
# stretch metal, never fold it, leave the working parts where the engine moves them, and stay side to side.
#   python3 -m unittest discover -s tools/characters/tests
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import gunfit as gf  # noqa: E402


def points(u, v, w, y0, z0):
    u, v, w = np.broadcast_arrays(np.asarray(u, float), v, w)
    return np.stack([w * gf.MM, y0 - u * gf.MM, z0 - v * gf.MM], 1)


CASES = {"pistol": (gf.pistol, gf.P_Y0, gf.P_Z0, (-20, 215), (-130, 25)), "shotgun": (gf.shotgun, gf.R_Y0, gf.R_Z0, (-310, 700), (-120, 20))}


class GunFitTests(unittest.TestCase):
    def test_it_stretches_but_never_folds(self):
        for name, (fit, y0, z0, us, vs) in CASES.items():
            for v in np.linspace(*vs, 40):      # along the bore, at every height
                y = fit(points(np.linspace(*us, 900), v, 5.0, y0, z0))[:, 1]
                self.assertTrue(np.all(np.diff(y) < 0), (name, "along", v))
            for u in np.linspace(*us, 60):      # and from top to bottom, at every length
                z = fit(points(u, np.linspace(*vs, 600), 5.0, y0, z0))[:, 2]
                self.assertTrue(np.all(np.diff(z) < 0), (name, "up", u))

    def test_width_is_left_alone(self):
        for name, (fit, y0, z0, us, vs) in CASES.items():
            r = np.random.default_rng(2)
            P = points(r.uniform(*us, 300), r.uniform(*vs, 300), r.uniform(-20, 20, 300), y0, z0)
            np.testing.assert_allclose(fit(P)[:, 0], P[:, 0], err_msg=name)

    def test_the_slide_keeps_its_shape(self):
        # It runs straight back on the frame in the engine: it may be moved, not bent.
        P = points(np.linspace(6, 208, 200), 4.0, 10.0, gf.P_Y0, gf.P_Z0)
        moved = gf.pistol(P) - P
        np.testing.assert_allclose(moved, np.broadcast_to(moved[0], moved.shape), atol=1e-9)

    def test_the_receiver_stays_where_the_shell_goes_in(self):
        P = points(np.linspace(20, 170, 80), np.linspace(-27, 12, 80), 0.0, gf.R_Y0, gf.R_Z0)
        np.testing.assert_allclose(gf.shotgun(P), P, atol=1e-9)


if __name__ == "__main__":
    unittest.main()
