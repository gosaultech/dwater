# damned_waters/tools/characters/hairs.py
"""Purpose: combs a baked face's brows and beard. A hair is thinner than the map's pixels, so the bake (sculpt.py) left each as a dot
or nothing: brows of black specks. This takes the specks out, finds from them how thick the hair stood where, and draws the hairs in
again along the way they grow, each pixel getting the share of it a hair covers.

  python3 tools/characters/hairs.py survivor          (once, after sculpt.py; doing it twice changes next to nothing)

ELI5: somebody drew the eyebrows with a spray can through a sieve. Wash them off, keep the outline, draw them with a fine brush.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, gaussian_filter, median_filter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dwc  # noqa: E402

OUT = HERE.parents[1] / "engine" / "assets" / "characters"
FINE = 4                       # the brush's pixels to one of the map's
HAIR = np.array([24.0, 18.0, 15.0])


def unwrap(pos: np.ndarray, uv: np.ndarray, tris: np.ndarray, size: int, keep: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Where on the body each pixel of the map lies (nan: nowhere kept), and there how a metre along x, y and z runs on the map (2, 3)."""
    P, J = np.full((size, size, 3), np.nan, np.float32), np.zeros((size, size, 2, 3), np.float32)
    hit = np.zeros((size, size), bool)
    for t in tris[keep[tris].all(1)]:
        a, q = uv[t] * size - 0.5, pos[t]
        lo, hi = np.floor(a.min(0)).astype(int), np.ceil(a.max(0)).astype(int) + 1
        lo, hi = np.maximum(lo, 0), np.minimum(hi, size)
        e = np.stack([a[1] - a[0], a[2] - a[0]], 1)
        if (hi <= lo).any() or abs(np.linalg.det(e)) < 1e-9:
            continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        w = np.linalg.solve(e, np.stack([x.ravel() - a[0, 0], y.ravel() - a[0, 1]]))
        ok = (w[0] > -0.02) & (w[1] > -0.02) & (w.sum(0) < 1.02)
        x, y, w = x.ravel()[ok], y.ravel()[ok], w[:, ok]
        E = np.stack([q[1] - q[0], q[2] - q[0]], 1)
        P[y, x] = q[0] + (E @ w).T
        J[y, x] = e @ np.linalg.pinv(E)
        hit[y, x] = True
    return P, J, hit


def filled(a: np.ndarray, good: np.ndarray, wide: float) -> np.ndarray:
    """`a` where it isn't good made up from what is good round it, near before far."""
    out, todo = a.astype(np.float64).copy(), ~good
    for s in (wide, wide * 2, wide * 4, wide * 8):
        w = gaussian_filter(good.astype(float), s)
        m = np.stack([gaussian_filter(np.where(good, a[..., i], 0.0), s) for i in range(a.shape[-1])], -1) / np.maximum(w, 1e-6)[..., None]
        now = todo & (w > 0.02)
        out[now] = m[now]
        todo &= ~now
    return out


def standing(lum: np.ndarray, near: np.ndarray, wide: float = 3.0) -> np.ndarray:
    """How thick the hair stands, 0..1, by how many of the pixels round here are far darker than the skin."""
    skin = np.median(lum[near])
    return np.clip(gaussian_filter(((lum < 0.55 * skin) & near).astype(float), wide) * 2.0, 0, 1) * near


def comb(shape, roots: np.ndarray, runs: np.ndarray, wide: np.ndarray, shade: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Draws hairs: each from its root (n, 2: x, y) along `runs` (n, k, 2), tapering from `wide`. How much of each pixel they cover, and
    how light they are there."""
    big = Image.new("L", (shape[1] * FINE, shape[0] * FINE))
    tone = Image.new("L", big.size)
    d, e = ImageDraw.Draw(big), ImageDraw.Draw(tone)
    for r, run, w, s in zip(roots, runs, wide, shade):
        q = np.vstack([r, r + run]) * FINE
        for i in range(len(q) - 1):
            k = max(1, int(round(w * FINE * (1 - 0.8 * i / (len(q) - 1)))))
            for pen, ink in ((d, 255), (e, int(s))):
                pen.line([tuple(q[i]), tuple(q[i + 1])], fill=ink, width=k)
    small = lambda im: np.asarray(im, float).reshape(shape[0], FINE, shape[1], FINE).mean((1, 3)) / 255  # noqa: E731
    cover = small(big)
    return cover, small(tone) / np.maximum(cover, 1e-3)


def groom(maps: dict, P: np.ndarray, J: np.ndarray, where: np.ndarray, flow, count: int, length: float, wide: float, seed: int, under: float) -> None:
    """Washes the specks out of `where` and combs `count` hairs in: `flow(points)` is the way they lie (n, 3), `length` and `wide` in m."""
    rng = np.random.default_rng(seed)
    y0, x0 = np.argwhere(where).min(0) - 30
    y1, x1 = np.argwhere(where).max(0) + 30
    y0, x0 = max(y0, 0), max(x0, 0)
    box = np.s_[y0:y1, x0:x1]
    near, col = where[box], maps["color"][box][..., :3]
    lum = col.astype(float) @ [0.3, 0.59, 0.11]
    thick = standing(lum, near)
    dirty = binary_dilation((thick > 0.03) & near, iterations=2)
    speck = dirty & (lum < 0.8 * median_filter(np.where(dirty, np.median(lum[near]), lum), 9))
    skin = filled(col, ~binary_dilation(speck, iterations=1) & (~dirty | (lum > 0.75 * np.median(lum[near]))), 2.0)
    skin = np.where(dirty[..., None], skin * (1 - under * thick[..., None]), col)
    rows, cols = np.nonzero(near & (thick > 0.02))
    pick = rng.choice(len(rows), count, p=thick[rows, cols] / thick[rows, cols].sum())
    rows, cols = rows[pick], cols[pick]
    pt, jac = P[box][rows, cols], J[box][rows, cols]
    roots = np.stack([cols, rows], -1) + rng.uniform(0, 1, (count, 2))
    way = flow(pt) + rng.normal(0, 0.16, (count, 3))
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    run = np.einsum("nij,nj->ni", jac, way) * (length * rng.uniform(0.55, 1.15, count))[:, None]
    bend = np.stack([-run[:, 1], run[:, 0]], -1) * rng.uniform(-0.28, 0.28, (count, 1))
    runs = np.stack([run * t + bend * t * t for t in (0.34, 0.67, 1.0)], 1)
    px = np.sqrt(np.abs(np.linalg.norm(jac[:, 0], axis=1) * np.linalg.norm(jac[:, 1], axis=1)))
    cover, tone = comb(near.shape, roots, runs, wide * px, rng.uniform(150, 255, count))
    cover = np.clip(cover * 1.05, 0, 1)[..., None] * 0.96
    new = skin * (1 - cover) + HAIR * (0.55 + 0.75 * tone[..., None]) * cover
    touched = (dirty | (cover[..., 0] > 0)) & np.isfinite(P[box][..., 0])
    maps["color"][box][..., :3][touched] = np.clip(new[touched] + 0.5, 0, 255).astype(np.uint8)
    for name in ("facing", "surface"):                                     # the specks' bumps go with them
        a = maps[name][box].astype(float)
        soft = np.stack([gaussian_filter(a[..., i], 1.8) for i in range(3)], -1)
        maps[name][box][touched] = np.clip(soft[touched] + 0.5, 0, 255).astype(np.uint8)


def survivor(maps: dict, body, eyes: list) -> None:
    head = body.pos[:, 1] > eyes[0][1] - 0.16
    P, J, hit = unwrap(body.pos, body.uv, body.tris, maps["color"].shape[0], head & (body.pos[:, 2] < eyes[0][2] + 0.09))
    P0 = np.where(hit[..., None], P, 9.0)
    for k, e in enumerate(eyes):
        q = P0 - e
        out = q[..., 0] * np.sign(e[0])                                   # toward the temple
        brow = (out > -0.022) & (out < 0.040) & (q[..., 1] > 0.0095) & (q[..., 1] < 0.0285) & (q[..., 2] < 0.022)
        side = np.sign(e[0])
        groom(maps, P, J, brow, lambda p: np.stack([side * np.clip(0.45 + ((p[:, 0] - e[0]) * side + 0.018) * 22, 0.45, 1.1),
                                                    np.clip(0.75 - ((p[:, 0] - e[0]) * side + 0.018) * 24, -0.35, 0.75), np.zeros(len(p))], -1), 620, 0.0066, 0.00034, 11 + k, 0.34)
    q = P0 - (eyes[0] + eyes[1]) / 2
    jaw = (np.abs(q[..., 0]) < 0.036) & (q[..., 1] < -0.050) & (q[..., 1] > -0.128) & (q[..., 2] < 0.035)
    groom(maps, P, J, jaw, lambda p: np.stack([p[:, 0] * 6, np.full(len(p), -0.9), np.full(len(p), -0.05)], -1), 3600, 0.0050, 0.00034, 5, 0.38)


WHO = {"survivor": survivor}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("name", choices=sorted(WHO))
    ap.add_argument("--src", default=str(OUT))
    ap.add_argument("--out", default=str(OUT))
    A = ap.parse_args(argv)
    ch = dwc.read(OUT / f"{A.name}.dwc")
    parts = {p.name: p for p in ch.parts}
    maps = {n: np.array(Image.open(Path(A.src) / f"{A.name}_{n}.png")) for n in ("color", "facing", "surface")}
    WHO[A.name](maps, parts["body"], [parts[f"eye_{s}"].pos.mean(0) for s in "lr"])
    for n, a in maps.items():
        Image.fromarray(a).save(Path(A.out) / f"{A.name}_{n}.png", optimize=True)
    print("[hairs]", A.name, "combed")


if __name__ == "__main__":
    main()
