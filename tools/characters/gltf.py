# damned_waters/tools/characters/gltf.py
"""Purpose: reads the meshes of a glTF (scene.gltf + scene.bin): points, normals, uvs and triangles, each moved to where the scene puts
it. Only what the character tools need: triangles, no skins, no animation.

ELI5: a glTF is a parts list and a box of loose numbers; this hands you each part with its numbers sorted.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

KIND = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


@dataclass
class Mesh:
    name: str
    pos: np.ndarray
    nrm: np.ndarray
    uv: np.ndarray                             # (v from the top, as pictures are stored)
    tris: np.ndarray


def matrix(node: dict) -> np.ndarray:
    """A node's own move, 4x4."""
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4)
    M[:3, :3] = R * np.array(node.get("scale", (1, 1, 1)), float)
    M[:3, 3] = node.get("translation", (0, 0, 0))
    return M


def read(path: Path) -> list[Mesh]:
    g = json.loads(Path(path).read_text())
    bins = [(Path(path).parent / b["uri"]).read_bytes() for b in g["buffers"]]

    def values(i: int) -> np.ndarray:
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        dt, n = np.dtype(KIND[a["componentType"]]).newbyteorder("<"), WIDE[a["type"]]
        at, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", 0) or dt.itemsize * n
        raw = np.frombuffer(bins[v.get("buffer", 0)], np.uint8, step * (a["count"] - 1) + dt.itemsize * n, at)
        rows = np.lib.stride_tricks.as_strided(raw, (a["count"], dt.itemsize * n), (step, 1))
        return np.frombuffer(rows.tobytes(), dt).reshape(a["count"], n)

    out = []

    def walk(i: int, M: np.ndarray) -> None:
        node = g["nodes"][i]
        M = M @ matrix(node)
        for p in g["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
            P, N = values(p["attributes"]["POSITION"]).astype(float), values(p["attributes"]["NORMAL"]).astype(float)
            uv = values(p["attributes"]["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in p["attributes"] else np.zeros((len(P), 2))
            n = N @ np.linalg.inv(M[:3, :3])                               # (normals go by the inverse transpose)
            out.append(Mesh(node.get("name") or g["meshes"][node["mesh"]].get("name", ""), P @ M[:3, :3].T + M[:3, 3], n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12),
                            uv, values(p["indices"]).reshape(-1, 3).astype(np.int64)))
        for c in node.get("children", ()):
            walk(c, M)

    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    return out
