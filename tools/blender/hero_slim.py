# damned_waters/tools/blender/hero_slim.py
# Purpose: make a scan fit to stand in a street: one ledger model (tools/assets/models.json) imported at full
# size, cut into its things, stood upright with its nose to +x and its feet on the ground at its real length,
# thinned to what a street can carry, and kept as <key>/<name>.blend for hero_props.py to place.
#
#   blender -b --factory-startup -P tools/blender/hero_slim.py -- [name ...]
#
# ELI5: a statue arrives in a crate, lying down and three times too heavy. This is the unpacking.
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve()
REPO = HERE.parents[2]
sys.path[:0] = [str(REPO / "tools" / "assets"), str(HERE.parent)]
import sketchfab  # noqa: E402

CACHE = REPO / "pipeline_out" / "assets" / "sketchfab"
# name: the model, its real length (m), how many triangles to keep, a half turn if its nose came out at -x,
# and which half of the scan ("side": the sign of what's across the middle) when there are two things in it;
# "px": its pictures no wider than this (small things in a room that has no memory to spare); "drop": a material (or a few)
# whose mesh is left behind (a display stand); "patch": (picture, from, to), a clean piece of a picture laid over a
# maker's name, both as fractions (left, top, right, bottom); "mow": it was scanned on its grass, so what's green
# near the ground goes, and everything lower than this (m)
THINGS = {
    "wreck_blue": dict(key="wreck_blue", length=3.75, keep=420000, flip=True),
    "wreck_wagon": dict(key="wreck_pair", length=4.2, keep=320000, side=1),
    "wreck_white": dict(key="wreck_pair", length=3.95, keep=320000, side=-1),
    "corpse_bag": dict(key="corpse_bag", length=1.86, keep=150000),
    "ambulance": dict(key="ambulance_vito", length=5.35, keep=600000, flip=True,
                      strip=[(-2.62, 0.2, 1.17, 0.5, "chrome"), (-2.62, -0.4, 1.17, 0.5, "chrome"), (2.4, 0.0, 0.85, 0.42, "chrome")]),
    "barge": dict(key="barge", length=21.0, keep=420000),
    "light_tower_site": dict(key="light_tower_site", length=None, keep=60000, pca=False),
    "sandbags_burlap": dict(key="sandbags_burlap", length=None, keep=190000, pca=False),
    "writing_desk": dict(key="writing_desk", length=1.46, keep=130000, pca=False, px=1024),
    "typewriter": dict(key="typewriter", length=0.42, keep=10000, pca=False, px=1024),
    "rowboat": dict(key="rowboat", length=3.3, keep=20000, px=2048),
    "wine_cask": dict(key="wine_cask", length=0.62, keep=20000, pca=False, px=1024, drop="tile", patch=("basecolor", (0.012, 0.225, 0.29, 0.5), (0.31, 0.225, 0.59, 0.5))),
    "hurricane_lamp": dict(key="hurricane_lamp", length=0.2, keep=30000, pca=False, px=1024),
    "truck_cargo": dict(key="truck_cargo", length=6.7, keep=520000, px=4096, mow=0.05),
    "statue_scholar": dict(key="statue_scholar", length=1.25, keep=160000, pca=False),
    "bistro_chair": dict(key="bistro_chair", length=0.475, keep=17000, pca=False, px=1024),
    "patio_heater": dict(key="patio_heater", length=0.483, keep=60000, pca=False, px=1024, drop=("italia_logo", "architecture_logo")),
    "life_vest": dict(key="life_vest", length=0.454, keep=21000, pca=False, px=1024, patch=("basecolor", (0.115, 0.21, 0.23, 0.25), (0.125, 0.145, 0.24, 0.205))),
    "parasol": dict(key="parasol", length=None, keep=20000, pca=False, px=1024),
    "bankers_lamp": dict(key="bankers_lamp", length=0.31, keep=32000, pca=False, px=1024),
}


def coords(me):
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    return v.reshape(-1, 3)


def axis(P):
    """The way a long thing lies on the ground (radians)."""
    q = P[:, :2] - P[:, :2].mean(0)
    w, v = np.linalg.eigh(q.T @ q)
    return math.atan2(v[1, 1], v[0, 1])


def mow(ob, low, name):
    """Take off the ground a thing was scanned on: whatever lies below `low` and the grass round its wheels."""
    me = ob.data
    im = max((n.image for m in me.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), key=lambda i: i.size[0])
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv)
    first = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_start", first)
    mid = np.empty(len(me.polygons) * 3, np.float32)
    me.polygons.foreach_get("center", mid)
    mid, uv = mid.reshape(-1, 3), uv.reshape(-1, 2)[first]
    c = px[(uv[:, 1] % 1 * (h - 1)).astype(int), (uv[:, 0] % 1 * (w - 1)).astype(int), :3]
    green = (c[:, 1] > c[:, 0] * 1.12) & (c[:, 1] > c[:, 2] * 1.25) & (mid[:, 2] < 0.45)
    red = (c[:, 0] > 0.45) & (c[:, 0] > c[:, 1] * 1.6) & (mid[:, 2] > 1.5)
    red &= (mid[:, 0] > 0.6) & (mid[:, 0] < 2.2) & (c[:, 1] > c[:, 0] * 0.2)
    if red.any():
        print(f"[hero] {name}: a red sign round {mid[red].mean(0).round(2).tolist()}")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    off = np.nonzero(green | (mid[:, 2] < low))[0]
    bmesh.ops.delete(bm, geom=[bm.faces[int(i)] for i in off], context="FACES")
    bm.to_mesh(me)
    bm.free()
    print(f"[hero] {name}: mowed {len(off)} faces off")


def slim(name):
    t = dict(flip=False, side=0, pca=True, **{}) | THINGS[name]
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(sketchfab.model_path(t["key"], CACHE)))
    bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o.type == "MESH" and not (t.get("drop") and o.data.materials and o.data.materials[0].name.startswith(t["drop"]))]
    for o in ms:
        o.data.transform(o.matrix_world)
        o.parent, o.matrix_world = None, Matrix()
    P = np.concatenate([coords(o.data) for o in ms])
    faces = sum(len(o.data.polygons) for o in ms)
    if t["side"]:   # two things side by side: the gap between them runs along their length
        sub = P[:: max(1, len(P) // 200000)]
        c, best = sub[:, :2].mean(0), None
        for a in np.radians(np.arange(0, 180, 3)):
            n = np.array([-math.sin(a), math.cos(a)])
            s = (sub[:, :2] - c) @ n
            h, e = np.histogram(s, 60)
            k = 18 + int(np.argmin(h[18:42]))
            if best is None or h[k] < best[0]:
                best = (h[k], n, (e[k] + e[k + 1]) / 2)
        _, n, off = best
        for o in ms:
            V = coords(o.data)
            out = ((V[:, :2] - c) @ n - off) * t["side"] < 0
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.verts[int(i)] for i in np.nonzero(out)[0]], context="VERTS")
            bm.to_mesh(o.data)
            bm.free()
        ms = [o for o in ms if len(o.data.polygons)]
        P = np.concatenate([coords(o.data) for o in ms])
        faces = sum(len(o.data.polygons) for o in ms)
    a = axis(P[:: max(1, len(P) // 400000)]) if t["pca"] else 0.0
    R = Matrix.Rotation(-a + (math.pi if t["flip"] else 0), 4, "Z")
    Q = P @ np.array(R.to_3x3()).T
    lo, hi = np.quantile(Q, 0.0005, 0), np.quantile(Q, 0.9995, 0)
    k = t["length"] / (hi[0] - lo[0]) if t["length"] else 1.0
    M = Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])) @ R
    for o in ms:
        o.data.transform(M)
        share = t["keep"] / faces
        if share < 0.95 and len(o.data.polygons) > 3000:
            m = o.modifiers.new("thin", "DECIMATE")
            m.ratio = share
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier="thin")
    bpy.ops.object.select_all(action="DESELECT")
    for o in ms:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    for o in list(bpy.data.objects):
        if o is not ob:
            bpy.data.objects.remove(o)
    ob.name = ob.data.name = name      # (only now: a leftover of the same name would make it "name.001")
    if t.get("mow"):
        mow(ob, t["mow"], name)
    if t.get("strip"):   # the maker's star and name: small bright things of a given material, near a given place
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        names = [(m.name.lower() if m else "") for m in ob.data.materials]
        seen, kill, off = set(), [], 0
        for f0 in bm.faces:
            if f0 in seen or not any(names[f0.material_index].startswith(s[4]) for s in t["strip"]):
                continue
            isle, todo = [], [f0]
            seen.add(f0)
            while todo:
                f1 = todo.pop()
                isle.append(f1)
                for e in f1.edges:
                    for g in e.link_faces:
                        if g not in seen:
                            seen.add(g)
                            todo.append(g)
            pts = np.array([v.co for f1 in isle for v in f1.verts])
            c, ext = (pts.min(0) + pts.max(0)) / 2, np.ptp(pts, 0).max()
            if ext < 0.3 and any(np.linalg.norm(c - np.array(s[:3])) < s[3] for s in t["strip"]):
                kill += isle
                off += 1
        print(f"[hero] {name}: took {off} small pieces of badge off")
        bmesh.ops.delete(bm, geom=list(set(kill)), context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
    for im in bpy.data.images if t.get("patch") else ():
        if t["patch"][0] in im.name.lower():
            w, h = im.size
            px = np.empty(w * h * 4, np.float32)
            im.pixels.foreach_get(px)
            px = px.reshape(h, w, 4)[::-1].copy()
            (a, b, c, d), (e, f, g, i) = t["patch"][1:]
            H, W = int((i - f) * h), int((g - e) * w)
            rows, cols = np.linspace(b * h, d * h - 1, H).astype(int), np.linspace(a * w, c * w - 1, W).astype(int)
            px[int(f * h):int(f * h) + H, int(e * w):int(e * w) + W] = px[np.ix_(rows, cols)]
            im.pixels.foreach_set(px[::-1].ravel())
            im.pack()
    for im in bpy.data.images if t.get("px") else ():
        if max(im.size) > t["px"]:
            im.scale(*(int(s * t["px"] / max(im.size)) for s in tuple(im.size)))
            im.pack()
    f = CACHE / t["key"] / f"{name}.blend"
    bpy.data.libraries.write(str(f), {ob}, path_remap="ABSOLUTE", compress=True)
    size = [round((hi[i] - lo[i]) * k, 2) for i in range(3)]
    print(f"[hero] {name}: {faces} -> {len(ob.data.polygons)} faces, {size} m, {f.stat().st_size // 1048576} MB, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for nm in args or THINGS:
        slim(nm)
