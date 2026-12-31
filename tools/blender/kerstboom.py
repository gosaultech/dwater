# damned_waters/tools/blender/kerstboom.py
# Purpose: the Dam's Christmas tree, lying where the water dropped it: a spruce of real needles on real twigs, its under-side crushed
# flat, its roots' end sawn, and the strings of lamps the town had just wound round it still burning.
#   {"type": "kerstboom", "pos": the sawn end [x, 0, z], "yaw": its top points along local +x, "size": [length, 1, base width], "seed": 4,
#    "lamps": how many, "strength": their glow, "bare": 0..1 how much of the up side is broken off}
#
# ELI5: the biggest thing in the living room, tipped over, and nobody has pulled the plug.
import math
import random

import bpy
from mathutils import Matrix, Vector, noise

import builders
import kit
import manor

NEEDLE = {"color": [0.016, 0.052, 0.022], "color2": [0.04, 0.09, 0.03], "rough": 0.42, "noise": 0.8, "bevel": 0.0, "grime": 0.0, "silt": 0.0}
BARK = {"color": [0.04, 0.03, 0.022], "color2": [0.02, 0.016, 0.012], "rough": 0.8, "noise": 0.9, "bevel": 0.0}


def twig(seed, mats):
    """One spray of spruce, 0.8 m long, growing along +x: a stem, side shoots in one plane, needles all round them."""
    r = random.Random(seed)
    V, F, M = [], [], []

    def needles(a, b, n):
        d = (b - a).normalized()
        s = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < 0.95 else Vector((1, 0, 0))
        u = s.cross(d)
        for i in range(n):
            t = (i + r.random()) / n
            q = r.uniform(-2.5, 2.5) + math.pi / 2                # (thin underneath, as it grows)
            side = s * math.cos(q) + u * math.sin(q)
            p, L = a.lerp(b, t), r.uniform(0.014, 0.022)
            tip = p + (d * 0.55 + side * 0.85).normalized() * L
            w = d.cross(side).normalized() * 0.0017
            k = len(V)
            V.extend((p - w, p + w, tip))
            F.append((k, k + 1, k + 2))
            M.append(0)

    def stem(a, b, ra, rb):
        d = (b - a).normalized()
        s = d.orthogonal().normalized()
        u = d.cross(s)
        k = len(V)
        for p, q in ((a, ra), (b, rb)):
            V.extend(p + (s * math.cos(c) + u * math.sin(c)) * q for c in (0, 2.09, 4.19))
        F.extend(((k, k + 1, k + 4, k + 3), (k + 1, k + 2, k + 5, k + 4), (k + 2, k, k + 3, k + 5)))
        M.extend((1, 1, 1))

    P = [Vector((0.8 * i / 8, r.gauss(0, 0.006) * i, 0.05 * math.sin(i / 8 * 2.4) - 0.012 * i)) for i in range(9)]
    for i in range(8):
        stem(P[i], P[i + 1], 0.0055 * (1 - i / 9), 0.0055 * (1 - (i + 1) / 9))
        if i > 1:
            needles(P[i], P[i + 1], 120)
    for i in range(1, 8):
        for s in (-1, 1):
            if r.random() < 0.93:
                L = (0.36 - 0.036 * i) * r.uniform(0.75, 1.15)
                a = P[i] + (P[i + 1] - P[i]) * r.random() * 0.6
                m = a + Vector((0.62 * L * 0.55, s * L * 0.5, r.uniform(-0.01, 0.015)))
                b = a + Vector((0.62 * L * 1.2, s * L * 0.86, r.uniform(-0.05, 0.0)))
                for c, e in ((a, m), (m, b)):
                    stem(c, e, 0.0024, 0.0016)
                    needles(c, e, int(L * 420))
                if L > 0.2:
                    e = m + Vector((0.12, s * 0.02, 0.0))
                    needles(m, e, 55)
    me = bpy.data.meshes.new(f"spar_{seed}")
    me.from_pydata([tuple(v) for v in V], [], F)
    for q in mats:
        me.materials.append(q)
    me.polygons.foreach_set("material_index", M)
    me.update()
    return me


def kerstboom(root, p, w, h, d):
    r = random.Random(p.get("seed", 4))
    needle, bark = builders.material(NEEDLE), builders.material(BARK)
    sprays = [twig(q, (needle, bark)) for q in range(4)]
    on, off = builders.emissive("boomlamp", (1.0, 0.64, 0.28), p.get("strength", 16.0)), builders.material({"color": [0.25, 0.23, 0.2], "rough": 0.12, "bevel": 0.0})
    L, R = w, d / 2
    axis = lambda t: Vector((L * t, 0.55 + 0.75 * (1 - t) ** 0.8 * (R / 2.7) - 0.25 * t, 0.12 * math.sin(t * 5)))      # the trunk: it rests on its broken boughs, the top on the ground
    pts = [axis(i / 24) for i in range(25)]
    manor.tube([tuple(q) for q in pts], [0.2 * (1 - i / 24) ** 0.9 + 0.012 for i in range(25)], bark, 16, "stam").parent = root
    kit.lathe(root, "zaagvlak", [(0.0, 0.0), (0.19, 0.0), (0.205, 0.02)], builders.material({"color": [0.42, 0.29, 0.15], "color2": [0.3, 0.19, 0.09], "rough": 0.7, "noise": 0.8, "bevel": 0.0}), (0, 0, 0), 28).matrix_basis = Matrix.Translation((pts[0].x - 0.01, -pts[0].z, pts[0].y)) @ Matrix.Rotation(math.radians(90), 4, "Y")
    col = bpy.context.scene.collection
    boughs, t = [], 0.035
    while t < 0.985:
        far = R * (1 - t) ** 0.85 + 0.16
        n = r.randint(6, 8)
        a0 = r.random() * 6.28
        for k in range(n):
            a = a0 + 2 * math.pi * k / n + r.gauss(0, 0.12)
            out = Vector((0.0, math.cos(a), math.sin(a)))
            q = far * r.uniform(0.82, 1.1)
            if out.y > 0.55 and r.random() < p.get("bare", 0.12):
                q *= r.uniform(0.15, 0.4)
            s = axis(t)
            way = (out + Vector((0.42, 0, 0))).normalized()
            tip = s + way * q
            floor = 0.05 + 0.1 * r.random()
            if tip.y < floor:                                  # what's under it lies flat
                e = Vector((way.x, 0.0, way.z if abs(way.z) > 0.1 else r.choice((-0.5, 0.5))))
                tip = Vector((s.x, 0, s.z)) + e.normalized() * q * r.uniform(0.75, 1.0)
                tip.y = floor
            mid = s.lerp(tip, 0.5) + Vector((0, -0.05 * q if tip.y > 0.3 else -0.02, 0))
            mid.y = max(mid.y, 0.07)
            boughs.append((s, mid, tip, q))
        t += 0.021 + 0.012 * (1 - t)
    curve = lambda b, u: b[0] * (1 - u) ** 2 + b[1] * 2 * u * (1 - u) + b[2] * u * u
    for b in boughs:
        q = b[3]
        manor.tube([tuple(curve(b, i / 6)) for i in range(7)], [0.021 * (q / 2.7) ** 0.7 * (1 - i / 7.5) + 0.003 for i in range(7)], bark, 6, "tak").parent = root
        m = max(4, int(q / 0.085))
        for i in range(m):                                    # sprays along it, thickest toward the light
            u = 0.1 + 0.9 * (i + r.random() * 0.6) / m
            c = curve(b, min(u, 1.0))
            ahead = (curve(b, min(u + 0.05, 1.05)) - curve(b, u - 0.05)).normalized()
            side = (-1) ** i * r.uniform(0.25, 0.95) * (1.0 if u < 0.92 else 0.2)
            flat = ahead.cross(Vector((0, 1, 0)))
            flat = flat.normalized() if flat.length > 0.05 else Vector((0, 0, 1))
            to = (ahead + flat * side + Vector((0, r.gauss(-0.03, 0.09), 0))).normalized()
            up = flat.cross(to)
            X = Vector((to.x, -to.z, to.y))
            Z = Vector((up.x, -up.z, up.y)).normalized() * (1 if up.y > -0.2 else -1)
            Y = Z.cross(X).normalized()
            Z = X.cross(Y)
            k = r.uniform(0.8, 1.15) * (0.55 + 0.45 * min(1.0, q / 1.4))
            ob = bpy.data.objects.new("spar", sprays[r.randrange(4)])
            col.objects.link(ob)
            ob.parent = root
            ob.matrix_basis = Matrix.Translation((c.x, -c.z, max(c.y, 0.05))) @ Matrix((X, Y, Z)).transposed().to_4x4() @ Matrix.Rotation(r.gauss(0, 0.35), 4, "X") @ Matrix.Scale(k, 4)
    # the lamps: wound round it from foot to top, lying in the ends of the boughs
    wire = builders.material({"color": [0.008, 0.014, 0.01], "rough": 0.6, "bevel": 0.0})
    count, turns, P = p.get("lamps", 520), 15, []
    for i in range(count):
        t = 0.02 + 0.95 * (i / count) ** 0.92
        a = 2 * math.pi * turns * (i / count) + 0.4 + 0.5 * noise.noise((i * 0.13, 7.0, 2.0))
        q = (R * (1 - t) ** 0.85 + 0.1) * (0.8 + 0.3 * noise.noise((i * 0.21, 3.0, 1.0)))
        c = axis(t) + Vector((0.34 * q + 0.35 * noise.noise((i * 0.17, 1.0, 5.0)), math.cos(a) * q, math.sin(a) * q))
        c.y = max(c.y, 0.06 + 0.05 * r.random())
        P.append(c)
    manor.tube([tuple(q) for q in P], 0.005, wire, 5, "snoer").parent = root
    prof = [(0.0, -0.045), (0.012, -0.041), (0.019, -0.026), (0.015, -0.008), (0.008, 0.0)]
    dead = [(int(count * 0.36), int(count * 0.42))]            # (one string of them has gone out)
    for i, c in enumerate(P):
        kit.lathe(root, "boomlamp", prof, off if any(a <= i < b for a, b in dead) or r.random() < 0.06 else on, tuple(c), 10).visible_shadow = False
    # and the star, on its side
    e = builders.empty_at("ster", tuple(axis(1.0) + Vector((0.25, 0.12, 0))), 0)
    e.parent = root
    e.rotation_euler = (math.radians(64), 0, math.radians(20))
    V = [(0, 0, 0.05), (0, 0, -0.05)] + [((0.34 if i % 2 == 0 else 0.14) * math.sin(math.pi * i / 5), (0.34 if i % 2 == 0 else 0.14) * math.cos(math.pi * i / 5), 0) for i in range(10)]
    kit.mesh("ster", V, [(0, 2 + i, 2 + (i + 1) % 10) for i in range(10)] + [(1, 2 + (i + 1) % 10, 2 + i) for i in range(10)], builders.emissive("ster", (1.0, 0.72, 0.36), 7.0), e)


kit.PROPS.update({"kerstboom": kerstboom})
