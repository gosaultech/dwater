# damned_waters/tools/blender/gaper.py
# Purpose: a gaper: the carved and painted head old Dutch chemists hung out, mouth wide, tongue out, a patient taking his pill. Ours is a
# fool in a three-horned cap. He's cut the way a carver would: a block of simple solids melted together, then what isn't face taken away.
#   {"type": "gaper", "size": [0.9, 1.3, 0.9]}     hung on its iron bracket at y 0 (its neck), looking along +z; a rosary round it
#
# ELI5: a snowman's logic with a wood-carver's knife: balls stuck on, holes scooped out, then paint.
import math

import numpy as np

import builders
import kit
import manor
import street
from winkels import MESSING, STAAL, under

GRID = 0.0085                                            # m (of a head 0.8 high) between two samples: fine enough for an eyelid


class Hout:
    """A block to carve: signed distances on a grid (below 0 is wood)."""

    def __init__(self, lo, hi):
        self.lo = np.array(lo, np.float32)
        self.n = [int((b - a) / GRID) + 1 for a, b in zip(lo, hi)]
        self.X, self.Y, self.Z = np.meshgrid(*(np.arange(k, dtype=np.float32) * GRID + a for k, a in zip(self.n, lo)), indexing="ij")
        self.d = np.full(self.n, 9.0, np.float32)

    def ball(self, c, r):
        r = np.broadcast_to(np.array(r, np.float32), 3)
        p = [(q - a) / b for q, a, b in zip((self.X, self.Y, self.Z), c, r)]
        k0 = np.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2)
        k1 = np.sqrt((p[0] / r[0]) ** 2 + (p[1] / r[1]) ** 2 + (p[2] / r[2]) ** 2) + 1e-6
        return k0 * (k0 - 1.0) / k1

    def staaf(self, a, b, ra, rb=None):
        rb = ra if rb is None else rb
        a, b = np.array(a, np.float32), np.array(b, np.float32)
        u = b - a
        t = np.clip(((self.X - a[0]) * u[0] + (self.Y - a[1]) * u[1] + (self.Z - a[2]) * u[2]) / float(u @ u + 1e-9), 0, 1)
        return np.sqrt((self.X - a[0] - u[0] * t) ** 2 + (self.Y - a[1] - u[1] * t) ** 2 + (self.Z - a[2] - u[2] * t) ** 2) - (ra + (rb - ra) * t)

    def add(self, e, k=0.03):
        h = np.clip(0.5 + 0.5 * (self.d - e) / k, 0, 1)
        self.d = self.d * (1 - h) + e * h - k * h * (1 - h)
        return self

    def cut(self, e, k=0.015):
        h = np.clip(0.5 - 0.5 * (self.d + e) / k, 0, 1)
        self.d = self.d * (1 - h) - e * h + k * h * (1 - h)
        return self

    def front(self, x, y):
        """How far forward the wood comes at (x, y)."""
        i, j = int((x - self.lo[0]) / GRID), int((y - self.lo[1]) / GRID)
        inside = np.nonzero(self.d[i, j] < 0)[0]
        return float(self.lo[2] + inside[-1] * GRID) if len(inside) else 0.0

    def build(self, name, m, root, k):
        import openvdb
        g = openvdb.FloatGrid(9.0)
        g.copyFromArray(self.d.astype(float))
        V, F = g.convertToQuads(isovalue=0.0)
        V = V * GRID + self.lo
        return kit.mesh(name, [tuple(float(c) * k for c in v) for v in V], [tuple(int(i) for i in f)[::-1] for f in F], m, root, smooth=True)


def gezicht():
    h = Hout((-0.42, -0.95, -0.42), (0.42, 0.5, 0.56))
    h.add(h.ball((0, 0, 0), (0.29, 0.38, 0.33))).add(h.ball((0, -0.38, 0.07), (0.2, 0.2, 0.22)), 0.09)          # skull, jaw dropped
    for s in (-1, 1):
        h.add(h.ball((s * 0.165, -0.07, 0.215), (0.09, 0.075, 0.075)), 0.06)                                  # cheeks
        h.add(h.staaf((s * 0.05, 0.165, 0.3), (s * 0.205, 0.105, 0.225), 0.032, 0.024), 0.045)                    # brows, up in the middle
        h.add(h.ball((s * 0.3, 0.0, 0.0), (0.035, 0.09, 0.062)), 0.02).cut(h.ball((s * 0.335, 0.0, 0.015), (0.022, 0.058, 0.036)), 0.012)
    h.add(h.staaf((0, 0.1, 0.32), (0, -0.075, 0.415), 0.034, 0.052), 0.035)                                       # nose
    for s in (-1, 1):
        h.add(h.ball((s * 0.048, -0.09, 0.365), (0.032, 0.03, 0.036)), 0.018).cut(h.ball((s * 0.026, -0.128, 0.39), (0.014, 0.018, 0.02)), 0.008)
        h.cut(h.ball((s * 0.122, 0.045, 0.335), (0.074, 0.056, 0.075)), 0.03)                                     # sockets
        h.add(h.ball((s * 0.12, 0.035, 0.235), 0.079), 0.012)                                                   # lids, before they're opened
        h.cut(h.ball((s * 0.12, 0.028, 0.315), (0.059, 0.037, 0.07)), 0.006)
        h.cut(h.staaf((s * 0.075, -0.08, 0.375), (s * 0.165, -0.27, 0.285), 0.011), 0.02)                         # from the nose round the mouth
        h.cut(h.staaf((s * 0.07, -0.02, 0.335), (s * 0.16, -0.035, 0.29), 0.006), 0.012)                          # bags under the eyes
    for i, y in enumerate((0.215, 0.255, 0.295)):                                                               # a forehead in folds
        for s in (-1, 1):
            h.cut(h.staaf((0, y + 0.012, h.front(0.0, y + 0.012) + 0.002), (s * 0.13, y - 0.012 * i, h.front(0.13, y - 0.012 * i) + 0.002), 0.0065), 0.012)
    ring = []
    for i in range(28):                                      # lips, laid on the wood as it stands, then the mouth cut
        t = 6.2832 * i / 28
        x, y = 0.128 * math.cos(t), -0.305 + 0.142 * math.sin(t)
        ring.append((x, y, h.front(x, y) - 0.004))
    h.cut(h.ball((0, -0.305, 0.3), (0.112, 0.126, 0.24)), 0.015)
    h.add(h.staaf((0, -0.45, -0.06), (0, -0.95, -0.08), 0.15, 0.17), 0.06)
    lips = Hout((-0.2, -0.5, 0.0), (0.2, -0.12, 0.5))
    for a, b in zip(ring, ring[1:] + ring[:1]):
        lips.add(lips.staaf(a, b, 0.024), 0.004)
    return h, lips


def tong():
    h = Hout((-0.14, -0.72, 0.0), (0.14, -0.2, 0.6))
    way = [(0, -0.36, 0.1), (0, -0.375, 0.24), (0, -0.385, 0.34), (0, -0.42, 0.42), (0, -0.49, 0.455), (0, -0.57, 0.45)]
    for (a, b), w in zip(zip(way, way[1:]), (0.062, 0.066, 0.068, 0.066, 0.058)):
        for s in (-1, -0.5, 0, 0.5, 1):
            h.add(h.staaf((s * w * 0.55, a[1], a[2]), (s * w * 0.55, b[1], b[2]), 0.027), 0.02)
    for a, b in zip(way[1:], way[2:]):
        n = np.array((0, b[2] - a[2], a[1] - b[1]))
        n = n / np.linalg.norm(n) * 0.031
        h.cut(h.staaf((0, a[1] + n[1], a[2] + n[2]), (0, b[1] + n[1], b[2] + n[2]), 0.007), 0.012)
    return h


def muts():
    """The fool's cap in two halves, red and green, a horn each and one between, all fallen over."""
    out = []
    for s in (-1, 1):
        h = Hout((-0.75, -0.2, -0.5), (0.75, 0.95, 0.6))
        cap = h.ball((0, 0.03, -0.02), (0.335, 0.4, 0.375))
        h.add(np.maximum(cap, -(h.Y - 0.205 - 0.34 * (-(h.Z - 0.1)) * -0.9 * (h.Z < 0.1) - 0.0)), 0.01)
        way = [(s * 0.13, 0.33, 0.0), (s * 0.27, 0.52, 0.02), (s * 0.44, 0.56, 0.05), (s * 0.57, 0.44, 0.08), (s * 0.6, 0.29, 0.1)]
        for (a, b), r in zip(zip(way, way[1:]), ((0.17, 0.125), (0.125, 0.09), (0.09, 0.055), (0.055, 0.03))):
            h.add(h.staaf(a, b, *r), 0.03)
        h.d = np.maximum(h.d, -s * h.X)
        out.append((h, way[-1]))
    h = Hout((-0.3, 0.2, -0.3), (0.35, 1.0, 0.75))
    way = [(0, 0.34, 0.0), (0.02, 0.6, 0.06), (0.05, 0.68, 0.24), (0.07, 0.6, 0.4), (0.08, 0.46, 0.47)]
    for (a, b), r in zip(zip(way, way[1:]), ((0.15, 0.115), (0.115, 0.08), (0.08, 0.05), (0.05, 0.028))):
        h.add(h.staaf(a, b, *r), 0.03)
    out.append((h, way[-1]))
    return out


def gaper(root, p, w, h, d):
    k = p.get("scale", h / 1.6)
    verf = lambda c, c2, **q: builders.material({"color": c, "color2": c2, "rough": 0.34, "noise": 0.75, "noise_scale": 22.0, "grime": 0.9, "streaks": 0.4, "silt": 0.0, "bevel": 0.0, **q})
    huid, rood, groen = verf([0.36, 0.2, 0.125], [0.27, 0.13, 0.075]), verf([0.27, 0.022, 0.016], [0.13, 0.02, 0.014]), verf([0.02, 0.095, 0.05], [0.014, 0.05, 0.03])
    goud, wit, zwart = builders.material(dict(MESSING, rough=0.34)), verf([0.5, 0.45, 0.34], [0.36, 0.3, 0.2]), builders.material({"color": [0.008, 0.006, 0.006], "rough": 0.3, "bevel": 0.0})
    head = under(root, "hoofd", (0, 0.92 * k, 0), 0, 0, p.get("bow", 10))
    face, lips = gezicht()
    face.build("gezicht", huid, head, k)
    lips.build("lippen", verf([0.3, 0.035, 0.03], [0.18, 0.025, 0.02]), head, k)
    tong().build("tong", verf([0.42, 0.05, 0.05], [0.26, 0.03, 0.03], rough=0.2), head, k)
    S = lambda *c: tuple(q * k for q in c)
    kit.lathe(head, "keel", [(0.0, 0.0), (0.09 * k, 0.0), (0.09 * k, 0.01), (0.0, 0.01)], zwart, S(0, -0.3, 0.12), 20)
    for s in (-1, 1):
        street.ball(head, "oog", S(s * 0.12, 0.03, 0.238), 0.07 * k, wit, 28)
        a, b = math.radians(26), 0.0708                      # rolled up till hardly any of them shows
        for r, m in ((0.03, verf([0.05, 0.09, 0.13], [0.03, 0.05, 0.08])), (0.014, zwart)):
            e = under(head, "iris", S(s * 0.12, 0.03 + b * math.sin(a), 0.238 + b * math.cos(a)), 0, 0, 90 - 26)
            kit.lathe(e, "iris", [(0.0, (0.0012 if r < 0.02 else 0.0) * k), (r * k, (-0.003 if r > 0.02 else 0.0006) * k), (r * k, -0.012 * k)], m, (0, 0, 0), 24)
    for row, y, n in ((1, -0.205, 8), (-1, -0.405, 6)):      # teeth, one gone
        for i in range(n):
            if (row, i) == (1, 5):
                continue
            t = (i + 0.5) / n * 2 - 1
            c = S(0.088 * t * (1.0 if row > 0 else 0.8), y + 0.018 * t * t * row * -1, 0.335 - 0.05 * t * t - (0.03 if row < 0 else 0.0))
            kit.soft(head, "tand", c, S(0.02, 0.036, 0.016), wit, 0.006 * k, 3)
    for (h_, tip), m in zip(muts(), (rood, groen, goud)):
        h_.build("muts", m, head, k)
        kit.lathe(head, "bel", [(0.0, 0.05 * k), (0.012 * k, 0.045 * k), (0.03 * k, 0.03 * k), (0.042 * k, 0.0), (0.036 * k, -0.026 * k), (0.02 * k, -0.04 * k), (0.0, -0.043 * k)], goud, S(tip[0], tip[1] - 0.05, tip[2]), 24)
    n = 14                                                   # his collar: points, red and green, a bell on each
    for i in range(n):
        a0, a1 = 6.2832 * i / n, 6.2832 * (i + 1) / n
        am = (a0 + a1) / 2
        P = [S(0.16 * math.cos(a0), -0.55, -0.07 + 0.16 * math.sin(a0)), S(0.16 * math.cos(a1), -0.55, -0.07 + 0.16 * math.sin(a1)), S(0.31 * math.cos(a1), -0.62, -0.07 + 0.31 * math.sin(a1)), S(0.43 * math.cos(am), -0.76, -0.07 + 0.43 * math.sin(am)), S(0.31 * math.cos(a0), -0.62, -0.07 + 0.31 * math.sin(a0))]
        lo = [(x, y - 0.016 * k, z) for x, y, z in P]
        kit.mesh("kraag", P + lo, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(j, (j + 1) % 5, 5 + (j + 1) % 5, 5 + j) for j in range(5)], (rood, groen)[i % 2], head)
        street.ball(head, "belletje", (P[3][0], P[3][1] - 0.018 * k, P[3][2]), 0.017 * k, goud, 14)
    iron = builders.material(dict(STAAL, color=[0.05, 0.05, 0.05], rust=0.6))
    manor.tube([S(0, -0.02, -0.07), S(0, 0.2, -0.09)], 0.03 * k, iron, 14, "pen").parent = root
    manor.tube([(0, 0.0, -0.09 * k), (0, -0.02 * k, -d * 0.62), (0, -0.02 * k, -d * 0.7)], 0.02 * k, iron, 14, "arm").parent = root
    manor.tube([(0, -0.02 * k, -0.12 * k), (0, -0.2 * k, -0.3 * k), (0, -0.42 * k, -d * 0.68)], 0.013 * k, iron, 12, "schoor").parent = root
    if p.get("rosary", True):                                # somebody's rosary, round his neck and hanging off his collar
        hout, cross = builders.material({"color": [0.06, 0.02, 0.012], "rough": 0.3, "bevel": 0.0}), builders.material(STAAL)
        way = []
        for i in range(52):
            t = 6.2832 * i / 52
            way.append(S(0.27 * math.cos(t), -0.565 - 0.33 * max(0.0, math.sin(t)) ** 2, -0.07 + (0.27 if math.sin(t) < 0 else 0.42) * math.sin(t)))
        for c in way:
            street.ball(head, "kraal", c, 0.0115 * k, hout, 12)
        x, y, z = way[13]
        for i in range(4):
            street.ball(head, "kraal", (x, y - (0.03 + 0.028 * i) * k, z), 0.0115 * k, hout, 12)
        kit.soft(head, "kruis", (x, y - 0.2 * k, z), S(0.014, 0.12, 0.008), cross, 0.002, 2)
        kit.soft(head, "kruis", (x, y - 0.175 * k, z), S(0.07, 0.014, 0.008), cross, 0.002, 2)


kit.PROPS["gaper"] = gaper
