# damned_waters/tools/blender/zakelijk.py
# Purpose: the shell of a plain public room ("style": "zakelijk" in a RoomSpec): glazed tiles to shoulder height with a coloured course in
# them, plaster over that, a terrazzo or tiled floor under a film of water, a ceiling of concrete beams with its pipes and dead tubes.
# A police post, a station hall, a bathroom. Reads the room's "manor" block, like manor.py does:
#   {"dado": 1.5, "tile": material, "course": material, "wall": material, "trim": material, "crown": m or none, "water": m,
#    "floor": {"slab": 0.3, "materials": [a, b]}, "ceiling": {"beams": 3, "along": "x", "drop": 0.3, "material", "pipes": [[z, radius], ..]}}
# Materials: {"manor": "tegel", "size": [w, h], "color", "joint", "bond": 0.0}   {"manor": "terrazzo", "color", "chips": [c, c]}
#
# ELI5: a school corridor. Tiles as high as children's hands, paint as high as a ladder, and pipes nobody bothered to hide.
import builders
import kit
import manor
import manor_mats


def tegel(n, out, k):
    """Glazed wall tiles in straight rows (or in bond), each fired and set a hair differently, some chipped to the clay."""
    w, h = k.get("size", [0.15, 0.15])
    t = n.node("ShaderNodeTexBrick", offset=k.get("bond", 0.0))
    n.nt.links.new(n.uv(), t.inputs["Vector"])
    for a, v in (("Brick Width", w), ("Row Height", h), ("Mortar Size", k.get("gap", 0.0022)), ("Mortar Smooth", 0.25), ("Scale", 1.0), ("Bias", 0.0)):
        t.inputs[a].default_value = v
    t.inputs["Color1"].default_value, t.inputs["Color2"].default_value, t.inputs["Mortar"].default_value = (0, 0, 0, 1), (1, 1, 1, 1), (0.5, 0.5, 0.5, 1)
    joint, one = t.outputs["Fac"], n.grey(t.outputs["Color"])
    c = k.get("color", [0.5, 0.48, 0.4])
    col = n.mix([v * 0.8 for v in c], [min(1.0, v * 1.12) for v in c], n.add(n.mul(one, 0.8), n.mul(n.noise(0.9, 4.0), 0.2)))
    craze = n.mul(n.ss(n.noise(38.0, 8.0, rough=0.7), 0.6, 0.66), n.ss(n.noise(2.2, 3.0), 0.45, 0.6))
    col = n.mix(col, [v * 0.55 for v in c], n.mul(craze, 0.5))
    chip = n.ss(n.add(n.noise(7.0, 8.0, rough=0.68), n.mul(joint, 0.1)), 0.69, 0.71)
    col = n.mix(n.mix(col, k.get("joint", (0.09, 0.08, 0.065)), joint), (0.3, 0.2, 0.13), chip)
    runs = n.ss(n.noise(11.0, 5.0, stretch=(1, 1, 0.05)), 0.54, 0.7)
    col = n.mix(col, (0.5, 0.42, 0.3), n.mul(runs, 0.45), "MULTIPLY")
    f = manor_mats._flood()
    rough = n.add(k.get("rough", 0.1), n.mul(n.math("MAXIMUM", joint, chip), 0.6))
    if f > 0:                                                # (under the line it dried to a brown skin, wiped here and there by what floated past)
        under = n.mul(n.flooded(f, 0.05, 0.03), n.ss(n.noise(3.1, 7.0, stretch=(1, 1, 0.6)), 0.24, 0.6))
        rim = n.mul(n.flooded(f + 0.012, 0.05, 0.008), n.sub(1.0, n.flooded(f - 0.03, 0.05, 0.02)))
        col = n.mix(n.mix(col, (0.36, 0.29, 0.19), n.mul(under, 0.85), "MULTIPLY"), (0.05, 0.036, 0.022), n.mul(rim, 0.55))
        rough = n.add(rough, n.mul(under, 0.25))
    tilt = n.add(n.mul(n.noise(12.0, 3.0), 0.25), n.mul(one, 0.35))
    b = n.shader(out, col, rough, n.bump(n.sub(n.sub(tilt, joint), n.mul(chip, 0.5)), 0.6, 0.004))
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 0.4, 0.06
    return b


def terrazzo(n, out, k):
    """Chips of marble in cement, ground flat and polished by feet."""
    c, chips = k.get("color", [0.1, 0.1, 0.095]), k.get("chips", [[0.42, 0.4, 0.35], [0.03, 0.03, 0.03]])
    v = n.node("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = k.get("scale", 95.0)
    n.nt.links.new(n.P, v.inputs["Vector"])
    pick, near = n.grey(v.outputs["Color"]), v.outputs["Distance"]
    stone = n.ss(n.sub(n.mul(pick, 0.75), near), 0.02, 0.08)
    col = n.mix(n.mix([q * 0.8 for q in c], [q * 1.2 for q in c], n.noise(2.0, 6.0)), n.mix(chips[0], chips[1], n.math("GREATER_THAN", pick, 0.62)), stone)
    crack = n.ss(n.math("ABSOLUTE", n.sub(n.noise(0.8, 6.0), 0.5)), 0.0035, 0.0)
    col = n.mix(col, (0.012, 0.01, 0.008), n.mul(crack, 0.8))
    return n.shader(out, col, n.add(k.get("rough", 0.16), n.mul(n.noise(6.0, 6.0), 0.2)), n.bump(n.mul(crack, -1.0), 0.4, 0.004))


for q in (tegel, terrazzo):
    manor_mats.RECIPES[q.__name__] = q
    manor_mats.WEAR[q.__name__] = {"bevel": 0.0, "grime": 0.5, "silt": 0.35}

PLASTER = {"manor": "lime", "color": [0.46, 0.45, 0.4]}


def shell(spec):
    cfg, h, t, shared = spec.get("manor", {}), spec["height"], builders.WALL_T, spec.get("_shared", set())
    tile, course = cfg.get("tile", {"manor": "tegel"}), cfg.get("course")
    wall_m, trim = cfg.get("wall", PLASTER), builders.material(cfg.get("trim", {"manor": "paint", "color": [0.05, 0.07, 0.1]}))
    dado, crown = cfg.get("dado", 1.5), cfg.get("crown")
    for side, wall in builders.wall_segments(spec).items():
        at, length = manor.wall_at(spec, side)
        tw = t / 2 if side in shared else t
        if (spec.get("walls") or {}).get(side, {}).get("facade"):          # (the street's front stands there; the wall over it is ours)
            manor.slab(at, 0, length, cfg.get("front_top", 2.86), h, -0.12, 0, builders.material(wall_m), "boven_" + side)
            continue
        cursor, holes = -t + 0.004, []
        for op in sorted(wall["openings"], key=lambda o: o["center"]):
            a, b, lo, hi = builders._opening_span(op)
            manor.slab(at, cursor, a, 0, h, -tw, 0, builders.material(wall_m), "muur_" + side)
            manor.slab(at, a, b, hi, h, -tw, 0, builders.material(wall_m), "latei_" + side)
            if lo > 0:
                manor.slab(at, a, b, 0, lo, -tw, 0, builders.material(wall_m), "borst_" + side)
            cursor = b
            holes.append((a, b, lo, hi))
            if op["kind"] == "door":                         # a steel frame, a flat door with a kick plate
                manor.architrave(at, a, b, 0.0, hi, trim, 0.5)
                for u, s in ((a, -1), (b, 1)):
                    manor.slab(at, min(u, u - s * 0.02), max(u, u - s * 0.02), 0, hi, -tw, 0.01, trim, "kozijn")
                manor.slab(at, a, b, hi - 0.02, hi, -tw, 0.01, trim, "kozijn")
                if not op.get("open"):
                    leaf = builders.material(op.get("leaf", {"manor": "paint", "color": [0.07, 0.1, 0.13]}))
                    manor.slab(at, a + 0.02, b - 0.02, 0.01, hi - 0.02, -0.1, -0.05, leaf, "deurblad")
                    manor.slab(at, a + 0.05, b - 0.05, 0.04, 0.3, -0.05, -0.047, builders.material({"color": [0.4, 0.4, 0.39], "rough": 0.35, "metal": 0.9, "noise": 0.5}), "schopplaat")
        manor.slab(at, cursor, length + t - 0.004, 0, h, -tw, 0, builders.material(wall_m), "muur_" + side)
        for a, b in manor.spans(length, [(p, q) for p, q, lo, _ in holes if lo < dado], 0.03):
            if b - a < 0.03:
                continue
            manor.slab(at, a, b, 0.0, dado, 0, 0.014, builders.material(tile), "tegels")
            if course:
                for y, k in cfg.get("courses", [(dado - 0.3, 0.075)]):
                    manor.slab(at, a, b, y, y + k, 0, 0.0155, builders.material(course), "sierband")
            manor.run(at, a, b, 0.0, [(0.0, 0.0), (0.032, 0.0), (0.032, 0.1), (0.024, 0.125), (0.0, 0.13)], builders.material(cfg.get("skirting", {"manor": "terrazzo", "color": [0.03, 0.03, 0.032]})), "plint")
            manor.run(at, a, b, dado, [(0.0, -0.004), (0.02, -0.004), (0.026, 0.008), (0.02, 0.024), (0.0, 0.03)], builders.material(course or tile), "dekband")
        if crown:
            manor.run(at, 0, length, crown, manor.CORNICE, trim, "lijst")
    ceiling(spec, cfg)
    if not cfg.get("own_floor"):
        laid = dict(cfg, floor=cfg.get("floor", {"slab": 0.3, "materials": [{"manor": "terrazzo"}, {"manor": "terrazzo", "color": [0.16, 0.155, 0.14]}]}))
        for x0, z0, x1, z1 in cfg.get("floor_rects", [[*spec["bounds"]["min"], *spec["bounds"]["max"]]]):      # (more than one: a floor with a well in it)
            manor.marble_floor(dict(spec, bounds={"min": [x0, z0], "max": [x1, z1]}), laid)


def ceiling(spec, cfg):
    """A flat slab between concrete beams, pipes hung under it in brackets."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    c, h = cfg.get("ceiling", {}), spec["height"]
    if c.get("own"):
        return
    m = builders.material(c.get("material", PLASTER))
    builders.box_aabb("plafond", (x0 - 0.3, h, z0 - 0.3), (x1 + 0.3, h + 0.2, z1 + 0.3), m)
    n, drop, wide = c.get("beams", 3), c.get("drop", 0.3), c.get("wide", 0.28)
    along = c.get("along", "x")                              # (which way the beams run)
    a0, a1, b0, b1 = (x0, x1, z0, z1) if along == "x" else (z0, z1, x0, x1)
    P = lambda a, y, b: (a, y, b) if along == "x" else (b, y, a)
    ch = 0.03
    for i in range(n):
        mid = b0 + (b1 - b0) * (i + 0.5) / n
        sec = [(-wide / 2, h), (-wide / 2, h - drop + ch), (-wide / 2 + ch, h - drop), (wide / 2 - ch, h - drop), (wide / 2, h - drop + ch), (wide / 2, h)]
        k = len(sec)
        V = [P(a, y, mid + u) for a in (a0, a1) for u, y in sec]
        F = [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)]
        manor.fab("balk", V, F if along == "x" else [f[::-1] for f in F], m, None, 20)
    iron = builders.material({"color": [0.16, 0.15, 0.13], "rough": 0.5, "noise": 0.5, "rust": 0.7, "grime": 1.0, "bevel": 0.0})
    for at, r in c.get("pipes", ()):                         # (along the beams, under them)
        y = h - drop - r - 0.03
        manor.tube([P(a0, y, at), P(a1, y, at)], r, iron, 12, "leiding")
        a = a0 + 0.6
        while a < a1:
            manor.tube([P(a, h, at - r - 0.006), P(a, y - r - 0.006, at - r * 0.8), P(a, y - r - 0.006, at + r * 0.8), P(a, h, at + r + 0.006)], 0.007, iron, 6, "beugel")
            a += 1.7


def tl_bak(root, p, w, h, d):
    """A dead tube light: its steel tray and reflector, one tube or two gone grey at the ends ("loose": degrees it hangs down by one chain)."""
    import math
    tray = builders.material({"color": [0.5, 0.5, 0.46], "rough": 0.4, "noise": 0.4, "grime": 1.0, "rust": 0.4, "bevel": 0.0})
    tube = builders.material({"color": [0.55, 0.57, 0.56], "rough": 0.12, "noise": 0.3, "bevel": 0.0})
    e = builders.empty_at("bak", (0, 0, 0), 0)
    e.parent = root
    loose = math.radians(p.get("loose", 0.0))
    if loose:
        e.location, e.rotation_euler = builders.g2b((-w / 2 * (1 - math.cos(loose)), -w / 2 * math.sin(loose), 0)), (0, loose, 0)
    sec = [(-d / 2, -0.055), (-d * 0.2, 0.0), (d * 0.2, 0.0), (d / 2, -0.055), (d / 2 - 0.004, -0.06), (d * 0.2, -0.006), (-d * 0.2, -0.006), (-d / 2 + 0.004, -0.06)]
    k = len(sec)
    kit.mesh("tl_kap", [(s * w / 2, y, z) for s in (-1, 1) for z, y in sec], [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], tray, e)
    for z in (-0.055, 0.055)[: p.get("tubes", 2)]:
        manor.tube([(-w / 2 + 0.05, -0.045, z), (w / 2 - 0.05, -0.045, z)], 0.0135, tube, 12, "tl_buis").parent = e
        for s in (-1, 1):
            kit.soft(e, "fitting", (s * (w / 2 - 0.03), -0.035, z), (0.03, 0.06, 0.035), tray, 0.004, 2)
    up = p.get("up", 0.3)
    manor.tube([(-w / 2 + 0.15, 0.0, 0), (-w / 2 + 0.15, up, 0)], 0.004, tray, 5, "ketting").parent = root
    if not loose:
        manor.tube([(w / 2 - 0.15, 0.0, 0), (w / 2 - 0.15, up, 0)], 0.004, tray, 5, "ketting").parent = root


def tl_snoer(root, p, w, h, d):
    """A bulb's flex and its bakelite holder, hung from the ceiling `h` above."""
    black = builders.material({"color": [0.02, 0.017, 0.014], "rough": 0.4, "bevel": 0.0})
    manor.tube([(0, 0.0, 0), (0.004, h * 0.5, 0.003), (0, h, 0)], 0.0035, black, 6, "snoer").parent = root
    kit.lathe(root, "fitting", [(0.0, -0.012), (0.02, -0.01), (0.024, 0.02), (0.014, 0.05), (0.005, 0.06)], black, (0, 0, 0), 18)


kit.PROPS.update({"tl_bak": tl_bak, "tl_snoer": tl_snoer})
