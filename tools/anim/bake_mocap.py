# damned_waters/tools/anim/bake_mocap.py
# Purpose: bake motion-captured gait cycles (the 100STYLE dataset, CC BY 4.0) onto the game's rig:
# for each gait (sneak, walk, run, idle) the real cycles nearest its speed are found in a style's
# capture, averaged into one seamless loop, re-expressed in the rig's joint angles, and written to
# engine/src/mocap_clips.inc, which the engine plays by speed (include/dw/mocap.hpp).
#
#   python3 tools/anim/bake_mocap.py --src <dir holding 100STYLE/>     (writes the .inc and a report)
#   python3 tools/anim/bake_mocap.py --src <dir> --only aside_l,back     (bakes just these, and leaves the other loops as they are)
#   python3 tools/anim/bake_mocap.py --legs                            (only sets the legs of the baked loops again: hinged())
#
# The capture faces +z and the rig -z; both rotate a joint Y then X then Z, so a captured joint's
# rotation re-expressed for the rig is the same turn seen from behind: its X and Z angles change sign.
# The capture's five-piece spine folds into the rig's pelvis, spine and chest; legs map one to one.
# ELI5: a dancer's moves written down from one side of the stage, read out for a dancer facing the
# other way: lefts and rights stay, forward and back swap.
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path

import numpy as np

import bvh

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "engine" / "src" / "mocap_clips.inc"
SAMPLES = 64                      # a cycle, resampled
A = np.diag([-1.0, 1.0, -1.0])    # the capture's world seen from the rig's (a half turn about y)

# The rig's joints the clips drive (include/dw/mocap.hpp keeps this order), and how each is made
# from the capture's: a product of its local rotations.
JOINTS = [
    ("J_PELVIS", None),   # (from the hips, its heading taken out)
    ("J_SPINE", ["Chest", "Chest2"]),
    ("J_CHEST", ["Chest3", "Chest4"]),
    ("J_NECK", ["Neck"]),
    ("J_HEAD", ["Head"]),
    ("J_HIP_L", ["LeftHip"]),
    ("J_KNE_L", ["LeftKnee"]),
    ("J_ANK_L", ["LeftAnkle"]),
    ("J_HIP_R", ["RightHip"]),
    ("J_KNE_R", ["RightKnee"]),
    ("J_ANK_R", ["RightAnkle"]),
]

# Each gait: the style it's taken from, the capture (FW forward walk, FR forward run, ID idle), the
# speed wanted (m/s; the game's: dw/controls.hpp), how many cycles to average.
GAITS = {
    "sneak": {"style": "Swat", "take": "FW", "speed": 0.85, "average": 8, "trunk": -14, "gaze": -10},
    "walk": {"style": "Rushed", "take": "FW", "speed": 1.9, "average": 8, "trunk": -8, "gaze": -8},
    "run": {"style": "Rushed", "take": "FR", "speed": 2.6, "average": 8, "trunk": -16, "gaze": -10},
    "idle": {"style": "Neutral", "take": "ID", "seconds": 6.0, "trunk": -5, "gaze": -6},
    # The Drowned, one gait each (their variant): kept lopsided (not mirrored), hunched; their neck and
    # head stay the game's own (lolling, twitching).
    "drag": {"style": "DragRightLeg", "take": "FW", "speed": 0.8, "average": 6, "trunk": -22, "gaze": -10, "mirror": False},
    "drunk": {"style": "Drunk", "take": "FW", "speed": 0.85, "average": 6, "trunk": -18, "gaze": -10, "mirror": False},
    "lurch": {"style": "BentForward", "take": "FW", "speed": 0.85, "average": 6, "trunk": -26, "gaze": -10, "mirror": False},
    # With the gun up: to his left (his right is its mirror image: mirrored()) and backward, the way he faces kept, not the way he goes.
    "aside_l": {"style": "Swat", "take": "SW", "speed": 0.8, "average": 8, "trunk": -8, "gaze": -6, "mirror": False, "way": 90},
    "back": {"style": "Swat", "take": "BW", "speed": 0.75, "average": 8, "trunk": -8, "gaze": -6, "way": 180},
    # Badly hurt.
    "limp": {"style": "LimpRight", "take": "FW", "speed": 0.7, "average": 10, "trunk": -15, "gaze": -10, "mirror": False, "square": True},
}
# His arms with nothing in them, a loop for each pace, in step with the legs' (the same start: the left foot down).
ARMS = {
    "sneak": {"style": "Neutral", "take": "FW", "speed": 0.8, "average": 10, "bent": 0.55, "ahead": 0.10, "out": 0.10},
    "walk": {"style": "SwingShoulders", "take": "FW", "speed": 0.9, "average": 8, "more": 1.0, "bent": -0.30, "ahead": -0.03, "out": 0.06},
    "run": {"style": "Rushed", "take": "FR", "speed": 2.6, "average": 8, "more": 1.35, "bent": 0.50, "ahead": 0.14, "out": 0.05},
    "idle": {"style": "Neutral", "take": "ID", "seconds": 6.0, "bent": 0.20, "ahead": -0.04, "out": 0.10},
}
# more: how much further they swing (arms swing wider the faster one walks, and the actor strolled); bent, ahead, out: added to the elbows, and
# to the shoulders, forward and away from him (rad): he wears a thick coat, and the actor a thin suit.
# way: where he goes, seen from the way he faces (degrees; + to his left).
# trunk: degrees he leans forward on average (pelvis, spine and chest together); gaze: where his face
# points on average (degrees below level). The actors leaned into hurrying and crouching, and the
# capture's neck sits 20 degrees further forward than this rig's: carried over as they were, with
# the gun held low, he walked bent over looking at his feet. Only the averages move: the motion
# about them is the actors'.


def euler_yxz(M: np.ndarray) -> np.ndarray:
    """(…, 3, 3) rotations -> (…, 3) angles (x, y, z) with M = Ry(y) @ Rx(x) @ Rz(z), as the rig
    composes them (character.cpp fk())."""
    x = np.arcsin(np.clip(-M[..., 1, 2], -1, 1))
    y = np.arctan2(M[..., 0, 2], M[..., 2, 2])
    z = np.arctan2(M[..., 1, 0], M[..., 1, 1])
    return np.stack([x, y, z], -1)


def from_euler_yxz(e: np.ndarray) -> np.ndarray:
    return bvh.ry(e[..., 1]) @ bvh.rx(e[..., 0]) @ bvh.rz(e[..., 2])


def orthonormal(M: np.ndarray) -> np.ndarray:
    u, _, vt = np.linalg.svd(M)
    R = u @ vt
    if np.linalg.det(R) < 0:
        u[:, -1] *= -1
        R = u @ vt
    return R


def rest_hip_height(m: bvh.Motion) -> float:
    """cm: the hips above the ground standing straight (the zero pose: the toes' tips on the floor)."""
    zero = np.tile(np.eye(3), (1, len(m.joints), 1, 1))
    one = bvh.Motion(m.joints, m.frame_time, m.data[:1].copy(), m.index)
    one.data[:, :3] = 0
    _, P = bvh.forward_kinematics(one, zero)
    lowest = P[0, :, 1].min()
    toe = P[0, m.joint("LeftToe")]
    sole = toe[1] - 1.3   # the end site's drop below the toe joint (100STYLE: 1.29 cm)
    return float(-min(lowest, sole))


def leg_length(m: bvh.Motion) -> float:
    return float(np.linalg.norm(m.joints[m.joint("LeftKnee")].offset) + np.linalg.norm(m.joints[m.joint("LeftAnkle")].offset))


def gait_cycles(m: bvh.Motion, P: np.ndarray) -> list[tuple[int, int]]:
    """Each stride (left foot down to left foot down again) as (first frame, last frame)."""
    a = P[:, m.joint("LeftAnkle"), 1]
    a = np.convolve(a, np.ones(5) / 5, mode="same")
    w = 10
    lows = [i for i in range(w, len(a) - w) if a[i] == a[i - w:i + w + 1].min()]
    return [(i0, i1) for i0, i1 in zip(lows, lows[1:]) if 0.45 < (i1 - i0) * m.frame_time < 1.8]


def joint_rotations(m: bvh.Motion, local: np.ndarray) -> dict[str, np.ndarray]:
    """The rig's joints (but the pelvis) as (frames, 3, 3), still in the capture's axes."""
    out = {}
    for name, parts in JOINTS:
        if parts is None:
            continue
        R = np.tile(np.eye(3), (local.shape[0], 1, 1))
        for p in parts:
            R = R @ local[:, m.joint(p)]
        out[name] = R
    return out


def resample(x: np.ndarray, n: int) -> np.ndarray:
    """(frames, …) -> (n, …), evenly over [0, 1) of the cycle (the last frame is the next's first)."""
    t = np.linspace(0, x.shape[0] - 1, n, endpoint=False)
    i = np.floor(t).astype(int)
    f = (t - i).reshape((-1,) + (1,) * (x.ndim - 1))
    j = np.minimum(i + 1, x.shape[0] - 1)
    return x[i] * (1 - f) + x[j] * f


def usable(style: str, take: str, src: Path) -> tuple[int, int] | None:
    """The frames the dataset's authors kept (Frame_Cuts.csv: the rest is walking to the mark and T-poses)."""
    path = src / "100STYLE" / "Frame_Cuts.csv"
    if not path.exists():
        return None
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["STYLE_NAME"] == style:
                return int(r[f"{take}_START"]), int(r[f"{take}_STOP"])
    return None


def way_of(G: np.ndarray, P: np.ndarray, i0: int, i1: int) -> float:
    """Degrees from the way he faces to the way he goes (+ to his left)."""
    d = P[i1, 0] - P[i0, 0]
    f = (G[i0:i1, 0] @ [0, 0, 1.0]).mean(0)
    a = math.degrees(math.atan2(d[0], d[2]) - math.atan2(f[0], f[2]))
    return (a + 180) % 360 - 180


def cycle(m: bvh.Motion, local, G, P, i0: int, i1: int, way: float = 0) -> dict:
    """One stride as the rig sees it: per sample, the pelvis's offset from his steady path (m, the
    rig's axes) and the rig's joints' rotations (3x3, the rig's axes); its stride (m) and speed."""
    frames = np.arange(i0, i1 + 1)
    root = P[frames, 0] / 100.0
    d = root[-1] - root[0]
    heading = math.atan2(d[0], d[2]) - math.radians(way)  # the way he went, or is turned from it (the capture faces +z)
    H = bvh.ry(np.array(heading))
    T = (i1 - i0) * m.frame_time
    t = (frames - i0) * m.frame_time
    path = root[0] + np.outer(t / T, d)
    off = (root - path) @ H                               # into his own frame: across, up, along
    off[:, 1] = root[:, 1]                                # (height kept absolute: the pelvis above the floor)
    off = off @ A                                         # (x and z turned round for the rig)
    rots = joint_rotations(m, local)
    out = {n: A @ R[frames] @ A for n, R in rots.items()}
    out["J_PELVIS"] = A @ (H.T @ G[frames, 0]) @ A        # the hips, his heading taken out
    return {"off": off, "rot": out, "stride": float(np.hypot(d[0], d[2])), "time": T, "heading_turn": 0.0}


def straightness(P: np.ndarray, i0: int, i1: int) -> float:
    """Degrees the path bends over the stride (between its two halves)."""
    r = P[i0:i1 + 1, 0, [0, 2]]
    h = len(r) // 2
    a, b = r[h] - r[0], r[-1] - r[h]
    return abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)))


def average_cycle(cycles: list[dict]) -> dict:
    """The cycles resampled to SAMPLES and averaged (rotations by their mean, made a rotation again),
    then closed into a loop: what's left between the last sample and the first is spread over it."""
    off = np.mean([resample(c["off"], SAMPLES) for c in cycles], axis=0)
    rot = {}
    for name, _ in JOINTS:
        mean = np.mean([resample(c["rot"][name], SAMPLES) for c in cycles], axis=0)
        rot[name] = np.array([orthonormal(M) for M in mean])
    stride = float(np.mean([c["stride"] for c in cycles]))
    time = float(np.mean([c["time"] for c in cycles]))
    return {"off": off, "rot": rot, "stride": stride, "time": time}


def symmetric(rows: np.ndarray) -> np.ndarray:
    """The loop (as angles(): closed, unwrapped) averaged with its own mirror image half a loop on:
    each leg does what the other did half a step before, turned left for right, so one actor's
    favoured side (a capture run in arcs) doesn't make him limp. Mirrored across his middle, a
    rotation keeps its x angle and its y and z change sign; the offset's x changes sign."""
    names = [n for n, _ in JOINTS]
    swap = {"J_HIP_L": "J_HIP_R", "J_KNE_L": "J_KNE_R", "J_ANK_L": "J_ANK_R", "J_HIP_R": "J_HIP_L", "J_KNE_R": "J_KNE_L", "J_ANK_R": "J_ANK_L"}
    half = np.roll(rows, -(len(rows) // 2), axis=0)
    mirror = np.empty_like(rows)
    mirror[:, 0:3] = half[:, 0:3] * [-1, 1, 1]
    for k, n in enumerate(names):
        o = names.index(swap.get(n, n))
        mirror[:, 3 + 3 * k:6 + 3 * k] = half[:, 3 + 3 * o:6 + 3 * o] * [1, -1, -1]
    return (rows + mirror) / 2


def square(rows: np.ndarray) -> np.ndarray:
    """His chest and his face where he goes, on average (an actor may favour a side; keeping his motion about that)."""
    r = rows.copy()
    col = {n: 3 + 3 * k for k, (n, _) in enumerate(JOINTS)}
    trunk = [col[n] for n in ("J_PELVIS", "J_SPINE", "J_CHEST")]
    for axis in (1, 2):
        r[:, col["J_CHEST"] + axis] -= sum(r[:, c + axis] for c in trunk).mean()
        r[:, col["J_NECK"] + axis] -= sum(r[:, c + axis] for c in (*trunk, col["J_NECK"], col["J_HEAD"])).mean()
    return r


def posture(rows: np.ndarray, trunk_deg: float, gaze_deg: float) -> np.ndarray:
    """Set the loop's average lean and gaze (see GAITS), keeping its motion: the pelvis, spine and
    chest share the change in lean (the hips take back the pelvis's share, so the legs swing where
    they did), and the neck takes what's left to bring the face to its gaze."""
    r = rows.copy()
    col = {n: 3 + 3 * k for k, (n, _) in enumerate(JOINTS)}
    pelvis, spine, chest, neck, head = (col[n] for n in ("J_PELVIS", "J_SPINE", "J_CHEST", "J_NECK", "J_HEAD"))
    d = math.radians(trunk_deg) - (r[:, pelvis] + r[:, spine] + r[:, chest]).mean()
    r[:, pelvis] += 0.35 * d
    r[:, spine] += 0.4 * d
    r[:, chest] += 0.25 * d
    for hip in ("J_HIP_L", "J_HIP_R"):
        r[:, col[hip]] -= 0.35 * d
    e = math.radians(gaze_deg) - (r[:, pelvis] + r[:, spine] + r[:, chest] + r[:, neck] + r[:, head]).mean()
    r[:, neck] += e
    return r


# His legs at rest (engine/assets/characters/survivor.dwc: hip, knee, ankle; m), his right one; the left is its mirror image.
HIP, THIGH, SHIN = 0.114, np.array([0.015, -0.424, 0.0]), np.array([0.017, -0.483, 0.0])
# How far from his middle line each ankle travels on average (m), and how much of the actor's own weaving about that is kept.
TRACK, WEAVE = {"sneak": 0.085, "walk": 0.072, "run": 0.048, "aside_l": None, "back": 0.095, "limp": 0.085}, 0.35
TOES_OUT = math.radians(4)


def frame_of(down: np.ndarray, across: np.ndarray) -> np.ndarray:
    """The turn whose y axis is -down and whose x axis is as near `across` as that allows (n, 3 each -> n, 3, 3)."""
    y = -down / np.linalg.norm(down, axis=-1, keepdims=True)
    x = across - y * (across * y).sum(-1, keepdims=True)
    x /= np.linalg.norm(x, axis=-1, keepdims=True)
    return np.stack([x, y, np.cross(x, y)], -1)


def mirrored(rows: np.ndarray) -> np.ndarray:
    """The loop as his mirror image does it: left for right, and half a loop on, so it too begins with the left foot down."""
    return 2 * symmetric(rows) - rows


def hinged(rows: np.ndarray, track: float | None) -> np.ndarray:
    """The legs set again so that a knee is a hinge. The actor's skeleton has its legs set otherwise than the rig's: carried over as
    they were, its angles turned the thighs out and bent the knees sideways, and he ran bow-legged. Kept: how far fore and aft and how
    high each ankle goes, so his stride and where his feet plant. New: each knee points the way he goes (a little out), the ankles
    travel `track` from his middle line (None: as far as the actor's do, for steps to the side), and the feet point ahead.

    ELI5: the puppet's strings pull the feet along the same path as before; the legs between are now built like legs."""
    r = rows.copy()
    col = {n: 3 + 3 * k for k, (n, _) in enumerate(JOINTS)}
    at = lambda n: from_euler_yxz(rows[:, col[n]:col[n] + 3])  # noqa: E731
    P = at("J_PELVIS")
    for side, s in (("L", -1.0), ("R", 1.0)):
        flip = np.array([s, 1, 1])
        b1, b2, hip = THIGH * flip, SHIN * flip, np.array([HIP * s, 0, 0])
        T = P @ at(f"J_HIP_{side}")
        S = T @ at(f"J_KNE_{side}")
        F = S @ at(f"J_ANK_{side}")
        root = P @ hip
        a = T @ b1 + S @ b2                                    # hip to ankle, as he goes: x right, y up, -z ahead
        out = s * (root + a)[:, 0]
        if track is not None:
            a[:, 0] = s * (track + WEAVE * (out - out.mean())) - root[:, 0]
        l1, l2 = np.linalg.norm(b1), np.linalg.norm(b2)
        n = np.linalg.norm(a, axis=1)
        a *= (np.minimum(n, 0.998 * (l1 + l2)) / n)[:, None]
        n = np.linalg.norm(a, axis=1, keepdims=True)
        u = a / n
        ahead = np.tile([s * math.sin(TOES_OUT), 0.0, -math.cos(TOES_OUT)], (len(a), 1))
        e = ahead - u * (ahead * u).sum(1, keepdims=True)
        e /= np.linalg.norm(e, axis=1, keepdims=True)
        cos = np.clip((l1 ** 2 + n ** 2 - l2 ** 2) / (2 * l1 * n), -1, 1)
        thigh = l1 * (cos * u + np.sqrt(1 - cos ** 2) * e)
        axis = np.cross(u, e)                                  # the hinge: across him
        rest1, rest2 = (frame_of(b[None], np.array([[1.0, 0, 0]]))[0] for b in (b1, b2))
        T1, S1 = frame_of(thigh, axis) @ rest1.T, frame_of(a - thigh, axis) @ rest2.T
        pitch = lambda M: np.arctan2(-(M @ [0, 0, 1.0])[:, 1], (M @ [0, 0, 1.0])[:, 2])  # noqa: E731   (nose up or down, seen from the side)
        bend = np.unwrap(pitch(F) - pitch(S))
        bend = (bend + math.pi) % (2 * math.pi) - math.pi
        for name, M in ((f"J_HIP_{side}", np.swapaxes(P, 1, 2) @ T1), (f"J_KNE_{side}", np.swapaxes(T1, 1, 2) @ S1)):
            r[:, col[name]:col[name] + 3] = np.unwrap(euler_yxz(M), axis=0)
        r[:, col[f"J_ANK_{side}"]:col[f"J_ANK_{side}"] + 3] = np.stack([bend, np.zeros(len(bend)), np.zeros(len(bend))], -1)
    return r


HINGED = "// Legs: hinged() (each knee a hinge that points the way he goes)."


# His arms at rest: hanging, as his .dwc has them (m), the right one; the left is its mirror image.
UPPER, FORE = np.array([0.032, -0.260, 0.002]), np.array([0.036, -0.291, 0.003])


def arm_angles(m: bvh.Motion, G: np.ndarray, P: np.ndarray) -> np.ndarray:
    """(frames, 8): each arm (left, right) as the rig turns it: the shoulder's three angles and the elbow's bend. The actor's arms were built
    stretched out to the side and his bones are his own, so what's carried over is where the upper arm and the forearm point, seen from his
    chest, and which way the elbow folds."""
    C = G[:, m.joint("Chest4")]
    cols = []
    for side, s in (("Left", -1.0), ("Right", 1.0)):
        sh, el, wr = (P[:, m.joint(side + n)] for n in ("Shoulder", "Elbow", "Wrist"))
        see = lambda v: np.einsum("fji,fj->fi", C, v) @ A  # noqa: E731   (in his chest's frame, the rig's axes)
        u, f = see(el - sh), see(wr - el)
        u /= np.linalg.norm(u, axis=1, keepdims=True)
        f /= np.linalg.norm(f, axis=1, keepdims=True)
        flip = np.array([s, 1, 1])
        b1, b2 = UPPER * flip, FORE * flip
        hinge = np.cross(u, f)                                  # across the fold: + x with the forearm coming forward
        hinge += 0.12 * np.array([0.94, 0, -0.34 * s])           # (a straight arm has none to see: the way an elbow hangs)
        hinge /= np.linalg.norm(hinge, axis=1, keepdims=True)
        across = hinge
        bend = np.arctan2(np.einsum("fi,fi->f", np.cross(u, f), across), np.einsum("fi,fi->f", u, f))
        rest = frame_of(b1[None], np.array([[1.0, 0, 0]]))[0]
        R = frame_of(u, across) @ rest.T
        straight = math.acos(np.clip(b1 @ b2 / np.linalg.norm(b1) / np.linalg.norm(b2), -1, 1))
        cols += [euler_yxz(R), np.maximum(bend - straight, 0)[:, None]]
    return np.concatenate(cols, 1)


def bake_arms(src: Path, g: dict) -> np.ndarray:
    """(SAMPLES, 8): the loop of his arms, from the same strides as the legs' (closed, and as even as they are)."""
    m, local, G, P, order, _ = strides(src, g)
    x = arm_angles(m, G, P)
    held = np.concatenate([[g.get("ahead", 0.0), 0, s * g.get("out", 0.0), g.get("bent", 0.0)] for s in (-1, 1)])

    def one(i0, i1):
        """A stride of it, its angles running on (unwrapped), about as near nothing as they come."""
        y = np.unwrap(x[i0:i1 + 1], axis=0)
        return resample(y - 2 * math.pi * np.round(y.mean(0) / (2 * math.pi)), SAMPLES)

    if g["take"] == "ID":
        loop = one(*order[0])
        k = np.linspace(0, 1, SAMPLES, endpoint=False)[:, None]
        return loop + (loop[0] - loop[-1]) * k + held
    loop = np.mean([one(*span) for span in order], axis=0)
    loop = loop + (loop[0] - (2 * loop[-1] - loop[-2])) * np.linspace(0, 1, SAMPLES, endpoint=False)[:, None]
    half = np.roll(loop, -SAMPLES // 2, axis=0)
    other = np.concatenate([half[:, 4:] * [1, -1, -1, 1], half[:, :4] * [1, -1, -1, 1]], 1)
    loop = (loop + other) / 2
    loop = loop.mean(0) + (loop - loop.mean(0)) * g.get("more", 1.0)
    return loop + held


def reset_legs(path: Path = OUT) -> list[str]:
    """Runs hinged() over the loops already baked (the capture isn't needed), if that wasn't done yet."""
    text = path.read_text()
    if HINGED in text:
        return []
    done = []
    for name, track in TRACK.items():
        m = re.search(rf"(const float CLIP_{name.upper()}\[\] = {{\n)(.*?)(}};)", text, re.S)
        rows = np.array([float(v) for v in re.findall(r"-?\d+\.\d+", m.group(2))]).reshape(-1, 3 + 3 * len(JOINTS))
        body = "".join("    " + ", ".join(f"{v:.5f}f" for v in q) + ",\n" for q in hinged(rows, track))
        text = text[:m.start(2)] + body + text[m.end(2):]
        done.append(name)
    path.write_text(text.replace("\nconst float", f"\n{HINGED}\n\nconst float", 1))
    return done


def angles(clip: dict) -> np.ndarray:
    """(SAMPLES, 3 + 3 * len(JOINTS)): the pelvis's offset, then each joint's (x, y, z), unwrapped
    along the loop and closed (the last sample runs smoothly into the first)."""
    cols = [clip["off"]]
    for name, _ in JOINTS:
        e = euler_yxz(clip["rot"][name])
        e = np.unwrap(e, axis=0)
        cols.append(e)
    x = np.concatenate(cols, axis=1)
    gap = x[0] - (2 * x[-1] - x[-2])                      # where the loop would land vs where it starts
    ramp = np.linspace(0, 1, len(x), endpoint=False)[:, None]
    return x + gap * ramp


def strides(src: Path, g: dict):
    """The capture, posed, and the strides of it to use: those the way asked for, straight, nearest its speed."""
    m = bvh.read(src / "100STYLE" / g["style"] / f"{g['style']}_{g['take']}.bvh")
    local = bvh.local_rotations(m)
    G, P = bvh.forward_kinematics(m, local)
    lo, hi = usable(g["style"], g["take"], src) or (0, len(P) - 1)
    if g["take"] == "ID":
        i0 = max(lo, len(P) // 3)
        return m, local, G, P, [(i0, min(i0 + int(g["seconds"] / m.frame_time), hi))], np.zeros(1)
    way = g.get("way", 0)
    spans = [(i0, i1) for i0, i1 in gait_cycles(m, P) if i0 >= lo and i1 <= hi and straightness(P, i0, i1) < (25 if way else 10)
             and abs((way_of(G, P, i0, i1) - way + 180) % 360 - 180) < 30]
    speeds = np.array([np.hypot(*(P[i1, 0, [0, 2]] - P[i0, 0, [0, 2]])) / 100 / ((i1 - i0) * m.frame_time) for i0, i1 in spans])
    order = np.argsort(np.abs(speeds - g["speed"]))
    near = [k for k in order if abs(speeds[k] - g["speed"]) <= 0.15 * g["speed"]]
    order = (near if len(near) >= 3 else list(order[:3]))[: g["average"]]   # (cycles far off the speed would blur it)
    return m, local, G, P, [spans[k] for k in order], speeds[order]


def bake_gait(src: Path, g: dict) -> dict:
    m, local, G, P, order, speeds = strides(src, g)
    if g["take"] == "ID":   # idle: a stretch of standing, looped
        n = int(g["seconds"] / m.frame_time)
        start = len(P) // 3
        frames = np.arange(start, start + n)
        root = P[frames, 0] / 100.0
        heading = float(np.arctan2(*np.mean([(G[f, 0] @ [0, 0, 1])[[0, 2]] for f in frames], axis=0)))
        H = bvh.ry(np.array(heading))
        off = (root - root.mean(axis=0)) @ H
        off[:, 1] = root[:, 1]
        off = off @ A
        rots = joint_rotations(m, local)
        rot = {n_: A @ R[frames] @ A for n_, R in rots.items()}
        rot["J_PELVIS"] = A @ (H.T @ G[frames, 0]) @ A
        clip = {"off": resample(off, SAMPLES * 3), "rot": {k: resample(v, SAMPLES * 3) for k, v in rot.items()},
                "stride": 0.0, "time": float(n * m.frame_time)}
        for k in clip["rot"]:
            clip["rot"][k] = np.array([orthonormal(M) for M in clip["rot"][k]])
        return {"clip": clip, "source": m, "cycles": 1}
    cycles = [cycle(m, local, G, P, *span, g.get("way", 0)) for span in order]
    return {"clip": average_cycle(cycles), "source": m, "cycles": len(cycles), "speeds": speeds.tolist(),
            "symmetric": g.get("mirror", True)}


def write_inc(baked: dict, path: Path = OUT) -> None:
    lines = ["// damned_waters/engine/src/mocap_clips.inc",
             "// Purpose: motion-captured gait cycles baked onto the rig by tools/anim/bake_mocap.py (do not edit:",
             "// re-bake). From the 100STYLE dataset (Mason, Starke, Komura 2022; CC BY 4.0, docs/motion_credits.md).",
             "// Per clip: its stride (m) and time (s) as captured, the capture's standing hip height and leg length",
             "// (m: the engine scales by the rig's), and SAMPLES rows of: the pelvis's offset (x, y, z: m, y the height",
             "// above the floor) and the joints of mocap::JOINTS as the rig's angles (x, y, z: radians).", HINGED, ""]
    for name, b in baked.items():
        clip, m = b["clip"], b["source"]
        rows = angles(clip)
        if b.get("symmetric"):
            rows = symmetric(rows)
        rows = posture(rows, b["gait"]["trunk"], b["gait"]["gaze"])
        if b["gait"].get("square"):
            rows = square(rows)
        if name in TRACK:
            rows = hinged(rows, TRACK[name])
        for name_, rows_ in ((name, rows), *([("aside", mirrored(rows))] if name == "aside_l" else [])):
            lines += said(name_, rows_, clip, m)
    path.write_text("\n".join(lines))


def said(name: str, rows: np.ndarray, clip: dict, m: bvh.Motion) -> list[str]:
    """A loop as the engine reads it."""
    return [f"const float CLIP_{name.upper()}[] = {{", *("    " + ", ".join(f"{v:.5f}f" for v in r) + "," for r in rows), "};",
            f"const Clip {name.upper()}{{\"{name}\", {clip['stride']:.4f}f, {clip['time']:.4f}f, "
            f"{rest_hip_height(m) / 100:.4f}f, {leg_length(m) / 100:.4f}f, {len(rows)}, CLIP_{name.upper()}}};", ""]


def add(baked: dict, arms: dict, path: Path = OUT) -> None:
    """Puts these loops in, in place of any of the same names, and leaves the rest as they are."""
    text = path.read_text()
    for name, b in baked.items():
        clip, m = b["clip"], b["source"]
        rows = angles(clip)
        rows = posture(symmetric(rows) if b.get("symmetric") else rows, b["gait"]["trunk"], b["gait"]["gaze"])
        rows = square(rows) if b["gait"].get("square") else rows
        rows = hinged(rows, TRACK[name]) if name in TRACK else rows
        for n, r in ((name, rows), *([("aside", mirrored(rows))] if name == "aside_l" else [])):
            text = re.sub(rf"const float CLIP_{n.upper()}\[\] = {{\n.*?}};\nconst Clip {n.upper()}{{[^\n]*\n\n?", "", text, flags=re.S)
            text = text.rstrip("\n") + "\n\n" + "\n".join(said(n, r, clip, m))
    for name, rows in arms.items():
        n = name.upper()
        text = re.sub(rf"const float ARMS_{n}\[\] = {{\n.*?}};\n\n?", "", text, flags=re.S)
        text = text.rstrip("\n") + f"\n\nconst float ARMS_{n}[] = {{\n" + "".join("    " + ", ".join(f"{v:.5f}f" for v in r) + ",\n" for r in rows) + "};\n"
    path.write_text(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--legs", action="store_true", help="only set the legs of the loops already baked")
    ap.add_argument("--src", help="the directory holding 100STYLE/ (unzipped from Zenodo record 8127870)")
    ap.add_argument("--only", help="just these loops (comma between them; arms: his empty hands'), the others left as they are")
    a = ap.parse_args(argv)
    if a.legs:
        print("legs set again:", ", ".join(reset_legs()) or "none (they were already)")
        return
    if not a.src:
        ap.error("--src or --legs")
    only = a.only.split(",") if a.only else None
    baked, report = {}, {}
    for name, g in GAITS.items():
        if only and name not in only:
            continue
        b = bake_gait(Path(a.src), g)
        b["gait"] = g
        baked[name] = b
        c = b["clip"]
        report[name] = {"style": g["style"], "take": g["take"], "cycles averaged": b["cycles"], "stride_m": round(c["stride"], 3),
                        "time_s": round(c["time"], 3), "speed_mps": round(c["stride"] / c["time"], 3) if c["stride"] else 0,
                        "speeds": [round(v, 2) for v in b.get("speeds", [])]}
    if only is None:
        write_inc(baked)
    add({} if only is None else baked, {n: bake_arms(Path(a.src), g) for n, g in ARMS.items()} if only is None or "arms" in only else {})
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
