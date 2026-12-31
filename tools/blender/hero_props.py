# damned_waters/tools/blender/hero_props.py
# Purpose: the things that stand close to the lens in a street, at the standard of the rooms: scanned
# wrecks, an ambulance in Dutch colours, the dead wrapped and roped, burlap sandbags with their seams, a site
# light tower, a barge, and Amsterdam's own cast-iron posts; every one of them wet from the rain, muddy to
# the waterline, and with any maker's badge under a slap of mud.
#   {"type": "hero", "name": "wreck_blue", "pos": .., "yaw": .., "roll": .., "pitch": .., "size": [w, h, d]}
# The models are the ledger's (tools/assets/models.json, "full": true), unpacked by hero_slim.py. Also here:
# "bollard", "sandbags" and "light_tower" made afresh (they replace the older kits' by the same names).
#
# ELI5: a clay toy and a real car have the same outline. What tells them apart is everything that happened
# to the real one, so that's what this file is about.
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

import builders
import kit
import manor
import manor_props
from manor_mats import Net

REPO = Path(__file__).resolve().parents[2]
CACHE = REPO / "pipeline_out" / "assets" / "sketchfab"
KEYS = {"koningin": "ruiter", "wreck_wagon": "wreck_pair", "wreck_white": "wreck_pair", "ambulance": "ambulance_vito", **{f"pop_{q}": "mannequins" for q in ("v1", "v2", "v3", "v4", "v5", "m1", "m2", "m3", "m4", "m5", "m6", "m7")}, **{f"hang_{i}": "mannequins" for i in range(1, 14)}}
# where a badge or a plate would show (in the thing's own metres: nose +x, up +z), and how big a slap of mud
MUD_ON = {"truck_cargo": [(0.5, 0.05, 2.03, 0.3)], "wreck_blue": [(1.7, 0.0, 0.76, 0.17), (-1.8, -0.45, 1.08, 0.2), (-1.8, -0.64, 0.95, 0.15), (-1.88, -0.12, 0.86, 0.15), (-1.88, 0.05, 0.6, 0.3)], "wreck_wagon": [(2.0, 0.0, 0.62, 0.2), (-2.0, 0.0, 0.7, 0.34)],
          "politie_v70": [(2.3, 0.0, 0.62, 0.17), (-2.3, 0.0, 0.8, 0.3)],
          "wreck_white": [(1.9, 0.0, 0.6, 0.2), (-1.9, 0.3, 0.8, 0.45), (-1.9, -0.4, 0.8, 0.45)], "ambulance": [(-2.62, 0.0, 0.62, 0.3)]}
# carved stone: how dark its hollows and how light its faces are in the scan's own picture
MARBLE = {"caryatid": (0.03, 0.15), "gladiator": (0.08, 0.5), "marble_lion": (0.02, 0.26), "thoth_pillar": (0.2, 0.7), "marble_prince": (0.18, 0.44)}
INDOORS = {"writing_desk", "typewriter", "bankers_lamp", "koffer_leer", "fauteuil", "clubstoel", "chesterfield", "zuil_goud", "kassa_oud", "cctv_monitor", "keuken", *(k for k in KEYS if k.startswith(("pop_", "hang_")))}      # (no rain on these: only the flood's mark, if they stood in it)
_LIB = {}


# ── What the rain and the canal did to them ──────────────────────────────────────
def beads(n, base=None, strength=0.16):
    """Rain on it: beads standing on the flats, runs down the sides, as a bump; and how wet it is (0..1)."""
    up = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(n.N, up.inputs[0])
    flat = n.ss(up.outputs["Z"], 0.25, 0.8)
    drops = n.ss(n.noise(230.0, 1.0), 0.6, 0.7)
    runs = n.mul(n.ss(n.noise(90.0, 2.0, stretch=(1, 1, 0.05)), 0.58, 0.7), n.sub(1.0, flat))
    h = n.add(n.mul(drops, n.add(0.35, n.mul(flat, 0.65))), n.mul(runs, 0.6))
    wet = n.add(0.35, n.add(n.mul(flat, 0.4), n.mul(n.ss(n.noise(2.2, 4.0), 0.4, 0.65), 0.35)))
    return n.bump(h, strength, 0.0012, base), wet


def reclothe(m, name):
    """The silk on a scanned chair dyed to the house's own colour, its gilt left alone."""
    b = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None)
    if name != "fauteuil" or b is None or not b.inputs["Base Color"].is_linked:
        return
    n = Net(m.node_tree)
    col = b.inputs["Base Color"].links[0].from_socket
    s = n.node("ShaderNodeSeparateColor")
    n.nt.links.new(col, s.inputs["Color"])
    silk = n.ss(n.sub(s.outputs["Blue"], s.outputs["Red"]), 0.01, 0.06)
    n.put(n.mix(col, n.mix(n.grey(col), (0.62, 0.075, 0.06), 1.0, "MULTIPLY"), silk), b.inputs["Base Color"])


def stood(m):
    """One of its own materials, after a night in the house: dark and swollen up to where the water stood,
    with the tide's pale line on it."""
    b = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None)
    f = builders.FLOOD
    if b is None or f <= 0:
        return
    n = Net(m.node_tree)
    src = lambda s: (b.inputs[s].links[0].from_socket if b.inputs[s].is_linked else b.inputs[s].default_value)
    wet = n.flooded(f, 0.05, 0.012)
    col, rough = src("Base Color"), src("Roughness")
    col = tuple(col[:3]) if not hasattr(col, "node") else col
    line = n.mul(wet, n.sub(1.0, n.flooded(f - 0.02, 0.05, 0.012)))
    col = n.mix(col, (0.42, 0.39, 0.35), wet, "MULTIPLY")
    n.put(n.mix(col, (0.2, 0.18, 0.14), n.mul(line, n.ss(n.noise(9.0, 4.0), 0.4, 0.7))), b.inputs["Base Color"])
    n.put(n.add(rough, n.mul(wet, 0.12)), b.inputs["Roughness"])


def lit(m):
    """A scan can come "unlit": its picture glowing by itself, deaf to every lamp and all the weather below (the cars did:
    toys in the street). Give it a surface to be lit by, with the same picture on it."""
    nt = m.node_tree
    if any(q.type == "BSDF_PRINCIPLED" for q in nt.nodes):
        return
    t = next((q for q in nt.nodes if q.type == "TEX_IMAGE" and q.image), None)
    out = next((q for q in nt.nodes if q.type == "OUTPUT_MATERIAL"), None)
    if t is None or out is None:
        return
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    b.inputs["Roughness"].default_value = 0.6


def finish(m, name):
    """One of its own materials, given the night: the scan's daylight taken down, rain, mud on the badges."""
    lit(m)
    nt = m.node_tree
    b = next((q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        return
    n = Net(nt)
    low = m.name.lower()
    src = lambda s: (b.inputs[s].links[0].from_socket if b.inputs[s].is_linked else None)
    col = src("Base Color") or tuple(b.inputs["Base Color"].default_value[:3])
    normal = src("Normal")
    scan = name.startswith("wreck") or name in ("truck_cargo", "politie_v70") or name.startswith("puin")
    wear = {"grime": 0.5, "streaks": 0.3, "silt": 0.45, "rust": 0.0, "bevel": 0.0, "crust": 0.35}
    if scan:   # (a scan has its daylight baked in: take the lit side down, keep the dirt)
        g = n.node("ShaderNodeGamma")
        n.put(col, g.inputs["Color"])
        g.inputs["Gamma"].default_value = 1.18
        dim = {"puin_beton": 0.36, "puin_steen": 0.62, "puin_brok": 0.4, "politie_v70": 0.8, "wreck_white": 0.27, "truck_cargo": 0.26, "wreck_wagon": 0.42, "wreck_blue": 0.7}.get(name, 0.78)
        col = n.mix(g.outputs["Color"], (dim, dim, dim * 1.02), 1.0, "MULTIPLY")
        grey = n.node("ShaderNodeRGBToBW")
        n.nt.links.new(col, grey.inputs[0])
        col = n.mix(col, grey.outputs[0], {"wreck_blue": 0.55, "wreck_wagon": 0.3}.get(name, 0.0))      # (its paint gone dull)
        film = n.mul(n.ss(n.noise(2.6, 7.0, rough=0.62), 0.42, 0.68), {"wreck_white": 0.8, "politie_v70": 0.34}.get(name, 0.72))        # canal mud dried and wetted again
        col = n.mix(col, (0.055, 0.043, 0.029), film)
        lum = n.grey(col)
        rough = n.add(0.26, n.mul(n.ss(lum, 0.06, 0.3), 0.2))
        n.put(0.45, b.inputs["Coat Weight"])
    elif name == "corpse_bag":
        if "rope" in low:
            col = n.mix(col, (0.62, 0.55, 0.42), 1.0, "MULTIPLY")
            rough = 0.75
        else:   # builder's film, pulled tight: thin, creased, shining where it's stretched
            crease = n.math("ABSOLUTE", n.sub(n.noise(9.0, 6.0, rough=0.62), 0.5))
            fine = n.math("ABSOLUTE", n.sub(n.noise(34.0, 5.0, rough=0.6), 0.5))
            normal = n.bump(n.add(n.mul(n.ss(crease, 0.09, 0.0), 1.0), n.mul(n.ss(fine, 0.07, 0.0), 0.4)), 0.8, 0.006, normal)
            col = n.mix((0.008, 0.008, 0.009), (0.03, 0.031, 0.034), n.ss(n.noise(3.0, 5.0), 0.4, 0.7))
            mud = n.mul(n.ss(n.noise(4.5, 7.0, rough=0.66), 0.52, 0.66), n.ss(n.noise(40.0, 5.0), 0.3, 0.6))
            col = n.mix(col, (0.075, 0.058, 0.038), n.mul(mud, 0.8))
            rough = n.add(n.add(0.16, n.mul(n.noise(12.0, 5.0), 0.16)), n.mul(mud, 0.45))
            n.put(0.0, b.inputs["Metallic"])
            n.put(0.5, b.inputs["Coat Weight"])
        wear.update(silt=0.0, grime=0.0)
    elif name == "ambulance" and low.startswith("body"):
        col, rough = livery(n), 0.24
        n.put(0.0, b.inputs["Metallic"])
        n.put(0.8, b.inputs["Coat Weight"])
        n.put(0.05, b.inputs["Coat Roughness"])
        filth = n.mul(n.ss(n.noise(1.7, 8.0, rough=0.64), 0.36, 0.62), n.ss(n.z, 2.6, 0.5))      # driven through the canal to get here
        col = n.mix(n.mix(col, (0.45, 0.42, 0.38), 1.0, "MULTIPLY"), (0.05, 0.04, 0.027), n.mul(filth, 0.92))
        rough = n.add(0.24, n.mul(filth, 0.45))
        wear.update(grime=1.5, streaks=1.3)
    elif name == "politieauto" and "glass" not in low and "chrome" not in low:
        filth = n.math("MAXIMUM", n.ss(n.noise(5.5, 12.0, stretch=(1, 1, 0.6), rough=0.72), 0.5, 0.6), n.mul(n.ss(n.noise(38.0, 6.0, rough=0.7), 0.55, 0.62), 0.8))      # it came through the canals too, and then down a hole
        col = n.mix(n.mix(col, (0.62, 0.6, 0.56), 1.0, "MULTIPLY"), (0.052, 0.042, 0.029), n.mul(filth, 0.93))
        rough = n.add(0.22, n.mul(filth, 0.4))
        wear.update(grime=1.4, streaks=1.2, silt=0.7)
    elif name == "showcar":            # black lacquer and chrome, polished that afternoon; then the river came up the street
        plain = lambda v: v if hasattr(v, "node") else v
        filth = n.math("MAXIMUM", n.mul(n.ss(n.noise(4.6, 11.0, stretch=(1, 1, 0.5), rough=0.7), 0.5, 0.62), n.ss(n.z, 1.25, 0.35)), n.ss(n.z, 0.62, 0.42))
        rough = n.mul(plain(src("Roughness") or b.inputs["Roughness"].default_value), 0.7)
        if low.startswith("main_bulb"):
            b.inputs["Emission Color"].default_value = (1.0, 0.72, 0.4, 1.0)
            b.inputs["Emission Strength"].default_value = 60.0
            filth = 0.0
        if any(q in low for q in ("body", "door", "arms_1")) and "chrom" not in low:
            col = n.mix(col, (0.006, 0.0065, 0.008), 0.6)
            n.put(1.0, b.inputs["Coat Weight"])
            n.put(0.03, b.inputs["Coat Roughness"])
        col = n.mix(col, (0.05, 0.04, 0.027), n.mul(filth, 0.9))
        rough = n.add(rough, n.mul(filth, 0.4))
        wear.update(grime=0.8, streaks=0.9, silt=0.7)
    elif name == "sandbags_burlap":
        g = n.grey(col)
        jute = n.node("ShaderNodeCombineColor")
        for i, v in enumerate((1.75, 1.55, 1.18)):
            n.put(n.mul(g, v), jute.inputs[i])
        col = n.mix(jute.outputs[0], col, 0.35)          # (sun-bleached jute, not terracotta)
        col = n.mix(col, (0.62, 0.6, 0.56), n.mul(n.ss(n.noise(2.6, 4.0), 0.4, 0.62), 0.8), "MULTIPLY")      # soaked in patches
        rough = 0.9
        wear.update(silt=0.7, grime=0.8)
    elif name in MARBLE:               # old marble in the rain: it shines, its hollows hold two thousand years, and dirt has run down it since last night
        dark, light = MARBLE[name]
        g = n.ss(n.grey(col), dark, light)
        cloud = n.noise(3.4, 6.0)
        col = n.mix(n.mix((0.13, 0.1, 0.066), (0.52, 0.475, 0.39), g), n.mix((0.2, 0.18, 0.145), (0.66, 0.63, 0.55), g), cloud)
        up = n.node("ShaderNodeSeparateXYZ")
        n.nt.links.new(n.N, up.inputs[0])
        run = n.mul(n.ss(n.noise(11.0, 7.0, stretch=(1, 1, 0.07), rough=0.64), 0.5, 0.62), n.ss(up.outputs["Z"], 0.6, -0.1))
        col = n.mix(col, (0.075, 0.066, 0.05), n.mul(run, 0.62))
        rough = n.add(0.3, n.mul(n.sub(1.0, g), 0.35))
        n.put(0.0, b.inputs["Metallic"])
        n.put(0.12, b.inputs["Subsurface Weight"])
        b.inputs["Subsurface Radius"].default_value, b.inputs["Subsurface Scale"].default_value = (0.02, 0.016, 0.011), 1.0
        wear.update(silt=0.55, grime=0.35, streaks=0.3)
    elif name.startswith("mummiekist") or name in ("zuilkrater", "wachtamfoor"):      # painted wood under old varnish; painted clay; plain clay
        k = {"zuilkrater": (1.25, 0.2), "wachtamfoor": (0.9, 0.5)}.get(name, (0.86, 0.5))
        col = n.mix(col, (k[0],) * 3, 1.0, "MULTIPLY")
        rough = k[1]
        n.put(0.0, b.inputs["Metallic"])
        n.put({"wachtamfoor": 0.1, "zuilkrater": 0.5}.get(name, 0.22), b.inputs["Coat Weight"])
        n.put(0.2, b.inputs["Coat Roughness"])
        wear.update(silt=0.35, grime=0.6, streaks=0.3)
    elif name in ("statue_scholar", "statue_painter", "koningin"):     # a hundred and fifty years of rain: brown where hands and water polish it, green where it stands
        g = n.ss(n.grey(col), 0.05, 0.42)
        up = n.node("ShaderNodeSeparateXYZ")
        n.nt.links.new(n.N, up.inputs[0])
        run = n.ss(n.noise(5.0, 6.0, stretch=(1, 1, 0.16), rough=0.62), 0.42, 0.62)
        green = n.math("MAXIMUM", n.mul(n.ss(up.outputs["Z"], -0.1, 0.5), 0.95), n.add(0.25, n.mul(run, 0.6)))
        col = n.mix(n.mix((0.018, 0.013, 0.008), (0.105, 0.07, 0.036), g), n.mix((0.035, 0.07, 0.056), (0.17, 0.29, 0.23), g), green)
        rough = n.add(0.34, n.mul(green, 0.36))
        n.put(n.mul(n.sub(1.0, green), 0.85), b.inputs["Metallic"])
        wear.update(silt=0.0, grime=0.3, streaks=0.3)
    elif name == "paraplu":            # black nylon, beaded with rain, thin enough to let a lamp through
        g = n.grey(col)
        col = n.mix(col, (0.012, 0.013, 0.016), n.ss(g, 0.2, 0.05))
        rough = 0.42
        n.put(0.0, b.inputs["Metallic"])
        wear.update(silt=0.2, grime=0.3)
    elif name == "herenschoen":        # black once, and soaked
        col = n.mix(col, (0.2, 0.17, 0.16), 1.0, "MULTIPLY")
        rough = 0.34
        n.put(0.0, b.inputs["Metallic"])
        wear.update(silt=0.5, grime=0.6)
    elif name == "life_vest":          # orange nylon, however the scan's was dyed: its dark straps stay dark
        sep = n.node("ShaderNodeSeparateColor")
        n.put(col, sep.inputs[0])
        dye = n.ss(n.sub(sep.outputs[2], sep.outputs[0]), 0.04, 0.2)
        weave = n.mul(n.noise(420.0, 2.0), n.noise(7.0, 4.0))
        col = n.mix(col, n.mix((0.42, 0.075, 0.008), (0.72, 0.16, 0.018), weave), dye)
        rough = 0.62
        n.put(0.0, b.inputs["Metallic"])
        normal = n.bump(weave, 0.3, 0.001, normal)
    elif name == "patio_heater":
        rough = n.mul(src("Roughness") or b.inputs["Roughness"].default_value, 0.75)
        if low.startswith("translucent_glass_gray_"):     # its flame, standing in the glass: white at the foot, orange, then nothing much
            fl = n.add(n.mul(n.sub(n.z, 0.75), 0.72), n.mul(n.sub(n.noise(14.0, 4.0, stretch=(1, 1, 0.3)), 0.5), 0.5))
            n.put(n.mix(n.mix((1.0, 0.42, 0.1), (1.0, 0.16, 0.02), n.ss(fl, 0.05, 0.5)), (0.2, 0.01, 0.0), n.ss(fl, 0.45, 0.95)), b.inputs["Emission Color"])
            n.put(n.mul(n.ss(fl, 1.0, 0.1), 16.0), b.inputs["Emission Strength"])
            col = (0.02, 0.01, 0.01)
    elif name == "parasol" and "fabric" in low:      # canvas the colour of old bottles, soaked, darker down its seams
        col = n.mix(n.mix((0.012, 0.03, 0.02), (0.03, 0.062, 0.04), n.noise(2.6, 5.0)), n.grey(col), 0.06)
        rough = n.add(0.7, n.mul(n.noise(3.0, 4.0), 0.25))
        n.put(0.0, b.inputs["Metallic"])
        n.put(0.2, b.inputs["Specular IOR Level"])
    else:
        if name == "light_tower_site":
            n.put(n.mix(col, (0.66, 0.6, 0.5), 1.0, "MULTIPLY"), b.inputs["Base Color"])
            col = src("Base Color")
            b.inputs["Emission Strength"].default_value = 45.0
        rough = src("Roughness") or b.inputs["Roughness"].default_value
        rough = n.mul(rough, 0.75)
        wear.update(grime=0.9, streaks=0.5)
    marks = MUD_ON.get(name, [])
    if marks:
        tc = n.node("ShaderNodeTexCoord")
        mud = 0.0
        for x, y, z, r in marks:
            d = n.node("ShaderNodeVectorMath", operation="DISTANCE")
            n.nt.links.new(tc.outputs["Object"], d.inputs[0])
            d.inputs[1].default_value = (x, y, z)
            q = n.add(d.outputs["Value"], n.mul(n.sub(n.noise(13.0, 6.0), 0.5), r * 1.1))
            mud = n.math("MAXIMUM", n.ss(q, r, r * 0.78), mud, True)
        col = n.mix(col, (0.07, 0.054, 0.036), n.mul(mud, 0.97))
        rough = n.add(n.mul(rough, n.sub(1.0, mud)), n.mul(mud, 0.55))
    cloth = name == "sandbags_burlap" or "rope" in low or "interior" in low
    if not cloth:
        normal, wet = beads(n, normal)
        rough = n.mul(rough, n.sub(1.0, n.mul(wet, 0.45)))
    n.put(col, b.inputs["Base Color"])
    n.put(rough, b.inputs["Roughness"])
    if normal is not None:
        n.nt.links.new(normal, b.inputs["Normal"])
    builders.weather(m, wear)


def livery(n):
    """A Dutch ambulance: signal yellow, a band of slanted red and blue along its sides, chevrons at the back,
    its one word in blue."""
    L, H = 5.35, 2.51
    tc = n.node("ShaderNodeTexCoord")
    p, q = n.node("ShaderNodeSeparateXYZ"), n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["Object"], p.inputs[0])
    n.nt.links.new(tc.outputs["Normal"], q.inputs[0])
    x, y, z, side = p.outputs["X"], p.outputs["Y"], p.outputs["Z"], n.math("SIGN", q.outputs["Y"])
    across = n.ss(n.math("ABSOLUTE", q.outputs["Y"]), 0.45, 0.6)
    yellow = n.mix((0.5, 0.335, 0.014), (0.6, 0.41, 0.02), n.noise(1.4, 4.0))
    c = n.node("ShaderNodeCombineXYZ")       # the side drawn flat (u to the reader's right, whichever side he's on)
    n.put(n.add(0.5, n.mul(n.mul(n.add(x, 0.62), -1.0 / L), side)), c.inputs[0])
    n.put(n.mul(z, 1.0 / H), c.inputs[1])
    side_art = n.image(REPO / "pipeline_out" / "assets" / "dutch" / "ambulance.png", c.outputs[0], ext="EXTEND")
    col = n.mix(yellow, side_art, across)
    bars = n.math("FRACT", n.mul(n.add(n.math("ABSOLUTE", y), z), 2.4))
    rear = n.ss(q.outputs["X"], -0.55, -0.7)
    col = n.mix(col, n.mix((0.5, 0.012, 0.01), (0.62, 0.42, 0.012), n.ss(bars, 0.48, 0.52)), n.mul(rear, n.mul(n.ss(z, 0.55, 0.57), n.ss(z, 1.5, 1.48))))
    return col


# ── Placing them ─────────────────────────────────────────────────────────────────
def library(name):
    if name not in _LIB:
        f = CACHE / KEYS.get(name, name) / f"{name}.blend"
        if not f.exists():
            raise FileNotFoundError(f"{f}: fetch it (tools/assets/sketchfab.py fetch {KEYS.get(name, name)}), then unpack it (tools/blender/hero_slim.py)")
        with bpy.data.libraries.load(str(f)) as (src, dst):
            dst.objects = [name]
        ob = dst.objects[0]
        ob.hide_render = ob.hide_viewport = True      # (the source; what stands in the picture are its copies)
        import combino
        glass = combino._glass("hero_glass", (0.1, 0.115, 0.12), 0.35)
        for s in ob.material_slots:
            if s.material is None:
                continue
            if name == "ambulance" and s.material.name.lower().startswith("glass") and "girofar" not in s.material.name.lower() and "top" not in s.material.name.lower():
                s.material = glass
            elif name in INDOORS:
                reclothe(s.material, name)
                stood(s.material)
            else:
                finish(s.material, name)
        _LIB[name] = ob
    return _LIB[name]


def place(root, name, data=None, at=(0, 0, 0), yaw=0.0, roll=0.0, pitch=0.0, scale=1.0):
    """The thing under root, its nose along the root's +x, standing on the root's floor."""
    src = library(name)
    ob = bpy.data.objects.new(name, data or src.data)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    ob.location = (at[0], -at[2], at[1])
    ob.rotation_euler = (math.radians(roll), math.radians(pitch), math.radians(yaw))
    ob.scale = (scale,) * 3
    return ob


def hero(root, p, w, h, d):
    place(root, p["name"], scale=p.get("scale", 1.0))


def save_desk(root, p, w, h, d):
    """The writing desk where the night gets typed up: a leather-topped desk, its typewriter with a sheet in
    it, a green-shaded lamp. It faces local +z."""
    top = 0.748
    place(root, "writing_desk")
    place(root, "typewriter", at=(-0.12, top, 0.02), yaw=4)
    place(root, "bankers_lamp", at=(0.56, top, -0.12), yaw=-24)


def monument(root, p, w, h, d):
    """A bronze on its plinth, the name in raised letters: three granite steps, a die with a sunk panel, a cap.
    w: the die's width; "plinth": how high it stands; "name"; "sink": how much
    of the figure's own foot goes into the stone (m), with the name it was cast with."""
    top = p.get("plinth", 2.3)
    stone = builders.material({"color": [0.17, 0.155, 0.145], "color2": [0.1, 0.092, 0.088], "rough": 0.34, "noise": 0.9, "noise_scale": 60.0, "grime": 1.0, "streaks": 0.9, "silt": 0.5, "bevel": 0.006})
    base = builders.material({"color": [0.2, 0.195, 0.18], "rough": 0.7, "noise": 0.7, "grime": 1.1, "streaks": 0.5, "silt": 0.8, "bevel": 0.008})
    y = 0.0
    for grow, t in ((1.3, 0.2), (0.86, 0.2), (0.44, 0.24)):
        kit.soft(root, "step", (0, y + t / 2, 0), (w + grow, t, w + grow), base, 0.018, 3)
        y += t
    die = top - y - 0.34
    kit.soft(root, "die", (0, y + die / 2, 0), (w, die, w), stone, 0.012, 3)
    for k, (dx, dz, yaw) in enumerate(((0, 1, 0), (1, 0, 90), (0, -1, 180), (-1, 0, 270))):   # a raised frame on each face
        for u, v, a, b in ((0, die - 0.12, w - 0.2, 0.05), (0, 0.12, w - 0.2, 0.05), (-w / 2 + 0.12, die / 2, 0.05, die - 0.2), (w / 2 - 0.12, die / 2, 0.05, die - 0.2)):
            size = (a, b, 0.05) if dz else (0.05, b, a)
            kit.soft(root, "frame", (dx * w / 2 + (u if dz else 0), y + v, dz * w / 2 + (u if dx else 0)), size, stone, 0.012, 3)
    for grow, t, up in ((0.1, 0.08, 0.0), (0.26, 0.1, 0.08), (0.16, 0.16, 0.18)):
        kit.soft(root, "cap", (0, top - 0.34 + up + t / 2, 0), (w + grow, t, w + grow), stone, 0.026, 4)
    import street
    bronze = builders.material({"color": [0.16, 0.13, 0.07], "rough": 0.4, "metal": 0.9, "noise": 0.5, "grime": 0.7, "bevel": 0.0})
    street.text(root, p.get("name", ""), (0, y + die * 0.62, w / 2 + 0.002), p.get("letters", 0.19), bronze, "DejaVuSerif-Bold.ttf", 0.014)
    place(root, p.get("figure", "statue_scholar"), at=(0, top - p.get("sink", 0.0), 0), yaw=p.get("turn", 175), scale=p.get("scale", 1.0))


def bistro(root, p, w, h, d):
    """A terrace table as they left it: a marble top on a cast foot, its glasses, a candle in a jar ("lit"),
    "chairs" round it, some of them "over"."""
    r = random.Random("%s bistro" % p["pos"])
    iron = builders.material({"color": [0.016, 0.018, 0.017], "rough": 0.42, "metal": 0.6, "noise": 0.4, "grime": 0.8, "silt": 0.7, "bevel": 0.0})
    marble = builders.material({"color": [0.075, 0.07, 0.064], "color2": [0.035, 0.034, 0.033], "rough": 0.16, "noise": 0.5, "grime": 0.7, "bevel": 0.0})
    brass = builders.material({"color": [0.4, 0.27, 0.1], "rough": 0.3, "metal": 1.0, "noise": 0.3, "bevel": 0.0})
    import combino
    glass = combino._glass("beer_glass", (0.97, 0.98, 0.98), 0.0)
    R, top = w / 2, 0.74
    if not p.get("down"):
        kit.lathe(root, "foot", [(0.0, 0.0), (0.2, 0.0), (0.215, 0.012), (0.2, 0.03), (0.09, 0.05), (0.045, 0.09), (0.032, 0.16), (0.045, 0.2), (0.03, 0.25), (0.027, 0.55), (0.04, 0.6), (0.03, 0.66), (0.11, 0.71), (0.0, 0.712)], iron, (0, 0, 0), 40)
        kit.lathe(root, "top", [(0.0, top - 0.028), (R - 0.006, top - 0.028), (R - 0.002, top - 0.004), (R - 0.008, top), (0.0, top)], marble, (0, 0, 0), 72)
        kit.lathe(root, "rim", [(R - 0.003, top - 0.03), (R + 0.004, top - 0.028), (R + 0.004, top - 0.004), (R - 0.003, top - 0.002)], brass, (0, 0, 0), 72)
        for i in range(p.get("glasses", 2)):
            a, q = r.uniform(0, 2 * math.pi), R * r.uniform(0.35, 0.7)
            x, z, tall = q * math.cos(a), q * math.sin(a), r.uniform(0.11, 0.17)
            kit.lathe(root, "glass", [(0.027, 0.0), (0.036, tall), (0.034, tall), (0.025, 0.008), (0.0, 0.008)], glass, (x, top, z), 24)
            fill = tall * r.uniform(0.15, 0.6)
            kit.lathe(root, "beer", [(0.0, 0.009), (0.0245, 0.009), (0.0245 + 0.008 * fill / tall, fill), (0.0, fill)], builders.material({"color": [0.35, 0.16, 0.02], "rough": 0.06, "bevel": 0.0}), (x, top, z), 24)
        x, z = R * 0.2, -R * 0.12
        if p.get("bare"):
            return
        kit.lathe(root, "jar", [(0.036, 0.0), (0.04, 0.02), (0.04, 0.085), (0.037, 0.085), (0.035, 0.01), (0.0, 0.01)], glass, (x, top, z), 24)
        kit.lathe(root, "candle", [(0.0, 0.01), (0.03, 0.01), (0.03, 0.045), (0.0, 0.043)], builders.material({"color": [0.55, 0.48, 0.36], "rough": 0.5, "bevel": 0.0}), (x, top, z), 20)
        if p.get("lit"):
            kit.lathe(root, "flame", [(0.0, 0.045), (0.006, 0.055), (0.004, 0.07), (0.0, 0.085)], builders.material({"manor": "flame"}) if "flame" in manor_mats.RECIPES else builders.emissive("table_flame", (1.0, 0.45, 0.12), 60.0), (x, top, z), 10).visible_shadow = False
            ld = bpy.data.lights.new("table_candle", "POINT")
            ld.energy, ld.color, ld.shadow_soft_size = 1.4, (1.0, 0.5, 0.18), 0.012
            ob = bpy.data.objects.new("table_candle", ld)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent, ob.location = root, builders.g2b((x, top + 0.075, z))
    n, over = p.get("chairs", 3), set(p.get("over", ()))
    for i in range(n):
        a = 2 * math.pi * (i + r.uniform(-0.12, 0.12)) / n + math.radians(p.get("turn", 0))
        q = R + r.uniform(0.2, 0.34)
        x, z, face = q * math.cos(a), q * math.sin(a), math.degrees(-a) + 180 + r.gauss(0, 14)
        if i in over:
            place(root, "bistro_chair", at=(x * 1.35, 0.2, z * 1.35), yaw=r.uniform(0, 360), roll=r.choice((-1, 1)) * r.uniform(86, 94), pitch=r.uniform(-8, 8))
        else:
            place(root, "bistro_chair", at=(x, 0.0, z), yaw=face)


def bord(n, out, k):
    """A sheet of building ply the army sprayed and stood in the rain: its face lifting at the edges, the letters run."""
    col, rough, nor = n.scan("plywood", 1.0)
    f = manor_mats.ART / f"laken_{sum(ord(c) * (i + 7) for i, c in enumerate(k['text']))}.png"
    if not f.exists():
        raise FileNotFoundError(f"{f}: paint it first (python3 tools/art/laken.py)")
    ink = n.grey(n.image(f, n.uv(), False, ext="EXTEND"))
    ink = n.ss(n.add(ink, n.mul(n.sub(n.noise(70.0, 5.0), 0.5), 0.55)), 0.34, 0.62)
    damp = n.ss(n.noise(1.9, 7.0, stretch=(1, 1, 0.35), rough=0.62), 0.42, 0.66)
    c = n.mix(col, (0.42, 0.36, 0.28), 1.0, "MULTIPLY")
    c = n.mix(c, (0.4, 0.36, 0.3), damp, "MULTIPLY")
    c = n.mix(c, (0.045, 0.036, 0.024), n.mul(n.ss(n.z, 1.15, 0.5), 0.8))
    c = n.mix(c, (0.2, 0.012, 0.008), n.mul(ink, 0.93))
    return n.shader(out, c, n.sub(0.74, n.mul(damp, 0.36)), n.bump(n.noise(3.0, 6.0), 0.3, 0.012, n.normal(nor, 1.0)))


def evac_board(root, p, w, h, d):
    """An evacuation sign: a sheet of ply on two posts, a sandbag on each foot. "to": where; "arrow": up, left or right."""
    r = random.Random("%s bord" % p["pos"])
    timber = builders.material({"ph": "wood_planks_grey", "tint": [0.34, 0.29, 0.24], "scale": 1.0, "wet": 0.7, "silt": 0.8, "bevel": 0.002})
    lo, hi = h - 1.32, h
    for s in (1, -1):
        words = f"EVACUATIE|{ {'up': '^', 'left': '<' if s > 0 else '>', 'right': '>' if s > 0 else '<'}[p.get('arrow', 'up')] }|{p.get('to', 'CENTRAAL')}"
        q = [(-s * w / 2, lo, s * 0.0095), (s * w / 2, lo, s * 0.0095), (s * w / 2, hi, s * 0.0095), (-s * w / 2, hi, s * 0.0095)]
        ob = kit.mesh("bord", q, [(0, 1, 2, 3)], builders.material({"manor": "bord", "text": words}), root)
        for li, uv in zip(ob.data.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
            ob.data.uv_layers[0].data[li].uv = uv
    kit.soft(root, "plaat", (0, (lo + hi) / 2, 0), (w + 0.004, hi - lo + 0.004, 0.017), builders.material({"ph": "plywood", "tint": [0.3, 0.25, 0.19], "scale": 0.3, "bevel": 0.0}), 0.002, 1)
    for s in (-1, 1):
        x = s * (w / 2 - 0.2)
        ob = kit.soft(root, "paal", (x, h / 2 - 0.05, -0.045), (0.07, h + 0.1, 0.045), timber, 0.004, 2)
        kit.soft(root, "voet", (x, 0.035, -0.02), (0.08, 0.07, 0.95), timber, 0.004, 2)
        manor.tube([(x, 0.07, 0.4), (x, h * 0.55, -0.02)], 0.022, timber, 6, "schoor").parent = root
        me, a, b = r.choice([q for q in pieces("sandbags_burlap") if (q[2] - q[1])[0] * (q[2] - q[1])[1] > 0.1 and (q[2] - q[1])[2] < 0.42])
        c, L = (a + b) / 2, max((b - a)[:2])
        ob = place(root, "sandbags_burlap", me)
        ob.matrix_basis = Matrix.Translation((x, -0.3, 0.06)) @ Matrix.Rotation(r.uniform(-0.3, 0.3), 4, "Z") @ Matrix.Scale(0.55 / L, 4) @ Matrix.Translation((-c[0], -c[1], -a[2]))


def jam(root, p, w, h, d):
    """What a current makes of a terrace: chairs and tables driven into a heap against whatever stopped them, legs
    through each other, boards and a parasol's pole in it. w by d on the ground, h high in the middle."""
    r = random.Random(p.get("seed", 5))
    mound = lambda x, z: h * max(0.0, 1 - (2 * x / w) ** 2) * max(0.0, 1 - (2 * z / d) ** 2)
    for i in range(p.get("tables", 2)):
        x, z = r.uniform(-0.3, 0.3) * w, r.uniform(-0.3, 0.3) * d
        e = builders.empty_at("tafel", (0, 0, 0), 0)
        e.parent, e.location = root, builders.g2b((x, 0.3 + mound(x, z) * r.uniform(0.1, 0.5), z))
        e.rotation_euler = (math.radians(r.choice((-1, 1)) * r.uniform(62, 104)), math.radians(r.uniform(-25, 25)), r.uniform(0, 6.28))
        bistro(e, {"pos": [x, i, z], "chairs": 0, "glasses": 0, "bare": True}, 0.7, 0.75, 0.7)
    for i in range(p.get("chairs", 11)):
        x, z = max(-0.5, min(0.5, r.gauss(0, 0.22))) * w, max(-0.5, min(0.5, r.gauss(0, 0.22))) * d
        place(root, "bistro_chair", at=(x, mound(x, z) * r.uniform(0.15, 0.85), z), yaw=r.uniform(0, 360), roll=r.choice((-1, 1)) * r.uniform(35, 165), pitch=r.uniform(-50, 50))
    wood = builders.material({"ph": "wood_planks_grey", "tint": [0.3, 0.26, 0.22], "scale": 1.0, "wet": 0.8, "silt": 0.8, "bevel": 0.002})
    for i in range(p.get("boards", 7)):
        x, z, a = r.uniform(-0.45, 0.45) * w, r.uniform(-0.45, 0.45) * d, r.uniform(0, 180)
        ob = kit.soft(root, "plank", (0, 0, 0), (r.uniform(0.8, 2.3), 0.024, r.uniform(0.09, 0.19)), wood, 0.003, 2)
        ob.location = builders.g2b((x, 0.06 + mound(x, z) * r.uniform(0.4, 1.0), z))
        ob.rotation_euler = (math.radians(r.gauss(0, 14)), math.radians(r.gauss(0, 24)), math.radians(a))


def pieces(name, words=None):
    """A thing's loose parts, each its own mesh: [(mesh, lo, hi)] in the thing's own space."""
    key = name + "/pieces"
    if key not in _LIB:
        ob = library(name).copy()
        ob.data = ob.data.copy()
        ob.hide_render = ob.hide_viewport = False
        side = bpy.data.scenes.new("losse_delen")          # (in a scene of its own: in the street's, each step recounts it all)
        side.collection.objects.link(ob)
        layer = side.view_layers[0]
        layer.update()
        ob.select_set(True, view_layer=layer)
        layer.objects.active = ob
        before = set(bpy.data.objects)
        with bpy.context.temp_override(scene=side, view_layer=layer, object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
            bpy.ops.mesh.separate(type="LOOSE")
        out, them = [], [ob] + [o for o in bpy.data.objects if o not in before]
        for o in them:
            v = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", v)
            v = v.reshape(-1, 3)
            out.append((o.data, v.min(0), v.max(0)))
        bpy.data.batch_remove(them)                        # (all at once: one by one, each search goes through the whole street)
        bpy.data.scenes.remove(side)
        _LIB[key] = out
    return _LIB[key]


def sandbags(root, p, w, h, d):
    """A wall of burlap bags along local x, h high, laid by people in a hurry: headers and stretchers, sagging
    into each other, a few slid off the top."""
    r = random.Random(p.get("seed", 23) + int(p["pos"][0] * 10))
    bags = []
    for me, lo, hi in pieces("sandbags_burlap"):
        s = hi - lo
        if s[0] * s[1] > 0.1 and s[2] < 0.42:
            bags.append((me, lo, hi))
    y, row = 0.0, 0
    course = 0.118
    while y < h - 0.04:
        x = -w / 2 + (0.31 if row % 2 else 0.0) + r.uniform(-0.05, 0.05)
        while x < w / 2 - 0.25:
            me, lo, hi = r.choice(bags)
            L, D, T = hi - lo
            k = r.uniform(0.92, 1.02) * 0.62 / max(L, D)
            turn = (0 if L >= D else 90) + r.choice((0, 180)) + r.gauss(0, 6)
            ob = place(root, "sandbags_burlap", me)
            c = (lo + hi) / 2
            squash = course * 1.62 / (T * k)
            ob.matrix_basis = Matrix.Translation((x + 0.3, -r.gauss(0, 0.03), y - 0.03)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(r.gauss(0, 0.05), 4, "X") @ \
                Matrix.Diagonal((k, k, k * min(1.15, squash), 1)) @ Matrix.Translation((-c[0], -c[1], -lo[2]))
            x += 0.58 + r.uniform(-0.03, 0.02)
        y += course
        row += 1


def light_tower(root, p, w, h, d):
    """A site light tower on its trailer, the mast wound up to h: four lamps on a bar, a telescopic mast, the
    cable coiled round it. Its lamps face local +z (the light itself is the spec's)."""
    k = p.get("scale", 1.55)
    turn = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Scale(k, 4)
    head_z, up = 1.2, h / k - 1.99
    steel = builders.material({"color": [0.42, 0.43, 0.44], "rough": 0.38, "metal": 1.0, "noise": 0.3, "rust": 0.15, "grime": 0.9, "silt": 0.3, "bevel": 0.0})
    heads = []
    for me, lo, hi in pieces("light_tower_site"):
        ob = place(root, "light_tower_site", me)
        top = lo[2] > head_z
        ob.visible_shadow = not top      # (the spec's light stands among them)
        if top:
            heads.append((lo, hi))
        ob.matrix_basis = turn @ Matrix.Translation((0, 0, up if top else 0.0))
    c = (np.min([a for a, _ in heads], 0) + np.max([b for _, b in heads], 0)) / 2
    mx, mz = -c[0] * k, c[1] * k * 1.0                       # (the mast's foot, in the prop's own x and z)
    y0, y1 = 1.05 * k, (np.min([a[2] for a, _ in heads]) + up + 0.06) * k
    mz -= 0.12
    for i in range(4):   # each stage slides in the last
        a, b = y0 + (y1 - y0) * i / 4 - (0.12 if i else 0), y0 + (y1 - y0) * (i + 1) / 4
        s = 0.105 - 0.019 * i
        kit.soft(root, "mast", (mx, (a + b) / 2, mz), (s, b - a, s), steel, 0.008).visible_shadow = i < 3
        kit.soft(root, "collar", (mx, b - 0.03, mz), (s + 0.03, 0.06, s + 0.03), steel, 0.008)
    coil = [(mx + 0.1 * math.cos(t * 0.5), y0 + 0.1 + (y1 - y0 - 0.3) * t / 420, mz + 0.1 * math.sin(t * 0.5)) for t in range(421)]
    manor.tube(coil, 0.0075, builders.material({"color": [0.012, 0.012, 0.013], "rough": 0.4, "noise": 0.2, "bevel": 0.0}), 6, "cable").parent = root


def bollard(root, p, w, h, d):
    """An Amsterdammertje: cast iron, tapering to a collar and a round cap, the city's three crosses standing
    out of the casting; painted oxblood every ten years for a century, knocked by every van since."""
    r = random.Random("%s post" % p["pos"])
    iron = builders.material({"manor": "castpaint", "color": p.get("color", [0.072, 0.0125, 0.0105])})
    R = w / 2 * 1.06
    body = lambda t: R * (1.0 - 0.3 * t)                     # (t up the shaft, 0..1)
    top = h * 0.83
    prof = [(R * 1.16, 0.0), (R * 1.16, 0.018), (R * 1.1, 0.03), (R * 1.03, 0.05)] + [(body(i / 14), 0.05 + (top - 0.05) * i / 14) for i in range(15)]
    e = body(1.0)
    prof += [(e * 1.02, top + 0.006), (e * 1.17, top + 0.014), (e * 1.2, top + 0.024), (e * 1.17, top + 0.034), (e * 1.0, top + 0.042), (e * 0.95, top + 0.055), (e * 1.08, top + 0.068), (e * 1.12, top + 0.078)]
    k = h - top - 0.078
    prof += [(e * 1.12 * math.cos(a), top + 0.078 + k * math.sin(a)) for a in [math.pi / 2 * i / 9 for i in range(1, 10)]]
    kit.lathe(root, "post", prof, iron, segments=56)
    def on(u, y, out):   # u metres round the shaft from its front, y up it
        q = body((y - 0.05) / (top - 0.05)) + out
        a = u / q
        return (q * math.sin(a), y, q * math.cos(a))
    for i in range(3):
        y0, s = top - 0.085 - i * 0.098, 0.034
        for g in (-1, 1):   # a bar of the cross: raised 6 mm, its edges soft with paint
            vs, m = [], 10
            for j in range(m + 1):
                t = 2 * j / m - 1
                cx, cy = s * t, y0 + g * s * t
                nx, ny = -g * 0.707, 0.707
                f = min(1.0, (1 - abs(t)) * 6 + 0.35)
                for off, up in ((-0.0125, -0.001), (-0.0105, 0.0045 * f), (-0.006, 0.0066 * f), (0.006, 0.0066 * f), (0.0105, 0.0045 * f), (0.0125, -0.001)):
                    vs.append(on(cx + nx * off, cy + ny * off, up))
            manor.fab("cross", vs, [(j * 6 + c, j * 6 + c + 1, j * 6 + c + 7, j * 6 + c + 6) for j in range(m) for c in range(5)] + [tuple(range(6)), tuple(range(m * 6 + 5, m * 6 - 1, -1))], iron, root, 60)
    if not p.get("true"):
        root.rotation_euler = (root.rotation_euler[0] + r.gauss(0, 0.022), root.rotation_euler[1] + r.gauss(0, 0.022), root.rotation_euler[2] + r.uniform(-0.25, 0.25))


def castpaint(n, out, k):
    """Many coats of paint on cast iron: orange-peel and drips, chipped to the primer and the rust, polished by
    hands at the top, bruised at bumper height, wet."""
    c = k.get("color", [0.13, 0.021, 0.016])
    old = n.noise(1.9, 5.0)
    col = n.mix([v * 0.62 for v in c], [min(1, v * 1.32) for v in c], n.ss(old, 0.3, 0.7))
    col = n.mix(col, [c[0] * 0.9 + 0.03, c[1] + 0.028, c[2] + 0.02], n.mul(n.ss(n.noise(5.0, 7.0), 0.5, 0.75), 0.4))        # chalked by the sun
    cast = n.add(n.mul(n.noise(95.0, 4.0), 0.5), n.mul(n.noise(24.0, 5.0), 0.8))
    knock = n.mul(n.ss(n.z, 0.12, 0.3), n.ss(n.z, 0.72, 0.5))
    field = n.add(n.noise(11.0, 9.0, rough=0.68), n.add(n.mul(knock, 0.075), n.mul(n.edges(0.004), 0.1)))
    chip = n.ss(field, 0.635, 0.65)
    primer = n.sub(n.ss(field, 0.63, 0.635), chip)
    rust = n.mix((0.05, 0.018, 0.008), (0.2, 0.072, 0.02), n.noise(46.0, 7.0))
    weep = n.mul(n.ss(n.noise(26.0, 4.0, stretch=(1, 1, 0.07)), 0.55, 0.72), n.ss(n.noise(3.0, 3.0), 0.45, 0.65))
    col = n.mix(col, (0.12, 0.045, 0.016), n.mul(weep, 0.55))
    col = n.mix(col, (0.12, 0.11, 0.1), n.mul(n.math("MAXIMUM", primer, 0.0), 0.6))
    col = n.mix(col, rust, chip)
    rough = n.add(n.mul(n.sub(1.0, chip), 0.3), n.mul(chip, 0.8))
    h = n.sub(n.mul(cast, 0.35), n.mul(chip, 0.9))
    normal, wet = beads(n, n.bump(h, 0.55, 0.0016))
    return n.shader(out, col, n.mul(rough, n.sub(1.0, n.mul(wet, 0.4))), normal, n.mul(chip, 0.3), **{"Coat Weight": 0.3, "Coat Roughness": 0.12})


import manor_mats  # noqa: E402
manor_mats.RECIPES["castpaint"] = castpaint
manor_mats.RECIPES["bord"] = bord
manor_mats.WEAR["bord"] = {"bevel": 0.0, "silt": 0.5, "grime": 0.6, "streaks": 0.8}
manor_mats.WEAR["castpaint"] = {"bevel": 0.0, "silt": 0.06, "grime": 0.9, "streaks": 0.3, "rust": 0.0, "crust": 0.22}
PROPS = {"hero": hero, "save_desk": save_desk, "bollard": bollard, "sandbags": sandbags, "light_tower": light_tower, "monument": monument, "bistro": bistro, "jam": jam, "evac_board": evac_board}
kit.PROPS.update(PROPS)
