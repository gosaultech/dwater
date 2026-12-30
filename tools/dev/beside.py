# damned_waters/tools/dev/beside.py
"""Purpose: hold a picture of a new street beside the approved one before anybody calls it done. Puts the game's film look on a
draft (or takes an in-game still as it is) and sets it next to the Herengracht's view b, the picture the user judges streets by
("eetcafe het anker"), at the same size; and says how the two differ in the ways that were missed on the Rokin.

  python3 tools/dev/beside.py draft_color.png out.jpg [--with b|a|c] [--still]        --still: it's out of the game, graded already
  python3 tools/dev/beside.py draft_color.png out.jpg --with voorkamer/a              a room: beside the parlour (or bibliotheek/a, gang/a ...)

ELI5: hold the new curtain against the old one, in the same light, before you hang it.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "art"))
import filmlook  # noqa: E402

APPROVED = REPO / "game" / "assets" / "rooms" / "herengracht"
SIZE = (1280, 720)


def look(im: Image.Image) -> dict:
    """What an eye notices first, in numbers: how far apart its darks and lights are, how much of it is one middling grey,
    how much detail the nearest third has, and how strong its colours are."""
    a = np.asarray(im.convert("RGB").resize((640, 360), Image.LANCZOS), np.float32) / 255
    g = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    near = g[240:]
    return {"contrast": round(float(g.std()), 3), "middling grey": round(float(((g > 0.12) & (g < 0.35)).mean()), 2),
            "detail near the lens": round(float(np.abs(np.diff(near, axis=1)).mean() + np.abs(np.diff(near, axis=0)).mean()) * 1000, 1),
            "colour": round(float((a.max(2) - a.min(2)).mean()), 3)}


def pair(new: Image.Image, approved: Image.Image) -> Image.Image:
    out = Image.new("RGB", (SIZE[0], SIZE[1] * 2 + 8), (0, 0, 0))
    for k, im in enumerate((approved, new)):
        out.paste(im.convert("RGB").resize(SIZE, Image.LANCZOS), (0, k * (SIZE[1] + 8)))
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="a new picture under the approved one")
    ap.add_argument("draft")
    ap.add_argument("out")
    ap.add_argument("--with", dest="view", default="b", help="a view of the Herengracht (a, b, c), or any approved place's: room/view")
    ap.add_argument("--still", action="store_true")
    a = ap.parse_args(argv)
    new = Image.open(a.draft).convert("RGB")
    new = new if a.still else filmlook.grade(new)
    folder, view = (APPROVED.parent / a.view.split("/")[0], a.view.split("/")[1]) if "/" in a.view else (APPROVED, a.view)
    old = filmlook.grade(Image.open(folder / f"{view}_color.jpg").convert("RGB"))
    pair(new, old).save(a.out, quality=93)
    n, o = look(new), look(old)
    print(f"{'':22}{'approved':>10}{'this one':>10}")
    for k in n:
        print(f"{k:22}{o[k]:>10}{n[k]:>10}")
    print(f"look at it, don't only read it: {a.out} (the approved one on top)")


if __name__ == "__main__":
    main()
