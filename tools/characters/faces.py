# damned_waters/tools/characters/faces.py
"""Purpose: gives a finished head its expressions. MakeHuman's expression units (CC0: small moves of the face named after the muscles that
make them, much as FACS does) are worked out on MakeHuman's plain face, then carried over to his (tools/characters/head.py): the two are
laid over each other by some forty matching spots (corners of the eyes, wings of the nose, the lips, ...), and each point of his moves as
the spot of the plain face it lies on does. Out: engine/assets/characters/<name>.face, read by engine/src/face_file.cpp.

  python3 tools/characters/faces.py survivor          (after head.py --write)

The file: "DWF1", u32 units; for each: u8 name length, name, u32 parts; for each part: u8 name length, name, u32 points, then a
point at a time: u16 which, 3 x i16 how it moves (1/20 mm), 3 x i8 how its normal turns (1/127). Then the lids, which don't slide but
swing round the eyeball like a visor: u32 entries (a part, an eye); for each: u8 name length, name, u8 eye (0 his left), u32 points,
then u16 which, 2 x i16: how far it turns when the upper lid shuts, and when the lower one rises to meet it (1/10000 of a radian).

ELI5: an actor practises pulling faces in front of the mirror. His face is pencilled on tracing paper laid over the hero's, and every
point of the hero's is told which bit of the pencilled one to copy.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body as bm  # noqa: E402
import dwc  # noqa: E402
import mhdata  # noqa: E402

OUT = HERE.parents[1] / "engine" / "assets" / "characters"
CACHE = HERE.parents[1] / "pipeline_out" / "assets" / "survivor_head.npz"          # (head.py: which lip each point goes with)
STEP, TURN = 50e-6 * 1.0, 1 / 127           # what one count is: metres / 1000 .. (0.05 mm), and a unit normal's share

# The engine's name for each move, and the units that make it (with how much of each).
UNITS = {
    "brow_down_l": {"eyebrows-left-down": 1.0}, "brow_down_r": {"eyebrows-right-down": 1.0},
    "brow_in_up_l": {"eyebrows-left-inner-up": 1.0}, "brow_in_up_r": {"eyebrows-right-inner-up": 1.0},
    "brow_up_l": {"eyebrows-left-extern-up": 0.8, "eyebrows-left-up": 0.5}, "brow_up_r": {"eyebrows-right-extern-up": 0.8, "eyebrows-right-up": 0.5},
    "nose_wrinkle": {"nose-left-elevation": 1.0, "nose-right-elevation": 1.0}, "nostrils": {"nose-left-dilatation": 1.0, "nose-right-dilatation": 1.0},
    "mouth_open": {"mouth-open": 1.0}, "lips_part": {"mouth-parling": 1.0}, "lips_press": {"mouth-compression": 1.0},
    "smile_l": {"mouth-corner-puller": 1.0}, "smile_r": {"mouth-corner-puller": 1.0}, "frown_l": {"mouth-depression": 1.0}, "frown_r": {"mouth-depression": 1.0},
    "snarl_l": {"mouth-upward-retraction": 1.0}, "snarl_r": {"mouth-upward-retraction": 1.0}, "grimace": {"mouth-retraction": 1.0}, "aside": {"/mouth/mouth-trans-in": 1.0},
    "pucker": {"mouth-pursing": 1.0}, "neck_tense": {"neck-platysma": 1.0},
}
HALF = ("smile", "frown", "snarl")          # (one unit moves both corners of the mouth: each side of him gets his own half of it)
# Matching spots on the plain face and on his: mm from the middle of the eyes, across (either side) and up, on the front of each.
SPOTS = [((0, 45), (0, 45)), ((0, 25), (0, 24)), ((0, 8), (0, 8)), ((0, -8), (0, -6)), ((0, -40), (0, -34)), ((0, -52), (0, -43.5)), ((0, -61.5), (0, -57.5)),
         ((0, -90), (0, -78.5)), ((0, -97), (0, -87)), ((0, -112), (0, -106)),
         ((15.5, -4), (14.5, -2)), ((20, -3.5), (20.5, -1.5)), ((44, -4), (44.5, -2)), ((48, -4), (47.5, -3)), ((32, 1.8), (32.5, 3.2)), ((32, -7), (32.5, -5.2)),
         ((32, 6.5), (32, 6)), ((32, -14), (32.5, -12)), ((13, 16), (13, 17)), ((32, 20), (34, 22.5)), ((54, 13), (56, 15.5)), ((30, 42), (31, 43)),
         ((20, -41), (17, -35.5)), ((12, -47), (10, -41)), ((9, -20), (8, -18)), ((26, -74), (27, -65)), ((14, -62.5), (14, -57.8)), ((14, -86), (14, -76)),
         ((33, -74), (33, -66)), ((26, -55), (25, -48)), ((44, -30), (44, -27)), ((42, -62), (39, -58)), ((30, -96), (28, -90)), ((18, -114), (17, -107))]
WHO = {"survivor": (dict(gender=1.0, age_years=26, muscle=0.62, weight=0.45, height=0.5, proportions=0.7, african=1.0, caucasian=0.0), "african")}      # (as cast.py makes him)
SPREAD = {"smile_l": 60, "smile_r": 60, "frown_l": 40, "frown_r": 40, "lips_press": 30, "pucker": 24, "grimace": 24, "snarl_l": 20, "snarl_r": 20}     # (how far a move is evened out over the skin)
PARTS = {"survivor": ("head", "lashes_l1", "lashes_l2", "lashes_r1", "lashes_r2", "teeth_lo", "tongue")}


def carry(P: np.ndarray, N: np.ndarray, V: np.ndarray, VN: np.ndarray, tris: np.ndarray, near: int = 24, lip=None, lips=None) -> tuple[np.ndarray, np.ndarray]:
    """For points P facing N: the triangle of the skin (V, VN) each lies on, and where in it (barycentric). lip: which lip each point goes
    with (0 upper, 1 lower, nan neither), lips: the same for each triangle; the wrong lip is no match, however near."""
    C = V[tris].mean(1)
    _, cand = cKDTree(C).query(P, k=near)
    best, tri, bary = np.full(len(P), np.inf), np.zeros(len(P), int), np.zeros((len(P), 3))
    for k in range(near):
        t = tris[cand[:, k]]
        a, b, c = V[t[:, 0]], V[t[:, 1]], V[t[:, 2]]
        w = closest(P, a, b, c)
        q = w[:, :1] * a + w[:, 1:2] * b + w[:, 2:] * c
        n = (VN[t] * w[..., None]).sum(1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        cost = np.linalg.norm(P - q, axis=1) + 0.006 * np.clip(1 - (n * N).sum(1), 0, 2)      # (facing away counts as twelve millimetres off)
        if lip is not None:
            cost = cost + 0.03 * np.nan_to_num(np.abs(lip - lips[cand[:, k]]))
        win = cost < best
        best[win], tri[win], bary[win] = cost[win], cand[win, k], w[win]
    return tri, bary


def closest(p, a, b, c) -> np.ndarray:
    """The weights of the point of triangle abc nearest p (projected in, then kept inside)."""
    ab, ac, ap = b - a, c - a, p - a
    d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
    d20, d21 = (ap * ab).sum(1), (ap * ac).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    v, w = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    W = np.clip(np.stack([1 - v - w, v, w], -1), 0, None)
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def lids(P: np.ndarray, eye: np.ndarray, ball: float, edges=None) -> tuple[np.ndarray, np.ndarray, tuple]:
    """For each point round an eye, how far (radians) it swings about the eye's cross axis when the upper lid comes right down, and
    when the lower comes right up. The lid's edge goes all the way to meet the other; its skin goes less and less up to the fold."""
    q = P - eye
    r = np.linalg.norm(q, axis=1)
    side, up = np.arctan2(q[:, 0], -q[:, 2]), np.arctan2(q[:, 1], np.maximum(np.hypot(q[:, 0], q[:, 2]), 1e-6))
    if edges is None:
        rim = (r < ball + 0.0035) & (q[:, 2] < 0) & (np.abs(side) < 1.25)
        at = np.linspace(-1.15, 1.15, 24)
        hi, lo = np.zeros(24), np.zeros(24)
        for k, a in enumerate(at):
            u = up[rim & (np.abs(side - a) < 0.09)]
            above, below = u[u > -0.05], u[u <= -0.05]
            hi[k], lo[k] = (above.min() if len(above) else -0.05), (below.max() if len(below) else -0.05)
        soft = np.array([0.25, 0.5, 0.25])
        hi, lo = (np.convolve(np.pad(v, 1, "edge"), soft, "valid") for v in (hi, lo))
        edges = (at, hi, lo)
    at, hi, lo = edges
    top, low = np.interp(side, at, hi), np.interp(side, at, lo)
    gap = np.maximum(top - low, 0) * np.clip((1.35 - np.abs(side)) / 0.2, 0, 1)
    near = np.clip((ball + 0.013 - r) / 0.007, 0, 1) * (q[:, 2] < 0.004)
    ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))  # noqa: E731
    mid = (top + low) / 2
    upper = np.where(up >= mid, ease(1 - (up - top - 0.06) / 0.62), 0) * near * gap
    lower = np.where(up < mid, ease(1 - (low - up - 0.04) / 0.5), 0) * near * gap
    reach = 1 / np.maximum(np.cos(side), 0.42)                                  # (off to the side a turn about the cross axis lifts less: the corners turn further)
    return upper * reach, lower * reach, edges


def half(name: str, x: np.ndarray, d: np.ndarray) -> np.ndarray:
    """One corner's share of a move that has both: all of it on its own side (his left is -x), none on the other, a centimetre between."""
    if name[:-2] not in HALF:
        return d
    t = np.clip((x if name.endswith("_r") else -x) / 0.012 + 0.5, 0, 1)
    return d * (t * t * (3 - 2 * t))[:, None]


def beside(P: np.ndarray, T: np.ndarray):
    """For each point the average of the ones it shares an edge with, as a matrix; points on one spot count as one."""
    _, same = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True)
    same = same.ravel()
    E = same[np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])]
    E = np.unique(np.sort(E[E[:, 0] != E[:, 1]], 1), axis=0)
    n = same.max() + 1
    A = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr()
    take = coo_matrix((np.ones(len(P)), (np.arange(len(P)), same)), (len(P), n)).tocsr()
    mean = diags(1 / np.maximum(np.asarray(take.sum(0)).ravel(), 1)) @ take.T
    return take @ diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A @ mean


def welded(P: np.ndarray, *moves: np.ndarray) -> tuple[np.ndarray, ...]:
    """Points on the same spot (halves of a seam in the maps) move as one, by what they'd do on average: or the skin cracks open there."""
    _, same = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True)
    same, count = same.ravel(), np.bincount(same.ravel())[:, None]
    out = []
    for m in moves:
        total = np.zeros((len(count), m.shape[1]))
        np.add.at(total, same, m)
        out.append((total / count)[same])
    return tuple(out)


def expressions(data: Path, macro: dict, folk: str) -> tuple[bm.Body, dict[str, tuple[np.ndarray, np.ndarray]]]:
    """The plain body, and for each move how its skin shifts and its normals turn."""
    plain = bm.build(data, mhdata.Macro(**macro))
    out = {}
    for name, mix in UNITS.items():
        b = bm.build(data, mhdata.Macro(**macro), {f"{u[1:]}.target" if u[0] == "/" else f"expression/units/{folk}/{u}.target": w for u, w in mix.items()})
        lift = b.V[plain.body_ids, 1].min() - plain.V[plain.body_ids, 1].min()
        out[name] = tuple(half(name, plain.V[:, 0], d) for d in (b.V - plain.V - [0, lift, 0], b.N - plain.N))
    return plain, out


def pack(units: dict[str, dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]], swing=()) -> bytes:
    """unit -> part -> (which points, metres, normals' turn), as the file holds them."""
    s = lambda t: struct.pack("<B", len(t)) + t.encode()  # noqa: E731
    out = [b"DWF1", struct.pack("<I", len(units))]
    for unit, parts in units.items():
        out += [s(unit), struct.pack("<I", len(parts))]
        for part, (ids, d, n) in parts.items():
            rec = np.zeros(len(ids), dtype=[("i", "<u2"), ("d", "<i2", 3), ("n", "i1", 3)])
            rec["i"], rec["d"], rec["n"] = ids, np.clip(np.round(d / STEP), -32767, 32767), np.clip(np.round(n / TURN), -127, 127)
            out += [s(part), struct.pack("<I", len(ids)), rec.tobytes()]
    out.append(struct.pack("<I", len(swing)))
    for part, eye, ids, up, low in swing:
        rec = np.zeros(len(ids), dtype=[("i", "<u2"), ("a", "<i2", 2)])
        rec["i"], rec["a"] = ids, np.round(np.stack([up, low], -1) * 10000)
        out += [s(part), struct.pack("<BI", eye, len(ids)), rec.tobytes()]
    return b"".join(out)


def over(P: np.ndarray, plain: np.ndarray) -> np.ndarray:
    """Points of his face (from the middle of his eyes, the rig's way round: m) moved to where they are on the plain one."""
    def lift(q, xy):                                                       # onto the front of a face, straight ahead
        near = q[(np.abs(q[:, :2] - xy) < 0.004).all(1)]
        d = np.hypot(*(near[:, :2] - xy).T)
        z = near[:, 2]
        front = z < z.min() + 0.006
        w = 1 / (d[front] + 0.0008) ** 2
        return np.array([*xy, (z[front] * w).sum() / w.sum()])
    his, its = [], []
    for a, b in SPOTS:
        for s in (-1, 1) if a[0] else (1,):
            its.append(lift(plain, np.array([a[0] * s, a[1]]) / 1000))
            his.append(lift(P, np.array([b[0] * s, b[1]]) / 1000))
    for x, y, z in ((75, -10, 60), (-75, -10, 60), (0, 100, 80), (0, 0, 160), (55, -80, 50), (-55, -80, 50), (0, -125, 60)):       # (his ears, crown and nape stay)
        his.append(np.array([x, y, z]) / 1000)
        its.append(his[-1])
    his, its = np.array(his), np.array(its)
    return P + RBFInterpolator(his, its - his, kernel="thin_plate_spline", smoothing=1e-7)(P)


def make(name: str) -> tuple[dict, list]:
    macro, folk = WHO[name]
    plain, moves = expressions(mhdata.fetch(), macro, folk)
    ch = dwc.read(OUT / f"{name}.dwc")
    by = {p.name: p for p in ch.parts}
    eyes = [by[f"eye_{s}"].pos.mean(0).astype(float) for s in "lr"]
    mid = np.mean(eyes, 0)
    V = plain.V - np.mean([plain.V[np.unique(plain.groups[f"helper-{s}-eye"])].mean(0) for s in "lr"], 0)
    q = plain.body_quads
    face = V[q].mean(1)[:, 1] > -0.16                                       # the neck and up
    tris = np.concatenate([q[face][:, [0, 1, 2]], q[face][:, [0, 2, 3]]])
    drop = -moves["mouth_open"][0][:, 1]                                    # (the lower lip is what goes down as the jaw opens)
    lips = np.clip(drop[tris].mean(1) / drop.max() * 2.2 - 0.6, 0, 1)
    which = np.load(CACHE)["lip"]
    units = {u: {} for u in moves}
    for part in ch.parts:
        if part.name not in PARTS[name]:
            continue
        P, N = np.asarray(part.pos, float), np.asarray(part.nrm, float)
        n = len(P)
        if part.name == "head":
            Q = over(P - mid, V)
            tri, w = carry(Q, N, V, plain.N, tris, 32, which, lips)
            near = beside(P + np.where(which > 0.5, 1.0, 0.0)[:, None], np.asarray(part.tris))
        elif part.name.startswith("lashes"):                                # each strip goes with the edge of the lid it grows from
            rim = np.asarray(by["head"].pos, float)
            root = np.repeat(cKDTree(rim).query(P)[1][:, None], 1, 1)[:, 0]
        for u, (dV, dN) in moves.items():
            if part.name == "head":
                d, k = ((a[tris[tri]] * w[..., None]).sum(1) for a in (dV, dN))
                fade = np.clip((P[:, 1] - mid[1] + 0.150) / 0.035, 0, 1)[:, None]        # (nothing under his collar moves)
                d, k = welded(P + np.where(which > 0.5, 1.0, 0.0)[:, None], d * fade, k * fade)
                for _ in range(SPREAD.get(u, 8)):                                                 # (even where the plain face's own points are far apart)
                    d, k = (0.4 * v + 0.6 * (near @ v) for v in (d, k))
                units[u]["_"] = d
            elif part.name.startswith("lashes"):
                d, k = np.repeat(units[u]["_"][root].mean(0)[None], n, 0), np.zeros((n, 3))
            else:                                                          # his lower teeth and tongue are carried by the jaw's own opening, whole
                chin = np.argmin(np.linalg.norm(np.asarray(by["head"].pos, float) - mid - [0, -0.098, -0.022], axis=1))
                d, k = np.repeat(units[u]["_"][chin][None], n, 0) * (u == "mouth_open"), np.zeros((n, 3))
            on = np.linalg.norm(d, axis=1) > 0.00006
            if on.any():
                units[u][part.name] = (np.nonzero(on)[0], d[on], k[on])
    for u in units.values():
        u.pop("_", None)
    skin = np.asarray(by["head"].pos, float)
    swing = []
    for e, at in enumerate(eyes):
        ball = float(np.linalg.norm(by[f"eye_{'lr'[e]}"].pos - at, axis=1).max())
        up, low, edges = lids(skin, at, ball)
        up, low = (v[:, 0] for v in welded(skin, up[:, None], low[:, None]))
        on = np.nonzero((up > 1e-3) | (low > 1e-3))[0]
        swing.append(("head", e, on, up[on], low[on]))
        for k, side in ((1, "low"), (2, "up")):                              # the lashes go with their lid's edge, whole
            q = np.asarray(by[f"lashes_{'lr'[e]}{k}"].pos, float)
            s = np.arctan2(q[:, 0] - at[0], at[2] - q[:, 2])
            gap = np.interp(s, edges[0], edges[1] - edges[2]) / np.maximum(np.cos(s), 0.42)
            swing.append((f"lashes_{'lr'[e]}{k}", e, np.arange(len(q)), gap * (side == "up"), gap * (side == "low")))
    return units, swing


def main() -> None:
    for name in sys.argv[1:] or ["survivor"]:
        units, swing = make(name)
        blob = pack(units, swing)
        (OUT / f"{name}.face").write_bytes(blob)
        for u, parts in units.items():
            print(f"[face] {name} {u:14s}", {p: (len(i), f"{np.linalg.norm(d, axis=1).max() * 1000:.1f} mm") for p, (i, d, _) in parts.items()})
        for part, e, ids, up, low in swing:
            print(f"[face] {name} lid {'lr'[e]} {part:10s} {len(ids):4d} points, up to {np.degrees(up.max()):.0f} and {np.degrees(low.max()):.0f} degrees")
        print(f"[face] {name}: {len(units)} moves, {len(blob) // 1024} KB")


if __name__ == "__main__":
    main()
