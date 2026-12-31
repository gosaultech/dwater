# damned_waters/tools/blender/paleis.py
# Purpose: Theater de Zilvermaan, the picture palace on the Reguliersbreestraat: two towers of glazed tile with
# bronze fins and lanterns of lit glass, between them a wall of peacock scales round a stained-glass moon, a
# marquee with its letterboard and four hundred bulbs, the name in silver tubes on top of it, a sign down the
# tower you can read from the square, and brass doors. Its artwork is drawn by tools/art/zilvermaan.py.
#   an outdoor facade with "deco": {"palace": true, "height", "tower_w", "blade": the tower its sign hangs on (0 | 1),
#   "dead": letters of that sign gone out, "power": what the marquee throws on the street}
#
# ELI5: a wedding cake built by a jeweller, for selling tickets.
import math
import random

import bpy

import builders
import combino
import kit
import manor
import manor_mats
import premiere
import street
from manor_mats import ART

at = lambda u, v, w: (u, v, w)
SILVER, AMBER = (0.55, 0.78, 1.0), (1.0, 0.66, 0.3)
NAME = "ZILVERMAAN"


def art(name):
    f = ART / f"{name}.png"
    if not f.exists():
        raise FileNotFoundError(f"{f}: paint it first (python3 tools/art/zilvermaan.py)")
    return f


# ── What it's made of ────────────────────────────────────────────────────────────
def faience(n, out, k):
    """Glazed peacock scales in relief: the glaze pools dark in the hollows, thin and bright on the ribs."""
    s = k.get("scale", 1.1)                               # metres a repeat
    v = n.uv(1 / s)
    col, h = n.image(art("zm_tegel"), v), n.grey(n.image(art("zm_tegel_h"), v, False))
    kiln = n.noise(0.8, 5.0)
    col = n.mix(col, k.get("tint", [0.62, 0.66, 0.66]), 1.0, "MULTIPLY")
    col = n.mix(col, (0.45, 0.42, 0.4), n.mul(n.ss(kiln, 0.4, 0.66), 0.7), "MULTIPLY")
    soot = n.mul(n.ss(h, 0.6, 0.1), n.ss(n.noise(2.4, 7.0, rough=0.62), 0.3, 0.6))
    col = n.mix(col, (0.012, 0.012, 0.012), n.mul(soot, 0.8))
    craze = n.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    craze.inputs["Scale"].default_value = 70.0
    n.nt.links.new(n.P, craze.inputs["Vector"])
    nor = n.bump(n.sub(h, n.mul(n.ss(craze.outputs["Distance"], 0.03, 0.0), 0.012)), 1.0, 0.05 * s)
    b = n.shader(out, col, n.add(0.12, n.mul(soot, 0.5)), nor)
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 0.8, 0.06
    return b


def tegels(n, out, k):
    """Glazed bricks, laid in bond, no two fired quite alike; some have let go of their glaze."""
    w, h = k.get("size", [0.3, 0.15])
    t = n.node("ShaderNodeTexBrick", offset=0.5)
    n.nt.links.new(n.uv(), t.inputs["Vector"])
    for a, v in (("Brick Width", w), ("Row Height", h), ("Mortar Size", 0.004), ("Mortar Smooth", 0.3), ("Scale", 1.0), ("Bias", 0.0)):
        t.inputs[a].default_value = v
    t.inputs["Color1"].default_value, t.inputs["Color2"].default_value, t.inputs["Mortar"].default_value = (0, 0, 0, 1), (1, 1, 1, 1), (0.5, 0.5, 0.5, 1)
    joint, one = t.outputs["Fac"], n.grey(t.outputs["Color"])
    c = k.get("color", [0.02, 0.085, 0.085])
    col = n.mix([v * 0.6 for v in c], [min(1.0, v * 1.5) for v in c], n.add(n.mul(one, 0.75), n.mul(n.noise(1.2, 5.0), 0.3)))
    pool = n.ss(n.noise(14.0, 4.0), 0.35, 0.7)
    col = n.mix(col, [v * 0.45 for v in c], n.mul(pool, 0.5))
    chip = n.ss(n.add(n.noise(9.0, 8.0, rough=0.68), n.mul(joint, 0.09)), 0.665, 0.69)
    col = n.mix(n.mix(col, (0.018, 0.017, 0.016), joint), (0.2, 0.15, 0.105), chip)
    wavy = n.add(n.mul(n.noise(16.0, 3.0), 0.3), n.mul(one, 0.35))
    nor = n.bump(n.sub(n.sub(wavy, n.mul(joint, 1.0)), n.mul(chip, 0.4)), 0.75, 0.006)
    b = n.shader(out, col, n.add(0.2 if "matt" in k else 0.13, n.mul(n.math("MAXIMUM", joint, chip), 0.6)), nor)
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = (0.45, k["matt"]) if "matt" in k else (0.7, 0.05)
    return b


def brandglas(n, out, k):
    """Stained glass with the house lights on behind it: the leads black, the light stronger low down, where the lamps are."""
    v = n.uv()
    col, lead = n.image(art("zm_glas"), v, ext="EXTEND"), n.grey(n.image(art("zm_lood"), v, False, ext="EXTEND"))
    g = n.node("ShaderNodeGamma")
    n.put(col, g.inputs[0])
    g.inputs[1].default_value = 1.5
    b = n.shader(out, n.mix(n.mix(g.outputs[0], (0.2, 0.2, 0.2), 1.0, "MULTIPLY"), (0.02, 0.02, 0.021), lead), n.add(0.08, n.mul(lead, 0.4)), n.bump(n.add(lead, n.mul(n.noise(22.0, 3.0), 0.16)), 0.6, 0.012))
    n.put(g.outputs[0], b.inputs["Emission Color"])
    behind = n.add(0.42, n.mul(n.noise(0.55, 3.0), 1.1))
    n.put(n.mul(n.mul(n.sub(1.0, lead), behind), k.get("strength", 2.2)), b.inputs["Emission Strength"])
    return b


def lichtbak(n, out, k):
    """A picture with tubes behind it: the letterboard, a poster in its case. "strength": how bright."""
    col = n.image(art(k["art"]), n.uv(), ext="EXTEND")
    b = n.shader(out, n.mix(col, (0.5, 0.5, 0.5), 1.0, "MULTIPLY"), 0.12, None)
    n.put(n.mix(col, k.get("tint", [1.0, 0.93, 0.8]), 1.0, "MULTIPLY"), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = k.get("strength", 2.0)
    return b


for q in (faience, tegels, brandglas, lichtbak):
    manor_mats.RECIPES[q.__name__] = q
manor_mats.WEAR["faience"] = {"bevel": 0.0, "grime": 0.7, "streaks": 0.7, "silt": 0.5}
manor_mats.WEAR["tegels"] = {"bevel": 0.0, "grime": 0.9, "streaks": 0.9, "silt": 0.6}
manor_mats.WEAR["brandglas"] = manor_mats.WEAR["lichtbak"] = {"bevel": 0.0, "grime": 0.0, "streaks": 0.0}


def hung(root, name, P, m):
    """A picture on four corners (from bottom left, anticlockwise)."""
    ob = kit.mesh(name, P, [(0, 1, 2, 3)], m, root)
    uv = ob.data.uv_layers.active or ob.data.uv_layers.new()
    for q, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        q.uv = c
    return ob


def stack(root, name, plan, v0, v1, m, soft=0.012):
    """A plan (u, w) raised from v0 to v1."""
    n = len(plan)
    V = [(u, v, w) for v in (v0, v1) for u, w in plan]
    ob = kit.mesh(name, V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], m, root)
    if soft:
        kit.bevel(ob, soft, 2)
    return ob


def bulbs(root, pts, m, r=0.027):
    """A string of round lamps as one mesh, each in its little cup."""
    V, F = [], []
    ring, lat = 10, 6
    for x, y, z in pts:
        o = len(V)
        for j in range(lat + 1):
            a = math.pi * j / lat
            V += [(x + r * math.sin(a) * math.cos(2 * math.pi * i / ring), y + r * math.cos(a), z + r * math.sin(a) * math.sin(2 * math.pi * i / ring)) for i in range(ring)]
        F += [(o + j * ring + i, o + j * ring + (i + 1) % ring, o + (j + 1) * ring + (i + 1) % ring, o + (j + 1) * ring + i) for j in range(lat) for i in range(ring)]
    return kit.mesh("lampjes", V, F, m, root, smooth=True)


# ── Its parts ────────────────────────────────────────────────────────────────────
def octo(u0, u1, back, out, cut):
    return [(u0, back), (u0, out - cut), (u0 + cut, out), (u1 - cut, out), (u1, out - cut), (u1, back)]


def tower(root, u0, H, tw, s0, m, r, which):
    """Glazed brick with its corners cut, a foot of black stone, bronze fins climbing past slits of light, and at
    the top, stepped back three times, a lantern of lit glass under a copper hat."""
    u1, c = u0 + tw, u0 + tw / 2
    stack(root, "torenvoet", octo(u0 - 0.03, u1 + 0.03, -0.4, 0.58, 0.45), 0.0, 0.58, m["black"])
    stack(root, "toren", octo(u0, u1, -0.4, 0.52, 0.42), 0.56, H + 1.0, m["slab"], 0.0)
    for v, t, out in ((s0 - 0.12, 0.2, 0.09), (s0 + 0.12, 0.09, 0.05), (H - 1.4, 0.12, 0.06), (H + 0.9, 0.24, 0.12)):
        stack(root, "band", octo(u0 - out, u1 + out, -0.4, 0.52 + out, 0.42 + out * 0.4), v, v + t, m["bronze"])
    front = lambda u, v, w: (u, v, 0.52 + w)
    a, b = u0 + 0.52, u1 - 0.52                              # a long panel of scales up its face
    manor.rings(front, a, b, s0 + 0.5, H - 1.75, [(0.0, -0.05), (0.0, 0.04), (0.03, 0.055), (0.07, 0.055), (0.085, 0.02), (0.1, 0.015)], m["bronze"], "lijst", root, cap=False)
    kit.mesh("schubben", [front(a + 0.09, s0 + 0.59, 0.016), front(b - 0.09, s0 + 0.59, 0.016), front(b - 0.09, H - 1.84, 0.016), front(a + 0.09, H - 1.84, 0.016)], [(0, 1, 2, 3)], m["scales"], root)
    for i, (du, top) in enumerate(((-0.62, H + 0.4), (-0.21, H + 1.9), (0.21, H + 1.9), (0.62, H + 0.4))):   # the fins, blunt-nosed, like the prow of something
        P = [(c + du - 0.05, 0.5), (c + du - 0.05, 0.68), (c + du, 0.76), (c + du + 0.05, 0.68), (c + du + 0.05, 0.5)]
        stack(root, "vin", P, s0 + 0.2, top, m["bronze"], 0.006)
        kit.lathe(root, "vinpunt", [(0.0, 0.0), (0.075, 0.02), (0.09, 0.09), (0.05, 0.2), (0.02, 0.4), (0.0, 0.42)], m["gilt"], (c + du, top - 0.03, 0.63), 12)
    for j in range(5):                                       # slits of light between them, one or two gone out
        v = s0 + 1.1 + j * (H - s0 - 3.6) / 4.6
        lit = r.random() > 0.25
        for du in (-0.415, 0.0, 0.415):
            manor.slab(front, c + du - 0.075, c + du + 0.075, v, v + 1.35, 0.0, 0.028, m["bronze"], "spleet", root)
            manor.slab(front, c + du - 0.052, c + du + 0.052, v + 0.03, v + 1.32, 0.02, 0.034, m["warm"] if lit else m["dark"], "spleetglas", root)
    y = H + 1.1                                              # stepped back, and back
    for grow, t in ((-0.16, 0.7), (-0.34, 0.55), (-0.5, 0.4)):
        stack(root, "trap", octo(u0 - grow, u1 + grow, -0.4 - grow, 0.52 + grow, 0.42), y, y + t, m["slab"], 0.02)
        stack(root, "trapband", octo(u0 - grow - 0.05, u1 + grow + 0.05, -0.4 - grow, 0.57 + grow, 0.44), y + t - 0.02, y + t + 0.08, m["bronze"])
        y += t + 0.06
    rr, cz = tw * 0.27, 0.02                                 # the lantern
    kit.lathe(root, "lantaarn", [(rr - 0.03, 0.0), (rr - 0.03, 1.7)], m["lamp"], (c, y, cz), 24)
    kit.lathe(root, "lantaarnvloer", [(0.0, 0.0), (rr + 0.12, 0.0), (rr + 0.12, 0.1), (rr + 0.03, 0.16), (0.0, 0.16)], m["bronze"], (c, y - 0.02, cz), 24)
    for i in range(12):
        q = 2 * math.pi * i / 12
        kit.soft(root, "stijl", (c + rr * math.cos(q), y + 0.85, cz + rr * math.sin(q)), (0.045, 1.72, 0.045), m["bronze"], 0.008, 2)
    for v in (0.55, 1.12):
        kit.lathe(root, "ring", [(rr + 0.01, 0.0), (rr + 0.035, 0.0), (rr + 0.035, 0.05), (rr + 0.01, 0.05), (rr + 0.01, 0.0)], m["bronze"], (c, y + v, cz), 24, caps=False)
    kit.lathe(root, "koepel", [(rr + 0.22, 0.0), (rr + 0.24, 0.07), (rr + 0.12, 0.13), (rr + 0.06, 0.34), (rr * 0.82, 0.7), (rr * 0.5, 1.0), (rr * 0.22, 1.18), (0.07, 1.3), (0.045, 1.75), (0.0, 1.77)], m["copper"], (c, y + 1.68, cz), 32)
    for i in range(12):
        q = 2 * math.pi * i / 12
        manor.tube([(c + math.cos(q) * R, y + 1.68 + v, cz + math.sin(q) * R) for R, v in ((rr + 0.13, 0.13), (rr + 0.075, 0.34), (rr * 0.83, 0.71), (rr * 0.51, 1.01), (rr * 0.2, 1.2))], 0.014, m["copper"], 6, "naad").parent = root
    crescent(root, (c, y + 3.75, cz), 0.42, m["silver"], 0.07)
    # the picture case at its foot, lit from inside
    v0, v1 = 0.74, 2.62
    q = (v1 - v0) * 900 / 1290 / 2
    manor.rings(front, c - q - 0.1, c + q + 0.1, v0 - 0.1, v1 + 0.1, [(0.0, -0.04), (0.0, 0.07), (0.02, 0.09), (0.06, 0.09), (0.08, 0.07), (0.1, 0.045)], m["bronze"], "kast", root, cap=False)
    hung(root, "affiche", [front(c - q, v0, 0.045), front(c + q, v0, 0.045), front(c + q, v1, 0.045), front(c - q, v1, 0.045)], builders.material({"manor": "lichtbak", "art": f"zm_affiche{which}", "strength": 1.5}))
    kit.mesh("kastruit", [front(c - q, v0, 0.075), front(c + q, v0, 0.075), front(c + q, v1, 0.075), front(c - q, v1, 0.075)], [(0, 1, 2, 3)], m["glass"], root)
    kit.lathe(root, "schelp", [(0.0, 0.0), (0.05, 0.015), (0.3, 0.09), (0.34, 0.12), (0.3, 0.115), (0.0, 0.05)], m["bronze"], (c, v1 + 0.3, 0.52), 24)


def crescent(root, c, R, m, thick, yaw=0.0):
    """The silver moon, standing: `R` its radius."""
    n, o, q = 40, R * 0.42, R * 0.86
    e = math.acos((R * R + o * o - q * q) / (2 * R * o))                 # where the bite meets the rim
    f = math.pi - math.acos((q * q + o * o - R * R) / (2 * q * o))
    outer = [(R * math.cos(a), R * math.sin(a)) for a in [e + (2 * math.pi - 2 * e) * i / n for i in range(n + 1)]]
    inner = [(o + q * math.cos(a), q * math.sin(a)) for a in [f + (2 * math.pi - 2 * f) * i / n for i in range(n + 1)]]
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    P = [(c[0] + x * ca + s * thick * sa, c[1] + y, c[2] - x * sa + s * thick * ca) for s in (-0.5, 0.5) for line in (outer, inner) for x, y in line]
    k = n + 1
    F = []
    for i in range(n):
        F += [(i, i + 1, k + i + 1, k + i), (2 * k + i, 3 * k + i, 3 * k + i + 1, 2 * k + i + 1), (i, 2 * k + i, 2 * k + i + 1, i + 1), (k + i, k + i + 1, 3 * k + i + 1, 3 * k + i)]
    return kit.mesh("maan", P, F, m, root)


def middle(root, W, H, tw, s0, m, strength):
    """The wall between the towers: scales, a stepped frame, the great window deep in it, and over it a sunrise of
    bronze with the word THEATER."""
    a, b = tw, W - tw
    wa, wb, va, vb = a + 1.25, b - 1.25, s0 + 1.75, H - 1.9
    for u0, u1, v0, v1 in ((a, wa, s0, H), (wb, b, s0, H), (wa, wb, s0, va), (wa, wb, vb, H)):
        kit.mesh("schubbenmuur", [(u0, v0, 0.0), (u1, v0, 0.0), (u1, v1, 0.0), (u0, v1, 0.0)], [(0, 1, 2, 3)], m["scales2"], root)
    manor.rings(at, wa, wb, va, vb, [(-0.42, -0.02), (-0.42, 0.1), (-0.39, 0.13), (-0.3, 0.13), (-0.28, 0.09), (-0.2, 0.09), (-0.18, 0.2), (-0.15, 0.23), (-0.06, 0.23), (-0.03, 0.2), (0.0, 0.1), (0.0, -0.3)], m["bronze"], "raamlijst", root, cap=False)
    hung(root, "brandglas", [(wa, va, -0.26), (wb, va, -0.26), (wb, vb, -0.26), (wa, vb, -0.26)], builders.material({"manor": "brandglas", "strength": strength}))
    for i in range(1, 5):
        kit.soft(root, "roede", (wa + (wb - wa) * i / 5, (va + vb) / 2, -0.21), (0.045, vb - va, 0.1), m["bronze"], 0.01, 2)
    for i in range(1, 6):
        kit.soft(root, "roede", ((wa + wb) / 2, va + (vb - va) * i / 6, -0.215), (wb - wa, 0.035, 0.08), m["bronze"], 0.01, 2)
    for s, u in ((1, wa), (-1, wb)):                         # its upper corners stepped in, as they liked it
        for wide, high, down in ((0.4, 0.32, 0.16), (0.2, 0.24, 0.42)):
            kit.soft(root, "hoektrede", (u + s * wide / 2, vb - down, -0.12), (wide, high, 0.3), m["bronze"], 0.015, 2)
    c = W / 2                                                # the parapet climbs to the middle in steps; the rays stand on it
    y = H
    for k, half in enumerate(((b - a) / 2, (b - a) / 2 - 0.9, (b - a) / 2 - 1.9, (b - a) / 2 - 2.9)):
        t = 0.34 + 0.05 * k
        kit.mesh("trapgevel", [(c + sx * half, v, w) for v in (y, y + t) for sx, w in ((-1, 0.03), (1, 0.03), (1, -0.4), (-1, -0.4))], [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7)], m["slab"], root)
        manor.run(at, c - half - 0.05, c + half + 0.05, y + t, [(-0.45, -0.01), (0.07, -0.01), (0.1, 0.03), (0.1, 0.07), (0.05, 0.1), (-0.45, 0.1)], m["bronze"], "dekrand", root)
        y += t + 0.1
    for i in range(13):
        q = math.radians(18 + 144 * i / 12)
        L = 1.9 if i % 2 == 0 else 1.45
        p0, p1 = 0.62, L
        d = (math.cos(q), math.sin(q))
        nrm = (-d[1], d[0])
        w0, w1 = 0.035, 0.105
        P = [(c + d[0] * R + nrm[0] * s * w, y - 0.1 + d[1] * R + nrm[1] * s * w) for R, w, s in ((p0, w0, -1), (p1, w1, -1), (p1 + 0.12, 0.0, 1), (p1, w1, 1), (p0, w0, 1))]
        kit.mesh("straal", [(u, v, w) for w in (-0.1, 0.02) for u, v in P], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(j, 5 + j, 5 + (j + 1) % 5, (j + 1) % 5) for j in range(5)], m["gilt"], root)
    crescent(root, (c, y + 0.12, 0.05), 0.5, m["silver"], 0.12)
    street.text(root, "THEATER", (c, H - 0.95, 0.03), 0.78, m["gilt"], "DejaVuSerif-Bold.ttf", 0.05)


def marquee(root, W, tw, s0, m, r, sh):
    """The canopy: rounded at its corners, bronze lips with a row of bulbs in each, the letterboard round three sides
    of it, its belly full of lamps, and the house's name standing on its edge in silver tubes."""
    a, b, y0, y1, out, R = tw - 0.3, W - tw + 0.3, s0 - 1.3, s0 + 0.28, sh.get("marquee_out", 2.7), 0.55
    corner = [(b - R + R * math.cos(q), out - R + R * math.sin(q)) for q in [math.pi / 2 * i / 10 for i in range(11)]]
    plan = [(b, -0.02)] + corner + [(a + b - u, w) for u, w in reversed(corner)] + [(a, -0.02)]
    grow = lambda g: [(u + g * (1 if u > W / 2 else -1) * (1.0 if abs(u - W / 2) > (b - a) / 2 - R - 1e-6 else 0.0), w + (g if w > 0 else 0)) for u, w in plan]
    stack(root, "luifel", plan, y0 + 0.08, y1 - 0.08, m["dark"], 0.0)
    for v0, v1, g in ((y0 - 0.06, y0 + 0.1, 0.1), (y0 + 0.1, y0 + 0.14, 0.05), (y1 - 0.1, y1 + 0.08, 0.1), (y1 - 0.15, y1 - 0.1, 0.05)):
        stack(root, "lip", grow(g), v0, v1, m["bronze"], 0.012)
    P = plan[1:-1]                                           # the bulbs along both lips
    line, d = [], 0.0
    pts = [(b + 0.0, 0.1)] + P + [(a, 0.1)]
    for (u0, w0), (u1, w1) in zip(pts, pts[1:]):
        L = math.hypot(u1 - u0, w1 - w0)
        while d < L:
            u, w = u0 + (u1 - u0) * d / L, w0 + (w1 - w0) * d / L
            nx, nz = (w1 - w0) / L, -(u1 - u0) / L
            line.append((u + nx * 0.115, w + nz * 0.115))
            d += 0.155
        d -= L
    on, off = [], []
    for v in (y0 + 0.02, y1 - 0.01):
        for u, w in line:
            (on if r.random() > 0.07 else off).append((u, v, w))
    bulbs(root, on, m["bulb"]).visible_shadow = False
    bulbs(root, off, m["glassy"])
    # the letterboard: in front, and round both sides
    v0, v1 = y0 + 0.17, y1 - 0.17
    e = R + 0.02
    board = lambda name, P: hung(root, "letterbak", P, builders.material({"manor": "lichtbak", "art": name, "strength": sh.get("board", 2.4)}))
    board("zm_bord", [(a + e, v0, out + 0.03), (b - e, v0, out + 0.03), (b - e, v1, out + 0.03), (a + e, v1, out + 0.03)])
    board("zm_bord_l", [(a - 0.03, v0, 0.08), (a - 0.03, v0, out - e), (a - 0.03, v1, out - e), (a - 0.03, v1, 0.08)])
    board("zm_bord_r", [(b + 0.03, v0, out - e), (b + 0.03, v0, 0.08), (b + 0.03, v1, 0.08), (b + 0.03, v1, out - e)])
    for c in (corner, [(a + b - u, w) for u, w in corner]):  # the rounded corners are ribbed bronze
        for u, w in c[::2]:
            kit.soft(root, "rib", (u, (y0 + y1) / 2, w), (0.05, y1 - y0 - 0.1, 0.05), m["bronze"], 0.015, 2)
    # its belly: coffers of bronze, a lamp in each
    nu, nw = 16, 5
    cups, dead = [], []
    for i in range(nu):
        for j in range(nw):
            u, w = a + 0.35 + (b - a - 0.7) * (i + 0.5) / nu, 0.2 + (out - 0.4) * (j + 0.5) / nw
            kit.lathe(root, "schoteltje", [(0.17, -0.02), (0.185, 0.0), (0.12, 0.05), (0.03, 0.07)], m["gilt"], (u, y0 - 0.075, w), 20, caps=False)
            (cups if r.random() > 0.1 else dead).append((u, y0 - 0.09, w))
    bulbs(root, cups, m["bulb"], 0.036).visible_shadow = False
    bulbs(root, dead, m["glassy"], 0.036)
    # the name: sheet-metal letters with their tubes, on a rail
    size, y = 1.02, y1 + 0.72
    for du in range(9):
        u = a + 0.5 + (b - a - 1.0) * du / 8
        manor.tube([(u, y1, out - 0.32), (u, y + 0.1, out - 0.32), (u, y1 + 0.1, 0.5)], 0.016, m["black"], 6, "schoor").parent = root
    manor.tube([(a + 0.3, y1 + 0.17, out - 0.3), (b - 0.3, y1 + 0.17, out - 0.3)], 0.022, m["black"], 8, "rail").parent = root
    street.text(root, NAME, (W / 2, y, out - 0.24), size, m["black"], "DejaVuSerif-Bold.ttf", 0.1)
    import city
    tube = city.neon_text(root, NAME, (W / 2, y, out - 0.1), size, SILVER, 4.5, font="DejaVuSerif-Bold.ttf", tube=0.014)
    tube.visible_shadow = False
    for s in (0.24, 0.76):                                   # held up by rods from the wall
        u = a + (b - a) * s
        manor.tube([(u, s0 + 3.6, 0.0), (u, y1 + 0.05, out - 0.25)], 0.024, m["bronze"], 8, "trekstang").parent = root
        premiere.turned(root, "roos", [(0.0, 0.0), (0.14, 0.0), (0.12, 0.05), (0.05, 0.08), (0.0, 0.08)], m["bronze"], (u, s0 + 3.6, 0.0), 20)
    p = sh.get("power", 420.0)
    for u, share in ((W / 2 - 3.0, 0.3), (W / 2, 0.4), (W / 2 + 3.0, 0.3)):
        ld = bpy.data.lights.new("luifel_licht", "AREA")
        ld.shape, ld.size, ld.size_y, ld.energy, ld.color = "RECTANGLE", 2.8, out - 0.6, p * share, (1.0, 0.76, 0.46)
        ob = bpy.data.objects.new("luifel_licht", ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent, ob.location = root, builders.g2b((u, y0 - 0.16, out / 2))
        street.hide_panel(ob)
    street.area_light(root, (W / 2, (y0 + y1) / 2, out + 0.12), b - a - 1.2, y1 - y0, p * 0.55, (1.0, 0.9, 0.74), "bord_licht")
    street.area_light(root, (W / 2, y, out + 0.2), 8.0, 1.0, p * 0.3, SILVER, "naam_licht")
    # what falls back on the wall over it
    ld = bpy.data.lights.new("muur_licht", "AREA")
    ld.shape, ld.size, ld.size_y, ld.energy, ld.color = "RECTANGLE", 8.0, 0.5, p * 0.6, (0.75, 0.84, 1.0)
    ob = bpy.data.objects.new("muur_licht", ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location, ob.rotation_euler = root, builders.g2b((W / 2, y1 + 0.35, 1.7)), (math.radians(180 - 30), 0, 0)
    street.hide_panel(ob)


def blade(root, u, s0, m, r, dead, side):
    """The sign down the tower: a fin of black enamel out over the pavement, its letters one above the other in silver
    tube on both faces, a running border of bulbs, the moon on top of it."""
    n, step = len(NAME), 0.98
    y0 = s0 + 1.0
    y1, w0, w1 = y0 + n * step + 0.5, 0.95, 2.05
    F = lambda s: (lambda a, b, c: (u + s * c, b, a))        # its two faces: a across it, b up
    kit.soft(root, "vaan", (u, (y0 + y1) / 2, (w0 + w1) / 2), (0.34, y1 - y0, w1 - w0), m["black"], 0.05, 4)
    for v in (y0 + 0.6, (y0 + y1) / 2, y1 - 0.6):
        kit.soft(root, "arm", (u, v, 0.7), (0.09, 0.14, 0.62), m["bronze"], 0.015, 2)
    on, off = [], []
    for s in (-1, 1):
        for i in range(int((y1 - y0 - 0.2) / 0.17) + 1):
            for w in (w0 + 0.075, w1 - 0.075):
                (on if r.random() > 0.06 else off).append((u + s * 0.185, y0 + 0.1 + i * 0.17, w))
        manor.rings(lambda a, b, c, s=s: (u + s * (0.172 + c), b, a), w0 + 0.03, w1 - 0.03, y0 + 0.03, y1 - 0.03, [(0.0, 0.0), (0.0, 0.02), (0.012, 0.024), (0.085, 0.024), (0.1, 0.012), (0.1, 0.0)], m["bronze"], "vaanrand", root, cap=False)
        import city
        for i, c in enumerate(NAME):
            v = y1 - 0.42 - (i + 0.5) * step + 0.12
            p = (u + s * 0.2, v, (w0 + w1) / 2)
            street.text(root, c, (u + s * 0.178, v, (w0 + w1) / 2), 0.86, m["enamel"], "DejaVuSerif-Bold.ttf", 0.012, yaw=90 * s)
            if i in dead:
                q = city.neon_text(root, c, p, 0.86, (0.1, 0.1, 0.11), 0.02, yaw=90 * s, font="DejaVuSerif-Bold.ttf", tube=0.013)
            else:
                q = city.neon_text(root, c, p, 0.86, SILVER, 6.0, yaw=90 * s, font="DejaVuSerif-Bold.ttf", tube=0.013)
            q.visible_shadow = False
    bulbs(root, on, m["bulb"], 0.03).visible_shadow = False
    bulbs(root, off, m["glassy"], 0.03)
    crescent(root, (u, y1 + 0.95, (w0 + w1) / 2), 0.92, m["black"], 0.2, 90)
    for s in (-1, 1):
        for q in (0.86, 0.7):
            crescent(root, (u + s * 0.13, y1 + 0.95, (w0 + w1) / 2), 0.92 * q, m["moon"], 0.02, 90)
    for s in (-1, 1):                                        # what it throws up and down the street
        ld = bpy.data.lights.new("vaan_licht", "AREA")
        ld.shape, ld.size, ld.size_y, ld.energy, ld.color = "RECTANGLE", 1.0, y1 - y0, 240.0, SILVER
        ob = bpy.data.objects.new("vaan_licht", ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent, ob.location = root, builders.g2b((u + s * 0.3, (y0 + y1) / 2, (w0 + w1) / 2))
        ob.rotation_euler = (math.radians(90), 0, math.radians(90 if s > 0 else -90))
        street.hide_panel(ob)


def doors(root, f, a, b, s0, m, r):
    """Brass and bevelled glass from tower to tower: double doors with a moon cut in the glass, the ticket window, and
    one bay left open (the game hangs that door itself)."""
    sh, W = f["shop"], b - a
    u0, u1, n, top_v = street.layout.shop_bays(W, s0, sh.get("top", 2.8))
    live = min(sh.get("door_bay", n // 2), n - 1) if sh.get("enter") else None
    w, light = -0.14, top_v - 0.55
    L = lambda u, v, q: (a + u, v, w + q)
    manor.slab(L, 0.0, W, top_v, s0 - 1.2, -0.2, 0.02, m["slab"], "latei", root)
    for q in (0.0, u0 - 0.02), (u1 + 0.02, W):
        manor.slab(L, q[0], q[1], 0.0, top_v, -0.2, 0.02, m["black"], "dag", root)
    x = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
    for q in x:                                              # fluted bronze between the bays
        kit.soft(root, "kolom", (a + q, top_v / 2, w), (0.1, top_v, 0.13), m["bronze"], 0.012, 2)
        for d in (-0.025, 0.0, 0.025):
            manor.tube([L(q + d, 0.3, 0.068), L(q + d, top_v - 0.2, 0.068)], 0.008, m["gilt"], 6, "cannelure").parent = root
    manor.run(L, u0, u1, light, [(-0.06, -0.03), (0.05, -0.03), (0.075, 0.0), (0.05, 0.03), (-0.06, 0.03)], m["bronze"], "kalf", root)
    manor.run(L, u0 - 0.1, u1 + 0.1, top_v - 0.03, [(-0.1, -0.05), (0.08, -0.05), (0.11, -0.01), (0.11, 0.03), (0.06, 0.06), (-0.1, 0.06)], m["bronze"], "bovenlijst", root)
    for i in range(n):
        p, q = x[i] + 0.05, x[i + 1] - 0.05
        for k in range(1, 6):                                # rays in the lights over them
            t = math.pi * k / 6
            c = (p + q) / 2
            reach = min((q - p) / 2 / max(1e-3, abs(math.cos(t))), (top_v - 0.09 - light) / math.sin(t))
            manor.tube([L(c, light + 0.03, 0.0), L(c + math.cos(t) * reach, light + 0.03 + math.sin(t) * reach * 0.96, 0.0)], 0.007, m["gilt"], 6, "straaltje").parent = root
        kit.mesh("bovenlicht", [L(p, light, -0.01), L(q, light, -0.01), L(q, top_v - 0.06, -0.01), L(p, top_v - 0.06, -0.01)], [(0, 1, 2, 3)], m["glass"], root)
        if i == live:
            continue
        for h, (d0, d1) in enumerate(((p, (p + q) / 2 - 0.004), ((p + q) / 2 + 0.004, q))):   # two leaves
            manor.rings(L, d0, d1, 0.012, light - 0.03, [(0.0, -0.05), (0.0, 0.0), (0.012, 0.008), (0.07, 0.008), (0.08, -0.006), (0.085, -0.022)], m["brass"], "vleugel", root, cap=False)
            manor.slab(L, d0 + 0.08, d1 - 0.08, 0.1, 0.42, -0.03, -0.004, m["brass"], "schopplaat", root)
            kit.mesh("deurglas", [L(d0 + 0.08, 0.42, -0.02), L(d1 - 0.08, 0.42, -0.02), L(d1 - 0.08, light - 0.11, -0.02), L(d0 + 0.08, light - 0.11, -0.02)], [(0, 1, 2, 3)], m["glass"], root)
            c = d1 - 0.045 if h == 0 else d0 + 0.045
            manor.tube([L(c, 0.86, 0.0), L(c, 0.88, 0.055), L(c, 1.42, 0.055), L(c, 1.44, 0.0)], 0.013, m["gilt"], 10, "greep").parent = root
            crescent(root, L((d0 + d1) / 2, 1.5, -0.012), 0.15, m["frost"], 0.006)


# ── The whole of it ──────────────────────────────────────────────────────────────
def front(root, f, W, s0, rng):
    k = f["deco"]
    H, tw = k.get("height", 15.5), k.get("tower_w", 3.2)
    r = random.Random(f"{f.get('seed', 1)} paleis")
    mat = builders.material
    m = {
        "slab": mat({"manor": "tegels", "color": [0.016, 0.062, 0.062], "matt": 0.24}), "scales": mat({"manor": "faience", "scale": 0.92}), "scales2": mat({"manor": "faience", "scale": 1.36, "tint": [0.5, 0.52, 0.52]}),
        "black": mat({"color": [0.008, 0.009, 0.01], "color2": [0.014, 0.015, 0.016], "rough": 0.12, "noise": 0.4, "grime": 0.6, "streaks": 0.5, "silt": 0.6, "bevel": 0.0}),
        "bronze": mat({"color": [0.21, 0.125, 0.045], "color2": [0.1, 0.075, 0.04], "rough": 0.34, "metal": 0.95, "noise": 0.8, "noise_scale": 9.0, "grime": 0.9, "streaks": 0.8, "bevel": 0.0}),
        "gilt": mat({"color": [0.62, 0.4, 0.13], "rough": 0.26, "metal": 1.0, "noise": 0.5, "grime": 0.6, "bevel": 0.0}), "brass": mat({"color": [0.48, 0.31, 0.1], "rough": 0.28, "metal": 1.0, "noise": 0.5, "grime": 0.8, "silt": 0.7, "bevel": 0.0}),
        "copper": mat({"color": [0.09, 0.22, 0.17], "color2": [0.05, 0.1, 0.075], "rough": 0.55, "metal": 0.3, "noise": 0.8, "grime": 0.7, "streaks": 0.7, "bevel": 0.0}),
        "silver": mat({"color": [0.7, 0.74, 0.78], "rough": 0.18, "metal": 1.0, "noise": 0.3, "bevel": 0.0}), "enamel": mat({"color": [0.42, 0.45, 0.47], "rough": 0.25, "noise": 0.3, "grime": 0.6, "bevel": 0.0}),
        "dark": mat({"color": [0.012, 0.012, 0.012], "rough": 0.4, "bevel": 0.0}), "warm": builders.emissive("paleis_spleet", (1.0, 0.56, 0.2), 3.2), "lamp": builders.emissive("paleis_lantaarn", (1.0, 0.62, 0.26), 3.0),
        "bulb": builders.emissive("paleis_peer", AMBER, 14.0), "moon": builders.emissive("paleis_maan", SILVER, 8.0), "glassy": mat({"color": [0.2, 0.18, 0.15], "rough": 0.1, "bevel": 0.0}),
        "frost": mat({"color": [0.5, 0.54, 0.54], "rough": 0.6, "bevel": 0.0}), "glass": combino._glass("paleis_glas", (0.86, 0.9, 0.88), 0.1),
    }
    for i, u in enumerate((0.0, W - tw)):
        tower(root, u, H, tw, s0, m, r, (0, 1)[i])
    middle(root, W, H, tw, s0, m, k.get("glass", 2.2))
    marquee(root, W, tw, s0, m, r, k)
    side = k.get("blade", 1)
    blade(root, tw / 2 if side == 0 else W - tw / 2, s0, m, r, set(k.get("dead", ())), side)
    doors(root, f, tw, W - tw, s0, m, r)
    kit.mesh("achtergevel", [(0.0, 0.0, -0.41), (W, 0.0, -0.41), (W, H + 1.0, -0.41), (0.0, H + 1.0, -0.41), (0.0, H + 1.0, -9.0), (W, H + 1.0, -9.0)], [(3, 2, 5, 4)], m["dark"], root)
    return root
