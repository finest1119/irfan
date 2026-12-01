"""Quality v5 master builder for Kita Buat Dia SME-01 (Bar the Builder's pedal blender, air tembikai).

Same story, timing, audio cues, captions and Bar v3 as build_sme01_v4.py, and the same render CLI:

    python3 build_sme01_v5.py [--preview] [--cpu] [--head-check] [--until N]

It writes out_v5/{preview,full}/frames/f_####.png (360x640 every 3rd frame, or 1080x1920 every frame);
`python3 page4/assemble_v4.py KBD --v5 [--preview]` assembles them with the approved mix and cards.

v4's scene is built in memory (v3 and v4 are imported, never edited), then upgraded:
  * Quality v5 tools: scanned PBR (assetlib.apply_pbr) on the street, shophouse, timber, zinc, steel and canvas;
    the wide_street_01 HDRI; six library props; a deeper AgX grade.
  * Nothing pops: every v4 hide_render window is recorded and remapped to an arrival process (section
    wipes, carried-by-hand paths that start and end out of frame, ballistic drops, growth, liquid fills).
  * One source of truth for motion: `drive_state()` turns crank turns into chain, both sprockets, the
    friction roller (with the polished roller's slip), the belt pulley, the mitre shaft, the blade, the
    vortex and the blend progress (from blade revolutions), plus the table shake. `pour_model()` turns the
    jug's tilt angle into weir flow, jug level, stream thickness and glass level with the volume conserved.
  * Camera: per-beat lens/pitch matched to Mildly Elsewhere reference frames (REPORT.md table), the same
    one-take path and motivated whips, with eased drift through every hold.
  * Hybrid engine: ENGINE_MAP (per beat) renders wides in EEVEE and close-ups in Cycles; the worker splits
    each frame batch at engine boundaries, so the Dell's chain is unchanged.
  * Dell fixes re-implemented from the brief: Bar v3 skin on the insert hand, scanned timber grain, a real
    cleaver, a ballistic pour arc, true wedge pieces cut from the trapped wedge, striped rinds, and the
    fruit-settle tolerance .262 -> .266.
"""
from pathlib import Path
import hashlib
import math
import sys
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(ROOT / 'pipeline' / 'quality')]
import reel_v4_render as R
from reel_v4_render import FPS, frame

SECONDS = 83
OUT = 'out_v5'
DEPS = [HERE / 'build_sme01_v4.py', HERE / 'build_sme01_v3.py'] + [
    ROOT / 'pipeline/quality' / n for n in ('arrive.py', 'assetlib.py', 'probe.py', 'library.json')]
# Library assets the Dell must fetch first:  python pipeline/quality/fetch_library.py --only <id>
LIBRARY_IDS = ['wide_street_01', 'concrete_floor_worn_001', 'painted_plaster_wall', 'painted_metal_shutter',
               'rough_linen', 'hessian_230', 'metal_plate', 'corrugated_iron_02', 'wood_planks',
               'raw_plank_wall', 'palm_tree_bark', 'plastic_crate_01', 'plastic_monobloc_chair_01',
               'street_lamp_01', 'potted_plant_01', 'potted_plant_02', 'wooden_crate_01']

# Per-beat engine map (seconds). Wides stay EEVEE; hands, cleaver, wedges, pour, glass and the jug in Cycles.
# Switches sit inside whips so the look change hides in motion blur.
# Render budget (Irfan, 30 Nov): EEVEE by default; Cycles only for the true macro close-ups (<= ~10% of frames).
ENGINE_MAP = [(0.0, 83.01, 'EEVEE')]   # Irfan/chief 1 Dec: all EEVEE (Cycles 119 s/frame broke the Dell's 3 h budget)
EEVEE_EXPOSURE_OFFSET = 0.30             # EEVEE has no multi-bounce GI: matched to Cycles on shared frames (REPORT.md)
CYCLES_SAMPLES, EEVEE_SAMPLES = 64, 16  # all-EEVEE master; 16 spp for the Dell budget (chief, 1 Dec)


def engine_at(n):
    t = (n - 1) / FPS
    for a, b, e in ENGINE_MAP:
        if a <= t < b:
            return e
    return ENGINE_MAP[-1][2]


# ------------------------------------------------------------------ render CLI patches (no shared file edited)
def _working_dir(script, preview):
    return script.parent / OUT / ('preview' if preview else 'full')


def _devices(scene, cpu):
    """OptiX, then CUDA (Dell/Asus RTX), then Metal + CPU (Mac), else CPU."""
    import bpy
    prefs = bpy.context.preferences.addons['cycles'].preferences
    chosen = None
    if not cpu:
        for kind in ('OPTIX', 'CUDA', 'METAL'):
            try:
                prefs.compute_device_type = kind
                prefs.refresh_devices()
            except (TypeError, RuntimeError):
                continue
            if any(d.type == kind for d in prefs.devices):
                chosen = kind
                break
    for d in prefs.devices:
        d.use = chosen is not None and (d.type == chosen or (chosen == 'METAL' and d.type == 'CPU'))
    scene.cycles.device = 'GPU' if chosen else 'CPU'
    print('Cycles:', chosen or 'CPU', ', '.join(d.name for d in prefs.devices if d.use), flush=True)


_orig_configure = R.configure


def _configure(scene, preview, cpu, engine='CYCLES'):
    _orig_configure(scene, preview, cpu)
    scene.cycles.samples = 1 if preview else CYCLES_SAMPLES
    scene.cycles.adaptive_threshold = .18 if preview else .03
    scene.cycles.texture_limit_render = '512' if preview else '2048'    # VRAM cap for the 4 GB card
    scene.render.use_persistent_data = False
    if hasattr(scene.cycles, 'denoising_use_gpu'):
        scene.cycles.denoising_use_gpu = not preview
    if engine == 'EEVEE':
        import assetlib as AL
        AL.use_eevee(scene, samples=4 if preview else EEVEE_SAMPLES)
        ee = scene.eevee
        for attr, val in (('use_raytracing', True), ('use_shadows', True), ('use_gtao', True),
                          ('shadow_ray_count', 2), ('shadow_step_count', 8), ('use_volumetric_shadows', False)):
            if hasattr(ee, attr):
                try:
                    setattr(ee, attr, val)
                except Exception:
                    pass
        if hasattr(ee, 'ray_tracing_options'):
            ee.ray_tracing_options.resolution_scale = '2' if preview else '1'
        scene.view_settings.exposure = scene.get('q_exposure', scene.view_settings.exposure) + EEVEE_EXPOSURE_OFFSET
    else:
        scene.render.engine = 'CYCLES'
        scene.view_settings.exposure = scene.get('q_exposure', scene.view_settings.exposure)


def _worker(script, build, seconds, argv):
    """reel_v4_render.worker with the engine map: each batch is split at engine boundaries."""
    import argparse
    import bpy
    ap = argparse.ArgumentParser()
    for flag in ('--preview', '--prepare', '--cpu', '--head-check'):
        ap.add_argument(flag, action='store_true')
    ap.add_argument('--range', nargs=2, type=int)
    a = ap.parse_args(argv)
    folder = R.working_dir(script, a.preview)
    blend = folder / 'timeline.blend'
    if a.prepare:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = build()
        R.ease_curves()
        scene.frame_start, scene.frame_end = 1, seconds * FPS
        _configure(scene, a.preview, a.cpu)
        scene.frame_set(1)
        bpy.context.preferences.filepaths.save_version = 0
        draft = folder / 'timeline.new.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(draft), compress=True, relative_remap=True)
        draft.replace(blend)
        return
    if not a.range:
        raise SystemExit('Launch this script with python3 for preparation, resume and device recovery.')
    if (folder / 'sources.sha256').read_text() != R.source_digest(script):
        raise RuntimeError('Scene sources changed. Restart this build to prepare its new timeline.')
    scene = bpy.context.scene
    step = R.PREVIEW_STEP if a.preview else 1
    output = folder / 'frames'
    if a.head_check:
        output = folder / 'hook-check'
        output.mkdir(exist_ok=True)
        step = 1
    numbers = list(range(a.range[0], a.range[1] + 1, step))
    segments = []
    for n in numbers:
        e = 'CYCLES' if (a.head_check or a.cpu and False) else engine_at(n)
        if segments and segments[-1][2] == e:
            segments[-1][1] = n
        else:
            segments.append([n, n, e])
    for lo, hi, e in segments:
        _configure(scene, a.preview, a.cpu, e)
        scene.frame_start, scene.frame_end, scene.frame_step = lo, hi, step
        if a.head_check:
            scene.cycles.samples = 3
            scene.render.use_motion_blur = True
        scene.render.filepath = str(output / 'f_')
        print(f'ENGINE {e} frames {lo}..{hi} step {step}', flush=True)
        if 'FINISHED' not in bpy.ops.render.render(animation=True):
            raise RuntimeError('Blender interrupted the frame range')


R.working_dir = _working_dir
R.devices = _devices
R.configure = _configure
R.worker = _worker


def _deps_guard(preview):
    """v4's digest covers this file only; also invalidate the cached timeline when v3, v4 or a tool changes."""
    digest = hashlib.sha256(b''.join(p.read_bytes() for p in DEPS)).hexdigest()
    folder = _working_dir(Path(__file__).resolve(), preview)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = folder / 'deps.sha256'
    if not stamp.is_file() or stamp.read_text() != digest:
        for name in ('timeline.blend', 'sources.sha256'):
            if (folder / name).exists():
                (folder / name).unlink()
        stamp.write_text(digest)


# ------------------------------------------------------------------ v3 with the Dell settle tolerance
def load_v3():
    if 'build_sme01_v3' in sys.modules and getattr(sys.modules['build_sme01_v3'], 'Q_V5', False):
        return sys.modules['build_sme01_v3']
    path = HERE / 'build_sme01_v3.py'
    src = path.read_text()
    old, new = '.035<pose.translation.z<.262:', '.035<pose.translation.z<.266:'
    if old in src:                       # older checkouts: apply the Dell's DELL-LOCAL settle limit in memory
        src = src.replace(old, new)
    assert src.count(new) == 1, 'v3 settle tolerance not found'
    mod = types.ModuleType('build_sme01_v3')
    mod.__file__ = str(path)
    mod.Q_V5 = True
    sys.modules['build_sme01_v3'] = mod
    exec(compile(src, str(path), 'exec'), mod.__dict__)
    return mod


# ------------------------------------------------------------------ recording v4's keys and visibility
VIS = []            # (objects, intervals)
DEFER = {}          # (name, prop) -> events, applied after the build
DEFER_NAMES = ('First serving', 'Optical axis', 'Continuous workshop camera', 'Bar · manual handling pose',
               'Wiping cloth at the contact patch', 'Service jug pivot', 'Melon juice and meniscus',
               'Cleaver', 'Chunk trapped against a stationary wing', 'Pour ripple')
DEFER_PREFIX = ('Diced melon', 'Rain tapping zinc', 'Bayonet lid', 'Folding table plank', 'Table trestle',
                'Pour splash drop')
OLD_GRIP = {}       # roller part name -> offsets


def _rec_visible(objects, intervals):
    VIS.append((list(objects), list(intervals)))


def _rec_keys(obj, prop, events):
    name = getattr(obj, 'name', '')
    if type(obj).__name__ == 'ShapeKey' and prop == 'value' and len(events) > 30:
        DEFER[('grip', prop)] = (obj, list(events))
        return
    if name in DEFER_NAMES or name.startswith(DEFER_PREFIX):
        DEFER[(name, prop)] = (obj, list(events))
        return
    if prop == 'location' and events and round(events[0][0], 2) in (23.82, 24.94) and len(events) == 3:
        DEFER[(name, prop)] = (obj, list(events))
        OLD_GRIP[name] = events
        return
    R.keys(obj, prop, events)


def _clear(obj, path):
    import arrive
    ad = getattr(obj, 'animation_data', None)
    if not ad or not ad.action:
        return
    for fc in list(arrive._fcurves(obj)):
        if fc.data_path == path:
            for bag in _bags(obj):
                if fc in list(bag.fcurves):
                    bag.fcurves.remove(fc)


def _bags(obj):
    from bpy_extras import anim_utils
    ad = obj.animation_data
    bag = anim_utils.animdata_get_channelbag_for_assigned_slot(ad) if ad and ad.action else None
    return [bag] if bag else []


def lerp_events(events, t):
    """Linear sample of (t, vec) events (for planning only; Blender interpolates the real keys)."""
    from mathutils import Vector
    if t <= events[0][0]:
        return Vector(events[0][1])
    for (a, va), (b, vb) in zip(events, events[1:]):
        if a <= t <= b:
            u = (t - a) / max(b - a, 1e-9)
            return Vector(va).lerp(Vector(vb), u)
    return Vector(events[-1][1])


# ------------------------------------------------------------------ camera: reference match + drift
# Beat -> (reference, applied lens mm (36 mm vertical sensor), pitch target deg, max pitch change deg)
BEATS = [(0, 3, 'R2', 30, -25, 10), (3, 14, 'R1', 28, -12, 10), (14, 23, 'R4', 32, -8, 8),
         (23, 30, 'R5', 32, -35, 10), (30, 41, 'R4', 32, -8, 8), (41, 50, 'R3', 40, -20, 10),
         (50, 60, 'R5', 36, -40, 10), (60, 71, 'R7', 30, -10, 8), (71, 76, 'R8', 30, -30, 10),
         (76, 81, 'R9', 30, 10, 12), (81, 84, 'R10', 28, -6, 8)]
V4_LENS = 43.
DRIFT_DEG_S, DRIFT_PUSH_S, DRIFT_MAX_DEG = 6.5, .035, 16.


def beat_of(t):
    for b in BEATS:
        if b[0] <= t < b[1]:
            return b
    return BEATS[-1]


def match_view(t, aim, delta):
    """Keep the subject's size (distance scales with the lens) and pitch toward the reference."""
    from mathutils import Vector
    _a, _b, _ref, lens, pitch, cap = beat_of(t)
    d = Vector(delta) * (lens / V4_LENS)
    horiz = math.hypot(d.x, d.y)
    length = d.length
    cur = -math.degrees(math.atan2(d.z, horiz))           # camera pitch (negative looks down)
    new = cur + max(-cap, min(cap, pitch - cur))
    el = math.radians(-new)
    az = math.atan2(d.y, d.x)
    d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * length
    return Vector(aim), d, lens


# Contact-sheet review (1 Dec): holds that read as a blur or were too tight at phone size.
# Clearance (every 2nd frame): lift over the service shelf and napkin (59.6 s); swing wide of Bar (74.9 s).
DETOUR = {58.9: (0, 0, .16), 74.65: (0, -.50, .08)}
PULL_OUT = {17.47: 1.7, 18.52: 1.7, 37.14: 1.6, 40.65: 1.6, 41.42: 1.55, 43.65: 1.55}
# The rain beat showed only zinc tubes: look down across the zinc edge to the street and the stall below.
REAIM = {76.91: ((.55, .45, 2.05), (.55, -1.95, 1.05), 24.), 79.12: ((.55, .45, 2.05), (.42, -1.85, .95), 24.)}


def camera_views(aims, cams):
    """v4 (t, aim) and (t, aim+delta) events -> matched views with drift through each hold."""
    from mathutils import Vector, Matrix
    raw = [(t, Vector(a), Vector(c) - Vector(a)) for (t, a), (_t, c) in zip(aims, cams)]
    views = []
    for t, a, d in raw:
        k = PULL_OUT.get(round(t, 2), 1.)
        _t, a2, d2, l2 = (t,) + match_view(t, a, d * k)
        if round(t, 2) in REAIM:
            aa, dd, ll = REAIM[round(t, 2)]
            a2, d2, l2 = Vector(aa), Vector(dd), ll
        views.append((t, a2, d2, l2))
    out = [views[0]]
    holds = []
    for i in range(1, len(views)):
        t0, a0, d0, l0 = views[i - 1]
        t1, a1, d1, l1 = views[i]
        held = (raw[i][1] - raw[i - 1][1]).length < 1e-6 and (raw[i][2] - raw[i - 1][2]).length < 1e-6
        if held and t1 - t0 > .35:
            dur = t1 - t0
            key = round(a0.x * 7 + a0.y * 13 + a0.z * 17, 2)
            sign = 1 if int(key * 100) % 2 else -1
            ang = math.radians(min(DRIFT_MAX_DEG, DRIFT_DEG_S * dur)) * sign
            push = max(.86, 1 - DRIFT_PUSH_S * dur)
            d = (Matrix.Rotation(ang, 3, 'Z') @ d0) * push
            d.z += .006 * dur
            a = a0 + Vector((0, 0, .004 * dur))
            out.append((t1, a, d, l1))
            holds.append((t0, t1))
            # the next move leaves from the drifted pose
            views[i] = (t1, a, d, l1)
        else:
            out.append(views[i])
    return out, holds


def apply_camera(scene):
    import bpy
    cam = bpy.data.objects['Continuous workshop camera']
    track = bpy.data.objects['Optical axis']
    _o, aims = DEFER.pop(('Optical axis', 'location'))
    _o, cams = DEFER.pop(('Continuous workshop camera', 'location'))
    views, holds = camera_views(aims, cams)
    # clearance: a move whose straight path would pass through the blender jug arcs over its lid instead
    from mathutils import Vector
    jug_axis_xy, safe = Vector((.571, -.183)), .19
    out = [views[0]]
    for (t0, a0, d0, l0), (t1, a1, d1, l1) in zip(views, views[1:]):
        c0, c1 = a0 + d0, a1 + d1
        worst = min(((c0.lerp(c1, u)).to_2d() - jug_axis_xy).length for u in [k / 20 for k in range(21)]
                    if 1.05 < c0.lerp(c1, u).z < 1.5) if any(1.05 < c0.lerp(c1, k / 20).z < 1.5 for k in range(21)) else 9
        detour = DETOUR.get(round(t0, 2))
        if detour is not None:
            out.append(((t0 + t1) / 2, a0.lerp(a1, .5), c0.lerp(c1, .5) + Vector(detour) - a0.lerp(a1, .5),
                        (l0 + l1) / 2))
            print(f'CAMERA detour {t0:.2f}-{t1:.2f}s {detour}', flush=True)
        elif worst < safe and t1 - t0 > .5:
            tm = (t0 + t1) / 2
            am = a0.lerp(a1, .5)
            cm = c0.lerp(c1, .5)
            # round the jug's right side, clear of the lid and of Bar's arm (which reaches in from the left)
            cm.z = 1.58
            cm.x = jug_axis_xy.x + .32
            cm.y = jug_axis_xy.y + .05
            out.append((tm, am, cm - am, (l0 + l1) / 2))
            print(f'CAMERA arc over the jug {t0:.2f}-{t1:.2f}s', flush=True)
        out.append((t1, a1, d1, l1))
    views = out
    R.keys(track, 'location', [(t, tuple(a)) for t, a, d, l in views])
    R.keys(cam, 'location', [(t, tuple(a + d)) for t, a, d, l in views])
    for t, a, d, l in views:
        cam.data.lens = l
        cam.data.keyframe_insert('lens', frame=frame(t))
    cam['q_airborne'] = True
    scene['q_camera_views'] = [[round(t, 3), *[round(x, 4) for x in a], *[round(x, 4) for x in d], l]
                               for t, a, d, l in views]
    scene['q_holds'] = [list(h) for h in holds]
    print(f'CAMERA {len(views)} views, {len(holds)} holds given drift', flush=True)
    return cam, track


# ------------------------------------------------------------------ geometry helpers
def in_view(scene, objs, f, margin=.12):
    import arrive
    scene.frame_set(f)
    deps = bpy_deps()
    for o in objs:
        if o.type != 'MESH':
            continue
        lo, hi = arrive.world_bbox(o, scene, deps)
        if arrive._in_view(scene, scene.camera, lo, hi, margin=margin):
            return True
    return False


def bpy_deps():
    import bpy
    return bpy.context.evaluated_depsgraph_get()


def meshes(objs):
    out = []
    for o in objs:
        for x in [o, *o.children_recursive]:
            if x.type == 'MESH' and x not in out:
                out.append(x)
    return out


def first_offscreen(scene, objs, t0, t1, step=1, margin=.12):
    """First frame in [t0, t1] where no mesh of objs is in view (for 3 frames running), or None."""
    for f in range(frame(t0), frame(t1) + 1, step):
        if not any(in_view(scene, objs, g, margin) for g in (f - 1, f, f + 1)):
            return f
    return None


def offscreen_point(scene, obj_list, start, direction, t, max_d=3.):
    """Smallest move along direction from start that takes obj_list (rigidly) out of view at time t."""
    from mathutils import Vector
    import arrive
    f = frame(t)
    scene.frame_set(f)
    deps = bpy_deps()
    boxes = [arrive.world_bbox(o, scene, deps) for o in meshes(obj_list)]
    centre = sum(((lo + hi) / 2 for lo, hi in boxes), Vector()) / max(1, len(boxes))
    d = Vector(direction).normalized()
    k = .05
    while k < max_d:
        shift = Vector(start) - centre + d * k
        if not any(arrive._in_view(scene, scene.camera, lo + shift, hi + shift, margin=.12) for lo, hi in boxes):
            return Vector(start) + d * (k + .06)
        k += .03
    return Vector(start) + d * max_d


# ------------------------------------------------------------------ Q_Clip windows (wipes, sections, fills)
def clip_mod(obj, axis_local, start=-10.):
    import arrive
    ng = arrive._clip_group()
    mod = obj.modifiers.new('Q_Clip_v5', 'NODES')
    mod.node_group = ng
    arrive._mod_set(mod, arrive._socket_id(ng, 'Axis'), tuple(axis_local))
    arrive._mod_set(mod, arrive._socket_id(ng, 'Start'), start)
    cut = arrive._mod_set(mod, arrive._socket_id(ng, 'Cut'), 1e3)
    axis = arrive._mod_set(mod, arrive._socket_id(ng, 'Axis'), tuple(axis_local))
    return mod, cut, axis


def local_extent(obj, axis_local):
    import arrive
    pts = arrive._eval_local_verts(obj)
    dots = [p.dot(axis_local) for p in pts] or [0.]
    return min(dots), max(dots)


def key_cut(obj, path, events, interp='SINE'):
    """events: (frame, value); eased between consecutive keys."""
    import arrive
    mod_name = path.split('"')[1]
    mod = obj.modifiers[mod_name]
    sid = path.split('.inputs.')[1].split('.')[0] if '.inputs.' in path else path.split('"')[3]
    for f, val in events:
        arrive._mod_set(mod, sid, val)
        obj.keyframe_insert(path, frame=f)
    arrive._set_interp(obj, path, [f for f, _ in events], interp, 'EASE_IN_OUT')


def wipe(obj, axis_world, windows, dur=10, kind='wipe'):
    """Reveal (grow along axis) at each window start and retract at its end; deleted outside windows."""
    import arrive
    import bpy
    from mathutils import Vector
    bpy.context.scene.frame_set(frame(windows[0][0]))
    for o in meshes([obj]):
        a = (o.matrix_world.to_3x3().inverted() @ Vector(axis_world)).normalized()
        lo, hi = local_extent(o, a)
        pad = 1e-3 * max(hi - lo, 1e-3) + 1e-5
        mod, cut, _ax = clip_mod(o, a, start=lo)
        ev = [(1, lo - pad)]
        for t0, t1 in windows:
            f0, f1 = frame(t0), frame(t1)
            ev += [(f0, lo - pad), (f0 + dur, hi + pad)]
            if t1 < SECONDS:
                ev += [(f1 - dur, hi + pad), (f1, lo - pad)]
            arrive._stamp(o, f0, f0 + dur, kind)
        key_cut(o, cut, ev)
        o.hide_render = False


def section(objs, axis_world, plane_point, windows, dur=10, part_min=10):
    """Optical section: a plane sweeps in from the camera side; each part collapses onto it as the plane
    passes (at least part_min frames per part, so small parts never vanish in one frame) and is deleted
    once wholly beyond. Restored by the mirror sweep. windows: (t_cut, t_restore) in seconds."""
    from mathutils import Vector
    import bpy
    import arrive
    sc = bpy.context.scene
    sc.frame_set(frame(windows[0][0]) - dur - 1)
    A = Vector(axis_world).normalized()
    P = Vector(plane_point).dot(A)
    parts = []
    for o in meshes(objs):
        mw = o.matrix_world
        a = (mw.to_3x3().inverted() @ A).normalized()
        # snap to the nearest local axis: check_pops measures local bounding boxes, and an oblique slab
        # has a large local box even when it is thin, so a part must shrink along one of its own axes
        k = max(range(3), key=lambda i: abs(a[i]))
        a = Vector([(1. if a[k] > 0 else -1.) if i == k else 0. for i in range(3)])
        lo, hi = local_extent(o, a)
        pl = (mw.inverted() @ Vector(plane_point)).dot(a)
        ws = [(mw @ Vector(c)).dot(A) for c in o.bound_box]
        parts.append((o, a, lo, hi, pl, min(ws), max(ws)))
    G = max(p[6] for p in parts)
    span = max(G - P, 1e-4)
    for o, a, lo, hi, pl, wlo, whi in parts:
        if whi <= P:
            continue                                   # never crosses the plane
        mod, cut, _ax = clip_mod(o, a, start=lo)
        target = pl if wlo < P else lo - 1e-4
        ev = [(1, hi + 1e-4)]
        for t0, t1 in windows:
            f0, f1 = frame(t0) - dur, frame(t1)
            fs = f0 + dur * (G - whi) / span
            fe = max(fs + part_min, f0 + dur * (G - max(P, wlo)) / span)
            rs, re = f1 - (fe - f0), f1 - (fs - f0)
            ev += [(fs, hi + 1e-4), (fe, target), (rs, target), (re, hi + 1e-4)]
            arrive._stamp(o, fs, fe, 'section'); arrive._stamp(o, rs, re, 'section')
        key_cut(o, cut, ev, interp='LINEAR')


# ------------------------------------------------------------------ the single source of motion
def drive_state(v, intervals, gain_fn):
    """Integrate crank turns -> everything downstream. Returns a sampler: t -> dict."""
    RING, COG = v.RING_TEETH, v.COG_TEETH
    TYRE, ROLL_R, SHEAVE_A, SHEAVE_B = .353, .061, .055, .045
    dt = 1 / (FPS * 4)
    table = []
    turns = roll = 0.
    t = 0.
    while t <= SECONDS + .2:
        rate = sum(v.ease(a, a + .3, t) * (1 - v.ease(b - .31, b, t)) for a, b in intervals) * .65
        wheel = turns * RING / COG
        table.append((t, turns, roll, rate))
        turns += dt * rate
        roll += dt * rate * RING / COG * gain_fn(t) * TYRE / ROLL_R
        t += dt
    sheave = SHEAVE_A / SHEAVE_B

    def at(tt):
        i = min(len(table) - 1, max(0, int(round(tt / dt))))
        t_, turns_, roll_, rate_ = table[i]
        pulley = roll_ * sheave
        return dict(turns=turns_, wheel=turns_ * RING / COG, roller=roll_, pulley=pulley, shaft=pulley,
                    blade=pulley, rate=rate_)
    return at


# ------------------------------------------------------------------ jug and glass volumes
def jug_samples(v):
    """Interior of the jug bore (jug-local metres) as weighted points (numpy arrays)."""
    import numpy as np
    pts, ws = [], []
    nz, nr, na = 44, 10, 30
    z0, z1 = .0202, .287
    for i in range(nz):
        z = z0 + (z1 - z0) * (i + .5) / nz
        rmax = v.bore_radius(min(z, .255)) - .00018
        for j in range(nr):
            r = rmax * math.sqrt((j + .5) / nr)
            w = math.pi * rmax * rmax / nr / na * (z1 - z0) / nz
            for k in range(na):
                a = math.tau * (k + .5 * (j % 2)) / na
                pts.append((r * math.cos(a), r * math.sin(a), z, 1.))
                ws.append(w)
    return np.array(pts), np.array(ws)


def _zsorted(samples, mw):
    import numpy as np
    pts, ws = samples
    M = np.array(mw)
    z = pts @ M[2]
    order = np.argsort(z)
    return z[order], np.cumsum(ws[order])


def vol_below(samples, mw, H):
    import numpy as np
    zs, cum = _zsorted(samples, mw)
    return float(np.interp(H, zs, cum, left=0., right=cum[-1]))


def level_for(samples, mw, V, pre=None):
    import numpy as np
    zs, cum = pre if pre is not None else _zsorted(samples, mw)
    return float(np.interp(V, cum, zs))


def rim_low(mw, r=.103, z=.287, n=72):
    from mathutils import Vector
    return min((mw @ Vector((r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n), z))).z for k in range(n))


GLASS_PROFILE = [(0, .017), (.0358, .0182), (.0398, .026), (.05128, .154)]


def glass_volume_z(z, scale=.79):
    """Volume (m^3) of the serving glass's drink up to local height z (solid of revolution)."""
    vol = 0.
    n = 200
    for i in range(n):
        za = .017 + (z - .017) * i / n
        zb = .017 + (z - .017) * (i + 1) / n
        zm = (za + zb) / 2
        r = 0.
        for (r0, h0), (r1, h1) in zip(GLASS_PROFILE, GLASS_PROFILE[1:]):
            if h0 <= zm <= h1:
                r = r0 + (r1 - r0) * (zm - h0) / max(h1 - h0, 1e-9)
        vol += math.pi * r * r * (zb - za)
    return vol * scale ** 3


def glass_level_for(V, scale=.79):
    lo, hi = .017, .154
    if V <= 0:
        return lo - .002
    for _ in range(30):
        mid = (lo + hi) / 2
        if glass_volume_z(mid, scale) < V:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ------------------------------------------------------------------ drivers -> keys
def bake_drivers(scene):
    """Any driver (ours or a v3/v4 one) becomes per-frame keys, then the driver is removed, so the
    timeline evaluates identically under --disable-autoexec on every machine."""
    import bpy
    found = []
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.shape_keys, bpy.data.materials,
                 bpy.data.node_groups, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.worlds):
        for idb in coll:
            for owner in (idb, getattr(idb, 'node_tree', None)):
                ad = getattr(owner, 'animation_data', None) if owner is not None else None
                if ad and ad.drivers:
                    found += [(owner, d.data_path, d.array_index) for d in ad.drivers]
    if not found:
        print('V5 drivers: none to bake', flush=True)
        return 0
    values = {k: [] for k in found}
    for f in range(scene.frame_start, SECONDS * FPS + 1):
        scene.frame_set(f)
        for owner, path, idx in found:
            val = owner.path_resolve(path)
            values[(owner, path, idx)].append((f, val[idx] if hasattr(val, '__len__') else val))
    for (owner, path, idx), seq in values.items():
        owner.driver_remove(path, idx)
        for f, val in seq:
            prop = owner.path_resolve(path)
            if hasattr(prop, '__len__'):
                prop[idx] = val
            else:
                head, _, tail = path.rpartition('.')
                target = owner.path_resolve(head) if head else owner
                setattr(target, tail.split('[')[0], val) if '[' not in tail else None
            owner.keyframe_insert(path, index=idx, frame=f)
    print(f'V5 drivers: baked {len(found)} to keys', flush=True)
    return len(found)


# ------------------------------------------------------------------ build
def build():
    import bpy
    import bmesh
    from math import sin, cos, pi, tau
    from mathutils import Vector as V, Matrix, Quaternion, Euler
    import arrive
    import assetlib as AL

    v = load_v3()
    import build_sme01_v4 as v4
    VIS.clear(); DEFER.clear(); OLD_GRIP.clear()
    v4.visible = _rec_visible
    v4.keys = _rec_keys
    scene = v4.build()
    if bpy.context.window is not None:          # v3's settling scene can leave the window on another scene
        bpy.context.window.scene = scene
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, 100
    scene.render.fps = FPS
    O = bpy.data.objects
    P = v.P
    jar = V((v.JX, v.JY, v.JBASE))
    top = jar.z + .297
    print('V5 build: v4 scene ready,', len(VIS), 'visibility groups,', len(DEFER), 'deferred key sets', flush=True)
    cam, track = apply_camera(scene)

    # ================================================================ look: scans, sky, props, grade
    def tint(hexs, mean=.30):
        h = hexs.lstrip('#')
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        lin = [((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c]
        return tuple(min(1.6, x / mean) for x in lin)

    cache = {}

    def scan(obj, tex, **kw):
        if obj.type not in ('MESH', 'CURVE'):
            return
        key = (tex, tuple(sorted((k, str(x)) for k, x in kw.items())), tuple(round(s, 3) for s in AL._world_scale(obj)))
        if key in cache and obj.type == 'MESH':
            obj.data.materials.clear()
            obj.data.materials.append(cache[key])
            return
        cache[key] = AL.apply_pbr(obj, tex, name=f'v5 {tex}', **kw)

    plans = [  # (object name prefix, texture, kwargs)
        ('Shaded pavement', 'concrete_floor_worn_001', dict(scale=1.0, tint=tint('9b9589', .42), wear=.35)),
        ('Shophouse across the lane', 'painted_plaster_wall', dict(scale=1.0, tint=tint('d8c7ad', .55), wear=.45)),
        ('Plaster sill', 'painted_plaster_wall', dict(scale=.6, tint=tint('d8c7ad', .55), wear=.3)),
        ('Limewash plinth', 'painted_plaster_wall', dict(scale=.8, tint=tint('82a79e', .55), wear=.6)),
        ('Painted louvre', 'painted_metal_shutter', dict(scale=.6, tint=tint('8fb2a8', .45), wear=.25)),
        ('Tensioned canvas panel', None, None), ('Scalloped valance', None, None),
        ('Awning upright', 'metal_plate', dict(scale=.5, wear=.45)),
        ('Corner brace', 'metal_plate', dict(scale=.5, wear=.45)),
        ('Valance rail', 'metal_plate', dict(scale=.5, wear=.45)),
        ('Awning zinc extension', 'corrugated_iron_02', dict(scale=.4, wear=.3)),
        ('Rolled zinc rib', 'corrugated_iron_02', dict(scale=.4, wear=.2)),
        ('Folding table plank', 'wood_planks', dict(scale=.7, tint=tint('8a5d3f', .34), wear=.2)),
        ('Service shelf', 'wood_planks', dict(scale=.7, tint=tint('8a5d3f', .34), wear=.15)),
        ('Oiled chopping board', 'raw_plank_wall', dict(scale=.35, tint=tint('a8774f', .40), wetness=.15)),
        ('Tapered palm trunk', 'palm_tree_bark', dict(scale=.45)),
        ('Old frond scar', 'palm_tree_bark', dict(scale=.45)),
        ('Canvas counter apron', 'hessian_230', dict(scale=1.0, tint=tint('31595b', .40))),
    ]
    count = 0
    for o in list(scene.objects):
        for pre, tex, kw in plans:
            if o.name.startswith(pre) and o.type == 'MESH':
                if tex is None:      # alternate petrol / cream canvas panels keep their stripe colour
                    src = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else ''
                    col = '427778' if 'Petrol' in src else 'e5dbc0'
                    scan(o, 'rough_linen', scale=2.5, tint=tint(col, .45), wear=.15)
                else:
                    scan(o, tex, **kw)
                count += 1
                break
    print('V5 look: apply_pbr on', count, 'objects,', len(cache), 'materials', flush=True)

    # One Bar v3 skin everywhere (rider body, insert hand and forearm share MI_Superhero_Male since the Dell fix).
    # The texture's arms/hands are much lighter than the face; pull every region toward the approved face tone.
    skin = bpy.data.materials['MI_Superhero_Male']
    snt = skin.node_tree
    tinted = snt.nodes['Mix (Legacy)']
    trim = snt.nodes['Mix (Legacy).001']
    tone = snt.nodes.new('ShaderNodeMixRGB')
    tone.name = 'v5 Bar v3 face tone'
    tone.inputs['Fac'].default_value = .85
    tone.inputs['Color2'].default_value = (.22, .105, .062, 1.)   # linear albedo of the approved v3 face
    snt.links.new(tinted.outputs['Color'], tone.inputs['Color1'])
    snt.links.new(tone.outputs['Color'], trim.inputs['Color1'])
    sbs = snt.nodes['Principled BSDF']
    sbs.inputs['Specular IOR Level'].default_value = .30         # less sheen: close hands under the strip light read pale
    # Only two meshes render skin (rider body and insert hand/forearm); both use this material. The insert hand
    # still read pale at the jug top (54-55 s, 72-74 s): the jug's strip light and stall bounce sit a hand's
    # width away and AgX desaturates the highlight. Exclude the insert hand from those two lights.
    try:
        rc = bpy.data.collections.new('v5 skin: no jug strip light')
        for o in meshes([O['Bar · manual handling pose']]):
            rc.objects.link(o)
        for name in ('Edge on the jug', 'Juice stall bounce'):
            lo = O.get(name)
            if lo is not None:
                lo.light_linking.receiver_collection = rc
        for co in rc.collection_objects:
            co.light_linking.link_state = 'EXCLUDE'
        print('V5 skin: insert hand excluded from jug strip light and bounce', flush=True)
    except Exception as exc:                                     # older Blender without light linking
        print('V5 skin: light linking unavailable', exc, flush=True)
    for o in scene.objects:
        if o.type == 'MESH' and o.name.startswith('Bar ·'):
            for sl in o.material_slots:
                if sl.material and 'skin' in sl.material.name.lower():
                    sl.material = skin
    # Deeper, wetter flesh: the scanned-light grade washed it toward salmon.
    for name in ('Fresh watermelon flesh',):
        m = bpy.data.materials[name]
        bsf = m.node_tree.nodes['Principled BSDF']
        src = bsf.inputs['Base Color'].links[0].from_socket
        hs = m.node_tree.nodes.new('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = 1.35, .78
        m.node_tree.links.new(src, hs.inputs['Color'])
        m.node_tree.links.new(hs.outputs['Color'], bsf.inputs['Base Color'])
    # Sky and grade.
    AL.set_hdri('wide_street_01', strength=.42, rotation_deg=135., background_strength=.75, scene=scene)
    for ob in scene.objects:
        if ob.type == 'LIGHT':
            if ob.name.startswith('Cool open shopfront'):
                ob.data.energy *= .45
            elif ob.name.startswith('Juice stall bounce'):
                ob.data.energy *= .55
    vs = scene.view_settings
    vs.view_transform = 'AgX'
    vs.look = 'AgX - Punchy'
    vs.exposure = 1.25
    scene['q_exposure'] = vs.exposure
    for name in ('Pressed clear glass', 'Formed polycarbonate', 'Condensed water'):
        m = bpy.data.materials.get(name)
        if m is None:
            continue
        nt_ = m.node_tree
        outn = next(n for n in nt_.nodes if n.bl_idname == 'ShaderNodeOutputMaterial')
        tr = nt_.nodes.new('ShaderNodeBsdfTransparent')
        gl = nt_.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .02
        lw = nt_.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .07   # clearer: fruit reads
        mx = nt_.nodes.new('ShaderNodeMixShader')
        nt_.links.new(lw.outputs['Fresnel'], mx.inputs[0])
        nt_.links.new(tr.outputs[0], mx.inputs[1]); nt_.links.new(gl.outputs[0], mx.inputs[2])
        nt_.links.new(mx.outputs[0], outn.inputs['Surface'])
        if hasattr(m, 'surface_render_method'):
            m.surface_render_method = 'BLENDED'
        if hasattr(m, 'use_raytrace_refraction'):
            m.use_raytrace_refraction = False
    for m in bpy.data.materials:            # EEVEE refraction on glass, juice and water
        if m.node_tree and any(n.bl_idname == 'ShaderNodeBsdfPrincipled' and
                               n.inputs['Transmission Weight'].default_value > .5 and
                               m.name not in ('Pressed clear glass', 'Formed polycarbonate', 'Condensed water')
                               for n in m.node_tree.nodes):
            if hasattr(m, 'use_raytrace_refraction'):
                m.use_raytrace_refraction = True
            if hasattr(m, 'surface_render_method'):
                m.surface_render_method = 'DITHERED'

    # Library props, standing on the pavement from frame 1 (nothing arrives in view).
    props = [('plastic_crate_01', (2.18, .98, 0), 12, 1.), ('plastic_crate_01', (2.20, .95, .276), -8, 1.),
             ('wooden_crate_01', (.62, 1.32, 0), 3, .9), ('plastic_monobloc_chair_01', (-1.45, 1.55, 0), 205, 1.),
             ('street_lamp_01', (-3.3, 3.95, 0), 0, 1.), ('potted_plant_01', (2.75, 4.25, 0), 30, 1.),
             ('potted_plant_02', (-2.85, 4.25, 0), -20, 1.)]
    roots = []
    for mid, at, yaw, sc in props:
        r = AL.append_model(mid, location=at, rotation=(0, 0, yaw), scale=sc, name='v5 prop ' + mid)
        roots.append((r, at[2]))
    arrive._sync(scene)
    deps = bpy_deps()
    for r, z in roots:
        lo, hi = arrive.world_bbox(r, scene, deps)
        r.location.z += z - lo.z
    # the market sample wedge moves aside so the trapped wedge lands on clear board
    sample = O['Market sample']
    sample.location = (.17, 1.06, .915 + .14 * .22)     # beside the board on the table plank: never hidden

    # ================================================================ Dell fixes (DELL-LOCAL, commit 1ad2a45)
    # v3/v4 already carry the settle limit .266, the Bar v3 hand/sleeve/cuff materials, the timber grain,
    # the pole-to-pole rind stripes, the real cleaver ('Cleaver'), the flat wedge pose and the pour arc.
    # v5 keeps those objects and materials and only changes how they arrive (no hide_render pops):
    hand = O['Bar · manual handling pose']
    cleaver = O['Cleaver']
    for n in [n for n in ('Diced melon',) for o in list(scene.objects) if o.name.startswith(n)]:
        pass
    # The trapped wedge is cut into the Dell's four sectors from its own geometry (fan cuts through the tip),
    # so the cleaver visibly makes them and nothing is swapped in.
    wedge = O['Chunk trapped against a stationary wing']
    size = .099
    quads = []
    parts = [c for c in wedge.children if c.type == 'MESH']
    bounds = [-9., -.35, 0., .35, 9.]
    for qi in range(4):
        q = v.empty(f'Wedge sector {qi + 1}', (0, 0, 0))
        q.parent = wedge
        for c in parts:
            if c.name.startswith('Embedded seed'):
                lc = c.location
                ang = math.atan2(lc.x, -lc.z)
                if not bounds[qi] <= ang < bounds[qi + 1]:
                    continue
                d = c.copy(); scene.collection.objects.link(d); d.parent = q
                continue
            d = c.copy(); d.data = c.data.copy(); scene.collection.objects.link(d); d.parent = q
            d.name = f'{c.name} · sector {qi + 1}'
            bmq = bmesh.new(); bmq.from_mesh(d.data)
            for tc, keep_pos in ((bounds[qi], True), (bounds[qi + 1], False)):
                if abs(tc) > 5:
                    continue
                no = (math.cos(tc), 0, math.sin(tc))          # dot(p, no) = r sin(t - tc)
                geom = bmq.verts[:] + bmq.edges[:] + bmq.faces[:]
                res = bmesh.ops.bisect_plane(bmq, geom=geom, plane_co=(0, 0, 0), plane_no=no,
                                             clear_inner=keep_pos, clear_outer=not keep_pos)
                cut_edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
                if cut_edges:
                    bmesh.ops.holes_fill(bmq, edges=cut_edges, sides=0)
            bmq.to_mesh(d.data); bmq.free()
            d.data.update()
        quads.append(q)
    for c in parts:
        c.hide_render = True
        c['q_probe_ignore'] = True

    # ================================================================ motion: one source of truth
    intervals = [(0, 2.8), (7.2, 13.72), (14.02, 17.10), (19.28, 22.53), (26.75, 32.1), (37.03, 42.54),
                 (48.32, 53.55), (56.94, 63.34), (64.9, 66.00), (68.65, 70.88)]

    def gain(t):  # the polished roller slips on the tyre until the rubber sleeve goes on
        return (.045 + .15 * (.5 + .5 * sin(t * 7)) ** 6) if 13.4 < t < 26.7 or t < 3 else 1.
    drive = drive_state(v, intervals, gain)
    b0 = drive(48.35)['blade']
    need = drive(50.35)['blade'] - b0

    def blend_progress(t):
        if t < 48.35:
            return 0.
        u = max(0., min(1., (drive(t)['blade'] - b0) / need))
        return .97 * (3 * u * u - 2 * u * u * u)

    # Fruit load-in at 12.9-13.6 s: the lid lifts aside, pieces drop through the mouth and settle.
    LOAD = v.LOAD
    land = {i: 13.30 + .032 * i for i in range(len(v.CHUNKS))}
    drop_h = 2.4                                    # starts above the top of frame
    fall = math.sqrt(2 * drop_h / 9.81)
    wedge_land = 13.30 + .032 * len(v.CHUNKS)
    # Chunks leave the jug while it is out of frame before the empty-jug line (v4 hid them at 7.27 in view).
    t_empty = None
    jug_objs = [O['Fluted locking blender jug']]
    f_off = first_offscreen(scene, meshes(v.CHUNKS), 7.27, 12.3, margin=.03)
    t_empty = (f_off - 1) / FPS if f_off else 7.27
    print(f'V5 chunks leave off-screen at {t_empty:.2f}s', flush=True)
    for i, (ob, rest) in enumerate(zip(v.CHUNKS, LOAD)):
        ob['q_arrive'] = [frame(land[i] - fall) - 1, frame(land[i]) + 2]
    wedge['q_arrive'] = [frame(wedge_land - fall) - 1, frame(wedge_land) + 2]

    foam = v.FOAM
    keys_every = 3
    limbs = [v.RIG.pose.bones[b + '_' + s] for s in ('l', 'r') for b in ('thigh', 'calf', 'foot')]
    prev = {}
    tableparts = [o for o in scene.objects if o.name.startswith(('Folding table plank', 'Table trestle'))]
    table_rest = {o.name: o.location.copy() for o in tableparts}
    for o in tableparts:
        _clear(o, 'location')
        DEFER.pop((o.name, 'location'), None)
    pieces_rest = [q.location.copy() for q in quads]
    for f in range(1, SECONDS * FPS + 3, keys_every):
        t = (f - 1) / FPS
        st = drive(t)
        angle = v.drive_pose(st['turns'])
        v.REAR.rotation_euler.y = -tau * st['wheel']
        v.ROLLER.rotation_euler.y = tau * st['roller']
        v.PULLEY.rotation_euler.y = tau * st['pulley']
        v.SHAFT.rotation_euler.z = -tau * st['shaft']
        v.lap_pose(angle, f)
        v.gaze(t, st['turns'])
        head = v.RIG.pose.bones['Head']
        basket_look = v.ease(73.70, 74.45, t) * (1 - v.ease(75.12, 75.73, t))
        calf_look = v.ease(74.94, 75.51, t) * (1 - v.ease(76.0, 76.76, t))
        head.rotation_quaternion = head.rotation_quaternion @ Quaternion((0, 0, 1), -.34 * basket_look) @ Quaternion((1, 0, 0), .24 * calf_look)
        prog = blend_progress(t)
        v.contents(prog, t)
        foam.rotation_euler.z = .18 * tau * st['blade'] / 9.  # the vortex lags the blade
        collapse = 1 - v.ease(70.95, 71.50, t)                 # foam settles when the blade stops
        foam.scale = tuple(max(.002, s * collapse) for s in foam.scale)
        # chunk load-in: free fall through the jug mouth, then rest at the settled pose
        for i, (ob, rest) in enumerate(zip(v.CHUNKS, LOAD)):
            if t_empty + .05 < t < land[i]:
                dt_ = land[i] - t
                h = min(drop_h + .2, 4.905 * dt_ * dt_)
                ob.location = (rest.x, rest.y, rest.z + h)
                ob.rotation_euler = (1.7 * dt_, -1.1 * dt_, .9 * dt_)
                ob.scale = (1, 1, 1)
        # the vortex shakes the table only while Bar pedals beside it (60-66 s)
        amp = st['rate'] / .65 * v.ease(59.9, 60.3, t) * (1 - v.ease(66.0, 66.3, t))
        ph = 2 * tau * st['turns']
        for o in tableparts:
            o.location = table_rest[o.name] + V((.0045 * amp * sin(ph), 0, .0022 * amp * sin(ph + 1.1)))
            o.keyframe_insert('location', frame=f)
        # wedge pieces blend with the chunks once dropped in
        for qi, q in enumerate(quads):
            into = v.ease(.10 * qi, .75 + .06 * qi, prog / .97) if t > 48.0 else 0.
            q.scale = (max(.002, 1 - into),) * 3
            q.keyframe_insert('scale', frame=f)
        for ob in (v.REAR, v.CRANK, *v.PEDALS, v.ROLLER, v.PULLEY, v.SHAFT):
            ob.keyframe_insert(data_path='rotation_euler', frame=f)
        v.CHAIN[0].keyframe_insert(data_path='default_value', frame=f)
        for b in [*limbs, v.RIG.pose.bones['Head']]:
            q = b.rotation_quaternion.copy()
            if b.name in prev and q.dot(prev[b.name]) < 0:
                q.negate(); b.rotation_quaternion = q
            prev[b.name] = q
            b.keyframe_insert(data_path='rotation_quaternion', frame=f)
            if b in limbs:
                b.keyframe_insert(data_path='location', frame=f)
        for ob in [foam, *v.CHUNKS]:
            for prop in ('location', 'rotation_euler', 'scale'):
                ob.keyframe_insert(data_path=prop, frame=f)
    for f in range(frame(t_empty), frame(14.2)):
        t = (f - 1) / FPS
        for i, (ob, rest) in enumerate(zip(v.CHUNKS, LOAD)):
            if t_empty + .05 < t < land[i]:
                dt_ = land[i] - t
                ob.location = (rest.x, rest.y, rest.z + min(drop_h + .2, 4.905 * dt_ * dt_))
                ob.rotation_euler = (1.7 * dt_, -1.1 * dt_, .9 * dt_)
            else:
                ob.location, ob.rotation_euler = rest, (0, 0, 0)
            ob.scale = (1, 1, 1)
            ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)
    v.FILL.value = 1.
    _clear(v.FILL.id_data, 'key_blocks["%s"].value' % v.FILL.name)
    v.FILL.keyframe_insert('value', frame=1)
    # trapped wedge drops in with the load
    _clear(wedge, 'location')
    wrest = V(wedge.location)
    for fr in range(frame(wedge_land - fall) - 1, frame(wedge_land) + 1):
        t = (fr - 1) / FPS
        dt_ = max(0., wedge_land - t)
        wedge.location = wrest + V((0, 0, min(drop_h + .2, 4.905 * dt_ * dt_)))
        wedge.keyframe_insert('location', frame=fr)
    print(f'V5 drive: blade turns over the blend {need:.1f}; crank turns total {drive(SECONDS)["turns"]:.1f}', flush=True)


    # ================================================================ pour model (angle -> flow -> levels)
    jug = O['Service jug pivot']
    liquid = O['Pulp and juice inside the glass']
    cup = O['First serving']
    drink = O['Melon juice and meniscus']
    DEFER.pop(('Melon juice and meniscus', 'scale'), None)
    drink.scale = (1, 1, 1)
    (_o, jloc), (_o2, jrot) = DEFER.pop(('Service jug pivot', 'location')), DEFER.pop(('Service jug pivot', 'rotation_euler'))
    samples = jug_samples(v)
    glass_full = glass_volume_z(.1545)
    v_jug0 = None
    hold_loc = V(jloc[3][1])                       # v4's pivot during the pour (Dell: x .665-.111)

    def jug_matrix(loc, theta):
        return Matrix.Translation(V(loc)) @ Matrix.Rotation(theta, 4, 'Y')

    h_full = v.FULL_HEIGHT
    v_jug0 = vol_below(samples, Matrix.Identity(4), h_full)

    def retained(theta):
        mw = jug_matrix(hold_loc, theta)
        return vol_below(samples, mw, rim_low(mw))
    lo_t, hi_t = .3, 1.4
    for _ in range(24):                             # tilt that leaves exactly one glass less in the jug
        mid = (lo_t + hi_t) / 2
        if retained(mid) > v_jug0 - glass_full:
            lo_t = mid
        else:
            hi_t = mid
    theta = (lo_t + hi_t) / 2
    # ballistic arc from the lowest rim point into the glass centre: place the jug so it lands there
    g_xy = V((.888, -.106))
    surface = 1.0405 + .79 * .06       # land the arc in the glass at mid-height
    v0, w0 = .08, .15                                # Dell arc: 0.08 m/s sideways, 0.15 m/s down at the lip
    bottom = 1.0405 + .79 * .017

    def fall_time(z0, z1):
        return (-w0 + math.sqrt(w0 * w0 + 4 * 4.905 * max(0., z0 - z1))) / (2 * 4.905)
    mw = jug_matrix(hold_loc, theta)
    lip = min((mw @ V((.103 * cos(tau * k / 72), .103 * sin(tau * k / 72), .287)) for k in range(72)), key=lambda p: p.z)
    shift = V((g_xy.x - .011 - (lip.x + v0 * fall_time(lip.z, bottom)), g_xy.y - lip.y, 0))
    pour_loc = hold_loc + shift
    jloc = [(t, tuple(V(p) + shift) if 71.6 < t < 73.6 else p) for t, p in jloc]
    lo_t, hi_t = .05, theta                          # onset: the full jug's level reaches the rim
    for _ in range(24):
        mid = (lo_t + hi_t) / 2
        if retained(mid) >= v_jug0 - 1e-7:
            lo_t = mid
        else:
            hi_t = mid
    theta0 = lo_t
    # the pour rate is set by the tilt rate: tip to the onset, then roll slowly to the final angle
    jrot = [(0, (0, 0, 0)), (71.55, (0, 0, 0)), (71.95, (0, theta0, 0)), (73.20, (0, theta, 0)),
            (73.44, (0, theta, 0)), (74.02, (0, 0, 0))]
    R.keys(jug, 'location', jloc)
    R.keys(jug, 'rotation_euler', jrot)
    print(f'V5 pour: tilt {math.degrees(theta):.1f} deg, jug shift {tuple(round(x, 3) for x in shift)}, '
          f'glass {glass_full * 1e6:.0f} ml of {v_jug0 * 1e6:.0f} ml', flush=True)
    # integrate the weir flow through the hold window
    def jug_world(t):
        scene.frame_set(frame(t))
        return jug.matrix_world.copy()
    cq = 1.
    sub = 1 / (FPS * 2)

    def simulate(cq, record=False):
        vol, vg, t = v_jug0, 0., 71.3
        rows = []
        while t <= 74.3:
            idx = min(len(mats) - 1, round((t - 71.3) / sub))
            mwj = mats[idx]
            H = level_for(samples, mwj, vol, pres[idx])
            head = max(0., H - rims[idx])
            q = cq * head ** 1.5
            q = min(q, max(0., vol - 1e-6) / sub)
            vol -= q * sub
            vg += q * sub
            if record:
                rows.append((t, vol, vg, q, H, mwj))
            t += sub
        return (vg, rows) if record else vg
    mats = []
    tt = 71.3
    while tt <= 74.3 + sub:
        # interpolate the evaluated pivot (keys) at sub-frame times
        scene.frame_set(int(1 + tt * FPS), subframe=(1 + tt * FPS) % 1)
        mats.append(jug.matrix_world.copy())
        tt += sub
    pres = [_zsorted(samples, m) for m in mats]
    rims = [rim_low(m) for m in mats]
    cq = 60.                                         # fast weir: the level tracks the rim
    vg, rows = simulate(cq, True)
    qmax = max(r[3] for r in rows) or 1.
    t_on = next((r[0] for r in rows if r[3] > .03 * qmax), 72.0)
    t_off = next((r[0] for r in rows if r[0] > t_on + .3 and r[3] < .012 * qmax), 73.5)
    scene['q_pour'] = dict(theta_deg=round(math.degrees(theta), 2), cq=round(cq, 3), glass_ml=round(vg * 1e6, 1),
                           jug_ml_start=round(v_jug0 * 1e6, 1), jug_ml_end=round(rows[-1][1] * 1e6, 1),
                           t_on=round(t_on, 2), t_off=round(t_off, 2))
    print('V5 pour model', dict(scene['q_pour']), flush=True)

    # jug liquid: one clip plane = the liquid level (pool, blend rise, pour drain), level in world
    liquid.modifiers.new('v5 order', 'NODES') if False else None
    lmod, lcut, laxis = clip_mod(liquid, V((0, 0, 1)), start=-10.)
    lsamp = {}
    for f in range(1, SECONDS * FPS + 1):
        t = (f - 1) / FPS
        if t < 71.3:
            if f % 3 != 1 and not (47 < t < 51):
                continue
            prog = blend_progress(t)
            fill = 0.
            if prog > 0:
                progress = [v.ease(.33 * i / (len(v.CHUNKS) - 1), .64 + .36 * i / (len(v.CHUNKS) - 1), prog)
                            for i in range(len(v.CHUNKS))]
                fill = sum(vol * (1 - (1 - u) ** 3) for vol, u in zip(v.VOLUMES, progress)) / sum(v.VOLUMES)
            # no standing pool before the blend (it read as a neon ring in the hook): juice rises from the bore floor
            h = .0202 + (h_full - .0202) * fill
            lsamp[f] = ((0, 0, 1), h + .0002 if fill > 0 else .0100)
        else:
            idx = min(len(rows) - 1, int(round((t - 71.3) / sub)))
            _t, vol, _vg, _q, H, mwj = rows[idx]
            inv = mwj.inverted()
            ax = (inv.to_3x3() @ V((0, 0, 1))).normalized()
            lsamp[f] = (tuple(ax), (inv @ V((0, 0, H))).dot(ax))
    sid_start = arrive._socket_id(lmod.node_group, 'Start')
    sp = arrive._mod_set(lmod, sid_start, .0202)               # deleted (empty jug) while cut < bore floor
    liquid.keyframe_insert(sp, frame=1)
    arrive._mod_set(lmod, sid_start, -10.)
    liquid.keyframe_insert(sp, frame=frame(60.0))              # never delete once the jug has juice (tilted pour)
    arrive._set_interp(liquid, sp, [1, frame(60.0)], 'CONSTANT')
    for f, (ax, c) in sorted(lsamp.items()):
        arrive._mod_set(lmod, arrive._socket_id(lmod.node_group, 'Axis'), ax)
        liquid.keyframe_insert(laxis, frame=f)
        arrive._mod_set(lmod, arrive._socket_id(lmod.node_group, 'Cut'), c)
        liquid.keyframe_insert(lcut, frame=f)
    # glass: fill_from_lowest, its level baked from the same conserved volume
    gmod = arrive.fill_from_lowest(drink, frame(t_on), max(8, frame(t_off) - frame(t_on)))
    gcut = arrive._mod_set(gmod, arrive._socket_id(gmod.node_group, 'Cut'), 0.)
    _clear(drink, gcut)
    g0 = None
    for r in rows[::1]:
        t, _vol, vg_, *_ = r
        fr = frame(t)
        lvl = glass_level_for(max(0., vg_ - .5 * 1e-6))
        arrive._mod_set(gmod, arrive._socket_id(gmod.node_group, 'Cut'), lvl if vg_ > 1e-6 else .015)
        drink.keyframe_insert(gcut, frame=fr)
    arrive._mod_set(gmod, arrive._socket_id(gmod.node_group, 'Cut'), .015)
    drink.keyframe_insert(gcut, frame=1)
    # foam collar rises as the glass reaches the brim
    t_brim = next((r[0] for r in rows if r[2] >= .93 * glass_full), t_off)
    for n in ('Broken foam collar', 'Soft foam at the rim'):
        ob = next(o for o in cup.children if o.name.startswith(n))
        arrive.grow_along(ob, frame(t_brim), 10, axis='Z')
    # stream: a ballistic arc from the lip; thickness from the flow rate; front falls in, tail falls out
    mw = jug_matrix(pour_loc, theta)
    lip = min((mw @ V((.103 * cos(tau * k / 72), .103 * sin(tau * k / 72), .287)) for k in range(72)), key=lambda p: p.z)
    pts = []
    n = 26
    T = fall_time(lip.z, bottom)
    for i in range(n + 1):
        s_ = T * (i / n) ** 1.35
        pts.append(V((lip.x + v0 * s_, lip.y, lip.z - w0 * s_ - 4.905 * s_ * s_)))
    bpy.data.objects.remove(O['Continuous red pour'], do_unlink=True)
    verts, faces = [], []
    ring = 12
    for i, p in enumerate(pts):
        r = .0085 * (1 - .42 * i / n)                 # Dell: the stream necks down as it speeds up
        tang = (pts[min(n, i + 1)] - pts[max(0, i - 1)]).normalized()
        side = tang.cross(V((0, 1, 0))).normalized()
        up = side.cross(tang).normalized()
        for k in range(ring):
            a = tau * k / ring
            verts.append(p + (side * cos(a) + up * sin(a)) * r)
    for i in range(n):
        for k in range(ring):
            a, b = i * ring + k, i * ring + (k + 1) % ring
            faces.append((a, b, b + ring, a + ring))
    stream = v.C.mesh('Pour stream • flow from the weir', verts, faces, P['juice'])
    for poly in stream.data.polygons:
        poly.use_smooth = True
    stream.shape_key_add(name='Basis')
    thin = stream.shape_key_add(name='Low flow', from_mix=False)
    for i in range(n + 1):
        c = pts[i]
        for k in range(ring):
            idx = i * ring + k
            thin.data[idx].co = c + (V(verts[idx]) - c) * .28
    for r in rows[::2]:
        thin.value = 1 - math.sqrt(min(1., r[3] / qmax))
        thin.keyframe_insert('value', frame=frame(r[0]))
    wob = stream.shape_key_add(name='Wobble', from_mix=False)   # Dell: slight wobble growing downstream
    wob.slider_min = -1.
    for i in range(n + 1):
        u = i / n
        for k in range(ring):
            idx = i * ring + k
            wob.data[idx].co = V(verts[idx]) + V((.0022 * u * math.sin(6.5 * u), .0013 * u * math.cos(4 * u), 0))
    for fr in range(frame(71.9), frame(73.6) + 1, 2):
        wob.value = math.sin(23 * fr / FPS)
        wob.keyframe_insert('value', frame=fr)
    # Dell's splash, arriving and leaving by growth: a pulsing ripple ring and a few hopping drops on the
    # rising juice, at the level the volume model gives.
    land_pt = pts[-1]
    glass_z = lambda t: 1.0405 + .79 * glass_level_for(max(0., lerp_events([(r[0], (r[2], 0, 0)) for r in rows], t).x))
    env = lambda t: max(.04, min(1., (t - t_on - .12) / .35, (t_off + .45 - t) / .35))
    ripple = O['Pour ripple']
    DEFER.pop(('Pour ripple', 'location'), None); DEFER.pop(('Pour ripple', 'scale'), None)
    for fr in range(frame(t_on), frame(t_off + .5) + 1, 2):
        t = fr / FPS
        ripple.location = (land_pt.x, land_pt.y, glass_z(t) + .0015)
        ripple.scale = ((1 + .25 * math.sin(31 * t)) * env(t),) * 3
        ripple.keyframe_insert('location', frame=fr); ripple.keyframe_insert('scale', frame=fr)
    for i, dr in enumerate(sorted([o for o in scene.objects if o.name.startswith('Pour splash drop')], key=lambda o: o.name)):
        DEFER.pop((dr.name, 'location'), None)
        a = tau * i / 5 + .4
        kk = []
        for j in range(6):
            t0 = t_on + .15 + i * .05 + j * .24
            if t0 + .18 > t_off + .3:
                break
            base = V((land_pt.x, land_pt.y, glass_z(t0)))
            out_ = V((.016 * cos(a + j), .016 * sin(a + j), 0))
            kk += [(t0, tuple(base)), (t0 + .09, tuple(base + out_ * .6 + V((0, 0, .014)))), (t0 + .18, tuple(base + out_))]
        R.keys(dr, 'location', kk)
        b_ = dr.scale.copy()                      # the drop's size lives in its object scale
        R.keys(dr, 'scale', [(t, tuple(c * k for c in b_)) for t, k in
                             ((t_on + .1, .05), (t_on + .9, 1.), (t_off - .3, 1.), (t_off + .5, .05))])
        dr['q_splash'] = [t_on + .1, t_off + .5]

    a_fall = V((0, 0, -1))
    # front (grow downwards) and tail (second clip, from the lip downwards)
    sa, sb = local_extent(stream, a_fall)
    za, zb = local_extent(stream, V((0, 0, 1)))
    smod, scut, _ = clip_mod(stream, a_fall, start=sa)
    key_cut(stream, scut, [(1, sa - .001), (frame(t_on), sa - .001), (frame(t_on) + 12, sb + .001)], interp='LINEAR')
    tmod, tcut, _ = clip_mod(stream, V((0, 0, 1)), start=za)
    key_cut(stream, tcut, [(1, zb + .001), (frame(t_off), zb + .001), (frame(t_off) + 12, za - .0005)], interp='LINEAR')
    arrive._stamp(stream, frame(t_on), frame(t_off) + 7, 'pour')
    stream['q_contact_ok'] = True
    # lids stay seated on the jug and tip with it (no vanishing lid); open briefly for the 13 s load
    lids = [o for o in scene.objects if o.name.startswith('Bayonet lid')]
    for o in lids:
        _o, ev = DEFER.pop((o.name, 'location'))
        rest = V(ev[0][1]) - V((0, 0, 0))
        base = o.location.copy()
        _clear(o, 'location')
        opening = [(0, 0), (12.70, 0), (12.98, .15), (13.95, .15), (14.12, 0), (43.35, 0), (43.60, 'up'),
                   (43.88, 'park'), (47.50, 'park'), (47.75, 'up'), (48.04, 0), (53.95, 0), (54.45, .042),
                   (55.33, 0), (71.3, 0)]
        lid_rest = V(ev[0][1])
        # Bar lifts the lid and sets it down on the guard's top return behind the jug (z 1.111), clear of
        # the camera arc that rounds the jug's right side; he picks it up again before re-locking.
        PARK = V((0, .213, -.299))
        R.keys(o, 'location', [(t, tuple(lid_rest + (V((0, 0, .08)) if h == 'up' else PARK if h == 'park'
                                                     else V((.20 * h / .15, 0, h))))) for t, h in opening])
        scene.frame_set(frame(71.3))
        m0 = jug.matrix_world.inverted() @ Matrix.Translation(lid_rest)
        for fr in range(frame(71.3) + 1, frame(74.3) + 1):
            scene.frame_set(fr)
            m = jug.matrix_world @ m0
            o.location = m.translation
            o.rotation_euler = m.to_euler()
            o.keyframe_insert('location', frame=fr)
            o.keyframe_insert('rotation_euler', frame=fr)
        o['q_contact_ok'] = ['Fluted locking blender jug']

    # ================================================================ payoff pose: glass held up beside the face
    PAY_GOAL = V((-.74, -.47, 1.58))
    PAY_BEND = V((.95, .45, -.75))
    names = [part + '_l' for part in ('upperarm', 'lowerarm', 'hand')]
    upper, lower, hb = [v.RIG.pose.bones[n] for n in names]
    finger = v.RIG.data.bones['middle_01_l']
    rest_palm = (finger.head_local - hb.bone.head_local) * .85
    grip0 = V((v.GRIP_CENTRE[0], -v.GRIP_CENTRE[1], v.GRIP_CENTRE[2]))
    rot = Matrix.Rotation(.72, 4, 'X') @ Matrix.Rotation(-pi / 2, 4, 'Z')
    old_q = {}
    for t, u in [(76.0, 0), (78.10, 0), (79.5, .80), (81.15, 1), (83, 1)]:
        point = grip0.lerp(PAY_GOAL, u)
        wrist = v.BIKE_TO_RIG @ point - rot.to_3x3() @ rest_palm
        arm = v.limb_matrices(upper.bone, lower.bone, hb.bone, upper.head.copy(), wrist, PAY_BEND)
        end = rot @ hb.bone.matrix_local; end.translation = wrist
        v.set_chain(v.RIG, names, (*arm, end))
        for bone in (upper, lower, hb):
            q = bone.rotation_quaternion.copy()
            if bone.name in old_q and q.dot(old_q[bone.name]) < 0:
                q.negate(); bone.rotation_quaternion = q
            old_q[bone.name] = q
            bone.keyframe_insert(data_path='rotation_quaternion', frame=frame(t))
            bone.keyframe_insert(data_path='location', frame=frame(t))
    _o, cupev = DEFER.pop(('First serving', 'location'))
    cup_off = V((.033, -.02, -.05))                  # v4's glass-to-hand offset
    cupev = [(t, tuple(PAY_GOAL + cup_off) if t >= 81.0 else
              (tuple(grip0.lerp(PAY_GOAL, .80) + cup_off) if 79.4 < t < 80 else p)) for t, p in cupev]
    R.keys(cup, 'location', cupev)

    # ================================================================ hand-carried things, in and out of frame
    _o, hand_ev = DEFER.pop(('Bar · manual handling pose', 'location'))
    parked = V(hand_ev[0][1])
    # roller swap: the old roller leaves frame with the hand, the rubber one arrives with it
    hpos = dict(hand_ev)
    p_out = offscreen_point(scene, [O[n] for n in OLD_GRIP if round(OLD_GRIP[n][0][0], 2) == 23.82],
                            V((v.RX, -.32, v.RZ)), V((-.55, -.65, -.35)), 24.62)
    p_in = offscreen_point(scene, [O[n] for n in OLD_GRIP if round(OLD_GRIP[n][0][0], 2) == 24.94],
                           V((v.RX, -.32, v.RZ)), V((-.55, -.65, -.35)), 24.80)
    new_hand = []
    for t, p in hand_ev:
        if round(t, 2) in (24.75, 24.94):
            continue
        new_hand.append((t, p))
    new_hand += [(24.62, tuple(p_out)), (24.80, tuple(p_in))]
    # lid hand-off: lift, set down behind the jug, fetch it back after the pieces go in
    lid_grip = V((.58, -.19, top))
    new_hand = [(t, p) for t, p in new_hand if not (43.7 < t < 43.8 or 47.7 < t < 47.8)]
    new_hand += [(43.60, tuple(lid_grip + V((0, 0, .08)))), (43.88, tuple(lid_grip + V((0, .213, -.299)))),
                 (47.50, tuple(lid_grip + V((0, .213, -.299)))), (47.75, tuple(lid_grip + V((0, 0, .08))))]
    # The Dell's cleaver (DELL-LOCAL round 2) rests on the table plank, is lifted by its handle, makes the
    # three fan cuts that give the Dell's four sectors, and is set back down; the hand then scoops the
    # sectors and carries them to the open jar.
    _o, wloc_ev = DEFER.pop(('Chunk trapped against a stationary wing', 'location'))
    _o, wrot_ev = DEFER.pop(('Chunk trapped against a stationary wing', 'rotation_euler'))
    DEFER.pop(('Cleaver', 'location'), None)
    tip = V(wloc_ev[-1][1])
    Rw = Euler(wrot_ev[-1][1]).to_matrix()
    BOARD_TOP = .935
    GRIP = V((-.152, .006, .046))                    # handle centre in the cleaver's frame (Dell hand path)

    def cleaver_pose(centre, normal, lift):
        yaw = math.atan2(normal.y, normal.x) - pi / 2
        rot = Euler((0, 0, yaw))
        loc = V((centre.x, centre.y, BOARD_TOP + .0215 + .002 + lift))
        return loc, rot, loc + rot.to_matrix() @ GRIP
    c_rest_rot = Euler((pi / 2 + .13, 0, .10))
    Rr = c_rest_rot.to_matrix()
    corners = [V((x, y, z)) for x in (-.085, .085) for y in (-.002, .002) for z in (-.0215, .046)] + \
              [V((x, y, z)) for x in (-.207, -.097) for y in (-.010, .010) for z in (.015, .041)]
    c_rest = V((.62, 1.18, .915 - min((Rr @ c).z for c in corners)))   # table plank, clear of board and basket
    grip_rest = c_rest + Rr @ GRIP
    cuts = []
    for tc in (-.35, 0., .35):
        n = Rw @ V((math.cos(tc), 0, math.sin(tc)))
        centre = tip + Rw @ V((size * .55 * math.sin(tc), 0, -size * .55 * math.cos(tc)))
        cuts.append((centre, n))
    plan = [(45.05, 'rest', 0), (45.30, cuts[0], .10), (45.52, cuts[0], 0.), (45.68, cuts[1], .08),
            (45.88, cuts[1], 0.), (46.05, cuts[2], .08), (46.28, cuts[2], 0.), (46.45, cuts[2], .06),
            (46.65, 'rest', 0)]
    cl_keys, hand_chop = [], []
    for t, where, lift in plan:
        if where == 'rest':
            cl_keys.append((t, c_rest, c_rest_rot)); hand_chop.append((t, tuple(grip_rest + V((0, 0, .012)))))
        else:
            loc, rot, gp = cleaver_pose(where[0], where[1], lift)
            cl_keys.append((t, loc, rot)); hand_chop.append((t, tuple(gp)))
    new_hand = [(t, p) for t, p in new_hand if not 44.95 < t < 46.8] + hand_chop + \
               [(46.88, tuple(tip + V((0, 0, .045))))]
    yaw1 = cl_keys[1][2].z
    # pour: the hand stays on the jug handle as the pivot moves and tips
    out = []
    for t, p in new_hand:
        if 71.9 < t < 73.6:
            hp = V(p) - hold_loc
            local = Matrix.Rotation(-.95, 3, 'Y') @ hp
            ang = lerp_events([(tt, (r[1], 0, 0)) for tt, r in jrot], t).x
            p = tuple(pour_loc + Matrix.Rotation(ang, 3, 'Y') @ local)
        out.append((t, p))
    new_hand = sorted(out)
    R.keys(hand, 'location', new_hand)
    hand_events = new_hand
    # grip closure: one closure through the off-screen swap
    _o_grip, gev = DEFER.pop(('grip', 'value'))
    spans = [(17.35, 18.6), (23.79, 25.96), (32.95, 36.1), (43.32, 47.74), (53.99, 56.47), (66.4, 68.45), (71.32, 74.13)]
    gr = [(0, 0)]
    for a, b in spans:
        gr += [(a - .10, 0), (a, 1), (b, 1), (b + .11, 0)]
    R.keys(_o_grip, 'value', gr)
    # rollers ride the hand. Parts may hang off the (stopped) roller; offsets are solved in world space and
    # converted to the parent's frame at that moment, so the drive's stop angle cannot rotate the path.
    hand_at_rest = V((v.RX, -.32, v.RZ))           # hand = roller centre when pulled out
    for name, ev in OLD_GRIP.items():
        ob = O[name]
        DEFER.pop((name, 'location'), None)
        old = round(ev[0][0], 2) == 23.82
        scene.frame_set(frame(23.9 if old else 25.95))
        pinv = (ob.parent.matrix_world.inverted() if ob.parent else Matrix.Identity(4)) @ \
               (ob.parent.matrix_world if ob.parent else Matrix.Identity(4))
        pm = ob.parent.matrix_world.copy() if ob.parent else Matrix.Identity(4)
        base = pm @ (ob.matrix_parent_inverse @ ob.location) if ob.parent else ob.location.copy()
        to_local = lambda w: ob.matrix_parent_inverse.inverted() @ (pm.inverted() @ w) if ob.parent else w
        pull = V((0, -.201, 0))
        if old:
            R.keys(ob, 'location', [(23.82, tuple(to_local(base))), (24.36, tuple(to_local(base + pull))),
                                    (24.62, tuple(to_local(base + pull + (p_out - hand_at_rest))))])
        else:
            R.keys(ob, 'location', [(24.80, tuple(to_local(base + pull + (p_in - hand_at_rest)))),
                                    (25.4, tuple(to_local(base + pull))), (25.9, tuple(to_local(base)))])
    # cleaver keys mirror the hand's grip; the hand turns with the cleaver for each cut
    cleaver.location, cleaver.rotation_euler = c_rest, c_rest_rot
    cleaver.keyframe_insert('location', frame=1); cleaver.keyframe_insert('rotation_euler', frame=1)
    base_rot = hand.rotation_euler.copy()
    hrot = [(44.95, tuple(base_rot))]
    for t, loc, rot in cl_keys:
        cleaver.location, cleaver.rotation_euler = loc, rot
        cleaver.keyframe_insert('location', frame=frame(t)); cleaver.keyframe_insert('rotation_euler', frame=frame(t))
        turn = 0. if rot.x else rot.z - yaw1
        hrot.append((t, (base_rot.x, base_rot.y, base_rot.z + turn)))
    R.keys(hand, 'rotation_euler', hrot)
    for ob in meshes([cleaver]):
        ob['q_contact_ok'] = True
    # the wedge: the Dell's landing pose (flat, seeded face up, tip to camera), after its drop into the load
    R.keys(wedge, 'location', wloc_ev)
    R.keys(wedge, 'rotation_euler', [(13.0, wrot_ev[0][1])] + wrot_ev)
    scene.frame_set(frame(46.7))
    root_inv = wedge.matrix_world.inverted()
    for qi, q in enumerate(quads):
        # each cut opens a hair-line kerf; after the last cut the sectors fan apart into a row
        fan = (qi - 1.5) * .12
        R.keys(q, 'rotation_euler', [(46.30, (0, 0, 0)), (46.58, (0, fan, 0)), (46.88, (0, fan, 0))])
        carry = []
        for t in (47.0, 47.3):
            hp = lerp_events(hand_events, t)
            world = hp + V(((qi - 1.5) * .018, .0, -.035))
            carry.append((t, tuple(root_inv @ world)))
        target = jar + V(((qi - 1.5) * .022, .01 * (qi % 2), .07 + .01 * qi))
        carry.append((47.62, tuple(root_inv @ target)))
        R.keys(q, 'location', [(46.88, (0, 0, 0))] + carry)
        arrive._stamp(q, frame(45.4), frame(47.7), 'carried')
    # cloth rides the hand in and out of frame
    cl = O['Wiping cloth at the contact patch']
    _o, cev = DEFER.pop(('Wiping cloth at the contact patch', 'location'))
    off = V((0, .062, -.019))
    ride = [(t, tuple(lerp_events(hand_events, t) + off)) for t in (17.1, 17.3)]
    ride += [(t, p) for t, p in cev if 17.4 < t < 18.6]
    ride += [(18.85, tuple(lerp_events(hand_events, 18.85) + off))]
    ride += [(t, tuple(lerp_events(hand_events, t) + off)) for t in (53.65, 54.0, 54.6, 55.2, 55.72)]
    ride += [(t, p) for t, p in cev if 55.8 < t < 56.5]
    ride += [(56.75, tuple(lerp_events(hand_events, 56.75) + off))]
    R.keys(cl, 'location', sorted(ride))

    # rain on the zinc: drops fall in from above the frame, splash and spread thin
    for o in [o for o in scene.objects if o.name.startswith('Rain tapping zinc')]:
        _o, ev = DEFER.pop((o.name, 'location'))
        land_p = V(ev[1][1])
        first = [ev[0][0], ev[3][0]] if len(ev) > 3 else [ev[0][0]]
        kk = []
        for t in first:
            kk += [(t - .42, tuple(land_p + V((0, 0, 3.4)))), (t + .23, tuple(land_p)), (t + .80, tuple(land_p))]
        R.keys(o, 'location', kk)
        sc = []
        for t in first:
            sc += [(t - .42, (1, 1, 1.6)), (t + .22, (1, 1, 1.6)), (t + .30, (1.6, 1.6, .62)), (t + .78, (2.9, 2.9, .02))]
        b_ = o.scale.copy()                       # the bead's size lives in its object scale
        R.keys(o, 'scale', [(t, (b_.x * f[0], b_.y * f[1], b_.z * f[2])) for t, f in sc])
        o['q_rain'] = first

    # escaped juice beads grow out of the lid gap (10 frames) as they leave it
    for o in [o for o in scene.objects if o.name.startswith('Escaped melon drop')]:
        fc = [fc for fc in arrive._fcurves(o) if fc.data_path == 'location']
        t0 = (min(k.co.x for k in fc[0].keyframe_points) - 1) / FPS
        b_ = o.scale.copy()
        R.keys(o, 'scale', [(t, tuple(c * k for c in b_)) for t, k in ((t0, .03), (t0 + .42, 1.), (53.05, 1.), (53.60, .03))])

    # folding rules: carried in with the hand; the tap rule slides up from below frame
    rule = O['Straight yellow folding rule']
    for m in [o for o in scene.objects if o.name.startswith('Rule graduation')]:
        mwm = m.matrix_world.copy(); m.parent = rule; m.matrix_world = mwm
    h33 = lerp_events(hand_events, 33.0)
    R.keys(rule, 'location', [(32.45, tuple(rule.location + (parked - h33))), (33.05, tuple(rule.location)),
                              (35.56, tuple(rule.location)), (36.0, tuple(rule.location)),
                              (36.65, tuple(rule.location + (parked - lerp_events(hand_events, 36.0))))])
    tap = O['Yellow folding rule • double tap']
    below = offscreen_point(scene, [tap], tap.location, V((0, -.3, -1)), 22.4)
    below2 = offscreen_point(scene, [tap], tap.location, V((0, -.3, -1)), 23.72)
    R.keys(tap, 'location', [(22.20, tuple(below)), (22.60, tuple(tap.location)), (23.38, tuple(tap.location)),
                             (23.72, tuple(below2))])

    # ================================================================ visibility -> arrivals
    removed = {'Diced melon', 'Continuous red pour'}
    for (n, p) in list(DEFER):
        if n.startswith('Diced melon'):
            DEFER.pop((n, p))
    doomed = set()
    for o in [o for o in scene.objects if o.name.startswith('Diced melon')]:
        doomed |= {o.name, *[c.name for c in o.children_recursive]}
    for n in doomed:
        if n in O:
            bpy.data.objects.remove(O[n], do_unlink=True)
    guard_axis = V((0, -1, 0))
    jug_axis = V((-.35, -.94, 0)).normalized()
    applied = []
    for objs, iv in VIS:
        alive = []
        for o in objs:
            try:
                if o.name in O:
                    alive.append(o)
            except ReferenceError:
                pass
        objs = alive
        if not objs:
            continue
        head = objs[0]
        nm = head.name
        if nm.startswith(('Power at the crank', 'Section key')):
            wipe(head, V((1, 0, 0)), iv, dur=12, kind='trace')
            applied.append('trace wipe')
        elif nm == 'Bar · manual handling pose':
            # visible exactly while away from the parked pose (parked is out of frame)
            wins, start = [], None
            for (t0, p0), (t1, p1) in zip(hand_events, hand_events[1:]):
                if (V(p0) - parked).length < 1e-6 and (V(p1) - parked).length > 1e-6:
                    start = t0 + .02
                if (V(p1) - parked).length < 1e-6 and start is not None:
                    wins.append((start, t1 - .02)); start = None
            R.visible(objs, wins)
            scene['q_hand_windows'] = [list(w) for w in wins]
            applied.append('hand (enters off-screen)')
        elif nm.startswith('Wiping cloth'):
            R.visible(objs, [(17.12, 18.83), (53.67, 56.73)])
        elif any(o.name.startswith('Clear formed safety cover') for o in objs) or nm.startswith(('Guard', 'Formed cover', 'Bright sawn', 'Bolted gearbox', 'Cradle bolt')):
            scene.frame_set(frame(29.0))
            pts = [arrive.world_bbox(o, scene) for o in meshes(objs)]
            xmin = min(lo.x for lo, hi in pts)
            # the cover is sectioned away by a plane sweeping across it, restored by the mirror sweep
            section(objs, V((1, 0, 0)), V((xmin - .01, 0, 0)), [(29.95, 41.54)], dur=14)
            for o in meshes(objs):
                o.hide_render = False
            applied.append('guard section wipe')
        elif nm in OLD_GRIP:
            if round(OLD_GRIP[nm][0][0], 2) == 23.82:
                R.visible(objs, [(0, 24.61)])
            else:
                R.visible(objs, [(24.81, SECONDS + 1)])
        elif nm.startswith('Rule graduation') or nm.startswith('Straight yellow folding rule'):
            R.visible(objs, [(32.47, 36.63)])
        elif nm.startswith('Yellow folding rule'):
            R.visible(objs, [(22.22, 23.70)])
        elif nm.startswith('Chunk trapped'):
            # the sectors end as specks in the vortex (scale .002 by 50.35 s) and are then dropped
            R.visible([wedge, *quads, *[c for q in quads for c in q.children]], [(wedge_land - fall - .05, 50.6)])
        elif nm.startswith('Bayonet lid') or nm.startswith('Pulp and juice inside'):
            for o in objs:
                o.hide_render = False
            if nm.startswith('Pulp and juice inside'):
                section(objs, jug_axis, jar, [(40.95, 43.76)], dur=8)
        elif nm.startswith('Pinched loop in seal'):
            R.visible(objs, iv)
        elif nm.startswith('Escaped melon drop'):
            R.visible(objs, iv)
        elif any(o.name.startswith('Notched watermelon garnish') for o in objs) or nm.startswith(('Notched watermelon garnish', 'Broken foam collar', 'Soft foam at the rim')):
            for o in objs:
                if o.name.startswith(('Broken foam collar', 'Soft foam at the rim')):
                    o.hide_render = False
            gar = [o for o in objs if o.name.startswith('Notched watermelon garnish') or (o.parent and o.parent.name.startswith('Notched watermelon garnish'))]
            if gar:
                f_g = first_offscreen(scene, [cup] + gar, 74.3, 79.4)
                t_g = (f_g - 1) / FPS if f_g else 73.4
                R.visible(gar, [(t_g, SECONDS + 1)])
                scene['q_garnish_t'] = round(t_g, 2)
            applied.append('glass dressing')
        elif nm.startswith('Rain tapping zinc'):
            o = head
            ts = list(o.get('q_rain', []))
            R.visible(objs, [(t - .42, t + .80) for t in ts])
        elif head in v.CHUNKS:
            R.visible(objs, [(0, t_empty), (land[v.CHUNKS.index(head)] - fall - .05, 50.45)])
            section(objs, jug_axis, jar, [(40.95, 43.76)], dur=8)
        elif head == foam:
            R.visible(objs, [(48.45, 71.55)])
        elif nm.startswith(tuple(removed)):
            pass
        elif nm.startswith(('Cleaver', 'Market sample')) or (head.parent and head.parent.name.startswith(('Cleaver', 'Market sample'))):
            for o in objs:
                o.hide_render = False                 # resting in the stall from frame 1
        elif nm == 'Pour ripple':
            R.visible(objs, [(t_on, t_off + .5)])
        elif nm.startswith('Pour splash drop'):
            R.visible(objs, [tuple(head['q_splash'])])
        else:
            print('V5 WARNING unmapped visibility group', nm, iv, flush=True)
            R.visible(objs, iv)
    for (n, p), (obj, ev) in list(DEFER.items()):
        print('V5 WARNING deferred keys applied unchanged', n, p, flush=True)
        R.keys(obj, p, ev)
    DEFER.clear()
    # probe tags for designed contacts and things that are meant to be in the air
    for o in scene.objects:
        if o.name.startswith(('Rain tapping zinc', 'Escaped melon drop', 'Pour splash drop', 'Pour ripple')):
            o['q_airborne'] = True; o['q_contact_ok'] = True
        if o.parent is not None and o.parent.name == 'Cleaver' and not o.name.startswith('Cleaver blade'):
            o['q_airborne'] = True               # bolster, rivets, edge and handle hang off the blade
    for q in quads:
        arrive._stamp(q, frame(47.6), frame(50.6), 'blended')
        arrive._stamp(q, frame(wedge_land - fall), frame(45.4), 'trapped')   # wedged against blade and wall   # tumbling in the vortex until blended
    arrive._stamp(cup, frame(66.4), frame(68.45), 'carried'); arrive._stamp(cup, frame(78.1), frame(83), 'carried')
    O['Bar · articulated left hand and forearm']['q_contact_ok'] = True
    for o in meshes([O['Bar · manual handling pose']]):
        o['q_airborne'] = True                      # the forearm belongs to Bar's body just out of frame
    for o in [*v.CHUNKS, wedge, *quads]:
        o['q_contact_ok'] = True
    bake_drivers(scene)                         # launcher runs with --disable-autoexec: no live Python drivers
    scene['q_v5'] = True
    scene.frame_set(1)
    print('V5 build complete', flush=True)
    return scene


if __name__ == '__main__':
    if 'bpy' not in sys.modules:
        _deps_guard('--preview' in sys.argv)
    R.launch(Path(__file__).resolve(), build, SECONDS)
