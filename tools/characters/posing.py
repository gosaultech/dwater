# damned_waters/tools/characters/posing.py
# Purpose: bend a finished character (.dwc) into a pose outside the engine, so the set builder can put one of the game's own people
# in a picture (the drowned behind the flood wall on the Rokin). numpy only: works in Blender's Python too.
#
# ELI5: a tailor's dummy with real joints. Say how far each joint turns; everything further down the limb comes along.
from __future__ import annotations

import numpy as np

BODY = ["pelvis", "spine", "chest", "neck", "head", "jaw", "sho_l", "elb_l", "wri_l", "sho_r", "elb_r", "wri_r", "hip_l", "kne_l", "ank_l", "hip_r", "kne_r", "ank_r"]
FINGERS = [f"{f}{k}_{s}" for s in ("l", "r") for f in ("thumb", "index", "middle", "ring", "little") for k in (1, 2, 3)]
JOINTS = BODY + FINGERS                                       # (the engine's order: dw::Joint, rig.ENGINE_JOINTS)
PARENT = [-1, 0, 1, 2, 3, 4, 2, 6, 7, 2, 9, 10, 0, 12, 13, 0, 15, 16] + [(BODY.index("wri_" + n[-1]) if n[-3] == "1" else len(BODY) + i - 1) for i, n in enumerate(FINGERS)]


def turn(axis: str, degrees: float) -> np.ndarray:
    a, c, s = "xyz".index(axis), np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    m = np.eye(3)
    i, j = (a + 1) % 3, (a + 2) % 3
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


def frames(rest: np.ndarray, pose: dict) -> tuple[np.ndarray, np.ndarray]:
    """Each joint's turn and shift (R, t: a rest point x goes to R x + t). pose: {"sho_l": [("x", 80), ("z", -10)], ...}, each
    turn about the joint in the body's own axes at rest (x to its right, y up, -z the way it faces), the first one first."""
    n = len(rest)
    R, t = np.zeros((n, 3, 3)), np.zeros((n, 3))
    unknown = set(pose) - set(JOINTS)
    if unknown:
        raise KeyError(f"no such joint: {sorted(unknown)}")
    for i in range(n):
        own = np.eye(3)
        for axis, deg in pose.get(JOINTS[i], ()):
            own = turn(axis, deg) @ own
        up, at = (R[PARENT[i]], t[PARENT[i]]) if PARENT[i] >= 0 else (np.eye(3), np.zeros(3))
        R[i] = up @ own
        t[i] = up @ rest[i] + at - R[i] @ rest[i]             # (the joint itself stays where its parent takes it)
    return R, t


def bend(points: np.ndarray, joints: np.ndarray, weights: np.ndarray, R: np.ndarray, t: np.ndarray) -> np.ndarray:
    """The skin's points moved with the joints that carry them (each by up to four, in shares)."""
    moved = np.einsum("vkij,vj->vki", R[joints], points) + t[joints]
    return (moved * weights[..., None]).sum(1)
