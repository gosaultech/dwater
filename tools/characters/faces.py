# damned_waters/tools/characters/faces.py
"""Purpose: gives a finished, baked head its expressions. MakeHuman's expression units (CC0: small moves of the face named after
the muscles that make them, much as FACS does) are worked out on the plain body the character was made from, then carried over
to the baked mesh: each of its points moves as the skin nearest it does, looking the same way (or the lower lip would follow the
upper). Out: engine/assets/characters/<name>.face, read by engine/src/face_file.cpp.

  python3 tools/characters/faces.py survivor

The file: "DWF1", u32 units; for each: u8 name length, name, u32 parts; for each part: u8 name length, name, u32 points, then a
point at a time: u16 which, 3 x i16 how it moves (1/20 mm), 3 x i8 how its normal turns (1/127). Then the lids, which don't slide but
swing round the eyeball like a visor: u32 entries (a part, an eye); for each: u8 name length, name, u8 eye (0 his left), u32 points,
then u16 which, 2 x i16: how far it turns when the upper lid shuts, and when the lower one rises to meet it (1/10000 of a radian).

ELI5: the plain body practises pulling faces in front of the mirror; every point of the finished head is told which bit of skin
to copy.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body as bm  # noqa: E402
import dwc  # noqa: E402
import mhdata  # noqa: E402

OUT = HERE.parents[1] / "engine" / "assets" / "characters"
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
# How his own face differs from the plain body's, for good: MakeHuman's modelling shapes. His mouth stood out like a muzzle over a short chin.
OWN = {"survivor": {"mouth/mouth-trans-backward": 0.75, "mouth/mouth-scale-horiz-incr": 0.35, "mouth/mouth-philtrum-volume-decr": 0.5, "mouth/mouth-cupidsbow-incr": 0.5,
                    "mouth/mouth-upperlip-volume-incr": 0.35, "mouth/mouth-angles-down": 0.25, "chin/chin-prominent-incr": 0.55, "chin/chin-width-incr": 0.35, "chin/chin-bones-incr": 0.35,
                    "nose/nose-scale-horiz-decr": 0.45, "nose/nose-flaring-decr": 0.4, "nose/nose-point-width-decr": 0.4,
                    "cheek/l-cheek-bones-incr": 0.4, "cheek/r-cheek-bones-incr": 0.4, "cheek/l-cheek-inner-decr": 0.25, "cheek/r-cheek-inner-decr": 0.25}}
WHO = {"survivor": (dict(gender=1.0, age_years=26, muscle=0.62, weight=0.45, height=0.5, proportions=0.7, african=1.0, caucasian=0.0), "african")}      # (as cast.py makes him)
PARTS = {"survivor": ("body", "lashes_l1", "lashes_l2", "lashes_r1", "lashes_r2", "teeth_up", "teeth_lo", "tongue")}


def carry(P: np.ndarray, N: np.ndarray, V: np.ndarray, VN: np.ndarray, tris: np.ndarray, near: int = 24) -> tuple[np.ndarray, np.ndarray]:
    """For points P facing N: the triangle of the skin (V, VN) each lies on, and where in it (barycentric)."""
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


def lining(q: np.ndarray, N: np.ndarray) -> np.ndarray:
    """The inside of his lips and cheeks lies so close under the skin that it comes through when they move: it goes in by 2.5 mm.
    q: from the middle of his eyes (m), N: which way each point faces (the lining faces into his mouth: +z)."""
    round_mouth = np.clip((0.038 - np.abs(q[:, 0])) / 0.006, 0, 1) * np.clip((0.027 - np.abs(q[:, 1] + 0.074)) / 0.006, 0, 1) * (q[:, 2] < 0.004)
    return N * (0.0025 * round_mouth * np.clip((N[:, 2] - 0.1) / 0.4, 0, 1))[:, None]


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


def expressions(data: Path, macro: dict, folk: str, own: dict) -> tuple[bm.Body, dict[str, tuple[np.ndarray, np.ndarray]]]:
    """The plain body, and for each move how its skin shifts and its normals turn."""
    plain = bm.build(data, mhdata.Macro(**macro))
    out = {}
    for name, mix in {**UNITS, "own": {f"/{k}": w for k, w in own.items()}}.items():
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


def finer(part, spots: list[tuple[np.ndarray, float]], longest: float) -> bool:
    """Splits the part's triangles round some spots (a place, how far round it) until no edge there is longer than `longest`: a lid
    has to be able to bend. The surface stays where it was; halves of an edge on the maps' seam split alike, so it can't open."""
    P, T = np.asarray(part.pos, float), np.asarray(part.tris, np.int64)
    near = np.zeros(len(P), bool)
    for at, r in spots:
        near |= np.linalg.norm(P - at, axis=1) < r
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    E = np.unique(E, axis=0)
    cut = E[near[E].all(1) & (np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) > longest)]
    if not len(cut):
        return False
    a, b = cut[:, 0], cut[:, 1]
    mid = {(int(i), int(j)): len(P) + k for k, (i, j) in enumerate(cut)}
    half = lambda v: (np.asarray(v, float)[a] + np.asarray(v, float)[b]) / 2  # noqa: E731
    n = half(part.nrm)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    ids, w = blend(part.joints, part.weights, a, b)
    grow = {"pos": half(part.pos), "nrm": n, "col": np.round(half(part.col)), "mat": np.asarray(part.mat)[a], "region": np.asarray(part.region)[a], "joints": ids, "weights": w,
            "aux": half(part.aux) if part.aux is not None else None, "uv": half(part.uv) if part.uv is not None else None}
    for k, v in grow.items():
        old = getattr(part, k)
        if old is not None and v is not None:
            setattr(part, k, np.concatenate([np.asarray(old), v.astype(np.asarray(old).dtype)]))
    out = []
    for t in T.tolist():
        m = [mid.get((min(t[i], t[(i + 1) % 3]), max(t[i], t[(i + 1) % 3]))) for i in range(3)]
        k = sum(q is not None for q in m)
        if k == 0:
            out.append(t)
        elif k == 3:
            out += [[t[0], m[0], m[2]], [m[0], t[1], m[1]], [m[2], m[1], t[2]], m]
        else:
            while m[0] is None or (k == 2 and m[1] is None):          # turned so that the first edge (and the second) is the split one
                t, m = t[1:] + t[:1], m[1:] + m[:1]
            out += [[t[0], m[0], t[2]], [m[0], t[1], t[2]]] if k == 1 else [[m[0], t[1], m[1]], [t[0], m[0], m[1]], [t[0], m[1], t[2]]]
    part.tris = np.array(out, dtype=np.asarray(part.tris).dtype)
    return True


def blend(joints, weights, a, b) -> tuple[np.ndarray, np.ndarray]:
    """The four strongest joints of the middle between points a and b, and their weights."""
    J, W = np.asarray(joints), np.asarray(weights, float)
    ids, w = np.zeros((len(a), 4), J.dtype), np.zeros((len(a), 4))
    for k in range(len(a)):
        both: dict[int, float] = {}
        for i in (a[k], b[k]):
            for j, v in zip(J[i], W[i]):
                both[int(j)] = both.get(int(j), 0.0) + v / 2
        top = sorted(both.items(), key=lambda q: -q[1])[:4]
        for s, (j, v) in enumerate(top):
            ids[k, s], w[k, s] = j, v
    return ids, w / np.maximum(w.sum(1, keepdims=True), 1e-9)


def make(name: str) -> tuple[dict, list]:
    macro, folk = WHO[name]
    plain, moves = expressions(mhdata.fetch(), macro, folk, OWN[name])
    ch = dwc.read(OUT / f"{name}.dwc")
    by = {p.name: p for p in ch.parts}
    eyes = [by[f"eye_{s}"].pos.mean(0) for s in "lr"]
    # He stands in boots: his head is higher than the plain body's. Hold the two together by the eyes.
    own = [plain.V[np.unique(plain.groups[f"helper-{s}-eye"])].mean(0) for s in "lr"]
    plain.V = plain.V + (np.mean(eyes, 0) - np.mean(own, 0))
    skin = by["body"]
    mouth = np.array([0.0, eyes[0][1] - 0.069, skin.pos[:, 2].min() + 0.012])
    split = 0
    while split < 4 and finer(skin, [(e + [0, 0, -0.008], 0.026) for e in eyes], 0.0021) | finer(skin, [(mouth, 0.034)], 0.0034):
        split += 1
    if split:
        dwc.write(OUT / f"{name}.dwc", ch)
        print(f"[face] {name}: a finer mesh round the eyes and the mouth, now {len(skin.pos)} points")
    q = plain.body_quads
    face = plain.V[q].mean(1)[:, 1] > ch.joints[3][1] - 0.12                   # the neck and up
    tris = np.concatenate([q[face][:, [0, 1, 2]], q[face][:, [0, 2, 3]]])
    units = {u: {} for u in moves}
    for part in ch.parts:
        if part.name not in PARTS[name]:
            continue
        P, N = np.asarray(part.pos, float), np.asarray(part.nrm, float)
        up = np.nonzero(P[:, 1] > ch.joints[3][1] - 0.08)[0]
        lash = part.name.startswith("lashes")
        if lash:                                                                # each hair goes with the edge of the lid it grows from, whichever way it points
            edge = plain.body_ids[np.linalg.norm(plain.V[plain.body_ids] - eyes["lr".index(part.name[7])], axis=1) < 0.021]
            root = np.repeat(edge[cKDTree(plain.V[edge]).query(P[up].mean(0))[1]], len(up))
        else:
            tri, w = carry(P[up], N[up], plain.V, plain.N, tris)
        for u, (dV, dN) in moves.items():
            d, n = (dV[root], np.zeros((len(up), 3))) if lash else ((a[tris[tri]] * w[..., None]).sum(1) for a in (dV, dN))
            if part.name in ("teeth_lo", "tongue"):                             # (they are carried by the jaw's own opening, whole)
                chin = plain.V[plain.body_ids]
                k = np.argmin(np.linalg.norm(chin - [0, ch.joints[5][1] - 0.075, chin[:, 2].min()], axis=1))
                d, n = np.repeat(dV[plain.body_ids[k]][None], len(up), 0) * (u == "mouth_open"), np.zeros_like(n)
            if part.name in ("teeth_up", "teeth_lo", "tongue") and u == "own":     # (and they go back as far as his lips do)
                lips = plain.body_ids[np.linalg.norm(plain.V[plain.body_ids] - mouth, axis=1) < 0.012]
                d, n = np.repeat([[0.0, -0.0022 * (part.name == "teeth_up"), float(dV[lips, 2].mean())]], len(up), 0), np.zeros_like(n)      # (and the upper ones come a little into view)
            elif part.name == "teeth_up":
                d = np.zeros_like(d)
            if u == "own" and part.name == "body":                             # (skin outside and in goes along alike, or the corners of the mouth would tear)
                near = cKDTree(P[up]).query(P[up], k=40)
                g = np.exp(-(near[0] / 0.0045) ** 2)[..., None]
                away = np.min([np.linalg.norm(P[up] - e, axis=1) for e in eyes], 0)
                hold = np.clip((away - 0.016) / 0.012, 0, 1)[:, None] ** 2     # (his lids stay on his eyes)
                d, n = ((v[near[1]] * g).sum(1) / g.sum(1) * hold for v in (d, n))
                d = d + lining(P[up] - np.mean(eyes, 0), N[up])
            if not lash:
                d, n = welded(P[up], d, n)
            on = np.linalg.norm(d, axis=1) > 0.00006
            if on.any():
                units[u][part.name] = (up[on], d[on], n[on])
    swing = []
    for e, at in enumerate(eyes):
        ball = float(np.linalg.norm(by[f"eye_{'lr'[e]}"].pos - at, axis=1).max())
        up, low, edges = lids(np.asarray(skin.pos, float), at, ball)
        up, low = (v[:, 0] for v in welded(np.asarray(skin.pos, float), up[:, None], low[:, None]))
        on = np.nonzero((up > 1e-3) | (low > 1e-3))[0]
        swing.append(("body", e, on, up[on], low[on]))
        for k, which in ((1, "low"), (2, "up")):                              # the lashes go with their lid's edge, whole
            q = np.asarray(by[f"lashes_{'lr'[e]}{k}"].pos, float)
            s = np.arctan2(q[:, 0] - at[0], at[2] - q[:, 2])
            gap = np.interp(s, edges[0], edges[1] - edges[2]) / np.maximum(np.cos(s), 0.42)
            swing.append((f"lashes_{'lr'[e]}{k}", e, np.arange(len(q)), gap * (which == "up"), gap * (which == "low")))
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
