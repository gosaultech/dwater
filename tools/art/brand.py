# damned_waters/tools/art/brand.py
"""Purpose: burns something the size of a boat: a small fluid simulation of its flames and smoke, in metres and seconds, saved
as volumes a frame apart for tools/art/vuur.py to film.

  python3 tools/art/brand.py --out DIR [--cell 0.2] [--frames 78] [--warm 60] [--flame 0.8] [--soot 1.0] [--wind 0.7,0.25]

How: the air's movement is carried along by itself, hot gas is lifted, and after every step whatever would squash the air is
taken out again (in one go, with Fourier transforms: a sine for every wave the tank can hold). Fuel comes off the deck, burns
for about `--flame` seconds, heats the gas and leaves soot. Out: DIR/f_000.npz ... (`flame`: 1 fresh .. 0 burnt; `smoke`: soot),
DIR/box.json.

ELI5: a weather forecast for a very small, very hot piece of sky.
"""
from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import fft
from scipy.ndimage import gaussian_filter, map_coordinates

CORES = 4


class Air:
    """A box of air, `n` cells of `h` metres, its sides open into themselves, a floor and a far-off lid."""

    def __init__(self, n: tuple[int, int, int], h: float):
        self.n, self.h = n, h
        self.v = np.zeros((3, *n), np.float32)
        kx, ky = (2 * np.pi * fft.fftfreq(m, h) for m in n[:2])
        for k, m in ((kx, n[0]), (ky, n[1])):                 # (the finest wave a row can hold only says yes, no, yes, no: it has no slope)
            if m % 2 == 0:
                k[m // 2] = 0
        self.kx, self.ky = kx.astype(np.float32)[:, None, None], ky.astype(np.float32)[None, :, None]
        self.kz = (np.pi * np.arange(n[2]) / (n[2] * h)).astype(np.float32)[None, None, :]
        self.k2 = self.kx ** 2 + self.ky ** 2 + self.kz ** 2
        self.k2[self.k2 == 0] = 1
        self.at = np.stack(np.meshgrid(*(np.arange(m, dtype=np.float32) for m in n), indexing="ij"))
        self.pool = ThreadPoolExecutor(CORES)

    # Along the floor the air slides (cosines, up it stops (sines): u and v are even across the floor, w odd.
    def _to(self, a, odd):
        a = (fft.dst if odd else fft.dct)(a, type=2, axis=2, workers=CORES, norm="ortho")
        return fft.fft2(a, axes=(0, 1), workers=CORES)

    def _back(self, a, odd):
        a = fft.ifft2(a, axes=(0, 1), workers=CORES).real
        return (fft.idst if odd else fft.idct)(a, type=2, axis=2, workers=CORES, norm="ortho").astype(np.float32)

    def settle(self, swell: np.ndarray | None = None):
        """Take out of the movement whatever piles air up, but for `swell` (1/s: burning gas does grow)."""
        u, v, w = (self._to(a, i == 2) for i, a in enumerate(self.v))
        w = np.concatenate([np.zeros_like(w[:, :, :1]), w[:, :, :-1]], 2)       # (a sine's first wave is the cosines' second)
        div = 1j * self.kx * u + 1j * self.ky * v + self.kz * w
        if swell is not None:
            div -= self._to(swell, False)
        p = div / self.k2                                                        # (minus the pressure)
        u += 1j * self.kx * p
        v += 1j * self.ky * p
        w -= self.kz * p
        self.v[0], self.v[1] = self._back(u, False), self._back(v, False)
        self.v[2] = self._back(np.concatenate([w[:, :, 1:], np.zeros_like(w[:, :, :1])], 2), True)

    def carry(self, fields: list[np.ndarray], dt: float, crisp: bool) -> list[np.ndarray]:
        """Move fields along with the air. `crisp`: there and back again, to see what the trip blurred, and put half of it back."""
        s = dt / self.h
        slabs = np.array_split(np.arange(self.n[0]), CORES * 2)

        def look(a, sign, base=None):
            def part(ix):
                i = slice(ix[0], ix[-1] + 1)
                return map_coordinates(a, self.at[:, i] - sign * s * self.v[:, i], order=1, mode="nearest", prefilter=False)
            return np.concatenate(list(self.pool.map(part, slabs)))
        out = []
        for a in fields:
            b = look(a, 1)
            if crisp:
                c = b + 0.5 * (a - look(b, -1))
                near = np.maximum(np.abs(c - b) - 0.35 * np.abs(b) - 0.02, 0)      # (never far from what was there: no ringing)
                b = np.where(near > 0, b, c)
            out.append(b)
        return out

    def curl(self) -> np.ndarray:
        g = [np.gradient(a, self.h) for a in self.v]
        return np.stack([g[2][1] - g[1][2], g[0][2] - g[2][0], g[1][0] - g[0][1]])


def eddies(n, h: float, rng, small: float = 0.5, large: float = 3.2) -> np.ndarray:
    """A still picture of turbulence (3, *n), about 1 m/s: swirls of every size between two, no air piled up anywhere, joined at its edges."""
    k = np.meshgrid(*(2 * np.pi * fft.fftfreq(m, h) for m in n), indexing="ij")
    size = np.sqrt(sum(q ** 2 for q in k)) + 1e-6
    shape = size ** -1.9 * np.exp(-(size * small / 6.3) ** 2) * (1 - np.exp(-(size * large / 6.3) ** 4))
    a = [fft.fftn(rng.standard_normal(n), workers=CORES) * shape for _ in range(3)]
    curl = [k[1] * a[2] - k[2] * a[1], k[2] * a[0] - k[0] * a[2], k[0] * a[1] - k[1] * a[0]]
    v = np.stack([fft.ifftn(1j * c, workers=CORES).real for c in curl])
    return (v / np.sqrt((v ** 2).sum(0).mean())).astype(np.float32)


def beat(t: float, seed: float) -> float:
    """A slow uneven swell round 1."""
    return 1 + 0.28 * np.sin(2.1 * t + seed * 5.1) + 0.2 * np.sin(3.7 * t + seed * 9.7) + 0.12 * np.sin(7.9 * t + seed * 3.3)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cell", type=float, default=0.2)
    ap.add_argument("--size", default="24,13,25")          # along the boat, across it, up (m)
    ap.add_argument("--frames", type=int, default=78)
    ap.add_argument("--warm", type=int, default=60)
    ap.add_argument("--steps", type=int, default=2)         # to a frame
    ap.add_argument("--long", type=float, default=10.8)     # what burns
    ap.add_argument("--wide", type=float, default=2.6)
    ap.add_argument("--aft", type=float, default=0.9)
    ap.add_argument("--flame", type=float, default=0.8)     # s: how long a puff of fuel burns
    ap.add_argument("--soot", type=float, default=1.0)
    ap.add_argument("--wind", default="0.7,0.25")
    ap.add_argument("--swirl", type=float, default=0.16)
    ap.add_argument("--lift", type=float, default=14.0)     # m/s2: how hard gas as hot as a flame is pushed up (less than still air says: it drags cold air along)
    ap.add_argument("--rough", type=float, default=10.0)    # m/s2: how torn up the hot gas is
    ap.add_argument("--seed", type=int, default=4)
    A = ap.parse_args(argv)
    out = Path(A.out)
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("f_*.npz"):
        f.unlink()
    size, h, fps = [float(q) for q in A.size.split(",")], A.cell, 24
    n = tuple(fft.next_fast_len(int(round(q / h))) for q in size)
    size = [m * h for m in n]
    air = Air(n, h)
    x, y, z = ((np.arange(m) + 0.5) * h - o for m, o in zip(n, (size[0] / 2, size[1] / 2, 0)))
    X, Y, Z = np.meshgrid(x, y, z, indexing="ij", sparse=True)
    wind = [float(q) for q in A.wind.split(",")]
    profile = (np.clip(Z / 9, 0.12, 1) ** 0.7).astype(np.float32)          # (less wind down between the quays)
    air.v[0], air.v[1] = wind[0] * profile, wind[1] * profile
    fuel, heat, soot = (np.zeros(n, np.float32) for _ in range(3))
    rng = np.random.default_rng(A.seed)
    lumps = [(A.long * ((i + 0.5) / 9 - 0.5) - A.aft + rng.uniform(-0.3, 0.3), rng.uniform(-0.35, 0.35), rng.uniform(0.75, 1.1), float(i)) for i in range(9)]
    rim = np.clip(np.minimum(x - x[0], x[-1] - x) / 2.5, 0, 1)[:, None, None] * np.clip(np.minimum(y - y[0], y[-1] - y) / 1.8, 0, 1)[None, :, None] * np.clip((z[-1] - z) / 5, 0, 1)[None, None, :]
    rim = rim.astype(np.float32)
    storm = [eddies(n, h, rng) for _ in range(2)]
    dt, t0 = 1 / fps / A.steps, time.time()
    for k in range((A.warm + A.frames) * A.steps):
        t = k * dt
        # what comes off the deck: lumps of it, each with its own breath, their edges eaten by a drifting grain
        bed = np.zeros(n[:2], np.float32)
        for bx, by, amp, s in lumps:
            q = ((x[:, None] - bx) / (A.long / 9 * 0.72)) ** 2 + ((y[None, :] - by) / (A.wide / 2)) ** 2
            bed += amp * max(0.0, beat(t, s)) * np.exp(-q ** 2)
        grain = np.sin(2.9 * x[:, None] + 4 * t) * np.sin(3.7 * y[None, :] - 3 * t) + np.sin(5.3 * x[:, None] - 6 * t + 1) * np.sin(4.9 * y[None, :] + 5 * t)
        bed = np.clip(bed * (1 + 0.3 * grain) - 0.12, 0, 1.15)
        base = (bed[:, :, None] * np.exp(-(Z / 0.45) ** 2)).astype(np.float32)
        fuel = np.maximum(fuel, base)
        # it burns: quicker in thin wisps than in the thick of it; the burning heats the gas, and its soot comes as it goes out
        rate = (1 / A.flame) * (0.75 + 0.9 * np.exp(-3 * fuel)) * (fuel > 1e-3)
        burnt = np.minimum(fuel, rate * dt)
        fuel = fuel - burnt
        hot = np.clip(burnt / dt * A.flame * 1.1, 0, 1)
        heat += (np.maximum(hot, heat) - heat) * min(1.0, dt * 14)
        heat *= np.exp(-dt * (0.35 + 1.5 * heat))
        soot += burnt * A.soot * np.clip(1.1 - 1.6 * fuel, 0, 1)
        soot *= np.exp(-dt * 0.10)
        # forces: heat lifts; the finest eddies, which this grid blurs away, are wound up again where it's hot; the wind blows at the rim
        air.v[2] += dt * A.lift * heat
        rough = (dt * A.rough * np.minimum(1, 1.6 * heat + 0.35 * soot) * np.clip((Z - 0.3) / 2.2, 0.08, 1)).astype(np.float32)
        for q, (field, climb) in enumerate(zip(storm, (2.2, 4.6))):          # (two pictures of it, climbing at different speeds: never the same twice)
            air.v += rough * np.roll(field, int(climb * t / h), 3) * (0.75 + 0.25 * np.sin(1.7 * t + 3 * q))
        w = air.curl()
        size_w = np.sqrt((w ** 2).sum(0)) + 1e-5
        g = np.stack(np.gradient(size_w, h))
        g /= np.sqrt((g ** 2).sum(0)) + 1e-5
        air.v += dt * A.swirl * h * 9 * np.minimum(1, heat * 2 + soot)[None] * np.cross(g, w, axis=0)
        ease = (1 - rim) * min(1.0, dt * 6)
        for i, q in enumerate((wind[0] * profile, wind[1] * profile, 0.0)):
            air.v[i] += (q - air.v[i]) * ease
        for a in (heat, soot):
            a *= 1 - ease
        air.settle(gaussian_filter(burnt / dt * 0.55, 1.0).astype(np.float32))
        moved = air.carry([fuel, heat, soot], dt, True)
        air.v = np.stack(air.carry(list(air.v), dt, True))
        fuel, heat, soot = (np.maximum(a, 0) for a in moved)
        if k % A.steps == A.steps - 1 and k // A.steps >= A.warm:
            f = k // A.steps - A.warm
            z_ = {}
            for name, a in (("flame", fuel), ("smoke", soot)):
                top = float(max(a.max(), 1e-6))
                z_[name], z_[name + "_top"] = (a / top * 255 + 0.5).astype(np.uint8), top
            np.savez_compressed(out / f"f_{f:03d}.npz", **z_)
        if k == A.steps or k % (20 * A.steps) == 0:
            up = np.nonzero((fuel > 0.12).any((0, 1)))[0]
            print(f"[brand] {t:5.2f} s  flames {z[up[-1]] if len(up) else 0:4.1f} m  smoke {z[np.nonzero((soot > 0.05).any((0, 1)))[0].max(initial=0)]:4.1f} m  fastest {np.abs(air.v).max():4.1f} m/s  ({(time.time() - t0) / (k + 1):.2f} s a step)", flush=True)
    (out / "box.json").write_text(json.dumps({"low": [-size[0] / 2, -size[1] / 2, 0.0], "size": size, "shape": n, "fps": fps}))


if __name__ == "__main__":
    main()
