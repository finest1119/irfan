"""AJK reban v2 (G2): self-assembly, fast motion and the Bru3D/Peekr3D toon look.
Run in Blender background mode on ~/Renders/ajk/reban/g3/scene.blend.
Removes the presenter, re-stages every build step as parts landing on the
recorded voice clock, and upgrades shading, outlines, background and camera.
"""
import json, math, random, sys
from pathlib import Path
import bpy
from mathutils import Vector, Euler, Matrix
from bpy_extras import anim_utils

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'pipeline/quality'))
import ajk_kit as kit
C = kit.C
scene = bpy.context.scene
obj = bpy.data.objects
g3 = Path(bpy.data.filepath).parent
assert g3.name == 'g3'
out = g3.parent / 'v2'
out.mkdir(exist_ok=True)
clock = json.loads((g3.parent / 'g2/voice/shot-clock.json').read_text())
fps = 30
def F(t): return 1 + math.ceil(round(t * fps, 6))
entries = [F(r['start']) for r in clock]
last = math.ceil(clock[-1]['end'] * fps)
assert entries == [1,89,389,670,899,1224,1519,1832,2199,2495,2856,3177,3500,3723] and last == 3963
rng = random.Random(42)
# v2.1 re-voice (no Bar): word clock for the S03 "buka raga" beat; panel clock unchanged
_vw = out / 'voice/words.json'
vwords = json.loads((_vw if _vw.exists() else g3.parent / 'g2/voice/words.json').read_text())
T_OPEN = next(w['start'] for w in vwords if w['panel'] == 3 and w['text'] == 'buka')
LOG = []

# ---------------------------------------------------------------- helpers
def bag(o):
    ad = getattr(o, 'animation_data', None)
    if not ad or not ad.action: return None
    return anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)

def clear(o, paths):
    b = bag(o)
    if b:
        for fc in list(b.fcurves):
            if fc.data_path in paths: b.fcurves.remove(fc)

def clear_range(o, paths, lo, hi):
    b = bag(o)
    if b:
        for fc in b.fcurves:
            if fc.data_path in paths:
                for i in reversed(range(len(fc.keyframe_points))):
                    if lo <= fc.keyframe_points[i].co.x <= hi:
                        fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
                fc.update()

def key(o, path, f, value):
    setattr(o, path, value)
    o.keyframe_insert(data_path=path, frame=f, group='V2')

def vis(o, f, hidden):
    o.hide_render = hidden
    o.keyframe_insert(data_path='hide_render', frame=f)

def rest_pose(o):
    return o.location.copy(), o.rotation_euler.copy()

touched = set()
CONST = set()
def land(o, t, dur=.6, off=(0, 0, 4.0), tumble=(0, 0, 0), bounce=.035, settle=.22, park=1):
    """Part flies from rest+off and lands at time t with an eased overshoot-settle."""
    if o not in touched:
        clear(o, {'location', 'rotation_euler', 'scale'})
        touched.add(o)
    loc, rot = rest_pose(o)
    off = Vector(off); fL = F(t); f0 = F(t - dur)
    start = loc + off
    travel = (-off).normalized()
    vertical = abs(travel.z) > .7
    over = loc + (Vector((0, 0, bounce)) if vertical else travel * bounce)
    tum = Euler((rot.x + tumble[0], rot.y + tumble[1], rot.z + tumble[2]))
    far = loc + Vector((0, 0, 40))
    if park < f0 - 1:
        for f in (park, f0 - 1):
            key(o, 'location', f, far); key(o, 'rotation_euler', f, tum); CONST.add((o.name, f))
    key(o, 'location', f0, start); key(o, 'rotation_euler', f0, tum)
    key(o, 'location', fL, loc); key(o, 'rotation_euler', fL, rot)
    fs = fL + max(2, round(settle * fps * .45)); fe = fL + max(4, round(settle * fps))
    key(o, 'location', fs, over)
    key(o, 'location', fe, loc)
    key(o, 'rotation_euler', fe, rot)
    o.location, o.rotation_euler = loc, rot
    LOG.append((round(t, 2), o.name))
    return o

def cascade(parts, t0, step, **kw):
    for i, p in enumerate(parts):
        land(p, t0 + i * step, **kw)
    return t0 + (len(parts) - 1) * step

def kids(root, prefix=None):
    out_ = [c for c in root.children if prefix is None or c.name.startswith(prefix)]
    return sorted(out_, key=lambda o: (o.location.x, o.location.y, o.location.z))

def freeze_root(name):
    r = obj[name]
    scene.frame_set(last)
    loc, rot = r.location.copy(), r.rotation_euler.copy()
    clear(r, {'location', 'rotation_euler'})
    r.location, r.rotation_euler = loc, rot
    return r

def retime(o, lo, hi, a, b):
    """Remap keys inside [lo,hi] linearly onto [a,b] on object and data actions."""
    for holder in (o, getattr(o, 'data', None)):
        bg = bag(holder) if holder is not None else None
        if not bg: continue
        for fc in bg.fcurves:
            for k in fc.keyframe_points:
                if lo <= k.co.x <= hi:
                    x = a + (k.co.x - lo) * (b - a) / (hi - lo)
                    d = x - k.co.x
                    k.co.x += d; k.handle_left.x += d; k.handle_right.x += d
            fc.update()

# ---------------------------------------------------------------- 1. presenter out
bar = obj['Bar v4 · sawo matang cerah']
gone = [bar] + list(bar.children_recursive)
for n in ('Deck lifting handle', 'Roof work step'):
    if n in obj: gone.append(obj[n])
removed = len(gone)
for o in gone:
    bpy.data.objects.remove(o, do_unlink=True)
for a in [a for a in bpy.data.armatures if a.users == 0]: bpy.data.armatures.remove(a)
LOG.append(('presenter removed objects', removed))

# ---------------------------------------------------------------- 2. look
INK = kit.INK
sky_lin = Vector(C.color(kit.SKY)[:3]); cream = Vector(C.color(kit.CREAM)[:3])
restyled = 0
for m in bpy.data.materials:
    if not m.use_nodes or not m.node_tree: continue
    nt = m.node_tree
    ramp = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeValToRGB' and n.color_ramp.interpolation == 'CONSTANT'), None)
    emit = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeEmission'), None)
    if not ramp or not emit or not any(n.bl_idname == 'ShaderNodeShaderToRGB' for n in nt.nodes): continue
    # Drop the G3 fresnel ink rim; true outlines replace it.
    if emit.inputs[0].is_linked:
        src = emit.inputs[0].links[0].from_node
        if src.bl_idname in ('ShaderNodeMixRGB', 'ShaderNodeMix') and src.inputs[1].is_linked and src.inputs[1].links[0].from_node == ramp:
            nt.links.new(ramp.outputs[0], emit.inputs[0])
    base = Vector(m.diffuse_color[:3])
    shadow = Vector([b * (1 - .45 + .45 * s / max(sky_lin)) * .60 for b, s in zip(base, sky_lin)])
    hi = base.lerp(cream, .22)
    els = ramp.color_ramp.elements
    while len(els) > 3: els.remove(els[-1])
    while len(els) < 3: els.new(.9)
    for el, pos, col in zip(els, (0, .20, .74), (shadow, base, hi)):
        el.position = pos; el.color = (*col, 1)
    restyled += 1
LOG.append(('toon ramps restyled', restyled))

sun = obj['Sun']; sun.data.angle = math.radians(11)
scene.eevee.taa_render_samples = 32
scene.eevee.use_shadows = True
scene.eevee.shadow_ray_count = 2
scene.render.use_persistent_data = False

# accents: one per part (existing scene/style hex values)
T = kit.toon
def paint(objs, m):
    for o in objs:
        if o.type in ('MESH', 'CURVE'):
            o.data.materials.clear(); o.data.materials.append(m)
paint([c for c in obj['Palang panjang'].children if c.name.startswith('Tenggek panjang')], T('Aksen tenggek', 'c66343'))
paint([c for c in obj['Panel jaring'].children if c.name.startswith('Bilah penahan')], T('Aksen bilah', 'edb742'))
paint(kids(obj['Lantai tinggi'], 'Gelegar'), T('Roof', kit.CLAY))
paint([c for c in obj['Kotak sarang'].children if c.name.startswith(('Papan sisi sarang', 'Bibir depan', 'Teduhan kotak'))], T('Aksen sarang', '8db65e'))
paint([c for c in obj['Pintu kutip · paksi engsel'].children if c.name.startswith('Daun pintu kutip')], T('Aksen pintu', 'edb742'))

# background: cheerful kampung row + outlined clouds
walls = ['f6d6a2', '72a6af', 'f2f9d4', 'e4b172', 'edb742', 'a5ca89']
roofs = ['c66343', '488e91', '8d5237', '638849', 'c66343', '488e91']
def kampung(i, x, y, s):
    w = T(f'Rumah deret {i}', walls[i % 6]); r = T(f'Bumbung deret {i}', roofs[i % 6])
    wood = T('Timber', kit.TIMBER); trim = T('Bingkai rumah', 'f6d6a2'); glass = T('Kaca tingkap', '72a6af')
    for dx in (-.55, .55):
        for dy in (-.33, .33):
            C.box('Tiang deret', (x + dx*s, y + dy*s, .26*s), (.09*s, .09*s, .52*s), wood, .01)
    C.box('Dinding deret', (x, y, .95*s), (1.3*s, .86*s, .9*s), w, .02)
    C.box('Pintu deret', (x - .3*s, y - .44*s, .82*s), (.28*s, .04*s, .56*s), r, .01)
    C.box('Tingkap deret', (x + .25*s, y - .44*s, 1.02*s), (.36*s, .04*s, .30*s), glass, .01)
    C.box('Bingkai deret', (x + .25*s, y - .455*s, 1.02*s), (.40*s, .02*s, .05*s), trim, 0)
    for sign in (-1, 1):
        slab = C.box('Bumbung deret', (x, y + sign*.25*s, 1.55*s), (1.55*s, .64*s, .07*s), r, .015)
        slab.rotation_euler.x = -sign * .6
    for sx in (-1, 1):
        gx = x + sx*.64*s
        C.mesh('Gable deret', [(gx, y-.43*s, 1.4*s), (gx, y+.43*s, 1.4*s), (gx, y, 1.68*s),
                               (gx-sx*.03*s, y-.43*s, 1.4*s), (gx-sx*.03*s, y+.43*s, 1.4*s), (gx-sx*.03*s, y, 1.68*s)],
               [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], w)
for i, (x, y, s) in enumerate([(-8.6, 7.2, 1.25), (-6.2, 6.6, 1.15), (-0.6, 6.9, 1.3), (1.9, 6.4, 1.1),
                               (4.6, 7.0, 1.3), (7.1, 6.6, 1.15), (9.4, 7.3, 1.2)]):
    kampung(i, x, y, s)
for x, z, s in [(-5.5, 3.6, 1.7), (-1.8, 4.4, 1.3), (1.6, 3.4, 1.9), (4.9, 4.2, 1.5), (8.0, 3.5, 1.6)]:
    kit.cloud_card(x, 10.5, z, s)

for o in scene.camera.children:
    if o.type == 'FONT': o.hide_render = True
# outlines on every object (Freestyle, constant pixel width)
noink = bpy.data.collections.new('AJK no ink'); scene.collection.children.link(noink)
cam = scene.camera
fine = [c for c in obj['Alas kering'].children if not c.name.startswith('Tikar')]
for o in list(cam.children) + [o for o in scene.objects if o.type == 'LIGHT'] + fine:
    noink.objects.link(o)
scene.render.use_freestyle = True
scene.render.line_thickness_mode = 'ABSOLUTE'
vl = scene.view_layers[0]; vl.use_freestyle = True
fsx = vl.freestyle_settings
fsx.crease_angle = math.radians(140)
ls = fsx.linesets[0]
ls.select_by_visibility = True; ls.visibility = 'VISIBLE'
ls.select_by_edge_types = True
ls.select_silhouette = ls.select_border = ls.select_crease = True
ls.select_by_collection = True; ls.collection = noink; ls.collection_negation = 'EXCLUSIVE'
ls.linestyle.color = C.color(INK)[:3]
ls.linestyle.thickness = 1.7
ls.linestyle.caps = 'ROUND'


# ---------------------------------------------------------------- 2b. hens are the stars (v2.1)
# Same toon materials and Freestyle ink; more shape: serrated red comb, twin wattles,
# two-part beak, eye glint, rump, layered wing primaries + coverts both sides, 5-feather tail fan.
MAT = bpy.data.materials
GLINT = T('Kilat mata', 'ffffff')
def hen_part(name, hen, loc, scale, rot=(0, 0, 0), mat=None, cone=False, colls=None):
    if cone: bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=1, radius2=0, depth=2)
    else: bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=9, radius=1)
    o = bpy.context.object; o.name = name
    for poly in o.data.polygons: poly.use_smooth = True
    o.data.materials.append(mat)
    for c in list(o.users_collection): c.objects.unlink(o)
    for c in colls: c.objects.link(o)
    o.parent = hen; o.matrix_parent_inverse.identity()
    o.location, o.scale, o.rotation_euler = Vector(loc), Vector(scale), Euler(rot)
    return o
HEN_NEW = 0
for i in range(1, 6):
    hen = obj[f'Ayam {i}']
    kids_ = list(hen.children)
    body = next(c for c in kids_ if c.name.startswith('Hen body'))
    colls = list(body.users_collection)
    eye = next(c for c in kids_ if c.name.startswith('Eye'))
    eye_b = next(c for c in kids_ if c.name.startswith('Mata belakang'))
    for c in kids_:
        if c.name.startswith(('Crown leaf', 'Wattle', 'Beak', 'Tail feather')):
            bpy.data.objects.remove(c, do_unlink=True)
    comb, cream, wing = MAT['AJK • Comb'], MAT['AJK • Cream'], MAT['AJK • Wing']
    dark, honey, palm = MAT['AJK • Saum kayu'], MAT['AJK • Honey'], MAT['AJK • Palm']
    P_ = lambda *a, **k: hen_part(*a, colls=colls, **k)
    parts = []
    for k, (x, z, sc) in enumerate([(.062, .352, (.015, .0075, .019)), (.085, .366, (.017, .0075, .025)),
                                    (.108, .364, (.016, .0075, .023)), (.128, .351, (.012, .007, .016))]):
        parts.append(P_(f'Jengger {k+1}', hen, (x, 0, z), sc, mat=comb))
    parts.append(P_('Jengger tapak', hen, (.095, 0, .342), (.042, .0075, .013), mat=comb))
    for sgn in (-1, 1):
        parts.append(P_('Pial', hen, (.146, .010 * sgn, .246), (.011, .0075, .019), mat=comb))
    parts.append(P_('Paruh atas', hen, (.172, 0, .288), (.016, .014, .022), rot=(0, math.pi / 2 + .30, 0), mat=honey, cone=True))
    parts.append(P_('Paruh bawah', hen, (.164, 0, .276), (.010, .009, .014), rot=(0, math.pi / 2 + .65, 0), mat=honey, cone=True))
    for e, sgn in ((eye, -1), (eye_b, 1)):
        g_ = P_('Kilat mata', hen, (e.location.x + .004, e.location.y + .0065 * sgn, e.location.z + .005), (.0042,) * 3, mat=GLINT)
        noink.objects.link(g_)
    parts.append(P_('Punggung', hen, (-.075, 0, .205), (.075, .066, .068), mat=cream))
    for sgn in (-1, 1):
        y = .074 * sgn
        for k in range(3):   # short layered primaries tucked along the wing, tips just past the rump
            parts.append(P_('Bulu kepak', hen, (-.050 - .016 * k, y, .178 - .012 * k), (.036, .009, .013),
                            rot=(0, -.38 - .14 * k, 0), mat=wing))
    for k, (th, y) in enumerate(zip((-.35, -.55, -.75, -.95, -1.15), (-.024, -.012, 0, .012, .024))):
        parts.append(P_('Bulu ekor', hen, (-.13 + .055 * math.sin(th), y, .225 + .055 * math.cos(th)), (.022, .010, .070),
                        rot=(y * 6, th, 0), mat=palm if k % 2 == 0 else dark))
    for sgn in (-1, 1):
        parts.append(P_('Bulu ekor kecil', hen, (-.135, .03 * sgn, .215), (.035, .010, .020), rot=(0, -.6, 0), mat=wing))
    HEN_NEW += len(parts)
LOG.append(('hen detail parts added', HEN_NEW))

# ---------------------------------------------------------------- 3. screws (visible fasteners)
steel = T('Skru', 'd9f6fd'); slot_m = T('Alur skru', INK)
screw_roots = []
def screw(name, pos, normal, panel, t, r=.017):
    holder = bpy.data.objects.new(name, None); scene.collection.objects.link(holder)
    holder.location = pos
    holder.rotation_euler = Vector(normal).to_track_quat('Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=r, depth=.010)
    head = bpy.context.object; head.name = name + ' kepala'; head.data.materials.append(steel)
    head.parent = holder; head.location = (0, 0, .004)
    mod = head.modifiers.new('Bevel', 'BEVEL'); mod.width = .003; mod.segments = 2
    s = C.box(name + ' alur', (0, 0, .0095), (r * 1.6, r * .32, .004), slot_m, 0); s.parent = head
    for o in (head, s):
        vis(o, 1, True); vis(o, entries[panel - 1], False)
    # flies in along the normal, then spins in 3 turns
    key(head, 'location', 1, (0, 0, 40)); key(head, 'location', F(t - .45) - 1, (0, 0, 40))
    CONST.add((head.name, 1)); CONST.add((head.name, F(t - .45) - 1)); touched.add(head)
    key(head, 'location', F(t - .45), (0, 0, .6))
    key(head, 'location', F(t - .2), (0, 0, .045)); key(head, 'location', F(t), (0, 0, .004))
    key(head, 'rotation_euler', F(t - .2), (0, 0, 0)); key(head, 'rotation_euler', F(t), (0, 0, -6 * math.pi))
    LOG.append((round(t, 2), name))
    return holder

# ---------------------------------------------------------------- 4. self-assembly on the voice clock
# S02 stakes (pacak empat penjuru 9.64-11.0)
r = freeze_root('Empat penjuru')
cascade(kids(r, 'Pancang'), 9.80, .15, dur=.55, tumble=(0, 0, 2.4))
land(next(c for c in r.children if c.name.startswith('Kayu sokong')), 10.55, dur=.5, off=(0, 0, 3.5), tumble=(.0, .5, 0))
land(next(c for c in r.children if c.name.startswith('Tali ukur')), 10.85, dur=.45, off=(0, 0, 2.5))
# S03 frame (tambat tiang 13.17, palang 14.63, pengaku 15.11)
r = freeze_root('Rangka berpengaku')
cascade(kids(r, 'Tiang reban'), 13.30, .15, dur=.6, tumble=(0, 0, 1.6))
ties = kids(r, 'Pengikat atas') + kids(r, 'Pengikat sisi')
cascade(ties, 14.40, .13, dur=.5, off=(0, 0, 3.2), tumble=(0, .35, 0))
land(next(c for c in r.children if c.name.startswith('Pengaku')), 15.20, dur=.5, off=(0, -.4, 4.0), tumble=(.9, 0, 0))
land(next(c for c in r.children if c.name.startswith('Tanda kapur')), 15.45, dur=.35, off=(0, -.2, 3.0))
for i, (x, z) in enumerate([(-.96, 1.55), (.96, 1.55), (-.96, .63), (-.96, 1.47)]):
    pos = (x, -.0275, z) if i < 2 else (-.96 - .036, .05 if i == 2 else .65, z)
    screw(f'Skru rangka {i+1}', pos, (0, -1, 0) if i < 2 else (-1, 0, 0), 3, 15.70 + i * .12)

# S03 "buka raga" (v2.2): the old raga (timber-toned slats + a 1.5 m polygon handle arch) read
# as the coop frame lifting off. Rebuilt as a clearly bamboo raga: oval woven basket (28 bamboo
# ribs, 3 woven bands, thick rim) with a domed woven lid. Five hens wait inside it, inside the
# planted coop frame. At "buka" the lid pops and flies off, the hens hop out over the rim 0.09 s
# apart, then the empty raga lifts and leaves. Eased, every stage <=1.5 s. The coop never moves.
raga = obj['Raga terbuka']; touched.add(raga)
for c in list(raga.children):
    bpy.data.objects.remove(c, do_unlink=True)
BAMBOO = T('Buluh raga', 'e9c36d'); WEAVE = T('Anyam raga', 'edb742')
RX, RY, RIM = .78, .28, .28
def tube(name, pts, r, mat, parent):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); o.data.materials.append(mat)
    scene.collection.objects.link(o); o.parent = parent; o.matrix_parent_inverse.identity()
    return o
def oval(z, k=1.0, n=48):
    return [(RX * k * math.cos(2 * math.pi * i / n), RY * k * math.sin(2 * math.pi * i / n), z) for i in range(n + 1)]
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1, depth=.06)
base_ = bpy.context.object; base_.name = 'Dasar raga buluh'; base_.data.materials.append(WEAVE)
for c in list(base_.users_collection): c.objects.unlink(base_)
scene.collection.objects.link(base_); base_.parent = raga; base_.matrix_parent_inverse.identity()
base_.location = (0, 0, .05); base_.scale = (RX, RY, 1)
for i in range(28):
    a = 2 * math.pi * i / 28
    x, y = RX * math.cos(a), RY * math.sin(a)
    tube('Rusuk buluh', [(x * .97, y * .97, .05), (x, y, RIM)], .011, BAMBOO, raga)
for z in (.10, .17, .235):
    tube('Anyaman raga', oval(z), .016, WEAVE, raga)
tube('Bibir raga', oval(RIM), .022, BAMBOO, raga)
lid = bpy.data.objects.new('Tudung raga', None); scene.collection.objects.link(lid)
lid.parent = raga; lid.matrix_parent_inverse.identity(); lid.location = (0, 0, RIM)
tube('Bibir tudung', oval(0, 1.0), .02, BAMBOO, lid)
H = .28
for x in [-.66 + .165 * k for k in range(9)]:
    f_ = math.sqrt(max(0, 1 - (x / RX) ** 2)); w = RY * f_ * .98
    tube('Rusuk tudung', [(x, w * t, H * f_ * (1 - t * t)) for t in [-1 + .2 * j for j in range(11)]], .010, BAMBOO, lid)
for t in (-.6, 0, .6):
    xs = [-.76 + .038 * j for j in range(41)]
    tube('Anyaman tudung', [(x, RY * math.sqrt(max(0, 1 - (x / RX) ** 2)) * .98 * t,
                             H * math.sqrt(max(0, 1 - (x / RX) ** 2)) * (1 - t * t)) for x in xs], .013, WEAVE, lid)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.03)
knob = bpy.context.object; knob.name = 'Tombol tudung'; knob.data.materials.append(WEAVE)
for c in list(knob.users_collection): c.objects.unlink(knob)
scene.collection.objects.link(knob); knob.parent = lid; knob.matrix_parent_inverse.identity(); knob.location = (0, 0, H + .015)
hen5 = [obj[f'Ayam {i}'] for i in range(1, 6)]
s3a, s3b = entries[2], entries[3] - 1
RAGA_AT = Vector((-0.04, 0.70, 0.035)); DY = -0.40
clear_range(raga, {'location'}, s3a, s3b)
far = RAGA_AT + Vector((-2.4, 1.6, 2.8))
# v2.3: eased, visible exit (1.35 s): hold -> slow lift -> travel through frame -> off
for f, l in ((s3a, RAGA_AT), (F(T_OPEN + 1.05), RAGA_AT), (F(T_OPEN + 1.30), RAGA_AT + Vector((0, 0, .15))),
             (F(T_OPEN + 1.80), RAGA_AT + Vector((-.55, .40, .95))), (F(T_OPEN + 2.40), far), (s3b, far)):
    key(raga, 'location', f, l)
# park the empty raga out of every later shot from the S04 cut (it was visible in the S11 sky)
key(raga, 'location', entries[3], RAGA_AT + Vector((0, 0, 40))); CONST.add((raga.name, s3b))
touched.add(lid)
for f, l, r_ in ((1, (0, 0, RIM), (0, 0, 0)), (F(T_OPEN - .05), (0, 0, RIM), (0, 0, 0)),
                 (F(T_OPEN + .15), (0, -.05, RIM + .12), (-.22, 0, 0)),          # v2.3: pop, then a visible eased flight (1.1 s)
                 (F(T_OPEN + .75), (-.45, .45, RIM + .85), (-.6, .25, .15)),
                 (F(T_OPEN + 1.25), (-1.4, 1.4, 2.8), (-1.0, .5, .3)), (s3b, (-1.4, 1.4, 2.8), (-1.0, .5, .3))):
    key(lid, 'location', f, Vector(l)); key(lid, 'rotation_euler', f, Euler(r_))
LOG.append((round(T_OPEN + 1.25, 2), 'Tudung raga pops and flies off'))
LOG.append((round(T_OPEN + 2.40, 2), 'empty raga lifts away'))
for i, h in enumerate(hen5):
    t_hop = T_OPEN + .30 + .09 * i
    f0, fm, fl = F(t_hop), F(t_hop + .22), F(t_hop + .50)
    scene.frame_set(s3a); p_in = h.location.copy()
    p_in = Vector((p_in.x, RAGA_AT.y + (p_in.y - .58), RAGA_AT.z + .085))
    scene.frame_set(fl); p_out = h.location.copy() + Vector((0, DY, 0))
    scene.frame_set(f0); r0 = h.rotation_euler.copy()
    fr = F(t_hop + .80); scene.frame_set(fr); r1 = h.rotation_euler.copy()
    bg = bag(h)
    for fc in bg.fcurves:   # later S03 path keeps its shape, shifted onto the open ground in front
        if fc.data_path == 'location' and fc.array_index == 1:
            for k in fc.keyframe_points:
                if fl < k.co.x <= s3b:
                    k.co.y += DY; k.handle_left.y += DY; k.handle_right.y += DY
            fc.update()
    clear_range(h, {'location'}, s3a, fl)
    key(h, 'location', s3a, p_in); key(h, 'location', f0, p_in)
    key(h, 'location', fm, p_in.lerp(p_out, .42) + Vector((0, 0, .42)))   # clears the 0.28 m rim
    key(h, 'location', fl, p_out)
    clear_range(h, {'rotation_euler'}, f0, fr)
    key(h, 'rotation_euler', f0, r0)
    key(h, 'rotation_euler', fm, Euler((r0.x, r0.y, -1.45)))
    key(h, 'rotation_euler', fr, r1)
    LOG.append((round(t_hop + .50, 2), f'{h.name} hops out of the raga'))
# S04 mesh (kepit jaring 23.37-24.3, bilah kayu 25.39)
r = freeze_root('Panel jaring')
rods = [c for c in r.children if c.name.startswith('Jaring kimpal')]
upright = sorted([c for c in rods if c.type == 'CURVE' and abs(c.data.splines[0].points[0].co.x - c.data.splines[0].points[-1].co.x) < .01], key=lambda c: c.data.splines[0].points[0].co.x)
across = sorted([c for c in rods if c not in upright], key=lambda c: c.data.splines[0].points[0].co.z)
cascade(upright, 23.45, .06, dur=.5, off=(0, 0, 3.5))
cascade(across, 24.00, .05, dur=.45, off=(-.6, 0, 4.2))
cascade(kids(r, 'Bilah penahan'), 25.40, .14, dur=.45, off=(0, -.5, 4.0), tumble=(0, .6, 0))
for i, (x, z) in enumerate([(-.91, .25), (-.91, .76), (-.91, 1.27), (.08, .25), (.08, .76), (.08, 1.27)]):
    screw(f'Skru bilah {i+1}', (x, -.0175, z), (0, -1, 0), 4, 25.80 + i * .08, r=.014)
# S05 deck (naikkan lantai 36.56-37.6, tangga berbilah 38.9-39.6)
r = freeze_root('Lantai tinggi')
cascade(kids(r, 'Gelegar'), 36.05, .15, dur=.5, off=(0, 0, 3.6), tumble=(0, 0, .5))
boards = kids(r, 'Papan lantai')
cascade(boards, 36.45, .10, dur=.5, off=(0, 0, 3.6), tumble=(.0, .35, 0))
land(next(c for c in r.children if c.name == 'Ramp' or c.name.startswith('Ramp')), 38.55, dur=.5, off=(0, -.4, 4.5), tumble=(-.7, 0, 0))
slats = sorted([c for c in r.children if c.name.startswith('Bilah tangga')], key=lambda c: c.location.y, reverse=True)
cascade(slats, 38.85, .09, dur=.4, off=(.3, 0, 4.2))
hens = [obj[f'Ayam {i}'] for i in range(1, 6)]
for i, h in enumerate(hens):
    clear_range(h, {'location'}, F(35.0), entries[5] - 1)
    scene.frame_set(F(35.0) - 1)
    p0 = h.location.copy()
    ground = Vector((-.80 + .27 * i, -.58 - .06 * (i % 2), .06)) if i < 4 else Vector((.98, -.70, .06))
    deck = Vector((-.62 + .28 * i, .40, .485))
    t1 = 35.05 + .09 * i
    if True:
        key(h, 'location', F(t1), p0)
        key(h, 'location', F(t1 + .18), (p0 + ground) / 2 + Vector((0, 0, .22)))
        key(h, 'location', F(t1 + .36), ground)
    # hop onto the new ramp, up its slats, then onto the deck (no pass through the mesh)
    key(h, 'location', F(39.45 + .12 * i), ground)
    key(h, 'location', F(39.62 + .12 * i), Vector((.46, -.55, .30)))
    key(h, 'location', F(39.78 + .12 * i), Vector((.46, -.10, .50)))
    key(h, 'location', F(39.95 + .12 * i), deck)
    key(h, 'location', entries[5] - 1, deck)
# S06 roof (pasang atap zink 40.98-41.9) and eave (panjangkan cucur 47.42-48.4)
r = freeze_root('Atap zink')
sheets = kids(r, 'Zink bumbung'); ribs = kids(r, 'Rusuk zink')
for i, (a, b) in enumerate(zip(sheets, ribs)):
    for p in (a, b):
        land(p, 41.00 + i * .065, dur=.5, off=(0, .3, 3.4), tumble=(.25, 0, 0))
r = freeze_root('Cucur bergerak')
es = kids(r, 'Cucur sambung'); eribs = kids(r, 'Alur cucur')
for i, (a, b) in enumerate(zip(es, eribs)):
    for p in (a, b):
        land(p, 47.15 + i * .05, dur=.4, off=(0, .42, .075), bounce=.03, park=F(42.8))
# S06 rain/tempias (v2.1): keyed per-drop fall loops, no CYCLES modifier. Each drop falls
# 0.40 s (12 frames, linear), shrinks to ~0 in its last 2 frames, resets while invisible and
# grows back over 2 frames; random phase per drop so the sheet never blinks.
RP = 13
rain_rng = random.Random(613)   # own RNG so the G2 straw layout (rng) is unchanged
for n in ('Gouttes au bord du toit', 'Hujan dekat cucur'):
    d = obj[n]; clear(d, {'location'})
    base = d.location.copy(); d.location = base
    for c in d.children:
        ctr = sum((Vector(v) for v in c.bound_box), Vector()) / 8
        if ctr.length > 1e-4:   # put the pivot on the drop itself (unshared curve drops only)
            assert c.data.users == 1, c.name
            c.data.transform(Matrix.Translation(-ctr)); c.location = c.location + c.matrix_basis.to_3x3() @ ctr
        loc0, s0 = c.location.copy(), c.scale.copy()
        clear(c, {'location', 'scale'})
        fs = entries[5] - RP + rain_rng.randrange(RP)
        while fs <= entries[6]:
            key(c, 'location', fs, loc0 + Vector((0, 0, .35))); key(c, 'scale', fs, s0 * .001)
            key(c, 'scale', fs + 2, s0); key(c, 'scale', fs + 10, s0)
            key(c, 'location', fs + 12, loc0 + Vector((0, 0, -.45))); key(c, 'scale', fs + 12, s0 * .001)
            fs += RP
        for fc in bag(c).fcurves:
            if fc.data_path in ('location', 'scale'):
                for k in fc.keyframe_points: k.interpolation = 'LINEAR'
LOG.append(('rain keyed loops', 'per-drop, period 13 f'))
# S07 long perch (pasang palang tenggek 56.33-57.5)
r = freeze_root('Palang panjang')
legs = kids(r, 'Kaki tenggek')
cascade(legs, 55.95, .12, dur=.45, off=(0, 0, 3.0))
land(next(c for c in r.children if c.name.startswith('Tenggek panjang')), 56.40, dur=.55, off=(0, 0, 3.2), tumble=(0, .9, .4))
land(next(c for c in r.children if c.name.startswith('Dulang najis')), 56.75, dur=.45, off=(0, .4, 4.0))
for i, x in enumerate((-.86, .78)):
    screw(f'Pivot tenggek {i+1}', (x, .6655, .80), (0, -1, 0), 7, 57.10 + i * .14, r=.015)
for c in obj['Palang panjang'].children_recursive:
    pass
# S08 rear wall and side shade
r = freeze_root('Teduh sarang')
cascade(kids(r, 'Dinding papan belakang'), 61.25, .08, dur=.45, off=(0, 0, 3.4), tumble=(0, .3, 0))
cascade(kids(r, 'Teduh tepi'), 62.25, .09, dur=.45, off=(.5, 0, 4.0))
b = obj['Bayang Bar melintas']; clear(b, {'location'})
z = b.location.z
key(b, 'location', entries[7], (-1.9, .16, z)); key(b, 'location', F(65.2), (-1.9, .16, z))
key(b, 'location', F(66.05), (2.0, .27, z)); key(b, 'location', entries[8] - 1, (2.0, .27, z))
# S09 nest box (letak kotak sarang 74.38-75.4) and straw (isi jerami 77.38-78.0)
r = freeze_root('Kotak sarang')
order = ['Tapak kotak', 'Papan sisi sarang', 'Bibir depan', 'Teduhan kotak', 'Fond avant', 'Nest board joint']
seq = []
for pre in order: seq += kids(r, pre)
cascade(seq, 74.40, .11, dur=.45, off=(0, 0, 3.0), tumble=(0, .4, 0))
fond = next(c for c in r.children if c.name.startswith('Fond avant'))
r = freeze_root('Alas kering')
mat_ = next(c for c in r.children if c.name.startswith('Tikar'))
land(mat_, 77.30, dur=.4, off=(0, 0, 2.2))
straws = [c for c in r.children if c is not mat_]
rng.shuffle(straws)
for i, s in enumerate(straws):
    land(s, 77.42 + i * .0075, dur=.42, off=(rng.uniform(-.15, .15), rng.uniform(-.15, .15), 2.0),
         tumble=(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-2, 2)), bounce=.01, settle=.15)
# S10: old back board swings out, hatch assembles, hatch flips open (pintu kecil 90.56-91.56)
clear_range(fond, {'hide_render'}, entries[9], entries[9])
scene.frame_set(entries[9])
fl = fond.location.copy()
key(fond, 'location', F(89.15), fl); key(fond, 'location', F(89.55), fl + Vector((2.4, 0, 1.2)))
vis(fond, F(89.6), True)
hatch = obj['Pintu kutip · paksi engsel']
seq = kids(hatch, 'Daun pintu kutip') + kids(hatch, 'Bilah pintu') + kids(hatch, 'Engsel') + kids(hatch, 'Tarik pintu')
for i, p in enumerate(seq):
    land(p, 89.75 + i * .1, dur=.4, off=(.6, 0, 4.0), park=1)
clear(hatch, {'rotation_euler'})
for f, ang in ((1, 0), (F(92.0), 0), (F(92.45), -1.95), (F(92.65), -1.78), (entries[10] - 1, -1.78),
               (entries[10], 0), (F(125.85), 0), (F(126.30), -2.86), (F(126.50), -2.72), (last, -2.72)):
    key(hatch, 'rotation_euler', f, (0, ang, 0))
# S11 cleat, rope, feeder lifts (gantung bekas 100.38-100.88), drinker (peminum 103.18-104.4)
land(obj['Feeder hanging cleat'], 99.95, dur=.45, off=(0, 0, 3.0))
feed = obj['Penyuap gantung']; clear(feed, {'location'})
for f, zz in ((1, .05), (F(100.75), .05), (F(101.25), .26), (F(101.45), .22), (last, .22)):  # v2.1: +0.5 s to 'gantung' 100.96
    key(feed, 'location', f, (.77, -.96, zz))
line = next(o for o in feed.children if o.name.startswith('Tali gantung'))
if line.data.animation_data: line.data.animation_data_clear()
pt = line.data.splines[0].points[-1]
for f, zz in ((1, .34), (F(100.05), .34), (F(100.35), 1.56), (F(101.25), 1.34), (F(101.45), 1.38), (last, 1.38)):
    pt.co.z = zz; pt.keyframe_insert(data_path='co', frame=f)
r = freeze_root('Peminum')
for i, pre in enumerate(('Tapak rata', 'Tapak minum', 'Peminum')):
    land(next(c for c in r.children if c.name.startswith(pre)), 104.10 + i * .16, dur=.45, off=(0, 0, 3.0))
# S12 bed-border posts (pacak tiang 111.18-111.8) and wire runs (rentang jaring 113.84-115)
r = obj['Sempadan batas']
cascade(kids(r, 'Tiang sisi'), 111.90,  # v2.1: +0.5 s to 'pacak' 111.72
        .16, dur=.5, tumble=(0, 0, 2.0))
for j, w in enumerate(sorted([c for c in r.children if c.name.startswith('Dawai sisi')], key=lambda c: c.name)):
    retime(w, 3406, 3462, F(114.35 + .11 * j), F(114.85 + .11 * j))
# S13 gate fence (tutup selak pagar 116.83-118.0)
r = freeze_root('Pagar berselak')
cascade(kids(r, 'Tiang halaman'), 116.75, .12, dur=.45, tumble=(0, 0, 1.5))
cascade(kids(r, 'Palang pagar'), 117.10, .1, dur=.4, off=(-.5, 0, 4.0))
cascade(kids(r, 'Pagar laman'), 117.25, .035, dur=.4, off=(0, 0, 3.0))
for c in kids(obj['Gelang']): land(c, 117.65, dur=.35, off=(0, -.3, 3.5))
bolt = obj['Bolt']; clear(bolt, {'location'})
for f, x in ((1, -1.055), (F(117.80), -1.055), (F(118.08), -.950), (F(118.22), -.965), (last, -.965)):
    key(bolt, 'location', f, (x, -.822, .595))
# S14 egg appears in the nest box at Tahniah, framed through the open hatch
egg_root = obj['Hasil pertama']; clear(egg_root, {'location'})
egg = next(c for c in egg_root.children if c.name.startswith('Telur'))
scene.frame_set(F(128.445))
delta = Vector((.84, .40, .735)) - egg.matrix_world.translation
egg_root.location = egg_root.location + delta
clear(egg, {'scale'})
s0 = egg.scale.copy()
for f, k in ((1, .001), (F(128.445) - 1, .001), (F(128.445) + 3, 1.15), (F(128.445) + 7, .95), (F(128.445) + 10, 1.0)):
    key(egg, 'scale', f, s0 * k)

# ---------------------------------------------------------------- 5. camera: close tilted 3/4, push-ins, whips, DoF
scene.render.resolution_x, scene.render.resolution_y = 540, 960
for c in ('location', 'rotation_euler'):
    pass
clear(cam, {'location', 'rotation_euler'})
cam.data.dof.use_dof = True
bounds = cam.data.view_frame(scene=scene)
span = max(p.x / abs(p.z) for p in bounds) - min(p.x / abs(p.z) for p in bounds)
marks = {
 1: [(0.0, (-.35, -.45, .45), 3.4, (.55, -1, .50)), (2.9, (-.40, -.55, .32), 2.4, (.62, -1, .55))],
 2: [(2.92, (-.1, -.2, .35), 3.6, (.55, -1, .62)), (5.6, (-.3, -.5, .28), 2.6, (.45, -1, .55)),
     (8.9, (-.35, -.55, .25), 2.3, (.40, -1, .50)), (9.2, (0, .57, .25), 3.0, (.75, -1, .85)),
     (11.0, (0, .57, .30), 2.7, (.7, -1, .8)), (11.3, (-.40, .02, .42), 1.3, (.55, -1, .75)), (12.9, (-.40, .02, .42), 1.15, (.55, -1, .75))],
 3: [(12.91, (0, .57, .85), 3.5, (.75, -1, .62)), (15.9, (0, .57, .95), 3.0, (.62, -1, .50)),
     (16.2, (-.05, .50, .32), 2.0, (.5, -1, .55)), (T_OPEN + 2.25, (-.05, .42, .34), 1.85, (.5, -1, .5)),
     (T_OPEN + 2.55, (-.6, -.2, .3), 2.0, (.3, -1, .35)), (22.2, (-.55, -.6, .22), 1.7, (.25, -1, .32))],
 4: [(22.29, (-.42, .0, .85), 2.4, (.40, -1, .42)), (25.2, (-.42, .0, .80), 2.0, (.50, -1, .38)),
     (25.5, (-.42, -.02, .76), 1.6, (.55, -1, .32)), (26.4, (-.42, -.02, .76), 1.5, (.55, -1, .32)),
     (26.7, (-.1, -.25, .35), 2.4, (.6, -1, .5)), (29.9, (.1, -.25, .35), 2.3, (.6, -1, .5))],
 5: [(29.9, (-.1, .25, .3), 2.6, (.55, -1, .45)), (35.6, (-.1, .1, .25), 2.3, (.6, -1, .5)),
     (35.9, (0, .5, .45), 2.6, (.8, -1, .75)), (38.3, (0, .45, .45), 2.35, (.75, -1, .7)),
     (38.6, (.3, -.35, .35), 2.1, (.95, -1, .6)), (40.7, (.15, -.1, .45), 2.3, (.9, -1, .6))],
 6: [(40.75, (0, .6, 1.55), 3.0, (.7, -1, .95)), (42.6, (0, .6, 1.65), 2.6, (.6, -1, .85)),
     (42.9, (-.35, -.05, 1.05), 1.8, (.3, -1, .25)), (46.5, (-.35, -.05, 1.05), 1.6, (.3, -1, .25)),
     (46.8, (0, -.15, 1.55), 2.6, (.6, -1, .6)), (50.5, (0, -.35, 1.3), 2.3, (.55, -1, .45))],
 7: [(50.57, (-.1, .6, .85), 2.0, (.5, -1, .28)), (55.0, (-.1, .6, .82), 1.7, (.42, -1, .22)),
     (55.4, (-.05, .62, .78), 2.4, (.6, -1, .45)), (58.3, (-.05, .62, .80), 2.1, (.55, -1, .38)),
     (61.0, (-.05, .65, .82), 2.0, (.5, -1, .32))],
 8: [(61.0, (.1, .8, .9), 2.8, (.7, -1, .55)), (64.9, (.3, .5, .6), 2.1, (.65, -1, .45)),
     (68.0, (.6, .5, .6), 1.6, (.7, -1, .4)), (73.2, (.75, .5, .62), 1.3, (.7, -1, .4))],
 9: [(73.26, (.75, .39, .88), 2.1, (.55, -1, .62)), (76.6, (.78, .39, .80), 1.6, (.45, -1, .55)),
     (76.9, (.80, .40, .74), 1.15, (.04, -1, .42)), (83.1, (.80, .40, .74), .98, (.04, -1, .42))],
 10: [(83.12, (.80, .40, .74), 1.1, (.04, -1, .42)), (88.9, (.80, .40, .74), .98, (.04, -1, .42)),
      (89.2, (1.13, .39, .95), 1.7, (1, -.6, .35)), (91.8, (1.13, .39, .92), 1.35, (1, -.55, .3)),
      (95.1, (1.05, .39, .82), 1.05, (1, -.5, .45))],
 11: [(95.14, (.75, -.95, .2), 1.5, (.5, -1, .45)), (99.3, (.75, -.95, .2), 1.3, (.45, -1, .4)),
      (99.55, (.7, -.85, .75), 2.2, (.6, -1, .35)), (102.4, (.7, -.85, .7), 1.9, (.6, -1, .35)),
      (102.7, (-.1, -.62, .3), 1.9, (.5, -1, .55)), (105.8, (-.1, -.62, .32), 1.7, (.5, -1, .55))],
 12: [(105.84, (-1.1, -.3, .4), 2.9, (-.3, -1, .5)), (110.5, (-1.25, -.3, .4), 2.5, (-.35, -1, .5)),
      (110.8, (-1.15, -.1, .45), 2.4, (.4, -1, .6)), (116.5, (-1.15, -.1, .45), 2.1, (.4, -1, .6))],
 13: [(116.6, (-.75, -.6, .55), 3.0, (.35, -1, .5)), (117.5, (-.8, -.65, .55), 2.6, (.35, -1, .45)),
      (117.75, (-1.0, -.82, .6), 1.0, (.3, -1, .3)), (118.5, (-1.0, -.82, .6), .9, (.3, -1, .3)),
      (118.8, (-.6, -.4, .5), 3.4, (.4, -1, .55)), (124.0, (-.5, -.4, .55), 3.0, (.45, -1, .55))],
 14: [(124.07, (1.13, .39, .92), 1.6, (1, -.45, .3)), (125.7, (1.13, .39, .92), 1.35, (1, -.45, .3)),
      (127.4, (.95, .40, .80), .95, (1, -.3, .55)), (128.3, (.86, .40, .74), .55, (1, -.25, .75)),
      (129.29, (.84, .40, .74), .48, (1, -.25, .75)),
      (129.33, (.1, .1, .9), 5.6, (.35, -1, .45)), (132.07, (.1, .1, .9), 5.1, (.35, -1, .45))],
}
prev = None
def cam_key(f, target, width, way):
    global prev
    target = Vector(target); d = Vector(way).normalized()
    dist = width / span
    rot = (-d).to_track_quat('-Z', 'Y').to_euler()
    if prev is not None: rot.make_compatible(prev)
    prev = rot
    key(cam, 'location', f, target + d * dist); key(cam, 'rotation_euler', f, rot)
    cam.data.dof.focus_distance = dist; cam.data.dof.keyframe_insert('focus_distance', frame=f)
    cam.data.dof.aperture_fstop = 1.8 if width < 1.4 else (3.5 if width < 2.2 else 9.0)
    cam.data.dof.keyframe_insert('aperture_fstop', frame=f)
cuts = []
for n in range(1, 15):
    ms = marks[n]
    if n > 1:
        cam_key(entries[n - 1] - 1, *marks[n - 1][-1][1:])
    for t, *rest in ms:
        f = entries[n - 1] if t == clock[n - 1]['start'] or abs(F(t) - entries[n - 1]) <= 1 else F(t)
        cam_key(f, *rest)
    cuts.append(entries[n - 1])
cam_key(F(129.33) - 1, *marks[14][4][1:])
cam_key(F(129.33), *marks[14][5][1:])

# ---------------------------------------------------------------- finish
for o in list(touched) + [cam, bolt, feed, hatch, egg, egg_root, b] + hens:
    bg = bag(o)
    if not bg: continue
    for fc in bg.fcurves:
        if fc.data_path == 'hide_render' or fc.modifiers: continue
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT' if (o.name, round(k.co.x)) in CONST else 'BEZIER'
            k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
        fc.update()
# hard cuts: camera holds to the frame before each entry
cb = bag(cam)
cutset = set(entries[1:]) | {F(129.33)}
for fc in cb.fcurves:
    for k in fc.keyframe_points:
        if round(k.co.x) + 1 in cutset: k.interpolation = 'CONSTANT'
cdb = bag(cam.data)
if cdb:
    for fc in cdb.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT' if round(k.co.x) + 1 in cutset else 'BEZIER'
scene.render.image_settings.file_format = 'PNG'
scene.render.use_overwrite = True
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / 'scene.blend'), compress=True)
landings = sorted([l for l in LOG if isinstance(l[0], float)], key=lambda x: x[0])
(out / 'landings.json').write_text(json.dumps({'notes': [l for l in LOG if not isinstance(l[0], float)],
                                               'landings': landings, 'span': span}, indent=1))
print('V2 BUILD OK', len(landings), 'landings; presenter objects removed', removed, '; ramps', restyled)
