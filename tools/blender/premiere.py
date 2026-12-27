# damned_waters/tools/blender/premiere.py
# Purpose: what stood on the pavement of Theater de Zilvermaan that evening: the red carpet (it floated off, and lay
# down where the water left it), brass posts with their velvet ropes, searchlights with their beams still up in the
# clouds, the photographers' cameras and the steps they stood on; and what came floating out of the bookshop.
#   {"type": "loper", "pos", "path": [[x, z], ...], "wide": 2.4, "float": how far it rides up and down, "seed"}
#   {"type": "koord", "pos", "posts": [[x, z], ...], "down": [which lie flat], "slack": [which rope is off its hook]}
#   {"type": "schijnwerper", "pos", "yaw", "tilt": from upright, "beam": metres (0: out), "down": bool}
#   {"type": "statief", "pos", "yaw", "high", "flash": bool, "down": bool}      {"type": "trapje", "pos", "yaw", "down"}
#   {"type": "boeken", "pos", "size": [w, 0, d], "count", "seed"}
#
# ELI5: the party's furniture, the morning after, except that it's still the night.
import math
import random

import bpy
from mathutils import Vector, noise

import builders
import kit
import manor
import manor_mats

BRASS = {"color": [0.5, 0.33, 0.11], "rough": 0.24, "metal": 1.0, "noise": 0.5, "grime": 0.7, "silt": 0.7, "bevel": 0.0}
BLACK = {"color": [0.012, 0.012, 0.013], "color2": [0.02, 0.02, 0.021], "rough": 0.42, "noise": 0.6, "grime": 0.6, "silt": 0.6, "bevel": 0.0}


# ── What it's made of ────────────────────────────────────────────────────────────
def tapijt(n, out, k):
    """Red carpet with a gold line down each side, soaked through: near black where it lies in the water, its pile
    combed flat one way, mud where feet and the river went over it."""
    pile, _, nor = n.scan("velour_velvet", 0.6)
    tc = n.node("ShaderNodeTexCoord")
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["UV"], sep.inputs[0])
    edge = n.math("ABSOLUTE", n.sub(sep.outputs["X"], k.get("half", 1.2)))         # (from the middle, metres)
    half = k.get("half", 1.2)
    gold = n.mul(n.ss(edge, half - 0.17, half - 0.165), n.ss(edge, half - 0.115, half - 0.12))
    nap = n.noise(2.2, 6.0, rough=0.6)
    col = n.mix((0.03, 0.0012, 0.0015), (0.13, 0.0035, 0.004), n.ss(nap, 0.32, 0.66))
    col = n.mix(col, (0.2, 0.105, 0.022), gold)
    mud = n.mul(n.ss(n.noise(1.3, 9.0, rough=0.66), 0.5, 0.64), 0.85)
    col = n.mix(col, (0.035, 0.024, 0.015), mud)
    wet = n.ss(n.noise(3.0, 4.0), 0.38, 0.62)
    b = n.shader(out, col, n.sub(0.7, n.mul(wet, 0.3)), n.bump(n.noise(520.0, 2.0), 0.35, 0.002, n.normal(nor, 0.6)), **{"Sheen Weight": 0.08, "Sheen Roughness": 0.4, "Sheen Tint": (0.8, 0.12, 0.1, 1.0)})
    b.inputs["Specular IOR Level"].default_value = 0.28
    return b


def bundel(n, out, k):
    """A beam of light in wet air, faked on a cone: thickest looked at through its middle, thinning as it climbs.
    It is never seen by anything but the lens and the water."""
    nt = n.nt
    lw = n.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    middle = n.math("POWER", n.sub(1.0, lw.outputs["Facing"]), 4.0)
    sep = n.node("ShaderNodeSeparateXYZ")
    tc = n.node("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])
    far = n.math("POWER", n.sub(1.0, sep.outputs["Y"]), k.get("fade", 1.7))
    rags = n.add(0.6, n.mul(n.noise(0.35, 5.0), 0.8))
    e, t, a = n.node("ShaderNodeEmission"), n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeAddShader")
    e.inputs["Color"].default_value = (*k.get("color", (0.72, 0.85, 1.0)), 1)
    n.put(n.mul(n.mul(middle, far), n.mul(rags, k.get("strength", 0.16))), e.inputs["Strength"])
    nt.links.new(e.outputs[0], a.inputs[0])
    nt.links.new(t.outputs[0], a.inputs[1])
    nt.links.new(a.outputs[0], out.inputs["Surface"])
    return e


for q in (tapijt, bundel):
    manor_mats.RECIPES[q.__name__] = q
manor_mats.WEAR["tapijt"] = {"bevel": 0.0, "grime": 0.0, "silt": 0.0}
manor_mats.WEAR["bundel"] = {"bevel": 0.0, "grime": 0.0, "silt": 0.0}


def turned(root, name, profile, m, at, seg=24, about="x", deg=90):
    """A lathed thing with its axis laid over: about x (it then points along +z) or about z (along x)."""
    e = builders.empty_at(name, (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b(at)
    e.rotation_euler[0 if about == "x" else 1] = math.radians(deg)
    return kit.lathe(e, name, profile, m, (0, 0, 0), seg)


def hoop(root, name, profile, m, at, seg=40):
    """A ring turned from a closed profile (r, out), standing, facing +z: a porthole's rim. Nothing fills its middle."""
    n, V = len(profile), []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        V += [(at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + y) for r, y in profile]
    F = [(i * n + j, ((i + 1) % seg) * n + j, ((i + 1) % seg) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(seg) for j in range(n)]
    return kit.mesh(name, V, F, m, root, smooth=True)


# ── The carpet ───────────────────────────────────────────────────────────────────
def spline(P, step):
    """Catmull-Rom through the points, a sample every `step` metres."""
    P = [Vector((p[0], p[1])) for p in P]
    Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for j in range(max(2, int((c - b).length / step))):
            t = j / max(2, int((c - b).length / step))
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


def loper(root, p, w, h, d):
    wide, ride, seed = p.get("wide", 2.4), p.get("float", 0.03), p.get("seed", 1)
    line = spline(p["path"], 0.07)
    nx = 34
    V, UV, s = [], [], 0.0
    total = sum((b - a).length for a, b in zip(line, line[1:]))
    for i, q in enumerate(line):
        t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        out = Vector((-t.y, t.x))
        if i:
            s += (q - line[i - 1]).length
        loose = min(1.0, s / 1.5) * (0.35 + 0.65 * min(1.0, s / (0.6 * total)))        # (its first metres are still tacked down)
        turn = (line[min(i + 6, len(line) - 1)] - line[i]).normalized().cross((line[i] - line[max(i - 6, 0)]).normalized() if i > 5 else t)
        for j in range(nx + 1):
            a = (j / nx - 0.5) * wide
            rag = 0.05 * noise.noise((s * 1.1, seed, 0)) * loose
            x, z = q.x + out.x * (a * (1 - 0.02 * loose) + rag), q.y + out.y * (a * (1 - 0.02 * loose) + rag)
            swell = noise.noise((x * 0.55, z * 0.55, seed * 1.7)) * 1.3 + noise.noise((x * 1.7, z * 1.7, seed * 2.9)) * 0.7
            pinch = max(0.0, -turn * (1 if a > 0 else -1)) * abs(a) / wide             # it rucks up on the inside of a bend
            ruck = math.sin(s * 9.0 + 2.0 * noise.noise((s, a, seed))) * pinch * 0.55
            curl = max(0.0, abs(a) / (wide / 2) - 0.86) / 0.14
            y = 0.02 + (swell * ride + ruck * 0.2) * loose + 0.03 * loose * curl ** 2 * (0.5 + noise.noise((s * 0.8, 9.0 + (a > 0), seed)))
            V.append((x, y, z))
            UV.append((a + wide / 2, s))
    F = [(i * (nx + 1) + j, i * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j) for i in range(len(line) - 1) for j in range(nx)]
    m = builders.material({"manor": "tapijt", "half": wide / 2})
    ob = kit.mesh("loper", V, F, m, root, smooth=True)
    uv = ob.data.uv_layers.active or ob.data.uv_layers.new()
    for l, u in zip(ob.data.loops, uv.data):
        u.uv = UV[l.vertex_index]
    thick = ob.modifiers.new("dik", "SOLIDIFY")
    thick.thickness, thick.offset = 0.011, 1.0


# ── The posts and their ropes ────────────────────────────────────────────────────
def koord(root, p, w, h, d):
    r = random.Random(f"{p['pos']} koord")
    brass, rope = builders.material(BRASS), builders.material({"manor": "velvet", "color": p.get("color", [0.2, 0.008, 0.01])})
    lead = builders.material(BLACK)
    down, slack = set(p.get("down", ())), set(p.get("slack", ()))
    heads = []
    for i, (x, z) in enumerate(p["posts"]):
        e = builders.empty_at("paal", (0, 0, 0), 0)
        e.parent, e.location = root, builders.g2b((x, 0.0, z))
        kit.lathe(e, "voet", [(0.0, 0.0), (0.165, 0.0), (0.172, 0.012), (0.168, 0.022), (0.12, 0.036), (0.05, 0.05), (0.03, 0.075), (0.0, 0.075)], brass, (0, 0, 0), 40)
        kit.lathe(e, "voetrand", [(0.16, -0.002), (0.176, 0.0), (0.176, 0.01), (0.165, 0.014)], lead, (0, 0, 0), 40)
        kit.lathe(e, "paal", [(0.0, 0.06), (0.023, 0.06), (0.023, 0.86), (0.034, 0.875), (0.036, 0.9), (0.027, 0.912), (0.027, 0.925), (0.036, 0.935), (0.022, 0.95), (0.016, 0.962), (0.03, 0.975), (0.041, 1.0), (0.03, 1.03), (0.0, 1.042)], brass, (0, 0, 0), 24)
        if i in down:
            q = r.uniform(0, 2 * math.pi)
            e.rotation_euler = (math.radians(86) * math.cos(q), math.radians(86) * math.sin(q), 0)
            e.location.z = 0.1
        elif r.random() < 0.6:
            e.rotation_euler = (math.radians(r.uniform(-3, 3)), math.radians(r.uniform(-3, 3)), 0)
        bpy.context.view_layer.update()
        heads.append(e.matrix_basis @ Vector((0, 0, 0.905)))
    for i, (a, b) in enumerate(zip(heads, heads[1:])):
        loose = i in slack
        end = b if not loose else Vector((a.x + (b.x - a.x) * 0.55 + r.uniform(-0.2, 0.2), a.y + (b.y - a.y) * 0.55 + r.uniform(-0.2, 0.2), 0.03))
        L = (end - a).length
        pts = []
        for k in range(25):
            t = k / 24
            q = a.lerp(end, t)
            sag = 0.3 * L / 1.6 * 4 * t * (1 - t)
            q.z = max(0.028 + 0.01 * math.sin(k), q.z - sag * (1.0 if not loose else 1.5))
            pts.append((q.x, q.z, -q.y))
        manor.tube(pts, 0.021, rope, 12, "koord").parent = root
        for q, s in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            t = (Vector(s) - Vector(q)).normalized()
            manor.tube([tuple(Vector(q) + t * v) for v in (0.0, 0.03, 0.075)], [0.017, 0.026, 0.024], brass, 12, "beslag").parent = root


# ── The searchlights ─────────────────────────────────────────────────────────────
def schijnwerper(root, p, w, h, d):
    """A drum of a lamp in its fork, on a trolley; its beam goes up into the clouds and nobody waves it about."""
    shell = builders.material({"color": [0.1, 0.105, 0.11], "color2": [0.07, 0.072, 0.075], "rough": 0.36, "metal": 0.6, "noise": 0.7, "grime": 0.8, "streaks": 0.7, "silt": 0.6, "rust": 0.2, "bevel": 0.0})
    black, chrome = builders.material(BLACK), builders.material({"color": [0.6, 0.6, 0.6], "rough": 0.12, "metal": 1.0, "noise": 0.2, "bevel": 0.0})
    down, beam = p.get("down"), p.get("beam", 90.0)
    base = builders.empty_at("onderstel", (0, 0, 0), 0)
    base.parent = root
    if down:
        base.rotation_euler, base.location = (math.radians(74), 0, 0), (0, 0, 0.42)
    kit.soft(base, "wagen", (0, 0.24, 0), (0.95, 0.07, 0.75), black, 0.02, 2)
    kit.soft(base, "voorschakelkast", (0, 0.4, -0.2), (0.62, 0.26, 0.3), shell, 0.03, 3)
    for x in (-0.4, 0.4):
        for z in (-0.3, 0.3):
            turned(base, "wiel", [(0.0, -0.03), (0.09, -0.03), (0.105, -0.018), (0.105, 0.018), (0.09, 0.03), (0.0, 0.03)], black, (x * 1.2, 0.105, z), 24, "z")
    kit.lathe(base, "draaischijf", [(0.0, 0.0), (0.24, 0.0), (0.24, 0.05), (0.1, 0.08), (0.08, 0.2), (0.0, 0.2)], shell, (0, 0.27, 0.12), 28)
    cy, R = 1.12, 0.43
    for s in (-1, 1):                                        # the fork
        manor.tube([(0, 0.45, 0.12), (s * 0.3, 0.47, 0.12), (s * 0.5, 0.62, 0.12), (s * 0.52, cy, 0.12)], 0.032, black, 10, "vork").parent = base
        turned(base, "knop", [(0.0, -0.1), (0.05, -0.1), (0.05, 0.0), (0.07, 0.0), (0.075, 0.02), (0.05, 0.05), (0.0, 0.055)], black, (s * 0.53, cy, 0.12), 18, "z", 90 * s)
    lamp = builders.empty_at("lamp", (0, 0, 0), 0)
    lamp.parent, lamp.location = base, builders.g2b((0, cy, 0.12))
    lamp.rotation_euler[0] = math.radians(-p.get("tilt", 25))              # (its own up is where it shines)
    kit.lathe(lamp, "trommel", [(0.0, -0.4), (0.2, -0.39), (0.33, -0.34), (0.4, -0.24), (R, -0.1), (R, 0.3), (R + 0.025, 0.31), (R + 0.03, 0.35), (R + 0.005, 0.375), (R - 0.02, 0.375), (R - 0.02, 0.3)], shell, (0, 0, 0), 48)
    for k in range(9):                                       # cooling fins round its back
        kit.lathe(lamp, "rib", [(R - 0.02, 0.0), (R + 0.02, 0.0), (R + 0.02, 0.012), (R - 0.02, 0.012)], black, (0, -0.06 + 0.036 * k, 0), 48)
    lit = beam > 0
    kit.lathe(lamp, "spiegel", [(R - 0.03, 0.29), (0.3, 0.05), (0.15, -0.1), (0.0, -0.14)], builders.emissive("schijnwerper", (0.78, 0.89, 1.0), 45.0) if lit else chrome, (0, 0, 0), 40)
    for k in range(5):
        x = -0.32 + 0.16 * k
        half = math.sqrt(max(0.0, (R - 0.02) ** 2 - x * x))
        manor.tube([(x, 0.36, -half), (x, 0.36, half)], 0.007, black, 6, "rooster").parent = lamp
    for s in (-1, 1):                                        # barn-door handles
        manor.tube([(s * R, 0.15, -0.1), (s * (R + 0.09), 0.15, -0.08), (s * (R + 0.09), 0.15, 0.08), (s * R, 0.15, 0.1)], 0.012, black, 8, "greep").parent = lamp
    if lit:
        n, r0, r1 = 64, R - 0.03, R - 0.03 + beam * math.tan(math.radians(p.get("spread", 1.1)))
        steps = 24
        V = [((r0 + (r1 - r0) * j / steps) * math.cos(2 * math.pi * i / n), 0.36 + beam * j / steps, (r0 + (r1 - r0) * j / steps) * math.sin(2 * math.pi * i / n)) for j in range(steps + 1) for i in range(n)]
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(steps) for i in range(n)]
        ob = kit.mesh("bundel", V, F, builders.material({"manor": "bundel", "strength": p.get("strength", 0.16)}), lamp, smooth=True)
        uv = ob.data.uv_layers.active or ob.data.uv_layers.new()
        for l, u in zip(ob.data.loops, uv.data):
            u.uv = (0.0, (l.vertex_index // n) / steps)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_volume_scatter = False
        ld = bpy.data.lights.new("gloed", "POINT")           # what spills off its glass onto the things beside it
        ld.energy, ld.color, ld.shadow_soft_size = p.get("spill", 60.0), (0.78, 0.89, 1.0), 0.3
        o = bpy.data.objects.new("gloed", ld)
        bpy.context.scene.collection.objects.link(o)
        o.parent, o.location = lamp, builders.g2b((0, 0.75, 0))
        o.visible_camera = o.visible_glossy = False
    r = random.Random(p.get("seed", 3))                      # its cable, off to where the current comes from
    x, z, a, line = -0.2, -0.4, -1.6 + r.uniform(-0.5, 0.5), []
    for k in range(22):
        line.append((x, 0.03, z))
        a += r.uniform(-0.34, 0.34)
        x, z = x + 0.14 * math.cos(a), z + 0.14 * math.sin(a)
    if not down:
        manor.tube([(-0.2, 0.36, -0.35)] + line, 0.013, black, 8, "kabel").parent = root


# ── The photographers ────────────────────────────────────────────────────────────
def camera(root, flash, black, chrome, glass):
    """A press camera with a long lens and a flash on it, lens toward +z, standing on its foot at the origin."""
    kit.soft(root, "huis", (0, 0.055, 0), (0.15, 0.1, 0.07), black, 0.014, 3)
    kit.soft(root, "prisma", (0, 0.118, 0.006), (0.07, 0.045, 0.062), black, 0.012, 3)
    for x in (-0.055, 0.052):
        kit.lathe(root, "knop", [(0.0, 0.0), (0.013, 0.0), (0.013, 0.013), (0.0, 0.014)], chrome, (x, 0.104, 0.0), 14)
    turned(root, "lens", [(0.0, 0.03), (0.034, 0.03), (0.034, 0.05), (0.038, 0.055), (0.038, 0.1), (0.035, 0.104), (0.035, 0.12), (0.041, 0.126), (0.043, 0.19), (0.04, 0.192), (0.036, 0.17)], black, (0, 0.055, 0), 28)
    turned(root, "frontlens", [(0.0, 0.176), (0.022, 0.173), (0.036, 0.168)], glass, (0, 0.055, 0), 24)
    if flash:
        kit.soft(root, "flitsvoet", (0, 0.165, -0.006), (0.05, 0.06, 0.05), black, 0.008, 2)
        turned(root, "flitsschotel", [(0.014, 0.0), (0.03, 0.012), (0.075, 0.05), (0.086, 0.075), (0.083, 0.075), (0.028, 0.017), (0.0, 0.012)], chrome, (0, 0.215, 0.02), 32)
        turned(root, "flitsbuis", [(0.0, 0.05), (0.012, 0.045), (0.014, 0.03), (0.01, 0.01)], builders.emissive("flitsbuis", (1.0, 0.9, 0.75), 3.0), (0, 0.215, 0.02), 14)


def statief(root, p, w, h, d):
    import combino
    black, chrome = builders.material(BLACK), builders.material({"color": [0.6, 0.6, 0.58], "rough": 0.16, "metal": 1.0, "noise": 0.3, "bevel": 0.0})
    grey = builders.material({"color": [0.16, 0.16, 0.165], "rough": 0.35, "metal": 0.8, "noise": 0.4, "grime": 0.6, "silt": 0.7, "bevel": 0.0})
    glass = combino._glass("cameralens", (0.14, 0.1, 0.2), 0.3)
    top, r = p.get("high", 1.45), random.Random(f"{p['pos']} statief")
    e = builders.empty_at("statief", (0, 0, 0), 0)
    e.parent = root
    if p.get("down"):
        e.rotation_euler, e.location = (math.radians(-80), math.radians(r.uniform(-20, 20)), 0), (0, 0, 0.16)
    for k in range(3):
        a = math.radians(90 + 120 * k + r.uniform(-6, 6))
        spread = 0.5 if not p.get("down") else 0.14
        foot = (math.cos(a) * spread, 0.01, math.sin(a) * spread)
        hip = (math.cos(a) * 0.05, top - 0.16, math.sin(a) * 0.05)
        mid = tuple(hip[i] + (foot[i] - hip[i]) * 0.5 for i in range(3))
        manor.tube([hip, mid], 0.015, black, 10, "been").parent = e
        manor.tube([mid, foot], 0.011, grey, 10, "been").parent = e
        kit.lathe(e, "klem", [(0.0, -0.02), (0.019, -0.018), (0.019, 0.018), (0.0, 0.02)], black, mid, 12)
        kit.lathe(e, "dop", [(0.0, 0.0), (0.016, 0.004), (0.015, 0.03), (0.0, 0.034)], black, (foot[0], 0.0, foot[2]), 12)
    manor.tube([(0, top - 0.42, 0), (0, top, 0)], 0.013, grey, 10, "middenzuil").parent = e
    kit.lathe(e, "kop", [(0.0, -0.17), (0.045, -0.17), (0.05, -0.14), (0.03, -0.1), (0.028, -0.05), (0.04, -0.03), (0.042, 0.0), (0.0, 0.0)], black, (0, top, 0), 24)
    manor.tube([(0.02, top - 0.05, -0.03), (0.06, top - 0.12, -0.3)], 0.009, black, 8, "pan").parent = e
    c = builders.empty_at("toestel", (0, 0, 0), 0)
    c.parent, c.location = e, builders.g2b((0, top, 0))
    c.rotation_euler[0] = math.radians(p.get("nod", 4))
    camera(c, p.get("flash", True), black, chrome, glass)


def trapje(root, p, w, h, d):
    """A photographer's steps: aluminium, three treads and a platform."""
    alu = builders.material({"color": [0.42, 0.43, 0.43], "rough": 0.34, "metal": 1.0, "noise": 0.5, "grime": 0.8, "silt": 0.7, "bevel": 0.0})
    black = builders.material(BLACK)
    e = builders.empty_at("trapje", (0, 0, 0), 0)
    e.parent = root
    if p.get("down"):
        e.rotation_euler, e.location = (math.radians(88), 0, 0), (0, 0, 0.24)
    H, W2 = 0.92, 0.24
    for s in (-1, 1):
        for a, b in (((s * W2, 0.0, 0.34), (s * (W2 - 0.03), H, 0.04)), ((s * W2, 0.0, -0.36), (s * (W2 - 0.03), H, -0.04))):
            v = Vector(b) - Vector(a)
            q = kit.soft(e, "stijl", (0, 0, 0), (0.026, v.length, 0.055), alu, 0.006, 2)
            q.location = builders.g2b(tuple((x + y) / 2 for x, y in zip(a, b)))
            q.rotation_euler = Vector(builders.g2b(tuple(v))).to_track_quat("Z", "X").to_euler()
            kit.soft(e, "voetje", (a[0], 0.018, a[2]), (0.036, 0.04, 0.07), black, 0.008, 2)
    for k in range(3):
        t = (k + 1) / 4
        kit.soft(e, "tree", (0, H * t, 0.34 - 0.3 * t), (2 * W2 - 0.03, 0.024, 0.09), alu, 0.005, 2)
        kit.soft(e, "ribbel", (0, H * t + 0.013, 0.34 - 0.3 * t), (2 * W2 - 0.08, 0.004, 0.07), black, 0.001, 1)
    kit.soft(e, "bordes", (0, H + 0.01, 0.0), (2 * W2 + 0.02, 0.03, 0.26), alu, 0.008, 2)
    for s in (-1, 1):
        manor.tube([(s * (W2 - 0.03), 0.42, 0.2), (s * (W2 - 0.03), 0.42, -0.21)], 0.006, black, 6, "stang").parent = e


# ── The bookshop's stock ─────────────────────────────────────────────────────────
CLOTH = [[0.16, 0.014, 0.012], [0.014, 0.045, 0.1], [0.022, 0.08, 0.04], [0.2, 0.1, 0.02], [0.03, 0.03, 0.032], [0.14, 0.11, 0.065], [0.08, 0.02, 0.05]]


def boeken(root, p, w, h, d):
    """Books on the water, swollen: shut, face down like a roof, or open on their backs with the pages fanned."""
    r = random.Random(p.get("seed", 1))
    page = builders.material({"manor": "letter", "value": 0.5})
    block = builders.material({"color": [0.13, 0.108, 0.072], "color2": [0.07, 0.056, 0.036], "rough": 0.75, "noise": 0.9, "noise_scale": 160.0, "bevel": 0.0})
    for _ in range(p.get("count", 30)):
        x, z = r.gauss(0, 0.24) * w, r.gauss(0, 0.24) * d
        cloth = builders.material({"color": r.choice(CLOTH), "rough": 0.5, "noise": 0.8, "noise_scale": 30.0, "grime": 0.8, "bevel": 0.0})
        bw, bl, t = r.uniform(0.11, 0.17), r.uniform(0.18, 0.25), r.uniform(0.016, 0.042)
        e = builders.empty_at("boek", (0, 0, 0), 0)
        e.parent, e.location = root, builders.g2b((x, r.uniform(-0.012, 0.004), z))
        e.rotation_euler = (math.radians(r.uniform(-5, 5)), math.radians(r.uniform(-5, 5)), r.uniform(0, 6.28))
        kind = r.random()
        if kind < 0.42:                                      # shut
            kit.soft(e, "blok", (0.003, t / 2 + 0.002, 0), (bw - 0.008, t, bl - 0.012), block, 0.002, 1)
            for y in (0.0, t + 0.003):
                kit.soft(e, "plat", (0, y, 0), (bw, 0.004, bl), cloth, 0.0015, 1)
            kit.soft(e, "rug", (-bw / 2, t / 2, 0), (0.005, t + 0.006, bl), cloth, 0.002, 1)
            continue
        roof = kind > 0.78                                   # face down, its back up; or lying open
        n, fan = 9, (1 if roof else r.randint(3, 5))
        for q in range(fan):
            V, UV = [], []
            lift = t * (0.9 - 0.75 * q / max(1, fan)) if not roof else 0.0
            for s in (-1, 1):
                for i in range(n + 1):
                    k = i / n
                    bow = math.sin(k * math.pi) * (0.02 + lift * 0.9) * (1 if q or roof else 1.25)
                    y = (t * 1.6 * (1 - k) + 0.004 if roof else 0.006 + lift * (1 - k ** 3) + bow * 0.8)
                    for zz in (-0.5, 0.5):
                        V.append((s * k * bw * (0.97 - 0.02 * q), y + r.uniform(-0.0015, 0.0015), zz * bl * 0.97))
                        UV.append((zz + 0.5, k if s > 0 else 1 - k))
            F = [(o + 2 * i, o + 2 * i + 1, o + 2 * i + 3, o + 2 * i + 2) for o in (0, 2 * (n + 1)) for i in range(n)]
            ob = kit.mesh("bladen", V, F, cloth if roof else page, e, smooth=True)
            uv = ob.data.uv_layers.active or ob.data.uv_layers.new()
            for l, u in zip(ob.data.loops, uv.data):
                u.uv = UV[l.vertex_index]
        if not roof:
            kit.soft(e, "plat", (0, 0.001, 0), (2 * bw + 0.012, 0.004, bl + 0.006), cloth, 0.0015, 1)


kit.PROPS.update({"boeken": boeken, "loper": loper, "koord": koord, "schijnwerper": schijnwerper, "statief": statief, "trapje": trapje})
