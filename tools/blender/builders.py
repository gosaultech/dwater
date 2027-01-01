# damned_waters/tools/blender/builders.py
# Purpose: the Blender-side "set builder". Turns RoomSpec data into geometry,
# procedural materials and a small kit of Dutch canal-house props. Everything
# is built with bpy.data (no bpy.ops), so it is fast and context-free.
#
# Conventions (match the Godot side exactly):
#   * Spec coordinates are Godot metres (Y up, north = -Z). g2b() converts.
#   * Prop "pos" = bottom-centre of its footprint; "size" = [w, h, d] local.
#   * Prop front faces local +Z at yaw 0 (glTF/Godot model convention).
import math
import random

import bpy

import surfaces
from roomspec import g2b, wall_segments

WALL_T = 0.3  # wall thickness, grows outward from the room bounds


# ───────────────────────────── mesh primitives ──────────────────────────────
_BOX_FACES = [  # CCW from outside; corner index = ix*4 + iy*2 + iz
    (0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
_FACE_UV_AXES = [(1, 2), (1, 2), (0, 2), (0, 2), (0, 1), (0, 1)]


def _link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def _mesh_object(name, verts, faces, face_uvs, mat, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for k, li in enumerate(poly.loop_indices):
            uv.data[li].uv = face_uvs[poly.index][k]
    me.materials.append(mat)
    return _link(bpy.data.objects.new(name, me), parent)


def box_b(name, center_b, size_b, mat, parent=None, rot_b=(0.0, 0.0, 0.0), world_uv=True):
    """Axis box in Blender space. UVs are metre-scaled and, for unrotated boxes,
    offset by world position so textures flow seamlessly across segments."""
    sx, sy, sz = size_b
    verts = [((ix - .5) * sx, (iy - .5) * sy, (iz - .5) * sz)
             for ix in (0, 1) for iy in (0, 1) for iz in (0, 1)]
    off = center_b if (world_uv and parent is None and rot_b == (0.0, 0.0, 0.0)) else (0, 0, 0)
    uvs = []
    for f, (a, b) in zip(_BOX_FACES, _FACE_UV_AXES):
        uvs.append([(verts[i][a] + off[a], verts[i][b] + off[b]) for i in f])
    ob = _mesh_object(name, verts, _BOX_FACES, uvs, mat, parent)
    ob.location = center_b
    ob.rotation_euler = rot_b
    return ob


def box_aabb(name, gmin, gmax, mat):
    """World AABB given in Godot coordinates."""
    c = [(a + b) / 2 for a, b in zip(gmin, gmax)]
    s = [b - a for a, b in zip(gmin, gmax)]
    return box_b(name, g2b(c), (s[0], s[2], s[1]), mat)


def frustum_b(name, center_b, r_bottom, r_top, height, mat, parent=None, segments=20, rot_b=(0, 0, 0)):
    """Cylinder / cone section along local Z (Blender up), centred at center_b."""
    verts, faces, uvs = [], [], []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        verts.append((r_bottom * math.cos(a), r_bottom * math.sin(a), -height / 2))
        verts.append((r_top * math.cos(a), r_top * math.sin(a), height / 2))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        u0, u1 = i / segments * 2 * math.pi * r_bottom, (i + 1) / segments * 2 * math.pi * r_bottom
        uvs.append([(u0, 0), (u1, 0), (u1, height), (u0, height)])
    faces.append(tuple(2 * i for i in reversed(range(segments))))
    uvs.append([(verts[2 * i][0], verts[2 * i][1]) for i in reversed(range(segments))])
    faces.append(tuple(2 * i + 1 for i in range(segments)))
    uvs.append([(verts[2 * i + 1][0], verts[2 * i + 1][1]) for i in range(segments)])
    ob = _mesh_object(name, verts, faces, uvs, mat, parent)
    ob.location = center_b
    ob.rotation_euler = rot_b
    return ob


def empty_at(name, pos_g, yaw_deg=0.0, tip_deg=0.0):
    ob = _link(bpy.data.objects.new(name, None))
    ob.location = g2b(pos_g)
    ob.rotation_euler = (0.0, math.radians(tip_deg), math.radians(yaw_deg))
    return ob


def part(parent, name, center_g, size_g, mat, rot_x_deg=0.0):
    """Child box in the prop's local Godot frame (x right, y up, z front)."""
    w, h, d = size_g
    return box_b(name, g2b(center_g), (w, d, h), mat, parent,
                 rot_b=(math.radians(rot_x_deg), 0.0, 0.0), world_uv=False)


def cyl(parent, name, center_g, radius, height, mat, r_top=None, horizontal=False):
    rot = (math.radians(90), 0, 0) if horizontal else (0, 0, 0)
    return frustum_b(name, g2b(center_g), radius, radius if r_top is None else r_top,
                     height, mat, parent, rot_b=rot)


# ───────────────────────────── materials ────────────────────────────────────
_MATS = {}


def _new_mat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


def _uv(nt, scale=1.0):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _ramp(nt, fac_socket, c0, c1, p0=0.0, p1=1.0):
    r = nt.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[0].color = p0, (*c0, 1)
    e[1].position, e[1].color = p1, (*c1, 1)
    nt.links.new(fac_socket, r.inputs["Fac"])
    return r.outputs["Color"]


def _noise(nt, vec, scale, detail=4.0, rough=0.55):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _bsdf(nt, out, color=None, rough=0.5, metal=0.0, color_socket=None, bump_socket=None, bump=0.1):
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if color_socket is not None:
        nt.links.new(color_socket, b.inputs["Base Color"])
    elif color is not None:
        b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if bump_socket is not None:
        bn = nt.nodes.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = bump
        nt.links.new(bump_socket, bn.inputs["Height"])
        nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return b


def _brick(nt, vec, c1, c2, mortar, width, row, mortar_size, offset=0.5, bias=0.0):
    t = nt.nodes.new("ShaderNodeTexBrick")
    t.offset = offset
    t.inputs["Color1"].default_value = (*c1, 1)
    t.inputs["Color2"].default_value = (*c2, 1)
    t.inputs["Mortar"].default_value = (*mortar, 1)
    t.inputs["Scale"].default_value = 1.0
    t.inputs["Mortar Size"].default_value = mortar_size
    t.inputs["Brick Width"].default_value = width
    t.inputs["Row Height"].default_value = row
    t.inputs["Bias"].default_value = bias
    nt.links.new(vec, t.inputs["Vector"])
    return t


_DRY = {"glass", "water", "canal_water", "soot"}


# The rendered room's weather (render_rooms sets these before it builds anything).
FLOOD = 0.0      # m: how high the water came up everything (the room's "flood", or its "outdoor" tide); 0: dry
OUTDOOR = False  # under the sky: rain has run down the walls from every ledge
WEAR = 1.0       # how worn and dirty it all is (the room's "wear")
DIRT = (0.32, 0.27, 0.21)    # what grime darkens toward
MUD = (0.24, 0.21, 0.16)     # the flood's silt, wet
CRUST = (0.21, 0.19, 0.15)   # silt that dried just under the line
SCUM = (0.05, 0.043, 0.032)  # the line itself, where the water stood longest
RUST = (0.28, 0.12, 0.05)


def weather(m, key):
    """Rounded edges (a render-time bevel) and the city's wear (_wear)."""
    k = key if isinstance(key, dict) else {}
    if "manor" in k:
        import manor_mats
        k = {**manor_mats.WEAR.get(k["manor"], {}), **k}
    if (isinstance(key, str) and key in _DRY) or "emit" in k or "room" in k:
        return
    nt = m.node_tree
    for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
        tw = b.inputs["Transmission Weight"]
        if tw.is_linked or tw.default_value > 0:
            continue
        r = k.get("bevel", 0.012)
        if r > 0:
            bv = nt.nodes.new("ShaderNodeBevel")
            bv.samples = 4
            bv.inputs["Radius"].default_value = r
            nin = b.inputs["Normal"]
            if nin.is_linked:
                nt.links.new(nin.links[0].from_socket, bv.inputs["Normal"])
            nt.links.new(bv.outputs["Normal"], nin)
        g = k.get("grime", 0.7) * WEAR
        if g > 0:
            _wear(nt, b, g, k)


def _wear(nt, b, g, k):
    """Dirt worked into the creases (ambient occlusion); streaks run down the walls from every ledge
    (outdoors); splashes along the foot of everything; rust on bare metal; below the flood line the
    silt the water left, a dried crust at the line itself; on the ground, silt drifted against the
    walls, kerbs and anything standing. Like a set painter's breakdown pass: the same dirt, laid by
    the same weather, on every flat on the stage."""
    def node(kind, **props):
        n = nt.nodes.new(kind)
        for a, v in props.items():
            setattr(n, a, v)
        return n

    def ss(x, a, b_):   # smoothstep from a to b_
        n = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        nt.links.new(x, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b_
        return n.outputs["Result"]

    def noise(vec, scale, detail=6.0):
        n = node("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        nt.links.new(vec, n.inputs["Vector"])
        return n.outputs["Fac"]

    def mix(c, color, fac, blend="MIX"):
        n = node("ShaderNodeMixRGB", blend_type=blend)
        nt.links.new(fac, n.inputs["Fac"]) if not isinstance(fac, (int, float)) else None
        if isinstance(fac, (int, float)):
            n.inputs["Fac"].default_value = fac
        nt.links.new(c, n.inputs["Color1"])
        n.inputs["Color2"].default_value = (*color, 1.0)
        return n.outputs["Color"]

    geo = node("ShaderNodeNewGeometry")
    P = geo.outputs["Position"]
    pos = node("ShaderNodeSeparateXYZ")
    nt.links.new(P, pos.inputs[0])
    nrm = node("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], nrm.inputs[0])
    z, up = pos.outputs["Z"], nrm.outputs["Z"]
    upa = _wmath(nt, "ABSOLUTE", up, 0.0)
    wall = _wmath(nt, "SUBTRACT", 1.0, ss(upa, 0.35, 0.75))          # 1 on upright faces
    ground = ss(up, 0.6, 0.9)                                           # 1 on faces looking up
    # Creases: dirt where the light can't reach (as before, stronger with the wear).
    ao = node("ShaderNodeAmbientOcclusion", samples=6)
    ao.inputs["Distance"].default_value = k.get("grime_reach", 0.4)
    crease = _wmath(nt, "MULTIPLY", _wmath(nt, "SUBTRACT", 1.0, ao.outputs["AO"]), noise(P, 2.2, 8.0))
    dark = _wmath(nt, "MULTIPLY", crease, g * 2.0)
    if OUTDOOR:   # streaks: the noise stretched tall, on upright faces
        tall = node("ShaderNodeVectorMath", operation="MULTIPLY")
        nt.links.new(P, tall.inputs[0])
        tall.inputs[1].default_value = (6.0, 6.0, 0.28)
        st = _wmath(nt, "MULTIPLY", ss(noise(tall.outputs["Vector"], 1.0, 4.0), 0.52, 0.74), wall)
        dark = _wmath(nt, "ADD", dark, _wmath(nt, "MULTIPLY", st, 0.85 * g * k.get("streaks", 1.0)))
    # Splashes: the foot of every wall and thing, up to knee height.
    foot = _wmath(nt, "MULTIPLY", _wmath(nt, "SUBTRACT", 1.0, ss(z, 0.0, 0.65)), noise(P, 3.5, 6.0))
    dark = _wmath(nt, "ADD", dark, _wmath(nt, "MULTIPLY", _wmath(nt, "MULTIPLY", foot, wall), 0.7 * g))
    bc = b.inputs["Base Color"]
    c = bc.links[0].from_socket if bc.is_linked else None
    if c is None:
        rgb = node("ShaderNodeRGB")
        rgb.outputs[0].default_value = bc.default_value[:]
        c = rgb.outputs[0]
    c = mix(c, DIRT, _wmath(nt, "MINIMUM", dark, 0.85), "MULTIPLY")
    if FLOOD > 0 and not k.get("dry"):
        # Below the line, the silt (its edge wavers a little).
        wav = _wmath(nt, "ADD", z, _wmath(nt, "MULTIPLY", _wmath(nt, "SUBTRACT", noise(P, 1.3, 3.0), 0.5), 0.09))
        below = _wmath(nt, "SUBTRACT", 1.0, ss(wav, FLOOD - 0.04, FLOOD + 0.01))
        mud = _wmath(nt, "MULTIPLY", below, _wmath(nt, "ADD", 0.45, _wmath(nt, "MULTIPLY", noise(P, 5.0, 8.0), 0.45)))
        # Silt settles in patches, not as a coat of paint: thick at the foot of things, thinning to the
        # line, and whole stretches the water left almost clean.
        patchy = _wmath(nt, "ADD", 0.3, _wmath(nt, "MULTIPLY", ss(noise(P, 0.8, 3.0), 0.32, 0.68), 0.7))
        foot_heavy = _wmath(nt, "ADD", 0.45, _wmath(nt, "MULTIPLY", _wmath(nt, "SUBTRACT", 1.0, ss(z, 0.0, FLOOD)), 0.55))
        mud = _wmath(nt, "MULTIPLY", _wmath(nt, "MULTIPLY", mud, patchy), foot_heavy)
        mud = _wmath(nt, "MULTIPLY", mud, wall)                         # (the ground's silt is below)
        rgh = b.inputs["Roughness"]                                     # dried silt is matt, whatever shines under it
        if k.get("silt", 1.0) > 0:
            base = rgh.links[0].from_socket if rgh.is_linked else None
            held = _wmath(nt, "MULTIPLY", mud, min(1.0, k.get("silt", 1.0)))   # (as much of it as this surface holds)
            keep = _wmath(nt, "MULTIPLY", base if base is not None else rgh.default_value, _wmath(nt, "SUBTRACT", 1.0, held))
            nt.links.new(_wmath(nt, "ADD", keep, _wmath(nt, "MULTIPLY", held, 0.9)), rgh)
        c = mix(c, MUD, _wmath(nt, "MULTIPLY", mud, min(1.0, 0.92 * WEAR) * k.get("silt", 1.0)))   # ("silt": how much of it a surface holds; gloss paint sheds most)
        # Where it stood longest: a scummy line, darker than the wall, drawn by an unsteady hand and broken off in
        # places, with a little dried silt just under it. (A pale even stripe here glowed like a lamp round the room.)
        wob = _wmath(nt, "ADD", wav, _wmath(nt, "MULTIPLY", _wmath(nt, "SUBTRACT", noise(P, 7.0, 6.0), 0.5), 0.03))
        broken = ss(noise(P, 2.3, 5.0), 0.4, 0.62)
        scum = _wmath(nt, "SUBTRACT", ss(wob, FLOOD - 0.03, FLOOD - 0.014), ss(wob, FLOOD - 0.01, FLOOD + 0.006))
        scum = _wmath(nt, "MULTIPLY", _wmath(nt, "MULTIPLY", _wmath(nt, "MAXIMUM", scum, 0.0), wall), broken)
        crust = _wmath(nt, "SUBTRACT", ss(wob, FLOOD - 0.1, FLOOD - 0.04), ss(wob, FLOOD - 0.035, FLOOD - 0.015))
        crust = _wmath(nt, "MULTIPLY", _wmath(nt, "MULTIPLY", _wmath(nt, "MAXIMUM", crust, 0.0), wall), ss(noise(P, 11.0, 8.0), 0.5, 0.75))
        held = min(1.0, k.get("silt", 1.0) + 0.35) * k.get("crust", 1.0)
        c = mix(c, CRUST, _wmath(nt, "MULTIPLY", crust, 0.3 * held))
        c = mix(c, SCUM, _wmath(nt, "MULTIPLY", scum, 0.8 * held))
        # The ground: silt in patches, thickest against whatever stands (a wide ambient occlusion).
        near = node("ShaderNodeAmbientOcclusion", samples=4)
        near.inputs["Distance"].default_value = 1.4
        drift = _wmath(nt, "ADD", _wmath(nt, "MULTIPLY", _wmath(nt, "SUBTRACT", 1.0, near.outputs["AO"]), 1.6),
                       _wmath(nt, "MULTIPLY", ss(noise(P, 0.35, 4.0), 0.55, 0.75), 0.6))
        silt = _wmath(nt, "MULTIPLY", _wmath(nt, "MULTIPLY", ss(drift, 0.25, 0.9), ground), _wmath(nt, "SUBTRACT", 1.0, ss(z, FLOOD * 0.5, FLOOD)))
        silt = _wmath(nt, "MULTIPLY", silt, _wmath(nt, "ADD", 0.5, _wmath(nt, "MULTIPLY", noise(P, 6.0, 8.0), 0.5)))
        c = mix(c, MUD, _wmath(nt, "MULTIPLY", silt, min(1.0, 0.85 * WEAR)))
    metal = b.inputs["Metallic"]
    if not metal.is_linked and metal.default_value > 0.5:   # bare metal rusts, worst low down and in the creases
        rust = ss(_wmath(nt, "ADD", noise(P, 3.0, 8.0), _wmath(nt, "MULTIPLY", crease, 0.8)), 0.58, 0.8)
        if FLOOD > 0:
            rust = _wmath(nt, "MAXIMUM", rust, _wmath(nt, "MULTIPLY", _wmath(nt, "SUBTRACT", 1.0, ss(z, FLOOD - 0.1, FLOOD + 0.1)), 0.7))
        rust = _wmath(nt, "MULTIPLY", rust, min(1.0, 0.8 * WEAR) * k.get("rust", 1.0))   # ("rust": less on alloy and chrome than on bare steel)
        c = mix(c, RUST, rust)
        mt = _wmath(nt, "MULTIPLY", _wmath(nt, "SUBTRACT", 1.0, rust), metal.default_value)
        nt.links.new(mt, metal)
        rough = b.inputs["Roughness"]
        if not rough.is_linked:
            rr = node("ShaderNodeMapRange", clamp=True)
            nt.links.new(rust, rr.inputs["Value"])
            rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = rough.default_value, 0.9
            nt.links.new(rr.outputs["Result"], rough)
    nt.links.new(c, bc)


def _wmath(nt, op, a, b, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def material(key):
    """Material library keyed by the names used in RoomSpec JSON. A Poly Haven reference
    ("ph:<id>" or {"ph": ...}) or a painted surface ({"color": ...}) goes to surfaces.py."""
    if surfaces.is_ref(key):
        ck = surfaces.cache_key(key)
        if ck not in _MATS:
            m, nt, out = _new_mat(ck[:60])
            surfaces.build(nt, out, key)
            if isinstance(key, dict) and "spec" in key:     # (how much of a lamp shows on it, edge on: dead leaves and rotten wood hardly any)
                for b in (n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"):
                    b.inputs["Specular IOR Level"].default_value = key["spec"]
            weather(m, key)
            _MATS[ck] = m
        return _MATS[ck]
    if key in _MATS:
        return _MATS[key]
    m, nt, out = _new_mat(key)
    if key == "plaster":
        v = _uv(nt)
        n = _noise(nt, v, 2.5, 6)
        _bsdf(nt, out, color_socket=_ramp(nt, n, (0.22, 0.20, 0.18), (0.42, 0.40, 0.36), 0.35, 0.7),
              rough=0.92, bump_socket=n, bump=0.08)
    elif key == "damask_green":
        v = _uv(nt, 5.0)
        mg = nt.nodes.new("ShaderNodeTexMagic")
        mg.turbulence_depth = 3
        nt.links.new(v, mg.inputs["Vector"])
        _bsdf(nt, out, color_socket=_ramp(nt, mg.outputs["Fac"], (0.020, 0.045, 0.032), (0.05, 0.10, 0.07)), rough=0.6)
    elif key == "delft_tiles":
        t = _brick(nt, _uv(nt), (0.72, 0.72, 0.68), (0.55, 0.62, 0.80), (0.25, 0.25, 0.23), 0.13, 0.13, 0.004, offset=0.0)
        _bsdf(nt, out, color_socket=t.outputs["Color"], rough=0.12, bump_socket=t.outputs["Fac"], bump=0.2)
    elif key == "marble_checker":
        v = _uv(nt)
        c = nt.nodes.new("ShaderNodeTexChecker")
        c.inputs["Scale"].default_value = 2.5
        c.inputs["Color1"].default_value = (0.55, 0.54, 0.50, 1)
        c.inputs["Color2"].default_value = (0.012, 0.012, 0.014, 1)
        nt.links.new(v, c.inputs["Vector"])
        _bsdf(nt, out, color_socket=c.outputs["Color"], rough=0.1)
    elif key == "oak_planks":
        t = _brick(nt, _uv(nt), (0.16, 0.085, 0.04), (0.11, 0.06, 0.03), (0.015, 0.008, 0.004), 1.8, 0.16, 0.004)
        _bsdf(nt, out, color_socket=t.outputs["Color"], rough=0.42, bump_socket=t.outputs["Fac"], bump=0.15)
    elif key == "dark_wood":
        v = _uv(nt)
        n = _noise(nt, v, 9.0, 3)
        _bsdf(nt, out, color_socket=_ramp(nt, n, (0.035, 0.018, 0.009), (0.09, 0.045, 0.022)), rough=0.38)
    elif key == "brick":
        t = _brick(nt, _uv(nt), (0.19, 0.075, 0.045), (0.12, 0.05, 0.03), (0.10, 0.095, 0.085), 0.22, 0.075, 0.012)
        _bsdf(nt, out, color_socket=t.outputs["Color"], rough=0.75, bump_socket=t.outputs["Fac"], bump=0.35)
    elif key == "stone_floor":
        t = _brick(nt, _uv(nt), (0.16, 0.16, 0.15), (0.11, 0.115, 0.11), (0.04, 0.04, 0.04), 0.6, 0.45, 0.01)
        _bsdf(nt, out, color_socket=t.outputs["Color"], rough=0.6)
    elif key == "water":
        n = _noise(nt, _uv(nt), 3.0, 2)
        b = _bsdf(nt, out, color=(0.01, 0.018, 0.012), rough=0.03, bump_socket=n, bump=0.04)
        b.inputs["IOR"].default_value = 1.33
    elif key == "canal_water":   # a canal at night: near black, a mirror broken by small ripples
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0, 2.2, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        n = _noise(nt, mp.outputs["Vector"], 2.4, 7, 0.62)
        b = _bsdf(nt, out, color=(0.005, 0.008, 0.007), rough=0.008, bump_socket=n, bump=0.1)
        b.inputs["IOR"].default_value = 1.33
    elif key == "glass":
        g = nt.nodes.new("ShaderNodeBsdfPrincipled")
        g.inputs["Base Color"].default_value = (0.6, 0.65, 0.7, 1)
        g.inputs["Roughness"].default_value = 0.05
        g.inputs["Transmission Weight"].default_value = 1.0
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        lp = nt.nodes.new("ShaderNodeLightPath")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
        nt.links.new(g.outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs["Surface"])
    elif key == "rug":
        mg = nt.nodes.new("ShaderNodeTexMagic")
        nt.links.new(_uv(nt, 3.0), mg.inputs["Vector"])
        _bsdf(nt, out, color_socket=_ramp(nt, mg.outputs["Fac"], (0.08, 0.01, 0.01), (0.25, 0.08, 0.03)), rough=0.95)
    elif key == "painting":
        n = _noise(nt, _uv(nt, 2.0), 3.0, 8, 0.7)
        _bsdf(nt, out, color_socket=_ramp(nt, n, (0.01, 0.008, 0.005), (0.22, 0.14, 0.06), 0.4, 0.75), rough=0.35)
    else:
        flat = {  # key: (color, roughness, metallic)
            "brass": ((0.55, 0.40, 0.16), 0.3, 1.0), "iron": ((0.05, 0.05, 0.05), 0.55, 1.0),
            "velvet": ((0.10, 0.012, 0.018), 0.95, 0.0), "paper": ((0.62, 0.60, 0.52), 0.9, 0.0),
            "soot": ((0.008, 0.008, 0.008), 1.0, 0.0), "marble_white": ((0.6, 0.58, 0.55), 0.2, 0.0),
            "cream": ((0.7, 0.66, 0.55), 0.4, 0.0), "coat": ((0.02, 0.02, 0.025), 0.9, 0.0),
            "bottle": ((0.01, 0.04, 0.015), 0.1, 0.0), "wax": ((0.7, 0.66, 0.55), 0.6, 0.0),
            "lampshade": ((0.03, 0.12, 0.05), 0.2, 0.0), "facade": ((0.05, 0.035, 0.03), 0.9, 0.0),
            "typewriter": ((0.015, 0.015, 0.015), 0.35, 0.3), "plaster_raw": ((0.35, 0.33, 0.3), 0.95, 0.0),
        }.get(key, ((0.5, 0.0, 0.5), 0.5, 0.0))  # magenta = missing material, obvious on purpose
        _bsdf(nt, out, color=flat[0], rough=flat[1], metal=flat[2])
    weather(m, key)
    _MATS[key] = m
    return m


def emissive(key, color, strength):
    k = f"emit_{key}"
    if k not in _MATS:
        m, nt, out = _new_mat(k)
        e = nt.nodes.new("ShaderNodeEmission")
        e.inputs["Color"].default_value = (*color, 1)
        e.inputs["Strength"].default_value = strength
        nt.links.new(e.outputs[0], out.inputs["Surface"])
        _MATS[k] = m
    return _MATS[k]


def reset_material_cache():
    _MATS.clear()


# ───────────────────────────── room shell ───────────────────────────────────
def _wall_box(spec, side, u0, u1, v0, v1, d0, d1, mat, name):
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    if side == "north":
        gmin, gmax = (x0 + u0, v0, z0 - d1), (x0 + u1, v1, z0 - d0)
    elif side == "south":
        gmin, gmax = (x0 + u0, v0, z1 + d0), (x0 + u1, v1, z1 + d1)
    elif side == "west":
        gmin, gmax = (x0 - d1, v0, z0 + u0), (x0 - d0, v1, z0 + u1)
    else:
        gmin, gmax = (x1 + d0, v0, z0 + u0), (x1 + d1, v1, z0 + u1)
    return box_aabb(name, gmin, gmax, mat)


def _opening_span(op):
    bottom = op.get("sill", 0.0)
    return op["center"] - op["width"] / 2, op["center"] + op["width"] / 2, bottom, bottom + op["height"]


def build_shell(spec):
    """Floor, ceiling, beams, walls with openings, wainscot, doors, windows, gates.
    In a house (render_rooms.build_house): a wall shared with a neighbour ("_shared") is built half
    thick by each room, so the two halves meet in its middle; a live doorway ("_live": the game
    hangs its leaf) is left open; a live door with no room behind it ("_stairs") gets the stairs
    down beyond it."""
    if spec.get("outdoor"):   # a street: the ground, the canal, the houses (street.py); no walls of its own
        import kit
        import street
        street.outdoor(spec)
        for side, wall in wall_segments(spec).items():
            for k, op in enumerate(wall["openings"]):
                if (side, k) in spec.get("_stairs", set()) and op.get("kind") == "door":
                    kit.stair_stub(spec, side, op)
        return
    if spec.get("style") == "manor":   # the canal house: panelled, sashed and planked (manor.py)
        import manor
        manor.shell(spec)
        return
    if spec.get("style") == "deco":   # the picture palace's lobby (deco.py)
        import deco
        deco.shell(spec)
        return
    if spec.get("style") == "zakelijk":   # a plain public room: tiles, plaster, concrete (zakelijk.py)
        import zakelijk
        zakelijk.shell(spec)
        return
    if spec.get("style") == "zolder":   # the bathroom under the roof: tiles, gables, timber (badhuis.py)
        import badhuis
        badhuis.shell(spec)
        return
    if spec.get("style") == "kerk":   # a Gothic church: piers, pointed arches, vaults (kerk.py)
        import kerk
        kerk.shell(spec)
        return
    if spec.get("style") == "cellar":   # under it: brick vaults, piers, standing water (cellar.py)
        import cellar
        cellar.shell(spec)
        return
    if spec.get("style") == "stationshal":   # Centraal's hall: iron trusses; its walls are props (stationshal.py)
        import stationshal
        stationshal.shell(spec)
        return
    mats = spec["materials"]
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    h, t = spec["height"], WALL_T
    shared = spec.get("_shared", set())
    # A shop's front wall is the street's: the street builds the house front with the shopfront in
    # it ("facade": true on that wall), in the wall's place, so the room builds no wall there (its
    # floor and ceiling still run out under and over it, to the street).
    fronts = {side for side, w in spec.get("walls", {}).items() if isinstance(w, dict) and w.get("facade")}
    ts = {side: t / 2 if side in shared else t for side in ("north", "south", "west", "east")}
    fx0, fz0, fx1, fz1 = x0 - ts["west"], z0 - ts["north"], x1 + ts["east"], z1 + ts["south"]
    holes = spec.get("floor_holes", [])   # wells in the floor (escalators down): the floor round them, a pit wall at each edge
    if holes:
        import facade as layout
        for u0, u1, v0, v1 in layout.cut_rects(fx1 - fx0, fz1 - fz0, [(a - fx0, c - fx0, b - fz0, d - fz0) for a, b, c, d in holes]):
            box_aabb("floor", (fx0 + u0, -0.2, fz0 + v0), (fx0 + u1, 0.0, fz0 + v1), material(mats["floor"]))
        pit = material(mats.get("pit", {"color": [0.25, 0.25, 0.26], "rough": 0.6}))
        for a, b, c, d in holes:
            for lo, hi in (((a, -6.0, b - 0.2), (c, 0.0, b)), ((a, -6.0, d), (c, 0.0, d + 0.2)), ((a - 0.2, -6.0, b), (a, 0.0, d)), ((c, -6.0, b), (c + 0.2, 0.0, d))):
                box_aabb("pit", lo, hi, pit)
    else:
        box_aabb("floor", (fx0, -0.2, fz0), (fx1, 0.0, fz1), material(mats["floor"]))
    roof, vault = spec.get("roof"), spec.get("vault")
    eaves = (("west", "east") if roof.get("axis", "z") == "z" else ("north", "south")) if roof else ()
    if vault:   # a barrel vault: the long walls stop at its springing (kit.py)
        eaves = ("west", "east") if vault.get("axis", "z") == "z" else ("north", "south")
        roof = {"eave": vault["spring"]}
        import kit
        kit.vault(spec)
    elif roof:   # an attic: knee walls under the eaves, gables up to the ridge, the roof's timber (kit.py)
        import kit
        kit.roof(spec)
    else:
        box_aabb("ceiling", (x0 - ts["west"], h, z0 - ts["north"]), (x1 + ts["east"], h + 0.2, z1 + ts["south"]), material(mats["ceiling"]))
    beams = spec.get("ceiling_beams")
    if beams:
        wood = material(beams.get("material", "dark_wood"))
        if beams["axis"] == "x":
            z = z0 + beams["spacing"] / 2
            while z < z1:
                box_aabb("beam", (x0, h - 0.22, z - 0.09), (x1, h, z + 0.09), wood)
                z += beams["spacing"]
        else:
            x = x0 + beams["spacing"] / 2
            while x < x1:
                box_aabb("beam", (x - 0.09, h - 0.22, z0), (x + 0.09, h, z1), wood)
                x += beams["spacing"]

    wall_mat = material(mats["wall"])
    wain_key, wain_h = mats.get("wainscot", ""), mats.get("wainscot_height", 0.0)
    for side, wall in wall_segments(spec).items():
        if side in fronts:
            continue
        hs = roof["eave"] if side in eaves else h
        (ax, az), (bx, bz) = wall["line"]
        length = abs(bx - ax) + abs(bz - az)
        indexed = sorted(enumerate(wall["openings"]), key=lambda kv: kv[1]["center"])
        ops = [op for _, op in indexed]
        tw = ts[side]
        # Solid spans between openings (full height), extended past corners.
        cursor = -t
        for k, op in indexed:
            ou0, ou1, ov0, ov1 = _opening_span(op)
            if ou0 > cursor:
                _wall_box(spec, side, cursor, ou0, 0, hs, 0, tw, wall_mat, f"wall_{side}")
            _wall_box(spec, side, ou0, ou1, ov1, hs, 0, tw, wall_mat, f"lintel_{side}")
            if ov0 > 0:
                _wall_box(spec, side, ou0, ou1, 0, ov0, 0, tw, wall_mat, f"sill_{side}")
            cursor = max(cursor, ou1)
            _build_opening(spec, side, op, live=(side, k) in spec.get("_live", set()))
            if (side, k) in spec.get("_stairs", set()):
                import kit
                kit.stair_stub(spec, side, op)
        if cursor < length + t:
            _wall_box(spec, side, cursor, length + t, 0, hs, 0, tw, wall_mat, f"wall_{side}")
        # Wainscot / skirting: thin layer on the interior face, skipping doorways.
        doors = [_opening_span(o) for o in ops if o["kind"] in ("door", "gate") or o.get("sill", 1.0) < 0.05]
        spans, c = [], 0.0
        for du0, du1, _, _ in sorted(doors):
            spans.append((c, du0))
            c = du1
        spans.append((c, length))
        for su0, su1 in spans:
            if su1 - su0 < 0.02:
                continue
            if wain_key and wain_h > 0:
                _wall_box(spec, side, su0, su1, 0, wain_h, -0.025, 0, material(wain_key), "wainscot")
                _wall_box(spec, side, su0, su1, wain_h - 0.03, wain_h + 0.03, -0.045, 0, material("dark_wood"), "rail")
            sk = mats.get("skirting", "dark_wood")
            if sk:
                _wall_box(spec, side, su0, su1, 0, mats.get("skirting_height", 0.14), -0.02, 0, material(sk), "skirting")


def _build_opening(spec, side, op, live=False):
    if op.get("arch"):   # round-headed, steel-framed (kit.py)
        import kit
        kit.arch_opening(spec, side, op)
        return
    u0, u1, v0, v1 = _opening_span(op)
    wood, dark = material("dark_wood"), material("soot")
    if op["kind"] in ("portal", "passage"):   # a plain hole (the tunnel's mouth, a street running on): nothing in it
        return
    if op.get("style") == "grate":   # an iron gate the game hangs: a stone surround, no wood
        _wall_box(spec, side, u0 - 0.1, u1 + 0.1, v1, v1 + 0.3, -0.05, 0.3, material("stone_floor"), "gate_arch")
        for a, b in ((u0 - 0.12, u0), (u1, u1 + 0.12)):
            _wall_box(spec, side, a, b, v0, v1, -0.04, 0.3, material("stone_floor"), "gate_jamb")
        return
    # Interior casing around every opening.
    for (a, b, c, d) in ((u0 - 0.08, u0, v0, v1 + 0.08), (u1, u1 + 0.08, v0, v1 + 0.08), (u0, u1, v1, v1 + 0.08)):
        _wall_box(spec, side, a, b, c, d, -0.03, 0.0, wood, "casing")
    if op["kind"] == "door" and live:
        pass   # the game hangs this leaf itself (it opens): the picture shows the hole and what's beyond
    elif op["kind"] == "door":
        _wall_box(spec, side, u0, u1, v0, v1, 0.06, 0.11, wood, "door_leaf")
        w, hh = u1 - u0, v1 - v0
        for (pu, pv, pw, ph) in ((0.5, 0.72, 0.7, 0.4), (0.5, 0.28, 0.7, 0.36)):
            cu, cv = u0 + w * pu, v0 + hh * pv
            _wall_box(spec, side, cu - w * pw / 2, cu + w * pw / 2, cv - hh * ph / 2, cv + hh * ph / 2,
                      0.04, 0.06, wood, "door_panel")
        _wall_box(spec, side, u1 - 0.13, u1 - 0.08, v0 + 1.0, v0 + 1.06, 0.0, 0.06, material("brass"), "knob")
    elif op["kind"] == "window" and op.get("steel_grid"):   # a black steel-framed glazed wall, panes in a grid
        steel = material({"color": [0.015, 0.015, 0.017], "rough": 0.35, "metal": 0.7, "noise": 0.05})
        _wall_box(spec, side, u0, u1, v0, v1, 0.12, 0.13, material("glass"), "glass")
        cols, rows = op.get("grid", [4, 3])
        for k in range(cols + 1):
            uu = u0 + (u1 - u0) * k / cols
            _wall_box(spec, side, uu - 0.025, uu + 0.025, v0, v1, 0.09, 0.16, steel, "steel")
        for k in range(rows + 1):
            vv = v0 + (v1 - v0) * k / rows
            _wall_box(spec, side, u0, u1, vv - 0.025, vv + 0.025, 0.09, 0.16, steel, "steel")
    elif op["kind"] == "window":
        _wall_box(spec, side, u0, u1, v0, v1, 0.14, 0.15, material("glass"), "glass")
        paint = material("cream")
        _wall_box(spec, side, (u0 + u1) / 2 - 0.03, (u0 + u1) / 2 + 0.03, v0, v1, 0.1, 0.19, paint, "mullion")
        for f in (0.33, 0.66):
            vv = v0 + (v1 - v0) * f
            _wall_box(spec, side, u0, u1, vv - 0.025, vv + 0.025, 0.1, 0.19, paint, "transom")
        _wall_box(spec, side, u0 - 0.05, u1 + 0.05, v0 - 0.04, v0, -0.12, 0.0, wood, "sill_board")
    elif op["kind"] == "gate":
        iron = material("iron")
        u = u0 + 0.06
        while u < u0 + (u1 - u0) * 0.4:
            _wall_box(spec, side, u - 0.015, u + 0.015, v0, v1, 0.1, 0.13, iron, "bar")
            u += 0.17
        _wall_box(spec, side, u0, u0 + (u1 - u0) * 0.42, v1 - 0.12, v1 - 0.08, 0.09, 0.14, iron, "bar_rail")
        _wall_box(spec, side, u0 - 0.1, u1 + 0.1, v1, v1 + 0.3, -0.05, 0.3, material("stone_floor"), "gate_arch")


def build_water(spec):
    w = spec.get("water")
    if not w or spec.get("style") in ("cellar", "deco"):   # (a cellar lays its own)
        return
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    z_far = z0 - 9.0 if spec.get("exterior") == "north_canal" else z0
    z_near = z1 + 9.0 if spec.get("exterior") == "south_canal" else z1
    box_aabb("water", (x0, w["y"] - 0.02, z_far), (x1, w["y"], z_near), material("water"))


def build_exterior(spec, rng):
    """Cheap, atmospheric outside world visible through windows/gates."""
    ext = spec.get("exterior")
    if isinstance(ext, dict):   # the canal and the houses across it (kit.py)
        import kit
        kit.build_exterior(spec, rng)
        return
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    if ext == "south":
        box_aabb("canal", (x0 - 30, -1.4, z1 + 0.5), (x1 + 30, -1.38, z1 + 13), material("water"))
        box_aabb("quay", (x0 - 30, -1.4, z1 + 13), (x1 + 30, 0.0, z1 + 16), material("stone_floor"))
        x = x0 - 24
        while x < x1 + 24:
            w, hgt = rng.uniform(4.5, 6.5), rng.uniform(11, 15)
            zf = z1 + 16
            o = box_aabb("facade", (x, 0, zf), (x + w - 0.05, hgt, zf + 8), material("facade"))
            o.visible_shadow = False
            o2 = box_aabb("gable", (x + w * 0.25, hgt, zf), (x + w * 0.75, hgt + 2.2, zf + 8), material("facade"))
            o2.visible_shadow = False
            for fl in range(1, int(hgt // 3)):
                for k in range(3):
                    if rng.random() < 0.05:
                        wx = x + 0.8 + k * (w - 1.6) / 2
                        win = box_aabb("lit_window", (wx - 0.4, fl * 3 + 0.8, zf - 0.02), (wx + 0.4, fl * 3 + 2.4, zf),
                                       emissive("window", (1.0, 0.55, 0.25), 3.0))
                        win.visible_shadow = False
            x += w
    elif ext == "south_canal":   # the water gate's tunnel out to the canal, to the south
        box_aabb("tunnel_l", (x0 - 0.5, 0, z1), (x0 + 1.2, 2.2, z1 + 9), material("brick"))
        box_aabb("tunnel_r", (x1 - 1.2, 0, z1), (x1 + 0.5, 2.2, z1 + 9), material("brick"))
        box_aabb("tunnel_top", (x0 - 0.5, 1.9, z1), (x1 + 0.5, 2.3, z1 + 9), material("brick"))
        glow = box_aabb("canal_glow", (x0, 0, z1 + 9.0), (x1, 2.2, z1 + 9.2), emissive("canal", (0.2, 0.7, 0.55), 0.6))
        glow.visible_shadow = False
    elif ext == "north_canal":
        box_aabb("tunnel_l", (x0 - 0.5, 0, z0 - 9), (x0 + 1.2, 2.2, z0), material("brick"))
        box_aabb("tunnel_r", (x1 - 1.2, 0, z0 - 9), (x1 + 0.5, 2.2, z0), material("brick"))
        box_aabb("tunnel_top", (x0 - 0.5, 1.9, z0 - 9), (x1 + 0.5, 2.3, z0), material("brick"))
        glow = box_aabb("canal_glow", (x0, 0, z0 - 9.2), (x1, 2.2, z0 - 9.0), emissive("canal", (0.2, 0.7, 0.55), 0.6))
        glow.visible_shadow = False


# ───────────────────────────── prop kit ─────────────────────────────────────
def build_prop(p, room_h):
    t = p["type"]
    import kit
    import street  # noqa: F401  (adds the street kit's props to kit.PROPS)
    import city  # noqa: F401  (and the city kit's)
    import landmarks  # noqa: F401  (the Munttoren, the flower stalls)
    import shops  # noqa: F401  (shop interiors: shelving, counters, the cinema's booth)
    import aftermath  # noqa: F401  (what the evacuation left: luggage, vehicles, sandbags, the aid post)
    import fair  # noqa: F401  (the Dam's funfair: the wheel, the drop tower, the carousel, the stalls)
    import church  # noqa: F401  (the Nieuwe Kerk inside: piers, arcades, the vault, the organ)
    import halls  # noqa: F401  (the Beurs's hall: arcades, the glass roof; the mortuary the army made of it)
    import station  # noqa: F401  (Centraal and the metro: shop units, boards, the trackbed, the canopy)
    import ruin  # noqa: F401  (the catastrophe's: paint on the walls, boards, the dead, the silt)
    import vehicles  # noqa: F401  (cars, vans and trams lofted and smoothed: replaces aftermath's and city's boxes)
    import licensed  # noqa: F401  (licensed models from the ledger: cars, vans, bins, barriers; the "licensed" prop)
    import manor_props  # noqa: F401  (the canal house's furniture)
    import library_props  # noqa: F401  (its library: the wall of books, the map, the aviary)
    import hero_props  # noqa: F401  (what stands close to the lens: scanned wrecks, sandbags, the city's posts)
    import canalboat  # noqa: F401  (the glass canal boat, and what moors it)
    import rondvaart  # noqa: F401  (the last trip: one of them to walk through)
    import tram  # noqa: F401  (the city tram you can see into, and its stop)
    import square  # noqa: F401  (Rembrandtplein: the police car, the crowd barriers, neon shapes, a birthday)
    import reclame  # noqa: F401  (its neon names, its strings of bulbs, its awnings, the club with the great screen)
    import kuil  # noqa: F401  (the street fallen into the garage under it)
    import premiere  # noqa: F401  (the red carpet, its ropes, searchlights and photographers)
    import deco  # noqa: F401  (the cinema lobby's bar, booth, padded doors, cloakroom)
    import apotheek  # noqa: F401  (the chemist's wall of drawers, its counter and cases)
    import heli  # noqa: F401  (the helicopter that came for the people up the Munttoren)
    import klok  # noqa: F401  (the tower's great bell, and the paving it went through)
    import bloemen  # noqa: F401  (the flower market: tulips, its glasshouses, the dead laid out under them)
    import museum  # noqa: F401  (the Allard Pierson, its crates and trolleys, and the canal its boat went down in)
    import grand  # noqa: F401  (a grand hotel's columns, and what fell off its ceiling)
    import hotel  # noqa: F401  (the Keizerskroon's lobby: its fallen chandelier, keys, cage lift, barricaded stairs)
    import warenhuis  # noqa: F401  (department store de Zwerm: its escalators, its perfume, the guards' screens)
    import beveiliging  # noqa: F401  (its guards' room: the chair, the cabinet, the pipes)
    import steeg  # noqa: F401  (behind the restaurants: a kitchen's back door)
    import kerstboom  # noqa: F401  (the Dam's Christmas tree, washed round the corner)
    import rolluik  # noqa: F401  (roller shutters; fairy lights that came down)
    import draaiorgel  # noqa: F401  (the Kalverstraat's street organ, and its music on the water)
    import winkels  # noqa: F401  (the small shops: the jeweller's vault, the gunsmith's trophies, the chemist's gaper, clogs, the exchange)
    import metro  # noqa: F401  (the metro's mouth, full of lit water; umbrellas; the wall of the missing; concrete and wire)
    import centraal  # noqa: F401  (Centraal Station: its front, the wave of bicycles, its hall and trains)
    import lijn52  # noqa: F401  (metro line 52: its trains)
    import stationshal  # noqa: F401  (the hall's walls)
    import noord  # noqa: F401  (Station Noord: the made-up beds, the still water)
    import zakelijk  # noqa: F401  (a plain public room's dead tube lights)
    import bureau  # noqa: F401  (the police post: its counter, the barred gate and the cells, the armoury cage)
    import badhuis  # noqa: F401  (the bathroom under the roof: the full bath, the geyser, wet feet)
    import hotelbar  # noqa: F401  (the Hotel de IJ's bar: its counter and bottles, the floor of filled glasses)
    import kerk  # noqa: F401  (the church: its screen, organ and pulpit, the camp beds)
    import metrohal  # noqa: F401  (the metro's ticket hall: escalators into lit water, its gates and machines)
    import damplein  # noqa: F401  (the Dam: the palace, the Nieuwe Kerk's front, the National Monument)
    import beurspand  # noqa: F401  (Damrak: the exchange and its tower, the cold truck)
    import beurszaal  # noqa: F401  (the exchange's hall, its dead)
    import waterkant  # noqa: F401  (who stands at the windows over the water)
    import photos  # noqa: F401  (photographs on cards: the stock on shelves, walls of bottles, tulips)
    import wrack  # noqa: F401  (what floats)
    kit.PROPS.update(wrack.PROPS)
    kit.PROPS.update(hero_props.PROPS)   # (whatever was imported first, these replace the older kits' by the same names)
    if t in kit.PROPS:   # the detailed kit: sofas, kasten, the marble mantel, models...
        return kit.build_prop(p, room_h)
    size = p.get("size", [0.45, 0.95, 0.45])
    w, h, d = size
    yaw, tip = p.get("yaw", 0.0), 0.0
    pos = list(p["pos"])
    if p.get("tipped"):  # lying on its side, centred on the footprint
        tip = 90.0
        cw, ch = 0.45, 0.95
        yr = math.radians(yaw)
        off = (-ch / 2, cw / 2)  # local x shift, lift
        pos = [pos[0] + off[0] * math.cos(yr), pos[1] + off[1], pos[2] - off[0] * math.sin(yr)]
        w, h, d = cw, ch, 0.45
    root = empty_at(f"prop_{t}", pos, yaw, tip)
    wood, dark = material("dark_wood"), material("soot")
    if t == "table":
        part(root, "top", (0, h - 0.02, 0), (w, 0.04, d), wood)
        part(root, "apron", (0, h - 0.1, 0), (w - 0.1, 0.12, d - 0.1), wood)
        for sx in (-1, 1):
            for sz in (-1, 1):
                part(root, "leg", (sx * (w / 2 - 0.06), (h - 0.04) / 2, sz * (d / 2 - 0.06)), (0.07, h - 0.04, 0.07), wood)
    elif t == "chair":
        part(root, "seat", (0, 0.46, 0), (w, 0.045, d), material("rug"))
        for sx in (-1, 1):
            for sz in (-1, 1):
                part(root, "leg", (sx * (w / 2 - 0.03), 0.22, sz * (d / 2 - 0.03)), (0.04, 0.44, 0.04), wood)
            part(root, "post", (sx * (w / 2 - 0.03), 0.72, -d / 2 + 0.03), (0.045, 0.5, 0.045), wood)
        part(root, "back", (0, 0.78, -d / 2 + 0.03), (w - 0.06, 0.3, 0.025), wood)
    elif t in ("cabinet", "side_table", "desk"):
        body_h = h - (0.2 if t == "cabinet" else 0.04)
        if t == "cabinet":
            part(root, "plinth", (0, 0.05, 0), (w + 0.04, 0.1, d + 0.04), wood)
            part(root, "body", (0, 0.1 + body_h / 2 - 0.05, 0), (w, body_h - 0.1, d), wood)
            part(root, "cornice", (0, h - 0.08, 0), (w + 0.12, 0.16, d + 0.1), wood)
            for sx in (-1, 1):
                part(root, "panel", (sx * w / 4, h * 0.46, d / 2 + 0.01), (w / 2 - 0.14, h * 0.62, 0.02), dark)
                part(root, "knob", (sx * 0.06, h * 0.46, d / 2 + 0.03), (0.03, 0.03, 0.03), material("brass"))
        else:
            part(root, "top", (0, h - 0.02, 0), (w, 0.04, d), wood)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    part(root, "leg", (sx * (w / 2 - 0.04), (h - 0.04) / 2, sz * (d / 2 - 0.04)), (0.05, h - 0.04, 0.05), wood)
            part(root, "drawer", (0, h - 0.12, d / 2 - 0.02), (w - 0.1, 0.12, 0.03), wood)
            if t == "desk":
                part(root, "drawers", (w / 2 - 0.22, (h - 0.04) / 2, 0), (0.4, h - 0.04, d - 0.04), wood)
            if p.get("typewriter"):
                tw = material("typewriter")
                part(root, "tw_body", (-0.1, h + 0.06, 0.02), (0.38, 0.12, 0.3), tw)
                part(root, "tw_carriage", (-0.1, h + 0.14, -0.08), (0.46, 0.05, 0.07), tw)
                part(root, "tw_paper", (-0.1, h + 0.24, -0.1), (0.21, 0.18, 0.004), material("paper"))
                part(root, "lamp_base", (0.4, h + 0.015, -0.1), (0.14, 0.03, 0.1), material("brass"))
                part(root, "lamp_stem", (0.4, h + 0.17, -0.12), (0.02, 0.3, 0.02), material("brass"))
                part(root, "lamp_shade", (0.4, h + 0.34, -0.05), (0.3, 0.08, 0.13), material("lampshade"))
    elif t == "fireplace":
        stone = material("marble_white")
        part(root, "hearth", (0, 0.025, 0.1), (w + 0.2, 0.05, d + 0.3), stone)
        for sx in (-1, 1):
            part(root, "jamb", (sx * (w / 2 - 0.13), (h - 0.1) / 2, 0), (0.26, h - 0.1, d), stone)
        part(root, "lintel", (0, h - 0.28, 0), (w - 0.5, 0.36, d), stone)
        part(root, "mantel", (0, h - 0.04, 0.03), (w + 0.16, 0.08, d + 0.12), stone)
        part(root, "firebox", (0, (h - 0.46) / 2, -d / 2 + 0.03), (w - 0.5, h - 0.46, 0.05), dark)
        part(root, "embers", (0, 0.08, -0.05), (0.45, 0.05, 0.2), emissive("embers", (1.0, 0.25, 0.05), 4.0))
        part(root, "grate", (0, 0.15, 0.0), (0.6, 0.04, 0.25), material("iron"))
    elif t == "stairs":
        n = max(3, round(h / 0.225))
        run = d / n
        for i in range(n):
            top = (i + 1) * h / n
            zc = d / 2 - (i + 0.5) * run
            part(root, "step", (0, top / 2, zc), (w, top, run), wood)
            part(root, "nosing", (0, top - 0.015, zc + run / 2), (w + 0.02, 0.03, 0.04), wood)
        ang = math.degrees(math.atan2(h, d))
        L = math.hypot(h, d)
        part(root, "handrail", (-w / 2 + 0.03, h / 2 + 0.9, 0), (0.05, 0.05, L), wood, rot_x_deg=ang)
        part(root, "stringer", (-w / 2 - 0.02, h / 2, 0), (0.04, 0.3, L), wood, rot_x_deg=ang)
        for i in range(0, n, 2):
            top = (i + 1) * h / n
            part(root, "baluster", (-w / 2 + 0.03, top + 0.45, d / 2 - (i + 0.5) * run), (0.03, 0.9, 0.03), wood)
    elif t == "clock":
        part(root, "case", (0, (h - 0.35) / 2, 0), (w * 0.85, h - 0.35, d * 0.85), wood)
        part(root, "hood", (0, h - 0.18, 0), (w, 0.36, d), wood)
        part(root, "dial", (0, h - 0.19, d / 2 + 0.005), (w * 0.62, w * 0.62, 0.01), material("cream"))
        part(root, "window", (0, h * 0.45, d * 0.43), (w * 0.35, h * 0.3, 0.01), material("glass"))
    elif t == "vase":
        cyl(root, "vase", (0, 0.13, 0), 0.07, 0.26, material("delft_tiles"), r_top=0.045)
    elif t == "coat_rack":
        cyl(root, "pole", (0, h / 2, 0), 0.025, h, wood)
        cyl(root, "base", (0, 0.03, 0), 0.2, 0.06, wood)
        part(root, "coat", (0.05, h - 0.55, 0.04), (0.42, 0.9, 0.2), material("coat"))
    elif t == "painting":
        part(root, "canvas", (0, 0, 0), (w - 0.1, h - 0.1, d * 0.5), material("painting"))
        gold = material("brass")
        for (cx, cy, sw, sh) in ((0, h / 2 - 0.04, w, 0.08), (0, -h / 2 + 0.04, w, 0.08),
                                 (w / 2 - 0.04, 0, 0.08, h), (-w / 2 + 0.04, 0, 0.08, h)):
            part(root, "frame", (cx, cy, 0.01), (sw, sh, d), gold)
    elif t == "pendant_lamp":
        cord = room_h - pos[1]
        part(root, "cord", (0, cord / 2, 0), (0.012, cord, 0.012), material("soot"))
        cyl(root, "shade", (0, 0.1, 0), 0.24, 0.16, material("brass"), r_top=0.05)
        cyl(root, "bulb", (0, 0.0, 0), 0.04, 0.07, emissive("bulb", (1.0, 0.6, 0.3), 12.0))
    elif t == "rug":
        part(root, "rug", (0, 0.004, 0), (w, 0.008, d), material(p.get("material", "rug")))
    elif t == "paper":
        part(root, "paper", (0, 0.001, 0), (0.21, 0.002, 0.297), material("paper"))
    elif t == "candle":
        cyl(root, "holder", (0, 0.01, 0), 0.05, 0.02, material("brass"))
        cyl(root, "candle", (0, 0.09, 0), 0.018, 0.14, material("wax"))
        cyl(root, "flame", (0, 0.18, 0), 0.008, 0.035, emissive("flame", (1.0, 0.5, 0.15), 30.0), r_top=0.001)
    elif t == "curtain":
        for i in range(4):
            part(root, "fold", (-w / 2 + (i + 0.5) * w / 4, h / 2, 0.03 * (i % 2)), (w / 4 + 0.01, h, d * 0.6), material("velvet"))
    elif t == "pillar":
        part(root, "pillar", (0, h / 2, 0), (w, h, d), material("brick"))
    elif t == "wine_rack":
        for sx in (-1, 0, 1):
            part(root, "upright", (sx * (w / 2 - 0.03), h / 2, 0), (0.05, h, d), wood)
        for row in range(4):
            y = 0.25 + row * (h - 0.3) / 3.5
            part(root, "shelf", (0, y - 0.07, 0), (w, 0.03, d), wood)
            for k in range(7):
                cyl(root, "bottle", (-w / 2 + 0.15 + k * (w - 0.3) / 6, y + 0.02, 0.0), 0.04, d * 0.9,
                    material("bottle"), horizontal=True)
    elif t == "barrel":
        cyl(root, "barrel", (0, h / 2, 0), w / 2 * 0.9, h, wood)
        for y in (0.15, h - 0.15):
            cyl(root, "hoop", (0, y, 0), w / 2 * 0.93, 0.05, material("iron"))
    elif t == "crate":
        part(root, "crate", (0, h / 2, 0), (w, h, d), wood)
        for y in (0.2, 0.5):
            part(root, "slat", (0, h * y + 0.05, d / 2 + 0.01), (w, 0.08, 0.02), material("plaster_raw"))
    return root
