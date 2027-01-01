# damned_waters/tools/dev/hidden.py
"""Purpose: where can he walk and not be seen? The layout tests know the frame's edges; only the drawn depth knows what stands in
between (an ambulance, a sign, a tram). Per view: how many of its floor cells hide him, and where.

    python3 tools/dev/hidden.py dam from_rokin [folder of renders, default pipeline_out/renders]

Reads the layout from $DW_ROOMS like the generators do. Under 5% in odd corners is fine; more is a place to fence off or a thing to move.

ELI5: holding a pencil up to a photograph and asking "would I see somebody standing there?", once for every paving stone.
"""
import importlib
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
HEIGHTS, SIDES = (0.5, 0.9, 1.3, 1.65), (-0.15, 0.15)     # the points of him that are tried, m


def seen_part(shot, depth, x, z):
    """How much of him shows at (x, z): 0 to 1. `depth`: metres from the lens's plane, as drawn."""
    h, w = depth.shape
    p = np.array(shot["pos"], float)
    f = np.array(shot["look_at"], float) - p
    f /= np.linalg.norm(f)
    r = np.cross(f, [0.0, 1.0, 0.0])
    r /= np.linalg.norm(r)
    u, t = np.cross(r, f), math.tan(math.radians(shot["fov"] / 2))
    tried = seen = 0
    for y in HEIGHTS:
        for s in SIDES:
            q = np.array([x, y, z]) + r * s - p
            far = q @ f
            if far <= 0:
                continue
            col, row = int((0.5 + 0.5 * (q @ r) / (far * t * w / h)) * w), int((0.5 - 0.5 * (q @ u) / (far * t)) * h)
            if 0 <= col < w and 0 <= row < h:
                tried += 1
                seen += bool(depth[row, col] > far - 0.25)
    return seen / tried if tried else 1.0


def main(room, spawn, renders=ROOT / "pipeline_out/renders"):
    from PIL import Image
    sys.path[:0] = [str(ROOT / "tools/citygen/tests"), str(ROOT / "tools/citygen")]
    importlib.import_module(room)
    import walked
    walk = walked.Walk(room, spawn)
    reach, depths, found = walk.made.get("render", {}).get("reach", 60.0), {}, {}
    for shot in walk.made["shots"]:
        plate = Path(renders) / room / f"{shot['id']}_depth16.png"
        if plate.exists():
            depths[shot["id"]] = np.array(Image.open(plate)).astype(float) / 65535 * reach
    for i, j in walk.way:
        x, z = i * walked.STEP, j * walked.STEP
        views = [c for c in walk.cameras(x, z) if walked.framed(c, x, z)]
        shot = max(views, key=lambda c: c.get("priority", 1)) if views else None
        if shot and shot["id"] in depths:
            cells = found.setdefault(shot["id"], [0, []])
            cells[0] += 1
            if seen_part(shot, depths[shot["id"]], x, z) < 0.3:
                cells[1].append((round(x, 1), round(z, 1)))
    for view, (n, lost) in found.items():
        print(f"{room}/{view}: hidden in {len(lost) / n:.0%} of {n} cells", lost[::max(1, len(lost) // 8)][:8])


if __name__ == "__main__":
    main(*sys.argv[1:])
