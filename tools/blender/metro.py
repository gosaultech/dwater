# damned_waters/tools/blender/metro.py
# Purpose: the metro station under the Rokin, brim-full: its mouth in the middle of the street, two escalators going down
# into lit water with the glass cases between them (the real station shows what was dug from the river's bed there: keys, pipes,
# coins, bones); the umbrellas and shoes that came up; the wall where people looked for each other; the army's concrete and wire.
#   {"type": "metromond", "pos", "size": [6.4, 3.3, 13.0], "name": "ROKIN", "seed", "who": true}   its open side is local +z; it brings its own water
#      "gate": {"high": 1.3, "brim": 1.2, "crowd": [{"who", "pose", "at": [x, z], "yaw", "high"}, ..]}   its glass flood wall shut across the open side,
#      the station's water standing "brim" over the street behind it, and whoever came up to it (drenkeling.py)
#   {"type": "paraplus", "size": [w, 0, d], "count": 14, "seed", "red": 1}     {"type": "schoenen", "size", "count", "seed"}
#   {"type": "vermistwand", "size": [9.6, 2.3, 0.12], "count": 170, "seed"}    (painted by tools/art/vermist.py)
#   {"type": "hulppost", "size": [1.9, 0.9, 0.8], "litter": [x, z]}            {"type": "ballon", "high": 1.6}   (tied at its pos)
#   {"type": "jerseyblok", "size": [3.0, 0.85, 0.6], "text"}                    {"type": "prikkeldraad", "size": [4.0, 0.9, 0.9], "seed"}
#
# ELI5: a flooded stairwell with the lights left on. Everything the water ever took, in a glass case; and now it has the case.
import math
import random

import bpy
from mathutils import Matrix, Vector, noise

import builders
import combino
import hero_props
import kit
import manor
import manor_mats
import street
from manor_mats import ART

at = lambda u, v, w: (u, v, w)
RISE, RUN, STEPS = 0.2, 0.346, 30           # a step of the escalator; thirty of them take you down six metres


# ── What it's made of ────────────────────────────────────────────────────────────
def helderwater(n, out, k):
    """Water you can see down into: a rippled skin, green deepening with every metre, a little light hanging in it."""
    rip = n.add(n.noise(2.2, 5.0, rough=0.6), n.mul(n.noise(24.0, 2.0), 0.16))
    b = n.shader(out, (1.0, 1.0, 1.0), 0.0, n.bump(rip, k.get("ripple", 0.16), 0.03))
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Transmission Weight"].default_value = 1.0
    v = n.node("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (0.02, 0.05, 0.04, 1)
    v.inputs["Absorption Color"].default_value = (0.16, 0.62, 0.5, 1)
    v.inputs["Density"].default_value = k.get("murk", 0.2)
    v.inputs["Emission Strength"].default_value = k.get("glow", 0.012)
    v.inputs["Emission Color"].default_value = (0.12, 0.62, 0.42, 1)
    n.nt.links.new(v.outputs[0], out.inputs["Volume"])
    return b


def lichtwater(n, out, k):
    """The station's water with the station's lamps under it: it glows, brighter the deeper you look, silt hanging in it in veils.
    Lamps shine through its skin (a shadow ray goes straight on), so whoever is in it throws a shadow on the street."""
    rip = n.add(n.noise(2.4, 5.0, rough=0.6), n.mul(n.noise(19.0, 2.0), 0.14))
    b = n.shader(out, (1.0, 1.0, 1.0), 0.0, n.bump(rip, k.get("ripple", 0.1), 0.03))
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Transmission Weight"].default_value = 1.0
    lp, tr, mx = n.node("ShaderNodeLightPath"), n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (0.8, 1.0, 0.93, 1)
    n.nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
    n.nt.links.new(b.outputs[0], mx.inputs[1])
    n.nt.links.new(tr.outputs[0], mx.inputs[2])
    n.nt.links.new(mx.outputs[0], out.inputs["Surface"])
    em, ab, both = n.node("ShaderNodeEmission"), n.node("ShaderNodeVolumeAbsorption"), n.node("ShaderNodeAddShader")
    veil = n.ss(n.add(n.noise(0.9, 4.0, stretch=(1, 1, 0.6), rough=0.62), n.mul(n.noise(3.1, 3.0, stretch=(1, 1, 0.35)), 0.25)), 0.42, 0.78)
    deep = n.add(0.28, n.mul(n.ss(n.z, 1.25, -1.6), 1.7))
    deep = n.mul(deep, n.sub(1.0, n.mul(n.ss(n.z, -0.9, -3.2), 0.9)))      # (from above you look six metres down: if all of it shone you'd see a white sheet, not the stairs)
    if k.get("core"):                                       # (its lamps are somewhere: it burns there, and thins out to the glass)
        far, tc = n.node("ShaderNodeVectorMath", operation="DISTANCE"), n.node("ShaderNodeTexCoord")
        n.nt.links.new(tc.outputs["Object"], far.inputs[0])
        far.inputs[1].default_value = k["core"]
        q = n.math("DIVIDE", far.outputs["Value"], k.get("wide", 2.3))
        deep = n.mul(deep, n.add(0.2, n.math("DIVIDE", 1.9, n.add(1.0, n.mul(q, q)))))
    n.put(n.mix(k.get("color", (0.16, 0.86, 0.56)), (0.5, 1.0, 0.82), n.mul(deep, 0.35)), em.inputs["Color"])
    n.put(n.mul(n.mul(n.add(0.14, n.mul(veil, 1.45)), deep), k.get("glow", 0.2)), em.inputs["Strength"])
    ab.inputs["Color"].default_value, ab.inputs["Density"].default_value = (0.3, 0.86, 0.7, 1), k.get("murk", 0.14)
    n.nt.links.new(em.outputs[0], both.inputs[0])
    n.nt.links.new(ab.outputs[0], both.inputs[1])
    n.nt.links.new(both.outputs[0], out.inputs["Volume"])
    return b


def beslagen(n, out, k):
    """What hands leave on wet glass: a smear you see through, paler where it's thick."""
    d, tl, ad = n.node("ShaderNodeBsdfDiffuse"), n.node("ShaderNodeBsdfTranslucent"), n.node("ShaderNodeAddShader")
    for q in (d, tl):
        q.inputs["Color"].default_value = (*k.get("color", (0.34, 0.37, 0.34)), 1)
    n.nt.links.new(d.outputs[0], ad.inputs[0])
    n.nt.links.new(tl.outputs[0], ad.inputs[1])
    tr, mx = n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeMixShader")
    n.put(n.mul(n.ss(n.add(n.mul(n.noise(60.0, 4.0, stretch=(1, 1, 0.3)), 0.6), n.mul(n.noise(9.0, 3.0), 0.4)), 0.34, 0.66), k.get("thick", 0.5)), mx.inputs[0])
    n.nt.links.new(tr.outputs[0], mx.inputs[1])
    n.nt.links.new(ad.outputs[0], mx.inputs[2])
    n.nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return mx


def aanslag(n, out, k):
    """What settles on a pane of standing water, thick at the height "full" and gone at "none": breath and drops over the waterline,
    silt along the foot. You see through it less and less."""
    d, tl, ad = n.node("ShaderNodeBsdfDiffuse"), n.node("ShaderNodeBsdfTranslucent"), n.node("ShaderNodeAddShader")
    for q in (d, tl):
        q.inputs["Color"].default_value = (*k["color"], 1)
    n.nt.links.new(d.outputs[0], ad.inputs[0])
    n.nt.links.new(tl.outputs[0], ad.inputs[1])
    tr, mx = n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeMixShader")
    runs = n.add(n.mul(n.noise(16.0, 5.0, stretch=(1, 1, 0.12), rough=0.6), 0.55), n.mul(n.noise(5.0, 6.0), 0.45))
    up = n.ss(n.add(n.z, n.mul(n.sub(runs, 0.5), k.get("ragged", 0.2))), k["none"], k["full"])
    n.put(n.mul(n.mul(up, n.add(0.35, n.mul(n.ss(runs, 0.38, 0.62), 0.65))), k.get("thick", 0.6)), mx.inputs[0])
    n.nt.links.new(tr.outputs[0], mx.inputs[1])
    n.nt.links.new(ad.outputs[0], mx.inputs[2])
    n.nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return mx


def streep(n, out, k):
    """Hazard tape on a flood gate's posts: red and white on the slant, scuffed."""
    tc, sep = n.node("ShaderNodeTexCoord"), n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["Object"], sep.inputs[0])
    w = n.math("FRACT", n.mul(n.add(n.add(sep.outputs["X"], sep.outputs["Y"]), sep.outputs["Z"]), 1 / k.get("wide", 0.2)))
    c = n.mix((0.5, 0.49, 0.46), (0.42, 0.018, 0.014), n.math("GREATER_THAN", w, 0.5))
    c = n.mix(c, (0.09, 0.085, 0.08), n.mul(n.ss(n.noise(26.0, 7.0), 0.5, 0.62), 0.75))
    return n.shader(out, c, 0.42)


def treden(n, out, k):
    """An escalator's step: ribbed aluminium, black in the grooves, worn bright on the ribs."""
    sep = n.node("ShaderNodeSeparateXYZ")
    tc = n.node("ShaderNodeTexCoord")
    n.nt.links.new(tc.outputs["Object"], sep.inputs[0])
    w = n.math("SINE", n.mul(sep.outputs["X"], 2 * math.pi / 0.0095))
    rib = n.ss(w, -0.35, 0.25)
    col = n.mix((0.012, 0.012, 0.012), n.mix((0.2, 0.205, 0.21), (0.42, 0.43, 0.44), n.noise(5.0, 5.0)), rib)
    return n.shader(out, col, n.sub(0.62, n.mul(rib, 0.28)), n.bump(rib, 0.8, 0.004), metal=0.8)


def vermist(n, out, k):
    """Paper in the rain: the atlas, darker where it's wet through."""
    col = n.image(ART / "vermist.png", n.uv())
    back = n.node("ShaderNodeNewGeometry")                  # (a sheet folded over shows its blank side)
    col = n.mix(col, (0.42, 0.4, 0.34), back.outputs["Backfacing"])
    wet = n.ss(n.noise(2.2, 5.0, stretch=(1, 1, 0.4)), 0.42, 0.62)
    col = n.mix(col, (0.66, 0.63, 0.57), wet, "MULTIPLY")
    return n.shader(out, col, n.sub(0.82, n.mul(wet, 0.45)), n.bump(n.noise(40.0, 4.0), 0.25, 0.002))


def beton(n, out, k):
    """Cast concrete, streaked, its corners knocked off to paler stone."""
    c = n.mix((0.17, 0.165, 0.155), (0.29, 0.285, 0.27), n.noise(3.2, 8.0, rough=0.62))
    pore = n.ss(n.noise(70.0, 2.0), 0.66, 0.72)
    runs = n.ss(n.noise(14.0, 5.0, stretch=(1, 1, 0.06)), 0.5, 0.66)
    c = n.mix(c, (0.06, 0.055, 0.048), n.add(n.mul(pore, 0.7), n.mul(runs, 0.45)))
    c = n.mix(c, (0.42, 0.41, 0.38), n.mul(n.edges(0.02), 0.5))
    return n.shader(out, c, 0.72, n.bump(n.sub(n.noise(26.0, 7.0), n.mul(pore, 0.8)), 0.4, 0.004))


for q in (helderwater, lichtwater, beslagen, aanslag, streep, treden, vermist, beton):
    manor_mats.RECIPES[q.__name__] = q
    manor_mats.WEAR[q.__name__] = {"bevel": 0.0, "grime": 0.0 if q is not beton else 0.4, "silt": 0.0 if q is not beton else 0.6}


# ── The finds ────────────────────────────────────────────────────────────────────
class Heap:
    """Many small turned or flat things in one mesh a material: cheaper than an object each."""

    def __init__(self):
        self.V, self.F = [], []

    def lathe(self, prof, M, n=10):
        k, m = len(self.V), len(prof)
        self.V += [tuple(M @ Vector((q * math.cos(2 * math.pi * i / n), y, q * math.sin(2 * math.pi * i / n)))) for i in range(n) for q, y in prof]
        self.F += [(k + i * m + j, k + i * m + j + 1, k + (i + 1) % n * m + j + 1, k + (i + 1) % n * m + j) for i in range(n) for j in range(m - 1)]

    def plate(self, pts, t, M):
        k, m = len(self.V), len(pts)
        self.V += [tuple(M @ Vector((x, y, z))) for y in (0.0, t) for x, z in pts]
        self.F += [tuple(range(k + m, k + 2 * m)), tuple(range(k + m - 1, k - 1, -1))] + [(k + i, k + (i + 1) % m, k + m + (i + 1) % m, k + m + i) for i in range(m)]

    def build(self, root, name, m):
        if self.V:
            manor.fab(name, self.V, self.F, m, root, 40)


def finds(root, L, half, ln, r):
    """What the river kept, set out in rows on the sloping shelf L(u across, up, s along)."""
    iron, brass, clay, delft, bone, glass = (Heap() for _ in range(6))
    s = 0.25
    while s < ln - 0.2:
        x, tall, big = -half + 0.1, r.uniform(0.15, 0.27), 1.75
        while x < half - 0.06:
            what, a = r.random(), r.uniform(0, 6.28)
            M = Matrix.Translation(L(x, 0.014, s)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Scale(big, 4)
            flat = M @ Matrix.Rotation(math.radians(90), 4, "X")
            wide = 0.07
            if what < 0.2:                                   # a key
                c = r.uniform(0.6, 1.5)
                (iron if r.random() < 0.7 else brass).lathe([(0.0, -0.045 * c), (0.004 * c, -0.045 * c), (0.004 * c, 0.035 * c), (0.0, 0.035 * c)], flat, 6)
                o = [(0.018 * c * math.cos(q * math.pi / 5), 0.05 * c + 0.018 * c * math.sin(q * math.pi / 5)) for q in range(10)]
                iron.plate(o, 0.005, M)
                iron.plate([(0.004 * c, -0.044 * c), (0.022 * c, -0.044 * c), (0.022 * c, -0.026 * c), (0.004 * c, -0.026 * c)], 0.005, M)
            elif what < 0.42:                                # coins, buttons, tokens
                for _ in range(r.randint(1, 4)):
                    q = r.uniform(0.008, 0.017)
                    (brass if r.random() < 0.6 else iron).lathe([(0.0, 0.0), (q, 0.0), (q, 0.003), (0.0, 0.003)], M @ Matrix.Translation((r.uniform(-0.03, 0.03), 0, r.uniform(-0.03, 0.03))), 14)
            elif what < 0.6:                                 # a clay pipe
                bone.lathe([(0.0, -0.09), (0.0035, -0.09), (0.0045, 0.07), (0.0, 0.07)], flat, 6)
                bone.lathe([(0.004, 0.0), (0.011, 0.01), (0.012, 0.03), (0.009, 0.036)], M @ Matrix.Translation((0, 0, 0.074)), 8)
                wide = 0.1
            elif what < 0.82:                                # a shard, blue on white or red earthenware
                n, q = r.randint(4, 6), r.uniform(0.02, 0.06)
                pts = [(q * r.uniform(0.6, 1.1) * math.cos(2 * math.pi * i / n), q * r.uniform(0.6, 1.1) * math.sin(2 * math.pi * i / n)) for i in range(n)]
                (delft if r.random() < 0.55 else clay).plate(pts, 0.005, M @ Matrix.Rotation(r.uniform(-0.15, 0.15), 4, "Z"))
                wide = q * 2 + 0.03
            elif what < 0.93:                                # a small bottle or a jug, standing
                c = r.uniform(0.6, 1.2)
                (glass if r.random() < 0.6 else clay).lathe([(0.0, 0.0), (0.028 * c, 0.0), (0.034 * c, 0.02 * c), (0.034 * c, 0.07 * c), (0.012 * c, 0.095 * c), (0.011 * c, 0.125 * c), (0.015 * c, 0.13 * c)], M, 14)
            else:                                            # a bone, a skate's runner
                c = r.uniform(0.8, 1.6)
                bone.lathe([(0.0, -0.07 * c), (0.013 * c, -0.065 * c), (0.007 * c, -0.045 * c), (0.006 * c, 0.045 * c), (0.012 * c, 0.065 * c), (0.0, 0.07 * c)], flat, 8)
                wide = 0.11
            x += (wide + r.uniform(0.01, 0.03)) * big
        s += tall
    mat = builders.material
    iron.build(root, "ijzer", mat({"color": [0.13, 0.075, 0.045], "rough": 0.7, "metal": 0.4, "noise": 0.8, "bevel": 0.0}))
    brass.build(root, "koper", mat({"color": [0.48, 0.32, 0.11], "rough": 0.35, "metal": 1.0, "noise": 0.7, "bevel": 0.0}))
    clay.build(root, "aardewerk", mat({"color": [0.42, 0.17, 0.075], "rough": 0.4, "noise": 0.5, "bevel": 0.0}))
    delft.build(root, "scherf", mat({"manor": "delft"}))
    bone.build(root, "pijpaarde", mat({"color": [0.78, 0.73, 0.62], "rough": 0.5, "noise": 0.5, "bevel": 0.0}))
    glass.build(root, "flesje", mat({"color": [0.05, 0.12, 0.06], "rough": 0.1, "noise": 0.3, "bevel": 0.0}))


# ── The mouth ────────────────────────────────────────────────────────────────────
def roltrap(root, x, zt, y0, m, r):
    """One escalator going down toward -z from (zt, y0): its steps, its steel, its glass, a line of light under each rail."""
    half, zb, yb = 0.5, zt - RUN * STEPS, y0 - RISE * STEPS
    V, F = [], []
    for i in range(STEPS):
        a, b, y, k = zt - RUN * i, zt - RUN * (i + 1), y0 - RISE * i, len(V)
        V += [(x - half, y, a), (x + half, y, a), (x + half, y, b), (x - half, y, b), (x + half, y - RISE, b), (x - half, y - RISE, b)]
        F += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4, k + 5)]
    kit.mesh("treden", V, F, m["step"], root)
    kit.mesh("rand", [(x + sx * half, y0 - RISE * i + 0.003, zt - RUN * (i + 1) + dz) for i in range(STEPS) for sx, dz in ((-1, 0.0), (1, 0.0), (1, 0.035), (-1, 0.035))], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(STEPS)], m["yellow"], root)
    line = lambda up, more=0.0: [(zt + 1.0 + more, y0 + up), (zt + 0.2, y0 + up), (zt - 0.25, y0 + up - 0.06), (zb + 0.35, yb + up + 0.1), (zb - 0.2, yb + up), (zb - 1.0 - more, yb + up)]
    for s in (-1, 1):
        u = x + s * (half + 0.09)
        lo, hi = line(0.1), line(0.9)
        kit.mesh("wang", [(u + d, q[1] + e, q[0]) for q in lo for d, e in ((-0.07 * s, -0.28), (-0.07 * s, 0.0), (0.09 * s, 0.0), (0.09 * s, -0.28))], [(4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4) for i in range(5) for j in range(3)], m["steel"], root)
        kit.mesh("glas", [(u, q[1], q[0]) for a, b in zip(lo, hi) for q in (a, b)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(5)], m["glass"], root)
        path = [(u, y, z) for z, y in line(0.95)]
        arc = lambda z, y, sg: [(u, y - 0.29 + 0.29 * math.cos(q), z + sg * 0.29 * math.sin(q)) for q in [math.pi * i / 8 for i in range(1, 9)]]
        rail = list(reversed(arc(zt + 1.0, y0 + 0.95, 1))) + path + arc(zb - 1.0, yb + 0.95, -1)
        manor.tube(rail, 0.034, m["rubber"], 10, "leuning").parent = root
        manor.tube([(u - s * 0.012, y - 0.05, z) for _, y, z in path], 0.009, m["led"], 6, "lichtlijn").parent = root
    return zb, yb


def metromond(root, p, w, h, d):
    r = random.Random(p.get("seed", 5))
    mat = builders.material
    m = {"step": mat({"manor": "treden"}), "yellow": mat({"color": [0.6, 0.4, 0.02], "rough": 0.5, "noise": 0.4, "bevel": 0.0}), "steel": mat({"color": [0.42, 0.43, 0.44], "rough": 0.28, "metal": 0.95, "noise": 0.4, "grime": 0.6, "bevel": 0.0}),
         "rubber": mat({"color": [0.012, 0.012, 0.012], "rough": 0.35, "noise": 0.3, "bevel": 0.0}), "led": builders.emissive("roltrap_led", (0.75, 1.0, 0.92), p.get("led", 16.0)),
         "glass": combino._glass("metro_glas", (0.8, 0.9, 0.87), 0.2), "wall": mat({"manor": "tegels", "size": [0.9, 0.45], "color": [0.34, 0.37, 0.35]}), "stone": mat({"color": [0.12, 0.12, 0.122], "color2": [0.2, 0.2, 0.2], "rough": 0.4, "noise": 0.9, "noise_scale": 80.0, "grime": 0.7, "silt": 0.6, "bevel": 0.004}),
         "floor": mat({"color": [0.1, 0.102, 0.105], "rough": 0.5, "noise": 0.6, "bevel": 0.0}), "lamp": builders.emissive("metro_balk", (0.78, 1.0, 0.94), p.get("lamps", 11.0))}
    X, Z, zt, y0, deep = w / 2, d / 2, d / 2 - 1.5, 0.0, -RISE * STEPS
    zb = zt - RUN * STEPS
    back, roof = zb - 9.0, deep + 3.0                        # the hall it goes down to, its ceiling
    # the pit: its two sides, the end wall over the hall's mouth, floor and ceiling
    V = [(-X, 0, Z), (-X, 0, -Z), (-X, roof, -Z), (-X, roof, back), (-X, deep, back), (-X, deep, Z)]
    for s in (1, -1):
        kit.mesh("putwand", [(s * -x, y, z) for x, y, z in V], [(0, 1, 2, 3, 4, 5) if s > 0 else (5, 4, 3, 2, 1, 0)], m["wall"], root)
    kit.mesh("kopwand", [(-X, roof, -Z), (X, roof, -Z), (X, 0, -Z), (-X, 0, -Z), (-X, deep, back), (X, deep, back), (X, roof, back), (-X, roof, back)], [(0, 1, 2, 3), (4, 5, 6, 7)], m["wall"], root)
    kit.mesh("halvloer", [(-X, deep, Z), (X, deep, Z), (X, deep, back), (-X, deep, back)], [(0, 1, 2, 3)], m["floor"], root)
    kit.mesh("halplafond", [(-X, roof, -Z), (X, roof, -Z), (X, roof, back), (-X, roof, back)], [(3, 2, 1, 0)], m["floor"], root)
    kit.mesh("bordes", [(-X, 0.0, Z), (X, 0.0, Z), (X, 0.0, zt), (-X, 0.0, zt), (X, -0.5, zt), (-X, -0.5, zt)], [(0, 1, 2, 3), (3, 2, 4, 5)], m["stone"], root)
    for x in (-X + 0.62 + 0.1, X - 0.62 - 0.1):
        roltrap(root, x, zt, y0 - 0.002, m, r)
    # the finds between them: a sloping glass case as long as the stairs, its shelf lit
    half, slope = X - 1.44, math.atan2(RISE, RUN)
    ln = math.hypot(RISE * STEPS, RUN * STEPS)
    L = lambda u, v, s: Vector((u, y0 + 0.42 - s * math.sin(slope) + v * math.cos(slope), zt - s * math.cos(slope) - v * math.sin(slope)))
    quad = lambda name, c, mm: kit.mesh(name, [tuple(L(*q)) for q in c], [(0, 1, 2, 3)], mm, root)
    quad("plank", [(-half, 0, 0), (half, 0, 0), (half, 0, ln), (-half, 0, ln)], mat({"color": [0.4, 0.38, 0.34], "rough": 0.8, "noise": 0.3, "bevel": 0.0}))
    quad("dekglas", [(-half, 0.24, 0), (half, 0.24, 0), (half, 0.24, ln), (-half, 0.24, ln)], m["glass"])
    for s in (-1, 1):
        quad("zijwand", [(s * half, -0.9, 0), (s * half, 0.24, 0), (s * half, 0.24, ln), (s * half, -0.9, ln)], m["steel"])
        manor.tube([tuple(L(s * (half - 0.03), 0.215, 0.05)), tuple(L(s * (half - 0.03), 0.215, ln - 0.05))], 0.011, m["led"], 6, "vitrinelicht").parent = root
    for i in range(int(ln / 1.2) + 1):
        s = min(ln, i * 1.2)
        manor.tube([tuple(L(-half, 0.245, s)), tuple(L(half, 0.245, s))], 0.014, m["steel"], 6, "roede").parent = root
    quad("kopglas", [(-half, -0.5, 0), (half, -0.5, 0), (half, 0.24, 0), (-half, 0.24, 0)], m["steel"])
    finds(root, L, half - 0.05, ln, r)
    # its lamps: strips down both walls and along the hall, all of them still on
    for s in (-1, 1):
        for a, b in ((0.0, 0.3), (0.36, 0.64), (0.7, 1.0)):
            q = [(s * (X - 0.03), y0 + 2.0 - RISE * STEPS * t - 1.0, zt - RUN * STEPS * t) for t in (a, b)]
            manor.tube(q, 0.035, m["lamp"], 8, "wandlicht").parent = root
    for i in range(4):
        z = -Z - 0.8 - i * (abs(back + Z) - 1.4) / 3.2
        kit.soft(root, "balklicht", (0, roof - 0.04, z), (w * 0.62, 0.06, 0.16), m["lamp"], 0.01, 2)
        if p.get("power", 1.0):
            o = street.area_light(root, (0, roof - 0.12, z), w * 0.6, 0.3, 170.0 * p.get("power", 1.0), (0.72, 1.0, 0.9), "hallicht")
            o.rotation_euler = (0.0, 0.0, 0.0)
    if p.get("who", True):
        schim(root, (p.get("who_x", 0.9), deep, zb - 1.7), r)
    # the water itself, one body from the street's level to the hall's end
    gate = p.get("gate")
    e, top, zf, zr = (0.115, gate["brim"], Z - 0.05, -Z - 0.115) if gate else (0.02, 0.012, Z, -Z)
    P = [(zf, top), (zf, deep - 0.3), (back - 0.2, deep - 0.3), (back - 0.2, roof + 0.2), (zr, roof + 0.2), (zr, top)]
    body = {"manor": "lichtwater", "murk": p.get("murk", 0.14), "glow": p.get("glow", 0.2), "core": list(builders.g2b((0.5, -0.3, 1.2)))} if gate else {"manor": "helderwater", "murk": p.get("murk", 0.2), "glow": p.get("glow", 0.012)}
    k = len(P)
    ob = kit.mesh("water", [(s * (X + e), y, z) for s in (-1, 1) for z, y in P], [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], mat(body), root)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    above(root, p, X, Z, h, m, r)
    if gate:
        keerwand(root, gate, X, Z, m, r)


def hand(heap, x, y, z, a, k, r, drag=0.0):
    """A hand put flat on the glass, and where it slid."""
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Rotation(math.radians(90), 4, "X")
    oval = lambda cx, cy, u, v, t=0.0: heap.plate([(cx + u * math.cos(q) * math.cos(t) - v * math.sin(q) * math.sin(t), -(cy + u * math.cos(q) * math.sin(t) + v * math.sin(q) * math.cos(t))) for q in [2 * math.pi * i / 14 for i in range(14)]], 0.0002, M)
    oval(0.0, 0.0, 0.036, 0.042)
    for i, (fx, ln, t) in enumerate(((-0.034, 0.03, 0.24), (-0.012, 0.036, 0.07), (0.011, 0.034, -0.06), (0.032, 0.027, -0.2))):
        for j in range(3):
            s = 0.056 + ln * 0.78 * j
            oval(fx - math.sin(t) * s * 0.8, s * math.cos(t), 0.0078, ln * 0.33, t)
    oval(0.047, -0.004, 0.0095, 0.026, -0.75)
    if drag:
        for fx in (-0.03, -0.01, 0.012, 0.031):
            n = 9
            pts = [(fx + 0.0045, 0.03)] + [(fx + 0.0045 - 0.002 * i / n + 0.002 * math.sin(i), 0.03 + drag * i / n) for i in range(1, n)] + [(fx - 0.0045 + 0.002 * math.sin(i), 0.03 + drag * i / n) for i in range(n - 1, -1, -1)]
            heap.plate(pts, 0.0002, M)


def keerwand(root, g, X, Z, m, r):
    """The station's flood wall, shut across the way out: three panes of laminated glass between steel posts, a rubber seal, a bar along
    the top. It was closed to keep the canal out. The water came up from under it, and stands to its brim on the wrong side."""
    mat, high, brim, z = builders.material, g["high"], g["brim"], Z - 0.02
    steel = mat({"color": [0.36, 0.37, 0.38], "rough": 0.34, "metal": 0.95, "noise": 0.5, "grime": 1.0, "rust": 0.25, "streaks": 0.6, "bevel": 0.0})
    rubber, tape, white = mat({"color": [0.014, 0.014, 0.015], "rough": 0.6, "noise": 0.3, "bevel": 0.0}), mat({"manor": "streep", "wide": 0.16}), mat({"color": [0.62, 0.62, 0.58], "rough": 0.5, "noise": 0.4, "grime": 0.5, "bevel": 0.0})
    pane = combino._glass("keerglas", (0.86, 0.96, 0.92), 0.16)
    xs = [-X - 0.14, -X / 3 - 0.02, X / 3 + 0.02, X + 0.14]
    kit.soft(root, "drempel", (0, 0.05, z + 0.02), (2 * X + 0.42, 0.12, 0.26), steel, 0.008, 2)
    kit.soft(root, "drempelband", (0, 0.112, z + 0.075), (2 * X + 0.3, 0.012, 0.09), tape, 0.002, 1)
    for i, x in enumerate(xs):
        w = 0.13 if i in (0, 3) else 0.1
        for dz in (-0.045, 0.075):                           # a post: two flanges and a web, bolted down
            kit.soft(root, "stijlflens", (x, high / 2 + 0.04, z + dz), (w, high + 0.08, 0.016), steel, 0.003, 2)
        kit.soft(root, "stijllijf", (x, high / 2 + 0.04, z + 0.015), (0.018, high + 0.08, 0.11), steel, 0.002, 1)
        kit.soft(root, "stijlkop", (x, high + 0.088, z + 0.015), (w + 0.02, 0.016, 0.16), steel, 0.004, 2)
        kit.soft(root, "waarschuwing", (x, high * 0.62, z + 0.0845), (w - 0.012, 0.46, 0.003), tape, 0.001, 1)
        kit.soft(root, "voetplaat", (x, 0.118, z + 0.1), (w + 0.12, 0.016, 0.2), steel, 0.004, 2)
        for sx in (-1, 1):
            for y in (0.32, high - 0.16):                    # the clamps that hold the panes, their handles
                if (i, sx) in ((0, -1), (3, 1)):
                    continue
                kit.soft(root, "klem", (x + sx * (w / 2 + 0.022), y, z + 0.05), (0.06, 0.1, 0.045), steel, 0.008, 3)
                manor.tube([(x + sx * (w / 2 + 0.022), y, z + 0.07), (x + sx * (w / 2 + 0.03), y - 0.01, z + 0.115), (x + sx * (w / 2 + 0.075), y - 0.05 * sx, z + 0.12)], 0.0085, steel, 8, "hendel").parent = root
            kit.lathe(root, "bout", [(0.0, 0.0), (0.014, 0.0), (0.014, 0.012), (0.0, 0.014)], steel, (x + sx * (w / 2 + 0.03), 0.126, z + 0.15), 6)
    prints = Heap()
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        a, b, bow = a + 0.055, b - 0.055, 0.012
        n = 12
        V = [(a + (b - a) * j / n, y, z + 0.018 + bow * math.sin(math.pi * j / n)) for y in (0.12, high) for j in range(n + 1)]       # (bowed a little: a tonne and a half leans on each)
        kit.mesh("keerglas", V, [(j, j + 1, n + 2 + j, n + 1 + j) for j in range(n)], pane, root, smooth=True)
        rail = [(a + (b - a) * j / n, high + 0.012, z + 0.018 + bow * math.sin(math.pi * j / n)) for j in range(n + 1)]
        manor.tube(rail, 0.019, steel, 10, "bovenregel").parent = root
        manor.tube([(x, 0.128, q + 0.012) for x, _, q in rail], 0.012, rubber, 8, "afdichting").parent = root
        for s in (a + 0.006, b - 0.006):
            manor.tube([(s, 0.12, z + 0.03), (s, high, z + 0.03)], 0.011, rubber, 8, "afdichting").parent = root
        k = int((b - a) / 0.06)
        for j in range(k):                                   # the frosted dots along it, so nobody walks into it
            x = a + 0.05 + (b - a - 0.1) * j / (k - 1)
            if r.random() > 0.06:
                kit.mesh("stip", [(x + 0.011 * math.cos(q), high - 0.3 + 0.011 * math.sin(q), z + 0.0215 + bow * math.sin(math.pi * (x - a) / (b - a))) for q in [2 * math.pi * e / 12 for e in range(12)]], [tuple(range(12))], white, root)
        for _ in range(g.get("hands", 5)):
            low = r.random() < 0.4
            hand(prints, r.uniform(a + 0.15, b - 0.15), r.uniform(0.55, 0.8) if low else r.uniform(0.85, high - 0.12), z + 0.0165, r.gauss(0, 0.3), r.uniform(0.86, 1.05), r, r.uniform(0.1, 0.42) if r.random() < 0.55 else 0.0)
    prints.build(root, "handen", mat({"manor": "beslagen"}))
    side = X + 0.128
    round_ = [((xs[0], z + 0.013), (xs[3], z + 0.013)), ((-side, z), (-side, -Z)), ((side, -Z), (side, z))]
    for name, lo, hi, key in (("wasem", brim - 0.1, high - 0.02, {"color": [0.36, 0.42, 0.39], "none": brim - 0.07, "full": high, "thick": 0.5, "ragged": 0.16}),
                              ("slib", 0.1, 0.62, {"color": [0.05, 0.043, 0.028], "none": 0.5, "full": 0.12, "thick": 0.92, "ragged": 0.34})):
        for a, b in round_:
            kit.mesh(name, [(a[0], lo, a[1]), (b[0], lo, b[1]), (b[0], hi, b[1]), (a[0], hi, a[1])], [(0, 1, 2, 3)], mat(dict({"manor": "aanslag"}, **key)), root)
    street.text(root, "WATERKERING", ((xs[1] + xs[2]) / 2, high - 0.17, z + 0.034), 0.085, white, "DejaVuSans-Bold.ttf", 0.0006)
    street.text(root, "NIET OPENEN BIJ HOOGWATER", ((xs[1] + xs[2]) / 2, high - 0.235, z + 0.034), 0.043, white, "DejaVuSans-Bold.ttf", 0.0006)
    # where it gives: over the top at one low corner, and out past a seal in a flat hard jet
    fall = mat({"manor": "falling"})
    for x0, x1 in g.get("over", [[-X + 0.1, -X + 0.95], [X - 1.7, X - 0.5]]):
        n, V = max(4, int((x1 - x0) / 0.04)), []
        for j in range(8):
            for i in range(n + 1):
                x, t = x0 + (x1 - x0) * i / n, j / 7
                V.append((x, high + 0.034 - (high - 0.08) * t ** 1.5, z + 0.03 + 0.05 * min(1.0, t * 4) + 0.03 * t + 0.012 * noise.noise((x * 9, t * 2, 3.0))))
        kit.mesh("overloop", V, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(7) for i in range(n)], fall, root, smooth=True)
    for x, y, dx, reach in g.get("jets", [[xs[1] + 0.09, 0.52, 0.55, 1.35]]):
        V, F, lands = [], [], []
        for strand in range(90):                             # threads, each its own way, torn into drops before they land
            a, sp, wide, k0 = r.gauss(0, 0.17), r.uniform(0.7, 1.08), r.uniform(0.0008, 0.0026), r.uniform(0.45, 1.0)
            for j in range(26):
                if j / 26 > k0 * 0.75 and r.random() < 0.55:
                    continue
                q = []
                for t in (j / 26, (j + 1) / 26):
                    q.append((x + (dx + a * 2.1) * t * sp, max(0.05, y + 0.12 * a * t + 0.1 * t - (y + 0.1 - 0.045) * t * t), z + 0.06 + reach * t * sp, wide * (1 + 1.6 * t)))
                k = len(V)
                V += [(u + s * w, v + 0.3 * s * w, c) for u, v, c, w in q for s in (-1, 1)]
                F.append((k, k + 1, k + 3, k + 2))
            lands.append((x + (dx + a * 2.1) * sp, z + 0.06 + reach * sp))
        kit.mesh("straal", V, F, mat({"manor": "lekstraal"}), root, smooth=True)
        V, F = [], []
        for u, c in lands * 4:                               # and what it beats out of the street where it lands
            u, c, s, k, up = u + r.gauss(0, 0.07), c + r.gauss(0, 0.09), r.uniform(0.002, 0.007), len(V), 0.048 + abs(r.gauss(0, 0.045))
            V += [(u - s, up, c), (u, up + s * 1.5, c + s * 0.5), (u + s, up, c), (u, up - s, c - s * 0.5)]
            F.append((k, k + 1, k + 2, k + 3))
        kit.mesh("opspat", V, F, mat({"manor": "lekstraal"}), root)
    # what's in it with them: umbrellas, papers, a bag
    for x, y, zz, yaw, roll, k in g.get("brollies", [[-2.1, brim - 0.13, Z - 2.5, 20, 176, 0.95], [0.5, 0.62, Z - 2.1, 200, 118, 0.95], [2.3, brim - 0.1, Z - 3.6, 80, 187, 0.95]]):
        hero_props.place(root, "paraplu", at=(x, y, zz), yaw=yaw, roll=roll, scale=k)
    V, F = [], []
    for _ in range(g.get("papers", 26)):
        c, a, b, q = (r.uniform(-X + 0.2, X - 0.2), r.uniform(0.1, brim - 0.02), Z - 0.15 - abs(r.gauss(0, 1.6))), r.uniform(0, 6.3), r.uniform(-1.2, 1.2), len(V)
        u, v = Vector((math.cos(a), 0, math.sin(a))) * 0.105, Vector((math.sin(b) * math.sin(a), math.cos(b), -math.sin(b) * math.cos(a))) * 0.148
        V += [tuple(Vector(c) + u * (i - 1) + v * (j - 1) + Vector((0, 0.012 * math.sin(i * 2 + j), 0.016 * math.cos(i + 2 * j)))) for j in range(3) for i in range(3)]
        F += [(q + 3 * j + i, q + 3 * j + i + 1, q + 3 * j + i + 4, q + 3 * j + i + 3) for j in range(2) for i in range(2)]
    kit.mesh("papier_in_water", V, F, mat({"color": [0.44, 0.45, 0.4], "rough": 0.8, "noise": 0.4, "bevel": 0.0}), root, smooth=True)
    import drenkeling
    for i, q in enumerate(g.get("crowd", [])):
        drenkeling.place(root, q["who"], at=(q["at"][0], 0.0, Z + q["at"][1]), yaw=q.get("yaw", 180), pose=q.get("pose", "glas"), brim=brim, seed=q.get("seed", i + 1), high=q.get("high", brim - 0.05), hair=q.get("hair", 3))


def lekstraal(n, out, k):
    """Water under pressure through a gap: bright threads, half air."""
    g, t, mx = n.node("ShaderNodeBsdfPrincipled"), n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeMixShader")
    g.inputs["Base Color"].default_value, g.inputs["Roughness"].default_value = (0.75, 0.86, 0.82, 1), 0.12
    g.inputs["Transmission Weight"].default_value = 0.4
    n.put(n.add(0.18, n.mul(n.ss(n.noise(55.0, 3.0), 0.4, 0.62), 0.6)), mx.inputs[0])
    n.nt.links.new(t.outputs[0], mx.inputs[1])
    n.nt.links.new(g.outputs[0], mx.inputs[2])
    n.nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return mx


manor_mats.RECIPES["lekstraal"], manor_mats.WEAR["lekstraal"] = lekstraal, {"bevel": 0.0, "grime": 0.0, "silt": 0.0}


def above(root, p, X, Z, h, m, r):
    """What stands in the street: a granite kerb, glass round three sides, a thin steel roof with its light on, the name."""
    rail = p["gate"]["high"] if p.get("gate") else 1.14      # (with the flood wall shut its glass goes up as high all round)
    for a, b in (((-X - 0.14, -Z - 0.14), (-X - 0.14, Z)), ((X + 0.14, -Z - 0.14), (X + 0.14, Z)), ((-X - 0.14, -Z - 0.14), (X + 0.14, -Z - 0.14))):
        c, s = ((a[0] + b[0]) / 2, 0.07, (a[1] + b[1]) / 2), (abs(b[0] - a[0]) + 0.28, 0.16, abs(b[1] - a[1]) + 0.28)
        kit.soft(root, "granietrand", c, s, m["stone"], 0.015, 3)
        ln = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        n = max(2, round(ln / 1.45))
        for i in range(n):
            t0, t1 = i / n + 0.012 / ln, (i + 1) / n - 0.012 / ln
            q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (t0, t1)]
            gone = (i, n) in p.get("gone", []) or r.random() < p.get("broken", 0.12) and not p.get("gate")
            if gone:
                continue
            kit.mesh("balustrade", [(q[0][0], 0.15, q[0][1]), (q[1][0], 0.15, q[1][1]), (q[1][0], rail - 0.02, q[1][1]), (q[0][0], rail - 0.02, q[0][1])], [(0, 1, 2, 3)], m["glass"], root)
        manor.tube([(a[0], rail, a[1]), (b[0], rail, b[1])], 0.024, m["steel"], 10, "handrail").parent = root
    z0, z1 = -Z + 0.6, Z - 0.4
    for s in (-1, 1):
        for z in (z0 + 0.3, (z0 + z1) / 2, z1 - 0.3):
            kit.soft(root, "staander", (s * (X + 0.14), h / 2, z), (0.09, h, 0.14), m["steel"], 0.01, 2)
        kit.soft(root, "ligger", (s * (X + 0.14), h + 0.06, (z0 + z1) / 2), (0.1, 0.2, z1 - z0 + 0.6), m["steel"], 0.012, 2)
    n = 8
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        kit.soft(root, "spant", (0, h + 0.05, z), (2 * X + 0.3, 0.13, 0.05), m["steel"], 0.006, 2)
        if i < n and i != p.get("fallen", 5):
            kit.mesh("dakglas", [(-X - 0.1, h + 0.13, z + 0.03), (X + 0.1, h + 0.13, z + 0.03), (X + 0.1, h + 0.13, z + (z1 - z0) / n - 0.03), (-X - 0.1, h + 0.13, z + (z1 - z0) / n - 0.03)], [(0, 1, 2, 3)], m["glass"], root)
        if i % 2 == 0 and i != 4:
            on = i in p["roof_on"] if "roof_on" in p else True
            kit.soft(root, "dakbalk", (0, h - 0.03, z), (2 * X - 0.5, 0.03, 0.05), m["lamp"] if on else builders.material({"color": [0.3, 0.31, 0.3], "rough": 0.4, "noise": 0.2, "grime": 0.6, "bevel": 0.0}), 0.004, 2)
    if p.get("gate"):
        roof(root, p, X, z0, z1, h, m, r)
    blue = builders.material({"color": [0.01, 0.03, 0.12], "rough": 0.3, "noise": 0.3, "grime": 0.7, "streaks": 0.5, "bevel": 0.0})
    white = builders.emissive("metro_naam", (0.92, 0.97, 1.0), 4.5)
    kit.soft(root, "naambalk", (0, h + 0.12, z1 + 0.32), (2 * X + 0.38, 0.5, 0.12), blue, 0.012, 3)
    street.text(root, "METRO", (-X + 0.9, h + 0.115, z1 + 0.384), 0.3, white, "DejaVuSans-Bold.ttf", 0.002)
    street.text(root, p.get("name", "ROKIN"), (0.35, h + 0.115, z1 + 0.384), 0.3, white, "DejaVuSans-Bold.ttf", 0.002)
    kit.soft(root, "lijn", (X - 0.65, h + 0.12, z1 + 0.385), (0.52, 0.3, 0.006), builders.emissive("metro_lijn", (0.05, 0.35, 1.0), 2.2), 0.002, 1)
    street.text(root, "52", (X - 0.65, h + 0.115, z1 + 0.391), 0.22, white, "DejaVuSans-Bold.ttf", 0.001)


def roof(root, p, X, z0, z1, h, m, r):
    """The underside of its roof, which its own water lights: thin aluminium blades lengthwise, a cable tray, a camera, the board that says
    the station is shut, and what hung itself up there while the water was higher."""
    mat = builders.material
    alu = mat({"color": [0.5, 0.51, 0.51], "rough": 0.42, "metal": 0.6, "noise": 0.4, "grime": 0.7, "streaks": 0.5, "bevel": 0.0})
    dark = mat({"color": [0.02, 0.021, 0.022], "rough": 0.45, "noise": 0.3, "grime": 0.5, "bevel": 0.0})
    n = int(2 * X / 0.3)
    for i in range(n):
        x = -X + 0.15 + (2 * X - 0.3) * i / (n - 1)
        if r.random() < 0.09:                                # (one that has come down at one end)
            manor.tube([(x, h - 0.02, z0 + 0.4), (x + 0.1, h - 0.7, z0 + 3.2)], 0.012, alu, 6, "lamel_los").parent = root
            continue
        kit.soft(root, "lamel", (x, h - 0.035, (z0 + z1) / 2), (0.018, 0.09, z1 - z0 - 0.2), alu, 0.002, 1)
    kit.soft(root, "kabelgoot", (X - 0.5, h - 0.1, (z0 + z1) / 2), (0.16, 0.05, z1 - z0 - 0.6), alu, 0.004, 1)
    for k in range(3):
        x, za, zb = X - 0.55 + 0.04 * k, z1 - 1.0 - 1.4 * k, z1 - 2.4 - 1.3 * k
        manor.tube([(x - 0.25 * math.sin(math.pi * i / 14) * (k % 2), h - 0.12 - (0.35 + 0.2 * k) * math.sin(math.pi * i / 14), za + (zb - za) * i / 14) for i in range(15)], 0.009, dark, 6, "kabel").parent = root
    kit.lathe(root, "camera", [(0.0, -0.11), (0.05, -0.09), (0.07, -0.04), (0.075, 0.0), (0.0, 0.0)], dark, (-X + 0.9, h - 0.05, z1 - 0.5), 20)
    # the board under the name: amber dots, still telling people
    bx, by, bz = 0.0, h - 0.33, z1 + 0.1
    kit.soft(root, "bordkast", (bx, by, bz), (2.5, 0.34, 0.1), dark, 0.012, 3)
    for s in (-1, 1):
        manor.tube([(bx + s * 1.0, by + 0.16, bz), (bx + s * 1.0, h, bz)], 0.012, m["steel"], 8, "bordstang").parent = root
    amber = builders.emissive("metro_bord", (1.0, 0.42, 0.06), p.get("board", 7.0))
    for line, y in zip(p.get("says", ["STATION GESLOTEN", "HOOGWATER  -  HOOGWATER"]), (by + 0.035, by - 0.105)):
        dots(root, line, bx, y, bz + 0.052, 2.3, amber)
    # weed and rags on the beams: how high it stood, for a while
    green, V, F = mat({"color": [0.02, 0.032, 0.014], "rough": 0.35, "noise": 0.6, "bevel": 0.0}), [], []
    for _ in range(p.get("weed", 90)):
        edge = r.random() < 0.6
        x, z = (r.choice((-1, 1)) * (X + 0.1), r.uniform(z0, z1)) if edge and r.random() < 0.5 else (r.uniform(-X, X), z1 + 0.27 if edge else z0 + (z1 - z0) * r.randrange(9) / 8)
        ln, w, a, k = r.uniform(0.12, 0.75) * (1.0 if edge else 0.7), r.uniform(0.004, 0.018), r.uniform(0, 6.3), len(V)
        top = h - 0.1 if edge and z > z1 else h - 0.02
        for j in range(8):
            t = j / 7
            s = 0.02 * math.sin(j * 1.1 + a)
            for q in (-1, 1):
                V.append((x + math.cos(a) * w * q * (1 - t * 0.8) + s, top - ln * t, z + math.sin(a) * w * q * (1 - t * 0.8) + s * 0.6))
        F += [(k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(7)]
    kit.mesh("wier", V, F, green, root, smooth=True)
    hero_props.place(root, "paraplu", at=(-1.5, h - 0.06, z1 - 1.3), yaw=130, roll=14, pitch=12, scale=0.9)      # (one hooked over a beam by its handle)


FONT5 = {"A": "0111010001100011111110001", "B": "1111010001111101000111110", "C": "0111110000100001000001111", "D": "1111010001100011000111110", "E": "1111110000111101000011111", "G": "0111110000100111000101111",
         "H": "1000110001111111000110001", "I": "0111000100001000010001110", "K": "1000110010111001001010001", "L": "1000010000100001000011111", "M": "1000111011101011000110001", "N": "1000111001101011001110001",
         "O": "0111010001100011000101110", "P": "1111010001111101000010000", "R": "1111010001111101001010001", "S": "0111110000011100000111110", "T": "1111100100001000010000100", "U": "1000110001100011000101110",
         "V": "1000110001100010101000100", "W": "1000110001101011101110001", "Z": "1111100010001000100011111", "-": "0000000000011100000000000", " ": "0" * 25}


def dots(root, words, cx, cy, z, width, m):
    """A line of lit dots, five by five to a letter; now and then one is dead."""
    r, n = random.Random(words), len(words) * 6 - 1
    s = min(width / n, 0.026)
    V, F = [], []
    for i, c in enumerate(words):
        for j, on in enumerate(FONT5[c]):
            if on == "1" and r.random() > 0.03:
                x, y, k = cx + (i * 6 + j % 5 - n / 2) * s, cy + (2 - j // 5) * s, len(V)
                V += [(x + s * 0.4 * math.cos(q), y + s * 0.4 * math.sin(q), z) for q in [2 * math.pi * e / 8 for e in range(8)]]
                F.append(tuple(range(k, k + 8)))
    return kit.mesh("lichtkrant", V, F, m, root)


def schim(root, c, r):
    """Somebody at the foot of the escalator, six metres under, face up. No more than a shape: the water does the rest.
    (Drawn a third too tall: seen from above, water presses things flat.)"""
    mb = bpy.data.metaballs.new("schim")
    mb.resolution = mb.render_resolution = 0.028
    mb.threshold = 0.32
    S = [((0, 1.64, 0.02), 0.125), ((0, 1.5, 0.0), 0.06), ((0, 1.33, 0), 0.2), ((-0.15, 1.36, 0), 0.12), ((0.15, 1.36, 0), 0.12), ((0, 1.12, 0), 0.2), ((0, 0.95, 0), 0.2), ((-0.09, 0.8, 0), 0.14), ((0.1, 0.8, 0), 0.14)]
    S += [((-0.1, 0.66 - 0.115 * i, 0.02 * i), 0.105 - 0.006 * i) for i in range(6)] + [((0.12, 0.66 - 0.115 * i, -0.012 * i), 0.105 - 0.006 * i) for i in range(6)]
    S += [((-0.24 - 0.012 * i, 1.28 - 0.1 * i, 0.02 * i), 0.07) for i in range(6)] + [((0.25 + 0.014 * i, 1.28 - 0.1 * i, 0.02 * i), 0.07) for i in range(6)]
    for (x, y, z), q in S:
        e = mb.elements.new()
        e.co, e.radius = builders.g2b((x * 0.8, y * 1.36, z)), q * 1.24
    mb.materials.append(builders.material({"color": [0.03, 0.035, 0.035], "rough": 0.7, "noise": 0.6, "bevel": 0.0}))
    ob = bpy.data.objects.new("schim", mb)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = root, builders.g2b(c)
    ob.rotation_euler = (0.0, 0.0, math.radians(r.uniform(-12, 12)))


# ── What came up ─────────────────────────────────────────────────────────────────
def paraplus(root, p, w, h, d):
    """Umbrellas the water carried out: on their backs like boats, on their rims, on their sides."""
    r = random.Random(p.get("seed", 1))
    red = p.get("red", 0)
    for x, z, yaw, roll, y, k, colour in p.get("put", []):   # ("put": [[x, z, yaw, roll, how high, scale, "red" or ""], ..]: these ones just so)
        ob = hero_props.place(root, "paraplu", at=(x, y, z), yaw=yaw, roll=roll, scale=k)
        if colour:
            dye(ob, (0.5, 0.012, 0.01, 1), through=0.55)
    spots = []
    for i in range(p.get("count", 12)):
        for _ in range(40):
            x, z = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2)
            if all(math.hypot(x - a, z - b) > 0.85 for a, b in spots):
                break
        spots.append((x, z))
        kind = r.random()
        roll, y = (180 + r.uniform(-17, 17), 0.84) if kind < 0.45 else (r.uniform(-20, 20), -0.52) if kind < 0.6 else (r.choice((-1, 1)) * r.uniform(98, 116), 0.42)
        k = 1.0 if i >= red else 0.72                        # (a child's)
        y = 0.71 * k if kind < 0.45 else y * k
        ob = hero_props.place(root, "paraplu", at=(x, y + r.uniform(-0.03, 0.01), z), yaw=r.uniform(0, 360), roll=roll, scale=k)
        if i < red:
            dye(ob, (0.4, 0.012, 0.01, 1))


def dye(ob, colour, through=0.0):
    """The same umbrella in another colour; "through": how much of a light behind it comes through the cloth."""
    m = ob.data.materials[0].copy()
    m.name = "paraplu_rood"
    b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    for l in list(b.inputs["Base Color"].links):
        m.node_tree.links.remove(l)
    b.inputs["Base Color"].default_value = colour
    if through:
        nt = m.node_tree
        tl, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")
        tl.inputs["Color"].default_value, mx.inputs[0].default_value = colour, through
        to = [l.to_socket for l in b.outputs[0].links]
        for sock in to:
            nt.links.new(mx.outputs[0], sock)
        nt.links.new(b.outputs[0], mx.inputs[1])
        nt.links.new(tl.outputs[0], mx.inputs[2])
    ob.data = ob.data.copy()
    ob.data.materials[0] = m


def schoenen(root, p, w, h, d):
    """Shoes, hardly ever two that match."""
    r = random.Random(p.get("seed", 1))
    for i in range(p.get("count", 12)):
        on = r.random()
        hero_props.place(root, "herenschoen", at=(r.gauss(0, w / 4), 0.0 if on < 0.6 else 0.055, r.gauss(0, d / 4)), yaw=r.uniform(0, 360), roll=0 if on < 0.6 else r.choice((88, -88, 178)), scale=r.uniform(0.72, 1.02))


# ── The wall ─────────────────────────────────────────────────────────────────────
def vermistwand(root, p, w, h, d):
    """Boards along the police post, and everybody somebody was looking for: sheets over sheets, curling in the rain."""
    r = random.Random(p.get("seed", 8))
    ply = builders.material({"ph": "plywood", "tint": [0.4, 0.34, 0.27], "scale": 1.1, "grime": 1.3, "streaks": 1.1, "silt": 0.8, "bevel": 0.0})
    lath = builders.material({"ph": "oak_wood_planks", "mono": 0.5, "tint": [0.5, 0.4, 0.29], "scale": 1.4, "grime": 0.7, "silt": 0.8, "bevel": 0.0})
    n = round(w / 1.22)
    for i in range(n):
        kit.soft(root, "plaat", (-w / 2 + (i + 0.5) * w / n, h / 2 + 0.12 + r.uniform(-0.02, 0.02), 0.0), (w / n - 0.012, h, 0.018), ply, 0.003, 2)
    for i in range(n + 1):
        kit.soft(root, "paal", (-w / 2 + i * w / n, h / 2 + 0.1, -0.04), (0.07, h + 0.24, 0.05), lath, 0.004, 2)
    cols, rows = 8, 6                                        # (the atlas: tools/art/vermist.py)
    V, F, UV = [], [], []
    for i in range(p.get("count", 170)):
        big = r.random() < 0.22
        a, b = (0.29, 0.41) if big else (0.21, 0.297)
        x, y = r.uniform(-w / 2 + 0.16, w / 2 - 0.16), 0.36 + (h - 0.5) * r.betavariate(2.4, 1.7)
        t, z = math.radians(r.gauss(0, 5)), 0.0115 + 0.011 * i / p.get("count", 170)
        cu, cv, k, lift = r.randrange(cols), r.randrange(rows), len(V), r.choice((0.004, 0.01, 0.03, 0.05)) * r.random()
        hang = r.random() < 0.07                             # let go at the top: folded over forward
        for j in range(6):
            for q in range(5):
                u, v = q / 4 - 0.5, 0.5 - j / 5
                curl = lift * (max(0.0, -v) * 2) ** 2.5 * (0.6 + abs(u)) + 0.004 * math.sin(7 * u + i)
                yy = v * b
                if hang and v > 0.1:
                    yy, curl = (0.2 - v) * b, 0.02 + 0.03 * (v - 0.1)
                X, Y = u * a, yy
                V.append((x + X * math.cos(t) - Y * math.sin(t), y + X * math.sin(t) + Y * math.cos(t), z + abs(curl)))
                UV.append(((cu + (u + 0.5) * 0.985 + 0.007) / cols, 1 - (cv + (0.5 - v) * 0.985 + 0.007) / rows))
        F += [(k + 5 * j + q, k + 5 * (j + 1) + q, k + 5 * (j + 1) + q + 1, k + 5 * j + q + 1) for j in range(5) for q in range(4)]
    ob = kit.mesh("briefjes", V, F, builders.material({"manor": "vermist"}), root, smooth=True)
    lay = ob.data.uv_layers.active or ob.data.uv_layers.new(name="UVMap")
    for li, lo in enumerate(ob.data.loops):
        lay.data[li].uv = UV[lo.vertex_index]


# ── The army's end of the street ─────────────────────────────────────────────────
def jerseyblok(root, p, w, h, d):
    """A length of concrete barrier, chipped, something sprayed on it."""
    P = [(-0.3, 0.0), (0.3, 0.0), (0.3, 0.075), (0.15, 0.33), (0.085, 0.8), (0.075, 0.85), (-0.075, 0.85), (-0.085, 0.8), (-0.15, 0.33), (-0.3, 0.075)]
    m = builders.material({"manor": "beton"})
    kit.bevel(manor.run(at, -w / 2, w / 2, 0.0, [(a * d / 0.6, y * h / 0.85) for a, y in P], m, "jersey", root), 0.012, 2)
    steel = builders.material({"color": [0.1, 0.06, 0.04], "rough": 0.6, "metal": 0.6, "bevel": 0.0})
    for x in (-w * 0.3, w * 0.3):
        manor.tube([(x - 0.12, h - 0.01, 0), (x - 0.1, h + 0.07, 0), (x + 0.1, h + 0.07, 0), (x + 0.12, h - 0.01, 0)], 0.011, steel, 8, "hijsoog").parent = root
    if p.get("text"):
        ink = builders.material({"color": p.get("ink", [0.32, 0.012, 0.01]), "rough": 0.5, "bevel": 0.0})
        t = street.text(root, p["text"], (0.0, h * 0.62, d * 0.235), 0.3, ink, "DejaVuSans-Bold.ttf", 0.0005)
        t.rotation_euler[0] = math.radians(90 - 8)


def prikkeldraad(root, p, w, h, d):
    """A coil of razor wire pulled out along the ground."""
    r = random.Random(p.get("seed", 2))
    steel = builders.material({"color": [0.4, 0.41, 0.42], "rough": 0.32, "metal": 1.0, "noise": 0.4, "rust": 0.25, "bevel": 0.0})
    R, loops, per = h / 2, int(w / 0.2), 30
    pts = []
    for i in range(loops * per + 1):
        a, t = 2 * math.pi * i / per, i / (loops * per)
        x = -w / 2 + w * t + 0.09 * math.sin(a * 0.5)
        q = R * (1 + 0.07 * noise.noise((t * 9, 1.0, p.get("seed", 2))))
        pts.append((x, max(0.012, q * (1 + math.cos(a)) * 0.94), q * math.sin(a) * d / h))
    manor.tube(pts, 0.0026, steel, 5, "draad").parent = root
    V, F = [], []
    for i in range(0, len(pts) - 1, 2):
        c, t = Vector(pts[i]), (Vector(pts[i + 1]) - Vector(pts[i])).normalized()
        e = t.cross(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized()
        k = len(V)
        V += [tuple(c - t * 0.018), tuple(c + e * 0.013 - t * 0.026), tuple(c + t * 0.018), tuple(c + e * 0.013 + t * 0.026), tuple(c - e * 0.013 - t * 0.026), tuple(c - e * 0.013 + t * 0.026)]
        F += [(k, k + 1, k + 3, k + 2), (k, k + 2, k + 5, k + 4)]
    kit.mesh("messen", V, F, steel, root)


def hulppost(root, p, w, h, d):
    """The first aid post: a folding table with what was left on it, a stretcher, one of them under its blanket."""
    r = random.Random(p.get("seed", 3))
    mat = builders.material
    top = mat({"color": [0.34, 0.34, 0.33], "rough": 0.45, "noise": 0.4, "grime": 0.9, "bevel": 0.0})
    steel = mat({"color": [0.3, 0.31, 0.32], "rough": 0.35, "metal": 0.9, "noise": 0.4, "rust": 0.3, "bevel": 0.0})
    red, white = mat({"color": [0.36, 0.014, 0.012], "rough": 0.5, "noise": 0.4, "grime": 0.6, "bevel": 0.0}), mat({"color": [0.55, 0.54, 0.5], "rough": 0.6, "noise": 0.3, "grime": 0.6, "bevel": 0.0})
    green = mat({"color": [0.03, 0.085, 0.045], "rough": 0.6, "noise": 0.4, "grime": 0.6, "silt": 0.5, "bevel": 0.0})
    y = 0.75
    kit.soft(root, "blad", (0, y - 0.018, 0), (1.83, 0.036, 0.76), top, 0.012, 3)
    for s in (-1, 1):
        for z in (-0.3, 0.3):
            manor.tube([(s * 0.62, y - 0.04, z), (s * 0.8, 0.02, z), (s * 0.8, 0.0, z)], 0.013, steel, 8, "poot").parent = root
        manor.tube([(s * 0.8, 0.02, -0.3), (s * 0.8, 0.02, 0.3)], 0.013, steel, 8, "poot").parent = root
    kit.soft(root, "tas", (-0.56, y + 0.13, -0.12), (0.46, 0.26, 0.3), green, 0.05, 4)          # the medic's bag, open; its cross
    for a, b, z in ((0.16, 0.05, 0.032), (0.05, 0.16, 0.0325)):
        kit.soft(root, "kruis", (-0.56, y + 0.14, z), (a, b, 0.008), white, 0.002, 1)
    for i in range(5):                                       # rolls of bandage, some let go across the table
        x, z, q = r.uniform(-0.15, 0.4), r.uniform(-0.25, 0.25), r.uniform(0.025, 0.04)
        kit.lathe(root, "rol", [(0.0, 0.0), (q, 0.0), (q, 0.07), (0.0, 0.07)], white, (x, y, z), 18)
    P = [(0.1 + 0.05 * i, y + 0.004 + 0.012 * abs(math.sin(i * 1.3)) if i < 14 else y - 0.05 * (i - 13), 0.18 + 0.06 * math.sin(i * 0.6)) for i in range(20)]
    kit.mesh("zwachtel", [(a, b + 0.0, c + s * 0.035) for a, b, c in P for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)], white, root, smooth=True)
    kit.soft(root, "bak", (0.72, y + 0.045, -0.18), (0.26, 0.09, 0.18), steel, 0.015, 3)
    hero_props.place(root, "hurricane_lamp", at=(0.36, y, -0.22), yaw=20, scale=1.5)
    if p.get("power", 30.0):
        o = street.area_light(root, (0.36, y + 0.3, -0.22), 0.1, 0.1, p.get("power", 30.0), (1.0, 0.62, 0.3), "lamplicht")
        o.data.type, o.data.shadow_soft_size = "POINT", 0.04
    bx, bz = p.get("litter", [0.3, 1.5])                     # the stretcher beside it, and who's on it
    for z in (-0.27, 0.27):
        manor.tube([(bx - 1.12, 0.2, bz + z), (bx + 1.12, 0.2, bz + z)], 0.018, steel, 10, "boom").parent = root
        for x in (-0.7, 0.7):
            manor.tube([(bx + x, 0.2, bz + z), (bx + x, 0.0, bz + z)], 0.014, steel, 8, "poot").parent = root
    cloth = mat({"ph": "rough_linen", "mono": 1.0, "tint": [0.075, 0.066, 0.056], "rough": 0.95, "grime": 0.5, "silt": 0.7, "bevel": 0.0})
    kit.soft(root, "doek", (bx, 0.2, bz), (1.9, 0.02, 0.54), green, 0.004, 2)
    nx, nz, V = 90, 44, []
    body = lambda x: 0.12 * math.exp(-((x + 0.8) / 0.13) ** 2) + 0.17 * math.exp(-((x + 0.32) / 0.34) ** 4) + 0.1 * math.exp(-((x - 0.32) / 0.42) ** 4) + 0.13 * math.exp(-((x - 0.86) / 0.07) ** 2)
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = (i / nx - 0.5) * 2.06, (j / nz - 0.5) * 1.1
            half = 0.13 if x < -0.62 else 0.25 if x < 0.1 else 0.19
            up = body(x) * max(0.0, 1 - (abs(z) / half) ** 2.6) if abs(z) < half else 0.0
            over = max(0.0, abs(z) - 0.29)
            fold = 0.012 * noise.noise((x * 5, z * 9, 1.0)) + 0.009 * abs(noise.noise((x * 11 + z * 6, z * 13 - x * 5, 7.0))) + 0.008 * math.sin(26 * x + 8 * z + 3 * noise.noise((x * 2, z * 2, 4.0))) * min(1.0, abs(z) / 0.2)
            V.append((bx + x, 0.222 + up + fold - over * 0.78, bz + math.copysign(min(abs(z), 0.29 + 0.12 * over + 0.02 * abs(math.sin(9 * x))), z)))
    c = nx + 1
    kit.mesh("deken", V, [(j * c + i, (j + 1) * c + i, (j + 1) * c + i + 1, j * c + i + 1) for j in range(nz) for i in range(nx)], cloth, root, smooth=True)


def sokkel(root, p, w, h, d):
    """A long low plinth of rough-hewn granite, a name cut in both its sides."""
    stone = builders.material({"color": [0.16, 0.158, 0.152], "color2": [0.075, 0.075, 0.075], "rough": 0.6, "noise": 1.0, "noise_scale": 50.0, "grime": 0.9, "streaks": 0.7, "silt": 0.7, "bevel": 0.0})
    kit.soft(root, "trede", (0, 0.09, 0), (w + 0.7, 0.2, d + 0.7), stone, 0.02, 3)
    kit.soft(root, "blok", (0, 0.18 + (h - 0.18) / 2, 0), (w, h - 0.18, d), stone, 0.03, 3)
    cut = builders.material({"color": [0.02, 0.02, 0.02], "rough": 0.7, "bevel": 0.0})
    for s in (-1, 1):
        street.text(root, p.get("name", ""), (s * (w / 2 + 0.003), 0.5, 0), 0.26, cut, "DejaVuSerif-Bold.ttf", 0.001, 90 * s)


def bank(root, p, w, h, d):
    """A city bench: oak slats gone silver on two cast-iron ends, a year of weather and one night of canal on it."""
    iron = builders.material({"color": [0.018, 0.028, 0.022], "rough": 0.42, "metal": 0.5, "noise": 0.5, "rust": 0.4, "grime": 0.6, "silt": 0.8, "bevel": 0.0})
    oak = builders.material({"ph": "dark_wood", "mono": 0.75, "tint": [0.95, 0.85, 0.7], "scale": 0.7, "rough": 0.6, "grime": 0.9, "silt": 0.7, "bevel": 0.0})
    r = random.Random(p.get("seed", 1))
    for i in range(5):                                       # the seat, dished
        z = -0.2 + i * 0.098
        kit.soft(root, "lat", (0, 0.44 - 0.014 * math.sin(math.pi * i / 4) + r.uniform(-0.002, 0.002), z), (w, 0.032, 0.078), oak, 0.009, 3)
    for i in range(3):                                       # the back, leaning
        kit.soft(root, "rug", (0, 0.56 + i * 0.125, -0.25 - i * 0.032), (w, 0.088, 0.03), oak, 0.009, 3, rot_x=-14)
    for s in (-1, 1):
        x = s * (w / 2 - 0.16)
        for pts, q in (([(x, 0.0, 0.24), (x, 0.03, 0.235), (x, 0.2, 0.17), (x, 0.36, 0.2), (x, 0.415, 0.22)], 0.019), ([(x, 0.0, -0.32), (x, 0.03, -0.31), (x, 0.22, -0.2), (x, 0.42, -0.23), (x, 0.62, -0.285), (x, 0.88, -0.35)], 0.021),
                       ([(x, 0.4, 0.235), (x, 0.405, 0.0), (x, 0.41, -0.23)], 0.018), ([(x, 0.2, 0.17), (x, 0.13, 0.0), (x, 0.22, -0.2)], 0.012), ([(x, 0.415, 0.23), (x, 0.56, 0.27), (x, 0.64, 0.2), (x, 0.645, 0.0), (x, 0.66, -0.28)], 0.016)):
            manor.tube(pts, q, iron, 10, "gietijzer").parent = root
        for z in (0.24, -0.32):
            kit.soft(root, "voet", (x, 0.008, z), (0.09, 0.016, 0.1), iron, 0.006, 2)


def ballon(root, p, w, h, d):
    """A child's balloon on its string: from here up to "high"."""
    red = builders.material({"color": p.get("color", [0.42, 0.012, 0.01]), "rough": 0.18, "noise": 0.1, "bevel": 0.0})
    top, q = p.get("high", 1.6), 0.15
    body = [(0.0, -1.22), (0.02, -1.2), (0.012, -1.14), (0.2, -0.98), (0.58, -0.66), (0.88, -0.22), (1.0, 0.18), (0.93, 0.56), (0.7, 0.84), (0.36, 1.0), (0.0, 1.05)]
    kit.lathe(root, "ballon", [(a * q, top + b * q) for a, b in body], red, (0.12, 0, 0.05), 40)
    kit_line = [(0.12 * (i / 12) ** 0.7 + 0.03 * math.sin(i * 0.8), top * i / 12 - 1.2 * q * i / 12, 0.05 * i / 12) for i in range(13)]
    manor.tube(kit_line, 0.0016, builders.material({"color": [0.5, 0.48, 0.42], "rough": 0.8, "bevel": 0.0}), 4, "touwtje").parent = root


kit.PROPS.update({"bank": bank, "sokkel": sokkel, "hulppost": hulppost, "ballon": ballon, "metromond": metromond, "paraplus": paraplus, "schoenen": schoenen, "vermistwand": vermistwand, "jerseyblok": jerseyblok, "prikkeldraad": prikkeldraad})
