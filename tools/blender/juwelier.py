# damned_waters/tools/blender/juwelier.py
# Purpose: the trade of Juwelier Goudsmit: a walk-in vault standing open with its lamp on and every drawer out, the velvet necks from the
# window with nothing round them, ring boxes, and the watchmaker's bench behind the counter.
#   {"type": "kluis", "size": [1.3, 2.1, 1.5], "ajar": 104}      stands behind an opening in a wall, its door swung into the room
#   {"type": "halsbuste", "size": [0.26, 0.4, 0.2]}      a velvet neck ("pearls": true: the one they missed)
#   {"type": "etalage", "size": [3.4, 0.5, 0.75], "busts": 6, "down": [2, 4]}      the window's stepped platform, seen from the shop (its back is +z)
#   {"type": "ringdoosjes", "size": [w, 0, d], "count"}      {"type": "horlogebank", "size": [2.2, 0.86, 0.6]}
#
# ELI5: a jewel box the size of a room, turned upside down and shaken.
import math
import random

import builders
import hero_props
import kit
import manor
import street
import winkels
from winkels import MAHONIE, MESSING, STAAL, ZWART, at, under

NACHT = {"manor": "velvet", "color": [0.022, 0.03, 0.1]}
LAK = {"color": [0.028, 0.05, 0.042], "color2": [0.02, 0.034, 0.03], "rough": 0.2, "metal": 0.0, "noise": 0.3, "grime": 0.5, "silt": 0.5, "bevel": 0.0}


# ── The vault ────────────────────────────────────────────────────────────────────
def doos(root, name, u0, u1, v0, v1, w0, w1, m, r=0.004):
    return kit.soft(root, name, ((u0 + u1) / 2, (v0 + v1) / 2, (w0 + w1) / 2), (u1 - u0, v1 - v0, w1 - w0), m, r, 2)


def lade(root, r, x, y, z, yaw, w, h, deep, out, steel, brass, cloth):
    """A flat steel drawer in a bank of them, its face at z, pulled `out`: a lip to pull it by, a label, velvet in it."""
    e = under(root, "lade", (x, y, z), yaw)
    kit.soft(e, "front", (0, h / 2, out + 0.004), (w - 0.006, h - 0.005, 0.008), steel, 0.002, 2)
    kit.soft(e, "greep", (0, h * 0.42, out + 0.014), (w * 0.22, 0.008, 0.016), brass, 0.003, 2)
    kit.soft(e, "kaartje", (0, h * 0.72, out + 0.009), (w * 0.2, h * 0.26, 0.002), brass, 0.0005, 1)
    if out > 0.03:
        kit.soft(e, "bodem", (0, 0.008, out - deep / 2), (w - 0.014, 0.006, deep), steel, 0.001, 1)
        kit.soft(e, "voering", (0, 0.014, out - deep / 2), (w - 0.024, 0.01, deep - 0.02), cloth, 0.003, 2)
        for s in (-1, 1):
            kit.soft(e, "wang", (s * (w / 2 - 0.008), h * 0.4, out - deep / 2), (0.004, h * 0.7, deep), steel, 0.001, 1)


def kluis(root, p, w, h, d):
    """The strongroom: its hole in the wall lined in steel a hand thick, stepped to take the door; both sides banks of flat drawers, most of
    them out; pigeonholes at the back; a caged lamp in its roof. The door hangs on its left (-x), bolts drawn, not a scratch on it."""
    r = random.Random("kluis")
    steel, brass, lak = builders.material(STAAL), builders.material(MESSING), builders.material(LAK)
    grey = builders.material({"color": [0.2, 0.22, 0.21], "color2": [0.15, 0.165, 0.16], "rough": 0.42, "noise": 0.4, "grime": 0.4, "silt": 0.5, "bevel": 0.0})
    cloth, line = builders.material({"manor": "velvet", "color": [0.16, 0.014, 0.018]}), builders.material(dict(MESSING, rough=0.35))
    b = 0.3                                                  # the wall it is set in
    for a, c, e, f in ((-w / 2 - 0.14, -w / 2, 0.0, h + 0.14), (w / 2, w / 2 + 0.14, 0.0, h + 0.14), (-w / 2, w / 2, h, h + 0.14)):      # the frame, proud of the panelling
        doos(root, "kozijn", a, c, e, f, -b, 0.05, lak, 0.008)
    for k, (dw, z0, z1) in enumerate(((0.035, -b, -0.09), (0.07, -b, -0.17))):       # its steps: what the door's plug sits against
        for a, c, e, f in ((-w / 2, -w / 2 + dw, 0.0, h), (w / 2 - dw, w / 2, 0.0, h), (-w / 2, w / 2, h - dw, h)):
            doos(root, "sponning", a, c, e, f, z0, z1, steel, 0.003)
    for v in (0.35, 0.8, 1.25, 1.7):                         # the holes its bolts go in
        kit.lathe(under(root, "slotgat", (w / 2 - 0.0365, v, -0.12), 0, -90), "gat", [(0.0, 0.0), (0.026, 0.0), (0.026, 0.003), (0.0, 0.003)], builders.material(ZWART), (0, 0, 0), 20)
    W, H = w + 0.5, h + 0.12                                  # the room behind it, wider than its door
    for a, c, e, f, g, i in ((-W / 2 - 0.05, -W / 2, 0, H, -d - b, -b), (W / 2, W / 2 + 0.05, 0, H, -d - b, -b), (-W / 2, W / 2, 0, H, -d - b - 0.05, -d - b), (-W / 2, W / 2, H, H + 0.05, -d - b, -b), (-W / 2, W / 2, -0.05, 0.004, -d - b, 0.0),
                              (-W / 2, -w / 2, 0, H, -b - 0.02, -b), (w / 2, W / 2, 0, H, -b - 0.02, -b), (-w / 2, w / 2, h, H, -b - 0.02, -b)):
        doos(root, "wand", a, c, e, f, g, i, grey, 0.0)
    deep, n, rows, hh = 0.3, max(2, round(d / 0.46)), 15, 0.082
    for s in (-1, 1):                                        # the two banks of drawers
        x = s * (W / 2 - deep)
        doos(root, "ladenblok", min(x, s * W / 2), max(x, s * W / 2), 0.12 + rows * hh, 0.15 + rows * hh, -d - b, -b - 0.02, grey, 0.002)
        for i in range(n + 1):
            z = -b - 0.03 - (d - 0.05) * i / n
            doos(root, "schot", min(x, s * W / 2), max(x, s * W / 2), 0.0, 0.12 + rows * hh, z - 0.006, z + 0.006, grey, 0.001)
        for i in range(n):
            z = -b - 0.03 - (d - 0.05) * (i + 0.5) / n
            for q in range(rows):
                gone, out = r.random() < 0.14, r.choice((0.0, 0.0, 0.05, 0.12, 0.17, 0.21)) if q else 0.0
                if not gone:
                    lade(root, r, x, 0.12 + q * hh, z, -90 * s, (d - 0.05) / n - 0.012, hh, deep - 0.02, out, grey if r.random() < 0.9 else steel, brass, cloth)
    zb, cols, lines = -d - b, 5, 5                            # pigeonholes at the back, all empty; a tray left askew in one
    x0, x1 = -W / 2 + deep + 0.03, W / 2 - deep - 0.03
    for i in range(cols + 1):
        x = x0 + (x1 - x0) * i / cols
        doos(root, "schot", x - 0.005, x + 0.005, 0.5, 1.75, zb, zb + 0.28, grey, 0.001)
    for j in range(lines + 1):
        y = 0.5 + 1.25 * j / lines
        doos(root, "legger", x0, x1, y - 0.005, y + 0.005, zb, zb + 0.28, grey, 0.001)
    for i, j, a in ((1, 2, 14), (3, 1, -22), (2, 3, 6)):
        e = under(root, "blad", (x0 + (x1 - x0) * (i + 0.5) / cols, 0.507 + 0.25 * j, zb + 0.2), a)
        kit.soft(e, "blad", (0, 0.012, 0), (0.15, 0.022, 0.24), cloth, 0.006, 2)
    kit.lathe(under(root, "lamp", (0, H, -b - d * 0.45), 0, 0, 180), "huis", [(0.0, 0.0), (0.09, 0.0), (0.09, 0.03), (0.075, 0.035)], steel, (0, 0, 0), 28)
    kit.lathe(under(root, "lamp", (0, H, -b - d * 0.45), 0, 0, 180), "glas", [(0.07, 0.03), (0.07, 0.07), (0.05, 0.11), (0.0, 0.125)], builders.emissive("kluislamp", (1.0, 0.76, 0.46), 24.0), (0, 0, 0), 28).visible_shadow = False
    e = under(root, "blad_vloer", (0.12, 0.01, -b - d * 0.5), 34)   # a drawer on its floor
    lade(e, r, 0, 0, 0, 0, 0.4, hh, 0.3, 0.05, grey, brass, cloth)
    # ── the door, swung into the room ──
    door, T = under(root, "deur", (-w / 2 - 0.05, 0.02, 0.09), -p.get("ajar", 104)), 0.13       # (its hinge line, clear of the frame)
    D = lambda u, v, q: (u + 0.05, v, q)
    L = w + 0.1                                              # outer leaf laps the frame; inside it the plug, stepped
    kit.soft(door, "blad", (0.05 + w / 2, h / 2, 0.0), (L, h + 0.06, T), lak, 0.014, 3)
    for k, (dw, z) in enumerate(((0.012, -T / 2 - 0.035), (0.045, -T / 2 - 0.1))):
        kit.soft(door, "prop", (0.05 + w / 2, h / 2, z), (w - 2 * dw, h - 2 * dw, 0.075), steel, 0.006, 2)
    zi = -T / 2 - 0.139                                      # its inside: the bolt-work under a polished plate
    I = lambda u, v, q: (0.05 + u, v, zi - q)
    manor.rings(I, 0.1, w - 0.1, 0.14, h - 0.14, [(0.0, 0.0), (0.0, 0.01), (0.012, 0.016), (0.03, 0.016), (0.036, 0.004)], steel, "plaat", door)
    for v in (0.35, 0.8, 1.25, 1.7):                         # four bolts each side, thick as a wrist, drawn back
        for g in (-1, 1):
            u = 0.05 + (w / 2 + g * (w / 2 - 0.045))
            c = under(door, "grendel", (u, v, -T / 2 - 0.1), 0, 90 * g)
            kit.lathe(c, "grendel", [(0.0, -0.04), (0.025, -0.04), (0.025, 0.026), (0.021, 0.032), (0.0, 0.032)], builders.material(dict(STAAL, color=[0.62, 0.62, 0.6], rough=0.12)), (0, 0, 0), 28)
            manor.tube([(u - g * 0.03, v, zi - 0.03), (0.05 + w / 2 + g * 0.09, v, zi - 0.03)], 0.014, steel, 14, "stang").parent = door
            kit.soft(door, "geleider", (u - g * 0.1, v, zi - 0.024), (0.045, 0.07, 0.044), brass, 0.006, 3)
    for g in (-1, 1):
        manor.tube([(0.05 + w / 2 + g * 0.09, 0.3, zi - 0.034), (0.05 + w / 2 + g * 0.09, 1.76, zi - 0.034)], 0.016, steel, 14, "stijgstang").parent = door
    for v, R in ((1.02, 0.12), (1.02, 0.06), (1.42, 0.05)):  # its wheels and its lock-case, brass, a maker's plate with nobody's name on it
        c = under(door, "wiel", (0.05 + w / 2, v, zi - 0.02), 0, 0, -90)
        kit.lathe(c, "wiel", [(0.0, 0.0), (R, 0.0), (R, 0.012), (R * 0.86, 0.016), (R * 0.8, 0.01), (R * 0.3, 0.01), (R * 0.26, 0.026), (0.0, 0.026)], brass, (0, 0, 0), 40)
    kit.soft(door, "slotkast", (0.05 + w / 2, 1.3, zi - 0.03), (0.26, 0.17, 0.05), brass, 0.008, 3)
    F = lambda u, v, q: (0.05 + u, v, T / 2 + q)             # its face: black-green enamel, two gold lines, the wheel, the dial
    for ins, t in ((0.09, 0.006), (0.105, 0.002)):
        manor.rings(F, ins, w - ins, ins, h - ins, [(0.0, 0.0005), (0.0, 0.0012), (t, 0.0012), (t, 0.0005)], line, "biesje", door, cap=False)
    c = under(door, "stuur", (0.05 + w / 2, 1.0, T / 2 + 0.07), 0, 0, 90)
    manor.tube([(0.15 * math.cos(6.2832 * i / 40), 0.0, 0.15 * math.sin(6.2832 * i / 40)) for i in range(41)], 0.013, brass, 12, "ring").parent = c
    for i in range(5):
        a = 6.2832 * i / 5 + 0.3
        manor.tube([(0, 0, 0), (0.15 * math.cos(a), 0.0, 0.15 * math.sin(a)), (0.21 * math.cos(a), 0.0, 0.21 * math.sin(a))], [0.012, 0.009, 0.012], brass, 10, "spaak").parent = c
    kit.lathe(c, "naaf", [(0.0, -0.07), (0.05, -0.07), (0.045, -0.05), (0.025, -0.04), (0.025, 0.012), (0.034, 0.02), (0.0, 0.03)], brass, (0, 0, 0), 30)
    kit.lathe(under(door, "cijferslot", (0.05 + w / 2, 1.36, T / 2), 0, 0, 90), "cijferslot", [(0.0, 0.0), (0.06, 0.0), (0.06, 0.012), (0.045, 0.016), (0.04, 0.04), (0.0, 0.044)], steel, (0, 0, 0), 40)
    street.text(door, "GOUDSMIT", (0.05 + w / 2, 1.62, T / 2 + 0.001), 0.075, line, "DejaVuSerif-Bold.ttf", 0.001)
    for v in (0.3, h - 0.3):                                 # hinges you could hang a bridge on
        kit.lathe(root, "scharnier", [(0.0, -0.13), (0.036, -0.13), (0.04, -0.12), (0.04, 0.12), (0.036, 0.13), (0.02, 0.145), (0.0, 0.15)], steel, (-w / 2 - 0.05, v, 0.09), 24)
        kit.soft(root, "duim", (-w / 2 - 0.1, v, 0.05), (0.12, 0.1, 0.06), steel, 0.008, 2)


# ── What was in the window ───────────────────────────────────────────────────────
HALS = [(0.0, 0.128, 0.05, 0.0), (0.012, 0.134, 0.056, 0.0), (0.06, 0.144, 0.068, 0.004), (0.12, 0.158, 0.074, 0.008), (0.17, 0.17, 0.068, 0.004), (0.2, 0.166, 0.058, -0.004), (0.218, 0.142, 0.052, -0.008), (0.232, 0.102, 0.048, -0.012),
        (0.246, 0.072, 0.046, -0.014), (0.266, 0.057, 0.045, -0.015), (0.3, 0.051, 0.044, -0.013), (0.342, 0.05, 0.044, -0.01), (0.356, 0.046, 0.04, -0.01), (0.362, 0.036, 0.03, -0.01), (0.363, 0.0, 0.0, -0.01)]      # (height, half across, half deep, how far it leans)


def buste(root, m, k=1.0, pearls=None):
    """Shoulders and a neck cut off flat under the jaw, covered in velvet; what a necklace is sold on."""
    n, V = 40, []
    for y, a, b, z in HALS:
        for i in range(n):
            t = 6.2832 * i / n
            c, s = math.cos(t), math.sin(t)
            V.append((a * k * math.copysign(abs(c) ** 0.86, c), y * k, (z + b * math.copysign(abs(s) ** 0.9, s) * (1.12 if s > 0 and y < 0.17 else 1.0)) * k))
    q = len(HALS)
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(q - 1) for i in range(n)] + [tuple(range(n))[::-1]]
    kit.mesh("buste", V, F, m, root, smooth=True)
    if pearls:
        for i in range(48):                                  # they lie on it: round the neck behind, down on the chest in front
            t = 6.2832 * i / 48
            low = 0.5 + 0.5 * math.sin(t)
            y = 0.258 - 0.115 * low ** 1.7
            (y0, a0, b0, z0), (y1, a1, b1, z1) = next((q0, q1) for q0, q1 in zip(HALS, HALS[1:]) if q0[0] <= y <= q1[0])
            e = (y - y0) / (y1 - y0)
            wide = (a0 + (a1 - a0) * e) * (0.94 - 0.42 * low)
            deep = (b0 + (b1 - b0) * e) * (1.12 if y < 0.17 and low > 0.5 else 1.0) + 0.004
            c = math.cos(t) * wide
            z = z0 + (z1 - z0) * e + math.copysign(deep * math.sqrt(max(0.0, 1 - (c / (a0 + (a1 - a0) * e)) ** 2)), math.sin(t))
            street.ball(root, "parel", (c * k, y * k, z * k), (0.004 + 0.0022 * low) * k, pearls, 12)


def halsbuste(root, p, w, h, d):
    pearl = builders.material({"color": [0.62, 0.57, 0.49], "rough": 0.12, "noise": 0.1, "bevel": 0.0, "grime": 0.0}) if p.get("pearls") else None
    buste(root, builders.material(p.get("cloth", NACHT)), h / 0.372, pearl)


def etalage(root, p, w, h, d):
    """The window's display as the shop sees it, from behind: two steps under cloth, the velvet necks in a row with nothing on them, some of
    them over; little stands, price cards face down."""
    r = random.Random("%s etalage" % p.get("seed", 1))
    wood, cloth, brass = builders.material(MAHONIE), builders.material(NACHT), builders.material(MESSING)
    ivory, wijn = builders.material({"manor": "velvet", "color": [0.26, 0.225, 0.17]}), builders.material({"manor": "velvet", "color": [0.11, 0.012, 0.018]})
    kit.soft(root, "bak", (0, h / 2, 0), (w, h, d), wood, 0.005, 2)
    F = lambda u, v, q: (u, v, d / 2 + q)
    n = max(2, round(w / 0.7))
    for i in range(n):
        manor.rings(F, -w / 2 + w * i / n + 0.05, -w / 2 + w * (i + 1) / n - 0.05, 0.12, h - 0.06, manor.FIELDED, wood, "paneel", root)
    kit.soft(root, "kleed", (0, h + 0.01, 0), (w - 0.02, 0.02, d - 0.02), cloth, 0.008, 3)
    kit.soft(root, "trede", (0, h + 0.09, d * 0.2), (w - 0.1, 0.15, d * 0.42), cloth, 0.012, 3)
    k = p.get("busts", 6)
    for i in range(k):
        x = -w / 2 + w * (i + 0.5) / k + r.uniform(-0.05, 0.05)
        up = i % 2 == 0
        y, z = (h + 0.166, d * 0.2) if up else (h + 0.021, -d * 0.18)
        s = r.uniform(0.95, 1.2)
        if i in p.get("down", ()):
            e = under(root, "omver", (x, h + 0.09, -d * 0.16), r.uniform(0, 360), 0, 88)
        else:
            e = under(root, "hals", (x, y, z), 180 + r.uniform(-16, 16))
        buste(e, (ivory, cloth, wijn)[i % 3], s)
    for i in range(k + 3):                                   # ring cones and watch stands, bare
        x, z = r.uniform(-0.46, 0.46) * w, r.uniform(-0.4, 0.0) * d
        if r.random() < 0.5:
            kit.lathe(root, "ringkegel", [(0.0, 0.0), (0.018, 0.0), (0.017, 0.01), (0.007, 0.06), (0.0, 0.066)], ivory, (x, h + 0.02, z), 20)
        else:
            e = under(root, "standaard", (x, h + 0.02, z), r.uniform(-30, 30))
            manor.tube([(0.0, 0.004, 0.03), (0.0, 0.004, -0.02), (0.0, 0.05, -0.02), (0.0, 0.07, 0.0)], 0.0025, brass, 7, "beugel").parent = e
            manor.tube([(0.03 * math.cos(q), 0.075 + 0.03 * math.sin(q), 0.0) for q in (-0.5 + 4.1 * j / 14 for j in range(15))], 0.0025, brass, 7, "boog").parent = e


# ── Boxes and trays ──────────────────────────────────────────────────────────────
def ringdoos(root, r, cloth, lak, gold, open_=105.0, ring=False):
    """A ring box, five centimetres square, domed: its lid up, a slit in the velvet where the ring sat."""
    kit.soft(root, "bakje", (0, 0.012, 0), (0.05, 0.024, 0.046), lak, 0.006, 3)
    e = under(root, "deksel", (0, 0.025, -0.022), 0, 0, -open_)
    kit.soft(e, "deksel", (0, 0.009, 0.022), (0.05, 0.02, 0.046), lak, 0.008, 3)
    if open_ > 20:
        kit.soft(root, "kussen", (0, 0.024, 0.006), (0.044, 0.01, 0.017), cloth, 0.005, 3)
        kit.soft(root, "kussen", (0, 0.024, -0.012), (0.044, 0.01, 0.015), cloth, 0.005, 3)
        kit.soft(e, "satijn", (0, -0.001, 0.022), (0.042, 0.004, 0.038), builders.material({"color": [0.55, 0.52, 0.45], "rough": 0.4, "noise": 0.2, "bevel": 0.0}), 0.002, 2)
    if ring:
        manor.tube([(0.0105 * math.cos(6.2832 * i / 24), 0.034 + 0.0105 * math.sin(6.2832 * i / 24), -0.002) for i in range(25)], 0.0013, gold, 8, "ring").parent = root


def ringdoosjes(root, p, w, h, d):
    """Ring boxes, thrown down open; or ("row") set side by side, by somebody who took his time."""
    r = random.Random("%s doosjes" % p.get("seed", 1))
    cloth, gold = builders.material({"manor": "velvet", "color": [0.4, 0.37, 0.3], "wick": -5.0}), builders.material(MESSING)
    laks = [builders.material({"color": c, "rough": 0.35, "noise": 0.3, "grime": 0.4, "bevel": 0.0}) for c in ([0.02, 0.026, 0.07], [0.1, 0.012, 0.014], [0.018, 0.04, 0.03])]
    n = p.get("count", 12)
    for i in range(n):
        if p.get("row"):
            e = under(root, "doosje", (-w / 2 + w * (i + 0.5) / n, 0, r.uniform(-0.006, 0.006)), r.uniform(-7, 7))
            ringdoos(e, r, cloth, laks[0], gold, 0.0 if i == p.get("shut", -1) else r.uniform(96, 112))
        else:
            e = under(root, "doosje", (r.gauss(0, 0.27) * w, 0.002, r.gauss(0, 0.27) * d), r.uniform(0, 360), 0, r.choice((0, 0, 90, 180)))
            if e.rotation_euler[0] > 3:
                e.location.z += 0.045
            elif e.rotation_euler[0] > 1:
                e.location.z += 0.022
            ringdoos(e, r, cloth, r.choice(laks), gold, r.uniform(60, 170))


def bladen(root, r, w, y, d, robbed):
    """Trays of ridged velvet for rings, watches and chains; robbed, they lie every way and there's nothing in them."""
    cloth, ivory = builders.material({"manor": "velvet", "color": [0.3, 0.27, 0.21], "wick": -5.0}), builders.material({"manor": "velvet", "color": [0.12, 0.014, 0.02], "wick": -5.0})
    n = max(2, round(w / 0.36))
    for i in range(n):
        e = under(root, "blad", (-w / 2 + w * (i + 0.5) / n + r.uniform(-0.02, 0.02), y + (0.012 if robbed else 0.0), r.uniform(-0.05, 0.05)), r.gauss(0, 24 if robbed else 1.5), r.gauss(0, 6 if robbed else 0), r.gauss(0, 7 if robbed else 0))
        m = cloth if i % 2 else ivory
        kit.soft(e, "blad", (0, 0.008, 0), (0.3, 0.016, 0.4 if d > 0.5 else 0.3), m, 0.006, 2)
        for k in range(9):
            kit.soft(e, "ribbel", (0, 0.02, -0.16 + 0.04 * k if d > 0.5 else -0.12 + 0.03 * k), (0.27, 0.02, 0.024), m, 0.009, 3)
    for _ in range(3):
        e = under(root, "hals", (r.uniform(-0.4, 0.4) * w, y + (0.075 if robbed else 0.0), r.uniform(-0.1, 0.1)), r.uniform(0, 360), 0, 86 if robbed else 0)
        buste(e, builders.material(NACHT), 0.62)


winkels.GOEDEREN["sieraad"] = bladen


# ── The bench ────────────────────────────────────────────────────────────────────
def horlogebank(root, p, w, h, d):
    """The watchmaker's bench, high so the eye is near the work: a rim to stop what rolls, ranks of small drawers, a leather pad with a watch in
    pieces under his glass, bell jars with movements in them, tweezers in a rack. It faces +z."""
    r = random.Random("bank")
    wood, brass, steel = builders.material(winkels.EIKEN), builders.material(MESSING), builders.material(STAAL)
    leather = builders.material({"color": [0.05, 0.075, 0.05], "color2": [0.035, 0.05, 0.035], "rough": 0.5, "noise": 0.6, "grime": 0.6, "bevel": 0.0})
    kit.soft(root, "blad", (0, h - 0.02, 0), (w, 0.04, d), wood, 0.006, 3)
    for a, b, c, e in ((-w / 2, w / 2, -d / 2, -d / 2 + 0.014), (-w / 2, -w / 2 + 0.014, -d / 2, d / 2 - 0.06), (w / 2 - 0.014, w / 2, -d / 2, d / 2 - 0.06)):
        doos(root, "rand", a, b, h, h + 0.05, c, e, wood)
    for s in (-1, 1):                                        # two pedestals of drawers, some out
        x = s * (w / 2 - 0.24)
        kit.soft(root, "ladenkast", (x, (h - 0.04) / 2, -0.02), (0.44, h - 0.04, d - 0.06), wood, 0.004, 1)
        for i in range(7):
            y, hh = 0.1 + i * (h - 0.16) / 7, (h - 0.16) / 7
            out = 0.09 if r.random() < 0.3 else 0.0
            F = lambda u, v, q, x=x, y=y, out=out: (x + u, y + v, d / 2 - 0.05 + q + out)
            manor.rings(F, -0.2, 0.2, 0.004, hh - 0.004, [(0.0, -0.05 - out), (0.0, 0.008), (0.005, 0.012), (0.014, 0.012), (0.018, 0.007)], wood, "lade", root)
            for g in (-0.1, 0.1):
                kit.lathe(under(root, "knop", F(g, hh / 2, 0.006), 0, 0, 90), "knopje", [(0.0, 0.0), (0.006, 0.0), (0.005, 0.01), (0.011, 0.018), (0.0, 0.024)], brass, (0, 0, 0), 14)
    kit.soft(root, "leer", (0, h + 0.003, 0.05), (0.5, 0.006, 0.34), leather, 0.002, 2)
    for i in range(26):                                      # a watch in pieces
        a, q, s = r.uniform(0, 6.28), 0.12 * math.sqrt(r.random()), r.uniform(0.002, 0.011)
        kit.lathe(root, "radje", [(0.0, 0.0), (s, 0.0), (s, 0.0015), (0.0, 0.0018)], brass if r.random() < 0.7 else steel, (q * math.cos(a), h + 0.0065, 0.05 + q * math.sin(a)), 16)
    kit.lathe(root, "loep", [(0.0, 0.0), (0.016, 0.0), (0.014, 0.024), (0.02, 0.034), (0.019, 0.036), (0.012, 0.026), (0.0, 0.004)], builders.material(ZWART), (0.17, h + 0.006, 0.12), 24)
    for k, (x, z, R, H) in enumerate(((-0.42, -0.1, 0.075, 0.21), (-0.62, -0.02, 0.055, 0.15), (0.72, -0.08, 0.07, 0.19))):     # bell jars, a movement under each
        kit.lathe(root, "voet", [(0.0, 0.0), (R * 1.2, 0.0), (R * 1.2, 0.012), (R * 1.08, 0.02), (0.0, 0.02)], wood, (x, h, z), 32)
        kit.lathe(root, "stolp", [(R, 0.02), (R, H * 0.6), (R * 0.9, H * 0.8), (R * 0.6, H * 0.94), (R * 0.14, H), (R * 0.1, H * 1.03), (R * 0.2, H * 1.07), (R * 0.12, H * 1.12), (0.0, H * 1.13)], winkels.helder(), (x, h, z), 36, caps=False)
        for j in range(4):
            kit.lathe(root, "werk", [(0.0, 0.0), (R * 0.5 - 0.004 * j, 0.0), (R * 0.5 - 0.004 * j, 0.004), (0.0, 0.004)], brass if j % 2 == 0 else steel, (x, h + 0.035 + 0.018 * j, z), 28)
        manor.tube([(x, h + 0.02, z), (x, h + 0.1, z)], 0.005, steel, 8, "as").parent = root
    kit.soft(root, "rek", (0.42, h + 0.03, -d / 2 + 0.06), (0.3, 0.05, 0.05), wood, 0.004, 2)
    for i in range(9):
        x = 0.29 + 0.033 * i
        manor.tube([(x, h + 0.04, -d / 2 + 0.06), (x + r.uniform(-0.005, 0.005), h + 0.15, -d / 2 + 0.055)], [0.004, 0.0015], steel if i % 3 else brass, 7, "gereedschap").parent = root


kit.PROPS.update({f.__name__: f for f in (kluis, halsbuste, etalage, ringdoosjes, horlogebank)})
