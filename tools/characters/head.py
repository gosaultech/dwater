# damned_waters/tools/characters/head.py
"""Purpose: builds the survivor's head. It starts from a sculptor's bust (Nick Scott's "African Male Bust", CC BY 4.0: tools/assets/models.json
`head_bust`, docs/model_credits.md), fits it to his body, reshapes it into him (leaner, a clear jaw, a slimmer nose), opens its mouth, and
paints his short beard and brows on its skin hair by hair. Out: the parts of his head and one set of maps for them all.

  python3 tools/assets/sketchfab.py fetch head_bust       (once)
  python3 tools/characters/head.py --look DIR             (writes DIR/head.obj + maps, to judge in a studio light: tools/characters/portrait.py)
  python3 tools/characters/head.py --write [--shade DIR/shade.png] [--body FILE]      (puts it on survivor.dwc; FILE: the body as sculpt.py left it)
  python3 tools/characters/faces.py survivor              (then: his expressions)

ELI5: a good sculptor's plaster head, softened, pressed into another man's shape, then groomed.
"""
from __future__ import annotations

import argparse
import collections
import heapq
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dwc  # noqa: E402
import gltf  # noqa: E402
import hairs  # noqa: E402

REPO = HERE.parents[1]
OUT = REPO / "engine" / "assets" / "characters"
CACHE = REPO / "pipeline_out" / "assets" / "survivor_head.npz"          # (for faces.py: which lip each point goes with)
BUST = REPO / "pipeline_out" / "assets" / "sketchfab" / "head_bust" / "gltf"
SCALE = 0.0645                                     # m to one of the bust's units: 64 mm between his eyes
SIZE = 2048                                        # his head's maps
MAT = 101                                          # dwc: baked, on the second set of maps (<name>_head_*.png)
PATCH = (0.445, 0.205, 0.085, 0.09)                # where on them the inside of his mouth is: the sculptor left it empty (u, v, wide, high)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, at, wide):
    return np.exp(-((np.asarray(x, float) - at) / wide) ** 2)


# ── his shape: all in the bust's own units, from the middle of its eyes (x his left, y up, z ahead) ──────────────────────────────
def shape(q: np.ndarray) -> np.ndarray:
    """Where a point of the bust goes to be his. Every move fades out smoothly, and both sides do the same."""
    x, y, z = q[:, 0].copy(), q[:, 1].copy(), q[:, 2].copy()
    ax, sg = np.abs(x), np.sign(x)
    ahead = smooth(-0.9, 0.1, z)                                          # (the face; the back of his skull stays)
    # A leaner face: the cheeks and the jaw come in, most at the corner of the jaw, not at the mouth.
    jaw = smooth(-0.35, -1.05, y) * smooth(-2.6, -1.6, y)
    ax = ax * (1 - (0.115 * jaw + 0.045 * smooth(0.6, -0.2, y) * smooth(-1.9, -1.2, y)) * smooth(0.45, 0.95, ax) * smooth(-1.5, -0.6, z))
    hollow = bump(y, -0.72, 0.30) * bump(ax, 0.72, 0.24) * ahead
    z = z - 0.060 * hollow
    ax = ax - 0.028 * hollow
    ax = ax + 0.022 * bump(y, -0.28, 0.20) * bump(ax, 0.86, 0.22) * ahead     # cheekbones
    # A longer, clearer chin.
    low = smooth(-1.05, -1.75, y) * smooth(-2.5, -1.9, y)
    y = y - 0.075 * low * smooth(0.95, 0.3, ax)
    z = z + 0.050 * bump(y, -1.60, 0.22) * bump(ax, 0.0, 0.34) * ahead
    # A slimmer nose, its bridge a little stronger.
    nose = smooth(-0.86, -0.62, y) * smooth(0.05, -0.30, y) * smooth(0.55, 0.34, ax) * smooth(0.0, 0.25, z)
    ax = ax * (1 - 0.17 * nose)
    z = z + 0.026 * bump(y, -0.22, 0.20) * bump(ax, 0.0, 0.11)
    # The crown as high as his locs expect it.
    y = y + 0.16 * smooth(0.55, 1.6, y) * y / 1.58
    z = z - 0.16 * smooth(-0.8, -2.6, z) * smooth(-1.2, 0.0, y)
    # Lips a little less heavy, the corners of the mouth a touch up.
    mouth = bump(y, -1.03, 0.16) * smooth(0.62, 0.38, ax) * smooth(0.0, 0.3, z)
    y = y + (-1.022 - y) * 0.10 * mouth + 0.012 * bump(ax, 0.40, 0.12) * bump(y, -1.02, 0.10)
    z = z - 0.018 * mouth
    # Lids at ease: a little lower over the eye than the bust's.
    lid = bump(ax, 0.50, 0.24) * (bump(y, 0.075, 0.075) * 0.016 - bump(y, -0.085, 0.05) * 0.008) * smooth(-0.15, 0.02, z)
    y = y - lid
    return np.stack([sg * ax, y, z], 1)


def normals(P: np.ndarray, T: np.ndarray, same: np.ndarray) -> np.ndarray:
    """Which way each point faces, points on one spot (`same`) together."""
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    out = np.zeros((same.max() + 1, 3))
    for k in range(3):
        a, b = P[T[:, (k + 1) % 3]] - P[T[:, k]], P[T[:, (k + 2) % 3]] - P[T[:, k]]
        c = np.arccos(np.clip((a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12), -1, 1))
        np.add.at(out, same[T[:, k]], n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12) * c[:, None])
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
    return out[same]


def spots(P: np.ndarray, step: float = 1e-4) -> np.ndarray:
    """A number for each place, shared by the points on it."""
    return np.unique(np.round(P / step).astype(np.int64), axis=0, return_inverse=True)[1].ravel()


def finer(P, N, UV, T):
    """Every triangle in four, the new points on the curve its corners' normals ask for (not on the flat): a smooth outline."""
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    E, back = np.unique(E, axis=0, return_inverse=True)
    a, b = E[:, 0], E[:, 1]
    d = P[b] - P[a]
    mid = (P[a] + P[b]) / 2 - ((d * N[a]).sum(1)[:, None] * N[a] - (d * N[b]).sum(1)[:, None] * N[b]) / 8
    n = N[a] + N[b]
    m = len(P) + back.ravel().reshape(3, -1).T
    return (np.concatenate([P, mid]), np.concatenate([N, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)]), np.concatenate([UV, (UV[a] + UV[b]) / 2]),
            np.concatenate([np.stack([T[:, 0], m[:, 0], m[:, 2]], 1), np.stack([m[:, 0], T[:, 1], m[:, 1]], 1), np.stack([m[:, 2], m[:, 1], T[:, 2]], 1), m]))


def bust() -> tuple[dict, np.ndarray]:
    """The sculpt's parts and the middle of its eyes."""
    M = {m.name.replace("_Bust_M_0", "").replace("_Low", ""): m for m in gltf.read(BUST / "scene.gltf")}
    return M, (M["eye_L"].pos.mean(0) + M["eye_R"].pos.mean(0)) / 2


# ── his grooming, in millimetres from the middle of his eyes (x his left, y up, z ahead), after shape() ──────────────────────────
MOUTH, CORNER, LIP_TOP, LIP_LOW = -66.0, 23.5, -59.5, -79.0


def lips(q):
    t = np.clip(np.abs(q[..., 0]) / CORNER, 0, 1)
    low, top = LIP_LOW + 12.0 * t ** 2.6, LIP_TOP - 6.0 * t ** 2.0 - 1.2 * bump(q[..., 0], 0, 3.0)
    return smooth(low - 0.8, low + 1.2, q[..., 1]) * smooth(top + 0.8, top - 1.2, q[..., 1]) * smooth(CORNER + 1, CORNER - 3, np.abs(q[..., 0])) * (q[..., 2] > 0)


def beard(q):
    """A short full beard, kept: 0..1 how thick it stands. A sideburn before the ear, a clean line down the cheek, fullest along the jaw
    and on the chin, trimmed a finger under the jaw; a moustache just over the lip that joins it round the mouth; the lips clear."""
    ax, y, z = np.abs(q[..., 0]), q[..., 1] + 0.7 * hairs.wobble(q, 6.0), q[..., 2] + 0.8 * hairs.wobble(q, 5.0, 3.0)
    t = np.clip(ax / CORNER, 0, 1.4)
    line = np.interp(z, [-76, -66, -59, -52, -44, -32, -18, -4, 8, 20], [14, 12, -6, -30, -47, -58, -64, -66, -68, -70])          # the cheek's edge
    neck = np.interp(z, [-74, -60, -40, -15, 5, 20], [-88, -97, -108, -118, -122, -124])                                         # and the neck's
    body = smooth(line + 2.0, line - 7.0, y) * smooth(neck - 7.0, neck + 5.0, y) * smooth(-77, -69, z)
    mouth = smooth(30.5, 36.5, ax + 0.10 * np.maximum(-y - 80, 0)) + smooth(-84.0, -90.0, y)                                          # (round his mouth it is bare, but for:)
    body = body * np.clip(mouth, 0, 1)
    top = -50.5 - 7.5 * (ax / 28.0) ** 2.2
    lip = LIP_TOP - 6.0 * np.minimum(t, 1) ** 2.0
    tache = smooth(top + 1.6, top - 1.6, y) * smooth(lip + 0.2, lip + 2.0, y) * smooth(32, 27, ax) * (1 - 0.45 * bump(ax, 0, 2.0))
    strap = smooth(5.2, 2.0, np.abs(ax - np.interp(y, [-96, -84, -70, -58], [27.5, 30.5, 30.5, 27.5]))) * smooth(-57, -62, y) * smooth(-98, -90, y)
    tuft = smooth(8.0, 4.0, ax) * smooth(LIP_LOW - 1.5, LIP_LOW - 4.0, y) * smooth(-95, -88, y)
    soft = 0.34 * smooth(LIP_LOW + 10, LIP_LOW - 2, y) * smooth(-98, -90, y) * smooth(33, 27, ax) * smooth(-2.0, -6.0, y - (LIP_LOW + 12.0 * np.minimum(t, 1) ** 2.6))     # (not quite bare beside the tuft)
    thin = 0.62 + 0.38 * smooth(-60, -92, y)                                                                                          # (thinner on the cheek than on the jaw)
    return np.clip(np.maximum.reduce([body * thin, tache * 0.88, strap * 0.80, tuft * 0.78, soft]), 0, 1) * (1 - np.clip(1.6 * lips(q), 0, 1)) * (z > -80)


def brow(q):
    ax, y = np.abs(q[..., 0]), q[..., 1]
    mid = np.interp(ax, [13, 22, 38, 50, 60], [19.0, 21.5, 24.0, 21.5, 16.5])
    half = np.interp(ax, [13, 20, 36, 50, 60], [3.0, 3.8, 3.2, 2.2, 0.7])
    return smooth(half + 1.0, half - 1.2, np.abs(y - mid)) * smooth(11.5, 18.5, ax) * smooth(61.0, 55.0, ax) * (q[..., 2] > -45)


def maps(P, N, UV, T, middle) -> dict:
    """His head's three maps: colour, which way the skin faces (at rest, x y z), and occlusion / roughness / flesh."""
    load = lambda n: np.asarray(Image.open(BUST / "textures" / f"Bust_M_{n}.png").convert("RGB").resize((SIZE, SIZE), Image.LANCZOS), np.float64)  # noqa: E731
    col, rough, tang = load("baseColor"), load("metallicRoughness")[..., 1], load("normal") / 127.5 - 1
    at, n, hit = hairs.unwrap(P, UV, T, SIZE, np.ones(len(P), bool), N)
    # the way u and v run on the skin, for the sculptor's fine normals
    e1, e2, u1, u2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]], UV[T[:, 1]] - UV[T[:, 0]], UV[T[:, 2]] - UV[T[:, 0]]
    det = u1[:, 0] * u2[:, 1] - u1[:, 1] * u2[:, 0]
    tu = (e1 * u2[:, 1:] - e2 * u1[:, 1:]) * np.sign(det)[:, None]
    acc = np.zeros_like(P)
    for k in range(3):
        np.add.at(acc, T[:, k], tu)
    tan = hairs.unwrap(P, UV, T, SIZE, np.ones(len(P), bool), acc / np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-12))[1]
    tan = tan - n * (tan * n).sum(-1, keepdims=True)
    tan /= np.maximum(np.linalg.norm(tan, axis=-1, keepdims=True), 1e-9)
    bit = np.cross(n, tan)
    q = np.where(hit[..., None], (at - middle) * 1000, 999.0)
    bag = hit & (np.arange(SIZE)[None] > (PATCH[0] - 0.004) * SIZE) & (np.arange(SIZE)[None] < (PATCH[0] + PATCH[2] + 0.004) * SIZE) & (
        np.arange(SIZE)[:, None] > (PATCH[1] - 0.004) * SIZE) & (np.arange(SIZE)[:, None] < (PATCH[1] + PATCH[3] + 0.004) * SIZE)
    q[bag] = 999.0
    soft = np.where(hit, np.clip(beard(q) + brow(q), 0, 1), 0)                     # (stubble's own grain goes where hairs come)
    tang[..., :2] *= (1 - 0.7 * soft)[..., None]
    face = tan * tang[..., :1] + bit * tang[..., 1:2] + n * np.maximum(tang[..., 2:], 0.2)
    face /= np.maximum(np.linalg.norm(face, axis=-1, keepdims=True), 1e-9)
    # Skin a little warmer and lighter than the bust's; his lips the colour of lips, not painted.
    col = np.clip(col * [1.06, 1.07, 1.06], 0, 255)
    white = (col.min(-1) > 95) & ~hit
    col[white] *= [0.86, 0.78, 0.72]                                               # (his eyes' whites aren't white)
    lip = np.where(hit, lips(q), 0)[..., None]
    grey = col.mean(-1, keepdims=True)
    col = col + lip * ((grey + (col - grey) * 0.80) * [0.80, 0.71, 0.70] - col)
    # The skin of his head under the locs is dark all over: the bust's is patchy at the temples.
    dark = gaussian_filter((np.where(hit, col.mean(-1), 255) < 62).astype(float), 9 * SIZE / 2048) * smooth(4, 20, q[..., 1]) * (q[..., 1] < 200)
    dark *= np.maximum(smooth(42, 54, q[..., 1]), smooth(-16, -30, q[..., 2]))         # (not his brows)
    edge = 3.0 * hairs.wobble(q, 4.0) + 1.5 * hairs.wobble(q, 1.6, 2.0)                      # (no ruled line)
    dark = np.maximum(dark, smooth(-22, -44, q[..., 2] + edge) * smooth(16, 34, q[..., 1] + edge) * (q[..., 1] < 200))
    col += (np.array([27.0, 22.0, 19.0]) - col) * smooth(0.22, 0.5, dark)[..., None]
    deep = np.clip((np.arange(SIZE)[:, None] / SIZE - PATCH[1]) / PATCH[3], 0, 1) * np.ones((1, SIZE))
    col[bag] = (np.array([62.0, 26.0, 24.0]) * (1 - 0.85 * smooth(0.0, 0.8, deep))[..., None])[bag]
    rough = np.where(bag, 90, rough + (232 - rough) * smooth(0.22, 0.5, dark))
    face[bag] = n[bag]
    return {"color": col, "facing": face, "rough": rough, "at": at, "hit": hit, "q": q, "bag": bag, "deep": deep}


def bitten(y: np.ndarray, upper: bool) -> np.ndarray:
    """Teeth with straight edges: the plain body's end in points. The last few millimetres of each are pressed nearly level."""
    edge = y.min() if upper else y.max()
    d = np.abs(y - edge)
    d = np.interp(d, [0.0, 0.0036, 0.0080, 1.0], [0.0, 0.0005, 0.0080, 1.0])
    return edge + d if upper else edge - d


# ── onto his body ────────────────────────────────────────────────────────────────────────────────────────────────────────────
CUT = -0.118                                        # m from his eyes: the old body's skin goes from here up; the new neck reaches down past it into his collar


def neck(P: np.ndarray, body: np.ndarray) -> np.ndarray:
    """The bust's neck and shoulders drawn in to the neck he has, from his jaw down (both in the rig's own way round, from his eyes)."""
    near = body[(body[:, 1] < -0.085) & (body[:, 1] > -0.175) & (np.abs(body[:, 0]) < 0.1)]
    axis = lambda y: np.interp(-y, [0.09, 0.12, 0.16], [0.085, 0.100, 0.112])  # noqa: E731
    polar = lambda q: (np.arctan2(q[:, 0], q[:, 2] - axis(q[:, 1])), np.hypot(q[:, 0], q[:, 2] - axis(q[:, 1])))  # noqa: E731
    a, r = polar(near)
    tree = cKDTree(np.stack([np.sin(a) * 0.06, np.cos(a) * 0.06, near[:, 1]], 1))
    b, mine = polar(P)
    d, k = tree.query(np.stack([np.sin(b) * 0.06, np.cos(b) * 0.06, P[:, 1]], 1), k=6)
    want = (r[k] / (d + 1e-3)).sum(1) / (1 / (d + 1e-3)).sum(1) - 0.0015
    back = P[:, 2] > axis(P[:, 1]) - 0.035                                            # (his throat and nape; not the chin that hangs before them)
    share = smooth(-0.096, -0.114, P[:, 1]) * np.where(back, 1.0, smooth(-0.118, -0.128, P[:, 1]))
    out = np.minimum(mine, mine + (want - mine) * share)
    q = P.copy()
    q[:, 0], q[:, 2] = np.sin(b) * out, axis(P[:, 1]) + np.cos(b) * out
    return q


def onto(ch, P, N, UV, T, M, eyes, body0) -> None:
    """Swaps the old head on the character for this one: skin, eyes, lashes; his teeth moved behind the new lips."""
    by = {p.name: p for p in ch.parts}
    old = np.mean([by[f"eye_{s}"].pos.mean(0) for s in "lr"], 0)
    keep = lambda *names: [p for p in ch.parts if p.name not in names]  # noqa: E731
    skin = by["body"]
    low = (skin.pos[:, 1] - old[1] < CUT + 0.004)[skin.tris].any(1)
    used = np.unique(skin.tris[low])
    at = np.full(len(skin.pos), -1)
    at[used] = np.arange(len(used))
    rest = {k: (None if getattr(skin, k) is None else getattr(skin, k)[used]) for k in ("pos", "nrm", "col", "mat", "region", "joints", "weights", "aux", "uv")}
    body = dwc.Part("body", tris=at[skin.tris[low]], **rest)
    turn = lambda a: np.asarray(a, float) * [-1, 1, -1]  # noqa: E731
    tree = cKDTree(body0.pos)

    def part(n, p, nr, uv, tris, soft=False):
        p = np.asarray(p, float) + old
        k = tree.query(p)[1]
        J, W = np.zeros((len(p), 4), np.uint8), np.zeros((len(p), 4), np.float32)
        J[:, 0], W[:, 0] = 4, 1                                                        # (the head's joint; the jaw opens by its shape, faces.py)
        if soft:                                                                      # the neck bends as his own did
            t = smooth(-0.085, -0.112, p[:, 1] - old[1]) * smooth(-0.02, 0.03, p[:, 2])
            t = np.maximum(t, smooth(-0.122, -0.132, p[:, 1] - old[1]))
            deep = t > 0.5
            J[deep], W[deep] = body0.joints[k[deep]], body0.weights[k[deep]]
            J[deep] = np.where(J[deep] == 5, 4, J[deep])
        return dwc.Part(n, p.astype(np.float32), np.asarray(nr, np.float32), np.full((len(p), 4), 255, np.uint8), np.full(len(p), MAT, np.uint8), body0.region[k].astype(np.uint8), J, W,
                        np.asarray(tris), np.zeros(len(p), np.float32), np.asarray(uv, np.float32))
    new = [body, part("head", P, N, UV, T, True)]
    for s in "lr":
        S = s.upper()
        ball = M[f"eye_{S}"]
        p, uv, nr = (np.concatenate([a, b]) for a, b in ((turn(shape_eye(ball, eyes)), turn(2 * (centre(ball.pos) - eyes) * SCALE - shape_eye(ball, eyes))), (ball.uv, ball.uv), (turn(ball.nrm), -turn(ball.nrm))))
        new.append(part(f"eye_{s}", p, nr, uv, ball.tris))                             # (the sculptor made only the front of it: the back half's points, unseen, put its middle where a ball's is)
        for n, m in ((f"lashes_{s}1", M[f"lash_{S}_Bot"]), (f"lashes_{s}2", M[f"lash_{S}_Top"])):
            new.append(part(n, turn(shape_eye(m, eyes)), turn(m.nrm), m.uv, m.tris))
    for n, (dy, dz) in {"teeth_up": (0.0052, -0.0035), "teeth_lo": (0.0012, -0.0012), "tongue": (0.000, -0.004)}.items():
        t = by[n]
        p = np.asarray(t.pos, float) + [0, dy, dz]
        if n != "tongue":
            p[:, 1] = bitten(p[:, 1], n == "teeth_up")
        t.pos = p.astype(np.float32)
        new.append(t)
    ch.parts = keep(*(p.name for p in new)) + new


def groom(m: dict, middle: np.ndarray) -> None:
    """Brows and beard, hair by hair, on `m`'s colour."""
    P, q, hit = m["at"], m["q"], m["hit"]
    mm = lambda p: (p - middle) * 1000  # noqa: E731
    out = lambda p: np.sign(p[:, 0] - middle[0])  # noqa: E731
    front = hit & (q[..., 2] > -90) & (q[..., 1] > -145) & (q[..., 1] < 40)
    b = np.where(front, brow(q), 0)
    m["color"] *= 1 - 0.30 * b[..., None]                                             # (the sculptor's own brows, a little stronger; and a few hairs more)
    rise = lambda p: np.interp(np.abs(mm(p)[:, 0]), [13, 21, 36, 60], [1.0, 0.45, 0.10, -0.45])  # noqa: E731
    hairs.grow(m["color"], P, front, b, lambda p: np.stack([out(p) * 0.9, rise(p), 0 * p[:, 0]], -1), 0.35, 0.0066, 0.00010, 11, 0.0)
    w = np.where(front, beard(q), 0)

    def lie(p):
        a = mm(p)
        t = np.exp(-((a[:, 1] + 55) / 6) ** 2) * (np.abs(a[:, 0]) < 30)
        return np.stack([out(p) * (0.10 + 0.85 * t), -0.9 + 0.2 * t, 0.30 * smooth(35, 60, np.abs(a[:, 0]))], -1)
    hairs.grow(m["color"], P, front, w, lie, 7.0, lambda p: np.interp(beard(mm(p)), [0.1, 0.4, 0.8], [0.0014, 0.0028, 0.0042]), 0.00010, 5, 0.24)
    m["whiskers"], m["brows"] = w, b


def bleed(a: np.ndarray, hit: np.ndarray, by: int = 6) -> np.ndarray:
    d, (i, j) = distance_transform_edt(~hit, return_indices=True)
    pad = ~hit & (d <= by)
    a[pad] = a[i[pad], j[pad]]
    return a


# ── his mouth ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def seam(q: np.ndarray, T: np.ndarray) -> list[int]:
    """The points along the bottom of the fold between his lips, corner to corner (his right to his left): where the bust is shut."""
    near = set(np.nonzero((np.abs(q[:, 0]) < 0.5) & (np.abs(q[:, 1] + 1.02) < 0.07) & (q[:, 2] > -0.1))[0].tolist())
    adj = collections.defaultdict(set)
    for a, b, c in T.tolist():
        adj[a] |= {b, c}
        adj[b] |= {a, c}
        adj[c] |= {a, b}
    ids = np.array(sorted(near))
    a, b = (int(ids[np.argmin(np.hypot(q[ids, 0] - x, q[ids, 1] + 1.02) - 0.5 * (q[ids, 2] > 0.17))]) for x in (-0.41, 0.41))
    far, back, todo = {a: 0.0}, {}, [(0.0, a)]
    while todo:
        d, v = heapq.heappop(todo)
        if v == b:
            break
        for w in adj[v] & near:
            e = d + float(np.linalg.norm(q[w] - q[v]) * np.exp(4.5 * (q[w, 2] + q[v, 2])))        # (deep is cheap)
            if e < far.get(w, 1e9):
                far[w], back[w] = e, v
                heapq.heappush(todo, (e, w))
    out = [b]
    while out[-1] != a:
        out.append(back[out[-1]])
    return out[::-1]


def opened(q: np.ndarray, T: np.ndarray, same: np.ndarray, line: list[int]) -> tuple[np.ndarray, dict[int, int]]:
    """The triangles with the mesh cut along `line` (places, by `same`; its ends stay whole): those under it get points of their own.
    Which became which."""
    S = same[T]
    around = collections.defaultdict(list)
    for i, t in enumerate(S.tolist()):
        for v in t:
            around[v].append(i)
    high = np.zeros(same.max() + 1)
    high[same] = q[:, 1]
    def fans(before, v, after):
        """The triangles round v in two lots, either side of the cut."""
        out, todo = [], set(around[v])
        while todo:
            fan, more = set(), [todo.pop()]
            while more:
                i = more.pop()
                fan.add(i)
                for j in list(todo):
                    shared = (set(S[i].tolist()) & set(S[j].tolist())) - {v}
                    if shared - {before, after}:
                        todo.discard(j)
                        more.append(j)
            out.append(fan)
        assert len(out) == 2, (v, len(out))
        return out
    lots = [fans(*k) for k in zip(line, line[1:], line[2:])]
    # Which lot is the lower: plain to see in the middle of his mouth; from there to its corners, the one that goes on from it.
    mid = len(lots) // 2
    height = [np.mean([high[w] for i in f for w in S[i] if w not in line]) for f in lots[mid]]
    low = [None] * len(lots)
    low[mid] = lots[mid][int(np.argmin(height))]
    for way in (range(mid + 1, len(lots)), range(mid - 1, -1, -1)):
        for i in way:
            last = low[i - 1 if i > mid else i + 1]
            low[i] = max(lots[i], key=lambda f: len(f & last))
    T, twin = T.copy(), {}
    for v, f in zip(line[1:-1], low):
        for i in f:
            for k in np.nonzero(S[i] == v)[0]:
                T[i, k] = twin.setdefault(int(T[i, k]), len(q) + len(twin))
    return T, twin


def inside(P: np.ndarray, upper: list[int], lower: list[int], n0: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The inside of his mouth: a bag from the edge of the cut (its upper and its lower half, corner to corner) back to his throat.
    Points, their place on the maps, triangles (numbered from n0)."""
    ring = np.array(upper + lower[::-1][1:])                                       # (once round, its first point twice: the seam of its map)
    R = P[ring]
    mid = R.mean(0)
    up = np.r_[np.ones(len(upper)), -np.ones(len(ring) - len(upper))]
    up[0] = up[len(upper) - 1] = up[-1] = 0
    rows = [R]
    for back, high, wide in ((0.004, 0.0045, 0.955), (0.014, 0.0135, 0.93), (0.034, 0.0150, 0.86), (0.052, 0.0060, 0.40)):
        q = R.copy()
        q[:, 0] = R[:, 0] * wide
        q[:, 1] = mid[1] + (R[:, 1] - mid[1]) + up * high * np.sqrt(np.clip(1 - (R[:, 0] / (np.abs(R[:, 0]).max() * 1.02)) ** 2, 0, 1))
        q[:, 2] = R[:, 2] - back
        rows.append(q)
    n, k = len(ring), len(rows)
    pts = np.concatenate(rows)
    u, v, w, h = PATCH
    uv = np.stack([np.tile(u + w * np.arange(n) / (n - 1), k), np.repeat(v + h * np.arange(k) / (k - 1), n)], 1)
    tris = []
    for r in range(k - 1):
        for i in range(n - 1):
            a, b, c, d = r * n + i, r * n + i + 1, (r + 1) * n + i, (r + 1) * n + i + 1
            tris += [[a, b, c], [b, d, c]]
    tris = np.array(tris)
    # facing into the mouth
    c = pts.mean(0)
    flat = np.cross(pts[tris[:, 1]] - pts[tris[:, 0]], pts[tris[:, 2]] - pts[tris[:, 0]])
    if ((c - pts[tris].mean(1)) * flat).sum(1).mean() < 0:
        tris = tris[:, ::-1]
    return pts, uv, tris + n0


def build():
    """His head in metres from the middle of his eyes (x his left, y up, z ahead): points, normals, places on the maps, triangles; and for
    each point which lip it goes with (0 the upper, 1 the lower, nan: neither is near)."""
    M, eyes = bust()
    head = M["head"]
    q0 = head.pos - eyes
    same = spots(head.pos)
    first = np.unique(same, return_index=True)[1]
    line = seam(q0[first], same[head.tris])                                          # (places, not points: the map may have a seam there too)
    P, UV = shape(q0) * SCALE, head.uv
    T, twin = opened(q0, head.tris, same, line)
    old = np.array(sorted(twin, key=twin.get), int)
    P, UV, place, lower = np.concatenate([P, P[old]]), np.concatenate([UV, UV[old]]), np.concatenate([same, same[old]]), np.r_[np.zeros(len(P), bool), np.ones(len(old), bool)]
    lip = whose(P, T, place, lower)
    N = normals(P, T, spots(P, 2e-6))
    n0 = len(P)
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    lip = np.concatenate([lip, (lip[E[:, 0]] + lip[E[:, 1]]) / 2])
    P, N, UV, T = finer(P, N, UV, T)
    ends, rims = {line[0], line[-1]}, []
    for side in (False, True):                                                       # the cut's two edges, now with a point more in each piece
        steps = {}
        for i, (a, b) in enumerate(E.tolist()):
            if all(lower[v] == side or place[v] in ends for v in (a, b)):
                steps[(int(place[a]), int(place[b]))], steps[(int(place[b]), int(place[a]))] = (a, n0 + i, b), (b, n0 + i, a)
        rim = [steps[(line[0], line[1])][0]]
        for a, b in zip(line, line[1:]):
            rim += list(steps[(a, b)][1:])
        rims.append(rim)
    P[rims[1]] = P[rims[0]]                                                          # (shut, they lie on each other exactly)
    N = normals(P, T, spots(P, 2e-6))
    bag, buv, bt = inside(P, rims[0], rims[1], len(P))
    halves = np.array([0.0] * len(rims[0]) + [1.0] * (len(rims[1]) - 1))
    halves[[0, len(rims[0]) - 1, -1]] = 0.5
    bn = normals(bag, bt - len(P), spots(bag, 2e-6))
    P, N, UV, T = np.concatenate([P, bag]), np.concatenate([N, bn]), np.concatenate([UV, buv]), np.concatenate([T, bt])
    return M, eyes, P, N, UV, T, np.concatenate([lip, np.tile(halves, len(bag) // len(halves))])


def whose(P: np.ndarray, T: np.ndarray, place: np.ndarray, lower: np.ndarray, reach: float = 0.024) -> np.ndarray:
    """0 for what goes with his upper lip, 1 for his lower, between them round the corners; nan further than `reach` (m) from both."""
    key = np.unique(place * 2 + lower, return_inverse=True)[1].ravel()                # (seams of the map are no obstacle; the cut is)
    n = key.max() + 1
    Q = np.zeros((n, 3))
    Q[key] = P
    adj = collections.defaultdict(dict)
    for t in key[T].tolist():
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            adj[a][b] = adj[b][a] = float(np.linalg.norm(Q[a] - Q[b]))

    def spread(y):
        far = np.full(n, np.inf)
        seeds = np.nonzero((np.abs(Q[:, 0]) < 0.018) & (np.abs(Q[:, 1] - y) < 0.0030) & (Q[:, 2] > 0.026))[0]
        assert len(seeds), y
        far[seeds] = 0
        todo = [(0.0, int(s)) for s in seeds]
        while todo:
            d, v = heapq.heappop(todo)
            if d > far[v] or d > 0.06:
                continue
            for w, e in adj[v].items():
                if d + e < far[w]:
                    far[w] = d + e
                    heapq.heappush(todo, (d + e, w))
        return far
    up, low = spread(-0.0605), spread(-0.0745)
    near = np.minimum(up, low) < reach
    out = np.full(n, np.nan)
    out[near] = smooth(-0.006, 0.006, np.minimum(up[near], 0.1) - np.minimum(low[near], 0.1))
    return out[key]


def centre(P: np.ndarray) -> np.ndarray:
    """The middle of the ball that points lie on."""
    a, *_ = np.linalg.lstsq(np.c_[2 * P, np.ones(len(P))], (P ** 2).sum(1), rcond=None)
    return a[:3]


def shape_eye(m, eyes):
    """An eye or its lashes move as one, by what the skin round them does."""
    q = m.pos - eyes
    return (q if not m.name.startswith("lash") else shape(q)) * SCALE


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--look", default="")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--shade", default="", help="how open to the light each spot is (portrait.py --shade)")
    ap.add_argument("--body", default=str(OUT / "survivor.dwc"))
    A = ap.parse_args(argv)
    M, eyes, P, N, UV, T, lip = build()
    middle = np.zeros(3)
    m = maps(P, N, UV, T, middle)
    groom(m, middle)
    if A.write:
        ch = dwc.read(Path(A.body))
        old = np.mean([p.pos.mean(0) for p in ch.parts if p.name in ("eye_l", "eye_r")], 0)
        body0 = next(p for p in ch.parts if p.name == "body")
        turn = np.array([-1, 1, -1])                                                  # (the rig faces -z)
        Q = neck(P * turn, body0.pos - old)
        moved = np.linalg.norm(Q - P * turn, axis=1) > 1e-6
        n = N * turn
        n[moved] = normals(Q, T, spots(Q, 2e-6))[moved]
        onto(ch, Q, n, UV, T, M, eyes, body0)
        dwc.write(OUT / "survivor.dwc", ch)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(CACHE, lip=lip)
        write_maps(m, A.shade)
        print("[head] on his body:", len(P), "points,", len(T), "triangles")
    if A.look:
        out = Path(A.look)
        out.mkdir(parents=True, exist_ok=True)
        save = lambda n, x: Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(out / n)  # noqa: E731
        save("color.png", bleed(m["color"].copy(), m["hit"]) + 0.5)
        save("facing.png", bleed((m["facing"] + 1) * 127.5, m["hit"]) + 0.5)
        save("rough.png", m["rough"])
        with open(out / "head.obj", "w") as f:
            n0 = 1
            for name, p, n, uv, t in [("head", P, N, UV, T)] + [(k, shape_eye(v, eyes), v.nrm, v.uv, v.tris) for k, v in M.items() if k.startswith(("eye", "lash"))]:
                f.write(f"o {name}\n" + "".join("v %.6f %.6f %.6f\n" % tuple(a) for a in p) + "".join("vt %.6f %.6f\n" % (a[0], 1 - a[1]) for a in uv)
                        + "".join("vn %.4f %.4f %.4f\n" % tuple(a) for a in n) + "".join("f " + " ".join(f"{i + n0}/{i + n0}/{i + n0}" for i in a) + "\n" for a in t.tolist()))
                n0 += len(p)
        print("[head] looked at:", out)


def write_maps(m: dict, shade_file: str) -> None:
    """His head's maps as the engine reads them (engine: Character::shared_maps): colour (its alpha cuts out the lashes), facing, and
    occlusion / roughness / flesh."""
    rows = np.arange(SIZE)[:, None]
    alpha = np.asarray(Image.open(BUST / "textures" / "Bust_M_baseColor.png").getchannel("A").resize((SIZE, SIZE), Image.LANCZOS))
    lash = np.zeros((SIZE, SIZE), bool)
    lash[:int(0.155 * SIZE), int(0.325 * SIZE):int(0.565 * SIZE)] = True
    lash &= ~m["hit"]
    shade = np.asarray(Image.open(shade_file).convert("L").resize((SIZE, SIZE), Image.BICUBIC), float) if shade_file else np.full((SIZE, SIZE), 255.0)
    shade = np.where(m["bag"], 85 * (1 - 0.8 * smooth(0, 0.7, m["deep"])), shade)
    rough = np.clip(m["rough"] + 75 * np.clip(m["whiskers"] + m["brows"], 0, 1), 0, 235)
    rough = np.where(~m["hit"] & (rows < 0.33 * SIZE) & ~lash, 20, rough)                 # (his eyes are wet)
    color = bleed(np.clip(m["color"] + 0.5, 0, 255), m["hit"])
    color[lash] = (9, 7, 6)
    save = lambda n, x: Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(OUT / f"survivor_head_{n}.png", optimize=True)  # noqa: E731
    save("color", np.dstack([color, np.where(lash, alpha, 255)]))
    save("facing", bleed((m["facing"] * [-1, 1, -1] + 1) * 127.5 + 0.5, m["hit"]))
    save("surface", bleed(np.stack([shade, rough, np.full((SIZE, SIZE), 128.0)], -1), m["hit"]))


if __name__ == "__main__":
    main()
