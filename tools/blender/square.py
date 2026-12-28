# damned_waters/tools/blender/square.py
# Purpose: what Rembrandtplein is made of besides its fronts, its tram and its hole (kuil.py): the police car, the
# crowd barriers the evacuation was queued up behind, and a birthday in a café window.
#   {"type": "politieauto", "pos": .., "yaw": .., "roll": .., "size": [4.6, 1.5, 1.8]}            the police car that went in
#   {"type": "hek", "pos": .., "yaw": .., "size": [7.5, 1.1, 0.5], "down": [1]}                   barriers, hooked end to end
#   feest(root, ...)   the birthday: gevel.inside() lays it when a shop has "party"
#
# ELI5: the square's props box.
import math
import random

import bpy
import numpy as np
from mathutils import noise

import builders
import hero_props
import kit
import manor
import manor_mats
import street


# ── The police car ───────────────────────────────────────────────────────────────
def politieauto(root, p, w, h, d):
    """The police car, a scanned wreck given the force's stripes under its own dirt, a real light bar and headlamps that
    never went out. (Its nose along +x. "power": the blue light; "head": the lamps.)"""
    import hero_props
    ob = hero_props.place(root, "politie_v70")
    ob.data = ob.data.copy()
    V = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)
    roof = lambda x, z, q=0.12: float(np.quantile(V[(abs(V[:, 0] - x) < q) & (abs(V[:, 1] + z) < q)][:, 2], 0.995))
    for s in ob.material_slots:
        if s.material:
            m = s.material = s.material.copy()
            m.name = "politie_" + m.name
            stripes(m, root)
    base = builders.material({"color": [0.012, 0.012, 0.013], "rough": 0.4, "noise": 0.3, "grime": 0.6, "silt": 0.0, "bevel": 0.0})
    x, blue = p.get("bar_at", -0.05), (0.02, 0.12, 1.0)
    y = roof(x, 0.0) + 0.05
    e = builders.empty_at("balk", (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b((x, y, 0))
    for z in (-0.36, 0.36):
        kit.soft(e, "bar_foot", (0, -0.03, z), (0.09, 0.07, 0.05), base, 0.01, 2)
    kit.soft(e, "bar", (0, 0.012, 0), (0.25, 0.03, 1.02), base, 0.012, 3)
    kit.soft(e, "bar_top", (0, 0.082, 0), (0.22, 0.014, 1.0), base, 0.007, 2)
    lens = builders.material({"color": [0.004, 0.02, 0.16], "rough": 0.12, "noise": 0.2, "silt": 0.0, "bevel": 0.0})
    for k in range(10):                                                  # half of it bright: it was photographed mid-turn
        z = -0.45 + 0.9 * (k + 0.5) / 10
        kit.soft(e, "bar_lens", (0, 0.05, z), (0.235, 0.048, 0.086), builders.emissive("politie_blauw", blue, 34.0) if k in (0, 1, 2, 7, 8) else lens, 0.012, 3)
    for z in (-0.36, 0.36):
        o = street.area_light(e, (0, 0.16, z), 0.3, 0.3, p.get("power", 160.0) * 0.5, blue, "zwaailicht")
        o.data.type, o.data.shadow_soft_size = "POINT", 0.06
    front = float(np.quantile(V[:, 0], 0.998))
    for z in (-0.56, 0.56) if p.get("head", 900.0) else ():
        near = V[(abs(V[:, 1] + z) < 0.12) & (abs(V[:, 2] - 0.62) < 0.1)]
        fx = float(np.quantile(near[:, 0], 0.97)) if len(near) > 20 else front - 0.1
        o = kit.lathe(e, "koplamp", [(0.0, 0.0), (0.06, 0.0), (0.075, 0.012), (0.0, 0.03)], builders.emissive("politie_koplamp", (1.0, 0.93, 0.8), 160.0), (0, 0, 0), 24)
        o.parent, o.location, o.rotation_euler = root, (fx - 0.05, -z, 0.62), (0, math.radians(90), 0)
        ld = bpy.data.lights.new("koplamp", "SPOT")
        ld.energy, ld.color, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = p.get("head", 900.0), (1.0, 0.93, 0.8), math.radians(54), 0.55, 0.05
        o = bpy.data.objects.new("koplamp", ld)
        bpy.context.scene.collection.objects.link(o)
        o.parent, o.location, o.rotation_euler = root, (fx + 0.05, -z, 0.62), (math.radians(90), 0, math.radians(-90))


def stripes(m, root):
    """The police's slanting red and blue on the flanks of a scanned car, and its word on the doors: painted under the
    dirt that is already on it (they take the scan's own light and shade)."""
    b = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None)
    if b is None or not b.inputs["Base Color"].is_linked:
        return
    n = manor_mats.Net(m.node_tree)

    def node_grey(v):
        c = n.node("ShaderNodeCombineColor")
        for q in ("Red", "Green", "Blue"):
            n.put(v, c.inputs[q])
        return c.outputs[0]
    n.node_grey = node_grey
    tc = n.node("ShaderNodeTexCoord")
    tc.object = root
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["Object"], sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Z"]
    geo = n.node("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
    n.nt.links.new(n.N, geo.inputs[0])
    ns = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(geo.outputs[0], ns.inputs[0])
    flank = n.mul(n.ss(n.math("ABSOLUTE", ns.outputs["Y"]), 0.7, 0.8), n.mul(n.mul(n.ss(y, 0.34, 0.36), n.ss(y, 0.93, 0.91)), n.mul(n.ss(x, 1.62, 1.6), n.ss(x, -2.02, -2.0))))
    t = n.math("FRACT", n.math("DIVIDE", n.add(x, n.mul(y, 0.9)), 0.92))
    blue_, red_ = n.mul(n.ss(t, 0.0, 0.01), n.ss(t, 0.34, 0.33)), n.mul(n.ss(t, 0.46, 0.47), n.ss(t, 0.76, 0.75))
    door = n.mul(n.ss(n.math("ABSOLUTE", n.add(x, 0.05)), 0.66, 0.64), 1.0)      # (clear round the word)
    old = b.inputs["Base Color"].links[0].from_socket
    rgb = n.node("ShaderNodeSeparateColor")                # (it was photographed in light blue: its paint made white)
    n.nt.links.new(old, rgb.inputs["Color"])
    blue = n.ss(n.math("DIVIDE", n.sub(rgb.outputs["Blue"], rgb.outputs["Red"]), n.add(rgb.outputs["Blue"], 0.02)), 0.16, 0.34)
    white = n.mul(n.grey(old), 1.35)
    old = n.mix(old, n.node_grey(white), blue)
    lum = n.math("MINIMUM", n.mul(n.grey(old), 2.6), 1.0)
    col = n.mix(old, n.mix((0, 0, 0), (0.012, 0.05, 0.34), lum), n.mul(n.mul(flank, blue_), n.mul(n.sub(1.0, door), 0.92)))
    col = n.mix(col, n.mix((0, 0, 0), (0.42, 0.012, 0.01), lum), n.mul(n.mul(flank, red_), n.mul(n.sub(1.0, door), 0.92)))
    f = manor_mats.ART / "politie.png"
    if f.exists():
        side = n.node("ShaderNodeMath", operation="SIGN")
        n.nt.links.new(ns.outputs["Y"], side.inputs[0])
        cb = n.node("ShaderNodeCombineXYZ")                # (read from left to right on both sides)
        n.put(n.add(0.5, n.mul(n.mul(n.add(x, 0.05), side.outputs[0]), -1 / 1.2)), cb.inputs["X"])
        n.put(n.math("DIVIDE", n.sub(y, 0.56), 0.24), cb.inputs["Y"])
        word = n.grey(n.image(f, cb.outputs[0], False, ext="CLIP"))
        col = n.mix(col, n.mix((0, 0, 0), (0.012, 0.05, 0.34), lum), n.mul(n.mul(word, flank), 0.95))
    n.put(col, b.inputs["Base Color"])


# ── The barriers ──────────────────────────────────────────────────────────────────
def hek(root, p, w, h, d):
    """Dranghekken: galvanised tube, corners bent and not welded, two flat feet each, hooked end to end. "down": which
    of them lie on their faces."""
    r = random.Random("%s hek" % p["pos"])
    zinc = builders.material({"color": [0.3, 0.31, 0.31], "color2": [0.2, 0.21, 0.21], "rough": 0.42, "metal": 0.85, "noise": 0.9, "noise_scale": 30.0, "grime": 0.9, "streaks": 0.3, "rust": 0.35, "silt": 0.7, "bevel": 0.0})
    n = max(1, round(w / 2.5))
    span, down = w / n, set(p.get("down", ()))
    for i in range(n):
        L = min(span - 0.06, 2.44)
        cx = -w / 2 + span * (i + 0.5)
        e = builders.empty_at("hek", (cx, 0, r.gauss(0, 0.03)), r.gauss(0, 1.6))
        e.parent = root
        if i in down:
            s = r.choice((-1, 1))
            e.rotation_euler = (math.radians(s * r.uniform(84, 88)), 0, math.radians(r.gauss(0, 14)))
            e.location = builders.g2b((cx + r.gauss(0, 0.1), 0.05, s * r.uniform(0.2, 0.5)))
        q, k, lo = 0.017, 0.11, 0.16
        frame = []
        for a0, cu, cv in ((180, -L / 2 + k, h - k), (90, L / 2 - k, h - k), (0, L / 2 - k, lo + k), (-90, -L / 2 + k, lo + k)):
            frame += [(cu + k * math.cos(math.radians(a0 - 90 * t / 6)), cv + k * math.sin(math.radians(a0 - 90 * t / 6)), 0) for t in range(7)]
        manor.tube(frame + frame[:2], q, zinc, 10, "buis").parent = e
        acc, bars = street.Acc(), 17
        for t in range(1, bars):
            acc.rod((-L / 2 + L * t / bars, lo, 0), (-L / 2 + L * t / bars, h, 0), 0.007, 0.007, 8)
        acc.build("spijl", zinc, e)
        for x in (-L / 2 + 0.34, L / 2 - 0.34):                          # its feet: flat bar, bent down at both ends
            manor.tube([(x, 0.012, -0.29), (x, 0.05, -0.24), (x, 0.06, 0.0), (x, 0.05, 0.24), (x, 0.012, 0.29)], 0.017, zinc, 8, "voet").parent = e
            manor.tube([(x, 0.05, 0), (x, lo, 0)], 0.017, zinc, 8, "voet").parent = e
        for y in (lo + 0.22, h - 0.28):                                  # hooks one side, eyes the other
            manor.tube([(L / 2, y, 0), (L / 2 + 0.05, y, 0), (L / 2 + 0.05, y - 0.06, 0)], 0.007, zinc, 6, "haak").parent = e
    if p.get("ribbon"):                                                  # a length of red and white tape, torn, tied on and trailing
        tape = builders.material({"pattern": "stripes", "colors": [[0.42, 0.02, 0.015], [0.5, 0.49, 0.46]], "width": 0.16, "wet": 0.6, "bevel": 0.0})
        pts, x, y = [], p["ribbon"], h
        for t in range(40):
            pts.append((x + 0.045 * t, max(0.015, y - 0.0016 * t * t + 0.02 * math.sin(t * 0.7)), 0.03 + 0.012 * t + 0.03 * math.sin(t * 0.5)))
        vs = [q for a, b, c in pts for q in ((a, b, c), (a, b + 0.05 * math.cos(a * 5), c + 0.05 * math.sin(a * 5)))]
        manor.fab("lint", vs, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(pts) - 1)], tape, root, 180)


# ── Somebody was eight today ──────────────────────────────────────────────────────
def slinger(root, a, b, sag, r, z0=0.0):
    """A paper garland from a to b, its pennants gone limp."""
    cols = [builders.material({"color": c, "rough": 0.85, "noise": 0.35, "grime": 0.3, "bevel": 0.0}) for c in ([0.42, 0.03, 0.025], [0.5, 0.48, 0.42], [0.03, 0.09, 0.34], [0.55, 0.3, 0.02], [0.08, 0.26, 0.08])]
    n = max(4, int(math.dist(a, b) / 0.21))
    at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t), a[2] + (b[2] - a[2]) * t)
    manor.tube([at(t / (2 * n)) for t in range(2 * n + 1)], 0.003, cols[1], 5, "touw").parent = root
    for i in range(n):
        p0, p1, curl = at((i + 0.08) / n), at((i + 0.92) / n), r.uniform(-0.05, 0.05)
        mid = [(p0[k] + p1[k]) / 2 for k in range(3)]
        half = [(p0[k] + mid[k]) / 2 for k in range(3)], [(p1[k] + mid[k]) / 2 for k in range(3)]
        vs = [p0, p1, (half[1][0], half[1][1] - 0.13, half[1][2] + curl), (half[0][0], half[0][1] - 0.13, half[0][2] + curl), (mid[0], mid[1] - 0.25, mid[2] + curl * 2.4)]
        manor.fab("vlaggetje", vs, [(3, 2, 1, 0), (4, 2, 3)], cols[i % len(cols)], root, 180)


def feest(root, cx, cz, floor, u0, u1, high, r, age="8"):
    """The table in the window as they left it: a white cloth to the knee, eight places, a cake with its candles burnt
    to stubs, paper hats, garlands across the window, and the balloons coming down."""
    import combino
    mat = builders.material
    linen = mat({"color": [0.52, 0.5, 0.46], "rough": 0.85, "noise": 0.25, "grime": 0.5, "bevel": 0.0})
    china = mat({"color": [0.55, 0.54, 0.5], "rough": 0.12, "noise": 0.1, "grime": 0.4, "bevel": 0.0})
    cream = mat({"color": [0.6, 0.5, 0.38], "rough": 0.5, "noise": 0.4, "grime": 0.2, "bevel": 0.0})
    choc = mat({"color": [0.075, 0.032, 0.016], "rough": 0.35, "noise": 0.4, "bevel": 0.0})
    berry = mat({"color": [0.42, 0.015, 0.012], "rough": 0.25, "noise": 0.4, "bevel": 0.0})
    steel = mat({"color": [0.45, 0.45, 0.44], "rough": 0.2, "metal": 1.0, "bevel": 0.0})
    glass = combino._glass("beer_glass", (0.97, 0.98, 0.98), 0.0)
    L, W, top = min(2.3, u1 - u0 - 0.9), 0.86, floor + 0.75
    # the cloth: flat on the table, then falling in folds
    ring, n = [], 120
    for i in range(n):
        t = i / n * 2 * (L + W)
        x, z = ((t - L / 2, -W / 2) if t < L else (L / 2, t - L - W / 2) if t < L + W else (L / 2 - (t - L - W), W / 2) if t < 2 * L + W else (-L / 2, W / 2 - (t - 2 * L - W)))
        ring.append((x, z))
    vs, rows = [], ((0.98, 0.0, 0.0), (1.0, -0.004, 0.0), (1.0, -0.03, 0.15), (1.0, -0.18, 0.7), (1.0, -0.36, 1.0))
    for s, y, f in rows:
        for i, (x, z) in enumerate(ring):
            q = 0.024 * f * (1 + math.sin(i * 0.9 + 1.3 * math.sin(i * 0.23)))
            nx, nz = (math.copysign(1, x) if abs(x) > L / 2 - 1e-3 else 0), (math.copysign(1, z) if abs(z) > W / 2 - 1e-3 else 0)
            vs.append((cx + x * s + nx * q, top + y + (0.02 * math.sin(i * 0.31) if y < -0.3 else 0), cz + z * s + nz * q))
    fs = [((j + 1) * n + i, j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n) for j in range(len(rows) - 1) for i in range(n)] + [tuple(range(n))[::-1]]
    manor.fab("tafelkleed", vs, fs, linen, root, 60)
    for x in (-L / 2 + 0.1, L / 2 - 0.1):
        for z in (-W / 2 + 0.1, W / 2 - 0.1):
            kit.soft(root, "poot", (cx + x, floor + 0.36, cz + z), (0.05, 0.72, 0.05), choc, 0.008, 2)
    places = [(-L / 2 + L * (k + 0.5) / 3, s) for s in (-1, 1) for k in range(3)] + [(-L / 2 + 0.16, 0), (L / 2 - 0.16, 0)]
    hats = [mat({"color": c, "rough": 0.6, "noise": 0.3, "grime": 0.3, "bevel": 0.0}) for c in ([0.45, 0.03, 0.12], [0.03, 0.16, 0.4], [0.55, 0.34, 0.02])]
    for k, (x, s) in enumerate(places):
        z = s * (W / 2 - 0.16)
        kit.lathe(root, "bordje", [(0.0, 0.004), (0.05, 0.004), (0.06, 0.008), (0.095, 0.017), (0.096, 0.02), (0.06, 0.012), (0.0, 0.009)], china, (cx + x, top, cz + z), 36)
        if r.random() < 0.7:                                             # a slice, eaten into
            kit.soft(root, "puntje", (cx + x + 0.01, top + 0.036, cz + z), (0.07, 0.05, 0.035), choc, 0.006, 2).rotation_euler = (0, 0, r.uniform(0, 3))
        kit.soft(root, "vork", (cx + x + 0.115, top + 0.006, cz + z), (0.012, 0.003, 0.14), steel, 0.001, 1).rotation_euler = (0, 0, r.gauss(0, 0.4))
        gx, gz = cx + x + 0.12 * r.choice((-1, 1)), cz + z * 0.62
        kit.lathe(root, "limonade", [(0.026, 0.0), (0.031, 0.1), (0.029, 0.1), (0.024, 0.006), (0.0, 0.006)], glass, (gx, top, gz), 20)
        kit.lathe(root, "siroop", [(0.0, 0.007), (0.024, 0.007), (0.0265, 0.045), (0.0, 0.045)], berry, (gx, top, gz), 20)
        if k % 3 == 0:                                                   # paper hats, set down or knocked over
            ob = kit.lathe(root, "feesthoed", [(0.062, 0.0), (0.0, 0.17)], hats[k % 9 // 3], (0, 0, 0), 28)
            ob.location = builders.g2b((cx + x * 0.86 + 0.02, top + (0.0 if k % 2 == 0 else 0.055), cz + z * 0.5))
            ob.rotation_euler = (0, 0 if k % 2 == 0 else math.radians(104), r.uniform(0, 6))
        side = 1 if s > 0 else -1 if s < 0 else 0
        px, pz = (cx + x, cz + side * (W / 2 + 0.24)) if side else (cx + math.copysign(L / 2 + 0.26, x), cz)
        face = 90.0 * side if side else (180.0 if x > 0 else 0.0)
        if k == 4:                                                       # one of them went over when they got up
            hero_props.place(root, "bistro_chair", at=(px + 0.1, floor + 0.2, pz + 0.25), yaw=face + 40, roll=90)
        else:
            hero_props.place(root, "bistro_chair", at=(px + r.gauss(0, 0.05), floor, pz + side * r.uniform(0.0, 0.22)), yaw=face + r.gauss(0, 16))
    # the cake
    stand, y = china, top + 0.1
    kit.lathe(root, "taartstandaard", [(0.0, 0.0), (0.075, 0.0), (0.07, 0.012), (0.02, 0.03), (0.018, 0.08), (0.05, 0.092), (0.17, 0.095), (0.172, 0.105), (0.0, 0.1)], stand, (cx, top, cz), 48)
    kit.lathe(root, "taart", [(0.0, 0.004), (0.142, 0.004), (0.145, 0.02), (0.143, 0.1), (0.134, 0.108), (0.0, 0.11)], cream, (cx, y, cz), 56)
    kit.lathe(root, "taart_rand", [(0.146, 0.004), (0.156, 0.012), (0.15, 0.024), (0.144, 0.026)], choc, (cx, y, cz), 56)
    for k in range(14):
        a = math.tau * k / 14
        kit.lathe(root, "toef", [(0.0, 0.0), (0.016, 0.002), (0.014, 0.012), (0.006, 0.022), (0.0, 0.028)], cream, (cx + 0.118 * math.cos(a), y + 0.107, cz + 0.118 * math.sin(a)), 12)
        if k % 2:
            kit.lathe(root, "aardbei", [(0.0, 0.0), (0.012, 0.004), (0.014, 0.012), (0.007, 0.024), (0.0, 0.028)], berry, (cx + 0.118 * math.cos(a), y + 0.126, cz + 0.118 * math.sin(a)), 12)
    wax = [mat({"color": c, "rough": 0.4, "noise": 0.2, "bevel": 0.0}) for c in ([0.5, 0.3, 0.32], [0.3, 0.4, 0.5], [0.55, 0.45, 0.2])]
    wick = mat({"color": [0.008, 0.007, 0.006], "rough": 0.9, "bevel": 0.0})
    for k in range(int(age)):                                            # burnt down to stubs, in a pool of themselves
        a, tall = math.tau * k / int(age) + 0.2, r.uniform(0.006, 0.02)
        x, z = cx + 0.072 * math.cos(a), cz + 0.072 * math.sin(a)
        kit.lathe(root, "kaarsje", [(0.013, 0.0), (0.01, 0.003), (0.0036, 0.005), (0.0034, tall), (0.0, tall - 0.002)], wax[k % 3], (x, y + 0.109, z), 14)
        manor.tube([(x, y + 0.109 + tall - 0.002, z), (x + 0.002, y + 0.109 + tall + 0.006, z)], 0.0008, wick, 5, "lont").parent = root
    # garlands from side to side, and the balloons
    for z, s in ((cz + W / 2 + 0.42, 0.2), (cz - W / 2 - 0.5, 0.3)):
        slinger(root, (u0 + 0.12, high - 0.12, z), ((u0 + u1) / 2, high - 0.08, z), s, r)
        slinger(root, ((u0 + u1) / 2, high - 0.08, z), (u1 - 0.12, high - 0.14, z), s * 0.8, r)
    skins = [mat({"color": c, "rough": 0.22, "noise": 0.15, "bevel": 0.0}) for c in ([0.4, 0.012, 0.012], [0.012, 0.1, 0.36], [0.5, 0.26, 0.01], [0.42, 0.42, 0.4])]
    for k, (x, yy, z) in enumerate(((-0.95, 1.45, -0.55), (-0.72, 0.62, 0.35), (0.98, 0.86, -0.42), (1.12, 0.14, 0.3), (0.55, 1.62, -0.6))):
        q = r.uniform(0.1, 0.135)                                        # (a day old: small, soft, coming down)
        body = [(0.0, -1.32 * q), (0.12 * q, -1.27 * q), (0.05 * q, -1.18 * q)]
        for t in range(1, 23):                                           # (round above, drawn down to its knot below)
            up = math.radians(-90 + 180 * t / 22)
            body.append((max(0.0, q * math.cos(up) * (1 - 0.1 * max(0.0, -math.sin(up)))), q * math.sin(up) * (1.0 if up > 0 else 1.14)))
        ob = kit.lathe(root, "ballon", body, skins[k % 4], (0, 0, 0), 40)
        X, Y, Z = cx + x * L / 2.3, floor + yy + q, cz + z
        ob.location, ob.rotation_euler = builders.g2b((X, Y, Z)), (r.gauss(0, 0.3), r.gauss(0, 0.3), 0)
        end = floor + 0.01
        manor.tube([(X + 0.03 * math.sin(t * 0.9 + k), Y - 1.3 * q - (Y - 1.3 * q - end) * t / 10, Z + 0.03 * math.cos(t * 0.7)) for t in range(11)], 0.0014, linen, 4, "lintje").parent = root


def feesttafel(root, p, w, h, d):
    """The birthday by itself (to look at in the studio)."""
    feest(root, 0.0, 0.0, 0.0, -w / 2, w / 2, 2.1, random.Random(p.get("seed", 8)))


# ── One bag each ─────────────────────────────────────────────────────────────────
SHELLS = [[0.014, 0.036, 0.04], [0.06, 0.01, 0.012], [0.013, 0.014, 0.017], [0.095, 0.094, 0.09], [0.02, 0.024, 0.05], [0.062, 0.036, 0.012], [0.032, 0.04, 0.026]]


def koffer(root, r, x, z, yaw, lying=False, small=False):
    """A hard-shell case on wheels: ribbed, its zip round the middle, its handle left up, a label tied to it."""
    k = r.uniform(0.94, 1.12) * (0.72 if small else 1.0)
    w, h, d = 0.43 * k, 0.62 * k, 0.25 * k
    shell = builders.material({"color": r.choice(SHELLS), "rough": 0.4, "noise": 0.6, "noise_scale": 20.0, "grime": 1.0, "streaks": 0.9, "silt": 0.9, "bevel": 0.0})
    black = builders.material({"color": [0.012, 0.012, 0.013], "rough": 0.5, "noise": 0.4, "grime": 0.6, "silt": 0.7, "bevel": 0.0})
    alu = builders.material({"color": [0.45, 0.45, 0.46], "rough": 0.25, "metal": 1.0, "noise": 0.3, "bevel": 0.0})
    e = builders.empty_at("koffer", (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b((x, 0.0, z))
    e.rotation_euler = (0, 0, math.radians(yaw))
    if lying:
        e.rotation_euler = (math.radians(90), 0, math.radians(yaw))
        e.location.z = d / 2 + 0.01
    elif r.random() < 0.3:
        e.rotation_euler = (math.radians(r.uniform(-7, 7)), 0, math.radians(yaw))
    y0 = 0.055
    kit.soft(e, "schaal", (0, y0 + h / 2, 0), (w, h, d), shell, 0.055 * k, 5)
    for s in (-1, 1):                                        # ribs down its faces, bumpers at the corners
        for i in range(7):
            u = (i - 3) * w * 0.115
            kit.soft(e, "rib", (u, y0 + h / 2, s * d / 2), (w * 0.05, h * 0.84, 0.014), shell, 0.006, 3)
        kit.soft(e, "band", (0, y0 + h * 0.5, s * d * 0.03), (w + 0.006, h + 0.006, 0.006), black, 0.003, 1)
    up = y0 + h + (0.38 * k if r.random() < 0.7 else 0.02)
    for sx in (-1, 1):
        for sz in (-1, 1):
            kit.soft(e, "wielhuis", (sx * w * 0.4, 0.052, sz * d * 0.34), (0.05, 0.036, 0.045), black, 0.01, 2)
            kit.soft(e, "wiel", (sx * w * 0.4, 0.024, sz * d * 0.34), (0.022, 0.046, 0.046), black, 0.02, 3)
        manor.tube([(sx * w * 0.24, y0 + h - 0.03, -d * 0.3), (sx * w * 0.24, up, -d * 0.3)], 0.007, alu, 8, "stang").parent = e
    kit.soft(e, "greep", (0, up, -d * 0.3), (w * 0.5, 0.03, 0.03), black, 0.012, 3)
    manor.tube([(-0.09, y0 + h - 0.01, 0.0), (-0.075, y0 + h + 0.03, 0.0), (0.075, y0 + h + 0.03, 0.0), (0.09, y0 + h - 0.01, 0.0)], 0.011, black, 8, "handvat").parent = e
    tag = builders.material({"color": [0.42, 0.37, 0.27], "rough": 0.8, "noise": 0.6, "bevel": 0.0})
    kit.mesh("label", [(0.03, y0 + h - 0.02, d / 2 + 0.012), (0.1, y0 + h - 0.03, d / 2 + 0.02), (0.09, y0 + h - 0.15, d / 2 + 0.016), (0.02, y0 + h - 0.14, d / 2 + 0.01)], [(0, 1, 2, 3)], tag, e)


CLOTHS = [[0.012, 0.013, 0.016], [0.02, 0.028, 0.055], [0.034, 0.04, 0.024], [0.075, 0.014, 0.016], [0.07, 0.068, 0.062], [0.095, 0.062, 0.03]]


def weekendtas(root, r, x, z, yaw):
    """A soft holdall: canvas that creases and sags, piped round its flat ends, webbing right round it, its zip not quite shut."""
    c = r.choice(CLOTHS)
    mat = builders.material
    cloth = mat({"color": c, "rough": 0.72, "noise": 0.7, "noise_scale": 140.0, "grime": 0.55, "silt": 0.28, "bevel": 0.0})
    strap = mat({"color": [0.02, 0.019, 0.018], "rough": 0.55, "noise": 0.4, "silt": 0.15, "bevel": 0.0})
    pipe = mat({"color": [v * 0.45 for v in c], "rough": 0.4, "noise": 0.3, "silt": 0.2, "bevel": 0.0})
    metal = mat({"color": [0.4, 0.39, 0.36], "rough": 0.3, "metal": 1.0, "noise": 0.4, "bevel": 0.0})
    e = builders.empty_at("tas", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((x, 0.0, z)), (0, 0, math.radians(yaw))
    L, W2, H = r.uniform(0.52, 0.66), r.uniform(0.135, 0.17), r.uniform(0.25, 0.31)
    seed, slump = r.random() * 50, r.uniform(0.03, 0.075)

    def skin(t, a, out=0.0):
        """A point of the bag: t along it (0..1), a round it (a = 90 degrees is the zip)."""
        end = 0.9 + 0.1 * (1 - abs(2 * t - 1) ** 10) ** 0.5
        up = 0.5 + 0.5 * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a))
        fat = 1.0 - 0.36 * up ** 2                            # (flat on the ground, drawn in to the zip)
        side = math.copysign(abs(math.cos(a)) ** 0.72, math.cos(a))
        q = noise.noise((t * 4, math.cos(a) * 2, seed + up * 2)) * 0.02
        fold = abs(noise.noise((t * 13 + up * 1.6, side * 1.2 + up * 1.4, seed + 9.0)))                     # (creases: sharp in, round out)
        q += 0.0085 * min(1.0, fold * 3.2) + 0.0035 * noise.noise((t * 34, up * 9, seed + 20.0 + side))
        sag = slump * math.sin(t * math.pi) ** 1.4 * up ** 1.5
        return (t - 0.5) * L, max(0.004, (up * H - sag + q * up) * (0.24 + 0.76 * end) + out * math.sin(a)), (side * W2 * fat + q * side) * end + out * math.cos(a)
    n, m = 56, 45
    V = [skin(i / (m - 1), 2 * math.pi * j / n) for i in range(m) for j in range(n)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    kit.mesh("tas", V, F, cloth, e, smooth=True)
    for t in (0.012, 0.988):                                  # the piping round its ends, and a handle on each
        ring = [skin(t, 2 * math.pi * j / 40, 0.002) for j in range(42)]
        manor.tube(ring, 0.0055, pipe, 7, "bies").parent = e
        s = -1 if t < 0.5 else 1
        manor.tube([(s * L / 2, H * 0.52, -0.055), (s * (L / 2 + 0.022), H * 0.56, -0.035), (s * (L / 2 + 0.026), H * 0.57, 0.0), (s * (L / 2 + 0.022), H * 0.56, 0.035), (s * L / 2, H * 0.52, 0.055)], 0.008, strap, 7, "lus").parent = e

    def band(at, wide=0.017):
        """Webbing: flat, along the points `at` gives, `wide` either side."""
        vs = [q for (px, py, pz) in at for q in ((px - wide, py, pz), (px + wide, py, pz))]
        kit.mesh("band", vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(at) - 1)], strap, e, smooth=True)
    for t in (0.27, 0.73):
        band([skin(t, math.radians(a), 0.004) for a in range(-40, 221, 5)])
    for s in (-1, 1):                                         # the two handles, fallen to either side
        a0, lean = math.radians(90 - s * 38), r.uniform(0.5, 1.0)
        p0, p1 = skin(0.27, a0, 0.006), skin(0.73, a0, 0.006)
        loop = []
        for i in range(15):
            u = i / 14
            q = skin(0.27 + 0.46 * u, a0, 0.0)
            lift = math.sin(u * math.pi) ** 0.6
            loop.append((p0[0] + (p1[0] - p0[0]) * u, max(q[1] + 0.008, p0[1] * (1 - u) + p1[1] * u + lift * 0.05 * (1.2 - lean)), q[2] + s * (0.008 + lift * 0.075 * lean)))
        manor.tube(loop, 0.0085, strap, 8, "hengsel").parent = e
    line = [skin(t / 30, math.pi / 2, 0.002) for t in range(1, 30)]                              # the zip, its teeth and its puller
    manor.tube(line, 0.0045, pipe, 6, "rits").parent = e
    q = skin(r.choice((0.2, 0.8)), math.pi / 2, 0.006)
    kit.soft(e, "trekker", (q[0], q[1] + 0.002, q[2] + 0.012), (0.012, 0.005, 0.034), metal, 0.002, 2)


def koffers(root, p, w, h, d):
    """The luggage of a queue, left where each of them stood: "line": metres of it along local x, "count", "seed",
    "side": the soft bags lie along this heading (degrees), so that a camera sees them side on."""
    r = random.Random(f"{p.get('seed', 1)} koffers")
    n, L = p.get("count", 8), p.get("line", w)
    for i in range(n):
        x, z = (i + 0.5) / n * L - L / 2 + r.uniform(-0.18, 0.18), r.uniform(-0.5, 0.5) * p.get("wide", d or 0.8)
        q = r.random()
        if q < 0.62:
            koffer(root, r, x, z, r.uniform(0, 360) if r.random() < 0.35 else r.gauss(90, 22), lying=r.random() < 0.28, small=r.random() < 0.2)
        else:
            weekendtas(root, r, x, z, r.uniform(0, 180) if "side" not in p else p["side"] + r.gauss(0, 24))


kit.PROPS.update({"koffers": koffers, "feest": feesttafel, "hek": hek, "politieauto": politieauto})
