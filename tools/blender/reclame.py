# damned_waters/tools/blender/reclame.py
# Purpose: what lights Rembrandtplein: names, not pictures. Neon bent into real sign painters' lettering on its rails,
# box letters with a lit face, coloured bulbs strung over a front, awnings with the house's name on them, and the club
# with the great screen, still showing a city that isn't there any more.
#   {"type": "neonnaam", "pos": .., "yaw": .., "size": [w, h, 0.2], "text": "De Ster", "font": "yellowtail", "high": 1.4, "color": [..], "tray": [..], "light": W}
#   {"type": "bakletters", ..., "text": "MAANLICHT", "font": "limelight", "high": 0.9, "color": [..], "gap": 0.1, "dead": [3]}
#   {"type": "lampensnoer", "pos": .., "size": [w, h, 0.1], "rows": [heights]}    bulbs of all colours, up and down between the windows
#   {"type": "markies", "pos": .., "size": [w, drop, out], "text": "..", "cloth": [..], "torn": 0..1}    a terrace awning
#   {"type": "schermclub", "pos": .., "size": [w, h, d], "name": "NEONZAAL", "power": W}    the club and its screen
# All of them face local +z; "pos" is the middle of the foot of the thing. Fonts: tools/assets/fonts.
#
# ELI5: the sign shop. Every letter is a tin tray with a glass tube in it, screwed to a rail.
import math
import random
from pathlib import Path

import bpy
import numpy as np

import builders
import kit
import manor
import manor_mats
import street

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
FACE = {"yellowtail": "yellowtail/Yellowtail-Regular.ttf", "sacramento": "sacramento/Sacramento-Regular.ttf", "bebas": "bebasneue/BebasNeue-Regular.ttf",
        "pirata": "pirataone/PirataOne-Regular.ttf", "limelight": "limelight/Limelight-Regular.ttf"}


# ── What it's made of ─────────────────────────────────────────────────────────────
def ledwand(n, out, k):
    """The great screen: its picture (tools/art/plein.py) in dots, brighter seen square on."""
    f = manor_mats.ART / "scherm.png"
    if not f.exists():
        raise FileNotFoundError(f"{f}: paint it first (python3 tools/art/plein.py)")
    uv = n.uv()
    img = n.image(f, uv, True, interp="Linear", ext="EXTEND")
    lw = n.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    face = n.add(0.55, n.mul(n.sub(1.0, lw.outputs["Facing"]), 0.45))
    b = n.shader(out, (0.004, 0.004, 0.005), 0.4, None)
    n.nt.links.new(img, b.inputs["Emission Color"])
    n.put(n.mul(face, k.get("strength", 3.2)), b.inputs["Emission Strength"])
    return b


def doekstof(n, out, k):
    """An awning's canvas: sun-faded on top, black with wet, green along the seams; lit through from below."""
    c = k["color"]
    col = n.mix([q * 0.6 for q in c], c, n.ss(n.noise(1.6, 7.0), 0.32, 0.68))
    runs = n.ss(n.noise(7.0, 6.0, stretch=(1.0, 0.12, 0.12)), 0.5, 0.7)
    col = n.mix(col, (0.018, 0.018, 0.012), n.mul(runs, 0.6))
    s = n.shader(out, col, 0.62, n.bump(n.add(n.noise(520.0, 1.0), n.mul(n.noise(5.0, 4.0), 1.5)), 0.3, 0.004), **{"Sheen Weight": 0.1})
    t = n.node("ShaderNodeBsdfTranslucent")
    n.put(col, t.inputs["Color"])
    m = n.node("ShaderNodeMixShader")
    m.inputs[0].default_value = 0.24
    n.nt.links.new(s.outputs[0], m.inputs[1])
    n.nt.links.new(t.outputs[0], m.inputs[2])
    n.nt.links.new(m.outputs[0], out.inputs["Surface"])
    return s


for f in (ledwand, doekstof):
    manor_mats.RECIPES[f.__name__] = f
    manor_mats.WEAR[f.__name__] = {"bevel": 0.0, "silt": 0.0, "grime": 0.0, "streaks": 0.0, "rust": 0.0}


def lettering(root, body, face, high, m, at=(0, 0, 0), depth=0.0, tube=0.0, offset=0.0, gap=1.0, align="CENTER"):
    """Words `high` metres tall (a capital's height), as an outline of glass tube or as solid letters."""
    cu = bpy.data.curves.new("letters", "FONT")
    cu.body, cu.align_x, cu.align_y, cu.space_character = body, align, "BOTTOM_BASELINE", gap
    cu.font = bpy.data.fonts.load(str(FONTS / FACE[face]) if face in FACE else str(street.FONTS / face), check_existing=True)
    cu.size, cu.offset = high * SIZE.get(face, 1.37), offset
    if tube:
        cu.fill_mode, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "NONE", tube, 2, 8
    else:
        cu.extrude = depth
        cu.bevel_depth = 0.004 if depth > 0.01 else 0.0
    cu.materials.append(m)
    ob = bpy.data.objects.new("letters", cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location, ob.rotation_euler = root, builders.g2b(at), (math.radians(90), 0, 0)
    return ob


SIZE = {"yellowtail": 1.42, "sacramento": 1.5, "bebas": 1.43, "pirata": 1.5, "limelight": 1.36}       # (type size for a capital a metre high)


def wide_of(texts, face, high, gap=1.0):
    """How wide each of these stands: measured in an empty scene of its own (in the street's, every look recounts it all)."""
    sc = bpy.data.scenes.get("meetlat") or bpy.data.scenes.new("meetlat")
    cu = bpy.data.curves.new("maat", "FONT")
    cu.font = bpy.data.fonts.load(str(FONTS / FACE[face]) if face in FACE else str(street.FONTS / face), check_existing=True)
    cu.size, cu.space_character = high * SIZE.get(face, 1.37), gap
    ob, out = bpy.data.objects.new("maat", cu), []
    sc.collection.objects.link(ob)
    for t in texts:
        cu.body = t
        sc.view_layers[0].update()
        box = [q[0] for q in ob.evaluated_get(sc.view_layers[0].depsgraph).bound_box]
        out.append(max(box) - min(box))
    bpy.data.objects.remove(ob, do_unlink=True)
    return out


def paint(c, rough=0.4, **k):
    return builders.material({"color": c, "rough": rough, "noise": 0.4, "grime": 0.9, "streaks": 0.7, "silt": 0.0, "bevel": 0.0, **k})


def rails(root, wide, high, low=0.0, back=-0.17):
    """What a sign hangs on: two angle bars on brackets out of the wall, a transformer, its cable."""
    steel = paint([0.05, 0.05, 0.052], 0.5, metal=0.6, rust=0.8)
    for y in (low + high * 0.2, low + high * 0.72):
        kit.soft(root, "rail", (0, y, back + 0.05), (wide * 0.98, 0.04, 0.03), steel, 0.004, 1)
        for i in range(max(2, round(wide / 1.6)) + 1):
            x = -wide * 0.47 + wide * 0.94 * i / max(2, round(wide / 1.6))
            kit.soft(root, "beugel", (x, y, back), (0.035, 0.035, 0.14), steel, 0.004, 1)
    kit.soft(root, "trafo", (wide * 0.36, low - 0.12, back + 0.02), (0.34, 0.17, 0.13), steel, 0.01, 2)
    manor.tube([(wide * 0.36, low - 0.04, back + 0.02), (wide * 0.33, low + high * 0.1, back + 0.03), (wide * 0.3, low + high * 0.2, back + 0.05)], 0.009, steel, 6, "snoer").parent = root


def neonnaam(root, p, w, h, d):
    """A name in neon: tin trays cut to the lettering, the tube running round inside each, on its rails."""
    c, high, face = p.get("color", [1.0, 0.06, 0.03]), p.get("high", 1.2), p.get("font", "yellowtail")
    key = "neon_%d_%d_%d" % tuple(int(99 * q) for q in c)
    lines = p["text"].split("|")
    y = h if len(lines) > 1 else 0.0
    wide = 0.0
    for i, line in enumerate(lines):
        y0 = (len(lines) - 1 - i) * high * 1.35
        lettering(root, line, face, high, paint(p.get("tray", [0.05, 0.008, 0.008]), 0.35), (0, y0, 0.0), 0.05, offset=high * 0.016)
        wide = max(wide, wide_of([line], face, high)[0])
        lettering(root, line, face, high, builders.emissive(key, tuple(c), p.get("strength", 15.0)), (0, y0, 0.075), tube=p.get("tube", 0.012 + 0.003 * high), offset=-high * (0.004 if face == "sacramento" else 0.018))
        core = [min(1.0, 0.35 + 0.75 * q) for q in c]      # (the hot line down the middle of the glass)
        if face != "sacramento":
            lettering(root, line, face, high, builders.emissive(key + "_kern", tuple(core), p.get("strength", 15.0) * 0.75), (0, y0, 0.079), tube=p.get("tube", 0.012 + 0.003 * high) * 0.42, offset=-high * 0.05)
    rails(root, wide, high * (1.0 + 1.35 * (len(lines) - 1)))
    if p.get("light"):
        ob = street.area_light(root, (0, high * 0.5 * len(lines), 0.35), wide * 0.9, high, p["light"], tuple(c), "neonlicht")
        ob.visible_glossy = False


def bakletters(root, p, w, h, d):
    """Box letters: painted tin sides, a lit plastic face with a rim, a glow on the wall behind them."""
    c, high, face = p.get("color", [0.5, 0.25, 1.0]), p.get("high", 0.8), p.get("font", "bebas")
    words, dead = p["text"], set(p.get("dead", ()))
    key = "bak_%d_%d_%d" % tuple(int(99 * q) for q in c)
    lit, off = builders.emissive(key, tuple(c), p.get("strength", 5.0)), builders.material({"color": [0.16, 0.16, 0.17], "rough": 0.3, "noise": 0.4, "grime": 0.9, "silt": 0.0, "bevel": 0.0})
    side = paint(p.get("tray", [0.02, 0.02, 0.024]), 0.35)
    total, *xs = wide_of([words, *(words[:i] + "|" for i in range(len(words)))], face, high, p.get("gap", 1.0))         # (where each letter starts)
    for i, ch in enumerate(words):
        if not ch.strip():
            continue
        x = -total / 2 + xs[i] - xs[0]
        lettering(root, ch, face, high, side, (x, 0, 0.0), 0.055, offset=0.006, align="LEFT")
        lettering(root, ch, face, high, off if i in dead else lit, (x, 0, 0.062), 0.003, offset=-0.004, align="LEFT")
    rails(root, total, high, 0.0, -0.15)
    if p.get("light"):
        ob = street.area_light(root, (0, high * 0.5, 0.3), total, high, p["light"], tuple(c), "letterlicht")
        ob.visible_glossy = False


BULBS = [(1.0, 0.1, 0.04), (1.0, 0.62, 0.1), (0.1, 0.9, 0.2), (0.08, 0.3, 1.0), (1.0, 0.2, 0.55)]


def lampensnoer(root, p, w, h, d):
    """Fairground bulbs in five colours, strung to and fro across a front, one string come down."""
    r, wire = random.Random(p.get("seed", 1)), builders.material({"color": [0.012, 0.012, 0.012], "rough": 0.7, "silt": 0.0, "bevel": 0.0})
    rows, sets = p.get("rows", [0.0, 1.7, 3.4, 5.1]), [street.Acc() for _ in BULBS]
    dark = street.Acc()
    posts = max(3, round(w / 1.6))
    lines = []
    for j, y in enumerate(rows):
        for i in range(posts):
            a, b = (-w / 2 + w * i / posts, y, 0.05), (-w / 2 + w * (i + 1) / posts, y, 0.05)
            lines.append((a, b, r.uniform(0.12, 0.26)))
    for i in range(posts + 1):                             # and up the piers between the windows
        for y0, y1 in zip(rows, rows[1:]):
            if r.random() < 0.8:
                x = -w / 2 + w * i / posts
                lines.append(((x, y0, 0.05), (x + r.gauss(0, 0.03), y1, 0.05), 0.02))
    lines.append(((-w * 0.18, rows[-1], 0.06), (w * 0.06, 0.4 - rows[0], 0.5), 0.0))      # the one that let go
    k = 0
    for a, b, sag in lines:
        L = math.dist(a, b)
        n = max(3, int(L / 0.1))
        P = [tuple(a[q] + (b[q] - a[q]) * t / n - (sag * 4 * (t / n) * (1 - t / n) if q == 1 else 0) for q in range(3)) for t in range(n + 1)]
        manor.tube(P, 0.0045, wire, 5, "snoer").parent = root
        for t in range(1, n, 3):
            x, y, z = P[t]
            q = dark if r.random() < 0.16 else sets[k % 5]
            k += 1
            for (r0, y0), (r1, y1) in zip(((0.008, 0.0), (0.021, -0.018), (0.026, -0.04), (0.018, -0.062)), ((0.021, -0.018), (0.026, -0.04), (0.018, -0.062), (0.002, -0.07))):
                q.rod((x, y + y0 - 0.02, z + 0.02), (x, y + y1 - 0.02, z + 0.02), r0, r1, 8)
    for c, acc in zip(BULBS, sets):
        acc.build("lampjes", builders.emissive("snoer_%d_%d_%d" % tuple(int(99 * q) for q in c), c, p.get("strength", 9.0)), root)
    dark.build("lampjes_uit", builders.material({"color": [0.06, 0.06, 0.06], "rough": 0.2, "silt": 0.0, "bevel": 0.0}), root)
    if p.get("light"):
        ob = street.area_light(root, (0, (rows[0] + rows[-1]) / 2, 0.5), w, rows[-1] - rows[0], p["light"], (1.0, 0.5, 0.36), "snoerlicht")
        ob.visible_glossy = False


def markies(root, p, w, h, d):
    """A terrace awning: canvas on a cassette and folding arms, `d` metres out and `h` down, bellied with rain, its name
    on the valance. "torn": how far its far corner has come down."""
    r, torn = random.Random(p.get("seed", 1)), p.get("torn", 0.0)
    cloth, white, steel = builders.material({"manor": "doekstof", "color": p.get("cloth", [0.12, 0.012, 0.014])}), paint([0.5, 0.49, 0.45], 0.7), paint([0.3, 0.3, 0.29], 0.35, metal=0.7)
    from mathutils import noise

    def on(u, t):                                          # u across 0..1, t out 0..1
        belly = 0.16 * math.sin(math.pi * t) * (0.55 + 0.45 * abs(math.sin(u * math.pi * round(w / 2.4)))) + 0.03 * noise.noise((u * w * 1.3, t * 3, p.get("seed", 1)))
        low = torn * max(0.0, u - 0.45) ** 1.6 * 2.6 * t
        return (-w / 2 + w * u, -h * t - belly - low, d * t * (1 - 0.25 * torn * max(0.0, u - 0.5) * t))
    nu, nt = int(w * 7), 18
    c = nu + 1
    vs = [on(i / nu, j / nt) for j in range(nt + 1) for i in range(c)]
    manor.fab("doek", vs, [(j * c + i, (j + 1) * c + i, (j + 1) * c + i + 1, j * c + i + 1) for j in range(nt) for i in range(nu)], cloth, root, 180)
    drop = 0.34                                            # the valance: straight, a hem, moving a little
    vs = []
    for j in range(5):
        for i in range(c):
            x, y, z = on(i / nu, 1.0)
            vs.append((x, y - drop * j / 4, z + 0.02 + 0.03 * (j / 4) * math.sin(i * 0.55 + 1.7 * noise.noise((i * 0.1, 0, 3))) * (1 + torn)))
    manor.fab("volant", vs, [(j * c + i, (j + 1) * c + i, (j + 1) * c + i + 1, j * c + i + 1) for j in range(4) for i in range(nu)], cloth, root, 180)
    if p.get("text"):
        n = max(1, int(w * (1 - 0.5 * (torn > 0.2)) / (len(p["text"]) * 0.135 + 1.1)))
        for i in range(n):
            u = (i + 0.5) / n * (1 - 0.45 * (torn > 0.2))
            x, y, z = on(u, 1.0)
            lettering(root, p["text"], p.get("font", "bebas"), 0.15, white, (x, y - 0.25, z + 0.058), 0.001)
    kit.soft(root, "cassette", (0, 0.03, 0.04), (w, 0.15, 0.16), steel, 0.03, 3)
    for u in [i / max(2, round(w / 3)) for i in range(max(2, round(w / 3)) + 1)]:
        u = min(0.985, max(0.015, u))
        x, y, z = on(u, 1.0)
        manor.tube([(x, -0.12, 0.06), (x + 0.35 * (1 if u < 0.5 else -1), (y - 0.1) * 0.5 - 0.1, z * 0.52), (x, y - 0.03, z - 0.02)], 0.022, steel, 8, "arm").parent = root
    a, b = on(0.0, 1.0), on(1.0, 1.0)
    manor.tube([a, on(0.5, 1.0), b], 0.028, steel, 8, "voorlijst").parent = root
    if p.get("light"):                                     # the heaters and lamps still on under it
        glow = p.get("glow", [1.0, 0.36, 0.14])
        for i in range(max(2, round(w / 2.6))):
            x = -w / 2 + w * (i + 0.5) / max(2, round(w / 2.6))
            kit.soft(root, "straler", (x, -0.42, 0.3), (0.9, 0.07, 0.12), steel, 0.01, 2)
            kit.soft(root, "straler_gloed", (x, -0.46, 0.33), (0.82, 0.02, 0.06), builders.emissive("straler", (1.0, 0.16, 0.03), 11.0), 0.006, 1)
        ob = street.area_light(root, (0, -0.6, d * 0.45), w * 0.9, d * 0.6, p["light"], tuple(glow), "terraslicht")
        ob.rotation_euler, ob.visible_glossy = (0, 0, 0), False


def schermclub(root, p, w, h, d):
    """The club with the great screen: a white modern box of the nineteen-thirties, a canopy, a band of windows with the
    floor's lights still turning behind it, its name in spaced letters, and over all that the screen."""
    r, X = random.Random(p.get("seed", 1)), w / 2
    wit = builders.material({"color": [0.36, 0.36, 0.34], "color2": [0.27, 0.268, 0.25], "rough": 0.55, "noise": 0.7, "noise_scale": 3.0, "grime": 1.2, "streaks": 1.7, "silt": 0.3, "bevel": 0.004})
    dark, steel = paint([0.014, 0.014, 0.016], 0.3), paint([0.045, 0.045, 0.048], 0.35, metal=0.6)
    glass = builders.material({"manor": "pane"})
    violet, pink = (0.42, 0.12, 1.0), (1.0, 0.08, 0.5)
    base, band0, band1, name0, s0, s1, sx = 4.1, 4.75, 6.75, 7.05, 8.35, h - 0.9, X - 0.95
    # ── its body ──
    kit.soft(root, "romp", (0, (band1 + h) / 2, -d / 2), (w, h - band1, d), wit, 0.02, 2)
    kit.soft(root, "latei", (0, (base + band0) / 2, -d / 2), (w, band0 - base, d), wit, 0.02, 2)
    kit.soft(root, "achter", (0, h * 0.42, -d + 0.2), (w, h * 0.84, 0.4), dark, 0.01, 1)
    for x in (-X + 0.22, X - 0.22):
        kit.soft(root, "wang", (x, band1 / 2, -d / 2), (0.44, band1, d), wit, 0.02, 2)
    for i in range(1, 8):                                  # its cladding's joints
        x = -X + w * i / 8
        kit.soft(root, "naad", (x, (name0 + s0) / 2 - 0.1, 0.004), (0.012, s0 - name0 + 0.5, 0.01), steel, 0.002, 1)
    kit.soft(root, "dakrand", (0, h + 0.1, 0.05), (w + 0.2, 0.2, 0.36), steel, 0.02, 2)
    # ── the way in: black glass doors, posters, a dark foyer with violet lines of light in it ──
    n = 9
    for i in range(n):
        a, b = -X + 0.5 + (w - 1.0) * i / n, -X + 0.5 + (w - 1.0) * (i + 1) / n
        gone = i in p.get("smashed", (2, 6))
        for x in (a, b):
            kit.soft(root, "stijl", (x, 1.55, -0.7), (0.07, 3.1, 0.09), steel, 0.008, 2)
        for y in (0.12, 1.05, 2.45, 3.1):
            kit.soft(root, "regel", ((a + b) / 2, y, -0.7), (b - a, 0.07 if y > 0.2 else 0.24, 0.07), steel, 0.006, 1)
        if not gone:
            kit.mesh("deurruit", [(a, 0.2, -0.7), (b, 0.2, -0.7), (b, 3.1, -0.7), (a, 3.1, -0.7)], [(0, 1, 2, 3)], glass, root)
    kit.soft(root, "bovenlicht", (0, 3.6, -0.7), (w - 0.9, 0.95, 0.12), dark, 0.01, 2)
    kit.soft(root, "foyervloer", (0, 0.02, -2.7), (w - 0.9, 0.05, 4.0), dark, 0.004, 1)
    kit.soft(root, "foyerwand", (0, 2.0, -4.7), (w - 0.9, 4.0, 0.1), dark, 0.01, 1)
    for i in range(6):
        x = -X + 2.0 + (w - 4.0) * i / 5
        kit.soft(root, "lichtlijn", (x, 1.75, -4.62), (0.035, 2.9, 0.02), builders.emissive("foyer_lijn", violet, 7.0), 0.004, 1)
    kit.soft(root, "kassa", (-X + 3.2, 0.6, -3.4), (2.6, 1.15, 0.7), dark, 0.02, 2)
    ob = street.area_light(root, (0, 3.0, -2.6), w * 0.7, 2.0, p.get("foyer", 90.0), violet, "foyerlicht")
    ob.rotation_euler, ob.visible_glossy = (0, 0, 0), False
    # ── the canopy, its lamps ──
    kit.soft(root, "luifel", (0, base - 0.12, 1.05), (w - 0.3, 0.3, 2.5), steel, 0.03, 3)
    kit.soft(root, "luifelrand", (0, base - 0.12, 2.312), (w - 0.5, 0.07, 0.016), builders.emissive("luifelrand", (0.7, 0.8, 1.0), 9.0), 0.004, 1)
    spots_ = street.Acc()
    for i in range(int(w / 0.62)):
        for z in (0.35, 1.0, 1.65):
            if r.random() < 0.72:
                x = -X + 0.6 + i * 0.62
                spots_.rod((x, base - 0.275, z), (x, base - 0.283, z), 0.05, 0.05, 12)
    spots_.build("luifelspots", builders.emissive("luifelspot", (1.0, 0.78, 0.5), 16.0), root, smooth=False)
    ob = street.area_light(root, (0, base - 0.34, 1.0), w * 0.85, 1.6, p.get("canopy", 160.0), (1.0, 0.76, 0.48), "luifellicht")
    ob.rotation_euler, ob.visible_glossy = (0, 0, 0), False
    # ── the band of windows, the dance floor behind it ──
    n = 14
    for i in range(n + 1):
        x = -X + 0.44 + (w - 0.88) * i / n
        kit.soft(root, "roede", (x, (band0 + band1) / 2, -0.06), (0.06, band1 - band0, 0.12), steel, 0.006, 1)
        if i < n and i not in p.get("broken", (3, 9, 10)):
            b = x + (w - 0.88) / n
            kit.mesh("bandruit", [(x, band0, -0.08), (b, band0, -0.08), (b, band1, -0.08), (x, band1, -0.08)], [(0, 1, 2, 3)], glass, root)
    for y in (band0 + 0.02, band1 - 0.02, band0 + 0.62):
        kit.soft(root, "dorpel", (0, y, -0.05), (w - 0.86, 0.06, 0.14), steel, 0.006, 1)
    kit.soft(root, "zaalwand", (0, (band0 + band1) / 2, -4.4), (w - 0.9, band1 - band0, 0.1), paint([0.05, 0.02, 0.07], 0.6), 0.01, 1)
    kit.soft(root, "zaalvloer", (0, band0 - 0.02, -2.3), (w - 0.9, 0.05, 4.3), dark, 0.004, 1)
    kit.soft(root, "zaalplafond", (0, band1 + 0.02, -2.3), (w - 0.9, 0.05, 4.3), dark, 0.004, 1)
    truss = street.Acc()
    for z in (-1.2, -2.6):
        for y in (band1 - 0.16, band1 - 0.4):
            truss.rod((-X + 0.6, y, z), (X - 0.6, y, z), 0.022, 0.022, 6)
        for i in range(int(w / 0.4)):
            x = -X + 0.7 + i * 0.4
            truss.rod((x, band1 - 0.16, z), (x + 0.2, band1 - 0.4, z), 0.011, 0.011, 5)
    truss.build("truss", steel, root)
    for i in range(11):                                    # the lamps on it, a few still burning
        x, c = -X + 1.2 + (w - 2.4) * i / 10, (violet, pink, (0.1, 0.5, 1.0))[i % 3]
        kit.soft(root, "spot", (x, band1 - 0.55, -1.2), (0.17, 0.22, 0.17), dark, 0.02, 2)
        kit.lathe(root, "spotglas", [(0.0, 0.0), (0.066, 0.0), (0.0, 0.004)], builders.emissive("zaalspot_%d" % (i % 3), c, 30.0 if i % 4 else 0.4), (0, 0, 0), 20).matrix_local = _face(x, band1 - 0.55, -1.112)
    ball, tiles, nn = [], [], 22
    for j in range(nn + 1):
        for i in range(2 * nn):
            a, b = math.pi * j / nn, math.pi * i / nn
            ball.append((0.42 * math.sin(a) * math.cos(b), 0.42 * math.cos(a), 0.42 * math.sin(a) * math.sin(b)))
    tiles = [(j * 2 * nn + i, j * 2 * nn + (i + 1) % (2 * nn), (j + 1) * 2 * nn + (i + 1) % (2 * nn), (j + 1) * 2 * nn + i) for j in range(nn) for i in range(2 * nn)]
    o = kit.mesh("discobal", [(x + 1.6, y + band1 - 0.75, z - 1.9) for x, y, z in ball], tiles, builders.material({"color": [0.6, 0.6, 0.62], "rough": 0.04, "metal": 1.0, "silt": 0.0, "bevel": 0.0}), root)
    for u, c in ((-0.55, violet), (0.0, pink), (0.55, violet)):
        ob = street.area_light(root, (X * u, band1 - 0.2, -2.0), w * 0.3, 2.6, p.get("floor", 200.0) / 3, c, "zaallicht")
        ob.rotation_euler, ob.visible_glossy = (0, 0, 0), False
    # ── its name ──
    e = builders.empty_at("naam", (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b((0, name0 + 0.18, 0.14))
    bakletters(e, {"text": p.get("name", "NEONZAAL"), "font": "bebas", "high": 0.72, "gap": 2.6, "color": [0.86, 0.9, 1.0], "strength": 6.0, "dead": p.get("dead", [5]), "light": 40.0}, 1, 1, 1)
    # ── the screen in its frame ──
    f = 0.42
    for x, y, a, b in ((0, s0 - f / 2, 2 * sx + 2 * f, f), (0, s1 + f / 2, 2 * sx + 2 * f, f), (-sx - f / 2, (s0 + s1) / 2, f, s1 - s0), (sx + f / 2, (s0 + s1) / 2, f, s1 - s0)):
        kit.soft(root, "schermlijst", (x, y, 0.42), (a, b, 0.86), wit, 0.03, 3)
    ob = kit.mesh("scherm", [(-sx, s0, 0.62), (sx, s0, 0.62), (sx, s1, 0.62), (-sx, s1, 0.62)], [(0, 1, 2, 3)], builders.material({"manor": "ledwand", "strength": p.get("strength", 3.2)}), root)
    for li, uv in zip(ob.data.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
        ob.data.uv_layers[0].data[li].uv = uv
    ob.visible_diffuse = False                             # (what it throws on the square are the lamps below: less grain)
    m, q = 0.96, street.Acc()                              # the seams between its cabinets
    for i in range(1, int(2 * sx / m) + 1):
        q.box((-sx + i * m - 0.002, s0, 0.62), (-sx + i * m + 0.002, s1, 0.6225))
    for j in range(1, int((s1 - s0) / m) + 1):
        q.box((-sx, s0 + j * m - 0.002, 0.62), (sx, s0 + j * m + 0.002, 0.6225))
    q.build("kastnaad", dark, root, smooth=False)
    if p.get("power"):
        for u, c in p.get("throws", ((-0.5, (0.06, 0.34, 1.0)), (0.0, (1.0, 0.04, 0.12)), (0.5, (1.0, 0.06, 0.34)))):
            ob = street.area_light(root, (sx * u * 1.25, (s0 + s1) / 2, 0.9), sx * 0.62, s1 - s0, p["power"] / 3, tuple(c), "schermlicht")
            ob.visible_glossy = False
    for x in (-X * 0.6, X * 0.1, X * 0.62):                # what stands on the roof
        kit.soft(root, "airco", (x, h + 0.75, -d * 0.4), (1.9, 1.2, 1.5), steel, 0.03, 2)
    rail = street.Acc()
    for i in range(int(w / 1.5) + 1):
        x = -X + 0.1 + (w - 0.2) * i / int(w / 1.5)
        rail.rod((x, h + 0.2, -0.3), (x, h + 1.15, -0.3), 0.018, 0.018, 6)
    for y in (0.7, 1.15):
        rail.rod((-X + 0.1, h + y, -0.3), (X - 0.1, h + y, -0.3), 0.018, 0.018, 6)
    rail.build("dakhek", steel, root)


def _face(x, y, z):
    from mathutils import Matrix
    return Matrix.Translation(builders.g2b((x, y, z))) @ Matrix.Rotation(math.radians(90), 4, "X")


kit.PROPS.update({"neonnaam": neonnaam, "bakletters": bakletters, "lampensnoer": lampensnoer, "markies": markies, "schermclub": schermclub})
