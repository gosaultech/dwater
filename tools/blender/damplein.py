# damned_waters/tools/blender/damplein.py
# Purpose: the Dam's three famous faces (Blender side), built to be looked at from across the square: van Campen's palace with its
# two orders of pilasters and its floodlights still burning under the water at its foot; the Nieuwe Kerk's great window, its
# tracery and its buttresses; the National Monument, its chained men, its lions, its ring of steps. And the big wheel's boarding stage.
#   "paleis_dam", "nieuwe_kerk", "dam_monument", "opstap" (props; a prop's local +z is its front, metres, as street.py)
#
# ELI5: a face you know from postcards can't be drawn from memory with a ruler. Each one gets its own bones.
import math
import random

import bmesh
import bpy
import mathutils

import builders
import gevel
import hero_props
import kit
import manor
import manor_mats
import museum
import street
import surfaces
from museum import ZAND, at
from street import Acc

SOOT = {**ZAND, "color": [0.4, 0.35, 0.265]}
TRAVERTIJN = {"manor": "zandsteen", "color": [0.5, 0.475, 0.42]}


# ── What it's made of ────────────────────────────────────────────────────────────
def kerkglas(n, out, k):
    """Church glass at night with lamps burning low behind it: diamond panes in lead, no two alike, brightest at the foot where
    the people are, their shadows on it; a pane out here and there; some old colour left in the heads."""
    uv = n.uv(1.0, 1.0)
    turn = n.node("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value = (0, 0, math.radians(45))
    turn.inputs["Scale"].default_value = (4.2, 4.2, 1.0)
    n.nt.links.new(uv, turn.inputs["Vector"])
    b = n.node("ShaderNodeTexBrick", offset=0.0)
    for key, v in (("Scale", 1.0), ("Mortar Size", 0.05), ("Mortar Smooth", 0.2), ("Brick Width", 1.0), ("Row Height", 1.0)):
        b.inputs[key].default_value = v
    b.inputs["Color1"].default_value, b.inputs["Color2"].default_value, b.inputs["Mortar"].default_value = (0.0, 0, 0, 1), (1.0, 1, 1, 1), (0.5, 0.5, 0.5, 1)
    n.nt.links.new(turn.outputs[0], b.inputs["Vector"])
    one, lead = n.grey(b.outputs["Color"]), b.outputs["Fac"]
    cloud, low = n.noise(0.42, 4.0), n.ss(n.z, 27.0, 4.0)
    glow = n.mul(n.add(0.1, n.mul(low, 0.9)), n.add(0.25, n.mul(n.ss(cloud, 0.36, 0.66), 1.0)))
    glow = n.mul(glow, n.add(0.55, n.mul(one, 0.75)))
    shade = n.ss(n.noise(0.75, 3.0, stretch=(1, 1, 0.35)), 0.56, 0.62)                       # somebody standing against the light
    glow = n.mul(glow, n.sub(1.0, n.mul(n.mul(shade, n.ss(n.z, 9.0, 6.0)), 0.8)))
    tone = n.mix((1.0, 0.36, 0.09), (1.0, 0.56, 0.22), one)
    tone = n.mix(tone, (0.5, 0.09, 0.03), n.mul(n.ss(n.z, 17.0, 21.0), n.ss(n.noise(1.3, 2.0), 0.5, 0.56)))
    tone = n.mix(tone, (0.09, 0.2, 0.42), n.mul(n.ss(n.z, 17.0, 21.0), n.ss(n.noise(1.7, 2.0), 0.55, 0.6)))
    bs = n.shader(out, (0.012, 0.013, 0.015), n.add(0.12, n.mul(lead, 0.4)), n.bump(n.noise(5.0, 3.0), 0.3, 0.01))
    n.put(tone, bs.inputs["Emission Color"])
    n.put(n.mul(n.mul(glow, n.sub(1.0, lead)), k.get("glow", 0.5) * 0.9), bs.inputs["Emission Strength"])
    return bs


def zeildoek(n, out, k):
    """A roundabout's canvas: red and cream by turns, thirty seasons of weather, light coming through it from the bulbs beneath."""
    a = n.node("ShaderNodeAttribute", attribute_name="baan")
    red = n.mix((0.2, 0.014, 0.012), (0.33, 0.03, 0.022), n.noise(1.6, 5.0))
    pale = n.mix((0.36, 0.29, 0.19), (0.52, 0.45, 0.32), n.noise(1.9, 5.0))
    col = n.mix(red, pale, a.outputs["Fac"])
    runs = n.ss(n.noise(6.0, 6.0, stretch=(1, 1, 0.12)), 0.48, 0.68)
    col = n.mix(col, (0.04, 0.034, 0.026), n.mul(runs, 0.55))
    bs = n.shader(out, col, 0.62, n.bump(n.noise(3.0, 4.0), 0.3, 0.02))
    n.put(col, bs.inputs["Emission Color"])
    n.put(k.get("through", 0.25), bs.inputs["Emission Strength"])
    return bs


for q_ in (kerkglas, zeildoek):
    manor_mats.RECIPES[q_.__name__] = q_
    manor_mats.WEAR[q_.__name__] = {"bevel": 0.0, "grime": 0.0, "silt": 0.0}


# ── Tools ────────────────────────────────────────────────────────────────────────
def stamped(root, build):
    """Build a thing once (build(e): all of it under e), then set copies of it down: returns put(u, v, w)."""
    first = builders.empty_at("stempel", (0, 0, 0), 0)
    first.parent = root
    build(first)
    parts = [o for o in first.children_recursive if o.type != "EMPTY"]
    used = [False]

    def put(u, v=0.0, w=0.0):
        if not used[0]:
            used[0] = True
            first.location = builders.g2b((u, v, w))
            return first
        e = builders.empty_at("stempel", (0, 0, 0), 0)
        e.parent, e.location = root, builders.g2b((u, v, w))
        for o in parts:
            m, up = o.matrix_basis.copy(), o.parent
            while up is not None and up is not first:          # (through whatever it was hung from)
                m, up = up.matrix_basis @ m, up.parent
            q = o.copy()
            bpy.context.scene.collection.objects.link(q)
            q.parent, q.matrix_basis = e, m
        return e
    return put


def spire_arch(c, spring, half, n=18, k=1.0):
    """A pointed arch's line, left foot to right foot. k: 1 an equilateral one, more is sharper."""
    R = half * 2 * k
    cx, top = R - half, math.acos((R - half) / R)
    left = [(c + cx - R * math.cos(top * i / n), spring + R * math.sin(top * i / n)) for i in range(n + 1)]
    return left + [(2 * c - x, y) for x, y in reversed(left[:-1])]


def sweep(root, path, profile, m, name="lijst", w=0.0):
    """A moulding along a flat line on a face: profile [(across, out)], + across is to the line's left."""
    n, V = len(profile), []
    for i, (x, y) in enumerate(path):
        (ax, ay), (bx, by) = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        L = math.hypot(bx - ax, by - ay) or 1.0
        nx, ny = -(by - ay) / L, (bx - ax) / L
        V += [(x + nx * q, y + ny * q, w + o) for q, o in profile]
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(path) - 1) for j in range(n - 1)]
    return manor.fab(name, V, F, m, root, 40)


def capital(e, w, h, d, m):
    """A Corinthian capital for a flat pilaster: two rows of acanthus curling out, scrolls at the corners, a slab."""
    kit.soft(e, "kelk", (0, h * 0.42, d / 2 - 0.02), (w * 0.94, h * 0.86, d + 0.02), m, 0.02, 2)
    V, F = [], []

    def leaf(x, y0, tall, wide, z0, out):
        k, rows = len(V), 8
        for j in range(rows + 1):
            t = j / rows
            ww = wide * (0.62 + 0.5 * math.sin(math.pi * min(1.0, t * 1.15))) * (1.0 if t < 0.85 else 0.6) * (1.0 + 0.16 * (j % 2))
            curl = out * t ** 2.2
            y = y0 + tall * (t if t < 0.86 else 0.86 - (t - 0.86) * 0.9)
            for q in (-1, -0.45, 0, 0.45, 1):
                V.append((x + q * ww / 2, y - 0.012 * abs(q), z0 + curl + 0.03 * (1 - abs(q)) + 0.012 * (q == 0)))
        F.extend((k + j * 5 + i, k + j * 5 + i + 1, k + j * 5 + i + 6, k + j * 5 + i + 5) for j in range(rows) for i in range(4))
    for x in (-0.36, 0.0, 0.36):
        leaf(x * w, 0.0, h * 0.42, w * 0.34, d, 0.1)
    for x in (-0.18, 0.18):
        leaf(x * w, h * 0.1, h * 0.62, w * 0.34, d - 0.01, 0.13)
    for x in (-0.46, 0.46):
        leaf(x * w, h * 0.1, h * 0.6, w * 0.22, d - 0.02, 0.12)
    ob = manor.fab("acanthus", V, F, m, e, 50)
    ob.modifiers.new("dik", "SOLIDIFY").thickness = 0.02
    for s in (-1, 1):
        manor.tube([(s * w * (0.2 + 0.36 * t) + s * 0.05 * math.cos(t * 9) * (t > 0.55), h * (0.62 + 0.2 * t) + 0.05 * math.sin(t * 9) * (t > 0.55), d + 0.06 + 0.1 * t) for t in [i / 14 for i in range(15)]], 0.026, m, 6, "krul").parent = e
    kit.soft(e, "abacus", (0, h * 0.94, d / 2 + 0.05), (w * 1.22, h * 0.12, d + 0.24), m, 0.016, 2)


KROONLIJST = [(-0.1, 0.0), (0.05, 0.0), (0.05, 0.12), (0.09, 0.15), (0.12, 0.2), (0.3, 0.22), (0.3, 0.24), (0.62, 0.27), (0.62, 0.42), (0.66, 0.44), (0.74, 0.56), (0.78, 0.58), (0.78, 0.64), (-0.1, 0.72)]
ARCHITRAAF = [(-0.1, 0.0), (0.16, 0.0), (0.16, 0.16), (0.19, 0.17), (0.19, 0.36), (0.24, 0.42), (0.24, 0.46), (0.15, 0.48), (0.15, 0.98), (-0.1, 0.98)]
BAND = [(-0.1, 0.0), (0.05, 0.0), (0.08, 0.05), (0.08, 0.2), (0.16, 0.24), (0.2, 0.3), (0.2, 0.38), (0.06, 0.44), (-0.1, 0.46)]


# ── The Royal Palace ─────────────────────────────────────────────────────────────
def paleis_dam(root, p, w, h, d):
    """Jacob van Campen's town hall (1655), w wide, its cornice at h: a low ground floor with the seven small arches nobody
    could find the front door in, two giant orders of pilasters, each over a tall window and a small one, the middle seven
    bays forward under the pediment, the cupola with its ship. "lit": {window number: [room, strength]}, "sheet": words
    over the balcony, "lamps": watts of each floodlight under the water, "alive": which of them still burn (0 to 1 along it)."""
    r = random.Random(p.get("seed", 5))
    zand, dark, soot = builders.material(ZAND), builders.material({**ZAND, "color": [0.33, 0.29, 0.225]}), builders.material(SOOT)
    flat, white = builders.material({**ZAND, "color": [0.37, 0.325, 0.25]}), builders.material({**gevel.PAINT, "color": [0.2, 0.185, 0.15]})
    glass = gevel.combino._glass("oud_glas", (0.5, 0.54, 0.52), 0.85)
    n = p.get("bays", 23)
    bay, g0, top = w / n, 4.6, h - 1.75
    s1 = g0 + (top - g0) / 2
    m0, m1 = (n - 7) // 2, (n - 7) // 2 + 7
    fwd = 1.1
    out = lambda i: fwd if m0 <= i < m1 else 0.0
    # its openings: (bay, across from the bay's left, from, to)
    kinds = {"laag": (0.5, 1.5, 3.1), "hoog1": (0.56, g0 + 1.15, g0 + 4.35), "klein1": (0.56, g0 + 5.15, s1 - 1.45), "hoog2": (0.56, s1 + 0.95, s1 + 4.15), "klein2": (0.56, s1 + 4.95, top - 1.35)}
    if kinds["klein1"][2] - kinds["klein1"][1] < 0.9:
        kinds = {k: v for k, v in kinds.items() if not k.startswith("klein")}
    boog = (0.62, 0.0, 3.35)
    for i in range(n):
        arch = m0 <= i < m1
        rows = [boog] + [v for k, v in kinds.items() if k != "laag"] if arch else list(kinds.values())
        holes = [(bay / 2 - q, bay / 2 + q, a, b) for q, a, b in rows]
        acc = Acc()
        for u0, u1, v0, v1 in street.layout.cut_rects(bay, top, holes):
            acc.box((i * bay + u0, v0, out(i) - 0.7), (i * bay + u1, v1, out(i)))
        acc.build("paleismuur", flat, root, smooth=False)
    ground = lambda a, b, w0: museum.blocks(_at(root, a * bay, 0.0, w0), (b - a) * bay, 0.55, g0 - 0.15,
                                            [((i - a) * bay + bay / 2 - q, (i - a) * bay + bay / 2 + q, lo, hi) for i in range(a, b) for q, lo, hi in ([boog] if m0 <= i < m1 else [kinds["laag"]])], dark, r, 0.45, 1.3)
    ground(0, m0, 0.0), ground(m0, m1, fwd), ground(m1, n, 0.0)
    for x, s in ((m0 * bay, -1), (m1 * bay, 1)):                # (the middle's own two sides)
        manor.slab(lambda u, v, q, x=x, s=s: (x + s * q, v, u), -0.7, fwd, 0.0, top, -0.3, 0.0, flat, "wang", root)
    # the windows, one of each kind built and set down again and again
    number = 0
    lit = p.get("lit", {})
    for kind, (q, a, b) in kinds.items():
        some = {}
        for i in range(n):
            if kind == "laag" and m0 <= i < m1:
                continue
            number += 1
            glow = lit.get(str(number))
            key = json_key(glow) if glow else r.randrange(3)

            def one(e, glow=glow, key=key, a=a, b=b, q=q, kind=kind):
                rr = random.Random(f"{kind}{key}")
                gevel.window(e, -q, q, a, b, rr, white, glass, rr.choice((0.0, 0.1, 0.35)), tuple(glow) if glow else None, 0.4, 2, (2, 4) if b - a > 2 else (1, 2))
                gevel.sill(e, -q, q, a, zand, 0.12, 0.14)
                if kind != "laag":
                    manor.rings(at, -q - 0.15, q + 0.15, a, b + 0.15, [(0.0, -0.02), (0.0, 0.05), (0.012, 0.07), (0.05, 0.07), (0.06, 0.05), (0.13, 0.05), (0.14, 0.03), (0.15, -0.01)], zand, "omlijsting", e, cap=False, sides="lrt")
                if kind == "hoog1" or kind == "hoog2":          # a festoon under the little window: fruit and leaves on a string
                    F_ = Acc()
                    rg = random.Random(3)
                    for j in range(46):
                        t = j / 45
                        x, y = -0.52 + 1.04 * t, b + 0.62 - 0.3 * math.sin(math.pi * t)
                        fat = 0.05 + 0.05 * math.sin(math.pi * t)
                        F_.rod((x + rg.uniform(-fat, fat), y + rg.uniform(-fat, fat), 0.0), (x + rg.uniform(-fat, fat), y + rg.uniform(-fat, fat), 0.07 + fat), 0.05, 0.03, 6)
                    F_.build("festoen", zand, e)
            if key not in some:
                some[key] = stamped(root, one)
            some[key](bay * (i + 0.5), 0.0, out(i))
    # the seven arches: iron gates shut, dark behind
    iron = builders.material(gevel.IRON)

    def gate(e):
        q, a, b = boog
        spring = b - q
        kit.prism(e, "zwikkel", [(-q, b), (-q, spring)] + [(-q * math.cos(math.pi / 2 * j / 10), spring + q * math.sin(math.pi / 2 * j / 10)) for j in range(1, 11)], 0.5, flat, ((0, 0, -0.5), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
        kit.prism(e, "zwikkel", [(q, b), (0.0, b)] + [(q * math.sin(math.pi / 2 * j / 10), spring + q * math.cos(math.pi / 2 * j / 10)) for j in range(1, 11)], 0.5, flat, ((0, 0, -0.5), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
        line = [(-q, 0.0), (-q, spring)] + [(-q * math.cos(math.pi * j / 20), spring + q * math.sin(math.pi * j / 20)) for j in range(1, 20)] + [(q, spring), (q, 0.0)]
        sweep(e, line, [(0.0, -0.2), (0.0, 0.06), (0.03, 0.09), (0.14, 0.09), (0.17, 0.12), (0.22, 0.12), (0.24, 0.0)], zand, "boog")
        kit.soft(e, "sluitsteen", (0, b + 0.12, 0.1), (0.3, 0.42, 0.24), zand, 0.03, 2)
        bars = Acc()
        for j in range(11):
            x = -q + 2 * q * (j + 0.5) / 11
            t = spring + math.sqrt(max(0.0, q * q - x * x))
            bars.rod((x, 0.0, -0.3), (x, t, -0.3), 0.014, 0.014, 6)
        for y in (0.25, 1.3, 2.45):
            bars.box((-q, y, -0.32), (q, y + 0.05, -0.28))
        bars.build("hek", iron, e)
        kit.soft(e, "donker", (0, b / 2, -0.62), (2 * q, b, 0.04), builders.material({"color": [0.004, 0.004, 0.005], "rough": 0.9}), 0.0, 1)
    put = stamped(root, gate)
    for i in range(m0, m1):
        put(bay * (i + 0.5), 0.0, fwd)
    # the orders: base, shaft, capital; two of them up the front at every bay's edge
    for y0, y1 in ((g0 + 0.42, s1 - 0.36), (s1 + 0.42, top)):
        H = y1 - y0

        def pilaster(e, H=H):
            manor.wrap(e, 0.72, 0.16, 0.0, [(0.14, 0.0), (0.14, 0.14), (0.12, 0.16), (0.15, 0.2), (0.12, 0.25), (0.06, 0.29), (0.09, 0.33), (0.05, 0.37), (0.0, 0.4)], zand, "voet", cz=0.08)
            kit.soft(e, "schacht", (0, 0.4 + (H - 1.32) / 2, 0.08), (0.72, H - 1.32, 0.17), zand, 0.012, 2)
            c = builders.empty_at("kapiteel", (0, H - 0.92, 0), 0)
            c.parent = e
            capital(c, 0.72, 0.92, 0.16, zand)
        put = stamped(root, pilaster)
        for i in range(n + 1):
            put(min(max(bay * i, 0.4), w - 0.4), y0, fwd if m0 <= i <= m1 else 0.0)
    # the bands round it, the entablature, the attic
    for a, b, f in ((0.0, m0 * bay, 0.0), (m0 * bay - 0.35, m1 * bay + 0.35, fwd), (m1 * bay, w, 0.0)):
        go = lambda u, v, q, f=f: (u, v, q + f)
        for v, prof in ((g0 - 0.05, BAND), (s1 - 0.05, BAND), (top, ARCHITRAAF), (top + 0.98, KROONLIJST)):
            manor.run(go, a, b, v, prof, zand, "lijst", root)
        manor.run(go, a, b, 0.0, [(-0.1, 0.0), (0.18, 0.0), (0.18, 0.42), (0.1, 0.5), (-0.1, 0.55)], dark, "plint", root)
        teeth = Acc()
        for j in range(int((b - a) / 0.42)):
            u = a + 0.1 + j * 0.42
            teeth.box((u, top + 1.02, f + 0.05), (u + 0.2, top + 1.2, f + 0.5))
        teeth.build("klossen", zand, root, smooth=False)
        if f:                                                # (the pediment stands there)
            continue
        manor.slab(go, a, b, h - 0.2, h + 1.1, -0.7, 0.0, zand, "attiek", root)
        manor.run(go, a, b, h + 1.05, [(-0.75, 0.0), (0.12, 0.0), (0.16, 0.08), (0.16, 0.18), (-0.75, 0.24)], zand, "dekstuk", root)
    # the pediment: Amsterdam and the seas bringing her everything
    pc, pw = (m0 + m1) * bay / 2, (m1 - m0) * bay + 1.1
    rise = pw * 0.23
    base = h - 0.05
    kit.prism(root, "timpaan", [(-pw / 2 + 0.5, 0.0), (pw / 2 - 0.5, 0.0), (0.0, rise - 0.15)], 0.3, dark, ((pc, base, fwd - 0.3), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    t = math.atan2(rise, pw / 2)
    L = math.hypot(rise, pw / 2)
    for s in (1, -1):
        manor.run(lambda a, y, q, s=s: (pc + s * (-pw / 2 + a * math.cos(t) - y * math.sin(t)), base + a * math.sin(t) + y * math.cos(t), q + fwd), -0.1, L + 0.1, 0.0, KROONLIJST, zand, "helling", root)
    who = ["statue_scholar", "gladiator", "caryatid"]
    for j in range(15):
        u = (j - 7) / 7.6
        room = (rise - 0.7) * (1 - abs(u))
        if room > 0.5:
            name = "caryatid" if j == 7 else who[(j * 7) % 3]
            tall = {"statue_scholar": 3.5, "gladiator": 1.9, "caryatid": 2.3}[name]
            _figure(root, name, (pc + u * pw / 2 * 0.94, base + 0.12, fwd + 0.16), r.uniform(-140, -40), min(1.0, room / tall) * r.uniform(0.85, 1.0), (0 if j in (6, 7, 8) else math.copysign(min(38, 90 * abs(u) ** 1.6), -u)), zand)
    for x, y in ((pc, base + rise + 0.35), (pc - pw / 2 + 0.3, base + 0.6), (pc + pw / 2 - 0.3, base + 0.6)):        # bronze, on its corners: Peace, Prudence, Justice
        kit.soft(root, "voetstuk", (x, y + 0.3, fwd - 0.1), (1.1, 0.9, 1.1), zand, 0.03, 2)
        _figure(root, "caryatid", (x, y + 0.72, fwd - 0.1), -90, 1.35, 0, builders.material({"color": [0.05, 0.085, 0.07], "color2": [0.11, 0.17, 0.14], "rough": 0.5, "metal": 0.6, "noise": 0.8, "bevel": 0.0}))
    # its sides and the roof
    for x, s in ((0.0, -1), (w, 1)):
        side = lambda u, v, q, x=x, s=s: (x + s * q, v, -u)
        manor.slab(side, 0.0, d, 0.0, h + 1.1, -0.7, 0.0, flat, "zijmuur", root)
        for v, prof in ((g0 - 0.05, BAND), (s1 - 0.05, BAND), (top, ARCHITRAAF), (top + 0.98, KROONLIJST)):
            manor.run(side, 0.0, d, v, prof, zand, "lijst", root)
        holes_ = Acc()
        for j in range(8):
            for q, a, b in kinds.values():
                c = d * (j + 0.5) / 8
                lo, hi = side(c - q, a, 0.01), side(c + q, b, 0.03)
                holes_.box(tuple(map(min, lo, hi)), tuple(map(max, lo, hi)))
        holes_.build("zijramen", builders.material({"color": [0.012, 0.014, 0.017], "rough": 0.12}), root, smooth=False)
    lead = builders.material({"manor": "zink"})
    kit.prism(root, "dak", [(0.0, 0.0), (-d, 0.0), (-d * 0.72, 3.6), (-d * 0.28, 3.6)], w, lead, ((0, h + 0.4, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0)))
    cupola(root, w / 2, -d * 0.36, h + 1.0, zand, p)
    if p.get("sheet"):
        gevel.sheet(_at(root, pc, 0.0, fwd + 0.2), 0.0, g0 + 1.3, p["sheet"], r, 5.6, 2.3)
    # what still burns: the lamps let into the paving at its foot, a hand under the water, straight up it
    for x in p.get("alive", [0.2, 0.62]):
        u = w * x
        ld = bpy.data.lights.new("vloed", "SPOT")
        ld.energy, ld.color, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = p.get("lamps", 2600.0), (1.0, 0.7, 0.36), math.radians(74), 0.7, 0.05
        ob = bpy.data.objects.new("vloed", ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = root
        z = 2.3 + (fwd if m0 * bay < u < m1 * bay else 0.0)
        ob.location = builders.g2b((u, 0.12, z))
        ob.rotation_euler = _aim(ob.location, builders.g2b((u, h * 0.62, z - 2.1)))
        street.hide_panel(ob)
        kit.lathe(root, "grondspot", [(0.0, 0.0), (0.2, 0.0), (0.2, 0.03), (0.17, 0.035)], iron, (u, -0.01, z), 24)
        kit.lathe(root, "grondspot_glas", [(0.0, 0.03), (0.165, 0.03)], builders.emissive("grondspot", (1.0, 0.72, 0.4), 30.0), (u, 0.0, z), 24, caps=False)


def json_key(q):
    return "-".join(map(str, q))


def _aim(a, b):
    from mathutils import Vector
    return (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler()


def _at(root, x, y, z):
    e = builders.empty_at("plek", (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b((x, y, z))
    return e


def _figure(root, name, where, yaw, scale, lean, m):
    """A carved figure out of the scans, all of one stone."""
    data = _STONE.get((name, m.name))
    if data is None or data.name not in bpy.data.meshes:
        data = hero_props.library(name).data.copy()
        for i in range(len(data.materials)):
            data.materials[i] = m
        _STONE[(name, m.name)] = data
    return hero_props.place(root, name, data, where, yaw, 0.0, lean, scale)


_STONE = {}


def cupola(root, cx, cz, y, m, p):
    """The dome over the Citizens' Hall: a square base, an open drum of columns, ribs, a lantern, and a ship for a vane."""
    copper = builders.material({"color": [0.11, 0.2, 0.165], "color2": [0.05, 0.075, 0.065], "rough": 0.55, "metal": 0.4, "noise": 0.8, "streaks": 0.8, "bevel": 0.0})
    e = _at(root, cx, y, cz)
    kit.soft(e, "tamboer", (0, 1.9, 0), (11.6, 3.8, 11.6), m, 0.05, 2)
    manor.wrap(e, 11.6, 11.6, 3.7, KROONLIJST, m, "lijst", back=True)
    for s in (-1, 1):
        kit.soft(e, "hoek", (s * 5.2, 5.1, 5.2), (0.9, 1.5, 0.9), m, 0.04, 2)
    dial = builders.emissive("paleisklok", (1.0, 0.9, 0.68), p.get("clock", 0.0) or 0.25)
    kit.lathe(e, "klok", [(1.45, 0.0), (1.45, 0.14), (1.3, 0.16)], builders.material({"color": [0.4, 0.27, 0.07], "rough": 0.3, "metal": 1.0}), (0, 0, 0), 40).matrix_local = _facing(0, 1.95, 5.8)
    kit.lathe(e, "wijzerplaat", [(0.0, 0.15), (1.3, 0.15)], dial, (0, 0, 0), 40, caps=False).matrix_local = _facing(0, 1.95, 5.8)
    hands = Acc()
    for a, L, t in ((92, 0.7, 0.07), (18, 1.08, 0.05)):
        q = math.radians(a)
        hands.rod((0, 1.95, 5.99), (L * math.sin(q), 1.95 + L * math.cos(q), 5.99), t, t * 0.5, 4)
    hands.build("wijzers", builders.material({"color": [0.01, 0.01, 0.011], "rough": 0.4}), e)
    R = 4.3

    def one(q):
        museum.column(q, 0.0, 0.0, 0.0, 5.6, 0.36, m, flutes=14)
    put = stamped(e, one)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        put(R * math.cos(a), 4.4, R * math.sin(a))
    kit.lathe(e, "kern", [(2.6, 4.4), (2.6, 10.0)], builders.material({**ZAND, "color": [0.2, 0.17, 0.13]}), (0, 0, 0), 24)
    kit.lathe(e, "ring", [(4.9, 10.0), (4.9, 10.4), (5.0, 10.45), (5.0, 10.9), (5.3, 11.0), (5.45, 11.2), (5.45, 11.35), (4.6, 11.4)], m, (0, 0, 0), 64)
    dome = [(4.6 * math.cos(math.pi / 2 * t) ** 0.8 if t < 1 else 0.0, 11.4 + 4.4 * math.sin(math.pi / 2 * t)) for t in [i / 16 for i in range(17)]]
    dome = [(max(q, 0.9), v) for q, v in dome]
    kit.lathe(e, "koepel", dome, copper, (0, 0, 0), 64)
    for k in range(16):
        a = 2 * math.pi * k / 16
        manor.tube([((q + 0.03) * math.cos(a), v, (q + 0.03) * math.sin(a)) for q, v in dome], 0.075, copper, 6, "rib").parent = e
    kit.lathe(e, "lantaarn", [(1.15, 15.8), (1.15, 16.1), (0.75, 16.15), (0.75, 18.2), (1.1, 18.3), (1.1, 18.5), (0.7, 18.9), (0.28, 19.6), (0.1, 20.6), (0.0, 20.7)], copper, (0, 0, 0), 24)
    gold = builders.material({"color": [0.75, 0.5, 0.14], "rough": 0.28, "metal": 1.0, "bevel": 0.0})
    street.ball(e, "bol", (0, 20.9, 0), 0.3, gold, 16)
    hull = [(-0.95, 0.42), (-0.85, 0.1), (-0.4, 0.0), (0.5, 0.0), (0.95, 0.2), (1.1, 0.5), (0.6, 0.34), (-0.5, 0.32)]
    kit.prism(e, "schip", hull, 0.08, gold, ((0, 21.3, -0.04), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    ship = Acc()
    ship.rod((0, 21.0, 0), (0, 23.3, 0), 0.03, 0.02, 6)
    for x, y0, y1, q in ((-0.5, 21.75, 22.5, 0.26), (0.05, 21.7, 22.9, 0.36), (0.6, 21.8, 22.5, 0.24)):
        ship.quad((x - q, y0, 0.0), (x + q, y0, 0.0), (x + q * 0.8, y1, 0.0), (x - q * 0.8, y1, 0.0))
    ship.build("zeilen", gold, e, smooth=False)


def _facing(x, y, z):
    """A turned thing laid on a wall: its axis out of the wall (+z)."""
    from mathutils import Matrix, Vector
    return Matrix.Translation(Vector(builders.g2b((x, y, z)))) @ Matrix.Rotation(math.radians(90), 4, "X")


# ── The Nieuwe Kerk ──────────────────────────────────────────────────────────────
def nieuwe_kerk(root, p, w, h, d):
    """The transept front on the Dam (built from its left foot along x): brick with bands of stone, a window six lights wide
    under a rose of tracery, stepped buttresses with pinnacles, crockets up the gable, the little spire on the roof. Lit from
    inside: four hundred people had their lamps with them. "door": [u, w, h]: its own way in, the game's leaf in it."""
    r = random.Random(p.get("seed", 9))
    brick = {"manor": "gevelsteen", "ph": "medieval_red_brick", "tint": [0.56, 0.5, 0.47]}
    stone, dark = builders.material(ZAND), builders.material(SOOT)
    c, half = w / 2, w * 0.27
    gh, sill = w * 0.78, 5.0
    spring = h - 1.5
    glass = builders.material({"manor": "kerkglas", "glow": p.get("glow", 0.5)})
    du, dw, dh = p.get("door", [w / 2, 1.8, 2.6])
    head = spire_arch(c, spring, half, 24)
    top = max(y for _, y in head)
    reach = lambda y: half if y <= spring else (math.sqrt(max(0.0, (2 * half) ** 2 - (y - spring) ** 2)) - half if y < top else 0.0)
    edge = lambda y: w / 2 if y <= h else max(0.02, (w / 2) * (1 - (y - h) / gh))
    # the wall, course upon course, round the window's point
    ys = sorted({0.0, dh, sill, spring, h} | {h * i / 60 for i in range(61)} | {h + gh * i / 90 for i in range(91)} | {y for _, y in head})
    acc = Acc()
    face = lambda a, b, y0, y1, a1=None, b1=None: acc.quad((a, y0, 0.0), (b, y0, 0.0), (b if b1 is None else b1, y1, 0.0), (a if a1 is None else a1, y1, 0.0))
    for y0, y1 in zip(ys, ys[1:]):
        if y1 - y0 < 1e-4:
            continue
        L0, L1, q0, q1 = c - edge(y0), c - edge(y1), reach(y0 + 1e-4), reach(y1 - 1e-4)
        open_ = y0 >= sill - 1e-6 and y0 < top - 1e-6
        if open_:
            face(L0, c - q0, y0, y1, L1, c - q1)
            face(c + q0, c + edge(y0), y0, y1, c + q1, c + edge(y1))
        elif y1 <= dh + 1e-6:
            face(L0, du - dw / 2, y0, y1, L1)
            face(du + dw / 2, c + edge(y0), y0, y1, None, c + edge(y1))
        else:
            face(L0, c + edge(y0), y0, y1, L1, c + edge(y1))
    acc.build("kerkmuur", builders.material(brick), root, smooth=False)
    # the window: three orders of moulding stepping in, the glass, the tracery
    line = [(c - half, sill)] + head + [(c + half, sill)]
    sweep(root, line, [(0.0, -1.0), (0.0, -0.62), (0.1, -0.56), (0.16, -0.62), (0.16, -0.36), (0.28, -0.28), (0.36, -0.36), (0.36, -0.1), (0.46, 0.0), (0.6, 0.06), (0.72, 0.1), (0.8, 0.02)], stone, "dagkant")
    G = Acc()
    for y0, y1 in zip([sill] + [y for y in ys if y > sill], [y for y in ys if sill < y <= top + 1e-6]):
        G.quad((c - reach(y0 + 1e-4), y0, -0.8), (c + reach(y0 + 1e-4), y0, -0.8), (c + reach(y1 - 1e-4), y1, -0.8), (c - reach(y1 - 1e-4), y1, -0.8))
    G.build("glas", glass, root, smooth=False)
    rib = [(-0.09, -0.8), (-0.09, -0.66), (-0.035, -0.54), (0.035, -0.54), (0.09, -0.66), (0.09, -0.8)]
    fine = [(q * 0.62, o - 0.03) for q, o in rib]
    lights = 6
    lw = 2 * half / lights
    foot = spring - 0.4
    for i in range(1, lights):
        x = c - half + lw * i
        sweep(root, [(x, sill), (x, foot + (1.7 if i == 3 else 0.0))], rib if i in (2, 3, 4) else fine, stone, "stijl")
    for i in range(lights):
        x = c - half + lw * (i + 0.5)
        sweep(root, spire_arch(x, foot, lw / 2, 8), fine, stone, "lancet")
        ring(root, x, foot + lw * 0.34, lw * 0.2, fine, stone, 3)
    for s in (-1, 1):
        x = c + s * half / 2
        sweep(root, spire_arch(x, foot, half / 2, 14), rib, stone, "boog")
        ring(root, x, foot + half * 0.6, half * 0.21, fine, stone, 4)
    ring(root, c, foot + half * 1.12, half * 0.36, rib, stone, 6)
    for y in (sill + (foot - sill) * t for t in (0.25, 0.5, 0.75)):
        bar = Acc()
        bar.box((c - half, y - 0.05, -0.8), (c + half, y + 0.05, -0.64))
        bar.build("brugijzer", stone, root, smooth=False)
    manor.run(at, c - half - 0.8, c + half + 0.8, sill - 0.42, [(-0.8, 0.42), (-0.1, 0.0), (0.12, 0.0), (0.26, 0.08), (0.26, 0.16), (0.0, 0.4)], stone, "waterslag", root)
    # bands, a base, a moulding under the window
    free = lambda u0, u1, v0, v1: not (u1 > du - dw / 2 - 0.62 and u0 < du + dw / 2 + 0.62 and v0 < dh + 2.2)
    for y in [1.0 + 1.3 * i for i in range(int((h + gh * 0.8) / 1.3))]:
        q, e = (reach(y) if y > sill else 0.0), edge(y + 0.3)
        for a, b in ((c - e, c - q - 0.82 if q else (du - dw / 2 - 0.62 if y < dh + 2.2 else c)), (c + q + 0.82 if q else (du + dw / 2 + 0.62 if y < dh + 2.2 else c), c + e)):
            if b - a > 0.3:
                manor.slab(at, a, b, y, y + 0.17, -0.05, 0.022, dark, "speklaag", root)
    for a, b in ((0.0, du - dw / 2 - 0.6), (du + dw / 2 + 0.6, w)):
        manor.run(at, a, b, 0.0, [(-0.1, 0.0), (0.24, 0.0), (0.24, 0.62), (0.1, 0.78), (-0.1, 0.8)], dark, "plint", root)
    kit.soft(root, "donker", (du, dh / 2, -3.0), (dw + 3.0, dh + 1.4, 0.05), builders.material({"color": [0.02, 0.013, 0.008], "rough": 0.95, "bevel": 0.0}), 0.002, 1)      # (what the open door shows until the church is drawn behind it)
    # the portal: the game's door under a pointed, moulded arch, saints' niches empty since 1578
    line = [(du - dw / 2, 0.0), (du - dw / 2, dh)] + spire_arch(du, dh, dw / 2, 12)[1:-1] + [(du + dw / 2, dh), (du + dw / 2, 0.0)]
    sweep(root, line, [(0.0, -0.4), (0.0, 0.02), (0.07, 0.07), (0.12, 0.0), (0.2, 0.0), (0.26, 0.12), (0.34, 0.18), (0.42, 0.1), (0.5, 0.1), (0.6, 0.0)], stone, "portaal")
    F_ = [(x, y) for x, y in spire_arch(du, dh, dw / 2, 12)]
    kit.prism(root, "boogveld", F_, 0.2, dark, ((0, 0, -0.32), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    ring(root, du, dh + dw * 0.4, dw * 0.22, [(q * 0.5, o + 0.72) for q, o in rib], stone, 4)
    manor.run(at, du - dw / 2, du + dw / 2, dh - 0.02, [(-0.4, 0.0), (0.04, 0.0), (0.06, 0.06), (0.06, 0.14), (-0.4, 0.18)], stone, "latei", root)
    # the buttresses
    for u in (0.0, w):
        lo = 0.0
        for hi, out, wide in ((h * 0.42, 2.0, 1.7), (h * 0.8, 1.35, 1.5), (h + 1.6, 0.75, 1.3)):
            manor.slab(at, u - wide / 2, u + wide / 2, lo, hi, -0.4, out, builders.material(brick), "steunbeer", root)
            kit.prism(root, "afzaat", [(0.0, 0.0), (out + 0.1, 0.0), (out + 0.1, 0.12), (out - 0.6, 0.75), (0.0, 0.75)], wide + 0.12, stone, ((u - wide / 2 - 0.06, hi, 0.0), (0, 0, 1), (0, 1, 0), (1, 0, 0)))
            y = lo + 1.0
            while y < hi - 0.5:
                manor.slab(at, u - wide / 2 - 0.02, u + wide / 2 + 0.02, y, y + 0.17, 0.0, out + 0.02, dark, "speklaag", root)
                y += 1.3
            lo = hi
        pinnacle(root, u, h + 1.7, 0.2, 5.6, stone, r)
    # the gable's coping, with its crockets, and a cross
    t = math.atan2(gh, w / 2)
    L = math.hypot(gh, w / 2)
    for s in (1, -1):
        rake = lambda a, y, q, s=s: (c + s * (-w / 2 + a * math.cos(t) - y * math.sin(t)), h + a * math.sin(t) + y * math.cos(t), q)
        manor.run(rake, 0.4, L, 0.0, [(-0.6, 0.0), (0.12, 0.0), (0.2, 0.08), (0.2, 0.2), (0.06, 0.32), (-0.6, 0.34)], stone, "dekzerk", root)
        for k in range(12):
            x, y, z = rake(L * (k + 0.8) / 12.5, 0.36, 0.0)
            crocket(root, x, y, z, 0.42, stone)
    pinnacle(root, c, h + gh, 0.0, 2.6, stone, r)
    slate = builders.material({"color": [0.035, 0.037, 0.043], "rough": 0.4, "noise": 0.7, "noise_scale": 14.0, "bevel": 0.0})
    kit.prism(root, "kerkdak", [(0.1, 0.0), (w - 0.1, 0.0), (c, gh - 0.1)], d, slate, ((0, h, -d - 1.2), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    lead = builders.material({"manor": "zink"})
    tz, ty, S = -d * 0.55, h + gh - 1.0, p.get("spire", 13.0)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        manor.tube([(c + 1.2 * math.cos(a), ty, tz + 1.2 * math.sin(a)), (c + 1.2 * math.cos(a), ty + 4.4, tz + 1.2 * math.sin(a))], 0.12, lead, 6, "stijl").parent = root
    kit.lathe(root, "dakruiter", [(1.5, 0.0), (1.5, 1.2), (1.35, 1.3)], lead, (c, ty, tz), 8, smooth=False)
    kit.lathe(root, "dakruiter", [(1.55, 4.3), (1.6, 4.6), (1.1, 5.0), (0.7, 6.6), (0.1, 4.6 + S), (0.0, 4.7 + S)], lead, (c, ty, tz), 8, smooth=False)
    street.ball(root, "bol", (c, ty + 4.7 + S * 0.96, tz), 0.24, builders.material({"color": [0.7, 0.46, 0.13], "rough": 0.3, "metal": 1.0, "bevel": 0.0}), 14)


def ring(root, x, y, q, profile, m, foils):
    """A circle of tracery with its cusps."""
    n = 40
    sweep(root, [(x + q * math.cos(2 * math.pi * i / n), y + q * math.sin(2 * math.pi * i / n)) for i in range(n + 1)], profile, m, "roos")
    small = [(a * 0.55, b) for a, b in profile]
    s = q * math.sin(math.pi / foils) / (1 + math.sin(math.pi / foils))
    for k in range(foils):
        a = 2 * math.pi * k / foils + math.pi / 2
        cx, cy = x + (q - s) * math.cos(a), y + (q - s) * math.sin(a)
        sweep(root, [(cx + s * math.cos(a + math.radians(-112 + 224 * i / 14)), cy + s * math.sin(a + math.radians(-112 + 224 * i / 14))) for i in range(15)], small, m, "lob")


def crocket(root, x, y, z, s, m):
    kit.lathe(root, "hogel", [(0.12 * s, 0.0), (0.2 * s, 0.25 * s), (0.45 * s, 0.5 * s), (0.5 * s, 0.7 * s), (0.3 * s, 0.86 * s), (0.0, 0.9 * s)], m, (x, y - 0.05, z), 7)


def pinnacle(root, x, y, z, tall, m, r):
    """A little spire: a square post with gablets, a pyramid with buds up its corners, a knot on top."""
    q = tall * 0.11
    kit.soft(root, "pinakel", (x, y + tall * 0.17, z), (2 * q, tall * 0.34, 2 * q), m, 0.02, 2)
    manor.wrap(_at(root, x, y, z), 2 * q, 2 * q, tall * 0.33, [(0.0, 0.0), (0.09, 0.05), (0.09, 0.14), (0.0, 0.2)], m, "kraag", back=True)
    kit.lathe(root, "spits", [(q * 1.32, 0.0), (0.05, tall * 0.62), (0.0, tall * 0.62)], m, (x, y + tall * 0.35, z), 4, smooth=False).rotation_euler[2] = 0.0
    for k in range(4):
        for j in range(5):
            t = (j + 0.6) / 5.6
            a = math.pi / 2 * k
            crocket(root, x + q * 1.32 * (1 - t) * math.cos(a), y + tall * (0.35 + 0.62 * t), z + q * 1.32 * (1 - t) * math.sin(a), 0.05 * tall * (1.1 - 0.5 * t), m)
    crocket(root, x, y + tall * 0.94, z, 0.11 * tall, m)


# ── The National Monument ────────────────────────────────────────────────────────
def dam_monument(root, p, w, h, d):
    """Oud and Raedecker, 1956: a pillar of travertine 22 m high on a ring of steps, on its front four men in chains and over
    them a woman with a child, a man standing on either side, two lions in front on drums of their own, behind it the curved
    wall with the provinces' urns. Candles stand on the steps ("candles": how many)."""
    r = random.Random(p.get("seed", 3))
    steen, donker = builders.material(TRAVERTIJN), builders.material({**TRAVERTIJN, "color": [0.33, 0.31, 0.27]})
    R, rise, tread = w / 2, 0.17, 0.62
    n = 6
    prof = []
    for i in range(n):                                       # the steps, each nosing worn round
        q = R - i * tread
        prof += [(q, i * rise), (q, (i + 1) * rise - 0.025), (q - 0.008, (i + 1) * rise - 0.008), (q - 0.03, (i + 1) * rise)]
    kit.lathe(root, "treden", prof + [(0.0, n * rise)], donker, (0, 0, 0), 128)
    joints = Acc()
    for i in range(n):
        q = R - i * tread
        for k in range(26 - i):
            a = 2 * math.pi * (k + 0.5 * (i % 2)) / (26 - i)
            joints.rod((q * math.cos(a) * 1.0005, i * rise + 0.01, q * math.sin(a) * 1.0005), (q * math.cos(a) * 1.0005, (i + 1) * rise - 0.01, q * math.sin(a) * 1.0005), 0.007, 0.007, 4)
    joints.build("voegen", builders.material({"color": [0.02, 0.018, 0.015], "rough": 0.9}), root)
    base = n * rise
    # the pillar: four-sided, round-edged, drawing in; laid in courses of slabs
    y, k, V, F = base, 0, [], []
    H = h - base
    side = lambda t: 1.55 - 0.72 * t                          # half its width
    rows = 24
    for j in range(rows):
        a, b = base + H * j / rows, base + H * (j + 1) / rows
        for yy, inn in ((a, 0.02), (a + 0.02, 0.0), (b - 0.02, 0.0), (b, 0.02)):
            q = side((yy - base) / H) - inn
            for i in range(32):
                t = 2 * math.pi * (i + 0.5) / 32
                e = 5.0                                      # (a squared circle)
                m_ = (abs(math.cos(t)) ** e + abs(math.sin(t)) ** e) ** (-1 / e)
                V.append((q * m_ * math.cos(t), yy, q * m_ * math.sin(t)))
    rings_ = len(V) // 32
    F = [(j * 32 + i, j * 32 + (i + 1) % 32, (j + 1) * 32 + (i + 1) % 32, (j + 1) * 32 + i) for j in range(rings_ - 1) for i in range(32)] + [tuple((rings_ - 1) * 32 + i for i in range(32))]
    manor.fab("pyloon", V, F, steen, root, 30)
    kit.soft(root, "sokkel", (0, base + 0.55, 0.25), (4.3, 1.1, 3.9), steen, 0.05, 3)
    # the figures: the war on its front, resistance at its sides, peace over them
    front = base + 1.1
    f = side(0.1)
    for x, name, yaw, s, z in ((0.0, "gladiator", -90, 1.42, 0.5), (-1.5, "gladiator", 128, 1.3, 0.1), (1.5, "gladiator", 20, 1.3, 0.1)):
        _figure(root, name, (x, front, f + z), yaw, s, 0, steen)
    kit.soft(root, "nis", (0, front + 3.75, side(0.24) + 0.1), (1.7, 0.4, 0.9), steen, 0.06, 3)
    _figure(root, "caryatid", (0, front + 3.95, side(0.3) + 0.32), -90, 1.05, 0, steen)
    for s in (-1, 1):
        kit.soft(root, "zijsokkel", (s * 2.75, base + 0.7, 0.1), (1.2, 1.4, 1.2), steen, 0.04, 3)
        _figure(root, "caryatid" if s < 0 else "statue_scholar", (s * 2.75, base + 1.4, 0.1), -90 - s * 24, 0.95 if s < 0 else 0.7, 0, steen)
    chain = builders.material({"color": [0.05, 0.043, 0.035], "rough": 0.5, "metal": 0.8, "rust": 0.4, "bevel": 0.0})
    for x0, x1, yy in ((-1.6, -0.2, 1.7), (0.2, 1.6, 1.65), (-0.5, 0.5, 2.6)):
        manor.tube([(x0 + (x1 - x0) * i / 16, front + yy - 0.28 * math.sin(math.pi * i / 16), f + 0.95) for i in range(17)], 0.03, chain, 6, "keten").parent = root
    # the lions, each on a drum in front
    for s in (-1, 1):
        x, z = s * 3.6, R - 3.1
        kit.lathe(root, "trommel", [(1.02, 0.0), (1.02, 0.12), (0.92, 0.16), (0.92, 1.35), (1.0, 1.39), (1.02, 1.46), (1.0, 1.52), (0.0, 1.54)], steen, (x, base - 0.34, z), 56)
        _figure(root, "marble_lion", (x, base + 1.18, z), -90 + s * 14, p.get("lion", 1.45), 0, steen)
    # the wall behind, with the earth of eleven provinces and one colony let into it
    a0, a1, q = math.radians(200), math.radians(340), R + 0.9
    m, V, F = 56, [], []
    sec = [(0.0, 0.0), (0.0, 2.75), (-0.05, 2.8), (-0.05, 2.95), (0.6, 2.95), (0.6, 2.8), (0.55, 2.75), (0.55, 0.0)]
    for i in range(m + 1):
        a = a0 + (a1 - a0) * i / m
        V += [((q + o) * math.cos(a), v, (q + o) * math.sin(a)) for o, v in sec]
    k = len(sec)
    F = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(m) for j in range(k - 1)] + [tuple(range(k)), tuple(m * k + j for j in range(k))]
    manor.fab("urnenmuur", V, F, steen, root, 30)
    for i in range(12):
        a = a0 + (a1 - a0) * (i + 0.5) / 12
        e = _at(root, (q - 0.01) * math.cos(a), 1.75, (q - 0.01) * math.sin(a))
        e.rotation_euler[2] = -a + math.pi / 2 + math.pi
        kit.soft(e, "urnnis", (0, 0, 0), (0.62, 0.78, 0.06), donker, 0.02, 2)
        kit.lathe(e, "urn", [(0.07, -0.26), (0.09, -0.24), (0.06, -0.2), (0.17, -0.02), (0.19, 0.1), (0.13, 0.2), (0.11, 0.24), (0.15, 0.27), (0.0, 0.33)], chain, (0, 0, 0.1), 20)
    # the dead's names in chalk round the lowest steps, and nine-day candles, most of them out now
    import bloemen
    for j in range(p.get("groups", 9)):
        i = r.randrange(0, 5)
        a = math.radians(r.uniform(20, 160))
        q = R - i * tread - tread * 0.5
        e = _at(root, q * math.cos(a), (i + 1) * rise, q * math.sin(a))
        e.rotation_euler[2] = math.pi / 2 - a
        bloemen.noveenkaarsen(e, {"count": max(3, p.get("candles", 90) // p.get("groups", 9)), "seed": 40 + j, "out": 0.4, "power": p.get("candle_power", 4.0)}, 2.0, 0.2, 0.3)


# ── The wheel's stage ────────────────────────────────────────────────────────────
def opstap(root, p, w, h, d):
    """Where you got into the wheel: a deck of chequer plate on trestles, steps, rails worn bright, the ticket booth with its
    lamp on and a queue-line of ropes; what a fairground really stands on."""
    r = random.Random(p.get("seed", 4))
    iron = builders.material({"color": [0.24, 0.245, 0.25], "rough": 0.38, "metal": 0.85, "noise": 0.6, "rust": 0.25, "grime": 0.7, "silt": 0.6, "bevel": 0.003})
    red = builders.material({"manor": "paint", "color": [0.2, 0.018, 0.014], "rough": 0.35, "noise": 0.6, "grime": 1.0, "silt": 0.7, "bevel": 0.003})
    wood = builders.material({"manor": "wood", "color": [0.11, 0.075, 0.05], "dull": 1.0})
    planks = int(w / 0.2)
    for i in range(planks):
        x = -w / 2 + w * (i + 0.5) / planks
        kit.soft(root, "dekplank", (x, h - 0.03 + r.uniform(-0.004, 0.004), 0), (w / planks - 0.012, 0.05, d), wood, 0.006, 2)
    frame = Acc()
    for x in (-w / 2, -w / 6, w / 6, w / 2):
        for z in (-d / 2 + 0.05, d / 2 - 0.05):
            frame.box((x - 0.04, 0.0, z - 0.04), (x + 0.04, h - 0.05, z + 0.04))
        frame.box((x - 0.04, h - 0.16, -d / 2), (x + 0.04, h - 0.06, d / 2))
    for z in (-d / 2 + 0.05, d / 2 - 0.05):
        frame.box((-w / 2, h - 0.2, z - 0.03), (w / 2, h - 0.06, z + 0.03))
        for x in (-w / 2, -w / 6, w / 6):
            frame.rod((x, 0.05, z), (x + w / 3, h - 0.12, z), 0.018, 0.018, 6)
    frame.build("onderstel", iron, root, smooth=False)
    steps = 3
    for i in range(steps):
        kit.soft(root, "trede", (w * 0.12, h * (steps - i - 0.5) / steps - 0.05, d / 2 + 0.16 + 0.3 * i), (1.7, 0.045, 0.3), iron, 0.008, 2)
    for x in (w * 0.12 - 0.87, w * 0.12 + 0.87):              # (what the treads hang between)
        kit.prism(root, "trapboom", [(d / 2, h), (d / 2, h - 0.3), (d / 2 + 0.95, 0.0), (d / 2 + 1.2, 0.0)], 0.04, iron, ((x, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0)))
    rails = Acc()
    for a, b in ((-w / 2, w * 0.12 - 0.9), (w * 0.12 + 0.9, w / 2)):
        m = max(1, round((b - a) / 1.1))
        for i in range(m + 1):
            rails.rod((a + (b - a) * i / m, h, d / 2 - 0.05), (a + (b - a) * i / m, h + 1.02, d / 2 - 0.05), 0.021, 0.021, 10)
        for y in (0.52, 1.02):
            rails.rod((a, h + y, d / 2 - 0.05), (b, h + y, d / 2 - 0.05), 0.021, 0.021, 10)
    rails.build("leuning", iron, root)
    # the booth: panelled, a lit window, its prices
    x = -w / 2 + 1.0
    kit.soft(root, "kassa", (x, h + 0.55, -0.1), (1.6, 1.1, 1.4), red, 0.02, 3)
    for y0, y1, m in ((1.1, 2.05, None), (2.05, 2.5, red)):
        if m:
            kit.soft(root, "kap", (x, h + 2.3, -0.1), (1.9, 0.42, 1.7), m, 0.06, 4)
    posts = Acc()
    for sx in (-0.76, 0.76):
        for sz in (-0.76, 0.56):
            posts.box((x + sx - 0.035, h + 1.08, sz - 0.035), (x + sx + 0.035, h + 2.12, sz + 0.035))
    posts.build("stijlen", red, root, smooth=False)
    glass = gevel.combino._glass("oud_glas", (0.5, 0.54, 0.52), 0.85)
    kit.mesh("loketruit", [(x - 0.73, h + 1.1, 0.59), (x + 0.73, h + 1.1, 0.59), (x + 0.73, h + 2.1, 0.59), (x - 0.73, h + 2.1, 0.59)], [(0, 1, 2, 3)], glass, root)
    kit.lathe(root, "peertje", [(0.0, 0.0), (0.035, 0.03), (0.04, 0.06), (0.02, 0.1), (0.0, 0.11)], builders.emissive("kassalamp", (1.0, 0.72, 0.4), 40.0), (x, h + 1.86, -0.1), 14)
    ob = street.area_light(root, (x, h + 1.8, -0.1), 0.1, 0.1, p.get("power", 40.0), (1.0, 0.72, 0.42), "kassalicht")
    ob.data.type, ob.data.shadow_soft_size = "POINT", 0.04
    street.text(root, p.get("name", "KAARTJES"), (x, h + 2.3, 0.76), 0.2, builders.emissive("kassabord", (1.0, 0.8, 0.5), 2.0), "DejaVuSans-Bold.ttf", 0.01)


# ── The carousel ─────────────────────────────────────────────────────────────────
def peer(root, pts, colour, strength, r=0.032, dead=0.0, rng=None):
    """A string of lamps, each one round; some have gone."""
    on, off = Acc(), Acc()
    for x, y, z in pts:
        acc = off if rng and rng.random() < dead else on
        k, m = len(acc.v), 8
        for v, q in ((-1.0, 0.35), (-0.5, 0.9), (0.15, 1.0), (0.7, 0.72), (1.0, 0.2)):
            acc.v += [(x + r * q * math.cos(2 * math.pi * i / m), y + r * v, z + r * q * math.sin(2 * math.pi * i / m)) for i in range(m)]
        acc.f += [(k + j * m + i, k + j * m + (i + 1) % m, k + (j + 1) * m + (i + 1) % m, k + (j + 1) * m + i) for j in range(4) for i in range(m)]
    on.build("peertjes", builders.emissive("peertje_%d_%d" % (int(colour[2] * 100), int(strength)), colour, strength), root)
    off.build("peertjes_uit", builders.material({"color": [0.12, 0.1, 0.075], "rough": 0.15, "bevel": 0.0}), root)


def hero_props_there(name):
    """Is a scan on this machine? (A draft can do without the horses; it says so.)"""
    if (hero_props.CACHE / name / f"{name}.blend").exists():
        return True
    print(f"[dam] no {name} here: left out")
    return False


_PAARD = {}


def _paard_mesh():
    """Poly Haven's porcelain horse (CC0), off its wooden foot: its mesh, a metre and a half high, its head at -x."""
    me = _PAARD.get("mesh")
    try:
        if me is not None and me.users >= 0:
            return me
    except ReferenceError:
        pass
    a = surfaces.asset("horse_statue_01")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(surfaces.Path(a["_dir"]) / a["gltf"]))
    new = [o for o in bpy.data.objects if o not in before]
    src = next(o for o in new if o.type == "MESH")
    me = src.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context="FACES")
    lo = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co = (v.co.x * 7.4, v.co.y * 7.4, (v.co.z - lo) * 7.4)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < 0.115 for v in f.verts)], context="FACES")      # (and off the puddle of china it stands in)
    bm.to_mesh(me)
    bm.free()
    for o in new:
        bpy.data.objects.remove(o)
    _PAARD["mesh"], _PAARD["bare"] = me, {}
    return me


def paard(root, at, yaw, size, k, brass):
    """One of the roundabout's horses, on its pole: painted, varnished, saddled, with a hundred years of children's hands on it."""
    me = _paard_mesh()
    coat = ([0.58, 0.54, 0.45], [0.58, 0.54, 0.45], [0.05, 0.032, 0.024], [0.3, 0.29, 0.28], [0.24, 0.1, 0.045])[k % 5]
    trim = ([0.36, 0.02, 0.016], [0.02, 0.07, 0.15], [0.4, 0.26, 0.05])[k % 3]
    e = _at(root, *at)
    e.rotation_euler[2] = math.radians(yaw)
    e.scale = (size, size, size)
    mine = _PAARD["bare"].get(k % 5)
    if mine is None:
        mine = _PAARD["bare"][k % 5] = me.copy()
        while len(mine.materials) > 1:
            mine.materials.pop()
        mine.materials[0] = builders.material({"color": coat, "rough": 0.2, "noise": 0.35, "grime": 0.8, "coat": 1.0, "bevel": 0.0})
    ob = bpy.data.objects.new("draaipaard", mine)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = e, (0.2, 0.0, -0.09)           # (the pole goes through its middle)
    paint = builders.material({"color": trim, "rough": 0.25, "noise": 0.4, "grime": 0.8, "coat": 1.0, "bevel": 0.0})
    seat = _at(e, 0.28, 0.7, 0.0)                          # (its back climbs to its neck at half a right angle)
    seat.rotation_euler[1] = math.radians(30)
    kit.soft(seat, "dek", (0.0, 0.0, 0.0), (0.46, 0.05, 0.4), paint, 0.024, 3)
    kit.soft(seat, "zadel", (0.02, 0.045, 0.0), (0.32, 0.06, 0.26), brass, 0.028, 4)
    kit.soft(seat, "lepel", (0.15, 0.1, 0.0), (0.05, 0.13, 0.26), paint, 0.024, 3)
    e.rotation_euler = (0.0, 0.0, 0.0)
    turn = mathutils.Matrix.Rotation(math.radians(yaw), 4, "Z") @ mathutils.Matrix.Rotation(math.radians(-24 - 5 * math.sin(k * 1.9)), 4, "Y")      # (reared up as it was made: laid forward, it gallops)
    e.rotation_euler = turn.to_euler()


def draaimolen(root, p, w, h, d):
    """A roundabout of 1905, w across: three rings of galloping horses stopped at their own heights on twisted brass, a drum of
    clouded mirrors in gilt, a canvas roof in red and cream, painted shields round its edge, a lamp every hand's breadth.
    "power": the light its lamps throw; "dead": the share of them that's gone; "gone": poles whose horse isn't there."""
    r = random.Random(p.get("seed", 6))
    R, deck = w / 2, 0.52
    wood = builders.material({"manor": "wood", "color": [0.13, 0.085, 0.052], "dull": 1.0})
    red = builders.material({"manor": "paint", "color": [0.21, 0.018, 0.014], "rough": 0.35, "noise": 0.6, "grime": 0.9, "silt": 0.7, "bevel": 0.002})
    cream = builders.material({"manor": "paint", "color": [0.44, 0.38, 0.26], "rough": 0.4, "noise": 0.6, "grime": 1.0, "silt": 0.7, "bevel": 0.002})
    gilt = builders.material({"color": [0.62, 0.4, 0.12], "color2": [0.3, 0.17, 0.05], "rough": 0.34, "metal": 0.95, "noise": 0.7, "bevel": 0.0})
    brass = builders.material({"color": [0.6, 0.4, 0.15], "rough": 0.24, "metal": 1.0, "noise": 0.5, "bevel": 0.0})
    warm = tuple(p.get("color", (1.0, 0.72, 0.4)))
    V, F = [], []                                            # the deck: boards like a cake's slices, a worn nosing
    n = 72
    for i in range(n):
        a, b = 2 * math.pi * i / n + 0.003, 2 * math.pi * (i + 1) / n - 0.003
        y, k = deck + r.uniform(-0.005, 0.005), len(V)
        V += [(q * math.cos(t), v, q * math.sin(t)) for v in (y, y - 0.05) for q, t in ((1.6, a), (R, a), (R, b), (1.6, b))]
        F += [(k, k + 1, k + 2, k + 3), (k + 1, k + 5, k + 6, k + 2), (k, k + 4, k + 5, k + 1), (k + 2, k + 6, k + 7, k + 3)]
    manor.fab("dek", V, F, wood, root, 20)
    kit.lathe(root, "rand", [(R - 0.02, 0.1), (R + 0.02, 0.1), (R + 0.02, 0.42), (R + 0.06, 0.45), (R + 0.06, 0.53), (R - 0.05, 0.545)], red, (0, 0, 0), 96, caps=False)
    kit.lathe(root, "voet", [(R - 0.5, 0.0), (R - 0.5, 0.12)], builders.material({"color": [0.01, 0.01, 0.01], "rough": 0.9}), (0, 0, 0), 48, caps=False)
    kit.lathe(root, "opstapring", [(R + 0.05, 0.24), (R + 0.42, 0.24), (R + 0.42, 0.18), (R + 0.05, 0.18)], wood, (0, 0, 0), 72, caps=False)
    eaves, top = h * 0.66, h
    # the drum: twelve sides, mirrors and painted boards by turns, a rail, a cornice
    m, q = 12, 1.55
    mirror = builders.material({"color": [0.55, 0.53, 0.5], "color2": [0.2, 0.18, 0.15], "rough": 0.09, "metal": 1.0, "noise": 0.85, "noise_scale": 5.0, "bevel": 0.0})
    for i in range(m):
        a = 2 * math.pi * (i + 0.5) / m
        e = _at(root, q * math.cos(a), deck, q * math.sin(a))
        e.rotation_euler[2] = math.pi / 2 - a
        half = q * math.tan(math.pi / m) + 0.005
        manor.slab(at, -half, half, 0.0, eaves - deck + 0.4, -0.08, 0.0, red, "wand", e)
        for y0, y1, mat in ((0.12, 0.85, cream), (1.0, eaves - deck - 0.35, mirror if i % 2 == 0 else cream)):
            manor.rings(at, -half + 0.05, half - 0.05, y0, y1, [(0.0, 0.0), (0.0, 0.03), (0.015, 0.045), (0.04, 0.04), (0.055, 0.02), (0.07, 0.012)], gilt, "lijst", e, cap=False)
            manor.slab(at, -half + 0.11, half - 0.11, y0 + 0.06, y1 - 0.06, 0.0, 0.014, mat, "spiegel", e)
        if i % 2:
            manor.scroll(lambda u, v, o=0.0: (u, v, 0.03 + o), 0.0, (1.0 + eaves - deck - 0.35) / 2, 0.8, 1.4, 1, 0.018, gilt).parent = e
    kit.lathe(root, "kroon", [(q + 0.02, eaves - 0.25), (q + 0.16, eaves - 0.2), (q + 0.2, eaves - 0.08), (q + 0.3, eaves), (q + 0.3, eaves + 0.06), (q, eaves + 0.1)], gilt, (0, 0, 0), 12, smooth=False, caps=False)
    # the canvas: each slice hanging a little between its ribs, and its underside
    slices, rows, sub = 24, 8, 4
    V, F, tone = [], [], []
    for i in range(slices):
        for j in range(rows + 1):
            t = j / rows
            for c in range(sub + 1):
                a = 2 * math.pi * (i + c / sub) / slices
                x = c / sub
                rr = 0.18 + (R + 0.25 - 0.18) * t
                y = top + (eaves + 0.45 - top) * (t ** 0.82) - 0.1 * t * math.sin(math.pi * x)
                V.append((rr * math.cos(a), y, rr * math.sin(a)))
                tone.append(i % 2)
        k = len(V) - (rows + 1) * (sub + 1)
        F += [(k + j * (sub + 1) + c, k + j * (sub + 1) + c + 1, k + (j + 1) * (sub + 1) + c + 1, k + (j + 1) * (sub + 1) + c) for j in range(rows) for c in range(sub)]
    ob = kit.mesh("zeil", V, F, builders.material({"manor": "zeildoek", "through": p.get("through", 0.22)}), root, smooth=True)
    lay = ob.data.attributes.new("baan", "FLOAT", "POINT")
    lay.data.foreach_set("value", [float(t) for t in tone])
    ribs = Acc()
    for i in range(slices):
        a = 2 * math.pi * i / slices
        ribs.rod((0.2 * math.cos(a), top - 0.12, 0.2 * math.sin(a)), (R * math.cos(a), eaves + 0.36, R * math.sin(a)), 0.035, 0.03, 6)
        ribs.rod((q * math.cos(a), eaves + 0.05, q * math.sin(a)), (R * math.cos(a), eaves + 0.3, R * math.sin(a)), 0.03, 0.03, 6)
    ribs.build("spanten", wood, root)
    kit.lathe(root, "knop", [(0.28, top - 0.1), (0.3, top), (0.12, top + 0.12), (0.2, top + 0.3), (0.16, top + 0.45), (0.05, top + 0.55), (0.03, top + 1.1), (0.0, top + 1.12)], gilt, (0, 0, 0), 20)
    # the shields round its edge, each a painted board in a gilt scroll, and the lamps between and beneath them
    name = p.get("name", "DRAAIMOLEN")
    edge = R + 0.27
    for i in range(slices):
        a = 2 * math.pi * (i + 0.5) / slices
        e = _at(root, edge * math.cos(a), eaves + 0.02, edge * math.sin(a))
        e.rotation_euler[2] = math.pi / 2 - a
        half = edge * math.tan(math.pi / slices)
        bow = [(-half, 0.0), (-half, 0.5)] + [(-half + 2 * half * t / 12, 0.5 + 0.24 * math.sin(math.pi * t / 12) ** 0.8) for t in range(1, 12)] + [(half, 0.5), (half, 0.0)] + [(half - 2 * half * t / 12, -0.13 * math.sin(math.pi * t / 12)) for t in range(1, 12)]
        kit.prism(e, "schild", [(0.0, 0.25)] + bow + [bow[0]], 0.04, cream if i % 2 else red, ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
        sweep(e, bow + [bow[0]], [(-0.03, 0.03), (-0.025, 0.07), (0.0, 0.08), (0.025, 0.06), (0.03, 0.03)], gilt, "krullijst")
        manor.scroll(lambda u, v, o=0.0: (v * 0.9, 0.27 + u * 0.4, 0.05 + o), 0.0, 0.0, 0.62, 1.3, 1 if i % 2 else -1, 0.014, gilt).parent = e
    pts = [((edge + 0.09) * math.cos(t), eaves + 0.02 - 0.12 * abs(math.sin(t * slices / 2)), (edge + 0.09) * math.sin(t)) for t in [2 * math.pi * i / 192 for i in range(192)]]
    peer(root, pts, warm, p.get("glow", 14.0), 0.03, p.get("dead", 0.12), r)
    pts = [((q + 0.33 + (R - q - 0.5) * j / 9) * math.cos(a), eaves + 0.0 + 0.23 * j / 9, (q + 0.33 + (R - q - 0.5) * j / 9) * math.sin(a)) for a in [2 * math.pi * i / 12 for i in range(12)] for j in range(10)]
    peer(root, pts, warm, p.get("glow", 14.0), 0.028, p.get("dead", 0.12), r)
    # the horses: heads away to the left, as they run on the continent
    gone = p.get("gone", [5])
    j = 0
    for rr, count in ((R - 0.95, 10), (R - 2.05, 8), (R - 3.05, 6)):
        for i in range(count):
            a = 2 * math.pi * (i + (0.5 if count == 8 else 0.0)) / count + 0.1
            x, z = rr * math.cos(a), rr * math.sin(a)
            lift = 0.32 + 0.26 * math.sin(i * 2.4 + rr)
            top_y = eaves + 0.3 * (rr - q) / (R - q)
            V, F, k, rows_ = [], [], 8, 60
            for u in range(rows_ + 1):
                y = deck + (top_y - deck) * u / rows_
                for c in range(k):
                    t = 2 * math.pi * c / k
                    qq = 0.021 + 0.007 * math.cos(2 * (t - y * 9.0))
                    V.append((x + qq * math.cos(t), y, z + qq * math.sin(t)))
            F = [(u * k + c, u * k + (c + 1) % k, (u + 1) * k + (c + 1) % k, (u + 1) * k + c) for u in range(rows_) for c in range(k)]
            manor.fab("stang", V, F, brass, root, 60)
            j += 1
            if j in gone:
                continue
            s = 1.0 if rr > R - 1.5 else 0.88 if rr > R - 2.5 else 0.76
            if not hero_props_there("draaipaard"):
                paard(root, (x, deck + lift, z), -math.degrees(a) - 90, s, j, brass)
                continue
            hero_props.place(root, "draaipaard", at=(x, deck + lift, z), yaw=-math.degrees(a) + 90, roll=r.uniform(-1, 1), scale=s)
    for a in (0.6, 2.7, 4.8):                                # what they light: the deck, the horses, the water round it
        ob = street.area_light(root, ((R - 1.6) * math.cos(a), eaves - 0.15, (R - 1.6) * math.sin(a)), 0.1, 0.1, p.get("power", 260.0), warm, "molenlicht")
        ob.data.type, ob.data.shadow_soft_size = "POINT", 0.12


def boomvoet(root, p, w, h, d):
    """Where the Christmas tree stood, until the water lifted it out: its steel foot, empty, the wedges it was held by, the four cables
    that did not hold it, and what came off it. (The tree itself lies in the Kalverstraat.)"""
    r = random.Random(p.get("seed", 24))
    steel = builders.material({"color": [0.1, 0.11, 0.1], "rough": 0.5, "metal": 0.7, "noise": 0.7, "grime": 0.9, "rust": 0.5, "bevel": 0.0})
    wood = builders.material({"ph": "wood_planks_grey", "tint": [0.6, 0.5, 0.38], "scale": 1.0, "wet": 0.7, "bevel": 0.004})
    kit.lathe(root, "koker", [(0.44, 0.0), (0.44, 0.95), (0.5, 0.97), (0.5, 1.03), (0.4, 1.03), (0.4, 0.1), (0.0, 0.1)], steel, (0, 0, 0), 40)
    for k in range(4):
        a = math.pi / 2 * k + 0.3
        e = _at(root, 0, 0, 0)
        e.rotation_euler[2] = a
        kit.soft(e, "ligger", (1.05, 0.1, 0), (1.5, 0.2, 0.2), steel, 0.008, 2)
        kit.prism(e, "schoor", [(0.44, 0.2), (1.5, 0.2), (0.44, 0.85)], 0.03, steel, ((0, 0, -0.015), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
        kit.soft(e, "betonblok", (1.8, 0.2, 0), (0.62, 0.4, 0.62), builders.material({"color": [0.17, 0.165, 0.15], "rough": 0.85, "grime": 1.0, "bevel": 0.0}), 0.03, 3)
        wedge = kit.soft(e, "wig", (0.33, 1.02 + r.uniform(0, 0.12), 0.0), (0.07, 0.5, 0.16), wood, 0.006, 2)
        wedge.rotation_euler[1] = math.radians(r.uniform(-14, 14))
        pts, x, y, z, way = [], 1.8, 0.42, 0.0, r.uniform(-0.5, 0.5)                      # a cable, slack, off across the stones
        for i in range(40):
            pts.append((x, max(0.012, y), z))
            way += r.gauss(0, 0.16)
            x, z, y = x + 0.13 * math.cos(way), z + 0.13 * math.sin(way), y - 0.075
        manor.tube(pts, 0.009, steel, 6, "tuidraad").parent = e
    balls = [builders.material({"color": c, "rough": 0.12, "metal": 0.9, "noise": 0.2, "grime": 0.5, "bevel": 0.0}) for c in ([0.42, 0.02, 0.016], [0.5, 0.33, 0.08])]
    for _ in range(p.get("balls", 34)):
        a, q, k = r.uniform(0, 6.283), 0.9 + r.expovariate(0.55), r.uniform(0.045, 0.09)
        kit.lathe(root, "kerstbal", [(k * math.sin(math.pi * j / 10), k - k * math.cos(math.pi * j / 10)) for j in range(11)], r.choice(balls), (q * math.cos(a), 0.0, q * math.sin(a)), 16)


kit.PROPS.update({"boomvoet": boomvoet, "draaimolen": draaimolen, "paleis_dam": paleis_dam, "nieuwe_kerk": nieuwe_kerk, "dam_monument": dam_monument, "opstap": opstap})
