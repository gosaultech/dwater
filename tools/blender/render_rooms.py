# damned_waters/tools/blender/render_rooms.py
# Purpose: render every camera shot of every room into two images:
#   <shot>_color.png    the pre-rendered background (Cycles, AgX)
#   <shot>_depth16.png  planar camera depth / the room's reach (DEPTH_MAX_M, or "render": {"reach"}), 16-bit grayscale
# Godot composites the 3D characters against the depth image, so a character
# walking behind a table is hidden by the *painted* table.
#
# Run (Blender app):   blender -b -P tools/blender/render_rooms.py -- --quality final
# Run (bpy module):    python tools/blender/render_rooms.py --quality preview
# Normally you run tools/pipeline/build_backgrounds.py, which calls this.
import argparse
import math
import os
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "pipeline"))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import builders  # noqa: E402
import house  # noqa: E402
import roomspec  # noqa: E402
from roomspec import g2b  # noqa: E402

REPO = HERE.parent.parent
HAZE = {"color": [0.045, 0.052, 0.068], "start": 12.0, "depth": 85.0, "strength": 0.5}   # a street's night air, by default
QUALITY = {  # samples, bounces, volumetric density
    "preview": dict(samples=16, bounces=4, volume=0.0, filter=1.0),   # (filter 1.0: crisp; at 1.5 every edge in a plate was a little soft)
    "ship": dict(samples=20, bounces=6, volume=0.0),
    "final": dict(samples=256, bounces=8, volume=0.012),
}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rooms", default="", help="comma list; default = all")
    ap.add_argument("--shots", default="", help="comma list of shot ids; default = all")
    ap.add_argument("--quality", choices=QUALITY, default="preview")
    ap.add_argument("--res", default="1280x720", help="must be 16:9")
    ap.add_argument("--out", default=str(REPO / "pipeline_out" / "renders"))
    ap.add_argument("--specs", default=str(REPO / "game" / "data" / "rooms"))
    ap.add_argument("--depth-only", action="store_true", help="only how far off everything is (the picture stays)")
    ap.add_argument("--light-only", action="store_true", help="only what the engine lights people by (probes, light grid)")
    ap.add_argument("--mist-only", action="store_true", help="only what hangs in the air, for the people in it (the depth plates must be there)")
    ap.add_argument("--gpu", action="store_true", help="try Metal/OptiX/CUDA/HIP")
    ap.add_argument("--samples", type=int, default=0, help="override the quality's samples (look development)")
    ap.add_argument("--filter", type=float, default=0.0, help="override the pixel filter's width in pixels (1.5 is soft, 1.0 crisp)")
    return ap.parse_args(argv)


def enable_gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            if any(d.type == backend for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                print(f"[render] GPU backend: {backend}")
                return True
        except TypeError:
            continue
    print("[render] no GPU backend found, using CPU")
    return False


def new_scene(spec, q, res):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builders.reset_material_cache()
    import kit
    kit.reset_models()
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.cycles.max_bounces = q["bounces"]
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.blur_glossy = 1.0
    s.world = make_world(spec, q)
    return s


def make_world(spec, q):
    """The room's sky (or its plain dark), as a world of its own."""
    world = bpy.data.worlds.new("world")
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    wc = spec.get("world", {"color": [0.01, 0.01, 0.015], "strength": 0.5})
    bg.inputs["Color"].default_value = (*wc["color"], 1)
    bg.inputs["Strength"].default_value = wc["strength"]
    out = world.node_tree.nodes.get("World Output") or world.node_tree.nodes.new("ShaderNodeOutputWorld")
    world.node_tree.links.new(bg.outputs[0], out.inputs["Surface"])
    if spec.get("sky"):
        sky_world(world.node_tree, spec["sky"], out)
    if q["volume"] > 0:
        vs = world.node_tree.nodes.new("ShaderNodeVolumeScatter")
        vs.inputs["Density"].default_value = q["volume"]
        world.node_tree.links.new(vs.outputs[0], out.inputs["Volume"])
    return world


def sky_world(nt, sky, out):
    """The sky: a CC0 HDRI panorama ("sky": {"hdri": id, "strength": light it gives, "camera": how
    bright it looks, "tint": [r, g, b], "rotation": degrees}). What the sky looks like and how much
    it lights the set are set apart (the light path's camera ray), like a backdrop lit for the lens."""
    import surfaces
    a = surfaces.asset(sky["hdri"])
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(Path(a["_dir"]) / a["hdr"]), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(sky.get("rotation", 0.0)))
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    col = env.outputs["Color"]
    if sky.get("tint"):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        mx.inputs["B"].default_value = (*sky["tint"], 1.0)
        nt.links.new(col, mx.inputs["A"])
        col = mx.outputs["Result"]
    lit, seen = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground")
    lit.inputs["Strength"].default_value = sky.get("strength", 1.0)
    seen.inputs["Strength"].default_value = sky.get("camera", sky.get("strength", 1.0))
    nt.links.new(col, lit.inputs["Color"])
    nt.links.new(col, seen.inputs["Color"])
    if sky.get("storm"):
        for l in list(seen.inputs["Color"].links):
            nt.links.remove(l)
        storm(nt, seen, sky["storm"], col)
    lp = nt.nodes.new("ShaderNodeLightPath")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], ms.inputs[0])
    nt.links.new(lit.outputs[0], ms.inputs[1])
    nt.links.new(seen.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])


def storm(nt, seen, cfg, col):
    """What the camera sees of the sky: torn storm cloud, its bellies lit by the city's fires low down where they burn,
    a colder break where the moon stands behind it. cfg: {"seed", "glow": [[azimuth, strength], ..], "moon": [azimuth,
    height], "light": how bright, "cloud": [its hollows, its bellies] (colours)}. A glow can bring its own colour as a third
    item: the red of a neon sign instead of fire. (Azimuths in degrees from the room's +x toward +z.)"""
    from manor_mats import Net
    n = Net(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    x, y, z = sep.outputs
    h = n.math("MAXIMUM", z, 0.0)
    flat = n.math("DIVIDE", 1.0, n.add(h, 0.16))                  # (the deck of cloud seen from under it: tighter toward the horizon)
    c = nt.nodes.new("ShaderNodeCombineXYZ")
    n.put(n.mul(x, flat), c.inputs[0])
    n.put(n.mul(y, n.mul(flat, 1.7)), c.inputs[1])
    c.inputs[2].default_value = cfg.get("seed", 1) * 3.7
    warp = nt.nodes.new("ShaderNodeVectorMath")
    warp.operation = "ADD"
    big = nt.nodes.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = 0.9, 4.0
    nt.links.new(c.outputs[0], big.inputs["Vector"])
    nt.links.new(c.outputs[0], warp.inputs[0])
    nt.links.new(big.outputs["Color"], warp.inputs[1])
    v = warp.outputs[0]
    deck = n.noise(1.15, 11.0, vec=v, rough=0.6)
    shred = n.noise(3.6, 9.0, vec=v, rough=0.66)
    thick = n.add(n.mul(deck, 0.72), n.mul(shred, 0.28))
    body = n.ss(thick, 0.4, 0.62)
    lip = n.mul(n.ss(thick, 0.42, 0.5), n.ss(thick, 0.6, 0.5))      # (where it thins, light comes through)
    k = cfg.get("light", 1.0)
    dark, pale = cfg.get("cloud", ((0.0075, 0.0095, 0.0155), (0.034, 0.036, 0.045)))
    out = n.mix(tuple(q * k for q in dark), tuple(q * k for q in pale), body)
    ma, mh = cfg.get("moon", [200, 0.5])
    a = math.radians(ma)
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(tc.outputs["Generated"], dot.inputs[0])
    up = math.sqrt(max(0.0, 1 - mh * mh))
    dot.inputs[1].default_value = (math.cos(a) * up, -math.sin(a) * up, mh)
    near = n.ss(dot.outputs["Value"], 0.72, 0.995)
    out = n.mix(out, (0.21 * k, 0.24 * k, 0.32 * k), n.mul(near, n.add(n.mul(lip, 0.85), 0.1)))
    for az, power, *own in cfg.get("glow", []):
        a = math.radians(az)
        d = n.add(n.mul(x, math.cos(a)), n.mul(y, -math.sin(a)))
        side = n.ss(d, 0.25, 0.98)
        low = n.math("POWER", n.sub(1.0, n.math("MINIMUM", n.mul(h, 1.55), 1.0)), 2.2)
        out = n.mix(out, tuple(q * k for q in (own[0] if own else (0.62, 0.2, 0.055))), n.mul(n.mul(side, low), n.mul(n.add(0.12, n.mul(body, 0.75)), power)))
    n.put(out, seen.inputs["Color"])
    seen.inputs["Strength"].default_value = 1.0


def bloom(s, cfg):
    """Lamps and lit signs bloom, as they do in a photograph at night (the compositor's glare);
    cfg: {"threshold", "strength", "size", "haze": {"color", "start", "depth", "strength"}} or None
    to switch it off (the depth pass must not bloom)."""
    if not cfg:
        s.use_nodes = False
        return
    s.use_nodes = True
    t = s.node_tree
    t.nodes.clear()
    rl = t.nodes.new("CompositorNodeRLayers")
    comp = t.nodes.new("CompositorNodeComposite")
    gl = t.nodes.new("CompositorNodeGlare")
    gl.glare_type = "BLOOM"
    for name, val in (("Threshold", cfg.get("threshold", 1.0)), ("Strength", cfg.get("strength", 0.6)),
                      ("Size", cfg.get("size", 0.6)), ("Saturation", cfg.get("saturation", 1.0))):
        if name in gl.inputs:
            gl.inputs[name].default_value = val
    t.links.new(rl.outputs["Image"], gl.inputs["Image"])
    out = gl.outputs["Image"]
    hz = cfg.get("haze")
    if hz:   # the night air: the far end of a street goes into the damp dark, as it does on a canal at night
        s.view_layers[0].use_pass_mist = True
        ms = s.world.mist_settings
        ms.start, ms.depth, ms.falloff = hz.get("start", 15.0), hz.get("depth", 90.0), "QUADRATIC"
        mul = t.nodes.new("CompositorNodeMath")
        mul.operation = "MULTIPLY"
        t.links.new(rl.outputs["Mist"], mul.inputs[0])
        mul.inputs[1].default_value = hz.get("strength", 0.45)
        mix = t.nodes.new("CompositorNodeMixRGB")
        mix.blend_type = "MIX"
        t.links.new(mul.outputs[0], mix.inputs["Fac"])
        t.links.new(out, mix.inputs[1])
        mix.inputs[2].default_value = (*hz.get("color", (0.05, 0.06, 0.08)), 1.0)
        out = mix.outputs["Image"]
    t.links.new(out, comp.inputs["Image"])


def add_light(spec_light, i):
    kind = spec_light["kind"]
    ld = bpy.data.lights.new(f"light_{i}", {"point": "POINT", "spot": "SPOT", "area": "AREA", "sun": "SUN"}[kind])
    ld.color = spec_light["color"]
    ld.energy = spec_light["blender_power"]
    ob = bpy.data.objects.new(f"light_{i}", ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.visible_camera = bool(spec_light.get("visible", False))   # a lamp lights the set; its panel isn't in the picture,
    ob.visible_transmission = ob.visible_camera                    # not even through a window
    ob.visible_glossy = not spec_light.get("unseen", False)         # ("unseen": nor does it show as a ball of light in the water)
    if kind == "sun":
        d = Vector(g2b(spec_light["dir_from"])).normalized()
        ob.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        ld.angle = math.radians(spec_light.get("angle", 1.0))
        return ob
    ob.location = g2b(spec_light["pos"])
    if kind == "point":
        ld.shadow_soft_size = spec_light.get("radius", 0.05)
    if kind == "area":
        ld.size = spec_light.get("size", 1.0)
    if kind == "spot":
        ld.shadow_soft_size = spec_light.get("radius", ld.shadow_soft_size)
        ld.spot_size = math.radians(spec_light.get("spot_angle", 60))
        ld.spot_blend = spec_light.get("blend", 0.4)          # (1: no edge to its pool at all)
    if "look_at" in spec_light:
        d = Vector(g2b(spec_light["look_at"])) - ob.location
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if spec_light.get("also"):
        ob["also"] = ",".join(spec_light["also"])
    if spec_light.get("spare"):
        ob["spare"] = ",".join(spec_light["spare"])
    if spec_light.get("water"):
        through_water(ld, **spec_light["water"])
    return ob


def through_water(ld, scale=9.0, depth=0.75, seed=1.0):
    """A lamp whose light has come up through a moving surface: bright threads and dim cells between them, wandering over
    whatever it falls on ("water": {"scale": cells across one lamp's height of throw, "depth": how dark the cells, "seed"}).
    ELI5: the dancing net of light on the ceiling over a swimming pool."""
    from manor_mats import Net
    ld.use_nodes = True
    nt = ld.node_tree
    n = Net(nt)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Normal"], sep.inputs[0])                       # (which way this ray leaves the lamp, in the lamp's own axes)
    away = n.math("MAXIMUM", n.math("ABSOLUTE", sep.outputs[2]), 0.05)
    at = nt.nodes.new("ShaderNodeCombineXYZ")
    n.put(n.math("DIVIDE", sep.outputs[0], away), at.inputs[0])
    n.put(n.math("DIVIDE", sep.outputs[1], away), at.inputs[1])
    at.inputs[2].default_value = seed
    bent, warp = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeTexNoise")
    bent.operation = "MULTIPLY_ADD"
    warp.inputs["Scale"].default_value, warp.inputs["Detail"].default_value = scale * 0.55, 2.0
    nt.links.new(at.outputs[0], warp.inputs["Vector"])
    nt.links.new(warp.outputs["Color"], bent.inputs[0])
    bent.inputs[1].default_value = (1.6 / scale,) * 3
    nt.links.new(at.outputs[0], bent.inputs[2])
    nets = []
    for k in (1.0, 1.73):                                                  # (two nets of threads, one finer, crossing)
        v = nt.nodes.new("ShaderNodeTexVoronoi")
        v.feature = "DISTANCE_TO_EDGE"
        v.inputs["Scale"].default_value = scale * k
        nt.links.new(bent.outputs[0], v.inputs["Vector"])
        nets.append(n.math("POWER", n.ss(v.outputs["Distance"], 0.34, 0.0), 2.6))
    net = n.add(n.mul(nets[0], 0.72), n.mul(nets[1], 0.45))
    em = next(q for q in nt.nodes if q.type == "EMISSION")
    n.put(n.add(1.0 - depth, n.mul(net, depth * 3.4)), em.inputs["Strength"])


def add_camera(shot):
    """Vertical sensor fit + lens from vertical FOV == Godot Camera3D KEEP_HEIGHT."""
    cd = bpy.data.cameras.new(f"cam_{shot['id']}")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24.0
    cd.lens = cd.sensor_height / (2.0 * math.tan(math.radians(shot["fov"]) / 2.0))
    cd.clip_start, cd.clip_end = 0.05, 900.0   # (a city's skyline; the depth plates stop at DEPTH_MAX_M anyway)
    ob = bpy.data.objects.new(f"cam_{shot['id']}", cd)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = g2b(shot["pos"])
    d = Vector(g2b(shot["look_at"])) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def depth_material(reach=roomspec.DEPTH_MAX_M):
    """Emission = planar view depth / reach. With the Raw view transform the
    number lands in the PNG untouched: this *is* a measuring tape, not a picture."""
    m = bpy.data.materials.new("depth_override")
    m.cycles.emission_sampling = "NONE"   # a tape measure, not a lamp: else every triangle joins the light tree (GBs)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    cd = nt.nodes.new("ShaderNodeCameraData")
    dv = nt.nodes.new("ShaderNodeMath")
    dv.operation, dv.use_clamp = "DIVIDE", True
    dv.inputs[1].default_value = reach
    em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(cd.outputs["View Z Depth"], dv.inputs[0])
    nt.links.new(dv.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def render_beauty(s, q, path, exposure=0.6, glow=None):
    s.view_layers[0].material_override = None
    bloom(s, glow)
    s.cycles.samples = q["samples"]
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.filter_width = q.get("filter", 1.5)
    s.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast", "None"):
        try:
            s.view_settings.look = look
            break
        except TypeError:
            continue
    s.view_settings.exposure = exposure
    s.render.dither_intensity = 1.0
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.color_depth = "8"
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def render_depth(s, path, depth_mat, world_white, hide=(), bits="16"):
    bloom(s, None)
    for ob in hide:
        ob.hide_render = True
    keep_world = s.world
    s.world = world_white
    s.view_layers[0].material_override = depth_mat
    s.cycles.samples = 1
    s.cycles.use_denoising = False
    s.cycles.filter_width = 0.01  # no anti-aliasing: edges must not blend depths
    s.view_settings.view_transform = "Raw"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0.0
    s.render.dither_intensity = 0.0
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "BW"
    s.render.image_settings.color_depth = bits
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    s.world = keep_world
    s.view_layers[0].material_override = None
    for ob in hide:
        ob.hide_render = False


def air(spec):
    """The room's own air ("render": {"air": density}): dust and damp that a beam shows up in. A box of
    it just inside the walls (the whole world's would fog the street too); kept out of the depth pass."""
    d = spec.get("render", {}).get("air", 0.0)
    if d <= 0:
        return None
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    ox, oz = house.origin(spec)
    m = bpy.data.materials.new("air")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Density"].default_value, vs.inputs["Anisotropy"].default_value = d, 0.68
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(vs.outputs[0], out.inputs["Volume"])
    e = 0.02
    lo, hi = spec["render"].get("air_box") or ((x0 + e, 0.03, z0 + e), (x1 - e, spec["height"] - e, z1 - e))   # (a street: just round its beam)
    ob = builders.box_aabb("air", (lo[0] + ox, lo[1], lo[2] + oz), (hi[0] + ox, hi[1], hi[2] + oz), m)
    coll = bpy.data.collections.get("room_" + spec["id"])   # (the room's lamps light only what's in its collection)
    if coll:
        coll.objects.link(ob)
    for L in bpy.data.objects:                             # ("spare": ["air"]: a lamp that stands in for a whole fire: no projector's beam in the mist)
        but = L.light_linking.receiver_collection if "air" in str(L.get("spare", "")).split(",") else None
        if but:
            but.objects.link(ob)
            but.collection_objects[-1].light_linking.link_state = "EXCLUDE"
    return ob


# ── What the engine needs to light people by (engine/src/game_light.cpp) ──────────
def save_png(path, rgba):
    """An 8-bit PNG straight from numbers (H, W, 3 or 4), no colour management in the way."""
    import struct
    import zlib
    h, w, c = rgba.shape
    raw = b"".join(b"\0" + rgba[y].tobytes() for y in range(h))
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6 if c == 4 else 2, 0, 0, 0)) +
                           chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def render_probe(s, spec, shot, path, hide=()):
    """All round the middle of the shot's floor at chest height, 256 x 128: bounce light and reflections for
    whoever stands there. Stored as the square root of a sixteenth of the light, before exposure."""
    import numpy as np
    ox, oz = house.origin(spec)
    (x0, z0), (x1, z1) = shot["zone"]["min"], shot["zone"]["max"]
    at = shot.get("probe") or [(x0 + x1) / 2, 1.25, (z0 + z1) / 2]
    cd = bpy.data.cameras.new("probe")
    cd.type = "PANO"
    cd.panorama_type = "EQUIRECTANGULAR"
    cd.clip_start, cd.clip_end = 0.05, 900.0
    ob = bpy.data.objects.new("probe", cd)
    s.collection.objects.link(ob)
    ob.location = g2b((at[0] + ox, at[1], at[2] + oz))
    ob.rotation_euler = (math.radians(90), 0, 0)
    keep = (s.camera, s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.cycles.use_denoising)
    bloom(s, None)
    for o in hide:
        o.hide_render = True
    s.camera, s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.cycles.use_denoising = ob, 256, 128, 40, True
    s.render.image_settings.file_format = "OPEN_EXR"
    s.render.image_settings.color_mode, s.render.image_settings.color_depth = "RGB", "32"
    tmp = str(path) + ".exr"
    s.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp)
    px = np.empty(256 * 128 * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    os.remove(tmp)
    lin = px.reshape(128, 256, 4)[::-1, :, :3]
    save_png(path, np.ascontiguousarray((np.sqrt(np.clip(lin / 16.0, 0, 1)) * 255 + 0.5).astype(np.uint8)))
    s.camera, s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.cycles.use_denoising = keep
    for o in hide:
        o.hide_render = False


def render_mist(s, path, depth):
    """What hangs in the air between this shot's lens and its set, small and alone (tools/pipeline/mist.py), for the people the
    engine draws in it. Needs the shot's depth plate."""
    import mist
    import numpy as np
    vl, r = s.view_layers[0], s.render
    keep = (r.resolution_x, r.resolution_y, s.cycles.samples, s.cycles.use_denoising)
    vl.material_override = None
    vl.cycles.use_pass_volume_direct = vl.cycles.use_pass_volume_indirect = True
    s.use_nodes = True
    t = s.node_tree
    t.nodes.clear()
    rl, add, out = (t.nodes.new("CompositorNode" + n) for n in ("RLayers", "MixRGB", "Composite"))
    add.blend_type = "ADD"
    add.inputs[0].default_value = 1.0
    t.links.new(rl.outputs["VolumeDir"], add.inputs[1])
    t.links.new(rl.outputs["VolumeInd"], add.inputs[2])
    t.links.new(add.outputs[0], out.inputs[0])
    r.resolution_x, r.resolution_y, s.cycles.samples, s.cycles.use_denoising = mist.W, mist.H, 96, False
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "OPEN_EXR", "RGB", "32"
    r.filepath = tmp = str(path) + ".exr"
    bpy.ops.render.render(write_still=True)

    def pixels(f):
        im = bpy.data.images.load(f)
        im.colorspace_settings.name = "Non-Color"
        px = np.empty(im.size[0] * im.size[1] * im.channels, np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(im.size[1], im.size[0], im.channels)[::-1]
        bpy.data.images.remove(im)
        return px
    light = pixels(tmp)[..., :3]
    os.remove(tmp)
    far = mist.shrink(pixels(str(depth))[..., 0])
    save_png(path, mist.pack(mist.smooth(np.clip(light, 0, 8), far), far))      # (96 samples leave grain, which would blotch whoever stands in it)
    r.resolution_x, r.resolution_y, s.cycles.samples, s.cycles.use_denoising = keep
    vl.cycles.use_pass_volume_direct = vl.cycles.use_pass_volume_indirect = False
    s.use_nodes = False


GRID_H = (0.15, 0.7, 1.25, 1.8)


def light_grid(s, spec, path, room_id, cell=0.05):
    """For the first four lamps, how much of each reaches every spot of the room (0 none .. 255 all of it):
    a sheet of paper that light shines through, held level at each of four heights and photographed from
    above with only those lamps on, one in red, one in green, one in blue; then again with nothing
    allowed to cast a shadow, and the one divided by the other. RGBA = lamps 0 to 3, heights stacked."""
    import numpy as np
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    ox, oz = house.origin(spec)
    W, D = x1 - x0, z1 - z0
    cell = max(cell, math.sqrt(W * D / 30000.0))
    nx, nz = int(W / cell) + 1, int(D / cell) + 1
    lamps = [o for o in bpy.data.objects if o.type == "LIGHT"]
    coll = bpy.data.collections.get("room_" + room_id)
    mine = [o for o in lamps if coll and o.name in coll.objects and o.name.split(".")[0].startswith("light_")]
    mine = sorted(mine, key=lambda o: int(o.name.split(".")[0].split("_")[1]))[:4]
    m = bpy.data.materials.new("paper")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    df, tr, add, out = (nt.nodes.new(k) for k in ("ShaderNodeBsdfDiffuse", "ShaderNodeBsdfTranslucent", "ShaderNodeAddShader", "ShaderNodeOutputMaterial"))
    for n in (df, tr):
        n.inputs["Color"].default_value = (1, 1, 1, 1)
    nt.links.new(df.outputs[0], add.inputs[0])
    nt.links.new(tr.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    sheet = builders.box_b("paper", (0, 0, 0), (W, D, 0.0), m)
    sheet.data = sheet.data.copy()
    sheet.data.clear_geometry()
    sheet.data.from_pydata([(-W / 2, -D / 2, 0), (W / 2, -D / 2, 0), (W / 2, D / 2, 0), (-W / 2, D / 2, 0)], [], [(0, 1, 2, 3)])
    if coll:
        coll.objects.link(sheet)
    cd = bpy.data.cameras.new("grid")
    cd.type, cd.ortho_scale, cd.clip_start, cd.clip_end = "ORTHO", max(W, D), 0.01, 50.0
    cam = bpy.data.objects.new("grid", cd)
    s.collection.objects.link(cam)
    solid = [o for o in bpy.data.objects if o.type == "MESH" and o is not sheet]
    seen, shade = [o.visible_camera for o in solid], [o.visible_shadow for o in solid]
    power, colour = [o.data.energy for o in lamps], [tuple(o.data.color) for o in lamps]
    keep = (s.camera, s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.world, s.render.use_persistent_data)
    for o in solid:
        o.visible_camera = False
    sheet.visible_shadow = False
    s.camera, s.render.resolution_x, s.render.resolution_y = cam, nx, nz
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 24, False, 0
    s.world, s.render.use_persistent_data = white_world(0.0), True
    bloom(s, None)
    s.render.image_settings.file_format = "OPEN_EXR"
    s.render.image_settings.color_mode, s.render.image_settings.color_depth = "RGB", "32"
    tmp = str(path) + ".exr"

    def shoot(group, y):
        for o in lamps:
            o.data.energy = 0.0
        for k, o in enumerate(group):
            o.data.energy, o.data.color = power[lamps.index(o)], tuple(1.0 if c == k else 0.0 for c in range(3))
        at = Vector(g2b(((x0 + x1) / 2 + ox, y, (z0 + z1) / 2 + oz)))
        sheet.location, cam.location, cam.rotation_euler = at, at + Vector((0, 0, 1.0)), (0, 0, 0)
        s.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(tmp)
        px = np.empty(nx * nz * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        return px.reshape(nz, nx, 4)[::-1, :, :3]

    groups = [g for g in (mine[:3], mine[3:]) if g]
    lit = {(g, y): shoot(groups[g], y) for g in range(len(groups)) for y in GRID_H}
    for o in solid:
        o.visible_shadow = False
    free = {(g, y): shoot(groups[g], y) for g in range(len(groups)) for y in GRID_H}
    grid = np.full((nz * 4, nx, 4), 255, np.uint8)
    for g, group in enumerate(groups):
        for hi, y in enumerate(GRID_H):
            a, b = lit[(g, y)], free[(g, y)]
            for k in range(len(group)):
                top = max(float(b[..., k].max()), 1e-9)
                r = np.where(b[..., k] > top * 1e-4, a[..., k] / np.maximum(b[..., k], 1e-9), 1.0)
                grid[hi * nz:(hi + 1) * nz, :, g * 3 + k] = (np.clip(r, 0, 1) * 255 + 0.5).astype(np.uint8)
    save_png(path, grid)
    os.remove(tmp)
    for o, v, w in zip(solid, seen, shade):
        o.visible_camera, o.visible_shadow = v, w
    for o, e, c in zip(lamps, power, colour):
        o.data.energy, o.data.color = e, c
    bpy.data.objects.remove(sheet)
    s.camera, s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.world, s.render.use_persistent_data = keep


def wet_material():
    """White where a pixel shows standing water (manor.film marks it by its pass index), black elsewhere."""
    m = bpy.data.materials.new("wet_override")
    m.cycles.emission_sampling = "NONE"
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    info, eq, em, out = (nt.nodes.new(k) for k in ("ShaderNodeObjectInfo", "ShaderNodeMath", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    eq.operation = "COMPARE"
    eq.inputs[1].default_value, eq.inputs[2].default_value = 7.0, 0.1   # (manor.WET_INDEX)
    nt.links.new(info.outputs["Object Index"], eq.inputs[0])
    nt.links.new(eq.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def white_world(level=1.0):
    w = bpy.data.worlds.new("depth_world")
    if w.node_tree is None:
        w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (level, level, level, 1)
    bg.inputs["Strength"].default_value = 1.0
    out = w.node_tree.nodes.get("World Output") or w.node_tree.nodes.new("ShaderNodeOutputWorld")
    w.node_tree.links.new(bg.outputs[0], out.inputs["Surface"])
    return w


LITTER = {"leaflets", "luggage", "broken_glass", "bike"}


def build_room(spec, outside=True, rendering=None):
    """One room's set: its shell, its water, its street outside (outside=True), its props. A prop
    that "encloses" the room being rendered (a landmark's shell round the hall inside it) is left
    out: from inside, the room's own walls are the building."""
    slow = float(os.environ.get("DW_PROFILE", "0") or 0)   # DW_PROFILE=1: say what takes over a second to build
    t0 = time.time()
    builders.build_shell(spec)
    builders.build_water(spec)
    if outside:
        builders.build_exterior(spec, random.Random(spec["id"]))
    if slow and time.time() - t0 > slow:
        print(f"[build] {spec['id']} shell/outside {time.time() - t0:.1f}s")
    for p in spec.get("props", []):
        if rendering and rendering in p.get("encloses", []):
            continue
        if spec.get("_far") and (p.get("junk") or p.get("after") or p["type"] in LITTER):   # (too small to see from the next district)
            continue
        t1 = time.time()
        builders.build_prop(p, spec["height"])
        if slow and time.time() - t1 > slow:
            print(f"[build] {spec['id']} prop {p['type']} {p.get('model', '')} {time.time() - t1:.1f}s")
    return [add_light(light, i) for i, light in enumerate(spec.get("lights", []))]


def _place(spec, coll_name, outside, rendering=None):
    """Build one room into a collection of its own at its origin; its lights light only that
    collection (light linking)."""
    coll = bpy.data.collections.new(coll_name)
    bpy.context.scene.collection.children.link(coll)
    before = set(bpy.data.objects)
    lights = build_room(spec, outside=outside, rendering=rendering)
    ox, oz = house.origin(spec)
    off = Vector(g2b((ox, 0.0, oz)))
    held = {}                                              # which collections hold what, looked up once (asked of each object, it searches them all)
    for c in (bpy.context.scene.collection, *bpy.data.collections):
        if c is not coll:
            for o in c.objects:
                held.setdefault(o.as_pointer(), []).append(c)
    for ob in [o for o in bpy.data.objects if o not in before]:
        for c in held.get(ob.as_pointer(), ()):
            c.objects.unlink(ob)
        coll.objects.link(ob)
        if ob.parent is None:
            ob.location += off
    link_lights(lights, coll)


def link_lights(lights, coll):
    """A room's lamps light only what's in its collection; its soft fills can be kept out of the standing water (film_fills)."""
    for L in lights:
        L.light_linking.receiver_collection = coll
        if L.get("spare"):                                 # ("spare": ["lamel", ..]: what stands so near this lamp that it would burn out isn't lit by it; it still throws its shadow)
            but, names = bpy.data.collections.new(L.name + "_spares"), set(L["spare"].split(","))
            but.children.link(coll)
            for o in [o for o in coll.objects if o.name.split(".")[0] in names]:
                but.objects.link(o)
                but.collection_objects[-1].light_linking.link_state = "EXCLUDE"
            L.light_linking.receiver_collection = but
    film = [o for o in coll.objects if o.name.startswith("water_film")]
    fills = [L for L in lights if L.data.type == "AREA"]
    if film and fills:
        dry = bpy.data.collections.new(coll.name + "_dry")
        dry.children.link(coll)
        for o in film:
            dry.objects.link(o)
            dry.collection_objects[-1].light_linking.link_state = "EXCLUDE"
        FILLS.append((fills, coll, dry))


FILLS = []


def film_fills(seen):
    """Whether the standing water mirrors the room's soft fill lights. Seen low it does, and shines like water;
    from high up they'd lie in a puddle as a pale sheet, so such a shot says "film_fills": false."""
    for fills, coll, dry in FILLS:
        for L in fills:
            L.light_linking.receiver_collection = coll if seen else dry


def build_house(specs, room_id):
    """The whole storey `room_id` is on, each room at its origin, so an open doorway shows the
    real room beyond it. Each room's objects go in their own collection and its lights light only
    that collection (light linking): a lamp next door never spills through a doorway the game may
    show shut. Shared walls are built half by each room; doorways the game swings are left open.
    In the city, the next districts' streets are built too, to be seen down the street ("_far": their
    shops show a room behind the glass, not the room itself)."""
    import kit
    import metro  # noqa: F401  (a street's ground and canal can ask for these two's materials before any prop has brought them in)
    import museum  # noqa: F401
    FILLS.clear()
    skip = {r for r in os.environ.get("DW_SKIP", "").split(",") if r}   # (look development: leave these rooms out)
    storey = [r for r in house.storey_rooms(specs, room_id) if r == room_id or r not in skip]
    kit.preload([specs[r] for r in storey])
    for rid in storey:
        spec = dict(specs[rid])
        spec = house.dug(spec, [specs[r] for r in storey])
        spec["_shared"] = house.shared_sides(specs, rid)
        spec["_live"] = house.live_openings(specs, rid)
        spec["_stairs"] = house.stair_openings(specs, rid)
        if rid != room_id and spec.get("outdoor") and specs[room_id].get("outdoor"):
            spec = house.beyond(spec, specs[room_id])
        ext = spec.get("exterior")
        always = isinstance(ext, dict) and ext.get("always")   # (the world seen down a tunnel from next door)
        _place(spec, "room_" + rid, outside=rid == room_id or bool(always), rendering=room_id)
    cross_borders()
    if not specs[room_id].get("outdoor"):   # (from indoors only its own district's streets show)
        return
    for rid in house.neighbour_streets(specs, room_id):
        if rid in skip:
            continue
        _place(dict(house.beyond(specs[rid], specs[room_id]), _far=True, _far_solid=specs[room_id]["outdoor"].get("far_solid", False)), "far_" + rid, outside=False, rendering=room_id)


def cross_borders():
    """A lamp near the end of a street lights the next one's paving too ("also": ["rokin_zuid"]); each room's lamps otherwise light only
    their own things, and the ground would go black along a ruled line. Once every room stands."""
    for ob in [o for o in bpy.data.objects if o.type == "LIGHT" and o.get("also")]:
        rooms = [c for c in (bpy.data.collections.get("room_" + r) for r in ob["also"].split(",")) if c]
        if rooms and ob.light_linking.receiver_collection:
            both = bpy.data.collections.new(ob.name + "_also")
            for c in [ob.light_linking.receiver_collection, *rooms]:
                both.children.link(c)
            ob.light_linking.receiver_collection = both


def pictures_of(objects):
    """Every picture the materials of these objects use (each mesh, collection and material looked at once: a
    street is thousands of copies of a few hundred things)."""
    out, seen, mats, todo = set(), set(), set(), []
    stack = [objects]
    while stack:
        for ob in stack.pop():
            c = ob.instance_collection
            if c and c.name not in seen:
                seen.add(c.name)
                stack.append(list(c.all_objects))
            own = any(s.link == "OBJECT" for s in ob.material_slots)
            key = ob.name if own or ob.data is None else ob.data.name + ob.type
            if key not in mats:
                mats.add(key)
                todo += [s.material.node_tree for s in ob.material_slots if s.material and s.material.use_nodes]
    trees = set()
    while todo:
        tree = todo.pop()
        if tree in trees:
            continue
        trees.add(tree)
        for n in tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                out.add(n.image)
            elif n.type == "GROUP" and n.node_tree:
                todo.append(n.node_tree)
    return out


def spare_the_rest(room_id, px=1024):
    """What's beyond this room is seen through a window, a doorway or down the street: its pictures at half size look
    the same, and are most of what a render has to hold. Pictures this room uses too stay whole."""
    t0 = time.time()
    near = pictures_of(list(bpy.data.collections["room_" + room_id].all_objects))
    far, cut = pictures_of(list(bpy.context.scene.objects)) - near, 0
    for im in far:
        w, h = im.size
        if max(w, h) > px:
            im.scale(max(1, w * px // max(w, h)), max(1, h * px // max(w, h)))
            cut += 1
        else:
            im.buffers_free()
    print(f"[build] {room_id}: {len(near)} pictures of its own, {cut} of the {len(far)} beyond it halved, {time.time() - t0:.0f}s", flush=True)


def dim_beyond(room_id, k):
    """The next districts' lamps, lit windows and bulbs turned down to k of what they are in their own pictures ("render":
    {"beyond": 0.4}), so what stands at the end of a street doesn't outshine what the street is about. What this room uses too stays."""
    if k == 1.0:
        return
    walk = lambda obs: [q for o in obs for q in ([o] + (walk(o.instance_collection.all_objects) if o.instance_collection else []))]
    of = lambda obs: {s.material for o in obs for s in o.material_slots if s.material and s.material.use_nodes}
    far = walk([o for c in bpy.data.collections if c.name.startswith("far_") for o in c.all_objects])
    for d in {o.data for o in far if o.type == "LIGHT"}:
        d.energy *= k
    for m in of(far) - of(walk(bpy.data.collections["room_" + room_id].all_objects)):
        for n in [n for n in m.node_tree.nodes if n.type == "EMISSION"]:
            s = n.inputs["Strength"]
            if s.links:
                mul = m.node_tree.nodes.new("ShaderNodeMath")
                mul.operation, mul.inputs[1].default_value = "MULTIPLY", k
                m.node_tree.links.new(s.links[0].from_socket, mul.inputs[0])
                m.node_tree.links.new(mul.outputs[0], s)
            else:
                s.default_value *= k


def shots_of(spec):
    """The room's camera shots and its doors' views through the crack, moved to its origin."""
    ox, oz = house.origin(spec)
    out = []
    for shot in list(spec["shots"]) + house.peek_shots(spec):
        s = dict(shot)
        s["pos"] = [shot["pos"][0] + ox, shot["pos"][1], shot["pos"][2] + oz]
        s["look_at"] = [shot["look_at"][0] + ox, shot["look_at"][1], shot["look_at"][2] + oz]
        if shot.get("clear"):
            s["clear"] = [[x + ox, z + oz, r] for x, z, r in shot["clear"]]
        out.append(s)
    return out


def clear_the_lens(shot, room_id):
    """What of the *next* room's stands between this shot and its picture is carried off the set while it is taken
    ("clear": [[x, z, radius], ...], in the room's own metres). Gives back what to put back."""
    off = []
    if not shot.get("clear"):
        return off
    bpy.context.view_layer.update()
    mine = set(bpy.data.collections["room_" + room_id].all_objects)
    for o in bpy.context.scene.objects:
        if o in mine or o.hide_render or o.type not in ("MESH", "FONT", "CURVE", "LIGHT"):
            continue
        b = [o.matrix_world @ Vector(c) for c in o.bound_box]
        x, z = sum(v.x for v in b) / 8, -sum(v.y for v in b) / 8
        if o.type == "LIGHT":
            x, z = o.matrix_world.translation.x, -o.matrix_world.translation.y
        if (o.type == "LIGHT" or max(v.x for v in b) - min(v.x for v in b) < 12) and any(math.hypot(x - cx, z - cz) < r for cx, cz, r in shot["clear"]):
            o.hide_render = True
            off.append(o)
    return off


def main():
    a = parse_args()
    q = dict(QUALITY[a.quality])
    if a.samples:
        q["samples"] = a.samples
    if a.filter:
        q["filter"] = a.filter
    res = tuple(int(v) for v in a.res.lower().split("x"))
    assert abs(res[0] / res[1] - 16 / 9) < 1e-3, "backgrounds must be 16:9 (Godot viewport is 16:9)"
    specs = roomspec.load_all(a.specs)
    wanted = [r for r in a.rooms.split(",") if r] or list(specs)
    shots_wanted = {s for s in a.shots.split(",") if s}
    for room_id in wanted:
        spec = specs[room_id]
        # The room's weather, before anything is built (builders._wear reads it).
        builders.FLOOD = spec.get("flood", (spec.get("outdoor") or {}).get("tide", 0.0))
        builders.OUTDOOR = bool(spec.get("outdoor"))
        builders.WEAR = spec.get("wear", 1.0)
        s = new_scene(spec, q, res)
        s.render.use_simplify = True      # no picture bigger than a shot can show: the scans' own are 8192 px, and a street full of them (seen from indoors too) is 11 GB
        s.cycles.texture_limit_render = "2048"
        s.cycles.debug_use_compact_bvh = True      # (a street peaks at 12 GB without it)
        if a.gpu and enable_gpu():
            s.cycles.device = "GPU"
        build_house(specs, room_id)
        spare_the_rest(room_id)
        dim_beyond(room_id, spec.get("render", {}).get("beyond", 1.0))
        dmat, wworld = depth_material(spec.get("render", {}).get("reach", roomspec.DEPTH_MAX_M)), white_world()
        haze = air(spec)
        out_dir = Path(a.out) / room_id
        out_dir.mkdir(parents=True, exist_ok=True)
        real = spec.get("lighting") == "physical"
        if real and not a.mist_only and not os.environ.get("DW_NO_GRID"):   # (look development: the grid is three minutes in a street)
            t0 = time.time()
            light_grid(s, spec, out_dir / "lights.png", room_id)
            print(f"[light] {room_id} grid in {time.time() - t0:.1f}s")
        for shot in shots_of(spec):
            if shots_wanted and shot["id"] not in shots_wanted:
                continue
            off = clear_the_lens(shot, room_id)
            if real and "zone" in shot and not a.depth_only and not a.mist_only:
                t0 = time.time()
                render_probe(s, spec, shot, out_dir / f"{shot['id']}_probe.png", [haze] if haze else [])
                print(f"[light] {room_id}/{shot['id']} probe in {time.time() - t0:.1f}s")
            if a.light_only:
                for o in off:
                    o.hide_render = False
                continue
            s.camera = add_camera(shot)
            film_fills(shot.get("film_fills", True))
            t0 = time.time()
            glow = spec.get("render", {}).get("bloom")
            if spec.get("outdoor") and glow is not None and "haze" not in glow:   # every street's night air
                glow = dict(glow, haze=HAZE)
            if a.mist_only:
                render_mist(s, out_dir / f"{shot['id']}_mist.png", out_dir / f"{shot['id']}_depth16.png")
                print(f"[mist] {room_id}/{shot['id']} in {time.time() - t0:.1f}s")
                for o in off:
                    o.hide_render = False
                continue
            if not a.depth_only:
                render_beauty(s, q, out_dir / f"{shot['id']}_color.png", spec.get("render", {}).get("exposure", 0.6), glow)
            panes = [o for o in bpy.data.objects if not o.hide_render and (o.get("see_through")
                     or (o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith("doorzicht")))]
            render_depth(s, out_dir / f"{shot['id']}_depth16.png", dmat, wworld, ([haze] if haze else []) + panes)   # (a wall of glass: somebody is still seen behind it)
            if spec.get("manor", {}).get("water") is not None and not a.depth_only:
                render_depth(s, out_dir / f"{shot['id']}_wet.png", wet_material(), white_world(0.0), [haze] if haze else [], "8")
            if real and spec.get("outdoor") and haze and not a.depth_only:
                render_mist(s, out_dir / f"{shot['id']}_mist.png", out_dir / f"{shot['id']}_depth16.png")
            for o in off:
                o.hide_render = False
            print(f"[render] {room_id}/{shot['id']} {a.quality} {res[0]}x{res[1]} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
