# damned_waters/tools/blender/bureau.py
# Purpose: the police post on the Rokin: the front counter behind its glass, the barred gate and the corridor of cells behind it with a lamp
# still burning in there, the armoury's cage and its empty rifle racks, and the small things of an office that was left in a minute.
#   {"type": "loket", "size": [5.4, 1.08, 0.72], "seed"}                 the counter, facing +z; glass over it from "glass": [x0, x1] (local)
#   {"type": "tralies", "size": [2.4, 2.5, 0.12]}                        bars across an opening, a gate in them, shut
#   {"type": "cellengang", "size": [2.4, 2.7, 5.4]}                      stands behind an opening, running back to -z; "stand": where its lamp is
#   {"type": "kooiwand", "size": [3.0, 2.5, 0.06], "door": [x, w, deg]}  a run of steel mesh; the door in it, standing open
#   {"type": "wapenrek", "size": [1.8, 1.5, 0.35]}                       an empty rack: the chain cut, one cable lock still shut on nothing
#   {"type": "ladekast", "size": [0.47, 1.35, 0.62], "out": [0, .4, .7, 0]}   a filing cabinet, how far each drawer is out
#   {"type": "werkplek", "size": [1.6, 0.76, 0.8], "seed"}               a steel desk with a screen, a phone off its hook, trays
#   {"type": "wachtbank", "size": [2.2, 0.8, 0.55]}                      four moulded seats on one beam
#   {"type": "emaille", "size": [0.6, 0.2, 0.02], "text"}                an enamelled plate
#   {"type": "zaklamp", "size": [0.06, 0.06, 0.28]}                      a torch on the floor, still on: its beam goes out along +z
#
# ELI5: a lock-up seen from outside. The bars are only frightening because the light is on the other side of them.
import math
import random

from mathutils import Matrix, Vector

import builders
import combino
import kit
import manor
import metro
import street
import zakelijk  # noqa: F401  (its tiles)

BLUE = {"manor": "paint", "color": [0.018, 0.034, 0.085], "rough": 0.3}
IRON = {"color": [0.055, 0.06, 0.066], "rough": 0.42, "metal": 0.6, "noise": 0.5, "rust": 0.12, "grime": 0.8, "bevel": 0.0}
STAAL = {"color": [0.36, 0.37, 0.37], "rough": 0.34, "metal": 0.95, "noise": 0.5, "grime": 0.8, "rust": 0.2, "bevel": 0.0}
KAST = {"color": [0.13, 0.155, 0.13], "rough": 0.42, "noise": 0.4, "grime": 0.8, "rust": 0.5, "silt": 0.8, "bevel": 0.0}
PAPER = {"color": [0.5, 0.47, 0.39], "rough": 0.8, "noise": 0.3, "bevel": 0.0}
ZWART = {"color": [0.014, 0.014, 0.015], "rough": 0.4, "noise": 0.3, "bevel": 0.0}
M = builders.material


def sheets(root, r, x, y, z, n, spread=0.02, a=0.21, b=0.297):
    """A pile of forms, not quite square on each other."""
    paper = M(PAPER)
    for i in range(n):
        ob = kit.soft(root, "formulier", (x + r.gauss(0, spread), y + 0.0015 + 0.0032 * i, z + r.gauss(0, spread)), (a, 0.0028, b), paper, 0.0005, 1)
        ob.rotation_euler[2] = r.gauss(0, 0.09)


def telephone(root, r, x, y, z, yaw=0.0, off=True):
    """A desk telephone; its receiver lies beside it on its curly cord."""
    e = builders.empty_at("telefoon", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((x, y, z)), (0, 0, math.radians(yaw))
    black = M(ZWART)
    kit.prism(e, "toestel", [(-0.1, 0.0), (0.1, 0.0), (0.1, 0.03), (-0.1, 0.075)], 0.19, black, ((-0.095, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0)))
    keys = street.Acc()
    for i in range(3):
        for j in range(4):
            u, v = -0.01 + i * 0.024, -0.03 + j * 0.022
            y0 = 0.075 - (v + 0.1) * 0.225
            keys.box((u, y0, v), (u + 0.017, y0 + 0.008, v + 0.014))
    keys.build("toetsen", M({"color": [0.4, 0.4, 0.38], "rough": 0.5, "bevel": 0.0}), e, False)
    q = (0.19, 0.02, 0.05) if off else (-0.065, 0.075, 0.0)
    P = [(q[0], q[1] + 0.012, q[2] - 0.1), (q[0], q[1] + 0.03, q[2] - 0.05), (q[0], q[1] + 0.03, q[2] + 0.05), (q[0], q[1] + 0.012, q[2] + 0.1)]
    manor.tube(P, 0.015, black, 10, "hoorn").parent = e
    for s in (-1, 1):
        kit.lathe(e, "schelp", [(0.0, -0.016), (0.027, -0.014), (0.027, 0.004), (0.016, 0.018), (0.0, 0.02)], black, (q[0], q[1], q[2] + s * 0.09), 16)
    turns = 26
    A, B = Vector((-0.08, 0.02, 0.09)), Vector((q[0], q[1], q[2] + 0.11))
    manor.tube([tuple(A.lerp(B, i / (turns * 8)) + Vector((0.008 * math.cos(i * math.pi / 4), 0.006 + 0.008 * math.sin(i * math.pi / 4) - 0.0 * i, 0.05 * math.sin(math.pi * i / (turns * 8))))) for i in range(turns * 8 + 1)], 0.0022, black, 5, "snoer").parent = e


# ── The front counter ────────────────────────────────────────────────────────────
def loket(root, p, w, h, d):
    """Oak panels on a tiled foot, a worn linoleum top with a brass edge, and laminated glass on steel posts over most of it, with a
    slot under it to push papers through and a ring of holes to talk through."""
    r = random.Random(p.get("seed", 3))
    oak = M({"manor": "wood", "ph": "dark_wood", "tint": [0.78, 0.56, 0.36], "gloss": 0.5, "scale": 0.9, "bevel": 0.003})
    foot, steel, brass = M({"manor": "tegel", "color": [0.03, 0.05, 0.1]}), M(STAAL), M({"color": [0.5, 0.36, 0.13], "rough": 0.3, "metal": 1.0, "noise": 0.5, "grime": 0.6, "bevel": 0.0})
    top = M({"color": [0.028, 0.05, 0.036], "color2": [0.05, 0.075, 0.055], "rough": 0.32, "noise": 0.6, "grime": 0.6, "bevel": 0.0})
    kit.soft(root, "romp", (0, h / 2, 0), (w - 0.06, h - 0.06, d - 0.1), oak, 0.006, 2)
    F = lambda u, v, q: (u, v, d / 2 - 0.05 + q)
    manor.slab(F, -w / 2, w / 2, 0.0, 0.3, 0.0, 0.018, foot, "tegelvoet", root)
    n = max(3, round(w / 0.62))
    for i in range(n):
        a, b = -w / 2 + 0.05 + (w - 0.1) * i / n, -w / 2 + 0.05 + (w - 0.1) * (i + 1) / n
        manor.rings(F, a + 0.035, b - 0.035, 0.37, h - 0.13, manor.FIELDED, oak, "paneel", root)
    for s in (-1, 1):
        E = lambda u, v, q, s=s: (s * (w / 2 - 0.03 + q), v, s * -u)
        manor.slab(E, -d / 2 + 0.05, d / 2 - 0.03, 0.0, 0.3, 0.0, 0.018, foot, "tegelvoet", root)
        manor.rings(E, -d / 2 + 0.11, d / 2 - 0.11, 0.37, h - 0.13, manor.FIELDED, oak, "paneel", root)
    kit.soft(root, "blad", (0, h - 0.02, 0), (w + 0.06, 0.04, d + 0.06), top, 0.006, 3)
    manor.tube([(-w / 2 - 0.03, h - 0.02, d / 2 + 0.031), (w / 2 + 0.03, h - 0.02, d / 2 + 0.031)], 0.015, brass, 8, "bies").parent = root
    g0, g1 = p.get("glass", [-w / 2, w / 2 - 1.2])
    high, m = p.get("high", 2.15), max(2, round((g1 - g0) / 1.15))
    glass = combino._glass("loketglas", (0.86, 0.94, 0.9), 0.22)
    for i in range(m + 1):
        x = g0 + (g1 - g0) * i / m
        kit.soft(root, "stijl", (x, (h + high) / 2, 0.1), (0.04, high - h, 0.05), steel, 0.004, 2)
        kit.soft(root, "voetplaat", (x, h + 0.004, 0.1), (0.12, 0.008, 0.12), steel, 0.002, 1)
    kit.soft(root, "bovenregel", ((g0 + g1) / 2, high, 0.1), (g1 - g0 + 0.04, 0.045, 0.055), steel, 0.004, 2)
    for i in range(m):
        a, b = g0 + (g1 - g0) * i / m + 0.02, g0 + (g1 - g0) * (i + 1) / m - 0.02
        kit.mesh("ruit", [(a, h + 0.13, 0.1), (b, h + 0.13, 0.1), (b, high - 0.02, 0.1), (a, high - 0.02, 0.1)], [(0, 1, 2, 3)], glass, root).visible_shadow = False
        kit.soft(root, "onderregel", ((a + b) / 2, h + 0.125, 0.1), (b - a, 0.018, 0.03), steel, 0.002, 1)
        c = Vector(((a + b) / 2, h + 0.45, 0.108))
        rose = kit.lathe(root, "spreekrooster", [(0.0, 0.0), (0.075, 0.0), (0.078, 0.004), (0.07, 0.008), (0.0, 0.008)], steel, (0, 0, 0), 32)
        rose.matrix_basis = Matrix.Translation(builders.g2b(tuple(c))) @ Matrix.Rotation(math.radians(90), 4, "X")
        holes = street.Acc()
        for ring, k in ((0.0, 1), (0.02, 6), (0.04, 12), (0.058, 18)):
            for j in range(k):
                x, y = c.x + ring * math.cos(2 * math.pi * j / k), c.y + ring * math.sin(2 * math.pi * j / k)
                holes.rod((x, y, 0.112), (x, y, 0.1175), 0.0042, 0.0042, 8)
        holes.build("gaatjes", M(ZWART), root)
    if p.get("cracked") is not None:                         # a blow from this side: a star in one pane
        i = p["cracked"]
        cx, cy = g0 + (g1 - g0) * (i + 0.6) / m, h + 0.72
        star, white = street.Acc(), M({"color": [0.66, 0.7, 0.7], "rough": 0.3, "bevel": 0.0})
        for k in range(17):
            a, x, y = 2 * math.pi * k / 17 + r.uniform(-0.12, 0.12), cx, cy
            for _ in range(r.randint(4, 9)):
                a += r.gauss(0, 0.16)
                nx, ny = x + 0.055 * math.cos(a), y + 0.055 * math.sin(a)
                if not (g0 + (g1 - g0) * i / m + 0.03 < nx < g0 + (g1 - g0) * (i + 1) / m - 0.03 and h + 0.14 < ny < high - 0.03):
                    break
                star.rod((x, y, 0.103), (nx, ny, 0.103), 0.0011, 0.0009, 4)
                x, y = nx, ny
        for q in (0.03, 0.065, 0.11):
            pts = [(cx + q * r.uniform(0.85, 1.15) * math.cos(2 * math.pi * k / 17), cy + q * r.uniform(0.85, 1.15) * math.sin(2 * math.pi * k / 17), 0.103) for k in range(17)]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                if r.random() < 0.8:
                    star.rod(a, b, 0.0009, 0.0009, 4)
        star.build("ster", white, root)
    for x in p.get("piles", [-w * 0.2, w * 0.36]):
        sheets(root, r, x, h, -0.12, r.randint(9, 22))
    x = p.get("phone", w * 0.24)
    telephone(root, r, x, h, -0.1, 170)
    kit.lathe(root, "bel", [(0.0, 0.0), (0.045, 0.0), (0.045, 0.012), (0.036, 0.034), (0.022, 0.048), (0.004, 0.053), (0.004, 0.064), (0.009, 0.068), (0.0, 0.074)], brass, (w / 2 - 0.42, h, 0.16), 28)
    if p.get("cap"):                                         # a constable's cap, set down on the end of it
        cap(root, w / 2 - 0.2 if p["cap"] is True else p["cap"], h, -0.05, 24)


def cap(root, x, y, z, yaw):
    e = builders.empty_at("pet", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((x, y, z)), (0, 0, math.radians(yaw))
    cloth, peak = M({"color": [0.012, 0.016, 0.03], "rough": 0.9, "noise": 0.4, "bevel": 0.0}), M({"color": [0.01, 0.01, 0.011], "rough": 0.12, "bevel": 0.0})
    kit.lathe(e, "bol", [(0.09, 0.0), (0.094, 0.045), (0.1, 0.055), (0.142, 0.085), (0.146, 0.095), (0.13, 0.108), (0.06, 0.112), (0.0, 0.11)], cloth, (0, 0, 0), 40)
    kit.lathe(e, "bies", [(0.0955, 0.012), (0.097, 0.014), (0.0985, 0.04), (0.097, 0.042)], M({"color": [0.5, 0.4, 0.12], "rough": 0.5, "metal": 0.5, "bevel": 0.0}), (0, 0, 0), 40, caps=False)
    V, F, n = [], [], 16
    for i in range(n + 1):
        a = math.radians(25 + 130 * i / n)
        for k, q in enumerate((0.09, 0.115, 0.14 + 0.012 * math.sin(math.pi * i / n))):
            V.append((q * math.cos(a), 0.012 - 0.012 * k * k * 0.25 - 0.0 * k, q * math.sin(a)))
    F = [(3 * i + k, 3 * i + k + 1, 3 * i + k + 4, 3 * i + k + 3) for i in range(n) for k in range(2)]
    ob = kit.mesh("klep", V, F, peak, e, smooth=True)
    ob.modifiers.new("dik", "SOLIDIFY").thickness = 0.003
    kit.lathe(e, "embleem", [(0.0, 0.0), (0.02, 0.0), (0.014, 0.006), (0.0, 0.009)], M({"color": [0.55, 0.42, 0.16], "rough": 0.25, "metal": 1.0, "bevel": 0.0}), (0, 0, 0), 8).matrix_basis = Matrix.Translation(builders.g2b((0, 0.07, 0.12))) @ Matrix.Rotation(math.radians(70), 4, "X")


# ── The cells ────────────────────────────────────────────────────────────────────
def tralies(root, p, w, h, d):
    """Round bars through flat rails, a gate in the middle of them with its lock box and a chain put round it twice."""
    iron, steel = M(IRON), M(STAAL)
    X, gate, gap = w / 2, p.get("gate", 0.95), p.get("gap", 0.115)
    for s in (-1, 1):
        kit.soft(root, "kozijn", (s * (X - 0.03), h / 2, 0), (0.06, h, d), iron, 0.005, 2)
        kit.soft(root, "deurstijl", (s * (gate / 2 + 0.03), h / 2, 0), (0.05, h, 0.06), iron, 0.004, 2)
    kit.soft(root, "bovendorpel", (0, h - 0.03, 0), (w, 0.06, d), iron, 0.005, 2)
    kit.soft(root, "onderdorpel", (0, 0.012, 0), (w, 0.024, d), iron, 0.003, 2)
    bars = street.Acc()
    n = round((w - 0.12) / gap)
    for i in range(1, n):
        x = -X + 0.06 + (w - 0.12) * i / n
        bars.rod((x, 0.02, 0), (x, h - 0.05, 0), 0.0115, 0.0115, 12)
    bars.build("spijlen", iron, root)
    for y in (0.32, 1.06, 1.84):
        kit.soft(root, "regel", (0, y, 0), (w - 0.1, 0.05, 0.014), iron, 0.003, 1)
    kit.soft(root, "slotkast", (gate / 2 - 0.06, 1.06, 0.01), (0.17, 0.26, 0.07), steel, 0.006, 2)
    kit.lathe(root, "sleutelgat", [(0.0, 0.0), (0.018, 0.0), (0.018, 0.004), (0.0, 0.004)], M(ZWART), (0, 0, 0), 14).matrix_basis = Matrix.Translation(builders.g2b((gate / 2 - 0.06, 1.03, 0.046))) @ Matrix.Rotation(math.radians(90), 4, "X")
    for y in (0.4, 1.2, 1.98):
        manor.tube([(-gate / 2 - 0.002, y, 0.034), (-gate / 2 - 0.002, y + 0.1, 0.034)], 0.014, iron, 10, "scharnier").parent = root
    links = []                                               # the chain, twice round the gate's post and hanging
    for turn, y in ((0, 1.3), (1, 1.37)):
        for i in range(14):
            a = 2 * math.pi * i / 14
            links.append((gate / 2 + 0.01 + 0.062 * math.cos(a), y + 0.012 * math.sin(a * 2 + turn), 0.055 * math.sin(a)))
    links += [(gate / 2 + 0.03 + 0.006 * math.sin(i), 1.28 - 0.034 * i, 0.062) for i in range(12)]
    chain(root, links, steel)


def chain(root, pts, m, r=0.0045, long_=0.024):
    """Welded links along a line of points, every other one turned."""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = Vector(a), Vector(b)
        c, u = (a + b) / 2, (b - a)
        if u.length < 1e-5 or u.length > 0.12:
            continue
        u.normalize()
        side = u.cross(Vector((0, 0, 1)) if i % 2 else Vector((1, 0.2, 0))).normalized()
        ring = [tuple(c + u * long_ * math.cos(q) + side * long_ * 0.55 * math.sin(q)) for q in (2 * math.pi * k / 10 for k in range(11))]
        manor.tube(ring, r, m, 6, "schakel").parent = root


def cellengang(root, p, w, h, d):
    """The corridor behind the bars, tiled white to the ceiling: two cell doors a side, steel, each with a hatch and a number; one hatch
    down, and what a wet hand did under it. A searchlight stood on a stool, still on, pointed out through the bars."""
    r = random.Random(p.get("seed", 4))
    X, z0, z1 = w / 2, -0.02, -d
    tile = M({"manor": "tegel", "color": [0.56, 0.57, 0.52], "size": [0.15, 0.15]})
    band = M({"manor": "tegel", "color": [0.018, 0.04, 0.11], "size": [0.15, 0.15]})
    steel, iron = M({"manor": "paint", "color": [0.05, 0.075, 0.085], "rough": 0.34}), M(IRON)
    lime = M({"manor": "lime", "color": [0.4, 0.39, 0.34]})
    for s in (-1, 1):
        S = lambda u, v, q, s=s: (s * (X - q), v, z0 + s * u if s < 0 else z0 - u)
        S = (lambda u, v, q: (-X + q, v, z0 - u)) if s < 0 else (lambda u, v, q: (X - q, v, z0 - u))
        F = [(0, 1, 2, 3)] if s > 0 else [(3, 2, 1, 0)]
        kit.mesh("gangwand", [S(0, 0, 0), S(d, 0, 0), S(d, h, 0), S(0, h, 0)], F, tile, root)
        kit.mesh("gangband", [S(0, 1.2, 0.003), S(d, 1.2, 0.003), S(d, 1.35, 0.003), S(0, 1.35, 0.003)], F, band, root)
        for k, u in enumerate((1.75, 3.9)):
            a, b, hi = u - 0.44, u + 0.44, 2.08
            for lo_u, hi_u, lo_v, hi_v in ((a - 0.07, a, 0, hi + 0.07), (b, b + 0.07, 0, hi + 0.07), (a, b, hi, hi + 0.07)):
                kit.soft(root, "celkozijn", tuple((Vector(S(lo_u, lo_v, 0.03)) + Vector(S(hi_u, hi_v, 0.03))) / 2), (0.07, hi_v - lo_v, hi_u - lo_u), iron, 0.006, 2)
            kit.soft(root, "celdeur", tuple((Vector(S(a, 0.02, 0.01)) + Vector(S(b, hi, 0.01))) / 2), (0.05, hi - 0.03, b - a - 0.01), steel, 0.006, 2)
            for v in (0.25, 1.0, 1.85):                      # riveted straps
                kit.soft(root, "strip", S(u, v, 0.038), (0.01, 0.06, b - a - 0.05), steel, 0.003, 1)
                for j in range(8):
                    kit.soft(root, "klinknagel", S(a + 0.07 + (b - a - 0.14) * j / 7, v, 0.045), (0.01, 0.016, 0.016), steel, 0.005, 2)
            down = (s, k) == tuple(p.get("hatch", (1, 0)))
            kit.soft(root, "luikrand", S(u, 1.45, 0.04), (0.02, 0.2, 0.36), iron, 0.005, 2)
            kit.soft(root, "luik", S(u, 1.45 if not down else 1.3, 0.056 if not down else 0.13), (0.014, 0.15, 0.3) if not down else (0.15, 0.014, 0.3), steel, 0.004, 2)
            if down:
                kit.soft(root, "luikgat", S(u, 1.45, 0.052), (0.004, 0.13, 0.28), M({"color": [0.002, 0.002, 0.002], "rough": 1.0, "bevel": 0.0}), 0.001, 1)
            for v in (0.62, 1.62):                           # bolts, shot
                manor.tube([S(b - 0.24, v, 0.058), S(b + 0.05, v, 0.058)], 0.013, iron, 10, "grendel").parent = root
                kit.soft(root, "grendelhuis", S(b - 0.1, v, 0.05), (0.025, 0.05, 0.09), iron, 0.004, 1)
            t = street.text(root, str((k + 1) * 2 - (1 if s < 0 else 0)), S(u, 1.72, 0.042), 0.17, M({"color": [0.6, 0.58, 0.5], "rough": 0.6, "noise": 0.4, "bevel": 0.0}), "DejaVuSans-Bold.ttf", 0.001, yaw=90 if s < 0 else -90)
    B = lambda u, v, q: (u, v, z1 + q)
    kit.mesh("kopwand", [B(-X, 0, 0), B(X, 0, 0), B(X, h, 0), B(-X, h, 0)], [(0, 1, 2, 3)], tile, root)
    kit.mesh("kopband", [B(-X, 1.2, 0.003), B(X, 1.2, 0.003), B(X, 1.35, 0.003), B(-X, 1.35, 0.003)], [(0, 1, 2, 3)], band, root)
    kit.mesh("gangplafond", [(-X, h, z0), (X, h, z0), (X, h, z1), (-X, h, z1)], [(0, 1, 2, 3)], lime, root)
    kit.mesh("gangvloer", [(-X, -0.012, z0 + 0.4), (X, -0.012, z0 + 0.4), (X, -0.012, z1), (-X, -0.012, z1)], [(0, 1, 2, 3)], M({"manor": "terrazzo", "color": [0.1, 0.1, 0.09]}), root)
    kit.mesh("water_film_gang", [(-X, 0.0035, z0 + 0.17), (X, 0.0035, z0 + 0.17), (X, 0.0035, z1), (-X, 0.0035, z1)], [(0, 1, 2, 3)], M(manor.FILM), root).pass_index = manor.WET_INDEX
    manor.tube([(-X + 0.12, h - 0.12, z0), (-X + 0.12, h - 0.12, z1)], 0.04, iron, 12, "leiding").parent = root
    manor.tube([(-X + 0.24, h - 0.1, z0), (-X + 0.24, h - 0.1, z1)], 0.02, iron, 10, "leiding").parent = root
    s, k = p.get("hatch", (1, 0))                            # hands, out of the hatch and down the door
    heap = metro.Heap()
    for i in range(7):
        metro.hand(heap, r.uniform(-0.2, 0.2), 1.28 - 0.17 * i + r.uniform(-0.03, 0.03), 0.0, r.uniform(-0.7, 0.7), 1.05, r, r.uniform(0.08, 0.4))
    e = builders.empty_at("handen", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((s * (X - 0.047), 0, z0 - (1.75, 3.9)[k])), (0, 0, math.radians(-90 if s > 0 else 90))
    heap.build(e, "handafdruk", M({"color": [0.05, 0.04, 0.025], "rough": 0.3, "bevel": 0.0}))
    if p.get("stand"):
        x, y, z = p["stand"]
        searchlight(root, x, y, z, p.get("aim", (0.0, -0.25, 1.0)))


def searchlight(root, x, y, z, aim):
    """A hand lamp the size of a bucket, stood on a stool: a steel drum, its glass, a filament too bright to look at."""
    iron, yellow = M(IRON), M({"color": [0.42, 0.26, 0.015], "rough": 0.35, "noise": 0.4, "grime": 0.8, "bevel": 0.0})
    kit.soft(root, "kruk", (x, y - 0.2, z), (0.36, 0.035, 0.36), M(manor.OAK), 0.012, 3)
    for sx in (-1, 1):
        for sz in (-1, 1):
            manor.tube([(x + sx * 0.13, y - 0.21, z + sz * 0.13), (x + sx * 0.19, 0.0, z + sz * 0.19)], 0.014, iron, 8, "poot").parent = root
    e = builders.empty_at("zoeklicht", (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b((x, y, z))
    e.rotation_euler = Vector(builders.g2b(aim)).to_track_quat("Z", "Y").to_euler()
    at = (0, 0, 0)
    turned = [kit.lathe(e, "trommel", [(0.0, -0.17), (0.09, -0.16), (0.12, -0.1), (0.125, 0.02), (0.132, 0.022), (0.132, 0.05), (0.122, 0.05), (0.1, -0.05), (0.0, -0.1)], yellow, at, 36),
              kit.lathe(e, "gloeilamp", [(0.0, 0.0), (0.098, 0.0), (0.098, 0.006), (0.0, 0.01)], builders.emissive("zoeklamp", (1.0, 0.84, 0.6), 42.0), at, 32)]
    for ob in turned:                                        # (a lathe's axis is the frame's up: Blender's z, where the lamp looks)
        ob.visible_shadow = False
    manor.tube([(0.13 * math.cos(q), 0.13 * math.sin(q) * 1.45 - 0.0, 0.05) for q in (math.pi * i / 12 for i in range(13))], 0.008, iron, 8, "hengsel").parent = e


# ── The armoury ──────────────────────────────────────────────────────────────────
def kooiwand(root, p, w, h, d):
    """Welded mesh in a steel frame, a rail at half height; the gate in it stands open with the key still in it."""
    steel = M(IRON)
    mesh_ = street.Acc()
    X, step, door = w / 2, p.get("step", 0.052), p.get("door")
    holes = [(door[0] - door[1] / 2, door[0] + door[1] / 2)] if door else []

    def panel(acc, a, b, hi):
        n, k = max(1, round((b - a) / step)), round((hi - 0.06) / step)
        for i in range(n + 1):
            u = a + (b - a) * i / n
            acc.rod((u, 0.05, 0), (u, hi, 0), 0.0021, 0.0021, 4)
        for j in range(k + 1):
            v = 0.05 + (hi - 0.05) * j / k
            acc.rod((a, v, 0.004), (b, v, 0.004), 0.0021, 0.0021, 4)

    for a, b in manor.spans(w, [(p_ + X, q + X) for p_, q in holes], 0.03):
        a, b = a - X, b - X
        panel(mesh_, a + 0.02, b - 0.02, h - 0.03)
        m = max(1, round((b - a) / 1.3))
        for i in range(m + 1):
            kit.soft(root, "staander", (a + (b - a) * i / m, h / 2, 0), (0.045, h, 0.045), steel, 0.004, 2)
        for v in (0.03, h * 0.46, h - 0.02):
            kit.soft(root, "ligger", ((a + b) / 2, v, 0), (b - a, 0.04, 0.035), steel, 0.004, 1)
    mesh_.build("gaas", steel, root)
    for a, b in holes:
        hi = 2.05
        kit.soft(root, "deurbalk", ((a + b) / 2, hi + 0.05, 0), (b - a + 0.06, 0.05, 0.045), steel, 0.004, 1)
        over = street.Acc()
        panel_h = h - hi - 0.1
        for i in range(round((b - a) / step) + 1):
            u = a + step * i
            over.rod((u, hi + 0.07, 0), (u, hi + 0.07 + panel_h, 0), 0.0021, 0.0021, 4)
        for j in range(round(panel_h / step) + 1):
            over.rod((a, hi + 0.07 + step * j, 0.004), (b, hi + 0.07 + step * j, 0.004), 0.0021, 0.0021, 4)
        over.build("gaas", steel, root)
        e = builders.empty_at("kooideur", (0, 0, 0), 0)
        right = p.get("hinge") == "right"                     # (which of its posts it hangs on)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((b if right else a, 0, 0)), (0, 0, math.radians(180 - door[2] if right else door[2]))
        ww, leaf = b - a - 0.03, street.Acc()
        panel(leaf, 0.03, ww - 0.02, hi - 0.03)
        leaf.build("gaas", steel, e)
        for u in (0.02, ww):
            kit.soft(e, "deurstijl", (u, hi / 2 + 0.01, 0), (0.035, hi - 0.02, 0.035), steel, 0.004, 2)
        for v in (0.04, hi * 0.5, hi - 0.01):
            kit.soft(e, "deurregel", (ww / 2, v, 0), (ww, 0.035, 0.03), steel, 0.004, 1)
        kit.soft(e, "slot", (ww - 0.07, 1.04, 0.0), (0.13, 0.18, 0.06), M(STAAL), 0.005, 2)
        brass = M({"color": [0.5, 0.36, 0.13], "rough": 0.3, "metal": 1.0, "noise": 0.4, "bevel": 0.0})
        manor.tube([(ww - 0.07, 1.02, 0.03), (ww - 0.07, 1.02, 0.075)], 0.004, brass, 6, "sleutel").parent = e
        manor.tube([(ww - 0.07 + 0.016 * math.cos(q), 1.0 + 0.022 * math.sin(q) - 0.0, 0.078) for q in (2 * math.pi * i / 12 for i in range(13))], 0.0028, brass, 6, "oog").parent = e
        for i in range(4):                                   # the rest of the bunch, hanging off it
            q = -1.2 + 0.3 * i
            manor.tube([(ww - 0.07 + 0.01 * math.cos(q), 0.98, 0.078), (ww - 0.07 + 0.03 * math.cos(q) + 0.01 * i, 0.905 - 0.008 * i, 0.08)], 0.0034, brass if i % 2 else M(STAAL), 6, "sleutel").parent = e


def wapenrek(root, p, w, h, d):
    """Steel uprights, a foot rail lined with felt, a comb the barrels stood in; a numbered plate at each place, nothing in them."""
    r = random.Random(p.get("seed", 6))
    iron, felt, white = M(KAST), M({"color": [0.05, 0.02, 0.018], "rough": 0.95, "noise": 0.4, "bevel": 0.0}), M({"color": [0.55, 0.53, 0.46], "rough": 0.5, "bevel": 0.0})
    n = round(w / 0.115)
    kit.soft(root, "rug", (0, h * 0.5 + 0.1, -d + 0.01), (w, h - 0.1, 0.015), iron, 0.002, 1)
    for s in (-1, 1):
        kit.soft(root, "zij", (s * w / 2, h / 2, -d / 2), (0.03, h, d), iron, 0.004, 2)
    kit.soft(root, "voetbak", (0, 0.16, -d / 2), (w, 0.05, d - 0.02), iron, 0.004, 2)
    kit.soft(root, "vilt", (0, 0.19, -d / 2), (w - 0.05, 0.014, d - 0.07), felt, 0.003, 1)
    comb = street.Acc()
    comb.box((-w / 2, h * 0.72, -d + 0.02), (w / 2, h * 0.72 + 0.03, -d + 0.1))
    for i in range(n + 1):
        u = -w / 2 + w * i / n
        comb.box((u - 0.02, h * 0.72, -d + 0.1), (u + 0.02, h * 0.72 + 0.03, -d + 0.2))
    comb.build("kam", iron, root, False)
    kit.soft(root, "vilt", (0, h * 0.72 + 0.031, -d + 0.06), (w - 0.05, 0.006, 0.07), felt, 0.002, 1)
    for i in range(n):
        u = -w / 2 + w * (i + 0.5) / n
        kit.soft(root, "plaatje", (u, h * 0.72 + 0.12, -d + 0.02), (0.06, 0.035, 0.004), white, 0.002, 1)
        street.text(root, f"{i + 1:02d}", (u, h * 0.72 + 0.12, -d + 0.0235), 0.026, M(ZWART), "DejaVuSans-Bold.ttf", 0.0004)
    pts = [(-w / 2 + 0.03, h * 0.66, -d + 0.21)]             # the chain that ran through the trigger guards, cut and hanging
    while pts[-1][0] < -w * 0.12:
        x, y, z = pts[-1]
        pts.append((x + 0.034, h * 0.66 - 0.1 * math.sin(math.pi * (x + w / 2) / (w * 0.4)), z))
    pts += [(pts[-1][0] + 0.004 * i, pts[-1][1] - 0.036 * i, pts[-1][2] + 0.002 * i) for i in range(1, 16)]
    chain(root, pts, M(STAAL), 0.0038, 0.022)
    for _ in range(p.get("rounds", 14)):                     # loose rounds, trodden across the floor
        x, z, a = r.uniform(-w / 2, w / 2), r.uniform(0.05, 0.9), r.uniform(0, 6.3)
        b = Vector((math.cos(a), 0, math.sin(a)))
        c = Vector((x, 0.006, z))
        manor.tube([tuple(c), tuple(c + b * 0.05)], 0.0058, M({"color": [0.55, 0.38, 0.13], "rough": 0.25, "metal": 1.0, "bevel": 0.0}), 10, "patroon").parent = root


# ── The office ───────────────────────────────────────────────────────────────────
def ladekast(root, p, w, h, d):
    """A steel filing cabinet; "out": how far each drawer stands out (0 to 1), from the bottom up, its folders dragged up by hands in a hurry."""
    r = random.Random(p.get("seed", 1))
    body, steel, white = M(dict(KAST, **({"color": p["color"]} if "color" in p else {}))), M(STAAL), M({"color": [0.5, 0.48, 0.4], "rough": 0.7, "bevel": 0.0})
    out = p.get("out", [0, 0, 0, 0])
    n = len(out)
    V, t = lambda lo, hi: kit.soft(root, "kast", tuple((a + b) / 2 for a, b in zip(lo, hi)), tuple(b - a for a, b in zip(lo, hi)), body, 0.004, 2), 0.012
    V((-w / 2, 0.0, -d), (-w / 2 + t, h, 0.0)), V((w / 2 - t, 0.0, -d), (w / 2, h, 0.0)), V((-w / 2, h - t, -d), (w / 2, h, 0.0)), V((-w / 2, 0.0, -d), (w / 2, 0.05, -0.02)), V((-w / 2, 0.0, -d), (w / 2, h, -d + t))
    each = (h - 0.07) / n
    folders = [M({"color": c, "rough": 0.85, "noise": 0.4, "bevel": 0.0}) for c in ([0.36, 0.27, 0.14], [0.3, 0.2, 0.09], [0.16, 0.2, 0.17], [0.42, 0.36, 0.25])]
    for i, q in enumerate(out):
        y0, y1, z = 0.055 + i * each, 0.05 + (i + 1) * each, q * d * 0.85
        kit.soft(root, "front", (0, (y0 + y1) / 2, z + 0.002), (w - 2 * t - 0.004, y1 - y0 - 0.006, 0.022), body, 0.005, 3)
        kit.soft(root, "greep", (0, y1 - each * 0.36, z + 0.026), (0.12, 0.018, 0.026), steel, 0.006, 2)
        kit.soft(root, "etiket", (0, y1 - each * 0.18, z + 0.0145), (0.085, 0.036, 0.003), white, 0.001, 1)
        if q > 0.02:
            for s in (-1, 1):
                kit.soft(root, "ladewand", (s * (w / 2 - 0.025), y0 + each * 0.32, z - d * 0.45), (0.004, each * 0.6, d * 0.88), body, 0.001, 1)
            kit.soft(root, "bodem", (0, y0 + 0.012, z - d * 0.45), (w - 0.05, 0.004, d * 0.88), body, 0.001, 1)
            u = z - 0.03
            while u > max(-0.02, z - d * 0.85):
                lift = r.uniform(0, 0.02) + (r.uniform(0.03, 0.12) if r.random() < 0.14 else 0)
                ob = kit.soft(root, "dossier", (r.uniform(-0.008, 0.008), y0 + each * 0.36 + lift, u), (w - 0.09, each * 0.66, r.uniform(0.003, 0.012)), r.choice(folders), 0.001, 1, rot_x=r.gauss(-8, 5))
                u -= r.uniform(0.009, 0.022)


def werkplek(root, p, w, h, d):
    """A steel desk with a wooden top: a dead screen and its keyboard, a telephone, trays of forms, a mug. He'd sit at -z, facing +z."""
    r = random.Random(p.get("seed", 1))
    body, steel, black = M(KAST), M(STAAL), M(ZWART)
    kit.soft(root, "blad", (0, h - 0.015, 0), (w, 0.03, d), M({"manor": "wood", "ph": "dark_wood", "tint": [0.62, 0.47, 0.32], "gloss": 0.35, "scale": 0.8, "bevel": 0.003}), 0.005, 2)
    for s in (-1, 1):
        cx = s * (w / 2 - 0.24)
        kit.soft(root, "romp", (cx, (h - 0.03) / 2 + 0.03, 0.01), (0.42, h - 0.1, d - 0.08), body, 0.006, 2)
        for j in range(3):
            y = 0.1 + (h - 0.16) * (j + 0.5) / 3
            q = p.get("drawers", [0, 0, 0, 0, 0, 0])[j + (3 if s > 0 else 0)]
            kit.soft(root, "la", (cx, y, -d / 2 + 0.045 - q), (0.38, (h - 0.2) / 3, 0.02), body, 0.004, 2)
            kit.soft(root, "greep", (cx, y + 0.04, -d / 2 + 0.028 - q), (0.1, 0.014, 0.018), steel, 0.005, 2)
            if q > 0.05:
                kit.soft(root, "labak", (cx, y - 0.02, -d / 2 + 0.05 - q / 2), (0.36, 0.1, q), body, 0.003, 1)
                sheets(root, r, cx, y + 0.03, -d / 2 + 0.04 - q / 2, 6, 0.01)
    kit.soft(root, "schaamschot", (0, h * 0.62, d / 2 - 0.06), (w - 0.9, h * 0.6, 0.015), body, 0.003, 1)
    if p.get("screen", True):
        x, a = p.get("screen_x", -0.18), math.radians(p.get("turn", 12))
        e = builders.empty_at("scherm", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((x, h, 0.1)), (0, 0, a)
        kit.soft(e, "voet", (0, 0.008, 0), (0.26, 0.016, 0.19), black, 0.006, 3)
        kit.soft(e, "hals", (0, 0.08, 0.02), (0.06, 0.15, 0.03), black, 0.006, 2)
        kit.soft(e, "kast", (0, 0.29, 0.012), (0.54, 0.34, 0.035), black, 0.01, 3)
        kit.soft(e, "beeld", (0, 0.295, -0.0065), (0.505, 0.295, 0.004), M({"color": [0.004, 0.005, 0.007], "rough": 0.08, "bevel": 0.0}), 0.001, 1)
        kit.soft(e, "toetsenbord", (0.03, 0.012, -0.26), (0.44, 0.018, 0.145), black, 0.006, 2, rot_x=0)
        k = street.Acc()
        for i in range(15):
            for j in range(5):
                k.box((-0.175 + i * 0.0277, 0.02, -0.32 + j * 0.026), (-0.175 + i * 0.0277 + 0.022, 0.027, -0.32 + j * 0.026 + 0.021))
        k.build("toetsen", M({"color": [0.03, 0.03, 0.032], "rough": 0.55, "bevel": 0.0}), e, False)
    telephone(root, r, p.get("phone", w * 0.3), h, 0.08, 180 + r.uniform(-25, 25), r.random() < 0.6)
    for j in range(2):                                       # letter trays, one on the other
        y, x = h + 0.065 * j, p.get("tray", w * 0.36 * -1)
        for lo, hi in (((x - 0.17, y, -0.02), (x + 0.17, y + 0.004, 0.24)), ((x - 0.17, y, 0.236), (x + 0.17, y + 0.055, 0.24)), ((x - 0.17, y, -0.02), (x - 0.166, y + 0.055, 0.24)), ((x + 0.166, y, -0.02), (x + 0.17, y + 0.055, 0.24))):
            kit.soft(root, "bakje", tuple((a + b) / 2 for a, b in zip(lo, hi)), tuple(b - a for a, b in zip(lo, hi)), steel, 0.001, 1)
        sheets(root, r, x, y + 0.005, 0.1, r.randint(4, 12), 0.008, 0.29, 0.2)
    kit.lathe(root, "mok", [(0.0, 0.0), (0.034, 0.0), (0.039, 0.008), (0.04, 0.09), (0.037, 0.09), (0.035, 0.012), (0.0, 0.01)], M({"color": [0.5, 0.48, 0.42], "rough": 0.12, "noise": 0.3, "bevel": 0.0}), (w * 0.13, h, -0.16), 24)
    manor.tube([(w * 0.13 + 0.037 + 0.026 * math.sin(q), h + 0.047 + 0.028 * math.cos(q), -0.16) for q in (math.pi * i / 8 for i in range(9))], 0.005, M({"color": [0.5, 0.48, 0.42], "rough": 0.12, "bevel": 0.0}), 8, "oor").parent = root
    sheets(root, r, 0.32, h, -0.12, 3, 0.05)


def wachtbank(root, p, w, h, d):
    """Moulded seats bolted to one steel beam: where you waited to report a stolen bicycle."""
    n, steel = p.get("seats", 4), M(STAAL)
    shell = M({"color": p.get("color", [0.02, 0.045, 0.11]), "rough": 0.32, "noise": 0.3, "grime": 0.9, "silt": 0.9, "bevel": 0.0})
    kit.soft(root, "balk", (0, 0.36, 0), (w, 0.06, 0.05), steel, 0.006, 2)
    for s in (-1, 1):
        x = s * (w / 2 - 0.25)
        kit.soft(root, "poot", (x, 0.18, 0), (0.05, 0.36, 0.05), steel, 0.005, 2)
        kit.soft(root, "voet", (x, 0.02, 0), (0.06, 0.035, d), steel, 0.01, 2)
    prof = [(0.25, 0.425), (0.235, 0.445), (0.17, 0.44), (0.05, 0.42), (-0.08, 0.418), (-0.16, 0.44), (-0.2, 0.5), (-0.225, 0.62), (-0.25, 0.76), (-0.265, 0.81)]
    for i in range(n):
        cx, V, m = -w / 2 + w * (i + 0.5) / n, [], 12
        for j, (z, y) in enumerate(prof):
            half = 0.225 * (0.9 + 0.1 * math.sin(math.pi * j / (len(prof) - 1))) * (0.86 if j in (0, len(prof) - 1) else 1.0)
            for k in range(m + 1):
                u = 2 * k / m - 1
                side = max(0.0, abs(u) - 0.55) / 0.45
                V.append((cx + half * u, y + 0.045 * side ** 2 * (1 if j < 6 else 0.0), z + (0.05 * side ** 2 if j >= 6 else 0.0)))
        F = [(j * (m + 1) + k, j * (m + 1) + k + 1, (j + 1) * (m + 1) + k + 1, (j + 1) * (m + 1) + k) for j in range(len(prof) - 1) for k in range(m)]
        ob = kit.mesh("kuipje", V, F, shell, root, smooth=True)
        sub = ob.modifiers.new("rond", "SUBSURF")
        sub.levels = sub.render_levels = 2
        sol = ob.modifiers.new("dik", "SOLIDIFY")
        sol.thickness = 0.007
        kit.soft(root, "bevestiging", (cx, 0.4, 0), (0.16, 0.03, 0.12), steel, 0.004, 2)


def emaille(root, p, w, h, d):
    """An enamelled plate, white on blue, its corners rusted round the screws."""
    blue, white = M({"color": [0.012, 0.03, 0.11], "rough": 0.12, "noise": 0.2, "rust": 0.6, "grime": 0.5, "bevel": 0.0}), M({"color": [0.7, 0.69, 0.62], "rough": 0.14, "noise": 0.2, "bevel": 0.0})
    kit.soft(root, "plaat", (0, 0, 0.006), (w, h, 0.008), blue, 0.004, 3)
    for lo, hi in (((-w / 2 + 0.014, h / 2 - 0.018), (w / 2 - 0.014, h / 2 - 0.012)), ((-w / 2 + 0.014, -h / 2 + 0.012), (w / 2 - 0.014, -h / 2 + 0.018)), ((-w / 2 + 0.014, -h / 2 + 0.012), (-w / 2 + 0.02, h / 2 - 0.012)), ((w / 2 - 0.02, -h / 2 + 0.012), (w / 2 - 0.014, h / 2 - 0.012))):
        kit.soft(root, "rand", ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.0105), (hi[0] - lo[0], hi[1] - lo[1], 0.001), white, 0.0002, 1)
    street.text(root, p["text"], (0, 0, 0.0105), min(h * 0.55, 1.45 * w / max(1, len(p["text"]))), white, "DejaVuSans-Bold.ttf", 0.0012)
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.lathe(root, "schroef", [(0.0, 0.0), (0.006, 0.0), (0.004, 0.003), (0.0, 0.003)], M({"color": [0.2, 0.09, 0.03], "rough": 0.7, "bevel": 0.0}), (0, 0, 0), 10).matrix_basis = Matrix.Translation(builders.g2b((sx * (w / 2 - 0.03), sy * (h / 2 - 0.03), 0.01))) @ Matrix.Rotation(math.radians(90), 4, "X")


def zaklamp(root, p, w, h, d):
    """A service torch lying on its side where it rolled, still on. Its beam leaves along local +z."""
    black = builders.material({"color": [0.012, 0.012, 0.013], "rough": 0.35, "metal": 0.4, "noise": 0.3, "bevel": 0.0})
    e = builders.empty_at("zaklamp", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((0, 0.031, 0)), (math.radians(90), 0, 0)
    kit.lathe(e, "huis", [(0.0, -0.2), (0.017, -0.2), (0.019, -0.19), (0.019, 0.0), (0.03, 0.04), (0.031, 0.075), (0.027, 0.075), (0.02, 0.05), (0.0, 0.045)], black, (0, 0, 0), 28)
    kit.lathe(e, "glas", [(0.0, 0.07), (0.0265, 0.069)], builders.emissive("zaklamp_glas", (1.0, 0.76, 0.46), p.get("glow", 60.0)), (0, 0, 0), 24, caps=False)


kit.PROPS.update({f.__name__: f for f in (zaklamp, loket, tralies, cellengang, kooiwand, wapenrek, ladekast, werkplek, wachtbank, emaille)})
