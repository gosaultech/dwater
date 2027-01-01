# damned_waters/tools/audio/blast.py
# Purpose: the big ones: a gas bottle going up, and the Canal Prince's roar and his way up out of the water.
# ELI5: an explosion is three sounds stacked: the slap that reaches the chest first, the fire's whoosh, and the street answering.
import numpy as np

import dsp
import guns
import prototype
from dsp import fade, lp, shape, unit, white


def explosion(r, k):
    sec = 2.6
    y = np.zeros(dsp.n_of(sec))

    def lay(part, gain, at=0.0):
        i, part = dsp.n_of(at), np.asarray(part)
        part = unit(part)[:len(y) - i] * gain
        y[i:i + len(part)] += part

    lay(guns.crack(r, True), 0.9)
    lay(guns.chest(r, True), 1.0, 0.002)
    lay(dsp.pitch(guns.thump(r, True), 0.62), 1.3, 0.004)          # (deeper than any gun)
    fire = shape(sec, [(0, 0), (0.02, 1), (0.25, 0.75), (0.9, 0.25), (sec, 0)])
    lay(dsp.glide(white(r, sec), 160 + 1500 * fire, 0.7, "low") * fire, 1.1)
    lay(lp(white(r, sec), 95) * shape(sec, [(0, 0), (0.01, 1), (0.5, 0.5), (1.6, 0.1), (sec, 0)]), 1.0)   # the ground
    clang = dsp.modes(dsp.tap(1.4, 0.0006, 0.06 + 0.03 * k), [212, 538, 911, 1490, 2320], [0.5, 0.35, 0.25, 0.16, 0.1], [1, 0.8, 0.6, 0.4, 0.25])
    lay(clang, 0.16, 0.0)                                          # the bottle's own steel, ringing off down the street
    return fade(dsp.drive(y, 1.8), 0, 0.5)


SOUNDS = {
    "explosion": (3, explosion, -7.5),
    "boss_roar": (3, prototype.roar(2.6, 0.22), -10),
    "boss_emerge": (2, prototype.emerge, -14),
}
