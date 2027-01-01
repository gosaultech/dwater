# damned_waters/tools/blender/gevel.py
# Purpose: an Amsterdam house front that stands being looked at from across the pavement: old brick that has
# bellied and been patched, its windows set a hand deep in it under arches of brick laid on their sides, box
# frames and sashes with every pane at its own angle, sandstone sills and bands, a cornice on carved brackets
# with its gutter, wall anchors weeping rust, a rainwater pipe with its hopper, a stone stoop with iron rails,
# ivy, a sheet somebody hung out; and on all of it what three centuries of rain and one night of water left.
#   an outdoor facade with "fine": {...} (street.py's keys otherwise): "stone": bands and blocks of sandstone,
#   "arch": "flat" | "segment", "pipe": the sides it has a rainwater pipe ("l", "r"), "anchors", "ivy": [u0, u1, top],
#   "sheet": {"u", "v", "text"}, "stoop": {...}, "shutters", "drawn": how many curtains are, "hoist"
#
# ELI5: indoors this game is made of joinery. This is the same carpenter and the same mason, sent outside.
import math
import random

import bpy
import numpy as np
from mathutils import noise

import builders
import combino
import kit
import manor
import manor_mats
import street
from manor_mats import Net

BACK = -0.3                  # the wall's inside face
SET = -0.115                 # how deep the window frames stand in it
STONE = {"manor": "hardsteen"}
PAINT = {"color": [0.34, 0.32, 0.265], "rough": 0.42, "noise": 0.5, "grime": 1.1, "streaks": 0.7, "silt": 0.5, "bevel": 0.002, "manor": "paint"}
IRON = {"color": [0.022, 0.02, 0.019], "rough": 0.6, "metal": 0.7, "noise": 0.5, "rust": 0.55, "grime": 0.6, "bevel": 0.001}
at = lambda u, v, w: (u, v, w)


# ── What it's made of ────────────────────────────────────────────────────────────
def gevelsteen(n, out, k):
    """Old brick. The mesh says where things have happened to it ("marks": red, soot and rain; green, damp and
    algae; blue, mended in another brick; alpha, bleached with salt)."""
    a = n.node("ShaderNodeAttribute", attribute_name="marks")
    sep = n.node("ShaderNodeSeparateColor")
    n.nt.links.new(a.outputs["Color"], sep.inputs[0])
    soot, damp, mend, salt = sep.outputs[0], sep.outputs[1], sep.outputs[2], a.outputs["Alpha"]
    col, rough, nor = n.scan(k.get("ph", "medieval_red_brick"), k.get("scale", 1.0))
    t = k.get("tint", [0.62, 0.56, 0.52])
    col = n.mix(col, t, 1.0, "MULTIPLY")
    other, _, _ = n.scan(k.get("mend", "red_bricks_04"), 1.0)
    col = n.mix(col, n.mix(other, [v * 0.72 for v in t], 1.0, "MULTIPLY"), n.ss(mend, 0.45, 0.55))
    tone = n.add(0.72, n.mul(n.noise(0.33, 4.0), 0.6))                       # fired in many kilns, washed by many winters
    g = n.node("ShaderNodeCombineColor")
    for i, q in enumerate((1.0, 0.985, 0.96)):
        n.put(n.mul(tone, q), g.inputs[i])
    col = n.mix(col, g.outputs[0], 1.0, "MULTIPLY")
    runs = n.noise(9.0, 7.0, stretch=(1, 1, 0.045), rough=0.62)
    black = n.math("MULTIPLY", soot, n.add(0.3, n.mul(n.ss(runs, 0.34, 0.6), 1.1)), True)
    col = n.mix(col, (0.12, 0.105, 0.095), n.mul(black, 0.95), "MULTIPLY")
    bloom = n.mul(salt, n.ss(n.noise(7.0, 8.0, rough=0.66), 0.46, 0.66))
    col = n.mix(col, (0.3, 0.285, 0.255), n.mul(bloom, 0.6))
    wetness = n.mul(damp, n.ss(n.noise(3.0, 6.0, stretch=(1, 1, 0.3)), 0.25, 0.6))
    col = n.mix(col, (0.3, 0.28, 0.24), n.mul(damp, 0.75), "MULTIPLY")
    col = n.mix(col, n.mix((0.018, 0.03, 0.012), (0.045, 0.06, 0.02), n.noise(24.0, 5.0)), n.mul(wetness, n.ss(n.noise(13.0, 7.0, rough=0.65), 0.45, 0.62)))
    f = manor_mats._flood()
    shine = 0.0
    if f > 0:
        for top, thick, dark in ((f, 0.05, 0.9), (f - 0.17, 0.02, 0.5), (f - 0.33, 0.03, 0.45)):    # where it stood, and where it paused on its way down
            w = n.wicked(5)
            band = n.mul(n.ss(w, top - thick, top - thick * 0.3), n.ss(w, top + 0.012, top))
            col = n.mix(col, (0.02, 0.017, 0.012), n.mul(band, n.mul(dark, n.ss(n.noise(4.0, 5.0), 0.3, 0.6))))
        shine = n.flooded(f + 0.25, 0.3, 0.2)
        col = n.mix(col, (0.52, 0.47, 0.4), shine, "MULTIPLY")
    rough = n.mul(rough if rough is not None else 0.85, n.sub(0.92, n.add(n.mul(shine, 0.42), n.mul(wetness, 0.3))))
    h = n.add(n.mul(n.grey(col), 0.0), n.mul(n.noise(55.0, 5.0), 0.4))
    normal = n.bump(h, 0.22, 0.002, n.normal(nor, k.get("bump", 1.9)))
    return n.shader(out, col, rough, normal, **{"Specular IOR Level": 0.45})


def hardsteen(n, out, k):
    """Sandstone and bluestone out of doors: gone grey, black where the rain never washes it and pale where it
    always does, its arrises rubbed round."""
    c = k.get("color", [0.3, 0.27, 0.215])
    lay = n.noise(2.2, 8.0, stretch=(1, 1, 3.5), rough=0.6)
    col = n.mix([v * 0.55 for v in c], [v * 1.25 for v in c], n.ss(lay, 0.3, 0.7))
    up = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(n.N, up.inputs[0])
    under = n.ss(up.outputs["Z"], 0.25, -0.3)
    crust = n.mul(n.add(0.3, n.mul(under, 0.7)), n.ss(n.noise(5.0, 8.0, stretch=(1, 1, 0.35), rough=0.66), 0.42, 0.62))
    col = n.mix(col, (0.028, 0.025, 0.022), n.mul(crust, 0.9))
    col = n.mix(col, [min(1, v * 1.7) for v in c], n.mul(n.edges(0.008), 0.35))
    moss = n.mul(n.ss(up.outputs["Z"], 0.3, 0.8), n.ss(n.noise(19.0, 6.0), 0.52, 0.66))
    col = n.mix(col, (0.035, 0.05, 0.016), n.mul(moss, 0.7))
    f, wet = manor_mats._flood(), 0.0
    if f > 0:
        wet = n.flooded(f + 0.1, 0.12, 0.08)
        col = n.mix(col, (0.4, 0.36, 0.29), wet, "MULTIPLY")
    pits = n.add(n.mul(n.noise(140.0, 4.0), 0.4), n.mul(n.noise(17.0, 7.0), 0.8))
    return n.shader(out, col, n.sub(0.82, n.mul(wet, 0.42)), n.bump(pits, 0.4, 0.004), **{"Specular IOR Level": 0.4})


def zink(n, out, k):
    """Zinc and lead: dull, blotched white, folded by hand."""
    b = n.noise(6.0, 7.0, rough=0.64)
    col = n.mix((0.09, 0.095, 0.1), (0.25, 0.26, 0.265), n.ss(b, 0.35, 0.7))
    col = n.mix(col, (0.03, 0.028, 0.026), n.mul(n.ss(n.noise(11.0, 5.0, stretch=(1, 1, 0.08)), 0.55, 0.7), 0.7))
    return n.shader(out, col, n.add(0.42, n.mul(b, 0.3)), n.bump(n.noise(5.0, 4.0), 0.3, 0.01), 0.75)


def leafgreen(n, out, k):
    a = n.node("ShaderNodeAttribute", attribute_name="tone")
    s = n.node("ShaderNodeSeparateColor")
    n.nt.links.new(a.outputs["Color"], s.inputs[0])
    col = n.mix((0.009, 0.02, 0.007), (0.05, 0.075, 0.018), s.outputs[0])
    col = n.mix(col, (0.12, 0.045, 0.012), n.ss(s.outputs[1], 0.86, 0.94))      # (one in a dozen has turned)
    return n.shader(out, col, 0.58, None, **{"Specular IOR Level": 0.25})


manor_mats.RECIPES.update(gevelsteen=gevelsteen, hardsteen=hardsteen, zink=zink, leafgreen=leafgreen)
manor_mats.WEAR.update(gevelsteen={"bevel": 0.0, "silt": 0.35, "grime": 0.0}, hardsteen={"bevel": 0.006, "silt": 0.45, "grime": 0.0}, zink={"bevel": 0.0, "silt": 0.0, "grime": 0.3}, leafgreen={"bevel": 0.0, "silt": 0.0, "grime": 0.0})


# ── The wall ─────────────────────────────────────────────────────────────────────
OFF = [0.0]                  # how far out the face stands (over a house the game walks in, clear of its rooms' own walls)


def belly(u, v, seed):
    """How far an old wall leans out of true at a spot (m)."""
    return OFF[0] + 0.026 * noise.noise((u * 0.32 + seed, v * 0.22, 3.0)) + 0.009 * noise.noise((u * 1.3 + seed, v * 1.1, 8.0))


def lines(a, b, step, cuts):
    q = sorted({round(c, 4) for c in cuts if a < c < b} | {a, b})
    out = []
    for x0, x1 in zip(q, q[1:]):
        n = max(1, round((x1 - x0) / step))
        out += [x0 + (x1 - x0) * i / n for i in range(n)]
    return out + [b]


def wall(root, W, H, holes, seed, m, sills=(), leaks=(), eaves=None, rust=()):
    """The brick, a fine net of it so it can belly and be marked, cut round its openings, with their reveals."""
    r = random.Random(seed)
    us = lines(0.0, W, 0.075, [q for h in holes for q in h[:2]])
    vs = lines(0.0, H, 0.075, [q for h in holes for q in h[2:4]])
    nu, nv = len(us), len(vs)
    P = [(u, v, belly(u, v, seed)) for v in vs for u in us]
    solid = lambda u, v: not any(h[0] < u < h[1] and h[2] < v < h[3] for h in holes)
    F = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)
         if solid((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2)]
    n0 = len(P)
    for h in holes:                      # the reveals, back to the frame
        a, b, c, d = h[:4]
        ring = [(a, v) for v in vs if c <= v <= d] + [(u, d) for u in us if a < u < b] + [(b, v) for v in reversed(vs) if c <= v <= d]
        k = len(P)
        for u, v in ring:
            P += [(u, v, belly(u, v, seed)), (u, v, h[4] if len(h) > 4 else BACK)]
        F += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(len(ring) - 1)]
    ob = kit.mesh("gevel", P, F, builders.material(m), root, smooth=True)
    ob.data.set_sharp_from_angle(angle=math.radians(35))
    Q = np.array(P)
    u, v = Q[:, 0], Q[:, 1]
    M = np.zeros((len(P), 4), np.float32)
    wob = np.array([noise.noise((a * 0.9 + seed, b * 0.35, 1.0)) for a, b in Q[:, :2]])
    for a, b, c in sills:                # the rain comes off a sill at its two ends
        below = np.clip(c - v, 0, None)
        long_ = 1.5 + 1.6 * r.random()
        fall = np.where(v < c, np.exp(-below / long_), 0)
        ends = np.exp(-((u - a) / 0.12) ** 2) + np.exp(-((u - b) / 0.12) ** 2)
        mid = ((u > a) & (u < b)) * 0.62
        M[:, 0] = np.maximum(M[:, 0], fall * np.clip(ends * r.uniform(0.9, 1.3) + mid, 0, 1))
    if eaves:                            # soot under the cornice, where nothing washes it
        M[:, 0] = np.maximum(M[:, 0], np.clip(1 - (eaves - v) / (1.7 + 1.2 * wob), 0, 1))
    M[:, 0] = np.maximum(M[:, 0], np.clip(0.34 + 0.9 * wob, 0, 0.75))          # and simply three hundred years of chimneys
    for a, top in leaks:                 # beside a pipe that has let go at a joint
        M[:, 1] = np.maximum(M[:, 1], np.exp(-np.abs(u - a) / (0.16 + 0.1 * np.clip(top - v, 0, 3))) * (v < top) * np.clip(1 - (top - v) / 5.0, 0.25, 1))
    for a, b in rust:
        M[:, 0] = np.maximum(M[:, 0], np.exp(-((u - a) / 0.05) ** 2) * (v < b) * np.exp(-np.clip(b - v, 0, None) / 0.5) * 0.9)
    M[:, 1] = np.maximum(M[:, 1], np.clip(1 - (v - 0.55 + 0.5 * wob) / 0.9, 0, 1) * 0.8)                  # rising damp
    for _ in range(max(1, int(W * H / 34))):       # patches, let in by later hands
        a, c = r.uniform(0, W), r.uniform(0.6, H)
        w, h = r.uniform(0.25, 0.9), r.uniform(0.2, 1.3)
        M[(np.abs(u - a) < w / 2) & (np.abs(v - c) < h / 2), 2] = 1.0
    M[:, 3] = np.clip(np.array([noise.noise((a * 0.45 + 40, b * 0.3 + seed, 5.0)) for a, b in Q[:, :2]]) * 2.2 - 0.25, 0, 1)
    at_ = ob.data.color_attributes.new("marks", "FLOAT_COLOR", "POINT")
    at_.data.foreach_set("color", M.ravel())
    return ob


def bricks_on_edge(root, u0, u1, v, kind, seed, m, tall=0.215, seed0=0.0):
    """The arch over a window: bricks stood on their ends, fanning from the middle; flat, or a low segment."""
    r = random.Random(seed)
    n = max(5, round((u1 - u0) / 0.068))
    mid, half, rise = (u0 + u1) / 2, (u1 - u0) / 2, (0.0 if kind == "flat" else 0.1 * (u1 - u0))
    V, F = [], []
    for i in range(n):
        s = (i + 0.5) / n * 2 - 1
        ang = s * (0.24 if kind == "flat" else 0.42)
        cx, cy = mid + s * half, v + (rise * (1 - s * s))
        face = belly(mid, v + 0.1, seed0)
        w2, out, h = (u1 - u0) / n / 2 - 0.0045, 0.006 + r.uniform(-0.004, 0.007), tall + r.uniform(-0.006, 0.006)
        ax, ay = math.sin(ang), math.cos(ang)
        k = len(V)
        for d in (0.004, 0.0):                      # its face a hair smaller than its body: a worn edge
            for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                y, x = (h - d if b else d), a * (w2 * (1 + 0.16 * b * (kind == "flat")) - d)
                V.append((cx + ax * y + ay * x, cy + ay * y - ax * x, face + (out if d else out - 0.006)))
        F += [(k, k + 1, k + 2, k + 3)] + [(k + 4 + a, k + 4 + (a + 1) % 4, k + (a + 1) % 4, k + a) for a in range(4)]
    k = len(V)                                      # the bed of mortar behind them
    V += [(u0 - 0.06, v, face + 0.001), (u1 + 0.06, v, face + 0.001), (u1 + 0.09, v + tall + rise * 0.4, face + 0.001), (u0 - 0.09, v + tall + rise * 0.4, face + 0.001)]
    ob = kit.mesh("rollaag", V, F, builders.material(m), root, smooth=False)
    mk = ob.data.color_attributes.new("marks", "FLOAT_COLOR", "POINT")
    tone = [x for i in range(n) for x in [r.uniform(0.0, 0.5), 0.0, 0.0, r.random() * 0.3] * 8] + [0.6, 0, 0, 0] * 4
    mk.data.foreach_set("color", tone)
    kit.mesh("bed", V[k:], [(0, 1, 2, 3)], builders.material({"color": [0.075, 0.068, 0.058], "rough": 0.95, "noise": 0.5, "bevel": 0.0}), root)
    return rise


def sill(root, u0, u1, v, m, out=0.07, tall=0.1):
    o = 0.075
    manor.run(at, u0 - o, u1 + o, v, [(BACK + 0.12, 0.022), (out - 0.012, 0.0), (out, -0.012), (out, -tall + 0.02), (out - 0.014, -tall + 0.014), (out - 0.02, -tall), (BACK + 0.12, -tall)], m, "dorpel", root)


# ── The windows ──────────────────────────────────────────────────────────────────
BAR = [(-0.022, -0.011), (-0.006, -0.011), (0.0, -0.005), (0.0, 0.005), (-0.006, 0.011), (-0.022, 0.011)]
FRAME = [(0.0, SET), (0.0, SET + 0.018), (0.01, SET + 0.026), (0.03, SET + 0.026), (0.036, SET + 0.014), (0.05, SET + 0.012), (0.085, SET + 0.012), (0.09, SET - 0.03), (0.09, SET - 0.09)]


def pane(verts, r):
    """One pane, let in by hand: never quite in the plane of the next, so a street mirrored in a window is broken up."""
    a, b = r.gauss(0, 0.0035), r.gauss(0, 0.0035)
    return [(x, y, z + s * a + t * b) for (x, y, z), (s, t) in zip(verts, ((-1, -1), (1, -1), (1, 1), (-1, 1)))]


def window(root, u0, u1, v0, v1, r, white, glass, broken=0.0, lit=None, drawn=0.6, cols=2, bars=(2, 2), up=0.0):
    """A sliding window: box frame, an upper light fixed and a lower one that slides behind it, bars, panes, and a
    room with its curtains behind. broken: how likely each pane is out; up: how far the lower light was pushed up."""
    manor.rings(at, u0, u1, v0, v1, FRAME, white, "kozijn", root, cap=False)
    a, b, lo, hi = u0 + 0.09, u1 - 0.09, v0 + 0.085, v1 - 0.09
    mid = lo + (hi - lo) * 0.52
    G, shards = [], []
    for y0, y1, z, nb in ((mid - 0.02, hi, SET - 0.035, bars[0]), (lo + up, mid + 0.02 + up, SET - 0.075, bars[1])):
        manor.rings(at, a, b, y0, y1, [(0.0, z - 0.032), (0.0, z), (0.036, z), (0.044, z - 0.008), (0.044, z - 0.032)], white, "raam", root, cap=False)
        x0, x1, w0, w1 = a + 0.044, b - 0.044, y0 + 0.044, y1 - 0.044
        for i in range(1, cols):
            manor.post(lambda u, v, w: at(u, v, w + z), x0 + (x1 - x0) * i / cols, w0, w1, BAR, white, "roede", root)
        for j in range(1, nb):
            manor.run(lambda u, v, w: at(u, v, w + z), x0, x1, w0 + (w1 - w0) * j / nb, BAR, white, "roede", root)
        for i in range(cols):
            for j in range(nb):
                p0, p1 = x0 + (x1 - x0) * i / cols, x0 + (x1 - x0) * (i + 1) / cols
                q0, q1 = w0 + (w1 - w0) * j / nb, w0 + (w1 - w0) * (j + 1) / nb
                if r.random() < broken:      # what's left of it in its putty
                    for _ in range(r.randint(2, 5)):
                        s = r.choice("lrtb")
                        t = r.uniform(0.1, 0.9)
                        ln, wd = r.uniform(0.04, 0.3) * min(p1 - p0, q1 - q0) * 1.6, r.uniform(0.02, 0.07)
                        if s in "lr":
                            x, d, y = (p0, 1, q0 + (q1 - q0) * t) if s == "l" else (p1, -1, q0 + (q1 - q0) * t)
                            shards.append([(x, y - wd, z - 0.016), (x, y + wd, z - 0.016), (x + d * ln, y + r.uniform(-wd, wd), z - 0.016)])
                        else:
                            y, d, x = (q0, 1, p0 + (p1 - p0) * t) if s == "b" else (q1, -1, p0 + (p1 - p0) * t)
                            shards.append([(x - wd, y, z - 0.016), (x + wd, y, z - 0.016), (x + r.uniform(-wd, wd), y + d * ln, z - 0.016)])
                else:
                    G.append(pane([(p0, q0, z - 0.016), (p1, q0, z - 0.016), (p1, q1, z - 0.016), (p0, q1, z - 0.016)], r))
    if G:
        kit.mesh("ruiten", [q for g in G for q in g], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(len(G))], glass, root)
    if shards:
        kit.mesh("scherven", [q for g in shards for q in g], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(shards))], glass, root)
    behind(root, u0, u1, v0, v1, r, lit, drawn)


CLOTHS = ([0.2, 0.18, 0.145], [0.16, 0.025, 0.02], [0.05, 0.065, 0.05], [0.17, 0.12, 0.05], [0.1, 0.1, 0.105], [0.24, 0.22, 0.19])


def curtain(root, u0, u1, v0, v1, w, color, r, lace=False):
    """Cloth on its rail, in the folds it falls into."""
    n = max(10, int((u1 - u0) / 0.012))
    f, ph = r.uniform(34, 52), r.uniform(0, 6)
    V = [(u0 + (u1 - u0) * i / n, v, w + (0.022 + 0.012 * (1 - t)) * math.sin(f * (u0 + (u1 - u0) * i / n) + ph + 0.6 * math.sin(9 * i / n) * (1 - t)))
         for t, v in ((1.0, v1), (0.5, (v0 + v1) / 2), (0.0, v0)) for i in range(n + 1)]
    c = n + 1
    kit.mesh("gordijn", V, [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(2) for i in range(n)],
             builders.material({"ph": "rough_linen", "mono": 1.0, "tint": color, "bevel": 0.0}), root, smooth=True)


def behind(root, u0, u1, v0, v1, r, lit, drawn):
    """The room behind a window: its curtains, its ceiling, and either a lamp or the dark. (lit: (room, strength), or (colour, strength).)"""
    z = BACK - 0.05
    if r.random() < drawn:
        c, w = r.choice(CLOTHS), (u1 - u0)
        k = r.choice((0.2, 0.3, 0.5, 0.5))
        curtain(root, u0 - 0.04, u0 + w * k, v0 - 0.02, v1, z - 0.06, c, r)
        curtain(root, u1 - w * r.choice((0.18, 0.3, k)), u1 + 0.04, v0 - 0.02, v1, z - 0.06, c, r)
    deep = 2.6
    if lit:
        if isinstance(lit[0], (list, tuple)):              # (a colour: a club's window, blind down, its lamps behind it)
            kit.mesh("gloeiraam", [(u0 - 0.1, v0 - 0.1, z - 0.12), (u1 + 0.1, v0 - 0.1, z - 0.12), (u1 + 0.1, v1 + 0.1, z - 0.12), (u0 - 0.1, v1 + 0.1, z - 0.12)], [(0, 1, 2, 3)],
                     builders.emissive("raam_%d_%d_%d" % tuple(int(99 * q) for q in lit[0]), tuple(lit[0]), lit[1]), root)
            return
        street.room_card(root, u0 - 0.5, u1 + 0.5, v0 - 0.4, v1 + 0.3, -deep, lit[0], lit[1], r, shell=BACK)
        return
    dark = builders.material({"color": [0.035, 0.03, 0.026], "rough": 0.95, "noise": 0.4, "bevel": 0.0})
    a, b, c, d, e = u0 - 0.6, u1 + 0.6, v0 - 0.55, v1 + 0.35, -deep
    kit.mesh("kamer", [(a, c, e), (b, c, e), (b, d, e), (a, d, e), (a, c, BACK), (b, c, BACK), (b, d, BACK), (a, d, BACK)],
             [(0, 1, 2, 3), (4, 0, 3, 7), (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)], dark, root)


# ── What hangs on it ─────────────────────────────────────────────────────────────
def cornice(root, W, H, white, r):
    """A lijstgevel's crown: an architrave, a frieze with its brackets, teeth, the overhang, the gutter behind it."""
    lead = builders.material({"manor": "zink"})
    prof = [(-0.2, 0.0), (0.03, 0.0), (0.03, 0.09), (0.045, 0.1), (0.045, 0.19), (0.06, 0.2), (0.072, 0.215), (0.072, 0.235), (0.035, 0.25), (0.035, 0.62), (0.06, 0.64), (0.09, 0.67), (0.09, 0.72),
            (0.36, 0.735), (0.38, 0.72), (0.38, 0.84), (0.4, 0.85), (0.415, 0.88), (0.45, 0.935), (0.475, 0.95), (0.475, 0.985), (-0.2, 0.985)]
    manor.run(at, -0.02, W + 0.02, H, prof, white, "kroonlijst", root)
    manor.run(at, -0.03, W + 0.03, H + 0.985, [(-0.2, 0.0), (0.485, 0.0), (0.492, 0.012), (0.485, 0.03), (0.2, 0.05), (-0.2, 0.09)], lead, "goot", root)
    n = max(3, round(W / 0.95))
    S = [(0.0, 0.0), (0.035, 0.012), (0.05, 0.04), (0.036, 0.075), (0.03, 0.12), (0.05, 0.18), (0.1, 0.235), (0.165, 0.27), (0.2, 0.3), (0.215, 0.35), (0.19, 0.39), (0.0, 0.39)]   # a bracket's profile: (out, up)
    V, F = [], []
    for i in range(n + 1):
        u = 0.16 + (W - 0.32) * i / n
        for grow, w2 in ((0.0, 0.062), (0.012, 0.044)):       # the bracket, and a raised leaf down its face
            k = len(V)
            V += [(u + s * w2, H + 0.262 + y, 0.034 + x + grow * (x > 0)) for s in (-1, 1) for x, y in S]
            m = len(S)
            F += [tuple(k + j for j in range(m)), tuple(k + 2 * m - 1 - j for j in range(m))] + [(k + j, k + (j + 1) % m, k + m + (j + 1) % m, k + m + j) for j in range(m)]
    manor.fab("consoles", V, F, white, root, 30)
    V, F = [], []
    d = 0.105
    for i in range(int(W / d)):                               # the teeth; here and there one has dropped out
        if r.random() < 0.06:
            continue
        u, k = 0.03 + i * d, len(V)
        V += [(u + x, H + 0.665 + y, z) for x in (0, 0.062) for y in (0, 0.062) for z in (0.085, 0.135)]
        F += [tuple(k + q for q in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    manor.fab("tandlijst", V, F, white, root, 20)


def pipe(root, u, H, r, gone=None):
    """A rainwater pipe down the join of two houses: a hopper under the gutter, a bracket to each length, a cast
    foot; "gone": the length that has let go and swung out."""
    z = builders.material({"manor": "zink"})
    iron = builders.material(IRON)
    kit.lathe(root, "vergaarbak", [(0.05, -0.02), (0.052, 0.05), (0.09, 0.1), (0.12, 0.13), (0.125, 0.25), (0.135, 0.255), (0.135, 0.28), (0.118, 0.28), (0.1, 0.2), (0.0, 0.2)], z, (u, H - 0.32, 0.13), 20)
    y, i = H - 0.32, 0
    while y > 1.2:
        L = min(1.9, y - 1.15)
        swing = 0.22 if i == gone else 0.0
        manor.tube([(u, y, 0.13), (u + swing * 0.2, y - L * 0.5, 0.13 + swing * 0.45), (u + swing * 0.6, y - L + 0.03, 0.13 + swing)], 0.045, z, 14, "regenpijp").parent = root
        kit.lathe(root, "mof", [(0.045, 0.0), (0.054, 0.005), (0.054, 0.06), (0.045, 0.07)], z, (u, y - 0.07, 0.13), 16)
        manor.tube([(u - 0.075, y - 0.2, 0.0), (u - 0.06, y - 0.2, 0.13), (u, y - 0.2, 0.19), (u + 0.06, y - 0.2, 0.13), (u + 0.075, y - 0.2, 0.0)], 0.007, iron, 6, "beugel").parent = root
        y -= L
        i += 1
    kit.lathe(root, "standpijp", [(0.06, 0.0), (0.058, 1.05), (0.072, 1.06), (0.072, 1.16), (0.058, 1.17)], iron, (u, 0.0, 0.13), 18)


def anchor(root, u, v, r):
    """A muuranker: the iron that ties the floor to the wall, a bar with its ends curled."""
    s, L = r.choice((-1, 1)), 0.3
    pts = [(u + 0.055 * math.sin(t) * s, v + L + 0.055 * (1 - math.cos(t)) - 0.0, 0.03) for t in [q * 0.5 for q in range(9)]][::-1]
    pts += [(u, v + L * (1 - q / 6), 0.03) for q in range(1, 12)] + [(u - 0.055 * math.sin(t) * s, v - L * 0.83 - 0.055 * (1 - math.cos(t)), 0.03) for t in [q * 0.5 for q in range(9)]]
    manor.tube(pts, 0.013, builders.material(IRON), 8, "muuranker").parent = root
    kit.soft(root, "anker_spie", (u, v, 0.026), (0.075, 0.034, 0.03), builders.material(IRON), 0.004, 2)


def ivy(root, u0, u1, top, seed, seeds=16, leaves=5200, edge=(0.06, 99.0)):
    """Ivy up a wall: stems that climb and fork, leaves on them thick at the foot and thin at the reach."""
    r = random.Random(seed)
    stems = street.Acc()
    spots = []
    for _ in range(seeds):
        u, v, a = r.uniform(u0, u1), 0.0, math.pi / 2 + r.gauss(0, 0.2)
        reach, rad = top * r.uniform(0.45, 1.0), r.uniform(0.007, 0.016)
        while v < reach and rad > 0.0016:
            a += r.gauss(0, 0.22) + (math.pi / 2 - a) * 0.12
            if not edge[0] < u + 0.2 * math.cos(a) < edge[1]:
                a = math.pi - a
            q = (u + 0.13 * math.cos(a), v + 0.13 * math.sin(a))
            stems.rod((u, v, 0.012), (q[0], q[1], 0.012), rad, rad * 0.985, 5)
            spots += [(u, v, 1 - v / reach)] * 2
            if r.random() < 0.13:
                b, uu, vv = a + r.choice((-1, 1)) * r.uniform(0.5, 1.1), *q
                for _ in range(r.randint(4, 15)):
                    b += r.gauss(0, 0.25)
                    w = (uu + 0.1 * math.cos(b), vv + 0.1 * math.sin(b))
                    stems.rod((uu, vv, 0.012), (w[0], w[1], 0.012), rad * 0.45, rad * 0.4, 4)
                    spots.append((uu, vv, 0.6))
                    uu, vv = w
            u, v = q
            rad *= 0.988
    stems.build("klimop_stam", builders.material({"color": [0.05, 0.04, 0.03], "rough": 0.9, "noise": 0.5, "bevel": 0.0}), root)
    shape = [(0, 0), (0.42, 0.05), (0.3, 0.3), (0.5, 0.52), (0.2, 0.62), (0, 1.0), (-0.2, 0.62), (-0.5, 0.52), (-0.3, 0.3), (-0.42, 0.05)]
    V, F, C = [], [], []
    for _ in range(leaves):
        u, v, thick = r.choice(spots)
        if r.random() > 0.25 + 0.75 * thick:
            continue
        x, y, s = min(edge[1], max(edge[0], u + r.gauss(0, 0.08))), v + r.gauss(0, 0.07), r.uniform(0.04, 0.095)
        turn, tilt, lift = r.uniform(-1.2, 1.2) + math.pi, r.uniform(0.1, 0.75), r.uniform(0.02, 0.11)
        ca, sa = math.cos(turn), math.sin(turn)
        k, tone = len(V), (r.random(), r.random(), 0, 1)
        for a, b in shape:
            p, q = a * s, b * s
            V.append((x + p * ca - q * sa, y + p * sa + q * ca, lift + q * math.sin(tilt) * 0.6 - abs(a) * s * 0.35))
        F += [(k, k + 1, k + 2), (k, k + 2, k + 5), (k + 2, k + 3, k + 4), (k + 2, k + 4, k + 5), (k, k + 5, k + 8), (k + 5, k + 6, k + 8), (k + 6, k + 7, k + 8), (k, k + 8, k + 9)]
        C += tone * len(shape)
    ob = kit.mesh("klimop", V, F, builders.material({"manor": "leafgreen"}), root)
    a = ob.data.color_attributes.new("tone", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", C)


def sheet(root, u, v, words, r, w=1.75, h=1.25):
    """A bed sheet hung out of a window with what they needed painted on it, soaked, one corner loose."""
    n, k = 46, 34
    V = []
    for j in range(k + 1):
        t = j / k
        for i in range(n + 1):
            s = i / n
            drop = 0.05 * math.sin(math.pi * s) * (1 - t) + (0.16 * (1 - s) ** 3) * (1 - t) ** 0.5
            fold = 0.022 * math.sin(s * 23 + 2.2 * noise.noise((s * 3, t * 1.4, 2.0))) * (0.35 + 0.65 * t) + 0.035 * noise.noise((s * 2.2, t * 2.0, 7.0))
            V.append((u + (s - 0.5) * w * (1 - 0.05 * t), v - t * h - drop, 0.075 + fold))
    c = n + 1
    ob = kit.mesh("laken", V, [(j * c + i, (j + 1) * c + i, (j + 1) * c + i + 1, j * c + i + 1) for j in range(k) for i in range(n)], builders.material({"manor": "laken", "text": words}), root, smooth=True)
    uv = ob.data.uv_layers[0].data
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            q = ob.data.loops[li].vertex_index
            uv[li].uv = ((q % c) / n, 1 - (q // c) / k)
    rope = builders.material({"color": [0.2, 0.17, 0.12], "rough": 0.9, "noise": 0.6, "bevel": 0.0})
    for s in (-1, 1):
        manor.tube([(u + s * w / 2, v - (0.16 if s < 0 else 0), 0.07), (u + s * (w / 2 - 0.12), v + 0.16, 0.05), (u + s * (w / 2 - 0.25), v + 0.42, -0.1)], 0.006, rope, 6, "touw").parent = root


def laken(n, out, k):
    """Old cotton, wet through, grey at the hem, the paint run."""
    f = manor_mats.ART / f"laken_{sum(ord(c) * (i + 7) for i, c in enumerate(k['text']))}.png"
    if not f.exists():
        raise FileNotFoundError(f"{f}: paint it first (python3 tools/art/laken.py)")
    ink = n.grey(n.image(f, n.uv(), False, ext="EXTEND"))
    ink = n.mul(n.ss(n.add(ink, n.mul(n.sub(n.noise(30.0, 6.0), 0.5), 0.5)), 0.35, 0.65), 0.9)
    uv = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(n.uv(), uv.inputs[0])
    hem = n.ss(n.add(uv.outputs["Y"], n.mul(n.sub(n.noise(2.0, 6.0), 0.5), 0.5)), 0.5, 0.0)
    col = n.mix((0.34, 0.325, 0.28), (0.2, 0.17, 0.115), n.ss(n.noise(3.0, 7.0), 0.4, 0.7))
    col = n.mix(col, (0.09, 0.07, 0.045), n.mul(hem, 0.85))
    col = n.mix(col, (0.16, 0.012, 0.008), ink)
    return n.shader(out, col, 0.72, n.bump(n.noise(260.0, 2.0), 0.15, 0.001), **{"Sheen Weight": 0.2})


manor_mats.RECIPES["laken"] = laken
manor_mats.WEAR["laken"] = {"bevel": 0.0, "silt": 0.0, "grime": 0.0}


# ── The door ─────────────────────────────────────────────────────────────────────
def front_door(root, door, white, stone, glass, r, color=None, open_=0.0):
    """A panelled front door in a wooden portal: pilasters, a frieze and a small cornice, a light over it with a
    wrought tree of life in it, its brass, its number. open_: how far it was left standing (degrees)."""
    a, b, c, d = door[:4]
    leaf = builders.material({"manor": "paint", "color": color or [0.012, 0.028, 0.022], "rough": 0.22, "noise": 0.4, "grime": 0.6, "streaks": 0.5, "silt": 0.7, "bevel": 0.002})
    brass = builders.material({"color": [0.4, 0.27, 0.09], "rough": 0.32, "metal": 1.0, "noise": 0.4, "bevel": 0.0})
    iron = builders.material(IRON)
    for s, x in ((-1, a), (1, b)):                            # a pilaster each side: base, fluted shaft, capital
        cx = x + s * 0.11
        kit.soft(root, "basement", (cx, c + 0.16, 0.03), (0.25, 0.32, 0.18), stone, 0.012, 3)
        kit.soft(root, "schacht", (cx, (c + d) / 2 + 0.16, 0.01), (0.19, d - c - 0.32, 0.12), white, 0.006, 2)
        for q in (-0.05, 0.0, 0.05):
            manor.tube([(cx + q, c + 0.42, 0.073), (cx + q, d - 0.16, 0.073)], 0.013, white, 8, "canneluur").parent = root
        for y, w, t in ((d - 0.02, 0.23, 0.05), (d + 0.03, 0.26, 0.045), (c + 0.35, 0.225, 0.05)):
            kit.soft(root, "kapiteel", (cx, y, 0.03), (w, t, 0.17), white, 0.014, 3)
    manor.run(at, a - 0.26, b + 0.26, d + 0.05, [(-0.05, 0.0), (0.07, 0.0), (0.07, 0.06), (0.085, 0.07), (0.085, 0.1), (0.05, 0.11), (0.05, 0.3), (0.08, 0.32), (0.1, 0.35), (0.2, 0.36), (0.21, 0.35), (0.21, 0.4), (0.235, 0.43), (0.26, 0.47), (0.26, 0.49), (-0.05, 0.53)], white, "hoofdgestel", root)
    y = c + (d - c) * 0.8                                     # the leaf below, the light above
    manor.rings(at, a, b, c, d, [(0.0, 0.0), (0.0, -0.1), (0.012, -0.105), (0.05, -0.105), (0.055, -0.2)], white, "deurkozijn", root, cap=False, sides="lrt")
    manor.run(at, a + 0.05, b - 0.05, y, [(-0.2, -0.05), (-0.1, -0.05), (-0.085, -0.03), (-0.07, 0.0), (-0.07, 0.03), (-0.1, 0.05), (-0.2, 0.05)], white, "tussendorpel", root)
    hinge = builders.empty_at("deur", (0, 0, 0), 0)
    hinge.parent, hinge.location, hinge.rotation_euler = root, builders.g2b((a + 0.05, 0, -0.15)), (0, 0, math.radians(open_))
    w = b - a - 0.1
    L = lambda u, v, z: (u, v, z)
    manor.slab(L, 0.0, w, c + 0.012, y - 0.05, -0.05, 0.0, leaf, "deurblad", hinge)
    for p0, p1 in ((0.06, 0.34), (0.38, 0.55), (0.59, 0.95)):
        h = y - c - 0.06
        for k in range(2):
            u0 = 0.09 + k * (w - 0.09) / 2
            manor.rings(L, u0, u0 + (w - 0.27) / 2, c + h * p0, c + h * p1, manor.FIELDED, leaf, "paneel", hinge)
    kit.lathe(hinge, "knop", [(0.0, 0.0), (0.045, 0.0), (0.045, 0.008), (0.016, 0.014), (0.014, 0.05), (0.034, 0.066), (0.036, 0.085), (0.024, 0.1), (0.0, 0.103)], brass, (w - 0.07, c + (y - c) * 0.47, 0.0), 24)
    hinge.children[-1].rotation_euler = (math.radians(90), 0, 0)
    kit.soft(hinge, "brievenbus", (w / 2, c + (y - c) * 0.365, 0.004), (0.27, 0.06, 0.012), brass, 0.006, 2)
    g0, g1, h0, h1 = a + 0.055, b - 0.055, y + 0.05, d - 0.05
    kit.mesh("bovenlicht", [(g0, h0, -0.17), (g1, h0, -0.17), (g1, h1, -0.17), (g0, h1, -0.17)], [(0, 1, 2, 3)], glass, root)
    m, k = (g0 + g1) / 2, (h1 - h0)
    lines_ = [[(m, h0), (m, h1)]]
    for s in (-1, 1):
        for i in range(4):                                    # its boughs, each ending in a curl
            q, reach = h0 + k * (0.12 + 0.2 * i), (g1 - g0) * (0.44 - 0.075 * i)
            pts = [(m + s * reach * t, q + k * 0.24 * math.sin(t * 2.2)) for t in [e / 9 for e in range(10)]]
            cx, cy = pts[-1]
            pts += [(cx + s * 0.03 * math.sin(e * 0.7) * (1 - e / 11), cy - 0.03 + 0.03 * math.cos(e * 0.7) * (1 - e / 11)) for e in range(1, 10)]
            lines_.append(pts)
    for pts in lines_:
        manor.tube([(u, v, -0.14) for u, v in pts], 0.008, iron, 7, "levensboom").parent = root
    behind(root, a + 0.02, b - 0.02, c, d, r, None, 0.0)


def stoep(root, door, high, stone, r, deep=1.05):
    """The stoop: a slab before the door on its stone steps, worn hollow in the middle, an iron rail either side with
    a brass ball on its post."""
    a, b = door[0] - 0.42, door[1] + 0.42
    iron, brass = builders.material(IRON), builders.material({"color": [0.4, 0.27, 0.09], "rough": 0.35, "metal": 1.0, "noise": 0.4, "bevel": 0.0})
    n = max(1, round(high / 0.19))
    rise, tread = high / n, 0.29
    for i in range(n):
        top, front_ = high - i * rise, deep + i * tread
        m, k = 24, []
        prof = [(0.0, 0.0), (0.0, front_ - 0.03), (-0.01, front_ - 0.008), (-0.03, front_), (-0.055, front_ - 0.004), (-0.065, front_ - 0.03), (-rise - 0.02, front_ - 0.03)]
        V = []
        for j in range(m + 1):
            t = j / m
            worn = 0.016 * math.exp(-((t - 0.5) / 0.2) ** 2) * (i > 0 or 0.5)
            V += [(a + (b - a) * t, top + y - (worn if q < 3 else 0), z) for q, (y, z) in enumerate(prof)]
        c = len(prof)
        F = [(j * c + q, j * c + q + 1, (j + 1) * c + q + 1, (j + 1) * c + q) for j in range(m) for q in range(c - 1)]
        F += [tuple(range(c)) , tuple(m * c + q for q in reversed(range(c)))]
        manor.fab("trede", V, F, stone, root, 40)
        manor.slab(at, a + 0.004, b - 0.004, -0.1, top - rise + 0.001 if i < n - 1 else top - 0.06, 0.0, front_ - 0.03, stone, "stoepblok", root)
    end = deep + (n - 1) * tread
    for x in (a + 0.07, b - 0.07):
        foot = lambda z: high if z <= deep else high - rise * math.ceil((z - deep) / tread - 1e-6)
        hand = lambda z: high + 0.92 - max(0.0, z - deep + 0.12) * rise / tread
        zs = [0.04] + [0.04 + (end - 0.14) * i / 10 for i in range(1, 11)]
        curl = [(x, hand(zs[-1]) - 0.05 + 0.055 * math.cos(q * 0.6), zs[-1] + 0.03 + 0.055 * math.sin(q * 0.6)) for q in range(1, 9)]
        manor.tube([(x, hand(z), z) for z in zs] + curl, 0.016, iron, 10, "leuning").parent = root
        manor.tube([(x, hand(z) - 0.78, z) for z in zs], 0.009, iron, 7, "onderregel").parent = root
        z = 0.1
        while z < end - 0.12:
            manor.tube([(x, foot(z), z), (x, hand(z), z)], 0.0085, iron, 6, "spijl").parent = root
            if int(z / 0.12) % 3 == 1:                        # an S between two bars
                y0 = hand(z) - 0.6
                manor.tube([(x, y0 + 0.38 * q / 14, z + 0.06 + 0.045 * math.sin(q / 14 * math.tau)) for q in range(15)], 0.006, iron, 6, "krul").parent = root
            z += 0.12
        z = end - 0.1
        kit.lathe(root, "hoofdbaluster", [(0.03, 0.0), (0.03, 0.05), (0.018, 0.07), (0.018, 0.5), (0.027, 0.53), (0.018, 0.56), (0.018, 0.93), (0.028, 0.95), (0.0, 0.955)], iron, (x, foot(z), z), 16)
        kit.lathe(root, "bol", [(0.0, 0.0), (0.02, 0.004), (0.036, 0.022), (0.042, 0.045), (0.036, 0.068), (0.02, 0.085), (0.0, 0.09)], brass, (x, foot(z) + 0.955, z), 22)


# ── The shop ─────────────────────────────────────────────────────────────────────
def letters(root, body, u, v, w, size, m, font="DejaVuSerif-Bold.ttf", depth=0.012):
    return street.text(root, body, (u, v, w), size, m, font, depth)


def pui(root, f, W, s0, r, stone, glass):
    """A shopfront as they've been made here since 1850: a wooden front of its own set before the brick, on a stone
    foot: panelled risers, slim turned posts, tall panes with leaded lights over them, the door back in its porch, a
    frieze with the name in gilt under swan-neck lamps, a cornice; and a real room behind the glass. "shop": the
    street kit's keys, "frame" its paint, "glow" how much light is left inside (0: none), "smashed": panes gone."""
    sh = f["shop"]
    u0, u1, n, top_v = street.layout.shop_bays(W, s0, sh.get("top", 2.8))
    wood = builders.material({"manor": "paint", "color": sh.get("frame", [0.015, 0.03, 0.022]), "rough": 0.26, "noise": 0.4, "grime": 0.9, "streaks": 0.7, "silt": 0.6, "bevel": 0.002})
    lead = builders.material({"color": [0.05, 0.05, 0.052], "rough": 0.5, "metal": 0.8, "noise": 0.3, "bevel": 0.0})
    gilt = builders.material({"color": sh.get("gilt", [0.5, 0.36, 0.13]), "rough": 0.36, "metal": 0.85, "noise": 0.5, "grime": 0.8, "bevel": 0.0})
    iron, F = builders.material(IRON), 0.05            # (F: how far the front stands before the brick)
    door_i = min(sh.get("door_bay", n // 2), n - 1)
    x = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
    foot, riser, light = 0.2, 0.62, top_v - 0.62
    turned = [(0.036, 0.0), (0.036, 0.05), (0.024, 0.07), (0.03, 0.1), (0.021, 0.14), (0.018, 0.5), (0.021, 0.82), (0.03, 0.87), (0.024, 0.9), (0.04, 0.95), (0.036, 1.0)]
    for i, q in enumerate(x):
        if i in (0, n):                                # a panelled pilaster at each end
            s = 1 if i == 0 else -1
            c = q + s * 0.09
            kit.soft(root, "stijl", (c, top_v / 2, 0.0), (0.2, top_v, 0.14), wood, 0.006, 2)
            manor.rings(at, c - 0.07, c + 0.07, riser + 0.1, top_v - 0.2, [(a, 0.07 + b) for a, b in ((0, 0), (0.0, 0.008), (0.01, 0.012), (0.02, -0.006))], wood, "pilaster", root)
            kit.soft(root, "neut", (c, foot / 2, 0.012), (0.23, foot, 0.2), stone, 0.01, 3)
        else:
            kit.lathe(root, "kolommetje", [(a, riser + 0.03 + b * (top_v - riser - 0.05)) for a, b in turned], wood, (q, 0, F), 20)
    for i in range(n):
        a, b = x[i] + (0.19 if i == 0 else 0.03), x[i + 1] - (0.19 if i == n - 1 else 0.03)
        if i == door_i and sh.get("enter"):             # one he goes in by: the game hangs the door, the real shop is behind it
            manor.run(at, a - 0.04, b + 0.04, top_v - 0.55, [(-0.2, -0.0), (F + 0.012, 0.0), (F + 0.02, 0.03), (F + 0.012, 0.06), (-0.2, 0.06)], wood, "kalf", root)
            leaded(root, a, b, top_v - 0.49, top_v - 0.03, F - 0.02, lead, glass, r)
            continue
        if i == door_i:
            porch(root, a, b, top_v, light, wood, stone, glass, lead, r, sh)
            continue
        manor.run(at, a - 0.03, b + 0.03, 0.0, [(-0.1, -0.1), (F + 0.05, -0.1), (F + 0.05, foot - 0.02), (F + 0.03, foot), (-0.1, foot)], stone, "voet", root)
        manor.slab(at, a - 0.03, b + 0.03, foot, riser, -0.06, F, wood, "borst", root)
        half = (b - a) / 2
        for q in (0, 1):
            manor.rings(lambda u, v, w: at(u, v, w + F), a + q * half + 0.03, a + (q + 1) * half - 0.03, foot + 0.05, riser - 0.05, manor.FIELDED, wood, "paneel", root)
        manor.run(at, a - 0.04, b + 0.04, riser, [(-0.12, -0.02), (F + 0.03, -0.02), (F + 0.06, -0.005), (F + 0.06, 0.015), (F + 0.03, 0.035), (-0.12, 0.05)], wood, "vensterbank", root)
        manor.run(at, a - 0.04, b + 0.04, light, [(F - 0.05, -0.035), (F + 0.012, -0.03), (F + 0.02, 0.0), (F + 0.012, 0.03), (F - 0.05, 0.035)], wood, "kalf", root)
        gone = i in sh.get("smashed", ())
        if gone:                                       # its teeth in the frame, the rest of it on the pavement
            V = []
            for _ in range(26):
                s, t, ln, wd = r.choice("lrbbt"), r.uniform(0.03, 0.97), r.uniform(0.08, 0.6) * r.random() + 0.05, r.uniform(0.03, 0.13)
                px, py, dx, dy = {"l": (a, riser + 0.05 + (light - riser) * t, 1, 0), "r": (b, riser + 0.05 + (light - riser) * t, -1, 0), "b": (a + (b - a) * t, riser + 0.05, 0, 1), "t": (a + (b - a) * t, light - 0.03, 0, -1)}[s]
                V += [(px + wd * dy, py + wd * dx, F - 0.02), (px - wd * dy, py - wd * dx, F - 0.02), (px + dx * ln + r.uniform(-wd, wd), py + dy * ln + r.uniform(-wd, wd), F - 0.02)]
            kit.mesh("scherven", V, [(3 * q, 3 * q + 1, 3 * q + 2) for q in range(26)], glass, root)
        else:
            ruit = kit.mesh("etalageruit", pane([(a, riser + 0.04, F - 0.02), (b, riser + 0.04, F - 0.02), (b, light - 0.03, F - 0.02), (a, light - 0.03, F - 0.02)], r), [(0, 1, 2, 3)], glass, root)
            ruit.visible_shadow = not sh.get("enter")   # (a room he goes into: the street's lamps shine in through it)
        leaded(root, a, b, light + 0.03, top_v - 0.03, F - 0.02, lead, glass, r)
    # the frieze, its name and its lamps, the cornice over it
    fh = min(0.62, s0 - top_v - 0.42)
    manor.run(at, u0 - 0.03, u1 + 0.03, top_v, [(-0.1, 0.0), (F + 0.03, 0.0), (F + 0.045, 0.02), (F + 0.045, 0.05), (F + 0.015, 0.065), (F + 0.015, fh), (F + 0.04, fh + 0.015), (F + 0.06, fh + 0.05), (F + 0.17, fh + 0.06), (F + 0.18, fh + 0.05), (F + 0.18, fh + 0.09), (F + 0.21, fh + 0.13), (F + 0.23, fh + 0.16), (F + 0.23, fh + 0.185), (-0.1, fh + 0.26)], wood, "fries", root)
    name = sh.get("name", "")
    size = min(fh * 0.52, 1.28 * (u1 - u0 - 0.5) / max(1, len(name)))
    if sh.get("neon"):
        import city
        city.neon_text(root, name, (W / 2, top_v + fh * 0.54, F + 0.07), size, sh.get("sign", (1.0, 0.3, 0.6)), sh.get("sign_strength", 5.0), font=sh.get("font", "DejaVuSans-Bold.ttf"), tube=size * 0.03)
    else:
        letters(root, name, W / 2, top_v + fh * 0.54, F + 0.016, size, gilt, sh.get("font", "DejaVuSerif-Bold.ttf"))
    on = sh.get("glow", 0.0) > 0.1 and not sh.get("neon")
    for q in range(max(2, n)):                         # swan-neck lamps over it, still on where there's still current
        cx = u0 + (u1 - u0) * (q + 0.5) / max(2, n)
        yy = top_v + fh + 0.3
        manor.tube([(cx, yy, 0.0), (cx, yy + 0.16, 0.1), (cx, yy + 0.2, 0.28), (cx, yy + 0.13, 0.42), (cx, yy + 0.04, 0.45)], 0.011, iron, 8, "zwanenhals").parent = root
        kit.lathe(root, "kap", [(0.018, 0.05), (0.03, 0.03), (0.05, 0.0), (0.105, -0.05), (0.11, -0.052), (0.05, -0.004), (0.0, 0.02)], wood, (cx, yy, 0.46), 24)
        if on:
            kit.lathe(root, "peer", [(0.0, -0.05), (0.022, -0.042), (0.028, -0.02), (0.016, 0.005)], builders.emissive("pui_peer", (1.0, 0.72, 0.4), 30.0), (cx, yy, 0.46), 12).visible_shadow = False
            ld = bpy.data.lights.new("pui_lamp", "SPOT")
            ld.energy, ld.color, ld.spot_size, ld.shadow_soft_size = 46.0 * sh["glow"], (1.0, 0.7, 0.4), math.radians(120), 0.03
            ob = bpy.data.objects.new("pui_lamp", ld)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent, ob.location, ob.rotation_euler = root, builders.g2b((cx, yy - 0.05, 0.46)), (math.radians(-22), 0, 0)
    if sh.get("blade"):                                # the sign that hangs out over the pavement on its bracket
        c, y = W - 0.34, top_v + fh + 0.62
        manor.tube([(c, y + 0.36, 0.0), (c, y + 0.36, 1.0)], 0.014, iron, 8, "uithangijzer").parent = root
        manor.tube([(c, y - 0.1 + 0.46 * (1 - math.cos(q / 12 * math.pi / 2)), 0.62 * math.sin(q / 12 * math.pi / 2)) for q in range(13)], 0.009, iron, 7, "krul").parent = root
        kit.soft(root, "uithangbord", (c, y + 0.02, 0.64), (0.035, 0.46, 0.62), wood, 0.012, 3)
        for s in (-1, 1):
            street.text(root, sh["blade"], (c + s * 0.0185, y + 0.02, 0.64), min(0.13, 0.8 / len(sh["blade"])), gilt, "DejaVuSerif-Bold.ttf", 0.004, yaw=90 * s)
            manor.tube([(c, y + 0.24, 0.64 + s * 0.24), (c, y + 0.36, 0.64 + s * 0.24)], 0.004, iron, 5, "ketting").parent = root
    if sh.get("cross"):
        kruis(root, W - 0.55, top_v + fh + 0.95, r)
    if sh.get("shutter"):                              # its roller shutter, down over the glass
        import rolluik
        rolluik.hang(root, u0 + 0.2, u1 - 0.2, top_v, sh["shutter"], r)
    street.awning(root, sh, u0, u1, top_v, r)
    if not sh.get("enter"):
        inside(root, u0, u1, top_v, r, sh, n)


def kruis(root, u, v, r, size=0.92):
    """A chemist's cross, out over the pavement on its bracket: a black case, green tubes in rings on both faces, the
    outermost failing at one corner."""
    case = builders.material({"color": [0.012, 0.014, 0.013], "rough": 0.3, "noise": 0.4, "grime": 0.6, "streaks": 0.6, "bevel": 0.0})
    iron, on = builders.material(IRON), builders.emissive("apotheek_groen", (0.06, 1.0, 0.24), 7.0)
    off = builders.material({"color": [0.1, 0.13, 0.11], "rough": 0.15, "bevel": 0.0})
    c, t, q = 0.72, size / 2, size / 6                     # how far out it hangs; half its span; half an arm's width
    outline = lambda t, q: [(-q, t), (q, t), (q, q), (t, q), (t, -q), (q, -q), (q, -t), (-q, -t), (-q, -q), (-t, -q), (-t, q), (-q, q)]
    P = outline(t, q)
    V = [(u + s * 0.09, v + y, c + x) for s in (-1, 1) for x, y in P]
    face = [(0, 1, 2, 11), (2, 3, 4, 5), (5, 6, 7, 8), (8, 9, 10, 11), (2, 5, 8, 11)]
    kit.mesh("kruis", V, [tuple(reversed(f)) for f in face] + [tuple(12 + i for i in f) for f in face] + [(i, 12 + i, 12 + (i + 1) % 12, (i + 1) % 12) for i in range(12)], case, root)
    for s in (-1, 1):
        for j, (a, b) in enumerate(((t - 0.03, q - 0.03), (t - 0.085, q - 0.085))):
            L = [(u + s * 0.108, v + y, c + x) for x, y in outline(a, b)]
            dead = 3 if j == 0 else -1
            for i in range(12):
                manor.tube([L[i], L[(i + 1) % 12]], 0.011, off if i in (dead, dead + 1) else on, 8, "groenbuis").parent = root
        ld = bpy.data.lights.new("kruis_licht", "AREA")
        ld.size, ld.energy, ld.color = 0.8, 46.0, (0.1, 1.0, 0.3)
        ob = bpy.data.objects.new("kruis_licht", ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent, ob.location, ob.rotation_euler = root, builders.g2b((u + s * 0.16, v, c)), (math.radians(90), 0, math.radians(90 if s > 0 else -90))
        street.hide_panel(ob)
    for y in (-0.16, 0.16):
        manor.tube([(u, v + y, 0.0), (u, v + y, c - t + 0.02)], 0.016, iron, 8, "arm").parent = root


def leaded(root, a, b, v0, v1, w, lead, glass, r):
    """A light of small leaded panes, a few of them coloured, none quite in line with the next."""
    nu = max(3, round((b - a) / 0.2))
    V, C, bars = [], [], street.Acc()
    for i in range(nu):
        p0, p1 = a + (b - a) * i / nu, a + (b - a) * (i + 1) / nu
        for j in range(2):
            q0, q1 = v0 + (v1 - v0) * j / 2, v0 + (v1 - v0) * (j + 1) / 2
            quad = pane([(p0, q0, w), (p1, q0, w), (p1, q1, w), (p0, q1, w)], r)
            (C if j == 1 and i % 2 == 0 else V).extend(quad)
        if i:
            bars.rod((p0, v0, w + 0.003), (p0, v1, w + 0.003), 0.0055, 0.0055, 6)
    bars.rod((a, (v0 + v1) / 2, w + 0.003), (b, (v0 + v1) / 2, w + 0.003), 0.0055, 0.0055, 6)
    bars.build("lood", lead, root)
    for name, Q, m in (("lichtje", V, glass), ("kleurglas", C, combino._glass("kleurglas", (0.42, 0.3, 0.1), 0.4))):
        if Q:
            kit.mesh(name, Q, [tuple(4 * q + e for e in range(4)) for q in range(len(Q) // 4)], m, root)


def porch(root, a, b, top_v, light, wood, stone, glass, lead, r, sh):
    """The door, set back in the front: tiles underfoot, a panelled cheek each side, a half-glazed door left ajar."""
    deep = 0.85
    tiles = builders.material({"ph": "dirty_tiles", "tint": [0.5, 0.48, 0.44], "scale": 0.35, "wet": 0.6})
    manor.slab(at, a - 0.03, b + 0.03, -0.05, 0.05, -deep, 0.09, stone, "drempel", root)
    kit.mesh("portiekvloer", [(a, 0.054, -deep), (b, 0.054, -deep), (b, 0.054, 0.0), (a, 0.054, 0.0)], [(3, 2, 1, 0)], tiles, root)
    for x, s in ((a - 0.03, 1), (b + 0.03, -1)):
        side = lambda u, v, w, x=x, s=s: (x + s * w, v, -u)
        manor.slab(side, 0.0, deep, 0.05, top_v, -0.03, 0.0, wood, "wang", root)
        manor.rings(side, 0.08, deep - 0.08, 0.2, 0.95, manor.FIELDED, wood, "wangpaneel", root)
    manor.slab(at, a - 0.03, b + 0.03, top_v - 0.03, top_v, -deep, 0.05, wood, "portiekplafond", root)
    manor.run(lambda u, v, w: at(u, v, w - deep), a, b, light, [(-0.04, -0.035), (0.03, -0.03), (0.04, 0.0), (0.03, 0.03), (-0.04, 0.035)], wood, "kalf", root)
    leaded(root, a, b, light + 0.03, top_v - 0.04, -deep, lead, glass, r)
    h = builders.empty_at("winkeldeur", (0, 0, 0), 0)
    h.parent, h.location, h.rotation_euler = root, builders.g2b((a + 0.03, 0.06, -deep)), (0, 0, math.radians(sh.get("ajar", r.uniform(20, 70))))
    w, t = b - a - 0.06, light - 0.1
    L = lambda u, v, z: (u, v, z)
    manor.rings(L, 0.0, w, 0.0, t, [(0.0, -0.045), (0.0, 0.0), (0.095, 0.0), (0.105, -0.01), (0.11, -0.03)], wood, "deur", h, cap=False)
    manor.slab(L, 0.1, w - 0.1, 0.08, 0.78, -0.035, -0.012, wood, "onderpaneel", h)
    manor.rings(lambda u, v, z: (u, v, z - 0.012), 0.14, w - 0.14, 0.14, 0.72, manor.FIELDED, wood, "deurpaneel", h)
    kit.mesh("deurruit", pane([(0.1, 0.8, -0.022), (w - 0.1, 0.8, -0.022), (w - 0.1, t - 0.1, -0.022), (0.1, t - 0.1, -0.022)], r), [(0, 1, 2, 3)], glass, h)
    brass = builders.material({"color": [0.4, 0.27, 0.09], "rough": 0.3, "metal": 1.0, "noise": 0.4, "bevel": 0.0})
    manor.tube([(w - 0.05, 0.85, 0.0), (w - 0.05, 0.87, 0.05), (w - 0.05, 1.2, 0.05), (w - 0.05, 1.22, 0.0)], 0.011, brass, 10, "deurgreep").parent = h


def inside(root, u0, u1, top_v, r, sh, n=3):
    """The room behind a shopfront: boards, a panelled wall with its bar and bottles at the back, tables as they were
    left, lamps on their cords, as many of them still burning as "glow" says."""
    import hero_props
    glow, deep, h = sh.get("glow", 0.0), sh.get("deep", 5.2), top_v + 0.55
    a, b, z0 = u0 - 0.1, u1 + 0.1, -0.34
    dark = sh.get("wall", [0.085, 0.035, 0.024])
    boards = builders.material({"manor": "planks"})
    plaster = builders.material({"ph": "worn_plaster_wall", "tint": [v * 4.2 for v in dark], "scale": 1.4})
    wood = builders.material({"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.36, 0.28], "gloss": 0.55, "scale": 1.0, "bevel": 0.002})
    P = [(a, 0.04, z0), (b, 0.04, z0), (b, 0.04, -deep), (a, 0.04, -deep), (a, h, z0), (b, h, z0), (b, h, -deep), (a, h, -deep)]
    kit.mesh("cafevloer", P[:4], [(0, 1, 2, 3)], boards, root)
    kit.mesh("cafemuur", P, [(0, 3, 7, 4), (3, 2, 6, 7), (2, 1, 5, 6)], plaster, root)
    kit.mesh("cafeplafond", P[4:], [(3, 2, 1, 0)], builders.material({"color": [0.16, 0.12, 0.07], "rough": 0.7, "noise": 0.5, "bevel": 0.0}), root)
    back = lambda u, v, w: (u, v, w - deep)
    for i in range(max(2, int((b - a) / 0.7))):        # panelling to the height of a chair
        q = (b - a) / max(2, int((b - a) / 0.7))
        manor.rings(back, a + i * q + 0.03, a + (i + 1) * q - 0.03, 0.12, 1.05, manor.FIELDED, wood, "lambrisering", root)
    c0, c1 = a + (b - a) * 0.3, b - 0.35               # the bar, and its bottles in front of a mirror
    kit.soft(root, "toog", ((c0 + c1) / 2, 0.58, -deep + 1.05), (c1 - c0, 1.08, 0.5), wood, 0.012, 2)
    kit.soft(root, "toogblad", ((c0 + c1) / 2, 1.14, -deep + 1.07), (c1 - c0 + 0.12, 0.05, 0.62), builders.material({"manor": "marble", "color": [0.1, 0.09, 0.085]}), 0.014, 3)
    kit.mesh("spiegel", [back(c0, 1.3, 0.02), back(c1, 1.3, 0.02), back(c1, 2.35, 0.02), back(c0, 2.35, 0.02)], [(0, 1, 2, 3)], builders.material({"color": [0.32, 0.3, 0.26], "rough": 0.06, "metal": 1.0, "bevel": 0.0}), root)
    cols = [combino._glass(f"fles{i}", c, 0.1) for i, c in enumerate(((0.12, 0.3, 0.1), (0.5, 0.26, 0.05), (0.6, 0.6, 0.55), (0.3, 0.05, 0.03)))]
    for y in (1.42, 1.86):
        manor.slab(back, c0, c1, y - 0.025, y, 0.0, 0.2, wood, "plank", root)
        q = c0 + 0.06
        while q < c1 - 0.05:
            if r.random() > 0.14:
                k, rr = r.uniform(0.2, 0.31), r.uniform(0.031, 0.043)
                kit.lathe(root, "fles", [(0.0, 0.0), (rr, 0.0), (rr, k * 0.6), (rr * 0.38, k * 0.78), (rr * 0.36, k), (0.0, k)], r.choice(cols), back(q, y, 0.11), 12)
            q += r.uniform(0.085, 0.13)
    party = sh.get("party")                            # the bay (counted from the left) with a birthday in its window
    if party is not None:
        import square
        p0, p1 = u0 + (u1 - u0) * party / n, u0 + (u1 - u0) * (party + 1) / n
        square.feest(root, (p0 + p1) / 2, z0 - 0.95, 0.045, p0 - 0.3, p1 + 0.3, top_v - 0.72, r)
    m = max(2, int((b - a) / 1.9))
    lamp = builders.material({"color": [0.02, 0.05, 0.03], "rough": 0.3, "metal": 0.4, "noise": 0.3, "bevel": 0.0})
    for i in range(m):
        cx, cz = a + (b - a) * (i + 0.5) / m, z0 - 1.1 - 0.5 * (i % 2)
        burning = glow > 0 and r.random() < min(1.0, 0.45 + glow)
        manor.tube([(cx, h, cz), (cx, 2.15, cz)], 0.005, lamp, 5, "snoer").parent = root
        kit.lathe(root, "hanglamp", [(0.03, 0.17), (0.04, 0.12), (0.16, 0.02), (0.165, 0.0), (0.155, 0.004), (0.03, 0.115), (0.0, 0.12)], lamp, (cx, 2.0, cz), 28)
        if burning:
            kit.lathe(root, "peertje", [(0.0, 0.0), (0.028, 0.012), (0.034, 0.04), (0.016, 0.08)], builders.emissive("cafe_peer", (1.0, 0.66, 0.32), 26.0), (cx, 2.0, cz), 14).visible_shadow = False
            ld = bpy.data.lights.new("cafe_lamp", "POINT")
            ld.energy, ld.color, ld.shadow_soft_size = 70.0 * glow, (1.0, 0.6, 0.28), 0.05
            ob = bpy.data.objects.new("cafe_lamp", ld)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent, ob.location = root, builders.g2b((cx, 1.95, cz))
        if party is not None and p0 - 0.8 < cx < p1 + 0.8:
            continue
        t = builders.empty_at("tafel", (0, 0, 0), 0)
        t.parent, t.location = root, builders.g2b((cx + r.uniform(-0.2, 0.2), 0.045, cz))
        hero_props.bistro(t, {"pos": [cx + root.location.x, 0.0, cz], "chairs": 3, "turn": r.uniform(0, 120), "over": [0] if r.random() < 0.5 else [], "lit": burning and r.random() < 0.6}, 0.7, 0.75, 0.7)


# ── The whole front ──────────────────────────────────────────────────────────────
def front(root, f, W, storeys, wins, door, holes, rng):
    """Everything of a front but its roof: called by street.facade for a house with "fine"."""
    k = f["fine"] if isinstance(f["fine"], dict) else {}
    r = random.Random(f"{f.get('seed', 1)} fine")
    seed = r.random() * 90
    H = sum(storeys)
    skin = f.get("skin_below", 0.0)
    OFF[0] = 0.05 if skin else 0.0
    brick = {"manor": "gevelsteen", "ph": f.get("brick") or "medieval_red_brick", "tint": f.get("tint", [0.62, 0.56, 0.52])}
    white = builders.material(dict(PAINT, **({"color": k["paint"]} if k.get("paint") else {})))
    stone = builders.material(STONE)
    glass = combino._glass("oud_glas", (0.5, 0.54, 0.52), 0.85)
    pipes = [0.09 if s == "l" else W - 0.09 for s in k.get("pipe", ())]
    floors = [sum(storeys[:i]) for i in range(1, len(storeys))]
    ties = [(u, v - 0.12) for v in floors for u in [W * q / (f.get("bays", 3)) for q in range(1, f.get("bays", 3))]] if k.get("anchors", True) else []
    mine = [w for w in wins if w[2] >= skin]
    own = [(h["u0"], h["u1"], h["v0"], h["v1"], -0.01) for h in f.get("holes", [])] if skin else []       # (the rooms' own windows and door)
    wall(root, W, H, holes + own, seed, brick, [(a, b, c - 0.1) for a, b, c, *_ in mine + [h for h in own if h[2] > 0.2]], [(u, H * r.uniform(0.5, 0.9)) for u in pipes], H, [(u, v - 0.3) for u, v in ties])
    lit, dark = k.get("lit", {}), k.get("broken", 0.12)
    for i, (a, b, c, d) in enumerate(mine):
        kind = k.get("arch", "flat")
        rise = bricks_on_edge(root, a - 0.03, b + 0.03, d, kind, seed + i, brick, seed0=seed)
        sill(root, a, b, c, stone)
        window(root, a, b, c, d, r, white, glass, r.choice((0.0, 0.0, dark, dark * 5)), tuple(lit[str(i)]) if str(i) in lit else None, k.get("drawn", 0.6), k.get("cols", 2 if b - a < 1.15 else 3), k.get("bars", (2, 2)), r.choice((0, 0, 0, 0.35)) if d - c > 1.4 else 0.0)
        if str(i) in k.get("who", {}):  # (somebody at it, looking out)
            import waterkant
            waterkant.kijker(root, (a + b) / 2 + r.uniform(-0.1, 0.1), c - r.uniform(0.35, 0.55), BACK - 0.42, k["who"][str(i)], r.uniform(-14, 14))
        if rise:                       # wood fills the low arch over the frame
            n = 16
            V = [(a + (b - a) * q / n, d + (rise * (1 - (2 * q / n - 1) ** 2) if top else -0.01), SET + 0.02) for top in (0, 1) for q in range(n + 1)]
            kit.mesh("boogvulling", V, [(q, q + 1, n + 2 + q, n + 1 + q) for q in range(n)], white, root)
    for a, b, c, d, _ in own:          # sandstone round them: a sill, a moulded surround, its keystone
        manor.rings(at, a - 0.17, b + 0.17, c, d + 0.17, [(0.0, -0.02), (0.0, 0.075), (0.012, 0.092), (0.03, 0.092), (0.045, 0.078), (0.13, 0.078), (0.142, 0.092), (0.158, 0.092), (0.17, 0.08), (0.17, -0.01)], stone, "omlijsting", root, cap=False, sides="lrt")
        kit.soft(root, "sluitsteen", ((a + b) / 2, d + 0.12, 0.06), (0.19, 0.3, 0.14), stone, 0.014, 3)
        if c > 0.2:
            sill(root, a - 0.1, b + 0.1, c, stone, 0.15, 0.12)
    if k.get("stone"):                 # bands of sandstone through the brick, a string course at each floor
        for v in floors:
            manor.run(at, -0.01, W + 0.01, v + 0.02, [(-0.1, 0.0), (0.03, 0.0), (0.05, 0.03), (0.07, 0.045), (0.07, 0.09), (0.055, 0.1), (0.03, 0.14), (0.02, 0.17), (-0.1, 0.17)], stone, "waterlijst", root)
        free = lambda u0, u1, v0, v1: not any(a < u1 and b > u0 and c < v1 and d > v0 for a, b, c, d in holes)
        for s, x in ((1, 0.0), (-1, W)):                   # blocks up its corners, long and short
            v, j = 0.62, 0
            while v < H - 0.35:
                q = (0.42 if j % 2 else 0.27) + r.uniform(-0.03, 0.03)
                a, b = (x, x + q) if s > 0 else (x - q, x)
                if free(a, b, v, v + 0.29):
                    kit.soft(root, "hoekblok", ((a + b) / 2, v + 0.145, -0.04), (b - a, 0.283, 0.1), stone, 0.014, 3)
                v, j = v + 0.58, j + 1
    if k.get("plinth", True) and not f.get("shop"):
        gaps = sorted((h[0] - 0.19 * (len(h) > 4) - 0.02, h[1] + 0.19 * (len(h) > 4) + 0.02) for h in holes + own if h[2] < 0.3)
        x = 0.0
        for a, b in gaps + [(W, W)]:
            if a - x > 0.05:
                manor.run(at, x, a, 0.0, [(-0.02, -0.1), (OFF[0] + 0.055, -0.1), (OFF[0] + 0.055, 0.3), (OFF[0] + 0.045, 0.325), (OFF[0] + 0.02, 0.35), (-0.02, 0.36)], stone, "plint", root)
            x = b
    for u, v in ties:
        anchor(root, u, v, r)
    for j, u in enumerate(pipes):
        pipe(root, u, H, r, k.get("pipe_gone"))
    if k.get("ivy"):
        a, b, t = k["ivy"]
        ivy(root, a, b, t, int(seed * 10), leaves=int(4200 * (b - a) * t / 5), edge=(0.05, W - 0.05))
    for s in k.get("sheets", ()):
        sheet(root, s["u"], s["v"], s["text"], r)
    if door:
        front_door(root, door, white, stone, glass, r, k.get("door"), k.get("ajar", 0.0))
        if door[2] > 0.1:
            stoep(root, door, door[2], stone, r)
    if f.get("gable", "cornice") == "cornice":
        cornice(root, W, H, white, r)
    return white, stone, glass
