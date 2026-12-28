# damned_waters/tools/art/adem.py
"""Purpose: two pictures the tram (tools/blender/tram.py) is made with. "adem" is breath: the fog on the inside of its
windows, and the hands that went through it. "led" is a destination board, drawn dot by dot.

  python3 tools/art/adem.py            paints the fog, and every board the rooms ask for (and SAMPLES)

ELI5: breathe on a cold window and put your hand on it. Then imagine sixty people did, in a hurry.
"""
from __future__ import annotations

import json
import math
import os
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
ART = REPO / "pipeline_out" / "assets" / "dutch"
ROOMS = Path(os.environ.get("DW_ROOMS") or REPO / "game" / "data" / "rooms")
FOG = ART / "adem.png"
PX, WIDE, TALL = 512, 6.0, 1.3               # pixels a metre; the strip of window it covers (m), which tiles along
SAMPLES = ["4  CENTRAAL", "NIET INSTAPPEN"]


def board_of(text: str) -> Path:
    """The same name tram.py looks for."""
    return ART / f"led_{sum(ord(c) * (i + 7) for i, c in enumerate(text))}.png"


def hand(size: float, left: bool, splay: float, r: random.Random) -> Image.Image:
    """A right or left hand pressed flat on glass, as it prints: the pads of the fingers, the heel, a hollow palm."""
    n = int(size * 2.2)
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    c, u = n / 2, size
    blob = lambda x, y, a, b, v: d.ellipse([c + x * u - a * u, c + y * u - b * u, c + x * u + a * u, c + y * u + b * u], fill=v)
    blob(0.0, 0.2, 0.235, 0.25, 215)
    blob(0.03, 0.17, 0.1, 0.1, 120)                                     # (where the palm doesn't touch)
    blob(-0.15, 0.27, 0.11, 0.17, 250)
    blob(0.15, 0.27, 0.09, 0.15, 235)
    for k, (x, long, thick) in enumerate(((-0.19, 0.4, 0.052), (-0.065, 0.46, 0.056), (0.065, 0.42, 0.054), (0.185, 0.32, 0.046))):
        a = (k - 1.4) * splay + r.uniform(-0.04, 0.04)
        for t0, t1 in ((0.0, 0.3), (0.38, 0.62), (0.7, 1.0)):           # each joint its own pad
            p, q = [(c + (x + math.sin(a) * long * t) * u, c + (0.0 - math.cos(a) * long * t) * u) for t in (t0, t1)]
            d.line([p, q], 245, int(2 * thick * u))
            for z in (p, q):
                d.ellipse([z[0] - thick * u, z[1] - thick * u, z[0] + thick * u, z[1] + thick * u], fill=245)
    for t in np.linspace(0, 1, 9):                                       # the thumb
        x, y = -0.22 - 0.2 * t, 0.2 - 0.23 * t
        blob(x, y, 0.062 - 0.012 * t, 0.062 - 0.012 * t, 240)
    return im if not left else im.transpose(Image.FLIP_LEFT_RIGHT)


def fog(seed: int = 11) -> Image.Image:
    """How thick the breath lies on the glass (white: thick), with what was wiped through it."""
    r, g = random.Random(seed), np.random.default_rng(seed)
    w, h = int(WIDE * PX), int(TALL * PX)

    def cloud(n):
        small = Image.fromarray((g.random((max(2, n * h // w), n)) * 255).astype(np.uint8))
        small = np.asarray(small)
        small = np.concatenate([small, small, small], 1)                 # (so that it tiles along)
        big = np.asarray(Image.fromarray(small).resize((w * 3, h), Image.BICUBIC), float) / 255
        return big[:, w:2 * w]
    y = np.linspace(0, 1, h)[:, None]                                    # 0 at the top
    thick = 0.42 + 0.5 * y ** 1.2 + 0.36 * (cloud(9) - 0.5) + 0.2 * (cloud(40) - 0.5)
    wipe = np.zeros((h, w * 3))

    def press(stamp, x, yy, power=1.0):
        a = np.asarray(stamp, float) / 255 * power
        x, yy = int(x) + w - a.shape[1] // 2, int(yy) - a.shape[0] // 2
        y0, y1 = max(0, yy), min(h, yy + a.shape[0])
        if y1 > y0:
            view = wipe[y0:y1, x:x + a.shape[1]]
            np.maximum(view, a[y0 - yy:y1 - yy], out=view)

    crowd = [r.gauss(0.24, 0.05) for _ in range(9)] + [r.gauss(0.62, 0.07) for _ in range(12)] + [r.random() for _ in range(9)]
    for q in crowd:                                                      # where they stood packed, and here and there
        size = r.uniform(0.15, 0.205) * PX if r.random() > 0.2 else 0.105 * PX       # (some of them small)
        low = size < 0.12 * PX
        stamp = hand(size, r.random() < 0.5, r.uniform(0.1, 0.24), r).rotate(r.gauss(0, 17), Image.BICUBIC)
        x, yy = (q % 1.0) * w, (r.uniform(0.62, 0.86) if low else r.uniform(0.2, 0.72)) * h
        drag = r.choice((0, 0, 0, 30, 90, 190, 300))
        turn = r.gauss(0, 0.16)
        for t in range(0, drag, 3):                                      # and slid down
            press(stamp, x + turn * t, yy + t, 0.66 - 0.36 * t / drag)
        press(stamp, x + turn * drag, yy + drag)
        for _ in range(r.choice((0, 0, 1, 1, 2))):                       # water gathers under some, and runs: thin, and thinner
            u, v = x + turn * drag + r.uniform(-0.3, 0.3) * size + w, yy + drag + size * r.uniform(0.2, 0.5)
            end, wide = min(h, v + r.uniform(0.06, 0.34) * h), r.uniform(1.2, 2.6)
            for s in range(int(v), int(end)):
                u += r.uniform(-0.35, 0.35)
                left = 1 - (s - v) / (end - v)
                thin = max(1, round(wide * (0.4 + 0.6 * left)))
                wipe[s, int(u):int(u) + thin] = np.maximum(wipe[s, int(u):int(u) + thin], 0.3 + 0.45 * left)
    word = Image.new("L", (int(1.1 * PX), int(0.5 * PX)), 0)             # a finger's writing: from inside, so it reads backwards out here
    d, x = ImageDraw.Draw(word), 40.0
    for strokes, wide in (([[(0, 0), (0.03, 1)], [(0.5, 0.02), (0.46, 1)], [(0.02, 0.52), (0.48, 0.46)]], 0.5), ([[(0, 0), (0.02, 1)], [(0, 0.02), (0.42, 0)], [(0.02, 0.5), (0.34, 0.47)], [(0.02, 1), (0.44, 0.95)]], 0.44),
                          ([[(0.03, 0), (0, 1)], [(0, 1), (0.4, 0.97)]], 0.4), ([[(0, 0.02), (0.05, 1.04)], [(0, 0.03), (0.34, 0.06), (0.4, 0.26), (0.3, 0.46), (0.03, 0.52)]], 0.4)):
        for s in strokes:
            pts = [(x + a * 170 + r.uniform(-3, 3), 34 + b * 165 + r.uniform(-4, 4)) for a, b in s]
            d.line(pts, 255, 15, joint="curve")
            for q in pts:
                d.ellipse([q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7], fill=255)
        x += wide * 170 + 26
    press(word.transpose(Image.FLIP_LEFT_RIGHT), 0.43 * w, 0.42 * h)
    wipe = np.maximum(np.maximum(wipe[:, w:2 * w], wipe[:, :w]), wipe[:, 2 * w:])
    wipe = np.asarray(Image.fromarray((np.clip(wipe, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), float) / 255
    out = np.clip(thick, 0.05, 1) * (1 - 0.93 * wipe)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


def board(text: str, dots: int = 14, cell: int = 16) -> Image.Image:
    """The words in lamps: every pixel of a small font a round dot, the unlit ones just visible."""
    font = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 15)
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    wide = int(probe.textlength(text, font)) + 6
    small = Image.new("L", (wide, dots + 2), 0)
    ImageDraw.Draw(small).text((3, -2), text, 255, font)
    a = np.asarray(small) > 118
    im = Image.new("L", (wide * cell, (dots + 2) * cell), 0)
    d = ImageDraw.Draw(im)
    for j in range(a.shape[0]):
        for i in range(a.shape[1]):
            q = 0.36 * cell
            cx, cy = (i + 0.5) * cell, (j + 0.5) * cell
            d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=255 if a[j, i] else 9)
    return im


def asked() -> set[str]:
    out = set(SAMPLES)
    for f in sorted(ROOMS.glob("*.json")):
        out |= {p["board"] for p in json.loads(f.read_text(encoding="utf-8")).get("props", ()) if p.get("type") in ("city_tram", "halte") and p.get("board")}
    return out


if __name__ == "__main__":
    ART.mkdir(parents=True, exist_ok=True)
    fog().save(FOG)
    print("[adem]", FOG.name)
    for t in sorted(asked()):
        board(t).save(board_of(t))
        print("[adem]", board_of(t).name, t)
