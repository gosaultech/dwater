# damned_waters/tools/dev/motion_report.py
# Purpose: says how fluid he is, from the routine the engine writes (damned_waters --motion out.csv): how far each foot slid while it was on
# the ground, and how hard any joint was jerked (a jump in its speed from one frame to the next). One line a part of the routine.
#   python3 tools/dev/motion_report.py out.csv
# ELI5: a dance judge with a tape measure: marks off for skating feet and for twitches.
import csv
import sys

import numpy as np

JOINTS = ["head", "chest", "pelvis", "hand_l", "hand_r", "elbow_l", "elbow_r", "knee_l", "knee_r", "ankle_l", "ankle_r"]
GROUND = 0.099 + 0.02          # m: an ankle lower than this has its foot on the ground


def read(path: str) -> tuple[list[str], dict[str, np.ndarray]]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return [r["beat"] for r in rows], {j: np.array([[float(r[f"{j}_{a}"]) for a in "xyz"] for r in rows]) for j in JOINTS}


def slides(ankle: np.ndarray) -> np.ndarray:
    """m each frame that a foot on the ground moved along it (0 while it's in the air)."""
    d = np.zeros(len(ankle))
    on = (ankle[1:, 1] < GROUND) & (ankle[:-1, 1] < GROUND) & (np.abs(np.diff(ankle[:, 1])) < 0.005)       # (not the frame it comes down in)
    d[1:] = np.where(on, np.hypot(*(ankle[1:, [0, 2]] - ankle[:-1, [0, 2]]).T), 0)
    return d


def jerks(at: np.ndarray, dt: float = 1 / 60) -> np.ndarray:
    """m/s: how much each frame's speed differs from the one before."""
    v = np.diff(at, axis=0) / dt
    out = np.zeros(len(at))
    out[2:] = np.linalg.norm(np.diff(v, axis=0), axis=1)
    return out


def report(path: str) -> list[tuple]:
    beats, at = read(path)
    beats = np.array(beats)
    slid = slides(at["ankle_l"]) + slides(at["ankle_r"])
    jerk = {j: jerks(p) for j, p in at.items()}
    lines = []
    for name in dict.fromkeys(beats):
        on = beats == name
        worst = max(jerk, key=lambda j: jerk[j][on].max())
        lines.append((name, on.sum() / 60, slid[on].sum() * 100, slid[on].max() * 6000, jerk[worst][on].max(), worst))
    return lines


if __name__ == "__main__":
    print(f"{'':20s} {'s':>4s} {'feet slid cm':>12s} {'worst cm/s':>10s} {'worst jerk m/s':>14s}")
    for name, secs, slid, fast, jerk, who in report(sys.argv[1]):
        print(f"{name:20s} {secs:4.1f} {slid:12.1f} {fast:10.0f} {jerk:14.2f}  {who}")
