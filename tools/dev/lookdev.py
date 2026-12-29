# damned_waters/tools/dev/lookdev.py
# Purpose: work on one picture without building its street again for every change. Builds the room once and keeps it as a .blend;
# after that it opens that, throws out only the props and house fronts whose entry in the room's file changed, builds those anew,
# lays the lights, the sky and the cameras again, and draws. A change of light or lens: under a minute, instead of 5 to 8.
#   tools/dev/lookdev.sh rokin_noord g                              (the shell script lays the room's file out first)
#   blender -b --factory-startup -P tools/dev/lookdev.py -- --room rokin_noord --specs <dir> --blend <file> --keep          build, keep
#   blender -b <file> -P tools/dev/lookdev.py -- --room rokin_noord --specs <dir> --shots g --res 768x432 --samples 10 --out <dir>
#   --cam "x,y,z,lookx,looky,lookz,fov"                             any lens at all, drawn as <out>/cam_color.png
#
# ELI5: the set stays standing between takes; only the chair that moved is carried off and put back.
import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
for d in ("tools/blender", "tools/pipeline"):
    sys.path.insert(0, str(REPO / d))


def key(entry):
    """What an entry of the room's file says, as a short name: the same words, the same name."""
    return hashlib.sha1(json.dumps(entry, sort_keys=True).encode()).hexdigest()[:16]


def changes(standing, wanted):
    """(what to carry off, what to build): names standing on the set, against the entries the file has now."""
    now = {key(e): e for e in wanted}
    return sorted(set(standing) - set(now)), [e for k, e in now.items() if k not in standing]


def main():
    import bpy
    from mathutils import Vector

    import builders
    import house
    import render_rooms as rr
    import roomspec
    import street

    ap = argparse.ArgumentParser()
    for a, d in (("--room", None), ("--specs", None), ("--blend", None), ("--shots", ""), ("--cam", ""), ("--res", "768x432"), ("--out", ".")):
        ap.add_argument(a, default=d)
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--only", default="", help='draw it by these of the file\'s lamps alone ("0" or "0,2"), every other lamp and the sky out: what does this one do?')
    ap.add_argument("--what", default="", help='say what stands at these spots of the picture instead of drawing it: "0.4,0.3;0.7,0.5" (across, down; 0 to 1)')
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--again", default="", help="kinds of prop ('front': the house fronts) to build anew though their entry is the same (their builder changed)")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    t0 = time.time()
    specs = roomspec.load_all(a.specs)
    spec = specs[a.room]
    q = dict(rr.QUALITY["preview"], samples=a.samples)
    res = tuple(int(v) for v in a.res.split("x"))
    builders.FLOOD, builders.OUTDOOR, builders.WEAR = spec.get("flood", (spec.get("outdoor") or {}).get("tide", 0.0)), bool(spec.get("outdoor")), spec.get("wear", 1.0)
    place, prop, front = rr._place, builders.build_prop, street.facade
    entries = [("prop", p) for p in spec["props"] if a.room not in p.get("encloses", [])] + [("front", f) for f in spec.get("outdoor", {}).get("facades", [])]
    listed = {key(e) for _, e in entries}

    def tagged(build, name):
        def go(entry, *more):
            before = set(bpy.data.objects)
            try:
                out = build(entry, *more)
            except FileNotFoundError as e:                    # (its art isn't made yet: do without, say so, and build it on a later run)
                print(f"[lookdev] LEFT OUT {entry.get('type', 'a front')}: {e}", flush=True)
                bpy.data.batch_remove(set(bpy.data.objects) - before)
                return None
            if tagged.room == a.room and name in listed:       # (a street lamp is built as a prop too, but isn't one of the file's)
                for o in set(bpy.data.objects) - before:
                    o["dw"] = name
            return out
        return go
    tagged.room = None

    def placing(s, *more, **k):
        tagged.room = s["id"]
        return place(s, *more, **k)

    builders.build_prop = lambda e, *m: tagged(prop, key(e))(e, *m)
    street.facade = lambda e, *m: tagged(front, key(e))(e, *m)
    if a.keep:
        rr._place = placing
        s = rr.new_scene(spec, q, res)
        s.render.use_simplify, s.cycles.texture_limit_render, s.cycles.debug_use_compact_bvh = True, "2048", True
        rr.build_house(specs, a.room)
        bpy.ops.wm.save_as_mainfile(filepath=a.blend, compress=False)
        print(f"[lookdev] built and kept in {time.time() - t0:.0f}s: {a.blend}")
        return
    s, coll = bpy.context.scene, bpy.data.collections["room_" + a.room]
    s.render.resolution_x, s.render.resolution_y = res
    ox, oz = house.origin(spec)
    off = Vector(builders.g2b((ox, 0.0, oz)))
    kind = {key(e): k for k, e in entries}
    again = {key(e) for k, e in entries if (k if k == "front" else e["type"]) in a.again.split(",")}
    gone, new = changes({o["dw"] for o in coll.objects if "dw" in o}, [e for _, e in entries])
    gone, new = gone + sorted(again - set(gone)), new + [e for _, e in entries if key(e) in again and e not in new]
    bpy.data.batch_remove([o for o in coll.objects if o.get("dw") in set(gone) or o.name.split(".")[0].startswith("light_") or o.name.split(".")[0] == "air"])
    tagged.room, o = a.room, spec.get("outdoor", {})
    street.FAR, street.TIDE, street.RUIN, street._ROOMS = False, o.get("tide", 0.0), o.get("ruin", 0.0), o.get("window_rooms", street._ROOMS)
    before = set(bpy.data.objects)
    for e in new:
        if kind[key(e)] == "prop":
            builders.build_prop(e, spec["height"])
        else:
            street.facade(e, random.Random(e.get("seed", 1)))
    def settle():                                             # (what was just made, into the room and to where the room stands)
        for ob in set(bpy.data.objects) - before:
            for c in ob.users_collection:
                c.objects.unlink(ob)
            coll.objects.link(ob)
            if ob.parent is None:
                ob.location += off
        before.update(bpy.data.objects)
    settle()
    if new and a.blend:                                       # the next try starts from here (the lamps and the sky are laid again every time)
        bpy.ops.wm.save_as_mainfile(filepath=a.blend, compress=False)
    lights = [rr.add_light(l, i) for i, l in enumerate(spec["lights"])]
    settle()
    rr.link_lights(lights, coll)
    rr.cross_borders()
    s.world = rr.make_world(spec, q)
    rr.air(spec)
    rr.dim_beyond(a.room, spec.get("render", {}).get("beyond", 1.0))
    if a.only:
        keep = {lights[int(i)] for i in a.only.split(",")}
        for ob in s.objects:
            if ob.type == "LIGHT" and ob not in keep:
                ob.hide_render = True
        s.world = rr.white_world(0.0)
    print(f"[lookdev] {len(gone)} carried off, {len(new)} built, {time.time() - t0:.0f}s", flush=True)
    shots = {x["id"]: x for x in rr.shots_of(spec)}
    todo = [shots[i] for i in a.shots.split(",") if i]
    if a.cam:
        v = [float(c) for c in a.cam.split(",")]
        todo.append({"id": "cam", "pos": [v[0] + ox, v[1], v[2] + oz], "look_at": [v[3] + ox, v[4], v[5] + oz], "fov": v[6]})
    Path(a.out).mkdir(parents=True, exist_ok=True)
    for shot in todo:
        t1 = time.time()
        off_set = rr.clear_the_lens(shot, a.room)
        s.camera = rr.add_camera(shot)
        if a.what:
            bpy.context.view_layer.update()
            frame = [s.camera.matrix_world @ v for v in s.camera.data.view_frame(scene=s)]     # (right top, right bottom, left bottom, left top)
            eye = s.camera.matrix_world.translation
            for u, v in (tuple(map(float, w.split(","))) for w in a.what.split(";")):
                at = frame[3] + (frame[0] - frame[3]) * u + (frame[2] - frame[3]) * v
                d, start = (at - eye).normalized(), eye.copy()
                for _ in range(4):                              # (through panes and water, up to four things deep)
                    ok, where, _, face, ob, _ = s.ray_cast(bpy.context.evaluated_depsgraph_get(), start, d)
                    if not ok:
                        print(f"[what] {u},{v}: sky", flush=True)
                        break
                    x, z = where.x - off.x, -(where.y - off.y)
                    mid = sum((ob.matrix_world @ Vector(c) for c in ob.bound_box), Vector()) / 8
                    m = ob.material_slots[min(ob.data.polygons[face].material_index, len(ob.material_slots) - 1)].material if ob.type == "MESH" and ob.material_slots and face < len(ob.data.polygons) else None
                    print(f"[what] {u},{v}: {ob.name} ({m.name[:60] if m else '-'}) at x {x:.1f} y {where.z:.1f} z {z:.1f}, {(where - eye).length:.1f} m, in {[c.name for c in ob.users_collection]}, middle x {mid.x - off.x:.1f} z {-(mid.y - off.y):.1f}, {ob.dimensions.x:.0f} by {ob.dimensions.y:.0f} m", flush=True)
                    start = where + d * 0.01
            continue
        rr.film_fills(shot.get("film_fills", True))
        rr.render_beauty(s, q, Path(a.out) / f"{shot['id']}_color.png", spec.get("render", {}).get("exposure", 0.6), spec.get("render", {}).get("bloom"))
        for ob in off_set:
            ob.hide_render = False
        print(f"[lookdev] {shot['id']} drawn in {time.time() - t1:.0f}s", flush=True)


if __name__ == "__main__":
    main()
