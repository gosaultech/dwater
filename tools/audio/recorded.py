# damned_waters/tools/audio/recorded.py
# Purpose: real recordings as layers, with no code to change: put a file in pipeline_out/assets/sounds (git
# ignores it), name it in the ledger (sounds.json) and say there which sounds it goes into. When those are
# built (build_sounds.py) it joins the modelled layer or takes its place:
#
#   "door_mic_3": {
#     "title": "...", "creator": "...", "license": "CC0", "license_url": "http://...", "landing": "https://...",
#     "file": "pack/Pistols/close_mic_03.wav",                  <- under pipeline_out/assets/sounds (else <key>.wav/.mp3/...)
#     "layers": [{"sound": "pistol_crack", "mode": "replace",   <- or "add"
#                 "from": 0.12, "sec": 0.3,                     <- the part to use (seconds; left out: all of it)
#                 "split": true,                                <- several events in one file (six steps): one a take
#                 "db": 0, "cents": 0}]                         <- louder or softer, higher or lower
#   }
#
# Several recordings may go into one sound: they're dealt out over its takes. If a file isn't there, the
# modelled layer stands: every sound can always be built. A licence that isn't CC0, CC BY or public domain is
# refused outright.
#
# ELI5: understudies. The model plays every part until the real actor turns up.
from __future__ import annotations

import json
import re
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np

import dsp

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "sounds.json"
STORE = HERE.parents[1] / "pipeline_out" / "assets" / "sounds"
USED: dict[str, set[str]] = {}      # key -> the finished sounds it went into, this build
building = ""                       # the sound being built now (build_sounds.py sets it)
ALLOWED = re.compile(r"^(CC0|CC BY \d\.\d|Public domain)$")


@lru_cache(maxsize=None)
def ledger() -> dict:
    d = {k: v for k, v in json.loads(LEDGER.read_text()).items() if not k.startswith("_")}
    for k, e in d.items():
        if not ALLOWED.match(e.get("license") or ""):
            raise SystemExit(f"sounds.json: {k}: '{e.get('license')}' is not a licence we may use (CC0, CC BY x.y, Public domain)")
    return d


def path_of(key: str) -> Path | None:
    e = ledger().get(key)
    if e is None:
        return None
    names = [e["file"]] if e.get("file") else [f"{key}.{ext}" for ext in ("wav", "flac", "ogg", "mp3")]
    return next((STORE / n for n in names if (STORE / n).exists()), None)


@lru_cache(maxsize=64)
def _read(path: str) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(dsp.SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(float)


def take(key: str, start: float = 0.0, sec: float | None = None) -> np.ndarray | None:
    """`sec` seconds of a recording from `start`, or None if it isn't here (or isn't in the ledger)."""
    f = path_of(key)
    if f is None:
        return None
    a = int(start * dsp.SR)
    y = _read(str(f))[a: a + dsp.n_of(sec) if sec else None].copy()
    if len(y) == 0:
        return None
    USED.setdefault(key, set()).add(building)
    return y


def onset(x: np.ndarray, level: float = 0.1) -> int:
    """The sample where it starts."""
    return int(np.argmax(np.abs(x) > level * np.max(np.abs(x))))


def events(x: np.ndarray, gap: float = 0.12, floor_db: float = -26.0) -> list[np.ndarray]:
    """A recording of several things cut into one piece each, at the quiet between them."""
    e = dsp.follow(x, 0.001, 0.03)
    on = e > e.max() * dsp.db(floor_db)
    edge = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    out, g = [], dsp.n_of(gap)
    for a, b in zip(edge[::2], edge[1::2]):
        if out and a - out[-1][1] < g:
            out[-1][1] = b
        else:
            out.append([a, b])
    lead = dsp.n_of(0.002)
    return [dsp.fade(x[max(0, a - lead):b], 0.0015, 0.01) for a, b in out if b - a > dsp.n_of(0.015)]


@lru_cache(maxsize=None)
def parts(sound: str) -> tuple:
    """(key, the ledger's line) of every recording that says it goes into this sound and is here."""
    return tuple((k, json.dumps(l)) for k, e in ledger().items() for l in e.get("layers", []) if l.get("sound") == sound and path_of(k) is not None)


def with_recordings(sound: str, k: int, modelled):
    """Take `k` of a sound: modelled() with whatever the ledger adds to it, or the recording instead of it."""
    mine = [(key, json.loads(l)) for key, l in parts(sound)]
    if not mine:
        return modelled()
    r = dsp.rng_for(f"{sound}_{k}_recorded")
    pieces: dict[str, list] = {"add": [], "replace": []}
    for key, l in mine:
        x = take(key, l.get("from", 0.0), l.get("sec"))
        if x is None:
            continue
        for p in events(x) if l.get("split") else [x[max(0, onset(x, 0.05) - 40):]]:
            pieces["replace" if l.get("mode") == "replace" else "add"].append((p, l))

    def cut(lot):
        p, l = lot[k % len(lot)]
        again = k // len(lot)       # (more takes than recordings: the same ones, a shade higher or lower each time round)
        return dsp.pitch(p, 2 ** ((l.get("cents", 0) + (r.uniform(-1, 1) * 90 if again else 0)) / 1200)), l.get("db", 0)
    y = cut(pieces["replace"])[0] if pieces["replace"] else modelled()
    if pieces["add"]:
        x, g = cut(pieces["add"])
        side = 1 if np.ndim(y) == 1 else y.shape[1]
        x = x * dsp.db(g + dsp.loudness(y) - dsp.loudness(x))
        n = max(len(x), len(y))
        x = np.pad(x, (0, n - len(x)))
        y = np.pad(y, ((0, n - len(y)),) + ((0, 0),) * (np.ndim(y) - 1)) + (x if side == 1 else np.repeat(x[:, None], side, 1))
    return y


def credits() -> str:
    """docs/sound_credits.md, from the ledger."""
    lines = ["# Sound credits", "",
             "Every sound in the game is modelled (tools/audio), but for the recordings below, used as layers in them:",
             "cut, filtered, played at another speed, and mixed with modelled layers. The ledger is",
             "`tools/audio/sounds.json`; this page is written from it by `tools/audio/build_sounds.py --credits`.", ""]
    for k, e in ledger().items():
        lines.append(f"- **{k}**: \"{e['title']}\" by {e['creator']}, {e['license']}, <{e['landing']}>")
    return "<!-- damned_waters/docs/sound_credits.md: the real recordings in the game's sounds -->\n" + "\n".join(lines) + "\n"
