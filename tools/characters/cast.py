# damned_waters/tools/characters/cast.py
# Purpose: the cast as data + tailoring. Each character = MakeHuman macro settings,
# a skin palette, and an outfit of garments (garments.py) and extras (hair cap,
# beard, straps), plus anchors the engine hangs things on (locs, the backpack,
# the flashlight). Builders return a dwc.Character; build_characters.py writes it.
from __future__ import annotations

from pathlib import Path

import numpy as np

import body as bm
import dwc
import garments as gm
import mhdata
import rig
from body import J
from parts import MAT, part_from_quads, rgba


# ── Shared pieces ────────────────────────────────────────────────────────────────
def rigid_part(name, P, N, C, M, tris, joint, region):
    n = len(P)
    jid = np.zeros((n, 4), np.uint8)
    jid[:, 0] = joint
    jw = np.zeros((n, 4), np.float32)
    jw[:, 0] = 1
    return dwc.Part(name, P.astype(np.float32), N.astype(np.float32), C, M, np.full(n, region, np.uint8), jid, jw, tris)


def eyeball(center, radius, paint, rings_deg, segs=24):
    """A sphere whose pole looks forward (-z), with rings at the given angles from the front:
    rings placed either side of the pupil's and the iris's edges keep them crisp and round."""
    ph = np.radians(np.asarray(rings_deg, float))
    P, C, M = [center + np.array([0, 0, -radius])], [], []
    for a in ph[1:-1]:
        for j in range(segs):
            th = 2 * np.pi * j / segs
            P.append(center + radius * np.array([np.sin(a) * np.cos(th), np.sin(a) * np.sin(th), -np.cos(a)]))
    P.append(center + np.array([0, 0, radius]))
    P = np.array(P)
    for q in P:
        m, c = paint((q - center) / radius)
        M.append(m)
        C.append(rgba(c))
    k, last = len(ph) - 2, len(P) - 1
    ring = lambda i, j: 1 + i * segs + j % segs
    tris = [[0, ring(0, j + 1), ring(0, j)] for j in range(segs)]
    for i in range(k - 1):
        for j in range(segs):
            tris += [[ring(i, j), ring(i, j + 1), ring(i + 1, j + 1)], [ring(i, j), ring(i + 1, j + 1), ring(i + 1, j)]]
    tris += [[ring(k - 1, j), ring(k - 1, j + 1), last] for j in range(segs)]
    return P, (P - center) / radius, np.array(C), np.array(M, np.uint8), np.array(tris)


def eyes(b, sclera, iris, pupil=(10, 8, 8), iris_r=0.44, mat_eye=MAT["eye"], mat_iris=MAT["iris"], limbus=None, veins=None,
         look_up=0.0, sink=0.0):
    """Both eyeballs on MakeHuman's eye helpers. limbus: a darker ring round the iris; veins: the
    colour the white turns toward its corners (bloodshot); look_up: degrees the eyes roll up;
    sink: metres they sit deeper in the head."""
    pupil_r = iris_r * 0.42
    deg = lambda r: float(np.degrees(np.arcsin(min(r, 1.0))))
    rings = sorted({0, deg(pupil_r) * 0.5, deg(pupil_r) - 1.2, deg(pupil_r) + 1.2, deg(iris_r) * 0.75, deg(iris_r) - 1.5,
                    deg(iris_r) + 0.5, deg(iris_r) + 3, 40, 52, 64, 76, 90, 105, 120, 140, 160, 180})
    out = []
    for side, grp in (("l", "helper-l-eye"), ("r", "helper-r-eye")):
        ids = np.unique(b.groups[grp])
        c = b.V[ids].mean(axis=0)
        r = float(np.linalg.norm(b.V[ids] - c, axis=1).mean()) * 0.98

        def paint(d):
            rr = np.hypot(d[0], d[1])
            if d[2] < -0.5 and rr < pupil_r:
                return mat_iris, pupil
            if d[2] < -0.5 and rr < iris_r:
                if limbus is not None and rr > iris_r * 0.8:
                    return mat_iris, limbus
                return mat_iris, iris
            if veins is not None:
                t = float(np.clip((abs(d[0]) - 0.5) / 0.4, 0, 1)) * 0.4
                return mat_eye, tuple(np.array(sclera[:3]) * (1 - t) + np.array(veins[:3]) * t)
            return mat_eye, sclera
        P, N, C, M, T = eyeball(c, r, paint, rings)
        if look_up:   # roll the eye about its centre: the front swings up
            a = np.radians(look_up)
            R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
            P, N = (P - c) @ R.T + c, N @ R.T
        P = P + np.array([0, 0, sink])
        out.append(rigid_part(f"eye_{side}", P, N, C, M, T, J["head"], bm.R_HEAD))
    return out


def helper(b, name, group, mat, col, joint):
    p = part_from_quads(name, b, b.groups[group], mat=mat, col=col)
    p.joints[:] = 0
    p.joints[:, 0] = J[joint]
    p.weights[:] = 0
    p.weights[:, 0] = 1
    p.region[:] = bm.R_JAW if joint == "jaw" else bm.R_HEAD
    return p


class Face:
    """Landmarks measured on the morphed mesh, so features land on this face, not a template."""

    def __init__(self, b):
        V, ids = b.V, b.body_ids
        self.head = b.joints[J["head"]]
        m = ids[b.bone("oris")[ids] > 0.3]
        self.mouth = V[m].mean(axis=0)
        front = ids[(np.abs(V[ids, 0]) < 0.006) & (V[ids, 2] < self.head[2] - 0.03)]
        chin = front[(V[front, 1] < self.mouth[1] - 0.02) & (V[front, 1] > self.mouth[1] - 0.075)]
        self.chin = V[chin[np.argmin(V[chin, 2])]]
        nose = front[(V[front, 1] > self.mouth[1] + 0.015) & (V[front, 1] < self.mouth[1] + 0.07)]
        self.nose = V[nose[np.argmin(V[nose, 2])]]
        self.eyes = [V[np.unique(b.groups[g])].mean(axis=0) for g in ("helper-l-eye", "helper-r-eye")]
        self.top = V[ids].max(axis=0)[1]


def paint_face(b, part, ids, skin, lips, brows, palms=None, face=None):
    """Lips from the orbicularis-oris weights near the mouth line; brows as arcs over the eyes; lighter palms."""
    V = b.V[ids]
    f = face or Face(b)
    col = np.tile(np.array(skin[:3], float), (len(ids), 1))
    mat = part.mat.copy()
    oris = b.bone("oris")[ids]
    dy = V[:, 1] - f.mouth[1]
    ax = np.abs(V[:, 0])
    lip = np.clip((oris - 0.25) * 3, 0, 1) * np.clip(1 - np.abs(dy) / 0.013, 0, 1) * np.clip(1 - (ax - 0.022) / 0.01, 0, 1)
    lip *= (V[:, 2] < f.mouth[2] + 0.02)
    brow = np.zeros(len(ids))
    for e in f.eyes:   # an arc 1.5-2 cm above each eye, thicker toward the nose
        rel = V - e
        along = rel[:, 0] * np.sign(e[0])                     # 0 at the eye, + toward the temple
        yc = 0.017 + 0.004 * np.cos(np.clip(along / 0.03, -1.5, 1.5) * 1.2) - 0.004 * np.clip(along / 0.03, 0, 1)
        thick = 0.0045 - 0.0018 * np.clip(along / 0.03, 0, 1)
        inside = (along > -0.018) & (along < 0.034) & (rel[:, 2] < 0.01)
        brow = np.maximum(brow, inside * np.clip(1 - np.abs(rel[:, 1] - yc) / thick, 0, 1))
    for w, c in ((lip, lips), (np.clip(brow * 1.6, 0, 1), brows)):
        col = col * (1 - w[:, None]) + np.array(c[:3], float) * w[:, None]
    mat[lip > 0.5] = MAT["lips"]
    mat[brow > 0.55] = MAT["brow"]
    if palms is not None:
        hand = b.weight_of(*rig.hand_joints("l", "r"))[ids]
        inward = -b.N[ids, 0] * np.sign(V[:, 0])
        pw = np.clip(hand * 1.5 - 0.5, 0, 1) * np.clip(inward * 1.6, 0, 1)
        col = col * (1 - pw[:, None]) + np.array(palms[:3], float) * pw[:, None]
    part.col = np.column_stack([np.clip(col, 0, 255), np.full(len(ids), 255)]).astype(np.uint8)
    part.mat = mat


SCALP_LEVELS = (0.108, 0.1, 0.062, 0.046, 0.012, -0.012)


def scalp_field(face, P, levels=SCALP_LEVELS):
    """Height above the hairline (m; > 0 on the scalp). The hairline runs high across the forehead,
    steps down past the temples to the tops of the ears, and down to the nape. Heights are above
    the head joint, at angles 0 (straight ahead), 0.7, 1.2, 1.6 (over the ear), 2.2 and pi (the back)."""
    rel = P - face.head
    ang = np.abs(np.arctan2(rel[:, 0], -(rel[:, 2] + 0.02)))
    return rel[:, 1] - np.interp(ang, [0, 0.7, 1.2, 1.6, 2.2, np.pi], levels)


def brow_field(face, P):
    """> 0 inside the eyebrows (m): an arc 1.5-2 cm above each eye, thicker toward the nose."""
    best = np.full(len(P), -1.0)
    for e in face.eyes:
        rel = P - e
        along = rel[:, 0] * np.sign(e[0])                     # 0 above the eye, + toward the temple
        a = np.clip(along / 0.03, -1.5, 1.5)
        yc = 0.017 + 0.004 * np.cos(a * 1.2) - 0.004 * np.clip(along / 0.03, 0, 1)
        thick = 0.0045 - 0.0018 * np.clip(along / 0.03, 0, 1)
        f = np.minimum.reduce([thick - np.abs(rel[:, 1] - yc), along + 0.018, 0.034 - along, 0.01 - rel[:, 2]])
        best = np.maximum(best, f)
    return best


def hair_patch(b, name, color, field, fade, offset=0.0015):
    """Hair lying on the skin where field(P) > 0 (a goatee, eyebrows), cut exactly along field = 0 and
    thinning out over its last `fade` metres, so it ends in stray hairs instead of a hard edge."""
    skin = np.isin(np.arange(len(b.V)), b.body_ids) & (b.weight_of("head", "jaw") > 0.5)
    return gm.build(b, gm.Garment(name, MAT["hair"], color, lambda bb: skin & (field(bb.V) > -0.005), offset, 1, None, None,
                                  hem=0.001, hides_skin=False, trim=lambda bb, ids, P: field(bb.V[ids]),
                                  aux=lambda bb, ids, P: 1.0 - np.clip(field(bb.V[ids]) / fade, 0, 1) * 0.92))[0]


def lashes(b, face, color=(10, 8, 7)):
    """Eyelashes on MakeHuman's lash helpers: dark at the lid, thinning to nothing at their tips."""
    out = []
    for side, e in (("l", face.eyes[0]), ("r", face.eyes[1])):
        for k in (1, 2):
            p = helper(b, f"lashes_{side}{k}", f"helper-{side}-eyelashes-{k}", MAT["hair"], color, "head")
            d = np.linalg.norm(p.pos - e, axis=1)
            p.aux = (np.clip((d - d.min()) / max(d.max() - d.min(), 1e-6), 0, 1) * 0.85).astype(np.float32)
            out.append(p)
    return out


def scalp_select(b, face, levels=SCALP_LEVELS, margin=0.0):
    """Head vertices above the hairline (see scalp_field), `margin` metres beyond it."""
    head_w = b.weight_of("head", "neck")
    return (head_w > 0.5) & (scalp_field(face, b.V, levels) > -margin) & (b.dominant != J["jaw"])


def hair_cap(b, face, name, color, levels=SCALP_LEVELS, offset=0.003, extra=None, fade=0.0, thin=0.0, mat=MAT["hair"]):
    """Short hair as a thin shell over the scalp, cut exactly along the hairline. extra(P) > 0 can
    carve it further (a slipped scalp, a parting). fade: thin out over the last metres before the
    edge, so it ends in stray hairs; thin: 0..1, how much scalp shows through everywhere."""
    def field(V):
        s = scalp_field(face, V, levels)
        return np.minimum(s, extra(V)) if extra else s
    aux = None
    if fade > 0 or thin > 0:
        aux = lambda bb, ids, P: np.maximum(thin, 1.0 - np.clip(field(bb.V[ids]) / max(fade, 1e-6), 0, 1)) * 0.92
    return gm.build(b, gm.Garment(name, mat, color, lambda bb: scalp_select(bb, face, levels, 0.012), offset, 1, None, None,
                                  hem=0.0015, hides_skin=False, trim=lambda bb, ids, P: field(bb.V[ids]), aux=aux))[0]


def scalp_anchors(b, sel, count, seed=1, prefix="loc"):
    """Farthest-point samples over the scalp: evenly spread roots for locs (or any hair the engine grows)."""
    ids = np.nonzero(sel & np.isin(np.arange(len(b.V)), b.body_ids))[0]
    rng = np.random.default_rng(seed)
    chosen = [int(rng.choice(ids))]
    d = np.linalg.norm(b.V[ids] - b.V[chosen[0]], axis=1)
    for _ in range(count - 1):
        k = int(np.argmax(d))
        chosen.append(int(ids[k]))
        d = np.minimum(d, np.linalg.norm(b.V[ids] - b.V[ids[k]], axis=1))
    head = b.joints[J["head"]]
    return [dwc.Anchor(f"{prefix}{i}", J["head"], (b.V[v] - head).astype(np.float32), b.N[v].astype(np.float32))
            for i, v in enumerate(chosen)]


def loc_rows(b, face, start, part_x=-0.012, gap=0.0115):
    """More roots where hair is looked at closest: a row along the front hairline, one either side of the
    parting. (Names go on from `start`.)"""
    ids = b.body_ids[b.weight_of("head", "neck")[b.body_ids] > 0.5]
    V, N, head = b.V[ids], b.N[ids], b.joints[J["head"]]

    def on_skin(p):
        for _ in range(4):
            d = np.linalg.norm(V - p, axis=1)
            k = np.argsort(d)[:5]
            w = 1 / (d[k] + 1e-3)
            w /= w.sum()
            q, n = (V[k] * w[:, None]).sum(0), (N[k] * w[:, None]).sum(0)
            n /= np.linalg.norm(n)
            p = p - n * ((p - q) @ n)
        return p, n
    want = [head + np.array([part_x + s * 0.0065, 0.15, z]) for z in np.arange(-0.085, 0.045, gap) for s in (-1, 1)]
    for a in np.arange(-1.45, 1.46, gap / 0.085):       # round from one ear, over the brow, to the other
        y = np.interp(abs(a), [0, 0.7, 1.2, 1.6, 2.2, np.pi], SCALP_LEVELS) + 0.004
        want.append(head + np.array([np.sin(a) * 0.085, y, -0.02 - np.cos(a) * 0.085]))
    want += [head + np.array([part_x + 0.013 * np.cos(q), 0.15, 0.05 + 0.013 * np.sin(q)]) for q in np.linspace(0, 2 * np.pi, 7)[:-1]]   # and round the crown
    out = []
    for p in want:
        q, n = on_skin(p)
        if scalp_field(face, q[None])[0] > 0.0005 and all(np.linalg.norm(q - head - o.pos) > gap * 0.6 for o in out):
            out.append(dwc.Anchor(f"loc{start + len(out)}", J["head"], (q - head).astype(np.float32), n.astype(np.float32)))
    return out


def lift(ch: dwc.Character, dy: float):
    """Raise everything (the soles of shoes lift the body)."""
    ch.joints = ch.joints + np.array([0, dy, 0], np.float32)
    for p in ch.parts:
        p.pos = (p.pos + np.array([0, dy, 0], np.float32)).astype(np.float32)


# ── The survivor ─────────────────────────────────────────────────────────────────
def survivor(data: Path) -> dwc.Character:
    """A young man from Amsterdam-Noord trying to get home (locs, goatee), dressed by someone who has had
    to think about water: a charcoal storm shell over a fine cream roll-neck, work trousers with doubled knees
    tucked into tall laced boots with rubber feet, fingerless gloves, a webbing harness for the pack
    on his back and the torch on his chest. The patterns only: recipes.py drapes, sews and dirties them."""
    macro = mhdata.Macro(gender=1.0, age_years=26, muscle=0.62, weight=0.45, height=0.5, proportions=0.7, african=1.0, caucasian=0.0)
    b = bm.build(data, macro)
    f = Face(b)
    V = b.V
    jp = {n: b.joints[i] for n, i in J.items()}
    skin, lips, brows = (74, 50, 38), (58, 38, 34), (18, 14, 12)
    dom = b.dominant
    arm = np.isin(dom, [J[n] for n in ("sho_l", "elb_l", "sho_r", "elb_r")])
    hand = np.isin(dom, [J[n] for n in rig.hand_joints("l", "r")])
    torso = np.isin(dom, [J[n] for n in ("pelvis", "spine", "chest", "neck")])
    legs = np.isin(dom, [J[n] for n in ("hip_l", "kne_l", "ank_l", "hip_r", "kne_r", "ank_r")])
    armhand = arm | hand
    waist_y = jp["pelvis"][1] + 0.05
    hem_knit, hem_shell = jp["pelvis"][1] - 0.06, jp["pelvis"][1] - 0.115
    collar_y = jp["neck"][1] + 0.035
    cuff_knit, cuff_shell = jp["wri_l"][1] + 0.012, jp["wri_l"][1] + 0.042
    boot_top = 0.275
    # Upper-body garments are cut by height, not by which joint owns the skin: the skin over the
    # hips and buttocks belongs to the hip joints, and a jacket must cover it all the same.
    upper_to = lambda bb, hem, cuff: (~armhand & (bb.V[:, 1] > hem)) | (armhand & (bb.V[:, 1] > cuff))

    def work_cut(bb, ids, P):   # roomy in the thigh, narrowing to go into a boot
        out = P.copy()
        for s in ("l", "r"):
            side = (bb.V[ids, 0] < 0) if s == "l" else (bb.V[ids, 0] >= 0)
            sel = side & (bb.V[ids, 1] < jp[f"hip_{s}"][1] - 0.04)
            out[sel] = gm.radial_min(bb, ids[sel], out[sel], jp[f"hip_{s}"], jp[f"ank_{s}"] + np.array([0, 0.05, 0]),
                                     lambda t: 0.1 - 0.044 * np.clip((t - 0.3) / 0.5, 0, 1))
        return out

    torso_c = np.array([0.0, jp["chest"][2] + 0.005])

    def open_w(y):   # half the width the shell hangs open: narrow at the collar, wider at the hem
        return 0.03 + 0.045 * np.clip((jp["chest"][1] + 0.08 - y) / 0.4, 0, 1)

    def shell_hang(bb, ids, P):   # boxy: falls straight from the chest, spanning every hollow of the back
        out = P.copy()
        t = ~armhand[ids]
        out[t] = gm.hang_straight(out[t], bb.V[ids][t, 1], jp["chest"][1] - 0.03, torso_c, taper=0.012)
        out[t] = gm.convex_slices(out[t], bb.V[ids][t, 1], torso_c)
        return out

    # Edges are cut, not snapped: each garment is selected a little beyond its lines, then trimmed
    # exactly along them (garments.clip), so hems, cuffs and necklines are clean curves.
    def neck_curve(P, y_back, y_front):
        """A line round the neck, higher at the back than the front, at P's angle round the neck."""
        d = P[:, [0, 2]] - np.array([0.0, jp["neck"][2]])
        c = d[:, 1] / np.maximum(np.linalg.norm(d, axis=1), 1e-6)       # +1 at the back, -1 at the front
        return y_front + (y_back - y_front) * (0.5 + 0.5 * c)

    def hem_and_cuffs(ids, P, hem, cuff):   # > 0 above the hem on the body, above the cuff on the sleeves
        return np.where(armhand[ids], P[:, 1] - cuff, P[:, 1] - hem)

    def knit_trim(bb, ids, P):
        # Round the neck and no further: at the front it ends where the throat turns forward into the chin
        # (followed any higher it runs out along the jaw like a shelf), rising to the hairline behind.
        n = jp["neck"]
        chin = np.where(P[:, 1] > n[1] - 0.03, P[:, 2] - (n[2] - 0.0885), 1.0)
        return np.minimum.reduce([hem_and_cuffs(ids, P, hem_knit, cuff_knit), neck_curve(P, n[1] + 0.041, n[1] + 0.003) - P[:, 1], chin])

    def shell_trim(bb, ids, P):
        front = ~armhand[ids] & (P[:, 2] < torso_c[1] - 0.04)
        opening = np.where(front, np.abs(P[:, 0]) - open_w(P[:, 1]), 1.0)
        neckline = neck_curve(P, jp["neck"][1] + 0.012, jp["neck"][1] - 0.03) - P[:, 1]   # sits at the base of the neck
        return np.minimum(np.minimum(hem_and_cuffs(ids, P, hem_shell, cuff_shell), neckline), opening)

    # The shell's hood lies on the back, seen from behind as a U: wide at the collar, a rounded point below.
    hood_top, hood_bot = jp["neck"][1] + 0.045, jp["chest"][1] - 0.02
    hood_w = lambda y: 0.1 * np.sqrt(np.clip((y - hood_bot) / (hood_top - hood_bot) * 1.7, 0, 1))
    hood_line = lambda x: hood_top - 3.2 * x ** 2
    hood_trim = lambda bb, ids, P: np.minimum(hood_line(P[:, 0]) + 0.004 - P[:, 1], hood_w(P[:, 1]) + 0.004 - np.abs(P[:, 0]))
    trousers_trim = lambda bb, ids, P: np.minimum(P[:, 1] - (boot_top - 0.045), np.where(legs[ids], 1.0, waist_y - P[:, 1]))
    strap_x = lambda y: 0.088 + 0.05 * np.clip((jp["chest"][1] + 0.1 - y) / 0.23, 0, 1) ** 2   # strap centre, out toward the armpit

    def by_arm(torso_off, arm_off):   # per-vertex offset: sleeves sit closer to the arm than the body panels
        return lambda bb, ids: torso_off + (arm_off - torso_off) * bb.weight_of("sho_l", "elb_l", "wri_l", "sho_r", "elb_r", "wri_r")[ids]

    def hood_puff(bb, ids, P, N):   # the hood lies folded on the back: fullest in the middle
        rel = bb.V[ids] - np.array([0, jp["chest"][1] + 0.11, 0])
        return 0.024 * np.clip(1 - (rel[:, 0] / 0.13) ** 2 - (rel[:, 1] / 0.12) ** 2, 0, 1)

    # Fingerless gloves: the hand as far as the middle of each finger's first bone, the wrist above it.
    def glove_field(ids, P):
        out = np.minimum(jp["wri_l"][1] + 0.034 - P[:, 1], 1.0)
        for sd in ("l", "r"):
            for fg in ("thumb", "index", "middle", "ring", "little"):
                a, c = J[f"{fg}1_{sd}"], J[f"{fg}2_{sd}"]
                d = b.joints[c] - b.joints[a]
                L = float(np.linalg.norm(d))
                along = (P - b.joints[a]) @ (d / L)
                on = np.isin(dom[ids], [a, c, J[f"{fg}3_{sd}"]])
                out = np.where(on, np.minimum(out, (0.72 if fg != "thumb" else 0.9) * L - along), out)
        return out

    front_open = lambda P: (P[:, 2] < torso_c[1] - 0.02) & (np.abs(P[:, 0]) < open_w(P[:, 1]) - 0.03)   # well inside the trim line
    shins = lambda bb: np.isin(dom, [J[n] for n in ("kne_l", "ank_l", "kne_r", "ank_r")])
    garments = [
        gm.Garment("trousers", MAT["cloth"], (58, 58, 50), lambda bb: (legs | (torso & (bb.V[:, 1] < waist_y + 0.03))) & ~hand & (bb.V[:, 1] > boot_top - 0.09),
                   lambda bb, ids: 0.004 + 0.005 * np.clip((bb.V[ids, 1] - boot_top) / 0.12, 0, 1), 3, work_cut, None, trim=trousers_trim),
        gm.Garment("knit", MAT["knit"], (196, 184, 158), lambda bb: upper_to(bb, hem_knit - 0.03, cuff_knit - 0.03) & (bb.V[:, 1] < collar_y + 0.045),
                   lambda bb, ids: by_arm(0.0075, 0.006)(bb, ids) - 0.0045 * np.clip((bb.V[ids, 1] - jp["neck"][1] + 0.03) / 0.03, 0, 1), 4, None, None,
                   hem=0.0025, tension=10, trim=knit_trim),   # fine and close, closest at the neck
        gm.Garment("shell", MAT["cloth"], (40, 43, 47), lambda bb: upper_to(bb, hem_shell - 0.03, cuff_shell - 0.03) & (bb.V[:, 1] < collar_y + 0.01)
                   & ~front_open(bb.V), by_arm(0.025, 0.0135), 6, shell_hang, None, hem=0.007, tension=45, trim=shell_trim),
        gm.Garment("hood", MAT["cloth"], (40, 43, 47), lambda bb: (torso | np.isin(bb.dominant, [J["neck"]])) & (bb.V[:, 2] > jp["neck"][2] + 0.025)
                   & (bb.V[:, 1] > hood_bot - 0.02) & (bb.V[:, 1] < hood_line(bb.V[:, 0]) + 0.03) & (np.abs(bb.V[:, 0]) < hood_w(bb.V[:, 1]) + 0.03),
                   0.046, 5, None, hood_puff, hem=0.012, hides_skin=False, trim=hood_trim),
        gm.Garment("gloves", MAT["leather"], (30, 26, 22), lambda bb: (hand | arm) & (bb.V[:, 1] < jp["wri_l"][1] + 0.06), 0.0026, 1, None, None,
                   hem=0.002, trim=lambda bb, ids, P: glove_field(ids, P)),
        gm.Garment("shafts", MAT["leather"], (56, 36, 24), lambda bb: shins(bb) & (bb.V[:, 1] < boot_top + 0.03) & (bb.V[:, 1] > 0.05), 0.013, 6,
                   lambda bb, ids, P: _shaft(bb, ids, P, jp), None, hem=0.006, tension=10,
                   trim=lambda bb, ids, P: np.minimum(boot_top + 0.012 * np.clip(-(P[:, 2] - jp["ank_l"][2]) / 0.06, -1, 1) - P[:, 1], P[:, 1] - 0.075)),
    ]
    hidden = np.zeros(len(b.body_quads), bool)
    parts = []
    for g in garments:
        p, h = gm.build(b, g)
        parts.append(p)
        hidden |= h
    shell = next(p for p in parts if p.name == "shell")
    trousers = next(p for p in parts if p.name == "trousers")
    front = lambda P: P[:, 2] < torso_c[1] - 0.04
    # The harness: webbing over each shoulder and down the chest, curving out under the arms to the bag.
    strap_lo, strap_w = jp["chest"][1] - 0.15, 0.0185
    strap_in = lambda P: np.minimum(strap_w - np.abs(np.abs(P[:, 0]) - strap_x(P[:, 1])), P[:, 1] - strap_lo)   # > 0 on the webbing
    parts.append(gm.clip_overlay(b, shell, "straps", MAT["cloth"], (30, 30, 28), strap_in, lift=0.008, hem=0.005, detail=1))
    parts.append(gm.collar(b, shell, "collar", MAT["cloth"], (42, 45, 49), jp["neck"], above=jp["neck"][1] - 0.06, stand=0.03, fall=0.04, point=0.045))

    def zips(P):   # taped zips down both edges of the front
        return np.where(front(P), np.minimum.reduce([0.0065 - np.abs(np.abs(P[:, 0]) - open_w(P[:, 1]) - 0.0065),
                                                    P[:, 1] - hem_shell - 0.004, jp["neck"][1] - 0.045 - P[:, 1]]), -1.0)
    parts.append(gm.clip_overlay(b, shell, "zips", MAT["metal"], (46, 46, 48), zips, lift=0.0015, hem=0.002, detail=1))

    def boxes(P, spots):   # patch pockets and flaps: (x, y, half width, half height) on either side, corners nipped off
        best = np.full(len(P), -1.0)
        for cx, cy, hw, hh, where in spots:
            u, v = hw - np.abs(np.abs(P[:, 0]) - cx), hh - np.abs(P[:, 1] - cy)
            best = np.maximum(best, np.where(where(P), np.minimum.reduce([u, v, (u + v - 0.012) * 0.7071]), -1.0))
        return best
    hip = hem_shell + 0.095
    parts.append(gm.clip_overlay(b, shell, "pockets", MAT["cloth"], (38, 41, 45), lambda P: boxes(P, [(0.12, hip, 0.05, 0.07, front)]), lift=0.0035, hem=0.004, detail=1))
    parts.append(gm.clip_overlay(b, shell, "flaps", MAT["cloth"], (38, 41, 45), lambda P: boxes(P, [(0.12, hip + 0.062, 0.054, 0.021, front)]), lift=0.0055, hem=0.003, detail=1))
    leg_front = lambda P: P[:, 2] < jp["kne_l"][2] + 0.01
    knee_x, knee_y = abs(jp["kne_l"][0]), jp["kne_l"][1]
    parts.append(gm.clip_overlay(b, trousers, "knees", MAT["cloth"], (44, 44, 40), lambda P: boxes(P, [(knee_x, knee_y + 0.01, 0.064, 0.125, leg_front)]), lift=0.002, hem=0.0025, detail=1))
    out_side = lambda P: np.abs(P[:, 0]) > abs(jp["hip_l"][0]) + 0.03
    mid_z = jp["kne_l"][2]

    def thigh(P):   # a cargo pocket on the outside of each thigh
        u, v = 0.068 - np.abs(P[:, 2] - mid_z), 0.085 - np.abs(P[:, 1] - (knee_y + 0.235))
        return np.where(out_side(P), np.minimum.reduce([u, v, (u + v - 0.014) * 0.7071]), -1.0)

    def thigh_flap(P):
        return np.where(out_side(P), np.minimum(0.072 - np.abs(P[:, 2] - mid_z), 0.024 - np.abs(P[:, 1] - (knee_y + 0.312))), -1.0)
    parts.append(gm.clip_overlay(b, trousers, "cargo", MAT["cloth"], (56, 56, 48), thigh, lift=0.004, hem=0.005, detail=1))
    parts.append(gm.clip_overlay(b, trousers, "cargo_flaps", MAT["cloth"], (56, 56, 48), thigh_flap, lift=0.0065, hem=0.003, detail=1))
    for sd in ("l", "r"):   # the boots' rubber feet, and the feet they hide
        parts.append(gm.shoe(b, sd, f"boot_{sd}", MAT["rubber"], (26, 24, 24), MAT["rubber"], (16, 15, 15), sole=0.024, margin=0.0125, shaft_top=0.115))
        feet = np.isin(b.dominant[b.body_quads], [J[f"ank_{sd}"]]).all(axis=1) & (V[b.body_quads][:, :, 1].max(axis=1) < 0.12)
        hidden |= feet
    # The body, minus skin that clothes cover (no poke-through, less to draw).
    body_quads = b.body_quads[~hidden]
    bodyp = part_from_quads("body", b, body_quads, mat=MAT["skin"], col=skin)
    paint_face(b, bodyp, np.unique(body_quads), skin, lips, brows, palms=(140, 102, 82), face=f)
    parts.insert(0, bodyp)
    scalp = scalp_select(b, f)
    parts.append(hair_cap(b, f, "hair_cap", (20, 16, 13)))
    parts += lashes(b, f)
    parts += eyes(b, sclera=(196, 186, 172), iris=(40, 24, 16), iris_r=0.5)
    parts.append(helper(b, "teeth_up", "helper-upper-teeth", MAT["tooth"], (230, 224, 206), "head"))
    parts.append(helper(b, "teeth_lo", "helper-lower-teeth", MAT["tooth"], (230, 224, 206), "jaw"))
    parts.append(helper(b, "tongue", "helper-tongue", MAT["tongue"], (150, 80, 82), "jaw"))
    rows = loc_rows(b, f, 1000)                      # one loc per section of scalp, a thumb's width apart,
    anchors = [a for a in scalp_anchors(b, scalp, 190, seed=7) if all(np.linalg.norm(a.pos - o.pos) > 0.009 for o in rows)] + rows   # closer at the edges
    chest = b.joints[J["chest"]]
    ids = b.body_ids
    back = V[ids][np.argmax(V[ids, 2] * (np.abs(V[ids, 0]) < 0.03) * (np.abs(V[ids, 1] - (chest[1] + 0.03)) < 0.03))]
    anchors.append(dwc.Anchor("bag", J["chest"], (back - chest).astype(np.float32), np.array([0, 0, 1], np.float32)))
    strap = np.array([-0.095, chest[1] + 0.02, 0])
    strap[2] = V[ids][np.argmin(np.linalg.norm(V[ids][:, [0, 1]] - strap[[0, 1]], axis=1) + (V[ids][:, 2] > 0) * 9), 2]
    anchors.append(dwc.Anchor("flashlight", J["chest"], (strap - chest + np.array([0, 0, -0.045])).astype(np.float32),
                              np.array([0, 0, -1], np.float32)))
    marks = {"mouth": f.mouth, "chin": f.chin, "nose": f.nose}   # (where the face is, for the sculptor)
    anchors += [dwc.Anchor(f"mark_{k}", J["head"], (v - b.joints[J["head"]]).astype(np.float32), np.array([0, 0, -1], np.float32)) for k, v in marks.items()]
    ch = dwc.Character(b.joints.astype(np.float32), parts, anchors)
    lift(ch, 0.024)   # boot soles
    return ch


def _shaft(b, ids, P, jp):
    """A boot's leg: a leather tube that stands off the shin and spans the hollow of the ankle."""
    out = P.copy()
    for s in ("l", "r"):
        sel = (b.V[ids, 0] < 0) if s == "l" else (b.V[ids, 0] >= 0)
        out[sel] = gm.radial_min(b, ids[sel], out[sel], jp[f"kne_{s}"], jp[f"ank_{s}"], lambda t: 0.074 - 0.013 * np.clip((t - 0.45) / 0.45, 0, 1))
    return out


CAST = {"survivor": survivor}
