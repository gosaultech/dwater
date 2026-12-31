# damned_waters/tools/blender/afdruk.py
# Purpose: a wet hand on glass: how much silt it left at every spot, as a plain numpy picture (no Blender in here, so tests can look at it).
#
# ELI5: a potato stamp. It never prints evenly: pads and heel press hard, joints and the hollow of the palm hardly touch.
import numpy as np

WIDE, UP, DOWN = 0.24, 0.17, 0.42      # metres the picture covers: across, above the palm's middle, below it (room for a smear)
FINGERS = ((-0.034, 0.030, 0.066, 14), (-0.012, 0.040, 0.076, 4), (0.012, 0.038, 0.071, -4), (0.034, 0.029, 0.057, -15))   # root x, root y, length, lean (left to right: index .. little)


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _noise(shape, cells, rng):
    """Soft noise, 0..1: a small random picture blown up (cells: how many blobs down and across)."""
    small = rng.random((cells[0] + 2, cells[1] + 2))
    y, x = (np.linspace(0, c, n, endpoint=False) for c, n in zip(cells, shape))
    iy, ix = y.astype(int), x.astype(int)
    fy, fx = _smooth(0, 1, y - iy)[:, None], _smooth(0, 1, x - ix)[None, :]
    a, b, c, d = small[np.ix_(iy, ix)], small[np.ix_(iy, ix + 1)], small[np.ix_(iy + 1, ix)], small[np.ix_(iy + 1, ix + 1)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def afdruk(seed, drag=0.0, px=1000.0):
    """The print, top row first, 0 clean .. 1 thick silt; px: dots a metre; drag: metres it slid down."""
    rng = np.random.default_rng(seed)
    h, w = int((UP + DOWN) * px), int(WIDE * px)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / px
    x, y = x - WIDE / 2, UP - y
    x, y = x + 0.006 * (_noise((h, w), (30, 14), rng) - 0.5), y + 0.006 * (_noise((h, w), (30, 14), rng) - 0.5)
    pad = lambda cx, cy, a, b, t=0.0: np.hypot(((x - cx) * np.cos(t) + (y - cy) * np.sin(t)) / a, (-(x - cx) * np.sin(t) + (y - cy) * np.cos(t)) / b)
    press = np.zeros((h, w), np.float32)

    def push(d, hard):
        np.maximum(press, hard * (1 - _smooth(0.5, 1.12, d)), out=press)

    push(pad(-0.022, -0.012, 0.023, 0.040, -0.25), 0.95)       # the ball of the thumb
    push(pad(0.026, -0.014, 0.020, 0.045, 0.12), 0.9)        # the heel, the little finger's side
    push(pad(0.0, 0.024, 0.045, 0.022), 0.9)                  # below the fingers
    push(pad(0.002, -0.006, 0.040, 0.044), 0.46)              # the hollow
    tips = []
    for fx, fy, long, lean in FINGERS:
        t = np.radians(lean + rng.normal(0, 4))
        ux, uy = -np.sin(t), np.cos(t)
        for at, size, hard in ((0.26, 0.25, 0.75), (0.60, 0.20, 0.8), (0.91, 0.18, 1.0)):      # three bones, three pads, and the joints between them
            push(pad(fx + ux * long * at, fy + uy * long * at, 0.0104, long * size * 1.12, t), hard * rng.uniform(0.8, 1.0))
        tips.append((fx + ux * long * 0.91, fy + uy * long * 0.91))
    for at, size, hard in ((0.3, 0.02, 0.6), (0.8, 0.017, 1.0)):                              # the thumb
        push(pad(-0.042 - 0.036 * at, -0.006 + 0.046 * at, 0.0125, size * 1.15, 0.66), hard)
    if drag:                                                  # it slid: each fingertip and the heel draw a line down, thinning
        for cx, cy in tips + [(-0.02, -0.03), (0.026, -0.04)]:
            long = drag * rng.uniform(0.6, 1.0)
            down = np.clip((cy - y) / long, 0, 1)
            wide = 0.0105 * (1 - 0.45 * down)
            line = (1 - _smooth(wide * 0.3, wide, np.abs(x - cx - 0.012 * down * rng.normal()))) * ((y < cy) & (down < 1)) * (1 - down) ** 0.7
            np.maximum(press, 0.62 * line, out=press)
    skin = 0.4 * _noise((h, w), (260, 105), rng) + 0.35 * _noise((h, w), (110, 45), rng) + 0.25 * _noise((h, w), (38, 16), rng)       # it lets go in specks and patches
    streaks = _noise((h, w), (7, 70), rng)                                                    # and what is wet runs
    out = press * _smooth(0.22, 0.52, press * 0.62 + (skin - 0.5) * 0.95) * (0.72 + 0.28 * streaks)
    edge = np.minimum.reduce([np.arange(w)[None, :], np.arange(w)[None, ::-1]]) / (0.004 * px)
    return np.clip(out * np.clip(edge, 0, 1), 0, 1).astype(np.float32)
