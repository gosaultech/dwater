# damned_waters/tools/blender/stationshal.py
# Purpose: the hall of Centraal Station, in the same brick and sandstone as its front (centraal.py): shell() lays its floor and its roof on iron
# trusses; "halwand" is one wall of it with its arches: shut shops, dark windows, ways through, and the window a train came in by.
#
# ELI5: the inside of a cake tin made with the same moulds as the outside.
import math
import random


import builders
import kit
from centraal import BAKSTEEN, GOUD, IJZER, STEEN, band, boog, jambs, marks, muur, raam, teeth
from street import Acc, M, lbox, text

PUI = {"color": [0.05, 0.055, 0.05], "rough": 0.45, "metal": 0.4, "noise": 0.4, "grime": 0.9, "streaks": 0.6, "bevel": 0.0}


def shell(spec):
    """Floor and roof; the walls are props, so that each can be looked at alone."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    h, k = spec["height"], spec.get("hal", {})
    builders.box_aabb("floor", (x0 - 1.4, -0.2, z0 - 0.3), (x1 + 1.4, 0.0, z1 + 0.4), builders.material(spec["materials"]["floor"]))
    wood, iron = builders.material(spec["materials"]["ceiling"]), Acc()
    builders.box_aabb("ceiling", (x0 - 0.5, h, z0 - 0.5), (x1 + 0.5, h + 0.2, z1 + 0.5), wood)
    mid, R = (x0 + x1) / 2, (x1 - x0) / 2
    for i in range(1, round((x1 - x0) / 1.5)):                # purlins the long way
        x = x0 + 1.5 * i
        builders.box_aabb("beam", (x - 0.07, h - 0.2, z0), (x + 0.07, h, z1), wood)
    n = round((z1 - z0) / k.get("bay", 6.0))
    for j in range(n + 1):
        z = -(z0 + (z1 - z0) * j / n)
        lo = [(mid - R * math.cos(math.pi * i / 24), h - 3.4 + 2.9 * math.sin(math.pi * i / 24)) for i in range(25)]
        for a, b in zip(lo, lo[1:]):
            iron.rod((a[0], a[1], -z), (b[0], b[1], -z), 0.085, 0.085, 6)
        iron.box((x0, h - 0.46, -z - 0.12), (x1, h - 0.2, -z + 0.12))
        for i in range(2, 23):
            iron.rod((*lo[i], -z), (lo[i][0] + (0.5 if i % 2 else -0.5), h - 0.4, -z), 0.03, 0.03, 5)
    iron.build("hal_spant", builders.material(IJZER), None, smooth=False)


def rolluik(root, a, b, y0, y1, z, r, up=0.0):
    """A roller shutter down in a shopfront, dented where hands and the water beat on it; "up": how far it still stands open, m."""
    lo = y0 + up
    P, step = [], 0.055
    rows, cols = int((y1 - lo) / step), max(8, int((b - a) / 0.16))
    dents = [(r.uniform(a, b), r.uniform(0.4, 1.7), r.uniform(0.15, 0.5), r.uniform(0.02, 0.07)) for _ in range(5)]
    for j in range(rows * 2 + 1):
        y = lo + step * j / 2
        for i in range(cols + 1):
            x = a + (b - a) * i / cols
            q = sum(d * math.exp(-((x - u) ** 2 + (y - v) ** 2) / s / s) for u, v, s, d in dents)
            P.append((x, y, z + (0.014 if j % 2 else 0.0) - q))
    m = cols + 1
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(rows * 2) for i in range(cols)]
    kit.mesh("hal_rolluik", P, F, M({"color": [0.26, 0.27, 0.27], "rough": 0.42, "metal": 0.75, "noise": 0.4, "grime": 1.1, "streaks": 0.9, "rust": 0.35, "silt": 0.8, "bevel": 0.0}), root)
    lbox(root, "hal_lat", (a, lo - 0.07, z - 0.03), (b, lo, z + 0.05), M(PUI))



def winkel(root, a, b, y1, z, r, q):
    """A shop in its arch: iron posts, a sign over it with its name, a shutter, or light behind it."""
    lbox(root, "hal_pui", (a, y1 - 0.72, z - 0.1), (b, y1 - 0.12, z + 0.16), M(PUI))
    for x in (a, b - 0.1):
        lbox(root, "hal_pui", (x, 0.0, z - 0.08), (x + 0.1, y1 - 0.7, z + 0.1), M(PUI))
    if q.get("name"):
        m = builders.emissive("hal_naam%.1f" % q.get("sign", 0.0), tuple(q.get("color", (1.0, 0.8, 0.5))), q["sign"]) if q.get("sign") else M({"color": [0.5, 0.46, 0.38], "rough": 0.5, "grime": 0.8})
        text(root, q["name"], ((a + b) / 2, y1 - 0.53, z + 0.165), q.get("tall", 0.3), m, depth=0.006, yaw=0.0)
    rolluik(root, a + 0.1, b - 0.1, 0.0, y1 - 0.72, z, r, q.get("up", 0.0))
    if q.get("up"):
        lbox(root, "hal_donker", (a, 0.0, z - 2.2), (b, y1, z - 2.1), M({"color": [0.02, 0.018, 0.016], "rough": 0.9}))


def halwand(root, p, w, h, d):
    """One wall, along local x, facing +z. "holes": [{"x": its middle, "w", "sill", "top", "kind"}]; kinds: "winkel" (a shut shop: "name", "up", "sign"),
    "raam" (a dark window; "lit": [room, how bright]), "open" (a way through), "gat" (a window that something came in by).
    "back": how far behind the glass the dark is (little, where the same wall is a house front on its other side)."""
    r = random.Random(p.get("seed", 3))
    st, br, holes, seed = Acc(), Acc(), p.get("holes", []), p.get("seed", 3)
    cut = [(q["x"] - q["w"] / 2, q["x"] + q["w"] / 2, q.get("sill", 0.0), q["top"], True) for q in holes]
    muur(root, -w / 2, w / 2, 0.0, h, 0.0, cut, seed, 0.15, 0.75, "hal_muur")
    for q, (a, b, y0, y1, _) in zip(holes, cut):
        big, ys, kind = b - a > 2.4, y1 - (b - a) / 2, q["kind"]
        boog(st, br, a, b, ys, 0.0, 0.44 if big else 0.3, 2, 0.08)
        jambs(st, a, b, y0, ys, 0.0, 0.4 if big else 0.22, 0.08)
        if y0 > 0.5:
            band(root, a - 0.35, b + 0.35, y0 - 0.26, 0.0, [(-0.3, 0.0), (0.14, 0.02), (0.2, 0.2), (-0.3, 0.27)])
        if kind == "raam":
            raam(root, a, b, y0, y1, -0.5, r, q.get("lit"), bars=3 if big else 2, rows=1.0, broken=q.get("broken", 0.2), back=p.get("back", 1.3))
        elif kind == "winkel":
            raam(root, a, b, ys, y1, -0.4, r, q.get("lit"), bars=4, rows=1.0, broken=0.1) if y1 - ys > 0.4 else None
            winkel(root, a, b, ys + 0.05, -0.36, r, q)
        elif kind == "gat":                                   # what's left of an iron window with a train through it
            bent, R, cx = Acc(), (b - a) / 2, (a + b) / 2
            for i in range(26):
                t = math.pi * i / 25
                x, y = cx - R * math.cos(t), ys + R * math.sin(t)
                k = r.uniform(0.25, 0.9)
                m0 = (x + (cx - x) * 0.18 * k, y - (y - ys) * 0.2 * k - 0.1, 0.3 * k)
                bent.rod((x, y, -0.45), m0, 0.022, 0.02, 5)
                bent.rod(m0, (m0[0] + r.uniform(-0.2, 0.2), m0[1] - r.uniform(0.2, 0.7) * k, m0[2] + r.uniform(0.1, 0.5) * k), 0.02, 0.016, 5)
            bent.build("hal_verbogen", M(IJZER), root, smooth=False)
    # ── what runs along it: a stone foot, two string courses, the teeth under the roof, gilt letters ──
    solid = sorted((a - 0.42, b + 0.42) for a, b, y0, _, _ in cut if y0 < 0.6)
    u = -w / 2
    for a, b in solid + [(w / 2, w / 2)]:
        if a - u > 0.2:
            band(root, u, a, 0.0, 0.0, [(-0.3, 0.0), (0.16, 0.0), (0.16, 0.9), (0.1, 1.02), (-0.3, 1.08)])
        u = max(u, b)
    for y in p.get("bands", [5.4, 9.2]):
        u = -w / 2
        for a, b in sorted((a - 0.4, b + 0.4) for a, b, y0, y1, _ in cut if y0 < y < y1) + [(w / 2, w / 2)]:
            if a - u > 0.1:
                band(root, u, a, y, 0.0, k=0.62)
            u = max(u, b)
    teeth(st, -w / 2, w / 2, h - 0.45, 0.0, 0.62, 0.24, 0.34, 0.26)
    st.build("hal_blokken", M(STEEN), root, smooth=False)
    marks(br.build("hal_strek", M(BAKSTEEN), root, smooth=False), seed + 7, h + 6)
    for q in p.get("words", []):
        text(root, q["text"], (q["x"], q["y"], 0.03), q.get("tall", 0.4), M(GOUD) if not q.get("glow") else builders.emissive("hal_wijs%.1f" % q["glow"], tuple(q.get("color", (1.0, 0.5, 0.1))), q["glow"]), depth=0.02, yaw=0.0)


kit.PROPS.update({"halwand": halwand})
