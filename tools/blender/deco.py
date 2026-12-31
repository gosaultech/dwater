# damned_waters/tools/blender/deco.py
# Purpose: the lobby of Theater de Zilvermaan ("style": "deco" in a RoomSpec): walls of rosewood under lacquer between
# bronze pilasters, a frieze of gilded scales, a ceiling that climbs in rings to a moon of milk glass, a terrazzo floor
# with the moon's rays laid in it in brass, and standing water on that. And what a premiere puts in such a room: the
# ticket booth, a bar with its tower of glasses, the cloakroom, padded doors with a round window each.
#   the room's "deco": {"moon": [x, z], "water": m, "lamp": power}
#   {"type": "kassahuisje"} {"type": "bar"} {"type": "garderobe"} {"type": "zaaldeur", "text": "ZAAL 1", "film": 0..1}
#   {"type": "wandlamp"} {"type": "ezel", "art": "zm_affiche0"} {"type": "deurlijst"}: round the street door
#
# ELI5: the inside of a music box, with the lid shut and the lamp still on.
import math
import random

import bpy

import builders
import combino
import kit
import manor
import manor_mats
import manor_props
import paleis
import premiere
import street
from manor_mats import ART
from paleis import art, bulbs, crescent, hung

GLOW = (1.0, 0.62, 0.3)


# ── What it's made of ────────────────────────────────────────────────────────────
def terrazzo(n, out, k):
    """The inlaid floor: a picture of it (tools/art/zilvermaan.py), polished every morning since 1921, brass strips worn
    bright; and since last night, silt."""
    v = n.uv()                                            # (0..1 over the whole floor)
    col, brass = n.image(art("zm_vloer"), v, ext="EXTEND"), n.grey(n.image(art("zm_messing"), v, False, ext="EXTEND"))
    g = n.node("ShaderNodeGamma")
    n.put(col, g.inputs[0])
    g.inputs[1].default_value = 1.12
    col = n.mix(g.outputs[0], (0.8, 0.77, 0.72), 1.0, "MULTIPLY")
    dirt = n.mul(n.ss(n.noise(0.9, 9.0, rough=0.64), 0.44, 0.66), 0.7)
    col = n.mix(n.mix(col, (0.5, 0.33, 0.12), brass), (0.05, 0.042, 0.03), dirt)
    crack = n.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    crack.inputs["Scale"].default_value = 0.42
    m = n.node("ShaderNodeVectorMath", operation="ADD")
    n.nt.links.new(n.P, m.inputs[0])
    w = n.node("ShaderNodeCombineXYZ")
    n.put(n.mul(n.noise(1.4, 6.0), 0.5), w.inputs[0])
    n.nt.links.new(w.outputs[0], m.inputs[1])
    n.nt.links.new(m.outputs[0], crack.inputs["Vector"])
    line = n.mul(n.ss(crack.outputs["Distance"], 0.004, 0.0015), n.ss(n.noise(0.5, 3.0), 0.5, 0.6))
    col = n.mix(col, (0.01, 0.01, 0.01), line)
    return n.shader(out, col, n.add(n.sub(0.2, n.mul(brass, 0.04)), n.mul(dirt, 0.42)), n.bump(n.sub(n.noise(40.0, 3.0), n.mul(line, 3.0)), 0.12, 0.002), n.mul(n.mul(brass, 0.95), n.sub(1.0, dirt)))


def melkglas(n, out, k):
    """Milk glass with a lamp somewhere behind it: brightest over the lamp, veined."""
    e = n.node("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*k.get("color", GLOW), 1)
    lw = n.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    vein = n.add(0.62, n.mul(n.ss(n.noise(1.7, 7.0, rough=0.6), 0.3, 0.7), 0.5))
    n.put(n.mul(n.mul(vein, n.sub(1.0, n.mul(lw.outputs["Facing"], 0.55))), k.get("strength", 2.0)), e.inputs["Strength"])
    gl, m = n.node("ShaderNodeBsdfGlossy"), n.node("ShaderNodeMixShader")
    gl.inputs["Roughness"].default_value = 0.08
    m.inputs[0].default_value = 0.06
    n.nt.links.new(e.outputs[0], m.inputs[1])
    n.nt.links.new(gl.outputs[0], m.inputs[2])
    n.nt.links.new(m.outputs[0], out.inputs["Surface"])
    return e


def capitonne(n, out, k):
    """Oxblood leather, buttoned; dark and swollen to where the water came."""
    grain = n.noise(320.0, 3.0)
    col = n.mix((0.05, 0.007, 0.006), (0.16, 0.02, 0.017), n.ss(n.noise(3.0, 6.0), 0.3, 0.7))
    wet = n.flooded(builders.FLOOD, 0.05, 0.015) if builders.FLOOD > 0 else 0.0
    if builders.FLOOD > 0:
        col = n.mix(col, (0.32, 0.29, 0.25), wet, "MULTIPLY")
    return n.shader(out, col, n.add(0.34, n.mul(n.noise(7.0, 5.0), 0.16)), n.bump(grain, 0.2, 0.0015), **{"Coat Weight": 0.25, "Coat Roughness": 0.2})


def sterrenhemel(n, out, k):
    """The ceiling's night: midnight blue, distempered by hand, and stars in silver leaf, thicker toward one side."""
    col = n.mix((0.004, 0.016, 0.055), (0.01, 0.038, 0.1), n.ss(n.noise(0.7, 6.0), 0.3, 0.7))
    v = n.node("ShaderNodeTexVoronoi", feature="F1")
    v.inputs["Scale"].default_value = 1.9
    n.nt.links.new(n.P, v.inputs["Vector"])
    big = n.mul(n.math("POWER", n.grey(v.outputs["Color"]), 2.0), 0.13)
    star = n.mul(n.ss(n.sub(v.outputs["Distance"], big), 0.014, 0.0), n.ss(n.noise(0.35, 3.0), 0.36, 0.55))
    dirt = n.mul(n.ss(n.noise(1.6, 8.0, rough=0.65), 0.5, 0.7), 0.6)
    col = n.mix(n.mix(col, (0.66, 0.7, 0.74), star), (0.02, 0.018, 0.014), dirt)
    return n.shader(out, col, n.sub(0.6, n.mul(star, 0.4)), n.bump(n.noise(9.0, 5.0), 0.1, 0.004), n.mul(star, 0.9))


for q in (terrazzo, melkglas, capitonne, sterrenhemel):
    manor_mats.RECIPES[q.__name__] = q
manor_mats.WEAR["terrazzo"] = manor_mats.WEAR["melkglas"] = manor_mats.WEAR["sterrenhemel"] = {"bevel": 0.0, "grime": 0.0, "silt": 0.0}
manor_mats.WEAR["capitonne"] = {"bevel": 0.0, "grime": 0.6, "silt": 0.6}


def kristal():
    """Thin blown glass: clear in the middle, bright at its rim, the same from inside as from outside (a pane's fresnel turns
    a cup's far wall into a black mirror)."""
    m = bpy.data.materials.get("deco_coupeglas")
    if m:
        return m
    m = bpy.data.materials.new("deco_coupeglas")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    out, clear, shine, edge, rim, mix = (new(f"ShaderNode{k}") for k in ("OutputMaterial", "BsdfTransparent", "BsdfGlossy", "LayerWeight", "Math", "MixShader"))
    clear.inputs["Color"].default_value, shine.inputs["Roughness"].default_value, edge.inputs["Blend"].default_value = (0.93, 0.95, 0.94, 1), 0.05, 0.5
    rim.operation, rim.inputs[1].default_value, rim.inputs[2].default_value = "MULTIPLY_ADD", 0.85, 0.09
    cube = new("ShaderNodeMath")
    cube.operation, cube.inputs[1].default_value = "POWER", 1.8
    link(edge.outputs["Facing"], cube.inputs[0])
    link(cube.outputs[0], rim.inputs[0])
    for a, b in ((rim, 0), (clear, 1), (shine, 2)):
        link(a.outputs[0], mix.inputs[b])
    link(mix.outputs[0], out.inputs["Surface"])
    return m


def stuff():
    m = builders.material
    return {
        "wood": m({"manor": "wood", "ph": "rosewood_veneer1", "tint": [0.62, 0.42, 0.33], "gloss": 0.95, "scale": 0.9, "rot": 1.5708, "bevel": 0.002}),
        "bronze": m({"color": [0.3, 0.18, 0.065], "color2": [0.18, 0.115, 0.05], "rough": 0.3, "metal": 0.95, "noise": 0.7, "noise_scale": 8.0, "grime": 0.6, "silt": 0.6, "bevel": 0.0}),
        "gilt": m({"color": [0.66, 0.43, 0.15], "rough": 0.24, "metal": 1.0, "noise": 0.5, "grime": 0.4, "silt": 0.5, "bevel": 0.0}),
        "black": m({"color": [0.009, 0.0095, 0.011], "color2": [0.016, 0.017, 0.019], "rough": 0.1, "noise": 0.5, "grime": 0.4, "silt": 0.7, "bevel": 0.0}),
        "marble": m({"manor": "marble", "color": [0.018, 0.019, 0.02], "vein": [0.42, 0.33, 0.2], "veins": 0.6}),
        "scales": m({"manor": "faience", "scale": 0.72, "tint": [1.5, 1.2, 0.7]}), "plaster": m({"color": [0.2, 0.155, 0.095], "color2": [0.15, 0.115, 0.07], "rough": 0.62, "noise": 0.5, "grime": 0.6, "streaks": 0.4, "bevel": 0.0}),
        "night": m({"manor": "sterrenhemel"}),
        "strip": m({"manor": "melkglas", "color": [1.0, 0.58, 0.25], "strength": 2.6}), "milk": m({"manor": "melkglas", "color": [1.0, 0.72, 0.44], "strength": 1.7}), "moon": m({"manor": "melkglas", "color": [0.8, 0.88, 1.0], "strength": 3.0}),
        "leather": m({"manor": "capitonne"}), "glass": combino._glass("deco_glas", (0.88, 0.92, 0.9), 0.06), "crystal": kristal(), "silver": m({"color": [0.62, 0.65, 0.68], "rough": 0.16, "metal": 1.0, "noise": 0.3, "bevel": 0.0}),
    }


# ── The room ─────────────────────────────────────────────────────────────────────
def shell(spec):
    c, m = spec.get("deco", {}), stuff()
    h, t, shared = spec["height"], builders.WALL_T, spec.get("_shared", set())
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    rail, top = 3.0, min(4.1, h - 1.3)
    for side, wall in builders.wall_segments(spec).items():
        at, length = manor.wall_at(spec, side)
        if (spec.get("walls") or {}).get(side, {}).get("facade"):                             # (its street front stands there: paleis.py)
            front_inside(at, length, h, rail, top, wall, m, x0)
            continue
        tw = t / 2 if side in shared else t
        cursor, holes = -t, []
        for op in sorted(wall["openings"], key=lambda o: o["center"]):
            a, b, lo, hi = builders._opening_span(op)
            manor.slab(at, cursor, a, 0, h, -tw, 0, m["plaster"], "muur")
            manor.slab(at, a, b, hi, h, -tw, 0, m["plaster"], "latei")
            cursor = b
            holes.append((a, b, hi))
        manor.slab(at, cursor, length + t, 0, h, -tw, 0, m["plaster"], "muur")
        dress(at, length, holes, rail, top, m)
    ceiling(spec, c, m, x0, x1, z0, z1, h, top)
    floor(spec, c, m, x0, x1, z0, z1)


def dress(at, length, holes, rail, top, m, bay=2.3):
    """Lacquered veneer in tall panels, a brass line inlaid in each; bronze pilasters; the scales over them."""
    n = max(2, round(length / bay))
    x = [length * i / n for i in range(n + 1)]
    clear = lambda a, b: not any(p < b and q > a for p, q, _ in holes)
    for a, b in manor.spans(length, [(p, q) for p, q, _ in holes], 0.16):
        manor.slab(at, a, b, 0.32, rail, 0, 0.02, m["wood"], "lambris")
        manor.run(at, a, b, 0.0, [(0.0, 0.0), (0.05, 0.0), (0.05, 0.27), (0.035, 0.3), (0.035, 0.32), (0.0, 0.33)], m["marble"], "plint")
        manor.run(at, a, b, 0.335, [(0.0, -0.008), (0.03, -0.008), (0.03, 0.008), (0.0, 0.008)], m["gilt"], "bies")
    for i in range(n):
        a, b = x[i] + 0.2, x[i + 1] - 0.2
        if not clear(a, b):
            continue
        f = lambda u, v, w: at(u, v, w + 0.02)
        for g, q in ((0.1, 0.012), (0.2, 0.008)):          # two brass lines, one in the other, stepped at the corners
            manor.rings(f, a + g, b - g, 0.5 + g, rail - 0.1 - g, [(0.0, 0.0), (0.0, 0.004), (q, 0.004), (q, 0.0)], m["gilt"], "biesje", cap=False)
        k = (a + b) / 2
        for j in range(5):                                 # a fan of brass at the foot of each
            q = math.radians(30 + 30 * j)
            manor.fab("waaier", [f(k + math.cos(q) * R + s * 0.004 * math.sin(q), 0.72 + math.sin(q) * R - s * 0.004 * math.cos(q), 0.003) for R, s in ((0.08, -1), (0.42, -1), (0.42, 1), (0.08, 1))], [(0, 1, 2, 3)], m["gilt"])
    for i, u in enumerate(x):
        a, b = max(0.0, u - 0.13), min(length, u + 0.13)
        if not clear(a - 0.02, b + 0.02):
            continue
        manor.slab(at, a, b, 0.0, 0.42, 0, 0.13, m["marble"], "basement")
        manor.slab(at, a + 0.02, b - 0.02, 0.42, rail + 0.02, 0, 0.09, m["bronze"], "pilaster")
        for j in range(5):
            c = a + 0.045 + (b - a - 0.09) * j / 4
            manor.post(at, c, 0.5, rail - 0.12, [(0.088, -0.014), (0.104, -0.007), (0.108, 0.0), (0.104, 0.007), (0.088, 0.014)], m["gilt"], "cannelure")
        manor.run(at, a - 0.03, b + 0.03, rail - 0.1, [(0.0, 0.0), (0.12, 0.0), (0.14, 0.03), (0.14, 0.07), (0.17, 0.1), (0.17, 0.14), (0.0, 0.14)], m["gilt"], "kapiteel")
    over = max([q for _, _, q in holes] + [0])
    manor.run(at, 0, length, rail, [(0.0, 0.0), (0.05, 0.0), (0.08, 0.03), (0.08, 0.07), (0.03, 0.09), (0.0, 0.09)], m["bronze"], "lijst") if over < rail else None
    manor.fab("fries", [at(0, rail + 0.09, 0.015), at(length, rail + 0.09, 0.015), at(length, top, 0.015), at(0, top, 0.015)], [(0, 1, 2, 3)], m["scales"])


def front_inside(at, length, h, rail, top, wall, m, x0):
    """The street side: the brass doors are the front's own (paleis.doors); here, what holds the wall up over them."""
    manor.slab(at, -0.1, length + 0.1, 3.0, h, -0.12, 0.0, m["plaster"], "boven")
    manor.fab("fries", [at(0, rail + 0.09, 0.015), at(length, rail + 0.09, 0.015), at(length, top, 0.015), at(0, top, 0.015)], [(0, 1, 2, 3)], m["scales"])
    manor.run(at, 0, length, rail, [(0.0, 0.0), (0.05, 0.0), (0.08, 0.03), (0.08, 0.07), (0.03, 0.09), (0.0, 0.09)], m["bronze"], "lijst")
    for a, b in ((-0.1, 3.2), (length - 3.2, length + 0.1)):       # behind the towers there is a wall
        manor.slab(at, a, b, 0.0, 3.0, -0.12, 0.0, m["plaster"], "dam")
        manor.slab(at, max(0, a), min(length, b), 0.32, rail, 0, 0.02, m["wood"], "lambris")
        manor.run(at, max(0, a), min(length, b), 0.0, [(0.0, 0.0), (0.05, 0.0), (0.05, 0.27), (0.035, 0.3), (0.035, 0.32), (0.0, 0.33)], m["marble"], "plint")


def ceiling(spec, c, m, x0, x1, z0, z1, h, top):
    """Coves climbing the walls with light hidden in them, then a flat night sky with a round hole in it, and rings
    climbing up into that to the moon."""
    cx, cz = c.get("moon", [(x0 + x1) / 2, (z0 + z1) / 2])
    y, inset = top, 0.0
    for k in range(3):                                     # the coves: each a shelf with a strip of light lying on it
        for side in ("north", "south", "west", "east"):
            at, L = manor.wall_at(spec, side)
            manor.run(at, inset, L - inset, y, [(inset - 0.02, 0.0), (inset + 0.3, 0.0), (inset + 0.34, 0.02), (inset + 0.34, 0.09), (inset + 0.3, 0.1), (inset + 0.3, 0.06), (inset + 0.06, 0.05), (inset + 0.02, 0.12), (inset + 0.02, 0.36), (inset - 0.02, 0.36)], m["plaster"], "koof")
            manor.run(at, inset + 0.1, L - inset - 0.1, y + 0.075, [(inset + 0.12, 0.0), (inset + 0.17, 0.0), (inset + 0.17, 0.03), (inset + 0.12, 0.03)], m["strip"], "lichtlijn")
            manor.run(at, inset + 0.32, L - inset - 0.32, y + 0.045, [(inset + 0.335, -0.02), (inset + 0.35, -0.02), (inset + 0.35, 0.02), (inset + 0.335, 0.02)], m["gilt"], "bies")
        y, inset = y + 0.34, inset + 0.36
    flat, R = y, c.get("rings", 3.6)
    a0, a1, b0, b1 = x0 + inset - 0.05, x1 - inset + 0.05, z0 + inset - 0.05, z1 - inset + 0.05
    n = 96                                                 # the flat part, out from the hole to the four walls
    V, F = [], []
    for i in range(n):
        q = 2 * math.pi * i / n
        dx, dz = math.cos(q), math.sin(q)
        reach = min((a1 - cx) / dx if dx > 1e-6 else (a0 - cx) / dx if dx < -1e-6 else 1e9, (b1 - cz) / dz if dz > 1e-6 else (b0 - cz) / dz if dz < -1e-6 else 1e9)
        V += [(cx + dx * R, flat, cz + dz * R), (cx + dx * reach, flat, cz + dz * reach)]
    corners = [(a1, b1), (a0, b1), (a0, b0), (a1, b0)]
    for i in range(n):
        j = (i + 1) % n
        F.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    for u, w in corners:                                   # (the bits the fan cuts off each corner)
        q = math.atan2(w - cz, u - cx) % (2 * math.pi)
        i = int(q / (2 * math.pi) * n)
        V.append((u, flat, w))
        F.append((2 * i + 1, 2 * ((i + 1) % n) + 1, len(V) - 1))
    kit.mesh("nachthemel", V, F, m["night"], None)
    ceil = [(R, -0.02), (R, 0.0)]
    r = R
    yy = 0.0
    while r > 1.7:                                         # rings, each a step up and in, light on every shelf
        ceil += [(r + 0.05, yy), (r + 0.05, yy + 0.2), (r - 0.34, yy + 0.2)]
        kit.lathe(None, "ringlicht", [(r + 0.02, 0.0), (r + 0.045, 0.0), (r + 0.045, 0.03), (r + 0.02, 0.03), (r + 0.02, 0.0)], m["strip"], (cx, flat + yy + 0.1, cz), 72, caps=False)
        kit.lathe(None, "ringbies", [(r - 0.345, -0.012), (r - 0.325, -0.012), (r - 0.325, 0.012), (r - 0.345, 0.012), (r - 0.345, -0.012)], m["gilt"], (cx, flat + yy + 0.2, cz), 72, caps=False)
        r, yy = r - 0.36, yy + 0.2
    ceil += [(r, yy), (r, yy + 0.35), (0.0, yy + 0.35)]
    kit.lathe(None, "ringen", ceil, m["plaster"], (cx, flat, cz), 96, caps=False)
    # (it ends at r = 0: closed at the top, open below)
    # the moon: a dish of milk glass on three rods, a crescent of silver laid over it
    my = flat + yy - 0.55
    kit.lathe(None, "maanlamp", [(0.0, -0.3), (0.5, -0.26), (0.95, -0.13), (1.18, 0.0), (1.2, 0.05), (1.1, 0.07), (0.0, 0.05)], m["moon"], (cx, my, cz), 72)
    kit.lathe(None, "maanrand", [(1.17, -0.03), (1.25, -0.03), (1.28, 0.03), (1.25, 0.09), (1.17, 0.09), (1.17, -0.03)], m["silver"], (cx, my, cz), 72, caps=False)
    for i in range(3):
        q = 2 * math.pi * i / 3 + 0.4
        manor.tube([(cx + math.cos(q) * 1.2, my + 0.05, cz + math.sin(q) * 1.2), (cx + math.cos(q) * 0.5, flat + yy + 0.34, cz + math.sin(q) * 0.5)], 0.014, m["silver"], 8, "stang")
    e = builders.empty_at("maansikkel", (cx, my - 0.31, cz), 0.0)
    e.rotation_euler = (math.radians(90), 0, 0)
    crescent(e, (0.0, 0.0, 0.0), 0.86, m["silver"], 0.03)
    drops = []                                             # and a fringe of small lamps round it
    for i in range(48):
        q = 2 * math.pi * i / 48
        drops.append((cx + math.cos(q) * 1.27, my - 0.05, cz + math.sin(q) * 1.27))
    bulbs(None, drops, builders.emissive("maanpeer", (1.0, 0.72, 0.42), 14.0), 0.02).visible_shadow = False


def floor(spec, c, m, x0, x1, z0, z1):
    ob = manor.sunk("terrazzo", (x0 - 0.15, z0 - 0.15), (x1 + 0.15, z1 + 0.15), 0.0, 0.012, builders.material({"manor": "terrazzo"}))
    uv = ob.data.uv_layers.active or ob.data.uv_layers.new()
    for l, q in zip(ob.data.loops, uv.data):               # (the picture is the room's own plan)
        v = ob.matrix_world @ ob.data.vertices[l.vertex_index].co
        q.uv = ((v.x - x0) / (x1 - x0), 1.0 - (-v.y - z0) / (z1 - z0))
    if c.get("water") is not None:
        builders.box_aabb("film", (x0, -0.02, z0), (x1, c["water"], z1), builders.material(c.get("film", {"manor": "film", "tint": [0.4, 0.39, 0.32], "ripple": 0.05, "rough": 0.02, "mud": 0.05}))).pass_index = manor.WET_INDEX


# ── What stands in it ────────────────────────────────────────────────────────────
def coupe(profile_only=False):
    p = [(0.0, 0.0), (0.032, 0.0), (0.033, 0.003), (0.006, 0.008), (0.0035, 0.02), (0.0035, 0.075), (0.012, 0.083), (0.036, 0.094), (0.047, 0.108), (0.049, 0.122), (0.0475, 0.122), (0.045, 0.109), (0.034, 0.097), (0.0, 0.088)]
    return p


def bar(root, p, w, h, d):
    """The bar they opened for the premiere: lacquer with bronze reeds, a black marble top, bottles lit from under on
    glass shelves behind; and on it, not a glass of it out of place, the tower. It faces local +z."""
    r, m = random.Random("%s bar" % p["pos"]), stuff()
    top = 1.12
    at = lambda u, v, q: (u, v, q)
    kit.soft(root, "onderbar", (0, (top - 0.05) / 2, 0.0), (w - 0.1, top - 0.05, d - 0.12), m["wood"], 0.02, 3)
    face = lambda u, v, q: (u, v, d / 2 - 0.06 + q)
    n = int(w / 0.075)
    for i in range(n):
        u = -w / 2 + 0.1 + (w - 0.2) * (i + 0.5) / n
        manor.post(face, u, 0.2, top - 0.16, [(0.0, -0.028), (0.018, -0.02), (0.026, 0.0), (0.018, 0.02), (0.0, 0.028)], m["wood"] if i % 6 else m["gilt"], "riet", root)
    manor.run(face, -w / 2 + 0.02, w / 2 - 0.02, 0.0, [(0.0, 0.0), (0.05, 0.0), (0.05, 0.16), (0.03, 0.19), (0.0, 0.2)], m["marble"], "voet", root)
    manor.run(face, -w / 2 + 0.02, w / 2 - 0.02, top - 0.16, [(0.0, 0.0), (0.04, 0.0), (0.05, 0.03), (0.05, 0.08), (0.03, 0.11), (0.0, 0.11)], m["bronze"], "kraal", root)
    manor.tube([(-w / 2 + 0.2, 0.2, d / 2 + 0.12), (w / 2 - 0.2, 0.2, d / 2 + 0.12)], 0.022, m["gilt"], 12, "voetstang").parent = root
    for i in range(4):
        u = -w / 2 + 0.3 + (w - 0.6) * i / 3
        manor.tube([(u, 0.2, d / 2 + 0.12), (u, 0.2, d / 2 - 0.05)], 0.014, m["gilt"], 8, "steun").parent = root
    kit.soft(root, "blad", (0, top - 0.025, 0.04), (w + 0.06, 0.05, d + 0.1), m["marble"], 0.018, 4)
    # the tower
    cx, cz, R, H = p.get("tower_at", 0.0), 0.06, 0.05, 0.118
    prof, levels = coupe(), p.get("levels", 6)
    bpy.context.scene.cycles.transparent_max_bounces = 40      # (you look through a dozen glasses at once: any fewer and the tower is black)
    fizz = builders.material({"color": [0.5, 0.3, 0.085], "rough": 0.1, "noise": 0.2, "bevel": 0.0, "grime": 0.0})
    for k in range(levels):
        q = levels - k
        for i in range(q):
            for j in range(q):
                x, z = cx + (i - (q - 1) / 2) * 0.0985, cz + (j - (q - 1) / 2) * 0.0985
                y = top + k * H
                kit.lathe(root, "coupe", prof, m["crystal"], (x, y, z), 20)
                kit.lathe(root, "champagne", [(0.0, 0.0895), (0.0335, 0.0985), (0.0445, 0.1095), (0.0, 0.1098)], fizz, (x, y, z), 18)
    for _ in range(9):                                       # the ones people had in their hands
        x, z = r.choice((-1, 1)) * r.uniform(0.42, w / 2 - 0.15), r.uniform(-0.12, 0.24)
        kit.lathe(root, "coupe", prof, m["crystal"], (x, top, z), 20)
    bucket = [(0.0, 0.0), (0.075, 0.0), (0.085, 0.02), (0.105, 0.2), (0.118, 0.21), (0.112, 0.216), (0.1, 0.2), (0.0, 0.03)]
    for x in (cx - 0.62, cx + 0.72):
        kit.lathe(root, "koeler", bucket, m["silver"], (x, top, -0.08), 36)
        fles(root, (x + 0.02, top + 0.06, -0.08), 12, (0.012, 0.03, 0.012), m["gilt"])
    # the back bar
    zb = -d / 2 - 1.0
    back = lambda u, v, q: (u, v, zb + q)
    manor.slab(back, -w / 2, w / 2, 0.0, 0.95, 0.0, 0.42, m["wood"], "kast", root)
    kit.soft(root, "kastblad", (0, 0.97, zb + 0.22), (w + 0.03, 0.04, 0.46), m["marble"], 0.012, 3)
    for i in range(6):
        a = -w / 2 + w * i / 6
        manor.rings(lambda u, v, q: back(u, v, q + 0.42), a + 0.03, a + w / 6 - 0.03, 0.26, 0.9, [(0.0, 0.0), (0.0, 0.012), (0.012, 0.016), (0.05, 0.004), (0.056, 0.004)], m["wood"], "deurtje", root)
        kit.lathe(root, "knopje", [(0.0, 0.0), (0.014, 0.004), (0.016, 0.016), (0.0, 0.024)], m["gilt"], (a + w / 12, 0.6, zb + 0.43), 12)
    kit.mesh("spiegel", [back(-w / 2, 1.0, 0.02), back(w / 2, 1.0, 0.02), back(w / 2, 2.75, 0.02), back(-w / 2, 2.75, 0.02)], [(0, 1, 2, 3)], builders.material({"color": [0.5, 0.47, 0.42], "rough": 0.05, "metal": 1.0, "bevel": 0.0}), root)
    manor.rings(back, -w / 2 - 0.08, w / 2 + 0.08, 0.96, 2.84, [(0.0, 0.0), (0.0, 0.05), (0.02, 0.07), (0.06, 0.07), (0.08, 0.03)], m["gilt"], "spiegellijst", root, cap=False)
    cols = [(0.05, 0.2, 0.06), (0.62, 0.27, 0.04), (0.8, 0.8, 0.74), (0.42, 0.04, 0.03), (0.05, 0.1, 0.26), (0.72, 0.5, 0.1), (0.04, 0.09, 0.05)]
    for v in (1.3, 1.78, 2.26):
        manor.slab(back, -w / 2 + 0.06, w / 2 - 0.06, v - 0.014, v, 0.03, 0.26, m["glass"], "glasplank", root)
        manor.slab(back, -w / 2 + 0.06, w / 2 - 0.06, v - 0.03, v - 0.016, 0.03, 0.05, m["strip"], "planklicht", root)
        u = -w / 2 + 0.14
        while u < w / 2 - 0.12:
            if r.random() > 0.12:
                fles(root, back(u, v, 0.15 + r.uniform(-0.03, 0.03)), 0, r.choice(cols), m["gilt"], r)
            u += r.uniform(0.09, 0.14)
    street.area_light(root, (0, 1.75, zb + 0.3), w - 0.3, 1.1, p.get("power", 60.0), GLOW, "barlicht")


def fles(root, at, lean, col, cap, r=None):
    """A bottle with a label and a foil top."""
    k, w = (r.uniform(0.25, 0.32), r.uniform(0.034, 0.045)) if r else (0.31, 0.044)
    e = builders.empty_at("fles", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b(at), (math.radians(lean), 0, 0)
    kit.lathe(e, "fles", [(0.0, 0.0), (w, 0.0), (w, k * 0.55), (w * 0.8, k * 0.66), (w * 0.36, k * 0.78), (w * 0.33, k * 0.96), (0.0, k * 0.96)], combino._glass("fles_%d_%d_%d" % tuple(int(99 * v) for v in col), col, 0.12), (0, 0, 0), 20)
    kit.lathe(e, "capsule", [(w * 0.37, k * 0.8), (w * 0.4, k * 0.8), (w * 0.4, k * 0.99), (0.0, k)], cap, (0, 0, 0), 16)
    kit.lathe(e, "etiket", [(w * 1.012, k * 0.16), (w * 1.012, k * 0.44)], builders.material({"color": [0.34, 0.31, 0.24], "rough": 0.7, "noise": 0.4, "bevel": 0.0}), (0, 0, 0), 20)


def kassahuisje(root, p, w, h, d):
    """The ticket booth, an island: eight sides of lacquer and bronze to the counter, curved glass over it with a round
    hole to talk through, a lit crown with KASSA on it; the stool pushed back, the till open, tickets off their roll."""
    m, r = stuff(), random.Random("kassa")
    R, n = w / 2, 8
    P = lambda R, i: (R * math.cos(math.pi / n + 2 * math.pi * i / n), R * math.sin(math.pi / n + 2 * math.pi * i / n))
    for i in range(n):
        (ax, az), (bx, bz) = P(R, i), P(R, i + 1)
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = uz, -ux
        if nx * ax + nz * az < 0:
            nx, nz = -nx, -nz
        at = lambda u, v, q, ax=ax, az=az, ux=ux, uz=uz, nx=nx, nz=nz: (ax + ux * u + nx * q, v, az + uz * u + nz * q)
        manor.slab(at, 0, L, 0.0, 1.02, -0.05, 0.0, m["wood"], "paneel", root)
        manor.rings(at, 0.09, L - 0.09, 0.3, 0.93, [(0.0, 0.0), (0.0, 0.012), (0.012, 0.016), (0.03, 0.004), (0.036, 0.004)], m["gilt"], "lijst", root, cap=False)
        for j in range(5):
            q = math.radians(30 + 30 * j)
            kit.mesh("waaier", [at(L / 2 + math.cos(q) * s + t * 0.005 * math.sin(q), 0.42 + math.sin(q) * s, 0.004) for s, t in ((0.06, -1), (0.34, -1), (0.34, 1), (0.06, 1))], [(0, 1, 2, 3)], m["gilt"], root)
        manor.run(at, -0.02, L + 0.02, 0.0, [(0.0, 0.0), (0.06, 0.0), (0.06, 0.18), (0.04, 0.21), (0.0, 0.22)], m["marble"], "plint", root)
        manor.run(at, -0.05, L + 0.05, 1.0, [(-0.2, 0.0), (0.1, 0.0), (0.13, 0.02), (0.13, 0.04), (0.1, 0.055), (-0.2, 0.055)], m["marble"], "toonbank", root)
        kit.soft(root, "stijl", (ax * 0.97, 1.6, az * 0.97), (0.05, 1.12, 0.05), m["bronze"], 0.01, 2)
        if i != p.get("open", 6):
            kit.mesh("ruit", [at(0.03, 1.2, -0.03), at(L - 0.03, 1.2, -0.03), at(L - 0.03, 2.1, -0.03), at(0.03, 2.1, -0.03)], [(0, 1, 2, 3)], m["glass"], root)
            c = at(L / 2, 1.5, -0.02)
            e = builders.empty_at("spreekgat", (0, 0, 0), 0)
            e.parent, e.location = root, builders.g2b(c)
            e.rotation_euler = (math.radians(90), 0, math.atan2(nx, nz))
            kit.lathe(e, "spreekrand", [(0.07, -0.01), (0.09, -0.01), (0.09, 0.012), (0.07, 0.012), (0.07, -0.01)], m["gilt"], (0, 0, 0), 28)
        manor.slab(at, -0.02, L + 0.02, 2.14, 2.5, -0.06, 0.05, m["bronze"], "kroon", root)
        manor.slab(at, 0.03, L - 0.03, 2.19, 2.45, 0.05, 0.058, m["milk"], "kroonglas", root)
        if i % 2 == 0:
            yaw = math.degrees(math.atan2(nx, nz))
            street.text(root, "KASSA", at(L / 2, 2.32, 0.064), 0.15, m["black"], "DejaVuSerif-Bold.ttf", 0.004, yaw=yaw)
    kit.lathe(root, "dak", [(R + 0.06, 2.5), (R + 0.1, 2.53), (R + 0.02, 2.58), (R * 0.8, 2.7), (R * 0.45, 2.8), (R * 0.4, 2.92), (R * 0.14, 2.98), (0.05, 3.08), (0.03, 3.3), (0.0, 3.32)], m["bronze"], (0, 0, 0), 8, smooth=False)
    crescent(root, (0, 3.52, 0), 0.22, m["silver"], 0.05)
    kit.lathe(root, "kruk", [(0.0, 0.0), (0.2, 0.0), (0.2, 0.02), (0.03, 0.05), (0.025, 0.6), (0.17, 0.62), (0.18, 0.68), (0.0, 0.7)], m["bronze"], (0.12, 0, 0.1), 24)
    kit.soft(root, "kasregister", (-0.18, 1.19, -R * 0.62), (0.36, 0.26, 0.3), m["black"], 0.03, 3)     # the till, its drawer out
    kit.soft(root, "kaslade", (-0.18, 1.1, -R * 0.62 + 0.25), (0.33, 0.07, 0.28), m["bronze"], 0.006, 2)
    kit.lathe(root, "lampvoet", [(0.0, 0.0), (0.08, 0.0), (0.085, 0.012), (0.012, 0.03), (0.01, 0.28)], m["gilt"], (0.42, 1.055, -0.34), 20)
    kit.lathe(root, "lampkap", [(0.03, 0.4), (0.12, 0.27), (0.125, 0.265), (0.115, 0.27), (0.02, 0.385)], m["milk"], (0.42, 1.055, -0.34), 28)
    ld = bpy.data.lights.new("kassalamp", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = p.get("power", 34.0), GLOW, 0.06
    ob = bpy.data.objects.new("kassalamp", ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = root, builders.g2b((0.42, 1.3, -0.34))
    paper = builders.material({"color": [0.3, 0.075, 0.05], "rough": 0.8, "noise": 0.5, "bevel": 0.0})
    a, x, z, V = 1.2, R + 0.02, 0.1, []                      # tickets off the roll, over the counter and into the water
    line = [(R * 0.7, 1.06, 0.1), (R + 0.1, 1.065, 0.1), (R + 0.145, 1.0, 0.1), (R + 0.15, 0.5, 0.12), (R + 0.17, 0.05, 0.13)]
    x, z = R + 0.2, 0.14
    for i in range(46):
        line.append((x, 0.016 + 0.006 * math.sin(i * 0.9), z))
        a += r.uniform(-0.5, 0.5)
        x, z = x + 0.055 * math.cos(a), z + 0.055 * math.sin(a)
    for i, q in enumerate(line):
        s = line[min(i + 1, len(line) - 1)]
        dx, dz = s[0] - q[0], s[2] - q[2]
        k = math.hypot(dx, dz) or 1.0
        nx, nz = (-dz / k, dx / k) if i > 4 else (0.0, 1.0)
        V += [(q[0] - nx * 0.021, q[1], q[2] - nz * 0.021), (q[0] + nx * 0.021, q[1], q[2] + nz * 0.021)]
    kit.mesh("kaartjes", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)], paper, root)


def zaaldeur(root, p, w, h, d):
    """A pair of padded doors, a round window in each, in a stepped bronze frame, the hall's name in light over them.
    "film": how much of the picture gets out through the glass; "hands": they were at the glass; "chain"."""
    m = stuff()
    at = lambda u, v, q: (u, v, q)
    for g, q in ((0.34, 0.05), (0.22, 0.1), (0.1, 0.15)):    # three steps in
        manor.rings(at, -w / 2 - g, w / 2 + g, -0.4, h + g, [(0.0, 0.0), (0.0, q), (0.012, q + 0.012), (0.1, q + 0.012), (0.112, q), (0.112, 0.0)], m["bronze"] if g != 0.22 else m["gilt"], "omlijsting", root, cap=False, sides="lrt")
    film = p.get("film", 0.0)
    light = builders.material({"manor": "melkglas", "color": [0.6, 0.78, 1.0], "strength": 5.0 * film}) if film else m["glass"]
    for s in (-1, 1):
        a, b = (-w / 2, -0.006) if s < 0 else (0.006, w / 2)
        c, W2 = (a + b) / 2, b - a
        manor.slab(at, a, b, 0.03, h, -0.03, 0.02, m["leather"], "deur", root)
        nu, nv = 5, 11                                       # buttoned: a field of pillows
        V, F, k = [], [], 7
        gu, gv = nu * k, nv * k
        for j in range(gv + 1):
            for i in range(gu + 1):
                u, v = a + 0.05 + (W2 - 0.1) * i / gu, 0.3 + (h - 0.36) * j / gv
                fu, fv = (i / k) % 1.0, (j / k) % 1.0
                puff = math.sin(math.pi * fu) ** 0.6 * math.sin(math.pi * fv) ** 0.6 if 0 < fu < 1 and 0 < fv < 1 else 0.0
                hole = max(0.0, 1.0 - math.hypot(u - c, v - 1.55) / 0.2)
                V.append((u, v, 0.02 + (0.034 * puff if not hole else 0.0)))
        F = [(j * (gu + 1) + i, j * (gu + 1) + i + 1, (j + 1) * (gu + 1) + i + 1, (j + 1) * (gu + 1) + i) for j in range(gv) for i in range(gu)]
        kit.mesh("capitonne", V, F, m["leather"], root, smooth=True)
        studs = [(a + 0.05 + (W2 - 0.1) * i / nu, 0.3 + (h - 0.36) * j / nv, 0.028) for i in range(nu + 1) for j in range(nv + 1) if math.hypot(a + 0.05 + (W2 - 0.1) * i / nu - c, 0.3 + (h - 0.36) * j / nv - 1.55) > 0.29]
        bulbs(root, studs, m["gilt"], 0.011)
        manor.slab(at, a + 0.03, b - 0.03, 0.05, 0.27, 0.02, 0.028, m["gilt"], "schopplaat", root)
        premiere.hoop(root, "patrijspoort", [(0.152, -0.02), (0.262, -0.02), (0.268, 0.02), (0.25, 0.05), (0.19, 0.058), (0.162, 0.045)], m["gilt"], (c, 1.55, 0.02), 56)
        disc = [(c + 0.16 * math.cos(2 * math.pi * i / 40), 1.55 + 0.16 * math.sin(2 * math.pi * i / 40), 0.042) for i in range(40)]
        kit.mesh("ruitje", disc, [tuple(range(40))], light, root)
        if p.get("hands") and film:                          # what's pressed against it from the other side
            dark = builders.material({"color": [0.004, 0.005, 0.007], "rough": 0.9, "bevel": 0.0})
            palm(root, (c - s * 0.045, 1.53, 0.0435), 0.115, dark, s * 9.0)
            if s > 0:
                palm(root, (c + 0.07, 1.62, 0.0435), 0.1, dark, -24.0)
        e = s * 0.09
        manor.tube([(e, 1.0, 0.03), (e, 1.02, 0.1), (e, 1.34, 0.1), (e, 1.36, 0.03)], 0.015, m["gilt"], 12, "greep").parent = root
    if film:                                                 # and under them, and between them
        manor.slab(at, -w / 2, w / 2, 0.004, 0.026, -0.02, 0.0, light, "kier", root)
        street.area_light(root, (0, 0.05, 0.05), w - 0.1, 0.05, 26.0 * film, (0.6, 0.78, 1.0), "filmlicht")
        for s in (-1, 1):
            ob = street.area_light(root, (s * w / 4, 1.55, 0.09), 0.26, 0.26, 14.0 * film, (0.6, 0.78, 1.0), "filmlicht")
    kit.soft(root, "naambak", (0, h + 0.62, 0.1), (w * 0.72, 0.3, 0.16), m["black"], 0.03, 3)
    import city
    t = city.neon_text(root, p.get("text", "ZAAL 1"), (0, h + 0.62, 0.2), 0.21, (1.0, 0.62, 0.26), 5.0, font="DejaVuSerif-Bold.ttf", tube=0.006)
    t.visible_shadow = False


def palm(root, at, size, m, tilt):
    """A hand flat on the other side of the glass: a shape against the light."""
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    put = lambda x, y: (at[0] + (x * c - y * s) * size, at[1] + (x * s + y * c) * size, at[2])
    V, F = [], []

    def blob(pts):
        o = len(V)
        V.extend(put(x, y) for x, y in pts)
        F.append(tuple(range(o, len(V))))

    ring = lambda x, y, a, b, n=16: [(x + a * math.cos(2 * math.pi * i / n), y + b * math.sin(2 * math.pi * i / n)) for i in range(n)]
    blob(ring(0.0, 0.0, 0.3, 0.33))
    for x, long, lean, t in ((-0.23, 0.42, 0.16, 0.062), (-0.08, 0.52, 0.04, 0.066), (0.08, 0.49, -0.05, 0.064), (0.22, 0.38, -0.17, 0.056), (0.3, 0.3, -0.95, 0.07)):
        y0 = 0.2 if long > 0.31 else -0.06
        dx, dy = -math.sin(lean), math.cos(lean)
        P = [(x - dy * t, y0 + dx * t), (x + dy * t, y0 - dx * t)] + [(x + dx * long + t * math.cos(q) * dy + t * math.sin(q) * dx, y0 + dy * long - t * math.cos(q) * dx + t * math.sin(q) * dy) for q in [math.pi * i / 8 for i in range(9)]]
        blob(P)
    kit.mesh("hand", V, F, m, root)


def garderobe(root, p, w, h, d):
    """The cloakroom: a counter of lacquer with a brass rail, behind it the evening's coats, each on its number."""
    m, r = stuff(), random.Random("%s garderobe" % p["pos"])
    face = lambda u, v, q: (u, v, d / 2 + q)
    kit.soft(root, "balie", (0, 0.5, 0), (w, 1.0, d), m["wood"], 0.02, 3)
    for i in range(int(w / 0.6)):
        a = -w / 2 + 0.05 + (w - 0.1) * i / int(w / 0.6)
        manor.rings(face, a + 0.03, a + (w - 0.1) / int(w / 0.6) - 0.03, 0.3, 0.92, [(0.0, 0.0), (0.0, 0.012), (0.012, 0.016), (0.03, 0.004), (0.036, 0.004)], m["gilt"], "lijst", root, cap=False)
    manor.run(face, -w / 2, w / 2, 0.0, [(0.0, 0.0), (0.05, 0.0), (0.05, 0.18), (0.03, 0.21), (0.0, 0.22)], m["marble"], "plint", root)
    kit.soft(root, "blad", (0, 1.025, 0.0), (w + 0.08, 0.05, d + 0.12), m["marble"], 0.016, 4)
    kit.soft(root, "bel", (w * 0.32, 1.075, 0.05), (0.09, 0.05, 0.09), m["gilt"], 0.024, 4)
    street.text(root, "GARDEROBE", (0, 2.72, d / 2 - 0.04), 0.26, m["milk"], "DejaVuSerif-Bold.ttf", 0.02)
    for s in (-1, 1):
        kit.soft(root, "stijl", (s * (w / 2 - 0.05), 1.75, d / 2 - 0.1), (0.1, 1.45, 0.1), m["bronze"], 0.012, 2)
    kit.soft(root, "bovendorpel", (0, 2.5, d / 2 - 0.1), (w, 0.1, 0.12), m["bronze"], 0.014, 3)
    n = int((w - 0.5) / 0.33)                                # the coats, shoulder to shoulder on their pegs along the back
    row = [[("quilted", "family")[i % 2], -w / 2 + 0.4 + 0.33 * i + r.uniform(-0.03, 0.03), r.choice((1, -1))] for i in range(n) if i != n // 2]       # (41 is down on the counter)
    z = -d / 2 - p.get("room", 1.25)
    manor_props.coats(root_at(root, (0, 0, z)), {"row": row}, w, 1.72, 0.2)
    for i in range(int(w / 0.2)):
        kit.soft(root, "nummer", (-w / 2 + 0.1 + 0.2 * i, 1.79, z + 0.027), (0.045, 0.045, 0.004), m["gilt"], 0.002, 1)


def root_at(root, at):
    e = builders.empty_at("rek", (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b(at)
    return e


def wandlamp(root, p, w, h, d):
    """A shell of milk glass on a bronze bracket, throwing its light up the wall (local +z is away from it)."""
    m = stuff()
    V, F, n, k = [], [], 24, 8
    for j in range(k + 1):
        t = j / k
        R = 0.04 + 0.21 * math.sin(t * math.pi / 2) ** 0.8
        for i in range(n + 1):
            a = math.pi * i / n
            rib = 1.0 + 0.035 * math.cos(a * 14)
            V.append((math.cos(a) * R * rib, 0.24 * t ** 1.2, 0.02 + math.sin(a) * R * rib * 0.82))
    F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(k) for i in range(n)]
    kit.mesh("schelp", V, F, m["milk"] if p.get("power", 14.0) else builders.material({"color": [0.3, 0.28, 0.23], "rough": 0.22, "noise": 0.5, "bevel": 0.0}), root, smooth=True)
    for q in range(3):
        kit.soft(root, "trede", (0, -0.03 - 0.05 * q, 0.035), (0.16 - 0.04 * q, 0.045, 0.07 - 0.012 * q), m["gilt"], 0.008, 2)
    if not p.get("power", 14.0):                             # (a dead one)
        return
    ld = bpy.data.lights.new("schelplicht", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = p.get("power", 14.0), GLOW, 0.05
    ob = bpy.data.objects.new("schelplicht", ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = root, builders.g2b((0, 0.3, 0.12))


def deurlijst(root, p, w, h, d):
    """The surround of the street door: fluted bronze to either side, a stepped head with a gilt line. `w` x `h` is the opening it
    leaves (the game hangs its door there), `d` how deep it stands."""
    m, P = stuff(), 0.13
    for s in (-1, 1):
        x = s * (w / 2 + P / 2 + 0.01)
        kit.soft(root, "voet", (x, 0.1, 0), (P + 0.04, 0.2, d + 0.04), m["marble"], 0.01, 3)
        kit.soft(root, "stijl", (x, (h + 0.2) / 2, 0), (P, h - 0.2, d), m["bronze"], 0.006, 3)
        for k in (-0.035, 0.0, 0.035):
            kit.soft(root, "riet", (x + k, h * 0.54, d / 2 + 0.004), (0.02, h * 0.78, 0.016), m["gilt"], 0.007, 3)
    for i in range(3):
        kit.soft(root, "latei", (0, h + 0.05 + 0.075 * i, 0), (w + 2 * P + 0.02 - 0.16 * i, 0.07, d - 0.03 * i), m["bronze"] if i != 1 else m["gilt"], 0.008, 3)


def ezel(root, p, w, h, d):
    """The film's poster on a brass easel."""
    m = stuff()
    H = 1.3
    e = root_at(root, (0, 0.62, 0))
    e.rotation_euler[0] = math.radians(-9)
    q = H * 900 / 1290 / 2
    at = lambda u, v, o: (u, v, o)
    manor.rings(at, -q - 0.05, q + 0.05, -0.05, H + 0.05, [(0.0, -0.03), (0.0, 0.02), (0.012, 0.03), (0.04, 0.03), (0.052, 0.012)], m["gilt"], "lijst", e, cap=False)
    hung(e, "plaat", [(-q, 0, 0.01), (q, 0, 0.01), (q, H, 0.01), (-q, H, 0.01)], builders.material({"manor": "lichtbak", "art": p.get("art", "zm_affiche0"), "strength": 0.25}))
    for a, b in (((-q, 0.0, 0.32), (-0.08, 2.1, -0.18)), ((q, 0.0, 0.32), (0.08, 2.1, -0.18)), ((0.0, 0.0, -0.62), (0.0, 2.05, -0.2))):
        manor.tube([a, b], 0.014, m["gilt"], 10, "poot").parent = root
    manor.tube([(-q - 0.06, 0.6, 0.14), (q + 0.06, 0.6, 0.14)], 0.016, m["gilt"], 10, "richel").parent = root


kit.PROPS.update({"bar": bar, "kassahuisje": kassahuisje, "zaaldeur": zaaldeur, "garderobe": garderobe, "wandlamp": wandlamp, "ezel": ezel, "deurlijst": deurlijst})
