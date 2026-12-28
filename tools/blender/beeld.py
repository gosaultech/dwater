# damned_waters/tools/blender/beeld.py
# Purpose: takes the picture the great screen over Rembrandtplein is showing: a bed of tulips, wet, against blue. It is
# photographed from our own flowers (bloemen.py) and lettered afterwards by tools/art/plein.py.
#
#   blender -b --factory-startup -P tools/blender/beeld.py            into pipeline_out/assets/dutch/scherm_beeld.png
#
# ELI5: the advert gets its own photo shoot.
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "pipeline"), str(HERE.parents[1] / "assets")]
import builders  # noqa: E402
import bloemen  # noqa: E402

W, H = 1408, 602                          # (one pixel to a lamp: the screen has no more)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, r = bpy.context.scene, random.Random(10)
    root = builders.empty_at("bed", (0, 0, 0), 0)
    beds = {c: bloemen.Bloom() for c in ("rood", "roze", "vlam", "wit")}
    for j in range(8):                                     # row behind row, nearer ones lower
        for i in range(15):
            c = r.choice(("rood", "rood", "rood", "roze", "roze", "vlam", "wit"))
            z, x = -0.085 * j + r.gauss(0, 0.012), (i - 7) * 0.062 * (1 + 0.06 * j) + r.gauss(0, 0.012)
            y = -0.02 + 0.024 * j + r.gauss(0, 0.014)
            lean = Vector((r.gauss(0, 0.16), 1.0, r.gauss(0.1, 0.14)))
            beds[c].stem([(x, y - 0.3, z), (x, y - 0.12, z), (x, y, z)])
            beds[c].tulip((x, y, z), lean, r, r.uniform(0.95, 1.2), min(1.0, abs(r.gauss(0.24, 0.2))))
            if i % 2:
                beds[c].blade((x, y - 0.24, z), r.uniform(0, 6.28), r.uniform(0.2, 0.3), 0.02, r.uniform(0.2, 0.6), r)
    for c, b in beds.items():
        b.build("bed_" + c, c, root)
    back = bpy.data.materials.new("blauw")                 # behind them: blue, in slow waves
    back.use_nodes = True
    nt = back.node_tree
    nt.nodes.clear()
    out, em, wave, ramp, tc = (nt.nodes.new(f"ShaderNode{q}") for q in ("OutputMaterial", "Emission", "TexWave", "ValToRGB", "TexCoord"))
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value, wave.inputs["Detail"].default_value, wave.inputs["Detail Scale"].default_value = 0.9, 9.0, 1.0, 0.7
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.0, 0.05, 0.42, 1), (0.03, 0.42, 0.95, 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.42, 0.56
    e = ramp.color_ramp.elements.new(0.9)
    e.color = (0.5, 0.86, 1.0, 1)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    em.inputs["Strength"].default_value = 0.9
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 1.9, 0.2), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(back)
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.3, 0.42, 0.6, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc.world = w
    for at, col, power, size in (((-0.9, -1.0, 1.1), (1.0, 0.95, 0.9), 26, 0.5), ((1.0, 0.9, 0.7), (0.4, 0.75, 1.0), 40, 0.7), ((0.0, 0.8, 1.2), (1.0, 0.6, 0.75), 24, 0.8)):
        ld = bpy.data.lights.new("lamp", "AREA")
        ld.energy, ld.color, ld.size = power, col, size
        o = bpy.data.objects.new("lamp", ld)
        sc.collection.objects.link(o)
        o.location = at
        o.rotation_euler = (Vector((0, 0.1, 0.05)) - o.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.cameras.new("lens")
    cam.angle, cam.dof.use_dof, cam.dof.focus_distance, cam.dof.aperture_fstop = math.radians(36), True, 0.98, 4.0
    co = bpy.data.objects.new("lens", cam)
    sc.collection.objects.link(co)
    co.location = (0.0, -0.95, 0.24)
    co.rotation_euler = (Vector((0, 0.14, 0.075)) - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera, sc.render.engine = co, "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 26, True
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = str(bloemen.ART / "scherm_beeld.png")
    bpy.ops.render.render(write_still=True)
    print("[beeld] scherm_beeld")


if __name__ == "__main__":
    main()
