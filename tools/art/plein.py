# damned_waters/tools/art/plein.py
"""Purpose: the lettering and the pictures of Rembrandtplein: the police's word for the car in the hole, and what is
showing on the great screen over the club (tools/blender/square.py and scherm.py put them up).

  python3 tools/art/plein.py            paints them into pipeline_out/assets/dutch

The screen's picture is taken first, from our own tulips: blender -b --factory-startup -P tools/blender/beeld.py

ELI5: the sign painter of one square.
"""
from __future__ import annotations

import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
ART = REPO / "pipeline_out" / "assets" / "dutch"
DEJAVU = ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/")


def dejavu(name: str, size: float) -> ImageFont.FreeTypeFont:
    for d in DEJAVU:
        if (Path(d) / name).exists():
            return ImageFont.truetype(str(Path(d) / name), int(size))
    raise FileNotFoundError(name)


def police() -> Image.Image:
    """POLITIE, slanted, white on black: a mask 1.2 m by 0.24."""
    im = Image.new("L", (1200, 240), 0)
    f = dejavu("DejaVuSans-Bold.ttf", 214)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = d.textbbox((0, 0), "POLITIE", font=f)
    d.text(((1200 - x1 + x0) / 2 - x0, (240 - y1 + y0) / 2 - y0), "POLITIE", 255, font=f)
    return im.transform(im.size, Image.AFFINE, (1, 0.2, -24, 0, 1, 0), Image.BICUBIC)


# ── The great screen ──────────────────────────────────────────────────────────────
CABINET = 81                               # lamps to a side of one of its cabinets (96 cm)
NEWS = "NOODBERICHT   \u2022   EVACUATIE CENTRUM   \u2022   TRAM 4 NAAR CENTRAAL   \u2022   E\u00c9N TAS PER PERSOON   \u2022   "


def bebas(size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(REPO / "tools" / "assets" / "fonts" / "bebasneue" / "BebasNeue-Regular.ttf"), int(size))


def screen(picture: Image.Image, up: int = 2) -> Image.Image:
    """What it was showing when they left: the city's own advert, half said, a warning running under it; and what the
    water has done to it since: cabinets dead, one stuck on another part of the picture, a column of one colour, rows slipped."""
    r = random.Random(4)
    w, h = picture.size
    im = ImageEnhance.Contrast(ImageEnhance.Color(picture.convert("RGB")).enhance(1.55)).enhance(1.12)          # (a screen is never shy)
    d = ImageDraw.Draw(im)
    bar = int(h * 0.15)
    big, small = bebas(h * 0.36), bebas(h * 0.115)
    x, y = int(w * 0.045), int(h * 0.12)
    shade = Image.new("L", im.size, 0)
    ImageDraw.Draw(shade).text((x + 5, y + 7), "TOT ZIENS", 200, font=big)
    ImageDraw.Draw(shade).text((x + 9, y + int(h * 0.36) + 4), "IN AMSTERDAM", 200, font=small)
    im.paste((2, 8, 30), (0, 0), shade.filter(ImageFilter.GaussianBlur(9)))
    d = ImageDraw.Draw(im)
    d.text((x, y), "TOT ZIENS", (255, 255, 255), font=big)
    d.text((x + 5, y + int(h * 0.36)), "IN AMSTERDAM", (255, 255, 255), font=small)
    d.rectangle([0, h - bar, w, h], fill=(16, 4, 2))
    f, t = bebas(bar * 0.86), -int(w * 0.09)
    while t < w:
        d.text((t, h - bar + bar * 0.05), NEWS, (255, 176, 14), font=f)
        t += int(d.textlength(NEWS, font=f))
    a = np.asarray(im, np.float32) / 255
    nx, ny = w // CABINET + 1, h // CABINET + 1
    out = a.copy()
    cell = lambda i, j: (slice(j * CABINET, min(h, (j + 1) * CABINET)), slice(i * CABINET, min(w, (i + 1) * CABINET)))
    for i, j in ((13, 1), (14, 1), (14, 2), (16, 4), (6, 5), (9, 0), (1, 6)):                  # dead
        if i < nx and j < ny:
            out[cell(i, j)] *= 0.015
    for (i, j), (u, v) in (((11, 3), (4, 2)), ((12, 3), (5, 2))):               # stuck on something else
        s, q = out[cell(i, j)].shape, a[cell(u, v)]
        out[cell(i, j)] = q[:s[0], :s[1]] * 0.9
    k = 15 * CABINET + 30                                                                 # one column of one colour
    out[: h - bar, k:k + 7] = (0.1, 1.0, 0.35)
    out[: h - bar, k + 7:k + 9] = 0.0
    for _ in range(5):                                                                    # rows slipped sideways
        y0, n, by = r.randrange(0, h - bar - 20), r.randrange(4, 15), r.randrange(-60, 60)
        out[y0:y0 + n] = np.roll(out[y0:y0 + n], by, 1)
    lamps = np.random.default_rng(6)
    out *= (0.93 + 0.14 * lamps.random((h, w, 1))).astype(np.float32)
    out[lamps.random((h, w)) > 0.9992] = 0.0
    i, j = np.mgrid[0:h, 0:w]
    lit = 0.94 + 0.1 * (((i // CABINET) * 7 + (j // CABINET) * 13) % 5) / 4                # (no two cabinets quite the same)
    im = Image.fromarray((np.clip(out * lit[..., None], 0, 1) * 255).astype(np.uint8))
    return im.resize((w * up, h * up), Image.NEAREST)


def main() -> None:
    ART.mkdir(parents=True, exist_ok=True)
    todo = {"politie": police()}
    shot = ART / "scherm_beeld.png"
    if shot.exists():
        todo["scherm"] = screen(Image.open(shot))
    else:
        print("[plein] no scherm: take its picture first (blender -b --factory-startup -P tools/blender/beeld.py)")
    for name, im in todo.items():
        im.save(ART / f"{name}.png")
        print(f"[plein] {name}: {im.width} x {im.height}")


if __name__ == "__main__":
    main()
