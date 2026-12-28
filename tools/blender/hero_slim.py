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
# name: the model, its real length (m; or how "tall" it stands), how many triangles to keep, a half turn if its nose came out at -x,
# and which half of the scan ("side": the sign of what's across the middle) when there are two things in it;
# "px": its pictures no wider than this (small things in a room that has no memory to spare); "drop": a material (or a few)
# whose mesh is left behind (a display stand); "patch": (picture, from, to), a clean piece of a picture laid over a
# maker's name, both as fractions (left, top, right, bottom); "mow": it was scanned on its grass, so what's green
# near the ground goes, and everything lower than this (m); "weld": the scan came cut in pieces: sew it up before
# thinning, or it cracks along the cuts; "beret": a painter's velvet cap on his head; "queen": Wilhelmina, on an emperor's horse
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
    "truck_cargo": dict(key="truck_cargo", length=6.7, keep=520000, px=4096, mow=0.11),
    "statue_scholar": dict(key="statue_scholar", length=1.25, keep=160000, pca=False),
    "statue_painter": dict(key="statue_painter", length=1.6, keep=190000, pca=False, px=2048, weld=True, beret=True),
    "showcar": dict(key="showcar", length=5.3, keep=520000, px=1024),
    "grand_piano": dict(key="grand_piano", length=1.52, keep=115000, pca=False, px=1024),
    "politie_v70": dict(key="politie_v70", length=4.71, keep=89000, px=2048, mow=0.11),
    "puin_beton": dict(key="puin_beton", length=7.0, keep=260000, pca=False, px=2048, mow=0.02),
    "puin_steen": dict(key="puin_steen", length=6.4, keep=240000, px=2048, mow=0.02),
    "puin_brok": dict(key="puin_brok", length=None, keep=70000, pca=False, px=2048),
    "cat_statue": dict(key="cat_statue", length=0.245, keep=60000, pca=False, px=1024),
    "bistro_chair": dict(key="bistro_chair", length=0.475, keep=17000, pca=False, px=1024),
    "patio_heater": dict(key="patio_heater", length=0.483, keep=60000, pca=False, px=1024, drop=("italia_logo", "architecture_logo")),
    "life_vest": dict(key="life_vest", length=0.454, keep=21000, pca=False, px=1024, patch=("basecolor", (0.115, 0.21, 0.23, 0.25), (0.125, 0.145, 0.24, 0.205))),
    "parasol": dict(key="parasol", length=None, keep=20000, pca=False, px=1024),
    "bankers_lamp": dict(key="bankers_lamp", length=0.31, keep=32000, pca=False, px=1024),
    # ── the museum on the Rokin: its marbles, its coffins, and four things that really are the Allard Pierson's ──
    "caryatid": dict(key="caryatid", length=None, tall=2.31, keep=190000, pca=False, px=2048),
    "gladiator": dict(key="gladiator", length=None, tall=1.98, keep=260000, pca=False, px=2048),
    "marble_lion": dict(key="marble_lion", length=1.75, keep=118000, px=2048, flip=True),
    "mummiekist": dict(key="mummiekist", length=1.92, keep=120000, px=2048, drop=("Material_19", "Material_9", "Material_12")),
    "mummiekist_rood": dict(key="mummiekist_rood", length=1.88, keep=109000, px=2048, drop=("Material_19", "Material_9", "Material_12")),
    "thoth_pillar": dict(key="thoth_pillar", length=None, tall=0.58, keep=49000, pca=False, px=2048),
    "zuilkrater": dict(key="zuilkrater", length=None, tall=0.44, keep=60000, pca=False, px=2048),
    "wachtamfoor": dict(key="wachtamfoor", length=None, tall=0.92, keep=6000, pca=False, px=2048),
    # ── the north Rokin: a queen, umbrellas, shoes ──
    "koningin": dict(key="ruiter", length=None, tall=3.75, keep=69000, pca=False, px=2048, queen=True),
    "paraplu": dict(key="paraplu", length=1.12, keep=2000, pca=False, px=1024),
    "herenschoen": dict(key="herenschoen", length=0.3, keep=5000, pca=False, px=1024),
    "marble_prince": dict(key="marble_prince", length=None, tall=0.25, keep=60000, pca=False, px=2048),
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


def beret(ob):
    """A velvet cap for a bronze painter who faces -y: a band round the brow, a wide soft crown fallen to his right.
    It takes the bronze of one spot on the coat, so it has weathered with the rest of him."""
    V = coords(ob.data)
    top = V[:, 2].max()
    head = V[V[:, 2] > top - 0.3 * (top / 2.76)]
    lo, hi = np.quantile(head, 0.02, 0), np.quantile(head, 0.98, 0)
    c, rx, ry = (lo + hi) / 2, (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2
    h = top - 0.085                                    # (the brow, under the curls)
    rings = [(1.0, -0.02), (1.05, 0.0), (1.06, 0.022), (1.03, 0.034), (1.3, 0.045), (1.56, 0.068), (1.62, 0.092), (1.5, 0.12), (1.15, 0.142), (0.6, 0.152), (0.0, 0.15)]
    n, vs, fs = 72, [], []
    for i, (r, z) in enumerate(rings):
        soft = max(0.0, min(1.0, (r - 1.06) / 0.4)) if i > 3 else 0.0
        for k in range(n):
            a = 2 * math.pi * k / n
            x, y = math.cos(a), math.sin(a)
            fold = 1 + soft * (0.035 * math.sin(7 * a + 0.6) + 0.02 * math.sin(13 * a + i * 0.5))
            lean = 1 + 0.2 * soft * max(0.0, -x)
            vs.append((c[0] + rx * r * fold * lean * x - 0.02 * (i > 3), c[1] + ry * r * fold * y, h + z - soft * 0.055 * max(0.0, -x) ** 1.5 - 0.018 * y * (i <= 3) + 0.012 * soft * math.sin(5 * a + 2)))
    for i in range(len(rings) - 1):
        fs += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    me = bpy.data.meshes.new("beret")
    me.from_pydata(vs, [], fs)
    me.polygons.foreach_set("use_smooth", [True] * len(fs))
    uv0 = ob.data.uv_layers.active
    uv = me.uv_layers.new(name=uv0.name)
    k = int(np.argmin(np.abs(V[[p.vertices[0] for p in ob.data.polygons], 2] - top * 0.62)))   # a face at his chest
    spot = uv0.data[ob.data.polygons[k].loop_start].uv
    for d in uv.data:
        d.uv = spot
    me.materials.append(ob.data.materials[0])
    cap = bpy.data.objects.new("beret", me)
    bpy.context.scene.collection.objects.link(cap)
    bpy.ops.object.select_all(action="DESELECT")
    cap.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()


def koningin(ob):
    """The emperor gets down and Queen Wilhelmina gets up: his hat, his head, his sword and his stirrups go; in their place the
    stout old lady of the Rokin in the heavy coat she wore back from London, a scarf in its collar, a soft felt hat.
    The horse is already ours: upright, its head toward -y, a metre and a half to the withers at this size."""
    import bmesh
    me = ob.data
    V = coords(me)
    T = V[:, 2].max()
    spot = None
    uv0 = me.uv_layers.active
    k = int(np.argmin(np.abs(V[[p.vertices[0] for p in me.polygons], 2] - T * 0.75)))
    spot = uv0.data[me.polygons[k].loop_start].uv.copy()
    neck = V[(V[:, 2] > T * 0.845) & (V[:, 2] < T * 0.88)]
    c = neck.mean(0)
    body = V[(V[:, 2] > T * 0.68) & (V[:, 2] < T * 0.84) & (np.abs(V[:, 1] - c[1]) < T * 0.09)]
    half, mid = np.quantile(np.abs(body[:, 0] - c[0]), 0.97), body[:, 1].mean()
    bm = bmesh.new()
    bm.from_mesh(me)
    seen, kill = set(), []
    for f0 in bm.faces:                                     # the sword, the stirrups, the curb: small loose pieces
        if f0 in seen:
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
        if len(isle) < len(me.polygons) * 0.02:
            kill += isle
    kill += [f for f in bm.faces if f.calc_center_median().z > T * 0.868 and f not in set(kill)]
    bmesh.ops.delete(bm, geom=list(set(kill)), context="FACES")
    bm.to_mesh(me)
    bm.free()
    H = T * 0.142                                           # her head, chin to crown: a little over life
    x, y, z = c[0], c[1], T * 0.862
    B = []                                                  # (centre, radii): what she's made of, before it's melted into one
    B += [((x, y + 0.02 * T, z - 0.03 * T), (half * 0.86, 0.075 * T, 0.06 * T)), ((x, mid, z - 0.1 * T), (half * 1.12, 0.098 * T, 0.105 * T)), ((x, mid + 0.004 * T, z - 0.2 * T), (half * 1.22, 0.115 * T, 0.12 * T))]
    for s in (-1, 1):                                       # shoulders, sleeves, gloved hands low on the reins, the coat over each flank
        B += [((x + s * half * 0.86, y + 0.02 * T, z - 0.07 * T), (0.05 * T, 0.056 * T, 0.056 * T)), ((x + s * half * 1.06, y - 0.004 * T, z - 0.13 * T), (0.041 * T, 0.05 * T, 0.066 * T)), ((x + s * half * 0.98, y - 0.05 * T, z - 0.185 * T), (0.036 * T, 0.062 * T, 0.036 * T)),
              ((x + s * half * 0.5, y - 0.108 * T, z - 0.2 * T), (0.03 * T, 0.042 * T, 0.028 * T)), ((x + s * half * 1.16, mid - 0.015 * T, z - 0.3 * T), (0.05 * T, 0.105 * T, 0.13 * T)), ((x + s * half * 1.28, mid - 0.03 * T, z - 0.42 * T), (0.04 * T, 0.1 * T, 0.1 * T))]
    B += [((x, y - 0.012 * T, z + 0.004 * T), (0.05 * T, 0.052 * T, 0.026 * T)), ((x, y - 0.02 * T, z + 0.022 * T), (0.043 * T, 0.045 * T, 0.018 * T))]        # the scarf, wound twice
    h = z + 0.03 * T
    B += [((x, y - 0.012 * T, h + H * 0.42), (H * 0.36, H * 0.42, H * 0.47)), ((x, y - 0.03 * T, h + H * 0.2), (H * 0.3, H * 0.3, H * 0.2)), ((x, y - 0.012 * T - H * 0.44, h + H * 0.4), (H * 0.055, H * 0.08, H * 0.11)), ((x, y - 0.012 * T - H * 0.36, h + H * 0.1), (H * 0.12, H * 0.1, H * 0.08))]
    for s in (-1, 1):
        B += [((x + s * H * 0.2, y - 0.012 * T - H * 0.28, h + H * 0.28), (H * 0.13, H * 0.13, H * 0.12))]
    B += [((x, y - 0.006 * T, h + H * 0.68), (H * 0.62, H * 0.66, H * 0.07)), ((x, y + 0.004 * T, h + H * 0.8), (H * 0.45, H * 0.5, H * 0.24))]                         # the hat: a brim, a crown pushed down
    obs = []
    for q, (a, b, d) in B:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, location=q)
        o = bpy.context.object
        o.scale = (a, b, d)
        obs.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.join()
    her = bpy.context.object
    m = her.modifiers.new("smelt", "REMESH")
    m.mode, m.voxel_size = "VOXEL", 0.0062 * T
    m = her.modifiers.new("zacht", "SMOOTH")
    m.factor, m.iterations = 0.5, 5
    for mod in list(her.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    W = coords(her.data)
    nn = np.array([v.normal for v in her.data.vertices])
    down = np.clip((z - 0.05 * T - W[:, 2]) / (0.3 * T), 0, 1)            # the coat's folds: long, deeper toward the hem
    a = np.arctan2(W[:, 1] - mid, W[:, 0] - x)
    fold = 0.0075 * T * down * (np.sin(a * 11 + 3 * np.sin(W[:, 2] * 9 / T)) + 0.5 * np.sin(a * 23 + 1.3))
    rough = 0.0012 * T * np.sin(W[:, 0] * 170 / T) * np.sin(W[:, 1] * 150 / T) * np.sin(W[:, 2] * 160 / T)      # thumb marks: it was clay first
    W += nn * (fold + rough)[:, None]
    her.data.vertices.foreach_set("co", W.astype(np.float32).ravel())
    uv = her.data.uv_layers.new(name=uv0.name)
    for d in uv.data:
        d.uv = spot
    her.data.materials.clear()
    her.data.materials.append(me.materials[0])
    her.data.polygons.foreach_set("material_index", [0] * len(her.data.polygons))
    her.data.polygons.foreach_set("use_smooth", [True] * len(her.data.polygons))
    bpy.ops.object.select_all(action="DESELECT")
    her.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()
    print(f"[hero] koningin: {len(ob.data.polygons)} faces, shoulders {half:.2f}, height {T:.2f}")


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
    k = t["length"] / (hi[0] - lo[0]) if t["length"] else t["tall"] / (hi[2] - lo[2]) if t.get("tall") else 1.0
    M = Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])) @ R
    if t.get("weld"):
        import bmesh
        bpy.ops.object.select_all(action="DESELECT")
        for o in ms:
            o.select_set(True)
        bpy.context.view_layer.objects.active = ms[0]
        bpy.ops.object.join()
        ms = [bpy.context.view_layer.objects.active]
        bm = bmesh.new()
        bm.from_mesh(ms[0].data)
        before = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=float(np.ptp(P, 0).max()) * 2e-6)
        bm.to_mesh(ms[0].data)
        print(f"[hero] {name}: sewed {before} points into {len(bm.verts)}")
        bm.free()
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
    if t.get("beret"):
        beret(ob)
    if t.get("queen"):
        koningin(ob)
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
