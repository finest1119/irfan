"""Quality v5, method 4: geometry probe before any render.

Blender 5.3 (bpy only), headless, macOS + Windows. Run it on a built .blend before spending
render time:

    Blender -b scene.blend --python pipeline/quality/probe.py -- --report probe.json [--every 6]
    Blender -b --factory-startup --python pipeline/quality/probe.py -- --selftest

Checks (sampled every N frames, default 6, plus the last frame):
  camera_clearance   77 rays (Fibonacci sphere) around the lens: geometry closer than min_dist,
                     or the camera inside a closed mesh (most hits are back faces). ORTHO
                     cameras also cast a 5x5 grid forward from the view rectangle (near plane).
  floating_objects   lowest point of each visible mesh not within tol of a support below it.
  interpenetration   BVH overlap between distinct meshes, confirmed by penetration depth > tol
                     (resting contact and coplanar faces do not count).

Custom properties honoured (set by arrive.py or by hand):
  q_airborne=True        meant to be in the air (birds, hands, hanging signs) -> no float check
  q_ground=True          the ground / lowest support -> no float check
  q_contact_ok=True|[names]  intended contact (legs in soft tubes, water in a basin)
  q_arrive=[f0,f1,...]   arrival windows: inside them the part counts as airborne + contact-ok
  q_probe_ignore=True / q_fx=True   skipped entirely (effects, helpers)
Limitation: a fault lasting fewer frames than the sampling step can fall between samples; pass
`frames=` explicitly (e.g. every frame of a shot) for a final check.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


# ------------------------------------------------------------------ helpers
def _scene(scene=None):
    return scene or bpy.context.scene


def _deps(scene):
    if scene == bpy.context.scene:
        return bpy.context.evaluated_depsgraph_get()
    dg = scene.view_layers[0].depsgraph
    dg.update()
    return dg


def _frames(scene, frames=None, every=6):
    if frames is not None:
        return sorted({int(f) for f in frames})
    fr = list(range(scene.frame_start, scene.frame_end + 1, max(1, int(every))))
    if fr[-1] != scene.frame_end:
        fr.append(scene.frame_end)
    return fr


def _chain(obj):
    """obj and its ancestors. v5 audit fix: arrive helpers and hand tags often sit on an
    assetlib.append_model() root EMPTY, while the probe tests its mesh children."""
    while obj is not None:
        yield obj
        obj = obj.parent


def _tag(obj, key, default=None):
    for o in _chain(obj):
        v = o.get(key)
        if v is not None:
            return v
    return default


def _in_window(obj, f):
    for o in _chain(obj):
        w = list(o.get("q_arrive", []))
        if any(w[i] <= f <= w[i + 1] for i in range(0, len(w) - 1, 2)):
            return True
    return False


def _skip(obj):
    return _tag(obj, "q_probe_ignore") or _tag(obj, "q_fx")


def _render_visible(obj):
    if obj.hide_render or not getattr(obj, "visible_camera", True):
        return False
    return not any(c.hide_render for c in obj.users_collection)


def _mesh_objects(scene):
    return [o for o in scene.objects if o.type == "MESH" and not _skip(o)]


def _contact_ok(a, b, pairs):
    if (a.name, b.name) in pairs or (b.name, a.name) in pairs:
        return True
    for x, y in ((a, b), (b, a)):
        ynames = {o.name for o in _chain(y)}
        for xo in _chain(x):
            v = xo.get("q_contact_ok")
            if v is None:
                continue
            if isinstance(v, (bool, int, float)):
                if v:
                    return True
            else:
                try:
                    if ynames & set(list(v)):
                        return True
                except TypeError:
                    if str(v) in ynames:
                        return True
    return False


def _world_tris(obj, deps):
    """(verts_world, tris, aabb) of the evaluated object, or None if empty."""
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    if me is None or not me.vertices:
        ev.to_mesh_clear()
        return None
    mw = ev.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    me.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    if not tris:
        return None
    lo = Vector((min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts)))
    hi = Vector((max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts)))
    return verts, tris, (lo, hi)


def _ray(scene, deps, origin, direction, distance, skip=(), max_hops=12):
    """scene.ray_cast that steps through skipped / hidden objects. Returns (hit, loc, nrm, obj, dist)."""
    o = origin.copy()
    travelled = 0.0
    for _ in range(max_hops):
        hit, loc, nrm, _idx, obj, _m = scene.ray_cast(deps, o, direction, distance=distance - travelled)
        if not hit:
            return False, None, None, None, None
        orig = obj.original if obj is not None else None
        d = (loc - o).length
        if orig is not None and (orig.name in skip or _skip(orig) or not _render_visible(orig)):
            travelled += d + 1e-4
            o = loc + direction * 1e-4
            if travelled >= distance:
                return False, None, None, None, None
            continue
        return True, loc, nrm, orig, travelled + d
    return False, None, None, None, None


def _in_view(scene, lo, hi, margin=0.02):
    """World AABB overlaps the active camera's frame (no camera -> True)."""
    cam = scene.camera
    if cam is None:
        return True
    from bpy_extras.object_utils import world_to_camera_view
    c = cam.matrix_world.translation
    if all(lo[i] - 1e-6 <= c[i] <= hi[i] + 1e-6 for i in range(3)):
        return True
    us, vs = [], []
    for x in (lo.x, hi.x):
        for y in (lo.y, hi.y):
            for z in (lo.z, hi.z):
                u, v, d = world_to_camera_view(scene, cam, Vector((x, y, z)))
                if d > 0:
                    us.append(u)
                    vs.append(v)
    if not us:
        return False
    return not (max(us) < -margin or min(us) > 1 + margin or max(vs) < -margin or min(vs) > 1 + margin)


def _fib_dirs(n):
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(max(0.0, 1 - z * z))
        out.append(Vector((math.cos(ga * i) * r, math.sin(ga * i) * r, z)))
    return out


# ------------------------------------------------------------------ 1. camera clearance
def camera_clearance(scene=None, cam=None, frames=None, rays=77, min_dist=0.3, every=6,
                     inside_frac=0.5, far=1000.0):
    """Flag frames where geometry is closer than `min_dist` to the lens, or the camera sits
    inside a mesh (>= inside_frac of the rays that hit something hit a back face)."""
    s = _scene(scene)
    keep = s.frame_current
    dirs = _fib_dirs(rays)
    issues = []
    try:
        for f in _frames(s, frames, every):
            s.frame_set(f)
            c = cam or s.camera
            if c is None:
                continue
            deps = _deps(s)
            o = c.matrix_world.translation.copy()
            near, near_obj, hits, back, back_objs = far, None, 0, 0, {}
            for d in dirs:
                ok, loc, nrm, obj, dist = _ray(s, deps, o, d, far)
                if not ok:
                    continue
                hits += 1
                if dist < near:
                    near, near_obj = dist, obj.name
                if nrm.dot(d) > 0:  # we see the inside of this face
                    back += 1
                    back_objs[obj.name] = back_objs.get(obj.name, 0) + 1
            if c.data.type == "ORTHO":
                # an ortho lens is a plane, not a point: geometry crossing the near plane anywhere
                # in the frame clips. Cast forward from a 5x5 grid over the view rectangle.
                q = c.matrix_world.to_quaternion()
                fwd = q @ Vector((0, 0, -1))
                frame_pts = c.data.view_frame(scene=s)
                xs = [v.x for v in frame_pts]
                ys = [v.y for v in frame_pts]
                lim = max(min_dist, c.data.clip_start)
                for gx in range(5):
                    for gy in range(5):
                        lp = Vector((min(xs) + (max(xs) - min(xs)) * gx / 4,
                                     min(ys) + (max(ys) - min(ys)) * gy / 4, 0))
                        ok, loc, nrm, obj, dist = _ray(s, deps, c.matrix_world @ lp, fwd, lim)
                        if ok and dist < near:
                            near, near_obj = dist, obj.name
            inside = hits > 0 and back / hits >= inside_frac
            if inside or near < min_dist:
                issues.append({
                    "frame": f, "camera": c.name,
                    "kind": "inside_mesh" if inside else "too_close",
                    "nearest_m": round(near, 4), "nearest_obj": near_obj,
                    "inside_obj": max(back_objs, key=back_objs.get) if inside else None,
                    "backface_frac": round(back / hits, 3) if hits else 0.0,
                })
    finally:
        s.frame_set(keep)
    return issues


# ------------------------------------------------------------------ 2. floating objects
def floating_objects(scene=None, frames=None, tol=0.02, every=6, max_samples=9, only_in_view=True,
                     grid=5):
    """Flag visible meshes whose lowest point is more than `tol` above the support below it.
    Exempt: q_airborne, q_ground, inside a q_arrive window, out of the camera frame (when
    only_in_view), or the lowest thing in the scene with nothing beneath it.
    Supports are found with per-object BVH ray casts, so the object itself is excluded exactly
    and coincident faces (a box resting on the ground) cannot hide the support."""
    s = _scene(scene)
    keep = s.frame_current
    issues = []
    down = Vector((0, 0, -1))
    try:
        for f in _frames(s, frames, every):
            s.frame_set(f)
            deps = _deps(s)
            objs = [o for o in _mesh_objects(s) if _render_visible(o)]
            geo, trees = {}, {}
            for o in objs:
                g = _world_tris(o, deps)
                if g:
                    geo[o.name] = g
            if not geo:
                continue
            scene_min = min(g[2][0].z for g in geo.values())
            # v5 audit fix: an assetlib.append_model() root (tag "assetlib") is judged as ONE object by its
            # lowest part; leaves/stems resting inside their own pot are not separate floaters.
            model_min = {}
            for n, g in geo.items():
                r = next((a for a in _chain(s.objects[n]) if a.get("assetlib") and a.type == "EMPTY"), None)
                if r is not None:
                    model_min[r.name] = min(model_min.get(r.name, 1e9), g[2][0].z)

            def tree(n):
                if n not in trees:
                    trees[n] = BVHTree.FromPolygons(geo[n][0], geo[n][1], all_triangles=True)
                return trees[n]

            for o in objs:
                if o.name not in geo or _tag(o, "q_airborne") or _tag(o, "q_ground") or _in_window(o, f):
                    continue
                verts, _t, (lo, hi) = geo[o.name]
                if only_in_view and not _in_view(s, lo, hi):
                    continue
                root = next((a for a in _chain(o) if a.get("assetlib") and a.type == "EMPTY"), None)
                if root is not None and lo.z > model_min.get(root.name, lo.z) + tol:
                    continue  # an upper part of a library model; the model's lowest part is tested instead
                zmin = lo.z
                height = max(hi.z - lo.z, 1e-4)
                band = zmin + max(tol, 0.02 * height)
                low = sorted((v for v in verts if v.z <= band), key=lambda v: v.z)
                step = max(1, len(low) // max_samples)
                samples = [Vector((v.x, v.y, v.z)) for v in low[::step][:max_samples]]
                # interior of the footprint: a wide slab on a narrow column has no bottom VERTEX
                # above the column, so probe a grid of the object's own underside too
                own = tree(o.name)
                for gx in range(1, grid + 1):
                    for gy in range(1, grid + 1):
                        x = lo.x + (hi.x - lo.x) * gx / (grid + 1)
                        y = lo.y + (hi.y - lo.y) * gy / (grid + 1)
                        hit, _n, _i, _d = own.ray_cast(Vector((x, y, zmin - 1e-3)), Vector((0, 0, 1)))
                        if hit is not None and hit.z <= band:
                            samples.append(hit)
                start_h = max(2 * tol, min(0.25 * height, 0.3))
                best_gap, best_obj = None, None
                for v in samples:
                    origin = Vector((v.x, v.y, zmin + start_h))
                    for n, (glo, ghi) in ((n, geo[n][2]) for n in geo if n != o.name):
                        if not (glo.x - 1e-4 <= v.x <= ghi.x + 1e-4 and glo.y - 1e-4 <= v.y <= ghi.y + 1e-4):
                            continue
                        if glo.z > origin.z:
                            continue
                        loc, _n, _i, _d = tree(n).ray_cast(origin, down)
                        if loc is None:
                            continue
                        gap = zmin - loc.z
                        if best_gap is None or gap < best_gap:
                            best_gap, best_obj = gap, n
                if best_gap is None:
                    if zmin <= scene_min + tol:
                        continue  # the ground itself / the lowest support
                    issues.append({"frame": f, "object": o.name, "gap_m": None,
                                   "detail": "nothing below"})
                elif best_gap > tol:
                    issues.append({"frame": f, "object": o.name, "gap_m": round(best_gap, 4),
                                   "support": best_obj})
    finally:
        s.frame_set(keep)
    return issues


# ------------------------------------------------------------------ 3. interpenetration
def _plane(verts, tri):
    a, b, c = (verts[i] for i in tri)
    n = (b - a).cross(c - a)
    if n.length < 1e-12:
        return None, None
    n.normalize()
    return n, a


def _straddle(verts, tri, n, p):
    """How far a triangle reaches through a plane: min of its extents on the two sides."""
    ds = [(verts[i] - p).dot(n) for i in tri]
    return max(0.0, min(max(ds), -min(ds)))


def _pair_depth(ga, gb, pairs, cap=4000):
    va, ta, _ = ga
    vb, tb, _ = gb
    best = 0.0
    step = max(1, len(pairs) // cap)
    for ia, ib in pairs[::step]:
        na, pa = _plane(va, ta[ia])
        nb, pb = _plane(vb, tb[ib])
        if na is None or nb is None:
            continue
        d = min(_straddle(va, ta[ia], nb, pb), _straddle(vb, tb[ib], na, pa))
        if d > best:
            best = d
    return best


def interpenetration(scene=None, frames=None, pairs=None, tol=0.01, every=6, objects=None,
                     only_in_view=True, allow_pairs=()):
    """Flag distinct visible meshes that penetrate each other by more than `tol` (metres).

    pairs: optional list of (name_a, name_b) to test ONLY those pairs; otherwise all pairs.
    allow_pairs: (name_a, name_b) pairs whose contact is intended (never flagged).
    Also allowed: q_contact_ok tags (True or a list of names) and parts inside a q_arrive window.
    BVH overlap is the broad phase; depth = how far a triangle pokes through the other's plane
    (min of both directions), so resting contact and coplanar faces measure 0.
    """
    s = _scene(scene)
    keep = s.frame_current
    issues = []
    only = {tuple(sorted(p)) for p in pairs} if pairs else None
    allowed = {tuple(p) for p in allow_pairs}
    try:
        for f in _frames(s, frames, every):
            s.frame_set(f)
            deps = _deps(s)
            objs = [o for o in (objects or _mesh_objects(s)) if _render_visible(o)]
            geo, trees = {}, {}
            for o in objs:
                g = _world_tris(o, deps)
                if g:
                    geo[o.name] = g
            names = sorted(n for n in geo if not only_in_view or _in_view(s, *geo[n][2]))
            for i, an in enumerate(names):
                for bn in names[i + 1:]:
                    if only is not None and tuple(sorted((an, bn))) not in only:
                        continue
                    a, b = s.objects[an], s.objects[bn]
                    if _contact_ok(a, b, allowed):
                        continue
                    if _in_window(a, f) or _in_window(b, f):
                        continue
                    (la, ha), (lb, hb) = geo[an][2], geo[bn][2]
                    if any(ha[k] + tol < lb[k] or hb[k] + tol < la[k] for k in range(3)):
                        continue
                    for nm in (an, bn):
                        if nm not in trees:
                            trees[nm] = BVHTree.FromPolygons(geo[nm][0], geo[nm][1], all_triangles=True)
                    ov = trees[an].overlap(trees[bn])
                    if not ov:
                        continue
                    depth = _pair_depth(geo[an], geo[bn], ov)
                    if depth > tol:
                        issues.append({"frame": f, "a": an, "b": bn, "depth_m": round(depth, 4),
                                       "tri_pairs": len(ov)})
    finally:
        s.frame_set(keep)
    return issues


# ------------------------------------------------------------------ run_all
def run_all(scene=None, frames=None, every=6, min_dist=0.3, rays=77, float_tol=0.02,
            pen_tol=0.01, pairs=None, allow_pairs=(), report_path=None, verbose=True):
    """Run all three probes, write a JSON report and print PASS/FAIL with a per-frame summary."""
    s = _scene(scene)
    fr = _frames(s, frames, every)
    cam = camera_clearance(s, None, fr, rays=rays, min_dist=min_dist)
    flo = floating_objects(s, fr, tol=float_tol)
    pen = interpenetration(s, fr, pairs=pairs, tol=pen_tol, allow_pairs=allow_pairs)
    per_frame = {}
    for e in cam:
        per_frame.setdefault(e["frame"], []).append(f"camera {e['kind']} ({e['nearest_obj']} {e['nearest_m']} m)")
    for e in flo:
        per_frame.setdefault(e["frame"], []).append(f"floating {e['object']} gap {e['gap_m']}")
    for e in pen:
        per_frame.setdefault(e["frame"], []).append(f"interpenetration {e['a']}<->{e['b']} {e['depth_m']} m")
    summary = {
        "camera_issue_frames": sorted({e["frame"] for e in cam}),
        "floating_objects": sorted({e["object"] for e in flo}),
        "interpenetrating_pairs": sorted({f"{e['a']}<->{e['b']}" for e in pen}),
    }
    report = {
        "scene": s.name, "frames_sampled": fr, "settings": {
            "every": every, "min_dist": min_dist, "rays": rays, "float_tol": float_tol,
            "pen_tol": pen_tol},
        "pass": not (cam or flo or pen), "summary": summary,
        "camera_clearance": cam, "floating": flo, "interpenetration": pen,
        "per_frame": {str(k): v for k, v in sorted(per_frame.items())},
    }
    if report_path:
        os.makedirs(os.path.dirname(os.path.abspath(report_path)), exist_ok=True)
        with open(report_path, "w") as fh:
            json.dump(report, fh, indent=2)
    if verbose:
        print(f"PROBE {s.name}: {'PASS' if report['pass'] else 'FAIL'} "
              f"({len(fr)} frames: camera {len(cam)}, floating {len(flo)}, interpenetration {len(pen)})")
        for k, v in sorted(per_frame.items()):
            print(f"  f{k}: " + "; ".join(v[:6]) + (" ..." if len(v) > 6 else ""))
    return report


# ------------------------------------------------------------------ selftest
def _reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.cameras, bpy.data.actions):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)
    return bpy.context.scene


def _box(name, center, size):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = center
    return o


def _cam(loc, look):
    s = bpy.context.scene
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    s.camera = c
    return c


def _clean_scene():
    s = _reset()
    s.frame_start, s.frame_end = 1, 24
    g = _box("ground", (0, 0, -0.05), (20, 20, 0.1))
    g["q_ground"] = True
    _box("cube_rest", (0, 0, 0.5), (1, 1, 1))
    _box("cube_touch", (1.0, 0, 0.4), (1, 1, 0.8))            # face contact, side by side
    _box("cube_stack", (0, 0, 1.25), (0.5, 0.5, 0.5))         # stacked on cube_rest
    bird = _box("bird", (-2, 1, 3), (0.3, 0.2, 0.1))
    bird["q_airborne"] = True
    a = _box("leg", (-2, -1, 0.5), (0.2, 0.2, 1.0))
    t = _box("tube", (-2, -1, 0.15), (0.8, 0.8, 0.3))
    t["q_contact_ok"] = ["leg"]                               # legs sunk into a soft tube
    a["q_contact_ok"] = ["tube", "ground"]
    _box("wall", (0, 4, 1.5), (6, 0.5, 3))
    _box("column", (2.5, -1.0, 0.5), (0.3, 0.3, 1.0))
    _box("slab_on_column", (2.5, -1.0, 1.05), (1.2, 1.2, 0.1))  # wide part on a narrow support
    _box("stack_base", (-3.0, 1.5, 0.25), (0.5, 0.5, 0.5))
    _box("stack_top", (-3.0, 1.5, 0.75), (0.5, 0.5, 0.5))      # equal-footprint stack
    _cam((0, -9, 2.5), (0, 0, 0.8))
    return s


def _bad_scene():
    s = _clean_scene()
    _box("floater", (2.6, 1.5, 1.5), (0.5, 0.5, 0.5))           # 1.25 m above the ground
    _box("boxA", (-1.0, 2.0, 0.5), (1, 1, 1))
    _box("boxB", (-0.4, 2.3, 0.6), (1, 1, 1.2))                 # 0.4 m into boxA
    c = s.camera
    good = c.location.copy()
    for f in (1, 12, 14, 24):
        c.location = good
        c.keyframe_insert("location", frame=f)
    c.location = (0, 4.0, 1.5)                                  # inside the 0.5 m wall
    c.keyframe_insert("location", frame=13)
    ad = c.animation_data
    if ad and ad.action:
        from bpy_extras import anim_utils
        bag = anim_utils.animdata_get_channelbag_for_assigned_slot(ad)
        for fc in (bag.fcurves if bag else []):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
    return s


def selftest(outdir=None):
    outdir = outdir or os.path.join(os.path.dirname(os.path.abspath(__file__)), "_selftest")
    os.makedirs(outdir, exist_ok=True)
    ok = True
    s = _clean_scene()
    r = run_all(s, report_path=os.path.join(outdir, "probe_clean.json"))
    t1 = r["pass"]
    print(f"[probe selftest] clean scene (contact, stacking, airborne + contact_ok tags) passes: "
          f"{'PASS' if t1 else 'FAIL'}")
    ok &= t1
    s = _bad_scene()
    r = run_all(s, report_path=os.path.join(outdir, "probe_bad.json"))
    sm = r["summary"]
    t2 = sm["floating_objects"] == ["floater"]
    t3 = sm["interpenetrating_pairs"] == ["boxA<->boxB"]
    t4 = sm["camera_issue_frames"] == [13] and r["camera_clearance"][0]["kind"] == "inside_mesh"
    print(f"[probe selftest] floating cube flagged (only): {'PASS' if t2 else 'FAIL'} {sm['floating_objects']}")
    print(f"[probe selftest] interpenetrating boxes flagged (only): {'PASS' if t3 else 'FAIL'} {sm['interpenetrating_pairs']}")
    print(f"[probe selftest] camera inside wall at f13 flagged (only): {'PASS' if t4 else 'FAIL'} {sm['camera_issue_frames']}")
    ok &= t2 and t3 and t4
    # too_close (not inside): camera 0.15 m from a wall face, looking away
    s = _clean_scene()
    s.camera.location = (0, 3.6, 1.5)
    r = camera_clearance(s, frames=[1], min_dist=0.3)
    t5 = len(r) == 1 and r[0]["kind"] == "too_close" and r[0]["nearest_obj"] == "wall"
    print(f"[probe selftest] camera 0.15 m from wall flagged too_close: {'PASS' if t5 else 'FAIL'}")
    ok &= t5
    # allow_pairs: the overlapping boxes pass when their contact is declared intended
    s = _bad_scene()
    pen = interpenetration(s, frames=[1], allow_pairs=[("boxB", "boxA")])
    t6 = pen == []
    print(f"[probe selftest] allow_pairs exempts boxA<->boxB: {'PASS' if t6 else 'FAIL'}")
    ok &= t6
    # ortho camera whose near plane slices the wall away from the lens centre
    s = _clean_scene()
    c = s.camera
    c.data.type = "ORTHO"
    c.data.ortho_scale = 6.0
    c.location = (3.3, 3.6, 1.5)  # lens centre 0.34 m past the wall end; frame overlaps the wall
    c.rotation_euler = (Vector((0, 1, 0))).to_track_quat("-Z", "Y").to_euler()
    bpy.data.objects["wall"].location.x = 0.0
    r = camera_clearance(s, frames=[1], min_dist=0.3)
    t7 = len(r) == 1 and r[0]["nearest_obj"] == "wall"
    print(f"[probe selftest] ortho near plane slicing the wall flagged: {'PASS' if t7 else 'FAIL'} {r}")
    ok &= t7
    # v5 audit: tags on a model-root EMPTY (assetlib.append_model + arrive helpers) cover its parts
    s = _bad_scene()
    fl = bpy.data.objects["floater"]
    root = bpy.data.objects.new("model_root", None)
    s.collection.objects.link(root)
    fl.parent = root
    root["q_arrive"] = [1, 30]
    t8a = floating_objects(s, frames=[1]) == []
    del root["q_arrive"]
    t8b = [e["object"] for e in floating_objects(s, frames=[1])] == ["floater"]
    root["q_contact_ok"] = ["boxB"]
    bpy.data.objects["boxA"].parent = root
    t8c = interpenetration(s, frames=[1]) == []
    t8 = t8a and t8b and t8c
    print(f"[probe selftest] q_arrive / q_contact_ok on a parent root cover its parts: "
          f"{'PASS' if t8 else 'FAIL'} (window {t8a}, still flags {t8b}, contact {t8c})")
    ok &= t8
    # v5 audit: parts of one library model (root tagged "assetlib") are judged together by the lowest part
    s = _clean_scene()
    root = bpy.data.objects.new("lib_model", None)
    s.collection.objects.link(root)
    root["assetlib"] = "potted_plant_02"
    pot = _box("lib_pot", (2.0, 1.0, 0.15), (0.3, 0.3, 0.3))
    leaves = _box("lib_leaves", (2.0, 1.0, 0.75), (0.5, 0.5, 0.4))   # hovers 0.25 m above its pot top
    pot.parent = root
    leaves.parent = root
    t9a = floating_objects(s, frames=[1]) == []
    root.location.z = 0.5
    s.frame_set(1)
    t9b = [e["object"] for e in floating_objects(s, frames=[1])] == ["lib_pot"]
    t9 = t9a and t9b
    print(f"[probe selftest] library-model parts judged by the lowest part: {'PASS' if t9 else 'FAIL'} "
          f"(sitting {t9a}, raised model flagged {t9b})")
    ok &= t9
    print(f"PROBE SELFTEST: {'PASS' if ok else 'FAIL'}")
    return ok


def _cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--selftest" in argv:
        sys.exit(0 if selftest() else 1)
    if "--report" in argv:
        path = argv[argv.index("--report") + 1]
        every = int(argv[argv.index("--every") + 1]) if "--every" in argv else 6
        md = float(argv[argv.index("--min-dist") + 1]) if "--min-dist" in argv else 0.3
        rep = run_all(None, every=every, min_dist=md, report_path=path)
        sys.exit(0 if rep["pass"] else 1)


if __name__ == "__main__":
    _cli()
