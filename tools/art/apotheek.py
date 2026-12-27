# damned_waters/tools/art/apotheek.py
"""Purpose: the lettering in Apotheek de Zwarte Kat (tools/blender/apotheek.py): the enamel labels on its drawers, the
cartouches on its porcelain jars, the packets on its shelves. One sheet each, cut up by the builder.

  python3 tools/art/apotheek.py            paints the sheets into pipeline_out/assets/dutch

ELI5: a chemist's assistant with a fine brush and a Latin dictionary.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from zilvermaan import ART, font  # noqa: E402

COLS, ROWS = 6, 6                             # labels a sheet
NAMES = ["RAD. RHEI", "HERB. MENTHAE", "FLOR. TILIAE", "SEM. LINI", "CORT. CHINAE", "PULV. IPECAC.", "FOL. SENNAE", "RAD. VALERIAN.", "GUMMI ARAB.", "FLOR. SAMBUCI", "SAL AMARUM", "CAMPHORA",
         "TINCT. OPII", "OL. RICINI", "SULF. PRAEC.", "BACC. JUNIP.", "RAD. LIQUIRIT.", "FLOR. CHAMOM.", "CARBO LIGNI", "HERB. THYMI", "CRETA ALBA", "ALUMEN", "RES. BENZOES", "SEM. ANISI",
         "FOL. DIGITALIS", "CORT. QUERCUS", "MYRRHA", "BORAX", "RAD. ALTHAEAE", "FLOR. ARNICAE", "ACID. BORIC.", "HERB. ABSINTH.", "SEM. STRYCHNI", "TALCUM", "RAD. ZINGIB.", "KAL. IODAT."]
POISON = {"TINCT. OPII", "FOL. DIGITALIS", "SEM. STRYCHNI"}      # (these get the red label the law asks for)


def drawers(w: int = 300, h: int = 150) -> Image.Image:
    """White enamel plates with a black line round them, a few chipped to the iron."""
    r = random.Random(4)
    im = Image.new("RGB", (w * COLS, h * ROWS), (14, 13, 12))
    d = ImageDraw.Draw(im)
    for i, name in enumerate(NAMES):
        x, y = i % COLS * w, i // COLS * h
        red = name in POISON
        d.rounded_rectangle([x + 6, y + 6, x + w - 6, y + h - 6], 26, fill=(150, 20, 16) if red else (226, 220, 204))
        ink = (236, 226, 206) if red else (18, 18, 20)
        d.rounded_rectangle([x + 14, y + 14, x + w - 14, y + h - 14], 20, outline=ink, width=3)
        size = 40
        while d.textlength(name, font=font("DejaVuSerif-Bold.ttf", size)) > w - 48:
            size -= 1
        d.text((x + w / 2, y + h / 2), name, ink, font("DejaVuSerif-Bold.ttf", size), anchor="mm")
        for _ in range(r.choice((0, 0, 1, 2))):
            a, b, q = x + r.choice((14, w - 14)) + r.uniform(-8, 8), y + r.choice((14, h - 14)) + r.uniform(-6, 6), r.uniform(5, 15)
            d.polygon([(a + q * r.uniform(0.6, 1.2) * math.cos(k), b + q * r.uniform(0.6, 1.2) * math.sin(k)) for k in [2 * math.pi * j / 9 for j in range(9)]], fill=(34, 22, 16))
    return im


def jars(w: int = 300, h: int = 200) -> tuple[Image.Image, Image.Image]:
    """What's painted on the porcelain: Delft blue, a cartouche with a crown of leaves, the name in it. The colour, and
    where there is any."""
    im, on = Image.new("RGB", (w * COLS, h * ROWS), (22, 44, 104)), Image.new("L", (w * COLS, h * ROWS), 0)
    d = ImageDraw.Draw(on)
    for i, name in enumerate(NAMES):
        x, y = i % COLS * w, i // COLS * h
        cx, cy = x + w / 2, y + h * 0.54
        for k in range(26):                                  # leaves round it
            a = 2 * math.pi * k / 26
            ex, ey = cx + math.cos(a) * w * 0.425, cy + math.sin(a) * h * 0.33
            t = a + math.pi / 2 + 0.5
            P = [(ex, ey), (ex + 13 * math.cos(t) + 6 * math.cos(t + 1.57), ey + 13 * math.sin(t) + 6 * math.sin(t + 1.57)), (ex + 25 * math.cos(t), ey + 25 * math.sin(t)), (ex + 13 * math.cos(t) - 6 * math.cos(t + 1.57), ey + 13 * math.sin(t) - 6 * math.sin(t + 1.57))]
            d.polygon(P, fill=150 + 60 * (k % 2))
        d.ellipse([cx - w * 0.4, cy - h * 0.29, cx + w * 0.4, cy + h * 0.29], outline=235, width=6)
        for k in range(-2, 3):                               # a tulip or two on top
            q = math.radians(-90 + 20 * k)
            d.line([(cx, cy - h * 0.28), (cx + math.cos(q) * 34, cy - h * 0.28 + math.sin(q) * 34)], 220, 3)
            d.ellipse([cx + math.cos(q) * 34 - 5, cy - h * 0.28 + math.sin(q) * 34 - 6, cx + math.cos(q) * 34 + 5, cy - h * 0.28 + math.sin(q) * 34 + 4], fill=230)
        size = 36
        while d.textlength(name, font=font("DejaVuSerif-Bold.ttf", size)) > w * 0.7:
            size -= 1
        d.text((cx, cy), name, 255, font("DejaVuSerif-Bold.ttf", size), anchor="mm")
    n = np.random.default_rng(2).normal(0, 1, (on.height // 5, on.width // 5))
    wash = np.asarray(Image.fromarray(((n - n.min()) / np.ptp(n) * 255).astype(np.uint8)).resize(on.size, Image.BICUBIC), np.float32) / 255
    a = np.asarray(on.filter(ImageFilter.GaussianBlur(0.7)), np.float32) * (0.62 + 0.55 * wash)       # (a brush, not a printer)
    return im, Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


MADE_UP = ["PIJNSTIL", "NEUSVRIJ", "HOESTGOED", "MAAGRUST", "SLAAPWEL", "KEELZACHT", "HUIDHEEL", "KOORTSAF", "OOGHELDER", "VITA-MIN", "WONDSCHOON", "LUCHTIG"]


def packets(w: int = 260, h: int = 150) -> Image.Image:
    """Twelve sorts of packet, none of them anybody's."""
    r = random.Random(8)
    im = Image.new("RGB", (w * 4, h * 3))
    inks = [(18, 92, 148), (176, 34, 40), (30, 120, 84), (214, 120, 24), (92, 52, 130), (20, 130, 140)]
    for i, name in enumerate(MADE_UP):
        c, k, one = inks[i % 6], i % 3, Image.new("RGB", (w, h), (240, 240, 236))      # (each on its own card: no ink on the neighbours)
        d = ImageDraw.Draw(one)
        if k == 0:
            d.rectangle([0, h * 0.62, w, h], fill=c)
        elif k == 1:
            d.polygon([(0, 0), (w * 0.36, 0), (w * 0.2, h), (0, h)], fill=c)
        else:
            d.ellipse([w * 0.6, h * 0.5, w * 1.15, h * 1.5], fill=c)
        size, x, y = 38, w * (0.64 if k == 1 else 0.48), h * (0.36 if k < 2 else 0.24)
        while d.textlength(name, font=font("DejaVuSans-Bold.ttf", size)) > w * (0.6 if k == 1 else 0.84):
            size -= 1
        d.text((x, y), name, tuple(v // 2 for v in c), font("DejaVuSans-Bold.ttf", size), anchor="mm")
        d.text((x, y + h * 0.19), r.choice(("20 tabletten", "500 mg", "30 stuks", "150 ml", "met munt")), (70, 70, 74), font("DejaVuSans.ttf", 15), anchor="mm")
        d.rectangle([0, 0, w - 1, h - 1], outline=(150, 150, 146), width=2)
        im.paste(one, (i % 4 * w, i // 4 * h))
    return im


def paint() -> list[str]:
    ART.mkdir(parents=True, exist_ok=True)
    blue, on = jars()
    out = {"zk_laden": drawers(), "zk_potten": blue, "zk_potten_a": on, "zk_doosjes": packets()}
    for k, im in out.items():
        im.save(ART / f"{k}.png")
        print(f"[apotheek] {k}.png {im.size}")
    return list(out)


if __name__ == "__main__":
    paint()
