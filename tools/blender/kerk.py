# damned_waters/tools/blender/kerk.py
# Purpose: a real Gothic church ("style": "kerk" in a RoomSpec): clustered sandstone piers and pointed arcades, stone vaults with ribs over the
# aisles, a wooden vault over the nave, tall windows with their tracery and leaded glass, a floor of gravestones under a skin of water.
# Reads the room's "manor" block, as manor.py does:
#   {"piers": [5, 15], "bay": 6.0, "south": 34.8, "door": [10.0, 1.8, 2.6], "dark": ["west2", ..], "broken": 0.35, "water": 0.006}
# And what belongs in it:
#   {"type": "koorhek", "size": [9.0, 3.5, 0.5]}          the brass choir screen, its gate standing open
#   {"type": "orgel", "size": [8.6, 16.0, 3.0]}           the great organ on its gallery, faces +z, its painted shutters open
#   {"type": "preekstoel", "size": [1.6, 5.4, 1.6]}       the pulpit on its stem, its stair and its sounding board
#   {"type": "balgen", "size": [4.8, 0.55, 1.7], "open": [24, 9, 17]}   the organ's bellows on a trestle, still moving
#   {"type": "kerkbank", "size": [4.4, 0.98, 0.5]}        an oak pew, faces +z
#   {"type": "veldbedden", "beds": [[x, z, yaw, state], ..]}   camp beds: "leeg" (blanket thrown back), "stil" (somebody under it), "kaal", "om" (on its side)
#   {"type": "registertafel", "size": [1.6, 0.76, 0.8]}   the shelter's desk, its register open at the last page
#   {"type": "rouwbord", "size": [1.1, 1.1, 0.06]}        a mourning board: a black lozenge with somebody's arms on it
#   {"type": "krabbel", "rows": 9, "size": [1.2, 2.0, 0]} one word in charcoal, over and over, on whatever it hangs against
#
# ELI5: a stone forest. The piers are trunks, the ribs are branches, and the one lamp outside is the moon coming in between them.
import math
import random

import bpy
import numpy as np
from mathutils import Matrix

import bloemen
import builders
import hero_props
import kit
import manor
import manor_mats
import street

M = builders.material
STONE, PALE = {"manor": "blokken"}, {"manor": "lime", "color": [0.5, 0.47, 0.4]}
BRASS = {"color": [0.5, 0.31, 0.09], "color2": [0.3, 0.17, 0.05], "rough": 0.24, "metal": 0.95, "noise": 0.7, "noise_scale": 5.0, "grime": 0.7, "silt": 0.5, "bevel": 0.0}
OAK = {"manor": "wood", "ph": "dark_wood", "tint": [0.55, 0.4, 0.28], "gloss": 0.35, "scale": 0.9, "bevel": 0.0}
GOLD = {"color": [0.62, 0.38, 0.08], "rough": 0.3, "metal": 0.95, "noise": 0.5, "grime": 0.7, "bevel": 0.0}
SPRING, AISLE = 7.5, 3.6                                     # where the arches start, how far the aisle vaults rise over that
WALL, TOP, HIGH = 17.0, 21.9, 12.4                           # the nave's wall plate, its vault's crown, the high windows' sills


# ── Surfaces ──────────────────────────────────────────────────────────────────────
def blokken(n, out, k):
    """Dressed sandstone: courses of blocks, no two the same colour, worn round, limewash still in the joints, the damp up its foot."""
    c = k.get("color", [0.37, 0.315, 0.235])
    t = n.node("ShaderNodeTexBrick", offset=0.5)
    sep, comb = n.node("ShaderNodeSeparateXYZ"), n.node("ShaderNodeCombineXYZ")
    n.nt.links.new(n.P, sep.inputs[0])
    n.nt.links.new(n.add(sep.outputs["X"], sep.outputs["Y"]), comb.inputs["X"])
    n.nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    n.nt.links.new(comb.outputs[0], t.inputs["Vector"])
    for a, v in (("Brick Width", 0.86), ("Row Height", 0.37), ("Mortar Size", 0.005), ("Mortar Smooth", 0.4), ("Scale", 1.0), ("Bias", 0.0)):
        t.inputs[a].default_value = v
    t.inputs["Color1"].default_value, t.inputs["Color2"].default_value, t.inputs["Mortar"].default_value = (0, 0, 0, 1), (1, 1, 1, 1), (0.5, 0.5, 0.5, 1)
    joint, one = t.outputs["Fac"], n.grey(t.outputs["Color"])
    lay = n.noise(3.0, 9.0, stretch=(1, 1, 3.0), rough=0.62)
    col = n.mix([v * 0.72 for v in c], [min(1.0, v * 1.22) for v in c], n.add(n.mul(one, 0.55), n.mul(lay, 0.45)))
    col = n.mix(col, (0.48, 0.45, 0.38), n.mul(n.ss(n.noise(1.7, 8.0, rough=0.7), 0.52, 0.66), 0.55))      # what's left of the whitewash
    col = n.mix(col, (0.16, 0.13, 0.095), n.mul(joint, 0.7))
    soot = n.ss(n.noise(0.7, 6.0, stretch=(1, 1, 0.3)), 0.48, 0.75)
    col = n.mix(col, (0.42, 0.37, 0.3), n.mul(soot, 0.6), "MULTIPLY")
    damp = n.mul(n.ss(n.add(n.z, n.mul(n.noise(1.4, 6.0), -1.6)), 1.1, -0.5), 0.8)
    col = n.mix(col, (0.36, 0.34, 0.24), damp, "MULTIPLY")
    f, wet = manor_mats._flood(), 0.0
    if f > 0:
        wet = n.flooded(f, 0.06, 0.05)
        col = n.mix(col, (0.45, 0.38, 0.28), wet, "MULTIPLY")
    pits = n.add(n.mul(n.noise(90.0, 5.0), 0.35), n.mul(n.noise(9.0, 7.0), 0.9))
    return n.shader(out, col, n.sub(0.8, n.mul(wet, 0.42)), n.bump(n.sub(pits, n.mul(joint, 0.9)), 0.5, 0.006), **{"Specular IOR Level": 0.4})


def zerk(n, out, k):
    """A gravestone in a church floor: bluestone, blue-black, four hundred years of soles on it."""
    c = k.get("color", [0.075, 0.08, 0.085])
    col = n.mix([v * 0.6 for v in c], [v * 1.5 for v in c], n.noise(1.3, 9.0, rough=0.65))
    fossil = n.ss(n.noise(60.0, 5.0), 0.62, 0.7)
    col = n.mix(col, [min(1, v * 3.2) for v in c], n.mul(fossil, 0.45))
    vein = n.ss(n.math("ABSOLUTE", n.sub(n.noise(0.9, 7.0), 0.5)), 0.006, 0.0)
    col = n.mix(col, (0.24, 0.235, 0.22), n.mul(vein, 0.5))
    worn = n.noise(4.0, 7.0)
    return n.shader(out, col, n.add(0.18, n.mul(worn, 0.4)), n.bump(n.add(n.mul(worn, 0.5), n.mul(n.noise(45.0, 6.0), 0.3)), 0.35, 0.005))


def glasinlood(n, out, k):
    """Leaded lights: small panes in lead, each set a hair crooked, some gone. Light goes through them; the lead stays black."""
    nt, s = n.nt, k.get("pane", 0.17)
    uv = n.uv(1 / s, 0.72 / s)
    sep = n.node("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs[0])
    a, b = n.add(sep.outputs["X"], sep.outputs["Y"]), n.sub(sep.outputs["X"], sep.outputs["Y"])
    fa, fb = n.math("FRACT", a), n.math("FRACT", b)
    lead = n.math("MAXIMUM", n.ss(n.math("ABSOLUTE", n.sub(fa, 0.5)), 0.452, 0.47), n.ss(n.math("ABSOLUTE", n.sub(fb, 0.5)), 0.452, 0.47))
    cell, wn = n.node("ShaderNodeCombineXYZ"), n.node("ShaderNodeTexWhiteNoise")
    nt.links.new(n.math("FLOOR", a), cell.inputs[0])
    nt.links.new(n.math("FLOOR", b), cell.inputs[1])
    cell.inputs[2].default_value = k.get("seed", 1.0)
    nt.links.new(cell.outputs[0], wn.inputs["Vector"])
    one = wn.outputs["Value"]
    gone = n.math("LESS_THAN", n.add(n.mul(one, 0.5), n.ss(n.noise(0.55, 3.0), 0.35, 0.65)), k.get("broken", 0.35))
    tr, gl, em, dk = (n.node("ShaderNodeBsdf" + q) if q != "Em" else n.node("ShaderNodeEmission") for q in ("Transparent", "Glossy", "Em", "Diffuse"))
    tint = n.mix((0.46, 0.6, 0.62), (0.78, 0.84, 0.76), one)
    n.put(tint, tr.inputs["Color"])
    gl.inputs["Roughness"].default_value = 0.08
    nt.links.new(n.bump(n.add(n.mul(one, 1.0), n.noise(7.0, 3.0)), 0.5, 0.02), gl.inputs["Normal"])
    dirt = n.add(0.35, n.mul(n.noise(1.1, 7.0, stretch=(1, 1, 0.3)), 1.1))
    n.put(n.mix((0.05, 0.1, 0.16), (0.12, 0.19, 0.24), one), em.inputs["Color"])
    n.put(n.mul(dirt, k.get("glow", 0.5)), em.inputs["Strength"])
    dk.inputs["Color"].default_value = (0.02, 0.02, 0.021, 1)
    clear = n.node("ShaderNodeBsdfTransparent")
    add, m0, m1, m2 = n.node("ShaderNodeAddShader"), n.node("ShaderNodeMixShader"), n.node("ShaderNodeMixShader"), n.node("ShaderNodeMixShader")
    m0.inputs[0].default_value = 0.1
    nt.links.new(tr.outputs[0], m0.inputs[1])
    nt.links.new(gl.outputs[0], m0.inputs[2])
    nt.links.new(m0.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(gone, m1.inputs[0])
    nt.links.new(add.outputs[0], m1.inputs[1])
    nt.links.new(clear.outputs[0], m1.inputs[2])
    nt.links.new(lead, m2.inputs[0])
    nt.links.new(m1.outputs[0], m2.inputs[1])
    nt.links.new(dk.outputs[0], m2.inputs[2])
    nt.links.new(m2.outputs[0], out.inputs["Surface"])
    return m2


for q in (blokken, zerk, glasinlood):
    manor_mats.RECIPES[q.__name__] = q
    manor_mats.WEAR[q.__name__] = {"bevel": 0.0, "grime": 0.0, "silt": 0.35 if q is not glasinlood else 0.0}


# ── Pointed arches ────────────────────────────────────────────────────────────────
def radius(a, rise):
    """Of the two arcs of a pointed arch, `a` half its width."""
    return (a * a + rise * rise) / (2 * a)


def pointed(a, R, sill, spring, inset=0.0, n=14):
    """(u, v) up one side of a pointed opening, over its head and down the other, `inset` inside its line (its arcs concentric)."""
    r, c = R - inset, R - a
    top = math.acos(max(-1.0, min(1.0, c / r)))
    half = [(c - r * math.cos(top * i / n), spring + r * math.sin(top * i / n)) for i in range(n + 1)]
    return [(-(a - inset), sill)] + half + [(-u, v) for u, v in reversed(half[:-1])] + [(a - inset, sill)]


def loft(at, cu, a, R, sill, spring, profile, m, name="dagkant", parent=None, n=14):
    """A moulding run round a pointed opening: [(inset, w)] from the wall's face to its back."""
    rows = [pointed(a, R, sill, spring, i, n) for i, _ in profile]
    k = len(rows[0])
    V = [at(cu + u, v, w) for row, (_, w) in zip(rows, profile) for u, v in row]
    F = [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(len(rows) - 1) for i in range(k - 1)]
    return manor.fab(name, V, F, m, parent, 30)


def pierced(at, u0, u1, v0, v1, holes, w, m, parent=None):
    """A flat wall face with pointed openings in it. holes: (cu, a, R, sill, spring, inset)."""
    V, F = [], []

    def quad(*p):
        F.append(tuple(range(len(V), len(V) + 4)))
        V.extend(at(u, v, w) for u, v in p)
    c = u0
    for cu, a, R, sill, spring, inset in sorted(holes):
        line = [(cu + u, v) for u, v in pointed(a, R, sill, spring, inset)][1:-1]
        lo, hi = line[0][0], line[-1][0]
        if lo > c:
            quad((c, v0), (lo, v0), (lo, v1), (c, v1))
        if sill > v0:
            quad((lo, v0), (hi, v0), (hi, sill), (lo, sill))
        for (a0, b0), (a1, b1) in zip(line, line[1:]):
            quad((a0, b0), (a1, b1), (a1, v1), (a0, v1))
        c = hi
    if c < u1:
        quad((c, v0), (u1, v0), (u1, v1), (c, v1))
    return kit.mesh("muurvlak", V, F, m, parent)


def staaf(at, pts, half, deep, w, m, name="staaf", parent=None):
    """A bar of tracery along (u, v) points, chamfered to an edge inside and out."""
    sec = [(-half, 0.0), (-half * 0.4, deep / 2), (half * 0.4, deep / 2), (half, 0.0), (half * 0.4, -deep / 2), (-half * 0.4, -deep / 2)]
    V, k, s = [], len(pts), len(sec)
    for i, (u, v) in enumerate(pts):
        (a, b), (c, d) = pts[max(0, i - 1)], pts[min(k - 1, i + 1)]
        L = math.hypot(c - a, d - b) or 1.0
        nu, nv = -(d - b) / L, (c - a) / L
        V += [at(u + nu * q, v + nv * q, w + z) for q, z in sec]
    return manor.fab(name, V, [(i * s + j, i * s + (j + 1) % s, (i + 1) * s + (j + 1) % s, (i + 1) * s + j) for i in range(k - 1) for j in range(s)], m, parent, 20)


def venster(at, cu, a, R, sill, spring, lights, stone, glass, deep=0.42):
    """A traceried window: a splayed, moulded reveal; mullions that branch at the springing and cross each other up to the arch."""
    loft(at, cu, a, R, sill, spring, [(-0.5, 0.0), (-0.47, 0.03), (-0.4, 0.03), (-0.37, -0.01), (-0.33, -0.05), (-0.06, -deep + 0.06), (-0.02, -deep + 0.09), (0.03, -deep + 0.05), (0.05, -deep), (0.05, -deep - 0.3)], stone)
    V = [at(cu - a - 0.5, sill, 0.03), at(cu + a + 0.5, sill, 0.03), at(cu + a, sill + 0.3, -deep), at(cu - a, sill + 0.3, -deep), at(cu - a - 0.5, sill - 0.16, 0.03), at(cu + a + 0.5, sill - 0.16, 0.03), at(cu - a - 0.5, sill - 0.2, 0.0), at(cu + a + 0.5, sill - 0.2, 0.0)]
    kit.mesh("waterdorpel", V, [(0, 1, 2, 3), (4, 5, 1, 0), (6, 7, 5, 4)], stone, None)
    c, w = R - a, -deep - 0.12
    inside = lambda u, v: v <= spring or (math.hypot(u - c, v - spring) < R and math.hypot(u + c, v - spring) < R)
    for i in range(1, lights):
        u0 = -a + 2 * a * i / lights
        staaf(at, [(cu + u0, sill + 0.25), (cu + u0, spring)], 0.065, 0.24, w, stone, "montant")
        for s in (-1, 1):                                    # (each half of it goes on up with the arch's own curve)
            pts = []
            for j in range(40):
                q = 0.045 * j
                u, v = u0 + s * (R - R * math.cos(q)), spring + R * math.sin(q)
                if not inside(u, v):
                    break
                pts.append((cu + u, v))
            if len(pts) > 1:
                staaf(at, pts, 0.055, 0.2, w, stone, "tracering")
    half = a / lights
    for i in range(lights):                                  # the pointed head of each light, a hand under the springing
        m, r = -a + half * (2 * i + 1), radius(half, half * 1.5)
        staaf(at, [(cu + m + u, v) for u, v in pointed(half, r, spring - half * 1.7, spring - half * 1.6)[1:-1]], 0.035, 0.12, w, stone, "kop")
    line = [(u, v) for u, v in pointed(a, R, sill + 0.2, spring)][1:-1]
    V, F = [], []
    for (a0, b0), (a1, b1) in zip(line, line[1:]):
        F.append(tuple(range(len(V), len(V) + 4)))
        V += [at(cu + a0, sill + 0.2, w), at(cu + a1, sill + 0.2, w), at(cu + a1, b1, w), at(cu + a0, b0, w)]
    kit.mesh("glas_in_lood", V, F, glass, None)
    bars, v = street.Acc(), sill + 1.0
    while v < spring + 0.3:                                  # the iron the lead is tied to
        bars.rod(at(cu - a, v, w + 0.03), at(cu + a, v, w + 0.03), 0.011, 0.011, 6)
        v += 0.82
    bars.build("brugstaven", M({"color": [0.03, 0.028, 0.026], "rough": 0.6, "metal": 0.6, "bevel": 0.0}), None)


# ── The shell ─────────────────────────────────────────────────────────────────────
def bundle(core, shafts, thick, reach, n=96, only=None):
    """The plan of a clustered pier: a round core with half-round shafts let into it, as a radius for each angle."""
    out = []
    for i in range(n):
        q, r = 2 * math.pi * i / n, core
        for k in range(shafts):
            d = q - 2 * math.pi * k / shafts
            s = reach * math.sin(d)
            t = thick * (1.0 if k % 2 == 0 else 0.72)
            if math.cos(d) > 0 and abs(s) < t:
                r = max(r, reach * math.cos(d) + math.sqrt(t * t - s * s))
        out.append((q, r))
    return out


def ring_loft(parent, name, rings, m, at=(0, 0, 0)):
    """Plans [(angle, radius)] stacked: [(plan, y, grow, scale)]."""
    k, V = len(rings[0][0]), []
    for plan, y, grow, scale in rings:
        V += [(at[0] + (r * scale + grow) * math.cos(q), at[1] + y, at[2] + (r * scale + grow) * math.sin(q)) for q, r in plan]
    F = [(j * k + (i + 1) % k, j * k + i, (j + 1) * k + i, (j + 1) * k + (i + 1) % k) for j in range(len(rings) - 1) for i in range(k)]
    return manor.fab(name, V, F, m, parent, 42)


def pijler(m):
    """One pier, floor to capital: a stepped eight-sided base, the bundle, a band of leaves gone to lumps, the slab the arches stand on."""
    plan = bundle(0.4, 8, 0.115, 0.42)
    eight = [(q, 0.52 / max(math.cos((q + math.pi / 8) % (math.pi / 4) - math.pi / 8), 0.1)) for q, _ in plan]
    leaf = [(q, r + 0.035 * abs(math.sin(q * 12)) + 0.012 * math.sin(q * 29)) for q, r in plan]
    return ring_loft(None, "pijler", [(eight, 0.0, 0.12, 1), (eight, 0.34, 0.12, 1), (eight, 0.38, 0.09, 1), (eight, 0.4, 0.04, 1), (eight, 0.86, 0.04, 1), (eight, 0.9, 0.06, 1), (eight, 0.95, 0.05, 1), (plan, 1.0, 0.05, 1), (plan, 1.04, 0.065, 1),
                                          (plan, 1.09, 0.02, 1), (plan, 1.12, 0.0, 1), (plan, 6.78, 0.0, 1), (plan, 6.8, 0.03, 1), (plan, 6.84, 0.04, 1), (plan, 6.87, 0.0, 1), (leaf, 6.95, 0.01, 1), (leaf, 7.1, 0.05, 1), (leaf, 7.22, 0.11, 1), (plan, 7.25, 0.06, 1),
                                          (eight, 7.27, 0.09, 1), (eight, 7.33, 0.13, 1), (eight, 7.42, 0.13, 1), (eight, 7.5, 0.05, 1)], m)


def copy_of(ob, x, z, y=0.0, yaw=0.0):
    c = ob.copy()
    bpy.context.scene.collection.objects.link(c)
    c.location, c.rotation_euler = builders.g2b((x, y, z)), (0, 0, math.radians(yaw))
    return c


def crossed(x0, x1, z0, z1, web, stone):
    """One bay of stone vault: two pointed tunnels through each other, ribs where they meet, a boss where the ribs do."""
    n, ax, az = 24, (x1 - x0) / 2, (z1 - z0) / 2
    R = radius(1.0, AISLE / 2.6)
    f = lambda s: (math.sqrt(max(0.0, R * R - (abs(s) + R - 1.0) ** 2))) * 2.6
    P = lambda i: -1 + 2 * i / n
    V = [(x0 + ax * (1 + P(i)), SPRING + max(f(P(i)), f(P(j))), z0 + az * (1 + P(j))) for j in range(n + 1) for i in range(n + 1)]
    F = []
    for j in range(n):
        for i in range(n):
            a, b, c, d = j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i
            F += [(a, b, c), (a, c, d)] if i == j else [(a, b, d), (b, c, d)] if i + j == n - 1 else [(a, b, c, d)]
    manor.fab("gewelf", V, F, web, None, 24)
    for s in (-1, 1):
        pts = [(x0 + ax * (1 + q), SPRING + f(q) - 0.05, z0 + az * (1 + s * q)) for q in (-1 + 2 * i / 28 for i in range(29))]
        manor.tube(pts, 0.085, stone, 10, "rib")
    kit.lathe(None, "sluitsteen", [(0.0, -0.17), (0.12, -0.16), (0.2, -0.1), (0.24, -0.02), (0.2, 0.05)], stone, ((x0 + x1) / 2, SPRING + f(0) - 0.02, (z0 + z1) / 2), 20)
    for z in (z0, z1):                                       # the arch across the aisle at each end of it
        manor.tube([(x0 + ax * (1 + q), SPRING + f(q) - 0.06, z) for q in (-1 + 2 * i / 28 for i in range(29))], 0.15, stone, 12, "gordelboog")


def houten_gewelf(x0, x1, z0, z1, m, dark):
    """The nave's roof: a boat turned over, boards the whole length of it on oak ribs, tie beams across from pier to pier."""
    mid, a, rise = (x0 + x1) / 2, (x1 - x0) / 2, TOP - WALL
    R, r = radius(a, rise), random.Random(5)
    top, c = math.acos((R - a) / R), R - a
    at = lambda q, s, o=0.0: (mid + s * (-c + (R + o) * math.cos(q)), WALL + (R + o) * math.sin(q))
    n, V, F = 15, [], []
    for s in (-1, 1):
        for i in range(n):                                   # (each board in three lengths, their ends not in line)
            q0, q1 = top * i / n + 0.0016, top * (i + 1) / n - 0.0016
            cuts = sorted([z0, z1] + [z0 + (z1 - z0) * (t + r.uniform(-0.1, 0.1)) for t in (0.33, 0.66)])
            for a0, a1 in zip(cuts, cuts[1:]):
                o, b = r.uniform(-0.012, 0.012), len(V)
                V += [(*at(q, s, w + o), z) for q in (q0, q1) for w in (0.0, 0.03) for z in (a0 + 0.004, a1 - 0.004)]
                F += [tuple(b + i for i in g) for g in ((0, 1, 5, 4), (0, 1, 3, 2), (4, 5, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5))]
    ob = manor.fab("gewelfdelen", V, F, m, None, 15)
    for poly in ob.data.polygons:                            # (the grain along the boards)
        for li in poly.loop_indices:
            v = V[ob.data.loops[li].vertex_index]
            ob.data.uv_layers[0].data[li].uv = (v[2], v[1] * 1.0 + v[0] * 0.5)
    kit.mesh("dakbeschot", [(*at(top * i / 12, s, 0.12), z) for s in (-1, 1) for i in range(13) for z in (z0, z1)], [(b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2) for b in (0, 26) for i in range(12)], dark, None)
    k = int(round((z1 - z0) / 3.0))
    for j in range(k + 1):
        z = z0 + (z1 - z0) * j / k
        half = [at(top * i / 14, 1, -0.05) for i in range(15)]
        manor.tube([(x, y, z) for x, y in half] + [(2 * mid - x, y, z) for x, y in reversed(half[:-1])], 0.085 if j % 2 else 0.13, m, 8, "spant")


def zerken(spec, stone, r):
    """The floor: gravestones laid head to foot in rows, no two as wide, some sunk, some with what they say still to be read."""
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    sets = [([], []) for _ in stone]
    z = z0 - 0.2
    while z < z1 + 0.2:
        deep, x = r.uniform(1.75, 2.15), x0 - 0.2 - r.uniform(0, 0.6)
        while x < x1 + 0.2:
            w = r.choice((0.62, 0.86, 0.95, 1.05, 1.2))
            for za, zb in ([(z, z + deep)] if r.random() < 0.72 else [(z, z + deep * 0.48), (z + deep * 0.48, z + deep)]):
                V, F = sets[r.randrange(len(sets))]
                b, dy, tx, tz = len(V), r.gauss(0, 0.0022), r.gauss(0, 0.0012), r.gauss(0, 0.0012)
                for inset, y in ((0.003, -0.02), (0.004, -0.004), (0.009, 0.0)):
                    V += [(xx, y + dy + tx * sx + tz * sz - 0.0015, zz) for sx, sz, xx, zz in ((-1, -1, x + inset, za + inset), (1, -1, x + w - inset, za + inset), (1, 1, x + w - inset, zb - inset), (-1, 1, x + inset, zb - inset))]
                F += [(b + 8, b + 9, b + 10, b + 11)] + [(b + 4 * j + i, b + 4 * j + (i + 1) % 4, b + 4 * j + 4 + (i + 1) % 4, b + 4 * j + 4 + i) for j in (0, 1) for i in range(4)]
            x += w
        z += deep
    for (V, F), m in zip(sets, stone):
        manor.fab("zerken", V, F, m, None, 20)
    builders.box_aabb("bed", (x0 - 0.2, -0.3, z0 - 0.2), (x1 + 0.2, -0.021, z1 + 0.2), M({"color": [0.03, 0.028, 0.024], "rough": 0.9, "bevel": 0.0}))


def shell(spec):
    cfg, r = spec.get("manor", {}), random.Random(spec["id"])
    (x0, z0), (x1, z1) = spec["bounds"]["min"], spec["bounds"]["max"]
    px, bay, south = cfg.get("piers", [5.0, 15.0]), cfg.get("bay", 6.0), cfg.get("south", z1)
    street_built = any(c.name.startswith("room_") and c.name != "room_" + spec["id"] for c in bpy.data.collections)
    t = 0.3 if street_built else 0.95                        # (drawn from the square, the walls keep inside the building that stands there)
    stone, lime, glass = M(STONE), M(PALE), lambda i: M({"manor": "glasinlood", "seed": float(i), "broken": cfg.get("broken", 0.35), "glow": cfg.get("glow", 0.5)})
    zs = [z0 + bay * i for i in range(int(round((z1 - z0) / bay)) + 1)]
    pier, plan = pijler(stone), bundle(0.4, 8, 0.115, 0.42)
    pier.location = builders.g2b((px[0], 0, zs[1]))
    for x in px:
        for z in zs[1:-1]:
            if (x, z) != (px[0], zs[1]):
                copy_of(pier, x, z)
        for z in (zs[0] + 0.12, south - 0.1):                # (half of one against each end wall)
            copy_of(pier, x, z)
    # the arcades: the arches, the wall they carry, the high windows
    a, R = 2.38, radius(2.38, 3.15)
    ah, Rh = 1.2, radius(1.2, 2.1)
    arch = [(-0.36, 0.43), (-0.33, 0.46), (-0.25, 0.46), (-0.22, 0.43), (-0.2, 0.36), (-0.14, 0.34), (-0.1, 0.37), (-0.06, 0.34), (-0.04, 0.26), (0.02, 0.22), (0.05, 0.17), (0.02, 0.12), (0.0, 0.08)]
    arch += [(i, -w) for i, w in reversed(arch)]
    for x, s in zip(px, (1, -1)):                            # (s: toward the nave)
        at = lambda u, v, w, x=x, s=s: (x + s * w, v, u)
        mids = [(p + q) / 2 for p, q in zip(zs, zs[1:])]
        for m in mids:
            loft(at, m, a, R, SPRING - 0.1, SPRING, arch, stone, "scheiboog")
            venster(at, m, ah, Rh, HIGH, 14.2, 3, stone, glass(m), 0.2)
        holes = [(m, a, R, SPRING - 0.1, SPRING, -0.36) for m in mids]
        pierced(at, zs[0], zs[-1], SPRING - 0.1, 11.2, holes, 0.43, lime)
        pierced(at, zs[0], zs[-1], SPRING - 0.1, 11.2, holes, -0.43, lime)
        pierced(at, zs[0], zs[-1], 11.2, WALL, [(m, ah, Rh, HIGH, 14.2, -0.5) for m in mids], 0.43, lime)
        for v, p in ((11.05, [(0.43, 0.0), (0.55, 0.06), (0.57, 0.14), (0.5, 0.2), (0.43, 0.24)]), (WALL - 0.22, [(0.43, 0.0), (0.5, 0.04), (0.56, 0.12), (0.62, 0.2), (0.62, 0.3), (0.43, 0.32)])):
            manor.run(at, zs[0], zs[-1], v, p, stone, "waterlijst")
        for z in zs[1:-1]:                                   # the shafts up the wall, and the oak corbel each tie beam stands on
            for dz, q in ((-0.17, 0.075), (0.0, 0.11), (0.17, 0.075)):
                manor.tube([(x + s * (0.44 + (0.05 if dz == 0 else 0)), 7.5, z + dz), (x + s * (0.44 + (0.05 if dz == 0 else 0)), 15.6, z + dz)], q, stone, 14, "schalk")
            ring_loft(None, "schalkkapiteel", [(plan, 0.0, 0.0, 0.5), (plan, 0.06, 0.04, 0.5), (plan, 0.3, 0.1, 0.5), (plan, 0.36, 0.14, 0.5), (plan, 0.44, 0.14, 0.5), (plan, 0.44, -0.2, 0.5)], stone, (x + s * 0.44, 15.55, z))
    oak = M({"manor": "wood", "ph": "dark_wood", "tint": [0.5, 0.36, 0.25], "gloss": 0.15, "scale": 1.0, "bevel": 0.0})
    houten_gewelf(px[0] + 0.43, px[1] - 0.43, zs[0], zs[-1], oak, M({"color": [0.012, 0.01, 0.008], "rough": 0.9, "bevel": 0.0}))
    for z in zs[1:-1]:
        kit.soft(None, "trekbalk", ((px[0] + px[1]) / 2, WALL + 0.02, z), (px[1] - px[0] - 0.8, 0.36, 0.3), oak, 0.03, 3)
        for x, s in zip(px, (1, -1)):
            manor.tube([(x + s * (0.5 + 1.5 * q * q), 16.0 + 0.9 * math.sqrt(q), z) for q in (0.0, 0.1, 0.25, 0.45, 0.7, 1.0)], 0.1, oak, 8, "korbeel")
    # the aisles
    dark, aw, Rw = set(cfg.get("dark", ())), 1.55, radius(1.55, 2.75)
    for side, x, s in (("west", x0, 1), ("east", x1, -1)):
        at = lambda u, v, w, x=x, s=s: (x + s * w, v, u)
        holes = []
        for i, (p, q) in enumerate(zip(zs, zs[1:])):
            m = (p + q) / 2
            if q > south + 0.01:
                m = (p + south) / 2 - 0.1
            crossed(min(x, px[0] if s > 0 else px[1]), max(x, px[0] if s > 0 else px[1]), p, q, lime, stone)
            if side + str(i) in dark:
                continue
            holes.append((m, aw, Rw, 3.5, 7.6, -0.5))
            venster(at, m, aw, Rw, 3.5, 7.6, 3, stone, glass(10 * i + (s > 0)), 0.45 if t > 0.5 else 0.2)
        pierced(at, zs[0], zs[-1], 0.0, 11.6, holes, 0.0, lime)
        if t > 0.5:
            pierced(at, zs[0], zs[-1], 0.0, 12.0, [(u, b, Q, k, v, 0.05) for u, b, Q, k, v, _ in holes], -0.75, lime)
        manor.run(at, zs[0], zs[-1], 0.0, [(0.0, 0.0), (0.09, 0.0), (0.09, 0.42), (0.05, 0.5), (0.0, 0.52)], stone, "plint")
        manor.run(at, zs[0], zs[-1], 3.02, [(0.0, 0.0), (0.07, 0.03), (0.1, 0.1), (0.06, 0.16), (0.0, 0.2)], stone, "waterlijst")
        for z in [zs[0] + 0.12, *zs[1:-1], south - 0.1]:
            for dz, q in ((-0.18, 0.08), (0.0, 0.13), (0.18, 0.08)):
                kit.lathe(None, "muurschalk", [(q + 0.07, 0.0), (q + 0.07, 0.5), (q + 0.03, 0.56), (q, 0.6), (q, 6.9), (q + 0.02, 6.93), (q + 0.02, 6.98), (q, 7.0), (q + 0.06, 7.25), (q + 0.09, 7.3), (q + 0.09, 7.5)], stone, (x + s * 0.1, 0, z + dz), 20)
    # the end walls: the organ stands against the north one; the south one is the front, seen from inside
    north, _ = manor.wall_at(spec, "north")
    pierced(north, x0, x1, 0.0, 11.6, [], 0.0, lime)
    pierced(north, px[0], px[1], 11.6, TOP + 0.2, [], 0.0, lime)
    front = lambda u, v, w: (u, v, south - w)
    du, dw, dh = cfg.get("door", [10.0, 1.8, 2.6])
    big = (10.0, 3.0, radius(3.0, 4.6), 6.4, 11.4, -0.5)
    for a0, a1, b0, b1 in ((x0, du - dw / 2, 0.0, dh), (du + dw / 2, x1, 0.0, dh), (x0, x1, dh, 6.0)):
        manor.slab(front, a0, a1, b0, b1, -(z1 - south) + 0.12, 0.0, lime, "voormuur")
    pierced(front, x0, x1, 6.0, TOP + 0.2, [big], 0.0, lime)
    venster(front, *big[:5], 5, stone, glass(77), 0.45)
    portal(front, du, dw, dh, stone)
    zerken(spec, [M({"manor": "zerk", "color": c}) for c in ([0.075, 0.08, 0.085], [0.05, 0.054, 0.06], [0.11, 0.108, 0.1], [0.085, 0.078, 0.066])], r)
    letters(cfg.get("graves", ()))
    manor.film(spec, cfg)


def portal(at, u, w, h, stone):
    """Round the way out, from inside: a deep stone arch over a flat lintel."""
    for s in (-1, 1):
        a, b = sorted((u + s * (w / 2 - 0.0), u + s * (w / 2 + 0.34)))
        manor.slab(at, a, b, 0.0, h, 0.0, 0.13, stone, "stijl")
        for k in (0.1, 0.26):
            x, y, z = at(u + s * (w / 2 + k), 0, 0.15)
            kit.lathe(None, "zuiltje", [(0.11, 0.0), (0.11, 0.3), (0.075, 0.36), (0.055, 0.4), (0.055, h - 0.34), (0.07, h - 0.3), (0.06, h - 0.26), (0.11, h - 0.06), (0.12, h)], stone, (x, y, z), 18)
    manor.slab(at, u - w / 2 - 0.42, u + w / 2 + 0.42, h, h + 0.34, 0.0, 0.2, stone, "bovendorpel")
    a = w / 2 + 0.3
    loft(at, u, a, radius(a, 1.7), h + 0.34, h + 0.42, [(-0.3, 0.0), (-0.28, 0.12), (-0.2, 0.18), (-0.13, 0.12), (-0.08, 0.16), (0.0, 0.1), (0.05, 0.03)], stone, "archivolt")


GRAF = (("HIER LEYT BEGRAVEN", "JAN CLAESZ. SCHIPPER", "ENDE SYN HUYSVROU", "OBIIT 1651"), ("GRIETGE PIETERS", "OUT 34 JAER", "ENDE HAER KINT", "1664"), ("RUST PLAETS", "DER ERVEN", "VAN DER WAEL"), ("N\u00b0 218",))


def letters(graves):
    """What some of the stones say: [x, z, yaw, which]."""
    cut = M({"color": [0.012, 0.012, 0.013], "rough": 0.8, "bevel": 0.0})
    for x, z, yaw, which in graves:
        e = builders.empty_at("opschrift", (0, 0, 0), 0)
        e.location, e.rotation_euler = builders.g2b((x, 0.004, z)), (math.radians(-90), 0, math.radians(yaw))
        for i, line in enumerate(GRAF[which % len(GRAF)]):
            street.text(e, line, (0, 0.5 - 0.17 * i, 0), 0.085, cut, "DejaVuSerif-Bold.ttf", 0.0006)


# ── What stands in it ─────────────────────────────────────────────────────────────
def baluster(h):
    """A turned brass baluster's outline, `h` high: bulbs, rings, a waist."""
    q = [(0.0, 0.0), (0.03, 0.0), (0.03, 0.03), (0.018, 0.045), (0.014, 0.07), (0.022, 0.12), (0.03, 0.19), (0.026, 0.26), (0.013, 0.33), (0.019, 0.345), (0.013, 0.36), (0.016, 0.49), (0.022, 0.5), (0.016, 0.51)]
    return [(r, y * h) for r, y in q] + [(r, (1 - y) * h) for r, y in reversed(q[:-1])]


def koorhek(root, p, w, h, d):
    brass, marble = M(BRASS), M({"manor": "marble", "color": [0.045, 0.042, 0.042], "vein": [0.4, 0.36, 0.3], "veins": 0.4, "rough": 0.12})
    white, gate, base, head = M({"manor": "marble", "color": [0.5, 0.47, 0.41], "vein": [0.2, 0.18, 0.17], "rough": 0.2}), p.get("gate", 2.2), 0.95, h - 0.42
    one = kit.lathe(root, "spijl", baluster(head - base), brass, (0, -50, 0), 16)
    post = [(0.0, 0.0), (0.12, 0.0), (0.12, 0.08), (0.085, 0.12), (0.1, 0.16), (0.075, 0.22), (0.07, 1.0), (0.062, head - base - 0.24), (0.08, head - base - 0.2), (0.065, head - base - 0.17), (0.1, head - base - 0.05), (0.11, head - base), (0.0, head - base)]

    def put(parent, x, y, z):
        c = one.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent, c.location = parent, builders.g2b((x, y + 50, z))
    for s in (-1, 1):
        a, b = sorted((s * gate / 2, s * w / 2))
        kit.soft(root, "borstwering", ((a + b) / 2, base / 2, 0), (b - a, base, d * 0.6), marble, 0.012, 2)
        kit.soft(root, "plint", ((a + b) / 2, 0.09, 0), (b - a, 0.18, d * 0.8), white, 0.02, 3)
        kit.soft(root, "dek", ((a + b) / 2, base, 0), (b - a, 0.08, d * 0.8), white, 0.02, 3)
        n = max(2, int(round((b - a) / 1.15)))
        for i in range(n):                                   # cushion panels in the marble
            u = a + (b - a) * (i + 0.5) / n
            kit.soft(root, "paneel", (u, base / 2 + 0.06, d * 0.3), ((b - a) / n - 0.24, 0.5, 0.05), white, 0.022, 3)
        for i in range(n + 1):
            kit.lathe(root, "zuil", post, brass, (a + (b - a) * i / n, base + 0.04, 0), 26)
        k = int((b - a) / 0.135)
        for i in range(k):
            put(root, a + (b - a) * (i + 0.5) / k, base + 0.04, 0)
    at = lambda u, v, q: (u, v, q)
    for s in (-1, 1):                                        # the entablature, front and back
        manor.run(lambda u, v, q, s=s: (u, v, s * q), -w / 2, w / 2, head, [(0.0, 0.0), (0.1, 0.0), (0.11, 0.05), (0.09, 0.07), (0.09, 0.2), (0.12, 0.24), (0.17, 0.3), (0.18, 0.36), (0.0, 0.37)], brass, "fries")
    kit.soft(root, "kern", (0, head + 0.18, 0), (w, 0.34, 0.16), brass, 0.004, 1)
    for i in range(int(w / 0.42)):                           # the cresting
        u = -w / 2 + 0.21 + 0.42 * i
        manor.tube([(u + 0.17 * math.cos(q), h - 0.05 + 0.26 * math.sin(q), 0) for q in (math.pi * j / 10 for j in range(11))], 0.013, brass, 8, "kam").parent = root
        kit.lathe(root, "bol", [(0.0, 0.0), (0.02, 0.01), (0.032, 0.04), (0.02, 0.07), (0.008, 0.09), (0.0, 0.14)], brass, (u, h + 0.2, 0), 14)
    fan = [(0.62 * math.cos(q), 0.62 * math.sin(q)) for q in (math.pi * j / 20 for j in range(21))]
    manor.tube([(x, h - 0.05 + y, 0) for x, y in fan], 0.03, brass, 10, "waaier").parent = root
    for x, y in fan[1::2]:
        manor.tube([(0, h, 0), (x, h - 0.05 + y, 0)], 0.012, brass, 6, "straal").parent = root
    for s, deg in ((-1, p.get("open", [74, 58])[0]), (1, p.get("open", [74, 58])[1])):     # the gate's two leaves, let go
        e = builders.empty_at("hekdeur", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((s * gate / 2, 0, 0)), (0, 0, math.radians(deg * s))
        g = gate / 2 - 0.03
        kit.soft(e, "vulling", (-s * g / 2, 0.55, 0), (g, 0.82, 0.05), brass, 0.01, 2)
        for y in (0.12, 0.98, head - 0.06):
            kit.soft(e, "regel", (-s * g / 2, y, 0), (g, 0.07, 0.06), brass, 0.012, 3)
        for x in (0.03, g - 0.03):
            kit.soft(e, "stijl", (-s * x, head / 2, 0), (0.06, head - 0.05, 0.06), brass, 0.012, 3)
        for i in range(6):
            q = kit.lathe(e, "spijl", baluster(head - 1.12), brass, (-s * (g * (i + 0.7) / 6.4), 1.02, 0), 14)


def orgel(root, p, w, h, d):
    """The great organ. The gallery on its marble columns; the case in three towers with the flats between; the shutters thrown open."""
    oak, gold, tin = M(OAK), M(GOLD), M({"color": [0.5, 0.5, 0.47], "color2": [0.3, 0.3, 0.29], "rough": 0.27, "metal": 0.95, "noise": 0.7, "noise_scale": 3.0, "grime": 0.7, "bevel": 0.0})
    dark, marble = M({"color": [0.008, 0.007, 0.006], "rough": 0.8, "bevel": 0.0}), M({"manor": "marble", "color": [0.33, 0.12, 0.08], "vein": [0.5, 0.42, 0.34], "rough": 0.14})
    white, y0 = M({"manor": "marble", "color": [0.52, 0.49, 0.43], "rough": 0.25}), 5.0
    at = lambda u, v, q: (u, v, q)
    for x in (-w / 2 + 0.5, -1.9, 1.9, w / 2 - 0.5):          # the columns
        kit.lathe(root, "zuil", [(0.0, 0.0), (0.36, 0.0), (0.36, 0.14), (0.31, 0.18), (0.33, 0.24), (0.27, 0.3), (0.225, 0.34), (0.23, 1.6), (0.195, y0 - 0.95), (0.22, y0 - 0.92), (0.195, y0 - 0.88), (0.3, y0 - 0.56), (0.32, y0 - 0.5), (0.32, y0 - 0.42), (0.0, y0 - 0.42)], marble, (x, 0, d - 0.35), 40)
        kit.lathe(root, "kapiteel", [(0.21, y0 - 0.9), (0.26, y0 - 0.8), (0.24, y0 - 0.74), (0.33, y0 - 0.6), (0.36, y0 - 0.5), (0.36, y0 - 0.41)], white, (x, 0, d - 0.35), 32)
        kit.lathe(root, "basement", [(0.37, 0.0), (0.37, 0.15), (0.32, 0.19), (0.34, 0.25), (0.26, 0.31)], white, (x, 0, d - 0.35), 32)
    kit.soft(root, "balkon", (0, y0 - 0.2, d / 2), (w, 0.42, d), oak, 0.01, 2)
    manor.run(lambda u, v, q: (u, v, d + q), -w / 2, w / 2, y0 - 0.42, [(0.0, 0.0), (0.05, 0.0), (0.07, 0.08), (0.05, 0.12), (0.05, 0.3), (0.12, 0.36), (0.16, 0.42), (0.16, 0.48), (0.0, 0.5)], oak, "kroonlijst", root)
    n = 9
    for i in range(n):                                       # the gallery's front, panelled, a gilt rose in each
        u = -w / 2 + w * (i + 0.5) / n
        manor.rings(lambda a, b, q: (a, b, d + q), u - w / n / 2, u + w / n / 2, y0 + 0.08, y0 + 1.02, [(0.0, 0.0), (0.05, 0.03), (0.09, 0.03), (0.12, 0.0), (0.15, -0.015), (0.2, 0.02)], oak, "balkonpaneel", root)
        kit.lathe(root, "roos", [(0.0, 0.05), (0.05, 0.045), (0.09, 0.02), (0.1, 0.0)], gold, (0, 0, 0), 12).matrix_basis = Matrix.Translation(builders.g2b((u, y0 + 0.55, d + 0.02))) @ Matrix.Rotation(math.radians(90), 4, "X")
    kit.soft(root, "leuning", (0, y0 + 1.06, d), (w + 0.06, 0.09, 0.2), oak, 0.02, 3)
    for s in (-1, 1):
        kit.soft(root, "zijkant", (s * (w / 2 - 0.03), y0 + 0.5, d / 2), (0.06, 1.05, d), oak, 0.008, 2)
    # the case
    z0, front = 0.15, 1.35
    foot, top = y0 + 2.5, h
    kit.soft(root, "onderkas", (0, (y0 + foot) / 2, (z0 + front) / 2), (4.6, foot - y0, front - z0), oak, 0.01, 2)
    for i in range(4):
        manor.rings(lambda a, b, q: (a, b, front + q), -2.2 + 1.1 * i, -1.1 + 1.1 * i, y0 + 1.1, foot - 0.1, [(0.03, 0.0), (0.08, 0.03), (0.12, 0.03), (0.15, 0.0)], oak, "kaspaneel", root)
    wide = 3.45
    kit.soft(root, "bovenkas", (0, (foot + 0.3 + top - 1.6) / 2, z0 + 0.3), (2 * wide, top - 1.9 - foot, 0.6), dark, 0.004, 1)
    for s in (-1, 1):                                        # the case swells out over its foot
        manor.fab("consool", [(s * (2.3 + 1.15 * q * q), foot - 0.9 + 1.2 * q, z) for q in (i / 8 for i in range(9)) for z in (z0, front)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(8)], oak, root, 60)
    manor.run(lambda u, v, q: (u, v, front - 0.1 + q), -wide, wide, foot, [(0.0, 0.0), (0.05, 0.0), (0.09, 0.08), (0.09, 0.2), (0.16, 0.26), (0.16, 0.32), (0.0, 0.34)], oak, "lijst", root)
    base = foot + 0.34
    pipes, mouths, lips = street.Acc(), street.Acc(), street.Acc()

    def pijp(x, z, r, foot_h, body, y=base):
        pipes.rod((x, y, z), (x, y + foot_h, z), r * 0.25, r, 16)
        pipes.rod((x, y + foot_h, z), (x, y + foot_h + body, z), r, r, 16)
        mouths.box((x - r * 0.62, y + foot_h + r * 0.1, z + r * 0.72), (x + r * 0.62, y + foot_h + r * 0.62, z + r * 1.012))
        for v in (0.0, 0.62):
            lips.box((x - r * 0.7, y + foot_h + r * (v - 0.02), z + r * 0.7), (x + r * 0.7, y + foot_h + r * (v + 0.1), z + r * 1.05))
    for cx, R, high, count, r in ((0.0, 0.78, 4.9, 7, 0.155), (-2.72, 0.66, 4.2, 7, 0.13), (2.72, 0.66, 4.2, 7, 0.13)):       # three round towers
        for i in range(count):
            q = math.pi * (i + 0.5) / count
            mid = 1 - abs(i - (count - 1) / 2) / count
            pijp(cx - R * 0.86 * math.cos(q), front - 0.3 + R * 0.86 * math.sin(q), r, 0.45 + 0.4 * mid, high - 1.25)
        for y, prof in ((base - 0.32, [(0.0, 0.0), (R - 0.3, 0.0), (R - 0.12, 0.1), (R + 0.02, 0.2), (R + 0.06, 0.26), (R + 0.06, 0.33), (0.0, 0.33)]), (base + high - 0.55, [(R - 0.02, 0.0), (R + 0.02, 0.05), (R + 0.02, 0.3), (R + 0.1, 0.4), (R + 0.17, 0.5), (R + 0.17, 0.58), (0.0, 0.6)])):
            kit.lathe(root, "torenlijst", prof, oak, (cx, y, front - 0.3), 40)
        kit.lathe(root, "torenvoet", [(0.0, -0.85), (0.05, -0.82), (0.1, -0.7), (0.06, -0.62), (0.2, -0.45), (R * 0.6, -0.2), (R - 0.1, 0.0)], oak, (cx, base - 0.32, front - 0.3), 32)
        for i in range(count):                               # gilt carving hung across the pipes' tops
            q = math.pi * (i + 0.5) / count
            c = (cx - R * math.cos(q), base + high - 0.62, front - 0.3 + R * math.sin(q))
            manor.tube([(c[0] + 0.13 * math.cos(t) * math.sin(q), c[1] - 0.16 * math.sin(t), c[2] + 0.13 * math.cos(t) * math.cos(q)) for t in (math.pi * j / 8 for j in range(9))], [0.03, 0.022, 0.02, 0.026, 0.034, 0.026, 0.02, 0.022, 0.03], gold, 8, "lofwerk").parent = root
        kit.lathe(root, "bekroning", [(0.34, 0.0), (0.3, 0.1), (0.14, 0.16), (0.1, 0.3), (0.2, 0.46), (0.22, 0.6), (0.12, 0.76), (0.05, 0.82), (0.07, 0.9), (0.0, 1.05)], gold, (cx, base + high + 0.05, front - 0.3), 28)
    for s in (-1, 1):                                        # the flats between, in two storeys
        a, b = 0.82, 2.04
        for tier, (y, tall) in enumerate(((base, 1.9), (base + 2.2, 1.7))):
            for i in range(9):
                t = i / 8
                pijp(s * (a + 0.07 + (b - a - 0.14) * t), front - 0.24, 0.062, 0.25 + 0.3 * (t if tier else 1 - t), tall - 0.75, y)
            kit.soft(root, "tussenlijst", (s * (a + b) / 2, y + tall + 0.13, front - 0.25), (b - a + 0.1, 0.24, 0.34), oak, 0.02, 3)
            manor.tube([(s * (a + (b - a) * q), y + tall - 0.02 - 0.2 * math.sin(math.pi * 3 * q) ** 2, front - 0.13) for q in (j / 30 for j in range(31))], 0.024, gold, 8, "slinger").parent = root
        manor.tube([(s * (a + (b - a) * q), base + 4.35 + 0.55 * (1 - q) ** 2 + 0.12 * math.sin(6 * q), front - 0.25) for q in (j / 16 for j in range(17))], [0.09 - 0.05 * j / 16 for j in range(17)], gold, 10, "voluut").parent = root
        # the shutter on that side: canvas on a frame, a storm painted on it
        e = builders.empty_at("luik", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((s * (wide + 0.05), 0, front - 0.2)), (0, 0, math.radians(-s * p.get("shut", 38)))
        lw, lo, hi = 2.35, base - 0.1, base + 4.4
        f = (lambda u, v, q: (u, v, q)) if s > 0 else (lambda u, v, q: (u - lw, v, q))
        manor.rings(f, 0.0, lw, lo, hi, [(0.0, -0.05), (0.0, 0.03), (0.04, 0.05), (0.1, 0.05), (0.13, 0.02)], gold, "luik", e, cap_mat=dict({"manor": "picture", "image": p.get("pictures", ["storm_galilee", "dike_breach"])[s > 0]}, bevel=0.0))
        kit.soft(e, "rug", (s * lw / 2, (lo + hi) / 2, -0.06), (lw, hi - lo, 0.02), oak, 0.004, 1)
    pipes.build("pijpen", tin, root).data.set_sharp_from_angle(angle=math.radians(40))
    mouths.build("monden", dark, root, False)
    lips.build("labia", gold, root, False)


def preekstoel(root, p, w, h, d):
    """The pulpit: six oak sides on a turned stem, a stair up behind it, its sounding board hung over it like a lid."""
    oak, brass = M(OAK), M(BRASS)
    six = lambda R, y: [(R * math.cos(math.pi * (i + 0.5) / 3), y, R * math.sin(math.pi * (i + 0.5) / 3)) for i in range(6)]

    def stack(name, rows, m=oak):
        V = [q for R, y in rows for q in six(R, y)]
        return manor.fab(name, V, [(j * 6 + (i + 1) % 6, j * 6 + i, j * 6 + 6 + i, j * 6 + 6 + (i + 1) % 6) for j in range(len(rows) - 1) for i in range(6)] + [tuple(range(6)), tuple(range(6 * len(rows) - 6, 6 * len(rows)))], m, root, 25)
    stack("voet", [(0.5, 0.0), (0.5, 0.16), (0.42, 0.22), (0.3, 0.3), (0.2, 0.42), (0.17, 0.9), (0.24, 1.3), (0.45, 1.62), (0.74, 1.82), (0.8, 1.86), (0.8, 1.94)])
    stack("kuip", [(0.72, 1.92), (0.72, 2.96), (0.8, 3.0), (0.86, 3.05), (0.86, 3.12), (0.62, 3.13)])
    for i in range(6):
        q = math.pi * (i + 1) / 3
        e = builders.empty_at("zijde", (0, 0, 0), 0)
        e.parent, e.rotation_euler = root, (0, 0, math.pi / 2 - q)
        e.rotation_euler = (0, 0, -q + math.pi / 2)
        R = 0.72 * math.cos(math.pi / 6)
        manor.rings(lambda u, v, z: (u, v, R + z), -0.33, 0.33, 1.98, 2.92, [(0.0, 0.0), (0.03, 0.03), (0.07, 0.03), (0.1, 0.0), (0.16, 0.012), (0.18, 0.03)], oak, "paneel", e)
        for s in (-1, 1):
            kit.lathe(e, "hoekzuil", [(0.045, 1.95), (0.03, 2.02), (0.022, 2.1), (0.034, 2.4), (0.022, 2.75), (0.04, 2.86), (0.045, 2.94)], oak, (0.72 * 0.5 * s, 0, 0.72 * 0.866), 12)
    kit.soft(root, "rugschot", (0.62, 4.0, 0), (0.07, 2.2, 0.9), oak, 0.012, 3)
    y = h - 0.75
    stack("klankbord", [(0.5, y + 0.02), (1.08, y), (1.14, y + 0.05), (1.14, y + 0.2), (1.22, y + 0.26), (1.22, y + 0.34), (0.95, y + 0.4), (0.6, y + 0.5)])
    for i in range(6):
        q = math.pi * (i + 0.5) / 3
        manor.tube([(R * math.cos(q), y + 0.4 + v, R * math.sin(q)) for R, v in ((1.02, 0.0), (0.95, 0.22), (0.7, 0.42), (0.38, 0.6), (0.14, 0.85), (0.05, 1.0))], [0.05, 0.045, 0.04, 0.035, 0.03, 0.03], oak, 8, "baleine").parent = root
        kit.lathe(root, "knop", [(0.0, 0.0), (0.045, 0.02), (0.05, 0.07), (0.02, 0.12), (0.03, 0.16), (0.0, 0.24)], oak, (1.14 * math.cos(q), y + 0.33, 1.14 * math.sin(q)), 14)
    kit.lathe(root, "top", [(0.0, 0.0), (0.09, 0.02), (0.1, 0.12), (0.03, 0.2), (0.05, 0.26), (0.0, 0.42)], oak, (0, y + 1.36, 0), 18)
    for s in (-1, 1):                                        # the brass lectern, and the stair (it comes down along +z)
        manor.tube([(-0.3, 3.12, 0.12 * s), (-0.42, 3.3, 0.12 * s)], 0.012, brass, 8, "arm").parent = root
    kit.soft(root, "lezenaar", (-0.45, 3.33, 0), (0.36, 0.02, 0.5), brass, 0.006, 2)
    n = 9
    for i in range(n):
        yy, z = 1.92 * (1 - i / n), 0.75 + 0.28 * i
        kit.soft(root, "tree", (0.12, yy - 0.02, z + 0.14), (0.78, 0.045, 0.31), oak, 0.01, 2)
        kit.lathe(root, "trapspijl", [(q * 0.9, v * 0.92) for q, v in baluster(1.0)], oak, (-0.24, yy, z + 0.14), 12)
    for s, o in ((-0.24, 0.94), (0.5, 0.94), (-0.27, -0.16), (0.52, -0.16)):
        manor.tube([(s, 1.92 + o, 0.62), (s, 1.92 * (1 - (n - 1) / n) + o - 0.05, 0.75 + 0.28 * n)], 0.045 if o > 0 else 0.07, oak, 10, "boom").parent = root


def kerkbank(root, p, w, h, d):
    """An oak pew: two shaped ends, a plank seat, a panelled back. Local +z is the way you'd sit."""
    oak = M(OAK)
    end = [(-0.24, 0.0), (0.2, 0.0), (0.22, 0.1), (0.17, 0.2), (0.21, 0.4), (0.24, 0.46), (0.23, 0.6), (0.12, 0.66), (-0.04, 0.7), (-0.12, 0.8), (-0.13, h - 0.04), (-0.17, h + 0.03), (-0.23, h + 0.03), (-0.25, h - 0.04)]
    for s in (-1, 1):
        kit.prism(root, "wang", end, 0.055, oak, ((s * (w / 2 - 0.03) - 0.0275, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0)))
    kit.soft(root, "zitting", (0, 0.44, 0.0), (w - 0.08, 0.035, 0.36), oak, 0.01, 2)
    kit.soft(root, "rugleuning", (0, 0.68, -0.18), (w - 0.08, 0.46, 0.03), oak, 0.006, 2, rot_x=-6)
    kit.soft(root, "bovenregel", (0, h - 0.06, -0.2), (w - 0.06, 0.07, 0.06), oak, 0.02, 3)
    kit.soft(root, "voetregel", (0, 0.12, -0.12), (w - 0.08, 0.09, 0.03), oak, 0.006, 2)


def balgen(root, p, w, h, d):
    """The organ's bellows on their trestle under the gallery: wedges of oak with leather folds, stones on top to press them down; each
    as far open as its breath ("open": degrees)."""
    oak, stone, iron = M(dict(OAK, tint=[0.72, 0.52, 0.34], gloss=0.2)), M({"manor": "zerk"}), M({"color": [0.05, 0.045, 0.04], "rough": 0.55, "metal": 0.8, "noise": 0.4, "rust": 0.5, "bevel": 0.0})
    leer = M({"color": [0.36, 0.27, 0.17], "color2": [0.2, 0.14, 0.08], "rough": 0.6, "noise": 0.8, "noise_scale": 7.0, "grime": 0.7, "bevel": 0.0})
    n, foot = len(p["open"]), h
    each = w / n
    for x in [-w / 2 + 0.08, *[-w / 2 + each * i for i in range(1, n)], w / 2 - 0.08]:
        for z in (0.12, d - 0.15):
            kit.soft(root, "schraagpoot", (x, foot / 2, z), (0.11, foot, 0.11), oak, 0.012, 2)
        kit.soft(root, "schraagbalk", (x, foot - 0.06, d / 2), (0.1, 0.12, d), oak, 0.012, 2)
    for i, deg in enumerate(p["open"]):
        cx, half, L = -w / 2 + each * (i + 0.5), each / 2 - 0.09, d - 0.05
        kit.soft(root, "onderblad", (cx, foot + 0.025, d / 2), (2 * half, 0.05, d), oak, 0.008, 2)
        e = builders.empty_at("bovenblad", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((cx, foot + 0.05, 0.03)), (math.radians(-deg), 0, 0)
        kit.soft(e, "blad", (0, 0.025, L / 2), (2 * half, 0.05, L), oak, 0.008, 2)
        for z in (0.35, L - 0.3):
            kit.soft(e, "klamp", (0, 0.075, z), (2 * half - 0.1, 0.05, 0.12), oak, 0.01, 2)
        for x in (-half * 0.45, half * 0.4):
            kit.soft(e, "gewicht", (x, 0.16, L * 0.66), (0.34, 0.16, 0.24), stone, 0.03, 4)
        k, a = 4, math.radians(deg)                          # the folds: down the two sides and across the mouth
        P = lambda t, z, o, s: (cx + s * (half - 0.01 - o), foot + 0.05 + t * z * math.sin(a), z * (1 - t * (1 - math.cos(a))))
        for s in (-1, 1):
            V = [P(j / (2 * k), z, 0.0 if j % 2 == 0 else 0.12 * z / L, s) for j in range(2 * k + 1) for z in (0.03, L)]
            manor.fab("vouwen", V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(2 * k)], leer, root, 20)
        V = []
        for j in range(2 * k + 1):
            t = j / (2 * k)
            _, y, z = P(t, L, 0.0, 1)
            V += [(cx - half + 0.01 + (0.12 if j % 2 else 0), y, z - (0.12 if j % 2 else 0)), (cx + half - 0.01 - (0.12 if j % 2 else 0), y, z - (0.12 if j % 2 else 0))]
        manor.fab("vouwen", V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(2 * k)], leer, root, 20)
        for y in (foot + 0.05, foot + 0.05 + L * math.sin(a)):
            for q in range(9):
                kit.lathe(root, "nagel", [(0.0, 0.0), (0.009, 0.0), (0.006, 0.006), (0.0, 0.007)], iron, (0, 0, 0), 8).matrix_basis = Matrix.Translation(builders.g2b((cx - half + 0.1 + (2 * half - 0.2) * q / 8, y + (0.02 if y > foot + 0.1 else -0.025), (L * math.cos(a) + 0.03 if y > foot + 0.1 else d)))) @ Matrix.Rotation(math.radians(90), 4, "X")
    for i in range(n):                                       # the wind trunk behind them, up to the case
        kit.soft(root, "windkanaal", (-w / 2 + each * (i + 0.5), foot + 1.7, -0.02), (0.3, 3.0, 0.26), oak, 0.008, 2)


# ── The shelter ───────────────────────────────────────────────────────────────────
_BEDS = {}


def kussen(r, m):
    """A pillow somebody's head was on: full in the middle, thin at its seams, its corners pulled out, a hollow in it."""
    from mathutils import noise
    n, k, o = 44, 30, r.uniform(0, 50)
    V, F = [], []
    for s in (1, -1):
        for j in range(k + 1):
            for i in range(n + 1):
                u, v = 2 * i / n - 1, 2 * j / k - 1
                full = ((1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** 0.55
                x, z = 0.24 * u * (1 - 0.07 * (1 - v * v)), 0.17 * v * (1 - 0.09 * (1 - u * u))
                fold = 0.012 * abs(noise.noise((u * 3.4 + o, v * 3.4, o))) + 0.006 * noise.noise((u * 9, v * 9 + o, 2.0))
                hollow = 0.55 * math.exp(-((u - 0.05) ** 2 + (v * 0.9) ** 2) / 0.16)
                V.append((x, 0.035 + (full * (0.085 * (1 - hollow) + fold) if s > 0 else -0.03 * full), z))
        b = len(V) - (n + 1) * (k + 1)
        F += [(b + j * (n + 1) + i, b + (j + 1) * (n + 1) + i, b + (j + 1) * (n + 1) + i + 1, b + j * (n + 1) + i + 1)[::s] for j in range(k) for i in range(n)]
    return manor.fab("kussen", V, F, m, None, 180)


def bed(kind, seed):
    """One camp bed at the origin, its head at -z: the frame, the canvas, and what was left on it."""
    r, grid = random.Random(seed * 7 + len(kind)), []
    alu = M({"color": [0.42, 0.43, 0.43], "rough": 0.35, "metal": 0.9, "noise": 0.5, "grime": 0.7, "silt": 0.6, "bevel": 0.0})
    canvas = M({"color": [0.05, 0.062, 0.04], "rough": 0.75, "noise": 0.4, "grime": 0.6, "silt": 0.7, "bevel": 0.0})
    wool = M([{"color": [0.1, 0.105, 0.11], "color2": [0.06, 0.062, 0.066], "rough": 0.95, "noise": 0.7, "silt": 0.4, "bevel": 0.0}, {"color": [0.2, 0.07, 0.03], "color2": [0.13, 0.045, 0.02], "rough": 0.95, "noise": 0.7, "silt": 0.4, "bevel": 0.0},
              {"color": [0.045, 0.06, 0.1], "color2": [0.03, 0.04, 0.07], "rough": 0.95, "noise": 0.7, "silt": 0.4, "bevel": 0.0}][seed % 3])
    white, y = M({"color": [0.46, 0.44, 0.39], "color2": [0.33, 0.3, 0.25], "rough": 0.85, "noise": 0.6, "silt": 0.3, "bevel": 0.0}), 0.42
    obs = [manor.tube([(s * 0.33, y, -0.95), (s * 0.33, y, 0.95)], 0.0135, alu, 10, "ligger") for s in (-1, 1)]
    for z in (-0.72, 0.0, 0.72):
        for s in (-1, 1):
            obs.append(manor.tube([(s * 0.33, y, z), (-s * 0.3, 0.0, z + 0.02 * s)], 0.011, alu, 8, "poot"))
    n, k = 12, 8
    V = [((-0.33 + 0.66 * i / k), y + 0.014 - (0.018 if kind == "leeg" else 0.05) * math.sin(math.pi * i / k) * (0.4 + 0.6 * math.sin(math.pi * j / n)), -0.94 + 1.88 * j / n) for j in range(n + 1) for i in range(k + 1)]
    obs.append(manor.fab("doek_bed", V, [(j * (k + 1) + i, j * (k + 1) + i + 1, (j + 1) * (k + 1) + i + 1, (j + 1) * (k + 1) + i) for j in range(n) for i in range(k)], canvas, None, 60))
    if kind != "kaal" and kind != "om":
        q = kussen(r, white)
        q.location = builders.g2b((r.uniform(-0.04, 0.04), y - 0.012, -0.72))
        q.rotation_euler[2] = r.uniform(-0.25, 0.25)
        obs.append(q)
    if kind == "stil":                                       # a sheet that really fell over somebody, up on the bed
        vs, fs, uv = bloemen.under("baar0")
        ob = manor.fab("laken", [(float(q[0]) * 0.95, float(q[1]) + (0.215 if q[1] > 0.1 else 0.215 * max(0.0, float(q[1])) / 0.1 + 0.06), float(q[2]) - 0.98) for q in vs], fs, M({"manor": "doek"}), None, 180)
        for q in ob.data.loops:
            ob.data.uv_layers[0].data[q.index].uv = uv[q.vertex_index]
        obs.append(ob)
    if kind == "leeg":                                       # the blanket thrown back (tools/blender/deken_sim.py let it go)
        f = manor_mats.ART / f"deken{seed % 3}.npz"
        if not f.exists():
            raise FileNotFoundError(f"{f}: drop it first (blender -b --factory-startup -P tools/blender/deken_sim.py)")
        q = np.load(f)
        nx, nz, s = int(q["nx"]), int(q["nz"]), 1 if seed < 3 else -1      # (the last two fell off the other side)
        obs.append(manor.fab("deken", [(s * float(a), float(b) + 0.034 * min(1.0, max(0.0, (float(b) - 0.2) / 0.2)), float(c)) for a, b, c in q["v"]], [(j * nx + i, (j + 1) * nx + i, (j + 1) * nx + i + 1, j * nx + i + 1) for j in range(nz - 1) for i in range(nx - 1)], wool, None, 180))
    return obs


def veldbedden(root, p, w, h, d):
    """Rows of camp beds: a few of each kind are made once and stood about many times over."""
    r = random.Random(p.get("seed", 1))
    for x, z, yaw, kind in p["beds"]:
        key = (kind, r.randrange({"leeg": 5, "stil": 1}.get(kind, 1)))
        if key not in _BEDS or any(o.name not in bpy.data.objects for o in _BEDS[key]):
            made = bed(*key)
            for o in made:
                o.location.z -= 60.0                         # (the first of each is kept under the floor, out of sight)
            _BEDS[key] = made
        e = builders.empty_at("veldbed", (0, 0, 0), 0)
        e.parent, e.location, e.rotation_euler = root, builders.g2b((x, 0.36 if kind == "om" else 0.0, z)), (0, math.radians(r.choice((-1, 1)) * r.uniform(78, 96)) if kind == "om" else 0.0, math.radians(yaw + r.gauss(0, 2.5)))
        for o in _BEDS[key]:
            c = o.copy()
            bpy.context.scene.collection.objects.link(c)
            c.location.z += 60.0
            c.parent = e


GLYPH = {"W": [[(0, 1), (0.22, 0), (0.5, 0.7), (0.78, 0), (1, 1)]], "A": [[(0, 0), (0.5, 1), (1, 0)], [(0.2, 0.4), (0.8, 0.42)]], "T": [[(0, 1), (1, 1)], [(0.5, 1), (0.48, 0)]], "E": [[(0.9, 1), (0.1, 1), (0.08, 0), (0.95, 0)], [(0.1, 0.52), (0.75, 0.5)]], "R": [[(0.1, 0), (0.08, 1), (0.75, 0.95), (0.8, 0.6), (0.1, 0.48), (0.9, 0)]]}


def schrijf(at, m, w, rows, step, r, thick, root, word="WATER", wild=0.1):
    """The word, by hand, row under row, getting worse. at(u, v, off the face)."""
    ink = street.Acc()
    for j in range(rows):
        bad = wild * (0.4 + 1.2 * j / max(1, rows - 1))
        size = step * r.uniform(0.62, 0.8) * (1 + bad)
        u, tilt = r.uniform(0, 0.12) * w * (1 + bad), r.gauss(0, bad * 0.35)
        while u < w - size * 3.2:
            for ch in word:
                for line in GLYPH[ch]:
                    P = [(u + a * size * 0.62 + r.gauss(0, bad * size * 0.35), -j * step - step + b * size + r.gauss(0, bad * size * 0.35) + tilt * u) for a, b in line]
                    for (a, b), (c, e) in zip(P, P[1:]):
                        L = math.hypot(c - a, e - b) or 1e-6
                        t = thick * r.uniform(0.6, 1.3)
                        nu, nv = -(e - b) / L * t, (c - a) / L * t
                        ink.quad(at(a + nu, b + nv, 0), at(c + nu * 0.7, e + nv * 0.7, 0), at(c - nu * 0.7, e - nv * 0.7, 0), at(a - nu, b - nv, 0))
                u += size * r.uniform(0.74, 0.86)
            u += size * r.uniform(0.3, 0.7)
    return ink.build("schrift", m, root, False)


def krabbel(root, p, w, h, d):
    """`w` wide from its left, going down from its top; on a pier it bends round ("round": the pier's radius)."""
    R, coal = p.get("round", 0.0), M({"color": [0.008, 0.007, 0.007], "rough": 0.95, "bevel": 0.0})
    at = (lambda u, v, q: ((R + 0.004) * math.sin((u - w / 2) / R), h + v, (R + 0.004) * math.cos((u - w / 2) / R) - R)) if R else (lambda u, v, q: (u - w / 2, h + v, 0.003))
    schrijf(at, coal, w, p.get("rows", 9), h / p.get("rows", 9), random.Random(p.get("seed", 3)), p.get("thick", 0.009), root, wild=p.get("wild", 0.22))


def registertafel(root, p, w, h, d):
    """A trestle table with an army blanket on it: the register, open at the last page; pens, wristbands, a hurricane lamp."""
    r = random.Random(p.get("seed", 2))
    paper, ink = M({"color": [0.56, 0.52, 0.42], "color2": [0.4, 0.35, 0.25], "rough": 0.85, "noise": 0.6, "silt": 0.0, "bevel": 0.0}), M({"color": [0.012, 0.014, 0.035], "rough": 0.6, "bevel": 0.0})
    cloth, wood = M({"color": [0.07, 0.075, 0.08], "color2": [0.045, 0.047, 0.05], "rough": 0.95, "noise": 0.7, "silt": 0.5, "bevel": 0.0}), M({"manor": "wood", "ph": "dark_wood", "tint": [0.8, 0.6, 0.4], "gloss": 0.2, "scale": 0.8, "bevel": 0.0})
    kit.soft(root, "blad", (0, h - 0.02, 0), (w, 0.035, d), wood, 0.006, 2)
    for s in (-1, 1):
        for z in (-1, 1):
            manor.tube([(s * (w / 2 - 0.25), h - 0.03, 0), (s * (w / 2 - 0.25) + s * 0.05, 0.0, z * (d / 2 - 0.05))], 0.022, wood, 8, "schraag").parent = root
        manor.tube([(s * (w / 2 - 0.23), 0.25, -0.23), (s * (w / 2 - 0.23), 0.25, 0.23)], 0.016, wood, 8, "schraag").parent = root
    n, k = 60, 26                                            # the blanket: flat on top, in folds over the front
    V = []
    for j in range(k + 1):
        for i in range(n + 1):
            u, t = -w / 2 - 0.03 + (w + 0.06) * i / n, j / k * 1.2
            hang = max(0.0, t - (d - 0.02))
            V.append((u, h + 0.004 - hang * 1.0, -d / 2 + min(t, d - 0.02) + (0.02 + 0.03 * math.sin(u * 17 + 2 * math.sin(u * 5)) if hang else 0) * min(1.0, hang * 5)))
    manor.fab("kleed", V, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(k) for i in range(n)], cloth, root, 60)
    e = builders.empty_at("register", (0, 0, 0), 0)
    e.parent, e.location, e.rotation_euler = root, builders.g2b((p.get("book", 0.1), h + 0.006, 0.05)), (0, 0, math.radians(p.get("turn", 0)))
    kit.soft(e, "band", (0, 0.006, 0), (0.62, 0.012, 0.44), M({"color": [0.05, 0.012, 0.01], "rough": 0.5, "noise": 0.4, "bevel": 0.0}), 0.004, 2)
    bow = lambda u: 0.014 + 0.026 * math.sin(math.pi * min(1.0, abs(u) / 0.3) ** 0.55) * (1 - 0.35 * abs(u) / 0.3)
    for s in (-1, 1):
        V = [(s * 0.3 * i / 14, bow(0.3 * i / 14), z) for z in (-0.21, 0.21) for i in range(15)] + [(s * 0.3 * i / 14, 0.012, z) for z in (-0.21, 0.21) for i in range(15)]
        manor.fab("blokhelft", V, [(i, i + 1, 16 + i, 15 + i) for i in range(14)] + [(30 + i, 31 + i, 1 + i, i) for i in range(14)] + [(45 + i, 46 + i, 16 + i, 15 + i) for i in range(14)] + [(14, 29, 59, 44)], paper, e, 40)
    page = lambda s: (lambda u, v, q: (s + u, bow(s + u) + 0.0012, -0.2 - v))
    schrijf(page(0.02), ink, 0.27, 15, 0.0262, r, 0.0011, e, wild=0.16)            # the last page
    lines = street.Acc()
    at = page(-0.285)
    for j in range(21):                                      # and the one before it: names, in columns
        u = 0.0
        while u < 0.25:
            L = r.uniform(0.012, 0.05)
            P = [(u + L * q / 6, -0.017 * j - 0.02 + r.uniform(-0.003, 0.003)) for q in range(7)]
            for a, b in zip(P, P[1:]):
                lines.quad(at(a[0], a[1] + 0.0007, 0), at(b[0], b[1] + 0.0007, 0), at(b[0], b[1] - 0.0007, 0), at(a[0], a[1] - 0.0007, 0))
            u += L + r.uniform(0.006, 0.02)
    lines.build("namen", ink, e, False)
    for i in range(3):
        q = kit.lathe(e, "pen", [(0.0, 0.0), (0.002, 0.004), (0.004, 0.02), (0.004, 0.14), (0.0, 0.142)], M({"color": [0.015, 0.02, 0.09], "rough": 0.25, "bevel": 0.0}), (0, 0, 0), 10)
        q.location, q.rotation_euler = builders.g2b((0.36 + 0.03 * i, 0.004, 0.02 * i)), (math.radians(90), 0, r.uniform(0, 6.0))
    band = M({"color": [0.55, 0.2, 0.02], "rough": 0.4, "bevel": 0.0})
    for i in range(9):                                       # wristbands, never cut
        x, z, a = r.uniform(-w / 2 + 0.1, -0.35), r.uniform(-0.25, 0.25), r.uniform(0, 3.1)
        q = kit.soft(root, "polsband", (x, h + 0.008 + 0.002 * i, z), (0.24, 0.0012, 0.018), band, 0.0004, 1)
        q.rotation_euler[2] = a
    lx, lz = p.get("lamp", [0.58, -0.2])
    hero_props.place(root, "hurricane_lamp", at=(lx, h + 0.004, lz), yaw=30, scale=1.5)


def rouwbord(root, p, w, h, d):
    """A lozenge of black boards with a gilt edge, a shield on it, a skull at its foot and two dates nobody can read from here."""
    r = random.Random(p.get("seed", 1))
    black, gold = M({"color": [0.01, 0.009, 0.009], "rough": 0.35, "noise": 0.4, "grime": 0.7, "bevel": 0.0}), M(GOLD)
    q = w / math.sqrt(2)
    c, s = math.cos(math.pi / 4), math.sin(math.pi / 4)
    at = lambda u, v, z: (u * c - v * s, u * s + v * c, z)
    manor.rings(at, -q / 2, q / 2, -q / 2, q / 2, [(0.0, 0.0), (0.0, 0.05), (0.02, 0.06), (0.05, 0.06), (0.065, 0.045)], gold, "rand", root, cap_mat=black)
    col = [M({"color": k, "rough": 0.4, "noise": 0.3, "grime": 0.6, "bevel": 0.0}) for k in ([0.3, 0.02, 0.015], [0.02, 0.05, 0.2], [0.42, 0.26, 0.04], [0.4, 0.39, 0.35], [0.02, 0.09, 0.04])]
    a = w * 0.17
    shield = [(-a, a), (a, a), (a, -0.1 * a), (0.7 * a, -0.8 * a), (0, -1.35 * a), (-0.7 * a, -0.8 * a), (-a, -0.1 * a)]
    kit.mesh("schild", [(x, y, 0.055) for x, y in shield], [tuple(range(7))], r.choice(col), root)
    f = r.choice(col)
    if r.random() < 0.5:
        kit.mesh("dwarsbalk", [(-a, 0.35 * a, 0.058), (a, 0.35 * a, 0.058), (a, -0.15 * a, 0.058), (-a, -0.15 * a, 0.058)], [(0, 1, 2, 3)], f, root)
    else:
        kit.mesh("keper", [(-a, -0.3 * a, 0.058), (0, 0.6 * a, 0.058), (a, -0.3 * a, 0.058), (a, 0.15 * a, 0.058), (0, 1.0 * a, 0.058), (-a, 0.15 * a, 0.058)], [(0, 1, 4, 5), (1, 2, 3, 4)], f, root)
    for t in (-1, 1):
        manor.tube([(t * a * (1.15 + 0.35 * math.sin(3 * k)), a * (1.3 - 2.6 * k), 0.06) for k in (i / 14 for i in range(15))], 0.012 * w, gold, 6, "loofwerk").parent = root
    manor.tube([(0, w / 2 - 0.02, 0.03), (0, w / 2 + 0.25, 0.0)], 0.006, black, 5, "haak").parent = root


kit.PROPS.update({f.__name__: f for f in (balgen, kerkbank, koorhek, orgel, preekstoel, veldbedden, registertafel, rouwbord, krabbel)})
