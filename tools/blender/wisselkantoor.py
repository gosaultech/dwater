# damned_waters/tools/blender/wisselkantoor.py
# Purpose: the fittings of the exchange office on the Damrak and of the stockroom next to it: the cashiers' bullet-proof glass, starred and
# hand-printed, the board of rates, the safe and what it doesn't hold, the tills, a queue's posts and belts, loose notes; a rooflight, a
# torch, a bed made on top of the racking.
#   {"type": "kassaglas", "size": [5.8, 2.6, 0.3], "stars": [[u, v, r]], "hands": 14, "slots": 3}   it stands on y 0, the customers' side +z
#   {"type": "koersbord", "size": [2.6, 1.1, 0.12]}      rates by ISO code, lit      {"type": "nummerbord", "text": "148"}
#   {"type": "kluisje", "size": [0.75, 1.3, 0.7], "ajar": 105}   {"type": "geldlade"}   {"type": "biljetten", "count": 60}
#   {"type": "wachtlint", "posts": [[x, z, down], ..]}   {"type": "daklicht"}   {"type": "zaklamp"}   {"type": "bovenbed", "size": [2.0, 0.3, 0.6]}
#
# ELI5: a counter is a wall with a polite hole in it.
import math
import random

import bpy
import numpy as np

import afdruk
import builders
import kit
import manor
import street
import winkels
from winkels import EIKEN, MESSING, STAAL, ZWART, under

KOERSEN = (("USD", "0,8912", "0,9764"), ("GBP", "1,1035", "1,2280"), ("CHF", "0,9871", "1,0823"), ("JPY", "0,0054", "0,0063"), ("SEK", "0,0826", "0,0941"), ("NOK", "0,0797", "0,0912"), ("DKK", "0,1278", "0,1401"), ("CAD", "0,6402", "0,7185"))


def ster(root, u, v, R, z, m, r):
    """Where something hit it: a white crushed heart, cracks running out, rings broken across them."""
    V, F = [], []

    def scheur(a, b, k):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1e-6
        ox, oy, q = -dy / n * k, dx / n * k, len(V)
        V.extend([(a[0] + ox, a[1] + oy, z), (a[0] - ox, a[1] - oy, z), (b[0] - ox * 0.4, b[1] - oy * 0.4, z), (b[0] + ox * 0.4, b[1] + oy * 0.4, z)])
        F.append((q, q + 1, q + 2, q + 3))

    n = r.randint(13, 19)
    arms = []
    for i in range(n):
        a, long, p, arm = 6.2832 * (i + r.uniform(-0.3, 0.3)) / n, R * r.uniform(0.45, 1.0), (u, v), []
        for j in range(1, 6):
            q = (u + math.cos(a) * long * j / 5, v + math.sin(a) * long * j / 5)
            a += r.gauss(0, 0.07)
            scheur(p, q, 0.0022 * (1.15 - j / 6))
            arm.append(q)
            p = q
        arms.append(arm)
    for j in range(3):
        for i in range(n):
            if r.random() < 0.8:
                scheur(arms[i][j], arms[(i + 1) % n][j], 0.0012)
    q = len(V)
    V.append((u, v, z))
    V.extend((u + math.cos(6.2832 * i / 16) * R * 0.1 * r.uniform(0.7, 1.2), v + math.sin(6.2832 * i / 16) * R * 0.1 * r.uniform(0.7, 1.2), z) for i in range(16))
    F.extend((q, q + 1 + i, q + 1 + (i + 1) % 16) for i in range(16))
    kit.mesh("ster", V, F, m, root)


def silt_print(seed, drag):
    """The silt of one hand: a picture (afdruk.py) that lets light through where it is thin. Its name keeps it out of the depth plate, with the glass it is on."""
    name = f"doorzicht_hand_{seed}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    a = afdruk.afdruk(seed, drag)[::-1]
    img = bpy.data.images.new(name, a.shape[1], a.shape[0], float_buffer=True, is_data=True)
    img.pixels.foreach_set(np.repeat(a[:, :, None], 4, 2).ravel())
    img.pack()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tex, clear, silt, mix, out = (nt.nodes.new("ShaderNode" + k) for k in ("TexImage", "BsdfTransparent", "BsdfDiffuse", "MixShader", "OutputMaterial"))
    tex.image, tex.extension = img, "CLIP"
    silt.inputs["Color"].default_value = (0.15, 0.115, 0.075, 1)
    nt.links.new(tex.outputs["Color"], mix.inputs[0])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(silt.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def hand(root, u, v, z, turn, seed, drag=0.0):
    """One print on the glass, some of them dragged down it."""
    c, s, a = math.cos(turn), math.sin(turn), afdruk.WIDE / 2
    at = lambda x, y: (u + x * c - y * s, v + x * s + y * c, z)
    ob = kit.mesh("hand", [at(-a, -afdruk.DOWN), at(a, -afdruk.DOWN), at(a, afdruk.UP), at(-a, afdruk.UP)], [(0, 1, 2, 3)], silt_print(seed, drag), root)
    uv = ob.data.uv_layers.new(name="print") if not ob.data.uv_layers else ob.data.uv_layers[0]
    for k, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[k].uv = q


def kassaglas(root, p, w, h, d):
    r = random.Random("%s glas" % p.get("seed", 1))
    steel, wood, dark = builders.material(dict(STAAL, rough=0.32)), builders.material(dict(EIKEN, tint=[0.5, 0.3, 0.19])), builders.material(ZWART)
    crack = builders.material({"color": [0.62, 0.66, 0.66], "rough": 0.5, "bevel": 0.0, "grime": 0.0, "silt": 0.0})
    base, n = 1.02, p.get("slots", 3)
    street.lbox(root, "onder", (-w / 2, 0, -0.1), (w / 2, base - 0.04, 0.06), wood)
    F = lambda u, v, q: (u, v, 0.06 + q)
    m = round(w / 0.6)
    for i in range(m):
        manor.rings(F, -w / 2 + w * i / m + 0.03, -w / 2 + w * (i + 1) / m - 0.03, 0.17, base - 0.12, manor.FIELDED, wood, "paneel", root)
    manor.run(F, -w / 2, w / 2, 0.0, [(0.0, 0.0), (0.03, 0.0), (0.03, 0.1), (0.015, 0.12), (0.0, 0.13)], wood, "plint", root)
    kit.soft(root, "blad", (0, base - 0.02, -0.05), (w, 0.045, 0.62), builders.material({"manor": "marble", "color": [0.05, 0.06, 0.055], "vein": [0.4, 0.4, 0.36], "rough": 0.14}), 0.01, 3)
    for i in range(n + 1):
        x = -w / 2 + 0.03 + (w - 0.06) * i / n
        kit.soft(root, "stijl", (x, (base + h) / 2, 0), (0.06, h - base, 0.09), steel, 0.006, 2)
    kit.soft(root, "regel", (0, h - 0.03, 0), (w, 0.07, 0.1), steel, 0.006, 2)
    kit.soft(root, "regel", (0, base + 0.02, 0), (w, 0.035, 0.08), steel, 0.004, 2)
    for i in range(n):
        a, b = -w / 2 + 0.06 + (w - 0.06) * i / n, -w / 2 + (w - 0.06) * (i + 1) / n
        mid = (a + b) / 2
        for z in (-0.014, 0.014):
            kit.mesh("ruit", [(a, base + 0.035, z), (b, base + 0.035, z), (b, h - 0.06, z), (a, h - 0.06, z)], [(0, 1, 2, 3)], winkels.helder(wall=True), root)
        kit.soft(root, "schaal", (mid, base + 0.004, 0.0), (0.42, 0.012, 0.3), steel, 0.004, 2)      # the dish under the glass
        for s in (-1, 1):
            kit.soft(root, "schaal", (mid + s * 0.2, base + 0.018, 0.0), (0.014, 0.03, 0.3), steel, 0.004, 2)
        kit.lathe(under(root, "rooster", (mid, base + 0.42, 0.016), 0, 0, 90), "rooster", [(0.0, 0.0), (0.075, 0.0), (0.078, 0.006), (0.07, 0.01), (0.0, 0.01)], steel, (0, 0, 0), 36)
        for q in range(19):                                  # the holes to talk through
            t = 2.4 * q
            k = 0.013 * math.sqrt(q)
            kit.lathe(under(root, "gat", (mid + k * math.cos(t), base + 0.42 + k * math.sin(t), 0.0262), 0, 0, 90), "gat", [(0.0, 0.0), (0.0042, 0.0), (0.0, 0.0006)], dark, (0, 0, 0), 8)
        street.text(root, "KASSA %d" % (i + 1), (mid, h - 0.055, 0.052), 0.045, builders.material({"color": [0.6, 0.58, 0.5], "rough": 0.4, "bevel": 0.0}), "DejaVuSans-Bold.ttf", 0.001)
    for u, v, R in p.get("stars", ()):
        ster(root, u, v, R, 0.0155, crack, r)
    u0, u1, v0, v1 = p.get("reach", (-0.47, 0.47, 1.25, 1.9))      # (where they reached for: most of them where the lamp throws them on a wall)
    for i in range(p.get("hands", 12)):
        most = i % 4
        hand(root, (r.uniform(u0, u1) if most else r.uniform(-0.47, 0.47)) * w, r.uniform(v0, v1) if most else r.uniform(1.25, 1.9), 0.0162, r.gauss(0, 0.35), i, r.choice((0, 0, 0.12, 0.3)))


def koersbord(root, p, w, h, d):
    """The board of rates: a code, what they buy it for, what they sell it for; its figures lit, as if anybody were asking."""
    case, amber, red = builders.material(ZWART), builders.emissive("koers_amber", (1.0, 0.5, 0.08), 4.0), builders.emissive("koers_rood", (1.0, 0.08, 0.03), 4.0)
    kit.soft(root, "kast", (0, h / 2, 0), (w, h, d), case, 0.012, 3)
    rows, z = p.get("rows", 6), d / 2 + 0.001
    a = h / (rows + 1.3)
    wit = builders.emissive("koers_wit", (1.0, 0.92, 0.75), 1.5)
    for x, t in ((-w * 0.33, "EUR"), (0.02 * w, "WIJ KOPEN"), (w * 0.33, "WIJ VERKOPEN")):
        street.text(root, t, (x, h - a * 0.9, z), a * 0.42, wit, "DejaVuSans-Bold.ttf", 0.0008)
    for i, (code, buy, sell) in enumerate(KOERSEN[:rows]):
        y = h - a * (2.0 + i)
        for x, t, m in ((-w * 0.33, code, wit), (0.02 * w, buy, amber), (w * 0.33, sell, red)):
            if (i, x > 0.1 * w) != (3, True):                # (one figure has gone out)
                street.text(root, t, (x, y, z), a * 0.7, m, "DejaVuSansMono-Bold.ttf", 0.0008)


def nummerbord(root, p, w, h, d):
    kit.soft(root, "kast", (0, h / 2, 0), (w, h, d), builders.material(ZWART), 0.01, 3)
    street.text(root, p.get("text", "148"), (0, h * 0.2, d / 2 + 0.001), h * 0.62, builders.emissive("koers_rood", (1.0, 0.08, 0.03), 4.0), "DejaVuSansMono-Bold.ttf", 0.0008)


def kluisje(root, p, w, h, d):
    """A cash safe: thick walls, two shelves, its door back on its hinges; rubber bands on the floor of it."""
    r = random.Random("kluisje")
    green, steel, brass = builders.material({"color": [0.035, 0.07, 0.055], "rough": 0.35, "metal": 0.3, "noise": 0.4, "grime": 0.7, "silt": 0.5, "rust": 0.2, "bevel": 0.0}), builders.material(STAAL), builders.material(MESSING)
    t = 0.09
    for c, s in (((0, t / 2, 0), (w, t, d)), ((0, h - t / 2, 0), (w, t, d)), ((-w / 2 + t / 2, h / 2, 0), (t, h - 2 * t + 0.004, d - 0.004)), ((w / 2 - t / 2, h / 2, 0), (t, h - 2 * t + 0.004, d - 0.004)), ((0, h / 2, -d / 2 + t / 2 + 0.002), (w - 2 * t + 0.004, h - 2 * t + 0.004, t))):
        kit.soft(root, "romp", c, s, green, 0.012, 3)
    for v in (0.42, 0.7):
        kit.soft(root, "plank", (0, h * v, 0), (w - 2 * t, 0.012, d - 2 * t), steel, 0.002, 1)
    e = under(root, "deur", (-w / 2, 0, d / 2), -p.get("ajar", 105))
    kit.soft(e, "deur", (w / 2, h / 2, 0.05), (w, h, 0.1), green, 0.012, 3)
    kit.soft(e, "plaat", (w / 2, h / 2, -0.012), (w - 0.2, h - 0.2, 0.03), steel, 0.004, 2)
    for v in (0.28, 0.5, 0.72):
        kit.lathe(under(e, "grendel", (w - 0.09, h * v, -0.012), 0, -90), "grendel", [(0.0, 0.0), (0.02, 0.0), (0.02, 0.05), (0.016, 0.055), (0.0, 0.055)], steel, (0, 0, 0), 20)
    kit.lathe(under(e, "knop", (w / 2, h * 0.62, 0.1), 0, 0, 90), "knop", [(0.0, 0.0), (0.05, 0.0), (0.05, 0.01), (0.034, 0.016), (0.03, 0.045), (0.0, 0.048)], steel, (0, 0, 0), 36)
    manor.tube([(w / 2, h * 0.44, 0.1), (w / 2, h * 0.44, 0.14), (w / 2 + 0.1, h * 0.44, 0.15)], 0.012, brass, 12, "kruk").parent = e
    rubber = builders.material({"color": [0.4, 0.18, 0.06], "rough": 0.6, "bevel": 0.0, "grime": 0.0})
    for i in range(18):
        a, b, q, x, z = r.uniform(0.018, 0.032), r.uniform(0.012, 0.03), r.uniform(0, 3.1), r.uniform(-0.3, 0.3) * w, r.uniform(-0.25, 0.4) * d
        y = t + 0.002 if i % 3 else h * 0.42 + 0.008
        manor.tube([(x + a * math.cos(k) * math.cos(q) - b * math.sin(k) * math.sin(q), y, z + a * math.cos(k) * math.sin(q) + b * math.sin(k) * math.cos(q)) for k in (6.2832 * j / 16 for j in range(17))], 0.0011, rubber, 5, "elastiek").parent = root


def geldlade(root, p, w, h, d):
    """A till's drawer, out: its cups for coins, its clips up, empty."""
    r, black, steel = random.Random("%s lade" % p.get("seed", 1)), builders.material(ZWART), builders.material(STAAL)
    w, h, d = 0.42, 0.1, 0.4
    for lo, hi in (((-w / 2, 0, -d / 2), (w / 2, 0.006, d / 2)), ((-w / 2, 0, -d / 2), (w / 2, h, -d / 2 + 0.008)), ((-w / 2 - 0.01, 0, d / 2), (w / 2 + 0.01, h + 0.02, d / 2 + 0.014)), ((-w / 2, 0, -d / 2), (-w / 2 + 0.008, h, d / 2)), ((w / 2 - 0.008, 0, -d / 2), (w / 2, h, d / 2)), ((-w / 2, 0, 0.04), (w / 2, h * 0.7, 0.048))):
        street.lbox(root, "lade", lo, hi, steel if lo[2] == -d / 2 else black)
    for i in range(1, 5):
        x = -w / 2 + w * i / 5
        street.lbox(root, "schot", (x - 0.003, 0, -d / 2), (x + 0.003, h * 0.8, d / 2), black)
    for i in range(5):
        x = -w / 2 + w * (i + 0.5) / 5
        manor.tube([(x, 0.02, -d / 2 + 0.02), (x, 0.08 + r.uniform(0, 0.03), -d / 2 + 0.05), (x, 0.1 + r.uniform(0, 0.03), -0.04)], 0.004, steel, 7, "klem").parent = root


def biljetten(root, p, w, h, d):
    """Paper money of no country: a plain tint, a paler border, a disc. Wet, on the floor, not worth bending for."""
    r = random.Random("%s biljetten" % p.get("seed", 1))
    tint = [([0.32, 0.2, 0.15], [0.42, 0.36, 0.27]), ([0.15, 0.22, 0.29], [0.38, 0.4, 0.38]), ([0.2, 0.28, 0.16], [0.4, 0.42, 0.32]), ([0.32, 0.24, 0.1], [0.44, 0.38, 0.25])]
    M = [(builders.material({"color": a, "color2": [v * 0.75 for v in a], "noise": 0.7, "noise_scale": 40.0, "rough": 0.7, "bevel": 0.0, "grime": 0.3}), builders.material({"color": b, "rough": 0.7, "bevel": 0.0, "grime": 0.3})) for a, b in tint]
    for i in range(p.get("count", 50)):
        e, (m, edge) = under(root, "biljet", (r.gauss(0, 0.26) * w, 0.009 + 0.0003 * i, r.gauss(0, 0.26) * d), r.uniform(0, 360), r.gauss(0, 2)), r.choice(M)
        a, b, k, bend = 0.069, 0.037, 6, r.uniform(0.0, 0.016)
        for u, v0, v1, y, q in ((a, -b, b, 0.0, edge), (a * 0.9, -b * 0.84, b * 0.84, 0.0007, m)):
            V = [(u * (2 * j / k - 1), y + bend * abs(2 * j / k - 1) ** 2.4, s) for s in (v0, v1) for j in range(k + 1)]
            kit.mesh("biljet", V, [(j, k + 1 + j, k + 2 + j, j + 1) for j in range(k)], q, e, smooth=True)
        kit.lathe(e, "rond", [(0.0, 0.0), (b * 0.5, 0.0), (0.0, 0.0002)], edge, (a * 0.42, 0.0016 + bend * 0.12, 0), 18)


def wachtlint(root, p, w, h, d):
    """The queue's posts and their belts; where the queue stopped being one, they're down."""
    steel, blue = builders.material(STAAL), builders.material({"color": [0.02, 0.035, 0.12], "rough": 0.7, "bevel": 0.0})
    tops = []
    for x, z, down in p["posts"]:
        e = under(root, "paal", (x, 0.17 if down else 0.0, z), (down or 0), 0, 86 if down else 0)
        kit.lathe(e, "paal", [(0.0, 0.0), (0.17, 0.0), (0.17, 0.012), (0.05, 0.035), (0.028, 0.05), (0.028, 0.9), (0.034, 0.905), (0.034, 0.97), (0.0, 0.98)], steel, (0, 0, 0), 32)
        a = math.radians(down or 0)
        tops.append(((x + 0.93 * math.sin(a), 0.2, z + 0.93 * math.cos(a)) if down else (x, 0.93, z)))
    for a, b in zip(tops, tops[1:]):
        n, V = 16, []
        sag = 0.05 if a[1] > 0.5 and b[1] > 0.5 else 0.0
        for i in range(n + 1):
            t = i / n
            y = max(0.05, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t) - (0.35 * math.sin(math.pi * t) if not sag else 0.0))
            for s in (-0.024, 0.024):
                V.append((a[0] + (b[0] - a[0]) * t, y + s, a[2] + (b[2] - a[2]) * t))
        kit.mesh("lint", V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], blue, root, smooth=True)


# ── The stockroom's ──────────────────────────────────────────────────────────────
def daklicht(root, p, w, h, d):
    """A rooflight in the ceiling, y 0 its underside: a steel frame, wired glass gone grey, the night behind it."""
    steel, wire = builders.material(dict(STAAL, rust=0.5)), builders.material(ZWART)
    for c, s in (((0, 0.0, -d / 2), (w + 0.1, 0.12, 0.06)), ((0, 0.0, d / 2), (w + 0.1, 0.12, 0.06)), ((-w / 2, 0.0, 0), (0.06, 0.12, d)), ((w / 2, 0.0, 0), (0.06, 0.12, d)), ((0, 0.01, 0), (0.035, 0.08, d))):
        kit.soft(root, "raam", c, s, steel, 0.006, 2)
    kit.mesh("nacht", [(-w / 2, 0.03, -d / 2), (w / 2, 0.03, -d / 2), (w / 2, 0.03, d / 2), (-w / 2, 0.03, d / 2)], [(0, 1, 2, 3)], builders.emissive("daklicht", (0.45, 0.62, 0.85), p.get("glow", 1.6)), root).visible_shadow = False
    for i in range(1, round(w / 0.09)):
        manor.tube([(-w / 2 + 0.09 * i, 0.022, -d / 2), (-w / 2 + 0.09 * i, 0.022, d / 2)], 0.0016, wire, 4, "draad").parent = root
    for i in range(1, round(d / 0.09)):
        manor.tube([(-w / 2, 0.022, -d / 2 + 0.09 * i), (w / 2, 0.022, -d / 2 + 0.09 * i)], 0.0016, wire, 4, "draad").parent = root


def zaklamp(root, p, w, h, d):
    """A long steel torch on its side, burning along +z."""
    v = under(root, "lamp", (0, 0.03, 0), 0, 0, 90 + p.get("aim", 0))
    kit.lathe(v, "lamp", [(0.0, -0.2), (0.017, -0.2), (0.019, -0.19), (0.019, 0.02), (0.032, 0.055), (0.034, 0.08), (0.03, 0.08), (0.02, 0.05)], builders.material(ZWART), (0, 0, 0), 30, caps=False)
    kit.lathe(v, "lens", [(0.0, 0.074), (0.029, 0.074), (0.029, 0.076), (0.0, 0.076)], builders.emissive("zaklamp", (1.0, 0.86, 0.62), 80.0), (0, 0, 0), 24).visible_shadow = False


def bovenbed(root, p, w, h, d):
    """A bed made where the water couldn't reach: flattened cartons, a blanket thrown back, a rolled coat to lie on."""
    r = random.Random("bovenbed")
    kart = builders.material({"color": [0.27, 0.185, 0.105], "rough": 0.8, "noise": 0.4, "bevel": 0.0})
    for i in range(3):
        kit.soft(root, "karton", (r.uniform(-0.04, 0.04), 0.008 + 0.014 * i, r.uniform(-0.02, 0.02)), (w * r.uniform(0.86, 0.98), 0.012, d * 0.94), kart, 0.003, 1)
    for name, x0, x1, z0, z1, y0, m, seed in (("deken", -0.12, 0.5, -0.62, 0.72, 0.06, {"color": [0.11, 0.022, 0.016], "color2": [0.07, 0.018, 0.012], "noise": 0.8, "noise_scale": 60.0, "rough": 0.95, "bevel": 0.0}, 3), ("laken", -0.3, -0.09, -0.45, 0.45, 0.05, {"color": [0.4, 0.38, 0.32], "rough": 0.9, "bevel": 0.0}, 5)):
        nx, nz, V = 110, 90, []
        q = random.Random(seed)
        folds = [(q.uniform(5, 12), q.uniform(-9, 9), q.uniform(0, 6.28), q.uniform(0.004, 0.011)) for _ in range(5)] + [(q.uniform(14, 42), q.uniform(-34, 34), q.uniform(0, 6.28), q.uniform(0.003, 0.008)) for _ in range(9)]
        for i in range(nx + 1):
            for j in range(nz + 1):
                x, z = (x0 + (x1 - x0) * i / nx) * w, (z0 + (z1 - z0) * j / nz) * d
                y = y0 + 0.085 + sum(a * (1 - 2 * abs(math.sin((x * u + z * v + k) / 2 + 0.5 * math.sin(3 * x + 2 * z + k))) ** 0.6) for u, v, k, a in folds)      # (creased, not waved)
                z += 0.05 * math.sin(3.1 * x + seed)         # (thrown back, not made)
                over = z - d / 2                             # it hangs down over the edge
                if over > 0:
                    y, z = min(y, y0 + 0.06) - over * 1.6, d / 2 + 0.03 + 0.018 * math.sin(x * 14 + 1) + 0.012 * math.sin(x * 37 + 2 + 4 * over) * min(1.0, over * 8)
                V.append((x, max(y, y0) if over <= 0 else y, z))
        kit.mesh(name, V, [(i * (nz + 1) + j, i * (nz + 1) + j + 1, (i + 1) * (nz + 1) + j + 1, (i + 1) * (nz + 1) + j) for i in range(nx) for j in range(nz)], builders.material(m), root, smooth=True)
    e = under(root, "jas", (-w * 0.4, 0.1, 0), 90, 0, 90)
    kit.lathe(e, "jas", [(0.0, -d * 0.4), (0.05, -d * 0.4), (0.085, -d * 0.36), (0.075, -d * 0.1), (0.09, 0.05), (0.078, d * 0.2), (0.085, d * 0.36), (0.04, d * 0.4), (0.0, d * 0.4)], builders.material({"color": [0.05, 0.06, 0.07], "rough": 0.9, "noise": 0.6, "bevel": 0.0}), (0, 0, 0), 26)


kit.PROPS.update({f.__name__: f for f in (kassaglas, koersbord, nummerbord, kluisje, geldlade, biljetten, wachtlint, daklicht, zaklamp, bovenbed)})
