"""Everyday Decoded: the milk that gets sent back (ep 2026-12-02-ed-13-milk-sent-back). v2 after chief review.

A continuous HTST pasteurizer in a dairy process room: "RAW MILK" constant-level (balance) tank -> timing pump ->
plate heat exchanger -> upward-sloping serpentine holding tube (glass sight runs, stainless bends, tri-clamps) ->
sensing chamber + indicating thermometer -> flow-diversion valve (FDD) -> forward line (finished side) or divert line
back to the balance tank. Brushed (anisotropic) stainless, hygienic tile floor with drain, silo tanks, hose, lights.
The product is white milk; the tracked slug is marked by two thin rings (teal), which turn red-orange when rejected.
Views: hook, tube, flow (same section twice), divert, outro. EEVEE. Quality v5 (assetlib floor/wall/HDRI).
Facts: FDA PMO 2023, 21 CFR 1240.61, ODA HTST guide, CFIA (see the episode sources).
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

import scene_lib as L
import scene_lib_v2 as S
import ed_abs as A

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(_ROOT, "pipeline", "quality"))
import assetlib as AL  # noqa: E402

TEAL = (0.0, 0.75, 0.62)
REJ = (1.0, 0.32, 0.04)          # rejected / sub-legal state
RED = (0.92, 0.12, 0.08)
CREAM = (0.97, 0.955, 0.90)
PIPE_R = 0.040
CORE_R = 0.031

# ------------------------------------------------------------------ layout (metres)
HT_X0, HT_X1 = 0.35, 2.95
HT_Z0, HT_DZ = 0.80, 0.24
N_RUNS = 5
SLOPE = 0.021                         # 2.1 cm per metre, continuously upward


def holding_tube():
    """Returns (runs, bends): lists of point lists. Runs are glass sight sections, bends stainless."""
    runs, bends = [], []
    z = HT_Z0
    for i in range(N_RUNS):
        xa, xb = (HT_X0, HT_X1) if i % 2 == 0 else (HT_X1, HT_X0)
        run = abs(xb - xa)
        runs.append([Vector((xa + (xb - xa) * k / 10, 0.0, z + SLOPE * run * k / 10)) for k in range(11)])
        z += SLOPE * run
        if i < N_RUNS - 1:
            sgn = 1 if i % 2 == 0 else -1
            zc = z + HT_DZ / 2
            bend = [runs[-1][-1]]
            for k in range(1, 8):
                a = -math.pi / 2 + math.pi * k / 8
                bend.append(Vector((xb + sgn * math.cos(a) * 0.11, 0.0, zc + math.sin(a) * HT_DZ / 2)))
            z += HT_DZ
            bend.append(Vector((xb, 0.0, z)))
            bends.append(bend)
    return runs, bends


RUNS, BENDS = holding_tube()
HT = []
for _i, _r in enumerate(RUNS):
    HT += _r if _i == 0 else _r[1:]
    if _i < len(BENDS):
        HT += BENDS[_i][1:-1]
HT_END = HT[-1]
SENSOR = HT_END + Vector((0.30, 0, 0))
VALVE = SENSOR + Vector((0.34, 0, 0))
TANK = Vector((4.45, 0.0, 0.0))        # RAW MILK balance tank, beside the valve (hook frame)
PUMP = Vector((-2.15, 0.85, 0.0))
PHE = Vector((-1.0, 0.0, 0.0))
# hook / landing frame: the valve and its two ports upper-left, the RAW MILK tank lower-right
HOOK_CAM = (Vector((VALVE.x + 0.42, -2.70, 1.95)), Vector((VALVE.x + 0.40, 0.0, 1.62)))


def inlet_pts():
    y = 0.85
    return [TANK + Vector((0.0, 0.25, 0.30)), Vector((TANK.x, y, 0.22)), Vector((PUMP.x + 0.35, y, 0.22)),
            PUMP + Vector((0.17, 0, 0.22)), PUMP + Vector((0.17, 0, 0.55)), Vector((PHE.x - 0.45, 0.0, 0.55)),
            Vector((PHE.x + 0.45, 0, 0.80)), Vector((HT_X0 - 0.22, 0, HT_Z0)), RUNS[0][0]]


def forward_pts():
    up = 2.62
    return [VALVE + Vector((0.07, 0, 0.0)), VALVE + Vector((0.20, 0, 0.12)), Vector((VALVE.x + 0.20, 0, up)),
            Vector((PHE.x + 0.25, 0, up)), Vector((PHE.x + 0.25, 0, 1.62))]


def divert_pts():
    return [VALVE + Vector((0, 0, -0.07)), VALVE + Vector((0, 0, -0.45)), Vector((VALVE.x, 0.0, 0.55)),
            Vector((TANK.x - 0.18, 0.0, 0.55)), Vector((TANK.x - 0.18, 0.0, 1.70)), Vector((TANK.x - 0.05, 0.0, 1.70))]


# ------------------------------------------------------------------ path sampling
class Path:
    def __init__(self, pts):
        self.p = [Vector(x) for x in pts]
        self.cum = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.cum.append(self.cum[-1] + (b - a).length)
        self.length = self.cum[-1]

    def at(self, s):
        s = max(0.0, min(self.length, s))
        for i in range(len(self.p) - 1):
            if s <= self.cum[i + 1] or i == len(self.p) - 2:
                seg = max(1e-9, self.cum[i + 1] - self.cum[i])
                u = max(0.0, min(1.0, (s - self.cum[i]) / seg))
                d = (self.p[i + 1] - self.p[i]).normalized()
                return self.p[i].lerp(self.p[i + 1], u), d
        return self.p[-1], Vector((1, 0, 0))


# ------------------------------------------------------------------ materials
def brushed(name, color, rough=0.24, aniso=0.65):
    m = S.pbr(name, color, rough, metal=1.0, var=0.03)
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for key, val in (("Anisotropic", aniso), ("Anisotropic Rotation", 0.0)):
        if key in p.inputs:
            p.inputs[key].default_value = val
    nt = m.node_tree                                   # fine brushing streaks along the part's X axis
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 220.0, 220.0)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 6.0
    nz.inputs["Detail"].default_value = 2.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.06
    bp.inputs["Distance"].default_value = 0.0005
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    if not p.inputs["Normal"].is_linked:
        nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    return m


def materials():
    hexc = L.hexc
    m = {}
    m["steel"] = brushed("mk_steel", hexc("c6cbd0"))
    m["steel_hi"] = brushed("mk_steel_hi", hexc("d8dce0"), rough=0.16, aniso=0.75)
    m["steel_dark"] = brushed("mk_steel_d", hexc("8b9096"), rough=0.32)
    m["plate"] = brushed("mk_plate", hexc("b8bdc2"), rough=0.26)
    m["gasket"] = S.pbr("mk_gasket", hexc("1d6f9e"), 0.55)
    m["frame"] = S.pbr("mk_frame", hexc("2f5d7c"), 0.40, coat=0.4)
    m["black"] = S.pbr("mk_black", hexc("17181a"), 0.5)
    m["white"] = S.pbr("mk_white", hexc("eceae4"), 0.45)
    m["dial"] = S.pbr("mk_dial", hexc("f6f4ee"), 0.35, var=0.0)
    m["hose"] = S.pbr("mk_hose", hexc("2a5d8f"), 0.55, bump=0.1)
    m["labelbg"] = S.pbr("mk_labelbg", hexc("1d3b5c"), 0.5, var=0.0)
    m["labeltx"] = A.glow_mat("mk_labeltx", (1, 1, 1), 0.2, base=(0.97, 0.97, 0.95), rough=0.5)
    m["milk"] = A.glow_mat("mk_milk", (1.0, 0.98, 0.93), 0.15, base=CREAM, rough=0.35)
    m["slug"] = A.glow_mat("mk_slug", (1.0, 0.99, 0.96), 0.55, base=CREAM, rough=0.3)
    m["ring"] = A.glow_mat("mk_ring", TEAL, 2.2, base=TEAL)
    m["glass"] = A.glow_mat("mk_glass", (0, 0, 0), 0.0, base=(0.88, 0.93, 0.96), rough=0.05)
    pg = next(n for n in m["glass"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    pg.inputs["Alpha"].default_value = 0.16
    pg.inputs["Specular IOR Level"].default_value = 0.35
    try:
        m["glass"].surface_render_method = "BLENDED"
    except Exception:
        pass
    m["teal"] = A.glow_mat("mk_teal", TEAL, 1.0, base=(0.0, 0.62, 0.52))
    m["rej"] = A.glow_mat("mk_rej", REJ, 1.1, base=(1.0, 0.36, 0.02))
    m["red"] = A.glow_mat("mk_red", RED, 1.6, base=RED)
    m["needle"] = S.pbr("mk_needle", hexc("c22a1b"), 0.4, var=0.0)
    m["lamp"] = A.glow_mat("mk_lamp", (1, 0.98, 0.94), 7.0, base=(1, 1, 1))
    return m


# ------------------------------------------------------------------ small parts
def text_obj(name, body, size, mat, loc, rot=(math.radians(90), 0, 0), extrude=0.002, align="CENTER"):
    td = bpy.data.curves.new(name, "FONT")
    td.body = body
    td.size = size
    td.extrude = extrude
    td.align_x = align
    td.align_y = "CENTER"
    td.materials.append(mat)
    o = A._link(bpy.data.objects.new(name, td))
    o.location = loc
    o.rotation_euler = rot
    o["q_airborne"] = o["q_contact_ok"] = True
    return o


def label(name, body, m, loc, w, h=0.13, size=0.075):
    """Front-facing (-Y) label plate with white text."""
    pl = A.box(name + "_plate", (w, 0.008, h), loc, m["labelbg"], bevel=0.006)
    pl["q_airborne"] = pl["q_contact_ok"] = True
    text_obj(name + "_txt", body, size, m["labeltx"], Vector(loc) + Vector((0, -0.006, 0)))
    return pl


def triclamp(name, loc, direction, m, r=PIPE_R):
    """Sanitary tri-clamp: two ferrule flanges + the clamp band and its wing nut."""
    d = Vector(direction).normalized()
    q = d.to_track_quat("X", "Z")
    root = A.empty(name, loc)
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = q
    fl = A.lathe(name + "_fl", [(r * 0.95, -0.016), (r * 1.42, -0.012), (r * 1.42, 0.012), (r * 0.95, 0.016)],
                 [m["steel_hi"]], seg=28, closed=True)
    fl.parent = root
    band = A.lathe(name + "_band", [(r * 1.42, -0.010), (r * 1.58, -0.008), (r * 1.58, 0.008), (r * 1.42, 0.010)],
                   [m["steel_dark"]], seg=28, closed=True)
    band.parent = root
    nut = A.box(name + "_nut", (0.012, 0.028, 0.022), (0, 0, r * 1.75), m["steel_dark"], bevel=0.003, parent=root)
    for o in (fl, band, nut):
        o["q_airborne"] = o["q_contact_ok"] = True
    return root


def line(name, pts, m, glass=False, clamps=True, r=PIPE_R):
    """Stainless sanitary line (or glass sight section with a milk core) with tri-clamps at the joints."""
    pts = [Vector(p) for p in pts]
    if glass:
        A.tube(name + "_glass", pts, r, m["glass"], seg=18)["q_contact_ok"] = True
        A.tube(name + "_milk", pts, CORE_R if r == PIPE_R else r * 0.78, m["milk"], seg=14)["q_contact_ok"] = True
    else:
        A.tube(name, pts, r, m["steel"], seg=18)["q_contact_ok"] = True
    if clamps:
        for i in (0, len(pts) - 1) if glass else range(1, len(pts) - 1):
            j = i + 1 if i + 1 < len(pts) else i - 1
            triclamp("%s_tc%d" % (name, i), pts[i], pts[j] - pts[i], m, r)
    for o in bpy.data.objects:
        if o.name.startswith(name):
            o["q_airborne"] = True
            o["q_contact_ok"] = True


def silo(name, m, loc, r, h, label_txt=None, sight=True, wheel=False):
    """Stainless vertical tank: shell, welded seam rings, dished top, legs, manway, sight glass, optional label."""
    x, y = loc[0], loc[1]
    z0 = 0.45
    prof = [(0.0, z0 - 0.12), (r * 0.6, z0 - 0.08), (r, z0 + 0.06), (r, z0 + h), (r * 0.7, z0 + h + 0.16),
            (0.0, z0 + h + 0.22)]
    sh = A.lathe(name, prof, [m["steel"]], seg=64)
    sh.rotation_euler = (0, math.radians(-90), 0)
    sh.location = (x, y, 0)
    sh["q_airborne"] = True            # carried by its four legs
    for k in range(1, 4):                                  # welded seams
        zz = z0 + 0.06 + h * k / 4
        sm = A.lathe(name + "_seam%d" % k, [(r + 0.002, zz - 0.006), (r + 0.006, zz), (r + 0.002, zz + 0.006)],
                     [m["steel_hi"]], seg=64)
        sm.rotation_euler = (0, math.radians(-90), 0)
        sm.location = (x, y, 0)
    for k in range(4):
        a = 2 * math.pi * k / 4 + math.pi / 4
        A.cyl(name + "_leg%d" % k, 0.035, z0 + 0.06, m["steel_dark"],
              loc=(x + r * 0.85 * math.cos(a), y + r * 0.85 * math.sin(a), (z0 + 0.06) / 2),
              rot=(0, math.radians(90), 0))
    if sight:                                              # sight glass strip with the milk level
        A.box(name + "_sight", (0.06, 0.02, h * 0.55), (x, y - r - 0.012, z0 + h * 0.42), m["glass"])
        A.box(name + "_sight_milk", (0.045, 0.012, h * 0.38), (x, y - r - 0.008, z0 + h * 0.34), m["milk"])
        A.box(name + "_sight_frame", (0.09, 0.012, h * 0.58), (x, y - r - 0.004, z0 + h * 0.42), m["steel_dark"],
              bevel=0.004)
    A.cyl(name + "_manway", r * 0.28, 0.04, m["steel_hi"], loc=(x + r * 0.55, y - r * 0.6, z0 + h + 0.12),
          rot=(0, math.radians(-25), math.radians(35)))
    if wheel:
        handwheel(name + "_hw", m, (x - r * 0.75, y - r * 0.65, z0 + 0.25), (0, -1, 0))
    if label_txt:
        label(name + "_lab", label_txt, m, (x, y - r - 0.02, z0 + h * 0.80), r * 1.3, h=0.16, size=0.10)
    for o in bpy.data.objects:
        if o.name.startswith(name) and o.type in ("MESH", "FONT"):
            o["q_contact_ok"] = True
            if "_leg" not in o.name:
                o["q_airborne"] = True


def handwheel(name, m, loc, facing):
    root = A.empty(name, loc)
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = Vector(facing).to_track_quat("X", "Z")
    rim = A.lathe(name + "_rim", [(0.085, -0.008), (0.095, -0.008), (0.095, 0.008), (0.085, 0.008)],
                  [m["frame"]], seg=40, closed=True)
    rim.parent = root
    for k in range(3):
        a = 2 * math.pi * k / 3
        A.box(name + "_sp%d" % k, (0.008, 0.012, 0.09), (0, 0.045 * math.cos(a), 0.045 * math.sin(a)), m["frame"],
              parent=root, rot=(a - math.pi / 2, 0, 0))
    A.cyl(name + "_stem", 0.012, 0.12, m["steel"], loc=(-0.06, 0, 0), parent=root)
    for o in A._descendants(root):
        o["q_airborne"] = o["q_contact_ok"] = True


# ------------------------------------------------------------------ room + plant
def room(m):
    try:
        AL.set_hdri("studio_small_08", strength=0.55, rotation_deg=40, background_strength=0.45)
    except Exception as ex:
        print("[ed_milk] HDRI fallback:", ex)
    bm = bmesh.new()
    for x, y in ((-8, -8), (8, -8), (8, 4), (-8, 4)):
        bm.verts.new((x, y, 0.0))
    bm.faces.new(bm.verts)
    fl = A._mesh("mk_floor", bm, [], smooth=False)
    fl["q_ground"] = True
    try:
        AL.apply_pbr(fl, "granite_tile", scale=0.6, wetness=0.25, tint="#d9d6cf")
    except Exception as ex:
        print("[ed_milk] floor fallback:", ex)
        fl.data.materials.append(S.pbr("mk_floorc", L.hexc("b9bcba"), 0.3))
    wall = A.box("mk_wall", (16.0, 0.2, 5.0), (0, 2.6, 2.5), None)
    wall["q_airborne"] = wall["q_contact_ok"] = True
    try:
        AL.apply_pbr(wall, "white_plaster_02", scale=1.0, tint="#f3f3ef")
    except Exception:
        wall.data.materials.append(m["white"])
    tiles = A.box("mk_wainscot", (16.0, 0.03, 1.6), (0, 2.49, 0.8), None)
    tiles["q_airborne"] = tiles["q_contact_ok"] = True
    try:
        AL.apply_pbr(tiles, "interior_tiles", scale=0.6, tint="#eef0ee")
    except Exception:
        tiles.data.materials.append(m["white"])
    for i, (x, y) in enumerate(((1.6, -0.9), (-2.6, -0.4))):      # floor drains (grate + slots)
        g = A.box("mk_drain%d" % i, (0.34, 0.34, 0.012), (x, y, 0.006), m["steel_dark"], bevel=0.004)
        g["q_contact_ok"] = True
        for k in range(6):
            sl = A.box("mk_drain%d_slot%d" % (i, k), (0.26, 0.018, 0.004), (x, y - 0.12 + k * 0.048, 0.0125),
                       m["black"])
            sl["q_contact_ok"] = True
    for i, x in enumerate((-4.2, -1.0, 2.2, 5.2)):                  # ceiling fixtures
        lp = A.box("mk_lamp_%d" % i, (1.3, 0.30, 0.05), (x, 0.3, 4.3), m["lamp"])
        hs = A.box("mk_lamph_%d" % i, (1.36, 0.36, 0.06), (x, 0.3, 4.35), m["steel_dark"])
        lp["q_airborne"] = hs["q_airborne"] = True
        ar = bpy.data.objects.new("mk_area_%d" % i, bpy.data.lights.new("mk_area_%d" % i, "AREA"))
        ar.data.energy, ar.data.size = 300.0, 1.4
        ar.location = (x, 0.3, 4.2)
        A._link(ar)
    for i, x in enumerate((-3.0, 1.0, 4.9)):                        # wall lamps (scale cue)
        wl = A.box("mk_wlamp_%d" % i, (0.30, 0.10, 0.10), (x, 2.45, 2.55), m["lamp"], bevel=0.02)
        wl["q_airborne"] = wl["q_contact_ok"] = True
    pts = []                                                       # hose coiled on the floor near the drain
    for k in range(80):
        a = k * 0.16
        rr = 0.32 - 0.0022 * k
        pts.append((1.35 + rr * math.cos(a), -1.05 + rr * math.sin(a), 0.028))
    pts += [(1.70, -0.65, 0.028), (2.2, 0.0, 0.028), (2.7, 1.4, 0.028), (2.75, 2.35, 0.6)]
    h = A.tube("mk_hose", pts, 0.026, m["hose"], seg=12)
    h["q_contact_ok"] = True
    h["q_airborne"] = True


def equipment(m):
    silo("mk_tank", m, (TANK.x, TANK.y), 0.42, 1.10, label_txt="RAW MILK", wheel=False)
    silo("mk_silo1", m, (5.9, 1.6), 0.95, 3.0, label_txt="SILO 2", wheel=True)
    silo("mk_silo0", m, (-4.6, 1.5), 0.95, 3.0, label_txt="SILO 1", wheel=True)
    A.box("mk_pump_base", (0.55, 0.36, 0.12), (PUMP.x, PUMP.y, 0.06), m["steel_dark"], bevel=0.01)
    A.cyl("mk_pump_motor", 0.12, 0.34, m["frame"], loc=(PUMP.x - 0.08, PUMP.y, 0.24))
    A.cyl("mk_pump_head", 0.10, 0.12, m["steel_hi"], loc=(PUMP.x + 0.17, PUMP.y, 0.22))
    A.box("mk_pump_seal", (0.05, 0.05, 0.03), (PUMP.x + 0.17, PUMP.y, 0.333), m["red"], bevel=0.005)
    label("mk_pump_lab", "TIMING PUMP", m, (PUMP.x, PUMP.y - 0.19, 0.40), 0.42, h=0.08, size=0.045)
    A.box("mk_phe_head", (0.10, 0.62, 1.55), (PHE.x - 0.55, 0, 0.88), m["frame"], bevel=0.015)
    A.box("mk_phe_follow", (0.08, 0.62, 1.55), (PHE.x + 0.55, 0, 0.88), m["frame"], bevel=0.015)
    for k in range(36):
        x = PHE.x - 0.46 + k * 0.026
        A.box("mk_phe_plate%02d" % k, (0.014, 0.56, 1.42), (x, 0, 0.88), m["plate"], bevel=0.004)
        A.box("mk_phe_gasket%02d" % k, (0.018, 0.57, 0.012), (x, 0, 0.18 + (k % 2) * 1.40), m["gasket"])
    for zz in (0.12, 1.64):
        A.cyl("mk_phe_bar_%s" % zz, 0.02, 1.25, m["steel_hi"], loc=(PHE.x, 0, zz))
    A.box("mk_phe_foot", (1.30, 0.70, 0.06), (PHE.x, 0, 0.03), m["steel_dark"])
    label("mk_phe_lab", "HEAT / COOL", m, (PHE.x - 0.55, -0.32, 1.45), 0.30, h=0.08, size=0.042)
    for x in (HT_X0 + 0.12, (HT_X0 + HT_X1) / 2, HT_X1 - 0.12):
        top = HT_Z0 + N_RUNS * HT_DZ + 0.2
        A.box("mk_ht_post_%s" % x, (0.05, 0.05, top), (x, 0.09, top / 2), m["steel_dark"])
        for k in range(N_RUNS):
            zz = HT_Z0 + k * (HT_DZ + SLOPE * (HT_X1 - HT_X0)) + SLOPE * abs(x - (HT_X0 if k % 2 == 0 else HT_X1))
            A.box("mk_ht_hanger_%s_%d" % (x, k), (0.025, 0.09, 0.02), (x, 0.045, zz - PIPE_R - 0.012),
                  m["steel_dark"])
    label("mk_ht_lab", "HOLDING TUBE", m, ((HT_X0 + HT_X1) / 2, 0.07, HT_Z0 - 0.22), 0.6, h=0.09, size=0.05)
    for o in bpy.data.objects:
        if o.name.startswith("mk_") and o.type in ("MESH", "FONT"):
            o["q_contact_ok"] = True
        if o.name.startswith(("mk_phe_plate", "mk_phe_gasket", "mk_phe_bar", "mk_ht_hanger", "mk_pump_lab",
                              "mk_phe_lab", "mk_ht_lab")):
            o["q_airborne"] = True


def gauge(m, loc):
    """Indicating thermometer facing -Y: case, white face, teal (legal) and red (sub-legal) zones, needle."""
    root = A.empty("mk_gauge", loc)
    A.cyl("mk_gauge_stem", 0.012, 0.16, m["steel"], loc=(0, 0.0, -0.10), rot=(0, math.radians(90), 0), parent=root)
    hs = A.lathe("mk_gauge_case", [(0.0, -0.02), (0.085, -0.02), (0.09, 0.0), (0.085, 0.02), (0.0, 0.02)],
                 [m["steel_hi"]], seg=40)
    hs.rotation_euler = (0, 0, math.radians(90))
    hs.parent = root
    A.cyl("mk_gauge_face", 0.078, 0.004, m["dial"], loc=(0, -0.021, 0), rot=(0, 0, math.radians(90)), parent=root)
    for nm, a0, a1, mat in (("ok", -10, 80, m["teal"]), ("low", -80, -12, m["red"])):
        cu = bpy.data.curves.new("mk_gz_" + nm, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.006
        sp = cu.splines.new("POLY")
        sp.points.add(20)
        for i in range(21):
            a = math.radians(a0 + (a1 - a0) * i / 20)
            sp.points[i].co = (0.062 * math.sin(a), -0.024, 0.062 * math.cos(a), 1)
        cu.materials.append(mat)
        zo = A._link(bpy.data.objects.new("mk_gz_" + nm, cu))
        zo.parent = root
    text_obj("mk_gauge_unit", "°F", 0.018, m["black"], (0, -0.025, -0.035)).parent = root
    lim = math.radians(-11)                             # legal limit at the teal/red boundary
    A.box("mk_gauge_limit", (0.004, 0.004, 0.026), (0.062 * math.sin(lim), -0.026, 0.062 * math.cos(lim)),
          m["black"], parent=root, rot=(0, lim, 0))
    text_obj("mk_gauge_161", "161 °F", 0.015, m["black"], (0.036 * math.sin(lim) - 0.004, -0.026,
             0.036 * math.cos(lim) + 0.004)).parent = root
    pivot = A.empty("mk_needle_pivot", (0, -0.027, 0), parent=root)
    A.box("mk_needle", (0.004, 0.003, 0.064), (0, 0, 0.03), m["needle"], parent=pivot)
    for o in A._descendants(root):
        o["q_airborne"] = o["q_contact_ok"] = True
    return pivot


def valve(m):
    """Flow-diversion valve: body, actuator, control head, a flag showing the port in use."""
    root = A.empty("mk_fdd", VALVE)
    A.lathe("mk_fdd_body", [(0.0, -0.085), (0.065, -0.085), (0.08, 0.0), (0.065, 0.085), (0.0, 0.085)],
            [m["steel_hi"]], seg=32).parent = root
    A.cyl("mk_fdd_act", 0.075, 0.24, m["steel"], loc=(0, 0, 0.21), rot=(0, math.radians(90), 0), parent=root)
    A.box("mk_fdd_head", (0.17, 0.17, 0.06), (0, 0, 0.36), m["black"], bevel=0.012, parent=root)
    flag_p = A.empty("mk_fdd_flagp", (0, -0.088, 0.36), parent=root)
    flag = A.box("mk_fdd_flag", (0.17, 0.012, 0.038), (0.065, 0, 0), A.glow_mat("mk_flag", TEAL, 2.5, base=TEAL),
                 bevel=0.004, parent=flag_p)
    A.cyl("mk_fdd_stem", 0.012, 0.10, m["steel"], loc=(0, 0, 0.10), rot=(0, math.radians(90), 0), parent=root)
    label("mk_fdd_lab", "DIVERT VALVE", m, (VALVE.x, VALVE.y - 0.10, VALVE.z + 0.47), 0.34, h=0.07, size=0.04)
    for o in A._descendants(root):
        o["q_airborne"] = o["q_contact_ok"] = True
    return flag_p, flag


def stopwatch(name, m, loc, size=0.11):
    """Stopwatch facing -Y: face, 12 ticks, red '15 s' target at 12 o'clock, crown + pusher, teal fill arc."""
    root = A.empty(name, loc)
    face = A.lathe(name + "_face", [(0.0, -0.004), (size, -0.004), (size, 0.004), (0.0, 0.004)], [m["dial"]],
                   seg=48, closed=True)
    face.rotation_euler = (0, 0, math.radians(90))
    face.parent = root
    rim = A.lathe(name + "_rim", [(size, -0.014), (size * 1.12, -0.014), (size * 1.12, 0.014), (size, 0.014)],
                  [m["steel_hi"]], seg=48, closed=True)
    rim.rotation_euler = (0, 0, math.radians(90))
    rim.parent = root
    A.cyl(name + "_crown", size * 0.13, size * 0.25, m["steel_hi"], loc=(0, 0, size * 1.30),
          rot=(0, math.radians(90), 0), parent=root)
    A.cyl(name + "_crowncap", size * 0.18, size * 0.07, m["steel_dark"], loc=(0, 0, size * 1.45),
          rot=(0, math.radians(90), 0), parent=root)
    A.box(name + "_pusher", (size * 0.12, size * 0.12, size * 0.2), (size * 0.85, 0, size * 0.92), m["steel_hi"],
          parent=root, rot=(0, math.radians(-40), 0))
    for k in range(12):
        a = 2 * math.pi * k / 12
        big = k == 0
        A.box(name + "_tick%d" % k, (size * (0.05 if big else 0.03), 0.003, size * (0.20 if big else 0.12)),
              (size * 0.82 * math.sin(a), -0.006, size * 0.82 * math.cos(a)), m["red"] if big else m["black"],
              parent=root, rot=(0, a, 0))
    text_obj(name + "_target", "15 s", size * 0.24, m["needle"], (0, -0.007, size * 0.52)).parent = root
    cu = bpy.data.curves.new(name + "_arc", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = size * 0.07
    sp = cu.splines.new("POLY")
    n = 64
    sp.points.add(n)
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        sp.points[i].co = (size * 0.64 * math.sin(a), -0.008, size * 0.64 * math.cos(a), 1)
    cu.materials.append(m["teal"])
    cu.bevel_factor_end = 0.0
    arc = A._link(bpy.data.objects.new(name + "_arcobj", cu))
    arc.parent = root
    hand_p = A.empty(name + "_handp", (0, -0.009, 0), parent=root)
    A.box(name + "_hand", (0.003, 0.002, size * 0.72), (0, 0, size * 0.33), m["black"], parent=hand_p)
    for o in A._descendants(root):
        o["q_airborne"] = o["q_contact_ok"] = True
    return root, cu, hand_p


def key_watch(cu, hand_p, keys):
    for fr, v in keys:
        v = max(0.0, min(1.0, v))
        cu.bevel_factor_end = v
        cu.keyframe_insert("bevel_factor_end", frame=fr)
        hand_p.rotation_euler = (0, 2 * math.pi * v, 0)
        hand_p.keyframe_insert("rotation_euler", frame=fr)
    A._linear(hand_p)


def slug(name, m, path, s_of_f, frames, rings=True, length=0.30, radius=None, ring_mat=None, glow_mat=None):
    """The tracked slug of milk: a white glowing capsule inside the core + two thin marker rings."""
    radius = radius or CORE_R * 1.04
    beads = []
    n = 9
    for k in range(n):
        o = bpy.data.objects.new("%s_b%d" % (name, k), bpy.data.meshes.new("%s_b%d" % (name, k)))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=radius)
        bm.to_mesh(o.data)
        bm.free()
        o.data.materials.append(glow_mat or m["slug"])
        A._link(o)
        o["q_fx"] = True
        beads.append(o)
    rs = []
    if rings:
        for k in range(2):
            r = A.lathe("%s_ring%d" % (name, k), [(radius * 1.10, -0.007), (radius * 1.30, -0.007),
                                                  (radius * 1.30, 0.007), (radius * 1.10, 0.007)],
                        [ring_mat or m["ring"]], seg=32, closed=True)
            r.rotation_mode = "QUATERNION"
            r["q_fx"] = True
            rs.append(r)
    for f in range(1, frames + 1):
        s = s_of_f(f)
        for k, o in enumerate(beads):
            p, _ = path.at(s - k * length / (n - 1))
            o.location = p
            o.keyframe_insert("location", frame=f)
        for k, r in enumerate(rs):
            p, d = path.at(s + 0.02 - k * (length + 0.04))
            r.location = p
            r.rotation_quaternion = d.to_track_quat("X", "Z")
            r.keyframe_insert("location", frame=f)
            r.keyframe_insert("rotation_quaternion", frame=f)
    for o in beads + rs:
        A._linear(o)
    return beads, rs


def trail(name, pts, mat, keys, r=None):
    o = A.tube(name, pts, r or PIPE_R * 1.10, mat, seg=14)
    o["q_fx"] = True
    for fr, v in keys:
        o.data.bevel_factor_end = max(0.0, min(1.0, v))
        o.data.keyframe_insert("bevel_factor_end", frame=fr)
    return o


def cam_keys(ctx, cam, fn):
    for f in range(1, ctx.frames + 1):
        u = (f - 1) / max(1, ctx.frames - 1)
        p, q, lens = fn(u)
        cam.location = p
        cam.rotation_euler = (Vector(q) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    A._linear(cam)


def build_plant(m):
    room(m)
    equipment(m)
    line("mk_inlet", inlet_pts(), m)
    for i, run in enumerate(RUNS):                      # stainless runs with a glass sight section mid-run
        line("mk_ht_runA%d" % i, run[:3], m, clamps=False)
        line("mk_ht_run%d" % i, run[2:9], m, glass=True)
        line("mk_ht_runB%d" % i, run[8:], m, clamps=False)
    for i, bend in enumerate(BENDS):
        line("mk_ht_bend%d" % i, bend, m, clamps=False)
    line("mk_fwd", forward_pts(), m)
    dv = divert_pts()
    line("mk_div_sight", dv[:3], m, glass=True)          # sight section right after the valve
    line("mk_div", dv[2:], m)
    line("mk_link_sensor", [HT_END, SENSOR, VALVE], m, clamps=False)
    A.cyl("mk_sense_body", 0.055, 0.15, m["steel_hi"], loc=(SENSOR.x, 0, SENSOR.z))["q_airborne"] = True
    needle = gauge(m, SENSOR + Vector((0, -0.12, 0.17)))
    rec = A.box("mk_recorder", (0.34, 0.10, 0.40), (SENSOR.x - 0.05, 0.55, SENSOR.z + 0.42), m["white"], bevel=0.02)
    rec["q_airborne"] = rec["q_contact_ok"] = True
    label("mk_rec_lab", "RECORDER", m, (SENSOR.x - 0.05, 0.49, SENSOR.z + 0.60), 0.28, h=0.06, size=0.035)
    label("mk_fwd_lab", "PASTEURIZED", m, (VALVE.x + 0.20, -0.06, VALVE.z + 0.34), 0.34, h=0.07, size=0.038)
    flag_p, flag = valve(m)
    return needle, flag_p, flag


# ------------------------------------------------------------------ views
def build(ctx, params):
    view = params["view"]
    sc = ctx.scene
    m = materials()
    F, W = ctx.frames, ctx.word_time
    cam = A.make_cam(ctx, 35)
    needle, flag_p, flag = build_plant(m)
    ht, fw, dv = Path(HT), Path(forward_pts()), Path(divert_pts())
    S.anchor(ctx, "tube", bpy.data.objects["mk_fdd"], tuple(RUNS[2][5] - VALVE))
    S.anchor(ctx, "valve", bpy.data.objects["mk_fdd"], (0, 0, 0.36))
    S.anchor(ctx, "fwd", bpy.data.objects["mk_fdd"], (0.20, 0, 0.55))
    S.anchor(ctx, "div", bpy.data.objects["mk_fdd"], (0.0, 0, -0.75))
    rest, low = math.radians(40), math.radians(-50)

    def needle_at(fr, ang):
        needle.rotation_euler = (0, ang, 0)
        needle.keyframe_insert("rotation_euler", frame=fr)

    def flag_at(fr, divert):
        flag_p.rotation_euler = (math.radians(90) if divert else 0.0, 0, 0)
        flag_p.keyframe_insert("rotation_euler", frame=fr)

    def reject(mats, f_snap):
        for mt, col, st in mats:
            A.keymat_emission(mt, [(1, col, st), (f_snap - 2, col, st), (f_snap + 8, REJ, 2.4), (F, REJ, 2.4)])

    if view in ("hook", "divert"):
        f_snap = ctx.f(0.55) if view == "hook" else W("falls", 0.45)
        f_arrive = f_snap - 6
        v = 0.50 if view == "hook" else 0.38
        full = Path(HT + [SENSOR, VALVE] + divert_pts()[1:])
        s_valve = ht.length + (SENSOR - HT_END).length + (VALVE - SENSOR).length
        ring_m = A.glow_mat("mk_ring_h", TEAL, 2.2, base=TEAL)
        slug("mk_slug", m, full, lambda f: s_valve + v * (f - f_arrive) / ctx.fps, F, ring_mat=ring_m)
        reject([(ring_m, TEAL, 2.2)], f_snap)
        trail("mk_trail_dv", divert_pts(), m["rej"],
              [(1, 0.0), (f_arrive, 0.0), (f_arrive + int(dv.length / v * ctx.fps), 1.0)])
        trail("mk_trail_fw", forward_pts(), m["teal"], [(1, 1.0)], r=PIPE_R * 1.06)
        needle_at(1, rest)
        needle_at(max(2, f_snap - 14), rest if view == "divert" else low)
        needle_at(f_snap - 4, low)
        flag_at(1, False)
        flag_at(f_snap - 1, False)
        flag_at(f_snap + 3, True)
        A.keymat_emission(flag.data.materials[0], [(1, TEAL, 2.5), (f_snap - 2, TEAL, 2.5), (f_snap + 8, RED, 3.0),
                                                   (F, RED, 3.0)])
        if view == "hook":
            fn = A.cam_path([(0.0, HOOK_CAM[0], HOOK_CAM[1], 22),
                             (1.0, HOOK_CAM[0] + Vector((0.08, 0.22, -0.06)), HOOK_CAM[1] + Vector((0.02, 0, -0.04)), 22)])
        else:
            fn = A.cam_path([(0.0, SENSOR + Vector((-0.25, -0.75, 0.25)), SENSOR + Vector((0.0, -0.12, 0.15)), 34),
                             (0.45, SENSOR + Vector((-0.05, -0.62, 0.22)), SENSOR + Vector((0.02, -0.12, 0.15)), 38),
                             (1.0, HOOK_CAM[0], HOOK_CAM[1], 22)])
        cam_keys(ctx, cam, fn)
    elif view == "tube":
        s0, s1 = 0.3, ht.length * 0.72
        par_s = lambda f: s0 + (s1 - s0) * (f - 1) / max(1, F - 1)   # noqa: E731
        slug("mk_slug", m, ht, par_s, F)
        ck, cu, hand = stopwatch("mk_watch", m, (0, 0, 0), size=0.09)
        tag = bpy.data.objects.new("mk_tube_tag", None)   # label anchor rides with the slug, steady in frame
        A._link(tag)
        for f in range(1, F + 1):
            p, _ = ht.at(par_s(f))
            ck.location = p + Vector((0.0, -0.10, 0.20))
            ck.keyframe_insert("location", frame=f)
            tag.location = p + Vector((0.0, -0.06, -0.02))
            tag.keyframe_insert("location", frame=f)
        A._linear(ck)
        A._linear(tag)
        S.anchor(ctx, "tube", tag, (0, 0, 0))
        key_watch(cu, hand, [(1, 0.0), (F, 1.0)])
        needle_at(1, rest)
        flag_at(1, False)

        def fn(u):
            p, _ = ht.at(par_s(1 + u * (F - 1)))
            return p + Vector((0.05, -0.95, 0.22)), p + Vector((0.0, 0, 0.11)), 30
        cam_keys(ctx, cam, fn)
    elif view == "flow":
        y = -3.0
        f0 = 12
        for i, (x, rate, nm) in enumerate(((-0.34, 1.0, "slow"), (0.34, 1.75, "fast"))):
            bot, top = 0.42, 2.10
            A.box("mk_cmp_foot%d" % i, (0.24, 0.24, 0.05), (x, y, 0.025), m["steel_dark"], bevel=0.01)
            line("mk_cmp_low%d" % i, [Vector((x, y, 0.05)), Vector((x, y, bot))], m, clamps=False, r=0.07)
            line("mk_cmp_glass%d" % i, [Vector((x, y, bot)), Vector((x, y, top))], m, glass=True, r=0.07)
            line("mk_cmp_cap%d" % i, [Vector((x, y, top)), Vector((x, y, top + 0.12))], m, clamps=False, r=0.07)
            label("mk_cmp_lab%d" % i, "SLOW FLOW" if nm == "slow" else "FAST FLOW", m, (x, y - 0.08, 0.26), 0.30,
                  h=0.07, size=0.040)
            pth = Path([Vector((x, y, bot + 0.05)), Vector((x, y, top - 0.02))])
            dur = (F - f0 - 30) / rate
            s_of = lambda f, pth=pth, dur=dur: pth.length * min(1.0, max(0.0, (f - f0) / dur))   # noqa: E731
            slug("mk_cmp_slug%d" % i, m, pth, s_of, F, radius=0.056, length=0.26)
            ck, cu, hand = stopwatch("mk_cmp_watch%d" % i, m, (x, y - 0.03, top + 0.36), size=0.13)
            stop = f0 + dur
            full_at = F - 30
            v_end = min(1.0, (min(F, stop) - f0) / (full_at - f0))
            key_watch(cu, hand, [(1, 0.0), (f0, 0.0), (int(min(F, stop)), v_end)])
            if nm == "fast":
                cu.materials[0] = m["rej"]
        fn = A.cam_path([(0.0, Vector((0.05, -6.5, 1.40)), Vector((0.0, y, 1.38)), 30),
                         (1.0, Vector((0.10, -6.2, 1.45)), Vector((0.0, y, 1.40)), 30)])
        cam_keys(ctx, cam, fn)
    elif view == "outro":
        trail("mk_trail_fw", forward_pts(), m["teal"], [(1, 0.0), (ctx.f(0.4), 0.0), (ctx.f(3.6), 1.0)])
        trail("mk_trail_dv", divert_pts(), m["rej"], [(1, 0.0), (ctx.f(2.6), 0.0), (ctx.f(5.6), 1.0)])
        slug("mk_slug_fw", m, fw, lambda f: fw.length * min(1.0, max(0.0, (f - ctx.f(0.4)) / (ctx.fps * 3.2))), F,
             rings=False)
        slug("mk_slug_dv", m, dv, lambda f: dv.length * min(1.0, max(0.0, (f - ctx.f(2.6)) / (ctx.fps * 3.0))), F,
             rings=False)
        needle_at(1, low)
        flag_at(1, True)
        A.keymat_emission(flag.data.materials[0], [(1, RED, 3.0)])
        fn = A.cam_path([(0.0, HOOK_CAM[0], HOOK_CAM[1], 22),
                         (0.40, Vector((1.2, -6.2, 1.9)), Vector((1.4, 0, 1.35)), 24),
                         (0.75, Vector((2.6, -5.0, 2.0)), Vector((2.7, 0, 1.45)), 24),
                         (1.0, HOOK_CAM[0], HOOK_CAM[1], 22)])
        cam_keys(ctx, cam, fn)
    else:
        raise SystemExit("ed_milk: unknown view %r" % view)
    sc.frame_set(1)
    print("ED_MILK", view, F, "frames", flush=True)


S.V2_BUILDERS["ed_milk"] = build
