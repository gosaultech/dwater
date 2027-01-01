# damned_waters/tools/audio/him.py
# Purpose: the man himself: his boots on every floor, his wet shell and webbing moving, his breath, and
# what it does to him to be hit. A step is a heel (a dull push of eighty kilos through rubber, short), the
# foot rolling over grit, and the ball coming down after it; what the floor does with that is the floor's
# business: marble answers with a dry tick, boards with a note and the hollow under them, setts with grit,
# water with a slap and a wash. A running step isn't a walk played faster: both ends of the foot land
# almost together, with two to three times the weight, and the sole tears at the floor as it leaves.
#
# ELI5: drop a sack of potatoes, then a slipper, then drag the slipper an inch.
from __future__ import annotations

import numpy as np

import dsp
from dsp import ad, body, bp, db, drive, dust, fade, glide, hp, lp, modes, n_of, norm, shape, stick_slip, tap, times, unit, white
from throat import voice, whisper
from wet import cloth, droplets, film_step, slap, splash, spray, squelch, thud

FLOORS = ("marble", "wood", "cobble", "water")


# ── Boots ──
def boards(r, sec, at, k):
    """What a wooden floor says to a weight: the planks and the hollow under them."""
    f, d, a = body(r, 13, 72, 640, 0.045, 0.013, -0.55)
    x = tap(sec, 0.0042, at) + tap(sec, 0.0016, at + 0.0008, 0.35)
    return unit(modes(x, f, d, a)) * k


def weight(r, sec, at, k, heavy):
    """Eighty kilos arriving: felt more than heard, over in a twentieth of a second."""
    since = (times(sec) - at).clip(0)
    on = times(sec) >= at
    f = (46 if heavy else 54) + (66 if heavy else 52) * np.exp(-since / 0.012)
    y = np.sin(2 * np.pi * np.cumsum(f * on) / dsp.SR) * on * (1 - np.exp(-since / 0.0018)) * np.exp(-since / (0.021 if heavy else 0.015)) * 0.8
    y += norm(bp(white(r, sec), 60, 260, 1)) * on * np.exp(-since / (0.022 if heavy else 0.015)) * 0.5      # (two swings and it's gone: a man, not a drum)
    return dsp.heft(drive(y, 1.6), 0.60) * k


def sole(r, sec, at, k, hard):
    """Rubber on something: `hard` how much of a tick the floor gives it (marble 1, boards 0.5)."""
    since = (times(sec) - at).clip(0)
    on = times(sec) >= at
    y = norm(bp(white(r, sec), 230, 1000, 1)) * on * np.exp(-since / 0.0085)
    y += norm(bp(white(r, sec), 1000, 3200, 1)) * on * np.exp(-since / 0.0042) * 0.75 * hard
    y += norm(bp(white(r, sec), 3200, 9000, 1)) * on * np.exp(-since / 0.0018) * 0.45 * hard ** 1.5
    return y * k


def grind(r, sec, at, long, k, lo, hi, grit):
    """The sole turning on what's lying there: sand, plaster, silt. grit: how much of it."""
    u = ((times(sec) - at) / long)
    v = np.where((u > 0) & (u < 1), np.sin(np.pi * u.clip(0, 1)) ** 0.8, 0.0)
    y = norm(bp(white(r, sec), lo, hi, 1) * v * (1 + dsp.drift(r, sec, 70, 0.8)).clip(0)) * 0.55
    grains = modes(dust(r, sec, 1500 * v * grit + 1e-9, 1.1), *body(r, 9, 1700, 8500, 0.0018, 0.0007, -0.1))
    return (y + (norm(grains) * 0.6 * grit if np.any(grains) else 0)) * k


def step(floor, run):
    def make(r, k):
        sec = 0.42 if not run else 0.46
        toe = r.uniform(0.085, 0.125) if not run else r.uniform(0.020, 0.036)    # the ball of the foot, after the heel
        off = toe + (r.uniform(0.10, 0.14) if not run else r.uniform(0.085, 0.115))   # ... and pushing away
        heel_k, toe_k = (1.0, r.uniform(0.38, 0.55)) if not run else (1.0, r.uniform(0.75, 0.95))
        hard = {"marble": 1.0, "wood": 0.5, "cobble": 0.75, "water": 0.25}[floor]
        y = weight(r, sec, 0.0004, 1.0 * (1.25 if run else 0.95), run) + weight(r, sec, toe, toe_k * (0.8 if run else 0.45), run)
        y += (sole(r, sec, 0.0004, heel_k, hard) + sole(r, sec, toe, toe_k, hard * 0.8)) * (0.80 if run else 0.70)
        if floor == "marble":
            f, d, a = body(r, 9, 620, 3800, 0.0085, 0.0028, -0.45)
            y += (unit(modes(tap(sec, 0.0011, 0.0004) + tap(sec, 0.0014, toe, toe_k * 0.6), f, d, a))) * 0.42
            y += grind(r, sec, toe * 0.4, off, 0.075 if not run else 0.085, 1300, 6500, 0.35)
        elif floor == "wood":
            y += boards(r, sec, 0.0004, 0.95 if run else 0.8) + boards(r, sec, toe, toe_k * 0.5)
            y += grind(r, sec, toe * 0.5, off, 0.06, 700, 4200, 0.2)
            if k % 3 == 0:      # one board in three complains
                v = shape(sec, [(0, 0), (toe * 0.6, 0.2), (toe + 0.05, 1.0), (off + 0.06, 0.5), (sec, 0)])
                y += norm(modes(stick_slip(r, v, r.uniform(150, 240), 0.12) * v, *body(r, 7, 380, 1900, 0.009, 0.004, -0.3))) * 0.055
        elif floor == "cobble":
            f, d, a = body(r, 8, 480, 2600, 0.006, 0.002, -0.4)
            y += unit(modes(tap(sec, 0.0014, 0.0004) + tap(sec, 0.0017, toe, toe_k * 0.7), f, d, a)) * 0.34
            y += grind(r, sec, 0.004, off * 0.95, 0.085 if not run else 0.11, 1100, 7000, 1.0)
            y += grind(r, sec, off, 0.075, 0.055 if run else 0.03, 1500, 7000, 1.0)
        else:                   # to the ankle: the boot goes through it to the floor, shoves it aside, and comes out pouring
            y = lp(y, 520) * 0.85
            y += splash(r, sec, 0.95 if run else 0.62, 1.9 if run else 1.4) * (0.70 if run else 0.52)
            u = shape(sec, [(0, 0.1), (0.05, 0.6), (toe + 0.05, 1.0), (off + 0.05, 0.6), (sec - 0.03, 0)])
            y += norm(glide(white(r, sec), 330 + 520 * u, 0.9) * u) * 0.16 + droplets(r, sec, u * (900 if run else 560), 1000, 6500) * 0.32
        if run and floor != "water":     # the sole tears away
            y += grind(r, sec, off, 0.055, 0.055, 900, 5200, 0.4)
        y = dsp.squash(y, -18, 1.7, 0.002, 0.05)
        return fade(y, 0, 0.09)
    return make


# ── Gear ──
def gear(run):
    def make(r, k):
        """The shell, soaked; the webbing; a buckle or two; the pack a beat behind him."""
        sec = 0.44 if run else 0.40
        peak = r.uniform(0.07, 0.11)
        env = shape(sec, [(0, 0.1), (peak, 1.0), (peak + 0.10, 0.35), (peak + 0.18, 0.55 if run else 0.25), (sec, 0)])
        y = cloth(r, sec, env, 0.55) * 0.6
        lag = r.uniform(0.045, 0.075)
        on = (times(sec) - lag).clip(0)
        y += norm(bp(white(r, sec), 95, 520, 1)) * (times(sec) >= lag) * np.exp(-on / (0.030 if run else 0.020)) * (0.85 if run else 0.4)
        for t in lag + np.sort(r.exponential(0.035, 4 if run else 2)):
            if t < sec - 0.06:
                y += unit(modes(tap(sec, 0.00016, t), *body(r, 9, 1500, 7800, 0.0045, 0.0014, 0.0))) * r.uniform(0.25, 0.9) * (0.75 if run else 0.4)
        return fade(y, 0.003, 0.09)
    return make


def dodge(r, k):
    """The push off, everything he wears catching up with him, the air going past."""
    sec = 0.52
    t = times(sec)
    rush = np.exp(-((t - 0.11) / 0.07) ** 2)
    y = norm(glide(white(r, sec), 260 + 620 * rush, 0.8) * rush) * 0.55 + cloth(r, sec, shape(sec, [(0, 0.8), (0.07, 1), (0.2, 0.5), (0.32, 0.8), (sec, 0)]), 0.55) * 0.55
    return fade(y + weight(r, sec, 0.0004, 0.7, False) + grind(r, sec, 0.002, 0.075, 0.38, 900, 5200, 0.6), 0, 0.12)


def perfect(r, k):
    """It goes past his face: the whole of it, slowed down. Air sucked away, and one beat of his own heart."""
    sec = 1.5
    t = times(sec)
    suck = np.exp(-((t - 0.16) / 0.09) ** 2)
    y = norm(glide(white(r, sec), 180 + 2300 * np.clip(t / 0.18, 0, 1) ** 2.5 * (t < 0.2) + 500 * (t >= 0.2), 1.4) * suck) * 0.45
    y += norm(lp(white(r, sec), 240, 4) * ad(sec, 0.12, 0.34, 0.05)) * 0.35
    for at, g in ((0.22, 1.0), (0.40, 0.6)):
        beat = thud(r, sec - at, 74, 40, 0.10, 1.2)
        y[len(y) - len(beat):] += beat * g * 0.9
    return fade(y, 0.004, 0.4)


# ── Breath and pain: a man's, fifteen fathoms from a monster's ──
def breath(way, hurt):
    def make(r, k):
        sec = r.uniform(0.62, 0.80) if way == "in" else r.uniform(0.70, 0.95)
        if hurt:
            sec *= 1.1
        top = r.uniform(0.28, 0.42) if way == "in" else r.uniform(0.10, 0.18)
        push = shape(sec, [(0, 0), (sec * top, 1.0), (sec * (top + 0.25), 0.72), (sec, 0)])
        shake = (1 + dsp.drift(r, sec, 11, 0.5)).clip(0.2) if hurt else 1.0
        a, b = ("eeh", "uh") if way == "in" else ("uh", "aah")
        y = norm(whisper(r, sec, push * shake, a, b, r.uniform(0.35, 0.6), 0.10 if hurt else 0.0, 30, 500 if way == "in" else 350, 7500, nose=0.5)) * 0.9
        if hurt:        # it catches, and there's a bit of voice in it he didn't mean
            v = voice(r, sec, 118 if way == "out" else 175, push * 0.34 * shape(sec, [(0, 0), (sec * 0.25, 1), (sec * 0.7, 0.4), (sec, 0)]), 0.92, a, b, 0.4, 0.0, breath=2.2, nose=0.5, chest=0.4)
            y += norm(v) * (0.30 if way == "out" else 0.12)
        return fade(y, 0.02, 0.12)
    return make


def him_hurt(r, k):
    """Knocked out of him: the glottis slams, the breath goes, the teeth stay shut."""
    sec = r.uniform(0.36, 0.52)
    push = shape(sec, [(0, 0.5), (0.02, 1.0), (0.10, 0.75), (0.20, 0.35), (sec, 0)])
    y = voice(r, sec, shape(sec, [(0, r.uniform(150, 185)), (0.06, r.uniform(165, 200)), (sec, 98)]), push, 0.80, "uh", "aah", shape(sec, [(0, 0.35), (0.08, 0.6), (sec, 0.15)]), 0.05, breath=1.6, nose=0.35, chest=0.8)
    air = whisper(r, sec, push, "uh", "aah", 0.5, 0.0, nose=0.3)
    y = norm(y) + norm(air) * 0.42
    return fade(drive(dsp.unit(y), 1.7) + bp(white(r, sec), 700, 4000) * ad(sec, 0.0005, 0.004) * 0.06, 0.002, 0.10)


def him_death(r, k):
    """A last breath out that keeps going, and one in that doesn't come."""
    sec = 2.3
    push = shape(sec, [(0, 0.6), (0.03, 1.0), (0.35, 0.6), (0.95, 0.25), (1.15, 0.0), (1.42, 0.35), (1.62, 0.12), (1.8, 0), (sec, 0)])
    v = push * (times(sec) < 1.15)
    y = norm(voice(r, sec, shape(sec, [(0, 165), (0.3, 120), (1.1, 82), (sec, 80)]), v, 0.72, "aah", "uh", shape(sec, [(0, 0.1), (1.1, 0.9), (sec, 1)]), shape(sec, [(0, 0.1), (1.1, 0.6), (sec, 0.6)]), 14, breath=2.0, nose=0.3))
    y += norm(whisper(r, sec, push, "uh", "eeh", 0.4, shape(sec, [(0, 0.1), (1.3, 0.5), (sec, 0.6)]), 18, nose=0.4)) * 0.45
    return fade(y, 0.002, 0.3)


def him_gasp(r, k):
    """Hands on him out of nowhere: all his breath in at once, and a yelp on the end of it."""
    sec = r.uniform(0.50, 0.62)
    air = norm(whisper(r, sec, shape(sec, [(0, 0.2), (0.05, 1.0), (0.17, 0.7), (0.23, 0), (sec, 0)]), "eeh", "uh", 0.3, 0.0, 20, 500, 7500, nose=0.3))
    push = shape(sec, [(0, 0), (0.19, 0), (0.22, 1.0), (0.33, 0.7), (sec, 0)])
    yelp = norm(voice(r, sec, shape(sec, [(0, 190), (0.22, r.uniform(215, 245)), (0.30, r.uniform(250, 285)), (sec, 150)]), push, 0.82, "uh", "aah", shape(sec, [(0, 0.3), (0.28, 0.9), (sec, 0.4)]), 0.03, breath=1.5, nose=0.2, chest=0.5))
    return fade(air * 0.55 + yelp, 0.004, 0.10)


def him_strain(r, k):
    """Pushing with everything, his teeth shut: a grunt held in and let go."""
    sec = r.uniform(0.34, 0.50)
    push = shape(sec, [(0, 0.1), (0.05, 0.8), (sec * 0.6, 1.0), (sec * 0.8, 0.5), (sec, 0)])
    shake = (1 + dsp.drift(r, sec, 14, 0.35)).clip(0.3)
    y = norm(voice(r, sec, shape(sec, [(0, r.uniform(115, 135)), (sec * 0.6, r.uniform(150, 185)), (sec, 110)]), push * shake, 0.66, "eeh", "uh", 0.35, 0.03, breath=1.1, nose=0.6, tight=1.4, chest=0.8))
    y += norm(whisper(r, sec, shape(sec, [(0, 0), (sec * 0.7, 0.2), (sec * 0.82, 1), (sec, 0)]), "uh", "aah", 0.5, 0.0, nose=0.3)) * 0.4
    return fade(y, 0.006, 0.08)


def him_scream(r, k):
    """Teeth in him: up as high as it goes, breaking, and down into a groan."""
    sec = r.uniform(0.95, 1.15)
    push = shape(sec, [(0, 0.5), (0.03, 1.0), (0.42, 0.95), (0.62, 0.55), (sec, 0)])
    high = r.uniform(300, 345)
    f0 = shape(sec, [(0, 210), (0.07, high), (0.36, high * 0.94), (0.60, 190), (sec, 105)])
    y = voice(r, sec, f0, push, shape(sec, [(0, 0.85), (0.25, 0.60), (sec, 0.7)]), "aah", "uh", shape(sec, [(0, 0), (0.45, 0.15), (sec, 0.9)]), 0.06, breath=1.3, nose=0.1, tight=1.3, chest=0.6)
    return fade(drive(dsp.unit(y), 2.0), 0.002, 0.16)


def him_roar(r, k):
    """Enough: up out of his chest as his head goes forward."""
    sec = r.uniform(0.44, 0.56)
    push = shape(sec, [(0, 0.15), (0.14, 0.6), (0.24, 1.0), (0.34, 0.8), (sec, 0)])
    y = voice(r, sec, shape(sec, [(0, 105), (0.14, 130), (0.26, r.uniform(185, 210)), (sec, 112)]), push, 0.58, "uh", "aah", shape(sec, [(0, 0.1), (0.25, 1.0), (sec, 0.3)]), 0.04, breath=1.0, nose=0.2, tight=1.4, chest=1.0)
    return fade(drive(dsp.unit(y), 2.2), 0.006, 0.10)


def him_fall(r, k):
    """The knees, the hip and the pack, the gun out of his hand."""
    sec = 1.1
    y = np.zeros(n_of(sec))
    for at, g, f0 in ((0.0, 1.0, 118), (0.11, 0.8, 140), (0.26, 0.4, 180)):
        s = thud(r, 0.4, f0, 46, 0.08, 1.4) + slap(r, 0.4, 0.4, 0.010) * 0.22
        y[n_of(at):n_of(at) + len(s)] += s * g
    y += cloth(r, sec, shape(sec, [(0, 1), (0.15, 0.9), (0.4, 0.3), (0.7, 0)]), 0.6) * 0.4
    from guns import struck
    y += struck(r, sec, [(0.30, 0.55), (0.335, 0.25), (0.45, 0.22), (0.53, 0.1)], 900, 6500, 0.014, 0.004) * 0.45
    return fade(y, 0, 0.2)


SOUNDS = {
    "gear_walk": (8, gear(False), -36), "gear_run": (8, gear(True), -29),
    "dodge": (4, dodge, -22), "perfect_dodge": (2, perfect, -19),
    "breath_in": (5, breath("in", False), -32), "breath_out": (5, breath("out", False), -31),
    "breath_hurt_in": (5, breath("in", True), -30), "breath_hurt_out": (5, breath("out", True), -28),
    "him_hurt": (5, him_hurt, -18), "him_death": (2, him_death, -19),
    "him_gasp": (4, him_gasp, -19), "him_strain": (5, him_strain, -22), "him_scream": (3, him_scream, -16), "him_roar": (3, him_roar, -17),
    "him_fall": (2, him_fall, -17),
}
for _f in FLOORS:
    SOUNDS[f"step_{_f}_walk"] = (8, step(_f, False), -24.5)
    SOUNDS[f"step_{_f}_run"] = (8, step(_f, True), -20.5)
