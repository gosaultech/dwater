# damned_waters/tools/characters/sculpt.py
"""Purpose: turn a plain body (build_characters.py's .dwc) into a sculpted one, the way studios do:

  1. the clothes are simulated: each garment is cut a little too big, hung on the body and let fall, so
     its folds are real cloth's, not a shader's guess;
  2. the flesh is sculpted dense (half a million points): wounds with torn rims and depth, veins,
     blisters, wrinkles, whatever the character's recipe asks for (recipes.py);
  3. everything is painted in Blender's materials (paint.py) and baked down to three 2k maps on a light
     mesh: colour; the way the surface faces at rest; occlusion, roughness, flesh/metal;
  4. it's written back as a .dwc (version 3: with UVs) on the same 48 joints, so every animation, grip,
     hit region and anchor still works.

  blender -b --factory-startup -P tools/characters/sculpt.py -- office_worker [--res 2048] [--look out.png]

ELI5: a wax museum's method. Make one figure with every pore, then take a thin rubber mould of it that a
puppet can wear.
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "blender"), str(HERE.parent / "pipeline")]

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import dwc  # noqa: E402
from png import save_png  # noqa: E402

REPO = HERE.parents[1]
OUT = REPO / "engine" / "assets" / "characters"
BAKED = 100   # materials from here up are baked (engine: CHAR_FS)
KEEP = ("eye_l", "eye_r", "teeth_up", "teeth_lo", "tongue", "throat", "hair_cap", "fringe", "goatee", "brows", "lashes_l1", "lashes_l2", "lashes_r1", "lashes_r2")


# ── Numbers on points ────────────────────────────────────────────────────────────
def vnoise(P, seed=0):
    """Smooth value noise in 3D, -1..1, for a whole array of points at once."""
    i = np.floor(P).astype(np.int64)
    f = P - i
    f = f * f * (3 - 2 * f)
    def h(o):
        q = i + np.array(o)
        n = (q[:, 0] * 73856093) ^ (q[:, 1] * 19349663) ^ (q[:, 2] * 83492791) ^ (seed * 2654435761)
        n = (n ^ (n >> 13)) * 1274126177
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    x0 = [h((0, a, b)) * (1 - f[:, 0]) + h((1, a, b)) * f[:, 0] for a, b in ((0, 0), (1, 0), (0, 1), (1, 1))]
    y0, y1 = x0[0] * (1 - f[:, 1]) + x0[1] * f[:, 1], x0[2] * (1 - f[:, 1]) + x0[3] * f[:, 1]
    return (y0 * (1 - f[:, 2]) + y1 * f[:, 2]) * 2 - 1


def fbm(P, scale, seed=0, octaves=4, gain=0.5):
    out, a, tot = np.zeros(len(P)), 1.0, 0.0
    for o in range(octaves):
        out += a * vnoise(P * scale * 2 ** o, seed + o * 17)
        tot += a
        a *= gain
    return out / tot


def cells(P, scale, seed=0):
    """Worley noise: (distance to the nearest seed, to the second nearest, the nearest's number 0..1)."""
    Q = P * scale
    i = np.floor(Q).astype(np.int64)
    d1, d2, idn = np.full(len(P), 9.0), np.full(len(P), 9.0), np.zeros(len(P))
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            for oz in (-1, 0, 1):
                c = i + np.array((ox, oy, oz))
                n = (c[:, 0] * 73856093) ^ (c[:, 1] * 19349663) ^ (c[:, 2] * 83492791) ^ (seed * 2654435761)
                r = []
                for k in range(3):
                    n = (n ^ (n >> 13)) * 1274126177 & 0x7FFFFFFFFFFF
                    r.append((n & 0xFFFF) / 65535.0)
                d = np.linalg.norm(c + np.stack(r, 1) - Q, axis=1)
                near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d))
                idn = np.where(near, r[0], idn)
                d1 = np.where(near, d, d1)
    return d1, d2, idn


def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ── Meshes: engine axes (x, y up, -z front) <-> Blender's (x, z, -y... : (x, -z, y)) ───
to_b = lambda V: np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
to_e = lambda V: np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)


def coords(me):
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    return to_e(v.reshape(-1, 3))


def set_coords(me, V):
    me.vertices.foreach_set("co", to_b(V).ravel())
    me.update()


def normals(me):
    n = np.empty(len(me.vertices) * 3)
    me.vertex_normals.foreach_get("vector", n)
    return to_e(n.reshape(-1, 3))


def attr(me, name, values=None):
    """A number per point, read or written."""
    if values is None:
        a = me.attributes.get(name)
        if a is None:
            return np.zeros(len(me.vertices))
        v = np.empty(len(me.vertices), np.float32)
        a.data.foreach_get("value", v)
        return v.astype(float)
    a = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(values, np.float32))


def weights_of(ob, nj):
    W = np.zeros((len(ob.data.vertices), nj))
    names = {g.index: int(g.name[1:]) for g in ob.vertex_groups if g.name[0] == "j"}
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group in names:
                W[v.index, names[g.group]] = g.weight
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def plain(name):
    """A piece's own name, without Blender's number or the "_low"."""
    return name.removesuffix("_low").split(".")[0]


def new_object(name, V, F, W=None, region=None, mat=None):
    """V in engine axes; W (V, joints) dense weights."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(to_b(np.asarray(V, float)).tolist(), [], [tuple(int(i) for i in f) for f in F])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    if W is not None:
        for j in np.nonzero(W.sum(0) > 0)[0]:
            g = ob.vertex_groups.new(name=f"j{j}")
            for w in np.unique(np.round(W[:, j], 3)):
                if w > 0:
                    g.add(np.nonzero(np.round(W[:, j], 3) == w)[0].tolist(), float(w), "REPLACE")
    if region is not None:
        attr(me, "region", region)
    if mat is not None:
        attr(me, "mat", mat)
    return ob


def welded(p: dwc.Part, nj, eps=2e-5):
    """A part as one connected skin (its vertices were split where materials meet)."""
    k = np.round(p.pos / eps).astype(np.int64)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    t = inv[p.tris]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    W = np.zeros((len(first), nj))
    for c in range(4):
        np.add.at(W, (np.arange(len(first)), p.joints[first, c]), p.weights[first, c])
    ob = new_object(p.name, p.pos[first].astype(float), t, W, p.region[first], p.mat[first])
    attr(ob.data, "aux", p.aux_or_zero()[first])
    for c, n in enumerate(("src_r", "src_g", "src_b")):
        attr(ob.data, n, p.col[first, c] / 255.0)
    return ob


def evaluated(ob, name=None):
    """The object with its modifiers worked out, as a new one (weights and numbers kept)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    new = bpy.data.objects.new(name or ob.name, me)
    bpy.context.scene.collection.objects.link(new)
    for g in ob.vertex_groups:
        if g.name not in new.vertex_groups:
            new.vertex_groups.new(name=g.name)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    return new


def subdivided(ob, levels, name=None, simple=False):
    m = ob.modifiers.new("sub", "SUBSURF")
    m.levels = m.render_levels = levels
    m.subdivision_type = "SIMPLE" if simple else "CATMULL_CLARK"
    m.boundary_smooth = "PRESERVE_CORNERS"
    new = evaluated(ob, name)
    ob.modifiers.remove(m)
    return new


def clear_selection():
    bpy.context.view_layer.update()
    for o in list(bpy.context.view_layer.objects):
        if o is not None and o.select_get():
            o.select_set(False)


def drop(ob):
    me = ob.data
    bpy.data.objects.remove(ob)
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ── Cloth ────────────────────────────────────────────────────────────────────────
def edges_of(me):
    """(edges (E,2), and for every edge inside the cloth, the two points facing each other across it)."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    e = np.array([[v.index for v in x.verts] for x in bm.edges])
    b = []
    for x in bm.edges:
        if len(x.link_faces) == 2:
            u = [v.index for f in x.link_faces for v in f.verts if v not in x.verts]
            if len(u) == 2:
                b.append(u)
    bm.free()
    return e, np.array(b)


def settle(V, E, B, rest, brest, inv, form, fn, steps, sweeps=10, bend=0.12, gravity=4.0, grip=0.35, home=None, leash=None):
    """Position-based cloth: every step it falls, then each thread is pulled back toward its length, each
    bend a little toward flat, and whatever went into the body is pushed out and held by friction.
    (Blender's own solver ground to a halt on clothes this close to the skin.)"""
    X, P = V.copy(), V.copy()
    n, dt = len(V), 1 / 60
    I, K = E[:, 0], E[:, 1]
    w = inv[I] + inv[K]
    w = np.maximum(w, 1e-9)
    bw = np.maximum(inv[B[:, 0]] + inv[B[:, 1]], 1e-9)
    deg = np.maximum(np.bincount(np.r_[I, K], minlength=n) * 0.72, 1.0)
    bdeg = np.maximum(np.bincount(B.ravel(), minlength=n) * 0.5, 1.0)
    t = kd(form)
    near = None
    def spread(a, b, d, cnt):
        out = np.empty((n, 3))
        for c in range(3):
            out[:, c] = np.bincount(a, d[:, c], n) - np.bincount(b, d[:, c], n)
        return out / cnt[:, None]
    for s in range(steps):
        vel = (X - P) * 0.97
        far = np.linalg.norm(vel, axis=1, keepdims=True)
        vel *= np.minimum(1.0, 0.012 / np.maximum(far, 1e-9))
        P = X.copy()
        X = X + (vel + np.array([0, -gravity * dt * dt, 0])) * (inv > 0)[:, None]
        if s % 12 == 0:
            near = np.array([t.find(x)[1] for x in X])
        for _ in range(sweeps):
            d = X[I] - X[K]
            L = np.linalg.norm(d, axis=1)
            c = (L - rest) / np.maximum(L, 1e-9) / w
            c = np.where(L < rest, c * 0.35, c)          # (cloth resists stretching far more than bunching)
            g = d * c[:, None]
            X += -spread(I, K, g, deg) * inv[:, None]
            d = X[B[:, 0]] - X[B[:, 1]]
            L = np.linalg.norm(d, axis=1)
            g = d * ((L - brest) / np.maximum(L, 1e-9) / bw * bend)[:, None]
            X += -spread(B[:, 0], B[:, 1], g, bdeg) * inv[:, None]
        depth = np.einsum("ij,ij->i", X - form[near], fn[near])
        hit = (depth < 0) & (inv > 0)
        X[hit] -= fn[near][hit] * depth[hit, None]
        X[hit] += (P[hit] - X[hit]) * grip               # (it catches where it touches)
        if leash is not None:   # no thread is longer than itself: nothing falls further than the slack above it lets it
            d = X - home
            L = np.linalg.norm(d, axis=1)
            far = L > leash
            X[far] = home[far] + d[far] * (leash[far] / L[far])[:, None]
    return X


def kd(V):
    from mathutils.kdtree import KDTree
    t = KDTree(len(V))
    for i, v in enumerate(V):
        t.insert(v, i)
    t.balance()
    return t


def hang(ob, pin, extra=0.06, across=None, steps=150, bend=0.12, under=0.007, fine=True, grip=0.35, seed=1):
    """Let a garment fall: made `extra` too long (and `across` too wide), held where `pin` (0..1 per point,
    from its engine-axes coordinates) says, over the body it was cut from (itself pushed in by `under`
    metres). Then once more with four times the points, for the small creases. Returns the draped garment."""
    t0 = time.time()
    across = extra * 0.7 if across is None else across
    cloth, rest_shape = evaluated(ob, ob.name), evaluated(ob, "rest")
    first = None
    for lv in range(3 if fine else 2):   # the great folds on the plain pattern, then finer and finer creases in them
        if lv:
            big, r2 = subdivided(cloth, 1, ob.name), subdivided(rest_shape, 1, "rest")
            drop(cloth)
            drop(rest_shape)
            cloth, rest_shape = big, r2
        V = coords(cloth.data)
        R, N = coords(rest_shape.data), normals(rest_shape.data)
        E, B = edges_of(rest_shape.data)
        def grown(A):
            d = np.abs(R[A[:, 0]] - R[A[:, 1]])
            L = np.linalg.norm(d, axis=1)
            tall = d[:, 1] / np.maximum(L, 1e-9)
            return L * (1 + across + (extra - across) * tall)
        inv = 1 - np.clip(pin(R), 0, 1)
        inv[inv < 0.02] = 0
        start = V + N * ((0.004, 0.0008, 0.0004)[lv] * fbm(R, (16.0, 40.0, 90.0)[lv], seed + lv, 2))[:, None]
        held = R[inv == 0]
        top = held[:, 1].max() if len(held) else R[:, 1].max()
        leash = 0.008 + extra * np.clip(top - R[:, 1], 0, None) * 0.9
        X = settle(start, E, B, grown(E), grown(B), inv, R - N * under, N, (steps, 45, 10)[lv], (14, 8, 5)[lv], (bend * 2.2, bend, bend * 0.6)[lv], grip=grip, home=R, leash=leash)
        moved = np.linalg.norm(X - R, axis=1)
        bad = ~np.isfinite(X).all(1) | (moved > 0.15)
        X[bad] = R[bad]
        set_coords(cloth.data, X)
        if first is None:
            first = moved.mean()
    drop(rest_shape)
    print(f"[cloth] {ob.name}: {len(X)} points, moved {1000 * first:.1f} mm on average, {int(bad.sum())} put back, {time.time() - t0:.0f}s")
    return cloth


def keep_clear(outer, inner, gap=0.004, reach=0.05):
    """Nothing worn underneath shows through: push the outer garment's points off the inner one."""
    X, S, N = coords(outer.data), coords(inner.data), normals(inner.data)
    t = kd(S)
    n = 0
    for _ in range(2):
        for i, x in enumerate(X):
            _, j, d = t.find(x)
            deep = gap - float((x - S[j]) @ N[j])
            if d < reach and deep > 0:
                X[i] = x + N[j] * min(deep, 0.02)
                n += 1
    set_coords(outer.data, X)
    print(f"[clear] {outer.name}: {n} points moved off {inner.name}")


def open_skin(ob, inside):
    """Take away the skin behind a hole in the clothes, where something else is built."""
    V = coords(ob.data)
    d = inside(V)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(d[v.index] > 0 for v in f.verts)], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()


def tear(ob, inside, ragged=0.012, seed=1):
    """Cut a hole in a garment where inside(V) > 0 (metres in from its edge), its rim ragged. Returns the
    piece cut out, so a wound can be built where it was."""
    me = ob.data
    V = coords(me)
    d = inside(V) + ragged * fbm(V, 60.0, seed, 3)
    piece = evaluated(ob, ob.name + "_piece")
    for o, keep in ((ob, d <= 0), (piece, d > -0.004)):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        kill = [f for f in bm.faces if not any(keep[v.index] for v in f.verts)] if o is ob else [f for f in bm.faces if not all(keep[v.index] for v in f.verts)]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    A, N = coords(ob.data), normals(ob.data)   # the torn edge curls back
    e = inside(A)
    curl = np.exp(-np.abs(e) / 0.012) * (0.5 + 0.8 * fbm(A, 35.0, seed + 5, 2))
    set_coords(ob.data, A + N * (np.maximum(curl, 0) * 0.011)[:, None])
    return piece


# ── Light meshes, maps ───────────────────────────────────────────────────────────
def lighter(ob, points):
    """A copy with about this many points (collapsing edges where the surface is flattest)."""
    n = len(ob.data.vertices)
    if n <= points:
        return evaluated(ob, ob.name + "_low")
    m = ob.modifiers.new("dec", "DECIMATE")
    m.ratio = points / n
    new = evaluated(ob, ob.name + "_low")
    ob.modifiers.remove(m)
    return new


def unwrap(lows, weight, margin=0.0035):
    """One sheet for all of them: cut and flattened, islands sized by area times weight(object, face
    centres in engine axes), packed."""
    clear_selection()
    for o in lows:
        o.select_set(True)
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
    bpy.context.view_layer.objects.active = lows[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.002, area_weight=0.4, correct_aspect=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in lows:   # the face gets more of the sheet than the seat of the trousers
        me = o.data
        uv = np.empty(len(me.loops) * 2)
        me.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        lv = np.empty(len(me.loops), np.int64)
        me.loops.foreach_get("vertex_index", lv)
        key = np.concatenate([lv[:, None], np.round(uv * 1e5).astype(np.int64)], 1)
        _, node = np.unique(key, axis=0, return_inverse=True)
        node = node.ravel()
        parent = np.arange(node.max() + 1)
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        start = np.empty(len(me.polygons), np.int64)
        total = np.empty(len(me.polygons), np.int64)
        me.polygons.foreach_get("loop_start", start)
        me.polygons.foreach_get("loop_total", total)
        for s, t in zip(start, total):
            r = find(node[s])
            for k in range(s + 1, s + t):
                parent[find(node[k])] = r
        isl = np.array([find(a) for a in range(len(parent))])[node]
        cen = coords(me)[lv]
        w = weight(o, cen)
        for i in np.unique(isl):
            m = isl == i
            c = uv[m].mean(0)
            uv[m] = c + (uv[m] - c) * math.sqrt(float(w[m].mean()))
        me.uv_layers.active.data.foreach_set("uv", uv.ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=margin, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(pairs, res, samples=(6, 5, 5)):   # (each surface sample already looks 16 ways for its shadow)
    """Each (light, dense) pair's looks onto the shared sheet. Returns (colour RGBA, facing, surface) in
    0..1, rows from the top; facing in engine axes."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.use_denoising = False
    sc.render.bake.use_selected_to_active = True
    sc.render.bake.margin = 6
    sc.render.bake.use_clear = False
    imgs = {}
    for n in ("color", "facing", "surface", "alpha"):
        im = bpy.data.images.new(n, res, res, alpha=False, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        im.generated_color = {"facing": (0.5, 0.5, 0.5, 1), "alpha": (1, 1, 1, 1), "surface": (1, 0.6, 0, 1)}.get(n, (0.2, 0.2, 0.2, 1))
        imgs[n] = im
    # What stands near a piece shades it, as its light mesh drawn in a little (as it is, a light mesh pokes
    # through the finer cloth over it here and there, and baked black flakes into the jacket).
    shades = {}
    for low, _ in pairs:
        s = evaluated(low, low.name + "_shade")
        set_coords(s.data, coords(s.data) - normals(s.data) * min(0.008, low.get("ext", 1.0) * 0.5))
        s.data.materials.clear()
        shades[low.name] = s
    for low, high in pairs:
        t0 = time.time()
        m = bpy.data.materials.new("target")
        m.use_nodes = True
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        m.node_tree.nodes.active = node
        low.data.materials.clear()
        low.data.materials.append(m)
        clear_selection()
        for l, h in pairs:   # (light meshes for the neighbours: near enough, and a tenth of the wait)
            l.hide_render, h.hide_render = l is not low, h is not high
            shades[l.name].hide_render = l is low or bool(low.get("alone"))
            l.visible_shadow = False
        high.select_set(True)
        low.select_set(True)
        bpy.context.view_layer.objects.active = low
        ext = low.get("ext", 0.006 + 0.004 * low.get("reach", 1.0))
        for kind, sp in zip(("facing", "color", "surface", "alpha"), (*samples, 2)):
            mats = [s.material for s in high.material_slots]
            if kind == "alpha" and not any(mm.get("alpha") for mm in mats):
                continue
            node.image = imgs[kind]
            sc.cycles.samples = sp
            for mm in mats:
                paint_mode(mm, kind)
            if kind == "facing":
                bpy.ops.object.bake(type="NORMAL", normal_space="OBJECT", cage_extrusion=ext, max_ray_distance=ext * 2.6)
            else:
                bpy.ops.object.bake(type="EMIT", cage_extrusion=ext, max_ray_distance=ext * 2.6)
        print(f"[bake] {low.name}: {len(low.data.vertices)} from {len(high.data.vertices)} points in {time.time() - t0:.1f}s")
    for s in shades.values():
        drop(s)
    out = {}
    for n, im in imgs.items():
        px = np.empty(res * res * 4, np.float32)
        im.pixels.foreach_get(px)
        out[n] = px.reshape(res, res, 4)[::-1, :, :3]
    f = out["facing"] * 2 - 1
    f = np.stack([f[..., 0], f[..., 2], -f[..., 1]], -1)
    f /= np.maximum(np.linalg.norm(f, axis=-1, keepdims=True), 1e-6)
    lin = np.clip(out["color"], 0, 1)
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-9) ** (1 / 2.4) - 0.055)
    return np.concatenate([srgb, out["alpha"][..., :1]], -1), f * 0.5 + 0.5, np.clip(out["surface"], 0, 1)


def paint_mode(m, kind):
    """Point a painted material's output at what's being baked: the surface itself (for facing), or its
    colour, its surface numbers or its cut-outs as plain light."""
    nt = m.node_tree
    out = nt.nodes["out"]
    src = nt.nodes["bsdf" if kind == "facing" else f"show_{kind}"] if f"show_{kind}" in nt.nodes or kind == "facing" else nt.nodes["bsdf"]
    nt.links.new(src.outputs[0], out.inputs["Surface"])


# ── Back to the engine ───────────────────────────────────────────────────────────
def part_of(low, nj, base=0) -> dwc.Part:
    """A light mesh as an engine part: split where its UVs are, its four strongest joints a point."""
    me = low.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    V, N, W = coords(me), normals(me), weights_of(low, nj)
    W = np.pad(W, ((0, 0), (0, max(0, 4 - nj))))   # (a gun has one joint; the file has room for four)
    lv = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", lv)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    key = np.concatenate([lv[:, None], np.round(uv * 16384).astype(np.int64)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    src = lv[first]
    top = np.argsort(-W[src], axis=1)[:, :4]
    w = np.take_along_axis(W[src], top, 1)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    top = np.where(w > 0, top, 0)   # (an empty place still has to name a real joint)
    region = np.round(attr(me, "region"))[src]
    uvs = uv[first].copy()
    uvs[:, 1] = 1 - uvs[:, 1]   # (rows from the top)
    n = len(src)
    return dwc.Part(plain(low.name)[:23], V[src].astype(np.float32), N[src].astype(np.float32), np.full((n, 4), 255, np.uint8),
                    np.full(n, BAKED + base, np.uint8), region.astype(np.uint8), top.astype(np.uint8), w.astype(np.float32),
                    inv.ravel().reshape(-1, 3), None, uvs.astype(np.float32))


def look(path, target=(0, 0.95, 0), dist=3.0, yaw=25.0, lens=60, res=(560, 840), samples=12):
    """A studio picture of whatever is in the scene (to judge a sculpt before it's baked)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.08, 1)
    sc.world = w
    t = Vector(to_b(np.array([target]))[0])
    for (a, e, d, p, c) in ((-50, 35, 2.2, 75, (1, 0.86, 0.7)), (75, 15, 2.6, 18, (0.6, 0.75, 1)), (165, 40, 2.4, 90, (0.7, 0.85, 1))):
        L = bpy.data.lights.new("l", "AREA")
        L.energy, L.color, L.size = p, c, 0.9
        o = bpy.data.objects.new("l", L)
        sc.collection.objects.link(o)
        A, E = math.radians(a + yaw), math.radians(e)
        o.location = t + Vector((math.sin(A) * math.cos(E), math.cos(A) * math.cos(E), math.sin(E))) * d
        o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("c")
    cd.lens = lens
    o = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(o)
    A = math.radians(yaw)
    o.location = t + Vector((math.sin(A), math.cos(A), 0.06)) * dist
    o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = o
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o)


def product(path, centre, size, gun=False, samples=24, res=(900, 600)):
    """A product shot of something small: from the front and a little above (a gun: its left side)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.22, 0.23, 0.25, 1)
    sc.world = w
    t = Vector(to_b(np.array([centre]))[0])
    view, up = (Vector((-1.0, 0.25, 0.3)), Vector((0, 1, 0))) if gun else (Vector((0.45, -1.0, 0.5)), Vector((0, 0, 1)))
    view.normalize()
    side = view.cross(up).normalized()
    top = side.cross(view)
    for (a, b, c, p) in ((-0.8, 1.2, 0.9, 5.0), (1.4, 0.3, 0.8, 1.6), (0.3, 1.0, -1.2, 5.0)):
        L = bpy.data.lights.new("l", "AREA")
        L.energy, L.size = p * size * size * 9, size * 0.9
        o = bpy.data.objects.new("l", L)
        sc.collection.objects.link(o)
        o.location = t + (side * -a + top * b + view * c) * size
        o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("c")
    cd.lens, cd.clip_start = 85, 0.001
    o = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(o)
    o.location = t + view * size * 2.5
    z = view
    x = up.cross(z).normalized()
    y = z.cross(x)
    from mathutils import Matrix
    o.rotation_euler = Matrix((x, y, z)).transposed().to_euler()
    sc.camera = o
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


import functools
print = functools.partial(print, flush=True)   # noqa: A001  (a long job: say how it goes as it goes)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    ap = argparse.ArgumentParser(description="Sculpt a character and bake it down")
    ap.add_argument("who")
    ap.add_argument("--res", type=int, default=0, help="the maps' side (0: 2048, him 3072)")
    ap.add_argument("--look", default="", help="pictures of the sculpt itself, into this directory, and stop there")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    import recipe_survivor
    import recipes
    every = {**recipes.RECIPES, **recipe_survivor.RECIPES}
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base = dwc.read(OUT / "base" / f"{a.who}.dwc")
    pairs, weight, anchors, kept = every[a.who](base)
    print(f"[sculpt] {a.who}: {len(pairs)} pieces in {time.time() - t0:.0f}s")
    if a.look:
        show = {h.name for _, h in pairs}
        for o in bpy.data.objects:
            o.hide_render = o.type == "MESH" and o.name not in show
        Path(a.look).mkdir(parents=True, exist_ok=True)
        head = tuple(float(x) for x in base.joints[4] + np.array([0, 0.06, -0.03]))
        look(Path(a.look) / f"{a.who}_full.png")
        look(Path(a.look) / f"{a.who}_head.png", head, 0.62, 28, 60, (640, 640), 14)
        look(Path(a.look) / f"{a.who}_torso.png", (0, 1.2, 0), 1.25, -20, 60, (640, 640), 12)
        return
    both = {o.name for p in pairs for o in p}
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name not in both]:
        drop(o)   # (the patterns it was cut from)
    unwrap([l for l, _ in pairs], weight)
    color, facing, surface = bake(pairs, a.res or (3072 if a.who == "survivor" else 2048))
    nj = len(base.joints)
    ch = dwc.Character(base.joints, [part_of(l, nj) for l, _ in pairs] + kept, anchors)
    dwc.set_regions(ch, dwc.regions_by_joint(base))
    out = Path(a.out)
    dwc.write(out / f"{a.who}.dwc", ch)
    save_png(out / f"{a.who}_color.png", color)
    save_png(out / f"{a.who}_facing.png", facing)
    save_png(out / f"{a.who}_surface.png", surface)
    print(f"[sculpt] {a.who}: {sum(len(p.pos) for p in ch.parts)} points, {sum(len(p.tris) for p in ch.parts)} triangles, done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
