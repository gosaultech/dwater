# damned_waters/tools/dev/motion_report.py
# Purpose: says how fluid he is, from the routine the engine writes (damned_waters --motion out.csv): how far each foot slid while it was on
# the ground, how hard any joint was jerked (a jump in its speed from one frame to the next), and how near the line of his barrel came to his
# own legs and feet: what a gun-safety instructor looks for first. One line a part of the routine.
#   python3 tools/dev/motion_report.py out.csv
# ELI5: a dance judge with a tape measure: marks off for skating feet and for twitches.
import csv
import sys

import numpy as np

JOINTS = ["head", "chest", "pelvis", "hand_l", "hand_r", "elbow_l", "elbow_r", "knee_l", "knee_r", "ankle_l", "ankle_r"]
GROUND = 0.099 + 0.02          # m: an ankle lower than this has its foot on the ground


LEGS = [("hip_l", "knee_l", 0.095), ("knee_l", "ankle_l", 0.075), ("hip_r", "knee_r", 0.095), ("knee_r", "ankle_r", 0.075)]   # and how thick (m)
FOOT = 0.13                    # m: about an ankle, its foot


def read(path: str) -> tuple[list[str], dict[str, np.ndarray], np.ndarray]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    names = [k[:-2] for k in rows[0] if k.endswith("_x")]
    return [r["beat"] for r in rows], {j: np.array([[float(r[f"{j}_{a}"]) for a in "xyz"] for r in rows]) for j in names}, np.array([int(r["gun"]) for r in rows])


def clear(muzzle: np.ndarray, bore: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """m between the line a shot would take (from the muzzle to the ground, or 3 m) and a limb from a to b, each frame."""
    far = np.where(bore[:, 1] < -1e-3, np.minimum(-muzzle[:, 1] / np.minimum(bore[:, 1], -1e-3), 3.0), 3.0)
    s = np.linspace(0, 1, 40)[None, :, None]
    shot = muzzle[:, None] + bore[:, None] * far[:, None, None] * s
    limb = b - a
    t = np.clip(((shot - a[:, None]) * limb[:, None]).sum(-1) / np.maximum((limb ** 2).sum(-1), 1e-9)[:, None], 0, 1)
    return np.linalg.norm(shot - (a[:, None] + limb[:, None] * t[..., None]), axis=-1).min(1)


def own_legs(at: dict[str, np.ndarray], gun: np.ndarray) -> np.ndarray:
    """m of air between the barrel's line and his own legs and feet each frame (inf with nothing in his hands; less than 0: at them)."""
    gaps = [clear(at["muzzle"], at["bore"], at[a], at[b]) - thick for a, b, thick in LEGS]
    gaps += [clear(at["muzzle"], at["bore"], at[k], at[k]) - FOOT for k in ("ankle_l", "ankle_r")]
    return np.where(gun < 0, np.inf, np.min(gaps, axis=0))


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
    beats, at, gun = read(path)
    beats = np.array(beats)
    slid = slides(at["ankle_l"]) + slides(at["ankle_r"])
    jerk = {j: jerks(at[j]) for j in JOINTS}
    air = own_legs(at, gun)
    lines = []
    for name in dict.fromkeys(beats):
        on = beats == name
        worst = max(jerk, key=lambda j: jerk[j][on].max())
        lines.append((name, on.sum() / 60, slid[on].sum() * 100, slid[on].max() * 6000, jerk[worst][on].max(), worst, air[on].min() * 100))
    return lines


if __name__ == "__main__":
    print(f"{'':20s} {'s':>4s} {'feet slid cm':>12s} {'worst cm/s':>10s} {'worst jerk m/s':>14s}  {'':8s} {'barrel off his legs cm':>22s}")
    for name, secs, slid, fast, jerk, who, air in report(sys.argv[1]):
        print(f"{name:20s} {secs:4.1f} {slid:12.1f} {fast:10.0f} {jerk:14.2f}  {who:8s} {air:22.0f}{'  AT HIMSELF' if air < 0 else ''}")
