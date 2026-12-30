# damned_waters/tools/characters/portrait.py
"""Purpose: a studio portrait of the head tools/characters/head.py built, to judge his face by before it goes into the game.

  blender -b --factory-startup -P tools/characters/portrait.py -- DIR out.png [yaw ...]        (DIR: head.py --look's; + yaw: from his left)
  blender -b --factory-startup -P tools/characters/portrait.py -- DIR --shade                  (writes DIR/shade.png: how open to the light each spot of it is)
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

src, out, *yaws = sys.argv[sys.argv.index("--") + 1:]
src, yaws = Path(src), [float(y) for y in yaws or ["0"]]
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()


def pictures(name, raw):
    im = bpy.data.images.load(str(src / name))
    im.colorspace_settings.name = "Non-Color" if raw else "sRGB"
    return im


def material(kind):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    tex = lambda n, raw: (lambda k: (setattr(k, "image", pictures(n, raw)), k)[1])(t.nodes.new("ShaderNodeTexImage"))  # noqa: E731
    if kind == "lash":
        b.inputs["Base Color"].default_value = (0.004, 0.003, 0.003, 1)
        b.inputs["Alpha"].default_value = 0.55
        return m
    t.links.new(tex("color.png", False).outputs[0], b.inputs["Base Color"])
    if kind == "eye":
        b.inputs["Roughness"].default_value = 0.08
        return m
    n = t.nodes.new("ShaderNodeNormalMap")
    n.space = "OBJECT"
    t.links.new(tex("facing.png", True).outputs[0], n.inputs["Color"])
    t.links.new(n.outputs[0], b.inputs["Normal"])
    t.links.new(tex("rough.png", True).outputs[0], b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = 0.12
    b.inputs["Subsurface Radius"].default_value = (0.004, 0.0015, 0.0008)
    b.inputs["Subsurface Scale"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.45
    return m


V, VT, parts = [], [], []
for line in (src / "head.obj").read_text().splitlines():
    k, *a = line.split()
    if k == "o":
        parts.append((a[0], []))
    elif k == "v":
        V.append([float(x) for x in a])
    elif k == "vt":
        VT.append([float(x) for x in a])
    elif k == "f":
        parts[-1][1].append([int(x.split("/")[0]) - 1 for x in a])
made = {}
for name, F in parts:
    used = sorted({i for f in F for i in f})
    at = {i: j for j, i in enumerate(used)}
    me = bpy.data.meshes.new(name)
    me.from_pydata([V[i] for i in used], [], [[at[i] for i in f] for f in F])
    uv = me.uv_layers.new()
    for l in me.loops:
        uv.data[l.index].uv = VT[used[l.vertex_index]]
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    kind = "lash" if name.startswith("lash") else "eye" if name.startswith("eye") else "skin"
    me.materials.append(made.setdefault(kind, material(kind)))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))

sc = bpy.context.scene
if out == "--shade":
    im = bpy.data.images.new("shade", 1024, 1024)
    skin = made["skin"]
    node = skin.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = im
    skin.node_tree.nodes.active = node
    for l in [l for l in skin.node_tree.links if l.to_socket.name == "Normal"]:
        skin.node_tree.links.remove(l)
    sc.render.engine, sc.cycles.samples = "CYCLES", 48
    sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = 0.045
    o = bpy.data.objects["head"]
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    sc.render.bake.margin = 8
    bpy.ops.object.bake(type="AO")
    im.filepath_raw, im.file_format = str(src / "shade.png"), "PNG"
    im.save()
    sys.exit(0)
sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 40, True
sc.render.resolution_x, sc.render.resolution_y = 700, 860
sc.view_settings.view_transform = "AgX"
w = sc.world = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.62, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
mid = Vector((0, -0.035, 0))                         # (x his left, y up, z ahead)
for at, power, size, col in (((-0.45, 0.42, 0.62), 5.5, 0.35, (1, 0.95, 0.88)), ((0.65, 0.12, 0.35), 1.8, 0.5, (0.82, 0.9, 1)), ((0.25, 0.45, -0.6), 5, 0.3, (1, 0.95, 0.9))):
    l = bpy.data.lights.new("l", "AREA")
    l.energy, l.size, l.color = power, size, col
    o = bpy.data.objects.new("l", l)
    sc.collection.objects.link(o)
    o.location = mid + Vector(at)
    o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.cameras.new("c")
cam.lens, cam.clip_start = 85, 0.01
co = sc.camera = bpy.data.objects.new("c", cam)
sc.collection.objects.link(co)
for i, y in enumerate(yaws):
    a = math.radians(y)
    eye = mid + Vector((math.sin(a), 0.02, math.cos(a))) * 0.95
    back = (eye - mid).normalized()
    side = Vector((0, 1, 0)).cross(back).normalized()
    up = back.cross(side)
    from mathutils import Matrix
    co.matrix_world = Matrix.Translation(eye) @ Matrix((side, up, back)).transposed().to_4x4()
    sc.render.filepath = out.replace(".png", f"_{i}.png")
    bpy.ops.render.render(write_still=True)
