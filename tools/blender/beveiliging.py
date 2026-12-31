# damned_waters/tools/blender/beveiliging.py
# Purpose: what stands in a guards' room besides its wall of screens (warenhuis.py: `beeldschermen`): the chair somebody pushed back,
# the steel cabinet hanging open with the batons gone, the pipes over it all.
#   {"type": "bureaustoel", "coat": "hang_7"}                                  a guard's chair on castors, his coat still over its back
#   {"type": "wachtkast", "size": [1.0, 1.95, 0.45], "open": [112, 74]}        its doors that many degrees open
#   {"type": "leidingen", "size": [length, 0, 0], "pipes": [[y, z, radius], ...]}      along local x, clipped to the wall behind them
#
# ELI5: the room behind the mirror, where somebody drinks bad coffee and watches you shop.
import math
import random

import builders
import drenkeling  # noqa: F401  (who camera 5 sees)
import hero_props
import kit
import manor

VINYL = {"color": [0.022, 0.024, 0.026], "color2": [0.04, 0.042, 0.045], "rough": 0.42, "noise": 0.5, "grime": 0.5, "silt": 0.5, "bevel": 0.0}
STEEL = {"color": [0.4, 0.41, 0.42], "rough": 0.28, "metal": 1.0, "noise": 0.5, "grime": 0.5, "silt": 0.5, "bevel": 0.0}
LOCKER = {"color": [0.12, 0.15, 0.14], "color2": [0.07, 0.09, 0.085], "rough": 0.45, "noise": 0.6, "grime": 0.7, "silt": 0.6, "bevel": 0.0}
BLACK = {"color": [0.014, 0.014, 0.015], "rough": 0.5, "noise": 0.3, "bevel": 0.0}


def pad(root, name, w, h, d, at, m, tilt=0.0, belly=0.012, n=16):
    """An upholstered pad: rounded in plan, bellied, creased where somebody has sat."""
    r = random.Random(name)
    plan = kit._superellipse(w / 2, d / 2, 56, 3.4)
    rows = [(0.93, 0.0), (0.985, 0.1), (1.0, 0.3), (1.0, 0.62), (0.985, 0.82), (0.95, 0.94), (0.88, 1.0), (0.78, 1.0), (0.66, 1.0), (0.5, 1.0), (0.32, 1.0), (0.15, 1.0), (0.0, 1.0)]
    V, c, s = [], math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    for k, y in rows:
        for x, z in plan:
            q = 1 - k                                        # (the middle is pressed down, and wrinkled round the edge)
            yy = h * y + (belly * (1 - k * k) * 0.7 if y == 1.0 else 0) + (r.gauss(0, 0.0012) if y > 0.8 else 0)
            X, Z = x * k, z * k
            V.append((at[0] + X, at[1] + yy * c - Z * s, at[2] + yy * s + Z * c))
    m_ = len(plan)
    F = [(j * m_ + i, (j + 1) * m_ + i, (j + 1) * m_ + (i + 1) % m_, j * m_ + (i + 1) % m_) for j in range(len(rows) - 1) for i in range(m_)] + [tuple(range(m_))]
    return kit.mesh(name, V, F, m, root, smooth=True)


def bureaustoel(root, p, w, h, d):
    vinyl, steel, black = (builders.material(q) for q in (VINYL, STEEL, BLACK))
    for i in range(5):                                       # a star of five, each on its twin castor
        a = 2 * math.pi * i / 5 + 0.3
        x, z = 0.29 * math.cos(a), 0.29 * math.sin(a)
        manor.tube([(0, 0.115, 0), (x * 0.5, 0.105, z * 0.5), (x, 0.082, z)], [0.022, 0.018, 0.013], steel, 10, "ster").parent = root
        for s in (-1, 1):
            e = builders.empty_at("wiel", (x, 0.027, z), math.degrees(a) + 40)
            e.parent = root
            manor.tube([(s * 0.007, 0, 0), (s * 0.024, 0, 0)], 0.026, black, 18, "wiel").parent = e
            kit.soft(e, "kap", (0, 0.022, 0), (0.05, 0.022, 0.05), black, 0.008, 2)
    kit.lathe(root, "zuiger", [(0.028, 0.1), (0.028, 0.26), (0.019, 0.27), (0.019, 0.42)], steel, segments=20)
    kit.soft(root, "plaat", (0, 0.425, 0), (0.26, 0.025, 0.24), black, 0.006, 2)
    pad(root, "zitting", 0.49, 0.085, 0.47, (0, 0.438, 0.01), vinyl)
    manor.tube([(0, 0.43, -0.1), (0, 0.43, -0.26), (0, 0.5, -0.3), (0, 0.72, -0.29)], 0.017, steel, 10, "beugel").parent = root
    e = builders.empty_at("rug", (0, 0.86, -0.3), 0)
    e.parent, e.rotation_euler = root, (math.radians(78 + 0), 0, 0)
    pad(e, "leuning", 0.44, 0.075, 0.46, (0, 0, 0), vinyl)
    for s in (-1, 1):                                        # arms
        manor.tube([(s * 0.13, 0.43, 0.02), (s * 0.28, 0.43, 0.02), (s * 0.292, 0.46, 0.02), (s * 0.292, 0.63, 0.02)], 0.012, steel, 10, "arm").parent = root
        kit.soft(root, "armlegger", (s * 0.292, 0.645, 0.0), (0.05, 0.032, 0.27), black, 0.012, 3)
    if p.get("coat"):
        src = hero_props.library(p["coat"])
        top = max(v[2] for v in src.bound_box)
        hero_props.place(root, p["coat"], at=(0.0, 1.17 - top, -0.37), yaw=p.get("coat_yaw", 0), roll=2)


def portofoon(root, m, x, y, z, yaw=0, lit=True):
    e = builders.empty_at("portofoon", (x, y, z), yaw)
    e.parent = root
    kit.soft(e, "huis", (0, 0.07, 0), (0.058, 0.14, 0.034), m["black"], 0.007, 3)
    kit.lathe(e, "antenne", [(0.007, 0.0), (0.006, 0.1), (0.004, 0.13)], m["black"], (-0.018, 0.14, 0), 10)
    kit.lathe(e, "knop", [(0.0085, 0.0), (0.0085, 0.014), (0.007, 0.017)], m["black"], (0.014, 0.14, 0), 12)
    for i in range(5):
        kit.soft(e, "rooster", (0, 0.045 + i * 0.008, 0.0175), (0.036, 0.003, 0.002), m["steel"], 0.0008, 1)
    kit.soft(e, "venster", (0, 0.108, 0.0175), (0.032, 0.018, 0.002), m["glas"], 0.0008, 1)
    if lit:
        kit.soft(e, "lampje", (-0.004, 0.142, 0.006), (0.005, 0.005, 0.005), m["led"], 0.002, 1)


def wachtkast(root, p, w, h, d):
    """A steel cabinet, both doors open: hooks with the outlines of what hung there, radios in their charger, a box at the back."""
    r = random.Random(p.get("seed", 5))
    paint, steel = builders.material(LOCKER), builders.material(STEEL)
    m = {"black": builders.material(BLACK), "steel": steel, "glas": builders.material({"color": [0.06, 0.09, 0.06], "rough": 0.12, "bevel": 0.0}), "led": builders.emissive("lader", (0.2, 1.0, 0.35), 6.0)}
    dark = builders.material({"color": [0.055, 0.062, 0.06], "rough": 0.6, "noise": 0.4, "bevel": 0.0})
    t = 0.022
    for x in (-w / 2 + t / 2, w / 2 - t / 2):
        kit.soft(root, "zij", (x, h / 2 + 0.03, 0), (t, h - 0.06, d), paint, 0.004, 2)
    for y in (0.075, h - t / 2):
        kit.soft(root, "bodem", (0, y, 0), (w, t if y > 1 else 0.05, d), paint, 0.004, 2)
    kit.soft(root, "rug", (0, h / 2 + 0.03, -d / 2 + 0.008), (w - 0.03, h - 0.08, 0.012), dark, 0.002, 1)
    kit.soft(root, "plint", (0, 0.03, -0.02), (w - 0.04, 0.06, d - 0.05), m["black"], 0.003, 1)
    shelf = (0.46, 0.92, h - 0.36)
    for y in shelf:
        kit.soft(root, "plank", (0, y, -0.01), (w - 0.05, 0.018, d - 0.05), paint, 0.004, 2)
    # the batons' row: eight hooks, a pale ghost under each, one baton left behind
    pale = builders.material({"color": [0.24, 0.26, 0.24], "rough": 0.65, "noise": 0.3, "bevel": 0.0})
    for i in range(7):
        x = -w / 2 + 0.13 + i * (w - 0.26) / 6
        kit.soft(root, "schim", (x, 1.21, -d / 2 + 0.016), (0.035, 0.46, 0.002), pale, 0.001, 1)
        manor.tube([(x, 1.47, -d / 2 + 0.012), (x, 1.47, -d / 2 + 0.06), (x, 1.49, -d / 2 + 0.066)], 0.004, steel, 8, "haak").parent = root
    # radios in their charger, two missing
    kit.soft(root, "lader", (0, 0.955, 0.02), (w - 0.18, 0.05, 0.12), m["black"], 0.008, 3)
    for i in range(6):
        if i not in (1, 4):
            portofoon(root, m, -w / 2 + 0.19 + i * 0.124, 0.965, 0.02, r.uniform(-4, 4))
    # folders over them, some fallen
    spines = [builders.material({"color": c, "rough": 0.55, "noise": 0.5, "silt": 0.4, "bevel": 0.0}) for c in ([0.05, 0.06, 0.09], [0.16, 0.03, 0.025], [0.03, 0.03, 0.03], [0.3, 0.28, 0.22])]
    x = -w / 2 + 0.07
    while x < w / 2 - 0.22:
        q = r.uniform(0.045, 0.075)
        ob = kit.soft(root, "ordner", (x + q / 2, h - 0.35 + 0.142, 0.0), (q - 0.003, 0.285, 0.26), r.choice(spines), 0.004, 2)
        ob.rotation_euler[1] += math.radians(r.gauss(0, 1.2))
        x += q
    for s, turn in zip((-1, 1), p.get("open", (112, 74))):   # doors, on their outer edges
        e = builders.empty_at("deur", (s * w / 2, 0, d / 2), s * turn)
        e.parent = root
        bw = w / 2 - 0.003
        kit.soft(e, "blad", (-s * bw / 2, h / 2 + 0.045, 0.01), (bw, h - 0.11, 0.02), paint, 0.004, 2)
        kit.soft(e, "omslag", (-s * bw / 2, h / 2 + 0.045, -0.006), (bw - 0.06, h - 0.2, 0.014), dark, 0.004, 2)
        for i in range(6):
            for y in (0.3, h - 0.32):
                kit.soft(e, "sleuf", (-s * bw / 2, y + i * 0.022, 0.021), (bw * 0.5, 0.008, 0.004), m["black"], 0.0015, 1)
        kit.lathe(e, "slot", [(0.0, 0.0), (0.014, 0.0), (0.014, 0.004), (0.0, 0.005)], steel, (-s * (bw - 0.05), 1.05, 0.02), 16).rotation_euler[0] += math.radians(-90)
        kit.soft(e, "greep", (-s * (bw - 0.05), 0.95, 0.034), (0.018, 0.13, 0.014), steel, 0.005, 3)


def leidingen(root, p, w, h, d):
    """Pipes and a cable tray along a wall, each on its clips, painted over with the wall once too often."""
    paints = [builders.material({"color": c, "rough": 0.45, "noise": 0.6, "grime": 0.7, "silt": 0.4, "bevel": 0.0}) for c in ([0.2, 0.25, 0.2], [0.26, 0.05, 0.035], [0.3, 0.29, 0.25])]
    steel = builders.material(STEEL)
    for k, (y, z, q, *colour) in enumerate(p["pipes"]):
        m = paints[colour[0] if colour else k % 3]
        manor.tube([(-w / 2, y, z), (w / 2, y, z)], q, m, 20, "pijp").parent = root
        x = -w / 2 + 0.35
        while x < w / 2:
            manor.tube([(x - 0.014, y, z), (x + 0.014, y, z)], q + 0.004, steel, 20, "klem").parent = root
            kit.soft(root, "steun", (x, y, z / 2), (0.02, 0.03, z), steel, 0.002, 1)
            x += 1.15
        if q > 0.025:                                        # a coupling, and a tap on the red one
            manor.tube([(w * 0.18 - 0.045, y, z), (w * 0.18 + 0.045, y, z)], q * 1.28, m, 20, "mof").parent = root


kit.PROPS.update({"bureaustoel": bureaustoel, "wachtkast": wachtkast, "leidingen": leidingen})
