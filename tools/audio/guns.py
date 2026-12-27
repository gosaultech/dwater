# damned_waters/tools/audio/guns.py
# Purpose: the pistol and the pump shotgun: the pull, the shot in its layers, what the space answers,
# the steel, the brass. A shot is a blast wave (a jump in a hundredth of a millisecond, a suck behind it),
# the roar of the gas after it with its top dying first, the ground giving it back a few milliseconds
# later, all of it into a microphone that can't take it, as every shot anyone has heard on a screen is.
# Steel is struck modes, each blow landing somewhere else on the same piece.
#
# ELI5: a drum kit in a coat: a stick (the crack), the snare (the gas), the kick (the thump), and
# someone dropping cutlery afterwards.
from __future__ import annotations

import numpy as np

import dsp
from dsp import ad, body, bp, conv, db, drive, dust, fade, friedlander, hp, lp, modes, n_of, norm, pitch, place, rng_for, shape, tap, times, unit, white
import recorded

REAL_9MM = "fs427592"


# ── The shot ──
def gas(r, sec, bands):
    """The roar behind the wave: each band (lo, hi, level dB, hold, decay) falls at its own rate."""
    y = np.zeros(n_of(sec))
    for lo, hi, level, hold, decay in bands:
        y += norm(bp(white(r, sec), lo, hi)) * ad(sec, 0.0004, decay, hold) * db(level)
    return y


def blast(r, td, sec, ground):
    """The wave itself, and the floor's and his own body's answer to it."""
    w = friedlander(td * r.uniform(0.92, 1.08), 1.5, sec)
    y = w.copy()
    for at, g, cut in ground:
        k = n_of(at * r.uniform(0.94, 1.06))
        y[k:] += lp(w, cut)[:len(y) - k] * g
    return y


def real_shot(r, ratio, sec, decay):
    """The start of a real 9 mm, at another tape speed, its own field cut away behind it."""
    x = recorded.take(REAL_9MM, 0.0, 1.0)
    if x is None:
        return None
    x = pitch(x[max(0, recorded.onset(x, 0.15) - 8):], ratio)[:n_of(sec)]
    x = np.pad(x, (0, n_of(sec) - len(x)))
    return x * ad(sec, 0.0002, decay, decay * 0.5)


def crack(r, big):
    sec = 0.34 if big else 0.26
    w = blast(r, 0.00085 if big else 0.00042, sec, [(0.0021, -0.30, 5000), (0.0064, 0.55, 7000), (0.0113, 0.32, 4200)])
    k = 1.7 if big else 1.0
    g = gas(r, sec, [(5500, 15000, -5 if big else -3, 0.0020 * k, 0.0095 * k), (2300, 5500, 0, 0.005 * k, 0.021 * k), (900, 2300, 0, 0.007 * k, 0.032 * k), (350, 900, -5, 0.007 * k, 0.036 * k)])
    g += norm(bp(white(r, sec), 700, 7000)) * ad(sec, 0.012, 0.075 * k) * db(-15)      # what's left of the roar, rolling away
    y = w * 2.2 + g * 0.55
    real = real_shot(r, r.uniform(0.70, 0.78) if big else r.uniform(0.94, 1.08), sec, 0.075 if big else 0.055)
    if real is not None:
        y = y * 0.75 + real * 1.1
    y = drive(hp(y, 160), 2.6)
    return fade(y, 0, 0.03)


def chest(r, big):
    """What hits him in the ribs: the low middle, a tenth of a second of it."""
    sec = 0.55 if big else 0.36
    k = 1.75 if big else 1.0
    lo = 0.8 if big else 1.0
    g = gas(r, sec, [(90 * lo, 260 * lo, 1, 0.018 * k, 0.060 * k), (220 * lo, 620 * lo, 0, 0.012 * k, 0.042 * k), (600, 1400, -9, 0.006 * k, 0.026 * k)])
    f, d, a = body(r, 7, 120 * lo, 520 * lo, 0.034 * k, 0.014 * k, -0.4)
    g += norm(modes(tap(sec, 0.0011), f, d, a)) * 0.6
    real = real_shot(r, r.uniform(0.44, 0.52) if big else r.uniform(0.60, 0.70), sec, 0.10 if big else 0.06)
    if real is not None:
        g += lp(real, 1500) * 1.6
    return fade(drive(g * 0.8, 2.2), 0, 0.08)


def thump(r, big):
    """The low end moving: a push of air that starts above the hum of a room and sinks below it."""
    sec = 0.62 if big else 0.34
    t = times(sec)
    f0, f1, fall = (39, 112, 0.030) if big else (52, 150, 0.017)
    f = (f0 + f1 * np.exp(-t / fall)) * r.uniform(0.95, 1.05)
    s = np.sin(2 * np.pi * np.cumsum(f) / dsp.SR) * ad(sec, 0.0014, 0.115 if big else 0.062, 0.012)
    s += lp(white(r, sec), 95) * ad(sec, 0.004, 0.10 if big else 0.05) * 2.0
    return fade(dsp.heft(lp(drive(s, 2.0), 420), 0.60), 0, 0.08)


# What the space gives back: seconds for each band to die, the first echoes, how long it's worth keeping.
SPACES = {
    "small": dict(t60={125: 0.42, 400: 0.44, 1200: 0.42, 3500: 0.34, 9000: 0.22}, sec=0.8, level={125: -5, 400: -1, 1200: 1, 3500: -2, 9000: -9},
                  echoes=[(0.0045, 0.6), (0.0072, 0.5), (0.0111, 0.42), (0.0156, 0.3), (0.0212, 0.24)], pre=0.004, cut=9000),
    "hall": dict(t60={125: 1.3, 400: 1.5, 1200: 1.45, 3500: 1.1, 9000: 0.55}, sec=2.1, level={125: -7, 400: -1, 1200: 2, 3500: 0, 9000: -7},
                 echoes=[(0.0066, 0.6), (0.0125, 0.55), (0.0194, 0.45), (0.0291, 0.42), (0.0408, 0.33), (0.0583, 0.25)], pre=0.008, cut=10000),
    "vast": dict(t60={125: 3.6, 400: 3.9, 1200: 3.4, 3500: 2.0, 9000: 0.8}, sec=3.6, level={125: -6, 400: 0, 1200: 1, 3500: -3, 9000: -11},
                 echoes=[(0.031, 0.5), (0.052, 0.42), (0.083, 0.4), (0.127, 0.33), (0.171, 0.24)], pre=0.028, cut=7000),
    "tunnel": dict(t60={125: 2.3, 400: 2.1, 1200: 1.5, 3500: 0.8, 9000: 0.35}, sec=2.4, level={125: -1, 400: 2, 1200: 0, 3500: -5, 9000: -14},
                   echoes=[(0.0082, 0.7), (0.0164, 0.62), (0.0247, 0.5), (0.0331, 0.44), (0.0497, 0.36), (0.0663, 0.27), (0.0828, 0.2)], pre=0.006, cut=5500),
    "street": dict(t60={125: 2.0, 400: 2.2, 1200: 1.7, 3500: 0.95, 9000: 0.4}, sec=2.6, level={125: -5, 400: 0, 1200: 1, 3500: -4, 9000: -13},
                   echoes=[(0.036, 0.62), (0.058, 0.5), (0.094, 0.46), (0.139, 0.32), (0.187, 0.27), (0.262, 0.2), (0.351, 0.13), (0.47, 0.09)], pre=0.05, cut=6500),
}


def tail(r, big, where):
    s = SPACES[where]
    sec = s["sec"] * (1.12 if big else 1.0)
    src = crack(r, big)[:n_of(0.05)] * 0.6
    low = chest(r, big)[:n_of(0.09)]
    src = np.pad(src, (0, len(low) - len(src))) + low * (0.45 if big else 0.30)
    src = fade(hp(src, 70), 0.0004, 0.02)
    out = []
    for ear in range(2):
        t60 = {f: t * r.uniform(0.96, 1.04) for f, t in s["t60"].items()}
        ir = dsp.room_tail(r, t60, sec, 0.012 if where in ("small", "hall", "tunnel") else 0.09, s["level"])
        ir *= 0.055 if where != "street" else 0.030
        ir = np.concatenate([np.zeros(n_of(s["pre"])), ir])[:n_of(sec)]
        wet = conv(src, ir)[:n_of(sec)]
        dull = s["cut"]
        for i, (at, g) in enumerate(s["echoes"]):   # each comes off another wall: later, duller, more to one side, blurred
            side = 1.0 if (i + ear) % 2 else 0.55
            k = n_of(at * r.uniform(0.97, 1.03) + ear * 0.0004)
            blur = r.standard_normal(n_of(0.0015 + at * 0.05)) * ad(0.0015 + at * 0.05, 0.0001, 0.0005 + at * 0.02)
            e = conv(lp(src, dull * (1 - 0.09 * i)), blur / (np.sqrt((blur ** 2).sum()) + 1e-9))
            n = min(len(e), len(wet) - k)
            wet[k:k + n] += e[:n] * g * side
        out.append(wet)
    y = np.stack(out, 1)
    y = dsp.squash(y, -26, 1.9, 0.004, 0.12)     # (a tail in a recording has been leant on: you hear the street, not a pop)
    return fade(y / np.max(np.abs(y)), 0.0008, sec * 0.35)


# ── Steel ──
def struck(r, sec, blows, lo, hi, d_lo, d_hi, n=0, width=0.00010, tilt=0.12, grit=0.8):
    """One piece of steel hit again and again, (when, how hard) each. Held in two hands it can't ring: dozens
    of notes packed close, all of them dead in a few ms, a different handful of them at every blow."""
    n = n or 38
    f, d, _ = body(r, n, lo, min(hi * 1.35, 14500), d_lo * 0.55, d_hi)
    t = times(sec)
    y = np.zeros(n_of(sec))
    for at, k in blows:
        a = (f / lo) ** tilt * r.uniform(0.05, 1.0, n) ** 1.5 * r.choice([-1, 1], n)
        x = np.zeros(n_of(sec))
        for q in range(int(r.integers(3, 6))):        # steel never meets steel just once
            x += tap(sec, width * r.uniform(0.7, 1.8), at + (abs(r.normal(0, 0.0013)) if q else 0), r.uniform(0.3, 1.0))
        one = modes(x, f, d * r.uniform(0.75, 1.25), a)
        since = (t - at).clip(0)
        chip = bp(white(r, sec), 1900, 11000) * (t >= at) * (np.exp(-since / 0.0016) + 0.16 * np.exp(-since / 0.009))
        y += (unit(one) + unit(chip) * grit) * k
    return y


def knock(r, sec, blows, lo=130, hi=520, d=0.016):
    """The weight behind it: the frame, his hands, the bones of his wrists. A dull push, no note in it."""
    t = times(sec)
    y = np.zeros(n_of(sec))
    for at, k in blows:
        x = np.zeros(n_of(sec))
        m = n_of(d * 3)
        burst = white(r, d * 3) * np.exp(-np.arange(m) / dsp.SR / (d * 0.42)) + tap(d * 3, 0.0016, 0, 14)
        i = int(at * dsp.SR)
        x[i:i + m] = burst[:max(0, len(x) - i)]
        y += unit(bp(x, lo, hi, 1)) * k * 0.62
    return y


def slides(r, sec, vel, lo=1400, hi=6500, grain=0.5):
    """Oiled steel on steel: a hiss with catches in it, as fast as `vel` moves."""
    v = np.abs(vel)
    hiss = bp(white(r, sec), lo, hi) * v
    f, d, a = body(r, 10, lo, hi, 0.004, 0.0015, -0.2)
    catches = modes(dsp.stick_slip(r, v, 420, 0.8) * v, f, d, a)
    return norm(hiss) * 0.5 * (v > 0) + norm(catches) * grain


def spring(r, sec, at, f0=900, k=1.0):
    """A coil let go: close-set thin notes, quickly gone."""
    f = f0 * (1 + 0.31 * np.arange(8)) * r.uniform(0.98, 1.02, 8)
    return unit(modes(tap(sec, 0.0004, at), f, 0.030 / (1 + 0.25 * np.arange(8)), r.uniform(0.4, 1, 8))) * k


def pistol_sear(r, k):
    sec = 0.05
    y = struck(r, sec, [(0.0004, 0.5), (0.0023, 0.35)], 2100, 9500, 0.007, 0.002) + struck(r, sec, [(0.0052, 1.0)], 1500, 7000, 0.011, 0.003)
    return y + knock(r, sec, [(0.0052, 0.6)], 260, 700, 0.007)


def shotgun_sear(r, k):
    sec = 0.06
    y = struck(r, sec, [(0.0004, 0.55), (0.0030, 0.3)], 1500, 7500, 0.009, 0.002) + struck(r, sec, [(0.0060, 1.0)], 950, 5200, 0.014, 0.004)
    return y + knock(r, sec, [(0.0060, 0.8)], 170, 520, 0.011)


def pistol_slide(r, k):
    """Back in a hundredth of a second, a beat, and home, as the slide on his gun moves."""
    sec = 0.20
    v = shape(sec, [(0, 0.3), (0.010, 1), (0.014, 0), (0.036, 0), (0.060, 0.7), (0.073, 1), (0.0745, 0)])
    y = slides(r, sec, v) * 0.16
    y += struck(r, sec, [(0.0135, 0.8)], 900, 7000, 0.016, 0.004) + struck(r, sec, [(0.0745, 1.0)], 1300, 9500, 0.022, 0.005)
    y += knock(r, sec, [(0.0135, 0.7), (0.0745, 0.6)], 180, 640, 0.012) + spring(r, sec, 0.016, 1050, 0.10)
    return fade(y, 0, 0.05)


def slide_release(r, k):
    sec = 0.32
    v = shape(sec, [(0, 0.8), (0.004, 1), (0.0045, 0)])
    y = slides(r, sec, v) * 0.2 + struck(r, sec, [(0.0045, 1.0), (0.0105, 0.22)], 1050, 9000, 0.034, 0.007, 18)
    y += knock(r, sec, [(0.0045, 0.9)], 150, 560, 0.018) + spring(r, sec, 0.005, 1150, 0.12)
    return fade(y, 0, 0.1)


def pistol_dry(r, k):
    """The hammer on nothing: a snap with a hole behind it."""
    sec = 0.20
    y = struck(r, sec, [(0.0006, 0.35), (0.0050, 1.0)], 1700, 9000, 0.012, 0.003) + knock(r, sec, [(0.0050, 0.55)], 300, 900, 0.008)
    y += unit(modes(tap(sec, 0.0005, 0.005), [690, 2070, 3440], [0.006, 0.004, 0.003], [1, 0.8, 0.6])) * 0.25    # the empty barrel
    y += struck(r, sec, [(0.021, 0.10), (0.034, 0.05)], 1400, 6000, 0.008, 0.003)
    return fade(y, 0, 0.05)


def shotgun_dry(r, k):
    sec = 0.24
    y = struck(r, sec, [(0.0006, 0.3), (0.0060, 1.0)], 1000, 6500, 0.016, 0.004) + knock(r, sec, [(0.0060, 0.8)], 170, 560, 0.013)
    y += unit(modes(tap(sec, 0.0007, 0.006), [182, 546, 910, 1274], [0.012, 0.009, 0.007, 0.005], [0.8, 0.9, 0.7, 0.5])) * 0.3
    return fade(y, 0, 0.06)


def trigger_slack(r, k):
    sec = 0.055
    v = shape(sec, [(0, 0), (0.008, 0.8), (0.026, 0.3), (0.030, 0)])
    return slides(r, sec, v, 2200, 7500) * 0.3 + struck(r, sec, [(0.030, 1.0)], 2600, 9000, 0.004, 0.0015, 10)


def trigger_reset(r, k):
    sec = 0.05
    return struck(r, sec, [(0.0008, 1.0), (0.0061, 0.25)], 2300, 9500, 0.006, 0.002, 12) + knock(r, sec, [(0.0008, 0.35)], 420, 1100, 0.005)


# ── The pump ──
def pump_slide(r, k):
    sec = 0.135
    v = shape(sec, [(0, 0.1), (0.02, 0.9), (0.085, 1.0), (0.118, 0.35), (0.125, 0)])
    y = slides(r, sec, v, 700, 5200, 0.7) * 0.5
    rattle = struck(r, sec, [(t, r.uniform(0.15, 0.5)) for t in np.sort(r.uniform(0.004, 0.11, 7))], 1100, 6500, 0.006, 0.002)
    return fade(y + rattle * 0.6 + lp(white(r, sec), 420) * v * 0.7, 0.002, 0.02)


def pump_back(r, k):
    """The bolt all the way back: heavy, hollow, and the spent hull flicked out of it."""
    sec = 0.34
    y = struck(r, sec, [(0.0008, 1.0), (0.0062, 0.4)], 620, 7500, 0.026, 0.005, 18, 0.00018) + knock(r, sec, [(0.0008, 1.25)], 105, 430, 0.026)
    y += struck(r, sec, [(0.019, 0.22)], 2200, 8500, 0.010, 0.003, 10) + spring(r, sec, 0.004, 640, 0.10)
    return fade(y, 0, 0.12)


def pump_home(r, k):
    """And shut: two blows, the lug and the bars, with all of his forearm in it."""
    sec = 0.36
    y = struck(r, sec, [(0.0008, 0.8), (0.0135, 1.0)], 760, 8800, 0.030, 0.005, 20, 0.00014) + knock(r, sec, [(0.0008, 0.8), (0.0135, 1.3)], 98, 400, 0.030)
    y += struck(r, sec, [(0.046, 0.08), (0.071, 0.05)], 1800, 7000, 0.010, 0.003, 10)
    return fade(y, 0, 0.12)


# ── Loading ──
def mag_out(r, k):
    sec = 0.24
    v = shape(sec, [(0, 0), (0.012, 0), (0.030, 0.8), (0.085, 1.0), (0.105, 0)])
    y = struck(r, sec, [(0.0008, 0.9)], 1900, 8500, 0.007, 0.002) + slides(r, sec, v, 1000, 5200, 0.5) * 0.22
    y += struck(r, sec, [(0.088, 0.30), (0.104, 0.42)], 1200, 6500, 0.012, 0.003) + knock(r, sec, [(0.0008, 0.35), (0.104, 0.3)], 240, 760, 0.009)
    return fade(y, 0, 0.06)


def mag_in(r, k):
    """Slapped home with the heel of the hand: the palm first, the catch a hair later, the rounds settling."""
    sec = 0.30
    v = shape(sec, [(0, 1), (0.003, 1), (0.0035, 0)])
    palm = lp(white(r, sec), 900) * np.where(times(sec) > 0.002, np.exp(-(times(sec) - 0.002).clip(0) / 0.010), 0)
    y = slides(r, sec, v, 1000, 5200) * 0.2 + unit(palm) * 0.55 + knock(r, sec, [(0.0025, 1.2)], 115, 460, 0.020)
    y += struck(r, sec, [(0.0068, 1.0)], 1500, 9000, 0.014, 0.004, 16)
    y += struck(r, sec, [(0.0068 + t, 0.13 * np.exp(-t / 0.03)) for t in np.sort(r.uniform(0.008, 0.07, 6))], 2500, 8000, 0.006, 0.003)
    return fade(y, 0, 0.08)


def shell_push(r, k):
    """The plastic hull going in past the gate, against the spring."""
    sec = 0.12
    v = shape(sec, [(0, 0.2), (0.03, 0.8), (0.09, 0.6), (0.11, 0)])
    f, d, a = body(r, 8, 600, 2600, 0.005, 0.002, -0.3)
    y = norm(bp(white(r, sec), 700, 3800) * v) * 0.4 + norm(modes(dsp.stick_slip(r, v, 260, 0.7) * v, f, d, a)) * 0.6
    return fade(y, 0.003, 0.02)


def shell_insert(r, k):
    sec = 0.20
    y = struck(r, sec, [(0.0008, 1.0), (0.0052, 0.35)], 1300, 7800, 0.012, 0.003) + knock(r, sec, [(0.0008, 0.9)], 190, 620, 0.014)
    f, d, a = body(r, 7, 620, 2400, 0.012, 0.005)
    return fade(y + unit(modes(tap(sec, 0.0011, 0.0008), f, d, a)) * 0.5 + spring(r, sec, 0.006, 520, 0.12), 0, 0.05)


# ── What falls ──
def floor_knock(r, sec, at, floor, k=1.0, small=True):
    """What the floor itself says when something small and hard lands on it."""
    if floor == "wood":
        f, d, a = body(r, 7, 240 if not small else 420, 1500, 0.030, 0.008, -0.6)
        return unit(modes(tap(sec, 0.0007, at), f, d, a)) * k
    if floor == "marble":
        f, d, a = body(r, 6, 1500, 5200, 0.006, 0.003, -0.3)
        return unit(modes(tap(sec, 0.0003, at), f, d, a)) * k * 0.6
    f, d, a = body(r, 6, 900, 3600, 0.005, 0.002, -0.4)
    grit = bp(white(r, sec), 2500, 8500) * np.where(times(sec) >= at, np.exp(-(times(sec) - at).clip(0) / 0.006), 0)
    return (unit(modes(tap(sec, 0.0005, at), f, d, a)) * 0.6 + unit(grit) * 0.3) * k


def plunk(r, sec, at, size, k=1.0):
    """Something small going into water: the slap of the surface, the crown falling back. (size: m across)"""
    from wet import droplets
    n = n_of(sec)
    i = n_of(at) if at > 0 else 0
    slap = bp(white(r, sec), 700, 6000) * ad(sec, 0.0006, 0.004 + size * 0.25)
    y = unit(slap) * 0.7 + droplets(r, sec, shape(sec, [(0, 0), (0.012, 1), (0.05 + size * 2, 0.35), (sec, 0)]) * (300 + 9000 * size), 900, 4200) * 0.8
    out = np.zeros(n)
    out[i:] = y[:n - i]
    return out * k


def brass(floor):
    def make(r, k):
        if floor == "water":
            return fade(plunk(r, 0.20, 0.0, 0.012), 0, 0.06)
        sec = 0.34
        damp = {"marble": 1.0, "wood": 0.62, "cobble": 0.45}[floor]
        # A little brass tube: each way it rings is really two, a hair apart, so it shivers rather than sings.
        f = np.array([3950, 5860, 7420, 8900, 10800, 12700, 15100]) * r.uniform(0.96, 1.04) * r.uniform(0.98, 1.02, 7)
        f = np.concatenate([f * 0.9955, f * 1.0045])
        blows = [(0.0005, 1.0)] + [(0.0005 + t, a) for t, a in zip(np.cumsum(r.uniform(0.012, 0.03, 3)), (0.4, 0.22, 0.1))]   # end over end: mouth, then rim
        y = np.zeros(n_of(sec))
        for at, g in blows:
            a = r.uniform(0.1, 1.0, 14) ** 1.4 * np.tile([0.8, 1.0, 0.9, 0.8, 0.6, 0.45, 0.3], 2) * r.choice([-1, 1], 14)
            y += modes(tap(sec, 0.00009, at, g), f, np.tile([0.034, 0.031, 0.026, 0.022, 0.017, 0.013, 0.010], 2) * damp, a)
            y += hp(white(r, sec), 5000) * (times(sec) >= at) * np.exp(-(times(sec) - at).clip(0) / 0.0009) * 0.05 * g
        y = unit(y) + floor_knock(r, sec, 0.0005, floor, 0.35 if floor != "wood" else 0.8)
        return fade(y, 0, 0.12)
    return make


def hull(floor):
    def make(r, k):
        if floor == "water":
            return fade(plunk(r, 0.26, 0.0, 0.03), 0, 0.08)
        sec = 0.26
        f, d, a = body(r, 8, 780, 3000, 0.011, 0.005, -0.5)
        y = np.zeros(n_of(sec))
        for at, g in [(0.0005, 1.0), (0.0005 + r.uniform(0.02, 0.04), 0.45), (0.0005 + r.uniform(0.06, 0.09), 0.2)]:
            y += modes(tap(sec, 0.0006, at, g), f, d, a * r.uniform(0.5, 1.2, len(a)))
        head = unit(modes(tap(sec, 0.0002, 0.0005), np.array([3300, 5200, 7600]) * r.uniform(0.95, 1.05), [0.022, 0.015, 0.010], [1, 0.8, 0.5]))
        return fade(unit(y) + head * 0.25 + floor_knock(r, sec, 0.0005, floor, 0.45 if floor != "wood" else 0.9), 0, 0.08)
    return make


def mag_drop(floor):
    def make(r, k):
        if floor == "water":
            return fade(plunk(r, 0.5, 0.0, 0.06) + lp(plunk(r, 0.5, 0.02, 0.05), 900) * 1.5, 0, 0.2)
        sec = 0.55
        blows = [(0.0008, 1.0), (0.0008 + r.uniform(0.018, 0.032), 0.45), (r.uniform(0.125, 0.155), 0.38), (r.uniform(0.205, 0.235), 0.2), (r.uniform(0.255, 0.275), 0.1)]
        y = struck(r, sec, blows, 850, 6800, 0.020 if floor == "marble" else 0.013, 0.005, 16, 0.00022) + knock(r, sec, blows, 260, 820, 0.014) * 0.7
        for at, g in blows[:3]:
            y += floor_knock(r, sec, at, floor, g * (0.5 if floor != "wood" else 1.1), False)
        return fade(y, 0, 0.12)
    return make


# ── Handling ──
def flashlight(r, k):
    sec = 0.14
    y = struck(r, sec, [(0.0006, 0.8), (0.058, 0.55)], 1700, 6200, 0.005, 0.002, 10) + knock(r, sec, [(0.0006, 0.4), (0.058, 0.25)], 420, 1200, 0.006)
    return fade(y, 0, 0.03)


def gun_up(r, k):
    from wet import cloth
    sec = 0.34
    y = cloth(r, sec, shape(sec, [(0, 0.2), (0.05, 1), (0.16, 0.7), (0.30, 0)]), 0.35) * 0.55
    return fade(y + struck(r, sec, [(r.uniform(0.09, 0.14), 0.35), (r.uniform(0.17, 0.21), 0.6)], 1100, 6000, 0.008, 0.003) * 0.6
                + knock(r, sec, [(0.19, 0.5)], 170, 560, 0.014), 0.002, 0.05)


def weapon_switch(r, k):
    from wet import cloth
    sec = 0.55
    y = cloth(r, sec, shape(sec, [(0, 0.3), (0.06, 1), (0.2, 0.4), (0.3, 0.9), (0.42, 0.3), (0.5, 0)]), 0.35) * 0.6
    y += struck(r, sec, [(0.10, 0.4), (0.118, 0.25)], 1300, 6500, 0.009, 0.003) * 0.7 + struck(r, sec, [(0.335, 0.8), (0.352, 0.3)], 900, 6000, 0.013, 0.004)
    return fade(y + knock(r, sec, [(0.10, 0.4), (0.335, 0.9)], 140, 480, 0.018), 0.002, 0.08)


FLOORS = ("marble", "wood", "cobble", "water")
# name: (how many takes, the recipe, loudness in LUFS it's brought to)
SOUNDS = {
    "pistol_sear": (4, pistol_sear, -24), "pistol_crack": (5, lambda r, k: crack(r, False), -10.5), "pistol_body": (5, lambda r, k: chest(r, False), -11.5),
    "pistol_thump": (3, lambda r, k: thump(r, False), -14), "pistol_slide": (4, pistol_slide, -21), "pistol_dry": (3, pistol_dry, -23),
    "shotgun_sear": (3, shotgun_sear, -23), "shotgun_crack": (4, lambda r, k: crack(r, True), -8.5), "shotgun_body": (4, lambda r, k: chest(r, True), -8.5),
    "shotgun_thump": (3, lambda r, k: thump(r, True), -11), "shotgun_dry": (3, shotgun_dry, -23),
    "trigger_slack": (4, trigger_slack, -28), "trigger_reset": (4, trigger_reset, -28),
    "pump_slide": (4, pump_slide, -22), "pump_back": (4, pump_back, -19.5), "pump_home": (4, pump_home, -18.5),
    "mag_out": (3, mag_out, -21), "mag_in": (4, mag_in, -20.5), "slide_release": (3, slide_release, -20),
    "shell_push": (4, shell_push, -25), "shell_insert": (5, shell_insert, -23),
    "flashlight": (3, flashlight, -26), "gun_up": (4, gun_up, -26), "weapon_switch": (3, weapon_switch, -21),
}
for _f in FLOORS:
    SOUNDS[f"brass_{_f}"] = (5, brass(_f), -23)
    SOUNDS[f"hull_{_f}"] = (4, hull(_f), -22)
    SOUNDS[f"mag_drop_{_f}"] = (3, mag_drop(_f), -20)
for _s in SPACES:
    SOUNDS[f"pistol_tail_{_s}"] = (2, lambda r, k, s=_s: tail(r, False, s), {"small": -16, "hall": -13, "vast": -14, "tunnel": -12.5, "street": -15}[_s])
    SOUNDS[f"shotgun_tail_{_s}"] = (2, lambda r, k, s=_s: tail(r, True, s), {"small": -13, "hall": -10, "vast": -11, "tunnel": -9.5, "street": -12}[_s])
