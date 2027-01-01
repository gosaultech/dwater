# damned_waters/tools/blender/deken_sim.py
# Purpose: wool blankets thrown back on a camp bed, really: gathered up, let go over the foot of the bed and left to slide off its
# side; and the sheet over somebody lying on one ("laken"). For tools/blender/kerk.py's shelter ("veldbedden"). The cloth is set
# up as laken_sim.py's sheets are.
#
#   blender -b --factory-startup -P tools/blender/deken_sim.py [-- 0 1 2 laken]  into pipeline_out/assets/dutch/deken<n>.npz and doek_bed0.npz
#
# Each file: v (points, metres: x across the bed, y up from the floor, z along it, its head at -z), nx, nz (the grid).
#
# ELI5: make the bed badly and photograph it.
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laken_sim  # noqa: E402

NX, NZ, WIDE, LONG, HIGH = 92, 104, 1.35, 1.55, 0.4        # (HIGH: the canvas, as kerk.bed has it)


def gathered(seed):
    """In the air over the bed's foot, already rucked together the way an arm sweeps it."""
    r = random.Random(40 + seed)
    side, cut = (1, -1, 1)[seed % 3], (0.5, 0.62, 0.4)[seed % 3]
    X, Z = np.meshgrid(np.linspace(-WIDE / 2, WIDE / 2, NX), np.linspace(0, LONG, NZ))
    N = np.vectorize(lambda x, z, k: noise.noise((x, z, k)))
    swept = np.clip(1 - Z / LONG + 0.25 * X * side, 0, 1) ** 1.2                    # most at the end that was over the shoulders
    z = -0.12 + r.uniform(-0.1, 0.1) + Z * cut + 0.3 * (Z / LONG) ** 2 + 0.05 * N(X * 1.4, Z * 1.2, seed)
    x = X * (1 - 0.18 * swept) + side * (0.2 + 0.1 * swept)
    y = HIGH + 0.1 + swept * (0.09 + 0.1 * np.sin(Z * 19 + 2.4 * N(X * 1.5, Z * 0.9, seed + 2))) + 0.05 * N(X * 3, Z * 3, seed + 5)
    return np.stack([x, -z, np.maximum(y, HIGH + 0.03)], -1).reshape(-1, 3)


def drop(seed, frames=60):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    bpy.ops.mesh.primitive_plane_add(size=8)
    laken_sim.solid(bpy.context.object, 0.004, 30.0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, HIGH - 0.02))
    bpy.context.object.scale = (0.68, 1.92, 0.04)
    laken_sim.solid(bpy.context.object, 0.006, 26.0)
    me = bpy.data.meshes.new("deken")
    me.from_pydata([tuple(v) for v in gathered(seed)], [], [(j * NX + i, (j + 1) * NX + i, (j + 1) * NX + i + 1, j * NX + i + 1) for j in range(NZ - 1) for i in range(NX - 1)])
    ob = bpy.data.objects.new("deken", me)
    sc.collection.objects.link(ob)
    c = ob.modifiers.new("cloth", "CLOTH")
    s, q = c.settings, c.collision_settings
    s.quality, s.mass, s.air_damping = 8, 0.7, 1.4                                 # (wool: heavier than a sheet, and slower to fold)
    s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = 26, 26, 9, 0.7
    s.tension_damping, s.compression_damping, s.shear_damping, s.bending_damping = 12, 12, 9, 1.0
    q.collision_quality, q.distance_min, q.use_self_collision, q.self_distance_min, q.self_friction = 4, 0.006, True, 0.006, 12.0
    c.point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    v = np.stack([v[:, 0], np.maximum(v[:, 2], 0.004), -v[:, 1]], -1)
    np.savez_compressed(laken_sim.ART / f"deken{seed}.npz", v=v.astype(np.float32), nx=NX, nz=NZ)
    print(f"[deken] {seed}: {v.min(0).round(2).tolist()} {v.max(0).round(2).tolist()}")


def cover(frames=95):
    """A sheet let fall over somebody on a camp bed: over its own two rails, so that it hangs from them and not through them."""
    laken_sim.BED = HIGH + 0.035                                                   # (the body and the sheet start from here)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    bpy.ops.mesh.primitive_plane_add(size=8)
    laken_sim.solid(bpy.context.object, 0.004, 30.0)
    them = laken_sim.body(5)
    them.location.z = laken_sim.BED
    laken_sim.solid(them, 0.008)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.98, HIGH + 0.018))
    bpy.context.object.scale = (0.7, 1.93, 0.045)                                  # (canvas and rails in one, a hair bigger than drawn)
    e = bpy.context.object.modifiers.new("round", "BEVEL")
    e.width, e.segments = 0.018, 4
    laken_sim.solid(bpy.context.object, 0.008)
    ob, uv = laken_sim.sheet("baar", 5)
    ob.modifiers["cloth"].point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    v = np.stack([v[:, 0], np.maximum(v[:, 2], 0.004), -v[:, 1] - 0.98], -1)
    np.savez_compressed(laken_sim.ART / "doek_bed0.npz", v=v.astype(np.float32), uv=uv.astype(np.float32), nx=laken_sim.NX, nz=laken_sim.NZ)
    print(f"[deken] laken: {v.min(0).round(2).tolist()} {v.max(0).round(2).tolist()}")


if __name__ == "__main__":
    for n in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else (0, 1, 2, "laken"):
        cover() if n == "laken" else drop(int(n))
