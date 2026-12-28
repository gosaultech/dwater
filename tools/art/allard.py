# damned_waters/tools/art/allard.py
# Purpose: the banner of the exhibition the Allard Pierson had on that week, VERZONKEN GODEN (sunken gods): one of its own
# marbles photographed as if under water, and the words. Two steps, both kept out of git (pipeline_out/assets/dutch):
#   blender -b --factory-startup -P tools/art/allard.py -- portret     the caryatid by herself, lit from the surface
#   python3 tools/art/allard.py                                        the banner printed from her
#
# ELI5: a museum poster. They chose the title in the spring; it was only meant to be about Egypt.
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "pipeline_out" / "assets" / "dutch"
W, H = 1024, 3975                       # a banner 1.7 m by 6.6


def portret():
    import bpy
    from mathutils import Vector
    sys.path[:0] = [str(REPO / "tools" / "blender"), str(REPO / "tools" / "pipeline"), str(REPO / "tools" / "assets")]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import builders
    import hero_props
    builders.FLOOD, builders.OUTDOOR = 0.0, False
    sc = bpy.context.scene
    hero_props.place(builders.empty_at("sokkel", (0, 0, 0), 0), "caryatid")
    w = bpy.data.worlds.new("diep")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.0008, 0.004, 0.005, 1)
    sc.world = w
    for pos, col, power, size in (((0.9, -1.3, 4.2), (0.62, 1.0, 0.92), 190, 0.7), ((-2.2, 0.4, 2.4), (0.1, 0.55, 0.6), 60, 0.5), ((1.8, -1.6, 0.8), (0.06, 0.3, 0.34), 14, 1.5)):
        L = bpy.data.lights.new("lamp", "AREA")
        L.energy, L.color, L.size = power, col, size
        o = bpy.data.objects.new("lamp", L)
        sc.collection.objects.link(o)
        o.location = pos
        o.rotation_euler = (Vector((0, 0, 1.8)) - o.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.cameras.new("lens")
    cam.lens = 85
    co = bpy.data.objects.new("lens", cam)
    sc.collection.objects.link(co)
    co.location = (0.5, -4.6, 1.35)
    co.rotation_euler = (Vector((0.0, 0.0, 1.42)) - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 30, True
    sc.render.resolution_x, sc.render.resolution_y = 768, 1350
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = str(OUT / "allard_portret.png")
    bpy.ops.render.render(write_still=True)


def banier():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    r = random.Random(1884)
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(-1, 1, W)[None, :]
    deep = np.stack([0.004 + 0.02 * (1 - y) ** 2 + 0 * x, 0.03 + 0.24 * (1 - y) ** 2.2 + 0 * x, 0.045 + 0.24 * (1 - y) ** 2 + 0 * x], -1)
    rays = np.zeros((H, W))                                 # light coming down through the water
    for _ in range(16):
        c, s, wd, p = r.uniform(-1.4, 1.1), r.uniform(0.1, 0.5), r.uniform(0.03, 0.16), r.uniform(0.05, 0.22)
        rays += p * np.exp(-((x - c - s * y * 1.6) / (wd * (0.6 + 1.4 * y))) ** 2) * np.clip(1 - y * 1.25, 0, 1) ** 1.3
    pic = deep + rays[..., None] * np.array([0.25, 0.8, 0.75])
    her = Image.open(OUT / "allard_portret.png").convert("RGB")
    k = 1.76
    her = her.resize((int(her.width * k), int(her.height * k)), Image.LANCZOS)
    a = (np.asarray(her, np.float32) / 255) ** 2.2
    top, left = 620, (W - her.width) // 2 + 30
    x0, x1 = max(0, left), min(W, left + her.width)
    a = a[:, x0 - left:x1 - left]
    fade = np.clip(np.minimum(np.linspace(0, 1, a.shape[0]) * 8, (1 - np.linspace(0, 1, a.shape[0])) * 3.2), 0, 1)[:, None, None]
    pic[top:top + a.shape[0], x0:x1] += a * fade * 1.25
    im = Image.fromarray((np.clip(pic, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    for _ in range(260):                                    # what hangs in the water
        px, py, q = r.uniform(0, W), r.uniform(200, H * 0.8), r.choice((1, 1, 2, 2, 3))
        d.ellipse((px - q, py - q, px + q, py + q), fill=(200, 255, 245, r.randint(20, 90)))
    f = lambda name, s: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}.ttf", s)
    paper = (236, 226, 200, 255)

    def line(words, yy, size, font="DejaVuSerif-Bold", fill=paper, squeeze=None):
        ft = f(font, size)
        b = ft.getbbox(words)
        t = Image.new("RGBA", (b[2] - b[0] + 8, b[3] - b[1] + 8), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((4 - b[0], 4 - b[1]), words, font=ft, fill=fill)
        if squeeze:
            t = t.resize((squeeze, int(t.height * 1.32)), Image.LANCZOS)
        im.paste(t, ((W - t.width) // 2, yy), t)
        return yy + t.height

    yb = line("ALLARD PIERSON", 150, 60)
    d.rectangle((W // 2 - 300, yb + 30, W // 2 + 300, yb + 34), fill=paper)
    yb = line("VERZONKEN", 2960, 190, squeeze=W - 130)
    yb = line("GODEN", yb + 36, 260, squeeze=W - 130)
    yb = line("zeven eeuwen onder water", yb + 60, 48, "DejaVuSerif")
    line("T/M 12 NOVEMBER", yb + 44, 46, "DejaVuSans-Bold", (214, 160, 70, 255))
    im = im.filter(ImageFilter.UnsharpMask(1.2, 40, 2))
    im.save(OUT / "allard_vaandel.png")
    print("[art]", OUT / "allard_vaandel.png", im.size)


if __name__ == "__main__":
    portret() if "portret" in sys.argv else banier()
