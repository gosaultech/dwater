# damned_waters/tools/blender/hemd_sim.py
# Purpose: a nightdress that really fell: a cotton one let go at the shoulders and dropped round somebody's feet, kept as it came
# to rest for tools/blender/badhuis.py ("hemd"). The cloth is set up as laken_sim.py's sheets are.
#
#   blender -b --factory-startup -P tools/blender/hemd_sim.py           into pipeline_out/assets/dutch/hemd.npz (about four minutes alone)
#
# The file: v (points, metres, y up, round the origin), uv (metres round, metres down), nu, nv (the grid: nu round, closed; nv down).
#
# ELI5: let go of it and see where it lands.
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laken_sim  # noqa: E402

NU, NV, LONG = 170, 96, 1.08
CUT = [(0.0, 0.17, 0.1), (0.12, 0.2, 0.115), (0.3, 0.17, 0.115), (0.45, 0.19, 0.13), (1.0, 0.36, 0.27)]      # how far down it, half its width, half its depth: neck, bust, waist, hips, hem


def dress():
    """Hanging in the air as it did on her, a little askew, in soft pleats that deepen to the hem."""
    V, uv = [], []
    for j in range(NV):
        t = j / (NV - 1)
        a, b = (np.interp(t, [c[0] for c in CUT], [c[k] for c in CUT]) for k in (1, 2))
        for i in range(NU):
            q = 2 * math.pi * i / NU
            R = 1 + 0.07 * t * math.sin(q * 11 + 2 * noise.noise((math.cos(q), math.sin(q), t))) + 0.09 * noise.noise((math.cos(q) * 1.7, math.sin(q) * 1.7, t * 2.2))
            up = 0.03 + LONG * (1 - t) + 0.05 * math.cos(q) * (1 - t)
            V.append((a * R * math.cos(q) + 0.14 * (1 - t) ** 2, b * R * math.sin(q) + 0.05 * (1 - t), up))
            uv.append((a * q, LONG * t))
    me = bpy.data.meshes.new("hemd")
    me.from_pydata(V, [], [(j * NU + i, (j + 1) * NU + i, (j + 1) * NU + (i + 1) % NU, j * NU + (i + 1) % NU) for j in range(NV - 1) for i in range(NU)])
    ob = bpy.data.objects.new("hemd", me)
    bpy.context.scene.collection.objects.link(ob)
    c = ob.modifiers.new("cloth", "CLOTH")
    s, q = c.settings, c.collision_settings
    s.quality, s.mass, s.air_damping = 8, 0.3, 1.2
    s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = 20, 20, 6, 0.06
    s.tension_damping, s.compression_damping, s.shear_damping, s.bending_damping = 10, 10, 6, 0.4
    q.collision_quality, q.distance_min, q.use_self_collision, q.self_distance_min, q.self_friction = 4, 0.004, True, 0.004, 8.0
    return ob, uv


def main(frames=70):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    bpy.ops.mesh.primitive_plane_add(size=6)
    laken_sim.solid(bpy.context.object, 0.003, 30.0)
    ob, uv = dress()
    ob.modifiers["cloth"].point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    v = np.stack([v[:, 0], np.maximum(v[:, 2], 0.002), -v[:, 1]], -1)
    laken_sim.ART.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(laken_sim.ART / "hemd.npz", v=v.astype(np.float32), uv=np.array(uv, np.float32), nu=NU, nv=NV)
    print(f"[hemd] {v.min(0).round(2).tolist()} {v.max(0).round(2).tolist()}")


if __name__ == "__main__":
    main()
