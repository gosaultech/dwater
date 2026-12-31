# damned_waters/tools/blender/waterkant.py
# Purpose: the old houses across the Damrak basin, or rather who is in them (Blender side): somebody at a window, standing quite still,
# looking out over the water at you. gevel.front puts them behind the panes a house's "fine" names:
#   "who": {"4": 1, "7": 3}      window number: which of the few of them it is
#
# ELI5: a shop has five dummies and thirty windows. Nobody sees the same one twice if each is turned a little.
import math

import bpy

import drenkeling

ONES = [("woman_dress", "glas", 3), ("pieter", "hangt", 4), ("office_worker", "hangt", 7), ("woman_dress", "hangt", 9), ("office_worker", "glas", 12), ("pieter", "glas", 15)]
_MADE = {}


def kijker(root, x, y, z, which, turn=0.0):
    """One of them behind a window, feet at y, looking out along +z. The first of each is modelled; the rest are the same mesh again."""
    which %= len(ONES)
    data = _MADE.get(which)
    if data is None or any(d.name not in (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.curves) for d in data):
        who, pose, seed = ONES[which]
        box = bpy.data.objects.new("mal", None)
        bpy.context.scene.collection.objects.link(box)
        drenkeling.place(box, who, yaw=180, pose=pose, seed=seed, hair=1)
        data = [o.data for o in box.children]
        for o in [*box.children, box]:
            bpy.data.objects.remove(o)
        _MADE[which] = data
    from builders import g2b
    for d in data:
        ob = bpy.data.objects.new("kijker", d)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent, ob.location = root, g2b((x, y, z))
        ob.rotation_euler[2] = math.radians(turn)


def brandmuur(root, p, w, h, d):
    """The dark between two houses that lean apart: a wall of old brick, set back, so nobody's lamplight shows down the gap."""
    import builders
    import kit
    kit.soft(root, "brandmuur", (0, h / 2, 0), (w, h, d), builders.material({"ph": "dark_brick_wall", "tint": [0.3, 0.27, 0.25], "scale": 1.0, "bevel": 0.0}), 0.004, 1)


def _props():
    import kit
    kit.PROPS.update({"brandmuur": brandmuur})


_props()
