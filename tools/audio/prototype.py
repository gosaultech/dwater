# damned_waters/tools/audio/prototype.py
# Purpose: the names the Godot prototype in game/ still asks for, one file each, made of the same recipes as
# the engine's sounds: whole shots laid flat, one groan, one step; its cellar child (the crawler) and its
# boss, which the engine hasn't met yet. (The engine's loader leaves these files alone.)
from __future__ import annotations

import numpy as np

import dsp
from dsp import ad, body, db, dust, fade, lp, modes, n_of, norm, shape, stick_slip, times, unit, white
import drowned, guns, him, house, wet
from throat import voice, whisper


def lay(*parts):
    """(ms, signal, dB) on one track; each brought to the loudness it has in the engine first."""
    parts = [(at, x if x.ndim == 1 else x.mean(axis=1), g) for at, x, g in parts]
    y = np.zeros(max(n_of(at / 1000) + len(x) for at, x, _ in parts))
    for at, x, g in parts:
        i = n_of(at / 1000) if at else 0
        y[i:i + len(x)] += x * db(g - dsp.loudness(x))
    return fade(y, 0, 0.05)


def shot(big):
    def make(r, k):
        return lay((0, (guns.shotgun_sear if big else guns.pistol_sear)(r, 0), -24), (5, guns.crack(r, big), -10), (5, guns.chest(r, big), -10), (5, guns.thump(r, big), -12),
                   (14, guns.tail(r, big, "hall"), -12))
    return make


def reload_(r, k):
    return lay((0, guns.mag_out(r, 0), -21), (430, guns.mag_in(r, 0), -19), (760, guns.slide_release(r, 0), -19))


def shotgun_reload(r, k):
    return lay((100, guns.shell_push(r, 0), -25), (220, guns.shell_insert(r, 0), -21), (640, guns.shell_push(r, 0), -25), (760, guns.shell_insert(r, 0), -21),
               (1200, guns.pump_slide(r, 0), -22), (1310, guns.pump_back(r, 0), -18), (1480, guns.pump_slide(r, 0), -22), (1600, guns.pump_home(r, 0), -17))


def shotgun_pump(r, k):
    return lay((0, guns.pump_slide(r, 0), -22), (120, guns.pump_back(r, 0), -18), (150, guns.pump_slide(r, 0), -22), (270, guns.pump_home(r, 0), -17))


def hit(r, k):
    return lay((2, wet.flesh_slap(r, 0), -18), (4, wet.flesh_thud(r, 0), -17), (40, wet.flesh_tear(r, 0), -19))


def skitter(r, k):
    """The cellar child: nails and knuckles, too many of them."""
    sec = 0.42
    y = np.zeros(n_of(sec))
    for t in np.sort(r.uniform(0, 0.33, 11)):
        y += modes(dsp.tap(sec, 0.00012, t), *body(r, 7, 1500, 7200, 0.0035, 0.0012, 0.0)) * r.uniform(0.3, 1)
        y += modes(dsp.tap(sec, 0.0015, t), *body(r, 4, 220, 700, 0.008, 0.004)) * r.uniform(0.2, 0.7)
    return fade(y, 0, 0.05)


def screech(r, k):
    """A small throat that never spoke, wide open: a rat, a hinge and a child."""
    sec = 0.85
    push = shape(sec, [(0, 0.2), (0.05, 1.0), (0.5, 0.95), (sec, 0)])
    rise = shape(sec, [(0, 0.8), (0.14, 1.35), (0.5, 1.2), (sec, 0.7)])
    y = norm(voice(r, sec, 430 * rise, push, 0.52, "eeh", "aah", 0.5, 0.25, 30, breath=2.0, size=0.62)) + norm(voice(r, sec, 610 * rise, push, 0.46, "eeh", "aah", 0.7, 0.2, 34, breath=1.0, size=0.55)) * 0.6
    y += norm(whisper(r, sec, push, "eeh", "aah", 0.6, 0.3, 30, size=0.6)) * 0.35
    return fade(dsp.drive(unit(y), 2.4), 0.003, 0.15)


def roar(sec, top):
    def make(r, k):
        """A street's worth of them in one chest."""
        push = shape(sec, [(0, 0), (sec * top, 1.0), (sec * 0.6, 0.85), (sec, 0)])
        y = np.zeros(n_of(sec))
        for f0, size, g in ((30, 1.6, 0), (43, 1.4, -2), (61, 1.2, -4), (88, 1.05, -8), (140, 0.9, -13)):
            y += norm(voice(r, sec, f0 * shape(sec, [(0, 0.8), (sec * 0.3, 1.15), (sec, 0.75)]), push, r.uniform(0.45, 0.6), "growl", "aah", shape(sec, [(0, 0.1), (sec * 0.3, 1), (sec, 0.5)]), 0.5, 14, breath=0.8, size=size)) * db(g)
        y = dsp.drive(unit(dsp.squash(y, -22, 2.5)), 2.6)
        hall = dsp.room_tail(r, {125: 2.6, 500: 2.0, 2000: 1.0, 6000: 0.4}, 1.8) * 0.02
        return fade(lp(dsp.conv(np.pad(y, (0, n_of(0.9))), hall)[:n_of(sec + 0.9)] * 0.6 + np.pad(y, (0, n_of(0.9))), 6500, 1), 0.02, 0.5)
    return make


def slam(r, k):
    sec = 1.7
    y = wet.thud(r, sec, 115, 31, 0.24, 1.8) + unit(house.panel(r, sec, 0.001, 1.0, 34, 420, 0.13)) * 0.8 + wet.splash(r, sec, 1.6, 0.8) * 0.35
    return fade(y + wet.crumbs(r, sec, 0.05, 40, 500, 4200, 0.6, 0.18), 0, 0.4)


def emerge(r, k):
    sec = 3.2
    y = wet.splash(r, sec, 2.8, 0.7)
    pour = shape(sec, [(0, 0.2), (0.5, 1), (1.8, 0.7), (sec, 0)])
    y += norm(dsp.glide(white(r, sec), 300 + 260 * pour, 0.8) * pour) * 0.35 + wet.droplets(r, sec, pour * 1500, 700, 5500) * 0.5
    v = roar(2.6, 0.5)(r, 0)[:n_of(sec) - n_of(0.5)]
    y[n_of(0.5):n_of(0.5) + len(v)] += norm(v) * 0.3
    return fade(y, 0, 0.6)


SOUNDS = {
    "gunshot": (1, shot(False), -10), "shotgun": (1, shot(True), -8.5), "dry_fire": (1, guns.pistol_dry, -23), "reload": (1, reload_, -20), "shotgun_reload": (1, shotgun_reload, -19),
    "shotgun_pump": (1, shotgun_pump, -18), "weapon_switch": (1, guns.weapon_switch, -21), "mag_out": (1, guns.mag_out, -21), "mag_in": (1, guns.mag_in, -20.5), "mag_drop": (1, guns.mag_drop("marble"), -20),
    "slide_release": (1, guns.slide_release, -20), "shell_insert": (1, guns.shell_insert, -23),
    "kick": (1, wet.kick_hit, -14), "dodge": (1, him.dodge, -22), "perfect_dodge": (1, him.perfect, -19), "player_hurt": (1, him.him_hurt, -18), "splash": (1, wet.splash_big, -16),
    "enemy_gurgle": (1, lambda r, k: drowned.idle("mussel")(r, 0), -22), "enemy_alert": (1, drowned.alert("mussel"), -18), "enemy_windup": (1, drowned.windup("mussel"), -15.5),
    "enemy_hit": (1, hit, -15), "enemy_death": (1, drowned.death("mussel"), -16),
    "step_marble": (1, him.step("marble", False), -26), "step_wood": (1, him.step("wood", False), -26), "step_water": (1, him.step("water", False), -26),
    "door_open": (1, lambda r, k: lay((0, house.door_latch(r, 0), -24), (70, house.door_creak(r, 0), -24)), -22), "door_bang": (1, house.door_slam, -15), "door_locked": (1, house.door_locked, -21),
    "pickup": (1, house.pickup, -25), "med_use": (1, house.med_use, -25), "paper": (1, house.paper, -29), "case_open": (1, house.case_open, -24), "case_close": (1, house.case_close, -24),
    "ui_move": (1, house.ui_move, -35), "ui_confirm": (1, house.ui_confirm, -28), "ui_back": (1, house.ui_back, -30), "ui_deny": (1, house.ui_deny, -27),
    "crawler_skitter": (1, skitter, -27), "crawler_screech": (1, screech, -17), "boss_roar": (1, roar(2.6, 0.22), -13), "boss_slam": (1, slam, -12), "boss_emerge": (1, emerge, -15),
}
