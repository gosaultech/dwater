# damned_waters/tools/blender/centraal.py
# Purpose: Centraal Station (Cuypers, 1889) at the standard of the finished streets: its front in old brick and sandstone with real arches,
# reveals and iron windows, its two towers (the clock on the west one, the wind dial on the east), and what the flood threw against it: a
# wave of a thousand bicycles.
#   {"type": "stationsgevel", "pos", "size": [110, 18, 40], "arch_open": true, "clock": [0, 30], "lit": 0.12}      along local x, facing +z
#   {"type": "fietsgolf", "pos", "yaw", "size": [w, high, d], "count": 260, "seed", "gap": [x0, x1], "lean": 0.5}  a heap along local x, its
#      crest toward -z; "gap": where somebody cut a way through it
#
# ELI5: the city's front door, and everything that was parked outside it swept up against it like leaves against a gate.
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import builders
import gevel
import kit
import manor
import street
from street import Acc, M, lbox, text

STEEN = {"manor": "hardsteen", "color": [0.46, 0.41, 0.31]}
BAKSTEEN = {"manor": "gevelsteen", "ph": "red_bricks_04", "tint": [0.56, 0.4, 0.34]}
LEI = {"color": [0.03, 0.032, 0.036], "rough": 0.42, "noise": 0.5, "noise_scale": 9.0, "grime": 0.8, "bevel": 0.0}
IJZER = {"color": [0.03, 0.036, 0.034], "rough": 0.45, "metal": 0.5, "noise": 0.4, "rust": 0.25, "grime": 0.5, "bevel": 0.0}
GOUD = {"color": [0.5, 0.32, 0.09], "color2": [0.3, 0.18, 0.05], "rough": 0.32, "metal": 1.0, "noise": 0.5, "grime": 0.5, "bevel": 0.0}


# ── The wall and its arches ──────────────────────────────────────────────────────
def marks(ob, seed, top, holes=(), foot=0.0):
    """Where time has been on the brick: soot under the cornice, rain off the sills, damp at the foot, salt."""
    n = len(ob.data.vertices)
    P = np.empty(n * 3, np.float32)
    ob.data.vertices.foreach_get("co", P)
    u, v = P.reshape(-1, 3)[:, 0], P.reshape(-1, 3)[:, 2]
    nz = lambda a, b, c: np.array([noise.noise((x * a + seed, y * b, c)) for x, y in zip(u, v)], np.float32)
    wob, salt = nz(0.35, 0.16, 1.0), nz(0.3, 0.22, 5.0)
    K = np.zeros((n, 4), np.float32)
    K[:, 0] = np.clip(0.36 + 0.9 * wob, 0, 0.8)
    K[:, 0] = np.maximum(K[:, 0], np.clip(1 - (top - v) / (2.4 + 1.8 * wob), 0, 1))
    for a, b, c in holes:                                   # (the two ends of a sill, where the rain runs off it)
        fall = np.where(v < c, np.exp(-np.clip(c - v, 0, None) / 1.7), 0)
        K[:, 0] = np.maximum(K[:, 0], fall * np.clip(np.exp(-((u - a) / 0.16) ** 2) + np.exp(-((u - b) / 0.16) ** 2) + 0.4 * ((u > a) & (u < b)), 0, 1))
    K[:, 1] = np.clip(1 - (v - foot - 0.7 + 0.8 * wob) / 1.2, 0, 1) * 0.8
    r = random.Random(seed)
    for _ in range(int(max(2, (u.max() - u.min()) * (v.max() - v.min()) / 60))):
        a, c, w, h = r.uniform(u.min(), u.max()), r.uniform(1, top), r.uniform(0.3, 1.3), r.uniform(0.3, 1.2)
        K[(np.abs(u - a) < w / 2) & (np.abs(v - c) < h / 2), 2] = 1.0
    K[:, 3] = np.clip(salt * 2.0 - 0.25, 0, 1)
    at = ob.data.color_attributes.new("marks", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", K.ravel())


def muur(root, u0, u1, v0, v1, z, holes, seed, step=0.16, deep=0.5, name="station_muur"):
    """Brick from (u0, v0) to (u1, v1), its face at z, cut round its openings; holes: (a, b, sill, top, arched). An arched one ends in a half circle."""
    square = [(a, b, c, d) for a, b, c, d, _ in holes]
    us, vs = gevel.lines(u0, u1, step, [q for h in square for q in h[:2]]), gevel.lines(v0, v1, step, [q for h in square for q in h[2:]] + [h[3] - (h[1] - h[0]) / 2 for h in holes if h[4]])
    out = lambda u, v: z + 0.03 * noise.noise((u * 0.2 + seed, v * 0.17, 3.0)) + 0.006 * noise.noise((u * 1.2 + seed, v, 8.0))
    nu = len(us)
    P = [(u, v, out(u, v)) for v in vs for u in us]
    F = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(len(vs) - 1) for i in range(nu - 1)
         if not any(a < (us[i] + us[i + 1]) / 2 < b and c < (vs[j] + vs[j + 1]) / 2 < d for a, b, c, d in square)]
    for a, b, c, d, arched in holes:
        r, cx = (b - a) / 2, (a + b) / 2
        ys = d - r if arched else d
        n = max(10, int(r * 14))
        arc = [(cx - r * math.cos(math.pi * i / n), ys + r * math.sin(math.pi * i / n)) for i in range(n + 1)] if arched else [(a, d), (b, d)]
        if arched:                                          # the brick between the arc and its square
            m = max(2, int(r / 0.3))
            k = len(P)
            for x, y in arc:
                t = (max(-1, min(1, 1.42 * (x - cx) / r)) * r + cx, d) if y - ys > r * 0.705 else ((a if x < cx else b), ys + (y - ys) / 0.705 * r)
                P += [(x + (t[0] - x) * q / m, y + (t[1] - y) * q / m, out(x + (t[0] - x) * q / m, y + (t[1] - y) * q / m)) for q in range(m + 1)]
            F += [(k + i * (m + 1) + q, k + i * (m + 1) + q + 1, k + (i + 1) * (m + 1) + q + 1, k + (i + 1) * (m + 1) + q) for i in range(n) for q in range(m)]
        ring = [(a, c)] + ([] if not arched else []) + arc + [(b, c)]
        k = len(P)
        for x, y in ring:
            P += [(x, y, out(x, y)), (x, y, z - deep)]
        F += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(len(ring) - 1)]
    ob = kit.mesh(name, P, F, M(BAKSTEEN), root, smooth=True)
    ob.data.set_sharp_from_angle(angle=math.radians(35))
    marks(ob, seed, v1, [(a, b, c) for a, b, c, d in square if c > 0.3], v0)
    return ob


def boog(stone, brick, a, b, ys, z, t, every=2, proud=0.07):
    """The ring over an arch, block by block: sandstone and brick by turns, a tall keystone."""
    r, cx = (b - a) / 2, (a + b) / 2
    n = max(9, int(math.pi * (r + t / 2) / 0.42) | 1)
    for i in range(n):
        key = i == n // 2
        g = 0.006 / r
        a0, a1 = math.pi * i / n + g, math.pi * (i + 1) / n - g
        acc, o = (stone, proud) if i % every == 0 or key else (brick, proud * 0.55)
        R, Z = r + t * (1.35 if key else 1.0), z + o * (1.7 if key else 1.0)
        q = [(cx - R0 * math.cos(s), ys + R0 * math.sin(s)) for R0, s in ((r - 0.01, a0), (r - 0.01, a1), (R, a1), (R, a0))]
        k = len(acc.v)
        acc.v += [(x, y, w) for w in (Z, z - 0.3) for x, y in q]
        acc.f += [(k, k + 1, k + 2, k + 3)] + [(k + 4 + j, k + 4 + (j + 1) % 4, k + (j + 1) % 4, k + j) for j in range(4)]


def jambs(stone, a, b, y0, y1, z, wide, proud=0.07):
    """The blocks up the sides of an opening, long and short."""
    n = max(2, round((y1 - y0) / 0.46))
    for i in range(n):
        w, g, h = wide * (1.0 if i % 2 else 0.62), 0.006, (y1 - y0) / n
        for x0, x1 in ((a - w, a + 0.01), (b - 0.01, b + w)):
            stone.box((x0, y0 + h * i + g, z - 0.3), (x1, y0 + h * (i + 1) - g, z + proud * (1.0 if i % 2 else 0.8)))


def raam(root, a, b, c, d, z, r, lit=None, bars=3, rows=0.95, arched=True, broken=0.1, back=1.3):
    """An iron window in its reveal: frame, bars, a fan in the arch, every pane at its own angle; behind it a room or the dark."""
    R, cx = (b - a) / 2, (a + b) / 2
    ys = d - R if arched else d
    iron, G = Acc(), []
    top = lambda x: ys + (math.sqrt(max(0.0, R * R - (x - cx) ** 2)) if arched else 0.0)
    n = max(12, int(R * 12))
    if arched:
        pts = [(cx - R * math.cos(math.pi * i / n), ys + R * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for p, q in zip(pts, pts[1:]):
            iron.rod((*p, z), (*q, z), 0.055, 0.055, 6)
        half = [(cx + (x - cx) * 0.5, ys + (y - ys) * 0.5) for x, y in pts]
        for p, q in zip(half, half[1:]):
            iron.rod((*p, z), (*q, z), 0.028, 0.028, 5)
    for x in (a + 0.03, b - 0.03):
        iron.box((x - 0.05, c, z - 0.05), (x + 0.05, ys, z + 0.05))
    iron.box((a, c, z - 0.05), (b, c + 0.1, z + 0.06))
    iron.box((a, ys - 0.06, z - 0.05), (b, ys + 0.06, z + 0.07))
    xs = [a + (b - a) * i / bars for i in range(bars + 1)]
    for x in xs[1:-1]:
        iron.box((x - 0.025, c, z - 0.03), (x + 0.025, top(x) - 0.02, z + 0.04))
    k = max(1, round((ys - c) / rows))
    vs = [c + (ys - c) * i / k for i in range(k + 1)]
    for y in vs[1:-1]:
        iron.box((a, y - 0.018, z - 0.025), (b, y + 0.018, z + 0.03))
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(vs, vs[1:]):
            if r.random() > broken:
                G.append(gevel.pane([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], r))
        if arched:
            m = 5
            G += [[(x0 + (x1 - x0) * i / m, ys, z), (x0 + (x1 - x0) * (i + 1) / m, ys, z), (x0 + (x1 - x0) * (i + 1) / m, top(x0 + (x1 - x0) * (i + 1) / m), z), (x0 + (x1 - x0) * i / m, top(x0 + (x1 - x0) * i / m), z)] for i in range(m)]
    iron.build("station_raam", M(IJZER), root, smooth=False)
    if G:
        kit.mesh("station_ruit", [q for g in G for q in g], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(len(G))], M("glass"), root)
    if lit:
        street.room_card(root, a - 0.3, b + 0.3, c - 0.2, d + 0.2, z - 1.6, lit[0], lit[1], r, shell=z - 0.12)
    else:
        lbox(root, "station_donker", (a - 0.4, c - 0.3, z - back - 0.1), (b + 0.4, d + 0.3, z - back), M({"color": [0.012, 0.011, 0.012], "rough": 0.9}))


LIJST = [(-0.3, 0.0), (0.1, 0.0), (0.12, 0.08), (0.18, 0.12), (0.18, 0.3), (0.26, 0.36), (0.3, 0.46), (0.3, 0.54), (-0.3, 0.6)]       # a string course: (out, up)
KROON = [(-0.3, 0.0), (0.08, 0.0), (0.08, 0.18), (0.16, 0.24), (0.16, 0.62), (0.3, 0.7), (0.42, 0.78), (0.62, 0.84), (0.62, 1.02), (0.7, 1.08), (0.74, 1.2), (0.2, 1.3), (-0.3, 1.32)]


def band(root, u0, u1, v, z, prof=LIJST, k=1.0, m=STEEN, name="station_lijst"):
    manor.run(lambda u, y, w: (u, y, z + w), u0, u1, v, [(w * k, dv * k) for w, dv in prof], M(m), name, root)


def teeth(acc, u0, u1, v, z, step=0.62, w=0.26, h=0.42, out=0.4):
    for i in range(int((u1 - u0) / step)):
        u = u0 + step * (i + 0.5)
        acc.box((u - w / 2, v - h, z), (u + w / 2, v, z + out))
        acc.box((u - w / 2 + 0.03, v - h - 0.14, z), (u + w / 2 - 0.03, v - h, z + out * 0.55))


def leien(root, u0, u1, y0, y1, z0, z1, seed, inset=0.0):
    """A slope of slates, each course overlapping the next, a few gone."""
    r, L = random.Random(seed), math.hypot(y1 - y0, z1 - z0)
    n, acc = int(L / 0.34), Acc()
    for j in range(n):
        t0, t1 = j / n, (j + 1.12) / n
        a, b = u0 + inset * t0, u1 - inset * t0
        w = 0.62
        for i in range(int((b - a) / w)):
            if r.random() < 0.025:
                continue
            x, lift = a + i * w + (w / 2 if j % 2 else 0), r.uniform(0.012, 0.035)
            x1 = min(b, x + w - 0.012)
            acc.quad((x, y0 + (y1 - y0) * t0, z0 + (z1 - z0) * t0 + lift + 0.02), (x1, y0 + (y1 - y0) * t0, z0 + (z1 - z0) * t0 + lift + 0.02),
                     (x1, y0 + (y1 - y0) * t1, z0 + (z1 - z0) * t1), (x, y0 + (y1 - y0) * t1, z0 + (z1 - z0) * t1))
    acc.build("station_leien", M(LEI), root, smooth=False)
    kit.mesh("station_dak", [(u0, y0, z0 - 0.05), (u1, y0, z0 - 0.05), (u1 - inset, y1, z1 - 0.05), (u0 + inset, y1, z1 - 0.05)], [(0, 1, 2, 3)], M(LEI), root)


def schild(root, u, v, z, s, field, charge, crown=True):
    """A coat of arms cut in stone and painted once: a shield, its charge, a mural crown."""
    pts = [(-0.5, 0.55), (0.5, 0.55), (0.5, 0.0), (0.36, -0.34), (0.0, -0.62), (-0.36, -0.34), (-0.5, 0.0)]
    for k, dz, m in ((1.16, 0.0, STEEN), (1.0, 0.06 * s, field)):
        V = [(u + x * k * s, v + y * k * s, z + dz + d) for d in (0.0, 0.07 * s) for x, y in pts]
        n = len(pts)
        manor.fab("station_schild", V, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M(m), root, 25)
    acc = Acc()
    f = z + 0.13 * s
    if charge == "XXX":                                      # Amsterdam: three crosses down a black pale
        lbox(root, "station_paal", (u - 0.19 * s, v - 0.54 * s, f), (u + 0.19 * s, v + 0.55 * s, f + 0.02 * s), M({"color": [0.012, 0.012, 0.012], "rough": 0.5, "grime": 0.6}))
        for i in range(3):
            y = v + (0.34 - 0.34 * i) * s
            for q in (-1, 1):
                acc.rod((u - 0.12 * s, y - q * 0.12 * s, f + 0.03 * s), (u + 0.12 * s, y + q * 0.12 * s, f + 0.03 * s), 0.035 * s, 0.035 * s, 4)
    elif charge == "band":
        acc.box((u - 0.5 * s, v - 0.08 * s, f), (u + 0.5 * s, v + 0.14 * s, f + 0.03 * s))
    elif charge == "cross":
        acc.box((u - 0.08 * s, v - 0.5 * s, f), (u + 0.08 * s, v + 0.55 * s, f + 0.03 * s))
        acc.box((u - 0.5 * s, v + 0.0 * s, f), (u + 0.5 * s, v + 0.16 * s, f + 0.03 * s))
    else:
        for i in range(3):
            acc.box((u + (i - 1) * 0.3 * s - 0.07 * s, v - 0.36 * s, f), (u + (i - 1) * 0.3 * s + 0.07 * s, v + 0.55 * s, f + 0.03 * s))
    acc.build("station_merk", M({"color": [0.52, 0.48, 0.38], "rough": 0.55, "grime": 0.7}), root, smooth=False)
    if crown:
        c = Acc()
        c.box((u - 0.46 * s, v + 0.66 * s, z), (u + 0.46 * s, v + 0.8 * s, z + 0.2 * s))
        for i in range(5):
            c.box((u + (-0.46 + 0.2 * i) * s, v + 0.8 * s, z), (u + (-0.34 + 0.2 * i) * s, v + 1.0 * s, z + 0.2 * s))
        c.build("station_kroon", M(GOUD), root, smooth=False)


def dial(root, u, v, z, R, hands=None):
    """The clock ("hands": [hour, minute]), lit from behind through its milk glass, or else the wind dial."""
    lit = builders.emissive("station_klok", (1.0, 0.85, 0.6), 2.4) if hands else M({"color": [0.02, 0.035, 0.075], "rough": 0.35, "noise": 0.3, "grime": 0.8})
    n = 64
    at = lambda q, r, w: (u + r * math.sin(q), v + r * math.cos(q), z + w)
    kit.mesh("station_plaat", [at(2 * math.pi * i / n, R, 0.05) for i in range(n)], [tuple(range(n))[::-1]], lit, root)
    ring, mk = Acc(), Acc()
    for i in range(n):
        ring.rod(at(2 * math.pi * i / n, R, 0.06), at(2 * math.pi * (i + 1) / n, R, 0.06), 0.11, 0.11, 6)
        mk.rod(at(2 * math.pi * i / n, R * 0.66, 0.07), at(2 * math.pi * (i + 1) / n, R * 0.66, 0.07), 0.018, 0.018, 4)
    ring.build("station_rand", M(GOUD), root)
    black = M({"color": [0.01, 0.01, 0.012], "rough": 0.4} if hands else GOUD)
    for i in range(60 if hands else 32):
        q = 2 * math.pi * i / (60 if hands else 32)
        big = i % (5 if hands else 4) == 0
        mk.rod(at(q, R * (0.7 if big else 0.87), 0.08), at(q, R * 0.94, 0.08), 0.055 if big else 0.018, 0.085 if big else 0.018, 4)
    if hands:
        hr, mn = hands
        qm = 2 * math.pi * mn / 60
        qh = 2 * math.pi * ((hr % 12) + mn / 60) / 12
        mk.rod(at(qm + math.pi, R * 0.2, 0.16), at(qm, R * 0.88, 0.16), 0.09, 0.03, 4)
        mk.rod(at(qh + math.pi, R * 0.16, 0.13), at(qh, R * 0.58, 0.13), 0.13, 0.05, 4)
    else:
        mk.rod(at(2.2 + math.pi, R * 0.6, 0.16), at(2.2, R * 0.85, 0.16), 0.03, 0.1, 4)
        for i, w in enumerate(("N", "O", "Z", "W")):
            q = math.pi / 2 * i
            text(root, w, at(q, R * 0.5, 0.1), 0.6, M(GOUD), font="DejaVuSerif-Bold.ttf", depth=0.02)
    mk.build("station_wijzers", black, root, smooth=False)


def toren(root, tx, r, th, hands, seed, front=2.0):
    """One of the two towers: 6 m square, quoins, tall blind arches, its dial, a gallery on corbels, a steep slate spire with a lantern."""
    w = 3.0
    holes = [(tx - 1.6, tx - 0.3, 2.2, 6.4, True), (tx + 0.3, tx + 1.6, 2.2, 6.4, True), (tx - 0.8, tx + 0.8, 11.4, 16.0, True), (tx - 1.9, tx - 0.3, 19.0, 24.0, True), (tx + 0.3, tx + 1.9, 19.0, 24.0, True)]
    muur(root, tx - w, tx + w, 0.0, th, front, holes, seed, 0.17, 0.55, "station_toren")
    for s in (-1, 1):                                        # (its sides)
        q = kit.mesh("station_toren", [(tx + s * w, y, z) for y in (0.0, th) for z in (front, front - 6.0)], [(0, 1, 3, 2)], M(BAKSTEEN), root)
        marks(q, seed + 3, th)
    st, br = Acc(), Acc()
    for a, b, c, d, _ in holes:
        ys = d - (b - a) / 2
        boog(st, br, a, b, ys, front, 0.3)
        band(root, a - 0.18, b + 0.18, c - 0.22, front, [(-0.3, 0.0), (0.1, 0.02), (0.14, 0.18), (-0.3, 0.24)])
        raam(root, a, b, c, d, front - 0.4, r, bars=2)
    n = int(th / 0.55)
    for i in range(n):
        for s in (-1, 1):
            k = 0.62 if i % 2 else 0.4
            x0, x1 = sorted((tx + s * (w + 0.05), tx + s * (w - k)))
            st.box((x0, i * 0.55 + 0.006, front - 0.6), (x1, (i + 1) * 0.55 - 0.006, front + 0.06))
    for y in (9.0, 17.2, 25.4, 33.0):
        band(root, tx - w - 0.08, tx + w + 0.08, y, front)
    for y in np.arange(27.2, 32.4, 1.1):                      # (bands of pale stone through the brick, round the dial)
        for x0, x1 in ((tx - 2.6, tx - 2.35), (tx + 2.35, tx + 2.6)):
            st.box((x0, y, front - 0.2), (x1, y + 0.3, front + 0.04))
    dial(root, tx, 29.6, front + 0.05, 2.05, hands)
    teeth(st, tx - w - 0.1, tx + w + 0.1, th + 0.1, front, 0.6, 0.26, 0.6, 0.5)
    band(root, tx - w - 0.5, tx + w + 0.5, th, front + 0.1, KROON)
    for i in range(9):                                       # the gallery's balusters
        x = tx - w - 0.2 + (2 * w + 0.4) * i / 8
        st.box((x - 0.09, th + 1.3, front + 0.3), (x + 0.09, th + 2.2, front + 0.48))
    st.box((tx - w - 0.35, th + 2.2, front + 0.22), (tx + w + 0.35, th + 2.42, front + 0.56))
    st.build("station_blokken", M(STEEN), root, smooth=False)
    if br.f:
        ob = br.build("station_strek", M(BAKSTEEN), root, smooth=False)
        marks(ob, seed + 9, th)
    cz = front - 3.0
    prof = [(3.3, 1.2), (2.7, 2.6), (1.7, 6.4), (1.5, 6.6)]
    P = [(tx + sx * k, th + y, cz + sz * k) for k, y in prof for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    kit.mesh("station_spits", P, [(4 * j + i, 4 * j + (i + 1) % 4, 4 * j + 4 + (i + 1) % 4, 4 * j + 4 + i) for j in range(3) for i in range(4)], M(LEI), root)
    leien(root, tx - 2.7, tx + 2.7, th + 2.6, th + 6.4, cz + 2.7, cz + 1.7, seed, 1.0)
    for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
        kit.lathe(root, "station_lantaarn", [(0.16, 0.0), (0.16, 2.0)], M(STEEN), (tx + sx * 1.2, th + 6.6, cz + sz * 1.2), 8)
        kit.lathe(root, "station_pinakel", [(0.42, 0.0), (0.42, 1.6), (0.52, 1.7), (0.3, 2.0), (0.0, 4.0)], M(STEEN), (tx + sx * 3.2, th + 1.3, cz + sz * 3.2), 8, smooth=False)
    kit.lathe(root, "station_spits", [(2.3, 0.0), (1.5, 0.7), (0.35, 4.6), (0.06, 6.4), (0.0, 6.5)], M(LEI), (tx, th + 8.6, cz), 8, smooth=False)
    kit.lathe(root, "station_windvaan", [(0.04, 0.0), (0.04, 0.8), (0.26, 1.0), (0.26, 1.2), (0.03, 1.45), (0.03, 3.0)], M(GOUD), (tx, th + 15.0, cz), 12)


def stationsgevel(root, p, w, h, d):
    r = random.Random(p.get("seed", 9))
    rooms, share = p.get("rooms", ["warm_restaurant_night", "unfinished_office_night", "small_empty_room_2"]), p.get("lit", 0.12)
    mid = w / 2
    m0, m1 = mid - 14.0, mid + 14.0
    st, br = Acc(), Acc()
    lamp = lambda k=1.0: (r.choice(rooms), r.uniform(0.3, 0.6)) if r.random() < share * k else None
    # ── the wings: a tall arch below, a pair above, brick piers between ──
    bay = 4.2
    for side, (u0, u1) in enumerate(((0.0, m0), (m1, w))):
        n = round((u1 - u0) / bay)
        b, holes = (u1 - u0) / n, []
        for i in range(n):
            u = u0 + b * (i + 0.5)
            if abs(u - mid) < 20.2:                          # (behind a tower)
                continue
            holes += [(u - 1.15, u + 1.15, 1.7, 6.0, True), (u - 1.28, u - 0.16, 8.3, 12.6, True), (u + 0.16, u + 1.28, 8.3, 12.6, True)]
        muur(root, u0, u1, 0.0, h, 0.0, holes, 5 + side)
        for a, c, y0, y1, _ in holes:
            big = c - a > 2
            ys = y1 - (c - a) / 2
            boog(st, br, a, c, ys, 0.0, 0.42 if big else 0.27)
            jambs(st, a, c, y0, ys, 0.0, 0.34 if big else 0.15)
            if big:
                band(root, a - 0.45, c + 0.45, y0 - 0.26, 0.0, [(-0.3, 0.0), (0.14, 0.02), (0.2, 0.2), (-0.3, 0.27)])
            raam(root, a, c, y0, y1, -0.38, r, lamp(), bars=3 if big else 2)
        for i in range(n + 1):
            u = u0 + b * i
            if abs(u - mid) > 20.0:
                br.box((u - 0.42, 1.3, -0.1), (u + 0.42, h - 2.2, 0.26))
                for y in np.arange(1.4, h - 2.6, 1.7):
                    st.box((u - 0.44, y, -0.1), (u + 0.44, y + 0.34, 0.285))
                st.box((u - 0.5, h - 2.4, -0.1), (u + 0.5, h - 1.9, 0.36))
                schild(root, u, h - 1.35, 0.1, 0.6, {"color": [[0.2, 0.02, 0.015], [0.03, 0.05, 0.12], [0.25, 0.17, 0.03]][i % 3], "rough": 0.5, "grime": 0.9, "noise": 0.4}, ("band", "cross", "pales")[i % 3], False)
        for y0, y1, z in ((0.0, 1.2, 0.34),):
            band(root, u0, u1, 0.0, 0.0, [(-0.3, 0.0), (0.36, 0.0), (0.36, 1.0), (0.3, 1.12), (-0.3, 1.2)])
        band(root, u0, u1, 6.75, 0.0)
        band(root, u0, u1, 7.75, 0.0, [(-0.3, 0.0), (0.16, 0.02), (0.22, 0.16), (-0.3, 0.24)])
        teeth(st, u0, u1, h - 0.02, 0.0)
        band(root, u0, u1, h - 0.1, 0.0, KROON)
        leien(root, u0, u1, h + 1.0, h + 8.0, -0.4, -6.0, 30 + side)
        kit.mesh("station_nok", [(u0, h + 8, -6), (u1, h + 8, -6), (u1, h + 8, -d), (u0, h + 8, -d)], [(0, 1, 2, 3)], M(LEI), root)
        for i in range(1, n, 2):                             # dormers, stepped, in stone and brick
            u = u0 + b * (i + 0.5)
            if abs(u - mid) < 21:
                continue
            muur(root, u - 1.1, u + 1.1, h + 1.0, h + 4.2, -0.5, [(u - 0.55, u + 0.55, h + 1.5, h + 3.7, True)], 60 + i, 0.2, 0.3)
            boog(st, br, u - 0.55, u + 0.55, h + 3.15, -0.5, 0.24)
            raam(root, u - 0.55, u + 0.55, h + 1.5, h + 3.7, -0.75, r, lamp(), bars=2)
            for k in range(3):
                br.box((u - 1.1 + 0.36 * k, h + 4.2 + 0.5 * k, -0.9), (u + 1.1 - 0.36 * k, h + 4.7 + 0.5 * k, -0.5))
                st.box((u - 1.16 + 0.36 * k, h + 4.62 + 0.5 * k, -0.95), (u + 1.16 - 0.36 * k, h + 4.74 + 0.5 * k, -0.42))
            lbox(root, "station_dakkapel", (u - 1.05, h + 1.0, -5.0), (u + 1.05, h + 4.1, -0.82), M(LEI))
    # ── the middle: three great doorways, a row of the cities' arms, the king's window, the gable ──
    mh, z = h + 8.0, 1.5
    doors = [(m0 + 6.0 + 8.0 * k - 2.6, m0 + 6.0 + 8.0 * k + 2.6, 0.0, 8.5, True) for k in range(3)]
    tall = [(mid - 3.0, mid + 3.0, 12.6, 22.4, True), (mid - 11.0, mid - 8.6, 13.0, 19.6, True), (mid - 7.6, mid - 5.2, 13.0, 19.6, True), (mid + 5.2, mid + 7.6, 13.0, 19.6, True), (mid + 8.6, mid + 11.0, 13.0, 19.6, True)]
    muur(root, m0, m1, 0.0, mh, z, doors + tall, 77, 0.14, 0.9, "station_midden")
    for i, (a, c, y0, y1, _) in enumerate(doors + tall):
        ys = y1 - (c - a) / 2
        for t, pr in (((0.55, 0.12), (0.95, 0.04)) if i < 3 else ((0.42, 0.09),)):
            boog(st, br, a, c, ys, z, t, 2, pr)
        jambs(st, a, c, max(y0, 0.0), ys, z, 0.55 if i < 3 else 0.32, 0.12 if i < 3 else 0.09)
        if i >= 3:
            band(root, a - 0.5, c + 0.5, y0 - 0.3, z)
            raam(root, a, c, y0, y1, z - 0.6, r, p.get("king", ["warm_restaurant_night", 0.5]) if i == 3 else lamp(), bars=5 if i == 3 else 2, rows=1.3)
    for i, (a, c, _, y1, _) in enumerate(doors):
        ys = y1 - 2.6
        if i == 1 and p.get("arch_open"):
            for s in (a, c):                                 # its reveal, on through to the hall
                q = kit.mesh("station_dag", [(s, y, zz) for y in (0.0, ys) for zz in (z - 0.9, -1.0)], [(0, 1, 3, 2)], M(BAKSTEEN), root)
                marks(q, 3, 20)
            n = 20
            V = [((a + c) / 2 - 2.6 * math.cos(math.pi * k / n), ys + 2.6 * math.sin(math.pi * k / n), zz) for k in range(n + 1) for zz in (z - 0.9, -1.0)]
            q = kit.mesh("station_dag", V, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)], M(BAKSTEEN), root, smooth=True)
            marks(q, 4, 20)
            continue
        deur(root, a, c, ys, y1, z - 0.62, r, chained=True)
    band(root, m0, m1, 9.5, z)
    band(root, m0, m1, 11.6, z)
    for i in range(12):                                      # the arms of the cities the lines run to
        u = m0 + 28.0 * (i + 0.5) / 12
        field = [[0.2, 0.018, 0.014], [0.03, 0.05, 0.13], [0.26, 0.18, 0.03], [0.02, 0.07, 0.035]][i % 4]
        schild(root, u, 10.68, z, 0.72, {"color": field, "rough": 0.45, "grime": 0.8, "noise": 0.4}, ("cross", "band", "pales")[i % 3], False)
        st.box((u + 1.0, 10.1, z), (u + 1.32, 11.6, z + 0.12))
    for x in (m0 + 0.6, m0 + 2.2, m1 - 2.2, m1 - 0.6, mid - 4.1, mid + 4.1, mid - 8.1, mid + 8.1):       # buttresses with their caps
        st.box((x - 0.4, 12.2, z), (x + 0.4, 12.7, z + 0.34))
        br.box((x - 0.32, 12.7, z), (x + 0.32, 23.4, z + 0.22))
        for y in np.arange(13.4, 23.0, 1.6):
            st.box((x - 0.34, y, z), (x + 0.34, y + 0.3, z + 0.245))
        st.box((x - 0.44, 23.4, z), (x + 0.44, 23.9, z + 0.4))
    teeth(st, m0, m1, mh, z)
    band(root, m0, m1, mh, z, KROON)
    steps, gw = 7, 9.4                                       # the gable, stepped, a pinnacle on every step
    for k in range(steps):
        x, y = gw - k * 1.25, mh + 1.2 + k * 1.35
        muur(root, mid - x, mid + x, y, y + 1.35, z - 0.2, [], 80 + k, 0.3, 0.3, "station_top")
        for s in (-1, 1):
            st.box(tuple(sorted((mid + s * x, mid + s * (x - 1.3))))[:1] + (y + 1.35, z - 0.9), tuple(sorted((mid + s * x, mid + s * (x - 1.3))))[1:] + (y + 1.58, z + 0.1))
            kit.lathe(root, "station_pinakel", [(0.24, 0.0), (0.24, 0.5), (0.32, 0.56), (0.2, 0.7), (0.0, 1.5)], M(STEEN), (mid + s * (x - 0.4), y + 1.58, z - 0.4), 8, smooth=False)
    schild(root, mid, mh + 4.6, z - 0.15, 3.0, {"color": [0.26, 0.02, 0.016], "rough": 0.45, "grime": 0.6, "noise": 0.3}, "XXX")
    leien(root, m0, m1, mh + 1.2, mh + 9.0, z - 1.0, z - 7.5, 40, 3.0)
    st.build("station_blokken", M(STEEN), root, smooth=False)
    ob = br.build("station_strek", M(BAKSTEEN), root, smooth=False)
    marks(ob, 21, 30)
    toren(root, mid - 16.5, r, 34.4, p.get("clock", [0, 30]), 91)
    toren(root, mid + 16.5, r, 34.4, None, 92)
    # ── behind it all, the roof over the trains ──
    ribs, sk, R, n = Acc(), Acc(), 21.0, 26
    for c in (mid - 24.0, mid + 24.0):
        P = [(c - R * 1.12 * math.cos(math.pi * i / n), h - 4 + R * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for q0, q1 in zip(P, P[1:]):
            sk.quad((*q0, -d - 1), (*q1, -d - 1), (*q1, -d - 50), (*q0, -d - 50))
            ribs.rod((*q0, -d - 0.8), (*q1, -d - 0.8), 0.24, 0.24, 6)
        for i in range(2, n - 1, 2):
            ribs.rod((P[i][0], h, -d - 0.8), (*P[i], -d - 0.8), 0.07, 0.07, 5)
    sk.build("station_kap", M({"color": [0.05, 0.06, 0.066], "rough": 0.3, "metal": 0.4, "noise": 0.4}), root)
    ribs.build("station_spant", M(IJZER), root)


def deur(root, a, c, ys, y1, z, r, chained=False):
    """One of the great doorways shut: a timber front in the arch, two pairs of doors, small panes, the city's chain through the handles."""
    oak = M({"manor": "wood", "ph": "dark_wood", "tint": [0.42, 0.3, 0.2], "gloss": 0.35, "bevel": 0.003})
    acc = Acc()
    at = lambda u, v, w: (u, v, z + w)
    raam(root, a, c, 3.7, y1, z, r, ("unfinished_office_night", 0.55), bars=6, rows=1.1, broken=0.05)
    acc.box((a, 3.35, z - 0.12), (c, 3.7, z + 0.2))
    lbox(root, "station_deurdonker", (a, 0.0, z - 1.1), (c, 3.5, z - 1.0), M({"color": [0.02, 0.018, 0.016], "rough": 0.9}))
    xs = [a + (c - a) * i / 4 for i in range(5)]
    for x in xs:
        acc.box((x - 0.09, 0.0, z - 0.1), (x + 0.09, 3.4, z + 0.12))
    acc.build("station_pui", oak, root, smooth=False)
    G = []
    for x0, x1 in zip(xs, xs[1:]):
        u0, u1 = x0 + 0.1, x1 - 0.1
        manor.rings(at, u0, u1, 0.05, 3.32, [(0.0, -0.05), (0.0, 0.04), (0.13, 0.04), (0.15, 0.0), (0.15, -0.05)], oak, "station_deur", root, cap=False)
        manor.rings(at, u0 + 0.15, u1 - 0.15, 0.2, 1.15, [(0.0, 0.0), (0.03, -0.02), (0.1, -0.02), (0.14, 0.02), (0.16, 0.02)], oak, "station_deurpaneel", root)
        for j in range(4):
            y = 1.25 + j * 0.485
            G.append(gevel.pane([(u0 + 0.15, y, z), (u1 - 0.15, y, z), (u1 - 0.15, y + 0.45, z), (u0 + 0.15, y + 0.45, z)], r))
            manor.run(at, u0 + 0.15, u1 - 0.15, y + 0.45, [(-0.02, 0.0), (0.02, 0.0), (0.02, 0.035), (-0.02, 0.035)], oak, "station_roede", root)
        manor.tube([(x1 - 0.2 if x0 in xs[::2] else x0 + 0.2, 1.0 + 0.3 * q, z + 0.05 + 0.07 * (q in (1, 2))) for q in range(4)], 0.016, M(GOUD), 8, "station_greep").parent = root
    kit.mesh("station_ruit", [q for g in G for q in g], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(len(G))], M("glass"), root)
    if chained:
        links = Acc()
        for x in (xs[1], xs[3]):
            P = [(x - 0.24 + 0.48 * i / 14, 1.35 - 0.12 * math.sin(math.pi * i / 14), z + 0.17) for i in range(15)]
            for i, (p0, p1) in enumerate(zip(P, P[1:])):
                links.rod(p0, p1, 0.017 if i % 2 else 0.011, 0.017 if i % 2 else 0.011, 6)
            links.box((x - 0.04, 1.08, z + 0.14), (x + 0.04, 1.2, z + 0.19))
        links.build("station_ketting", M({"color": [0.3, 0.3, 0.3], "rough": 0.35, "metal": 1.0, "rust": 0.3}), root)


# ── The wave ─────────────────────────────────────────────────────────────────────
_FIETS = []


def fietsen():
    """A few whole bicycles, each one mesh, to be strewn by the hundred without being held by the hundred."""
    _FIETS[:] = [q for q in _FIETS if _alive(q)]
    if _FIETS:
        return _FIETS
    import licensed
    for key, tints in (("bike_dutch", (None, (0.02, 0.02, 0.022), (0.045, 0.055, 0.03))), ("bike_classic", ((0.02, 0.02, 0.022), (0.02, 0.035, 0.075), (0.13, 0.02, 0.014), (0.1, 0.095, 0.085)))):
        if not licensed.available(key):
            continue
        for t in tints:
            hold = bpy.data.objects.new("fiets_bron", None)
            bpy.context.scene.collection.objects.link(hold)
            licensed.place(hold, key, 1.82, color=t)
            bpy.context.view_layer.update()
            dg, V, F, mats, idx, uvs, base = bpy.context.evaluated_depsgraph_get(), [], [], [], [], [], 0
            for ob in [o for o in hold.children_recursive if o.type == "MESH"]:
                me, mw = ob.data, ob.matrix_world
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3) @ np.array(mw.to_3x3()).T + np.array(mw.translation)
                V.append(co)
                own = [s.material for s in ob.material_slots]
                slot = {}
                for i, mt in enumerate(own):
                    if mt not in mats:
                        mats.append(mt)
                    slot[i] = mats.index(mt)
                luv = me.uv_layers.active.data if me.uv_layers.active else None
                for pl in me.polygons:
                    F.append(tuple(base + v for v in pl.vertices))
                    idx.append(slot.get(pl.material_index, 0))
                    uvs += [tuple(luv[i].uv) if luv else (0.0, 0.0) for i in pl.loop_indices]
                base += len(co)
            me = bpy.data.meshes.new("fiets")
            me.from_pydata(np.concatenate(V).tolist(), [], F)
            for mt in mats:
                me.materials.append(mt)
            me.polygons.foreach_set("material_index", idx)
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for q in uvs for c in q])
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(40))
            me.use_fake_user = True
            me["veel"] = {None: 0.4, 0.02: 6.0, 0.045: 1.5, 0.13: 0.6, 0.1: 1.2}[t and t[0]] if t != (0.02, 0.035, 0.075) else 0.4      # (how many of it: Amsterdam's bicycles are black)
            bpy.data.batch_remove([hold, *hold.children_recursive])
            _FIETS.append(me)
    return _FIETS


def _alive(me):
    try:
        return bool(me.name)
    except ReferenceError:
        return False


def fietsgolf(root, p, w, h, d):
    """The heap: gentle where the water came from (+z), steep where it broke (-z), its crest uneven; most of the bicycles lie, the ones
    on top stand on end with their wheels in the air."""
    r, src = random.Random(p.get("seed", 7)), fietsen()
    s, gap, lean = p.get("seed", 7) * 1.7, p.get("gap"), p.get("lean", 0.5)

    def crest(x):
        e = min(1.0, max(0.0, (w / 2 - abs(x)) / (0.18 * w)))
        return h * (0.45 + 0.55 * math.sqrt(e)) * (0.82 + 0.42 * noise.noise((x * 0.22 + s, 0, 0)))

    def high(x, z):
        t = min(1.0, max(0.0, (z + d / 2) / d))              # 0 at the steep side, 1 at the foot
        k = (t / 0.22) ** 0.7 if t < 0.22 else ((1 - t) / 0.78) ** 0.95
        q = crest(x) * max(0.0, k)
        if gap:
            out = max(gap[0] - x, x - gap[1], 0.0)
            q *= min(1.0, (out + 0.02) / 0.55) ** 0.6 if out < 0.55 else 1.0
        return q

    cut = lambda x: gap is not None and gap[0] - 0.35 < x < gap[1] + 0.35       # (the way through is swept: no mud where he walks)
    silt(root, w, d, lambda x, z: -1.0 if cut(x) else high(x, z) * 0.6 - 0.25 - 1.2 * max(0.0, 0.16 - (z + d / 2) / d))    # (what holds it up: mud and weed, so nobody sees through the heap to the water)
    heavy = [q["veel"] for q in src]
    n = 0
    for _ in range(p.get("count", 260) * 40):
        if n >= p.get("count", 260):
            break
        x, z, lay, which = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), r.uniform(0.62, 1.0), r.random()     # (the skin: what's under it is silt)
        if which < 0.45:                                       # the steep side, all the way down
            z, lay = -d / 2 + d * r.uniform(-0.02, 0.2), r.uniform(0.0, 1.0)
        elif gap and which < 0.55:                             # and the two cheeks of the cut
            x, lay = r.choice((gap[0] - r.uniform(0.62, 1.0), gap[1] + r.uniform(0.62, 1.0))), r.uniform(0.0, 1.0)
        top = high(x, max(z, -d / 2 + 0.1 * d) if which < 0.45 else z)
        if gap and gap[0] - 0.6 < x < gap[1] + 0.6 or top < 0.1 or which >= 0.55 and r.random() > 0.35 + top / h:
            continue
        y = max(0.0, top * lay - 0.4)
        ob = bpy.data.objects.new("fiets", r.choices(src, heavy)[0])
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = root
        roll, pitch, how = r.choice((-1, 1)) * r.gauss(80, 8), r.gauss(0, 12), r.random()
        if y < 0.12:
            pitch = r.gauss(0, 3)
        elif top > 0.55 * h and how < 0.5:                    # thrown up on end
            pitch, roll = r.choice((-1, 1)) * r.uniform(35, 88), r.uniform(-40, 40)
        elif how < 0.8:                                       # jammed half over
            pitch, roll = r.gauss(0, 32), r.choice((-1, 1)) * r.uniform(25, 68)
        yaw = r.gauss(0, 38) + r.choice((0, 180))
        slope = -math.degrees(math.atan2(high(x, z + 0.4) - high(x, z - 0.4), 0.8)) * lean if y > 0.1 else 0.0
        rot = Matrix.Rotation(math.radians(slope), 4, "X") @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "Y") @ Matrix.Rotation(math.radians(roll), 4, "X")
        c = rot @ Vector((0, 0, 0.52))                        # (its middle where the heap is, not its wheels)
        ob.matrix_local = Matrix.Translation((x - c.x, -z - c.y, y + (0.26 if y < 0.12 else 0.45) - c.z)) @ rot
        n += 1
    for _ in range(int(w * p.get("riders", 1.5))):             # what stands up along the crest, one by one: these make the shadow
        x, z = r.uniform(-w / 2 + 0.6, w / 2 - 0.6), -d / 2 + d * r.uniform(0.17, 0.27)
        if gap and gap[0] - 0.7 < x < gap[1] + 0.7:
            continue
        ob = bpy.data.objects.new("fiets", r.choices(src, heavy)[0])
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = root
        rot = Matrix.Rotation(math.radians(r.gauss(0, 26) + r.choice((0, 180))), 4, "Z") @ Matrix.Rotation(math.radians(r.choice((-1, 1)) * r.uniform(20, 95)), 4, "Y") @ Matrix.Rotation(math.radians(r.gauss(0, 16)), 4, "X")
        c = rot @ Vector((0, 0, 0.52))
        ob.matrix_local = Matrix.Translation((x - c.x, -z - c.y, high(x, z) + r.uniform(0.05, 0.4) - c.z)) @ rot


def silt(root, w, d, high, step=0.16):
    """A lump of wet black mud as high as `high(x, z)`, for something to lie on."""
    nx, nz = int(w / step), int(d / step)
    at = lambda i, j: (-w / 2 + w * i / nx, -d / 2 + d * j / nz)
    vs = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = at(i, j)
            vs.append((x, -z, max(-0.3, high(x, z)) + (0.22 * noise.noise((x * 1.3, z * 1.3, 3.0)) + 0.08 * noise.noise((x * 5.0, z * 5.0, 1.0)) if high(x, z) > 0.1 else 0.0)))
    k = nx + 1
    me = bpy.data.meshes.new("slib")
    me.from_pydata(vs, [], [(j * k + i, (j + 1) * k + i, (j + 1) * k + i + 1, j * k + i + 1) for j in range(nz) for i in range(nx)])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("slib", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    m = bpy.data.materials.new("slib")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.012, 0.011, 0.009, 1)
    b.inputs["Roughness"].default_value = 0.7
    me.materials.append(m)


def betonschaar(root, p, w, h, d):
    """Bolt cutters, open, lying where they were dropped: two red tubes with black grips, a steel head."""
    red = builders.material({"color": [0.3, 0.012, 0.01], "rough": 0.4, "noise": 0.4, "grime": 0.8, "bevel": 0.0})
    black = builders.material({"color": [0.015, 0.015, 0.015], "rough": 0.8, "bevel": 0.0})
    steel = builders.material({"color": [0.5, 0.5, 0.5], "rough": 0.3, "metal": 1.0, "noise": 0.4, "bevel": 0.0})
    for s in (-1, 1):
        a = lambda t: (-w / 2 + w * t, 0.03, s * (0.03 + 0.42 * d * (1 - t) ** 1.2 if t < 0.75 else 0.022))
        for t0, t1, r, m in ((0.0, 0.2, 0.019, black), (0.18, 0.84, 0.0125, red)):
            manor.tube([a(t0 + (t1 - t0) * k / 4) for k in range(5)], r, m, 10, "arm").parent = root
        kit.soft(root, "bek", (w * 0.36, 0.03, s * 0.024), (0.17, 0.022, 0.042), steel, 0.006, 2)


PROPS = {"stationsgevel": stationsgevel, "fietsgolf": fietsgolf, "betonschaar": betonschaar}
kit.PROPS.update(PROPS)
