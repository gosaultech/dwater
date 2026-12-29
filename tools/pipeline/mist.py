# damned_waters/tools/pipeline/mist.py
"""Purpose: one view's mist, small: the light that hangs in the air between the lens and the set (a headlamp's beam in the damp),
and how far off the set is there. The painter writes it (render_rooms.render_mist), the engine lays it over the people by how far
off they stand (engine/src/shaders.cpp), so nobody walks through a bright beam as a black cut-out.

An RGBA picture, 256 x 144: the light as its square root (before exposure, 1 at the most), and the depth as a share of the room's reach.

ELI5: a sheet of tracing paper with the fog drawn on it. Whoever stands behind it goes pale; whoever stands before it doesn't.
"""
from __future__ import annotations

import numpy as np

W, H = 256, 144


def shrink(depth: np.ndarray) -> np.ndarray:
    """A plate's depth (0..1 of its reach, any 16:9 size that divides) averaged down to the map's."""
    h, w = depth.shape
    if h % H or w % W:
        raise ValueError(f"depth of {w} x {h} doesn't divide into {W} x {H}")
    return depth.reshape(H, h // H, W, w // W).mean((1, 3))


def smooth(light: np.ndarray, depth: np.ndarray, sigma: float = 2.6) -> np.ndarray:
    """The light (H, W, 3, linear) without the render's grain: each spot the mean of those round it that lie about as far off, so
    a statue's dark stays inside its outline and the glow behind it doesn't leak in."""
    r = int(np.ceil(sigma * 2.5))
    pad = lambda a: np.pad(a, [(r, r), (r, r)] + [(0, 0)] * (a.ndim - 2), mode="edge")  # noqa: E731
    L, D, h, w = pad(light.astype(np.float64)), pad(depth.astype(np.float64)), *depth.shape
    near = 0.12 * depth + 0.008
    total, weight = np.zeros_like(light, np.float64), np.zeros((h, w))
    for j in range(-r, r + 1):
        for i in range(-r, r + 1):
            box = np.s_[r + j:r + j + h, r + i:r + i + w]
            k = np.exp(-(i * i + j * j) / (2 * sigma * sigma) - ((D[box] - depth) / near) ** 2)
            total += L[box] * k[..., None]
            weight += k
    return total / weight[..., None]


def pack(light: np.ndarray, depth: np.ndarray) -> np.ndarray:
    """The light in the air (H, W, 3, linear) and the depth behind it (0..1), as the engine reads them."""
    rgb = np.sqrt(np.clip(light, 0.0, 1.0))
    out = np.concatenate([rgb, np.clip(depth, 1 / 255, 1.0)[..., None]], -1)
    return np.ascontiguousarray((out * 255 + 0.5).astype(np.uint8))


def over(colour: np.ndarray, packed: np.ndarray, far: float, reach: float) -> np.ndarray:
    """What the shader does with it: somebody of this colour, `far` metres off, seen at this spot of the map. Cubed, because what glows
    is mostly the air round the lamp, at the far end of the look: somebody half way there has little of it before them."""
    m = packed.astype(np.float64) / 255
    return colour + m[:3] ** 2 * min(1.0, far / max(m[3] * reach, 0.1)) ** 3
