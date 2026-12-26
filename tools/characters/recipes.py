# damned_waters/tools/characters/recipes.py
"""Purpose: who gets what done to them (sculpt.py calls one of these with the plain body). Each recipe
drapes the clothes, sculpts the flesh and builds what grows or hangs out of it, and returns
(pairs of light and dense meshes, how much of the map each place deserves, anchors, parts kept as they
are). Coordinates are the body at rest: metres, y up, the front toward -z, his left +x... (as the engine).

ELI5: the special-effects make-up chart for each actor.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

import paint
import sculpt as sc
from sculpt import attr, coords, fbm, normals, set_coords, ss, vnoise

J = {n: i for i, n in enumerate(("pelvis", "spine", "chest", "neck", "head", "jaw", "sho_l", "elb_l", "wri_l", "sho_r", "elb_r", "wri_r",
                                 "hip_l", "kne_l", "ank_l", "hip_r", "kne_r", "ank_r"))}


# ── Helpers ──────────────────────────────────────────────────────────────────────
def tree(V):
    t = KDTree(len(V))
    for i, v in enumerate(V):
        t.insert(v, i)
    t.balance()
    return t


def nearest(t, P):
    return np.array([t.find(p)[1] for p in P])


def follow(ob, before, after):
    """What lies on a garment goes where the garment went (a collar, a tie, a belt)."""
    V = coords(ob.data)
    t = tree(before)
    d = np.zeros_like(V)
    for i, p in enumerate(V):
        near = t.find_n(p, 8)
        w = np.array([1.0 / (x[2] + 1e-3) for x in near])
        d[i] = ((after - before)[[x[1] for x in near]] * w[:, None]).sum(0) / w.sum()
    set_coords(ob.data, V + d)


def bind(ob, source):
    """Hang a new piece on the skeleton the way the nearest skin or cloth hangs."""
    nj = 48
    W, V, S = sc.weights_of(source, nj), coords(ob.data), coords(source.data)
    k = nearest(tree(S), V)
    w = W[k]
    for j in np.nonzero(w.sum(0) > 0)[0]:
        g = ob.vertex_groups.new(name=f"j{j}")
        for x in np.unique(np.round(w[:, j], 2)):
            if x > 0:
                g.add(np.nonzero(np.round(w[:, j], 2) == x)[0].tolist(), float(x), "REPLACE")
    attr(ob.data, "region", attr(source.data, "region")[k])
    return ob


def tube(name, path, radius, sides=8, bumps=None, close=True):
    """A pipe along points (engine axes); radius a number or one per point; bumps(t, angle) scales it."""
    P = np.asarray(path, float)
    n = len(P)
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    A = np.zeros_like(P)
    a = np.cross(T[0], [0.31, 0.2, 0.93])
    for i in range(n):   # (carried along without twisting)
        a = a - T[i] * (a @ T[i])
        a /= max(np.linalg.norm(a), 1e-9)
        A[i] = a
    B = np.cross(T, A)
    r = np.full(n, radius) if np.isscalar(radius) else np.asarray(radius, float)
    V, ts = [], []
    for i in range(n):
        for k in range(sides):
            g = 2 * math.pi * k / sides
            q = r[i] * (bumps(i / (n - 1), g) if bumps else 1.0)
            V.append(P[i] + (A[i] * math.cos(g) + B[i] * math.sin(g)) * q)
            ts.append(i / (n - 1))
    F = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(n - 1) for k in range(sides)]
    if close:
        F += [tuple(range(sides))[::-1], tuple((n - 1) * sides + k for k in range(sides))]
    return sc.new_object(name, V, F)


def curve(points, n):
    """A smooth line through points (Catmull-Rom), n samples."""
    P = np.asarray(points, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    m = len(P) - 3
    for i in range(n):
        t = i / (n - 1) * m
        k = min(int(t), m - 1)
        u = t - k
        a, b, c, d = P[k:k + 4]
        out.append(0.5 * ((2 * b) + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def join(objs, name):
    sc.clear_selection()
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def seg(P, a, b):
    """Distance from points to the line from a to b, and how far along it (0..1)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * ab, axis=1), t


def creases(ob, points, seed=1):
    """The folds a body pulls into cloth: stars of ridges running out from where it is pinched or bent (an
    armpit, an elbow, the crotch, a knee), and rings where it is pushed up on itself (a cuff, an ankle).
    points: (centre, reach, height, "star" | "ring", how many)."""
    V, N = coords(ob.data), normals(ob.data)
    side = np.cross([0, 1, 0], N)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-6)
    h = np.zeros(len(V))
    for i, (c, reach, high, kind, n) in enumerate(points):
        d = V - np.asarray(c, float)
        r = np.linalg.norm(d, axis=1)
        u, v = np.einsum("ij,ij->i", d, side), d[:, 1]
        near = ss(r, reach, reach * 0.25)
        if not near.any():
            continue
        if kind == "star":
            a = np.arctan2(v, u) + 0.55 * fbm(V, 9.0, seed + i, 2)
            q = np.sin(a * n + 2.5 * fbm(V, 6.0, seed + 30 + i, 2))
            k = near * ss(r, 0.004, 0.03) * (0.55 + 0.45 * vnoise(V * 13.0, seed + 50 + i))
        else:
            q = np.sin(2 * math.pi * (v / reach * n + 0.35 * np.sin(np.arctan2(d[:, 0], d[:, 2]) * 2 + i) + 0.4 * fbm(V, 11.0, seed + i, 2)))
            k = near * (0.6 + 0.4 * vnoise(V * 9.0, seed + 50 + i))
        ridge = np.where(q > 0, q ** 0.8, -0.35 * (-q) ** 1.5)          # (rounded tops, sharp valleys)
        h += high * ridge * k
    set_coords(ob.data, V + N * h[:, None])
    return ob


def shirt_pulls(jt, belly, k=1.0):
    out = []
    for s in "lr":
        sh, el, wr = jt[f"sho_{s}"], jt[f"elb_{s}"], jt[f"wri_{s}"]
        pit = sh + np.array([-np.sign(sh[0]) * 0.015, -0.1, 0.0])
        out += [(pit + [0, 0, -0.06], 0.2, 0.0075 * k, "star", 7), (pit + [0, 0, 0.07], 0.2, 0.0075 * k, "star", 7), (el + [0, 0, -0.03], 0.13, 0.0065 * k, "star", 6),
                (el + [0, 0.0, 0.04], 0.1, 0.005 * k, "ring", 3), (wr + [0, 0.06, 0], 0.1, 0.006 * k, "ring", 3), ((sh + el) / 2, 0.12, 0.004 * k, "star", 5)]
    return out + [(belly + np.array([0.1, -0.02, 0]), 0.22, 0.006 * k, "star", 6), (belly + np.array([-0.1, 0.02, 0]), 0.22, 0.006 * k, "star", 6)]


def trouser_pulls(jt, k=1.0):
    crotch = (jt["hip_l"] + jt["hip_r"]) / 2 + np.array([0, -0.06, 0])
    out = [(crotch + [0, 0, -0.09], 0.24, 0.009 * k, "star", 8), (crotch + [0, 0, 0.1], 0.24, 0.008 * k, "star", 8)]
    for s in "lr":
        kn, an, hp = jt[f"kne_{s}"], jt[f"ank_{s}"], jt[f"hip_{s}"]
        out += [(kn + [0, 0, -0.05], 0.17, 0.0085 * k, "star", 7), (kn + [0, 0, 0.06], 0.14, 0.0085 * k, "ring", 4), (an + [0, 0.12, 0], 0.17, 0.0095 * k, "ring", 4), ((hp + kn) / 2, 0.2, 0.0045 * k, "star", 5)]
    return out


def dress(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", np.zeros(len(ob.data.polygons), np.int32))
    return ob


def two_paints(ob, extra, mats):
    """Join `extra` onto a dense mesh, each keeping its own paint."""
    dress(ob, mats[0])
    if extra is None:
        return ob
    dress(extra, mats[1])
    return join([ob, extra], ob.name)


def kept_of(base, throat_back=0.02):
    """The parts the engine still draws itself: eyes, tongue, and the dark at the back of the throat, set
    further in than the plain body has it so the teeth show against it."""
    out = [p for p in base.parts if p.name in ("eye_l", "eye_r", "tongue", "throat")]
    for p in out:
        if p.name == "throat":
            p.pos = (p.pos + np.array([0, 0, throat_back], np.float32)).astype(np.float32)
    return out


def pair(high, points, mat, reach=1.0):
    low = sc.lighter(high, points)
    low["reach"] = reach
    return low, dress(high, mat)


# ── Drowned flesh ────────────────────────────────────────────────────────────────
def face_of(base):
    P = {p.name: p for p in base.parts}
    el, er = P["eye_l"].pos.mean(0), P["eye_r"].pos.mean(0)
    up, lo = P["teeth_up"].pos.mean(0), P["teeth_lo"].pos.mean(0)
    return dict(eyes=[el, er], mouth=(up + lo) / 2 + np.array([0, 0, -0.012]), head=base.joints[J["head"]] + np.array([0, 0.09, 0.0]), brow=(el + er) / 2 + np.array([0, 0.022, -0.012]))


def drowned_flesh(ob, base, craters=(), detail=True, veins=1.0, seed=1):
    """Sculpt a drowned body's skin in place, and leave on its points what the painter needs to know.
    craters: [(centre, radius, depth, stretch down)]; detail False: only the large forms (the light mesh)."""
    me = ob.data
    V, N = coords(me), normals(me)
    f = face_of(base)
    mat = np.round(attr(me, "mat"))
    head = ss(V[:, 1], f["mouth"][1] - 0.07, f["mouth"][1] - 0.02)
    hand = np.zeros(len(V))
    for sd in "lr":
        w = base.joints[J[f"wri_{sd}"]]
        hand = np.maximum(hand, ss(w[1] + 0.03 - V[:, 1], 0, 0.03) * (np.abs(V[:, 0] - w[0]) < 0.14) * (V[:, 1] > 0.5))
    foot = ss(V[:, 1], 0.14, 0.08)
    h = np.zeros(len(V))
    dark = np.zeros(len(V))
    # The sockets: the lids swollen, the hollows round them sunk to the bone.
    for e in f["eyes"]:
        d = np.linalg.norm((V - e) * [1, 1.15, 0.8], axis=1)
        h += -0.0065 * np.exp(-((d - 0.0275) / 0.0075) ** 2) + 0.0008 * np.exp(-((d - 0.0175) / 0.0028) ** 2)
        dark = np.maximum(dark, 0.95 * np.exp(-(d / 0.027) ** 2))
    m = f["mouth"]
    for s in (-1, 1):   # cheeks fallen in under the bone; the folds from nose to mouth cut deep
        c = np.array([s * 0.047, m[1] + 0.03, m[2] + 0.03])
        h += -0.0085 * np.exp(-np.sum(((V - c) / [0.02, 0.026, 0.03]) ** 2, 1))
        c = np.array([s * 0.052, f["eyes"][0][1] - 0.022, m[2] + 0.03])
        h += 0.0035 * np.exp(-np.sum(((V - c) / [0.016, 0.009, 0.03]) ** 2, 1))
        d, t = seg(V, [s * 0.017, m[1] + 0.034, m[2] - 0.004], [s * 0.04, m[1] - 0.012, m[2] + 0.012])
        h += -0.0032 * np.exp(-(d / 0.0034) ** 2) + 0.0018 * np.exp(-((d - 0.0085) / 0.004) ** 2)
        d, _ = seg(V, [s * 0.03, m[1] - 0.12, m[2] + 0.045], [s * 0.018, m[1] - 0.045, m[2] + 0.055])   # the cords of the neck
        h += 0.005 * np.exp(-(d / 0.007) ** 2)
    lip = np.exp(-np.sum(((V - m) / [0.034, 0.03, 0.03]) ** 2, 1))
    dark = np.maximum(dark, 0.8 * lip * head)
    # Bloat: soft swellings anywhere the gas has gathered.
    h += 0.0035 * fbm(V, 14.0, seed + 3, 2) * (1 - 0.6 * hand)
    wound = np.zeros(len(V))
    blood = np.zeros(len(V))
    for i, (c, r, depth, tall) in enumerate(craters):
        d = np.linalg.norm((V - np.asarray(c)) / [1, tall, 1], axis=1) / r
        d = d + 0.28 * fbm(V, 45.0, seed + 40 + i, 3)
        hole = ss(d, 1.0, 0.45)
        h += -depth * hole + 0.0032 * np.exp(-((d - 1.12) / 0.16) ** 2)
        wound = np.maximum(wound, ss(d, 1.02, 0.2))
        run = np.abs(V[:, 0] - c[0] + 0.006 * fbm(V, 25.0, seed + 60 + i, 2)) < r * 0.75
        below = np.clip((c[1] - V[:, 1]) / (r * 5), 0, 1)
        blood = np.maximum(blood, np.maximum(ss(d, 1.7, 1.0), run * (V[:, 1] < c[1]) * (1 - below) * (vnoise(V * [260, 14, 260], seed + 9) > -0.1) * (np.linalg.norm((V - c)[:, [0, 2]], axis=1) < r * 1.6)) * (1 - wound))
    raw = np.isin(mat, (12, 24)).astype(float)   # (what the plain body already marked as torn or flayed)
    slip = np.maximum(raw * (mat == 24), 0)
    if detail:
        # The forehead's furrows, crow's feet; the hands and feet wrinkled like washing left in the tub.
        fur = np.sin((V[:, 1] + 0.004 * fbm(V, 40.0, seed, 2)) * 2 * math.pi / 0.0095)
        band = ss(V[:, 1], f["brow"][1] + 0.006, f["brow"][1] + 0.02) * ss(V[:, 1], f["brow"][1] + 0.068, f["brow"][1] + 0.045) * (V[:, 2] < f["eyes"][0][2] + 0.03)
        h += -0.0011 * np.maximum(fur, 0) ** 2 * band
        wr = 1 - np.abs(fbm(V * [1, 0.45, 1], 230.0, seed + 5, 3))
        h += (0.0016 * hand + 0.0014 * foot + 0.0004) * (wr ** 3 - 0.5)
        crease = np.sin((V[:, 1] + 0.003 * fbm(V, 60.0, seed + 6, 2)) * 2 * math.pi / 0.013)
        neck = ss(V[:, 1], m[1] - 0.12, m[1] - 0.09) * ss(V[:, 1], m[1] - 0.045, m[1] - 0.07)
        h += -0.0012 * np.maximum(crease, 0) ** 3 * neck
        # Vessels: a net, warped, stood up under the skin where it has thinned.
        Q = V + 0.012 * np.stack([fbm(V, 26.0, seed + 11 + k, 3) for k in range(3)], 1)
        d1, d2, _ = sc.cells(Q, 27.0, seed + 2)
        line = ss(d2 - d1, 0.085, 0.02)
        d1, d2, _ = sc.cells(Q, 62.0, seed + 8)
        small = ss(d2 - d1, 0.075, 0.02)
        where = ss(fbm(V, 7.0, seed + 21, 3), -0.12, 0.22) * veins
        vein = np.clip(np.maximum(line, 0.6 * small) * where * (1 - wound) * (1 - raw), 0, 1)
        d1, d2, _ = sc.cells(Q, 27.0, seed + 2)
        halo = ss(d2 - d1, 0.3, 0.04) * where
        h += 0.0009 * line * where
        # Blisters, in crops: gas under the outer skin.
        d1, _, idn = sc.cells(V, 105.0, seed + 31)
        crop = ss(fbm(V, 9.0, seed + 33, 3), 0.08, 0.28) * (idn > 0.45)
        bl = np.sqrt(np.clip(1 - (d1 / (0.25 + 0.22 * idn)) ** 2, 0, 1)) * crop * (1 - wound) * (1 - raw)
        h += 0.0021 * bl
        # The outer skin let go in sheets: a lifted white rim, raw underneath.
        g = fbm(V, 10.0, seed + 41, 4) - 0.23 + 0.05 * fbm(V, 60.0, seed + 43, 2)
        sheet = ss(g, 0.0, 0.012) * (1 - wound) * (1 - lip)
        curl = np.exp(-((g + 0.006) / 0.009) ** 2) * (1 - wound) * (1 - lip)
        h += 0.0015 * curl - 0.0011 * sheet
        slip = np.maximum(slip, sheet * 0.95)
        h += 0.00035 * fbm(V, 420.0, seed + 51, 2)
        for n, a in (("vein", vein), ("halo", halo), ("blister", bl), ("curl", curl)):
            attr(me, n, a)
        h += -0.0012 * raw * (0.5 + fbm(V, 120.0, seed + 55, 3))
        attr(me, "slip", slip)
        attr(me, "wound", np.maximum(wound, (mat == 12) * 0.45))
        attr(me, "blood", np.clip(blood, 0, 1))
        attr(me, "dark", np.clip(dark * (1 - 0.5 * raw), 0, 1))
    set_coords(me, V + N * h[:, None])
    return ob


# ── What's inside, and what has moved in ─────────────────────────────────────────
def scalp_of(ob, base, seed=1, bare=None):
    """Where the hair was (the plain body's cap says), thinned in patches: a number per point."""
    V = coords(ob.data)
    cap = next((p for p in base.parts if p.name in ("hair_cap", "fringe")), None)
    if cap is None:
        return np.zeros(len(V))
    t = tree(cap.pos)
    lo = cap.pos[:, 1].min() - 0.02
    d = np.array([t.find(p)[2] if p[1] > lo else 9.0 for p in V])
    s = ss(d, 0.0135, 0.0085) * ss(fbm(V, 26.0, seed + 71, 3), -0.35, 0.05)
    return s if bare is None else s * (1 - bare(V))


def plastered(host, scalp, crown, count, length=(0.035, 0.085), radius=0.00075, seed=1, name="wet"):
    """Wet hair stuck to a skull: hanks that leave the crown and lie where the water left them."""
    V, N = coords(host.data), normals(host.data)
    r = np.random.default_rng(seed)
    ids = np.nonzero(scalp > 0.4)[0]
    if not len(ids):
        return None
    head = V[:, 1] > V[ids, 1].min() - 0.09
    HV, HN = V[head][::3], N[head][::3]
    t = tree(HV)
    made = []
    for i in r.choice(ids, count):
        L = r.uniform(*length)
        n = 16
        p, d = V[i].copy(), None
        pts = [p - N[i] * 0.001]
        turn = r.normal(0, 0.5)
        for k in range(n):
            _, j, _ = t.find(p)
            nn = HN[j]
            w = (p - crown) * [1, 0.4, 1] + np.array([0, -0.045, -0.012])
            w = w - nn * (w @ nn)
            w /= max(np.linalg.norm(w), 1e-6)
            side = np.cross(nn, w)
            w = w * math.cos(turn) + side * math.sin(turn)
            d = w if d is None else (d * 0.6 + w * 0.4)
            turn += r.normal(0, 0.12)
            p = p + d / np.linalg.norm(d) * L / n
            _, j, _ = t.find(p)
            p = p - HN[j] * ((p - HV[j]) @ HN[j]) + HN[j] * 0.0006
            pts.append(p.copy())
        rad = radius * r.uniform(0.5, 1.5) * np.interp(np.linspace(0, 1, 34), [0, 0.15, 0.7, 1], [0.6, 1, 0.8, 0.1])
        made.append(tube(name, curve(pts, 34), rad, 6, None, False))
    return join(made, name)


def mouthful(base, drops=(0.011, 0.005), seed=1, missing=4, forward=0.003, crooked=1.0):
    """The teeth, gums and tongue as pieces to bake: some teeth gone, none straight. (light, dense) pairs."""
    out = []
    r = np.random.default_rng(seed)
    P = {p.name: p for p in base.parts}
    m = face_of(base)["mouth"]
    for n, up in (("teeth_up", 1), ("teeth_lo", -1)):
        T = P[n]
        V = T.pos - np.array([0, 0, forward])                       # (forward, and out past the lip: a scream shows them)
        drop = drops[0 if up > 0 else 1]
        a = np.arctan2(V[:, 0] - V[:, 0].mean(), -(V[:, 2] - V[:, 2].max()))
        joint = int(T.joints[0, 0])
        c0, half = np.array([V[:, 0].mean(), 0, V[:, 2].max()]), np.ptp(V[:, 0]) / 2
        deep = np.ptp(V[:, 2])
        edge = V[:, 1].min() if up > 0 else V[:, 1].max()       # the biting edge
        base_y = V[:, 1].max() if up > 0 else V[:, 1].min()
        pieces = {False: [], True: []}
        gone = set(r.choice(14, missing, replace=False))
        for i in range(14):
            q = (i + 0.5) / 14 * math.pi - math.pi / 2
            at = np.array([c0[0] + math.sin(q) * half * 0.93, 0, c0[2] - math.cos(q) * deep * 0.95])
            w = half * 0.125 * (1.18 if i in (6, 7) else 1.0) * (1 + crooked * (r.uniform(0.85, 1.05) - 1))
            tall = abs(edge - base_y) * 0.62 * (1 + crooked * (r.uniform(0.75, 1.1) - 1)) * (0.25 if i in gone else 1.0)
            x = np.array([math.cos(q), 0, math.sin(q)])
            z = np.array([math.sin(q), 0, -math.cos(q)])
            tilt = crooked * r.normal(0, 0.12)
            for dense in (False, True):
                nu, nv = (18, 14) if dense else (6, 4)
                VV = []
                for j in range(nv + 1):
                    s = j / nv
                    rr = (0.82 + 0.25 * math.sin(math.pi * min(1, s * 0.8 + 0.15))) * math.sqrt(max(0.02, 1 - max(0, s - 0.8) ** 2 * 20))
                    y = edge + up * (abs(edge - base_y) * 0.62 - s * tall) - up * drop
                    for k in range(nu):
                        g = 2 * math.pi * k / nu
                        cx = math.copysign(abs(math.cos(g)) ** 0.7, math.cos(g)) * w * rr
                        cz = math.copysign(abs(math.sin(g)) ** 0.8, math.sin(g)) * w * 0.62 * (rr if s < 0.6 else rr * (1.5 - 0.85 * s))
                        VV.append(at + x * (cx + tilt * s * tall) + z * cz + [0, y, 0])
                FF = [(j * nu + k, j * nu + (k + 1) % nu, (j + 1) * nu + (k + 1) % nu, (j + 1) * nu + k)[::up] for j in range(nv) for k in range(nu)]
                FF.append(tuple(nv * nu + k for k in range(nu))[::up])
                o = sc.new_object("tooth", VV, FF)
                attr(o.data, "gum", np.repeat(ss(np.linspace(0, 1, nv + 1), 0.12, 0.0), nu))
                pieces[dense].append(o)
        g_y = edge + up * abs(edge - base_y) * 0.66 - up * drop
        for dense in (False, True):
            n1 = 120 if dense else 14
            q = np.linspace(-math.pi / 2, math.pi / 2, n1)
            path = np.stack([c0[0] + np.sin(q) * half * 0.93, np.full(n1, g_y), c0[2] - np.cos(q) * deep * 0.95], 1)
            o = tube("gum", path, 0.0048, 14 if dense else 6, (lambda t, g: 1 + 0.12 * math.sin(t * 14 * 2 * math.pi)) if dense else None)
            attr(o.data, "gum", np.ones(len(o.data.vertices)))
            pieces[dense].append(o)
        lo, hi = join(pieces[False], n), join(pieces[True], n + "_high")
        g = lo.vertex_groups.new(name=f"j{joint}")
        g.add(list(range(len(lo.data.vertices))), 1.0, "REPLACE")
        attr(lo.data, "region", np.full(len(lo.data.vertices), float(np.round(T.region[0]))))
        lo["reach"], lo["alone"] = 0.2, 1                         # (the mouth is shut in the clay: not shaded by it)
        out.append((lo, hi))
    return out


def cavity(piece, deep=0.05, name="cavity"):
    """The hollow behind a hole torn in a garment: the piece that was cut out, sunk in like a bowl."""
    me = piece.data
    V, N = coords(me), normals(me)
    bm = bmesh.new()
    bm.from_mesh(me)
    rim = np.array([v.co[:] for v in bm.verts if v.is_boundary])
    bm.free()
    t = tree(rim)
    d = np.array([t.find(p)[2] for p in sc.to_b(V)])
    k = ss(d, 0.0, 0.03)
    set_coords(me, V - N * (0.002 + deep * k + 0.006 * k * fbm(V, 40.0, 5, 3))[:, None])
    attr(me, "deep", ss(d, 0.012, 0.045))
    piece.name = name
    return piece


def ribs(piece_before, centre, rows, half, radius=0.0062, sink=0.009, name="ribs", drop=0.35, broken=()):
    """Ribs across a hole: each follows the body's round, `half` metres either way, a finger apart."""
    S, N = piece_before
    t = tree(S)
    out_l, out_h = [], []
    for i, y in enumerate(rows):
        pts = []
        for k in range(17):
            u = (k / 16 - 0.5) * 2 * half
            p = np.array([centre[0] + u, y + drop * u, centre[2]])
            _, j, _ = t.find(p)
            for _ in range(3):   # (slide it onto the body's surface)
                p[2] = S[j][2]
                _, j, _ = t.find(p)
            pts.append(S[j] * [0, 0, 1] + p * [1, 1, 0] - N[j] * sink)
        pts = np.array(pts)
        if i in broken:
            pts = pts[:9 + i % 3]
            pts[-3:] += np.array([[0, 0.002, -0.004], [0.001, 0.005, -0.012], [0.003, 0.008, -0.022]])
        r = lambda n: radius * (1 + 0.12 * np.sin(np.linspace(0, 5, n) + i))
        out_l.append(tube(f"rib{i}", curve(pts, 12), r(12), 7))
        out_h.append(tube(f"ribh{i}", curve(pts, 90), r(90), 26, lambda t_, g, i=i: 1 + 0.16 * math.sin(2 * g + i * 0.3) + 0.06 * math.sin(3 * g + i) + 0.05 * math.sin(t_ * 40 + 2 * g)))
    return join(out_l, name), join(out_h, name + "_high")


def guts(centre, w, h, bulge, seed=1, radius=0.0135, loops=True):
    """Bowel pushed out of a split belly: back and forth across the hole in loops that swell out of it, and
    two lengths that have slid free and hang."""
    r = np.random.default_rng(seed)
    # One length wandering over a swollen mound, turning before it meets itself.
    pts, at, way = [], np.array([-0.5, 0.75]), 0.0
    for i in range(46):
        best, where = -9, None
        for k in range(14):
            a = way + r.normal(0, 0.95)
            q = at + 0.27 * np.array([math.cos(a), math.sin(a)])
            room = min([np.linalg.norm(q - np.array(x[:2])) for x in pts[:-2]] or [1.0])
            score = min(room, 0.42) - 1.3 * max(0.0, np.linalg.norm(q) - 0.95) + r.random() * 0.05
            if score > best:
                best, where, wa = score, q, a
        at, way = where, wa
        d = min(1.0, float(np.linalg.norm(at)))
        lift = 0.35 + 0.65 * math.sqrt(1 - d * d * 0.9)
        pts.append((at[0], at[1], lift + (0.16 if i % 5 in (1, 2) else 0.0)))
    pts = [[centre[0] + w * x, centre[1] + h * 0.55 * y, centre[2] - bulge * z] for x, y, z in pts]
    lines = [(np.array(pts), radius)]
    if loops:
        c = np.asarray(centre)
        lines.append((np.array([[-0.02, -0.02, -0.02], [-0.045, -0.07, -0.05], [-0.05, -0.16, -0.05], [-0.02, -0.225, -0.045], [0.012, -0.19, -0.05], [0.012, -0.1, -0.055], [0.0, -0.03, -0.025]]) + c, radius * 0.94))
        lines.append((np.array([[0.03, -0.03, -0.02], [0.05, -0.09, -0.045], [0.043, -0.19, -0.045], [0.052, -0.3, -0.035], [0.046, -0.36, -0.03]]) + c, radius * 0.82))
    lo, hi = [], []
    for k, (p, rad) in enumerate(lines):
        L = np.linalg.norm(np.diff(curve(p, 200), axis=0), axis=1).sum()
        haustra = lambda t, g, L=L, k=k: 1 + 0.16 * math.sin(t * L / 0.0125 * math.pi + k) * (0.6 + 0.4 * math.cos(g * 3)) + 0.05 * math.sin(g * 5 + t * 60)
        n = int(L / 0.012)
        end = np.ones(n)
        if k == 2:
            end[-4:] = [0.95, 0.8, 0.55, 0.3]
        lo.append(tube(f"gut{k}", curve(p, n), rad * end, 8))
        nh = int(L / 0.0024)
        hi.append(tube(f"guth{k}", curve(p, nh), np.interp(np.linspace(0, 1, nh), np.linspace(0, 1, n), rad * end), 30, haustra))
    return join(lo, "guts"), join(hi, "guts_high")


def mussel(low):
    """One zebra mussel, 1 long: two humped halves, pointed at the hinge (y = 0), gaping a crack."""
    nu, nv = (5, 4) if low else (22, 14)
    V, F, ring = [], [], []
    for s in (-1, 1):
        b = len(V)
        for i in range(nu + 1):
            t = i / nu
            wide = 0.27 * math.sin(math.pi * min(1, t * 0.9 + 0.06)) ** 0.75 * (1 + 0.25 * t)
            for j in range(nv + 1):
                a = math.pi * j / nv
                up = math.sin(a) ** 0.8
                V.append((wide * -math.cos(a) + 0.05 * math.sin(math.pi * t), t, s * (0.02 + 0.05 * t * (1 - t) + wide * 0.8 * up)))
                ring.append(t * (0.9 + 0.1 * up))
        F += [((b + i * (nv + 1) + j), (b + i * (nv + 1) + j + 1), (b + (i + 1) * (nv + 1) + j + 1), (b + (i + 1) * (nv + 1) + j))[::s] for i in range(nu) for j in range(nv)]
    return np.array(V), F, np.array(ring)


def colony(name, host, where, count, size=(0.011, 0.024), seed=1, spread=0.0095):
    """Mussels grown over a surface wherever where(V, N) (0..1) lets them, each hinged to it, crowding."""
    V, N = coords(host.data), normals(host.data)
    r = np.random.default_rng(seed)
    p = np.clip(where(V, N), 0, 1)
    order = np.nonzero(p > 0.02)[0]
    order = order[np.argsort(-(p[order] * r.random(len(order)) ** 0.35))]
    took, spots = [], []
    for i in order:
        if len(took) >= count:
            break
        if all(np.sum((V[i] - q) ** 2) > (spread * (0.7 + 0.6 * r.random())) ** 2 for q in took[-260:]):
            took.append(V[i])
            spots.append(i)
    made = []
    for low in (True, False):
        S, F, ring = mussel(low)
        rr = np.random.default_rng(seed + 1)
        AV, AF, AR = [], [], []
        for i in spots:
            L = rr.uniform(*size) * (0.6 + 0.4 * p[i])
            up = N[i] + rr.normal(0, 0.42, 3)
            up /= np.linalg.norm(up)
            x = np.cross(up, rr.normal(0, 1, 3))
            x /= np.linalg.norm(x)
            z = np.cross(x, up)
            b = len(AV) * len(S)
            AV.append(V[i] - N[i] * 0.0025 + (S[:, :1] * x + S[:, 1:2] * up + S[:, 2:] * z) * L)
            AF += [tuple(q + b for q in f) for f in F]
            AR.append(ring)
        ob = sc.new_object(name + ("" if low else "_high"), np.concatenate(AV), AF)
        attr(ob.data, "ring", np.concatenate(AR))
        made.append(ob)
    print(f"[grow] {name}: {len(spots)} shells")
    return made


def splash(ob, spots, seed=1, runs=True):
    """Old blood on cloth round where it came from: [(centre, radius)], soaked in, run down."""
    V = coords(ob.data)
    b = attr(ob.data, "blood")
    for i, (c, r) in enumerate(spots):
        d = np.linalg.norm(V - np.asarray(c), axis=1) / r + 0.42 * fbm(V, 22.0, seed + i, 4)
        b = np.maximum(b, ss(d, 1.0, 0.62))
        if runs:
            x = np.linalg.norm((V - c)[:, [0, 2]], axis=1)
            fall = np.clip((c[1] - V[:, 1]) / (r * 4.0), 0, 1)
            b = np.maximum(b, (V[:, 1] < c[1]) * (x < r * 0.9) * ss(vnoise(V * [130, 7, 130], seed + 7 + i), 0.05, 0.35) * (1 - fall) ** 0.7)
    attr(ob.data, "blood", b)


# ── The cast ─────────────────────────────────────────────────────────────────────
def office_worker(base):
    """Jeroen, 48, a civil servant. The canal has opened him like a parcel: belly out over his belt, the
    ribs showing through what's left of a good blue shirt, and mussels grown up his neck to the jaw."""
    nj = len(base.joints)
    P = {p.name: p for p in base.parts}
    anc = {a.name: a.pos + base.joints[a.joint] for a in base.anchors}
    jt = {n: base.joints[i] for n, i in J.items()}
    ob = {n: sc.welded(P[n], nj) for n in ("body", "trousers", "shirt", "belt", "shoe_r", "collar", "tie", "lanyard")}
    waist = jt["pelvis"][1] + 0.02
    neck_y, wrist_y = jt["neck"][1], jt["wri_l"][1]
    # clothes
    t0, s0 = coords(ob["trousers"].data), coords(ob["shirt"].data)
    trousers = sc.hang(ob["trousers"], lambda V: ss(V[:, 1], waist - 0.05, waist - 0.02), extra=0.09, across=0.05)
    arm = lambda V: np.abs(V[:, 0]) > 0.2
    shirt = sc.hang(ob["shirt"], lambda V: np.maximum(ss(V[:, 1], neck_y - 0.05, neck_y - 0.01), 0.75 * arm(V) * ss(V[:, 1], wrist_y + 0.05, wrist_y + 0.02)),
                    extra=0.1, across=0.08, bend=0.08)
    creases(trousers, trouser_pulls(jt), 3)
    creases(shirt, shirt_pulls(jt, anc["guts"]), 5)
    sc.keep_clear(shirt, trousers, 0.004)
    # the shirt torn open over his left ribs
    c = np.array([-0.098, jt["chest"][1] + 0.015, 0.0])
    SV = coords(shirt.data)
    front = SV[(np.abs(SV[:, 0] - c[0]) < 0.02) & (np.abs(SV[:, 1] - c[1]) < 0.03)]
    c[2] = front[:, 2].min() + 0.01
    keep = (SV.copy(), normals(shirt.data).copy())
    hole = lambda V: np.where(V[:, 2] < c[2] + 0.13, 1 - np.sqrt(((V[:, 0] - c[0]) / 0.066) ** 2 + ((V[:, 1] - c[1]) / 0.088) ** 2), -1) * 0.066
    piece = sc.tear(shirt, hole, 0.016, 7)
    ribs_l, ribs_h = ribs(keep, c, [c[1] + 0.066 - 0.03 * k for k in range(5)], 0.06, broken=(3,), sink=0.013)
    near = sc.lighter(piece, 500)
    bind(ribs_l, near)
    hollow = cavity(piece, 0.05)
    for n in ("collar", "tie", "lanyard"):
        orig = coords(ob["shirt"].data)
        k = nearest(tree(SV), orig)
        follow(ob[n], orig, SV[k])
    follow(ob["belt"], t0, coords(trousers.data)[nearest(tree(coords(trousers.data)), t0)])
    # flesh
    m = face_of(base)["mouth"]
    craters = [((0.052, m[1] + 0.062, m[2] + 0.022), 0.017, 0.007, 1.2), ((-0.03, m[1] - 0.075, m[2] + 0.055), 0.02, 0.009, 1.5), ((0.02, m[1] + 0.115, m[2] + 0.02), 0.014, 0.004, 0.8),
               (anc["guts"] + np.array([0, 0.035, -0.02]), 0.062, 0.022, 1.25)]
    high = sc.subdivided(ob["body"], 3, "body_high")
    drowned_flesh(high, base, craters, True, seed=3)
    bald = lambda V: ss(V[:, 2], jt["head"][2] + 0.0, jt["head"][2] + 0.03)     # the back of the scalp slid off with the skin
    hair_at = scalp_of(high, base, 3, bald)
    attr(high.data, "scalp", hair_at)
    wet = plastered(high, hair_at, jt["head"] + np.array([0, 0.17, 0.01]), 420, seed=3)
    low = drowned_flesh(ob["body"], base, craters, False, seed=3)
    low.name = "body"
    low["reach"] = 0.7
    belly = anc["guts"]
    gl, gh = guts(belly + np.array([0, -0.012, 0.004]), 0.062, 0.12, 0.05, seed=4, radius=0.0145)
    bind(gl, trousers)
    # mussels: over the right shoulder, up the neck to the ear and into the corner of the jaw
    a, b, d = np.array([0.15, neck_y - 0.02, 0.02]), np.array([0.062, m[1] - 0.075, 0.0]), np.array([0.062, m[1] + 0.012, m[2] + 0.05])
    def grown(V, N):
        q = np.minimum(seg(V, a, b)[0], seg(V, b, d)[0] * 1.25)
        return ss(q + 0.03 * fbm(V, 24.0, 3, 3), 0.078, 0.012)
    cl1, ch1 = colony("shells_neck", high, lambda V, N: grown(V, N) * (V[:, 1] > neck_y - 0.02), 120, size=(0.013, 0.029), seed=5)
    cl2, ch2 = colony("shells_coat", shirt, grown, 90, size=(0.013, 0.029), seed=6)
    bind(cl1, low)
    bind(cl2, shirt)
    splash(shirt, [(belly + np.array([0, 0.03, 0]), 0.13), (c, 0.11), ((0, m[1] - 0.17, -0.12), 0.075), ((0.0, jt["chest"][1] + 0.02, -0.14), 0.07)], 3)
    splash(trousers, [(belly + np.array([0, -0.05, 0]), 0.13)], 9)
    import gear
    pass_at, face = anc["badge"] + np.array([0, 0, -0.004]), next(a.dir for a in base.anchors if a.name == "badge")
    right = np.cross([0, 1, 0], -face)
    right = -right / np.linalg.norm(right)
    up = np.cross(face, right)
    up = up if up[1] > 0 else -up
    card = gear.Bench()
    card.same(gear.him.block("card", pass_at, (0.03, 0.046, 0.0013), right, up, 0.3), gear.mat("office_card", gear.moulded, color=(0.4, 0.4, 0.37), rough=0.25))
    f = pass_at + face * 0.0014
    navy, white, prt = gear.mat("office_blue", gear.flat, color=(0.012, 0.03, 0.12)), gear.mat("office_white", gear.flat, color=(0.6, 0.6, 0.56)), gear.mat("office_print", gear.flat, color=(0.02, 0.02, 0.02))
    # (seen from outside, his right is the reader's left)
    card.paint_on(gear.patch(f + up * 0.034, right, up, 0.058, 0.02, 0.0002), navy)
    card.paint_on(gear.lettering("GEMEENTE", f + up * 0.036, right, up, 0.0068, proud=0.0005), white)
    card.paint_on(gear.lettering("AFD. RIOLERING", f + up * 0.0285, right, up, 0.0034, proud=0.0005), white)
    card.paint_on(gear.patch(f + up * 0.002, right, up, 0.026, 0.032, 0.0002), gear.mat("office_photo", gear.flat, color=(0.16, 0.12, 0.09)))
    card.paint_on(gear.lettering("J. DE WIT", f - up * 0.024, right, up, 0.0062, proud=0.0004), prt)
    badge_l, badge_h = join(card.low, "badge"), join(card.high, "badge_high")
    bind(badge_l, shirt)
    badge_l["ext"] = 0.0015
    placket = lambda n: n.mul(n.ss(n.math("ABSOLUTE", n.sub(n.math("ABSOLUTE", n.x()), 0.017)), 0.0012, 0.0003), n.ss(n.z, 1.0, 1.02))
    pairs = [
        (low, two_paints(high, wet, (paint.finish("skin", paint.drowned_skin), paint.finish("wet", paint.wet_hair)))),
        *[(l, dress(h, bpy.data.materials.get("tooth") or paint.finish("tooth", paint.tooth))) for l, h in mouthful(base, seed=3)],
        pair(sc.subdivided(shirt, 1, "shirt"), 8000, paint.finish("shirt", paint.soaked, color=(0.2, 0.245, 0.285), weave="rough_linen", repeat=0.13, seams=placket, grime=1.25), 1.2),
        pair(sc.subdivided(trousers, 1, "trousers"), 5200, paint.finish("wool", paint.soaked, color=(0.035, 0.036, 0.042), weave="rough_linen", repeat=0.1, rough=0.7), 1.2),
        pair(sc.subdivided(ob["collar"], 2, "collar"), 260, paint.finish("collar", paint.soaked, color=(0.21, 0.255, 0.295), repeat=0.13, grime=1.25)),
        pair(sc.subdivided(ob["tie"], 2, "tie"), 700, paint.finish("tie", paint.soaked, color=(0.13, 0.014, 0.022), repeat=0.06, stripes=((0.03, 0.03, 0.05), 0.012), rough=0.45)),
        pair(sc.subdivided(ob["lanyard"], 1, "lanyard"), 1500, paint.finish("lanyard", paint.soaked, color=(0.02, 0.04, 0.12), repeat=0.03, rough=0.4)),
        pair(sc.subdivided(ob["belt"], 2, "belt"), 300, paint.finish("belt", paint.leather)),
        pair(sc.subdivided(ob["shoe_r"], 2, "shoe_r"), 900, paint.finish("shoe", paint.leather, color=(0.02, 0.018, 0.018))),
        (badge_l, badge_h),
        (gl, dress(gh, paint.finish("bowel", paint.bowel))),
        (ribs_l, dress(ribs_h, paint.finish("bone", paint.bone))),
        pair(hollow, 420, paint.finish("meat", paint.meat)),
        (cl1, dress(ch1, paint.finish("shell", paint.shell))), (cl2, dress(ch2, bpy.data.materials["shell"])),
    ]
    face_y = m[1] - 0.05
    def weight(o, C):
        k = {"body": 1.6, "shirt": 1.0, "trousers": 0.7, "guts": 1.5, "ribs": 1.6, "badge": 3.0, "teeth_up": 5.0, "teeth_lo": 5.0, "cavity": 1.2, "shells_neck": 1.0, "shells_coat": 0.8, "shoe_r": 0.8}.get(sc.plain(o.name), 0.8)
        return k * np.where((C[:, 1] > face_y) & (sc.plain(o.name) == "body"), 3.4, 1.0)
    return pairs, weight, [a for a in base.anchors if a.name.startswith(("drip", "weed", "tie"))], kept_of(base)


# ── What has moved in ────────────────────────────────────────────────────────────
def eel(points, radius=0.0125, seed=1):
    """An eel lying along points, head last: (light, dense)."""
    made = []
    for dense in (False, True):
        L = np.linalg.norm(np.diff(curve(points, 200), axis=0), axis=1).sum()
        n, sides = (int(L / 0.0026), 28) if dense else (int(L / 0.013), 8)
        P = curve(points, n)
        t = np.linspace(0, 1, n)
        rad = radius * np.interp(t, [0, 0.1, 0.45, 0.86, 0.93, 0.975, 1.0], [0.35, 0.7, 1.0, 0.96, 0.82, 0.6, 0.2])
        ob = tube("eel" + ("_high" if dense else ""), P, rad, sides, (lambda q, g: 1 + 0.02 * math.sin(q * 300 + 3 * g)) if dense else None)
        V, N = coords(ob.data), normals(ob.data)
        k = np.repeat(np.arange(n), sides)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        up = np.array([0.0, 0.35, -1.0])
        U = up - T * (T @ up)[:, None]
        U /= np.linalg.norm(U, axis=1, keepdims=True)
        side = np.cross(T, U)
        rel = V[:len(k)] - P[k]
        u, s_ = np.einsum("ij,ij->i", rel, U[k]), np.einsum("ij,ij->i", rel, side[k])
        q = t[k]
        fin = np.exp(-(s_ / (rad[k] * 0.2)) ** 2) * (u > 0) * ss(q, 0.6, 0.45) * rad[k] * 0.55               # the long fin down its back
        mouth = np.exp(-((u / rad[k] + 0.18) / 0.09) ** 2) * ss(q, 0.945, 0.96)
        eye = np.exp(-(((q - 0.962) * L / 0.0034) ** 2 + ((u / rad[k] - 0.42) / 0.22) ** 2)) * (np.abs(s_) > rad[k] * 0.6)
        V[:len(k)] += U[k] * fin[:, None] - side[k] * (s_ * 0.12)[:, None] - N[:len(k)] * (0.0016 * mouth)[:, None] * dense + N[:len(k)] * (0.0011 * eye)[:, None] * dense
        set_coords(ob.data, V)
        attr(ob.data, "belly", np.r_[0.5 - 0.5 * u / rad[k], np.zeros(len(V) - len(k))])
        attr(ob.data, "eye", np.r_[eye, np.zeros(len(V) - len(k))])
        made.append(ob)
    return made


def crayfish(at, ahead, up, size=0.075, seed=1):
    """One crayfish, sitting on something: (light, dense). Size: its body, without the claws."""
    at, z, y = np.asarray(at, float), np.asarray(ahead, float), np.asarray(up, float)
    y = y / np.linalg.norm(y)
    z = z - y * (z @ y)
    z /= np.linalg.norm(z)
    x = np.cross(y, z)
    r = np.random.default_rng(seed)
    W = lambda p: at + (np.asarray(p, float)[..., :1] * x + np.asarray(p, float)[..., 1:2] * y + np.asarray(p, float)[..., 2:] * z) * size
    curl = r.uniform(0.1, 0.5)
    pose = [r.normal(0, 0.05, 3) for _ in range(12)]
    made = []
    for dense in (False, True):
        s1, k1 = (30, 60) if dense else (8, 6)
        bits = []
        body = [(0, 0.1, -0.02), (0, 0.115, 0.12), (0, 0.11, 0.3), (0, 0.085, 0.47), (0, 0.07, 0.56)]
        bits.append(tube("c", W(curve(body, k1)), size * np.interp(np.linspace(0, 1, k1), [0, 0.12, 0.45, 0.85, 1], [0.1, 0.125, 0.13, 0.08, 0.012]), s1,
                         (lambda t, g: 1 + 0.03 * math.sin(g * 9 + t * 25) - 0.07 * math.exp(-((t - 0.52) / 0.02) ** 2)) if dense else None))
        tail = [(0, 0.1, -0.02), (0, 0.105, -0.16), (0, 0.08 - 0.05 * curl, -0.3), (0, 0.03 - 0.12 * curl, -0.42)]
        bits.append(tube("c", W(curve(tail, k1)), size * np.interp(np.linspace(0, 1, k1), [0, 0.8, 1], [0.105, 0.075, 0.05]), s1,
                         (lambda t, g: 0.9 + 0.14 * abs(math.sin(t * math.pi * 6))) if dense else None))
        for k in range(-2, 3):   # the fan
            e = np.array([0.075 * k, 0.015 - 0.13 * curl, -0.55 + 0.022 * k * k])
            bits.append(tube("c", W(curve([(0.015 * k, 0.03 - 0.12 * curl, -0.41), e * 0.55 + np.array([0.0075 * k, 0.012, -0.18]), e], 16 if dense else 4)), size * np.interp(np.linspace(0, 1, 16 if dense else 4), [0, 0.7, 1], [0.02, 0.042, 0.02]), 14 if dense else 5))
        for sd in (-1, 1):
            j = pose[0 if sd < 0 else 1]
            reach = np.array([(0.09 * sd, 0.06, 0.33), (0.25 * sd, 0.09, 0.44), (0.27 * sd + j[0], 0.08, 0.62), (0.2 * sd + j[0], 0.09, 0.74 + j[2])])
            bits.append(tube("c", W(curve(reach, 50 if dense else 6)), size * np.interp(np.linspace(0, 1, 50 if dense else 6), [0, 0.3, 0.55, 0.7, 1], [0.022, 0.034, 0.03, 0.05, 0.062]), 18 if dense else 6))
            palm = reach[-1]
            for f, wd in ((-1, 0.05), (1, 0.034)):
                tip = palm + np.array([0.035 * f - 0.05 * sd, 0.0, 0.25])
                bits.append(tube("c", W(curve([palm, palm + np.array([0.055 * f, 0, 0.11]), tip], 30 if dense else 5)), size * np.interp(np.linspace(0, 1, 30 if dense else 5), [0, 0.5, 1], [wd, wd * 0.75, 0.006]), 16 if dense else 5))
            for k in range(4):
                j = pose[2 + k + (4 if sd < 0 else 0)]
                leg = [(0.08 * sd, 0.03, 0.26 - 0.08 * k), (0.23 * sd, 0.13 + j[1] * 0.4, 0.31 - 0.12 * k), (0.36 * sd, -0.03, 0.34 - 0.16 * k + j[2])]
                bits.append(tube("c", W(curve(leg, 24 if dense else 4)), size * np.interp(np.linspace(0, 1, 24 if dense else 4), [0, 1], [0.017, 0.005]), 10 if dense else 4))
            ant = [(0.025 * sd, 0.1, 0.5), (0.16 * sd, 0.2, 0.75), (0.38 * sd + j[0], 0.2, 0.8 + j[1])]
            bits.append(tube("c", W(curve(ant, 40 if dense else 5)), size * 0.0055, 6 if dense else 3))
        made.append(join(bits, "crayfish" + ("_high" if dense else "")))
    return made


def limb_bones(a, b, spread=0.011, seed=1):
    """The two bones of a forearm or shin from a to b, with sinews strung along them: (light, dense) for each."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    side = np.cross(d, [0, 0, 1.0])
    side /= np.linalg.norm(side)
    out = []
    for dense in (False, True):
        n, s = (110, 24) if dense else (8, 6)
        prof = np.interp(np.linspace(0, 1, n), [0, 0.1, 0.3, 0.7, 0.9, 1], [0.0085, 0.0088, 0.0056, 0.0052, 0.0078, 0.0085])
        bow = np.sin(np.linspace(0, math.pi, n))[:, None] * 0.006
        t = np.linspace(0, 1, n)[:, None]
        bones = [tube("bone", a + d * t + side * k * (spread + bow), prof * q, s, (lambda u, g, k=k: 1 + 0.09 * math.sin(3 * g + k) + 0.04 * math.sin(u * 50)) if dense else None) for k, q in ((-1, 1.0), (1, 0.85))]
        rr = np.random.default_rng(seed)
        cords = []
        for k in range(9):
            g = rr.uniform(0, 2 * math.pi)
            off = (side * math.cos(g) * 0.017 + np.array([0, 0, 1.0]) * math.sin(g) * 0.013)
            t0, t1 = sorted((rr.uniform(0, 0.35), rr.uniform(0.6, 1.0)))
            q = np.linspace(t0, t1, 5)[:, None]
            sag = np.sin(np.linspace(0, math.pi, 5))[:, None] * rr.uniform(-0.004, 0.005)
            cords.append(tube("cord", curve(a + d * q + off * (1 + sag * 40), 60 if dense else 6), rr.uniform(0.0011, 0.0027), 12 if dense else 5, (lambda u, g2: 1 + 0.15 * math.sin(g2 * 5 + u * 20)) if dense else None))
        out.append((join(bones, "bones"), join(cords, "cords")))
    (bl, cl), (bh, ch) = out
    bl.name, cl.name = "bones", "cords"
    return (bl, bh), (cl, ch)


def flay(ob, a, b, deep, detail):
    """Take a limb down to what's under it between a and b (for limb_bones to lie in)."""
    V, N = coords(ob.data), normals(ob.data)
    d, t = seg(V, a, b)
    k = (d < 0.09) * ss(t, 0.0, 0.14) * ss(t, 1.0, 0.88) * ss(0.06 * fbm(V, 40.0, 8, 3) + 1 - np.abs(t - 0.5) * 2, 0.0, 0.2)
    axis = np.asarray(a) + (np.asarray(b) - a) * t[:, None]
    set_coords(ob.data, V + (axis - V) * (deep * k)[:, None])
    if detail:
        attr(ob.data, "wound", np.maximum(attr(ob.data, "wound"), k * 0.75))
        for n in ("vein", "halo", "blister", "curl", "slip"):
            attr(ob.data, n, attr(ob.data, n) * (1 - k))
    return ob


def shells_mat():
    return bpy.data.materials.get("shell") or paint.finish("shell", paint.shell)


def surface_point(ob, near):
    V, N = coords(ob.data), normals(ob.data)
    i = tree(V).find(np.asarray(near, float))[1]
    return V[i], N[i]


def woman_dress(base):
    """Marijke, 34, out late in a summer dress and a cardigan. Something got in through her side and made
    a home of it: eels, out of her ribs and out of her mouth. Her hair hangs over the rest."""
    nj = len(base.joints)
    P = {p.name: p for p in base.parts}
    jt = {n: base.joints[i] for n, i in J.items()}
    ob = {n: sc.welded(P[n], nj) for n in ("body", "bodice", "cardigan", "skirt")}
    neck_y, wrist_y, waist = jt["neck"][1], jt["wri_l"][1], coords(ob["skirt"].data)[:, 1].max()
    m = face_of(base)["mouth"]
    skirt = sc.hang(ob["skirt"], lambda V: ss(V[:, 1], waist - 0.05, waist - 0.02), extra=0.05, across=0.16, steps=120, bend=0.06, under=0.012, grip=0.1)
    X = coords(skirt.data)   # gathered in at the waist
    k = ss(X[:, 1], waist - 0.13, waist - 0.02) * 0.17
    X[:, 0] *= 1 - k
    X[:, 2] = jt["pelvis"][2] + (X[:, 2] - jt["pelvis"][2]) * (1 - k)
    set_coords(skirt.data, X)
    creases(skirt, [(np.array([x, waist - 0.12, z]), 0.26, 0.009, "star", 9) for x, z in ((-0.1, -0.1), (0.1, -0.1), (0.0, 0.12))], 21)
    bodice = sc.hang(ob["bodice"], lambda V: np.maximum(ss(V[:, 1], neck_y - 0.13, neck_y - 0.09), ss(V[:, 1], waist + 0.0, waist - 0.03)), extra=0.05, across=0.03, steps=80, bend=0.1)
    creases(bodice, [(np.array([s * 0.09, jt["chest"][1] - 0.02, -0.1]), 0.16, 0.0055, "star", 7) for s in (-1, 1)] + [(np.array([0, waist + 0.03, -0.1]), 0.18, 0.005, "ring", 3)], 23)
    arm = lambda V: np.abs(V[:, 0]) > 0.17
    card = sc.hang(ob["cardigan"], lambda V: np.maximum(ss(V[:, 1], neck_y - 0.06, neck_y - 0.02), 0.6 * arm(V) * ss(V[:, 1], wrist_y + 0.06, wrist_y + 0.03)), extra=0.12, across=0.09, steps=130, bend=0.08)
    creases(card, shirt_pulls(jt, np.array([0, waist, -0.1]), 0.9), 25)
    sc.keep_clear(skirt, ob["body"], 0.012)
    sc.keep_clear(bodice, ob["body"], 0.004)
    sc.keep_clear(card, bodice, 0.005)
    # the hole in her side, through cardigan and dress both
    c = np.array([-0.085, jt["chest"][1] - 0.055, 0.0])
    BV = coords(bodice.data)
    c[2] = BV[(np.abs(BV[:, 0] - c[0]) < 0.025) & (np.abs(BV[:, 1] - c[1]) < 0.03)][:, 2].min() + 0.01
    keep = (BV.copy(), normals(bodice.data).copy())
    oval = lambda w, h: (lambda V: np.where(V[:, 2] < c[2] + 0.12, 1 - np.sqrt(((V[:, 0] - c[0]) / w) ** 2 + ((V[:, 1] - c[1]) / h) ** 2), -1) * w)
    piece = sc.tear(bodice, oval(0.06, 0.078), 0.015, 11)
    drop_piece = sc.tear(card, oval(0.085, 0.11), 0.022, 12)
    sc.drop(drop_piece)
    ribs_l, ribs_h = ribs(keep, c, [c[1] + 0.052 - 0.027 * k for k in range(5)], 0.056, radius=0.0052, broken=(1, 3), sink=0.012)
    bind(ribs_l, bodice)
    hollow = cavity(piece, 0.055)
    sc.open_skin(ob["body"], oval(0.055, 0.074))
    # flesh
    craters = [((-0.05, m[1] + 0.05, m[2] + 0.02), 0.02, 0.009, 1.3), ((0.035, m[1] - 0.09, m[2] + 0.06), 0.024, 0.01, 1.2),
               ((jt["kne_l"][0] - 0.01, jt["kne_l"][1] - 0.13, jt["kne_l"][2] - 0.05), 0.034, 0.012, 1.8), ((jt["kne_r"][0] + 0.01, jt["kne_r"][1] + 0.1, jt["kne_r"][2] - 0.07), 0.03, 0.01, 1.4)]
    high = sc.subdivided(ob["body"], 3, "body_high")
    drowned_flesh(high, base, craters, True, veins=1.25, seed=7)
    at = scalp_of(high, base, 7)
    attr(high.data, "scalp", at)
    wet = plastered(high, at, jt["head"] + np.array([0, 0.17, 0.01]), 380, (0.05, 0.11), seed=8)
    low = drowned_flesh(ob["body"], base, craters, False, seed=7)
    low.name = "body"
    low["reach"] = 0.7
    # eels
    out = np.array([-0.4, -0.1, -0.9])
    e1 = eel([c + [0.03, 0.03, 0.03], c + [0.0, 0.02, -0.012], c + [-0.035, -0.005, -0.045], c + [-0.05, -0.07, -0.05], c + [-0.01, -0.135, -0.05], c + [0.035, -0.17, -0.055], c + [0.05, -0.235, -0.06]], 0.0145)
    e2 = eel([c + [-0.02, -0.03, 0.03], c + [0.0, -0.028, -0.01], c + [0.045, -0.03, -0.042], c + [0.085, 0.01, -0.052], c + [0.115, 0.05, -0.06]], 0.0115)
    e3 = eel([m + [0.0, 0.006, 0.075], m + [0.002, -0.004, 0.03], m + [0.004, -0.018, -0.012], m + [0.012, -0.045, -0.034], m + [0.008, -0.095, -0.03], m + [-0.018, -0.145, -0.036], m + [-0.03, -0.185, -0.055]], 0.0105)
    slime = paint.finish("eel", paint.eel)
    pairs = []
    for lo, hi in (e1, e2):
        bind(lo, bodice)
        pairs.append((lo, dress(hi, slime)))
    g = e3[0].vertex_groups.new(name=f"j{J['jaw']}")
    g.add(list(range(len(e3[0].data.vertices))), 1.0, "REPLACE")
    attr(e3[0].data, "region", np.full(len(e3[0].data.vertices), float(np.round(P["teeth_lo"].region[0]))))
    pairs.append((e3[0], dress(e3[1], slime)))
    for o, spots, k in ((bodice, [(c, 0.12), (np.array([0, m[1] - 0.15, -0.12]), 0.07)], 5), (card, [(c, 0.13)], 6), (skirt, [(c - [0, 0.2, 0], 0.16)], 7)):
        splash(o, spots, k)
    flowers = lambda n: n.mul(n.ss(n.cell(24.0, vec=n.warp(12.0, 0.01))[0], 0.2, 0.17), 1.0)
    dress_c, wool = (0.2, 0.13, 0.032), (0.052, 0.075, 0.066)
    pairs = [
        (low, two_paints(high, wet, (paint.finish("skin", paint.drowned_skin, tone=(0.235, 0.242, 0.228)), paint.finish("wet", paint.wet_hair)))),
        *[(l, dress(h, bpy.data.materials.get("tooth") or paint.finish("tooth", paint.tooth))) for l, h in mouthful(base, seed=9, missing=3)],
        pair(sc.subdivided(bodice, 1, "bodice"), 4200, paint.finish("cotton", paint.soaked, color=dress_c, repeat=0.12, grime=1.1), 1.0),
        pair(sc.subdivided(skirt, 1, "skirt"), 5200, bpy.data.materials["cotton"], 1.4),
        pair(sc.subdivided(card, 1, "cardigan"), 6200, paint.finish("wool", paint.soaked, color=wool, repeat=0.09, rough=0.8, grime=1.1), 1.2),
        (ribs_l, dress(ribs_h, paint.finish("bone", paint.bone))), pair(hollow, 420, paint.finish("meat", paint.meat))] + pairs
    cl, ch = colony("shells", card, lambda V, N: ss(np.linalg.norm(V - [0.12, neck_y - 0.05, 0.05], axis=1) + 0.03 * fbm(V, 24.0, 4, 3), 0.075, 0.015), 60, (0.012, 0.026), 9)
    bind(cl, card)
    pairs.append((cl, dress(ch, shells_mat())))
    fy = m[1] - 0.05

    def weight(o, C):
        n = sc.plain(o.name)
        k = {"body": 1.45, "skirt": 0.75, "cardigan": 0.9, "bodice": 1.0, "eel": 1.5, "ribs": 1.5, "cavity": 1.2, "teeth_up": 5.0, "teeth_lo": 5.0}.get(n, 0.8)
        return k * np.where((C[:, 1] > fy) & (n == "body"), 3.2, 1.0)
    return pairs, weight, [a for a in base.anchors if a.name.startswith(("drip", "weed", "hair"))], kept_of(base)


def pieter(base):
    """Pieter, who kept bees on a houseboat, in the jersey his sister knitted. Swollen until the seams went;
    his right arm is down to the bones from the elbow, and the crayfish haven't finished."""
    nj = len(base.joints)
    P = {p.name: p for p in base.parts}
    anc = {a.name: a.pos + base.joints[a.joint] for a in base.anchors}
    jt = {n: base.joints[i] for n, i in J.items()}
    ob = {n: sc.welded(P[n], nj) for n in ("body", "jeans", "sweater", "belt", "shoe_l", "shoe_r")}
    waist, neck_y, wrist_y = jt["pelvis"][1] + 0.02, jt["neck"][1], jt["wri_l"][1]
    m = face_of(base)["mouth"]
    j0, s0 = coords(ob["jeans"].data), None
    jeans = sc.hang(ob["jeans"], lambda V: ss(V[:, 1], waist - 0.05, waist - 0.02), extra=0.085, across=0.05, bend=0.22)
    creases(jeans, trouser_pulls(jt, 1.0), 31)
    arm = lambda V: np.abs(V[:, 0]) > 0.2
    belly = anc["guts"]
    jersey = sc.hang(ob["sweater"], lambda V: np.maximum(ss(V[:, 1], neck_y - 0.05, neck_y - 0.01), 0.6 * arm(V) * ss(V[:, 1], wrist_y + 0.07, wrist_y + 0.04)), extra=0.07, across=0.04, bend=0.3)
    creases(jersey, shirt_pulls(jt, belly, 0.9), 33)
    sc.keep_clear(jersey, jeans, 0.005)
    el, wr = jt["elb_r"], jt["wri_r"]
    # the right sleeve gone from the elbow; the belly burst open under the hem
    follows = sc.weights_of(jersey, nj)      # (which cloth is sleeve: what hangs on the arm's bones, not what is near them)
    of_arm = follows[:, [J["sho_r"], J["elb_r"], J["wri_r"], *range(max(J.values()) + 1, nj)]].sum(1)
    cloth_at = tree(coords(jersey.data))
    on_arm = lambda V: (of_arm[nearest(cloth_at, V)] > 0.5) & (V[:, 0] > 0)
    sleeve = sc.tear(jersey, lambda V: np.where(on_arm(V), el[1] + 0.035 - V[:, 1], -1.0), 0.03, 14)   # (the sleeve, not the flank beside it)
    sc.drop(sleeve)
    c = belly + np.array([-0.012, 0.045, 0.0])
    SV = coords(jersey.data)
    c[2] = SV[(np.abs(SV[:, 0] - c[0]) < 0.03) & (np.abs(SV[:, 1] - c[1]) < 0.04)][:, 2].min() + 0.012
    burst = lambda V: np.where(V[:, 2] < c[2] + 0.14, 1 - np.sqrt(((V[:, 0] - c[0] - 0.12 * (V[:, 1] - c[1])) / 0.078) ** 2 + ((V[:, 1] - c[1]) / 0.13) ** 2), -1) * 0.078
    piece = sc.tear(jersey, burst, 0.02, 15)
    hollow = cavity(piece, 0.06)
    sc.open_skin(ob["body"], burst)
    gl, gh = guts(c + np.array([0, -0.02, 0.012]), 0.066, 0.17, 0.052, seed=12, radius=0.0165)
    bind(gl, jeans)
    # flesh
    craters = [((0.045, m[1] + 0.045, m[2] + 0.018), 0.03, 0.014, 1.25), ((-0.045, m[1] + 0.1, m[2] + 0.02), 0.018, 0.006, 1.0), ((0.0, m[1] - 0.085, m[2] + 0.05), 0.026, 0.01, 1.0)]
    a, b = el + (wr - el) * 0.1, wr
    high = sc.subdivided(ob["body"], 3, "body_high")
    drowned_flesh(high, base, craters, True, veins=1.1, seed=13)
    flay(high, a, b, 0.62, True)
    at = scalp_of(high, base, 13)
    attr(high.data, "scalp", at)
    wet = plastered(high, at, jt["head"] + np.array([0, 0.17, 0.01]), 520, (0.05, 0.12), 0.0008, seed=14)
    low = drowned_flesh(ob["body"], base, craters, False, seed=13)
    flay(low, a, b, 0.62, False)
    low.name = "body"
    low["reach"] = 0.7
    (bl, bh), (sl, sh) = limb_bones(el + (wr - el) * 0.02, wr + (wr - el) * 0.02, seed=5)
    ax = wr - el
    knob = lambda t, g: 1 + 0.16 * math.sin(3 * g + t * 6) + 0.1 * math.sin(7 * g + t * 17) + 0.06 * math.sin(13 * g + 40 * t)
    stump = lambda n, s, f: join([tube("stump", curve([el - ax * 0.32, el - ax * 0.1, el + ax * 0.08, el + ax * 0.3], n), np.interp(np.linspace(0, 1, n), [0, 0.4, 0.75, 1], [0.046, 0.043, 0.026, 0.007]), s, f),
                                  tube("stump", curve([wr + ax * 0.07, wr - ax * 0.03, wr - ax * 0.17], n), np.interp(np.linspace(0, 1, n), [0, 0.35, 1], [0.024, 0.02, 0.006]), s, f)], "stump")
    tl, th = stump(9, 9, None), stump(150, 70, knob)
    for o in (bl, sl, tl):
        g = o.vertex_groups.new(name=f"j{J['elb_r']}")
        g.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
        k = np.argmin(np.linalg.norm(P["body"].pos - (el + wr) / 2, axis=1))
        attr(o.data, "region", np.full(len(o.data.vertices), float(P["body"].region[k])))
    # crayfish: on the cheek he has left, on the shoulder, at the hole in his belly, on the bare arm
    red = paint.finish("crayfish", paint.crayfish)
    fish = []
    for (near, host, ahead, size, seed) in (((0.075, m[1] + 0.03, m[2] + 0.03), low, (-0.55, 0.5, -0.5), 0.062, 1), ((-0.14, neck_y - 0.03, -0.03), jersey, (0.8, 0.4, -0.3), 0.085, 2),
                                            (tuple(c + [0.075, 0.05, 0.0]), jersey, (-0.8, -0.6, 0.0), 0.07, 3), (tuple(jt["sho_r"] + [0.045, -0.12, 0.02]), jersey, (0.0, -1.0, -0.2), 0.08, 4)):
        p, nn = surface_point(host, near)
        lo, hi = crayfish(p + nn * 0.001, ahead, nn, size, seed)
        joint = J["head"] if seed == 1 else None
        if joint is not None:
            g = lo.vertex_groups.new(name=f"j{joint}")
            g.add(list(range(len(lo.data.vertices))), 1.0, "REPLACE")
            attr(lo.data, "region", np.full(len(lo.data.vertices), float(np.round(P["teeth_up"].region[0]))))
        else:
            bind(lo, host)
        lo.name = f"crayfish{seed}"
        fish.append((lo, dress(hi, red)))
    follow(ob["belt"], j0, coords(jeans.data)[nearest(tree(coords(jeans.data)), j0)])
    splash(jersey, [(c, 0.15), (np.array([0, m[1] - 0.17, -0.12]), 0.09), (np.array([el[0], el[1] + 0.05, el[2]]), 0.075)], 17)
    splash(jeans, [(c - [0, 0.14, 0], 0.15)], 18)
    import recipe_survivor as him
    kd = him.knit_numbers(sc.subdivided(jersey, 1, "jersey"), jt, coords(jersey.data)[:, 1].min())
    kl = sc.lighter(kd, 8200)
    kl["reach"] = 1.2
    back = lambda V, N: ss(np.linalg.norm((V - [-0.05, neck_y - 0.13, 0.1]) * [1, 0.75, 1], axis=1) + 0.04 * fbm(V, 20.0, 5, 3), 0.12, 0.02) * (N[:, 2] > -0.2)
    cl, ch = colony("shells", jersey, back, 170, (0.013, 0.03), 15)
    bind(cl, jersey)
    tooth = paint.finish("tooth", paint.tooth)
    leather = paint.finish("leather", paint.leather, color=(0.05, 0.026, 0.014))
    pairs = [
        (low, two_paints(high, wet, (paint.finish("skin", paint.drowned_skin, tone=(0.225, 0.225, 0.178), rot=(0.07, 0.085, 0.045)), paint.finish("wet", paint.wet_hair, color=(0.05, 0.03, 0.015))))),
        *[(l, dress(h, tooth)) for l, h in mouthful(base, seed=15, missing=6)],
        (kl, dress(kd, paint.finish("jersey", him.drowned_knit))),
        pair(sc.subdivided(jeans, 1, "jeans"), 5400, paint.finish("denim", paint.soaked, color=(0.045, 0.06, 0.088), repeat=0.1, rough=0.7, grime=1.1), 1.2),
        pair(sc.subdivided(ob["belt"], 2, "belt"), 300, leather), pair(sc.subdivided(ob["shoe_l"], 2, "shoe_l"), 850, leather), pair(sc.subdivided(ob["shoe_r"], 2, "shoe_r"), 850, leather),
        (gl, dress(gh, paint.finish("bowel", paint.bowel))), pair(hollow, 520, paint.finish("meat", paint.meat)),
        (bl, dress(bh, paint.finish("bone", paint.bone))), (sl, dress(sh, bpy.data.materials["meat"])), (tl, dress(th, bpy.data.materials["meat"])), (cl, dress(ch, shells_mat())), *fish]
    fy = m[1] - 0.05

    def weight(o, C):
        n = sc.plain(o.name)
        k = {"body": 1.5, "jersey": 1.1, "jeans": 0.7, "guts": 1.4, "bones": 1.4, "cords": 0.9, "cavity": 1.1, "teeth_up": 5.0, "teeth_lo": 5.0, "crayfish1": 1.3}.get(n, 0.8)
        return k * np.where((C[:, 1] > fy) & (n == "body"), 3.4, 1.0)
    return pairs, weight, [a for a in base.anchors if a.name.startswith(("drip", "weed"))], kept_of(base)


RECIPES = {"office_worker": office_worker, "woman_dress": woman_dress, "pieter": pieter}
