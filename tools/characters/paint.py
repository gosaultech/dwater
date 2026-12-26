# damned_waters/tools/characters/paint.py
"""Purpose: the surfaces of the sculpted cast, painted in Blender's materials and baked by sculpt.py. Each
recipe returns the colour, roughness, flesh (how far light gets in: 0..0.95) or metal, a bump and maybe a
cut-out; finish() makes from it both a real material (to look at) and the plain-light versions the
baker photographs. Points carry numbers the sculptor left on them ("vein", "wound", "blood"...), so the
paint knows where the flesh is torn. Positions are the body at rest, in metres.

ELI5: paint-by-numbers, where the numbers were carved into the statue.
"""
from pathlib import Path

import bpy

import surfaces
from manor_mats import Net

METAL = 1.0


class Paint(Net):
    def attr(self, name):
        a = self.node("ShaderNodeAttribute", attribute_name=name)
        return a.outputs["Fac"]

    def x(self):
        sep = self.node("ShaderNodeSeparateXYZ")
        self.nt.links.new(self.P, sep.inputs[0])
        return sep.outputs["X"]

    def cell(self, scale, feature="F1", vec=None):
        v = self.node("ShaderNodeTexVoronoi", feature=feature)
        v.inputs["Scale"].default_value = scale
        self.nt.links.new(vec if vec is not None else self.P, v.inputs["Vector"])
        return v.outputs["Distance"], v.outputs.get("Color")

    def warp(self, scale, amount):
        n = self.node("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 4.0
        self.nt.links.new(self.P, n.inputs["Vector"])
        s = self.node("ShaderNodeVectorMath", operation="SUBTRACT")
        self.nt.links.new(n.outputs["Color"], s.inputs[0])
        s.inputs[1].default_value = (0.5, 0.5, 0.5)
        m = self.node("ShaderNodeVectorMath", operation="SCALE")
        self.nt.links.new(s.outputs["Vector"], m.inputs[0])
        m.inputs["Scale"].default_value = amount
        a = self.node("ShaderNodeVectorMath", operation="ADD")
        self.nt.links.new(self.P, a.inputs[0])
        self.nt.links.new(m.outputs["Vector"], a.inputs[1])
        return a.outputs["Vector"]

    def wrapped(self, pid, metres, colour=True, which="diff"):
        """A scan laid over the body from its sides (no UVs needed), one repeat every `metres`."""
        a = surfaces.asset(pid)
        m = self.node("ShaderNodeVectorMath", operation="SCALE")
        self.nt.links.new(self.P, m.inputs[0])
        m.inputs["Scale"].default_value = 1.0 / metres
        t = self.node("ShaderNodeTexImage", projection="BOX", projection_blend=0.25)
        img = bpy.data.images.load(str(Path(a["_dir"]) / a["maps"][which]), check_existing=True)
        img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        t.image = img
        self.nt.links.new(m.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Color"]

    def occlusion(self, distance, samples=12):
        ao = self.node("ShaderNodeAmbientOcclusion", samples=samples)
        ao.inputs["Distance"].default_value = distance
        return ao.outputs["AO"]


def finish(name, recipe, shade=(0.12, 0.0), **k):
    """shade: how far (m) the baked shadow looks for what covers a spot, and the darkest it may get. (Short and
    never black on anything worn where limbs move: a shadow baked under a hanging arm stays when it lifts.)"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    n = Paint(nt)
    r = recipe(n, **k)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.name = "out"
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.name = "bsdf"
    n.put(r["color"], b.inputs["Base Color"])
    n.put(r["rough"], b.inputs["Roughness"])
    metal, flesh = r.get("metal", 0.0), r.get("flesh", 0.0)
    n.put(metal, b.inputs["Metallic"])
    if not isinstance(flesh, (int, float)) or flesh > 0:
        n.put(flesh, b.inputs["Subsurface Weight"])
        b.inputs["Subsurface Radius"].default_value = (0.012, 0.004, 0.0025)
        b.inputs["Subsurface Scale"].default_value = 1.0
    if r.get("normal") is not None:
        nt.links.new(r["normal"], b.inputs["Normal"])
    if r.get("alpha") is not None:
        n.put(r["alpha"], b.inputs["Alpha"])
        m["alpha"] = 1
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    comb = nt.nodes.new("ShaderNodeCombineColor")
    occ = n.math("MAXIMUM", n.math("MULTIPLY", n.occlusion(shade[0], 16), n.add(0.4, n.mul(n.occlusion(0.02, 12), 0.6))), shade[1])
    n.put(occ, comb.inputs["Red"])
    n.put(r["rough"], comb.inputs["Green"])
    n.put(n.math("MAXIMUM", metal, n.math("MINIMUM", flesh, 0.92)), comb.inputs["Blue"])
    for kind, src in (("color", r["color"]), ("surface", comb.outputs[0]), ("alpha", r.get("alpha"))):
        if src is None:
            continue
        e = nt.nodes.new("ShaderNodeEmission")
        e.name = f"show_{kind}"
        n.put(src, e.inputs["Color"]) if hasattr(src, "is_output") else setattr(e.inputs["Color"], "default_value", (*(src if isinstance(src, (list, tuple)) else (src,) * 3), 1))
    return m


# ── Flesh ────────────────────────────────────────────────────────────────────────
def drowned_skin(n, tone=(0.215, 0.232, 0.205), rot=(0.06, 0.088, 0.058), livor=(0.1, 0.062, 0.1)):
    """Weeks in the canal: wax and bruise, vessels gone black under the skin, whole sheets of it slipped,
    algae in the hollows, silt in every crease."""
    broad, mid, fine = n.noise(4.5, 5.0), n.noise(17.0, 6.0), n.noise(150.0, 6.0)
    col = n.mix(tone, [c * 0.62 for c in tone], n.ss(mid, 0.35, 0.7))
    col = n.mix(col, livor, n.mul(n.ss(n.add(broad, n.mul(n.sub(1.15, n.z), 0.22)), 0.5, 0.74), 0.72))     # blood settled low
    d, _ = n.cell(46.0, vec=n.warp(20.0, 0.03))
    col = n.mix(col, [c * 1.25 + 0.03 for c in tone], n.mul(n.ss(d, 0.42, 0.1), 0.3))                      # mottled like marble
    col = n.mix(col, rot, n.mul(n.ss(n.noise(3.1, 6.0, rough=0.62), 0.5, 0.7), 0.85))
    col = n.mix(col, (0.018, 0.026, 0.02), n.mul(n.ss(n.noise(3.1, 6.0, rough=0.62), 0.66, 0.8), 0.8))
    vein = n.attr("vein")
    col = n.mix(col, (0.03, 0.032, 0.05), n.mul(vein, 0.78))
    col = n.mix(col, (0.1, 0.055, 0.085), n.mul(n.attr("halo"), 0.45))                                      # (the bruise either side of each)
    col = n.mix(col, (0.028, 0.018, 0.026), n.mul(n.attr("dark"), 0.9))                                     # sockets, lips, nail beds
    slip = n.attr("slip")
    raw = n.mix((0.085, 0.022, 0.02), (0.2, 0.072, 0.055), n.noise(60.0, 6.0))
    col = n.mix(col, raw, slip)
    edge = n.attr("curl")
    col = n.mix(col, (0.4, 0.375, 0.29), n.mul(edge, 0.8))                                                  # the lifted rim, dead white
    col = n.mix(col, n.mix(col, (1.5, 1.45, 1.1), 1.0, "MULTIPLY"), n.attr("blister"))
    wound = n.attr("wound")
    meat = n.mix((0.06, 0.007, 0.007), (0.17, 0.03, 0.023), n.noise(85.0, 7.0, stretch=(1, 1, 0.25)))
    meat = n.mix(meat, (0.03, 0.008, 0.008), n.ss(wound, 0.55, 1.0))
    fat = n.mul(n.ss(wound, 0.02, 0.18), n.ss(wound, 0.42, 0.2))
    col = n.mix(col, meat, n.ss(wound, 0.08, 0.3))
    col = n.mix(col, (0.5, 0.36, 0.14), n.mul(fat, n.ss(n.noise(120.0, 3.0), 0.4, 0.6)))                    # a line of yellow fat under the rim
    blood = n.attr("blood")
    col = n.mix(col, n.mix((0.034, 0.005, 0.004), (0.012, 0.004, 0.0035), n.noise(30.0, 5.0)), n.mul(blood, 0.92))
    scalp = n.attr("scalp")
    col = n.mix(col, (0.03, 0.026, 0.02), n.mul(scalp, 0.72))
    hollow = n.sub(1.0, n.occlusion(0.012, 8))
    col = n.mix(col, (0.07, 0.06, 0.038), n.mul(n.ss(hollow, 0.12, 0.5), 0.75))                             # silt
    col = n.mix(col, (0.035, 0.07, 0.018), n.mul(n.mul(n.ss(n.noise(7.0, 6.0), 0.56, 0.7), n.ss(n.noise(90.0, 4.0), 0.4, 0.6)), 0.75))   # algae
    col = n.mix(col, [0.012, 0.012, 0.01], n.mul(n.ss(fine, 0.68, 0.8), 0.6))                               # mould, spotted
    wet = n.math("MAXIMUM", n.math("MAXIMUM", slip, n.ss(wound, 0.05, 0.2)), n.math("MAXIMUM", blood, n.ss(n.noise(9.0, 5.0), 0.52, 0.66)))
    rough = n.sub(n.add(0.5, n.mul(mid, 0.18)), n.mul(wet, 0.36))
    pores = n.add(n.mul(n.noise(900.0, 3.0), 0.5), n.mul(n.noise(320.0, 5.0), 0.8))
    nrm = n.bump(pores, 0.5, 0.0009)
    return dict(color=col, rough=rough, flesh=n.sub(0.55, n.mul(n.ss(wound, 0.1, 0.4), 0.15)), normal=nrm)


def meat(n, deep=0.0):
    """Inside a body that has been under water: muscle in strings, membranes, black in the depths."""
    fib = n.noise(70.0, 7.0, stretch=(1, 1, 0.22), vec=n.warp(14.0, 0.05))
    col = n.mix((0.03, 0.005, 0.005), (0.15, 0.033, 0.026), fib)
    col = n.mix(col, (0.36, 0.25, 0.17), n.mul(n.ss(n.noise(26.0, 6.0), 0.58, 0.7), 0.6))                   # sinew
    col = n.mix(col, (0.1, 0.12, 0.055), n.mul(n.ss(n.noise(11.0, 5.0), 0.55, 0.72), 0.6))
    occ = n.occlusion(0.05, 12)
    col = n.mix(col, (0.006, 0.003, 0.003), n.ss(occ, 0.65, 0.12))
    col = n.mix(col, (0.004, 0.002, 0.002), n.mul(n.attr("deep"), 0.93))
    return dict(color=col, rough=n.add(0.16, n.mul(n.noise(40.0, 4.0), 0.3)), flesh=0.5, normal=n.bump(fib, 0.8, 0.003))


def bowel(n):
    """Gut: grey-pink, slick, its own vessels over it, going green."""
    col = n.mix((0.2, 0.098, 0.082), (0.115, 0.066, 0.068), n.noise(22.0, 5.0))
    col = n.mix(col, (0.11, 0.125, 0.07), n.mul(n.ss(n.noise(8.0, 5.0), 0.5, 0.72), 0.75))
    v, _ = n.cell(75.0, "DISTANCE_TO_EDGE", n.warp(30.0, 0.05))
    col = n.mix(col, (0.12, 0.018, 0.024), n.mul(n.ss(v, 0.07, 0.015), 0.85))
    col = n.mix(col, (0.05, 0.007, 0.006), n.mul(n.ss(n.noise(14.0, 6.0), 0.56, 0.7), 0.85))
    col = n.mix(col, (0.03, 0.012, 0.01), n.mul(n.ss(n.occlusion(0.03, 12), 0.75, 0.25), 0.85))
    return dict(color=col, rough=n.add(0.13, n.mul(n.noise(50.0, 4.0), 0.22)), flesh=0.7, normal=n.bump(n.noise(130.0, 5.0), 0.35, 0.0015))


def bone(n):
    col = n.mix((0.27, 0.225, 0.145), (0.1, 0.07, 0.04), n.noise(24.0, 7.0, stretch=(1, 1, 0.4)))
    col = n.mix(col, (0.05, 0.009, 0.007), n.mul(n.ss(n.noise(26.0, 7.0), 0.42, 0.6), 0.85))
    col = n.mix(col, (0.05, 0.03, 0.02), n.ss(n.occlusion(0.02, 12), 0.7, 0.2))
    return dict(color=col, rough=n.add(0.3, n.mul(n.noise(60.0, 4.0), 0.25)), flesh=0.3, normal=n.bump(n.noise(240.0, 5.0, stretch=(1, 1, 0.3)), 0.4, 0.0008))


def tooth(n):
    """Teeth and the gums they stand in: brown at the root, tar between them."""
    g = n.attr("gum")
    col = n.mix((0.36, 0.3, 0.17), (0.13, 0.085, 0.035), n.ss(n.noise(90.0, 5.0), 0.35, 0.7))
    col = n.mix(col, n.mix((0.1, 0.028, 0.03), (0.035, 0.014, 0.018), n.noise(70.0, 5.0)), g)
    col = n.mix(col, (0.008, 0.005, 0.004), n.ss(n.occlusion(0.006, 12), 0.75, 0.25))
    return dict(color=col, rough=0.22, flesh=0.35, normal=n.bump(n.noise(260.0, 4.0), 0.2, 0.0005))


def healthy_tooth(n):
    g = n.attr("gum")
    col = n.mix((0.47, 0.42, 0.33), (0.36, 0.3, 0.21), n.ss(n.noise(90.0, 5.0), 0.4, 0.7))
    col = n.mix(col, (0.115, 0.045, 0.042), g)
    col = n.mix(col, (0.03, 0.014, 0.012), n.ss(n.occlusion(0.005, 12), 0.7, 0.25))
    return dict(color=col, rough=0.2, flesh=0.4, normal=n.bump(n.noise(260.0, 4.0), 0.08, 0.0004))


def wet_hair(n, color=(0.018, 0.014, 0.011)):
    return dict(color=n.mix(color, [c * 2.4 for c in color], n.mul(n.noise(220.0, 3.0), 0.6)), rough=0.28, normal=None)


def eel(n):
    """An eel: olive-black back, a dull gold flank, a white belly, all of it slime."""
    b = n.attr("belly")
    col = n.mix((0.018, 0.02, 0.012), (0.085, 0.075, 0.032), n.ss(b, 0.25, 0.55))
    col = n.mix(col, (0.26, 0.25, 0.19), n.ss(b, 0.6, 0.85))
    col = n.mix(col, n.mix(col, (0.45, 0.45, 0.4), 1.0, "MULTIPLY"), n.ss(n.noise(55.0, 6.0), 0.5, 0.66))
    col = n.mix(col, (0.003, 0.003, 0.003), n.attr("eye"))
    return dict(color=col, rough=n.add(0.1, n.mul(n.noise(80.0, 4.0), 0.12)), flesh=0.25, normal=n.bump(n.noise(500.0, 3.0), 0.15, 0.0005))


def crayfish(n):
    """The red-black crayfish that have taken over the canals."""
    col = n.mix((0.13, 0.017, 0.011), (0.03, 0.009, 0.009), n.ss(n.noise(75.0, 6.0), 0.35, 0.65))
    col = n.mix(col, (0.3, 0.075, 0.035), n.mul(n.edges(0.002), 0.6))
    col = n.mix(col, (0.09, 0.075, 0.05), n.mul(n.ss(n.noise(60.0, 5.0), 0.56, 0.7), 0.5))
    return dict(color=col, rough=0.28, flesh=0.0, normal=n.bump(n.noise(420.0, 4.0), 0.5, 0.0008))


def shell(n):
    """Zebra mussels: brown and cream in jagged bands, crusted with silt and byssus threads."""
    g = n.attr("ring")
    zig = n.add(n.mul(g, 9.0), n.mul(n.noise(260.0, 2.0), 1.6))
    band = n.ss(n.math("PINGPONG", zig, 1.0), 0.35, 0.6)
    col = n.mix((0.045, 0.028, 0.018), (0.28, 0.22, 0.13), band)
    col = n.mix(col, (0.1, 0.085, 0.06), n.mul(n.ss(n.noise(50.0, 6.0), 0.48, 0.66), 0.8))
    col = n.mix(col, (0.02, 0.016, 0.012), n.ss(n.occlusion(0.012, 12), 0.7, 0.2))
    return dict(color=col, rough=n.add(0.22, n.mul(n.noise(70.0, 5.0), 0.45)), flesh=0.0, normal=n.bump(n.math("SINE", n.mul(g, 90.0)), 0.35, 0.0005))


# ── Cloth ────────────────────────────────────────────────────────────────────────
def soaked(n, color, weave="rough_linen", repeat=0.2, value=1.0, thick=0.0012, grime=1.0, rough=0.62, sheen=0.0, seams=None, stripes=None):
    """Any cloth the canal has had: darkened by water, silt dried in its folds and thick toward its hem,
    algae, old blood round what's torn. The weave comes from a scan."""
    w = n.grey(n.wrapped(weave, repeat))
    col = n.mix([c * 0.88 for c in color], [min(1.0, c * 1.1) for c in color], n.ss(w, 0.25, 0.8))   # (the weave itself is finer than the map: hinted at)
    if stripes:
        s = n.math("PINGPONG", n.mul(n.x(), 1.0 / stripes[1]), 1.0)
        col = n.mix(col, stripes[0], n.ss(s, 0.72, 0.8))
    col = n.mix(col, [value] * 3, 1.0, "MULTIPLY")
    blot = n.ss(n.noise(5.0, 6.0, rough=0.62), 0.42, 0.68)
    col = n.mix(col, n.mix(col, (0.42, 0.37, 0.29), 1.0, "MULTIPLY"), n.mul(blot, min(1.0, 0.9 * grime)))                     # wet, then half dry, then wet
    rim = n.mul(n.ss(n.noise(5.0, 6.0, rough=0.62), 0.4, 0.44), n.ss(n.noise(5.0, 6.0, rough=0.62), 0.48, 0.44))
    col = n.mix(col, (0.12, 0.09, 0.05), n.mul(rim, 0.45 * grime))                                                  # the tide marks of drying
    fold = n.sub(1.0, n.occlusion(0.03, 12))
    silt = n.mul(n.add(n.ss(fold, 0.1, 0.55), n.mul(n.ss(n.noise(3.3, 6.0), 0.45, 0.7), 0.5)), n.ss(n.noise(28.0, 5.0), 0.25, 0.55))
    col = n.mix(col, (0.1, 0.082, 0.055), n.mul(silt, min(1.0, 0.8 * grime)))
    low = n.mul(n.ss(n.sub(1.25, n.add(n.z, n.mul(n.noise(4.0, 5.0), 0.35))), 0.0, 0.6), n.ss(n.noise(11.0, 7.0, rough=0.66), 0.36, 0.6))
    col = n.mix(col, (0.055, 0.046, 0.03), n.mul(low, min(1.0, 0.75 * grime)))                                     # it settled out of the water, thicker the lower
    col = n.mix(col, (0.04, 0.062, 0.02), n.mul(n.mul(n.ss(n.noise(6.0, 7.0), 0.55, 0.7), n.ss(n.noise(70.0, 4.0), 0.4, 0.62)), 0.7 * grime))
    worn = n.mul(n.edges(0.004), n.ss(n.noise(40.0, 4.0), 0.35, 0.6))
    col = n.mix(col, [min(1.0, c * 1.7 + 0.03) for c in color], n.mul(worn, 0.5))
    blood = n.attr("blood")
    col = n.mix(col, n.mix((0.03, 0.0055, 0.0045), (0.011, 0.005, 0.0045), n.noise(18.0, 6.0)), n.mul(blood, 0.92))
    r = n.sub(n.add(rough, n.mul(n.noise(12.0, 5.0), 0.16)), n.add(n.mul(blot, 0.22), n.mul(blood, 0.2)))
    h = w
    if seams is not None:
        line = seams(n)
        h = n.sub(h, n.mul(line, 2.5))
        col = n.mix(col, n.mix(col, (0.45, 0.45, 0.45), 1.0, "MULTIPLY"), n.mul(line, 0.7))
    return dict(color=col, rough=r, flesh=0.0, normal=n.bump(h, 0.2 if seams is None else 0.45, thick))


def leather(n, color=(0.035, 0.022, 0.015), grime=1.0):
    g = n.grey(n.wrapped("brown_leather" if (surfaces.CACHE / "brown_leather").exists() else "fabric_leather_02", 0.35))
    crack, _ = n.cell(240.0, "DISTANCE_TO_EDGE", n.warp(60.0, 0.01))
    col = n.mix([c * 0.6 for c in color], [min(1, c * 1.8) for c in color], n.ss(g, 0.2, 0.7))
    worn = n.mul(n.edges(0.004), n.ss(n.noise(22.0, 5.0), 0.38, 0.62))
    col = n.mix(col, [min(1, c * 3.6 + 0.02) for c in color], n.mul(worn, 0.75))
    mud = n.mul(n.ss(n.noise(9.0, 6.0), 0.42, 0.65), n.ss(n.sub(1.0, n.occlusion(0.02, 8)), 0.05, 0.45))
    col = n.mix(col, (0.1, 0.082, 0.058), n.mul(mud, 0.85 * grime))
    return dict(color=col, rough=n.add(0.28, n.add(n.mul(n.noise(25.0, 5.0), 0.25), n.mul(mud, 0.4))), normal=n.bump(n.sub(n.mul(g, 1.0), n.mul(n.ss(crack, 0.05, 0.0), 0.5)), 0.5, 0.0009))


def plastic(n, color, rough=0.35, grime=1.0):
    mud = n.ss(n.noise(14.0, 6.0), 0.5, 0.68)
    col = n.mix(color, (0.1, 0.085, 0.06), n.mul(mud, 0.7 * grime))
    return dict(color=col, rough=n.add(rough, n.mul(mud, 0.35)), normal=n.bump(n.noise(90.0, 4.0), 0.12, 0.0006))


def metal(n, color=(0.5, 0.49, 0.47), rough=0.3, rust=0.6):
    r = n.ss(n.noise(30.0, 7.0), 0.52, 0.68)
    col = n.mix(color, (0.13, 0.05, 0.02), n.mul(r, rust))
    return dict(color=col, rough=n.add(rough, n.mul(r, 0.4)), metal=METAL, normal=n.bump(n.noise(200.0, 5.0), 0.15, 0.0005))
