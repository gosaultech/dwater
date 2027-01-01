# damned_waters/tools/blender/noord.py
# Purpose: Station Noord, the end of the line: "veldbedden" (camp beds made up in rows by the hundred, their blankets just over the water) and
# "waterspiegel" (a flood standing still: one black sheet of water, at any height), and "perronkap" (the ribbed roof over its platform).
#
# ELI5: a dormitory laid for a school that never came, on a mirror.
import math
import random

import bpy
from mathutils import Matrix, noise

import builders
import kit
from street import Acc, M, lbox

WOL = {"ph": "rough_linen", "mono": 1.0, "rough": 0.95, "grime": 0.5, "bevel": 0.0}
_bedden = []


def cloth(name, nx, ny, at, m):
    """A sheet of nx by ny squares; at(u, v) -> (x, y, up), u and v 0..1."""
    P = [at(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    ob = kit.mesh(name, [(x, z, -y) for x, y, z in P], F, m, None, smooth=True)
    uv = ob.data.uv_layers.active or ob.data.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", [c for f in F for v in f for c in (P[v][0], P[v][1])])
    return ob


def bed(seed, h=0.44, w=0.72, d=1.92, used=False):
    """One camp bed, made up: canvas on crossed legs, a grey blanket hanging over its sides, the sheet turned down, a pillow somebody plumped. Head at +y (local -z)."""
    r, m = random.Random(seed), builders.material
    s = seed * 3.7
    grey = [(0.17, 0.175, 0.18), (0.2, 0.185, 0.155), (0.13, 0.15, 0.175)][seed % 3]
    wool, linen = m(dict(WOL, tint=list(grey))), m(dict(WOL, tint=[0.62, 0.61, 0.57]))
    sag = lambda x: -0.035 * (1 - (2 * x / w) ** 2)
    crease = lambda x, y, k: 0.010 * noise.noise((x * 4 + s, y * 7, k)) + 0.005 * noise.noise((x * 13, y * 17 + s, k + 2))

    def drape(y0, y1, hang, lift, thrown=0.0):
        half = w / 2 + 0.02

        def at(u, v):
            y = y0 + (y1 - y0) * v
            t = (u * 2 - 1) * (half + hang)
            x = max(-half, min(half, t))
            over = abs(t) - half
            z = h + lift + (sag(x) if over <= 0 else 0) + crease(t, y, 1.0)
            if over > 0:
                fold = 0.018 * math.sin(y * 21 + s) + 0.02 * noise.noise((y * 5 + s, 1.0, 0.0))
                return ((abs(half) + 0.012 + fold * over / hang) * (1 if t > 0 else -1), y, z - over * (1 + 0.25 * noise.noise((y * 2.2 + s, 5.0, 0.0))))
            return (x, y + thrown * max(0.0, v - 0.5) * noise.noise((x * 3 + s, 2.0, 1.0)), z + thrown * 0.22 * max(0.0, v - 0.55) * (1 + noise.noise((x * 5 + s, y * 5, 7.0))))
        return at
    turn = 0.42 if not used else 0.0
    obs = [cloth("veldbed_doek", 6, 14, lambda u, v: ((u - 0.5) * w, (v - 0.5) * d, h + sag((u - 0.5) * w)), m({"color": [0.05, 0.062, 0.035], "rough": 0.9, "noise": 0.3, "grime": 0.5, "bevel": 0.0})),
           cloth("veldbed_deken", 26, 40, drape(-d / 2 - 0.02, turn, 0.17 + 0.03 * r.random(), 0.022, 0.8 if used else 0.0), wool),
           cloth("veldbed_laken", 26, 10, drape(turn - 0.02, turn + 0.2, 0.13, 0.036), linen)]

    def pillow(u, v):
        a, b = u * 2 * math.pi, (v - 0.5) * math.pi
        q = lambda c, e: math.copysign(abs(c) ** e, c)
        x, y, z = q(math.cos(b), 0.5) * q(math.cos(a), 0.45), q(math.cos(b), 0.5) * q(math.sin(a), 0.45), math.sin(b)
        dent = -0.045 * math.exp(-(x * x * 3 + y * y * 5)) if z > 0 else 0
        return (x * 0.28, 0.73 + y * 0.165, h + 0.045 + z * 0.062 * (1 - 0.5 * (x * x) ** 2) + dent * (1.6 if used else 1.0) + 0.006 * noise.noise((x * 5 + s, y * 5, z)))
    obs.append(cloth("veldbed_kussen", 34, 16, pillow, linen))
    a = Acc()
    for x in (-w / 2, w / 2):
        a.rod((x, h, -d / 2), (x, h, d / 2), 0.013, 0.013, 8)
    for y in (-d / 2 + 0.12, 0.0, d / 2 - 0.12):
        for k in (1, -1):
            a.rod((-w / 2 * k, 0.0, -y), (w / 2 * k, h, -y), 0.011, 0.011, 6)
    obs.append(a.build("veldbed_poot", m({"color": [0.4, 0.41, 0.42], "rough": 0.35, "metal": 0.9, "noise": 0.3, "bevel": 0.0}), None, smooth=False))
    t = cloth("veldbed_kaartje", 1, 4, lambda u, v: (-0.1 + 0.085 * u, -d / 2 - 0.055 - 0.004 * math.sin(3 * v), h - 0.02 - 0.12 * v), m({"color": [0.6, 0.57, 0.48], "rough": 0.8, "bevel": 0.0}))
    obs.append(t)
    obs = [o for o in obs if o is not None]
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()
    me = obs[0].data
    bpy.data.objects.remove(obs[0])
    me.name, me.use_fake_user = "veldbed", True
    return me


def veldbedden(root, p, w, h, d):
    """Rows of them over w by d: "step": [across, along]; "gone": a few numbers of beds that floated off their rows; "used": the number of the one that has been slept in."""
    r = random.Random(p.get("seed", 5))
    try:
        ok = bool(_bedden) and all(q.name is not None for q in _bedden)
    except ReferenceError:
        ok = False
    if not ok:
        _bedden[:] = [bed(k) for k in range(6)] + [bed(7, used=True)]
    dx, dz = p.get("step", [1.5, 2.9])
    nx, nz, gone, used = max(1, int(w / dx)), max(1, int(d / dz)), set(p.get("gone", ())), p.get("used", -1)
    for i in range(nx * nz):
        x, z = -w / 2 + dx * (i % nx + 0.5) + r.gauss(0, 0.03), -d / 2 + dz * (i // nx + 0.5) + r.gauss(0, 0.04)
        ob = bpy.data.objects.new("veldbed", _bedden[6 if i == used else r.randrange(6)])
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = root
        yaw = r.gauss(0, 1.6) + (r.uniform(-70, 70) if i in gone else 0)
        if i in gone:
            x, z = x + r.uniform(-0.6, 0.6), z + r.uniform(-0.6, 0.6)
        ob.matrix_local = Matrix.Translation((x, -z, 0.0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")


def waterspiegel(root, p, w, h, d):
    """Standing water, w by d, at the prop's height: black, and hardly moving."""
    nx, nz = 2, 2
    P = [(-w / 2 + w * i / nx, 0.0, d / 2 - d * j / nz) for j in range(nz + 1) for i in range(nx + 1)]
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]
    m = bpy.data.materials.new("waterspiegel")
    m.use_nodes = True
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*p.get("color", (0.004, 0.007, 0.007)), 1)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["IOR"].default_value = 1.33
    co, bump = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeBump")
    big, small, add = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMath")
    big.inputs["Scale"].default_value, small.inputs["Scale"].default_value = 0.9, 6.0
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.12
    for q in (big, small):
        nt.links.new(co.outputs["Object"], q.inputs["Vector"])
    nt.links.new(small.outputs["Fac"], add.inputs[0])
    nt.links.new(big.outputs["Fac"], add.inputs[2])
    nt.links.new(add.outputs[0], bump.inputs["Height"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = p.get("ripple", 0.05), 0.1
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    kit.mesh("waterspiegel", P, F, m, root)


def perronkap(root, p, w, h, d):
    """The roof over an outdoor platform, along local x: a ribbed steel deck on two long beams, arms out from a middle row of posts, a gutter
    each side, tubes in pairs under it. "on": the share of the tubes that still burn (the army's generator feeds a few)."""
    r = random.Random(p.get("seed", 3))
    steel = M({"color": [0.07, 0.085, 0.1], "rough": 0.42, "metal": 0.4, "noise": 0.4, "grime": 1.2, "rust": 0.35, "silt": 0.9})
    deck = M({"color": [0.2, 0.205, 0.2], "rough": 0.55, "metal": 0.3, "noise": 0.4, "grime": 1.6, "streaks": 1.0, "rust": 0.2})
    step, P, F = 0.15, [], []
    for i in range(int(w / step) + 1):                       # the deck: a ribbed sheet, seen from below
        x, y = -w / 2 + i * step, h + (0.055 if i % 4 in (1, 2) else 0.0)
        P += [(x, y, -d / 2), (x, y, d / 2)]
        if i:
            F.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    kit.mesh("kap_dek", P, F, deck, root)
    lbox(root, "kap_top", (-w / 2, h + 0.08, -d / 2), (w / 2, h + 0.2, d / 2), deck)
    a = Acc()
    for z in (-d / 2, d / 2):                                # the edges: a fascia with its gutter
        a.box((-w / 2, h - 0.1, z - 0.06), (w / 2, h + 0.26, z + 0.06))
    for z in (-d * 0.3, d * 0.3):                            # two long beams, with flanges
        a.box((-w / 2, h - 0.3, z - 0.02), (w / 2, h, z + 0.02))
        a.box((-w / 2, h - 0.33, z - 0.1), (w / 2, h - 0.3, z + 0.1))
    n = max(2, int(w / 9.0))
    for k in range(n + 1):
        x = -w / 2 + 1.0 + (w - 2.0) * k / n
        a.box((x - 0.13, 0.0, -0.13), (x + 0.13, h - 0.2, 0.13))
        a.box((x - 0.24, 0.0, -0.24), (x + 0.24, 0.05, 0.24))
        for s in (-1, 1):                                    # an arm each way, deep at the post and thin at the gutter
            a.rod((x, h - 1.05, 0.0), (x, h - 0.36, s * d * 0.3), 0.06, 0.05, 8)
            a.box((x - 0.05, h - 0.62, min(0, s * d * 0.3)), (x + 0.05, h - 0.33, max(0, s * d * 0.3)))
            a.box((x - 0.05, h - 0.3, min(s * d * 0.3, s * d / 2)), (x + 0.05, h - 0.06, max(s * d * 0.3, s * d / 2)))
    a.build("kap_staal", steel, root, smooth=False)
    on, off, case = builders.emissive("kap_buis", (0.86, 0.94, 1.0), p.get("glow", 7.0)), M({"color": [0.4, 0.4, 0.39], "rough": 0.3}), M({"color": [0.3, 0.31, 0.31], "rough": 0.4, "grime": 1.4})
    for k in range(int(w / 3.0)):
        x = -w / 2 + 1.5 + k * 3.0
        for z in (-d * 0.17, d * 0.17):
            if r.random() < 0.08:                            # (one that fell)
                continue
            lbox(root, "kap_bak", (x - 0.78, h - 0.3, z - 0.09), (x + 0.78, h - 0.22, z + 0.09), case)
            for q in (-0.045, 0.045):
                lbox(root, "kap_buis", (x - 0.74, h - 0.325, z + q - 0.014), (x + 0.74, h - 0.297, z + q + 0.014), on if r.random() < p.get("on", 0.4) else off)
            for q in (-0.6, 0.6):
                lbox(root, "kap_beugel", (x + q - 0.01, h - 0.22, z - 0.01), (x + q + 0.01, h, z + 0.01), case)


kit.PROPS.update({"perronkap": perronkap, "veldbedden": veldbedden, "waterspiegel": waterspiegel})
