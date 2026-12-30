# damned_waters/tools/characters/hairs.py
"""Purpose: draws hair on a character's skin, hair by hair, straight onto his maps: brows, a beard. A hair is far thinner than a pixel of a
map, so each pixel gets the share of it that hairs cover. They are laid on the skin itself, not on the flat map, so they run on over the
map's seams. (tools/characters/head.py says where they grow.)

ELI5: drawing a beard with a fine brush, on the face and not on a photo of it cut into pieces.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.spatial import cKDTree


def unwrap(pos: np.ndarray, uv: np.ndarray, tris: np.ndarray, size: int, keep: np.ndarray, nrm: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Where on the body each pixel of the map lies (nan: nowhere kept), and which way the skin faces there."""
    P, N = np.full((size, size, 3), np.nan, np.float32), np.zeros((size, size, 3), np.float32)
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
        n = nrm[t[0]] + (np.stack([nrm[t[1]] - nrm[t[0]], nrm[t[2]] - nrm[t[0]]], 1) @ w).T
        N[y, x] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        hit[y, x] = True
    return P, N, hit


def wobble(q: np.ndarray, size: float, seed: float = 0.0) -> np.ndarray:
    """A slow unevenness, about -1..1, over spots q (mm): nothing on a face has a ruled edge."""
    x, y, z = (q[..., i] / size for i in range(3))
    return (np.sin(1.7 * x + 2.3 * y + seed) + np.sin(2.9 * y - 1.3 * z + 1.9 * seed) + np.sin(3.1 * x - 1.1 * y + 2.7 * z + 0.7 * seed)) / 3


def comb(P: np.ndarray, N: int, roots: np.ndarray, ways: np.ndarray, bends: np.ndarray, wide: np.ndarray, shade: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Lays hairs on the skin: each from its root along `ways` (its whole length, m), sagging by `bends`, tapering from `wide` (m). P: where
    each of the N pixels lies. They are drawn on the skin, not on the map, so they cross from one patch of it to the next. How much of
    each pixel they cover, and how light they are there."""
    steps = max(4, int(np.linalg.norm(ways, axis=1).max() / 0.0003))
    cover, tone = np.zeros(N), np.zeros(N)
    tree = cKDTree(P)
    for t in (np.arange(steps) + 0.5) / steps:
        d, k = tree.query(roots + ways * t + bends * t * t, k=5, distance_upper_bound=0.0012)
        ok = np.isfinite(d)
        w = np.where(ok, np.exp(-(d / 0.00034) ** 2), 0) * (wide * (1 - 0.8 * t))[:, None] * (np.linalg.norm(ways, axis=1) / steps)[:, None] / 0.36e-6
        np.add.at(cover, k[ok], w[ok])
        np.add.at(tone, k[ok], (w * shade[:, None])[ok])
    return 1 - np.exp(-cover), tone / np.maximum(cover, 1e-9)


def grow(col: np.ndarray, P: np.ndarray, hit: np.ndarray, thick: np.ndarray, flow, each: float, length, wide: float, seed: int, under: float,
         ink=(21.0, 16.0, 13.0)) -> None:
    """Combs hairs into `col` where `thick` (0..1 a pixel) says they stand: `each` of them to a square millimetre of the thickest, lying the
    way `flow(points)` says (n, 3), `length` (m, a number or one a point) long, `wide` (m), of the colour `ink`; the skin under them darker by `under`."""
    rng = np.random.default_rng(seed)
    at, p = P[hit], thick[hit]
    room = cKDTree(at).query(at, k=9)[0][:, -1] ** 2 * math.pi / 8 * 1e6        # mm2 to a pixel, by how far off its eighth neighbour is
    p = p * np.clip(room, 0.02, 0.4)
    pick = rng.choice(len(p), int(p.sum() * each), p=p / p.sum())
    n = len(pick)
    roots = at[pick] + rng.normal(0, 0.0002, (n, 3))
    way = flow(at[pick]) + rng.normal(0, 0.15, (n, 3))
    way *= (np.broadcast_to(length(at[pick]) if callable(length) else length, n) * rng.uniform(0.55, 1.15, n) / np.linalg.norm(way, axis=1))[:, None]
    bend = np.cross(way, [0.0, 0.0, 1.0]) * rng.uniform(-0.25, 0.25, (n, 1))
    cover, tone = comb(at, len(at), roots, way, bend, np.full(n, wide), rng.uniform(0.55, 1.0, n))
    col[hit] *= 1 - under * thick[hit][:, None]
    cover = (0.9 * cover)[:, None]
    col[hit] = col[hit] * (1 - cover) + np.array(ink) * (0.55 + 0.75 * tone[:, None]) * cover
