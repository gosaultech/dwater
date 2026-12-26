# damned_waters/tools/blender/library_props.py
# Purpose: the canal house's library: the wall of books (oak bays on a deep base, a ladder on its rail,
# one shelf let go under the weight), what the water did to the lowest shelves and what came out of them,
# the old wall map, the brass ball chandelier, the green reading lamp, the aviary with its stuffed
# parrots, the parquet the water lifted, and the drowned garden outside the windows.
# Each is a RoomSpec prop like manor_props.py's (its front toward local +z).
#
# ELI5: a book is one bent card (its cover) and one block (its pages); a wall of them is two thousand
# cards dealt from a small deck of colours, stood up, leant over, and here and there dropped.
import math
import random

import bpy
from mathutils import Vector, noise

import builders
import kit
import manor
import manor_props
from manor import ovolo, ogee

OAK = {"manor": "wood", "ph": "dark_wood", "tint": [0.34, 0.235, 0.15], "gloss": 0.55, "scale": 0.9, "bevel": 0.003}
BRASS = {"color": [0.42, 0.28, 0.1], "rough": 0.27, "metal": 1.0, "noise": 0.3, "rust": 0.12, "bevel": 0.0}
CALF = [(0.115, 0.055, 0.026), (0.085, 0.042, 0.022), (0.15, 0.08, 0.036), (0.066, 0.034, 0.02), (0.13, 0.058, 0.03)]
CLOTH = [(0.13, 0.018, 0.014), (0.022, 0.055, 0.032), (0.02, 0.032, 0.066), (0.03, 0.028, 0.026), (0.16, 0.1, 0.03), (0.07, 0.02, 0.028)]
VELLUM = [(0.4, 0.33, 0.2), (0.34, 0.275, 0.165), (0.44, 0.37, 0.24)]


# ── Books on shelves ─────────────────────────────────────────────────────────────
class Shelved:
    """Every book of a wall in two meshes: covers (a colour and a binding per book) and page blocks."""

    def __init__(self):
        self.v, self.f, self.uv, self.tone = [], [], [], []
        self.pv, self.pf = [], []

    def add(self, x, y, z, w, h, d, colour, gilt, lean=0.0, slope=0.0, warp=0.0, r=random):
        """A book w thick, h tall, d deep, its spine out at z, its foot at (x, y); lean and slope in radians.
        gilt: how it's bound (0 plain cloth, 0.5 a label, 1 raised bands and gold)."""
        c, s, a, b = math.cos(lean), math.sin(lean), math.cos(slope), math.sin(slope)
        def put(u, v, k):
            u, v = u * c + v * s, v * c - u * s + (w * s if lean > 0 else 0)
            v += warp * math.sin(v / h * math.pi) * 0.3
            return (x + u * a - v * b, y + u * b + v * a, k)
        n, base = 6, len(self.v)
        sec = [(0.0, z - d), (0.0, z - 0.004)] + [(w * (0.5 - 0.5 * math.cos(math.pi * i / n)), z - 0.004 + min(0.012, w * 0.3) * math.sin(math.pi * i / n) * (1 + warp * 20)) for i in range(1, n)] + [(w, z - 0.004), (w, z - d)]
        rows = (0.0, 0.5, 1.0)
        for t in rows:
            for u, k in sec:
                self.v.append(put(u, h * t, k + warp * math.sin(t * math.pi) * (u / w - 0.5) * 2))
        m = len(sec)
        su = [0.0, 0.02] + [i / n for i in range(1, n)] + [0.98, 1.0]
        for j in range(2):
            for i in range(m - 1):
                self.f.append((base + j * m + i, base + j * m + i + 1, base + (j + 1) * m + i + 1, base + (j + 1) * m + i))
                self.uv.append([(su[i], rows[j]), (su[i + 1], rows[j]), (su[i + 1], rows[j + 1]), (su[i], rows[j + 1])])
                self.tone.append((*colour, gilt))
        q = len(self.pv)                                      # the page block's top, a little below the boards
        self.pv += [put(0.003, h - 0.006, z - d + 0.004), put(w - 0.003, h - 0.006, z - d + 0.004), put(w - 0.003, h - 0.006, z - 0.006), put(0.003, h - 0.006, z - 0.006)]
        self.pf.append((q, q + 1, q + 2, q + 3))

    def build(self, root):
        ob = manor.fab("books", self.v, self.f, {"manor": "spines"}, root, 60)
        me = ob.data
        tone = me.color_attributes.new("tone", "FLOAT_COLOR", "CORNER")
        uv = me.uv_layers[0].data
        for poly, puv, t in zip(me.polygons, self.uv, self.tone):
            for li, c in zip(poly.loop_indices, puv):
                uv[li].uv = c
                tone.data[li].color = t
        manor.fab("pages", self.pv, self.pf, {"color": [0.3, 0.25, 0.16], "rough": 0.95, "noise": 0.4, "noise_scale": 60.0, "bevel": 0.0}, root)


def fill(out, r, x0, x1, y, room, z, deep, wet=0.0, slope=0.0, full=0.96, folio=False):
    """One shelf's run of books from x0 to x1: sets, single volumes, leaners at the gaps, a stack lying flat.
    wet: 0..1, how long it stood under (swollen, warped, the colour gone out of them)."""
    x = x0
    dull = lambda c: tuple(v * (1 - 0.5 * wet) + 0.02 * wet for v in c)
    while x < x1 - 0.02:
        if r.random() > full:
            gap = r.uniform(0.05, 0.22)
            if gap > 0.13 and x + 0.26 < x1 and not slope:    # a few lie flat in it
                yy = y
                for _ in range(r.randint(2, 4)):
                    t, L = r.uniform(0.025, 0.05), r.uniform(0.18, 0.25)
                    if yy + t > y + room:
                        break
                    out.add(x + 0.004 + t * 0 + L, yy, z - r.uniform(0.005, 0.03), t, L, min(deep, 0.2), dull(r.choice(CALF + CLOTH)), r.choice((0.0, 0.5, 1.0)), slope=math.pi / 2)
                    yy += t + 0.001
                x += 0.27
            else:
                x += gap
            continue
        n = r.randint(4, 11) if r.random() < 0.34 else 1
        kind = r.random()
        base, gilt = (r.choice(CALF), 1.0) if kind < 0.6 else (r.choice(CLOTH), r.choice((0.0, 0.5, 0.5))) if kind < 0.88 else (r.choice(VELLUM), 0.2)
        h = min(room - 0.012, r.uniform(0.26, 0.4) if folio else r.uniform(0.17, 0.3))
        w = r.uniform(0.028, 0.075) if folio else r.uniform(0.016, 0.05)
        d = min(deep, h * r.uniform(0.66, 0.78))
        for _ in range(n):
            ww, hh = w * r.uniform(0.92, 1.08) * (1 + 0.32 * wet * r.random()), h * r.uniform(0.985, 1.0) if n > 1 else h
            c = tuple(v * r.uniform(0.86, 1.12) for v in base)
            lean = 0.0
            if n == 1 and r.random() < 0.07:
                lean = r.choice((-1, 1)) * r.uniform(0.08, 0.24)
            foot = ww + abs(math.sin(lean)) * hh * 0.9
            if x + foot > x1:
                return
            out.add(x + (abs(math.sin(lean)) * hh * 0.9 if lean < 0 else 0), y + (x - x0) * math.tan(slope), z - r.uniform(0.0, 0.022) - (0.02 if n == 1 else 0) * r.random(), ww, hh, d, dull(c), gilt, lean, slope,
                    warp=0.006 * wet * r.random(), r=r)
            x += foot + 0.0008


def boekenwand(root, p, w, h, d):
    """Oak shelves the length of a wall: a deep base to the waist, a counter, tall bays between panelled
    pilasters, a frieze with each bay's subject in gilt, a cornice. "fallen": [bay, shelf] has let go at one end.
    "ladder": how far along the wall it stands (m from the middle)."""
    r = manor_props.seeded(p)
    oak = builders.material(OAK)
    n = p.get("bays", max(2, round(w / 1.07)))
    flood = builders.FLOOD
    base_d, up_d, waist, pil = d, d * 0.68, 0.98, 0.1
    back = -d / 2
    at = manor.face_at(0, 0, back)
    bay = w / n
    manor.slab(at, -w / 2, w / 2, 0, h, 0, 0.02, oak, "carcase", root)
    zf, zu = base_d, up_d                                   # the two fronts, out from the wall
    manor.slab(at, -w / 2, w / 2, 0, 0.1, 0.02, zf - 0.02, oak, "plinth", root)
    manor.run(lambda u, v, o: at(u, v, o + zf - 0.024), -w / 2, w / 2, 0, manor.SKIRTING[:-1] + [(0.0, 0.17)], oak, "plinth_moulding", root)
    edge = [(-0.02, 0)] + ogee(0.0, 0.0, 0.03, 0.03) + [(0.034, 0.034), (0.034, 0.05), (-0.02, 0.05)]
    manor.slab(at, -w / 2, w / 2, waist, waist + 0.05, 0.02, zf, oak, "counter", root)
    manor.run(lambda u, v, o: at(u, v, o + zf), -w / 2, w / 2, waist, edge, oak, "counter_edge", root)
    top = h - 0.42
    for k in range(n + 1):
        u = max(-w / 2 + pil / 2, min(w / 2 - pil / 2, -w / 2 + k * bay))
        manor.slab(at, u - pil / 2, u + pil / 2, 0.1, waist, 0.02, zf, oak, "stile", root)
        manor.slab(at, u - pil / 2, u + pil / 2, waist + 0.05, top, 0.02, zu, oak, "pilaster", root)
        for f0, v0, v1 in ((zf, 0.22, waist - 0.06), (zu, waist + 0.2, top - 0.16)):
            manor.rings(lambda a, b, o, f0=f0: at(a, b, o + f0), u - pil / 2 + 0.014, u + pil / 2 - 0.014, v0, v1, [(0, 0), (0.004, 0.008), (0.01, 0.01), (0.016, 0.003), (0.024, 0.006), (0.03, 0.012)], oak, "reed", root)
        manor.slab(at, u - pil / 2 - 0.012, u + pil / 2 + 0.012, top - 0.11, top, zu - 0.01, zu + 0.022, oak, "capital", root)
        manor.slab(at, u - pil / 2 - 0.01, u + pil / 2 + 0.01, waist + 0.05, waist + 0.17, zu - 0.01, zu + 0.018, oak, "foot", root)
    names = p.get("subjects", ["GODGELEERTHEYT", "HISTORIE", "ZEEVAERT", "WATERSTAET", "REYSEN", "NATUER"])
    manor.slab(at, -w / 2, w / 2, top, h - 0.13, 0.02, zu + 0.012, oak, "frieze", root)
    manor.run(lambda u, v, o: at(u, v, o + zu + 0.012), -w / 2, w / 2, h - 0.0, [(x_ * 1.7, y_ * 1.5) for x_, y_ in manor.CORNICE], oak, "cornice", root)
    manor.run(lambda u, v, o: at(u, v, o + zu + 0.012), -w / 2, w / 2, top + 0.01, manor.FILLET, oak, "astragal", root)
    import street
    gold = builders.material({"color": [0.62, 0.42, 0.15], "rough": 0.35, "metal": 1.0, "noise": 0.4, "rust": 0.0, "bevel": 0.0})
    for k in range(n):
        x, y, z = at(-w / 2 + (k + 0.5) * bay, top + 0.115, zu + 0.016)
        lettered(root, names[k % len(names)], (x, y, z), 0.1, gold)

    books = Shelved()
    fallen = p.get("fallen")
    for k in range(n):
        x0, x1 = -w / 2 + k * bay + pil / 2, -w / 2 + (k + 1) * bay - pil / 2
        for j, y in enumerate((0.1, 0.545)):               # the base: two open shelves that went under
            manor.slab(at, x0, x1, y, y + 0.028, 0.02, zf - 0.03, oak, "shelf", root)
            wet = 1.0 if y + 0.1 < flood else 0.0
            spilt = wet and r.random() < p.get("spilt", 0.5)
            a, b = (x0 + 0.01, x1 - 0.01) if not spilt else (x0 + 0.01, x0 + r.uniform(0.25, 0.6) * bay)
            fill(books, r, a, b, y + 0.029, (0.545 if j == 0 else waist) - y - 0.05, back + zf - 0.05, base_d - 0.12, wet, folio=True, full=0.93)
        y, j, pitch = waist + 0.05, 0, 0.41
        while y + 0.2 < top:
            nxt = min(top, y + pitch)
            if top - nxt < 0.17:
                nxt = top
            slope = 0.0
            if fallen and [k, j] == list(fallen):
                slope = -0.2
                drop = math.tan(-slope) * (x1 - x0)
                def board(u, v, o, x0=x0, y=y, slope=slope):
                    return at(x0 + (u - x0) * math.cos(slope) - v * math.sin(slope), y + (u - x0) * math.sin(slope) + v * math.cos(slope), o)
                manor.slab(board, x0, x1 + 0.01, -0.024, 0, 0.022, zu - 0.02, oak, "fallen_shelf", root)
                fill(books, r, x0 + 0.42, x1 - 0.03, y - 0.42 * math.tan(-slope), nxt - y - 0.02, back + zu - 0.03, up_d - 0.08, 0.0, slope, 1.0)
            else:
                manor.slab(at, x0, x1, y - 0.026 if j else y - 0.002, y, 0.02, zu - 0.012, oak, "shelf", root)
                under = fallen and [k, j + 1] == list(fallen)
                fill(books, r, x0 + 0.006, x1 - 0.006 if not under else x0 + (x1 - x0) * 0.5, y + 0.001, nxt - y - 0.035, back + zu - 0.022, up_d - 0.07, folio=j < 1, full=0.965 if y < 3.4 else 0.99)
            y, j, pitch = nxt, j + 1, max(0.27, pitch - 0.024)
    books.build(root)

    if "ladder" in p:   # its rail along the pilasters, and the ladder hooked on it
        brass, u, hook = builders.material(BRASS), p["ladder"], p.get("rail", 2.82)
        zr = back + zu + 0.06
        rail = builders.cyl(root, "rail", (0, hook, zr), 0.014, w - 0.06, brass, horizontal=True)
        rail.rotation_euler = (0, math.radians(90), 0)
        for k in range(n + 1):
            uu = max(-w / 2 + pil / 2, min(w / 2 - pil / 2, -w / 2 + k * bay))
            kit.soft(root, "bracket", (uu, hook, zr - 0.025), (0.03, 0.05, 0.05), brass, 0.008)
        foot, lean = 0.62, p.get("lean", 0.05)
        for s in (-1, 1):
            a, b = Vector((u + s * 0.225 + lean, 0.03, back + zf + foot)), Vector((u + s * 0.2, hook + 0.34, zr - 0.02))
            dirn = (b - a).normalized()
            q = [a + dirn * t + Vector((0, 0, 0)) for t in (0, (b - a).length)]
            side = Vector((1, 0, 0))
            up = dirn.cross(side)
            vs = [tuple(c + side * (0.014 * i) + up * (0.038 * k)) for c in q for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            manor.fab("ladder_side", vs, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)], OAK, root, 20)
        L = Vector((lean * -1, hook + 0.31, zr - 0.02 - (back + zf + foot)))
        for i in range(1, 11):
            t = i / 11
            c = Vector((u + lean, 0.03, back + zf + foot)) + L * t
            if i in p.get("missing", (4,)):
                continue
            kit.soft(root, "tread", tuple(c), (0.42, 0.024, 0.09), oak, 0.006)
        for s in (-1, 1):
            manor_props.torus(root, 0.02, 0.006, brass, 16, 6).location = (u + s * 0.2, -zr, hook)


def lettered(root, body, at, size, m):
    """Cut letters, gilt, standing a hair proud of the wood."""
    font = str(builders.REPO / "engine" / "assets" / "fonts" / "IMFellEnglish-Regular.ttf") if hasattr(builders, "REPO") else None
    cu = bpy.data.curves.new("letters", "FONT")
    from pathlib import Path
    cu.font = bpy.data.fonts.load(font or str(Path(__file__).resolve().parents[2] / "engine" / "assets" / "fonts" / "IMFellEnglish-Regular.ttf"), check_existing=True)
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = body, size, 0.0015, "CENTER", "CENTER"
    cu.resolution_u = 3
    ob = bpy.data.objects.new("letters", cu)
    ob.data.materials.append(m)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    ob.location, ob.rotation_euler = (at[0], -at[2], at[1]), (math.radians(90), 0, 0)
    return ob


# ── Books on the floor ───────────────────────────────────────────────────────────
def open_book(root, at, yaw, w, d, thick, r, down=False):
    """A book lying open: two humped blocks of pages on their boards, or face down like a tent."""
    e = bpy.data.objects.new("open_book", None)
    bpy.context.scene.collection.objects.link(e)
    e.parent, e.location, e.rotation_euler = root, (at[0], -at[2], at[1]), (r.gauss(0, 0.04), r.gauss(0, 0.04), math.radians(yaw))
    cover = {"color": list(r.choice(CALF + CLOTH)), "rough": 0.6, "noise": 0.4, "noise_scale": 24.0, "bevel": 0.0}
    n, m = 9, 5
    for s in (-1, 1):
        lift = r.uniform(0.0, 0.02)
        def y(t, v):
            if down:
                return thick * 2.4 * (1 - t) ** 0.8 + 0.004
            return 0.004 + thick * (0.35 + 0.65 * math.sin(min(1, t * 1.9) * math.pi / 2)) * (1 - 0.5 * max(0, t - 0.75)) + lift * t * t + 0.003 * noise.noise((t * 4, v * 3, at[0] * 9))
        vs = [(s * w * i / n, y(i / n, j / m), d * (j / m - 0.5)) for i in range(n + 1) for j in range(m + 1)]
        fs = [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)]
        ob = manor.fab("leaf", vs, fs, cover if down else {"manor": "letter", "bevel": 0.0, "grime": 0.5}, e, 180)
        uv = ob.data.uv_layers[0].data
        for poly in ob.data.polygons:
            for li in poly.loop_indices:
                vi = ob.data.loops[li].vertex_index
                uv[li].uv = (vi % (m + 1) / m, vi // (m + 1) / n)
        if down:
            sol = ob.modifiers.new("thick", "SOLIDIFY")
            sol.thickness = 0.006
        else:
            edge = [(s * w * i / n, v, d * k) for k in (-0.5, 0.5) for i in range(n + 1) for v in (0.003, y(i / n, k + 0.5))]
            q = 2 * (n + 1)
            manor.fab("fore", edge, [(b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2) for b in (0, q) for i in range(n)], {"color": [0.26, 0.21, 0.135], "rough": 0.95, "noise": 0.4, "bevel": 0.0}, e)
            kit.soft(e, "board", (s * w * 0.51, 0.002, 0), (w * 1.02, 0.004, d + 0.01), builders.material(cover), 0.001, 1)


def book_heap(root, p, w, h, d):
    """What came off the shelves: "count" books over w by d, piled to h in the middle, open, shut and on their
    faces, swollen with water, sheets among them."""
    r = manor_props.seeded(p)
    n = p.get("count", 40)
    hill = lambda x, z: h * math.exp(-((x / (w * 0.27)) ** 2 + (z / (d * 0.3)) ** 2))
    for i in range(n):
        x, z = max(-w / 2, min(w / 2, r.gauss(0, w / 4.4))), max(-d / 2, min(d / 2, r.gauss(0, d / 4.2)))
        y = hill(x, z) * r.uniform(0.35, 1.0) + 0.002
        k, yaw = r.random(), r.uniform(0, 360)
        g = p.get("grow", 1.12)
        if k < 0.24:
            open_book(root, (x, y, z), yaw, r.uniform(0.13, 0.18) * g, r.uniform(0.2, 0.27) * g, r.uniform(0.014, 0.034), r, down=k < 0.08)
            continue
        c = r.choice(CALF * 3 + CLOTH * 2 + VELLUM)
        e = manor_props.book(root, (x, y, z), yaw, r.uniform(0.14, 0.21) * g, r.uniform(0.024, 0.062), r.uniform(0.2, 0.29) * g, [v * 0.7 for v in c], r)
        s = 0.25 * min(1.0, y / 0.08)
        e.rotation_euler = (r.gauss(0, s) + 0.01, r.gauss(0, s), math.radians(yaw))
    if p.get("sheets", 14):
        manor_props.papers(root, {"type": "papers", "pos": p["pos"], "seed": p.get("seed", 0), "count": p.get("sheets", 14)}, w * 1.3, 0.02, d * 1.5)


# ── The wall map ─────────────────────────────────────────────────────────────────
def wandkaart(root, p, w, h, d):
    """A map on linen between two black rollers, hung from a cord, slack and bellied with damp."""
    ebony = builders.material(manor_props.EBONY)
    for y in (0.0, h):
        o = builders.cyl(root, "roller", (0, y, 0.022), 0.019, w + 0.12, ebony, horizontal=True)
        o.rotation_euler = (0, math.radians(90), 0)
        for s in (-1, 1):
            kit.lathe(root, "knob", [(0.019, 0), (0.028, 0.008), (0.03, 0.022), (0.018, 0.034), (0.024, 0.046), (0.012, 0.062), (0.001, 0.066)], ebony, (0, 0, 0), 20)
            k = bpy.context.scene.collection.objects[-1]
            k.rotation_euler, k.location = (0, s * math.radians(90), 0), (s * (w / 2 + 0.06), -0.022, y)
    n, m = 40, 30
    vs = [((i / n - 0.5) * w, h * j / m, 0.02 + 0.03 * math.sin(math.pi * j / m) ** 2 * (0.5 + noise.noise((i * 0.12, j * 0.1, 2))) + 0.008 * noise.noise((i * 0.35, j * 0.12, 5)) * math.sin(math.pi * j / m)) for j in range(m + 1) for i in range(n + 1)]
    ob = manor.fab("chart", vs, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)],
                   {"manor": "picture", "image": "wandkaart", "bevel": 0.0, "grime": 0.0, "value": p.get("value", 0.85)}, root, 180)
    uv = ob.data.uv_layers[0].data
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            vi = ob.data.loops[li].vertex_index
            uv[li].uv = (vi % (n + 1) / n, vi // (n + 1) / m)
    cord = builders.material({"color": [0.14, 0.03, 0.025], "rough": 0.9, "noise": 0.3, "bevel": 0.0})
    for s in (-1, 1):
        manor.tube([(s * w * 0.42, h, 0.03), (0.0, h + w * 0.13, 0.012)], 0.004, cord, 6, "cord").parent = root
    kit.lathe(root, "nail", [(0.001, 0.02), (0.014, 0.014), (0.016, 0.0)], builders.material(BRASS), (0, h + w * 0.13, 0.01), 14)


# ── Lamps ────────────────────────────────────────────────────────────────────────
def kroonluchter(root, p, w, h, d):
    """The brass ball chandelier of every Dutch interior since 1650: a great polished ball, a turned stem,
    two tiers of S-shaped arms, their candles burnt down. w across the arms; h ball to ring. "lit": n flames."""
    brass = builders.material(dict(BRASS, rough=0.2))
    R = w * 0.135
    prof = [(0.001, 0.0), (0.012, 0.004), (0.02, 0.02), (0.012, 0.04), (0.02, 0.05)]
    y0 = 0.05
    prof += [(max(0.02, R * math.sin(math.pi * i / 16)), y0 + R - R * math.cos(math.pi * i / 16)) for i in range(1, 16)]
    y = y0 + 2 * R
    for a, b in ((0.03, 0.0), (0.045, 0.012), (0.024, 0.03), (0.018, 0.06), (0.05, 0.085), (0.056, 0.1), (0.022, 0.125), (0.034, 0.18), (0.05, 0.22), (0.03, 0.26), (0.016, 0.3), (0.045, 0.325), (0.02, 0.35), (0.012, h - y)):
        prof.append((a, y + min(b, h - y)))
    kit.lathe(root, "stem", prof, brass, (0, 0, 0), 48)
    manor_props.torus(root, 0.035, 0.007, brass, 24, 8).location = (0, 0, h + 0.03)
    wax = builders.material({"color": [0.62, 0.56, 0.42], "rough": 0.5, "noise": 0.2, "bevel": 0.0})
    r = manor_props.seeded(p)
    for tier, (count, reach, yy, sag) in enumerate(((8, w / 2, y + 0.1, 0.17), (8, w * 0.33, y + 0.32, 0.1))):
        for k in range(count):
            a = 2 * math.pi * (k + 0.5 * tier) / count
            c, s = math.cos(a), math.sin(a)
            pts = []
            for i in range(19):
                t = i / 18
                rr = 0.03 + (reach - 0.03) * t
                pts.append((rr * c, yy - sag * math.sin(t * math.pi * 1.32) + 0.05 * t, rr * s))
            manor.tube(pts, 0.0085, brass, 8, "arm").parent = root
            ex, ey, ez = pts[-1]
            kit.lathe(root, "pan", [(0.004, -0.012), (0.012, 0.0), (0.048, 0.006), (0.052, 0.014), (0.02, 0.012), (0.016, 0.02), (0.02, 0.05), (0.018, 0.055), (0.0, 0.05)], brass, (ex, ey, ez), 20)
            L = r.uniform(0.02, 0.1)
            kit.lathe(root, "stump", [(0.0115, 0.0), (0.012, L * 0.9), (0.008, L), (0.0, L * 0.94)], wax, (ex, ey + 0.05, ez), 12)
    if p.get("chain"):
        iron = builders.material({"color": [0.05, 0.045, 0.04], "rough": 0.5, "metal": 0.9, "noise": 0.3})
        L = p["chain"]
        for i in range(int(L / 0.055)):
            q = manor_props.torus(root, 0.021, 0.0045, iron, 12, 6)
            q.scale, q.rotation_euler, q.location = (0.62, 1.0, 1.0), (0, math.radians(90), math.radians(90 * (i % 2))), (0, 0, h + 0.06 + 0.055 * i)


def notary_lamp(root, p, w, h, d):
    """A brass desk lamp under a long green glass shade, lit: the room's one warm pool, and its green eye."""
    brass = builders.material(BRASS)
    kit.lathe(root, "foot", [(0.0, 0.0), (0.085, 0.0), (0.088, 0.01), (0.07, 0.02), (0.03, 0.028), (0.014, 0.05), (0.011, h * 0.5), (0.018, h * 0.52), (0.011, h * 0.55), (0.011, h * 0.8), (0.0, h * 0.8)], brass, (0, 0, -0.03), 36)
    for s in (-1, 1):
        manor.tube([(0, h * 0.78, -0.03), (s * w * 0.3, h * 0.8, -0.03), (s * w * 0.47, h * 0.86, 0.0)], 0.006, brass, 8, "yoke").parent = root
    n, m = 26, 14
    vs = []
    for i in range(n + 1):
        t = i / n * 2 - 1
        e = (1 - abs(t) ** 7) ** 0.4
        for j in range(m + 1):
            a = math.pi * (0.06 + 0.8 * j / m)
            vs.append((t * w / 2, h * 0.8 + 0.075 * e * math.sin(a) * 1.25, 0.02 - 0.082 * (0.35 + 0.65 * e) * math.cos(a)))
    ob = manor.fab("glass", vs, [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)], {"manor": "greenglass", "strength": p.get("strength", 2.4)}, root, 180)
    ob.visible_shadow = False
    tube = kit.soft(root, "tube", (0, h * 0.85, 0.01), (w * 0.6, 0.022, 0.022), builders.emissive("notary", (1.0, 0.66, 0.34), p.get("bulb", 26.0)), 0.01)
    tube.visible_shadow = False


# ── The aviary ───────────────────────────────────────────────────────────────────
PARROTS = {   # body, breast, wing, tail
    "ara": [(0.4, 0.014, 0.01), (0.42, 0.02, 0.012), (0.02, 0.07, 0.3), (0.3, 0.02, 0.03)],
    "blue": [(0.014, 0.08, 0.3), (0.5, 0.27, 0.02), (0.01, 0.06, 0.26), (0.012, 0.07, 0.3)],
    "amazon": [(0.03, 0.17, 0.03), (0.06, 0.22, 0.04), (0.02, 0.11, 0.025), (0.03, 0.14, 0.04)],
    "grey": [(0.13, 0.135, 0.14), (0.2, 0.2, 0.2), (0.075, 0.08, 0.085), (0.32, 0.012, 0.01)],
    "cockatoo": [(0.55, 0.53, 0.47), (0.6, 0.58, 0.52), (0.5, 0.48, 0.43), (0.5, 0.46, 0.38)],
}


def loft(name, path, m, root, seg=16):
    """Ellipses strung along a line: path of (z, y, half-width, half-height), the ring square to the line."""
    vs, k = [], len(path)
    for i, (z, y, a, b) in enumerate(path):
        p0, p1 = path[max(0, i - 1)], path[min(k - 1, i + 1)]
        dz, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dz, dy) or 1.0
        nz, ny = -dy / L, dz / L
        for j in range(seg):
            t = 2 * math.pi * j / seg
            vs.append((a * math.cos(t), y + ny * b * math.sin(t), z + nz * b * math.sin(t)))
    fs = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(k - 1) for j in range(seg)] + [tuple(range(seg)), tuple(range(k * seg - 1, (k - 1) * seg - 1, -1))]
    return manor.fab(name, vs, fs, m, root, 180)


def parrot(root, at, yaw, scale, kind, r):
    """One of them, stuffed: its head turned to the door, a bead of glass for an eye."""
    e = bpy.data.objects.new("parrot", None)
    bpy.context.scene.collection.objects.link(e)
    e.parent, e.location, e.scale = root, (at[0], -at[2], at[1]), (scale,) * 3
    e.rotation_euler = (r.gauss(0, 0.05), r.gauss(0, 0.05), math.radians(yaw))
    body, breast, wing, tail = PARROTS[kind]
    plume = lambda c, s=70.0: {"color": list(c), "rough": 0.62, "noise": 0.5, "noise_scale": s, "bevel": 0.0, "grime": 0.6}
    long = 0.36 if kind in ("ara", "blue") else 0.15
    loft("bird", [(-0.075, -0.02, 0.018, 0.012), (-0.06, 0.02, 0.036, 0.03), (-0.035, 0.07, 0.05, 0.047), (-0.01, 0.12, 0.053, 0.05), (0.008, 0.165, 0.044, 0.042), (0.015, 0.195, 0.036, 0.036)], plume(body), e)
    loft("breast", [(-0.02, 0.04, 0.034, 0.03), (0.012, 0.09, 0.043, 0.036), (0.022, 0.135, 0.04, 0.032), (0.022, 0.17, 0.028, 0.022)], plume(breast), e)
    loft("tail", [(-0.06, 0.03, 0.022, 0.016), (-0.09, -0.04, 0.026, 0.009), (-0.1 - long * 0.25, -0.04 - long * 0.6, 0.019, 0.006), (-0.1 - long * 0.36, -0.04 - long, 0.004, 0.003)], plume(tail), e)
    for s in (-1, 1):
        ob = loft("wing", [(0.006, 0.165, 0.008, 0.02), (-0.005, 0.13, 0.014, 0.043), (-0.035, 0.07, 0.013, 0.04), (-0.075, 0.0, 0.009, 0.024), (-0.12, -0.075, 0.003, 0.006)], plume(wing, 110.0), e)
        ob.location, ob.rotation_euler = (s * 0.048, 0, 0), (0, 0, s * math.radians(-7))
    head = bpy.data.objects.new("head", None)
    bpy.context.scene.collection.objects.link(head)
    head.parent, head.location, head.rotation_euler = e, (0, -0.016, 0.2), (math.radians(r.gauss(0, 7)), math.radians(r.gauss(0, 9)), 0)
    loft("skull", [(-0.034, 0.006, 0.012, 0.014), (-0.024, 0.018, 0.03, 0.03), (-0.002, 0.024, 0.035, 0.036), (0.02, 0.022, 0.03, 0.031), (0.036, 0.016, 0.019, 0.021)], plume(body), head)
    horn = builders.material({"color": [0.03, 0.028, 0.026] if kind != "ara" else [0.4, 0.33, 0.22], "rough": 0.3, "noise": 0.2, "bevel": 0.0})
    loft("beak", [(0.026, 0.024, 0.017, 0.018), (0.046, 0.022, 0.014, 0.015), (0.06, 0.01, 0.009, 0.01), (0.063, -0.008, 0.005, 0.006), (0.058, -0.022, 0.001, 0.001)], horn, head, 12)
    loft("jaw", [(0.026, 0.004, 0.012, 0.008), (0.043, 0.0, 0.009, 0.007), (0.051, 0.002, 0.004, 0.003)], horn, head, 10)
    white = builders.material({"color": [0.52, 0.5, 0.46], "rough": 0.7, "noise": 0.2, "bevel": 0.0})
    bead = builders.material({"color": [0.012, 0.01, 0.009], "rough": 0.05, "noise": 0.0, "bevel": 0.0})
    for s in (-1, 1):
        if kind != "amazon":
            q = kit.lathe(head, "cheek", [(0.0, 0.0), (0.016, 0.0), (0.012, 0.004), (0.0, 0.005)], white, (0, 0, 0), 14) or bpy.context.scene.collection.objects[-1]
            q.rotation_euler, q.location = (0, s * math.radians(90), 0), (s * 0.0295, -0.017, 0.022)
        q = kit.lathe(head, "eye", [(0.0, 0.0), (0.0062, 0.001), (0.0045, 0.0045), (0.0, 0.006)], bead, (0, 0, 0), 12) or bpy.context.scene.collection.objects[-1]
        q.rotation_euler, q.location = (0, s * math.radians(90), 0), (s * 0.033, -0.016, 0.027)
    if kind == "cockatoo":
        for k in range(5):
            loft("crest", [(-0.0 - k * 0.004, 0.05, 0.004, 0.008), (-0.03 - k * 0.008, 0.075 + 0.006 * k, 0.004, 0.008), (-0.07 - k * 0.006, 0.08 + 0.012 * k, 0.001, 0.002)], plume((0.55, 0.42, 0.12)), head, 8)


def aviary(root, p, w, h, d):
    """A brass aviary on an iron stand, taller than a man, its birds stuffed and wired to their perches, every
    head to the door. "face": which way that is, in the prop's own frame (degrees)."""
    r = manor_props.seeded(p)
    brass, iron = builders.material(dict(BRASS, rough=0.36)), builders.material({"color": [0.02, 0.022, 0.02], "rough": 0.5, "metal": 0.7, "noise": 0.4, "rust": 0.6})
    R, y0, y1 = w / 2, p.get("stand", 0.72), h * 0.78
    for k in range(4):   # cabriole legs, a ring to hold them
        a = math.pi / 4 + k * math.pi / 2
        pts = [((R * q) * math.cos(a), y, (R * q) * math.sin(a)) for q, y in ((0.98, 0.012), (0.9, 0.03), (0.72, 0.16), (0.7, 0.34), (0.86, 0.56), (0.96, y0))]
        manor.tube(pts, 0.013, iron, 8, "leg").parent = root
    manor_props.torus(root, R * 0.72, 0.009, iron, 40, 8).location = (0, 0, 0.24)
    kit.lathe(root, "tray", [(0.0, y0), (R + 0.02, y0), (R + 0.03, y0 + 0.02), (R + 0.02, y0 + 0.09), (R - 0.005, y0 + 0.1), (R - 0.01, y0 + 0.03), (0.0, y0 + 0.03)], brass, (0, 0, 0), 56)
    bars = 40
    for k in range(bars):
        a = 2 * math.pi * k / bars
        pts = [(R * math.cos(a), y, R * math.sin(a)) for y in (y0 + 0.08, (y0 + y1) / 2, y1)]
        for i in range(1, 9):   # over into the dome
            t = i / 8 * math.pi / 2
            q = R * math.cos(t) ** 0.8 * (1 + 0.1 * math.sin(2 * t))
            pts.append((max(0.02, q) * math.cos(a), y1 + (h - y1) * 0.86 * math.sin(t), max(0.02, q) * math.sin(a)))
        manor.tube(pts, 0.0028, brass, 6, "bar").parent = root
    for y in (y0 + (y1 - y0) * 0.36, y0 + (y1 - y0) * 0.7, y1):
        manor_props.torus(root, R + 0.002, 0.006, brass, 56, 8).location = (0, 0, y)
    top = y1 + (h - y1) * 0.86
    kit.lathe(root, "finial", [(0.0, -0.02), (0.04, -0.01), (0.045, 0.01), (0.015, 0.025), (0.03, 0.05), (0.034, 0.07), (0.02, 0.095), (0.006, 0.12), (0.0, 0.15)], brass, (0, top, 0), 24)
    wood = builders.material(OAK)
    kinds = ["ara", "cockatoo", "grey", "blue", "amazon", "ara", "grey", "cockatoo"]
    face = p.get("face", 90)
    for i in range(p.get("birds", 7)):
        lvl = i / max(1, p.get("birds", 7) - 1)
        y, a = y0 + 0.24 + (y1 - y0 - 0.16) * lvl, i * 2.399 + 0.6
        off = R * (0.12 + 0.42 * r.random())
        x, z = off * math.cos(a), off * math.sin(a)
        L = math.sqrt(max(0.01, R * R - z * z)) * 2
        th = math.radians(face)
        bar = builders.cyl(root, "perch", (x * 0.2, y - 0.02, z), 0.008, L * 0.96, wood, horizontal=True)
        bar.rotation_euler = (math.radians(90), 0, th)
        parrot(root, (x, y, z), face + r.gauss(0, 12), r.uniform(0.92, 1.12), kinds[i % len(kinds)], r)


# ── The garden the water took ────────────────────────────────────────────────────
def garden(spec, rng, ext, side):
    """Behind the house: the garden under black water to the box hedges, bare trees standing in it, the
    wall, and close over that the backs of the next canal's houses, hardly a lamp lit."""
    import street
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    sgn = -1.0 if side == "north" else 1.0
    zw = (z0 if side == "north" else z1) + sgn * builders.WALL_T
    deep, level = ext.get("depth", 12.0), ext.get("water", -0.25)
    street.TIDE, street.FAR, street.RUIN = 0.0, False, 0.0
    brick = builders.material({"ph": "red_brick_03", "tint": [0.42, 0.36, 0.34]})
    mud = builders.material({"color": [0.02, 0.022, 0.016], "rough": 0.95, "noise": 0.5, "noise_scale": 3.0})
    lo, hi = min(zw, zw + sgn * (deep + 9)), max(zw, zw + sgn * (deep + 9))
    builders.box_aabb("bed", (x0 - 20, level - 0.6, lo), (x1 + 20, level - 0.3, hi), mud)
    builders.box_aabb("flood", (x0 - 20, level - 0.02, lo), (x1 + 20, level, hi), builders.material("canal_water"))
    a, b = sorted((zw + sgn * deep, zw + sgn * (deep + 0.24)))
    builders.box_aabb("garden_wall", (x0 - 20, level - 0.4, a), (x1 + 20, level + 2.6, b), brick)
    builders.box_aabb("coping", (x0 - 20, level + 2.6, a - 0.05), (x1 + 20, level + 2.7, b + 0.05), builders.material("ph:marble_01"))
    for tx, tz, seed, tall in ext.get("elms", [[x0 + 0.4, 5.6, 3, 9.0], [x1 + 1.2, 7.4, 5, 10.5]]):
        kit.build_prop({"type": "elm", "pos": [tx, level - 0.3, zw + sgn * tz], "size": [0.4, tall, 0.4], "seed": seed, "depth": 7}, tall)
    street.facade_row(x0 - 26, x1 + 26, zw + sgn * (deep + 7.0), "south" if sgn < 0 else "north", rng, {"lit": ext.get("lit", 0.12)}, y=level)


PROPS = {f.__name__: f for f in (boekenwand, book_heap, wandkaart, kroonluchter, notary_lamp, aviary)}
kit.PROPS.update(PROPS)
