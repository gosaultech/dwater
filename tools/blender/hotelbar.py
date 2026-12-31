# damned_waters/tools/blender/hotelbar.py
# Purpose: the bar of the Hotel de IJ on the Damrak: a mahogany back bar with its mirror and its bottles, a long counter under a brass rail,
# stools; and what somebody did in there tonight: every glass in the hotel, filled to the brim with canal water and set down in rings.
#   {"type": "buffet", "size": [7.4, 3.1, 0.5]}        the back bar: cupboards, a mirror in an arcade, shelves of bottles. Faces +z
#   {"type": "toog", "size": [7.4, 1.12, 0.7]}         the counter, fielded panels to +z, a marble top, a foot rail, the beer tap, the ice bin (behind)
#   {"type": "barkruk", "size": [0.4, 0.78, 0.4]}      a stool: a leather seat on a turned brass stem
#   {"type": "glazen", "size": [4.4, 0, 3.0], "rings": 9, "gap": [a0, a1]}   the floor of them, in rings round a middle; "count": strewn in rows instead
#   {"type": "hanglamp", "size": [0.4, 0.3, 0.4], "drop": 1.2}   a green glass shade on a brass rod
#   {"type": "tweeglazen", "size": [0.4, 0.1, 0.3]}    two glasses, half full, and the key of 214 between them
#
# ELI5: a kitchen floor under a leaking roof, with a glass set down for every drop. Only there is no leak, and nobody says who set them.
import math
import random

import bpy
from mathutils import Matrix

import builders
import combino
import kit
import manor
import manor_mats
import street

M = builders.material
HOUT = {"manor": "wood", "ph": "dark_wood", "tint": [0.62, 0.33, 0.2], "gloss": 0.75, "scale": 0.8, "rot": 1.5708, "bevel": 0.0}
MESSING = {"color": [0.58, 0.38, 0.13], "rough": 0.22, "metal": 1.0, "noise": 0.5, "grime": 0.5, "silt": 0.4, "bevel": 0.0}
STEEN = {"manor": "marble", "color": [0.022, 0.05, 0.036], "vein": [0.34, 0.42, 0.34], "veins": 0.55, "rough": 0.1}

# (each kind of glass: its outside from the foot up, its inside from the brim down, how high the water stands)
GLAS = {
    "tumbler": ([(0.0, 0.0), (0.033, 0.0), (0.0355, 0.004), (0.041, 0.092)], [(0.0392, 0.092), (0.034, 0.016), (0.0, 0.013)], 0.0885),
    "bier": ([(0.0, 0.0), (0.026, 0.0), (0.028, 0.004), (0.036, 0.148)], [(0.0342, 0.148), (0.0265, 0.018), (0.0, 0.015)], 0.144),
    "wijn": ([(0.0, 0.0), (0.034, 0.0), (0.034, 0.002), (0.008, 0.009), (0.0042, 0.02), (0.004, 0.085), (0.012, 0.094), (0.034, 0.118), (0.0405, 0.146), (0.036, 0.195)], [(0.0347, 0.195), (0.039, 0.146), (0.0325, 0.12), (0.011, 0.097), (0.0, 0.0945)], 0.191),
    "borrel": ([(0.0, 0.0), (0.019, 0.0), (0.02, 0.003), (0.024, 0.058)], [(0.0226, 0.058), (0.0185, 0.012), (0.0, 0.01)], 0.0555),
    "coupe": ([(0.0, 0.0), (0.032, 0.0), (0.033, 0.003), (0.006, 0.008), (0.0035, 0.02), (0.0035, 0.075), (0.012, 0.083), (0.036, 0.094), (0.047, 0.108), (0.049, 0.122)], [(0.0475, 0.122), (0.045, 0.109), (0.034, 0.097), (0.0, 0.088)], 0.119),
}


def grachtglas(n, out, k):
    """Glass, or what's in it. You see through it, its edges dark and its flanks bright; what it holds catches a lamp behind it and glows ("milk":
    how much). Straight through rather than bent: a thousand of them bend a ray more often than it lives."""
    nt, c, milk = n.nt, k.get("color", [0.94, 0.96, 0.95]), k.get("milk", 0.0)
    tr, gl, tl, m0, m1 = n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeBsdfGlossy"), n.node("ShaderNodeBsdfTranslucent"), n.node("ShaderNodeMixShader"), n.node("ShaderNodeMixShader")
    lw, fr = n.node("ShaderNodeLayerWeight"), n.node("ShaderNodeFresnel")
    ior = k.get("ior", 1.45)
    lw.inputs["Blend"].default_value = 0.4                   # (seen from inside, a skin would mirror all it meets at a slant: each glass then held an egg of light)
    n.put(n.add(ior, n.mul(1 / ior - ior, n.node("ShaderNodeNewGeometry").outputs["Backfacing"])), fr.inputs["IOR"])
    rim = n.ss(lw.outputs["Facing"], 0.45, 0.98)
    n.put(n.mix(c, [v * 0.35 for v in c], rim), tr.inputs["Color"])
    tl.inputs["Color"].default_value = (*[min(1.0, v * 1.15) for v in c], 1)
    gl.inputs["Roughness"].default_value = 0.03
    m0.inputs[0].default_value = milk
    nt.links.new(tr.outputs[0], m0.inputs[1])
    nt.links.new(tl.outputs[0], m0.inputs[2])
    n.put(n.math("MINIMUM", n.add(n.mul(fr.outputs[0], 1.2), 0.03), 0.8), m1.inputs[0])
    nt.links.new(m0.outputs[0], m1.inputs[1])
    nt.links.new(gl.outputs[0], m1.inputs[2])
    nt.links.new(m1.outputs[0], out.inputs["Surface"])
    return m1


manor_mats.RECIPES["grachtglas"] = grachtglas
manor_mats.WEAR["grachtglas"] = {"bevel": 0.0, "grime": 0.0, "silt": 0.0}


# ── The glasses ───────────────────────────────────────────────────────────────────
_KINDS = {}


def kinds():
    """Each kind of glass as two meshes, glass and water, to be stood about a thousand times over."""
    if _KINDS and all(m.name in bpy.data.meshes for pair in _KINDS.values() for m in pair):
        return _KINDS
    glass, water = M({"manor": "grachtglas"}), M({"manor": "grachtglas", "color": [0.66, 0.76, 0.6], "ior": 1.33, "milk": 0.12})
    for name, (outer, inner, level) in GLAS.items():
        a = kit.lathe(None, "glas", outer + inner, glass, (0, 0, 0), 28)
        r_at = next(r0 + (r1 - r0) * (level - y0) / (y1 - y0) for (r0, y0), (r1, y1) in zip(inner, inner[1:]) if y1 <= level <= y0)
        b = kit.lathe(None, "water", [(0.0, inner[-1][1] + 0.0004)] + [(r - 0.0004, y + 0.0004) for r, y in reversed(inner[1:-1])] + [(r_at - 0.0004, level), (0.0, level - 0.0006)], water, (0, 0, 0), 28)
        _KINDS[name] = (a.data, b.data)
        for ob in (a, b):
            bpy.data.objects.remove(ob)
    return _KINDS


def zet(root, name, x, y, z, r, empty=False, lean=0.0):
    """One glass down on its foot (or, `lean`, on its side)."""
    for i, me in enumerate(kinds()[name]):
        if empty and i:
            continue
        ob = bpy.data.objects.new("glas" if i == 0 else "grachtwater", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent, ob.location = root, builders.g2b((x, y, z))
        ob.rotation_euler = (math.radians(lean), 0, r.uniform(0, 6.28))


def glazen(root, p, w, h, d):
    """Rings of them round a middle, an arm's length kept open where whoever did it walked out backwards; a few gone over."""
    s = bpy.context.scene.cycles                             # (a look across them goes through a hundred skins of glass; at the eighth it would turn black)
    s.transparent_max_bounces = max(s.transparent_max_bounces, 96)
    r, mix = random.Random(p.get("seed", 4)), p.get("mix", ["tumbler", "bier", "wijn", "wijn", "tumbler", "coupe", "borrel"])
    if p.get("count"):                                       # (in rows: a table or a counter covered)
        nx = max(1, int(round(math.sqrt(p["count"] * w / max(d, 0.05)))))
        nz = max(1, int(round(p["count"] / nx)))
        for i in range(nx):
            for j in range(nz):
                x, z = -w / 2 + w * (i + 0.5) / nx + r.gauss(0, 0.006), -d / 2 + d * (j + 0.5) / nz + r.gauss(0, 0.006)
                if p.get("round") and (x / (w / 2)) ** 2 + (z / (d / 2)) ** 2 > 0.98 or r.random() < p.get("gone", 0.04):
                    continue
                zet(root, r.choice(mix), x, h, z, r)
        return
    n, (g0, g1) = p.get("rings", 9), (math.radians(v) for v in p.get("gap", [-14, 14]))
    for k in range(n):
        t = (k + 1) / n
        a, b = w / 2 * t, d / 2 * t
        around = 2 * math.pi * math.sqrt((a * a + b * b) / 2)
        m, name = max(5, int(around / p.get("step", 0.135))), mix[k % len(mix)]
        for i in range(m):
            q = 2 * math.pi * (i + 0.5 * (k % 2)) / m + r.gauss(0, 0.004)
            if g0 < (q + math.pi) % (2 * math.pi) - math.pi < g1 or r.random() < 0.012:
                continue
            zet(root, name if r.random() < 0.9 else r.choice(mix), a * math.cos(q) + r.gauss(0, 0.006), h, b * math.sin(q) + r.gauss(0, 0.006), r)


def tweeglazen(root, p, w, h, d):
    """Two whisky glasses, half full of whisky, on their mats; a key with a brass pear between them, 214 cut in it."""
    whisky, mat, brass = M({"manor": "grachtglas", "color": [0.85, 0.42, 0.08], "ior": 1.35, "milk": 0.25}), M({"color": [0.42, 0.36, 0.25], "rough": 0.9, "noise": 0.4, "bevel": 0.0}), M(MESSING)
    r = random.Random(1)
    for s in (-1, 1):
        kit.lathe(root, "viltje", [(0.0, 0.0), (0.047, 0.0), (0.047, 0.0015), (0.0, 0.0015)], mat, (s * w / 2, 0, 0.03 * s), 32)
        zet(root, "tumbler", s * w / 2, 0.0016, 0.03 * s, r, empty=True)
        kit.lathe(root, "whisky", [(0.0, 0.0136), (0.0336, 0.0166), (0.0364, 0.046), (0.0, 0.0455)], whisky, (s * w / 2, 0.0016, 0.03 * s), 28)
    kit.lathe(root, "peer", [(0.0, -0.05), (0.012, -0.045), (0.022, -0.02), (0.02, 0.005), (0.009, 0.03), (0.007, 0.04), (0.0, 0.042)], brass, (0, 0, 0), 24).matrix_basis = Matrix.Translation(builders.g2b((0.0, 0.021, 0.03))) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(0.5, 4, "Y")
    manor.tube([(0.024 + 0.014 * math.cos(q), 0.012, -0.03 + 0.014 * math.sin(q)) for q in (2 * math.pi * i / 16 for i in range(17))], 0.0018, brass, 6, "ring").parent = root
    manor.tube([(0.035, 0.006, -0.036), (0.085, 0.004, -0.06)], 0.0028, brass, 8, "sleutel").parent = root
    kit.soft(root, "baard", (0.08, 0.005, -0.049), (0.012, 0.003, 0.016), brass, 0.0005, 1)
    street.text(root, "214", (0.0, 0.0432, 0.03), 0.014, M({"color": [0.02, 0.015, 0.01], "rough": 0.6, "bevel": 0.0}), "DejaVuSerif-Bold.ttf", 0.0004).rotation_euler = (0, 0, 0)


# ── The bar ───────────────────────────────────────────────────────────────────────
DRANK = [([0.05, 0.2, 0.06], 0), ([0.62, 0.27, 0.04], 1), ([0.8, 0.82, 0.78], 1), ([0.42, 0.05, 0.03], 0), ([0.05, 0.1, 0.26], 2), ([0.72, 0.5, 0.1], 1), ([0.04, 0.09, 0.05], 0), ([0.5, 0.2, 0.04], 2)]
VORM = [[(0.0, 0.0), (0.037, 0.0), (0.0385, 0.004), (0.0385, 0.17), (0.034, 0.2), (0.0155, 0.235), (0.0145, 0.29), (0.0165, 0.292), (0.0165, 0.302), (0.0, 0.302)],
        [(0.0, 0.0), (0.043, 0.0), (0.045, 0.005), (0.045, 0.15), (0.04, 0.175), (0.018, 0.192), (0.015, 0.24), (0.018, 0.242), (0.018, 0.256), (0.0, 0.256)],
        [(0.0, 0.0), (0.04, 0.0), (0.05, 0.03), (0.052, 0.08), (0.04, 0.13), (0.018, 0.165), (0.014, 0.25), (0.019, 0.252), (0.019, 0.275), (0.0, 0.28)]]


def fles(root, r, x, y, z, lib={}):
    """A bottle off the shelf: glass of its own colour, a paper label, a cap."""
    i = r.randrange(len(DRANK))
    col, form = DRANK[i]
    if i not in lib or any(m.name not in bpy.data.meshes for m in lib[i]):
        prof, R = VORM[form], max(q for q, _ in VORM[form])
        obs = [kit.lathe(None, "fles", prof, combino._glass("drank_%d" % i, col, 0.12), (0, 0, 0), 24),
               kit.lathe(None, "etiket", [(R * 1.012, 0.045), (R * 1.012, 0.125)], M({"color": [[0.42, 0.38, 0.28], [0.05, 0.04, 0.035], [0.3, 0.03, 0.02]][i % 3], "color2": [0.2, 0.16, 0.09], "rough": 0.6, "noise": 0.5, "noise_scale": 60.0, "bevel": 0.0}), (0, 0, 0), 24),
               kit.lathe(None, "dop", [(0.017, prof[-1][1] - 0.035), (0.0195, prof[-1][1] - 0.035), (0.0195, prof[-1][1] + 0.002), (0.0, prof[-1][1] + 0.003)], M({"color": [[0.4, 0.27, 0.08], [0.02, 0.02, 0.02], [0.25, 0.02, 0.015]][(i + 1) % 3], "rough": 0.35, "metal": 0.4, "bevel": 0.0}), (0, 0, 0), 18)]
        lib[i] = [o.data for o in obs]
        for o in obs:
            bpy.data.objects.remove(o)
    k = r.uniform(0.94, 1.1)
    for me in lib[i]:
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent, ob.location, ob.scale, ob.rotation_euler = root, builders.g2b((x, y, z)), (1, 1, k), (0, 0, r.uniform(-0.5, 0.5))


def buffet(root, p, w, h, d):
    r, wood, brass, stone = random.Random(p.get("seed", 6)), M(HOUT), M(MESSING), M(STEEN)
    spiegel = M({"color": [0.56, 0.55, 0.5], "color2": [0.3, 0.27, 0.21], "rough": 0.045, "metal": 1.0, "noise": 0.35, "noise_scale": 2.2, "bevel": 0.0})
    at = lambda u, v, q: (u, v, q)
    bays, base = p.get("bays", 5), 0.96
    kit.soft(root, "kast", (0, base / 2, d / 2), (w, base, d), wood, 0.006, 2)
    kit.soft(root, "kastblad", (0, base + 0.02, d / 2 + 0.02), (w + 0.04, 0.04, d + 0.06), stone, 0.012, 3)
    b = w / bays
    for i in range(bays):
        u0, u1 = -w / 2 + b * i, -w / 2 + b * (i + 1)
        for a, c in ((u0 + 0.06, (u0 + u1) / 2 - 0.008), ((u0 + u1) / 2 + 0.008, u1 - 0.06)):
            manor.rings(lambda u, v, q: (u, v, d + q), a, c, 0.12, base - 0.05, [(0.0, 0.0), (0.0, 0.018), (0.05, 0.02), (0.065, 0.006), (0.08, 0.006), (0.1, 0.016)], wood, "deurtje", root)
        for s in (-1, 1):
            kit.lathe(root, "knop", [(0.0, 0.0), (0.008, 0.0), (0.014, 0.012), (0.011, 0.02), (0.0, 0.023)], brass, (0, 0, 0), 14).matrix_basis = Matrix.Translation(builders.g2b(((u0 + u1) / 2 + 0.045 * s, 0.6, d + 0.018))) @ Matrix.Rotation(math.radians(90), 4, "X")
        # the mirror, under its arch
        spring, rad = h - 0.72 - (b / 2 - 0.1) * 0.45, b / 2 - 0.1
        kit.mesh("spiegel", [(u0, base + 0.04, 0.02), (u1, base + 0.04, 0.02), (u1, h - 0.4, 0.02), (u0, h - 0.4, 0.02)], [(0, 1, 2, 3)], spiegel, root)
        m, top = (u0 + u1) / 2, h - 0.42
        arc = [(m + rad * math.cos(q), spring + rad * 0.45 * math.sin(q)) for q in (math.pi * j / 20 for j in range(21))]
        V = [(x, y, z) for x, y in arc for z in (0.03, 0.1)] + [(x, top, 0.1) for x, _ in arc]
        manor.fab("zwikken", V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(20)] + [(2 * j + 1, 42 + j, 43 + j, 2 * j + 3) for j in range(20)], wood, root, 40)
        manor.tube([(x, y, 0.1) for x, y in arc], 0.012, brass, 8, "bies").parent = root
        kit.soft(root, "sluitsteen", (m, spring + rad * 0.45 + 0.05, 0.12), (0.12, 0.2, 0.08), wood, 0.02, 3)
        for v in p.get("shelves", (1.42, 1.86)):
            kit.soft(root, "plank", (m, v, 0.16), (b - 0.16, 0.022, 0.24), wood, 0.004, 2)
            manor.tube([(u0 + 0.08, v + 0.045, 0.275), (u1 - 0.08, v + 0.045, 0.275)], 0.004, brass, 6, "randje").parent = root
        for v in (base + 0.04, *[q + 0.011 for q in p.get("shelves", (1.42, 1.86))]):
            u = u0 + 0.16
            while u < u1 - 0.14:
                if r.random() > p.get("gaps", 0.14):
                    fles(root, r, u, v, 0.16 + r.uniform(-0.03, 0.03))
                u += r.uniform(0.09, 0.125)
    for i in range(bays + 1):                                # turned columns between the bays
        u = -w / 2 + b * i
        kit.soft(root, "stijl", (u, (base + h - 0.4) / 2 + 0.02, 0.05), (0.16, h - 0.4 - base, 0.1), wood, 0.004, 2)
        kit.lathe(root, "zuil", [(0.0, 0.0), (0.06, 0.0), (0.06, 0.05), (0.04, 0.07), (0.052, 0.12), (0.036, 0.17), (0.042, 0.55), (0.036, 0.95), (0.05, 1.0), (0.034, 1.03), (0.034, h - 1.72), (0.058, h - 1.64), (0.062, h - 1.58), (0.0, h - 1.58)], wood, (u, base + 0.04, 0.17), 24)
        for y in (0.6, h - 1.75):
            kit.lathe(root, "ringetje", [(0.043, 0.0), (0.047, 0.006), (0.043, 0.012)], brass, (u, base + y, 0.17), 20, caps=False)
    kit.soft(root, "architraaf", (0, h - 0.36, 0.14), (w + 0.1, 0.2, 0.28), wood, 0.006, 2)
    manor.run(lambda u, v, q: (u, v, 0.28 + q), -w / 2 - 0.1, w / 2 + 0.1, h - 0.28, [(0.0, 0.0), (0.02, 0.0), (0.04, 0.05), (0.09, 0.09), (0.13, 0.16), (0.15, 0.2), (0.15, 0.25), (0.0, 0.26)], wood, "kroonlijst", root)
    street.text(root, p.get("name", "HOTEL DE IJ"), (0, h - 0.355, 0.285), 0.105, brass, "DejaVuSerif-Bold.ttf", 0.006)


def toog(root, p, w, h, d):
    wood, brass, stone, steel = M(HOUT), M(MESSING), M(STEEN), M({"color": [0.4, 0.41, 0.42], "rough": 0.25, "metal": 0.95, "noise": 0.4, "grime": 0.6, "bevel": 0.0})
    face = lambda u, v, q: (u, v, d / 2 - 0.06 + q)
    kit.soft(root, "romp", (0, (h - 0.05) / 2, 0), (w - 0.06, h - 0.05, d - 0.12), wood, 0.012, 3)
    n = int(round(w / 0.92))
    for i in range(n):
        a, b = -w / 2 + 0.03 + (w - 0.06) * i / n, -w / 2 + 0.03 + (w - 0.06) * (i + 1) / n
        manor.rings(face, a + 0.09, b - 0.09, 0.27, h - 0.2, [(0.0, 0.0), (0.0, 0.022), (0.02, 0.03), (0.045, 0.022), (0.06, 0.004), (0.1, 0.004), (0.15, 0.02)], wood, "paneel", root, dome=0.0)
    for i in range(n + 1):                                   # a scrolled bracket under the top between each two panels
        u = -w / 2 + 0.03 + (w - 0.06) * i / n
        kit.soft(root, "pilaster", (u, (h + 0.05) / 2 - 0.02, d / 2 - 0.045), (0.1, h - 0.27, 0.05), wood, 0.008, 3)
        prof = [(0.0, 0.0), (0.03, 0.02), (0.045, 0.07), (0.035, 0.12), (0.05, 0.17), (0.11, 0.21), (0.13, 0.25), (0.0, 0.25)]
        kit.prism(root, "console", prof, 0.075, wood, ((u - 0.0375, h - 0.31, d / 2 - 0.03), (0, 0, 1), (0, 1, 0), (1, 0, 0)))
    manor.run(face, -w / 2 + 0.03, w / 2 - 0.03, 0.0, [(0.0, 0.0), (0.05, 0.0), (0.05, 0.14), (0.035, 0.17), (0.0, 0.19)], stone, "voet", root)
    kit.soft(root, "blad", (0, h - 0.022, 0.03), (w + 0.05, 0.045, d + 0.14), stone, 0.017, 4)
    manor.tube([(-w / 2 + 0.1, 0.17, d / 2 + 0.13), (w / 2 - 0.1, 0.17, d / 2 + 0.13)], 0.022, brass, 14, "voetstang").parent = root
    for i in range(n + 1):
        u = max(-w / 2 + 0.16, min(w / 2 - 0.16, -w / 2 + 0.03 + (w - 0.06) * i / n))
        manor.tube([(u, 0.0, d / 2 + 0.13), (u, 0.17, d / 2 + 0.13)], 0.013, brass, 10, "steun").parent = root
        kit.lathe(root, "voetje", [(0.0, 0.0), (0.035, 0.0), (0.03, 0.012), (0.014, 0.02)], brass, (u, 0, d / 2 + 0.13), 18)
        kit.lathe(root, "kogel", [(0.0, -0.032), (0.022, -0.022), (0.031, 0.0), (0.022, 0.022), (0.0, 0.032)], brass, (u, 0.17, d / 2 + 0.13), 16)
    tx = p.get("tap", 1.2)                                   # the beer column: brass, three taps, an enamel lens on each
    kit.lathe(root, "tapzuil", [(0.0, 0.0), (0.09, 0.0), (0.09, 0.015), (0.055, 0.03), (0.045, 0.06), (0.045, 0.3), (0.06, 0.33), (0.06, 0.35), (0.0, 0.36)], brass, (tx, h, -0.05), 32)
    manor.tube([(tx - 0.28, h + 0.4, -0.05), (tx + 0.28, h + 0.4, -0.05)], 0.042, brass, 20, "tapbalk").parent = root
    for s in (-1, 0, 1):
        x = tx + 0.2 * s
        manor.tube([(x, h + 0.4, -0.09), (x, h + 0.4, -0.16), (x, h + 0.37, -0.19), (x, h + 0.3, -0.195)], 0.011, brass, 10, "tap").parent = root
        kit.lathe(root, "hendel", [(0.0, 0.0), (0.008, 0.0), (0.009, 0.05), (0.017, 0.11), (0.013, 0.15), (0.0, 0.158)], M({"color": [0.02, 0.018, 0.016], "rough": 0.2, "bevel": 0.0}), (x, h + 0.42, -0.12), 16)
        kit.lathe(root, "lens", [(0.0, 0.0), (0.034, 0.0), (0.034, 0.008), (0.0, 0.014)], M({"color": [[0.3, 0.02, 0.015], [0.02, 0.08, 0.04], [0.42, 0.3, 0.06]][s + 1], "rough": 0.12, "bevel": 0.0}), (0, 0, 0), 24).matrix_basis = Matrix.Translation(builders.g2b((x, h + 0.4, -0.006))) @ Matrix.Rotation(math.radians(90), 4, "X")
    ix = p.get("ice", 2.3)                                   # behind it: the steel shelf, the ice bin with its lid off, the holster
    kit.soft(root, "werkblad", (0, h - 0.24, -d / 2 - 0.02), (w - 0.1, 0.03, 0.2), steel, 0.006, 2)
    for a, b, c, e in ((-0.2, 0.0, 0.012, 0.36), (0.2, 0.0, 0.012, 0.36), (0.0, -0.17, 0.4, 0.012), (0.0, 0.17, 0.4, 0.012)):
        kit.soft(root, "ijsbak", (ix + a, h - 0.32, -d / 2 - 0.2 + b), (c, 0.2, e), steel, 0.003, 2)
    kit.soft(root, "ijsbodem", (ix, h - 0.4, -d / 2 - 0.2), (0.39, 0.012, 0.34), steel, 0.002, 1)
    rr, ice = random.Random(9), M({"manor": "grachtglas", "color": [0.86, 0.94, 0.97], "ior": 1.31, "milk": 0.4})
    for _ in range(46):
        q = kit.soft(root, "ijs", (ix + rr.uniform(-0.16, 0.16), h - 0.375 + rr.uniform(0, 0.08), -d / 2 - 0.2 + rr.uniform(-0.13, 0.13)), (0.034, 0.03, 0.034), ice, 0.006, 2)
        q.rotation_euler = (rr.uniform(0, 3), rr.uniform(0, 3), rr.uniform(0, 3))


def barkruk(root, p, w, h, d):
    leer, brass = M({"color": [0.09, 0.018, 0.014], "color2": [0.055, 0.012, 0.01], "rough": 0.38, "noise": 0.6, "grime": 0.6, "silt": 0.5, "bevel": 0.0}), M(MESSING)
    kit.lathe(root, "voet", [(0.0, 0.0), (0.2, 0.0), (0.205, 0.012), (0.18, 0.026), (0.06, 0.045), (0.032, 0.07), (0.026, 0.12), (0.026, h - 0.14), (0.05, h - 0.11), (0.12, h - 0.095), (0.0, h - 0.09)], brass, (0, 0, 0), 32)
    kit.lathe(root, "zitting", [(0.0, h - 0.1), (0.165, h - 0.1), (0.182, h - 0.085), (0.187, h - 0.05), (0.176, h - 0.018), (0.13, h - 0.002), (0.0, h)], leer, (0, 0, 0), 36)
    kit.lathe(root, "bies", [(0.184, h - 0.098), (0.19, h - 0.092), (0.186, h - 0.084)], brass, (0, 0, 0), 36, caps=False)
    manor.tube([(0.135 * math.cos(q), 0.27, 0.135 * math.sin(q)) for q in (2 * math.pi * i / 28 for i in range(29))], 0.009, brass, 8, "voetring").parent = root
    for i in range(3):
        q = 2 * math.pi * i / 3
        manor.tube([(0.025 * math.cos(q), 0.27, 0.025 * math.sin(q)), (0.135 * math.cos(q), 0.27, 0.135 * math.sin(q))], 0.006, brass, 6, "spaak").parent = root


def hanglamp(root, p, w, h, d):
    """A bar's shade: green glass, white inside, on a rod from the ceiling. "on": its bulb burns (the light itself is the room's)."""
    brass, green, white = M(MESSING), M({"color": [0.012, 0.075, 0.04], "rough": 0.08, "noise": 0.2, "grime": 0.4, "bevel": 0.0}), M({"color": [0.6, 0.56, 0.46], "rough": 0.3, "bevel": 0.0})
    R = w / 2
    kit.lathe(root, "kap", [(0.03, h), (0.05, h - 0.01), (R * 0.5, h * 0.72), (R * 0.85, h * 0.34), (R, 0.02), (R + 0.004, 0.0)], green, (0, 0, 0), 48, caps=False)
    kit.lathe(root, "binnenkap", [(R - 0.002, 0.002), (R - 0.008, 0.022), (R * 0.83, h * 0.32), (R * 0.48, h * 0.69), (0.04, h - 0.03)], white, (0, 0, 0), 48, caps=False)
    kit.lathe(root, "rand", [(R - 0.004, -0.004), (R + 0.007, -0.002), (R + 0.007, 0.01), (R - 0.004, 0.008)], brass, (0, 0, 0), 48, caps=False)
    manor.tube([(0, h - 0.02, 0), (0, h + p.get("drop", 1.2), 0)], 0.008, brass, 10, "roede").parent = root
    kit.lathe(root, "dop", [(0.0, h + 0.05), (0.02, h + 0.045), (0.036, h), (0.034, h - 0.02), (0.0, h - 0.02)], brass, (0, 0, 0), 24)
    kit.lathe(root, "rozet", [(0.0, 0.0), (0.055, 0.0), (0.05, -0.02), (0.015, -0.04)], brass, (0, h + p.get("drop", 1.2), 0), 24)
    glow = builders.emissive("hanglamp_peer", (1.0, 0.72, 0.4), 38.0) if p.get("on") else white
    kit.lathe(root, "peer", [(0.0, h * 0.28), (0.02, h * 0.3), (0.03, h * 0.42), (0.024, h * 0.56), (0.013, h * 0.72), (0.0, h * 0.74)], glow, (0, 0, 0), 20)


kit.PROPS.update({f.__name__: f for f in (buffet, toog, barkruk, glazen, hanglamp, tweeglazen)})
