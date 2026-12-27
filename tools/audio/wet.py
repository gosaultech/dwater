# damned_waters/tools/audio/wet.py
# Purpose: flesh, bone, water and cloth: what a round, a load of shot or a boot does to a drowned body,
# what comes off it and lands, what a round does to a wall, and the wet itself. Nothing here is a bubble:
# water is hundreds of drops too small and too quick to hear one by one; a squelch is a film between two
# soft things tearing and closing many times a second, heard through the pocket it's in, which opens and
# shuts as it moves; bone is a stick of celery.
#
# ELI5: mud between the toes, a wet chamois slapped on a table, somebody eating with their mouth open.
from __future__ import annotations

import numpy as np
from numba import njit

import dsp
from dsp import ad, body, bp, db, drive, dust, fade, glide, hp, lp, modes, n_of, norm, place, shape, stick_slip, tap, times, unit, white


# ── Water ──
@njit(cache=True)
def _drops(n, p, f, tau, a, out):
    j = 0
    for i in range(n):
        if p[i] <= 0:
            continue
        w = 2 * np.pi * f[j] / 44100.0
        m = min(n - i, int(tau[j] * 44100 * 6))
        for k in range(m):
            t = k / 44100.0
            out[i + k] += a[j] * np.sin(w * k * (1 + 0.12 * t / (tau[j] * 6))) * np.exp(-t / tau[j]) * min(1.0, k / 6.0)
        j += 1
    return out


def droplets(r, sec, rate, lo=1100, hi=7500, size=1.0):
    """Drops falling into water or bursting on it: `rate` a second (may vary). Each is a spit, not a note:
    gone within two or three waves, and none stands out from the rest (that's what makes a bubble)."""
    n = n_of(sec)
    rate = np.broadcast_to(np.asarray(rate, float), (n,))
    p = (r.random(n) < rate / dsp.SR).astype(float)
    k = int(p.sum()) + 1
    f = lo * (hi / lo) ** (r.random(k) ** 0.8)                       # (most of them small)
    tau = r.uniform(2.2, 5.5, k) / (np.pi * f) * size
    a = (r.random(k) + 0.12) ** -0.5 * 0.35 * (lo / f) ** 0.25 * r.choice([-1.0, 1.0], k)
    return _drops(n, p, f, tau, a, np.zeros(n))


def spray(r, sec, env, lo=1500, hi=9000):
    """Broken water in the air: noise with a grain to it."""
    x = bp(white(r, sec), lo, hi)
    grain = lp(np.abs(dust(r, sec, 1400)), 900)
    return norm(x * (0.35 + grain / (grain.mean() + 1e-9) * 0.65).clip(0, 5)) * env


def splash(r, sec, size=1.0, slap=1.0):
    """Something going into water: the surface struck, the hole it makes closing, the crown coming down."""
    t = times(sec)
    y = unit(bp(white(r, sec), 350, 5200)) * ad(sec, 0.0012, 0.018 * size) * slap
    hole = glide(white(r, sec), 420 + 700 * np.exp(-t / (0.05 * size)) + dsp.drift(r, sec, 14, 120), 1.1) * ad(sec, 0.018 * size, 0.085 * size)
    y += unit(hole) * 0.75
    y += spray(r, sec, ad(sec, 0.03 * size, 0.13 * size)) * 0.16
    crown = shape(sec, [(0, 0), (0.05 * size, 0.6), (0.16 * size, 1.0), (0.45 * size, 0.35), (max(0.9 * size, 0.46 * size + 0.01), 0.06), (max(sec, 0.95 * size), 0)])
    y += droplets(r, sec, crown * 900 * size, 900, 6500, 1.15) * 0.42
    y += lp(white(r, sec), 170) * ad(sec, 0.02, 0.10 * size) * 1.6 * size      # the weight of water moved
    return y


# ── Squelch ──
def squelch(r, press, lo=420, hi=2100, rate=210, q=4.0, thick=0.5):
    """Wet soft things pressed, slid and pulled apart. press: how fast, moment to moment (0..1); lo..hi: the
    pocket it's heard through; rate: how many times a second the film gives at full speed; thick: how much meat."""
    press = np.asarray(press, float).clip(0)
    n = len(press)
    sec = n / dsp.SR
    snap = stick_slip(r, press, rate * (1 + dsp.drift(r, sec, 22, 0.5)[:n]).clip(0.25), 0.85) * (0.35 + press)
    grain = white(r, 0.0035) * ad(0.0035, 0.0002, 0.0007)
    x = dsp.conv(snap, grain)[:n] + bp(white(r, sec), 300, 4500)[:n] * press * 0.10
    wander = lambda hz: np.clip(0.5 + dsp.drift(r, sec, hz, 0.75)[:n], 0, 1)
    y = np.zeros(n)
    for a, b, g, hz in ((lo, hi, 1.0, 17), (lo * 1.9, hi * 1.7, 0.55, 23), (lo * 0.45, hi * 0.42, 0.8, 11)):
        y += glide(x, a * (b / a) ** wander(hz), q) * g
    meat = lp(white(r, sec), 260)[:n] * press ** 1.5
    y = norm(y) + norm(meat) * thick
    return drive(y * 0.5, 1.4) * (press > 0.001)


# ── Meat ──
def slap(r, sec, bright=1.0, wide=0.011):
    """A wet hand on a wet back: a hundredth of a second of everything, then the film letting go in bits."""
    x = white(r, sec)
    y = norm(bp(x, 500, 2600)) * ad(sec, 0.0005, wide) + norm(bp(x, 2600, 8500)) * ad(sec, 0.0003, wide * 0.45) * 0.5 * bright
    bits = dsp.conv(np.abs(dust(r, sec, 900 * np.exp(-times(sec) / 0.022))), white(r, 0.003) * ad(0.003, 0.0002, 0.0007))[:n_of(sec)]
    return drive(y * 0.7 + bp(bits, 700, 5000) * 0.8, 1.8)


def thud(r, sec, f0=150, f1=58, decay=0.055, k=1.0):
    """The body taking it: a low note that drops as the flesh gives."""
    t = times(sec)
    f = (f1 + (f0 - f1) * np.exp(-t / 0.016)) * r.uniform(0.94, 1.06)
    y = np.sin(2 * np.pi * np.cumsum(f) / dsp.SR) * ad(sec, 0.0012, decay * 0.62, 0.004) * 0.55
    y += norm(bp(white(r, sec), 65, 240)) * ad(sec, 0.0010, decay * 0.6) * 0.42      # (a sack, not a drum: more thud than note)
    y += norm(bp(white(r, sec), 200, 750)) * ad(sec, 0.0006, decay * 0.32) * 0.40
    return dsp.heft(drive(y * k, 1.8), 0.50)


def bone(r, sec, at=0.0, n=6, over=0.035, lo=900, hi=5600, d=0.006):
    """Celery: a run of small dry breaks, each a bit further along."""
    y = np.zeros(n_of(sec))
    when = at + over * np.sort(r.random(n)) ** 1.4
    for i, t in enumerate(when):
        f, dd, a = body(r, 9, lo * r.uniform(0.85, 1.25), hi, d, d * 0.3, -0.35)
        y += modes(tap(sec, 0.00013, t), f, dd, a) * r.uniform(0.35, 1.0) * (1.0 if i else 1.2)
    return unit(y)


def hollow(r, sec, at=0.0):
    """A skull: a coconut with something in it."""
    f = np.array([610, 980, 1420, 2050, 2900]) * r.uniform(0.92, 1.08) * r.uniform(0.96, 1.04, 5)
    return unit(modes(tap(sec, 0.0004, at), f, [0.012, 0.010, 0.007, 0.005, 0.003], [1, 0.9, 0.6, 0.45, 0.3]))


def flesh_slap(r, k):
    return fade(slap(r, 0.13, r.uniform(0.7, 1.1), r.uniform(0.008, 0.013)), 0, 0.04)


def flesh_thud(r, k):
    return fade(thud(r, 0.26, r.uniform(140, 180), r.uniform(54, 66), r.uniform(0.045, 0.062), 1.1), 0, 0.08)


def flesh_tear(r, k):
    sec = r.uniform(0.24, 0.34)
    press = shape(sec, [(0, 0), (0.008, 1.0), (0.05, 0.75), (0.09, r.uniform(0.15, 0.4)), (0.13, r.uniform(0.4, 0.8)), (sec, 0)])
    y = squelch(r, press, r.uniform(380, 560), r.uniform(1700, 2500), r.uniform(230, 340), 3.0, 0.55)
    gristle = modes(dust(r, sec, 190 * press), *body(r, 8, 1300, 4600, 0.0035, 0.0015))
    return fade(y + norm(gristle) * 0.22 + droplets(r, sec, press * 260, 1300, 6500) * 0.35, 0.001, 0.06)


def skull_crack(r, k):
    sec = 0.20
    y = hollow(r, sec, 0.0004) * 0.9 + bone(r, sec, 0.0006, int(r.integers(5, 9)), 0.045) * 0.9
    y += unit(hp(white(r, sec), 1800) * ad(sec, 0.0002, 0.0028)) * 0.55
    return fade(drive(y, 1.8), 0, 0.06)


def buck_smack(r, k):
    """Nine pellets in a hundredth of a second, at the length of a table: the coat, the ribs, the lot."""
    sec = 0.30
    y = np.zeros(n_of(sec))
    for t in np.sort(r.uniform(0, 0.013, 9)):
        s = slap(r, 0.10, r.uniform(0.6, 1.2), r.uniform(0.007, 0.014))
        y[n_of(t):n_of(t) + len(s)] += s * r.uniform(0.5, 1.0)
    y = unit(y) * 1.15 + bone(r, sec, 0.004, 9, 0.055, 520, 4200, 0.008) * 0.65 + thud(r, sec, 190, 50, 0.075, 1.3) * 0.5
    return fade(drive(y, 2.0), 0, 0.09)


def buck_tear(r, k):
    sec = r.uniform(0.48, 0.62)
    press = shape(sec, [(0, 0), (0.006, 1.0), (0.09, 0.95), (0.15, 0.35), (0.22, 0.75), (0.33, 0.25), (sec, 0)])
    y = squelch(r, press, 300, 1900, 300, 2.8, 0.9) + spray(r, sec, ad(sec, 0.004, 0.075), 900, 7000) * 0.35
    y += bone(r, sec, 0.03, 6, 0.16, 700, 3800, 0.007) * 0.30 + droplets(r, sec, shape(sec, [(0, 0), (0.05, 1), (0.3, 0.5), (sec, 0)]) * 700, 1000, 6000) * 0.5
    return fade(y, 0.001, 0.12)


def head_burst(r, k):
    """It goes like a dropped melon: the case, then all that was in it."""
    sec = 0.85
    t = times(sec)
    y = hollow(r, sec) * 0.8 + bone(r, sec, 0.001, 12, 0.07, 650, 5200, 0.008) * 0.75 + thud(r, sec, 210, 62, 0.06, 1.3) * 0.75
    gush = glide(white(r, sec), 650 + 1900 * np.exp(-t / 0.05), 0.8) * ad(sec, 0.003, 0.10, 0.02) * (1 + dsp.drift(r, sec, 45, 0.7)).clip(0.1)
    press = shape(sec, [(0, 0.2), (0.01, 1.0), (0.16, 0.9), (0.26, 0.4), (0.42, 0.55), (0.6, 0.15), (sec, 0)])
    y += norm(gush) * 0.42 + squelch(r, press, 260, 1700, 260, 2.8, 0.8) * 0.8 + spray(r, sec, ad(sec, 0.004, 0.09), 1200, 8000) * 0.3
    y += droplets(r, sec, shape(sec, [(0, 0), (0.06, 1), (0.35, 0.45), (sec, 0)]) * 950, 950, 6500) * 0.6
    return fade(drive(y * 0.7, 1.6), 0, 0.2)


def limb_off(r, k):
    """The joint, the strings, the sleeve of skin."""
    sec = 0.62
    press = shape(sec, [(0, 0), (0.02, 0.7), (0.10, 1.0), (0.22, 0.8), (0.30, 0.2), (0.42, 0.4), (sec, 0)])
    y = squelch(r, press, 330, 2000, 330, 3.2, 0.7) + bone(r, sec, 0.0005, 8, 0.05, 480, 3600, 0.010) * 0.9 + thud(r, sec, 160, 60, 0.05) * 0.6
    for t in np.sort(r.uniform(0.07, 0.26, 3)):         # sinews letting go
        y += modes(tap(sec, 0.0006, t), *body(r, 5, 260, 1300, 0.016, 0.006)) * r.uniform(2, 4)
    return fade(drive(y * 0.8, 1.5) + droplets(r, sec, press * 420, 1000, 6000) * 0.5, 0, 0.14)


def shards(r, k):
    """Bits of bone and tooth coming down on the floor."""
    sec = 0.75
    y = np.zeros(n_of(sec))
    for _ in range(int(r.integers(7, 12))):
        f, d, a = body(r, 5, 2300, 8800, 0.007, 0.003, -0.2)
        t, g = r.uniform(0, 0.38), r.uniform(0.25, 1.0)
        gap = r.uniform(0.03, 0.07)
        while t < sec - 0.02 and g > 0.05:
            y += modes(tap(sec, 0.0001, t, g), f, d, a)
            t, gap, g = t + gap, gap * 0.62, g * 0.45
    return fade(y, 0, 0.1)


def bits(floor):
    def make(r, k):
        sec = 0.62
        y = np.zeros(n_of(sec))
        n = int(r.integers(4, 8))
        for i, t in enumerate(np.sort(r.uniform(0, 0.40, n) * r.uniform(0.6, 1.0))):
            size = r.uniform(0.3, 1.0)
            if floor == "water":
                s = splash(r, 0.18, 0.28 * size + 0.1, 0.8)
            else:
                s = slap(r, 0.07, 0.5 if floor == "wood" else 0.8, 0.005 + 0.004 * size)
                s = lp(s, 2600 + 3800 * (1 - size)) + thud(r, 0.07, 260, 120, 0.012) * (0.5 if floor == "wood" else 0.25) * size
            y[n_of(t):n_of(t) + len(s)] += (s * size ** 1.5)[:len(y) - n_of(t)]
        return fade(y + droplets(r, sec, shape(sec, [(0, 0.4), (0.2, 1), (sec, 0)]) * (320 if floor == "water" else 90), 1300, 6500) * 0.3, 0, 0.12)
    return make


def gib_land(r, k):
    sec = 0.42
    press = shape(sec, [(0, 0.9), (0.05, 0.7), (0.12, 0.2), (0.22, 0.35), (sec, 0)])
    return fade(slap(r, sec, 0.7, 0.014) + thud(r, sec, 135, 62, 0.05, 1.2) * 1.1 + squelch(r, press, 320, 1500, 190, 3.0, 0.8) * 0.45, 0, 0.1)


def squelch_take(r, k):
    sec = r.uniform(0.28, 0.46)
    mid = r.uniform(0.35, 0.6)
    press = shape(sec, [(0, 0), (sec * 0.12, r.uniform(0.6, 1)), (sec * mid, r.uniform(0.1, 0.35)), (sec * (mid + 0.18), r.uniform(0.5, 1.0)), (sec, 0)])
    y = squelch(r, press, r.uniform(300, 520), r.uniform(1300, 2300), r.uniform(130, 260), r.uniform(2.8, 4.2), 0.7)
    return fade(y + droplets(r, sec, press * 120, 1500, 6000) * 0.25, 0.004, 0.06)


def bite(r, k):
    """Teeth through a coat and what's in it."""
    sec = 0.50
    y = bone(r, sec, 0.0005, 4, 0.012, 1100, 5200, 0.005) * 0.8 + thud(r, sec, 170, 74, 0.04) * 0.7
    press = shape(sec, [(0, 0.3), (0.02, 1.0), (0.10, 0.5), (0.17, 1.0), (0.27, 0.6), (0.36, 0.2), (sec, 0)])
    return fade(y + squelch(r, press, 420, 2300, 310, 3.2, 0.7) * 0.9 + bone(r, sec, 0.09, 5, 0.14, 500, 2600, 0.008) * 0.35, 0, 0.1)


# ── A boot ──
def kick_swing(r, k):
    sec = 0.24
    t = times(sec)
    air = glide(white(r, sec), 240 + 850 * np.exp(-((t - 0.10) / 0.045) ** 2), 1.0) * np.exp(-((t - 0.10) / 0.042) ** 2)
    return fade(norm(air) * 0.8 + cloth(r, sec, np.exp(-((t - 0.09) / 0.05) ** 2), 0.5) * 0.5, 0.004, 0.05)


def kick_hit(r, k):
    """The sole in the breastbone: rubber, then meat, then what's under it."""
    sec = 0.42
    y = thud(r, sec, 128, 47, 0.085, 1.5) * 0.75 + unit(bp(white(r, sec), 260, 1900) * ad(sec, 0.0008, 0.013)) * 1.0
    y += bone(r, sec, 0.007, 7, 0.06, 420, 2900, 0.011) * 0.62 + slap(r, sec, 0.5, 0.012) * 0.3
    press = shape(sec, [(0, 0), (0.03, 0.9), (0.12, 0.4), (sec, 0)])
    return fade(drive(y, 1.8) + squelch(r, press, 280, 1300, 190, 3.0, 0.9) * 0.35, 0, 0.12)


# ── A round that missed ──
def crumbs(r, sec, start, n, lo, hi, fall=0.35, k=1.0):
    """What it knocked loose, coming down."""
    y = np.zeros(n_of(sec))
    for _ in range(n):
        t, g = start + r.exponential(fall * 0.5) + 0.03, (r.random() + 0.05) ** 1.8
        f, d, a = body(r, 4, lo, hi, 0.004, 0.002, -0.4)
        if t < sec - 0.03:
            y += modes(tap(sec, 0.00025, t, g), f, d, a)
    return unit(y) * k


def strike(r, sec, lo, hi, snap, wall_lo, wall_hi, wall_d, dirt):
    y = unit(bp(white(r, sec), lo, hi) * ad(sec, 0.0002, snap))
    y += unit(modes(tap(sec, 0.0005), *body(r, 9, wall_lo, wall_hi, wall_d, wall_d * 0.35, -0.5))) * 0.8
    return y + unit(bp(white(r, sec), 700, 6000) * ad(sec, 0.004, 0.05)) * dirt


def miss_plaster(r, k):
    sec = 0.95
    return fade(strike(r, sec, 900, 8000, 0.006, 150, 950, 0.026, 0.28) + crumbs(r, sec, 0.02, 34, 900, 4800, 0.45, 0.30), 0, 0.2)


def miss_brick(r, k):
    sec = 0.95
    y = strike(r, sec, 1600, 12000, 0.0045, 700, 3600, 0.008, 0.22) + crumbs(r, sec, 0.02, 26, 1600, 7000, 0.4, 0.26)
    if k % 3 == 2:      # now and then what's left of it goes off down the street
        t = times(sec)
        f = 3600 * np.exp(-t / 0.55) * (1 + 0.03 * np.sin(2 * np.pi * (46 - 20 * t) * t))
        y += np.sin(2 * np.pi * np.cumsum(f) / dsp.SR) * ad(sec, 0.02, 0.16) * 0.10 + glide(white(r, sec), f, 9) * ad(sec, 0.02, 0.18) * 0.16
    return fade(y, 0, 0.2)


def miss_marble(r, k):
    sec = 0.8
    return fade(strike(r, sec, 1800, 13000, 0.004, 1300, 6200, 0.012, 0.18) + crumbs(r, sec, 0.02, 22, 2200, 8200, 0.35, 0.25), 0, 0.2)


def miss_wood(r, k):
    sec = 0.6
    y = strike(r, sec, 700, 7000, 0.005, 170, 1500, 0.024, 0.2) + bone(r, sec, 0.002, 7, 0.05, 900, 4200, 0.004) * 0.4
    return fade(y + crumbs(r, sec, 0.03, 9, 700, 3000, 0.25, 0.16), 0, 0.15)


def miss_water(r, k):
    """A slap, and a column of it standing up and falling."""
    sec = 1.1
    return fade(splash(r, sec, 1.0, 1.6) + thud(r, sec, 220, 85, 0.035, 0.8) * 0.6, 0, 0.25)


# ── Falls and big water ──
def splash_big(r, k):
    sec = 2.0
    y = splash(r, sec, 2.1, 1.0)
    slosh = glide(white(r, sec), 260 + 190 * dsp.drift(r, sec, 3.2, 1.0), 1.2) * shape(sec, [(0, 0), (0.25, 1), (0.8, 0.5), (1.4, 0.35), (sec, 0)])
    return fade(y + norm(slosh) * 0.28 + thud(r, sec, 105, 44, 0.13, 1.4) * 0.8, 0, 0.5)


def body_fall(floor):
    def make(r, k):
        """Not one blow: the hip, the back, the arm, the head."""
        sec = 1.5 if floor == "water" else 0.95
        y = np.zeros(n_of(sec))
        for t, g, f0 in ((0.0, 0.7, 120), (r.uniform(0.05, 0.08), 1.0, 105), (r.uniform(0.15, 0.20), 0.45, 150), (r.uniform(0.25, 0.32), 0.38, 190)):
            s = thud(r, 0.34, f0, f0 * 0.42, 0.085 if g > 0.6 else 0.035, 1.4)
            if floor != "water":
                s = s + slap(r, 0.34, 0.35 if floor == "wood" else 0.55, 0.012) * 0.30
            if floor == "wood":        # the boards take it and pass it along
                s = s + unit(modes(tap(0.34, 0.003), *body(r, 9, 62, 420, 0.075, 0.025, -0.6))) * 0.75
            y[n_of(t):n_of(t) + len(s)] += s * g
        if floor == "water":
            y = lp(y, 420) * 0.8 + splash(r, sec, 1.7, 0.9)
        else:
            y += cloth(r, sec, shape(sec, [(0, 1), (0.1, 0.8), (0.35, 0.3), (0.6, 0)]), 0.8) * 0.35
        press = shape(sec, [(0, 0), (0.06, 0.8), (0.2, 0.3), (0.32, 0.5), (0.6, 0)])
        return fade(y + squelch(r, press, 260, 1200, 170, 3.0, 0.8) * 0.22, 0, 0.25)
    return make


# ── Cloth ──
def cloth(r, sec, env, wet=0.4):
    """A shell jacket moving: thousands of little creases going over. Wet, it's duller and it claps."""
    env = np.asarray(env, float)[:n_of(sec)]
    creases = dsp.conv(dust(r, sec, 2600 * env.clip(0, 2) + 1, 1.2), white(r, 0.004) * ad(0.004, 0.0002, 0.0009))[:n_of(sec)]
    hiss = bp(white(r, sec), 700, 8500 - 4500 * wet) * env
    y = norm(bp(creases, 600, 9000 - 5000 * wet)) * 0.7 + norm(hiss) * 0.42
    if wet > 0.3:
        y += norm(bp(white(r, sec), 180, 900) * env ** 2) * 0.5 * wet
    return y * (env > 1e-4)


def film_step(r, k):
    """The skin of water on a floor, under a sole: squeezed out flat, then sucked at as the boot lifts."""
    sec = 0.24
    y = spray(r, sec, ad(sec, 0.0025, 0.017), 1700, 9500) * 0.8 + droplets(r, sec, shape(sec, [(0, 0), (0.01, 1), (0.08, 0.3), (sec, 0)]) * 520, 1500, 7500) * 0.6
    lift = r.uniform(0.10, 0.14)
    peel = squelch(r, np.exp(-((times(sec) - lift) / 0.014) ** 2), 800, 3000, 420, 2.6, 0.05)
    return fade(y + peel * r.uniform(0.12, 0.3), 0, 0.05)


FLOORS = ("marble", "wood", "cobble", "water")
SOUNDS = {
    "flesh_slap": (6, flesh_slap, -13.5), "flesh_thud": (5, flesh_thud, -13), "flesh_tear": (6, flesh_tear, -11.5),
    "skull_crack": (5, skull_crack, -13), "buck_smack": (4, buck_smack, -11), "buck_tear": (4, buck_tear, -10),
    "head_burst": (4, head_burst, -9.5), "limb_off": (4, limb_off, -11), "shards": (3, shards, -24), "gib_land": (4, gib_land, -16),
    "squelch": (8, squelch_take, -19), "bite": (3, bite, -15.5), "kick_swing": (3, kick_swing, -23), "kick_hit": (4, kick_hit, -13.5),
    "miss_plaster": (4, miss_plaster, -21), "miss_brick": (6, miss_brick, -22), "miss_marble": (3, miss_marble, -22), "miss_wood": (3, miss_wood, -21),
    "miss_cobble": (3, miss_brick, -22), "miss_water": (3, miss_water, -18),
    "splash_big": (3, splash_big, -15), "film_step": (8, film_step, -25),
}
for _f in FLOORS:
    SOUNDS[f"bits_{_f}"] = (5, bits(_f), -17)
    SOUNDS[f"body_{_f}"] = (3, body_fall(_f), -15)
