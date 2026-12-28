# damned_waters/tools/art/vermist.py
# Purpose: the forty-eight sheets on the wall at the police post on the Rokin, everybody somebody was looking for: a name, an age,
# what they had on, a photograph the rain has washed the face off. One picture, eight across and six down (pipeline_out/assets/dutch/vermist.png).
#   python3 tools/art/vermist.py
#
# ELI5: a noticeboard after a storm. You can still read who they were. You can't see them any more.
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "pipeline_out" / "assets" / "dutch" / "vermist.png"
FONTS = REPO / "tools" / "assets" / "fonts"
W, H, COLS, ROWS = 384, 543, 8, 6
HANDS = ["coveredbyyourgrace/CoveredByYourGrace", "nothingyoucoulddo/NothingYouCouldDo", "permanentmarker/PermanentMarker-Regular", "reeniebeanie/ReenieBeanie", "rocksalt/RockSalt-Regular", "sedgwickave/SedgwickAve-Regular"]
WHO = [("SANNE", 9, "gele regenjas"), ("OPA HENK", 88, "is in de war"), ("AYLA", 16, "groene jas"), ("THEO", 4, "blauw regenjasje"), ("MARIEKE", 34, "verpleegkundige"), ("JOOST", 71, "in pyjama"), ("NOOR", 27, "rood haar"), ("DAAN", 12, "voetbalshirt"),
       ("FATIMA", 41, "tas met foto's"), ("KEES", 55, "trambestuurder"), ("LOTTE", 19, "gitaar bij zich"), ("SAMIRA", 30, "zeven maanden zwanger"), ("BRAM", 6, "één laars"), ("JOHANNA", 79, "rollator"), ("YUSUF", 23, "witte koptelefoon"), ("ELS EN PIET", 0, "samen, altijd samen"),
       ("MILAN", 2, "slaapt met een konijn"), ("RUBEN", 38, "ging terug voor de hond"), ("INGRID", 62, "grijze vlecht"), ("OMAR", 45, "kok, witte jas"), ("FLOOR", 14, "beugel, sproeten"), ("TANTE TOOS", 91, "Herengracht"), ("LARS", 29, "tattoo van een vis"), ("ANOUK", 33, "bruidsjurk")]
WHERE = ["laatst gezien: ROKIN", "laatst gezien: metro 52", "laatst gezien: Munt", "wachtte op tram 4", "bij de rondvaartboot", "in de rij voor Centraal", "op het dak", "bij het water"]
NOTES = ["WIJ ZIJN IN NOORD\n— mama", "PAPA\nwij wachten\nop je bij\nCENTRAAL", "Ik ben bij tante Bep.\nKom niet over het water.", "ROOS\nBLIJF WAAR JE BENT\nik kom", "WIE HEEFT HAAR\nGEZIEN?", "Lieve Jan\nde sleutel ligt\nwaar hij altijd ligt", "NIET DE METRO IN\nNIET DE METRO IN", "je jas is hier\nje moeder ook"]


def fit(d, face, words, y, size, ink, widest=W * 0.9):
    """A line in one hand, as big as fits, its ink starting at y. Returns where the next may start."""
    f = ImageFont.truetype(str(FONTS / f"{face}.ttf"), int(size))
    while d.textlength(words, font=f) > widest and size > 14:
        size *= 0.92
        f = f.font_variant(size=int(size))
    a, b, c, e = d.textbbox((0, 0), words, font=f)
    d.text(((W - (c - a)) / 2 - a, y - b), words, font=f, fill=ink)
    return y + (e - b) + 9


def photo(r, w, h):
    """A snapshot, out in the rain till the ink ran: a coat, some hair, and nobody."""
    k = 3
    muted = lambda lo, hi: tuple(int(v * t) for v, t in zip([r.uniform(lo, hi)] * 3, r.choice([(1, 1, 1), (0.9, 1, 0.82), (0.84, 0.94, 1), (1, 0.92, 0.78), (1, 0.84, 0.76), (0.72, 0.86, 1)])))
    im = Image.new("RGB", (w, h), muted(70, 165))
    d = ImageDraw.Draw(im)
    for _ in range(5):
        c = muted(35, 190)
        x, y = r.uniform(-0.2, 0.9) * w, r.uniform(-0.2, 0.8) * h
        d.rectangle([x, y, x + r.uniform(0.1, 0.6) * w, y + r.uniform(0.2, 0.7) * h], fill=c)
    im = im.filter(ImageFilter.GaussianBlur(w * 0.05))
    d = ImageDraw.Draw(im)
    skin = r.choice([(214, 172, 142), (188, 138, 104), (132, 88, 60), (92, 60, 42), (226, 190, 164)])
    hair = r.choice([(40, 28, 22), (22, 18, 18), (120, 84, 46), (178, 140, 84), (150, 150, 146), (132, 52, 24)])
    coat = r.choice([(150, 128, 30), (40, 74, 56), (40, 60, 110), (118, 28, 26), (60, 60, 66), (180, 176, 168), (30, 30, 36)])
    cx, cy, q = w * r.uniform(0.44, 0.56), h * 0.42, w * r.uniform(0.15, 0.19)
    d.ellipse([cx - w * 0.36, h * 0.66, cx + w * 0.36, h * 1.35], fill=coat)
    long_ = r.random() < 0.5
    d.ellipse([cx - q * 1.25, cy - q * 1.55, cx + q * 1.25, cy + q * (1.9 if long_ else 0.4)], fill=hair)
    d.ellipse([cx - q * 0.4, cy + q * 0.8, cx + q * 0.4, cy + q * 1.9], fill=skin)
    d.ellipse([cx - q * 0.95, cy - q * 1.1, cx + q * 0.95, cy + q * 1.25], fill=skin)
    im = im.filter(ImageFilter.GaussianBlur(w * 0.012))
    a = np.asarray(im, np.float32)                          # the wet drags it down, column by column
    out, run = a.copy(), np.zeros(w)
    x = np.arange(w)
    for f, q0 in ((0.021, 0.7), (0.053, 0.4), (0.11, 0.16), (0.37, 0.07)):
        run += np.sin(x * f * r.uniform(0.8, 1.2) + r.uniform(0, 6)) * q0
    run = np.clip((run + 0.9) * h * 0.11, 0, h * 0.42)
    start = h * r.uniform(0.18, 0.34)
    for i in range(w):
        y = np.arange(h)
        src = np.where(y > start, np.maximum(start, y - run[i] * np.clip((y - start) / (h * 0.3), 0, 1)), y).astype(int)
        out[:, i] = a[np.clip(src, 0, h - 1), i]
    wash = np.clip(np.exp(-(((x[None, :] - cx) / (q * 1.5)) ** 2 + ((np.arange(h)[:, None] - cy) / (q * 1.7)) ** 2)) * 1.5, 0, 0.93)[..., None]
    pale = np.array([196, 190, 172], np.float32) + 14 * np.random.default_rng(r.randrange(9999)).normal(size=(1, w, 1))
    out = out * (1 - wash) + pale * wash                    # and takes the middle clean out
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(k * 0.4))
    ImageDraw.Draw(im).rectangle([0, 0, w - 1, h - 1], outline=(214, 210, 198), width=6 if r.random() < 0.5 else 2)
    return im


def sheet(i):
    r = random.Random(4100 + i)
    tone = r.choice([(214, 208, 190), (222, 220, 212), (206, 196, 168), (188, 196, 204), (216, 204, 150), (212, 178, 178)])
    im = Image.new("RGB", (W, H), tone)
    d = ImageDraw.Draw(im)
    ink = r.choice([(18, 18, 24), (20, 30, 90), (120, 14, 12), (16, 16, 16)])
    mine = r.choice(HANDS)
    if i % 6 == 5:                                          # a note, not a poster
        y, size = H * r.uniform(0.12, 0.26), r.uniform(52, 66)
        for words in NOTES[(i // 6) % len(NOTES)].split("\n"):
            y = fit(d, mine, words, y, size, ink) + 8
    else:
        name, age, what = WHO[i % len(WHO)]
        y = fit(d, r.choice((HANDS[2], HANDS[0], mine)), r.choice(["VERMIST", "VERMIST", "VERMIST", "GEZOCHT", "WIE HEEFT GEZIEN"]), 20, 78, (130, 12, 10) if r.random() < 0.5 else ink)
        w, h = int(W * r.uniform(0.52, 0.7)), int(H * r.uniform(0.36, 0.41))
        ph = photo(r, w, h).rotate(r.uniform(-3, 3), expand=True, fillcolor=tone, resample=Image.BICUBIC)
        im.paste(ph, ((W - ph.width) // 2, int(y)))
        y += ph.height + 6
        y = fit(d, mine, f"{name}, {age}" if age else name, y, 52, ink)
        y = fit(d, mine, what, y, 32, ink)
        y = fit(d, mine, r.choice(WHERE), y, 28, ink)
        if y < H - 40:
            fit(d, mine, r.choice(["BEL MIJ. BEL MIJ.", "wij wachten bij Centraal", "ze heet haar naam graag", "hij luistert naar fluiten", "alsjeblieft"]), y, 28, ink)
    a = np.asarray(im, np.float32)
    g = np.random.default_rng(700 + i)
    streak = np.zeros((H, W))
    for _ in range(r.randint(8, 16)):                       # rain: runs down the page, the ink going with them
        x, wd, top = g.uniform(0, W), g.uniform(3, 16), g.uniform(0, H * 0.6)
        streak += np.exp(-((np.arange(W) - x) / wd) ** 2)[None, :] * np.clip((np.arange(H)[:, None] - top) / 60, 0, 1) * g.uniform(0.15, 0.6)
    streak = np.clip(streak, 0, 0.75)[..., None]
    soft = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32)
    drag = np.asarray(im.transform(im.size, Image.AFFINE, (1, 0, 0, 0, 1, -7), fillcolor=tone).filter(ImageFilter.GaussianBlur(2)), np.float32)
    a = a * (1 - streak) + (soft * 0.5 + drag * 0.5) * streak
    damp = np.clip((np.arange(H)[:, None, None] - H * g.uniform(0.55, 0.9)) / 90, 0, 1) * 0.3
    a *= 1 - damp * np.array([0.8, 0.9, 1.1])
    a *= 0.94 + 0.06 * g.normal(size=(H, W, 1)).clip(-1, 1)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    for _ in range(r.randint(1, 3)):                        # tape
        x, y = r.choice((0, W - 90)), r.choice((0, H - 26))
        d.rectangle([x, y, x + 90, y + 24], fill=(150, 120, 70, 110))
    return im


def main():
    A = Image.new("RGB", (W * COLS, H * ROWS))
    for i in range(COLS * ROWS):
        A.paste(sheet(i), ((i % COLS) * W, (i // COLS) * H))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    A.save(OUT)
    print("[art]", OUT, A.size)


if __name__ == "__main__":
    main()
