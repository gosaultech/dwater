# damned_waters/tools/art/vuur.py
"""Purpose: films a simulated fire (tools/blender/fire_sim.py) from a street's own cameras, for the game to play over the
painting: flames, the smoke they light from below, and both again in the canal's moving water.

  python3 tools/art/vuur.py --sim DIR --room rokin_zuid --prop CERES [--shots g,j] [--frames 64] [--still 10]

For each view it writes game/assets/rooms/<room>/<shot>_vuur.jpg, a sheet of frames, and says in <shot>_vuur.json where in the view
they belong. A pixel holds three numbers, not a colour (the shader mixes the colour, engine/src/shaders.cpp VUUR_FS): how much
flame (R), how much firelight in the smoke (G), how much the smoke hides (B). `--still n` writes frame n in colour over the plate.

ELI5: the fire was burnt once in a glass tank; here a film crew sits down in each of the street's seats and films the tank.
"""
from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, zoom

REPO = Path(__file__).resolve().parents[2]
F0 = 0.02                       # what still water mirrors, looked straight down on


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ── where things are ─────────────────────────────────────────────────────────────────────────
def camera(shot: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]:
    """Where a shot's lens is, its right, up and forward, and the tangent of half its (upright) field of view."""
    p, at = np.array(shot["pos"], float), np.array(shot["look_at"], float)
    f = (at - p) / np.linalg.norm(at - p)
    r = np.cross(f, [0.0, 1.0, 0.0])
    r /= np.linalg.norm(r)
    return p, r, np.cross(r, f), f, math.tan(math.radians(shot["fov"]) / 2)


def project(q: np.ndarray, cam) -> np.ndarray:
    """Points (n, 3) of the room on the picture: u right, v down, 0..1; and how far off, along the lens's axis."""
    p, r, u, f, t = cam
    d = q - p
    z = d @ f
    k = np.maximum(z, 1e-3) * t
    return np.stack([d @ r / k / (16 / 9) / 2 + 0.5, 0.5 - d @ u / k / 2, z], -1)


class Tank:
    """The simulated box, standing in the room where the prop stands: its own x along the boat, y across, z up."""

    def __init__(self, box: dict, pos, yaw: float, foot: float):
        self.low, self.size, self.shape = (np.array(box[k], float) for k in ("low", "size", "shape"))
        self.pos, self.foot = np.array(pos, float), foot            # (foot: how high over the prop's own zero the tank's z 0 is)
        a = math.radians(yaw)
        self.turn = np.array([[math.cos(a), 0.0, -math.sin(a)], [math.sin(a), 0.0, math.cos(a)], [0.0, 1.0, 0.0]])       # room -> tank

    def inside(self, q: np.ndarray) -> np.ndarray:
        return (q - self.pos - [0.0, self.foot, 0.0]) @ self.turn.T

    def outside(self, q: np.ndarray) -> np.ndarray:
        return q @ self.turn + self.pos + [0.0, self.foot, 0.0]

    def cells(self, q: np.ndarray) -> np.ndarray:
        return (q - self.low) / self.size * self.shape - 0.5

    def corners(self, top: float = 1e9) -> np.ndarray:
        hi = self.low + self.size
        hi[2] = min(hi[2], top)
        return self.outside(np.array([[(self.low, hi)[i >> k & 1][k] for k in range(3)] for i in range(8)]))


def span(o: np.ndarray, d: np.ndarray, low: np.ndarray, high: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Where rays (n, 3) enter and leave a box."""
    with np.errstate(divide="ignore", invalid="ignore"):
        a, b = (low - o) / d, (high - o) / d
    return np.maximum(np.nanmax(np.minimum(a, b), -1), 0.0), np.nanmin(np.maximum(a, b), -1)


# ── what burns ───────────────────────────────────────────────────────────────────────────────
def sheets(flame: np.ndarray) -> np.ndarray:
    """A flame's light by how far its gas has burnt (1 fresh .. 0 done). It glows where fuel meets air, in thin torn sheets, and
    dies out as it cools; the rich middle is dull."""
    f = np.clip(flame, 0.0, 1.0)
    return 2.1 * np.exp(-((f - 0.28) / 0.13) ** 2) * np.clip(f / 0.12, 0, 1) ** 2 + 0.75 * f ** 2.2


def lamp(light: np.ndarray, soot: np.ndarray, cell: float) -> np.ndarray:
    """How brightly the fire lights each spot of the tank (its smoke mostly), a coarse sum over all of the flame, dimmed by the soot between."""
    n = 4
    pad = [(0, -s % n) for s in light.shape]
    small = lambda a: np.pad(a, pad).reshape(*(q for s, p in zip(a.shape, pad) for q in ((s + p[1]) // n, n))).mean((1, 3, 5))  # noqa: E731
    e, k = small(light), small(soot)
    h = cell * n
    grid = [np.fft.fftfreq(2 * s, 1 / (2 * s)) * h for s in e.shape]
    r2 = sum(g ** 2 for g in np.meshgrid(*grid, indexing="ij")) + (0.8 * h) ** 2
    thick = float(np.average(k, weights=e + 1e-6)) + 0.03
    far = np.exp(-0.35 * thick * np.sqrt(r2)) / (4 * math.pi * r2) * h ** 3
    size = [2 * s for s in e.shape]
    ax = (0, 1, 2)
    out = np.fft.irfftn(np.fft.rfftn(e, size, ax) * np.fft.rfftn(far, size, ax), size, ax)[tuple(slice(0, s) for s in e.shape)]
    return np.maximum(zoom(out, n, order=1, grid_mode=True, mode="nearest")[tuple(slice(0, s) for s in light.shape)], 0).astype(np.float32)


def ripples(q: np.ndarray, t: float) -> np.ndarray:
    """Which way the canal's water leans at spots (n, 2: x, z) at `t` (0..1 of the loop): small waves, each a whole number of beats a
    loop, so the film joins up."""
    w = np.zeros((len(q), 2))
    for i, (deg, long, steep, beats) in enumerate(((20, 1.7, 0.030, 2), (75, 1.1, 0.030, 3), (130, 0.71, 0.034, 4), (-40, 0.43, 0.036, 5), (100, 0.29, 0.03, 6), (10, 0.19, 0.022, 8))):
        a = math.radians(deg)
        k = np.array([math.cos(a), math.sin(a)])
        ph = 2 * math.pi * (q @ k / long - beats * t) + i * 2.4 + 1.3 * np.sin(q @ k[::-1] * 0.9 + i)
        w += steep * np.cos(ph)[:, None] * k
    return w


def march(tank: Tank, V: dict, o: np.ndarray, d: np.ndarray, step: float, jitter: np.ndarray) -> np.ndarray:
    """What rays (in the tank's frame) gather: flame, firelit smoke, and how much gets through."""
    a, b = span(o, d, tank.low, tank.low + tank.size)
    out = np.zeros((len(o), 3))
    out[:, 2] = 1.0
    live = np.nonzero(b > a + 1e-3)[0]
    if not len(live):
        return out
    o, d, a, b, jit = o[live], d[live], a[live], b[live], jitter[live]
    e, s, T = np.zeros(len(live)), np.zeros(len(live)), np.ones(len(live))
    n = int(math.ceil(float((b - a).max()) / step))
    for i in range(n):
        t = a + (i + jit) * step
        on = np.nonzero((t < b) & (T > 0.01))[0]
        if not len(on):
            continue
        c = tank.cells(o[on] + d[on] * t[on, None]).T
        soot = map_coordinates(V["soot"], c, order=1, mode="constant", prefilter=False)
        glow = map_coordinates(V["glow"], c, order=1, mode="constant", prefilter=False)
        lit = map_coordinates(V["lit"], c, order=1, mode="nearest", prefilter=False)
        thru = np.exp(-soot * step)
        e[on] += T[on] * glow * step
        s[on] += T[on] * (1 - thru) * lit
        T[on] *= thru
    out[live] = np.stack([e, s, T], -1)
    return out


# ── the film ─────────────────────────────────────────────────────────────────────────────────
def thin_out(shape) -> np.ndarray:
    """1 in the tank, fading to nothing at its walls and its lid: the smoke thins away, it isn't cut off by glass."""
    u = [(np.arange(n) + 0.5) / n for n in shape]
    x, y = (smoothstep(0.0, 0.16, np.minimum(v, 1 - v)) for v in u[:2])
    z = 1 - smoothstep(0.62, 0.99, u[2])
    return (x[:, None, None] * y[None, :, None] * z[None, None, :]).astype(np.float32)


def volume(sim: Path, k: int, frames: int, seam: int) -> dict:
    """Frame k of the loop. The last `seam` frames fade into those from before the first, so it joins up."""
    def load(j):
        z = np.load(sim / f"f_{j:03d}.npz")
        return tuple(z[q].astype(np.float32) * (float(z[q + "_top"]) / 255) for q in ("flame", "smoke"))
    fl, sm = load(k + seam)
    glow, soot = sheets(fl), sm
    left = frames - k                         # (in the seam: the same moment of the lap before it)
    if left <= seam:
        fl0, sm0 = load(seam - left)
        w = left / (seam + 1)
        glow, soot = glow * w + sheets(fl0) * (1 - w), sm * w + sm0 * (1 - w)
    return {"glow": glow, "soot": soot * thin_out(soot.shape)}


def frame(job) -> np.ndarray:
    sim, box, prop, shot, rect, size, k, frames, seam, water, look = job
    tank = Tank(box, prop["pos"], prop.get("yaw", 0.0), look["foot"])
    cell = float(tank.size[0] / tank.shape[0])
    V = volume(Path(sim), k, frames, seam)
    V["soot"] = V["soot"] * look["soot"]
    V["glow"] = V["glow"] * look["flame"]
    V["lit"] = lamp(V["glow"], V["soot"], cell) * look["lit"]
    cam = camera(shot)
    p, r, u, f, th = cam
    W, H = size
    U = rect[0] + (np.arange(W) + 0.5) / W * (rect[2] - rect[0])
    Y = rect[1] + (np.arange(H) + 0.5) / H * (rect[3] - rect[1])
    uu, vv = np.meshgrid(U, Y)
    d = f + r * ((uu.ravel() * 2 - 1) * th * 16 / 9)[:, None] + u * ((1 - vv.ravel() * 2) * th)[:, None]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    o = np.broadcast_to(p, d.shape).copy()
    # A ray meets the water before it gets to the upright sheet through the boat's length: it sees the fire mirrored.
    a = math.radians(prop.get("yaw", 0.0))
    side = np.array([math.sin(a), 0.0, math.cos(a)])
    with np.errstate(divide="ignore", invalid="ignore"):
        to_sheet = ((np.array(prop["pos"]) - p) @ side) / (d @ side)
        to_water = np.where(d[:, 1] < 0, (water - p[1]) / d[:, 1], np.inf)
    wet = (to_water > 0) & ((to_water < to_sheet) | (to_sheet <= 0))
    share = np.ones(len(d))
    if wet.any():
        hit = p + d[wet] * to_water[wet, None]
        lean = ripples(hit[:, [0, 2]], k / frames)
        n = np.stack([-lean[:, 0], np.ones(len(hit)), -lean[:, 1]], -1)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        cos = np.clip(-(d[wet] * n).sum(1), 0.02, 1.0)
        m = d[wet] + 2 * cos[:, None] * n
        m[:, 1] = np.abs(m[:, 1])
        share[wet] = F0 + (1 - F0) * (1 - cos) ** 5
        d[wet], o[wet] = m / np.linalg.norm(m, axis=1, keepdims=True), hit
    rng = np.random.default_rng(3)            # (the same grain every frame: it doesn't crawl)
    got = march(tank, V, tank.inside(o), d @ tank.turn.T, look["step"] * cell, rng.random(len(d)))
    e, s, T = got[:, 0] * share, got[:, 1] * share, got[:, 2]
    hide = np.where(wet, (1 - T) * share * 0.6, 1 - T)
    return np.stack([1 - np.exp(-e), 1 - np.exp(-s), hide], -1).reshape(H, W, 3)


def fit(tank: Tank, cam, water: float, pitch: int, top: float) -> tuple[list[float], tuple[int, int]] | None:
    """The part of the view the fire and its mirror image can reach, and how many pixels to give it."""
    c = tank.corners(top)
    c[:, 1] = np.maximum(c[:, 1], water)
    q = np.concatenate([c, c * [1, -1, 1] + [0, 2 * water, 0]])
    uv = project(q, cam)
    if (uv[:, 2] < 0.5).any():
        uv = uv[uv[:, 2] >= 0.5]
    if not len(uv):
        return None
    lo, hi = np.clip(uv[:, :2].min(0), 0, 1), np.clip(uv[:, :2].max(0), 0, 1)
    if (hi - lo < 0.01).any():
        return None
    size = tuple(int(math.ceil((hi[i] - lo[i]) * (2048, 1152)[i] / pitch / 8)) * 8 for i in (0, 1))
    return [*lo, *hi], size


def trim(films: list[np.ndarray], rect: list[float], least: float = 0.012) -> list[float] | None:
    """The part of `rect` where anything ever shows in these frames, with a little round it."""
    seen = np.max([m.max(-1) for m in films], 0) > least
    if not seen.any():
        return None
    h, w = seen.shape
    r, c = np.nonzero(seen.any(1))[0], np.nonzero(seen.any(0))[0]
    x0, x1, y0, y1 = max(c[0] - 1, 0) / w, min(c[-1] + 2, w) / w, max(r[0] - 1, 0) / h, min(r[-1] + 2, h) / h
    W, H = rect[2] - rect[0], rect[3] - rect[1]
    return [rect[0] + x0 * W, rect[1] + y0 * H, rect[0] + x1 * W, rect[1] + y1 * H]


def cut(rect: list[float], pitch: float, most: int) -> tuple[int, int]:
    """How many pixels a frame gets: one to `pitch` of the painting's, coarser if that comes to more than `most`."""
    w, h = (rect[2] - rect[0]) * 2048, (rect[3] - rect[1]) * 1152
    pitch = max(pitch, math.sqrt(w * h / most))
    return tuple(max(8, int(math.ceil(v / pitch / 8 - 1e-9)) * 8) for v in (w, h))


# ── the colour, as the shader mixes it ───────────────────────────────────────────────────────
def colour(film: np.ndarray, under: np.ndarray) -> np.ndarray:
    """VUUR_FS in numpy: `film` (.., 3: flame, firelight, hidden) over the painting `under` (0..1)."""
    e, s, a = film[..., 0:1], film[..., 1:2], film[..., 2:3]
    mix = lambda p, q, k: p + (q - p) * k  # noqa: E731
    c = mix(np.array([0.0, 0.0, 0.0]), np.array([0.36, 0.055, 0.008]), smoothstep(0.0, 0.17, e))
    c = mix(c, np.array([0.86, 0.29, 0.035]), smoothstep(0.12, 0.40, e))
    c = mix(c, np.array([1.0, 0.62, 0.19]), smoothstep(0.36, 0.66, e))
    c = mix(c, np.array([1.0, 0.91, 0.66]), smoothstep(0.62, 0.92, e))
    smoke = np.array([0.052, 0.047, 0.050]) * a + np.array([0.78, 0.30, 0.085]) * s ** 1.25
    clear = (1 - a) * (1 - 0.85 * smoothstep(0.05, 0.6, e))
    return np.clip(c + smoke * (1 - 0.8 * smoothstep(0.1, 0.6, e)) + under * clear, 0, 1)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", required=True)
    ap.add_argument("--room", required=True)
    ap.add_argument("--prop", required=True, help="the name of what burns")
    ap.add_argument("--shots", default="")
    ap.add_argument("--frames", type=int, default=64)
    ap.add_argument("--seam", type=int, default=14)
    ap.add_argument("--pitch", type=float, default=1.6, help="the plate's pixels to one of the film's")
    ap.add_argument("--most", type=int, default=150000, help="pixels a frame, at the most: 64 of them make the sheet the card holds")
    ap.add_argument("--top", type=float, default=1e9, help="m: leave out what is higher in the tank")
    ap.add_argument("--foot", type=float, default=0.62)
    ap.add_argument("--flame", type=float, default=1.0)
    ap.add_argument("--soot", type=float, default=0.8)
    ap.add_argument("--lit", type=float, default=2.0)
    ap.add_argument("--step", type=float, default=0.8)
    ap.add_argument("--still", type=int, default=-1)
    ap.add_argument("--out", default="")
    ap.add_argument("--plates", default="", help="(with --still) lay it over these renders (<shot>_color.png, _depth16.png) instead of the game's")
    ap.add_argument("--jobs", type=int, default=4)
    A = ap.parse_args(argv)
    spec = json.loads((REPO / "game" / "data" / "rooms" / f"{A.room}.json").read_text())
    prop = next(p for p in spec["props"] if p.get("name") == A.prop)
    water = spec["outdoor"]["canals"][0]["water"]
    box = json.loads((Path(A.sim) / "box.json").read_text())
    look = {"foot": A.foot, "flame": A.flame, "soot": A.soot, "lit": A.lit, "step": A.step}
    tank = Tank(box, prop["pos"], prop.get("yaw", 0.0), A.foot)
    dst = Path(A.out) if A.out else REPO / "game" / "assets" / "rooms" / A.room
    dst.mkdir(parents=True, exist_ok=True)
    for shot in spec["shots"]:
        if A.shots and shot["id"] not in A.shots.split(","):
            continue
        got = fit(tank, camera(shot), water, A.pitch, A.top)
        if got is None:
            continue
        rect, size = got
        ks = [A.still] if A.still >= 0 else range(A.frames)
        jobs = [(A.sim, box, prop, shot, rect, size, k, A.frames, A.seam, water, look) for k in ks]
        if A.still >= 0:
            film = frame(jobs[0])
            own = REPO / "game" / "assets" / "rooms" / A.room
            plate = Image.open(Path(A.plates) / f"{shot['id']}_color.png" if A.plates else own / f"{shot['id']}_color.jpg").convert("RGB")
            x0, y0, x1, y1 = (int(round(v * q)) for v, q in zip(rect, plate.size * 2))
            under = np.asarray(plate.crop((x0, y0, x1, y1)), float) / 255
            # what stands nearer than the sheet hides it, as it will in the game
            if A.plates:
                z = np.asarray(Image.open(Path(A.plates) / f"{shot['id']}_depth16.png").resize(plate.size, Image.NEAREST), np.float64)[y0:y1, x0:x1] / 65535
            else:
                z = np.asarray(Image.open(own / f"{shot['id']}_depth.png").convert("RGB").resize(plate.size, Image.NEAREST), np.float64)[y0:y1, x0:x1]
                z = (z[..., 0] * 256 + z[..., 1]) / 65535
            z = z * spec["render"]["reach"]
            p, r, u, f, th = camera(shot)
            U, Y = np.meshgrid((np.arange(x0, x1) + 0.5) / plate.size[0], (np.arange(y0, y1) + 0.5) / plate.size[1])
            d = f + r * ((U * 2 - 1) * th * 16 / 9)[..., None] + u * ((1 - Y * 2) * th)[..., None]
            a = math.radians(prop.get("yaw", 0.0))
            with np.errstate(divide="ignore", invalid="ignore"):
                sheet = ((np.array(prop["pos"]) - p) @ [math.sin(a), 0, math.cos(a)]) / (d @ [math.sin(a), 0, math.cos(a)])
                pool = np.where(d[..., 1] < 0, (water + 0.04 - p[1]) / d[..., 1], np.inf)
            seen = np.where(sheet > 0, np.minimum(sheet, pool), pool) <= z * 1.002
            big = np.stack([np.asarray(Image.fromarray(film[..., i].astype(np.float32)).resize((x1 - x0, y1 - y0), Image.BICUBIC)) for i in range(3)], -1)
            plate.paste(Image.fromarray((np.where(seen[..., None], colour(np.clip(big, 0, 1), under), under) * 255 + 0.5).astype(np.uint8)), (x0, y0))
            plate.save(dst / f"{shot['id']}_still.png")
            print("[vuur]", shot["id"], "still", size, [round(v, 3) for v in rect])
            continue
        with ProcessPoolExecutor(A.jobs) as pool:
            rough = (max(8, size[0] // 5), max(8, size[1] // 5))                      # a quick look at some of it first: what does it fill?
            rect = trim(list(pool.map(frame, [(*j[:5], rough, *j[6:]) for j in jobs[::7]])), rect)
            if rect is None:
                continue
            size = cut(rect, A.pitch, A.most)
            films = list(pool.map(frame, [(*j[:4], rect, size, *j[6:]) for j in jobs]))
        cols = max(1, min(A.frames, int(math.ceil(math.sqrt(A.frames * size[1] / size[0])))))
        rows = -(-A.frames // cols)
        sheet = np.zeros((rows * size[1], cols * size[0], 3), np.uint8)
        for k, m in enumerate(films):
            y, x = k // cols * size[1], k % cols * size[0]
            sheet[y:y + size[1], x:x + size[0]] = np.clip(np.sqrt(m) * 255 + 0.5, 0, 255)
        Image.fromarray(sheet).save(dst / f"{shot['id']}_vuur.jpg", quality=88, subsampling=0)
        (dst / f"{shot['id']}_vuur.json").write_text(json.dumps({"rect": [round(float(v), 5) for v in rect], "cols": cols, "rows": rows, "frames": A.frames, "fps": box["fps"],
                                                                 "bright": [round(float(m[..., 0].mean()), 5) for m in films]}))
        print("[vuur]", shot["id"], size, "x", A.frames, sheet.shape, (dst / f"{shot['id']}_vuur.jpg").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
