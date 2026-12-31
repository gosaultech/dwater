# damned_waters/tools/blender/metrohal.py
# Purpose: the ticket hall of the metro under the Rokin, seen from inside: the two escalators running down into water that still has the
# station's lamps burning in it, the glass case of finds between them, the gate line shut, the ticket machines, the great lintel with the
# line's name; and at the head of the stairs, side by side, the shoes of the people who went down.
#   {"type": "roltrapput", "size": [7.6, 5.0, 8.0], "brim": -0.5, "seed"}      its open end is local +z (z = 0, the head of the stairs); it runs to -z
#   {"type": "poortjes", "size": [9.9, 1.05, 1.5], "lanes": 9}                 a line of gates along local x, shut; you'd come at them from +z
#   {"type": "kaartautomaat", "size": [0.8, 1.85, 0.6], "on": true}            faces +z
#   {"type": "metronaam", "size": [w, h, 0.05], "text"}                        steel letters stood off a wall
#   {"type": "schoenenrij", "size": [3.0, 0, 0.4], "pairs": 9, "seed"}         pairs of shoes set down neatly, toes to -z
#
# ELI5: a swimming pool with its underwater lamps on, where the stairs used to go to the train.
import math
import random

from mathutils import Vector

import builders
import combino
import hero_props
import kit
import manor
import metro
import street
import zakelijk  # noqa: F401  (its tiles)

M = builders.material
STEEL = {"color": [0.4, 0.41, 0.42], "rough": 0.27, "metal": 0.95, "noise": 0.45, "grime": 0.8, "silt": 0.7, "bevel": 0.0}


def roltrapput(root, p, w, h, d):
    r = random.Random(p.get("seed", 7))
    X, brim, deep, mouth = w / 2, p.get("brim", -0.5), -metro.RISE * metro.STEPS, p.get("mouth", 3.7)
    m = {"step": M({"manor": "treden"}), "yellow": M({"color": [0.6, 0.4, 0.02], "rough": 0.5, "noise": 0.4, "bevel": 0.0}), "steel": M(STEEL), "rubber": M({"color": [0.012, 0.012, 0.012], "rough": 0.35, "noise": 0.3, "bevel": 0.0}),
         "led": builders.emissive("roltrap_led", (0.75, 1.0, 0.92), p.get("led", 9.0)), "glass": combino._glass("metro_glas", (0.8, 0.9, 0.87), 0.2), "lamp": builders.emissive("metro_balk", (0.78, 1.0, 0.94), p.get("lamps", 11.0))}
    tile, stone = M(p.get("tile", {"manor": "tegel", "size": [0.9, 0.45], "color": [0.34, 0.37, 0.35], "gap": 0.004})), M({"manor": "terrazzo", "color": [0.05, 0.05, 0.052]})
    lime = M({"manor": "beton"})
    zt, back, under = -0.35, -d - 9.0, brim - 1.3            # (the head of the stairs; the hall below; its ceiling, under water)
    for s in (1, -1):
        V = [(s * X, 0, 0.0), (s * X, mouth, 0.0), (s * X, mouth, -d), (s * X, under, -d), (s * X, under, back), (s * X, deep, back), (s * X, deep, 0.0)]
        kit.mesh("putwand", V, [(6, 5, 4, 3, 0), (0, 3, 2, 1)] if s > 0 else [(0, 3, 4, 5, 6), (1, 2, 3, 0)], tile, root)
    kit.mesh("kopwand", [(-X, under, -d), (X, under, -d), (X, mouth, -d), (-X, mouth, -d), (-X, deep, back), (X, deep, back), (X, under, back), (-X, under, back)], [(0, 1, 2, 3), (4, 5, 6, 7)], tile, root)
    kit.mesh("kopwand_voor", [(-X, 0.0, zt), (X, 0.0, zt), (X, deep, 0.0), (-X, deep, 0.0)], [(3, 2, 1, 0)], tile, root)
    kit.mesh("halvloer", [(-X, deep, 0), (X, deep, 0), (X, deep, back), (-X, deep, back)], [(0, 1, 2, 3)], stone, root)
    kit.mesh("halplafond", [(-X, under, -d), (X, under, -d), (X, under, back), (-X, under, back)], [(3, 2, 1, 0)], lime, root)
    kit.mesh("bordes", [(-X, 0.0, 0.16), (X, 0.0, 0.16), (X, 0.0, zt), (-X, 0.0, zt)], [(0, 1, 2, 3)], M(STEEL), root)
    for i in range(int((w - 0.2) / 0.9) + 1):                # the soffit over the stairs: concrete ribs
        x = -X + 0.1 + (w - 0.2) * i / int((w - 0.2) / 0.9)
        kit.soft(root, "rib", (x, mouth - 0.09, -d / 2), (0.14, 0.2, d), lime, 0.012, 2)
    kit.mesh("soffiet", [(-X, mouth, 0), (X, mouth, 0), (X, mouth, -d), (-X, mouth, -d)], [(3, 2, 1, 0)], lime, root)
    kit.soft(root, "latei", (0, (mouth + h) / 2, 0.02), (w + 0.02, h - mouth, 0.34), M({"color": [0.02, 0.021, 0.023], "rough": 0.35, "noise": 0.4, "grime": 0.8, "streaks": 0.5, "bevel": 0.0}), 0.01, 2)
    lanes = [-X + 0.95, X - 0.95]
    for x in lanes:
        metro.roltrap(root, x, zt, -0.002, m, r)
    half, slope = X - 1.95, math.atan2(metro.RISE, metro.RUN)       # the case of finds between them
    ln = math.hypot(metro.RISE * metro.STEPS, metro.RUN * metro.STEPS)
    L = lambda u, v, s: Vector((u, 0.42 - s * math.sin(slope) + v * math.cos(slope), zt - s * math.cos(slope) - v * math.sin(slope)))
    quad = lambda name, c, mm: kit.mesh(name, [tuple(L(*q)) for q in c], [(0, 1, 2, 3)], mm, root)
    quad("plank", [(-half, 0, 0), (half, 0, 0), (half, 0, ln), (-half, 0, ln)], M({"color": [0.4, 0.38, 0.34], "rough": 0.8, "noise": 0.3, "bevel": 0.0}))
    quad("dekglas", [(-half, 0.24, 0), (half, 0.24, 0), (half, 0.24, ln), (-half, 0.24, ln)], m["glass"])
    for s in (-1, 1):
        quad("zijwand", [(s * half, -0.9, 0), (s * half, 0.24, 0), (s * half, 0.24, ln), (s * half, -0.9, ln)], m["steel"])
        manor.tube([tuple(L(s * (half - 0.03), 0.215, 0.05)), tuple(L(s * (half - 0.03), 0.215, ln - 0.05))], 0.011, m["led"], 6, "vitrinelicht").parent = root
    for i in range(int(ln / 1.2) + 1):
        s = min(ln, i * 1.2)
        manor.tube([tuple(L(-half, 0.245, s)), tuple(L(half, 0.245, s))], 0.014, m["steel"], 6, "roede").parent = root
    kit.mesh("kopplaat", [(-half, 0.0, zt), (half, 0.0, zt), tuple(L(half, 0.24, 0)), tuple(L(-half, 0.24, 0))], [(0, 1, 2, 3)], m["steel"], root)
    metro.finds(root, L, half - 0.05, ln, r)
    for s in (-1, 1):                                        # its lamps, under the water, all still on
        for a, b in ((0.12, 0.38), (0.44, 0.7), (0.76, 1.0)):
            manor.tube([(s * (X - 0.03), 1.0 - metro.RISE * metro.STEPS * t, zt - metro.RUN * metro.STEPS * t) for t in (a, b)], 0.035, m["lamp"], 8, "wandlicht").parent = root
    for i in range(3):
        z = -d - 1.0 - 2.6 * i
        kit.soft(root, "balklicht", (0, under - 0.04, z), (w * 0.62, 0.06, 0.16), m["lamp"], 0.01, 2)
        street.area_light(root, (0, under - 0.12, z), w * 0.6, 0.3, 170.0 * p.get("power", 1.0), (0.72, 1.0, 0.9), "hallicht").rotation_euler = (0.0, 0.0, 0.0)
    if p.get("who", True):
        metro.schim(root, (p.get("who_x", 0.2), deep + 2.2, -6.4), r)
    e = 0.02
    P = [(zt - 0.02, brim), (zt - 0.02, deep - 0.3), (back - 0.2, deep - 0.3), (back - 0.2, under + 0.2), (-d - e, under + 0.2), (-d - e, brim)]
    k = len(P)
    ob = kit.mesh("water", [(s * (X + e), y, z) for s in (-1, 1) for z, y in P], [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)],
                  M({"manor": "lichtwater", "murk": p.get("murk", 0.12), "glow": p.get("glow", 0.12), "ripple": 0.12}), root)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def poortjes(root, p, w, h, d):
    """Steel cabinets with rounded ends, a pair of glass wings shut between each two, a card reader on each and a red cross lit over it."""
    r, n = random.Random(p.get("seed", 3)), p.get("lanes", 9)
    steel, black, glass = M(STEEL), M({"color": [0.012, 0.012, 0.014], "rough": 0.12, "bevel": 0.0}), combino._glass("poortglas", (0.75, 0.88, 0.86), 0.25)
    red, dead = builders.emissive("poort_rood", (1.0, 0.05, 0.02), 7.0), M({"color": [0.1, 0.02, 0.02], "rough": 0.2, "bevel": 0.0})
    wide = 0.2
    for i in range(n + 1):
        x = -w / 2 + wide / 2 + (w - wide) * i / n
        sec = [(x - wide / 2, -d / 2 + 0.1)] + [(x - wide / 2 * math.cos(q), -d / 2 + 0.1 - 0.1 * math.sin(q)) for q in (math.pi * j / 8 for j in range(9))] + [(x + wide / 2, d / 2 - 0.1)] + [(x + wide / 2 * math.cos(q), d / 2 - 0.1 + 0.1 * math.sin(q)) for q in (math.pi * j / 8 for j in range(9))]
        for lo, hi, mm, grow in ((0.0, 0.09, black, -0.012), (0.09, h - 0.06, steel, 0.0), (h - 0.055, h, black, 0.0)):
            k = len(sec)
            V = [(x + (a - x) * (1 + grow / (wide / 2)), y, b) for y in (lo, hi) for a, b in sec]
            kit.mesh("poortkast", V, [tuple(range(2 * k - 1, k - 1, -1)), tuple(range(k))] + [((j + 1) % k, j, k + j, k + (j + 1) % k) for j in range(k)], mm, root)
        manor.tube([(x - wide / 2 - 0.002, h * 0.55, -d / 2 + 0.12), (x - wide / 2 - 0.002, h * 0.55, d / 2 - 0.12)], 0.004, black, 6, "naad").parent = root
        on = r.random() > 0.2
        for s in (-1, 1):                                    # the lamp in its end: a cross
            for t in (-1, 1):
                manor.tube([(x - 0.03, h - 0.17 - 0.03 * t, s * (d / 2 + 0.001)), (x + 0.03, h - 0.17 + 0.03 * t, s * (d / 2 + 0.001))], 0.006, red if on else dead, 6, "kruisje").parent = root
        kit.soft(root, "lezer", (x, h + 0.012, d / 2 - 0.22), (0.12, 0.03, 0.16), black, 0.006, 3, rot_x=12)
        if i == n:
            continue
        a, b = x + wide / 2, x + (w - wide) / n - wide / 2
        gone = i in p.get("broken", ())
        for lo, hi, s in ((a, (a + b) / 2 - 0.012, 1), ((a + b) / 2 + 0.012, b, -1)):
            if gone and s > 0:
                continue
            e = builders.empty_at("vleugel", (0, 0, 0), 0)
            hinge = lo if s > 0 else hi
            e.parent, e.location, e.rotation_euler = root, builders.g2b((hinge, 0, 0)), (0, 0, math.radians(p.get("ajar", {}).get(str(i), 0) * s))
            q = [(lo - hinge, 0.28), (hi - hinge, 0.28 + (0.05 if s > 0 else 0)), (hi - hinge, h + 0.42 - (0.12 if s > 0 else 0)), (lo - hinge, h + 0.42 - (0.12 if s < 0 else 0))]
            kit.prism(e, "klapglas", q, 0.012, glass, ((0, 0, -0.006), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
            kit.soft(e, "scharnier", (0.012 * s, h * 0.7, 0), (0.02, 0.5, 0.035), steel, 0.003, 1)


def kaartautomaat(root, p, w, h, d):
    """A ticket machine: a steel case with a yellow shoulder, its slot, its tray, its card reader, its screen either lit or black."""
    steel, black, yellow = M(STEEL), M({"color": [0.012, 0.012, 0.014], "rough": 0.15, "bevel": 0.0}), M({"color": [0.5, 0.3, 0.012], "rough": 0.35, "noise": 0.3, "grime": 0.9, "silt": 0.8, "bevel": 0.0})
    kit.soft(root, "sokkel", (0, 0.06, 0), (w - 0.06, 0.12, d - 0.06), black, 0.006, 2)
    kit.soft(root, "kast", (0, 0.12 + (h - 0.12) / 2, 0), (w, h - 0.12, d), yellow, 0.03, 5)
    kit.soft(root, "front", (0, 0.2 + (h - 0.44) / 2, d / 2 + 0.004), (w - 0.1, h - 0.44, 0.03), steel, 0.012, 3)
    kit.soft(root, "schermrand", (-0.06, h * 0.7, d / 2 + 0.016), (0.4, 0.31, 0.03), black, 0.01, 3, rot_x=-8)
    face = lambda u, v, q: (-0.06 + u, h * 0.7 + v - q * 0.14, d / 2 + 0.034 + q + v * 0.0 - v * 0.14)
    if p.get("on"):
        light = builders.emissive("automaat_scherm", (0.45, 0.66, 1.0), 2.6)
        kit.mesh("scherm", [face(-0.17, -0.125, 0), face(0.17, -0.125, 0), face(0.17, 0.125, 0), face(-0.17, 0.125, 0)], [(0, 1, 2, 3)], light, root)
        dark = M({"color": [0.004, 0.006, 0.02], "rough": 0.3, "bevel": 0.0})
        for t, v, s in (("BUITEN", 0.05, 0.05), ("DIENST", -0.01, 0.05), ("hoogwater", -0.07, 0.028)):
            street.text(root, t, face(0, v, 0.004), s, dark, "DejaVuSans-Bold.ttf", 0.0004)
    kit.soft(root, "sleuf", (0.24, h * 0.72, d / 2 + 0.022), (0.08, 0.014, 0.012), black, 0.002, 1)
    kit.soft(root, "pinpad", (0.24, h * 0.62, d / 2 + 0.03), (0.11, 0.14, 0.03), black, 0.008, 3)
    keys = street.Acc()
    for i in range(3):
        for j in range(4):
            keys.box((0.2 + i * 0.027, h * 0.62 - 0.055 + j * 0.025, d / 2 + 0.044), (0.221 + i * 0.027, h * 0.62 - 0.037 + j * 0.025, d / 2 + 0.049))
    keys.build("toetsen", steel, root, False)
    kit.soft(root, "bak", (0, h * 0.37, d / 2 + 0.018), (0.42, 0.17, 0.02), black, 0.03, 4)
    kit.soft(root, "klep", (0, h * 0.385, d / 2 + 0.03), (0.38, 0.11, 0.008), combino._glass("poortglas", (0.75, 0.88, 0.86), 0.25), 0.002, 1)
    street.text(root, "KAARTEN  TICKETS", (0, h - 0.1, d / 2 + 0.002), 0.062, black, "DejaVuSans-Bold.ttf", 0.001)
    manor.tube([(-w / 2 + 0.06, h * 0.52, d / 2 + 0.022), (w / 2 - 0.06, h * 0.52, d / 2 + 0.022)], 0.003, black, 6, "naad").parent = root


def metronaam(root, p, w, h, d):
    """Letters cut from steel plate, stood off the wall on pins; one can hang by its last pin ("slipped": which)."""
    mm = M(p.get("material", STEEL))
    body = p["text"]
    step = w / max(1, len(body))
    for i, c in enumerate(body):
        if c == " ":
            continue
        ob = street.text(root, c, (-w / 2 + step * (i + 0.5), 0, d / 2), h, mm, "DejaVuSans-Bold.ttf", 0.012)
        if i == p.get("slipped") and ob is not None:
            ob.rotation_euler[1] += math.radians(24)
            ob.location.z -= h * 0.2


def schoenenrij(root, p, w, h, d):
    """Pairs of shoes, put down side by side as you do at the edge of a pool."""
    r, n = random.Random(p.get("seed", 5)), p.get("pairs", 9)
    for i in range(n):
        x, z, yaw, k = -w / 2 + w * (i + 0.5) / n + r.gauss(0, 0.03), r.gauss(0, 0.04), r.gauss(0, 7), r.choice((0.62, 0.8, 0.9, 1.0, 1.0))
        for s in (-1, 1):
            hero_props.place(root, "herenschoen", at=(x + s * 0.062 * k, 0.0, z + r.gauss(0, 0.012)), yaw=90 + yaw + r.gauss(0, 4), scale=k)


kit.PROPS.update({f.__name__: f for f in (roltrapput, poortjes, kaartautomaat, metronaam, schoenenrij)})
