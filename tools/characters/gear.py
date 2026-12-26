# damned_waters/tools/characters/gear.py
"""Purpose: what he carries: the pistol, the pump gun and what goes into them, and everything the case
holds (cartons, dressings, the cellar key, a staff pass), modelled at real size, painted, and baked with
sculpt.py's baker into engine/assets/gear/<name>.dwc and its three maps.

The guns' metalwork starts from two licensed models (CC BY, tools/assets/models.json: only their shapes
are used, never their textures, which carry real makers' marks); finish, wear and the invented markings
are made here. They are built in the engine's own gun measure (cast_guns.cpp: mm forward along the bore,
up, across; then the right hand's wrist space), so the fitted grips and the reload still land.

  blender -b --factory-startup -P tools/characters/gear.py -- pistol [shotgun ...] [--look dir]

ELI5: a prop maker's bench: a cast from the mould, then hours of paint, scratches and thumbprints.
"""
import argparse
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "blender"), str(HERE.parent / "pipeline"), str(HERE.parent / "assets")]

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402

import dwc  # noqa: E402
import gunfit  # noqa: E402
import paint  # noqa: E402
from gunfit import P_Y0, P_Z0, R_Y0, R_Z0  # noqa: E402
import recipe_survivor as him  # noqa: E402
import recipes as r  # noqa: E402
import sculpt as sc  # noqa: E402
from sculpt import attr, coords, fbm, normals, set_coords, ss  # noqa: E402

REPO = HERE.parents[1]
OUT = REPO / "engine" / "assets" / "gear"
FONTS = REPO / "engine" / "assets" / "fonts"
MM = 0.001


# ── Finishes ─────────────────────────────────────────────────────────────────────
def soft(n, radius):
    b = n.node("ShaderNodeBevel", samples=6)
    b.inputs["Radius"].default_value = radius
    return b.outputs["Normal"]


def gunmetal(n, color=(0.5, 0.495, 0.48), rough=0.3, bright=(0.62, 0.61, 0.59), wear=0.8, brush=0.5, grime=0.7, edge=0.0006):
    """Machined metal that has been carried: brushed along its length, rubbed bright at the corners,
    scratched, oil and silt in every recess."""
    long = n.noise(900.0, 3.0, stretch=(1, 1, 0.02))
    cloud = n.noise(35.0, 5.0)
    col = n.mix([c * 0.82 for c in color], color, n.ss(n.add(n.mul(long, brush), n.mul(cloud, 1 - brush)), 0.35, 0.65))
    e = n.mul(n.edges(edge), n.ss(n.noise(140.0, 4.0), 0.3, 0.55))
    scr = n.mul(n.ss(n.math("ABSOLUTE", n.sub(n.noise(70.0, 1.5, vec=n.warp(25.0, 0.02), stretch=(1, 1, 0.25)), 0.5)), 0.0035, 0.0), n.ss(n.noise(45.0, 3.0), 0.5, 0.62))
    col = n.mix(col, bright, n.mul(n.math("MAXIMUM", e, n.mul(scr, 0.7)), wear))
    hollow = n.ss(n.occlusion(0.004, 12), 0.72, 0.3)
    dirt = n.math("MAXIMUM", n.mul(hollow, grime), n.mul(n.mul(n.ss(n.noise(60.0, 6.0), 0.6, 0.72), n.ss(n.occlusion(0.012, 8), 0.95, 0.6)), grime))
    col = n.mix(col, (0.022, 0.018, 0.013), dirt)
    rgh = n.add(n.sub(n.add(rough, n.mul(cloud, 0.12)), n.mul(e, 0.1)), n.mul(dirt, 0.4))
    h = n.sub(n.mul(long, 0.25), n.mul(scr, 0.8))
    return dict(color=col, rough=rgh, metal=n.sub(1.0, n.math("GREATER_THAN", dirt, 0.55)), normal=n.bump(h, 0.35, 0.00012, soft(n, 0.00045)))


def grip(n, color=(0.018, 0.018, 0.0185)):
    d, _ = n.cell(1050.0)
    col = n.mix(color, [c * 2.4 for c in color], n.mul(n.ss(d, 0.5, 0.15), 0.6))
    col = n.mix(col, (0.075, 0.07, 0.062), n.mul(n.mul(n.edges(0.001), n.ss(n.noise(90.0, 4.0), 0.4, 0.6)), 0.7))
    col = n.mix(col, (0.06, 0.05, 0.036), n.mul(n.ss(n.noise(40.0, 6.0), 0.55, 0.72), 0.5))
    return dict(color=col, rough=0.62, normal=n.bump(n.ss(d, 0.55, 0.1), 0.6, 0.00035, soft(n, 0.0006)))


def walnut(n):
    """Oiled walnut, the grain running with the barrel; dents, a dark tide where hands go."""
    g = n.noise(26.0, 8.0, vec=n.warp(9.0, 0.03), stretch=(1.0, 1.0, 0.055), rough=0.6)
    fine = n.noise(420.0, 4.0, stretch=(1.0, 1.0, 0.03))
    col = n.mix((0.032, 0.012, 0.006), (0.125, 0.05, 0.02), n.ss(g, 0.34, 0.66))
    col = n.mix(col, (0.018, 0.008, 0.004), n.mul(n.ss(n.math("ABSOLUTE", n.sub(g, 0.5)), 0.018, 0.0), 0.7))
    col = n.mix(col, (0.02, 0.009, 0.005), n.mul(n.ss(fine, 0.62, 0.74), 0.55))
    dent = n.ss(n.noise(75.0, 5.0), 0.66, 0.73)
    col = n.mix(col, (0.28, 0.15, 0.075), n.mul(n.math("MAXIMUM", n.mul(n.edges(0.002), n.ss(n.noise(50.0, 4.0), 0.42, 0.6)), n.mul(dent, 0.6)), 0.7))
    check = n.attr("check")
    a, b = n.math("PINGPONG", n.mul(n.attr("ca"), 1 / 0.0021), 0.5), n.math("PINGPONG", n.mul(n.attr("cb"), 1 / 0.0021), 0.5)
    dia = n.mul(n.math("MINIMUM", a, b), check)
    col = n.mix(col, (0.016, 0.008, 0.005), n.mul(n.mul(check, n.ss(n.math("MINIMUM", a, b), 0.16, 0.02)), 0.85))
    col = n.mix(col, (0.02, 0.013, 0.008), n.mul(n.ss(n.occlusion(0.006, 12), 0.75, 0.35), 0.8))
    h = n.add(n.sub(n.mul(n.sub(1.0, fine), 0.12), n.mul(dent, 0.5)), n.mul(dia, 2.2))
    return dict(color=col, rough=n.add(0.3, n.add(n.mul(n.noise(30.0, 5.0), 0.16), n.mul(check, 0.18))), normal=n.bump(h, 0.6, 0.0006, soft(n, 0.0008)))


def ink(n, color=(0.02, 0.018, 0.016), rough=0.7):
    chip = n.ss(n.noise(420.0, 4.0), 0.36, 0.42)
    return dict(color=n.mix((0.2, 0.18, 0.15), color, chip), rough=rough, normal=None)


def card(n, color, print_=None, damp=0.8):
    """Printed carton: fibres, crushed corners gone to grey board, a tide mark where it stood in water."""
    f = n.noise(700.0, 3.0)
    col = n.mix([c * 0.86 for c in color], color, n.ss(n.noise(30.0, 6.0), 0.35, 0.65))
    e = n.mul(n.edges(0.0014), n.ss(n.noise(150.0, 5.0), 0.34, 0.56))
    col = n.mix(col, (0.36, 0.31, 0.23), n.mul(e, 0.9))
    scuff = n.mul(n.ss(n.noise(190.0, 4.0, stretch=(1, 1, 0.3)), 0.66, 0.74), n.ss(n.noise(28.0, 4.0), 0.52, 0.66))
    col = n.mix(col, (0.34, 0.29, 0.22), n.mul(scuff, 0.6))
    tide = n.add(n.sub(n.z, 0.014), n.mul(n.sub(n.noise(45.0, 5.0), 0.5), 0.022))
    wet = n.ss(tide, 0.003, -0.002)
    col = n.mix(col, n.mix(col, (0.5, 0.44, 0.35), 1.0, "MULTIPLY"), n.mul(wet, damp))
    col = n.mix(col, (0.1, 0.075, 0.045), n.mul(n.mul(n.ss(tide, -0.002, 0.002), n.ss(tide, 0.0045, 0.002)), 0.6 * damp))
    col = n.mix(col, (0.03, 0.024, 0.016), n.mul(n.ss(n.occlusion(0.006, 12), 0.7, 0.25), 0.8))
    return dict(color=col, rough=n.sub(0.72, n.mul(wet, 0.25)), normal=n.bump(n.add(n.mul(f, 0.3), n.mul(n.noise(60.0, 4.0), 0.7)), 0.35, 0.0006, soft(n, 0.0007)))


def moulded(n, color, rough=0.42, scuffs=0.7):
    """Moulded plastic with a leather grain, whitened where it has been knocked."""
    d, _ = n.cell(620.0, vec=n.warp(300.0, 0.0015))
    col = n.mix([c * 0.8 for c in color], [min(1, c * 1.15) for c in color], n.ss(n.noise(14.0, 5.0), 0.35, 0.65))
    e = n.mul(n.edges(0.003), n.ss(n.noise(80.0, 5.0), 0.38, 0.58))
    col = n.mix(col, [min(1, c * 0.6 + 0.24) for c in color], n.mul(e, scuffs))
    mud = n.math("MAXIMUM", n.mul(n.ss(n.occlusion(0.012, 12), 0.75, 0.3), 0.9), n.mul(n.ss(n.noise(18.0, 7.0), 0.55, 0.72), 0.55))
    col = n.mix(col, (0.075, 0.062, 0.042), mud)
    return dict(color=col, rough=n.add(rough, n.mul(mud, 0.35)), normal=n.bump(n.ss(d, 0.0, 0.5), 0.3, 0.0004, soft(n, 0.0012)))


def fabric(n, color, scale=0.0016):
    """Woven nylon, tight and slightly shiny, grey with handling at its edges."""
    x, y, z = n.math("SINE", n.mul(n.x(), 2 * math.pi / scale)), n.math("SINE", n.mul(n.z, 2 * math.pi / scale)), n.noise(26.0, 6.0)
    w = n.mul(x, y)
    col = n.mix([c * 0.72 for c in color], [min(1, c * 1.2) for c in color], n.ss(n.add(n.mul(w, 0.25), z), 0.3, 0.75))
    col = n.mix(col, [min(1, c * 0.7 + 0.12) for c in color], n.mul(n.mul(n.edges(0.004), n.ss(n.noise(60.0, 5.0), 0.38, 0.6)), 0.6))
    mud = n.mul(n.add(n.ss(n.sub(0.05, n.z), -0.02, 0.05), n.ss(n.occlusion(0.02, 12), 0.75, 0.3)), n.ss(n.noise(24.0, 7.0), 0.4, 0.62))
    col = n.mix(col, (0.08, 0.066, 0.045), n.mul(mud, 0.75))
    return dict(color=col, rough=n.add(0.55, n.mul(mud, 0.25)), normal=n.bump(w, 0.3, 0.0003))


def foil(n, color=(0.42, 0.4, 0.34)):
    """A laminated sachet: crinkled, crimped, printed over."""
    k = n.ss(n.math("ABSOLUTE", n.sub(n.noise(38.0, 7.0, rough=0.62), 0.5)), 0.03, 0.0)
    col = n.mix(color, [c * 0.72 for c in color], n.ss(n.noise(22.0, 6.0), 0.4, 0.7))
    col = n.mix(col, [min(1, c * 1.35) for c in color], n.mul(k, 0.5))
    col = n.mix(col, (0.08, 0.065, 0.045), n.mul(n.ss(n.noise(26.0, 7.0), 0.56, 0.7), 0.55))
    return dict(color=col, rough=n.add(0.3, n.mul(n.noise(50.0, 4.0), 0.2)), normal=n.bump(n.add(k, n.mul(n.noise(60.0, 6.0), 1.4)), 0.5, 0.0009))


def gauze(n, color=(0.5, 0.47, 0.4)):
    x, y = n.math("SINE", n.mul(n.attr("run"), 2 * math.pi / 0.0013)), n.math("SINE", n.mul(n.z, 2 * math.pi / 0.0013))
    col = n.mix([c * 0.6 for c in color], color, n.ss(n.math("MAXIMUM", x, y), 0.0, 0.8))
    col = n.mix(col, (0.2, 0.16, 0.1), n.mul(n.ss(n.noise(35.0, 6.0), 0.55, 0.72), 0.5))
    return dict(color=col, rough=0.9, normal=n.bump(n.math("MAXIMUM", x, y), 0.6, 0.0004))


def hull(n, color=(0.17, 0.012, 0.01)):
    rib = n.math("SINE", n.mul(n.attr("round"), 44.0))
    col = n.mix(color, [c * 1.7 for c in color], n.ss(rib, 0.0, 1.0))
    col = n.mix(col, (0.05, 0.03, 0.02), n.mul(n.ss(n.noise(90.0, 6.0), 0.58, 0.7), 0.6))
    return dict(color=col, rough=0.33, flesh=0.25, normal=n.bump(rib, 0.4, 0.0002))


def brass(n):
    return gunmetal(n, (0.5, 0.33, 0.125), 0.26, (0.68, 0.48, 0.2), 0.5, 0.2, 0.75, 0.0004)


def forged(n):
    """Old iron: scale, brown rust, polished where three hundred years of fingers held it."""
    rust = n.ss(n.noise(130.0, 7.0), 0.42, 0.62)
    col = n.mix((0.12, 0.11, 0.1), n.mix((0.095, 0.036, 0.013), (0.03, 0.014, 0.008), n.noise(240.0, 5.0)), rust)
    rub = n.mul(n.edges(0.0011), n.ss(n.noise(120.0, 4.0), 0.3, 0.55))
    col = n.mix(col, (0.42, 0.4, 0.37), n.mul(rub, 0.85))
    return dict(color=col, rough=n.sub(n.add(0.42, n.mul(rust, 0.35)), n.mul(rub, 0.2)), metal=n.sub(1.0, n.math("GREATER_THAN", n.sub(rust, rub), 0.4)),
                normal=n.bump(n.add(n.noise(300.0, 6.0), n.mul(n.noise(60.0, 5.0), 1.5)), 0.6, 0.0005, soft(n, 0.0006)))


def flat(n, color, rough=0.5):
    col = n.mix(color, [c * 0.7 for c in color], n.ss(n.noise(60.0, 6.0), 0.5, 0.7))
    col = n.mix(col, (0.06, 0.05, 0.035), n.mul(n.ss(n.noise(35.0, 7.0), 0.6, 0.74), 0.5))
    return dict(color=col, rough=rough, normal=n.bump(n.noise(200.0, 4.0), 0.15, 0.0003, soft(n, 0.0005)))


# ── Bench tools ──────────────────────────────────────────────────────────────────
MATS = {}


def mat(key, recipe=None, **k):
    if key not in MATS:
        MATS[key] = paint.finish(key, recipe, **k)
    return MATS[key]


class Bench:
    """Collects what belongs to one part of the thing: its light mesh and its dense, painted one."""

    def __init__(self):
        self.low, self.high = [], []

    def add(self, low, high, m):
        self.low.append(low)
        self.high.append(r.dress(high, m))

    def both(self, make, m):
        """make(dense) builds it, once plain and once fine."""
        self.add(make(False), make(True), m)
        return self.high[-1]

    def same(self, ob, m, dense=0):
        hi = sc.subdivided(ob, dense, ob.name) if dense else sc.evaluated(ob, ob.name)
        self.add(ob, hi, m)

    def paint_on(self, ob, m, on=None, proud=0.0003):
        """Only painted: lettering and labels, on the dense side alone; laid on the surface `on` if given."""
        if on is not None:
            V = coords(ob.data)
            for i, v in enumerate(V):
                hit, at, nn, _ = on.closest_point_on_mesh(tuple(sc.to_b(v[None])[0]))
                if hit:
                    V[i] = sc.to_e(np.array([at[:]]))[0] + sc.to_e(np.array([nn[:]]))[0] * proud
            set_coords(ob.data, V)
        self.high.append(r.dress(ob, m))

    def pair(self, name, ext=0.0012):
        lo, hi = r.join(self.low, name), r.join(self.high, name + "_high")
        him.rigid(lo, 0)
        lo["ext"] = ext
        return lo, hi


def lettering(text, at, right, up, height, font=None, proud=0.00012, align="CENTER", spacing=1.0):
    """Words as a thin raised print on whatever the plane through `at` lies on (engine axes)."""
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.size, c.align_x, c.align_y, c.space_character = text, height * 1.4, align, "CENTER", spacing
    c.resolution_u = 6
    if font:
        c.font = bpy.data.fonts.load(str(FONTS / font), check_existing=True)
    o = bpy.data.objects.new("t", c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    V = np.array([v.co[:] for v in me.vertices]) if len(me.vertices) else np.zeros((0, 3))
    F = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o)
    right, up = np.asarray(right, float), np.asarray(up, float)
    out = np.cross(right, up)
    P = np.asarray(at, float) + V[:, :1] * right + V[:, 1:2] * up + out * proud
    ob = sc.new_object("print", P, F)
    ob.data.polygons.foreach_set("use_smooth", np.zeros(len(F), bool))
    return ob


def patch(at, right, up, w, h, proud=0.00008, n=12):
    """A rectangle of print, in n x n pieces so it can follow what it's stuck to."""
    right, up = np.asarray(right, float), np.asarray(up, float)
    out = np.cross(right, up)
    at = np.asarray(at, float) + out * proud
    V = [at + right * ((i / n - 0.5) * w) + up * ((j / n - 0.5) * h) for j in range(n + 1) for i in range(n + 1)]
    return sc.new_object("patch", V, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)])


def lathe(name, profile, at, axis, sides):
    """Turned on a lathe: profile = [(along, radius)] about an axis from `at`."""
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    x = np.cross(axis, [0.3, 0.9, 0.31])
    x /= np.linalg.norm(x)
    y = np.cross(axis, x)
    V, F, A = [], [], []
    m = len(profile)
    for a, q in profile:
        for k in range(sides):
            g = 2 * math.pi * k / sides
            V.append(np.asarray(at) + axis * a + (x * math.cos(g) + y * math.sin(g)) * q)
            A.append(g)
    F = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(m - 1) for k in range(sides)]
    F += [tuple(range(sides))[::-1], tuple((m - 1) * sides + k for k in range(sides))]
    ob = sc.new_object(name, V, F)
    attr(ob.data, "round", A)
    return ob


ROUND = [(0, 0.0032), (0.0002, 0.0044), (0.0003, 0.0049), (0.0014, 0.005), (0.0016, 0.0044), (0.0022, 0.0044), (0.003, 0.0049), (0.0188, 0.00477), (0.0191, 0.00472)]
BULLET = [(0.0191, 0.0045), (0.022, 0.0045), (0.0245, 0.0041), (0.027, 0.003), (0.0288, 0.0015), (0.0294, 0.0003)]


def cartridge(b, at, axis):
    """A 9 mm round: brass case with its extractor groove and primer, a copper nose."""
    at, axis = np.asarray(at, float), np.asarray(axis, float) / np.linalg.norm(axis)
    b.both(lambda d: lathe("case", ROUND, at, axis, 40 if d else 10), mat("brass", brass))
    b.both(lambda d: lathe("nose", BULLET, at, axis, 40 if d else 10), mat("copper", gunmetal, color=(0.42, 0.18, 0.09), rough=0.3, bright=(0.55, 0.28, 0.15), wear=0.4, grime=0.6))
    b.paint_on(lathe("primer", [(-0.0001, 0.0022), (0.0001, 0.0021)], at, axis, 24), mat("steel_dull", gunmetal, color=(0.36, 0.35, 0.33)))


def shotshell(b, at, axis):
    """A 12-gauge shell: brass head, ribbed red hull, the end folded into a star."""
    at, axis = np.asarray(at, float), np.asarray(axis, float) / np.linalg.norm(axis)
    head = [(0, 0.0095), (0.0002, 0.0112), (0.0014, 0.0113), (0.0018, 0.0102), (0.0155, 0.0101), (0.016, 0.0099)]
    body = [(0.016, 0.0097), (0.057, 0.0096), (0.0592, 0.0092), (0.0602, 0.0078), (0.0588, 0.004), (0.0575, 0.0004)]
    b.both(lambda d: lathe("head", head, at, axis, 48 if d else 14), mat("brass", brass))
    b.both(lambda d: lathe("hull", body, at, axis, 96 if d else 14), mat("hull", hull))
    x = np.cross(axis, [0.2, 0.7, 0.6])
    x /= np.linalg.norm(x)
    y = np.cross(axis, x)
    for k in range(6):   # the crimp's creases
        g = 2 * math.pi * k / 6
        d_ = x * math.cos(g) + y * math.sin(g)
        b.paint_on(r.tube("crimp", [at + axis * 0.0592 + d_ * 0.0008, at + axis * 0.0604 + d_ * 0.0076], 0.00035, 6), mat("crimp", flat, color=(0.05, 0.005, 0.005)))


# ── The guns ─────────────────────────────────────────────────────────────────────
def licensed(key):
    """A model from the ledger, as {object name: its mesh in the file's own space}."""
    import sketchfab
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(sketchfab.model_path(key)))
    out = {}
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            out[o.name] = (np.array([o.matrix_world @ v.co for v in o.data.vertices]), [tuple(p.vertices) for p in o.data.polygons])
    for o in set(bpy.data.objects) - before:
        bpy.data.objects.remove(o)
    return out


def metalwork(name, V, F, angle=32):
    """Engine-space points as a hard-edged mesh (corners sharper than `angle` stay corners)."""
    k = np.round(V / 2e-6).astype(np.int64)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    F2 = [f for f in (tuple(dict.fromkeys(int(inv[i]) for i in f)) for f in F) if len(f) >= 3]
    ob = sc.new_object(name, V[first], F2)
    ob.data.set_sharp_from_angle(angle=math.radians(angle))
    return ob


pistol_at = lambda u, v, w: np.stack(np.broadcast_arrays(np.asarray(w) * MM, P_Y0 - np.asarray(u) * MM, P_Z0 - np.asarray(v) * MM), -1)
rifle_at = lambda u, v, w: np.stack(np.broadcast_arrays(np.asarray(w) * MM, R_Y0 - np.asarray(u) * MM, R_Z0 - np.asarray(v) * MM), -1)


def side_of(obs, at, u, v, sign):
    """Where a gun's flank is at (u, v), in mm across: what lettering is cut into."""
    best = 0.0
    for ob in obs:
        me, inverse = ob.data, None
        a, b = at(u, v, 60 * sign), at(u, v, 0)
        hit, loc, _, _ = ob.ray_cast(tuple(sc.to_b(a[None])[0]), tuple(sc.to_b((b - a)[None])[0] / np.linalg.norm(b - a)))
        if hit:
            best = max(best, abs(sc.to_e(np.array([loc[:]]))[0][0]) / MM)
    return best * sign


def pistol():
    """The Corvo C9: satin stainless slide and barrel over a greyer alloy frame, black controls."""
    M = licensed("pistol")
    scale = 202.0 / 14.9957
    pick = lambda *k: [n for n in M if any(n.startswith(x) for x in k)]
    bore = (M[pick("LP *Threaded* Barrel_")[0]][0][:, 1].min() + M[pick("LP *Threaded* Barrel_")[0]][0][:, 1].max()) / 2
    T = M[pick("LP *Threaded* Barrel_")[0]][0]
    mz = T[T[:, 0] < T[:, 0].min() + 0.4]
    bore, mid = (mz[:, 1].min() + mz[:, 1].max()) / 2, (mz[:, 2].min() + mz[:, 2].max()) / 2
    def place(V, shift=None):
        if shift is not None:   # (the spare barrel lies the other way up in the file)
            V = V * [1, -1, -1] + shift
        return gunfit.pistol(pistol_at(6 + (6.8359 - V[:, 0]) * scale, -(V[:, 1] - bore) * scale, (V[:, 2] - mid) * scale))
    inox = mat("inox", gunmetal, color=(0.47, 0.465, 0.45), rough=0.3)
    alloy = mat("alloy", gunmetal, color=(0.2, 0.2, 0.205), rough=0.42, bright=(0.5, 0.49, 0.47), brush=0.1)
    black = mat("black", gunmetal, color=(0.028, 0.028, 0.03), rough=0.4, bright=(0.33, 0.32, 0.3), brush=0.1, wear=0.7)
    rub = mat("grip", grip)
    fixed, moving, load = Bench(), Bench(), Bench()
    slide = None
    def put(b, name, m, shift=None):
        V, F = M[name]
        o = metalwork("m", place(V, shift), F)
        b.same(o, m)
        return o
    slide = put(moving, pick("LP *Standart* Slide_")[0], inox)
    put(moving, pick("LP Standart Slide Extractor_")[0], black)
    for n in pick("LP Parts Slide Left Safety_", "LP Parts Slide Right Safety 1", "LP Parts Slide Right Safety 2", "LP Parts Front Sight Round Stock_", "LP Parts Tail Sight Stock_", "LP Parts Tail Sight Screw_", "LP Standart Slide Part_"):
        put(moving, n, black)
    frame = put(fixed, pick("LP *Standart* Frame_")[0], alloy)
    put(fixed, pick("LP *Flush* Barrel_")[0], inox, (4.3348, -4.2202, 0.3209))
    put(fixed, pick("LP *Standart* Guide Rod_")[0], black)
    for n in pick("LP Stock Grip Left_", "LP Stock Grip Right_"):
        put(fixed, n, rub)
    for n in pick("LP Hammer Axis_", "LP Parts Standart Hammer_", "LP Parts Mag Release Left_", "LP Parts Mag Release Right_", "LP Parts Slide Stop_", "LP Parts Trigger_", "LP Parts Trigger Bar_",
                  "LP Parts Disassembly Button_", "LP Parts Disassembly Latch_", "LP Parts Disassembly Lever 1", "LP Parts Disassembly Lever 2", "LP Trigger Pin 2", "LP Parts Trigger Pin001"):
        put(fixed, n, black)
    put(load, pick("LP Magazine002_")[0], black)
    put(load, pick("LP Magazine Stock Pad002_")[0], rub)
    cut = mat("cut", ink)
    for text, u, v, h in (("ARMI CORVO  -  GARDONE V.T.", 118, -3.6, 3.0), ("MOD. C9  -  CAL. 9 mm PARABELLUM", 118, -8.8, 2.4)):
        for sg in (-1, 1):
            if sg > 0 and v < -5:
                continue
            w = side_of([slide], pistol_at, u, v, sg)
            moving.paint_on(lettering(text, pistol_at(u, v, w), (0, -sg, 0), (0, 0, -1), h * MM * 0.72, spacing=1.12), cut, slide, 0.0002)
    w = side_of([frame], pistol_at, 150, -23, -1)
    fixed.paint_on(lettering("C9 41067 Z", pistol_at(150, -23, w), (0, 1, 0), (0, 0, -1), 0.0019, spacing=1.15), cut, frame, 0.0002)
    white, red = mat("white", flat, color=(0.6, 0.58, 0.52)), mat("red", flat, color=(0.4, 0.01, 0.008))
    return dict(fixed=fixed, moving=moving, load=load), dict(white=white, red=red)


def shotgun():
    """The Halvorsen Model 79: blued steel gone brown and bright at the edges, oiled walnut."""
    M = licensed("shotgun")
    pick = lambda k: next(n for n in M if n.startswith(k))
    B = M[pick("R870_BarrelMag_B20M4_WM_")][0]
    mz = B[B[:, 0] < B[:, 0].min() + 0.02]
    top = mz[mz[:, 2] > mz[:, 2].max() - 0.03]
    bore_y, base = (B[:, 1].min() + B[:, 1].max()) / 2, M[pick("R870_Base_")][0]
    front = B[(B[:, 0] < -0.58) & (B[:, 0] > -0.5955)]
    bore_z = None
    # the bore's height: the middle of the barrel's tube a hand behind the muzzle
    s = B[np.abs(B[:, 0] + 0.5971) < 0.0006]
    bore_z = (s[:, 2].min() + s[:, 2].max()) / 2
    bore_y = (s[:, 1].min() + s[:, 1].max()) / 2
    back = 0.1074   # the receiver's back
    def place(V):
        V = V.copy()
        V[:, 0] += np.clip((-0.36 - V[:, 0]) / 0.17, 0, 1) * 0.038      # an 18.5-inch barrel, not 20
        return gunfit.shotgun(rifle_at((back - V[:, 0]) / MM, (V[:, 2] - bore_z) / MM, (V[:, 1] - bore_y) / MM))
    blued = mat("blued", gunmetal, color=(0.05, 0.053, 0.06), rough=0.24, bright=(0.42, 0.4, 0.37), brush=0.35, wear=0.75)
    bright = mat("bolt", gunmetal, color=(0.42, 0.41, 0.39), rough=0.24)
    gold = mat("gold", gunmetal, color=(0.45, 0.3, 0.1), rough=0.28, bright=(0.6, 0.45, 0.2))
    wood = mat("walnut", walnut)
    fixed, moving, load = Bench(), Bench(), Bench()
    def put(b, name, m, angle=32):
        V, F = M[pick(name)]
        o = metalwork("m", place(V), F, angle)
        b.same(o, m)
        return o
    rec = put(fixed, "R870_Base_", blued)
    for n in ("R870_BarrelMag_B20M4_WM_", "R870_MagB_", "R870_Safety_", "R870_ABL_"):
        put(fixed, n, blued)
    put(fixed, "R870_Carrier_", bright)
    put(fixed, "R870_Trigger_", gold)
    for b, n in ((fixed, "R870_GunButt_WM2"), (moving, "R870_HandGuard_WM2")):
        put(b, n, wood)
        hi = b.high[-1]
        V, N = coords(hi.data), normals(hi.data)
        u, v = -(V[:, 1] - R_Y0) / MM, -(V[:, 2] - R_Z0) / MM
        side = np.abs(N[:, 0]) > 0.35
        if b is moving:
            c, hu, hv = (u.min() + u.max()) / 2, (np.ptp(u)) * 0.36, 9.0
            inside = np.minimum(hu - np.abs(u - c), hv - np.abs(v - v.mean()))
        else:
            inside = np.minimum(26 - np.abs(u + 62), 9 - np.abs(v + 33 + 0.32 * (u + 62)))
        attr(hi.data, "check", ss(inside, 0.0, 0.8) * side)
        attr(hi.data, "ca", (u * 0.94 + v * 0.55) * MM)
        attr(hi.data, "cb", (u * 0.94 - v * 0.55) * MM)
    put(moving, "R870_mechanism_", bright)
    shotshell(load, rifle_at(135, -27, 0) + np.array([0, 0, 0]), (0, -1, 0))
    cut = mat("cut", ink)
    for text, u, v, h in (("HALVORSEN  MODEL 79", 78, -14, 3.6), ("12 GA. - 2 3/4 IN. SHELLS", 78, -20.5, 2.1)):
        w = side_of([rec], rifle_at, u, v, -1)
        fixed.paint_on(lettering(text, rifle_at(u, v, w), (0, 1, 0), (0, 0, -1), h * MM * 0.72, spacing=1.1), cut, rec, 0.0002)
    return dict(fixed=fixed, moving=moving, load=load), {}


# ── The case ─────────────────────────────────────────────────────────────────────
X, Y, Z = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])
RIGHT, UP, FRONT_UP = X, Y, -Z   # print on a front face: RIGHT, UP; on a top face: RIGHT, FRONT_UP


def carton(b, c, h, m, puff=0.0009, seed=1):
    """A card box, its faces no longer quite flat."""
    def make(d):
        o = him.block("carton", c, h, bevel=0.022)
        o = sc.subdivided(o, 5 if d else 2, "carton", True)
        V, N = coords(o.data), normals(o.data)
        q = np.prod(np.clip(1 - np.abs((V - c) / h) ** 2, 0, 1) + (np.abs(N) > 0.7), axis=1)
        set_coords(o.data, V + N * (puff * 1.6 * np.minimum(q, 1) * (0.5 + fbm(V, 16.0, seed, 2)) + 0.0005 * fbm(V, 42.0, seed + 3, 3))[:, None])
        return o
    return b.both(make, m)


def flap(b, a, along, out, w, d, m, curl=0.3):
    """A lid's flap: hinged on the line through a, standing out along `out`."""
    a, along, out = (np.asarray(q, float) for q in (a, along, out))
    n = np.cross(along, out)
    def make(dense):
        k = 24 if dense else 5
        V, F = [], []
        for i in range(k + 1):
            t = i / k
            for sx in (-1, 1):
                for th in (0, 0.0007):
                    V.append(a + along * sx * (w / 2 - 0.001 * t) + out * d * t + n * (curl * d * t * t * 0.5 + th))
        for i in range(k):
            q = i * 4
            F += [(q, q + 2, q + 6, q + 4), (q + 1, q + 5, q + 7, q + 3), (q, q + 4, q + 5, q + 1), (q + 2, q + 3, q + 7, q + 6)]
        F += [(0, 1, 3, 2), (k * 4, k * 4 + 2, k * 4 + 3, k * 4 + 1)]
        o = sc.new_object("flap", V, F)
        bm = bmesh.new()                       # (faces outward whichever way it was hinged)
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        return o
    b.both(make, m)


def ammo():
    b = Bench()
    grey, navy, cream, dark = mat("greycard", card, color=(0.4, 0.375, 0.31)), mat("navy", flat, color=(0.012, 0.022, 0.075)), mat("cream", flat, color=(0.62, 0.58, 0.48)), mat("print", flat, color=(0.02, 0.018, 0.016))
    c, h = np.array([-0.014, 0.0165, 0.0]), np.array([0.052, 0.0165, 0.03])
    box = carton(b, c, h, grey, seed=3)
    stuck = lambda o, m, p=0.0001: b.paint_on(o, m, box, p)
    top, f = c[1] + h[1] + 0.0007, c[2] + h[2] + 0.0009
    stuck(patch((c[0], c[1] - 0.0045, f), RIGHT, UP, 0.1025, 0.0145), navy, 0.0001)
    stuck(patch((c[0] + h[0] + 0.0009, c[1] - 0.0045, 0), -Z, UP, 0.0585, 0.0145), navy, 0.0001)
    stuck(lettering("9 mm PARABELLUM", (c[0], c[1] - 0.0045, f), RIGHT, UP, 0.0062, proud=0.0003, spacing=1.05), cream, 0.0002)
    stuck(lettering("VOS MUNITIE  -  AMSTERDAM", (c[0], c[1] + 0.0088, f), RIGHT, UP, 0.0036, proud=0.0002, spacing=1.1), dark, 0.0002)
    stuck(lettering("50 PATRONEN", (c[0], top, 0.012), RIGHT, FRONT_UP, 0.0072, proud=0.0002), dark, 0.0002)
    stuck(lettering("VOLMANTEL  8,0 g", (c[0], top, 0.0225), RIGHT, FRONT_UP, 0.0034, proud=0.0002, spacing=1.1), dark, 0.0002)
    stuck(patch((c[0], top, -0.008), RIGHT, FRONT_UP, 0.09, 0.013), navy, 0.0001)
    stuck(lettering("VOS", (c[0], top, -0.008), RIGHT, FRONT_UP, 0.009, proud=0.0003, spacing=1.6), cream, 0.0002)
    cartridge(b, (0.054, 0.0, 0.021), (0, 1, 0))
    cartridge(b, (0.0665, 0.0, 0.007), (0, 1, 0))
    cartridge(b, (0.048, 0.0052, 0.043), (0.92, 0, -0.38))
    return b


def shells():
    b = Bench()
    red, black, cream = mat("redcard", card, color=(0.24, 0.028, 0.02)), mat("band", flat, color=(0.012, 0.011, 0.011)), mat("cream", flat, color=(0.62, 0.55, 0.4))
    board = mat("board", card, color=(0.3, 0.25, 0.18))
    c, h = np.array([0.0, 0.034, -0.024]), np.array([0.056, 0.034, 0.032])
    # an open tray: four walls, a floor, the lid folded back, shells standing in it
    t = 0.0011
    for at, sz in (((c[0], 0.034, c[2] + h[2]), (h[0], h[1], t)), ((c[0], 0.034, c[2] - h[2]), (h[0], h[1], t)), ((c[0] - h[0], 0.034, c[2]), (t, h[1], h[2])), ((c[0] + h[0], 0.034, c[2]), (t, h[1], h[2])), ((c[0], t, c[2]), (h[0], t, h[2]))):
        carton(b, np.array(at), np.array(sz), red, 0.0, 5)
    flap(b, (c[0], 0.068, c[2] - h[2]), X, (0, 0.55, -0.83), 0.111, 0.062, red, 0.25)
    flap(b, (c[0] - h[0], 0.068, c[2]), Z, (-0.94, 0.34, 0), 0.06, 0.03, board, -0.4)
    flap(b, (c[0] + h[0], 0.068, c[2]), -Z, (0.98, 0.1, 0), 0.06, 0.03, board, -0.7)
    for i in range(4):
        for j in range(2):
            if (i, j) != (2, 1):
                shotshell(b, (c[0] - 0.039 + 0.026 * i, 0.0655, c[2] - 0.0135 + 0.0265 * j), (0, -1, 0))
    f = c[2] + h[2] + t + 0.0005
    b.paint_on(patch((0, 0.0225, f), RIGHT, UP, 0.111, 0.018), black)
    b.paint_on(lettering("12 GA", (-0.014, 0.0475, f), RIGHT, UP, 0.0185, proud=0.0002), cream)
    b.paint_on(lettering("2 3/4\n70 mm", (0.037, 0.0475, f), RIGHT, UP, 0.0062, proud=0.0002), cream)
    b.paint_on(lettering("HAGELPATRONEN  -  00 BUCK", (0, 0.0225, f), RIGHT, UP, 0.0047, proud=0.0003, spacing=1.04), cream)
    b.paint_on(lettering("VOS MUNITIE   25 STUKS", (0, 0.0075, f), RIGHT, UP, 0.0037, proud=0.0002, spacing=1.1), cream)
    shotshell(b, (-0.052, 0.0113, 0.03), (0.98, 0, 0.2))
    shotshell(b, (0.006, 0.0113, 0.045), (0.96, 0, -0.27))
    shotshell(b, (-0.034, 0.0113, 0.062), (0.99, 0, 0.1))
    return b


def crossed(b, at, right, up, size, m, bar=0.32, proud=0.0004, on=None):
    """The white cross of a first-aid sign."""
    b.paint_on(patch(at, right, up, size, size * bar, proud), m, on, proud)
    b.paint_on(patch(at, right, up, size * bar, size, proud * 1.05), m, on, proud * 1.05)


def med_s():
    """A sterile dressing in its sachet, and a roll of gauze already started."""
    b = Bench()
    green, white, dark = mat("green", flat, color=(0.012, 0.12, 0.045)), mat("white", flat, color=(0.66, 0.65, 0.6)), mat("print", flat, color=(0.02, 0.02, 0.02))
    w, d = 0.058, 0.043
    lean = np.array([0, 0.94, -0.34]) / np.linalg.norm([0, 0.94, -0.34])
    out = np.cross(X, lean)
    c = np.array([-0.012, 0.0405, 0.0])
    def pack(dense):
        nu, nv = (150, 110) if dense else (22, 16)
        V, F = [], []
        for sg in (1, -1):
            for j in range(nv + 1):
                for i in range(nu + 1):
                    x, y = i / nu * 2 - 1, j / nv * 2 - 1
                    full = max(0.0, 1 - abs(x) ** 5) * max(0.0, 1 - abs(y / 0.86) ** 4) if abs(y) < 0.86 else 0.0
                    crimp = 0.0006 * math.sin(x * 150) if abs(y) > 0.87 else 0.0
                    zig = 0.0011 * (abs((x * 26) % 2 - 1) - 0.5) if j in (0, nv) else 0.0
                    p = c + X * x * w + lean * (y * d + zig) + out * (sg * (0.0005 + 0.0105 * full ** 0.55) + crimp)
                    V.append(p)
        n1 = (nu + 1) * (nv + 1)
        q = lambda i, j, s: s * n1 + j * (nu + 1) + i
        for s in (0, 1):
            F += [((q(i, j, s), q(i + 1, j, s), q(i + 1, j + 1, s), q(i, j + 1, s))[::1 if s == 0 else -1]) for j in range(nv) for i in range(nu)]
        o = sc.new_object("pack", V, F)
        P, N = coords(o.data), normals(o.data)
        along = (P - c) @ lean
        full = (np.abs(along) < d * 0.84) * (1 - 0.92 * ss(np.abs(along - 0.0205), 0.0115, 0.0085) * (N @ out > 0))   # (smooth under the label)
        set_coords(o.data, P + N * ((0.0013 * fbm(P, 55.0, 3, 4) + 0.0011 * (1 - 4 * np.abs(fbm(P, 28.0, 8, 3)))) * full)[:, None])
        return o
    bag = b.both(pack, mat("foil", foil))
    face = c + out * 0.0114
    b.paint_on(patch(face + lean * 0.0205, X, lean, 0.108, 0.0155, 0.0008), green, bag, 0.0002)
    b.paint_on(lettering("SNELVERBAND", face + lean * 0.0205 + X * 0.008, X, lean, 0.0072, proud=0.0011, spacing=1.05), white, bag, 0.0003)
    crossed(b, face + lean * 0.0205 - X * 0.044, X, lean, 0.0105, white, proud=0.0003, on=bag)
    for k, (t, h) in enumerate((("STERIEL  10 x 12 cm", 0.0046), ("NIET GEBRUIKEN INDIEN", 0.003), ("VERPAKKING BESCHADIGD IS", 0.003), ("LOT 7714   EXP 03-31", 0.0028))):
        b.paint_on(lettering(t, face + lean * (0.0055 - 0.0066 * k), X, lean, h, proud=0.0009, spacing=1.05), dark, bag, 0.0002)
    def roll(dense):
        n, m = (420, 18) if dense else (34, 3)
        V, F, run = [], [], []
        for i in range(n + 1):
            t = i / n
            a = t * 2 * math.pi * 7
            rr = 0.0045 + 0.0135 * t
            at = np.array([0.058 + rr * math.cos(a), 0, 0.012 + rr * math.sin(a)])
            if t > 0.985:
                at = at + np.array([0.02, 0, 0.008]) * (t - 0.985) / 0.015
            for j in range(m + 1):
                V.append(at + Y * (j / m * 0.052 + 0.0008 * math.sin(a * 3)))
                run.append(0.057 * t * 7)
        F = [(i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j) for i in range(n) for j in range(m)]
        o = sc.new_object("gauze", V, F)
        attr(o.data, "run", run)
        return o
    def body(dense):
        return lathe("core", [(0.0008, 0.0165), (0.002, 0.0181), (0.05, 0.0181), (0.0512, 0.0165)], (0.058, 0, 0.012), Y, 90 if dense else 18)
    g = mat("gauze", gauze)
    b.both(body, g)
    b.high.append(r.dress(roll(True), g))
    return b


def med_m():
    """The first-aid pouch: green nylon, a bound zip, webbing handle, the cross sewn on."""
    b = Bench()
    nylon, bind = mat("nylon", fabric, color=(0.02, 0.11, 0.045)), mat("binding", fabric, color=(0.012, 0.045, 0.022), scale=0.0011)
    white = mat("white", flat, color=(0.66, 0.65, 0.6), rough=0.7)
    c, h = np.array([0, 0.066, 0.0]), np.array([0.096, 0.066, 0.034])
    def pouch(dense):
        o = sc.subdivided(him.block("pouch", c, h, bevel=0.42), 5 if dense else 2, "pouch")
        V, N = coords(o.data), normals(o.data)
        q = np.clip(1 - ((V[:, 0] - c[0]) / h[0]) ** 2, 0, 1) * np.clip(1 - ((V[:, 1] - c[1]) / h[1]) ** 2, 0, 1)
        sag = 0.006 * q * (np.abs(N[:, 2]) > 0.3)
        slack = 1 - np.exp(-((V[:, 1] - 0.106) / 0.012) ** 2)      # (held in by the zip)
        set_coords(o.data, V + N * (slack * (sag + 0.0045 * fbm(V, 17.0, 4, 3) + (0.0022 * (1 - 3.5 * np.abs(fbm(V, 24.0, 7, 3))) if dense else 0)))[:, None])
        return o
    body = b.both(pouch, nylon)
    ring = [(c[0] + (h[0] - 0.0005) * math.copysign(abs(math.cos(a)) ** 0.42, math.cos(a)), 0.106 + 0.002 * math.sin(2 * a), c[2] + (h[2] + 0.0005) * math.copysign(abs(math.sin(a)) ** 0.42, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 49)]
    face = lambda n: np.array([(math.copysign(abs(math.cos(a)) ** 1.6, math.cos(a)), 0, math.copysign(abs(math.sin(a)) ** 1.6, math.sin(a))) for a in np.linspace(0, 2 * math.pi, n)])
    b.both(lambda d: him.band("tape", ring, 0.017, 0.0016, None, 0, 340 if d else 60, face(340 if d else 60)), bind)
    R = r.curve(ring, 420)
    fine = face(420)
    teeth = r.join([him.block("tooth", R[i] + fine[i] * 0.0022, (0.0011, 0.0019, 0.0011), np.cross(Y, fine[i]) + 1e-6, Y) for i in range(0, 420, 2)], "teeth")
    b.high.append(r.dress(teeth, mat("zip", gunmetal, color=(0.3, 0.29, 0.27))))
    steel = mat("zip", gunmetal)
    b.same(him.block("slider", (0.06, 0.106, 0.0385), (0.0052, 0.0042, 0.0028)), steel)
    b.same(him.block("pull", (0.061, 0.092, 0.0408), (0.0035, 0.011, 0.0008)), steel)
    b.both(lambda d: him.band("handle", [(-0.036, 0.128, 0), (-0.034, 0.142, 0), (0, 0.149, 0), (0.034, 0.142, 0), (0.036, 0.128, 0)], 0.02, 0.0022, None, 0, 90 if d else 14, np.array([(-0.55 * math.cos(q), 0.85, 0) for q in np.linspace(0, math.pi, 90 if d else 14)])), bind)
    f = c[2] + h[2] + 0.0072
    crossed(b, (0, 0.063, f), RIGHT, UP, 0.056, white, 0.31, 0.0008, body)
    b.paint_on(lettering("EHBO", (0, 0.0215, f - 0.0014), RIGHT, UP, 0.0115, proud=0.0012, spacing=1.12), white, body, 0.0008)
    return b


def med_l():
    """The wall case: green moulded plastic, ribbed, two latches, the contents list half scraped off."""
    b = Bench()
    green, dark = mat("case", moulded, color=(0.016, 0.105, 0.045)), mat("case_dark", moulded, color=(0.012, 0.03, 0.02))
    white, prt, steel = mat("white", flat, color=(0.66, 0.65, 0.6)), mat("print", flat, color=(0.02, 0.02, 0.02)), mat("latch", gunmetal)
    c, h = np.array([0, 0.11, 0]), np.array([0.16, 0.11, 0.054])
    def shell_(dense):
        o = sc.subdivided(him.block("case", c, h, bevel=0.3), 5 if dense else 1, "case")
        V, N = coords(o.data), normals(o.data)
        if dense:
            seam = np.exp(-((V[:, 2] - 0.004) / 0.0011) ** 2) * (np.abs(N[:, 2]) < 0.6)
            lip = np.exp(-((np.abs(V[:, 2] - 0.004) - 0.0055) / 0.0022) ** 2) * (np.abs(N[:, 2]) < 0.6)
            side = np.abs(N[:, 0]) > 0.7
            rib = side * np.maximum(np.sin(V[:, 1] * 2 * math.pi / 0.016), 0) ** 0.6 * ss(np.abs(V[:, 1] - 0.11), 0.082, 0.075)
            q = np.maximum(np.abs(V[:, 0]) / 0.132, np.abs(V[:, 1] - 0.11) / 0.084)
            panel = ss(q, 1.0, 0.985) * (N[:, 2] > 0.5)
            set_coords(o.data, V + N * (-0.0026 * seam + 0.0018 * lip + 0.0016 * rib - 0.0018 * panel)[:, None])
        return o
    b.both(shell_, green)
    f = c[2] + h[2]
    crossed(b, (-0.052, 0.118, f - 0.0014), RIGHT, UP, 0.088, white, 0.31, 0.0004)
    b.paint_on(lettering("EHBO", (-0.052, 0.049, f - 0.0014), RIGHT, UP, 0.019, proud=0.0004, spacing=1.1), white)
    b.paint_on(patch((0.068, 0.112, f - 0.0014), RIGHT, UP, 0.098, 0.13, 0.0003), white)
    b.paint_on(patch((0.068, 0.165, f - 0.0014), RIGHT, UP, 0.098, 0.022, 0.0005), mat("green", flat, color=(0.012, 0.12, 0.045)))
    b.paint_on(lettering("VERBANDTROMMEL", (0.068, 0.165, f - 0.0014), RIGHT, UP, 0.0068, proud=0.0008), white)
    for k, t in enumerate(("6 SNELVERBAND", "4 HYDROFIEL GAAS", "2 DRUKVERBAND", "1 DRIEKANTE DOEK", "1 SCHAAR", "1 PINCET", "10 PLEISTERS", "1 REDDINGSDEKEN")):
        b.paint_on(lettering(t, (0.024, 0.146 - 0.0098 * k, f - 0.0014), RIGHT, UP, 0.0043, proud=0.0006, align="LEFT"), prt)
    b.paint_on(lettering("IN GEVAL VAN NOOD BEL 112", (0.068, 0.056, f - 0.0014), RIGHT, UP, 0.0046, proud=0.0006), prt)
    b.both(lambda d: r.tube("handle", r.curve([(-0.058, 0.217, 0), (-0.056, 0.238, 0), (-0.044, 0.252, 0), (0, 0.255, 0), (0.044, 0.252, 0), (0.056, 0.238, 0), (0.058, 0.217, 0)], 120 if d else 18), 0.0085, 28 if d else 8,
                            (lambda t, g: 1 + 0.07 * max(0, math.sin(t * 200)) * (0.3 < t < 0.7) * (math.sin(g) < 0)) if d else None), dark)
    for x in (-0.105, 0.105):
        b.same(him.block("plate", (x, 0.2205, 0.004), (0.0155, 0.0014, 0.0185), bevel=0.3), steel)
        b.same(him.block("lever", (x, 0.2236, 0.0065), (0.0105, 0.0016, 0.0135), bevel=0.4), steel)
        b.same(him.block("lip", (x, 0.2255, 0.0195), (0.0105, 0.0028, 0.0011), bevel=0.4), steel)
        for sx in (-1, 1):
            b.high.append(r.dress(lathe("rivet", [(0, 0.0022), (0.0007, 0.002), (0.0011, 0.001)], (x + sx * 0.0125, 0.2218, -0.009), Y, 20), steel))
        b.both(lambda d, x=x: lathe("hinge", [(0, 0.0042), (0.03, 0.0042)], (x - 0.015, 0.0, 0.004), X, 24 if d else 8), dark)
    return b


def key():
    """The cellar key: forged, long as a hand, a paper tag on a loop of string."""
    b = Bench()
    iron = mat("iron", forged)
    def bow(dense):
        n = 200 if dense else 26
        a = np.linspace(0, 2 * math.pi, n)
        p = np.stack([-0.047 + 0.0185 * np.cos(a) * (1 + 0.1 * np.cos(2 * a)), 0.0205 * np.sin(a) * (1 - 0.06 * np.cos(3 * a)), 0 * a], 1)
        return r.tube("bow", p, 0.0042, 28 if dense else 8, lambda t, g: 0.78 + 0.3 * math.cos(g) ** 2, close=False)
    b.both(bow, iron)
    shank = [(0, 0.0034), (0.001, 0.0062), (0.0035, 0.0066), (0.0055, 0.0046), (0.0075, 0.0058), (0.0095, 0.0058), (0.0115, 0.0043), (0.05, 0.0039), (0.083, 0.0039), (0.085, 0.0047), (0.0885, 0.0047), (0.0905, 0.0036), (0.0935, 0.0022)]
    b.both(lambda d: lathe("shank", shank, (-0.031, 0, 0), X, 48 if d else 12), iron)
    for x, y, w, hh, th in ((0.0475, -0.0105, 0.0052, 0.009, 0.0021), (0.036, -0.0085, 0.0036, 0.007, 0.0019), (0.0415, -0.006, 0.0095, 0.0035, 0.0024), (0.0478, -0.0195, 0.0036, 0.0022, 0.0017)):
        b.same(him.block("ward", (x, y, 0), (w, hh, th), bevel=0.2), iron, 0)
    twine, paper, inky = mat("twine", paint.soaked, color=(0.24, 0.19, 0.115), repeat=0.02, grime=0.8), mat("paper", card, color=(0.5, 0.43, 0.3), damp=0.0), mat("inky", flat, color=(0.018, 0.02, 0.05))
    b.both(lambda d: r.tube("string", r.curve([(-0.0615, 0.004, 0.0045), (-0.071, -0.006, 0.006), (-0.0765, -0.026, 0.003), (-0.078, -0.044, 0.0008), (-0.0765, -0.028, -0.002), (-0.069, -0.008, -0.005), (-0.0615, 0.0, -0.0045)], 260 if d else 24),
                            0.00085, 12 if d else 5, (lambda t, g: 1 + 0.2 * abs(math.sin(1.5 * g + t * 180))) if d else None), twine)
    tilt = np.array([0.13, 0.99, 0.0])
    right = np.array([0.99, -0.13, 0.0])
    at = np.array([-0.0815, -0.068, 0.0008])
    def tag(dense):
        o = sc.subdivided(him.block("tag", at, (0.0175, 0.0255, 0.0005), right, tilt, 0.2), 5 if dense else 2, "tag", True)
        V = coords(o.data)
        q = V - at
        set_coords(o.data, V + Z * (0.0022 * np.sin((q @ right) * 60 + (q @ tilt) * 35) + 0.0008 * fbm(V, 60.0, 3, 3))[:, None])
        return o
    label = b.both(tag, paper)
    b.paint_on(r.tube("eyelet", [at + tilt * 0.0195 + right * 0.0026 * math.cos(a) + tilt * 0.0026 * math.sin(a) + Z * 0.0012 for a in np.linspace(0, 2 * math.pi, 30)], 0.0006, 10, None, False), mat("brass", brass))
    b.paint_on(lettering("Kelder", at + tilt * 0.004 + Z * 0.0028, right, tilt, 0.0088, "EBGaramond-Italic.ttf", 0.0), inky, label, 0.00025)
    b.paint_on(lettering("niet uitlenen!", at - tilt * 0.009 + Z * 0.0024, right, tilt, 0.0042, "EBGaramond-Italic.ttf", 0.0), inky, label, 0.00025)
    return b


def staff_pass():
    """A department store's staff pass in its holder, on a red lanyard."""
    b = Bench()
    clear, white, blue, dark = mat("holder", moulded, color=(0.26, 0.27, 0.27), rough=0.2, scuffs=0.4), mat("white", flat, color=(0.62, 0.62, 0.59), rough=0.3), mat("blue", flat, color=(0.012, 0.035, 0.15), rough=0.3), mat("print", flat, color=(0.02, 0.02, 0.02))
    w, h = 0.029, 0.045
    b.same(him.block("holder", (0, 0, 0), (w + 0.003, h + 0.003, 0.0012), bevel=0.3), clear)
    b.same(him.block("slot", (0, h + 0.0065, 0), (0.0125, 0.005, 0.0011), bevel=0.3), clear)
    f = 0.0012
    b.paint_on(patch((0, 0, f), RIGHT, UP, 2 * w, 2 * h, 0.0001), white)
    b.paint_on(patch((0, h - 0.0095, f), RIGHT, UP, 2 * w, 0.019, 0.0002), blue)
    b.paint_on(lettering("DE ZWERM", (0, h - 0.0085, f), RIGHT, UP, 0.0074, "EBGaramond-SemiBold.ttf", 0.0004, spacing=1.12), white)
    b.paint_on(lettering("WARENHUIS - DAM", (0, h - 0.0158, f), RIGHT, UP, 0.0026, proud=0.0003, spacing=1.2), white)
    b.paint_on(patch((0, 0.006, f), RIGHT, UP, 0.0255, 0.031, 0.0002), mat("backdrop", flat, color=(0.16, 0.2, 0.23)))
    skin, hairy, coat = mat("face", flat, color=(0.32, 0.19, 0.13)), mat("hairy", flat, color=(0.035, 0.022, 0.015)), mat("coat", flat, color=(0.02, 0.03, 0.06))
    oval = lambda x, y, a, c, p, m: b.paint_on(sc.new_object("o", [(x + a * math.cos(q), y + c * math.sin(q), f + p) for q in np.linspace(0, 2 * math.pi, 40, endpoint=False)], [tuple(range(40))]), m)
    oval(0, 0.0125, 0.0066, 0.0075, 0.0003, hairy)
    oval(0, -0.0045, 0.0105, 0.0052, 0.00032, coat)
    oval(0, 0.0015, 0.0022, 0.004, 0.00034, skin)
    oval(0, 0.0095, 0.0048, 0.0062, 0.00036, skin)
    oval(0, 0.0162, 0.0054, 0.0026, 0.00038, hairy)
    b.paint_on(lettering("M. Terpstra", (0, -0.0155, f), RIGHT, UP, 0.0054, proud=0.0003), dark)
    b.paint_on(lettering("PERSONEEL  -  MAGAZIJN", (0, -0.0225, f), RIGHT, UP, 0.0027, proud=0.0003, spacing=1.1), dark)
    rr = np.random.default_rng(4)
    x = -0.021
    while x < 0.021:
        bw = rr.choice([0.00035, 0.0007, 0.00105])
        b.paint_on(patch((x, -0.0345, f), RIGHT, UP, bw, 0.0105, 0.0002), dark)
        x += bw + rr.choice([0.0005, 0.0008, 0.0011])
    steel = mat("clip", gunmetal)
    b.both(lambda d: r.tube("ring", [(0.0048 * math.sin(a), h + 0.0075 + 0.0062 * (1 - math.cos(a)), 0.0018 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 60 if d else 12)], 0.0009, 12 if d else 5, None, False), steel)
    b.same(him.block("swivel", (0, h + 0.0225, 0), (0.0046, 0.0052, 0.0024), bevel=0.35), steel, 1)
    red = mat("ribbon", fabric, color=(0.2, 0.012, 0.012), scale=0.0011)
    a = np.linspace(0.05, 2 * math.pi - 0.05, 30)
    up = 0.5 - 0.5 * np.cos(a)
    loop = np.stack([0.034 * np.sin(a) * np.sqrt(up) + 0.004 * np.sin(3 * a), h + 0.026 + 0.105 * up, 0.007 * np.sin(2 * a)], 1)
    twist = lambda n: np.array([(math.sin(1.1 * math.sin(q)), 0, math.cos(1.1 * math.sin(q))) for q in np.linspace(0, 2 * math.pi, n)])
    b.both(lambda d: him.band("ribbon", loop, 0.0105, 0.0009, None, 0, 260 if d else 34, twist(260 if d else 34)), red)
    return b


ITEMS = {"ammo": ammo, "shells": shells, "med_s": med_s, "med_m": med_m, "med_l": med_l, "key": key, "pass": staff_pass}
GUNS = {"pistol": pistol, "shotgun": shotgun}
RES = {"pistol": 2048, "shotgun": 2048, "med_l": 1024}
# How far (m) the baker looks either side of the light mesh for the fine one: little on machined parts, which
# lie close to one another; more on what is soft and round, where the two differ by millimetres.
REACH = {"med_s": 0.004, "med_m": 0.01, "med_l": 0.008}


def build(name, look="", res=0):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    made = GUNS[name]()[0] if name in GUNS else {"all": ITEMS[name]()}
    pairs = [b.pair(n, REACH.get(name, 0.0012)) for n, b in made.items()]
    keep = {o.name for p in pairs for o in p}
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name not in keep]:
        sc.drop(o)
    print(f"[gear] {name}: made in {time.time() - t0:.0f}s, {sum(len(l.data.vertices) for l, _ in pairs)} points")
    if look:
        for l, h in pairs:
            l.hide_render = True
        V = np.concatenate([coords(h.data) for _, h in pairs])
        lo, hi = V.min(0), V.max(0)
        c, size = (lo + hi) / 2, np.linalg.norm(hi - lo)
        sc.product(Path(look) / f"gear_{name}.png", c, size, name in GUNS)
        return
    sc.unwrap([l for l, _ in pairs], lambda o, C: np.ones(len(C)), 0.002)
    color, facing, surface = sc.bake(pairs, res or RES.get(name, 1024), (4, 2, 2))
    ch = dwc.Character(np.zeros((1, 3), np.float32), [sc.part_of(l, 1) for l, _ in pairs], [])
    OUT.mkdir(parents=True, exist_ok=True)
    dwc.write(OUT / f"{name}.dwc", ch)
    for k, a in (("color", color), ("facing", facing), ("surface", surface)):
        sc.save_png(OUT / f"{name}_{k}.png", a[..., :3])
    print(f"[gear] {name}: {sum(len(p.pos) for p in ch.parts)} points, done in {time.time() - t0:.0f}s")


def main():
    ap = argparse.ArgumentParser(description="Make and bake what he carries")
    ap.add_argument("names", nargs="+", help="any of " + ", ".join([*GUNS, *ITEMS]) + ", or all")
    ap.add_argument("--look", default="", help="pictures of the models themselves, into this directory, and stop there")
    ap.add_argument("--res", type=int, default=0)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for n in ([*GUNS, *ITEMS] if a.names == ["all"] else a.names):
        build(n, a.look, a.res)


if __name__ == "__main__":
    main()
