# damned_waters/tools/blender/wapenhandel.py
# Purpose: the trade of Wapenhandel de Jager: the oak rack of twenty-four places with two rifles left on a chain and the shapes of the rest
# in its baize, the receipts, the cartridges and their torn boxes, the targets.
#   {"type": "geweerrek", "size": [4.4, 2.5, 0.45], "left": [6, 7]}      it stands on y 0, its back at z 0, facing +z; "left": rifles still there
#   {"type": "bonnen", "size": [1.6, 0, 0.5], "count": 22}               receipts laid out in rows, a name on each
#   {"type": "patronen", "size": [1.4, 0, 0.9], "count": 90, "boxes": 7}  cartridges spilled round their boxes
#   {"type": "patroonwand", "size": [3.2, 2.2, 0.36]}                    pigeonholes, nearly cleared
#   {"type": "schietschijf", "size": [0.5, 0.5, 0.01], "holes": 9}       a shot target pinned up, facing +z
#
# ELI5: a cloakroom after the party: the hooks still have everybody's numbers on them.
import math
import random

import builders
import hero_props
import kit
import manor
import street
import winkels
from winkels import EIKEN, MESSING, STAAL, under

BAIZE = {"manor": "velvet", "color": [0.03, 0.075, 0.042], "wick": -5.0}
KARTON = [[0.23, 0.05, 0.035], [0.05, 0.11, 0.07], [0.33, 0.25, 0.13], [0.05, 0.07, 0.14], [0.27, 0.19, 0.1]]
NAMEN = ("J. de Wit", "Mw. Bakker", "R. Yilmaz", "P. Visser", "A. de Boer", "Fam. Kok", "S. Mulder", "H. Smit", "L. Meijer", "D. Amrani", "K. Bos", "W. Vos", "T. Peters", "M. Hendriks", "C. Dekker", "Y. Chen",
         "B. Dijkstra", "E. Prins", "G. Blom", "N. Koster", "F. Schouten", "O. Willems")
# a rifle's outline, stood on its butt: (across, up), metres
VORM = [(-0.06, 0.0), (0.05, 0.0), (0.035, 0.16), (0.012, 0.27), (0.02, 0.36), (0.045, 0.38), (0.045, 0.43), (0.02, 0.45), (0.018, 0.74), (0.008, 0.76), (0.008, 1.11), (-0.012, 1.11), (-0.012, 0.76), (-0.026, 0.74), (-0.03, 0.6), (-0.03, 0.4), (-0.028, 0.3), (-0.05, 0.18)]


def vlak(root, name, poly, z, m):
    kit.mesh(name, [(x, y, z) for x, y in poly], [tuple(range(len(poly)))], m, root)


def geweerrek(root, p, w, h, d):
    n, left = p.get("count", 24), p.get("left", ())
    wood, brass, steel = builders.material(EIKEN), builders.material(MESSING), builders.material(STAAL)
    felt, dark = builders.material(BAIZE), builders.material(dict(BAIZE, color=[0.008, 0.02, 0.012]))
    base = 0.92
    kit.soft(root, "kast", (0, base / 2, d / 2), (w, base, d), wood, 0.004, 1)
    F = lambda u, v, q: (u, v, d + q)
    m = round(w / 0.62)
    for i in range(m):                                       # drawers under it, some hanging out
        a, b = -w / 2 + 0.05 + (w - 0.1) * i / m, -w / 2 + 0.05 + (w - 0.1) * (i + 1) / m
        for k in range(3):
            v0, v1 = 0.13 + k * 0.255, 0.13 + (k + 1) * 0.255
            out = 0.16 if (i * 5 + k * 3) % 7 == 1 else 0.0
            G = lambda u, v, q, out=out: (u, v, d + q + out)
            manor.rings(G, a + 0.012, b - 0.012, v0 + 0.01, v1 - 0.01, [(0.0, -0.02 - out), (0.0, 0.012), (0.006, 0.018), (0.03, 0.018), (0.04, 0.01)], wood, "lade", root)
            for g in (-0.13, 0.13):
                manor.tube([G((a + b) / 2 + g - 0.035, (v0 + v1) / 2, 0.012), G((a + b) / 2 + g - 0.03, (v0 + v1) / 2 - 0.02, 0.034), G((a + b) / 2 + g + 0.03, (v0 + v1) / 2 - 0.02, 0.034), G((a + b) / 2 + g + 0.035, (v0 + v1) / 2, 0.012)], 0.004, brass, 8, "greep").parent = root
    manor.wrap(root, w, d, 0.0, [(0.0, 0.0), (0.03, 0.0), (0.03, 0.09), (0.015, 0.11), (0.0, 0.12)], wood, "plint", cz=d / 2)
    kit.soft(root, "blad", (0, base + 0.02, d / 2 + 0.02), (w + 0.06, 0.045, d + 0.06), wood, 0.012, 3)
    y0, top = base + 0.043, h - 0.2                          # the back, in baize, between two posts
    kit.soft(root, "rug", (0, (y0 + top) / 2, 0.03), (w - 0.1, top - y0, 0.02), felt, 0.001, 1)
    for s in (-1, 1):
        kit.soft(root, "stijl", (s * (w / 2 - 0.05), (y0 + top) / 2, 0.1), (0.1, top - y0, 0.2), wood, 0.01, 3)
    manor.run(lambda u, v, q: (u, v, q), -w / 2 - 0.04, w / 2 + 0.04, top, [(0.0, 0.0), (0.2, 0.0), (0.21, 0.04), (0.25, 0.09), (0.3, 0.13), (0.32, 0.15), (0.32, 0.2), (0.0, 0.2)], wood, "kroon", root)
    step = (w - 0.34) / n
    notch, cup = y0 + 0.72, y0 + 0.05
    for i in range(n):
        x = -w / 2 + 0.17 + step * (i + 0.5)
        for s in (-1, 1):                                    # the comb they stood in: two teeth to a place, felt between
            kit.soft(root, "tand", (x + s * (step / 2 - 0.018), notch, 0.115), (0.03, 0.05, 0.15), wood, 0.01, 3)
        kit.soft(root, "vilt", (x, notch, 0.052), (step - 0.06, 0.05, 0.02), dark, 0.004, 2)
        kit.lathe(root, "kom", [(0.0, 0.0), (0.05, 0.0), (0.056, 0.03), (0.046, 0.034), (0.042, 0.012), (0.0, 0.012)], wood, (x, y0, 0.13), 20)
        kit.soft(root, "nummer", (x, y0 + 0.035, 0.196), (0.045, 0.026, 0.004), brass, 0.003, 2)
        street.text(root, str(i + 1), (x, y0 + 0.027, 0.1985), 0.018, builders.material(winkels.ZWART), depth=0.0005)
        if i in left:
            e = under(root, "geweer", (x - 0.005, cup - 0.03 + 0.56, 0.125), 90, 90)
            hero_props.place(e, "jachtgeweer", at=(0, -0.09, 0))
        else:
            vlak(root, "vorm", [(x + a, cup + b) for a, b in VORM], 0.0412, dark)      # (the baize never faded behind it)
    kit.soft(root, "voorlat", (0, y0 + 0.02, 0.2), (w - 0.2, 0.05, 0.014), wood, 0.004, 2)
    kit.soft(root, "kam", (0, notch, 0.045), (w - 0.2, 0.09, 0.03), wood, 0.008, 3)
    if left:                                                 # a chain through what's left, to an eye in the post
        a, b = (-w / 2 + 0.17 + step * (min(left) - 1.6)), (-w / 2 + 0.17 + step * (max(left) + 2.6))
        links = 34
        for i in range(links):
            t = i / (links - 1)
            c = under(root, "schakel", (a + (b - a) * t, y0 + 0.42 - 0.12 * math.sin(math.pi * t) ** 0.8, 0.19), 0, 0, 90 * (i % 2))
            r = [(0.017 * math.cos(q) * 1.5, 0.017 * math.sin(q), 0.0) for q in (6.2832 * j / 14 for j in range(15))]
            manor.tube(r, 0.0042, steel, 7, "schakel").parent = c
        kit.soft(root, "slot", (b, y0 + 0.37, 0.2), (0.05, 0.055, 0.024), brass, 0.008, 3)


def bonnen(root, p, w, h, d):
    """One receipt for each gun he gave away: a number, a name, his stamp, and no price on any of them."""
    r, n, cols = random.Random("bonnen"), p.get("count", 22), p.get("across", 8)
    paper = [builders.material({"color": c, "rough": 0.75, "noise": 0.3, "bevel": 0.0, "grime": 0.3, "silt": 0.0}) for c in ([0.42, 0.38, 0.28], [0.36, 0.31, 0.22])]
    ink, blue, red = (builders.material({"color": c, "rough": 0.7, "bevel": 0.0, "grime": 0.0}) for c in ([0.02, 0.02, 0.025], [0.02, 0.035, 0.16], [0.2, 0.02, 0.015]))
    rows = math.ceil(n / cols)
    for i in range(n):
        x, z = -w / 2 + w * (i % cols + 0.5) / cols, -d / 2 + d * (i // cols + 0.5) / rows
        e = under(root, "bon", (x + r.gauss(0, 0.004), 0.001 + 0.0004 * i, z + r.gauss(0, 0.004)), r.gauss(0, 2.2))
        a, b, k = 0.074, 0.105, 7
        V = [((q / k - 0.5) * a * 2, 0.012 * abs(2 * q / k - 1) ** 3 * r.uniform(0.5, 1.4), s * b * 0.9) for s in (-1, 1) for q in range(k + 1)]
        kit.mesh("bon", V, [(q, q + 1, k + 2 + q, k + 1 + q) for q in range(k)], paper[i % 2], e, smooth=True)
        L = under(e, "druk", (0, 0.0035, 0), 0, 0, -90)      # (flat: its up is the page's)
        street.text(L, "DE JAGER", (0, 0.068, 0), 0.016, ink, "DejaVuSerif-Bold.ttf", 0.0004)
        street.text(L, "Nr. %d" % (i + 1), (0, 0.044, 0), 0.013, red, "DejaVuSerif.ttf", 0.0004)
        street.text(L, NAMEN[i % len(NAMEN)], (0, 0.012, 0), 0.02, blue, "DejaVuSerif-Italic.ttf", 0.0004)
        for v in (0.004, -0.022, -0.045):
            street.lbox(L, "lijn", (-0.055, v, 0), (0.055, v + 0.0008, 0.0004), ink)


def patroon(acc, r, x, y, z, long, R, up=False):
    """One cartridge as (points, faces) added to acc, lying any way or stood on its base."""
    V, F = acc
    a, n = r.uniform(0, 6.2832), 9
    ax = (0.0, 1.0, 0.0) if up else (math.cos(a), 0.0, math.sin(a))
    o1 = (1.0, 0.0, 0.0) if up else (0.0, 1.0, 0.0)
    o2 = (0.0, 0.0, 1.0) if up else (-math.sin(a), 0.0, math.cos(a))
    y += 0.0 if up else R
    k0 = len(V)
    for s, q in ((0.0, R * 1.1), (0.08, R), (0.94, R), (1.0, R * 0.8)):
        for i in range(n):
            t = 6.2832 * i / n
            c, e = q * math.cos(t), q * math.sin(t)
            V.append(tuple(b + ax[j] * s * long + o1[j] * c + o2[j] * e for j, b in enumerate((x, y, z))))
    F += [(k0 + j * n + i, k0 + j * n + (i + 1) % n, k0 + (j + 1) * n + (i + 1) % n, k0 + (j + 1) * n + i) for j in range(3) for i in range(n)]
    F += [tuple(k0 + i for i in range(n))[::-1], tuple(k0 + 3 * n + i for i in range(n))]


def doosje(root, r, x, y, z, yaw, k, size=(0.13, 0.065, 0.1), torn=False, tip=0.0):
    e = under(root, "doosje", (x, y, z), yaw, tip)
    a, b, c = size
    m = builders.material({"color": KARTON[k % len(KARTON)], "rough": 0.6, "noise": 0.3, "bevel": 0.0, "grime": 0.6, "silt": 0.3})
    wit = builders.material({"color": [0.42, 0.38, 0.28], "rough": 0.7, "bevel": 0.0, "grime": 0.5})
    if torn:                                                 # its lid ripped up and its tray half out
        for lo, hi in (((-a / 2, 0, -c / 2), (a / 2, 0.002, c / 2)), ((-a / 2, 0, -c / 2), (a / 2, b, -c / 2 + 0.002)), ((-a / 2, 0, c / 2 - 0.002), (a / 2, b * 0.8, c / 2)), ((-a / 2, 0, -c / 2), (-a / 2 + 0.002, b, c / 2))):
            street.lbox(e, "karton", lo, hi, m)
        f = under(e, "flap", (0, b, -c / 2), 0, 0, -r.uniform(60, 130))
        street.lbox(f, "flap", (-a / 2, 0, 0), (a / 2, 0.002, c * 0.95), m)
    else:
        street.lbox(e, "karton", (-a / 2, 0, -c / 2), (a / 2, b, c / 2), m)
    street.lbox(e, "etiket", (-a * 0.42, b * 0.24, c / 2), (a * 0.42, b * 0.72, c / 2 + 0.0008), wit)
    street.text(e, r.choice(("12/70", ".308", "20/70", "6,5 mm", "9 mm")), (0, b * 0.34, c / 2 + 0.001), b * 0.34, builders.material(winkels.ZWART), "DejaVuSerif-Bold.ttf", 0.0004)


def patronen(root, p, w, h, d):
    r = random.Random("%s patronen" % p.get("seed", 1))
    brass, red, green = (([], []) for _ in range(3))
    for i in range(p.get("count", 90)):
        x, z = r.gauss(0, 0.22) * w, r.gauss(0, 0.22) * d
        if i % 3 == 0:
            patroon(red if i % 2 else green, r, x, 0.0, z, 0.062, 0.0105, r.random() < 0.12)
        else:
            patroon(brass, r, x, 0.0, z, 0.06, 0.006, r.random() < 0.1)
    for (V, F), c in ((brass, MESSING), (red, {"color": [0.2, 0.014, 0.012], "rough": 0.35, "bevel": 0.0}), (green, {"color": [0.015, 0.07, 0.035], "rough": 0.35, "bevel": 0.0})):
        if V:
            kit.mesh("patronen", V, F, builders.material(c), root, smooth=False)
    for i in range(p.get("boxes", 6)):
        doosje(root, r, r.gauss(0, 0.26) * w, 0.0, r.gauss(0, 0.26) * d, r.uniform(0, 360), r.randint(0, 9), torn=r.random() < 0.7)


def patroonwand(root, p, w, h, d):
    """Pigeonholes to the ceiling for the cartridges: what's left has been pulled about."""
    r, wood = random.Random("%s wand" % p.get("seed", 1)), builders.material(EIKEN)
    street.lbox(root, "rug", (-w / 2, 0, 0), (w / 2, h, 0.02), wood)
    nx, ny = max(2, round(w / 0.4)), max(2, round(h / 0.27))
    for i in range(nx + 1):
        kit.soft(root, "schot", (-w / 2 + w * i / nx, h / 2, d / 2), (0.022, h, d), wood, 0.003, 2)
    for j in range(ny + 1):
        kit.soft(root, "plank", (0, h * j / ny, d / 2), (w, 0.022, d), wood, 0.003, 2)
    kit.soft(root, "kap", (0, h + 0.03, d / 2 + 0.01), (w + 0.06, 0.05, d + 0.05), wood, 0.012, 3)
    for i in range(nx):
        for j in range(ny):
            x0, y = -w / 2 + w * (i + 0.5) / nx, h * j / ny + 0.011
            if r.random() < p.get("bare", 0.45):
                continue
            k = r.randint(0, 9)
            for q in range(r.randint(1, 5)):
                lv, c = divmod(q, 2)
                doosje(root, r, x0 - 0.08 + 0.15 * c + r.uniform(-0.012, 0.012), y + 0.066 * lv, d * 0.55 + r.uniform(-0.03, 0.08), r.gauss(0, 9), k, torn=r.random() < 0.15)


def schietschijf(root, p, w, h, d):
    r = random.Random("%s schijf" % p.get("seed", 1))
    paper = builders.material({"color": [0.4, 0.36, 0.26], "rough": 0.8, "noise": 0.4, "bevel": 0.0, "grime": 0.7, "silt": 0.0})
    black, line = builders.material({"color": [0.012, 0.012, 0.012], "rough": 0.7, "bevel": 0.0}), builders.material({"color": [0.35, 0.31, 0.22], "rough": 0.8, "bevel": 0.0})
    k = 9
    kit.mesh("vel", [((q / k - 0.5) * w, s * h / 2, 0.004 + 0.02 * abs(2 * q / k - 1) ** 4 * (1.0 if s < 0 else 0.2)) for s in (-1, 1) for q in range(k + 1)], [(q, q + 1, k + 2 + q, k + 1 + q) for q in range(k)], paper, root, smooth=True)
    R = min(w, h) * 0.44
    for i in range(1, 11):
        q = R * (1.05 - i / 10)
        if q <= 0:
            continue
        ring = [(q * math.cos(6.2832 * j / 48), q * math.sin(6.2832 * j / 48)) for j in range(48)]
        if i == 5:
            vlak(root, "zwart", ring, 0.0058, black)
        V = [(a * s, b * s, 0.0056 + 0.0004 * (i >= 5)) for s in (1.0, 1.0 - 0.0016 / q) for a, b in ring]
        kit.mesh("ring", V, [(j, (j + 1) % 48, 48 + (j + 1) % 48, 48 + j) for j in range(48)], line if i > 5 else black, root)
    for _ in range(p.get("holes", 8)):
        x, y = r.gauss(0, R * 0.3), r.gauss(0, R * 0.3)
        vlak(root, "gat", [(x + 0.0075 * math.cos(q) * r.uniform(0.7, 1.5), y + 0.0075 * math.sin(q) * r.uniform(0.7, 1.5)) for q in (0.7 * j for j in range(9))], 0.0068, line if x * x + y * y < (R * 0.5) ** 2 else black)


kit.PROPS.update({f.__name__: f for f in (geweerrek, bonnen, patronen, patroonwand, schietschijf)})
