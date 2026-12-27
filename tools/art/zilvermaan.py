# damned_waters/tools/art/zilvermaan.py
"""Purpose: the artwork of Theater de Zilvermaan, the picture palace on the Reguliersbreestraat (tools/blender/paleis.py
hangs it): the stained glass over its doors, its glazed tile, the letterboard on its marquee, its posters. All of it
drawn here, and every film on it made up.

  python3 tools/art/zilvermaan.py            paints the lot into pipeline_out/assets/dutch

ELI5: the sign painter, the glazier and the potter of one cinema, in one file.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
ART = REPO / "pipeline_out" / "assets" / "dutch"
FILM = "DE ZONDVLOED"
FONTS = ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/")


def font(name: str, size: float) -> ImageFont.FreeTypeFont:
    for d in FONTS:
        if (Path(d) / name).exists():
            return ImageFont.truetype(str(Path(d) / name), max(4, int(size)))
    raise FileNotFoundError(name)


# ── The window over the doors ────────────────────────────────────────────────────
def window(w: int = 1280, h: int = 1400) -> tuple[Image.Image, Image.Image]:
    """A silver moon with its rays stepped like a skyscraper, over a sea of scales: the glass, and its leads."""
    r = random.Random(1921)
    im, lead = Image.new("RGB", (w, h), (10, 18, 44)), Image.new("L", (w, h), 0)
    d, q = ImageDraw.Draw(im), ImageDraw.Draw(lead)
    cx, cy, R = w / 2, h * 0.36, w * 0.2
    sea = h * 0.66
    vary = lambda c, a=0.16: tuple(int(max(0, min(255, v * r.uniform(1 - a, 1 + a)))) for v in c)
    pane = lambda P, c, t=5: (d.polygon(P, fill=vary(c)), q.line([*P, P[0]], 255, t, joint="curve"))
    # the sky: rays, each cut across in steps, night blue at the edges, amber close in
    n = 28
    steps = [R * 1.16, R * 1.7, R * 2.35, R * 3.1, R * 4.0, R * 5.2, R * 7.0]
    near, far = np.array((232, 150, 44)), np.array((12, 26, 74))
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for j in range(len(steps) - 1):
            k = j / (len(steps) - 2)
            c = near * (1 - k) ** 1.6 + far * (1 - (1 - k) ** 1.6)
            if i % 2:
                c = c * 0.62 + np.array((8, 40, 62)) * 0.38
            if (i + j) % 7 == 0:
                c = np.array((150, 20, 26)) * (1.0 - 0.4 * k)
            pane([(cx + math.cos(a) * s, cy + math.sin(a) * s) for a, s in ((a0, steps[j]), (a1, steps[j]), (a1, steps[j + 1]), (a0, steps[j + 1]))], c)
    # the moon: a crescent of pale glass, the dark of it next to it
    d.ellipse([cx - R * 1.16, cy - R * 1.16, cx + R * 1.16, cy + R * 1.16], fill=(30, 66, 96))
    q.ellipse([cx - R * 1.16, cy - R * 1.16, cx + R * 1.16, cy + R * 1.16], outline=255, width=9)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(226, 236, 240))
    ox, oy, Q = cx + R * 0.42, cy - R * 0.16, R * 0.84
    disc = Image.new("L", (w, h), 0)
    ImageDraw.Draw(disc).ellipse([cx - R, cy - R, cx + R, cy + R], fill=255)
    dark, rim = Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
    ImageDraw.Draw(dark).ellipse([ox - Q, oy - Q, ox + Q, oy + Q], fill=255)
    ImageDraw.Draw(rim).ellipse([ox - Q, oy - Q, ox + Q, oy + Q], outline=255, width=8)
    im.paste((34, 74, 108), (0, 0), Image.fromarray(np.minimum(disc, dark)))
    lead.paste(255, (0, 0), Image.fromarray(np.minimum(disc, rim)))
    q.ellipse([cx - R, cy - R, cx + R, cy + R], outline=255, width=8)
    for a in range(75, 291, 24):                                         # its crescent in pieces
        s = math.radians(a)
        q.line([(cx + R * math.cos(s), cy + R * math.sin(s)), (ox + Q * math.cos(s), oy + Q * math.sin(s))], 255, 5)
    # the sea: scales, row over row
    rows, s = 9, w / 9
    for j in range(rows):
        y = sea + j * s * 0.42
        for i in range(-1, 11):
            x = i * s + (s / 2 if j % 2 else 0)
            for k, c in enumerate(((18, 92, 104), (10, 58, 84), (178, 206, 204), (8, 36, 66))):
                rr = s * 0.62 * (1 - 0.25 * k)
                c = c if k != 2 or (i + j) % 3 else (214, 142, 50)
                d.pieslice([x - rr, y - rr + s * 0.3, x + rr, y + rr + s * 0.3], 180, 360, fill=vary(c))
                q.arc([x - rr, y - rr + s * 0.3, x + rr, y + rr + s * 0.3], 180, 360, 255, 5 if k else 7)
            d.rectangle([x - s, y + s * 0.3, x + s, h + 400], fill=(8, 32, 58))
            q.rectangle([x - s, y + s * 0.3 + 4, x + s, h + 400], fill=0)
    # a border of small panes
    b = int(w * 0.045)
    for k in range(0, h, int(b * 1.6)):
        for x0 in (0, w - b):
            pane([(x0, k), (x0 + b, k), (x0 + b, k + b * 1.6), (x0, k + b * 1.6)], (170, 104, 24) if (k // int(b * 1.6)) % 3 else (128, 16, 22), 6)
    seedy = np.random.default_rng(3).normal(0, 1, (h // 6 + 1, w // 6 + 1))   # antique glass: streaky, seeded
    streak = np.asarray(Image.fromarray(((seedy - seedy.min()) / np.ptp(seedy) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    out = np.asarray(im, np.float32) * (0.66 + 0.7 * streak[..., None])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), lead.filter(ImageFilter.GaussianBlur(1.2))


# ── The tile ─────────────────────────────────────────────────────────────────────
def tile(px: int = 1024) -> tuple[Image.Image, Image.Image]:
    """Peacock scales in relief, half a metre a repeat (it tiles both ways): the glaze's colour, and its height."""
    y, x = np.mgrid[0:px, 0:px] / px
    n = 4
    H, C = np.zeros((px, px)), np.zeros((px, px, 3))
    bronze, petrol, deep, eye = (np.array(c, float) for c in ((0.42, 0.27, 0.09), (0.02, 0.13, 0.125), (0.008, 0.05, 0.062), (0.55, 0.62, 0.6)))
    for row in range(-1, 2 * n + 3):                                     # from the top down, each row over the one above
        for col in range(-1, n + 2):
            cx, cy = (col + (0.5 if row % 2 else 0)) / n, row / (2 * n)
            dx, dy = (x - cx) * n, (y - cy) * n
            q = np.hypot(dx, dy)
            on = (q < 0.52) & (dy > -0.5)
            rib = 0.5 + 0.5 * np.cos(np.arctan2(dx, dy) * 26)
            dome = np.sqrt(np.clip(1 - (q / 0.56) ** 2, 0, 1))
            edge = np.exp(-((q - 0.455) / 0.028) ** 2)
            hub = np.exp(-(q / 0.12) ** 2)
            height = 0.35 + 0.4 * dome + 0.35 * edge + 0.3 * hub + 0.07 * rib * (q > 0.16)
            c = petrol * (0.6 + 0.5 * rib)[..., None] * (1 - edge)[..., None] + bronze * edge[..., None]
            c = c * (1 - hub)[..., None] + eye * hub[..., None]
            c = np.where((q > 0.15)[..., None] & (q < 0.24)[..., None], deep, c)
            H, C = np.where(on, height, H), np.where(on[..., None], c, C)
    H = (H - H.min()) / np.ptp(H)
    return Image.fromarray((np.clip(C, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)), Image.fromarray((H * 65535).astype(np.uint16))


# ── The lobby's floor ────────────────────────────────────────────────────────────
def inlay(w_m: float = 15.95, h_m: float = 14.0, at: tuple[float, float] = (7.98, 7.0), px: int = 120) -> tuple[Image.Image, Image.Image]:
    """Terrazzo in four colours, brass strips between them: the moon under its lamp, rays out to the walls, waves for a
    border. The colours, and where the brass is."""
    w, h, k = int(w_m * px), int(h_m * px), 2                            # (drawn at twice the size, then shrunk: clean edges)
    W, H, u = w * k, h * k, px * k
    im, brass = Image.new("RGB", (W, H), (24, 26, 28)), Image.new("L", (W, H), 0)
    d, q = ImageDraw.Draw(im), ImageDraw.Draw(brass)
    cx, cy = at[0] * u, at[1] * u
    bone, black, sea, wine = (176, 164, 138), (22, 23, 25), (26, 66, 62), (92, 22, 20)
    n = 32
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d.polygon([(cx, cy)] + [(cx + math.cos(a) * 14 * u, cy + math.sin(a) * 14 * u) for a in (a0, a1)], fill=(bone, sea, black, sea)[i % 4])
        q.line([(cx, cy), (cx + math.cos(a0) * 14 * u, cy + math.sin(a0) * 14 * u)], 255, int(0.012 * u))
    for r0, ink in ((3.3, black), (3.05, bone), (2.45, sea), (2.3, black)):
        d.ellipse([cx - r0 * u, cy - r0 * u, cx + r0 * u, cy + r0 * u], fill=ink)
        q.ellipse([cx - r0 * u, cy - r0 * u, cx + r0 * u, cy + r0 * u], outline=255, width=int(0.014 * u))
    inner = Image.new("L", (W, H), 0)
    ImageDraw.Draw(inner).ellipse([cx - 2.3 * u, cy - 2.3 * u, cx + 2.3 * u, cy + 2.3 * u], fill=255)
    brass.paste(0, (0, 0), Image.fromarray(np.where(np.asarray(inner) > 0, 255, 0).astype(np.uint8)))
    q = ImageDraw.Draw(brass)
    q.ellipse([cx - 2.3 * u, cy - 2.3 * u, cx + 2.3 * u, cy + 2.3 * u], outline=255, width=int(0.014 * u))
    R, o, b = 1.75 * u, 0.72 * u, 1.5 * u                                # the crescent
    moon, bite = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
    ImageDraw.Draw(moon).ellipse([cx - R, cy - R, cx + R, cy + R], fill=255)
    ImageDraw.Draw(bite).ellipse([cx + o - b, cy - b, cx + o + b, cy + b], fill=255)
    shape = np.where((np.asarray(moon) > 0) & (np.asarray(bite) == 0), 255, 0).astype(np.uint8)
    im.paste((206, 202, 190), (0, 0), Image.fromarray(shape))
    fat = np.asarray(Image.fromarray(shape).filter(ImageFilter.MaxFilter(5)), int) - np.asarray(Image.fromarray(shape).filter(ImageFilter.MinFilter(5)), int)
    brass.paste(255, (0, 0), Image.fromarray((fat > 0).astype(np.uint8) * 255))
    m = 0.95 * u                                                         # the border: wine, then black with waves in bone
    for grow, ink in ((m, black), (m * 0.86, wine), (m * 0.74, black)):
        for box in ([0, 0, W, grow], [0, H - grow, W, H], [0, 0, grow, H], [W - grow, 0, W, H]):
            d.rectangle(box, fill=ink)
            q.rectangle(box, fill=0)
    for grow in (m, m * 0.86, m * 0.74):
        q.rectangle([grow, grow, W - grow, H - grow], outline=255, width=int(0.012 * u))
    s = 0.36 * u
    for i in range(-1, int(max(W, H) / s) + 1):
        for x, y, a0 in ((i * s + s / 2, m * 0.62, 180), (i * s + s / 2, H - m * 0.14, 180), (m * 0.62, i * s + s / 2, 90), (W - m * 0.14, i * s + s / 2, 90)):
            for f, ink in ((0.5, bone), (0.38, black), (0.26, sea), (0.13, bone)):
                d.pieslice([x - s * f, y - s * f, x + s * f, y + s * f], a0, a0 + 180, fill=ink)
            q.arc([x - s * 0.5, y - s * 0.5, x + s * 0.5, y + s * 0.5], a0, a0 + 180, 255, int(0.008 * u))
    im, brass = im.resize((w, h), Image.LANCZOS), brass.resize((w, h), Image.LANCZOS)
    rng = np.random.default_rng(7)                                       # chips of marble in the cement
    chips = np.asarray(Image.fromarray((rng.random((h // 3 + 1, w // 3 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    fine = rng.random((h, w))
    a = np.asarray(im, np.float32)
    a = a * (0.86 + 0.26 * chips[..., None]) + ((chips > 0.86) * 34.0 * fine)[..., None] - ((chips < 0.1) * 12.0)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), brass


# ── The letterboard ──────────────────────────────────────────────────────────────
def board(lines: list[tuple[str, tuple[int, int, int]]], w_m: float, h_m: float, seed: int, gone: tuple[int, ...] = (), px: int = 190) -> Image.Image:
    """Opal glass on its rails, loose letters hung on it by a boy on a ladder; `gone`: letters the wind had."""
    r = random.Random(seed)
    w, h = int(w_m * px), int(h_m * px)
    im = Image.new("RGB", (w, h), (246, 238, 218))
    d = ImageDraw.Draw(im)
    rows = len(lines)
    step = h / rows
    k = 0
    for j, (words, ink) in enumerate(lines):
        size = step * 0.86
        f = font("DejaVuSans-Bold.ttf", size)
        wide = [d.textlength(c, font=f) + size * 0.06 if c != " " else size * 0.38 for c in words]
        if sum(wide) > w * 0.95:
            size *= w * 0.95 / sum(wide)
            f = font("DejaVuSans-Bold.ttf", size)
            wide = [d.textlength(c, font=f) + size * 0.06 if c != " " else size * 0.38 for c in words]
        x, mid = (w - sum(wide)) / 2, (j + 0.5) * step
        for c, ww in zip(words, wide):
            if c != " ":
                if k not in gone:
                    one = Image.new("L", (int(ww * 1.7) + 8, int(size * 1.7)), 0)
                    ImageDraw.Draw(one).text((one.width / 2, one.height / 2), c, 255, f, anchor="mm")
                    one = one.rotate(r.uniform(-1.6, 1.6) if r.random() > 0.08 else r.choice((-9, 8)), Image.BICUBIC)
                    im.paste(ink, (int(x + ww / 2 - one.width / 2), int(mid - one.height / 2 + r.uniform(-0.012, 0.012) * size)), one)
                k += 1
            x += ww
    for j in range(rows + 1):                                            # the rails they hang on
        y = min(h - 2, j * step)
        d.line([(0, y), (w, y)], (120, 112, 98), max(2, px // 60))
    for i in range(1, round(w_m / 0.9)):                                 # the sheets of glass, and the tubes behind them
        x = w * i / round(w_m / 0.9)
        d.line([(x, 0), (x, h)], (176, 168, 150), 2)
    y = (np.arange(h) / h)[:, None, None]
    glow = 0.72 + 0.28 * np.abs(np.sin(y * rows * math.pi))
    rng = np.random.default_rng(seed)
    dirt = np.asarray(Image.fromarray((rng.random((h // 40 + 2, w // 10 + 2)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32)[..., None] / 255
    out = np.asarray(im, np.float32) * glow * (0.86 + 0.14 * dirt)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# ── The posters ──────────────────────────────────────────────────────────────────
def poster(kind: int, w: int = 900, h: int = 1290) -> Image.Image:
    """0: tonight's film, one wave over a sleeping town; 1: the same from under water; 2: what they'd have shown next week."""
    r = random.Random(70 + kind)
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    if kind == 0:
        for y in range(h):
            t = y / h
            d.line([(0, y), (w, y)], tuple(int(a + (b - a) * t) for a, b in zip((14, 22, 46), (196, 96, 38))))
        d.ellipse([w * 0.56, h * 0.13, w * 0.86, h * 0.13 + w * 0.3], fill=(236, 226, 198))
        dark = (14, 14, 24)
        tw, tx, ty = w * 0.13, w * 0.33, h * 0.36                        # what still stands out of it: a tower, its clock stopped, a few roofs
        d.rectangle([tx - tw, ty, tx + tw, h], fill=dark)
        d.polygon([(tx - tw * 1.15, ty), (tx + tw * 1.15, ty), (tx + tw * 0.7, ty - tw * 0.8), (tx + tw * 0.34, ty - tw * 1.1), (tx + tw * 0.2, ty - tw * 2.1), (tx, ty - tw * 3.3), (tx - tw * 0.2, ty - tw * 2.1), (tx - tw * 0.34, ty - tw * 1.1), (tx - tw * 0.7, ty - tw * 0.8)], fill=dark)
        c, rr = (tx, ty + tw * 0.95), tw * 0.62
        d.ellipse([c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr], fill=(250, 214, 140))
        for ang, long, t in ((354, 0.5, 10), (282, 0.8, 7)):             # (11:47)
            d.line([c, (c[0] + math.sin(math.radians(ang)) * rr * long, c[1] - math.cos(math.radians(ang)) * rr * long)], dark, t)
        for x, top, b in ((0.0, 0.5, 0.15), (0.13, 0.535, 0.09), (0.5, 0.52, 0.12), (0.61, 0.485, 0.13), (0.73, 0.53, 0.11), (0.85, 0.5, 0.17)):
            x, y, b = x * w, top * h, b * w
            d.polygon([(x, h), (x, y), (x + b * 0.22, y - b * 0.3), (x + b * 0.34, y - b * 0.62), (x + b * 0.66, y - b * 0.62), (x + b * 0.78, y - b * 0.3), (x + b, y), (x + b, h)], fill=dark)
            if x > w * 0.55 and x < w * 0.7:
                d.rectangle([x + b * 0.42, y - b * 0.2, x + b * 0.58, y + b * 0.02], fill=(250, 196, 96))
        s, sea = w / 6, h * 0.55                                         # the sea, scale over scale
        for j in range(13):
            y = sea + j * s * 0.36
            for i in range(-1, 8):
                x = i * s + (s / 2 if j % 2 else 0)
                for k, ink in enumerate(((228, 222, 196), (16, 78, 92), (206, 206, 184), (10, 50, 68), (6, 30, 46))):
                    r2 = s * 0.64 * (1 - (0.0, 0.07, 0.34, 0.4, 0.68)[k])
                    fade = 1 - 0.05 * j
                    d.pieslice([x - r2, y - r2 + s * 0.3, x + r2, y + r2 + s * 0.3], 180, 360, fill=tuple(int(v * fade) for v in ink))
        d.rectangle([0, h * 0.8, w, h], fill=(6, 22, 34))
        title, col = FILM.split(" "), (244, 232, 204)
        d.text((w / 2, h * 0.055), "VERA LINDT    \u00b7    MAURITS KAAN", col, font("DejaVuSans-Bold.ttf", 27), anchor="mm")
        d.text((w / 2, h * 0.872), title[1], (250, 236, 206), font("DejaVuSerif-Bold.ttf", 112), anchor="mm")
        d.text((w / 2, h * 0.818), title[0], (236, 200, 150), font("DejaVuSerif-Bold.ttf", 44), anchor="mm")
        d.text((w / 2, h * 0.945), "\u201eNIEMAND GELOOFDE HAAR\u201d", (220, 176, 120), font("DejaVuSerif.ttf", 25), anchor="mm")
    elif kind == 1:
        for y in range(h):
            t = y / h
            d.line([(0, y), (w, y)], tuple(int(a + (b - a) * t ** 0.7) for a, b in zip((88, 150, 146), (2, 12, 22))))
        rays = Image.new("L", (w, h), 0)
        q = ImageDraw.Draw(rays)
        for i in range(14):
            a = w * (0.2 + 0.045 * i) + r.uniform(-20, 20)
            q.polygon([(a, 0), (a + r.uniform(8, 34), 0), (a * 1.7 - w * 0.3 + 60, h * 0.8), (a * 1.7 - w * 0.3 - 30, h * 0.8)], fill=int(r.uniform(30, 90)))
        im.paste((190, 226, 214), (0, 0), rays.filter(ImageFilter.GaussianBlur(9)))
        d = ImageDraw.Draw(im)
        cx, cy = w * 0.5, h * 0.44                                       # a hand, reaching up
        ink = (4, 14, 22)
        d.polygon([(cx - 58, h * 0.86), (cx - 40, cy + 110), (cx + 44, cy + 110), (cx + 66, h * 0.86)], fill=ink)
        d.ellipse([cx - 66, cy - 6, cx + 66, cy + 150], fill=ink)
        for x, long, lean, t in ((-48, 150, -0.14, 26), (-16, 184, -0.03, 28), (17, 176, 0.06, 27), (47, 138, 0.17, 23)):
            a, b = (cx + x, cy + 34), (cx + x + math.sin(lean) * long, cy + 34 - math.cos(lean) * long)
            d.line([a, b], ink, t)
            for e in (a, b):
                d.ellipse([e[0] - t / 2, e[1] - t / 2, e[0] + t / 2, e[1] + t / 2], fill=ink)
        d.line([(cx - 52, cy + 92), (cx - 128, cy + 14)], ink, 28)
        d.ellipse([cx - 142, cy, cx - 114, cy + 28], fill=ink)
        d.text((w / 2, h * 0.9), FILM, (222, 236, 228), font("DejaVuSerif-Bold.ttf", 92), anchor="mm")
        d.text((w / 2, h * 0.955), "PREMI\u00c8RE  VANAVOND  21.00", (214, 170, 90), font("DejaVuSans-Bold.ttf", 30), anchor="mm")
    else:
        d.rectangle([0, 0, w, h], fill=(150, 24, 20))
        for i in range(24):
            a0, a1 = math.pi * i / 12, math.pi * (i + 0.5) / 12
            d.polygon([(w / 2, h * 0.42)] + [(w / 2 + math.cos(a) * h, h * 0.42 + math.sin(a) * h) for a in (a0, a1)], fill=(176, 44, 26))
        d.ellipse([w * 0.2, h * 0.42 - w * 0.3, w * 0.8, h * 0.42 + w * 0.3], fill=(240, 214, 160))
        d.polygon([(w * 0.36, h * 0.62), (w * 0.4, h * 0.4), (w * 0.47, h * 0.33), (w * 0.44, h * 0.27), (w * 0.5, h * 0.22), (w * 0.56, h * 0.27), (w * 0.53, h * 0.33), (w * 0.6, h * 0.4), (w * 0.64, h * 0.62)], fill=(20, 12, 14))
        d.polygon([(w * 0.36, h * 0.268), (w * 0.64, h * 0.268), (w * 0.58, h * 0.25), (w * 0.565, h * 0.19), (w * 0.435, h * 0.19), (w * 0.42, h * 0.25)], fill=(20, 12, 14))
        d.text((w / 2, h * 0.76), "DE LAATSTE", (244, 224, 180), font("DejaVuSerif-Bold.ttf", 72), anchor="mm")
        d.text((w / 2, h * 0.83), "TRAM", (244, 224, 180), font("DejaVuSerif-Bold.ttf", 118), anchor="mm")
        d.text((w / 2, h * 0.93), "VANAF DONDERDAG", (240, 190, 90), font("DejaVuSans-Bold.ttf", 34), anchor="mm")
    grain = np.random.default_rng(kind).normal(0, 5, (h, w, 1))
    out = np.asarray(im, np.float32) + grain
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


INK, RED = (20, 18, 18), (150, 14, 12)
FRONT = [("VANAVOND  GALA-PREMI\u00c8RE", RED), (FILM, INK), ("UITVERKOCHT", INK)]
SIDE = [("PREMI\u00c8RE", RED), ("DE ZOND", INK), ("VLOED", INK)]


def paint() -> list[Path]:
    ART.mkdir(parents=True, exist_ok=True)
    glass, lead = window()
    colour, height = tile()
    floor, brass = inlay()
    out = {"zm_vloer": floor, "zm_messing": brass, "zm_glas": glass, "zm_lood": lead, "zm_tegel": colour, "zm_tegel_h": height, "zm_bord": board(FRONT, 9.6, 1.5, 5, (27, 38)), "zm_bord_l": board(SIDE, 2.9, 1.5, 6), "zm_bord_r": board(SIDE, 2.9, 1.5, 7, (9,))}
    out |= {f"zm_affiche{i}": poster(i) for i in range(3)}
    for k, im in out.items():
        im.save(ART / f"{k}.png")
        print(f"[zilvermaan] {k}.png {im.size}")
    return [ART / f"{k}.png" for k in out]


if __name__ == "__main__":
    paint()
