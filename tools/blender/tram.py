# damned_waters/tools/blender/tram.py
# Purpose: an Amsterdam city tram, close enough to touch: five sections with bellows between, a moulded nose with a
# raked windscreen, double doors that slid out along its side, and a saloon you can see right into, still lit; the
# windows fogged from inside, with hands through the fog (tools/art/adem.py).
#   {"type": "city_tram", "pos": .., "yaw": .., "size": [30, 3.4, 2.4], "board": "4  CENTRAAL", "number": "2041",
#    "open": [0, 2], "jammed": [3], "dark": [4], "gone": [[2, 1, 3]], "bend": [0, 0, 0, 3, 9], "fog": 1.0, "power": 260}
# Local x runs along it (its nose at -x, section 0), the doors are on the +z side, y = 0 is the top of the rail.
# "open"/"jammed": doors counted from the nose; "dark": sections with their lights out; "gone": panes out ([section,
# side, pane]); "bend": how far each section is turned from the first (degrees: it left the rails).
#   {"type": "halte", ...}  its stop: a kerbed island, a glass shelter, a lit panel, a board with the next departures
#
# ELI5: a string of glass boxes on one long rubber spine. Each box is a skin pulled round one outline; whatever is
# a hole in the skin (a door, a window) shows what was built inside.
import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

import builders
import hero_props
import kit
import manor
import manor_mats
import street

ART = manor_mats.ART
FLOOR, BELT, HEAD, CANT, TOP = 0.34, 0.98, 2.26, 2.62, 3.12
ROOF = [(1.125, 2.62), (1.1, 2.76), (1.02, 2.9), (0.86, 3.01), (0.6, 3.08), (0.3, 3.11), (0.0, 3.12)]
SECTIONS = [(-15.0, -7.9, [-9.75]), (-7.45, -3.55, []), (-3.1, 3.1, [-1.65, 1.65]), (3.55, 7.45, []), (7.9, 15.0, [9.75])]      # (from, to, doors)
NOSE, DOOR = 1.75, 1.32                  # how deep the moulded end is, and how wide a pair of doors
LOW = [0.2, 0.25, 0.4, 0.62]             # the blue skirt's rows, then the white side's
MID = [0.62, 0.66, 0.82, BELT]


# ── What it's made of ─────────────────────────────────────────────────────────────
def lak(n, out, k):
    """A tram's paint: hard, clear-coated, washed every night until this one: rain standing on it, brown to the knees."""
    c = k["color"]
    col = n.mix(c, [q * 0.8 for q in c], n.ss(n.noise(1.3, 4.0), 0.4, 0.7))
    film = n.ss(n.noise(2.4, 8.0, stretch=(1, 1, 0.22), rough=0.62), 0.42, 0.72)
    col = n.mix(col, (0.5, 0.45, 0.38), n.mul(film, 0.75), "MULTIPLY")
    low = n.mul(n.ss(n.z, 0.95, 0.12), n.ss(n.noise(9.0, 9.0, stretch=(1, 1, 0.4), rough=0.66), 0.3, 0.66))
    col = n.mix(col, (0.062, 0.05, 0.036), n.mul(low, 0.82))
    nrm, wet = hero_props.beads(n, None, 0.22)
    rough = n.add(n.add(0.16, n.mul(film, 0.22)), n.mul(low, 0.35))
    return n.shader(out, col, rough, nrm, 0.0, **{"Coat Weight": 0.6, "Coat Roughness": 0.08, "Specular IOR Level": 0.5})


def beslagen(n, out, k):
    """Fogged glass: a clear pane that mirrors the street, breath on the inside of it which glows with the light behind,
    and what was wiped through the breath (UVs: metres along, 0..1 up)."""
    nt = n.nt
    drops = n.ss(n.noise(110.0, 2.0, stretch=(1, 1, 0.5)), 0.6, 0.7)
    runs = n.mul(n.ss(n.noise(70.0, 2.0, stretch=(1, 1, 0.03)), 0.6, 0.68), n.ss(n.noise(3.0, 2.0), 0.42, 0.6))
    wet = n.math("MAXIMUM", drops, runs)
    nrm = n.bump(wet, 0.3, 0.003)
    fr = n.node("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.5
    nt.links.new(nrm, fr.inputs["Normal"])
    gl = n.node("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.03
    nt.links.new(nrm, gl.inputs["Normal"])
    tr = n.node("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.7, 0.76, 0.76, 1)
    if not (ART / "adem.png").exists():
        raise FileNotFoundError(f"{ART / 'adem.png'}: paint it first (python3 tools/art/adem.py)")
    breath = n.mul(n.grey(n.image(ART / "adem.png", n.uv(1 / 6.0, 1.0), False)), k.get("fog", 1.0))
    milk, dirt = n.node("ShaderNodeBsdfTranslucent"), n.node("ShaderNodeBsdfDiffuse")
    milk.inputs["Color"].default_value = (0.62, 0.68, 0.68, 1)
    dirt.inputs["Color"].default_value = (0.05, 0.043, 0.034, 1)
    m0, m1, m2 = (n.node("ShaderNodeMixShader") for _ in range(3))
    nt.links.new(n.mul(breath, 0.86), m0.inputs[0])
    nt.links.new(tr.outputs[0], m0.inputs[1])
    nt.links.new(milk.outputs[0], m0.inputs[2])
    nt.links.new(n.mul(n.ss(n.noise(4.0, 7.0, stretch=(1, 1, 0.12)), 0.5, 0.75), 0.4), m1.inputs[0])       # what the rain left on the outside
    nt.links.new(m0.outputs[0], m1.inputs[1])
    nt.links.new(dirt.outputs[0], m1.inputs[2])
    nt.links.new(fr.outputs[0], m2.inputs[0])
    nt.links.new(m1.outputs[0], m2.inputs[1])
    nt.links.new(gl.outputs[0], m2.inputs[2])
    nt.links.new(m2.outputs[0], out.inputs["Surface"])
    return m2


def lampjes(n, out, k):
    """A board of amber lamps (a picture of dots, tools/art/adem.py)."""
    f = ART / f"led_{sum(ord(c) * (i + 7) for i, c in enumerate(k['text']))}.png"
    if not f.exists():
        raise FileNotFoundError(f"{f}: paint it first (python3 tools/art/adem.py)")
    b = n.shader(out, (0.006, 0.006, 0.006), 0.35, None)
    b.inputs["Emission Color"].default_value = (*k.get("color", (1.0, 0.42, 0.05)), 1)
    n.put(n.mul(n.grey(n.image(f, n.uv(), False, ext="EXTEND")), k.get("strength", 14.0)), b.inputs["Emission Strength"])
    return b


for f in (lak, beslagen, lampjes):
    manor_mats.RECIPES[f.__name__] = f
manor_mats.WEAR["lak"] = {"bevel": 0.0, "silt": 0.35, "grime": 0.4, "streaks": 0.55, "rust": 0.0}
manor_mats.WEAR["lampjes"] = {"bevel": 0.0, "grime": 0.0}


def stuff(p):
    m = builders.material
    fog = round(p.get("fog", 1.0), 2)
    return {
        "white": m({"manor": "lak", "color": p.get("color", [0.56, 0.58, 0.58])}),
        "blue": m({"manor": "lak", "color": p.get("band", [0.012, 0.05, 0.16])}),
        "grey": m({"manor": "lak", "color": [0.1, 0.105, 0.11]}),
        "black": m({"color": [0.008, 0.008, 0.009], "rough": 0.16, "noise": 0.2, "grime": 0.5, "bevel": 0.0}),
        "rubber": m({"color": [0.012, 0.012, 0.012], "rough": 0.62, "noise": 0.4, "grime": 0.6, "bevel": 0.0}),
        "glass": m({"manor": "beslagen", "fog": fog}),
        "clear": m({"manor": "beslagen", "fog": round(0.3 * fog, 2)}),
        "alu": m({"color": [0.4, 0.41, 0.41], "rough": 0.3, "metal": 1.0, "noise": 0.25, "grime": 0.6, "bevel": 0.002}),
        "liner": m({"color": [0.34, 0.35, 0.34], "rough": 0.5, "noise": 0.2, "grime": 0.6, "bevel": 0.002}),
        "floor": m({"color": [0.04, 0.043, 0.05], "color2": [0.022, 0.024, 0.028], "rough": 0.25, "noise": 0.6, "grime": 0.8, "bevel": 0.0}),
        "plush": m({"manor": "velvet", "color": [0.014, 0.05, 0.13]}),
        "shell": m({"color": [0.09, 0.1, 0.11], "rough": 0.45, "noise": 0.2, "grime": 0.4, "bevel": 0.0}),
        "yellow": m({"color": [0.62, 0.36, 0.01], "rough": 0.3, "noise": 0.2, "grime": 0.4, "bevel": 0.0}),
        "under": m({"color": [0.012, 0.011, 0.01], "rough": 0.8, "noise": 0.6, "grime": 1.0, "bevel": 0.0}),
        "iron": m({"color": [0.1, 0.095, 0.09], "rough": 0.4, "metal": 0.9, "noise": 0.5, "grime": 0.6, "bevel": 0.0}),
    }


# ── Its outline ───────────────────────────────────────────────────────────────────
def spot(x, y, z):
    return Vector(builders.g2b((x, y, z)))


def side(y):
    """How far out its side stands at height y: straight at the hip, drawn in a little to foot and shoulder."""
    if y <= BELT:
        return 1.2 - 0.035 * ((BELT - y) / 0.78) ** 2
    return 1.2 - 0.075 * ((y - BELT) / (CANT - BELT)) ** 1.6


def deep(y):
    """How far the nose stands out at height y: a chin, a brow of glass leaning back."""
    if y <= BELT:
        return NOSE - 0.14 * ((BELT - y) / 0.78) ** 2
    return NOSE - 0.92 * ((y - BELT) / (CANT - BELT)) ** 1.3


def strip(root, name, xa, xb, ys, s, m, uv=None, out=0.0):
    """A piece of its side from xa to xb, following the outline through heights `ys`, on side s."""
    vs = [(x, y, s * (side(y) + out)) for x in (xa, xb) for y in ys]
    c = len(ys)
    ob = manor.fab(name, vs, [(j, c + j, c + j + 1, j + 1)[::s] for j in range(c - 1)], m, root, 50)
    if uv is not None:                    # (along in metres, up from 0 to 1)
        d = ob.data
        for li in range(len(d.loops)):
            co = d.vertices[d.loops[li].vertex_index].co
            d.uv_layers[0].data[li].uv = (uv + s * co.x, (co.z - ys[0]) / (ys[-1] - ys[0]))
    return ob


def outline(y, hw, D, n, e=2.7):
    """The nose seen from above at height y: from one side round the front to the other."""
    pts = []
    for i in range(n + 1):
        a = math.pi * (i / n - 0.5)
        pts.append((D * abs(math.cos(a)) ** (2 / e), y, hw * math.copysign(abs(math.sin(a)) ** (2 / e), a)))
    return pts


def nose(root, x0, way, m, board, lamps, r, number):
    """The moulded end: from x0, facing `way` (-1: toward -x)."""
    N = 44
    at = lambda q: (x0 + way * q[0], q[1], q[2])
    ring = lambda y: outline(y, side(y), deep(y), N)

    def zone(name, ys, mat, i0=0, i1=N, uv=None):
        rows = [ring(y)[i0:i1 + 1] for y in ys]
        c = i1 - i0 + 1
        vs = [at(q) for row in rows for q in row]
        ob = manor.fab(name, vs, [((j + 1) * c + i, j * c + i, j * c + i + 1, (j + 1) * c + i + 1)[::way] for j in range(len(ys) - 1) for i in range(c - 1)], mat, root, 50)
        if uv is not None:
            d = ob.data
            for li in range(len(d.loops)):
                co = d.vertices[d.loops[li].vertex_index].co
                d.uv_layers[0].data[li].uv = (uv - co.y, (co.z - ys[0]) / (ys[-1] - ys[0]))
    glass = [BELT + (2.5 - BELT) * k / 7 for k in range(8)]
    zone("chin", LOW, m["blue"])
    zone("cheek", MID, m["white"])
    a, b = 7, N - 7                      # (the windscreen between its pillars)
    zone("screen", glass, m["clear"], a, b, 1.3)
    for i0, i1 in ((a - 2, a), (b, b + 2)):
        zone("pillar", glass, m["black"], i0, i1)
    for i0, i1 in ((0, a - 2), (b + 2, N)):
        zone("cab_side", glass, m["glass"], i0, i1, 4.0)
    zone("brow", [2.5, 2.56, CANT], m["black"])
    rows = [outline(y, max(hw, 0.02), max(0.06, deep(CANT) - (ROOF[0][0] - hw) * 0.85), N) for hw, y in ROOF]
    c = N + 1
    manor.fab("dome", [at(q) for row in rows for q in row], [((j + 1) * c + i, j * c + i, j * c + i + 1, (j + 1) * c + i + 1)[::way] for j in range(len(rows) - 1) for i in range(N)], m["white"], root, 60)
    # the seams round the screen, and the bumper bar under it
    for y, q in ((BELT, 0.011), (2.5, 0.011), (0.62, 0.007)):
        manor.tube([at(v) for v in ring(y)], q, m["rubber"], 6, "seam").parent = root
    manor.tube([at((q[0] + 0.03, q[1], q[2] * 1.012)) for q in ring(0.42)[3:-3]], 0.045, m["rubber"], 10, "bumper").parent = root
    # headlamps: two lenses in a dark pod on each cheek, a line of small lamps over them
    for s in (-1, 1):
        mid = ring(0.78)
        i = 13 if s < 0 else N - 13
        q, t = mid[i], (mid[i + 1][0] - mid[i - 1][0], mid[i + 1][2] - mid[i - 1][2])
        L = math.hypot(*t)
        tx, tz = t[0] / L, t[1] / L                                     # along the skin, and out from it
        nx, nz = (-tz, tx) if -tz > 0 else (tz, -tx)
        pod = [(u, v) for u, v in ((-0.2, -0.075), (0.2, -0.075), (0.225, 0.0), (0.2, 0.085), (-0.2, 0.085), (-0.225, 0.0))]
        on = lambda u, v, w: at((q[0] + tx * u + nx * w, 0.78 + v, q[2] + tz * u + nz * w))
        manor.fab("lamp_pod", [on(u, v, w) for w in (-0.05, 0.022) for u, v in pod], [tuple(range(6, 12))] + [(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)], m["black"], root)
        for u in (-0.095, 0.095):
            disc = [on(u + 0.056 * math.cos(math.tau * k / 24), 0.056 * math.sin(math.tau * k / 24), 0.026) for k in range(24)]
            manor.fab("headlamp", disc, [tuple(range(24))], lamps[0], root)
            manor.tube(disc + disc[:2], 0.006, m["alu"], 6, "bezel").parent = root
        line = [on(-0.17 + 0.34 * k / 12, 0.07, 0.026) for k in range(13)]
        manor.tube(line, 0.005, lamps[1], 5, "day_lamp").parent = root
    # the board behind the glass, the wipers, the driver's place
    bx = deep(2.5) - 0.1
    manor.fab("board_box", [at((bx - 0.01, y, z)) for z, y in ((-0.82, 2.2), (0.82, 2.2), (0.82, 2.49), (-0.82, 2.49))], [(0, 1, 2, 3)], m["black"], root)
    if board:
        w = 0.74
        ob = kit.mesh("board", [at((bx + 0.004, y, z)) for z, y in ((-w, 2.225), (w, 2.225), (w, 2.225 + 2 * w * 16 / 105), (-w, 2.225 + 2 * w * 16 / 105))], [(0, 1, 2, 3)], board, root)
        u = ((1, 0), (0, 0), (0, 1), (1, 1)) if way > 0 else ((0, 0), (1, 0), (1, 1), (0, 1))      # (read from outside, whichever end it is)
        for li in ob.data.polygons[0].loop_indices:
            ob.data.uv_layers[0].data[li].uv = u[ob.data.loops[li].vertex_index]
    for z0, lean in ((-0.52, 0.5), (0.36, 0.42)):
        arm = []
        for t in range(9):
            y = BELT + 0.03 + 0.95 * t / 8
            z = z0 + lean * t / 8
            D, hw = deep(y), side(y)
            arm.append(at((D * max(0.0, 1 - (abs(z) / hw) ** 2.7) ** (1 / 2.7) + 0.03, y, z)))
        manor.tube(arm, 0.009, m["rubber"], 6, "wiper").parent = root
        manor.tube([arm[0], arm[4]], 0.014, m["rubber"], 6, "wiper_arm").parent = root
    desk = x0 + way * 0.95
    kit.soft(root, "desk", (desk, 1.0, 0), (0.55, 0.24, 1.7), m["shell"], 0.05, 3)
    kit.soft(root, "desk_foot", (desk + way * 0.1, 0.6, 0), (0.4, 0.8, 1.6), m["shell"], 0.03, 2)
    for z, w, c in ((-0.28, 0.2, (0.3, 0.75, 1.0)), (0.02, 0.26, (0.25, 1.0, 0.5)), (0.34, 0.16, (1.0, 0.3, 0.1))):      # its screens, still on
        ob = kit.soft(root, "screen_on", (desk - way * 0.17, 1.17, z), (0.012, 0.13, w), builders.emissive(f"dash_{z}", c, 1.4), 0.004, 1)
        ob.rotation_euler = (0, math.radians(-way * 28), 0)
    chair = x0 + way * 0.15
    kit.soft(root, "cab_seat", (chair, 0.86, 0), (0.5, 0.13, 0.5), m["plush"], 0.05, 4)
    ob = kit.soft(root, "cab_back", (chair - way * 0.24, 1.3, 0), (0.12, 0.78, 0.48), m["plush"], 0.055, 4)
    ob.rotation_euler = (0, math.radians(way * 6), 0)
    kit.soft(root, "cab_wall", (x0 - way * 0.5, 1.2, -0.55), (0.04, 1.75, 1.0), m["liner"], 0.01, 1)
    if number:
        paint = builders.material({"color": [0.02, 0.03, 0.05], "rough": 0.4, "bevel": 0.0})
        street.text(root, number, at((deep(0.88) + 0.004, 0.86, 0.0)), 0.13, paint, "DejaVuSans-Bold.ttf", 0.001, 90.0 * way)


def breath(i, s, pane, near, p, r):
    """Which stretch of the fog a pane shows ("word": the one pane, [section, side, pane], somebody wrote on; no other has it)."""
    at = 1.83 if [i, s, pane] == list(p.get("word", (2, 1, 1))) else r.uniform(3.35, 6.3)
    return at - near


# ── One section ───────────────────────────────────────────────────────────────────
def seat(root, x, z, way, m):
    """One seat facing `way` along the tram, on its bracket, a yellow grip at its shoulder."""
    kit.soft(root, "seat", (x, 0.8, z), (0.43, 0.07, 0.42), m["shell"], 0.03, 3)
    kit.soft(root, "seat_pad", (x + way * 0.01, 0.845, z), (0.37, 0.05, 0.37), m["plush"], 0.024, 3)
    ob = kit.soft(root, "seat_back", (x - way * 0.22, 1.12, z), (0.06, 0.66, 0.42), m["shell"], 0.028, 3)
    ob.rotation_euler = (0, math.radians(way * 8), 0)
    ob = kit.soft(root, "seat_back_pad", (x - way * 0.185, 1.1, z), (0.045, 0.54, 0.36), m["plush"], 0.02, 3)
    ob.rotation_euler = (0, math.radians(way * 8), 0)
    kit.soft(root, "seat_leg", (x, 0.55, z), (0.06, 0.45, 0.3), m["alu"], 0.01, 1)
    y, xx = 1.44, x - way * 0.27
    manor.tube([(xx, y, z - 0.15), (xx, y + 0.07, z - 0.12), (xx, y + 0.07, z + 0.12), (xx, y, z + 0.15)], 0.014, m["yellow"], 8, "grip").parent = root


def leaf(root, x, w, z, m, tilt=0.0):
    """One door leaf: a rubber-edged frame, glass nearly to its foot, a green button."""
    e = builders.empty_at("leaf", (x, 0, z), 0.0)
    e.parent, e.rotation_euler = root, (0, 0, math.radians(tilt))
    y0, y1 = FLOOR - 0.04, HEAD + 0.02
    for u in (-w / 2 + 0.03, w / 2 - 0.03):
        kit.soft(e, "leaf_stile", (u, (y0 + y1) / 2, 0), (0.06, y1 - y0, 0.045), m["grey"], 0.012, 2)
    for v, t in ((y0 + 0.07, 0.14), (y1 - 0.045, 0.09)):
        kit.soft(e, "leaf_rail", (0, v, 0), (w, t, 0.045), m["grey"], 0.012, 2)
    a, b = y0 + 0.14, y1 - 0.09
    ob = manor.fab("leaf_glass", [(-w / 2 + 0.05, a, 0), (w / 2 - 0.05, a, 0), (w / 2 - 0.05, b, 0), (-w / 2 + 0.05, b, 0)], [(0, 1, 2, 3)], m["glass"], e)
    for li, uv in zip(ob.data.polygons[0].loop_indices, ((x, 0), (x + w, 0), (x + w, 1), (x, 1))):
        ob.data.uv_layers[0].data[li].uv = uv
    manor.tube([(w / 2 - 0.1, 0.95, -0.05), (w / 2 - 0.1, 1.45, -0.05)], 0.012, m["yellow"], 8, "leaf_grip").parent = e


def section(root, i, xa, xb, doors, first_door, m, p, r, lit, board):
    """The skin and the saloon of one section, between xa and xb in its own frame (its middle at 0)."""
    end = {0: -1, 4: 1}.get(i, 0)
    a, b = (xa + NOSE if end < 0 else xa), (xb - NOSE if end > 0 else xb)      # the straight part
    gone = {(s, k) for q, s, k in p.get("gone", ()) if q == i}
    opened, jammed = set(p.get("open", ())), set(p.get("jammed", ()))
    glass_y = [BELT, 1.3, 1.64, 1.98, HEAD]
    for s in (-1, 1):
        cuts = [(d - DOOR / 2, d + DOOR / 2) for d in doors] if s > 0 else []
        spans, x = [], a
        for c0, c1 in cuts:
            spans.append((x, c0))
            x = c1
        spans.append((x, b))
        strip(root, "cantrail", a, b, [HEAD, 2.3, 2.44, CANT], s, m["white"])
        strip(root, "gutter", a, b, [CANT - 0.03, CANT + 0.004], s, m["rubber"], out=0.012)
        pane = 0
        for q0, q1 in spans:
            if q1 - q0 < 0.05:
                continue
            strip(root, "skirt", q0, q1, LOW, s, m["blue"])
            strip(root, "panel", q0, q1, MID, s, m["white"])
            strip(root, "line", q0, q1, [0.605, 0.635], s, m["rubber"], out=0.004)
            for x in (q0, q1):                                          # (the rubber at a door's edge, and the end of the skin)
                manor.tube([(x, y, s * side(y)) for y in (0.2, 0.6, BELT, 1.6, HEAD)], 0.014, m["rubber"], 6, "edge").parent = root
            k = max(1, round((q1 - q0) / 1.55))
            for t in range(k):
                w0, w1 = q0 + (q1 - q0) * t / k + 0.012, q0 + (q1 - q0) * (t + 1) / k - 0.012
                if t:
                    manor.tube([(w0 - 0.012, y, s * side(y)) for y in (0.2, 0.6, BELT)], 0.004, m["rubber"], 5, "seam").parent = root
                strip(root, "gasket", w0 - 0.012, w1 + 0.012, [BELT, BELT + 0.045], s, m["rubber"], out=0.002)
                strip(root, "gasket", w0 - 0.012, w1 + 0.012, [HEAD - 0.06, HEAD], s, m["rubber"], out=0.002)
                for x in (w0, w1):
                    strip(root, "gasket", x - 0.035, x + 0.035, glass_y, s, m["rubber"], out=0.002)
                if (s, pane) in gone:                                   # what's left of it: toughened, so crumbs along the frame
                    acc = street.Acc()
                    for _ in range(150):
                        x, y = r.uniform(w0, w1), BELT + 0.05 + abs(r.gauss(0, 0.05))
                        g = r.uniform(0.006, 0.02)
                        acc.rod((x, y, s * side(y)), (x + r.uniform(-g, g), y + g, s * side(y) - r.uniform(0, 0.01)), g * 0.6, g * 0.3, 4)
                    acc.build("crumbs", m["alu"], root)
                else:
                    strip(root, "window", w0, w1, glass_y, s, m["glass"], uv=breath(i, s, pane, s * (w0 if s > 0 else w1), p, r))
                    if t % 2 == 0:                                      # the top of it opens
                        strip(root, "hopper", w0 + 0.04, w1 - 0.04, [1.955, 1.985], s, m["rubber"], out=0.004)
                pane += 1
            # inside: the wall below the windows, and the heater along its foot
            kit.soft(root, "liner", ((q0 + q1) / 2, (FLOOR + BELT) / 2, s * 1.13), (q1 - q0, BELT - FLOOR, 0.03), m["liner"], 0.006, 1)
            kit.soft(root, "ledge", ((q0 + q1) / 2, BELT + 0.005, s * 1.11), (q1 - q0, 0.03, 0.09), m["liner"], 0.012, 2)
        for n, d in enumerate(doors if s > 0 else ()):
            k = first_door + n
            z = side(1.2)
            if k in opened or k in jammed:
                slide = 0.68 if k in opened else 0.36
                leaf(root, d - 0.33 - slide, 0.65, z + 0.075, m)
                leaf(root, d + 0.33 + (0.68 if k in opened else 0.1), 0.65, z + 0.075, m, 0.0 if k in opened else 3.0)
                manor.tube([(d - 1.3, HEAD + 0.05, z + 0.05), (d + 1.3, HEAD + 0.05, z + 0.05)], 0.018, m["alu"], 8, "door_rail").parent = root
            else:
                for u in (-0.328, 0.328):
                    leaf(root, d + u, 0.652, z - 0.02, m)
            kit.soft(root, "sill_plate", (d, FLOOR - 0.005, z - 0.05), (DOOR, 0.03, 0.2), m["alu"], 0.006, 1)
            kit.soft(root, "sill_edge", (d, FLOOR + 0.012, z + 0.035), (DOOR, 0.012, 0.045), m["yellow"], 0.004, 1)
            for u in (-DOOR / 2 - 0.1, DOOR / 2 + 0.1):                 # the poles at the door, and what you check in with
                manor.tube([(d + u, FLOOR, 0.9), (d + u, HEAD + 0.05, 0.9)], 0.018, m["yellow"], 10, "pole").parent = root
            kit.soft(root, "reader", (d - DOOR / 2 - 0.1, 1.28, 0.86), (0.13, 0.24, 0.07), m["shell"], 0.02, 3)
            kit.soft(root, "reader_lamp", (d - DOOR / 2 - 0.1, 1.33, 0.9), (0.08, 0.05, 0.006), builders.emissive("reader", (0.3, 0.6, 1.0), 2.0 if lit else 0.0), 0.002, 1)
    # ── the roof and what rides on it ──
    vs = [(x, y, s * z) for s in (-1, 1) for x in (a, b) for z, y in ROOF]
    c = len(ROOF)
    manor.fab("roof", vs, [((0 if s < 0 else 2 * c) + j, (0 if s < 0 else 2 * c) + c + j, (0 if s < 0 else 2 * c) + c + j + 1, (0 if s < 0 else 2 * c) + j + 1)[::s] for s in (-1, 1) for j in range(c - 1)], m["white"], root, 60)
    mid = (a + b) / 2
    long = (b - a) * 0.72
    kit.soft(root, "roof_unit", (mid, TOP + 0.14, 0), (long, 0.3, 1.5), m["grey"], 0.05, 3)
    for u in range(int(long / 0.09)):
        kit.soft(root, "grille", (mid - long / 2 + 0.12 + u * 0.09, TOP + 0.15, 0.752), (0.02, 0.17, 0.012), m["rubber"], 0.003, 1) if u % 14 < 9 else None
    # ── the saloon ──
    f0, f1 = (a - 0.7 if end < 0 else a), (b + 0.7 if end > 0 else b)
    kit.soft(root, "saloon_floor", ((f0 + f1) / 2, FLOOR - 0.03, 0), (f1 - f0, 0.06, 2.24), m["floor"], 0.004, 1)
    kit.soft(root, "ceiling", ((f0 + f1) / 2, 2.4, 0), (f1 - f0, 0.03, 2.1), m["liner"], 0.004, 1)
    kit.soft(root, "underframe", (mid, 0.14, 0), (b - a - 0.2, 0.26, 2.0), m["under"], 0.02, 1)
    tube_m = builders.emissive("tram_tube", (0.86, 1.0, 0.95), p.get("tubes", 7.0)) if lit else m["liner"]
    for z in (-0.5, 0.5):
        ob = kit.soft(root, "tube_light", (mid, 2.375, z), (b - a - 0.3, 0.02, 0.1), tube_m, 0.008, 1)
        manor.tube([(a + 0.1, 2.05, z * 1.1), (b - 0.1, 2.05, z * 1.1)], 0.017, m["yellow"], 10, "rail").parent = root
        x = a + 0.4
        while x < b - 0.3:                                              # the loops people hang on to
            kit.soft(root, "strap", (x, 1.98, z * 1.1), (0.032, 0.14, 0.008), m["rubber"], 0.003, 1).rotation_euler = (0, math.radians(r.gauss(0, 3)), 0)
            ring = [(x + 0.055 * math.cos(math.tau * t / 14), 1.865 + 0.06 * math.sin(math.tau * t / 14), z * 1.1) for t in range(15)]
            manor.tube(ring, 0.009, m["shell"], 6, "loop").parent = root
            x += r.choice((0.36, 0.36, 0.72))
    x = a + (0.35 if end >= 0 else 0.1)
    while x < b - 0.45:                                                 # seats: two and one, keeping clear of the doors
        if not any(abs(x - d) < DOOR / 2 + 0.42 for d in doors):
            seat(root, x, 0.86, -1 if int(x * 3) % 2 else 1, m)
        if x < b - 0.5:
            for z in (-0.9, -0.46):
                seat(root, x, z, -1, m)
        if r.random() < 0.55:
            manor.tube([(x - 0.3, FLOOR, 0.24 * r.choice((-1, 1))), (x - 0.3, 2.38, 0.0)], 0.017, m["yellow"], 10, "pole").parent = root
        x += 0.86
    for sx in {a, b} - ({a} if end < 0 else set()) - ({b} if end > 0 else set()):   # the gangway's frame
        hoop = [(sx, FLOOR, 0.98), (sx, 2.1, 0.98), (sx, 2.33, 0.75), (sx, 2.33, -0.75), (sx, 2.1, -0.98), (sx, FLOOR, -0.98)]
        manor.tube(hoop, 0.04, m["shell"], 8, "hoop").parent = root
        for s in (-1, 1):
            strip(root, "end_wall", sx - 0.006, sx + 0.006, [0.2, BELT, HEAD, CANT], s, m["rubber"])
    if lit and p.get("power", 260):
        n = max(1, round((b - a) / 3.0))
        for k in range(n):
            ob = street.area_light(root, (a + (b - a) * (k + 0.5) / n, 2.34, 0.0), 2.6, 1.5, p.get("power", 260) / 9.0, (0.86, 1.0, 0.95), "saloon")
            ob.rotation_euler = (0, 0, 0)
    if board and i == 2:                                                # and over the middle doors, for whoever is waiting
        w, y = 0.62, 2.35
        ob = kit.mesh("side_board", [(-w, y, side(y) + 0.008), (w, y, side(y) + 0.008), (w, y + 2 * w * 16 / 105, side(y + 0.19) + 0.008), (-w, y + 2 * w * 16 / 105, side(y + 0.19) + 0.008)], [(0, 1, 2, 3)], board, root)
        for li in ob.data.polygons[0].loop_indices:
            ob.data.uv_layers[0].data[li].uv = ((0, 0), (1, 0), (1, 1), (0, 1))[ob.data.loops[li].vertex_index]


def bellows(root, a, b, m):
    """The rubber between two sections: hoops, one big, one small, from the end of one frame to the start of the next."""
    ring = [(-1.1, 0.42), (-1.12, 1.0), (-1.1, 2.0), (-1.02, 2.62), (-0.7, 2.86), (0.7, 2.86), (1.02, 2.62), (1.1, 2.0), (1.12, 1.0), (1.1, 0.42)]
    n, vs = 10, []
    for k in range(n + 1):
        t, g = k / n, (1.0 if k % 2 else 0.955)
        for z, y in ring:
            p, q = a @ spot(0, y, z * g), b @ spot(0, y, z * g)
            v = p.lerp(q, t)
            vs.append((v.x, v.z, -v.y))
    c = len(ring)
    manor.fab("bellows", vs, [(k * c + j, (k + 1) * c + j, (k + 1) * c + j + 1, k * c + j + 1) for k in range(n) for j in range(c - 1)], m["rubber"], root, 20)


def pantograph(root, x, m, wire):
    """One arm, bent at the elbow, its bow against the wire (or down on its rest)."""
    y0 = TOP + 0.32
    knee, bow = (x + 0.95, y0 + (wire - y0) * 0.45, 0), (x - 0.05, wire - 0.05, 0)
    kit.soft(root, "panto_base", (x, y0, 0), (1.1, 0.08, 0.9), m["iron"], 0.02, 2)
    manor.tube([(x - 0.4, y0 + 0.05, 0), knee], 0.032, m["iron"], 10, "panto_low").parent = root
    manor.tube([(x - 0.2, y0 + 0.02, 0.1), (knee[0] + 0.05, knee[1] - 0.08, 0.05)], 0.012, m["iron"], 8, "panto_rod").parent = root
    for z in (-0.3, 0.3):
        manor.tube([knee, (bow[0], bow[1] - 0.1, z)], 0.018, m["iron"], 8, "panto_high").parent = root
    for dx in (-0.14, 0.14):
        manor.tube([(bow[0] + dx, bow[1] - 0.16, -0.86), (bow[0] + dx, bow[1] - 0.03, -0.62), (bow[0] + dx, bow[1], -0.5), (bow[0] + dx, bow[1], 0.5), (bow[0] + dx, bow[1] - 0.03, 0.62), (bow[0] + dx, bow[1] - 0.16, 0.86)], 0.016, m["iron"], 8, "bow").parent = root


def city_tram(root, p, w, h, d):
    r = random.Random(p.get("seed", 4))
    m = stuff(p)
    dark, bend = set(p.get("dark", ())), list(p.get("bend", ())) + [0.0] * 5
    text = p.get("board")
    board = builders.material({"manor": "lampjes", "text": text}) if text else None
    lamps = (builders.emissive("tram_head", (0.92, 0.96, 1.0), p.get("head", 60.0)), builders.emissive("tram_day", (0.9, 0.95, 1.0), 9.0))
    tail = (builders.emissive("tram_tail", (1.0, 0.03, 0.02), 9.0), builders.emissive("tram_tail2", (1.0, 0.03, 0.02), 3.0))
    # each section hangs on the joint of the one before it, turned as "bend" says
    joint, turn, ends, first = None, 0.0, [], 0
    for i, (xa, xb, doors) in enumerate(SECTIONS):
        mid, half, gap = (xa + xb) / 2, (xb - xa) / 2, 0.225
        turn = bend[i]
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        cx, cz = (mid, 0.0) if joint is None else (joint[0] + c * (gap + half), joint[1] - s * (gap + half))
        joint = (cx + c * (half + gap), cz - s * (half + gap))
        e = builders.empty_at("section", (cx, 0, cz), turn)
        e.parent = root
        section(e, i, -half, half, [q - mid for q in doors], first, m, p, r, i not in dark, board)
        first += len(doors)
        if i in (0, 4):
            way = -1 if i == 0 else 1
            nose(e, way * (half - NOSE), way, m, board if i == 0 else None, lamps if i == 0 else tail, r, p.get("number", "2041"))
        else:
            for sx in (-0.55, 0.55) if i in (1, 3) else ():             # its wheels, what shows of them
                for z in (-0.86, 0.86):
                    ob = kit.lathe(e, "wheel", [(0.3, -0.05), (0.31, 0.0), (0.3, 0.05), (0.1, 0.07)], m["iron"], (0, 0, 0), 28)
                    ob.location, ob.rotation_euler = builders.g2b((sx, 0.3, z)), (math.radians(90), 0, 0)
        ends.append((e, -half, half))
        if i == 3 and p.get("wire", 5.8):
            pantograph(e, -0.2, m, p.get("wire", 5.8))
        if i == 2:
            paint = builders.material({"color": [0.5, 0.51, 0.5], "rough": 0.4, "bevel": 0.0})
            street.text(e, p.get("number", "2041"), (half - 0.75, 0.4, side(0.4) + 0.004), 0.13, paint, "DejaVuSans-Bold.ttf", 0.001)
    frame = lambda e, x: Matrix.LocRotScale(e.location, e.rotation_euler, None) @ Matrix.Translation(spot(x, 0, 0))
    for (e0, _, hi), (e1, lo, _) in zip(ends, ends[1:]):
        bellows(root, frame(e0, hi), frame(e1, lo), m)
        step = [(v.x, v.z, -v.y) for v in (frame(e0, hi) @ spot(-0.05, FLOOR, -0.9), frame(e0, hi) @ spot(-0.05, FLOOR, 0.9), frame(e1, lo) @ spot(0.05, FLOOR, 0.9), frame(e1, lo) @ spot(0.05, FLOOR, -0.9))]
        manor.fab("joint_plate", step, [(0, 1, 2, 3)], m["alu"], root)


# ── Where people waited for it ────────────────────────────────────────────────────
def halte(root, p, w, h, d):
    """The stop's island: a granite kerb, wet slabs with the studded strip along the edge, a shelter of posts and
    panes with a lit panel, and the board that says what's coming. Its track side is -z."""
    r = random.Random(p.get("seed", 6))
    m = builders.material
    kerb = m({"ph": "large_sandstone_blocks", "tint": [0.3, 0.3, 0.31], "scale": 1.0, "wet": 0.9})
    slab = m({"ph": "square_concrete_pavers", "tint": [0.36, 0.35, 0.34], "wet": 0.95, "puddles": 0.4, "puddle_scale": 0.8})
    post = m({"color": [0.06, 0.065, 0.07], "rough": 0.35, "metal": 0.5, "noise": 0.3, "grime": 0.7, "streaks": 0.5, "bevel": 0.002})
    pane = m({"manor": "beslagen", "fog": 0.35})
    high = 0.2
    kit.soft(root, "island", (0, high / 2 - 0.004, 0), (w - 0.3, high, d - 0.3), slab, 0.004, 1)
    for z in (-d / 2 + 0.08, d / 2 - 0.08):
        for k in range(int(w)):
            kit.soft(root, "kerb", (-w / 2 + 0.5 + k, high / 2, z + r.gauss(0, 0.004)), (0.988, high + 0.006, 0.16), kerb, 0.014, 2)
    for x in (-w / 2 + 0.08, w / 2 - 0.08):
        kit.soft(root, "kerb", (x, high / 2, 0), (0.16, high + 0.006, d - 0.3), kerb, 0.014, 2)
    white = m({"color": [0.34, 0.34, 0.32], "rough": 0.7, "noise": 0.7, "grime": 1.0, "bevel": 0.0})
    acc = street.Acc()
    for k in range(int(w / 0.3)):
        for q in range(6):
            acc.rod((-w / 2 + 0.3 + k * 0.3, high, -d / 2 + 0.3 + q * 0.05), (-w / 2 + 0.3 + k * 0.3, high + 0.005, -d / 2 + 0.3 + q * 0.05), 0.013, 0.011, 8)
    acc.build("studs", white, root)
    x0, x1, zb, zf = p.get("shelter", -2.0) - 2.1, p.get("shelter", -2.0) + 2.1, d / 2 - 0.42, d / 2 - 1.55
    gone = set(p.get("gone", (1,)))
    for x in (x0, x0 + 1.4, x0 + 2.8, x1):
        kit.soft(root, "abri_post", (x, high + 1.2, zb), (0.07, 2.4, 0.07), post, 0.01, 2)
    for x in (x0, x1):
        kit.soft(root, "abri_post", (x, high + 1.2, zf), (0.05, 2.4, 0.05), post, 0.008, 2)
        manor.fab("abri_pane", [(x, high + 0.25, zb - 0.05), (x, high + 0.25, zf + 0.04), (x, high + 2.2, zf + 0.04), (x, high + 2.2, zb - 0.05)], [(0, 1, 2, 3)], pane, root)
    for k in range(3):
        a, b = x0 + 1.4 * k + 0.05, x0 + 1.4 * (k + 1) - 0.05
        if k not in gone:
            manor.fab("abri_pane", [(a, high + 0.25, zb), (b, high + 0.25, zb), (b, high + 2.2, zb), (a, high + 2.2, zb)], [(0, 1, 2, 3)], pane, root)
        else:
            acc = street.Acc()
            for _ in range(420):                                       # it's all over the slabs
                x, z, g = r.gauss((a + b) / 2, 0.45), zb + r.gauss(0.05, 0.32), r.uniform(0.004, 0.012)
                acc.rod((x, high, z), (x + g, high + g, z + g * 0.5), g, g * 0.6, 4)
            acc.build("crumbs", m({"color": [0.4, 0.5, 0.48], "rough": 0.08, "noise": 0.2, "bevel": 0.0}), root)
        for v in (0.22, 2.23):
            kit.soft(root, "abri_rail", ((a + b) / 2, high + v, zb), (1.4, 0.05, 0.05), post, 0.008, 2)
    kit.soft(root, "abri_roof", ((x0 + x1) / 2, high + 2.45, (zb + zf) / 2), (x1 - x0 + 0.4, 0.09, 1.65), post, 0.03, 3)
    kit.soft(root, "abri_light", ((x0 + x1) / 2, high + 2.395, (zb + zf) / 2), (x1 - x0 - 0.4, 0.012, 0.07), builders.emissive("abri", (0.9, 1.0, 0.97), 7.0 if p.get("lit", True) else 0.0), 0.004, 1)
    seatwood = m({"ph": "wood_planks_grey", "tint": [0.5, 0.36, 0.25], "scale": 1.0, "wet": 0.8, "bevel": 0.002})
    for q in range(4):
        kit.soft(root, "abri_seat", ((x0 + x1) / 2 - 0.3, high + 0.47, zb - 0.16 - q * 0.095), (2.5, 0.03, 0.082), seatwood, 0.008, 2)
    for x in (x0 + 0.75, x1 - 1.35):
        kit.soft(root, "abri_bracket", (x, high + 0.42, zb - 0.28), (0.05, 0.06, 0.4), post, 0.01, 2)
    # the board on its post at the near end
    text = p.get("board")
    if text:
        px = p.get("post", w / 2 - 1.2)
        kit.lathe(root, "sign_post", [(0.09, 0.0), (0.09, 0.03), (0.045, 0.05), (0.045, 3.1), (0.0, 3.12)], post, (px, high, 0), 20)
        kit.soft(root, "sign_box", (px, high + 2.7, 0), (1.5, 0.42, 0.14), post, 0.03, 3)
        for s in (-1, 1):
            q, y = 0.66, high + 2.6
            ob = kit.mesh("sign_board", [(px - s * q, y, s * 0.072), (px + s * q, y, s * 0.072), (px + s * q, y + 2 * q * 16 / 105, s * 0.072), (px - s * q, y + 2 * q * 16 / 105, s * 0.072)], [(0, 1, 2, 3)], m({"manor": "lampjes", "text": text}), root)
            for li in ob.data.polygons[0].loop_indices:
                ob.data.uv_layers[0].data[li].uv = ((0, 0), (1, 0), (1, 1), (0, 1))[ob.data.loops[li].vertex_index]
    if p.get("lit", True):
        ob = street.area_light(root, ((x0 + x1) / 2, high + 2.36, (zb + zf) / 2), 3.4, 0.5, p.get("power", 60.0), (0.9, 1.0, 0.97), "abri")
        ob.rotation_euler = (0, 0, 0)


kit.PROPS.update({"city_tram": city_tram, "halte": halte})
