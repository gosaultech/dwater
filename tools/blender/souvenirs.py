# damned_waters/tools/blender/souvenirs.py
# Purpose: the stock of Souvenirs Klompen and its stockroom on the Damrak: clogs by the hundred on strings from the beams, a rack of them by
# size, snow globes with the city under water in them, cheeses, a postcard spinner, steel racking and cartons.
#   {"type": "klompenhemel", "size": [5, 1.2, 4], "count": 90, "clear": [[x, z, r]]}   pairs on strings; y 0 is the lowest, size[1] up is the beam
#   {"type": "klompenrek", "size": [3.6, 1.7, 0.7], "gone": 1}      steps of pairs, big to small, the last one missing; its back at z 0
#   {"type": "sneeuwbollen", "size": [1.4, 0, 0.3], "count": 12}    {"type": "kazen", "size": [1.4, 0, 1.0], "count": 9}
#   {"type": "kaartenmolen", "size": [0.5, 1.7, 0.5]}               a spinner of postcards
#   {"type": "stelling", "size": [2.0, 3.0, 0.6], "shelves": [..]}  steel racking with mesh shelves, "stock": how full; "bare": shelves kept empty
#   {"type": "dozen", "size": [1.2, 1.4, 1.0], "count": 8}          cartons in a heap, wet through at the bottom
#
# ELI5: everything a visitor takes home from Amsterdam, and nobody left to take it.
import math
import random

import bpy

import apotheek  # noqa: F401  (its porcelain)
import builders
import hero_props
import kit
import manor
import street
import winkels
from winkels import EIKEN, MESSING, STAAL, under

VERF = {"wit": (1.0, 1.0, 1.0), "geel": (0.85, 0.55, 0.1), "rood": (0.62, 0.05, 0.03), "blauw": (0.06, 0.13, 0.42), "hout": (0.62, 0.42, 0.22), "groen": (0.05, 0.22, 0.09)}


def klomp(root, verf, at=(0, 0, 0), yaw=0.0, roll=0.0, pitch=0.0, scale=1.0):
    """The painted clog, in one of the colours of paint it comes in."""
    return winkels.getint(root, "klomp_wit", VERF[verf], at=at, yaw=yaw, roll=roll, pitch=pitch, scale=scale)


def klompenhemel(root, p, w, h, d):
    r = random.Random("%s klompenhemel" % p.get("seed", 1))
    touw = builders.material({"color": [0.2, 0.15, 0.09], "rough": 0.9, "bevel": 0.0})
    hook, clear = builders.material(STAAL), p.get("clear", ())
    placed, tries = [], 0
    while len(placed) < p.get("count", 90) and tries < 4000:
        tries += 1
        x, z = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2)
        if any((x - a) ** 2 + (z - b) ** 2 < 0.32 ** 2 for a, b in placed) or any((x - a) ** 2 + (z - b) ** 2 < q * q for a, b, q in clear):
            continue
        placed.append((x, z))
        y = h * r.random() ** 1.5 * 0.8                      # most of them low, as hands could reach
        yaw, verf, k = r.uniform(0, 360), r.choices(list(VERF), (5, 5, 2, 2, 5, 1))[0], r.uniform(0.75, 1.15)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for g in (-1, 1):                                    # a pair, toes down, by a cord through their heels
            e = under(root, "paar", (x + g * 0.052 * s, y + 0.13 + r.uniform(-0.03, 0.03), z + g * 0.052 * c), yaw + g * r.uniform(4, 16))
            klomp(e, verf, pitch=r.uniform(56, 80), scale=k)
            manor.tube([(x + g * 0.05 * s - 0.03 * c, y + 0.25, z + g * 0.05 * c + 0.03 * s), (x, y + 0.42, z), (x, h, z)], 0.0022, touw, 5, "touw").parent = root
    for x, z in placed[::3]:
        kit.lathe(root, "haak", [(0.0, 0.0), (0.008, 0.0), (0.008, 0.02), (0.0, 0.02)], hook, (x, h - 0.02, z), 8)


def klompenrek(root, p, w, h, d):
    wood, r = builders.material(dict(EIKEN, tint=[0.62, 0.47, 0.32])), random.Random("rek")
    n = max(3, round(h / 0.3))
    for s in (-1, 0, 1):
        kit.prism(root, "wang", [(0, 0), (d, 0), (d, 0.12), (0.12, h), (0, h)], 0.03, wood, ((s * (w / 2 - 0.02) - 0.015, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0)))
    for j in range(n):
        z, y = d - 0.12 - (d - 0.2) * j / n, 0.16 + (h - 0.16) * j / n
        kit.soft(root, "tree", (0, y, z), (w - 0.02, 0.022, 0.24), wood, 0.004, 2)
        kit.soft(root, "rand", (0, y + 0.02, z + 0.125), (w - 0.02, 0.05, 0.012), wood, 0.003, 2)
        verf = ("wit", "geel", "hout", "blauw", "rood", "groen")[j % 6]
        k = 1.12 - 0.62 * j / max(1, n - 1)                  # a man's at the bottom, a child's at the top
        m = int((w - 0.2) / (0.23 * k + 0.07))
        for i in range(m):
            if (j == n - 1 and i >= m - p.get("gone", 1)) or (j < n - 1 and r.random() < 0.12):
                continue
            x = -w / 2 + 0.12 + (w - 0.24) * (i + 0.5) / m
            for g in (-1, 1):
                klomp(root, verf, at=(x + g * 0.055 * k, y + 0.012, z), yaw=-90 + r.uniform(-7, 7), scale=k)


def klompen_los(root, p, w, h, d):
    """Clogs that came down, or floated: anyhow over the floor."""
    r = random.Random("%s los" % p.get("seed", 1))
    for _ in range(p.get("count", 14)):
        klomp(root, r.choice(list(VERF)), at=(r.gauss(0, 0.27) * w, 0.02, r.gauss(0, 0.27) * d), yaw=r.uniform(0, 360), roll=r.choice((0, 0, 82, 178)), scale=r.uniform(0.75, 1.15))


def kaarten(root, p, w, h, d):
    """Postcards over the floor, picture up or down."""
    r = random.Random("%s kaarten" % p.get("seed", 1))
    ink = [builders.material({"color": c, "color2": e, "noise": 0.9, "noise_scale": 9.0, "rough": 0.25, "bevel": 0.0, "grime": 0.3}) for c, e in (([0.12, 0.25, 0.45], [0.3, 0.2, 0.1]), ([0.5, 0.2, 0.04], [0.1, 0.05, 0.08]), ([0.4, 0.38, 0.32], [0.3, 0.28, 0.22]))]
    for i in range(p.get("count", 40)):
        e = under(root, "kaart", (r.gauss(0, 0.26) * w, 0.009 + 0.0002 * i, r.gauss(0, 0.26) * d), r.uniform(0, 360), r.gauss(0, 1.2))
        street.lbox(e, "kaart", (-0.074, 0, -0.052), (0.074, 0.0008, 0.052), ink[i % 3])


def spotje(root, p, w, h, d):
    """A display lamp off its rail, on its side and still burning: a black can with its fins, its yoke, its flex trailing. It shines along +z, `aim` up."""
    zwart, wit = builders.material(winkels.ZWART), builders.material(dict(STAAL, rough=0.1))
    e = under(root, "kan", (0, 0.13, 0), 0, 0, -p.get("aim", 30))
    v = under(e, "as", (0, 0, 0), 0, 0, 90)
    kit.lathe(v, "kan", [(0.0, -0.13), (0.045, -0.13), (0.05, -0.12), (0.05, -0.02), (0.075, 0.03), (0.08, 0.1), (0.076, 0.1), (0.07, 0.035), (0.045, -0.015)], zwart, (0, 0, 0), 32, caps=False)
    kit.lathe(v, "spiegel", [(0.012, -0.02), (0.045, 0.0), (0.068, 0.045), (0.074, 0.095)], wit, (0, 0, 0), 32, caps=False)
    for i in range(5):
        kit.lathe(v, "rib", [(0.05, -0.12 + 0.02 * i), (0.062, -0.12 + 0.02 * i), (0.062, -0.114 + 0.02 * i), (0.05, -0.114 + 0.02 * i)], zwart, (0, 0, 0), 28)
    kit.lathe(v, "peer", [(0.0, 0.0), (0.02, 0.005), (0.026, 0.025), (0.018, 0.045), (0.0, 0.05)], builders.emissive("spotje", (1.0, 0.72, 0.42), 60.0), (0, 0, 0), 18).visible_shadow = False
    manor.tube([(-0.09, 0.13, 0.0), (-0.1, 0.03, -0.03), (-0.04, 0.008, -0.05), (0.04, 0.008, -0.05), (0.1, 0.03, -0.03), (0.09, 0.13, 0.0)], 0.006, zwart, 8, "beugel").parent = root
    manor.tube([(0, 0.1, -0.12), (0.05, 0.012, -0.3), (0.25, 0.006, -0.42), (0.3, 0.006, -0.75), (0.1, 0.006, -1.0), (0.2, 0.006, -1.4)], 0.004, zwart, 7, "snoer").parent = root


def glazen():
    return winkels.helder()


def sneeuwbollen(root, p, w, h, d):
    """Snow globes: canal houses up to their gables in it, and the snow all come down."""
    r, glass = random.Random("%s bollen" % p.get("seed", 1)), glazen()
    base, snow = builders.material({"color": [0.02, 0.05, 0.14], "rough": 0.25, "bevel": 0.0}), builders.material({"color": [0.7, 0.7, 0.68], "rough": 0.6, "bevel": 0.0})
    brick = [builders.material({"color": c, "rough": 0.6, "bevel": 0.0}) for c in ([0.25, 0.06, 0.04], [0.12, 0.13, 0.16], [0.3, 0.2, 0.09], [0.08, 0.14, 0.1])]
    for i in range(p.get("count", 10)):
        x, z, R = -w / 2 + w * (i + 0.5) / p.get("count", 10) + r.uniform(-0.01, 0.01), r.uniform(-0.4, 0.4) * d, r.choice((0.04, 0.045, 0.058))
        kit.lathe(root, "voet", [(0.0, 0.0), (R * 0.95, 0.0), (R * 0.98, R * 0.2), (R * 0.8, R * 0.5), (0.0, R * 0.5)], base, (x, 0, z), 24)
        c = (x, R * 1.25, z)
        kit.lathe(root, "bol", [(R * math.cos(t), R * math.sin(t)) for t in (-0.92 + 2.49 * j / 16 for j in range(17))], glass, c, 28, caps=False)
        kit.lathe(root, "sneeuw", [(0.0, -R * 0.45), (R * 0.84, -R * 0.52), (R * 0.8, -R * 0.44), (R * 0.4, -R * 0.38), (0.0, -R * 0.36)], snow, c, 20)
        for q in range(4):
            u, hh = (q - 1.5) * R * 0.3, R * r.uniform(0.5, 0.85)
            y = c[1] - R * 0.42
            kit.prism(root, "huisje", [(-R * 0.14, 0), (R * 0.14, 0), (R * 0.14, hh * 0.75), (0, hh), (-R * 0.14, hh * 0.75)], R * 0.3, brick[(i + q) % 4], ((x + u, y, z), (1, 0, 0), (0, 1, 0), (0, 0, 1)))


def kazen(root, p, w, h, d):
    r = random.Random("%s kazen" % p.get("seed", 1))
    wax = [builders.material({"color": c, "color2": [v * 0.7 for v in c], "rough": 0.24, "noise": 0.5, "grime": 0.6, "silt": 0.5, "bevel": 0.0}) for c in ([0.5, 0.24, 0.02], [0.36, 0.02, 0.012], [0.42, 0.18, 0.015])]
    for i in range(p.get("count", 8)):
        R, t = r.choice((0.17, 0.2, 0.13)), r.uniform(0.09, 0.13)
        lean = p.get("neat") is None and r.random() < 0.25
        e = under(root, "kaas", (r.gauss(0, 0.27) * w, 0.0 if not lean else R * 0.8, r.gauss(0, 0.27) * d), r.uniform(0, 360), 0, r.uniform(60, 80) if lean else 0)
        kit.lathe(e, "kaas", [(0.0, 0.0), (R * 0.82, 0.0), (R * 0.97, t * 0.24), (R, t * 0.5), (R * 0.97, t * 0.76), (R * 0.82, t), (0.0, t)], wax[i % 3], (0, 0, 0), 40)


def kaartenmolen(root, p, w, h, d):
    """A wire spinner of postcards, most still in it: blue skies over canals, in rows."""
    r, wire = random.Random("%s molen" % p.get("seed", 1)), builders.material(STAAL)
    cards = [builders.material({"color": c, "color2": e, "noise": 0.9, "noise_scale": 9.0, "rough": 0.3, "bevel": 0.0, "grime": 0.3}) for c, e in (([0.12, 0.25, 0.45], [0.3, 0.2, 0.1]), ([0.5, 0.2, 0.04], [0.1, 0.05, 0.08]), ([0.42, 0.05, 0.05], [0.08, 0.2, 0.06]), ([0.05, 0.12, 0.1], [0.4, 0.36, 0.25]))]
    white = builders.material({"color": [0.5, 0.48, 0.42], "rough": 0.6, "bevel": 0.0})
    kit.lathe(root, "voet", [(0.0, 0.0), (0.2, 0.0), (0.2, 0.02), (0.03, 0.05), (0.016, 0.1), (0.016, h), (0.0, h + 0.02)], wire, (0, 0, 0), 28)
    for k in range(4):
        e = under(root, "zij", (0, 0, 0), 90 * k + p.get("turned", 20))
        for j in range(6):
            y = 0.42 + j * (h - 0.5) / 6
            for i in range(3):
                x = (i - 1) * 0.125
                manor.tube([(x - 0.055, y + 0.05, w / 2), (x - 0.055, y, w / 2 + 0.012), (x + 0.055, y, w / 2 + 0.012), (x + 0.055, y + 0.05, w / 2)], 0.0016, wire, 5, "draad").parent = e
                for q in range(r.randint(0, 4)):
                    c = under(e, "kaart", (x + r.uniform(-0.003, 0.003), y + 0.004, w / 2 + 0.002 + 0.0025 * q), r.gauss(0, 2), r.gauss(0, 1.5), r.uniform(-6, -2))
                    street.lbox(c, "kaart", (-0.052, 0, 0), (0.052, 0.148, 0.0006), cards[(j + i + k) % 4])
                    street.lbox(c, "rand", (-0.054, -0.002, -0.0008), (0.054, 0.15, -0.0001), white)


DRUK = ("KLOMPEN 24x", "BREEKBAAR", "MADE IN CHINA", "KAARTEN", "DELFTS 12x", "MOLENS 48x")
_PLAK = {}


def karton(root, r, size, m, wet=0.0):
    """A closed carton as it is after the flood: its sides bellied out, its foot sagged, its corners soft, one crushed."""
    a, b, c = size
    n, V, F, seen = 5, [], [], {}
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    hit = (r.choice((-1, 1)), r.choice((-1, 1)), r.uniform(0.0, 0.05))

    def punt(u, v, w):                                       # u, v, w: -1 to 1
        k = (round(u, 4), round(v, 4), round(w, 4))
        if k not in seen:
            dome = lambda p, q: (1 - p * p) * (1 - q * q)
            belly = 0.012 + 0.02 * wet * (1 - v) / 2
            x = u * a / 2 + (abs(u) == 1) * u * belly * dome(v, w) * (1 + 0.6 * math.sin(3 * v + ph[0]))
            z = w * c / 2 + (abs(w) == 1) * w * belly * dome(v, u) * (1 + 0.6 * math.sin(3 * u + ph[1]))
            y = b * (v + 1) / 2 - (v == 1) * 0.012 * dome(u, w) - 0.02 * wet * (v + 1) / 2
            near = max(0.0, 1 - math.dist((u, v, w), (hit[0], 1, hit[1])) / 0.9)
            x, y, z = x - hit[0] * hit[2] * near, y - hit[2] * near, z - hit[1] * hit[2] * near
            y += 0.003 * math.sin(7 * u + ph[2]) * math.sin(6 * w + ph[3]) * (v == 1)
            seen[k] = len(V)
            V.append((x, y, z))
        return seen[k]

    g = [2 * i / n - 1 for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            for s in (-1, 1):
                for f in (lambda p, q: (s, p, q), lambda p, q: (p, s, q), lambda p, q: (p, q, s)):
                    q = [punt(*f(g[i], g[j])), punt(*f(g[i + 1], g[j])), punt(*f(g[i + 1], g[j + 1])), punt(*f(g[i], g[j + 1]))]
                    F.append(tuple(q))
    ob = kit.mesh("doos", V, F, m, root)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    kit.bevel(ob, 0.006, 2)
    return ob


def doos(root, r, x, y, z, yaw, size, m, tape, open_=False, tip=(0, 0)):
    """A carton: its flaps shut under tape and its trade stamped on it, or standing up. The ones that stood in it are sodden."""
    e, (a, b, c) = under(root, "doos", (x, y, z), yaw, *tip), size
    if not _PLAK:
        _PLAK.update(nat=builders.material({"color": [0.12, 0.075, 0.04], "color2": [0.075, 0.048, 0.027], "rough": 0.5, "noise": 0.7, "noise_scale": 4.0, "grime": 0.9, "silt": 1.0, "bevel": 0.0}),
                     inkt=builders.material({"color": [0.035, 0.03, 0.03], "rough": 0.8, "bevel": 0.0, "grime": 0.0}), naad=builders.material({"color": [0.035, 0.022, 0.012], "rough": 0.9, "bevel": 0.0}))
    wet = 1.0 if y < 0.25 else 0.3 if y < 0.75 else 0.0
    if wet == 1.0:
        m = _PLAK["nat"]
    if not open_:
        karton(e, r, size, m, wet)
        t = r.choice(DRUK)
        for s in (0, 180):                                   # (stamped, not quite straight)
            q = under(e, "stempel", (0, b * 0.52, 0), s + r.uniform(-1, 1), r.uniform(-2, 2))
            street.text(q, t, (0, 0, c / 2 + 0.02 + 0.012 * wet), min(0.055, a * 1.35 / len(t)), _PLAK["inkt"], "DejaVuSans-Bold.ttf", 0.0004).visible_shadow = False
            for g in (-1, 1):                                # this way up
                u = g * a * 0.34
                kit.mesh("pijl", [(u - 0.012, b * 0.1, c / 2 + 0.018), (u + 0.012, b * 0.1, c / 2 + 0.018), (u + 0.012, b * 0.26, c / 2 + 0.02), (u + 0.03, b * 0.26, c / 2 + 0.02), (u, b * 0.38, c / 2 + 0.022), (u - 0.03, b * 0.26, c / 2 + 0.02), (u - 0.012, b * 0.26, c / 2 + 0.02)], [tuple(range(7))], _PLAK["inkt"], q)
        n = 8                                                # tape along the top's seam and down both ends, lifting
        V = [(a * (i / n - 0.5) * 1.01, b - 0.02 * wet + 0.003 - 0.013 * (1 - (2 * i / n - 1) ** 2), s * 0.026) for i in range(n + 1) for s in (-1, 1)]
        kit.mesh("tape", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], tape, e, smooth=True)
        for s in (-1, 1):
            kit.mesh("tape", [(s * (a / 2 + 0.004), b + 0.001 - 0.02 * wet, -0.026), (s * (a / 2 + 0.004), b + 0.001 - 0.02 * wet, 0.026), (s * (a / 2 + 0.018), b - 0.11, 0.026), (s * (a / 2 + 0.018), b - 0.11, -0.026)], [(0, 1, 2, 3)], tape, e)
        return e
    t = 0.005
    for lo, hi in (((-a / 2, 0, -c / 2), (a / 2, t, c / 2)), ((-a / 2, 0, -c / 2), (a / 2, b, -c / 2 + t)), ((-a / 2, 0, c / 2 - t), (a / 2, b, c / 2)), ((-a / 2, 0, -c / 2), (-a / 2 + t, b, c / 2)), ((a / 2 - t, 0, -c / 2), (a / 2, b, c / 2))):
        street.lbox(e, "doos", lo, hi, m)
    for s in (-1, 1):
        f = under(e, "klep", (0, b, s * c / 2), 0, 0, s * r.uniform(110, 160))
        street.lbox(f, "klep", (-a / 2, 0, -0.002 if s > 0 else 0), (a / 2, c * 0.48, 0.002 if s < 0 else 0.0005), m)
        g = under(e, "klep", (s * a / 2, b, 0), 0, s * r.uniform(100, 170))
        street.lbox(g, "klep", (-0.002, 0, -c / 2), (0.002, a * 0.4, c / 2), m)
    return e


def kartons():
    k = [builders.material({"color": c, "color2": [v * 0.72 for v in c], "rough": 0.75, "noise": 0.45, "noise_scale": 3.0, "grime": 0.7, "silt": 0.6, "bevel": 0.0}) for c in ([0.27, 0.185, 0.105], [0.23, 0.15, 0.08], [0.31, 0.22, 0.13])]
    return k, builders.material({"color": [0.3, 0.2, 0.08], "rough": 0.2, "bevel": 0.0})


def dozen(root, p, w, h, d):
    r, (m, tape) = random.Random("%s dozen" % p.get("seed", 1)), kartons()
    tops = []
    for i in range(p.get("count", 8)):
        a, b, c = r.uniform(0.34, 0.58), r.uniform(0.24, 0.42), r.uniform(0.3, 0.44)
        x, z = r.uniform(-1, 1) * max(0.01, w / 2 - a / 2), r.uniform(-1, 1) * max(0.01, d / 2 - c / 2)
        y = max([t for q, e, g, f, t in tops if abs(q - x) < (g + a) / 2 and abs(e - z) < (f + c) / 2], default=0.0)
        if y + b > h:
            continue
        doos(root, r, x, y, z, r.gauss(0, 7), (a, b, c), m[i % 3], tape, r.random() < p.get("open", 0.3))
        tops.append((x, z, a, c, y + b))


def trapdozen(root, p, w, h, d):
    """Cartons stacked for a stair up +z: five treads, the lowest crushed by feet."""
    r, (m, tape), n = random.Random("trap"), kartons(), 5
    for i in range(n):
        y, step = 0.0, d / n
        while y < h * (i + 1) / n - 0.05:
            b = min(h / n, h * (i + 1) / n - y)
            doos(root, r, r.uniform(-0.02, 0.02), y, -d / 2 + step * (i + 0.5), r.gauss(0, 2.5), (w * r.uniform(0.9, 1.0), b, step * 1.02), m[(i + round(y * 9)) % 3], tape)
            y += b


def beer(root, p, w, h, d):
    """A child's bear, sat down: worn plush, a stitched nose, one ear chewed; carved like the gaper, out of balls (gaper.py)."""
    import gaper
    k = h / 0.62
    vacht = builders.material({"color": [0.2, 0.115, 0.05], "color2": [0.12, 0.065, 0.028], "rough": 0.95, "noise": 1.0, "noise_scale": 90.0, "bevel": 0.0, "silt": 0.0})
    snuit, zwart = builders.material({"color": [0.33, 0.24, 0.14], "rough": 0.95, "noise": 0.9, "noise_scale": 90.0, "bevel": 0.0, "silt": 0.0}), builders.material(dict(winkels.ZWART, rough=0.2))
    b = gaper.Hout((-0.34, -0.06, -0.24), (0.34, 0.68, 0.44))
    b.add(b.ball((0, 0.17, 0), (0.15, 0.18, 0.13))).add(b.ball((0, 0.45, 0.02), (0.145, 0.13, 0.13)), 0.03)
    for s in (-1, 1):
        b.add(b.ball((s * 0.115, 0.565, 0.0), (0.048, 0.05 if s < 0 else 0.036, 0.026)), 0.015)
        b.add(b.staaf((s * 0.1, 0.06, 0.05), (s * 0.17, 0.045, 0.27), 0.062, 0.052), 0.02).add(b.ball((s * 0.175, 0.07, 0.3), (0.058, 0.075, 0.04)), 0.015)
        b.add(b.staaf((s * 0.13, 0.28, 0.02), (s * 0.24, 0.1, 0.1), 0.05, 0.045), 0.02)
    b.build("beer", vacht, root, k)
    q = gaper.Hout((-0.12, 0.3, 0.05), (0.12, 0.52, 0.26))
    q.add(q.ball((0, 0.415, 0.135), (0.06, 0.05, 0.062)))
    q.build("snuit", snuit, root, k)
    street.ball(root, "neus", (0, 0.44 * k, 0.193 * k), 0.017 * k, zwart, 14)
    for s in (-1, 1):
        street.ball(root, "oog", (s * 0.052 * k, 0.482 * k, 0.138 * k), 0.013 * k, zwart, 14)


def kinderklompen(root, p, w, h, d):
    """The pair that was missing: small, side by side, toes to the stair."""
    for g in (-1, 1):
        klomp(root, "wit", at=(0, 0, g * 0.045), yaw=g * 2.0, scale=0.62)


def vitrine_folders(root, p, w, h, d):
    """A desk to fill forms in at: a sloped top, pens on chains, leaflets in their slots."""
    r, wood, steel = random.Random("folders"), builders.material(dict(EIKEN, tint=[0.5, 0.3, 0.19])), builders.material(STAAL)
    street.lbox(root, "romp", (-w / 2, 0, -d / 2), (w / 2, h - 0.12, d / 2 - 0.06), wood)
    F = lambda u, v, q: (u, v, d / 2 - 0.06 + q)
    for i in range(3):
        manor.rings(F, -w / 2 + w * i / 3 + 0.04, -w / 2 + w * (i + 1) / 3 - 0.04, 0.14, h - 0.2, manor.FIELDED, wood, "paneel", root)
    e = under(root, "lessenaar", (0, h - 0.06, 0), 0, 0, 14)
    kit.soft(e, "blad", (0, 0, 0), (w + 0.04, 0.035, d + 0.04), wood, 0.008, 3)
    paper = [builders.material({"color": c, "rough": 0.7, "bevel": 0.0, "grime": 0.4}) for c in ([0.4, 0.37, 0.28], [0.1, 0.16, 0.3], [0.36, 0.12, 0.05])]
    for i in range(16):
        q = under(e, "folder", (r.uniform(-0.45, 0.45) * w, 0.019 + 0.0006 * i, r.uniform(-0.3, 0.3) * d), r.gauss(0, 24))
        street.lbox(q, "folder", (-0.05, 0, -0.1), (0.05, 0.0016, 0.1), paper[i % 3])
    for i in range(3):
        x = -w / 3 + w / 3 * i
        manor.tube([(x, h - 0.03, -d / 2 + 0.03), (x + 0.04, h - 0.03, 0.0), (x + 0.02, h - 0.1, d / 2), (x + 0.05, h - 0.3, d / 2 + 0.02)], 0.002, steel, 5, "ketting").parent = root


def stelling(root, p, w, h, d):
    """Steel racking: slotted uprights, mesh shelves you can see the light through, cartons and stock on them. It faces +z."""
    r, (m, tape) = random.Random("%s stelling" % p.get("seed", 1)), kartons()
    steel, mesh = builders.material({"color": [0.05, 0.075, 0.12], "rough": 0.4, "metal": 0.4, "noise": 0.4, "grime": 0.8, "rust": 0.35, "silt": 0.5, "bevel": 0.002}), builders.material(dict(STAAL, rust=0.3))
    levels, bare = p.get("shelves", [0.12, 0.85, 1.58, 2.3]), p.get("bare", ())
    n = max(1, round(w / 1.3))
    for i in range(n + 1):
        x = -w / 2 + w * i / n
        for z in (-d / 2, d / 2):
            for a, b in (((x - 0.02, 0, z - 0.002), (x + 0.02, h, z + 0.002)), ((x - 0.002, 0, min(z, z - math.copysign(0.036, z))), (x + 0.002, h, max(z, z - math.copysign(0.036, z))))):
                street.lbox(root, "staander", a, b, steel)
        for y0 in (0.3, 1.4):
            manor.tube([(x, y0, -d / 2), (x, y0 + 0.7, d / 2)], 0.006, steel, 6, "schoor").parent = root
    for y in levels:
        for z in (-d / 2 + 0.01, d / 2 - 0.01):
            street.lbox(root, "ligger", (-w / 2, y - 0.045, z - 0.012), (w / 2, y, z + 0.012), steel)
        V, F = [], []                                        # the mesh: wires both ways, one mesh
        def draad(a, b, k=0.0024):
            q = len(V)
            along = 0 if abs(b[0] - a[0]) > abs(b[2] - a[2]) else 2
            for e in (a, b):
                for u, v in ((-k, -k), (k, -k), (k, k), (-k, k)):
                    V.append((e[0], e[1] + u, e[2] + v) if along == 0 else (e[0] + u, e[1] + v, e[2]))
            F.extend([(q + i, q + (i + 1) % 4, q + 4 + (i + 1) % 4, q + 4 + i) for i in range(4)])
        for i in range(int(w / 0.05) + 1):
            draad((-w / 2 + 0.05 * i, y + 0.002, -d / 2), (-w / 2 + 0.05 * i, y + 0.002, d / 2))
        for i in range(int(d / 0.1) + 1):
            draad((-w / 2, y + 0.005, -d / 2 + 0.1 * i), (w / 2, y + 0.005, -d / 2 + 0.1 * i))
        kit.mesh("gaas", V, F, mesh, root)
    for j, y in enumerate(levels):
        if j in bare:
            continue
        room = (levels[j + 1] if j + 1 < len(levels) else y + 0.7) - y - 0.08
        x = -w / 2 + 0.05
        while x < w / 2 - 0.3:
            a = r.uniform(0.32, 0.56)
            if x + a > w / 2 - 0.04:
                break
            if r.random() < p.get("stock", 0.75):
                b, c = min(room, r.uniform(0.24, 0.44)), min(d - 0.06, r.uniform(0.34, 0.5))
                doos(root, r, x + a / 2, y + 0.008, r.uniform(-0.03, 0.05), r.gauss(0, 4), (a, b, c), m[r.randint(0, 2)], tape, r.random() < 0.25)
                if room - b > 0.2 and r.random() < 0.5:
                    doos(root, r, x + a / 2, y + 0.01 + b, 0, r.gauss(0, 8), (a * 0.8, room - b - 0.04, c * 0.8), m[r.randint(0, 2)], tape)
            x += a + r.uniform(0.02, 0.12)


kit.PROPS.update({f.__name__: f for f in (klompenhemel, klompenrek, klompen_los, kaarten, spotje, sneeuwbollen, kazen, kaartenmolen, dozen, trapdozen, beer, kinderklompen, vitrine_folders, stelling)})
