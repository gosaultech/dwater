# damned_waters/tools/art/dutch.py
"""Purpose: the canal house's own pictures, painted by code (ours, no licence to track):

* delft.png: sixteen Delft tiles in cobalt on tin glaze (ships, mills, fishermen, fish, tulips), each
  with an ox-head in its corners, drawn with a shaky brush;
* breach.png: an oil of the night the St Anthony's dike broke east of Amsterdam (5 March 1651), the
  picture over the parlour's mantel: the last time the water came.

Cached outside git (pipeline_out/assets/dutch), made in seconds:  python3 tools/art/dutch.py make
Libraries: numpy (arrays), Pillow (drawing), scipy (blurs).

ELI5: a forger's workshop with one apprentice: he can only make short brush marks, but he makes forty
thousand of them, big ones first, then small ones on top.
"""
from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "pipeline_out" / "assets" / "dutch"
TILE = 256
GLAZE = np.array([226, 228, 222], float)
COBALT = np.array([28, 52, 118], float)


# ── Delft tiles ──────────────────────────────────────────────────────────────────
class Brush:
    """Cobalt laid on in an "ink" map (0 bare glaze .. 1 full), four times oversize, then softened."""
    K = 4

    def __init__(self, seed: int):
        self.r = random.Random(seed)
        self.im = Image.new("L", (TILE * self.K,) * 2, 0)
        self.d = ImageDraw.Draw(self.im)

    def line(self, pts, w=3.0, ink=230, wobble=1.6):
        """A stroke through the points (0..1 across the tile), swelling and shaking like a loaded brush."""
        s, r = TILE * self.K, self.r
        dx = dy = 0.0
        press = 1.0
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(3, int(math.hypot(x1 - x0, y1 - y0) * 420))
            for i in range(n + 1):
                t = i / n
                dx, dy = 0.94 * dx + r.gauss(0, wobble) * 0.34, 0.94 * dy + r.gauss(0, wobble) * 0.34   # (the hand drifts, it doesn't jump)
                press = 0.93 * press + 0.07 * (0.6 + 0.9 * r.random())
                x, y = (x0 + (x1 - x0) * t) * s + dx, (y0 + (y1 - y0) * t) * s + dy
                k = w * self.K / 2 * press
                self.d.ellipse((x - k, y - k, x + k, y + k), fill=int(ink * (0.85 + 0.15 * r.random())))

    def wash(self, pts, ink=95):
        s = TILE * self.K
        self.d.polygon([(x * s + self.r.gauss(0, 3), y * s + self.r.gauss(0, 3)) for x, y in pts], fill=ink)

    def arc(self, cx, cy, rad, a0, a1, w=2.5, ink=230, squash=1.0):
        n = 14
        self.line([(cx + rad * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + rad * squash * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
                   for i in range(n + 1)], w, ink)

    def ground(self, y=0.74):
        self.line([(0.2, y), (0.4, y + 0.012), (0.62, y - 0.006), (0.82, y + 0.008)], 2.2, 200)
        for i in range(7):
            x = 0.24 + 0.08 * i
            self.line([(x, y + 0.03), (x + 0.05, y + 0.035)], 1.6, 120)


def _ship(b):
    b.wash([(0.27, 0.6), (0.75, 0.6), (0.68, 0.71), (0.33, 0.71)], 150)
    b.line([(0.25, 0.58), (0.33, 0.71), (0.68, 0.71), (0.77, 0.55)], 3)
    for x, h in ((0.4, 0.26), (0.56, 0.2)):
        b.line([(x, 0.6), (x, h)], 2.4)
        b.wash([(x - 0.09, h + 0.06), (x + 0.1, h + 0.05), (x + 0.12, h + 0.2), (x - 0.08, h + 0.2)], 80)
        b.line([(x - 0.09, h + 0.06), (x + 0.1, h + 0.05), (x + 0.12, h + 0.2), (x - 0.08, h + 0.2), (x - 0.09, h + 0.06)], 1.8)
        b.line([(x, h), (x + 0.07, h - 0.02), (x, h + 0.03)], 1.6)
    for i in range(4):
        b.arc(0.27 + 0.15 * i, 0.78, 0.05, 180, 360, 1.8, 170, 0.4)


def _mill(b):
    b.wash([(0.42, 0.74), (0.6, 0.74), (0.56, 0.42), (0.46, 0.42)], 90)
    b.line([(0.42, 0.74), (0.46, 0.42), (0.56, 0.42), (0.6, 0.74)], 2.6)
    b.arc(0.51, 0.42, 0.05, 180, 360, 2.6)
    for a in (35, 125, 215, 305):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        x, y = 0.51 + 0.23 * c, 0.41 + 0.23 * s
        b.line([(0.51, 0.41), (x, y)], 2.2)
        b.line([(0.51 + 0.05 * c - 0.03 * s, 0.41 + 0.05 * s + 0.03 * c), (x - 0.03 * s, y + 0.03 * c), (x, y)], 1.5, 170)
    b.ground()


def _house(b):
    b.wash([(0.38, 0.74), (0.64, 0.74), (0.64, 0.46), (0.51, 0.28), (0.38, 0.46)], 70)
    b.line([(0.38, 0.74), (0.38, 0.46), (0.44, 0.44), (0.44, 0.38), (0.51, 0.28), (0.58, 0.38), (0.58, 0.44), (0.64, 0.46), (0.64, 0.74)], 2.6)
    for x in (0.44, 0.57):
        b.line([(x, 0.5), (x, 0.57)], 4, 210)
    b.line([(0.51, 0.73), (0.51, 0.62)], 6, 220)
    _tree(b, 0.76, 0.5)
    b.ground()


def _tree(b, x=0.5, top=0.3):
    b.line([(x, 0.74), (x + 0.01, 0.55), (x - 0.005, top + 0.1)], 3)
    for i in range(26):
        a, r = b.r.random() * 2 * math.pi, 0.11 * math.sqrt(b.r.random())
        b.arc(x + r * math.cos(a), top + 0.1 + r * math.sin(a), 0.022, 160, 380, 2.4, b.r.choice((120, 190, 230)))


def _angler(b):
    b.line([(0.36, 0.72), (0.4, 0.58), (0.44, 0.72)], 3.4)
    b.line([(0.4, 0.58), (0.41, 0.42)], 6.5, 210)
    b.arc(0.415, 0.36, 0.022, 0, 360, 3.4)
    b.line([(0.37, 0.335), (0.46, 0.335)], 3)
    b.line([(0.41, 0.46), (0.5, 0.48)], 2.6)
    b.line([(0.49, 0.5), (0.74, 0.26)], 1.8)
    b.line([(0.74, 0.26), (0.75, 0.7)], 1.0, 150)
    for i in range(3):
        b.arc(0.7 + 0.05 * i, 0.75, 0.04, 180, 360, 1.7, 160, 0.4)
    b.line([(0.2, 0.74), (0.55, 0.745)], 2.4)


def _fish(b):
    b.wash([(0.24, 0.5), (0.4, 0.4), (0.6, 0.42), (0.7, 0.5), (0.6, 0.59), (0.4, 0.6)], 85)
    b.line([(0.24, 0.5), (0.4, 0.4), (0.6, 0.42), (0.7, 0.5), (0.6, 0.59), (0.4, 0.6), (0.24, 0.5)], 2.6)
    b.line([(0.7, 0.5), (0.8, 0.4), (0.78, 0.5), (0.81, 0.6), (0.7, 0.5)], 2.4)
    b.arc(0.32, 0.48, 0.01, 0, 360, 3)
    for i in range(5):
        b.arc(0.4 + 0.06 * i, 0.5, 0.045, 290, 430, 1.4, 170)


def _tulip(b):
    b.line([(0.5, 0.78), (0.51, 0.62), (0.5, 0.46)], 2.8)
    b.wash([(0.42, 0.28), (0.5, 0.22), (0.59, 0.28), (0.57, 0.44), (0.44, 0.44)], 90)
    for x in (0.42, 0.5, 0.59):
        b.line([(x, 0.26), (0.47 + (x - 0.42) * 0.3, 0.46)], 2.6)
    b.arc(0.505, 0.38, 0.075, 0, 180, 2.6)
    b.line([(0.5, 0.74), (0.38, 0.6), (0.33, 0.48), (0.42, 0.6), (0.5, 0.74)], 2.2, 190)
    b.line([(0.51, 0.74), (0.62, 0.62), (0.68, 0.5), (0.58, 0.6), (0.51, 0.74)], 2.2, 190)


def _bird(b):
    b.wash([(0.36, 0.48), (0.5, 0.4), (0.62, 0.48), (0.5, 0.58)], 120)
    b.line([(0.68, 0.42), (0.6, 0.4), (0.5, 0.42), (0.38, 0.5), (0.26, 0.6), (0.44, 0.57), (0.58, 0.54), (0.63, 0.45)], 2.6)
    b.line([(0.44, 0.47), (0.34, 0.4), (0.3, 0.3), (0.42, 0.36), (0.52, 0.44)], 2.2)
    b.line([(0.5, 0.57), (0.49, 0.68)], 1.8)
    b.line([(0.55, 0.56), (0.55, 0.68)], 1.8)
    b.ground(0.7)


def _tower(b):
    b.wash([(0.43, 0.74), (0.43, 0.42), (0.59, 0.42), (0.59, 0.74)], 80)
    b.line([(0.43, 0.74), (0.43, 0.42), (0.59, 0.42), (0.59, 0.74)], 2.6)
    b.line([(0.43, 0.42), (0.51, 0.18), (0.59, 0.42)], 2.4)
    b.line([(0.51, 0.18), (0.51, 0.13)], 1.6)
    b.arc(0.51, 0.52, 0.03, 0, 360, 2)
    b.wash([(0.59, 0.6), (0.78, 0.6), (0.8, 0.74), (0.59, 0.74)], 60)
    b.line([(0.59, 0.6), (0.78, 0.6), (0.8, 0.74)], 2.2)
    b.ground()


DESIGNS = [_ship, _mill, _house, _angler, _fish, _tulip, _bird, _tower]


def tile(k: int) -> np.ndarray:
    """One tile, RGB 0..255: design k (they repeat, but no two are drawn alike)."""
    b = Brush(100 + k)
    DESIGNS[k % len(DESIGNS)](b)
    for cx, cy, a in ((0.03, 0.03, 0), (0.97, 0.03, 90), (0.97, 0.97, 180), (0.03, 0.97, 270)):   # the ox-heads
        b.arc(cx, cy, 0.13, a + 8, a + 82, 3.2, 210)
        b.arc(cx, cy, 0.075, a + 0, a + 90, 2.4, 170)
        c, s = math.cos(math.radians(a + 45)), math.sin(math.radians(a + 45))
        b.line([(cx + 0.1 * c, cy + 0.1 * s), (cx + 0.2 * c, cy + 0.2 * s)], 2.6, 200)
    ink = np.asarray(b.im.resize((TILE, TILE), Image.LANCZOS), float) / 255
    ink = gaussian_filter(ink, 0.7)
    rng = np.random.default_rng(k)
    pool = gaussian_filter(rng.random((TILE, TILE)), 6)          # the cobalt pools and thins
    pool = (pool - pool.min()) / np.ptp(pool)
    ink = np.clip(ink * (0.65 + 0.6 * pool), 0, 1)
    tone = GLAZE + rng.normal(0, 7) + rng.normal(0, 2.2) * np.array([1, 0.2, -1.4]) + 6 * (gaussian_filter(rng.random((TILE, TILE)), 20)[..., None] - 0.5) * 8
    rgb = tone * (1 - ink[..., None]) + COBALT * ink[..., None]
    pins = gaussian_filter((rng.random((TILE, TILE)) > 0.99985).astype(float), 0.7) * 3
    rgb = rgb * (1 - np.clip(pins, 0, 0.6)[..., None])
    return np.clip(rgb, 0, 255)


def delft() -> Image.Image:
    rows = [np.concatenate([tile(4 * r + c) for c in range(4)], axis=1) for r in range(4)]
    return Image.fromarray(np.concatenate(rows).astype(np.uint8))


# ── The breach, in oils ──────────────────────────────────────────────────────────
def fbm(h, w, base, seed, octaves=6):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    yy, xx = np.mgrid[0:h, 0:w] / h
    for o in range(octaves):
        f = base * 2 ** o
        g = rng.random((int(f) + 3, int(f * w / h) + 3))
        out += amp * map_coordinates(g, [yy * f, xx * f], order=1)
        tot += amp
        amp *= 0.5
    return out / tot


def breach_plan(h=560, w=880):
    """The picture as blocks of light and dark, before a brush touches it: RGB 0..1, and the way the
    strokes should run at each spot (radians)."""
    y, x = np.mgrid[0:h, 0:w]
    u, v = x / w, y / h
    cl = fbm(h, w, 3, 1) + 0.5 * (fbm(h, w, 9, 2) - 0.5)
    hor = 0.46
    def lerp(a, b, t):
        t = np.clip(t, 0, 1)[..., None]
        return np.array(a) * (1 - t) + np.array(b) * t
    sky = lerp((0.09, 0.1, 0.12), (0.38, 0.35, 0.3), (cl - 0.38) * 3.2)
    glow = np.exp(-((u - 0.3) ** 2 / 0.03 + (v - 0.36) ** 2 / 0.012))
    sky = sky + glow[..., None] * np.array([0.62, 0.42, 0.2]) * (0.5 + cl[..., None])
    moon = np.exp(-((u - 0.3) ** 2 * 1.6 + (v - 0.17) ** 2) / 0.0006)
    sky = sky + moon[..., None] * np.array([0.9, 0.85, 0.65])
    img = sky
    flow = np.full((h, w), 0.12) + 1.2 * (cl - 0.5)
    # the far flat land, a church and mills on it, already under water
    far = v > hor
    img = np.where(far[..., None], lerp((0.3, 0.27, 0.2), (0.08, 0.1, 0.1), (v - hor) * 9), img)
    for cx, wd, ht in ((0.16, 0.012, 0.11), (0.165, 0.004, 0.16), (0.2, 0.03, 0.04), (0.4, 0.01, 0.06), (0.52, 0.008, 0.045)):
        m = (np.abs(u - cx) < wd) & (v < hor + 0.005) & (v > hor - ht)
        img[m] = (0.07, 0.065, 0.06)
    # the dike: a dark bank from the right, broken in the middle; what's left of it on the left
    top_r = 0.40 + 0.05 * np.sin(u * 7) + 0.02 * (fbm(h, w, 14, 5) - 0.5) - 0.12 * (u - 0.62)
    edge_r = 0.60 + 0.10 * (v - 0.4) + 0.05 * (fbm(h, w, 10, 6) - 0.5)
    bank_r = (v > top_r) & (u > edge_r)
    top_l = 0.56 + 0.02 * np.sin(u * 11)
    edge_l = 0.27 - 0.22 * (v - 0.56) + 0.05 * (fbm(h, w, 10, 7) - 0.5)
    bank_l = (v > top_l) & (u < edge_l)
    earth = lerp((0.05, 0.042, 0.03), (0.27, 0.2, 0.11), fbm(h, w, 12, 8) * 1.7 - 0.55)
    earth = earth + (np.clip(0.06 - np.abs(v - top_r), 0, 1) * 4)[..., None] * np.array([0.5, 0.42, 0.26]) * (u > 0.6)[..., None]
    # the torrent through the gap, falling toward us
    wat = fbm(h, w, 5, 9) + 0.8 * (fbm(h, w, 22, 10) - 0.5)
    fall = np.clip((v - hor) * 2.2, 0, 1)
    torrent = lerp((0.06, 0.09, 0.095), (0.72, 0.72, 0.64), (wat - 0.5) * 2.6 + 0.55 * np.exp(-((u - 0.43) ** 2) / 0.012) * np.exp(-((v - 0.66) ** 2) / 0.02))
    water = v > hor + 0.03
    img = np.where(water[..., None], torrent, img)
    flow = np.where(water, 1.25 - 2.2 * (u - 0.43) + 0.9 * (wat - 0.5) - 0.9 * fall, flow)
    img = np.where((bank_r | bank_l)[..., None], earth, img)
    flow = np.where(bank_r, 0.9, np.where(bank_l, -0.7, flow))
    # broken timbers, and people on what's left of the bank
    for x0, y0, x1, y1, t in ((0.36, 0.8, 0.52, 0.7, 0.008), (0.47, 0.88, 0.5, 0.66, 0.007), (0.55, 0.83, 0.66, 0.74, 0.008), (0.3, 0.72, 0.38, 0.6, 0.006)):
        dx, dy = x1 - x0, y1 - y0
        tt = np.clip(((u - x0) * dx + (v - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(u - x0 - tt * dx, (v - y0 - tt * dy) * h / w)
        img[d < t] = (0.05, 0.04, 0.03)
        flow = np.where(d < t, math.atan2(dy * h, dx * w), flow)
    for cx, k in ((0.70, 1.0), (0.725, 0.9), (0.80, 1.0), (0.83, 0.8)):
        cy = 0.40 + 0.05 * math.sin(cx * 7) - 0.12 * (cx - 0.62)
        body = ((u - cx) / 0.007) ** 2 + ((v - cy + 0.03 * k) / (0.035 * k)) ** 2 < 1
        head = ((u - cx - 0.001) / 0.0045) ** 2 + ((v - cy + 0.073 * k) / 0.0085) ** 2 < 1
        img[body] = (0.04, 0.035, 0.035)
        img[head] = (0.4, 0.28, 0.2)
    vig = 1 - 0.45 * ((u - 0.45) ** 2 * 1.6 + (v - 0.5) ** 2 * 1.4)
    return np.clip(img * vig[..., None], 0, 1), flow


def paint(plan, flow, scale=2, seed=4) -> Image.Image:
    """Lay the plan down as brush strokes, broad to fine, then an old varnish and its crackle."""
    h, w = plan.shape[:2]
    H, W = h * scale, w * scale
    rng = random.Random(seed)
    im = Image.new("RGB", (W, H), (46, 36, 26))
    d = ImageDraw.Draw(im)
    for length, width, n, blur in ((70, 22, 2600, 7), (38, 11, 9000, 3), (20, 5, 26000, 1.2), (11, 2, 30000, 0.5)):
        soft = np.stack([gaussian_filter(plan[..., c], blur) for c in range(3)], -1)
        detail = gaussian_filter(np.abs(plan.mean(-1) - gaussian_filter(plan.mean(-1), 4)), 2)
        cut = np.quantile(detail, 0.55)
        for _ in range(n):
            x, y = rng.random() * (w - 1), rng.random() * (h - 1)
            iy, ix = int(y), int(x)
            if width <= 5 and detail[iy, ix] < cut and rng.random() < 0.75:   # (fine strokes where there's something to say)
                continue
            a = flow[iy, ix] + rng.gauss(0, 0.22)
            c = soft[iy, ix] * (1 + rng.gauss(0, 0.09)) + rng.gauss(0, 0.012)
            col = tuple(int(255 * min(max(k, 0), 1)) for k in c)
            L = length * scale / 2 * (0.6 + 0.8 * rng.random()) / 2
            bend = rng.gauss(0, 0.25)
            pts = [(x * scale + L * t * math.cos(a + bend * t), y * scale + L * t * math.sin(a + bend * t)) for t in (-1, -0.4, 0.2, 0.9)]
            d.line(pts, fill=col, width=max(1, int(width * scale / 2 * (0.7 + 0.5 * rng.random()))), joint="curve")
    a = np.asarray(im, float) / 255
    lum = a.mean(-1)
    relief = np.clip((lum - gaussian_filter(lum, 1.6)) * 1.3, -0.12, 0.12)                      # the paint stands up a little
    crack = np.abs(fbm(H, W, 46, 11, 3) - 0.5) < 0.0075
    a = (a + relief[..., None]) * np.array([1.0, 0.93, 0.78])                                   # varnish gone amber
    a = np.where(crack[..., None], a * 0.62, a)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def make(out: Path = OUT) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    done = []
    for name, fn in (("delft", delft), ("breach", lambda: paint(*breach_plan()))):
        p = out / f"{name}.png"
        if not p.exists():
            fn().save(p)
        done.append(p)
    return done


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Paint the canal house's own pictures")
    ap.add_argument("cmd", choices=["make"])
    ap.add_argument("--fresh", action="store_true", help="paint them again")
    a = ap.parse_args()
    if a.fresh:
        for f in OUT.glob("*.png"):
            f.unlink()
    for p in make():
        print(f"[dutch] {p}")
