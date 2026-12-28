# damned_waters/tools/blender/heli.py
# Purpose: the rescue helicopter that came for the people up in the Munttoren and never left: rolled onto its left
# side, its nose stove in, its tail broken at the root and its blades with it, a lamp still on in the cabin.
#   {"type": "helikopter", "pos": .., "yaw": .., "size": [17, 4.4, 3.6], "heel": 40, "dip": 2.5, "sink": 0.26, "tail": [24, 0, 14],
#    "blades": [8.4, 2.6, 1.2, 4.4, 1.9], "cabin": 60, "seed": 11}
#   {"type": "rotorblad", "pos": .., "yaw": .., "pitch": .., "size": [7, 0.1, 0.5], "long": 6.6}   a piece of one, lying about
# Local x runs along it (its nose at +x), its right side (the winch and the open door) is +z, y = 0 is the street.
# "heel": how far it's rolled onto its left side; "dip": how far its nose is down; "tail": how its tail lies from the
# break on (turned, dropped at least, twisted: degrees; it drops until it touches the street); "blades": metres left of each, counted round from its nose.
# The model is mgg8's (CC0, docs/model_credits.md); its paint is ours (tools/art/munt.py).
#
# ELI5: a model aeroplane out of its box, then trodden on: every part of the kit is there, in the wrong place.
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import builders
import hero_props
import kit
import manor
import manor_mats
import street

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "art"))
import heli_sheet  # noqa: E402

ART = manor_mats.ART
GLTF = REPO / "pipeline_out" / "assets" / "sketchfab" / "heli_king" / "gltf" / "scene.gltf"
BREAK = -4.4                              # where its tail came off, along it
HUB = (2.38, 4.5, 0.04)                   # the middle of its rotor
PORT, STARBOARD = -1, 1                   # which way z goes
# The model's colours, by their place in its palette, and what each of them is
KINDS = {0: "black", 1: "iron", 9: "rubber", 10: "gone", 11: "gone", 12: "seat", 14: "rubber", 15: "cabin", 16: "dial", 18: "gone", 19: "yellow", 20: "black",
         21: "white", 22: "steel", 23: "black", 24: "blade", 25: "steel", 28: "seat", 29: "white", 2: "red", 5: "white", 8: "glass", 13: "glass", 17: "glass",
         26: "green", 27: "white", 30: "grey", 32: "blade"}


# ── What it's made of ─────────────────────────────────────────────────────────────
def rompverf(n, out, k):
    """Its skin: hard yellow paint over riveted sheet (a picture of it, tools/art/munt.py), sooty behind the engines,
    scraped to the metal where it slid, rain on it and the canal's mud to its middle."""
    f = ART / "heli_verf.png"
    if not f.exists():
        raise FileNotFoundError(f"{f}: paint it first (python3 tools/art/munt.py)")
    uv = n.uv()
    col = n.image(f, uv, True, ext="EXTEND")
    marks = n.node("ShaderNodeSeparateColor")
    n.nt.links.new(n.image(ART / "heli_sporen.png", uv, False, ext="EXTEND"), marks.inputs["Color"])
    soot, bare, high = (marks.outputs[q] for q in ("Red", "Green", "Blue"))
    col = n.mix(col, (0.34, 0.2, 0.012), n.mul(n.ss(n.noise(1.1, 6.0), 0.4, 0.7), 0.45))                    # sun-faded, retouched
    film = n.ss(n.noise(3.0, 9.0, stretch=(1, 1, 0.3), rough=0.64), 0.4, 0.74)
    col = n.mix(col, (0.5, 0.43, 0.33), n.mul(film, 0.8), "MULTIPLY")
    grime = n.mul(n.ss(n.noise(9.0, 10.0, stretch=(1, 1, 0.09), rough=0.66), 0.46, 0.68), n.ss(n.noise(1.6, 5.0), 0.34, 0.6))     # what ran down it
    col = n.mix(col, (0.07, 0.05, 0.026), n.mul(grime, 0.75))
    sooty = n.mul(n.ss(soot, 0.02, 0.6), n.ss(n.noise(5.0, 8.0, rough=0.66), 0.22, 0.6))
    col = n.mix(col, (0.012, 0.011, 0.01), n.mul(sooty, 0.92))
    metal = n.mul(n.ss(bare, 0.12, 0.6), n.ss(n.noise(26.0, 5.0), 0.3, 0.52))
    col = n.mix(col, (0.29, 0.285, 0.27), metal)
    low = n.mul(n.ss(n.z, 1.5, 0.06), n.ss(n.noise(7.0, 9.0, stretch=(1, 1, 0.5), rough=0.68), 0.3, 0.62))
    col = n.mix(col, (0.058, 0.046, 0.032), n.mul(low, 0.86))
    buckled = n.bump(n.add(n.noise(2.1, 3.0), n.mul(n.noise(6.5, 2.0), 0.12)), 0.26, 0.05)
    skin = n.bump(high, 0.85, 0.006, buckled)
    nrm, _ = hero_props.beads(n, skin, 0.2)
    rough = n.add(n.add(0.24, n.mul(film, 0.24)), n.add(n.mul(low, 0.3), n.mul(sooty, 0.3)))
    return n.shader(out, col, rough, nrm, n.mul(metal, 0.85), **{"Coat Weight": n.sub(0.4, n.mul(sooty, 0.4)), "Coat Roughness": 0.12, "Specular IOR Level": 0.5})


def gewatteerd(n, out, k):
    """Quilted lining: grey-green canvas stitched in lozenges, each a small cushion (UVs in metres)."""
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(n.uv(1.0 / k.get("size", 0.13), None, math.radians(45)), sep.inputs[0])
    wave = lambda q: n.math("ABSOLUTE", n.math("SINE", n.mul(q, math.pi)))
    puff = n.math("POWER", n.mul(wave(sep.outputs["X"]), wave(sep.outputs["Y"])), 0.35)
    c = k["color"]
    col = n.mix([q * 0.35 for q in c], n.mix(c, [q * 1.5 for q in c], n.noise(6.0, 6.0)), n.ss(puff, 0.15, 0.7))
    return n.shader(out, col, 0.7, n.bump(n.add(puff, n.mul(n.noise(420.0, 2.0), 0.05)), 0.9, 0.02))


manor_mats.RECIPES["gewatteerd"] = gewatteerd
manor_mats.WEAR["gewatteerd"] = {"bevel": 0.0, "silt": 0.0, "grime": 0.4, "streaks": 0.0}
manor_mats.RECIPES["rompverf"] = rompverf
manor_mats.WEAR["rompverf"] = {"bevel": 0.0, "silt": 0.2, "grime": 0.3, "streaks": 0.3, "rust": 0.0}


def stuff():
    m = builders.material
    plain = lambda c, rough=0.45, **k: m({"color": c, "rough": rough, "noise": 0.4, "grime": 0.7, "silt": 0.0, "bevel": 0.0, **k})
    return {"yellow": m({"manor": "rompverf"}), "glass": m({"manor": "pane"}), "black": plain([0.012, 0.012, 0.013], 0.4), "iron": plain([0.05, 0.05, 0.05], 0.42, metal=0.8),
            "rubber": plain([0.014, 0.014, 0.015], 0.6), "cabin": plain([0.07, 0.078, 0.07], 0.6), "quilt": m({"manor": "gewatteerd", "color": [0.06, 0.075, 0.055]}), "web": plain([0.2, 0.012, 0.01], 0.85), "rail": plain([0.42, 0.25, 0.01], 0.4), "bag": plain([0.24, 0.05, 0.008], 0.6), "seat": plain([0.3, 0.075, 0.012], 0.75),
            "dial": plain([0.02, 0.02, 0.022], 0.25), "white": plain([0.45, 0.45, 0.42], 0.4), "red": plain([0.32, 0.014, 0.012], 0.35), "steel": plain([0.3, 0.3, 0.3], 0.32, metal=0.9),
            "blade": plain([0.03, 0.032, 0.035], 0.55), "grey": plain([0.16, 0.165, 0.17], 0.45), "green": plain([0.02, 0.2, 0.05], 0.2),
            "bone": plain([0.26, 0.27, 0.22], 0.5, metal=0.5), "foam": plain([0.38, 0.3, 0.15], 0.9)}


# ── The model, taken apart ─────────────────────────────────────────────────────────
_KIT = {}


def parts():
    """The model as triangles in our own frame: {"v": points, "f": triangles, "kind": what each is made of, "part":
    which row of the paint sheet, "piece": which loose piece it belongs to}. Its old lettering and roundels are left out."""
    if _KIT:
        return _KIT
    if not GLTF.exists():
        raise FileNotFoundError(f"{GLTF}: fetch it first (python3 tools/assets/sketchfab.py fetch heli_king)")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(GLTF))
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before]
    V, F, kinds, rows, base = [], [], [], [], 0
    for o in new:
        if o.type != "MESH":
            continue
        me, M = o.data, np.array(o.matrix_world)
        v = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, int)
        me.loop_triangles.foreach_get("vertices", t)
        l0 = np.array([q.loops[0] for q in me.loop_triangles])
        uv = np.empty(len(me.loops) * 2)
        me.uv_layers[0].data.foreach_get("uv", uv)
        name = me.materials[0].name
        V.append(np.c_[-v[:, 1], v[:, 2], -v[:, 0]])       # (nose to +x, up to y, its left side to -z)
        F.append(t.reshape(-1, 3) + base)
        base += len(v)
        if name.startswith("Palette"):
            kinds += [KINDS.get(int(q * 64), "gone") for q in uv.reshape(-1, 2)[l0, 0]]
            rows += [""] * len(l0)
        else:
            kinds += ["yellow"] * len(l0)
            rows += [name.rsplit("_", 1)[1].split(".")[0]] * len(l0)
    for o in new:
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me:
            bpy.data.meshes.remove(me)
    V, F, kinds, rows = np.vstack(V), np.vstack(F), np.array(kinds), np.array(rows)
    _, first, same = np.unique(np.round(V, 4), axis=0, return_index=True, return_inverse=True)       # (it comes split along every edge)
    V, F = V[first], same.reshape(-1)[F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F, kinds, rows = F[ok], kinds[ok], rows[ok]
    root = np.arange(len(V))                               # which piece: spread the lowest number until nothing changes
    while True:
        low = root[F].min(1)
        nxt = root.copy()
        for c in range(3):
            np.minimum.at(nxt, F[:, c], low)
        nxt = nxt[nxt]
        if (nxt == root).all():
            break
        root = nxt
    piece = root[F[:, 0]]
    keep = kinds != "gone"
    for q in np.unique(piece):                             # flat letters, roundels, badges, warnings: not ours
        s = piece == q
        lo, hi = V[F[s]].reshape(-1, 3).min(0), V[F[s]].reshape(-1, 3).max(0)
        size, kind = hi - lo, kinds[s][0]
        mid, low = (lo + hi) / 2, lo[1]
        flat = kind in ("rubber", "red", "white", "black") and size[2] < 0.16 and max(size[:2]) < 1.05 and abs(mid[2]) > 0.12 and -7.4 < lo[0] < 6.6 and low < 2.7 and 4 < s.sum() < 3600
        small = kind == "rubber" and max(size) < 0.3 and 0.85 < low < 1.0
        rings = kind in ("red", "white") and 3.3 < low < 3.6 and 2.7 < lo[0] < 4.4
        left_wheel = kind != "yellow" and hi[2] < -1.55 and hi[1] < 1.2                    # (it folded under)
        if flat or small or rings or left_wheel:
            keep[s] = False
    _KIT.update(v=V, f=F[keep], kind=kinds[keep], row=rows[keep], piece=piece[keep])
    return _KIT


def bump3(p, scale, seed):
    q = Vector((p[0] * scale + seed, p[1] * scale, p[2] * scale - seed))
    return noise.noise_vector(q)


def crushed(P):
    """The skin after it came down: the nose pushed in and up, its left cheek and sponson flattened, dents everywhere."""
    out = P.copy()
    x, y, z = P.T
    nose = np.clip((x - 5.4) / 2.0, 0, 1)
    out[:, 0] -= nose ** 1.4 * 0.62 * np.clip((2.9 - y) / 1.6, 0, 1)
    out[:, 1] += nose ** 1.6 * 0.3 * np.clip((2.2 - y) / 1.4, 0, 1)
    side = np.clip((-z - 0.45) / 0.7, 0, 1) * np.clip((2.5 - y) / 1.6, 0, 1)       # its left side, low
    out[:, 2] += side * 0.16
    near = np.clip(0.07 + nose * 1.0 + side * 0.9, 0, 1)
    for i in np.nonzero(near > 0.02)[0]:
        a, b = bump3(P[i], 1.15, 3.0), bump3(P[i], 3.4, 9.0)
        for c in range(3):
            out[i, c] += near[i] * (0.13 * a[c] + 0.045 * b[c])
    return out


def sheet_uv(p, normal, row):
    """Where on the paint sheet a corner of a triangle falls."""
    if row not in ("side", "top", "bottom"):
        row = "side" if abs(normal[2]) > max(abs(normal[1]), abs(normal[0])) * 0.8 else "top" if normal[1] > 0 else "bottom"
    if row == "side":
        return heli_sheet.place("starboard" if normal[2] > 0 else "port", -p[0], p[1])
    return heli_sheet.place("top" if row == "top" else "belly", -p[0], p[2])


def build(root, name, V, F, kinds, rows, m, flat, sharp=32):
    """One object for each thing it's made of; `flat`: the points before they were crushed (the paint was there first)."""
    a, b, c = flat[F[:, 0]], flat[F[:, 1]], flat[F[:, 2]]
    N = np.cross(b - a, c - a)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    out = []
    for kind in np.unique(kinds):
        s = np.nonzero(kinds == kind)[0]
        used, idx = np.unique(F[s], return_inverse=True)
        ob = manor.fab(f"{name}_{kind}", [tuple(q) for q in V[used]], [tuple(q) for q in idx.reshape(-1, 3).tolist()], m[kind], root, sharp)
        if kind == "yellow":
            uv = ob.data.uv_layers[0].data
            if len(ob.data.polygons) == len(s):
                for poly, t in zip(ob.data.polygons, s):
                    for li in poly.loop_indices:
                        uv[li].uv = sheet_uv(flat[used[ob.data.loops[li].vertex_index]], N[t], rows[t])
            else:
                raise ValueError(f"{name}: {len(s) - len(ob.data.polygons)} triangles went missing")
        out.append(ob)
    return out


# ── The wreck ─────────────────────────────────────────────────────────────────────
def ragged(p, seed, amount=0.24):
    a = math.atan2(p[1] - 2.35, p[2])
    return BREAK + amount * noise.noise((math.cos(a) * 1.7, math.sin(a) * 1.7, seed)) + 0.5 * amount * noise.noise((math.cos(a) * 6, math.sin(a) * 6, seed + 4))


def blade(P, cut, droop, r, seed):
    """One blade's points: out along `way` from the hub, bent down toward its end; which of them are past where it snapped."""
    d = P - np.array(HUB)
    mean = d.mean(0) * (1, 0, 1)
    way = mean / np.linalg.norm(mean)
    far = d @ way
    over = np.clip(far - 1.0, 0, None)
    out = P.copy()
    out[:, 1] += -droop * over ** 2
    edge = cut + np.array([0.12 * noise.noise((p[0] * 5, p[2] * 5, seed)) for p in P])
    return out, far > edge, way


def helikopter(root, p, w, h, d):
    k, m, r = parts(), stuff(), random.Random(p.get("seed", 11))
    V, F, kind, row, piece = k["v"], k["f"], k["kind"], k["row"], k["piece"]
    hurt = crushed(V)
    mid = V[F].mean(1)
    hull = builders.empty_at("romp", (0, 0, 0), 0)
    hull.parent = root
    drop = np.zeros(len(F), bool)

    # the main rotor: five blades, each snapped where "blades" says; what is left of them bent
    big = [q for q in np.unique(piece[kind == "blade"]) if np.ptp(V[F[piece == q]].reshape(-1, 3), axis=0).max() > 4.0]
    turn = lambda q: math.atan2(*(mid[piece == q].mean(0) - np.array(HUB))[[2, 0]]) % math.tau
    left = p.get("blades", (8.4, 2.6, 1.2, 4.4, 1.9))
    for n, q in enumerate(sorted(big, key=turn)):
        s = np.nonzero(piece == q)[0]
        ids = np.unique(F[s])
        moved, past, way = blade(V[ids], left[n % len(left)], p.get("droop", (0.006, 0.05, 0.03, 0.03, 0.06))[n % 5], r, n * 3.1)
        hurt[ids] = moved
        gone = np.zeros(len(V), bool)
        gone[ids] = past
        drop[s] |= gone[F[s]].any(1)
        if past.any():                                     # the stump: foil and foam splayed out of it
            tip = np.array(HUB) + way * (left[n % len(left)] - 0.05)
            sag = -p.get("droop", (0.006, 0.05, 0.03, 0.03, 0.06))[n % 5] * max(0.0, left[n % len(left)] - 1.0) ** 2
            side = np.array((-way[2], 0, way[0]))
            for _ in range(16):
                a = tip + side * r.uniform(-0.2, 0.2) + np.array((0, sag - 0.02 + r.uniform(-0.02, 0.02), 0))
                b = a + way * r.uniform(0.05, 0.34) + side * r.gauss(0, 0.07) + np.array((0, r.gauss(-0.03, 0.08), 0))
                manor.tube([tuple(a), tuple((a + b) / 2 + np.array((0, r.gauss(0, 0.02), 0))), tuple(b)], r.uniform(0.003, 0.012), m[r.choice(("foam", "blade", "bone"))], 5, "splinter").parent = hull

    # the tail: everything behind the break, on its own hinge
    cut = np.array([ragged(q, 7.0) for q in mid])
    tail = (mid[:, 0] < cut) & ~np.isin(piece, big)
    glass = kind == "glass"
    broken = glass & (np.array([noise.noise((q[0] * 1.9, q[1] * 1.9, q[2] * 1.9)) for q in mid]) > 0.06) & (mid[:, 0] > 5.0)       # the windscreen, what isn't left of it
    ends = {q: V[F[piece == q]].reshape(-1, 3) for q in np.unique(piece[(kind == "yellow") & (mid[:, 2] < -0.8) & (mid[:, 0] > 1.4) & (mid[:, 0] < 4.1) & (mid[:, 1] < 2.9)])}
    float_ = [q for q, e in ends.items() if e[:, 2].max() < -0.75 and e[:, 0].min() > 1.4]      # its left float and the struts it stood on
    off = np.isin(piece, float_)
    front = ~tail & ~drop & ~broken & ~off
    build(hull, "romp", hurt, F[front], kind[front], row[front], m, V)
    # laid down: rolled onto its left side, nose down, and lowered until the street takes its weight
    heel, dip = math.radians(-p.get("heel", 40)), math.radians(p.get("dip", 2.5))
    A = np.array(Matrix.Rotation(dip, 3, "Y") @ Matrix.Rotation(heel, 3, "X"))
    high = lambda Q: Q @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]).T @ A.T[:, 2]              # how far up a point of it ends
    lift = -float(np.quantile(high(hurt[np.unique(F[front & (kind == "yellow")])]), 0.002)) - p.get("sink", 0.26)
    hull.rotation_euler, hull.location = (heel, dip, 0), (0, 0, lift)
    yaw, down, twist = p.get("tail", (24, 0, 14))
    hinge = Vector((BREAK, 1.75, 0.0))
    ids, away = np.unique(F[tail]), np.array(p.get("away", (-0.34, -0.1, 0.0)))
    boom = np.isin(ids, np.unique(F[tail & (kind == "yellow")]))
    for _ in range(60):                                    # let down until it touches: its boom on the street, not in the air
        rot = Matrix.Rotation(math.radians(yaw), 3, "Y") @ Matrix.Rotation(math.radians(-down), 3, "Z") @ Matrix.Rotation(math.radians(twist), 3, "X")
        moved = (hurt[ids] - np.array(hinge)) @ np.array(rot).T + np.array(hinge) + away
        if np.quantile(high(moved)[boom], 0.004) + lift < -0.1:
            break
        down -= 0.75
    swung = hurt.copy()
    swung[ids] = moved
    build(hull, "staart", swung, F[tail], kind[tail], row[tail], m, V)

    # what the skin was stretched over: its frames and stringers, bent out at the break; cables, a control rod
    ring = lambda x, s: [(x, 2.3 + 0.98 * s * math.sin(a) * (1.0 if math.sin(a) > 0 else 0.92), 0.78 * s * math.cos(a)) for a in (math.tau * i / 40 for i in range(41))]
    for x, s in ((BREAK + 0.5, 0.95), (BREAK + 0.08, 0.94)):
        manor.tube([(q[0] + r.gauss(0, 0.012), q[1] + r.gauss(0, 0.012), q[2]) for q in ring(x, s)], 0.026, m["bone"], 6, "spant").parent = hull
    behind = [Vector(q) for q in ring(BREAK - 0.45, 0.9)]
    manor.tube([tuple(rot @ (q - hinge) + hinge + Vector(p.get("away", (-0.34, -0.1, 0.0)))) for q in behind], 0.026, m["bone"], 6, "spant").parent = hull
    for i in range(26):
        a = math.tau * i / 26
        y, z = 2.3 + 0.9 * math.sin(a), 0.72 * math.cos(a)
        far, out_ = r.uniform(0.1, 0.62), r.uniform(-0.04, 0.24)
        manor.tube([(BREAK + 0.6, y, z), (BREAK + 0.1, y, z), (BREAK + 0.1 - far * 0.6, y + out_ * 0.4 * math.sin(a), z + out_ * 0.4 * math.cos(a)), (BREAK + 0.1 - far, y + out_ * math.sin(a), z + out_ * math.cos(a))], 0.011, m["bone"], 5, "stringer").parent = hull
    for i in range(14):
        y, z = 2.3 + r.uniform(-0.5, 0.7), r.uniform(-0.45, 0.45)
        L, hang = r.uniform(0.35, 1.5), r.uniform(0.2, 0.9)
        manor.tube([(BREAK + 0.7 - (L + 0.7) * t / 9, y - hang * (t / 9) ** 2, z + 0.12 * math.sin(t * 0.8 + i)) for t in range(10)], r.choice((0.006, 0.009, 0.014)), m[r.choice(("rubber", "rubber", "seat", "white"))], 6, "kabel").parent = hull

    cabin(hull, m, r)

    # a lamp still on, the winch's cable run out through its door, and what hung on it
    glow, dome = p.get("cabin", 60.0), (1.0, 0.62, 0.34)
    kit.soft(hull, "plafonnier", (0.5, 2.94, 0.1), (0.34, 0.03, 0.14), builders.emissive("heli_lamp", dome, 14.0 if glow else 0.0), 0.012, 2)
    if glow:
        for at, power, col in (((0.5, 2.8, 0.1), glow, dome), ((5.5, 2.5, 0.0), glow * 0.22, (0.4, 1.0, 0.72))):
            ob = street.area_light(hull, at, 0.5, 0.4, power, col, "cabine")
            ob.data.type, ob.data.shadow_soft_size = "POINT", 0.12
        for z, col, key in ((2.5, (0.1, 1.0, 0.3), "sb"), (-2.5, (1.0, 0.05, 0.03), "bb")):
            kit.soft(hull, "navigatielicht", (3.1, 1.32, z), (0.06, 0.05, 0.05), builders.emissive("heli_" + key, col, 30.0), 0.02, 3)
    lamp = p.get("lamp", 0.0)                              # its landing light, wherever it happens to point
    kit.lathe(hull, "landingslicht", [(0.0, 0.0), (0.075, 0.0), (0.085, 0.03), (0.0, 0.032)], builders.emissive("heli_landing", (0.9, 0.95, 1.0), 60.0 if lamp else 0.0), (0, 0, 0), 28).matrix_local = Matrix.Translation(builders.g2b((6.4, 1.0, 0.45))) @ Matrix.Rotation(math.radians(70), 4, "Y")

    # the float, by itself on the street
    if off.any():
        P = hurt.copy()
        c = P[np.unique(F[off])].mean(0)
        e = builders.empty_at("drijver", (0, 0, 0), 0)
        e.parent = root
        build(e, "drijver", P - c, F[off], kind[off], row[off], m, V)
        x, z = p.get("float", (2.4, -5.0))
        e.location, e.rotation_euler = builders.g2b((x, 0.42, z)), (math.radians(118), math.radians(8), math.radians(37))


def cabin(root, m, r):
    """What you see of it through the open door: quilted walls, the red webbing they sat on, a rail to clip on to, the
    stretcher that was going down for the first of them."""
    kit.soft(root, "wand", (1.6, 2.02, -0.66), (4.6, 1.7, 0.04), m["quilt"], 0.015, 2)
    kit.soft(root, "vloer", (1.6, 1.0, 0), (4.8, 0.04, 1.9), m["cabin"], 0.006, 1)
    kit.soft(root, "schot", (3.95, 2.0, 0), (0.04, 1.8, 1.8), m["quilt"], 0.015, 2)
    kit.soft(root, "schot", (-0.62, 2.0, 0), (0.04, 1.7, 1.8), m["quilt"], 0.015, 2)
    kit.soft(root, "hemel", (1.6, 2.96, 0), (4.6, 0.03, 1.7), m["quilt"], 0.012, 2)
    for x in (0.2, 0.75, 1.3, 1.85, 2.4, 2.95):
        kit.soft(root, "zitje", (x, 1.42, -0.4), (0.5, 0.03, 0.44), m["web"], 0.012, 2)
        for u in (-0.17, -0.06, 0.06, 0.17):
            kit.soft(root, "band", (x + u, 1.86, -0.62), (0.05, 0.86, 0.012), m["web"], 0.004, 1)
        for y in (1.62, 1.9, 2.18):
            kit.soft(root, "band", (x, y, -0.612), (0.48, 0.05, 0.012), m["web"], 0.004, 1)
    for y, z in ((1.41, -0.19), (1.41, -0.61), (2.3, -0.62)):
        manor.tube([(-0.1, y, z), (3.25, y, z)], 0.015, m["steel"], 8, "zitbuis").parent = root
    manor.tube([(-0.5, 2.82, 0.55), (3.2, 2.82, 0.55)], 0.016, m["rail"], 8, "stang").parent = root
    for x in (0.35, 0.62, 1.7):                            # harnesses on it
        L = r.uniform(0.35, 0.6)
        for q in (-0.05, 0.05):
            manor.tube([(x, 2.81, 0.55), (x + q, 2.81 - L * 0.5, 0.55 + q), (x + q * 0.4, 2.81 - L, 0.55)], 0.012, m["web"], 6, "harnas").parent = root
    e = builders.empty_at("brancard", builders.g2b((1.5, 1.16, 0.45)), 9)        # (a basket stretcher, half out of the door)
    e.parent = root
    e.location, e.rotation_euler = builders.g2b((1.25, 1.2, 0.62)), (math.radians(-12), math.radians(4), math.radians(-24))
    rim = [(0.95 * math.copysign(abs(math.cos(a)) ** 0.55, math.cos(a)), 0.2, 0.29 * math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a))) for a in (math.tau * i / 48 for i in range(49))]
    manor.tube(rim, 0.016, m["steel"], 8, "rand").parent = e
    rows = [(1.0, 0.2), (0.97, 0.1), (0.88, 0.03), (0.6, 0.0)]
    n = len(rim) - 1
    vs = [(x * s, y, z * s) for s, y in rows for x, _, z in rim[:-1]] + [(0, 0, 0)]
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)] + [(3 * n + i, 3 * n + (i + 1) % n, 4 * n) for i in range(n)]
    manor.fab("bak", vs, fs, m["bag"], e, 60)
    for x in (-0.55, -0.05, 0.45):
        kit.soft(e, "riem", (x, 0.205, 0), (0.05, 0.012, 0.6), m["rubber"], 0.004, 1)
    for x, z, w, h, d in ((2.55, 0.1, 0.5, 0.3, 0.32), (3.0, 0.35, 0.36, 0.42, 0.28)):       # its bags, thrown to the low side
        kit.soft(root, "tas", (x, 1.02 + h / 2, z - 0.5), (w, h, d), m["bag"], 0.05, 3)
        kit.soft(root, "tasrits", (x, 1.02 + h, z - 0.5), (w * 0.8, 0.012, 0.03), m["rubber"], 0.004, 1)


def rotorblad(root, p, w, h, d):
    """The outer end of a blade: `long` metres of it, its root torn, along local x (the tip at +x)."""
    k, m, r = parts(), stuff(), random.Random(p.get("seed", 5))
    V, F, kind, piece = k["v"], k["f"], k["kind"], k["piece"]
    q = max(np.unique(piece[kind == "blade"]), key=lambda i: np.ptp(V[F[piece == i]].reshape(-1, 3), axis=0).max())
    s = piece == q
    P = V[np.unique(F[s])]
    c = P - np.array(HUB)
    way = (c.mean(0) * (1, 0, 1)) / np.linalg.norm(c.mean(0) * (1, 0, 1))
    side = np.array((-way[2], 0, way[0]))
    far = (V - np.array(HUB)) @ way
    top, long = far[np.unique(F[s])].max(), p.get("long", 6.6)
    L = np.c_[far - (top - long), V[:, 1] - P[:, 1].mean(), (V - np.array(HUB)) @ side]
    L[:, 1] = L[:, 1] * 0.35 + p.get("bend", 0.012) * (L[:, 0] - long / 2) ** 2
    edge = np.array([0.16 * noise.noise((q_[2] * 9, 0.3, 1.0)) for q_ in L])
    ok = s & (L[F][:, :, 0] > edge[F]).all(1)
    build(root, "blad", L, F[ok], kind[ok], k["row"][ok], m, L)
    tip = builders.material({"color": [0.42, 0.2, 0.01], "rough": 0.4, "noise": 0.4, "grime": 0.7, "bevel": 0.0})
    a, b = np.median(L[np.unique(F[ok])][:, 2]), np.ptp(L[np.unique(F[ok])][:, 2])
    y = p.get("bend", 0.012) * (long / 2 - 0.3) ** 2
    kit.soft(root, "tipverf", (long - 0.34, y, a), (0.42, 0.06, b * 1.03), tip, 0.012, 3)
    for _ in range(26):
        z0, L0 = a + r.uniform(-0.45, 0.45) * b, r.uniform(0.06, 0.5)
        y0 = p.get("bend", 0.012) * (long / 2) ** 2
        manor.tube([(0.1, y0, z0), (0.1 - L0 * 0.5, y0 + r.gauss(0, 0.02), z0 + r.gauss(0, 0.03)), (0.1 - L0, y0 + r.gauss(0, 0.07), z0 + r.gauss(0, 0.08))], r.uniform(0.003, 0.011), m[r.choice(("foam", "blade", "bone"))], 5, "splinter").parent = root


kit.PROPS.update({"helikopter": helikopter, "rotorblad": rotorblad})
