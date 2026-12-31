# damned_waters/tools/blender/beurspand.py
# Purpose: Damrak's own things (Blender side): Berlage's exchange along the street, with its clock tower standing over the gate; and the
# army's refrigerated trailer, backed up to that gate with its doors open, its lamp on and everybody it was meant for still in it.
#   "beurspand" (its long side along local x, facing +z; the gate at w - 6), "koelwagen" (along local x, its doors at the +x end)
#
# ELI5: a brick wall is easy; this one is famous for being plain. All its beauty is in where the few stones are.
import math
import random

import builders
import gevel
import hero_props
import kit
import manor
import museum
import street
from damplein import _at, peer, stamped, sweep
from museum import ZAND, at
from street import Acc

BRICK = {"manor": "gevelsteen", "ph": "red_brick_03", "tint": [0.62, 0.5, 0.44]}
TOWER_W, GATE = 9.0, (4.0, 5.5)


def _pier(root, u0, u1, v0, v1, out, m):
    """A flat pier of brick laid on the wall."""
    kit.soft(root, "penant", ((u0 + u1) / 2, (v0 + v1) / 2, out / 2 - 0.05), (u1 - u0, v1 - v0, out + 0.1), m, 0.012, 2)


def _corbels(root, u0, u1, v, m, stone):
    """The frieze under the eaves: little brick brackets, a stone on each, a run of stone over them."""
    acc, caps = Acc(), Acc()
    n = max(2, round((u1 - u0) / 0.46))
    for i in range(n):
        u = u0 + (u1 - u0) * (i + 0.5) / n
        for k in range(3):
            acc.box((u - 0.11, v + 0.16 * k, -0.02), (u + 0.11, v + 0.16 * (k + 1) - 0.012, 0.08 + 0.08 * k))
        caps.box((u - 0.13, v + 0.48, -0.02), (u + 0.13, v + 0.56, 0.27))
    acc.build("klossen", m, root, smooth=False)
    caps.build("klosstenen", stone, root, smooth=False)
    manor.run(at, u0, u1, v + 0.56, [(-0.1, 0.0), (0.3, 0.0), (0.34, 0.05), (0.34, 0.2), (0.38, 0.24), (0.38, 0.34), (-0.1, 0.4)], stone, "daklijst", root)


def beurspand(root, p, w, h, d):
    """The Beurs van Berlage (1903), w along the street, its eaves at h: bays between flat piers, two windows under one wide low arch,
    three tall lights over them, three small ones over those; at its end the tower, square and bare, a clock on it, the gate in its
    foot. "tower": how high; "clock": the hour it stopped at; "sign": over the gate."""
    r = random.Random(p.get("seed", 7))
    brick, stone = builders.material(BRICK), builders.material(ZAND)
    white = builders.material({**gevel.PAINT, "color": [0.05, 0.075, 0.065]})
    glass = gevel.combino._glass("oud_glas", (0.5, 0.54, 0.52), 0.85)
    iron = builders.material(gevel.IRON)
    long_ = w - 12.0
    n = p.get("bays", 10)
    bay = long_ / n
    low, mid, top = (1.75, 4.35), (6.75, 10.05), (11.75, 13.55)
    pair, three = [(-0.82, 0.52), (0.82, 0.52)], [(-1.12, 0.4), (0.0, 0.4), (1.12, 0.4)]
    holes, rows = [], []
    for i in range(n):
        c = bay * (i + 0.5)
        for (v0, v1), where in ((low, pair), (mid, three), (top, three)):
            for x, q in where:
                holes.append((c + x - q, c + x + q, v0, v1))
                rows.append((c + x, q, v0, v1))
    gevel.wall(root, long_, h, holes, 31.0, BRICK, [(a, b, c - 0.1) for a, b, c, _ in holes], [(bay * 3 + 0.4, 12.0), (bay * 7 + 0.4, 14.0)], h)
    some, lit = {}, p.get("lit", {})
    for j, (u, q, v0, v1) in enumerate(rows):
        glow = lit.get(str(j))
        key = (q, v0, str(glow) if glow else r.randrange(4))
        if key not in some:
            def one(e, q=q, v0=v0, v1=v1, glow=glow, key=key):
                rr = random.Random(str(key))
                gevel.window(e, -q, q, v0, v1, rr, white, glass, rr.choice((0.0, 0.06, 0.3)), tuple(glow) if glow else None, 0.25, 2, (4, 4) if v1 - v0 > 2.8 else (3, 3))
                gevel.sill(e, -q, q, v0, stone, 0.1, 0.16)
            some[key] = stamped(root, one)
        some[key](u, 0.0, 0.0)

    def heads(e):                                             # what's over each bay's windows: relieving arches, a stone where the piers take them
        gevel.bricks_on_edge(e, -1.75, 1.75, low[1] + 0.32, "segment", 5, BRICK, 0.33)
        for x, q in pair:
            gevel.bricks_on_edge(e, x - q - 0.03, x + q + 0.03, low[1], "flat", 6, BRICK)
        for x, q in three:
            gevel.bricks_on_edge(e, x - q - 0.03, x + q + 0.03, mid[1], "segment", 7, BRICK, 0.33)
            gevel.bricks_on_edge(e, x - q - 0.03, x + q + 0.03, top[1], "flat", 8, BRICK)
        for x in (-1.8, 1.8):
            kit.soft(e, "geboorte", (x, low[1] + 0.3, 0.03), (0.42, 0.34, 0.14), stone, 0.02, 3)
        for x in (-0.56, 0.56):                               # (a slim column of stone between the tall lights)
            kit.lathe(e, "zuiltje", [(0.13, mid[0]), (0.13, mid[0] + 0.16), (0.085, mid[0] + 0.24), (0.08, mid[1] - 0.42), (0.1, mid[1] - 0.38), (0.15, mid[1] - 0.14), (0.15, mid[1] + 0.02)], stone, (x, 0.0, 0.1), 18)
    put = stamped(root, heads)
    for i in range(n):
        put(bay * (i + 0.5), 0.0, 0.0)
    for i in range(n + 1):
        u = min(max(bay * i, 0.32), long_ - 0.32)
        _pier(root, u - 0.32, u + 0.32, 0.9, h - 1.5, 0.2, brick)
        kit.soft(root, "penantkop", (u, h - 1.38, 0.1), (0.78, 0.26, 0.4), stone, 0.03, 3)
        kit.soft(root, "penantvoet", (u, 0.86, 0.1), (0.76, 0.3, 0.36), stone, 0.03, 3)
        if i in (2, 5, 8):
            gevel.pipe(root, u + 0.45, h - 0.9, r, None)
    museum.blocks(_at(root, 0.0, 0.0, 0.0), long_, 0.2, 0.95, [], stone, r, 0.42, 1.2)
    manor.run(at, 0.0, long_, 5.55, [(-0.02, 0.0), (0.05, 0.0), (0.09, 0.05), (0.09, 0.2), (0.03, 0.3), (-0.02, 0.32)], stone, "waterlijst", root)
    manor.run(at, 0.0, long_, 10.95, [(-0.02, 0.0), (0.05, 0.0), (0.05, 0.16), (-0.02, 0.2)], stone, "band", root)
    _corbels(root, 0.0, long_, h - 0.95, brick, stone)
    kit.prism(root, "dak", [(-0.2, 0.0), (0.0, 0.0), (-6.4, 5.6), (-12.8, 0.0)], long_, builders.material({"color": [0.045, 0.05, 0.055], "rough": 0.5, "noise": 0.5, "bevel": 0.0}), ((0.0, h, 0.0), (0, 0, 1), (0, 1, 0), (1, 0, 0)))

    # ── the tower ──
    T, c = p.get("tower", 40.0), long_ + 6.0
    gw, gh = GATE
    t = _at(root, long_, 0.0, 0.0)
    L, R = 6.0 - TOWER_W / 2, 6.0 + TOWER_W / 2
    for a, b, z in ((0.0, L, 0.0), (R, 12.0, 0.0)):           # the low wings on either side of it
        e = _at(t, a, 0.0, z)
        kit.soft(e, "vleugel", ((b - a) / 2, h / 2, -0.4), (b - a, h, 0.8), brick, 0.01, 2)
        museum.blocks(e, b - a, 0.2, 0.95, [], stone, r, 0.42, 0.75)
        _corbels(e, 0.0, b - a, h - 0.95, brick, stone)
    f = _at(t, L, 0.0, 0.5)
    g0, g1 = TOWER_W / 2 - gw / 2, TOWER_W / 2 + gw / 2
    belfry = [(TOWER_W / 2 + x - 0.55, TOWER_W / 2 + x + 0.55, T - 7.6, T - 2.6) for x in (-1.9, 0.0, 1.9)]
    slits = [(TOWER_W / 2 + x - 0.22, TOWER_W / 2 + x + 0.22, v, v + 1.9) for v in (9.6, 14.2, 18.8) for x in (-1.5, 1.5)]
    gevel.wall(f, TOWER_W, T, [(g0, g1, 0.0, gh, -1.6)] + belfry + slits, 57.0, BRICK, [(a, b, v - 0.1) for a, b, v, _ in slits], [(1.0, 30.0)], T)
    for side, x in ((-1, 0.0), (1, TOWER_W)):
        manor.slab(lambda u, v, q, x=x, s=side: (x + s * q, v, u), -TOWER_W, 0.0, 0.0, T, -0.4, 0.0, brick, "torenwang", f)
    night = builders.material({"color": [0.012, 0.011, 0.01], "rough": 0.95, "bevel": 0.0})
    for a, b, v0, v1 in belfry + slits:
        kit.mesh("galm", [(a, v0, -0.5), (b, v0, -0.5), (b, v1, -0.5), (a, v1, -0.5)], [(0, 1, 2, 3)], night, f)
        gevel.sill(f, a, b, v0, stone, 0.1, 0.16)
        gevel.bricks_on_edge(f, a - 0.05, b + 0.05, v1, "segment", 3, BRICK, 0.33)
    for a, b, v0, v1 in belfry:
        louv = Acc()
        for k in range(12):
            y = v0 + (v1 - v0) * (k + 0.3) / 12
            louv.box((a, y, -0.4), (b, y + 0.05, -0.12))
        louv.build("galmborden", iron, f, smooth=False)
    for x in (0.32, TOWER_W - 0.32):
        _pier(f, x - 0.32, x + 0.32, 0.9, T - 1.5, 0.16, brick)
    for v in (8.4, 23.0, T - 8.6):
        manor.run(at, 0.0, TOWER_W, v, [(-0.02, 0.0), (0.18, 0.0), (0.24, 0.06), (0.24, 0.24), (0.16, 0.34), (-0.02, 0.36)], stone, "torenband", f)
    _corbels(f, 0.0, TOWER_W, T - 0.95, brick, stone)
    kit.prism(f, "torendak", [(-0.4, 0.0), (TOWER_W + 0.4, 0.0), (TOWER_W / 2, 3.6)], TOWER_W, builders.material({"color": [0.045, 0.05, 0.055], "rough": 0.5, "noise": 0.5, "bevel": 0.0}), ((0.0, T, -TOWER_W), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    # the clock: a pale face lit from behind, gilt hands
    cy, q = 27.4, 1.75
    disc = lambda name, prof, m, z: _laid(f, name, prof, m, (TOWER_W / 2, cy, z))
    disc("wijzerplaat", [(0.0, 0.0), (q, 0.0)], builders.emissive("beursklok", (1.0, 0.86, 0.62), p.get("clock_glow", 1.5)), 0.06)
    disc("klokrand", [(q, 0.0), (q + 0.05, 0.12), (q + 0.2, 0.16), (q + 0.3, 0.1), (q + 0.34, -0.06)], stone, 0.0)
    marks = Acc()
    ink = builders.material({"color": [0.015, 0.013, 0.01], "rough": 0.5, "bevel": 0.0})
    for k in range(12):
        a = 2 * math.pi * k / 12
        long1 = 0.42 if k % 3 == 0 else 0.28
        marks.rod(((q - 0.1) * math.sin(a) + TOWER_W / 2, cy + (q - 0.1) * math.cos(a), 0.09), ((q - 0.1 - long1) * math.sin(a) + TOWER_W / 2, cy + (q - 0.1 - long1) * math.cos(a), 0.09), 0.045, 0.045, 4)
    hh, mm = p.get("clock", [0, 47])
    for a, ln, wd in ((2 * math.pi * (hh + mm / 60) / 12, 0.85, 0.07), (2 * math.pi * mm / 60, 1.42, 0.05)):
        marks.rod((TOWER_W / 2 - 0.2 * math.sin(a), cy - 0.2 * math.cos(a), 0.12), (TOWER_W / 2 + ln * math.sin(a), cy + ln * math.cos(a), 0.12), wd, wd * 0.5, 6)
    marks.build("wijzers", ink, f)
    # the gate: a round arch of stone and brick by turns, its iron leaves thrown back, the vault behind it
    spring, cu = gh - gw / 2, TOWER_W / 2
    for s in (-1, 1):
        arc = [(cu + s * gw / 2 * math.cos(math.pi / 2 * j / 14), spring + gw / 2 * math.sin(math.pi / 2 * j / 14)) for j in range(15)]
        kit.prism(f, "zwikkel", [(cu + s * gw / 2, gh + 0.001)] + (arc if s > 0 else arc)[::1], 1.6, brick, ((0, 0, -1.6), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    for j in range(17):
        a0, a1 = math.pi * j / 17 + 0.004, math.pi * (j + 1) / 17 - 0.004
        r0, r1 = gw / 2, gw / 2 + (0.72 if j % 2 == 0 else 0.6)
        kit.bevel(kit.prism(f, "boogsteen", [(cu + r0 * math.cos(a0), spring + r0 * math.sin(a0)), (cu + r1 * math.cos(a0), spring + r1 * math.sin(a0)), (cu + r1 * math.cos(a1), spring + r1 * math.sin(a1)), (cu + r0 * math.cos(a1), spring + r0 * math.sin(a1))],
                            0.5 if j % 2 == 0 else 0.46, stone if j % 2 == 0 else brick, ((0, 0, -0.4), (1, 0, 0), (0, 1, 0), (0, 0, 1))), 0.012, 2)
    for s in (-1, 1):
        for k in range(8):
            v = spring * k / 8
            kit.soft(f, "neut", (cu + s * (gw / 2 + (0.36 if k % 2 else 0.28)), v + spring / 16, -0.16), (0.72 if k % 2 else 0.56, spring / 8 - 0.01, 0.52), stone, 0.02, 3)
        kit.soft(f, "dagkant", (cu + s * (gw / 2 + 0.16), spring / 2, -0.8), (0.3, spring, 1.6), brick, 0.004, 1)
        kit.soft(f, "gangwand", (cu + s * (gw / 2 + 0.75), 2.6, -5.2), (0.3, 5.2, 7.2), brick, 0.004, 1)      # (the passage in: brick, unlit, a glow of candles at its end)
        leaf = _at(f, cu + s * (gw / 2 - 0.02), 0.0, 0.02)     # (each leaf folded back against the jamb, into the street)
        leaf.rotation_euler[2] = math.radians(-s * 104 if s > 0 else 104)
        bars = Acc()
        wide = gw / 2 - 0.06
        for k in range(12):
            x = -s * wide * (k + 0.5) / 12
            bars.rod((x, 0.12, 0.0), (x, 3.3 + 0.5 * k / 12, 0.0), 0.014, 0.014, 8)
        for y in (0.14, 1.1, 1.24, 3.2):
            bars.rod((0.0, y, 0.0), (-s * wide, y, 0.0), 0.022, 0.022, 8)
        bars.build("hekvleugel", iron, leaf)
    kit.soft(f, "ganggewelf", (cu, 5.1, -5.2), (gw + 1.8, 0.3, 7.2), brick, 0.004, 1)
    kit.soft(f, "gangeind", (cu, 2.6, -8.9), (gw + 1.8, 5.2, 0.2), brick, 0.004, 1)
    ob = street.area_light(f, (cu - 1.0, 0.5, -8.0), 1.6, 0.3, p.get("within", 70.0), (1.0, 0.55, 0.22), "kaarsgloed")
    ob.rotation_euler = (math.radians(150), 0, 0)
    lamp = _at(f, cu, gh + 1.35, 0.0)                         # a wrought lantern over it
    manor.tube([(0, 0.4, 0.05), (0, 0.62, 0.35), (0, 0.5, 0.75), (0, 0.24, 0.8)], 0.022, iron, 8, "lantaarnarm").parent = lamp
    kit.lathe(lamp, "lantaarn", [(0.03, 0.24), (0.2, 0.14), (0.22, 0.08), (0.2, 0.06)], iron, (0, 0, 0.8), 8, smooth=False)
    kit.lathe(lamp, "lantaarnglas", [(0.0, -0.3), (0.1, -0.29), (0.17, 0.05)], builders.emissive("beurslantaarn", (1.0, 0.7, 0.38), 6.0), (0, 0, 0.8), 8, smooth=False)
    if p.get("sign"):                                         # the army's word for it, on ply wired across the arch
        ply = builders.material({"ph": "wood_planks_grey", "tint": [0.5, 0.43, 0.34], "scale": 1.0, "wet": 0.7, "bevel": 0.002})
        kit.soft(f, "bordhout", (cu, 4.15, 0.16), (3.3, 0.74, 0.02), ply, 0.004, 2)
        street.text(f, p["sign"], (cu, 4.15, 0.18), 0.42, builders.material({"color": [0.55, 0.52, 0.46], "rough": 0.7, "noise": 0.6, "grime": 0.7, "bevel": 0.0}), "DejaVuSansCondensed-Bold.ttf", 0.001)


def _laid(root, name, prof, m, where):
    """Something turned on a lathe, laid flat on a wall, its axis out of the wall."""
    ob = kit.lathe(root, name, prof, m, (0, 0, 0), 64, caps=False)
    ob.rotation_euler[0] = math.radians(90)
    ob.location = builders.g2b(where)
    return ob


# ── The cold truck ───────────────────────────────────────────────────────────────
def wiel(root, x, z, s):
    """A trailer's wheel: a wide black tyre with its ribs, a steel rim, the hub and its ring of nuts."""
    tyre = builders.material({"color": [0.013, 0.013, 0.013], "rough": 0.55, "bevel": 0.002})
    steel = builders.material({"color": [0.3, 0.3, 0.29], "rough": 0.45, "metal": 0.8, "noise": 0.6, "grime": 0.9, "rust": 0.4, "silt": 0.0, "bevel": 0.0})
    e = _at(root, x, 0.5, z)
    e.rotation_euler[0] = math.radians(-90 if s < 0 else 90)        # (its axle along z, its face outward)
    ribs = [(0.29, -0.19), (0.44, -0.2), (0.485, -0.175)]
    for k in range(5):
        a = -0.165 + 0.068 * k
        ribs += [(0.5, a), (0.5, a + 0.05), (0.488, a + 0.053), (0.488, a + 0.065)]
    kit.lathe(e, "band", ribs + [(0.485, 0.175), (0.44, 0.2), (0.33, 0.195), (0.29, 0.17)], tyre, (0, 0, 0), 64, caps=False)
    kit.lathe(e, "velg", [(0.0, 0.03), (0.13, 0.03), (0.15, 0.05), (0.2, 0.06), (0.24, 0.02), (0.27, 0.1), (0.285, 0.17), (0.3, 0.178), (0.3, 0.16)], steel, (0, 0, 0), 48, caps=False)
    kit.lathe(e, "naaf", [(0.095, 0.03), (0.095, 0.14), (0.07, 0.165), (0.0, 0.17)], steel, (0, 0, 0), 32)
    for k in range(10):
        a = 2 * math.pi * k / 10
        kit.lathe(e, "moer", [(0.016, 0.0), (0.016, 0.03), (0.0, 0.034)], steel, (0.17 * math.cos(a), 0.052, 0.17 * math.sin(a)), 6)


def koelwagen(root, p, w, h, d):
    """A refrigerated trailer standing on its legs, w long, its doors at the +x end folded right back: panels of white glass fibre
    in aluminium rails, a ribbed floor awash, racks welded in on both sides and on every one of them somebody in plastic; the fan
    at the far end under a cold tube that still burns. "power": that tube; "count": how many of them; "fallen": one slid half out."""
    r = random.Random(p.get("seed", 3))
    panel = builders.material({"color": [0.5, 0.51, 0.5], "rough": 0.32, "noise": 0.4, "grime": 1.2, "streaks": 0.7, "silt": 0.9, "rust": 0.06, "bevel": 0.004})
    inner = builders.material({"color": [0.55, 0.57, 0.57], "rough": 0.3, "noise": 0.5, "grime": 0.8, "silt": 0.5, "bevel": 0.002})
    alu = builders.material({"color": [0.5, 0.51, 0.53], "color2": [0.3, 0.31, 0.32], "rough": 0.34, "metal": 0.95, "noise": 0.7, "grime": 0.7, "bevel": 0.003})
    dark = builders.material({"color": [0.02, 0.02, 0.022], "rough": 0.6, "grime": 0.9, "silt": 0.8, "bevel": 0.004})
    seal = builders.material({"color": [0.012, 0.012, 0.013], "rough": 0.5, "bevel": 0.002})
    y0, x0, x1, half, t = 1.12, -w / 2, w / 2, d / 2, 0.075
    kit.soft(root, "vloer", (0, y0 - 0.05, 0), (w, 0.1, d - 0.02), alu, 0.01, 2)
    for s in (-1, 1):
        kit.soft(root, "zijwand", (0, (y0 + h) / 2, s * (half - t / 2)), (w, h - y0, t), panel, 0.012, 2)
        kit.soft(root, "binnenwand", (0.02, (y0 + h) / 2, s * (half - t - 0.004)), (w - 0.1, h - y0 - 0.1, 0.006), inner, 0.002, 2)
        for yy, tall in ((y0 + 0.05, 0.16), (h - 0.05, 0.12)):
            kit.soft(root, "rail", (0, yy, s * (half + 0.006)), (w + 0.02, tall, 0.03), alu, 0.006, 2)
        rivets = Acc()
        for i in range(int(w / 0.12)):
            for yy in (y0 + 0.05, h - 0.05):
                x = x0 + 0.06 + i * 0.12
                rivets.rod((x, yy, s * (half + 0.018)), (x, yy, s * (half + 0.026)), 0.008, 0.005, 6)
        for i in range(1, int(w / 1.22) + 1):                 # the joints between its panels
            x = x0 + i * 1.22
            if x < x1 - 0.2:
                rivets.box((x - 0.022, y0 + 0.13, s * half - 0.002), (x + 0.022, h - 0.11, s * half + 0.007) if s > 0 else (x + 0.022, h - 0.11, s * half + 0.002))
        rivets.build("klinknagels", alu, root)
    kit.soft(root, "dak", (0, h - 0.03, 0), (w, 0.06, d), panel, 0.012, 2)
    kit.soft(root, "plafond", (0, h - 0.075, 0), (w - 0.1, 0.01, d - 0.16), inner, 0.002, 2)
    kit.soft(root, "kopwand", (x0 + 0.04, (y0 + h) / 2, 0), (0.08, h - y0, d - 0.1), inner, 0.006, 2)
    rib = Acc()                                               # the floor's ribs, running to the doors
    for i in range(int((d - 0.2) / 0.05)):
        z = -half + 0.1 + i * 0.05
        rib.box((x0 + 0.1, y0, z), (x1 - 0.03, y0 + 0.022, z + 0.018))
    rib.build("vloerribben", alu, root, smooth=False)
    # the doorway: a frame, its gasket, four bars and their handles on the leaves
    for z in (-half + 0.03, half - 0.03):
        kit.soft(root, "deurstijl", (x1 - 0.03, (y0 + h) / 2, z), (0.09, h - y0 + 0.04, 0.07), alu, 0.008, 2)
    kit.soft(root, "bovendorpel", (x1 - 0.03, h - 0.04, 0), (0.09, 0.1, d), alu, 0.008, 2)
    kit.soft(root, "onderdorpel", (x1 - 0.01, y0 - 0.08, 0), (0.1, 0.18, d), alu, 0.008, 2)
    lamps = builders.emissive("koelwagen_achter", (1.0, 0.04, 0.02), 2.5)
    for z in (-half + 0.28, half - 0.28):
        kit.soft(root, "achterlicht", (x1 + 0.045, y0 - 0.08, z), (0.02, 0.09, 0.3), lamps, 0.01, 2)
    for s, turn in ((-1, 172), (1, 150)):
        leaf = _at(root, x1 + 0.02, 0.0, s * (half - 0.02))
        leaf.rotation_euler[2] = math.radians(s * turn)       # (0: shut)
        wide = half - 0.03
        kit.soft(leaf, "deur", (0.02, (y0 + h) / 2, -s * wide / 2), (0.07, h - y0 - 0.06, wide), panel, 0.012, 2)
        kit.soft(leaf, "deurbinnen", (-0.02, (y0 + h) / 2, -s * wide / 2), (0.02, h - y0 - 0.16, wide - 0.1), inner, 0.006, 2)
        for a, b in ((-0.018, 0.03), (-0.018, wide - 0.03)):
            kit.soft(leaf, "rubber", (a, (y0 + h) / 2, -s * b), (0.04, h - y0 - 0.08, 0.035), seal, 0.012, 2)
        bars = Acc()
        for z in (0.34, 0.82):
            bars.rod((0.085, y0 + 0.02, -s * z), (0.085, h - 0.06, -s * z), 0.015, 0.015, 10)
            for yy in (y0 + 0.12, y0 + 0.9, h - 0.3):
                bars.box((0.05, yy, -s * z - 0.045), (0.105, yy + 0.05, -s * z + 0.045))
            bars.rod((0.1, y0 + 0.86, -s * z), (0.11, y0 + 0.8, -s * z + 0.32), 0.012, 0.01, 8)
        bars.build("sluitstang", alu, leaf)
    # underneath: two beams, the axles, legs, a side guard, flaps
    under = Acc()
    for z in (-0.45, 0.45):
        under.box((x0 + 0.2, y0 - 0.34, z - 0.06), (x1 - 0.1, y0 - 0.1, z + 0.06))
    for i in range(int(w / 0.9)):
        x = x0 + 0.5 + i * 0.9
        under.box((x, y0 - 0.2, -half + 0.05), (x + 0.07, y0 - 0.1, half - 0.05))
    for s in (-1, 1):
        under.rod((x0 + 1.5, 0.05, s * 0.8), (x0 + 1.5, y0 - 0.1, s * 0.8), 0.055, 0.075, 10)
        under.box((x0 + 1.34, 0.0, s * 0.8 - 0.16), (x0 + 1.66, 0.05, s * 0.8 + 0.16))
        for yy in (0.5, 0.78):
            under.box((x0 + 2.1, yy, s * (half - 0.05) - 0.015), (x1 - 3.4, yy + 0.09, s * (half - 0.05) + 0.015))
        kit.soft(root, "spatlap", (x1 - 0.42, 0.52, s * (half - 0.28)), (0.02, 0.66, 0.42), seal, 0.004, 2)
    under.rod((x0 + 1.5, 0.75, -0.8), (x0 + 1.5, 0.75, 0.8), 0.03, 0.03, 8)
    under.build("onderstel", dark, root, smooth=False)
    for x in (x1 - 1.1, x1 - 2.35):
        kit.soft(root, "as", (x, 0.5, 0), (0.13, 0.13, d - 0.5), dark, 0.02, 3)
        for s in (-1, 1):
            wiel(root, x, s * (half - 0.2), s)
    # the racks, and who's on them
    frame = Acc()
    levels = [y0 + 0.1, y0 + 0.86, y0 + 1.62]
    cols = max(1, int((w - 0.9) / 2.1))
    for s in (-1, 1):
        for i in range(cols + 1):
            x = x1 - 0.22 - i * 2.1
            for z in (half - 0.13, 0.42):
                frame.box((x - 0.02, y0, s * z - 0.02), (x + 0.02, h - 0.24, s * z + 0.02))
            for yy in levels[1:]:
                frame.box((x - 0.018, yy - 0.05, min(s * 0.42, s * (half - 0.13))), (x + 0.018, yy - 0.01, max(s * 0.42, s * (half - 0.13))))
        for yy in levels[1:]:
            for z in (half - 0.13, 0.42):
                frame.box((x1 - 0.22 - cols * 2.1, yy - 0.05, s * z - 0.02), (x1 - 0.22, yy, s * z + 0.02))
    frame.build("rek", alu, root, smooth=False)
    left = p.get("count", 99)
    for i in range(cols):
        for s in (-1, 1):
            for k, yy in enumerate(levels):
                if left <= 0:
                    break
                if (i, s, k) == tuple(p.get("fallen", (0, 1, 1))):
                    continue
                left -= 1
                hero_props.place(root, "corpse_bag", at=(x1 - 1.27 - i * 2.1 + r.uniform(-0.05, 0.05), yy, s * 0.8), yaw=r.choice((0, 180)) + r.uniform(-3, 3), roll=0.0, scale=r.uniform(0.92, 1.02))
    # the unit: a grille and its fan behind it, ice on it once; the tube
    kit.soft(root, "verdamper", (x0 + 0.42, h - 0.34, 0), (0.62, 0.46, 1.5), inner, 0.03, 3)
    grille = Acc()
    for q in (0.08, 0.14, 0.2):
        for i in range(28):
            a, b = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
            for z in (-0.38, 0.38):
                grille.rod((x0 + 0.745, h - 0.34 + q * math.sin(a), z + q * math.cos(a)), (x0 + 0.745, h - 0.34 + q * math.sin(b), z + q * math.cos(b)), 0.005, 0.005, 5)
    grille.build("ventilatorrooster", alu, root)
    kit.soft(root, "buis", (0.4, h - 0.115, 0), (min(3.6, w * 0.4), 0.035, 0.05), builders.emissive("koelbuis", (0.8, 0.95, 1.0), p.get("tube", 14.0)), 0.012, 3)
    for x in (0.4 - w * 0.17, 0.4, 0.4 + w * 0.2, x1 - 0.7):
        ob = street.area_light(root, (x, h - 0.2, 0), 0.6, 0.1, p.get("power", 60.0), (0.78, 0.93, 1.0), "koellicht")
        ob.data.type, ob.data.shadow_soft_size = "POINT", 0.12
    kit.soft(root, "koelunit", (x0 - 0.3, h - 0.85, 0), (0.58, 1.5, d * 0.78), panel, 0.05, 4)
    kit.soft(root, "statuslamp", (x0 - 0.3, h - 0.4, d * 0.39 + 0.004), (0.12, 0.05, 0.012), builders.emissive("koelstatus", (0.1, 1.0, 0.3), 12.0), 0.006, 2)
    for text, x, size in (("KOEL · VERS", -w * 0.12, 0.5),):   # (what it carried last week)
        street.text(root, p.get("name", text), (x, (y0 + h) / 2 + 0.2, half + 0.004), size, builders.material({"color": [0.03, 0.09, 0.2], "rough": 0.4, "grime": 0.8, "bevel": 0.0}), "DejaVuSans-Bold.ttf", 0.001)


kit.PROPS.update({"beurspand": beurspand, "koelwagen": koelwagen})
