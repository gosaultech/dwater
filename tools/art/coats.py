# damned_waters/tools/art/coats.py
"""Purpose: the hall's coats. Somebody else's real ones, scanned hanging on their hooks (CC BY models from
tools/assets/models.json), cut off the wall they hung on, turned to hang on ours, any maker's mark
painted out. manor_props.coats puts them on the pegs.

  python3 tools/assets/sketchfab.py fetch clothes_hanging jackets_wall && python3 tools/art/coats.py [--look sheet.jpg]
Cached outside git: pipeline_out/assets/coats/<name>.npz (pos in metres: x along the wall, y up, z out of
it, the peg at 0; tris; uv from the picture's top left; pegs) and <scan>.jpg, the cloth's own picture.
Libraries: numpy (arrays), scipy (which triangles hang together), Pillow (pictures).

ELI5: a coat modelled by hand looks like clay, because cloth has a thousand small habits nobody would
think to model. So photograph a real coat from all sides, and cut round it with scissors.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
SCANS = REPO / "pipeline_out" / "assets" / "sketchfab"
OUT = REPO / "pipeline_out" / "assets" / "coats"
# A scan as it comes: which of its axes run along the wall, up and out of it; the corners of the part to look at.
SCAN = {"clothes_hanging": {"axes": ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), "above": -0.95, "out": 0.0},
        "jackets_wall": {"axes": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "above": -1.0, "out": -1.0}}

# What to cut: the scan, the way round it with the scissors (metres on look()'s grid, the wall true), and
# where its loop is over the peg ("pegs": that one and the others it needs, from there). "marks": where a
# maker's name is: a box on that grid. "wall": the scan's wall in its own shadow, as (lightest, darkest channel at
# least). "guess": the longest edge a real triangle of it has. "dark": boxes where only dark cloth
# is wanted, not what shows behind it.
COATS = {
    "quilted": {"scan": "clothes_hanging", "peg": (0.16, 0.73), "marks": [(-0.055, 0.33, 0.02, 0.47)], "pegs": [(-0.14, 0.0), (0.0, 0.0), (0.12, 0.0), (0.2, 0.0)], "dark": [(0.3, -0.5, 0.5, 0.8)],
                "round": [(-0.13, 0.8), (0.315, 0.8), (0.33, 0.65), (0.345, 0.5), (0.355, 0.3), (0.39, 0.15), (0.4, 0.0), (0.425, -0.1), (0.4, -0.28), (0.2, -0.46), (-0.13, -0.46)]},
    "family": {"scan": "jackets_wall", "peg": (0.25, 0.27), "pegs": [(0.0, 0.0), (-0.26, -0.22)], "marks": [], "wall": (140, 80), "guess": 0.25,
               "dark": [(0.3, -0.13, 0.4, 0.4), (-0.3, -0.95, -0.14, -0.56), (0.11, -0.95, 0.16, -0.78), (-0.3, -1.1, 0.2, -0.88)],
               "round": [(0.17, 0.35), (0.32, 0.35), (0.37, 0.04), (0.33, -0.1), (0.31, -0.16), (0.355, -0.37), (0.36, -0.58), (0.27, -0.6), (0.265, -0.72), (0.2, -0.76), (0.12, -0.77),
                         (0.1, -0.8), (-0.21, -0.8), (-0.26, -0.5), (-0.2, -0.2), (-0.12, 0.0), (-0.06, 0.12), (0.03, 0.12), (0.09, 0.05), (0.17, 0.17)]},
}


def read_gltf(d):
    """A scan's points, picture coordinates and triangles, in its own frame, and its picture's path."""
    d = Path(d)
    g, raw = json.loads((d / "scene.gltf").read_text()), np.fromfile(d / "scene.bin", np.uint8)

    def acc(i):
        a = g["accessors"][i]
        v, n = g["bufferViews"][a["bufferView"]], {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        t = np.dtype({5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]])
        at, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride") or n * t.itemsize
        return raw[at + np.arange(a["count"])[:, None] * step + np.arange(n * t.itemsize)].copy().view(t).reshape(-1, n)

    P, U, T = [], [], []

    def walk(i, M):
        n = g["nodes"][i]
        if "matrix" in n:
            M = M @ np.array(n["matrix"], float).reshape(4, 4).T
        elif n.keys() & {"rotation", "scale", "translation"}:
            raise ValueError(f"{d}: a node placed by parts, not by a matrix")
        for p in g["meshes"][n["mesh"]]["primitives"] if "mesh" in n else ():
            v = acc(p["attributes"]["POSITION"])
            T.append(acc(p["indices"]).reshape(-1, 3).astype(np.int64) + sum(map(len, P)))
            P.append(v @ M[:3, :3].T + M[:3, 3])
            U.append(acc(p["attributes"]["TEXCOORD_0"]))
        for c in n.get("children", ()):
            walk(c, M)

    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    return np.concatenate(P), np.concatenate(U), np.concatenate(T), d / g["images"][0]["uri"]


def areas(P, T):
    return np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) / 2


def wall_plane(C, weight, seed=0, tries=300, near=0.012):
    """The flat thing most of these points lie on: (a point on it, its normal, toward +z)."""
    r = np.random.default_rng(seed)
    C = C[r.choice(len(C), min(len(C), 20000), p=weight / weight.sum())]
    best = (0, None)
    for _ in range(tries):
        a, b, c = C[r.choice(len(C), 3, replace=False)]
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-4:
            continue
        n /= np.linalg.norm(n)
        n = n if n[2] > 0 else -n
        if n[2] > 0.8:   # (a wall, not its reveal)
            on = np.abs((C - a) @ n) < near
            best = max(best, (int(on.sum()), (a, n, on)), key=lambda x: x[0])
    on = best[1][2]
    c = C[on].mean(0)
    n = np.linalg.svd(C[on] - c, full_matrices=False)[2][2]
    return c, n if n[2] > 0 else -n


def hang_true(P, c, n):
    """The scan turned so its wall is the plane z = 0 and up is up."""
    y = np.array([0.0, 1.0, 0.0]) - n * n[1]
    y /= np.linalg.norm(y)
    return (P - c) @ np.stack([np.cross(y, n), y, n], 1)


def inside(poly, x, y):
    """Which points are inside a polygon [(x, y), ...]."""
    hit = np.zeros(len(x), bool)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        cross = (y0 > y) != (y1 > y)
        hit ^= cross & (x < (x1 - x0) * (y - y0) / ((y1 - y0) or 1e-12) + x0)
    return hit


def patches(T, n, area):
    """For each triangle, how much cloth hangs together with it (the area of its connected piece)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    i, j = np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]]
    _, lab = connected_components(coo_matrix((np.ones(len(i), np.int8), (i, j)), (n, n)), directed=False)
    return np.bincount(lab[T[:, 0]], area)[lab[T[:, 0]]]


def pale(rgb):
    """Wall colour: light, and hardly any hue."""
    return (rgb.min(-1) > 105) & (np.ptp(rgb, axis=-1) < 75)


def shell(name):
    """A whole scan with its wall made true: (points, uvs, triangles, each triangle's colour, the picture)."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    s = SCAN[name]
    P, U, T, pic = read_gltf(SCANS / name / "gltf")
    P = P @ np.array(s["axes"], float).T
    _, first, inv = np.unique(np.round(P * 1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    im = Image.open(pic).convert("RGB")
    im.thumbnail((4096, 4096), Image.LANCZOS)
    px = np.asarray(im).copy()
    uv = U[T].mean(1) % 1
    C = px[(uv[:, 1] * (px.shape[0] - 1)).astype(int), (uv[:, 0] * (px.shape[1] - 1)).astype(int)].astype(int)
    mid, a = P[T].mean(1), areas(P, T)
    see = pale(C) & (mid[:, 1] > s["above"]) & (mid[:, 2] > s["out"])
    P = hang_true(P, *wall_plane(mid[see], a[see]))
    return P, U, T, inv.ravel()[T], C, px


def unmark(px, tris):
    """Paint a maker's mark out of the cloth's picture: inside these triangles of it (picture coordinates,
    0..1), whatever is much lighter than the cloth, or black, takes the colour of the cloth round it."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import binary_dilation, gaussian_filter
    h, w = px.shape[:2]
    m = Image.new("1", (w, h))
    d = ImageDraw.Draw(m)
    for t in tris:
        d.polygon([(u % 1 * w, v % 1 * h) for u, v in t], fill=1)
    m = np.asarray(m)
    y, x = np.nonzero(m)
    if not len(y):
        return px
    b = (slice(max(0, y.min() - 24), y.max() + 24), slice(max(0, x.min() - 24), x.max() + 24))
    part, inn = px[b].astype(float), m[b]
    cloth = np.median(part[inn], 0)
    odd = (part.min(-1) - cloth.min() > 40) | (part.max(-1) < 0.42 * cloth.max())      # (a pale thread's least channel gives it away)
    odd = binary_dilation(inn & odd, iterations=3)
    keep = (inn & ~odd).astype(float)
    k = gaussian_filter(keep, 7) + 1e-9
    fill = np.stack([gaussian_filter(part[..., c] * keep, 7) / k for c in range(3)], -1)
    fill = np.where(k[..., None] > 0.02, fill, cloth)
    out = px.copy()
    out[b] = np.where(odd[..., None], fill, part).astype(np.uint8)
    return out


def cut(P, T, C, weld, spec, lift=0.012, shy=0.1, scrap=6e-4):
    """The triangles of one coat: inside the scissors' way round, off the wall, not the wall's own colour
    down near it (nor, anywhere, a whole patch of it), none of the big triangles a scanner guesses its
    holes shut with, and no crumbs."""
    q, a, n = P[T], areas(P, T), int(weld.max()) + 1
    m, long = q.mean(1), np.linalg.norm(q - np.roll(q, 1, 1), axis=2).max(1)
    keep = inside(spec["round"], m[:, 0], m[:, 1]) & (m[:, 2] > lift) & ~(pale(C) & (m[:, 2] < shy)) & (long < spec.get("guess", 0.03))
    for x0, y0, x1, y1 in spec.get("dark", ()):
        keep &= (m[:, 0] < x0) | (m[:, 0] > x1) | (m[:, 1] < y0) | (m[:, 1] > y1) | (C.max(1) < 90)
    if "wall" in spec:   # (a lit fold of a tan coat is wall colour too, but only a thumb's breadth of it)
        w = np.nonzero(keep & (C.max(1) > spec["wall"][0]) & (C.min(1) > spec["wall"][1]))[0]
        keep[w[patches(weld[w], n, a[w]) > scrap]] = False
    i = np.nonzero(keep)[0]
    return i[patches(weld[i], n, a[i]) > 0.03 * a[i].sum()]


def open_edges(E):
    """Which of these edges (triangles' sides 0-1, 1-2, 2-0, one after another) have cloth on one side only."""
    _, which, n = np.unique(np.sort(E, 1), axis=0, return_inverse=True, return_counts=True)
    return n[which.ravel()] == 1


def sides(T):
    return np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])


def hem(P, T, W, teeth=4, passes=40, follow=30):
    """Scissors leave saw teeth where the triangles ended: snip the loose corners, then draw the edge into a
    smooth line, the cloth beside it following. W: the triangles by welded corner. Returns (points, triangles)."""
    from scipy.sparse import coo_matrix, diags
    for _ in range(teeth):
        whole = open_edges(sides(W)).reshape(3, -1).sum(0) < 2
        T, W = T[whole], W[whole]
    n = int(W.max()) + 1
    q = np.zeros((n, 3))
    q[W.ravel()] = P[T.ravel()]
    E = sides(W)

    def mean_of(edges):
        i, j = np.r_[edges[:, 0], edges[:, 1]], np.r_[edges[:, 1], edges[:, 0]]
        A = coo_matrix((np.ones(len(i)), (i, j)), (n, n)).tocsr()
        return diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A

    edge = E[open_edges(E)]
    on = np.unique(edge)
    M, s = mean_of(edge), q.copy()
    for _ in range(passes):
        s[on] += 0.5 * ((M @ s)[on] - s[on])
    move, M = np.zeros_like(q), mean_of(E)
    for _ in range(follow):
        move = M @ move
        move[on] = s[on] - q[on]
    Q = P.copy()
    Q[T.ravel()] += move[W.ravel()]
    return Q, T


def make(names):
    from PIL import Image
    OUT.mkdir(parents=True, exist_ok=True)
    for scan in dict.fromkeys(COATS[k]["scan"] for k in names):
        P, U, T, weld, C, px = shell(scan)
        for k, c in COATS.items():
            if c["scan"] != scan:
                continue
            m = P[T].mean(1)
            for x0, y0, x1, y1 in c["marks"]:
                px = unmark(px, U[T[(m[:, 0] > x0) & (m[:, 0] < x1) & (m[:, 1] > y0) & (m[:, 1] < y1) & (m[:, 2] > 0.03)]])
            f = cut(P, T, C, weld, c)
            Q, t = hem(P, T[f], weld[f])
            used, t = np.unique(t[areas(Q, t) > 1e-10], return_inverse=True)
            pos = Q[used] - [*c["peg"], 0.0]
            np.savez_compressed(OUT / f"{k}.npz", pos=pos.astype(np.float32), uv=U[used].astype(np.float32), tris=t.reshape(-1, 3).astype(np.int32), picture=scan, pegs=np.array(c["pegs"]))
            print(f"[coats] {k}: {t.size // 3} triangles, {pos.min(0).round(2)} to {pos.max(0).round(2)}")
        Image.fromarray(px).save(OUT / f"{scan}.jpg", quality=93)


def look(name, out, px=700):
    """A flat elevation of a scan with a grid every ten centimetres: where to cut."""
    from PIL import Image, ImageDraw
    P, U, T, _, C, pic = shell(name)
    m = P[T].mean(1)
    lo, hi = np.quantile(m, 0.001, 0), np.quantile(m, 0.999, 0)
    lo[1] = max(lo[1], hi[1] - 1.6)
    r, a = np.random.default_rng(0), areas(P, T)
    f = r.choice(len(T), 5_000_000, p=a / a.sum())
    w = r.dirichlet((1, 1, 1), len(f))
    q, uv = np.einsum("ij,ijk->ik", w, P[T[f]]), np.einsum("ij,ijk->ik", w, U[T[f]]) % 1
    x, y = ((q[:, 0] - lo[0]) * px).astype(int), ((hi[1] - q[:, 1]) * px).astype(int)
    W, H = ((hi - lo)[:2] * px).astype(int)
    ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
    o = np.nonzero(ok)[0][np.argsort(q[ok, 2])]
    im = np.zeros((H, W, 3), np.uint8)
    im[y[o], x[o]] = np.clip(pic[(uv[o, 1] * (pic.shape[0] - 1)).astype(int), (uv[o, 0] * (pic.shape[1] - 1)).astype(int)] * 1.4, 0, 255)
    im = Image.fromarray(im)
    d = ImageDraw.Draw(im)
    for k in np.arange(np.ceil(lo[0] * 10), hi[0] * 10):
        d.line([((k / 10 - lo[0]) * px, 0), ((k / 10 - lo[0]) * px, H)], (255, 0, 0) if k % 5 else (0, 255, 255))
        d.text(((k / 10 - lo[0]) * px + 2, 2), f"{k / 10:.1f}", (255, 255, 0))
    for k in np.arange(np.ceil(lo[1] * 10), hi[1] * 10):
        d.line([(0, (hi[1] - k / 10) * px), (W, (hi[1] - k / 10) * px)], (255, 0, 0) if k % 5 else (0, 255, 255))
        d.text((2, (hi[1] - k / 10) * px + 1), f"{k / 10:.1f}", (255, 255, 0))
    im.save(out, quality=88)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Cut the hall's coats out of the scans.")
    ap.add_argument("names", nargs="*", default=[])
    ap.add_argument("--look", help="only draw each scan flat, with a grid, to <this>_<scan>.jpg")
    a = ap.parse_args(argv)
    t0 = time.time()
    if a.look:
        for k in SCAN:
            look(k, f"{a.look}_{k}.jpg")
    else:
        make(a.names or list(COATS))
    print(f"[coats] {time.time() - t0:.0f}s")


if __name__ == "__main__":
    sys.exit(main())
