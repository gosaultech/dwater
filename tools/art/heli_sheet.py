# damned_waters/tools/art/heli_sheet.py
"""Purpose: how the helicopter's paint sheet is cut: which bit of it covers which bit of the skin. The painter
(tools/art/munt.py) and the builder (tools/blender/heli.py, whose Python has no Pillow) both work from this.

ELI5: the instruction leaflet that says which sticker goes where.
"""
from __future__ import annotations

# Metres on the helicopter: y runs from its nose to its tail, `across` is z (up) on its sides and x on its back and belly.
Y0, LONG = -7.2, 17.0
LOW, HIGH, WIDE = 0.45, 4.0, 4.2         # a side's row: from LOW up, HIGH metres of it; the back's and the belly's: WIDE across
TALL = 2 * HIGH + 2 * WIDE
ROWS = {"port": 0.0, "starboard": HIGH, "top": 2 * HIGH, "belly": 2 * HIGH + WIDE}      # how far down the sheet each starts


def place(part: str, y: float, across: float) -> tuple[float, float]:
    """Where a point of its skin lands on the sheet, 0..1 (v up, as Blender counts): the starboard side is laid out
    tail first, so that both sides read from left to right."""
    u = (y - Y0) / LONG
    if part in ("port", "starboard"):
        down = ROWS[part] + HIGH - (across - LOW)
        u = u if part == "port" else 1.0 - u
    else:
        down = ROWS[part] + WIDE / 2 + across
    return u, 1.0 - down / TALL
