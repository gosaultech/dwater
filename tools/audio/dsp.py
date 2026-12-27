# damned_waters/tools/audio/dsp.py
# Purpose: the workbench every sound is built on: noise, envelopes, filters, modal bodies (struck
# metal, wood, bone), stick-slip friction, blast waves, saturation, room responses, loudness, and
# reading and writing the WAVs. Pure numpy/scipy with the per-sample loops compiled by numba.
# Signals are float arrays at SR; a Rng is a numpy Generator, one per take, seeded by its name.
from __future__ import annotations

import wave
import zlib
from pathlib import Path

import numpy as np
from numba import njit
from scipy import signal

SR = 44100


def rng_for(name: str) -> np.random.Generator:
    """Each take has its own dice, thrown the same way every time: changing one sound never moves another."""
    return np.random.default_rng(zlib.crc32(name.encode()))


def n_of(sec: float) -> int:
    return max(1, int(round(sec * SR)))


def times(sec: float) -> np.ndarray:
    return np.arange(n_of(sec)) / SR


def db(x: float) -> float:
    return 10.0 ** (x / 20.0)


# ── Noise ──
def white(r, sec):
    return r.standard_normal(n_of(sec))


def tilted(r, sec, slope_db=-3.0):
    """Noise that falls by `slope_db` an octave (-3: pink, -6: brown)."""
    n = n_of(sec)
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = f[1] if len(f) > 1 else 1
    X = np.fft.rfft(r.standard_normal(n)) * (np.maximum(f, 20) / 1000.0) ** (slope_db / 6.02)
    x = np.fft.irfft(X, n)
    return x / (np.std(x) + 1e-12)


def dust(r, sec, rate, spread=1.0):
    """Impulses at random moments, `rate` a second (a number or an array over time), sizes spread over a power law."""
    n = n_of(sec)
    p = np.broadcast_to(np.asarray(rate, float), (n,)) / SR
    hit = r.random(n) < p
    size = (r.random(n) + 0.02) ** (-0.6 * spread) * 0.2
    return hit * np.minimum(size, 3.0) * r.choice([-1.0, 1.0], n)


def drift(r, sec, hz, depth=1.0):
    """A slow random wander, about `hz` changes a second, mostly within +-depth."""
    n = n_of(sec)
    k = max(4, int(sec * hz) + 4)
    pts = r.standard_normal(k) * depth * 0.6
    x = np.linspace(0, k - 1, n)
    i = np.minimum(x.astype(int), k - 2)
    t = x - i
    t = t * t * (3 - 2 * t)
    return pts[i] * (1 - t) + pts[i + 1] * t


# ── Envelopes ──
def ad(sec, attack, decay, hold=0.0, curve=1.0):
    """Up in `attack`, held, then dying away (`decay`: seconds to a third)."""
    t = times(sec)
    up = np.clip(t / max(attack, 1e-5), 0, 1) ** curve
    return up * np.exp(-np.maximum(t - attack - hold, 0) / max(decay, 1e-5))


def shape(sec, pts):
    """Straight lines through (time, value) points."""
    t, v = zip(*pts)
    return np.interp(times(sec), t, v)


def fade(x, a=0.0, b=0.005):
    y = np.array(x, float)
    na, nb = n_of(a) if a > 0 else 0, n_of(b) if b > 0 else 0

    def ramp(n):
        return 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n)
    if na:
        na = min(na, len(y))
        y[:na] = (y[:na].T * ramp(na)).T
    if nb:
        nb = min(nb, len(y))
        y[-nb:] = (y[-nb:].T * ramp(nb)[::-1]).T
    return y


# ── Filters ──
def _sos(kind, f, order):
    f = np.clip(np.asarray(f, float), 8.0, SR * 0.49)
    return signal.butter(order, f, kind, fs=SR, output="sos")


def lp(x, f, order=2):
    return signal.sosfilt(_sos("low", f, order), x, axis=0)


def hp(x, f, order=2):
    return signal.sosfilt(_sos("high", f, order), x, axis=0)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(_sos("band", [lo, hi], order), x, axis=0)


def peak(x, f, gain_db, q=1.0):
    """A bell: up or down by gain_db round f."""
    a = db(gain_db / 2)
    w = 2 * np.pi * f / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * a, -2 * np.cos(w), 1 - al * a])
    c = np.array([1 + al / a, -2 * np.cos(w), 1 - al / a])
    return signal.lfilter(b / c[0], c / c[0], x, axis=0)


def shelf(x, f, gain_db, high=True):
    """Everything above (or below) f by gain_db."""
    y = hp(x, f, 1) if high else lp(x, f, 1)
    return x + y * (db(gain_db) - 1)


@njit(cache=True)
def _svf(x, f, q, mode):
    y = np.empty_like(x)
    a = b = 0.0
    for i in range(len(x)):
        g = np.tan(np.pi * min(f[i], 19000.0) / 44100.0)
        k = 1.0 / q[i]
        h = 1.0 / (1.0 + g * (g + k))
        v3 = x[i] - b
        v1 = h * (a + g * v3)
        v2 = b + g * v1
        a = 2 * v1 - a
        b = 2 * v2 - b
        y[i] = v2 if mode == 0 else (v1 * k if mode == 1 else x[i] - k * v1 - v2)
    return y


def glide(x, f, q=2.0, mode="band"):
    """A resonance that moves: f and q may change sample by sample."""
    n = len(x)
    f = np.broadcast_to(np.asarray(f, float), (n,)).copy()
    q = np.broadcast_to(np.asarray(q, float), (n,)).copy()
    return _svf(np.asarray(x, float), np.maximum(f, 15.0), q, {"low": 0, "band": 1, "high": 2}[mode])


# ── Struck things ──
@njit(cache=True)
def _modes(x, f, d, a, out):
    for m in range(len(f)):
        w = 2 * np.pi * f[m] / 44100.0
        r = np.exp(-1.0 / (d[m] * 44100.0))
        c1, c2 = 2 * r * np.cos(w), -r * r
        g = a[m] * np.sin(w)
        y1 = y2 = 0.0
        for i in range(len(x)):
            y = g * x[i] + c1 * y1 + c2 * y2
            out[i] += y
            y2 = y1
            y1 = y
    return out


def modes(x, freqs, decays, amps):
    """A solid body: every way it can ring (Hz, seconds to a third, how loud), driven by x."""
    f = np.asarray(freqs, float)
    ok = f < SR * 0.46
    return _modes(np.asarray(x, float), f[ok], np.broadcast_to(np.asarray(decays, float), f.shape)[ok].copy(),
                  np.broadcast_to(np.asarray(amps, float), f.shape)[ok].copy(), np.zeros(len(x)))


def tap(sec, width, at=0.0, k=1.0):
    """One contact: a push `width` seconds long (short: hard on hard; long: a soft thing), as Hertz has it."""
    x = np.zeros(n_of(sec))
    w = max(1.0, width * SR)
    i0 = at * SR
    i = np.arange(int(i0), min(len(x), int(i0 + w) + 2))
    p = np.sin(np.pi * np.clip((i - i0) / w, 0, 1)) ** 1.5
    s = p.sum()
    if s > 0:
        x[i] = p / s * k
    elif len(i):
        x[i[0]] = k
    return x


def body(r, n, lo, hi, d_lo, d_hi, tilt=-0.5):
    """Random modes of a lump of something: n between lo and hi Hz, the low ones ringing d_lo, the high ones d_hi."""
    f = np.sort(np.exp(r.uniform(np.log(lo), np.log(hi), n)))
    u = np.log(f / lo) / np.log(hi / lo)
    d = np.exp(np.log(d_lo) * (1 - u) + np.log(d_hi) * u) * r.uniform(0.7, 1.3, n)
    a = (f / lo) ** tilt * r.uniform(0.4, 1.0, n) * r.choice([-1, 1], n)
    return f, d, a


@njit(cache=True)
def _stick_slip(v, f0, rough, rnd):
    # A thing dragged over another: it catches, winds up like a spring, lets go.
    out = np.zeros(len(v))
    load, lim, k = 0.0, 1.0, 0
    for i in range(len(v)):
        load += abs(v[i]) * f0[i] / 44100.0
        if load >= lim:
            out[i] = load
            load = 0.0
            lim = 1.0 + rough[i] * (rnd[k % len(rnd)] - 0.5) * 2
            k += 1
    return out


def stick_slip(r, vel, rate, rough=0.4):
    """Friction as a train of little catches: `rate` of them a second at speed 1, `rough` how uneven."""
    vel = np.asarray(vel, float)
    n = len(vel)
    return _stick_slip(vel, np.broadcast_to(np.asarray(rate, float), (n,)).copy(), np.broadcast_to(np.asarray(rough, float), (n,)).copy(), r.random(4096))


# ── Blasts ──
def friedlander(t_pos, b=1.6, sec=0.02, over=16):
    """A blast wave going past: the jump, the fall through zero after t_pos seconds, the suck after it."""
    t = np.arange(n_of(sec) * over) / (SR * over)
    x = (1 - t / t_pos) * np.exp(-b * t / t_pos)
    x = np.concatenate([np.zeros(16 * over), x])   # (room for the filter's own ring before it)
    y = signal.resample_poly(x, 1, over)
    return y[12:12 + n_of(sec)]


# ── Dirt ──
def drive(x, k):
    """An overloaded microphone: quiet stays put, loud rounds over (k: how hard it's hit)."""
    return np.tanh(np.asarray(x) * k) / np.tanh(k)


def heft(x, k=0.5, cut=150.0):
    """The overtones of its own bottom end, 150 to 650 Hz, laid in with it. A phone can't move the air for 50 Hz;
    but give the ear the third, fourth and fifth of a note and it hears the note. (k: how loud beside the bottom itself)"""
    x = np.asarray(x, float)
    low = lp(x, cut, 4)
    top = np.max(np.abs(low)) + 1e-12
    e = np.minimum(follow(low, 0.002, 0.03) / top * 1.3, 1.0)
    u = low / top / np.maximum(e, 0.05)                       # (as hard at the end as at the start: it dies with the note)
    rich = bp(np.tanh(3.2 * u) + 0.6 * np.abs(u), 150, 650, 2) * e
    ref = np.sqrt(np.mean(np.sort(low ** 2)[-max(1, len(x) // 3):]))
    return x + norm(rich) * ref * k


@njit(cache=True)
def _follow(x, a, b):
    y = np.empty_like(x)
    e = 0.0
    for i in range(len(x)):
        c = a if x[i] > e else b
        e = c * e + (1 - c) * x[i]
        y[i] = e
    return y


def follow(x, attack=0.002, release=0.03):
    """How loud it is, moment to moment."""
    return _follow(np.abs(np.asarray(x, float)), np.exp(-1 / (attack * SR)), np.exp(-1 / (release * SR)))


def squash(x, thresh_db=-20.0, ratio=3.0, attack=0.003, release=0.08):
    """A compressor: the quiet detail comes up under the loud."""
    x = np.asarray(x, float)
    side = x if x.ndim == 1 else np.abs(x).max(axis=1)
    e = 20 * np.log10(follow(side / (np.max(np.abs(side)) + 1e-12), attack, release) + 1e-6)
    g = 10 ** (np.minimum(0, (thresh_db - e) * (1 - 1 / ratio)) / 20)
    return (x.T * g).T


# ── Putting together ──
def place(total, parts):
    """(seconds, signal, dB) laid on a timeline."""
    y = np.zeros(n_of(total))
    for part in parts:
        at, x = part[0], np.asarray(part[1], float)
        i = int(at * SR)
        n = min(len(x), len(y) - i)
        if n > 0 and i >= 0:
            y[i:i + n] += x[:n] * (db(part[2]) if len(part) > 2 else 1.0)
    return y


def unit(x, ref=1.0):
    """Peak at ref."""
    return np.asarray(x) / (np.max(np.abs(x)) + 1e-12) * ref


def norm(x):
    """RMS 1 over the loudest third."""
    x = np.asarray(x, float)
    e = np.sort(x ** 2)[-max(1, len(x) // 3):]
    return x / (np.sqrt(e.mean()) + 1e-12)


def pitch(x, ratio):
    """Slower and lower, or faster and higher (tape speed), without folding the top back down."""
    if ratio > 1:
        x = lp(x, SR * 0.46 / ratio, 6)
    n = int(len(x) / ratio)
    spline = signal.resample(x, 4 * len(x)) if len(x) < 400000 else x
    k = len(spline) / len(x)
    return np.interp(np.arange(n) * ratio * k, np.arange(len(spline)), spline)


def conv(x, ir):
    return signal.fftconvolve(x, ir)


# ── Rooms ──
def room_tail(r, t60, sec, build=0.004, level=None):
    """The wash of a space: noise whose bands die at their own rates. t60: {Hz: seconds}; level: {Hz: dB}."""
    n = n_of(sec)
    t = np.arange(n) / SR
    y = np.zeros(n)
    fs = sorted(t60)
    edges = [20.0] + [float(np.sqrt(a * b)) for a, b in zip(fs, fs[1:])] + [18000.0]
    for i, f in enumerate(fs):
        b = signal.sosfiltfilt(_sos("band", [edges[i], edges[i + 1]], 2), r.standard_normal(n))
        y += b / (np.std(b) + 1e-12) * db((level or {}).get(f, 0.0)) * np.exp(-6.91 * t / t60[f])
    return y * np.clip(t / max(build, 1e-4), 0, 1) ** 1.5


# ── Loudness ──
def k_weight(x):
    """The ear's own curve, as broadcast meters have it (BS.1770), at 44.1 kHz."""
    y = signal.lfilter([1.5308412300, -2.6509799951, 1.1690790799], [1.0, -1.6636551132, 0.7125954280], x, axis=0)
    return signal.lfilter([1.0, -2.0, 1.0], [1.0, -1.9891696736, 0.9891990357], y, axis=0)


def loudness(x, window=0.4):
    """The loudest `window` seconds, in LUFS (a shorter sound counts as if silence followed it)."""
    y = k_weight(np.asarray(x, float))
    e = (y ** 2) if y.ndim == 1 else (y ** 2).sum(axis=1)
    w = min(n_of(window), len(e))
    c = np.concatenate([[0], np.cumsum(e)])
    return -0.691 + 10 * np.log10(np.max(c[w:] - c[:-w]) / n_of(window) + 1e-12)


# ── Files ──
def write_wav(path: Path, x: np.ndarray) -> None:
    x = np.asarray(x, float)
    ch = 1 if x.ndim == 1 else x.shape[1]
    d = np.random.default_rng(1).triangular(-1, 0, 1, x.shape)   # (dither: a tail goes into silence, not into steps)
    pcm = np.clip(np.round(x * 32767 + np.where(np.abs(x) < 1e-9, 0, d)), -32767, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def read_wav(path) -> tuple[np.ndarray, int]:
    """Any 16 or 24-bit WAV as floats (frames, or frames x channels), and its rate."""
    with wave.open(str(path), "rb") as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        b = np.frombuffer(w.readframes(n), np.uint8)
    if sw == 2:
        x = b.view("<i2").astype(float) / 32768
    else:
        b = b.reshape(-1, 3).astype(np.int32)
        x = (((b[:, 0] | b[:, 1] << 8 | b[:, 2] << 16) ^ 0x800000) - 0x800000).astype(float) / 8388608
    return (x if ch == 1 else x.reshape(-1, ch)), sr
