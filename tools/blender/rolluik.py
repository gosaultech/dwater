# damned_waters/tools/blender/rolluik.py
# Purpose: a shop's steel roller shutter over a front made by gevel.pui ("shop": {"shutter": how far down 0..1}): curled slats in two
# guides under a drum box, dented where somebody has kicked or rammed it, a brush of rubber on the bottom bar. Words on it are the
# layout's own "spray" props, FACE out from the wall.
#   {"type": "snoer_af", "path": [[x, y, z], ...]}      a string of fairy lights that came down across the street, its lamps still on
#
# ELI5: the shop with its eyelid down.
import math
import random

from mathutils import noise

import builders
import kit
import manor

FACE = 0.1                               # m: how far out its slats stand from the brick


# bare steel gone to rust, galvanised, and three that somebody painted once: no two shops alike
COATS = [([0.2, 0.21, 0.215], [0.12, 0.125, 0.13], 0.75), ([0.27, 0.285, 0.3], [0.17, 0.18, 0.19], 0.5), ([0.03, 0.062, 0.05], [0.02, 0.04, 0.034], 0.3), ([0.035, 0.047, 0.075], [0.022, 0.03, 0.05], 0.3), ([0.3, 0.285, 0.25], [0.19, 0.18, 0.155], 0.3)]


def hang(root, u0, u1, top, down, r):
    seed = r.random() * 60
    coat, coat2, metal = COATS[int(seed) % len(COATS)]
    steel = builders.material({"color": coat, "color2": coat2, "rough": 0.42, "metal": metal, "noise": 0.7, "grime": 0.9, "streaks": 1.0, "silt": 0.8, "bevel": 0.0})
    dark = builders.material({"color": [0.03, 0.03, 0.032], "rough": 0.5, "metal": 0.4, "noise": 0.4, "bevel": 0.0})
    a, b, foot = u0 + 0.02, u1 - 0.02, max(0.03, top - 0.12 - (top - 0.15) * min(1.0, down))
    kit.soft(root, "rolkast", ((a + b) / 2, top - 0.03, FACE - 0.02), (b - a + 0.1, 0.26, 0.2), steel, 0.02, 3)
    for u in (a, b):
        kit.soft(root, "geleider", (u, (foot + top) / 2 if down > 0.95 else top / 2, FACE - 0.03), (0.07, top - 0.05, 0.07), dark, 0.006, 2)
    slat, cols = 0.077, 46
    n = max(1, int((top - 0.14 - foot) / slat))
    curl = [(0.0, -0.012), (0.12, -0.004), (0.3, 0.005), (0.5, 0.008), (0.7, 0.005), (0.88, -0.004), (0.97, -0.013)]
    dents = [(r.uniform(a + 0.4, b - 0.4), foot + r.uniform(0.2, 1.3), r.uniform(0.18, 0.5), r.uniform(0.02, 0.07)) for _ in range(r.randint(1, 4))]
    V = []
    for j in range(n):
        for t, o in curl:
            y = foot + 0.05 + (j + t) * slat
            for i in range(cols + 1):
                u = a + (b - a) * i / cols
                q = sum(-k * math.exp(-((u - du) ** 2 + (y - dv) ** 2) / (s * s)) for du, dv, s, k in dents)
                V.append((u, y + 0.004 * noise.noise((u * 0.8, j * 0.3, seed)), FACE + o + q + 0.004 * noise.noise((u * 1.3, y * 1.7, seed + 5))))
    c, k = cols + 1, len(curl)
    kit.mesh("lamellen", V, [(p * c + i, p * c + i + 1, (p + 1) * c + i + 1, (p + 1) * c + i) for p in range(n * k - 1) for i in range(cols)], steel, root, smooth=True)
    kit.soft(root, "onderlijst", ((a + b) / 2, foot + 0.02, FACE - 0.005), (b - a - 0.06, 0.07, 0.035), dark, 0.006, 2)
    for u in (a + 0.5, b - 0.5):                             # its two locks
        kit.soft(root, "slot", (u, foot + 0.06, FACE + 0.022), (0.09, 0.05, 0.02), steel, 0.005, 2)


def snoer_af(root, p, w, h, d):
    """Fairy lights hanging from one end, then down over the street as they fell; one in seven is out."""
    r = random.Random(p.get("seed", 1))
    wire = builders.material({"color": [0.012, 0.012, 0.012], "rough": 0.6, "bevel": 0.0})
    on, off = builders.emissive("snoer_warm", (1.0, 0.66, 0.32), p.get("strength", 12.0)), builders.material({"color": [0.2, 0.19, 0.17], "rough": 0.15, "bevel": 0.0})
    for side in (0.0, 0.32):                                 # two strands, a net's worth
        P = p["path"]
        pts = []
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            m = max(4, int(math.dist(p1, p2) / 0.09))
            for q in range(m):
                t = q / m
                v = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3) for a, b, c, e in zip(p0, p1, p2, p3)]
                low = v[1] < 0.12
                pts.append((v[0] + side + (0.05 * math.sin(len(pts) * 0.5 + side * 9) if low else 0), max(v[1], 0.03), v[2] + (side * 0.7 + 0.06 * math.cos(len(pts) * 0.37) if low else 0)))
        manor.tube(pts, 0.0045, wire, 5, "snoer").parent = root
        for x, y, z in pts[2::3]:
            kit.lathe(root, "lampje", [(0.0, -0.034), (0.011, -0.03), (0.0155, -0.018), (0.011, -0.004), (0.006, 0.0)], off if r.random() < 0.15 else on, (x, y + 0.02, z), 10).visible_shadow = False


kit.PROPS.update({"snoer_af": snoer_af})
