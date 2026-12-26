# tools/blender/wrack.py
# Purpose: what floats: the raft of leaves, twigs, planks, sodden paper, bottles and cans that a flood
# carries and leaves wherever it slows (the "flotsam" prop). Every leaf is leaf-shaped and curled,
# every plank is broken at the ends, the paper sags; no two pieces are alike.
# Coordinates as in street.py (Godot frame, metres); the prop's height is the water's.
#
# ELI5: look into a gutter after a storm. It isn't confetti: it is mostly brown leaves, some twigs,
# and now and then something that used to be somebody's.
import math
import random

from mathutils import noise

import builders
import kit
import manor

LEAF = [(0.0, 0.0), (0.12, 0.26), (0.32, 0.4), (0.56, 0.36), (0.8, 0.19), (1.0, 0.0)]     # half a leaf's outline: along, out (elm: broad below, pointed)
LEAVES = [([0.052, 0.03, 0.014], 0.5), ([0.1, 0.055, 0.016], 0.3), ([0.02, 0.015, 0.011], 0.14), ([0.19, 0.115, 0.022], 0.06)]   # colour, share
SOAKED = {"color": [0.13, 0.115, 0.085], "rough": 0.55, "spec": 0.2, "noise": 0.55, "noise_scale": 11.0, "bevel": 0.0, "grime": 0.6, "dry": True}
TINS = [[0.2, 0.024, 0.018], [0.03, 0.07, 0.05], [0.22, 0.21, 0.2], [0.035, 0.05, 0.1]]


class Heap:
    """Vertices and faces gathered into one mesh a material."""

    def __init__(self):
        self.v, self.f = [], []

    def strip(self, rows):
        """Rows of points, each as long as the next, skinned."""
        b, c = len(self.v), len(rows[0])
        for r in rows:
            self.v += r
        self.f += [(b + j * c + i, b + j * c + i + 1, b + (j + 1) * c + i + 1, b + (j + 1) * c + i) for j in range(len(rows) - 1) for i in range(c - 1)]

    def build(self, name, m, root, sharp=60):
        return manor.fab(name, self.v, self.f, m, root, sharp) if self.v else None


def turn(x, z, a, y=0.0):
    c, s = math.cos(a), math.sin(a)
    return lambda u, v, up=0.0: (x + u * c - v * s, y + up, z + u * s + v * c)


def leaf(heap, r, x, z):
    """One leaf on the water: folded along its rib, its edges and tip lifted as it dried and wetted again."""
    L, at = r.uniform(0.045, 0.1), turn(x, z, r.uniform(0, 6.3), r.uniform(0.001, 0.006))
    wide, fold, cup, bend = r.uniform(0.6, 0.95), r.uniform(-0.12, 0.2), r.uniform(-0.1, 0.22), r.uniform(-0.3, 0.3)
    rows = []
    for t, o in LEAF:
        o *= wide * L
        rib = (t - 0.4, bend * t * t * L)
        up = cup * L * (t - 0.45) ** 2
        rows.append([at(rib[0] * L, rib[1] + s * o, max(0.0, up + abs(s) * fold * o)) for s in (-1, 0, 1)])
    heap.strip(rows)


def twig(heap, r, x, z):
    L, at = r.uniform(0.12, 0.6), turn(x, z, r.uniform(0, 6.3))
    k, R, ph = 6, r.uniform(0.0025, 0.008), r.random() * 90
    rows = []
    for i in range(k + 1):
        t = i / k
        q, rad = 0.09 * L * noise.noise((t * 2.2, ph, 0)) * 4, R * (1.0 - 0.6 * t)
        rows.append([at((t - 0.5) * L, q + rad * math.cos(a), 0.003 + rad * math.sin(a)) for a in (0, 1.57, 3.14, 4.71, 6.28)])
    heap.strip(rows)


def sheet(heap, r, x, z):
    """A sheet of paper gone to cloth: it drapes over the ripple, a corner folded under, its edge torn."""
    at, ph = turn(x, z, r.uniform(0, 6.3), 0.004), r.random() * 90
    L, W = r.choice([(0.297, 0.21), (0.21, 0.148), (0.38, 0.28)])
    rows = []
    for j in range(9):
        row = []
        for i in range(8):
            u, v = (i / 7 - 0.5), (j / 8 - 0.5)
            e = 1.0 + 0.09 * noise.noise((u * 5, v * 5, ph))
            row.append(at(u * L * e, v * W * e, max(0.0, 0.012 * noise.noise((u * 3.5, v * 3.0, ph)) + 0.05 * max(0.0, abs(u) + abs(v) - 0.72) * noise.noise((u, v, ph + 9)))))
        rows.append(row)
    heap.strip(rows)


def plank(heap, r, x, z, scale=1.0):
    """A board torn off something: its two ends snapped, not sawn."""
    at = turn(x, z, r.uniform(0, 6.3), r.uniform(-0.012, 0.004))
    L, W, T = r.uniform(0.25, 1.6) * scale, r.uniform(0.045, 0.13), r.uniform(0.014, 0.028)
    tip, roll, n = r.gauss(0, 0.025), r.gauss(0, 0.08), 7
    ends = [[s * L / 2 - s * abs(r.gauss(0, 0.05)) for _ in range(n)] for s in (-1, 1)]
    ring = [(i, 1) for i in range(n)] + [(i, 0) for i in reversed(range(n))] + [(0, 1)]
    rows = []
    for e in ends:
        rows.append([at(e[i], (i / (n - 1) - 0.5) * W, top * T + e[i] * tip + (i / (n - 1) - 0.5) * W * roll) for i, top in ring])
    b = len(heap.v)
    heap.strip(rows)
    c = len(ring)
    for row in (0, 1):
        o = b + row * c
        heap.f += [(o + i, o + i + 1, o + 2 * n - 2 - i, o + 2 * n - 1 - i) for i in range(n - 1)]


def can(root, r, x, z):
    m = builders.material({"color": r.choice(TINS), "rough": 0.32, "metal": 0.7, "noise": 0.3, "bevel": 0.0, "rust": 0.35, "dry": True})
    lay(root, r, kit.lathe(None, "can", [(0.0, 0.006), (0.022, 0.0), (0.026, 0.004), (0.033, 0.014), (0.033, 0.104), (0.026, 0.116), (0.024, 0.113), (0.0, 0.111)], m, segments=20), x, z, 0.115, r.uniform(0.0, 0.22))


def bottle(root, r, x, z):
    m = builders.material(r.choice([{"color": [0.012, 0.045, 0.02], "rough": 0.12, "noise": 0.2, "bevel": 0.0, "dry": True}, {"color": [0.11, 0.12, 0.12], "rough": 0.2, "noise": 0.35, "bevel": 0.0, "dry": True}]))
    lay(root, r, kit.lathe(None, "bottle", [(0.0, 0.0), (0.028, 0.0), (0.032, 0.006), (0.032, 0.15), (0.026, 0.185), (0.0135, 0.215), (0.0125, 0.25), (0.0145, 0.252), (0.0145, 0.262), (0.0, 0.262)], m, segments=20), x, z, 0.26, 0.0)


def lay(root, r, ob, x, z, long, dent):
    """On its side in the water, a third of it showing, trodden on perhaps."""
    a, c = r.uniform(0, 6.3), None
    ca, sa = math.cos(a), math.sin(a)
    for v in ob.data.vertices:
        gx, gy, gz = v.co.x, v.co.z, -v.co.y      # (back to x, up, z)
        k = 1.0 - dent * math.exp(-((gy / long - 0.5) / 0.22) ** 2) * (1.6 if gz > 0 else 0.4)
        u, up, w = gy - long / 2, gz * k + 0.012, gx
        v.co = (x + u * ca - w * sa, -(z + u * sa + w * ca), up)
    ob.parent = root


def flotsam(root, p, w, h, d):
    """A raft of what floats, w by d, on water at the prop's height, thick in the middle where the eddy
    holds it. "count": pieces a half square metre; "planks": how many of them are boards (1: the usual)."""
    r = random.Random(p.get("seed", 1))
    n = int(p.get("count", 150) * w * d / 2)

    def spot():   # (in clots: a raft is never evenly spread)
        while True:
            x, z = r.gauss(0, w / 4.2), r.gauss(0, d / 4.2)
            if noise.noise((x * 1.7, z * 1.7, p.get("seed", 1) * 3.1)) > r.uniform(-0.45, 0.25):
                return x, z

    for color, share in LEAVES:
        heap = Heap()
        for _ in range(int(n * 1.25 * share)):
            leaf(heap, r, *spot())
        heap.build("leaves", {"color": color, "rough": 0.72, "spec": 0.12, "noise": 0.6, "noise_scale": 40.0, "bevel": 0.0, "grime": 0.2, "dry": True}, root, 180)
    for kind, share, name, m in ((twig, 0.1, "twigs", {"color": [0.03, 0.022, 0.015], "rough": 0.6, "spec": 0.15, "noise": 0.4, "bevel": 0.0, "dry": True}),
                                 (sheet, 0.012, "sodden_paper", SOAKED),
                                 (plank, 0.022 * p.get("planks", 1.0), "planks", {"manor": "wood", "ph": "old_wood_floor", "tint": [0.2, 0.165, 0.13], "gloss": 0.15, "spec": 0.15, "dry": True, "bevel": 0.0})):
        heap = Heap()
        for _ in range(int(n * share)):
            kind(heap, r, *spot())
        heap.build(name, m, root, 35 if kind is plank else 180)
    for _ in range(int(round(n * 0.004))):
        r.choice([can, bottle])(root, r, *spot())


PROPS = {"flotsam": flotsam}
