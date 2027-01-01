# damned_waters/tools/blender/winkels.py
# Purpose: what the six small shops off the Kalverstraat and the Damrak share: panes put in with a hole in the middle and the glass on the
# floor, glass counters, a jointed lamp somebody left on, clocks that stopped; and it brings in each shop's own trade (juwelier.py ...).
#   {"type": "gebroken_ruit", "size": [w, h, 0]}      a pane standing at local z = 0, a hole knocked in it ("hole": share of it, "at": [u, v])
#   {"type": "scherven", "size": [w, 0, d], "count", "seed"}      what fell out of it
#   {"type": "toonkast", "size": [2.4, 0.98, 0.62], "smashed": ["top", "front"], "stock": "sieraad" | "patronen" | None}
#   {"type": "werklamp", "aim": degrees}      an enamel shade on a jointed arm (its light is the spec's)
#   {"type": "wandklok", "case": "schijf" | "regulateur", "time": [2, 14]}
#
# ELI5: the box of parts every shopfitter in the street keeps in his van.
import hero_props
import math
import random

import bpy
from mathutils import Vector

import builders
import combino
import kit
import manor
import street

MAHONIE = {"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.26, 0.17], "gloss": 0.75, "bloom": 0.4, "scale": 0.9, "bevel": 0.002}
EIKEN = {"manor": "wood", "ph": "dark_wood", "tint": [0.56, 0.42, 0.3], "gloss": 0.5, "scale": 1.0, "bevel": 0.002}
MESSING = {"color": [0.52, 0.34, 0.11], "color2": [0.3, 0.19, 0.07], "rough": 0.24, "metal": 1.0, "noise": 0.5, "grime": 0.5, "silt": 0.5, "bevel": 0.0}
STAAL = {"color": [0.36, 0.37, 0.38], "color2": [0.2, 0.21, 0.22], "rough": 0.24, "metal": 1.0, "noise": 0.4, "grime": 0.4, "silt": 0.4, "rust": 0.12, "bevel": 0.0}
ZWART = {"color": [0.016, 0.015, 0.015], "rough": 0.45, "metal": 0.5, "noise": 0.2, "grime": 0.4, "bevel": 0.0}
at = lambda u, v, w: (u, v, w)

hero_props.INDOORS |= {"hertenkop", "vos", "bosuil", "zwijnskop", "jachtgeweer", "sieraden", "kassa_winkel", "klomp_wit", "steekwagen", "draaistoel"}      # (no rain in a shop)


def under(root, name, pos, yaw=0.0, roll=0.0, pitch=0.0):
    """An empty in root's own metres, turned `yaw` about up, then tipped (degrees)."""
    e = builders.empty_at(name, (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b(pos)
    e.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw))
    return e


_GEVERFD = {}


def getint(root, name, rgb, **k):
    """A scanned thing in another colour: its own materials, copied once, their colour multiplied by rgb."""
    if (name, rgb) not in _GEVERFD:
        coat = []
        for s in hero_props.library(name).material_slots:
            m = s.material.copy()
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            mix = m.node_tree.nodes.new("ShaderNodeMix")
            mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
            mix.inputs[0].default_value, put = 1.0, b.inputs["Base Color"]
            if put.links:
                m.node_tree.links.new(put.links[0].from_socket, mix.inputs[6])
            else:
                mix.inputs[6].default_value = put.default_value
            mix.inputs[7].default_value = (*rgb, 1.0)
            m.node_tree.links.new(mix.outputs[2], put)
            coat.append(m)
        _GEVERFD[name, rgb] = coat
    ob = hero_props.place(root, name, **k)
    for s, m in zip(ob.material_slots, _GEVERFD[name, rgb]):
        s.link = "OBJECT"
        s.material = m
    return ob


def beest(root, p, w, h, d):
    """A stuffed head or animal by its scan's "name", its coat toned by "tint"."""
    getint(root, p["name"], tuple(p.get("tint", (1.0, 1.0, 1.0))), scale=p.get("scale", 1.0))


def helder(wall=False):
    """A shop's clear glass. wall: a wall of it, that mirrors less and that he is seen behind (the depth plate leaves "doorzicht" out;
    a showcase stays in it, or he seems to stand on top of the case he is behind)."""
    if not wall:
        return combino._glass("winkel_glas", (0.86, 0.9, 0.89), 0.18)
    m = combino._glass("doorzicht", (0.88, 0.92, 0.91), 0.14)
    next(n for n in m.node_tree.nodes if n.type == "FRESNEL").inputs["IOR"].default_value = 1.18
    return m


def breuk():
    """The green, bright edge of thick glass where it broke; and the bits of it on the floor."""
    m = builders.material({"color": [0.5, 0.66, 0.6], "rough": 0.05, "noise": 0.0, "bevel": 0.0, "grime": 0.0, "silt": 0.0, "id": "breuk"})
    b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    for name, v in (("Transmission Weight", 0.8), ("IOR", 1.55), ("Roughness", 0.03)):
        for l in list(b.inputs[name].links):
            m.node_tree.links.remove(l)
        b.inputs[name].default_value = v
    return m


# ── Glass ────────────────────────────────────────────────────────────────────────
def broken(root, f, u0, u1, v0, v1, r, hole=0.6, mid=(0.5, 0.5), thick=0.0025):
    """A pane on a face f(u, v, w) with a jagged hole in it: long teeth left all round, cracks running out from it."""
    cu, cv = u0 + (u1 - u0) * mid[0], v0 + (v1 - v0) * mid[1]
    n = r.randint(26, 34)
    angles = sorted((2 * math.pi * (i + r.uniform(-0.35, 0.35)) / n) for i in range(n))
    for c in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):       # (its corners are corners)
        angles.append(math.atan2(c[1] - cv, c[0] - cu) % (2 * math.pi))
    angles = sorted(a % (2 * math.pi) for a in angles)
    outer, inner = [], []
    for i, a in enumerate(angles):
        c, s = math.cos(a), math.sin(a)
        reach = min(((u1 if c > 0 else u0) - cu) / c if abs(c) > 1e-6 else 9e9, ((v1 if s > 0 else v0) - cv) / s if abs(s) > 1e-6 else 9e9)
        k = hole * (r.uniform(0.86, 1.12) if i % 2 else r.uniform(0.45, 0.9))
        outer.append((cu + c * reach, cv + s * reach))
        inner.append((cu + c * reach * min(k, 0.985), cv + s * reach * min(k, 0.985)))
    m = len(angles)
    V = [f(u, v, 0.0) for u, v in outer + inner]
    kit.mesh("ruit", V, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], helder(), root)
    V = [f(u, v, w) for w in (-thick, thick) for u, v in inner]
    kit.mesh("breukrand", V, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], breuk(), root)


def gebroken_ruit(root, p, w, h, d):
    broken(root, at, -w / 2, w / 2, 0.0, h, random.Random("%s ruit" % p.get("seed", 1)), p.get("hole", 0.6), p.get("at", (0.5, 0.5)))


def scherven(root, p, w, h, d):
    """Glass on the floor: big pieces with their points out, a thousand small ones round them, thickest in the middle."""
    r, V, F = random.Random("%s scherven" % p.get("seed", 1)), [], []
    for i in range(p.get("count", 700)):
        s = r.uniform(0.03, 0.12) if i % 14 == 0 else 0.006 + 0.022 * r.random() ** 2.4
        x, z = r.gauss(0, 0.24) * w, r.gauss(0, 0.24) * d
        n, a0, t = r.choice((3, 3, 4, 5)), r.uniform(0, 6.28), 0.0045 if s > 0.012 else s * 0.6
        tx, tz = r.gauss(0, 0.12), r.gauss(0, 0.12)
        ring = [(math.cos(a0 + 6.283 * k / n) * s * r.uniform(0.5, 1.2), math.sin(a0 + 6.283 * k / n) * s * r.uniform(0.5, 1.2)) for k in range(n)]
        b, y0 = len(V), 0.004 + s * 0.13
        V += [(x + u, y0 + y + u * tx + q * tz, z + q) for y in (0.0, t) for u, q in ring]
        F += [tuple(b + k for k in range(n)), tuple(b + n + k for k in range(n - 1, -1, -1))] + [(b + k, b + (k + 1) % n, b + n + (k + 1) % n, b + n + k) for k in range(n)]
    kit.mesh("scherven", V, F, breuk(), root)


# ── The counter with a glass top ─────────────────────────────────────────────────
def toonkast(root, p, w, h, d):
    """A mahogany cabinet, panelled, with a brass-framed glass case on it; its goods on velvet. "smashed": which panes were
    put in; "wood": another timber."""
    r = random.Random("%s toonkast" % p.get("seed", 1))
    wood, brass, dark = builders.material(p.get("wood", MAHONIE)), builders.material(MESSING), builders.material({"color": [0.012, 0.01, 0.009], "rough": 0.8, "bevel": 0.0})
    base, smashed = h - p.get("glass", 0.36), p.get("smashed", ())
    kit.soft(root, "romp", (0, base / 2, 0), (w - 0.04, base, d - 0.04), wood, 0.004, 1)
    for s in (-1, 1):
        F = lambda u, v, q, s=s: (u, v, s * (d / 2 - 0.02 + q))
        n = max(2, round(w / 0.62))
        for i in range(n):
            a, b = -w / 2 + 0.05 + (w - 0.1) * i / n, -w / 2 + 0.05 + (w - 0.1) * (i + 1) / n
            manor.rings(F, a + 0.035, b - 0.035, 0.17, base - 0.07, manor.FIELDED, wood, "paneel", root)
        E = lambda u, v, q, s=s: (s * (w / 2 - 0.02 + q), v, u)
        manor.rings(E, -d / 2 + 0.07, d / 2 - 0.07, 0.17, base - 0.07, manor.FIELDED, wood, "paneel", root)
    manor.wrap(root, w - 0.04, d - 0.04, 0.0, [(0.0, 0.0), (0.03, 0.0), (0.03, 0.09), (0.018, 0.12), (0.0, 0.13)], wood, "plint", back=True)
    manor.wrap(root, w - 0.04, d - 0.04, base - 0.045, [(0.0, 0.0), (0.012, 0.004), (0.03, 0.02), (0.034, 0.045), (0.0, 0.045)], wood, "lijst", back=True)
    k = 0.007                                                # its brass frame: posts, and a rail round the top
    for x in (-w / 2 + k, w / 2 - k):
        for z in (-d / 2 + k, d / 2 - k):
            kit.soft(root, "stijl", (x, (base + h) / 2, z), (2 * k, h - base, 2 * k), brass, 0.002, 2)
        for y in (base + k, h - k):
            kit.soft(root, "regel", (x, y, 0), (2 * k, 2 * k, d), brass, 0.002, 2)
    for z in (-d / 2 + k, d / 2 - k):
        for y in (base + k, h - k):
            kit.soft(root, "regel", (0, y, z), (w, 2 * k, 2 * k), brass, 0.002, 2)
    faces = {"front": (lambda u, v, q: (u, v, d / 2 - k + q), -w / 2, w / 2, base, h), "back": (lambda u, v, q: (u, v, -d / 2 + k + q), -w / 2, w / 2, base, h),
             "left": (lambda u, v, q: (-w / 2 + k + q, v, u), -d / 2, d / 2, base, h), "right": (lambda u, v, q: (w / 2 - k + q, v, u), -d / 2, d / 2, base, h),
             "top": (lambda u, v, q: (u, h - k + q, v), -w / 2, w / 2, -d / 2, d / 2)}
    for name, (f, a, b, c, e) in faces.items():
        if name in smashed:
            broken(root, f, a, b, c, e, r, r.uniform(0.72, 0.9), (r.uniform(0.35, 0.65), r.uniform(0.4, 0.6)))
        elif name != "back":
            kit.mesh("ruit", [f(a, c, 0), f(b, c, 0), f(b, e, 0), f(a, e, 0)], [(0, 1, 2, 3)], helder(), root)
    cloth = builders.material({"manor": "velvet", "color": p.get("cloth", [0.02, 0.03, 0.09])})
    kit.soft(root, "fluweel", (0, base + 0.008, 0), (w - 0.03, 0.016, d - 0.03), cloth, 0.006, 2)
    if smashed:
        e = under(root, "glas", (0, base + 0.016, 0))
        scherven(e, {"seed": p.get("seed", 1), "count": 260}, w * 0.8, 0, d * 0.8)
    stock = GOEDEREN.get(p.get("stock"))
    if stock:
        stock(root, r, w, base + 0.016, d, bool(smashed))


def winkelbank(root, p, w, h, d):
    """A shop's counter: panelled on the customer's side (+z), open shelves behind, a thick top worn round at its edge."""
    wood = builders.material(p.get("wood", MAHONIE))
    y = h - 0.05
    street.lbox(root, "front", (-w / 2, 0, d / 2 - 0.04), (w / 2, y, d / 2), wood)
    for i in range(max(2, round(w / 1.2)) + 1):
        kit.soft(root, "schot", (-w / 2 + 0.015 + (w - 0.03) * i / max(2, round(w / 1.2)), y / 2, 0), (0.03, y, d - 0.02), wood, 0.003, 2)
    for v in (0.1, 0.5):
        street.lbox(root, "plank", (-w / 2, v, -d / 2 + 0.03), (w / 2, v + 0.024, d / 2 - 0.04), wood)
    F, n = (lambda u, v, q: (u, v, d / 2 + q)), max(2, round(w / 0.62))
    for i in range(n):
        manor.rings(F, -w / 2 + w * i / n + 0.04, -w / 2 + w * (i + 1) / n - 0.04, 0.17, y - 0.1, manor.FIELDED, wood, "paneel", root)
    manor.run(F, -w / 2, w / 2, 0.0, [(0.0, 0.0), (0.03, 0.0), (0.03, 0.09), (0.015, 0.12), (0.0, 0.13)], wood, "plint", root)
    kit.soft(root, "blad", (0, h - 0.025, 0.01), (w + 0.05, 0.05, d + 0.06), wood, 0.016, 4)


kit.PROPS["winkelbank"] = winkelbank
GOEDEREN = {}      # what lies in a case, by trade: f(root, r, w, y, d, robbed); each shop's file adds its own


# ── A lamp somebody left on ──────────────────────────────────────────────────────
def werklamp(root, p, w, h, d):
    """A workshop lamp: a weighted foot, two jointed arms with their springs, an enamel shade; its bulb burns ("lit")."""
    enamel = builders.material({"color": p.get("color", [0.02, 0.065, 0.045]), "rough": 0.22, "noise": 0.2, "grime": 0.5, "bevel": 0.0})
    steel, wit = builders.material(STAAL), builders.material({"color": [0.75, 0.73, 0.66], "rough": 0.4, "bevel": 0.0})
    kit.lathe(root, "voet", [(0.0, 0.0), (0.085, 0.0), (0.088, 0.008), (0.08, 0.022), (0.03, 0.032), (0.014, 0.05), (0.014, 0.07), (0.0, 0.07)], enamel, (0, 0, 0), 36)
    knee, head = (-0.12, 0.32, 0.0), (0.14, 0.45, 0.0)
    for a, b in (((0, 0.06, 0), knee), (knee, head)):
        for z in (-0.012, 0.012):
            manor.tube([(a[0], a[1], z), (b[0], b[1], z)], 0.0042, steel, 8, "arm").parent = root
        L = Vector(b) - Vector(a)
        coil = []
        for i in range(60):
            q = Vector(a) + L * (0.12 + 0.3 * i / 59)
            t = i * 1.1
            coil.append((q.x + 0.006 * math.cos(t), q.y + 0.0, q.z + 0.006 * math.sin(t)))
        manor.tube(coil, 0.0012, steel, 5, "veer").parent = root
        kit.lathe(root, "knoop", [(0.0, -0.018), (0.012, -0.018), (0.012, 0.018), (0.0, 0.018)], steel, b, 14)
    e = under(root, "kap", head, 0.0, -p.get("aim", 28))
    kit.lathe(e, "kap", [(0.018, 0.06), (0.022, 0.05), (0.024, 0.02), (0.05, -0.005), (0.078, -0.05), (0.09, -0.1), (0.092, -0.104)], enamel, (0, 0, 0), 40, caps=False)
    kit.lathe(e, "kap_binnen", [(0.021, 0.02), (0.047, -0.008), (0.075, -0.052), (0.088, -0.103)], wit, (0, 0, 0), 40, caps=False)
    if p.get("lit", True):
        kit.lathe(e, "peer", [(0.0, -0.078), (0.02, -0.07), (0.028, -0.05), (0.02, -0.025), (0.012, 0.0), (0.0, 0.0)], builders.emissive("werklamp", (1.0, 0.7, 0.4), 30.0), (0, 0, 0), 20).visible_shadow = False


# ── Clocks ───────────────────────────────────────────────────────────────────────
ROMEINS = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]


def dial(root, c, R, time, m_face, ink, roman=True, seconds=None):
    """A clock's face standing at c (facing +z), R across half of it, its hands at `time`."""
    x, y, z = c
    n = 48
    kit.mesh("plaat", [(x, y, z)] + [(x + R * math.cos(6.2832 * i / n), y + R * math.sin(6.2832 * i / n), z) for i in range(n)], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], m_face, root)
    V, F = [], []

    def bar(a, r0, r1, half, dz):
        s, k, b = math.sin(a), math.cos(a), len(V)
        V.extend([(x + s * q + k * e, y + k * q - s * e, z + dz) for q, e in ((r0, -half), (r0, half), (r1, half), (r1, -half))])
        F.append((b, b + 1, b + 2, b + 3))
    for i in range(60):
        bar(6.2832 * i / 60, R * (0.86 if i % 5 else 0.82), R * 0.91, R * (0.006 if i % 5 else 0.014), 0.001)
    hh, mm = time
    for a, L, half in ((6.2832 * (hh % 12 + mm / 60) / 12, 0.52, 0.03), (6.2832 * mm / 60, 0.8, 0.02)):
        bar(a, -R * 0.14, R * L, R * half, 0.006)
    kit.mesh("streepjes", V, F, ink, root)
    kit.lathe(under(root, "as", (x, y, z), 0, 0, 90), "asje", [(0.0, -0.01), (R * 0.05, -0.01), (R * 0.05, 0.0), (0.0, 0.0)], ink, (0, 0, 0), 14)
    if roman:
        for i, t in enumerate(ROMEINS):
            a = 6.2832 * i / 12
            street.text(root, t, (x + math.sin(a) * R * 0.68, y + math.cos(a) * R * 0.68, z + 0.0012), R * 0.2, ink, "DejaVuSerif-Bold.ttf", 0.0)


def wandklok(root, p, w, h, d):
    """A clock on the wall, its back at z = 0: a round one in a turned rim, or a regulator, long-cased behind glass, its pendulum
    hanging where it stopped."""
    wood, brass = builders.material(p.get("wood", MAHONIE)), builders.material(MESSING)
    face = builders.material({"color": [0.62, 0.59, 0.5], "color2": [0.48, 0.43, 0.33], "rough": 0.3, "noise": 0.6, "grime": 0.3, "bevel": 0.0})
    ink, t = builders.material({"color": [0.012, 0.011, 0.012], "rough": 0.4, "bevel": 0.0}), p.get("time", [2, 14])
    if p.get("case", "schijf") == "schijf":
        R = w / 2
        e = under(root, "schijf", (0, R, 0.0), 0, 0, 90)
        f = [(R, 0.0), (R, 0.02), (R * 0.985, 0.045), (R * 0.93, 0.058), (R * 0.88, 0.05), (R * 0.86, 0.034)]
        kit.lathe(e, "rand", f, wood if not p.get("brass") else brass, (0, 0, 0), 56, caps=False)
        kit.lathe(e, "ring", [(R * 0.87, 0.04), (R * 0.86, 0.048), (R * 0.835, 0.046), (R * 0.83, 0.036)], brass, (0, 0, 0), 56, caps=False)
        dial(root, (0, R, 0.032), R * 0.85, t, face, ink)
        kit.lathe(e, "glas", [(0.0, 0.05), (R * 0.4, 0.048), (R * 0.84, 0.038)], helder(), (0, 0, 0), 40, caps=False)
        return
    F = lambda u, v, q: (u, v, d + q)
    for a, b, c, e in ((-w / 2, -w / 2 + 0.018, 0.1, h - 0.12), (w / 2 - 0.018, w / 2, 0.1, h - 0.12), (-w / 2, w / 2, 0.1, 0.12), (-w / 2, w / 2, h - 0.14, h - 0.12)):
        manor.slab(at, a, b, c, e, 0.0, d, wood, "kast", root)
    manor.slab(at, -w / 2, w / 2, 0.1, h - 0.12, 0.0, 0.012, builders.material(dict(MAHONIE, tint=[0.3, 0.15, 0.1])), "rug", root)
    manor.rings(F, -w / 2, w / 2, 0.1, h - 0.12, [(0.0, 0.0), (0.0, 0.014), (0.008, 0.02), (0.026, 0.016), (0.032, 0.0)], wood, "deur", root, cap=False)
    manor.wrap(root, w, d, h - 0.12, [(0.0, 0.0), (0.02, 0.01), (0.045, 0.035), (0.05, 0.05), (0.02, 0.06), (0.0, 0.1), (-0.05, 0.12)], wood, "kroon", cz=d / 2)
    manor.wrap(root, w, d, 0.04, [(-0.09, -0.04), (-0.05, -0.02), (0.0, 0.03), (0.018, 0.045), (0.018, 0.06)], wood, "voet", cz=d / 2)
    R, cy = w * 0.36, h - 0.14 - w * 0.46
    dial(root, (0, cy, d * 0.55), R, t, face, ink)
    kit.lathe(under(root, "ring", (0, cy, d * 0.55), 0, 0, 90), "ring", [(R * 1.0, 0.0), (R * 1.0, 0.012), (R * 1.08, 0.01), (R * 1.1, -0.004)], brass, (0, 0, 0), 48, caps=False)
    low = 0.1 + (cy - R - 0.1) * 0.35
    manor.tube([(0, cy - R, d * 0.4), (0, low, d * 0.4)], 0.004, brass, 8, "slinger").parent = root
    kit.lathe(under(root, "lens", (0, low, d * 0.4), 0, 0, 90), "lens", [(0.0, -0.012), (w * 0.12, -0.009), (w * 0.16, 0.0), (w * 0.12, 0.009), (0.0, 0.012)], brass, (0, 0, 0), 36)
    kit.mesh("ruit", [F(-w / 2 + 0.03, 0.13, 0), F(w / 2 - 0.03, 0.13, 0), F(w / 2 - 0.03, h - 0.15, 0), F(-w / 2 + 0.03, h - 0.15, 0)], [(0, 1, 2, 3)], helder(), root)


kit.PROPS.update({f.__name__: f for f in (gebroken_ruit, scherven, toonkast, werklamp, wandklok, beest)})

import juwelier  # noqa: E402, F401  (the vault, the velvet necks, the watchmaker's bench)
import wapenhandel  # noqa: E402, F401  (the gun rack, the receipts, the cartridges)
import souvenirs  # noqa: E402, F401  (clogs, snow globes, cartons, racking)
import wisselkantoor  # noqa: E402, F401  (the cashiers' glass, the rates, the safe; the stockroom's bed and torch)
import drogist  # noqa: E402, F401  (the toppled shelving, the brown bottles, the candles)
import gaper  # noqa: E402, F401  (the carved head)
