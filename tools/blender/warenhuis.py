# damned_waters/tools/blender/warenhuis.py
# Purpose: department store de Zwerm on the Dam: two escalators with the floor above running down them, the perfume counter round its
# column with one mirror lamp left on, rails of soaked coats; and the guards' room behind the staff door: its wall of screens.
#   {"type": "watertrap", "pos": the foot, "size": [w, h, d], "steps": 27}      rises toward -x; h: up to the floor above
#   {"type": "parfumbar", "size": [w, 1.05, d], "bottles": how full 0..1, "seed"}      an island, open in the middle for its column
#   {"type": "spiegellamp"}   {"type": "flesjes", "size": [w, 0, d], "count", "seed"}   {"type": "kledingrek", "size": [w, 1.7, 0.5], "seed"}
#   {"type": "beeldschermen", "size": [w, h, d], "grid": [4, 2], "views": {"5": "a"}}      a guards' wall: which screen shows which picture
#
# ELI5: a shop the evening before the sales, with the tap left running upstairs.
import math
import random

import bpy
from mathutils import Vector, noise

import builders
import combino
import hero_props
import kit
import manor
import manor_mats
import metro
import street

at = lambda u, v, w: (u, v, w)
BRASS = {"color": [0.55, 0.37, 0.14], "color2": [0.32, 0.2, 0.08], "rough": 0.22, "metal": 1.0, "noise": 0.5, "grime": 0.5, "silt": 0.5, "bevel": 0.0}
WOOD = {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.36, 0.25], "gloss": 0.75, "bloom": 0.2, "scale": 0.9, "bevel": 0.003}
CHROME = {"color": [0.62, 0.63, 0.64], "rough": 0.16, "metal": 1.0, "noise": 0.4, "grime": 0.5, "silt": 0.4, "bevel": 0.0}
WARM = (1.0, 0.66, 0.36)
SCENTS = [(0.86, 0.52, 0.42), (0.85, 0.62, 0.24), (0.62, 0.72, 0.78), (0.5, 0.2, 0.3), (0.35, 0.55, 0.42), (0.82, 0.8, 0.74)]


def stroom(n, out, k):
    """Water going down stairs: clear where it slides, torn white where it drops."""
    nt = n.nt
    att = n.node("ShaderNodeAttribute", attribute_name="schuim")
    threads = n.noise(26.0, 5.0, stretch=(0.16, 1.0, 0.16), rough=0.62)
    foam = n.mul(n.ss(threads, 0.5, 0.66), att.outputs["Fac"])
    nrm = n.bump(n.add(n.mul(threads, 0.8), n.mul(n.noise(70.0, 3.0, stretch=(0.3, 1.0, 0.3)), 0.25)), 0.55, 0.012)
    fr = n.node("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.33
    gl, tr, df = n.node("ShaderNodeBsdfGlossy"), n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeBsdfDiffuse")
    gl.inputs["Roughness"].default_value = 0.04
    tr.inputs["Color"].default_value = (0.8, 0.86, 0.84, 1)
    df.inputs["Color"].default_value = (0.62, 0.68, 0.68, 1)
    for q in (fr, gl, df):
        nt.links.new(nrm, q.inputs["Normal"])
    a, b = n.node("ShaderNodeMixShader"), n.node("ShaderNodeMixShader")
    nt.links.new(foam, a.inputs[0])
    nt.links.new(tr.outputs[0], a.inputs[1])
    nt.links.new(df.outputs[0], a.inputs[2])
    nt.links.new(fr.outputs[0], b.inputs[0])
    nt.links.new(a.outputs[0], b.inputs[1])
    nt.links.new(gl.outputs[0], b.inputs[2])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return b


def scherm(n, out, k):
    """A tube screen: lines, a rolling bar, its corners falling off; "image" a picture on it, or snow."""
    v = n.uv()
    s = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(v, s.inputs[0])
    if k.get("image"):
        g = n.grey(n.image(k["image"], v, ext="EXTEND"))
        g = n.math("POWER", n.mul(g, k.get("gain", 2.2)), 0.8)
    else:
        g = n.mul(n.ss(n.noise(420.0, 0.0), 0.35, 0.75), 0.16)
    lines = n.add(0.72, n.mul(n.math("SINE", n.mul(s.outputs["Y"], 2 * math.pi * 120)), 0.28))
    roll = n.add(1.0, n.mul(n.ss(n.math("ABSOLUTE", n.sub(s.outputs["Y"], k.get("bar", 0.3))), 0.08, 0.0), 0.9))
    snow = n.add(0.86, n.mul(n.noise(300.0, 0.0), 0.28))
    g = n.mul(n.mul(n.mul(g, lines), roll), snow)
    e = n.node("ShaderNodeEmission")
    c = n.node("ShaderNodeCombineColor")
    for i, q in enumerate(k.get("tint", (0.66, 0.95, 1.0))):
        n.put(n.mul(g, q), c.inputs[i])
    n.nt.links.new(c.outputs[0], e.inputs["Color"])
    e.inputs["Strength"].default_value = k.get("strength", 2.0)
    n.nt.links.new(e.outputs[0], out.inputs["Surface"])
    return e


for q in (stroom, scherm):
    manor_mats.RECIPES[q.__name__] = q
    manor_mats.WEAR[q.__name__] = {"bevel": 0.0, "grime": 0.0, "silt": 0.0}


# ── The escalators, and what comes down them ─────────────────────────────────────
def watertrap(root, p, w, h, d):
    """Two escalators side by side, stopped, rising toward -x from the prop's spot through a hole in the ceiling; down each the
    floor above is emptying itself, step by step, and out over the marble at the foot."""
    r = random.Random(p.get("seed", 4))
    mat = builders.material
    steps = p.get("steps", 27)
    m = {"step": mat({"manor": "treden"}), "yellow": mat({"color": [0.5, 0.33, 0.03], "rough": 0.5, "noise": 0.4, "bevel": 0.0}), "steel": mat(dict(BRASS, rough=0.3)),
         "rubber": mat({"color": [0.012, 0.012, 0.012], "rough": 0.35, "noise": 0.3, "bevel": 0.0}), "led": builders.emissive("trap_led", (1.0, 0.8, 0.55), p.get("led", 5.0)), "glass": combino._glass("trap_glas", (0.82, 0.88, 0.85), 0.2)}
    e = builders.empty_at("trap", (0, 0, 0), 90)             # (metro.roltrap goes down toward -z: turned, that is toward +x here, its foot at the root)
    e.parent = root
    e.rotation_euler = (0, 0, math.radians(-90))
    keep, metro.STEPS = metro.STEPS, steps
    top, long_ = metro.RISE * steps, metro.RUN * steps
    try:
        for u in (-d / 4, d / 4):
            metro.roltrap(e, u, long_, top, m, r)
    finally:
        metro.STEPS = keep
    water = mat({"manor": "stroom"})
    for u0, k in ((-d / 4, 1.0), (d / 4, 0.8)):              # the water: a skin over the steps, falling off each
        prof, foam = [], []                                  # (along the stairs: how far, how high, how white)
        for i in range(steps):
            z, y = long_ - metro.RUN * i, top - metro.RISE * i
            for t in (0.0, 0.25, 0.5, 0.75, 0.93):
                prof.append((z - metro.RUN * t, y + 0.012 + 0.012 * (1 - t)))
                foam.append(0.95 * (1 - t) ** 1.6 + 0.1)
            for t in (0.0, 0.2, 0.45, 0.7, 0.9):             # over the edge: thrown clear of the riser
                prof.append((z - metro.RUN * (1.0 + 0.15 * math.sqrt(t) + 0.02), y + 0.01 - metro.RISE * t))
                foam.append(0.35 + 0.65 * t)
        cols, V = 34, []
        for j, (z, y) in enumerate(prof):
            for c in range(cols + 1):
                x = -0.49 + 0.98 * c / cols
                q = noise.noise((x * 9.0 + 7 * k, j * 0.11, 3.0 * k))
                V.append((u0 + x, y + 0.012 * q * k + 0.006 * noise.noise((x * 31, j * 0.5, 1.0)), z - 0.02 * q))
        F = [(j * (cols + 1) + c, j * (cols + 1) + c + 1, (j + 1) * (cols + 1) + c + 1, (j + 1) * (cols + 1) + c) for j in range(len(prof) - 1) for c in range(cols)
             if noise.noise(((c / cols) * 4.0, j * 0.02, 9.0 * k)) > -0.42 * k]
        ob = kit.mesh("stroom", V, F, water, e, smooth=True)
        a = ob.data.attributes.new("schuim", "FLOAT", "POINT")
        a.data.foreach_set("value", [foam[j] * (0.7 + 0.5 * noise.noise((c * 0.35, j * 0.05, 2.0))) for j in range(len(prof)) for c in range(cols + 1)])
        for i in range(260 if k == 1.0 else 170):            # and what it throws off
            j = r.randrange(len(prof))
            z, y = prof[j]
            s = r.uniform(0.002, 0.007)
            kit.lathe(e, "druppel", [(0.0, -s), (s, 0.0), (0.0, s * 1.3)], water, (u0 + r.uniform(-0.48, 0.48), y + abs(r.gauss(0, 0.05)), z - r.uniform(0, 0.1)), 6)
    # the balustrade between them and the solid skirt under them
    skirt = mat(dict(WOOD, tint=[0.2, 0.16, 0.13], gloss=0.5))
    for u in (-d / 2, d / 2):
        S = [(u, 0.0, -0.4), (u, 0.0, long_), (u, top - 0.3, long_ + 0.2), (u, 0.12, -0.1)]
        kit.mesh("borst", S, [(0, 1, 2, 3)], skirt, e)
        n = 9
        for i in range(n):                                   # panelled, each a little taller than the last
            a, b = 0.55 + (long_ - 0.9) * i / n, 0.55 + (long_ - 0.9) * (i + 1) / n - 0.12
            hi = (a - 0.1) * metro.RISE / metro.RUN - 0.36
            if hi > 0.35:
                s = 1 if u > 0 else -1
                f = (lambda q, v, o, u=u, s=s: (u + s * o, v, q)) if s < 0 else (lambda q, v, o, u=u, s=s, a=a, b=b: (u + s * o, v, a + b - q))
                manor.rings(f, a, b, 0.2, hi, [(0.0, 0.0), (0.0, 0.016), (0.014, 0.026), (0.03, 0.018), (0.045, 0.004), (0.09, 0.0), (0.12, 0.012)], skirt, "paneel", e)
    kit.mesh("rugzijde", [(-d / 2, -0.02, 0.0), (d / 2, -0.02, 0.0), (d / 2, top - 0.4, long_), (-d / 2, top - 0.4, long_)], [(3, 2, 1, 0)], skirt, e)
    # through the ceiling: the shaft it goes up ("shaft": x0, x1, z0, z1 from the foot), the landing at its head
    x0, x1, z0, z1 = p.get("shaft", (-10.6, -6.0, -2.2, 2.3))
    y0, y1 = p.get("ceiling", h - 0.05), top + 3.2
    lime = mat({"manor": "lime", "color": [0.4, 0.36, 0.28]})
    kit.mesh("schacht", [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], lime, root)
    kit.mesh("bordes", [(x0, top - 0.02, z0), (-long_ + 0.02, top - 0.02, z0), (-long_ + 0.02, top - 0.02, z1), (x0, top - 0.02, z1), (-long_ + 0.02, top - 0.4, z0), (-long_ + 0.02, top - 0.4, z1), (x0, top - 0.4, z0), (x0, top - 0.4, z1)],
             [(3, 2, 1, 0), (1, 2, 5, 4), (4, 5, 7, 6)], lime, root)


# ── Perfume ──────────────────────────────────────────────────────────────────────
def flesje(root, r, m, x, y, z, yaw=0.0, lie=False, big=1.0):
    """One bottle: a thick-walled shape of glass, what's left in it, a cap."""
    e = builders.empty_at("flesje", (0, 0, 0), 0)
    k = r.uniform(0.075, 0.125) * big
    e.parent, e.location = root, builders.g2b((x, y + (0.02 * big if lie else 0), z))
    e.rotation_euler = (math.radians(88) if lie else 0, 0, math.radians(yaw))
    i = r.randrange(len(SCENTS))
    glass, cap = m["glass"][i], r.choice(m["caps"])
    kind = r.randrange(4)
    if kind == 0:                                            # square, bevelled
        kit.soft(e, "fles", (0, k * 0.42, 0), (k * 0.72, k * 0.84, k * 0.36), glass, 0.006 * big, 3)
        kit.soft(e, "geur", (0, k * 0.34, 0), (k * 0.58, k * 0.56, k * 0.24), m["juice"][i], 0.004 * big, 2)
    elif kind == 1:                                          # a disc on its edge
        kit.lathe(e, "fles", [(0.0, 0.0), (k * 0.26, 0.0), (k * 0.46, k * 0.18), (k * 0.52, k * 0.4), (k * 0.44, k * 0.64), (k * 0.2, k * 0.8), (k * 0.1, k * 0.84), (0.0, k * 0.84)], glass, (0, 0, 0), 28)
        kit.lathe(e, "geur", [(0.0, k * 0.05), (k * 0.3, k * 0.1), (k * 0.43, k * 0.32), (k * 0.4, k * 0.5), (0.0, k * 0.5)], m["juice"][i], (0, 0, 0), 24)
    elif kind == 2:                                          # tall, waisted
        kit.lathe(e, "fles", [(0.0, 0.0), (k * 0.27, 0.0), (k * 0.3, k * 0.06), (k * 0.2, k * 0.42), (k * 0.29, k * 0.78), (k * 0.22, k * 0.92), (0.0, k * 0.94)], glass, (0, 0, 0), 24)
        kit.lathe(e, "geur", [(0.0, k * 0.04), (k * 0.24, k * 0.06), (k * 0.16, k * 0.42), (k * 0.2, k * 0.6), (0.0, k * 0.6)], m["juice"][i], (0, 0, 0), 20)
    else:                                                    # cut like a stone
        kit.lathe(e, "fles", [(0.0, 0.0), (k * 0.24, 0.0), (k * 0.46, k * 0.34), (k * 0.36, k * 0.76), (k * 0.12, k * 0.84), (0.0, k * 0.84)], glass, (0, 0, 0), 8, smooth=False)
        kit.lathe(e, "geur", [(0.0, k * 0.04), (k * 0.2, k * 0.05), (k * 0.39, k * 0.33), (k * 0.33, k * 0.52), (0.0, k * 0.52)], m["juice"][i], (0, 0, 0), 8, smooth=False)
    top = k * (0.84 if kind != 2 else 0.94)
    kit.lathe(e, "hals", [(k * 0.1, top - 0.002), (k * 0.1, top + k * 0.1), (0.0, top + k * 0.1)], m["caps"][0], (0, 0, 0), 14)
    if r.random() < 0.85:
        c = k * r.uniform(0.13, 0.2)
        kit.lathe(e, "dop", [(0.0, top + k * 0.04), (c, top + k * 0.04), (c, top + k * 0.32), (c * 0.86, top + k * 0.38), (0.0, top + k * 0.38)], cap, (0, 0, 0), 20)
    return e


def flacons():
    mat = builders.material
    return {"glass": [combino._glass("flacon_%d" % i, tuple(0.72 + 0.28 * v for v in c), 0.03) for i, c in enumerate(SCENTS)], "juice": [combino._glass("geur_%d" % i, tuple(v ** 1.6 for v in c), 0.0) for i, c in enumerate(SCENTS)],
            "caps": [mat(dict(BRASS, silt=0.0)), mat({"color": [0.012, 0.011, 0.012], "rough": 0.12, "noise": 0.2, "bevel": 0.0}), mat(dict(CHROME, silt=0.0))],
            "box": [mat({"color": c, "rough": 0.42, "noise": 0.25, "grime": 0.3, "silt": 0.4, "bevel": 0.001}) for c in ([0.36, 0.16, 0.15], [0.03, 0.03, 0.035], [0.42, 0.38, 0.3], [0.05, 0.1, 0.085])]}


def parfumbar(root, p, w, h, d):
    """An island of counters: walnut below, brass-framed glass cases on it with the stock inside on lit shelves, testers in ranks
    on top. Its middle is open (that's where the girl stood, and the column)."""
    r, m = random.Random(p.get("seed", 6)), flacons()
    mat = builders.material
    wood, brass, glass = mat(WOOD), mat(BRASS), combino._glass("bar_glas", (0.86, 0.9, 0.88), 0.18)
    marble = mat({"manor": "marble", "color": [0.4, 0.33, 0.3], "vein": [0.62, 0.55, 0.5], "veins": 0.6, "rough": 0.08, "local": True})
    lamp, D, foot = builders.emissive("bar_tl", (1.0, 0.86, 0.66), p.get("glow", 3.0)), 0.62, 0.5
    full = p.get("bottles", 0.7)
    for yaw, L, off in ((0, w, d / 2 - D / 2), (180, w, d / 2 - D / 2), (90, d - 2 * D, w / 2 - D / 2), (-90, d - 2 * D, w / 2 - D / 2)):
        s = builders.empty_at("zijde", (0, 0, 0), 0)
        t = math.radians(yaw)
        s.parent, s.location, s.rotation_euler = root, builders.g2b((off * math.sin(t), 0, off * math.cos(t))), (0, 0, t)
        dead = yaw in p.get("dark", ())
        F = lambda u, v, q: (u, v, D / 2 - 0.03 + q)
        kit.soft(s, "romp", (0, foot / 2, 0), (L, foot, D - 0.06), wood, 0.006, 2)
        n = max(2, round(L / 0.85))
        for i in range(n):
            a, b = -L / 2 + 0.05 + (L - 0.1) * i / n, -L / 2 + 0.05 + (L - 0.1) * (i + 1) / n
            manor.rings(F, a + 0.05, b - 0.05, 0.17, foot - 0.05, [(0.0, 0.0), (0.0, 0.014), (0.014, 0.024), (0.03, 0.016), (0.045, 0.004), (0.09, 0.0), (0.12, 0.01)], wood, "paneel", s)
        manor.run(F, -L / 2, L / 2, 0.0, [(-0.05, 0.0), (0.045, 0.0), (0.045, 0.1), (0.02, 0.13), (-0.05, 0.14)], brass, "schopplaat", s)
        ys = (foot, foot + 0.25, h - 0.03)
        kit.soft(s, "bodem", (0, foot + 0.008, 0), (L, 0.016, D), marble, 0.004, 2)
        kit.soft(s, "plank", (0, ys[1], 0.02), (L - 0.06, 0.008, D - 0.16), glass, 0.001, 1)
        kit.soft(s, "blad", (0, h - 0.008, 0), (L + (0.02 if yaw in (0, 180) else 0), 0.016, D + 0.02), glass, 0.004, 2)
        kit.mesh("ruit", [F(-L / 2 + 0.01, foot + 0.016, 0.02), F(L / 2 - 0.01, foot + 0.016, 0.02), F(L / 2 - 0.01, h - 0.016, 0.02), F(-L / 2 + 0.01, h - 0.016, 0.02)], [(0, 1, 2, 3)], glass, s)
        kit.mesh("spiegelrug", [(-L / 2, foot + 0.016, -D / 2 + 0.03), (L / 2, foot + 0.016, -D / 2 + 0.03), (L / 2, h - 0.016, -D / 2 + 0.03), (-L / 2, h - 0.016, -D / 2 + 0.03)], [(0, 1, 2, 3)], mat({"color": [0.42, 0.4, 0.37], "rough": 0.06, "metal": 1.0, "noise": 0.3, "bevel": 0.0}), s)
        for i in range(n + 1):
            u = -L / 2 + 0.012 + (L - 0.024) * i / n
            kit.soft(s, "stijl", (u, (foot + h) / 2, D / 2 - 0.008), (0.018, h - foot, 0.018), brass, 0.003, 2)
        for y in (foot + 0.02, h - 0.012):
            kit.soft(s, "roe", (0, y, D / 2 - 0.004), (L, 0.02, 0.02), brass, 0.003, 2)
        if not dead:
            kit.soft(s, "tl", (0, h - 0.028, D / 2 - 0.05), (L - 0.1, 0.012, 0.018), lamp, 0.002, 1)
            street.area_light(s, (0, h - 0.04, 0.16), L - 0.1, 0.05, p.get("power", 9.0) * L, (1.0, 0.84, 0.62), "vitrinelicht").rotation_euler = (0, 0, 0)
        for y, share in ((foot + 0.016, full), (ys[1] + 0.004, full * 0.85)):
            u = -L / 2 + 0.09
            while u < L / 2 - 0.08:
                if r.random() < share:
                    z = r.uniform(-0.06, 0.16)
                    if r.random() < 0.3:
                        q = r.uniform(0.09, 0.13)
                        kit.soft(s, "doos", (u, y + q / 2, z - 0.08), (q * 0.62, q, q * 0.4), r.choice(m["box"]), 0.002, 1)
                    flesje(s, r, m, u, y, z, r.uniform(-20, 20), lie=r.random() < 0.12)
                u += r.uniform(0.1, 0.17)
        u = -L / 2 + 0.2                                     # testers on top, in little ranks on trays; one swept over
        while u < L / 2 - 0.35:
            if r.random() < 0.72 * full + 0.1:
                kit.soft(s, "plateau", (u + 0.1, h + 0.006, 0.02), (0.3, 0.012, 0.2), brass, 0.004, 2)
                for i in range(3):
                    for j in range(2):
                        if r.random() < 0.8:
                            flesje(s, r, m, u + 0.01 + i * 0.09, h + 0.012, -0.03 + j * 0.09, r.uniform(-15, 15), lie=r.random() < 0.1, big=1.1)
            u += r.uniform(0.42, 0.7)


def spiegellamp(root, p, w, h, d):
    """A make-up mirror on a brass foot with a ring of small bulbs round it: the one lamp somebody left on."""
    brass = builders.material(dict(BRASS, silt=0.0))
    kit.lathe(root, "voet", [(0.0, 0.0), (0.11, 0.0), (0.115, 0.01), (0.1, 0.02), (0.02, 0.035), (0.013, 0.06), (0.013, 0.15), (0.022, 0.165), (0.0, 0.18)], brass, (0, 0, 0), 36)
    R, c = 0.17, 0.36
    ring = [(R * math.cos(q), c + R * math.sin(q), 0.0) for q in (2 * math.pi * i / 48 for i in range(49))]
    manor.tube(ring, 0.019, brass, 12, "rand").parent = root
    kit.mesh("spiegel", [(0, c, 0.006)] + [(x * 0.95, c + (y - c) * 0.95, 0.006) for x, y, _ in ring[:-1]], [(0, 1 + i, 1 + (i + 1) % 48) for i in range(48)], builders.material({"color": [0.75, 0.76, 0.76], "rough": 0.02, "metal": 1.0, "bevel": 0.0}), root)
    kit.mesh("rug", [(0, c, -0.012)] + [(x * 0.97, c + (y - c) * 0.97, -0.012) for x, y, _ in ring[:-1]], [(0, 1 + (i + 1) % 48, 1 + i) for i in range(48)], brass, root)
    hot = builders.emissive("spiegelpeer", WARM, p.get("strength", 16.0))
    for i in range(12):
        q = 2 * math.pi * i / 12
        kit.lathe(root, "peertje", [(0.0, -0.015), (0.011, -0.01), (0.0145, 0.0), (0.011, 0.01), (0.0, 0.0145)], hot, (R * math.cos(q), c + R * math.sin(q), 0.028), 14).visible_shadow = False


def flesjes(root, p, w, h, d):
    """Bottles where they rolled to, and the glass of those that broke."""
    r, m = random.Random(p.get("seed", 2)), flacons()
    for _ in range(p.get("count", 12)):
        flesje(root, r, m, r.uniform(-w / 2, w / 2), 0.012, r.uniform(-d / 2, d / 2), r.uniform(0, 360), lie=r.random() < 0.8, big=1.15)
    V = []
    for _ in range(p.get("shards", 60)):
        x, z, s, q = r.gauss(0, w / 5), r.gauss(0, d / 5), r.uniform(0.006, 0.03), r.uniform(0, 6.28)
        V += [(x + s * math.cos(q + t), 0.014 + r.uniform(0, 0.012), z + s * math.sin(q + t)) for t in (0, 2.0, 3.6)]
    kit.mesh("scherven", V, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(V) // 3)], m["glass"][5], root)


def kledingrek(root, p, w, h, d):
    """A chrome rail on castors, its coats on their hangers, dark to where the water stood, one or two half off."""
    r = random.Random(p.get("seed", 3))
    chrome, rubber = builders.material(CHROME), builders.material({"color": [0.02, 0.02, 0.02], "rough": 0.6, "bevel": 0.0})
    top = h - 0.02
    manor.tube([(-w / 2, 0.12, 0), (-w / 2, top - 0.06, 0), (-w / 2 + 0.06, top, 0), (w / 2 - 0.06, top, 0), (w / 2, top - 0.06, 0), (w / 2, 0.12, 0)], 0.0155, chrome, 12, "stang").parent = root
    for s in (-1, 1):
        manor.tube([(s * w / 2, 0.12, -d / 2), (s * w / 2, 0.12, d / 2)], 0.0155, chrome, 10, "poot").parent = root
        for z in (-d / 2, d / 2):
            kit.lathe(root, "wiel", [(0.0, 0.0), (0.03, 0.0), (0.04, 0.02), (0.04, 0.06), (0.03, 0.08), (0.0, 0.08)], rubber, (s * w / 2, 0.02, z), 14)
    manor.tube([(-w / 2, 0.12, 0), (w / 2, 0.12, 0)], 0.012, chrome, 10, "ligger").parent = root
    u = -w / 2 + 0.12
    kinds = p.get("kinds", ["hang_1", "hang_2", "hang_5", "hang_6", "hang_8", "hang_9", "hang_12", "hang_13"])
    while u < w / 2 - 0.1:
        if r.random() < 0.88:
            k = r.choice(kinds)
            hang = hero_props.library(k)
            tall = max(v[2] for v in hang.bound_box)
            hero_props.place(root, k, at=(u, top + 0.03 - tall, 0), yaw=90 * (p.get("face", 1)) + r.gauss(0, 7), roll=r.gauss(0, 1.5))
        u += r.uniform(0.09, 0.17)


# ── The guards' wall ─────────────────────────────────────────────────────────────
def beeldschermen(root, p, w, h, d):
    """Tube monitors in a steel rack, two or more rows; most of them snow or nothing, one or two with a picture still on."""
    r = random.Random(p.get("seed", 8))
    cols, rows = p.get("grid", (4, 2))
    steel = builders.material({"color": [0.045, 0.048, 0.05], "rough": 0.5, "metal": 0.6, "noise": 0.5, "grime": 0.7, "silt": 0.6, "bevel": 0.002})
    y0, cw, ch = p.get("from", 0.95), w / cols, (h - p.get("from", 0.95)) / rows
    for i in range(cols + 1):
        for z in (-d / 2, d / 2 - 0.05):
            kit.soft(root, "staander", (-w / 2 + i * cw, h / 2, z), (0.035, h, 0.035), steel, 0.004, 2)
    for j in range(rows + 1):
        kit.soft(root, "legger", (0, y0 + j * ch - 0.012, -0.02), (w + 0.03, 0.024, d - 0.02), steel, 0.003, 2)
    src = hero_props.library("cctv_monitor")
    for k in range(cols * rows):
        i, j = k % cols, rows - 1 - k // cols
        x, y = -w / 2 + (i + 0.5) * cw, y0 + j * ch
        yaw = r.gauss(0, 2.5)
        s = min(1.0, (ch - 0.06) / 0.4)
        e = builders.empty_at("scherm", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((x, y, -0.01)), (0, 0, math.radians(yaw))
        hero_props.place(e, "cctv_monitor", yaw=p.get("turn", -90), scale=s)
        view = p.get("views", {}).get(str(k))
        if view is None and k in p.get("dead", ()):
            continue
        key = {"manor": "scherm", "bar": round(r.random(), 2), "strength": p.get("strength", 2.4) * (1.0 if view else 0.5)}
        if view:
            key["image"] = str(builders.__file__).rsplit("/tools/", 1)[0] + "/" + view
        a, b, c0, c1, z = p.get("glass", (-0.17, 0.17, 0.112, 0.362, 0.25))
        n, V = 10, []                                        # the tube's own belly
        for q in range(n + 1):
            for t in range(n + 1):
                uu, vv = q / n * 2 - 1, t / n * 2 - 1
                V.append(((a + (b - a) * q / n) * s, (c0 + (c1 - c0) * t / n) * s, (z - 0.008 * (uu * uu + vv * vv)) * s))
        ob = kit.mesh("beeld", V, [(q * (n + 1) + t, (q + 1) * (n + 1) + t, (q + 1) * (n + 1) + t + 1, q * (n + 1) + t + 1) for q in range(n) for t in range(n)], builders.material(key), e, smooth=True)
        uv = ob.data.uv_layers[0].data
        for f in ob.data.polygons:
            for l, v in zip(f.loop_indices, f.vertices):
                uv[l].uv = ((v // (n + 1)) / n, (v % (n + 1)) / n)


kit.PROPS.update({"watertrap": watertrap, "parfumbar": parfumbar, "spiegellamp": spiegellamp, "flesjes": flesjes, "kledingrek": kledingrek, "beeldschermen": beeldschermen})
