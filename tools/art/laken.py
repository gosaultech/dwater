# damned_waters/tools/art/laken.py
"""Purpose: what people painted on their bed sheets and hung out of the window ("sheets" of a house front,
tools/blender/gevel.py): big letters, a wide brush, no time, and the rain at it since.

  python3 tools/art/laken.py            paints every sheet the rooms ask for (and SAMPLES)

ELI5: the words as the family wrote them, before the cloth gets wet.
"""
from __future__ import annotations

import json
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
ART = REPO / "pipeline_out" / "assets" / "dutch"
ROOMS = Path(os.environ.get("DW_ROOMS") or REPO / "game" / "data" / "rooms")
SAMPLES = ["HELP|4 PERS.", "3 KINDEREN|HIER", "WATER?"] + [f"EVACUATIE|{a}|{to}" for a in "^<>" for to in ("CENTRAAL", "DAM", "NOORD")]


def path_of(text: str) -> Path:
    """The same name gevel.py looks for."""
    return ART / f"laken_{sum(ord(c) * (i + 7) for i, c in enumerate(text))}.png"


def paint(text: str) -> Image.Image:
    im, r = Image.new("L", (1024, 730), 0), random.Random(text)
    d = ImageDraw.Draw(im)
    rows = text.split("|")
    for j, line in enumerate(rows):
        if line in ("^", "<", ">"):     # an arrow, in three sweeps of the arm
            cx, cy, k = 512, 60 + (j + 0.45) * 600 / len(rows), 300 / len(rows)
            turn = {"^": lambda x, y: (x, y), "<": lambda x, y: (y * 1.9, -x), ">": lambda x, y: (-y * 1.9, x)}[line]
            for sweep in (((0, 1.0), (0, -0.9)), ((-0.62, -0.25), (0, -0.95)), ((0.62, -0.25), (0, -0.95))):
                pts = [turn(x * k + r.uniform(-7, 7), y * k + r.uniform(-7, 7)) for x, y in sweep]
                d.line([(cx + x, cy + y) for x, y in pts], 255, 46)
            continue
        size = int(560 / len(rows))
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", size)
        while d.textlength(line, font) + 3 * len(line) > 930:
            size -= 6
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", size)
        x, y = 512 - d.textlength(line, font) / 2, 60 + j * 600 / len(rows)
        for ch in line:
            d.text((x + r.uniform(-6, 6), y + r.uniform(-14, 14)), ch, 255, font)
            if ch.strip():
                for _ in range(2):      # where the brush was too full
                    q = x + r.uniform(0.2, 0.8) * d.textlength(ch, font)
                    d.line([(q, y + size * 0.75), (q + r.uniform(-3, 3), y + size * r.uniform(0.95, 1.7))], 150, r.randint(3, 9))
            x += d.textlength(ch, font) + 3
    return im


def asked() -> set[str]:
    out = set(SAMPLES)
    for f in sorted(ROOMS.glob("*.json")):
        room = json.loads(f.read_text(encoding="utf-8"))
        for h in room.get("outdoor", {}).get("facades", []):
            if isinstance(h.get("fine"), dict):
                out |= {s["text"] for s in h["fine"].get("sheets", ())}
        for p in room.get("props", []):              # the army's signs, both faces (hero_props.evac_board)
            if p["type"] == "munttoren":              # (what hangs from its balcony)
                out |= {q["text"] for q in p.get("sheets", ())}
            if p["type"] == "paleis_dam" and p.get("sheet"):   # (over the palace's balcony)
                out.add(p["sheet"])
            if p["type"] == "evac_board":
                out |= {f"EVACUATIE|{a}|{p.get('to', 'CENTRAAL')}" for a in {"up": "^", "left": "<>", "right": "<>"}[p.get("arrow", "up")]}
    return out


if __name__ == "__main__":
    ART.mkdir(parents=True, exist_ok=True)
    for t in sorted(asked()):
        paint(t).save(path_of(t))
        print("[laken]", path_of(t).name, t)
