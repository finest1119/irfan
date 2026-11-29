"""Everyday Decoded reusable prop kit (Page 3). Needs bpy. Used by hometown_usa.py ONLY when the episode opts in:

    episode["oneshot"]["kit"] = {
        "phone_ui":  {"bars": 5, "resolve": {"beat": "outro", "at_s": 2.4}},   # status bars + spinner -> photo
        "hand":      true,                                                     # organic metaball hand on the phone host
        "clocks":    {"stop_beat": "server", "stop_at_s": 3.2, "until_beat": "outro", "until_s": 2.4},
        "crowd":     {"beat": "queue", "n": 34, "radius": 150.0}               # glowing phones + links to the cell site
    }

Everything is built in the phone host frame (local metres: x = width, y = height, z = out of the screen) or in the
Hometown world coordinates used by hometown_usa_plan.py. No textures, no downloads: all procedural, so it is safe on
the 4 GB RTX 3050 and identical on every machine. Episodes without "kit" are unchanged.
"""
import math
import random

import bpy
import bmesh
from mathutils import Euler, Quaternion, Vector


# ------------------------------------------------------------------ materials
def _mat(name, build):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        build(m.node_tree)
    return m


def emit_mat(name, rgb, strength=2.0, alpha=1.0):
    def b(nt):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*rgb, 1.0)
        em.inputs["Strength"].default_value = strength
        if alpha < 1.0:
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            mix = nt.nodes.new("ShaderNodeMixShader")
            mix.inputs[0].default_value = alpha
            nt.links.new(tr.outputs[0], mix.inputs[1])
            nt.links.new(em.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], out.inputs["Surface"])
        else:
            nt.links.new(em.outputs[0], out.inputs["Surface"])
    m = _mat(name, b)
    if alpha < 1.0:
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
    return m


def skin_mat(name="edk_skin"):
    def b(nt):
        p = nt.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value = (0.62, 0.40, 0.29, 1.0)
        p.inputs["Roughness"].default_value = 0.42
        for key in ("Subsurface Weight", "Subsurface"):
            if key in p.inputs:
                p.inputs[key].default_value = 0.35
                break
        if "Subsurface Radius" in p.inputs:
            p.inputs["Subsurface Radius"].default_value = (0.9, 0.35, 0.2)
        if "Subsurface Scale" in p.inputs:
            p.inputs["Subsurface Scale"].default_value = 0.006
        # subtle skin breakup
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 900.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.08
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return _mat(name, b)


def photo_mat(name="edk_photo"):
    """The 'picture you asked for': a warm landscape gradient with a sun disc, emissive so it reads on any phone."""
    def b(nt):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 2.2
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].position, cr.elements[0].color = 0.0, (0.10, 0.28, 0.16, 1)
        cr.elements[1].position, cr.elements[1].color = 0.42, (0.22, 0.45, 0.22, 1)
        e = cr.elements.new(0.46)
        e.color = (0.98, 0.62, 0.30, 1)
        e = cr.elements.new(1.0)
        e.color = (0.25, 0.55, 0.95, 1)
        nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return _mat(name, b)


# ------------------------------------------------------------------ small geometry helpers
def _box(name, center, size, mat, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(center)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def _disc(name, center, radius, depth, mat, parent=None, seg=48, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=radius, radius2=radius, depth=depth)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = center
    o.rotation_euler = rot
    if parent is not None:
        o.parent = parent
    return o


def _empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if parent is not None:
        o.parent = parent
    return o


def beat_frame(plan, beat_id, at_s=0.0):
    fps = (plan or {}).get("fps", 30)
    for b in (plan or {}).get("beats", []):
        if b.get("id") == beat_id:
            return int(b.get("f0", 1) + round(at_s * fps))
    return None


def _key_visibility(o, frames_on):
    """frames_on: list of (f0, f1) ranges where the object renders; hidden elsewhere."""
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=0)
    for f0, f1 in frames_on:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=max(0, f0 - 1))
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f0)
        o.keyframe_insert("hide_render", frame=f1)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f1 + 1)
    for fc in _fcurves(o):
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT"


def _fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out += list(bag.fcurves)
    return out


def _linear(o):
    for fc in _fcurves(o):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


# ------------------------------------------------------------------ 1) phone screen UI
def phone_ui(world, host, size_m, cfg):
    """Status bar with N signal bars, an app card with a spinner that resolves into the 'picture' at cfg.resolve."""
    w, h, d = size_m
    z = d / 2 + 0.00035
    plan = world.plan or {}
    last = int(plan.get("frames", 1200))
    bg = _box("edk_ui_bg", (0, 0, z - 0.0001), (w - 0.0045, h - 0.0045, 0.0001), emit_mat("edk_ui_bg", (0.035, 0.045, 0.06), 1.0), host)
    white = emit_mat("edk_ui_white", (1.0, 1.0, 1.0), 3.0)
    dim = emit_mat("edk_ui_dim", (0.45, 0.5, 0.56), 1.6)
    teal = emit_mat("edk_ui_teal", (0.0, 0.70, 0.64), 3.5)
    # status bar: time pill (left), bars (right)
    _box("edk_ui_time", (-w / 2 + 0.012, h / 2 - 0.0085, z), (0.012, 0.0028, 0.0001), dim, host)
    nb = int(cfg.get("bars", 5))
    for i in range(nb):
        hh = 0.0012 + 0.0007 * i
        _box("edk_ui_bar_%d" % i, (w / 2 - 0.016 + 0.0021 * i, h / 2 - 0.0098 + hh / 2, z), (0.0014, hh, 0.0001), white, host)
    _box("edk_ui_batt", (w / 2 - 0.0055, h / 2 - 0.0085, z), (0.0050, 0.0024, 0.0001), dim, host)
    # app chrome
    _box("edk_ui_header", (0, h / 2 - 0.022, z), (w - 0.012, 0.009, 0.0001), emit_mat("edk_ui_header", (0.09, 0.11, 0.14), 1.2), host)
    card_y, card_w, card_h = 0.0, w - 0.014, 0.068
    _box("edk_ui_card", (0, card_y, z), (card_w, card_h, 0.0001), emit_mat("edk_ui_card", (0.075, 0.09, 0.11), 1.2), host)
    for i in range(3):
        _box("edk_ui_line_%d" % i, (-0.006 + 0.004 * (i % 2), card_y - card_h / 2 - 0.007 - 0.0055 * i, z),
             (card_w * (0.78 - 0.18 * i), 0.0022, 0.0001), dim, host)
    # spinner: 10 dots on a ring, brightness falls off around the ring (classic loading wheel)
    spin = _empty("edk_ui_spinner", (0, card_y, z + 0.0001), host)
    for i in range(10):
        a = 2 * math.pi * i / 10
        fall = 0.25 + 0.75 * (i / 9.0)
        m = emit_mat("edk_ui_spin_%d" % i, (0.85 * fall + 0.15, 0.95 * fall + 0.05, 1.0 * fall), 1.0 + 3.0 * fall)
        _disc("edk_ui_spin_dot_%d" % i, (0.0058 * math.cos(a), 0.0058 * math.sin(a), 0), 0.0009, 0.0001, m, spin, seg=12)
    photo = _box("edk_ui_photo", (0, card_y, z + 0.00005), (card_w, card_h, 0.0001), photo_mat(), host)
    sun = _disc("edk_ui_photo_sun", (0.012, card_y + 0.012, z + 0.00012), 0.0045, 0.0001, emit_mat("edk_ui_sun", (1.0, 0.86, 0.55), 4.0), host, seg=24)
    rcfg = cfg.get("resolve") or {}
    fr = beat_frame(plan, rcfg.get("beat", "outro"), float(rcfg.get("at_s", 2.0))) or last
    # spinner spins (1.1 rev/s) until fr, then shrinks away over 4 frames
    spin.rotation_euler = (0, 0, 0)
    spin.keyframe_insert("rotation_euler", frame=1)
    spin.rotation_euler = (0, 0, -2 * math.pi * 1.1 * fr / plan.get("fps", 30))
    spin.keyframe_insert("rotation_euler", frame=fr)
    _linear(spin)
    spin.scale = (1, 1, 1)
    spin.keyframe_insert("scale", frame=fr)
    spin.scale = (0.001, 0.001, 0.001)
    spin.keyframe_insert("scale", frame=fr + 4)
    for o in (photo, sun):
        o.scale = (0.001, 0.001, 1)
        o.keyframe_insert("scale", frame=fr + 1)
        o.scale = (1, 1, 1)
        o.keyframe_insert("scale", frame=fr + 7)
    world.stats["kit_phone_ui_resolve_f"] = fr
    return bg


# ------------------------------------------------------------------ 2) organic hand (metaballs, skin SSS)
def hand(world, host, size_m, cfg):
    """Right hand holding the phone: palm behind, four fingers wrapping the left edge, thumb resting on the glass
    beside the status bar side. Metaball capsules blend into one smooth surface; skin SSS material."""
    w, h, d = size_m
    mb = bpy.data.metaballs.new("edk_hand")
    mb.resolution = 0.0016
    mb.render_resolution = 0.0011
    mb.threshold = 0.6
    o = bpy.data.objects.new("edk_hand", mb)
    bpy.context.collection.objects.link(o)
    o.parent = host
    mb.materials.append(skin_mat())

    def cap(p0, p1, r, stiff=2.0):
        p0, p1 = Vector(p0), Vector(p1)
        el = mb.elements.new()
        el.type = "CAPSULE"
        el.co = (p0 + p1) / 2
        v = p1 - p0
        el.size_x = max(v.length / 2, 1e-4)
        el.radius = r
        el.stiffness = stiff
        el.rotation = Vector((1, 0, 0)).rotation_difference(v.normalized())
        return el

    def ell(c, size, r, stiff=2.0):
        el = mb.elements.new()
        el.type = "ELLIPSOID"
        el.co = c
        el.size_x, el.size_y, el.size_z = size
        el.radius = r
        el.stiffness = stiff
        return el

    zb = -d / 2 - 0.011          # palm centre plane behind the phone
    # palm + heel of the hand
    ell((0.010, -0.030, zb), (0.030, 0.038, 0.010), 0.018)
    ell((0.022, -0.062, zb + 0.002), (0.024, 0.016, 0.010), 0.017)
    # wrist + forearm going down and back
    cap((0.020, -0.075, zb), (0.030, -0.170, zb - 0.045), 0.024)
    cap((0.030, -0.170, zb - 0.045), (0.040, -0.300, zb - 0.110), 0.028)
    # four fingers: knuckle behind the right half -> wrap around the LEFT edge -> fingertips on the bezel
    xl = -w / 2
    for i, (yy, sc) in enumerate(((0.030, 0.92), (0.010, 1.0), (-0.012, 0.98), (-0.033, 0.86))):
        r = 0.0085 * sc
        k = Vector((0.000, yy, zb + 0.002))
        m1 = Vector((xl + 0.010, yy + 0.002, -d / 2 - 0.009))
        m2 = Vector((xl - 0.004, yy + 0.003, -0.001))
        tip = Vector((xl + 0.003, yy + 0.003, d / 2 + 0.002))
        cap(k, m1, r)
        cap(m1, m2, r * 0.92)
        cap(m2, tip, r * 0.84)
    # thumb: from the heel, round the RIGHT edge, pad resting on the glass beside the bars
    t0 = Vector((0.032, -0.050, zb + 0.004))
    t1 = Vector((w / 2 + 0.006, -0.022, -0.001))
    t2 = Vector((w / 2 - 0.006, 0.004, d / 2 + 0.006))
    t3 = Vector((w / 2 - 0.018, 0.020, d / 2 + 0.0045))
    cap(t0, t1, 0.0115)
    cap(t1, t2, 0.0105)
    cap(t2, t3, 0.0095)
    # hide the old block hand + the blocky stand-in body/head (they occluded the phone in close-ups; the kit hand
    # brings its own forearm, and in wide shots the person is too small to be missed)
    for nm in ("ed_person_hand", "ed_person", "ed_person_head"):
        old = bpy.data.objects.get(nm)
        if old is not None:
            old.hide_render = True
            old.hide_viewport = True
    world.stats["kit_hand"] = "metaball %d elements" % len(mb.elements)
    return o


# ------------------------------------------------------------------ 3) two wall clocks in the server room
def _clock(name, center, face_dir_rot, ring_rgb, radius):
    root = _empty(name, center)
    root.rotation_euler = face_dir_rot
    face = _disc(name + "_face", (0, 0, 0), radius, 0.03, emit_mat(name + "_facem", (0.95, 0.96, 0.98), 1.4), root)
    _disc(name + "_rim", (0, 0, -0.005), radius * 1.08, 0.05, emit_mat(name + "_rimm", ring_rgb, 3.0), root)
    tick = emit_mat("edk_clock_tick", (0.08, 0.09, 0.11), 0.6)
    for i in range(12):
        a = 2 * math.pi * i / 12
        L = 0.11 if i % 3 == 0 else 0.06
        t = _box(name + "_tick_%d" % i, (0, 0, 0), (0.018, L, 0.004), tick, root)
        t.location = ((radius * 0.82) * math.sin(a), (radius * 0.82) * math.cos(a), 0.018)
        t.rotation_euler = (0, 0, -a)
    hand_m = _empty(name + "_min", (0, 0, 0.02), root)
    _box(name + "_min_bar", (0, radius * 0.33, 0), (0.03, radius * 0.72, 0.006), tick, hand_m)
    sec = _empty(name + "_sec", (0, 0, 0.026), root)
    _box(name + "_sec_bar", (0, radius * 0.38, 0), (0.012, radius * 0.86, 0.004), emit_mat("edk_clock_sec", (0.95, 0.2, 0.15), 3.0), sec)
    _disc(name + "_hub", (0, 0, 0.03), 0.03, 0.01, tick, root, seg=16)
    return root, hand_m, sec


def clocks(world, cfg):
    """Radio clock (teal) and server clock (amber) on a free-standing panel in the server-room aisle, facing the
    edge_server_room camera (-x). The radio clock's second hand stops at cfg.stop_beat+stop_at_s; the server clock
    keeps running until cfg.until_beat+until_s."""
    plan = world.plan or {}
    fps = plan.get("fps", 30)
    last = int(plan.get("frames", 1200))
    X = float(cfg.get("panel_x", -394.0))
    restyle_server_room(world)
    panel_m = bpy.data.materials.get("edk_clock_panel_pbr") or _pbr("edk_clock_panel_pbr", (0.05, 0.055, 0.065), 0.35, 0.6)
    _box("edk_clock_panel", (X, 315.0, 2.55), (0.10, 3.2, 1.55), panel_m)
    _box("edk_clock_post_a", (X, 313.55, 0.95), (0.10, 0.10, 1.5), panel_m)
    _box("edk_clock_post_b", (X, 316.45, 0.95), (0.10, 0.10, 1.5), panel_m)
    rot = (0, math.radians(-90), 0)        # disc normal +z -> facing -x
    stop_f = beat_frame(plan, cfg.get("stop_beat", "server"), float(cfg.get("stop_at_s", 3.0))) or last
    until_f = beat_frame(plan, cfg.get("until_beat", "outro"), float(cfg.get("until_s", 2.4))) or last
    for name, y, rgb, end_f in (("edk_clock_radio", 314.2, (0.0, 0.70, 0.64), stop_f),
                                ("edk_clock_server", 315.8, (1.0, 0.69, 0.0), until_f)):
        root, mh, sec = _clock(name, (X - 0.08, y, 2.6), rot, rgb, 0.58)
        # one revolution per 3 s on the seconds hand, minute hand 1/60 of that
        for hnd, rate in ((sec, 2 * math.pi / (3.0 * fps)), (mh, 2 * math.pi / (180.0 * fps))):
            hnd.rotation_euler = (0, 0, 0)
            hnd.keyframe_insert("rotation_euler", frame=1)
            hnd.rotation_euler = (0, 0, -rate * end_f)
            hnd.keyframe_insert("rotation_euler", frame=end_f)
            hnd.keyframe_insert("rotation_euler", frame=last + 1)
            _linear(hnd)
    world.stats["kit_clocks"] = {"radio_stop_f": stop_f, "server_until_f": until_f}


def _pbr(name, rgb, rough=0.5, metal=0.0):
    def b(nt):
        p = nt.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value = (*rgb, 1.0)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 60.0
        r = nt.nodes.new("ShaderNodeMapRange")
        r.inputs["To Min"].default_value = rough * 0.75
        r.inputs["To Max"].default_value = min(1.0, rough * 1.3)
        nt.links.new(n.outputs["Fac"], r.inputs["Value"])
        nt.links.new(r.outputs["Result"], p.inputs["Roughness"])
    return _mat(name, b)


def restyle_server_room(world):
    """Kit episodes only: rack doors become dark perforated metal with small status LEDs (instead of solid glowing
    green slabs), and the hall lights drop to a moodier, non-clipping level."""
    door = _pbr("edk_rack_door", (0.035, 0.04, 0.045), 0.38, 0.7)
    racks = [o for o in bpy.data.objects if o.name.startswith("ed_rack_") and o.type == "MESH"]
    if racks:
        me = racks[0].data
        for i, m in enumerate(me.materials):
            if m and "led" in m.name.lower():
                me.materials[i] = door
    leds = [emit_mat("edk_led_g", (0.15, 1.0, 0.35), 6.0), emit_mat("edk_led_b", (0.2, 0.6, 1.0), 6.0),
            emit_mat("edk_led_a", (1.0, 0.6, 0.1), 6.0)]
    rng = random.Random(7)
    for r in racks:
        for k in range(10):
            led = _box("edk_led_%s_%d" % (r.name, k), (rng.uniform(-0.2, 0.2), 0.606, 0.25 + 0.17 * k + rng.uniform(-0.03, 0.03)),
                       (0.03, 0.004, 0.012), leds[rng.randrange(3) if k % 3 else 0], r)
        _box("edk_rack_handle_%s" % r.name, (0.22, 0.61, 1.05), (0.02, 0.02, 0.5), _pbr("edk_handle", (0.6, 0.62, 0.65), 0.3, 1.0), r)
    for ln in ("ed_hall_light_a", "ed_hall_light_b"):
        o = bpy.data.objects.get(ln)
        if o is not None and o.type == "LIGHT":
            o.data.energy *= 0.35
    tray = bpy.data.objects.get("ed_fiber_tray")     # 2.75 m yellow tray crossed the aisle camera as a big slab
    if tray is not None:
        tray.location.z += 1.55
        tray.scale = (1.0, 0.5, 1.0)
    world.stats["kit_server_room"] = "racks %d restyled" % len(racks)


# ------------------------------------------------------------------ 4) crowd of phones talking to the cell site
def crowd(world, cfg, site=(262.0, 226.0, 37.5)):
    """Glowing phone dots spread around the tower with thin links to the antenna sector, visible only during
    cfg.beat (so other shots of the town are untouched)."""
    plan = world.plan or {}
    rng = random.Random(int(cfg.get("seed", 11)))
    n, R = int(cfg.get("n", 34)), float(cfg.get("radius", 150.0))
    f0 = beat_frame(plan, cfg.get("beat", "queue"), 0.0)
    f1 = None
    for b in plan.get("beats", []):
        if b.get("id") == cfg.get("beat", "queue"):
            f1 = b["f0"] + b["frames"] - 1
    if f0 is None or f1 is None:
        return
    dot_on = emit_mat("edk_crowd_dot", (0.0, 0.85, 0.78), 9.0)
    link = emit_mat("edk_crowd_link", (0.0, 0.70, 0.64), 5.0, alpha=0.55)
    mine = emit_mat("edk_crowd_mine", (1.0, 0.69, 0.0), 12.0)
    objs = []
    site_v = Vector(site)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = R * math.sqrt(rng.uniform(0.04, 1.0))
        p = Vector((site[0] + r * math.cos(a), site[1] + r * math.sin(a), 1.4))
        is_mine = (i == 0)
        if is_mine:   # "your" phone: the hero house direction, amber
            p = Vector((201.45, 148.70, 1.4))
        objs.append(_disc("edk_crowd_dot_%d" % i, tuple(p), 2.2 if is_mine else 1.5, 0.3, mine if is_mine else dot_on, seg=16))
        bm = bmesh.new()
        v = site_v - p
        bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=0.35 if is_mine else 0.22,
                              radius2=0.35 if is_mine else 0.22, depth=v.length)
        me = bpy.data.meshes.new("edk_crowd_link_%d" % i)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mine if is_mine else link)
        lo = bpy.data.objects.new("edk_crowd_link_%d" % i, me)
        bpy.context.collection.objects.link(lo)
        lo.location = p + v / 2
        lo.rotation_euler = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_euler()
        objs.append(lo)
    for o in objs:
        _key_visibility(o, [(f0, f1)])
    world.stats["kit_crowd"] = {"n": n, "frames": [f0, f1]}


def build_all(world, where):
    """Entry point from hometown_usa.py hooks. where = 'phone' | 'dc_int' | 'tower'."""
    kit = ((world.ep or {}).get("oneshot") or {}).get("kit") or {}
    if not kit:
        return
    try:
        if where == "phone":
            host = world.hosts.get("phone")
            if host is None:
                return
            import hometown_usa_plan as P
            size = tuple(v / 1000.0 for v in P.PHONE_SIZE_MM)
            if kit.get("phone_ui"):
                phone_ui(world, host, size, kit["phone_ui"])
            if kit.get("hand"):
                hand(world, host, size, kit["hand"] if isinstance(kit["hand"], dict) else {})
        elif where == "dc_int" and kit.get("clocks"):
            clocks(world, kit["clocks"])
        elif where == "tower" and kit.get("crowd"):
            crowd(world, kit["crowd"])
    except Exception:
        import traceback
        traceback.print_exc()
        print("[ed_kit] %s FAILED (continuing without it)" % where)
