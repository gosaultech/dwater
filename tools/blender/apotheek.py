# damned_waters/tools/blender/apotheek.py
# Purpose: the fittings of Apotheek de Zwarte Kat, a chemist's on the Reguliersbreestraat since 1784: a wall of small oak
# drawers with enamel labels, porcelain jars painted in Delft blue over them, a counter with its scales, glass cases of
# packets; and what was left of it all after the night's customers.
#   {"type": "ladenkast", "size": [w, h, d], "open": how many drawers stand open, "gone": how many are out (all of them
#   poisons: the only ones anybody came for), "seed"}
#   {"type": "toonbank"} {"type": "vitrine", "broken": [doors]} {"type": "doosjes", "size": [w, 0, d], "count"}
#   {"type": "laatjes", "count"} {"type": "ehbo_kast", "ajar": degrees}
# Its lettering is painted by tools/art/apotheek.py.
#
# ELI5: a spice rack the size of a wall, after a burglary.
import math
import random

import bpy

import builders
import combino
import hero_props
import kit
import manor
import manor_mats
import street
from manor_mats import ART
from paleis import hung

COLS, ROWS = 6, 6                                         # labels a sheet (tools/art/apotheek.py)
RED = (12, 24, 32)                                        # the poisons on it: opium, digitalis, strychnine
PLAIN = [i for i in range(COLS * ROWS) if i not in RED]
OAK = {"manor": "wood", "ph": "dark_wood", "tint": [0.56, 0.42, 0.3], "gloss": 0.55, "scale": 1.0, "bevel": 0.002}
BRASS = {"color": [0.5, 0.33, 0.11], "rough": 0.26, "metal": 1.0, "noise": 0.5, "grime": 0.7, "silt": 0.6, "bevel": 0.0}


def art(name):
    f = ART / f"{name}.png"
    if not f.exists():
        raise FileNotFoundError(f"{f}: paint it first (python3 tools/art/apotheek.py)")
    return f


def etiket(n, out, k):
    """A sheet of labels or packets, a little yellowed; "rough"."""
    col = n.image(art(k["art"]), n.uv(), ext="EXTEND")
    col = n.mix(col, k.get("tint", [0.72, 0.68, 0.6]), 1.0, "MULTIPLY")
    col = n.mix(col, (0.12, 0.09, 0.05), n.mul(n.ss(n.noise(16.0, 6.0, rough=0.65), 0.52, 0.7), 0.6))
    return n.shader(out, col, k.get("rough", 0.25), n.bump(n.noise(60.0, 3.0), 0.06, 0.001))


def porselein(n, out, k):
    """Tin-glazed white, crazed; with "blue", what's painted on it (UVs on the sheet)."""
    white = n.mix((0.42, 0.42, 0.39), (0.56, 0.56, 0.53), n.noise(9.0, 4.0))
    if k.get("blue"):
        v = n.uv()
        white = n.mix(white, (0.016, 0.04, 0.17), n.grey(n.image(art("zk_potten_a"), v, False, ext="EXTEND")))
    craze = n.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    craze.inputs["Scale"].default_value = 120.0
    n.nt.links.new(n.P, craze.inputs["Vector"])
    white = n.mix(white, (0.2, 0.15, 0.09), n.mul(n.ss(craze.outputs["Distance"], 0.05, 0.0), n.mul(n.ss(n.noise(6.0, 4.0), 0.45, 0.6), 0.5)))
    return n.shader(out, white, 0.1, None, **{"Coat Weight": 0.6, "Coat Roughness": 0.04})


for q in (etiket, porselein):
    manor_mats.RECIPES[q.__name__] = q
    manor_mats.WEAR[q.__name__] = {"bevel": 0.0, "grime": 0.3, "silt": 0.5}


def stuff():
    m = builders.material
    return {"oak": m(OAK), "brass": m(BRASS), "dark": m({"color": [0.012, 0.009, 0.007], "rough": 0.8, "bevel": 0.0}), "marble": m({"manor": "marble", "color": [0.36, 0.35, 0.33], "vein": [0.16, 0.16, 0.17], "veins": 0.7}),
            "plate": m({"manor": "etiket", "art": "zk_laden"}), "pack": m({"manor": "etiket", "art": "zk_doosjes", "rough": 0.42, "tint": [0.5, 0.49, 0.46]}), "white": m({"manor": "porselein"}), "blue": m({"manor": "porselein", "blue": True}),
            "glass": combino._glass("apotheek_glas", (0.8, 0.84, 0.82), 0.25), "amber": combino._glass("apotheek_bruin", (0.42, 0.16, 0.025), 0.2), "clear": combino._glass("apotheek_helder", (0.8, 0.82, 0.76), 0.2),
            "paper": m({"color": [0.42, 0.37, 0.27], "color2": [0.26, 0.21, 0.14], "rough": 0.8, "noise": 0.7, "bevel": 0.0})}


def cell(i, cols=COLS, rows=ROWS):
    """The corners of label i on its sheet (from bottom left, anticlockwise)."""
    c, r = i % cols, i // cols
    a, b, t, s = c / cols, (c + 1) / cols, 1 - r / rows, 1 - (r + 1) / rows
    return (a, s), (b, s), (b, t), (a, t)


class Sheet:
    """Many small pictures cut from one sheet, as one mesh."""

    def __init__(self):
        self.v, self.f, self.uv = [], [], []

    def quad(self, P, uv):
        n = len(self.v)
        self.v += P
        self.f.append(tuple(range(n, n + 4)))
        self.uv += uv

    def build(self, name, m, root):
        if not self.f:
            return None
        ob = kit.mesh(name, self.v, self.f, m, root)
        uv = ob.data.uv_layers.active or ob.data.uv_layers.new()
        for l, u in zip(ob.data.loops, uv.data):
            u.uv = self.uv[l.vertex_index]
        return ob


# ── The drawers and the jars ─────────────────────────────────────────────────────
def lade(root, at, w, h, m, plates, i, out=0.0, deep=0.3):
    """One small drawer: its front with a bead round it, an enamel label, a brass cup to pull it by; out this far."""
    f = lambda u, v, q: at(u, v, q + out)
    manor.rings(f, 0.004, w - 0.004, 0.004, h - 0.004, [(0.0, -0.012), (0.0, 0.006), (0.004, 0.012), (0.012, 0.012), (0.018, 0.006), (0.021, 0.006)], m["oak"], "lade", root)
    plates.quad([f(w * 0.16, h * 0.47, 0.0085), f(w * 0.84, h * 0.47, 0.0085), f(w * 0.84, h * 0.88, 0.0085), f(w * 0.16, h * 0.88, 0.0085)], cell(i % (COLS * ROWS)))
    n, V = 9, []                                           # the cup: a quarter of a shell, open below
    for j in range(5):
        b = math.pi / 2 * j / 4
        for k in range(n + 1):
            a = math.pi * k / n
            V.append(f(w / 2 + math.cos(a) * 0.027 * math.cos(b * 0.98), h * 0.2 + math.sin(a) * 0.02 * math.cos(b * 0.6) + 0.0, 0.007 + 0.017 * math.sin(b) * math.sin(a) ** 0.5))
    kit.mesh("greepje", V, [(j * (n + 1) + k, j * (n + 1) + k + 1, (j + 1) * (n + 1) + k + 1, (j + 1) * (n + 1) + k) for j in range(4) for k in range(n)], m["brass"], root, smooth=True)
    if out > 0.02:
        for a, b, c, d in ((0.012, 0.02, 0.01, h * 0.8), (w - 0.02, w - 0.012, 0.01, h * 0.8), (0.012, w - 0.012, 0.01, 0.018)):
            manor.slab(f, a, b, c, d, -deep, -0.012, m["oak"], "bak", root)


def pot(root, r, x, y, z, m, blue, i, k=1.0, tilt=0.0):
    """An albarello: waisted, its foot turned, a lid with a knob, its name on the front of it."""
    e = builders.empty_at("pot", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((x, y, z)), (0, math.radians(tilt), math.radians(r.uniform(-9, 9)))
    prof = [(0.0, 0.0), (0.052, 0.0), (0.054, 0.006), (0.05, 0.016), (0.06, 0.034), (0.064, 0.055), (0.0595, 0.1), (0.0595, 0.13), (0.064, 0.17), (0.061, 0.19), (0.049, 0.204), (0.05, 0.214), (0.054, 0.219), (0.05, 0.228), (0.03, 0.24), (0.012, 0.246), (0.011, 0.254), (0.018, 0.262), (0.014, 0.274), (0.0, 0.278)]
    kit.lathe(e, "pot", [(a * k, b * k) for a, b in prof], m["white"], (0, 0, 0), 30)
    n, V, UV = 12, [], []
    (a0, b0), (a1, _), (_, b1), _ = cell(i % (COLS * ROWS))
    for j in range(5):
        t = j / 4
        yy = 0.058 + 0.112 * t
        rad = 0.0602 + 0.0044 * abs(2 * t - 1) ** 2
        for q in range(n + 1):
            a = math.radians(-62 + 124 * q / n)
            V.append((math.sin(a) * rad * k, yy * k, math.cos(a) * rad * k))
            UV.append((a0 + (a1 - a0) * q / n, b0 + (b1 - b0) * t))
    ob = kit.mesh("cartouche", V, [(j * (n + 1) + q, j * (n + 1) + q + 1, (j + 1) * (n + 1) + q + 1, (j + 1) * (n + 1) + q) for j in range(4) for q in range(n)], blue, e, smooth=True)
    uv = ob.data.uv_layers.active or ob.data.uv_layers.new()
    for l, u in zip(ob.data.loops, uv.data):
        u.uv = UV[l.vertex_index]


def stopfles(root, r, x, y, z, m, plates, i):
    """A stoppered bottle, brown or clear, half full of something."""
    k, w = r.uniform(0.15, 0.24), r.uniform(0.032, 0.046)
    g = m["amber"] if r.random() < 0.7 else m["clear"]
    kit.lathe(root, "stopfles", [(0.0, 0.0), (w, 0.0), (w, k * 0.62), (w * 0.86, k * 0.72), (w * 0.4, k * 0.8), (w * 0.38, k * 0.92), (w * 0.52, k * 0.94), (0.0, k * 0.94)], g, (x, y, z), 20)
    kit.lathe(root, "stop", [(0.0, k * 0.94), (w * 0.34, k * 0.95), (w * 0.44, k * 1.04), (w * 0.3, k * 1.12), (0.0, k * 1.13)], g, (x, y, z), 14)
    q = w * 0.9
    plates.quad([(x - q, y + k * 0.16, z + w + 0.0015), (x + q, y + k * 0.16, z + w + 0.0015), (x + q, y + k * 0.42, z + w + 0.0015), (x - q, y + k * 0.42, z + w + 0.0015)], cell(i % (COLS * ROWS)))


def ladenkast(root, p, w, h, d):
    """The wall of it: drawers to shoulder height, a ledge, three shelves of jars and bottles under low arches between
    turned pilasters, a cornice; the middle bay a niche for whoever keeps the shop. It faces local +z, its back at -d/2."""
    r, m, plates, tags = random.Random("%s kast" % p.get("seed", 1)), stuff(), Sheet(), Sheet()
    zf, top = d / 2, 1.92
    bays = max(3, round(w / 1.25)) | 1
    bw = w / bays
    kit.soft(root, "romp", (0, top / 2, -0.02), (w - 0.02, top, d - 0.1), m["dark"], 0.0, 1)
    face = lambda u, v, q: (u, v, zf - 0.05 + q)
    manor.run(face, -w / 2, w / 2, 0.0, [(0.0, 0.0), (0.05, 0.0), (0.05, 0.13), (0.035, 0.16), (0.0, 0.17)], m["oak"], "plint", root)
    slots = []
    for b in range(bays + 1):
        x = -w / 2 + b * bw
        manor.slab(face, max(-w / 2, x - 0.055), min(w / 2, x + 0.055), 0.17, top, -0.03, 0.014, m["oak"], "tussenstijl", root)
        manor.run(lambda u, v, q, x=x: face(x + v, u, q), 0.24, top - 0.06, 0.0, [(0.014, -0.02), (0.022, -0.014), (0.026, 0.0), (0.022, 0.014), (0.014, 0.02)], m["oak"], "kraal", root)
    for b in range(bays):
        x0 = -w / 2 + b * bw + 0.055
        cols = max(3, round((bw - 0.11) / 0.255))
        cw, rows = (bw - 0.11) / cols, 10
        rh = (top - 0.2) / rows
        for c in range(cols):
            for q in range(rows):
                slots.append((x0 + c * cw, 0.19 + q * rh, cw, rh))
    odd = r.sample(range(len(slots)), p.get("open", 9) + p.get("gone", 5))
    out, gone = set(odd[:p.get("open", 9)]), set(odd[p.get("open", 9):])
    for i, (x, y, cw, rh) in enumerate(slots):
        if i in gone:
            manor.slab(face, x + 0.004, x + cw - 0.004, y + 0.004, y + rh - 0.004, -0.02, -0.012, m["dark"], "gat", root)
            continue
        lade(root, lambda u, v, q, x=x, y=y: face(x + u, y + v, q), cw, rh, m, plates, r.choice(RED) if i in out else PLAIN[(i * 7 + r.randrange(3)) % len(PLAIN)], r.uniform(0.05, 0.22) if i in out else 0.0)
    manor.run(face, -w / 2 - 0.03, w / 2 + 0.03, top, [(-d + 0.1, 0.0), (0.03, 0.0), (0.05, 0.015), (0.05, 0.035), (0.03, 0.05), (-d + 0.1, 0.05)], m["oak"], "richel", root)
    zb = -d / 2 + 0.02                                      # the shelves stand back from the drawers
    deep, high = 0.24, h - 0.3
    back = lambda u, v, q: (u, v, zb + q)
    manor.slab(back, -w / 2, w / 2, top + 0.05, high, -0.01, 0.012, m["oak"], "achterwand", root)
    for b in range(bays + 1):
        x = -w / 2 + b * bw
        manor.slab(back, x - 0.05, x + 0.05, top + 0.05, high, 0.0, deep, m["oak"], "stijl", root)
        kit.lathe(root, "zuiltje", [(0.034, 0.0), (0.036, 0.05), (0.022, 0.08), (0.028, 0.12), (0.02, 0.2), (0.024, (high - top) * 0.5), (0.019, high - top - 0.28), (0.027, high - top - 0.2), (0.021, high - top - 0.16), (0.036, high - top - 0.1), (0.04, high - top - 0.05)], m["oak"], (x, top + 0.05, zb + deep + 0.02), 20)
    shelf = [top + 0.05, top + 0.05 + (high - top - 0.17) / 3, top + 0.05 + 2 * (high - top - 0.17) / 3]
    mid = bays // 2
    n = 0
    for b in range(bays):
        a, c = -w / 2 + b * bw + 0.05, -w / 2 + (b + 1) * bw - 0.05
        arch = [(a, high), (a, high - 0.16)] + [(a + (c - a) * t, high - 0.16 + 0.12 * math.sin(math.pi * t) ** 0.7) for t in [i / 16 for i in range(17)]] + [(c, high)]
        V = [back(u, v, q) for q in (deep - 0.02, deep + 0.012) for u, v in arch]
        k = len(arch)
        kit.mesh("boog", V, [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], m["oak"], root)
        if b == mid:
            continue
        for s, y in enumerate(shelf):
            if s:
                manor.run(back, a, c, y - 0.022, [(0.0, 0.0), (deep - 0.01, 0.0), (deep, 0.006), (deep, 0.016), (deep - 0.01, 0.022), (0.0, 0.022)], m["oak"], "plank", root)
            u = a + 0.085
            while u < c - 0.07:
                hit = r.random()
                if s < 2 and hit > 0.16 + 0.12 * (s == 0):
                    pot(root, r, u, y, zb + 0.12 + r.uniform(-0.02, 0.02), m, m["blue"], n, r.uniform(0.94, 1.03))
                    u += r.uniform(0.138, 0.155)
                elif s == 2 and hit > 0.1:
                    stopfles(root, r, u, y, zb + 0.12, m, tags, n)
                    u += r.uniform(0.1, 0.13)
                else:
                    u += r.uniform(0.14, 0.24)
                n += 5
    run = [(0.0, 0.0), (deep + 0.03, 0.0), (deep + 0.05, 0.03), (deep + 0.05, 0.06), (deep + 0.09, 0.09), (deep + 0.14, 0.15), (deep + 0.17, 0.17), (deep + 0.17, 0.21), (deep + 0.12, 0.24), (0.0, 0.25)]
    manor.run(back, -w / 2 - 0.05, w / 2 + 0.05, high, run, m["oak"], "kroonlijst", root)
    if p.get("name"):
        gilt = builders.material({"color": [0.62, 0.42, 0.14], "rough": 0.3, "metal": 0.9, "noise": 0.5, "grime": 0.6, "bevel": 0.0})
        street.text(root, p["name"], (0, high + 0.075, zb + deep + 0.115), 0.1, gilt, "DejaVuSerif-Bold.ttf", 0.004)
    hero_props.place(root, "cat_statue", at=(0, top + 0.05, zb + 0.16), yaw=p.get("cat", -90), scale=p.get("cat_scale", 1.0))      # the shop's own cat, in the middle of it all
    plates.build("naamplaatjes", m["plate"], root)
    tags.build("etiketten", m["plate"], root)


# ── The counter ──────────────────────────────────────────────────────────────────
def balans(root, x, y, z, m, tip=5.0):
    """Brass scales: a column on a box, the beam, two pans on their chains, one side down."""
    e = builders.empty_at("balans", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((x, y, z)), (0, 0, math.radians(14))
    kit.soft(e, "kistje", (0, 0.03, 0), (0.34, 0.06, 0.17), m["oak"], 0.008, 2)
    kit.lathe(e, "zuil", [(0.0, 0.06), (0.05, 0.06), (0.052, 0.07), (0.016, 0.09), (0.011, 0.12), (0.016, 0.24), (0.01, 0.3), (0.012, 0.42), (0.02, 0.44), (0.006, 0.47), (0.0, 0.5)], m["brass"], (0, 0, 0), 24)
    c, s = math.cos(math.radians(tip)), math.sin(math.radians(tip))
    ends = []
    for g in (-1, 1):
        q = (g * 0.17 * c, 0.43 + g * 0.17 * s, 0.0)
        manor.tube([(0, 0.43, 0), (g * 0.08 * c, 0.44 + g * 0.08 * s, 0), q], [0.009, 0.007, 0.004], m["brass"], 8, "juk").parent = e
        ends.append(q)
    for q in ends:
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.4
            manor.tube([q, (q[0] + math.cos(a) * 0.055, q[1] - 0.21, math.sin(a) * 0.055)], 0.0016, m["brass"], 4, "ketting").parent = e
        kit.lathe(e, "schaal", [(0.0, -0.222), (0.03, -0.22), (0.056, -0.208), (0.058, -0.206), (0.03, -0.2165), (0.0, -0.2185)], m["brass"], (q[0], q[1], 0), 28)


def toonbank(root, p, w, h, d):
    """The counter: oak in tall fielded panels, a marble top gone yellow at the edge, a brass gallery; the scales on it, a
    mortar, a lamp left on, prescriptions nobody will fill."""
    r, m = random.Random("toonbank"), stuff()
    face = lambda u, v, q: (u, v, d / 2 - 0.03 + q)
    kit.soft(root, "romp", (0, (h - 0.04) / 2, -0.01), (w - 0.04, h - 0.04, d - 0.06), m["oak"], 0.004, 1)
    n = max(3, round(w / 0.72))
    for i in range(n):
        a, b = -w / 2 + 0.05 + (w - 0.1) * i / n, -w / 2 + 0.05 + (w - 0.1) * (i + 1) / n
        manor.rings(face, a + 0.05, b - 0.05, 0.24, h - 0.16, manor.FIELDED, m["oak"], "paneel", root)
        if i:
            manor.post(face, a, 0.2, h - 0.08, [(0.0, -0.035), (0.022, -0.03), (0.03, 0.0), (0.022, 0.03), (0.0, 0.035)], m["oak"], "lisene", root)
    manor.run(face, -w / 2 + 0.01, w / 2 - 0.01, 0.0, [(0.0, 0.0), (0.05, 0.0), (0.05, 0.14), (0.035, 0.175), (0.0, 0.185)], m["oak"], "plint", root)
    kit.soft(root, "blad", (0, h - 0.02, 0.0), (w + 0.08, 0.04, d + 0.08), m["marble"], 0.013, 3)
    balans(root, p.get("scales", 0.55), h, 0.02, m)
    kit.lathe(root, "vijzel", [(0.0, 0.0), (0.05, 0.0), (0.052, 0.012), (0.034, 0.03), (0.038, 0.045), (0.066, 0.11), (0.078, 0.13), (0.074, 0.134), (0.06, 0.11), (0.03, 0.05), (0.0, 0.045)], m["brass"], (0.05, h, 0.12), 32)
    manor.tube([(0.03, h + 0.06, 0.12), (0.11, h + 0.21, 0.15)], [0.016, 0.009], m["brass"], 10, "stamper").parent = root
    hero_props.place(root, "bankers_lamp", at=(p.get("lamp", -0.95), h, -0.04), yaw=16)
    for i in range(7):                                       # prescriptions, a spike's worth
        x, z, a = r.uniform(-0.7, -0.1), r.uniform(-0.2, 0.2), r.uniform(0, 3.1)
        ux, uz = math.cos(a) * 0.052, math.sin(a) * 0.052
        vx, vz = -math.sin(a) * 0.074, math.cos(a) * 0.074
        y = h + 0.002 + 0.0012 * i
        hung(root, "recept", [(x - ux - vx, y, z - uz - vz), (x + ux - vx, y, z + uz - vz), (x + ux + vx, y + 0.004, z + uz + vz), (x - ux + vx, y, z - uz + vz)], builders.material({"manor": "letter", "value": 0.8}))
    for g in (-1, 1):                                        # sweets for the children, in their jars
        x = g * (w / 2 - 0.22)
        kit.lathe(root, "snoeppot", [(0.0, 0.0), (0.075, 0.0), (0.08, 0.02), (0.08, 0.17), (0.06, 0.2), (0.062, 0.215)], m["clear"], (x, h, 0.08), 28)
        kit.lathe(root, "deksel", [(0.0, 0.215), (0.066, 0.215), (0.066, 0.23), (0.02, 0.25), (0.022, 0.268), (0.0, 0.274)], m["brass"], (x, h, 0.08), 28)
        kit.lathe(root, "drop", [(0.0, 0.006), (0.072, 0.008), (0.073, 0.1), (0.05, 0.118), (0.0, 0.112)], builders.material({"color": [0.014, 0.012, 0.012] if g > 0 else [0.3, 0.06, 0.05], "rough": 0.4, "noise": 0.9, "noise_scale": 90.0, "bevel": 0.0}), (x, h, 0.08), 24)


# ── Glass cases, packets, what's on the floor ────────────────────────────────────
def packet(S, root, r, x, y, z, yaw, m, tilt=0.0, k=None):
    """A box of something: its face from the sheet, its other sides plain."""
    i = r.randrange(12) if k is None else k
    w, h, d = 0.125, 0.072, r.choice((0.024, 0.035, 0.05))
    c, s, ct, st = math.cos(yaw), math.sin(yaw), math.cos(tilt), math.sin(tilt)

    def at(u, v, q):
        v, q = v * ct - q * st, v * st + q * ct
        return (x + u * c + q * s, y + v, z - u * s + q * c)

    face = cell(i, 4, 3)
    plain = [(face[0][0] + 0.004, face[0][1] + 0.16)] * 4
    S.quad([at(-w / 2, 0, d), at(w / 2, 0, d), at(w / 2, h, d), at(-w / 2, h, d)], face)
    S.quad([at(w / 2, 0, 0), at(-w / 2, 0, 0), at(-w / 2, h, 0), at(w / 2, h, 0)], face)
    for a, b in ((-w / 2, -1), (w / 2, 1)):
        S.quad([at(a, 0, 0), at(a, 0, d), at(a, h, d), at(a, h, 0)], plain)
    S.quad([at(-w / 2, h, d), at(w / 2, h, d), at(w / 2, h, 0), at(-w / 2, h, 0)], plain)
    S.quad([at(-w / 2, 0, 0), at(w / 2, 0, 0), at(w / 2, 0, d), at(-w / 2, 0, d)], plain)


def vitrine(root, p, w, h, d):
    """A glass-fronted case against the wall: oak, a panelled foot, glazed doors ("broken": put in with an elbow), shelves of
    packets, picked over."""
    r, m, S = random.Random("%s vitrine" % p["pos"]), stuff(), Sheet()
    zb, foot = -d / 2, 0.62
    back = lambda u, v, q: (u, v, zb + q)
    face = lambda u, v, q: (u, v, d / 2 + q)
    kit.soft(root, "voet", (0, foot / 2, 0), (w, foot, d), m["oak"], 0.004, 1)
    manor.slab(back, -w / 2, w / 2, foot, h, 0.0, 0.02, m["oak"], "rug", root)
    for s in (-1, 1):
        manor.slab(back, min(s * w / 2, s * (w / 2 - 0.03)), max(s * w / 2, s * (w / 2 - 0.03)), foot, h, 0.0, d, m["oak"], "wang", root)
    manor.run(face, -w / 2 - 0.02, w / 2 + 0.02, h, [(-d, 0.0), (0.02, 0.0), (0.04, 0.03), (0.09, 0.08), (0.1, 0.12), (0.06, 0.14), (-d, 0.15)], m["oak"], "kroon", root)
    manor.run(face, -w / 2 - 0.01, w / 2 + 0.01, foot, [(-0.02, 0.0), (0.02, 0.0), (0.035, 0.012), (0.02, 0.03), (-0.02, 0.03)], m["oak"], "lijst", root)
    manor.run(face, -w / 2, w / 2, 0.0, [(-0.02, 0.0), (0.03, 0.0), (0.03, 0.1), (0.0, 0.13), (-0.02, 0.13)], m["oak"], "plint", root)
    n = max(2, round(w / 0.62))
    for i in range(n):
        a, b = -w / 2 + 0.03 + (w - 0.06) * i / n, -w / 2 + 0.03 + (w - 0.06) * (i + 1) / n
        manor.rings(face, a + 0.03, b - 0.03, 0.17, foot - 0.04, manor.FIELDED, m["oak"], "paneel", root)
        broken = i in p.get("broken", ())
        ajar = r.uniform(25, 95) if broken and r.random() < 0.6 else 0.0
        e = builders.empty_at("deurtje", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((a, 0, d / 2)), (0, 0, -math.radians(ajar))
        L = lambda u, v, q: (u, v, q)
        manor.rings(L, 0.003, b - a - 0.003, foot + 0.035, h - 0.01, [(0.0, -0.018), (0.0, 0.0), (0.006, 0.004), (0.042, 0.004), (0.048, -0.004), (0.048, -0.018)], m["oak"], "raam", e, cap=False)
        for v in (foot + (h - foot) * 0.36, foot + (h - foot) * 0.68):
            kit.soft(e, "roede", ((b - a) / 2, v, -0.006), (b - a - 0.09, 0.018, 0.018), m["oak"], 0.004, 2)
        kit.lathe(e, "knopje", [(0.0, 0.0), (0.012, 0.0), (0.013, 0.012), (0.0, 0.018)], m["brass"], (b - a - 0.024, foot + 0.55, 0.004), 12)
        if not broken:
            kit.mesh("ruit", [L(0.045, foot + 0.08, -0.01), L(b - a - 0.045, foot + 0.08, -0.01), L(b - a - 0.045, h - 0.055, -0.01), L(0.045, h - 0.055, -0.01)], [(0, 1, 2, 3)], m["glass"], e)
        else:
            V = []
            for _ in range(16):
                q, t, ln, wd = r.choice("lrbt"), r.uniform(0.05, 0.95), r.uniform(0.06, 0.3) * r.random() + 0.04, r.uniform(0.02, 0.07)
                u0, u1, v0, v1 = 0.045, b - a - 0.045, foot + 0.08, h - 0.055
                px, py, dx, dy = {"l": (u0, v0 + (v1 - v0) * t, 1, 0), "r": (u1, v0 + (v1 - v0) * t, -1, 0), "b": (u0 + (u1 - u0) * t, v0, 0, 1), "t": (u0 + (u1 - u0) * t, v1, 0, -1)}[q]
                V += [(px + wd * dy, py + wd * dx, -0.01), (px - wd * dy, py - wd * dx, -0.01), (px + dx * ln, py + dy * ln, -0.01)]
            kit.mesh("scherven", V, [(3 * q, 3 * q + 1, 3 * q + 2) for q in range(16)], m["glass"], e)
        left = 0.24 if broken else 0.82
        for s in range(5):
            y = foot + 0.03 + (h - foot - 0.05) * s / 5
            manor.slab(back, a, b, y - 0.016, y, 0.02, d - 0.05, m["oak"], "plank", root)
            u = a + 0.075
            while u < b - 0.07:
                if r.random() < left:
                    k = r.randrange(12)
                    for t in range(r.choice((1, 2, 2, 3))):
                        packet(S, root, r, u, y + 0.0725 * t, -d / 2 + r.uniform(0.09, 0.15), r.uniform(-0.12, 0.12), m, k=k)
                elif broken and r.random() < 0.3:
                    packet(S, root, r, u, y, -d / 2 + 0.12, r.uniform(-1.4, 1.4), m)
                u += 0.134
    S.build("doosjes", m["pack"], root)
    if p.get("lit", True):
        manor.slab(back, -w / 2 + 0.05, w / 2 - 0.05, h - 0.03, h - 0.02, 0.06, 0.1, builders.emissive("vitrinelicht", (0.86, 1.0, 0.92), 5.0), "tl", root)
        street.area_light(root, (0, h - 0.2, 0.0), w - 0.2, 0.2, p.get("power", 16.0), (0.86, 1.0, 0.92), "vitrinelicht")


def doosjes(root, p, w, h, d):
    """Packets and strips of tablets over the floor, floating or sunk, thickest near the cases."""
    r, m, S = random.Random("%s doosjes" % p.get("seed", 1)), stuff(), Sheet()
    for _ in range(p.get("count", 60)):
        packet(S, root, r, r.gauss(0, 0.26) * w, 0.004 + r.uniform(-0.006, 0.004), r.gauss(0, 0.26) * d, r.uniform(0, 6.28), m, tilt=r.choice((-1.5708, -1.5, -1.62, 0.0)))
    S.build("doosjes", m["pack"], root)
    foil, pill = builders.material({"color": [0.5, 0.5, 0.52], "rough": 0.25, "metal": 1.0, "noise": 0.4, "bevel": 0.0}), builders.material({"color": [0.5, 0.49, 0.45], "rough": 0.5, "noise": 0.2, "bevel": 0.0})
    for _ in range(p.get("count", 60) // 4):
        x, z, a = r.gauss(0, 0.28) * w, r.gauss(0, 0.28) * d, r.uniform(0, 360)
        e = builders.empty_at("strip", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((x, 0.012, z)), (0, 0, math.radians(a))
        kit.soft(e, "folie", (0, 0, 0), (0.095, 0.0016, 0.042), foil, 0.0005, 1)
        for i in range(5):
            for j in range(2):
                kit.lathe(e, "bobbel", [(0.0065, 0.0), (0.006, 0.0025), (0.0035, 0.0042), (0.0, 0.0045)], foil, ((i - 2) * 0.018, 0.001, (j - 0.5) * 0.019), 10)
    for _ in range(p.get("count", 60)):
        kit.soft(root, "tablet", (r.gauss(0, 0.2) * w, 0.013, r.gauss(0, 0.2) * d), (0.009, 0.004, 0.009), pill, 0.0018, 2)


def laatjes(root, p, w, h, d):
    """Drawers out of the wall, on the floor where they were thrown, what was in them round about."""
    r, m, plates = random.Random("%s laatjes" % p.get("seed", 1)), stuff(), Sheet()
    for i in range(p.get("count", 4)):
        e = builders.empty_at("laatje", (0, 0, 0), 0)
        e.parent = root
        e.location = builders.g2b((r.uniform(-0.5, 0.5) * w, 0.02, r.uniform(-0.5, 0.5) * d))
        e.rotation_euler = (math.radians(r.choice((0, 0, 178, 86)) + r.uniform(-6, 6)), math.radians(r.uniform(-8, 8)), r.uniform(0, 6.28))
        sheet = Sheet()
        lade(e, lambda u, v, q: (u - 0.127, v, q), 0.254, 0.172, m, sheet, r.choice(RED), 0.021, 0.3)
        manor.slab(lambda u, v, q: (u - 0.127, v, q), 0.012, 0.242, 0.01, 0.13, -0.285, -0.277, m["oak"], "achter", e)
        sheet.build("naamplaatje", m["plate"], e)


def ehbo_kast(root, p, w, h, d):
    """The first-aid cabinet: white enamel, a green cross, its door open on what's left in it."""
    white = builders.material({"color": [0.5, 0.51, 0.49], "rough": 0.3, "noise": 0.4, "grime": 0.7, "streaks": 0.7, "rust": 0.3, "bevel": 0.0})
    green, m, r = builders.material({"color": [0.01, 0.2, 0.07], "rough": 0.35, "noise": 0.3, "grime": 0.4, "bevel": 0.0}), stuff(), random.Random("ehbo")
    at = lambda u, v, q: (u, v, q)
    manor.slab(at, -w / 2, w / 2, 0, h, 0.0, 0.012, white, "rug", root)
    for a, b, c, e in ((-w / 2, -w / 2 + 0.012, 0, h), (w / 2 - 0.012, w / 2, 0, h), (-w / 2, w / 2, 0, 0.012), (-w / 2, w / 2, h - 0.012, h), (-w / 2, w / 2, h * 0.5, h * 0.5 + 0.008)):
        manor.slab(at, a, b, c, e, 0.0, d, white, "wand", root)
    door = builders.empty_at("deur", (0, 0, 0), 0)
    door.parent, door.location, door.rotation_euler = root, builders.g2b((-w / 2, 0, d)), (0, 0, -math.radians(p.get("ajar", 70)))
    kit.soft(door, "deur", (w / 2, h / 2, 0.01), (w - 0.004, h - 0.004, 0.02), white, 0.006, 2)
    for a, b in ((0.26, 0.085), (0.085, 0.26)):
        kit.soft(door, "kruis", (w / 2, h * 0.52, 0.0205), (a, b, 0.003), green, 0.001, 1)
    S = Sheet()
    for y in (0.014, h * 0.5 + 0.01):
        for u in (-0.12, 0.03, 0.15):
            if r.random() < 0.75:
                packet(S, root, r, u * w / 0.45, y, 0.03, r.uniform(-0.3, 0.3), m)
    S.build("doosjes", m["pack"], root)
    for i in range(3):
        kit.lathe(root, "zwachtel", [(0.0, 0.0), (0.024, 0.0), (0.026, 0.004), (0.026, 0.052), (0.024, 0.056), (0.0, 0.056)], m["paper"], (-0.1 + 0.075 * i, 0.012 if i % 2 else h * 0.5 + 0.009, d * 0.66), 18)


kit.PROPS.update({"ladenkast": ladenkast, "toonbank": toonbank, "vitrine": vitrine, "doosjes": doosjes, "laatjes": laatjes, "ehbo_kast": ehbo_kast})
