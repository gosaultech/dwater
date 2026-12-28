# damned_waters/tools/blender/bloemen.py
# Purpose: the Bloemenmarkt: tulips petal by petal, the glasshouse stalls on their barges, and the dead the army laid
# along the quay, each under a sheet the flower sellers covered with all they had left.
#   {"type": "bloemenkas", "pos": .., "size": [7, 4, 4.6], "name": "TULPEN", "shut": 0..1, "stock": ["rood", "wit"], "power": 90,
#    "grow": 0, "seed": 1, "enter": [-0.9, 0.9]}    a stall; its front is at z = 0, open to +z; "enter": a door into a room of its own
#   {"type": "opgebaard", "pos": .., "yaw": .., "size": [n * 1.1, 0.4, 2], "count": 6, "risen": [2, 3], "seed": 2}    a row of them side by side
#   {"type": "bloemenzee", "pos": .., "size": [8, 0, 4], "seed": 3, "stock": ["rood", "wit"], "tulips": 60}    petals and stems, afloat
#   {"type": "emmers"|"droogbloemen"|"krans"|"werkbank", ...}    its staging, what hangs drying, a wreath, the bench they were made at
#   {"type": "noveenkaarsen", "pos": .., "size": [3, 0.2, 1], "count": 8, "out": 0.4}    graveside candles in red glass
#
# ELI5: a flower stall is a greenhouse with no front, and a tulip is six spoons round a stick.
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import builders
import kit
import manor
import manor_mats
import street
from wrack import Heap

ART = manor_mats.ART
COLOURS = {                               # (at its heart, in its middle, along its edge)
    "rood": ((0.30, 0.16, 0.01), (0.30, 0.008, 0.008), (0.17, 0.003, 0.006)),
    "wit": ((0.30, 0.34, 0.10), (0.62, 0.60, 0.50), (0.68, 0.66, 0.58)),
    "nacht": ((0.05, 0.03, 0.02), (0.035, 0.004, 0.022), (0.014, 0.002, 0.012)),
    "vlam": ((0.42, 0.26, 0.02), (0.52, 0.17, 0.008), (0.40, 0.022, 0.006)),
    "roze": ((0.40, 0.36, 0.16), (0.46, 0.10, 0.14), (0.36, 0.035, 0.085)),
}


# ── What it's made of ─────────────────────────────────────────────────────────────
def bloemblad(n, out, k):
    """A petal (UVs: across it, and up it from the stem): its colour streaked from the heart to the edge, a satin skin, and
    light coming through it."""
    heart, mid, edge = k["colors"]
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(n.uv(), sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    m = n.node("ShaderNodeVectorMath", operation="MULTIPLY")
    n.nt.links.new(n.uv(), m.inputs[0])
    m.inputs[1].default_value = (34.0, 2.2, 1.0)
    streak = n.noise(1.0, 5.0, vec=m.outputs["Vector"], rough=0.6)
    side = n.mul(n.math("ABSOLUTE", n.sub(u, 0.5)), 2.0)
    w = n.add(n.add(n.mul(side, 0.75), n.mul(v, 0.35)), n.mul(n.sub(streak, 0.5), 0.9))
    col = n.mix(mid, edge, n.ss(w, 0.35, 0.95))
    col = n.mix(heart, col, n.ss(n.add(v, n.mul(n.sub(streak, 0.5), 0.35)), 0.04, 0.3))
    rand = n.node("ShaderNodeObjectInfo")
    col = n.mix(col, [q * 0.55 for q in mid], n.mul(rand.outputs["Random"], 0.5))
    col = n.mix(col, (0.12, 0.07, 0.03), n.mul(n.ss(n.noise(60.0, 4.0), 0.64, 0.74), k.get("tired", 0.55)))       # bruised
    b = n.node("ShaderNodeBsdfPrincipled")
    n.put(col, b.inputs["Base Color"])
    n.put(0.38, b.inputs["Roughness"])
    n.put(0.35, b.inputs["Sheen Weight"])
    n.nt.links.new(n.bump(streak, 0.35, 0.0012), b.inputs["Normal"])
    t = n.node("ShaderNodeBsdfTranslucent")
    n.put(n.mix(col, [min(1.0, q * 1.6) for q in mid], 0.4), t.inputs["Color"])
    s = n.node("ShaderNodeMixShader")
    s.inputs[0].default_value = 0.34
    n.nt.links.new(b.outputs[0], s.inputs[1])
    n.nt.links.new(t.outputs[0], s.inputs[2])
    n.nt.links.new(s.outputs[0], out.inputs["Surface"])
    return b


def doek(n, out, k):
    """A bed sheet over somebody, two days out in the rain: grey with it, brown where it lies in the water, and stained from
    underneath where they were hurt (UVs: metres across, metres along from the head)."""
    weave = n.noise(900.0, 1.0)
    col = n.mix((0.40, 0.385, 0.35), (0.27, 0.255, 0.225), n.ss(n.noise(3.0, 7.0), 0.35, 0.7))
    wick = n.ss(n.add(n.z, n.mul(n.sub(n.noise(6.0, 7.0), 0.5), 0.12)), 0.15, 0.01)
    col = n.mix(col, (0.085, 0.066, 0.042), n.mul(wick, 0.88))
    rand = n.node("ShaderNodeObjectInfo")
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(n.uv(), sep.inputs[0])
    d = n.math("POWER", n.add(n.math("POWER", sep.outputs["X"], 2.0), n.math("POWER", n.sub(sep.outputs["Y"], n.add(0.28, n.mul(rand.outputs["Random"], 0.8))), 2.0)), 0.5)
    stain = n.ss(n.add(d, n.mul(n.sub(n.noise(9.0, 7.0), 0.5), 0.34)), 0.26, 0.1)
    stain = n.mul(stain, n.ss(n.math("FRACT", n.mul(rand.outputs["Random"], 7.31)), 0.3, 0.36))
    col = n.mix(col, n.mix((0.055, 0.007, 0.004), (0.12, 0.02, 0.01), n.ss(d, 0.05, 0.24)), n.mul(stain, 0.9))
    rough = n.sub(0.85, n.mul(wick, 0.35))
    return n.shader(out, col, rough, n.bump(n.add(weave, n.mul(n.noise(16.0, 5.0), 0.9)), 0.35, 0.003), **{"Sheen Weight": 0.2})


manor_mats.RECIPES["bloemblad"] = bloemblad
manor_mats.WEAR["bloemblad"] = {"bevel": 0.0, "silt": 0.0, "grime": 0.0, "streaks": 0.0}
manor_mats.RECIPES["doek"] = doek
manor_mats.WEAR["doek"] = {"bevel": 0.0, "silt": 0.0, "grime": 0.0, "streaks": 0.0}


def petal_of(name):
    return builders.material({"manor": "bloemblad", "colors": COLOURS[name]})


def green():
    return builders.material({"color": [0.055, 0.12, 0.03], "color2": [0.09, 0.15, 0.06], "rough": 0.42, "noise": 0.7, "noise_scale": 30.0, "grime": 0.0, "silt": 0.0, "bevel": 0.0})


# ── A tulip ──────────────────────────────────────────────────────────────────────
class Bloom:
    """Tulips collected into one mesh: petals (with their own UVs) and greenery."""

    def __init__(self):
        self.v, self.f, self.uv, self.gv, self.gf = [], [], [], [], []

    def petal(self, M, turn, long, wide, open_, curl, out, nu=6, nv=8):
        """One petal: a spoon standing on the stem's end, leaning out `open_`, its tip curled in or back."""
        b, c, s = len(self.v), math.cos(turn), math.sin(turn)
        for j in range(nv + 1):
            t = j / nv
            half = wide * (math.sin(math.pi * min(1.0, t * 0.92 + 0.06)) ** 0.62) * (1.0 - 0.25 * t)
            lean = open_ * t + curl * max(0.0, t - 0.6) ** 1.5 * 3.0
            r = out + long * (0.42 * math.sin(math.pi * min(1.0, t * 0.72)) * (0.55 + 0.45 * open_) + math.sin(lean) * t * 0.55)
            y = long * t * math.cos(lean * 0.7)
            for i in range(nu + 1):
                q = 2 * i / nu - 1
                bow = half * 0.55 * (1 - q * q)                          # (hollow, like a spoon)
                p = Vector(((r - half * 0.55 + bow) * 1.0, y - 0.1 * half * q * q, half * q))
                self.v.append(tuple(M @ Vector((p.x * c - p.z * s, p.y, p.x * s + p.z * c))))
                self.uv.append((i / nu, t))
        w = nu + 1
        self.f += [(b + j * w + i, b + j * w + i + 1, b + (j + 1) * w + i + 1, b + (j + 1) * w + i) for j in range(nv) for i in range(nu)]

    def stem(self, pts, r0=0.0035, r1=0.0028, n=6):
        b = len(self.gv)
        P = [Vector(q) for q in pts]
        for i, q in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            a = t.cross(Vector((0.3, 0.1, 0.9))).normalized()
            d = t.cross(a)
            r = r0 + (r1 - r0) * i / (len(P) - 1)
            self.gv += [tuple(q + (a * math.cos(math.tau * k / n) + d * math.sin(math.tau * k / n)) * r) for k in range(n)]
        self.gf += [(b + i * n + k, b + i * n + (k + 1) % n, b + (i + 1) * n + (k + 1) % n, b + (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n)]

    def blade(self, at, way, long, wide, droop, r):
        """A leaf: broad, folded along its middle, bent over by its own weight."""
        b, c, s, n = len(self.gv), math.cos(way), math.sin(way), 7
        twist = r.gauss(0, 0.5)
        for j in range(n + 1):
            t = j / n
            x, y = long * t * (0.25 + 0.75 * t * droop), long * (t - droop * t * t * 0.9)
            half = wide * math.sin(math.pi * min(1.0, 0.12 + 0.88 * t)) ** 0.7
            for q in (-1, 0, 1):
                e = twist * t
                z, lift = q * half * math.cos(e), abs(q) * half * 0.45 + q * half * math.sin(e)
                self.gv.append((at[0] + x * c - z * s, at[1] + y + lift, at[2] + x * s + z * c))
        self.gf += [(b + j * 3 + i, b + j * 3 + i + 1, b + (j + 1) * 3 + i + 1, b + (j + 1) * 3 + i) for j in range(n) for i in range(2)]

    def tulip(self, at, axis, r, size=1.0, state=None):
        """A bloom at the end of a stem that points along `axis`. state: 0 in bud .. 1 blown open, petals dropping."""
        o = state if state is not None else min(1.0, abs(r.gauss(0.18, 0.2)))
        y = Vector(axis).normalized()
        x = y.cross(Vector((0.2, 0.05, 0.97))).normalized()
        z = x.cross(y)
        M = Matrix.Translation(Vector(at)) @ Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Y") @ Matrix.Scale(size, 4)
        for ring in range(2):
            for k in range(3):
                if o > 0.7 and r.random() < 0.3:
                    continue
                a = math.tau * k / 3 + ring * math.pi / 3 + r.gauss(0, 0.06)
                self.petal(M, a, r.uniform(0.058, 0.068), r.uniform(0.023, 0.028) * (1 - 0.08 * ring), 0.05 + 1.15 * o + r.gauss(0, 0.05), r.uniform(-0.35, 0.05) + 0.7 * o, 0.004 + 0.003 * (1 - ring))

    def build(self, name, colour, root):
        out = []
        if self.v:
            ob = manor.fab(name, self.v, self.f, petal_of(colour), root, 180)
            uv = ob.data.uv_layers[0].data
            for l in ob.data.loops:
                uv[l.index].uv = self.uv[l.vertex_index]
            out.append(ob)
        if self.gv:
            out.append(manor.fab(name + "_groen", self.gv, self.gf, green(), root, 180))
        return out


_BUNCH = {}


def bunch(root, at, colour, r, kind="emmer"):
    """A bucketful ("emmer") or a bouquet laid down ("bos", its heads toward +x), one of a few of each, shared."""
    key = (kind, colour, r.randrange(4))
    if key not in _BUNCH or any(o.name not in bpy.data.objects for o in _BUNCH[key]):
        s, B = random.Random(sum(ord(c) * (i + 3) for i, c in enumerate(kind + colour)) + 31 * key[2]), Bloom()
        if kind == "emmer":
            for i in range(26):
                a, q = s.uniform(0, 6.28), math.sqrt(s.random())
                foot, d = Vector((0.07 * q * math.cos(a), 0.02, 0.07 * q * math.sin(a))), 0.17 * q
                top = Vector((d * math.cos(a), s.uniform(0.36, 0.45) - 0.5 * d * q, d * math.sin(a)))
                mid = (foot + top) / 2 + Vector((-0.02 * math.cos(a), 0.05, -0.02 * math.sin(a)))
                B.stem([foot, mid, top])
                B.tulip(top, top - mid, s)
                if i % 2:
                    B.blade(tuple(foot + Vector((0, 0.12, 0))), a + s.gauss(0, 0.5), s.uniform(0.2, 0.32), s.uniform(0.016, 0.026), s.uniform(0.3, 0.75), s)
        else:
            for i in range(13):
                z, y = s.gauss(0, 0.035), 0.03 + abs(s.gauss(0, 0.03))
                a, b = Vector((-0.2 + s.gauss(0, 0.02), y, z * 0.4)), Vector((0.16 + s.gauss(0, 0.05), y + 0.01, z * 2.2))
                B.stem([a, (a + b) / 2 + Vector((0, 0.012, 0)), b])
                B.tulip(b, b - a + Vector((0, s.gauss(0, 0.06), 0)), s)
                if i % 3 == 0:
                    B.blade(tuple(a + Vector((0.05, 0.01, 0))), s.gauss(0, 0.35), s.uniform(0.18, 0.28), 0.02, 0.98, s)
        _BUNCH[key] = B.build("tulpen_" + colour, colour, root)
        return _BUNCH[key]
    out = []
    for o in _BUNCH[key]:
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent = root
        out.append(c)
    return out


def put(obs, at, yaw=0.0, size=1.0, tilt=(0.0, 0.0)):
    for o in obs:
        o.location, o.rotation_euler, o.scale = builders.g2b(at), (tilt[0], tilt[1], yaw), (size, size, size)


# ── Petals on the water ───────────────────────────────────────────────────────────
def bloemenzee(root, p, w, h, d):
    """What was thrown and what blew off, afloat: petals in clots, stems among them, whole blooms on their sides."""
    r, seed = random.Random(p.get("seed", 1)), p.get("seed", 1)
    stock = p.get("stock", ["rood", "wit"])

    def spot():
        while True:
            x, z = r.gauss(0, w / 4.4), r.gauss(0, d / 4.4)
            if abs(x) < w / 2 and abs(z) < d / 2 and noise.noise((x * 1.1, z * 1.1, seed * 2.7)) + 0.5 * noise.noise((x * 3.7, z * 3.7, seed)) > r.uniform(-0.55, 0.5):
                return x, z
    n = int(p.get("petals", 90) * w * d)
    for c, colour in enumerate(stock):
        B = Bloom()
        for _ in range(int(n / len(stock) * (1.0 if c == 0 else 0.7))):
            x, z = spot()
            a, L, W = r.uniform(0, 6.28), r.uniform(0.045, 0.066), r.uniform(0.018, 0.027)
            c_, s_, up, b = math.cos(a), math.sin(a), 1 if r.random() < 0.75 else -1, len(B.v)
            cup, roll = r.uniform(0.004, 0.011) * up, r.gauss(0, 0.16)
            for j in range(5):
                t = j / 4
                half = W * math.sin(math.pi * min(1.0, 0.1 + 0.84 * t)) ** 0.7
                for i in range(5):
                    q = i / 2 - 1
                    X, Z = L * (t - 0.5), half * q
                    y = 0.005 + cup * (q * q + (2 * t - 1) ** 2 * 0.8) * 0.9 + (0.012 if up < 0 else 0) + roll * Z
                    B.v.append((x + X * c_ - Z * s_, y, z + X * s_ + Z * c_))
                    B.uv.append((i / 4, t))
            B.f += [(b + j * 5 + i, b + j * 5 + i + 1, b + (j + 1) * 5 + i + 1, b + (j + 1) * 5 + i) for j in range(4) for i in range(4)]
        for _ in range(int(p.get("tulips", 1.2 * w * d) / len(stock))):
            x, z = spot()
            a, L = r.uniform(0, 6.28), r.uniform(0.14, 0.34)
            c_, s_ = math.cos(a), math.sin(a)
            pts = [(x + c_ * L * (t - 1), 0.006 + 0.006 * math.sin(3 * t), z + s_ * L * (t - 1) + 0.02 * math.sin(2.6 * t)) for t in (0, 0.33, 0.66, 1.0)]
            B.stem(pts)
            B.tulip((x, 0.022, z), (c_, r.uniform(-0.05, 0.2), s_), r, 1.0, min(1.0, abs(r.gauss(0.4, 0.35))))
            if r.random() < 0.5:
                B.blade(pts[0], a + r.gauss(0, 0.6), r.uniform(0.16, 0.26), 0.018, 0.99, r)
        B.build("bloemen_" + colour, colour, root)


# ── A stall ──────────────────────────────────────────────────────────────────────
_SHARED = {}


def shared(key, make, root):
    """The parts `make` builds, or copies of them when it has made them before (one mesh, many times)."""
    if key not in _SHARED or any(o.name not in bpy.data.objects for o in _SHARED[key]):
        _SHARED[key] = make()
        return _SHARED[key]
    out = []
    for o in _SHARED[key]:
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent = root
        out.append(c)
    return out


def emmer(root):
    zinc = builders.material({"color": [0.3, 0.31, 0.31], "color2": [0.17, 0.18, 0.18], "rough": 0.42, "metal": 0.85, "noise": 0.9, "noise_scale": 12.0, "grime": 0.8, "rust": 0.35, "silt": 0.0, "bevel": 0.0})
    return [kit.lathe(root, "emmer", [(0.0, 0.0), (0.098, 0.0), (0.1, 0.012), (0.112, 0.1), (0.117, 0.104), (0.114, 0.11), (0.131, 0.27), (0.139, 0.276), (0.137, 0.285), (0.129, 0.282), (0.108, 0.1), (0.0, 0.09)], zinc, (0, 0, 0), 28)]


def droogbos(root, r):
    """A bunch of flowers hung up to dry, heads down."""
    stems, heads = street.Acc(), street.Acc()
    for _ in range(46):
        a, q = r.uniform(0, 6.28), math.sqrt(r.random())
        x, z, L = 0.15 * q * math.cos(a), 0.15 * q * math.sin(a), r.uniform(0.34, 0.46)
        stems.rod((x * 0.5, 0.0, z * 0.5), (x * 0.12, -0.11, z * 0.12), 0.0022, 0.002, 4)
        stems.rod((x * 0.12, -0.11, z * 0.12), (x, -L, z), 0.002, 0.0016, 4)
        for _ in range(7):
            b, e = r.uniform(0, 6.28), r.uniform(0, 1.4)
            heads.rod((x, -L, z), (x + 0.02 * math.cos(b) * math.sin(e), -L - 0.028 * math.cos(e), z + 0.02 * math.sin(b) * math.sin(e)), 0.002, 0.008, 5)
    m = builders.material
    col = r.choice(([0.12, 0.03, 0.014], [0.2, 0.13, 0.05], [0.14, 0.1, 0.075], [0.16, 0.05, 0.05]))
    return [stems.build("droog", m({"color": [0.1, 0.085, 0.035], "rough": 0.8, "noise": 0.4, "silt": 0.0, "bevel": 0.0}), root), heads.build("droogbloem", m({"color": col, "rough": 0.85, "noise": 0.6, "silt": 0.0, "bevel": 0.0}), root)]


def bollenkist(root, r):
    """A shallow crate of bulbs, papery and brown, a few with a green nose."""
    wood = builders.material({"manor": "wood", "color": [0.2, 0.135, 0.07], "dull": 1.0})
    a = street.Acc()
    for z in (-0.19, 0.19):
        for y in (0.045, 0.125):
            a.box((-0.3, y - 0.033, z - 0.006), (0.3, y + 0.033, z + 0.006))
    for x in (-0.3, 0.3):
        a.box((x - 0.008, 0.0, -0.19), (x + 0.008, 0.165, 0.19))
    a.box((-0.3, 0.006, -0.19), (0.3, 0.014, 0.19))
    out = [a.build("kist", wood, root, smooth=False)]
    skin = builders.material({"color": [0.19, 0.095, 0.035], "color2": [0.1, 0.045, 0.018], "rough": 0.38, "noise": 1.0, "noise_scale": 26.0, "silt": 0.0, "bevel": 0.0})
    prof = [(0.0, 0.0), (0.016, 0.003), (0.0225, 0.015), (0.021, 0.029), (0.012, 0.041), (0.004, 0.053), (0.0, 0.056)]
    vs, fs, n = [], [], 9
    for _ in range(120):
        P = Matrix.Translation((r.uniform(-0.27, 0.27), r.uniform(0.03, 0.13), r.uniform(-0.165, 0.165))) @ Matrix.Rotation(r.gauss(0, 0.9), 4, "X") @ Matrix.Rotation(r.gauss(0, 0.9), 4, "Z") @ Matrix.Scale(r.uniform(0.85, 1.25), 4)
        b, c = len(vs), len(prof)
        vs += [tuple(P @ Vector((q * math.cos(math.tau * i / n), y, q * math.sin(math.tau * i / n)))) for i in range(n) for q, y in prof]
        fs += [(b + i * c + j, b + i * c + j + 1, b + ((i + 1) % n) * c + j + 1, b + ((i + 1) % n) * c + j) for i in range(n) for j in range(c - 1)]
    return out + [manor.fab("bollen", vs, fs, skin, root, 60)]


def trappen(root, w, steps, stock, r, old, front=2):
    """Buckets of tulips on staging `w` long: steps [(height, z), ...] from the front; the first `front` stand on the floor."""
    X = w / 2
    for y, z in steps:
        if y > 0:
            kit.soft(root, "trede", (0, y - 0.015, z), (w - 0.3, 0.03, 0.36), old, 0.005, 1)
            kit.soft(root, "stootbord", (0, y - 0.16, z + 0.17), (w - 0.3, 0.28, 0.02), old, 0.004, 1)
    for j, (y, z) in enumerate(steps):
        x, colour, left = -X + 0.3, r.choice(stock), 0
        while x < X - 0.24:
            if left <= 0:
                colour, left = r.choice(stock), r.randint(3, 6)
            left -= 1
            u = x
            x += r.uniform(0.3, 0.35)
            if front > 1 and j == 0 and r.random() < 0.55:
                continue
            at = (u, y, z + r.gauss(0, 0.015))
            if j < front and r.random() < 0.1:             # knocked over, what was in it on the ground
                put(shared("emmer", lambda: emmer(root), root), (at[0], at[1] + 0.13, at[2] + 0.1), r.uniform(0, 6.28), 1.0, (math.radians(90), 0))
                continue
            put(shared("emmer", lambda: emmer(root), root), at, r.uniform(0, 6.28))
            if r.random() < 0.93:
                put(bunch(root, None, colour, r), (at[0], at[1] + 0.09, at[2]), r.uniform(0, 6.28), r.uniform(0.92, 1.1))


def hangt(root, w, d, n, r, high):
    """`n` bunches hung to dry under a roof whose height at z is high(z)."""
    for _ in range(n):
        z, v = -r.uniform(0.35, d - 0.6), r.randrange(5)
        put(shared(("droog", v), lambda: droogbos(root, random.Random(70 + v)), root), (r.uniform(-w / 2 + 0.25, w / 2 - 0.25), high(z) - 0.03, z), r.uniform(0, 6.28), r.uniform(0.85, 1.25), (r.gauss(0, 0.06), r.gauss(0, 0.06)))


def emmers(root, p, w, h, d):
    """Staging by itself: {"steps": [[height, z], ...], "stock": [...]}."""
    old = builders.material({"manor": "wood", "ph": "old_wood_floor", "tint": [0.3, 0.25, 0.2], "dry": True, "bevel": 0.0})
    trappen(root, w, p.get("steps", [(0.0, 0.3), (0.3, -0.06), (0.6, -0.42)]), p.get("stock", ["wit", "nacht"]), random.Random(p.get("seed", 1)), old, p.get("front", 1))


def droogbloemen(root, p, w, h, d):
    """What hangs from the bars, by itself ("count" bunches between `h` and a hand above it)."""
    r = random.Random(p.get("seed", 1))
    hangt(root, w, d, p.get("count", 40), r, lambda z: r.uniform(0.0, 0.5))


def krans(root, p, w, h, d):
    """A wreath, `w` across, standing or hung in the plane of local x and y: bay leaves laid all one way round a straw
    ring, tulips let into them, a ribbon with what they wanted said. "done": 0..1, how far round she got."""
    r, done, R = random.Random(p.get("seed", 1)), p.get("done", 1.0), w / 2 - 0.07
    straw = builders.material({"color": [0.24, 0.17, 0.07], "color2": [0.14, 0.095, 0.035], "rough": 0.85, "noise": 1.0, "noise_scale": 60.0, "silt": 0.0, "bevel": 0.0})
    bay = builders.material({"color": [0.022, 0.045, 0.014], "color2": [0.045, 0.062, 0.022], "rough": 0.34, "noise": 0.8, "noise_scale": 24.0, "silt": 0.0, "bevel": 0.0})
    ring = [(R * math.cos(math.tau * i / 60), R * math.sin(math.tau * i / 60), 0) for i in range(61)]
    manor.tube(ring, 0.034, straw, 10, "stro").parent = root
    vs, fs = [], []
    for i in range(int(860 * done)):
        a = math.pi / 2 + math.tau * done * i / max(1, int(860 * done)) + r.gauss(0, 0.02)
        round_, L, W = r.uniform(-3.1, 3.1), r.uniform(0.07, 0.1), r.uniform(0.013, 0.019)
        out_ = Vector((math.cos(a), math.sin(a), 0))
        way = Vector((-math.sin(a), math.cos(a), 0))
        side = out_ * math.cos(round_) + Vector((0, 0, 1)) * math.sin(round_)
        if side.z < -0.5:
            continue
        foot = Vector((R * math.cos(a), R * math.sin(a), 0)) + side * 0.034
        tip = (way + side * r.uniform(0.25, 0.75)).normalized()
        across = tip.cross(side).normalized()
        b = len(vs)
        for t, k in ((0.0, 0.1), (0.25, 0.8), (0.55, 1.0), (0.82, 0.6), (1.0, 0.02)):
            m = foot + tip * (L * t) + side * (0.012 * math.sin(math.pi * t))
            vs += [tuple(m - across * W * k + side * 0.003), tuple(m), tuple(m + across * W * k + side * 0.003)]
        fs += [(b + 3 * j + q, b + 3 * j + q + 1, b + 3 * j + q + 4, b + 3 * j + q + 3) for j in range(4) for q in range(2)]
    if vs:
        manor.fab("laurier", vs, fs, bay, root, 180)
    B = Bloom()
    for i in range(int(p.get("blooms", 11) * done)):
        a = math.radians(128) + r.gauss(0, 0.42)
        at = Vector((R * math.cos(a), R * math.sin(a), 0.05)) + Vector((r.gauss(0, 0.02), r.gauss(0, 0.03), r.uniform(0, 0.03)))
        B.tulip(at, (0.6 * math.cos(a) + r.gauss(0, 0.2), 0.5 * math.sin(a) + r.gauss(0, 0.2), 0.8), r, 1.0, min(1.0, abs(r.gauss(0.35, 0.2))))
    B.build("kransbloem", p.get("colour", "wit"), root)
    if p.get("text", "RUST ZACHT") and done >= 1.0:
        satin = builders.material({"color": p.get("ribbon", [0.30, 0.012, 0.014]), "rough": 0.32, "noise": 0.3, "silt": 0.0, "bevel": 0.0})
        gold = builders.material({"color": [0.62, 0.44, 0.16], "rough": 0.3, "metal": 0.7, "silt": 0.0, "bevel": 0.0})
        # a sash over its lower half, round behind it at both ends, and its two tails hanging
        n, wide, low = 40, 0.082, -R * 0.62
        path = []
        for i in range(n + 1):
            t = 2 * i / n - 1
            x = (R + 0.075) * math.sin(t * math.pi / 2 * 1.04)
            path.append((x, low + 0.05 * t * t - 0.012 * math.cos(t * 9), 0.062 * math.cos(t * math.pi / 2 * 1.04) + 0.03 + 0.007 * math.sin(t * 13 + 1)))
        vs = [(x, y + q * wide / 2, z + 0.006 * q * math.sin(i * 0.5)) for i, (x, y, z) in enumerate(path) for q in (-1, 0, 1)]
        manor.fab("lint", vs, [(3 * i + j, 3 * i + j + 3, 3 * i + j + 4, 3 * i + j + 1) for i in range(n) for j in range(2)], satin, root, 180)
        for sx, L in ((-1, r.uniform(0.2, 0.26)), (1, r.uniform(0.15, 0.22))):
            x0, m = sx * R * 0.62, 14
            vs = [(x0 + sx * 0.05 * (j / m) + q * wide / 2 + 0.008 * math.sin(j * 0.7), -R * 0.86 - L * j / m - (0.03 if j == m and q == 0 else 0), 0.05 + 0.014 * math.sin(j * 0.75 + sx) + 0.012 * q * math.cos(j * 0.5)) for j in range(m + 1) for q in (-1, 0, 1)]
            manor.fab("lint_eind", vs, [(3 * j + i, 3 * j + i + 3, 3 * j + i + 4, 3 * j + i + 1) for j in range(m) for i in range(2)], satin, root, 180)
        words = p.get("text", "RUST ZACHT")                # each letter set on the sash where it runs
        f = [0.0]
        for ch in words:
            f.append(f[-1] + (0.026 if ch == " " else 0.047 if ch in "MW" else 0.022 if ch in "IJ" else 0.0385))
        for ch, u0, u1 in zip(words, f, f[1:]):
            x = (u0 + u1) / 2 - f[-1] / 2
            t = math.asin(max(-1.0, min(1.0, x / (R + 0.075)))) / (math.pi / 2 * 1.04)
            z = 0.062 * math.cos(t * math.pi / 2 * 1.04) + 0.03 + 0.007 * math.sin(t * 13 + 1)
            if ch.strip():
                street.text(root, ch, (x, low + 0.05 * t * t - 0.012 * math.cos(t * 9) - 0.017, z + 0.0035), 0.046, gold, "DejaVuSerif-Bold.ttf", 0.0006, -math.degrees(math.atan2(-0.062 * math.sin(t * math.pi / 2 * 1.04), 1.0)) * 1.6)


def werkbank(root, p, w, h, d):
    """The bench she made them at: planks on trestles, wet and green; wire, twine, knives, ribbon by the reel, a heap of bay
    leaves, and the one she was on."""
    r, m = random.Random(p.get("seed", 1)), builders.material
    old = m({"manor": "wood", "ph": "old_wood_floor", "tint": [0.36, 0.29, 0.22], "dry": True, "bevel": 0.0})
    steel = m({"color": [0.3, 0.3, 0.29], "rough": 0.3, "metal": 0.95, "noise": 0.4, "rust": 0.5, "silt": 0.0, "bevel": 0.0})
    red, black = m({"color": [0.3, 0.02, 0.014], "rough": 0.4, "noise": 0.3, "silt": 0.0, "bevel": 0.0}), m({"color": [0.015, 0.015, 0.016], "rough": 0.5, "silt": 0.0, "bevel": 0.0})
    for i in range(4):
        z = -d / 2 + d * (i + 0.5) / 4
        kit.soft(root, "blad", (r.gauss(0, 0.012), h - 0.02, z), (w, 0.038, d / 4 - 0.006), old, 0.006, 2)
    for x in (-w / 2 + 0.25, w / 2 - 0.25):
        kit.soft(root, "schraag", (x, h - 0.075, 0), (0.07, 0.07, d - 0.06), old, 0.006, 1)
        for sx in (-1, 1):
            for sz in (-1, 1):
                manor.tube([(x + sx * 0.02, h - 0.08, sz * (d / 2 - 0.12)), (x + sx * 0.2, 0.0, sz * (d / 2 - 0.05))], 0.024, old, 4, "poot").parent = root
        kit.soft(root, "schraag_lat", (x, 0.3, 0), (0.3, 0.05, 0.02), old, 0.004, 1)
    e = builders.empty_at("krans", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((-0.12, h + 0.035, 0.03)), (math.radians(-90), 0, 0.4)
    krans(e, {"seed": 9, "done": 0.62, "blooms": 6, "colour": "wit"}, 0.6, 0.6, 0.15)
    heap = street.Acc()                                    # bay twigs still to be used
    for _ in range(150):
        a, q = r.uniform(0, 6.28), abs(r.gauss(0, 0.13))
        heap.leaf((w / 2 - 0.42 + q * math.cos(a) * 1.4, h + 0.012 + r.uniform(0, 0.09) * max(0.0, 1 - q * 4), q * math.sin(a)), r.uniform(0.014, 0.022), r.uniform(0, 6.28), r.uniform(1.2, 1.7), r.uniform(0.1, 0.5))
    heap.build("laurier", m({"color": [0.022, 0.045, 0.014], "color2": [0.045, 0.062, 0.022], "rough": 0.34, "noise": 0.8, "silt": 0.0, "bevel": 0.0}), root)
    for i, (x, z, c) in enumerate(((-w / 2 + 0.16, -0.2, [0.30, 0.012, 0.014]), (-w / 2 + 0.3, -0.24, [0.5, 0.48, 0.42]), (-w / 2 + 0.15, 0.0, [0.02, 0.02, 0.022]))):       # ribbon, by the reel
        reel = m({"color": c, "rough": 0.34, "noise": 0.3, "silt": 0.0, "bevel": 0.0})
        kit.lathe(root, "lint", [(0.02, 0.004), (0.058, 0.004), (0.058, 0.066), (0.02, 0.066)], reel, (x, h, z), 28)
        for y in (0.0, 0.066):
            kit.lathe(root, "klos", [(0.066, y), (0.066, y + 0.004)], old, (x, h, z), 28)
        manor.fab("lint_eind", [(x + 0.058 * math.cos(0.9 * i) + t * 0.05, h + 0.066 * q - (0.0 if t < 5 else 0.0) + 0.003, z + 0.058 * math.sin(0.9 * i) + 0.02 * math.sin(t * 0.9)) for t in range(7) for q in (0, 1)],
                  [(2 * t, 2 * t + 2, 2 * t + 3, 2 * t + 1) for t in range(6)], reel, root, 180)
    coil = [(0.3 + 0.045 * math.cos(t * 0.5), h + 0.006 + 0.0016 * (t % 25) / 2, -0.22 + 0.045 * math.sin(t * 0.5)) for t in range(120)]
    manor.tube(coil + [(0.36, h + 0.004, -0.12), (0.2, h + 0.004, -0.02)], 0.0016, steel, 5, "draad").parent = root
    for x, z, yaw in ((0.36, 0.17, 0.5), (-0.52, 0.2, -0.3)):                      # secateurs, a knife
        c, s_ = math.cos(yaw), math.sin(yaw)
        at = lambda u, v, y=0.012: (x + u * c - v * s_, h + y, z + u * s_ + v * c)
        for q in (-1, 1):
            manor.tube([at(0.01, 0.0), at(-0.05, q * 0.016), at(-0.11, q * 0.026), at(-0.14, q * 0.022)], 0.008, red, 8, "greep").parent = root
            manor.fab("mes", [at(0.0, q * 0.006), at(0.03, q * 0.016), at(0.07, q * 0.003), at(0.03, q * -0.004)], [(0, 1, 2, 3)], steel, root)
    kit.lathe(root, "mok", [(0.0, 0.0), (0.038, 0.0), (0.041, 0.006), (0.041, 0.09), (0.038, 0.09), (0.036, 0.01), (0.0, 0.012)], m({"color": [0.36, 0.34, 0.28], "rough": 0.25, "noise": 0.3, "silt": 0.0, "bevel": 0.0}), (-0.62, h, 0.02), 28)
    if p.get("power", 40.0):                               # a clamp lamp over it
        x = -w / 2 + 0.12
        manor.tube([(x, h, d / 2 - 0.05), (x, h + 0.42, d / 2 - 0.1), (x + 0.24, h + 0.66, 0.02)], 0.009, black, 8, "arm").parent = root
        e = builders.empty_at("kap", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((x + 0.27, h + 0.62, 0.0)), (0, math.radians(-24), 0)
        kit.lathe(e, "kap", [(0.085, -0.07), (0.07, -0.01), (0.036, 0.035), (0.022, 0.07), (0.0, 0.074)], m({"color": [0.02, 0.05, 0.035], "rough": 0.3, "noise": 0.3, "rust": 0.3, "silt": 0.0, "bevel": 0.0}), (0, 0, 0), 32)
        kit.lathe(e, "peer", [(0.0, -0.05), (0.022, -0.04), (0.028, -0.018), (0.014, 0.012)], builders.emissive("werklamp", (1.0, 0.7, 0.4), 40.0), (0, 0, 0), 18)
        ob = street.area_light(e, (0, -0.075, 0), 0.12, 0.12, p.get("power", 40.0), (1.0, 0.7, 0.42), "werklicht")
        ob.data.type, ob.data.spot_size, ob.data.spot_blend, ob.data.shadow_soft_size, ob.rotation_euler = "SPOT", math.radians(120), 0.5, 0.05, (0, 0, 0)


def bloemenkas(root, p, w, h, d):
    """A stall: a glasshouse on a barge. White steel and old glass, dried flowers thick under its roof, buckets stepping
    up from the quay, crates of bulbs, a string of lamps under its name."""
    r, mat = random.Random(p.get("seed", 1)), builders.material
    steel = mat({"color": [0.42, 0.43, 0.4], "rough": 0.4, "noise": 0.4, "grime": 1.1, "streaks": 1.0, "rust": 0.75, "silt": 0.0, "bevel": 0.0})
    boards = mat({"manor": "wood", "color": p.get("paint", [0.02, 0.05, 0.035]), "dull": 0.9})
    old = mat({"manor": "wood", "ph": "old_wood_floor", "tint": [0.3, 0.25, 0.2], "dry": True, "bevel": 0.0})
    pane, tar = mat({"manor": "pane"}), mat({"color": [0.012, 0.012, 0.012], "rough": 0.5, "noise": 0.7, "grime": 1.0, "rust": 0.4, "silt": 0.0, "bevel": 0.0})
    rubber = mat({"color": [0.012, 0.012, 0.012], "rough": 0.75, "noise": 0.5, "silt": 0.0, "bevel": 0.0})
    enter, X = p.get("enter"), w / 2
    eave, ridge, zr = 2.5, p.get("ridge", 3.6), -d / 2
    glow = p.get("power", 80.0)
    f = street.Acc()

    def bar(a, b, q=0.022):
        f.rod(a, b, q, q, 6)
    # ── its frame and its glass: a pitched roof, both gables, the back; the panes the storm had are out ──
    nx = max(4, round(w / 0.62))
    xs = [-X + w * i / nx for i in range(nx + 1)]
    glass, out_ = [], p.get("broken", 0.14)

    def light(P, always=False):
        if always or r.random() >= out_:
            glass.append(P)
        else:                                              # what's left of it: shards along two edges
            c = tuple(sum(q[i] for q in P) / 4 for i in range(3))
            for _ in range(5):
                i, t = r.randrange(4), r.uniform(0.1, 0.9)
                a, b = P[i], P[(i + 1) % 4]
                m = [a[j] + (b[j] - a[j]) * t for j in range(3)]
                e = [m[j] + (b[j] - a[j]) * 0.09 for j in range(3)]
                k = r.uniform(0.12, 0.5)
                tip = [m[j] + (c[j] - m[j]) * k for j in range(3)]
                glass.append((tuple(m), tuple(e), tuple(tip), tuple(tip)))
    for x in xs:
        bar((x, eave, 0), (x, ridge, zr), 0.016)
        bar((x, ridge, zr), (x, eave, -d), 0.016)
        bar((x, 0.95, -d), (x, eave, -d), 0.016)
    for a, b in zip(xs, xs[1:]):
        for z0, z1 in ((0, zr), (-d, zr)):
            for t0, t1 in ((0, 0.5), (0.5, 1)):
                q = lambda t: (eave + (ridge - eave) * t, z0 + (z1 - z0) * t)
                (y0, a0), (y1, a1) = q(t0), q(t1)
                light(((a, y0, a0), (b, y0, a0), (b, y1, a1), (a, y1, a1)))
        light(((a, 0.95, -d), (b, 0.95, -d), (b, eave, -d), (a, eave, -d)))
    for t in (0.0, 0.5, 1.0):
        for z0 in (0, -d):
            z, y = z0 + (zr - z0) * t, eave + (ridge - eave) * t
            bar((-X, y, z), (X, y, z), 0.03 if t in (0.0, 1.0) else 0.018)
    nz = max(3, round(d / 0.8))
    for x in (-X, X):
        top = lambda z: eave + (ridge - eave) * (1 - abs(z - zr) / (d / 2))
        for i in range(nz + 1):
            z = -d * i / nz
            bar((x, 0.0, z), (x, top(z), z), 0.028 if i in (0, nz) else 0.016)
        for y in (0.95, eave):
            bar((x, y, 0), (x, y, -d), 0.02)
        for i in range(nz):
            a, b = -d * i / nz, -d * (i + 1) / nz
            light(((x, 0.95, a), (x, 0.95, b), (x, eave, b), (x, eave, a)))
            light(((x, eave, a), (x, eave, b), (x, top(b), b), (x, top(a), a)))
        for i in range(6):                                 # boards below the glass
            kit.soft(root, "plank", (x, 0.08 + 0.157 * i, -d / 2), (0.022, 0.15, d), boards, 0.004, 1)
    for i in range(6):
        kit.soft(root, "plank", (0, 0.08 + 0.157 * i, -d), (w, 0.15, 0.022), boards, 0.004, 1)
    f.build("kas", steel, root)
    vs = [q for P in glass for q in P]
    manor.fab("ruiten", vs, [tuple(range(4 * i, 4 * i + 4)) if glass[i][2] != glass[i][3] else tuple(range(4 * i, 4 * i + 3)) for i in range(len(glass))], pane, root, 10)
    # ── the barge under it ──
    kit.soft(root, "bak", (0, -0.42, -d / 2), (w + 0.5, 0.8, d + 0.1), tar, 0.06, 3)
    kit.soft(root, "gangboord", (0, -0.02, -d / 2), (w + 0.6, 0.06, d + 0.16), old, 0.01, 1)
    tyre = street.Acc()
    for x in (-X * 0.7, X * 0.1, X * 0.8):
        street.torus(tyre, (x, -0.35, 0.02), 0.24, 0.085, 0, 2 * math.pi, 24, 10)
    tyre.build("band", rubber, root)
    # ── its name, over the front ──
    kit.soft(root, "luifel", (0, 2.52, 0.05), (w + 0.12, 0.36, 0.05), boards, 0.012, 2)
    cream = mat({"color": [0.5, 0.44, 0.3], "rough": 0.55, "noise": 0.5, "grime": 0.9, "silt": 0.0, "bevel": 0.0})
    street.text(root, p.get("name", "BLOEMEN"), (0, 2.44, 0.079), 0.21, cream, "DejaVuSerif-Bold.ttf", 0.004)
    for y in (2.36, 2.68):
        kit.soft(root, "lijst", (0, y, 0.082), (w + 0.12, 0.016, 0.012), cream, 0.004, 1)
    if glow:                                               # a string of lamps along it, some gone
        n = int(w / 0.5)
        sag = [(-X + w * i / (4 * n), 2.3 - 0.06 * abs(math.sin(math.pi * i / 4)), 0.12) for i in range(4 * n + 1)]
        manor.tube(sag, 0.005, rubber, 5, "snoer").parent = root
        for i in range(n):
            x = -X + w * (i + 0.5) / n
            on = r.random() < 0.8
            kit.lathe(root, "fitting", [(0.014, 0.0), (0.017, 0.04), (0.0, 0.042)], rubber, (x, 2.215, 0.12), 12)
            kit.lathe(root, "lamp", [(0.0, -0.062), (0.018, -0.056), (0.03, -0.034), (0.026, -0.012), (0.013, 0.004)], builders.emissive("kraamlamp", (1.0, 0.62, 0.28), 26.0) if on else pane, (x, 2.215, 0.12), 16)
    shut = p.get("shut", 0.0)
    if shut:                                               # its roller shutter, part of the way down
        rows, y1, y0 = int(shut * 2.3 / 0.075), 2.34, 2.34 - shut * 2.3
        vs, k = [], []
        for j in range(rows * 4 + 1):
            y, z = y1 - 0.075 * j / 4, -0.03 + 0.012 * math.sin(math.pi * (j % 4) / 4) + 0.02 * noise.noise((j * 0.13, 0.4, p.get("seed", 1)))
            vs += [(-X + 0.05, y, z), (X - 0.05, y + 0.02 * math.sin(j * 0.05), z)]
        spans = [(-X + 0.05, X - 0.05)] if not enter else [(-X + 0.05, enter[0]), (enter[1], X - 0.05)]
        for a, b in spans:
            q = [(a if i % 2 == 0 else b, y, z) for i, (_, y, z) in enumerate(vs)]
            manor.fab("rolluik", q, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(len(q) // 2 - 1)], mat({"color": [0.11, 0.125, 0.115], "rough": 0.42, "metal": 0.4, "noise": 0.5, "grime": 1.1, "streaks": 1.2, "rust": 0.6, "silt": 0.0, "bevel": 0.0}), root, 60)
            kit.soft(root, "onderlat", ((a + b) / 2, y0, -0.03), (b - a, 0.06, 0.05), steel, 0.008, 2)
    stock = p.get("stock", ["rood", "wit"])
    if not enter and shut < 0.95:
        # ── the buckets, stepping up from the quay ──
        steps = [(0.0, 0.32), (0.0, -0.3), (0.3, -0.66), (0.6, -1.02), (0.9, -1.38)]
        trappen(root, w, steps, stock, r, old)
        card, ink = mat({"color": [0.5, 0.47, 0.38], "rough": 0.7, "noise": 0.4, "grime": 0.8, "silt": 0.0, "bevel": 0.0}), mat({"color": [0.02, 0.02, 0.025], "rough": 0.7, "silt": 0.0, "bevel": 0.0})
        for k in range(4):                                 # what they cost
            y, z = steps[r.choice((1, 2, 3))]
            e = builders.empty_at("prijs", (0, 0, 0), 0)
            e.parent, e.location, e.rotation_euler = root, builders.g2b((-X + w * (k + 0.5) / 4 + r.gauss(0, 0.2), y + 0.52, z + 0.16)), (math.radians(r.gauss(-8, 3)), math.radians(r.gauss(0, 4)), math.radians(r.gauss(0, 9)))
            kit.soft(e, "kaart", (0, 0, 0), (0.24, 0.15, 0.004), card, 0.004, 1)
            manor.tube([(0, -0.07, -0.004), (0, -0.4, -0.01)], 0.004, old, 5, "stokje").parent = e
            street.text(e, r.choice(("TULPEN", "10 STUKS", "VERS!", "50 STUKS")), (0, 0.02, 0.004), 0.034, ink, "DejaVuSans-Bold.ttf", 0.0005)
            street.text(e, "\u20ac " + r.choice(("4,50", "7,-", "12,50", "3,-")), (0, -0.045, 0.004), 0.05, ink, "DejaVuSans-Bold.ttf", 0.0005)
        for x in (-X + 0.5, X - 0.5):                      # bulbs, by the crate
            for j in range(r.choice((2, 3))):
                put(shared(("kist", j % 2), lambda: bollenkist(root, random.Random(4 + j)), root), (x + r.gauss(0, 0.02), 0.01 + 0.17 * j, 0.95 + r.gauss(0, 0.02)), r.gauss(0, 0.06))
    if not enter:
        hangt(root, w, d, int(w * 6.5), r, lambda z: eave + (ridge - eave) * (1 - abs(z - zr) / (d / 2)) * r.uniform(0.25, 0.7))      # what hangs drying from the bars
        kit.soft(root, "toonbank", (X - 1.2, 0.48, -d + 1.0), (1.7, 0.96, 0.55), boards, 0.012, 2)
        if glow:
            ob = street.area_light(root, (0, 2.3, -0.9), w * 0.8, 1.2, glow, (1.0, 0.68, 0.36), "kraamlicht")
            ob.rotation_euler = (0, 0, 0)
        if p.get("grow"):                                  # the lamps it was all grown under, still on
            for z in (-1.6, -2.5):
                kit.soft(root, "groeilamp", (0, 2.42, z), (w * 0.8, 0.05, 0.12), builders.emissive("groeilamp", (1.0, 0.12, 0.62), 7.0), 0.01, 1)
            ob = street.area_light(root, (0, 2.35, -2.0), w * 0.8, 1.2, p["grow"], (1.0, 0.1, 0.55), "groeilicht")
            ob.rotation_euler = (0, 0, 0)


# ── The dead, laid out ────────────────────────────────────────────────────────────
def under(name):
    """A sheet that fell (tools/blender/laken_sim.py): its points, faces and UVs, its head end at z = 0."""
    f = ART / f"doek_{name}.npz"
    if not f.exists():
        raise FileNotFoundError(f"{f}: drop it first (blender -b --factory-startup -P tools/blender/laken_sim.py)")
    q = np.load(f)
    nx, nz = int(q["nx"]), int(q["nz"])
    return q["v"], [(j * nx + i, (j + 1) * nx + i, (j + 1) * nx + i + 1, j * nx + i + 1) for j in range(nz - 1) for i in range(nx - 1)], q["uv"]


_SHEETS = {}


def opgebaard(root, p, w, h, d):
    """A row of them, heads to -z, their flowers on them. "risen": which of the sheets are lying flat."""
    r, n = random.Random(p.get("seed", 2)), p.get("count", 6)
    m = builders.material({"manor": "doek"})
    risen, stock = set(p.get("risen", ())), p.get("stock", ["rood", "wit", "nacht"])
    step = w / n
    for i in range(n):
        kind = "plat" if i in risen else "op"
        key = (kind, r.randrange(3))
        if key not in _SHEETS or _SHEETS[key][0].name not in bpy.data.objects:
            vs, fs, uv = under(f"{kind}{key[1]}")
            ob = manor.fab("doek", [tuple(q) for q in vs], fs, m, root, 180)
            for l in ob.data.loops:
                ob.data.uv_layers[0].data[l.index].uv = uv[l.vertex_index]
            _SHEETS[key] = (ob, vs)
        else:
            ob = _SHEETS[key][0].copy()
            bpy.context.scene.collection.objects.link(ob)
            ob.parent = root
        vs = _SHEETS[key][1]
        x, yaw = -w / 2 + step * (i + 0.5) + r.gauss(0, 0.05), math.radians(r.gauss(0, 3.5 if kind == "op" else 9))
        z0 = -0.95 + r.gauss(0, 0.06)
        ob.location, ob.rotation_euler = builders.g2b((x, 0, z0)), (0, 0, yaw)
        c, s = math.cos(yaw), math.sin(yaw)

        def lay(X, Z):                                     # (where a spot on the sheet is, and how high)
            k = int(np.argmin((vs[:, 0] - X) ** 2 + (vs[:, 2] - Z) ** 2))
            return (x + X * c + Z * s, float(vs[k, 1]), z0 - X * s + Z * c)
        if kind == "op":
            for _ in range(r.choice((1, 2, 2, 3))):
                put(bunch(root, None, r.choice(stock), r, "bos"), lay(r.gauss(0, 0.08), r.uniform(0.5, 1.25)), r.gauss(1.6, 0.5), r.uniform(0.95, 1.15), (r.gauss(0, 0.08), r.gauss(0, 0.08)))
        loose = Bloom()
        for _ in range(r.randint(5, 12)):
            X, Z = r.gauss(0, 0.24 if kind == "op" else 0.5), r.uniform(0.2, 1.9)
            q, a, L = lay(X, Z), r.uniform(0, 6.28), r.uniform(0.12, 0.26)
            o = lay(X - L * math.cos(a), Z - L * math.sin(a))
            loose.stem([(o[0], o[1] + 0.006, o[2]), ((o[0] + q[0]) / 2, max(o[1], q[1]) + 0.012, (o[2] + q[2]) / 2), (q[0], q[1] + 0.014, q[2])])
            loose.tulip((q[0], q[1] + 0.02, q[2]), (q[0] - o[0], q[1] - o[1] + 0.02, q[2] - o[2]), r, 1.0, min(1.0, abs(r.gauss(0.45, 0.3))))
        loose.build("bloem", stock[i % len(stock)], root)
        tag = lay(0.14, 1.9)                               # a label on a string at their feet
        if kind == "op":
            card = builders.material({"color": [0.36, 0.3, 0.19], "rough": 0.8, "noise": 0.4, "silt": 0.0, "bevel": 0.0})
            q = kit.soft(root, "label", (tag[0], 0.03, tag[2] + 0.2), (0.055, 0.002, 0.1), card, 0.001, 1)
            q.rotation_euler = (r.gauss(0, 0.1), r.gauss(0, 0.1), r.gauss(0, 0.5))
            manor.tube([(tag[0], tag[1], tag[2]), (tag[0] + 0.02, 0.06, tag[2] + 0.1), (tag[0], 0.032, tag[2] + 0.16)], 0.0014, card, 4, "touwtje").parent = root


def noveenkaarsen(root, p, w, h, d):
    """Graveside candles: red glass with a tin lid, made to burn for nine days. "out": the share that has gone out."""
    r = random.Random(p.get("seed", 1))
    glass = builders.material({"color": [0.16, 0.004, 0.004], "rough": 0.12, "noise": 0.2, "silt": 0.0, "bevel": 0.0})
    tin = builders.material({"color": [0.38, 0.26, 0.08], "rough": 0.35, "metal": 0.9, "noise": 0.4, "silt": 0.0, "bevel": 0.0})
    lit = 0
    for i in range(p.get("count", 8)):
        x, z, k = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), r.uniform(0.9, 1.25)
        on = r.random() >= p.get("out", 0.35)
        e = builders.empty_at("kaars", (x, 0, z), 0)
        e.parent = root
        if not on and r.random() < 0.4:
            e.rotation_euler, e.location = (math.radians(90), 0, r.uniform(0, 6)), builders.g2b((x, 0.034, z))
        body = [(0.0, 0.0), (0.034, 0.0), (0.036, 0.01), (0.036, 0.105 * k), (0.03, 0.118 * k)]
        if on:                                             # (glowing: brightest where the flame stands)
            for a, b, s in ((0, 2, 3.0), (2, 4, 5.5)):
                kit.lathe(e, "glas", body[a:b + 1], builders.emissive(f"noveen{a}", (1.0, 0.055, 0.012), s), (0, 0, 0), 20, caps=False)
        else:
            kit.lathe(e, "glas", body, glass, (0, 0, 0), 20)
        kit.lathe(e, "deksel", [(0.037, 0.112 * k), (0.037, 0.128 * k), (0.02, 0.142 * k), (0.0, 0.143 * k)], tin, (0, 0, 0), 20)
        if on and lit % 3 == 0 and p.get("power", 5.0):
            ob = street.area_light(root, (x, 0.2, z), 0.1, 0.1, p.get("power", 5.0), (1.0, 0.16, 0.05), "kaarslicht")
            ob.data.type, ob.data.shadow_soft_size = "POINT", 0.05
        lit += on


kit.PROPS.update({"bloemenkas": bloemenkas, "emmers": emmers, "droogbloemen": droogbloemen, "krans": krans, "werkbank": werkbank, "opgebaard": opgebaard, "bloemenzee": bloemenzee, "noveenkaarsen": noveenkaarsen})
