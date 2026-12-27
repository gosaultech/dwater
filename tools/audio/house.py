# damned_waters/tools/audio/house.py
# Purpose: the house and the city round him: doors, the rain, the wind in the sashes, the cellar's drips;
# what he picks up, reads and opens; the interface; and the two long drones. The loops are stereo and run
# into themselves without a seam (the end is laid over the beginning).
from __future__ import annotations

import numpy as np

import dsp
from dsp import ad, body, bp, conv, db, drift, dust, fade, glide, hp, lp, modes, n_of, norm, shape, stick_slip, tap, times, unit, white
from guns import knock, slides, spring, struck
from him import boards
from wet import cloth, droplets, slap, splash, thud


# ── Doors ──
def panel(r, sec, at, k, lo=58, hi=900, d=0.050):
    """A big old door, struck: the leaf, the panels loose in their grooves, the frame it hangs in."""
    f, dd, a = body(r, 16, lo, hi, d, d * 0.28, -0.5)
    x = tap(sec, 0.0035, at) + tap(sec, 0.0011, at + 0.001, 0.4)
    return unit(dsp.heft(modes(x, f, dd, a), 0.45)) * k


def door_latch(r, k):
    sec = 0.30
    y = struck(r, sec, [(0.0008, 0.45), (0.030, 0.35), (0.078, 1.0)], 1000, 5600, 0.013, 0.004) * 0.7
    return fade(y + slides(r, sec, shape(sec, [(0, 0.3), (0.05, 1), (0.078, 0)]), 900, 4200, 0.8) * 0.12 + panel(r, sec, 0.079, 0.8, 110, 900, 0.022), 0, 0.08)


def door_creak(r, k):
    """A hinge with a night's silt in it. It catches and lets go some eighty times a second, and the whole leaf sings it."""
    sec = r.uniform(0.75, 1.0)
    v = np.clip(shape(sec, [(0, 0.1), (0.07, 0.9), (sec * 0.35, 0.55), (sec * 0.6, 1.0), (sec * 0.85, 0.5), (sec, 0)]) * (1 + drift(r, sec, 7, 0.35)), 0, 2)
    f, d, a = body(r, 18, 240, 3400, 0.013, 0.004, -0.15)
    y = modes(stick_slip(r, v, r.uniform(85, 150), 0.10) * v ** 0.5, f, d, a)
    y += modes(stick_slip(r, v, r.uniform(28, 45), 0.35) * v, *body(r, 9, 85, 420, 0.030, 0.012, -0.4)) * 0.6
    return fade(norm(y) + norm(bp(white(r, sec), 250, 2200) * v) * 0.12, 0.006, 0.15)


def door_slam(r, k):
    sec = 0.95
    y = panel(r, sec, 0.0006, 1.0, 48, 700, 0.075) + thud(r, sec, 120, 48, 0.07, 1.4) * 0.55 + unit(bp(white(r, sec), 250, 3200) * ad(sec, 0.0006, 0.010)) * 0.6
    y += struck(r, sec, [(0.0035, 0.9), (0.019, 0.35)], 850, 6000, 0.020, 0.005) * 0.42
    for t in 0.04 + np.sort(r.exponential(0.05, 5)):       # the panels, the glass, the key in the lock
        y += struck(r, sec, [(min(t, 0.5), r.uniform(0.05, 0.16))], 700, 4500, 0.012, 0.004)
    return fade(y, 0, 0.3)


def door_beat(r, k):
    """An arm swung at it from the far side, wet to the elbow."""
    sec = 0.62
    y = panel(r, sec, 0.0006, 1.0, 54, 620, 0.060) + thud(r, sec, 135, 56, 0.05, 1.2) * 0.5 + lp(slap(r, sec, 0.3, 0.012), 1400) * 0.35
    for t in np.sort(r.uniform(0.008, 0.11, 4)):
        y += struck(r, sec, [(t, r.uniform(0.12, 0.35))], 900, 4800, 0.010, 0.004) * 0.5
    return fade(y, 0, 0.2)


def door_locked(r, k):
    """The knob turned to its stop, and a shoulder: it doesn't care."""
    sec = 0.62
    blows = [(0.0008, 0.6), (0.075, 0.9), (0.105, 0.35), (0.235, 1.0), (0.262, 0.4)]
    y = struck(r, sec, blows, 850, 5200, 0.012, 0.004) * 0.65
    return fade(y + panel(r, sec, 0.077, 0.55, 90, 800, 0.030) + panel(r, sec, 0.237, 0.75, 80, 700, 0.034), 0, 0.12)


# ── Things ──
def pickup(r, k):
    """A hand closing on it, the coat, and one small warm note so you know."""
    sec = 0.75
    y = cloth(r, sec, shape(sec, [(0, 0.4), (0.05, 1), (0.14, 0.2), (0.22, 0.6), (0.36, 0)]), 0.3) * 0.40
    y += struck(r, sec, [(0.030, 0.30), (0.048, 0.15)], 900, 4200, 0.008, 0.003) * 0.7 + knock(r, sec, [(0.030, 0.5)], 170, 600, 0.012)
    return fade(y + unit(modes(tap(sec, 0.0014, 0.045), np.array([311, 624, 861, 1290]), [0.16, 0.10, 0.07, 0.04], [1, 0.4, 0.22, 0.12])) * 0.16, 0.001, 0.25)


def med_use(r, k):
    """Foil torn, a bandage run off the roll and pulled tight."""
    sec = 1.25
    tear = shape(sec, [(0, 0), (0.02, 1), (0.17, 0.7), (0.19, 0), (sec, 0)])
    y = norm(modes(dust(r, sec, 1700 * tear + 1e-9, 0.8), *body(r, 12, 2200, 10500, 0.0016, 0.0006, 0.1))) * 0.5
    y += norm(hp(white(r, sec), 2600) * tear * (1 + drift(r, sec, 90, 0.9)).clip(0)) * 0.35
    run = shape(sec, [(0, 0), (0.33, 0), (0.42, 0.8), (0.60, 0.3), (0.68, 1.0), (0.86, 0.2), (0.90, 0), (sec, 0)])
    y += cloth(r, sec, run, 0.1) * 0.5
    return fade(y + unit(bp(white(r, sec), 500, 3500) * np.exp(-((times(sec) - 0.97) / 0.018) ** 2)) * 0.8 + knock(r, sec, [(0.97, 0.5)], 160, 700, 0.014), 0.001, 0.15)


def paper(r, k):
    """An old page, damp at the edge, turned."""
    sec = 0.55
    e = shape(sec, [(0, 0.1), (0.05, 0.8), (0.12, 0.25), (0.24, 1.0), (0.33, 0.35), (0.38, 0.6), (sec, 0)])
    y = norm(modes(dust(r, sec, 620 * e, 1.0), *body(r, 14, 900, 7800, 0.0022, 0.0008, 0.0))) * 0.6
    y += norm(bp(white(r, sec), 1400, 8000) * e * (1 + drift(r, sec, 38, 0.9)).clip(0)) * 0.5
    return fade(y + norm(bp(white(r, sec), 180, 700) * np.exp(-((times(sec) - 0.37) / 0.02) ** 2)) * 0.25, 0.004, 0.12)


def case_open(r, k):
    sec = 0.75
    y = struck(r, sec, [(0.0008, 0.9), (0.085, 1.0), (0.100, 0.3)], 1500, 7000, 0.014, 0.004) * 0.7 + knock(r, sec, [(0.0008, 0.4), (0.085, 0.5)], 190, 620, 0.013)
    lid = shape(sec, [(0, 0), (0.14, 0), (0.24, 0.9), (0.40, 0.5), (0.47, 0), (sec, 0)])
    y += norm(modes(stick_slip(r, lid, 70, 0.3) * lid, *body(r, 9, 260, 1900, 0.010, 0.004, -0.3))) * 0.10
    return fade(y + panel(r, sec, 0.46, 0.45, 95, 700, 0.030) + cloth(r, sec, lid, 0.2) * 0.10, 0, 0.15)


def case_close(r, k):
    sec = 0.55
    y = panel(r, sec, 0.0010, 0.9, 85, 650, 0.034) + struck(r, sec, [(0.105, 0.9), (0.165, 1.0)], 1500, 7000, 0.013, 0.004) * 0.7
    return fade(y + knock(r, sec, [(0.105, 0.4), (0.165, 0.5)], 190, 620, 0.012), 0, 0.12)


# ── The interface: things on a desk, not a computer ──
def ui_move(r, k):
    sec = 0.07
    return fade(unit(modes(tap(sec, 0.0007), *body(r, 7, 750, 3600, 0.0045, 0.0018, -0.4))), 0, 0.02)


def ui_confirm(r, k):
    sec = 0.42
    y = unit(modes(tap(sec, 0.0010), *body(r, 8, 380, 2600, 0.010, 0.003, -0.4))) + knock(r, sec, [(0.0004, 0.8)], 120, 420, 0.020)
    return fade(y + unit(modes(tap(sec, 0.0012), np.array([233, 467, 702, 1171]), [0.10, 0.06, 0.035, 0.02], [1, 0.45, 0.3, 0.12])) * 0.35, 0, 0.12)


def ui_back(r, k):
    sec = 0.32
    y = unit(modes(tap(sec, 0.0014), *body(r, 7, 260, 1500, 0.012, 0.004, -0.5))) + knock(r, sec, [(0.0004, 0.6)], 100, 340, 0.018)
    return fade(y + unit(modes(tap(sec, 0.0014), np.array([175, 351, 528]), [0.08, 0.045, 0.025], [1, 0.4, 0.2])) * 0.35, 0, 0.1)


def ui_deny(r, k):
    sec = 0.36
    return fade(panel(r, sec, 0.0005, 0.9, 90, 520, 0.026) + panel(r, sec, 0.125, 0.75, 90, 520, 0.026), 0, 0.1)


def save(r, k):
    """The typewriter (the old prototype's)."""
    sec = 2.1
    y = np.zeros(n_of(sec))
    for i in range(7):
        t = i * 0.115 + r.uniform(0, 0.035)
        y += struck(r, sec, [(t, r.uniform(0.6, 1.0)), (t + 0.021, 0.3)], 1100, 6500, 0.009, 0.003) + knock(r, sec, [(t, 0.5)], 180, 640, 0.012)
    bell = unit(modes(tap(sec, 0.0002, 1.0), np.array([2093, 4310, 6480, 8120]) * 1.002, [0.42, 0.22, 0.12, 0.07], [1, 0.5, 0.3, 0.15]))
    return fade(y + bell * 0.45, 0, 0.4)


# ── The air of each place ──
LONG, LAP = 24.0, 3.0


def loop(ear, ears=2):
    """Two ears, each from ear(r, seconds, side); the last LAP seconds laid over the first at equal power."""
    def make(r, k):
        out = []
        for side in range(ears):
            x = ear(r, LONG + LAP, side)
            f = n_of(LAP)
            u = np.linspace(0, np.pi / 2, f)
            y = x[:n_of(LONG)].copy()
            y[:f] = y[:f] * np.sin(u) + x[n_of(LONG):n_of(LONG) + f] * np.cos(u)
            out.append(y)
        return np.stack(out, 1) if ears == 2 else out[0]
    return make


def scatter(r, sec, n, make, gap=1.0):
    """n small events at random over it."""
    y = np.zeros(n_of(sec))
    for t in r.uniform(0.2, sec - gap, n):
        s = make()
        i = n_of(t)
        m = min(len(s), len(y) - i)
        y[i:i + m] += s[:m]
    return y


def room(r, t60, sec=1.6):
    return dsp.room_tail(r, t60, sec, 0.01) * 0.05


def street_rain(r, sec, side):
    """Rain on setts and standing water, a gutter that's lost its pipe, the canal against the housefronts."""
    gust = (1 + drift(r, sec, 0.22, 0.45)).clip(0.35)
    y = norm(bp(white(r, sec), 1200, 9500, 1)) * gust * 0.20 + norm(bp(white(r, sec), 350, 1500, 1)) * gust * 0.085
    y += norm(droplets(r, sec, 900 * gust, 1300, 8500)) * 0.20                                  # on the water in the street
    y += norm(droplets(r, sec, 70, 700, 2600, 1.4)) * 0.055                                      # the fat ones off the cornices
    ticks = modes(dust(r, sec, 60 * gust, 0.9), *body(r, 12, 1500, 8000, 0.003, 0.0012, 0.0))    # on stone and tin
    y += norm(ticks) * 0.075
    spout = glide(white(r, sec), 620 + 220 * drift(r, sec, 9, 1.0) + (80 if side else 0), 1.4) * (1 + drift(r, sec, 2.5, 0.5)).clip(0.2)
    y += norm(spout) * (0.055 if side else 0.028) + norm(droplets(r, sec, 260, 800, 3000)) * (0.05 if side else 0.02)
    lap = glide(white(r, sec), 210 + 90 * drift(r, sec, 1.1, 1.0), 1.1) * (np.abs(drift(r, sec, 0.45, 1.0)) ** 1.5)
    return y + norm(lap) * 0.05 + norm(lp(white(r, sec), 85)) * 0.045 * gust


def house_night(r, sec, side):
    """The wind feeling along the sashes, rain on the glass a room away, the house working, water where it shouldn't be."""
    gust = np.abs(drift(r, sec, 0.16, 1.0)) ** 1.2 + 0.25
    y = norm(bp(white(r, sec), 70, 420, 1) * gust) * 0.16
    whistle = glide(white(r, sec), 430 + 150 * gust + (60 if side else 0), 7.0) * gust ** 2.2
    y += norm(whistle) * 0.030 + norm(glide(white(r, sec), 880 + 260 * gust, 9.0) * gust ** 3) * 0.010
    y += lp(norm(bp(white(r, sec), 600, 6000, 1)) * (0.6 + 0.4 * gust), 2600) * 0.045
    y += norm(lp(modes(dust(r, sec, 26, 0.8), *body(r, 9, 1400, 5200, 0.004, 0.0015, -0.2)), 4200)) * 0.020
    far = room(r, {125: 0.9, 500: 0.9, 2000: 0.6, 6000: 0.3})

    def creak():
        s = r.uniform(0.5, 1.3)
        v = shape(s, [(0, 0), (s * 0.3, 1), (s * 0.6, 0.4), (s * 0.8, 0.8), (s, 0)])
        return norm(modes(stick_slip(r, v, r.uniform(40, 110), 0.2) * v, *body(r, 12, 130, 1500, 0.018, 0.005, -0.4))) * r.uniform(0.3, 1.0)
    y += conv(scatter(r, sec, 4, creak, 1.6), far)[:n_of(sec)] * 0.05 + scatter(r, sec, 3, lambda: boards(r, 0.4, 0.0005, 1.0) * r.uniform(0.2, 0.7), 1.0) * 0.035
    drip = scatter(r, sec, 9, lambda: splash(r, 0.16, 0.10, 1.0) * r.uniform(0.2, 1.0), 1.0)
    return y + (drip * 0.02 + conv(drip, far)[:n_of(sec)] * 0.05)


def cellar(r, sec, side):
    """Brick, black water, and everything above it dripping through."""
    y = norm(lp(white(r, sec), 70)) * 0.12 + norm(bp(white(r, sec), 60, 190, 1) * (1 + drift(r, sec, 0.3, 0.4)).clip(0.2)) * 0.05
    lap = np.zeros(n_of(sec))
    for hz, f0 in ((0.55, 240), (0.8, 380)):
        lap += norm(glide(white(r, sec), f0 + 0.5 * f0 * drift(r, sec, 1.6, 1.0), 1.6) * np.abs(drift(r, sec, hz, 1.0)) ** 2)
    y += lap * 0.030 + norm(droplets(r, sec, 45 * np.abs(drift(r, sec, 0.6, 1.0)) + 2, 700, 2800)) * 0.018
    vault = room(r, {125: 2.4, 500: 2.0, 2000: 1.1, 6000: 0.45}, 2.4)
    drip = scatter(r, sec, 26, lambda: splash(r, 0.18, r.uniform(0.08, 0.16), 1.2) * r.uniform(0.08, 1.0) ** 1.5, 0.5)
    y += drip * 0.05 + conv(drip, vault)[:n_of(sec)] * 0.16
    pipe = scatter(r, sec, 5, lambda: struck(r, 0.4, [(0.001, 1.0)], 380, 2600, 0.05, 0.012) * r.uniform(0.1, 0.5), 1.0)
    return y + conv(lp(pipe, 1800), vault)[:n_of(sec)] * 0.05


def title_drone(r, sec, side):
    """Under the title: two strings nearly in tune, far down, and air."""
    t = times(sec)
    y = np.zeros(n_of(sec))
    for f, a in ((55.0, 0.30), (55.4, 0.30), (82.5, 0.15), (110.7, 0.08)):
        p = 2 * np.pi * (f * t + r.random()) + (0.6 if side else 0)
        y += sum(np.sin(p * h) / h ** 1.6 for h in range(1, 9)) * a
    return y * (0.7 + 0.3 * np.sin(2 * np.pi * t / 13.5)) + norm(bp(white(r, sec), 200, 900) * (1 + drift(r, sec, 0.3, 0.6)).clip(0)) * 0.035


def boss_theme(r, sec, side):
    """The old prototype's fight: a pulse, close strings, blows."""
    t = times(sec)
    pulse = lp((np.sin(2 * np.pi * 1.6 * t) > 0.6) * np.sin(2 * np.pi * 50 * t), 150) * 0.9
    y = np.zeros(n_of(sec))
    for f, a in ((73.4, 0.25), (77.8, 0.2), (110.0, 0.12), (116.5, 0.1)):
        p = 2 * np.pi * (f * t + r.random())
        y += bp(sum(np.sin(p * h + 0.3 * np.sin(2 * np.pi * 4.7 * t)) / h for h in range(1, 14)), 150, 1800) * a
    y = pulse + y * (0.7 + 0.3 * np.sin(2 * np.pi * t / 9.0))
    for b in np.arange(0, sec - 1, 2.5):
        s = panel(r, 0.7, 0.0005, 0.5, 60, 900, 0.06)
        i = n_of(b) if b else 0
        y[i:i + len(s)] += s
    return y


SOUNDS = {
    "door_latch": (3, door_latch, -24), "door_creak": (5, door_creak, -24), "door_slam": (3, door_slam, -15), "door_beat": (5, door_beat, -15.5), "door_locked": (3, door_locked, -21),
    "pickup": (3, pickup, -25), "med_use": (2, med_use, -25), "paper": (3, paper, -29), "case_open": (2, case_open, -24), "case_close": (2, case_close, -24),
    "ui_move": (3, ui_move, -35), "ui_confirm": (2, ui_confirm, -28), "ui_back": (2, ui_back, -30), "ui_deny": (2, ui_deny, -27),
    "amb_street_rain": (1, loop(street_rain), -30, True), "amb_house": (1, loop(house_night), -34, True), "amb_cellar": (1, loop(cellar), -33, True),
    "title_drone": (1, loop(title_drone, 1), -26, True), "boss_theme": (1, loop(boss_theme, 1), -20, True), "save": (1, save, -23),
}
