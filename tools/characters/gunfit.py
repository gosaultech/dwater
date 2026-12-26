# damned_waters/tools/characters/gunfit.py
"""Purpose: the licensed guns brought to the measure his hands were fitted to. The engine's own guns
(cast_guns.cpp) are drawn from photographs of the real ones; the grips, the reloads and the shoulder were
fitted against those. These say how the new castings differ and take the difference out: whole-gun shifts,
a grip set back, a stock let out, a barrel cut. Points are in the wrist's space, metres (gear.py). Only numpy.

ELI5: a new steering wheel on an old column: file the hub until it sits exactly where the hands expect.
"""
import numpy as np

MM = 0.001
P_Y0, P_Z0 = -0.0315, -0.066      # cast_guns.cpp: where the pistol's measure sits in the wrist's space
R_Y0, R_Z0 = -0.0947, -0.0518


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _measure(P, y0, z0):
    return (y0 - P[:, 1]) / MM, (z0 - P[:, 2]) / MM      # u forward along the bore, v up (mm)


def _back(P, u, v, y0, z0):
    return np.stack([P[:, 0], y0 - u * MM, z0 - v * MM], 1)


def pistol(P):
    """5.5 mm up; the grip and tang 9 mm back, the frame between them and the trigger let out to match."""
    u, v = _measure(np.asarray(P, float), P_Y0, P_Z0)
    v = v + 5.5
    u = u - 9.0 * ramp(-v, 8, 26) * (1 - ramp(u, 40, 66))
    return _back(np.asarray(P, float), u, v, P_Y0, P_Z0)


def shotgun(P):
    """The barrel 22 mm shorter; the stock deeper from its wrist back and 29 mm longer; a fuller fore-end."""
    P = np.asarray(P, float)
    u, v = _measure(P, R_Y0, R_Z0)
    u = u - 22.0 * np.clip((u - 480) / 100, 0, 1) * (v > -22)
    k = ramp(-u, -5, 22)
    v = np.where(v < -28, -28 + (v + 28) * (1 + 0.26 * k), v)
    v = v - 5.0 * np.clip((-v - 18) / 22, 0, 1) * ramp(u, 178, 196)
    u = u - 29.0 * np.clip((-u - 60) / 160, 0, 1)
    return _back(P, u, v, R_Y0, R_Z0)
