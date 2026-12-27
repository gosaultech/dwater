# damned_waters/tools/art/filmlook.py
"""Purpose: put the game's film look (POST_FS in engine/src/shaders.cpp: lens fringe, sharpening, blue shadows, the
vignette, the grain) on a picture that never went through the game: a draft plate, a studio photo.

  python3 tools/art/filmlook.py in.png out.jpg [in2.png out2.jpg ...]

ELI5: the same filter the game puts on the lens, held in front of a photo.
"""
from __future__ import annotations

import sys

import numpy as np
from PIL import Image


def smooth(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grade(im: Image.Image, seed: int = 0) -> Image.Image:
    src = np.asarray(im.convert("RGB"), np.float32) / 255
    h, w, _ = src.shape
    v, u = np.meshgrid((np.arange(h) + 0.5) / h, (np.arange(w) + 0.5) / w, indexing="ij")
    du, dv = u - 0.5, v - 0.5
    r2 = du * du + dv * dv

    def shifted(channel, sign):                      # (nearest pixel: the fringe is under two pixels wide)
        x = np.clip(((u + sign * du * r2 * 0.006) * w).astype(int), 0, w - 1)
        y = np.clip(((v + sign * dv * r2 * 0.006) * h).astype(int), 0, h - 1)
        return src[y, x, channel]
    c = np.stack([shifted(0, 1), src[..., 1], shifted(2, -1)], -1)
    pad = np.pad(src, ((1, 1), (1, 1), (0, 0)), "edge")
    soft = (pad[1:-1, 2:] + pad[1:-1, :-2] + pad[2:, 1:-1] + pad[:-2, 1:-1]) * 0.25
    c = np.clip(c + np.clip((src - soft) * 0.55, -0.08, 0.08), 0, 1)
    lum = (c @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    c = lum + (c - lum) * 1.05
    t = smooth(0.05, 0.6, lum)
    c = c * (np.array([0.88, 0.97, 1.08], np.float32) * (1 - t) + np.array([1.02, 1.0, 0.97], np.float32) * t)
    c = c * 0.8 + c * c * (3 - 2 * c) * 0.2
    c = c * 0.97 + 0.01
    c = c * (1 - 0.6 * smooth(0.4, 1.0, np.sqrt(r2) * 1.3))[..., None]
    c = c + (np.random.default_rng(seed).random((h, w, 1), np.float32) - 0.5) * 0.028
    return Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8))


if __name__ == "__main__":
    for a, b in zip(sys.argv[1::2], sys.argv[2::2]):
        grade(Image.open(a)).save(b, quality=92)
        print("[film]", b)
