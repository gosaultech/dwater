# damned_waters/tools/blender/manor_mats.py
# Purpose: the canal house's surfaces, each of which knows where the water stood ("The Waterline",
# docs/art_direction.md): paint that has blistered off the oak below it, damask that drank the water
# up past it, velvet gone dark and flat, planks still wet, and the black film left lying on the floor.
# A RoomSpec (or manor.py) names one as {"manor": "<name>", ...}; surfaces.build() sends it here, and
# builders.weather() then lays the city's own dirt and silt over it.
#
#   {"manor": "paint", "color": [r, g, b], "flake": 1.0}      old oil paint on oak panelling
#   {"manor": "damask", "color": ..., "figure": ...}          silk wall hanging, a woven figure
#   {"manor": "lime", "color": ...}                          limewashed plaster, the damp climbing it
#   {"manor": "velvet", "color": ...}                         curtains, cushions
#   {"manor": "wood", "ph": id, "tint": ..., "gloss": 0..1}   polished or bare timber
#   {"manor": "planks"}                                       the wet floor (UVs run along each plank)
#   {"manor": "marble", "color": ..., "vein": ...}            a polished stone, veined
#   {"manor": "delft"}                                        tiles 13 cm square, drawn by tools/art/dutch.py
#   {"manor": "garment", "image": "jackets_wall"}             a scanned coat's own cloth (tools/art/coats.py)
#   {"manor": "picture", "image": "dike_breach"}              an oil painting (UVs 0..1): ours, or a photo's id
#   {"manor": "film"}                                         standing water, a few millimetres deep
#   {"manor": "pane"}, {"manor": "letter"}                    old window glass in the rain; a written sheet
#   {"manor": "shade", "color": ..., "strength": s}           a pleated lampshade, lit from inside
#
# ELI5: a tide mark on a bath, on everything in the house: each cloth, paint and plank remembers how
# high the water came, and shows it in its own way.
from pathlib import Path

import bpy

import surfaces

REPO = Path(__file__).resolve().parents[2]
ART = REPO / "pipeline_out" / "assets" / "dutch"
PHOTOS = REPO / "pipeline_out" / "assets" / "photos"
COATS = REPO / "pipeline_out" / "assets" / "coats"


class Net:
    """A few words for wiring shader nodes, so a material reads like its recipe."""

    def __init__(self, nt):
        self.nt = nt
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        self.P, self.N = geo.outputs["Position"], geo.outputs["Normal"]
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(self.P, sep.inputs[0])
        self.z = sep.outputs["Z"]

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for a, v in props.items():
            setattr(n, a, v)
        return n

    def put(self, v, sock):
        if hasattr(v, "is_output"):
            self.nt.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1.0)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(a, n.inputs[0])
        self.put(b, n.inputs[1])
        return n.outputs[0]

    def add(self, a, b): return self.math("ADD", a, b)
    def sub(self, a, b): return self.math("SUBTRACT", a, b)
    def mul(self, a, b): return self.math("MULTIPLY", a, b)

    def ss(self, x, a, b):
        """Smoothstep from a to b (a > b runs it the other way)."""
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self.put(x, n.inputs["Value"])
        lo, hi = min(a, b), max(a, b)
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        out = n.outputs["Result"]
        return out if a <= b else self.sub(1.0, out)

    def noise(self, scale, detail=6.0, vec=None, stretch=None, rough=0.55):
        v = vec if vec is not None else self.P
        if stretch:
            m = self.node("ShaderNodeVectorMath", operation="MULTIPLY")
            self.nt.links.new(v, m.inputs[0])
            m.inputs[1].default_value = stretch
            v = m.outputs["Vector"]
        n = self.node("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        n.inputs["Roughness"].default_value = rough
        self.nt.links.new(v, n.inputs["Vector"])
        return n.outputs["Fac"]

    def mix(self, a, b, fac, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend, clamp_factor=True)
        self.put(fac, n.inputs["Factor"])
        self.put(a, n.inputs["A"])
        self.put(b, n.inputs["B"])
        return n.outputs["Result"]

    def uv(self, sx=1.0, sy=None, rot=0.0, loc=(0, 0)):
        tc = self.node("ShaderNodeTexCoord")
        mp = self.node("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (sx, sx if sy is None else sy, 1.0)
        mp.inputs["Rotation"].default_value = (0, 0, rot)
        mp.inputs["Location"].default_value = (*loc, 0)
        self.nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        return mp.outputs["Vector"]

    def image(self, path, vec, colour=True, interp="Smart", ext="REPEAT"):
        t = self.node("ShaderNodeTexImage", interpolation=interp, extension=ext)
        img = bpy.data.images.load(str(path), check_existing=True)
        img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        t.image = img
        self.nt.links.new(vec, t.inputs["Vector"])
        return t.outputs["Color"]

    def scan(self, pid, scale=1.0, rot=0.0):
        """A Poly Haven scan at its real size: (colour, roughness, normal colour)."""
        a = surfaces.asset(pid)
        d, dims = Path(a["_dir"]), a.get("dimensions_mm") or [1000, 1000]
        v = self.uv(1000 / dims[0] / scale, 1000 / dims[1] / scale, rot)
        m = a["maps"]
        rough = None
        if "rough" in m:
            rough = self.image(d / m["rough"], v, False)
        elif "arm" in m:
            sep = self.node("ShaderNodeSeparateColor")
            self.nt.links.new(self.image(d / m["arm"], v, False), sep.inputs["Color"])
            rough = sep.outputs["Green"]
        return self.image(d / m["diff"], v), rough, self.image(d / m["nor_gl"], v, False) if "nor_gl" in m else None

    def grey(self, c):
        n = self.node("ShaderNodeRGBToBW")
        self.nt.links.new(c, n.inputs[0])
        return n.outputs[0]

    def normal(self, colour, strength):
        n = self.node("ShaderNodeNormalMap")
        n.inputs["Strength"].default_value = strength
        self.nt.links.new(colour, n.inputs["Color"])
        return n.outputs["Normal"]

    def bump(self, height, strength, dist=0.01, normal=None):
        n = self.node("ShaderNodeBump")
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, dist
        self.nt.links.new(height, n.inputs["Height"])
        if normal is not None:
            self.nt.links.new(normal, n.inputs["Normal"])
        return n.outputs["Normal"]

    def edges(self, radius=0.006):
        """Bright where the surface turns a corner (what hands and dusters wear first)."""
        b = self.node("ShaderNodeBevel", samples=4)
        b.inputs["Radius"].default_value = radius
        dot = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        self.nt.links.new(b.outputs["Normal"], dot.inputs[0])
        self.nt.links.new(self.N, dot.inputs[1])
        return self.ss(self.sub(1.0, dot.outputs["Value"]), 0.02, 0.2)

    def flooded(self, top, waver=0.05, soft=0.02):
        """1 below a waterline at height `top` (m), its edge wavering."""
        z = self.add(self.z, self.mul(self.sub(self.noise(1.7, 3.0), 0.5), waver))
        return self.ss(z, top + soft, top - soft)

    def wicked(self, seed, high=0.05):
        """Height above the floor, bent to the edge that damp draws as it climbs a wall: near enough level,
        a hand's breadth up here and down there, and frayed where the plaster drank unevenly."""
        m = self.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
        self.nt.links.new(self.P, m.inputs[0])
        m.inputs[1].default_value, m.inputs[2].default_value = (1.0, 1.0, 0.45), (seed * 3.7, seed * 1.9, 0.0)
        slow = self.mul(self.sub(self.noise(0.7, 1.0, vec=m.outputs["Vector"]), 0.5), high * 5.0)
        frayed = self.mul(self.sub(self.noise(3.4, 9.0, vec=m.outputs["Vector"], rough=0.62), 0.5), high * 3.4)
        return self.add(self.z, self.add(slow, frayed))

    def shader(self, out, color, rough, normal=None, metal=0.0, **more):
        b = self.node("ShaderNodeBsdfPrincipled")
        self.put(color, b.inputs["Base Color"])
        self.put(rough, b.inputs["Roughness"])
        self.put(metal, b.inputs["Metallic"])
        if normal is not None:
            self.nt.links.new(normal, b.inputs["Normal"])
        for k, v in more.items():
            self.put(v, b.inputs[k])
        self.nt.links.new(b.outputs[0], out.inputs["Surface"])
        return b


def _flood():
    import builders
    return builders.FLOOD


def paint(n, out, k):
    """Oil paint over oak: brushed, yellowed in the hollows, worn off the edges; below the line it has
    lifted and flaked down to the grey wood."""
    c = k.get("color", [0.2, 0.24, 0.2])
    f = _flood()
    brush = n.noise(26.0, 4.0, stretch=(1, 1, 0.12))
    col = n.mix([x * 0.9 for x in c], [min(1, x * 1.1) for x in c], brush)
    col = n.mix(col, [c[0] * 0.8 + 0.02, c[1] * 0.74 + 0.012, c[2] * 0.56], n.ss(n.noise(0.9, 4.0), 0.45, 0.8))
    wood, _, wn = n.scan("wood_peeling_paint_weathered", 0.8, 1.5708)
    sep = n.node("ShaderNodeSeparateColor")
    n.nt.links.new(wood, sep.inputs["Color"])
    bare = n.ss(n.sub(sep.outputs["Red"], sep.outputs["Blue"]), 0.015, 0.07)      # (the scan's bare-wood patches)
    timber = n.mix((0.115, 0.092, 0.07), (0.24, 0.19, 0.14), n.noise(9.0, 8.0, stretch=(1, 1, 0.08)))
    worn = n.mul(n.edges(), n.ss(n.noise(7.0, 5.0), 0.42, 0.62))
    zone = 0.0
    if f > 0:
        low = n.flooded(f + 0.02, 0.12, 0.07)
        zone = n.mul(low, n.ss(n.noise(3.2, 5.0), 0.36, 0.6))
        worn = n.math("MAXIMUM", worn, n.mul(n.mul(bare, zone), k.get("flake", 1.0)), True)
    chips = n.mul(bare, n.ss(n.noise(1.6, 4.0), 0.66, 0.72))                      # (and here and there above it)
    worn = n.math("MAXIMUM", worn, chips, True)
    col = n.mix(col, timber, worn)
    rough = n.add(k.get("rough", 0.38), n.mul(worn, 0.4))
    if f > 0:
        # what the water did to it: a dark scummy line where it stood longest, brown below, fainter lines
        # where it stopped on its way down, and a damp stain that crept up above it
        damp = n.flooded(f + 0.13, 0.16, 0.06)
        col = n.mix(col, (0.78, 0.74, 0.64), n.mul(damp, 0.8), "MULTIPLY")
        under = n.flooded(f, 0.018, 0.008)
        streaky = n.add(0.45, n.mul(n.noise(5.0, 6.0, stretch=(1, 1, 0.2)), 0.5))
        col = n.mix(col, n.mix(col, (0.36, 0.29, 0.2), 1.0, "MULTIPLY"), n.mul(under, streaky))
        for top, thick, dark in ((f, 0.035, 0.85), (f - 0.15, 0.014, 0.45), (f - 0.27, 0.02, 0.4), (f - 0.41, 0.012, 0.35)):
            band = n.sub(n.flooded(top, 0.018, 0.004), n.flooded(top - thick, 0.05, 0.012))
            col = n.mix(col, (0.045, 0.036, 0.024), n.mul(n.math("MAXIMUM", band, 0.0), n.mul(dark, n.ss(n.noise(9.0, 4.0), 0.25, 0.6))))
        rough = n.sub(rough, n.mul(damp, 0.08))
    h = n.sub(n.mul(brush, 0.12), n.mul(worn, 0.8))
    return n.shader(out, col, rough, n.bump(h, 0.45, 0.003))


def damask(n, out, k):
    """A silk hanging: a woven figure that only shows as a change of sheen; the water wicked up it, and
    left a brown scalloped edge at each height it stood."""
    a, b = k.get("color", [0.062, 0.122, 0.1]), k.get("figure", [0.15, 0.235, 0.18])
    weave, _, wn = n.scan("floral_jacquard", k.get("scale", 2.6))
    fig = n.ss(n.grey(weave), 0.05, 0.105)
    col = n.mix(a, b, fig)
    fade = n.ss(n.noise(0.7, 3.0), 0.4, 0.75)
    col = n.mix(col, [x * 1.35 + 0.012 for x in b], n.mul(fade, 0.35))
    rough = n.sub(0.62, n.mul(fig, 0.24))
    f = _flood()
    if f > 0:
        for top, dark, seed in ((f + 1.0, 0.6, 1), (f + 0.66, 0.45, 2)):
            wick = n.add(n.wicked(seed), n.mul(n.sub(n.noise(2.1, 2.0, stretch=(1, 1, 0.25)), 0.5), 0.5))      # (silk drinks fast and unevenly: scallops)
            wet = n.ss(wick, top + 0.012, top - 0.03)
            col = n.mix(col, (dark, dark * 0.93, dark * 0.8), wet, "MULTIPLY")
            rim = n.mul(n.ss(wick, top - 0.09, top - 0.012), n.ss(wick, top + 0.014, top))
            col = n.mix(col, (0.055, 0.04, 0.02), n.mul(rim, 0.8))
            rough = n.sub(rough, n.mul(wet, 0.05))
        mould = n.mul(n.ss(n.noise(24.0, 8.0), 0.6, 0.72), n.mul(n.ss(wick, f + 0.9, f + 0.45), n.ss(n.noise(2.3, 3.0), 0.45, 0.65)))
        col = n.mix(col, (0.012, 0.014, 0.011), mould)
    return n.shader(out, col, rough, n.normal(wn, 0.5), **{"Sheen Weight": 0.25, "Sheen Roughness": 0.4})


def lime(n, out, k):
    """Limewashed plaster: trowelled, yellowed by a century of lamps, the damp climbing it from the
    floor in brown scallops, blown off to the brick here and there."""
    c = k.get("color", [0.5, 0.46, 0.37])
    f = _flood()
    trowel = n.add(n.mul(n.noise(3.2, 7.0), 0.7), n.mul(n.noise(17.0, 4.0), 0.3))
    col = n.mix([x * 0.8 for x in c], [min(1, x * 1.1) for x in c], n.ss(trowel, 0.35, 0.65))
    col = n.mix(col, (0.8, 0.72, 0.56), n.mul(n.ss(n.noise(0.6, 3.0), 0.45, 0.75), 0.5), "MULTIPLY")
    rough = n.add(0.7, n.mul(trowel, 0.15))
    height = n.mul(trowel, 0.5)
    if f > 0:
        for top, dark, line, seed in ((f + 1.12, 0.8, 0.45, 3), (f + 0.74, 0.7, 0.3, 4)):
            wick = n.wicked(seed)
            wet = n.ss(wick, top + 0.015, top - 0.16)                                # (darkest a little below its edge, never a cut-out)
            col = n.mix(col, (dark, dark * 0.92, dark * 0.78), wet, "MULTIPLY")
            rim = n.mul(n.mul(n.ss(wick, top - 0.05, top - 0.004), n.ss(wick, top + 0.012, top)), n.ss(n.noise(2.7, 5.0), 0.38, 0.62))
            col = n.mix(col, (0.12, 0.085, 0.045), n.mul(rim, line))
            salt = n.mul(n.mul(n.ss(wick, top, top + 0.02), n.ss(wick, top + 0.12, top + 0.03)), n.ss(n.noise(21.0, 6.0), 0.5, 0.68))
            col = n.mix(col, (0.62, 0.6, 0.54), n.mul(salt, 0.35))
            rough = n.sub(rough, n.mul(wet, 0.1))
        brick, _, bn = n.scan("damaged_plaster", 0.9)
        blown = n.mul(n.ss(n.noise(1.35, 7.0, rough=0.6), 0.56, 0.6), n.ss(wick, f + 1.2, f + 0.75))
        col = n.mix(col, n.mix(brick, (0.75, 0.62, 0.5), 1.0, "MULTIPLY"), blown)
        height = n.sub(height, n.mul(blown, 1.6))
        drip = n.mul(n.ss(n.noise(10.0, 3.0, stretch=(1, 1, 0.04)), 0.6, 0.72), n.ss(n.z, 1.2, 2.6))
        col = n.mix(col, (0.66, 0.56, 0.4), n.mul(drip, 0.5), "MULTIPLY")
    return n.shader(out, col, rough, n.bump(height, 0.5, 0.006))


def velvet(n, out, k):
    c = k.get("color", [0.3, 0.16, 0.035])
    pile, _, wn = n.scan("velour_velvet", 1.0)
    nap = n.noise(5.0, 5.0)
    col = n.mix([x * 0.62 for x in c], [min(1, x * 1.2) for x in c], nap)
    sheen, rough = 0.8, 0.9
    f = _flood()
    if f > 0:
        wet = n.flooded(f + k.get("wick", 0.28), 0.22, 0.05)
        col = n.mix(col, (0.3, 0.28, 0.25), wet, "MULTIPLY")
        rim = n.mul(wet, n.flooded(f + k.get("wick", 0.28) - 0.1, 0.22, 0.05))
        col = n.mix(col, (0.1, 0.085, 0.06), n.mul(n.sub(wet, rim), 0.6))
        sheen = n.sub(0.8, n.mul(wet, 0.7))
        rough = n.sub(0.9, n.mul(wet, 0.32))
    return n.shader(out, col, rough, n.normal(wn, 0.35), **{"Sheen Weight": sheen, "Sheen Roughness": 0.35, "Sheen Tint": (*[min(1, x * 2.2) for x in c],)})


def wood(n, out, k):
    """Timber from a scan, waxed ("gloss" 1) or bare (0), its grain along the UVs' x."""
    diff, _, wn = n.scan(k.get("ph", "old_wood_floor"), k.get("scale", 1.0), k.get("rot", 0.0))
    t = k.get("tint", [1, 1, 1])
    col = n.mix(diff, t, 1.0, "MULTIPLY") if max(t) <= 1 else n.mix(diff, t, 1.0, "MULTIPLY")
    if k.get("contrast"):
        g = n.node("ShaderNodeGamma")
        n.nt.links.new(col, g.inputs["Color"])
        g.inputs["Gamma"].default_value = k["contrast"]
        col = g.outputs["Color"]
    gl = k.get("gloss", 0.5)
    hand = n.noise(3.5, 5.0)
    rough = n.add(0.62 - 0.42 * gl, n.mul(hand, 0.22))
    worn = n.mul(n.edges(0.005), n.ss(n.noise(6.0, 5.0), 0.4, 0.65))
    col = n.mix(col, (0.3, 0.2, 0.12), n.mul(worn, 0.5))
    f = _flood()
    if f > 0 and not k.get("dry"):
        low = n.flooded(f + 0.03, 0.1, 0.05)                      # the wax gone white, the veneer grey and swollen
        bloom = n.mul(low, n.ss(n.noise(5.0, 7.0), 0.4, 0.68))
        col = n.mix(col, (0.24, 0.22, 0.19), n.mul(bloom, k.get("bloom", 0.65)))
        rough = n.add(rough, n.mul(bloom, 0.35))
        col = n.mix(col, (0.62, 0.6, 0.56), n.mul(low, 0.7), "MULTIPLY")
    return n.shader(out, col, rough, n.normal(wn, k.get("bump", 0.5)), **{"Coat Weight": 0.25 * gl, "Coat Roughness": 0.18})


def planks(n, out, k):
    """The floor the water lay on: oak gone nearly black, still wet, silt in the joints and the low spots."""
    diff, _, wn = n.scan("old_wood_floor", 1.0)
    vc = n.node("ShaderNodeVertexColor", layer_name="tone")      # (each plank its own shade: manor.floor)
    sep = n.node("ShaderNodeSeparateColor")
    n.nt.links.new(vc.outputs["Color"], sep.inputs["Color"])
    col = n.mix(diff, k.get("tint", [4.6, 3.5, 2.5]), 1.0, "MULTIPLY")
    col = n.mix(n.mix(col, (0.5, 0.47, 0.44), 1.0, "MULTIPLY"), n.mix(col, (1.5, 1.42, 1.3), 1.0, "MULTIPLY"), sep.outputs["Red"])
    dry = n.ss(n.noise(0.55, 4.0), 0.5, 0.68)                      # where it has begun to dry, it goes pale and matt
    col = n.mix(col, n.mix(col, (1.7, 1.66, 1.6), 1.0, "MULTIPLY"), dry)
    silt = n.mul(n.ss(n.noise(1.1, 7.0, rough=0.65), 0.52, 0.72), n.ss(n.noise(38.0, 5.0), 0.3, 0.62))
    col = n.mix(col, (0.17, 0.145, 0.105), n.mul(silt, 0.8))
    rough = n.add(n.add(0.2, n.mul(n.noise(14.0, 6.0), 0.16)), n.add(n.mul(dry, 0.32), n.mul(silt, 0.4)))
    grit = n.bump(silt, 0.35, 0.002, n.normal(wn, 0.55))
    return n.shader(out, col, rough, grit)


def marble(n, out, k):
    """A polished stone: two sets of veins, warped, one broad and one fine."""
    c, v = k.get("color", [0.1, 0.02, 0.018]), k.get("vein", [0.62, 0.55, 0.48])
    warp = n.node("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value, warp.inputs["Detail"].default_value = k.get("scale", 2.6), 7.0
    tc = n.node("ShaderNodeTexCoord")
    n.nt.links.new(tc.outputs["Object"] if k.get("local") else n.P, warp.inputs["Vector"])
    f1 = n.math("ABSOLUTE", n.sub(warp.outputs["Fac"], 0.5))
    f2 = n.math("ABSOLUTE", n.sub(n.noise(k.get("scale", 2.6) * 3.1, 8.0), 0.5))
    veins = n.math("MAXIMUM", n.mul(n.ss(f1, 0.022, 0.0), 0.85), n.mul(n.ss(f2, 0.012, 0.0), 0.45))
    cloud = n.noise(1.3, 5.0)
    col = n.mix([x * 0.55 for x in c], [min(1, x * 1.45) for x in c], cloud)
    col = n.mix(col, v, n.mul(veins, k.get("veins", 0.8)))
    rough = n.add(k.get("rough", 0.12), n.mul(n.noise(18.0, 6.0), 0.14))
    return n.shader(out, col, rough)


def delft(n, out, k):
    """Tiles 13 cm square, sixteen drawings laid at random (each tile picks its own from the sheet), the
    joints lime mortar gone grey."""
    size = k.get("size", 0.13)
    tc = n.node("ShaderNodeTexCoord")
    vm = n.node("ShaderNodeVectorMath", operation="SCALE")
    n.nt.links.new(tc.outputs["UV"], vm.inputs[0])
    vm.inputs["Scale"].default_value = 1 / size
    fl = n.node("ShaderNodeVectorMath", operation="FLOOR")
    fr = n.node("ShaderNodeVectorMath", operation="FRACTION")
    n.nt.links.new(vm.outputs["Vector"], fl.inputs[0])
    n.nt.links.new(vm.outputs["Vector"], fr.inputs[0])
    wn = n.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    n.nt.links.new(fl.outputs["Vector"], wn.inputs["Vector"])
    pick = n.math("FLOOR", n.mul(wn.outputs["Value"], 15.999))
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(fr.outputs["Vector"], sep.inputs[0])
    joint = 0.018
    def inner(s): return n.math("DIVIDE", n.sub(s, joint), 1 - 2 * joint, True)
    comb = n.node("ShaderNodeCombineXYZ")
    n.nt.links.new(n.mul(n.add(n.math("MODULO", pick, 4.0), n.mul(n.add(inner(sep.outputs["X"]), 0.004), 0.992)), 0.25), comb.inputs["X"])
    n.nt.links.new(n.mul(n.add(n.math("FLOOR", n.math("DIVIDE", pick, 4.0)), n.mul(n.add(inner(sep.outputs["Y"]), 0.004), 0.992)), 0.25), comb.inputs["Y"])
    col = n.image(ART / "delft.png", comb.outputs["Vector"], True, "Linear")
    edge = n.math("MINIMUM", n.math("MINIMUM", sep.outputs["X"], n.sub(1.0, sep.outputs["X"])),
                  n.math("MINIMUM", sep.outputs["Y"], n.sub(1.0, sep.outputs["Y"])))
    mort = n.ss(edge, joint + 0.006, joint - 0.006)
    chip = n.ss(n.add(n.mul(n.noise(40.0, 4.0), 0.06), n.mul(edge, -1.0)), 0.004, 0.014)
    col = n.mix(col, (0.93, 0.92, 0.88), n.mul(wn.outputs["Value"], 0.25), "MULTIPLY")
    col = n.mix(col, (0.32, 0.22, 0.15), n.mul(chip, 0.75))
    col = n.mix(col, (0.2, 0.185, 0.16), mort)
    rough = n.add(n.add(0.1, n.mul(mort, 0.7)), n.mul(n.noise(9.0, 5.0), 0.1))
    tilt = n.mul(n.sub(wn.outputs["Value"], 0.5), 0.0)
    return n.shader(out, col, rough, n.bump(n.add(n.mul(mort, -1.0), tilt), 0.5, 0.003), **{"Coat Weight": 0.3, "Coat Roughness": 0.05})


def garment(n, out, k):
    """Cloth as it was photographed (tools/art/coats.py): the hem drank, and went dark and close; dry above."""
    col = n.image(COATS / f"{k['image']}.jpg", n.uv(), ext="EXTEND")
    h = n.grey(col)
    col = n.mix(n.mix(col, n.grey(col), 0.18), [k.get("value", 1.0)] * 3, 1.0, "MULTIPLY")      # (its dyes a little tired)
    rough, f = 0.86, _flood()
    if f > 0:
        wet = n.flooded(f + 0.3, 0.3, 0.09)
        col = n.mix(col, (0.42, 0.39, 0.34), wet, "MULTIPLY")
        rough = n.sub(rough, n.mul(wet, 0.34))
    return n.shader(out, col, rough, n.bump(h, 0.12, 0.002), **{"Specular IOR Level": 0.35, "Sheen Weight": 0.12, "Sheen Roughness": 0.5})


def picture_file(image):
    own = ART / f"{image}.png"        # (painted here, or a real one out of copyright: tools/assets/photos.json)
    return own if own.exists() else PHOTOS / f"{image}.jpg"


def picture(n, out, k):
    col = n.image(picture_file(k["image"]), n.uv(), ext="EXTEND")
    h = n.grey(col)
    return n.shader(out, n.mix(col, [k.get("value", 1.0)] * 3, 1.0, "MULTIPLY"), 0.3, n.bump(h, 0.25, 0.002), **{"Coat Weight": 0.35, "Coat Roughness": 0.12})


def film(n, out, k):
    """Standing water a few millimetres deep: you see the floor through it from above and the room in it
    from low down. (Fresnel by hand over a tinted clear layer, so light still reaches the boards.)"""
    nt = n.nt
    rip = n.add(n.mul(n.noise(2.6, 3.0), 1.0), n.mul(n.noise(11.0, 3.0), 0.22))
    if k.get("rain"):   # rings of drops all over it, and a run on it toward the canal
        rip = n.add(rip, n.add(n.mul(n.noise(34.0, 2.0), 0.16 * k["rain"]), n.mul(n.noise(5.0, 4.0, stretch=(1.0, 0.35, 1.0)), 0.5 * k["rain"])))
    nrm = n.bump(rip, k.get("ripple", 0.05), 0.02)
    fr = n.node("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.36
    nt.links.new(nrm, fr.inputs["Normal"])
    gl = n.node("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = k.get("rough", 0.012)
    nt.links.new(nrm, gl.inputs["Normal"])
    scum = n.ss(n.noise(1.7, 8.0, rough=0.7), 0.6, 0.78)           # an oily skin and floating dust, in rafts
    tr = n.node("ShaderNodeBsdfTransparent")
    n.put(k.get("tint", [0.86, 0.82, 0.7]), tr.inputs["Color"])
    df = n.node("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (*k.get("silt", (0.13, 0.12, 0.095)), 1)
    m0, m1 = n.node("ShaderNodeMixShader"), n.node("ShaderNodeMixShader")
    nt.links.new(n.add(n.mul(scum, 0.3), k.get("mud", 0.0)), m0.inputs[0])
    nt.links.new(tr.outputs[0], m0.inputs[1])
    nt.links.new(df.outputs[0], m0.inputs[2])
    nt.links.new(fr.outputs[0], m1.inputs[0])
    nt.links.new(m0.outputs[0], m1.inputs[1])
    nt.links.new(gl.outputs[0], m1.inputs[2])
    nt.links.new(m1.outputs[0], out.inputs["Surface"])
    return m1


def falling(n, out, k):
    """Water running over an edge: streaks of white in a clear sheet, torn into strings."""
    st = n.mul(n.ss(n.noise(9.0, 3.0, stretch=(1, 1, 0.12)), 0.46, 0.66), n.ss(n.noise(40.0, 3.0, stretch=(1, 1, 0.08)), 0.36, 0.6))
    d = n.node("ShaderNodeBsdfPrincipled")
    d.inputs["Base Color"].default_value = (0.5, 0.54, 0.55, 1)
    d.inputs["Roughness"].default_value = 0.25
    t = n.node("ShaderNodeBsdfTransparent")
    m = n.node("ShaderNodeMixShader")
    n.nt.links.new(st, m.inputs[0])
    n.nt.links.new(t.outputs[0], m.inputs[1])
    n.nt.links.new(d.outputs[0], m.inputs[2])
    n.nt.links.new(m.outputs[0], out.inputs["Surface"])
    return m


def blaze(n, out, k):
    """A room on fire seen through its window: white-yellow low down, tongues of orange, smoke at the top."""
    tc = n.node("ShaderNodeTexCoord")
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    t = n.noise(2.4, 6.0, stretch=(1, 1, 0.45), rough=0.65)
    h = n.add(sep.outputs["Z"], n.mul(n.sub(t, 0.5), 1.3))
    c = n.mix((1.0, 0.62, 0.2), (1.0, 0.24, 0.03), n.ss(h, 0.15, 0.6))
    e = n.node("ShaderNodeEmission")
    n.put(c, e.inputs["Color"])
    n.put(n.mul(n.add(n.ss(h, 0.95, 0.2), 0.03), k.get("strength", 12.0)), e.inputs["Strength"])
    n.nt.links.new(e.outputs[0], out.inputs["Surface"])
    return e


def vlam(n, out, k):
    """Fire coming out of a window and up the wall: tongues of it torn apart by the draught, white-yellow at the root, red where it
    lets go, nothing between them. On an upright card, its foot at the sill."""
    tc, sep, at = n.node("ShaderNodeTexCoord"), n.node("ShaderNodeSeparateXYZ"), n.node("ShaderNodeCombineXYZ")
    n.nt.links.new(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    n.put(n.mul(u, 1.5), at.inputs[0])
    n.put(n.mul(v, 0.95), at.inputs[1])
    at.inputs[2].default_value = k.get("seed", 1) * 2.3
    bend = n.mul(n.sub(n.noise(2.2, 3.0, vec=at.outputs[0]), 0.5), n.mul(v, 0.45))            # (the higher, the further it is blown about)
    at2 = n.node("ShaderNodeCombineXYZ")
    n.put(n.mul(n.add(u, bend), 2.9), at2.inputs[0])
    n.put(n.mul(v, 2.1), at2.inputs[1])
    at2.inputs[2].default_value = k.get("seed", 1) * 5.1
    tongue = n.noise(1.0, 3.0, vec=at2.outputs[0], rough=0.5)
    edge = n.mul(n.math("ABSOLUTE", n.sub(n.add(u, bend), 0.5)), 1.5)
    heat = n.sub(n.add(n.mul(n.sub(tongue, 0.5), 2.6), 0.86), n.add(n.mul(v, 1.2), n.math("POWER", edge, 3.0)))
    a = n.mul(n.ss(heat, 0.0, 0.34), n.ss(v, 0.0, 0.05))
    c = n.mix(n.mix((0.7, 0.03, 0.001), (1.0, 0.15, 0.008), n.ss(heat, 0.05, 0.5)), (1.0, 0.42, 0.07), n.ss(heat, 0.5, 1.15))
    em, tr, mx = n.node("ShaderNodeEmission"), n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeMixShader")
    n.put(c, em.inputs["Color"])
    n.put(n.mul(n.add(0.25, n.ss(heat, 0.0, 0.9)), k.get("strength", 6.0)), em.inputs["Strength"])
    n.put(a, mx.inputs[0])
    n.nt.links.new(tr.outputs[0], mx.inputs[1])
    n.nt.links.new(em.outputs[0], mx.inputs[2])
    n.nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return mx


def sooted(n, out, k):
    """Soot licked up a wall over a burning window: black at the foot of the patch, ragged, gone at its top."""
    tc = n.node("ShaderNodeTexCoord")
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    side = n.math("ABSOLUTE", n.sub(sep.outputs["X"], 0.5))
    a = n.mul(n.ss(n.add(sep.outputs["Z"], n.mul(n.noise(3.0, 6.0), 0.5)), 1.15, 0.3), n.ss(side, 0.5, 0.25))
    b = n.shader(out, (0.008, 0.007, 0.007), 0.95)
    n.nt.links.new(n.mul(a, 0.93), b.inputs["Alpha"])
    return b


def shade(n, out, k):
    """Silk over a bulb: brightest at the bulb's height, the pleats a little darker, going dim to the rims."""
    c, s = k.get("color", [1.0, 0.62, 0.3]), k.get("strength", 6.0)
    tc = n.node("ShaderNodeTexCoord")
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    mid = n.math("ABSOLUTE", n.sub(sep.outputs["Z"], 0.45))
    fall = n.add(0.35, n.mul(n.ss(mid, 0.55, 0.0), 0.65))
    e = n.node("ShaderNodeEmission")
    n.put(c, e.inputs["Color"])
    n.nt.links.new(n.mul(fall, s), e.inputs["Strength"])
    d = n.node("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (0.6, 0.5, 0.36, 1)
    a = n.node("ShaderNodeAddShader")
    n.nt.links.new(e.outputs[0], a.inputs[0])
    n.nt.links.new(d.outputs[0], a.inputs[1])
    n.nt.links.new(a.outputs[0], out.inputs["Surface"])
    return a


def spines(n, out, k):
    """The backs of books (UVs 0..1 across and up each; the "tone" attribute its colour, and in its alpha how
    it is bound): calf with raised bands and gold, cloth with a label, vellum with a name inked on."""
    vc = n.node("ShaderNodeVertexColor", layer_name="tone")
    tc = n.node("ShaderNodeTexCoord")
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["UV"], sep.inputs[0])
    u, v, bound = sep.outputs["X"], sep.outputs["Y"], vc.outputs["Alpha"]
    face = n.mul(n.ss(u, 0.0, 0.08), n.ss(u, 1.0, 0.92))
    rub = n.noise(9.0, 7.0)
    col = n.mix(n.mix(vc.outputs["Color"], (0.62, 0.6, 0.58), 1.0, "MULTIPLY"), n.mix(vc.outputs["Color"], (1.3, 1.24, 1.16), 1.0, "MULTIPLY"), n.ss(rub, 0.32, 0.68))
    rows = n.math("FRACT", n.add(n.mul(v, 5.6), 0.2))                         # five raised bands, a gold rule either side
    band = n.mul(n.ss(rows, 0.0, 0.05), n.ss(rows, 0.13, 0.08))
    rule = n.add(n.mul(n.ss(rows, 0.15, 0.165), n.ss(rows, 0.195, 0.18)), n.mul(n.ss(rows, 0.93, 0.945), n.ss(rows, 0.975, 0.96)))
    label = n.mul(n.mul(n.ss(v, 0.655, 0.665), n.ss(v, 0.79, 0.78)), n.ss(bound, 0.3, 0.4))
    word = n.mul(n.ss(n.noise(150.0, 1.0, vec=tc.outputs["UV"], stretch=(0.18, 1, 1)), 0.5, 0.54), n.mul(n.ss(v, 0.68, 0.69), n.ss(v, 0.765, 0.755)))
    word = n.mul(word, n.mul(n.ss(u, 0.18, 0.24), n.ss(u, 0.82, 0.76)))
    rich = n.ss(bound, 0.75, 0.9)
    worn = n.ss(n.noise(60.0, 5.0), 0.3, 0.5)
    gilt = n.mul(n.mul(face, worn), n.math("MAXIMUM", n.mul(rule, rich), n.mul(word, n.ss(bound, 0.3, 0.4)), True))
    col = n.mix(col, n.mix((0.09, 0.012, 0.01), (0.012, 0.03, 0.022), n.ss(n.noise(0.9, 0.0), 0.45, 0.55)), n.mul(n.mul(label, face), 0.85))
    col = n.mix(col, (0.24, 0.16, 0.09), n.mul(n.mul(n.edges(0.004), worn), 0.5))   # rubbed at the joints
    col = n.mix(col, (0.5, 0.34, 0.11), gilt)
    dust = n.mul(n.ss(n.z, 2.0, 4.0), 0.12)
    col = n.mix(col, (0.12, 0.11, 0.095), dust)
    rough, f = n.add(0.42, n.mul(rub, 0.24)), _flood()
    if f > 0:
        low = n.flooded(f, 0.03, 0.02)
        col = n.mix(col, n.mix(col, (0.52, 0.47, 0.4), 1.0, "MULTIPLY"), low)
        col = n.mix(col, (0.1, 0.085, 0.06), n.mul(low, n.mul(n.ss(n.noise(7.0, 7.0), 0.45, 0.66), 0.75)))   # silt, mould
        rough = n.add(rough, n.mul(low, 0.1))
        gilt = n.mul(gilt, n.sub(1.0, n.mul(low, 0.8)))
    h = n.add(n.mul(n.mul(band, rich), 1.0), n.mul(n.noise(260.0, 3.0), 0.08))
    return n.shader(out, col, n.sub(rough, n.mul(gilt, 0.2)), n.bump(h, 0.6, 0.0022), gilt)


def greenglass(n, out, k):
    """Green cased glass over a lit tube: glowing where the light is behind it, a hard shine on its back."""
    s = k.get("strength", 2.4)
    b = n.shader(out, (0.006, 0.12, 0.045), 0.08, None, 0.0, **{"Coat Weight": 1.0, "Coat Roughness": 0.03})
    tc = n.node("ShaderNodeTexCoord")
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    x = n.math("ABSOLUTE", n.sub(sep.outputs["X"], 0.5))
    b.inputs["Emission Color"].default_value = (0.03, 0.75, 0.25, 1)
    n.put(n.mul(n.add(0.35, n.mul(n.ss(x, 0.5, 0.05), 0.65)), s), b.inputs["Emission Strength"])
    return b


def pane(n, out, k):
    """Old window glass: clear, a little wavy, rain running down the outside, dirt in the corners. (A
    clear layer and a mirror by Fresnel: light comes through it, which refracting glass wouldn't let it.)"""
    nt = n.nt
    drops = n.ss(n.noise(95.0, 2.0, stretch=(1, 1, 0.45)), 0.6, 0.72)
    runs = n.mul(n.ss(n.noise(60.0, 2.0, stretch=(1, 1, 0.03)), 0.6, 0.68), n.ss(n.noise(3.0, 2.0), 0.45, 0.6))
    wet = n.math("MAXIMUM", drops, runs)
    nrm = n.bump(n.add(n.mul(n.noise(3.0, 2.0), 1.2), n.mul(wet, 0.25)), 0.35, 0.004)
    fr = n.node("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.5
    nt.links.new(nrm, fr.inputs["Normal"])
    gl = n.node("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.02
    nt.links.new(nrm, gl.inputs["Normal"])
    tr = n.node("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.86, 0.9, 0.9, 1)
    bend = n.node("ShaderNodeBsdfRefraction")   # a drop is a little lens
    bend.inputs["IOR"].default_value = 1.2
    nt.links.new(nrm, bend.inputs["Normal"])
    lp = n.node("ShaderNodeLightPath")
    m0, m1 = n.node("ShaderNodeMixShader"), n.node("ShaderNodeMixShader")
    nt.links.new(n.mul(n.mul(wet, 0.8), lp.outputs["Is Camera Ray"]), m0.inputs[0])
    nt.links.new(tr.outputs[0], m0.inputs[1])
    nt.links.new(bend.outputs[0], m0.inputs[2])
    nt.links.new(fr.outputs[0], m1.inputs[0])
    nt.links.new(m0.outputs[0], m1.inputs[1])
    nt.links.new(gl.outputs[0], m1.inputs[2])
    nt.links.new(m1.outputs[0], out.inputs["Surface"])
    return m1


def letter(n, out, k):
    """A written or printed sheet, the ink run: lines of "words", stained (UVs 0..1 on the sheet)."""
    tc = n.node("ShaderNodeTexCoord")
    sep = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    row = n.math("FRACT", n.mul(u, 26.0))
    line = n.mul(n.ss(row, 0.3, 0.42), n.ss(row, 0.78, 0.66))
    word = n.ss(n.noise(34.0, 1.0, vec=tc.outputs["UV"], stretch=(26 / 34, 1, 1)), 0.42, 0.5)
    edge = n.mul(n.mul(n.ss(v, 0.1, 0.12), n.ss(v, 0.92, 0.88)), n.mul(n.ss(u, 0.1, 0.11), n.ss(u, 0.86, 0.85)))
    ink = n.mul(n.mul(line, word), n.mul(edge, n.ss(n.noise(4.0, 4.0), 0.62, 0.42)))
    base = n.mix((0.3, 0.27, 0.2), (0.15, 0.12, 0.075), n.ss(n.noise(5.0, 6.0), 0.42, 0.7))
    v = k.get("value", 1.0)
    return n.shader(out, n.mix(n.mix(base, (0.05, 0.05, 0.06), n.mul(ink, 0.85)), (v, v, v), 1.0, "MULTIPLY"), 0.6)


def bark(n, out, k):
    """An old street tree's bark: the scan for its colour, furrows a finger deep running up it, their ridges broken
    into plates, black with rain on one side and green on the other. (UVs: x round the limb, y along it, in metres.)"""
    col, rough, nor = n.scan(k.get("ph", "bark_willow"), k.get("scale", 1.0))
    t = k.get("tint", [0.5, 0.5, 0.5])
    uv = n.uv()
    warp = n.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
    w = n.node("ShaderNodeTexNoise")
    w.inputs["Scale"].default_value, w.inputs["Detail"].default_value = 5.0, 4.0
    n.nt.links.new(uv, w.inputs["Vector"])
    n.nt.links.new(w.outputs["Color"], warp.inputs[0])
    warp.inputs[1].default_value = (0.05, 0.16, 0.0)
    n.nt.links.new(uv, warp.inputs[2])
    st = n.node("ShaderNodeVectorMath", operation="MULTIPLY")
    n.nt.links.new(warp.outputs[0], st.inputs[0])
    st.inputs[1].default_value = (24.0, 4.6, 1.0)
    v = n.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", voronoi_dimensions="2D")
    v.inputs["Scale"].default_value = 1.0
    n.nt.links.new(st.outputs[0], v.inputs["Vector"])
    plate = n.ss(v.outputs["Distance"], 0.0, 0.3)
    fine = n.noise(42.0, 8.0, vec=warp.outputs[0], stretch=(1.0, 0.3, 1.0), rough=0.66)
    c = n.mix(col, t, 1.0, "MULTIPLY")
    c = n.mix(n.mix(c, (0.16, 0.14, 0.13), 1.0, "MULTIPLY"), c, n.ss(plate, 0.05, 0.6))
    c = n.mix(c, (0.62, 0.62, 0.62), n.mul(n.ss(fine, 0.35, 0.7), 0.35), "OVERLAY")
    side = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(n.N, side.inputs[0])
    moss = n.mul(n.ss(side.outputs["Y"], 0.1, 0.8), n.mul(n.ss(n.noise(3.0, 7.0, rough=0.62), 0.44, 0.62), n.ss(n.z, 6.5, 1.0)))
    c = n.mix(c, n.mix((0.03, 0.042, 0.012), (0.075, 0.09, 0.025), fine), n.mul(moss, 0.75))
    wet = n.ss(n.noise(1.1, 5.0, stretch=(1, 1, 0.3)), 0.45, 0.65)
    c = n.mix(c, (0.5, 0.48, 0.46), wet, "MULTIPLY")
    h = n.add(n.mul(plate, 1.0), n.mul(fine, 0.35))
    normal = n.bump(h, 1.0, k.get("deep", 0.016), n.normal(nor, 1.4))
    return n.shader(out, c, n.sub(0.88, n.mul(wet, 0.38)), normal, **{"Specular IOR Level": 0.4})


RECIPES = {f.__name__: f for f in (paint, damask, lime, velvet, wood, planks, marble, delft, garment, bark, picture, film, shade, pane, letter, falling, blaze, vlam, sooted, spines, greenglass)}
# How builders.weather() treats each (its bevel in metres, how much grime and silt it takes on).
WEAR = {"bark": {"bevel": 0.0, "silt": 0.35, "grime": 0.0}, "paint": {"bevel": 0.0025, "silt": 0.55}, "damask": {"bevel": 0.0, "silt": 0.5}, "lime": {"bevel": 0.0, "silt": 0.6}, "velvet": {"bevel": 0.0, "silt": 0.06, "grime": 0.5}, "wood": {"bevel": 0.003, "silt": 0.45},
        "planks": {"bevel": 0.0, "grime": 0.45, "silt": 0.5}, "marble": {"bevel": 0.002, "silt": 0.5}, "delft": {"bevel": 0.0, "silt": 0.5}, "garment": {"bevel": 0.0, "grime": 0.15, "silt": 0.0}, "picture": {"bevel": 0.0, "grime": 0.0}, "letter": {"bevel": 0.0}, "spines": {"bevel": 0.0, "silt": 0.35, "grime": 0.5}, "greenglass": {"bevel": 0.0, "grime": 0.2, "silt": 0.0}, "falling": {"bevel": 0.0, "grime": 0.0}, "sooted": {"bevel": 0.0, "grime": 0.0}, "blaze": {"bevel": 0.0}}


def build(nt, out, key):
    return RECIPES[key["manor"]](Net(nt), out, key)
