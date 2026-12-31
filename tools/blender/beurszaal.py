# damned_waters/tools/blender/beurszaal.py
# Purpose: the great hall of Berlage's exchange as the army's mortuary (Blender side): brick arcades with a gallery over them, a roof
# of iron and glass, and on the floor the rows of the dead in builder's film, each with a number.
#   "beurshal"  (the whole hall: size [w, h, d], its middle on the floor; "door": [z, half] of the arch in its west side that's the way in)
#   "baren"     (a field of the dead, w by d: "rows" deep along local z, "abreast" along local x; "gone": places nobody lies in; "seed")
#   "leeg"      (one of the wrappings, empty: opened from the inside)
#
# ELI5: a railway station with the trains taken out. What's left is arches, a glass sky, and far too much floor.
import math
import random

import builders
import gevel
import hero_props
import kit
import manor
import street
from damplein import _at, stamped, sweep
from museum import ZAND, at
from street import Acc

BRICK = {"manor": "gevelsteen", "ph": "red_brick_03", "tint": [0.74, 0.58, 0.44]}
PALE = {"manor": "gevelsteen", "ph": "dark_brick_wall", "tint": [0.95, 0.88, 0.72]}
DEEP, BAY = 0.95, 4.4                    # how far the arcades stand in front of the wall; a bay's width
LOW, HIGH = (1.62, 3.2), (0.82, 8.55)    # the arch below, the two above: (half its width, where it springs)
FLOOR2, PARAPET, EAVES = 6.0, 7.35, 11.4


def _round(c, spring, half, n=16):
    return [(c - half * math.cos(math.pi * i / n), spring + half * math.sin(math.pi * i / n)) for i in range(n + 1)]


def arcade(root, length, first, h, brick, pale, stone, dark, r, skip=()):
    """One long side, along local x from 0 to length, its face at z = 0: `first`: where the middle of its first arch is."""
    mids = [first + BAY * i for i in range(int((length - first) / BAY + 1.5)) if first + BAY * i - LOW[0] < length]
    half = lambda y, q, spring: q if y <= spring else (math.sqrt(max(0.0, q * q - (y - spring) ** 2)) if y < spring + q else 0.0)
    ys = sorted({0.0, h, FLOOR2, PARAPET, LOW[1], HIGH[1], EAVES} | {h * i / 40 for i in range(41)} | {LOW[1] + LOW[0] * math.sin(math.pi / 2 * i / 14) for i in range(15)} | {HIGH[1] + HIGH[0] * math.sin(math.pi / 2 * i / 10) for i in range(11)})
    A, B = Acc(), Acc()
    for y0, y1 in zip(ys, ys[1:]):
        if y1 - y0 < 1e-4:
            continue
        gaps = []
        for m in mids:
            if y1 <= LOW[1] + LOW[0] + 1e-6:
                gaps.append((m, half(y0 + 1e-5, LOW[0], LOW[1]), half(y1 - 1e-5, LOW[0], LOW[1])))
            elif y0 >= PARAPET - 1e-6 and y1 <= HIGH[1] + HIGH[0] + 1e-6:
                gaps += [(m + s * 0.98, half(y0 + 1e-5, HIGH[0], HIGH[1]), half(y1 - 1e-5, HIGH[0], HIGH[1])) for s in (-1, 1)]
        x0 = x1 = 0.0
        acc = B if PARAPET <= (y0 + y1) / 2 < EAVES else A
        for m, q0, q1 in gaps + [(length + 1e-3, 0.0, 0.0)]:
            a0, a1 = min(m - q0, length), min(m - q1, length)
            if a0 > x0 + 1e-3 or a1 > x1 + 1e-3:
                acc.quad((x0, y0, 0.0), (a0, y0, 0.0), (a1, y1, 0.0), (x1, y1, 0.0))
            x0, x1 = max(0.0, m + q0), max(0.0, m + q1)
    A.build("boogmuur", brick, root, smooth=False)
    B.build("bovenmuur", pale, root, smooth=False)
    tegel = builders.material({"color": [0.2, 0.17, 0.09], "color2": [0.12, 0.1, 0.055], "rough": 0.16, "noise": 0.8, "noise_scale": 9.0, "grime": 0.7, "bevel": 0.002})
    wood = builders.material({"manor": "wood", "ph": "dark_wood", "tint": [0.6, 0.42, 0.28], "gloss": 0.5, "scale": 1.0, "bevel": 0.003})

    def one(e, door=False, way=False):                        # a bay: its orders of brick and stone, what's at the back of it
        q, sp = LOW
        line = [(-q, 0.0)] + _round(0.0, sp, q) + [(q, 0.0)]
        sweep(e, line, [(0.0, -DEEP), (0.0, -0.3), (0.0, -0.04), (0.02, 0.0)], brick, "dagkant")
        n = 17
        for j in range(n):                                    # brick and stone by turns round the arch
            a0, a1 = math.pi * j / n + 0.003, math.pi * (j + 1) / n - 0.003
            big = j % 4 == 0
            r1 = q + (0.62 if big else 0.5)
            kit.bevel(kit.prism(e, "boogsteen", [(q * math.cos(a0), sp + q * math.sin(a0)), (r1 * math.cos(a0), sp + r1 * math.sin(a0)), (r1 * math.cos(a1), sp + r1 * math.sin(a1)), (q * math.cos(a1), sp + q * math.sin(a1))],
                                0.36 if big else 0.32, stone if big else brick, ((0, 0, -0.3), (1, 0, 0), (0, 1, 0), (0, 0, 1))), 0.008, 2)
        for s in (-1, 1):                                     # the stones it springs from, a rounded shaft let into each corner
            kit.soft(e, "impost", (s * (q + 0.2), sp - 0.14, -0.4), (0.5, 0.26, 1.02), stone, 0.02, 3)
            kit.lathe(e, "schalk", [(0.1, 0.46), (0.1, 0.56), (0.07, 0.62), (0.07, sp - 0.5), (0.09, sp - 0.46), (0.12, sp - 0.27)], stone, (s * (q + 0.02), 0.0, 0.0), 16)
            kit.soft(e, "voet", (s * (q + 0.22), 0.23, -0.4), (0.5, 0.46, 1.04), stone, 0.03, 3)
        if not way:
            manor.slab(at, -q - 0.1, q + 0.1, 0.0, 1.9, -DEEP - 0.05, -DEEP + 0.02, tegel, "tegelwand", e)
            joints = Acc()
            for k in range(1, 13):
                joints.box((-q, k * 0.15 - 0.003, -DEEP + 0.018), (q, k * 0.15 + 0.003, -DEEP + 0.023))
            for k in range(-10, 11):
                joints.box((k * 0.155 - 0.0025, 0.0, -DEEP + 0.018), (k * 0.155 + 0.0025, 1.9, -DEEP + 0.023))
            joints.build("tegelvoeg", dark, e, smooth=False)
            manor.run(lambda u, v, w: at(u, v, w - DEEP), -q, q, 1.9, [(0.0, 0.0), (0.05, 0.0), (0.07, 0.04), (0.07, 0.09), (0.0, 0.12)], stone, "tegellijst", e)
            manor.slab(at, -q - 0.1, q + 0.1, 1.9, sp + q, -DEEP - 0.05, -DEEP + 0.01, brick, "achterwand", e)
            if door:                                          # an office's door, its panels, its number
                kit.soft(e, "deur", (0.0, 1.12, -DEEP + 0.05), (1.05, 2.24, 0.06), wood, 0.004, 2)
                for y0, y1 in ((0.2, 0.95), (1.1, 2.05)):
                    for a, b in ((-0.42, -0.04), (0.04, 0.42)):
                        manor.rings(lambda u, v, w: at(u, v, w - DEEP + 0.08), a, b, y0, y1, [(0.0, 0.0), (0.012, 0.012), (0.03, 0.0), (0.05, -0.012)], wood, "paneel", e)
                for s in (-1, 1):
                    kit.soft(e, "deurpost", (s * 0.6, 1.16, -DEEP + 0.07), (0.13, 2.34, 0.13), wood, 0.01, 2)
                kit.soft(e, "bovendorpel", (0.0, 2.36, -DEEP + 0.07), (1.34, 0.14, 0.14), wood, 0.01, 2)
        # the gallery: two arches on a stone column, its parapet, the dark behind
        for s in (-1, 1):
            hq, hs = HIGH
            c = s * 0.98
            sweep(e, [(c - hq, PARAPET)] + _round(c, hs, hq, 12) + [(c + hq, PARAPET)], [(0.0, -0.45), (0.0, -0.03), (0.02, 0.0)], pale, "dagkant")
            sweep(e, _round(c, hs, hq + 0.14, 14), [(-0.13, 0.0), (-0.12, 0.05), (0.12, 0.05), (0.13, 0.0)], stone, "waterlijst")
        kit.lathe(e, "galerijzuil", [(0.17, PARAPET), (0.17, PARAPET + 0.12), (0.11, PARAPET + 0.2), (0.1, HIGH[1] - 0.42), (0.13, HIGH[1] - 0.38), (0.12, HIGH[1] - 0.34), (0.2, HIGH[1] - 0.08), (0.2, HIGH[1])], stone, (0.0, 0.0, -0.2), 24)
        kit.mesh("galerijduister", [(-2.0, PARAPET - 0.1, -0.85), (2.0, PARAPET - 0.1, -0.85), (2.0, HIGH[1] + 1.0, -0.85), (-2.0, HIGH[1] + 1.0, -0.85)], [(0, 1, 2, 3)], dark, e)
        for k in range(7):                                    # a pattern of set-back bricks in the parapet: all the ornament he allowed
            kit.soft(e, "siersteen", (-1.5 + 0.5 * k, (FLOOR2 + PARAPET) / 2 + 0.02, 0.02), (0.24, 0.5, 0.07), stone if k % 3 == 0 else brick, 0.008, 2)
    kinds = {}
    for i, m in enumerate(mids):
        way = any(abs(m - s) < 1.0 for s in skip)
        key = "way" if way else "door" if i % 3 == 1 else "wall"
        if key not in kinds:
            kinds[key] = stamped(root, lambda e, key=key: one(e, key == "door", key == "way"))
        kinds[key](m, 0.0, 0.0)
    for y, prof in ((FLOOR2 - 0.12, [(-0.02, 0.0), (0.1, 0.0), (0.2, 0.1), (0.2, 0.22), (0.14, 0.3), (-0.02, 0.32)]), (PARAPET - 0.16, [(-0.3, 0.0), (0.1, 0.0), (0.16, 0.05), (0.16, 0.15), (0.1, 0.19), (-0.3, 0.2)]), (EAVES - 0.1, [(-0.02, 0.0), (0.08, 0.0), (0.16, 0.12), (0.16, 0.24), (-0.02, 0.3)])):
        manor.run(at, 0.0, length, y, prof, stone, "lijst", root)
    # the piers' own shafts, from the gallery up to the iron
    for m in [mids[0] - BAY / 2] + [m + BAY / 2 for m in mids]:
        if 0.2 < m < length - 0.2:
            kit.soft(root, "kraagsteen", (m, FLOOR2 - 0.5, 0.14), (0.5, 0.4, 0.4), stone, 0.05, 3)
            kit.soft(root, "schacht", (m, (FLOOR2 + EAVES) / 2, 0.1), (0.42, EAVES - FLOOR2 + 0.6, 0.28), brick, 0.03, 2)
            kit.soft(root, "kapiteel", (m, EAVES + 0.12, 0.2), (0.62, 0.34, 0.52), stone, 0.05, 3)


def beurshal(root, p, w, h, d):
    """The hall round the middle of its floor: the two long arcades, the short ends, the iron and the glass."""
    r = random.Random(p.get("seed", 12))
    brick, pale, stone = builders.material(BRICK), builders.material(PALE), builders.material(ZAND)
    dark = builders.material({"color": [0.012, 0.011, 0.01], "rough": 0.95, "bevel": 0.0})
    first = p.get("first", 1.65)
    way = p.get("door")
    west = _at(root, -w / 2 + DEEP, 0.0, d / 2)               # (along the hall from its south end; its face to the east)
    west.rotation_euler[2] = math.radians(90)
    arcade(west, d, d - (first + BAY * 9), h, brick, pale, stone, dark, r, [d / 2 - way] if way is not None else ())
    east = _at(root, w / 2 - DEEP, 0.0, -d / 2)
    east.rotation_euler[2] = math.radians(-90)
    arcade(east, d, first, h, brick, pale, stone, dark, r)
    for z, turn in ((-d / 2 + 0.35, 0), (d / 2 - 0.35, 180)):
        e = _at(root, -w / 2 if not turn else w / 2, 0.0, z)
        e.rotation_euler[2] = math.radians(turn)
        ends(e, w, h, brick, pale, stone, dark, clock=not turn)
    iron = builders.material({"color": [0.05, 0.12, 0.13], "color2": [0.03, 0.07, 0.08], "rough": 0.4, "metal": 0.5, "noise": 0.7, "rust": 0.35, "grime": 0.8, "silt": 0.0, "bevel": 0.0})
    span, foot, apex = w / 2 - DEEP - 0.1, EAVES + 0.3, h - 0.55
    curve = lambda t, k=0.0: (span * math.cos(t) * (1 - k / span), foot + (apex - foot) * math.sin(t) ** 0.92 - k * math.sin(t) if 0 < math.sin(t) else foot)

    def truss(e):
        acc, n = Acc(), 34
        for z in (-0.09, 0.09):
            for k in (0.0, 0.62):
                pts = [curve(math.pi * i / n, k) for i in range(n + 1)]
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    acc.rod((x0, y0, z), (x1, y1, z), 0.045, 0.045, 6)
        for i in range(n):
            a, b = curve(math.pi * i / n), curve(math.pi * (i + 1) / n, 0.62)
            c = curve(math.pi * i / n, 0.62)
            acc.rod((*a, 0.0), (*b, 0.0), 0.026, 0.026, 5)
            acc.rod((*a, 0.0), (*c, 0.0), 0.026, 0.026, 5)
        for x in (-span * 0.55, 0.0, span * 0.55):           # the hangers of its tie
            t = math.acos(x / span)
            acc.rod((x, foot + 0.25, 0.0), (x, curve(t, 0.62)[1], 0.0), 0.018, 0.018, 6)
        acc.rod((-span, foot + 0.25, 0.0), (span, foot + 0.25, 0.0), 0.032, 0.032, 8)
        acc.build("spant", iron, e)
        for s in (-1, 1):
            kit.lathe(e, "trekplaat", [(0.0, 0.0), (0.16, 0.0), (0.16, 0.05), (0.0, 0.06)], iron, (s * span, foot + 0.2, 0.0), 16)
    put = stamped(root, truss)
    zs = [first + BAY * (i - 0.5) - d / 2 for i in range(11)]
    for z in zs:
        if -d / 2 + 0.4 < z < d / 2 - 0.4:
            put(0.0, 0.0, z)
    bars, panes, n = Acc(), Acc(), 18
    for i in range(1, n):
        x, y = curve(math.pi * i / n)
        bars.box((x - 0.04, y + 0.04, -d / 2), (x + 0.04, y + 0.16, d / 2))
    m = int(d / 0.74)
    for j in range(m + 1):
        z = -d / 2 + d * j / m
        for i in range(n):
            (x0, y0), (x1, y1) = curve(math.pi * i / n), curve(math.pi * (i + 1) / n)
            bars.rod((x0, y0 + 0.15, z), (x1, y1 + 0.15, z), 0.014, 0.014, 4)
            if j < m and r.random() > p.get("broken", 0.14):
                panes.quad((x0, y0 + 0.17, z), (x0, y0 + 0.17, z + d / m), (x1, y1 + 0.17, z + d / m), (x1, y1 + 0.17, z))
    bars.build("roeden", iron, root, smooth=False)
    panes.build("dakglas", gevel.combino._glass("beursglas", (0.8, 0.86, 0.85), 0.12), root, smooth=False)
    # his lamps, dead: a hoop of iron with a ring of bulbs, on a long rod
    def hoop(e):
        acc = Acc()
        for i in range(24):
            a, b = 2 * math.pi * i / 24, 2 * math.pi * (i + 1) / 24
            for q, y in ((0.8, 0.0), (0.8, 0.14)):
                acc.rod((q * math.cos(a), y, q * math.sin(a)), (q * math.cos(b), y, q * math.sin(b)), 0.016, 0.016, 6)
        for i in range(4):
            a = math.pi / 2 * i
            acc.rod((0.8 * math.cos(a), 0.14, 0.8 * math.sin(a)), (0.0, 0.9, 0.0), 0.01, 0.01, 6)
        acc.rod((0.0, 0.9, 0.0), (0.0, 6.4, 0.0), 0.014, 0.014, 6)
        acc.build("hoepel", iron, e)
        for i in range(12):
            a = 2 * math.pi * i / 12
            kit.lathe(e, "bol", [(0.0, -0.3), (0.08, -0.27), (0.11, -0.18), (0.08, -0.08), (0.03, -0.03), (0.03, 0.02)], builders.material({"color": [0.3, 0.28, 0.23], "rough": 0.12, "noise": 0.4, "bevel": 0.0}), (0.8 * math.cos(a), 0.0, 0.8 * math.sin(a)), 14)
    put = stamped(root, hoop)
    for z in (-13.2, -4.4, 4.4, 13.2):
        put(0.0, 7.6, z)


def ends(e, w, h, brick, pale, stone, dark, clock):
    """A short end: three tall blind arches, the word over them in stone, a clock that stopped."""
    acc = Acc()
    q, sp = 2.35, 5.6
    ys = sorted({0.0, h, sp} | {sp + q * math.sin(math.pi / 2 * i / 16) for i in range(17)} | {h * i / 20 for i in range(21)})
    mids = [w / 2 + s * 6.0 for s in (-1, 0, 1)]
    for y0, y1 in zip(ys, ys[1:]):
        if y1 - y0 < 1e-4:
            continue
        f = lambda y: q if y <= sp else math.sqrt(max(0.0, q * q - (y - sp) ** 2))
        x0 = x1 = 0.0
        for m, a, b in [(m, f(y0 + 1e-5), f(y1 - 1e-5)) if y1 <= sp + q + 1e-6 else (m, 0.0, 0.0) for m in mids] + [(w, 0.0, 0.0)]:
            acc.quad((x0, y0, 0.0), (m - a, y0, 0.0), (m - b, y1, 0.0), (x1, y1, 0.0))
            x0, x1 = m + a, m + b
    acc.build("kopmuur", brick, e, smooth=False)
    glass = gevel.combino._glass("oud_glas", (0.5, 0.54, 0.52), 0.85)
    iron = builders.material(gevel.IRON)
    for m in mids:
        line = [(m - q, 0.0)] + _round(m, sp, q, 20) + [(m + q, 0.0)]
        sweep(e, line, [(0.0, -0.3), (0.0, -0.04), (0.03, 0.0)], brick, "dagkant")
        sweep(e, _round(m, sp, q + 0.2, 24), [(-0.18, 0.0), (-0.16, 0.06), (0.16, 0.06), (0.18, 0.0)], stone, "boogband")
        for s in (-1, 1):
            kit.soft(e, "impost", (m + s * (q + 0.14), sp - 0.13, -0.1), (0.5, 0.26, 0.5), stone, 0.02, 3)
        manor.slab(at, m - q - 0.05, m + q + 0.05, 0.0, 2.6, -0.32, -0.26, pale, "borstwering", e)
        bars = Acc()
        for k in range(1, 6):
            bars.box((m - q + 2 * q * k / 6 - 0.03, 2.6, -0.28), (m - q + 2 * q * k / 6 + 0.03, sp + math.sqrt(max(0.0, q * q - (2 * q * k / 6 - q) ** 2)), -0.22))
        for k in range(1, 8):
            y = 2.6 + 0.62 * k
            half = q if y < sp else math.sqrt(max(0.0, q * q - (y - sp) ** 2))
            bars.box((m - half, y - 0.02, -0.28), (m + half, y + 0.02, -0.23))
        bars.build("raamwerk", iron, e, smooth=False)
        kit.mesh("kopglas", [(m - q, 2.6, -0.26), (m + q, 2.6, -0.26), (m + q, sp + q, -0.26), (m - q, sp + q, -0.26)], [(0, 1, 2, 3)], glass, e)
        kit.mesh("nacht", [(m - q, 0.0, -0.31), (m + q, 0.0, -0.31), (m + q, sp + q, -0.31), (m - q, sp + q, -0.31)], [(0, 1, 2, 3)], dark, e)
    manor.run(at, 0.0, w, 9.0, [(-0.02, 0.0), (0.08, 0.0), (0.16, 0.12), (0.16, 0.24), (-0.02, 0.3)], stone, "lijst", e)
    if clock:
        ink = builders.material({"color": [0.02, 0.017, 0.012], "rough": 0.5, "bevel": 0.0})
        face = kit.lathe(e, "klok", [(0.0, 0.0), (1.0, 0.0), (1.04, 0.05), (1.16, 0.07), (1.2, 0.0)], stone, (0, 0, 0), 48, caps=False)
        face.rotation_euler[0], face.location = math.radians(90), builders.g2b((w / 2, 11.0, 0.03))
        marks = Acc()
        for k in range(12):
            a = 2 * math.pi * k / 12
            marks.rod((w / 2 + 0.92 * math.sin(a), 11.0 + 0.92 * math.cos(a), 0.05), (w / 2 + 0.7 * math.sin(a), 11.0 + 0.7 * math.cos(a), 0.05), 0.03, 0.03, 4)
        for a, L in ((2 * math.pi * 3.2 / 12, 0.5), (2 * math.pi * 12 / 60, 0.84)):       # twelve past three: the register's last line
            marks.rod((w / 2, 11.0, 0.07), (w / 2 + L * math.sin(a), 11.0 + L * math.cos(a), 0.07), 0.035, 0.015, 6)
        marks.build("wijzers", ink, e)


# ── Who's in it ──────────────────────────────────────────────────────────────────
def baren(root, p, w, h, d):
    """The dead, in rows: each in builder's film and rope, a card with a number tied on; none laid quite straight, a few on
    boards, and here and there a flower, a coat, a child's length of it."""
    r = random.Random(p.get("seed", 2))
    rows, abreast, gone = p.get("rows", 6), p.get("abreast", 3), {tuple(q) for q in p.get("gone", ())}
    card = builders.material({"color": [0.5, 0.46, 0.36], "rough": 0.75, "noise": 0.4, "bevel": 0.0})
    ink = builders.material({"color": [0.02, 0.02, 0.03], "rough": 0.7, "bevel": 0.0})
    number = p.get("from", 1)
    for j in range(rows):
        for i in range(abreast):
            number += 1
            if (j, i) in gone:
                continue
            x, z = -w / 2 + w * (i + 0.5) / abreast + r.gauss(0, 0.05), -d / 2 + d * (j + 0.5) / rows + r.gauss(0, 0.035)
            turn = r.choice((0, 180)) + r.gauss(0, 3.0)
            small = r.random() < 0.09
            hero_props.place(root, "corpse_bag", at=(x, 0.0, z), yaw=turn, roll=0.0, scale=r.uniform(0.6, 0.72) if small else r.uniform(0.95, 1.06))
            tag = _at(root, x + r.uniform(-0.7, 0.7), 0.31 if not small else 0.21, z + 0.05)
            tag.rotation_euler = (math.radians(r.uniform(-18, 4)), math.radians(r.uniform(-8, 8)), math.radians(r.uniform(-30, 30)))
            kit.soft(tag, "kaartje", (0, 0, 0), (0.15, 0.003, 0.1), card, 0.001, 1)
            street.text(tag, f"{number:03d}", (0.0, 0.0, 0.0), 0.055, ink, "DejaVuSansMono-Bold.ttf", 0.0).rotation_euler = (0, 0, 0)


def leeg(root, p, w, h, d):
    """A wrapping with nobody in it: slit from end to end from within, its edges standing up, the rope burst."""
    from mathutils import noise
    film = builders.material({"color": [0.012, 0.012, 0.014], "color2": [0.03, 0.031, 0.034], "rough": 0.2, "noise": 0.7, "grime": 0.6, "silt": 0.5, "bevel": 0.0})
    V, F, nu, nv = [], [], 70, 36
    for j in range(nv + 1):
        t = 2 * j / nv - 1                                    # (-1 and 1: the two lips of the slit, thrown outward)
        for i in range(nu + 1):
            u = 2 * i / nu - 1
            open_ = max(0.0, 1 - u * u) ** 0.5
            x = w / 2 * u + 0.03 * noise.noise((u * 5, t * 4, 7.0))
            z = d / 2 * t * (0.35 + 0.65 * open_)
            lip = max(0.0, abs(t) - 0.45) / 0.55
            y = 0.012 + 0.2 * open_ * math.sin(math.pi * min(1.0, lip * 1.15)) + 0.05 * abs(noise.noise((u * 7, t * 5, 1.0))) + 0.025 * abs(noise.noise((u * 19, t * 13, 4.0)))
            V.append((x, y, z))
    F = [(j * (nu + 1) + i, (j + 1) * (nu + 1) + i, (j + 1) * (nu + 1) + i + 1, j * (nu + 1) + i + 1) for j in range(nv) for i in range(nu)]
    ob = manor.fab("folie", V, F, film, root, 60)
    ob.modifiers.new("dik", "SOLIDIFY").thickness = 0.002
    rope = builders.material({"color": [0.2, 0.16, 0.09], "rough": 0.85, "bevel": 0.0})
    r = random.Random(4)
    for u in (-0.6, -0.1, 0.45):                              # the ropes, burst
        for s in (-1, 1):
            pts = [(w / 2 * u + 0.05 * math.sin(k * 0.9 + u * 9), 0.018 + 0.05 * (k < 3), s * (d * 0.3 + 0.055 * k)) for k in range(int(r.uniform(6, 11)))]
            manor.tube(pts, 0.007, rope, 6, "touw").parent = root


def _doek():
    """A sheet that light comes through: white once, a brown tide line along its hem."""
    import bpy
    m = bpy.data.materials.get("schermdoek")
    if m:
        return m
    m = bpy.data.materials.new("schermdoek")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    out, both = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeMixShader")
    front, through = n.new("ShaderNodeBsdfDiffuse"), n.new("ShaderNodeBsdfTranslucent")
    at, xyz, wave = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeTexNoise")
    wave.inputs["Scale"].default_value, wave.inputs["Detail"].default_value = 3.5, 6.0
    add, ramp = n.new("ShaderNodeMath"), n.new("ShaderNodeValToRGB")
    add.operation, add.use_clamp = "MULTIPLY_ADD", True
    add.inputs[1].default_value = 0.45
    link(at.outputs["Generated"], xyz.inputs[0])
    link(at.outputs["Object"], wave.inputs["Vector"])
    link(wave.outputs[0], add.inputs[0])
    up = n.new("ShaderNodeMath")
    up.operation = "SUBTRACT"
    link(xyz.outputs["Z"], up.inputs[0])
    up.inputs[1].default_value = 0.2
    link(up.outputs[0], add.inputs[2])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.08, (0.05, 0.034, 0.02, 1)
    e[1].position, e[1].color = 0.62, (0.52, 0.52, 0.49, 1)
    for x, c in ((0.27, (0.2, 0.15, 0.09, 1)), (0.3, (0.1, 0.062, 0.03, 1)), (0.33, (0.38, 0.35, 0.29, 1))):
        e.new(x).color = c
    link(add.outputs[0], ramp.inputs[0])
    for b in (front, through):
        link(ramp.outputs[0], b.inputs["Color"])
    both.inputs[0].default_value = 0.42
    link(front.outputs[0], both.inputs[1])
    link(through.outputs[0], both.inputs[2])
    link(both.outputs[0], out.inputs["Surface"])
    return m


def scherm(root, p, w, h, d):
    """A hospital screen: a sheet laced in a steel frame, on feet with wheels. "wide" leaves of w/leaves each, folded like a letter Z."""
    from mathutils import noise
    steel = builders.material({"color": [0.42, 0.43, 0.42], "rough": 0.3, "metal": 0.9, "noise": 0.5, "grime": 0.6, "silt": 0.5, "bevel": 0.0})
    tyre = builders.material({"color": [0.03, 0.03, 0.03], "rough": 0.7, "bevel": 0.0})
    n, seed, x, z = p.get("leaves", 2), p.get("seed", 1), -w / 2 * 0.94, 0.0
    for k in range(n):
        a = math.radians(p.get("fold", 18)) * (1 if k % 2 else -1)
        long = w / n
        x1, z1 = x + long * math.cos(a), z + long * math.sin(a)
        at = lambda u, y, q=0.0: (x + (x1 - x) * u - math.sin(a) * q, y, z + (z1 - z) * u + math.cos(a) * q)
        manor.tube([at(0, 0.09), at(0, h - 0.06), at(0.04, h), at(0.96, h), at(1, h - 0.06), at(1, 0.09)], 0.012, steel, 8, "raam").parent = root
        manor.tube([at(0, 0.3), at(1, 0.3)], 0.009, steel, 8, "raam").parent = root
        for u in (0.0, 1.0):
            manor.tube([at(u, 0.09, -0.2), at(u, 0.11, 0.0), at(u, 0.09, 0.2)], 0.011, steel, 8, "poot").parent = root
            for q in (-0.2, 0.2):
                kit.soft(root, "wiel", at(u, 0.035, q), (0.05, 0.066, 0.05), tyre, 0.02, 3)
        nu, nv, V = 46, 40, []
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu, j / nv
                slack = math.sin(math.pi * v) ** 0.6
                q = slack * (0.022 * math.sin(u * 40 + 3 * noise.noise((u * 3, v * 2, seed + k))) + 0.045 * noise.noise((u * 2.2, v * 1.7, seed + 5.0 * k)))
                V.append(at(0.03 + 0.94 * u, 0.33 + (h - 0.37) * v - 0.012 * abs(math.sin(u * math.pi * 7)) * (v > 0.99), q))
        manor.fab("doek", V, [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)], _doek(), root, 60)
        x, z = x1, z1


kit.PROPS.update({"beurshal": beurshal, "baren": baren, "leeg": leeg, "scherm": scherm})
