# damned_waters/tools/blender/canalboat.py
# Purpose: a glass-roofed Amsterdam canal boat, the kind that takes visitors round, as the flood left it: up on
# the street, its painted hull showing its whole belly with the green weed and the mussels that grow below the
# waterline, its cabin still lit, a lamp on every table.
#   {"type": "glass_boat", "pos": .., "yaw": .., "roll": .., "size": [16, 2.6, 3.9], "name": "JACOBA"}      ("burning": true: a wreck alight from end to end, burnt down to its ribs; its flames are filmed: tools/art/brand.py, vuur.py)
#   {"type": "mooring", "pos": .., "to": [x, y, z], "sag": .., "round": .., "post": [dx, dz]}   a rope from a post
# Local x runs along it (the bow at +x), y is up from the flat of its bottom.
#
# ELI5: a greenhouse on a barge. The barge is one skin stretched over ribs; the greenhouse is posts and panes.
import math
import random

import builders
import combino
import kit
import manor
import street

L, B = 16.0, 1.95                       # its length, half its beam
ROWS = [(0.0, 0.0), (0.62, 0.0), (0.86, 0.045), (0.965, 0.2), (0.992, 0.42), (1.0, 0.62), (1.004, 0.7), (1.012, 0.86), (1.02, 1.0), (1.03, 1.0)]   # (share of the beam, share of the way up)
AFT, FORE, BAY = -6.5, 4.75, 1.125      # the cabin, and a window's width
SHOULDER, STERN = 3.6, 5.0              # where the bow starts to round, where the stern starts to draw in


def beam(x):
    """Half its width at x: round in the bow, a little drawn in at the stern."""
    if x > SHOULDER:
        return B * max(0.0, 1 - ((x - SHOULDER) / (L / 2 - SHOULDER)) ** 2.3) ** (1 / 1.9)
    return B - 0.42 * max(0.0, (-x - STERN) / 3.0) ** 1.8


def sheer(x):
    """How high its side stands: rising toward the bow."""
    return 1.18 + 0.3 * max(0.0, (x + 1) / 9) ** 2


def skin(j, x, s, out=0.0):
    """A point of the hull: row j at x, side s, `out` metres off it. The bow rakes forward as it climbs."""
    k, t = ROWS[j]
    y = t * sheer(x)
    back = 0.95 * (1 - t) ** 1.5 * max(0.0, (x - SHOULDER) / (L / 2 - SHOULDER)) ** 1.6
    return (x - back, y, s * (beam(x) * k + out))


def stations(a=None, b=None, n=90):
    a, b = -L / 2 if a is None else a, L / 2 if b is None else b
    return [a + (b - a) * (i / n) for i in range(n)] + [b - 0.0005]


def rows(root, name, j0, j1, m, xs, sharp=60, sides=(-1, 1), stern=True):
    for s in sides:
        vs = [skin(j, x, s) for x in xs for j in range(j0, j1 + 1)]
        c = j1 - j0 + 1
        fs = [((i + 1) * c + j, i * c + j, i * c + j + 1, (i + 1) * c + j + 1)[::s] for i in range(len(xs) - 1) for j in range(c - 1)]
        manor.fab(name, vs, fs, m, root, sharp)
    if not stern:
        return
    x = xs[0]                                  # the flat of the stern
    ring = [skin(j, x, 1) for j in range(j0, j1 + 1)] + [skin(j, x, -1) for j in range(j1, j0 - 1, -1)]
    manor.fab(name, ring, [tuple(range(len(ring)))], m, root)


def mussels(root, r, count):
    """What grows on a boat's belly: zebra mussels in clumps along the waterline, thick at the turn of the bilge."""
    acc = street.Acc()
    clumps = [(r.uniform(-7.6, 6.4), r.uniform(0.18, 0.62)) for _ in range(46)]
    for _ in range(count):
        cx, cy = r.choice(clumps)
        x, y, s = cx + r.gauss(0, 0.13), min(0.72, cy + r.gauss(0, 0.05)), r.choice((-1, 1))
        if not -7.9 < x < 7.0 or y < 0.1:
            continue
        j = next(j for j in range(1, len(ROWS)) if ROWS[j][1] * sheer(x) >= y)
        a, b = skin(j - 1, x, s), skin(j, x, s)
        t = (y - a[1]) / max(1e-6, b[1] - a[1])
        q = [a[i] + (b[i] - a[i]) * t for i in range(3)]
        n, d = r.uniform(0.012, 0.024), r.uniform(0, math.pi)
        e = (math.cos(d) * n, math.sin(d) * n)
        acc.rod((q[0] - e[0], q[1] - e[1], q[2]), (q[0], q[1], q[2] + s * n * 0.6), n * 0.15, n * 0.55, 5)
        acc.rod((q[0], q[1], q[2] + s * n * 0.6), (q[0] + e[0], q[1] + e[1], q[2]), n * 0.55, n * 0.2, 5)
    acc.build("mussels", builders.material({"color": [0.05, 0.036, 0.02], "rough": 0.35, "noise": 0.6, "bevel": 0.0}), root)


def bench(root, x, z0, z1, way, leather, wood):
    """A bench across half the cabin, its back to `way` (-1 aft, 1 fore)."""
    z, w = (z0 + z1) / 2, abs(z1 - z0)
    kit.soft(root, "seat", (x - way * 0.2, 0.74, z), (0.44, 0.1, w), leather, 0.03, 3)
    kit.soft(root, "seat_box", (x - way * 0.18, 0.53, z), (0.38, 0.34, w - 0.02), wood, 0.006, 1)
    for q in range(5):                       # buttoned in upright rolls, as they are
        kit.soft(root, "back", (x + way * 0.03, 0.97, z0 + (z1 - z0) * (q + 0.5) / 5), (0.1, 0.4, w / 5 - 0.004), leather, 0.042, 4)
    kit.soft(root, "back_rail", (x + way * 0.03, 1.185, z), (0.055, 0.035, w), wood, 0.012, 2)


def table(root, x, z, wood, brass, glow, r):
    kit.soft(root, "table", (x, 1.02, z), (0.46, 0.028, 0.92), wood, 0.012, 2)
    kit.lathe(root, "table_leg", [(0.1, 0.36), (0.1, 0.375), (0.025, 0.4), (0.025, 1.0)], brass, (x, 0, z), 16)
    y, zz = 1.034, z + r.uniform(-0.05, 0.05)
    kit.lathe(root, "lamp_foot", [(0.0, 0.0), (0.05, 0.0), (0.05, 0.008), (0.008, 0.02), (0.008, 0.27), (0.0, 0.27)], brass, (x, y, zz), 20)
    kit.lathe(root, "lamp_shade", [(0.095, 0.2), (0.092, 0.202), (0.058, 0.335)], glow, (x, y, zz), 24).visible_shadow = False
    for _ in range(r.choice((0, 1, 2))):      # glasses, one gone over
        gx, gz = x + r.uniform(-0.16, 0.16), z + r.choice((-1, 1)) * r.uniform(0.2, 0.38)
        kit.lathe(root, "glass", [(0.028, 0.0), (0.036, 0.1), (0.034, 0.1), (0.026, 0.006), (0.0, 0.006)], combino._glass("tumbler", (0.8, 0.82, 0.82), 0.1), (gx, y, gz), 18)


def glass_boat(root, p, w, h, d):
    r = random.Random(p.get("seed", 4))
    xs = stations()
    door = p.get("doorway")                                 # [from, to, side]: a way in through its flank, cut down to the sole
    if door:
        xs = sorted({x for x in xs if min(abs(x - door[0]), abs(x - door[1])) > 0.03} | {door[0], door[1]})
    runs = lambda s: [xs] if not door or s != door[2] else [[x for x in xs if x <= door[0]], [x for x in xs if x >= door[1]]]
    aisle = p.get("aisle", 0.3)
    mat = builders.material
    navy = mat({"color": p.get("color", [0.012, 0.032, 0.05]), "rough": 0.22, "noise": 0.35, "grime": 0.9, "streaks": 0.8, "rust": 0.28, "silt": 0.0, "bevel": 0.0})
    line = mat({"color": [0.5, 0.47, 0.4], "rough": 0.35, "noise": 0.3, "grime": 1.0, "streaks": 0.6, "rust": 0.2, "silt": 0.0, "bevel": 0.0})
    weed = mat({"color": [0.05, 0.058, 0.026], "color2": [0.022, 0.03, 0.014], "rough": 0.5, "noise": 1.0, "grime": 1.2, "rust": 0.45, "silt": 0.0, "bevel": 0.0})
    white = mat({"color": [0.5, 0.49, 0.45], "rough": 0.3, "noise": 0.25, "grime": 1.0, "streaks": 0.9, "silt": 0.0, "bevel": 0.004})
    deck = mat({"color": [0.085, 0.09, 0.09], "rough": 0.7, "noise": 0.5, "grime": 0.8, "silt": 0.4, "bevel": 0.0})
    alu = mat({"color": [0.42, 0.43, 0.43], "rough": 0.32, "metal": 1.0, "noise": 0.25, "grime": 0.7, "bevel": 0.003})
    rubber = mat({"color": [0.012, 0.012, 0.012], "rough": 0.55, "noise": 0.4, "grime": 0.6, "bevel": 0.0})
    wood = mat({"manor": "wood", "ph": "dark_wood", "tint": [0.75, 0.55, 0.4], "gloss": 0.6, "scale": 1.0, "bevel": 0.002})
    leather = mat({"color": [0.2, 0.022, 0.018], "rough": 0.42, "noise": 0.35, "bevel": 0.0})
    brass = mat({"color": [0.42, 0.28, 0.1], "rough": 0.3, "metal": 1.0, "noise": 0.25, "bevel": 0.0})
    glow = mat({"manor": "shade", "color": [1.0, 0.58, 0.24], "strength": p.get("lamps", 16.0)})
    pane = combino._glass("boat_glass", (0.72, 0.78, 0.77), 0.5)
    burnt = p.get("burning")
    if burnt:                                              # what paint, wood and rubber leave; the frame's metal scaled and dull
        soot = mat({"color": [0.007, 0.0065, 0.006], "color2": [0.032, 0.03, 0.028], "rough": 0.88, "noise": 1.3, "grime": 0.4, "silt": 0.0, "bevel": 0.0})
        navy = mat({"color": [0.012, 0.0115, 0.011], "color2": [0.045, 0.03, 0.022], "rough": 0.7, "noise": 1.2, "grime": 1.0, "streaks": 1.0, "rust": 0.55, "silt": 0.0, "bevel": 0.0})
        line, white, deck, rubber, wood, leather, brass = navy, soot, soot, soot, soot, soot, soot
        alu = mat({"color": [0.012, 0.0105, 0.0095], "color2": [0.03, 0.02, 0.014], "rough": 0.75, "metal": 0.4, "noise": 1.0, "rust": 0.4, "bevel": 0.0})

    # ── the hull ──
    rows(root, "belly", 0, 5, weed, xs)
    rows(root, "boot_top", 5, 6, line, xs)
    if door:
        rows(root, "topside", 6, 9, navy, xs, sides=(-door[2],))
        rows(root, "topside", 6, 9, navy, runs(door[2])[0], sides=(door[2],), stern=False)
        rows(root, "topside", 6, 9, navy, runs(door[2])[1], sides=(door[2],), stern=False)
    else:
        rows(root, "topside", 6, 9, navy, xs)
    mussels(root, r, 2600)
    for s in (-1, 1):
        for j, out, q in ((8, 0.018, 0.036), (7, 0.012, 0.022)):       # the rubbing strakes
            for run in runs(s):
                manor.tube([skin(j, x, s, out) for x in run], q, rubber, 10, "strake").parent = root
        for run in runs(s):
            manor.tube([(a, b + 0.012, c) for a, b, c in (skin(8, x, s, -0.02) for x in run)], 0.022, alu, 8, "gunwale").parent = root
    side = [(x, sheer(x) - 0.012, beam(x)) for x in xs]
    n = len(side)
    vs = [(x, y, z) for x, y, z in side] + [(x, y, -z) for x, y, z in side]
    inner = lambda x: AFT - 0.02 < x < FORE + 0.02
    manor.fab("deck", vs, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1) if not inner((xs[i] + xs[i + 1]) / 2)], deck, root, 60)
    cab = lambda x: beam(x) - 0.27
    for s in (-1, 1):
        for run in runs(s):
            rim = [x for x in run if AFT - 0.1 < x < FORE + 0.1]
            vs = [q for x in rim for q in ((x, sheer(x) - 0.012, s * beam(x)), (x, sheer(x) - 0.012, s * cab(x)))]
            manor.fab("side_deck", vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::s] for i in range(len(rim) - 1)], deck, root, 60)

    # ── the cabin: a white coaming, posts, panes leaning in, and a roof that is glass at its shoulders ──
    y0, y1 = lambda x: sheer(x) + 0.13, p.get("eave", 2.02)
    count = round((FORE - AFT) / BAY)
    posts = [AFT + (FORE - AFT) * i / count for i in range(count + 1)]
    lean = 0.13
    way = lambda i, s: door and s == door[2] and door[0] < (posts[i] + posts[i + 1]) / 2 < door[1]       # (the bay he comes in by)
    foot = lambda x, s: (x, y0(x), s * cab(x))
    eave = lambda x, s: (x, y1, s * (cab(x) - lean))
    arch = [(0.0, 0.0), (0.045, 0.1), (0.13, 0.185), (0.25, 0.24), (0.4, 0.27), (0.62, 0.28)]     # (in from the eave, up from it)
    gone, open_side = set(p.get("broken", ())), p.get("broken_side", 1)        # bays with their glass out, and on which side (+z: 1)
    for s in (-1, 1):
        for i, x in enumerate(posts):
            a, b = foot(x, s), eave(x, s)
            if burnt:                                      # the posts still stand, bowed by the heat; some hold nothing any more
                bow, high = r.uniform(-0.05, 0.16), 1.0 if r.random() < 0.72 else r.uniform(0.35, 0.8)
                manor.tube([tuple(a[m] + (b[m] - a[m]) * q + (0, 0, s * bow * math.sin(q * 3))[m] + (r.uniform(-0.02, 0.02), 0, 0)[m] for m in range(3)) for q in (k / 6 * high for k in range(7))], 0.026, alu, 8, "post").parent = root
                continue
            manor.tube([a, b] + [(x, y1 + v, s * (cab(x) - lean - u)) for u, v in arch[1:]], 0.026, alu, 8, "post").parent = root
        coam = [q for x in posts for q in ((x, sheer(x) - 0.02, s * (cab(x) + 0.015)), (x, y0(x), s * (cab(x) + 0.015)), (x, y0(x), s * (cab(x) - 0.05)))]
        manor.fab("coaming", coam, [((i + 1) * 3 + j, i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1)[::s] for i in range(count) if not way(i, s) for j in range(2)], white, root, 40)
        for f in (foot, eave):
            if burnt and f is eave:                        # the eave's rail, sagging between them, parted once
                gap = r.randrange(3, 7)
                for lo, hi in ((0, gap), (gap + 1, count)):
                    run = [posts[lo] + (posts[hi] - posts[lo]) * k / 24 for k in range(25)]
                    manor.tube([(x, eave(x, s)[1] - 0.16 * abs(math.sin((x - AFT) / BAY * 1.57)) - 0.5 * max(0.0, 1 - abs(x - posts[gap]) / 1.6) ** 2, eave(x, s)[2]) for x in run], 0.024, alu, 8, "rail").parent = root
                continue
            for run in ([posts] if f is eave or not door or s != door[2] else [[x for x in posts if x <= door[0] + 0.05], [x for x in posts if x >= door[1] - 0.05]]):
                manor.tube([f(x, s) for x in run], 0.024, alu, 8, "rail").parent = root
        for i in range(count):
            a, b = posts[i] + 0.02, posts[i + 1] - 0.02
            if burnt:
                continue
            if way(i, s):
                for x in (posts[i], posts[i + 1]):              # its jambs, down to the sole; a brass sill
                    manor.tube([(x, p.get("sole", 0.34), s * (cab(x) + 0.0)), foot(x, s)], 0.026, alu, 8, "post").parent = root
                    kit.soft(root, "cheek", (x, (p.get("sole", 0.34) + sheer(x)) / 2, s * (cab(x) + beam(x)) / 2), (0.04, sheer(x) - p.get("sole", 0.34), beam(x) - cab(x) + 0.04), white, 0.006, 2)
                kit.soft(root, "drempel", ((a + b) / 2, p.get("sole", 0.34) + 0.008, s * (cab(a) + beam(a)) / 2), (b - a, 0.03, beam(a) - cab(a) + 0.06), alu, 0.006, 2)
                continue
            if s == open_side and i in gone:      # what's left of it, in its frame
                for _ in range(9):
                    t, up = r.random(), r.random() < 0.35
                    e = eave if up else foot
                    x = a + (b - a) * t
                    q, o = e(x, s), (foot if up else eave)(x + r.uniform(-0.12, 0.12), s)
                    k = r.uniform(0.12, 0.42)
                    tip = tuple(q[m] + (o[m] - q[m]) * k for m in range(3))
                    ww = r.uniform(0.05, 0.13)
                    manor.fab("shard", [e(x - ww, s), e(x + ww, s), tip], [(0, 1, 2)], pane, root)
                continue
            manor.fab("window", [foot(a, s), foot(b, s), eave(b, s), eave(a, s)], [(0, 1, 2, 3)[::s]], pane, root)
        for i in range(count):
            a, b = posts[i] + 0.02, posts[i + 1] - 0.02
            if burnt:
                continue
            vs = [(x, y1 + v, s * (cab(x) - lean - u)) for x in (a, b) for u, v in arch]
            c = len(arch)
            manor.fab("roof_pane", vs, [(j, c + j, c + j + 1, j + 1)[::s] for j in range(c - 1)], pane, root, 180)
    half = B - 0.27 - lean - arch[-1][0] + 0.03
    if burnt:
        for x in posts[::1]:                               # the roof is gone; what carried it hangs across, or in
            if r.random() < 0.3:
                continue
            drop = r.uniform(0.02, 0.5)
            c = cab(x) - lean
            manor.tube([(x + r.uniform(-0.05, 0.05), y1 + 0.24 - drop * (1 - (q / 5 * 2 - 1) ** 2) - 0.2 * (q / 5 * 2 - 1) ** 4, c * (q / 5 * 2 - 1)) for q in range(6)], 0.024, alu, 8, "spant").parent = root
        for x, up, tip, z in ((AFT + 1.5, 1.42, 17, 0.1), (FORE - 2.0, 1.2, -24, -0.2)):      # two sheets of it, fallen in
            sheet = kit.soft(root, "dakplaat", (0, 0, 0), (2.3, 0.03, half * 1.7), soot, 0.01, 2)
            sheet.location, sheet.rotation_euler = builders.g2b((x, up, z)), (math.radians(r.uniform(-8, 8)), math.radians(tip), 0)
    else:
        kit.soft(root, "roof", ((AFT + FORE) / 2, y1 + 0.3, 0), (FORE - AFT + 0.24, 0.06, half * 2), white, 0.028, 4)
        kit.soft(root, "roof_hatch", (-1.4, y1 + 0.35, 0), (1.5, 0.05, half * 1.3), white, 0.022, 3)
    for z in (-half + 0.06, half - 0.06) if not burnt else ():
        manor.tube([(AFT + 0.1, y1 + 0.37, z), (FORE - 0.1, y1 + 0.37, z)], 0.013, alu, 8, "roof_rail").parent = root
        for x in posts[1:-1:2]:
            manor.tube([(x, y1 + 0.31, z), (x, y1 + 0.37, z)], 0.01, alu, 6, "roof_rail").parent = root
    for x, rake in ((FORE, 0.55), (AFT, 0.0)):                      # the windscreen, raked; the stern bulkhead with its door
        c = cab(x)
        zs = [-c, -c / 3, c / 3, c]
        up = [(-1, -(c - lean - 0.1), y1 + 0.13), (0, -c / 3, y1 + 0.27), (0, c / 3, y1 + 0.27), (1, c - lean - 0.1, y1 + 0.13)]
        for z, (_, zt, yt) in zip(zs, up):
            manor.tube([(x, y0(x), z), (x - rake, yt, zt)], 0.028, alu, 8, "pillar").parent = root
        for i in range(3 if not burnt else 0):
            manor.fab("screen", [(x, y0(x), zs[i]), (x, y0(x), zs[i + 1]), (x - rake, up[i + 1][2], up[i + 1][1]), (x - rake, up[i][2], up[i][1])], [(0, 1, 2, 3)], pane, root)
        kit.soft(root, "sill", (x, (sheer(x) + y0(x)) / 2 - 0.01, 0), (0.05, y0(x) - sheer(x) + 0.03, 2 * c + 0.05), white, 0.012, 2)

    # ── inside: two rows of tables, a lamp to each, the skipper's wheel ──
    hull, up = root, p.get("sole", 0.34) - 0.34             # (its sole may lie higher in it than this one's: everything on it goes along)
    if up:
        root = kit.bpy.data.objects.new("saloon", None)
        kit.bpy.context.scene.collection.objects.link(root)
        root.parent, root.location = hull, builders.g2b((0, up, 0))
    builders.part(root, "sole", ((AFT + FORE) / 2, 0.34, 0), (FORE - AFT, 0.03, 2 * (B - 0.3)), wood)
    if not burnt:
        kit.soft(root, "soffit", ((AFT + FORE) / 2, y1 - up + 0.262, 0), (FORE - AFT, 0.015, half * 2 - 0.06), wood, 0.004, 1)
    for s in (-1, 1):
        x = AFT + 0.75
        while x < FORE - 2.2 and not burnt:
            z0, z1 = s * aisle, s * (cab(x) - 0.06)
            if door and s == door[2] and x - 0.3 < door[1] and x + 1.74 > door[0]:            # (nobody sits in the way in)
                x = door[1] + 0.3
                continue
            bench(root, x, z0, z1, -1, leather, wood)
            table(root, x + 0.72, (z0 + z1) / 2, wood, brass, glow, r)
            bench(root, x + 1.44, z0, z1, 1, leather, wood)
            x += 1.62
    kit.soft(root, "console", (FORE - 0.75, 0.86, -0.6), (0.45, 0.95, 0.9), wood, 0.03, 3)
    acc = street.Acc()
    street.torus(acc, (0, 0, 0), 0.25, 0.016, 0, 2 * math.pi, 40)
    for a in range(0, 360, 60):
        acc.rod((0, 0, 0), (0.25 * math.cos(math.radians(a)), 0.25 * math.sin(math.radians(a)), 0), 0.009, 0.009, 6)
    wheel = acc.build("wheel", wood, root)
    wheel.location, wheel.rotation_euler = builders.g2b((FORE - 1.05, 1.32, -0.6)), (0, math.radians(-20), math.radians(90))
    for x in (AFT + 1.6, -1.6, FORE - 2.4):                # what the lamps throw on the benches, and out through the panes
        ob = street.area_light(root, (x, y1 - up + 0.2, 0), 2.4, 1.0, p.get("power", 34.0), (1.0, 0.62, 0.3), "cabin")
        ob.rotation_euler = (0, 0, 0)
    root = hull

    if p.get("burning"):
        for s in (-1, 1):
            for i in range(count):
                if r.random() < 0.12:
                    continue
                for k in range(2):                              # (two tongues to a window, up past the eave and over the roof)
                    x, ww = (posts[i] + posts[i + 1]) / 2 + r.uniform(-0.15, 0.15), BAY * r.uniform(1.0, 1.5)
                    z, up = s * (cab(x) - 0.05 + 0.1 * k), r.uniform(3.0, 4.9 if k == 0 else 3.8)
                    street.tongue(root, x, ww, r.uniform(0.7, 1.3), up, z, s * r.uniform(-0.5, 0.15), r)
        for ob in root.children:                                    # (these only light the wet street and show in it: the lens sees the filmed fire, live)
            if ob.name.startswith("vlam"):
                ob.visible_camera = False
        # what is left inside: benches and tables burnt down to a bed of coals, black on top, red in the cracks
        heaps = [street.Acc() for _ in range(3)]
        for _ in range(900):
            x, z = r.uniform(AFT + 0.3, FORE - 0.5), r.uniform(-1.35, 1.35)
            top = 0.42 + 0.5 * math.exp(-(z / 1.0) ** 2) * (0.6 + 0.4 * math.sin(x * 2.1) * math.sin(x * 0.7 + 1))
            size, a = r.uniform(0.05, 0.2), r.random() * 6.3
            k = 0 if r.random() < 0.6 else 1 if r.random() < 0.6 else 2
            heaps[k].rod((x, top - 0.1 * k + r.uniform(-0.1, 0.03), z), (x + size * math.cos(a), top - 0.1 * k + r.uniform(-0.08, 0.1), z + size * math.sin(a)), size * 0.3, size * 0.22, 5)
        for h, m, name in zip(heaps, (soot, builders.emissive("kool_dof", (1.0, 0.13, 0.012), 2.2), builders.emissive("kool_heet", (1.0, 0.34, 0.06), 9.0)), ("kolen", "gloed", "gloed_heet")):
            h.build(name, m, root)
        builders.part(root, "gloedbed", ((AFT + FORE) / 2, 0.44, 0), (FORE - AFT - 0.6, 0.05, 2.5), builders.emissive("gloedbed", (1.0, 0.16, 0.015), 1.6))

    # ── what stands on its decks ──
    for x, z in ((FORE + 1.5, 0.42), (FORE + 1.5, -0.42), (AFT - 0.85, 1.1), (AFT - 0.85, -1.1)):
        y = sheer(x) - 0.012
        for q in (-0.1, 0.1):
            kit.lathe(root, "bitt", [(0.05, 0.0), (0.042, 0.02), (0.042, 0.17), (0.06, 0.18), (0.06, 0.205), (0.0, 0.215)], rubber, (x + q, y, z), 18)
    rope = mat({"color": [0.33, 0.28, 0.2], "rough": 0.9, "noise": 0.6, "grime": 0.8, "bevel": 0.0})
    y = sheer(FORE + 0.8)
    manor.tube([(FORE + 0.75 + (0.13 + 0.012 * t / 18) * math.cos(t * 0.35), y + 0.012 + 0.018 * ((t // 54) % 3), 0.72 + (0.13 + 0.012 * t / 18) * math.sin(t * 0.35)) for t in range(150)], 0.013, rope, 7, "coil").parent = root
    kit.soft(root, "fore_hatch", (FORE + 0.62, sheer(FORE + 0.6) + 0.03, 0), (0.6, 0.07, 0.62), white, 0.02, 3)
    if burnt:
        return
    ring = street.Acc()
    street.torus(ring, (0, 0, 0), 0.3, 0.06, 0, 2 * math.pi, 48, 14)
    ob = ring.build("life_ring", mat({"color": [0.62, 0.13, 0.02], "rough": 0.45, "noise": 0.4, "grime": 0.9, "bevel": 0.0}), root)
    ob.location, ob.rotation_euler = builders.g2b((AFT - 0.06, 1.72, 0.92)), (0, 0, math.radians(90))
    gilt = mat({"color": [0.6, 0.5, 0.3], "rough": 0.4, "noise": 0.3, "grime": 0.7, "bevel": 0.0})
    for s in (-1, 1):
        x = 4.15
        q, q2 = skin(7, x - 0.4, s, 0.004), skin(7, x + 0.4, s, 0.004)
        turn = math.degrees(math.atan2(-(q2[2] - q[2]), q2[0] - q[0]))
        street.text(root, p.get("name", "JACOBA"), ((q[0] + q2[0]) / 2, 0.955 * sheer(x) - 0.03, (q[2] + q2[2]) / 2 + s * 0.012), 0.17, gilt, "DejaVuSerif-Bold.ttf", 0.002, turn if s > 0 else turn + 180)
        street.text(root, p.get("line", "RONDVAART DE ZEVENSPRONG"), (-1.0, y1 + 0.005, s * (cab(-1.0) - lean + 0.03)), 0.085, mat({"color": [0.03, 0.05, 0.07], "rough": 0.4, "bevel": 0.0}), "DejaVuSans-Bold.ttf", 0.001, 0 if s > 0 else 180)


def mooring(root, p, w, h, d):
    """A rope from here to "to" (room metres), sagging `sag`, its near end taken `turns` times round a post
    `round` metres across and its tail left lying."""
    r = random.Random(p.get("seed", 3))
    rope = builders.material({"color": [0.27, 0.22, 0.15], "rough": 0.9, "noise": 0.7, "grime": 0.8, "bevel": 0.0})
    b = [p["to"][i] - p["pos"][i] for i in range(3)]
    n, sag, q, R = 60, p.get("sag", 0.4), p.get("thick", 0.017), p.get("round", 0.0)
    line = [(b[0] * i / n, b[1] * i / n - sag * 4 * (i / n) * (1 - i / n), b[2] * i / n) for i in range(n + 1)]
    if R:                                   # laid square round a plinth, turn upon turn
        e, k = R / 2 + q, p.get("turns", 3)
        c = p.get("post", [0.0, 0.0])       # (the post's middle, from here)
        for t in range(k):
            y = -0.045 * t + r.uniform(-0.008, 0.008)
            sq = [(c[0] + u * e, y + r.uniform(-0.01, 0.01), c[1] + v * e) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
            manor.tube([tuple(a[i] + (b_[i] - a[i]) * f / 6 for i in range(3)) for a, b_ in zip(sq, sq[1:]) for f in range(7)], q, rope, 7, "turn").parent = root
    manor.tube(line, q, rope, 7, "mooring").parent = root


kit.PROPS.update({"glass_boat": glass_boat, "mooring": mooring})
