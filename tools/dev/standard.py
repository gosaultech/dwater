# damned_waters/tools/dev/standard.py
"""Purpose: does a place meet the standard (docs/room_standard.md)? Measures its plan and its pictures against the rooms and streets the user
approved: where the lens stands and looks, what is close to it, what lights it, whether warm meets cold, whether the water was there.

  python3 tools/dev/standard.py politiepost                  a place in the game
  python3 tools/dev/standard.py hotel_lobby --drafts         one being made (pipeline_out/drafts: draft.sh); its plan alone if nothing is drawn yet
  python3 tools/dev/standard.py --all [--board out.jpg]      every place: which are there, which aren't; and one picture of each

Every gate is one that ALL the approved places pass, so failing one means the picture is unlike all of them. Passing is not approval: the numbers
catch what is wrong, only an eye beside an approved picture (beside.py) sees what is good, and only the user approves.

ELI5: the height bar at the fairground. Under it you don't ride; over it you still have to like the ride.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "tools" / "art"), str(Path(__file__).resolve().parent)]
import beside  # noqa: E402
import filmlook  # noqa: E402

ROOMS, PLATES, DRAFTS = REPO / "game/data/rooms", REPO / "game/assets/rooms", REPO / "pipeline_out/drafts"
# What the user has approved, or said to keep and go on from: the yardstick. A place joins when they approve it.
APPROVED = ["voorkamer", "gang", "bibliotheek", "souterrain", "kelder", "waterpoort", "herengracht", "thorbeckeplein", "rembrandtplein", "rokin_noord", "rokin_zuid", "hotel_lobby",
            "reguliersbreestraat", "bioscoop", "apotheek", "muntplein", "bloemenmarkt", "bloemenkraam",
            "stationsplein", "centraal_hal", "metro_centraal", "station_noord",
            "dam", "damrak_zuid", "damrak_noord", "beurs_zaal", "rondvaartboot",
            "warenhuis", "beveiliging", "kalverstraat", "kalverstraat_noord", "kalversteeg",
            "juwelier", "wapenhandel", "drogist", "souvenirwinkel", "magazijn", "wisselkantoor"]
OUTDOORS = {"herengracht", "thorbeckeplein", "rembrandtplein", "rokin_noord", "rokin_zuid", "muntplein", "reguliersbreestraat", "bloemenmarkt", "kalverstraat",
            "kalverstraat_noord", "kalversteeg", "dam", "damrak_noord", "damrak_zuid", "stationsplein"}


@dataclass
class Gate:
    say: str                 # what it asks, in a few words
    ok: bool
    got: str
    want: str


def tilt(shot: dict) -> float:
    """Degrees the lens looks down (less than 0: up)."""
    p, q = shot["pos"], shot["look_at"]
    return math.degrees(math.atan2(p[1] - q[1], math.hypot(q[0] - p[0], q[2] - p[2])))


def plan(spec: dict, outdoors: bool) -> list[Gate]:
    """What can be told from the room's file, before anything is drawn."""
    shots = spec["shots"]
    high, down = [s["pos"][1] for s in shots], [tilt(s) for s in shots]
    lamps = [q for q in spec["lights"] if q.get("blender_power", 0) > 0]
    main = max(lamps, key=lambda q: q["blender_power"], default={"kind": "none", "blender_power": 0})
    hard = main["kind"] == "spot" and main.get("radius", 9) <= 0.12
    soft = sum(q["blender_power"] for q in lamps if q["kind"] == "area")
    top, most = (2.3, 5.0) if outdoors else (2.45, 14.0)
    # (one view of a place may stand high and look down, if that is its picture: the approved squares have one each)
    rest_high, rest_down = max(sorted(high)[:-1] or high), max(sorted(down)[:-1] or down)
    told = sum(i["kind"] == "examine" for i in spec["interactables"])
    return [
        Gate("the lens at eye height", float(np.median(high)) <= top and rest_high <= 3.6, f"{np.median(high):.1f} m, highest {max(high):.1f}", f"middle under {top}, none over 3.6 (but one, on purpose)"),
        Gate("looking across, not down", float(np.median(down)) <= most and rest_down <= 20, f"{np.median(down):.0f} deg, steepest {max(down):.0f}", f"middle under {most:.0f}, none over 20 (but one)"),
        Gate("one hard main light", hard, f"{main['kind']}, radius {main.get('radius')}", "a spot, radius 0.12 or less"),
        Gate("soft light only fills", soft <= 0.45 * main["blender_power"], f"{soft:.0f} W against {main['blender_power']:.0f}", "under 0.45 of the main one"),
        Gate("the water was here", bool(spec.get("flood")), str(spec.get("flood")), "\"flood\" set, and the line on the walls"),
        Gate("framed by hand", all(s.get("zoom") == 1.0 for s in shots), f"{sum(s.get('zoom') == 1.0 for s in shots)} of {len(shots)}", "\"zoom\": 1.0 on every shot"),
        Gate("something to read in it", told >= 1, f"{told} to look at", "1 or more, and one says who was here"),
    ]


def picture(im: Image.Image, depth: np.ndarray | None, outdoors: bool) -> dict:
    """One view, the film look on: what is near the lens, how much of its light is warm and how much cold, and the usual numbers."""
    a = np.asarray(im.convert("RGB").resize((640, 360), Image.LANCZOS), np.float32) / 255
    g = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    warmth, lit = a[..., 0] - a[..., 2], g > 0.06
    m = beside.look(im)
    m["warm"], m["cold"] = (float((warmth[lit] > 0.06).mean()), float((warmth[lit] < -0.015).mean())) if lit.any() else (0.0, 0.0)
    if depth is not None:
        near = depth < (6.0 if outdoors else 3.0)
        w = near.shape[1] // 8
        m["near"], m["cut"] = float(near.mean()), float(np.concatenate([near[:, :w], near[:, -w:]], 1).mean())
    return m


def pictures(views: dict[str, dict], outdoors: bool) -> list[Gate]:
    """The gates on what was drawn. `views`: picture() of each shot."""
    def worst(key, least, share=0.0):
        """The views under `least`; a street may have a share of them."""
        bad = sorted(k for k, m in views.items() if m.get(key) is not None and m[key] < least)
        return bad, len(bad) <= share * len(views)

    out = []
    if all("near" in m for m in views.values()):
        reach, least, few = ("6 m", 0.04, 0.0) if outdoors else ("3 m", 0.09, 0.0)
        bad, ok = worst("near", least, few)
        out.append(Gate(f"something within {reach} of the lens", ok, f"middle {np.median([m['near'] for m in views.values()]):.0%}" + (f", too little in {','.join(bad)}" if bad else ""), f"{least:.0%} of each picture"))
        bad, ok = worst("cut", 0.03 if outdoors else 0.12, few)
        out.append(Gate("and something cut by the frame", ok, f"middle {np.median([m['cut'] for m in views.values()]):.0%}" + (f", nothing in {','.join(bad)}" if bad else ""), "at its left or right edge"))
    both = {k: min(m["warm"], m["cold"]) for k, m in views.items()}
    out.append(Gate("warm meets cold", float(np.median(list(both.values()))) >= 0.03, f"middle {np.median(list(both.values())):.0%}", "3% of what's lit, both ways (approved rooms: 14%)"))
    grey = float(np.median([m["middling grey"] for m in views.values()]))
    out.append(Gate("not one middling grey", grey <= 0.55, f"{grey:.0%}", "55% at most (the Anker: 31%)"))
    flat = float(np.median([m["contrast"] for m in views.values()]))
    out.append(Gate("darks and lights apart", flat >= 0.12, f"{flat:.2f}", "0.12 or more"))
    return out


def plate(folder: Path, shot: str) -> Path | None:
    return next((p for e in ("jpg", "png") if (p := folder / f"{shot}_color.{e}").exists()), None)


def depths(folder: Path, shot: str, reach: float) -> np.ndarray | None:
    p, raw = folder / f"{shot}_depth.png", folder / f"{shot}_depth16.png"
    if not p.exists():
        if not raw.exists():
            return None
        return np.asarray(Image.open(raw).resize((320, 180), Image.NEAREST), np.float32) / 65535 * reach      # (a draft: not packed yet)
    d = np.asarray(Image.open(p).convert("RGB").resize((320, 180), Image.NEAREST), np.float32)
    return (d[..., 0] * 256 + d[..., 1]) / 65535 * reach


def measure(room: str, drafts: bool = False) -> tuple[list[Gate], dict]:
    spec = json.loads(((DRAFTS / "specs" if drafts else ROOMS) / f"{room}.json").read_text())
    folder, outdoors = (DRAFTS if drafts else PLATES) / room, room in OUTDOORS
    views = {}
    for s in spec["shots"]:
        if (p := plate(folder, s["id"])) is not None:
            views[s["id"]] = picture(filmlook.grade(Image.open(p).convert("RGB").resize((1024, 576), Image.LANCZOS)), depths(folder, s["id"], spec.get("reach", 30.0)), outdoors)
    return plan(spec, outdoors) + (pictures(views, outdoors) if views else []), views


def board(rooms: list[str], met: dict[str, bool], out: Path, cols: int = 6, w: int = 400) -> None:
    """One picture of each place, those that are there first."""
    h, bar = w * 9 // 16, 22
    order = sorted(rooms, key=lambda r: (not met[r], r in OUTDOORS, r))
    im = Image.new("RGB", (cols * w, math.ceil(len(order) / cols) * (h + bar)), (12, 12, 14))
    pen = ImageDraw.Draw(im)
    for i, r in enumerate(order):
        spec = json.loads((ROOMS / f"{r}.json").read_text())
        x, y = i % cols * w, i // cols * (h + bar)
        if (p := plate(PLATES / r, spec["shots"][0]["id"])) is not None:
            im.paste(Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS), (x, y + bar))
        pen.text((x + 6, y + 6), f"{'MEETS IT' if met[r] else 'TO DO'}   {spec['display_name']} ({r})", fill=(130, 220, 130) if met[r] else (240, 150, 110))
    im.save(out, quality=88)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="does a place meet the standard?")
    ap.add_argument("room", nargs="*")
    ap.add_argument("--drafts", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--board", type=Path)
    a = ap.parse_args(argv)
    rooms = sorted(p.stem for p in ROOMS.glob("*.json")) if a.all else a.room
    if not rooms:
        ap.error("a room, or --all")
    met = {}
    with ProcessPoolExecutor(min(4, len(rooms))) as pool:
        found = list(pool.map(measure, rooms, [a.drafts] * len(rooms)))
    for r, (gates, views) in zip(rooms, found):
        bad = [g for g in gates if not g.ok]
        met[r] = not bad
        if a.all:
            print(f"{'meets it' if met[r] else 'TO DO   '}  {r:20s} {len(views):2d} views  " + ("approved" if r in APPROVED else "; ".join(g.say for g in bad)))
            continue
        print(f"{r}: {len(views)} pictures" + ("" if views else " (its plan alone: nothing drawn yet)"))
        for g in gates:
            print(f"  {'ok  ' if g.ok else 'FAIL'}  {g.say:38s} {g.got:44s} want: {g.want}")
        print("  passes every gate: now look at it, full size, beside an approved one (beside.py)" if met[r] else f"  {len(bad)} to put right")
    if a.all:
        print(f"{sum(met.values())} of {len(met)} meet the standard")
    if a.board:
        board(rooms, met, a.board)
    return 0 if all(met.values()) or a.all else 1


if __name__ == "__main__":
    sys.exit(main())
