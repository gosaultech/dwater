# damned_waters/tools/art/vuur.py
"""Purpose: films a simulated fire (tools/art/brand.py) from a street's own cameras, for the game to play over the
painting: flames, the smoke they light from below, and both again in the canal's moving water.

  python3 tools/art/vuur.py --sim DIR --room rokin_zuid --prop CERES [--shots g,j] [--frames 64] [--still 10]

For each view it writes two sheets of frames into game/assets/rooms/<room>/: <shot>_vlam.jpg, the flames, sharp; and <shot>_rook.jpg, the
smoke, coarse (it is soft): its firelight in the upper half, how much it hides in the lower. <shot>_vuur.json says where in the view they
belong. A pixel is a number, not a colour: the shader mixes that (engine/src/shaders.cpp VUUR_FS). `--still n` writes frame n in colour
over the plate.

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
from scipy.ndimage import gaussian_filter1d, map_coordinates, zoom
from scipy.spatial import cKDTree

REPO = Path(__file__).resolve().parents[2]
LOOKS = 4                       # a pixel of the water, looked at this often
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
    far = np.exp(-0.12 * thick * np.sqrt(r2)) / (4 * math.pi * r2) * h ** 3
    size = [2 * s for s in e.shape]
    ax = (0, 1, 2)
    out = np.fft.irfftn(np.fft.rfftn(e, size, ax) * np.fft.rfftn(far, size, ax), size, ax)[tuple(slice(0, s) for s in e.shape)]
    return np.maximum(zoom(out, n, order=1, grid_mode=True, mode="nearest")[tuple(slice(0, s) for s in light.shape)], 0).astype(np.float32)


def underlit(soot: np.ndarray, cell: float, deep: float = 1.4, dark: float = 2.2) -> np.ndarray:
    """How much of the light from below still gets to each spot through the billow under it: its belly glows, its top is black.
    (Only the last `deep` metres count: it gives the smoke its shape; how far the light carries is `lamp`'s.)"""
    n = max(1, int(round(deep / cell)))
    c = np.cumsum(soot, 2) - 0.5 * soot
    c[:, :, n:] -= c[:, :, :-n].copy()
    return np.exp(-dark * cell * c)


def clears(o: np.ndarray, d: np.ndarray, hull: np.ndarray) -> np.ndarray:
    """How far rays (in the tank's frame) go before they run into the hull; inf if they never do."""
    a, b = span(o, d, hull[0], hull[1])
    return np.where(b > a, a, np.inf)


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


def march(tank: Tank, V: dict, o: np.ndarray, d: np.ndarray, step: float, jitter: np.ndarray, until=np.inf) -> np.ndarray:
    """What rays (in the tank's frame) gather: flame, firelit smoke, and how much gets through."""
    a, b = span(o, d, tank.low, tank.low + tank.size)
    b = np.minimum(b, until)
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
    x, y = (smoothstep(0.03, 0.30, np.minimum(v, 1 - v)) for v in u[:2])
    z = 1 - smoothstep(0.55, 0.97, u[2])
    return (x[:, None, None] * y[None, :, None] * z[None, None, :]).astype(np.float32)


def puffs(shape, cell: float, seed: int = 4) -> np.ndarray:
    """A solid full of round puffs in puffs (0 in the creases .. 1 in the hearts of them), that joins up with itself from top to
    bottom: each spot by how near it is to the nearest of some scattered points, at four sizes."""
    out, total = np.zeros(shape, np.float32), 0.0
    rng = np.random.default_rng(seed)
    size = np.array(shape) * cell
    grid = np.stack(np.meshgrid(*((np.arange(n) + 0.5) * cell for n in shape), indexing="ij"), -1).reshape(-1, 3)
    for wide, share in ((3.4, 0.5), (1.7, 0.27), (0.85, 0.15), (0.45, 0.08)):
        at = rng.random((int(np.prod(size + [2 * wide, 2 * wide, 0]) / wide ** 3), 3)) * (size + [2 * wide, 2 * wide, 0]) - [wide, wide, 0]
        at = np.concatenate([at, at + [0, 0, size[2]], at - [0, 0, size[2]]])
        near = cKDTree(at).query(grid, workers=-1)[0].reshape(shape) / wide
        out += share * np.clip(1 - near ** 2 / 0.75, 0, 1)
        total += share
    return out / total


def billow(soot: np.ndarray, cell: float, turn: float, hard: tuple[np.ndarray, np.ndarray], eat: float) -> np.ndarray:
    """The smoke with its edge back. The tank's cells smear a plume into fog; this eats into it from outside, puff by puff, the
    puffs climbing with it (`turn`, 0..1, takes both sets once round), more the higher it is and the thinner it was."""
    nz = soot.shape[2]
    top = gaussian_filter1d(np.percentile(soot, 98, axis=(0, 1)), 6) + 1e-3
    fade = thin_out(soot.shape)
    thick = np.clip(soot / top, 0, 1) * fade            # (toward the glass it is thinner, so the puffs eat it away: a ragged end, not a wall)
    z = np.arange(nz)
    n = sum(q[:, :, ((z - turn * q.shape[2]).astype(int)) % q.shape[2]] * w for q, w in zip(hard, (0.62, 0.38)))
    bite = eat * (0.45 + 0.55 * smoothstep(1.0, 7.0, z * cell)) * (1 - n)
    left = np.clip((thick - bite) / (1 - bite * 0.8), 0, 1)
    clean = 0.22 + 0.78 * smoothstep(1.5, 6.5, z * cell)            # (among the flames the soot itself still burns: little of it is left to see)
    return (smoothstep(0.0, 0.42, left) * (0.35 + 0.65 * left) * top * 1.5 * clean * np.minimum(1, 3 * fade)).astype(np.float32)


def overboard(tank: Tank, hull) -> np.ndarray:
    """The cells beside the hull and lower than its rail: what the simulation spilt there has nothing under it to burn on."""
    x, y, z = (tank.low[i] + (np.arange(int(tank.shape[i])) + 0.5) * tank.size[i] / tank.shape[i] for i in range(3))
    inside = ((x > hull[0]) & (x < hull[3]))[:, None] & ((y > hull[1]) & (y < hull[4]))[None]
    return ~inside[..., None] & (z < hull[5])[None, None]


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
    return {"glow": glow, "soot": soot}


def frame(job) -> list[np.ndarray]:
    """Frame k through each of `windows` (a part of the view, and how many pixels it gets): flame, firelight, hidden."""
    sim, box, prop, shot, windows, k, frames, seam, water, look = job
    tank = Tank(box, prop["pos"], prop.get("yaw", 0.0), look["foot"])
    cell = float(tank.size[0] / tank.shape[0])
    V = volume(Path(sim), k, frames, seam)
    out = overboard(tank, look["hull"])
    V["glow"][out], V["soot"][out] = 0.0, 0.0
    if look["eat"] > 0:
        V["soot"] = billow(V["soot"], cell, k / frames, tuple(np.load(Path(look["puffs"]) / f"puffs{i}.npy") for i in (0, 1)), look["eat"])
    else:
        V["soot"] = V["soot"] * thin_out(V["soot"].shape)
    V["soot"] = V["soot"] * look["soot"]
    V["glow"] = V["glow"] * look["flame"]
    V["lit"] = lamp(V["glow"], V["soot"], cell) * underlit(V["soot"], cell) * look["lit"]
    return [film(tank, V, cell, prop, shot, rect, size, k / frames, water, look) for rect, size in windows]


def film(tank: Tank, V: dict, cell: float, prop: dict, shot: dict, rect, size, turn: float, water: float, look: dict) -> np.ndarray:
    p, r, u, f, th = camera(shot)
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
    rng = np.random.default_rng(3)            # (the same grain every frame: it doesn't crawl)
    out = np.zeros((len(d), 3))
    dry = ~wet
    got = march(tank, V, tank.inside(o[dry]), d[dry] @ tank.turn.T, look["step"] * cell, rng.random(int(dry.sum())))
    out[dry] = np.stack([1 - np.exp(-got[:, 0]), 1 - np.exp(-got[:, 1]), 1 - got[:, 2]], -1)
    if wet.any():
        # A pixel of far water holds many small waves: a few looks at it, each at another spot and a finer lean of its own.
        wide = (rect[2] - rect[0]) / W * 2 * th * 16 / 9
        hull = np.array(look["hull"], float).reshape(2, 3)
        for _ in range(LOOKS):
            q = d[wet] + (r * (rng.random((int(wet.sum()), 1)) - 0.5) + u * (rng.random((int(wet.sum()), 1)) - 0.5)) * wide
            q[:, 1] = np.minimum(q[:, 1], -1e-3)
            hit = p + q * ((water - p[1]) / q[:, 1])[:, None]
            lean = ripples(hit[:, [0, 2]], turn) + rng.normal(0, 0.018, (len(hit), 2))
            n = np.stack([-lean[:, 0], np.ones(len(hit)), -lean[:, 1]], -1)
            n /= np.linalg.norm(n, axis=1, keepdims=True)
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            cos = np.clip(-(q * n).sum(1), 0.02, 1.0)
            m = q + 2 * cos[:, None] * n
            m[:, 1] = np.abs(m[:, 1])
            m /= np.linalg.norm(m, axis=1, keepdims=True)
            share = F0 + (1 - F0) * (1 - cos) ** 5
            oo, dd = tank.inside(hit), m @ tank.turn.T
            got = march(tank, V, oo, dd, look["step"] * cell * 1.5, rng.random(len(hit)), clears(oo, dd, hull))
            dim = share ** 0.8                # (dimmer than the fire itself, and so redder)
            out[wet] += np.stack([(1 - np.exp(-got[:, 0])) * dim, (1 - np.exp(-got[:, 1])) * dim, (1 - got[:, 2]) * share * 0.6], -1) / LOOKS
    return out.reshape(H, W, 3)


def fit(tank: Tank, cam, water: float, top: float) -> list[float] | None:
    """The part of the view the fire and its mirror image can reach."""
    c = tank.corners(top)
    c[:, 1] = np.maximum(c[:, 1], water)
    uv = project(np.concatenate([c, c * [1, -1, 1] + [0, 2 * water, 0]]), cam)
    uv = uv[uv[:, 2] >= 0.5]
    if not len(uv):
        return None
    lo, hi = np.clip(uv[:, :2].min(0), 0, 1), np.clip(uv[:, :2].max(0), 0, 1)
    return None if (hi - lo < 0.01).any() else [*lo, *hi]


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


def sheet(frames: list[np.ndarray]) -> tuple[np.ndarray, int, int]:
    """Frames side by side on one picture as square as it gets, each as its square root (a byte's steps go to the dark end)."""
    h, w = frames[0].shape
    cols = max(1, min(len(frames), int(math.ceil(math.sqrt(len(frames) * h / w)))))
    rows = -(-len(frames) // cols)
    out = np.zeros((rows * h, cols * w), np.uint8)
    for k, m in enumerate(frames):
        y, x = k // cols * h, k % cols * w
        out[y:y + h, x:x + w] = np.clip(np.sqrt(m) * 255 + 0.5, 0, 255)
    return out, cols, rows


def still(shot: dict, got: list[np.ndarray], windows: list, spec: dict, prop: dict, water: float, A, dst: Path) -> None:
    """One moment in colour over the painting, with what stands nearer than the fire in front of it, as the game shows it."""
    own = REPO / "game" / "assets" / "rooms" / A.room
    plate = Image.open(Path(A.plates) / f"{shot['id']}_color.png" if A.plates else own / f"{shot['id']}_color.jpg").convert("RGB")
    W, H = plate.size
    film_ = np.zeros((H, W, 3))
    for (rect, _), m, keep in zip(windows, got, ((0,), (1, 2))):
        x0, y0, x1, y1 = (int(round(v * q)) for v, q in zip(rect, (W, H, W, H)))
        for i in keep:
            film_[y0:y1, x0:x1, i] = np.clip(np.asarray(Image.fromarray(m[..., i].astype(np.float32)).resize((x1 - x0, y1 - y0), Image.BILINEAR)), 0, 1)
    if A.plates:
        z = np.asarray(Image.open(Path(A.plates) / f"{shot['id']}_depth16.png").resize(plate.size, Image.NEAREST), np.float64) / 65535
    else:
        z = np.asarray(Image.open(own / f"{shot['id']}_depth.png").convert("RGB").resize(plate.size, Image.NEAREST), np.float64)
        z = (z[..., 0] * 256 + z[..., 1]) / 65535
    p, r, u, f, th = camera(shot)
    U, Y = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
    d = f + r * ((U * 2 - 1) * th * 16 / 9)[..., None] + u * ((1 - Y * 2) * th)[..., None]
    a = math.radians(prop.get("yaw", 0.0))
    side = [math.sin(a), 0, math.cos(a)]
    with np.errstate(divide="ignore", invalid="ignore"):
        upright = ((np.array(prop["pos"]) - p) @ side) / (d @ side)
        pool = np.where(d[..., 1] < 0, (water + 0.04 - p[1]) / d[..., 1], np.inf)
    seen = np.where(upright > 0, np.minimum(upright, pool), pool) <= z * spec["render"]["reach"] * 1.002
    under = np.asarray(plate, float) / 255
    Image.fromarray((np.where(seen[..., None], colour(film_, under), under) * 255 + 0.5).astype(np.uint8)).save(dst / f"{shot['id']}_still.png")
    print("[vuur]", shot["id"], "still", [w[1] for w in windows])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", required=True)
    ap.add_argument("--room", required=True)
    ap.add_argument("--prop", required=True, help="the name of what burns")
    ap.add_argument("--shots", default="")
    ap.add_argument("--frames", type=int, default=64)
    ap.add_argument("--seam", type=int, default=14)
    ap.add_argument("--pitch", type=float, nargs=2, default=(1.2, 4.0), help="the plate's pixels to one of the film's: the flames', the smoke's")
    ap.add_argument("--most", type=int, nargs=2, default=(170000, 60000), help="pixels a frame, at the most: of the flames, of the smoke")
    ap.add_argument("--top", type=float, default=1e9, help="m: leave out what is higher in the tank")
    ap.add_argument("--foot", type=float, default=0.62)
    ap.add_argument("--flame", type=float, default=1.4)
    ap.add_argument("--soot", type=float, default=1.3)
    ap.add_argument("--lit", type=float, default=18.0)
    ap.add_argument("--eat", type=float, default=0.8, help="how far the puffs eat into the smoke (0: as it was simulated)")
    ap.add_argument("--hull", default="-7.9,-1.9,-2,7.6,1.9,0.62", help="what of it stands before the flames in the water: a box in the tank's own metres")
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
    look = {"foot": A.foot, "flame": A.flame, "soot": A.soot, "lit": A.lit, "step": A.step, "eat": A.eat, "puffs": A.sim, "hull": [float(v) for v in A.hull.split(",")]}
    tank = Tank(box, prop["pos"], prop.get("yaw", 0.0), A.foot)
    if A.eat > 0:                             # (two sets, climbing at two speeds, each once round itself in a loop: 4.5 and 2.6 m/s)
        cell, loop = float(tank.size[0] / tank.shape[0]), A.frames / box["fps"]
        for i, fast in enumerate((4.5, 2.6)):
            name = Path(A.sim) / f"puffs{i}.npy"
            shape = (int(tank.shape[0]), int(tank.shape[1]), int(round(fast * loop / cell)))
            if not name.exists() or np.load(name, mmap_mode="r").shape != shape:
                np.save(name, puffs(shape, cell, 4 + i))
    dst = Path(A.out) if A.out else REPO / "game" / "assets" / "rooms" / A.room
    dst.mkdir(parents=True, exist_ok=True)
    for shot in spec["shots"]:
        if A.shots and shot["id"] not in A.shots.split(","):
            continue
        rect = fit(tank, camera(shot), water, A.top)
        if rect is None:
            continue
        job = lambda k, windows: (A.sim, box, prop, shot, windows, k, A.frames, A.seam, water, look)  # noqa: E731
        with ProcessPoolExecutor(A.jobs) as pool:
            # A quick look at some of it first: what do the flames fill, and what the smoke?
            rough = [m[0] for m in pool.map(frame, [job(k, [(rect, cut(rect, 8.0, 40000))]) for k in ([A.still] if A.still >= 0 else range(0, A.frames, 5))])]
            parts = trim([m[..., :1] for m in rough], rect), trim([m[..., 1:] for m in rough], rect)
            if parts[0] is None or parts[1] is None:
                continue
            windows = [(part, cut(part, A.pitch[i], A.most[i])) for i, part in enumerate(parts)]
            if A.still >= 0:
                still(shot, frame(job(A.still, windows)), windows, spec, prop, water, A, dst)
                continue
            films = list(pool.map(frame, [job(k, windows) for k in range(A.frames)]))
        fire, fc, fr = sheet([m[0][..., 0] for m in films])
        lit, sc, sr = sheet([m[1][..., 1] for m in films])
        hidden, _, _ = sheet([m[1][..., 2] for m in films])
        Image.fromarray(fire).save(dst / f"{shot['id']}_vlam.jpg", quality=88)
        Image.fromarray(np.concatenate([lit, hidden])).save(dst / f"{shot['id']}_rook.jpg", quality=90)
        place = lambda part, cols, rows: {"rect": [round(float(v), 5) for v in part], "cols": cols, "rows": rows}  # noqa: E731
        (dst / f"{shot['id']}_vuur.json").write_text(json.dumps({"frames": A.frames, "fps": box["fps"], "flame": place(parts[0], fc, fr), "smoke": place(parts[1], sc, sr),
                                                                 "bright": [round(float(m[0][..., 0].mean()), 5) for m in films]}))
        kb = [(dst / f"{shot['id']}_{n}.jpg").stat().st_size // 1024 for n in ("vlam", "rook")]
        print("[vuur]", shot["id"], windows[0][1], fire.shape, windows[1][1], lit.shape, kb, "KB", flush=True)


if __name__ == "__main__":
    main()
