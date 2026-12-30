# damned_waters/tools/characters/hairs.py
"""Purpose: grooms a baked face. A hair is thinner than the map's pixels, so the bake (sculpt.py) left brows and beard as black specks
on stained skin, and the lips the colour of the cheeks. This cleans all that off, gives the lips their colour, and combs brows and
beard in again hair by hair, in shapes laid out in millimetres from his eyes, each pixel getting the share of it a hair covers.

  python3 tools/characters/hairs.py survivor --src <the maps as sculpt.py left them>

ELI5: make-up. Wash the face, do the lips, then draw every hair of the brows and beard with a fine brush.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, find_objects, gaussian_filter, label
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dwc  # noqa: E402

OUT = HERE.parents[1] / "engine" / "assets" / "characters"
HAIR = np.array([27.0, 20.0, 16.0])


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


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def wobble(q: np.ndarray, size: float, seed: float = 0.0) -> np.ndarray:
    """A slow unevenness, about -1..1, over spots q (mm): nothing on a face has a ruled edge."""
    x, y, z = (q[..., i] / size for i in range(3))
    return (np.sin(1.7 * x + 2.3 * y + seed) + np.sin(2.9 * y - 1.3 * z + 1.9 * seed) + np.sin(3.1 * x - 1.1 * y + 2.7 * z + 0.7 * seed)) / 3


def blurred(a: np.ndarray, patches: np.ndarray, wide: float) -> np.ndarray:
    """`a` (h, w, n) softened within each patch of the map, never across to its neighbours: they lie elsewhere on the body."""
    out, r = a.astype(np.float64).copy(), int(wide * 3) + 1
    for k, box in enumerate(find_objects(patches), 1):
        if box is None:
            continue
        box = tuple(slice(max(s.start - r, 0), s.stop + r) for s in box)
        on = patches[box] == k
        w = np.maximum(gaussian_filter(on.astype(float), wide), 1e-6)
        for i in range(a.shape[-1]):
            out[box][..., i][on] = (gaussian_filter(np.where(on, a[box][..., i], 0.0), wide) / w)[on]
    return out


def patched(P: np.ndarray, col: np.ndarray, bad: np.ndarray, good: np.ndarray, seed: int = 1, most: int = 9000) -> np.ndarray:
    """Colours for the pixels `bad` made up from the `good` ones nearest them on the skin, however the map is cut up."""
    ij = np.argwhere(good)
    ij = ij[np.random.default_rng(seed).permutation(len(ij))[:most]]
    d, k = cKDTree(P[ij[:, 0], ij[:, 1]]).query(P[bad], k=48)
    w = 1 / (d + 0.0015) ** 2
    return (col[ij[:, 0], ij[:, 1]][k].astype(float) * w[..., None]).sum(1) / w.sum(1, keepdims=True)


def bled(maps: dict, hit: np.ndarray, others: list, by: int = 3) -> None:
    """The body's skin is cut into many little patches on the map, and a pixel drawn at a patch's edge reads a bit past it: carry the
    new paint over the edge (and onto triangles too small to hold a pixel of their own), but not onto `others` (their uv, their triangles)."""
    size = hit.shape[0]
    im = Image.new("1", (size, size))
    d = ImageDraw.Draw(im)
    for uv, tris in others:
        for t in (np.asarray(uv, float)[tris] * size - 0.5).round().astype(int):
            d.polygon([tuple(v) for v in t.tolist()], fill=1, outline=1)
    d2, (i, j) = distance_transform_edt(~hit, return_indices=True)
    pad = ~hit & (d2 <= by) & ~np.asarray(im)
    for a in maps.values():
        a[pad] = a[i[pad], j[pad]]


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


def grow(col: np.ndarray, P: np.ndarray, hit: np.ndarray, thick: np.ndarray, flow, each: float, length, wide: float, seed: int, under: float) -> None:
    """Combs hairs into `col` where `thick` (0..1 a pixel) says they stand: `each` of them to a square millimetre of the thickest, lying the
    way `flow(points)` says (n, 3), `length` (m, a number or one a point) long."""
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
    col[hit] = col[hit] * (1 - cover) + HAIR * (0.55 + 0.75 * tone[:, None]) * cover


# ── the survivor: spots in mm from the middle of his eyes, x across, y up, -z out of his face ────────────────────────────────
def behind(q: np.ndarray, hit: np.ndarray, cell: float = 1.5) -> np.ndarray:
    """How far (mm) each spot lies behind the outermost skin in front of it: nothing on his face, a lot inside his mouth."""
    p = q[hit]
    near = (np.abs(p[:, 0]) < 60) & (p[:, 1] > -130) & (p[:, 1] < 40)
    ij = ((p[:, :2] + [60, 130]) / cell).astype(int)
    front = np.full((int(120 / cell) + 1, int(170 / cell) + 1), 999.0)
    np.minimum.at(front, tuple(ij[near].T), p[near, 2])
    out = np.zeros(hit.shape)
    d = np.zeros(len(p))
    d[near] = p[near, 2] - front[tuple(ij[near].T)]
    out[hit] = d
    return out


def lips(q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """How much a spot is his upper lip, and how much his lower."""
    t = np.clip(np.abs(q[..., 0]) / 23.0, 0, 1)
    line = -72.3 + 0.5 * t
    top = line + 9.3 * (1 - t ** 1.9) - 1.3 * np.exp(-(q[..., 0] / 2.6) ** 2)
    low = line - 10.8 * (1 - t ** 2.3)
    y, on = q[..., 1], smooth(23.5, 21.5, np.abs(q[..., 0])) * (q[..., 2] < -12)
    return on * smooth(line - 0.3, line + 0.3, y) * smooth(top + 0.5, top - 0.9, y), on * smooth(line + 0.3, line - 0.3, y) * smooth(low - 0.9, low + 0.7, y)


def brow(q: np.ndarray) -> np.ndarray:
    """An arch that is thickest a third of the way out and runs out to a point: 0..1, how thick the hair stands."""
    ax, y = np.abs(q[..., 0]), q[..., 1]
    mid = np.interp(ax, [12, 21, 37, 49, 58], [18.6, 20.4, 22.4, 19.4, 14.8])
    half = np.interp(ax, [12, 20, 34, 48, 58], [2.6, 3.3, 2.9, 2.0, 0.6])
    return smooth(half + 0.9, half - 1.1, np.abs(y - mid)) * smooth(11.5, 17.5, ax) * smooth(59.5, 54, ax) * (q[..., 2] < 24)


def beard(q: np.ndarray) -> np.ndarray:
    """A short beard a few days past its last trim: lip and chin fullest, joined thinly past the corners of the mouth, a shadow along the
    jaw. It keeps clear of the lips."""
    ax, y = np.abs(q[..., 0]), q[..., 1] + 0.9 * wobble(q, 7.0)
    t = np.clip(ax / 23.0, 0, 1)
    edge = -72.3 + 9.3 * (1 - t ** 1.9)
    tache = 0.60 * smooth(edge + 1.0, edge + 3.2, y) * smooth(-54.5, -58.0, y) * smooth(27, 19, ax) * (1 - 0.35 * np.exp(-(ax / 2.4) ** 2))
    side = np.interp(y, [-96, -86, -76, -66], [23.5, 27.0, 28.0, 25.0])
    strap = 0.40 * smooth(4.2, 1.2, np.abs(ax - side)) * smooth(-62, -67, y) * smooth(-100, -92, y)
    soul = 0.55 * smooth(6.0, 2.5, ax) * smooth(-85.0, -87.5, y) * smooth(-99, -94, y)
    chin = 0.74 * smooth(-91.5, -97.0, y) * smooth(29, 19, ax) * smooth(-124, -114, y)
    line = -44 - (60 - ax) * 0.95
    jaw = 0.27 * smooth(line + 5, line - 9, y) * smooth(-128, -116, y) * (1 - smooth(edge - 3, edge + 1, y) * smooth(26, 23, ax)) * smooth(46, 30, q[..., 2])
    up, low = lips(q)
    return np.clip(np.maximum.reduce([tache, strap, soul, chin, jaw]), 0, 1) * (1 - np.clip((up + low) * 1.6, 0, 1)) * (0.95 + 0.05 * wobble(q, 6.0, 2.0))


def survivor(maps: dict, body, eyes: list) -> tuple[np.ndarray, np.ndarray]:
    mid = (eyes[0] + eyes[1]) / 2
    keep = (body.pos[:, 1] > mid[1] - 0.15) & (body.pos[:, 1] < mid[1] + 0.09) & (body.pos[:, 2] < mid[2] + 0.075)
    P, N, hit = unwrap(body.pos, body.uv, body.tris, maps["color"].shape[0], keep, body.nrm)
    q = np.where(hit[..., None], (P - mid) * 1000, 999.0)
    ax, y = np.abs(q[..., 0]), q[..., 1]
    col = maps["color"][..., :3].astype(float)
    lum = col @ [0.3, 0.59, 0.11]
    # Off with what the bake left: the brows, and all that is dark on the lower face, with the stain that was under it.
    old_brow = hit & (ax > 9) & (ax < 63) & (y > 10.5) & (y < 28) & (q[..., 2] < 26)
    lower = hit & (y < -51) & (y > -132) & (ax < np.interp(y, [-132, -64, -56, -51], [66, 66, 50, 40])) & (q[..., 2] < 46)
    stained = lower & (((ax < 31) & (y < -52)) | (lum < 0.9 * np.median(lum[lower & (ax > 34)])))
    skin = hit & (y > -128) & (y < 34) & ~old_brow & ~stained & (lum > 60) & (col[..., 0] < 1.62 * col[..., 1]) & ~((ax < 58) & (y > -16) & (y < 10.5))
    for bad, near in ((old_brow, skin & (y > 5)), (stained, skin & (y < -20))):
        col[bad] = patched(P, col, bad, near)
    fresh = old_brow | lower
    tint = 1 + 0.035 * wobble(q, 5.0, 1.0) + 0.02 * wobble(q, 1.3, 4.0)
    patches = label(hit)[0]
    col[fresh] = blurred(col, patches, 1.2)[fresh] * tint[fresh][:, None]
    # Lips: of their own colour, the upper darker, both deepest where they meet.
    up, low = lips(q)
    meet = np.exp(-((y + 72.3) / 1.1) ** 2)[..., None]
    for much, ink in ((up, (88.0, 56.0, 48.0)), (low, (112.0, 73.0, 61.0))):
        col += (np.array(ink) * (1 + 0.05 * wobble(q * [1, 0.15, 1], 0.8, 3.0))[..., None] * (1 - 0.45 * meet) - col) * (0.80 * much)[..., None]
    # Behind them it is dark and red.
    inside = hit & (ax < 21) & (y < -64) & (y > -92) & (behind(q, hit) > 4.5)
    col[inside] = (52, 22, 19)
    # On with the hair.
    out = lambda p: np.sign(p[:, 0] - mid[0])  # noqa: E731
    mm = lambda p: (p - mid) * 1000  # noqa: E731
    rise = lambda p: np.interp(np.abs(mm(p)[:, 0]), [12, 20, 34, 58], [1.1, 0.55, 0.12, -0.42])  # noqa: E731
    fuzz = np.where(hit, brow(q), 0) * (0.9 + 0.1 * wobble(q, 2.0))
    grow(col, P, hit, fuzz, lambda p: np.stack([out(p) * 0.9, rise(p), 0 * p[:, 0]], -1), 5.0, 0.0066, 0.00024, 11, 0.42)
    whiskers = np.where(hit & ~inside, beard(q), 0)
    part = lambda p: np.exp(-((mm(p)[:, 1] + 61) / 6) ** 2) * (np.abs(mm(p)[:, 0]) < 27)      # noqa: E731   (his moustache parts in the middle)
    grow(col, P, hit, whiskers, lambda p: np.stack([out(p) * (0.05 + 0.75 * part(p)), -0.9 + 0 * p[:, 0], 0.25 * (np.abs(mm(p)[:, 0]) > 30)], -1), 3.4,
         lambda p: np.interp(beard(mm(p)), [0.15, 0.3, 0.6], [0.0013, 0.0020, 0.0034]), 0.00015, 5, 0.26)
    maps["color"][..., :3][hit] = np.clip(col[hit] + 0.5, 0, 255).astype(np.uint8)
    # The old hairs' bumps go; lips are smooth and a little wet.
    for name in ("facing", "surface"):
        a = maps[name].astype(float)
        soft = blurred(a, patches, 2.2)
        if name == "surface":
            bad = stained | old_brow
            soft[bad] = patched(P, soft, bad, skin & (y < 30))
            wet = np.clip(up + low, 0, 1)
            soft[..., 0] *= 1 - 0.5 * np.exp(-((y + 72.3) / 0.9) ** 2) * (wet > 0.05)
            soft[..., 1] += (104 - soft[..., 1]) * wet + (185 - soft[..., 1]) * 0.6 * np.clip(whiskers + fuzz, 0, 1)
            soft[..., 0][inside] = 70
            soft[..., 1] = np.where(bad & (wet < 0.05), np.maximum(soft[..., 1], np.median(a[skin][:, 1])), soft[..., 1])
        else:                                                              # pores, where the bumps of hairs were; and softer ones everywhere (single pixels sparkle)
            soft = blurred((N + 1) * 127.5, patches, 1.0)                  # (not what the hairs' own bumps come to on average: that is noise)
            grain = np.random.default_rng(8).normal(0, 1, (*hit.shape, 2))
            for i in (0, 1):
                soft[..., i] += (24 * lower + 12 * old_brow) * gaussian_filter(grain[..., i], 0.9) * (1 - np.clip(up + low, 0, 1))
            fine = blurred(a, patches, 0.5)
            maps[name][..., :3][hit] = np.clip(fine[hit] + 0.5, 0, 255).astype(np.uint8)
        maps[name][..., :3][fresh] = np.clip(soft[fresh] + 0.5, 0, 255).astype(np.uint8)
    return hit, keep[body.tris].all(1)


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
    hit, ours = WHO[A.name](maps, parts["body"], [parts[f"eye_{s}"].pos.mean(0) for s in "lr"])
    bled(maps, hit, [(p.uv, p.tris[~ours] if p.name == "body" else p.tris) for p in ch.parts if p.uv is not None and int(p.mat[0]) >= 100])
    for n, a in maps.items():
        Image.fromarray(a).save(Path(A.out) / f"{A.name}_{n}.png", optimize=True)
    print("[hairs]", A.name, "combed")


if __name__ == "__main__":
    main()
