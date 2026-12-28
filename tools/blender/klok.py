# damned_waters/tools/blender/klok.py
# Purpose: the great bell of the Munttoren, which came down with the frame it hung in and went through the paving:
# cast bronze with its motto and its founder round it (tools/art/munt.py), green from three hundred years of rain.
#   {"type": "klok", "pos": .., "yaw": .., "size": [1.6, 1.5, 1.6], "lean": 34, "sink": 0.3, "wide": 1.5, "beam": 2.3, "seed": 6}
#   {"type": "krater", "pos": .., "size": [4, 0.4, 4], "count": 13, "bricks": 120, "material": {...}}      the paving it threw up
# The bell leans toward +x ("lean", degrees; "sink": metres of it under the street; "wide": across its lip).
#
# ELI5: a giant's thimble dropped on a tiled floor. The tiles stand up round it like petals.
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import builders
import kit
import manor
import manor_mats
import square

ART = manor_mats.ART
# Its section for a lip one metre across (out from the middle, up from the lip): outside from the shoulder down, then inside up
OUT = [(0.262, 0.735), (0.281, 0.722), (0.288, 0.7), (0.292, 0.655), (0.297, 0.6), (0.304, 0.53), (0.313, 0.46), (0.327, 0.38), (0.348, 0.3), (0.377, 0.22), (0.413, 0.15), (0.452, 0.098), (0.484, 0.062), (0.499, 0.036), (0.5, 0.015), (0.49, 0.0)]
IN = [(0.47, 0.002), (0.442, 0.03), (0.415, 0.072), (0.378, 0.13), (0.344, 0.205), (0.318, 0.29), (0.298, 0.38), (0.284, 0.47), (0.274, 0.56), (0.262, 0.63), (0.22, 0.675), (0.12, 0.69), (0.0, 0.692)]
CROWN = [(0.0, 0.79), (0.13, 0.788), (0.2, 0.775), (0.245, 0.752), (0.262, 0.735)]


def brons(n, out, k):
    """Bell metal out of doors since 1668: brown-black, green where the rain runs and in every hollow of its casting,
    bright where the hammer struck and where it hit the street; its letters stand out of it (tools/art/munt.py)."""
    f = ART / "klok.png"
    if not f.exists():
        raise FileNotFoundError(f"{f}: paint it first (python3 tools/art/munt.py)")
    high = n.grey(n.image(f, n.uv(), False)) if k.get("cast", True) else 0.15
    col = n.mix((0.075, 0.042, 0.018), (0.032, 0.021, 0.012), n.ss(n.noise(3.0, 8.0), 0.35, 0.7))
    runs = n.ss(n.noise(8.0, 8.0, stretch=(1, 1, 0.1), rough=0.62), 0.46, 0.66)
    bloom = n.ss(n.noise(7.0, 12.0, rough=0.74), 0.46, 0.68)
    hollow = n.sub(1.0, n.ss(high, 0.16, 0.6)) if k.get("cast", True) else 0.6
    green = n.mul(n.math("MAXIMUM", runs, bloom), n.add(0.35, n.mul(hollow, 0.6)))
    col = n.mix(col, n.mix((0.05, 0.155, 0.115), (0.12, 0.25, 0.19), n.noise(14.0, 6.0)), n.mul(green, 0.85))
    worn = n.mul(n.ss(high, 0.5, 0.85), n.ss(n.noise(9.0, 6.0), 0.4, 0.62)) if k.get("cast", True) else 0.0
    rubbed = n.mul(n.edges(0.008), n.ss(n.noise(12.0, 5.0), 0.36, 0.56))
    bright = n.math("MAXIMUM", n.mul(worn, 0.7), rubbed)
    col = n.mix(col, (0.36, 0.2, 0.075), bright)
    mud = n.mul(n.ss(n.z, 0.5, 0.02), n.ss(n.noise(8.0, 9.0, rough=0.68), 0.32, 0.6))
    col = n.mix(col, (0.05, 0.04, 0.028), n.mul(mud, 0.85))
    nrm = n.bump(high, 1.0, 0.016) if k.get("cast", True) else None
    nrm = n.bump(n.add(n.noise(34.0, 6.0), n.mul(n.noise(140.0, 3.0), 0.35)), 0.22, 0.004, nrm)
    import hero_props
    nrm, wet = hero_props.beads(n, nrm, 0.16)
    rough = n.add(n.add(0.36, n.mul(green, 0.34)), n.mul(bright, -0.14))
    return n.shader(out, col, rough, nrm, n.sub(n.sub(0.92, n.mul(green, 0.8)), n.mul(mud, 0.7)), **{"Coat Weight": n.mul(wet, 0.35), "Coat Roughness": 0.12})


manor_mats.RECIPES["brons"] = brons
manor_mats.WEAR["brons"] = {"bevel": 0.0, "silt": 0.1, "grime": 0.2, "streaks": 0.2, "rust": 0.0}


def smooth(P, per=5):
    """A run of points with `per` more between each pair, on a curve through them all."""
    Q = [P[0], *P, P[-1]]
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = (np.array(q, float) for q in Q[i - 1:i + 3])
        out += [tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)) for t in (j / per for j in range(per))]
    return out + [tuple(P[-1])]


def round_it(root, name, P, W, m, seg=180, cast=False):
    """The profile P (for a bell a metre wide) turned W metres wide; `cast`: its u goes once round and its v down it."""
    vs = [(W * q * math.cos(math.tau * i / seg), W * y, W * q * math.sin(math.tau * i / seg)) for i in range(seg) for q, y in P]
    c = len(P)
    ob = manor.fab(name, vs, [(i * c + j, i * c + j + 1, ((i + 1) % seg) * c + j + 1, ((i + 1) % seg) * c + j) for i in range(seg) for j in range(c - 1)], m, root, 60)
    if cast:
        down = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(P, P[1:])])]
        down /= down[-1]
        uv = ob.data.uv_layers[0].data
        for poly in ob.data.polygons:
            i, j = divmod(poly.vertices[0], c)
            for li in poly.loop_indices:
                a, b = divmod(ob.data.loops[li].vertex_index, c)
                u = a / seg
                if a == 0 and i == seg - 1:
                    u = 1.0
                uv[li].uv = (1.0 - u, 1.0 - down[b])                  # (read from outside, left to right)
    return ob


def klok(root, p, w, h, d):
    r, W, lean = random.Random(p.get("seed", 6)), p.get("wide", 1.5), math.radians(p.get("lean", 34))
    cast, bare = builders.material({"manor": "brons"}), builders.material({"manor": "brons", "cast": False})
    iron = builders.material({"color": [0.05, 0.036, 0.026], "rough": 0.55, "metal": 0.6, "noise": 0.8, "grime": 0.8, "bevel": 0.0})
    oak = builders.material({"manor": "wood", "color": [0.075, 0.05, 0.032], "dull": 1.0})
    raw = builders.material({"color": [0.26, 0.17, 0.09], "rough": 0.85, "noise": 0.6, "grime": 0.3, "bevel": 0.0})
    e = builders.empty_at("klok", (0, 0, 0), 0)
    e.parent = root
    out = smooth(OUT)
    round_it(e, "klok_buiten", out, W, cast, cast=True)
    round_it(e, "klok_binnen", smooth([OUT[-1], *IN]), W, bare)
    round_it(e, "klok_kroon", smooth(CROWN), W, bare)
    top = 0.785 * W
    for i in range(6):                                                   # the six loops it hung by
        a = math.tau * i / 6 + 0.3
        c, s = math.cos(a), math.sin(a)
        arm = [(q * W * c, top + y * W, q * W * s) for q, y in ((0.165, -0.03), (0.17, 0.04), (0.155, 0.1), (0.11, 0.135), (0.06, 0.13), (0.035, 0.09), (0.03, -0.01))]
        manor.tube(smooth(arm, 4), 0.026 * W, bare, 12, "kroonbeugel").parent = e
    # the oak it hung from, still strapped to it, its far end torn out of the frame
    L, y = p.get("beam", 2.3), top + 0.24 * W
    near = 0.62
    beam = kit.soft(e, "luias", ((L / 2 - near), y, 0), (L, 0.27, 0.25), oak, 0.018, 3)
    beam.rotation_euler = (0, 0, 0.0)
    for x in (-0.2, 0.2):
        kit.soft(e, "beugel", (x, y, 0), (0.07, 0.3, 0.28), iron, 0.008, 2)
        for z in (-0.17, 0.17):
            manor.tube([(x, y + 0.17, z), (x, top - 0.02, z * 0.8)], 0.014, iron, 8, "trekstang").parent = e
            kit.lathe(e, "moer", [(0.03, 0.0), (0.03, 0.03), (0.0, 0.03)], iron, (x, y + 0.15, z), 6, smooth=False)
        kit.soft(e, "jukplaat", (x, y + 0.155, 0), (0.09, 0.02, 0.42), iron, 0.005, 2)
    for _ in range(70):                                                  # where it tore
        y0, z0 = y + r.uniform(-0.12, 0.12), r.uniform(-0.11, 0.11)
        far = r.uniform(0.05, 0.5) * (1 - abs(z0) * 3)
        a, b = Vector((L - near - 0.06, y0, z0)), Vector((L - near + far, y0 + r.gauss(0, 0.03), z0 + r.gauss(0, 0.02)))
        q = r.uniform(0.006, 0.02)
        manor.fab("splinter", [tuple(a + Vector((0, -q, -q))), tuple(a + Vector((0, q, -q))), tuple(a + Vector((0, 0, q))), tuple(b)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], raw if r.random() < 0.7 else oak, e)
    # the wheel it was rung with: half of it left, its rope still in the groove
    acc = [(-0.36, y + 0.62 * math.sin(a), 0.62 * math.cos(a)) for a in (math.radians(20 + 175 * t / 30) for t in range(31))]
    manor.tube(acc, 0.032, oak, 8, "klokkewiel").parent = e
    manor.tube([(q[0], q[1] + 0.036 * (q[1] - y) / 0.62, q[2] * 1.06) for q in acc[6:]] + [(-0.36, y - 0.9, -0.74), (-0.3, y - 1.4, -1.05)], 0.014, builders.material({"color": [0.3, 0.24, 0.15], "rough": 0.9, "noise": 0.6, "grime": 0.7, "bevel": 0.0}), 8, "luitouw").parent = e
    for a in (35, 90, 150):
        a = math.radians(a)
        manor.tube([(-0.36, y, 0), (-0.36, y + 0.6 * math.sin(a), 0.6 * math.cos(a))], 0.022, oak, 6, "spaak").parent = e
    # leaned over and let down until as much of it is under the street as "sink" says
    e.rotation_euler = (0, lean, 0)
    lip = min(-math.sin(lean) * W * q * s + math.cos(lean) * W * v for q, v in OUT for s in (-1, 1))
    e.location = (0, 0, -lip - p.get("sink", 0.3))
    # its clapper, hanging as it must: straight down, against the inside of the lip
    pin = Matrix.Rotation(lean, 3, "Y") @ Vector((0, 0, 0.66 * W)) + e.location
    ball = pin + Vector((0.06, 0, -0.66 * W))
    if ball.z > 0.0:
        manor.tube([(pin.x, pin.z, -pin.y), (ball.x, ball.z, -ball.y)], 0.028, iron, 10, "klepel").parent = root
        kit.lathe(root, "klepelbol", [(0.03, -0.16), (0.06, -0.1), (0.1, -0.02), (0.1, 0.05), (0.05, 0.11), (0.03, 0.2)], iron, (ball.x, ball.z, -ball.y), 24)


def krater(root, p, w, h, d):
    """Paving thrown up in a ring: slabs leaning out from the middle, bricks loose among them, the sand from under it all."""
    r = random.Random(p.get("seed", 4))
    brick = builders.material(p.get("material", {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}))
    earth = builders.material({"ph": "brown_mud_02", "tint": [0.36, 0.29, 0.21], "scale": 1.5, "wet": 0.9, "silt": 0.0})
    n = p.get("count", 13)
    a0, a1 = p.get("arc", (0, 360))
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * (i + r.uniform(0.2, 0.8)) / n)
        k = r.uniform(0.66, 0.95)
        sx, sz = r.uniform(0.5, 1.05), r.uniform(0.45, 0.95)
        ob = square.schots(root, r, sx, sz, brick, earth)
        tilt = math.radians(max(5.0, r.gauss(24, 11)) * (1.35 - k))
        ob.location = builders.g2b((k * w / 2 * math.cos(a), 0.03 + sx / 2 * math.sin(tilt) * r.uniform(0.5, 0.95), k * d / 2 * math.sin(a)))
        ob.rotation_euler = (math.radians(r.gauss(0, 7)), tilt, -a)          # (its inner edge up: it was pushed out)
    vs, seg = [], 64                                                     # the sand, heaped where the slabs were
    rows = ((0.18, -0.12), (0.4, 0.02), (0.58, 0.075), (0.78, 0.05), (1.02, -0.03))
    for i in range(seg):
        a = math.tau * i / seg
        for k, y in rows:
            j = 1 + 0.16 * math.sin(3 * a + 1.3) + 0.09 * math.sin(7 * a) + r.uniform(-0.05, 0.05)
            vs.append((k * j * w / 2 * math.cos(a), y + r.uniform(-0.02, 0.025), k * j * d / 2 * math.sin(a)))
    c = len(rows)
    manor.fab("zand", vs, [(i * c + j, i * c + j + 1, ((i + 1) % seg) * c + j + 1, ((i + 1) % seg) * c + j) for i in range(seg) for j in range(c - 1)], earth, root, 180)
    clink = builders.material({"ph": "medieval_red_brick", "tint": [0.32, 0.26, 0.24], "scale": 1.0, "wet": 0.9, "silt": 0.5, "bevel": 0.0})
    base = kit.soft(root, "klinker", (0, 0, 0), (0.2, 0.052, 0.098), clink, 0.006, 2)
    for t in range(p.get("bricks", 120)):
        a, k = r.uniform(0, math.tau), abs(r.gauss(0.8, 0.32))
        ob = base if t == 0 else base.copy()
        if t:
            bpy.context.scene.collection.objects.link(ob)
        ob.location, ob.rotation_euler = builders.g2b((k * w / 2 * math.cos(a), 0.03 + 0.05 * max(0.0, 1 - k), k * d / 2 * math.sin(a))), (r.gauss(0, 0.35), r.gauss(0, 0.35), r.uniform(0, 6.28))


kit.PROPS.update({"klok": klok, "krater": krater})
