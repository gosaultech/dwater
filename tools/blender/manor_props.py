# damned_waters/tools/blender/manor_props.py
# Purpose: the canal house's own furniture, built on manor.py's mouldings: the marble chimneypiece with
# its panelled breast and the picture over it, a kussenkast (the bulging "cushion" cupboard every rich
# Amsterdam house had), a bulb-legged table, drapes that hang, pool and soak, a pleated lamp; and what
# the family did that night: books, a rolled carpet and chairs piled out of the water's way, legs stood
# on bricks, towels rammed along a door, papers the water carried off and set down again.
# Each is a RoomSpec prop: {"type": "<name>", "pos": .., "yaw": .., "size": [w, h, d], ...}, its front
# toward local +z, like kit.py's.
#
# ELI5: kit.py furnishes a flat; this one furnishes a house somebody loved, then lets the canal in.
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector, noise

import builders
import kit
import manor
from manor import ovolo, ogee

ROSEWOOD = {"manor": "wood", "ph": "dark_wood", "tint": [0.3, 0.17, 0.12], "gloss": 0.85, "scale": 0.7, "rot": math.pi / 2, "bevel": 0.003}
EBONY = {"manor": "wood", "ph": "dark_wood", "tint": [0.07, 0.06, 0.055], "gloss": 0.95, "scale": 0.7, "bevel": 0.002}
TABLE_OAK = {"manor": "wood", "ph": "dark_wood", "tint": [0.36, 0.25, 0.17], "gloss": 0.6, "scale": 0.8, "bevel": 0.004}
RED_MARBLE = {"manor": "marble", "color": [0.1, 0.018, 0.014], "vein": [0.6, 0.5, 0.42], "bevel": 0.004, "silt": 0.6}
PAPER = {"color": [0.26, 0.23, 0.17], "rough": 0.8, "noise": 0.35, "noise_scale": 14.0, "bevel": 0.0, "grime": 0.5}


COATS = Path(__file__).resolve().parents[2] / "pipeline_out" / "assets" / "coats"


def seeded(p, salt=""):
    return random.Random("%s %s %s %s" % (p["type"], p["pos"], p.get("seed", 0), salt))


# ── The chimneypiece ─────────────────────────────────────────────────────────────
def chimneypiece(root, p, w, h, d):
    """The breast from floor to ceiling (w wide, d deep, h high), a marble mantel round a fireplace lined
    with Delft tiles, and over it a picture in the panelling. "mantel": [width, height]."""
    paint = p.get("paint", manor.PAINT)
    stone = p.get("stone", RED_MARBLE)
    mw, mh = p.get("mantel", [1.8, 1.24])
    ow, oh, depth = mw - 0.62, mh - 0.36, 0.42
    f = manor.face_at(0, 0, d / 2)
    at = lambda u, v, ww: f(u, v, ww)
    side = lambda s: (lambda u, v, ww: (s * (w / 2 + ww), v, d / 2 - u))
    # the breast: a box with the firebox let into it
    manor.slab(at, -w / 2, -ow / 2, 0, h, -d, 0, paint, "breast", root)
    manor.slab(at, ow / 2, w / 2, 0, h, -d, 0, paint, "breast", root)
    manor.slab(at, -ow / 2, ow / 2, oh, h, -d, 0, paint, "breast", root)
    tiles = builders.material({"manor": "delft", "bevel": 0.0, "grime": 0.9})
    soot = builders.material({"color": [0.014, 0.012, 0.011], "rough": 0.95, "noise": 0.4, "bevel": 0.0})
    lean = 0.14   # the cheeks splay in toward the back
    vs = lambda pts: [f(*q) for q in pts]
    manor.fab("cheek_l", vs([(-ow / 2, 0, 0), (-ow / 2 + lean, 0, -depth), (-ow / 2 + lean, oh, -depth), (-ow / 2, oh, 0)]), [(0, 1, 2, 3)], tiles, root)
    manor.fab("cheek_r", vs([(ow / 2, 0, 0), (ow / 2 - lean, 0, -depth), (ow / 2 - lean, oh, -depth), (ow / 2, oh, 0)]), [(0, 1, 2, 3)], tiles, root)
    manor.fab("fireback", vs([(-ow / 2 + lean, 0, -depth), (ow / 2 - lean, 0, -depth), (ow / 2 - lean, oh, -depth), (-ow / 2 + lean, oh, -depth)]), [(0, 1, 2, 3)], soot, root)
    manor.fab("throat", vs([(-ow / 2, oh, 0), (-ow / 2 + lean, oh, -depth), (ow / 2 - lean, oh, -depth), (ow / 2, oh, 0)]), [(0, 1, 2, 3)], soot, root)
    iron = builders.material({"color": [0.03, 0.028, 0.026], "rough": 0.62, "metal": 0.8, "noise": 0.4, "noise_scale": 30.0, "bump": 0.3})
    manor.rings(lambda u, v, ww: f(u, v, ww - depth + 0.012), -0.3, 0.3, 0.02, 0.62, [(0, 0), (0, 0.02), (0.03, 0.03), (0.05, 0.012), (0.12, 0.012), (0.15, 0.03), (0.2, 0.034)], iron, "plate", root)
    for x in (-0.2, 0.2):   # firedogs, and wet ash
        kit.lathe(root, "firedog", [(0.03, 0), (0.035, 0.03), (0.014, 0.06), (0.014, 0.26), (0.03, 0.29), (0.032, 0.32), (0.012, 0.35)], iron, (x, 0, d / 2 - 0.08), 14)
        kit.soft(root, "dog_bar", (x, 0.1, d / 2 - 0.24), (0.022, 0.022, 0.34), iron, 0.006)
    r = seeded(p)
    ash = [(x, 0.05 * math.exp(-((x / 0.27) ** 2 + ((z + 0.21) / 0.16) ** 2)) + 0.012 * noise.noise((x * 9, z * 9, 1)) + 0.004, z)
           for x in [i * 0.05 - 0.4 for i in range(17)] for z in [-0.4 + 0.05 * j for j in range(9)]]
    manor.fab("ash", [f(x, y, z) for x, y, z in ash], [(a * 9 + b, (a + 1) * 9 + b, (a + 1) * 9 + b + 1, a * 9 + b + 1) for a in range(16) for b in range(8)],
              {"color": [0.05, 0.047, 0.043], "rough": 0.95, "noise": 0.5, "noise_scale": 25.0, "bevel": 0.0}, root, 80)
    bark = builders.material({"ph": "bark_platanus", "tint": [0.09, 0.08, 0.075], "scale": 0.5})
    for k, (x, y, a) in enumerate(((-0.05, 0.13, 8), (0.09, 0.14, -11), (0.0, 0.215, 24))):
        lg = builders.cyl(root, "log", (x, y, d / 2 - 0.22), 0.045, 0.52, bark, horizontal=True)
        lg.rotation_euler = (0, math.radians(90), math.radians(a))
    # the marble: hearth, plinths, scrolled jambs, frieze with a tablet, the shelf
    st = builders.material(stone)
    manor.wrap(root, mw + 0.24, 0.5, 0.0, [(0, 0), (0, 0.028), (-0.006, 0.034)], st, "hearth", cz=d / 2 + 0.25)
    for s in (-1, 1):
        x = s * (mw / 2 - 0.17)
        manor.wrap(root, 0.3, 0.17, 0.03, [(0.0, 0), (0.0, 0.13)] + ogee(0.0, 0.13, -0.022, 0.165), st, "plinth", cx=x, cz=d / 2 + 0.085)
        sec = [(0.0, 0.0)]   # the jamb's own profile: a console that swells out under the shelf
        jh = mh - 0.36 - 0.19
        console = [(0.1 + 0.05 * (t ** 3) + 0.012 * math.sin(t * math.pi * 2), t * jh) for t in [i / 16 for i in range(17)]]
        front = [(xx, 0.19 + y, zz) for zz, y in console for xx in (x - 0.115, x + 0.115)]
        back = [(xx, 0.19 + y, 0.0) for zz, y in console for xx in (x - 0.115, x + 0.115)]
        vsj = [(a, b, d / 2 + c) for a, b, c in front + back]
        n = len(console)
        fj = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)] + [(2 * i, 2 * i + 2, 2 * n + 2 * i + 2, 2 * n + 2 * i) for i in range(n - 1)] + \
             [(2 * i + 1, 2 * n + 2 * i + 1, 2 * n + 2 * i + 3, 2 * i + 3) for i in range(n - 1)]
        manor.fab("jamb", vsj, fj, st, root, 30)
        fa = lambda u, v, ww, x=x: (x + u, v, d / 2 + 0.118 + ww)
        manor.rings(fa, -0.075, 0.075, 0.27, mh - 0.62, [(0, -0.004), (0.0, 0.006), (0.01, 0.01), (0.02, 0.002), (0.026, -0.006)], st, "jamb_panel", root)
        kit.lathe(root, "roundel", [(0.001, 0.0), (0.068, 0.0), (0.072, 0.008), (0.06, 0.018), (0.05, 0.01), (0.03, 0.012), (0.018, 0.026), (0.001, 0.03)], st, (0, 0, 0), 28)
        rd = bpy.context.scene.collection.objects[-1]
        rd.rotation_euler = (math.radians(90), 0, 0)
        rd.location = (x, -(d / 2 + 0.165), mh - 0.26)
    fr = lambda u, v, ww: f(u, v, ww)
    manor.slab(fr, -mw / 2 + 0.03, mw / 2 - 0.03, mh - 0.36, mh - 0.1, 0, 0.13, st, "frieze", root)
    manor.rings(lambda u, v, ww: f(u, v, ww + 0.13), -0.24, 0.24, mh - 0.335, mh - 0.13, [(0, 0), (0, 0.02), (0.012, 0.026), (0.024, 0.014), (0.03, 0.014), (0.05, 0.022)], st, "tablet", root)
    for s in (-1, 1):
        manor.rings(lambda u, v, ww: f(u, v, ww + 0.13), min(s * 0.29, s * (mw / 2 - 0.34)), max(s * 0.29, s * (mw / 2 - 0.34)), mh - 0.31, mh - 0.15, manor.FIELDED[:6], st, "frieze_panel", root)
    shelf = [(-0.03, 0), (-0.03, 0.014)] + ogee(-0.03, 0.014, 0.03, 0.05) + [(0.045, 0.05)] + ovolo(0.045, 0.05, 0.062, 0.07) + ovolo(0.062, 0.07, 0.05, 0.1)
    manor.wrap(root, mw, 0.16, mh - 0.1, shelf, st, "mantel_shelf", cz=d / 2 + 0.08)
    # the breast's joinery above the shelf: the picture let into it, a panel either side, the cornice carried round
    bh = p.get("crown", h - 0.42)
    pw, ph = p.get("picture", [1.36, 0.983])
    y0 = mh + 0.3
    manor.rings(at, -pw / 2 - 0.09, pw / 2 + 0.09, y0 - 0.09, y0 + ph + 0.09,
                [(0, 0), (0, 0.036), (0.012, 0.05), (0.03, 0.052), (0.05, 0.03), (0.062, 0.034), (0.074, 0.026), (0.09, 0.012)], manor.GILT, "picture_frame", root, cap=False)
    pic = manor.fab("picture", [at(-pw / 2, y0, 0.013), at(pw / 2, y0, 0.013), at(pw / 2, y0 + ph, 0.013), at(-pw / 2, y0 + ph, 0.013)], [(0, 1, 2, 3)],
                    {"manor": "picture", "image": p.get("image", "dike_breach"), "bevel": 0.0, "grime": 0.0, "value": p.get("picture_value", 1.2)}, root)
    for li, c in zip(pic.data.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
        pic.data.uv_layers[0].data[li].uv = c
    if y0 + ph + 0.4 < bh - 0.14:
        manor.rings(at, -pw / 2 - 0.09, pw / 2 + 0.09, y0 + ph + 0.2, bh - 0.17, manor.FIELDED, paint, "head_panel", root)
    gap = (w - pw - 0.18) / 2
    if gap > 0.24:
        for s in (-1, 1):
            u0, u1 = sorted((s * (pw / 2 + 0.17), s * (w / 2 - 0.08)))
            manor.rings(at, u0, u1, mh + 0.16, bh - 0.17, manor.FIELDED, paint, "side_panel", root)
            u0, u1 = sorted((s * (mw / 2 + 0.07), s * (w / 2 - 0.06)))
            if u1 - u0 > 0.14:
                manor.rings(at, u0, u1, 0.24, 0.78, manor.FIELDED, paint, "low_panel", root)
    for s in (-1, 1):
        manor.rings(side(s), 0.07, d - 0.05, 0.24, 0.78, manor.FIELDED, paint, "cheek_panel", root)
        manor.rings(side(s), 0.07, d - 0.05, 1.0, bh - 0.17, manor.FIELDED, paint, "cheek_panel", root)
    manor.wrap(root, w, d, 0.9, [(o, y) for o, y in manor.DADO[1:-1]], paint, "breast_rail", cap=False)
    manor.wrap(root, w, d, 0.0, [(o, y) for o, y in manor.SKIRTING[1:-1]], paint, "breast_skirting", cap=False)
    manor.wrap(root, w, d, bh, [(o, y) for o, y in manor.CORNICE[1:-1]], paint, "breast_cornice", cap=False)


# ── The cushion cupboard ─────────────────────────────────────────────────────────
def kussenkast(root, p, w, h, d):
    """Rosewood and ebony on ball feet: a deep plinth with a drawer, two doors of bulging panels between
    three columns, and a cornice as heavy as a ship's stern."""
    red, black = builders.material(p.get("material", ROSEWOOD)), builders.material(p.get("trim", EBONY))
    fh, bh, ch = 0.19, 0.33, 0.36            # feet, base, cornice
    y1, y2 = fh + bh, h - ch
    for sx in (-1, 1):
        for z in (d / 2 - 0.13, -d / 2 + 0.13):
            kit.lathe(root, "ball_foot", [(0.05, 0), (0.095, 0.015), (0.125, 0.07), (0.118, 0.125), (0.07, 0.165), (0.05, 0.19)], black, (sx * (w / 2 - 0.15), 0, z), 28)
    base = [(-0.03, 0), (0.025, 0.0), (0.025, 0.035)] + ogee(0.025, 0.035, -0.012, 0.08) + [(-0.012, bh - 0.07)] + ogee(-0.012, bh - 0.07, 0.03, bh - 0.02) + [(0.03, bh)]
    manor.wrap(root, w - 0.1, d - 0.08, fh, base, red, "base")
    f = manor.face_at(0, fh, (d - 0.08) / 2 - 0.012)
    manor.rings(f, -(w / 2 - 0.13), w / 2 - 0.13, 0.095, bh - 0.085, manor.CUSHION, black, "drawer", root, cap_mat=red, dome=0.018)
    for sx in (-1, 1):
        kit.lathe(root, "knob", [(0.006, 0), (0.007, 0.02), (0.02, 0.028), (0.017, 0.04), (0.002, 0.045)], builders.material(kit.BRASS), (0, 0, 0), 16)
        k = bpy.context.scene.collection.objects[-1]
        k.rotation_euler, k.location = (math.radians(90), 0, 0), (sx * w * 0.24, -(d / 2 - 0.03), fh + 0.165)
    bw, bd = w - 0.16, d - 0.12
    kit.soft(root, "carcass", (0, (y1 + y2) / 2, 0), (bw, y2 - y1, bd), red, 0.004)
    zf = bd / 2
    f = manor.face_at(0, y1, zf)
    H = y2 - y1
    cols = (-bw / 2 + 0.075, 0.0, bw / 2 - 0.075)
    for i in (0, 1):
        a, b = cols[i] + 0.085, cols[i + 1] - 0.085
        manor.rings(f, a, b, 0.03, H - 0.03, [(0, 0), (0, 0.016), (0.01, 0.02), (0.02, 0.012)], black, "door", root, cap_mat=red)
        g = lambda u, v, ww: f(u, v, ww + 0.012)
        for v0, v1 in ((0.075, H * 0.36), (H * 0.36 + 0.06, H - 0.075)):
            manor.rings(g, a + 0.045, b - 0.045, v0, v1, manor.CUSHION, black, "cushion", root, cap_mat=red, dome=p.get("dome", 0.05))
    for x in cols:   # the columns: a turned half stands off a black pilaster
        kit.soft(root, "pilaster", (x, (y1 + y2) / 2, zf + 0.012), (0.13, H - 0.02, 0.03), black, 0.003)
        z = zf + 0.055
        kit.lathe(root, "column", [(0.05, 0.05), (0.05, 0.075), (0.036, 0.09), (0.044, 0.115), (0.036, 0.13), (0.04, 0.17), (0.043, H * 0.4), (0.034, H - 0.17),
                                   (0.043, H - 0.15), (0.034, H - 0.135), (0.05, H - 0.09), (0.05, H - 0.06)], red, (x, y1, z), 26)
        for yy, hh in ((y1 + 0.027, 0.05), (y2 - 0.035, 0.05)):
            kit.soft(root, "block", (x, yy, z - 0.012), (0.125, hh, 0.12), black, 0.004)
    top = [(-0.02, 0), (0.012, 0.0), (0.012, 0.02)] + ogee(0.012, 0.02, 0.03, 0.045) + [(0.018, 0.05), (0.018, 0.15)] + ogee(0.018, 0.15, 0.075, 0.215) + [(0.095, 0.215), (0.095, 0.24)] + \
        ovolo(0.095, 0.24, 0.13, 0.285) + [(0.14, 0.285), (0.14, 0.31), (0.12, ch - 0.02), (0.05, ch)]
    manor.wrap(root, bw, bd, y2, top, red, "cornice")
    f = manor.face_at(0, y2 + 0.05, zf + 0.018)
    for i in (0, 1):
        manor.rings(f, cols[i] + 0.09, cols[i + 1] - 0.09, 0.012, 0.09, manor.CUSHION[:6] + [(0.035, 0.012)], black, "frieze_panel", root, cap_mat=red, dome=0.012)


# ── A table with bulbs for legs ──────────────────────────────────────────────────
def bolpoot(root, p, w, h, d):
    """Bolpoottafel: a thick top, a carved frieze, four legs turned like onions, a floor stretcher."""
    oak = builders.material(p.get("material", TABLE_OAK))
    manor.wrap(root, w - 0.05, d - 0.05, h - 0.05, [(0, 0)] + ovolo(0.0, 0.0, 0.025, 0.02) + [(0.025, 0.04), (0.018, 0.05)], oak, "top", back=True)
    manor.wrap(root, w - 0.26, d - 0.26, h - 0.17, [(0.0, 0.0), (0.014, 0.0), (0.014, 0.018), (0.0, 0.03), (0.0, 0.09), (0.02, 0.12)], oak, "frieze", back=True)
    leg = [(0.045, 0.0), (0.045, 0.02)]
    H = h - 0.17
    for t, r in ((0.02, 0.05), (0.1, 0.05), (0.13, 0.034), (0.16, 0.05), (0.18, 0.036), (0.26, 0.04), (0.36, 0.075), (0.47, 0.105), (0.57, 0.1), (0.66, 0.062), (0.7, 0.036), (0.74, 0.055), (0.78, 0.058), (0.82, 0.038), (0.86, 0.05), (1.0, 0.05)):
        leg.append((r, t * H))
    for sx in (-1, 1):
        for sz in (-1, 1):
            kit.lathe(root, "leg", leg[2:], oak, (sx * (w / 2 - 0.2), 0, sz * (d / 2 - 0.19)), 28)
            kit.soft(root, "leg_block", (sx * (w / 2 - 0.2), 0.06, sz * (d / 2 - 0.19)), (0.105, 0.09, 0.105), oak, 0.006)
    for sz in (-1, 1):
        kit.soft(root, "stretcher", (0, 0.06, sz * (d / 2 - 0.19)), (w - 0.5, 0.055, 0.07), oak, 0.008)
    for sx in (-1, 1):
        kit.soft(root, "stretcher", (sx * (w / 2 - 0.2), 0.06, 0), (0.07, 0.055, d - 0.48), oak, 0.008)


def torus(root, R, r, m, n=24, k=8):
    """A ring lying flat (built here: bpy.ops would make Blender work the whole scene out again)."""
    vs = [((R + r * math.cos(2 * math.pi * j / k)) * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * j / k), (R + r * math.cos(2 * math.pi * j / k)) * math.sin(2 * math.pi * i / n))
          for i in range(n) for j in range(k)]
    return manor.fab("ring", vs, [(i * k + j, i * k + (j + 1) % k, (i + 1) % n * k + (j + 1) % k, (i + 1) % n * k + j) for i in range(n) for j in range(k)], m, root, 180)


# ── Cloth ────────────────────────────────────────────────────────────────────────
def drape(root, p, w, h, d):
    """One heavy curtain on its rings, drawn to a side ("side": "left"/"right") and held at "tie" (m up;
    none: hanging free), its last hand's breadth lying on the floor. w: how wide it hangs at the top."""
    r = seeded(p)
    folds, side = p.get("folds", max(5, round(w / 0.085))), -1 if p.get("side", "left") == "left" else 1
    tie = p.get("tie")
    nu, nv = folds * 12, 64
    amp = [r.uniform(0.7, 1.3) for _ in range(folds + 1)]
    ph = [r.uniform(-0.5, 0.5) for _ in range(folds + 1)]
    ox = r.random() * 40
    spill = p.get("spill", 0.16)
    verts = []
    for j in range(nv + 1):
        t = j / nv
        s_down = t * (h + spill)
        y = h - s_down
        out = 0.0
        if y < 0.012:                       # on the floor: it slides out and rucks up
            out = -y + 0.012
            y = 0.012 + 0.02 * abs(math.sin(out * 34 + ox))
        k = 1.0
        if tie:
            hy = max(y, 0)
            k = 0.3 + 0.7 * min(1.0, abs(hy - tie) / (h - tie) * 1.25) ** 0.8 if hy > tie else 0.3 + 0.34 * (1 - hy / tie) ** 0.7
        depth = d * (0.32 + 0.68 * min(1.0, t * 3)) * (0.72 + 0.28 * k)
        for i in range(nu + 1):
            s = i / nu
            fpos = s * folds
            q = int(min(folds - 1, fpos))
            a = amp[q] * (1 - (fpos - q)) + amp[q + 1] * (fpos - q)
            pp = ph[q] * (1 - (fpos - q)) + ph[q + 1] * (fpos - q)
            wave = math.sin(2 * math.pi * fpos + pp * min(1, t * 2))
            wave = math.copysign(abs(wave) ** 0.8, wave)
            z = depth * 0.5 * a * wave + 0.018 * noise.noise((s * 5, y * 1.3, ox)) + 0.01 * noise.noise((s * 16, y * 4, ox))
            x0 = (s - 0.5) * w
            edge = side * w / 2
            x = edge + (x0 - edge) * k + 0.03 * t * noise.noise((s * 3, y * 0.9, ox + 7)) + 0.35 * depth * math.cos(2 * math.pi * fpos) * 0.5 * a * (1.1 - k)
            if out:
                x += 0.12 * out * noise.noise((s * 4, out * 9, ox + 3)) * 3
                z += out * (0.75 + 0.5 * noise.noise((s * 3.2, 1, ox + 11)))
            verts.append((x, y, z))
    c = nu + 1
    faces = [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(nv) for i in range(nu)]
    ob = manor.fab("drape", verts, faces, p.get("material", {"manor": "velvet"}), root, 180)
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.005
    brass = builders.material(kit.BRASS)
    if p.get("rod"):
        L = p["rod"]
        rd = builders.cyl(root, "rod", (p.get("rod_x", 0.0), h + 0.035, 0), 0.016, L, brass, horizontal=True)
        rd.rotation_euler = (0, math.radians(90), 0)
        for s in (-1, 1):
            kit.lathe(root, "finial", [(0.016, 0), (0.022, 0.01), (0.03, 0.03), (0.036, 0.05), (0.026, 0.075), (0.004, 0.09)], brass, (0, 0, 0), 18)
            fo = bpy.context.scene.collection.objects[-1]
            fo.rotation_euler, fo.location = (0, s * math.radians(90), 0), (p.get("rod_x", 0.0) + s * L / 2, 0, h + 0.035)
    for i in range(folds):
        x = (i + 0.25) / folds * w - w / 2
        ring = torus(root, 0.024, 0.0028, brass, 20, 6)
        ring.rotation_euler, ring.location = (0, math.radians(90 + r.uniform(-14, 14)), 0), (x, 0, h + 0.02)
    if tie:
        rope = {"manor": "velvet", "color": [0.32, 0.2, 0.06]}
        wt = w * 0.3
        o = torus(root, 1.0, 0.12, builders.material(rope), 40, 8)
        o.scale, o.location, o.rotation_euler = (wt / 2 + 0.02, d * 0.42, 0.13), (side * (w / 2 - wt / 2), 0, tie), (0, side * math.radians(-14), 0)


def carpet_roll(root, p, w, h, d):
    """A Persian carpet rolled up and got out of the way: w long, h through, its loose end hanging over."""
    m = builders.material(p.get("material", {"pattern": "persian", "width": 1.4}))
    backing = builders.material({"color": [0.16, 0.12, 0.075], "rough": 0.95, "noise": 0.3, "noise_scale": 60.0, "bevel": 0.0})
    turns, n, L = 4.2, 150, 10
    pts = []
    for i in range(n + 1):
        t = i / n
        a = t * turns * 2 * math.pi
        rr = h / 2 * (0.16 + 0.84 * t)
        pts.append((rr * math.cos(a), h / 2 + rr * math.sin(a) * 0.93))
    x, y = pts[-1]
    for i in range(1, 9):   # the loose end
        pts.append((x + p.get("tail", 0.0) * i / 8, y - (y - 0.004) * min(1, i / 5) ** 0.7 if p.get("tail") else y - 0.012 * i))
    vs = [(-w / 2 + w * j / L + 0.012 * noise.noise((i * 0.05, j, 2)), yy + 0.004 * noise.noise((j, i * 0.1, 4)), xx) for j in range(L + 1) for i, (xx, yy) in enumerate(pts)]
    c = len(pts)
    fs = [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(L) for i in range(c - 1)]
    ob = manor.fab("carpet", vs, fs, m, root, 180)
    ob.data.materials.append(backing)
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness, sol.material_offset_rim, sol.material_offset = 0.009, 1, 1
    uv = ob.data.uv_layers[0].data   # the pattern runs along the cloth, not projected through the roll
    run = [0.0]
    for a, b in zip(pts, pts[1:]):
        run.append(run[-1] + math.dist(a, b))
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            vi = ob.data.loops[li].vertex_index
            uv[li].uv = (vs[vi][0] * 1.3, run[vi % c])


def towels(root, p, w, h, d):
    """Bath towels twisted and rammed along the foot of a door: w long."""
    r = seeded(p)
    cols = p.get("colors", [[0.36, 0.34, 0.3], [0.09, 0.14, 0.2], [0.33, 0.2, 0.15]])
    x = -w / 2
    k = 0
    while x < w / 2 - 0.05:
        L = min(r.uniform(0.42, 0.62), w / 2 - x + 0.06)
        n, m = 22, 14
        vs = []
        hh, tw, oz = h * r.uniform(0.8, 1.15), r.uniform(1.5, 3.5), r.uniform(-0.02, 0.03)
        for i in range(n + 1):
            t = i / n
            fat = math.sin(math.pi * min(1, max(0, 0.06 + 0.88 * t))) ** 0.35
            for j in range(m):
                a = 2 * math.pi * j / m
                lump = 1 + 0.2 * math.sin(3 * a + tw * 2 * math.pi * t) + 0.24 * noise.noise((t * 5, math.cos(a) * 1.3, k * 7 + math.sin(a)))
                vs.append((x + L * t, max(0.0, hh * 0.45 + hh * 0.52 * fat * lump * math.sin(a)), oz + d * 0.5 * fat * lump * math.cos(a) + 0.02 * math.sin(t * 7 + k)))
        fs = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)] + [tuple(range(m)), tuple(n * m + j for j in range(m))]
        manor.fab("towel", vs, fs, {"ph": "rough_linen", "mono": 1.0, "tint": [c * 0.8 for c in cols[k % len(cols)]], "scale": 0.7, "bump": 1.6, "bevel": 0.0, "rough": 0.85}, root, 180)
        x += L - 0.07
        k += 1


# ── Paper and books ──────────────────────────────────────────────────────────────
BOOKS = [[0.09, 0.02, 0.016], [0.02, 0.05, 0.04], [0.03, 0.035, 0.07], [0.12, 0.075, 0.035], [0.045, 0.028, 0.02], [0.16, 0.13, 0.085], [0.02, 0.02, 0.022]]


def book(root, at, yaw, w, h, d, col, r, open_=False):
    """One book lying on its back board: at its middle, boards proud of the pages, a rounded spine."""
    e = bpy.data.objects.new("book", None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = root
    e.location = (at[0], -at[2], at[1])
    e.rotation_euler = (0, 0, math.radians(yaw))
    cloth = builders.material({"color": col, "rough": 0.55, "noise": 0.3, "noise_scale": 30.0, "bevel": 0.0015})
    pages = builders.material({"color": [0.42, 0.36, 0.25], "rough": 0.9, "noise": 0.4, "noise_scale": 90.0, "bevel": 0.0})
    b = 0.003
    kit.soft(e, "board", (0, b / 2, 0), (w, b, d), cloth, 0.001, 1)
    kit.soft(e, "board", (0, h - b / 2, 0), (w, b, d), cloth, 0.001, 1)
    builders.part(e, "pages", (0.003, h / 2, 0), (w - 0.012, h - 2 * b, d - 0.01), pages)
    sp = [(-w / 2 - 0.006 * math.sin(math.pi * i / 6), h * i / 6) for i in range(7)]
    vs = [(x, y, z) for z in (-d / 2, d / 2) for x, y in sp]
    manor.fab("spine", vs, [(i, i + 1, 8 + i, 7 + i) for i in range(6)], cloth, e, 180)
    return e


def book_stack(root, p, w, h, d):
    """Books piled flat, "count" of them, none quite square on the last."""
    r = seeded(p)
    y = 0.0
    for i in range(p.get("count", 6)):
        t = r.uniform(0.022, 0.055)
        bw, bd = r.uniform(0.14, 0.2) * p.get("grow", 1.0), r.uniform(0.21, 0.28) * p.get("grow", 1.0)
        book(root, (r.gauss(0, 0.012), y, r.gauss(0, 0.012)), r.gauss(0, 9) + (180 if r.random() < 0.3 else 0), bw, t, bd, r.choice(BOOKS), r)
        y += t + 0.0008


def floor_under(root):
    """How high the floor stands under a spot (x, z) in a prop's own frame, 0 where there is none: slabs
    and blocks lie uneven, and what lies on them must not be cut by their corners, nor by the water between them."""
    from mathutils.bvhtree import BVHTree
    trees = []
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH" and ob.data.name.split(".")[0] in ("slabs", "parquet", "planks", "water_film") and ob.parent is None:
            trees.append(BVHTree.FromPolygons([v.co[:] for v in ob.data.vertices], [q.vertices[:] for q in ob.data.polygons]))
    yaw, at = root.rotation_euler.z, root.location
    c, s = math.cos(yaw), math.sin(yaw)

    def height(x, z):
        gx, gy = at.x + x * c + z * s, at.y + x * s - z * c
        hit = [t.ray_cast((gx, gy, 0.3), (0, 0, -1))[0] for t in trees]
        return max([q.z - at.z for q in hit if q is not None], default=0.0)
    return height


def papers(root, p, w, h, d):
    """Sheets the water carried off and set down: flat where they lie wet, curled where they've begun to
    dry, thick in the middle of the patch. "count"; w by d the patch."""
    r, under = seeded(p), floor_under(root)
    mats = [builders.material(dict(PAPER, color=c)) for c in ([0.28, 0.25, 0.18], [0.2, 0.17, 0.12], [0.17, 0.16, 0.14])]
    ink = {"manor": "letter", "bevel": 0.0, "grime": 0.4}
    for i in range(p.get("count", 24)):
        x, z = r.gauss(0, w / 4), r.gauss(0, d / 4)
        L, W = r.choice(((0.297, 0.21), (0.21, 0.148), (0.24, 0.17)))
        a, curl = r.uniform(0, 2 * math.pi), max(0.0, r.gauss(-0.004, 0.022))
        c, s = math.cos(a), math.sin(a)
        n = 7
        at = lambda u, v: (x + u * L * c - v * W * s, z + u * L * s + v * W * c)
        rest = [[under(*at(a2 / 16 - 0.5, b2 / 16 - 0.5)) for b2 in range(17)] for a2 in range(17)]
        vs = []
        for ii in range(n + 1):
            for jj in range(n + 1):
                u, v = ii / n - 0.5, jj / n - 0.5
                ci, cj = round((u + 0.5) * 16), round((v + 0.5) * 16)     # (wet paper bridges the dips: it lies on the highest thing near)
                y = max(rest[a2][b2] for a2 in range(max(0, ci - 3), min(17, ci + 4)) for b2 in range(max(0, cj - 3), min(17, cj + 4)))
                y += 0.0035 + 0.0006 * (i % 9) + curl * (abs(u + 0.12) * 1.6) ** 2.2 * (0.6 + v) + 0.0025 * noise.noise((u * 5 + i, v * 5, 1))
                vs.append((at(u, v)[0], y, at(u, v)[1]))
        ob = manor.fab("sheet", vs, [(ii * (n + 1) + jj, (ii + 1) * (n + 1) + jj, (ii + 1) * (n + 1) + jj + 1, ii * (n + 1) + jj + 1) for ii in range(n) for jj in range(n)],
                       mats[i % 3] if r.random() < 0.4 else ink, root, 180)
        uv = ob.data.uv_layers[0].data
        for poly in ob.data.polygons:
            for li in poly.loop_indices:
                vi = ob.data.loops[li].vertex_index
                uv[li].uv = (vi // (n + 1) / n, vi % (n + 1) / n)


def hung_picture(root, p, w, h, d):
    """A real picture ("image": its name in the photo ledger) in a plain black frame, w by h, facing local +z."""
    at = manor.face_at(0, 0, 0)
    black = builders.material({"color": [0.012, 0.011, 0.01], "rough": 0.3, "noise": 0.2, "bevel": 0.002})
    manor.rings(at, -w / 2, w / 2, -h / 2, h / 2, [(0, 0), (0, 0.045), (0.008, 0.05), (0.05, 0.034), (0.06, 0.022), (0.066, 0.022)], black, "frame", root,
                cap_mat={"manor": "picture", "image": p["image"], "value": p.get("value", 0.8), "bevel": 0.0, "grime": 0.0})


def bricks(root, p, w, h, d):
    """Street clinkers fetched in and stacked two by two, to stand a leg on."""
    r = seeded(p)
    m = builders.material({"ph": "red_bricks_04", "tint": [0.5, 0.42, 0.38], "scale": 1.0, "bevel": 0.006})
    y = 0.0
    for k in range(p.get("courses", 2)):
        for s in (-1, 1):
            a = 0 if k % 2 == 0 else 90
            ob = kit.soft(root, "clinker", (s * 0.052 if a == 0 else 0, y + 0.0275, s * 0.052 if a else 0), (0.098, 0.055, 0.2), m, 0.006, 2)
            ob.rotation_euler = (0, 0, math.radians(a + r.gauss(0, 4)))
        y += 0.056


# ── The hall ─────────────────────────────────────────────────────────────────────
def staircase(root, p, w, h, d):
    """An Amsterdam stair, as steep as a ladder: a closed string, a turned baluster to each tread, a square
    newel with a ball, a runner held by brass rods, soaked for its first steps. Climbs toward -z; the
    open side is local x = "rail_side" (-1 or 1)."""
    s = p.get("rail_side", -1)
    oak = builders.material(p.get("material", {"manor": "wood", "ph": "dark_wood", "tint": [0.42, 0.33, 0.27], "gloss": 0.65, "scale": 0.9}))
    white = builders.material(p.get("paint", manor.PAINT))
    n = round(h / 0.215)
    rise, go = h / n, d / n
    for i in range(n):
        y, z = (i + 1) * rise, d / 2 - i * go
        kit.soft(root, "tread", (0, y - 0.018, z - go / 2 + 0.012), (w - 0.02, 0.036, go + 0.045), oak, 0.012, 3)
        builders.part(root, "riser", (0, y - rise / 2 - 0.018, z - 0.012), (w - 0.04, rise - 0.03, 0.022), white)
    slope = math.atan2(rise, go)
    # the strings: a deep board each side, its top edge capped, stepping with the pitch
    L = math.hypot(h, d)
    for x, m in ((s * (w / 2 - 0.02), white), (-s * (w / 2 - 0.02), white)):
        lo, hi = 0.27, 0.12
        vs = [(x + q, y, z) for q in (-0.02, 0.02) for y, z in ((0.0, d / 2 + 0.03), (0.0, d / 2 - 0.12), (h - lo, -d / 2), (h + hi, -d / 2), (rise + hi, d / 2 + 0.03))]
        manor.fab("string", vs, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)], m, root, 20)
        kit.soft(root, "string_cap", (x, (rise + h) / 2 + hi + 0.008, 0.015), (0.062, 0.024, L - 0.05), oak, 0.008, 2, rot_x=math.degrees(slope))
    x = s * (w / 2 - 0.02)
    rail = 0.86
    prof = [(0.016, 0.0), (0.016, 0.05), (0.022, 0.06), (0.012, 0.08), (0.013, 0.12), (0.024, 0.24), (0.019, 0.36), (0.011, 0.44), (0.02, 0.46), (0.011, 0.48), (0.015, 0.6), (0.011, rail - 0.1), (0.017, rail - 0.06), (0.012, rail)]
    prof = [(a, b * 1.13) for a, b in prof]   # (into the string below and the rail above)
    broken = p.get("missing", [])
    for i in range(n * 2):
        z = d / 2 - (i + 0.5) * go / 2 - 0.03
        if i in broken or z > d / 2 - 0.08:
            continue
        y = (d / 2 - z) / go * rise + 0.14 + rise * 0.4
        kit.lathe(root, "baluster", prof, white, (x, y - 0.03, z), 14)
    kit.soft(root, "handrail", (x, (rise + h) / 2 + 0.14 + rail + 0.02, 0.02), (0.062, 0.05, L - 0.02), oak, 0.02, 4, rot_x=math.degrees(slope))
    nz = d / 2 + 0.03
    manor.wrap(root, 0.1, 0.1, 0.0, [(0.012, 0), (0.012, 0.2), (0.0, 0.22), (0.0, 1.06), (0.014, 1.08), (0.014, 1.11), (0.004, 1.13)], oak, "newel", back=True, cx=x, cz=nz)
    kit.lathe(root, "newel_ball", [(0.03, 0), (0.03, 0.012), (0.018, 0.024), (0.022, 0.035), (0.05, 0.07), (0.056, 0.1), (0.045, 0.135), (0.018, 0.155), (0.001, 0.158)], oak, (x, 1.13, nz), 24)
    red = builders.material({"manor": "velvet", "color": [0.12, 0.014, 0.012], "wick": 0.12})
    rw = w * 0.62
    vs = []
    for i in range(n):   # the runner, a hair proud of every tread and riser
        y, z = (i + 1) * rise, d / 2 - i * go
        for yy, zz in ((y - rise + 0.004, z + 0.004), (y - 0.03, z + 0.004), (y - 0.008, z + 0.042), (y + 0.006, z + 0.036), (y + 0.006, z - go + 0.008)):
            vs += [(-rw / 2, yy, zz), (rw / 2, yy, zz)]
    manor.fab("runner", vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(vs) // 2 - 1)], red, root, 50)
    rod = builders.material(kit.BRASS)
    for i in range(1, n):
        o = builders.cyl(root, "stair_rod", (0, i * rise + 0.014, d / 2 - i * go + 0.014), 0.007, rw + 0.1, rod, horizontal=True)
        o.rotation_euler = (0, math.radians(90), 0)


def coats(root, p, w, h, d):
    """The family's coats on their pegs, w wide, hung at h: real ones, scanned where they hung and cut off
    their wall (tools/art/coats.py). "row": [which, metres from the middle, 1 or -1 (turned over)]."""
    import numpy as np
    oak, brass = builders.material(TABLE_OAK), builders.material(kit.BRASS)
    kit.soft(root, "peg_board", (0, h, 0.012), (w, 0.12, 0.024), oak, 0.006)
    kit.soft(root, "hat_shelf", (0, h + 0.16, 0.11), (w, 0.022, 0.22), oak, 0.005)
    for s in (-1, 1):
        kit.soft(root, "shelf_bracket", (s * (w / 2 - 0.08), h + 0.1, 0.07), (0.022, 0.1, 0.12), oak, 0.005)
    for name, x, way in p.get("row", [["quilted", -0.41, 1], ["family", 0.19, -1]]):
        f = COATS / f"{name}.npz"
        if not f.exists():
            raise FileNotFoundError(f"{f}: cut the coats out first (python3 tools/art/coats.py)")
        q = np.load(f)
        for u, v in q["pegs"]:
            if v < -0.05:
                kit.soft(root, "peg_block", (x + way * u, h + v, 0.01), (0.1, 0.1, 0.02), oak, 0.006)
            kit.lathe(root, "peg", [(0.01, 0), (0.008, 0.05), (0.016, 0.07), (0.013, 0.085), (0.001, 0.088)], brass, (0, 0, 0), 12)
            pg = bpy.context.scene.collection.objects[-1]
            pg.rotation_euler, pg.location = (math.radians(68), 0, 0), (x + way * u, -0.02, h + v)
        me = bpy.data.meshes.get(f"coat_{name}_{way}")       # (one mesh however many hang: six hundred thousand triangles each)
        if me is None:
            V, T = q["pos"] * [way, 1, 1], q["tris"][:, ::way]
            me = bpy.data.meshes.new(f"coat_{name}_{way}")
            me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], T.tolist())   # (no loops over them)
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", (q["uv"][T.ravel()] * [1, -1] + [0, 1]).astype(np.float32).ravel())
            me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
            me.materials.append(builders.material({"manor": "garment", "image": str(q["picture"]), "value": 0.62, "bevel": 0.0}))
        ob = bpy.data.objects.new("coat", me)
        ob.location = (x, -0.024, h)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = root
    felt = builders.material({"color": [0.045, 0.034, 0.025], "rough": 0.95, "noise": 0.3, "noise_scale": 40.0, "bevel": 0.0})
    kit.lathe(root, "hat", [(0.155, 0.02), (0.158, 0.026), (0.13, 0.014), (0.092, 0.012), (0.09, 0.04), (0.084, 0.09), (0.07, 0.112), (0.04, 0.108), (0.0, 0.092)], felt, (w * 0.2, h + 0.171, 0.115), 40)
    kit.lathe(root, "hat_band", [(0.0915, 0.014), (0.0925, 0.042), (0.0905, 0.044)], builders.material({"color": [0.012, 0.01, 0.01], "rough": 0.6, "noise": 0.2, "bevel": 0.0}), (w * 0.2, h + 0.171, 0.115), 40)


def bulb(root, p, w, h, d):
    """A bare glow: the lamp inside a lantern."""
    ob = kit.lathe(root, "bulb", [(0.0, 0), (w * 0.3, h * 0.1), (w / 2, h * 0.4), (w * 0.4, h * 0.75), (0.0, h)], builders.emissive("bulb_%s" % p.get("color"), tuple(p.get("color", [1.0, 0.62, 0.3])), p.get("strength", 30.0)), (0, 0, 0), 16)
    ob.visible_shadow = False


# ── The street ───────────────────────────────────────────────────────────────────
def rubble(root, p, w, h, d):
    """What a house front leaves when it comes down: a mound of bricks and mortar w by d and h high, joists
    and floorboards sticking out of it."""
    r = seeded(p)
    brick = builders.material({"ph": p.get("brick", "red_bricks_04"), "tint": [0.5, 0.44, 0.4], "bevel": 0.005})
    dust = builders.material({"ph": "brown_mud_02", "tint": [0.8, 0.72, 0.64], "wet": 0.6, "bevel": 0.0})
    n = 26
    top = lambda x, z: h * max(0.0, 1 - ((2 * x / w) ** 2 + (2 * z / d) ** 2)) ** 0.8 * (0.75 + 0.5 * noise.noise((x * 1.3, z * 1.3, p.get("seed", 0))))
    vs = [(w * (i / n - 0.5), top(w * (i / n - 0.5), d * (j / n - 0.5)) * 0.86 - 0.02, d * (j / n - 0.5)) for j in range(n + 1) for i in range(n + 1)]
    manor.fab("mound", vs, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)], dust, root, 180)
    bv, bf = [], []
    from mathutils import Euler
    for _ in range(int(p.get("count", 130) * w * d)):
        x, z = r.gauss(0, w / 4), r.gauss(0, d / 4)
        L, W, H = 0.21 * r.choice((1, 1, 0.55, 0.35)), 0.1, 0.055
        R = Euler((r.gauss(0, 0.6), r.uniform(0, 6.3), r.gauss(0, 0.6))).to_matrix()
        y = top(x, z) if abs(x) < w / 2 and abs(z) < d / 2 else 0.0
        b = len(bv)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    q = R @ Vector((sx * L / 2, sy * H / 2, sz * W / 2))
                    bv.append((x + q.x, y + q.y, z + q.z))
        bf += [tuple(b + i for i in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    manor.fab("bricks", bv, bf, brick, root, 20)
    oak = builders.material({"manor": "wood", "ph": "old_wood_floor", "tint": [0.9, 0.75, 0.6], "gloss": 0.1})
    for _ in range(p.get("beams", 7)):
        L = r.uniform(1.2, 3.4)
        ob = kit.soft(root, "joist", (0, 0, 0), (L, r.choice((0.16, 0.03)), r.choice((0.1, 0.18))), oak, 0.006, 1)
        x, z = r.gauss(0, w / 5), r.gauss(0, d / 5)
        ob.location = (x, -z, top(x, z) + 0.12)
        ob.rotation_euler = (r.gauss(0, 0.4), r.gauss(0, 0.45), r.uniform(0, 6.3))


def flotsam(root, p, w, h, d):
    """A raft of what floats, w by d, on water at the prop's height: planks, leaves, paper, foam and
    plastic, thick in the middle where the eddy holds it."""
    r = seeded(p)
    kinds = [({"manor": "wood", "ph": "old_wood_floor", "tint": [0.3, 0.25, 0.2], "gloss": 0.5, "dry": True, "bevel": 0.0}, 0.03, (0.25, 1.5), (0.04, 0.12), 0.02),
             ({"color": [0.075, 0.045, 0.018], "rough": 0.5, "noise": 0.6, "bevel": 0.0}, 0.68, (0.035, 0.08), (0.025, 0.05), 0.002),
             (dict(PAPER, color=[0.17, 0.155, 0.12]), 0.03, (0.1, 0.28), (0.08, 0.2), 0.002),
             ({"color": [0.13, 0.12, 0.1], "rough": 0.7, "noise": 0.5, "bevel": 0.0}, 0.2, (0.03, 0.12), (0.02, 0.08), 0.006),
             ({"color": [0.05, 0.12, 0.2], "rough": 0.3, "noise": 0.2, "bevel": 0.0}, 0.012, (0.06, 0.22), (0.05, 0.09), 0.05),
             ({"color": [0.3, 0.04, 0.03], "rough": 0.35, "noise": 0.2, "bevel": 0.0}, 0.01, (0.06, 0.2), (0.05, 0.09), 0.05)]
    n = int(p.get("count", 150) * w * d / 2)
    for m, share, (l0, l1), (w0, w1), t in kinds:
        vs, fs = [], []
        for _ in range(max(1, int(n * share))):
            x, z = r.gauss(0, w / 4.4), r.gauss(0, d / 4.4)
            L, W, a = r.uniform(l0, l1) / 2, r.uniform(w0, w1) / 2, r.uniform(0, 6.3)
            c, s = math.cos(a), math.sin(a)
            tip, roll = r.gauss(0, 0.03), r.gauss(0, 0.05)
            b = len(vs)
            for u, v in ((-L, -W), (L, -W), (L, W), (-L, W)):
                for k in (0.35, -0.65):
                    vs.append((x + u * c - v * s, max(-0.05, t * k + 0.004) + u * tip + v * roll, z + u * s + v * c))
            fs += [(b, b + 2, b + 4, b + 6), (b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4), (b + 4, b + 5, b + 7, b + 6), (b + 6, b + 7, b + 1, b)]
        manor.fab("floating", vs, fs, m, root, 20)


def spill(root, p, w, h, d):
    """The street's water going over the quay's edge: a broken sheet w long falling h, foam where it lands."""
    n, k = int(w / 0.05), 8
    vs = []
    for j in range(k + 1):
        t = j / k
        for i in range(n + 1):
            x = w * (i / n - 0.5)
            vs.append((x, -h * t, 0.015 + 0.11 * t ** 0.6 + 0.02 * noise.noise((x * 7, t * 1.5, 1))))
    manor.fab("spill", vs, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(k) for i in range(n)], {"manor": "falling"}, root, 180)


def church_tower(root, p, w, h, d):
    """A church on the skyline, h high: "spires" (a neo-Gothic pair, slate needles over louvred belfries) or
    "crown" (a square brick shaft, stone tiers with columns, and an emperor's crown on top)."""
    brick = builders.material({"color": [0.075, 0.05, 0.042], "rough": 0.9, "noise": 0.3, "bevel": 0.0})
    stone = builders.material({"color": [0.2, 0.19, 0.16], "rough": 0.8, "noise": 0.25, "bevel": 0.0})
    slate = builders.material({"color": [0.05, 0.06, 0.062], "rough": 0.6, "noise": 0.3, "bevel": 0.0})
    clock = builders.emissive("church_clock", (1.0, 0.86, 0.55), 4.0)
    def tier(x, y0, y1, s0, s1, m):
        vs = [(x + sx * s / 2, y, sz * s / 2) for y, s in ((y0, s0), (y1, s1)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        kit.mesh("tier", vs, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], m, root)
    if p.get("style", "spires") == "spires":
        for s in (-1, 1):
            x = s * w * 0.33
            tier(x, 0, h * 0.42, w * 0.24, w * 0.23, brick)
            tier(x, h * 0.42, h * 0.45, w * 0.27, w * 0.27, stone)
            tier(x, h * 0.45, h * 0.6, w * 0.21, w * 0.2, brick)
            for z in (-1, 1):
                for k in (-1, 1):   # louvred openings
                    builders.part(root, "louvre", (x + k * w * 0.05, h * 0.52, z * w * 0.106), (w * 0.05, h * 0.09, 0.1), slate)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    kit.lathe(root, "pinnacle", [(w * 0.022, h * 0.58), (w * 0.022, h * 0.63), (0.02, h * 0.71)], stone, (x + sx * w * 0.1, 0, sz * w * 0.1), 6, False)
            kit.lathe(root, "needle", [(w * 0.105, h * 0.6), (w * 0.06, h * 0.78), (0.05, h * 0.985)], slate, (x, 0, 0), 8, False)
            kit.lathe(root, "cross", [(0.09, h * 0.97), (0.09, h * 1.01)], stone, (x, 0, 0), 6, False)
        kit.mesh("gable", [(-w * 0.22, 0, 0), (w * 0.22, 0, 0), (w * 0.22, h * 0.36, 0), (0, h * 0.52, 0), (-w * 0.22, h * 0.36, 0)], [(0, 1, 2, 3, 4)], brick, root)
        return
    tier(0, 0, h * 0.5, w, w * 0.97, brick)
    for y0, y1, s0, m in ((0.5, 0.53, 1.12, stone), (0.53, 0.66, 0.84, stone), (0.66, 0.685, 0.98, stone), (0.685, 0.79, 0.64, stone), (0.79, 0.81, 0.76, slate), (0.81, 0.89, 0.46, stone), (0.89, 0.905, 0.54, slate)):
        tier(0, h * y0, h * y1, w * s0, w * s0 * 0.98, m)
    for s in (-1, 1):
        for z in (-1, 1):
            kit.lathe(root, "column", [(w * 0.045, h * 0.53), (w * 0.04, h * 0.66)], stone, (s * w * 0.41, 0, z * w * 0.41), 8, True)
        builders.part(root, "clock", (0, h * 0.6, s * w * 0.43), (w * 0.34, w * 0.34, 0.15), clock)
    kit.lathe(root, "crown", [(w * 0.2, h * 0.905), (w * 0.27, h * 0.925), (w * 0.24, h * 0.95), (w * 0.08, h * 0.968), (w * 0.05, h * 0.975), (w * 0.06, h * 0.985), (0.05, h * 1.0)], stone, (0, 0, 0), 16)


# ── Light ────────────────────────────────────────────────────────────────────────
def pleated_lamp(root, p, w, h, d):
    """A turned brass lamp under a pleated silk shade, still burning (the light itself is the spec's).
    w: the shade's width at its foot; h: the whole height."""
    brass = builders.material({"color": [0.42, 0.28, 0.1], "rough": 0.3, "metal": 1.0, "noise": 0.25, "rust": 0.1, "bevel": 0.0})
    sh = p.get("shade_h", h * 0.42)
    k = h - sh * 0.72
    kit.lathe(root, "stem", [(0.0, 0.0), (0.105, 0.0), (0.108, 0.012), (0.09, 0.03), (0.04, 0.045), (0.022, 0.07), (0.018, k * 0.3), (0.04, k * 0.4), (0.058, k * 0.55), (0.046, k * 0.7), (0.018, k * 0.8), (0.014, k), (0.0, k)], brass, (0, 0, 0), 40)
    n, r0, r1 = 72, w / 2, w * 0.29
    vs = []
    for j in range(9):
        t = j / 8
        R = r0 + (r1 - r0) * t ** 0.85
        for i in range(n * 2):
            a = math.pi * i / n
            q = R + (0.006 if i % 2 else -0.004)
            vs.append((q * math.cos(a), h - sh + sh * t, q * math.sin(a)))
    c = n * 2
    ob = manor.fab("lampshade", vs, [(j * c + i, j * c + (i + 1) % c, (j + 1) * c + (i + 1) % c, (j + 1) * c + i) for j in range(8) for i in range(c)],
                   {"manor": "shade", "color": p.get("color", [1.0, 0.56, 0.22]), "strength": p.get("strength", 7.0)}, root, 10)
    ob.visible_shadow = False
    for R, y in ((r0 + 0.004, h - sh), (r1 + 0.004, h)):
        kit.lathe(root, "shade_rim", [(R - 0.004, -0.004), (R + 0.003, -0.004), (R + 0.003, 0.006), (R - 0.004, 0.006)], builders.material({"manor": "velvet", "color": [0.2, 0.11, 0.03]}), (0, y, 0), 72).visible_shadow = False


PROPS = {f.__name__: f for f in (chimneypiece, kussenkast, bolpoot, drape, carpet_roll, towels, book_stack, papers, hung_picture, bricks, pleated_lamp, staircase, coats, bulb, rubble, flotsam, spill, church_tower)}
kit.PROPS.update(PROPS)
