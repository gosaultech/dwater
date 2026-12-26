# damned_waters/tools/characters/recipe_survivor.py
"""Purpose: him. Dressed for a city under water and made of real things: a storm shell with taped seams,
a fine cream roll-neck, canvas work trousers bloused into laced boots with rubber feet, fingerless gloves, a
webbing harness carrying a ripstop pack laced with bungee and a coil of rope, a torch on his chest. Skin with pores, a
goatee of hairs, a scalp parted where each loc is rooted (the locs themselves hang and swing: the engine).

ELI5: a costume department's rail: pattern, stitching, then a week of weather on it.
"""
import math

import bpy
import numpy as np

import paint
import recipes as r
import sculpt as sc
from sculpt import attr, coords, fbm, normals, set_coords, ss, vnoise

FINGERS = ("thumb", "index", "middle", "ring", "little")


# ── Paint ────────────────────────────────────────────────────────────────────────
def waterline(n, col, rough, at=0.63):
    """Everything under the flood's height is soaked, silted along the edge; above it, only rained on."""
    edge = n.add(at, n.mul(n.sub(n.noise(6.0, 5.0), 0.5), 0.13))
    wet = n.ss(n.sub(edge, n.z), -0.012, 0.03)
    col = n.mix(col, n.mix(col, (0.5, 0.48, 0.44), 1.0, "MULTIPLY"), wet)
    line = n.mul(n.ss(n.sub(edge, n.z), -0.03, 0.0), n.ss(n.sub(edge, n.z), 0.07, 0.0))
    col = n.mix(col, (0.13, 0.108, 0.075), n.mul(n.mul(line, n.ss(n.noise(35.0, 6.0), 0.35, 0.6)), 0.6))
    return col, n.sub(rough, n.mul(wet, 0.26)), wet


def cloth(n, color, weave="rough_linen", repeat=0.12, rough=0.62, thick=0.0008, worn=0.6, dirt=0.6, seam=True, contrast=0.35, wetline=True, coat=0.0):
    w = n.grey(n.wrapped(weave, repeat))
    col = n.mix([c * (1 - 0.4 * contrast) for c in color], [min(1.0, c * (1 + 0.35 * contrast)) for c in color], n.ss(w, 0.25, 0.8))
    col = n.mix(col, n.mix(col, (0.72, 0.72, 0.74), 1.0, "MULTIPLY"), n.ss(n.noise(7.0, 6.0), 0.4, 0.7))
    h = w
    if seam:
        s = n.attr("seam")
        stitch = n.mul(n.attr("stitch"), n.ss(n.math("SINE", n.mul(n.add(n.add(n.z, n.x()), n.attr("run")), 1500.0)), -0.2, 0.3))
        col = n.mix(col, n.mix(col, (0.42, 0.42, 0.42), 1.0, "MULTIPLY"), n.mul(s, 0.8))
        col = n.mix(col, [min(1.0, c * 1.9 + 0.02) for c in color], n.mul(stitch, 0.7))
        h = n.sub(n.add(h, n.mul(stitch, 1.2)), n.mul(s, 3.0))
    rub = n.mul(n.edges(0.004), n.ss(n.noise(45.0, 5.0), 0.36, 0.62))
    col = n.mix(col, [min(1.0, c * 2.1 + 0.03) for c in color], n.mul(rub, worn))
    fold = n.sub(1.0, n.occlusion(0.012, 10))
    mud = n.mul(n.add(n.mul(n.ss(fold, 0.15, 0.6), 0.7), n.mul(n.ss(n.sub(0.95, n.z), 0.0, 0.7), 0.8)), n.ss(n.noise(16.0, 7.0), 0.45, 0.66))
    col = n.mix(col, (0.095, 0.078, 0.054), n.mul(mud, dirt))
    rgh = n.add(n.sub(rough, n.mul(n.ss(n.noise(9.0, 6.0), 0.45, 0.62), 0.16 + coat)), n.mul(mud, 0.2))
    if wetline:
        col, rgh, _ = waterline(n, col, rgh)
    return dict(color=col, rough=rgh, normal=n.bump(h, 0.35, thick))


def knit(n, color=(0.36, 0.315, 0.235)):
    """Stitches, really: each column a chain of Vs, from the numbers the pattern left (kx round, ky up)."""
    fx = n.math("FRACT", n.mul(n.attr("kx"), 1 / 0.0088))
    cx = n.math("ABSOLUTE", n.sub(n.mul(fx, 2.0), 1.0))
    cy = n.math("FRACT", n.add(n.mul(n.attr("ky"), 1 / 0.0078), n.mul(cx, 0.75)))
    loop = n.mul(n.math("SINE", n.mul(cy, math.pi)), n.math("SQRT", n.math("MAXIMUM", n.sub(1.02, n.mul(n.sub(n.mul(cx, 2.0), 1.0), n.sub(n.mul(cx, 2.0), 1.0))), 0.0)))
    fuzz = n.noise(700.0, 4.0)
    col = n.mix([c * 0.38 for c in color], color, n.ss(loop, 0.05, 0.6))
    col = n.mix(col, [min(1, c * 1.25) for c in color], n.mul(n.ss(fuzz, 0.45, 0.7), 0.4))
    col = n.mix(col, [c * 0.62 for c in color], n.mul(n.ss(n.noise(5.0, 6.0), 0.45, 0.68), 0.8))
    col = n.mix(col, (0.085, 0.066, 0.042), n.mul(n.ss(n.noise(8.0, 7.0, rough=0.65), 0.54, 0.7), 0.7))
    col = n.mix(col, n.mix(col, (0.45, 0.42, 0.38), 1.0, "MULTIPLY"), n.ss(n.occlusion(0.02, 10), 0.8, 0.3))
    return dict(color=col, rough=0.88, normal=n.bump(n.add(loop, n.mul(fuzz, 0.2)), 0.9, 0.0022))


def fine_knit(n, color=(0.36, 0.315, 0.235)):
    """Fine merino, cream: smooth, close, its stitches only a grain, a little bloom where light grazes it."""
    fx = n.math("FRACT", n.mul(n.attr("kx"), 1 / 0.0034))
    cx = n.math("ABSOLUTE", n.sub(n.mul(fx, 2.0), 1.0))
    loop = n.math("SINE", n.mul(n.add(n.mul(n.attr("ky"), 1 / 0.003), n.mul(cx, 0.7)), 2 * math.pi))
    col = n.mix([c * 0.8 for c in color], [c * 1.16 for c in color], n.ss(n.add(n.mul(loop, 0.25), n.noise(30.0, 5.0)), 0.3, 0.75))
    col = n.mix(col, [c * 0.6 for c in color], n.mul(n.ss(n.noise(5.0, 6.0), 0.46, 0.7), 0.6))                       # damp
    col = n.mix(col, (0.06, 0.046, 0.032), n.mul(n.ss(n.noise(8.0, 7.0, rough=0.65), 0.6, 0.74), 0.4))
    col = n.mix(col, n.mix(col, (0.4, 0.36, 0.36), 1.0, "MULTIPLY"), n.ss(n.occlusion(0.008, 10), 0.75, 0.3))
    return dict(color=col, rough=0.78, normal=n.bump(n.add(n.mul(loop, 0.5), n.mul(n.noise(600.0, 3.0), 0.35)), 0.3, 0.0007))


def drowned_knit(n):
    """The same stitches after a month in the canal: felted, silted, bled through."""
    d = knit(n, (0.085, 0.032, 0.028))
    col = n.mix(d["color"], (0.05, 0.043, 0.03), n.mul(n.ss(n.sub(1.3, n.add(n.z, n.mul(n.noise(4.0, 5.0), 0.4))), 0.0, 0.5), n.ss(n.noise(10.0, 7.0, rough=0.66), 0.34, 0.58)))
    col = n.mix(col, (0.035, 0.055, 0.018), n.mul(n.mul(n.ss(n.noise(6.0, 7.0), 0.55, 0.7), n.ss(n.noise(70.0, 4.0), 0.4, 0.62)), 0.7))
    blood = n.attr("blood")
    col = n.mix(col, n.mix((0.03, 0.0055, 0.0045), (0.011, 0.005, 0.0045), n.noise(18.0, 6.0)), n.mul(blood, 0.9))
    d.update(color=col, rough=n.sub(n.sub(0.8, n.mul(n.ss(n.noise(8.0, 5.0), 0.45, 0.65), 0.25)), n.mul(blood, 0.25)))
    return d


def ripstop(n, color=(0.0165, 0.0305, 0.0195)):
    """Laminated ripstop, forest green: a hard shine over a fine grid of thicker threads, crumpled, scuffed
    dull at its corners, silt dried in the creases and up from the bottom."""
    line = lambda v: n.ss(n.math("ABSOLUTE", n.sub(n.math("FRACT", n.mul(v, 1 / 0.0062)), 0.5)), 0.4, 0.47)
    grid = n.math("MAXIMUM", line(n.x()), line(n.z))
    c = n.mix([x * 0.72 for x in color], [x * 1.25 for x in color], n.ss(n.noise(5.0, 5.0), 0.35, 0.7))
    c = n.mix(c, [x * 1.7 for x in color], n.mul(grid, 0.45))
    crease = n.ss(n.math("ABSOLUTE", n.sub(n.noise(13.0, 7.0, rough=0.6), 0.5)), 0.012, 0.0)
    c = n.mix(c, [min(1, x * 2.6 + 0.012) for x in color], n.mul(crease, 0.35))
    rub = n.mul(n.edges(0.007), n.ss(n.noise(50.0, 5.0), 0.38, 0.6))
    c = n.mix(c, (0.075, 0.095, 0.075), n.mul(rub, 0.6))
    c = n.mix(c, n.mix(c, (0.3, 0.3, 0.3), 1.0, "MULTIPLY"), n.mul(n.attr("seam"), 0.8))
    mud = n.mul(n.add(n.ss(n.sub(1.2, n.z), 0.0, 0.22), n.mul(n.ss(n.occlusion(0.025, 10), 0.75, 0.3), 0.8)), n.ss(n.noise(15.0, 7.0), 0.42, 0.63))
    c = n.mix(c, (0.085, 0.07, 0.048), n.mul(mud, 0.75))
    rough = n.add(n.add(0.24, n.mul(n.noise(18.0, 5.0), 0.2)), n.add(n.mul(mud, 0.4), n.mul(rub, 0.25)))
    h = n.sub(n.add(n.mul(grid, 0.35), n.add(n.mul(crease, 0.4), n.mul(n.noise(24.0, 5.0), 0.9))), n.mul(n.attr("seam"), 1.2))
    return dict(color=c, rough=rough, normal=n.bump(h, 0.5, 0.0011))


def poncho(n):
    """Whatever is stuffed under the bungee, and the tarp rolled below: waxed cotton, coyote brown."""
    return cloth(n, (0.072, 0.056, 0.034), repeat=0.06, rough=0.66, worn=0.5, dirt=0.7, seam=False, wetline=False)


def webbing(n, color=(0.0085, 0.0094, 0.0086)):
    rib = n.math("SINE", n.mul(n.attr("run"), 2 * math.pi / 0.0052))
    col = n.mix([c * 0.75 for c in color], [c * 1.35 for c in color], n.ss(rib, -0.6, 0.7))
    col = n.mix(col, [min(1, c * 5) for c in color], n.mul(n.mul(n.edges(0.003), n.ss(n.noise(40.0, 4.0), 0.4, 0.6)), 0.6))
    col = n.mix(col, (0.06, 0.051, 0.037), n.mul(n.ss(n.noise(18.0, 6.0), 0.55, 0.72), 0.35))
    return dict(color=col, rough=0.62, normal=n.bump(rib, 0.6, 0.0007))


def rubber(n, color=(0.02, 0.0205, 0.021)):
    col = n.mix(color, [c * 2.6 for c in color], n.mul(n.edges(0.004), 0.7))
    mud = n.mul(n.ss(n.noise(12.0, 7.0), 0.4, 0.6), n.add(0.35, n.mul(n.ss(n.occlusion(0.02, 8), 0.85, 0.35), 0.65)))
    col = n.mix(col, (0.11, 0.092, 0.064), n.mul(mud, 0.8))
    return dict(color=col, rough=n.add(0.32, n.mul(mud, 0.4)), normal=n.bump(n.noise(60.0, 5.0), 0.12, 0.001))


def living_skin(n, tone=(0.125, 0.06, 0.036)):
    broad, mid, fine = n.noise(9.0, 5.0), n.noise(30.0, 6.0), n.noise(170.0, 5.0)
    col = n.mix([c * 0.74 for c in tone], [c * 1.22 for c in tone], n.ss(n.add(n.mul(broad, 0.6), n.mul(mid, 0.4)), 0.32, 0.68))
    col = n.mix(col, (0.15, 0.052, 0.034), n.mul(n.attr("warm"), 0.55))                    # blood near the surface: nose, cheeks, ears, knuckles
    col = n.mix(col, (0.045, 0.021, 0.016), n.mul(n.attr("dark"), 0.62))                   # round the eyes, the creases
    col = n.mix(col, n.mix((0.13, 0.05, 0.043), (0.085, 0.032, 0.028), n.noise(80.0, 4.0)), n.mul(n.attr("lip"), 0.85))
    col = n.mix(col, (0.32, 0.18, 0.125), n.mul(n.attr("palm"), 0.8))
    col = n.mix(col, (0.3, 0.19, 0.15), n.mul(n.attr("nail"), 0.75))
    col = n.mix(col, [c * 0.5 for c in tone], n.mul(n.ss(fine, 0.66, 0.78), 0.4))          # freckles and marks
    stub = n.mul(n.attr("stubble"), n.ss(n.noise(1500.0, 2.0), 0.5, 0.62))
    col = n.mix(col, (0.008, 0.006, 0.005), n.mul(stub, 0.8))
    scalp = n.attr("scalp")
    col = n.mix(col, (0.01, 0.0075, 0.006), n.mul(scalp, n.add(0.93, n.mul(n.ss(n.noise(900.0, 3.0), 0.35, 0.6), 0.07))))
    col = n.mix(col, (0.013, 0.0095, 0.008), n.mul(n.attr("beard"), 0.8))                 # (under the hairs of brow and beard, their shade)
    cut = n.attr("wound")
    col = n.mix(col, (0.15, 0.018, 0.012), n.ss(cut, 0.1, 0.5))
    col = n.mix(col, (0.035, 0.006, 0.005), n.mul(n.attr("blood"), 0.88))
    hollow = n.sub(1.0, n.occlusion(0.008, 10))
    col = n.mix(col, (0.05, 0.028, 0.018), n.mul(n.ss(hollow, 0.2, 0.7), 0.5))
    dirt = n.mul(n.ss(n.noise(11.0, 7.0, rough=0.65), 0.55, 0.7), n.ss(n.noise(55.0, 5.0), 0.35, 0.6))
    col = n.mix(col, (0.075, 0.06, 0.042), n.mul(dirt, 0.6))
    oil = n.attr("oil")
    rough = n.add(n.sub(n.add(0.45, n.mul(mid, 0.12)), n.mul(oil, 0.15)), n.mul(dirt, 0.2))
    rough = n.sub(rough, n.mul(n.attr("lip"), 0.08))
    d, _ = n.cell(720.0, vec=n.warp(300.0, 0.0012))
    pores = n.add(n.mul(n.ss(d, 0.0, 0.42), 0.9), n.mul(n.noise(420.0, 5.0), 0.6))
    under = n.ss(scalp, 0.15, 0.5)      # beneath his locs it is hair, not skin: matt, black, no light coming through it
    col = n.mix(col, (0.0085, 0.0068, 0.006), under)
    return dict(color=col, rough=n.add(n.mul(rough, n.sub(1.0, under)), n.mul(under, 0.86)), flesh=n.mul(0.5, n.sub(1.0, under)), normal=n.bump(pores, 0.42, 0.0007))


def hair(n, color=(0.012, 0.009, 0.007)):
    return dict(color=n.mix(color, [c * 3.0 for c in color], n.mul(n.noise(300.0, 3.0), 0.6)), rough=0.5, normal=None)


# ── Pieces ───────────────────────────────────────────────────────────────────────
def rigid(ob, joint, region=0):
    g = ob.vertex_groups.new(name=f"j{joint}")
    g.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    attr(ob.data, "region", np.full(len(ob.data.vertices), float(region)))
    return ob


class Surface:
    """A garment to lay things on: the nearest point of it, and which way it faces there."""

    def __init__(self, ob):
        self.V, self.N = coords(ob.data), normals(ob.data)
        self.t = r.tree(self.V)

    def at(self, p, lift=0.0):
        near = self.t.find_n(np.asarray(p, float), 5)
        w = np.array([1 / (x[2] + 2e-3) for x in near])
        w /= w.sum()
        k = [x[1] for x in near]
        nn = (self.N[k] * w[:, None]).sum(0)
        nn /= np.linalg.norm(nn)
        return (self.V[k] * w[:, None]).sum(0) + nn * lift, nn


def band(name, points, width, thick, host=None, lift=0.002, n=40, facing=None, dense=False):
    """Webbing: a flat strip along points, lying on a surface (or facing one way)."""
    P = r.curve(points, n)
    if host is not None:
        got = [host.at(p, lift) for p in P]
        P, U = np.array([g[0] for g in got]), np.array([g[1] for g in got])
        for _ in range(4):
            P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
            U[1:-1] = (U[:-2] + 2 * U[1:-1] + U[2:]) / 4
    else:
        U = np.tile(np.asarray(facing, float), (n, 1)) if np.ndim(facing) == 1 else np.array(facing)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    U = U - T * np.einsum("ij,ij->i", U, T)[:, None]
    U /= np.linalg.norm(U, axis=1, keepdims=True)
    S = np.cross(T, U)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    prof = [(-1, 0), (-1, 0.7), (-0.86, 1), (0.86, 1), (1, 0.7), (1, 0)]
    V, R = [], []
    for i in range(n):
        for a, b in prof:
            V.append(P[i] + S[i] * a * width / 2 + U[i] * b * thick)
            R.append(run[i])
    m = len(prof)
    F = [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for i in range(n - 1) for k in range(m)]
    F += [tuple(range(m))[::-1], tuple((n - 1) * m + k for k in range(m))]
    ob = sc.new_object(name, V, F)
    attr(ob.data, "run", R)
    return ob


def block(name, at, size, x=(1, 0, 0), y=(0, 1, 0), bevel=0.25, n=1):
    """A box with softened edges, its face lying along x and y."""
    import bmesh
    x, y = np.asarray(x, float), np.asarray(y, float)
    x = x / np.linalg.norm(x)
    y = y - x * (y @ x)
    y /= np.linalg.norm(y)
    z = np.cross(x, y)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    for v in bm.verts:
        v.co = (v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(size) * bevel * 2, segments=2, affect="EDGES", profile=0.5)
    V = np.array([v.co[:] for v in bm.verts])
    bm.faces.ensure_lookup_table()
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    W = np.asarray(at, float) + V[:, :1] * x + V[:, 1:2] * y + V[:, 2:] * z
    return sc.new_object(name, W, [f[::-1] for f in F] if np.linalg.det(np.stack([x, y, z])) < 0 else F)


def buckle(name, at, w, h, x, y):
    """A side-release buckle: the frame, the tongue, two prongs."""
    at, x, y = np.asarray(at, float), np.asarray(x, float), np.asarray(y, float)
    z = np.cross(x, y)
    z /= np.linalg.norm(z)
    return r.join([block(name, at, (w, h * 0.5, 0.0045), x, y), block(name, at + y * h * 0.75 + z * 0.0008, (w * 0.8, h * 0.3, 0.0036), x, y),
                   block(name, at + x * w * 0.86 - z * 0.0004, (w * 0.18, h * 0.62, 0.0036), x, y), block(name, at - x * w * 0.86 - z * 0.0004, (w * 0.18, h * 0.62, 0.0036), x, y)], name)


def roll_neck(name, ob, above, deep=0.034, thick=0.0022, dense=False):
    """The neck of a fine jersey: folded down once, flat and close, a clean edge at the top and another where
    the fold ends. Built on the garment's open edge above a height."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    V = coords(ob.data)
    rim = np.array(sorted({v.index for e in bm.edges if e.is_boundary for v in e.verts if V[v.index][1] > above}))
    bm.free()
    R, S = V[rim], Surface(ob)
    c = R.mean(0)
    n, m = (260, 60) if dense else (48, 7)
    t = np.linspace(-math.pi, math.pi, n, endpoint=False)
    ang = np.arctan2(R[:, 0] - c[0], R[:, 2] - c[2])
    o = np.argsort(ang)
    at = lambda v: np.interp(t, np.r_[ang[o] - 2 * math.pi, ang[o], ang[o] + 2 * math.pi], np.tile(v[o], 3))
    rad, top = at(np.hypot(R[:, 0] - c[0], R[:, 2] - c[2])), at(R[:, 1])
    for _ in range(n // 5):
        rad, top = (np.roll(rad, 1) + 2 * rad + np.roll(rad, -1)) / 4, (np.roll(top, 1) + 2 * top + np.roll(top, -1)) / 4
    # its outline from inside the neck, over the top edge, down the outside, and in under the fold's end
    prof = [(-0.6, 0.012), (-0.5, 0.002), (0.1, -0.0012), (0.75, 0.0)] + [(1.0, deep * k / (m - 1)) for k in range(1, m)] + [(0.45, deep + 0.0006), (-0.3, deep - 0.0004)]
    VV, KX, KY = [], [], []
    for i in range(n):
        d = np.array([math.sin(t[i]), 0, math.cos(t[i])])
        for f, down in prof:
            y = top[i] - down
            q, nn = S.at(np.array([c[0], 0, c[2]]) + d * (rad[i] + 0.1 * max(down, 0)) + [0, min(y, top[i] - 0.003), 0])
            q = np.array([q[0], y, q[2]]) if down < 0.006 else q
            rib = 0.00035 * math.sin(rad[i] * t[i] * 2 * math.pi / 0.0042) if dense and f > 0.7 else 0.0
            VV.append(q + nn * (thick * f + 0.0008 + rib))
            KX.append(rad[i] * (t[i] + math.pi))
            KY.append(down)
    k = len(prof)
    F = [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + j + 1, i * k + j + 1) for i in range(n) for j in range(k - 1)]
    out = sc.new_object(name, VV, F)
    import bmesh as bmm
    bm = bmm.new()
    bm.from_mesh(out.data)
    bmm.ops.recalc_face_normals(bm, faces=bm.faces)
    P = coords(out.data)
    bm.verts.ensure_lookup_table()
    j = int(np.argmax(P[:, 2]))
    if bm.verts[j].normal.y > 0:                              # (Blender's y is his back to front: the back of the neck must face backward)
        bmm.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(out.data)
    bm.free()
    attr(out.data, "kx", KX)
    attr(out.data, "ky", KY)
    return out


def knit_numbers(ob, jt, hem, sculpted=True, cables=True):
    """Where each point is in the knitting (metres round, metres up), then ribs and cables raised by it."""
    V, N = coords(ob.data), normals(ob.data)
    arm = (np.abs(V[:, 0]) > np.interp(V[:, 1], [jt["chest"][1] - 0.2, jt["sho_l"][1] - 0.06, jt["sho_l"][1] + 0.02], [0.185, 0.175, 0.2]))
    kx, ky = np.arctan2(V[:, 0], -V[:, 2] + 0.0) * 0.155, V[:, 1].copy()
    for s in "lr":
        a, b = jt[f"sho_{s}"], jt[f"wri_{s}"]
        ax = (b - a) / np.linalg.norm(b - a)
        side = np.cross(ax, [0, 0, 1.0])
        side /= np.linalg.norm(side)
        front = np.cross(side, ax)
        q = V - a
        on = arm & (np.sign(V[:, 0]) == np.sign(a[0]))
        kx = np.where(on, np.arctan2(q @ side, q @ front) * 0.052, kx)
        ky = np.where(on, q @ ax, ky)
    h = np.zeros(len(V))
    rib = np.zeros(len(V))
    rib = np.where(~arm, ss(V[:, 1], hem + 0.07, hem + 0.06), rib)
    cuff = np.minimum(np.abs(V[:, 1] - jt["wri_l"][1]), 9)
    rib = np.where(arm, ss(cuff, 0.085, 0.075), rib)
    h += (0.0013 * np.sin(kx * 2 * math.pi / 0.0125) if cables else 0.0004 * np.sin(kx * 2 * math.pi / 0.0045)) * rib
    period = 0.105   # a cable every hand's width: two ropes of stitches crossing over each other
    u = (np.mod(kx + period / 2, period) - period / 2) / 0.0155
    tw = ky * 2 * math.pi / 0.062
    a, b = np.sin(tw) * 0.62, -np.sin(tw) * 0.62
    ra = np.exp(-((u - a) / 0.42) ** 2) * (1 + 0.35 * np.cos(tw))
    rb = np.exp(-((u - b) / 0.42) ** 2) * (1 - 0.35 * np.cos(tw))
    h += (0.0034 * np.maximum(ra, rb) - 0.0012 * np.exp(-((np.abs(u) - 1.55) / 0.3) ** 2)) * (1 - rib) * cables
    if sculpted:
        set_coords(ob.data, V + N * h[:, None])
    attr(ob.data, "kx", kx)
    attr(ob.data, "ky", ky)
    return ob


def seams(ob, lines, width=0.0016, stitch=0.0052):
    """Mark where a garment is sewn: lines = fields (V) -> metres from the seam (inf where it isn't).
    'seam' is the groove, 'stitch' the thread either side of it."""
    V = coords(ob.data)
    s, t = np.zeros(len(V)), np.zeros(len(V))
    for f in lines:
        d = np.abs(f(V))
        s = np.maximum(s, np.exp(-(d / width) ** 2))
        t = np.maximum(t, np.exp(-((d - stitch) / 0.0011) ** 2))
    attr(ob.data, "seam", s)
    attr(ob.data, "stitch", t)
    N = normals(ob.data)
    set_coords(ob.data, V - N * (0.0012 * s)[:, None] + N * (0.0007 * np.exp(-((1 - s) * 3) ** 2) * (1 - s))[:, None])
    return ob


# ── The bag, the torch ───────────────────────────────────────────────────────────
class Pack:
    """An expedition pack, square and military: a glossy ripstop box with a pocket down its face, webbing
    loops up either side of that, a bungee laced between them, webbing rows on its flanks."""
    W, D, H = 0.15, 0.08, 0.47
    LOOPS = 0.076                                             # how far out from the middle the webbing runs
    BULGE = (0.064, 0.088, 0.036)                             # what's stuffed under the bungee: half width, half height, depth
    ACROSS = [0.15, 0.27, 0.39, 0.51, 0.63, 0.75]             # the heights (of its own) the bungee crosses at

    def __init__(self, at):
        self.c = np.array([at[0], at[1] - 0.29, at[2] + self.D + 0.02])       # the middle of its base

    def body(self, dense):
        nu, nv = (300, 230) if dense else (44, 26)
        V, S, F = [], [], []
        c, w, d, h = self.c, self.W, self.D, self.H
        for j in range(nv + 1):
            t = j / nv
            low, top = min(1.0, 0.8 + 0.2 * (t / 0.07) ** 0.5) if t < 0.07 else 1.0, max(0.0, (t - 0.86) / 0.14)
            dome = math.sqrt(max(0.0, 1 - top ** 2.4))
            y = c[1] + h * t
            for i in range(nu):
                a = 2 * math.pi * i / nu
                x = math.copysign(abs(math.cos(a)) ** 0.46, math.cos(a)) * w * low * (0.9 + 0.1 * dome) * (1 if top < 1 else 0.9)
                z = math.copysign(abs(math.sin(a)) ** 0.46, math.sin(a)) * d * low * (0.38 + 0.62 * dome)
                front, side = math.sin(a) > 0.25, abs(math.cos(a)) > 0.8
                pocket = min(1.0, max(0.0, (0.118 - abs(x)) / 0.02)) * min(1.0, max(0.0, (0.7 - t) / 0.03)) * min(1.0, max(0.0, (t - 0.05) / 0.04)) if front else 0.0
                z += 0.02 * pocket * pocket * (3 - 2 * pocket)
                bottle = min(1.0, max(0.0, (0.36 - t) / 0.02)) * min(1.0, max(0.0, (t - 0.04) / 0.03)) if side else 0.0
                x += math.copysign(0.009 * bottle, x)
                V.append((c[0] + x, y, c[2] + z))
                lid = math.exp(-((t - 0.845) / 0.0035) ** 2)
                zip_ = math.exp(-((t - 0.7) / 0.0032) ** 2) * (abs(x) < 0.112) * front
                S.append(max(lid, zip_, math.exp(-((t - 0.36) / 0.003) ** 2) * side, math.exp(-((t - 0.05) / 0.003) ** 2)))
        F = [(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(nv) for i in range(nu)]
        F += [tuple(range(nu)), tuple(nv * nu + i for i in range(nu))[::-1]]
        ob = sc.new_object("bag" + ("_high" if dense else ""), V, F)
        P, N = coords(ob.data), normals(ob.data)
        t = (P[:, 1] - c[1]) / h
        lump = 0.005 * fbm(P, 8.0, 4, 2)
        if dense:   # packed full, so mostly taut: pulls at the corners, slack above the pocket
            lump = lump + 0.002 * (1 - 3 * np.abs(fbm(P * [1, 1.5, 1], 17.0, 8, 4))).clip(-0.5, 1) + 0.0022 * np.sin(P[:, 1] * 95 + 4 * fbm(P, 9.0, 3, 2)) * ss(t, 0.7, 0.78) * ss(t, 0.95, 0.84)
        set_coords(ob.data, P + N * lump[:, None])
        attr(ob.data, "seam", S)
        return ob

    def face(self, x, t):
        """How far back its face is at x (from the middle), t (of its height), whatever is under the bungee included."""
        pocket = np.clip((0.118 - abs(x)) / 0.02, 0, 1) * np.clip((0.7 - t) / 0.03, 0, 1) * np.clip((t - 0.05) / 0.04, 0, 1)
        z = self.D * (1 - (abs(x) / self.W) ** 6) ** 0.17 + 0.02 * pocket * pocket * (3 - 2 * pocket)
        bw, bh, bd = self.BULGE
        u, v = abs(x) / bw, abs((t - 0.45) * self.H) / bh
        return z, bd * (max(0.0, 1 - u ** 3) * max(0.0, 1 - v ** 3)) ** 0.55

    def spot(self, x, t, off=0.0, over=False):
        z, stuffed = self.face(x, t)
        return np.array([self.c[0] + x, self.c[1] + self.H * t, self.c[2] + z + off + (stuffed if over else 0.0)])

    def stuffed(self, dense):
        """The poncho pushed under the bungee: a soft bundle, the cords biting into it."""
        n, m = (150, 170) if dense else (12, 14)
        bw, bh, bd = self.BULGE
        V = []
        for j in range(m + 1):
            for i in range(n + 1):
                x, y = (i / n * 2 - 1) * bw, (j / m * 2 - 1) * bh
                t = 0.45 + y / self.H
                V.append(self.spot(x, t, -0.004, True))
        F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
        ob = sc.new_object("poncho" + ("_high" if dense else ""), V, F)
        P, N = coords(ob.data), normals(ob.data)
        if dense:
            fold = 0.0065 * np.sin(P[:, 1] * 150 + 5 * fbm(P, 11.0, 6, 3)) + 0.004 * (1 - 3 * np.abs(fbm(P, 26.0, 9, 3)))
            cord = np.min([r.seg(P, a, b)[0] for a, b in self.cords()], axis=0)
            set_coords(ob.data, P + N * (fold * ss(cord, 0.0, 0.014) - 0.0055 * np.exp(-(cord / 0.006) ** 2))[:, None])
        return ob

    def cords(self):
        return [(self.spot(s * self.LOOPS, a, 0.004, True), self.spot(-s * self.LOOPS, b, 0.004, True)) for a, b in zip(self.ACROSS, self.ACROSS[1:]) for s in (-1, 1)]

    def bungee(self, dense):
        """Shock cord from loop to loop, crossing over itself all the way up, a cord lock at the top."""
        out = []
        weave = (lambda t, g: 1 + 0.09 * math.sin(6 * g + t * 260) * math.sin(6 * g - t * 260)) if dense else None
        for k, (a, b) in enumerate(zip(self.ACROSS, self.ACROSS[1:])):
            for s in (-1, 1):
                pts = []
                for u in np.linspace(0, 1, 13):
                    x, t = s * self.LOOPS * (1 - 2 * u), a + (b - a) * u
                    pts.append(self.spot(x, t, 0.0035 + (0.0045 if s > 0 else 0.0) * math.exp(-((u - 0.5) / 0.12) ** 2), True))
                out.append(r.tube("cord", r.curve(pts, 110 if dense else 13), 0.0027, 16 if dense else 6, weave))
        for s in (-1, 1):   # up from the top loops to the lock, and the end hanging from it
            top = self.ACROSS[-1]
            pts = [self.spot(s * self.LOOPS, top, 0.004), self.spot(s * 0.045, top + 0.035, 0.005), self.spot(s * 0.006, top + 0.055, 0.007), self.spot(s * 0.007, top + 0.01, 0.012), self.spot(s * 0.013, top - 0.05, 0.016)]
            out.append(r.tube("cord", r.curve(pts, 90 if dense else 12), 0.0027, 16 if dense else 6, weave))
        return r.join(out, "bungee" + ("_high" if dense else ""))

    def webs(self, dense):
        """The loops up its face, three rows round each flank, the haul handle, the straps of the roll below."""
        out = []
        n = 420 if dense else 72
        for s in (-1, 1):
            t = np.linspace(0.06, 0.985, n)
            lift = 0.0014 + 0.0042 * np.abs(np.sin(math.pi * (t - 0.09) / 0.06)) ** 0.7 * (t < 0.8)
            P = np.array([self.spot(s * self.LOOPS, min(q, 0.86), l) for q, l in zip(t, lift)])
            over = np.clip((t - 0.86) / 0.125, 0, 1)                 # over the shoulder of the lid
            P[:, 1] = self.c[1] + self.H * (np.minimum(t, 0.86) + 0.135 * np.sin(over * math.pi / 2))
            P[:, 2] -= 0.062 * (1 - np.cos(over * math.pi / 2))
            up = np.stack([0 * t, np.sin(over * math.pi / 2), np.cos(over * math.pi / 2)], 1)
            out.append(band("loops", P, 0.02, 0.0018, None, 0, n, up))
            for y in (0.44, 0.56, 0.68):
                a = np.linspace(0.42, 2.72, 11)
                ring = np.array([(self.c[0] + s * math.copysign(abs(math.sin(q)) ** 0.46, math.sin(q)) * (self.W + 0.0015), self.c[1] + self.H * y, self.c[2] + math.copysign(abs(math.cos(q)) ** 0.46, math.cos(q)) * (self.D + 0.0015)) for q in a])
                m = 130 if dense else 14
                f = r.curve(np.array([(s * math.sin(q), 0, math.cos(q)) for q in a]), m)
                out.append(band("row", ring, 0.024, 0.0018, None, 0, m, f / np.linalg.norm(f, axis=1, keepdims=True)))
        top = self.c + [0, self.H, 0]
        out.append(band("handle", [top + [-0.05, -0.006, -0.03], top + [-0.036, 0.022, -0.026], top + [0, 0.03, -0.024], top + [0.036, 0.022, -0.026], top + [0.05, -0.006, -0.03]], 0.024, 0.0032, None, 0, 90 if dense else 12, (0, 0.5, 1)))
        for s in (-1, 1):
            a = np.linspace(-2.2, 2.2, 13)
            q = self.roll_at()
            ring = np.array([q + [s * 0.085, 0.0405 * math.cos(v) * 1.0, 0.0405 * math.sin(v)] for v in np.linspace(0, 2 * math.pi, 15)])
            m = 130 if dense else 18
            f = np.array([(0, math.cos(v), math.sin(v)) for v in np.linspace(0, 2 * math.pi, m)])
            out.append(band("lash", ring, 0.02, 0.0024, None, 0, m, f))
            out.append(band("hang", [q + [s * 0.085, 0.036, 0.018], self.spot(s * 0.085, 0.03, 0.002)], 0.02, 0.0022, None, 0, 30 if dense else 4, (0, 0.2, 1)))
        return r.join(out, "webs" + ("_high" if dense else ""))

    def roll_at(self):
        return self.c + np.array([0, -0.036, 0.012])

    def roll(self, dense):
        """A tarp rolled tight and slung under the base."""
        q, half = self.roll_at(), 0.145
        n, m = (170, 130) if dense else (12, 16)
        V = []
        for i in range(n + 1):
            u = i / n * 2 - 1
            for j in range(m):
                a = 2 * math.pi * j / m
                rr = 0.037 * (1 - 0.1 * abs(u) ** 8) + 0.0022 * ((a / (2 * math.pi) + 0.2) % 1) - 0.0045 * (math.exp(-((abs(u) * half - 0.085) / 0.012) ** 2))
                if dense:
                    rr += 0.0014 * math.sin(5 * a + 26 * u) + 0.0011 * math.sin(3 * a - 41 * u)
                V.append(q + [u * half, rr * math.sin(a), rr * math.cos(a)])
        F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)]
        ends = []
        for i, sg in ((0, 1), (n, -1)):                        # its ends: the spiral it was rolled in
            b = len(V)
            rings = 26 if dense else 3
            for k in range(1, rings + 1):
                f = 1 - k / (rings + 0.6)
                for j in range(m):
                    a = 2 * math.pi * j / m
                    dip = 0.004 * abs(math.sin(math.pi * (f * 6 + a / (2 * math.pi)))) if dense else 0.0
                    V.append(q + [(-1 if i == 0 else 1) * (half - 0.002 - dip), 0.036 * f * math.sin(a), 0.036 * f * math.cos(a)])
            prev = [i * m + j for j in range(m)]
            for k in range(rings):
                cur = [b + k * m + j for j in range(m)]
                ends += [(prev[j], cur[j], cur[(j + 1) % m], prev[(j + 1) % m])[::sg] for j in range(m)]
                prev = cur
            ends.append(tuple(prev)[::-sg])
        return sc.new_object("tarp" + ("_high" if dense else ""), V, F + ends)

    def hardware(self):
        out = [buckle("buckle", self.spot(s * self.LOOPS, 0.8, 0.006), 0.0145, 0.017, (1, 0, 0), (0, 1, 0)) for s in (-1, 1)]
        out.append(block("lock", self.spot(0, self.ACROSS[-1] + 0.05, 0.009), (0.0085, 0.0125, 0.0065), bevel=0.35))
        out += [buckle("buckle", self.roll_at() + [s * 0.085, 0.004, 0.043], 0.0135, 0.016, (1, 0, 0), (0, 1, 0)) for s in (-1, 1)]
        out += [block("pull", self.spot(s * 0.104, 0.695, 0.004), (0.0035, 0.0125, 0.0016), bevel=0.3) for s in (1,)]
        return r.join(out, "buckles")


def rope(at, dense):
    """A coil of rope lashed to the bag's side: six turns and the wrap that holds them."""
    rad, th = 0.0058, np.linspace(0, 2 * math.pi, 60 if dense else 16)
    out = []
    for k in range(7):
        j = lambda q, k=k: 0.004 * math.sin(k * 2.1 + q)
        p = [(at[0] + 0.0085 * ((k % 3) - 1) + j(3 * a), at[1] + (0.105 + 0.004 * (k % 2)) * math.cos(a), at[2] + (0.05 + 0.002 * k) * math.sin(a) + j(a)) for a in th]
        L = 0.5
        twist = (lambda t, g: 1 + 0.17 * abs(math.sin(1.5 * g + t * L / 0.011 * math.pi))) if dense else None
        out.append(r.tube("rope", r.curve(p, 420 if dense else 26), rad, 18 if dense else 6, twist, close=False))
    for k in range(5):
        a = np.linspace(0, 2 * math.pi, 14)
        p = [(at[0] + 0.021 * math.cos(q), at[1] + 0.012 * (k - 2) * 0.8 + 0.001 * q, at[2] + 0.058 * math.sin(q)) for q in a]
        out.append(r.tube("wrap", r.curve(p, 160 if dense else 14), rad * 0.9, 14 if dense else 6, (lambda t, g: 1 + 0.17 * abs(math.sin(1.5 * g + t * 60))) if dense else None, close=False))
    return r.join(out, "rope" + ("_high" if dense else ""))


def torch(at, dense):
    """An angle-head torch: ribbed olive body, a bezel with cut teeth, a clip. (The engine lights the lens.)"""
    s = 64 if dense else 14
    n = 130 if dense else 9
    knurl = (lambda t, g: 1 + (0.035 if 0.12 < t < 0.55 else 0.0) * (1 if math.sin(g * 14) * math.sin(t * 90) > 0 else -0.4)) if dense else None
    body = r.tube("torch", r.curve([(at[0], at[1] - 0.066 + 0.1 * k / 4, at[2] + 0.004) for k in range(5)], n), 0.0138, s, knurl)
    cap = r.tube("cap", [(at[0], at[1] - 0.07, at[2] + 0.004), (at[0], at[1] - 0.055, at[2] + 0.004)], 0.0152, s)
    teeth = (lambda t, g: 1 + 0.03 * (math.sin(g * 9) > 0)) if dense else None
    head = r.tube("head", [(at[0], at[1] + 0.044, at[2] + 0.014), (at[0], at[1] + 0.044, at[2] + 0.004), (at[0], at[1] + 0.044, at[2] - 0.02), (at[0], at[1] + 0.044, at[2] - 0.03), (at[0], at[1] + 0.044, at[2] - 0.036)],
                  [0.0135, 0.0165, 0.0168, 0.0186, 0.0186], s, teeth)
    elbow = r.tube("elbow", [(at[0], at[1] + 0.026, at[2] + 0.004), (at[0], at[1] + 0.05, at[2] + 0.002)], 0.0158, s)
    switch = block("switch", (at[0] + 0.0145, at[1] + 0.018, at[2] + 0.004), (0.0032, 0.0085, 0.006))
    clip = block("clip", (at[0], at[1] - 0.008, at[2] + 0.021), (0.008, 0.036, 0.0022))
    return r.join([body, cap, head, elbow, switch, clip], "torch" + ("_high" if dense else ""))


def laces(sd, shaft, jt, dense):
    """Speed hooks up the front of a boot, the lace crossed between them, a double bow at the top."""
    S = Surface(shaft)
    x0 = jt[f"ank_{sd}"][0]
    front = lambda x, y: S.at((x0 + x, y, jt[f"ank_{sd}"][2] - 0.2), 0.0025)
    ys = np.linspace(0.118, 0.272, 7)
    out, hooks = [], []
    n, s = (60, 14) if dense else (7, 5)
    for i, y in enumerate(ys):
        for sx in (-1, 1):
            p, nn = front(0.019 * sx, y)
            hooks.append(r.tube("hook", [p - nn * 0.003, p + nn * 0.0028], [0.0052, 0.0046], 20 if dense else 8))
            if i + 1 < len(ys):
                q, nq = front(-0.019 * sx, ys[i + 1])
                mid, nm = front(0, (y + ys[i + 1]) / 2)
                lift = 0.0065 if sx > 0 else 0.0035
                braid = (lambda t, g: 1 + 0.12 * math.sin(g * 4 + t * 45)) if dense else None
                out.append(r.tube("lace", r.curve([p + nn * 0.003, mid + nm * lift, q + nq * 0.003], n), 0.0021, s, braid))
    top, nt = front(0, ys[-1] + 0.004)
    for sx in (-1, 1):
        loop = [top + nt * 0.004, top + nt * 0.012 + np.array([0.02 * sx, 0.012, 0]), top + nt * 0.012 + np.array([0.04 * sx, -0.004, 0.004]), top + nt * 0.01 + np.array([0.026 * sx, -0.018, 0]), top + nt * 0.006]
        out.append(r.tube("bow", r.curve(loop, 90 if dense else 12), 0.0021, s, (lambda t, g: 1 + 0.12 * math.sin(g * 4 + t * 90)) if dense else None))
        tail = [top + nt * 0.006, top + nt * 0.014 + np.array([0.012 * sx, -0.022, 0]), top + nt * 0.01 + np.array([0.017 * sx, -0.06, 0.0])]
        out.append(r.tube("tail", r.curve(tail, 60 if dense else 8), 0.002, s))
    return r.join(out, f"laces_{sd}" + ("_high" if dense else "")), r.join(hooks, f"hooks_{sd}" + ("_high" if dense else ""))


# ── Skin ─────────────────────────────────────────────────────────────────────────
def living_flesh(ob, base, detail, seed=2):
    me = ob.data
    V, N = coords(me), normals(me)
    jt = {n: base.joints[i] for n, i in r.J.items()}
    head = base.joints[r.J["head"]]
    mark = {a.name[5:]: a.pos + head for a in base.anchors if a.name.startswith("mark_")}
    eyes = [next(p for p in base.parts if p.name == f"eye_{s}").pos.mean(0) for s in "lr"]
    m, chin, nose = mark["mouth"], mark["chin"], mark["nose"]
    h = np.zeros(len(V))
    gauss = lambda c, s: np.exp(-np.sum(((V - np.asarray(c)) / s) ** 2, 1))
    up = ss(V[:, 1], m[1] - 0.1, m[1] - 0.06)
    for s, e in zip((-1, 1), eyes):
        h += -0.0028 * gauss((s * 0.05, m[1] + 0.028, m[2] + 0.034), (0.018, 0.024, 0.03))       # hollow cheeks: he hasn't eaten
        h += 0.0022 * gauss((s * 0.056, e[1] - 0.026, m[2] + 0.034), (0.016, 0.009, 0.03))       # the bone above them
        h += 0.0016 * gauss((s * 0.03, e[1] + 0.019, e[2] - 0.012), (0.017, 0.006, 0.02))        # brow
        h += -0.0016 * gauss((s * 0.027, e[1] - 0.02, e[2] - 0.014), (0.012, 0.0035, 0.02)) + 0.0011 * gauss((s * 0.028, e[1] - 0.0145, e[2] - 0.014), (0.011, 0.0032, 0.02))  # no sleep
        d, _ = r.seg(V, [s * 0.0185, nose[1] - 0.004, m[2] - 0.002], [s * 0.034, m[1] - 0.004, m[2] + 0.012])
        h += -0.0011 * np.exp(-(d / 0.0024) ** 2)
        d, _ = r.seg(V, [s * 0.032, m[1] - 0.12, m[2] + 0.05], [s * 0.05, m[1] - 0.035, m[2] + 0.075])
        h += 0.0028 * np.exp(-(d / 0.008) ** 2)
    set_low = V + N * h[:, None]
    if not detail:
        set_coords(me, set_low)
        return ob
    lip = np.zeros(len(V))
    mat = attr(me, "mat")
    lip = ss(mat, 29.4, 29.8) * (np.abs(mat - 30) < 0.65) if (mat > 29.5).any() else lip
    lip = np.maximum(lip, 0) * (gauss(m, (0.036, 0.016, 0.03)) > 0.2)
    # lines: the forehead, the corners of the eyes, the lips' own
    fy = V[:, 1] + 0.003 * fbm(V, 34.0, seed, 2)
    fore = ss(V[:, 1], eyes[0][1] + 0.032, eyes[0][1] + 0.044) * ss(V[:, 1], eyes[0][1] + 0.082, eyes[0][1] + 0.066) * (V[:, 2] < eyes[0][2] + 0.03)
    h += -0.00055 * np.maximum(np.sin(fy * 2 * math.pi / 0.0125), 0) ** 6 * fore
    for s, e in zip((-1, 1), eyes):
        c = np.array([s * 0.05, e[1] - 0.001, e[2] + 0.004])
        a = np.arctan2(V[:, 1] - c[1], (V[:, 0] - c[0]) * s)
        h += -0.0005 * np.maximum(np.sin(a * 9 + 1), 0) ** 5 * gauss(c + [s * 0.012, 0, 0.01], (0.012, 0.012, 0.02))
    h += -0.0004 * np.maximum(np.sin((V[:, 0] + 0.001 * fbm(V, 90.0, seed + 1, 2)) * 2 * math.pi / 0.0026), 0) ** 3 * lip
    warm = np.clip(gauss(nose, (0.018, 0.016, 0.03)) + 0.7 * sum(gauss((s * 0.045, eyes[0][1] - 0.03, m[2] + 0.02), (0.022, 0.016, 0.03)) for s in (-1, 1))
                   + sum(0.9 * ss(np.abs(V[:, 0]), 0.075, 0.083) * (V[:, 1] > m[1]) for s in (1,)), 0, 1)
    dark = np.clip(sum(0.9 * np.exp(-((np.linalg.norm((V - e) * [1, 1.25, 0.7], axis=1) - 0.017) / 0.0085) ** 2) for e in eyes) + 0.6 * np.exp(-((gauss(m, (0.036, 0.016, 0.03)) - 0.3) / 0.12) ** 2), 0, 1) * up
    oil = np.clip(gauss((0, eyes[0][1] + 0.05, nose[2]), (0.035, 0.03, 0.05)) + gauss(nose, (0.014, 0.03, 0.03)) + 0.8 * gauss(chin, (0.015, 0.012, 0.03)), 0, 1)
    # hands: creases over the joints, cords and veins on the backs, nails
    palm, nail = np.zeros(len(V)), np.zeros(len(V))
    for sd in "lr":
        J = lambda f, k: base.joints[ENGINE.index(f"{f}{k}_{sd}")]
        across = J("little", 1) - J("index", 1)
        for f in FINGERS:
            a, b, c = J(f, 1), J(f, 2), J(f, 3)
            d = (c - b) / np.linalg.norm(c - b)
            back = np.cross(d, across) * (1 if sd == "l" else -1)
            back /= np.linalg.norm(back)
            if f == "thumb":
                back = np.cross(d, back)
            tip = c + d * 0.024
            dist, t = r.seg(V, a, tip)
            on = dist < 0.0135
            facing = N @ back
            for q in (b, c):
                al = (V - q) @ d
                rings = sum(np.exp(-((al - o) / 0.0009) ** 2) for o in (-0.0035, 0.0, 0.0035))
                h += -0.0006 * rings * on * (0.45 + 0.55 * np.clip(facing, 0, 1))
                warm = np.maximum(warm, 0.55 * np.exp(-(al / 0.007) ** 2) * on * np.clip(facing, 0, 1))
            al = (V - tip) @ d
            nail = np.maximum(nail, on * ss(facing, 0.62, 0.8) * ss(al, -0.0135, -0.012) * ss(al, 0.004, 0.0))
            palm = np.maximum(palm, on * ss(-facing, 0.15, 0.6))
        wr = base.joints[r.J[f"wri_{sd}"]]
        for f in FINGERS[1:]:
            dist, t = r.seg(V, wr + (J(f, 1) - wr) * 0.35, J(f, 1))
            h += 0.0011 * np.exp(-(np.sqrt(np.maximum(dist ** 2 - 0.011 ** 2, 0)) / 0.0032) ** 2) * (dist < 0.02)
    # a cut over the cheekbone, one through the brow; what ran from them
    cut, blood = np.zeros(len(V)), np.zeros(len(V))
    for a, b in (((0.046, eyes[0][1] - 0.023, eyes[0][2] + 0.002), (0.061, eyes[0][1] - 0.037, eyes[0][2] + 0.014)), ((-0.036, eyes[0][1] + 0.026, eyes[0][2] - 0.008), (-0.03, eyes[0][1] + 0.013, eyes[0][2] - 0.01))):
        d, t = r.seg(V + 0.0009 * fbm(V, 300.0, 3, 2)[:, None], a, b)
        cut = np.maximum(cut, np.exp(-(d / 0.0011) ** 2) * np.sin(np.clip(t, 0.05, 0.95) * math.pi) ** 0.5)
        h += 0.0005 * np.exp(-((d - 0.0024) / 0.0013) ** 2)
        x = np.abs(V[:, 0] - b[0] - 0.002 * vnoise(V * 120, 5))
        blood = np.maximum(blood, np.maximum(ss(d, 0.003, 0.0014), ss(x, 0.0021, 0.0011) * ss(V[:, 1], b[1] - 0.034, b[1] - 0.018) * (V[:, 1] < b[1]) * (np.abs(V[:, 2] - b[2]) < 0.03)) * 0.9)
    h += -0.0011 * cut
    # the scalp: hair everywhere under it, parted between the roots of the locs
    # (Measured to the cap's surface. To its corners, which are far apart up there, the middle of every face
    # came out as bare skin: a bald patch on the crown.)
    from mathutils.bvhtree import BVHTree
    cap = next(p for p in base.parts if p.name == "hair_cap")
    sheet = BVHTree.FromPolygons([tuple(map(float, p)) for p in cap.pos], [tuple(map(int, t)) for t in cap.tris])
    near = np.array([sheet.find_nearest(tuple(map(float, p)))[3] if p[1] > m[1] - 0.05 else 9.0 for p in V])
    scalp = ss(near, 0.0072, 0.0046)
    roots = np.array([a.pos + head for a in base.anchors if a.name.startswith("loc")])
    rt = r.tree(roots)
    where = np.nonzero(scalp > 0)[0]
    part = np.zeros(len(V))
    for i in where:
        two = rt.find_n(V[i], 2)
        part[i] = two[1][2] - two[0][2]
    line = ss(part, 0.0008, 0.0022)
    scalp = scalp * np.where(scalp > 0, 0.9 + 0.1 * line, 0)
    h += 0.0026 * scalp
    jaw = ss(gauss(chin + [0, 0.004, 0.02], (0.075, 0.045, 0.08)), 0.2, 0.6) * (V[:, 1] < m[1] + 0.018) * (1 - lip)
    for n, a in dict(warm=warm, dark=dark, lip=lip, oil=oil, palm=palm, nail=nail, wound=cut, blood=blood, scalp=scalp, stubble=jaw * 0.8).items():
        attr(me, n, np.clip(a, 0, 1))
    set_coords(me, V + N * h[:, None])
    return ob


ENGINE = []   # the skeleton's joint names, in the engine's order (rig.ENGINE_JOINTS), filled by survivor()


def bristles(name, host, field, n, length, radius, flow, seed=1, curl=0.35):
    """Short hairs standing on a surface where field(V) > 0: (n of them), each a bent, tapering thread."""
    V, N = coords(host.data), normals(host.data)
    rr = np.random.default_rng(seed)
    f = field(V)
    ids = np.nonzero(f > 0)[0]
    ids = ids[rr.random(len(ids)) < np.clip(f[ids] * 1.0, 0, 1)]
    ids = rr.choice(ids, min(n, len(ids)), replace=False)
    VV, F = [], []
    for i in ids:
        L = length * rr.uniform(0.6, 1.15)
        d = N[i] * 0.55 + flow(V[i]) + rr.normal(0, 0.16, 3)
        d /= np.linalg.norm(d)
        side = np.cross(d, N[i] + 1e-3)
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        p = V[i] - N[i] * 0.0006
        b = len(VV)
        q = rr.uniform(-curl, curl)
        for k in range(4):
            t = k / 3
            rad = radius * (1 - 0.75 * t)
            c = p + d * L * t + (side * q - N[i] * 0.55) * L * t * t * 0.6
            for a in (0, 2.094, 4.189):
                VV.append(c + (side * math.cos(a) + up * math.sin(a)) * rad)
        F += [(b + k * 3 + a, b + k * 3 + (a + 1) % 3, b + (k + 1) * 3 + (a + 1) % 3, b + (k + 1) * 3 + a) for k in range(3) for a in range(3)]
    return sc.new_object(name, VV, F)


def survivor(base):
    import rig
    ENGINE[:] = list(rig.ENGINE_JOINTS)
    nj = len(base.joints)
    P = {p.name: p for p in base.parts}
    jt = {n: base.joints[i] for n, i in r.J.items()}
    head = jt["head"]
    names = [n for n in P if n not in sc.KEEP]
    ob = {n: sc.welded(P[n], nj) for n in names}
    lift = 0.024
    hem_shell, hem_knit = coords(ob["shell"].data)[:, 1].min(), coords(ob["knit"].data)
    hem_knit = hem_knit[np.abs(hem_knit[:, 0]) < 0.1][:, 1].min()
    waist, boot_top = jt["pelvis"][1] + 0.05, coords(ob["shafts"].data)[:, 1].max()
    neck_y, wrist_y = jt["neck"][1], jt["wri_l"][1]
    before = {n: coords(ob[n].data) for n in ("shell", "trousers")}
    P0 = {n: ob[n] for n in ob}

    # ── cloth
    trousers = sc.hang(ob["trousers"], lambda V: np.maximum(ss(V[:, 1], waist - 0.06, waist - 0.03), ss(V[:, 1], boot_top - 0.004, boot_top - 0.02)), extra=0.055, across=0.03, steps=110, bend=0.2, under=0.003, grip=0.25)
    knee = [(jt[f"kne_{s}"] + np.array([0, 0.0, -0.05]), 0.17, 0.0055, "star", 7) for s in "lr"] + [(jt[f"kne_{s}"] + np.array([0, 0, 0.06]), 0.15, 0.0085, "ring", 4) for s in "lr"]
    crotch = (jt["hip_l"] + jt["hip_r"]) / 2 + np.array([0, -0.06, 0])
    blouse = [(np.array([jt[f"ank_{s}"][0], boot_top + 0.055, jt[f"ank_{s}"][2]]), 0.12, 0.0085, "ring", 3) for s in "lr"]
    r.creases(trousers, knee + blouse + [(crotch + [0.075, 0.02, -0.09], 0.13, 0.0035, "star", 4), (crotch + [-0.075, 0.02, -0.09], 0.13, 0.0035, "star", 4), (crotch + [0, -0.02, 0.1], 0.2, 0.005, "star", 6)], 3)
    V = coords(trousers.data)   # bloused: the cloth stands out over the boot tops
    for s in "lr":
        a = jt[f"ank_{s}"]
        q = V - [a[0], 0, a[2]]
        on = (np.sign(V[:, 0]) == np.sign(a[0])) & (V[:, 1] < boot_top + 0.16)
        rad = np.maximum(np.hypot(q[:, 0], q[:, 2]), 1e-6)
        puff = 0.017 * np.exp(-((V[:, 1] - boot_top - 0.035) / 0.036) ** 2) * (0.75 + 0.5 * vnoise(V * [14, 0.1, 14], 3))
        V[on] += (np.stack([q[:, 0], 0 * rad, q[:, 2]], 1) / rad[:, None] * puff[:, None])[on]
    set_coords(trousers.data, V)
    roomy(trousers, crotch, waist)
    arm = lambda V: np.abs(V[:, 0]) > 0.19
    kn = sc.hang(ob["knit"], lambda V: np.maximum(ss(V[:, 1], neck_y - 0.03, neck_y + 0.0), arm(V) * ss(V[:, 1], wrist_y + 0.05, wrist_y + 0.02)), extra=0.022, across=0.012, steps=80, bend=0.3, under=0.004)
    r.creases(kn, [(np.array([0, waist + 0.02, -0.12]), 0.2, 0.0032, "ring", 3)], 4)
    front_edge = lambda V: (np.abs(V[:, 0]) < 0.1) & (V[:, 2] < 0)
    shell = sc.hang(ob["shell"], lambda V: np.maximum(ss(V[:, 1], neck_y - 0.07, neck_y - 0.02), 0.85 * arm(V) * ss(V[:, 1], wrist_y + 0.075, wrist_y + 0.05)), extra=0.05, across=0.03, steps=110, bend=0.45, under=0.005)
    pulls = r.shirt_pulls(jt, np.array([0, jt["pelvis"][1] + 0.1, -0.12]), 1.0)
    r.creases(shell, pulls + [(np.array([s * 0.1, jt["chest"][1] - 0.13, 0.12]), 0.2, 0.006, "star", 6) for s in (-1, 1)] + [(np.array([0, jt["pelvis"][1] + 0.12, 0.13]), 0.24, 0.0045, "ring", 3)], 7)
    for s in "lr":   # sleeves: the cloth stacked from the elbow to the cuff, dragged round from the shoulder
        a, e, w = jt[f"sho_{s}"], jt[f"elb_{s}"], jt[f"wri_{s}"]
        r.creases(shell, [(e + (w - e) * 0.55, 0.15, 0.0045, "ring", 5), (a + (e - a) * 0.62, 0.15, 0.0042, "ring", 4), (e + [0, 0, -0.045], 0.12, 0.0055, "star", 8), (e + [0, 0, 0.05], 0.13, 0.0055, "star", 9)], 40 + ord(s))
    sc.keep_clear(shell, kn, 0.004)
    sc.keep_clear(shell, trousers, 0.007)
    A = {"shell": coords(shell.data), "trousers": coords(trousers.data)}
    for n, h in (("straps", "shell"), ("collar", "shell"), ("zips", "shell"), ("pockets", "shell"), ("flaps", "shell"), ("knees", "trousers"), ("cargo", "trousers"), ("cargo_flaps", "trousers")):
        k = r.nearest(r.tree(A[h]), before[h])
        r.follow(ob[n], before[h], A[h][k])
        if n not in ("collar", "straps"):   # sewn on, not sunk in
            sc.keep_clear(ob[n], shell if h == "shell" else trousers, 0.0016 if n in ("zips", "knees") else 0.0024, 0.03)

    # ── sewing
    front = lambda V: V[:, 2] < jt["chest"][2]
    sleeve = lambda V: np.abs(V[:, 0]) > np.interp(V[:, 1], [1.1, jt["sho_l"][1] - 0.05, jt["sho_l"][1] + 0.05], [0.19, 0.182, 0.168])
    off = lambda d, c: np.where(c, d, 9.0)
    yoke = jt["chest"][1] + 0.055
    shell_seams = [lambda V: off(V[:, 1] - yoke - 0.25 * np.abs(V[:, 0]) * front(V), ~sleeve(V)),                       # the yoke, front and back
                   lambda V: off(np.abs(V[:, 0]) - np.interp(V[:, 1], [1.1, jt["sho_l"][1] - 0.05, jt["sho_l"][1] + 0.05], [0.19, 0.182, 0.168]), V[:, 1] > jt["chest"][1] - 0.02),
                   lambda V: off(V[:, 1] - hem_shell - 0.024, ~sleeve(V)), lambda V: off(V[:, 0], ~front(V) & (V[:, 1] < yoke)),
                   lambda V: off(np.abs(V[:, 0]) - np.interp(V[:, 1], [0.9, 1.6], [0.092, 0.052]), front(V) & ~sleeve(V) & (V[:, 1] < neck_y - 0.05)),
                   lambda V: off(V[:, 1] - jt["elb_l"][1] - 0.02 - 0.3 * V[:, 2], sleeve(V)), lambda V: off(V[:, 1] - wrist_y - 0.072, sleeve(V))]
    sx = lambda V: np.sign(V[:, 0])
    legx = lambda V: np.interp(V[:, 1], [boot_top, jt["kne_l"][1], jt["hip_l"][1]], [abs(jt["ank_l"][0]), abs(jt["kne_l"][0]), abs(jt["hip_l"][0])])
    trouser_seams = [lambda V: off(V[:, 2] - jt["kne_l"][2] - 0.012, np.abs(V[:, 0]) > legx(V)), lambda V: off(V[:, 2] - jt["kne_l"][2], np.abs(V[:, 0]) < legx(V)),
                     lambda V: off(V[:, 0], (V[:, 1] > crotch[1] - 0.03) & (V[:, 2] > jt["hip_l"][2])),
                     lambda V: off(np.where(V[:, 1] > crotch[1] + 0.012, V[:, 0] - 0.031, np.hypot(V[:, 0], V[:, 1] - crotch[1] - 0.012) - 0.031), (V[:, 2] < jt["hip_l"][2]) & (V[:, 1] > crotch[1] - 0.022) & (V[:, 0] > -0.002)), lambda V: off(V[:, 1] - waist + 0.03, V[:, 1] > 0.9)]
    dense_shell = sc.subdivided(shell, 1, "shell")
    seams(dense_shell, shell_seams)
    dense_trousers = sc.subdivided(trousers, 1, "trousers")
    seams(dense_trousers, trouser_seams)
    edged = lambda o, w=0.006: seams(o, [lambda V, o=o: rim_distance(o) - w], 0.0008, 0.0)   # a row of stitches inside its edge

    # ── made things
    host = Surface(shell)
    chest = jt["chest"]
    bag_at = next(a.pos for a in base.anchors if a.name == "bag") + chest
    back = coords(shell.data)
    bag_at = np.array([0, bag_at[1], back[(np.abs(back[:, 0]) < 0.08) & (np.abs(back[:, 1] - bag_at[1]) < 0.12)][:, 2].max()])
    pairs, tq = [], next(a for a in base.anchors if a.name == "flashlight")
    web, dark_metal, plastic = paint.finish("webbing", webbing, shade=(0.035, 0.32)), paint.finish("metal", paint.metal, color=(0.055, 0.055, 0.057), rough=0.42, rust=0.25), paint.finish("plastic", paint.plastic, color=(0.018, 0.018, 0.019), rough=0.38)
    bag = Pack(bag_at)
    shell_l, shell_h = bag.body(False), bag.body(True)
    import gear
    dark = gear.mat("patch", gear.fabric, color=(0.028, 0.034, 0.024), scale=0.0011)       # a subdued patch, the city's three crosses
    thread = gear.mat("thread", gear.flat, color=(0.085, 0.095, 0.075), rough=0.8)
    marks = []
    at, right, up = bag.spot(0.0, 0.775, 0.004), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    def stuck(o, m, proud):
        X = coords(o.data)
        for i, v in enumerate(X):
            hit, q, nn, _ = shell_h.closest_point_on_mesh(tuple(sc.to_b(v[None])[0]))
            if hit:
                X[i] = sc.to_e(np.array([q[:]]))[0] + sc.to_e(np.array([nn[:]]))[0] * proud
        set_coords(o.data, X)
        marks.append(r.dress(o, m))
    stuck(gear.patch(at, right, up, 0.074, 0.03), dark, 0.0012)
    for k in (-1, 0, 1):
        for g in (0.785, -0.785):
            x = right * math.cos(g) + up * math.sin(g)
            y = np.cross([0, 0, 1.0], x)
            stuck(gear.patch(at + right * 0.0215 * k, x, y, 0.019, 0.0042), thread, 0.0017)
    pack_paint, brown = paint.finish("ripstop", ripstop), paint.finish("poncho", poncho)
    r.dress(shell_h, pack_paint)
    pairs.append((rigid(shell_l, 2), r.join([shell_h, *marks], "bag_high")))
    for make, m, reach in ((bag.stuffed, brown, 0.6), (bag.roll, brown, 0.3), (bag.bungee, paint.finish("shock", paint.soaked, color=(0.016, 0.019, 0.015), repeat=0.012, rough=0.5, grime=0.5), 0.0), (bag.webs, web, 0.2)):
        lo, hi = make(False), make(True)
        lo["reach"] = reach
        pairs.append((rigid(lo, 2), r.dress(hi, m)))
    c, y0, h, w, d = bag.c, bag.c[1], bag.H, bag.W, bag.D
    lash_l, lash_h, buck = [], [], [bag.hardware()]
    for sxx in (-1, 1):
        # the harness, round under the arm from the chest to the bag
        e = np.array([sxx * 0.136, chest[1] - 0.142, -0.09])
        under = [e + [0, 0.03, 0], e, (sxx * 0.176, chest[1] - 0.19, -0.02), (sxx * 0.165, chest[1] - 0.22, 0.06), (sxx * 0.13, chest[1] - 0.23, 0.12)]
        for lst, n in ((lash_l, 20), (lash_h, 160)):
            lst.append(band("under", under, 0.024, 0.0028, host, 0.0045, n))
    sy = chest[1] - 0.035
    stern = [(-0.112, sy, -0.2), (-0.05, sy - 0.004, -0.21), (0, sy - 0.006, -0.215), (0.05, sy - 0.004, -0.21), (0.112, sy, -0.2)]
    zf = lambda x: host.at((x, sy, -0.3), 0.0)[0][2]
    stern = [(x, y, min(zf(x if abs(x) > 0.08 else math.copysign(0.085, x or 1)), -0.0) - (0.0165 if abs(x) > 0.1 else 0.013)) for x, y, _ in stern]
    for lst, n in ((lash_l, 14), (lash_h, 160)):
        lst.append(band("sternum", stern, 0.021, 0.0028, None, 0, n, (0, 0, -1)))
    buck.append(buckle("buckle", (0.012, sy - 0.006, stern[2][2] - 0.004), 0.0155, 0.02, (0, 1, 0), (1, 0, 0)))
    ll, lh = r.join(lash_l, "lashings"), r.join(lash_h, "lashings_high")
    r.bind(ll, shell)
    pairs.append((ll, r.dress(lh, web)))
    bk = r.join(buck, "buckles")
    pairs.append((rigid(sc.lighter(bk, 900), 2), r.dress(sc.subdivided(bk, 1, "buckles_high"), plastic)))
    ra = np.array([c[0] - w - 0.034, y0 + 0.235, c[2] - 0.012])
    pairs.append((rigid(rope(ra, False), 2), r.dress(rope(ra, True), paint.finish("rope", paint.soaked, color=(0.105, 0.092, 0.06), weave="rough_linen", repeat=0.03, grime=0.6))))
    at = tq.pos + chest
    at[2] = host.at((at[0], at[1], -0.3))[0][2] - 0.036
    pairs.append((rigid(torch(at, False), 2), r.dress(torch(at, True), paint.finish("torch", paint.metal, color=(0.055, 0.06, 0.042), rough=0.42, rust=0.0))))
    for sd in "lr":
        sh = ob["shafts"]
        (l0, h0), (l1, h1) = laces(sd, sh, jt, False), laces(sd, sh, jt, True)
        reg = float(np.round(attr(sh.data, "region")[np.argmin(np.abs(coords(sh.data)[:, 0] - jt[f"ank_{sd}"][0]))]))
        for lo, hi, m in ((l0, l1, "lace"), (h0, h1, "hook")):
            r.bind(lo, sh)
            mat = bpy.data.materials.get(m) or (paint.finish("lace", paint.soaked, color=(0.09, 0.06, 0.03), repeat=0.02, grime=0.8) if m == "lace" else paint.finish("hook", paint.metal, color=(0.36, 0.3, 0.2), rough=0.3, rust=0.5))
            pairs.append((lo, r.dress(hi, mat)))

    # ── jersey
    kd = knit_numbers(sc.subdivided(kn, 1, "knit"), jt, hem_knit, cables=False)
    wool = paint.finish("wool", fine_knit, shade=(0.035, 0.32))
    kl = sc.lighter(kd, 4200)
    kl.name = "knit_low"
    pairs.append((kl, r.dress(kd, wool)))
    cl, ch = roll_neck("roll", kn, neck_y - 0.02), roll_neck("roll_high", kn, neck_y - 0.02, dense=True)
    cl["reach"] = 0.0
    pairs.append((r.bind(cl, kn), r.dress(ch, wool)))

    # ── cloth, painted
    charcoal, olive = (0.036, 0.039, 0.043), (0.072, 0.068, 0.047)
    shellp = paint.finish("shellcloth", cloth, shade=(0.035, 0.32), color=charcoal, weave="rough_linen", repeat=0.055, rough=0.76, thick=0.0005, contrast=0.25, worn=0.5, dirt=0.75, coat=0.06)
    canvas = paint.finish("canvas", cloth, shade=(0.035, 0.32), color=olive, weave="denim_fabric" if (paint.surfaces.CACHE / "denim_fabric").exists() else "rough_linen", repeat=0.12, rough=0.72, worn=0.75, dirt=0.9)
    patch = paint.finish("patch", cloth, shade=(0.035, 0.32), color=(0.034, 0.034, 0.031), weave="rough_linen", repeat=0.05, rough=0.7, worn=0.9, dirt=0.9)
    pairs += [r.pair(dense_shell, 8200, shellp, 1.2), r.pair(dense_trousers, 5600, canvas, 1.2)]
    for n, pts, m, lv in (("hood", 900, shellp, 3), ("collar", 520, shellp, 3), ("pockets", 700, shellp, 2), ("flaps", 420, shellp, 2), ("straps", 900, web, 2), ("knees", 700, patch, 2), ("cargo", 700, canvas, 2), ("cargo_flaps", 360, canvas, 2)):
        o = sc.subdivided(ob[n], lv, n, simple=False)
        if m is web:
            attr(o.data, "run", coords(o.data)[:, 1])
        else:
            if n in ("hood", "collar"):
                r.creases(o, [(np.array([s * 0.05, neck_y - 0.05, 0.12]), 0.16, 0.004, "star", 5) for s in (-1, 1)], 11)
            else:
                X, NN = coords(o.data), normals(o.data)
                set_coords(o.data, X + NN * (0.0016 * fbm(X, 26.0, 5, 3) + 0.003 * fbm(X, 9.0, 6, 2))[:, None])
            edged(o)
        pairs.append(r.pair(o, pts, m, 1.0))
    # zip teeth down both edges
    zp = sc.subdivided(ob["zips"], 2, "zips")
    X, NN = coords(zp.data), normals(zp.data)
    set_coords(zp.data, X + NN * (0.0005 * np.sin(X[:, 1] * 2 * math.pi / 0.0042))[:, None])
    pairs.append(r.pair(zp, 700, dark_metal))

    # ── boots, gloves
    hide = paint.finish("bootleather", paint.leather, color=(0.075, 0.036, 0.018))
    sh = sc.subdivided(ob["shafts"], 3, "shafts")
    r.creases(sh, [(jt[f"ank_{s}"] + np.array([0, 0.055, -0.045]), 0.1, 0.0045, "ring", 3) for s in "lr"], 13)
    X, NN = coords(sh.data), normals(sh.data)
    ax = np.where(X[:, 0] < 0, jt["ank_l"][0], jt["ank_r"][0])
    tongue = np.exp(-((np.abs(X[:, 0] - ax) - 0.0125) / 0.0016) ** 2) * (X[:, 2] < jt["ank_l"][2])     # the opening the laces close
    cuff = np.exp(-((boot_top - 0.02 - X[:, 1]) / 0.012) ** 2)
    set_coords(sh.data, X + NN * (0.0035 * cuff - 0.0026 * tongue)[:, None])
    attr(sh.data, "seam", tongue)
    pairs.append(r.pair(sh, 1500, hide))
    gum = paint.finish("gum", rubber)
    for sd in "lr":
        o = sc.subdivided(ob[f"boot_{sd}"], 3, f"boot_{sd}")
        X, NN = coords(o.data), normals(o.data)
        toe = ss(X[:, 2], jt[f"ank_{sd}"][2] - 0.1, jt[f"ank_{sd}"][2] - 0.125) * (X[:, 1] > lift + 0.012)
        rib = np.sin((X[:, 2] + 0.25 * X[:, 1]) * 2 * math.pi / 0.0075)
        side = (np.abs(NN[:, 1]) < 0.5) & (X[:, 1] < lift + 0.004)
        a = np.arctan2(X[:, 0] - jt[f"ank_{sd}"][0], X[:, 2])
        welt = np.exp(-((X[:, 1] - lift - 0.006) / 0.0035) ** 2)
        rand = np.exp(-((X[:, 1] - lift - 0.034) / 0.0014) ** 2) * (np.abs(NN[:, 1]) < 0.75)
        set_coords(o.data, X + NN * (0.0014 * rib * toe + 0.0035 * welt - 0.0016 * rand + 0.0028 * side * (np.sin(a * 60) > 0.1))[:, None])
        pairs.append(r.pair(o, 900, gum))
    gl = sc.subdivided(ob["gloves"], 2, "gloves")
    X, NN = coords(gl.data), normals(gl.data)
    bump = np.zeros(len(X))
    for s in "lr":
        for f in FINGERS[1:]:   # padded knuckles
            q = base.joints[ENGINE.index(f"{f}1_{s}")]
            bump = np.maximum(bump, np.exp(-(np.linalg.norm(X - q - NN * 0.011, axis=1) / 0.0085) ** 2))
    set_coords(gl.data, X + NN * (0.0022 * bump + 0.0007 * fbm(X, 60.0, 3, 3))[:, None])
    pairs.append(r.pair(gl, 2600, paint.finish("glove", paint.leather, color=(0.045, 0.033, 0.024), grime=0.8), 0.4))

    # ── him
    high = sc.subdivided(ob["body"], 3, "body_high")
    living_flesh(high, base, True)
    low = living_flesh(ob["body"], base, False)
    low.name = "body"
    low["reach"] = 0.35
    mk = {a.name[5:]: a.pos + head for a in base.anchors if a.name.startswith("mark_")}
    m, chin = mk["mouth"], mk["chin"]
    eyes = [P[f"eye_{s}"].pos.mean(0) for s in "lr"]

    def goatee(V):
        q = V - m
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        ch = np.minimum.reduce([0.023 + 0.006 * np.clip(-y / 0.03, 0, 1) - x, -0.0105 - y, y - (chin[1] - m[1] - 0.02), 0.024 - z])
        st = np.minimum.reduce([0.0245 - x, y - 0.0085, 0.0155 - y, 0.004 - z])
        si = np.minimum.reduce([x - 0.0215, 0.0265 - x, y + 0.02, 0.012 - y, 0.012 - z])
        return ss(np.maximum.reduce([ch, st, si]) + 0.0012 * fbm(V, 260.0, 9, 2), -0.0005, 0.005)

    def brows(V):
        best = np.zeros(len(V))
        for e in eyes:
            q = V - e
            al = q[:, 0] * np.sign(e[0])
            yc = 0.0165 + 0.004 * np.cos(np.clip(al / 0.03, -1.5, 1.5) * 1.2) - 0.004 * np.clip(al / 0.03, 0, 1)
            k = np.minimum.reduce([0.0042 - 0.0018 * np.clip(al / 0.03, 0, 1) - np.abs(q[:, 1] - yc), al + 0.017, 0.033 - al, 0.012 - q[:, 2]])
            best = np.maximum(best, ss(k, -0.0004, 0.002))
        return best
    attr(high.data, "beard", np.maximum(goatee(coords(high.data)) * 0.85, brows(coords(high.data))))
    # New growth, combed toward the loc each hair belongs to: a full hairline, nowhere for skin to show.
    grown = np.array([a.pos + head for a in base.anchors if a.name.startswith("loc")])
    gt = r.tree(grown)
    scalp_now = attr(high.data, "scalp")

    def to_root(p):
        q = grown[gt.find(p)[1]] - p
        return q / max(np.linalg.norm(q), 1e-6) * 1.1
    beard = r.join([bristles("growth", high, lambda V: scalp_now * 0.9, 15000, 0.0085, 0.00022, to_root, 5, 0.25),
                    bristles("beard", high, goatee, 4200, 0.0052, 0.00016, lambda p: np.array([0.0, -0.75, -0.1]), 3),
                    bristles("brows", high, brows, 1500, 0.0068, 0.00014, lambda p: np.array([0.9 * np.sign(p[0]), 0.32, 0.0]), 4, 0.15)], "beard")
    ivory = paint.finish("ivory", paint.healthy_tooth)
    pairs += [(l, r.dress(h, ivory)) for l, h in r.mouthful(base, (0.0005, 0.0005), 21, 0, -0.005, 0.25)]
    pairs.append((low, r.two_paints(high, beard, (paint.finish("skin", living_skin, shade=(0.035, 0.32)), paint.finish("hair", hair)))))

    def weight(o, C):
        n = sc.plain(o.name)
        k = {"body": 2.0, "shell": 0.8, "trousers": 0.62, "knit": 0.95, "gloves": 1.5, "teeth_up": 2.5, "teeth_lo": 2.5, "bag": 1.0, "bungee": 0.9, "webs": 0.8, "poncho": 0.9, "tarp": 0.7, "lashings": 0.9, "torch": 1.4, "roll": 1.3, "collar": 1.0, "rope": 0.7}.get(n, 0.85)
        return k * np.where((C[:, 1] > m[1] - 0.05) & (n == "body"), np.where(C[:, 1] > eyes[0][1] + 0.075, 0.8, 4.2), 1.0)
    kept = [P[n] for n in sc.KEEP if n in P and n not in ("hair_cap", "teeth_up", "teeth_lo")]
    lens = r.sc.dwc.Anchor("lens", 2, (at + np.array([0, 0.044, -0.0365]) - chest).astype(np.float32), np.array([0, 0, -1], np.float32))
    return pairs, weight, [a for a in base.anchors if a.name.startswith("loc")] + [lens], kept


def roomy(ob, crotch, waist, drop=0.034):
    """Trousers cut for climbing: the front falls straight from the belt instead of following him in, the
    seat likewise, the crotch hangs lower, and the inside legs have slack."""
    V = coords(ob.data)
    mid = crotch[2]
    near = np.abs(V[:, 0]) < 0.11
    level = np.clip(((waist - V[:, 1]) / 0.008).astype(int), 0, 60)
    for sign, keep in ((-1, 1.0), (1, 0.75)):                 # the front, then the seat
        on = near & ((V[:, 2] - mid) * sign > 0.012) & (V[:, 1] < waist) & (V[:, 1] > crotch[1] - 0.12)
        full = np.zeros(61)
        for k in range(61):
            at = on & (level == k)
            full[k] = np.percentile(((V[at, 2] - mid) * sign), 92) if at.sum() > 3 else (full[k - 1] if k else 0.0)
        fall = np.maximum.accumulate(full)                    # (never back in below its fullest point)
        fall = np.convolve(np.r_[[fall[0]] * 4, fall, [fall[-1]] * 4], np.ones(9) / 9, "valid")
        reach = (V[:, 2] - mid) * sign
        side = ss(np.abs(V[:, 0]), 0.11, 0.055) * ss(V[:, 1], crotch[1] - 0.12, crotch[1] - 0.02) * ss(V[:, 1], waist, waist - 0.05)
        want = fall[level] + (0.008 if sign < 0 else 0.004)
        V[:, 2] = np.where(on & (reach < want), mid + sign * (reach + (want - reach) * keep * side), V[:, 2])
    low = V[(np.abs(V[:, 0]) < 0.02) & (np.abs(V[:, 2] - mid) < 0.05)]
    seat = low[:, 1].min() if len(low) else crotch[1]
    d = np.hypot(V[:, 0] / 0.06, (V[:, 1] - seat) / 0.075)
    V[:, 1] -= drop * np.exp(-d ** 2)
    inner = (np.abs(V[:, 0]) < 0.075) & (V[:, 1] < seat + 0.02) & (V[:, 1] > seat - 0.26)
    slack = 0.011 * ss(V[:, 1], seat - 0.26, seat - 0.1) * ss(np.abs(V[:, 0]), 0.075, 0.03)
    V[:, 0] = np.where(inner, np.sign(V[:, 0]) * np.maximum(np.abs(V[:, 0]) - slack, np.minimum(np.abs(V[:, 0]), 0.0035)), V[:, 0])
    # ... eased together, so none of it shows as a step
    edges, _ = sc.edges_of(ob.data)
    n = np.maximum(np.bincount(edges.ravel(), minlength=len(V)), 1)[:, None]
    soft = (ss(np.abs(V[:, 0]), 0.13, 0.08) * ss(V[:, 1], seat - 0.36, seat - 0.24) * ss(V[:, 1], waist - 0.01, waist - 0.05))[:, None]
    for _ in range(26):
        m = np.zeros_like(V)
        np.add.at(m, edges[:, 0], V[edges[:, 1]])
        np.add.at(m, edges[:, 1], V[edges[:, 0]])
        V += (m / n - V) * 0.6 * soft
    set_coords(ob.data, V)
    # and slack is never smooth: it swags across the front, and breaks from the fork out over each thigh
    N = normals(ob.data)
    fork = np.array([0.0, seat - drop, mid - 0.06])
    q = V - fork
    a, dist = np.arctan2(q[:, 1], np.abs(q[:, 0])), np.linalg.norm(q, axis=1)
    fan = np.sin(a * 11 + 2.2 * fbm(V, 7.0, 71, 2)) * ss(dist, 0.24, 0.07) * ss(dist, 0.012, 0.045)
    swag = np.sin((V[:, 1] + 5.0 * V[:, 0] ** 2 + 0.012 * fbm(V, 9.0, 72, 2)) * 2 * math.pi / 0.042) * ss(np.abs(V[:, 0]), 0.1, 0.03) * ss(V[:, 1], seat - 0.03, seat + 0.01) * ss(V[:, 1], seat + 0.13, seat + 0.07) * (V[:, 2] < mid)
    fly = (V[:, 2] < mid) * ss(V[:, 1], seat + 0.02, seat + 0.05) * ss(V[:, 0], 0.0375, 0.0345) * ss(V[:, 0], -0.003, 0.0005)
    set_coords(ob.data, V + N * (0.0042 * fan + 0.0035 * swag + 0.0026 * fly)[:, None])
    print(f"[tailor] crotch let down {1000 * drop:.0f} mm, front falls straight from the belt")


def rim_distance(ob):
    """How far each point of a patch is from its folded edge (where the sheet turns back on itself)."""
    V, N = coords(ob.data), normals(ob.data)
    me = ob.data
    e = np.empty(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    bend = np.einsum("ij,ij->i", N[e[:, 0]], N[e[:, 1]]) < 0.75
    pts = V[np.unique(e[bend])]
    if len(pts) < 4:
        return np.full(len(V), 9.0)
    t = r.tree(pts)
    return np.array([t.find(p)[2] for p in V])


RECIPES = {"survivor": survivor}
