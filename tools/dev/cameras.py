# damned_waters/tools/dev/cameras.py
"""Purpose: check the cameras of a street laid out by hand, on paper: does each one have him at every spot of its zone, how big is he
there, and how far off is the lens? Prints a map (small letter: that camera has him; CAPITAL: it has lost him; ?: no camera; #: he can't stand there).

  python3 tools/dev/cameras.py rokin_noord from_rokin_zuid                 the room's generator, and the door he comes in by
  python3 tools/dev/cameras.py rokin_noord from_rokin_zuid --nudge d,e     the smallest change to those cameras that finds him everywhere

Compose a camera by eye first, with something close to the lens, and use this to CHECK it. --nudge is for the last half metre: the
Rokin's cameras were placed by it from scratch and it backed them all off to 15 to 25 m, which is half of why the street looked flat.

ELI5: a spotter in the stalls who shouts when the actor steps out of frame. He doesn't get to move the camera across the road.
"""
from __future__ import annotations

import argparse
import copy
import importlib
import math
import random
import sys
from pathlib import Path

import numpy as np

CITY = Path(__file__).resolve().parents[1] / "citygen"
sys.path[:0] = [str(CITY / "tests"), str(CITY)]
FAR = 18.0               # m from the lens to the middle of its zone: further than this and nothing in the picture is close


def lost(cam: dict, spots: np.ndarray, crop: float = 1.03) -> np.ndarray:
    """Which of these spots (n, 2: x, z) the camera hasn't got all of him in: test_canal_house.framed, for many spots at once."""
    e = np.array(cam["pos"], float)
    f = np.array(cam["look_at"]) - e
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0])
    r /= np.linalg.norm(r)
    u, t = np.cross(r, f), math.tan(math.radians(cam["fov"]) / 2)
    bad = np.zeros(len(spots), bool)
    for h in (0.02, 1.8):
        d = np.stack([spots[:, 0], np.full(len(spots), h), spots[:, 1]], 1) - e
        w = d @ f
        deep = np.maximum(w, 1e-3)
        bad |= (w < 0.2) | (np.abs(d @ r) / deep / t > 16 / 9) | ~((-crop < (d @ u) / deep / t) & ((d @ u) / deep / t < 1.0))
    return bad


def smallest(cam: dict, spots: np.ndarray) -> float:
    """How big he is in the picture at his furthest (a share of its height)."""
    f = np.array(cam["look_at"], float) - np.array(cam["pos"], float)
    f /= np.linalg.norm(f)
    deep = (np.stack([spots[:, 0], np.full(len(spots), 0.9), spots[:, 1]], 1) - np.array(cam["pos"])) @ f
    return float(1.8 / (deep.max() * 2 * math.tan(math.radians(cam["fov"]) / 2)))


def off(cam: dict) -> float:
    (x0, z0), (x1, z1) = cam["zone"]["min"], cam["zone"]["max"]
    return math.dist(cam["pos"], ((x0 + x1) / 2, 1.0, (z0 + z1) / 2))


def nudge(cam: dict, spots: np.ndarray, steps: int = 3000, seed: int = 1) -> dict:
    """The nearest camera to this one that has him at every spot, no smaller than 0.083 of the picture."""
    r = random.Random(seed)

    def cost(q):
        strayed = sum(abs(a - b) * w for a, b, w in zip(q["pos"] + q["look_at"] + [q["fov"]], cam["pos"] + cam["look_at"] + [cam["fov"]], (3, 6, 3, 1, 3, 0.6, 0.5)))
        return lost(q, spots).sum() + max(0.0, 0.083 - smallest(q, spots)) * 4000 + strayed * 0.5
    best = copy.deepcopy(cam)
    least = cost(best)
    for _ in range(steps):
        q, k = copy.deepcopy(best), r.choice((0.3, 1.0, 2.0))
        q["pos"] = [v + r.gauss(0, s * k) for v, s in zip(q["pos"], (0.4, 0.06, 0.4))]
        q["look_at"] = [v + r.gauss(0, s * k) for v, s in zip(q["look_at"], (0.7, 0.18, 0.7))]
        q["fov"] = min(62.0, max(36.0, q["fov"] + r.gauss(0, k)))
        q["pos"][1] = min(5.2, max(1.0, q["pos"][1]))
        c = cost(q)
        if c < least:
            best, least = q, c
    return best


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="check a street's cameras on paper")
    ap.add_argument("room")
    ap.add_argument("door", help="the spawn he comes in by")
    ap.add_argument("--nudge", default="", help="shot ids, comma separated")
    a = ap.parse_args(argv)
    importlib.import_module(a.room)
    from walked import STEP, Walk
    from test_canal_house import framed
    W = Walk(a.room, a.door)
    way = np.array([(i * STEP, j * STEP) for i, j in W.way])
    for c in W.made["shots"]:
        (x0, z0), (x1, z1) = c["zone"]["min"], c["zone"]["max"]
        spots = way[(way[:, 0] >= x0) & (way[:, 0] <= x1) & (way[:, 1] >= z0) & (way[:, 1] <= z1)]
        if not len(spots):
            print(f"{c['id']}: nobody can stand in its zone")
            continue
        print(f"{c['id']}: {off(c):4.1f} m off, lens {c['fov']}, loses him at {lost(c, spots).sum()} of {len(spots)} spots, at his smallest {smallest(c, spots):.3f}" + ("   <- FAR: what is close to the lens?" if off(c) > FAR else ""))
        if c["id"] in a.nudge.split(","):
            q = nudge(c, spots)
            print(f"   nudged: {[round(v, 2) for v in q['pos']]}, {[round(v, 2) for v in q['look_at']]}, {round(q['fov'])}   (loses him at {lost(q, spots).sum()})")
    for z in range(int(W.made["bounds"]["max"][1])):
        row = ""
        for x in range(int(W.made["bounds"]["max"][0])):
            at = (round((x + 0.5) / STEP), round((z + 0.5) / STEP))
            here = [] if at not in W.way else W.cameras(at[0] * STEP, at[1] * STEP)
            row += "#" if at not in W.way else next((c["id"] for c in here if framed(c, at[0] * STEP, at[1] * STEP)), here[0]["id"].upper() if here else "?")
        print(f"{z:3} {row}")


if __name__ == "__main__":
    main()
