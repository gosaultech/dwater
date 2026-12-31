# damned_waters/tools/dev/nearby.py
# Purpose: how much of each view is close to the lens, and cut by the frame, BEFORE a final is drawn: standard.py reads that off the
# finished depth plates, which a draft doesn't have. Looks along a few thousand rays from each camera into the scene lookdev.sh kept.
#
#   blender -b pipeline_out/drafts/<room>.blend -P tools/dev/nearby.py -- <room> [a,b] [map]      (seconds; "map" draws where)
#   ... -- <room> cam:x,y,z,lx,ly,lz,fov ...                                            cameras to try, in the room's own metres
#
# ELI5: holding up your thumb to see how much of the view the chair in front of you takes.
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

room, *some = sys.argv[sys.argv.index("--") + 1:]
spec = json.loads((Path(__file__).resolve().parents[2] / "pipeline_out/drafts/specs" / f"{room}.json").read_text())
ox, oz = spec.get("origin", [0.0, 0.0])
reach, NX, NY = (6.0 if spec.get("outdoor") else 3.0), 96, 54
dg = bpy.context.evaluated_depsgraph_get()
things = []                                                   # everything that stands here: what, where, and the box round it
for i in dg.object_instances:
    if i.object.type in ("MESH", "CURVE", "FONT") and i.show_self and not i.object.hide_render:
        W = i.matrix_world.copy()
        box = [W @ Vector(c) for c in i.object.bound_box]
        things.append((i.object.original.name, W, Vector(map(min, *box)), Vector(map(max, *box))))


def close(eye):
    """What has any of its box within reach of the lens (asking a whole street about every ray took minutes)."""
    out = []
    for name, W, lo, hi in things:
        if (Vector(max(lo[k], min(eye[k], hi[k])) for k in range(3)) - eye).length < reach * 1.6:
            out.append((bpy.data.objects[name].evaluated_get(dg), W.inverted(), W.inverted().to_3x3()))
    return [q for q in out if q[0].type == "MESH" and q[0].data.polygons]


tries = [dict(id=q, pos=v[:3], look_at=v[3:6], fov=v[6]) for q in some if q.startswith("cam:") for v in [[float(k) for k in q[4:].split(",")]]]
for s in tries or spec["shots"]:
    if not tries and some and some[0] != "map" and s["id"] not in some[0].split(","):
        continue
    g = lambda p: Vector((p[0] + ox, -(p[2] + oz), p[1]))
    eye, at = g(s["pos"]), g(s["look_at"])
    f = (at - eye).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized()
    u, t = r.cross(f), math.tan(math.radians(s["fov"]) / 2)
    near, rows, edge, here = 0, [], 0, close(eye)
    for j in range(NY):
        row = ""
        for i in range(NX):
            a, b = (2 * (i + 0.5) / NX - 1) * t * 16 / 9, (1 - 2 * (j + 0.5) / NY) * t
            d = (f + r * a + u * b) * reach                   # (its end is `reach` deep into the picture, as the plate counts)
            hit = any(ob.ray_cast(M @ eye, N @ d, distance=(N @ d).length)[0] for ob, M, N in here)
            near += hit
            edge += hit and (i < NX // 8 or i >= NX - NX // 8)
            row += "#" if hit else "."
        rows.append(row)
    print(f"[near] {s['id']}: {near / NX / NY:.1%} within {reach:.0f} m, {edge / (NX // 8 * 2) / NY:.1%} of its edges")
    if "map" in some:
        print("\n".join("[near] " + q for q in rows[::3]))
