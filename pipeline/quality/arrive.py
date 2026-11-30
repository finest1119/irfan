"""Quality v5, method 2: nothing pops in, because every part ARRIVES by a visible process.

Blender 5.3 (bpy only). Works headless on macOS and Windows, in EEVEE and Cycles.

    import sys; sys.path.insert(0, "<repo>/pipeline/quality")
    import arrive
    arrive.grow_along(wall, 10, 36, axis="Z")            # wall rises out of its footing
    arrive.sweep_build(bars, "RING", 20, stagger=3)     # cage sweeps around a ring
    arrive.spray_on(slab, 24, 36, direction=(1, 0, 0))   # shotcrete coat accumulates
    arrive.fill_from_lowest(water, 30, 40)              # water rises from the lowest point
    arrive.drop_ballistic(crate, (-3, 0, 7), None, 8)   # g = 9.81 arc, settle + bounce
    arrive.unfold(flap, hinge_point, hinge_axis, 12, 18)
    arrive.slide_in(plank, 36, 20, direction=(1, 0, 0)) # from off-screen, decelerates
    arrive.place_by_hand(block, hand, 50, 30)
    report = arrive.check_pops(scene, 1, 96, report_path="pops.json")

Set the final render resolution and camera BEFORE calling helpers: off-screen origins
(slide_in, place_by_hand) are solved against the camera frame at the start frame.

Rules every helper follows:
- No hide_render / hide_viewport toggles and no 0->1 scale jumps inside one frame.
- Motion is keyframed on F-curves with easing (native Penner interpolation for two-key moves,
  per-frame baked keys where the motion is physical: ballistic, hinge about a pivot, hand carry).
- Reveals change the EVALUATED geometry (geometry-nodes clamp), so shadows, ray casts, the probe
  and check_pops all see the same thing the renderer does, in both engines.
- Each helper stamps obj["q_arrive"] = [f0, f1, ...] (its arrival window) and obj["q_reveal"]
  (0..1 progress). probe.py treats a part as airborne/contact-ok only inside that window.

CLI:
    Blender -b --factory-startup --python pipeline/quality/arrive.py -- --selftest
    Blender -b scene.blend --python pipeline/quality/arrive.py -- --check-pops out.json [--start N --end M]
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

G = 9.81
CLIP_GROUP = "Q_Clip_v2"
MIST_GROUP = "Q_SprayMist"


# ------------------------------------------------------------------ small utilities
def _scene(scene=None):
    return scene or bpy.context.scene


def _sync(scene=None):
    """Make matrix_world current for objects placed by Python since the last evaluation."""
    s = _scene(scene)
    try:
        s.view_layers[0].update()
    except Exception:
        bpy.context.view_layer.update()
    return s


def _fps(scene=None):
    s = _scene(scene)
    return s.render.fps / (s.render.fps_base or 1.0)


def _deps(scene=None):
    s = _scene(scene)
    if s == bpy.context.scene:
        return bpy.context.evaluated_depsgraph_get()
    dg = s.view_layers[0].depsgraph
    dg.update()
    return dg


def _fcurves(idblock):
    """All F-curves of an ID (Blender 5.x layered actions, with a legacy fallback)."""
    ad = getattr(idblock, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    try:
        from bpy_extras import anim_utils
        bag = anim_utils.animdata_get_channelbag_for_assigned_slot(ad)
        if bag is not None:
            return list(bag.fcurves)
    except Exception:
        pass
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out += list(bag.fcurves)
    return out


def _fcurve(idblock, path, index=0):
    for fc in _fcurves(idblock):
        if fc.data_path == path and fc.array_index == index:
            return fc
    return None


def _set_interp(idblock, path, frames, interp="CUBIC", easing="EASE_IN_OUT", back=None):
    """Set Penner interpolation on the keys at `frames` for every channel of `path`."""
    want = {round(f, 3) for f in frames}
    for fc in _fcurves(idblock):
        if fc.data_path != path:
            continue
        for k in fc.keyframe_points:
            if round(k.co.x, 3) in want:
                k.interpolation = interp
                k.easing = easing
                if back is not None:
                    k.back = back
        fc.update()


def _key(idblock, path, frame, interp="LINEAR", easing="AUTO", index=-1):
    idblock.keyframe_insert(data_path=path, frame=frame, index=index)
    _set_interp(idblock, path, [frame], interp, easing)


def _stamp(obj, f0, f1, kind):
    """Record the arrival window (probe.py reads it) and the kind of process."""
    win = list(obj.get("q_arrive", []))
    win += [int(math.floor(f0)), int(math.ceil(f1))]
    obj["q_arrive"] = win
    kinds = [k for k in str(obj.get("q_arrive_kind", "")).split(",") if k]
    if kind not in kinds:
        kinds.append(kind)
    obj["q_arrive_kind"] = ",".join(kinds)


def _key_reveal(obj, f0, f1, interp="CUBIC", easing="EASE_IN_OUT"):
    obj["q_reveal"] = 0.0
    obj.keyframe_insert('["q_reveal"]', frame=f0)
    obj["q_reveal"] = 1.0
    obj.keyframe_insert('["q_reveal"]', frame=f1)
    _set_interp(obj, '["q_reveal"]', [f0], interp, easing)


def ease(t, kind="in_out", overshoot=0.0):
    """Scalar easing 0..1 -> 0..1 for baked motion. kind: linear|in|out|in_out|out_back."""
    t = min(1.0, max(0.0, t))
    if kind == "linear":
        return t
    if kind == "in":
        return t * t * t
    if kind == "out":
        return 1 - (1 - t) ** 3
    if kind == "out_back":
        # ease-out with a small overshoot; overshoot ~ fraction past the target (0.05 = 5 %)
        c1 = 1.70158 * (overshoot / 0.1) if overshoot > 0 else 0.0
        c3 = c1 + 1
        return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
    return 3 * t * t - 2 * t * t * t  # in_out (smoothstep)


def _axis_vec(axis):
    if isinstance(axis, str):
        a = axis.upper().strip()
        sign = -1.0 if a.startswith("-") else 1.0
        base = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[a.lstrip("+-")]
        return Vector(base) * sign
    return Vector(axis).normalized()


def _eval_local_verts(obj, scene=None):
    """Evaluated vertex positions in object space (other modifiers applied)."""
    deps = _deps(scene)
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    pts = [v.co.copy() for v in me.vertices]
    ev.to_mesh_clear()
    if not pts:
        pts = [Vector(c) for c in obj.bound_box]
    return pts


def world_bbox(obj, scene=None, deps=None):
    """World-space AABB (min, max) of the evaluated object."""
    deps = deps or _deps(scene)
    ev = obj.evaluated_get(deps)
    mw = ev.matrix_world
    pts = [mw @ Vector(c) for c in ev.bound_box]
    if obj.type == "EMPTY" and obj.children:
        # assetlib.append_model() roots are empties: use the union of their mesh descendants
        # (v5 audit fix: slide_in/_offscreen_distance treated a whole model as a point).
        kids = [k.evaluated_get(deps) for k in obj.children_recursive if k.type == "MESH"]
        if kids:
            pts = [k.matrix_world @ Vector(c) for k in kids for c in k.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def _size(obj, scene=None):
    lo, hi = world_bbox(obj, scene)
    return max((hi - lo).length, 1e-3)


def _in_view(scene, cam, lo, hi, margin=0.02):
    """True if the world AABB overlaps the camera frame (approximate, corner projection)."""
    if cam is None:
        return True
    from bpy_extras.object_utils import world_to_camera_view
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    cam_loc = cam.matrix_world.translation
    if all(lo[i] - 1e-6 <= cam_loc[i] <= hi[i] + 1e-6 for i in range(3)):
        return True
    us, vs, front = [], [], False
    for c in corners + [(lo + hi) * 0.5]:
        u, v, d = world_to_camera_view(scene, cam, c)
        if d > 0:
            front = True
            us.append(u)
            vs.append(v)
    if not front:
        return False
    return not (max(us) < -margin or min(us) > 1 + margin or max(vs) < -margin or min(vs) > 1 + margin)


def _offscreen_distance(obj, direction, frame, scene=None, max_dist=60.0):
    """How far along `direction` the object must start so it is fully outside the camera frame."""
    s = _scene(scene)
    cam = s.camera
    lo, hi = world_bbox(obj, s)
    size = max((hi - lo).length, 0.1)
    if cam is None:
        return 3.0 * size
    keep = s.frame_current
    s.frame_set(int(frame))
    d = 0.0
    step = max(0.25 * size, 0.1)
    try:
        while d < max_dist:
            d += step
            off = direction * d
            if not _in_view(s, cam, lo + off, hi + off, margin=0.05):
                return d + 0.5 * size
    finally:
        s.frame_set(keep)
    return max_dist


# ------------------------------------------------------------------ geometry-nodes clip group
def _clip_group():
    """GN group: p' = p - axis * max(0, dot(p, axis) - cut). Closed solid that grows along axis.
    While cut < Start (before the reveal begins) the geometry is deleted, so no collapsed sheet
    or end cap sits in view before the arrival."""
    ng = bpy.data.node_groups.get(CLIP_GROUP)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(CLIP_GROUP, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_axis = ng.interface.new_socket("Axis", in_out="INPUT", socket_type="NodeSocketVector")
    s_cut = ng.interface.new_socket("Cut", in_out="INPUT", socket_type="NodeSocketFloat")
    s_start = ng.interface.new_socket("Start", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    s_axis.default_value = (0, 0, 1)
    s_cut.default_value = 1e9
    s_start.default_value = -1e9
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput")
    go = N.new("NodeGroupOutput")
    pos = N.new("GeometryNodeInputPosition")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
    mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = 0.0
    scl = N.new("ShaderNodeVectorMath"); scl.operation = "SCALE"
    vsub = N.new("ShaderNodeVectorMath"); vsub.operation = "SUBTRACT"
    setp = N.new("GeometryNodeSetPosition")
    cmp = N.new("FunctionNodeCompare")
    cmp.data_type = "FLOAT"
    cmp.operation = "LESS_THAN"
    dele = N.new("GeometryNodeDeleteGeometry")
    L.new(gi.outputs["Cut"], cmp.inputs[0])
    L.new(gi.outputs["Start"], cmp.inputs[1])
    L.new(gi.outputs["Geometry"], dele.inputs["Geometry"])
    L.new(cmp.outputs["Result"], dele.inputs["Selection"])
    L.new(pos.outputs["Position"], dot.inputs[0])
    L.new(gi.outputs["Axis"], dot.inputs[1])
    L.new(dot.outputs["Value"], sub.inputs[0])
    L.new(gi.outputs["Cut"], sub.inputs[1])
    L.new(sub.outputs["Value"], mx.inputs[0])
    L.new(gi.outputs["Axis"], scl.inputs[0])
    L.new(mx.outputs["Value"], scl.inputs["Scale"])
    L.new(pos.outputs["Position"], vsub.inputs[0])
    L.new(scl.outputs["Vector"], vsub.inputs[1])
    L.new(dele.outputs["Geometry"], setp.inputs["Geometry"])
    L.new(vsub.outputs["Vector"], setp.inputs["Position"])
    L.new(setp.outputs["Geometry"], go.inputs["Geometry"])
    return ng


def _socket_id(ng, name):
    for it in ng.interface.items_tree:
        if getattr(it, "in_out", None) == "INPUT" and it.name == name:
            return it.identifier
    raise KeyError(name)


def _mod_set(mod, sid, value):
    """Set a geometry-nodes modifier input; returns the data path (relative to the object)
    for keyframing. Blender 5.3: mod.properties.inputs.<id>.value; older: mod[<id>]."""
    props = getattr(mod, "properties", None)
    inputs = getattr(props, "inputs", None) if props is not None else None
    if inputs is not None and hasattr(inputs, sid):
        it = getattr(inputs, sid)
        it.value = value
        return f'modifiers["{mod.name}"].properties.inputs.{sid}.value'
    mod[sid] = value
    return f'modifiers["{mod.name}"]["{sid}"]'


# ------------------------------------------------------------------ 1. grow_along
def grow_along(obj, start_frame, duration, axis="Z", space="LOCAL", reverse=False,
               interp="SINE", easing="EASE_IN_OUT", scene=None, kind="grow"):
    """Reveal `obj` along an axis: it grows out of its base like a wall being poured or an
    extrusion leaving a die. Geometry-nodes clamp (closed solid, real shadows, EEVEE + Cycles).

    axis: 'X'/'-Z'/... or a vector. space: 'LOCAL' (object axes) or 'WORLD' (e.g. world up).
    reverse: grow from the max end instead of the min end.
    Default SINE in-out peaks at ~1.6x the mean speed; keep duration >= ~8 frames per part
    (shorter reads as a pop and check_pops will flag it).
    Returns the modifier.
    """
    if obj.type != "MESH":
        raise TypeError(f"grow_along needs a mesh object, got {obj.type} ({obj.name})")
    s = _sync(scene)
    a = _axis_vec(axis)
    if space.upper() == "WORLD":
        a = (obj.matrix_world.to_3x3().transposed() @ a).normalized()
    if reverse:
        a = -a
    pts = _eval_local_verts(obj, s)
    dots = [p.dot(a) for p in pts]
    lo, hi = min(dots), max(dots)
    pad = 1e-3 * max(hi - lo, 1e-3) + 1e-5
    ng = _clip_group()
    name = CLIP_GROUP
    i = 1
    while name in obj.modifiers:
        i += 1
        name = f"{CLIP_GROUP}.{i}"
    mod = obj.modifiers.new(name, "NODES")
    mod.node_group = ng
    ida, idc = _socket_id(ng, "Axis"), _socket_id(ng, "Cut")
    _mod_set(mod, ida, (a.x, a.y, a.z))
    _mod_set(mod, _socket_id(ng, "Start"), lo)
    f0, f1 = float(start_frame), float(start_frame + max(1, duration))
    path = _mod_set(mod, idc, lo - pad)
    obj.keyframe_insert(path, frame=f0)
    _mod_set(mod, idc, hi + pad)
    obj.keyframe_insert(path, frame=f1)
    _set_interp(obj, path, [f0], interp, easing)
    _key_reveal(obj, f0, f1, interp, easing)
    _stamp(obj, f0, f1, kind)
    s.frame_set(s.frame_current)
    return mod


# ------------------------------------------------------------------ 4. fill_from_lowest
def fill_from_lowest(water_obj, start_frame, duration, up=(0, 0, 1), interp="SINE",
                     easing="EASE_IN_OUT", scene=None):
    """Liquid rises (and, over a sloped or stepped floor, spreads) from its lowest point.

    Model `water_obj` as the FULL liquid volume (inset ~2 mm from the vessel to avoid
    z-fighting). A world-space level plane rises through it; anything above the level collapses
    onto the level, so the surface stays flat and only the low parts are wet first.
    """
    return grow_along(water_obj, start_frame, duration, axis=up, space="WORLD",
                      interp=interp, easing=easing, scene=scene, kind="fill")


# ------------------------------------------------------------------ 2. sweep_build
def _curve_points(curve_obj, scene=None):
    deps = _deps(scene)
    ev = curve_obj.evaluated_get(deps)
    me = ev.to_mesh()
    mw = ev.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    # walk edges to keep order (curves are evaluated as edge chains)
    order = list(range(len(pts)))
    if me.edges:
        nbr = {i: [] for i in range(len(pts))}
        for e in me.edges:
            a, b = e.vertices
            nbr[a].append(b)
            nbr[b].append(a)
        startv = next((i for i in nbr if len(nbr[i]) == 1), 0)
        order, seen, cur = [], set(), startv
        while cur is not None and cur not in seen:
            order.append(cur)
            seen.add(cur)
            nxt = [n for n in nbr[cur] if n not in seen]
            cur = nxt[0] if nxt else None
    ev.to_mesh_clear()
    return [pts[i] for i in order]


def _param_on_polyline(p, poly):
    best, best_d, acc = 0.0, 1e18, 0.0
    for a, b in zip(poly, poly[1:]):
        ab = b - a
        L2 = max(ab.length_squared, 1e-12)
        t = max(0.0, min(1.0, (p - a).dot(ab) / L2))
        d = (a + ab * t - p).length
        if d < best_d:
            best_d, best = d, acc + t * math.sqrt(L2)
        acc += math.sqrt(L2)
    return best


def _part_center(o, scene):
    lo, hi = world_bbox(o, scene)
    return (lo + hi) * 0.5


def sweep_build(objs, path_or_axis, start_frame, stagger=3, part_duration=10, mode="grow",
                up=(0, 0, 1), ring_start_angle=None, clockwise=False, scene=None, **opts):
    """Parts arrive one after another in order along a path (a cage sweeping around a ring,
    planks marching along a deck).

    path_or_axis: a Curve/Mesh object (order by arc length), a 3-vector (order by projection),
    or "RING" / ("RING", center) (order by angle around `up`).
    mode: 'grow' (each part grows along its longest axis, bottom-up if vertical, else in the
    sweep direction), 'drop' (each part drops in on a ballistic arc) or 'slide'.
    Returns [(obj, start_frame_of_that_part), ...].
    """
    s = _sync(scene)
    objs = list(objs)
    if not objs:
        return []
    upv = Vector(up).normalized()
    centers = {o.name: _part_center(o, s) for o in objs}
    tangent = {}
    if isinstance(path_or_axis, bpy.types.Object):
        poly = _curve_points(path_or_axis, s)
        keyf = {o.name: _param_on_polyline(centers[o.name], poly) for o in objs}
        for o in objs:
            u = keyf[o.name]
            p1 = _closest_at(poly, u + 0.05)
            p0 = _closest_at(poly, u - 0.05)
            tangent[o.name] = (p1 - p0).normalized() if (p1 - p0).length > 1e-9 else Vector((1, 0, 0))
    elif (isinstance(path_or_axis, str) and path_or_axis.upper() == "RING") or (
            isinstance(path_or_axis, (tuple, list)) and path_or_axis and path_or_axis[0] == "RING"):
        if isinstance(path_or_axis, (tuple, list)) and len(path_or_axis) > 1:
            c = Vector(path_or_axis[1])
        else:
            c = sum((centers[o.name] for o in objs), Vector()) / len(objs)
        ref = (Vector((1, 0, 0)) - upv * upv.x)
        if ref.length < 1e-6:
            ref = Vector((0, 1, 0))
        ref.normalize()
        ref2 = upv.cross(ref)
        a0 = ring_start_angle
        if a0 is None and s.camera is not None:
            # start the sweep at the side nearest the camera so the viewer sees it begin
            v = s.camera.matrix_world.translation - c
            a0 = math.atan2(v.dot(ref2), v.dot(ref))
        a0 = a0 or 0.0
        sign = -1.0 if clockwise else 1.0
        keyf = {}
        for o in objs:
            v = centers[o.name] - c
            ang = math.atan2(v.dot(ref2), v.dot(ref))
            keyf[o.name] = ((ang - a0) * sign) % (2 * math.pi)
            radial = (v - upv * v.dot(upv))
            tangent[o.name] = (upv.cross(radial) * sign).normalized() if radial.length > 1e-9 else ref
    else:
        ax = Vector(path_or_axis).normalized()
        keyf = {o.name: centers[o.name].dot(ax) for o in objs}
        for o in objs:
            tangent[o.name] = ax
    ordered = sorted(objs, key=lambda o: keyf[o.name])
    out = []
    for i, o in enumerate(ordered):
        f0 = start_frame + i * stagger
        if mode == "grow":
            mw3 = o.matrix_world.to_3x3()
            axes = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
            lens = [(mw3 @ ax).length * ld for ax, ld in zip(axes, _local_dims(o))]
            k = max(range(3), key=lambda j: lens[j])
            axw = (mw3 @ axes[k]).normalized()
            if abs(axw.dot(upv)) > 0.5:
                axw = upv.copy()  # vertical parts grow upward from their base
            elif axw.dot(tangent[o.name]) < 0:
                axw = -axw  # horizontal parts grow in the sweep direction
            grow_along(o, f0, part_duration, axis=axw, space="WORLD", scene=s, kind="sweep")
        elif mode == "drop":
            target = o.matrix_world.translation.copy()
            back = tangent[o.name] * opts.get("drop_back", 0.6)
            h = opts.get("drop_height")
            if h is None:  # start above the top of the frame, never hanging in view
                h = _offscreen_distance(o, upv, f0, s)
            src = target + upv * h - back
            drop_ballistic(o, src, target, f0, duration=opts.get("drop_frames"), scene=s,
                           bounce=opts.get("bounce", 0.2))
        elif mode == "slide":
            slide_in(o, f0, part_duration, direction=-tangent[o.name], scene=s)
        else:
            raise ValueError(f"unknown sweep mode {mode}")
        out.append((o, f0))
    return out


def _closest_at(poly, u):
    acc = 0.0
    u = max(0.0, u)
    for a, b in zip(poly, poly[1:]):
        L = (b - a).length
        if acc + L >= u:
            t = (u - acc) / max(L, 1e-12)
            return a + (b - a) * t
        acc += L
    return poly[-1].copy()


def _local_dims(o):
    pts = [Vector(c) for c in o.bound_box]
    return [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]


# ------------------------------------------------------------------ 3. spray_on
def _coat_material(base, obj, direction_local, lo, hi, coat, noise_scale, soft):
    m = base.copy() if base else bpy.data.materials.new(f"{obj.name}_base")
    m.name = f"{(base.name if base else 'base')}.coat.{obj.name}"
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    out = next((n for n in N if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output),
               None) or next((n for n in N if n.bl_idname == "ShaderNodeOutputMaterial"), None)
    if out is None:
        out = N.new("ShaderNodeOutputMaterial")
    surf_in = out.inputs["Surface"]
    base_sock = surf_in.links[0].from_socket if surf_in.links else None
    if base_sock is None:
        b = N.new("ShaderNodeBsdfPrincipled")
        base_sock = b.outputs[0]
    cb = N.new("ShaderNodeBsdfPrincipled"); cb.label = "coat"
    cb.inputs["Base Color"].default_value = tuple(coat.get("color", (0.55, 0.54, 0.52))) + (1.0,)
    cb.inputs["Roughness"].default_value = coat.get("roughness", 0.9)
    cb.inputs["Metallic"].default_value = coat.get("metallic", 0.0)
    tc = N.new("ShaderNodeTexCoord")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = tuple(direction_local)
    L.new(tc.outputs["Object"], dot.inputs[0])
    grad = N.new("ShaderNodeMapRange")
    grad.inputs["From Min"].default_value = lo
    grad.inputs["From Max"].default_value = hi
    L.new(dot.outputs["Value"], grad.inputs["Value"])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = noise_scale
    nz.inputs["Detail"].default_value = 6.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    fg = N.new("ShaderNodeMath"); fg.operation = "MULTIPLY"; fg.inputs[1].default_value = 0.7
    L.new(grad.outputs["Result"], fg.inputs[0])
    field = N.new("ShaderNodeMath"); field.operation = "MULTIPLY_ADD"
    L.new(nz.outputs["Factor"], field.inputs[0])
    field.inputs[1].default_value = 0.3
    L.new(fg.outputs["Value"], field.inputs[2])
    att = N.new("ShaderNodeAttribute"); att.attribute_type = "OBJECT"; att.attribute_name = "q_coat"
    thr = N.new("ShaderNodeMath"); thr.operation = "MULTIPLY"; thr.inputs[1].default_value = 1.0 + soft
    L.new(att.outputs["Fac"], thr.inputs[0])
    diff = N.new("ShaderNodeMath"); diff.operation = "SUBTRACT"
    L.new(thr.outputs["Value"], diff.inputs[0])
    L.new(field.outputs["Value"], diff.inputs[1])
    mask = N.new("ShaderNodeMath"); mask.operation = "DIVIDE"; mask.use_clamp = True
    mask.inputs[1].default_value = max(soft, 1e-4)
    L.new(diff.outputs["Value"], mask.inputs[0])
    mix = N.new("ShaderNodeMixShader")
    L.new(mask.outputs["Value"], mix.inputs["Fac"])
    L.new(base_sock, mix.inputs[1])
    L.new(cb.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], surf_in)
    return m


def _mist_group():
    ng = bpy.data.node_groups.get(MIST_GROUP)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(MIST_GROUP, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    sd = ng.interface.new_socket("Seed", in_out="INPUT", socket_type="NodeSocketInt")
    sr = ng.interface.new_socket("Radius", in_out="INPUT", socket_type="NodeSocketFloat")
    sl = ng.interface.new_socket("Length", in_out="INPUT", socket_type="NodeSocketFloat")
    sm = ng.interface.new_socket("Material", in_out="INPUT", socket_type="NodeSocketMaterial")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    sd.default_value, sr.default_value, sl.default_value = 0, 0.25, 0.6
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    cone = N.new("GeometryNodeMeshCone")
    cone.inputs["Vertices"].default_value = 24
    cone.inputs["Radius Top"].default_value = 0.0
    L.new(gi.outputs["Radius"], cone.inputs["Radius Bottom"])
    L.new(gi.outputs["Length"], cone.inputs["Depth"])
    dist = N.new("GeometryNodeDistributePointsOnFaces")
    dist.inputs["Density"].default_value = 900.0
    L.new(cone.outputs["Mesh"], dist.inputs["Mesh"])
    L.new(gi.outputs["Seed"], dist.inputs["Seed"])
    ico = N.new("GeometryNodeMeshIcoSphere")
    ico.inputs["Radius"].default_value = 0.006
    ico.inputs["Subdivisions"].default_value = 1
    inst = N.new("GeometryNodeInstanceOnPoints")
    L.new(dist.outputs["Points"], inst.inputs["Points"])
    L.new(ico.outputs["Mesh"], inst.inputs["Instance"])
    real = N.new("GeometryNodeRealizeInstances")
    L.new(inst.outputs["Instances"], real.inputs[0])
    setm = N.new("GeometryNodeSetMaterial")
    L.new(real.outputs[0], setm.inputs["Geometry"])
    L.new(gi.outputs["Material"], setm.inputs["Material"])
    L.new(setm.outputs["Geometry"], go.inputs["Geometry"])
    return ng


def spray_on(obj, start_frame, duration, direction=(1, 0, 0), coat=None, noise_scale=7.0,
             soft=0.08, mist=True, nozzle_side=None, standoff=0.45, scene=None):
    """A coat (shotcrete, paint, rust, frost) accumulates across `obj` as a speckled front that
    sweeps along `direction` (world), with an optional spray-mist stand-in riding the front.

    The surface material is copied per object (slot link set to OBJECT) and mixed base -> coat by
    an animated object property `q_coat` (0..1), read through an Attribute node (EEVEE + Cycles).
    coat: dict(color=(r,g,b), roughness, metallic). Returns the mist object (or None).
    """
    s = _sync(scene)
    coat = coat or {}
    d_world = Vector(direction).normalized()
    d_local = (obj.matrix_world.to_3x3().transposed() @ d_world).normalized()
    pts = _eval_local_verts(obj, s)
    dots = [p.dot(d_local) for p in pts]
    lo, hi = min(dots), max(dots)
    if not obj.material_slots:
        obj.data.materials.append(None)
    for slot in obj.material_slots:
        base = slot.material
        slot.link = "OBJECT"
        slot.material = _coat_material(base, obj, d_local, lo, hi, coat, noise_scale, soft)
    f0, f1 = float(start_frame), float(start_frame + max(2, duration))
    obj["q_coat"] = 0.0
    obj.keyframe_insert('["q_coat"]', frame=f0)
    obj["q_coat"] = 1.0
    obj.keyframe_insert('["q_coat"]', frame=f1)
    _set_interp(obj, '["q_coat"]', [f0], "SINE", "EASE_IN_OUT")
    _key_reveal(obj, f0, f1, "SINE", "EASE_IN_OUT")
    _stamp(obj, f0, f1, "spray")
    if not mist:
        return None
    # ---- mist stand-in: a cone of droplets that re-seeds every frame, riding the coat front
    wlo, whi = world_bbox(obj, s)
    center = (wlo + whi) * 0.5
    if nozzle_side is None:
        if s.camera is not None:
            v = s.camera.matrix_world.translation - center
        else:
            v = Vector((0, 0, 1))
        v = v - d_world * v.dot(d_world)
        nozzle_side = v.normalized() if v.length > 1e-6 else Vector((0, 0, 1))
    nz = Vector(nozzle_side).normalized()
    span_w = (obj.matrix_world.to_3x3() @ (d_local * (hi - lo))).length
    surf_off = max(abs((whi - wlo).dot(nz)) * 0.5, 0.0)
    me = bpy.data.meshes.new(f"{obj.name}_spray")
    mobj = bpy.data.objects.new(f"{obj.name}_spray", me)
    for c in obj.users_collection:
        c.objects.link(mobj)
    mm = bpy.data.materials.get("q_spray_mist") or bpy.data.materials.new("q_spray_mist")
    p = next((n for n in mm.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if p:
        p.inputs["Base Color"].default_value = tuple(coat.get("color", (0.62, 0.6, 0.57))) + (1.0,)
        p.inputs["Roughness"].default_value = 0.95
    mod = mobj.modifiers.new("Q_Mist", "NODES")
    ng = _mist_group()
    mod.node_group = ng
    _mod_set(mod, _socket_id(ng, "Material"), mm)
    _mod_set(mod, _socket_id(ng, "Radius"), min(0.35, 0.18 * span_w + 0.08))
    _mod_set(mod, _socket_id(ng, "Length"), standoff)
    sid = _socket_id(ng, "Seed")
    mobj.rotation_mode = "QUATERNION"
    mobj.rotation_quaternion = nz.to_track_quat("Z", "Y")  # +Z (cone tip) toward the nozzle
    mobj["q_fx"] = True
    mobj["q_airborne"] = True
    fcoat = _fcurve(obj, '["q_coat"]')
    for f in range(int(f0), int(f1) + 1):
        c = fcoat.evaluate(f) if fcoat else (f - f0) / (f1 - f0)
        t = c * (1.0 + soft)
        g = min(1.0, max(0.0, (t - 0.15) / 0.7))
        pos = center + d_world * ((g - 0.5) * span_w) + nz * (surf_off + standoff * 0.5)
        mobj.location = pos
        mobj.keyframe_insert("location", frame=f)
        ramp = min(1.0, (f - f0) / 5.0, (f1 - f) / 5.0)
        sc = max(1e-3, ease(ramp))
        mobj.scale = (sc, sc, sc)
        mobj.keyframe_insert("scale", frame=f)
    spath = _mod_set(mod, sid, 0)
    mobj.keyframe_insert(spath, frame=f0)
    _mod_set(mod, sid, int(f1 - f0) * 7)
    mobj.keyframe_insert(spath, frame=f1)
    for fc in _fcurves(mobj):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    # tiny before/after so the droplets are not floating in the frame outside the spray window
    mobj.scale = (1e-3,) * 3
    mobj.keyframe_insert("scale", frame=f0 - 1)
    mobj.keyframe_insert("scale", frame=f1 + 1)
    _stamp(mobj, f0, f1, "spray_mist")
    return mobj


# ------------------------------------------------------------------ 5. drop_ballistic
def drop_ballistic(obj, from_loc, to_loc=None, start_frame=1, duration=None, bounce=0.25,
                   max_bounces=2, tumble_deg=25.0, scene=None):
    """Real gravity arc (g = 9.81 m/s^2) from from_loc to to_loc (default: current location),
    then up to `max_bounces` small bounces with restitution `bounce`, then rest.

    duration (frames of flight) defaults to a free drop from rest; with a given duration the
    launch velocity is solved so the arc lands exactly on to_loc. Returns the rest frame.
    """
    s = _sync(scene)
    fps = _fps(s)
    p1 = Vector(to_loc) if to_loc is not None else obj.matrix_world.translation.copy()
    p0 = Vector(from_loc)
    gv = Vector((0, 0, -G))
    if duration is None:
        h = max(p0.z - p1.z, 0.05)
        T = max(math.sqrt(2 * h / G), 6.0 / fps)
    else:
        T = max(duration, 2) / fps
    v0 = (p1 - p0 - 0.5 * gv * T * T) / T
    rest_rot = obj.matrix_world.to_quaternion()
    horiz = Vector((v0.x, v0.y, 0.0))
    tumble_axis = Vector((0, 0, 1)).cross(horiz).normalized() if horiz.length > 1e-6 else Vector((1, 0, 0))
    scale = obj.matrix_world.to_scale()

    def put(loc, rot, f):
        obj.matrix_world = Matrix.LocRotScale(loc, rot, scale)
        obj.keyframe_insert("location", frame=f)
        if obj.rotation_mode == "QUATERNION":
            obj.keyframe_insert("rotation_quaternion", frame=f)
        else:
            obj.keyframe_insert("rotation_euler", frame=f)

    nflight = max(2, int(round(T * fps)))
    f = start_frame
    for i in range(nflight + 1):
        t = min(i / fps, T)
        loc = p0 + v0 * t + 0.5 * gv * t * t
        ang = math.radians(tumble_deg) * (1.0 - t / T)
        rot = Quaternion(tumble_axis, ang) @ rest_rot
        put(loc, rot, f + i)
    f = start_frame + nflight
    vz = abs(v0.z - G * T)
    for _ in range(max_bounces):
        vz *= bounce
        tb = 2 * vz / G
        if vz * vz / (2 * G) < 0.004 or tb * fps < 2:
            break
        nb = max(2, int(round(tb * fps)))
        for i in range(1, nb + 1):
            t = min(i / fps, tb)
            z = vz * t - 0.5 * G * t * t
            put(p1 + Vector((0, 0, max(z, 0.0))), rest_rot, f + i)
        f += nb
    put(p1, rest_rot, f + 1)
    for fc in _fcurves(obj):
        if fc.data_path in ("location", "rotation_euler", "rotation_quaternion"):
            for k in fc.keyframe_points:
                if start_frame <= k.co.x <= f + 1:
                    k.interpolation = "LINEAR"
    _key_reveal(obj, start_frame, f + 1, "LINEAR", "AUTO")
    _stamp(obj, start_frame, f + 1, "drop")
    return f + 1


# ------------------------------------------------------------------ 6. unfold / slide_in
def unfold(obj, hinge_point, hinge_axis, start_frame, duration, folded_deg=90.0,
           overshoot=0.05, scene=None):
    """Swing `obj` about a world-space hinge from folded (rotated `folded_deg` about the hinge)
    into its current, final pose: ease-out with a small settle overshoot (a flap or lid
    dropping into place). Baked per frame so the pivot is exact. Returns the end frame.
    """
    s = _sync(scene)
    final = obj.matrix_world.copy()
    piv = Vector(hinge_point)
    ax = Vector(hinge_axis).normalized()
    f0, n = int(start_frame), max(2, int(duration))
    prev = None
    for i in range(n + 1):
        u = ease(i / n, "out_back", overshoot)
        ang = math.radians(folded_deg) * (1.0 - u)
        R = Matrix.Translation(piv) @ Matrix.Rotation(ang, 4, ax) @ Matrix.Translation(-piv)
        obj.matrix_world = R @ final
        if obj.rotation_mode == "QUATERNION":
            if prev is not None and obj.rotation_quaternion.dot(prev) < 0:
                obj.rotation_quaternion.negate()
            prev = obj.rotation_quaternion.copy()
            obj.keyframe_insert("rotation_quaternion", frame=f0 + i)
        else:
            if prev is not None:
                obj.rotation_euler = obj.rotation_euler.to_matrix().to_euler(obj.rotation_mode, prev)
            prev = obj.rotation_euler.copy()
            obj.keyframe_insert("rotation_euler", frame=f0 + i)
        obj.keyframe_insert("location", frame=f0 + i)
    obj.matrix_world = final
    for fc in _fcurves(obj):
        if fc.data_path in ("location", "rotation_euler", "rotation_quaternion"):
            for k in fc.keyframe_points:
                if f0 <= k.co.x <= f0 + n:
                    k.interpolation = "LINEAR"
    _key_reveal(obj, f0, f0 + n, "LINEAR", "AUTO")
    _stamp(obj, f0, f0 + n, "unfold")
    return f0 + n


def slide_in(obj, start_frame, duration, direction=None, distance=None, overshoot=0.6,
             scene=None):
    """Slide `obj` into its current pose from a plausible off-screen origin.

    direction: world vector pointing FROM the target TOWARD where it comes from (default: the
    camera's right). distance: default = just far enough to start fully out of frame.
    Two keys with Penner BACK ease-out (overshoot = `back` amount, 0 for a pure ease-out).
    """
    s = _sync(scene)
    if direction is None:
        if s.camera is not None:
            direction = s.camera.matrix_world.to_3x3() @ Vector((1, 0, 0))
            direction.z = 0
        else:
            direction = Vector((1, 0, 0))
    d = Vector(direction).normalized()
    if distance is None:
        distance = _offscreen_distance(obj, d, start_frame, s)
    target = obj.matrix_world.copy()
    origin = Matrix.Translation(d * distance) @ target
    f0, f1 = float(start_frame), float(start_frame + max(2, duration))
    obj.matrix_world = origin
    obj.keyframe_insert("location", frame=f0)
    obj.matrix_world = target
    obj.keyframe_insert("location", frame=f1)
    if overshoot and overshoot > 0:
        _set_interp(obj, "location", [f0], "BACK", "EASE_OUT", back=overshoot)
    else:
        _set_interp(obj, "location", [f0], "CUBIC", "EASE_OUT")
    _key_reveal(obj, f0, f1, "CUBIC", "EASE_OUT")
    _stamp(obj, f0, f1, "slide")
    return f1


# ------------------------------------------------------------------ 7. place_by_hand
def place_by_hand(obj, hand_obj, start_frame, duration, target=None, grip_offset=(0, 0, 0.12),
                  origin=None, handoff="bake", lift=0.35, scene=None):
    """A hand carries `obj` in from off-screen and sets it down at `target` (default: obj's
    current location), then withdraws. If `hand_obj` is not animated, the hand is animated too.

    handoff='bake'      object follows the hand (world-space, baked), released with no jump.
    handoff='constraint' Child Of constraint on the hand, influence 1 -> 0 at the release frame,
                         inverse matrix solved so the release frame matches exactly.
    Returns the release frame.
    """
    s = _sync(scene)
    tgt = Vector(target) if target is not None else obj.matrix_world.translation.copy()
    grip = Vector(grip_offset)
    n = max(8, int(duration))
    carry = int(round(n * 0.6))
    hold = 3
    f0 = int(start_frame)
    frel = f0 + carry + hold
    hand_animated = bool(_fcurves(hand_obj))
    if not hand_animated:
        hand_rest = tgt + grip
        if origin is None:
            up = Vector((0, 0, 1))
            if s.camera is not None:
                side = s.camera.matrix_world.to_3x3() @ Vector((1, 0, 0))
                up = (up * 1.0 + side * 0.4).normalized()
            dist = _offscreen_distance(obj, up, f0, s) + 0.3
            origin = hand_rest + up * dist
        origin = Vector(origin)

        def hand_at(f):
            if f <= f0 + carry:
                u = ease((f - f0) / carry, "in_out")
                p = origin.lerp(hand_rest, u)
                return p + Vector((0, 0, lift * math.sin(math.pi * u)))
            if f <= frel:
                return hand_rest.copy()
            u = ease((f - frel) / max(1, n - carry - hold), "in")
            return hand_rest.lerp(origin, u)

        for f in range(f0, f0 + n + 1):
            hand_obj.location = hand_at(f)
            hand_obj.keyframe_insert("location", frame=f)
        for fc in _fcurves(hand_obj):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
        hand_obj["q_airborne"] = True
    names = list(hand_obj.get("q_contact_ok", [])) if not isinstance(hand_obj.get("q_contact_ok"), (bool, int)) else []
    hand_obj["q_contact_ok"] = sorted(set(names + [obj.name]))
    keep = s.frame_current
    if handoff == "constraint":
        s.frame_set(frel)
        hw = hand_obj.matrix_world.copy()
        obj.location = tgt
        con = obj.constraints.new("CHILD_OF")
        con.name = "Q_Hand"
        con.target = hand_obj
        con.inverse_matrix = hw.inverted()
        con.influence = 1.0
        con.keyframe_insert("influence", frame=frel)
        con.influence = 0.0
        con.keyframe_insert("influence", frame=frel + 1)
        for fc in _fcurves(obj):
            if "influence" in fc.data_path:
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR"
    else:
        s.frame_set(frel)
        offset = tgt - hand_obj.matrix_world.translation
        for f in range(f0, frel + 1):
            s.frame_set(f)
            obj.location = hand_obj.matrix_world.translation + offset
            obj.keyframe_insert("location", frame=f)
        obj.location = tgt
        obj.keyframe_insert("location", frame=frel + 1)
        for fc in _fcurves(obj):
            if fc.data_path == "location":
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR"
    s.frame_set(keep)
    _key_reveal(obj, f0, frel, "LINEAR", "AUTO")
    _stamp(obj, f0, frel + 1, "hand")
    _stamp(hand_obj, f0, f0 + n, "hand")
    return frel


# ------------------------------------------------------------------ check_pops
_NORMAL_PROPS = ("q_reveal", "q_coat")


def _mat_channels(obj, frame):
    """Material state per frame: slot identities + every animated material/node value +
    Principled Alpha. Returns (slot_names_tuple, {channel: value})."""
    names, vals = [], {}
    for i, slot in enumerate(obj.material_slots):
        m = slot.material
        names.append(m.name if m else "")
        if not m:
            continue
        for fc in _fcurves(m):
            vals[f"{m.name}:{fc.data_path}[{fc.array_index}]"] = fc.evaluate(frame)
        nt = m.node_tree
        if nt is not None:
            for fc in _fcurves(nt):
                vals[f"{m.name}:nt:{fc.data_path}[{fc.array_index}]"] = fc.evaluate(frame)
            for n in nt.nodes:
                if n.bl_idname == "ShaderNodeBsdfPrincipled" and "Alpha" in n.inputs:
                    sk = n.inputs["Alpha"]
                    if not sk.links:
                        vals.setdefault(f"{m.name}:{n.name}:alpha", sk.default_value)
    for k in _NORMAL_PROPS:
        if k in obj.keys():
            vals[f"obj:{k}"] = float(obj[k])
    for fc in _fcurves(obj):
        if fc.data_path.startswith('["') or fc.data_path == "color":
            vals[f"obj:{fc.data_path}[{fc.array_index}]"] = fc.evaluate(frame)
    return tuple(names), vals


def _ancestors(obj):
    p = obj.parent
    while p is not None:
        yield p
        p = p.parent


def _anc_tag(obj, key):
    """Tag on obj or any ancestor (assetlib model roots carry the tags for their parts)."""
    while obj is not None:
        if obj.get(key):
            return obj.get(key)
        obj = obj.parent
    return None


def _visible(obj, scene):
    if obj.hide_render or obj.hide_viewport or not getattr(obj, "visible_camera", True):
        return False

    def coll_hidden(c):
        return c.hide_render or c.hide_viewport

    for c in obj.users_collection:
        if coll_hidden(c):
            return False
    # view-layer exclusion / hide
    try:
        if not obj.visible_get(view_layer=scene.view_layers[0]) and obj.hide_get(view_layer=scene.view_layers[0]):
            return False
    except Exception:
        pass
    return True


def check_pops(scene=None, frame_start=None, frame_end=None, whitelist_frames=(),
               whitelist_objects=(), report_path=None, size_jump=0.4, size_floor=0.25,
               alpha_jump=0.4, teleport_k=0.5, teleport_ratio=4.0, appear_frac=0.25,
               verbose=True):
    """Step through EVERY frame and flag pops on mesh objects that the camera can see.

    Flags (per object, per frame f, comparing f-1 -> f):
      visibility  hide_render / hide_viewport / visible_camera / collection toggles, or the
                  evaluated mesh going empty <-> non-empty, while the object is at >= appear_frac
                  of its max bbox volume (a thin sliver starting a reveal is fine).
      scale       object scale, evaluated bbox volume or bbox diagonal (local bbox x object
                  scale, so rotation does not count)
                  changing by > size_jump of the larger of the two frames AND by > size_floor of
                  the object's max over the scan (so legitimate growth from zero passes).
      teleport    displacement > teleport_k x object size AND > teleport_ratio x the larger of the
                  neighbouring frames' displacements (free fall and bounces pass, jumps fail).
      material    material slot swap, or any animated material/node/object-property channel
                  (q_reveal, q_coat, alpha, colours, fac) jumping by > alpha_jump of its range.
    Whitelist: frames in `whitelist_frames`, timeline markers named CUT*, objects listed in
    `whitelist_objects` or tagged obj["q_pop_ok"]=True; objects tagged q_fx are skipped.
    Returns {"pass": bool, "flagged": {name: [events]}, ...} and writes JSON if report_path.
    """
    s = _scene(scene)
    f_a = int(frame_start if frame_start is not None else s.frame_start)
    f_b = int(frame_end if frame_end is not None else s.frame_end)
    wl_frames = {int(f) for f in whitelist_frames}
    wl_frames |= {m.frame for m in s.timeline_markers if m.name.upper().startswith("CUT")}
    wl_objs = set(whitelist_objects)
    objs = [o for o in s.objects if o.type == "MESH" and not _anc_tag(o, "q_fx")]
    keep = s.frame_current
    hist = {o.name: [] for o in objs}
    cam_hist = []
    try:
        for f in range(f_a, f_b + 1):
            s.frame_set(f)
            deps = _deps(s)
            cam = s.camera
            for o in objs:
                ev = o.evaluated_get(deps)
                mw = ev.matrix_world
                pts = [mw @ Vector(c) for c in ev.bound_box]
                lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
                hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
                # size from the evaluated LOCAL bbox x object scale: rotation-invariant
                lb = [Vector(c) for c in ev.bound_box]
                sc = mw.to_scale()
                d = Vector(((max(p.x for p in lb) - min(p.x for p in lb)) * abs(sc.x),
                            (max(p.y for p in lb) - min(p.y for p in lb)) * abs(sc.y),
                            (max(p.z for p in lb) - min(p.z for p in lb)) * abs(sc.z)))
                diag = d.length
                floor = max(diag * 1e-3, 1e-5)
                vol = (max(d.x, floor) * max(d.y, floor) * max(d.z, floor)) if diag > 1e-9 else 0.0
                nverts = len(ev.data.vertices) if ev.data is not None and hasattr(ev.data, "vertices") else 0
                names, vals = _mat_channels(o, f)
                hist[o.name].append({
                    "f": f, "vis": _visible(o, s) and nverts > 0, "diag": diag, "vol": vol,
                    "scale": (abs(sc.x) * abs(sc.y) * abs(sc.z)) ** (1 / 3),
                    "loc": mw.translation.copy(), "slots": names, "vals": vals,
                    "view": _in_view(s, cam, lo, hi),
                })
    finally:
        s.frame_set(keep)

    flagged = {}
    for o in objs:
        H = hist[o.name]
        if not H or o.name in wl_objs or _anc_tag(o, "q_pop_ok") or any(a.name in wl_objs for a in _ancestors(o)):
            continue
        maxd = max(h["diag"] for h in H) or 1e-9
        maxv = max(h["vol"] for h in H) or 1e-9
        maxs = max(h["scale"] for h in H) or 1e-9
        size = max(maxd, 1e-3)
        ranges = {}
        for h in H:
            for k, v in h["vals"].items():
                lo_, hi_ = ranges.get(k, (v, v))
                ranges[k] = (min(lo_, v), max(hi_, v))
        disp = [0.0] + [(H[i]["loc"] - H[i - 1]["loc"]).length for i in range(1, len(H))]
        ev_list = []
        for i in range(1, len(H)):
            a, b = H[i - 1], H[i]
            f = b["f"]
            if f in wl_frames:
                continue
            if not (a["view"] or b["view"]):
                continue
            if a["vis"] != b["vis"]:
                shown = b if b["vis"] else a
                if shown["vol"] >= appear_frac * maxv:
                    ev_list.append({"frame": f, "kind": "visibility",
                                    "detail": "appears" if b["vis"] else "disappears"})
                continue
            if not (a["vis"] and b["vis"]):
                continue
            for key, mx in (("scale", maxs), ("vol", maxv), ("diag", maxd)):
                x0, x1 = a[key], b[key]
                big = max(x0, x1, 1e-9)
                dlt = abs(x1 - x0)
                if dlt / big > size_jump and dlt / mx > size_floor:
                    ev_list.append({"frame": f, "kind": "scale", "detail": key,
                                    "from": round(x0, 4), "to": round(x1, 4)})
                    break
            dd = disp[i]
            nb = max(disp[i - 1] if i - 1 >= 1 else 0.0, disp[i + 1] if i + 1 < len(H) else 0.0)
            if dd > teleport_k * size and dd > teleport_ratio * max(nb, 1e-6):
                ev_list.append({"frame": f, "kind": "teleport", "detail": f"{dd:.3f} m in one frame",
                                "size": round(size, 3)})
            if a["slots"] != b["slots"]:
                ev_list.append({"frame": f, "kind": "material", "detail": "slot swap",
                                "from": list(a["slots"]), "to": list(b["slots"])})
            for k in set(a["vals"]) & set(b["vals"]):
                lo_, hi_ = ranges[k]
                span = max(hi_ - lo_, 1e-9)
                norm = span if (lo_ < -1e-6 or hi_ > 1 + 1e-6) else 1.0
                dlt = abs(b["vals"][k] - a["vals"][k])
                if dlt / norm > alpha_jump and dlt > 1e-4:
                    ev_list.append({"frame": f, "kind": "material", "detail": k,
                                    "from": round(a["vals"][k], 4), "to": round(b["vals"][k], 4)})
        if ev_list:
            flagged[o.name] = ev_list
    report = {
        "scene": s.name, "frames": [f_a, f_b], "objects_checked": len(objs),
        "whitelist_frames": sorted(wl_frames), "whitelist_objects": sorted(wl_objs),
        "pass": not flagged, "flagged": flagged,
    }
    if report_path:
        os.makedirs(os.path.dirname(os.path.abspath(report_path)), exist_ok=True)
        with open(report_path, "w") as fh:
            json.dump(report, fh, indent=2)
    if verbose:
        print(f"check_pops {s.name} {f_a}-{f_b}: {'PASS' if report['pass'] else 'FAIL'} "
              f"({len(objs)} mesh objects)")
        for n, evs in flagged.items():
            for e in evs[:6]:
                print(f"  POP {n} f{e['frame']} {e['kind']}: {e.get('detail', '')}")
    return report


# ------------------------------------------------------------------ selftest
def _reset_scene():
    s = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights,
                 bpy.data.actions, bpy.data.node_groups, bpy.data.curves):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)
    s.timeline_markers.clear()
    return s


def _mat(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    p = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    return m


def _box(name, center, size, mat=None, coll=None):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(o)
    o.location = center
    if mat:
        me.materials.append(mat)
    return o


def _camera(loc, look_at, lens=35):
    s = bpy.context.scene
    cd = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cd)
    s.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(look_at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    s.camera = cam
    return cam


def _light():
    s = bpy.context.scene
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy = 3.5
    ld.angle = math.radians(8)
    lo = bpy.data.objects.new("sun", ld)
    s.collection.objects.link(lo)
    lo.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    w = s.world or bpy.data.worlds.new("w")
    s.world = w
    bg = w.node_tree.nodes.get("Background") if w.node_tree else None
    if bg:
        bg.inputs[0].default_value = (0.55, 0.62, 0.72, 1)
        bg.inputs[1].default_value = 0.9


def build_selftest_scene():
    s = _reset_scene()
    s.render.fps, s.render.fps_base = 24, 1
    s.render.resolution_x, s.render.resolution_y = 540, 960  # before any helper: frame tests
    s.frame_start, s.frame_end = 1, 96
    _light()
    cam = _camera((0.0, -13.0, 6.2), (0.0, 1.0, 0.6), lens=35)
    grass = _mat("ground", (0.23, 0.32, 0.16), 0.9)
    conc = _mat("concrete", (0.5, 0.48, 0.45), 0.85)
    steel = _mat("steel", (0.35, 0.33, 0.31), 0.35, 1.0)
    wood = _mat("wood", (0.45, 0.28, 0.14), 0.7)
    water_m = _mat("water", (0.05, 0.35, 0.45), 0.08)
    red = _mat("red", (0.8, 0.12, 0.08), 0.5)
    skin = _mat("skin", (0.75, 0.55, 0.42), 0.6)
    ground = _box("ground", (0, 0, -0.05), (30, 30, 0.1), grass)
    ground["q_ground"] = True
    s.frame_set(1)
    # 1 wall grows up out of its footing
    wall = _box("wall", (-1.4, 3.2, 0.8), (2.8, 0.25, 1.6), conc)
    grow_along(wall, 6, 36, axis="Z")
    # 2 a steel cage sweeps around a ring
    bars = []
    for i in range(14):
        a = 2 * math.pi * i / 14
        bars.append(_box(f"bar{i:02d}", (1.7 + 1.0 * math.cos(a), 2.4 + 1.0 * math.sin(a), 0.6),
                         (0.06, 0.06, 1.2), steel))
    sweep_build(bars, "RING", 14, stagger=3, part_duration=10)
    # 3 shotcrete sprays onto a slab
    slab = _box("slab", (-1.5, 0.4, 0.1), (2.4, 1.2, 0.2), _mat("formwork", (0.42, 0.3, 0.18), 0.8))
    spray_on(slab, 22, 40, direction=(1, 0, 0), coat={"color": (0.62, 0.61, 0.58)})
    # 4 water fills a basin from its lowest point
    for nm, c, sz in (("basin_n", (1.7, 0.15, 0.2), (1.6, 0.1, 0.4)),
                      ("basin_s", (1.7, -1.05, 0.2), (1.6, 0.1, 0.4)),
                      ("basin_w", (0.95, -0.45, 0.2), (0.1, 1.1, 0.4)),
                      ("basin_e", (2.45, -0.45, 0.2), (0.1, 1.1, 0.4))):
        _box(nm, c, sz, conc)
    water = _box("water", (1.7, -0.45, 0.17), (1.396, 1.096, 0.34), water_m)
    water["q_contact_ok"] = ["ground"]
    fill_from_lowest(water, 30, 36)
    # 5 a crate drops in on a real arc, bounces, settles
    crate = _box("crate", (-0.2, -1.4, 0.25), (0.5, 0.5, 0.5), wood)
    drop_ballistic(crate, (-3.0, -1.2, 14.0), None, 4)
    # 6 a flap unfolds from upright onto the ground
    flap = _box("flap", (0.3, 1.0, 0.02), (1.0, 0.8, 0.04), red)
    unfold(flap, hinge_point=(0.3, 0.6, 0.0), hinge_axis=(1, 0, 0), start_frame=10, duration=18,
           folded_deg=90)
    # 7 a plank slides in from off-screen
    plank = _box("plank", (0.2, -2.4, 0.05), (1.6, 0.2, 0.1), wood)
    slide_in(plank, 34, 20, direction=(1, 0, 0))
    # 8 a hand carries a block in and sets it down
    block = _box("block", (-2.0, -2.3, 0.15), (0.3, 0.3, 0.3), red)
    hand = _box("hand", (0, 0, 0), (0.22, 0.12, 0.08), skin)
    place_by_hand(block, hand, 48, 34)
    # 9 the deliberate pop: a sphere that toggles hide_render at frame 60
    import bmesh
    me = bpy.data.meshes.new("POP_sphere")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.35)
    bm.to_mesh(me)
    bm.free()
    pop = bpy.data.objects.new("POP_sphere", me)
    s.collection.objects.link(pop)
    pop.location = (2.4, -2.4, 0.35)
    me.materials.append(red)
    pop.hide_render = True
    pop.keyframe_insert("hide_render", frame=1)
    pop.hide_render = False
    pop.keyframe_insert("hide_render", frame=60)
    for fc in _fcurves(pop):
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT"
    s.frame_set(1)
    return s


def build_detector_scene():
    """Each pop kind on its own object + controls that must NOT be flagged."""
    s = _reset_scene()
    s.render.fps, s.render.fps_base = 24, 1
    s.frame_start, s.frame_end = 1, 40
    _light()
    _camera((0, -12, 4), (0, 0, 1), lens=30)
    m = _mat("grey", (0.5, 0.5, 0.5))
    g = _box("ground", (0, 0, -0.05), (20, 20, 0.1), m)
    g["q_ground"] = True
    a = _box("POP_scale", (-2.5, 0, 0.5), (1, 1, 1), m)
    a.scale = (0.01,) * 3
    a.keyframe_insert("scale", frame=1)
    a.scale = (1,) * 3
    a.keyframe_insert("scale", frame=10)
    b = _box("POP_teleport", (-1, 0, 0.5), (1, 1, 1), m)
    b.keyframe_insert("location", frame=1)
    b.location = (-1, 3, 0.5)
    b.keyframe_insert("location", frame=12)
    for o in (a, b):
        for fc in _fcurves(o):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
    c = _box("POP_alpha", (0.5, 0, 0.5), (1, 1, 1), None)
    cm = _mat("fade", (0.8, 0.2, 0.2))
    c.data.materials.append(cm)
    p = next(n for n in cm.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    p.inputs["Alpha"].default_value = 0.05
    p.inputs["Alpha"].keyframe_insert("default_value", frame=1)
    p.inputs["Alpha"].default_value = 1.0
    p.inputs["Alpha"].keyframe_insert("default_value", frame=14)
    for fc in _fcurves(cm.node_tree):
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT"
    # controls: smooth slide, fast free fall of a small object, slow 24-frame scale-up
    ok1 = _box("OK_slide", (2, 0, 0.5), (0.6, 0.6, 0.6), m)
    slide_in(ok1, 5, 16, direction=(1, 0, 0))
    ok2 = _box("OK_fall", (3, 1, 0.1), (0.2, 0.2, 0.2), m)
    drop_ballistic(ok2, (3, 1, 8), None, 2)
    ok3 = _box("OK_grow", (1.5, 2, 0.5), (1, 1, 1), m)
    ok3.scale = (0.001,) * 3
    ok3.keyframe_insert("scale", frame=4)
    ok3.scale = (1,) * 3
    ok3.keyframe_insert("scale", frame=28)
    _set_interp(ok3, "scale", [4], "CUBIC", "EASE_IN_OUT")
    s.frame_set(1)
    return s


def _render(path, frame, engine="BLENDER_EEVEE", res=(540, 960), samples=16):
    s = bpy.context.scene
    s.render.engine = engine
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    if engine == "CYCLES":
        s.cycles.samples = samples
        s.cycles.device = "CPU"
        s.cycles.use_denoising = False
    else:
        s.eevee.taa_render_samples = samples
    s.frame_set(frame)
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def selftest(outdir=None, render=True):
    outdir = outdir or os.path.join(os.path.dirname(os.path.abspath(__file__)), "_selftest")
    os.makedirs(outdir, exist_ok=True)
    ok = True
    # A: the arrivals scene; exactly POP_sphere must be flagged
    s = build_selftest_scene()
    rep = check_pops(s, 1, 96, report_path=os.path.join(outdir, "pops_arrive.json"))
    got = set(rep["flagged"])
    t1 = got == {"POP_sphere"} and rep["flagged"]["POP_sphere"][0]["kind"] == "visibility" \
        and rep["flagged"]["POP_sphere"][0]["frame"] == 60
    print(f"[arrive selftest] arrivals scene flags exactly POP_sphere @60: {'PASS' if t1 else 'FAIL'} (got {sorted(got)})")
    ok &= t1
    # A2: a CUT marker at 60 whitelists it
    s.timeline_markers.new("CUT_test", frame=60)
    rep2 = check_pops(s, 1, 96, verbose=False)
    t2 = rep2["pass"]
    print(f"[arrive selftest] CUT marker whitelists the frame: {'PASS' if t2 else 'FAIL'}")
    ok &= t2
    s.timeline_markers.clear()
    # geometry checks that the reveal is real (evaluated geometry changes)
    s.frame_set(5)
    lo, hi = world_bbox(bpy.data.objects["wall"], s)
    h_before = hi.z - lo.z
    s.frame_set(24)
    lo, hi = world_bbox(bpy.data.objects["wall"], s)
    h_mid = hi.z - lo.z
    s.frame_set(60)
    lo, hi = world_bbox(bpy.data.objects["wall"], s)
    h_after = hi.z - lo.z
    t3 = h_before < 0.01 and 0.3 < h_mid < 1.4 and abs(h_after - 1.6) < 0.01
    print(f"[arrive selftest] wall evaluated height 5/24/60: {h_before:.3f}/{h_mid:.3f}/{h_after:.3f} "
          f"{'PASS' if t3 else 'FAIL'}")
    ok &= t3
    s.frame_set(96)
    crate = bpy.data.objects["crate"]
    t4 = (crate.matrix_world.translation - Vector((-0.2, -1.4, 0.25))).length < 1e-3
    lo, hi = world_bbox(bpy.data.objects["water"], s)
    t4 &= abs(hi.z - 0.34) < 0.01
    print(f"[arrive selftest] crate rests on target, water full at end: {'PASS' if t4 else 'FAIL'}")
    ok &= t4
    # probe integration: the finished scene must be physically clean (arrival windows honoured)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import probe
        prep = probe.run_all(s, frames=list(range(1, 97, 6)) + [96], min_dist=0.3,
                             report_path=os.path.join(outdir, "probe_arrive.json"), verbose=False)
        t5 = prep["pass"]
        print(f"[arrive selftest] probe on arrivals scene (every 6 f): {'PASS' if t5 else 'FAIL'}")
        if not t5:
            print(json.dumps(prep["summary"], indent=1)[:1500])
        ok &= t5
    except ImportError:
        print("[arrive selftest] probe.py not found; skipped integration check")
    if render:
        bpy.context.scene.view_settings.view_transform = "AgX"
        _render(os.path.join(outdir, "arrive.png"), 40, "BLENDER_EEVEE", (540, 960), 16)
        print(f"[arrive selftest] EEVEE frame 40 -> {os.path.join(outdir, 'arrive.png')}")
        try:
            _render(os.path.join(outdir, "arrive_cycles.png"), 40, "CYCLES", (270, 480), 8)
            print(f"[arrive selftest] Cycles frame 40 -> {os.path.join(outdir, 'arrive_cycles.png')}")
        except Exception as e:  # Cycles missing is a warning, not a failure
            print(f"[arrive selftest] Cycles render skipped: {e}")
    # B: one object per pop kind; controls must pass
    s = build_detector_scene()
    rep = check_pops(s, 1, 40, report_path=os.path.join(outdir, "pops_detectors.json"))
    kinds = {n: {e["kind"] for e in ev} for n, ev in rep["flagged"].items()}
    want = {"POP_scale": "scale", "POP_teleport": "teleport", "POP_alpha": "material"}
    t6 = set(kinds) == set(want) and all(want[n] in kinds[n] for n in want)
    print(f"[arrive selftest] detectors scale/teleport/material, controls clean: "
          f"{'PASS' if t6 else 'FAIL'} (got {kinds})")
    ok &= t6
    # C (v5 audit): an assetlib-style model root (EMPTY parenting a wide mesh) must slide in
    # from fully off-screen, not from where only its origin point is off-screen
    s = _reset_scene()
    _camera((0, -6, 2.0), (0, 0, 0.4))
    root = bpy.data.objects.new("model_root", None)
    s.collection.objects.link(root)
    wide = _box("wide_part", (0, 0, 0.5), (1.6, 0.8, 1.0))
    wide.parent = root
    _sync(s)
    slide_in(root, 30, 15, direction=(1, 0, 0))
    s.frame_set(30)
    lo, hi = world_bbox(wide, s)
    t7 = not _in_view(s, s.camera, lo, hi, margin=0.0)
    s.frame_set(45)
    t7 &= abs(world_bbox(wide, s)[0].x + 0.8) < 1e-3
    print(f"[arrive selftest] slide_in on a model root starts fully off-screen: {'PASS' if t7 else 'FAIL'}")
    ok &= t7
    print(f"ARRIVE SELFTEST: {'PASS' if ok else 'FAIL'}")
    return ok


def _cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--selftest" in argv:
        ok = selftest(render="--no-render" not in argv)
        sys.exit(0 if ok else 1)
    if "--check-pops" in argv:
        path = argv[argv.index("--check-pops") + 1]
        st = int(argv[argv.index("--start") + 1]) if "--start" in argv else None
        en = int(argv[argv.index("--end") + 1]) if "--end" in argv else None
        rep = check_pops(None, st, en, report_path=path)
        sys.exit(0 if rep["pass"] else 1)


if __name__ == "__main__":
    _cli()
