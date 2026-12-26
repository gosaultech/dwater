# damned_waters/tools/art/locs.py
"""Purpose: the surface of a healthy loc, unrolled: a tile 96 mm along the rope by one turn round it, as three
maps for the engine's strands (engine/assets/detail/loc_color.png: colour, with height in alpha;
loc_facing.png: which way it faces, x round, y along, z out; loc_surface.png: occlusion, roughness).
Coily hair, palm-rolled: thousands of hairs, each a tight spring a millimetre or two across, matted into
lumps and ridges that wind round the rope as it was rolled, never regular: it is hair, not cordage.

  python3 tools/art/locs.py [--out engine/assets/detail]

ELI5: a rope spun from tiny springs. From across the room you see the winding; close up, the springs.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
ROOT = Path(__file__).resolve().parents[2]
W, H = 512, 1024              # pixels round, along
ROUND, ALONG = 0.042, 0.096   # metres
WINDS = 6                     # turns the ridges make along the tile (whole, so it repeats)
RIDGES = 3


def waves(rng, terms, fu, fv):
    """A smooth random field that repeats at the tile's edges, about -1..1."""
    k = [(rng.integers(-fu, fu + 1), rng.integers(-fv, fv + 1), rng.uniform(0, 2 * np.pi)) for _ in range(terms)]
    return lambda u, v: sum(np.sin(2 * np.pi * (a * u + b * v) + p) for a, b, p in k) / np.sqrt(terms)


def ridge(u, v, wander, fade):
    """The winding the palm left (0..1): soft-edged, wandering, and in places rolled right out."""
    a = np.sin(np.pi * (RIDGES * u + WINDS * v + 0.42 * wander(u, v))) ** 2
    k = np.clip(0.55 + 0.6 * fade(u, v), 0.0, 1.0)
    return 1 - k * (1 - a ** 0.6)


def buds(rng, count=46):
    """Where hair knotted on itself and was rolled in: uneven lumps, longer round the winding than across it."""
    U, V, R, Z = rng.random(count), rng.random(count), rng.uniform(0.0036, 0.0075, count), rng.uniform(0.45, 1.0, count)
    lean = np.arctan2(-ROUND / RIDGES, ALONG / WINDS)
    c, s = np.cos(lean), np.sin(lean)

    def height(u, v):
        h = np.zeros(np.shape(u))
        for a, b, r, z in zip(U, V, R, Z):
            x, y = ((u - a + 0.5) % 1 - 0.5) * ROUND, ((v - b + 0.5) % 1 - 0.5) * ALONG
            d2 = ((x * c - y * s) / (r * 0.72)) ** 2 + ((x * s + y * c) / (r * 1.3)) ** 2
            h = np.maximum(h, z * np.sqrt(np.clip(1 - d2, 0, 1)))
        return h
    return height


def springs(rng, hairs, coil, pitch, length, level, body, buf, ids, start, half=1):
    """Lay coiled hairs over the tile, each a spring lying along the winding; the higher one wins the pixel."""
    steps = int(length / 0.00016)
    u, v = rng.random(hairs), rng.random(hairs)
    lean = np.arctan2(-ROUND / RIDGES, ALONG / WINDS) + rng.normal(0, 0.55, hairs)
    rho, freq = coil * rng.uniform(0.6, 1.35, hairs), 2 * np.pi / (pitch * rng.uniform(0.75, 1.3, hairs))
    ph, z0, drift = rng.uniform(0, 6.28, hairs), rng.normal(0, 0.05, hairs), rng.normal(0, 40.0, hairs)
    ds = length / steps
    for i in range(steps):
        s = i * ds
        a = lean + drift * s
        du, dv = np.sin(a), np.cos(a)
        t = ph + freq * s
        x = u * ROUND + du * s + (np.cos(t) * dv) * rho
        y = v * ALONG + dv * s - (np.cos(t) * du) * rho + np.sin(2 * t) * rho * 0.25
        cu, cv = (x / ROUND) % 1, (y / ALONG) % 1
        z = level + z0 + 0.16 * np.sin(t) + body(cu, cv)
        for o in range(-half, half + 1):
            px = ((cu * W + o * dv).astype(int)) % W
            py = ((cv * H - o * du).astype(int)) % H
            k = py * W + px
            h = z - 0.03 * o * o
            np.maximum.at(buf, k, h)
            won = buf[k] == h
            ids[k[won]] = start + np.nonzero(won)[0]


def blur(a, r):
    for ax in (0, 1):
        k = np.arange(-r, r + 1)
        w = np.exp(-(k / (r / 2)) ** 2)
        a = sum(np.roll(a, s, ax) * q for s, q in zip(k, w)) / w.sum()
    return a


def make(seed=5):
    rng = np.random.default_rng(seed)
    buf, ids = np.zeros(W * H), np.zeros(W * H, int)
    wander, knots, fade = waves(rng, 12, 2, 6), waves(rng, 12, 2, 9), waves(rng, 10, 2, 7)
    bud = buds(rng)
    body = lambda u, v: 0.42 * ridge(u, v, wander, fade) + 0.5 * bud(u, v) + 0.1 * knots(u, v)
    springs(rng, 2300, 0.0009, 0.0030, 0.014, 0.2, body, buf, ids, 1, 2)
    springs(rng, 1100, 0.0013, 0.0042, 0.012, 0.27, body, buf, ids, 6001, 2)
    springs(rng, 240, 0.0011, 0.0036, 0.008, 0.36, body, buf, ids, 9001)       # a few that stand proud: life, not damage
    h = buf.reshape(H, W)
    n = ids.max() + 1
    shade = np.random.default_rng(seed + 1).uniform(0.78, 1.18, n)[ids].reshape(H, W)
    deep = np.clip(1 + 1.4 * (h - blur(h, 7)) + 2.1 * (h - blur(h, 40)), 0.1, 1.5)   # dark between the coils, darker between the ridges
    col = np.stack([0.47 * shade, 0.455 * shade, 0.45 * shade], -1) * deep[..., None]
    mm = 0.0021                                                               # one unit of height, in metres
    s = blur(h, 1)
    gx = (np.roll(s, -1, 1) - np.roll(s, 1, 1)) * mm / (2 * ROUND / W)
    gy = (np.roll(s, -1, 0) - np.roll(s, 1, 0)) * mm / (2 * ALONG / H)
    nrm = np.stack([-gx, -gy, np.ones_like(h)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    lo, hi = np.percentile(h, 1), np.percentile(h, 99)
    a = np.clip((h - lo) / (hi - lo), 0.02, 1)
    return np.concatenate([col, a[..., None]], -1), nrm * 0.5 + 0.5, np.stack([np.clip(deep, 0, 1), 0.5 - 0.1 * a, np.zeros_like(h)], -1)


def main():
    ap = argparse.ArgumentParser(description="Draw the loc tile")
    ap.add_argument("--out", default=str(ROOT / "engine" / "assets" / "detail"))
    out = Path(ap.parse_args().out)
    from png import save_png
    for name, a in zip(("color", "facing", "surface"), make()):
        save_png(out / f"loc_{name}.png", a)
        print(f"loc_{name}.png {a.shape[1]}x{a.shape[0]}")


if __name__ == "__main__":
    main()
