# damned_waters/tools/blender/street.py
# Purpose: the outdoor set kit (Blender side), for RoomSpecs marked "outdoor": the street and quay
# under him, the canal, the houses on both banks and the shops in them, and the things of an
# Amsterdam canal at night. Built like the rooms: matched to reference photos, dressed in CC0
# scans from Poly Haven (old Dutch brick, painted window frames, bluestone sills, wet brick
# pavers, roof tiles, plane-tree bark), lit by its street lamps, its lit windows and its shops.
#   * house fronts laid out by tools/pipeline/facade.py: brick (leaning forward a little, as
#     Amsterdam's do), white sash windows with glass that reflects the sky, real rooms behind the
#     lit ones (patches of CC0 interior panoramas), moulded cornices on brackets, gables with stone
#     coping, a finial and a hoist beam, chimneys, painted doors on stone stoops;
#   * shopfronts on the ground floor: a glazed front, a lit sign, an awning, a blade sign, the shop
#     inside, and its light spilling onto the pavement (the power is still on; nobody is there);
#   * street lamps with their lanterns alight, Amsterdammertjes (the brown bollards with three
#     crosses), black upright bikes, plane trees (bare, or with October's last leaves), railings,
#     patio heaters, a houseboat, a rowing boat, a hump bridge with bulbs round its arches.
# Coordinates are a prop's local Godot frame (x right, y up, z front), as in builders.part().
#
# ELI5: kit.py furnishes rooms; this furnishes a street. The far bank is real houses, not a painted
# backdrop, so a window across the water can be lit and its light can wobble in the canal.
import math
import random
from pathlib import Path

import bpy

import builders
import facade as layout
import kit
from roomspec import g2b

FONTS = Path("/usr/share/fonts/truetype/dejavu")   # DejaVu (free licence): the shop signs' lettering
BRICKS = ["medieval_red_brick", "red_bricks_04", "red_brick_03", "brick_wall_10", "dark_brick_wall"]
TRIM = {"ph": "distressed_painted_planks", "tint": [0.95, 0.94, 0.9], "scale": 0.4}
FRONTS = [[0.84, 0.81, 0.74], [0.9, 0.9, 0.88], [0.07, 0.16, 0.11], [0.05, 0.05, 0.06], [0.06, 0.09, 0.2], [0.3, 0.06, 0.05],
          [0.36, 0.42, 0.48], [0.6, 0.46, 0.22]]   # painted fronts: cream, white, canal green, black, navy, oxblood, grey-blue, ochre
STONE = {"ph": "large_sandstone_blocks", "tint": [0.5, 0.52, 0.55], "scale": 0.5}
ROOF = {"ph": "grey_roof_tiles", "tint": [0.5, 0.5, 0.53]}
IRON = {"color": [0.02, 0.02, 0.022], "rough": 0.45, "metal": 0.7, "noise": 0.1}
DOORS = [[0.05, 0.16, 0.11], [0.05, 0.05, 0.055], [0.32, 0.05, 0.04], [0.07, 0.1, 0.22], [0.55, 0.52, 0.46]]
CURTAINS = [[0.32, 0.07, 0.05], [0.12, 0.17, 0.1], [0.55, 0.5, 0.4], [0.4, 0.33, 0.22]]
_ROOMS = ["warm_bar"]   # the interiors lit windows may show (set per set from "window_rooms")
FAR = False   # building a street of the next district over, only to be seen in the distance (render_rooms)
TIDE = 0.0    # how high the flood came up the house fronts (m; set per street from "outdoor": {"tide"})
BURNING = False   # (the front being built is on fire: "burning" on a facade)
RUIN = 0.0   # how many of the street's windows the night broke (0..1; an outdoor room's "ruin")


def M(key):
    return builders.material(key)


# ── Mesh helpers (all in a parent's local Godot frame) ─────────────────────────────
def lbox(parent, name, lo, hi, m):
    """A box from local min to max corners; UVs from local coordinates, so bricks run on across boxes."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return kit.mesh(name, v, f, m, parent)


def _rod(a, b, r0, r1, seg):
    """Vertices and faces (from 0) of a tapered round bar from a to b."""
    d = [b[i] - a[i] for i in range(3)]
    L = math.sqrt(sum(c * c for c in d)) or 1e-6
    d = [c / L for c in d]
    up = (0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0)
    s = [d[1] * up[2] - d[2] * up[1], d[2] * up[0] - d[0] * up[2], d[0] * up[1] - d[1] * up[0]]
    sl = math.sqrt(sum(c * c for c in s))
    s = [c / sl for c in s]
    t = [d[1] * s[2] - d[2] * s[1], d[2] * s[0] - d[0] * s[2], d[0] * s[1] - d[1] * s[0]]
    verts, faces = [], []
    for p, r in ((a, r0), (b, r1)):
        for k in range(seg):
            ang = 2 * math.pi * k / seg
            c, sn = math.cos(ang) * r, math.sin(ang) * r
            verts.append(tuple(p[i] + s[i] * c + t[i] * sn for i in range(3)))
    for k in range(seg):
        j = (k + 1) % seg
        faces.append((k, j, seg + j, seg + k))
    faces.append(tuple(range(seg))[::-1])
    faces.append(tuple(range(seg, 2 * seg)))
    return verts, faces


def rod(parent, name, a, b, r0, r1, m, seg=8):
    """A tapered round bar from a to b (radius r0 at a, r1 at b)."""
    v, f = _rod(a, b, r0, r1, seg)
    return kit.mesh(name, v, f, m, parent, smooth=True)


class Acc:
    """Many bars and panels gathered into one mesh (a tree's thousand branches are one object, not a
    thousand: Blender builds it in a blink and Cycles traces it fast)."""

    def __init__(self):
        self.v, self.f = [], []

    def rod(self, a, b, r0, r1, seg=6):
        v, f = _rod(a, b, r0, r1, seg)
        n = len(self.v)
        self.v += v
        self.f += [tuple(i + n for i in face) for face in f]

    def quad(self, p0, p1, p2, p3):
        n = len(self.v)
        self.v += [p0, p1, p2, p3]
        self.f.append((n, n + 1, n + 2, n + 3))

    def leaf(self, stalk, s, yaw, lift, fold):
        """One dead leaf off its stalk: `s` half its width, `lift` from hanging straight down (radians), its halves
        folded up along the rib."""
        out, side = (math.cos(yaw), math.sin(yaw)), (-math.sin(yaw), math.cos(yaw))
        cl, sl = math.cos(lift), math.sin(lift)

        def at(along, across):                       # (the halves rise off the rib, toward the light)
            up = abs(across) * math.sin(fold)
            a, b = along * sl + up * cl, -along * cl + up * sl
            w = across * math.cos(fold)
            return (stalk[0] + out[0] * a + side[0] * w, stalk[1] + b, stalk[2] + out[1] * a + side[1] * w)

        n = len(self.v)
        self.v += [at(0, 0), at(s * 2.3, 0)] + [at(s * q, g * s * k) for g in (1, -1) for q, k in ((0.3, 0.6), (0.95, 0.95), (1.7, 0.5))]
        self.f += [(n, n + 2, n + 3, n + 4, n + 1), (n, n + 1, n + 7, n + 6, n + 5)]

    def box(self, lo, hi):
        """An axis-aligned box from its min to its max corner (a shop's thousand packets: one mesh)."""
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        n = len(self.v)
        self.v += [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        self.f += [tuple(n + i for i in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]

    def build(self, name, m, parent, smooth=True):
        return kit.mesh(name, self.v, self.f, m, parent, smooth=smooth) if self.f else None


def fan_prism(parent, name, poly, c, depth, m, frame):
    """A flat polygon (u, v) swept `depth` along the frame's third axis, filled as a fan from c
    (the polygon must be star-shaped about c: facade.is_star_shaped)."""
    o, U, V, W = frame
    def at(u, v, w):
        return tuple(o[i] + U[i] * u + V[i] * v + W[i] * w for i in range(3))
    n = len(poly)
    verts = [at(u, v, 0) for u, v in poly] + [at(u, v, depth) for u, v in poly] + [at(c[0], c[1], 0), at(c[0], c[1], depth)]
    cb, cf = 2 * n, 2 * n + 1
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [(cb, j, i), (cf, n + i, n + j), (i, j, n + j, n + i)]
    return kit.mesh(name, verts, faces, m, parent)


def ball(parent, name, c, r, m, seg=8):
    prof = [(r * math.sin(math.pi * k / 6), -r * math.cos(math.pi * k / 6)) for k in range(7)]
    return kit.lathe(parent, name, prof, m, at=c, segments=seg)


def room_card(parent, u0, u1, v0, v1, n, room, strength, rng, span_u=0.08, span_v=0.3, shell=None):
    """The room behind a window: a card with a patch of a CC0 interior panorama on it (see
    surfaces.room_card), a different patch for every window. shell: the depth (local z) of the
    wall's inside face; when given, the card is the back of a closed, dark box from there to it (its
    sides, top, floor and back), so the picture can only be seen through the window. Without it, a
    house with no side walls (a stage flat: most of a row, and every house of the next district
    over) showed its rooms from the side or behind as big pictures standing in the street."""
    corners = [(u0, v0, n), (u1, v0, n), (u1, v1, n), (u0, v1, n)]
    ob = builders._mesh_object("room", [g2b(c) for c in corners], [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]],
                               M({"room": room, "strength": strength, "span_u": span_u, "span_v": span_v}), parent)
    ob["room_u"] = rng.random()
    ob["room_v"] = rng.uniform(0.32, 0.4)
    if shell is not None and shell > n:
        # Outside, a dark brick party wall: what shows from the side or behind a house with no walls
        # (flat black read as a hole cut in the night). Inside, the room's own light on its walls:
        # what shows through the window at a slant (dark there, every lit window seen along a street
        # went out).
        dark = M({"ph": "dark_brick_wall", "tint": [0.5, 0.46, 0.43], "scale": 1.0})
        t, e = 0.02, 0.002
        lbox(parent, "room_shell", (u0 - t, v0 - t, n - t), (u1 + t, v1 + t, n - 0.005), dark)   # behind the card
        lbox(parent, "room_shell", (u0 - t, v0 - t, n - t), (u0, v1 + t, shell), dark)           # its sides
        lbox(parent, "room_shell", (u1, v0 - t, n - t), (u1 + t, v1 + t, shell), dark)
        lbox(parent, "room_shell", (u0 - t, v0 - t, n - t), (u1 + t, v0, shell), dark)           # its floor and ceiling
        lbox(parent, "room_shell", (u0 - t, v1, n - t), (u1 + t, v1 + t, shell), dark)
        glow = M({"emit": [1.0, 0.72, 0.46], "strength": 0.16 * strength})
        a, b = u0 + e, u1 - e
        lo, hi = v0 + e, v1 - e
        inner = [((a, lo, n), (a, lo, shell), (a, hi, shell), (a, hi, n)), ((b, lo, n), (b, hi, n), (b, hi, shell), (b, lo, shell)),
                 ((a, lo, n), (b, lo, n), (b, lo, shell), (a, lo, shell)), ((a, hi, n), (a, hi, shell), (b, hi, shell), (b, hi, n))]
        for quad in inner:
            kit.mesh("room_wall", list(quad), [(0, 1, 2, 3)], glow, parent)
    return ob


def text(parent, body, at, size, m, font="DejaVuSans-Bold.ttf", depth=0.01, yaw=0.0, align="CENTER"):
    """Lettering standing up on the facade (facing local +z, or turned `yaw` degrees about up)."""
    cu = bpy.data.curves.new("sign", "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = depth
    p = FONTS / font
    if p.exists():
        cu.font = bpy.data.fonts.load(str(p), check_existing=True)
    cu.materials.append(m)
    ob = bpy.data.objects.new("sign", cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = g2b(at)
    ob.rotation_euler = (math.radians(90), 0.0, math.radians(yaw))
    return ob


def area_light(parent, at, size_x, size_y, power, color, name="spill"):
    """A soft rectangular light in a parent's frame, shining out along its local +z (a shop's
    light falling out of its window onto the pavement)."""
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size_x, size_y
    ld.energy = power
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = g2b(at)
    ob.rotation_euler = (math.radians(-90), 0.0, 0.0)
    hide_panel(ob)
    return ob


def hide_panel(ob):
    """A light lights the set, but its panel is never in the picture: not straight to the lens, nor
    through the glass it stands behind (a shop window, a tram's), nor mirrored in wet stone."""
    ob.visible_camera = False
    ob.visible_transmission = False
    ob.visible_glossy = False


# ── Canal-house fronts ──────────────────────────────────────────────────────────────
FACING = {"south": 0.0, "north": 180.0, "east": 90.0, "west": -90.0}


def facade_frame(f):
    """Where a front stands and how wide it is. Facing south or north it runs along x from "x0" to
    "x1" on the line z = "z"; facing east or west it runs along z from "z0" to "z1" on x = "x". The
    root is at its left-hand end as you face it, so u (along it) runs to the right."""
    facing = f.get("facing", "south")
    y = f.get("y", 0.0)
    if "at" in f:   # anywhere, turned any way ("width", "at": [x, z] of its left-hand end, "yaw"): a canal's bend
        return f["width"], (f["at"][0], y, f["at"][1]), f["yaw"]
    if facing in ("south", "north"):
        return f["x1"] - f["x0"], ((f["x0"] if facing == "south" else f["x1"]), y, f["z"]), FACING[facing]
    return f["z1"] - f["z0"], (f["x"], y, (f["z1"] if facing == "east" else f["z0"])), FACING[facing]


def facade(f, rng):
    """One house front. f: {"x0", "x1", "z" | "z0", "z1", "x", "facing": "south"|"north"|"east"|"west", "storeys": [m, ...] bottom
    up, "bays", "gable": kind, "gable_h", "brick", "lit", "door_bay", "stoop", "lean", "tilt", "plinth",
    "shop": {...}, "skin_below", "holes"}. Facing south it stands on z with its front toward +z (the
    street). "skin_below": up to that height only a thin brick skin goes on (a house the game walks
    in: its rooms have the real walls and windows), with "holes" [{"u0", "u1", "v0", "v1", "arch"}].
    "sides": the house is the end of its row, so its side and back walls go up under its roof (else
    only the front stands, the neighbours hiding the rest; at a corner a side wall would stand in the
    next front's windows)."""
    global BURNING
    BURNING = f.get("burning") or False
    W, at, yaw = facade_frame(f)
    root = builders.empty_at("facade", at, yaw)
    skin = f.get("skin_below", 0.0)
    lean = f.get("lean", 0.0 if skin else rng.uniform(0.25, 1.1))
    root.rotation_euler[0] = math.radians(lean)   # Amsterdam's fronts lean out over the street
    root.rotation_euler[1] = math.radians(f.get("tilt", 0.0))   # and some on their neighbours, sideways
    T = 0.3
    k = rng.uniform(0.78, 1.0)
    tint = f.get("tint", [k, k * rng.uniform(0.97, 1.02), k * rng.uniform(0.97, 1.03)])
    brick_spec = f["paint"] if f.get("paint") else {"ph": f.get("brick") or rng.choice(BRICKS), "tint": tint, "scale": 1.0}
    pr = random.Random("paint %s" % f.get("seed", 1))
    if not f.get("paint") and not f.get("brick") and pr.random() < 0.3:   # near a third of the fronts painted, Amsterdam's colours
        brick_spec = {"color": [c * 0.42 for c in pr.choice(FRONTS)], "rough": 0.75, "noise": 0.4, "noise_scale": 3.0, "grime": 1.2, "streaks": 1.0}      # (paint that has stood in the city's air)
    brick = M(brick_spec)
    tide = f.get("tide", TIDE)
    if tide > 0:   # below the tide line the brick is dark and still wet, the way the water left it
        wet_spec = dict(brick_spec, wet=0.95)
        if "tint" in wet_spec:
            wet_spec["tint"] = [c * 0.5 for c in wet_spec["tint"]]
        if "color" in wet_spec:
            wet_spec["color"] = [c * 0.5 for c in wet_spec["color"]]
        wet_brick = M(wet_spec)
    trim, stone, glass = M(TRIM), M(STONE), M("glass")
    storeys = f["storeys"]
    if f.get("deco"):   # a picture palace, not a canal house (landmarks.deco_front)
        return deco(root, f, W, storeys[0], rng)
    if f.get("classic") and f["classic"].get("fine") and not FAR and not f.get("_plain"):   # the museum on the Rokin, its doors open (museum.front)
        import museum
        museum.front(root, f, W, rng)
        return root
    if f.get("classic"):   # a museum's stone front (landmarks.classic_front)
        import landmarks
        landmarks.classic_front(root, f, W, rng)
        return root
    stoop = f.get("stoop", 0.0)
    shop = f.get("shop")
    g = layout.window_grid(W, storeys, f.get("bays", 3), f.get("win_w", 1.05), None if shop else f.get("door_bay"))
    H = g["height"]
    wins = [w for w in g["windows"] if w[2] >= max(skin, storeys[0] if shop else 0.0)]
    door = g["door"] if not skin and not shop else None
    if door and stoop:
        door = (door[0], door[1], stoop, stoop + 2.4)
    holes = list(wins) + ([door] if door else [])
    if shop:
        holes.append((0.3, W - 0.3, 0.0, min(storeys[0] - 0.7, shop.get("top", 2.8))))
    if f.get("fine") and not FAR and not f.get("_plain"):   # one that is looked at from across the pavement (gevel.py)
        import gevel
        trim, stone, glass = gevel.front(root, f, W, storeys, wins, door, holes, rng)
        if shop:
            gevel.pui(root, f, W, storeys[0], rng, stone, glass)
        top(root, dict(f, crowned=True), W, H, T, M(STONE if f.get("gable", "cornice") == "cornice" else brick_spec), trim, stone, rng)
        if f.get("sides") and not (shop or {}).get("enter"):
            side_walls(root, f, W, H, T, brick)
        return root
    # the brick: full thickness above the skin line, cut round the windows, the door and the shop
    for u0, u1, v0, v1 in layout.cut_rects(W, H - skin, [(a, b, max(c - skin, 0.0), d - skin) for a, b, c, d in holes]):
        a, b = v0 + skin, v1 + skin
        if tide > a:   # (split at the tide line)
            lbox(root, "brick_wet", (u0, a, -T), (u1, min(b, tide), 0.0), wet_brick)
            a = tide
        if b > a:
            lbox(root, "brick", (u0, a, -T), (u1, b, 0.0), brick)
    if skin > 0:   # the thin skin over the rooms' own wall, around their openings
        sh = [(h["u0"], h["u1"], h["v0"], h["v1"]) for h in f.get("holes", [])]
        for u0, u1, v0, v1 in layout.cut_rects(W, skin, sh):
            lbox(root, "skin", (u0, v0, 0.0), (u1, v1, 0.025), brick)
        for h in f.get("holes", []):
            if h.get("stone"):   # sandstone round it: a sill, blocks up the sides, a flat arch with its keystone
                a, b, c, e = h["u0"], h["u1"], h["v0"], h["v1"]
                if c > 0:
                    lbox(root, "sill", (a - 0.1, c - 0.13, 0.0), (b + 0.1, c, 0.11), stone)
                for x0, x1 in ((a - 0.13, a), (b, b + 0.13)):
                    lbox(root, "jamb", (x0, c, 0.0), (x1, e, 0.05), trim)
                lbox(root, "head", (a - 0.13, e, 0.0), (b + 0.13, e + 0.2, 0.055), trim)
                lbox(root, "keystone", ((a + b) / 2 - 0.09, e - 0.02, 0.0), ((a + b) / 2 + 0.09, e + 0.25, 0.085), stone)
            if h.get("arch"):   # fill the corners above the arch, as the room's spandrels are
                r = (h["u1"] - h["u0"]) / 2
                uc, ys = (h["u0"] + h["u1"]) / 2, h["v1"] - r
                for sgn, corner in ((-1, h["u0"]), (1, h["u1"])):
                    arc = [(uc + sgn * r * math.cos(math.pi / 2 * i / 8), ys + r * math.sin(math.pi / 2 * i / 8)) for i in range(9)]
                    kit.prism(root, "skin_arch", [(corner, h["v1"])] + arc, 0.025, brick, ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
            if h["v0"] > 0.2:   # a stone sill under the house's own window, so it reads from the street
                lbox(root, "sill", (h["u0"] - 0.06, h["v0"] - 0.07, 0.0), (h["u1"] + 0.06, h["v0"], 0.09), stone)
    elif f.get("plinth", rng.random() < 0.35) and not shop:   # the bottom metre tarred black against the wet
        for u0, u1, v0, v1 in layout.cut_rects(W, 0.85, [(a, b, c, d) for a, b, c, d in holes if c < 0.85]):
            lbox(root, "plinth", (u0, v0, 0.0), (u1, v1, 0.01), M({"color": [0.02, 0.02, 0.022], "rough": 0.55, "noise": 0.25}))
    for u0, u1, v0, v1 in wins:
        window(root, u0, u1, v0, v1, T, trim, stone, glass, rng, f.get("lit", 0.2), f.get("shutters", False))
    if door:
        front_door(root, door, stoop, trim, stone, glass, rng, f.get("lit", 0.2))
    if shop:
        shopfront(root, f, W, storeys[0], rng)
    if f.get("metro"):   # a metro station's way in: canopy, name, the sign on its pole
        import landmarks
        landmarks.metro_front(root, f, W, storeys[0], rng)
    if f.get("flags"):   # a grand hotel's flags out over the street
        import landmarks
        landmarks.hotel_flags(root, W, storeys[0] + 0.5, f["flags"])
    if f.get("street_sign"):   # the city's red name plate: white letters and three white crosses
        ss = f["street_sign"]
        u, v = ss.get("u", 0.8), ss.get("v", 2.9)
        lbox(root, "street_sign", (u - 0.62, v - 0.13, 0.0), (u + 0.62, v + 0.13, 0.025), M({"color": [0.42, 0.025, 0.025], "rough": 0.35, "noise": 0.05}))
        white = M({"color": [0.85, 0.85, 0.82], "rough": 0.4, "noise": 0.02})
        text(root, ss["text"], (u + 0.1, v, 0.026), 0.15, white, depth=0.002)
        text(root, "XXX", (u - 0.48, v, 0.026), 0.07, white, depth=0.002)
    top(root, f, W, H, T, brick, trim, stone, rng)
    if (f.get("sides") or f.get("_plain")) and not skin and not (shop or {}).get("enter"):
        side_walls(root, f, W, H, T, brick)
    return root


def side_walls(root, f, W, H, T, brick, depth=9.7):
    """A house that can be seen from the side (the end of its row, or taller than its neighbours): its own walls back under its roof."""
    hs = H + 0.95 if f.get("gable", "cornice") == "cornice" else H
    lbox(root, "side_wall", (0.0, 0.0, -depth), (0.3, hs, -T), brick)
    lbox(root, "side_wall", (W - 0.3, 0.0, -depth), (W, hs, -T), brick)
    lbox(root, "back_wall", (0.0, 0.0, -depth), (W, hs, -depth + 0.3), brick)


def window(root, u0, u1, v0, v1, T, trim, stone, glass, rng, lit, shutters):
    """A sash window: the white frame set back in the brick, glazing bars, the glass, the room
    behind (lit or dark), maybe curtains, a stone sill and lintel, maybe shutters."""
    d0 = -0.11
    for a, b, c, e in ((u0, u0 + 0.06, v0, v1), (u1 - 0.06, u1, v0, v1), (u0, u1, v0, v0 + 0.07), (u0, u1, v1 - 0.06, v1),
                       (u0, u1, v0 + (v1 - v0) * 0.52, v0 + (v1 - v0) * 0.52 + 0.045),
                       ((u0 + u1) / 2 - 0.016, (u0 + u1) / 2 + 0.016, v0, v1)):
        lbox(root, "sash", (a, c, d0 - 0.05), (b, e, d0), trim)
    for fr in (0.26, 0.78):
        vv = v0 + (v1 - v0) * fr
        lbox(root, "bar", (u0, vv - 0.01, d0 - 0.04), (u1, vv + 0.01, d0 - 0.015), trim)
    if BURNING:   # alight inside: fire filling the opening, its light on the sill and the street, soot up the brick
        t = random.Random(f"fire {u0:.2f} {v0:.2f}")
        if t.random() < 0.75:
            import manor
            manor.fab("window_fire", [(u0, v0, -T), (u1, v0, -T), (u1, v1, -T), (u0, v1, -T)], [(0, 1, 2, 3)], {"manor": "blaze", "strength": 14.0 if BURNING != "flames" else 7.0}, root)
            if BURNING == "flames":
                flames(root, u0, u1, v0, v1, t)
            ld = bpy.data.lights.new("window_fire", "AREA")
            ld.shape, ld.size, ld.size_y = "RECTANGLE", u1 - u0, v1 - v0
            ld.color, ld.energy = (1.0, 0.38, 0.09), t.uniform(260, 520) * (0.35 if BURNING == "flames" else 1.0)
            ob = bpy.data.objects.new("window_fire", ld)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent, ob.location, ob.rotation_euler = root, g2b(((u0 + u1) / 2, (v0 + v1) / 2, 0.12)), (math.radians(90), 0, 0)
            ob.visible_camera = False
            manor.fab("soot", [(u0 - 0.1, v1 - 0.1, 0.012), (u1 + 0.1, v1 - 0.1, 0.012), (u1 + 0.35, v1 + 1.5, 0.012), (u0 - 0.35, v1 + 1.5, 0.012)], [(0, 1, 2, 3)], {"manor": "sooted"}, root)
            return
    wreck = random.Random(f"wreck {u0:.2f} {v0:.2f} {root.location.x:.1f}").random() if RUIN else 1.0
    if wreck < RUIN:   # stove in: no glass but a few teeth of it, the dark behind, a curtain sucked out over the sill
        t = random.Random(f"teeth {u0:.2f} {v0:.2f}")
        teeth = []
        for _ in range(9):
            x, up = t.uniform(u0 + 0.08, u1 - 0.08), t.random() < 0.6
            y, k = (v0 + 0.07, 1) if up else (v1 - 0.06, -1)
            z = d0 - 0.03
            teeth += [(x - 0.07, y, z), (x + 0.07, y, z), (x + t.uniform(-0.05, 0.05), y + k * t.uniform(0.1, 0.38), z)]
        kit.mesh("shards", teeth, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(9)], glass, root)
        if wreck < RUIN * 0.28:
            lost_curtain(root, u0, u1, v0, t)
        lit = 0.0
    else:
        lbox(root, "glass", (u0, v0, d0 - 0.032), (u1, v1, d0 - 0.028), glass)
    on = rng.random() < lit
    room_card(root, u0 - 0.15, u1 + 0.15, v0 - 0.15, v1 + 0.15, -T - 0.7, rng.choice(_ROOMS), rng.uniform(0.9, 1.8) if on else 0.03, rng,
              shell=-T)
    if rng.random() < 0.55:   # curtains, half drawn
        cw = (u1 - u0) * rng.uniform(0.16, 0.38)
        cm = M({"color": rng.choice(CURTAINS), "rough": 0.95, "noise": 0.3})
        lbox(root, "curtain", (u0, v0, -T - 0.25), (u0 + cw, v1, -T - 0.22), cm)
        lbox(root, "curtain", (u1 - cw, v0, -T - 0.25), (u1, v1, -T - 0.22), cm)
    kit.soft(root, "sill", ((u0 + u1) / 2, v0 - 0.045, 0.01), (u1 - u0 + 0.14, 0.09, 0.16), stone, 0.015, 2)
    lbox(root, "lintel", (u0 - 0.04, v1, -0.01), (u1 + 0.04, v1 + 0.11, 0.015), stone)
    if shutters:   # wooden shutters, open against the brick (the warehouses' kind)
        sm = M({"ph": "distressed_painted_planks", "tint": rng.choice([[0.08, 0.2, 0.12], [0.35, 0.06, 0.04], [0.06, 0.06, 0.07]])})
        sw = (u1 - u0) / 2
        for a in (u0 - sw - 0.03, u1 + 0.03):
            lbox(root, "shutter", (a, v0, 0.0), (a + sw, v1, 0.04), sm)


def flames(root, u0, u1, v0, v1, r):
    """Out from under a window's head and up the wall over it, from behind the bars: at some windows, not at all of them."""
    if r.random() < 0.35:
        return
    for i in range(2):
        w, z = (u1 - u0) * r.uniform(0.8, 1.0), -0.08 + 0.12 * i
        c, foot, top = (u0 + u1) / 2 + r.uniform(-0.06, 0.06), v1 - (v1 - v0) * r.uniform(0.25, 0.5), v1 + r.uniform(0.35, 1.15)
        tongue(root, c, w, foot, top, z, 0.2, r)


def tongue(root, x, w, foot, top, z, lean, r):
    """One card of flame, upright, its foot at `foot`; its top `lean` metres further out."""
    ob = kit.mesh("vlam", [(x - w / 2, foot, z), (x + w / 2, foot, z), (x + w / 2, top, z + lean), (x - w / 2, top, z + lean)], [(0, 1, 2, 3)], M({"manor": "vlam", "seed": r.randrange(1, 60), "strength": 2.2}), root)
    for lo, uv in zip(ob.data.uv_layers[0].data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lo.uv = uv
    ob.visible_shadow = False


def lost_curtain(root, u0, u1, v0, r):
    """A curtain the wind took out through the broken window: gathered where it drags over the sill, then
    hanging soaked against the brick in deep folds, its hem in rags."""
    import manor
    from mathutils import noise
    n, k, L = 24 if FAR else 54, 16 if FAR else 32, r.uniform(0.9, 1.8)
    mid, W, folds, ph, lean = u0 + (u1 - u0) * r.uniform(0.3, 0.7), (u1 - u0) * r.uniform(0.3, 0.42), r.randint(6, 9), r.random() * 60, r.uniform(-0.22, 0.22)
    vs, hole = [], set()
    for j in range(k + 1):
        q = j / k
        for i in range(n + 1):
            a = i / n - 0.5
            rag = 1.0 - 0.3 * abs(noise.noise((a * 5, ph, 1))) - 0.12 * abs(noise.noise((a * 23, ph, 2)))
            s = q * (L * rag + 0.5)                                          # how far down the cloth, from inside the room
            if s < 0.42:                                                     # up from inside, to the sill
                y, z = v0 + 0.3 * (1 - s / 0.42) ** 1.6 + 0.015, -0.2 + 0.3 * (s / 0.42)
            else:
                y, z = v0 + 0.015 - (s - 0.42), 0.1 + 0.03 * math.exp(-(s - 0.42) * 6)
            pinch = 0.42 + 0.58 * min(1.0, abs(s - 0.42) / 0.75) ** 0.8      # drawn together on the sill, opening below
            fold = math.sin(a * math.tau * folds + 1.3 * noise.noise((a * 3, s * 1.2, ph)))
            z += (0.016 + 0.03 * min(1.0, max(0.0, s - 0.3))) * fold + 0.02 * noise.noise((a * 4, s * 2.5, ph + 5))
            x = mid + a * W * pinch + 0.012 * math.cos(a * math.tau * folds * 2) + lean * max(0.0, s - 0.42) ** 1.4 + 0.03 * noise.noise((s * 1.6, ph, 3))
            vs.append((x, y, max(z, 0.022) if s > 0.42 else z))
            if q > 0.5 and noise.noise((a * 9, s * 3.4, ph + 20)) > 0.5:     # torn through here and there
                hole.add((j, i))
    c = n + 1
    faces = [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(k) for i in range(n) if (j, i) not in hole]
    tone = r.choice([[0.2, 0.18, 0.145], [0.13, 0.05, 0.035], [0.07, 0.085, 0.06], [0.16, 0.13, 0.09]])
    manor.fab("lost_curtain", vs, faces, {"ph": "rough_linen", "mono": 1.0, "tint": tone, "bevel": 0.0, "grime": 0.8, "dry": True}, root, 180)


def front_door(root, door, stoop, trim, stone, glass, rng, lit):
    """A panelled front door set back in a white frame, a fanlight above it, a stone stoop."""
    u0, u1, v0, v1 = door
    paint = M({"ph": "distressed_painted_planks", "tint": rng.choice(DOORS), "scale": 0.5})
    lbox(root, "door", (u0, v0, -0.22), (u1, v1 - 0.55, -0.18), paint)
    for pv in (0.25, 0.62):   # raised panels
        cy = v0 + (v1 - 0.55 - v0) * pv
        kit.soft(root, "door_panel", ((u0 + u1) / 2, cy, -0.17), ((u1 - u0) * 0.66, (v1 - v0) * 0.26, 0.03), paint, 0.01, 2)
    lbox(root, "fanlight", (u0, v1 - 0.55, -0.2), (u1, v1, -0.19), glass)
    room_card(root, u0, u1, v1 - 0.55, v1, -0.6, rng.choice(_ROOMS), 1.2 if rng.random() < lit * 2 else 0.03, rng, shell=-0.21)
    for i in range(1, 4):
        uu = u0 + (u1 - u0) * i / 4
        lbox(root, "fan_bar", (uu - 0.012, v1 - 0.55, -0.2), (uu + 0.012, v1, -0.17), trim)
    for a, b, c, e in ((u0 - 0.1, u0, v0, v1 + 0.12), (u1, u1 + 0.1, v0, v1 + 0.12), (u0, u1, v1, v1 + 0.12), (u0, u1, v1 - 0.6, v1 - 0.55)):
        lbox(root, "door_frame", (a, c, -0.18), (b, e, 0.03), trim)
    rod(root, "door_knob", ((u0 + u1) / 2, v0 + 1.05, -0.17), ((u0 + u1) / 2, v0 + 1.05, -0.1), 0.03, 0.035, M("brass"))
    if stoop:
        for s in range(3):
            h0 = stoop * s / 3
            kit.soft(root, "stoop", ((u0 + u1) / 2, h0 + stoop / 6, (1.0 - s * 0.3) / 2), (u1 - u0 + 1.0, stoop / 3, 1.0 - s * 0.3),
                     stone, 0.012, 2)
        for sx in (u0 - 0.5, u1 + 0.5):
            rod(root, "stoop_rail", (sx, stoop, 0.95), (sx, stoop + 0.9, 0.95), 0.015, 0.015, M(IRON))
            rod(root, "stoop_rail", (sx, stoop + 0.9, 0.95), (sx, stoop + 0.9, 0.05), 0.015, 0.015, M(IRON))


def top(root, f, W, H, T, brick, trim, stone, rng):
    """The top of the front: a moulded cornice on brackets with a roof and chimneys behind, or a
    gable with stone coping, a round window, a hoist beam and a finial."""
    kind = f.get("gable", "cornice")
    roof_m = M(ROOF)
    if kind == "cornice" and f.get("crowned"):       # (gevel.py has made the cornice itself: the roof behind it)
        fan_prism(root, "roof", [(-W / 2, 0.0), (W / 2, 0.0), (0.0, 3.0)], (0.0, 0.5), -9.0, roof_m, ((W / 2, H + 0.9, -T - 0.2), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
        for i in range(rng.choice([1, 2])):
            u = W * rng.uniform(0.2, 0.8)
            lbox(root, "chimney", (u - 0.35, H + 1.5, -3.5), (u + 0.35, H + 4.3, -2.8), M({"ph": "dark_brick_wall", "tint": [0.5, 0.46, 0.43]}))
            lbox(root, "chimney_cap", (u - 0.42, H + 4.3, -3.57), (u + 0.42, H + 4.42, -2.73), stone)
        return
    if kind == "cornice":
        for name, v0, v1, n1, r in (("fascia", H - 0.2, H, 0.05, 0.01), ("bed_mould", H, H + 0.09, 0.13, 0.02),
                                    ("corona", H + 0.09, H + 0.3, 0.42, 0.03), ("cyma", H + 0.3, H + 0.38, 0.46, 0.04)):
            kit.soft(root, name, (W / 2, (v0 + v1) / 2, (n1 - T) / 2), (W + 0.2, v1 - v0, n1 + T), trim, r, 3)
        n = max(2, int(W / 0.75))
        for i in range(n + 1):   # the brackets under the corona
            u = 0.12 + (W - 0.24) * i / n
            kit.soft(root, "console", (u, H - 0.02, 0.17), (0.09, 0.2, 0.26), trim, 0.02, 2)
        lbox(root, "attic", (0.0, H + 0.38, -T), (W, H + 0.95, 0.0), brick)
        fan_prism(root, "roof", [(-W / 2, 0.0), (W / 2, 0.0), (0.0, 3.0)], (0.0, 0.5), -9.0, roof_m,
                  ((W / 2, H + 0.95, -T - 0.4), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
        for i in range(rng.choice([1, 2])):   # chimneys on the roof
            u = W * rng.uniform(0.2, 0.8)
            lbox(root, "chimney", (u - 0.35, H + 1.5, -3.5), (u + 0.35, H + 4.3, -2.8), brick)
            lbox(root, "chimney_cap", (u - 0.42, H + 4.3, -3.57), (u + 0.42, H + 4.42, -2.73), stone)
        return
    hg = f.get("gable_h", rng.uniform(3.0, 4.2))
    lbox(root, "string_course", (-0.04, H - 0.12, -T), (W + 0.04, H, 0.07), stone)
    poly = layout.gable_outline(kind, W, hg)
    fan_prism(root, "gable", poly, (0.0, 0.2), -T, brick, ((W / 2, H, 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    coping = [(u + (0.07 if u > 0 else -0.07 if u < 0 else 0.0), v + 0.08) for u, v in poly]
    coping[0], coping[-1] = (poly[0][0] - 0.07, 0.0), (poly[-1][0] + 0.07, 0.0)
    fan_prism(root, "coping", coping, (0.0, 0.2), -T + 0.05, stone, ((W / 2, H, -0.03), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    gw, gy = 0.75, H + hg * 0.3
    lbox(root, "gable_window", (W / 2 - gw / 2, gy, 0.0), (W / 2 + gw / 2, gy + 1.0, 0.012), M("glass"))
    lbox(root, "gable_window_back", (W / 2 - gw / 2, gy, -0.01), (W / 2 + gw / 2, gy + 1.0, 0.0), M({"color": [0.01, 0.01, 0.012], "rough": 0.9}))
    for a, b, c, e in ((-gw / 2 - 0.07, -gw / 2, 0.0, 1.0), (gw / 2, gw / 2 + 0.07, 0.0, 1.0),
                       (-gw / 2 - 0.07, gw / 2 + 0.07, -0.08, 0.0), (-gw / 2 - 0.07, gw / 2 + 0.07, 1.0, 1.07), (-0.015, 0.015, 0.0, 1.0)):
        lbox(root, "gable_frame", (W / 2 + a, gy + c, 0.0), (W / 2 + b, gy + e, 0.04), trim)
    wood = M({"ph": "dark_wood", "tint": [0.3, 0.24, 0.2]})
    hb = H + hg * 0.7
    lbox(root, "hoist_beam", (W / 2 - 0.09, hb, -0.2), (W / 2 + 0.09, hb + 0.2, 0.85), wood)
    rod(root, "hoist_hook", (W / 2, hb, 0.75), (W / 2, hb - 0.35, 0.75), 0.012, 0.012, M(IRON))
    apex = max(v for _, v in poly)
    kit.lathe(root, "finial", [(0.0, 0.0), (0.12, 0.0), (0.12, 0.05), (0.06, 0.1), (0.14, 0.25), (0.1, 0.38), (0.04, 0.42),
                               (0.06, 0.48), (0.0, 0.56)], stone, at=(W / 2, H + apex + 0.08, -0.15), segments=12)
    fan_prism(root, "roof", [(-W / 2 + 0.2, 0.0), (W / 2 - 0.2, 0.0), (0.0, hg * 0.8)], (0.0, 0.3), -10.0, roof_m,
              ((W / 2, H, -T - 0.05), (1, 0, 0), (0, 1, 0), (0, 0, 1)))


def shopfront(root, f, W, s0, rng):
    """The ground floor as a shop, a café or a coffeeshop: a glazed front in a painted frame on a
    stall riser, a glass door, the shop inside (a CC0 interior panorama), its name lit on the fascia,
    a blade sign, maybe an awning; and its light falling out onto the pavement.
    f["shop"]: {"name", "kind", "room", "frame": rgb, "sign": rgb, "awning": [rgb, rgb], "blade": text,
    "door_bay", "power"}."""
    sh = f["shop"]
    u0, u1, n, top_v = layout.shop_bays(W, s0, sh.get("top", 2.8))
    riser = 0.42
    frame = M({"color": sh.get("frame", [0.03, 0.045, 0.035]), "rough": 0.35, "noise": 0.12})
    glass = M("glass")
    door_i = min(sh.get("door_bay", n // 2), n - 1)
    # A shop he can walk into ("enter"): the real room is built behind the glass (its own RoomSpec),
    # and the door bay is left open for the game's glass door. Seen from the next district over
    # (FAR), where that room isn't built, it is a shop like any other.
    enter = sh.get("enter") and not FAR
    da, db = u0 + (u1 - u0) * door_i / n, u0 + (u1 - u0) * (door_i + 1) / n
    for a, b in ((u0, da), (db, u1)) if enter else ((u0, u1),):
        if b - a > 0.02:
            lbox(root, "riser", (a, 0.0, -0.2), (b, riser, -0.12), frame)
    for i in range(n + 1):   # posts
        uu = u0 + (u1 - u0) * i / n
        lbox(root, "shop_post", (uu - 0.05, 0.0, -0.2), (uu + 0.05, top_v, -0.08), frame)
    lbox(root, "shop_head", (u0, top_v - 0.1, -0.2), (u1, top_v, -0.06), frame)
    lbox(root, "transom_bar", (u0, top_v - 0.55, -0.2), (u1, top_v - 0.5, -0.1), frame)
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n + 0.05, u0 + (u1 - u0) * (i + 1) / n - 0.05
        bottom = 0.0 if i == door_i else riser
        if enter and i == door_i:   # the transom light over the open door only; the game hangs the door
            lbox(root, "shop_glass", (a, top_v - 0.5, -0.165), (b, top_v - 0.1, -0.16), glass)
            continue
        if i in sh.get("smashed", []):   # put in by looters: a jagged corner left, the rest on the pavement
            left = Acc()
            left.quad((a, bottom, -0.163), (a + (b - a) * 0.35, bottom, -0.163), (a, bottom + (top_v - bottom) * 0.4, -0.163), (a, bottom, -0.163))
            left.quad((b, top_v - 0.1, -0.163), (b - (b - a) * 0.5, top_v - 0.1, -0.163), (b, top_v - 0.1 - (top_v - bottom) * 0.3, -0.163), (b, top_v - 0.1, -0.163))
            left.build("shop_glass_left", glass, root, smooth=False)
            import aftermath
            shards = builders.empty_at("shards", (0.0, 0.0, 0.0), 0.0)
            shards.parent = root
            shards.location = g2b(((a + b) / 2, 0.0, 0.0))
            aftermath.broken_glass(shards, {"seed": i + 31}, b - a + 0.6, 0.0, 1.4)
            continue
        lbox(root, "shop_glass", (a, bottom, -0.165), (b, top_v - 0.1, -0.16), glass)
        if i == door_i:   # the glass door: a frame and a long brass push bar
            for c, e in ((a, a + 0.08), (b - 0.08, b)):
                lbox(root, "door_stile", (c, 0.0, -0.17), (e, top_v - 0.55, -0.14), frame)
            lbox(root, "door_rail", (a, 0.0, -0.17), (b, 0.12, -0.14), frame)
            rod(root, "push_bar", (b - 0.16, 0.8, -0.11), (b - 0.16, 1.5, -0.11), 0.015, 0.015, M("brass"))
    if not enter:
        room_card(root, u0 - 0.2, u1 + 0.2, -0.1, top_v + 0.2, -1.6, sh.get("room", "warm_bar"), sh.get("glow", 1.6), rng,
                  span_u=0.06 * W, span_v=0.32, shell=-0.21)
    # the shop's light out through its window, warm, onto the pavement and whatever stands there
    area_light(root, (W / 2, top_v * 0.55, -0.5), u1 - u0 - 0.2, top_v * 0.8, sh.get("power", 90.0) * W,
               tuple(sh.get("light", (1.0, 0.72, 0.45))))
    # the fascia board with the name lit on it: big enough to read across the square, and lit no
    # brighter than a real one (brighter, the bloom smears the letters into a bar)
    fh = min(0.8, s0 - top_v - 0.15)
    lbox(root, "fascia", (0.15, top_v, -0.05), (W - 0.15, top_v + fh, 0.08), frame)
    sign_m = builders.emissive("sign_" + sh.get("name", "shop")[:12], tuple(sh.get("sign", (1.0, 0.85, 0.6))), sh.get("sign_strength", 1.5))
    size = min(fh * 0.5, 1.2 * (W - 0.6) / max(len(sh.get("name", "x")), 1))   # (a real fascia's letters: a hand high, not a sign's worth)
    import city
    if sh.get("neon"):   # bent glass tube, the way the bars and clubs do it
        city.neon_text(root, sh["name"], (W / 2, top_v + fh * 0.5, 0.12), size, sh.get("sign", (1.0, 0.3, 0.6)), sh.get("sign_strength", 5.0),
                       font=sh.get("font", "DejaVuSans-Bold.ttf"), tube=size * 0.03)
    else:
        text(root, sh.get("name", "CAFÉ"), (W / 2, top_v + fh * 0.5, 0.09), size, sign_m, font=sh.get("font", "DejaVuSerif-Bold.ttf"))
    pane = (door_i + 1) % n if n > 1 else 0   # a little neon hung in a window that isn't the door
    if sh.get("window_neon", True):
        word = sh.get("window_word") or {"coffeeshop": "OPEN", "bar": "BIER", "restaurant": "OPEN", "hotel": ""}.get(sh.get("kind"), "OPEN")
        if word:
            a = u0 + (u1 - u0) * (pane + 0.5) / n
            col = sh.get("window_color") or ((1.0, 0.15, 0.1) if word == "OPEN" else (1.0, 0.55, 0.12))
            city.neon_text(root, word, (a, top_v - 1.05, -0.32), 0.24, col, 5.0, font="DejaVuSans-Bold.ttf", tube=0.008)
    if sh.get("blade"):   # a blade sign out over the pavement, lit, both faces
        bu = W - 0.2
        rod(root, "blade_arm", (bu, top_v + 1.25, 0.0), (bu, top_v + 1.25, 0.95), 0.02, 0.02, M(IRON))
        lbox(root, "blade", (bu - 0.04, top_v + 0.45, 0.2), (bu + 0.04, top_v + 1.2, 0.9), frame)
        for sgn in (-1, 1):
            text(root, sh["blade"], (bu + sgn * 0.045, top_v + 0.82, 0.55), 0.13, sign_m, yaw=90 * sgn,
                 font=sh.get("font", "DejaVuSerif-Bold.ttf"))
    if sh.get("shutter"):   # the roller shutter pulled down over the glass ("shutter": how far, 0..1), ribbed steel
        drop = sh["shutter"]
        steel = M({"color": [0.42, 0.44, 0.46], "rough": 0.45, "metal": 0.7, "noise": 0.35})
        y0 = top_v - (top_v - 0.0) * drop
        lbox(root, "shutter_box", (u0 - 0.05, top_v - 0.05, -0.12), (u1 + 0.05, top_v + 0.25, 0.1), steel)
        slats = M({"ph": sh.get("shutter_look", "painted_metal_shutter"), "tint": sh.get("shutter_tint", [0.8, 0.82, 0.85]), "scale": 1.0})
        lbox(root, "shutter", (u0, y0, -0.06), (u1, top_v, -0.04), slats)
        lbox(root, "shutter_bar", (u0, y0, -0.075), (u1, y0 + 0.05, -0.035), steel)
        if sh.get("tag"):   # sprayed on it
            text(root, sh["tag"], ((u0 + u1) / 2, (y0 + top_v) / 2, -0.02), 0.32, M({"color": list(sh.get("tag_color", (0.75, 0.05, 0.05))), "rough": 0.6}),
                 font="DejaVuSans-Bold.ttf", depth=0.0)
    if sh.get("cross"):   # an apotheek: the green neon cross out over the pavement
        import landmarks
        landmarks.green_cross(root, (W - 0.2, top_v + 1.0, 0.75))
    awning(root, sh, u0, u1, top_v, rng)


def awning(root, sh, u0, u1, top_v, rng):
    """A striped canvas awning, wound out on its arms ("awning": its two colours; "awning_fallen": m one end hangs)."""
    if sh.get("awning"):   # a striped canvas awning, wound out: real canvas (a weave, stains), sagging
        c_a, c_b = sh["awning"]   # between its arms, a scalloped valance along its front
        cloth = M({"pattern": "stripes", "colors": [[c * 0.82 for c in c_a], [c * 0.82 for c in c_b]], "width": 0.24, "canvas": True, "grime": 1.5, "streaks": 1.3})
        a = Acc()
        out, drop = sh.get("awning_out", 1.4), 0.55
        sag = 0.05 + 0.03 * rng.random()
        fell = sh.get("awning_fallen", 0.0)   # (m: its far arm has let go, and that end hangs down the front)

        def pt(t, s_):   # t across the shop (0..1), s_ down the slope (0..1)
            low = fell * t ** 1.7 * s_
            return (u0 + (u1 - u0) * t, top_v + 0.05 - drop * s_ - low - (sag + 0.12 * fell * t) * math.sin(math.pi * t) * math.sin(math.pi * s_), 0.02 + (out - 0.02) * s_ * (1 - 0.55 * min(1.0, fell) * t ** 1.7))
        nu, nv = 14, 6
        for i in range(nu):
            for j in range(nv):
                a.quad(pt(i / nu, j / nv), pt((i + 1) / nu, j / nv), pt((i + 1) / nu, (j + 1) / nv), pt(i / nu, (j + 1) / nv))
        nsc = max(3, int((u1 - u0) / 0.32))
        for k in range(nsc):   # the valance: a scallop to each stripe pair, hanging at the front
            ua, ub = u0 + (u1 - u0) * k / nsc, u0 + (u1 - u0) * (k + 1) / nsc
            for m in range(6):
                t0, t1 = m / 6, (m + 1) / 6
                xa, xb = ua + (ub - ua) * t0, ua + (ub - ua) * t1
                (_, ya, za), (_, yb, zb) = (pt((q - u0) / (u1 - u0), 1.0) for q in (xa, xb))
                a.quad((xa, ya, za), (xb, yb, zb), (xb, yb - 0.13 - 0.07 * math.sin(math.pi * t1), zb),
                       (xa, ya - 0.13 - 0.07 * math.sin(math.pi * t0), za))
        a.build("awning", cloth, root, smooth=True)
        for uu in (u0 + 0.05, u1 - 0.05):
            _, ye, ze = pt((uu - u0) / (u1 - u0), 1.0)
            rod(root, "awning_arm", (uu, top_v - 0.6, 0.0), (uu, ye, ze - 0.05), 0.012, 0.012, M(IRON))


def deco(root, f, W, s0, rng):
    """A cinema front: its glazed doors between two towers (the shopfront's, set in by the towers'
    width, so its door bay is facade.shop_door(W - 2 * tower_w) along from the first tower), the tiled
    wall round them up to the marquee, the rest landmarks.deco_front."""
    import landmarks
    if f["deco"].get("palace") and not FAR:      # (one that is stood in front of)
        import paleis
        return paleis.front(root, f, W, s0, rng)
    tw = f["deco"].get("tower_w", 3.2)
    tiles = M(f["deco"].get("tiles", {"color": [0.62, 0.66, 0.56], "rough": 0.35, "noise": 0.1}))
    top_v = layout.shop_bays(W - 2 * tw, s0, f["shop"].get("top", 2.8))[3]
    lbox(root, "deco_band", (tw, top_v, -0.4), (W - tw, s0, -0.05), tiles)
    for u0, u1 in ((tw, tw + 0.3), (W - tw - 0.3, W - tw)):
        lbox(root, "deco_pier", (u0, 0.0, -0.4), (u1, top_v, 0.0), tiles)
    doors = builders.empty_at("cinema_doors", (0.0, 0.0, 0.0), 0.0)
    doors.parent = root
    doors.location = g2b((tw, 0.0, 0.0))
    shopfront(doors, f, W - 2 * tw, s0, rng)
    landmarks.deco_front(root, f, W, s0, rng)
    return root


def facade_row(x_from, x_to, z, facing, rng, row=None, y=0.0):
    """A row of canal houses from x_from to x_to on the line z (facing south or north), or from z
    x_from to x_to on the line x = z (facing east or west): random widths, heights and gables, their
    street at height y. row: {"lit", "shops": fraction of ground floors that are shops, "shop_kinds",
    "row_ends": "start" | "end" | "both": close that end house's walls (a row ending in open space),
    "fine": built to be looked at from thirty metres off; "paint": how many fronts are painted (0.12);
    "solid": every house has its side walls (a row seen from the side, where a tall one stands clear of its neighbours),
    "lean": [lo, hi] degrees out over the street and "tilt": up to that many sideways (houses on
    piles that have settled every way, as along the Damrak)}."""
    row = row or {}
    along_z = facing in ("east", "west")
    ends = row.get("row_ends", "")
    x = x_from
    while x < x_to:
        w = rng.uniform(5.0, 9.5)
        kind = rng.choice(["neck", "neck", "bell", "step", "cornice", "spout", "cornice"]) if w < 8.5 else "cornice"
        n = rng.choice([4, 4, 5, 3])
        storeys = [rng.uniform(3.4, 3.9)] + [rng.uniform(2.9, 3.3) for _ in range(n - 1)]
        bays = 3 if w < 7.5 else 5 if w > 8.6 else 4
        f = {"y": y, "facing": facing, "storeys": storeys, "bays": bays, "gable": kind,
             "door_bay": rng.randrange(bays), "stoop": rng.choice([0.0, 0.5, 0.75]), "lit": row.get("lit", 0.2)}
        span, last = layout.row_span(x, w, x_to)   # the last house ends where the row does, not out in the street
        if span < w:   # (cut short: fewer windows across)
            f["bays"] = min(bays, max(2, int(span / 1.6)))
            f["door_bay"] = min(f["door_bay"], f["bays"] - 1)
        f.update({"z0": x, "z1": x + span - 0.04, "x": z} if along_z else {"x0": x, "x1": x + span - 0.04, "z": z})
        if rng.random() < row.get("shops", 0.0):
            f["stoop"] = 0.0
            f["shop"] = shop_for(rng, row.get("shop_kinds"))
            r2 = random.Random(f"shutter {x:.2f} {z:.2f}")
            if r2.random() < 0.35:
                f["shop"]["shutter"] = r2.choice([1.0, 1.0, 0.85, 0.6])
                f["shop"]["shutter_look"] = r2.choice(["painted_metal_shutter", "rusty_metal_shutter"])
        if rng.random() < row.get("paint", 0.12):
            f["paint"] = {"color": rng.choice(FRONTS), "rough": 0.8, "noise": 0.15}
        if row.get("solid") or (x == x_from and ends in ("start", "both")) or (last and ends in ("end", "both")):
            f["sides"] = True
        if row.get("lean"):   # a row that has settled every way: forward ([lo, hi] degrees) and sideways (+/- tilt)
            f["lean"] = rng.uniform(*row["lean"])
            f["tilt"] = rng.uniform(-1.0, 1.0) * row.get("tilt", 0.0)
        if row.get("fine") and not FAR:         # (looked at from across the water: joinery and masonry, gevel.py)
            r3 = random.Random(f"fine {x:.2f} {z:.2f}")
            brick, tint = r3.choice([("dark_brick_wall", [0.62, 0.58, 0.55]), ("medieval_red_brick", [0.52, 0.45, 0.42]), ("red_brick_03", [0.52, 0.47, 0.45]), ("dark_brick_wall", [0.72, 0.66, 0.6])])
            f.update(brick=brick, tint=tint, fine={"arch": r3.choice(["flat", "segment", "segment"]), "stone": r3.random() < 0.4, "pipe": ["r"], "drawn": 0.6, "broken": 0.2, "ivy": [0.4, 2.8, r3.uniform(6, 10)] if r3.random() < 0.25 else None})
        facade(f, rng)
        if last:
            break
        x += span


SHOPS = {   # what a city ground floor might be, with names made up for the game (no real business)
    "cafe": [("CAFÉ DE KROONLUCHTER", "warm_bar"), ("CAFÉ 'T HOEKJE", "warm_bar"), ("EETCAFÉ DE ZWAAN", "warm_restaurant_night")],
    "coffeeshop": [("COFFEESHOP GROENE VLINDER", "warm_bar"), ("COFFEESHOP HAZE", "warm_bar"), ("THE LAZY OWL COFFEESHOP", "warm_bar")],
    "restaurant": [("RISTORANTE DA PIETRO", "warm_restaurant_night"), ("STEAKHOUSE EL GAUCHO", "warm_restaurant_night"),
                   ("PANNENKOEKENHUIS", "warm_restaurant_night")],
    "bar": [("CLUB NACHTVLINDER", "warm_bar"), ("BAR ZEVEN", "warm_bar"), ("KARAOKE", "warm_bar")],
}
SHOP_LOOK = {   # sign colour, frame colour, font, awning
    "cafe": ((1.0, 0.8, 0.5), (0.2, 0.05, 0.035), "DejaVuSerif-BoldItalic.ttf", None),
    "coffeeshop": ((0.35, 1.0, 0.4), (0.03, 0.12, 0.05), "DejaVuSans-Bold.ttf", [[0.05, 0.3, 0.08], [0.85, 0.75, 0.1]]),
    "restaurant": ((1.0, 0.25, 0.15), (0.06, 0.05, 0.05), "DejaVuSerif-Bold.ttf", [[0.45, 0.06, 0.05], [0.78, 0.74, 0.66]]),
    "bar": ((1.0, 0.2, 0.6), (0.03, 0.03, 0.04), "DejaVuSans-Bold.ttf", None),
}


def bend(b, rng):
    """Where a canal curves and its far bank closes the view: grand houses shoulder to shoulder along
    "path" (points [x, z], left to right as you face them), on a quay "quay" metres deep with its lamps
    and trees, and behind their roofs the rest of the city: more rows ("behind": [[metres back, height],
    ...]), each a street further off. "lit": how many windows are."""
    path, quay = b["path"], b.get("quay", 6.0)
    legs = [(p, q, math.dist(p, q)) for p, q in zip(path, path[1:])]
    total = sum(l for _, _, l in legs)
    def on(s):   # (the point s metres along, the way along it, the way out toward the water)
        for p, q, l in legs:
            if s <= l or (p, q) == (legs[-1][0], legs[-1][1]):
                d = ((q[0] - p[0]) / l, (q[1] - p[1]) / l)
                return (p[0] + d[0] * s, p[1] + d[1] * s), d, (-d[1], d[0])
            s -= l
    stone = M(b.get("ground", {"ph": "herringbone_brick", "tint": [0.6, 0.57, 0.55], "wet": 0.8}))
    wall = M({"ph": "mossy_brick"})
    n = max(2, int(total / 4))
    edge, back = [], []
    for i in range(n + 1):
        p, d, o = on(total * i / n)
        edge.append((p[0] + o[0] * quay, p[1] + o[1] * quay))
        back.append((p[0] - o[0] * 2, p[1] - o[1] * 2))
    vs = [(x, 0.0, z) for x, z in edge] + [(x, 0.0, z) for x, z in back] + [(x, -3.0, z) for x, z in edge]
    k = n + 1
    kit.mesh("bend_quay", vs, [(i, i + 1, k + i + 1, k + i) for i in range(n)], stone, None)
    kit.mesh("bend_wall", vs, [(i, i + 1, 2 * k + i + 1, 2 * k + i) for i in range(n)], wall, None)
    s = 0.0
    while s < total - 3:
        grand = rng.random() < b.get("grand", 0.45)          # the double-width houses the Golden Bend is named for
        w = rng.uniform(10.5, 13.5) if grand else rng.uniform(5.6, 8.0)
        p, d, o = on(s)
        kind = "cornice" if grand else rng.choice(["neck", "bell", "step", "neck", "spout", "cornice"])
        st = [rng.uniform(3.8, 4.3)] + [rng.uniform(3.0, 3.7) for _ in range(3 if grand else rng.choice([3, 3, 4]))]
        facade({"at": p, "yaw": math.degrees(math.atan2(-d[1], d[0])), "width": w - 0.05, "storeys": st, "bays": 5 if grand else 3, "gable": kind, "gable_h": rng.uniform(3.2, 4.2),
                "door_bay": 2 if grand else rng.choice([0, 2]), "stoop": 0.75, "lit": b.get("lit", 0.4), "seed": int(s * 13), "lean": rng.uniform(0.3, 1.4), "tilt": rng.uniform(-0.7, 0.7)}, rng)
        s += w
    s = 5.0
    while s < total - 2:
        p, d, o = on(s)
        lamp(p[0] + o[0] * (quay - 0.8), p[1] + o[1] * (quay - 0.8), power=b.get("lamp_power", 300.0))
        q, _, o2 = on(min(total, s + 6.5))
        builders.build_prop({"type": "plane_tree", "pos": [q[0] + o2[0] * (quay - 1.2), 0.0, q[1] + o2[1] * (quay - 1.2)], "size": [0.45, 11.5, 0.45], "seed": int(s * 7) % 997, "depth": 5}, 12.0)
        s += 13.0
    # the city behind: rows of roofs, dark brick with a window lit here and there
    dark = [M({"color": c, "rough": 0.9, "noise": 0.3, "bevel": 0.0}) for c in ([0.05, 0.035, 0.03], [0.06, 0.05, 0.042], [0.035, 0.036, 0.04])]
    tile = M({"color": [0.03, 0.026, 0.026], "rough": 0.8, "noise": 0.3, "bevel": 0.0})
    glow = builders.emissive("far_window", (1.0, 0.6, 0.28), 2.2)
    for off, top in b.get("behind", [[22.0, 17.0], [48.0, 21.0]]):
        s = -off * 0.6
        while s < total + off * 0.6:
            w = rng.uniform(6, 11)
            p, d, o = on(max(0.0, min(total, s)))
            extra = s - max(0.0, min(total, s))
            x, z = p[0] + d[0] * extra - o[0] * off, p[1] + d[1] * extra - o[1] * off
            h = top * rng.uniform(0.8, 1.15)
            r = builders.empty_at("far_house", (x, 0.0, z), math.degrees(math.atan2(-d[1], d[0])))
            m = rng.choice(dark)
            lbox(r, "far_wall", (0, 0, -9), (w, h, 0), m)
            rid = rng.uniform(2.2, 4.2)
            kit.mesh("far_roof", [(0, h, 0.2), (w, h, 0.2), (w / 2, h + rid, 0.2), (0, h, -9), (w, h, -9), (w / 2, h + rid, -9)],
                     [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)], tile, r)
            lbox(r, "chimney", (w * 0.7, h, -3), (w * 0.7 + 0.7, h + rid + 0.8, -2.2), m)
            for fl in range(2, int(h / 3.2)):
                for c in range(3):
                    if rng.random() < b.get("lit", 0.4) * 0.55:
                        lbox(r, "far_lit", (w * (0.2 + 0.27 * c), fl * 3.2 + 0.7, 0.02), (w * (0.2 + 0.27 * c) + 0.9, fl * 3.2 + 2.3, 0.05), glow)
            s += w + 0.1


def shop_for(rng, kinds=None):
    """A made-up shop for a ground floor: its name, the room inside, its colours."""
    kind = rng.choice(kinds or list(SHOPS))
    name, room = rng.choice(SHOPS[kind])
    sign, frame, font, awning = SHOP_LOOK[kind]
    s = {"name": name, "kind": kind, "room": room, "sign": list(sign), "frame": list(frame), "font": font,
         "blade": name.split()[-1] if len(name) > 12 else name, "glow": 0.6, "power": rng.uniform(60.0, 95.0)}
    if awning:
        s["awning"] = awning
    return s


# ── Street furniture ────────────────────────────────────────────────────────────────
def bollard(root, p, w, h, d):
    """An Amsterdammertje: a cast-iron post in Amsterdam's brown-red, with the city's three white
    St Andrew's crosses down its front."""
    iron = M(p.get("material", {"color": [0.11, 0.035, 0.025], "rough": 0.4, "metal": 0.35, "noise": 0.25}))
    r = w / 2
    kit.lathe(root, "post", [(0.0, 0.0), (r * 1.1, 0.0), (r, 0.05), (r * 0.92, h * 0.85), (r * 1.02, h * 0.88), (r * 0.8, h * 0.95),
                             (r * 0.3, h), (0.0, h)], iron, segments=16)
    white = M({"color": [0.75, 0.74, 0.7], "rough": 0.5, "noise": 0.05})
    a = Acc()
    for i in range(3):
        y = h * (0.64 - i * 0.15)
        for sgn in (-1, 1):
            a.rod((-0.035, y - sgn * 0.035, r * 0.93), (0.035, y + sgn * 0.035, r * 0.93), 0.008, 0.008, 4)
    a.build("crosses", white, root)


def torus(acc, c, R, r, a0, a1, n, m=10, flat=1.0):
    """A ring (or an arc of one) round c in the local xy plane: a tyre, a rim, a mudguard ("flat"
    squashes its section toward the ring's own plane, as a mudguard's is)."""
    def pt(t, u):
        cr = R + r * flat * math.cos(u)
        return (c[0] + cr * math.cos(t), c[1] + cr * math.sin(t), c[2] + r * math.sin(u))
    for i in range(n):
        t0, t1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        for j in range(m):
            u0, u1 = 2 * math.pi * j / m, 2 * math.pi * (j + 1) / m
            acc.quad(pt(t0, u0), pt(t1, u0), pt(t1, u1), pt(t0, u1))


def bike(root, p, w, h, d):
    """A black Dutch upright bike (an omafiets): two wheels, the frame, a rear rack, mudguards, a
    saddle and swept-back bars. Its length runs along local x."""
    rng = random.Random(p.get("seed", 5))
    import licensed
    if not p.get("lofted") and licensed.available("bike_classic"):   # a real one, where the cache has it (most of them black, as Amsterdam's are)
        tint = rng.choice([None, (0.02, 0.02, 0.022), (0.02, 0.02, 0.022), (0.03, 0.05, 0.1), (0.16, 0.03, 0.02)])
        if p.get("roll"):   # lying on its side: laid down by licensed.place (which rests it on the ground), not by the prop's own tilt
            root.rotation_euler = (0.0, 0.0, math.radians(p.get("yaw", 0.0)))
        licensed.place(root, "bike_classic", w, color=tint, tip=p.get("roll"))
        return
    paint = M(p.get("material", {"color": rng.choice([[0.015, 0.015, 0.017], [0.015, 0.015, 0.017], [0.05, 0.08, 0.12],
                                                       [0.25, 0.04, 0.03]]), "rough": 0.35, "metal": 0.5, "noise": 0.1}))
    rubber = M({"color": [0.01, 0.01, 0.01], "rough": 0.8, "noise": 0.05})
    steel = M({"color": [0.5, 0.5, 0.52], "rough": 0.25, "metal": 1.0, "noise": 0.2})
    R, wb = 0.34, 1.12
    rear, front = (-wb / 2, R, 0.0), (wb / 2, R, 0.0)
    tyres, spokes, frame = Acc(), Acc(), Acc()
    for c in (rear, front):
        torus(tyres, c, R, 0.022, 0.0, 2 * math.pi, 40)
        torus(spokes, c, 0.3, 0.008, 0.0, 2 * math.pi, 40, 6)
        for i in range(9):
            a = math.pi * i / 9
            spokes.rod((c[0] - 0.29 * math.cos(a), c[1] - 0.29 * math.sin(a), 0.0), (c[0] + 0.29 * math.cos(a), c[1] + 0.29 * math.sin(a), 0.0), 0.0015, 0.0015, 3)
        torus(frame, c, 0.39, 0.03, math.pi * 0.1, math.pi * 0.9, 16, 6, flat=0.35)   # the mudguard over it
    crank, seat, head = (-0.05, R - 0.02, 0.0), (-0.2, 0.95, 0.0), (0.4, 0.98, 0.0)
    for a, b in ((rear, crank), (crank, seat), (seat, rear), (crank, head), (head, front), (seat, (0.38, 0.86, 0.0)),
                 (seat, (seat[0] - 0.03, 1.05, 0.0)), (head, (0.36, 1.12, 0.0))):
        frame.rod(a, b, 0.016, 0.016, 6)
    for sz in (-1, 1):
        frame.rod((0.36, 1.12, 0.0), (0.2, 1.1, sz * 0.27), 0.011, 0.011, 6)
    tyres.build("tyres", rubber, root)
    spokes.build("spokes", steel, root)
    frame.build("frame", paint, root)
    kit.soft(root, "saddle", (seat[0] - 0.04, 1.08, 0.0), (0.26, 0.06, 0.16), M({"color": [0.05, 0.03, 0.02], "rough": 0.6}), 0.02, 2)
    builders.part(root, "rack", (rear[0] + 0.05, 0.78, 0.0), (0.42, 0.02, 0.16), paint)
    if rng.random() < 0.4:   # a crate on the front
        lbox(root, "crate", (0.42, 0.88, -0.18), (0.78, 1.15, 0.18), M({"ph": "dark_wood", "tint": [0.6, 0.5, 0.4]}))


def trunk(acc, pts, r, seed):
    """A tree's trunk through pts as one body: swelling into its roots at the foot, ribbed, never quite round."""
    seg, rings = 28, 36
    verts, faces = [], []
    for j in range(rings + 1):
        t = j / rings * (len(pts) - 1)
        i = min(int(t), len(pts) - 2)
        q = t - i
        a, b, c, e = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]   # (a Catmull-Rom curve: no elbows)
        x, y, z = (0.5 * (2 * b[k] + (c[k] - a[k]) * q + (2 * a[k] - 5 * b[k] + 4 * c[k] - e[k]) * q * q + (3 * b[k] - a[k] - 3 * c[k] + e[k]) * q ** 3) for k in range(3))
        foot = math.exp(-max(0.0, y) / 0.32)
        for k in range(seg):
            ang = 2 * math.pi * k / seg
            lobe = 0.5 + 0.5 * math.sin(ang * 5 + seed + 0.6 * math.sin(ang * 2 + seed))
            R = r * (1 - 0.36 * j / rings) * (1 + foot * (0.16 + 0.55 * lobe) + 0.05 * math.sin(ang * 3 + seed + y * 0.7) + 0.025 * math.sin(ang * 7 + y * 1.9))
            verts.append((x + R * math.cos(ang), y, z + R * math.sin(ang)))
    n = len(acc.v)
    faces = [(j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k) for j in range(rings) for k in range(seg)]
    faces += [tuple(range(seg))[::-1], tuple(range(rings * seg, (rings + 1) * seg))]
    acc.v += verts
    acc.f += [tuple(i + n for i in f) for f in faces]


def one_skin(ob, bones, voxel=0.03, faces=9000):
    """Trunk and limbs melted into one skin, so a fork is a crotch and not pipes through each other; the bark
    wrapped round whichever limb is nearest, its grain along it."""
    import numpy as np
    area = sum(poly.area for poly in ob.data.polygons)
    for kind, name, k in (("REMESH", "melt", {"mode": "VOXEL", "voxel_size": voxel}), ("SMOOTH", "grown", {"factor": 0.5, "iterations": 7}),
                          ("DECIMATE", "slim", {"ratio": min(1.0, faces * voxel * voxel / area)})):
        mod = ob.modifiers.new(name, kind)
        for a, v in k.items():
            setattr(mod, a, v)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    A, B, R = (np.array([g2b(q[i]) if i < 2 else (q[2],) * 3 for q in bones], dtype=np.float64) for i in range(3))
    D = B - A
    ln = np.linalg.norm(D, axis=1)
    D /= ln[:, None]
    side = np.cross(D, np.where(np.abs(D[:, 1:2]) < 0.9, [[0.0, 1.0, 0.0]], [[1.0, 0.0, 0.0]]))
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(D, side)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    n = len(me.polygons)
    mid = np.empty(n * 3)
    me.polygons.foreach_get("center", mid)
    mid = mid.reshape(-1, 3)
    best, near = np.zeros(n, int), np.full(n, 1e9)
    for i in range(len(bones)):
        t = np.clip((mid - A[i]) @ D[i], 0, ln[i])
        far = np.linalg.norm(mid - A[i] - t[:, None] * D[i], axis=1) - R[i, 0]
        hit = far < near
        best[hit], near[hit] = i, far[hit]
    loops, start, total = np.empty(len(me.loops), int), np.empty(n, int), np.empty(n, int)
    me.loops.foreach_get("vertex_index", loops)
    me.polygons.foreach_get("loop_start", start)
    me.polygons.foreach_get("loop_total", total)
    face = np.repeat(np.arange(n), total)          # (faces own their loops in order)
    b = best[face]
    def around(q, b):
        v = q - A[b]
        return np.arctan2((v * up[b]).sum(1), (v * side[b]).sum(1)), (v * D[b]).sum(1)
    a0, _ = around(mid[face], b)
    a1, along = around(co[loops], b)
    a1 = a0 + (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    uv = (me.uv_layers.active or me.uv_layers.new(name="UVMap")).data
    girth = np.maximum(1, np.round(2 * math.pi * R[b, 0] / 0.9)) * 0.9 / (2 * math.pi)   # (a whole number of repeats round: no seam)
    uv.foreach_set("uv", np.stack([a1 * girth, along + b * 0.37], 1).ravel())


def plane_tree(root, p, w, h, d):
    """A canal tree (elm or plane): a leaning trunk in mottled plane-tree bark forking into limbs,
    the limbs into branches, thinning to fine twigs against the sky; with "leaves" a scatter of
    October's last leaves near the tips (lamplight shines through them)."""
    rng = random.Random(p.get("seed", 7))
    bark = M(p.get("material", {"ph": "bark_willow", "tint": [0.5, 0.5, 0.5], "scale": 1.0} if FAR else {"manor": "bark", "tint": [0.62, 0.58, 0.54]}))
    wood, twigs, bole = Acc(), Acc(), Acc()
    trunk_h = h * rng.uniform(0.32, 0.4)
    pts = [(0.0, -0.05, 0.0)]
    for i in range(1, 4):   # the trunk in three slightly crooked lengths
        t = i / 3
        pts.append((rng.uniform(-0.2, 0.2) * t, trunk_h * t, rng.uniform(-0.2, 0.2) * t))
    trunk(bole, pts, w / 2, p.get("seed", 7))
    bones = [(pts[i], pts[i + 1], w / 2) for i in range(3)]
    tips = []

    def grow(a, direction, length, r, depth):
        mid = tuple(a[i] + direction[i] * length * 0.5 + rng.uniform(-0.08, 0.08) * length for i in range(3))
        b = tuple(a[i] + direction[i] * length for i in range(3))
        acc = bole if r > 0.065 else wood if r > 0.012 else twigs
        seg = 14 if r > 0.065 else 6 if r > 0.03 else 4
        in_ = tuple(a[i] - direction[i] * (0.3 if r > w * 0.28 else 0.0) for i in range(3))   # (a limb starts inside the trunk, so it grows out of it)
        acc.rod(in_, mid, r, r * 0.85, seg)
        acc.rod(mid, b, r * 0.85, r * 0.7, seg)
        if acc is bole:
            bones.extend([(a, mid, r), (mid, b, r)])
        if depth == 0:
            tips.append(b)
            for _ in range(3):   # the last twigs
                tw = [direction[0] + rng.uniform(-0.6, 0.6), direction[1] + rng.uniform(-0.1, 0.5), direction[2] + rng.uniform(-0.6, 0.6)]
                tl = math.sqrt(sum(c * c for c in tw))
                twigs.rod(b, tuple(b[i] + tw[i] / tl * length * 0.6 for i in range(3)), max(r * 0.5, 0.006), 0.003, 3)
            return
        for _ in range(2 if depth < 3 else rng.choice([2, 3])):
            yaw = rng.uniform(0, 2 * math.pi)
            spread = rng.uniform(0.4, 0.8)
            nd = [direction[0] + math.cos(yaw) * spread, direction[1] + rng.uniform(-0.15, 0.3), direction[2] + math.sin(yaw) * spread]
            nl = math.sqrt(sum(c * c for c in nd))
            grow(b, [c / nl for c in nd], length * rng.uniform(0.66, 0.82), r * 0.66, depth - 1)

    for i in range(rng.choice([3, 4])):
        yaw = 2 * math.pi * i / 3 + rng.uniform(-0.5, 0.5)
        dn = [math.cos(yaw) * 0.5, 1.0, math.sin(yaw) * 0.5]
        nl = math.sqrt(sum(c * c for c in dn))
        grow(pts[-1], [c / nl for c in dn], h * 0.2, w / 2 * 0.6, p.get("depth", 6))
    ob = bole.build("bole", bark, root)
    if not FAR and p["type"] == "elm":     # (a tree down the street is a dozen pixels wide: pipes will do)
        one_skin(ob, bones)
    wood.build("tree", bark, root)
    twigs.build("twigs", M({"color": [0.03, 0.026, 0.022], "rough": 0.8, "noise": 0.2}), root)
    if p.get("leaves"):   # October's last, hanging by their stalks: a blade each, folded along its rib
        lv = Acc()
        for tip in tips:
            for _ in range(int(p["leaves"])):
                c = [tip[i] + rng.uniform(-0.6, 0.6) for i in range(3)]
                lv.leaf(c, rng.uniform(0.05, 0.08), rng.uniform(0, 2 * math.pi), rng.uniform(-0.2, 1.1), rng.uniform(0.15, 0.7))
        lv.build("leaves", M({"color": p.get("leaf_color", [0.42, 0.3, 0.06]), "rough": 0.7, "noise": 0.5, "noise_scale": 3.0}), root, smooth=False)
    kit.lathe(root, "tree_pit", [(0.0, 0.0), (0.6, 0.0), (0.6, 0.006), (0.0, 0.006)], M({"color": [0.02, 0.018, 0.015], "rough": 1.0}), segments=4)


def railing(root, p, w, h, d):
    """A low iron quay railing along local x: posts every metre, a top rail and a mid rail."""
    a = Acc()
    n = max(1, int(round(w / 1.0)))
    for i in range(n + 1):
        x = -w / 2 + w * i / n
        a.rod((x, 0.0, 0.0), (x, h, 0.0), 0.022, 0.02, 6)
    for y in (h, h * 0.45):
        a.rod((-w / 2, y, 0.0), (w / 2, y, 0.0), 0.02, 0.02, 6)
    a.build("railing", M(p.get("material", IRON)), root)


def heater(root, p, w, h, d):
    """A terrace's patio heater, still burning: a steel pole, a reflector hood, a glowing grille."""
    steel = M({"color": [0.35, 0.35, 0.37], "rough": 0.3, "metal": 1.0, "noise": 0.1})
    kit.lathe(root, "heater", [(0.0, 0.0), (0.25, 0.0), (0.25, 0.04), (0.05, 0.12), (0.04, h - 0.35), (0.12, h - 0.3),
                               (0.1, h - 0.15), (0.42, h - 0.05), (0.44, h), (0.0, h)], steel, segments=16)
    glow = builders.emissive("heater_glow", (1.0, 0.32, 0.08), 12.0)
    kit.lathe(root, "heater_grille", [(0.0, h - 0.33), (0.11, h - 0.33), (0.11, h - 0.16), (0.0, h - 0.16)], glow, segments=12)
    ld = bpy.data.lights.new("heater", "POINT")
    ld.color, ld.energy, ld.shadow_soft_size = (1.0, 0.38, 0.12), p.get("power", 60.0), 0.1
    ob = bpy.data.objects.new("heater", ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    ob.location = g2b((0.0, h - 0.28, 0.0))


def hull(root, name, L, Wd, D, m):
    """A boat's hull along local x: U-shaped sections, full amidships, pinched to a point at the bow
    (+x) and a narrower transom at the stern (-x)."""
    nx, nu = 18, 9
    verts, faces = [], []
    for i in range(nx + 1):
        t = i / nx
        x = -L / 2 + L * t
        half = Wd / 2 * (math.sin(math.pi * min(1.0, t * 1.15 + 0.12)) ** 0.6)
        if t > 0.92:
            half *= (1 - t) / 0.08
        dep = D * (0.82 + 0.18 * math.sin(math.pi * t))
        for k in range(nu):
            a = math.pi * k / (nu - 1)   # from the left gunwale, under the keel, to the right gunwale
            verts.append((x, D - dep * math.sin(a) ** 0.7 if 0 < k < nu - 1 else D, -half * math.cos(a)))
    for i in range(nx):
        for k in range(nu - 1):
            a, b = i * nu + k, (i + 1) * nu + k
            faces.append((a, b, b + 1, a + 1))
    return kit.mesh(name, verts, faces, m, root, smooth=True)


def rowboat(root, p, w, h, d):
    """A wooden rowing boat, length along local x, swamped: water in her to the thwarts."""
    wood = M(p.get("material", {"ph": "dark_wood", "tint": [0.32, 0.27, 0.22], "scale": 0.5}))
    paint = M({"ph": "wood_peeling_paint_weathered", "tint": [0.7, 0.8, 0.75], "scale": 0.6})
    hull(root, "hull", w, d, h, paint)
    for x in (-w * 0.2, w * 0.12):
        builders.part(root, "thwart", (x, h * 0.72, 0.0), (0.22, 0.03, d * 0.85), wood)
    builders.part(root, "gunwale_l", (0.0, h, -d / 2 + 0.03), (w * 0.85, 0.04, 0.05), wood)
    builders.part(root, "gunwale_r", (0.0, h, d / 2 - 0.03), (w * 0.85, 0.04, 0.05), wood)
    if p.get("swamped", True):
        builders.part(root, "bilge", (0.0, h * 0.55, 0.0), (w * 0.8, 0.01, d * 0.72), M("canal_water"))
    rod(root, "oar", (-w * 0.3, h * 0.8, -d * 0.2), (w * 0.35, h * 0.95, d * 0.35), 0.022, 0.022, wood, seg=6)


def houseboat(root, p, w, h, d):
    """A converted barge: a black steel hull, a long timber cabin with square windows (one lit, a
    real room inside), a deck with pots, a plank to the quay. Length along local x."""
    rng = random.Random(p.get("seed", 3))
    steel = M({"ph": "rusty_painted_metal", "tint": [0.12, 0.13, 0.14], "scale": 0.5})
    hull(root, "hull", w, d, 1.0, steel)
    builders.part(root, "deck", (0.0, 1.0, 0.0), (w * 0.94, 0.06, d * 0.9), M({"ph": "dark_wood", "tint": [0.35, 0.3, 0.26]}))
    cl = w * 0.62
    cab = M(p.get("cabin", {"ph": "distressed_painted_planks", "tint": [0.25, 0.42, 0.33], "scale": 0.5}))
    x0c, x1c = -cl / 2 - w * 0.08, cl / 2 - w * 0.08
    lbox(root, "cabin", (x0c, 1.0, -d * 0.38), (x1c, h, d * 0.38), cab)
    lbox(root, "cabin_roof", (x0c - 0.1, h, -d * 0.42), (x1c + 0.1, h + 0.08, d * 0.42), M({"color": [0.04, 0.04, 0.045], "rough": 0.8}))
    glass = M("glass")
    n = int(cl / 1.3)
    for i in range(n):
        x = x0c + cl * (i + 0.5) / n
        for sz in (-1, 1):
            zz = sz * (d * 0.38 + 0.012)
            lbox(root, "porthole", (x - 0.35, 1.45, zz - 0.004), (x + 0.35, 1.95, zz + 0.004), glass)
            on = i in p.get("lit_windows", [p.get("lit_window", -1)])
            room_card(root, x - 0.4, x + 0.4, 1.4, 2.0, sz * (d * 0.38 - 0.3), rng.choice(_ROOMS), 1.4 if on else 0.03, rng)
    for i in range(4):
        x = cl / 2 + rng.uniform(0.0, w * 0.15) - w * 0.05
        kit.lathe(root, "pot", [(0.0, 0.0), (0.16, 0.0), (0.2, 0.3), (0.0, 0.3)], M({"color": [0.25, 0.12, 0.07], "rough": 0.8}),
                  at=(x, 1.03, rng.uniform(-d * 0.3, d * 0.3)), segments=10)
        ball(root, "shrub", (x, 1.45, rng.uniform(-d * 0.3, d * 0.3)), 0.22, M({"color": [0.03, 0.05, 0.02], "rough": 0.9, "noise": 0.5}), seg=8)
    for i in range(3):   # on the roof: a skylight with the room's light coming up, a stove pipe, pots
        sx = x0c + cl * (0.2 + 0.3 * i)
        if i == 1:
            lbox(root, "skylight_glow", (sx - 0.45, h + 0.07, -0.4), (sx + 0.45, h + 0.09, 0.4), builders.emissive("skylight", (1.0, 0.6, 0.3), 1.5))
            lbox(root, "skylight", (sx - 0.5, h + 0.08, -0.45), (sx + 0.5, h + 0.3, 0.45), M("glass"))
        else:
            kit.lathe(root, "roof_pot", [(0.0, 0.0), (0.18, 0.0), (0.22, 0.32), (0.0, 0.32)], M({"color": [0.22, 0.1, 0.06], "rough": 0.8}),
                      at=(sx, h + 0.08, rng.uniform(-0.8, 0.8)), segments=10)
            ball(root, "roof_shrub", (sx, h + 0.55, 0.0), 0.3, M({"color": [0.03, 0.06, 0.025], "rough": 0.9, "noise": 0.5}), seg=8)
    rod(root, "stove_pipe", (x1c - 0.5, h, 0.6), (x1c - 0.5, h + 0.9, 0.6), 0.07, 0.07, M(IRON))
    if p.get("plank"):
        lbox(root, "plank", (p["plank"] - 0.3, 1.02, d / 2 - 0.1), (p["plank"] + 0.3, 1.08, d / 2 + 1.6), M({"ph": "dark_wood"}))


# ── Lamps ────────────────────────────────────────────────────────────────────────────
LAMP_HEAD = 3.27   # the lantern's bulb on the CC0 street lamp (street_lamp_01), metres up


def lamp(x, z, y=0.0, power=380.0, color=(1.0, 0.8, 0.58), light=True):
    """A street lamp on its post, its lantern alight (the bulb and glass glow), and its light."""
    root = builders.build_prop({"type": "model", "model": "ph:street_lamp_01", "pos": [x, y, z], "scale": 1.0, "shadow": False,
                                "emit": [{"match": "bulb", "color": color, "strength": 60.0},
                                         {"match": "glass", "color": color, "strength": 3.0}]}, 6.0)
    if light:
        ld = bpy.data.lights.new("street_lamp", "POINT")
        ld.color, ld.energy, ld.shadow_soft_size = color, power, 0.08
        ob = bpy.data.objects.new("street_lamp", ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = g2b((x, y + LAMP_HEAD, z))
    return root


# ── The bridge ──────────────────────────────────────────────────────────────────────
def hump_bridge(spec, b):
    """A brick hump bridge over the canal along z: arches to the water with a lamp bulb every 40 cm
    round each arch on both faces, a cobbled deck rising to the middle, iron railings.
    b: {"x0", "x1", "z0", "z1", "hump", "water", "deck": material, "arches": [[z_centre, span, rise], ...]}."""
    x0, x1, z0, z1 = b["x0"], b["x1"], b["z0"], b["z1"]
    water, hump = b.get("water", -1.6), b.get("hump", 1.3)
    brick = M({"ph": "medieval_red_brick", "tint": [0.8, 0.72, 0.68]})
    deck_m = M(b["deck"]) if b.get("deck") else M(STONE)
    bulb = builders.emissive("bridge_bulb", (1.0, 0.7, 0.34), 22.0)
    arches = b.get("arches", [])

    def top(z):
        t = (z - z0) / (z1 - z0)
        return hump * math.sin(math.pi * min(1.0, max(0.0, t)))

    def soffit(z):   # the underside: an arch's curve over its span, else down to the water
        for zc, span, rise in arches:
            if abs(z - zc) < span / 2:
                return water + rise * math.sqrt(max(0.0, 1 - ((z - zc) / (span / 2)) ** 2)) + 0.6
        return water - 0.3

    step = 0.2
    z = z0
    while z < z1 - 1e-6:
        za, zb = z, min(z1, z + step)
        zm = (za + zb) / 2
        t, s = top(zm), soffit(zm)
        if t - s > 0.05:
            builders.box_aabb("bridge", (x0, s, za), (x1, t - 0.12, zb), brick)
        builders.box_aabb("bridge_deck", (x0 + 0.25, t - 0.12, za), (x1 - 0.25, t, zb), deck_m)
        for xe in (x0, x1 - 0.25):   # the parapet's stone kerb
            builders.box_aabb("bridge_kerb", (xe, t - 0.12, za), (xe + 0.25, t + 0.12, zb), M(STONE))
        z = zb
    bulbs = Acc()
    for zc, span, rise in arches:   # the bulbs round each arch, both faces
        n = int(math.pi * span / 2 / 0.4)
        for k in range(n + 1):
            a = math.pi * k / n
            zz = zc - math.cos(a) * span / 2 * 1.04
            yy = water + 0.6 + rise * math.sin(a) * 1.04 + 0.05
            for xe in (x0 - 0.05, x1 + 0.05):
                bulbs.rod((xe, yy - 0.035, zz), (xe, yy + 0.035, zz), 0.035, 0.035, 6)
    bulbs.build("bulbs", bulb, None)
    rail = Acc()
    for xe in (x0 + 0.12, x1 - 0.12):   # railings following the hump
        n = int((z1 - z0) / 1.0)
        pts = [(xe, top(z0 + (z1 - z0) * k / n) + 0.12, z0 + (z1 - z0) * k / n) for k in range(n + 1)]
        for k, pt in enumerate(pts):
            rail.rod(pt, (pt[0], pt[1] + 0.95, pt[2]), 0.02, 0.018, 6)
            if k:
                q = pts[k - 1]
                for dy in (0.95, 0.45):
                    rail.rod((q[0], q[1] + dy, q[2]), (pt[0], pt[1] + dy, pt[2]), 0.018, 0.018, 6)
    rail.build("bridge_rail", M(IRON), None)
    for zz in (z0 + 1.0, z1 - 1.0):   # lamps at the bridge's four corners
        for xe in (x0 + 0.3, x1 - 0.3):
            if [round(xe, 1), round(zz, 1)] not in b.get("dark", []):   # ("dark": corners whose lamp has gone)
                lamp(xe, zz, top(zz) + 0.12, power=300.0)


# ── The ground, the quay, the canal, the far bank ─────────────────────────────────────
def canal(c, rng):
    """A canal beside the street: the water between two quay walls, and across it the far quay with
    its lamps, trees and houses. It runs along x on the line z = "z" ("axis": "x", the default) or
    along z on the line x = "x" ("axis": "z", with "along": [z0, z1]); the water lies on the far
    side of the line ("side": 1, +z or +x) or the near ("side": -1). "ends": quay walls across the
    water at both ends too (a canal that stops at a bridge), or only at "a" (its start) or "b" (its
    end). "far_span": [from, to] along it for the far bank's houses (default: short of both ends);
    "surface": a material of its own for the water (museum.gracht: lamps still burning under it);
    "far_furniture": False when they stand straight up out of the water (no lamps or trees on the
    far quay)."""
    along_x = c.get("axis", "x") == "x"
    line = c["z"] if along_x else c["x"]
    a0, a1 = c.get("x", [-60.0, 100.0]) if along_x else c["along"]
    sd = c.get("side", 1)
    width, water, fq = c["width"], c.get("water", -1.6), c.get("far_quay", 6.0)
    far = line + sd * width

    def box(name, u0, u1, y0, y1, w0, w1, m):   # u along the canal, w across it
        w0, w1 = min(w0, w1), max(w0, w1)
        if along_x:
            builders.box_aabb(name, (u0, y0, w0), (u1, y1, w1), m)
        else:
            builders.box_aabb(name, (w0, y0, u0), (w1, y1, u1), m)

    def at(u, w):
        return (u, w) if along_x else (w, u)

    quay = M({"ph": "mossy_brick", "scale": 1.0})
    box("canal", a0, a1, water - 0.02, water, line, far, M(c["surface"] if c.get("surface") and not FAR else "canal_water"))
    box("canal_bed", a0, a1, water - 3.0, water - 2.9, line, far, M({"color": [0.01, 0.012, 0.01], "rough": 1.0}))
    for k, (wa, wb) in enumerate(((line - sd * 0.3, line), (far, far + sd * 0.3))):
        gaps = c.get("gaps", []) if k == 0 else []
        us = [a0] + [v for gp in sorted(gaps) for v in gp] + [a1]
        for u0, u1 in zip(us[::2], us[1::2]):
            box("quay_wall", u0, u1, water - 3.0, 0.0, wa, wb, quay)
            box("quay_edge", u0, u1, -0.08, 0.04, wa - 0.05, wb + 0.05, M(STONE))
    ends = c.get("ends")
    for which, (u0, u1) in (("a", (a0 - 0.3, a0)), ("b", (a1, a1 + 0.3))):
        if ends is True or ends == which:
            box("quay_wall", u0, u1, water - 3.0, 0.0, line, far, quay)
    box("far_quay", a0, a1, -0.4, 0.0, far + sd * 0.3, far + sd * fq,
        M(c.get("far_ground", {"ph": "herringbone_brick", "tint": [0.7, 0.65, 0.6], "wet": 0.6})))
    u = a0 + 24
    while c.get("far_furniture", True) and u < a1 - 24:   # the far quay: lamps, trees, parked cars, nobody
        lamp(*at(u, far + sd * 1.0), power=c.get("far_lamp_power", 420.0))
        tx, tz = at(u + 7.0, far + sd * 1.2)
        builders.build_prop({"type": "plane_tree", "pos": [tx, 0.0, tz], "size": [0.45, 12.0, 0.45],
                             "seed": int(u * 7) % 997, "depth": 5}, 12.0)
        u += 14.0
    if c.get("far_houses", True):
        facing = ("north" if sd > 0 else "south") if along_x else ("west" if sd > 0 else "east")
        f0, f1 = c.get("far_span", [a0 + 20, a1 - 20])
        facade_row(f0, f1, far + sd * fq, facing, rng, dict(c, row_ends=c.get("row_ends", "both")))


def outdoor(spec):
    """Everything an "outdoor" RoomSpec stands in: its ground slabs, the quay wall and the canal,
    the far quay with its lamps, trees and houses, the fronts on its own side, its lamps, the bridge
    (built whichever room is being rendered: it's the world outside every window)."""
    global _ROOMS, FAR, TIDE, RUIN
    RUIN = spec["outdoor"].get("ruin", 0.0)
    o = spec["outdoor"]
    FAR = bool(spec.get("_far"))
    TIDE = o.get("tide", 0.0)
    _ROOMS = o.get("window_rooms", _ROOMS)
    rng = random.Random(spec["id"])
    for g in o.get("ground", []):
        (gx0, gz0), (gx1, gz1) = g["min"], g["max"]
        y = g.get("y", 0.0)
        if g.get("swell") and not FAR:   # sunk and uneven, water standing in it (the spec's "manor" water)
            import manor
            manor.sunk(g.get("name", "ground"), g["min"], g["max"], y, g["swell"], M(g.get("material", STONE)))
            builders.box_aabb("ground_bed", (gx0, y - 0.4, gz0), (gx1, y - 2 * g["swell"] - 0.01, gz1), M(STONE))
        else:
            builders.box_aabb(g.get("name", "ground"), (gx0, y - 0.4, gz0), (gx1, y, gz1), M(g.get("material", STONE)))
        if g.get("kerb"):   # a granite kerb along the ground's far edge
            builders.box_aabb("kerb", (gx0, y - 0.4, gz1 - 0.18), (gx1, y + 0.03, gz1), M(STONE))
    for c in ([o["canal"]] if o.get("canal") else []) + o.get("canals", []):
        canal(c, rng)
    for f in o.get("facades", []):   # ("far_solid" on the room being drawn: the next street's houses get their side walls, where it looks at them end on)
        facade(dict(f, sides=True) if spec.get("_far_solid") else f, random.Random(f.get("seed", 1)))
    for i, row in enumerate(o.get("rows", [])):   # streets running on out of the set: rows of houses (some shops)
        facade_row(row["from"], row["to"], row["line"], row["facing"], random.Random(f"{spec['id']}{i}"), row)
    for b in o.get("bends", []):
        if not FAR:
            bend(b, random.Random(f"{spec['id']} bend"))
    for lx, lz in o.get("lamps", []):
        lamp(lx, lz, power=o.get("lamp_power", 380.0))
    for b in o.get("bridges", []):
        hump_bridge(spec, b)
    if spec.get("manor", {}).get("water") is not None and not FAR:
        import manor
        manor.film(spec, spec["manor"])
    import city   # the squares' pieces: strings of lights, trams, parks, rooftop neon
    city.extras(spec)


PROPS = {"bollard": bollard, "bike": bike, "elm": plane_tree, "plane_tree": plane_tree, "railing": railing,
         "rowboat": rowboat, "houseboat": houseboat, "heater": heater}
kit.PROPS.update(PROPS)
