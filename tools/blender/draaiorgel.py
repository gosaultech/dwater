# damned_waters/tools/blender/draaiorgel.py
# Purpose: the Kalverstraat's street organ, floated off its pitch and wedged across the street with its bulbs still burning: a painted
# front with ranks of pipes, two drums, three carved figures, a scrolled and lit crest; its cart on spoked wheels; and its music, a book
# of punched cardboard, unfolded out of the back of it and away down the water.
#   {"type": "draaiorgel", "pos": [x, 0, z], "yaw": its front, "size": [3.3, 2.9, 1.25], "name": "DE WATERLELIE", "list": degrees it leans, "light": W}
#   {"type": "orgelboek", "pos": [0, 0, 0], "path": [[x, z], ...], "from": [x, y, z], "y": the water}      its pages, fold after fold
#
# ELI5: a wedding cake that plays a tune, stuck in a doorway.
import math
import random

import builders
import hero_props
import kit
import manor
import manor_mats
import reclame

at3 = lambda x, y, z: (x, y, z)
CREAM = {"manor": "paint", "color": [0.42, 0.37, 0.26], "rough": 0.34, "bevel": 0.0}
GREEN = {"manor": "paint", "color": [0.05, 0.13, 0.1], "rough": 0.32, "bevel": 0.0}
RED = {"manor": "paint", "color": [0.2, 0.02, 0.018], "rough": 0.3, "bevel": 0.0}
GOLD = {"color": [0.62, 0.4, 0.13], "color2": [0.4, 0.23, 0.07], "rough": 0.3, "metal": 1.0, "noise": 0.5, "grime": 0.35, "silt": 0.25, "bevel": 0.0}
PIPE = {"color": [0.6, 0.6, 0.58], "color2": [0.42, 0.42, 0.4], "rough": 0.24, "metal": 1.0, "noise": 0.4, "grime": 0.3, "silt": 0.2, "bevel": 0.0}
IRON = {"color": [0.03, 0.03, 0.032], "rough": 0.45, "metal": 0.7, "noise": 0.5, "bevel": 0.0}


def boek(n, out, k):
    """The organ's book: buff card, a row of slots for every note, soft with water at the bottom."""
    v = n.uv()
    s = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(v, s.inputs[0])
    lane = n.mul(s.outputs["Y"], 26.0)
    row = n.math("FLOOR", lane)
    inside = n.mul(n.ss(n.math("FRACT", lane), 0.2, 0.26), n.ss(n.math("FRACT", lane), 0.8, 0.74))
    w = n.node("ShaderNodeTexWhiteNoise", noise_dimensions="2D")
    c = n.node("ShaderNodeCombineXYZ")
    n.nt.links.new(n.math("FLOOR", n.mul(s.outputs["X"], 34.0)), c.inputs[0])
    n.nt.links.new(row, c.inputs[1])
    n.nt.links.new(c.outputs[0], w.inputs["Vector"])
    hole = n.mul(inside, n.ss(w.outputs["Value"], 0.79, 0.8))
    edge = n.mul(n.ss(s.outputs["Y"], 0.04, 0.05), n.ss(s.outputs["Y"], 0.96, 0.95))
    hole = n.mul(hole, edge)
    card = n.mix((0.42, 0.3, 0.16), (0.26, 0.17, 0.085), n.ss(n.noise(5.0, 5.0), 0.35, 0.65))
    return n.shader(out, n.mix(card, (0.006, 0.005, 0.004), hole), 0.55, n.bump(n.add(n.mul(hole, -1.0), n.mul(n.noise(60.0, 3.0), 0.15)), 0.5, 0.003))


manor_mats.RECIPES["boek"] = boek
manor_mats.WEAR["boek"] = {"bevel": 0.0, "grime": 0.2, "silt": 0.3}


def krul(root, cx, cy, z, size, hand, m, thick=0.03, up=1):
    """A carved acanthus scroll: a spiral thick in the middle of its run, a leaf curling off it."""
    P, R = [], []
    for i in range(40):
        t = i / 39
        a = t * 2.35 * math.pi * 1.25
        q = size * (1 - t) ** 0.85 * 0.5 + 0.012
        P.append((cx + hand * (q * math.cos(a) - size * 0.5), cy + up * q * math.sin(a), z + 0.012 * math.sin(t * 3)))
        R.append(thick * (0.35 + 0.75 * math.sin(math.pi * min(1, t * 1.25 + 0.12))) * 0.9)
    manor.tube(P, R, m, 10, "krul").parent = root
    kit.lathe(root, "knop", [(0.0, -thick * 0.8), (thick * 0.9, -thick * 0.3), (thick * 0.9, thick * 0.3), (0.0, thick * 0.9)], m, (P[-1][0], P[-1][1], P[-1][2]), 14)
    for k in (8, 15):                                        # leaves
        x, y, zz = P[k]
        dx, dy = P[k + 1][0] - P[k][0], P[k + 1][1] - P[k][1]
        l = math.hypot(dx, dy) or 1
        nx, ny = dy / l * hand * up, -dx / l * hand * up
        L = size * 0.34
        manor.tube([(x, y, zz), (x + nx * L * 0.5 + dx / l * L * 0.3, y + ny * L * 0.5 + dy / l * L * 0.3, zz + 0.02), (x + nx * L * 0.65 + dx / l * L * 0.8, y + ny * L * 0.65 + dy / l * L * 0.8, zz + 0.005)], [thick * 0.7, thick * 0.62, thick * 0.08], m, 8, "blad").parent = root


def pijp(root, x, y, z, h, r, m, mouth):
    """One organ pipe: foot, mouth, body, a rolled lip on top."""
    kit.lathe(root, "pijp", [(r * 0.25, 0.0), (r * 0.98, 0.16 + r), (r, 0.18 + r), (r, h - 0.006), (r * 1.07, h), (r * 0.9, h), (r * 0.88, h - 0.05)], m, (x, y, z), 22, caps=False)
    kit.soft(root, "mond", (x, y + 0.2 + r, z + r * 0.93), (r * 1.15, r * 0.55, r * 0.16), mouth, 0.002, 1)


def zuiltje(root, x, y, z, h, m, gold):
    """A barley-sugar column: two strands wound round each other between a turned foot and head."""
    for k in (0, math.pi):
        n = 70
        manor.tube([(x + 0.021 * math.cos(k + 20 * i / n), y + 0.09 + (h - 0.18) * i / n, z + 0.021 * math.sin(k + 20 * i / n)) for i in range(n + 1)], 0.027, m, 10, "wrong").parent = root
    for yy, f in ((y, 1), (y + h, -1)):
        kit.lathe(root, "voet", sorted([(0.0, 0.0), (0.066, 0.0), (0.066, f * 0.02), (0.05, f * 0.04), (0.056, f * 0.06), (0.036, f * 0.09), (0.0, f * 0.095)], key=lambda q: q[1]), gold, (x, yy, z), 22)


def trom(root, x, y, z, r, m):
    """A drum on its side, its skin to the street, rope laced round it, two sticks over it."""
    e = builders.empty_at("trom", (x, y, z - 0.26), 0)
    e.parent, e.rotation_euler = root, (math.radians(90), 0, 0)
    kit.lathe(e, "ketel", [(r, -0.0), (r, 0.26)], m["red"], segments=48, caps=False)
    for q in (0.0, 0.225):
        kit.lathe(e, "band", [(r + 0.002, q), (r + 0.016, q + 0.004), (r + 0.016, q + 0.032), (r + 0.002, q + 0.036)], m["gold"], segments=48, caps=False)
    kit.lathe(e, "vel", [(r, 0.254), (r * 0.6, 0.257), (0.0, 0.258)], m["skin"], segments=48)
    for s in (-1, 1):
        manor.tube([(x + s * 0.13, y + r + 0.05, z + 0.03), (x + s * 0.03, y + 0.05, z + 0.06)], 0.007, m["cream"], 8, "stok").parent = root
        kit.lathe(root, "kop", [(0.0, -0.018), (0.016, -0.008), (0.018, 0.004), (0.0, 0.02)], m["cream"], (x + s * 0.03, y + 0.05, z + 0.06), 12)


def wiel(root, x, z, r, m):
    """A cart's wheel: fourteen spokes, an iron tyre."""
    ring = lambda q, y=0.0: [(x, r + q * math.sin(a), z + q * math.cos(a)) for a in (2 * math.pi * i / 40 for i in range(41))]
    manor.tube(ring(r - 0.03), 0.028, m["red"], 10, "velg").parent = root
    manor.tube(ring(r - 0.006), 0.012, m["iron"], 8, "band").parent = root
    manor.tube([(x - 0.09, r, z), (x + 0.09, r, z)], [0.065, 0.055], m["red"], 18, "naaf").parent = root
    manor.tube([(x - 0.11, r, z), (x + 0.11, r, z)], 0.026, m["iron"], 12, "as").parent = root
    for i in range(14):
        a = 2 * math.pi * i / 14
        manor.tube([(x, r + 0.05 * math.sin(a), z + 0.05 * math.cos(a)), (x, r + (r - 0.045) * math.sin(a), z + (r - 0.045) * math.cos(a))], [0.02, 0.013], m["cream"] if i % 2 else m["red"], 8, "spaak").parent = root


def draaiorgel(root, p, w, h, d):
    r = random.Random(p.get("seed", 12))
    b = builders.material
    m = {"cream": b(CREAM), "green": b(GREEN), "red": b(RED), "gold": b(GOLD), "pipe": b(PIPE), "iron": b(IRON), "skin": b({"color": [0.5, 0.45, 0.34], "rough": 0.6, "noise": 0.5, "bevel": 0.0}),
         "dark": b({"color": [0.012, 0.011, 0.01], "rough": 0.8, "bevel": 0.0})}
    hot, out = builders.emissive("orgelpeer", (1.0, 0.68, 0.34), p.get("strength", 14.0)), b({"color": [0.3, 0.28, 0.24], "rough": 0.15, "noise": 0.2, "bevel": 0.0})
    e = builders.empty_at("orgel", (0, 0, 0), 0)
    e.parent, e.rotation_euler = root, (math.radians(p.get("nod", 0)), math.radians(p.get("list", 0)), 0)
    deck, base, top = 0.52, 1.08, h - 0.62                 # the cart's bed; the plinth's top; the cornice
    f = d / 2                                                # the front's plane
    hw = w / 2
    # ── the cart ──
    kit.soft(e, "bak", (0, deck - 0.05, -0.02), (w - 0.1, 0.12, d - 0.1), m["green"], 0.01, 2)
    for x in (-hw - 0.02, hw + 0.02):
        for z in (-f + 0.36, f - 0.38):
            wiel(e, x, z, 0.37, m)
    for z in (-f + 0.36, f - 0.38):
        manor.tube([(-hw, 0.37, z), (hw, 0.37, z)], 0.028, m["iron"], 12, "as").parent = e
    manor.tube([(hw + 0.05, 0.46, 0), (hw + 0.7, 0.3, 0.05), (hw + 1.35, 0.06, 0.1)], [0.035, 0.03, 0.03], m["iron"], 10, "dissel").parent = e
    # ── the case: plinth, back, sides ──
    kit.soft(e, "kast", (0, (deck + top) / 2, -0.12), (w - 0.12, top - deck, d - 0.3), m["green"], 0.008, 2)
    kit.soft(e, "sokkel", (0, (deck + base) / 2, 0.02), (w, base - deck, d - 0.06), m["cream"], 0.008, 2)
    face = lambda u, v, o: (u, v, f - 0.01 + o)
    bays = [(-hw + 0.04, -0.62), (-0.58, 0.58), (0.62, hw - 0.04)]
    step = [(0.0, 0.0), (0.0, 0.02), (0.02, 0.034), (0.045, 0.022), (0.06, 0.004), (0.085, 0.0)]
    for a, c in bays:                                         # its plinth: panels, a carved rosette in each
        manor.rings(face, a + 0.04, c - 0.04, deck + 0.05, base - 0.07, step, m["gold"], "lijst", e, cap_mat=RED)
        x, y = (a + c) / 2, (deck + base) / 2 - 0.01
        for s in (-1, 1):
            krul(e, x + s * 0.29, y, f + 0.018, 0.2, s, m["gold"], 0.017)
        kit.lathe(e, "roos", [(0.0, -0.03), (0.05, -0.016), (0.055, 0.0), (0.03, 0.02), (0.0, 0.03)], m["gold"], (x, y, f + 0.012), 18)
    for y, q, prof in ((base, m["gold"], [(0.0, -0.05), (0.03, -0.045), (0.06, -0.012), (0.075, 0.0), (0.075, 0.022), (0.0, 0.026)]), (deck, m["gold"], [(0.0, -0.02), (0.04, -0.01), (0.045, 0.02), (0.0, 0.05)])):
        manor.wrap(e, w, d - 0.06, y, prof, q, "lijst", True, 0, 0.02)
    for s in (-1, 1):                                         # its sides: two long panels each
        side = lambda u, v, o, s=s: (s * (hw - 0.06 + o), v, -s * u - 0.12)
        for a, c in ((-0.42, -0.02), (0.02, 0.42)):
            manor.rings(side, a, c, base + 0.1, top - 0.08, step, m["gold"], "zijpaneel", e, cap_mat=CREAM)
    # ── the front: three niches between barley-sugar columns ──
    back = f - 0.3
    kit.soft(e, "diepte", (0, (base + top) / 2, back - 0.01), (w - 0.14, top - base, 0.02), m["dark"], 0.002, 1)
    for x in (-hw + 0.05, -0.6, 0.6, hw - 0.05):
        kit.soft(e, "stijl", (x, (base + top) / 2, f - 0.16), (0.12, top - base, 0.28), m["cream"], 0.008, 2)
        zuiltje(e, x, base + 0.02, f + 0.03, top - base - 0.02, m["cream"], m["gold"])
    n = 13                                                   # the middle: a mitre of pipes
    for i in range(n):
        x = -0.48 + 0.96 * i / (n - 1)
        k = 1 - abs(i - (n - 1) / 2) / ((n - 1) / 2)
        pijp(e, x, base + 0.05, back + 0.1 + 0.07 * k, 0.55 + 0.42 * k, 0.03 + 0.004 * k, m["pipe"], m["dark"])
    for s in (-1, 1):                                         # the wings: pipes going down to the outside, the drum before them
        a, c = 0.68, hw - 0.12
        for i in range(9):
            t = i / 8
            pijp(e, s * (a + (c - a) * t), base + 0.42 - 0.0 * t, back + 0.07, 0.66 - 0.26 * t, 0.027, m["pipe"], m["dark"])
        kit.soft(e, "bordes", (s * (a + c) / 2, base + 0.4, back + 0.1), (c - a + 0.08, 0.035, 0.2), m["gold"], 0.008, 2)
        trom(e, s * (a + c) / 2, base + 0.21, f - 0.06, 0.165 if s < 0 else 0.13, m)
    for a, c in ((-0.54, 0.54), (-hw + 0.12, -0.66), (0.66, hw - 0.12)):          # an arch of carving at the head of each niche
        mid, half = (a + c) / 2, (c - a) / 2
        rise = min(0.2, half * 0.4)
        V = []
        for i in range(25):
            t = math.pi * i / 24
            V += [(mid - half * math.cos(t), top - 0.24 + rise * math.sin(t) * 0.9, f - 0.02), (mid - half * math.cos(t), top + 0.01, f - 0.02)]
        kit.mesh("zwik", V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(24)], m["cream"], e)
        manor.tube([(mid - half * math.cos(math.pi * i / 24), top - 0.24 + rise * math.sin(math.pi * i / 24) * 0.9, f - 0.005) for i in range(25)], 0.017, m["gold"], 10, "boog").parent = e
        for s in (-1, 1):
            krul(e, mid + s * (half - 0.02), top - 0.1, f - 0.002, 0.16, s, m["gold"], 0.014, -1)
    # ── three figures: the lady who beats time, a bell on either hand ──
    for x, z, k in ((0.0, f + 0.05, 0.27), (-0.86, f + 0.02, 0.2), (0.86, f + 0.02, 0.2)):
        kit.lathe(e, "console", [(0.0, -0.16), (0.03, -0.13), (0.05, -0.05), (0.1 * k / 0.27, -0.02), (0.11 * k / 0.27, 0.0), (0.0, 0.004)], m["gold"], (x, base + 0.06, z), 24)
        ob = hero_props.place(e, "caryatid", at=(x, base + 0.06, z), yaw=-90, scale=k)
        ob.data = ob.data.copy()
        ob.data.materials.clear()
        ob.data.materials.append(m["cream"])
    # ── the cornice, the crest, the lamps ──
    manor.wrap(e, w - 0.02, d - 0.14, top, [(0.0, 0.0), (0.03, 0.01), (0.045, 0.05), (0.085, 0.075), (0.1, 0.1), (0.1, 0.125), (0.0, 0.14)], m["gold"], "kroonlijst", True, 0, 0.05)
    crest = [(u, 0.17 + 0.36 * math.cos(u / hw * math.pi / 2) ** 1.6 + 0.07 * math.cos(u / hw * math.pi * 3) * (1 - abs(u) / hw)) for u in (-hw + 0.02 + (w - 0.04) * i / 60 for i in range(61))]
    V = [q for u, v in crest for q in ((u, top + 0.13, f - 0.06), (u, top + v, f - 0.06), (u, top + 0.13, f - 0.1), (u, top + v, f - 0.1))]
    kit.mesh("kuif", V, [(4 * i, 4 * i + 4, 4 * i + 5, 4 * i + 1) for i in range(60)] + [(4 * i + 2, 4 * i + 3, 4 * i + 7, 4 * i + 6) for i in range(60)] + [(4 * i + 1, 4 * i + 5, 4 * i + 7, 4 * i + 3) for i in range(60)], m["red"], e)
    manor.tube([(u, top + v, f - 0.07) for u, v in crest], 0.024, m["gold"], 10, "rand").parent = e
    for s in (-1, 1):
        krul(e, s * 1.02, top + 0.3, f - 0.035, 0.34, s, m["gold"], 0.03)
        krul(e, s * 0.6, top + 0.47, f - 0.035, 0.26, -s, m["gold"], 0.024)
        kit.lathe(e, "vaas", [(0.0, 0.0), (0.05, 0.0), (0.05, 0.02), (0.02, 0.05), (0.07, 0.13), (0.075, 0.18), (0.03, 0.22), (0.035, 0.24), (0.0, 0.3)], m["gold"], (s * (hw - 0.06), top + 0.14, f - 0.09), 22)
    total, = reclame.wide_of([p.get("name", "DE WATERLELIE")], "limelight", 0.13)
    kit.soft(e, "naambord", (0, top + 0.235, f - 0.045), (total + 0.16, 0.2, 0.02), m["green"], 0.008, 2)
    reclame.lettering(e, p.get("name", "DE WATERLELIE"), "limelight", 0.13, m["gold"], (0, top + 0.17, f - 0.03), 0.012, offset=0.001, align="CENTER")
    k = 0
    lamps = [(u, top + v + 0.045, f - 0.05) for u, v in crest[2:-2:3]] + [(x, y, f + 0.055) for x in (-hw + 0.05, hw - 0.05) for y in (base + 0.14 + 0.13 * i for i in range(int((top - base - 0.2) / 0.13)))] + [(-hw + 0.14 + i * 0.16, base - 0.028, f + 0.075) for i in range(int((w - 0.2) / 0.16))]
    for x, y, z in lamps:
        k += 1
        kit.lathe(e, "fitting", [(0.013, -0.022), (0.013, -0.006), (0.01, -0.002)], m["gold"], (x, y, z), 10)
        kit.lathe(e, "peer", [(0.0, -0.004), (0.012, 0.0), (0.0175, 0.014), (0.0145, 0.027), (0.0, 0.034)], out if r.random() < p.get("dead", 0.16) else hot, (x, y, z), 12).visible_shadow = False


def orgelboek(root, p, w, h, d):
    """Its music: card pages hinged to each other, out of the case, over the wheel, then flat on the water, fold after fold."""
    r, card = random.Random(p.get("seed", 3)), builders.material({"manor": "boek"})
    pts, (x0, y0, z0), y1, page, wide = p["path"], p["from"], p.get("y", 0.03), 0.23, 0.42
    P = [(x0, y0, z0)] + [(x, y1, z) for x, z in pts]
    seg = [math.dist(a, b) for a, b in zip(P, P[1:])]
    L, s, spots = sum(seg), 0.0, []
    while s < L:                                             # a point every page along the way, lifted at each other fold
        q, i = s, 0
        while i < len(seg) - 1 and q > seg[i]:
            q -= seg[i]
            i += 1
        t = q / seg[i]
        a, b = P[i], P[i + 1]
        fall = (1 - t) ** 0.7 if i == 0 else 0.0
        y = y1 + (y0 - y1) * fall if i == 0 else y1
        lift = (0.055 + 0.1 * r.random() ** 2) if len(spots) % 2 else 0.0
        spots.append(((a[0] + (b[0] - a[0]) * t, y + lift, a[2] + (b[2] - a[2]) * t), (b[0] - a[0], b[2] - a[2])))
        s += page * 0.94
    V, uv = [], []
    for i, ((x, y, z), _) in enumerate(spots):
        dx = spots[min(i + 2, len(spots) - 1)][0][0] - spots[max(i - 2, 0)][0][0]
        dz = spots[min(i + 2, len(spots) - 1)][0][2] - spots[max(i - 2, 0)][0][2]
        l = math.hypot(dx, dz) or 1
        nx, nz = -dz / l * wide / 2, dx / l * wide / 2
        V += [(x + nx, y + r.gauss(0, 0.004), z + nz), (x - nx, y + r.gauss(0, 0.004), z - nz)]
    ob = kit.mesh("boek", V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(spots) - 1)], card, root)
    u = ob.data.uv_layers[0].data
    for f in ob.data.polygons:
        for l, v in zip(f.loop_indices, f.vertices):
            u[l].uv = ((v // 2) * page, float(v % 2))
    t = ob.modifiers.new("dikte", "SOLIDIFY")
    t.thickness = 0.004


kit.PROPS.update({"draaiorgel": draaiorgel, "orgelboek": orgelboek})
