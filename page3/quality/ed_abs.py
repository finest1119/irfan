"""Everyday Decoded: why anti-lock brakes give back wheel speed (ep 2026-12-01-ed-12-abs).

One wheel corner (tyre, rim, rotor, tone ring, wheel-speed sensor, caliper, line, controller/modulator) on wet
asphalt, plus a car body for the hook/outro and a traffic cone as the steering marker. Metres. EEVEE by default
(render.engine in episode.json can switch to Cycles). Quality v5: assetlib PBR + HDRI, arrive reveals, anchors for
the 2D labels. Views (params.view): hook, locked, sensor, release, outro.

Motion model per view: car speed v(t) (m/s), slip s(t) in [0, 1] (1 = rolling, 0 = locked). The rig is baked per
frame: hub position = integral of v, wheel spin = integral of v*s/R. The camera is solved per frame relative to the
hub (offset + look target), so it tracks without constraints and probe.py sees exactly what renders.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Euler

import scene_lib as L
import scene_lib_v2 as S

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(_ROOT, "pipeline", "quality"))
import assetlib as AL  # noqa: E402
import arrive  # noqa: E402

R_TYRE = 0.33
AMBER = (1.0, 0.69, 0.0)
TEAL = (0.18, 0.77, 0.71)
YELLOW = (1.0, 0.84, 0.05)


# ------------------------------------------------------------------ geometry helpers
def _link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def _mesh(name, bm, mats, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = _link(bpy.data.objects.new(name, me))
    return o


def lathe(name, prof, mats, seg=64, closed=False, a0=0.0, a1=2 * math.pi, smooth=True):
    """Revolve profile [(radius, axial_x), ...] around the local X axis (the axle)."""
    bm = bmesh.new()
    full = abs((a1 - a0) - 2 * math.pi) < 1e-6
    n_ang = seg if full else seg + 1
    rings = []
    for i in range(n_ang):
        a = a0 + (a1 - a0) * i / seg
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((x, r * ca, r * sa)) for r, x in prof])
    npf = len(prof)
    for i in range(seg):
        A, B = rings[i], rings[(i + 1) % n_ang]
        rng = range(npf) if closed else range(npf - 1)
        for j in rng:
            k = (j + 1) % npf
            try:
                bm.faces.new((A[j], A[k], B[k], B[j]))
            except ValueError:
                pass
    if closed and not full:          # cap the two cut ends of a partial revolve
        for ring in (rings[0], rings[-1]):
            try:
                bm.faces.new(ring)
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh(name, bm, mats, smooth)


def box(name, size, loc=(0, 0, 0), mat=None, bevel=0.0, parent=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = _mesh(name, bm, [mat] if mat else [], smooth=False)
    o.location = loc
    o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
        for p in o.data.polygons:
            p.use_smooth = True
        try:
            o.data.set_sharp_from_angle(angle=math.radians(40))
        except Exception:
            pass
    if parent:
        o.parent = parent
    return o


def cyl(name, r, length, mat, loc=(0, 0, 0), rot=(0, 0, 0), seg=24, parent=None):
    o = lathe(name, [(0.0, -length / 2), (r, -length / 2), (r, length / 2), (0.0, length / 2)], [mat], seg=seg)
    o.location, o.rotation_euler = loc, rot
    if parent:
        o.parent = parent
    return o


def tube(name, pts, r, mat, seg=12, parent=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (c[0], c[1], c[2], 1.0)
    cu.materials.append(mat)
    o = _link(bpy.data.objects.new(name, cu))
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    o = _link(bpy.data.objects.new(name, None))
    o.location = loc
    if parent:
        o.parent = parent
    return o


def ribbon(name, pts, width, mat, z=0.004, dashed=0):
    """Flat ribbon along a ground polyline (for tyre paths / skid streaks). dashed=N keeps every other run of N."""
    bm = bmesh.new()
    prev = None
    for i, p in enumerate(pts):
        a = Vector(pts[max(0, i - 1)])
        b = Vector(pts[min(len(pts) - 1, i + 1)])
        d = (b - a).normalized()
        n = Vector((-d.y, d.x, 0)) * (width / 2)
        l = bm.verts.new((p[0] + n.x, p[1] + n.y, z))
        r = bm.verts.new((p[0] - n.x, p[1] - n.y, z))
        if prev and (not dashed or (i // dashed) % 2 == 0):
            bm.faces.new((prev[0], prev[1], r, l))
        prev = (l, r)
    o = _mesh(name, bm, [mat], smooth=False)
    o["q_contact_ok"] = True
    o["q_probe_ignore"] = True
    return o


def keymat_emission(mat, frames_vals, color_node_name="Emission Color", strength_name="Emission Strength"):
    """Key a Principled material's emission colour/strength: frames_vals = [(frame, (r,g,b), strength), ...]."""
    p = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for fr, col, st in frames_vals:
        p.inputs[color_node_name].default_value = (*col, 1.0)
        p.inputs[strength_name].default_value = st
        p.inputs[color_node_name].keyframe_insert("default_value", frame=fr)
        p.inputs[strength_name].keyframe_insert("default_value", frame=fr)


def glow_mat(name, col, strength=0.0, base=(0.05, 0.05, 0.05), rough=0.35, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*base, 1.0)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Emission Color"].default_value = (*col, 1.0)
    p.inputs["Emission Strength"].default_value = strength
    return m


# ------------------------------------------------------------------ materials
def materials():
    hexc = L.hexc
    m = {}
    m["rubber"] = S.pbr("abs_rubber", hexc("1b1c1e"), 0.82, bump=0.25)
    m["rim"] = S.pbr("abs_rim", hexc("b9bec4"), 0.28, metal=1.0, var=0.03)
    m["rotor"] = S.pbr("abs_rotor", hexc("7d7f82"), 0.42, metal=1.0, var=0.12, bump=0.15)
    m["caliper"] = S.pbr("abs_caliper", hexc("b3261e"), 0.35, coat=0.6)
    m["black"] = S.pbr("abs_black", hexc("141414"), 0.55)
    m["alu"] = S.pbr("abs_alu", hexc("9ea3a8"), 0.38, metal=1.0, var=0.05)
    m["steel"] = S.pbr("abs_steel", hexc("6b6f73"), 0.45, metal=1.0)
    m["paint"] = S.pbr("abs_paint", hexc("1f3b63"), 0.28, coat=1.0, var=0.02)
    m["glass"] = S.pbr("abs_glass", hexc("0e1418"), 0.06, coat=1.0, var=0.0)
    m["cone"] = S.pbr("abs_cone", hexc("ff5a14"), 0.5)
    m["white"] = S.pbr("abs_white", hexc("e9e9e4"), 0.55)
    m["mark"] = glow_mat("abs_mark", YELLOW, 0.12, base=(0.95, 0.78, 0.08), rough=0.62)
    m["wire"] = glow_mat("abs_wire", TEAL, 0.0, base=(0.03, 0.03, 0.03), rough=0.5)
    m["pulse"] = glow_mat("abs_pulse", TEAL, 4.0, base=TEAL)
    m["fluid"] = glow_mat("abs_fluid", AMBER, 2.0, base=(0.25, 0.15, 0.02), rough=0.2)
    m["led"] = glow_mat("abs_led", TEAL, 4.0, base=(0.02, 0.02, 0.02))
    m["path_amber"] = glow_mat("abs_path_amber", AMBER, 2.5, base=AMBER)
    m["path_teal"] = glow_mat("abs_path_teal", TEAL, 2.5, base=TEAL)
    m["skid"] = S.pbr("abs_skid", hexc("0b0b0b"), 0.15, var=0.0)
    m["shell"] = S.pbr("abs_shell", hexc("c9ced3"), 0.2, metal=0.0, var=0.0)
    return m


# ------------------------------------------------------------------ world
def world(m, view):
    try:
        AL.set_hdri("wide_street_01", strength=1.0, rotation_deg=300, background_strength=0.85)
    except Exception as ex:   # library not fetched yet -> procedural sky so stills still build
        print("[ed_abs] HDRI fallback:", ex)
        w = bpy.data.worlds.new("abs_world")
        bpy.context.scene.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes["Background"]
        bg.inputs[0].default_value = (0.55, 0.62, 0.72, 1)
        bg.inputs[1].default_value = 0.8
    bm = bmesh.new()
    s = 120.0
    for x, y in ((-s, -s), (s, -s), (s, s), (-s, s)):
        bm.verts.new((x, y, 0.0))
    bm.faces.new(bm.verts)
    g = _mesh("abs_ground", bm, [], smooth=False)
    g["q_ground"] = True
    try:
        AL.apply_pbr(g, "asphalt_02", scale=1.0, wetness=0.55)
    except Exception as ex:
        print("[ed_abs] asphalt fallback:", ex)
        g.data.materials.append(S.pbr("abs_asphalt", L.hexc("2a2b2d"), 0.35, bump=0.2))
    for i, x in enumerate((-1.7, 5.2)):           # lane lines
        for k in range(-12, 13):
            ln = box("abs_lane_%d_%d" % (i, k), (0.12, 3.0, 0.004), (x, k * 6.0, 0.002), m["white"])
            ln["q_ground"] = True
    sun = bpy.data.objects.new("abs_sun", bpy.data.lights.new("abs_sun", "SUN"))
    sun.data.energy = 2.2
    sun.data.angle = math.radians(3)
    sun.rotation_euler = Euler((math.radians(50), 0, math.radians(130)))
    _link(sun)



CONE_XY = (1.85, 3.2)              # steering marker (world), right of the car's straight line
HUB = (0.78, 1.35, R_TYRE)         # front-right wheel hub in car (rig) space; car drives +Y
# elevated alongside, looking forward-down: wheel + fender low in frame, road and cone ahead (outro lands here)
HOOK_CAM = ((1.32, 0.0, 0.62), (0.72, 7.0, 0.05))   # low "door-mount" view forward along the right side
CAL_ANG = math.radians(130)        # caliper position around the axle (rear-top)
SEN_ANG = math.radians(-40)        # wheel-speed sensor position (front-bottom)


def cone(m, loc):
    root = empty("abs_cone", (loc[0], loc[1], 0.0))
    c = lathe("abs_cone_body", [(0.0, 0.70), (0.035, 0.70), (0.16, 0.04), (0.0, 0.04)], [m["cone"]], seg=40)
    c.rotation_euler = (0, math.radians(-90), 0)
    c.parent = root
    b = lathe("abs_cone_band", [(0.093, 0.42), (0.118, 0.28), (0.120, 0.28), (0.095, 0.42)], [m["white"]],
              seg=40, closed=True)
    b.rotation_euler = (0, math.radians(-90), 0)
    b.parent = root
    base = box("abs_cone_base", (0.40, 0.40, 0.04), (0, 0, 0.02), m["black"], bevel=0.01, parent=root)
    for o in (c, b, base):
        o["q_contact_ok"] = True
    return root


def prism(name, x0, x1, pts, mat, parent, bevel=0.0):
    bm = bmesh.new()
    S.bm_prism_x(bm, x0, x1, pts, 0)
    o = _mesh(name, bm, [mat], smooth=False)
    o.parent = parent
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
    o["q_airborne"] = True
    return o


def car_body(m, rig):
    """Sedan shell. Only ever framed tight on the front-right wheel/arch/hood corner (never a rear view)."""
    lower = [(-2.25, 0.30), (2.22, 0.30), (2.30, 0.50), (2.24, 0.74), (1.95, 0.84), (1.05, 0.95),
             (-1.40, 0.99), (-2.10, 0.97), (-2.30, 0.80), (-2.32, 0.50)]
    body = prism("abs_body", -0.90, 0.90, lower, m["paint"], rig)
    for wy in (HUB[1], -1.25):
        cut = cyl("abs_arch_%s" % wy, 0.405, 2.4, m["black"], loc=(0, wy, R_TYRE), parent=rig)
        cut.hide_render = True
        cut.hide_viewport = True
        cut["q_probe_ignore"] = True
        bo = body.modifiers.new("arch", "BOOLEAN")
        bo.object, bo.operation, bo.solver = cut, "DIFFERENCE", "EXACT"
    bv = body.modifiers.new("bevel", "BEVEL")
    bv.width, bv.segments, bv.limit_method = 0.09, 4, "ANGLE"
    for wy in (HUB[1], -1.25):                       # arch liners
        ln = lathe("abs_liner_%s" % wy, [(0.40, -0.86), (0.40, 0.86)], [m["black"]], seg=40,
                   a0=math.radians(-8), a1=math.radians(188))
        ln.location = (0, wy, R_TYRE)
        ln.parent = rig
        ln["q_airborne"] = True
    # arch lip trim + panel gaps (hood shut line, front door seam) + mirror: breaks up the flat panels
    lip = lathe("abs_lip", [(0.405, 0.86), (0.43, 0.905), (0.405, 0.905)], [m["black"]], seg=40, closed=True,
                a0=math.radians(-8), a1=math.radians(188))
    lip.location = (0, HUB[1], R_TYRE)
    lip.parent = rig
    lip["q_airborne"] = True
    gap = m["gap"]
    for nm, size, loc in (("hood_l", (0.006, 1.05, 0.004), (0.72, 1.52, 0.925)),
                          ("hood_f", (1.42, 0.006, 0.004), (0.0, 2.02, 0.835)),
                          ("door_f", (0.004, 0.006, 0.55), (0.902, 0.92, 0.66)),
                          ("door_r", (0.004, 0.006, 0.55), (0.902, -0.45, 0.68)),
                          ("sill", (0.004, 2.5, 0.006), (0.902, -0.20, 0.36))):
        g = box("abs_gap_%s" % nm, size, loc, gap, parent=rig)
        g["q_airborne"] = g["q_contact_ok"] = True
    mir = box("abs_mirror", (0.18, 0.10, 0.10), (0.98, 0.78, 1.02), m["paint"], bevel=0.03, parent=rig)
    mir["q_airborne"] = mir["q_contact_ok"] = True
    house = [(1.05, 0.95), (0.25, 1.40), (-0.80, 1.42), (-1.55, 0.99)]
    prism("abs_glass", -0.76, 0.76, house, m["glass"], rig, bevel=0.07)
    roof = [(0.22, 1.405), (-0.78, 1.425), (-0.80, 1.455), (0.20, 1.44)]
    prism("abs_roof", -0.78, 0.78, roof, m["paint"], rig, bevel=0.012)
    for sx in (-0.60, 0.60):                         # headlamp: housing + emissive reflector + clear lens
        hb = box("abs_head_housing_%s" % sx, (0.34, 0.05, 0.11), (sx, 2.255, 0.72), m["black"], bevel=0.015,
                 parent=rig)
        hr = box("abs_head_led_%s" % sx, (0.26, 0.012, 0.035), (sx, 2.283, 0.735), m["headlamp"], parent=rig)
        hl = box("abs_head_lens_%s" % sx, (0.33, 0.02, 0.10), (sx, 2.29, 0.72), m["lens"], bevel=0.02, parent=rig)
        for o in (hb, hr, hl):
            o["q_airborne"] = o["q_contact_ok"] = True
    return body


def sidewall_text(m, parent, side=1.0, r=0.272, text="ROADGRIP  ALL-SEASON  225/45 R17   ROADGRIP  ALL-SEASON"):
    """Raised sidewall lettering following a circle on the sidewall plane."""
    holder = empty("abs_sw_holder_%d" % (side > 0), (0.112 * side, 0, 0), parent=parent)
    holder.rotation_euler = (0, math.radians(90 * side), 0)
    cu = bpy.data.curves.new("abs_sw_path", "CURVE")
    sp = cu.splines.new("POLY")
    n = 96
    sp.points.add(n)
    for i in range(n + 1):
        a = -2 * math.pi * i / n + math.pi / 2
        sp.points[i].co = (r * math.cos(a), r * math.sin(a), 0, 1)
    path = _link(bpy.data.objects.new("abs_sw_path", cu))
    path.parent = holder
    path.hide_render = True
    path["q_probe_ignore"] = True
    td = bpy.data.curves.new("abs_sw_text", "FONT")
    td.body = text
    td.size = 0.022
    td.extrude = 0.0008
    td.align_x = "LEFT"
    td.follow_curve = path
    td.materials.append(m["letter"])
    t = _link(bpy.data.objects.new("abs_sw_text", td))
    t.parent = holder
    t["q_airborne"] = t["q_contact_ok"] = True
    return t


def wheel(m, hub_parent, name="w", sensor=True, brake=True, xray=False, lettering=True):
    """Wheel corner. Axle = local X; outboard = +X. Returns dict of parts (steer/spin empties first)."""
    steer = empty("abs_%s_steer" % name, parent=hub_parent)
    spin = empty("abs_%s_spin" % name, parent=steer)
    P = [(0.215, -0.105), (0.255, -0.112), (0.305, -0.108), (0.326, -0.090), (0.334, -0.060), (0.336, -0.048),
         (0.329, -0.044), (0.329, -0.036), (0.336, -0.032), (0.336, -0.006), (0.329, -0.003), (0.329, 0.003),
         (0.336, 0.006), (0.336, 0.032), (0.329, 0.036), (0.329, 0.044), (0.336, 0.048), (0.334, 0.060),
         (0.326, 0.090), (0.305, 0.108), (0.255, 0.112), (0.215, 0.105), (0.212, 0.0)]
    tyre = lathe("abs_%s_tyre" % name, P, [m["rubber_x"] if xray else m["rubber"]], seg=96, closed=True)
    tyre.parent = spin
    tyre["q_contact_ok"] = True
    rim = lathe("abs_%s_rim" % name, [(0.212, -0.100), (0.218, -0.095), (0.212, 0.060), (0.205, 0.070),
                                      (0.190, 0.072)], [m["rim_x"] if xray else m["rim"]], seg=64)
    rim.parent = spin
    face = lathe("abs_%s_rimface" % name, [(0.055, 0.062), (0.060, 0.074), (0.040, 0.078), (0.0, 0.078)],
                 [m["rim_x"] if xray else m["rim"]], seg=40)
    face.parent = spin
    for k in range(0 if xray else 5):          # cutaway view drops the spokes
        a = 2 * math.pi * k / 5
        sp = box("abs_%s_spoke%d" % (name, k), (0.022, 0.034, 0.150),
                 (0.066, 0.125 * math.cos(a + math.pi / 2), 0.125 * math.sin(a + math.pi / 2)),
                 m["rim_x"] if xray else m["rim"], bevel=0.008, parent=spin, rot=(a, 0, 0))
    tread = [(r + 0.0004, x) for r, x in P if -0.062 <= x <= 0.062]
    mark = m["mark"]
    if xray:                                   # cutaway: keep the mark readable but not a solid shard
        mark = m["mark"].copy()
        pm = next(n for n in mark.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        pm.inputs["Alpha"].default_value = 0.4
        try:
            mark.surface_render_method = "BLENDED"
        except Exception:
            pass
    mk = lathe("abs_%s_mark" % name, tread, [mark], seg=8, a0=math.radians(86), a1=math.radians(94))
    mk.parent = spin
    for side in (1.0, -1.0):                   # painted sidewall stripe: thin curved band, not a block
        sw = lathe("abs_%s_mark_sw%d" % (name, side > 0), [(0.262, 0.1112 * side), (0.300, 0.1092 * side), (0.318, 0.1074 * side)],
                   [mark], seg=6, a0=math.radians(82), a1=math.radians(98))
        sw.parent = spin
    if lettering and not xray:
        sidewall_text(m, spin, 1.0)
    out = dict(steer=steer, spin=spin, tyre=tyre)
    if brake:
        # vented disc: two friction plates + 36 radial vanes, on a hat; axle stub carries the tone ring
        for nm, x0, x1 in (("disc_out", -0.034, -0.026), ("disc_in", -0.052, -0.044)):
            d = lathe("abs_%s_%s" % (name, nm), [(0.090, x0), (0.160, x0), (0.160, x1), (0.090, x1)],
                      [m["rotor"]], seg=72, closed=True)
            d.parent = spin
        for k in range(36):
            a = 2 * math.pi * k / 36
            box("abs_%s_vane%02d" % (name, k), (0.010, 0.006, 0.060),
                (-0.039, 0.125 * math.cos(a), 0.125 * math.sin(a)), m["rotor_dark"], parent=spin,
                rot=(a - math.pi / 2, 0, 0))
        hat = lathe("abs_%s_hat" % name, [(0.090, -0.026), (0.092, 0.040), (0.0, 0.045)], [m["rotor"]], seg=48)
        hat.parent = spin
        stub = lathe("abs_%s_stub" % name, [(0.0, -0.110), (0.048, -0.110), (0.052, -0.060), (0.060, -0.052),
                                            (0.0, -0.052)], [m["steel"]], seg=40)
        stub.parent = spin
        ring = lathe("abs_%s_tonering" % name, [(0.052, -0.072), (0.080, -0.072), (0.080, -0.060),
                                                 (0.052, -0.060)], [m["steel_bright"]], seg=64, closed=True)
        ring.parent = spin
        for k in range(48):
            a = 2 * math.pi * k / 48
            box("abs_%s_tooth%02d" % (name, k), (0.010, 0.0055, 0.009),
                (-0.066, 0.0845 * math.cos(a), 0.0845 * math.sin(a)), m["steel_bright"], parent=spin,
                rot=(a - math.pi / 2, 0, 0))
        # floating caliper: U-section arc straddling the disc (outboard finger, bridge, inboard piston housing)
        U = [(0.172, 0.012), (0.112, 0.012), (0.112, -0.012), (0.166, -0.012), (0.166, -0.066), (0.100, -0.066),
             (0.100, -0.102), (0.172, -0.102)]
        half = math.radians(26)
        cal = lathe("abs_%s_caliper" % name, U, [m["caliper_glass"] if xray else m["caliper"]], seg=20,
                    closed=True, a0=CAL_ANG - half, a1=CAL_ANG + half, smooth=True)
        cal.parent = steer
        cy, cz = 0.135 * math.cos(CAL_ANG), 0.135 * math.sin(CAL_ANG)
        nip = cyl("abs_%s_bleed" % name, 0.005, 0.016, m["steel_bright"], loc=(-0.108, 0.176 * math.cos(CAL_ANG),
                  0.176 * math.sin(CAL_ANG)), parent=steer)
        pads = []
        for side, x0, x1 in (("out", -0.024, -0.014), ("in", -0.064, -0.054)):
            pd = lathe("abs_%s_pad_%s" % (name, side), [(0.113, x0), (0.158, x0), (0.158, x1), (0.113, x1)],
                       [m["pad"]], seg=14, closed=True, a0=CAL_ANG - math.radians(21), a1=CAL_ANG + math.radians(21))
            pd.parent = steer
            pads.append(pd)
        piston = cyl("abs_%s_piston" % name, 0.021, 0.024, m["chrome"], loc=(-0.076, cy, cz), parent=steer)
        chamber = cyl("abs_%s_chamber" % name, 0.021, 0.008, m["fluid"], loc=(-0.092, cy, cz), parent=steer)
        out.update(caliper=cal, pads=pads, piston=piston, chamber=chamber, cal_yz=(cy, cz), bleed=nip)
    if sensor:
        dirv = Vector((0.0, math.cos(SEN_ANG), math.sin(SEN_ANG)))
        tip_r, length = 0.0925, 0.042                     # tip 3 mm outside the tooth crowns (r 0.089)
        c = dirv * (tip_r + length / 2)
        sen = cyl("abs_%s_sensor" % name, 0.0065, length, m["sensor"], loc=(-0.066, c.y, c.z), parent=steer)
        sen.rotation_mode = "QUATERNION"
        sen.rotation_quaternion = dirv.to_track_quat("X", "Z")
        endp = dirv * (tip_r + length + 0.006)
        con = box("abs_%s_sensor_plug" % name, (0.014, 0.016, 0.016), (-0.066, endp.y, endp.z), m["black"],
                  bevel=0.003, parent=steer)
        out.update(sensor=sen, sensor_end=(-0.066, endp.y, endp.z), sensor_tip=(-0.066, (dirv * tip_r).y,
                                                                              (dirv * tip_r).z))
        _ = con
    for o in _descendants(steer):   # hub-carried parts are supported by the axle, not by what is below
        if o.type in ("MESH", "CURVE", "FONT") and o is not tyre:
            o["q_airborne"] = True
            o["q_contact_ok"] = True
    return out


def _descendants(o):
    out = []
    for c in o.children:
        out.append(c)
        out.extend(_descendants(c))
    return out


def controller(m, parent, loc):
    """ABS hydraulic/electronic unit: aluminium valve block + black ECU cover + status LED."""
    root = empty("abs_ctrl", loc, parent=parent)
    blk = box("abs_ctrl_block", (0.16, 0.12, 0.11), (0, 0, 0), m["alu"], bevel=0.008, parent=root)
    ecu = box("abs_ctrl_ecu", (0.16, 0.03, 0.11), (0, -0.075, 0), m["black"], bevel=0.006, parent=root)
    led = cyl("abs_ctrl_led", 0.008, 0.006, m["led"], loc=(0.03, -0.092, 0.03), rot=(0, 0, math.radians(90)),
              parent=root)
    for k in range(3):
        cyl("abs_ctrl_port%d" % k, 0.009, 0.02, m["steel"], loc=(-0.05 + 0.05 * k, 0.0, 0.064),
            rot=(0, math.radians(90), 0), parent=root)
    for o in [root] + _descendants(root):
        o["q_airborne"] = True
    _ = (blk, ecu, led)
    return root


# ------------------------------------------------------------------ motion
def integrate(ctx, v_of_t, s_of_t, path_of_d=None):
    dt = 1.0 / ctx.fps
    d = spin = 0.0
    out = []
    for f in range(1, ctx.frames + 1):
        t = (f - 1) * dt
        if f > 1:
            v = v_of_t(t)
            d += v * dt
            spin += v * s_of_t(t) * dt / R_TYRE
        x, y, yaw = path_of_d(d) if path_of_d else (0.0, d, 0.0)
        out.append((f, t, d, spin, x, y, yaw))
    return out


def _fcurves(o):
    ad = o.animation_data
    if not (ad and ad.action):
        return []
    try:
        return list(ad.action.fcurves)
    except AttributeError:
        return [fc for layer in ad.action.layers for strip in layer.strips
                for bag in strip.channelbags for fc in bag.fcurves]


def _linear(o):
    for fc in _fcurves(o):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def key_rig(rig, spin_e, frames, y0=0.0, extra=(), spin0=0.0):
    rig["y0"] = y0
    for f, t, d, spin, x, y, yaw in frames:
        rig.location = (x, y0 + y, 0.0)
        rig.rotation_euler = (0, 0, yaw)
        rig.keyframe_insert("location", frame=f)
        rig.keyframe_insert("rotation_euler", frame=f)
        spin_e.rotation_euler = (-(spin + spin0), 0, 0)
        spin_e.keyframe_insert("rotation_euler", frame=f)
        for e, sgn in extra:
            e.rotation_euler = (-spin * sgn, 0, 0)
            e.keyframe_insert("rotation_euler", frame=f)
    for o in [rig, spin_e] + [e for e, _ in extra]:
        _linear(o)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def _cr(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def cam_path(keys):
    """keys = [(u, offset, target, lens), ...] -> fn(u). Catmull-Rom through keys; 2 keys = eased."""
    us = [k[0] for k in keys]

    def fn(u):
        u = max(us[0], min(us[-1], u))
        i = max(0, min(len(keys) - 2, next((j for j in range(len(us) - 1) if u <= us[j + 1]), len(us) - 2)))
        lt = (u - us[i]) / max(1e-6, us[i + 1] - us[i])
        if len(keys) == 2:
            lt = lt * lt * (3 - 2 * lt)
        res = []
        for c in (1, 2):
            P = [Vector(k[c]) for k in keys]
            res.append(_cr(P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)], lt))
        return res[0], res[1], lerp(keys[i][3], keys[i + 1][3], lt)
    return fn


def key_camera(ctx, cam, rig, frames, fn):
    y0 = rig["y0"]
    for f, t, d, spin, x, y, yaw in frames:
        u = (f - 1) / max(1, ctx.frames - 1)
        off, tgt, lens = fn(u)
        base = Vector((x, y0 + y, 0.0))
        rot = Euler((0, 0, yaw)).to_matrix()
        p = base + rot @ Vector(off)
        q = base + rot @ Vector(tgt)
        cam.location = p
        cam.rotation_euler = (q - p).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    _linear(cam)


def make_cam(ctx, lens=35):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24.0
    cd.clip_start = 0.02
    cd.clip_end = 600
    cam = _link(bpy.data.objects.new("Cam", cd))
    ctx.scene.camera = cam
    ctx.cam = cam
    return cam


def path_line(name, pts, mat, width, f0, dur, dashed=0, interp="SINE"):
    o = ribbon(name, pts, width, mat, dashed=dashed)
    a, b = Vector(pts[0]), Vector(pts[-1])
    axis = (b - a).normalized()
    arrive.grow_along(o, max(1, f0), max(10, dur), axis=(axis.x, axis.y, 0.0), space="WORLD", interp=interp)
    return o


def skid(name, m, x, y_start, frames, d_lock, rig_y0, wheel_y):
    """Rubber streak that starts where the wheel locked and stretches with the slide (scale keyed per frame)."""
    o = ribbon(name, [(0.0, 0.0, 0.0), (0.0, 1.0, 0.0)], 0.16, m["skid"], z=0.0015)
    o.location = (x, y_start, 0.0)
    for f, t, d, spin, xx, y, yaw in frames:
        L = max(0.002, d - d_lock)
        o.scale = (1.0, L, 1.0)
        o.keyframe_insert("scale", frame=f)
    _linear(o)
    o["q_probe_ignore"] = True
    o["q_fx"] = True
    return o


def pulse_train(ctx, m, parent, pts, times, travel_s=0.5, name="abs_pulse"):
    pts = [Vector(p) for p in pts]
    for n, t in enumerate(times):
        p = bpy.data.objects.new("%s%d" % (name, n), bpy.data.meshes.new("%s%d" % (name, n)))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.006)
        bm.to_mesh(p.data)
        bm.free()
        p.data.materials.append(m["pulse"])
        _link(p)
        p.parent = parent
        p["q_fx"] = True
        f0 = ctx.f(t)
        travel = max(6, int(ctx.fps * travel_s))
        p.scale = (0.001,) * 3
        p.location = pts[0]
        p.keyframe_insert("scale", frame=max(1, f0 - 1))
        p.keyframe_insert("location", frame=max(1, f0 - 1))
        for k in range(travel + 1):
            u = k / travel
            seg = min(len(pts) - 2, int(u * (len(pts) - 1)))
            lu = u * (len(pts) - 1) - seg
            p.location = pts[seg].lerp(pts[seg + 1], lu)
            sc_ = max(0.001, min(1.0, (k + 1) / 4.0, (travel - k + 1) / 4.0))
            p.scale = (sc_,) * 3
            p.keyframe_insert("location", frame=f0 + k)
            p.keyframe_insert("scale", frame=f0 + k)
        p.scale = (0.001,) * 3
        p.keyframe_insert("scale", frame=f0 + travel + 1)


def area_at(name, rig, pos, target, energy, size, color=(1, 1, 1), kind="AREA"):
    L_ = bpy.data.objects.new(name, bpy.data.lights.new(name, kind))
    L_.data.energy, L_.data.color = energy, color
    if kind == "AREA":
        L_.data.size = size
    else:
        L_.data.shadow_soft_size = size
    L_.location = pos
    L_.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    L_.parent = rig
    try:
        L_.visible_camera = False
    except Exception:
        pass
    _link(L_)
    return L_


def extra_materials(m):
    m["headlamp"] = glow_mat("abs_headlamp", (1.0, 0.96, 0.88), 6.0, base=(0.9, 0.9, 0.9))
    m["lens"] = S.pbr("abs_lens", (0.9, 0.92, 0.95, 1.0), 0.03, var=0.0)
    pl = next(n for n in m["lens"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    pl.inputs["Transmission Weight"].default_value = 0.95
    pl.inputs["IOR"].default_value = 1.49
    pg = next(n for n in m["glass"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    pg.inputs["IOR"].default_value = 1.52
    m["gap"] = S.pbr("abs_gap", L.hexc("050607"), 0.6, var=0.0)
    m["pad"] = S.pbr("abs_pad", L.hexc("3a3532"), 0.85, bump=0.25)
    m["chrome"] = S.pbr("abs_chrome", L.hexc("d9dde2"), 0.12, metal=1.0, var=0.0)
    m["steel_bright"] = S.pbr("abs_steel_b", L.hexc("a7abb0"), 0.30, metal=1.0, var=0.04)
    m["rotor_dark"] = S.pbr("abs_rotor_dark", L.hexc("4a4c4f"), 0.6, metal=0.8, var=0.1)
    m["sensor"] = S.pbr("abs_sensor", L.hexc("1d1f22"), 0.45)
    m["letter"] = S.pbr("abs_letter", L.hexc("2e2f31"), 0.7, var=0.0)
    cg = glow_mat("abs_caliper_glass", (0, 0, 0), 0.0, base=(0.75, 0.12, 0.10), rough=0.2)
    p = next(n for n in cg.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Alpha"].default_value = 0.30
    m["caliper_glass"] = cg
    for key, src, alpha in (("rubber_x", "rubber", 0.10), ("rim_x", "rim", 0.14)):
        mm = m[src].copy()
        mm.name = "abs_%s" % key
        pp = next(n for n in mm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        pp.inputs["Alpha"].default_value = alpha
        pp.inputs["Roughness"].default_value = 0.9
        pp.inputs["Specular IOR Level"].default_value = 0.0
        pp.inputs["Metallic"].default_value = 0.0
        m[key] = mm
    for mm in (cg, m["rubber_x"], m["rim_x"]):
        try:
            mm.surface_render_method = "BLENDED"
        except Exception:
            pass
    # tread blocks on the rubber: wave bump across the tread
    nt = m["rubber"].node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "RINGS"
    wv.rings_direction = "X"
    wv.inputs["Scale"].default_value = 60.0
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.35
    bmp.inputs["Distance"].default_value = 0.002
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
    if not p.inputs["Normal"].is_linked:
        nt.links.new(bmp.outputs["Normal"], p.inputs["Normal"])
    m["skid"] = S.pbr("abs_skid2", L.hexc("101010"), 0.25, var=0.05)


# ------------------------------------------------------------------ views
def build(ctx, params):
    view = params["view"]
    sc = ctx.scene
    m = materials()
    extra_materials(m)
    world(m, view)
    if view in ("sensor", "release"):   # looking down at wet asphalt: kill the sun glint blob
        bpy.data.objects["abs_sun"].data.specular_factor = 0.08
    cam = make_cam(ctx)
    F = ctx.frames
    W = ctx.word_time

    rig = empty("abs_rig")
    hub = empty("abs_hub", HUB, parent=rig)
    extra_spins = []
    if view in ("hook", "outro"):
        car_body(m, rig)
        for k, (hx, hy) in enumerate(((-0.78, HUB[1]), (0.78, -1.25), (-0.78, -1.25))):
            h2 = empty("abs_hub%d" % k, (hx, hy, R_TYRE), parent=rig)
            if hx < 0:
                h2.rotation_euler = (0, 0, math.pi)
            w2 = wheel(m, h2, name="o%d" % k, sensor=False, brake=True, lettering=(hx > 0))
            extra_spins.append((w2["spin"], -1.0 if hx < 0 else 1.0))
    W0 = wheel(m, hub, name="fr", sensor=view in ("sensor", "release"), brake=True, xray=(view == "release"))
    steer, spin = W0["steer"], W0["spin"]
    cy, cz = W0["cal_yz"]
    ctrl_loc = (-0.62, 0.25, 0.25)
    if view in ("sensor", "release"):
        ctrl = controller(m, steer, ctrl_loc)
        line = tube("abs_line", [(-0.104, cy, cz), (-0.20, -0.05, 0.20), (-0.38, 0.12, 0.26),
                                 (-0.535, 0.24, 0.25)], 0.0035, m["fluid"], parent=steer)
        line["q_airborne"] = line["q_contact_ok"] = True
    S.anchor(ctx, "wheel", hub, (0.12, 0.0, R_TYRE + 0.02))
    calw = (HUB[0] - 0.04, HUB[1] + cy, HUB[2] + cz)

    if view == "hook":
        # Tracking alongside from above the right fender: the wheel is turned toward the cone, it locks after
        # 0.3 s, rubber streaks grow behind both right tyres, the cone comes up fast and the car goes straight by.
        steer.rotation_euler = (0, 0, math.radians(-16))
        extra_spins[0][0].parent.rotation_euler = (0, 0, math.radians(-16))
        t_lock = 0.3
        v_of = lambda t: max(2.2, 6.2 - 1.3 * t)   # noqa: E731
        frames = integrate(ctx, v_of, lambda t: 1.0 if t < t_lock else 0.0)
        y0 = CONE_XY[1] - 2.27 - 6.2 * 2.0 + 1.3 * 2.0 ** 2 / 2   # car's nose reaches the cone at ~2.0 s
        key_rig(rig, spin, frames, y0=y0, extra=extra_spins, spin0=0.6 + math.pi)
        d_lock = next(d for f, t, d, *_ in frames if t >= t_lock)
        for nm, wy in (("front", HUB[1]), ("rear", -1.25)):
            skid("abs_skid_%s" % nm, m, HUB[0], y0 + d_lock + wy, frames, d_lock, y0, wy)
        cone(m, CONE_XY)
        fn = cam_path([(0.0, (1.34, -0.15, 0.66), (0.74, 7.0, 0.05), 18),
                       (1.0, HOOK_CAM[0], HOOK_CAM[1], 18)])
        key_camera(ctx, cam, rig, frames, fn)
    elif view == "locked":
        steer.rotation_euler = (0, 0, math.radians(-25))
        v = 0.42
        frames = integrate(ctx, lambda t: v, lambda t: 0.0)
        y0 = -1.0
        key_rig(rig, spin, frames, y0=y0)
        hx, hy0 = HUB[0], y0 + HUB[1]
        skid("abs_skid", m, hx, hy0, frames, 0.0, y0, HUB[1])
        f_turn = W("turning", 0.45)
        yt = hy0 + v * (f_turn - 1) / ctx.fps + 0.40
        yaw = math.radians(-25)
        curve, px, py = [], hx, yt
        for i in range(70):
            curve.append((px, py, 0))
            ang = yaw * min(1.0, (i * 0.045) / 0.6) - 0.35 * max(0.0, i * 0.045 - 0.6)
            px -= math.sin(ang) * 0.045
            py += math.cos(ang) * 0.045
        path_line("abs_steer_path", curve, m["path_amber"], 0.05, f_turn, 24, dashed=3)
        f_car = W("car", 0.75)
        yc = hy0 + v * (f_car - 1) / ctx.fps + 0.40
        path_line("abs_true_path", [(hx, yc + 0.045 * i, 0) for i in range(70)], m["path_teal"], 0.06, f_car, 22)
        S.anchor(ctx, "locked", hub, (0.0, 0.0, R_TYRE + 0.05))
        fn = cam_path([(0.0, (1.30, 0.05, 1.30), (0.62, 2.30, 0.05), 30),
                       (1.0, (1.10, 0.35, 1.55), (0.55, 2.55, 0.0), 30)])
        key_camera(ctx, cam, rig, frames, fn)
    elif view == "sensor":
        f_lock = W("lockup", 0.62)
        t_lock = (f_lock - 1) / ctx.fps
        slip = lambda t: 1.0 - 0.55 * smooth(t / max(0.5, t_lock))   # noqa: E731
        frames = integrate(ctx, lambda t: 2.0, slip)
        key_rig(rig, spin, frames, y0=-4.0)
        se = W0["sensor_end"]
        wire_pts = [se, (se[0] - 0.06, se[1] + 0.02, se[2] - 0.01), (-0.30, 0.15, 0.00), (-0.48, 0.22, 0.10),
                    (-0.60, 0.25, 0.19)]
        wire = tube("abs_wire", wire_pts, 0.0024, m["wire"], parent=steer)
        wire["q_airborne"] = wire["q_contact_ok"] = True
        times, t = [], 0.6
        while t < ctx.duration - 0.6 and len(times) < 16:
            times.append(t)
            t += 0.36 / max(0.3, slip(t))
        pulse_train(ctx, m, steer, wire_pts, times, travel_s=0.5)
        keymat_emission(m["led"], [(1, TEAL, 4.0), (f_lock - 2, TEAL, 4.0), (f_lock + 3, AMBER, 10.0),
                                   (F, AMBER, 10.0)])
        keymat_emission(m["wire"], [(1, TEAL, 0.0), (10, TEAL, 0.4), (F, TEAL, 0.4)])
        S.anchor(ctx, "watches", W0["sensor"], (0, 0, 0))
        S.anchor(ctx, "controller", ctrl, (0, 0, 0.07))
        f_ctl = W("controller", 0.7)
        u_ctl = (f_ctl - 1) / max(1, F - 1)
        tip = W0["sensor_tip"]
        sens = (HUB[0] + tip[0], HUB[1] + tip[1], HUB[2] + tip[2])
        ctrlw = (HUB[0] + ctrl_loc[0], HUB[1] + ctrl_loc[1], HUB[2] + ctrl_loc[2])
        mid = tuple((a + b) / 2 for a, b in zip(sens, ctrlw))
        area_at("abs_key_s", rig, (0.25, 1.95, 0.75), sens, 18.0, 0.5)
        fn = cam_path([(0.0, (1.45, 2.05, 0.55), (0.80, 1.35, 0.33), 30),
                       (0.22, (1.18, 1.62, 0.46), (0.74, 1.32, 0.31), 34),
                       (0.40, (0.95, 2.45, 1.10), (0.70, 1.35, 0.30), 32),
                       (max(0.55, u_ctl - 0.05), (0.40, 1.95, 0.30), sens, 45),
                       (1.0, (0.10, 2.05, 0.62), mid, 32)])
        key_camera(ctx, cam, rig, frames, fn)
    elif view == "release":
        # X-ray tyre/rim: disc, caliper (translucent), pads, piston and fluid read clearly, key + rim lit.
        f_ease = W("eases", 0.55)
        f_turn = W("turning", 0.82)
        t_ease, t_turn = (f_ease - 1) / ctx.fps, (f_turn - 1) / ctx.fps
        slip = lambda t: smooth((t - t_ease) / max(0.3, t_turn - t_ease + 0.3))   # noqa: E731
        frames = integrate(ctx, lambda t: 1.6, slip)
        key_rig(rig, spin, frames, y0=-3.0)
        keymat_emission(m["fluid"], [(1, AMBER, 3.0), (f_ease - 3, AMBER, 3.0), (f_ease + 9, TEAL, 2.2),
                                     (F, TEAL, 2.2)])
        keymat_emission(m["led"], [(1, AMBER, 9.0), (f_ease - 3, AMBER, 9.0), (f_ease + 6, TEAL, 5.0),
                                   (F, TEAL, 5.0)])
        for o, dx in ((W0["pads"][0], 0.006), (W0["pads"][1], -0.006), (W0["piston"], -0.006),
                      (W0["chamber"], -0.003)):
            x0 = o.location.x
            o.keyframe_insert("location", frame=max(1, f_ease - 2))
            o.location.x = x0 + dx
            o.keyframe_insert("location", frame=f_ease + 10)
        S.anchor(ctx, "surprising", W0["caliper"], (-0.04, cy, cz))
        S.anchor(ctx, "eases", W0["caliper"], (-0.04, cy, cz))
        area_at("abs_key_r", rig, (0.20, 1.85, 1.05), calw, 12.0, 0.08, kind="POINT")
        area_at("abs_rim_r", rig, (0.95, 1.85, 1.10), calw, 9.0, 0.05, (0.85, 0.92, 1.0), kind="POINT")
        u_turn = (f_turn - 1) / max(1, F - 1)
        fn = cam_path([(0.0, (0.36, 0.78, 0.86), calw, 38),
                       (max(0.2, u_turn - 0.25), (0.36, 0.80, 0.84), calw, 40),
                       (1.0, (0.28, 0.40, 1.10), (0.74, 1.38, 0.42), 32)])
        key_camera(ctx, cam, rig, frames, fn)
    elif view == "outro":
        f_point = W("point", 0.45)
        cmat = W0["caliper"].data.materials[0].copy()
        W0["caliper"].data.materials[0] = cmat
        seq = []
        for k in range(4):
            fa = ctx.f(0.25 + k * 0.6)
            seq += [(fa, AMBER, 3.0), (fa + 9, AMBER, 0.15)]
        seq.append((F, AMBER, 0.0))
        keymat_emission(cmat, seq)
        v = 2.3
        radius = 8.5
        y_s = CONE_XY[1] - 1.0
        a_cone = math.atan2(CONE_XY[1] - y_s, radius - CONE_XY[0])
        t_cone = 11.9
        straight = v * t_cone - radius * a_cone
        y0 = y_s - straight

        def path(d):
            if d < straight:
                return 0.0, d, 0.0
            a = (d - straight) / radius
            return radius * (1 - math.cos(a)), straight + radius * math.sin(a), -a
        frames = integrate(ctx, lambda t: v, lambda t: 0.85 + 0.15 * smooth(t / 2.4), path)
        key_rig(rig, spin, frames, y0=y0, extra=extra_spins)
        steer_deg = -math.degrees(math.atan(2.6 / radius))
        f_in = ctx.f(max(0.5, (straight - 1.2) / v))
        h0 = extra_spins[0][0].parent
        for fr, deg in ((1, 0.0), (f_in, 0.0), (f_in + 18, steer_deg), (F, steer_deg)):
            for st in (steer, h0):
                st.rotation_euler = (0, 0, math.radians(deg))
                st.keyframe_insert("rotation_euler", frame=fr)
        cone(m, CONE_XY)
        pts = []
        d0 = (f_point - 1) / ctx.fps * v
        for i in range(90):
            x, y, yaw = path(d0 + i * 0.2)
            pts.append((x + HUB[0] * math.cos(yaw) - HUB[1] * math.sin(yaw),
                        y0 + y + HUB[0] * math.sin(yaw) + HUB[1] * math.cos(yaw), 0))
        path_line("abs_roll_path", pts, m["path_teal"], 0.07, f_point, max(20, F - f_point - 8), interp="LINEAR")
        u_pt = (f_point - 1) / max(1, F - 1)
        fn = cam_path([(0.0, (1.70, 1.85, 0.42), (0.80, 1.28, 0.42), 38),
                       (min(0.3, u_pt * 0.8), (2.5, 1.9, 0.60), (0.78, 1.40, 0.35), 28),
                       (0.62, (2.3, 0.9, 0.65), (0.78, 2.0, 0.30), 22),
                       (0.82, (1.6, 0.3, 0.62), (0.75, 3.0, 0.10), 18),
                       (1.0, HOOK_CAM[0], HOOK_CAM[1], 18)])
        key_camera(ctx, cam, rig, frames, fn)
    else:
        raise SystemExit("ed_abs: unknown view %r" % view)

    area_at("abs_fill", rig, (2.8, 0.6, 1.6), (0.78, 1.35, 0.33), 40.0, 2.0)
    if view == "sensor":
        area_at("abs_fill_in", rig, (-0.4, 0.9, 1.3), (0.6, 1.35, 0.3), 25.0, 1.2)
    sc.frame_set(1)
    print("ED_ABS", view, F, "frames", flush=True)


S.V2_BUILDERS["ed_abs"] = build
