# damned_waters/tools/blender/lijn52.py
# Purpose: metro line 52 under Centraal Station: "metrotrein" (a train of whole carriages, repainted, its doors as far open as the spec says,
# its saloon lit or drowned) and "kinderwagens" (a row of empty pushchairs). The scans are in tools/assets/models.json.
#
# ELI5: a toy train out of its box: paint it our colours, scratch off the maker's name, slide the doors open, put the lights on.
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

import builders
import kit

sys.path.append(str(Path(__file__).resolve().parents[1] / "assets"))          # (last: there is a photos.py there too)
import sketchfab  # noqa: E402

NOSE, TAIL, FLOOR = 9.55, 7.9, 1.12          # m: the scan's own cab end (-y), its open end (+y), its floor over the rails
PAINT = {
    "White": {"color": [0.5, 0.52, 0.53], "rough": 0.32, "noise": 0.18, "grime": 0.8, "streaks": 0.5, "coat": 0.3},
    "Blue": {"color": [0.012, 0.05, 0.17], "rough": 0.35, "noise": 0.2, "grime": 0.8, "coat": 0.3},
    "material": {"color": [0.012, 0.05, 0.17], "rough": 0.33, "noise": 0.2, "grime": 0.7, "streaks": 0.4, "coat": 0.3},     # (red, where it came from)
    "Cream": {"color": [0.42, 0.42, 0.4], "rough": 0.45, "noise": 0.2, "grime": 0.7},
    "Grey": {"color": [0.13, 0.135, 0.14], "rough": 0.6, "noise": 0.3, "grime": 0.8},
    "Grey.001": {"color": [0.2, 0.2, 0.21], "rough": 0.5, "noise": 0.2, "grime": 0.7},
    "Roof_Black": {"color": [0.03, 0.03, 0.032], "rough": 0.7, "noise": 0.3, "grime": 0.6},
    "Wheels": {"color": [0.03, 0.026, 0.022], "rough": 0.6, "metal": 0.5, "rust": 0.4},
    "Black_Plastic_Matt": {"color": [0.012, 0.012, 0.013], "rough": 0.65},
    "Black_Plastic_Glossy": {"color": [0.008, 0.008, 0.009], "rough": 0.18, "coat": 0.4},
    "Button_Silver": {"color": [0.45, 0.46, 0.47], "rough": 0.32, "metal": 0.9, "noise": 0.3, "grime": 0.5},
    "Silver_Gold": {"color": [0.2, 0.18, 0.15], "rough": 0.5, "metal": 0.7, "rust": 0.3},
    "Silver_Refletor": {"color": [0.8, 0.8, 0.8], "rough": 0.12, "metal": 1.0},
    "Copper": {"color": [0.3, 0.3, 0.31], "rough": 0.4, "metal": 0.8},
    "Front_Yellow": {"color": [0.5, 0.36, 0.04], "rough": 0.6, "noise": 0.4, "grime": 1.0},
    "Poles": {"color": [0.55, 0.38, 0.03], "rough": 0.3, "coat": 0.4, "noise": 0.2, "grime": 0.4},
    "Seat": {"color": [0.02, 0.035, 0.09], "rough": 0.9, "noise": 0.3},
    "Material.002": {"color": [0.06, 0.07, 0.08], "rough": 0.7},
    "Black_Plastic": {"color": [0.012, 0.012, 0.013], "rough": 0.65},
    "Sign_Background": {"color": [0.008, 0.007, 0.006], "rough": 0.3},
}
GONE = {"Underground_Logo", "Material.001", "Electric_Warning", "Lit_Sign"}        # the maker's and the owner's names
GONE_OBJECTS = {"Object_148", "Object_150", "Object_122", "Object_146", "Object_94"}
LEAVES = {**{f"Object_{n}": ("r", 1) for n in range(172, 177)}, **{f"Object_{n}": ("r", -1) for n in range(25, 30)},
          **{f"Object_{n}": ("l", 1) for n in range(181, 186)}, **{f"Object_{n}": ("l", -1) for n in range(188, 193)}}
_parts = {}


def parts():
    """The scan, once: {part: mesh}, its nose turned to +x, its floor at 0; parts: body, cab (what only a leading carriage has), four leaves, lamps."""
    if _parts:
        return _parts
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(sketchfab.model_path("metro_s")))
    new = [o for o in bpy.data.objects if o not in before]
    turn = Matrix.Translation((0, 0, -FLOOR)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
    glass = builders.material({"manor": "beslagen", "fog": 0.12})
    group = {}
    for o in new:
        if o.type != "MESH" or not o.data.polygons:
            continue
        key, scan = o.name.split(".")[0], o.material_slots[0].material.name if o.material_slots else "Grey"
        if scan in GONE or key in GONE_OBJECTS:
            continue
        me = o.data.copy()
        me.transform(turn @ o.matrix_world)
        base = scan if scan in PAINT else scan.split(".")[0]
        me.materials.clear()
        xs = [v.co.x for v in me.vertices]
        part = "leaf_%s%d" % LEAVES[key] if key in LEAVES else "lamps" if scan == "Light" else "tubes" if scan == "Material" else "cab" if min(xs) > NOSE - 1.95 else "body"
        me.materials.append(glass if scan == "Glass" else builders.material(dict(PAINT.get(base, PAINT["Grey"]), bevel=0.0)))
        group.setdefault(part, []).append(me)
    bpy.data.batch_remove(new)
    for part, meshes in group.items():
        obs = [bpy.data.objects.new(part, m) for m in meshes]
        for o in obs:
            bpy.context.scene.collection.objects.link(o)
        with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_editable_objects=obs, selected_objects=obs):
            if len(obs) > 1:
                bpy.ops.object.join()
        me = obs[0].data
        bpy.data.objects.remove(obs[0])
        me.name = "metro_" + part
        _parts[part] = me
    return _parts


def metrotrein(root, p, w, h, d):
    """Carriages in line along local x, the first one's nose to +x and the last one's to -x, floors at the prop's own height. "cars": one entry for each of the two:
    {"open": metres each leaf has slid, by side ("r" is -z... the driver's right, "l" his left), "tubes": how bright its ceiling is, "head": its lamps}."""
    cars = p.get("cars", [{}, {}])
    if p.get("pitch") or p.get("roll"):                       # (on its way down: "pitch" lifts its nose, "roll" leans it)
        tip = builders.empty_at("kantel", (0, 0, 0), 0)
        tip.parent = root
        tip.rotation_euler = (math.radians(p.get("roll", 0.0)), math.radians(-p.get("pitch", 0.0)), 0.0)
        root = tip
    for i, c in enumerate(cars[:2]):                          # (tail to tail)
        e = builders.empty_at("rijtuig", (w / 2 - NOSE - 2 * TAIL * i, 0, 0), 180 * i)
        e.parent = root
        for part, me in parts().items():
            if part == "tubes":
                me = me.copy()
                me.materials.clear()
                me.materials.append(builders.emissive("metro_tl%.1f" % c.get("tubes", 9.0), tuple(c.get("color", (0.93, 0.97, 1.0))), c.get("tubes", 9.0)))
            elif part == "lamps":
                me = me.copy()
                me.materials.clear()
                me.materials.append(builders.emissive("metro_kop%.1f" % c.get("head", 0.0), tuple(c.get("head_color", (1.0, 0.93, 0.8))), max(c.get("head", 0.0), 0.02)))
            ob = bpy.data.objects.new("metro_" + part, me)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent = e
            if part.startswith("leaf_"):
                side, way = part[5], int(part[6:])
                slid = c.get("open", {}).get(side, 0.0)
                ob.location = (-way * slid * 0.8, (0.045 if side == "l" else -0.045) * (1 if slid else 0), 0)      # (the leaves hang outside: they slide along the skin)


SPOOR = {"White": {"color": [0.42, 0.27, 0.012], "rough": 0.34, "noise": 0.25, "grime": 1.1, "streaks": 0.8, "coat": 0.3}, "Blue": {"color": [0.01, 0.02, 0.075], "rough": 0.38, "noise": 0.2, "grime": 0.9},
         "material": {"color": [0.42, 0.27, 0.012], "rough": 0.34, "noise": 0.25, "grime": 1.1, "streaks": 0.8, "coat": 0.3}}


def treinstel(root, p, w, h, d):
    """The carriage in the station's hall: yellow and blue, off its rails, its nose (local +x) down on the floor. "dip": degrees its nose hangs, "roll", "head": its lamps."""
    dip, half = math.radians(-p.get("dip", -12.0)), NOSE
    tip = builders.empty_at("trein", (0, 0, 0), 0)
    tip.parent = root
    tip.location = (w / 2 - half * math.cos(dip), 0.0, FLOOR - 0.6 + half * math.sin(dip))
    tip.rotation_euler = (math.radians(p.get("roll", 0.0)), dip, 0.0)
    swap = {builders.material(dict(PAINT[k], bevel=0.0)): builders.material(dict(v, bevel=0.0)) for k, v in SPOOR.items()}
    for part, me in parts().items():
        me = me.copy()
        if part in ("tubes", "lamps"):
            me.materials.clear()
            me.materials.append(builders.emissive("trein_" + part, (0.9, 0.95, 1.0), p.get("head", 40.0) if part == "lamps" else 0.25))
        for i, m in enumerate(me.materials):
            if m in swap:
                me.materials[i] = swap[m]
        ob = bpy.data.objects.new("trein_" + part, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = tip


def buggy():
    """The pushchair's scan, once, 1.02 m high, its wheels at 0, whoever sits in it facing +x."""
    if "buggy" in _parts:
        return _parts["buggy"]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(sketchfab.model_path("buggy")))
    new = [o for o in bpy.data.objects if o not in before]
    obs = [o for o in new if o.type == "MESH"]
    for o in obs:
        o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.parent, o.matrix_world = None, Matrix()
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()
    me = obs[0].data
    zs, k = [v.co.z for v in me.vertices], 0.0
    k = 1.02 / (max(zs) - min(zs))
    me.transform(Matrix.Scale(k, 4) @ Matrix.Translation((0, 0, -min(zs))))
    bpy.data.batch_remove([o for o in bpy.data.objects if o not in before])
    _parts["buggy"] = me
    return me


def kinderwagens(root, p, w, h, d):
    """Empty pushchairs, parked by careful people: "put": [x, z, yaw, roll] each (roll 90: over on its side)."""
    for x, z, yaw, roll in p["put"]:
        ob = bpy.data.objects.new("kinderwagen", buggy())
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = root
        ob.location = (x, -z, 0.3 if abs(roll) > 45 else 0.0)
        ob.rotation_euler = (math.radians(roll), 0.0, math.radians(yaw))


kit.PROPS.update({"metrotrein": metrotrein, "treinstel": treinstel, "kinderwagens": kinderwagens})
