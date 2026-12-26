# damned_waters/tools/pipeline/png.py
"""Purpose: write a PNG from numbers 0..1 (rows from the top, 3 or 4 channels), with nothing but numpy."""
import struct
import zlib
from pathlib import Path

import numpy as np


def save_png(path, a):
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, c = a.shape
    f = np.empty((h, 1 + w * c), np.uint8)   # (each row as its difference from the one above: photographs pack smaller)
    f[:, 0] = 2
    flat = a.reshape(h, -1)
    f[0, 1:] = flat[0]
    f[1:, 1:] = flat[1:] - flat[:-1]
    ch = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6 if c == 4 else 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(f.tobytes(), 9)) + ch(b"IEND", b""))
