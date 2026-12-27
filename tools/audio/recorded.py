# damned_waters/tools/audio/recorded.py
# Purpose: real recordings as layers. A recipe asks for one by its key in the ledger (sounds.json); if
# the file has been fetched (or put by hand into pipeline_out/assets/sounds as <key>.wav, .mp3, .flac or
# .ogg) it comes back as floats at our rate, and the sound being built is noted against it for the
# credits. If it isn't there the recipe gets None and models that layer instead, so every sound can
# always be built.
from __future__ import annotations

import json
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np

import dsp

HERE = Path(__file__).resolve().parent
STORE = HERE.parents[1] / "pipeline_out" / "assets" / "sounds"
USED: dict[str, set[str]] = {}      # key -> the finished sounds it went into
building = ""                       # the sound being built now (build_sounds.py sets it)


@lru_cache(maxsize=None)
def ledger() -> dict:
    return json.loads((HERE / "sounds.json").read_text())


@lru_cache(maxsize=64)
def _read(path: str) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(dsp.SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(float)


def take(key: str, start: float = 0.0, sec: float | None = None) -> np.ndarray | None:
    """`sec` seconds of a recording from `start`, or None if it isn't here. Only what the ledger lists is ever used."""
    if key not in ledger():
        return None
    f = next((p for ext in ("wav", "flac", "ogg", "mp3") if (p := STORE / f"{key}.{ext}").exists()), None)
    if f is None:
        return None
    x = _read(str(f))
    a = int(start * dsp.SR)
    y = x[a: a + dsp.n_of(sec) if sec else None].copy()
    if len(y) == 0:
        return None
    USED.setdefault(key, set()).add(building)
    return y


def onset(x: np.ndarray, level: float = 0.1) -> int:
    """The sample where it starts."""
    return int(np.argmax(np.abs(x) > level * np.max(np.abs(x))))
