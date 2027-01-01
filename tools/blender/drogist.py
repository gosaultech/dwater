# damned_waters/tools/blender/drogist.py
# Purpose: the trade of Drogisterij van der Linden: shop shelving that has gone over like dominoes, wall cases of brown bottles, the carved
# gaper over the counter with his tongue out, and the candles that made a saint of him.
#   {"type": "gondel", "size": [2.6, 1.6, 0.6], "lean": 38}   double-sided shelving on its feet, tipped `lean` degrees toward +z about its foot
#   {"type": "drogistkast", "size": [2.4, 2.6, 0.36]}         a wall case: bottles, jars and packets; its back at z 0
#   {"type": "gaper", "size": [0.8, 1.1, 0.8]}                the head on its bracket, looking along +z; a rosary round it
#   {"type": "altaar", "size": [1.6, 0, 0.5], "count": 24}    candles of every kind, burnt to different heights, the wax run together
#   {"type": "flesjes", "size": [2, 0, 1.4], "count": 60}     bottles over the floor
#
# ELI5: the chemist's shop sign, promoted to a saint by people who had run out of better ones.
import math
import random

import apotheek
import builders
import kit
import manor
import street
import winkels
from apotheek import Sheet, packet, stuff
from winkels import MESSING, STAAL, under

VERF = {"manor": "paint", "color": [0.3, 0.29, 0.22]}
FLES = [(0.0, 0.0), (0.88, 0.0), (1.0, 0.04), (1.0, 0.62), (0.86, 0.72), (0.42, 0.8), (0.4, 0.94), (0.0, 0.94)]
DOP = [(0.0, 0.92), (0.5, 0.92), (0.5, 1.06), (0.0, 1.06)]


class Draai:
    """Many turned things of one material as one mesh: add(profile, R, H, at, tipped)."""

    def __init__(self, n=14):
        self.v, self.f, self.n = [], [], n

    def add(self, prof, R, H, at, lie=None):
        k, n = len(self.v), self.n
        for q, y in prof:
            for i in range(n):
                t = 6.2832 * i / n
                x, u, z = q * R * math.cos(t), y * H, q * R * math.sin(t)
                if lie is not None:                          # (on its side, its neck pointing `lie`)
                    x, u, z = u * math.cos(lie) - z * math.sin(lie), x + R, u * math.sin(lie) + z * math.cos(lie)
                self.v.append((at[0] + x, at[1] + u, at[2] + z))
        self.f += [(k + j * n + (i + 1) % n, k + j * n + i, k + (j + 1) * n + i, k + (j + 1) * n + (i + 1) % n) for j in range(len(prof) - 1) for i in range(n)]

    def build(self, name, m, root):
        return kit.mesh(name, self.v, self.f, m, root, smooth=True) if self.f else None


class Waren:
    """Bottles, pots and packets, gathered by what they're made of, then built a mesh each."""

    def __init__(self, r):
        self.r, self.bruin, self.wit, self.dop, self.label, self.pak = r, Draai(), Draai(), Draai(10), Draai(14), Sheet()
        self.groen = Draai()

    def fles(self, x, y, z, k=1.0, lie=None):
        r = self.r
        R, H = 0.026 * k * r.uniform(0.85, 1.3), 0.15 * k * r.uniform(0.8, 1.25)
        body = r.choices((self.bruin, self.wit, self.groen), (6, 3, 1))[0]
        body.add(FLES, R, H, (x, y, z), lie)
        self.dop.add(DOP, R * 0.95, H, (x, y, z), lie)
        self.label.add([(1.012, 0.14), (1.012, 0.54)], R, H, (x, y, z), lie)

    def build(self, root):
        m = stuff()
        self.bruin.build("bruin", m["amber"], root)
        self.wit.build("wit", builders.material({"color": [0.46, 0.45, 0.4], "rough": 0.3, "noise": 0.3, "grime": 0.5, "bevel": 0.0}), root)
        self.groen.build("groen", builders.material({"color": [0.03, 0.15, 0.09], "rough": 0.12, "bevel": 0.0}), root)
        self.dop.build("dop", builders.material(winkels.ZWART), root)
        self.label.build("etiket", builders.material({"color": [0.42, 0.37, 0.27], "color2": [0.22, 0.12, 0.08], "noise": 0.9, "noise_scale": 30.0, "rough": 0.7, "bevel": 0.0}), root)
        self.pak.build("pakjes", m["pack"], root)


def plank(W, root, r, x0, x1, y, z0, z1, room, full, m):
    """Fill one shelf from x0 to x1 with runs of the same thing."""
    x = x0 + 0.03
    while x < x1 - 0.05:
        run, kind = r.uniform(0.1, 0.35), r.random()
        if r.random() > full:
            x += run
            continue
        end = min(x1 - 0.03, x + run)
        k = min(1.5, room / 0.2) * r.uniform(0.7, 1.0)
        while x < end:
            z = r.uniform(z0 + 0.05, z1 - 0.03)
            if kind < 0.6:
                W.fles(x, y, z, k, r.uniform(0, 6.28) if r.random() < 0.05 else None)
                x += 0.066 * k
            else:
                packet(W.pak, root, r, x + 0.03, y + 0.001, z, r.gauss(0, 0.12), m)
                x += 0.085


def gondel(root, p, w, h, d):
    r, m = random.Random("%s gondel" % p.get("seed", 1)), stuff()
    white, steel = builders.material({"color": [0.2, 0.205, 0.185], "color2": [0.13, 0.13, 0.115], "rough": 0.42, "noise": 0.4, "grime": 0.8, "silt": 0.7, "rust": 0.25, "bevel": 0.002}), builders.material(dict(STAAL, rust=0.3))
    lean = p.get("lean", 0)
    e = under(root, "val", (0, 0.0, d / 2 if lean else 0), 0, 0, lean)
    g = under(e, "gondel", (0, 0, -d / 2 if lean else 0))
    kit.soft(g, "voet", (0, 0.07, 0), (w, 0.14, d), white, 0.006, 2)
    kit.soft(g, "rug", (0, h / 2, 0), (w, h, 0.03), white, 0.004, 1)
    for s in (-1, 1):
        kit.soft(g, "wang", (s * (w / 2 - 0.012), h / 2, 0), (0.024, h, d * 0.72), white, 0.004, 1)
        q = under(g, "kopkant", (s * w / 2, 0, 0), 90 * s)       # its end: slotted uprights, a card in a frame, a hook strip
        for x in (-d * 0.33, d * 0.33):
            kit.soft(q, "staander", (x, h / 2, 0.006), (0.032, h - 0.02, 0.014), steel, 0.002, 1)
            slots = street.Acc()
            for i in range(int(h / 0.05)):
                slots.box((x - 0.004, 0.06 + 0.05 * i, 0.013), (x + 0.004, 0.085 + 0.05 * i, 0.0136))
            slots.build("sleuf", builders.material(winkels.ZWART), q, smooth=False)
        kaart(q, r, d * 0.5, h * 0.52, h * 0.36)
    kit.soft(g, "kop", (0, h + 0.07, 0), (w, 0.15, 0.04), builders.material({"color": [0.02, 0.13, 0.08], "rough": 0.35, "grime": 0.6, "bevel": 0.0}), 0.006, 2)
    for s in (-1, 1):
        q = under(g, "opschrift", (0, h + 0.035, s * 0.021), 0 if s > 0 else 180)
        street.text(q, p.get("name", "VERBAND"), (0, 0, 0), 0.085, builders.material({"color": [0.5, 0.48, 0.4], "rough": 0.4, "bevel": 0.0}), "DejaVuSans-Bold.ttf", 0.001)
    W, full = Waren(r), p.get("full", 0.85 if not lean else 0.42 if lean < 30 else 0.16)
    n = 4
    for j in range(n):
        y = 0.16 + (h - 0.2) * j / n
        for s in (-1, 1):
            a, b = sorted((s * 0.02, s * d * (0.48 - 0.03 * j)))
            kit.soft(g, "plank", (0, y, (a + b) / 2), (w - 0.05, 0.016, b - a), white, 0.002, 1)
            kit.soft(g, "rail", (0, y + 0.004, s * d * (0.48 - 0.03 * j)), (w - 0.05, 0.034, 0.006), steel, 0.002, 1)
            plank(W, g, r, -w / 2 + 0.03, w / 2 - 0.03, y + 0.009, a, b, (h - 0.2) / n - 0.05, full if (s < 0) == (lean > 0) else full * 0.6, m)
    W.build(g)


def kaart(root, r, w, y, h):
    """A showcard in a steel frame: a bottle, a cross or a smiling sun, and a word."""
    grond = builders.material({"color": r.choice(([0.36, 0.31, 0.2], [0.05, 0.16, 0.13], [0.3, 0.08, 0.05])), "rough": 0.6, "noise": 0.4, "grime": 0.7, "silt": 0.6, "bevel": 0.0})
    inkt, licht = builders.material({"color": [0.02, 0.05, 0.06], "rough": 0.6, "bevel": 0.0}), builders.material({"color": [0.45, 0.42, 0.34], "rough": 0.6, "bevel": 0.0})
    street.lbox(root, "kaart", (-w / 2, y, 0.004), (w / 2, y + h, 0.007), grond)
    for lo, hi in (((-w / 2, y), (w / 2, y + 0.01)), ((-w / 2, y + h - 0.01), (w / 2, y + h)), ((-w / 2, y), (-w / 2 + 0.01, y + h)), ((w / 2 - 0.01, y), (w / 2, y + h))):
        street.lbox(root, "lijst", (*lo, 0.004), (*hi, 0.012), builders.material(STAAL))
    c, R, kind = y + h * 0.58, w * 0.27, r.randrange(3)
    schijf = lambda R, z, m: kit.mesh("schijf", [(R * math.cos(6.2832 * i / 36), c + R * math.sin(6.2832 * i / 36), z) for i in range(36)], [tuple(range(36))], m, root)
    schijf(R, 0.0076, licht)
    if kind == 0:
        for a, b in ((0.16, 0.62), (0.62, 0.16)):
            street.lbox(root, "kruis", (-R * a, c - R * b, 0.0078), (R * a, c + R * b, 0.0084), inkt)
    elif kind == 1:
        kit.mesh("fles", [(x * R, c + v * R, 0.0082) for x, v in ((-0.3, -0.7), (0.3, -0.7), (0.3, 0.15), (0.12, 0.35), (0.12, 0.7), (-0.12, 0.7), (-0.12, 0.35), (-0.3, 0.15))], [tuple(range(8))], inkt, root)
    else:
        for i in range(12):
            t = 6.2832 * i / 12
            kit.mesh("straal", [(R * k * math.cos(t + e), c + R * k * math.sin(t + e), 0.0082) for k, e in ((1.06, -0.12), (1.4, 0.0), (1.06, 0.12))], [(0, 1, 2)], licht, root)
        for x in (-0.3, 0.3):
            street.lbox(root, "oog", (x * R - 0.006, c + R * 0.1, 0.0078), (x * R + 0.006, c + R * 0.35, 0.0084), inkt)
        street.lbox(root, "mond", (-R * 0.35, c - R * 0.4, 0.0078), (R * 0.35, c - R * 0.32, 0.0084), inkt)
    street.text(root, r.choice(("HOEST?", "ZACHT", "FRIS!", "STERK", "GEZOND")), (0, y + h * 0.13, 0.0085), w * 0.17, licht, "DejaVuSans-Bold.ttf", 0.0004)


def drogistkast(root, p, w, h, d):
    r, m = random.Random("%s kast" % p.get("seed", 1)), stuff()
    wood = builders.material(p.get("paint", VERF))
    street.lbox(root, "rug", (-w / 2, 0, 0), (w / 2, h, 0.02), wood)
    kit.soft(root, "onder", (0, 0.42, d / 2 + 0.05), (w, 0.84, d + 0.1), wood, 0.004, 1)
    F, n = (lambda u, v, q: (u, v, d + 0.1 + q)), max(2, round(w / 0.55))
    for i in range(n):
        a, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        manor.rings(F, a + 0.03, b - 0.03, 0.14, 0.78, manor.FIELDED, wood, "deur", root)
        kit.lathe(under(root, "knop", F(b - 0.07 if i % 2 == 0 else a + 0.07, 0.5, 0.02), 0, 0, 90), "knop", [(0.0, 0.0), (0.008, 0.0), (0.007, 0.012), (0.015, 0.022), (0.0, 0.03)], m["brass"], (0, 0, 0), 16)
    kit.soft(root, "blad", (0, 0.86, d / 2 + 0.06), (w + 0.03, 0.035, d + 0.15), builders.material({"manor": "marble", "color": [0.36, 0.35, 0.33], "vein": [0.16, 0.16, 0.17]}), 0.008, 3)
    for i in range(n + 1):
        kit.soft(root, "stijl", (-w / 2 + 0.014 + (w - 0.028) * i / n, (0.88 + h) / 2, d / 2), (0.028, h - 0.88, d), wood, 0.004, 2)
    k = max(3, round((h - 1.0) / 0.32))
    W = Waren(r)
    for j in range(k):
        y = 0.88 + (h - 0.98) * j / k
        if j:
            kit.soft(root, "plank", (0, y, d / 2), (w, 0.022, d - 0.02), wood, 0.003, 2)
        for i in range(n):
            plank(W, root, r, -w / 2 + w * i / n + 0.02, -w / 2 + w * (i + 1) / n - 0.02, y + 0.012, 0.04, d - 0.04, (h - 0.98) / k - 0.06, p.get("full", 0.6), m)
    manor.run(lambda u, v, q: (u, v, d - 0.05 + q), -w / 2 - 0.03, w / 2 + 0.03, h - 0.1, [(0.0, 0.0), (0.06, 0.0), (0.07, 0.03), (0.1, 0.07), (0.12, 0.09), (0.12, 0.13), (0.0, 0.13)], wood, "kroon", root)
    street.lbox(root, "dak", (-w / 2, h - 0.02, 0), (w / 2, h, d), wood)
    W.build(root)


def flesjes(root, p, w, h, d):
    r, m = random.Random("%s flesjes" % p.get("seed", 1)), stuff()
    W = Waren(r)
    for i in range(p.get("count", 50)):
        x, z = r.gauss(0, 0.26) * w, r.gauss(0, 0.26) * d
        if i % 3:
            W.fles(x, 0.006, z, r.uniform(0.8, 1.4), r.uniform(0, 6.28) if r.random() < 0.85 else None)
        else:
            packet(W.pak, root, r, x, 0.006, z, r.uniform(0, 6.28), m, tilt=r.choice((-1.5708, -1.5, 0.0)))
    W.build(root)


def altaar(root, p, w, h, d):
    """Candles: church candles, stubs on saucers, night lights, a birthday's worth on a jar lid; the wax has run and joined."""
    r = random.Random("%s altaar" % p.get("seed", 1))
    wax = [builders.material({"color": c, "rough": 0.42, "noise": 0.3, "bevel": 0.0, "grime": 0.1}) for c in ([0.62, 0.55, 0.4], [0.55, 0.5, 0.42], [0.36, 0.03, 0.02])]
    glow, tin, wick = builders.emissive("altaar_was", (1.0, 0.42, 0.12), 1.6), builders.material(STAAL), builders.material(winkels.ZWART)
    flame = builders.emissive("altaar_vlam", (1.0, 0.5, 0.14), 70.0)
    done = []
    for i in range(p.get("count", 22)):
        for _ in range(30):
            x, z = r.uniform(-0.5, 0.5) * w, r.uniform(-0.5, 0.5) * d
            if all((x - a) ** 2 + (z - b) ** 2 > 0.075 ** 2 for a, b in done):
                break
        done.append((x, z))
        kind, on = r.random(), r.random() > p.get("out", 0.25)
        if kind < 0.35:
            R, H = 0.019, 0.016
            kit.lathe(root, "bakje", [(0.0, 0.0), (R + 0.001, 0.0), (R + 0.001, H + 0.002), (R - 0.001, H)], tin, (x, 0, z), 18, caps=False)
        else:
            R, H = r.choice((0.011, 0.024, 0.034)), r.uniform(0.05, 0.24)
        m = wax[i % 3]
        kit.lathe(root, "kaars", [(0.0, 0.0), (R * 1.25, 0.0), (R * 1.06, H * 0.12), (R, H * 0.4), (R * 0.98, H), (R * 0.7, H - 0.004), (0.0, H - 0.006)], m, (x, 0, z), 18)
        if kind >= 0.35:                                     # what has run down it, and lies round its foot
            for q in range(4):
                a = r.uniform(0, 6.28)
                manor.tube([(x + R * math.cos(a), H, z + R * math.sin(a)), (x + R * 1.08 * math.cos(a), H * r.uniform(0.3, 0.8), z + R * 1.08 * math.sin(a)), (x + R * 1.3 * math.cos(a), 0.002, z + R * 1.3 * math.sin(a))], [0.002, 0.0035, 0.005], m, 6, "druip").parent = root
            kit.lathe(root, "plas", [(0.0, 0.0045), (R * 1.6, 0.004), (R * 2.3, 0.001), (R * 2.4, 0.0)], m, (x, 0, z), 20)
        manor.tube([(x, H - 0.006, z), (x + 0.001, H + 0.009, z)], 0.0011, wick, 5, "pit").parent = root
        if on:
            kit.lathe(root, "warm", [(0.0, H - 0.0052), (R * 0.72, H - 0.0032), (R * 0.97, H + 0.0004), (R * 0.995, H - 0.012)], glow, (x, 0, z), 18, caps=False)
            f = r.uniform(0.8, 1.25)
            kit.lathe(root, "vlam", [(0.0, H + 0.004), (0.0048 * f, H + 0.011), (0.0042 * f, H + 0.02), (0.0015, H + 0.034 * f), (0.0, H + 0.042 * f)], flame, (x, 0, z), 10).visible_shadow = False


kit.PROPS.update({f.__name__: f for f in (gondel, drogistkast, flesjes, altaar)})
