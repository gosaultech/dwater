# damned_waters/tools/blender/steeg.py
# Purpose: the Kalversteeg, behind the shops: a restaurant's back door propped open on its kitchen, a pan left on the flame; the duct
# that carries its fat up the wall; crates and drums put out for a van that won't come.
#   {"type": "achterdeur", "pos": the middle of the door at the wall's face, "yaw": out of the wall, "size": [wide, high, deep], "brick": material}
#        a strip of wall between two fronts ("wide"), a door in it, and behind it a tiled kitchen "deep" metres back
#   {"type": "afzuigkanaal", "size": [0.5, high, 0.4], "from": where it leaves the wall}      a sheet-steel duct up a front
#   {"type": "bierfusten", "size": [w, h, d], "count": 5, "seed"}          steel kegs, one on its side
#
# ELI5: the side of the restaurant they don't put on the postcard.
import math
import random

import builders
import hero_props
import kit
import manor

at = lambda u, v, w: (u, v, w)
STEEL = {"color": [0.5, 0.51, 0.52], "color2": [0.36, 0.37, 0.38], "rough": 0.26, "metal": 1.0, "noise": 0.6, "grime": 0.8, "streaks": 0.7, "silt": 0.6, "bevel": 0.0}
DOOR = {"manor": "paint", "color": [0.03, 0.05, 0.045], "rough": 0.34, "noise": 0.5, "grime": 0.9, "streaks": 0.8, "silt": 0.7, "bevel": 0.002}
BLACK = {"color": [0.012, 0.012, 0.012], "rough": 0.5, "noise": 0.5, "bevel": 0.0}


def achterdeur(root, p, w, h, d):
    r = random.Random(p.get("seed", 3))
    m = builders.material
    brick, door, steel, black = m(p["brick"]), m(DOOR), m(STEEL), m(BLACK)
    tile = m({"ph": "dirty_tiles", "tint": [0.95, 0.93, 0.86], "rough": 0.22, "scale": 0.8})
    floor = m({"ph": "granite_tile", "tint": [0.35, 0.33, 0.31], "wet": 0.9, "puddles": 0.0})
    stone = m({"ph": "large_sandstone_blocks", "tint": [0.17, 0.165, 0.16], "wet": 0.7})
    a, top = 0.5, 2.18
    # ── the wall, the opening's lining, a step ──
    manor.slab(at, -w / 2, -a, -0.1, h, -0.28, 0.0, brick, "muur", root)
    manor.slab(at, a, w / 2, -0.1, h, -0.28, 0.0, brick, "muur", root)
    manor.slab(at, -a, a, top, h, -0.28, 0.0, brick, "muur", root)
    kit.soft(root, "latei", (0, top + 0.11, 0.004), (2 * a + 0.42, 0.22, 0.05), stone, 0.012, 3)
    kit.soft(root, "drempel", (0, 0.035, 0.06), (2 * a + 0.1, 0.11, 0.5), stone, 0.015, 3)
    for s in (-1, 1):
        kit.soft(root, "kozijn", (s * (a - 0.03), top / 2, -0.12), (0.075, top, 0.13), door, 0.006, 2)
    kit.soft(root, "kozijn", (0, top - 0.035, -0.12), (2 * a, 0.075, 0.13), door, 0.006, 2)
    # ── the door, back against the wall, a crate against it ──
    e = builders.empty_at("deur", (p.get("hang", -1) * (a - 0.02), 0, 0.0), p.get("hang", -1) * p.get("open", 118))
    e.parent = root
    s = -p.get("hang", -1)
    dw = 2 * a - 0.12
    kit.soft(e, "blad", (s * dw / 2, top / 2 + 0.05, 0.0), (dw, top - 0.12, 0.05), door, 0.006, 2)
    kit.soft(e, "schopplaat", (s * dw / 2, 0.28, -0.028), (dw - 0.06, 0.36, 0.006), steel, 0.002, 1)
    kit.soft(e, "schopplaat", (s * dw / 2, 0.28, 0.028), (dw - 0.06, 0.36, 0.006), steel, 0.002, 1)
    for z in (-0.05, 0.05):
        manor.tube([(s * (dw - 0.07), 0.98, 0.0), (s * (dw - 0.07), 0.98, z), (s * (dw - 0.2), 0.98, z)], 0.0105, steel, 10, "kruk").parent = e
    manor.tube([(s * 0.05, top - 0.1, -0.06), (s * 0.42, top - 0.1, -0.09)], 0.016, steel, 10, "dranger").parent = e
    # ── the kitchen behind it ──
    x0, x1, z0, hi = -w / 2 + 0.1 - 0.7, w / 2 - 0.1 + 0.5, -0.28 - d, 2.75
    for u0, u1, v0, v1, w0, w1, q, n in ((x0, x1, 0, hi, z0 - 0.05, z0, tile, "achterwand"), (x0 - 0.05, x0, 0, hi, z0, -0.28, tile, "zijwand"), (x1, x1 + 0.05, 0, hi, z0, -0.28, tile, "zijwand"),
                                         (x0, -a, 0, hi, -0.33, -0.281, tile, "voorwand"), (a, x1, 0, hi, -0.33, -0.281, tile, "voorwand"), (x0, x1, hi, hi + 0.05, z0, -0.28, m({"ph": "ceiling_interior", "tint": [0.5, 0.47, 0.4]}), "plafond"), (x0, x1, -0.12, -0.004, z0, 0.0, floor, "vloer")):
        manor.slab(at, u0, u1, v0, v1, w0, w1, q, n, root)
    cx = p.get("stove", 0.15)
    hero_props.place(root, "keuken", at=(cx, 0.0, z0 + 0.4), yaw=-90)
    # a steel bench along one side, a rail of ladles over it, pans under it
    bx = x1 - 0.33
    kit.soft(root, "werkblad", (bx, 0.9, z0 + d / 2), (0.62, 0.04, d - 0.9), steel, 0.004, 2)
    kit.soft(root, "onderblad", (bx, 0.3, z0 + d / 2), (0.56, 0.025, d - 0.95), steel, 0.004, 2)
    for z in (z0 + 0.5, z0 + d - 0.5):
        for x in (bx - 0.27, bx + 0.27):
            manor.tube([(x, 0, z), (x, 0.9, z)], 0.019, steel, 10, "poot").parent = root
    manor.tube([(x1 - 0.05, 1.62, z0 + 0.3), (x1 - 0.05, 1.62, z0 + d - 0.3)], 0.009, steel, 8, "rail").parent = root
    for i in range(9):
        z, L = z0 + 0.45 + i * (d - 0.9) / 8, r.uniform(0.26, 0.42)
        manor.tube([(x1 - 0.07, 1.62, z), (x1 - 0.075, 1.62 - L, z)], 0.005, steel, 6, "steel").parent = root
        kit.lathe(root, "lepel", [(0.0, 0.0), (0.03, 0.008), (0.042, 0.03), (0.043, 0.04), (0.038, 0.032), (0.0, 0.012)], steel, (x1 - 0.09, 1.6 - L - 0.03, z), 16)
    for i in range(6):
        q, y = r.uniform(0.09, 0.17), 0.315 if i % 2 else 0.92
        pan(root, bx + r.uniform(-0.1, 0.1), y, z0 + 0.6 + i * (d - 1.3) / 5, q, r.uniform(0.08, 0.2), steel if i % 3 else black, r.uniform(0, 6.3))


def pan(root, x, y, z, q, high, m, a, handle=True):
    kit.lathe(root, "pan", [(0.0, 0.0), (q * 0.9, 0.0), (q, 0.012), (q, high), (q + 0.006, high + 0.003), (q - 0.006, high), (q - 0.008, 0.014), (0.0, 0.01)], m, (x, y, z), 36)
    if handle:
        c, s = math.cos(a), math.sin(a)
        manor.tube([(x + c * q, y + high * 0.8, z + s * q), (x + c * (q + 0.06), y + high * 0.86, z + s * (q + 0.06)), (x + c * (q + 0.24), y + high * 0.9, z + s * (q + 0.24))], [0.011, 0.009, 0.011], m, 10, "steel").parent = root


def brander(root, p, w, h, d):
    """A burnt pan on a gas ring that's still lit: a crown of small blue flames, the underside of the pan red."""
    r = random.Random(4)
    q = p.get("r", 0.15)
    burnt = builders.material({"color": [0.01, 0.009, 0.008], "color2": [0.05, 0.03, 0.02], "rough": 0.75, "noise": 0.9, "bevel": 0.0})
    pan(root, 0, 0.045, 0, q, 0.13, burnt, 0.6)
    kit.lathe(root, "aangebrand", [(q - 0.01, 0.1), (q * 0.6, 0.085), (q * 0.3, 0.1), (0.0, 0.092)], burnt, (0, 0, 0), 30, caps=False)
    kit.lathe(root, "gloed", [(0.0, 0.041), (q * 0.7, 0.041)], builders.emissive("pangloed", (1.0, 0.12, 0.02), 3.0), (0, 0, 0), 30, caps=False)
    blue, tip = builders.emissive("gasblauw", (0.1, 0.32, 1.0), 9.0), builders.emissive("gasgeel", (1.0, 0.5, 0.12), 7.0)
    for i in range(26):
        a = 2 * math.pi * i / 26
        L = r.uniform(0.02, 0.034)
        x, z = 0.075 * math.cos(a), 0.075 * math.sin(a)
        manor.tube([(x, 0.008, z), (x * 1.22, 0.02, z * 1.22), (x * 1.42, 0.02 + L, z * 1.42)], [0.004, 0.0052, 0.0005], blue if i % 5 else tip, 7, "vlam").parent = root


def afzuigkanaal(root, p, w, h, d):
    """A square duct of folded steel out of the wall and up it, flanged every metre, fat run down from each seam, a cowl at the top."""
    steel, y0 = builders.material(STEEL), p.get("from", 2.7)
    fat = builders.material({"color": [0.05, 0.03, 0.012], "rough": 0.2, "noise": 0.5, "bevel": 0.0})
    c = d / 2 + 0.05
    kit.soft(root, "bocht", (0, y0, c / 2), (w, d, c + d / 2), steel, 0.012, 2)
    kit.soft(root, "kanaal", (0, (y0 + h) / 2, c), (w, h - y0, d), steel, 0.008, 2)
    y = y0 + 0.5
    while y < h:
        kit.soft(root, "flens", (0, y, c), (w + 0.07, 0.04, d + 0.07), steel, 0.004, 1)
        for s in (-1, 1):
            manor.tube([(s * (w / 2 + 0.03), y - 0.06, 0.0), (s * (w / 2 + 0.03), y - 0.06, c)], 0.012, steel, 8, "beugel").parent = root
        y += 1.05
    r = random.Random(8)
    for _ in range(16):
        x, y = r.uniform(-w / 2 + 0.04, w / 2 - 0.04), y0 + 0.5 + 1.05 * r.randrange(max(1, int(h - y0 - 0.5)))
        manor.tube([(x, y - 0.02, c + d / 2 + 0.001), (x + r.gauss(0, 0.006), y - r.uniform(0.15, 0.7), c + d / 2 + 0.001)], [0.006, 0.0025], fat, 6, "vet").parent = root


def bierfusten(root, p, w, h, d):
    r, steel = random.Random(p.get("seed", 2)), builders.material(dict(STEEL, rough=0.34))
    prof = [(0.0, 0.03), (0.15, 0.03), (0.19, 0.0), (0.2, 0.01), (0.197, 0.06), (0.187, 0.09), (0.187, 0.2), (0.196, 0.215), (0.196, 0.235), (0.187, 0.25), (0.187, 0.4), (0.196, 0.415), (0.196, 0.435), (0.187, 0.45), (0.187, 0.52), (0.197, 0.55), (0.2, 0.6), (0.19, 0.61), (0.185, 0.56), (0.05, 0.575), (0.04, 0.6), (0.0, 0.6)]
    n = p.get("count", 5)
    for i in range(n):
        x, z = -w / 2 + 0.21 + (i % 3) * 0.43 + r.gauss(0, 0.02), -d / 2 + 0.21 + (i // 3) * 0.43 + r.gauss(0, 0.02)
        e = builders.empty_at("fust", (x, 0.0, z), r.uniform(0, 360))
        e.parent = root
        if i == n - 1 and p.get("down", True):
            e.location, e.rotation_euler = builders.g2b((x + 0.25, 0.2, z + 0.1)), (math.radians(90), 0, math.radians(70))
        kit.lathe(e, "fust", prof, steel, segments=40)


kit.PROPS.update({"achterdeur": achterdeur, "brander": brander, "afzuigkanaal": afzuigkanaal, "bierfusten": bierfusten})
