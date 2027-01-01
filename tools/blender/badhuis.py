# damned_waters/tools/blender/badhuis.py
# Purpose: the bathroom under the roof of the canal house ("style": "zolder"): knee walls and gables tiled to the shoulder in Delft white, the
# roof's own timber overhead (kit.roof), a roof light with its glass gone; and the bath, full to the roll of its rim with black water.
#   {"type": "volbad", "size": [1.72, 0.63, 0.8], "hair": true}     the bath, its length along local x, the taps at -x; what lies on its water
#   {"type": "geiser", "size": [0.34, 1.0, 0.34]}                   a copper water heater on the wall behind it (-z), its flame still on
#   {"type": "wastafel", "size": [0.62, 0.86, 0.5]}                 a china basin on two iron legs, brass taps, faces +z
#   {"type": "voetsporen", "path": [[x, z], ..]}                    wet bare feet, one way, in the damp
#   {"type": "handdoekrek", "size": [0.7, 0.95, 0.35]}              a towel horse with a towel that has hung there a while
#   {"type": "hemd", "size": [0.5, 0.05, 0.6]}                      a nightdress let fall on the floor
#
# ELI5: a glass filled until it bulges and one drop more would spill it. Nobody has added the drop.
import math
import random

import numpy as np
from mathutils import Matrix, noise

import builders
import kit
import manor
import manor_mats
import zakelijk  # noqa: F401  (its tiles)

M = builders.material
BRASS = {"color": [0.5, 0.33, 0.12], "color2": [0.22, 0.17, 0.09], "rough": 0.27, "metal": 1.0, "noise": 0.7, "noise_scale": 9.0, "grime": 0.6, "bevel": 0.0}
CHINA = {"color": [0.6, 0.585, 0.53], "color2": [0.5, 0.47, 0.4], "rough": 0.08, "noise": 0.4, "noise_scale": 3.0, "grime": 0.5, "streaks": 0.5, "bevel": 0.0}
TILE = {"manor": "tegel", "size": [0.13, 0.13], "color": [0.5, 0.485, 0.43], "gap": 0.0018}


# ── The room ──────────────────────────────────────────────────────────────────────
def shell(spec):
    """Walls no higher than the roof lets them be, tiled; the gables' plaster over that; the roof; a floor of small black and white."""
    cfg, t = spec.get("manor", {}), builders.WALL_T
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    h, eave = spec["height"], spec["roof"]["eave"]
    tile, plaster, trim, blue = M(cfg.get("tile", TILE)), M(cfg.get("wall", {"manor": "lime", "color": [0.44, 0.43, 0.38]})), M(cfg.get("trim", {"manor": "paint", "color": [0.3, 0.31, 0.27]})), M({"manor": "tegel", "size": [0.13, 0.065], "color": [0.03, 0.065, 0.16], "gap": 0.0018})
    top = cfg.get("dado", 1.43)
    half = (x1 - x0) / 2
    roof_at = lambda u: eave + (h - eave) * (1 - abs(u - half) / half)
    for side, wall in builders.wall_segments(spec).items():
        at, length = manor.wall_at(spec, side)
        gable = side in ("north", "south")
        holes, cursor = [], 0.0
        for op in sorted(wall["openings"], key=lambda o: o["center"]):
            a, b, lo, hi = builders._opening_span(op)
            holes.append((a, b, lo, hi))
            if op["kind"] == "window":
                manor.sash(at, a, b, lo, hi, t, dict(cfg, paint=cfg.get("trim", {"manor": "paint", "color": [0.3, 0.31, 0.27]})), op)
            else:
                manor.architrave(at, a, b, 0.0, hi, trim, 0.6)
                manor.slab(at, a, b, 0.0, hi, -0.1, -0.05, trim, "deurblad")
                for v0, v1 in ((0.16, 0.82), (0.98, hi - 0.13)):
                    manor.rings(lambda u, v, w: at(u, v, w - 0.05), a + 0.1, b - 0.1, v0, v1, [(0.0, 0.0), (0.0, 0.012), (0.015, 0.014), (0.04, 0.003), (0.05, -0.008), (0.07, -0.008)], trim, "deurpaneel")
                kit.lathe(None, "deurknop", [(0.0, 0.0), (0.022, 0.0), (0.012, 0.012), (0.012, 0.035), (0.027, 0.05), (0.024, 0.066), (0.0, 0.07)], M(BRASS), (0, 0, 0), 20).matrix_basis = Matrix.Translation(builders.g2b(at(a + 0.07, 1.0, -0.05))) @ Matrix.Rotation(math.radians(-90 if side == "south" else 90), 4, "X")

        def face(u0, u1, v0, w0, w1, m, name, cap=9.0):       # a piece of wall up to the slope (or to `cap`)
            us = sorted({u0, u1} | ({half} if gable and u0 < half < u1 else set()) | {q for q in (half - half * (h - min(cap, h)) / (h - eave), half + half * (h - min(cap, h)) / (h - eave)) if gable and u0 < q < u1})
            tops = [min(cap, roof_at(u) if gable else eave) for u in us]
            n = len(us)
            V = [at(u, v0, w) for w in (w0, w1) for u in us] + [at(u, v, w) for w in (w0, w1) for u, v in zip(us, tops)]
            F = [(n + i, n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)] + [(2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)] + [(i, i + 1, 2 * n + i + 1, 2 * n + i) for i in range(n - 1)]
            F += [(0, n, 3 * n, 2 * n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)]
            manor.fab(name, V, F, m, None, 20)
        for a, b, lo, hi in holes + [(length, length, 0, 0)]:
            if a > cursor:
                face(cursor, a, 0.0, -t, 0.0, plaster, "muur")
            if b > a:
                face(a, b, hi, -t, 0.0, plaster, "latei")
                if lo > 0:
                    face(a, b, 0.0, -t, 0.0, plaster, "borst", lo)
            cursor = b
        for a, b, lo, hi in [(p, q, 0.0, 0.0) for p, q in manor.spans(length, [(p - 0.075, q + 0.075) for p, q, _, _ in holes], 0.0)] + [(p, q, 0.0, lo - 0.06) for p, q, lo, _ in holes if lo > 0]:
            cap = hi or top
            face(a, b, 0.0, 0.0, 0.012, tile, "tegels", cap)
            if cap == top or not gable:
                manor.run(at, a, b, 0.0, [(0.0, 0.0), (0.02, 0.0), (0.02, 0.1), (0.012, 0.115), (0.0, 0.12)], blue, "plint")
            y = min(top, eave - 0.02) if not gable else top
            if cap == top:
                lim = [(u, q) for u, q in ((a, b),)]
                for u, q in lim:                             # (a gable's blue course stops where the slope comes down to it)
                    inset = half * (1 - (h - y) / (h - eave)) if y > eave else 0.0
                    u, q = max(u, inset if gable else 0.0), min(q, length - inset if gable else length)
                    if q - u > 0.05:
                        manor.slab(at, u, q, y - 0.16, y - 0.095, 0.0, 0.0135, blue, "sierband")
                        manor.run(at, u, q, y - 0.01, [(0.0, 0.0), (0.018, 0.0), (0.024, 0.012), (0.016, 0.03), (0.0, 0.034)], blue, "dekband")
    kit.roof(spec)
    dakraam(spec)
    manor.marble_floor(spec, dict(cfg, floor=cfg.get("floor", {"slab": 0.17, "materials": [{"manor": "marble", "color": [0.5, 0.485, 0.43], "vein": [0.24, 0.23, 0.21], "rough": 0.16}, {"manor": "marble", "color": [0.018, 0.018, 0.02], "vein": [0.3, 0.28, 0.24], "veins": 0.4, "rough": 0.12}]})))


def dakraam(spec):
    """The roof lights' glass is gone: out with the panes kit.roof put in, and the iron bars they lay in put back, a splinter left in a corner."""
    import bpy
    for ob in [o for o in bpy.context.scene.collection.objects if o.name.startswith("skylight_glass")]:
        bpy.data.objects.remove(ob)
    iron, glass, t = M({"color": [0.04, 0.038, 0.034], "rough": 0.5, "metal": 0.5, "noise": 0.4, "rust": 0.6, "bevel": 0.0}), builders.material("glass"), builders.WALL_T
    for side, o, U, S, N, _, _, knee in kit.roof_frames(spec):
        for sk in [q for q in spec["roof"].get("skylights", []) if q["side"] == side]:
            u0, u1, s0, s1 = sk["center"] + t - sk["width"] / 2, sk["center"] + t + sk["width"] / 2, knee + sk["from"], knee + sk["to"]
            f = (o, U, S, N)
            for i in (1, 2):
                u = u0 + (u1 - u0) * i / 3
                kit._slab("dakroede", f, u - 0.011, u + 0.011, s0, s1, 0.09, 0.125, iron)
            for a, b in ((u0, u0 + 0.02), (u1 - 0.02, u1)):
                kit._slab("dakroede", f, a, b, s0, s1, 0.09, 0.125, iron)
            at = lambda u, s: tuple(o[i] + U[i] * u + S[i] * s + N[i] * 0.11 for i in range(3))
            kit.mesh("scherf", [at(u0, s0), at(u0 + 0.2, s0), at(u0 + 0.13, s0 + 0.12), at(u0 + 0.05, s0 + 0.31), at(u0, s0 + 0.4)], [(0, 1, 2, 3, 4)], glass, None)


# ── The bath ──────────────────────────────────────────────────────────────────────
def volbad(root, p, w, h, d):
    """Cast iron on four claw feet, the enamel gone brown at the taps, its rim rolled; the water in it stands a hair over the inside of the roll
    and does not move. On it, spread as it settled, hair."""
    out, enamel, iron, brass = M({"color": [0.028, 0.045, 0.042], "color2": [0.014, 0.02, 0.019], "rough": 0.42, "noise": 0.7, "noise_scale": 6.0, "grime": 0.8, "rust": 0.35, "bevel": 0.0}), M(CHINA), M({"color": [0.03, 0.028, 0.026], "rough": 0.5, "metal": 0.6, "noise": 0.5, "rust": 0.5, "bevel": 0.0}), M(BRASS)
    plan, foot = kit._superellipse(w / 2 - 0.045, d / 2 - 0.045, 96, 2.5), 0.13
    k = len(plan)

    def skin(name, rows, m, close=None):                     # rows: (scale of the plan, how far out from it, y)
        V = []
        for s, o, y in rows:
            for x, z in plan:
                L = math.hypot(x / (w * w), z / (d * d)) or 1.0
                V.append((x * s + o * x / (w * w) / L, y, z * s + o * z / (d * d) / L))
        F = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(rows) - 1) for i in range(k)]
        if close is not None:
            F.append(tuple(close * k + i for i in range(k)))
        return manor.fab(name, V, F, m, root, 50)
    skin("kuip", [(0.55, 0, foot - 0.01), (0.72, 0, foot), (0.84, 0, foot + 0.04), (0.91, 0, foot + 0.11), (0.955, 0, foot + 0.24), (0.98, 0, h * 0.8), (0.99, 0, h - 0.055)], out, 0)
    roll = [(1.0, 0.02 + 0.026 * math.cos(q), h - 0.026 + 0.026 * math.sin(q)) for q in (math.radians(v) for v in range(-115, 200, 18))]
    skin("rolrand", [(0.99, 0, h - 0.055), *roll, (0.985, 0, h - 0.05), (0.97, 0, h * 0.7), (0.93, 0, foot + 0.2), (0.7, 0, foot + 0.05)], enamel, None)
    level = h - 0.0125
    inner = [(x * 0.999, z * 0.999) for x, z in plan]
    V = [(0, level + 0.0022, 0)] + [(x * s, level + 0.0022 * (1 - s ** 8), z * s) for s in (0.5, 0.85, 0.96, 1.0) for x, z in inner]
    F = [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)] + [(1 + j * k + i, 1 + j * k + (i + 1) % k, 1 + (j + 1) * k + (i + 1) % k, 1 + (j + 1) * k + i) for j in range(3) for i in range(k)]
    manor.fab("badwater", V, F, M({"color": [0.0016, 0.0022, 0.0021], "rough": 0.0, "noise": 0.0, "bevel": 0.0, "grime": 0.0, "silt": 0.0}), root, 180)
    for sx in (-1, 1):                                       # claw feet: a knee, a paw round a ball
        for sz in (-1, 1):
            x, z = sx * (w / 2 - 0.27), sz * (d / 2 - 0.17)
            ox, oz = sx * 0.05, sz * 0.06
            manor.tube([(x - ox, foot + 0.1, z - oz), (x + ox * 0.4, foot + 0.06, z + oz * 0.4), (x + ox * 1.1, foot * 0.7, z + oz * 1.1), (x + ox * 0.8, foot * 0.42, z + oz * 0.8), (x + ox * 1.1, 0.035, z + oz * 1.1)], [0.05, 0.046, 0.032, 0.02, 0.026], iron, 12, "klauwpoot").parent = root
            kit.lathe(root, "bal", [(0.0, 0.0), (0.024, 0.004), (0.034, 0.026), (0.026, 0.05), (0.0, 0.058)], iron, (x + ox * 1.1, 0, z + oz * 1.1), 18)
            for t in (-0.7, 0.0, 0.7):
                q = math.atan2(oz, ox) + t
                manor.tube([(x + ox * 0.9, 0.055, z + oz * 0.9), (x + ox * 1.1 + 0.034 * math.cos(q), 0.045, z + oz * 1.1 + 0.034 * math.sin(q)), (x + ox * 1.1 + 0.04 * math.cos(q), 0.012, z + oz * 1.1 + 0.04 * math.sin(q))], [0.012, 0.011, 0.005], iron, 8, "teen").parent = root
    tx = -w / 2 - 0.03                                       # the taps: two pipes up out of the floor, a mixer, a spout that has just stopped
    for s in (-1, 1):
        manor.tube([(tx, 0.0, 0.09 * s), (tx, h + 0.16, 0.09 * s)], 0.011, brass, 12, "standpijp").parent = root
        kit.lathe(root, "rozet", [(0.0, 0.0), (0.034, 0.0), (0.03, 0.008), (0.012, 0.014)], brass, (tx, 0, 0.09 * s), 20)
        kit.lathe(root, "kraanhuis", [(0.012, 0.0), (0.022, 0.012), (0.024, 0.04), (0.016, 0.055), (0.009, 0.075), (0.009, 0.09)], brass, (tx, h + 0.14, 0.09 * s), 20)
        for i in range(4):
            q = math.pi / 2 * i + 0.4 * s
            manor.tube([(tx, h + 0.232, 0.09 * s), (tx + 0.036 * math.cos(q), h + 0.232, 0.09 * s + 0.036 * math.sin(q))], [0.007, 0.0055], brass, 8, "kruisgreep").parent = root
            kit.lathe(root, "bolletje", [(0.0, -0.009), (0.008, -0.004), (0.008, 0.004), (0.0, 0.009)], brass, (tx + 0.039 * math.cos(q), h + 0.232, 0.09 * s + 0.039 * math.sin(q)), 10)
    manor.tube([(tx, h + 0.165, -0.09), (tx, h + 0.165, 0.09)], 0.015, brass, 14, "dwarsbuis").parent = root
    manor.tube([(tx, h + 0.165, 0), (tx + 0.05, h + 0.178, 0), (tx + 0.12, h + 0.172, 0), (tx + 0.15, h + 0.145, 0), (tx + 0.152, h + 0.115, 0)], [0.015, 0.014, 0.013, 0.013, 0.015], brass, 14, "uitloop").parent = root
    if p.get("hair", True):
        haar(root, random.Random(p.get("seed", 5)), p.get("head", 0.46), level, w, d)


def haar(root, r, hx, level, w, d):
    """Long dark hair on the water: it comes up out of the black at one place and lies out from there in slow curves; a lock has gone over the rim."""
    m = M({"color": [0.028, 0.013, 0.007], "rough": 0.36, "bevel": 0.0, "noise": 0.0})
    V, F = [], []

    def strand(pts, half):
        b = len(V)
        for i, (x, y, z) in enumerate(pts):
            (ax, _, az), (bx, _, bz) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            L = math.hypot(bx - ax, bz - az) or 1.0
            q = half * (1.0 if i < len(pts) - 4 else (len(pts) - i) / 5)
            V.extend([(x - (bz - az) / L * q, y, z + (bx - ax) / L * q), (x + (bz - az) / L * q, y + 0.0004, z - (bx - ax) / L * q)])
        F.extend((b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2) for i in range(len(pts) - 1))
    for lock in range(74):
        a0, reach, turn = r.uniform(0, 2 * math.pi), r.uniform(0.3, 0.72), r.gauss(0.7, 0.8)
        if math.cos(a0) > 0.3:                               # (less of it toward the near end: it would lie on the enamel)
            reach *= 0.45
        own = r.uniform(0, 9)
        for _ in range(r.randrange(24, 46)):
            a, L, bend, off = a0 + r.gauss(0, 0.09), reach * r.uniform(0.6, 1.08), turn + r.gauss(0, 0.1), own + r.gauss(0, 0.6)
            x, z, pts = hx + r.gauss(0, 0.045), r.gauss(0, 0.045), []
            for i in range(29):
                t = i / 28
                y = level + 0.0026 if t > 0.12 else level + 0.0026 - (0.12 - t) * 0.09
                pts.append((x, y + 0.0004 * r.random(), z))
                q = a + bend * t + (0.9 * noise.noise((x * 3.2, z * 3.2, 4.0)) + 0.35 * noise.noise((x * 9, z * 9, off * 0.08))) * min(1.0, t * 2)
                nx, nz = x + L / 28 * math.cos(q), z + L / 28 * math.sin(q)
                edge = (abs(nx) / (w / 2 - 0.075)) ** 2.5 + (abs(nz) / (d / 2 - 0.075)) ** 2.5
                if edge > 1.0:                               # (at the rim it turns and lies along it)
                    nx, nz = x + (nx - x) * 0.3 - z * 0.03, z * 0.985
                x, z = nx, nz
            strand(pts, r.uniform(0.0003, 0.0006))
    R = d / 2 - 0.03                                         # the lock over the rim
    for _ in range(90):
        s, u = r.gauss(0, 0.02), r.gauss(0, 0.012)
        x0, L = hx - 0.16 + s, r.uniform(0.1, 0.24)
        top = [(hx - 0.02 + s * 0.4, level + 0.003, 0.08 + u), (hx - 0.1 + s, level + 0.004, R * 0.55), (x0, level + 0.006, R - 0.05), (x0, level + 0.018, R - 0.015), (x0 - 0.004, level + 0.0205, R + 0.012), (x0 - 0.008, level + 0.004, R + 0.044), (x0 - 0.01, level - 0.03, R + 0.052)]
        top += [(x0 - 0.01 + 0.012 * math.sin(3 * t + s * 90) * t, level - 0.03 - L * t, R + 0.052 - 0.03 * t) for t in (0.2, 0.4, 0.6, 0.8, 1.0)]
        strand(top, r.uniform(0.0006, 0.0012))
    kit.mesh("haar", V, F, m, root, True)


# ── Round it ──────────────────────────────────────────────────────────────────────
def geiser(root, p, w, h, d):
    """A copper geyser from before the war: a banded boiler on the wall, its burner behind a mica window, the flame still blue and orange in it."""
    copper = M({"color": [0.46, 0.17, 0.075], "color2": [0.2, 0.09, 0.05], "rough": 0.24, "metal": 1.0, "noise": 0.8, "noise_scale": 6.0, "grime": 0.6, "bevel": 0.0})
    brass, iron, z = M(BRASS), M({"color": [0.02, 0.02, 0.02], "rough": 0.5, "noise": 0.3, "bevel": 0.0}), d / 2 + 0.05
    R = w / 2
    kit.lathe(root, "ketel", [(0.0, 0.0), (R * 0.72, 0.0), (R * 0.8, 0.02), (R * 0.8, 0.2), (R, 0.235), (R, 0.26), (R * 0.97, 0.27), (R * 0.97, h - 0.27), (R, h - 0.26), (R, h - 0.235), (R * 0.9, h - 0.2), (R * 0.5, h - 0.12), (R * 0.36, h - 0.1), (R * 0.36, h)], copper, (0, 0, z), 56)
    for y in (0.27, 0.5, h - 0.29):
        kit.lathe(root, "band", [(R * 0.975, y), (R * 1.02, y + 0.006), (R * 1.02, y + 0.016), (R * 0.975, y + 0.022)], brass, (0, 0, z), 56, caps=False)
    manor.tube([(0, h - 0.02, z), (0, h + 0.35, z), (0, h + 0.5, z - 0.05), (0, h + 0.6, z - 0.2)], R * 0.36, iron, 24, "rookpijp").parent = root
    kit.soft(root, "ruitlijst", (0, 0.11, z + R * 0.8), (0.13, 0.1, 0.03), brass, 0.012, 3)
    kit.soft(root, "ruitje", (0, 0.11, z + R * 0.8 + 0.012), (0.1, 0.07, 0.012), builders.emissive("geiser_vlam", (1.0, 0.36, 0.08), p.get("glow", 12.0)), 0.004, 2)
    for i in range(7):
        kit.lathe(root, "vlammetje", [(0.0, 0.0), (0.005, 0.006), (0.003, 0.022), (0.0, 0.034)], builders.emissive("geiser_blauw", (0.2, 0.45, 1.0), 26.0), (-0.036 + 0.012 * i, 0.084, z + R * 0.8 + 0.0185), 8)
    for s in (-1, 1):
        manor.tube([(s * 0.07, 0.0, z), (s * 0.07, -0.12, z), (s * 0.07, -0.16, z - 0.06), (s * 0.07, -0.18, 0.02)], 0.009, copper, 10, "leiding").parent = root
        kit.soft(root, "beugel", (s * R * 0.8, h * 0.55, 0.05), (0.03, 0.05, 0.12), iron, 0.004, 2)
    kit.lathe(root, "kraantje", [(0.0, 0.0), (0.014, 0.0), (0.016, 0.02), (0.0, 0.03)], brass, (0.07, -0.1, z + 0.012), 14)


def wastafel(root, p, w, h, d):
    china, brass, iron = M(CHINA), M(BRASS), M({"color": [0.42, 0.41, 0.36], "rough": 0.4, "noise": 0.5, "rust": 0.5, "grime": 0.6, "bevel": 0.0})
    plan = kit._superellipse(w / 2 - 0.02, d / 2 - 0.02, 64, 4.5)
    bowl = kit._superellipse(w / 2 - 0.09, d / 2 - 0.1, 64, 2.6)
    k = len(plan)
    rows = [(plan, 0.9, h - 0.17, 0.0), (plan, 0.98, h - 0.1, 0.0), (plan, 1.0, h - 0.03, 0.0), (plan, 1.03, h - 0.012, 0.0), (plan, 1.02, h, 0.0), (plan, 0.97, h - 0.004, 0.0), (bowl, 1.04, h - 0.006, 0.035), (bowl, 1.0, h - 0.016, 0.035), (bowl, 0.94, h - 0.06, 0.035), (bowl, 0.74, h - 0.12, 0.035), (bowl, 0.3, h - 0.145, 0.035)]
    V = [(x * s, y, z * s + o + d / 2) for q, s, y, o in rows for x, z in q]
    manor.fab("wasbak", V, [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(rows) - 1) for i in range(k)] + [tuple((len(rows) - 1) * k + i for i in range(k)), tuple(range(k))], china, root, 50)
    kit.soft(root, "opstand", (0, h + 0.05, 0.02), (w + 0.01, 0.14, 0.035), china, 0.014, 4)
    kit.lathe(root, "afvoer", [(0.0, 0.0), (0.02, 0.0), (0.018, 0.003), (0.0, 0.002)], brass, (0, h - 0.144, d / 2 + 0.035), 18)
    for s in (-1, 1):
        manor.tube([(s * (w / 2 - 0.05), 0.0, d - 0.06), (s * (w / 2 - 0.05), h - 0.15, d - 0.06)], 0.014, iron, 12, "poot").parent = root
        kit.lathe(root, "voet", [(0.0, 0.0), (0.03, 0.0), (0.026, 0.01), (0.014, 0.03)], iron, (s * (w / 2 - 0.05), 0, d - 0.06), 16)
        x = s * 0.13
        kit.lathe(root, "kraan", [(0.02, 0.0), (0.014, 0.01), (0.014, 0.05), (0.018, 0.056), (0.011, 0.07), (0.011, 0.082), (0.026, 0.086), (0.022, 0.096), (0.0, 0.098)], brass, (x, h, 0.07), 18)
        manor.tube([(x, h + 0.036, 0.07), (x, h + 0.045, 0.12), (x, h + 0.03, 0.145), (x, h + 0.016, 0.146)], [0.01, 0.009, 0.009, 0.01], brass, 10, "tuit").parent = root
    manor.tube([(-(w / 2 - 0.05), 0.36, d - 0.06), (w / 2 - 0.05, 0.36, d - 0.06)], 0.01, iron, 10, "regel").parent = root
    manor.tube([(0, h - 0.16, d / 2 + 0.03), (0, h - 0.3, d / 2 + 0.03), (0, h - 0.36, d / 2), (0, h - 0.34, d / 2 - 0.06), (0, h - 0.33, 0.0)], 0.017, brass, 12, "zwanenhals").parent = root


def voetnat(n, out, k):
    """What a wet dirty foot leaves on a tile: the tile itself seen through a dark stain, with the wet's shine on it."""
    tr, gl, m, fr = n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeBsdfGlossy"), n.node("ShaderNodeMixShader"), n.node("ShaderNodeFresnel")
    tr.inputs["Color"].default_value = (*k.get("stain", [0.2, 0.17, 0.12]), 1)
    gl.inputs["Roughness"].default_value, fr.inputs["IOR"].default_value = 0.16, 1.33
    n.put(fr.outputs[0], m.inputs[0])
    n.nt.links.new(tr.outputs[0], m.inputs[1])
    n.nt.links.new(gl.outputs[0], m.inputs[2])
    n.nt.links.new(m.outputs[0], out.inputs["Surface"])
    return m


manor_mats.RECIPES["voetnat"] = voetnat
manor_mats.WEAR["voetnat"] = {"bevel": 0.0, "grime": 0.0, "silt": 0.0}


def voetsporen(root, p, w, h, d):
    """Prints of wet bare feet along a path, left and right, each a heel, an edge, a ball and five toes."""
    m = M({"manor": "voetnat"})
    r, path, y = random.Random(p.get("seed", 3)), p["path"], p.get("y", 0.0052)
    left, step, walked = 1, p.get("step", 0.42), 0.0
    for (ax, az), (bx, bz) in zip(path, path[1:]):
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        while walked < L:
            cx, cz = ax + ux * walked + -uz * 0.075 * left, az + uz * walked + ux * 0.075 * left
            t = left * 0.12 + r.gauss(0, 0.05)
            fx, fz = ux * math.cos(t) - uz * math.sin(t), ux * math.sin(t) + uz * math.cos(t)
            at = lambda f, s: (cx + fx * f - fz * s * left, y, cz + fz * f + fx * s * left)
            sole = [(-0.115, 0.0), (-0.108, 0.022), (-0.08, 0.03), (-0.04, 0.03), (0.0, 0.034), (0.04, 0.044), (0.075, 0.042), (0.088, 0.02), (0.09, -0.008), (0.078, -0.034), (0.05, -0.04), (0.025, -0.022), (0.0, -0.002), (-0.04, 0.0), (-0.075, -0.024), (-0.105, -0.02)]
            kit.mesh("voetstap", [at(f, s) for f, s in sole], [tuple(range(len(sole)))], m, root)
            for f, s, q in ((0.115, -0.026, 0.0135), (0.118, -0.003, 0.0095), (0.113, 0.014, 0.0085), (0.104, 0.028, 0.008), (0.091, 0.041, 0.0075)):
                kit.mesh("teenafdruk", [at(f + q * 1.15 * math.cos(v), s + q * math.sin(v)) for v in (2 * math.pi * i / 12 for i in range(12))], [tuple(range(12))], m, root)
            left, walked = -left, walked + step
        walked -= L


def cloth(name, at, nu, nv, m, root):
    """A rumpled sheet of something, at(i / nu, j / nv)."""
    V = [at(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    return manor.fab(name, V, [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)], m, root, 180)


def handdoekrek(root, p, w, h, d):
    wood, linen = M({"manor": "wood", "ph": "dark_wood", "tint": [0.8, 0.58, 0.4], "gloss": 0.3, "scale": 0.7, "bevel": 0.0}), M({"color": [0.44, 0.42, 0.37], "color2": [0.3, 0.27, 0.22], "rough": 0.95, "noise": 0.7, "noise_scale": 14.0, "bevel": 0.0})
    for s in (-1, 1):
        kit.lathe(root, "stijl", [(0.0, 0.0), (0.016, 0.0), (0.02, 0.05), (0.014, 0.1), (0.014, h - 0.12), (0.02, h - 0.07), (0.012, h - 0.04), (0.02, h - 0.015), (0.0, h)], wood, (s * w / 2, 0.03, 0), 18)
        kit.soft(root, "slof", (s * w / 2, 0.022, 0), (0.045, 0.044, d), wood, 0.016, 3)
        for z, y in ((-0.09, h - 0.2), (0.09, h - 0.2), (0.0, h * 0.42)):
            kit.soft(root, "arm", (s * w / 2, y, z / 2), (0.022, 0.03, abs(z) + 0.03), wood, 0.006, 2)
    for z, y in ((-0.09, h - 0.2), (0.09, h - 0.2), (0.0, h - 0.06), (0.0, h * 0.42)):
        manor.tube([(-w / 2, y, z), (w / 2, y, z)], 0.0095, wood, 12, "roede").parent = root

    def towel(u, v):                                         # over the top rail, more of it in front
        x = -w * 0.33 + w * 0.6 * u + 0.02 * math.sin(v * 9) * (1 - u)
        s = v * 0.98 - 0.36
        fold = 0.016 * math.sin(u * 19 + 1.5 * math.sin(v * 4)) + 0.02 * noise.noise((u * 5, v * 4, 1.0))
        top = h - 0.048
        if abs(s) < 0.02:
            return (x, top, s)
        return (x, top - (abs(s) - 0.015) * 1.0, (0.018 if s > 0 else -0.018) + fold * min(1.0, abs(s) * 6) + (0.02 if s > 0 else -0.02) * min(1.0, abs(s) * 5))
    cloth("handdoek", towel, 46, 60, linen, root)


def hemd(root, p, w, h, d):
    """A nightdress stepped out of, wet through, as it fell (tools/blender/hemd_sim.py)."""
    f = manor_mats.ART / "hemd.npz"
    if not f.exists():
        raise FileNotFoundError(f"{f}: drop it first (blender -b --factory-startup -P tools/blender/hemd_sim.py)")
    q = np.load(f)
    nu, nv, V = int(q["nu"]), int(q["nv"]), q["v"] - [q["v"][:, 0].mean(), 0.0, q["v"][:, 2].mean()]
    m = M({"color": [0.42, 0.4, 0.35], "color2": [0.3, 0.28, 0.22], "rough": 0.75, "noise": 0.6, "noise_scale": 8.0, "bevel": 0.0})
    manor.fab("nachthemd", [tuple(v) for v in V], [(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(nv - 1) for i in range(nu)], m, root, 180)


def scherven(root, p, w, h, d):
    """The roof light's glass, on the floor under it."""
    import combino
    r, g = random.Random(p.get("seed", 6)), combino._glass("dakglas", (0.75, 0.86, 0.84), 0.1)
    for _ in range(p.get("count", 34)):
        a, L, n = r.uniform(0, 6.28), r.uniform(0.02, 0.11), r.choice((3, 4, 4, 5))
        x, z = r.gauss(0, w / 4), r.gauss(0, d / 4)
        pts = [(x + L * r.uniform(0.6, 1.0) * math.cos(a + 6.28 * i / n), z + L * r.uniform(0.4, 1.0) * math.sin(a + 6.28 * i / n)) for i in range(n)]
        tilt = r.uniform(0, 0.012)
        kit.mesh("scherf", [(u, 0.009 + (tilt if i == 0 else 0), v) for i, (u, v) in enumerate(pts)] + [(u, 0.012 + (tilt if i == 0 else 0), v) for i, (u, v) in enumerate(pts)], [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], g, root)


def stompkaars(root, p, w, h, d):
    """A stub of candle in its own wax, burning."""
    r, wax = random.Random(p.get("seed", 1)), M({"color": [0.62, 0.55, 0.4], "rough": 0.45, "noise": 0.2, "bevel": 0.0})
    R = w / 2
    kit.lathe(root, "stomp", [(0.0, 0.0), (R * 1.5, 0.0), (R * 1.35, 0.005), (R * 1.02, 0.01), (R, h * 0.96), (R * 0.9, h), (R * 0.7, h - 0.004), (0.0, h - 0.008)], wax, (0, 0, 0), 28)
    for _ in range(5):
        q, L = r.uniform(0, 6.28), r.uniform(0.3, 0.9) * h
        manor.tube([(R * math.cos(q), h - 0.002, R * math.sin(q)), (R * 1.04 * math.cos(q), h - L * 0.5, R * 1.04 * math.sin(q)), (R * 1.04 * math.cos(q), h - L, R * 1.04 * math.sin(q))], [0.003, 0.0035, 0.005], wax, 8, "druip").parent = root
    manor.tube([(0, h - 0.008, 0), (0.001, h + 0.008, 0)], 0.0012, M({"color": [0.01, 0.01, 0.01], "rough": 0.9, "bevel": 0.0}), 6, "pit").parent = root
    kit.lathe(root, "vlam", [(0.0, 0.0), (0.0045, 0.007), (0.005, 0.013), (0.003, 0.026), (0.0, 0.038)], builders.emissive("kaarsvlam", (1.0, 0.6, 0.22), 60.0), (0, h + 0.004, 0), 14)


kit.PROPS.update({f.__name__: f for f in (stompkaars, volbad, geiser, wastafel, voetsporen, handdoekrek, hemd, scherven)})
