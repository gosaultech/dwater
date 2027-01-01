# damned_waters/tools/audio/build_sounds.py
# Purpose: every sound in the game, built from its recipe into game/assets/audio/<name>_<take>.wav (44.1 kHz,
# 16 bit; mono, but for the tails of shots and the ambience). The recipes are by family: guns.py, wet.py
# (flesh, water, cloth), drowned.py, him.py, house.py, blast.py; prototype.py has the Godot demo's. Each sound says how many takes it has and how loud
# it is; here it's brought to that, its DC and any rumble under hearing taken out, its peaks held under -1 dBFS,
# and written. Real recordings go in as layers wherever the ledger (sounds.json) says, or a recipe asks (recorded.py).
#   python3 tools/audio/build_sounds.py                    everything (a few minutes; needs numpy, scipy, numba)
#   python3 tools/audio/build_sounds.py --only pistol_,brass   just the names starting so
#   python3 tools/audio/build_sounds.py --list | --credits      (what there is; docs/sound_credits.md from the ledger)
from __future__ import annotations

import argparse
import importlib
import sys
import time
from pathlib import Path

import numpy as np

import dsp
import recorded

OUT = dsp.Path(__file__).resolve().parents[2] / "game" / "assets" / "audio"
FAMILIES = ("guns", "wet", "drowned", "him", "house", "blast")
PROTOTYPE = "prototype"      # the Godot demo's single files: <name>.wav beside <name>_1.wav, which the engine ignores
CEILING = dsp.db(-1.0)
squeezed = 0.0

IMPORT = """[remap]

importer="wav"
type="AudioStreamWAV"

[deps]

source_file="res://assets/audio/{name}.wav"

[params]

force/8_bit=false
force/mono=false
force/max_rate=false
force/max_rate_hz=44100
edit/trim=false
edit/normalize=false
edit/loop_mode={loop}
edit/loop_begin=0
edit/loop_end=-1
compress/mode=0
"""


def recipes() -> list:
    """(name, takes, recipe, LUFS, loops) of everything there is to build."""
    return [(n, *s[:3], len(s) > 3 and s[3]) for f in (*FAMILIES, PROTOTYPE) for n, s in importlib.import_module(f).SOUNDS.items()]


def hold(x: np.ndarray, ceiling: float = CEILING) -> np.ndarray:
    """Peaks held under the ceiling: turned down for a couple of milliseconds round each, not cut off."""
    a = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    need = np.minimum(1.0, ceiling / np.maximum(a, 1e-12))
    if need.min() >= 1.0:
        return x
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    w = 89   # 2 ms
    g = uniform_filter1d(minimum_filter1d(need, w), w)
    return (x.T * g).T


def finish(x: np.ndarray, lufs: float, loop: bool = False) -> np.ndarray:
    x = np.asarray(x, float)
    if not loop:
        x = dsp.hp(x, 24, 2)
        x = dsp.fade(x, 0, min(0.004, len(x) / dsp.SR / 4))
    else:
        x = x - x.mean(axis=0)
    raw = x * dsp.db(np.clip(lufs - dsp.loudness(x), -80, 60))
    for _ in range(3):          # (holding the peaks takes a little off, and leans it over: both put right)
        if not loop:
            x = dsp.fade(dsp.hp(x, 24, 1), 0, min(0.004, len(x) / dsp.SR / 4))
        x = hold(x * dsp.db(np.clip(lufs - dsp.loudness(x), -80, 60)))
    global squeezed
    squeezed = max(0.0, 20 * np.log10(np.max(np.abs(raw)) / CEILING + 1e-9))   # dB it stood over the ceiling
    return np.clip(x, -CEILING, CEILING)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--only", default="")
    p.add_argument("--out", default=str(OUT))
    p.add_argument("--list", action="store_true")
    p.add_argument("--credits", action="store_true")
    a = p.parse_args()
    if a.credits:
        (OUT.parents[2] / "docs" / "sound_credits.md").write_text(recorded.credits())
        return
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    all_ = recipes()
    if a.list:
        print("\n".join(f"{n} x{takes}" for n, takes, *_ in all_))
        return
    want = [w for w in a.only.split(",") if w]
    t0 = time.time()
    for name, takes, make, lufs, loop in all_:
        if want and not any(name.startswith(w) for w in want):
            continue
        most = 0.0
        for k in range(takes):
            stem = name if takes == 1 else f"{name}_{k + 1}"
            recorded.building = name
            x = finish(recorded.with_recordings(name, k, lambda: make(dsp.rng_for(stem), k)), lufs, loop)
            most = max(most, squeezed)
            dsp.write_wav(out / f"{stem}.wav", x)
            (out / f"{stem}.wav.import").write_text(IMPORT.format(name=stem, loop=2 if loop else 0))
        print(f"[sound] {name} x{takes} {len(x) / dsp.SR:.2f}s {dsp.loudness(x):.1f} LUFS{f", peaks held {most:.0f} dB" if most > 3 else ""}", flush=True)
    print(f"[sound] {time.time() - t0:.0f} s; real recordings used: {', '.join(sorted(recorded.USED)) or 'none'}")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
