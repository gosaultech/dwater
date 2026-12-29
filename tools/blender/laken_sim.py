# damned_waters/tools/blender/laken_sim.py
# Purpose: bed sheets that really fell over somebody. Lets a cotton sheet drop onto a body lying on its back (or
# rucks one up and lets it go, for the ones who got up again) and keeps how it came to rest, for tools/blender/bloemen.py
# and the first aid post's stretcher (metro.py).
#
#   blender -b --factory-startup -P tools/blender/laken_sim.py [-- op0 plat1 ...]     into pipeline_out/assets/dutch/doek_<name>.npz
#
# Each file: v (points, metres: x across, y up, z from the head end), uv (across, along), nx, nz (the sheet's grid).
#
# ELI5: instead of sculpting the folds, make the bed badly and photograph it.
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import noise

ART = Path(__file__).resolve().parents[2] / "pipeline_out" / "assets" / "dutch"
NX, NZ, WIDE, LONG = 116, 168, 1.62, 2.36
NAMES = ["op0", "op1", "op2", "plat0", "plat1", "plat2", "baar0"]      # laid over them on the ground, thrown off, over a stretcher
BED, NARROW = 0.2, 1.3                                             # how high a stretcher stands; its blanket is less wide than a sheet


def body(seed):
    """Somebody on their back, arms at their sides, made of round bones melted together: under a sheet nothing else shows."""
    r = random.Random(seed)
    k, lean, tall = r.uniform(0.92, 1.1), r.uniform(-0.05, 0.05), r.uniform(0.97, 1.04)
    parts = []

    def ball(x, z, y, rx, rz, ry, turn=0.0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=(x, -z * tall, y), rotation=(0, 0, turn))
        o = bpy.context.object
        o.scale = (rx, rz, ry)
        parts.append(o)

    def limb(a, b, r0, r1, n=9):
        for i in range(n):
            t = i / (n - 1)
            q = r0 + (r1 - r0) * t
            ball(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, q, max(q, 0.05), q)
    ball(lean, 0.17, 0.105, 0.078, 0.112, 0.1)                       # the head, a brow, a nose, a chin
    ball(lean * 1.2, 0.18, 0.205, 0.016, 0.028, 0.022)
    ball(lean, 0.255, 0.15, 0.04, 0.03, 0.036)
    ball(0, 0.3, 0.08, 0.055, 0.06, 0.055)
    ball(0, 0.52, 0.115, 0.165 * k, 0.2, 0.112 * k)                 # ribs, belly, hips
    ball(0, 0.75, 0.1, 0.145 * k, 0.17, 0.098 * k)
    ball(0, 0.95, 0.1, 0.17 * k, 0.13, 0.1 * k)
    for s in (-1, 1):
        out = r.uniform(0.0, 0.06)
        ball(s * 0.17 * k, 0.4, 0.09, 0.07, 0.08, 0.075)
        limb((s * 0.2 * k, 0.42, 0.08), (s * (0.27 + out) * k, 0.7, 0.06), 0.052, 0.04)
        hand = (s * (0.2 + 0.5 * out), 0.93, 0.12) if r.random() < 0.4 else (s * (0.31 + out) * k, 0.95, 0.045)
        limb((s * (0.27 + out) * k, 0.7, 0.06), hand, 0.042, 0.032)
        ball(hand[0], hand[1] + 0.07, hand[2] - 0.005, 0.045, 0.075, 0.026)
        knee = (s * (0.12 + out * 0.6), 1.38, 0.085 + (0.05 if r.random() < 0.3 else 0.0))
        foot = (s * (0.13 + out), 1.76, 0.06)
        limb((s * 0.1 * k, 1.0, 0.09), knee, 0.082 * k, 0.058)
        limb(knee, foot, 0.056, 0.042)
        limb((foot[0], 1.79, 0.055), (foot[0] + s * r.uniform(0.02, 0.09), 1.83, 0.235), 0.042, 0.03, 7)          # toes up, fallen outward
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    m = ob.modifiers.new("melt", "REMESH")
    m.mode, m.voxel_size = "VOXEL", 0.012
    s = ob.modifiers.new("soft", "SMOOTH")
    s.factor, s.iterations = 0.6, 8
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    return ob


def solid(ob, thick=0.006, rub=18.0):
    ob.modifiers.new("hard", "COLLISION")
    ob.collision.thickness_outer, ob.collision.cloth_friction, ob.collision.damping = thick, rub, 0.6


def sheet(kind, seed):
    """The sheet before it falls: a little rumpled, held over them; or gathered up in someone's fist and thrown off."""
    r = random.Random(seed)
    wide = NARROW if kind == "baar" else WIDE
    X, Z = np.meshgrid(np.linspace(-wide / 2, wide / 2, NX), np.linspace(-0.16, LONG - 0.16, NZ))
    N = np.vectorize(lambda x, z, k: noise.noise((x, z, k)))
    uv = np.stack([X, Z], -1).reshape(-1, 2)
    if kind in ("op", "baar"):
        turn = r.uniform(-0.06, 0.06)
        x, z = X * 0.965 + 0.05 * (Z - 1) * turn * 10, Z * 0.965 + 0.03
        y = 0.34 + BED * (kind == "baar") + 0.03 * N(X * 2.1, Z * 2.1, seed + 0.4) + 0.012 * N(X * 6.0, Z * 6.0, seed + 3.4)
    else:
        a = r.uniform(0.5, 1.1)
        ruck = np.clip((Z - 0.35 + 0.4 * X * r.choice((-1, 1))) / 1.4, 0, 1) ** 1.3
        z = 0.2 + Z * (1 - 0.42 * ruck) + 0.05 * N(X * 1.3, Z * 1.1, seed)
        x = X * (1 - 0.2 * ruck) + 0.3 * a * ruck ** 2 + 0.05 * N(Z * 1.2, X, seed + 9)
        y = 0.12 + ruck * (0.12 + 0.13 * np.sin(Z * 17 + 2.5 * N(X * 1.4, Z * 0.8, seed + 2))) + 0.05 * N(X * 3.0, Z * 3.0, seed + 5)
        y = np.maximum(y, 0.02)
    me = bpy.data.meshes.new("sheet")
    me.from_pydata([tuple(q) for q in np.stack([x, -z, y], -1).reshape(-1, 3)], [], [(j * NX + i, (j + 1) * NX + i, (j + 1) * NX + i + 1, j * NX + i + 1) for j in range(NZ - 1) for i in range(NX - 1)])
    ob = bpy.data.objects.new("sheet", me)
    bpy.context.scene.collection.objects.link(ob)
    c = ob.modifiers.new("cloth", "CLOTH")
    s, q = c.settings, c.collision_settings
    s.quality, s.mass, s.air_damping = 9, 0.42, 1.4
    s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = 26, 26, 9, 0.18
    s.tension_damping, s.compression_damping, s.shear_damping, s.bending_damping = 12, 12, 9, 0.6
    q.collision_quality, q.distance_min, q.use_self_collision, q.self_distance_min, q.self_friction = 5, 0.005, True, 0.004, 9.0
    return ob, uv


def stretcher():
    """Canvas between two poles, for them to lie on."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -1.0, BED - 0.02))
    bpy.context.object.scale = (0.54, 1.9, 0.03)
    solid(bpy.context.object)
    for x in (-0.27, 0.27):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=2.24, location=(x, -1.0, BED), rotation=(math.pi / 2, 0, 0))
        solid(bpy.context.object)


def fall(name, frames=95):
    kind, seed = name.rstrip("0123456789"), 5 + 11 * int(name[-1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    bpy.ops.mesh.primitive_plane_add(size=8)
    solid(bpy.context.object, 0.004, 30.0)
    if kind in ("op", "baar"):
        them = body(seed)
        them.location.z = BED * (kind == "baar")
        solid(them)
    if kind == "baar":
        stretcher()
    ob, uv = sheet(kind, seed)
    ob.modifiers["cloth"].point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    v = np.stack([v[:, 0], np.maximum(v[:, 2], 0.002), -v[:, 1]], -1)
    ART.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(ART / f"doek_{name}.npz", v=v.astype(np.float32), uv=uv.astype(np.float32), nx=NX, nz=NZ)
    print(f"[laken] {name}: {v.min(0).round(2).tolist()} {v.max(0).round(2).tolist()}")


if __name__ == "__main__":
    for nm in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else NAMES:
        fall(nm)
