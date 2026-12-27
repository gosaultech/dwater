# damned_waters/tools/audio/drowned.py
# Purpose: the Drowned. Each of the three has a throat of its own (throat.py) and something living in it:
#   mussel  the office worker: a man's voice worn to gravel, shells grinding on him as he moves
#   eel     the woman in the summer dress: higher, all breath and gargle, and under it a slow wet slither
#   pieter  swollen: a cellar of a voice, slow, half of it water, the skin creaking round the gas in him
# What each says: idle, alert, windup (exactly as long as the lunge takes to come: it climbs until the bite),
# attack, hurt, death (the lungs empty themselves). Every voice is built up the way a film's creature is:
# the throat, a second one an octave under it, the breath, the water in the chest, a mouth that sticks as it
# opens; pressed together and overdriven a little, as close as if you had your ear to it.
from __future__ import annotations

import numpy as np

import dsp
from dsp import ad, body, bp, db, drive, dust, fade, glide, lp, modes, n_of, norm, shape, squash, stick_slip, tap, times, white
from throat import rattle, voice, whisper
from wet import cloth, droplets, slap, splash, spray, squelch, thud

WINDUP = 0.85   # s: core.hpp, EnemyBrain::windup

WHO = {
    "mussel": dict(f0=78, q=0.55, size=1.03, water=0.40, rate=19, breath=0.5, under=0.55, under_db=-7, grit=2.6, mouth=0.10, lung=0.35),
    "eel": dict(f0=148, q=0.52, size=0.90, water=0.60, rate=24, breath=1.6, under=0.50, under_db=-6, grit=2.0, mouth=0.20, lung=0.55),
    "pieter": dict(f0=47, q=0.60, size=1.24, water=0.62, rate=12, breath=0.5, under=0.62, under_db=-5, grit=2.2, mouth=0.15, lung=0.75),
}


def speak(r, who, sec, push, pitch=1.0, a="uh", b="aah", open_=0.4, water=1.0, q=0.0, grit=1.0, breath=1.0, rate=1.0, nose=0.15, mouth=1.0, lung=1.0, heave=1.0):
    """One noise out of one of them. push, pitch, open_, water, rate: numbers, or curves over its length."""
    w = WHO[who]
    # It fights for every bit of it: the push comes in heaves and catches, never as one long note.
    p = np.asarray(push, float) * (1 + heave * (dsp.drift(r, sec, 5.5, 0.55) + dsp.drift(r, sec, 13, 0.30))).clip(0.12, 1.7)[:np.size(push)]
    # two throats, the second an octave or so down and out of step
    y = voice(r, sec, w["f0"] * np.asarray(pitch), p, w["q"] + q, a, b, open_, np.asarray(water) * w["water"], np.asarray(rate) * w["rate"], w["breath"] * breath, nose, w["size"])
    u = voice(r, sec, w["f0"] * w["under"] * np.asarray(pitch) ** 0.7, p, w["q"] + q - 0.06, "growl", b, open_, np.asarray(water) * w["water"] * 0.7, np.asarray(rate) * w["rate"] * 0.7, w["breath"], nose, w["size"] * 1.12)
    air = whisper(r, sec, p, a, b, open_, np.asarray(water) * w["water"], np.asarray(rate) * w["rate"], size=w["size"])
    y = norm(y) + norm(u) * db(w["under_db"]) + norm(lp(air, 4200)) * 0.11 * w["breath"] * breath + norm(rattle(r, sec, p)) * 0.30 * w["lung"] * lung
    # the mouth: it sticks as it opens
    n = n_of(sec)
    op = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, max(2, np.size(open_))), np.broadcast_to(np.asarray(open_, float), (max(2, np.size(open_)),)) if np.ndim(open_) == 0 else open_)
    pull = np.abs(np.gradient(op)) * dsp.SR * 0.12 + 0.05 * np.interp(np.linspace(0, 1, n), np.linspace(0, 1, p.size), p)
    y += norm(squelch(r, pull.clip(0, 1), 700, 2600, 120, 4.5, 0.1)) * w["mouth"] * mouth
    y = squash(y, -24, 2.6, 0.004, 0.09)
    y = drive(dsp.unit(y), w["grit"] * grit)
    y = dsp.peak(dsp.hp(y, 58), 420, 5.0, 0.6)
    y = lp(dsp.shelf(y, 1900 if who != "eel" else 2600, -9), 7500, 1)
    if who == "pieter":          # a barrel of a chest under it, with its overtones so a phone has them too
        return dsp.heft(dsp.shelf(y, 170, 10, high=False), 0.35, 130)
    return dsp.hp(y, 125) if who == "eel" else dsp.shelf(y, 150, -6, high=False)       # (his is all gravel, no cellar)


def idle(who):
    def make(r, k):
        slow = {"mussel": 1.0, "eel": 0.95, "pieter": 1.35}[who]
        sec = r.uniform(1.5, 2.3) * slow
        kind = k % 5
        if kind == 0:        # a long groan let out of a shut mouth that falls open
            push = shape(sec, [(0, 0), (sec * 0.18, 0.62), (sec * 0.6, 0.5), (sec, 0)])
            y = speak(r, who, sec, push, shape(sec, [(0, 0.92), (sec * 0.3, 1.05), (sec, 0.78)]), "shut", "uh", shape(sec, [(0, 0.1), (sec * 0.45, 0.5), (sec, 0.8)]), nose=0.5)
        elif kind == 1:      # a breath dragged in through water, then half a moan
            push = shape(sec, [(0, 0), (sec * 0.10, 0.55), (sec * 0.33, 0.35), (sec * 0.40, 0.05), (sec * 0.52, 0.7), (sec * 0.72, 0.5), (sec, 0)])
            rest = shape(sec, [(0, 0), (sec * 0.40, 0.0), (sec * 0.45, 1), (sec, 1)])
            y = speak(r, who, sec, push * rest, shape(sec, [(0, 1.1), (sec, 0.8)]), "uh", "ooh", 0.5)
            gasp = whisper(r, sec, push * (1 - rest), "retch", "uh", 0.4, 0.75, 22, size=WHO[who]["size"])
            y = y + norm(gasp) * 0.13 + norm(rattle(r, sec, push * (1 - rest), 110)) * 0.05
        elif kind == 2:      # fry: hardly a voice, a door on a slow hinge
            push = shape(sec, [(0, 0), (sec * 0.2, 0.42), (sec * 0.8, 0.36), (sec, 0)])
            y = speak(r, who, sec, push, shape(sec, [(0, 0.55), (sec * 0.5, 0.42), (sec, 0.32)]), "uh", "growl", 0.6, 0.6, q=-0.1, breath=1.6)
        elif kind == 3:      # two short ones, like someone trying to say something
            push = shape(sec, [(0, 0), (sec * 0.08, 0.7), (sec * 0.26, 0.4), (sec * 0.36, 0.06), (sec * 0.48, 0.72), (sec * 0.7, 0.45), (sec, 0)])
            y = speak(r, who, sec, push, shape(sec, [(0, 1.0), (sec * 0.3, 0.85), (sec * 0.45, 1.12), (sec, 0.75)]), "ooh", "aah", shape(sec, [(0, 0.1), (sec * 0.2, 0.55), (sec * 0.36, 0.1), (sec * 0.6, 0.6), (sec, 0.2)]))
        else:                # the water in it, being cleared and never clearing
            push = shape(sec, [(0, 0), (sec * 0.15, 0.7), (sec * 0.35, 0.45), (sec * 0.55, 0.75), (sec * 0.8, 0.3), (sec, 0)])
            y = speak(r, who, sec, push, shape(sec, [(0, 0.8), (sec, 0.62)]), "retch", "uh", 0.4, 1.5, lung=1.6)
        return fade(y, 0.02, 0.15)
    return make


def alert(who):
    def make(r, k):
        """It hears him: the head comes up, air is dragged in, and it lets him know."""
        sec = 1.35 * {"mussel": 1.0, "eel": 0.95, "pieter": 1.2}[who]
        g = 0.24 * sec
        push = shape(sec, [(0, 0), (g, 0), (g + 0.07, 0.95), (sec * 0.62, 0.8), (sec, 0)])
        y = speak(r, who, sec, push, shape(sec, [(0, 0.8), (g, 0.85), (g + 0.25, r.uniform(1.15, 1.4)), (sec, 0.85)]), "growl", "aah", shape(sec, [(0, 0.2), (g, 0.3), (g + 0.2, 0.95), (sec, 0.5)]), 1.1, grit=1.3)
        gasp = whisper(r, sec, shape(sec, [(0, 0), (g * 0.6, 0.9), (g * 0.98, 0.5), (g * 1.05, 0), (sec, 0)]), "retch", "eeh", 0.4, 0.7, 26, size=WHO[who]["size"])
        return fade(y + norm(gasp) * 0.15 * (gasp != 0), 0.004, 0.18)
    return make


def windup(who):
    def make(r, k):
        """The tell. It climbs from the bottom of the chest to the bite, and stops where the bite is."""
        sec = WINDUP
        push = shape(sec, [(0, 0.25), (0.08, 0.5), (sec * 0.75, 0.92), (sec - 0.03, 1.0), (sec, 0.7)])
        rise = r.uniform(1.55, 1.8)
        y = speak(r, who, sec, push, shape(sec, [(0, 0.62), (sec * 0.5, 0.95), (sec, rise)]), "growl", "aah", shape(sec, [(0, 0.05), (sec * 0.6, 0.6), (sec, 1.0)]), shape(sec, [(0, 1.3), (sec, 0.6)]),
                  q=-0.04, grit=1.6, heave=0.45, rate=shape(sec, [(0, 0.8), (sec, 1.7)]))
        return fade(y * shape(sec, [(0, 0.35), (sec * 0.5, 0.62), (sec * 0.93, 1.0), (sec, 0.9)]), 0.01, 0.03)
    return make


def attack(who):
    def make(r, k):
        """The lunge: everything in the lungs at once, and the wet that comes with it."""
        sec = r.uniform(0.62, 0.78)
        push = shape(sec, [(0, 0.7), (0.012, 1.15), (0.22, 1.0), (0.42, 0.5), (sec, 0)])
        y = speak(r, who, sec, push, shape(sec, [(0, 1.7), (0.12, 1.5), (sec, 0.8)]), "growl", "aah", shape(sec, [(0, 0.8), (0.1, 1.0), (0.4, 0.5), (sec, 0.1)]), 0.8, q=-0.08, grit=2.0, breath=1.8)
        return fade(y + spray(r, sec, ad(sec, 0.006, 0.07), 1200, 7000) * 0.10, 0.001, 0.14)
    return make


def hurt(who):
    def make(r, k):
        """Knocked out of it: a cough with half a litre of canal behind it."""
        sec = r.uniform(0.55, 0.85)
        push = shape(sec, [(0, 0.9), (0.008, 1.2), (0.10, 0.75), (0.20, r.uniform(0.15, 0.5)), (0.30, r.uniform(0.4, 0.8)), (sec, 0)])
        y = speak(r, who, sec, push, shape(sec, [(0, r.uniform(1.4, 1.9)), (0.12, 1.1), (sec, 0.7)]), "retch", "aah", shape(sec, [(0, 0.9), (0.15, 0.5), (sec, 0.3)]), 1.4, q=-0.06, grit=1.5, lung=1.5)
        spill = shape(sec, [(0, 0), (0.05, 1), (0.2, 0.4), (sec, 0)])
        y += norm(squelch(r, spill, 420, 1900, 240, 3.2, 0.4)) * 0.10 + droplets(r, sec, spill * 420, 1000, 5000) * 0.22
        return fade(y, 0.001, 0.12)
    return make


def death(who):
    def make(r, k):
        """The last of the air, and after it all the water. It gets slower, and then it's only running out."""
        sec = r.uniform(2.7, 3.3) * (1.15 if who == "pieter" else 1.0)
        push = shape(sec, [(0, 0.9), (0.02, 1.0), (sec * 0.22, 0.7), (sec * 0.45, 0.45), (sec * 0.62, 0.22), (sec * 0.72, 0.0), (sec, 0)])
        y = speak(r, who, sec, push, shape(sec, [(0, 1.45), (sec * 0.15, 1.1), (sec * 0.45, 0.72), (sec * 0.7, 0.4), (sec, 0.35)]), "aah", "retch", shape(sec, [(0, 0.1), (sec * 0.5, 0.6), (sec, 0.9)]),
                  shape(sec, [(0, 0.8), (sec * 0.4, 1.4), (sec, 1.6)]), heave=0.7, q=-0.05, grit=1.3, rate=shape(sec, [(0, 1.3), (sec * 0.4, 0.8), (sec * 0.7, 0.35), (sec, 0.3)]), lung=1.6)
        pour = shape(sec, [(0, 0), (sec * 0.25, 0.1), (sec * 0.42, 0.8), (sec * 0.6, 0.55), (sec * 0.85, 0.12), (sec, 0)])
        y += norm(squelch(r, pour, 260, 1100, 95, 3.4, 0.7)) * 0.055 + droplets(r, sec, pour * 380, 900, 4200) * 0.10
        end = shape(sec, [(0, 0), (sec * 0.68, 0), (sec * 0.72, 0.5), (sec * 0.92, 0.3), (sec, 0)])      # the rattle left in it
        y += norm(rattle(r, sec, end, 42, 140, 620)) * 0.018 * (end > 0)
        return fade(y, 0.002, 0.4)
    return make


# ── What lives in them ──
def shells(r, k):
    """Mussels, a coat of them, grinding as he turns: chalk on chalk, a few of them snapping shut."""
    sec = r.uniform(0.38, 0.62)
    v = shape(sec, [(0, 0), (sec * 0.2, 1), (sec * 0.45, r.uniform(0.2, 0.5)), (sec * 0.7, r.uniform(0.5, 1)), (sec, 0)])
    y = np.zeros(n_of(sec))
    for _ in range(4):
        f, d, a = body(r, 9, 1500, 8200, 0.0024, 0.0009, -0.15)
        y += norm(modes(stick_slip(r, v * r.uniform(0.6, 1.2), r.uniform(60, 160), 0.95) * (0.3 + v), f, d, a)) * r.uniform(0.5, 1)
    y += norm(bp(white(r, sec), 1800, 6500) * v ** 2 * (1 + dsp.drift(r, sec, 60, 0.9)).clip(0)) * 0.35
    for t in r.uniform(0.02, sec * 0.8, int(r.integers(2, 5))):
        f, d, a = body(r, 6, 1300, 5200, 0.004, 0.0015, -0.3)
        y += dsp.unit(modes(tap(sec, 0.00012, t) + tap(sec, 0.0001, t + r.uniform(0.004, 0.011), 0.5), f, d, a)) * r.uniform(1.5, 4.0)
    return fade(y + norm(squelch(r, v * 0.7, 400, 1600, 120, 3.5, 0.5)) * 0.45, 0.004, 0.08)


def eels(r, k):
    """Something long turning over in something wet. No edges to it, and it doesn't stop when she does."""
    sec = r.uniform(0.6, 0.95)
    n = n_of(sec)
    v = shape(sec, [(0, 0), (sec * 0.3, 0.8), (sec * 0.55, 0.45), (sec * 0.75, 1.0), (sec, 0)])
    y = np.zeros(n)
    for _ in range(3):      # each its own pocket of slime, opening and closing slowly
        c = np.exp(np.log(700) + dsp.drift(r, sec, 5, 0.9)[:n])
        flutter = 0.55 + 0.45 * np.abs(dsp.drift(r, sec, 38, 1.0)[:n])
        y += norm(glide(bp(white(r, sec), 200, 6000), c * r.uniform(0.7, 2.0), 3.6)) * flutter * v
    suck = np.zeros(n)
    for t in r.uniform(0.05, sec * 0.8, int(r.integers(2, 4))):
        suck += np.exp(-((times(sec) - t) / r.uniform(0.012, 0.03)) ** 2)
    y += norm(squelch(r, suck.clip(0, 1), 500, 2600, 260, 5.0, 0.2)) * 0.9
    return fade(y, 0.02, 0.12)


def bloat(r, k):
    """Pieter shifting his weight: tight skin, gas, a bellyful going from one side to the other."""
    sec = r.uniform(0.7, 1.05)
    v = shape(sec, [(0, 0), (sec * 0.25, 0.9), (sec * 0.5, 0.3), (sec * 0.72, 0.7), (sec, 0)])
    creak = modes(stick_slip(r, v, 62, 0.45) * v, *body(r, 8, 210, 1100, 0.011, 0.004, -0.5))
    slosh = glide(white(r, sec), 190 + 130 * dsp.drift(r, sec, 5, 1.0), 1.8) * np.roll(v, n_of(0.06))
    y = norm(creak) * 0.7 + norm(slosh) * 0.8 + norm(squelch(r, v, 240, 900, 90, 3.6, 0.9)) * 0.7
    return fade(y, 0.01, 0.15)


# ── Its feet ──
FLOORS = ("marble", "wood", "cobble", "water")


def drag(floor):
    def make(r, k):
        """A foot that doesn't lift: it's hauled along, then the whole weight comes down flat and wet."""
        from him import boards
        sec = 0.62
        n = n_of(sec)
        at = r.uniform(0.0, 0.004)        # (the weight is on the frame the foot comes down; the haul is the other leg after it)
        fall = slap(r, sec, 0.45, 0.013) * 0.8 + thud(r, sec, 108, 50, 0.05, 1.3) * 1.0
        haul = shape(sec, [(0, 0), (0.12, 0), (0.24, r.uniform(0.5, 0.9)), (0.42, r.uniform(0.3, 0.7)), (0.56, 0)])
        if floor == "water":
            y = lp(fall, 700) * 0.6 + splash(r, sec, 0.75, 0.5) * 0.9
            y += norm(glide(white(r, sec), 380 + 420 * haul, 1.0) * haul) * 0.20 + droplets(r, sec, haul * 500, 900, 4500) * 0.4
        else:
            wet = squelch(r, haul, 380, 1700, 170, 3.2, 0.4)
            scrape = norm(bp(white(r, sec), 500 if floor == "wood" else 900, 3600) * haul * (1 + dsp.drift(r, sec, 55, 0.8)).clip(0)) * (0.10 if floor != "cobble" else 0.16)
            y = fall + norm(wet) * 0.13 + scrape + spray(r, sec, ad(sec, 0.002, 0.02), 1500, 7000) * 0.06
            if floor == "wood":
                y += boards(r, sec, at, 1.0) * 0.55
        return fade(y[:n], 0, 0.1)
    return make


def crawl(floor):
    def make(r, k):
        """An open hand slapped down, the fingers taking hold, and what's left of it dragged up after."""
        sec = 0.95
        pull = shape(sec, [(0, 0), (0.06, 0.1), (0.2, 0.9), (0.55, 0.7), (0.85, 0)])
        y = slap(r, sec, 0.8, 0.009) * 0.9 + thud(r, sec, 170, 85, 0.028) * 0.5
        if floor == "water":
            y = y * 0.5 + splash(r, sec, 0.6, 0.8) * 0.8 + norm(glide(white(r, sec), 320 + 300 * pull, 1.0) * pull) * 0.22
        else:
            y += norm(squelch(r, pull, 260, 1300, 130, 3.2, 1.0)) * 0.20 + norm(lp(white(r, sec), 900) * pull * (1 + dsp.drift(r, sec, 24, 0.8)).clip(0)) * 0.10
            y += norm(bp(white(r, sec), 800, 4200) * pull) * (0.05 if floor == "wood" else 0.07)
            nails = modes(dust(r, sec, 38 * pull), *body(r, 6, 1800, 6000, 0.003, 0.001))
            y += norm(nails) * 0.05
        return fade(y, 0, 0.15)
    return make


SOUNDS = {}
for _w in WHO:
    SOUNDS[f"{_w}_idle"] = (5, idle(_w), -24)
    SOUNDS[f"{_w}_alert"] = (3, alert(_w), -18)
    SOUNDS[f"{_w}_windup"] = (3, windup(_w), -15.5)
    SOUNDS[f"{_w}_attack"] = (3, attack(_w), -14.5)
    SOUNDS[f"{_w}_hurt"] = (5, hurt(_w), -17)
    SOUNDS[f"{_w}_death"] = (3, death(_w), -16)
SOUNDS["mussel_move"] = (6, shells, -29)
SOUNDS["eel_move"] = (6, eels, -29)
SOUNDS["pieter_move"] = (6, bloat, -28)
for _f in FLOORS:
    SOUNDS[f"drag_{_f}"] = (6, drag(_f), -23)
    SOUNDS[f"crawl_{_f}"] = (5, crawl(_f), -22)
