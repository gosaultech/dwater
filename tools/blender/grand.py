# damned_waters/tools/blender/grand.py
# Purpose: the bones of a grand hotel of 1900, for a room in the "manor" style: a plaster ceiling in deep gilded coffers, one of them torn
# open where a chandelier hung; an entablature with its teeth; fluted columns with gilt capitals, whole or half sunk in a wall; and
# what came down with the rose.
#   the room's "manor": {"ceiling": {"kind": "coffers", "grid": [3, 5], "drop": 0.34, "torn": [1, 2]}}      (which coffer is torn: across, along; "open": [[1, 0]]: a hole up through it, for stairs)
#   {"type": "zuil", "size": [0.44, 4.26, 0.44], "half": true}      {"type": "stucwerk", "size": [2.6, 0.2, 2.2], "seed"}
#
# ELI5: the iced lid of a wedding cake, with the slice missing where the candle stood.
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector, noise

import builders
import hero_props
import kit
import manor

PLEISTER = {"manor": "lime", "color": [0.46, 0.4, 0.3]}
VERGULD = {"color": [0.6, 0.39, 0.13], "color2": [0.4, 0.25, 0.08], "rough": 0.3, "metal": 1.0, "noise": 0.5, "grime": 0.3, "silt": 0.0, "bevel": 0.0}
LAT = {"manor": "wood", "ph": "old_wood_floor", "tint": [0.85, 0.7, 0.52], "gloss": 0.05, "dry": True}
VOET = {"manor": "marble", "color": [0.03, 0.028, 0.026], "vein": [0.5, 0.42, 0.28], "veins": 0.6, "rough": 0.12}
ROSE = [(1.12, 0.0), (1.12, 0.035), (1.07, 0.06), (1.02, 0.05), (0.98, 0.02), (0.93, 0.02), (0.88, 0.055), (0.8, 0.07), (0.74, 0.05), (0.7, 0.02), (0.62, 0.02)]      # (radius, how far it hangs down)


def beads(points, r, m, name):
    """A row of small gilt pearls, one mesh."""
    V, F, k = [], [], 6
    for x, y, z in points:
        b = len(V)
        V += [(x, y + r, z)] + [(x + r * math.cos(2 * math.pi * i / k), y, z + r * math.sin(2 * math.pi * i / k)) for i in range(k)] + [(x, y - r, z)]
        F += [f for i in range(k) for f in ((b, b + 1 + (i + 1) % k, b + 1 + i), (b + k + 1, b + 1 + i, b + 1 + (i + 1) % k))]
    return manor.fab(name, V, F, m, None, 180)


def hole_edge(a, size):
    return size * (1.0 + 0.34 * noise.noise((math.cos(a) * 1.4, math.sin(a) * 1.4, 3.1)) + 0.13 * noise.noise((math.cos(a) * 5, math.sin(a) * 5, 8.0)))


def ceiling(spec, cfg):
    c = cfg["ceiling"]
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    h, (nx, nz), drop = spec["height"], c.get("grid", [3, 5]), c.get("drop", 0.34)
    lime, gilt = builders.material(PLEISTER), builders.material(VERGULD)
    y0, bx, bz, half, torn = h - drop, (x1 - x0) / nx, (z1 - z0) / nz, 0.19, tuple(c["torn"]) if c.get("torn") else None
    at = lambda u, v, w: (u, y0 - w, v)
    dark, holes = builders.material({"color": [0.02, 0.018, 0.015], "rough": 0.95}), {tuple(q) for q in c.get("open", ())}
    if not holes:
        builders.box_aabb("ceiling", (x0 - 0.3, h + 0.5, z0 - 0.3), (x1 + 0.3, h + 0.6, z1 + 0.3), dark)
    for i, j in ((i, j) for i in range(nx) for j in range(nz) if holes and (i, j) not in holes):
        builders.box_aabb("ceiling", (x0 + bx * i - 0.3 * (i == 0), h + 0.5, z0 + bz * j - 0.3 * (j == 0)), (x0 + bx * (i + 1) + 0.3 * (i == nx - 1), h + 0.6, z0 + bz * (j + 1) + 0.3 * (j == nz - 1)), dark)
    steps = [(0.0, 0.0), (0.0, 0.02), (0.02, 0.03), (0.045, 0.022), (0.06, -0.01), (0.075, -0.06), (0.1, -0.1), (0.1, -0.13), (0.14, -0.15), (0.17, -0.2), (0.17, -0.24), (0.23, -0.27), (0.26, -0.31), (0.32, -0.315)]
    pearls = []
    for i in range(nx + 1):                                   # the soffits of the beams, along and across
        u = x0 + bx * i
        manor.slab(at, max(x0, u - half), min(x1, u + half), z0, z1, -0.03, 0.0, lime, "balk")
        manor.slab(at, max(x0, u - 0.05), min(x1, u + 0.05), z0, z1, 0.0, 0.008, gilt, "bies")
    for j in range(nz + 1):
        v = z0 + bz * j
        manor.slab(at, x0, x1, max(z0, v - half), min(z1, v + half), -0.031, -0.001, lime, "balk")
        manor.slab(at, x0, x1, max(z0, v - 0.05), min(z1, v + 0.05), 0.0, 0.0075, gilt, "bies")
    for i in range(nx):
        for j in range(nz):
            a0, a1, b0, b1 = x0 + bx * i + half, x0 + bx * (i + 1) - half, z0 + bz * j + half, z0 + bz * (j + 1) - half
            manor.rings(at, a0, a1, b0, b1, steps, lime, "cassette", cap=(i, j) != torn and (i, j) not in holes)
            manor.rings(at, a0 + 0.16, a1 - 0.16, b0 + 0.16, b1 - 0.16, [(0.0, -0.17), (0.0, -0.155), (0.018, -0.15), (0.03, -0.19)], gilt, "lijstje", cap=False)
            q = 0.085
            for (ua, va), (ub, vb) in (((a0 + q, b0 + q), (a1 - q, b0 + q)), ((a1 - q, b0 + q), (a1 - q, b1 - q)), ((a1 - q, b1 - q), (a0 + q, b1 - q)), ((a0 + q, b1 - q), (a0 + q, b0 + q))):
                n = int(math.hypot(ub - ua, vb - va) / 0.075)
                pearls += [(ua + (ub - ua) * (k + 0.5) / n, y0 + 0.075, va + (vb - va) * (k + 0.5) / n) for k in range(n)]
            cx, cz = (a0 + a1) / 2, (b0 + b1) / 2
            if (i, j) == torn:
                wound(cx, cz, a0 + 0.32, a1 - 0.32, b0 + 0.32, b1 - 0.32, y0 + 0.315, h, lime, gilt)
            elif (i, j) not in holes:                         # a small rose in each of the others
                kit.lathe(None, "roosje", [(0.0, y0 + 0.235), (0.05, y0 + 0.245), (0.09, y0 + 0.28), (0.16, y0 + 0.27), (0.24, y0 + 0.29), (0.27, y0 + 0.316)], gilt, (cx, 0, cz), 24)
    beads(pearls, 0.021, gilt, "parels")
    for side, wall in builders.wall_segments(spec).items():   # the entablature the beams sit on: frieze, teeth, a gilt edge
        wat, length = manor.wall_at(spec, side)
        top = y0
        manor.run(wat, 0, length, top, [(0.0, -0.44), (0.02, -0.44), (0.03, -0.42), (0.03, -0.4), (0.012, -0.38), (0.012, -0.2), (0.03, -0.18), (0.045, -0.17), (0.045, -0.11), (0.1, -0.1), (0.15, -0.075), (0.17, -0.035), (0.2, -0.03), (0.2, 0.0), (0.0, 0.0)], lime, "hoofdgestel")
        manor.run(wat, 0, length, top, [(0.03, -0.425), (0.042, -0.42), (0.042, -0.405), (0.03, -0.4)], gilt, "biesje")
        n = int(length / 0.115)
        V, F = [], []
        for k in range(n):
            u, b = length * (k + 0.5) / n, len(V)
            V += [wat(u + du, top + dv, w) for du in (-0.034, 0.034) for dv in (-0.165, -0.105) for w in (0.03, 0.088)]
            F += [tuple(b + q for q in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        manor.fab("tanden", V, F, lime, None, 20)


def wound(cx, cz, a0, a1, b0, b1, y, h, lime, gilt):
    """The middle coffer: the plaster torn off its laths where the rose was, half of the rose still up, the hook's cable hanging."""
    r = random.Random(11)
    n, size, V, F = 72, 0.68, [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, z = a0 + (a1 - a0) * i / n, b0 + (b1 - b0) * j / n
            d = math.hypot(x - cx, z - cz)
            e = hole_edge(math.atan2(z - cz, x - cx), size)
            if e < d < e + 0.05 and 0 < i < n and 0 < j < n:  # (its edge pulled down where it hangs on by a thread)
                pass
            V.append((x, y - 0.05 * max(0.0, 1 - max(0.0, d - e) / 0.22) ** 2 * (0.4 + r.random() * 0.3), z))
    for j in range(n):
        for i in range(n):
            x, z = a0 + (a1 - a0) * (i + 0.5) / n, b0 + (b1 - b0) * (j + 0.5) / n
            if math.hypot(x - cx, z - cz) > hole_edge(math.atan2(z - cz, x - cx), size):
                F.append((j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i))
    ob = manor.fab("gescheurd", V, F, lime, None, 40)
    m = ob.modifiers.new("dik", "SOLIDIFY")
    m.thickness, m.offset = 0.028, 0.0
    lat = builders.material(LAT)
    z = b0 + 0.02
    while z < b1:                                             # the laths, some snapped and hanging
        inside = abs(z - cz) < size * 0.8
        broken = inside and r.random() < 0.6
        for u0, u1 in ([(a0, cx - r.uniform(0.05, 0.5)), (cx + r.uniform(0.05, 0.5), a1)] if broken else [(a0, a1)]):
            L = u1 - u0
            lath = kit.soft(None, "lat", (0, 0, 0), (L, 0.008, 0.03), lat, 0.001, 1)
            lath.location = builders.g2b(((u0 + u1) / 2, y + 0.035, z))
            if broken and r.random() < 0.55:
                s, t = (1 if u0 == a0 else -1), math.radians(r.uniform(4, 15))
                lath.rotation_euler = (r.gauss(0, 0.05), s * t, r.gauss(0, 0.04))
                lath.location.z -= math.sin(t) * L / 2 * 0.9
        z += 0.042
    for x in (cx - 0.62, cx - 0.2, cx + 0.22, cx + 0.64):     # and the joists over them
        builders.box_aabb("balkje", (x - 0.035, y + 0.045, b0), (x + 0.035, h + 0.3, b1), lat)
    for a, b in ((0.35, 3.05), (3.5, 4.1)):                   # what is left of the rose
        rose_piece(None, a, b, lime, gilt, (cx, y, cz))
    cable = builders.material({"color": [0.05, 0.035, 0.022], "rough": 0.6, "bevel": 0.0})
    for k, L in enumerate((0.95, 0.62, 0.4)):
        q = 2.1 * k
        manor.tube([(cx + 0.03 * k + 0.1 * math.sin(q + t * 2.2) * t, y + 0.2 - L * t, cz + 0.02 * k + 0.09 * math.cos(q + t * 1.7) * t) for t in (i / 12 for i in range(13))], 0.0075, cable, 7, "snoer")
    iron = builders.material({"color": [0.06, 0.05, 0.04], "rough": 0.5, "metal": 0.8, "rust": 0.5, "bevel": 0.0})
    manor.tube([(cx, y + 0.3, cz), (cx, y - 0.03, cz), (cx + 0.05, y - 0.09, cz), (cx + 0.1, y - 0.05, cz)], 0.016, iron, 10, "haak")


def rose_piece(root, a, b, lime, gilt, at=(0, 0, 0)):
    """An arc of the ceiling rose: its mouldings, a wreath of leaves on them."""
    n = max(3, int((b - a) / 0.07))
    V = [(at[0] + R * math.cos(a + (b - a) * i / n), at[1] - o, at[2] + R * math.sin(a + (b - a) * i / n)) for i in range(n + 1) for R, o in ROSE]
    m = len(ROSE)
    F = [(i * m + k, (i + 1) * m + k, (i + 1) * m + k + 1, i * m + k + 1) for i in range(n) for k in range(m - 1)] + [tuple(range(m)), tuple(n * m + k for k in range(m - 1, -1, -1))]
    manor.fab("roos", V, F, lime, root, 40)
    leaves = int((b - a) / 0.17)
    for i in range(leaves):
        q = a + (b - a) * (i + 0.5) / leaves
        V, F = [], []
        for t in range(7):
            s, w = t / 6, 0.062 * math.sin(math.pi * min(1.0, (t / 6) * 0.86 + 0.12)) ** 0.7
            R = 0.72 + 0.2 * s
            for e in (-1, 0, 1):
                V.append((at[0] + R * math.cos(q) - e * w * math.sin(q), at[1] - 0.075 - 0.03 * math.sin(s * 2.6) + (0.016 if e else 0.0), at[2] + R * math.sin(q) + e * w * math.cos(q)))
        F = [(3 * t + e, 3 * t + e + 1, 3 * t + e + 4, 3 * t + e + 3) for t in range(6) for e in range(2)]
        manor.fab("blad", V, F, gilt, root, 180)


def stucwerk(root, p, w, h, d):
    """What came down with the rose: pieces of its ring face up, plaster in plates, snapped laths, all in its own dust."""
    r = random.Random(p.get("seed", 3))
    lime = builders.material({"color": [0.27, 0.24, 0.19], "color2": [0.15, 0.13, 0.1], "rough": 0.85, "noise": 0.9, "noise_scale": 7.0, "grime": 0.7, "silt": 0.6, "bevel": 0.0})
    dof, lat = builders.material({"color": [0.2, 0.14, 0.06], "color2": [0.16, 0.14, 0.1], "rough": 0.6, "metal": 0.3, "noise": 0.9, "noise_scale": 30.0, "grime": 0.6, "bevel": 0.0}), builders.material(dict(LAT, tint=[0.6, 0.5, 0.38]))      # (its gold leaf, under the dust)

    def under(x, z, y, tip=0.0):
        e = builders.empty_at("stuk", (0, 0, 0), 0)
        e.parent, e.location = root, builders.g2b((x, y, z))
        e.rotation_euler = (math.radians(r.gauss(0, tip)), math.radians(r.gauss(0, tip)), r.uniform(0, 6.28))
        return e
    for k in range(p.get("pieces", 9)):                       # (upside down: it fell on its back, its leaves up)
        L = r.uniform(0.1, 0.26)
        a, q = r.uniform(0, 6.28), r.uniform(0.75, 1.0)
        e = under(w / 2 * q * math.cos(a), d / 2 * q * math.sin(a), 0.03, 5)
        s = builders.empty_at("om", (0, 0, 0), 0)
        s.parent, s.rotation_euler = e, (math.radians(180 if k % 3 else 100), 0, 0)
        e.scale = (r.uniform(0.55, 0.8),) * 3
        rose_piece(s, -L / 2, L / 2, lime, dof, (-0.9, 0.0, 0.0))
        for ob in s.children:                                 # (broken plaster has no clean ends)
            if ob.name.startswith("roos"):
                for v in ob.data.vertices:
                    v.co += Vector(noise.noise_vector(v.co * 9.0 + Vector((k, 0, 0)))) * 0.028
    for _ in range(p.get("plates", 80)):
        s, a, q = r.uniform(0.02, 0.13) * r.choice((1, 1, 0.5)), r.uniform(0, 6.28), math.sqrt(r.random())
        e = under(w / 2 * q * math.cos(a) * 1.1, d / 2 * q * math.sin(a) * 1.1, 0.012 + r.random() * 0.03 * (1 - q), 9)
        n, t = r.randint(5, 8), 0.022
        ring = [(s * r.uniform(0.6, 1.1) * math.cos(6.283 * i / n), s * r.uniform(0.6, 1.1) * math.sin(6.283 * i / n)) for i in range(n)]
        V = [(x, y, z) for y in (0.0, t) for x, z in ring]
        manor.fab("plaat", V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], lime, e, 20)
    for _ in range(p.get("laths", 16)):
        a, q, L = r.uniform(0, 6.28), math.sqrt(r.random()), r.uniform(0.25, 0.8)
        e = under(w / 2 * q * math.cos(a), d / 2 * q * math.sin(a), 0.02 + r.random() * 0.07, 5)
        kit.soft(e, "lat", (0, 0, 0), (L, 0.008, 0.03), lat, 0.001, 1)


def zuil(root, p, w, h, d):
    """A fluted column, cream and gold, on a black marble foot; "half": it stands sunk in the wall behind it (at -z)."""
    foot, high = builders.material(VOET), 0.36
    back = -0.02 if p.get("half") else 0.0
    kit.soft(root, "plint", (0, 0.08, back), (w * 1.42, 0.16, w * 1.42), foot, 0.008, 2)
    R = w / 2
    kit.lathe(root, "voet", [(R * 1.36, 0.16), (R * 1.42, 0.185), (R * 1.36, 0.215), (R * 1.18, 0.225), (R * 1.13, 0.25), (R * 1.18, 0.275), (R * 1.25, 0.295), (R * 1.18, 0.32), (R * 1.06, 0.33), (R * 1.06, high + 0.01)], foot, (0, 0, back), 40)
    ob = hero_props.place(root, "zuil_goud", at=(0, high, back))
    k = w / p.get("shaft", 0.66)                              # (the scan's own shaft is this wide)
    ob.scale = (k, k, (h - high) / 4.2)


kit.PROPS.update({"zuil": zuil, "stucwerk": stucwerk})
