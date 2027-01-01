# damned_waters/tools/art/camera.py
"""Purpose: what the guards' tube screens show (tools/citygen/beveiliging.py): frames of the game's own places, seen from up in a corner,
put through a cheap camera and a worn tape: grey, soft, bowed at the edges, a head-switching tear at the foot, the time burnt in.

  python3 tools/art/camera.py <raw.png> <name> --label "CAM 3  2e VERD." --time 23:41:07 [--flip]      writes tools/art/camera/<name>.png

The raw frames come out of tools/dev/lookdev.sh <room> "" 768x576 16 --cam "x,y,z,lookx,looky,lookz,fov" and aren't kept.

ELI5: a photocopy of a photocopy, on television.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "camera"
SIZE = (512, 384)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def bowed(a: np.ndarray, k: float = 0.09) -> np.ndarray:
    """The picture through a cheap wide lens: straight lines bow outward, the corners run out of picture."""
    h, w = a.shape
    y, x = np.mgrid[0:h, 0:w]
    u, v = x / (w - 1) * 2 - 1, y / (h - 1) * 2 - 1
    s = 1 + k * (u * u + v * v)
    X, Y = (u * s / (1 + k) + 1) / 2 * (w - 1), (v * s / (1 + k) + 1) / 2 * (h - 1)
    inside = (X >= 0) & (X <= w - 1) & (Y >= 0) & (Y <= h - 1)
    X, Y = np.clip(X, 0, w - 1.001), np.clip(Y, 0, h - 1.001)
    i, j = X.astype(int), Y.astype(int)
    fx, fy = X - i, Y - j
    return ((a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy) * inside


def taped(a: np.ndarray, seed: int) -> np.ndarray:
    """Off a tape that's been over the heads a thousand times: smeared sideways, lines that slip, a tear along the foot."""
    r = np.random.default_rng(seed)
    a = sum(np.roll(a, k, 1) * q for k, q in ((0, 0.46), (1, 0.27), (2, 0.16), (3, 0.11)))
    slip = np.round(r.normal(0, 0.5, len(a)) + (r.random(len(a)) < 0.012) * r.normal(0, 7, len(a))).astype(int)
    slip[-14:] += np.linspace(0, 34, 14).astype(int)
    a = np.stack([np.roll(row, s) for row, s in zip(a, slip)])
    return np.clip(a + r.normal(0, 0.035, a.shape), 0, 1)


def frame(im: Image.Image, label: str, time: str, flip: bool = False, seed: int = 1) -> Image.Image:
    a = np.asarray(im.convert("L").resize(SIZE, Image.LANCZOS), float) / 255
    a = a[:, ::-1] if flip else a
    lo, hi = np.percentile(a, 3), np.percentile(a, 99.2)     # (the camera's own gain, turned right up)
    a = np.clip((a - lo) / max(1e-3, hi - lo), 0, 1) ** 0.62
    out = Image.fromarray((taped(bowed(a), seed) * 235).astype(np.uint8))
    d, f = ImageDraw.Draw(out), ImageFont.truetype(FONT, 21)
    for xy, t in (((26, 20), label), ((SIZE[0] - 140, SIZE[1] - 52), time)):
        d.text((xy[0] + 2, xy[1] + 2), t, font=f, fill=0)
        d.text(xy, t, font=f, fill=250)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("name")
    ap.add_argument("--label", default="")
    ap.add_argument("--time", default="")
    ap.add_argument("--flip", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    frame(Image.open(a.raw), a.label, a.time, a.flip, sum(map(ord, a.name))).save(OUT / f"{a.name}.png", optimize=True)
    print(f"[camera] {a.name}")


if __name__ == "__main__":
    main()
