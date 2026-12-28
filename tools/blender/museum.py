# damned_waters/tools/blender/museum.py
# Purpose: the Allard Pierson on the Rokin, an archaeological museum in an old bank, on the night it tried to move out: a
# sandstone front of giant fluted columns with its hall standing open and lit, every plinth in it empty; and what they
# used to carry the gods away (plywood crates of wood wool, a trolley, planks to a tour boat), and the water that lights up over a boat gone down.
#   an outdoor facade with "classic": {"fine": true, "height", "name", "banners": [bays], "hall": what its lamps give}
#   {"type": "krat", "size": [w, h, d], "holds": a hero prop's name, "no": "APM 09019", "lid": where the lid leans, "open": true}
#   {"type": "beeldkar", "size": [1.7, 0.3, 0.9], "holds": name, "turn", "lie": degrees it lies over, "straps": 2}
#   {"type": "loopplank", "pos", "to": [x, y, z], "wide": 0.9}     {"type": "lakentouw", "high": 7.5}   (knotted sheets, down a front)   {"type": "taxilicht"}
#   {"type": "muurreclame", "size": [w, h, 0.3], "image": "muur_koffie"}   (a painted end wall; tools/art/muur.py)
#   {"manor": "gracht", "lamps": [[x, z, how far it carries, strength]]}   a canal with lamps still burning under it
#
# ELI5: moving day at a house where the furniture is three thousand years old.
import math
import random

import bpy
from mathutils import Vector, noise

import builders
import gevel
import hero_props
import kit
import manor
import manor_mats
import street
from manor_mats import ART

at = lambda u, v, w: (u, v, w)
ZAND = {"manor": "zandsteen", "color": [0.46, 0.41, 0.315]}
WARM = (1.0, 0.72, 0.44)


# ── What it's made of ────────────────────────────────────────────────────────────
def zandsteen(n, out, k):
    """Sandstone a city has breathed on for a century and a half: black where it never rains (under every ledge), washed pale
    where it does, fine dark runs down from the joints, its beds showing as faint level bands."""
    c = k.get("color", [0.46, 0.41, 0.315])
    bed = n.noise(1.1, 7.0, stretch=(0.3, 0.3, 6.0), rough=0.6)
    col = n.mix([v * 0.74 for v in c], [min(1.0, v * 1.12) for v in c], n.ss(bed, 0.32, 0.68))
    col = n.mix(col, (0.8, 0.74, 0.66), n.mul(n.ss(n.noise(0.55, 5.0), 0.4, 0.66), 0.6), "MULTIPLY")
    up = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(n.N, up.inputs[0])
    z = up.outputs["Z"]
    under = n.mul(n.ss(z, 0.05, -0.45), n.add(0.55, n.mul(n.noise(3.0, 5.0), 0.6)))
    runs = n.mul(n.ss(n.noise(15.0, 6.0, stretch=(1, 1, 0.035), rough=0.6), 0.53, 0.7), n.ss(n.noise(0.9, 3.0), 0.35, 0.62))
    col = n.mix(col, (0.03, 0.027, 0.024), n.math("MAXIMUM", n.mul(under, 0.9), n.mul(runs, 0.5), True))
    moss = n.mul(n.ss(z, 0.45, 0.9), n.ss(n.noise(7.0, 7.0, rough=0.62), 0.45, 0.6))
    col = n.mix(col, (0.045, 0.055, 0.028), n.mul(moss, 0.75))
    f, wet = manor_mats._flood(), 0.0
    if f > 0:
        wet = n.flooded(f + 0.08, 0.1, 0.07)
        col = n.mix(col, (0.42, 0.38, 0.3), wet, "MULTIPLY")
    grit = n.add(n.mul(n.noise(190.0, 3.0), 0.35), n.mul(n.noise(26.0, 6.0), 0.6))
    return n.shader(out, col, n.sub(0.74, n.add(n.mul(wet, 0.36), n.mul(n.ss(z, 0.4, 0.9), 0.3))), n.bump(grit, 0.35, 0.003), **{"Specular IOR Level": 0.4})


def vaandel(n, out, k):
    """A printed cloth banner after a night of rain: darker where it's soaked, a little light through the weave."""
    col = n.image(ART / f"{k['image']}.png", n.uv())
    soaked = n.ss(n.noise(1.6, 5.0, stretch=(1, 1, 0.3)), 0.36, 0.62)
    col = n.mix(col, (0.5, 0.5, 0.52), n.mul(soaked, 0.85), "MULTIPLY")
    weave = n.bump(n.add(n.noise(420.0, 1.0), n.mul(n.noise(9.0, 4.0), 0.8)), 0.25, 0.0015)
    return n.shader(out, col, n.sub(0.72, n.mul(soaked, 0.3)), weave)


def houtwol(n, out, k):
    """Wood wool: pale curls, each its own yellow, brown where the wet has got to it."""
    i = n.node("ShaderNodeNewGeometry")
    wet = n.ss(n.noise(3.0, 4.0), 0.4, 0.6)
    col = n.mix((0.34, 0.24, 0.105), (0.52, 0.4, 0.2), i.outputs["Random Per Island"])
    return n.shader(out, n.mix(col, (0.42, 0.34, 0.24), wet, "MULTIPLY"), n.sub(0.8, n.mul(wet, 0.3)))


def gracht(n, out, k):
    """The canal at night, a mirror broken by small ripples; and where a boat went down with her lamps on, the
    murk round them glows green, brightest over the lamp, gone a few metres off."""
    rip = n.add(n.noise(1.7, 7.0, stretch=(1.0, 0.5, 1.0), rough=0.62), n.mul(n.noise(30.0, 2.0), 0.13))
    b = n.shader(out, (0.005, 0.008, 0.007), 0.012, n.bump(rip, 0.32, 0.05))
    b.inputs["IOR"].default_value = 1.33
    if k.get("lamps"):
        sep = n.node("ShaderNodeSeparateXYZ")
        n.nt.links.new(n.P, sep.inputs[0])
        glow = 0.0
        for x, z, far, strength in k["lamps"]:
            dx, dz = n.sub(sep.outputs["X"], x), n.add(sep.outputs["Y"], z)
            d = n.math("SQRT", n.add(n.mul(dx, dx), n.mul(dz, dz)))
            glow = n.add(glow, n.mul(n.math("EXPONENT", n.mul(d, -1.0 / far)), strength))
        glow = n.mul(glow, n.add(0.45, n.mul(n.noise(0.9, 5.0), 1.1)))            # silt hanging in it, in clouds
        n.put(n.mix((0.028, 0.16, 0.1), (0.3, 0.5, 0.22), n.ss(glow, 0.2, 1.6)), b.inputs["Emission Color"])
        n.put(glow, b.inputs["Emission Strength"])
    return b


def oudereclame(n, out, k):
    """An advertisement painted on brick a century back: gone from the joints first, then off whole courses, runs of
    soot over what's left."""
    col, rough, nor = n.scan("medieval_red_brick", 1.0)
    brick = n.mix(col, k.get("tint", [0.5, 0.45, 0.42]), 1.0, "MULTIPLY")
    t = n.node("ShaderNodeTexImage", extension="CLIP")
    t.image = bpy.data.images.load(str(ART / f"{k['image']}.png"), check_existing=True)
    n.nt.links.new(n.uv(), t.inputs["Vector"])
    worn = n.add(n.mul(n.noise(0.5, 6.0, rough=0.62), 0.6), n.mul(n.noise(14.0, 6.0, rough=0.7), 0.4))
    left = n.mul(n.mul(t.outputs["Alpha"], n.ss(worn, 0.62, 0.42)), n.ss(n.grey(col), 0.012, 0.07))      # (the dark joints lost theirs)
    c = n.mix(brick, n.mix(t.outputs["Color"], (0.5, 0.47, 0.42), 1.0, "MULTIPLY"), n.mul(left, 0.8))
    runs = n.ss(n.noise(5.0, 6.0, stretch=(1, 1, 0.04)), 0.5, 0.68)
    c = n.mix(c, (0.03, 0.027, 0.024), n.mul(runs, 0.55))
    return n.shader(out, c, 0.8, n.normal(nor, 1.3))


for q in (zandsteen, oudereclame, vaandel, houtwol, gracht):
    manor_mats.RECIPES[q.__name__] = q
    manor_mats.WEAR[q.__name__] = {"bevel": 0.0, "grime": 0.0, "silt": 0.0}


# ── Stone ────────────────────────────────────────────────────────────────────────
def blocks(root, W, v0, v1, holes, m, r, tall=0.5, wide=1.05, out=0.055, cham=0.028):
    """Rusticated stone: great blocks with a chamfered joint round each, cut where a window comes through."""
    V, F = [], []
    rows = round((v1 - v0) / tall)
    for j in range(rows):
        a, b = v0 + j * tall, v0 + (j + 1) * tall
        cuts = sorted({0.0, W} | {q for h in holes if h[2] < b - 0.02 and h[3] > a + 0.02 for q in h[:2]})
        x = -wide * (0.5 if j % 2 else 0.0)
        us = [0.0]
        while x < W:
            x += wide
            if 0.25 < x < W - 0.25 and all(abs(x - c) > 0.3 for c in cuts):
                us.append(x)
        us = sorted(set(us) | set(cuts))
        for u0, u1 in zip(us, us[1:]):
            mid = (u0 + u1) / 2
            if any(h[0] < mid < h[1] and h[2] < (a + b) / 2 < h[3] for h in holes):
                continue
            k, d = len(V), out + r.uniform(-0.006, 0.006)
            for q, w in ((0.004, -0.02), (0.004, d - cham * 0.7), (cham, d)):
                V += [(u0 + q, a + q, w), (u1 - q, a + q, w), (u1 - q, b - q, w), (u0 + q, b - q, w)]
            F += [(k + 8, k + 9, k + 10, k + 11)] + [(k + 4 * i + c, k + 4 * i + (c + 1) % 4, k + 4 * i + 4 + (c + 1) % 4, k + 4 * i + 4 + c) for i in range(2) for c in range(4)]
    return manor.fab("blokken", V, F, m, root, 18)


def lintel(root, u0, u1, v, m, tall=0.62, n=7):
    """A flat arch over an opening: splayed stones, the middle one standing proud."""
    c, H = (u0 + u1) / 2, tall
    a, b = u0 - 0.1, u1 + 0.1
    for i in range(n):
        s, t = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        lean = lambda x: (x - c) * 0.24
        key = i == n // 2
        up, out = H * (1.16 if key else 1.0), 0.15 if key else 0.085
        P = [(s + 0.006, v), (t - 0.006, v), (t - 0.006 + lean(t), v + up), (s + 0.006 + lean(s), v + up)]
        kit.bevel(kit.prism(root, "boogsteen", P, out + 0.03, m, ((0, 0, -0.03), (1, 0, 0), (0, 1, 0), (0, 0, 1))), 0.012, 2)


def column(root, u, w, v0, v1, R, m, cap=True, flutes=22):
    """A fluted column on its base, a little drawn in toward the top, under an Ionic capital."""
    base = [(1.36, 0.0), (1.36, 0.16), (1.3, 0.17), (1.36, 0.2), (1.385, 0.26), (1.36, 0.32), (1.28, 0.355), (1.16, 0.375), (1.12, 0.42), (1.15, 0.46), (1.22, 0.48), (1.235, 0.52), (1.21, 0.56), (1.1, 0.585), (1.03, 0.62), (1.0, 0.68)]
    kit.lathe(root, "zuilvoet", [(q * R, v0 + y * R * 1.25) for q, y in base], m, (u, 0, w), 48, caps=False)
    lo, hi = v0 + 0.8 * R, v1 - (0.62 if cap else 0.1) * R
    per, n = 8, flutes * 8
    rows, V = 16, []
    for j in range(rows + 1):
        t = j / rows
        r1 = R * (1.0 - 0.145 * max(0.0, (t - 0.3) / 0.7) ** 1.6)
        run = min(1.0, t * rows / 0.55, (1 - t) * rows / 0.55)                # (the flutes stop short, in a round end)
        for i in range(n):
            s = (i % per) / per
            deep = 0.0 if s < 0.14 else math.sin(math.pi * (s - 0.14) / 0.86) ** 0.8
            q = r1 - 0.105 * R * deep * run
            a = 2 * math.pi * i / n
            V.append((u + q * math.cos(a), lo + (hi - lo) * t, w + q * math.sin(a)))
    manor.fab("schacht", V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rows) for i in range(n)], m, root, 40)
    if not cap:
        return
    r1 = R * 0.855
    kit.lathe(root, "echinus", [(r1, hi), (r1 * 1.05, hi + 0.02), (r1 * 1.05, hi + 0.05), (r1 * 1.02, hi + 0.06), (r1 * 1.2, hi + 0.18 * R / 0.4), (r1 * 1.24, hi + 0.26 * R / 0.4)], m, (u, 0, w), 48, caps=False)
    y = v1 - 0.33 * R
    kit.soft(root, "abacus", (u, v1 - 0.05 * R - 0.02, w), (2.32 * R, 0.13 * R + 0.02, 2.2 * R), m, 0.012, 3)
    for s in (-1, 1):                                       # its scrolls: a drum from front to back, a spiral on its face
        c = (u + s * 1.02 * R, y - 0.13 * R)
        q = 0.36 * R
        prof = [(q, 1.0), (q * 0.86, 0.72), (q * 0.7, 0.3), (q * 0.66, 0.0), (q * 0.7, -0.3), (q * 0.86, -0.72), (q, -1.0)]
        ring = 28
        V = [(c[0] + rr * math.cos(2 * math.pi * i / ring), c[1] + rr * math.sin(2 * math.pi * i / ring), w + z * R * 1.06) for rr, z in prof for i in range(ring)]
        F = [(j * ring + i, j * ring + (i + 1) % ring, (j + 1) * ring + (i + 1) % ring, (j + 1) * ring + i) for j in range(len(prof) - 1) for i in range(ring)] + [tuple(range(ring)), tuple(range((len(prof) - 1) * ring, len(prof) * ring))[::-1]]
        manor.fab("voluut", V, F, m, root, 35)
        spiral = []
        for i in range(64):
            t = i / 63
            a = math.pi / 2 - s * t * 2.6 * 2 * math.pi
            rr = q * (1.0 - 0.8 * t)
            spiral.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), w + 1.07 * R))
        manor.tube(spiral, [0.05 * R * (1.0 - 0.45 * i / 63) for i in range(64)], m, 8, "krul").parent = root
        manor.tube([(c[0], c[1], w + 1.0 * R), (c[0], c[1], w + 1.13 * R)], 0.09 * R, m, 14, "oog").parent = root
    kit.soft(root, "kussen", (u, y + 0.12 * R, w), (2.0 * R, 0.17 * R, 2.12 * R), m, 0.03 * R, 3)


KROON = [(-0.1, 0.0), (0.05, 0.0), (0.05, 0.05), (0.09, 0.07), (0.1, 0.1), (0.24, 0.115), (0.25, 0.1), (0.25, 0.19), (0.275, 0.2), (0.3, 0.235), (0.34, 0.255), (0.34, 0.285), (-0.1, 0.33)]


def fronton(root, u0, u1, v, m, round_=False, w=0.0, out=0.9):
    """The little temple gable over a window (or a low bow), on two brackets."""
    P = [(q * out + w, y * 0.85) for q, y in KROON]
    manor.run(at, u0, u1, v, P, m, "fronton", root)
    L, c = u1 - u0, (u0 + u1) / 2
    rise = 0.36
    if round_:
        n = 18
        arc = [(u0 + L * i / n, v + 0.25 + rise * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]
        kit.prism(root, "timpaan", [(u0, v + 0.2)] + arc + [(u1, v + 0.2)], 0.1 + w, m, ((0, 0, -0.02), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
        for i in range(n):
            (a, b), (d, e) = arc[i], arc[i + 1]
            t = math.atan2(e - b, d - a)
            manor.run(lambda s, y, q, a=a, b=b, t=t: (a + s * math.cos(t) - y * math.sin(t), b + s * math.sin(t) + y * math.cos(t), q), -0.004, math.hypot(d - a, e - b) + 0.012, 0.0, [(q, y * 0.75) for q, y in P], m, "boogfronton", root)
    else:
        kit.prism(root, "timpaan", [(u0, v + 0.2), (u1, v + 0.2), (c, v + 0.26 + rise)], 0.1 + w, m, ((0, 0, -0.02), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
        t, s_ = math.atan2(rise, L / 2), math.hypot(rise, L / 2)
        for s in (1, -1):
            manor.run(lambda a, y, q, s=s: (c + s * (-L / 2 + a * math.cos(t) - y * math.sin(t)), v + 0.25 + a * math.sin(t) + y * math.cos(t), q), 0.0, s_ + 0.03, 0.0, [(q, y * 0.75) for q, y in P], m, "helling", root)
    for x in (u0 + 0.13, u1 - 0.13):
        S = [(0.0, 0.0), (0.05, 0.01), (0.09, 0.05), (0.08, 0.12), (0.1, 0.22), (0.17, 0.32), (0.2, 0.4), (0.18, 0.46), (0.0, 0.46)]
        kit.bevel(kit.prism(root, "console", [(z + w, y) for z, y in S], 0.13, m, ((x - 0.065, v - 0.47, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0))), 0.012, 2)


BALUSTER = [(0.07, 0.0), (0.07, 0.05), (0.05, 0.06), (0.056, 0.085), (0.045, 0.1), (0.04, 0.13), (0.064, 0.2), (0.078, 0.27), (0.07, 0.35), (0.046, 0.46), (0.038, 0.53), (0.048, 0.55), (0.05, 0.575), (0.066, 0.59), (0.066, 0.64)]


def balustrade(root, a, b, v, m, posts=(), step=0.26):
    """Turned stone balusters between a plinth and a rail: from a to b, (u, w) each."""
    A, B = Vector(a), Vector(b)
    L, t = (B - A).length, (B - A).normalized()
    turn = lambda s, y, q: (a[0] + t.x * s - t.y * -q, v + y, a[1] + t.y * s + t.x * q)
    manor.run(turn, 0.0, L, 0.0, [(-0.13, 0.0), (0.13, 0.0), (0.13, 0.1), (0.1, 0.13), (-0.1, 0.13), (-0.13, 0.1)], m, "voetlijst", root)
    manor.run(turn, 0.0, L, 0.77, [(-0.12, 0.0), (0.12, 0.0), (0.15, 0.03), (0.15, 0.09), (0.12, 0.13), (-0.12, 0.13), (-0.15, 0.09), (-0.15, 0.03)], m, "leuning", root)
    first, n = None, max(1, int(L / step))
    for i in range(n):
        s = L * (i + 0.5) / n
        if any(abs(s - q) < 0.24 for q in posts):
            continue
        p = turn(s, 0.13, 0.0)
        if first is None:
            first = kit.lathe(root, "baluster", BALUSTER, m, (0, 0, 0), 20)
            ob = first
        else:
            ob = bpy.data.objects.new("baluster", first.data)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent = root
        ob.location = builders.g2b(p)
    for q in posts:
        c = turn(q, 0.45, 0.0)
        kit.soft(root, "post", c, (0.44, 0.9, 0.44) if abs(t.x) > 0.5 else (0.44, 0.9, 0.44), m, 0.014, 3)
        kit.soft(root, "postdek", (c[0], v + 0.94, c[2]), (0.54, 0.1, 0.54), m, 0.022, 3)


# ── The front ────────────────────────────────────────────────────────────────────
def front(root, f, W, rng):
    k = f["classic"]
    H, g0, n = k.get("height", 17.0), 5.0, k.get("bays", 5)
    r = random.Random(f"{f.get('seed', 1)} museum")
    seed, bay, mid = r.random() * 90, W / n, W / 2
    zand, zand2 = builders.material(ZAND), builders.material({**ZAND, "color": [0.4, 0.355, 0.275]})
    flat = {"manor": "gevelsteen", "ph": "large_sandstone_blocks", "mend": "large_sandstone_blocks", "tint": [1.0, 0.93, 0.8], "bump": 0.8}
    white = builders.material(gevel.PAINT)
    glass = gevel.combino._glass("oud_glas", (0.5, 0.54, 0.52), 0.85)
    up = 0.75                                                # the hall's floor
    door = (mid - 1.25, mid + 1.25, up, 4.05)
    low = [(bay * (i + 0.5) - 0.78, bay * (i + 0.5) + 0.78, 1.5, 4.0) for i in range(n) if i != n // 2]
    first = [(bay * (i + 0.5) - 0.8, bay * (i + 0.5) + 0.8, g0 + 1.0, g0 + 4.0) for i in range(n)]
    upper = [(bay * (i + 0.5) - 0.72, bay * (i + 0.5) + 0.72, g0 + 5.6, g0 + 7.8) for i in range(n)]
    holes = low + first + upper
    top = H - 3.4                                            # under the architrave
    gevel.wall(root, W, H - 1.6, holes + [door], seed, flat, [(a, b, c) for a, b, c, _ in first + upper], [(0.6, 9.0), (W - 0.4, 7.0)], top)
    blocks(root, W, 0.5, g0, holes + [door], zand2, r)
    kit.soft(root, "plint", (mid, 0.22, 0.02), (W + 0.04, 0.56, 0.24), zand2, 0.03, 3)
    lit = k.get("lit", {})
    for i, (a, b, c, d) in enumerate(holes):
        gevel.window(root, a, b, c, d, r, white, glass, r.choice((0.0, 0.0, 0.1, 0.4)), tuple(lit[str(i)]) if str(i) in lit else None, 0.35, 2, (2, 3) if d - c > 2.4 else (2, 2))
        gevel.sill(root, a, b, c, zand, 0.13, 0.14)
        if i < len(low):
            lintel(root, a, b, d, zand2)
        else:
            manor.rings(at, a - 0.16, b + 0.16, c, d + 0.16, [(0.0, -0.02), (0.0, 0.06), (0.012, 0.075), (0.05, 0.075), (0.06, 0.06), (0.14, 0.06), (0.15, 0.04), (0.16, -0.01)], zand, "omlijsting", root, cap=False, sides="lrt")
            if i < len(low) + n:
                fronton(root, a - 0.42, b + 0.42, d + 0.36, zand, i % 2 == 0)
    lintel(root, door[0], door[1], door[3], zand2, 0.6, 9)

    # the band the columns stand on, the columns, what they carry
    manor.run(at, -0.02, W + 0.02, g0 - 0.1, [(-0.1, 0.0), (0.08, 0.0), (0.1, 0.03), (0.1, 0.12), (0.34, 0.14), (0.38, 0.16), (0.38, 0.27), (0.35, 0.3), (0.31, 0.32), (-0.1, 0.36)], zand, "waterlijst", root)
    R, foot = 0.42, g0 + 0.75
    us = [0.55] + [bay * i for i in range(1, n)] + [W - 0.55]
    for i, u in enumerate(us):
        kit.soft(root, "piedestal", (u, g0 + 0.49, 0.16), (1.24, 0.5, 0.92), zand, 0.02, 3)
        kit.soft(root, "piedestal_dek", (u, g0 + 0.72, 0.16), (1.34, 0.08, 1.02), zand, 0.02, 3)
        column(root, u, 0.16, foot, top, R, zand)
    manor.run(at, -0.06, W + 0.06, top, [(-0.1, 0.0), (0.5, 0.0), (0.5, 0.2), (0.53, 0.215), (0.53, 0.43), (0.56, 0.445), (0.6, 0.49), (0.6, 0.53), (0.5, 0.55), (0.5, 1.22), (0.54, 1.25), (0.57, 1.29), (0.57, 1.33), (-0.1, 1.35)], zand, "architraaf", root)
    V, F, d = [], [], 0.2
    for i in range(int(W / d)):                              # its teeth
        u, q = 0.04 + i * d, len(V)
        V += [(u + x, top + 1.34 + y, z) for x in (0, 0.12) for y in (0, 0.15) for z in (0.4, 0.68)]
        F += [tuple(q + j for j in t) for t in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    manor.fab("tanden", V, F, zand, root, 20)
    manor.run(at, -0.12, W + 0.12, top + 1.49, [(-0.1, 0.0), (0.72, 0.0), (0.72, 0.03), (1.0, 0.05), (1.02, 0.03), (1.02, 0.16), (1.05, 0.17), (1.08, 0.22), (1.14, 0.29), (1.16, 0.31), (1.16, 0.35), (-0.1, 0.4)], zand, "kroonlijst", root)
    bronze = builders.material({"color": [0.3, 0.2, 0.075], "color2": [0.1, 0.13, 0.09], "rough": 0.36, "metal": 0.95, "noise": 0.8, "noise_scale": 8.0, "grime": 0.6, "bevel": 0.0})
    gevel.letters(root, "  ".join(" ".join(q) for q in k.get("name", "ALLARD PIERSON").split()), mid, top + 0.88, 0.515, 0.58, bronze, "DejaVuSerif-Bold.ttf", 0.022)
    balustrade(root, (0.2, 0.42), (W - 0.2, 0.42), top + 1.88, zand, [u - 0.2 for u in us])
    kit.mesh("dak", [(0, H - 1.6, -0.3), (W, H - 1.6, -0.3), (W, H - 1.2, -9.0), (0, H - 1.2, -9.0), (0, 0, -9.0), (W, 0, -9.0)], [(0, 1, 2, 3), (3, 2, 5, 4)], builders.material({"color": [0.02, 0.02, 0.022], "rough": 0.8}), root)

    porch(root, mid, up, door, zand, zand2, bronze, r)
    hall(root, mid, up, door, k.get("hall", 1.0), r)
    for j, i in enumerate(k.get("banners", [1, 3])):
        banner(root, bay * (i + 0.5), top - 0.35, 1.7, 6.6, 0.74, r, k.get("torn") == i, bronze)
    return root


def porch(root, mid, up, door, zand, zand2, bronze, r):
    """Steps up between two pairs of columns, a balcony on them, a lantern each side, the doors stood open."""
    deep, w = 1.75, 2.35
    for i in range(4):
        y, z = up - i * up / 4, deep + 0.12 + 0.32 * i
        kit.soft(root, "trede", (mid, y - up / 8, z / 2), (2 * w + 0.5 + (0.0 if i == 0 else 0.0), up / 4 - 0.004, z), zand2, 0.016, 3)
    for s in (-1, 1):
        kit.soft(root, "wang", (mid + s * (w + 0.5), up / 2 + 0.04, 1.35), (0.56, up + 0.08, 2.75), zand, 0.022, 3)
        for x, z in ((w - 0.62, 1.38), (w + 0.12, 1.38)):
            column(root, mid + s * x, z, up, 4.12, 0.22, zand, flutes=18)
        kit.soft(root, "pilaster", (mid + s * (w - 0.25), up + 1.68, 0.1), (1.15, 3.36, 0.12), zand, 0.012, 3)
        iron = builders.material(gevel.IRON)                 # a lantern on each cheek: a square glass on a stem
        c = (mid + s * (w + 0.5), up + 0.08, 2.35)
        kit.lathe(root, "stam", [(0.13, 0.0), (0.13, 0.05), (0.07, 0.09), (0.05, 0.2), (0.075, 0.27), (0.04, 0.36), (0.034, 1.0), (0.06, 1.05), (0.1, 1.09), (0.1, 1.12)], iron, c, 20)
        kit.lathe(root, "lamp", [(0.0, 1.13), (0.09, 1.13), (0.15, 1.5), (0.0, 1.5)], builders.emissive("museum_lantaarn", WARM, 9.0), c, 6, smooth=False)
        for i in range(6):
            a = 2 * math.pi * i / 6
            manor.tube([(c[0] + 0.095 * math.cos(a), c[1] + 1.12, c[2] + 0.095 * math.sin(a)), (c[0] + 0.158 * math.cos(a), c[1] + 1.51, c[2] + 0.158 * math.sin(a))], 0.008, iron, 6, "spijl").parent = root
        kit.lathe(root, "kap", [(0.19, 1.5), (0.19, 1.52), (0.09, 1.64), (0.03, 1.68), (0.04, 1.72), (0.0, 1.76)], iron, c, 6, smooth=False)
    P = [(-0.1, 0.0), (0.0, 0.0), (0.0, 0.12), (0.025, 0.13), (0.025, 0.25), (0.05, 0.28), (0.0, 0.3), (0.0, 0.5), (0.05, 0.53), (0.16, 0.55), (0.16, 0.63), (0.2, 0.68), (0.2, 0.71), (-0.1, 0.73)]
    a, b, z = mid - w - 0.42, mid + w + 0.42, deep - 0.08
    manor.run(lambda u, v, q: (u, v, z + q), a, b, 4.12, P, zand, "balkonlijst", root)
    for s, x in ((-1, a), (1, b)):
        manor.run(lambda u, v, q, s=s, x=x: (x + s * q, v, u), -0.05, z + 0.02, 4.12, P, zand, "balkonzij", root)
    kit.soft(root, "balkon", (mid, 4.72, z / 2), (b - a + 0.1, 0.2, z + 0.1), zand, 0.01, 2)
    balustrade(root, (a + 0.1, z - 0.06), (b - 0.1, z - 0.06), 4.85, zand, [0.12, b - a - 0.32])
    oak = builders.material({"manor": "paint", "color": [0.02, 0.05, 0.035], "rough": 0.3, "noise": 0.4, "grime": 0.7, "streaks": 0.5, "silt": 0.7, "bevel": 0.002})
    h, wide = door[3] - up, (door[1] - door[0]) / 2
    for s, x, open_ in ((1, door[0], 84), (-1, door[1], 71)):                   # the leaves, folded back into the hall
        q = math.radians(open_)
        L = lambda u, v, w, s=s, x=x, q=q: (x + s * (u * math.cos(q) + w * math.sin(q)), up + v, -0.28 - u * math.sin(q) + w * math.cos(q))
        manor.rings(L, 0.0, wide, 0.02, h - 0.02, [(0.0, -0.06), (0.0, 0.0), (0.13, 0.0)], oak, "deur", root, cap=False)
        for v0, v1 in ((0.15, 0.95), (1.1, 2.1), (2.25, h - 0.15)):
            manor.rings(L, 0.13, wide - 0.13, v0, v1, [(0.0, 0.0), (0.014, -0.012), (0.03, -0.014), (0.05, -0.02), (0.1, -0.004)], oak, "paneel", root)
        for v0, v1 in ((0.0, 0.15), (0.95, 1.1), (2.1, 2.25), (h - 0.15, h)):
            manor.slab(L, 0.13, wide - 0.13, v0, v1, -0.05, 0.0, oak, "dorpel", root)
        manor.tube([L(wide - 0.08, 1.05, 0.0), L(wide - 0.08, 1.07, 0.07), L(wide - 0.08, 1.4, 0.07), L(wide - 0.08, 1.42, 0.0)], 0.014, bronze, 10, "greep").parent = root


def hall(root, mid, up, door, power, r):
    """What you see through the doors: a chequered floor, a stair with a red runner, and lit plinths with nobody on them."""
    a, b, back, high = mid - 3.4, mid + 3.4, -9.6, up + 4.6
    wall_ = builders.material({"manor": "lime", "color": [0.56, 0.42, 0.29]})
    M_ = [builders.material({"manor": "marble", "color": c, "vein": v, "rough": 0.1}) for c, v in (([0.46, 0.44, 0.4], [0.2, 0.2, 0.21]), ([0.02, 0.02, 0.022], [0.4, 0.38, 0.34]))]
    stone = builders.material({"manor": "marble", "color": [0.4, 0.37, 0.32], "vein": [0.22, 0.2, 0.18], "rough": 0.2, "local": True})
    red = builders.material({"manor": "velvet", "color": [0.17, 0.014, 0.014]})
    s = 0.6
    sets = [([], []), ([], [])]
    for i in range(int((b - a) / s) + 1):
        for j in range(int((-0.28 - back) / s) + 1):
            V, F = sets[(i + j) % 2]
            q, x, z = len(V), a + i * s, back + j * s
            V += [(x, up, z), (min(x + s, b), up, z), (min(x + s, b), up, min(z + s, -0.28)), (x, up, min(z + s, -0.28))]
            F.append((q, q + 3, q + 2, q + 1))
    for (V, F), m in zip(sets, M_):
        kit.mesh("tegelvloer", V, F, m, root)
    z = -0.31
    kit.mesh("hal", [(a, up, z), (b, up, z), (b, high, z), (a, high, z), (a, up, back), (b, up, back), (b, high, back), (a, high, back)], [(4, 5, 6, 7), (0, 4, 7, 3), (5, 1, 2, 6), (7, 6, 2, 3)], wall_, root)
    for q, x in ((1, a), (-1, b)):                           # pilasters down both sides, a cornice over them
        side = lambda u, v, w, q=q, x=x: (x + q * w, v, u)
        manor.run(side, back, z, high - 0.5, [(-0.02, 0.0), (0.06, 0.0), (0.08, 0.05), (0.2, 0.1), (0.24, 0.2), (0.26, 0.26), (-0.02, 0.3)], stone, "hallijst", root)
        for i in range(4):
            u = back + 1.0 + i * 2.35
            kit.soft(root, "halpilaster", (x + q * 0.06, up + 2.0, u), (0.12, 4.0, 0.5), stone, 0.01, 2)
    steps = 9                                                # the stair, and its runner
    for i in range(steps):
        y, z0 = up + 0.165 * (i + 1), -4.4 - 0.32 * i
        kit.soft(root, "haltrede", (mid, y - 0.0825, (z0 + back) / 2), (3.0, 0.16, z0 - back), stone, 0.01, 2)
        kit.soft(root, "loper", (mid, y + 0.004, z0 - 0.15), (1.5, 0.012, 0.33), red, 0.004, 2)
        kit.soft(root, "loper", (mid, y - 0.08, z0 + 0.004), (1.5, 0.165, 0.012), red, 0.004, 2)
    for i, (x, z) in enumerate(((-2.3, -2.6), (2.3, -2.6), (-2.45, -5.6), (2.45, -5.6), (0.0, -8.6))):
        y = up + (0.165 * steps if i == 4 else 0.0)
        kit.soft(root, "sokkel", (mid + x, y + 0.5, z), (0.66, 1.0, 0.66), stone, 0.012, 3)
        kit.soft(root, "sokkeldek", (mid + x, y + 1.03, z), (0.76, 0.07, 0.76), stone, 0.012, 3)
        kit.soft(root, "naamplaat", (mid + x, y + 0.72, z + 0.335), (0.34, 0.12, 0.012), builders.material({"color": [0.5, 0.48, 0.43], "rough": 0.4}), 0.002, 1)
        if power:
            ld = bpy.data.lights.new("spotje", "SPOT")
            ld.energy, ld.color, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = 620.0 * power, WARM, math.radians(26), 0.5, 0.03
            ob = bpy.data.objects.new("spotje", ld)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent, ob.location = root, builders.g2b((mid + x * 0.8, high - 0.1, z + 0.5))
            ob.rotation_euler = (Vector(builders.g2b((mid + x, y + 1.0, z))) - ob.location).to_track_quat("-Z", "Y").to_euler()
    if power:
        L = street.area_light(root, (mid, high - 0.12, -4.5), 2.4, 5.0, 950.0 * power, WARM, "hallicht")
        L.rotation_euler = (0.0, 0.0, 0.0)


def banner(root, u, v, w, h, z, r, torn, bronze):
    """The exhibition's banner on its bronze rod. torn: its lower half has let go along one side and folded over."""
    nx, ny, ph = 26, 90, r.uniform(0, 6)
    V, UV = [], []
    for j in range(ny + 1):
        t = j / ny
        for i in range(nx + 1):
            s = i / nx
            x, y = (s - 0.5) * w, -t * h
            q = 0.05 * math.sin(3.1 * t * 2 + ph + 2.2 * s) * t + 0.035 * math.sin(9.0 * s + 2.5 * t + ph) * (0.2 + t)
            if torn and t > 0.45:                             # it swings out and hangs from the corner that held
                k = (t - 0.45) / 0.55
                x, y, q = x * (1 - 0.55 * k * s) - 0.35 * k * k * s, y + 0.62 * k * (s ** 1.4) * h * 0.24, q + 0.34 * k * math.sin(2.6 * s + 1.0) + 0.1 * math.sin(11 * s + 4 * k) * k
            V.append((u + x, v + y, z + q))
            UV.append((s, 1 - t))
    c = nx + 1
    F = [(j * c + i, (j + 1) * c + i, (j + 1) * c + i + 1, j * c + i + 1) for j in range(ny) for i in range(nx)]
    ob = kit.mesh("vaandel", V, F, builders.material({"manor": "vaandel", "image": "allard_vaandel"}), root, smooth=True)
    lay = ob.data.uv_layers.active or ob.data.uv_layers.new(name="UVMap")
    for p in ob.data.polygons:
        for li in p.loop_indices:
            lay.data[li].uv = UV[ob.data.loops[li].vertex_index]
    for y in (v + 0.02, v - h if not torn else None):
        if y is not None:
            manor.tube([(u - w / 2 - 0.12, y, z), (u + w / 2 + 0.12, y, z)], 0.022, bronze, 10, "roede").parent = root
    for s in (-1, 1):
        manor.tube([(u + s * w * 0.42, v + 0.02, 0.0), (u + s * w * 0.42, v + 0.02, z)], 0.016, bronze, 8, "arm").parent = root


# ── Moving day ───────────────────────────────────────────────────────────────────
def planks(root, L, u0, u1, v0, v1, t, m, r, wide=0.15, along=True):
    """Boards side by side with gaps between them, on the plane L(u, v, w)."""
    a, b = (v0, v1) if along else (u0, u1)
    n = max(1, round((b - a) / wide))
    V, F = [], []
    for i in range(n):
        p, q = a + (b - a) * i / n + 0.004, a + (b - a) * (i + 1) / n - 0.004
        e0, e1, dw = r.uniform(-0.004, 0.004), r.uniform(-0.004, 0.004), r.uniform(-0.002, 0.002)
        c = [(u0 + e0, p, u1 + e1, q)] if along else [(p, v0 + e0, q, v1 + e1)]
        for x0, y0, x1, y1 in c:
            k = len(V)
            V += [L(x, y, w + dw) for w in (-t, 0.0) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            F += [tuple(k + j for j in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    return manor.fab("planken", V, F, m, root, 20)


def wool(root, lo, hi, count, r, spill=0.0):
    """Wood wool: long pale curls packed in a box (and some of it out over the side)."""
    V, F = [], []
    for _ in range(count):
        out = r.random() < spill
        c = Vector((r.uniform(lo[0], hi[0]), r.uniform(lo[1], hi[1]), r.uniform(lo[2], hi[2])))
        if out:
            c = Vector((r.gauss((lo[0] + hi[0]) / 2, (hi[0] - lo[0]) * 0.55), 0.02 + abs(r.gauss(0, 0.03)), hi[2] + abs(r.gauss(0, 0.32)) + 0.05))
        d = Vector((r.gauss(0, 1), r.gauss(0, 0.35), r.gauss(0, 1))).normalized()
        e = d.cross(Vector((0.2, 1, 0.1))).normalized()
        q, turns, ln, wd = r.uniform(0.014, 0.04), r.uniform(0.4, 1.7), r.uniform(0.08, 0.26), r.uniform(0.0008, 0.0019)
        n, k = 16, len(V)
        up = d.cross(e)
        for i in range(n + 1):
            t = i / n
            a = t * turns * 2 * math.pi
            p = c + d * (t - 0.5) * ln + e * q * math.cos(a) + up * q * math.sin(a)
            for s in (-1, 1):
                V.append(tuple(p + (d * 0.6 + up * math.cos(a) * 0.8).normalized() * wd * s))
        F += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(n)]
    return kit.mesh("houtwol", V, F, builders.material({"manor": "houtwol"}), root)


def stencil(root, L, words, u, v, size, ink, yaw=0.0):
    p = L(u, v, 0.003)
    return street.text(root, words, p, size, ink, "DejaVuSans-Bold.ttf", 0.0004, yaw)


def krat(root, p, w, h, d):
    """A museum's transport crate: plywood on battens, its number stencilled on, an arrow for which way is up; open at
    the front unless it's nailed shut, somebody standing in the wood wool."""
    r = random.Random(p.get("seed", 1))
    ply = builders.material({"ph": "plywood", "tint": p.get("tint", [0.62, 0.52, 0.4]), "scale": 1.1, "grime": 0.7, "streaks": 0.6, "silt": 0.8, "bevel": 0.0})
    lath = builders.material({"ph": "oak_wood_planks", "mono": 0.5, "tint": [0.62, 0.5, 0.36], "scale": 1.4, "grime": 0.6, "silt": 0.8, "bevel": 0.0})
    ink = builders.material({"color": [0.012, 0.012, 0.014], "rough": 0.7, "bevel": 0.0})
    open_ = p.get("open", True)
    y0, t = 0.09, 0.02
    for x in (-w * 0.36, 0.0, w * 0.36):                     # the bearers a pallet truck gets under
        kit.soft(root, "sleper", (x, 0.045, 0), (0.09, 0.09, d), lath, 0.006, 2)
    faces = {"back": (lambda u, v, q: (-u, v, -d / 2 - q), w), "left": (lambda u, v, q: (-w / 2 - q, v, u), d), "right": (lambda u, v, q: (w / 2 + q, v, -u), d)}
    if not open_:
        faces["front"] = (lambda u, v, q: (u, v, d / 2 + q), w)
    for name, (L, ln) in faces.items():
        planks(root, L, -ln / 2, ln / 2, y0, h, t, ply, r, 1.3)
        for u in (-ln / 2 + 0.05, ln / 2 - 0.05):
            manor.slab(L, u - 0.05, u + 0.05, y0, h, 0.0, 0.024, lath, "klamp", root)
        for v in (y0 + 0.05, h - 0.05):
            manor.slab(L, -ln / 2 + 0.1, ln / 2 - 0.1, v - 0.05, v + 0.05, 0.0, 0.024, lath, "klamp", root)
        yaw = {"back": 180, "left": -90, "right": 90, "front": 0}[name]
        s = min(0.13, ln / 9)
        stencil(root, L, p.get("no", "APM 01884"), 0.0, h * 0.62, s, ink, yaw)
        stencil(root, L, "BREEKBAAR", 0.0, h * 0.62 - s * 1.35, s * 0.8, ink, yaw)
        for q in (-0.1, 0.1):                                # this way up
            U = [(q - 0.05, 0.0), (q, 0.07), (q + 0.05, 0.0), (q + 0.017, 0.0), (q + 0.017, -0.09), (q - 0.017, -0.09), (q - 0.017, 0.0)]
            kit.mesh("pijl", [L(a, h * 0.62 + s * 1.6 + b, 0.003) for a, b in U], [(0, 6, 3, 2, 1), (6, 5, 4, 3)], ink, root)
    planks(root, lambda u, v, q: (u, y0 + 0.02 + q, v), -w / 2, w / 2, -d / 2, d / 2, t, ply, r, 1.3)
    if not open_:
        planks(root, lambda u, v, q: (u, h + 0.02 + q, v), -w / 2 - 0.02, w / 2 + 0.02, -d / 2 - 0.02, d / 2 + 0.02, t, ply, r, 1.3)
    else:
        for x in (-w / 2 + 0.02, w / 2 - 0.02):
            kit.soft(root, "stijl", (x, h / 2 + 0.045, d / 2 - 0.02), (0.05, h - 0.09, 0.05), lath, 0.004, 2)
        kit.soft(root, "drempel", (0, y0 + 0.14, d / 2), (w, 0.26, 0.022), ply, 0.003, 2)
        fill = p.get("wool", 0.3)
        wool(root, (-w / 2 + 0.03, y0 + 0.03, -d / 2 + 0.03), (w / 2 - 0.03, y0 + fill, d / 2 - 0.02), int(8200 * w * d * max(0.25, fill)), r, 0.12)
        core = builders.material({"color": [0.2, 0.14, 0.06], "rough": 0.9, "noise": 0.8, "bevel": 0.0})
        kit.soft(root, "wolkern", (0, y0 + (fill - 0.07) / 2, 0), (w - 0.05, fill - 0.07, d - 0.05), core, 0.03, 2)
        if p.get("lid") is not None:                         # its front, leant against the side
            a, x = math.radians(14), (w / 2 + 0.32) * (1 if p["lid"] > 0 else -1)
            s = 1 if x > 0 else -1
            L = lambda u, v, q: (x + s * (-v * math.sin(a) + q * math.cos(a)), v * math.cos(a) + q * math.sin(a), u + d * 0.2)
            planks(root, L, -w / 2, w / 2, 0.0, h - y0, t, ply, r, 1.3)
            for u in (-w / 2 + 0.06, w / 2 - 0.06):
                manor.slab(L, u - 0.05, u + 0.05, 0.0, h - y0, 0.0, 0.024, lath, "klamp", root)
    if p.get("holds"):
        hero_props.place(root, p["holds"], at=(p.get("off", [0, 0])[0], y0 + p.get("sit", 0.08), p.get("off", [0, 0])[1]), yaw=p.get("turn", 0), roll=p.get("roll", 0), pitch=p.get("pitch", 0), scale=p.get("scale", 1.0))


def beeldkar(root, p, w, h, d):
    """A platform trolley, padded, a statue strapped down on it (or lying where it slid)."""
    r = random.Random(p.get("seed", 2))
    ply = builders.material({"ph": "dark_wood", "mono": 0.6, "tint": [0.75, 0.6, 0.45], "scale": 0.8, "rough": 0.5, "silt": 0.9, "grime": 0.6, "bevel": 0.0})
    steel = builders.material({"color": [0.05, 0.075, 0.12], "rough": 0.42, "metal": 0.5, "noise": 0.5, "rust": 0.35, "grime": 0.6, "silt": 0.8, "bevel": 0.0})
    rubber = builders.material({"color": [0.02, 0.02, 0.02], "rough": 0.7, "bevel": 0.0})
    zinc = builders.material({"color": [0.32, 0.33, 0.34], "rough": 0.4, "metal": 0.9, "noise": 0.5, "rust": 0.3, "bevel": 0.0})
    felt = builders.material({"ph": "rough_linen", "mono": 1.0, "tint": [0.075, 0.085, 0.1], "rough": 0.95, "silt": 0.5, "bevel": 0.0})
    band = builders.material({"color": [0.46, 0.12, 0.012], "rough": 0.62, "noise": 0.4, "grime": 0.6, "bevel": 0.0})
    top = 0.26
    kit.soft(root, "blad", (0, top - 0.02, 0), (w, 0.036, d), ply, 0.006, 3)
    for z in (-d / 2 + 0.02, d / 2 - 0.02):
        kit.soft(root, "raam", (0, top - 0.06, z), (w, 0.05, 0.04), steel, 0.005, 2)
    for x in (-w / 2 + 0.02, w / 2 - 0.02):
        kit.soft(root, "raam", (x, top - 0.06, 0), (0.04, 0.05, d), steel, 0.005, 2)
    for x in (-w / 2 + 0.2, w / 2 - 0.2):
        for z in (-d / 2 + 0.14, d / 2 - 0.14):
            a = r.uniform(-0.6, 0.6) if x < 0 else 0.0
            ax = Vector((math.sin(a), 0, math.cos(a)))
            c = Vector((x, 0.085, z))
            for prof, m in ((((0.04, -0.019), (0.074, -0.021), (0.083, -0.014), (0.085, 0.0), (0.083, 0.014), (0.074, 0.021), (0.04, 0.019)), rubber), (((0.0, -0.026), (0.02, -0.026), (0.024, -0.012), (0.046, -0.012), (0.046, 0.012), (0.024, 0.012), (0.02, 0.026), (0.0, 0.026)), zinc)):
                n, e = 24, Vector((0, 1, 0)).cross(ax)
                V = [tuple(c + (e * math.cos(2 * math.pi * i / n) + Vector((0, 1, 0)) * math.sin(2 * math.pi * i / n)) * q + ax * t) for i in range(n) for q, t in prof]
                k = len(prof)
                manor.fab("wiel", V, [(i * k + j, i * k + j + 1, (i + 1) % n * k + j + 1, (i + 1) % n * k + j) for i in range(n) for j in range(k - 1)], m, root, 40)
            for s in (-1, 1):
                b = c + ax * 0.034 * s
                kit.mesh("vork", [tuple(b + Vector((-0.02, 0, 0))), tuple(b + Vector((0.02, 0, 0))), (b.x + 0.035, top - 0.08, b.z), (b.x - 0.035, top - 0.08, b.z)], [(0, 1, 2, 3)], zinc, root)
    manor.tube([(-w / 2 + 0.03, top - 0.04, -d / 2 + 0.06), (-w / 2 - 0.05, 0.92, -d / 2 + 0.06), (-w / 2 - 0.07, 0.98, -d / 2 + 0.12), (-w / 2 - 0.07, 0.98, d / 2 - 0.12), (-w / 2 - 0.05, 0.92, d / 2 - 0.06), (-w / 2 + 0.03, top - 0.04, d / 2 - 0.06)], 0.016, steel, 12, "duwbeugel").parent = root
    nx, nz = 60, 36                                          # the moving blanket, its edges over the sides
    V = []
    bw, bd = w * 0.9, d * 1.25
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = (i / nx - 0.5) * bw, (j / nz - 0.5) * bd
            over = max(0.0, abs(z) - d / 2)
            y = top + 0.012 + 0.012 * noise.noise((x * 5, z * 5, r.random() * 0 + 2.0)) + 0.01 * abs(noise.noise((x * 2.2, z * 14, 4.0)))
            V.append((x + 0.015 * noise.noise((z * 6, 1.0, x)), y - over * 0.92, math.copysign(min(abs(z), d / 2 + 0.012 + 0.03 * abs(noise.noise((x * 7, 8.0, 0.0)))), z)))
    c = nx + 1
    kit.mesh("deken", V, [(j * c + i, (j + 1) * c + i, (j + 1) * c + i + 1, j * c + i + 1) for j in range(nz) for i in range(nx)], felt, root, smooth=True)
    if p.get("holds"):
        hero_props.place(root, p["holds"], at=(p.get("off", [0, 0, 0])[0], top + 0.02 + p.get("off", [0, 0, 0])[1], p.get("off", [0, 0, 0])[2]), yaw=p.get("turn", 0), roll=p.get("roll", 0), pitch=p.get("pitch", 0), scale=p.get("scale", 1.0))
    for x, high, half in p.get("straps", []):                # ratchet straps: down one side, over, down the other ("straps": [along, how high, half as wide])
        path = [(x, top - 0.05, -d / 2 - 0.004), (x, top + high * 0.72, -half), (x, top + high, -half * 0.45), (x, top + high, half * 0.45), (x, top + high * 0.72, half), (x, top - 0.05, d / 2 + 0.004)]
        V = [(q[0] + s * 0.024, q[1], q[2]) for q in path for s in (-1, 1)]
        kit.mesh("spanband", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(path) - 1)], band, root)
        kit.soft(root, "ratel", (x, top + 0.12, d / 2 - (d / 2 - half) * 0.2), (0.06, 0.12, 0.035), zinc, 0.006, 2)


def loopplank(root, p, w, h, d):
    """Scaffold boards from the quay down to a boat, cleats nailed across them."""
    r = random.Random(p.get("seed", 4))
    b = Vector([p["to"][i] - p["pos"][i] for i in range(3)])
    a = -math.radians(p.get("yaw", 0))
    b = Vector((b.x * math.cos(a) + b.z * math.sin(a), b.y, b.z * math.cos(a) - b.x * math.sin(a)))
    flat = Vector((b.x, 0, b.z)).normalized()
    side, ln = Vector((-flat.z, 0, flat.x)), b.length
    along, up = b.normalized(), b.normalized().cross(side).normalized()
    up = up if up.y > 0 else -up
    m = builders.material({"ph": "wood_planks_grey", "mono": 0.5, "tint": [0.7, 0.6, 0.48], "scale": 1.0, "rough": 0.7, "silt": 0.8, "grime": 0.8, "bevel": 0.0})
    wide = p.get("wide", 0.84)
    n = round(wide / 0.21)
    for i in range(n):
        e, sag = r.uniform(-0.12, 0.12), r.uniform(0.02, 0.05)
        L = lambda u, v, q, sag=sag: tuple(along * u + side * v + up * (q - sag * 4 * (u / ln) * (1 - u / ln)))
        V, F, k = [], [], 12
        s0, s1 = wide * (i / n - 0.5) + 0.004, wide * ((i + 1) / n - 0.5) - 0.004
        for j in range(k + 1):
            u = -0.25 + e + (ln + 0.5) * j / k
            V += [L(u, s0, 0.0), L(u, s1, 0.0), L(u, s1, 0.045), L(u, s0, 0.045)]
        F = [(4 * j + c, 4 * j + (c + 1) % 4, 4 * j + 4 + (c + 1) % 4, 4 * j + 4 + c) for j in range(k) for c in range(4)] + [(3, 2, 1, 0), tuple(4 * k + q for q in range(4))]
        manor.fab("steigerdeel", V, F, m, root, 20)
    for j in range(int(ln / 0.42)):
        u = 0.25 + j * 0.42
        s = 0.035 * 4 * (u / ln) * (1 - u / ln)
        V = [tuple(along * (u + x) + side * z * wide * 0.46 + up * (y - s)) for x in (-0.02, 0.02) for z in (-1, 1) for y in (0.044, 0.07)]
        manor.fab("klos", V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)], m, root, 20)


def lakentouw(root, p, w, h, d):
    """Bedsheets twisted and knotted into a rope, out of a window and down the front: the pos is its foot, "high" where it's tied."""
    r = random.Random(p.get("seed", 6))
    high, foot, fat = p.get("high", 7.5), p.get("foot", 0.6), p.get("thick", 1.0)
    cloth = [builders.material({"ph": "rough_linen", "mono": 1.0, "tint": c, "rough": 0.9, "grime": 0.6, "streaks": 0.4, "silt": 0.5, "bevel": 0.0}) for c in ([0.5, 0.48, 0.44], [0.4, 0.4, 0.42])]
    y, k = high, 0
    ring = 44
    while y > foot + 0.2:
        ln = min(r.uniform(1.15, 1.5), y - foot)
        V, n = [], 34
        ph, sway = r.uniform(0, 6), r.uniform(-0.03, 0.03)
        for j in range(n + 1):
            t = j / n
            for i in range(ring):
                a = 2 * math.pi * i / ring
                knot = math.exp(-((t - 0.03) / 0.05) ** 2) + math.exp(-((t - 0.97) / 0.05) ** 2)
                q = 0.03 + 0.02 * math.sin(math.pi * t) + 0.052 * knot + 0.017 * math.sin(4 * a + 9 * t + ph) * (1 - 0.5 * knot) + 0.011 * math.sin(9 * a - 13 * t) + 0.012 * noise.noise((math.cos(a) * 2, y * 3 - t * 5, math.sin(a) * 2))
                q += 0.02 * knot * math.sin(3 * a + 5 + 6 * t)
                if y - ln <= foot + 0.2 and t > 0.5:         # the last one hangs open, torn across
                    q += 0.16 * (t - 0.5) ** 1.4 * (1 + 0.5 * math.sin(3 * a + ph) + 0.35 * math.sin(8 * a))
                q *= fat
                V.append((sway * math.sin(math.pi * t) + q * math.cos(a), y - ln * t - (0.09 * noise.noise((a * 1.7, 3.0, ph)) if t > 0.98 and y - ln <= foot + 0.2 else 0.0), 0.1 * fat + max(-0.095 * fat, q * math.sin(a))))
        manor.fab("laken", V, [(j * ring + i, j * ring + (i + 1) % ring, (j + 1) * ring + (i + 1) % ring, (j + 1) * ring + i) for j in range(n) for i in range(ring)], cloth[k % 2], root, 60)
        for s in (-1, 1):                                    # the corners left sticking out of each knot
            tip = [(s * 0.05, y - 0.02, 0.12), (s * r.uniform(0.12, 0.2), y - r.uniform(0.05, 0.22), 0.16), (s * 0.06, y - 0.09, 0.14)]
            kit.mesh("punt", tip, [(0, 1, 2)], cloth[k % 2], root)
        y, k = y - ln, k + 1


def muurreclame(root, p, w, h, d):
    """A blind end wall with an old advertisement on it, two windows somebody knocked through it, a creeper, a downpipe."""
    r = random.Random(p.get("seed", 4))
    ob = kit.mesh("muurreclame", [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, h, 0), (-w / 2, h, 0)], [(0, 1, 2, 3)], builders.material({"manor": "oudereclame", "image": p.get("image", "muur_koffie")}), root)
    lay = ob.data.uv_layers.active or ob.data.uv_layers.new(name="UVMap")
    lift = p.get("from", 0.16)                               # (the picture starts this far up the wall)
    for li, uv in zip(range(4), ((0.0, -lift / (1 - lift)), (1.0, -lift / (1 - lift)), (1.0, 1.0), (0.0, 1.0))):
        lay.data[li].uv = uv
    e = builders.empty_at("opzij", (0, 0, 0), 0)
    e.parent = root
    e.location = builders.g2b((-w / 2, 0, 0.02))
    white, glass = builders.material(gevel.PAINT), gevel.combino._glass("oud_glas", (0.5, 0.54, 0.52), 0.85)
    for u, v in p.get("windows", [(w * 0.16, h * 0.44), (w * 0.8, h * 0.66)]):
        box = builders.empty_at("raampje", (0, 0, 0), 0)
        box.parent, box.location = e, builders.g2b((0, 0, 0.1))
        gevel.window(box, u, u + 0.75, v, v + 1.15, r, white, glass, 0.2, None, 0.5, 2, (2, 1))
        gevel.sill(box, u, u + 0.75, v, builders.material(gevel.STONE), 0.05, 0.08)
    gevel.pipe(e, w - 0.2, h, r)
    if p.get("ivy", True):
        gevel.ivy(e, 0.05, w * 0.42, h * 0.5, 7, leaves=3600)


def taxilicht(root, p, w, h, d):
    """A taxi's roof light, still for hire."""
    shell = builders.emissive("taxi_licht", (1.0, 0.82, 0.45), 2.4)
    kit.lathe(root, "voet", [(0.05, -0.05), (0.05, 0.0)], builders.material({"color": [0.02, 0.02, 0.02], "rough": 0.4, "bevel": 0.0}), (0, 0, 0), 16)
    kit.bevel(builders.part(root, "bak", (0, h / 2, 0), (d, h, w), shell), 0.045, 4)
    ink = builders.material({"color": [0.01, 0.01, 0.01], "rough": 0.6, "bevel": 0.0})
    for s in (-1, 1):
        street.text(root, "TAXI", (s * (d / 2 + 0.002), h * 0.5, 0), 0.13, ink, "DejaVuSans-Bold.ttf", 0.0004, 90 * s)


kit.PROPS.update({"muurreclame": muurreclame, "taxilicht": taxilicht, "krat": krat, "beeldkar": beeldkar, "loopplank": loopplank, "lakentouw": lakentouw})
