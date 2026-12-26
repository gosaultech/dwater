# damned_waters/tools/art/locs.py
"""Purpose: the surface of a loc, unrolled: a tile 128 mm along the rope by one turn round it, as three
maps for the engine's strands (engine/assets/detail/loc_color.png: colour, with height in alpha;
loc_facing.png: which way it faces, x round, y along, z out; loc_surface.png: occlusion, roughness).
Thousands of hairs are laid down one over another: locks wound by the palm that rolled them, hairs that
wandered off and were caught by the next lock, loops standing proud.

  python3 tools/art/locs.py [--out engine/assets/detail]

ELI5: felt is hair that got lost on the way. This lays every hair and lets it get lost.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
ROOT = Path(__file__).resolve().parents[2]
W, H = 256, 1024          # pixels round, along
ROUND, ALONG = 0.038, 0.128   # metres


def waves(rng, terms, fu, fv):
    """A smooth random field that repeats at the tile's edges, about -1..1."""
    k = [(rng.integers(-fu, fu + 1), rng.integers(-fv, fv + 1), rng.uniform(0, 2 * np.pi)) for _ in range(terms)]
    return lambda u, v: sum(np.sin(2 * np.pi * (a * u + b * v) + p) for a, b, p in k) / np.sqrt(terms)


def lay(rng, hairs, width, turn, stray, height, buf, ids, start, steps=150, length=0.05):
    """Lay hairs over the tile: each walks with the winding, straying; the higher one wins the pixel."""
    bend, lift = waves(rng, 14, 3, 9), waves(rng, 14, 3, 11)
    u, v = rng.random(hairs), rng.random(hairs)
    lean = turn + rng.normal(0, stray, hairs)
    drift = rng.normal(0, 0.02, hairs)
    base = height + rng.normal(0, 0.12, hairs)
    size = rng.uniform(0.7, 1.3, hairs)
    ds = length / steps
    for i in range(steps):
        t = i / (steps - 1)
        a = lean + 0.45 * bend(u, v) + 0.3 * np.sin(t * 9 + drift * 300)
        u = (u + np.sin(a) * ds / ROUND) % 1
        v = (v + np.cos(a) * ds / ALONG) % 1
        lean += drift * rng.normal(1, 0.5, hairs)
        z = base + 0.22 * lift(u, v) + 0.22 * np.sin(np.pi * t) - 0.1
        for o in range(-width, width + 1):   # a hair is round: its middle stands higher
            x = ((u + o * np.cos(a) / W * size) % 1 * W).astype(int) % W
            y = ((v - o * np.sin(a) / H * size) % 1 * H).astype(int) % H
            h = z + 0.09 * np.sqrt(max(0.0, 1 - (o / (width + 0.6)) ** 2))
            k = y * W + x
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
    lay(rng, 5200, 2, 0.62, 0.16, 0.18, buf, ids, 1)              # the core, wound
    lay(rng, 2600, 1, 0.5, 0.45, 0.42, buf, ids, 6001)            # locks that crossed over
    lay(rng, 900, 1, 0.2, 1.1, 0.62, buf, ids, 9001, length=0.022)   # strays, matted in
    h = buf.reshape(H, W)
    v, u = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
    knots = waves(rng, 12, 2, 7)(u, v)                            # it swells and pinches where it was rolled
    h = h + 0.22 * knots
    shade = np.random.default_rng(seed + 1).uniform(0.62, 1.25, ids.max() + 1)[ids].reshape(H, W)
    warm = np.random.default_rng(seed + 2).random(ids.max() + 1)[ids].reshape(H, W)
    deep = np.clip(1 + 1.7 * (h - blur(h, 9)), 0.18, 1.1)         # hollows between the locks are in shadow
    col = np.stack([0.5 * shade * (1 + 0.18 * warm), 0.46 * shade * (1 + 0.04 * warm), 0.42 * shade], -1) * deep[..., None]
    mm = 0.00055                                                  # one unit of height, in metres
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * mm / (2 * ROUND / W)
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * mm / (2 * ALONG / H)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    a = (h - np.percentile(h, 2)) / (np.percentile(h, 98) - np.percentile(h, 2))
    return (np.concatenate([col, np.clip(a, 0.02, 1)[..., None]], -1), n * 0.5 + 0.5,
            np.stack([np.clip(deep, 0, 1), 0.62 - 0.12 * a.clip(0, 1), np.zeros_like(h)], -1))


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
