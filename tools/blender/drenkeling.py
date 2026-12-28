# damned_waters/tools/blender/drenkeling.py
# Purpose: the game's own drowned people (engine/assets/characters/*.dwc, sculpted and painted by tools/characters) as part of a set:
# posed once, their hair let loose in the water. Used by metro.py for whoever came up to the flood wall and found it shut.
#   place(root, "woman_dress", at=(x, y, z), yaw=180, pose="glas", brim=1.2)      at: where the feet would be; she faces local -z at yaw 0
#   {"type": "drenkeling", "who": "pieter", "pose": "drijft", "pos": [...], "yaw": 0}      as a prop of its own
#
# ELI5: the same actors as in the game, asked to stand very still.
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import kit
from roomspec import g2b

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "characters"))
import dwc  # noqa: E402
import posing  # noqa: E402

CAST = REPO / "engine" / "assets" / "characters"
_curl = lambda s, a, b=None: {f"{f}{k}_{s}": [("x", a if k == 1 else (b if b is not None else a))] for f in ("index", "middle", "ring", "little") for k in (1, 2, 3)}
# Which way each joint turns (posing.frames: x forward and up, y round, z sideways)
POSES = {
    # slumped against the glass, both palms on it over her head, knees gone
    "glas": {"pelvis": [("x", -9)], "spine": [("x", 5)], "chest": [("x", 4), ("y", 7)], "neck": [("x", 6), ("z", 7)], "head": [("x", 10), ("z", 13), ("y", -12)], "jaw": [("x", -13)],
             "sho_l": [("z", -17), ("x", 141)], "elb_l": [("x", 26)], "wri_l": [("x", -58)], "sho_r": [("z", 23), ("x", 118)], "elb_r": [("x", 47)], "wri_r": [("x", -66)],
             "hip_l": [("x", 58)], "kne_l": [("x", -118)], "ank_l": [("x", -30)], "hip_r": [("x", 74), ("z", 7)], "kne_r": [("x", -131)], "ank_r": [("x", -30)], **_curl("l", -5), **_curl("r", 4)},
    # one arm up over the top of the wall, the fingers hooked on it, the rest of him hanging from it
    "haak": {"pelvis": [("x", -6), ("z", -5)], "spine": [("z", 4)], "chest": [("y", -16), ("z", 6)], "neck": [("x", 12), ("z", -11)], "head": [("x", 17), ("z", -17)], "jaw": [("x", -17)],
             "sho_l": [("z", -8), ("x", 164)], "elb_l": [("x", 14)], "wri_l": [("x", 41)], "sho_r": [("z", 15), ("x", 30)], "elb_r": [("x", 26)],
             "hip_l": [("x", 50)], "kne_l": [("x", -109)], "ank_l": [("x", -30)], "hip_r": [("x", 66)], "kne_r": [("x", -124)], "ank_r": [("x", -30)], **_curl("l", 38), **_curl("r", 18)},
    # both arms flung out, the fingers spread: made to be seen as a shadow, on a wall seen aslant (arms held up fold into a pillar there)
    "roept": {"chest": [("x", -5)], "neck": [("z", 6)], "head": [("x", -8), ("z", 8)], "jaw": [("x", -15)], "sho_l": [("z", -112), ("x", 5)], "elb_l": [("z", -21)], "wri_l": [("z", 16)], "sho_r": [("z", 104), ("x", 4)], "elb_r": [("z", 38)], "wri_r": [("z", -14)],
              "hip_l": [("x", 12), ("z", -7)], "kne_l": [("x", -34)], "ank_l": [("x", -36)], "hip_r": [("x", 30), ("z", 9)], "kne_r": [("x", -58)], "ank_r": [("x", -36)], **_curl("l", 7), **_curl("r", 10)},
    # face down at the surface, arms and legs let go: the way they float
    "drijft": {"pelvis": [("x", -84)], "spine": [("x", 9)], "chest": [("x", 10)], "neck": [("x", 13)], "head": [("x", 20), ("y", 14)], "sho_l": [("z", -24), ("x", 78)], "elb_l": [("x", 24)], "sho_r": [("z", 34), ("x", 97)], "elb_r": [("x", 15)],
               "hip_l": [("x", 30), ("z", -6)], "kne_l": [("x", -27)], "ank_l": [("x", -34)], "hip_r": [("x", 47), ("z", 8)], "kne_r": [("x", -44)], "ank_r": [("x", -36)], **_curl("l", 16), **_curl("r", 22)},
    # hanging upright in deep water, arms risen, as if asking something
    "hangt": {"pelvis": [("x", 7)], "chest": [("y", 9)], "neck": [("x", 15)], "head": [("x", 24), ("z", 9)], "jaw": [("x", -12)], "sho_l": [("z", -48), ("x", 62)], "elb_l": [("x", 33)], "sho_r": [("z", 61), ("x", 48)], "elb_r": [("x", 42)],
              "hip_l": [("x", 14), ("z", -5)], "kne_l": [("x", -32)], "ank_l": [("x", -38)], "hip_r": [("x", 26), ("z", 7)], "kne_r": [("x", -51)], "ank_r": [("x", -40)], **_curl("l", 14), **_curl("r", 19)},
}


def skin(who):
    """The baked paint: colour (cut out where its alpha says so), and how wet and rough it is."""
    name = f"cast_{who}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    from manor_mats import Net
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    n, out = Net(nt), nt.nodes.new("ShaderNodeOutputMaterial")
    uv = n.uv()
    n.image(CAST / f"{who}_color.png", uv)
    tex = next(q for q in nt.nodes if q.type == "TEX_IMAGE")
    sep = n.node("ShaderNodeSeparateColor")
    nt.links.new(n.image(CAST / f"{who}_surface.png", uv, False), sep.inputs[0])
    b = n.node("ShaderNodeBsdfPrincipled")
    n.put(n.mix(tex.outputs["Color"], (0.5, 0.62, 0.56), 0.16, "MIX"), b.inputs["Base Color"])      # (the blood has gone out of it: a night in the water)
    n.put(sep.outputs["Green"], b.inputs["Roughness"])
    clear, mx = n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeMixShader")
    n.put(n.math("GREATER_THAN", tex.outputs["Alpha"], 0.5), mx.inputs[0])
    nt.links.new(clear.outputs[0], mx.inputs[1])
    nt.links.new(b.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def place(root, who, at=(0, 0, 0), yaw=0.0, pose="glas", brim=None, seed=1, hair=3, high=None):
    """One of the cast under root. high: where the top of the head comes (else the feet stand at at[1]); brim: how high the water is:
    hair doesn't float out of it."""
    import builders
    ch, r = dwc.read(CAST / f"{who}.dwc"), random.Random(seed)
    rest = np.asarray(ch.joints, float)
    pose = dict(POSES[pose])
    for j in ("sho_l", "sho_r", "head", "hip_l", "hip_r"):                     # (nobody hangs quite like the next one)
        pose[j] = list(pose.get(j, [])) + [("x", r.uniform(-6, 6)), ("z", r.uniform(-4, 4))]
    R, t = posing.frames(rest, pose)
    moved = [posing.bend(np.asarray(p.pos, float), p.joints, p.weights, R, t) for p in ch.parts]
    V = np.concatenate(moved)
    if high is not None:
        h = posing.JOINTS.index("head")
        shift = high - ((R[h] @ (rest[h] + np.array([0.0, 0.13, 0.0])) + t[h])[1])
    else:
        shift = -V[:, 1].min()
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    set_ = lambda P: np.stack([P[:, 0] * c + P[:, 2] * s + at[0], P[:, 1] + shift + at[1], -P[:, 0] * s + P[:, 2] * c + at[2]], 1)
    k, faces, where, uv, painted = 0, [], [], [], []
    for p, v in zip(ch.parts, moved):
        where.append(set_(v))
        faces.append(np.asarray(p.tris, int) + k)
        uv.append(p.uv_or_zero())
        painted.append(np.full(len(p.tris), 0 if p.mat[0] == 100 else 1))
        k += len(v)
    P, F, U, M = np.concatenate(where), np.concatenate(faces), np.concatenate(uv), np.concatenate(painted)
    me = bpy.data.meshes.new(who)
    me.from_pydata([g2b(q) for q in P.tolist()], [], F.tolist())
    lay = me.uv_layers.new(name="UVMap")
    at_ = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", at_)
    lay.data.foreach_set("uv", np.stack([U[at_, 0], 1 - U[at_, 1]], 1).astype(np.float32).ravel())
    me.materials.append(skin(who))
    me.materials.append(builders.material({"color": [0.42, 0.44, 0.4], "rough": 0.12, "bevel": 0.0}))      # (eyes, gone white)
    me.polygons.foreach_set("material_index", M.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(who, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    if hair:
        scalp = [(a, R[a.joint] @ (rest[a.joint] + a.pos) + t[a.joint], R[a.joint] @ a.dir) for a in ch.anchors if a.name.startswith("hair")]
        if scalp:
            tresses(root, set_(np.array([q for _, q, _ in scalp])), set_(np.array([q + d for _, q, d in scalp])), r, brim if brim is not None else 9.0, hair)
    return ob


def tresses(root, roots, ends, r, brim, count):
    """Wet hair with nothing pulling it down: it stands off the scalp, drifts one way together, and flattens out under the surface."""
    import builders
    from mathutils import noise
    cu = bpy.data.curves.new("haar", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 0.0011, 1
    drift = Vector((r.uniform(-0.5, 0.5), 0.75, r.uniform(-0.25, 0.25)))
    for a, b in zip(roots, ends):
        for _ in range(count):
            q = Vector(a) + Vector((r.gauss(0, 0.006), r.gauss(0, 0.004), r.gauss(0, 0.006)))
            d = (Vector(b) - Vector(a)).normalized()
            n, step = 13, r.uniform(0.022, 0.036)
            pts = [q]
            for i in range(n):
                f = i / n
                w = Vector((noise.noise((q.x * 6, q.y * 6, i * 0.35)), noise.noise((q.y * 6, q.z * 6, 9 + i * 0.35)), noise.noise((q.z * 6, q.x * 6, 5 + i * 0.35))))
                d = (d * 0.62 + drift * 0.3 * f + w * 0.42).normalized()
                q = q + d * step
                if q.y > brim - 0.012:
                    q.y, d.y = brim - 0.012 - 0.01 * r.random(), 0.0
                pts.append(q.copy())
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for i, v in enumerate(pts):
                sp.points[i].co = (*g2b(v), 1.0)
                sp.points[i].radius = 1.0 - 0.7 * i / len(pts)
    cu.materials.append(builders.material({"color": [0.022, 0.015, 0.011], "rough": 0.35, "bevel": 0.0}))
    ob = bpy.data.objects.new("haar", cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root


def drenkeling(root, p, w, h, d):
    place(root, p.get("who", "woman_dress"), pose=p.get("pose", "drijft"), brim=p.get("brim"), seed=p.get("seed", 1), high=p.get("high"))


kit.PROPS.update({"drenkeling": drenkeling})
