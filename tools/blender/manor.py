# damned_waters/tools/blender/manor.py
# Purpose: the canal house's joinery, built the way a joiner builds it ("style": "manor" in a
# RoomSpec): mouldings run from real profiles and mitred at their corners, raised-and-fielded
# panelling, sash windows with their shutters folded back in the reveal, beams with joists on them,
# a floor of single planks that cupped when the water lay on it, and the film of water still there.
# manor_props.py has the furniture; manor_mats.py the surfaces.
#
# Everything hangs off two ideas:
#   * an "at" function: at(u, v, w) gives the point u along a face, v up it and w out of it, so the
#     same panel goes on a wall, a cupboard door or a shutter;
#   * a profile: a list of (out, up) points, the section of a moulding, swept along or round a face.
#
# ELI5: a cake-icing kit. The nozzle's shape is the profile; you draw the line you want it along.
import math
import random

import bpy
from mathutils import Vector, noise

import builders
import kit

PAINT = {"manor": "paint", "color": [0.34, 0.365, 0.295]}
DAMASK = {"manor": "damask"}
OAK = {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.54, 0.52], "gloss": 0.35, "scale": 1.4}
GILT = {"color": [0.55, 0.36, 0.12], "rough": 0.34, "metal": 1.0, "noise": 0.3, "bevel": 0.002, "rust": 0.0, "silt": 0.2}
PANE = {"manor": "pane"}
FILM = {"manor": "film"}
WET_INDEX = 7   # the pass index of standing water (render_rooms' wet pass finds it by this)


# ── Section curves: lists of (out, up) ───────────────────────────────────────────
def ovolo(o0, y0, o1, y1, n=6, bulge=1):
    """A quarter round from one point to the other; bulge -1 makes it a hollow (a cavetto)."""
    out = []
    for i in range(n + 1):
        a = math.pi / 2 * i / n
        if bulge > 0:
            out.append((o0 + (o1 - o0) * math.sin(a), y0 + (y1 - y0) * (1 - math.cos(a))))
        else:
            out.append((o0 + (o1 - o0) * (1 - math.cos(a)), y0 + (y1 - y0) * math.sin(a)))
    return out


def ogee(o0, y0, o1, y1, n=5):
    om, ym = (o0 + o1) / 2, (y0 + y1) / 2
    return ovolo(o0, y0, om, ym, n, -1) + ovolo(om, ym, o1, y1, n, 1)[1:]


SKIRTING = [(0.0, 0.0), (0.03, 0.0), (0.03, 0.13)] + ogee(0.03, 0.13, 0.008, 0.175) + [(0.0, 0.175)]
DADO = [(0.0, -0.05), (0.008, -0.05)] + ogee(0.008, -0.05, 0.034, -0.018) + [(0.046, -0.018), (0.052, -0.01), (0.052, 0.006), (0.046, 0.014), (0.0, 0.014)]
CORNICE = [(0.0, -0.12), (0.01, -0.12), (0.014, -0.1)] + ogee(0.014, -0.1, 0.06, -0.045) + [(0.075, -0.045), (0.075, -0.03)] + ovolo(0.075, -0.03, 0.1, 0.0) + [(0.0, 0.0)]
FILLET = [(0.0, -0.011), (0.004, -0.011), (0.012, -0.006), (0.014, 0.0), (0.012, 0.006), (0.004, 0.011), (0.0, 0.011)]
ARCHITRAVE = [(0.0, 0.0), (0.0, 0.03), (0.012, 0.036), (0.02, 0.034), (0.05, 0.026), (0.056, 0.032), (0.1, 0.028), (0.108, 0.04), (0.128, 0.045), (0.136, 0.03), (0.136, 0.0)]
# panel steps: (in from the panel's edge, out of the face)
FIELDED = [(0.0, 0.0), (0.0, 0.012), (0.012, 0.016), (0.022, 0.004), (0.03, -0.004), (0.034, -0.004), (0.075, 0.009), (0.079, 0.012)]
CUSHION = [(0.0, 0.0), (0.0, 0.02), (0.012, 0.026), (0.022, 0.018), (0.03, 0.026), (0.042, 0.022), (0.05, 0.004), (0.054, 0.004)]


# ── Meshes from "at" functions ───────────────────────────────────────────────────
def fab(name, verts, faces, m, parent=None, sharp=38.0):
    """A mesh with its curves smooth and its corners sharp (whatever turns more than `sharp` degrees)."""
    ob = kit.mesh(name, verts, faces, m if not isinstance(m, dict) else builders.material(m), parent, smooth=True)
    ob.data.set_sharp_from_angle(angle=math.radians(sharp))
    return ob


def wall_at(spec, side, out=0.0):
    """(at, length) for a room's wall: u along it from its low corner, v up, w into the room."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    o, U, W = {"north": ((x0, z0), (1, 0), (0, 1)), "south": ((x0, z1), (1, 0), (0, -1)),
               "west": ((x0, z0), (0, 1), (1, 0)), "east": ((x1, z0), (0, 1), (-1, 0))}[side]
    def at(u, v, w):
        w += out
        return (o[0] + U[0] * u + W[0] * w, v, o[1] + U[1] * u + W[1] * w)
    return at, (x1 - x0 if U[0] else z1 - z0)


def face_at(x, y, z, sx=1):
    """An at() for a prop's front: u right from x, v up from y, w toward the front from z."""
    return lambda u, v, w: (x + sx * u, y + v, z + w)


def run(at, u0, u1, v, profile, m, name="moulding", parent=None):
    """A moulding along u at height v. Two that meet in a room's corner mitre by themselves."""
    n = len(profile)
    verts = [at(u, v + dv, w) for u in (u0, u1) for w, dv in profile]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    return fab(name, verts, faces, m, parent)


def post(at, u, v0, v1, profile, m, name="moulding", parent=None, flip=1):
    """The same, standing: along v at u (its "up" goes sideways)."""
    n = len(profile)
    verts = [at(u + flip * du, v, w) for v in (v0, v1) for w, du in profile]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    return fab(name, verts, faces, m, parent)


def rings(at, u0, u1, v0, v1, steps, m, name="panel", parent=None, cap=True, sides="lrtb", cap_mat=None, dome=0.0):
    """A frame or a panel: rectangles inside each other, each at its own height, mitred at the corners.
    steps [(inset, out)]; sides: which of left, right, top, bottom to run (an architrave has no bottom);
    dome: the middle swells this far out (a cushion panel)."""
    verts, faces = [], []
    for d, w in steps:
        verts += [at(u0 + d, v0 + d, w), at(u1 - d, v0 + d, w), at(u1 - d, v1 - d, w), at(u0 + d, v1 - d, w)]
    pick = {"b": 0, "r": 1, "t": 2, "l": 3}
    for k in range(len(steps) - 1):
        for s in sides:
            i = pick[s]
            j = (i + 1) % 4
            faces.append((4 * k + i, 4 * k + j, 4 * k + 4 + j, 4 * k + 4 + i))
    if cap and not dome:
        k = 4 * (len(steps) - 1)
        if cap_mat is None:
            faces.append((k, k + 1, k + 2, k + 3))
        else:
            fld = fab(name + "_field", [verts[k + i] for i in range(4)], [(0, 1, 2, 3)], cap_mat, parent)
            if isinstance(cap_mat, dict) and cap_mat.get("manor") == "picture":   # (a picture fills its frame)
                for li, c in zip(fld.data.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    fld.data.uv_layers[0].data[li].uv = c
    ob = fab(name, verts, faces, m, parent)
    if cap and dome:
        d, w = steps[-1]
        n = 14
        a0, a1, b0, b1 = u0 + d, u1 - d, v0 + d, v1 - d
        def swell(s, t):
            e = min(s, 1 - s) * (a1 - a0), min(t, 1 - t) * (b1 - b0)
            f = [math.sqrt(max(0.0, 1 - (1 - min(1.0, x / 0.075)) ** 2)) for x in e]
            return w + dome * f[0] * f[1] * (0.86 + 0.14 * math.sin(math.pi * s) * math.sin(math.pi * t))
        ts = [0.5 - 0.5 * math.cos(math.pi * i / n) for i in range(n + 1)]
        vs = [at(a0 + (a1 - a0) * s, b0 + (b1 - b0) * t, swell(s, t)) for t in ts for s in ts]
        fs = [(r * (n + 1) + c, r * (n + 1) + c + 1, (r + 1) * (n + 1) + c + 1, (r + 1) * (n + 1) + c) for r in range(n) for c in range(n)]
        fab(name + "_cushion", vs, fs, cap_mat or m, parent, 60)
    return ob


def slab(at, u0, u1, v0, v1, w0, w1, m, name="slab", parent=None):
    """A plain board on a face."""
    vs = [at(u, v, w) for u in (u0, u1) for v in (v0, v1) for w in (w0, w1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return fab(name, vs, fs, m, parent, 20)


def wrap(parent, w, d, y, profile, m, name="wrap", back=False, cx=0.0, cz=0.0, cap=True):
    """A moulding round a box's front and sides (and back), mitred: profile (out, up) from its foot.
    What a plinth, a cornice, a table's edge and a mantel shelf are."""
    n, verts, faces = len(profile), [], []
    for o, dy in profile:
        verts += [(cx - w / 2 - o, y + dy, cz - d / 2 - (o if back else 0)), (cx - w / 2 - o, y + dy, cz + d / 2 + o),
                  (cx + w / 2 + o, y + dy, cz + d / 2 + o), (cx + w / 2 + o, y + dy, cz - d / 2 - (o if back else 0))]
    for k in range(n - 1):
        for i in range(4 if back else 3):
            j = (i + 1) % 4
            faces.append((4 * k + i, 4 * k + j, 4 * k + 4 + j, 4 * k + 4 + i))
    if cap:
        faces += [(0, 1, 2, 3), tuple(4 * (n - 1) + i for i in (3, 2, 1, 0))]
    return fab(name, verts, faces, m, parent)


# ── The room's shell ─────────────────────────────────────────────────────────────
def spans(length, openings, margin=0.0):
    """What's left of a wall between its openings (each (u0, u1)), with a margin round each."""
    out, c = [], 0.0
    for a, b in sorted(openings):
        if a - margin > c:
            out.append((c, a - margin))
        c = max(c, b + margin)
    if c < length:
        out.append((c, length))
    return out


def shell(spec):
    """The walls (behind the finishes), floor, ceiling and every opening, to the spec's "manor" block:
    {"wainscot": m, "hanging": material, "paint": material, "water": m, "peel": [...], "beams": {...}}."""
    cfg = spec.get("manor", {})
    paint, hang = cfg.get("paint", PAINT), cfg.get("hanging", DAMASK)
    dado, h = cfg.get("wainscot", 0.9), spec["height"]
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    t, shared = builders.WALL_T, spec.get("_shared", set())
    plaster = builders.material(cfg.get("plaster", {"ph": "damaged_plaster", "tint": [0.8, 0.74, 0.66], "sat": 0.5}))
    crown_at = cfg.get("crown", h - 0.42)
    peeled = cfg.get("peel", [])
    for side, wall in builders.wall_segments(spec).items():
        at, length = wall_at(spec, side)
        tw = t / 2 if side in shared else t
        ops = sorted(enumerate(wall["openings"]), key=lambda kv: kv[1]["center"])
        ext = t - 0.004   # (past the corner, but short of the next room's own wall face)
        cursor = -ext
        for k, op in ops:   # the bare wall round the openings
            a, b, lo, hi = builders._opening_span(op)
            slab(at, cursor, a, 0, h, -tw, 0, plaster, "wall_" + side)
            slab(at, a, b, hi, h, -tw, 0, plaster, "lintel_" + side)
            if lo > 0:
                slab(at, a, b, 0, lo, -tw, 0, plaster, "sill_" + side)
            cursor = b
        slab(at, cursor, length + ext, 0, h, -tw, 0, plaster, "wall_" + side)
        holes = []
        for k, op in ops:
            a, b, lo, hi = builders._opening_span(op)
            holes.append((a, b))
            if op["kind"] == "window":
                sash(at, a, b, lo, hi, tw, cfg, op)
            elif op.get("style") == "front":
                front_door(at, a, b, hi, tw, cfg, op)
            elif op["kind"] == "door":
                doorway(at, a, b, hi, tw, cfg, op, live=(side, k) in spec.get("_live", set()))
                if (side, k) in spec.get("_stairs", set()):
                    kit.stair_stub(spec, side, op)
        for a, b in spans(length, holes, 0.13):
            if b - a < 0.05:
                continue
            if cfg.get("tiles"):
                tiled(at, a, b, dado, paint)
            else:
                wainscot(at, a, b, dado, paint)
            if b - a > 0.2 and hang:
                hanging(at, a, b, dado + 0.02, crown_at - 0.11, hang, [p for p in peeled if p["side"] == side and a <= p["u"] <= b], plaster)
        run(at, -0.0, length, crown_at, CORNICE, paint, "cornice")
        slab(at, 0, length, crown_at, h, 0, 0.004, paint, "frieze")
    ceiling(spec, cfg)
    floor(spec, cfg)


def tiled(at, a, b, top, paint):
    """Delft tiles from a black marble skirting to an oak rail: how a hall was made to be mopped down."""
    black = builders.material({"manor": "marble", "color": [0.016, 0.016, 0.018], "vein": [0.4, 0.38, 0.34], "veins": 0.5})
    run(at, a, b, 0, [(0, 0), (0.028, 0), (0.028, 0.13), (0.02, 0.142), (0.0, 0.142)], black, "marble_skirting")
    ob = slab(at, a, b, 0.13, top, 0, 0.012, {"manor": "delft"}, "tiles")
    for poly in ob.data.polygons:   # laid from the rail down, whole tiles at the top
        for li in poly.loop_indices:
            u = ob.data.uv_layers[0].data[li].uv
            u[1] = u[1] - top
    run(at, a, b, top, DADO, {"manor": "wood", "ph": "dark_wood", "tint": [0.3, 0.24, 0.2], "gloss": 0.6}, "dado_rail")


def wainscot(at, a, b, top, paint):
    """Panelling from the floor to the dado rail: skirting, raised panels about 60 cm wide, the rail."""
    run(at, a, b, 0, SKIRTING, paint, "skirting")
    slab(at, a, b, 0.02, top, 0, 0.008, paint, "dado_ground")
    run(at, a, b, top, DADO, paint, "dado_rail")
    w = b - a
    if w < 0.24 or top < 0.4:
        return
    n = max(1, round(w / 0.62))
    gap = 0.075
    pw = (w - gap * (n + 1)) / n
    shift = lambda u, v, o: at(u, v, o + 0.008)
    for i in range(n):
        u = a + gap + i * (pw + gap)
        rings(shift, u, u + pw, 0.24, top - 0.12, FIELDED, paint, "dado_panel")


def hanging(at, a, b, v0, v1, m, peel, plaster):
    """The silk on the wall above the dado, tacked under a gilt fillet; here and there it has let go."""
    n, rows = max(2, int((b - a) / 0.12)), 22
    r = random.Random(int(a * 977 + v0 * 31))
    ph = r.random() * 50
    verts, faces = [], []
    for j in range(rows + 1):   # it has stretched where it was soaked: a slack belly low down
        v = v0 + (v1 - v0) * j / rows
        sag = math.exp(-((v - v0 - 0.35) / 0.4) ** 2)
        for i in range(n + 1):
            u = a + (b - a) * i / n
            e = min(1.0, min(i, n - i) / 2.0) * min(1.0, min(j, rows - j) / 2.0)
            w = 0.006 + e * (0.004 + 0.018 * sag * (0.5 + noise.noise((u * 2.4, v * 0.9, ph))) + 0.004 * noise.noise((u * 9, v * 2, ph)) * sag)
            verts.append(at(u, v, max(0.004, w)))
    c = n + 1
    faces = [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(rows) for i in range(n)]
    fab("hanging", verts, faces, m, None, 80)
    for v in (v0 + 0.012, v1 - 0.012):
        run(at, a, b, v, FILLET, GILT, "fillet")
    for u, f in ((a + 0.012, 1), (b - 0.012, -1)):
        post(at, u, v0, v1, FILLET, GILT, "fillet", None, f)
    for p in peel:
        peel_off(at, p, m, plaster)


def peel_off(at, p, m, plaster):
    """A length of the hanging that has come away: bare plaster where it was, the cloth folded down over
    itself and curling. p: {"u", "v" (the fold's height), "w", "h" (how much came off)}."""
    r = random.Random(int(p["u"] * 100))
    u0, w, v, h = p["u"] - p["w"] / 2, p["w"], p["v"], p["h"]
    n = 26
    top = [(u0 + w * i / n + 0.012 * noise.noise((i * 0.7, p["u"], 1)), v + h * (0.86 + 0.2 * noise.noise((i * 0.23, p["u"], 5))) * (1 - 0.25 * abs(2 * i / n - 1) ** 3)) for i in range(n + 1)]
    verts = [at(u, v - 0.02, 0.0135) for u, _ in top] + [at(u, t, 0.0135) for u, t in top]
    fab("bare_plaster", verts, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], plaster)
    L, k, n = p["h"] * 0.95, 40, 48
    vs = []
    for j in range(k + 1):   # up off the wall, over the fold, and straight down: wet silk hangs, it doesn't curl
        s = j / k
        for i in range(n + 1):
            q = i / n - 0.5
            rag = 1.0 - 0.16 * abs(noise.noise((q * 4, p["u"], 1))) - 0.05 * abs(noise.noise((q * 21, p["u"], 2)))
            t = s * L * rag
            over = 0.05 + 0.02 * noise.noise((q * 2.5, p["u"], 4))                # (how far it stands off at the fold)
            if t < 0.12:
                y, o = v + 0.045 * math.sin(t / 0.12 * math.pi), 0.016 + over * (1 - math.cos(t / 0.12 * math.pi)) / 2
            else:
                y, o = v - (t - 0.12), 0.016 + over
            slack = min(1.0, t / 0.35)
            fold = math.sin(q * math.tau * (w / 0.13) + 1.6 * noise.noise((q * 2, t * 1.5, p["u"])))
            o += slack * (0.014 * fold + 0.022 * noise.noise((q * 3, t * 2.2, p["u"] + 7)))
            u = p["u"] + q * w * (1 - 0.16 * slack) + 0.05 * slack * t * noise.noise((p["u"], 1, 2)) * 2 + 0.006 * math.cos(q * math.tau * (w / 0.065))
            vs.append(at(u, y, max(0.018, o)))
    c = n + 1
    fab("peeled", vs, [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(k) for i in range(n)],
        p.get("back", {"ph": "rough_linen", "mono": 1.0, "tint": [0.13, 0.11, 0.08], "bevel": 0.0, "grime": 0.7, "dry": True}), None, 180)


def sash(at, a, b, lo, hi, deep, cfg, op):
    """A double-hung window in a panelled reveal: two sashes of small panes, the shutters folded back in
    the lining, a sill board, panelling under it, the architrave round it."""
    paint = cfg.get("paint", PAINT)
    white = cfg.get("sash_paint", {"manor": "paint", "color": [0.42, 0.41, 0.36], "rough": 0.34})
    r = random.Random(int(a * 1000))
    fr = -deep + 0.06          # how far out the frame stands
    for u0, u1, s in ((a, a + 0.055, 1), (b - 0.055, b, -1)):
        slab(at, u0, u1, lo, hi, fr - 0.02, fr + 0.1, white, "box_frame")
    slab(at, a, b, hi - 0.05, hi, fr - 0.02, fr + 0.1, white, "box_frame")
    slab(at, a - 0.02, b + 0.02, lo - 0.05, lo + 0.02, fr - 0.09, fr + 0.1, white, "sill_out")
    cols, rows = op.get("panes", [3, 2])
    mid = lo + (hi - lo) * 0.5
    a1, b1 = a + 0.055, b - 0.055
    for (v0, v1, w) in ((lo + 0.02 + op.get("raised", 0.0), mid + 0.025 + op.get("raised", 0.0), fr + 0.045), (mid - 0.025, hi - 0.05, fr + 0.0)):
        for s0, s1, t0, t1 in ((a1, a1 + 0.05, v0, v1), (b1 - 0.05, b1, v0, v1), (a1, b1, v0, v0 + 0.07), (a1, b1, v1 - 0.05, v1)):
            slab(at, s0, s1, t0, t1, w, w + 0.038, white, "sash")
        g0, g1, h0, h1 = a1 + 0.05, b1 - 0.05, v0 + 0.07, v1 - 0.05
        for i in range(1, cols):
            u = g0 + (g1 - g0) * i / cols
            post(at, u, h0, h1, [(w + 0.004, -0.011), (w + 0.026, -0.011), (w + 0.036, -0.004), (w + 0.036, 0.004), (w + 0.026, 0.011), (w + 0.004, 0.011)], white, "bar")
        for j in range(1, rows):
            v = h0 + (h1 - h0) * j / rows
            run(at, g0, g1, v, [(w + 0.004, -0.011), (w + 0.026, -0.011), (w + 0.036, -0.004), (w + 0.036, 0.004), (w + 0.026, 0.011), (w + 0.004, 0.011)], white, "bar")
        for i in range(cols):   # each pane hand-blown, set a hair out of true, so the street breaks up across them
            for j in range(rows):
                if (i, j, w > fr + 0.02) in [tuple(x) for x in op.get("missing", [])]:
                    continue
                p0, p1 = g0 + (g1 - g0) * i / cols, g0 + (g1 - g0) * (i + 1) / cols
                q0, q1 = h0 + (h1 - h0) * j / rows, h0 + (h1 - h0) * (j + 1) / rows
                e = [r.gauss(0, 0.0018) for _ in range(4)]
                fab("pane", [at(p0, q0, w + 0.014 + e[0]), at(p1, q0, w + 0.014 + e[1]), at(p1, q1, w + 0.014 + e[2]), at(p0, q1, w + 0.014 + e[3])], [(0, 1, 2, 3)], PANE)
    if op.get("tape"):   # an X of parcel tape across the lower sash: the forecast said wind, not water
        for (u0, v0), (u1, v1) in (((a1 + 0.06, lo + 0.1), (b1 - 0.06, mid - 0.02)), ((b1 - 0.06, lo + 0.1), (a1 + 0.06, mid - 0.02))):
            du, dv = u1 - u0, v1 - v0
            L = math.hypot(du, dv)
            nu, nv = -dv / L * 0.024, du / L * 0.024
            fab("tape", [at(u0 - nu, v0 - nv, fr + 0.088), at(u0 + nu, v0 + nv, fr + 0.088), at(u1 + nu, v1 + nv, fr + 0.088), at(u1 - nu, v1 - nv, fr + 0.088)],
                [(0, 1, 2, 3)], {"color": [0.32, 0.2, 0.09], "rough": 0.35, "noise": 0.2, "bevel": 0.0, "grime": 0.0})
    inner = fr + 0.1
    for u, s in ((a, 1), (b, -1)):   # the reveal, and the shutter leaf standing off it
        slab(at, u - 0.012 if s > 0 else u, u if s > 0 else u + 0.012, lo, hi, inner, 0.0, paint, "lining")
        ang = math.radians(op.get("shutter", [78, 70])[0 if s > 0 else 1] + r.uniform(-4, 4))   # from the window's plane
        hu, hw = u + s * 0.02, inner + 0.012
        def leaf(uu, vv, ww, s=s, hu=hu, hw=hw, ang=ang):
            return at(hu + s * (uu * math.cos(ang) - ww * math.sin(ang)), vv, hw + uu * math.sin(ang) + ww * math.cos(ang))
        lw = op.get("leaf", (b - a) / 4 - 0.02)
        slab(leaf, 0, lw, lo + 0.02, hi - 0.02, -0.014, 0.014, paint, "shutter")
        for face in (1, -1):
            f = lambda uu, vv, ww, face=face: leaf(uu, vv, face * (0.014 + ww))
            for v0, v1 in ((lo + 0.09, lo + (hi - lo) * 0.36), (lo + (hi - lo) * 0.36 + 0.07, hi - 0.09)):
                rings(f, 0.05, lw - 0.05, v0, v1, FIELDED[:6] + [(0.06, 0.006)], paint, "shutter_panel")
    slab(at, a, b, hi, hi + 0.01, inner, 0.0, paint, "head_lining")
    slab(at, a - 0.13, b + 0.13, lo - 0.03, lo + 0.006, inner - 0.01, 0.075, paint, "sill_board")
    if lo > 0.3:
        run(at, a - 0.13, b + 0.13, 0, SKIRTING, paint, "skirting")
        rings(lambda u, v, w: at(u, v, w + 0.006), a + 0.04, b - 0.04, 0.2, lo - 0.05, FIELDED, paint, "apron")
        slab(at, a - 0.13, b + 0.13, 0.02, lo, 0, 0.006, paint, "apron_ground")
    architrave(at, a, b, lo + 0.006, hi, paint)


def architrave(at, a, b, lo, hi, m, width=1.0):
    """The moulded casing round an opening: up one side, over, and down the other, mitred."""
    n = len(ARCHITRAVE)
    verts = []
    for du, w in ARCHITRAVE:
        o = du * width
        verts += [at(a - o, lo, w), at(a - o, hi + o, w), at(b + o, hi + o, w), at(b + o, lo, w)]
    faces = [(4 * k + i, 4 * k + i + 1, 4 * k + 5 + i, 4 * k + 4 + i) for k in range(n - 1) for i in range(3)]
    return fab("architrave", verts, faces, m)


def doorway(at, a, b, hi, deep, cfg, op, live):
    """A door's casing on plinth blocks, its lining, and the overdoor: a small panel under its own shelf."""
    paint = cfg.get("paint", PAINT)
    architrave(at, a, b, 0.2, hi, paint)
    for u, s in ((a, -1), (b, 1)):
        slab(at, min(u, u + s * 0.145), max(u, u + s * 0.145), 0, 0.21, 0, 0.05, paint, "plinth_block")
        slab(at, min(u, u - s * 0.012), max(u, u - s * 0.012), 0, hi, -deep, 0.0, paint, "door_lining")
    slab(at, a, b, hi - 0.012, hi, -deep, 0.0, paint, "door_lining")
    if not live:
        slab(at, a, b, 0, hi, -0.12, -0.07, paint, "door_leaf")
        f = lambda u, v, w: at(u, v, w - 0.07)
        for v0, v1 in ((0.2, 0.86), (1.0, hi - 0.14)):
            rings(f, a + 0.12, b - 0.12, v0, v1, FIELDED, paint, "door_panel")
    if op.get("overdoor", True) and hi < cfg.get("crown", 9) - 0.5:
        top = min(hi + 0.86, cfg.get("crown", 9) - 0.14)
        run(at, a - 0.18, b + 0.18, hi + 0.2, DADO, paint, "overdoor_shelf")
        rings(at, a - 0.06, b + 0.06, hi + 0.27, top, [(0, 0), (0, 0.03), (0.015, 0.036), (0.045, 0.02), (0.055, 0.02), (0.06, 0.012)], GILT, "overdoor_frame",
              cap_mat=op.get("overdoor_picture", {"manor": "picture", "image": "breach", "value": 0.8}))


def front_door(at, a, b, hi, deep, cfg, op):
    """The street door: one broad green leaf, two small barred lights in it, a brass letter plate, and
    over it the fanlight with its levensboom, the carved tree of life Amsterdam puts over its doors."""
    paint = cfg.get("paint", PAINT)
    green = op.get("paint", {"manor": "paint", "color": [0.022, 0.05, 0.034], "rough": 0.22, "flake": 1.0})
    brass, iron = builders.material(kit.BRASS), builders.material({"color": [0.02, 0.02, 0.02], "rough": 0.5, "metal": 0.6, "noise": 0.2})
    dh = op.get("door_h", 2.42)                 # the leaf's height; the fanlight above it to `hi`
    architrave(at, a, b, 0.2, hi, paint)
    for u, s in ((a, -1), (b, 1)):
        slab(at, min(u, u + s * 0.145), max(u, u + s * 0.145), 0, 0.21, 0, 0.05, paint, "plinth_block")
        slab(at, min(u, u - s * 0.045), max(u, u - s * 0.045), 0, hi, -deep, 0.0, paint, "frame")
    slab(at, a, b, hi - 0.04, hi, -deep, 0, paint, "frame")
    slab(at, a, b, dh, dh + 0.075, -0.2, -0.05, paint, "transom")
    run(lambda u, v, w: at(u, v, w - 0.05), a, b, dh + 0.04, DADO, paint, "transom_rail")
    a0, b0, w0 = a + 0.05, b - 0.05, -0.17
    f = lambda u, v, w: at(u, v, w0 + w)
    m, st = (a0 + b0) / 2, 0.12
    lights = [(a0 + st, m - 0.045, 1.3, 2.18), (m + 0.045, b0 - st, 1.3, 2.18)]
    for u0, u1, v0, v1 in ((a0, a0 + st, 0.012, dh), (b0 - st, b0, 0.012, dh), (m - 0.045, m + 0.045, 0.012, dh), (a0, b0, 0.012, 0.24), (a0, b0, 1.12, 1.3), (a0, b0, 2.18, dh)):
        slab(f, u0, u1, v0, v1, 0.0, 0.055, green, "leaf")
    for u0, u1, v0, v1 in lights:               # the barred lights
        rings(lambda u, v, w: f(u, v, w + 0.055), u0 - 0.02, u1 + 0.02, v0 - 0.02, v1 + 0.02, [(0, 0), (0, 0.014), (0.01, 0.018), (0.024, 0.0)], green, "bead", cap=False)
        fab("pane", [f(u0, v0, 0.02), f(u1, v0, 0.02), f(u1, v1, 0.02), f(u0, v1, 0.02)], [(0, 1, 2, 3)], PANE)
        for i in range(1, 5):
            u = u0 + (u1 - u0) * i / 5
            tube([f(u, v0, -0.02), f(u, v1, -0.02)], 0.007, iron)
        for k in range(4):                      # a scroll between the bars
            v = v0 + (v1 - v0) * (k + 0.5) / 4
            scroll(lambda x, y: f(x, y, -0.02), (u0 + u1) / 2, v, 0.085, 1.4, 1 if k % 2 else -1, 0.005, iron)
    for u0, u1 in ((a0 + st, m - 0.045), (m + 0.045, b0 - st)):
        slab(f, u0, u1, 0.24, 1.12, 0.005, 0.03, green, "field")
        rings(lambda u, v, w: f(u, v, w + 0.03), u0, u1, 0.24, 1.12, [(0, 0.025), (0.012, 0.018), (0.022, 0.0), (0.06, 0.0), (0.09, 0.016), (0.1, 0.018)], green, "field_panel")
    slab(f, m - 0.16, m + 0.16, 1.17, 1.25, 0.055, 0.061, brass, "letter_plate")
    for v in (0.55, 1.75):                      # strap hinges and two shot bolts
        slab(f, a0 - 0.02, a0 + 0.2, v, v + 0.045, 0.055, 0.062, iron, "hinge")
    for v0, v1 in ((0.03, 0.34), (2.02, 2.36)):
        tube([f(b0 - 0.05, v0, 0.075), f(b0 - 0.05, v1, 0.075)], 0.009, iron)
        slab(f, b0 - 0.08, b0 - 0.02, (v0 + v1) / 2 - 0.03, (v0 + v1) / 2 + 0.03, 0.055, 0.068, iron, "bolt_plate")
    slab(f, b0 - 0.11, b0 - 0.025, 1.0, 1.1, 0.055, 0.075, iron, "lock")
    # the fanlight
    y0, y1 = dh + 0.075, hi - 0.04
    slab(at, a + 0.045, b - 0.045, y0, y0 + 0.03, -0.17, -0.1, paint, "fan_frame")
    slab(at, a + 0.045, b - 0.045, y1 - 0.03, y1, -0.17, -0.1, paint, "fan_frame")
    fab("pane", [at(a, y0, -0.15), at(b, y0, -0.15), at(b, y1, -0.15), at(a, y1, -0.15)], [(0, 1, 2, 3)], PANE)
    levensboom(lambda x, y: at(x, y, -0.125), (a + b) / 2, y0 + 0.02, (b - a) / 2 - 0.05, y1 - y0 - 0.04, builders.material(op.get("tree", {"manor": "paint", "color": [0.45, 0.43, 0.36]})))


def tube(pts, r, m, n=8, name="tube"):
    """A round bar along points (closed ends don't matter at this size)."""
    vs, k = [], len(pts)
    P = [Vector(p) for p in pts]
    for i, p in enumerate(P):
        t = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized()
        a = t.cross(Vector((0.13, 0.31, 0.94))).normalized()
        b = t.cross(a)
        rr = r[i] if isinstance(r, (list, tuple)) else r
        vs += [tuple(p + (a * math.cos(2 * math.pi * j / n) + b * math.sin(2 * math.pi * j / n)) * rr) for j in range(n)]
    return fab(name, vs, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)], m, None, 180)


def scroll(at, cx, cy, size, turns, hand, r, m):
    """An S of iron: a spiral at each end, the lower turned the other way."""
    pts = []
    for s in (1, -1):
        half = []
        for i in range(27):
            t = i / 26
            a = math.pi / 2 - hand * s * t * turns * 2 * math.pi
            q = size / 2 * (1 - 0.86 * t)
            half.append((cx + q * math.cos(a) * (1 if s > 0 else 1) * 0.9, cy + s * (size / 2) + s * (q * math.sin(a) - size / 2) * 1.0))
        pts += list(reversed(half)) if s > 0 else half
    return tube([at(*p) for p in pts], r, m, 6)


def levensboom(at, cx, y0, half, h, m):
    """The tree: a trunk out of a vase, branches curling away either side, each ending in a tight volute
    with a leaf at its shoulder, the crown a palmette."""
    r = 0.011
    tube([at(cx, y0 + h * t) for t in (0, 0.2, 0.45, 0.7, 0.9)], [0.02, 0.015, 0.013, 0.011, 0.008], m)
    tube([at(cx - 0.05, y0), at(cx - 0.06, y0 + 0.05), at(cx - 0.02, y0 + 0.1), at(cx, y0 + 0.12)], r, m)
    tube([at(cx + 0.05, y0), at(cx + 0.06, y0 + 0.05), at(cx + 0.02, y0 + 0.1), at(cx, y0 + 0.12)], r, m)
    for s in (-1, 1):
        for root, reach, rise, size in ((0.16, 0.96, 0.1, 0.17), (0.34, 0.74, 0.44, 0.15), (0.52, 0.46, 0.72, 0.12), (0.7, 0.2, 0.9, 0.075)):
            px, py = cx, y0 + h * root
            ex, ey = cx + s * half * reach - s * size * 0.55 * 0.6, y0 + h * rise
            pts = []
            for i in range(13):
                t = i / 12
                pts.append((px + (ex - px) * t, py + (ey - py) * t + 0.09 * math.sin(math.pi * t) * (1 if rise > root else -1)))
            c, q = (ex, ey - size * 0.3), size * 0.3
            for i in range(1, 30):              # ... and curls in on itself
                t = i / 29
                a = math.pi / 2 - s * t * 1.6 * 2 * math.pi
                qq = q * (1 - 0.8 * t)
                pts.append((c[0] + qq * math.cos(a), c[1] + qq * math.sin(a)))
            tube([at(*p) for p in pts], [r * (1 - 0.5 * i / len(pts)) for i in range(len(pts))], m)
            for k, (fx, up) in enumerate(((0.45, 1), (0.72, -1))):   # leaves
                i = int(12 * fx)
                x, y = pts[i]
                lf = [(x, y), (x + s * 0.035, y + up * 0.045), (x + s * 0.085, y + up * 0.055), (x + s * 0.05, y + up * 0.015)]
                fab("leaf", [at(*p) for p in lf], [(0, 1, 2, 3)], m)
    for k in range(-2, 3):
        a = math.pi / 2 + k * 0.42
        tube([at(cx, y0 + h * 0.86), at(cx + 0.05 * math.cos(a), y0 + h * 0.86 + 0.05 * math.sin(a)), at(cx + 0.085 * math.cos(a), y0 + h * 0.86 + 0.075 * math.sin(a))], [0.006, 0.011, 0.003], m)


def ceiling(spec, cfg):
    """Moer- en kinderbinten: great beams across, small joists on them, boards over those."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    h = spec["height"]
    c = cfg.get("beams", {})
    wood = builders.material(c.get("material", OAK))
    jd, bd, bw = 0.1, c.get("depth", 0.3), c.get("width", 0.24)
    boards = builders.material(c.get("boards", {"manor": "wood", "ph": "old_wood_floor", "tint": [0.62, 0.5, 0.4], "gloss": 0.15, "rot": math.pi / 2}))
    builders.box_aabb("ceiling", (x0 - 0.3, h, z0 - 0.3), (x1 + 0.3, h + 0.2, z1 + 0.3), boards)
    x = x0 + 0.14
    while x < x1:
        builders.box_aabb("joist", (x - 0.045, h - jd, z0), (x + 0.045, h, z1), wood)
        x += 0.29
    n = c.get("count", 4)
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        edge = [(-bw / 2, 0), (-bw / 2, -bd + 0.045)] + [(-bw / 2 + o, -bd + 0.045 - y) for o, y in ((0.008, 0.008), (0.012, 0.022), (0.03, 0.038), (0.045, 0.045))]
        sec = edge + [(-u, v) for u, v in reversed(edge)]
        vs = [(x, h - jd + v, z + u) for x in (x0, x1) for u, v in sec]
        m = len(sec)
        fab("beam", vs, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1))], wood)
        for xw, s in ((x0, 1), (x1, -1)) if c.get("corbels", True) else ():   # its corbel: a scrolled bracket against the wall
            prof = [(0, 0), (0.52, 0), (0.5, -0.035), (0.42, -0.05)] + [(0.42 - 0.3 * i / 8, -0.05 - 0.15 * math.sin(math.pi / 2 * i / 8) ** 2) for i in range(1, 9)] + [(0.1, -0.25), (0.06, -0.29), (0, -0.3)]
            q = len(prof)
            vs = [(xw + s * o, h - jd - bd + v, z + u) for u in (-bw / 2 + 0.02, bw / 2 - 0.02) for o, v in prof]
            fab("corbel", vs, [(i, (i + 1) % q, q + (i + 1) % q, q + i) for i in range(q)] + [tuple(range(q)), tuple(range(2 * q - 1, q - 1, -1))], wood)


def floor(spec, cfg):
    """Oak planks 18 to 26 cm wide, each its own shade, cupped and sprung by the water, and the film of
    water lying in the low places ("water": its level in metres; none: a dry floor)."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    r = random.Random(spec["id"] + " floor")
    f = cfg.get("floor", {})
    if f.get("kind", "planks") == "marble":
        return marble_floor(spec, cfg)
    if f.get("kind") == "parquet":
        return parquet(spec, cfg, r)
    x0, x1, z0, z1 = x0 - 0.16, x1 + 0.16, z0 - 0.16, z1 + 0.16
    verts, faces, uvs, tones = [], [], [], []
    def swell(x, z):   # the whole floor has moved: hollows a few millimetres deep and a metre or two across
        return 0.011 * noise.noise((x * 0.55, z * 0.45, 3.0)) + 0.005 * noise.noise((x * 1.7, z * 1.1, 8.0))
    x = x0
    while x < x1 - 0.02:
        w = min(r.uniform(0.18, 0.26), x1 - x)
        z = z0 - r.uniform(0, 1.8)
        while z < z1:
            L = r.uniform(1.9, 3.8)
            a, b = max(z, z0), min(z + L, z1)
            z += L
            if b - a < 0.05:
                continue
            cup, tilt, spring = r.uniform(0.0004, 0.0035), r.gauss(0, 0.0014), r.gauss(0, 0.0012)
            tu, tv, tone = r.random() * 3, r.random() * 3, r.random()
            m = max(1, int((b - a) / 0.3))
            across = [(-1.0, -0.02), (-1.0, -0.0025), (-0.965, 0.0), (-0.5, None), (0.0, None), (0.5, None), (0.965, 0.0), (1.0, -0.0025), (1.0, -0.02)]
            base = len(verts)
            for j in range(m + 1):
                zz = a + 0.0012 + (b - a - 0.0024) * j / m
                for s, dy in across:
                    xx = x + w / 2 + s * (w / 2 - 0.0012)
                    y = swell(xx, zz) + tilt * s + spring * math.cos(math.pi * (2 * j / m - 1)) + cup * (s * s)
                    verts.append((xx, y + (dy or 0.0) - 0.0015, zz))
            k = len(across)
            for j in range(m):
                for i in range(k - 1):
                    q = (base + j * k + i, base + j * k + i + 1, base + (j + 1) * k + i + 1, base + (j + 1) * k + i)
                    faces.append(q)
                    uvs.append([(tu + (verts[c][2] - a), tv + (verts[c][0] - x)) for c in q])
                    tones.append(tone)
        x += w
    from roomspec import g2b
    me = bpy.data.meshes.new("planks")
    me.from_pydata([g2b(v) for v in verts], [], faces)
    uv, tone = me.uv_layers.new(name="UVMap"), me.color_attributes.new("tone", "FLOAT_COLOR", "CORNER")
    for poly, puv, t in zip(me.polygons, uvs, tones):
        poly.use_smooth = True
        for li, c in zip(poly.loop_indices, puv):
            uv.data[li].uv = c
            tone.data[li].color = (t, t, t, 1)
    me.set_sharp_from_angle(angle=math.radians(30))
    me.materials.append(builders.material(f.get("material", {"manor": "planks"})))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("planks", me))
    builders.box_aabb("subfloor", (x0, -0.2, z0), (x1, -0.021, z1), builders.material("soot"))
    film(spec, cfg)


def parquet(spec, cfg, r):
    """Oak blocks laid herringbone in a border, which the water got under: most lie a hair proud or tipped,
    some have floated off, and where the wood swelled with nowhere to go it stands up in a ridge.
    "ridge": [x, z, degrees, length]; "holes": [[x, z, radius]]."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    f = cfg["floor"]
    L, W = 0.49, 0.07
    holes = f.get("holes", [])
    rx, rz, ra, rl = f.get("ridge", [0, 0, 0, 0])
    ca, sa = math.cos(math.radians(ra)), math.sin(math.radians(ra))
    verts, faces, uvs, tones = [], [], [], []
    def lift(x, z):
        y = 0.007 * noise.noise((x * 0.6, z * 0.5, 3.0)) + 0.003 * noise.noise((x * 1.9, z * 1.4, 8.0))
        if rl:
            u, v = (x - rx) * ca + (z - rz) * sa, -(x - rx) * sa + (z - rz) * ca
            y += 0.075 * max(0.0, 1 - abs(v + 0.04 * math.sin(u * 3)) / 0.26) * max(0.0, 1 - (u / (rl / 2)) ** 2) ** 0.7
        return y
    def block(cx, cz, ang, L, W, border=False):
        gone = min((math.hypot(cx - hx, cz - hz) - hr for hx, hz, hr in holes), default=9)
        if gone < 0 and r.random() < 0.86:
            return
        loose = 1.0 if gone < 0.25 else 0.35
        c, s = math.cos(ang), math.sin(ang)
        tu, tv, tone = r.random() * 3, r.random() * 3, r.random()
        tip, roll, y = r.gauss(0, 0.004 * loose), r.gauss(0, 0.011 * loose), abs(r.gauss(0, 0.0018 * loose))
        base, g, e = len(verts), 0.0008, 0.002
        for u, v, dy in [(su * (L / 2 - g - k), sv * (W / 2 - g - k), -0.018 * (k == 0) * 1.0 if k == 0 else 0.0) for k in (0, e) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]:
            x, z = cx + u * c - v * s, cz + u * s + v * c
            verts.append((min(max(x, x0 - 0.1), x1 + 0.1), lift(x, z) + y + dy + tip * u / L * 4 + roll * v / W * 0.3, min(max(z, z0 - 0.1), z1 + 0.1)))
        for q in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            faces.append(tuple(base + i for i in q))
            loc = {0: (0, 0), 1: (L, 0), 2: (L, W), 3: (0, W)}
            uvs.append([(tu + loc[i % 4][0], tv + loc[i % 4][1]) for i in q])
            tones.append(tone)
    step = W * math.sqrt(2)
    a = math.pi / 4
    run_, off = L / math.sqrt(2), (L - W) / 2 / math.sqrt(2)
    m = int((z1 - z0) / step) + 8
    for col in range(-1, int((x1 - x0) / (2 * run_)) + 2):
        for i in range(-6, m):
            x, z = x0 + col * 2 * run_, z0 + i * step
            block(x + run_ / 2, z, a, L, W)
            block(x + run_ * 1.5 - W / math.sqrt(2) / 2, z + W / math.sqrt(2) / 2, -a, L, W)
    me = bpy.data.meshes.new("parquet")
    from roomspec import g2b
    me.from_pydata([g2b(v) for v in verts], [], faces)
    uv, tone = me.uv_layers.new(name="UVMap"), me.color_attributes.new("tone", "FLOAT_COLOR", "CORNER")
    for poly, puv, t in zip(me.polygons, uvs, tones):
        for li, c in zip(poly.loop_indices, puv):
            uv.data[li].uv = c
            tone.data[li].color = (t, t, t, 1)
    me.materials.append(builders.material(f.get("material", {"manor": "planks"})))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("parquet", me))
    builders.box_aabb("subfloor", (x0 - 0.16, -0.2, z0 - 0.16), (x1 + 0.16, -0.016, z1 + 0.16), builders.material({"color": [0.05, 0.04, 0.03], "rough": 0.9, "noise": 0.5, "bevel": 0.0}))
    film(spec, cfg)


def marble_floor(spec, cfg):
    """The hall's slabs: white and black marble laid diagonally or square, each a hair out of level."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    f = cfg["floor"]
    s = f.get("slab", 0.42)
    r = random.Random(spec["id"] + " slabs")
    mats = [builders.material(m) for m in f.get("materials", [{"manor": "marble", "color": [0.5, 0.49, 0.46], "vein": [0.2, 0.2, 0.21], "rough": 0.12},
                                                                 {"manor": "marble", "color": [0.016, 0.016, 0.018], "vein": [0.42, 0.4, 0.36], "veins": 0.55, "rough": 0.1}])]
    nx, nz = math.ceil((x1 - x0 + 0.3) / s), math.ceil((z1 - z0 + 0.3) / s)
    ox = x0 - 0.15 - (nx * s - (x1 - x0 + 0.3)) / 2
    sets = [([], []), ([], [])]
    for i in range(nx):
        for j in range(nz):
            a, c = ox + i * s, z0 - 0.15 + j * s
            tx, tz, dy = r.gauss(0, 0.0022), r.gauss(0, 0.0022), r.gauss(0, 0.0012)
            v, fc = sets[(i + j) % 2]
            b = len(v)
            low = lambda x, z: 0.006 * noise.noise((x * 0.6, z * 0.5, 2.0))
            for inset, y in ((0.0012, -0.003), (0.0032, 0.0)):
                for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    xx, zz = a + s / 2 + sx * (s / 2 - inset), c + s / 2 + sz * (s / 2 - inset)
                    v.append((xx, y + dy + tx * sx + tz * sz + low(a + s / 2, c + s / 2) - 0.0015, zz))
            fc += [(b + 4, b + 5, b + 6, b + 7)] + [(b + k, b + (k + 1) % 4, b + 4 + (k + 1) % 4, b + 4 + k) for k in range(4)]
    for (v, fc), m in zip(sets, mats):
        fab("slabs", v, fc, m, None, 20)
    builders.box_aabb("bed", (x0 - 0.15, -0.2, z0 - 0.15), (x1 + 0.15, -0.012, z1 + 0.15), builders.material({"color": [0.05, 0.045, 0.04], "rough": 0.9}))
    film(spec, cfg)


def sunk(name, lo, hi, y, swell, m):
    """A stretch of road that has settled: its bricks a sheet with hollows `swell` metres deep in it, for
    water to stand in."""
    (x0, z0), (x1, z1) = lo, hi
    x0, x1 = max(x0, -20.0), min(x1, 70.0)      # (fine enough to hold puddles, only where they're seen)
    nx, nz = int((x1 - x0) / 0.16), int((z1 - z0) / 0.16)
    vs = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz
            crown = 0.45 * swell * math.cos(math.pi * (2 * j / nz - 1) * 0.5)          # (higher in the middle, wheel ruts either side)
            vs.append((x, y + crown + swell * (0.75 * noise.noise((x * 0.42, z * 0.55, 1.0)) + 0.35 * noise.noise((x * 1.5, z * 1.4, 4.0)) + 0.06 * noise.noise((x * 7, z * 7, 6.0))), z))
    c = nx + 1
    return fab(name, vs, [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(nz) for i in range(nx)], m, None, 180)


def film(spec, cfg):
    level = cfg.get("water")
    if level is None:
        return
    (x0, z0), (x1, z1) = cfg.get("water_box") or (spec["bounds"]["min"], spec["bounds"]["max"])
    x0, x1, z0, z1 = x0 - 0.15, x1 + 0.15, z0 - 0.15, z1 + 0.15
    ob = fab("water_film", [(x0, level, z0), (x0, level, z1), (x1, level, z1), (x1, level, z0)], [(0, 1, 2, 3)], cfg.get("film", FILM))
    ob.pass_index = WET_INDEX
