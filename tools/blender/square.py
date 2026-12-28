# damned_waters/tools/blender/square.py
# Purpose: what Rembrandtplein is made of besides its fronts and its tram: the hole where the paving fell in, the
# crowd barriers the evacuation was queued up behind, neon bent into shapes, and a birthday in a café window.
#   {"type": "kuil", "pos": .., "size": [w, 0.1, d], "deep": 3.1, "seed": 3, "material": {...}}   the hole (fills its rectangle, water and all)
#   {"type": "politieauto", "pos": .., "yaw": .., "roll": .., "size": [4.6, 1.5, 1.8]}            the police car that went in
#   {"type": "hek", "pos": .., "yaw": .., "size": [7.5, 1.1, 0.5], "down": [1]}                   barriers, hooked end to end
#   {"type": "neon", "pos": .., "yaw": .., "size": [2, 2, 0.2], "shape": "moon", "color": .., "dead": [0]}
#   feest(root, ...)   the birthday: gevel.inside() lays it when a shop has "party"
#
# ELI5: the square's props box. The hole is a tablecloth of bricks with the table gone from under its middle.
import math
import random

import bpy
from mathutils import noise

import builders
import hero_props
import kit
import manor
import street


# ── The hole ──────────────────────────────────────────────────────────────────────
def schots(root, r, sx, sz, brick, earth):
    """A slab of the street, broken out of it whole: bricks on top, the sand it lay in under them."""
    rim = [(u * sx / 2 * r.uniform(0.8, 1.14), v * sz / 2 * r.uniform(0.8, 1.14)) for u, v in ((-1, -0.8), (-0.5, -1.02), (0.15, -0.9), (0.6, -1.05), (1, -0.6), (0.88, -0.05), (1.06, 0.5), (0.8, 1), (0.25, 0.86), (-0.3, 1.05), (-0.8, 0.9), (-1.05, 0.35), (-0.9, -0.2))]
    m = len(rim)
    vs = [(u, y, v) for y in (0.0, -0.14) for u, v in rim]
    ob = kit.mesh("schots", vs, [tuple(range(m))[::-1], tuple(range(m, 2 * m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], brick, root)
    ob.data.materials.append(earth)
    for f in ob.data.polygons[1:]:
        f.material_index = 1
    shift = (r.uniform(0, 5), r.uniform(0, 5))
    for li in ob.data.polygons[0].loop_indices:
        q = ob.data.uv_layers[0].data[li]
        q.uv = (q.uv[0] + shift[0], q.uv[1] + shift[1])
    kit.bevel(ob, 0.016, 2)
    return ob


def kuil(root, p, w, h, d):
    """The street, a rectangle of it, fallen into the garage under it: the paving sags to a ragged lip and breaks into
    slabs; then sand, then the garage's concrete roof with its steel torn out, and the dark. The water on the street goes
    over the edge in sheets ("water": its level) and lies black at the bottom."""
    r, seed, deep = random.Random(p.get("seed", 3)), p.get("seed", 3), p.get("deep", 3.1)
    level, water = p.get("level", 0.0), p.get("water", 0.015)
    ox, oz = p["pos"][0], p["pos"][2]
    brick = builders.material(p.get("material", {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}))
    earth = builders.material({"ph": "brown_mud_02", "tint": [0.36, 0.29, 0.21], "scale": 1.5, "wet": 0.9, "silt": 0.0})
    concrete = builders.material({"color": [0.17, 0.165, 0.155], "color2": [0.1, 0.098, 0.092], "rough": 0.75, "noise": 1.0, "noise_scale": 9.0, "grime": 1.0, "streaks": 0.9, "silt": 0.3, "bevel": 0.0})
    dark = builders.material({"color": [0.022, 0.021, 0.02], "color2": [0.012, 0.012, 0.012], "rough": 0.7, "noise": 1.0, "noise_scale": 3.0, "grime": 1.0, "silt": 0.2, "bevel": 0.0})
    small = min(w, d) / 2

    def lip(a):
        """How far out the hole reaches in this direction, as a share of the rectangle's half."""
        c, s = math.cos(a), math.sin(a)
        return 0.68 + 0.2 * noise.noise((c * 1.3, s * 1.3, seed * 1.7)) + 0.1 * noise.noise((c * 3.4, s * 3.4, seed + 5.0)) + 0.035 * noise.noise((c * 11, s * 11, seed))

    def inside(x, z):
        """>0 in the hole, <0 on the street: metres (roughly) from the lip."""
        u, v = 2 * x / w, 2 * z / d
        q = math.hypot(u, v)
        return (lip(math.atan2(v, u)) - q) * small if q > 1e-6 else small

    def fall(k, x, z):
        """How far down it is, k metres in from the lip: a ledge of sand, the broken roof, then the floor and what lies on it."""
        k += 0.09 * noise.noise((x * 2.3, z * 2.3, 2.0))
        y, prev = 0.0, (0.0, 0.0)
        for q in ((0.1, 0.5), (0.3, 1.05), (0.42, 1.12), (0.47, 1.5), (0.6, deep), (1.4, deep - 0.25), (2.4, deep), (9.0, deep)):
            if k < q[0]:
                return prev[1] + (q[1] - prev[1]) * max(0.0, k - prev[0]) / (q[0] - prev[0])
            prev = q
        return deep

    step = 0.085
    nx, nz = int(w / step), int(d / step)
    at = lambda i, j: (-w / 2 + w * i / nx, -d / 2 + d * j / nz)
    K, V, S = {}, [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = at(i, j)
            k = K[i, j] = inside(x, z)
            y = level + 0.026 * (0.75 * noise.noise(((x + ox) * 0.42, (z + oz) * 0.55, 1.0)) + 0.35 * noise.noise(((x + ox) * 1.5, (z + oz) * 1.4, 4.0)))
            y -= 0.12 * max(0.0, 1 + min(k, 0.0) / 1.1) ** 2                                # it sags before it breaks
            S.append((x, min(water, y + 0.014) if k > -0.2 else water, z))
            if k > 0:
                y -= fall(k, x, z) - 0.12 * noise.noise((x * 1.9, z * 1.9, 9.0))
            V.append((x, y, z))
    c = nx + 1
    P, E, C, G, F = [], [], [], [], []
    for j in range(nz):
        for i in range(nx):
            q = (j * c + i, (j + 1) * c + i, (j + 1) * c + i + 1, j * c + i + 1)
            most, low = max(K[i + a, j + b] for a, b in ((0, 0), (1, 0), (0, 1), (1, 1))), min(V[v][1] for v in q)
            (P if most <= 0.0 else E if low > level - 1.2 else C if low > level - 1.75 else G).append(q)
            if most <= 0.06:
                F.append(q)
    for name, Q, m in (("kuil_straat", P, brick), ("kuil_zand", E, earth), ("kuil_beton", C, concrete), ("kuil_garage", G, dark)):
        ob = manor.fab(name, V, Q, m, root, 40)
        if m is brick:                                                   # (its bricks run on from the street's)
            for q in ob.data.uv_layers[0].data:
                q.uv = (q.uv[0] + ox, q.uv[1] - oz)
    sheet = p.get("film", {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018})
    ob = manor.fab("water_film", S, F, builders.material(sheet), root, 180)                    # what stands on the street, as far as the edge
    ob.pass_index = manor.WET_INDEX
    kit.mesh("kelderwater", [(-w * 0.42, level - deep + 0.18, -d * 0.42), (-w * 0.42, level - deep + 0.18, d * 0.42), (w * 0.42, level - deep + 0.18, d * 0.42), (w * 0.42, level - deep + 0.18, -d * 0.42)], [(0, 1, 2, 3)],
             builders.material(dict(sheet, ripple=0.3, mud=0.2)), root)
    ground = lambda x, z: V[min(nz, max(0, round((z + d / 2) / d * nz))) * c + min(nx, max(0, round((x + w / 2) / w * nx)))][1]
    on = lambda a, k: ((lip(a) - k / small) * w / 2 * math.cos(a), (lip(a) - k / small) * d / 2 * math.sin(a))        # (the spot k metres in, that way)

    # the paving that broke off: slabs of a square metre or so, bricks still in their sand; at the lip, and down there
    n = int((w + d) * 1.7)
    for t in range(n):
        a = 2 * math.pi * (t + r.uniform(-0.35, 0.35)) / n
        down = r.random() < 0.36
        k = r.uniform(0.9, 2.2) if down else r.uniform(-0.35, 0.18)
        x, z = on(a, k)
        sx, sz = r.uniform(0.6, 1.5), r.uniform(0.5, 1.1)
        ob = schots(root, r, sx, sz, brick, earth)
        way = math.atan2(z / d, x / w)
        if down:
            ob.location, ob.rotation_euler = builders.g2b((x, ground(x, z) + 0.25, z)), (r.gauss(0, 0.5), r.gauss(0, 0.5), r.uniform(0, 6.28))
        else:                                                            # it leans toward the middle, its back edge up
            ob.location = builders.g2b((x, level + 0.03 - 0.3 * max(0.0, k + 0.1), z))
            ob.rotation_euler = (math.radians(r.gauss(0, 5)), math.radians(-(10 + 60 * max(0.0, k + 0.2) + r.uniform(0, 9))), -way)
    clink = builders.material({"ph": "medieval_red_brick", "tint": [0.32, 0.26, 0.24], "scale": 1.0, "wet": 0.9, "silt": 0.5, "bevel": 0.0})
    base = kit.soft(root, "klinker", (0, 0, 0), (0.2, 0.052, 0.098), clink, 0.006, 2)
    for t in range(p.get("bricks", 420)):                                # bricks that came loose
        x, z = on(r.uniform(0, 2 * math.pi), r.gauss(0.0, 0.5) if t % 3 else r.uniform(0.6, 3.0))
        ob = base if t == 0 else base.copy()                             # (one brick, many times: they share their mesh)
        if t:
            bpy.context.scene.collection.objects.link(ob)
        ob.location, ob.rotation_euler = builders.g2b((x, ground(x, z) + 0.03, z)), (r.gauss(0, 0.5), r.gauss(0, 0.5), r.uniform(0, 6.28))

    # the steel out of the roof, a torn sewer, a bundle of cables
    steel = builders.material({"color": [0.11, 0.055, 0.03], "rough": 0.7, "metal": 0.4, "noise": 0.8, "grime": 0.6, "bevel": 0.0})
    for t in range(64):
        a, far = r.uniform(0, 2 * math.pi), r.uniform(0.25, 0.95)
        q, bend, y = on(a, 0.3), r.uniform(-0.1, 0.75), level - r.choice((1.2, 1.38))
        side_ = r.gauss(0, 0.16)
        pts = [(q[0] * (1 - 0.1 * far * u) - side_ * u * u * math.sin(a), y - bend * far * u * u, q[1] * (1 - 0.1 * far * u) + side_ * u * u * math.cos(a)) for u in (0, 0.25, 0.5, 0.75, 1.0)]
        reach = math.hypot(pts[-1][0] - pts[0][0], pts[-1][2] - pts[0][2]) or 1.0
        pts = [(pts[0][0] + (x - pts[0][0]) * far / reach, y_, pts[0][2] + (z - pts[0][2]) * far / reach) for x, y_, z in pts]
        manor.tube(pts, 0.008, steel, 6, "wapening").parent = root
    clay = builders.material({"color": [0.2, 0.09, 0.05], "rough": 0.5, "noise": 0.6, "grime": 1.2, "silt": 0.6, "bevel": 0.0})
    grey = builders.material({"color": [0.16, 0.17, 0.17], "rough": 0.5, "noise": 0.4, "grime": 1.2, "silt": 0.6, "bevel": 0.0})
    hollow = builders.material({"color": [0.02, 0.018, 0.014], "rough": 0.7, "bevel": 0.0})
    for a, m, q, y in ((p.get("sewer", 200), clay, 0.2, -0.62), (p.get("drain", 65), grey, 0.08, -0.45)):
        a = math.radians(a)
        (x0, z0), (x1, z1) = on(a, -0.8), on(a, 0.75)
        L = math.hypot(x1 - x0, z1 - z0)
        cs, sn = (x1 - x0) / L, (z1 - z0) / L
        steps = [(x0 + (x1 - x0) * t / 6, level + y - 0.02 * t, z0 + (z1 - z0) * t / 6) for t in range(7)]
        manor.tube(steps, q, m, 28, "riool").parent = root
        manor.tube(steps[::-1], q * 0.86, hollow, 28, "riool").parent = root
        ring = [(x1 + q * 0.93 * math.cos(t) * -sn, level + y - 0.12 + q * 0.93 * math.sin(t), z1 + q * 0.93 * math.cos(t) * cs) for t in (math.tau * k / 28 for k in range(29))]
        manor.tube(ring, q * 0.09, m, 6, "mof").parent = root
    for k in range(5):
        a = math.radians(p.get("cables", 300) + 3 * k)
        col = ([0.02, 0.02, 0.02], [0.32, 0.09, 0.01], [0.02, 0.02, 0.02], [0.02, 0.05, 0.16], [0.1, 0.1, 0.1])[k]
        pts = [(*on(a, -0.3 + 0.17 * t), 0) for t in range(8)]
        manor.tube([(x + 0.05 * math.sin(t * 1.3 + k), level - 0.42 - 0.02 * k - (0.035 + 0.012 * k) * t * t, z + 0.06 * math.sin(t * 0.9 + 2 * k)) for t, (x, z, _) in enumerate(pts)], 0.016 if k % 2 else 0.026,
                   builders.material({"color": col, "rough": 0.5, "noise": 0.4, "grime": 0.8, "bevel": 0.0}), 8, "kabel").parent = root

    # a column of the garage, still holding up nothing, its hazard stripes to the height of a bumper
    for a, k in p.get("pillars", ((40, 1.0),)):
        x, z = on(math.radians(a), k)
        kit.lathe(root, "kolom", [(0.27, -deep), (0.27, -1.62), (0.24, -1.5), (0.0, -1.46)], concrete, (x, level, z), 36)
        kit.lathe(root, "kolomband", [(0.274, -deep), (0.274, -deep + 1.1)], builders.material({"pattern": "stripes", "colors": [[0.45, 0.27, 0.01], [0.015, 0.015, 0.015]], "width": 0.3, "grime": 1.2, "bevel": 0.0}), (x, level, z), 36)

    # the water going over, wherever the lip lies lowest
    white = builders.material({"manor": "falling", "bevel": 0.0})
    for t in range(p.get("falls", 9)):
        a0, wide = 2 * math.pi * (t + r.uniform(-0.3, 0.3)) / p.get("falls", 9), r.uniform(0.09, 0.26)
        nu, vs, leap = 14, [], r.uniform(0.5, 0.85)
        prof = [(-0.12, level - 0.05), (0.02, level - 0.12), (0.16, level - 0.3), (0.3, level - 0.72), (0.42, level - 1.3), (0.5, level - 2.0), (0.56, level - deep + 0.2)]
        for i in range(nu + 1):
            a = a0 + wide * (2 * i / nu - 1)
            for k, y in prof:
                x, z = on(a, k * leap / 0.56 + 0.03 * math.sin(i * 2.1 + y * 2))
                vs.append((x, y + 0.02 * math.sin(i * 1.7), z))
        m = len(prof)
        manor.fab("waterval", vs, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(nu) for j in range(m - 1)], white, root, 180)


def politieauto(root, p, w, h, d):
    """The police car, given the night the scanned wrecks were given: rain, mud to the sills and over its badges, glass
    gone dull; a real light bar, still going round. (Its nose along +x.)"""
    import licensed
    holder, _ = licensed.place(root, "car_v70", w, d * 1.04, color=(0.5, 0.51, 0.52), livery="police")
    done = {}
    for ob in holder.children:
        if ob.name.startswith("livery_bar"):
            ob.hide_render = ob.hide_viewport = True
            continue
        ob.data = ob.data.copy()
        for s in ob.material_slots:
            if s.material is None:
                continue
            if s.material.name not in done:
                m = done[s.material.name] = s.material.copy()
                m.name = "politie_" + s.material.name
                hero_props.finish(m, "politieauto")
            s.material = done[s.material.name]
    base = builders.material({"color": [0.012, 0.012, 0.013], "rough": 0.4, "noise": 0.3, "grime": 0.6, "bevel": 0.0})
    x, y, blue = p.get("bar_at", 0.42), p.get("bar_high", 1.49), (0.02, 0.12, 1.0)
    for z in (-0.42, 0.42):
        kit.soft(root, "bar_foot", (x, y, z), (0.1, 0.07, 0.05), base, 0.01, 2)
    kit.soft(root, "bar", (x, y + 0.055, 0), (0.24, 0.035, 1.12), base, 0.014, 3)
    kit.soft(root, "bar_top", (x, y + 0.125, 0), (0.22, 0.016, 1.1), base, 0.008, 2)
    lens = builders.material({"color": [0.004, 0.02, 0.16], "rough": 0.12, "noise": 0.2, "bevel": 0.0})
    for k in range(10):                                                  # half of it bright: it was photographed mid-turn
        z = -0.5 + 1.0 * (k + 0.5) / 10
        kit.soft(root, "bar_lens", (x, y + 0.095, z), (0.225, 0.05, 0.094), builders.emissive("politie_blauw", blue, 34.0) if k in (0, 1, 2, 7, 8) else lens, 0.012, 3)
    for z, power in ((-0.4, 0.5), (0.4, 0.5)):
        ob = street.area_light(root, (x, y + 0.2, z), 0.3, 0.3, p.get("power", 160.0) * power, blue, "zwaailicht")
        ob.data.type, ob.data.shadow_soft_size = "POINT", 0.06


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


# ── Neon, bent ────────────────────────────────────────────────────────────────────
def _arc(cx, cy, q, a, b, n=24):
    return [(cx + q * math.cos(math.radians(a + (b - a) * i / n)), cy + q * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]


def _round(P, n=6):
    """The same strokes with their bends bent, as glass is (a curve through the points)."""
    Q, out = [P[0]] + list(P) + [P[-1]], []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        for t in (k / n for k in range(n)):
            out.append(tuple(0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    return out + [P[-1]]


def shape(kind):
    """The strokes of a sign, in a box from -1 to 1: [(which colour, points), ...]."""
    if kind == "moon":
        cx, R, lo, hi, r1 = -0.08, 0.92, 80.0, 320.0, 0.8               # a crescent: two arcs that share its horns
        p, q = _arc(cx, 0, R, lo, lo, 1)[0], _arc(cx, 0, R, hi, hi, 1)[0]
        mx, my, half = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, math.dist(p, q) / 2
        off = math.sqrt(r1 * r1 - half * half)
        ux, uy = (q[1] - p[1]) / (2 * half), -(q[0] - p[0]) / (2 * half)     # (from the horns' middle, away from the moon's own)
        s = 1 if (mx - cx) * ux + my * uy > 0 else -1
        ox, oy = mx + s * ux * off, my + s * uy * off
        a0, a1 = (math.degrees(math.atan2(v[1] - oy, v[0] - ox)) % 360 for v in (p, q))
        star = [(0.52 + 0.21 * math.sin(math.pi * k / 5) * (1 if k % 2 == 0 else 0.42), 0.16 + 0.21 * math.cos(math.pi * k / 5) * (1 if k % 2 == 0 else 0.42)) for k in range(11)]
        return [(0, _arc(cx, 0, R, lo, hi, 44)), (0, _arc(ox, oy, r1, a0, a1 + (360 if a1 < a0 else 0), 34)), (1, _arc(cx, 0, 0.8, lo + 42, hi - 42, 34)), (2, star)]
    if kind == "star":
        pt = lambda q: [(q * (1 if k % 2 == 0 else 0.42) * math.sin(math.pi * k / 5), q * (1 if k % 2 == 0 else 0.42) * math.cos(math.pi * k / 5)) for k in range(11)]
        return [(0, pt(1.0)), (1, pt(0.78)), (2, pt(0.5))]
    if kind == "glass":                                                  # a cocktail, its stick and its cherry
        return [(0, [(-0.8, 0.75), (0.8, 0.75), (0.0, -0.1), (-0.8, 0.75)]), (0, [(0.0, -0.1), (0.0, -0.82)]), (0, [(-0.42, -0.86), (0.42, -0.86)]), (1, [(-0.58, 0.52), (0.58, 0.52)]), (2, [(-0.1, 0.3), (0.62, 1.0)]), (2, _arc(0.05, 0.42, 0.11, 0, 360, 16))]
    if kind == "calf":                                                   # a calf's head: horns, ears, muzzle
        half = lambda s: [(0, _round([(s * a, b) for a, b in ((0.0, 0.34), (0.3, 0.36), (0.4, 0.2), (0.34, -0.2), (0.24, -0.6), (0.0, -0.74))])), (0, _round([(s * a, b) for a, b in ((0.3, 0.36), (0.6, 0.46), (0.74, 0.72), (0.66, 1.0))])), (1, [(s * a, b) for a, b in ((0.42, 0.22), (0.74, 0.28), (0.92, 0.08), (0.62, 0.02), (0.4, 0.1))]), (2, _arc(s * 0.2, 0.08, 0.05, 0, 360, 12)), (2, _arc(s * 0.1, -0.52, 0.035, 0, 360, 10))]
        return half(1) + half(-1)
    if kind == "mic":                                                    # a microphone, and what comes out of it
        return [(0, _arc(-0.25, 0.4, 0.42, 0, 360, 30)), (0, [(-0.64, 0.52), (0.14, 0.52)]), (0, [(-0.64, 0.28), (0.14, 0.28)]), (1, [(-0.45, 0.02), (-0.36, -0.9), (-0.14, -0.9), (-0.05, 0.02)]), (2, _arc(-0.25, 0.4, 0.66, -40, 40, 14)), (2, _arc(-0.25, 0.4, 0.88, -36, 36, 14))]
    if kind == "arrow":                                                  # down, and in
        return [(0, [(-0.3, 1.0), (0.3, 1.0), (0.3, -0.1), (0.72, -0.1), (0.0, -1.0), (-0.72, -0.1), (-0.3, -0.1), (-0.3, 1.0)]), (1, [(0.0, 0.8), (0.0, -0.62)])]
    raise KeyError(kind)


def neon(root, p, w, h, d):
    """A sign in glass tube on a dark sheet-iron back, off the wall on its brackets; its back faces -z. "color": up
    to three; "dead": strokes that have gone out; "light": what it throws on the street."""
    cols = p.get("color", [[1.0, 0.2, 0.5]])
    cols = cols if isinstance(cols[0], (list, tuple)) else [cols]
    iron = builders.material({"color": [0.007, 0.007, 0.009], "rough": 0.32, "noise": 0.4, "grime": 0.35, "streaks": 0.3, "rust": 0.0, "silt": 0.0, "bevel": 0.0})
    out = builders.material({"color": [0.12, 0.12, 0.13], "rough": 0.12, "bevel": 0.0})
    kit.soft(root, "neonbak", (0, 0, 0.1), (w * 1.12, h * 1.12, 0.07), iron, 0.03, 3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            manor.tube([(sx * w * 0.42, sy * h * 0.42, 0.1), (sx * w * 0.42, sy * h * 0.42, -0.1)], 0.018, iron, 8, "beugel").parent = root
    q, dead = p.get("tube", 0.011 + 0.004 * max(w, h)), set(p.get("dead", ()))
    for i, (c, pts) in enumerate(shape(p["shape"])):
        c = cols[c % len(cols)]
        m = out if i in dead else builders.emissive("neon_%d_%d_%d" % tuple(int(99 * v) for v in c), c, p.get("strength", 7.0))
        manor.tube([(x * w / 2, y * h / 2, 0.19) for x, y in pts], q, m, 8, "neon").parent = root
    if p.get("light"):
        ob = street.area_light(root, (0, 0, 0.3), w, h, p["light"], tuple(cols[0]), "neon_light")
        ob.visible_glossy = False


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
SHELLS = [[0.02, 0.055, 0.06], [0.085, 0.012, 0.014], [0.014, 0.015, 0.018], [0.2, 0.2, 0.195], [0.03, 0.035, 0.075], [0.13, 0.085, 0.02], [0.05, 0.065, 0.04]]


def koffer(root, r, x, z, yaw, lying=False, small=False):
    """A hard-shell case on wheels: ribbed, its zip round the middle, its handle left up, a label tied to it."""
    k = r.uniform(0.94, 1.12) * (0.72 if small else 1.0)
    w, h, d = 0.43 * k, 0.62 * k, 0.25 * k
    shell = builders.material({"color": r.choice(SHELLS), "rough": 0.32, "noise": 0.5, "noise_scale": 20.0, "grime": 0.8, "streaks": 0.7, "silt": 0.8, "bevel": 0.0})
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


def weekendtas(root, r, x, z, yaw):
    """A soft holdall, sagging, its straps fallen over it."""
    c = r.choice(SHELLS)
    cloth = builders.material({"color": [v * 0.8 for v in c], "rough": 0.75, "noise": 0.8, "noise_scale": 60.0, "grime": 0.7, "silt": 0.8, "bevel": 0.0})
    strap = builders.material({"color": [0.014, 0.013, 0.012], "rough": 0.6, "noise": 0.4, "silt": 0.7, "bevel": 0.0})
    e = builders.empty_at("tas", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((x, 0.0, z)), (0, 0, math.radians(yaw))
    L, W2, H = r.uniform(0.5, 0.66), r.uniform(0.13, 0.17), r.uniform(0.24, 0.31)
    n, m, seed = 28, 13, r.random() * 50
    V = []
    for i in range(m):
        t = i / (m - 1)
        end = (1 - abs(2 * t - 1) ** 7) ** 0.5
        for j in range(n):
            a = 2 * math.pi * j / n
            y = 0.5 + 0.5 * math.sin(a)
            fat = 1.0 - 0.32 * y ** 2                         # (flat on the ground, drawn in to the zip)
            q = noise.noise((t * 4, math.cos(a) * 2, seed + y * 2)) * 0.028
            sag = 0.045 * math.sin(t * math.pi) * y
            V.append(((t - 0.5) * L, max(0.004, (y * H - sag + q) * (0.35 + 0.65 * end)), (math.cos(a) * W2 * fat + q) * end))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    kit.mesh("tas", V, F, cloth, e, smooth=True)
    for s in (-1, 1):
        P = [(-L * 0.24, H * 0.2, s * W2 * 0.96), (-L * 0.22, H * 0.7, s * W2 * 0.86), (-L * 0.12, H * 1.02, s * W2 * 0.5), (0.0, H * 1.05 - 0.02, s * W2 * 0.2), (L * 0.13, H * 1.0, s * W2 * 0.52), (L * 0.22, H * 0.7, s * W2 * 0.86), (L * 0.24, H * 0.2, s * W2 * 0.96)]
        manor.tube(P, 0.011, strap, 7, "hengsel").parent = e


def koffers(root, p, w, h, d):
    """The luggage of a queue, left where each of them stood: "line": metres of it along local x, "count", "seed"."""
    r = random.Random(f"{p.get('seed', 1)} koffers")
    n, L = p.get("count", 8), p.get("line", w)
    for i in range(n):
        x, z = (i + 0.5) / n * L - L / 2 + r.uniform(-0.18, 0.18), r.uniform(-0.5, 0.5) * p.get("wide", d or 0.8)
        q = r.random()
        if q < 0.62:
            koffer(root, r, x, z, r.uniform(0, 360) if r.random() < 0.35 else r.gauss(90, 22), lying=r.random() < 0.28, small=r.random() < 0.2)
        else:
            weekendtas(root, r, x, z, r.uniform(0, 180))


kit.PROPS.update({"koffers": koffers, "feest": feesttafel, "kuil": kuil, "hek": hek, "neon": neon, "politieauto": politieauto})
