# damned_waters/tools/blender/hotel.py
# Purpose: the lobby of the Grand Hotel de Keizerskroon: a crystal chandelier come down off its chain and lying in the water with
# half its lamps still burning, the desk with its wall of keys, a cage lift stuck between floors, a page's brass trolley, and the stairs
# where fourteen guests took the beds apart to shut the way up.
#   {"type": "kristallen", "size": [2.2, 1.4, 2.2], "lit": 0.55, "tilt": [34, 10], "seed"}      it lies on the floor, tipped over
#   {"type": "receptie", "size": [4.4, 1.12, 0.75]}      {"type": "sleutelkast", "size": [3.2, 1.7, 0.2], "gone": 14}
#   {"type": "kooilift", "size": [1.6, 2.5, 1.5], "up": 1.25}     stands behind an opening in a wall, its gate in it ("up": how high its floor hangs)
#   {"type": "kofferkar", "size": [1.25, 1.75, 0.65]}   {"type": "statietrap", "size": [5.2, 2.4, 1.9], "steps": 14}   (rising toward +x)
#   {"type": "bedden", "size": [2.2, 1.8, 0.8], "seed"}      mattresses, headboards and a wardrobe door, stacked in a hurry
#
# ELI5: a grand hotel ten minutes after the last bellboy left, with the bath still running.
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector, noise

import builders
import combino
import kit
import library_props
import manor
import street

at = lambda u, v, w: (u, v, w)
GOUD = {"color": [0.55, 0.36, 0.12], "color2": [0.3, 0.19, 0.07], "rough": 0.24, "metal": 1.0, "noise": 0.5, "grime": 0.5, "silt": 0.5, "bevel": 0.0}
NOTEN = {"manor": "wood", "ph": "dark_wood", "tint": [0.62, 0.42, 0.28], "gloss": 0.7, "bloom": 0.2, "scale": 0.9, "bevel": 0.003}
WARM = (1.0, 0.66, 0.34)


# ── The chandelier ───────────────────────────────────────────────────────────────
def kristallen(root, p, w, h, d):
    """Gilt arms in three tiers, strings of cut drops between them, a bowl of beads below; it came down on its side."""
    r = random.Random(p.get("seed", 5))
    brass = builders.material(GOUD)
    cut = builders.material({"color": [0.9, 0.93, 0.95], "rough": 0.0, "noise": 0.0, "bevel": 0.0})
    b = next(q for q in cut.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    for name, v in (("Transmission Weight", 0.94), ("IOR", 1.7), ("Roughness", 0.0), ("Coat Weight", 0.0), ("Emission Strength", 0.03)):      # (cut lead glass; a breath of its own light, or in the dark it's black)
        for l in list(b.inputs[name].links):
            cut.node_tree.links.remove(l)
        b.inputs[name].default_value = v
    b.inputs["Emission Color"].default_value = (1.0, 0.74, 0.46, 1.0)
    hot, dead = builders.emissive("kaarslamp", WARM, 26.0), builders.material({"color": [0.4, 0.38, 0.33], "rough": 0.15, "bevel": 0.0})
    body = builders.empty_at("kroon", (0, 0, 0), 0)          # it hangs by itself in here, then the whole of it is laid over
    body.parent, body.location = root, builders.g2b((0, w * p.get("sunk", 0.17), 0))
    lean = [math.radians(v) for v in p.get("tilt", (34, 10))]     # (not "roll": that would tip the floor its loose crystals lie on as well)
    body.rotation_euler = (Euler((lean[1], -lean[0], 0)).to_matrix() @ Euler((lean[0], lean[1], 0)).to_matrix()).to_euler()
    R = w / 2
    lay = body.rotation_euler.to_matrix()
    up, back = lay.inverted() @ Vector((0, 0, 1)), w * p.get("sunk", 0.17)

    def rest(q, over=0.02):
        """A point of it, not lower than the floor it fell on: the arms under it are bent flat."""
        b = Vector(builders.g2b(q))
        low = over - (lay @ b).z - back
        if low > 0:
            b += up * low
        return (b.x, b.z, -b.y)
    kit.lathe(body, "stam", [(0.0, -0.3), (0.05, -0.27), (0.075, -0.2), (0.04, -0.13), (0.03, 0.0), (0.09, 0.06), (0.1, 0.12), (0.045, 0.19), (0.028, 0.4), (0.07, 0.5), (0.055, 0.58), (0.02, 0.66), (0.05, 0.8), (0.03, 0.9), (0.03, 0.98), (0.11, 1.03), (0.12, 1.06), (0.05, 1.1), (0.012, 1.16)], brass, (0, 0, 0), 32)
    drops_V, drops_F = [], []

    def drop(c, s, long_=1.0, loose=False):
        c = c if loose else rest(c, s * 0.5)
        k, n = len(drops_V), 6
        a0 = r.uniform(0, 6)
        for y, q in ((0.55, 0.0), (0.2, 1.0), (-0.1, 0.92), (-1.0 * long_, 0.0)):
            if q == 0.0:
                drops_V.append((c[0], c[1] + y * s * 1.6, c[2]))
            else:
                drops_V.extend((c[0] + s * 0.55 * q * math.cos(a0 + 2 * math.pi * i / n), c[1] + y * s * 1.6, c[2] + s * 0.55 * q * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n))
        for i in range(n):
            j = (i + 1) % n
            drops_F.extend([(k, k + 1 + j, k + 1 + i), (k + 1 + i, k + 1 + j, k + 7 + j, k + 7 + i), (k + 7 + i, k + 7 + j, k + 13)])

    lamps, tips = [], []
    for tier, (count, reach, y, sag) in enumerate(((14, R, 0.0, 0.3), (10, R * 0.68, 0.4, 0.22), (6, R * 0.38, 0.74, 0.14))):
        ring = []
        for i in range(count):
            a = 2 * math.pi * (i + 0.5 * tier) / count
            c, s = math.cos(a), math.sin(a)
            pts = [((0.04 + (reach - 0.04) * t) * c, y + 0.04 - sag * math.sin(t * math.pi * 1.25) + 0.1 * t, (0.04 + (reach - 0.04) * t) * s) for t in (k / 64 for k in range(65))]
            for size, u, turn in ((0.085, 0.36, 1), (0.055, 0.72, -1)):        # a scroll under it, one over it
                q = rest(pts[round(u * 64)])
                manor.scroll(lambda x, y, z=0.0, c=c, s=s, q=q: rest((q[0] + x * c - z * s, q[1] + y, q[2] + x * s + z * c)), 0.0, -turn * size * 0.7, size * R / 1.35, 1.4, turn, 0.008, brass).parent = body
            pts = [rest(q) for q in pts]
            manor.tube(pts, [(0.024 - 0.009 * k / 64) * (1.0 + 0.2 * math.sin(k * 1.35)) for k in range(65)], brass, 12, "arm").parent = body
            kit.lathe(body, "kraag", [(0.0, -0.03), (0.03, -0.025), (0.036, 0.0), (0.03, 0.025), (0.0, 0.03)], brass, pts[32], 14)
            e = pts[-1]
            ring.append(e)
            kit.lathe(body, "schotel", [(0.0, -0.02), (0.02, -0.012), (0.07, 0.008), (0.074, 0.016), (0.022, 0.014), (0.017, 0.03), (0.017, 0.095), (0.0, 0.095)], brass, e, 18)
            on = r.random() < p.get("lit", 0.55)
            kit.lathe(body, "lampje", [(0.0, 0.095), (0.012, 0.097), (0.021, 0.125), (0.017, 0.155), (0.005, 0.185), (0.0, 0.192)], hot if on else dead, e, 12)
            if on:
                lamps.append((e[0], e[1] + 0.14, e[2]))
            for k in range(9):                               # a fringe under each cup
                q = 2 * math.pi * k / 9
                drop((e[0] + 0.068 * math.cos(q), e[1] - 0.045, e[2] + 0.068 * math.sin(q)), 0.043, 1.25)
        for i in range(count):                               # strings of beads from arm to arm, hanging
            a, b2 = Vector(ring[i]), Vector(ring[(i + 1) % count])
            for deep, n in ((0.12, 13), (0.24, 17)):
                for k in range(1, n):
                    t = k / n
                    q = a.lerp(b2, t)
                    drop((q.x, q.y - deep * 4 * t * (1 - t) - 0.02, q.z), 0.036 if k % 2 else 0.024, 0.7)
                drop((q.x * 0.5 + a.x * 0.5, a.y - deep - 0.09, q.z * 0.5 + a.z * 0.5), 0.062, 1.5)
        tips.append(ring)
    for i in range(28):                                      # and up from the wide ring to the crown, a tent of them
        g = 2 * math.pi * i / 28
        a, b2 = Vector((R * 0.62 * math.cos(g), 0.42, R * 0.62 * math.sin(g))), Vector((0.07 * math.cos(g), 1.05, 0.07 * math.sin(g)))
        for k in range(1, 22):
            t = k / 22
            q = a.lerp(b2, t)
            drop((q.x, q.y - 0.12 * 4 * t * (1 - t), q.z), 0.024, 0.6)
    for ring_r, y, n in ((0.4, -0.14, 34), (0.34, -0.23, 30), (0.27, -0.32, 24), (0.2, -0.41, 19), (0.13, -0.5, 13), (0.06, -0.58, 7)):
        for i in range(n):
            drop((ring_r * math.cos(2 * math.pi * i / n), y, ring_r * math.sin(2 * math.pi * i / n)), 0.055, 1.3)
    kit.mesh("kristal", drops_V, drops_F, cut, body)
    for _ in range(p.get("shards", 90)):                     # what came off it when it landed
        a, q = r.uniform(0, 6.28), R * r.uniform(0.8, 1.7)
        drops = builders.empty_at("los", (0, 0, 0), 0)
        drops.parent, drops.location = root, builders.g2b((q * math.cos(a), 0.018, q * math.sin(a)))
        k0 = len(drops_V)
        drop((0, 0, 0), r.uniform(0.024, 0.055), 1.1, True)
        V, F = drops_V[k0:], [tuple(j - k0 for j in f) for f in drops_F[-18:]]
        ob = kit.mesh("los_kristal", V, F, cut, drops)
        ob.rotation_euler = (math.radians(90), 0, r.uniform(0, 6))
    for i, c in enumerate(lamps):
        if i % 2 == 0 and p.get("power", 9.0):
            o = street.area_light(body, c, 0.05, 0.05, p.get("power", 9.0) * 2, WARM, "kaarslicht")
            o.data.type, o.data.shadow_soft_size = "POINT", 0.03
    chain = builders.material({"color": [0.3, 0.2, 0.08], "rough": 0.35, "metal": 1.0, "noise": 0.4, "bevel": 0.0})
    P = [(R * 0.2 + 0.1 * i + 0.06 * math.sin(i * 1.7), 0.02, -R * 0.9 - 0.09 * i + 0.1 * math.sin(i * 0.9)) for i in range(14)]     # its chain, fallen after it
    for i, (a, b2) in enumerate(zip(P, P[1:])):
        c = (Vector(a) + Vector(b2)) / 2
        manor.tube([a, tuple(c + Vector((0, 0.012 * (i % 2), 0))), b2], 0.011, chain, 8, "ketting").parent = root


def losse_lamp(root, p, w, h, d):
    """One candle of it torn out, still burning at the end of its wire, propped on what fell ("to": where the wire goes)."""
    brass = builders.material(GOUD)
    e = builders.empty_at("kaars", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((0, 0.27, 0)), (math.radians(-24), math.radians(16), 0)
    kit.lathe(e, "houder", [(0.0, -0.14), (0.017, -0.14), (0.017, -0.03), (0.07, -0.01), (0.074, 0.0), (0.02, 0.0), (0.017, 0.03), (0.0, 0.03)], brass, (0, 0, 0), 18)
    kit.lathe(e, "lampje", [(0.0, 0.03), (0.012, 0.032), (0.021, 0.06), (0.017, 0.09), (0.005, 0.12), (0.0, 0.127)], builders.emissive("kaarslamp", WARM, 26.0), (0, 0, 0), 12).visible_shadow = False
    x, _, z = p["pos"]
    tx, ty, tz = p["to"]
    a, b = Vector((0.0, 0.13, 0.05)), Vector((tx - x, ty, tz - z))
    manor.tube([tuple(a.lerp(b, t) - Vector((0, 0.3 * math.sin(math.pi * t) * (1 - 0.5 * t), 0)) + Vector((0.05 * math.sin(9 * t), 0.02, 0.05 * math.sin(7 * t)))) for t in (i / 18 for i in range(19))], 0.006, builders.material({"color": [0.05, 0.035, 0.022], "rough": 0.6, "bevel": 0.0}), 7, "snoer").parent = root


# ── The desk ─────────────────────────────────────────────────────────────────────
def receptie(root, p, w, h, d):
    """A long walnut desk, fielded panels between fluted pilasters, a marble top; a bell, the register, a lamp. It faces +z."""
    r = random.Random(p.get("seed", 2))
    wood, brass = builders.material(NOTEN), builders.material(GOUD)
    top = builders.material({"manor": "marble", "color": [0.03, 0.05, 0.042], "vein": [0.5, 0.5, 0.42], "veins": 0.6, "rough": 0.08, "local": True})
    kit.soft(root, "romp", (0, h / 2 - 0.03, -0.02), (w - 0.06, h - 0.1, d - 0.1), wood, 0.006, 2)
    F = lambda u, v, q: (u, v, d / 2 - 0.07 + q)
    n = max(3, round(w / 0.9))
    for i in range(n):
        a, b = -w / 2 + 0.12 + (w - 0.24) * i / n, -w / 2 + 0.12 + (w - 0.24) * (i + 1) / n
        manor.rings(F, a + 0.09, b - 0.09, 0.2, h - 0.2, [(0.0, 0.0), (0.0, 0.018), (0.014, 0.03), (0.03, 0.022), (0.045, 0.004), (0.09, 0.0), (0.13, 0.016)], wood, "paneel", root)
    for i in range(n + 1):
        u = -w / 2 + 0.12 + (w - 0.24) * i / n
        kit.soft(root, "pilaster", (u, h / 2, d / 2 - 0.055), (0.13, h - 0.24, 0.05), wood, 0.008, 2)
        for q in (-0.035, 0.0, 0.035):
            manor.tube([(u + q, 0.24, d / 2 - 0.027), (u + q, h - 0.2, d / 2 - 0.027)], 0.0075, wood, 8, "canneluur").parent = root
    for s in (-1, 1):                                        # its ends, panelled like its front
        E = lambda u, v, q, s=s: (s * (w / 2 - 0.03 + q), v, u)
        manor.rings(E, -d / 2 + 0.12, d / 2 - 0.13, 0.2, h - 0.2, [(0.0, 0.0), (0.0, 0.018), (0.014, 0.03), (0.03, 0.022), (0.045, 0.004), (0.09, 0.0), (0.13, 0.016)], wood, "paneel", root)
        manor.run(E, -d / 2 + 0.05, d / 2 - 0.02, 0.0, [(-0.1, 0.0), (0.035, 0.0), (0.035, 0.12), (0.02, 0.15), (-0.1, 0.16)], wood, "plint", root)
        manor.run(E, -d / 2 + 0.05, d / 2 - 0.02, h - 0.12, [(-0.1, 0.0), (0.0, 0.0), (0.03, 0.045), (0.035, 0.075), (-0.1, 0.09)], wood, "lijst", root)
    manor.run(F, -w / 2, w / 2, 0.0, [(-0.1, 0.0), (0.05, 0.0), (0.05, 0.12), (0.04, 0.135), (0.02, 0.15), (-0.1, 0.16)], wood, "plint", root)
    manor.run(F, -w / 2, w / 2, h - 0.12, [(-0.1, 0.0), (0.012, 0.0), (0.02, 0.02), (0.045, 0.045), (0.05, 0.075), (-0.1, 0.09)], wood, "lijst", root)
    kit.soft(root, "blad", (0, h - 0.018, 0.0), (w + 0.08, 0.036, d + 0.08), top, 0.012, 4)
    manor.tube([(-w / 2 + 0.05, 0.17, d / 2 + 0.09), (w / 2 - 0.05, 0.17, d / 2 + 0.09)], 0.02, brass, 14, "voetrail").parent = root
    for u in (-w * 0.3, 0.0, w * 0.3):
        manor.tube([(u, 0.17, d / 2 - 0.03), (u, 0.17, d / 2 + 0.09)], 0.012, brass, 10, "steun").parent = root
    kit.lathe(root, "bel", [(0.0, 0.0), (0.045, 0.0), (0.045, 0.008), (0.04, 0.012), (0.04, 0.02), (0.036, 0.036), (0.022, 0.05), (0.004, 0.055), (0.004, 0.066), (0.009, 0.07), (0.0, 0.076)], brass, (-w * 0.12, h, 0.2), 28)
    paper = builders.material({"color": [0.55, 0.51, 0.42], "rough": 0.8, "noise": 0.4, "bevel": 0.0})
    bound = builders.material({"color": [0.12, 0.018, 0.014], "rough": 0.5, "noise": 0.4, "bevel": 0.0})
    kit.soft(root, "band", (0.1, h + 0.008, 0.08), (0.62, 0.012, 0.42), bound, 0.003, 2)
    for s in (-1, 1):                                        # the register, open at tonight
        V = [(0.1 + s * 0.3 * t, h + 0.016 + 0.024 * math.sin(math.pi * min(1.0, t * 1.15)) ** 0.7, 0.08 + z) for t in (i / 8 for i in range(9)) for z in (-0.2, 0.2)]
        kit.mesh("bladzij", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if s > 0 else (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(8)], paper, root, smooth=True)
    ink = builders.material({"color": [0.02, 0.025, 0.06], "rough": 0.7, "bevel": 0.0})
    for s in (-1, 1):
        for i in range(11 if s < 0 else 7):
            z = -0.08 + i * 0.026
            a = 0.1 + s * 0.05 if s > 0 else 0.1 - 0.27
            kit.mesh("regel", [(a, h + 0.0415, z + 0.05), (a + r.uniform(0.12, 0.21), h + 0.0415, z + 0.05), (a + 0.12, h + 0.0415, z + 0.054), (a, h + 0.0415, z + 0.054)], [(0, 1, 2, 3)], ink, root)
    e = builders.empty_at("lamp", (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b((w * 0.34, h, -0.02))
    library_props.notary_lamp(e, {"seed": 3, "strength": 1.1}, 0.36, 0.42, 0.2)


def sleutelkast(root, p, w, h, d):
    """The wall of keys: a pigeonhole a room, its number on a brass disc, its key on a hook with a tassel, a letter in some.
    "gone": how many keys nobody handed in."""
    r = random.Random(p.get("seed", 9))
    wood, brass = builders.material(NOTEN), builders.material(GOUD)
    back = builders.material({"color": [0.03, 0.045, 0.038], "rough": 0.9, "noise": 0.4, "bevel": 0.0})
    paper = builders.material({"color": [0.55, 0.52, 0.44], "rough": 0.8, "noise": 0.3, "bevel": 0.0})
    cloth = [builders.material({"color": c, "rough": 0.95, "noise": 0.4, "bevel": 0.0}) for c in ([0.24, 0.02, 0.018], [0.3, 0.2, 0.05])]
    dark = builders.material({"color": [0.02, 0.018, 0.015], "rough": 0.6, "bevel": 0.0})
    cols, rows = round(w / 0.2), round((h - 0.12) / 0.2)
    kit.soft(root, "rug", (0, h / 2, -d + 0.01), (w, h, 0.02), back, 0.002, 1)
    cw, ch = w / cols, (h - 0.12) / rows
    for i in range(cols + 1):
        kit.soft(root, "schot", (-w / 2 + i * cw, (h - 0.12) / 2, -d / 2), (0.014, h - 0.12, d), wood, 0.003, 2)
    for j in range(rows + 1):
        kit.soft(root, "plank", (0, j * ch, -d / 2), (w, 0.014, d), wood, 0.003, 2)
    manor.run(at, -w / 2 - 0.03, w / 2 + 0.03, h - 0.11, [(-d, 0.0), (0.01, 0.0), (0.03, 0.03), (0.05, 0.07), (0.055, 0.1), (-d, 0.11)], wood, "kroonlijst", root)
    gone = set(r.sample(range(cols * rows), min(cols * rows, p.get("gone", 14))))
    for k in range(cols * rows):
        i, j = k % cols, k // cols
        u, v = -w / 2 + (i + 0.5) * cw, (j + 0.5) * ch
        kit.lathe(root, "nummer", [(0.0, 0.0), (0.017, 0.0), (0.017, 0.003), (0.0, 0.003)], brass, (0, 0, 0), 18).matrix_basis = Matrix.Translation(builders.g2b((u, v + ch * 0.36, 0.003))) @ Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Rotation(math.radians(180), 4, "X")
        street.text(root, str(100 * (rows - j) + i + 1), (u, v + ch * 0.36 - 0.001, 0.0075), 0.014, dark, "DejaVuSans-Bold.ttf", 0.0002)
        if r.random() < 0.3:
            kit.soft(root, "brief", (u + r.uniform(-0.02, 0.02), v - ch * 0.24, -d * 0.5), (cw * 0.62, 0.004 + r.random() * 0.02, d * 0.7), paper, 0.001, 1)
        if k in gone:
            continue
        x, y, z = u + 0.02, v + ch * 0.16, -0.012            # the hook, the key, its tassel
        manor.tube([(x, y + 0.004, -0.05), (x, y, z), (x, y + 0.012, z + 0.006)], 0.0022, brass, 6, "haakje").parent = root
        t = r.uniform(-0.12, 0.12)
        P = lambda a, b: (x + a * math.cos(t) - b * math.sin(t), y + a * math.sin(t) + b * math.cos(t), z + 0.004)
        manor.tube([P(0.011 * math.cos(q), -0.012 + 0.011 * math.sin(q)) for q in (2 * math.pi * m / 12 for m in range(13))], 0.0026, brass, 6, "oog").parent = root
        manor.tube([P(0, -0.022), P(0, -0.074)], 0.0027, brass, 6, "schacht").parent = root
        kit.mesh("baard", [P(0.002, -0.056), P(0.016, -0.056), P(0.016, -0.072), P(0.002, -0.072)], [(0, 1, 2, 3)], brass, root)
        kit.lathe(root, "kwast", [(0.0, 0.0), (0.009, 0.0), (0.0085, 0.035), (0.004, 0.042), (0.007, 0.05), (0.0, 0.056)], cloth[k % 7 == 0], P(-0.016, -0.085), 8)


# ── The lift ─────────────────────────────────────────────────────────────────────
def kooilift(root, p, w, h, d):
    """A cage lift from 1911, stopped with its floor at chest height: below it the pit, full of water; in it a lamp that's still
    on, a bench, a hand's marks on the glass. Its front is at z = 0, facing +z; the shaft runs back behind the wall."""
    r = random.Random(p.get("seed", 6))
    brass, wood = builders.material(GOUD), builders.material(NOTEN)
    iron = builders.material({"color": [0.03, 0.028, 0.026], "rough": 0.5, "metal": 0.7, "noise": 0.5, "rust": 0.4, "bevel": 0.0})
    brick = builders.material({"ph": "dark_brick_wall", "tint": [0.4, 0.37, 0.35], "scale": 1.0})
    up, X = p.get("up", 1.25), w / 2
    V = [(-X - 0.1, -1.6, -d - 0.2), (X + 0.1, -1.6, -d - 0.2), (X + 0.1, 5.2, -d - 0.2), (-X - 0.1, 5.2, -d - 0.2), (-X - 0.1, -1.6, -0.1), (X + 0.1, -1.6, -0.1), (X + 0.1, 5.2, -0.1), (-X - 0.1, 5.2, -0.1)]
    kit.mesh("schacht", V, [(0, 1, 2, 3), (4, 0, 3, 7), (1, 5, 6, 2)], brick, root)
    kit.mesh("putwater", [(-X, -0.02, -d - 0.2), (X, -0.02, -d - 0.2), (X, -0.02, -0.1), (-X, -0.02, -0.1)], [(3, 2, 1, 0)], builders.material("canal_water"), root)
    for x in (-X + 0.03, X - 0.03):                          # guide rails, cables under the car
        kit.soft(root, "geleider", (x, 1.8, -d * 0.55), (0.05, 6.8, 0.07), iron, 0.004, 1)
    for k in range(3):
        manor.tube([(-0.12 + 0.12 * k, up - 0.16, -d * 0.6), (-0.1 + 0.13 * k, 0.3, -d * 0.58), (-0.16 + 0.15 * k, -0.1, -d * 0.6)], 0.011, iron, 7, "kabel").parent = root
    kit.soft(root, "kooivloer", (0, up - 0.09, -d / 2 - 0.08), (w - 0.1, 0.18, d - 0.1), wood, 0.01, 2)      # the car: floor, back, sides, a mirror, its lamp
    B = lambda u, v, q: (u, up + v, -d - 0.02 + q)
    kit.soft(root, "kooirug", (0, up + 1.15, -d - 0.05), (w - 0.1, 2.3, 0.04), wood, 0.004, 1)
    for a, b in ((-X + 0.1, -0.02), (0.02, X - 0.1)):
        manor.rings(B, a, b, 0.12, 0.92, [(0.0, 0.0), (0.0, 0.014), (0.014, 0.022), (0.03, 0.012), (0.05, 0.0), (0.09, 0.01)], wood, "paneel", root)
    kit.mesh("spiegel", [B(-X + 0.14, 1.04, 0.006), B(X - 0.14, 1.04, 0.006), B(X - 0.14, 2.1, 0.006), B(-X + 0.14, 2.1, 0.006)], [(0, 1, 2, 3)], builders.material({"color": [0.5, 0.52, 0.5], "rough": 0.05, "metal": 1.0, "noise": 0.4, "grime": 0.6, "bevel": 0.0}), root)
    kit.soft(root, "bankje", (0, up + 0.44, -d + 0.14), (w - 0.24, 0.07, 0.3), builders.material({"manor": "velvet", "color": [0.15, 0.014, 0.014]}), 0.025, 4)
    kit.lathe(root, "bol", [(0.0, -0.11), (0.06, -0.09), (0.1, -0.03), (0.1, 0.02), (0.06, 0.07), (0.03, 0.08)], builders.emissive("liftlamp", WARM, 11.0), (0, up + 2.16, -d * 0.55), 24)
    if p.get("power", 200.0):
        o = street.area_light(root, (0, up + 1.98, -d * 0.55), 0.2, 0.2, p.get("power", 200.0), WARM, "liftlicht")
        o.data.type, o.data.shadow_soft_size = "POINT", 0.09
    for x in (-X + 0.07, X - 0.07):                          # its sides: brass bars with a scroll at the top
        for i in range(7):
            z = -0.18 - (d - 0.3) * i / 6
            manor.tube([(x, up, z), (x, up + 2.2, z)], 0.009, brass, 7, "spijl").parent = root

    def scissor(y0, y1, z, squeeze):                         # a folding gate, dragged part of the way open
        n = 9
        wide = (w - 0.1) * squeeze
        for i in range(n + 1):
            x = -X + 0.05 + wide * i / n
            kit.soft(root, "hekspijl", (x, (y0 + y1) / 2, z), (0.018, y1 - y0, 0.012), brass, 0.003, 1)
        rows = 4
        for j in range(rows):
            a, b = y0 + (y1 - y0) * (j + 0.12) / rows, y0 + (y1 - y0) * (j + 0.88) / rows
            for i in range(n):
                x0, x1 = -X + 0.05 + wide * i / n, -X + 0.05 + wide * (i + 1) / n
                for q0, q1, dz in ((a, b, 0.009), (b, a, -0.009)):
                    manor.tube([(x0, q0, z + dz), (x1, q1, z + dz)], 0.0055, brass, 6, "schaar").parent = root

    scissor(0.04, h - 0.04, 0.03, 0.97)
    scissor(up + 0.02, up + 2.1, -0.16, 0.62)
    frame = lambda u, v, q: (u, v, 0.02 + q)                 # round the opening: a brass arch, the dial over it
    manor.rings(frame, -X - 0.14, X + 0.14, 0.0, h + 0.14, [(0.0, 0.0), (0.0, 0.03), (0.02, 0.045), (0.06, 0.05), (0.08, 0.035), (0.12, 0.035), (0.14, 0.02), (0.14, -0.03)], brass, "lijst", root, cap=False, sides="lrt")
    if p.get("over"):                                        # the panel over it, up to the cornice
        O = lambda u, v, q: (u, h + 0.14 + v, 0.012 + q)
        manor.slab(O, -X - 0.16, X + 0.16, 0.0, p["over"], -0.03, 0.0, wood, "boven", root)
        manor.rings(O, -X - 0.06, X + 0.06, 0.08, p["over"] - 0.1, [(0.0, 0.0), (0.0, 0.014), (0.016, 0.022), (0.034, 0.012), (0.05, 0.004)], wood, "paneel", root)
    c = (0.0, h + 0.3)
    ring = [(c[0] + 0.34 * math.cos(math.pi * i / 24), c[1] + 0.34 * math.sin(math.pi * i / 24)) for i in range(25)]
    kit.prism(root, "wijzerplaat", [(c[0] - 0.34, c[1])] + list(reversed(ring)), 0.02, wood, ((0, 0, 0.02), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    manor.tube([(x, y, 0.045) for x, y in ring], 0.012, brass, 8, "rand").parent = root
    dark = builders.material({"color": [0.5, 0.4, 0.2], "rough": 0.4, "metal": 0.6, "bevel": 0.0})
    for i, t in enumerate(("4", "3", "2", "1", "0")):
        a = math.pi * (i + 0.5) / 5
        street.text(root, t, (c[0] + 0.26 * math.cos(a), c[1] + 0.26 * math.sin(a), 0.043), 0.075, dark, "DejaVuSerif-Bold.ttf", 0.001)
    a = math.pi * 3.95 / 5
    manor.tube([(c[0], c[1] + 0.02, 0.055), (c[0] + 0.2 * math.cos(a), c[1] + 0.2 * math.sin(a), 0.055)], 0.007, brass, 7, "wijzer").parent = root


# ── The page's trolley, the stairs, and what's on them ───────────────────────────
def kofferkar(root, p, w, h, d):
    """A birdcage trolley, brass hoops over a carpeted deck, loaded for guests who had gone."""
    import square
    r = random.Random(p.get("seed", 4))
    brass, rubber = builders.material(dict(GOUD, rough=0.18)), builders.material({"color": [0.02, 0.02, 0.02], "rough": 0.6, "bevel": 0.0})
    kit.soft(root, "dek", (0, 0.2, 0), (w, 0.05, d), builders.material({"manor": "velvet", "color": [0.14, 0.013, 0.013]}), 0.015, 3)
    manor.tube([(-w / 2, 0.2, -d / 2), (w / 2, 0.2, -d / 2), (w / 2, 0.2, d / 2), (-w / 2, 0.2, d / 2), (-w / 2, 0.2, -d / 2)], 0.02, brass, 10, "bumper").parent = root
    for s in (-1, 1):
        z = s * (d / 2 - 0.05)
        P = [(-w / 2 + 0.06, 0.22, z), (-w / 2 + 0.06, h - 0.4, z)] + [(-(w / 2 - 0.06) * math.cos(math.pi * i / 16), h - 0.4 + 0.38 * math.sin(math.pi * i / 16), z * (1 - 0.55 * math.sin(math.pi * i / 16))) for i in range(1, 16)] + [(w / 2 - 0.06, h - 0.4, z), (w / 2 - 0.06, 0.22, z)]
        manor.tube(P, 0.016, brass, 12, "beugel").parent = root
        for x in (-w / 2 + 0.12, w / 2 - 0.12):
            kit.lathe(root, "wiel", [(0.0, -0.022), (0.06, -0.022), (0.085, -0.014), (0.085, 0.014), (0.06, 0.022), (0.0, 0.022)], rubber, (0, 0, 0), 22).matrix_basis = Matrix.Translation(builders.g2b((x, 0.087, z))) @ Matrix.Rotation(math.radians(90), 4, "X")
    manor.tube([(-w / 2 + 0.1, h - 0.36, 0), (w / 2 - 0.1, h - 0.36, 0)], 0.013, brass, 10, "kledingstang").parent = root
    kit.lathe(root, "knop", [(0.0, 0.0), (0.03, 0.01), (0.04, 0.04), (0.02, 0.07), (0.0, 0.09)], brass, (0, h - 0.03, 0), 20)
    e = builders.empty_at("lading", (0, 0, 0), 0)
    e.parent, e.location = root, builders.g2b((0, 0.225, 0))
    square.koffer(e, r, -0.3, 0.02, 4, lying=False)
    square.koffer(e, r, 0.1, -0.04, -6, lying=False)
    square.koffer(e, r, 0.42, 0.05, 86, lying=False, small=True)


def gedraaid(profile, n=6):
    """A turner's curve through the profile's points (Catmull-Rom), so a post seen close has no corners. Two points of the same
    radius stay a straight piece."""
    P, out = [profile[0], *profile, profile[-1]], []
    for (r0, y0), (r1, y1), (r2, y2), (r3, y3) in zip(P, P[1:], P[2:], P[3:]):
        for i in range(n):
            t = i / n
            q = lambda a, b, c, e: 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3)
            out.append((r1 if r1 == r2 else max(0.0, q(r0, r1, r2, r3)), y1 + (y2 - y1) * t))
    return out + [profile[-1]]


def portaal(root, p, w, h, d):
    """The surround of the way in: two walnut pilasters on marble feet, a lintel and a cornice with a brass line in it. `w` x `h` is
    the opening they leave (the game hangs its door there), `d` how deep they stand."""
    wood, brass = builders.material(NOTEN), builders.material(GOUD)
    stone = builders.material({"manor": "marble", "color": [0.42, 0.4, 0.36], "vein": [0.2, 0.19, 0.18], "rough": 0.14, "local": True})
    P = 0.2
    for s in (-1, 1):
        x = s * (w / 2 + P / 2 + 0.01)
        kit.soft(root, "voet", (x, 0.11, 0), (P + 0.05, 0.22, d + 0.05), stone, 0.012, 3)
        kit.soft(root, "stijl", (x, (h + 0.22) / 2, 0), (P, h - 0.22, d), wood, 0.008, 3)
        for k in (-0.05, 0.0, 0.05):
            kit.soft(root, "lijst", (x + k, h * 0.52, d / 2 + 0.006), (0.018, h * 0.72, 0.014), wood, 0.005, 2)
    W = w + 2 * P
    kit.soft(root, "latei", (0, h + 0.15, 0), (W + 0.02, 0.3, d), wood, 0.008, 3)
    kit.soft(root, "biesje", (0, h + 0.05, d / 2 + 0.004), (W - 0.04, 0.02, 0.012), brass, 0.003, 2)
    for y, out, t in ((0.33, 0.04, 0.05), (0.38, 0.08, 0.05), (0.425, 0.12, 0.035)):
        kit.soft(root, "kroonlijst", (0, h + y, out / 2), (W + out * 2, t, d + out), wood, 0.012, 3)


def statietrap(root, p, w, h, d):
    """The great stair: marble treads, a red runner held by brass rods, a turned newel and an oak rail. It rises toward +x along
    a wall at -z to a landing, `w` long and `h` high, `d` wide."""
    if p.get("flip"):                                        # (the wall on its other side)
        e = builders.empty_at("spiegelbeeld", (0, 0, 0), 0)
        e.parent, e.scale, root = root, (1.0, -1.0, 1.0), e
    n = p.get("steps", 14)
    stone = builders.material({"manor": "marble", "color": [0.42, 0.4, 0.36], "vein": [0.2, 0.19, 0.18], "rough": 0.14, "local": True})
    red, brass, wood = builders.material({"manor": "velvet", "color": [0.17, 0.014, 0.014]}), builders.material(GOUD), builders.material(NOTEN)
    run, rise = w / n, h / n
    for i in range(n):
        x, y = -w / 2 + run * i, rise * (i + 1)
        kit.soft(root, "trede", (x + (w / 2 - x) / 2 + 0.0, y - rise / 2, 0), (w / 2 - x, rise - 0.002, d), stone, 0.012, 3)
        kit.soft(root, "loper", (x + run / 2 + 0.006, y + 0.005, 0), (run, 0.012, d * 0.58), red, 0.004, 2)
        kit.soft(root, "loper", (x - 0.004, y - rise / 2, 0), (0.012, rise, d * 0.58), red, 0.004, 2)
        manor.tube([(x + 0.012, y - rise + 0.02, -d * 0.31), (x + 0.012, y - rise + 0.02, d * 0.31)], 0.007, brass, 8, "roede").parent = root
        for k in (0.25, 0.75):                               # the balusters
            tall = (rise + 0.9 + (h - rise) * (run * (i + k) - run * 0.25) / (w - run * 0.65) - y) / 0.84      # (up into the rail, which climbs evenly over the steps)
            kit.lathe(root, "spijl", [(q, v * tall) for q, v in gedraaid([(0.022, 0.0), (0.022, 0.05), (0.012, 0.07), (0.018, 0.18), (0.027, 0.3), (0.018, 0.44), (0.011, 0.56), (0.016, 0.62), (0.011, 0.68), (0.02, 0.78), (0.02, 0.84)], 4)], brass, (x + run * k, y, d / 2 - 0.09), 14)
    side = [(-w / 2 - 0.02, 0.0)] + [q for i in range(n) for q in ((-w / 2 + run * i - 0.02, rise * i), (-w / 2 + run * i - 0.02, rise * (i + 1) - 0.05))] + [(w / 2 + p.get("landing", 0.0), h - 0.05), (w / 2 + p.get("landing", 0.0), 0.0)]
    kit.mesh("wang", [(x, y, d / 2 + 0.012) for x, y in side], [tuple(range(len(side)))[::-1]], wood, root)       # its side, panelled in walnut
    for i in range(1, n - 1, 3):
        x0, x1 = -w / 2 + run * i + 0.1, -w / 2 + run * (i + 3) - 0.06
        y0, y1 = 0.2, rise * i - 0.1
        if y1 - y0 > 0.25:
            manor.rings(lambda u, v, q: (u, v, d / 2 + 0.012 + q), x0, x1, y0, y1, [(0.0, 0.0), (0.0, 0.014), (0.016, 0.024), (0.034, 0.012), (0.05, 0.004), (0.12, 0.014)], wood, "paneel", root, cap=True)
    L = p.get("landing", 0.0)
    if L:
        kit.soft(root, "bordes", (w / 2 + L / 2, h / 2, 0), (L, h - 0.002, d), stone, 0.012, 3)
        kit.soft(root, "loper", (w / 2 + L / 2, h + 0.005, 0), (L, 0.012, d * 0.58), red, 0.004, 2)
    b = 0.9
    manor.tube([(-w / 2 - 0.12, rise + b - 0.02, d / 2 - 0.09), (-w / 2 + run * 0.25, rise + b, d / 2 - 0.09), (w / 2 - run * 0.4, h + b, d / 2 - 0.09), (w / 2 + 0.2, h + b + 0.02, d / 2 - 0.09)], 0.034, wood, 14, "leuning").parent = root
    kit.lathe(root, "hoofdbaluster", gedraaid([(0.11, 0.0), (0.11, 0.18), (0.08, 0.21), (0.07, 0.3), (0.1, 0.5), (0.075, 0.78), (0.055, 0.9), (0.09, 0.96), (0.09, 1.04), (0.03, 1.08), (0.075, 1.14), (0.1, 1.22), (0.075, 1.3), (0.02, 1.34), (0.0, 1.36)]), wood, (-w / 2 - 0.1, 0, d / 2 - 0.09), 28)
    kit.lathe(root, "bol", [(0.12 * math.sin(math.pi * i / 20), 1.5 - 0.15 * math.cos(math.pi * i / 20)) for i in range(21)], builders.emissive("trapbol", WARM, 7.0), (-w / 2 - 0.1, 0, d / 2 - 0.09), 24)


def bedden(root, p, w, h, d):
    """What fourteen people had to hand on the second floor: mattresses on end, headboards, a wardrobe door, sheets stuffed in the gaps."""
    r = random.Random(p.get("seed", 3))
    ticking = [builders.material({"ph": "rough_linen", "mono": 1.0, "tint": c, "rough": 0.95, "grime": 0.6, "streaks": 0.4, "bevel": 0.0}) for c in ([0.4, 0.38, 0.33], [0.3, 0.31, 0.33], [0.42, 0.37, 0.29])]
    wood = builders.material(NOTEN)
    for i in range(3):
        W, H, T = r.uniform(0.95, 1.4), r.uniform(1.7, 1.95), 0.21
        nx, ny, V = 26, 34, []
        x, lean, turn = -w / 2 + w * (i + 0.5) / 3 + r.uniform(-0.1, 0.1), math.radians(r.uniform(-14, 14)), math.radians(r.uniform(-9, 9))
        for side in (1, -1):
            for j in range(ny + 1):
                for k in range(nx + 1):
                    u, v = k / nx - 0.5, j / ny
                    edge = min(1.0, min(0.5 - abs(u), 0.5 - abs(v - 0.5)) * 9)
                    tuft = 0.022 * (math.sin(u * W * 21) * math.sin(v * H * 21)) ** 2
                    q = side * (T / 2 * (0.62 + 0.38 * math.sqrt(max(0.0, edge))) + 0.012 * noise.noise((u * 5, v * 6, i)) - tuft) + 0.12 * math.sin(v * 2.4 + i) * (v - 0.2)
                    a, b = u * W, v * H
                    a, b = a * math.cos(lean) - b * math.sin(lean), a * math.sin(lean) + b * math.cos(lean)
                    V.append((x + a * math.cos(turn) + q * math.sin(turn), max(0.0, b + 0.1), (i - 1) * 0.16 + q * math.cos(turn) - a * math.sin(turn)))
        c, m = nx + 1, (nx + 1) * (ny + 1)
        F = [(j * c + k, j * c + k + 1, (j + 1) * c + k + 1, (j + 1) * c + k) for j in range(ny) for k in range(nx)] + [(m + j * c + k, m + (j + 1) * c + k, m + (j + 1) * c + k + 1, m + j * c + k + 1) for j in range(ny) for k in range(nx)]
        rim = [k for k in range(c)] + [j * c + nx for j in range(1, ny + 1)] + [ny * c + k for k in range(nx - 1, -1, -1)] + [j * c for j in range(ny - 1, 0, -1)]
        F += [(rim[k], m + rim[k], m + rim[(k + 1) % len(rim)], rim[(k + 1) % len(rim)]) for k in range(len(rim))]
        manor.fab("matras", V, F, ticking[i], root, 60)
    for x, y, a, t in ((-w * 0.18, 0.7, 24, 0.3), (w * 0.24, 0.62, -16, 0.34)):       # headboards across the front
        B = lambda u, v, q, x=x, y=y, a=math.radians(a), t=t: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a), t + q)
        manor.slab(B, -0.75, 0.75, -0.32, 0.32, 0.0, 0.035, wood, "hoofdbord", root)
        manor.rings(B, -0.66, 0.66, -0.24, 0.24, [(0.0, 0.035), (0.0, 0.05), (0.02, 0.056), (0.05, 0.044), (0.07, 0.036)], wood, "paneel", root)
        for s in (-1, 1):
            manor.tube([B(s * 0.75, -0.6, 0.02), B(s * 0.75, 0.42, 0.02)], 0.03, wood, 12, "stijl").parent = root


kit.PROPS.update({"kristallen": kristallen, "losse_lamp": losse_lamp, "receptie": receptie, "sleutelkast": sleutelkast, "kooilift": kooilift, "kofferkar": kofferkar, "statietrap": statietrap, "portaal": portaal, "bedden": bedden})
