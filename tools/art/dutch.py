# damned_waters/tools/art/dutch.py
"""Purpose: the canal house's own pictures, painted by code (ours, no licence to track):

* delft.png: sixteen Delft tiles in cobalt on tin glaze (ships, mills, fishermen, fish, tulips), each
  with an ox-head in its corners, drawn with a shaky brush;
* breach.png: an oil of the night the St Anthony's dike broke east of Amsterdam (5 March 1651), the
  picture over the parlour's mantel: the last time the water came;
* schipbreuk.png: the library's, over the black marble: a ship going down on the Haaks, a wave standing over her;
* ambulance.png: the side of a Dutch ambulance, flat (hero_props.livery wraps it round the van);
* wandkaart.png: the library's wall map, the city as its engravers drew it about 1675, and over it in
  red crayon what somebody marked that night: how far the water had come, and at what hour.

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


def storm_plan(h=640, w=560):
    """A ship on her beam ends under a wave as high as her masts, the one light a tear in the cloud."""
    y, x = np.mgrid[0:h, 0:w]
    u, v = x / w, y / h
    mixed = lambda a, b, t: np.array(a) * (1 - np.clip(t, 0, 1)[..., None]) + np.array(b) * np.clip(t, 0, 1)[..., None]
    cl = fbm(h, w, 4, 31) + 0.5 * (fbm(h, w, 11, 32) - 0.5)
    img = mixed((0.05, 0.06, 0.075), (0.3, 0.3, 0.29), (cl - 0.42) * 2.6)
    tear = np.exp(-(((u - 0.34 - 0.25 * (v - 0.2)) / 0.17) ** 2 + ((v - 0.2) / 0.11) ** 2)) * (0.55 + cl)
    img = img + tear[..., None] * np.array([0.72, 0.6, 0.36])
    flow = 0.5 + 1.5 * (cl - 0.5)
    # the sea: hills of it, each darker below and torn white along its crest; the great one from the right
    for k, (base, amp, f, ph, dark) in enumerate(((0.5, 0.03, 9, 0.4, 0.12), (0.6, 0.05, 6, 2.0, 0.1), (0.76, 0.07, 4.2, 4.4, 0.07), (0.9, 0.05, 5, 1.0, 0.05))):
        crest = base + amp * np.sin(u * f + ph) + 0.03 * (fbm(h, w, 13, 40 + k) - 0.5)
        if k == 2:
            crest = crest - 0.46 * np.clip((u - 0.5) / 0.5, 0, 1) ** 1.4
        sea = v > crest
        t = np.clip((v - crest) * (4 if k != 2 else 2.2), 0, 1)
        water = mixed((0.2, 0.26, 0.24), (dark * 0.6, dark, dark * 1.05), t + 0.5 * (fbm(h, w, 18, 50 + k) - 0.5))
        foam = np.exp(-np.clip(v - crest, 0, 1) / 0.018) * (fbm(h, w, 30, 60 + k) > 0.42) + (fbm(h, w, 26, 70 + k) > 0.66) * np.exp(-np.clip(v - crest, 0, 1) / 0.12) * 0.6
        water = water + np.clip(foam, 0, 1)[..., None] * np.array([0.55, 0.56, 0.5]) * (0.55 + 0.9 * np.exp(-((u - 0.4) / 0.3) ** 2))[..., None]
        img = np.where(sea[..., None], water, img)
        flow = np.where(sea, np.arctan2(np.gradient(crest, axis=1) * w, 1.0) * 0.8 + 0.5 * (cl - 0.5), flow)
        if k == 1:   # the ship, between the second hill and the third, laid over to the left
            a = math.radians(-27)
            p, q = (u - 0.4) * w / h, v - 0.63
            sx, sy = p * math.cos(a) + q * math.sin(a), -p * math.sin(a) + q * math.cos(a)
            hull = (sy > -0.045 - 1.1 * sx * sx - 0.05 * (sx < -0.1)) & (sy < 0.055 - 0.9 * sx * sx) & (np.abs(sx) < 0.2)
            img[hull] = (0.055, 0.035, 0.022)
            wale = hull & (np.abs(sy + 0.012 + 0.9 * sx * sx) < 0.006)
            img[wale] = (0.34, 0.22, 0.09)
            for m, tall in ((-0.12, 0.27), (0.0, 0.37), (0.11, 0.3)):
                img[(np.abs(sx - m) < 0.0045) & (sy < -0.04) & (sy > -tall)] = (0.04, 0.03, 0.022)
                for lo, hi, wide in ((0.1, 0.2, 0.062), (0.215, 0.29, 0.047)):
                    if hi > tall:
                        continue
                    belly = 0.02 * np.sin(np.pi * np.clip((-sy - lo) / (hi - lo), 0, 1))
                    sail = (np.abs(sx - m - belly) < wide * (1 - 0.18 * (-sy - lo) / (hi - lo))) & (-sy > lo) & (-sy < hi)
                    rag = fbm(h, w, 24, 80 + int(m * 100)) > (0.33 if m else 0.5)
                    img[sail & rag] = (np.array([0.56, 0.48, 0.32]) * (0.72 + 0.5 * cl[..., None]))[sail & rag]
                    flow = np.where(sail, a + math.pi / 2, flow)
            flag = (sx - 0.11 > 0) & (sx - 0.11 < 0.07) & (np.abs(sy + 0.29 + 0.012 * np.sin(sx * 70)) < 0.012)
            img[flag] = (0.42, 0.05, 0.03)
    vig = 1 - 0.75 * ((u - 0.42) ** 2 * 1.5 + (v - 0.45) ** 2 * 1.2)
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


def ambulance_side(w=2140, h=1004) -> Image.Image:
    """Yellow, a band of slanted red and blue at the waist, a thin blue line at the roof, the one word."""
    from PIL import ImageFont
    K = 2
    im = Image.new("RGB", (w * K, h * K), (207, 175, 32))
    d = ImageDraw.Draw(im)
    top, foot, lean, step = int(0.5 * h * K), int(0.655 * h * K), int(0.075 * h * K), int(0.135 * h * K)
    for i, x in enumerate(range(-step, w * K + step, step)):
        d.polygon([(x + lean, top), (x + lean + int(step * 0.8), top), (x + int(step * 0.8), foot), (x, foot)], fill=(178, 24, 22) if i % 2 else (20, 52, 138))
    d.rectangle([0, int(0.485 * h * K), w * K, int(0.492 * h * K)], fill=(20, 52, 138))
    d.rectangle([0, int(0.663 * h * K), w * K, int(0.67 * h * K)], fill=(20, 52, 138))
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(0.105 * h * K))
    t = "AMBULANCE"
    b = d.textbbox((0, 0), t, font=f)
    d.text((w * K * 0.5 - (b[2] - b[0]) / 2, 0.095 * h * K), t, font=f, fill=(20, 52, 138))
    return im.resize((w, h), Image.LANCZOS)


# ── The wall map ─────────────────────────────────────────────────────────────────
BENDS = (180, 152, 121, 90, 59, 28, 0)          # where the ring canals turn (degrees round from the west, south being 90)
RINGS = {"Singel": 0.98, "Heere Graft": 1.2, "Keysers Graft": 1.41, "Prince Graft": 1.63}
WALL = 2.42                                      # the bastioned moat round it all
AMSTEL = ((2.05, 3.2), (1.75, 2.5), (1.12, 1.9), (0.72, 1.42), (0.36, 1.02), (0.12, 0.72), (0.04, 0.42), (0.02, 0.0))
FONTS = REPO / "engine" / "assets" / "fonts"


def ring(r, a, squash=0.92):
    """A point on a ring canal of radius r at angle a: straight between its bends, as they were dug."""
    for hi, lo in zip(BENDS, BENDS[1:]):
        if lo <= a <= hi:
            f = (hi - a) / (hi - lo)
            p, q = ((r * math.cos(math.radians(k)), r * squash * math.sin(math.radians(k))) for k in (hi, lo))
            return p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
    raise ValueError(a)


def wandkaart(w=2300, h=1610, seed=5) -> Image.Image:
    """The city from the IJ to the polders: an engraving, washed by hand, varnished, hung for three centuries."""
    from PIL import ImageFont
    K = 2
    W, H = w * K, h * K
    r = random.Random(seed)
    im = Image.new("RGB", (W, H), (222, 204, 160))
    d = ImageDraw.Draw(im)
    unit, cx, cy = W * 0.158, W * 0.5, H * 0.3
    at = lambda p: (cx + p[0] * unit, cy + p[1] * unit)
    INK, WASH, SEA, BLOCK, GREEN = (52, 40, 28), (150, 170, 160), (176, 186, 160), (205, 142, 108), (172, 178, 112)
    font = lambda size: ImageFont.truetype(str(FONTS / "IMFellEnglish-Regular.ttf"), int(size * K))
    pen = lambda pts, width=1.5, col=INK: d.line([(x + r.gauss(0, 0.7), y + r.gauss(0, 0.7)) for x, y in pts], fill=col, width=max(1, int(width * K)), joint="curve")

    def label(text, x, y, size, turn=0.0, col=INK):
        f = font(size)
        b = f.getbbox(text)
        t = Image.new("L", (b[2] + 8, b[3] + 8), 0)
        ImageDraw.Draw(t).text((4, 4), text, font=f, fill=255)
        t = t.rotate(turn, expand=True, resample=Image.BICUBIC)
        im.paste(Image.new("RGB", t.size, col), (int(x - t.width / 2), int(y - t.height / 2)), t)

    # the polders: long strips between ditches, each its own green; the IJ above, combed with little waves
    for i in range(-46, 47):
        x0, x1 = i * 0.115, i * 0.115 + 0.115
        top = 0.05
        for y0 in (top, 1.1, 2.1, 3.1, 4.1):
            g = r.uniform(0.9, 1.06)
            s = 0.35
            d.polygon([at((x0 + s * y0 * i / 46, y0)), at((x1 + s * y0 * i / 46, y0)), at((x1 + s * (y0 + 1) * i / 46, y0 + 1)), at((x0 + s * (y0 + 1) * i / 46, y0 + 1))],
                      fill=tuple(int(c * g) for c in (r.choice((GREEN, (190, 186, 124), (198, 184, 132))))), outline=(120, 118, 84))
    shore = [(-4, 0.16), (-2.9, 0.1), (-2.45, -0.02), (-1.2, -0.05), (0, -0.09), (1.2, -0.05), (2.45, -0.02), (3, 0.12), (4, 0.3)]
    d.polygon([(0, 0)] + [at(p) for p in shore] + [(W, 0)], fill=SEA)
    for _ in range(2600):
        x, y = r.uniform(0, W), r.uniform(0, cy - 0.12 * unit)
        L = r.uniform(5, 16) * K
        d.arc([x, y, x + L, y + L * 0.35], 200, 340, fill=(112, 126, 112), width=K)
    pen([at(p) for p in shore], 2.4)

    # the moat with its bastions, then the town: rings of blocks between canals, cut by the cross streets
    outer = [ring(WALL, a) for a in np.linspace(180, 0, 27)]
    star = []
    for i, p in enumerate(outer):
        k = 1.075 if i % 2 else 1.0
        nxt = 0.012
        star += [(p[0] * k - nxt, p[1] * k), (p[0] * k + nxt, p[1] * k)] if i % 2 else [p]
    d.polygon([at((p[0] * 1.06, p[1] * 1.06)) for p in star], fill=WASH, outline=INK)
    d.polygon([at(p) for p in star], fill=(214, 194, 146), outline=INK)
    pen([at(p) for p in star], 2.2)
    radii = [0.98] + [v for v in list(RINGS.values())[1:]] + [2.02, 2.3]
    gap = 0.028
    for r0, r1 in zip(radii, radii[1:]):
        cuts = [0.6]
        while cuts[-1] < 179:
            cuts.append(min(179.4, cuts[-1] + r.uniform(5.5, 9.5) / (r1 / 1.4)))
        for a0, a1 in zip(cuts, cuts[1:]):
            q0, q1 = r0 + gap, r1 - gap
            pad = 0.7 / q1
            c = [ring(q0, a0 + pad), ring(q0, a1 - pad), ring(q1, a1 - pad), ring(q1, a0 + pad)]
            f = r.uniform(0.88, 1.08)
            d.polygon([at(p) for p in c], fill=tuple(int(v * f) for v in BLOCK), outline=INK)
            inner = [((p[0] * 0.62 + sum(q[0] for q in c) / 4 * 0.38), (p[1] * 0.62 + sum(q[1] for q in c) / 4 * 0.38)) for p in c]
            d.polygon([at(p) for p in inner], fill=(176, 172, 112), outline=(110, 92, 64))      # the gardens behind
            for s in range(4):                                                                 # party walls
                p, q, u, v = c[s], c[(s + 1) % 4], inner[s], inner[(s + 1) % 4]
                n = max(2, int(math.dist(p, q) / 0.018))
                for i in range(1, n):
                    t = i / n
                    d.line([at((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)), at((u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t))], fill=(96, 62, 42), width=K)
    # the old town inside the Singel: long blocks between its five straight canals
    core = [ring(0.94, a) for a in np.linspace(180, 0, 60)]
    def inside(x, y):
        a = math.degrees(math.atan2(y / 0.92, x))
        return 1.0 < a < 179.0 and math.hypot(x, y) < math.hypot(*ring(0.93, a))
    d.polygon([at(p) for p in core], fill=(214, 194, 146))
    x = -0.93
    while x < 0.92:
        bw = r.uniform(0.055, 0.085)
        y = 0.0
        while y < 0.9:
            bh = r.uniform(0.07, 0.16)
            c = [(x + 0.006, y + 0.006), (x + bw - 0.006, y + 0.006), (x + bw - 0.006, y + bh - 0.006), (x + 0.006, y + bh - 0.006)]
            if all(inside(*p) for p in c):
                f = r.uniform(0.86, 1.08)
                d.polygon([at(p) for p in c], fill=tuple(int(v * f) for v in BLOCK), outline=INK)
                for i in range(1, int(bh / 0.016)):
                    d.line([at((c[0][0], y + i * 0.016)), at((c[1][0], y + i * 0.016))], fill=(110, 72, 50), width=K)
            y += bh
        x += bw
    def canal(pts, wide):
        q = [at(p) for p in pts]
        d.line(q, fill=INK, width=int((wide + 2.6) * K), joint="curve")
        d.line(q, fill=WASH, width=int(wide * K), joint="curve")
    for v in RINGS.values():
        canal([ring(v, a) for a in np.linspace(180, 0, 90)], 9)
    for a in (166, 137, 107, 74, 44, 14):
        canal([ring(1.63, a), ring(WALL, a)], 6)
    for x, y1 in ((-0.42, 0.72), (-0.2, 0.8), (0.24, 0.78), (0.36, 0.76), (0.52, 0.66)):
        canal([(x, -0.02), (x * 0.96, y1 * 0.5), (x * 0.8, y1)], 6)
    canal(AMSTEL, 26)
    for t in range(5):   # bridges over the river, and the Dam across its mouth
        p, q = AMSTEL[2 + t], AMSTEL[3 + t] if 3 + t < len(AMSTEL) else AMSTEL[-1]
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = (q[1] - p[1], p[0] - q[0])
        k = 0.05 / math.hypot(*n)
        pen([at((m[0] - n[0] * k, m[1] - n[1] * k)), at((m[0] + n[0] * k, m[1] + n[1] * k))], 5, (188, 166, 120))
    for x, y in ((-0.12, 0.33), (0.17, 0.2), (-1.5, 0.52), (0.5, 0.93), (-0.3, 0.12)):   # the churches, drawn standing up
        px, py = at((x, y))
        s = 30 * K
        d.polygon([(px - s, py), (px - s, py - s * 0.6), (px + s * 0.5, py - s * 0.6), (px + s * 0.5, py)], fill=(224, 206, 168), outline=INK)
        d.polygon([(px + s * 0.5, py), (px + s * 0.5, py - s), (px + s * 0.75, py - s * 2.1), (px + s, py - s), (px + s, py)], fill=(120, 130, 132), outline=INK)

    # ships on the IJ, a compass rose and its lines, the arms of the city, the title, a border
    for _ in range(26):
        x, y, s = r.uniform(0.05, 0.95) * W, r.uniform(0.05, 0.235) * H, r.uniform(16, 34) * K
        if abs(x - cx) < W * 0.17 and y < H * 0.17:
            continue
        f = r.choice((-1, 1))
        d.polygon([(x - s * f, y), (x + s * 1.1 * f, y - s * 0.12), (x + s * 0.8 * f, y + s * 0.28), (x - s * 0.8 * f, y + s * 0.28)], fill=(112, 82, 54), outline=INK)
        for m, t in ((-0.5, 1.0), (0.05, 1.35), (0.55, 1.05)):
            mx = x + m * s * f
            d.line([(mx, y), (mx, y - s * t)], fill=INK, width=K)
            for lv in (0.3, 0.68):
                yy = y - s * t * lv
                d.polygon([(mx - s * 0.2, yy), (mx + s * 0.2, yy), (mx + s * 0.27, yy + s * 0.27), (mx - s * 0.27, yy + s * 0.27)], fill=(232, 220, 188), outline=INK)
    ox, oy = W * 0.13, H * 0.73
    for k in range(32):
        a = math.pi * k / 16
        d.line([(ox, oy), (ox + W * 0.2 * math.cos(a), oy + W * 0.2 * math.sin(a))], fill=(150, 120, 84), width=K)
    for k in range(16):
        a, L = math.pi * k / 8, (70 if k % 4 == 0 else 50 if k % 2 == 0 else 32) * K
        for s, c in ((-1, (150, 48, 36)), (1, (232, 216, 176))):
            b = a + s * math.pi / 8
            d.polygon([(ox, oy), (ox + L * math.cos(a), oy + L * math.sin(a)), (ox + L * 0.28 * math.cos(b), oy + L * 0.28 * math.sin(b))], fill=c, outline=INK)
    tx, ty, tw, th = W * 0.5, H * 0.105, W * 0.16, H * 0.055
    d.rounded_rectangle([tx - tw, ty - th, tx + tw, ty + th], 26 * K, fill=(228, 208, 160), outline=INK, width=4 * K)
    d.rounded_rectangle([tx - tw + 12 * K, ty - th + 12 * K, tx + tw - 12 * K, ty + th - 12 * K], 18 * K, outline=(150, 48, 36), width=3 * K)
    label("AMSTELODAMUM", tx, ty - th * 0.24, 62)
    label("de stadt van het water, nae 't leven", tx, ty + th * 0.52, 26)
    sx, sy, sw = W * 0.875, H * 0.68, W * 0.034
    d.polygon([(sx - sw, sy), (sx + sw, sy), (sx + sw, sy + sw * 1.7), (sx, sy + sw * 2.6), (sx - sw, sy + sw * 1.7)], fill=(150, 44, 34), outline=INK)
    d.polygon([(sx - sw * 0.36, sy), (sx + sw * 0.36, sy), (sx + sw * 0.36, sy + sw * 2.36), (sx, sy + sw * 2.6), (sx - sw * 0.36, sy + sw * 2.36)], fill=(36, 30, 26))
    for k in range(3):
        y, q = sy + sw * (0.4 + 0.66 * k), sw * 0.23
        for s in (-1, 1):
            d.line([(sx - q, y - q * s), (sx + q, y + q * s)], fill=(230, 218, 188), width=int(sw * 0.13))
    label("HET YE", W * 0.24, H * 0.16, 66)
    label("HET YE", W * 0.77, H * 0.16, 66)
    label("De Rivier den Amstel", *at((1.98, 2.62)), 30, -62)
    for name, v in RINGS.items():
        x, y = at(ring(v - 0.045, 105))
        label(name, x, y, 21, 7 if name != "Singel" else 5)

    # the crayon: three lines, each with its hour; this house; the way he should go
    a = np.asarray(im, float)
    marks = Image.new("L", (W, H), 0)
    m = ImageDraw.Draw(marks)
    def crayon(pts, width=9):
        q = []
        for p, n in zip(pts, pts[1:]):
            for i in range(14):
                t = i / 14
                q.append((p[0] + (n[0] - p[0]) * t + r.gauss(0, 1.6 * K), p[1] + (n[1] - p[1]) * t + r.gauss(0, 1.6 * K)))
        m.line(q + [pts[-1]], fill=255, width=width * K, joint="curve")
    def hand(text, x, y, size):
        f = ImageFont.truetype(str(FONTS / "EBGaramond-Italic.ttf"), int(size * K))
        m.text((x, y), text, font=f, fill=255, stroke_width=2 * K, stroke_fill=255)
    for v, hour, a0 in ((2.12, "22.10", 158), (1.5, "23.25", 164), (1.07, "0.40", 40)):
        crayon([at(tuple(c * (1 + 0.03 * math.sin(k * 1.7)) for c in ring(v, k_a))) for k, k_a in enumerate(np.linspace(172, 8, 22))])
        x, y = at(ring(v + 0.05, a0))
        hand(hour, x, y, 58)
    hx, hy = at(ring(1.2, 97))
    m.ellipse([hx - 46 * K, hy - 40 * K, hx + 46 * K, hy + 40 * K], outline=255, width=9 * K)
    dam = at((-0.06, 0.36))
    crayon([(hx + 14 * K, hy - 40 * K), at((0.06, 0.8)), (dam[0] + 6 * K, dam[1] + 30 * K)], 8)
    crayon([(dam[0] - 24 * K, dam[1] + 66 * K), (dam[0] + 6 * K, dam[1] + 26 * K), (dam[0] + 40 * K, dam[1] + 60 * K)], 8)
    hand("droog?", dam[0] - 190 * K, dam[1] - 26 * K, 62)
    wax = np.asarray(marks, float) / 255 * (0.62 + 0.38 * (np.asarray(Image.effect_noise((W, H), 90), float) / 255 > 0.44))
    a = a * (1 - wax[..., None]) + np.array([168, 26, 20.0]) * wax[..., None]

    # paper on linen, varnish gone brown, folds and cracks, damp coming up it
    im = Image.fromarray(a.astype(np.uint8)).resize((w, h), Image.LANCZOS)
    a = np.asarray(im, float) / 255
    age = fbm(h, w, 5, 21)[..., None]
    a = a * (0.78 + 0.3 * age) * np.array([1.0, 0.92, 0.74])
    y = np.linspace(0, 1, h)[:, None] + 0.13 * (fbm(h, w, 6, 23) - 0.5)
    damp = np.clip((y - 0.74) / 0.02, 0, 1)
    rim = np.exp(-(((y - 0.745) / 0.008) ** 2))
    a = a * (1 - 0.34 * damp[..., None]) * (1 - 0.45 * rim[..., None])
    crack = np.abs(fbm(h, w, 34, 25, 3) - 0.5) < 0.006
    a = np.where(crack[..., None], a * 0.66 + 0.08, a)
    b = 26
    frame = np.zeros((h, w), bool)
    frame[:b] = frame[-b:] = True
    frame[:, :b] = frame[:, -b:] = True
    a = np.where(frame[..., None], a * 0.35, a)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def make(out: Path = OUT) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    done = []
    for name, fn in (("delft", delft), ("breach", lambda: paint(*breach_plan())), ("schipbreuk", lambda: paint(*storm_plan(), seed=9)), ("wandkaart", wandkaart), ("ambulance", ambulance_side)):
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
