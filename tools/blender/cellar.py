# damned_waters/tools/blender/cellar.py
# Purpose: what lies under the canal house ("style": "cellar" in a RoomSpec): brick walls with three hundred years
# of whitewash coming off them, a ceiling of shallow brick vaults sprung between oak beams, brick piers, arched
# bins full of bottles, the barrel-vaulted tunnel to the canal, and black water standing over all their floors.
#   spec["cellar"] = {"water": m, "vaults": {"count": n, "rise": m} | "tunnel": {"spring": m}, "wall": {...}}
# Props: "wine_bins", "brick_pier", "still" (a cask on its cradle), "lantern", "rowing_boat", "bar_shadow",
# "flood_door" (the canal leaning on it, coming through its seams). "finish": "plaster" makes the souterrain, the
# half-basement somebody did up: plastered walls, a concrete floor, a steel window on a light well ("well": {...}).
# Its props: "oak_stair", "plinth", "hung_picture".
#
# ELI5: a cellar is a row of bridges laid side by side to carry the house. Build one arch, repeat it,
# and let the damp decorate.
import math
import random

import bpy
from mathutils import Matrix

import builders
import hero_props
import kit
import manor
import manor_mats

BRICK = {"manor": "cellarbrick"}
BARE = {"manor": "cellarbrick", "lime": 0.0, "ph": "medieval_red_brick"}
STONE = {"ph": "large_sandstone_blocks", "tint": [0.62, 0.62, 0.6], "scale": 1.6, "bevel": 0.006}
OAK = {"manor": "wood", "ph": "dark_wood", "tint": [0.36, 0.33, 0.29], "gloss": 0.12, "scale": 1.2}
DEEP = {"manor": "film", "mud": 0.3, "silt": [0.022, 0.026, 0.018], "tint": [0.2, 0.25, 0.2], "ripple": 0.07}


# ── Its surfaces ─────────────────────────────────────────────────────────────────
def cellarbrick(n, out, k):
    """Old brick under many coats of whitewash ("lime" 0..1: how much is left), let go of from the water up;
    green where it never dries, white with salt above that, and wet."""
    col, _, wn = n.scan(k.get("ph", "medieval_red_brick"), k.get("scale", 1.0))
    grain = n.grey(col)
    col = n.mix(col, [0.52, 0.47, 0.44], 1.0, "MULTIPLY")
    water, left = k.get("water", 0.28), k.get("lime", 0.72)
    top = n.wicked(5, 0.07)
    h = n.mul(grain, 0.6)
    if left > 0:      # it holds in the hollows of the joints and lets go of the bricks' faces first
        hold = n.add(n.mul(n.noise(1.1, 9.0, rough=0.62), 0.75), n.add(n.mul(n.noise(9.0, 5.0), 0.25), n.mul(grain, -0.22)))
        hold = n.add(hold, n.mul(n.ss(top, water + 0.1, water + 1.3), 0.2))
        coat = n.ss(hold, 0.72 - 0.34 * left, 0.76 - 0.34 * left)
        wash = n.mix((0.4, 0.375, 0.31), (0.56, 0.54, 0.48), n.noise(2.6, 6.0))
        wash = n.mix(wash, (0.23, 0.17, 0.1), n.mul(n.ss(n.noise(6.0, 6.0, stretch=(1, 1, 0.12)), 0.52, 0.72), 0.5))      # rust and tannin, run down it
        col = n.mix(col, wash, n.mul(coat, 0.94))
        h = n.add(n.mul(h, n.sub(1.0, n.mul(coat, 0.55))), n.mul(coat, 0.5))
    salt = n.mul(n.mul(n.ss(top, water + 0.62, water + 0.8), n.ss(top, water + 1.25, water + 0.85)), n.ss(n.noise(17.0, 7.0), 0.48, 0.66))
    col = n.mix(col, (0.55, 0.54, 0.5), n.mul(salt, 0.55))
    green = n.mul(n.ss(top, water + 0.72, water + 0.1), n.ss(n.noise(4.2, 7.0), 0.36, 0.62))
    col = n.mix(col, n.mix((0.022, 0.035, 0.01), (0.05, 0.062, 0.018), n.noise(40.0, 4.0)), n.mul(green, k.get("green", 0.8)))
    wet = n.add(n.mul(n.ss(top, water + 0.55, water + 0.12), 0.75), n.mul(n.ss(n.noise(1.6, 5.0), 0.5, 0.68), 0.3))
    col = n.mix(col, (0.45, 0.45, 0.43), wet, "MULTIPLY")
    rough = n.sub(0.88, n.mul(wet, 0.6))
    return n.shader(out, col, rough, n.bump(h, 0.55, 0.006, n.normal(wn, 0.9)))


def cellarglass(n, out, k):
    """A bottle that has lain here for years: near-black green glass, grey with dust on the side that's up."""
    up = n.node("ShaderNodeSeparateXYZ")
    n.nt.links.new(n.N, up.inputs[0])
    dust = n.mul(n.ss(up.outputs["Z"], -0.2, 0.75), n.ss(n.noise(38.0, 5.0), 0.25, 0.6))
    dust = n.mul(dust, n.ss(n.z, 0.4, 0.55))      # (the water has washed the lowest)
    col = n.mix(k.get("color", (0.008, 0.017, 0.007)), (0.2, 0.185, 0.15), n.mul(dust, 0.75))
    return n.shader(out, col, n.add(0.07, n.mul(dust, 0.75)), None, **{"Specular IOR Level": 0.6})


manor_mats.RECIPES.update(cellarbrick=cellarbrick, cellarglass=cellarglass)
manor_mats.WEAR["cellarbrick"] = {"bevel": 0.0, "silt": 0.1, "grime": 0.3}
manor_mats.WEAR["cellarglass"] = {"bevel": 0.0, "silt": 0.0, "grime": 0.0}


# ── The room ─────────────────────────────────────────────────────────────────────
def shell(spec):
    cfg = spec.get("cellar", {})
    wall = builders.material(dict(BRICK, water=cfg.get("water", 0.0), **cfg.get("wall", {})))
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    h, t, shared = spec["height"], builders.WALL_T, spec.get("_shared", set())
    tunnel, plaster = cfg.get("tunnel"), cfg.get("finish") == "plaster"
    if plaster:
        wall = builders.material(dict({"manor": "lime", "color": [0.52, 0.505, 0.46]}, **cfg.get("wall", {})))
    for side, w in builders.wall_segments(spec).items():
        at, length = manor.wall_at(spec, side)
        tw = t / 2 if side in shared else t
        top = tunnel["spring"] + 0.02 if tunnel and side in ("west", "east") else h + 0.1
        cursor = -t + 0.004
        for k, op in sorted(enumerate(w["openings"]), key=lambda kv: kv[1]["center"]):
            a, b, lo, hi = builders._opening_span(op)
            if b - a > length - 0.1:      # (the tunnel's mouth: no wall at all)
                cursor = length + t
                break
            manor.slab(at, cursor, a, 0, top, -tw, 0, wall, "wall_" + side)
            manor.slab(at, a, b, hi, max(top, hi + 0.3), -tw, 0, wall, "lintel_" + side)
            if op["kind"] == "window":
                manor.slab(at, a, b, 0, lo, -tw, 0, wall, "sill_" + side)
                steel_window(at, a, b, lo, hi, tw, op)
                cursor = b
                continue
            surround(at, a, b, hi, tw, op)
            if op["kind"] == "door" and (side, k) not in spec.get("_live", set()):
                manor.slab(at, a, b, 0, hi, -0.12, -0.07, OAK, "door_leaf")
            if (side, k) in spec.get("_stairs", set()):
                steps_up(at, a, b, hi, t, op) if op.get("stairs") == "up" else kit.stair_stub(spec, side, op)
            cursor = b
        if cursor < length:
            manor.slab(at, cursor, length + t - 0.004, 0, top, -tw, 0, wall, "wall_" + side)
    if plaster:
        flat_ceiling(spec, cfg)
        if cfg.get("well"):
            light_well(spec, cfg["well"])
        manor.sunk("concrete", (x0 - 0.1, z0 - 0.1), (x1 + 0.1, z1 + 0.1), 0.0, 0.006, builders.material({"ph": "concrete_floor_painted", "tint": [0.62, 0.62, 0.61], "rough": 0.5, "wet": 0.5, "bevel": 0.0}))
        manor.film(spec, cfg)
        for side in builders.wall_segments(spec):      # a low skirting, swollen off the wall in places
            at, length = manor.wall_at(spec, side)
            holes = [builders._opening_span(o)[:2] for o in spec["walls"].get(side, {}).get("openings", []) if o["kind"] == "door"]
            for a, b in manor.spans(length, holes, 0.13):
                manor.run(at, a, b, 0, [(0, 0), (0.016, 0), (0.018, 0.085), (0.01, 0.095), (0, 0.095)], {"manor": "paint", "color": [0.5, 0.49, 0.45]}, "skirting")
        return
    if tunnel:
        barrel(spec, tunnel, cfg)
    else:
        trough_vaults(spec, cfg)
    manor.sunk("cellar_floor", (x0 - 0.1, z0 - 0.1), (x1 + 0.1, z1 + 0.1), -0.02, 0.03, builders.material({"ph": "herringbone_brick", "tint": [0.5, 0.5, 0.48], "wet": 0.8, "bevel": 0.0}))
    builders.box_aabb("cellar_bed", (x0 - 0.1, -0.3, z0 - 0.1), (x1 + 0.1, -0.08, z1 + 0.1), builders.material("soot"))
    manor.film(spec, dict(cfg, film=dict(DEEP, **cfg.get("film", {}))))


def steps_up(at, a, b, hi, deep, op):
    """Out of the tunnel to the street: worn stone steps between brick walls, open to the night, the street's
    water finding its way down them."""
    r = random.Random(op.get("steps", 11))
    wall = builders.material(dict(BRICK, lime=0.12, water=0.0))
    n, rise, go, landing = op.get("steps", 11), op.get("rise", 0.27), 0.3, 0.5
    top, end = n * rise, deep + landing + n * go
    manor.slab(at, a - 0.05, b + 0.05, -0.3, 0.0, -deep - landing, 0.0, STONE, "landing")
    for i in range(n):
        w0 = -(deep + landing + i * go)
        y1, cols = (i + 1) * rise, 7
        vs = []
        for j in range(cols):      # each tread hollowed in the middle by three centuries of feet
            u, s = a - 0.05 + (b - a + 0.1) * j / (cols - 1), 2 * j / (cols - 1) - 1
            wear = 0.022 * math.exp(-(s / 0.55) ** 2) * r.uniform(0.8, 1.2)
            vs += [at(u, y1 - rise - 0.02, w0), at(u, y1 - 0.03 - wear, w0 + 0.012), at(u, y1 - 0.006 - wear, w0 - 0.008), at(u, y1 - wear * 0.8, w0 - 0.05), at(u, y1 - wear * 0.2, w0 - go - 0.02)]
        manor.fab("step", vs, [(5 * j + q, 5 * j + q + 1, 5 * j + q + 6, 5 * j + q + 5) for j in range(cols - 1) for q in range(4)], STONE, None, 50)
    for u0, u1 in ((a - 0.4, a - 0.05), (b + 0.05, b + 0.4)):
        manor.slab(at, u0, u1, -0.3, top + 0.95, -end - 0.5, -deep, wall, "stair_wall")
        manor.slab(at, u0 - 0.03, u1 + 0.03, top + 0.95, top + 1.05, -end - 0.52, -deep, STONE, "stair_coping")
    manor.slab(at, a - 0.4, b + 0.4, hi + 0.02, top + 0.95, -deep - 0.32, -deep, wall, "stair_head")
    manor.slab(at, a - 0.4, b + 0.4, top - 0.3, top, -end - 4.0, -end, STONE, "street_above")
    run_m = {"manor": "falling", "bevel": 0.0}
    for k in range(4):      # what runs down: a skin over the treads, white where it drops off each edge
        c, hw = r.uniform(a + 0.12, b - 0.12), r.uniform(0.05, 0.13)
        for i in range(n):
            w0, y1 = -(deep + landing + i * go), (i + 1) * rise
            q = [(y1 - 0.006, w0 - 0.02), (y1 - 0.012, w0 + 0.014), (y1 - 0.06, w0 + 0.03), (y1 - rise + 0.004, w0 + 0.036)]
            vs = [at(c + s * hw * (0.8 + 0.4 * r.random()), y, w) for y, w in q for s in (-1, 1)]
            manor.fab("runnel", vs, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(3)], run_m, None, 180)


def surround(at, a, b, hi, deep, op):
    """What frames an opening: worn stone quoins round an iron gate, a heavy oak frame round a plank door."""
    r = random.Random(int(a * 977 + hi * 31))
    if op.get("style") == "grate":
        for u, s in ((a, -1), (b, 1)):
            v = 0.0
            while v < hi - 0.05:
                dv = min(r.uniform(0.24, 0.36), hi - v)
                long = r.choice((0.17, 0.29))
                manor.slab(at, min(u, u + s * long), max(u, u + s * long), v + 0.004, v + dv - 0.004, -deep, 0.035 + r.uniform(-0.006, 0.006), STONE, "quoin")
                v += dv
        n = 7
        for i in range(n):
            u0, u1 = a - 0.2 + (b - a + 0.4) * i / n, a - 0.2 + (b - a + 0.4) * (i + 1) / n
            manor.slab(at, u0 + 0.004, u1 - 0.004, hi, hi + (0.34 if i == n // 2 else 0.27), -deep, 0.045 if i == n // 2 else 0.032, STONE, "voussoir")
        return
    for u, s in ((a, -1), (b, 1)):
        manor.slab(at, min(u, u + s * 0.13), max(u, u + s * 0.13), 0, hi + 0.13, -deep, 0.03, OAK, "door_post")
    manor.slab(at, a - 0.2, b + 0.2, hi, hi + 0.16, -deep, 0.045, OAK, "door_head")


def steel_window(at, a, b, lo, hi, deep, op):
    """A steel-framed window, floor to beam: thin rolled bars, putty, one pane out and one cracked."""
    steel = builders.material({"color": [0.012, 0.012, 0.013], "rough": 0.42, "metal": 0.6, "noise": 0.2, "rust": 0.12, "bevel": 0.001})
    cols, rows = op.get("grid", [4, 3])
    w0 = -deep + 0.05
    tee = [(w0, -0.004), (w0 + 0.026, -0.004), (w0 + 0.026, -0.016), (w0 + 0.032, -0.016), (w0 + 0.032, 0.016), (w0 + 0.026, 0.016), (w0 + 0.026, 0.004), (w0, 0.004)]
    fat = [(w0 - 0.006, -0.02), (w0 + 0.04, -0.02), (w0 + 0.04, 0.02), (w0 - 0.006, 0.02)]
    out = {tuple(q) for q in op.get("missing", [])}
    for i in range(cols + 1):
        manor.post(at, a + (b - a) * i / cols + (0.02 if i == 0 else -0.02 if i == cols else 0), lo, hi, fat if i in (0, cols, cols // 2) else tee, steel, "steel_post")
    for j in range(rows + 1):
        manor.run(at, a, b, lo + (hi - lo) * j / rows + (0.02 if j == 0 else -0.02 if j == rows else 0), fat if j in (0, rows) else tee, steel, "steel_rail")
    for i in range(cols):
        for j in range(rows):
            if (i, j) not in out:
                u, v = a + (b - a) * i / cols, lo + (hi - lo) * j / rows
                g = manor.slab(at, u + 0.004, u + (b - a) / cols - 0.004, v + 0.004, v + (hi - lo) / rows - 0.004, w0 + 0.008, w0 + 0.012, manor.PANE, "pane")
                g.visible_shadow = False
    kit.soft(None, "sill", tuple((p + q) / 2 for p, q in zip(at(a - 0.04, lo - 0.02, -deep / 2 + 0.03), at(b + 0.04, lo - 0.02, -deep / 2 + 0.03))),
             tuple(abs(p - q) or 0.045 for p, q in zip(at(a - 0.04, 0, -deep + 0.02), at(b + 0.04, 0, 0.07))), builders.material(STONE), 0.006)


def light_well(spec, w):
    """Outside a west window: a shaft of old brick open to the sky, ferns in pots, its drain backed up, the
    street's water coming over the top and down the wall."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    t, deep, top, level = builders.WALL_T, w.get("depth", 1.6), w.get("top", 5.5), w.get("water", 0.1)
    brick = builders.material(dict(BRICK, lime=0.62, water=level, green=1.0))
    xa, xb = x0 - t - deep, x0 - t
    far = lambda u, v, o: (xa + o, v, z0 + u)
    L = z1 - z0
    manor.slab(far, -0.3, L + 0.3, -0.3, top, -0.3, 0, brick, "well_wall")
    for z, s in ((z0, 1), (z1, -1)):
        manor.slab(lambda u, v, o, z=z, s=s: (xa + u, v, z + s * o), 0, deep, -0.3, top, -0.3, 0, brick, "well_end")
    manor.slab(lambda u, v, o: (xb - o, v, z0 + u), -0.3, L + 0.3, spec["height"], top, -0.3, 0, brick, "well_house")
    manor.slab(far, -0.35, L + 0.35, top, top + 0.09, -0.34, 0.05, builders.material(STONE), "well_coping")
    builders.box_aabb("well_floor", (xa, -0.3, z0), (xb, -0.03, z1), builders.material({"ph": "stone_tiles_02", "tint": [0.4, 0.42, 0.4], "wet": 0.9, "bevel": 0.0}))
    ob = manor.fab("well_water", [(xa, level, z0), (xa, level, z1), (xb, level, z1), (xb, level, z0)], [(0, 1, 2, 3)], dict(DEEP, mud=0.25, rain=0.7))
    ob.pass_index = manor.WET_INDEX
    r = random.Random(spec["id"] + " well")
    run_m = {"manor": "falling", "bevel": 0.0}
    for k in range(w.get("falls", 5)):      # what comes over the edge, clinging to the wall, then off it
        u, half, rows = r.uniform(0.5, L - 0.5), r.uniform(0.05, 0.2), 16
        vs = []
        for j in range(rows + 1):
            v = top + 0.09 - (top + 0.09 - level) * j / rows
            o = 0.06 + 0.05 * math.sin(math.pi * j / rows) + (0.02 if j else -0.05)
            vs += [far(u - half * (1 + 0.5 * j / rows), v, o), far(u + half * (1 + 0.5 * j / rows), v, o)]
        manor.fab("fall", vs, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(rows)], run_m, None, 180)
    for z, m, s in w.get("plants", [[0.7, "potted_plant_02", 0.9], [4.9, "potted_plant_01", 1.0], [5.9, "potted_plant_02", 0.75]]):
        kit.model(builders.empty_at("plant", (xa + 0.45, -0.03, z0 + z), r.uniform(0, 360)), {"model": "ph:" + m, "scale": s, "weather": {}}, 0, 0, 0)


def flat_ceiling(spec, cfg):
    """Plaster between oak beams, stained where the hall above has been dripping through; open over the stair."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    h, c = spec["height"], cfg.get("beams", {})
    m = builders.material({"manor": "lime", "color": [0.5, 0.485, 0.44]})
    hole = cfg.get("hole")      # [x0, z0, x1, z1]
    parts = [(x0 - 0.3, z0 - 0.3, x1 + 0.3, z1 + 0.3)]
    if hole:
        a, b, c1, d = hole
        parts = [(x0 - 0.3, z0 - 0.3, a, z1 + 0.3), (a, d, x1 + 0.3, z1 + 0.3), (a, z0 - 0.3, c1, b), (c1, z0 - 0.3, x1 + 0.3, d)]
        for lo, hi in (((a - 0.05, h, b), (a, h + 2.4, d)), ((c1, h, b), (c1 + 0.05, h + 2.4, d)), ((a, h, b - 0.05), (c1, h + 2.4, b)), ((a, h, d), (c1, h + 2.4, d + 0.05))):
            builders.box_aabb("stairwell", lo, hi, m)
    for a, b, c1, d in parts:
        if c1 - a > 0.01 and d - b > 0.01:
            builders.box_aabb("ceiling", (a, h, b), (c1, h + 0.2, d), m)
    n = c.get("count", 3)
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        x_end = hole[0] if hole and hole[1] < z < hole[3] else x1
        kit.soft(None, "beam", ((x0 + x_end) / 2, h - 0.11, z), (x_end - x0, 0.24, 0.2), builders.material(OAK), 0.012)


def arch_sheet(name, span, rise, length, place, m, n=14, thick=0.0):
    """A piece of vault: a segment of a circle `span` wide and `rise` high, drawn out along `length`; its bricks
    run along it. place(s, y, l) puts a point (s across, y up, l along) in the room."""
    R = (span * span / 4 + rise * rise) / (2 * rise)
    A = math.asin(min(1.0, span / 2 / R)) if rise <= span / 2 else math.pi / 2
    rows = max(2, int(length / 0.25))
    vs, uvs = [], []
    for j in range(rows + 1):
        el = length * j / rows
        for i in range(n + 1):
            t = -A + 2 * A * i / n
            wob = 0.006 * math.sin(el * 5.1 + i * 1.7) + 0.004 * math.sin(el * 13 + i)      # (laid by hand, and settled)
            vs.append(place((R + wob) * math.sin(t), (R + wob) * math.cos(t) - (R - rise), el))
            uvs.append((el, R * (t + A)))
    c = n + 1
    fs = [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(rows) for i in range(n)]
    ob = manor.fab(name, vs, fs, m, None, 60)
    lay = ob.data.uv_layers[0].data
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            lay[li].uv = uvs[ob.data.loops[li].vertex_index]
    return ob


def trough_vaults(spec, cfg):
    """Shallow brick vaults, side by side along z, each sprung between two oak beams that cross the room."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    v = cfg.get("vaults", {})
    count, rise, h = v.get("count", 6), v.get("rise", 0.2), spec["height"]
    m = builders.material(dict(BRICK, lime=0.55, water=-1.0, green=0.0))
    pitch, bw, bd = (z1 - z0) / count, 0.2, 0.22
    spring = h - rise
    r = random.Random(spec["id"])
    for i in range(count):
        zc = z0 + pitch * (i + 0.5)
        arch_sheet("vault", pitch - bw + 0.03, rise, x1 - x0 + 0.1, lambda s, y, el, zc=zc: (x0 - 0.05 + el, spring + y, zc + s), m)
        if i:
            z, sag = z0 + pitch * i, r.uniform(0.004, 0.02)
            edge = [(-bw / 2, 0.06), (-bw / 2, -bd + 0.02), (-bw / 2 + 0.02, -bd), (bw / 2 - 0.02, -bd), (bw / 2, -bd + 0.02), (bw / 2, 0.06)]
            k, cols = len(edge), 9
            vs = [(x0 - 0.05 + (x1 - x0 + 0.1) * j / (cols - 1), spring + y - sag * math.sin(math.pi * j / (cols - 1)), z + s) for j in range(cols) for s, y in edge]
            manor.fab("beam", vs, [(j * k + a, j * k + (a + 1) % k, (j + 1) * k + (a + 1) % k, (j + 1) * k + a) for j in range(cols - 1) for a in range(k)], OAK)
    builders.box_aabb("cellar_top", (x0 - 0.3, h + 0.02, z0 - 0.3), (x1 + 0.3, h + 0.2, z1 + 0.3), builders.material("soot"))


def barrel(spec, t, cfg):
    """The tunnel's round vault, springing from its long walls, its bricks running away from you."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    m = builders.material(dict(BRICK, water=cfg.get("water", 0.0), **cfg.get("wall", {})))
    arch_sheet("vault", x1 - x0 + 0.02, spec["height"] - t["spring"], z1 - z0 + 0.2, lambda s, y, el: ((x0 + x1) / 2 + s, t["spring"] + y, z0 - 0.1 + el), m, 26)


# ── What's in it ─────────────────────────────────────────────────────────────────
BOTTLE = [(0.0, 0.0), (0.03, 0.0), (0.0375, 0.006), (0.038, 0.02), (0.038, 0.185), (0.034, 0.207), (0.022, 0.226), (0.0155, 0.24), (0.0145, 0.29), (0.0165, 0.291), (0.0165, 0.303)]
CAPS = [[0.05, 0.006, 0.006], [0.02, 0.016, 0.012], [0.16, 0.12, 0.035], [0.012, 0.02, 0.035]]


def bottles(kinds=3):
    """The cellar's bottles as meshes to be copied: glass with a capsule or a bare cork."""
    if "bottles" not in _LIB:
        out = []
        for i in range(kinds):
            root = builders.empty_at("bottle_lib", (0, -50, 0), 0)
            g = kit.lathe(root, "bottle", BOTTLE, builders.material({"manor": "cellarglass", "color": [(0.008, 0.017, 0.007), (0.016, 0.012, 0.005), (0.006, 0.01, 0.006)][i % 3]}), (0, 0, 0), 20)
            c = kit.lathe(root, "capsule", [(0.0158, 0.245), (0.0172, 0.292), (0.0172, 0.306), (0.0, 0.307)], builders.material({"color": CAPS[i % 4], "rough": 0.45, "noise": 0.4, "bevel": 0.0}), (0, 0, 0), 16)
            out.append([o.data for o in bpy.context.scene.collection.objects if o.parent is root and o.type == "MESH"] or [g.data, c.data])
            for o in [o for o in bpy.data.objects if o.parent is root] + [root]:
                bpy.data.objects.remove(o)
        _LIB["bottles"] = out
    return _LIB["bottles"]


_LIB = {}


def lay_bottle(root, r, x, y, z, turn=0.0):
    """One bottle lying along local z, its neck to you (turn 0) or its foot (turn 1)."""
    M = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(r.gauss(0, 0.02), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")
    if turn:
        M = Matrix.Translation((x, -z + 0.29, y)) @ Matrix.Rotation(math.radians(-90) + r.gauss(0, 0.015), 4, "X")
    M = M @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z")
    for me in r.choice(bottles()):
        ob = bpy.data.objects.new("bottle", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent, ob.matrix_basis = root, M


def wine_bins(root, p, w, h, d):
    """Brick bins built against the wall: arches in tiers, stone shelves, bottles stacked in them on their sides,
    more of the good ones gone the nearer they are to hand. "full": how much is left (0..1)."""
    r = random.Random(p.get("seed", 3))
    cols, tiers, full = p.get("bays", 3), p.get("tiers", 2), p.get("full", 0.8)
    brick, stone = builders.material(dict(BRICK, lime=0.45, water=p.get("water", 0.28))), builders.material(STONE)
    at = manor.face_at(0, 0, d / 2)
    post, shelf = 0.16, 0.07
    bw, bh = (w - post * (cols + 1)) / cols, (h - 0.12) / tiers
    manor.slab(at, -w / 2, w / 2, 0, h, -d, -d + 0.03, builders.material("soot"), "bin_back", root)
    for i in range(cols + 1):
        u = -w / 2 + i * (bw + post)
        manor.slab(at, u, u + post, 0, h, -d, 0, brick, "bin_post", root)
    for j in range(tiers):
        y = j * bh
        manor.slab(at, -w / 2 - 0.01, w / 2 + 0.01, y, y + shelf, -d, 0.02, stone, "bin_shelf", root)
        for i in range(cols):
            a, rise, n = -w / 2 + post + i * (bw + post), 0.13, 12
            top, crown = y + bh, y + bh - 0.1
            vs, fs = [], []
            for k in range(n + 1):      # the wall over the arch, down to its curve
                s = -1 + 2 * k / n
                yy = crown - rise * (1 - math.sqrt(max(0.0, 1 - (s * 0.94) ** 2)))
                vs += [at(a + bw * k / n, yy, 0), at(a + bw * k / n, top, 0), at(a + bw * k / n, yy, -d)]
            for k in range(n):
                q = 3 * k
                fs += [(q, q + 3, q + 4, q + 1), (q + 2, q + 5, q + 3, q)]
            manor.fab("bin_arch", vs, fs, brick, root, 40)
            rad, x0 = 0.0395, a + 0.045
            left = min(1.0, full * r.uniform(0.55, 1.2))
            per = int((bw - 0.09) / (2 * rad)) + 1
            rows = max(1, int((bh - shelf - 0.2) / (rad * 1.74) * left))
            turn = r.random() < 0.35
            for q in range(rows + 1):
                for k in range(per - (q % 2)):
                    if q == rows and r.random() < 0.55:
                        continue
                    lay_bottle(root, r, x0 + rad * (q % 2) + k * 2 * rad, y + shelf + rad + q * rad * 1.74, d / 2 - 0.3 - r.uniform(0.02, 0.05), turn)
    manor.slab(at, -w / 2 - 0.03, w / 2 + 0.03, h - 0.12, h, -d, 0.035, stone, "bin_top", root)


def brick_pier(root, p, w, h, d):
    """A square brick pier on a stone foot, a stone under the beam it carries."""
    brick, stone = builders.material(dict(BRICK, lime=0.5, water=p.get("water", 0.28))), builders.material(STONE)
    at = manor.face_at(0, 0, d / 2)
    manor.slab(at, -w / 2, w / 2, 0.16, h - 0.15, -d, 0, brick, "pier", root)
    manor.slab(at, -w / 2 - 0.05, w / 2 + 0.05, 0, 0.17, -d - 0.05, 0.05, stone, "pier_foot", root)
    manor.slab(at, -w / 2 - 0.04, w / 2 + 0.04, h - 0.16, h, -d - 0.04, 0.04, stone, "pier_cap", root)


def still(root, p, w, h, d):
    """A cask on its cradle, its tap to local +z."""
    hero_props.place(root, "wine_cask", yaw=p.get("turn", 0.0), scale=p.get("scale", 1.0))


def lantern(root, p, w, h, d):
    """A hurricane lamp hung on a chain h below the root, lit."""
    iron = builders.material({"color": [0.03, 0.028, 0.026], "rough": 0.5, "metal": 1.0, "rust": 0.5, "bevel": 0.0})
    top = p.get("drop", 0.4)
    for i in range(int(top / 0.028)):
        o = kit.lathe(root, "link", [(0.0085, -0.002), (0.0105, 0.0), (0.0085, 0.002), (0.0065, 0.0), (0.0085, -0.002)], iron, (0, 0, 0), 10)
        o = o or bpy.context.scene.collection.objects[-1]
        o.scale = (0.75, 1.55, 1.5)
        o.rotation_euler, o.location = (math.radians(90), 0, math.radians(90 * (i % 2))), (0, 0, -0.028 * i)
    ob = hero_props.place(root, "hurricane_lamp", at=(0, -top - 0.33, 0), yaw=p.get("turn", 20))
    ob.visible_shadow = False
    kit.lathe(root, "flame", [(0.0, 0.0), (0.008, 0.008), (0.009, 0.018), (0.004, 0.04), (0.0, 0.05)], builders.emissive("lantern_flame", (1.0, 0.5, 0.16), 90.0), (0, -top - 0.33 + 0.13, 0), 10)


def rowing_boat(root, p, w, h, d):
    """A small green boat, swamped: its bow to local +x."""
    hero_props.place(root, "rowboat", yaw=p.get("turn", 0.0), scale=p.get("scale", 1.0))


def oak_stair(root, p, w, h, d):
    """An open oak stair between two steel strings, climbing toward local -z; a rail of thin steel on the open side."""
    oak = builders.material({"manor": "wood", "ph": "oak_veneer_01" if p.get("pale") else "dark_wood", "tint": p.get("tint", [0.95, 0.78, 0.58]), "gloss": 0.4, "scale": 0.8, "bevel": 0.004})
    steel = builders.material({"color": [0.014, 0.014, 0.015], "rough": 0.45, "metal": 0.6, "noise": 0.2, "bevel": 0.002})
    n = p.get("steps", 15)
    rise, go = h / n, d / n
    for i in range(n - 1):
        kit.soft(root, "tread", (0, (i + 1) * rise - 0.022, d / 2 - (i + 0.5) * go), (w - 0.03, 0.044, go + 0.045), oak, 0.006)
    ang, L = math.atan2(h, d), math.hypot(h, d)
    for s in (-1, 1):
        ob = kit.soft(root, "string", (s * (w / 2 - 0.007), h / 2 - 0.05, 0), (0.014, 0.24, L + 0.1), steel, 0.002)
        ob.rotation_euler[0] = ang
    s = p.get("rail_side", -1)
    x = s * (w / 2 - 0.01)
    tops = []
    for i in range(0, n, 2):
        z, y = d / 2 - (i + 0.5) * go, (i + 1) * rise
        kit.lathe(root, "baluster", [(0.0065, 0), (0.0065, 0.9)], steel, (x, y - 0.02, z), 10)
        tops.append((x, y + 0.88, z))
    kit_rail = manor.tube(tops, 0.017, steel, 12, "handrail")
    kit_rail.parent = root


def plinth(root, p, w, h, d):
    """A block of travertine for something to stand on."""
    kit.soft(root, "plinth", (0, h / 2, 0), (w, h, d), builders.material({"manor": "marble", "color": [0.34, 0.31, 0.26], "vein": [0.2, 0.17, 0.13], "veins": 0.35}), 0.004)


def hung_picture(root, p, w, h, d):
    """A real picture ("image": its name in the photo ledger) in a plain black frame, w by h, facing local +z."""
    at = manor.face_at(0, 0, 0)
    black = builders.material({"color": [0.012, 0.011, 0.01], "rough": 0.3, "noise": 0.2, "bevel": 0.002})
    manor.rings(at, -w / 2, w / 2, -h / 2, h / 2, [(0, 0), (0, 0.045), (0.008, 0.05), (0.05, 0.034), (0.06, 0.022), (0.066, 0.022)], black, "frame", root,
                cap_mat={"manor": "picture", "image": p["image"], "value": p.get("value", 0.8), "bevel": 0.0, "grime": 0.0})


def flood_door(root, p, w, h, d):
    """Two leaves of ship's oak shut against the canal, strapped and barred, bowed inward by it; it comes through
    every seam in jets. Faces local +z, its foot in the water ("water": the level inside)."""
    r = random.Random(p.get("seed", 5))
    level = p.get("water", 0.28)
    oak = builders.material({"manor": "wood", "ph": "dark_wood", "tint": [0.4, 0.4, 0.37], "gloss": 0.55, "scale": 1.0, "rot": math.pi / 2, "bevel": 0.004})
    iron = builders.material({"color": [0.05, 0.043, 0.038], "rough": 0.55, "metal": 1.0, "rust": 0.75, "noise": 0.4, "bevel": 0.003})
    stone = builders.material(STONE)
    at = manor.face_at(0, 0, 0)
    bow = lambda u, v: 0.075 * math.cos(math.pi * u / w) * math.sin(math.pi * min(1.0, max(0.0, v / h))) ** 0.8
    for s in (-1, 1):
        v = 0.0
        while v < h + 0.05:
            dv = r.uniform(0.26, 0.4)
            long = r.choice((0.16, 0.26))
            manor.slab(at, min(s * w / 2, s * (w / 2 + long)), max(s * w / 2, s * (w / 2 + long)), v + 0.004, min(v + dv, h + 0.1) - 0.004, 0, 0.16, stone, "door_quoin", root)
            v += dv
    manor.slab(at, -w / 2 - 0.2, w / 2 + 0.2, h, h + 0.24, 0, 0.18, stone, "door_lintel", root)
    x, i, seams = -w / 2, 0, []
    while x < w / 2 - 0.02:      # the planks, each its own bow and its own gap
        pw = min(r.uniform(0.15, 0.2), w / 2 - x)
        rows, vs = 12, []
        off = r.uniform(-0.007, 0.007)
        for j in range(rows + 1):
            y = h * j / rows
            for u, dw in ((x + 0.004, 0.0), (x + 0.008, 0.07), (x + pw - 0.008, 0.07), (x + pw - 0.004, 0.0)):
                vs.append(at(u, y, dw + off + bow(u, y)))
        manor.fab("plank", vs, [(4 * j + q, 4 * j + q + 1, 4 * j + q + 5, 4 * j + q + 4) for j in range(rows) for q in range(3)], oak, root, 30)
        x += pw
        if x < w / 2 - 0.05:
            seams.append(x)
    for y, tall in ((0.42, 0.17), (h * 0.52, 0.17), (h - 0.24, 0.17)):      # rails across, straps on them, bolts through both
        for s in (-1, 1):
            u0, u1 = (0.012, w / 2 - 0.03) if s > 0 else (-w / 2 + 0.03, -0.012)
            for name, m, t0, th, half in (("rail", oak, 0.066, 0.085, tall / 2), ("strap", iron, 0.15, 0.012, 0.032)):
                cols, vs = 8, []
                for j in range(cols + 1):
                    u = u0 + (u1 - u0) * j / cols
                    b = bow(u, y)
                    vs += [at(u, y - half, t0 + b), at(u, y - half, t0 + th + b), at(u, y + half, t0 + th + b), at(u, y + half, t0 + b)]
                fs = [(4 * j + q, 4 * j + (q + 1) % 4, 4 * j + 4 + (q + 1) % 4, 4 * j + 4 + q) for j in range(cols) for q in range(4)] + [(0, 1, 2, 3), (4 * cols + 3, 4 * cols + 2, 4 * cols + 1, 4 * cols)]
                manor.fab(name, vs, fs, m, root, 30)
            for j in range(6):
                u = u0 + (u1 - u0) * (j + 0.5) / 6
                kit.lathe(root, "bolt", [(0.017, 0), (0.016, 0.007), (0.008, 0.013), (0.0, 0.014)], iron, (0, 0, 0), 10)
                bpy.context.scene.collection.objects[-1].matrix_basis = Matrix.Translation((u, -(0.161 + bow(u, y)), y)) @ Matrix.Rotation(math.radians(90), 4, "X")
    bar = kit.soft(root, "bar", (0, h * 0.52 + 0.16, 0.27), (w + 0.1, 0.13, 0.12), oak, 0.012)      # the beam dropped across both leaves
    bar.rotation_euler[1] = math.radians(1.2)
    for s in (-1, 1):
        kit.soft(root, "bar_hook", (s * w * 0.32, h * 0.52 + 0.13, 0.27), (0.05, 0.24, 0.17), iron, 0.006)
    jet = {"manor": "falling", "bevel": 0.0}
    foam = builders.material({"color": [0.5, 0.53, 0.52], "rough": 0.7, "noise": 0.5, "noise_scale": 60.0, "bevel": 0.0})
    for _ in range(p.get("jets", 16)):
        u0, y0 = (0.0 if r.random() < 0.45 else r.choice(seams)) + r.uniform(-0.01, 0.01), r.uniform(0.62, h - 0.12)
        v, side, half = r.uniform(1.0, 3.4), r.gauss(0, 0.35), r.uniform(0.006, 0.026)
        tall = r.uniform(0.02, 0.2)
        z0 = 0.08 + bow(u0, y0)
        for strand in range(3):
            T = math.sqrt(2 * (y0 - level) / 9.81)
            k, vs = 14, []
            vv, ss, yy = v * r.uniform(0.85, 1.1), side + r.gauss(0, 0.12), y0 + tall * (strand - 1) / 2
            for j in range(k + 1):
                q = T * j / k
                wide = half * (0.5 + 1.3 * j / k)
                cx, cy, cz = u0 + ss * q, yy - 4.905 * q * q * (yy - level) / (y0 - level), z0 + vv * q
                vs += [at(cx - wide, max(level, cy), cz), at(cx + wide, max(level, cy + 0.004), cz)]
            manor.fab("jet", vs, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(k)], jet, root, 180)
        cx, cz = u0 + side * T, z0 + v * T
        for _ in range(16):      # where it lands: froth and drops thrown up
            a, d0 = r.uniform(0, 6.28), abs(r.gauss(0, 0.07))
            rad = r.uniform(0.002, 0.007)
            kit.lathe(root, "froth", [(0, -rad), (rad * 0.8, -rad * 0.5), (rad, 0), (rad * 0.8, rad * 0.5), (0, rad)], foam, (cx + d0 * math.cos(a), level + abs(r.gauss(0, 0.03)), cz + d0 * math.sin(a)), 6)


def bar_shadow(root, p, w, h, d):
    """The gate's own bars, which the game hangs, only as what they do to the light: never seen themselves."""
    iron = builders.material({"color": [0.02, 0.02, 0.02], "rough": 0.6, "bevel": 0.0})
    n = max(2, int(w / 0.15))
    for i in range(n + 1):
        kit.lathe(root, "bar", [(0.011, 0), (0.011, h)], iron, (-w / 2 + w * i / n, 0, 0), 8)
    for y in (0.35, h - 0.1):
        kit.soft(root, "bar_rail", (0, y, 0), (w, 0.04, 0.014), iron, 0.002)
    for o in bpy.data.objects:
        if o.parent is root:
            o.visible_camera = o.visible_glossy = o.visible_diffuse = False


PROPS = {"wine_bins": wine_bins, "brick_pier": brick_pier, "still": still, "lantern": lantern, "rowing_boat": rowing_boat, "bar_shadow": bar_shadow, "flood_door": flood_door,
         "oak_stair": oak_stair, "plinth": plinth, "hung_picture": hung_picture}
kit.PROPS.update(PROPS)
