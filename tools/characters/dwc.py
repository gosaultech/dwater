# damned_waters/tools/characters/dwc.py
# Purpose: the .dwc character file ("Damned Waters Character"): everything the
# engine needs to draw and skin one character, written by build_characters.py and
# read by engine/src/character_file.cpp. Little-endian, no padding surprises:
#
#   char[4] "DWC1"   u32 version (3; version 1 files, without aux, and 2, without uv, still load)
#   u32 joint_count, then joint_count x f32[3]      rest-pose joint positions (m, engine axes)
#   u32 part_count, then per part:
#       char[24] name  u32 vertex_count  u32 index_count
#       f32[3] position x V   f32[3] normal x V
#       u8[4]  colour   x V   (sRGB albedo; alpha = baked ambient occlusion, 255 = open)
#       u8     material x V   (dw::Mat)       u8 region x V   (dw::Region)
#       u8[4]  joint ids x V  f32[4] joint weights x V (sum to 1)
#       f32    aux x V        (version 2: one spare value per vertex whose meaning depends on the
#                              material; for hair, how far toward the edge the strands thin out)
#       f32[2] uv x V         (version 3: where on the character's baked maps, rows from the top; read
#                              only where material >= 100, a sculpted part: sculpt.py)
#       u16    index x I      (triangles, counter-clockwise from outside)
#   u32 anchor_count, then per anchor:
#       char[24] name  u8 joint  u8[3] pad  f32[3] position (joint space)  f32[3] direction (joint space)
#
# A part is a separately drawn mesh (body, jeans, hoodie...), at most 65535 vertices.
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

MAGIC, VERSION = b"DWC1", 3


@dataclass
class Part:
    name: str
    pos: np.ndarray            # (V,3) float32
    nrm: np.ndarray            # (V,3) float32
    col: np.ndarray            # (V,4) uint8
    mat: np.ndarray            # (V,) uint8
    region: np.ndarray         # (V,) uint8
    joints: np.ndarray         # (V,4) uint8
    weights: np.ndarray        # (V,4) float32
    tris: np.ndarray           # (T,3) int
    aux: np.ndarray | None = None   # (V,) float32, the spare per-vertex value (None = all zero)

    uv: np.ndarray | None = None    # (V,2) float32, on the baked maps (None = all zero)

    def uv_or_zero(self) -> np.ndarray:
        return np.zeros((len(self.pos), 2), np.float32) if self.uv is None else np.asarray(self.uv, np.float32)

    def aux_or_zero(self) -> np.ndarray:
        return np.zeros(len(self.pos), np.float32) if self.aux is None else np.asarray(self.aux, np.float32)

    def validate(self):
        v = len(self.pos)
        assert v <= 65535, f"{self.name}: {v} vertices (max 65535)"
        for a, shape in ((self.nrm, (v, 3)), (self.col, (v, 4)), (self.joints, (v, 4)), (self.weights, (v, 4))):
            assert a.shape == shape, (self.name, a.shape, shape)
        assert self.mat.shape == (v,) and self.region.shape == (v,) and self.aux_or_zero().shape == (v,) and self.uv_or_zero().shape == (v, 2)
        assert len(self.tris) == 0 or (self.tris.min() >= 0 and self.tris.max() < v), self.name
        assert np.all(np.isfinite(self.pos)) and np.all(np.isfinite(self.nrm)), self.name


@dataclass
class Anchor:
    name: str
    joint: int
    pos: np.ndarray            # joint space
    dir: np.ndarray


@dataclass
class Character:
    joints: np.ndarray                         # (J,3)
    parts: list[Part] = field(default_factory=list)
    anchors: list[Anchor] = field(default_factory=list)


def _name(s: str) -> bytes:
    b = s.encode("ascii")[:23]
    return b + b"\0" * (24 - len(b))


def regions_by_joint(plain: Character) -> np.ndarray:
    """Which body region each joint's skin belongs to, as the plain body has it (its commonest)."""
    votes = np.zeros((len(plain.joints), 256), int)
    for p in plain.parts:
        np.add.at(votes, (p.joints[np.arange(len(p.pos)), p.weights.argmax(1)], p.region), 1)
    return votes.argmax(1).astype(np.uint8)


def set_regions(ch: Character, by_joint: np.ndarray) -> int:
    """Give every point the region of the joint that carries it most; returns how many changed. (A region is a
    name, not an amount: smoothing a mesh averages it, and halfway from torso to thigh reads as an arm, which
    then goes missing when the arm is shot off.)"""
    changed = 0
    for p in ch.parts:
        r = by_joint[p.joints[np.arange(len(p.pos)), p.weights.argmax(1)]]
        changed += int(np.sum(r != p.region))
        p.region = r
    return changed


def write(path: Path, ch: Character) -> None:
    out = bytearray(MAGIC + struct.pack("<I", VERSION))
    out += struct.pack("<I", len(ch.joints)) + np.asarray(ch.joints, "<f4").tobytes()
    out += struct.pack("<I", len(ch.parts))
    for p in ch.parts:
        p.validate()
        out += _name(p.name) + struct.pack("<II", len(p.pos), len(p.tris) * 3)
        out += np.asarray(p.pos, "<f4").tobytes() + np.asarray(p.nrm, "<f4").tobytes()
        out += np.asarray(p.col, "u1").tobytes() + np.asarray(p.mat, "u1").tobytes() + np.asarray(p.region, "u1").tobytes()
        out += np.asarray(p.joints, "u1").tobytes() + np.asarray(p.weights, "<f4").tobytes()
        out += np.asarray(p.aux_or_zero(), "<f4").tobytes() + np.asarray(p.uv_or_zero(), "<f4").tobytes()
        out += np.asarray(p.tris, "<u2").tobytes()
    out += struct.pack("<I", len(ch.anchors))
    for a in ch.anchors:
        out += _name(a.name) + struct.pack("<B3x", a.joint)
        out += np.asarray(a.pos, "<f4").tobytes() + np.asarray(a.dir, "<f4").tobytes()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(bytes(out))


def read(path: Path) -> Character:
    b = Path(path).read_bytes()
    assert b[:4] == MAGIC, "not a .dwc file"
    (version,) = struct.unpack_from("<I", b, 4)
    assert version in (1, 2, 3), f"unsupported .dwc version {version}"
    o = 8
    def take(fmt):
        nonlocal o
        v = struct.unpack_from(fmt, b, o)
        o += struct.calcsize(fmt)
        return v
    def arr(dtype, count, shape):
        nonlocal o
        a = np.frombuffer(b, dtype=dtype, count=count, offset=o).reshape(shape)
        o += a.nbytes
        return a
    (nj,) = take("<I")
    ch = Character(arr("<f4", nj * 3, (nj, 3)))
    (np_,) = take("<I")
    for _ in range(np_):
        name = b[o:o + 24].split(b"\0")[0].decode(); o += 24
        nv, ni = take("<II")
        pos, nrm = arr("<f4", nv * 3, (nv, 3)), arr("<f4", nv * 3, (nv, 3))
        col, mat, reg = arr("u1", nv * 4, (nv, 4)), arr("u1", nv, (nv,)), arr("u1", nv, (nv,))
        jid, jw = arr("u1", nv * 4, (nv, 4)), arr("<f4", nv * 4, (nv, 4))
        aux = arr("<f4", nv, (nv,)) if version >= 2 else None
        uv = arr("<f4", nv * 2, (nv, 2)) if version >= 3 else None
        tris = arr("<u2", ni, (ni // 3, 3))
        ch.parts.append(Part(name, pos, nrm, col, mat, reg, jid, jw, tris, aux, uv))
    (na,) = take("<I")
    for _ in range(na):
        name = b[o:o + 24].split(b"\0")[0].decode(); o += 24
        (j,) = take("<B3x")
        ch.anchors.append(Anchor(name, j, arr("<f4", 3, (3,)), arr("<f4", 3, (3,))))
    return ch
