# damned_waters/tools/blender/kuil.py
# Purpose: the hole in Rembrandtplein, where the street has gone through the roof of the car park under it: paving that
# gave way brick by brick, the sand it lay on, a foot and a half of concrete with its steel pulled
# out, and below that a real garage: columns, parked cars, strip lights, black water, and everything that came down.
#   {"type": "kuil", "pos": .., "size": [w, 0.1, d], "deep": 4.2, "seed": 3, "level": -0.012, "water": 0.015, "material": {...},
#    "falls": [[degrees, half its width, how much], ...], "sewer": degrees, "drain": .., "cables": .., "heap": [x, z, degrees],
#    "cars": [[name, x, z, degrees], ...], "tubes": 60}
#   {"type": "tegelvlak", ...}    one patch of paving that came out whole (klok.py strews them round the bell)
# It fills its rectangle, the water on it and all. Local x is east, z south; degrees go round from +x toward +z.
# The rubble is scanned (tools/assets/models.json: puin_beton, puin_steen, puin_brok); the rest is built here.
#
# ELI5: a cake cut open: icing (bricks), sponge (sand), cream (concrete), and a doll's house under the plate.
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import builders
import hero_props
import kit
import manor
import manor_mats
import street

TOP, UNDER = 1.06, 1.46                   # how far down the garage's roof lies: its top, its underside
SHORE = 0.36                              # m of water standing on the garage's floor
BRICK = (0.2, 0.1, 0.068)


# ── What it's made of ─────────────────────────────────────────────────────────────
def bodem(n, out, k):
    """The ground under a street, cut open: yellow bedding sand, then rubble fill, then black peat; wet, washed in
    gullies (it reads its own height)."""
    y = n.add(n.z, n.mul(n.sub(n.noise(2.3, 6.0), 0.5), 0.3))
    fine, clod = n.noise(150.0, 4.0), n.noise(14.0, 9.0, rough=0.68)
    sand = n.mix((0.2, 0.135, 0.066), (0.115, 0.075, 0.036), clod)
    fill = n.mix((0.07, 0.048, 0.03), (0.13, 0.062, 0.04), n.ss(n.noise(26.0, 5.0), 0.5, 0.62))
    peat = n.mix((0.02, 0.015, 0.01), (0.042, 0.03, 0.018), clod)
    col = n.mix(peat, n.mix(fill, sand, n.ss(y, -0.55, -0.42)), n.ss(y, -1.02, -0.8))
    band = n.ss(n.noise(3.0, 5.0, stretch=(0.3, 0.3, 14.0)), 0.52, 0.66)
    col = n.mix(col, [0.03, 0.022, 0.014], n.mul(band, 0.45))
    runs = n.ss(n.noise(10.0, 6.0, stretch=(1, 1, 0.12)), 0.42, 0.68)
    col = n.mix(col, n.mix(col, (0.25, 0.25, 0.25), 1.0, "MULTIPLY"), n.mul(runs, 0.7))
    h = n.add(n.mul(clod, 1.0), n.add(n.mul(fine, 0.1), n.mul(runs, -0.6)))
    return n.shader(out, col, n.sub(0.72, n.mul(runs, 0.42)), n.bump(h, 0.9, 0.05), **{"Specular IOR Level": 0.45})


def breuk(n, out, k):
    """Concrete where it broke: grey paste, pebbles of all colours standing out of it or gone and leaving their cup,
    rust bleeding from the bars, wet streaks."""
    v = n.node("ShaderNodeTexVoronoi")
    n.nt.links.new(n.P, v.inputs["Vector"])
    v.inputs["Scale"].default_value = 46.0
    v2 = n.node("ShaderNodeTexVoronoi")
    n.nt.links.new(n.P, v2.inputs["Vector"])
    v2.inputs["Scale"].default_value = 105.0
    sep = n.node("ShaderNodeSeparateColor")
    n.nt.links.new(v.outputs["Color"], sep.inputs["Color"])
    stone = n.ss(v.outputs["Distance"], 0.42, 0.34)
    pick = sep.outputs["Red"]
    pebble = n.mix(n.mix((0.17, 0.14, 0.11), (0.07, 0.066, 0.062), n.ss(pick, 0.3, 0.4)), (0.2, 0.11, 0.07), n.ss(pick, 0.82, 0.86))
    paste = n.mix((0.17, 0.165, 0.15), (0.105, 0.1, 0.092), n.noise(5.0, 8.0))
    held = n.ss(sep.outputs["Green"], 0.36, 0.42)
    col = n.mix(paste, n.mix((0.075, 0.07, 0.064), pebble, held), n.mul(stone, k.get("stones", 0.85)))
    wet = n.ss(n.noise(3.2, 7.0, stretch=(1, 1, 0.16)), 0.42, 0.62)
    rust = n.mul(n.ss(n.noise(4.4, 7.0, stretch=(1, 1, 0.2)), 0.6, 0.72), 0.7)
    col = n.mix(col, (0.13, 0.045, 0.014), rust)
    col = n.mix(col, n.mix(col, (0.36, 0.36, 0.36), 1.0, "MULTIPLY"), wet)
    h = n.add(n.mul(n.mul(stone, n.sub(n.mul(held, 1.6), 0.6)), 0.6), n.add(n.mul(n.noise(9.0, 9.0, rough=0.72), 1.3), n.mul(n.ss(v2.outputs["Distance"], 0.5, 0.2), 0.18)))
    return n.shader(out, col, n.sub(0.82, n.mul(wet, 0.5)), n.bump(h, 1.0, 0.03))


def garagewand(n, out, k):
    """Painted concrete, thirty years of exhaust on it: a grey-yellow band to the hip, white over it, both gone brown
    from the floor up, wet down from every crack ("floor": the height it stands on)."""
    up = n.sub(n.z, k["floor"])
    col = n.mix((0.27, 0.27, 0.25), (0.19, 0.185, 0.165), n.noise(2.0, 7.0))
    band = k.get("band")
    if band:
        col = n.mix(col, band, n.ss(up, 1.16, 1.15))
    film = n.ss(n.noise(3.0, 8.0, stretch=(1, 1, 0.3)), 0.38, 0.72)
    col = n.mix(col, (0.5, 0.46, 0.4), n.mul(film, 0.8), "MULTIPLY")
    leak = n.ss(n.noise(5.0, 7.0, stretch=(1, 1, 0.05)), 0.56, 0.7)
    col = n.mix(col, (0.06, 0.05, 0.036), n.mul(leak, 0.7))
    tide = n.ss(n.add(up, n.mul(n.sub(n.noise(1.6, 6.0), 0.5), 0.3)), 1.02, 0.86)
    col = n.mix(col, (0.07, 0.056, 0.036), n.mul(tide, 0.72))
    return n.shader(out, col, n.sub(0.6, n.mul(leak, 0.35)), n.bump(n.add(n.noise(60.0, 5.0), n.mul(leak, 0.4)), 0.3, 0.006))


def kelderwater(n, out, k):
    """Black water down a hole: it mirrors the lamps, moves where the falls land ("schuim" on its points: foam)."""
    at = n.node("ShaderNodeAttribute")
    at.attribute_name = "schuim"
    f = at.outputs["Fac"]
    lace = n.mul(n.ss(n.add(n.mul(n.noise(19.0, 8.0, rough=0.74), 0.9), n.mul(f, 0.62)), 0.78, 1.0), 0.8)
    col = n.mix((0.006, 0.0075, 0.0065), (0.42, 0.44, 0.42), lace)
    rip = n.add(n.mul(n.noise(3.0, 3.0), 0.5), n.add(n.mul(n.noise(13.0, 4.0), n.add(0.14, n.mul(f, 1.1))), n.mul(n.noise(40.0, 3.0), n.mul(f, 0.5))))
    return n.shader(out, col, n.add(0.03, n.mul(lace, 0.5)), n.bump(rip, 0.55, 0.05), **{"Specular IOR Level": 0.6})


def waterval(n, out, k):
    """Water falling (UVs: metres across it, metres down it): a clear skin where it leaves the edge, drawn into ropes, then
    strings, then drops."""
    uv = n.uv()
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(uv, sep.inputs[0])
    down = sep.outputs["Y"]

    def streak(su, sv, detail, off):
        m = n.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
        n.nt.links.new(uv, m.inputs[0])
        m.inputs[1].default_value, m.inputs[2].default_value = (su, sv, 1.0), (off, off * 1.7, off)
        return n.noise(1.0, detail, vec=m.outputs["Vector"], rough=0.6)
    o = k.get("seed", 0) * 3.7
    rope, string, bead = streak(5.5, 0.3, 4.0, o), streak(34.0, 0.8, 4.0, o + 5.0), streak(110.0, 7.0, 3.0, o + 9.0)
    body = n.add(n.add(n.mul(rope, 0.62), n.mul(string, 0.26)), n.mul(bead, 0.12))
    cut = n.add(0.46, n.mul(n.math("MINIMUM", down, 3.0), 0.02))
    alpha = n.ss(n.sub(body, cut), -0.03, 0.06)
    edge = n.node("ShaderNodeAttribute")                   # (thinning out to its two sides)
    edge.attribute_name = "rand"
    alpha = n.mul(alpha, edge.outputs["Fac"])
    white = n.add(0.08, n.mul(n.ss(down, 0.1, 2.2), n.ss(n.add(n.mul(string, 0.6), n.mul(bead, 0.4)), 0.4, 0.66)))
    nrm = n.bump(n.add(rope, n.mul(string, 0.7)), 0.8, 0.03)
    gl, df, tl, tr = (n.node(f"ShaderNodeBsdf{q}") for q in ("Glossy", "Diffuse", "Translucent", "Transparent"))
    gl.inputs["Roughness"].default_value = 0.12
    gl.inputs["Color"].default_value = (0.8, 0.82, 0.82, 1)
    for q in (gl, df, tl):
        n.nt.links.new(nrm, q.inputs["Normal"])
    for q in (df, tl):
        q.inputs["Color"].default_value = (0.62, 0.66, 0.66, 1)
    foam, skin, m = (n.node("ShaderNodeMixShader") for _ in range(3))
    foam.inputs[0].default_value = 0.55
    n.nt.links.new(df.outputs[0], foam.inputs[1])
    n.nt.links.new(tl.outputs[0], foam.inputs[2])
    n.nt.links.new(n.math("MINIMUM", white, 0.85), skin.inputs[0])
    clear = n.node("ShaderNodeMixShader")
    clear.inputs[0].default_value = 0.3
    n.nt.links.new(tr.outputs[0], clear.inputs[1])
    n.nt.links.new(gl.outputs[0], clear.inputs[2])
    n.nt.links.new(clear.outputs[0], skin.inputs[1])
    n.nt.links.new(foam.outputs[0], skin.inputs[2])
    n.put(n.mul(alpha, 0.92), m.inputs[0])
    n.nt.links.new(tr.outputs[0], m.inputs[1])
    n.nt.links.new(skin.outputs[0], m.inputs[2])
    n.nt.links.new(m.outputs[0], out.inputs["Surface"])
    return m


for f in (bodem, breuk, garagewand, kelderwater, waterval):
    manor_mats.RECIPES[f.__name__] = f
    manor_mats.WEAR[f.__name__] = {"bevel": 0.0, "silt": 0.0, "grime": 0.0, "streaks": 0.0, "rust": 0.0}


def fbm(x, y, z, octaves=4):
    s, a = 0.0, 1.0
    for i in range(octaves):
        s += a * noise.noise((x, y, z + 3.1 * i))
        x, y, z, a = x * 2.05, y * 2.05, z * 2.05, a * 0.52
    return s


def skin(root, name, rows, m, closed=True, sharp=60, flip=False):
    """Rows of points, each round the hole, joined into one surface."""
    c = len(rows[0])
    vs = [p for r in rows for p in r]
    fs = []
    for j in range(len(rows) - 1):
        for i in range(c if closed else c - 1):
            q = (j * c + i, j * c + (i + 1) % c, (j + 1) * c + (i + 1) % c, (j + 1) * c + i)
            fs.append(q[::-1] if flip else q)
    return manor.fab(name, vs, fs, m, root, sharp)


# ── Paving, brick by brick ─────────────────────────────────────────────────────────
def one_brick(V, F, at, turn, size, r, tip=(0.0, 0.0)):
    """One clinker, its edges knocked off."""
    L, W, H = (q / 2 for q in size)
    e, b = 0.006, len(V)
    M = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, "Y") @ Matrix.Rotation(tip[0], 4, "X") @ Matrix.Rotation(tip[1], 4, "Z")
    ring = [(L, W - e), (L - e, W), (-L + e, W), (-L, W - e), (-L, -W + e), (-L + e, -W), (L - e, -W), (L, -W + e)]
    lean = [r.uniform(-0.002, 0.002) for _ in range(8)]
    for y, k in ((-H, 1.0), (H - e, 1.0), (H, 0.93)):
        for (x, z), q in zip(ring, lean):
            V.append(tuple(M @ Vector((x * k + q, y, z * (k if k == 1.0 else 0.9) + q))))
    F += [tuple(b + i for i in range(7, -1, -1))[::-1], tuple(b + 16 + i for i in range(8))[::-1]]
    F += [(b + j * 8 + i, b + (j + 1) * 8 + i, b + (j + 1) * 8 + (i + 1) % 8, b + j * 8 + (i + 1) % 8) for j in range(2) for i in range(8)]


def herringbone(x0, z0, x1, z1):
    """Every brick of a herringbone in a rectangle: (x, z, turned?)."""
    s = BRICK[1] * 1.025
    for i in range(int(x0 / s) - 1, int(x1 / s) + 1):
        for j in range(int(z0 / s) - 1, int(z1 / s) + 1):
            q = (i - j) % 4
            if q == 0:
                yield (i + 1) * s, (j + 0.5) * s, False
            elif q == 3:
                yield (i + 0.5) * s, (j + 1) * s, True


def bricks_of():
    return builders.material({"ph": "medieval_red_brick", "tint": [0.13, 0.105, 0.1], "scale": 1.0, "wet": 0.95, "silt": 0.0, "bevel": 0.0})


_PATCH = {}


def vlak(root, r, big=0.6):
    """A patch of the street that came out whole, `big` metres to its ragged edge: clinkers in their pattern, a few
    working loose, a crust of sand still under them. (One of eight, shared.)"""
    key = r.randrange(8)
    if key not in _PATCH or any(o.name not in bpy.data.objects for o in _PATCH[key]):
        s, V, F = random.Random(50 + key), [], []
        sx, sz, skew = s.uniform(0.75, 1.25), s.uniform(0.7, 1.0), s.uniform(0, 9)
        out = lambda x, z: math.hypot(x / sx, z / sz) / 0.6 + 0.35 * noise.noise((x * 2.6 + skew, z * 2.6, 1.0)) + 0.12 * noise.noise((x * 9, z * 9, skew))
        bend = s.uniform(0.02, 0.07)
        for x, z, t in herringbone(-0.95, -0.85, 0.95, 0.85):
            k = out(x, z)
            if k > 1.0 or (k > 0.75 and s.random() < 0.12):
                continue
            slip = max(0.0, k - 0.72) * 0.16
            one_brick(V, F, (x + s.gauss(0, 0.0014 + slip * 0.3), -bend * (x * x + z * z) - BRICK[2] / 2 - abs(s.gauss(0, 0.0015 + slip)), z + s.gauss(0, 0.0014 + slip * 0.3)), math.pi / 2 if t else 0.0, BRICK, s, (s.gauss(0, 0.008 + slip * 1.6), s.gauss(0, 0.008 + slip * 1.6)))
        a = manor.fab("klinkers", V, F, bricks_of(), root, 40)
        rows = []
        for j, (q, y) in enumerate(((0.0, -0.075), (0.55, -0.078), (0.86, -0.08), (0.8, -0.13), (0.5, -0.17), (0.0, -0.18))):
            ring = []
            for i in range(40):
                w = math.tau * i / 40
                R = 0.02
                while out(R * math.cos(w), R * math.sin(w)) < 0.95 and R < 1.1:
                    R += 0.02
                f = 0.05 * noise.noise((math.cos(w) * 3, y * 20, math.sin(w) * 3 + skew))
                ring.append(((R * q + f * (q > 0)) * math.cos(w), y - bend * R * R * q * q + f * 0.6, (R * q + f * (q > 0)) * math.sin(w)))
            rows.append(ring)
        _PATCH[key] = [a, skin(root, "bedzand", rows, builders.material({"manor": "bodem"}), sharp=180)]
        out_ = _PATCH[key]
    else:
        out_ = []
        for o in _PATCH[key]:
            c = o.copy()
            bpy.context.scene.collection.objects.link(c)
            c.parent = root
            out_.append(c)
    e = builders.empty_at("vlak", (0, 0, 0), 0)
    e.parent, e.scale = root, (big / 0.6,) * 3
    for o in out_:
        o.parent = e
    return e


def tegelvlak(root, p, w, h, d):
    vlak(root, random.Random(p.get("seed", 1)), w / 2)


# ── The rubble's four scanned lumps ─────────────────────────────────────────────────
_LUMPS = []


def lumps():
    """The four concrete chunks of puin_brok, each its own mesh with its middle at 0."""
    if _LUMPS and _LUMPS[0].name in bpy.data.meshes:
        return _LUMPS
    _LUMPS.clear()
    src = hero_props.library("puin_brok").data
    v = np.empty(len(src.vertices) * 3)
    src.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    c = v[:, :2].mean(0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            me = src.copy()
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.verts.ensure_lookup_table()
            off = np.nonzero(((v[:, 0] - c[0]) * sx < 0) | ((v[:, 1] - c[1]) * sy < 0))[0]
            bmesh.ops.delete(bm, geom=[bm.verts[int(i)] for i in off], context="VERTS")
            bm.to_mesh(me)
            bm.free()
            if len(me.vertices) < 50:
                continue
            q = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", q)
            q = q.reshape(-1, 3)
            lo, hi = q.min(0), q.max(0)
            me.transform(Matrix.Scale(1.0 / float((hi - lo).max()), 4) @ Matrix.Translation([float(-t) for t in (lo + hi) / 2]))
            _LUMPS.append(me)
    return _LUMPS


def lump(root, r, at, size):
    me = lumps()[r.randrange(len(lumps()))]
    ob = bpy.data.objects.new("betonbrok", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = root, builders.g2b(at)
    ob.rotation_euler, ob.scale = (r.uniform(0, 6.28), r.uniform(0, 6.28), r.uniform(0, 6.28)), tuple(size * r.uniform(0.75, 1.25) for _ in range(3))
    return ob


def slab(root, r, plan, top, thick, tilt, broken, cast):
    """One piece of the garage's roof: a stiff plate, flat above and below, snapped off along straight lines. plan: its
    corners (x, z): held, free, free, held. It turns about the held edge as one piece; its broken faces are planes, each
    leaning its own way, with stones and chips out of them."""
    H0, E0, E1, H1 = [Vector((x, 0.0, z)) for x, z in plan]
    middle, across = (H0 + E0 + E1 + H1) / 4, (E1 - E0)
    out = Vector((across.z, 0.0, -across.x)).normalized()          # (off the free edge, toward the hole)
    out = out if out.dot(E0 - H0) > 0 else -out
    corners, n = [E0], max(1, round(across.length / 0.42))
    for i in range(1, n):
        corners.append(E0 + across * ((i + r.uniform(-0.28, 0.28)) / n) + out * r.uniform(-0.15, 0.09))
    corners.append(E1)
    free = [(H0, E0)] + list(zip(corners, corners[1:])) + [(E1, H1)]
    down, rim, low, rows = 9, [], [], []
    for (p, q) in free:
        L = (q - p).length
        if L < 0.02:
            continue
        nose = Vector((q.z - p.z, 0.0, p.x - q.x)) / L                # (square to this face, outward)
        nose = nose if nose.dot((p + q) / 2 - middle) > 0 else -nose
        lean, m, face = r.uniform(-0.12, 0.42), max(2, int(L / 0.032)), []
        for u in range(m + 1):
            f = p + (q - p) * (u / m)
            chip = max(0.0, noise.noise((f.x * 5.2, 3.0, f.z * 5.2)) - 0.12) * 0.16
            col = []
            for v in range(down + 1):
                t = v / down
                at = (f.x * 7.5, t * thick * 7.5, f.z * 7.5)
                k = -lean * t * thick - 0.03 * abs(fbm(*at, 4)) + 0.012 * noise.noise((at[0] * 4, at[1] * 4, at[2] * 4)) - chip * max(0.0, 1 - 3.4 * t)
                col.append(f + nose * k + Vector((0, -t * thick - chip * 0.45 * max(0.0, 1 - 3.4 * t), 0)))
            face.append(col)
        rows.append(face)
        rim += [c[0] for c in face[:-1]]
        low += [c[-1] for c in face[:-1]]
    rim.append(H1.copy())
    low.append(H1 - Vector((0, thick, 0)))
    hinge = (H1 - H0).normalized()
    turn = Matrix.Rotation(tilt, 4, hinge)
    if (turn @ (E0 - H0)).y > 0:
        turn = Matrix.Rotation(-tilt, 4, hinge)
    turn = turn @ Matrix.Rotation(math.radians(r.gauss(0, 1.3)), 4, (E0 - H0).normalized())
    put = lambda q: tuple(turn @ (q - H0) + H0 + Vector((0, top, 0)))
    up = 1 if sum((a.x * b.z - b.x * a.z) for a, b in zip(rim, rim[1:] + rim[:1])) < 0 else -1
    ring = list(range(len(rim)))
    manor.fab("dakplaat", [put(q) for q in rim], [tuple(ring[::up])], cast, root, 20)
    manor.fab("dakplaat", [put(q) for q in low], [tuple(ring[::-up])], cast, root, 20)
    for face in rows:
        c = down + 1
        manor.fab("breukvlak", [put(q) for col in face for q in col], [((u + 1) * c + v, u * c + v, u * c + v + 1, (u + 1) * c + v + 1)[::up] for u in range(len(face) - 1) for v in range(down)], broken, root, 24)


# ── The hole itself ────────────────────────────────────────────────────────────────
def kuil(root, p, w, h, d):
    r, seed, deep = random.Random(p.get("seed", 3)), p.get("seed", 3), p.get("deep", 4.2)
    level, water = p.get("level", -0.012), p.get("water", 0.015)
    ox, oz = p["pos"][0], p["pos"][2]
    floor, small = level - deep, min(w, d) / 2
    mat = builders.material
    paving = mat(p.get("material", {"ph": "herringbone_brick", "tint": [0.39, 0.365, 0.38], "wet": 0.95, "puddles": 0.0}))
    soil, broken = mat({"manor": "bodem"}), mat({"manor": "breuk"})
    steel = mat({"color": [0.1, 0.045, 0.022], "color2": [0.045, 0.028, 0.02], "rough": 0.7, "metal": 0.4, "noise": 0.9, "grime": 0.4, "silt": 0.0, "bevel": 0.0})
    black = mat({"color": [0.012, 0.012, 0.013], "rough": 0.45, "noise": 0.5, "silt": 0.0, "bevel": 0.0})

    def lip(a):
        """How far out the hole reaches in this direction, as a share of the rectangle's half."""
        c, s = math.cos(a), math.sin(a)
        return 0.68 + 0.2 * noise.noise((c * 1.3, s * 1.3, seed * 1.7)) + 0.1 * noise.noise((c * 3.4, s * 3.4, seed + 5.0)) + 0.035 * noise.noise((c * 11, s * 11, seed))
    on = lambda a, k: ((lip(a) - k / small) * w / 2 * math.cos(a), (lip(a) - k / small) * d / 2 * math.sin(a))        # (the spot k metres in, that way)
    snaps, a = [], 0.0                                     # the roof broke along straight lines: its corners, and how far each still reaches in
    while a < math.tau - 0.06:
        snaps.append((a, r.uniform(0.0, 0.8) ** 1.4))
        if r.random() < 0.34:                              # (and here and there a step, clean across)
            snaps.append((a + 0.012, r.uniform(0.0, 0.8) ** 1.4))
        a += r.uniform(0.07, 0.24)
    snaps.append((math.tau, snaps[0][1]))

    tilts = []                                             # and how each slab of it hangs: most a little, some let go
    for i in range(len(snaps) - 1):
        q = random.Random(seed * 100 + i)
        tilts.append(math.radians(q.uniform(9, 24) if q.random() < 0.3 else abs(q.gauss(1.2, 2.2))))

    def dip(a, k):
        """How far the roof has gone down, k metres in from the lip, that way."""
        a %= math.tau
        i = next(i for i in range(len(snaps) - 1) if snaps[i + 1][0] >= a)
        return math.tan(tilts[i]) * max(0.0, k + 0.1)

    def roof(a):
        a %= math.tau
        i = next(i for i in range(len(snaps) - 1) if snaps[i + 1][0] >= a)
        (a0, k0), (a1, k1) = snaps[i], snaps[i + 1]
        return 0.34 + k0 + (k1 - k0) * (a - a0) / max(1e-6, a1 - a0) + 0.016 * fbm(math.cos(a) * 24, math.sin(a) * 24, 2.0, 3)

    # ── the street, down to its lip: one skin of rays from the rectangle's edge in ──
    n = 520
    A = sorted([math.tau * i / n for i in range(n)] + [math.atan2(sz, sx) % math.tau for sx in (-1, 1) for sz in (-1, 1)])
    sag = lambda x, z, k: level + 0.026 * (0.75 * noise.noise(((x + ox) * 0.42, (z + oz) * 0.55, 1.0)) + 0.35 * noise.noise(((x + ox) * 1.5, (z + oz) * 1.4, 4.0))) - 0.13 * max(0.0, 1 + min(k, 0.0) / 1.2) ** 2.4
    T = [0.0, 0.1, 0.22, 0.36, 0.5, 0.63, 0.74, 0.83, 0.9, 0.95, 0.98, 1.0]
    top, film = [], []
    for t in T:
        ring, wet = [], []
        for a in A:
            out_ = 1.0 / max(abs(math.cos(a)), abs(math.sin(a)))
            q = out_ + (lip(a) + 0.1 / small - out_) * t       # (it stops a hand short: the last of it is loose bricks)
            x, z = q * w / 2 * math.cos(a), q * d / 2 * math.sin(a)
            k = (lip(a) - q) * small
            y = sag(x, z, k)
            ring.append((x, y, z))
            wet.append((x, min(water, y + 0.03) if k > -0.6 else water, z))
        top.append(ring)
        film.append(wet)
    ob = skin(root, "kuil_straat", top, paving, sharp=180, flip=True)
    for q in ob.data.uv_layers[0].data:                    # (its bricks run on from the street's)
        q.uv = (q.uv[0] + ox, q.uv[1] - oz)
    sheet = p.get("film", {"manor": "film", "tint": [0.4, 0.4, 0.37], "ripple": 0.09, "rain": 1.6, "rough": 0.02, "mud": 0.018})
    skin(root, "water_film", film, mat(sheet), sharp=180, flip=True).pass_index = manor.WET_INDEX

    # ── its last half metre: the bricks one by one, sinking, tipping, gone ──
    V, F = [], []
    for x, z, t in herringbone(-w / 2, -d / 2, w / 2, d / 2):
        a = math.atan2(2 * z / d, 2 * x / w)
        k = (lip(a) - math.hypot(2 * x / w, 2 * z / d)) * small
        ragged = k + 0.13 * noise.noise((x * 2.3, z * 2.3, seed + 2.0)) + 0.05 * noise.noise((x * 8, z * 8, seed))
        if not (-0.42 < k and ragged < 0.06):
            continue
        loose = max(0.0, ragged + 0.2) / 0.26
        if loose > 0.6 and r.random() < 0.3:
            continue
        lean = 0.5 * loose ** 2
        c, s = math.cos(a), math.sin(a)                    # (tipped in toward the hole)
        one_brick(V, F, (x + r.gauss(0, 0.002 + 0.012 * loose), sag(x, z, k) - 0.026 - 0.05 * loose ** 2 + r.gauss(0, 0.002), z + r.gauss(0, 0.002 + 0.012 * loose)), (math.pi / 2 if t else 0.0) + r.gauss(0, 0.01 + 0.1 * loose), BRICK, r,
                  ((-lean * s if not t else -lean * c) + r.gauss(0, 0.02 + 0.07 * loose), (lean * c if not t else lean * -s) + r.gauss(0, 0.02 + 0.07 * loose)))
    manor.fab("randklinkers", V, F, bricks_of(), root, 40)

    # ── the ground under it, down to the roof, and what sticks out of that ──
    rows, steps = [], 26
    for j in range(steps + 1):
        t = j / steps
        ring = []
        for a in A:
            c, s = math.cos(a), math.sin(a)
            hollow = 0.16 * math.sin(math.pi * min(1.0, t * 1.5)) * (0.4 + noise.noise((c * 3, s * 3, 7.0)))              # undercut below the bricks
            slump = max(0.0, t - 0.5) ** 1.4 * (0.5 + 0.7 * max(0.0, noise.noise((c * 2.4, s * 2.4, 12.0)) + 0.35))         # and heaped on the ledge
            k = 0.0 - hollow + slump + 0.11 * fbm(c * 6, s * 6, t * 3.4, 4)
            x, z = on(a, k)
            ring.append((x, level - 0.09 - (TOP - 0.09) * t + 0.03 * fbm(x * 3, z * 3, t * 5, 3) * (1 - t), z))
        rows.append(ring)
    skin(root, "grond", rows, soil, sharp=180)

    # ── the roof of the garage: its top with the sand on it, its broken edge, its underside ──
    cast = mat({"manor": "breuk", "stones": 0.1})
    for i, ((a0, k0), (a1, k1)) in enumerate(zip(snaps, snaps[1:])):       # a slab for every straight stretch of it, stiff, hinged where the roof still holds
        if a1 - a0 < 0.02:
            continue
        q = random.Random(seed * 100 + i + 50000)
        slab(root, q, [on(a, k) for a, k in ((a0 + 0.003, -0.34), (a0 + 0.003, 0.34 + k0), (a1 - 0.003, 0.34 + k1), (a1 - 0.003, -0.34))], level - TOP, UNDER - TOP, tilts[i], broken, cast)
        V_, F_ = [], []
        for _ in range(q.randrange(0, 5)):                 # bricks and lumps it caught
            f, k = q.uniform(0.12, 0.88), q.uniform(0.05, 0.85)
            a, k = a0 + (a1 - a0) * f, k * (0.3 + k0 + (k1 - k0) * f)
            x, z = on(a, k)
            if q.random() < 0.7:
                one_brick(V_, F_, (x, level - TOP + 0.036 - dip(a, k), z), q.uniform(0, 6.28), BRICK, q, (q.gauss(0, 0.12), q.gauss(0, 0.12)))
            else:
                lump(root, q, (x, level - TOP + 0.03 - dip(a, k), z), q.uniform(0.1, 0.26))
        if V_:
            manor.fab("plaatklinkers", V_, F_, bricks_of(), root, 40)
    X0, X1, Z0, Z1 = (p.get("garage") or [-w / 2 - 5.2, w / 2 + 5.2, -d / 2 - 4.6, d / 2 + 4.6])
    ceil_ = mat({"manor": "breuk", "stones": 0.12})
    far = [(max(X0, min(X1, 40 * math.cos(a))), max(Z0, min(Z1, 40 * math.sin(a)))) for a in A]
    near = [on(a, roof(a) - 0.05) for a in A]
    skin(root, "plafond", [[(x + (u - x) * t, level - UNDER, z + (v - z) * t) for (x, z), (u, v) in zip(near, far)] for t in (0.0, 0.06, 0.2, 0.5, 1.0)], ceil_, sharp=180)
    for i in range(3):                                     # beams, the ones that still span
        z = Z0 + (Z1 - Z0) * (0.06 + 0.1 * i)
        kit.soft(root, "balk", ((X0 + X1) / 2, level - UNDER - 0.19, z), (X1 - X0, 0.38, 0.34), ceil_, 0.02, 2)

    # ── the steel in it: two mats of bars, straight in the concrete, then bent down by what fell ──
    steps = 210
    for i in range(steps):
        a = math.tau * (i + r.uniform(-0.2, 0.2)) / steps
        for y, share in ((TOP + 0.05, 0.62), (UNDER - 0.05, 0.85)):
            if r.random() > share:
                continue
            k0, L, bend, side = roof(a) - 0.1, abs(r.gauss(0.45, 0.4)) + 0.1, r.uniform(0.15, 1.35), r.gauss(0, 0.1)
            pts = []
            for q in range(8):
                t = q / 7
                u = max(0.0, t * (L + 0.1) - 0.12)
                x, z = on(a + side * t * t * 0.35, k0 + min(t * (L + 0.1), 0.14) + u * math.cos(bend * t))
                pts.append((x, level - y - dip(a, k0) - u * math.sin(bend * t) * 1.05, z))
            manor.tube(pts, 0.0075, steel, 6, "wapening").parent = root
    for i in range(7):                                     # and where a whole piece of mat came away with it, hanging
        a0, wide, L = r.uniform(0, math.tau), r.uniform(0.05, 0.13), r.uniform(0.7, 1.7)
        lay = lambda q, t: (*on(a0 + wide * q, roof(a0) + 0.02 + 0.3 * math.sin(min(1.0, t) * 1.4) + 0.05 * q * t), level - UNDER + 0.06 - L * t ** 1.25)
        nx, ny = max(3, int(wide * small * 1.3 / 0.15)), int(L / 0.15)
        for j in range(nx + 1):
            q = 2 * j / nx - 1
            manor.tube([(lay(q, t / 6)[0], lay(q, t / 6)[2], lay(q, t / 6)[1]) for t in range(7)], 0.007, steel, 5, "mat").parent = root
        for j in range(1, ny + 1):
            t = j * 0.15 / L
            manor.tube([(lay(q, t)[0], lay(q, t)[2] + r.gauss(0, 0.01), lay(q, t)[1]) for q in (-1.05, -0.5, 0, 0.5, 1.05)], 0.007, steel, 5, "mat").parent = root
        for _ in range(r.choice((1, 2, 3))):               # with lumps of the roof still on it
            q, t = r.uniform(-0.8, 0.8), r.uniform(0.35, 1.0)
            x, z, y = lay(q, t)
            lump(root, r, (x, y, z), r.uniform(0.16, 0.34))
    for i in range(38):                                    # and lumps left along the break
        a = r.uniform(0, math.tau)
        x, z = on(a, roof(a) + r.uniform(-0.05, 0.08))
        lump(root, r, (x, level - r.uniform(TOP + 0.04, UNDER) - dip(a, roof(a)), z), r.uniform(0.16, 0.4))

    # ── the garage: floor, walls, columns, what's painted on them, its lamps ──
    wall, band = mat({"manor": "garagewand", "floor": floor, "band": [0.24, 0.13, 0.012]}), mat({"manor": "garagewand", "floor": floor})
    hi = level - UNDER
    kit.mesh("vloer", [(X0, floor, Z0), (X0, floor, Z1), (X1, floor, Z1), (X1, floor, Z0)], [(0, 1, 2, 3)], mat({"color": [0.05, 0.048, 0.044], "rough": 0.5, "noise": 0.8, "grime": 1.2, "bevel": 0.0}), root)
    for a_, b_ in (((X0, Z0), (X1, Z0)), ((X0, Z1), (X0, Z0)), ((X1, Z0), (X1, Z1)), ((X1, Z1), (X0, Z1))):
        kit.mesh("wand", [(a_[0], floor, a_[1]), (b_[0], floor, b_[1]), (b_[0], hi, b_[1]), (a_[0], hi, a_[1])], [(0, 1, 2, 3)], wall, root)
    say = mat({"color": [0.05, 0.052, 0.055], "rough": 0.6, "noise": 0.6, "grime": 1.0, "silt": 0.0, "bevel": 0.0})
    street.text(root, "P -1", (X0 + (X1 - X0) * 0.34, floor + 1.72, Z0 + 0.012), 0.95, say, "DejaVuSans-Bold.ttf", 0.001)
    street.text(root, "VAK C  \u25ba  UITGANG", (X0 + (X1 - X0) * 0.63, floor + 1.62, Z0 + 0.012), 0.42, say, "DejaVuSans-Bold.ttf", 0.001)
    stripe = mat({"pattern": "stripes", "colors": [[0.36, 0.2, 0.008], [0.012, 0.012, 0.012]], "width": 0.22, "grime": 1.2, "bevel": 0.0})
    for i in range(5):
        for j in range(5):
            x, z = X0 + (X1 - X0) * (i + 0.5) / 5, Z0 + 2.7 + (Z1 - Z0 - 3.2) * j / 4
            a = math.atan2(2 * z / d, 2 * x / w)
            k = (lip(a) - math.hypot(2 * x / w, 2 * z / d)) * small
            if k > roof(a) - 0.35:                         # one the roof took with it: a stump, its bars splayed
                H = r.uniform(0.7, 1.5)
                kit.soft(root, "kolomstomp", (x, floor + H / 2, z), (0.46, H, 0.46), broken, 0.03, 3)
                for q in range(12):
                    u, v = 0.17 * math.cos(q * math.tau / 12), 0.17 * math.sin(q * math.tau / 12)
                    L = r.uniform(0.3, 0.9)
                    manor.tube([(x + u, floor + H - 0.1, z + v), (x + u * 1.3, floor + H + L * 0.5, z + v * 1.3), (x + u * r.uniform(1.4, 3.0), floor + H + L, z + v * r.uniform(1.4, 3.0))], 0.009, steel, 6, "kolomijzer").parent = root
                lump(root, r, (x, floor + H, z), 0.42)
                continue
            kit.soft(root, "kolom", (x, (floor + hi) / 2, z), (0.46, hi - floor, 0.46), band, 0.02, 2)
            kit.soft(root, "kolomband", (x, floor + 0.72, z), (0.47, 0.75, 0.47), stripe, 0.02, 2)
            for yaw, ax, az in ((0, 0, 0.236), (90, 0.236, 0)):
                street.text(root, f"C{i + 1}{j + 1}", (x + ax, floor + 1.55, z + az), 0.2, say, "DejaVuSans-Bold.ttf", 0.001, yaw)
    for i, (name, x, z, yaw) in enumerate(p.get("cars", ())):
        hero_props.place(root, name, at=(x, floor + 0.02, z), yaw=yaw, roll=0.0)
        if i == p.get("lit_car", 0) and p.get("beams", 700.0):          # one of them with its lamps on, out through the falling water
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            for q in (-0.55, 0.55):
                at = (x + 1.93 * c + q * s, floor + 0.68, z - 1.93 * s + q * c)
                o = kit.lathe(root, "koplamp", [(0.0, 0.0), (0.075, 0.0), (0.085, 0.02), (0.0, 0.03)], builders.emissive("garage_koplamp", (1.0, 0.9, 0.7), 220.0), (0, 0, 0), 24)
                o.location, o.rotation_euler = builders.g2b(at), (0, math.radians(90), math.radians(yaw))
                ld = bpy.data.lights.new("koplamp", "SPOT")
                ld.energy, ld.color, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = p.get("beams", 700.0), (1.0, 0.9, 0.7), math.radians(62), 0.6, 0.06
                o = bpy.data.objects.new("koplamp", ld)
                bpy.context.scene.collection.objects.link(o)
                o.parent, o.location, o.rotation_euler = root, builders.g2b((at[0] + 0.06 * c, at[1], at[2] - 0.06 * s)), (math.radians(94), 0, math.radians(yaw - 90))
    tubes, tin = p.get("tubes", 380.0), mat({"color": [0.3, 0.3, 0.28], "rough": 0.4, "noise": 0.4, "grime": 1.0, "rust": 0.4, "silt": 0.0, "bevel": 0.0})
    for i, (x, z, yaw, on_) in enumerate(p.get("strips", ((-w * 0.3, Z0 + 3.4, 4, True), (w * 0.1, Z0 + 2.2, -3, False), (w * 0.36, Z0 + 3.2, 0, True), (X0 + 3.4, -0.4, 88, True), (X0 + 2.6, d * 0.36, 93, False)))):
        e = builders.empty_at("balkarmatuur", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((x, hi - (0.44 if i % 3 else 0.62), z)), (0, math.radians((0, 11, -4)[i % 3]), math.radians(yaw))
        kit.soft(e, "armatuur", (0, 0.03, 0), (1.56, 0.05, 0.15), tin, 0.01, 2)
        for q in (-0.035, 0.035):
            manor.tube([(-0.73, -0.012, q), (0.73, -0.012, q)], 0.013, builders.emissive("garage_tl", (0.72, 1.0, 0.84), 26.0) if on_ else tin, 10, "tl").parent = e
        for q in (-0.6, 0.6):
            manor.tube([(q, 0.05, 0), (q * 1.03, 0.5, 0)], 0.004, black, 4, "hanger").parent = e
        if on_ and tubes:
            ob = street.area_light(e, (0, -0.05, 0), 1.4, 0.16, tubes, (0.72, 1.0, 0.84), "tl_licht")
            ob.rotation_euler = (0, 0, 0)
    for y, z, q, m in ((0.26, Z0 + 1.2, 0.055, mat({"color": [0.28, 0.02, 0.014], "rough": 0.4, "noise": 0.4, "grime": 1.0, "silt": 0.0, "bevel": 0.0})), (0.34, Z0 + 1.6, 0.13, tin)):     # the sprinkler main, a duct
        manor.tube([(X0, hi - y, z), ((X0 + X1) / 2, hi - y, z), (X1, hi - y, z)], q, m, 14, "leiding").parent = root
    e = builders.empty_at("uitgang", (0, 0, 0), 0)         # the way out, still lit
    e.parent, e.location = root, builders.g2b((X0 + (X1 - X0) * 0.82, floor + 2.28, Z0 + 0.09))
    kit.soft(e, "kastje", (0, 0, 0), (0.62, 0.24, 0.07), tin, 0.008, 2)
    kit.soft(e, "plaat", (0, 0, 0.037), (0.58, 0.2, 0.004), builders.emissive("uitgang_groen", (0.03, 0.75, 0.22), 5.0), 0.004, 1)
    street.text(e, "UIT \u25ba", (0, 0, 0.042), 0.13, builders.emissive("uitgang_wit", (0.8, 1.0, 0.88), 9.0), "DejaVuSans-Bold.ttf", 0.0005)

    # ── what came down: a heap of the roof, another of the street, patches, lumps, bricks everywhere ──
    hx, hz, hyaw = p.get("heap", (-0.6, 0.4, 200))
    c, s = math.cos(math.radians(hyaw)), math.sin(math.radians(hyaw))
    off = lambda u, v: (hx + u * c + v * s, hz - u * s + v * c)
    hero_props.place(root, "puin_beton", at=(hx, floor - 0.05, hz), yaw=hyaw, scale=p.get("heap_size", 0.86))
    x, z = off(2.3, -1.7)
    hero_props.place(root, "puin_steen", at=(x, floor - 0.12, z), yaw=hyaw + 70, scale=0.72)
    x, z = off(-2.9, 1.5)
    hero_props.place(root, "puin_steen", at=(x, floor - 0.25, z), yaw=hyaw + 215, scale=0.62)
    high = lambda x, z: floor + 1.7 * p.get("heap_size", 0.86) * max(0.0, 1 - math.hypot(x - hx, z - hz) / 3.0) ** 0.9
    for i in range(26):
        a, k = r.uniform(0, math.tau), r.uniform(0.75, 3.4)
        x, z = on(a, k)
        e = vlak(root, r, r.uniform(0.34, 0.72))
        e.location, e.rotation_euler = builders.g2b((x, high(x, z) + r.uniform(0.22, 0.4), z)), (r.gauss(0, 0.24), r.gauss(0, 0.24), r.uniform(0, 6.28))
    for i in range(46):
        a, k = r.uniform(0, math.tau), r.uniform(0.5, 4.2)
        x, z = on(a, k)
        q = r.uniform(0.2, 0.75) ** 1.3 + 0.1
        lump(root, r, (x, high(x, z) + q * 0.32, z), q)
    for i in range(11):                                    # patches of the street still holding on at the lip, or slid down on to the roof
        a, slid = math.tau * (i + r.uniform(-0.3, 0.3)) / 11, i % 3 == 2
        k = r.uniform(0.12, 0.3) if slid else r.uniform(-0.3, -0.1)
        x, z = on(a, k)
        e = vlak(root, r, r.uniform(0.3, 0.44) if slid else r.uniform(0.34, 0.56))
        tilt, way = math.radians(r.uniform(16, 34) if slid else r.uniform(4, 13)), math.atan2(z, x)
        e.location = builders.g2b((x, level - TOP + 0.26 if slid else level - 0.03, z))
        e.rotation_euler = (Matrix.Rotation(-way, 3, "Z") @ Matrix.Rotation(-tilt, 3, "Y") @ Matrix.Rotation(r.uniform(0, 6.28), 3, "Z")).to_euler()
    V, F = [], []
    for i in range(p.get("bricks", 420)):
        a = r.uniform(0, math.tau)
        k = r.uniform(0.5, 4.0) if i % 5 else abs(r.gauss(0, 0.24)) * -1.0
        x, z = on(a, k)
        y = high(x, z) + r.uniform(0.0, 0.3) if k > 0 else level + 0.02
        one_brick(V, F, (x, y, z), r.uniform(0, 6.28), BRICK, r, (r.gauss(0, 0.6 if k > 0 else 0.12), r.gauss(0, 0.6 if k > 0 else 0.12)))
    manor.fab("losse_klinkers", V, F, bricks_of(), root, 40)

    # ── pipes and cables the street was full of ──
    clay = mat({"color": [0.17, 0.075, 0.042], "rough": 0.42, "noise": 0.6, "grime": 1.2, "silt": 0.0, "bevel": 0.0})
    grey = mat({"color": [0.14, 0.15, 0.15], "rough": 0.5, "noise": 0.4, "grime": 1.2, "silt": 0.0, "bevel": 0.0})
    iron = mat({"color": [0.06, 0.04, 0.028], "rough": 0.6, "metal": 0.5, "noise": 0.9, "rust": 0.6, "silt": 0.0, "bevel": 0.0})
    hollow = mat({"color": [0.02, 0.018, 0.014], "rough": 0.7, "bevel": 0.0})
    mouths = []
    for a, m, q, y, far in ((p.get("sewer", 200), clay, 0.2, -0.62, 0.7), (p.get("drain", 65), grey, 0.08, -0.42, 0.5), (p.get("sewer", 200) + 34, iron, 0.075, -0.5, 1.1), (p.get("drain", 65) + 170, iron, 0.05, -0.36, 0.9)):
        a = math.radians(a)
        (x0, z0), (x1, z1) = on(a, -0.7), on(a, far)
        L = math.hypot(x1 - x0, z1 - z0)
        cs, sn = (x1 - x0) / L, (z1 - z0) / L
        steps = [(x0 + (x1 - x0) * t / 8, level + y - 0.05 * (t / 8) ** 3, z0 + (z1 - z0) * t / 8) for t in range(9)]
        manor.tube(steps, q, m, 28, "riool").parent = root
        manor.tube(steps[::-1], q * 0.86, hollow, 28, "riool").parent = root
        for u in (0.98, 0.42):                             # its collar, and its joint
            bx, bz = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u
            manor.tube([(bx + q * 0.99 * math.cos(t) * -sn, level + y - 0.05 * u ** 3 + q * 0.99 * math.sin(t), bz + q * 0.99 * math.cos(t) * cs) for t in (math.tau * k / 28 for k in range(29))], q * 0.11, m, 6, "mof").parent = root
        mouths.append((x1, level + y - 0.05, z1, cs, sn, q))
    for g, (a0, count) in enumerate(((p.get("cables", 330), 7), (p.get("cables", 330) - 140, 4))):
        for k in range(count):
            a = math.radians(a0 + 2.4 * k)
            col = ([0.014, 0.014, 0.014], [0.3, 0.08, 0.01], [0.014, 0.014, 0.014], [0.016, 0.045, 0.15], [0.1, 0.1, 0.1])[(k + g) % 5]
            far, drop = r.uniform(0.6, 1.9), r.uniform(0.5, 2.3)
            pts = []
            for t in range(16):
                u = t / 15
                x, z = on(a, -0.4 + 0.45 * min(1.0, u * 2.2) + 0.5 * far * u)
                pts.append((x + 0.06 * math.sin(u * 7 + k), level - 0.4 - 0.03 * k - drop * max(0.0, u - 0.2) ** 1.5, z + 0.06 * math.sin(u * 6 + 2 * k)))
            manor.tube(pts, 0.018 if k % 2 else 0.028, mat({"color": col, "rough": 0.5, "noise": 0.4, "grime": 0.8, "silt": 0.0, "bevel": 0.0}), 8, "kabel").parent = root
    root_m = mat({"manor": "wood", "color": [0.06, 0.042, 0.026], "dull": 1.0})
    for i in range(46):                                    # tree roots
        a, far, drop = r.uniform(0, math.tau), r.uniform(0.12, 0.7), r.uniform(0.05, 0.6)
        q, y0 = r.uniform(0.003, 0.016), level - r.uniform(0.15, 0.8)
        pts = []
        for t in range(9):
            u = t / 8
            x, z = on(a + 0.05 * math.sin(u * 5 + i), -0.12 + far * u)
            pts.append((x, y0 - drop * u * u + 0.03 * math.sin(u * 9 + i), z))
        manor.tube(pts, [q * (1 - 0.8 * t / 8) for t in range(9)], root_m, 6, "wortel").parent = root

    # ── the water going over: off the bricks, onto the ledge, over the broken roof, down to the dark ──
    lands, sheet_ = [], [mat({"manor": "waterval", "seed": q}) for q in range(3)]
    drops = street.Acc()

    def curtain(path, wide, nu, layer, start, fade=0.0):
        """One layer of falling water: path(q, t) for q across (-1..1), t down (0..1)."""
        nv, vs, uv, thin = 34, [], [], []
        for j in range(nv + 1):
            t = j / nv
            for i in range(nu + 1):
                q = 2 * i / nu - 1
                x, y, z = path(q, t)
                f = 0.03 * (1 + 4 * t)
                vs.append((x + f * noise.noise((q * 5, t * 3, layer * 7.0)), y, z + f * noise.noise((q * 5, t * 3, layer * 7.0 + 3))))
                uv.append((q * wide, start + (path(q, 0)[1] - y)))
                thin.append(max(0.0, 1 - max(0.0, abs(q + 0.12 * noise.noise((t * 4, layer, 2.0))) - 0.62) / 0.38) * (min(1.0, t / fade) ** 1.5 if fade else 1.0))
        c = nu + 1
        ob = manor.fab("waterval", vs, [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(nv) for i in range(nu)], sheet_[layer % 3], root, 180)
        for l in ob.data.loops:
            ob.data.uv_layers[0].data[l.index].uv = uv[l.vertex_index]
        at_ = ob.data.attributes.new("rand", "FLOAT", "POINT")
        at_.data.foreach_set("value", thin)

    G = 9.81
    falls = p.get("falls", ((-124, 0.1, 1.0), (-92, 0.15, 1.3), (-68, 0.045, 0.6), (-152, 0.055, 0.7), (174, 0.12, 1.1), (146, 0.04, 0.5), (-38, 0.06, 0.7), (-108, 0.03, 0.5)))
    foot = floor + SHORE
    for g, (deg, half, much) in enumerate(falls):
        a0 = math.radians(deg)
        wide = half * small * 0.75
        for layer in range(3):
            push = (0.55 + 0.16 * layer) * (0.8 + 0.3 * much)

            def first(q, t, push=push):                    # along the bricks, over the lip, down on to the ledge
                a = a0 + half * q * (1 - 0.1 * t)
                fall = 0.0 if t < 0.25 else (t - 0.25) / 0.75 * math.sqrt(2 * (TOP - 0.05) / G)
                x, z = on(a, -0.4 + 0.42 * min(1.0, t / 0.25) + push * fall)
                return x, max(sag(x, z, -0.4 + 0.42 * min(1.0, t / 0.25)) + 0.016, level - 0.2) - 0.03 * min(1.0, t / 0.25) ** 3 - 0.5 * G * fall * fall, z

            def second(q, t, push=push):                   # and off the broken edge of the roof
                a = a0 + half * q * (0.96 - 0.24 * t)
                y0, k0 = level - TOP + 0.02, roof(a) - 0.1
                fall = t * math.sqrt(2 * (y0 - foot) / G)
                x, z = on(a, k0 + 0.1 * min(1.0, t * 12) + push * 0.9 * fall)
                return x, y0 - 0.5 * G * fall * fall, z
            curtain(first, wide, max(8, int(wide * 16)), layer, 0.0, 0.24)
            curtain(second, wide, max(8, int(wide * 16)), layer + g, 0.9)
        x, _, z = second(0.0, 1.0)
        lands.append((x, z, wide * 0.75 + 0.2, much))
        for _ in range(int(330 * much)):                   # what the wind of it tears off, and what comes back up
            q, t = r.gauss(0, 0.62), r.random() ** 0.7
            x, y, z = second(max(-1.4, min(1.4, q)), t)
            v = G * t * math.sqrt(2 * 2.7 / G) * 0.006
            e = r.uniform(0.0014, 0.0042)
            x, z = x + r.gauss(0, 0.07 + 0.12 * t), z + r.gauss(0, 0.07 + 0.12 * t)
            drops.rod((x, y, z), (x + r.gauss(0, 0.004), y - v - e, z + r.gauss(0, 0.004)), e, e * 0.5, 5)
        for _ in range(int(260 * much)):
            b, far, up = r.uniform(0, 6.28), abs(r.gauss(0, 0.45)), r.random()
            x, z = lands[-1][0] + (lands[-1][2] * 0.6 * r.uniform(-1, 1)) + far * math.cos(b), lands[-1][1] + far * math.sin(b)
            y = foot + max(0.0, 0.55 * up * math.exp(-far * 1.6))
            e = r.uniform(0.0015, 0.005)
            drops.rod((x, y, z), (x + 0.012 * math.cos(b), y + 0.012, z + 0.012 * math.sin(b)), e, e * 0.6, 5)
    for x, y, z, cs, sn, q in mouths[:2]:                  # the sewer and the drain, running
        for layer in range(2):
            def spout(u, t, layer=layer):
                fall = t * math.sqrt(2 * (y - foot) / G)
                far = (0.9 + 0.2 * layer) * fall
                return x + cs * far - sn * u * q * 0.7 * (1 - 0.4 * t), y - q * 0.55 * (1 - u * u * 0.5) - 0.5 * G * fall * fall, z + sn * far + cs * u * q * 0.7 * (1 - 0.4 * t)
            curtain(spout, q * 0.7, 10, layer, 0.4)
        lands.append((spout(0, 1)[0], spout(0, 1)[2], q + 0.12, 0.6))
    drops.build("druppels", mat({"color": [0.6, 0.64, 0.64], "rough": 0.08, "silt": 0.0, "bevel": 0.0}), root)

    # the water they fall in: rings going out, foam where they land
    nx, nz = 190, 200
    vs, foam = [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = X0 + (X1 - X0) * i / nx, Z0 + (Z1 - Z0) * j / nz
            y, f = foot, 0.0
            for lx, lz, q, much in lands:
                far = math.hypot(x - lx, z - lz)
                if far < 4.0:
                    y += 0.03 * much * math.sin(far * 13 - lx * 3) * math.exp(-far * 1.1)
                    f = max(f, min(1.0, 0.55 + 0.4 * much) * max(0.0, 1.0 - max(0.0, far - q * 0.45) / 0.42) ** 1.3)
            vs.append((x, y, z))
            foam.append(min(1.0, f))
    c = nx + 1
    ob = manor.fab("kelderwater", vs, [(j * c + i, (j + 1) * c + i, (j + 1) * c + i + 1, j * c + i + 1) for j in range(nz) for i in range(nx)], mat({"manor": "kelderwater"}), root, 180)
    ob.data.attributes.new("schuim", "FLOAT", "POINT").data.foreach_set("value", foam)
    if p.get("mist", 0.5):                                 # and the spray hanging over that
        for lx, lz, q, much in lands[:len(falls)]:
            damp(root, (lx, foot + 0.42, lz), (q + 0.75, 0.75, q + 0.75), p.get("mist", 0.5) * much)


def damp(root, at, size, thick):
    """A ball of spray, thickest at its middle and gone at its edge."""
    key = f"damp_{thick:.2f}"
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        tc, ln, rng, nz_, mul = (nt.nodes.new(f"ShaderNode{q}") for q in ("TexCoord", "VectorMath", "MapRange", "TexNoise", "Math"))
        ln.operation, mul.operation = "LENGTH", "MULTIPLY"
        rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = 0.98, 0.1
        rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 0.0, thick
        nz_.inputs["Scale"].default_value, nz_.inputs["Detail"].default_value = 2.4, 3.0
        vol = nt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.9, 0.94, 0.95, 1), 0.35
        nt.links.new(tc.outputs["Object"], ln.inputs[0])
        nt.links.new(ln.outputs["Value"], rng.inputs["Value"])
        nt.links.new(tc.outputs["Object"], nz_.inputs["Vector"])
        nt.links.new(rng.outputs["Result"], mul.inputs[0])
        nt.links.new(nz_.outputs["Fac"], mul.inputs[1])
        nt.links.new(mul.outputs[0], vol.inputs["Density"])
        nt.links.new(vol.outputs[0], out.inputs["Volume"])
    vs = [(math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)) for b in (math.radians(-90 + 15 * j) for j in range(13)) for a in (math.tau * i / 24 for i in range(24))]
    ob = kit.mesh("nevel", vs, [(j * 24 + i, (j + 1) * 24 + i, (j + 1) * 24 + (i + 1) % 24, j * 24 + (i + 1) % 24) for j in range(12) for i in range(24)], m, root, True)
    ob.location, ob.scale = builders.g2b(at), (size[0], size[2], size[1])
    return ob


kit.PROPS.update({"kuil": kuil, "tegelvlak": tegelvlak})
