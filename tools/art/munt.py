# damned_waters/tools/art/munt.py
"""Purpose: the paintwork of what lies under the Munttoren: the rescue helicopter's skin (its yellow, its lettering,
its panel lines and rivets, the soot and the scrapes of its last minute) and what is cast on the tower's great bell.
tools/blender/heli.py and tools/blender/klok.py wrap them round.

  python3 tools/art/munt.py            paints them into pipeline_out/assets/dutch

ELI5: a sticker sheet for a model aeroplane, and the pattern pressed into a bell's mould.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
ART = REPO / "pipeline_out" / "assets" / "dutch"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from heli_sheet import HIGH, LONG, LOW, TALL, WIDE, Y0, place  # noqa: E402

FONTS = ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/")

YELLOW, INK, BLUE = (206, 146, 8), (16, 17, 18), (14, 30, 70)


def font(name: str, size: float) -> ImageFont.FreeTypeFont:
    for d in FONTS:
        if (Path(d) / name).exists():
            return ImageFont.truetype(str(Path(d) / name), max(4, int(size)))
    raise FileNotFoundError(name)


def helicopter(px: int = 4096) -> tuple[Image.Image, Image.Image]:
    """(its paint, its marks): the marks are soot in red, scraped metal in green and height in blue."""
    r, k = random.Random(112), px / LONG
    w, h = px, int(TALL * k)
    paint = Image.new("RGB", (w, h), YELLOW)
    soot, bare, high = Image.new("L", (w, h), 0), Image.new("L", (w, h), 0), Image.new("L", (w, h), 128)
    dp, ds, db, dh = (ImageDraw.Draw(q) for q in (paint, soot, bare, high))
    at = lambda part, y, a: (place(part, y, a)[0] * w, (1 - place(part, y, a)[1]) * h)

    def seam(part, a, b):
        """A joint between two sheets: a groove, a hairline of dirt in it, and rivets either side."""
        (x0, y0), (x1, y1) = at(part, *a), at(part, *b)
        dh.line([(x0, y0), (x1, y1)], 40, max(1, round(0.004 * k)))
        dp.line([(x0, y0), (x1, y1)], tuple(int(c * 0.5) for c in YELLOW), 1)
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy, n = (x1 - x0) / L, (y1 - y0) / L, int(L / (0.04 * k))
        for s in (-1, 1):
            for i in range(n):
                q = (i + 0.5) / n * L
                cx, cy, e = x0 + ux * q - uy * s * 0.02 * k, y0 + uy * q + ux * s * 0.02 * k, max(0.8, 0.0042 * k)
                dh.ellipse([cx - e, cy - e, cx + e, cy + e], 190)

    def hatch(part, y, a, wide, tall, screws=8):
        x0, y0 = at(part, y - wide / 2, a + tall / 2)
        x1, y1 = at(part, y + wide / 2, a - tall / 2)
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        dh.rounded_rectangle([x0, y0, x1, y1], 0.03 * k, None, 34, max(1, round(0.005 * k)))
        dp.rounded_rectangle([x0, y0, x1, y1], 0.03 * k, None, tuple(int(c * 0.55) for c in YELLOW), 1)
        e, m = max(1, 0.008 * k), 0.022 * k
        for i in range(screws):
            t = i / screws * 2 * ((x1 - x0) + (y1 - y0))
            W, H = x1 - x0, y1 - y0
            cx, cy = (x0 + t, y0 + m) if t < W else (x1 - m, y0 + t - W) if t < W + H else (x1 - (t - W - H), y1 - m) if t < 2 * W + H else (x0 + m, y1 - (t - 2 * W - H))
            dp.ellipse([cx - e, cy - e, cx + e, cy + e], (74, 62, 30))

    for part in ("port", "starboard"):
        y = Y0 + 0.62
        while y < 9.6:                                  # frames, stringers
            seam(part, (y, LOW), (y, LOW + HIGH))
            y += 0.52 if y < 3.4 else 0.66
        for a in (1.02, 1.52, 2.24, 2.92, 3.36):
            seam(part, (Y0 + 0.4, a), (3.6, a))
        seam(part, (3.6, 2.5), (9.5, 3.3))
        for _ in range(26):
            y, a = r.uniform(-6.2, 8.4), r.uniform(1.1, 3.3)
            if not (-0.4 < y < 3.8 and 1.9 < a < 3.0) and not (5.7 < y < 8.2 and a > 2.7):          # (clear of the lettering)
                hatch(part, y, a, r.choice((0.14, 0.22, 0.34, 0.46)), r.choice((0.12, 0.18, 0.28)))
    for part in ("top", "belly"):
        y = Y0 + 0.62
        while y < 9.6:
            seam(part, (y, -WIDE / 2), (y, WIDE / 2))
            y += 0.52
        for a in (-0.62, 0.0, 0.62):
            seam(part, (Y0 + 0.4, a), (9.4, a))
        for _ in range(16):
            hatch(part, r.uniform(-6.0, 7.5), r.uniform(-0.8, 0.8), r.choice((0.18, 0.3, 0.42)), r.choice((0.16, 0.24, 0.36)))

    # ── what it says ──
    def say(part, text, y, a, tall, colour=INK, name="DejaVuSans-Bold.ttf", squeeze=1.0, box=None):
        f = font(name, 400)
        x0, y0, x1, y1 = f.getbbox(text)
        m = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(m).text((-x0, -y0), text, 255, font=f)
        s = tall * k / (y1 - y0)
        m = m.resize((max(1, int(m.width * s * squeeze)), max(1, int(m.height * s))), Image.LANCZOS)
        cx, cy = at(part, y, a)
        if box:
            q = 0.3 * tall * k
            dp.rectangle([cx - m.width / 2 - q, cy - m.height / 2 - q, cx + m.width / 2 + q, cy + m.height / 2 + q], box)
        paint.paste(colour, (int(cx - m.width / 2), int(cy - m.height / 2)), m)

    for part in ("port", "starboard"):
        band = [at(part, *q) for q in ((4.1, 1.0), (4.75, 1.0), (5.55, 4.4), (4.9, 4.4))]                       # the service's band, across the root of its tail
        dp.polygon(band, BLUE)
        for a, b in ((0, 3), (1, 2)):
            dp.line([band[a], band[b]], (196, 196, 188), max(1, round(0.05 * k)))
        say(part, "KUSTWACHT", 2.24, 2.66, 0.32, squeeze=0.94)
        say(part, "REDDING", 3.05, 2.2, 0.16, squeeze=1.4)
        say(part, "R-11", 6.35, 3.02, 0.26)
        say(part, "GEVAAR  \u25c4  ROTOR" if part == "starboard" else "ROTOR  \u25ba  GEVAAR", 7.45, 3.24, 0.085, (214, 210, 200), box=(132, 14, 12))
        for y, a, t in ((-3.4, 1.24, "NIET STAAN"), (-1.1, 1.28, "HIER OPKRIKKEN"), (0.4, 1.3, "AARDPUNT"), (-4.9, 2.98, "NOODUITGANG: TREK HENDEL"), (2.6, 1.72, "ACCU 24 V"), (3.2, 2.9, "INSPECTIE 200 UUR")):
            say(part, t, y, a, 0.04)
    say("top", "R-11", 1.2, 0.0, 0.5)
    for y, a in ((-3.0, 0.5), (-3.0, -0.5), (0.0, 0.0)):
        say("top", "NIET STAAN", y, a, 0.05, (130, 14, 12))
    letters = np.asarray(paint, np.int16)

    # ── what happened to it: exhaust, oil, the tower, the street ──
    for part in ("port", "starboard"):
        for _ in range(230):                            # the engines' breath, back along its shoulders
            y, a = r.gauss(-1.9, 0.5), r.gauss(3.55, 0.16)
            far = abs(r.gauss(0, 1.9)) + 0.5
            (x0, y0), (x1, y1) = at(part, y, a), at(part, y + far, a - 0.1 * far + r.gauss(0, 0.05))
            ds.line([(x0, y0), (x1, y1)], r.randint(50, 150), r.randint(3, int(0.09 * k)))
        for _ in range(150):                            # oil and dirt out of every joint, down
            y, a = r.uniform(-6.8, 8.5), r.uniform(1.2, 3.6)
            (x0, y0), (x1, y1) = at(part, y, a), at(part, y + r.gauss(0.02, 0.02), a - abs(r.gauss(0, 0.45)))
            ds.line([(x0, y0), (x1, y1)], r.randint(30, 130), r.randint(1, 4))
        hurt = 1.0 if part == "port" else 0.16
        for _ in range(int(900 * hurt)):                # scraped along the paving on its left side
            y, a = r.uniform(-6.9, 3.4), LOW + 0.4 + abs(r.gauss(0, 0.55))
            far = abs(r.gauss(0, 0.5)) + 0.03
            slope = r.gauss(0.12, 0.06)
            (x0, y0), (x1, y1) = at(part, y, a), at(part, y + far, a + far * slope)
            db.line([(x0, y0), (x1, y1)], r.randint(90, 255), r.choice((1, 1, 1, 2, 2, 3, 6)))
    for part in ("top", "belly"):
        for _ in range(170):
            y, a = r.uniform(-6.5, 8.0), r.uniform(-1.4, 1.4)
            far = abs(r.gauss(0, 0.6))
            (x0, y0), (x1, y1) = at(part, y, a), at(part, y + far, a + r.gauss(0, 0.05) * far)
            (db if r.random() < 0.55 else ds).line([(x0, y0), (x1, y1)], r.randint(60, 220), r.choice((1, 1, 2, 3, 5)))
    soot = soot.filter(ImageFilter.GaussianBlur(0.02 * k))
    speck = np.random.default_rng(11)
    coarse = np.asarray(Image.fromarray((speck.random((h // 24 + 1, w // 24 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    chips = (speck.random((h, w)) > 0.9985) & (coarse > 0.72)         # chipped where it's handled and where stones hit it
    chip = np.asarray(Image.fromarray((chips * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), np.uint8)
    chip = np.where(speck.random((h, w)) < 0.7, chip, 0).astype(np.uint8)
    bare = np.maximum(np.asarray(bare, np.uint8), chip)
    fade = (0.95 + 0.07 * coarse)[..., None]
    out = np.clip(letters * fade, 0, 255).astype(np.uint8)
    dent = np.asarray(high.filter(ImageFilter.GaussianBlur(0.7)), np.uint8)
    return Image.fromarray(out), Image.fromarray(np.dstack([np.asarray(soot, np.uint8), bare, dent]))


# ── The great bell ───────────────────────────────────────────────────────────────
MOTTO = "    VIVOS \u00b7 VOCO \u00b7 MORTVOS \u00b7 PLANGO \u00b7 FVLGVRA \u00b7 FRANGO "
MAKER = "    FRANCISCVS \u00b7 HEMONY \u00b7 ME \u00b7 FECIT \u00b7 AMSTELODAMI \u00b7 ANNO \u00b7 DOMINI \u00b7 M\u00b7DC\u00b7LXVIII "


def bell(px: int = 4096) -> Image.Image:
    """The relief round it, unrolled (left meets right; its shoulder at the top, its lip at the bottom): the motto, the
    founder, a frieze of leaves either side, the city's three crosses on its waist, and the rings a bell is turned with."""
    w, h = px, int(px * 0.3)
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    Y = lambda v: v * h

    def line(text, v0, v1):                             # one ring of letters, let out to go exactly round
        f = font("DejaVuSerif-Bold.ttf", 300)
        x0, y0, x1, y1 = f.getbbox(text)
        m = Image.new("L", (x1, 330), 0)
        ImageDraw.Draw(m).text((0, -y0 + 20), text, 255, font=f)
        m = m.crop((0, 0, x1, y1 - y0 + 40)).resize((w, int(Y(v1 - v0))), Image.LANCZOS)
        im.paste(m, (0, int(Y(v0))), m)
        cx, cy, e = 0.042 * w * 300 / x1 * 14, Y((v0 + v1) / 2), Y(v1 - v0) * 0.34       # where it starts: a cross
        for a in range(4):
            c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
            d.polygon([(cx + (u * c - v * s) * e, cy + (u * s + v * c) * e) for u, v in ((0.1, -0.08), (1.0, -0.42), (0.86, 0.0), (1.0, 0.42), (0.1, 0.08))], 235)

    def frieze(v0, v1, n, up=1):
        """Leaves on one running stem, `n` of them, head to tail."""
        a, b = Y(v0), Y(v1)
        mid, amp = (a + b) / 2, (b - a) * 0.2
        d.line([(x, mid + up * amp * math.sin(x / w * math.tau * n / 2)) for x in range(0, w + 8, 8)], 200, max(3, int(0.05 * (b - a))))
        for i in range(n):
            x, s = w * (i + 0.5) / n, up * (1 if i % 2 else -1)
            H, W = (b - a) * 0.42, w / n * 0.42
            for turn, size in ((-52, 0.62), (0, 1.0), (52, 0.62), (-96, 0.4), (96, 0.4)):
                t = math.radians(turn)
                P = []
                for q in range(21):
                    u = q / 20
                    side = math.sin(math.pi * u) ** 0.8 * (0.3 + 0.07 * math.sin(u * 22))
                    P.append((u, side))
                pts = [(u, v) for u, v in P] + [(u, -v) for u, v in reversed(P)]
                pts = [(x + (v * W * math.cos(t) + u * W * math.sin(t)) * size * 1.5, mid + s * (u * H * math.cos(t) - v * W * math.sin(t)) * size * 1.15 - s * amp * 0.4) for u, v in pts]
                d.polygon(pts, 235)
                d.line([pts[0], pts[20]], 120, 2)
            q = 0.055 * (b - a)
            d.ellipse([x - q, mid - q, x + q, mid + q], 255)

    for v, t in ((0.03, 5), (0.05, 3), (0.15, 4), (0.165, 3), (0.27, 4), (0.285, 3), (0.37, 5), (0.76, 4), (0.785, 7), (0.81, 4), (0.93, 6), (0.955, 3)):
        d.line([(0, Y(v)), (w, Y(v))], 230, max(2, int(t * px / 4096 * 1.4)))
    line(MOTTO, 0.062, 0.14)
    frieze(0.175, 0.262, 44)
    line(MAKER, 0.295, 0.358)
    frieze(0.385, 0.45, 56, -1)
    for q in range(3):                                  # the city's arms on its waist: three crosses on a pale, a crown over it
        cx, W, a, b = w * (q + 0.5) / 3, h * 0.085, Y(0.53), Y(0.72)
        shield = [(cx - W, a), (cx + W, a), (cx + W, a + (b - a) * 0.62), (cx + W * 0.6, a + (b - a) * 0.88), (cx, b), (cx - W * 0.6, a + (b - a) * 0.88), (cx - W, a + (b - a) * 0.62)]
        d.polygon(shield, 150)
        d.line([*shield, shield[0]], 235, 6)
        d.rectangle([cx - W * 0.36, a + 6, cx + W * 0.36, b - (b - a) * 0.1], 100)
        for j in range(3):
            cy, e = a + (b - a) * (0.18 + 0.26 * j), W * 0.24
            for s in (-1, 1):
                d.line([(cx - e, cy - s * e), (cx + e, cy + s * e)], 255, 9)
        for j in range(5):
            x = cx + W * (j - 2) * 0.42
            d.polygon([(x - W * 0.2, a - 8), (x, a - h * (0.05 if j % 2 else 0.065)), (x + W * 0.2, a - 8)], 215)
            d.ellipse([x - 5, a - h * 0.07 - 5, x + 5, a - h * 0.07 + 5], 255)
        d.rectangle([cx - W * 1.05, a - 14, cx + W * 1.05, a - 4], 235)
    raised = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6 * px / 4096)), np.float32) / 255
    cast = np.random.default_rng(1668).normal(0, 1, (h // 3 + 1, w // 3 + 1)).astype(np.float32)          # the sand of its mould
    cast = np.asarray(Image.fromarray(cast).resize((w, h), Image.BICUBIC))
    return Image.fromarray((np.clip(raised * 0.8 + 0.1 + cast * 0.012, 0, 1) * 255).astype(np.uint8))


def main() -> None:
    ART.mkdir(parents=True, exist_ok=True)
    skin, marks = helicopter()
    for name, im in {"heli_verf": skin, "heli_sporen": marks, "klok": bell()}.items():
        im.save(ART / f"{name}.png")
        print(f"[munt] {name}: {im.width} x {im.height}")


if __name__ == "__main__":
    main()
