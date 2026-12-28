# damned_waters/tools/art/muur.py
# Purpose: an advertisement painted on a blind end wall above the Rokin a hundred years ago and never painted out: a coffee house
# that doesn't exist, its pot, its steam, its lettering, as paint only (transparent where the brick shows; the wall itself wears it away).
#   python3 tools/art/muur.py        -> pipeline_out/assets/dutch/muur_koffie.png
#
# ELI5: the ghost of a poster. The wall kept it because nobody ever paid to have it taken off.
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "pipeline_out" / "assets" / "dutch" / "muur_koffie.png"
FONTS = REPO / "tools" / "assets" / "fonts"
W, H = 1536, 2048                       # 9.2 m by 12.3
CREAM, OCHRE, RED, NAVY = (222, 208, 172, 255), (196, 140, 52, 255), (150, 36, 24, 255), (24, 34, 54, 255)


def font(name, size):
    p = {"limelight": FONTS / "limelight" / "Limelight-Regular.ttf", "yellowtail": FONTS / "yellowtail" / "Yellowtail-Regular.ttf", "bebas": FONTS / "bebasneue" / "BebasNeue-Regular.ttf"}[name]
    return ImageFont.truetype(str(p), size)


def fitted(d, words, name, wide, y, fill, shade=None):
    f = font(name, 100)
    f = font(name, int(100 * wide / d.textlength(words, font=f)))
    a, b, c, e = d.textbbox((0, 0), words, font=f)
    x = (W - (c - a)) / 2 - a
    if shade:
        for k in range(14, 0, -1):
            d.text((x + k, y - b + k), words, font=f, fill=shade)
    d.text((x, y - b), words, font=f, fill=fill)
    return y + (e - b)


def main():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([70, 70, W - 70, H - 70], fill=NAVY)
    d.rectangle([100, 100, W - 100, H - 100], outline=OCHRE, width=12)
    y = fitted(d, "DE GULDEN BOCHT", "limelight", W - 330, 190, CREAM, RED)
    y = fitted(d, "Koffie & Thee", "yellowtail", W - 480, y + 60, OCHRE)
    cx, cy = W // 2, 1190                                    # the pot: a tall enamel one, its spout to the left
    d.polygon([(cx - 190, cy + 330), (cx + 190, cy + 330), (cx + 130, cy - 170), (cx - 130, cy - 170)], fill=RED)
    d.ellipse([cx - 190, cy + 290, cx + 190, cy + 372], fill=RED)
    d.ellipse([cx - 130, cy - 200, cx + 130, cy - 140], fill=CREAM)
    d.pieslice([cx - 118, cy - 262, cx + 118, cy - 96], 180, 360, fill=RED)
    d.ellipse([cx - 22, cy - 300, cx + 22, cy - 256], fill=OCHRE)
    d.polygon([(cx - 158, cy + 150), (cx - 176, cy + 40), (cx - 330, cy - 130), (cx - 372, cy - 118), (cx - 350, cy - 84), (cx - 250, cy + 120)], fill=RED)
    d.arc([cx + 90, cy - 120, cx + 330, cy + 210], 265, 95, fill=RED, width=44)
    d.line([(cx - 60, cy - 130), (cx - 96, cy + 290)], fill=CREAM, width=16)
    for k in range(3):                                       # its steam
        P = [(cx - 380 - 30 * k + 46 * math.sin(t / 5.5 + k), cy - 170 - t * 9) for t in range(0, 34 + 6 * k)]
        d.line(P, fill=CREAM, width=15 - 3 * k, joint="curve")
    y = fitted(d, "SINDS 1887", "bebas", 520, 1640, CREAM)
    fitted(d, "OOK OP ZONDAG", "bebas", 760, y + 50, OCHRE)
    r = random.Random(3)                                     # the sign painter's hand: nothing quite straight
    im = im.transform(im.size, Image.MESH, [((x, y, x + 256, y + 256), sum(((x + a + r.uniform(-1.5, 1.5), y + b + r.uniform(-1.5, 1.5)) for a, b in ((0, 0), (0, 256), (256, 256), (256, 0))), ())) for x in range(0, W, 256) for y in range(0, H, 256)], Image.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(1.0))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.save(OUT)
    print("[art]", OUT, im.size)


if __name__ == "__main__":
    main()
