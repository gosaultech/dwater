# damned_waters/tools/art/coats.py
"""Purpose: hang the hall's coats up. Real garments (the ones tools/characters cuts for the cast), taken
off, let down where a coat is longer, hooked on a peg by the back of the neck and left to fall against
the wall by Blender's cloth solver. Each is kept as points and faces for manor_props.coats to dress.

  blender -b --factory-startup -P tools/art/coats.py            (needs engine/assets/characters/base)
Cached outside git: pipeline_out/assets/coats/<name>.npz  (pos in metres, y up, z out of the wall, peg at 0).
Libraries: numpy (arrays), Blender's bpy (the cloth).

ELI5: don't sculpt a coat on a hook. Hang one up, wait two seconds, and take its picture.
"""
import sys
import time
from pathlib import Path

import bpy
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "characters"))
import dwc  # noqa: E402

OUT = REPO / "pipeline_out" / "assets" / "coats"
BASE = REPO / "engine" / "assets" / "characters" / "base"
# name: (whose, which parts, size, how much longer below the waist, how much wider, seed)
COATS = {"overcoat": ("survivor", ("shell",), 1.02, 2.1, 1.08, 1), "parka": ("survivor", ("shell",), 0.97, 1.25, 1.03, 12),
         "raincoat": ("survivor", ("shell",), 0.62, 1.7, 1.12, 23), "cardigan": ("woman_dress", ("cardigan",), 1.0, 1.0, 1.0, 4)}


def garment(who, names):
    """The parts as one welded mesh: (points, triangles), z out of the wall."""
    ch = dwc.read(BASE / f"{who}.dwc")
    P, T = [], []
    for p in ch.parts:
        if p.name in names:
            T.append(p.tris + sum(map(len, P)))
            P.append(p.pos)
    part = np.concatenate([np.full(len(p), i) for i, p in enumerate(P)])
    P, T = np.concatenate(P), np.concatenate(T)
    _, first, inv = np.unique(np.round(P * 5e3).astype(int), axis=0, return_index=True, return_inverse=True)
    T = inv.ravel()[T]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    return P[first] * [-1, 1, -1], T, ch.joints * [-1, 1, -1], part[first]


def hang(name, frames=110):
    who, parts, size, longer, wider, seed = COATS[name]
    t0 = time.time()
    P, T, J, part = garment(who, parts)
    neck, hips = J[3], J[0]
    waist = hips[1] + 0.12
    down = np.clip(waist - P[:, 1], 0, None)
    body = np.abs(P[:, 0]) < 0.3
    P[:, 1] -= np.where(body, down * (longer - 1), 0)
    P[:, 0] *= wider
    back = (np.abs(P[:, 0]) < 0.05) & (P[:, 2] < neck[2]) & (part == 0)
    peg = P[back][np.argmax(P[back][:, 1])]
    P = (P - peg) * size
    r = np.random.default_rng(seed)
    P += r.normal(0, 0.0012, P.shape)
    turn = r.normal(0, 0.22)                                   # nobody hangs one up quite straight
    P[:, [0, 1]] = P[:, [0, 1]] @ np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
    P[:, 2] += 0.03 - P[:, 2].min()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, -z, y) for x, y, z in P], [], T.tolist())
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    g = ob.vertex_groups.new(name="pin")
    # the loop inside the collar: a hand's breadth of the back of the neck, of every part that reaches it
    rear = P[:, 2] < np.quantile(P[:, 2], 0.5)
    held = np.concatenate([np.nonzero(part == k)[0][np.argsort(np.hypot(P[part == k][:, 0], P[part == k][:, 1] * 1.6) + 9.0 * ~rear[part == k])[:14 if k == 0 else 60]] for k in np.unique(part)])
    g.add([int(i) for i in held], 1.0, "REPLACE")
    wall = bpy.data.meshes.new("wall")
    wall.from_pydata([(-2, -0.004, -3), (2, -0.004, -3), (2, -0.004, 1), (-2, -0.004, 1)], [], [(0, 1, 2, 3)])
    wo = bpy.data.objects.new("wall", wall)
    bpy.context.scene.collection.objects.link(wo)
    wo.modifiers.new("c", "COLLISION")
    wo.collision.thickness_outer = 0.012
    c = ob.modifiers.new("cloth", "CLOTH")
    s = c.settings
    s.quality, s.mass, s.air_damping = 7, 0.35, 2.0
    s.tension_stiffness = s.compression_stiffness = 22
    s.shear_stiffness, s.bending_stiffness = 12, 1.6
    s.vertex_group_mass, s.pin_stiffness = "pin", 1.0
    q = c.collision_settings
    q.distance_min, q.use_self_collision, q.self_distance_min, q.collision_quality = 0.006, True, 0.004 * size, 3
    c.point_cache.frame_end = frames
    sc = bpy.context.scene
    sc.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    ob.modifiers.new("fine", "SUBSURF").render_levels = 1
    ob.modifiers["fine"].levels = 1
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    V = np.empty(len(m.vertices) * 3)
    m.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)[:, [0, 2, 1]] * [1, 1, -1]
    F = np.array([list(p.vertices) for p in m.polygons])
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / f"{name}.npz", pos=V.astype(np.float32), quads=F.astype(np.int32), rest=P[:0])
    print(f"[coats] {name}: {len(V)} points, {V.min(0).round(2)} to {V.max(0).round(2)}, held {len(held)}, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for k in args or COATS:
        hang(k)
