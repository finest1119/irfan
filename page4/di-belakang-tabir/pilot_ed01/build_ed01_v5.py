"""ED-01 v5 (Quality v5) master builder for the DBT pond pilot. Same story, timing, audio cues, captions and
frame count (84 s, 2,016 frames at 24 fps) as build_ed01_v4.py, and the same CLI:

    python3 -B page4/di-belakang-tabir/pilot_ed01/build_ed01_v5.py [--preview] [--cpu] [--head-check] [--until N]

Frames land in out_v5/{preview,full}/frames/f_NNNN.png. Assemble with
    .venv/bin/python -B page4/assemble_v4.py DBT --v5

What v5 adds on top of v4 (see REPORT.md "Quality v5"):
  * one source of truth for the water: hydro() integrates ONE inflow curve through the pond's storage
    equation (orifice outlet, raised-intake hypothesis, blocked outlet, overflow weir). Rain intensity, roof/
    downpipe runoff, inlet flow, pond level, wet witness, damp wall, outlet jet, catchlights, tailwater and the
    overflow sheet are all drivers on that controller ('Hydro • single source'); nothing is keyed separately.
  * Poly Haven scans (pipeline/quality/assetlib), overcast HDRI light, AgX High Contrast grade, 5 props.
  * Nothing pops in: visibility changes only on hard cuts; other appearances arrive (Q_Clip grow, flow scale).
  * Cameras: baked per-frame eased arcs/pushes (never static), lens/pitch matched to Mildly Elsewhere frames.
  * Hybrid engine: wides EEVEE, close-ups Cycles (OptiX > CUDA > Metal > CPU), grade matched per engine.
  * VRAM: Cycles texture limit 2048 (EEVEE GL limit 2048); props are 1k.
  * Python-expression drivers are baked or rewritten as simple expressions (the launcher runs Blender with
    --disable-autoexec, which silently froze v4's falling bead, rain and catchlights).
"""
import hashlib
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
QUALITY = REPO / 'pipeline' / 'quality'
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(QUALITY)]
import reel_v4_render as R  # noqa: E402
from reel_v4_render import FPS, frame, keys, visible  # noqa: E402

SCRIPT = Path(__file__).resolve()
SECONDS = 84
OUT = 'out_v5'
TEXTURE_LIMIT = '2048'
CYCLES_SPP = 48      # macro only (35 frames)
EEVEE_SPP = 8        # Dell budget (2 reels/day): 8 vs 16 spp crops matched; Mac 3.4 vs 5.7 s/frame (REPORT.md)
EXTRA_SOURCES = [HERE / 'build_ed01_v3.py', QUALITY / 'assetlib.py', QUALITY / 'arrive.py', QUALITY / 'library.json']

# Shot list. look/move: point or symbolic name; el = camera pitch down to the subject (deg); lens in mm on a 36 mm
# vertical sensor; arc/rise in degrees over the shot, push = fractional change of the framed height (- = push in).
# ref = Mildly Elsewhere frame the lens/pitch were matched to (REPORT.md, camera-match table).
# engine: EEVEE by default (Dell budget: 2 reels/day); Cycles only for the true macro close-ups (<= ~10% of frames).
SHOT_SPECS = [
    (0, 1.45, 'Titis terakhir', 'bead', .11, 20, -11, 'bead_low', 60, 'CYCLES', 5, 2, -.12, 'R09'),
    (1.45, 3, 'Mulut paip', 'low', 1.72, 37, 10, None, 35, 'EEVEE', 6, 2, -.10, 'R13b'),
    (3, 6.8, 'Undur ke bumbung', (-1, 7.4, 2.1), 5.7, 5, 30, (-1.0, 6.85, 1.3), 28, 'EEVEE', -12, 4, .16, 'R02a'),
    (6.8, 10.6, 'Ikut daun', (.04, 6.49, -.07), 1.26, 4, 48, (-.50, 6.49, -.07), 30, 'EEVEE', 12, -4, -.10, 'R02a'),
    (10.6, 14, 'Deret rumah', (-1.0, 5.5, 1.00), 11.7, 10, 24, None, 28, 'EEVEE', -12, 3, .14, 'R02b'),
    (14, 17.5, 'Lebar longkang', 'model', 5.5, 6, 40, None, 35, 'EEVEE', 12, -3, -.14, 'R02c'),
    (17.5, 20.3, 'Tolok hilir', 'gauge', 2.58, 8, 20, None, 40, 'EEVEE', 9, 2, -.14, 'R13e'),
    (20.3, 21.6, 'Hujan yang sama', 'model', 5.5, 6, 40, None, 35, 'EEVEE', 6, 0, -.08, 'R02c'),
    (21.6, 24.6, 'Masuk deras', (-1.4, 2.0, -.57), 3.0, -12, 16, None, 38, 'EEVEE', 11, 2, -.14, 'R01'),   # arcs away from the west wall
    (24.6, 27, 'Tolok hilir', 'gauge', 2.58, 8, 20, None, 40, 'EEVEE', 9, 2, -.14, 'R13e'),
    (27, 29.7, 'Ruang simpanan', 'basin', 7.9, -15, 15, None, 46, 'EEVEE', 10, 2, -.12, 'R13a'),
    (29.7, 34.4, 'Mulut tinggi', (2.15, .77, -.71), 2.75, -41, 14, None, 38, 'EEVEE', -16, 3, -.16, 'R13e'),
    (34.4, 38.4, 'Kembali ke dasar', (2.16, .81, -1.17), 2.26, -37, 16, None, 40, 'EEVEE', 14, -3, -.16, 'R13c'),
    (38.4, 42.8, 'Bukaan tertutup', (2.18, .80, -1.29), 1.32, -49, 16, None, 40, 'EEVEE', -14, 2, -.16, 'R13c'),
    (42.8, 48, 'Celah jeriji', (1.97, .83, -1.11), 1.64, -52, 16, None, 40, 'EEVEE', 18, -3, -.18, 'R13c'),
    (48, 53.2, 'Tinggi air', 'basin', 7.45, -13, 18, None, 46, 'EEVEE', -16, 4, .12, 'R13a'),
    (53.2, 58, 'Limpah atas', (2.58, 1.8, -.12), 2.72, 27, 32, (3.54, 1.38, -.83), 40, 'EEVEE', 14, -4, -.08, 'R13d'),
    (58, 62.6, 'Kaki saluran', 'toe', 2.18, 42, 42, None, 35, 'EEVEE', 12, 0, -.14, 'R02c'),
    (62.6, 67, 'Kaki saluran', 'toe', 2.18, 42, 42, None, 35, 'EEVEE', 12, 0, -.14, 'R02c'),
    (67, 69.6, 'Mulut paip semula', 'low', 1.72, 37, 10, None, 35, 'EEVEE', 10, 3, -.17, 'R13b'),
    (69.6, 74.3, 'Jalur basah', (.55, 2.39, -.64), 2.55, -10, 10, None, 35, 'EEVEE', 16, 2, -.15, 'R13b'),
    (74.3, 78, 'Hujan tadi', 'low', 1.72, 37, 10, None, 35, 'EEVEE', 14, 4, -.24, 'R13b'),
    (78, 84, 'Dari longkang ke kolam', (.65, 2.10, -.12), 15.10, 7, 20, (.65, 2.5, .28), 46, 'EEVEE', -16, 3, .10, 'R13a'),
]
CUT_TIMES = [s[0] for s in SHOT_SPECS]
CUT_FRAMES = sorted({frame(t) for t in CUT_TIMES})


def engine_at(f):
    """Render engine of native frame f (1-based), from the shot list."""
    eng = SHOT_SPECS[0][9]
    for spec in SHOT_SPECS:
        if f >= frame(spec[0]):
            eng = spec[9]
    return eng


def snap(t, tol=.26):
    """Frame of time t, moved onto a hard cut when it lies within `tol` s of one."""
    f = frame(t)
    near = min(CUT_FRAMES, key=lambda c: abs(c - f))
    return near if abs(near - f) <= round(tol * FPS) else f


def pre(t):
    """A time whose frame is the last frame before the cut at t."""
    return (frame(t) - 2) / FPS


# ------------------------------------------------------------------ hydrology: one source of truth
POND_AREA = (2.357 + 2.628) * (2.432 - .014)     # m2, storage between gauge and outlet
H_LOW, H_HIGH, H_NOTCH = .05, .79, 1.62          # invert of the low outlet, raised intake, overflow notch (m above floor)
K_OUT = .10                                      # orifice coefficient: hook drawdown .72 -> .70 m in 3 s with no inflow
K_WEIR = 1.2
Q_CAP = .45                                      # largest inflow the inlet spout may show (time-lapse beyond this)
# Story scenarios (film time). Each has the level the narration needs (targets), outlet gates and whether the pond
# state resets on its first frame (only on hard cuts: flashback, model test, hypothesis, return).
HSEG = [
    dict(t0=0, t1=3, reset=True, keys=[(0, .72), (3, .70)], roof0=.35, recession=True),
    dict(t0=3, t1=20.3, reset=True, keys=[(3, .10), (13.7, .12), (20.3, .16)]),
    dict(t0=20.3, t1=28.7, reset=True, keys=[(20.3, .16), (26.8, 1.18), (28.7, 1.18)]),
    dict(t0=28.7, t1=34.4, reset=False, keys=[(28.7, 1.18), (33, .82), (34.4, .81)], shutter=True),
    dict(t0=34.4, t1=38.4, reset=False, keys=[(34.4, .81), (37.7, .14), (38.4, .18)]),
    dict(t0=38.4, t1=42.8, reset=False, keys=[(38.4, .18), (39.6, .83), (42.8, .88)], low=0.0),
    dict(t0=42.8, t1=48, reset=False, keys=[(42.8, .88), (48, .92)], low=.7),
    dict(t0=48, t1=67, reset=False, keys=[(48, .92), (50, 1.23), (53.2, 1.63), (57, 1.76), (67, 1.70)]),
    dict(t0=67, t1=84.01, reset=True, keys=[(67, .85), (84, .40)], roof0=.35, recession=True),
]
SHUTTER_S = .58     # the hypothesis shutter closes (and the raised intake opens) over 28.7-29.28 s


def _ease(x):
    import math
    x = min(1., max(0., x))
    return .5 - .5 * math.cos(math.pi * x)


def hydro():
    """Integrate the pond once, per frame, and return every derived series (lists over frames 1..N).

    The single source is the inflow q_in(t). It is solved from the narration's level targets by mass balance
    (A dh/dt = s (q_in - q_out - q_over), s = per-scenario time-lapse), clamped >= 0, smoothed, and then the
    level is FORWARD-integrated from it, so level, outlet, overflow and tailwater are consistent by construction:
    the outlet runs only while the level is above its invert and its gate is open."""
    import math
    n = SECONDS * FPS
    T = [(f - 1) / FPS for f in range(1, n + 1)]

    def seg_of(t):
        # scenario boundaries are counted in frames, so a reset lands exactly on the cut's first frame
        f = frame(t)
        k = 0
        for i, s in enumerate(HSEG):
            if f >= frame(s['t0']):
                k = i
        return k

    def target(t):
        ks = HSEG[seg_of(t)]['keys']
        for (a, ha), (b, hb) in zip(ks, ks[1:]):
            if a <= t <= b:
                return ha + (hb - ha) * _ease((t - a) / (b - a))
        return ks[-1][1] if t > ks[-1][0] else ks[0][1]

    def gates(t):
        s = HSEG[seg_of(t)]
        if s.get('shutter'):
            sh = _ease((t - s['t0']) / SHUTTER_S)
            return 1 - sh, sh, sh
        return s.get('low', 1.0), 0.0, 0.0

    q_low = lambda h, g: K_OUT * g * math.sqrt(max(0., h - H_LOW))
    q_high = lambda h, g: K_OUT * g * math.sqrt(max(0., h - H_HIGH))
    q_over = lambda h: K_WEIR * max(0., h - H_NOTCH) ** 1.5
    seg = [seg_of(t) for t in T]
    hT = [target(t) for t in T]
    dh = []
    for i in range(n):           # one-sided at scenario edges: never differentiate across a reset
        a = i - 1 if i > 0 and seg[i - 1] == seg[i] else i
        b = i + 1 if i < n - 1 and seg[i + 1] == seg[i] else i
        dh.append((hT[b] - hT[a]) * FPS / max(1, b - a))
    # per-scenario time-lapse: just fast enough that the outlet can deliver every drawdown and the inlet stays <= Q_CAP
    speed = []
    for k, s in enumerate(HSEG):
        if s.get('recession'):
            # no inflow: sqrt(h - invert) falls linearly; pick the time-lapse that lands on the last target
            (ta, ha), (tb, hb) = s['keys'][0], s['keys'][-1]
            speed.append(2 * POND_AREA * (math.sqrt(ha - H_LOW) - math.sqrt(hb - H_LOW)) / (K_OUT * (tb - ta)))
            continue
        need = 1.0
        for i in range(n):
            if seg[i] != k:
                continue
            gl, gh, _ = gates(T[i])
            out = q_low(hT[i], gl) + q_high(hT[i], gh) + q_over(hT[i])
            if dh[i] < 0:
                need = max(need, 1.1 * POND_AREA * -dh[i] / max(out, 1e-4))
            elif dh[i] > 0:
                need = max(need, POND_AREA * dh[i] / max(Q_CAP - out, .05))
        speed.append(need)
    qin = []
    for i in range(n):
        gl, gh, _ = gates(T[i])
        out = q_low(hT[i], gl) + q_high(hT[i], gh) + q_over(hT[i])
        qin.append(0. if HSEG[seg[i]].get('recession') else max(0., POND_AREA * dh[i] / speed[seg[i]] + out))
    sm = []
    for i in range(n):           # 5-frame box smoothing inside a scenario
        w = [qin[j] for j in range(max(0, i - 2), min(n, i + 3)) if seg[j] == seg[i]]
        sm.append(sum(w) / len(w))
    qin = sm
    # forward integration: THE level
    h, lvl, qo, qh, qv, gl_s, sh_s = 0., [], [], [], [], [], []
    for i in range(n):
        if i == 0 or (seg[i] != seg[i - 1] and HSEG[seg[i]]['reset']):
            h = hT[i]
        gl, gh, sh = gates(T[i])
        for _ in range(4):
            h += (1 / FPS / 4) * speed[seg[i]] * (qin[i] - q_low(h, gl) - q_high(h, gh) - q_over(h)) / POND_AREA
            h = max(h, 0.)
        lvl.append(h)
        qo.append(q_low(h, gl)); qh.append(q_high(h, gh)); qv.append(q_over(h))
        gl_s.append(gl); sh_s.append(sh)
    # wet witness: the highest level of the current storm (the reveal and hook remember the normal storm)
    normal_peak = max(lvl[i] for i in range(n) if 20.3 <= T[i] < 28.7)
    band, run = [], 0.
    for i in range(n):
        t = T[i]
        if t < 3 or t >= 67:
            band.append(normal_peak)
            continue
        if i == 0 or seg[i] != seg[i - 1] and HSEG[seg[i]]['reset']:
            run = 0.
        run = max(run, lvl[i])
        band.append(run)
    # rain precedes inflow (runoff travel), roof/downpipe runoff is a linear reservoir of rain
    lag = round(.8 * FPS)
    rain = []
    for i in range(n):
        j = min(n - 1, i + lag)
        j = j if seg[j] == seg[i] else i
        rain.append(min(1., qin[j] / .06))
    roof, g = [], 0.
    for i in range(n):
        if i == 0 or (seg[i] != seg[i - 1] and HSEG[seg[i]]['reset']):
            g = HSEG[seg[i]].get('roof0', rain[i])
        g += (rain[i] - g) / (1.5 * FPS)
        roof.append(g)
    # overflow front advances down the chute once the weir spills; vanishes on the reset cut
    head, onset = [], None
    for i in range(n):
        if i and seg[i] != seg[i - 1]:
            onset = None
        if onset is None and qv[i] > 1e-3:
            onset = T[i]
        head.append(0. if onset is None else _ease((T[i] - onset) / 1.3))
    onsets = sorted({round(T[i], 3) for i in range(1, n) if head[i] > 0 and head[i - 1] == 0})
    jet_ref = K_OUT * math.sqrt(.72 - H_LOW)
    s_jet = [min(1.2, math.sqrt(q / jet_ref)) for q in qo]
    s_in = [min(1.0, math.sqrt(max(0., q - .008) / .42)) for q in qin]
    s_roof = [min(1.2, math.sqrt(max(0., r))) for r in roof]
    tail = [.035 + .55 * (a + b + c) ** .6 for a, b, c in zip(qo, qh, qv)]
    return dict(T=T, seg=seg, speed=speed, target=hT, q_in=qin, level=lvl, q_out=qo, q_high=qh, q_over=qv,
                gate_low=gl_s, shutter=sh_s, band=band, rain=rain, roof=roof, over_head=head, s_jet=s_jet,
                s_in=s_in, s_roof=s_roof, tail=tail, overflow_onsets=onsets)


# ------------------------------------------------------------------ launcher patches (this process only)
def working_dir(script, preview):
    return Path(script).parent / OUT / ('preview' if preview else 'full')


def extended_digest(script):
    h = hashlib.sha256(R.source_digest(script).encode())
    for p in EXTRA_SOURCES:
        h.update(p.read_bytes())
    return h.hexdigest()


def devices(scene, cpu):
    """OptiX (Dell/Asus RTX) > CUDA > Metal (+CPU, Mac) > CPU."""
    import bpy
    chosen = None
    if not cpu:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA', 'METAL'):
            try:
                prefs.compute_device_type = kind
                prefs.refresh_devices()
            except (TypeError, RuntimeError):
                continue
            if any(d.type == kind for d in prefs.devices):
                chosen = kind
                for d in prefs.devices:
                    d.use = d.type == kind or (kind == 'METAL' and d.type == 'CPU')
                break
    scene.cycles.device = 'GPU' if chosen else 'CPU'
    print('Cycles:', chosen or 'CPU', flush=True)


_base_configure = R.configure


def configure(scene, preview, cpu, engine='CYCLES'):
    """v4 settings, then the v5 engine for this batch (hybrid map), texture caps and the per-engine grade."""
    import bpy
    _base_configure(scene, preview, cpu)
    if not preview:
        scene.cycles.samples = CYCLES_SPP
        scene.render.use_simplify = True
        scene.render.simplify_subdivision_render = 6
        scene.cycles.texture_limit_render = TEXTURE_LIMIT
    try:
        bpy.context.preferences.system.gl_texture_limit = 'CLAMP_' + TEXTURE_LIMIT
    except (TypeError, AttributeError):
        pass
    if engine == 'EEVEE':
        import assetlib as AL
        AL.use_eevee(scene, samples=8 if preview else EEVEE_SPP)
        ee = scene.eevee
        for attr, val in (('use_raytracing', True), ('use_shadows', True), ('use_gtao', True),
                          ('shadow_ray_count', 2), ('shadow_step_count', 8)):
            if hasattr(ee, attr):
                try:
                    setattr(ee, attr, val)
                except (TypeError, AttributeError):
                    pass
    scene.view_settings.exposure = float(scene.get('v5_exposure_' + engine, scene.view_settings.exposure))


def engine_runs(lo, hi, step):
    runs = []
    for n in range(lo, hi + 1, step):
        e = engine_at(n)
        if runs and runs[-1][2] == e:
            runs[-1][1] = n
        else:
            runs.append([n, n, e])
    return runs


def worker(script, build, seconds, argv):
    """reel_v4_render.worker with one change: a frame range is rendered as engine runs (hybrid map)."""
    import argparse
    import bpy
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--prepare', action='store_true')
    ap.add_argument('--cpu', action='store_true')
    ap.add_argument('--range', nargs=2, type=int)
    ap.add_argument('--head-check', action='store_true')
    a = ap.parse_args(argv)
    folder = working_dir(script, a.preview)
    blend = folder / 'timeline.blend'
    if a.prepare:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = build()
        R.ease_curves()
        scene.frame_start, scene.frame_end = 1, seconds * FPS
        configure(scene, a.preview, a.cpu, 'CYCLES')
        scene.frame_set(1)
        bpy.context.preferences.filepaths.save_version = 0
        draft = folder / 'timeline.new.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(draft), compress=True, relative_remap=True)
        draft.replace(blend)
        return
    if not a.range:
        raise SystemExit("Launch this script with python3 for preparation, resume and device recovery.")
    if (folder / 'sources.sha256').read_text() != R.source_digest(script):
        raise RuntimeError('Scene sources changed. Restart this build to prepare its new timeline.')
    scene = bpy.context.scene
    step = R.PREVIEW_STEP if a.preview else 1
    output = folder / 'frames'
    if a.head_check:
        output = folder / 'hook-check'
        output.mkdir(exist_ok=True)
        step = 1
    for lo, hi, eng in engine_runs(a.range[0], a.range[1], step):
        configure(scene, a.preview, a.cpu, eng)
        scene.frame_start, scene.frame_end, scene.frame_step = lo, hi, step
        if a.head_check:
            scene.cycles.samples = 3
            scene.render.use_motion_blur = True
            scene.render.use_persistent_data = False
        scene.render.filepath = str(output / 'f_')
        print(f'v5 batch {lo}..{hi} step {step}: {eng}', flush=True)
        if 'FINISHED' not in bpy.ops.render.render(animation=True):
            raise RuntimeError("Blender interrupted the frame range")


R.working_dir = working_dir
R.devices = devices
R.configure = configure
R.worker = worker


# ------------------------------------------------------------------ scene
def build():
    import bpy
    import math
    import random
    from mathutils import Matrix, Vector
    import build_ed01_v3 as v
    import assetlib as AL
    import arrive as AR
    c = v.C
    p = v.materials()
    scene = c.render_settings('CPU')
    scene.unit_settings.system = 'METRIC'
    scene.render.resolution_x, scene.render.resolution_y = R.MASTER_SIZE
    v.INVERT = -1.49
    v.RELEASE = 17
    v.IMPACT = v.RELEASE + 24 * v.DROP_FLIGHT
    v.pond(p)
    v.street(p)
    for obj in scene.objects:
        if obj.name.startswith(('Receiving channel invert', 'Receiving channel far bank', 'Compacted receiving bank', 'Stream bed')):
            obj.location.z -= .56
    v.lighting(scene)
    graph = bpy.context.evaluated_depsgraph_get()
    fixed = [(ob, bpy.data.meshes.new_from_object(ob.evaluated_get(graph), depsgraph=graph))
             for ob in list(scene.objects) if ob.type == 'MESH' and len(ob.modifiers)]
    for ob, mesh in fixed:
        ob.modifiers.clear()
        ob.data = mesh
    v.hook_water(p)
    H = hydro()
    rand = random.Random(4104)
    bottom = -1.54
    out = Vector((2.55, .81, v.INVERT + .165))
    direction = Vector((1, -.33, 0)).normalized()

    # ---------------------------------------------------------- hydro controller: the single source
    hub = bpy.data.objects.new('Hydro • single source', None)
    scene.collection.objects.link(hub)
    hub.location = (0, 0, -30)
    series = ('q_in', 'level', 'q_out', 'q_high', 'q_over', 'band', 'rain', 'roof', 'over_head', 's_jet', 's_in',
              's_roof', 'tail', 'shutter', 'gate_low')
    for name in series:
        hub[name] = float(H[name][0])
        hub.keyframe_insert(f'["{name}"]', frame=1)
    for fc in AR._fcurves(hub):
        name = fc.data_path[2:-2]
        vals = H[name]
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(vals))
        co = []
        for i, val in enumerate(vals):
            co += [i + 1, val]
        fc.keyframe_points.foreach_set('co', co)
        fc.keyframe_points.foreach_set('interpolation', [0] * len(vals))   # CONSTANT per frame
        fc.update()
    scene['v5_hydro'] = str(dict(speed=[round(s, 2) for s in H['speed']], onsets=H['overflow_onsets']))

    def drive(obj, path, index, expr, **props):
        fc = obj.driver_add(path, index) if index is not None else obj.driver_add(path)
        d = fc.driver
        d.type = 'SCRIPTED'
        for var, prop in props.items():
            vv = d.variables.new()
            vv.name = var
            vv.targets[0].id = hub
            vv.targets[0].data_path = f'["{prop}"]'
        d.expression = expr
        return d

    def pivot(obj, point):
        """Move obj's origin to a world point (object must be unrotated, unscaled)."""
        pt = Vector(point)
        local = pt - obj.location          # matrix_world is stale right after creation
        obj.data.transform(Matrix.Translation(-local), shape_keys=True) if obj.type == 'MESH' else None
        obj.location = pt

    # ---------------------------------------------------------- clip helpers (Q_Clip from pipeline/quality/arrive)
    def clip(obj, axis_world, tag='grow'):
        """A Q_Clip_v2 modifier (pipeline/quality/arrive) on obj along a world axis. Returns (path, empty, whole)."""
        AR._sync(scene)
        a = (obj.matrix_world.to_3x3().transposed() @ Vector(axis_world)).normalized()
        pts = AR._eval_local_verts(obj, scene)
        d = [q.dot(a) for q in pts]
        lo, hi = min(d), max(d)
        pad = 1e-3 * max(hi - lo, 1e-3) + 1e-5
        ng = AR._clip_group()
        mod = obj.modifiers.new('Q_Clip_v2 ' + tag, 'NODES')
        mod.node_group = ng
        AR._mod_set(mod, AR._socket_id(ng, 'Axis'), (a.x, a.y, a.z))
        AR._mod_set(mod, AR._socket_id(ng, 'Start'), lo)
        sid = AR._socket_id(ng, 'Cut')
        path = AR._mod_set(mod, sid, hi + pad)
        return mod, sid, path, lo - pad, hi + pad

    def keyed_clip(obj, axis_world, events, tag='grow'):
        """events: [(frame, fraction 0..1, interp)] -> Q_Clip cut keys. 0 = empty (deleted), 1 = whole."""
        mod, sid, path, e0, e1 = clip(obj, axis_world, tag)
        for f, frac, interp in events:
            AR._mod_set(mod, sid, e0 + (e1 - e0) * frac)
            obj.keyframe_insert(path, frame=f)
            AR._set_interp(obj, path, [f], interp, 'EASE_IN_OUT')
        return path

    def driven_clip(obj, axis_world, prop, tag='grow'):
        mod, sid, path, e0, e1 = clip(obj, axis_world, tag)
        drive(obj, path, None, f'{e0:.6f}+{e1 - e0:.6f}*x', x=prop)

    def arrive_window(obj, axis, f0, dur=10):
        """Empty until f0, then grows over dur frames (a mark being drawn, a part being placed)."""
        AR._stamp(obj, f0, f0 + dur, 'grow')
        return keyed_clip(obj, axis, [(0, 0, 'CONSTANT'), (f0, 0, 'SINE'), (f0 + dur, 1, 'CONSTANT')])

    def present(objs, intervals):
        visible(objs, [((snap(a) - 1) / FPS, (snap(b) - 1) / FPS) for a, b in intervals])

    # ---------------------------------------------------------- overflow weir and chute (v4 geometry)
    wall = bpy.data.objects['Outlet headwall']
    cutter = c.box('Weir former', (2.55, 1.81, .35), (1.1, .72, .54), p['concrete'])
    mod = wall.modifiers.new('Overflow notch', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    bpy.context.view_layer.objects.active = wall
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    route = [(2.34, 1.81, .09), (2.80, 1.81, .09), (3.10, 1.68, -.12),
             (3.61, 1.41, -.86), (4.12, 1.03, -1.70), (4.44, .83, -1.96)]
    for a, b in zip(route, route[1:]):
        a, b = Vector(a), Vector(b)
        c.beam('Overflow chute invert', a - Vector((0, 0, .045)), b - Vector((0, 0, .045)), .65, .09, p['concrete'])
        for sign in (-1, 1):
            offset = Vector((0, sign * .34, .045))
            c.beam('Overflow channel kerb', a + offset, b + offset, .060, .19, p['concrete'])
    sheet = v.current('Overflow only above the notch', [Vector(q) + Vector((0, 0, .028)) for q in route],
                      [.31, .31, .275, .225, .198, .175], [.035, .031, .028, .025, .022, .018], p['stream'])
    # the spill front runs down the chute from the weir as soon as the level passes the notch (hydro over_head)
    driven_clip(sheet, Vector(route[-1]) - Vector(route[0]), 'over_head')
    present([sheet], [(53.2, 67)])

    # ---------------------------------------------------------- pond, tailwater, witness (all driven)
    def tank(name, x0, x1, y0, y1, base, material):
        surf = lambda x, y: 1.0 + .008 * math.sin(7 * x + 4 * y) + .003 * math.cos(9 * y)
        ob = v.water_grid(name, v.span(x0, x1, 44), v.span(y0, y1, 25), 0, surf, material)
        ob.location.z = base
        basis = ob.shape_key_add(name='Quiet surface')
        ripple = ob.shape_key_add(name='Rain ripple')
        for src, dst in zip(basis.data, ripple.data):
            x, y, z = src.co
            if z > .5:
                dst.co.z += .014 * math.cos(8 * x - 6 * y)
        ripple.driver_add('value').driver.expression = '0.5+0.5*sin(frame/12)'
        return ob
    pool = tank('Storage between gauge and outlet', -2.628, 2.357, .014, 2.432, bottom, p['pond'])
    drive(pool, 'scale', 2, 'max(h,0.002)', h='level')
    section = pool.shape_key_add(name='Optical section through the intake')
    for coord in section.data:
        y = coord.co.y
        coord.co.y = 1.34 + (y - .014) * (2.432 - 1.34) / (2.432 - .014)
    keys(section, 'value', [(0, 0), (28.45, 0), (29.09, 1), (47.75, 1), (48.45, 0)])
    # wet witness: v5 makes it readable (taller, darker, glossier) and adds the damp wall it leaves behind
    wet = c.material('Wet witness line v5', '1d231b', rough=.22)
    wn, wl = wet.node_tree.nodes, wet.node_tree.links.new
    dust = v.node_noise(wet, wn.new('ShaderNodeNewGeometry').outputs['Position'], 90, 3)
    wl(v.ramp(wet, dust, [(.25, .55), (.75, .9)]), wn['Principled BSDF'].inputs['Alpha'])
    band = v.B('Dark wet witness on outlet-side wall', (.80, 2.425, bottom), (2.18, .012, .034), wet, .002)
    drive(band, 'location', 2, f'{bottom}+b', b='band')
    damp = c.material('Damp concrete below the witness v5', '2a2e26', rough=.18)
    dn = damp.node_tree.nodes
    dn['Principled BSDF'].inputs['Alpha'].default_value = .42
    dwall = v.B('Damp wall between surface and witness', (.80, 2.427, bottom + .5), (2.18, .006, 1.0), damp, 0)
    pivot(dwall, (.80, 2.427, bottom))
    drive(dwall, 'location', 2, f'{bottom}+min(h,b)', h='level', b='band')
    drive(dwall, 'scale', 2, 'max(b-h,0.0005)', h='level', b='band')

    jet_start = out + direction * .84

    def spout(name, start, axis, span_x, drop, width):
        pts = [start + axis * (span_x * i / 24) - Vector((0, 0, drop * (i / 24) ** 2)) for i in range(25)]
        return v.current(name, pts, [width * (1 - .26 * i / 24) for i in range(25)],
                         [width * .40 * (1 - .2 * i / 24) for i in range(25)], p['stream'])
    jet = spout('Hujan tadi • low outlet', jet_start, direction, .67, .56, .136)
    pivot(jet, jet_start)
    for i in range(3):     # discharge follows the head over the invert (and the gate): no visibility keys
        drive(jet, 'scale', i, 'max(s,0.0001)', s='s_jet')
    tail = tank('Downstream tailwater', 2.76, 10.97, -.018, 1.264, -1.945, p['water'])
    drive(tail, 'scale', 2, 't', t='tail')

    # ---------------------------------------------------------- twin replay bench (separate model: keyed as v4)
    model_y = -5.30
    model_x = -.48
    v.B('Twin replay • plinth', (model_x, model_y, -.84), (2.90, 1.52, .20), p['ink'], .035)
    # v5 (chief review): the bench stood on nothing. A cast pedestal now carries it to a paved test-floor pad.
    floor_top = -1.60
    v.B('Twin replay • pedestal', (model_x, model_y, (-.94 + floor_top) / 2), (2.56, 1.22, -.94 - floor_top), p['concrete'], .012)
    pad = v.B('Twin replay • test floor pad', (model_x, model_y + .2, floor_top - .06), (7.2, 5.6, .12), p['paving'], .02)
    pad['q_ground'] = True
    v.B('Twin replay • bed', (model_x, model_y, -.67), (2.70, 1.31, .14), p['aggregate'])
    v.B('Twin replay • far wall', (model_x, model_y + .46, -.41), (2.65, .08, .53), p['concrete'])
    kerb = v.B('Upstream sliding curb', (model_x - .54, model_y + .10, -.41), (1.43, .08, .53), p['concrete'])
    # the drain is widened, then restored for the pond run ON the cut to 'Hujan yang sama'
    keys(kerb, 'location', [(14, (model_x - .54, model_y + .10, -.41)), (16, (model_x - .54, model_y - .21, -.41)),
                            (pre(20.3), (model_x - .54, model_y - .21, -.41)), (20.3, (model_x - .54, model_y + .10, -.41))])
    race = tank('Twin replay • water inside widened drain', model_x - 1.24, model_x + .15, -.31, 0, -.595, p['water'])
    keys(race, 'location', [(14, (0, model_y + .41, -.595))])
    keys(race, 'scale', [(14, (1, 1, .11)), (16, (1, 2, .24)), (pre(20.3), (1, 2, .25)), (20.3, (1, 1, .14)), (26.9, (1, 1, .23))])
    gauge_x = model_x + .86
    gauge_base = -.59
    v.B('Twin replay • downstream staff', (gauge_x, model_y + .36, -.30), (.31, .055, .64), p['cream'])
    for i in range(12):
        mark = v.B('Twin replay • staff graduation', (gauge_x - .06, model_y + .323, gauge_base + i * .051),
                   (.14 if i % 2 == 0 else .075, .014, .010), p['ink'], .001)
        mark['q_ground'] = True             # painted on the staff face: carried by the staff, not by what is below
    # v5: clear channel water so the staff reads through it (v4's silty block hid the gauge)
    water = tank('Twin replay • downstream level', model_x + .18, model_x + 1.26, model_y - .37, model_y + .32, gauge_base, p['water'])
    keys(water, 'scale', [(14, (1, 1, .05)), (16.2, (1, 1, .09)), (19.20, (1, 1, .52)), (20, (1, 1, .055)),
                          (22.3, (1, 1, .10)), (26.3, (1, 1, .27)), (27, (1, 1, .27))])
    for z, t in [(.52, 19.15), (.27, 25.92)]:
        stripe = v.B('Twin replay • retained peak', (gauge_x + .09, model_y + .321, gauge_base + z), (.11, .015, .023), p['vein'])
        stripe['q_ground'] = True           # mark on the staff face
        present([stripe], [(14, 27)])
        arrive_window(stripe, (1, 0, 0), frame(t), 10)       # the peak mark is drawn across the staff
    # same rain pulse for both runs: drops fall at terminal speed from above the frame and sink into the race
    pulse = []
    for t in (14, 20):
        for i in range(15):
            drop = c.sphere('Same rainfall pulse', (0, 0, 0), (.012, .012, .035), p['stream'])
            x = model_x - 1.18 + (i % 5) * .212
            y = model_y + .19 + (i // 5) * .075
            land = t + .65 + i * .052
            pulse.append((drop, x, y, land, t))
    for ob in scene.objects:
        if ob.name.startswith('Twin replay') and 'retained peak' not in ob.name:
            present([ob], [(14, 27)])
    gauge = v.B('Downstream enamel staff', (3.93, .91, -1.36), (.26, .035, 1.26), p['cream'], .009)
    for i in range(13):
        z = -1.94 + .097 * i
        v.B('Downstream gauge tick', (3.88, .887, z), (.135 if i % 2 == 0 else .065, .012, .013), p['ink'], .002)
    for z in (-1.40, -1.68):
        v.B('Peak witness in model', (4.06, .887, z), (.09, .015, .025), p['vein'], .002)

    # ---------------------------------------------------------- inlet: flow = hydro inflow (no visibility keys)
    # v5 (chief review): the inflow now runs where v3 built it, along the box-culvert invert (top -1.08 m), and pours
    # off the culvert lip as a gravity-true nappe to the pond floor; drowned once the pond rises above the lip. White
    # water slides with the flow, a foam boil marks the landing and the lip face carries a wet stain. Width, channel
    # depth and foam all follow the hydro inflow.
    ww = whitewater(v, c, 'Inflow white water v5')
    channel = v.B('Collector running water', (-1.47, 4.68, -1.07), (1.49, 4.47, .02), ww, .004)
    pivot(channel, (-1.47, 4.68, -1.08))
    channel['q_contact_ok'] = True
    drive(channel, 'scale', 2, 'max(0.0001,1+11*s)', s='s_in')          # depth .02 .. .24 m on the invert
    lip_z = '(-1.08+0.02*(1+11*s))'
    inlet_start = Vector((-1.47, 2.43, -1.06))
    n_pts = 30
    pts = [inlet_start + Vector((0, -.35 * u, -.48 * u * u)) for u in (i / (n_pts - 1) for i in range(n_pts))]
    inlet = v.current('Inflow from terrace drains', pts, [.62 * (1 - .12 * i / (n_pts - 1)) for i in range(n_pts)],
                      [.05 * (1 + .6 * i / (n_pts - 1)) for i in range(n_pts)], ww)
    pivot(inlet, inlet_start)
    drive(inlet, 'scale', 0, 'max(s,0.0001)', s='s_in')
    drive(inlet, 'location', 2, f'{lip_z}+0.02', s='s_in')
    inlet['q_airborne'] = True          # free-falling water
    wetlip = c.material('Wet stain on the culvert lip v5', '20261d', rough=.16)
    wetlip.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .78
    stain = v.B('Wet stain below the culvert lip', (-1.47, 2.431, -1.17), (1.46, .004, .18), wetlip, 0)
    stain['q_probe_ignore'] = True      # a surface film on the lip face, not a solid
    foam = c.material('Inflow foam boil v5', 'eef2ec', rough=.45)
    fn, fl = foam.node_tree.nodes, foam.node_tree.links.new
    froth = v.node_noise(foam, fn.new('ShaderNodeNewGeometry').outputs['Position'], 38, 4)
    fl(v.ramp(foam, froth, [(.38, 0.), (.6, .95)]), fn['Principled BSDF'].inputs['Alpha'])
    verts, faces = [], []
    for ring, rad in enumerate((0., .12, .24, .34)):
        for j in range(32 if ring else 1):
            a = j * math.tau / 32
            verts.append((rad * math.cos(a) * 1.25, rad * math.sin(a), .012 * math.sin(5 * a + ring)))
    for ring in range(1, 4):
        base = 1 + (ring - 1) * 32
        for j in range(32):
            k = (j + 1) % 32
            faces.append((0, base + j, base + k) if ring == 1 else (base - 32 + j, base + j, base + k, base - 32 + k))
    boil = c.mesh('Foam boil where the inflow lands', verts, faces, foam)
    surf = '(-1.536+h)'
    boil.location.x = -1.47
    drive(boil, 'location', 1, f'2.43-0.35*sqrt(max(0,(-1.04-{surf})/0.48))', h='level')
    drive(boil, 'location', 2, f'{surf}+0.004', h='level')
    drive(boil, 'scale', 0, 'max(0.0001,2.4*s)', s='s_in')     # spans the nappe width
    drive(boil, 'scale', 1, 'max(0.0001,1.3*s)', s='s_in')
    drive(boil, 'rotation_euler', 2, 'frame*0.021')
    boil['q_contact_ok'] = True
    lamp = bpy.data.lights.new('Inlet reading light v5', 'AREA')
    lamp.energy, lamp.color, lamp.size = 55, (.92, .97, 1.0), .8
    lob = bpy.data.objects.new('Inlet reading light v5', lamp)
    scene.collection.objects.link(lob)
    lob.location = (-.85, .95, .10)
    lob.rotation_euler = (Vector((-1.47, 2.2, -1.15)) - lob.location).to_track_quat('-Z', 'Y').to_euler()

    # ---------------------------------------------------------- raised-intake hypothesis (28.7-34.4)
    high = Vector((2.14, .75, -.59))
    highpipe = v.tube('Hypothesis • raised intake', [high, high + Vector((.54, 0, 0))], .197, .161, p['outlet'], p['bore'])
    plug = v.B('Hypothesis • shutter on lower intake', (2.29, .89, out.z), (.09, .55, .51), p['concrete'])
    highpipe['q_ground'] = True             # cast through the outlet headwall (cantilever), as in v4
    driven_clip(highpipe, (1, 0, 0), 'shutter')            # the intake pushes out of the wall as the shutter drops
    driven_clip(plug, (0, 0, -1), 'shutter')
    present([highpipe, plug], [(28.7, 34.4)])
    for o in (highpipe, plug):
        AR._stamp(o, frame(28.7), frame(28.7 + SHUTTER_S), 'grow')
    grate = []
    for i in range(10):
        yy = .43 + i * .088
        grate.append(c.beam('Inclined debris rack bar', (1.85, yy, bottom + .035), (2.14, yy, bottom + .91), .019, .021, p['outlet']))
    for zz, xx in [(bottom + .08, 1.87), (bottom + .85, 2.12)]:
        grate.append(v.B('Welded rack crossbar', (xx, .83, zz), (.034, .87, .038), p['fastener']))
    present(grate, [(0, 38.4), (42.8, 84)])
    hub['rack'] = 1.0
    hub.keyframe_insert('["rack"]', frame=1)
    for f, val in ((frame(28.7), 1.0), (frame(28.7 + SHUTTER_S), 0.0), (frame(34.4) - 1, 0.0), (frame(34.4), 1.0)):
        hub['rack'] = val
        hub.keyframe_insert('["rack"]', frame=f)
    AR._set_interp(hub, '["rack"]', [frame(28.7)], 'SINE', 'EASE_IN_OUT')
    AR._set_interp(hub, '["rack"]', [frame(28.7 + SHUTTER_S), frame(34.4) - 1], 'CONSTANT', 'AUTO')
    bar_axis = Vector((2.14 - 1.85, 0, .91 - .035))
    for o in grate:                                             # the rack lowers into its sill for the hypothesis
        driven_clip(o, bar_axis if o.name.startswith('Inclined') else (0, 0, 1), 'rack')
        AR._stamp(o, frame(28.7), frame(28.7 + SHUTTER_S), 'drain')
    # ---------------------------------------------------------- leaves
    for i in range(12):
        leaf = v.leaf(p, .13 + rand.random() * .095, rand.random() * math.tau)
        leaf.rotation_euler.y = -1.15
        y = .80 + rand.uniform(-.18, .18)
        z = out.z + rand.uniform(-.10, .10)
        keys(leaf, 'location', [(38.35, (1.19, y, z + .44)), (41.2, (2.28, y, z)), (pre(42.8), (2.28, y, z)),
                                (42.8, (1.30, y + .10, z + .58)), (45.9, (1.99, y, z + .34)), (48.2, (1.99, y, z + .34))])
        present([leaf, *leaf.children_recursive], [(38.4, 48)])
    tracer = v.leaf(p, .32, .23)
    keys(tracer, 'location', [(3, (.14, 6.52, -.09)), (7.1, (.03, 6.5, -.09)), (10, (-.49, 6.46, -.09)),
                              (12, (-1.47, 4.1, -.45)), (13.8, (-1.47, 2.0, -.73))])
    present([tracer, *tracer.children_recursive], [(3, 14)])
    # ---------------------------------------------------------- riprap / scour (match cut at 62.6)
    basalt = v.surface('Wet fractured basalt', '333e3a', '858878', 13, .47, .0034, .08)
    for i in range(63):
        x, y = rand.uniform(4.04, 5.20), rand.uniform(.31, 1.16)
        r = rand.uniform(.058, .132)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(x, y, -1.94 + r * .40))
        ob = bpy.context.object
        ob.name = 'Interlocking fractured riprap'
        for vert in ob.data.vertices:
            vert.co *= rand.uniform(.83, 1.14)
        ob.scale = (r, r * rand.uniform(.64, 1.20), r * .67)
        ob.rotation_euler = (rand.random() * .49, rand.random() * .47, rand.random() * 3)
        ob.data.materials.append(basalt)
        present([ob], [(0, 58), (62.6, 84)])
    # overflow foam rides the spill front: every streak starts at the weir when the spill begins
    onset = next((o for o in H['overflow_onsets'] if 48 <= o < 67), 53.2)
    for j in range(12):
        lane = rand.uniform(-.23, .23)
        stroke = v.S('Travelling foam on the overflow', [(0, 0, 0), (.038, .002, -.031), (.089, .009, -.086)],
                     rand.uniform(.004, .009), p['foam'])
        times, scales = [], []
        first = route[0]
        times.append((53.2, (first[0], first[1] + lane, first[2] + .066)))
        scales.append((53.2, (.003, .003, .003)))
        cycle = 0
        while True:
            start = onset + cycle * 2.2 + j * .135
            if start + 5 * .31 > 66.9:
                break
            for k, pt in enumerate(route):
                time = start + k * .31
                times.append((time, (pt[0], pt[1] + lane, pt[2] + .066)))
                scales.append((time, (1, 1, 1) if 0 < k < 5 else (.003, .003, .003)))
            cycle += 1
        keys(stroke, 'location', times)
        keys(stroke, 'scale', scales)
        present([stroke], [(53.2, 67)])
    for j in range(19):
        x = 4.23 + rand.random() * .60
        y = .49 + rand.random() * .48
        pts = [(x, y, -1.855), (x + .072, y + .05, -1.862), (x + .15, y + .066, -1.87), (x + .21, y + .018, -1.877)]
        ob = v.S('Split current around stone', pts, .008, p['foam'])
        present([ob], [(62.6, 67)])
    # free slots in the screen: the flow lines run in from upstream (bevel), air flecks grow in and out
    for j in range(5):
        y = .53 + j * .13
        z = v.INVERT + .17 + j * .035
        pts = [(1.64, y, z + .10), (1.83, y + .012, z + .065), (2.02, y + .021, z + .027), (2.27, .81 + (j - 2) * .031, v.INVERT + .17)]
        ob = v.S('Flow through a free screen slot', pts, .010, p['stream'])
        present([ob], [(43.4, 48)])
        ob.data.bevel_factor_end = 0
        ob.data.keyframe_insert('bevel_factor_end', frame=frame(43.4))
        ob.data.bevel_factor_end = 1
        ob.data.keyframe_insert('bevel_factor_end', frame=frame(43.4) + 12)
        marker = c.sphere('Air fleck through remaining slot', pts[0], (.018, .012, .009), p['foam'])
        base_scale = Vector((.018, .012, .009))
        windows = [(43.4 + j * .18, 44.26 + j * .18), (45.6 + j * .18, 46.46 + j * .18)]
        for t, _ in windows:
            keys(marker, 'location', [(t + k * .28, point) for k, point in enumerate(pts)])
        sc = []
        for t0, t1 in windows:
            f0, f1 = frame(t0), frame(t1)
            for f, s in ((f0, .02), (f0 + 9, 1), (f1 - 9, 1), (f1, .02)):
                sc.append((f, s))
        for f, s in sc:
            marker.scale = base_scale * s
            marker.keyframe_insert('scale', frame=f)
        AR._set_interp(marker, 'scale', [f for f, _ in sc], 'LINEAR', 'AUTO')
        present([marker], windows)
    # ---------------------------------------------------------- scour bowl (hypothesis 58-62.6)
    vs, fs = [], []
    for j in range(16):
        for i in range(24):
            x, y = 3.84 + i * .087, .18 + j * .075
            z = -1.70 - .205 * math.exp(-((x - 4.45) ** 2 / .09 + (y - .80) ** 2 / .065))
            vs.append((x, y, z))
            k = len(vs) - 1
            if i and j:
                fs.append((k - 25, k - 24, k, k - 1))
    scour = c.mesh('Hypothetical local scour', vs, fs, p['soil'])
    scour.shape_key_add(name='Scoured bowl')
    flat = scour.shape_key_add(name='Before impact')
    for vertex in flat.data:
        vertex.co.z = -1.696
    keys(flat, 'value', [(57.9, 1), (58.65, 1), (61.5, 0)])
    present([scour], [(58, 62.6)])
    damp_earth = v.surface('Freshly exposed wet earth', '33271e', '664c32', 26, .54, .0035)
    scour.data.materials.append(damp_earth)
    for poly in scour.data.polygons:
        if poly.center.z < -1.765:
            poly.material_index = 1
    # ---------------------------------------------------------- catchlights: ride the jet, scaled by its flow
    for i in range(18):
        bead = c.sphere('Catchlight in outlet runoff', (0, 0, 0), (.016, .011, .007), p['foam'])
        u = f'fmod(frame*0.016+{i / 18:.4f},1)'
        sv = f'(-0.2+1.35*{u})'
        for j, expr in enumerate((f'{jet_start.x:.4f}+s*{.67 * direction.x:.4f}*{sv}',
                                  f'{jet_start.y:.4f}+s*{.67 * direction.y:.4f}*{sv}',
                                  f'{jet_start.z + .05:.4f}-s*0.56*{sv}*{sv}')):
            drive(bead, 'location', j, expr, s='s_jet')
        env = f'min(1,min({u}/0.12,(1-{u})/0.12))'
        for j, base in enumerate((.016, .011, .007)):
            drive(bead, 'scale', j, f'max(0.00001,{base}*min(s,1)*{env})', s='s_jet')
        bead['q_fx'] = True        # the loop wraps at zero scale inside the pipe bore / under the tailwater
    # ---------------------------------------------------------- rain over the row: intensity from hydro, stops on surfaces
    deps = bpy.context.evaluated_depsgraph_get()
    rain_n = 52
    for i in range(rain_n):
        x, y = rand.uniform(-4.4, 1.2), rand.uniform(6.3, 9.6)
        ok, loc, *_ = scene.ray_cast(deps, Vector((x, y, 12)), Vector((0, 0, -1)), distance=20)
        floor_z = (loc.z if ok else 0.) - .15
        top = 9.0
        span = top - floor_z
        ob = v.S('Rain over the row', [(0, 0, 0), (.011, 0, -.13)], .004, p['stream'])
        ob.location = (x, y, top)
        ph = i * .173
        drive(ob, 'location', 2,
              f'({top}-fmod(frame*0.30+{ph:.3f},{span:.3f}))*({i / rain_n:.4f}<r)+{top + 3}*({i / rain_n:.4f}>=r)', r='rain')
    # ---------------------------------------------------------- downpipe / gutter runoff follows the roof reservoir
    for o in list(scene.objects):
        if o.name.startswith('Runoff from the open shoe'):
            k = 0 if o.name == 'Runoff from the open shoe' else int(o.name.split('.')[-1])
            # v3 creates h = -2..3 in order ('', .001, ...); origin at each house's wet lip
            idx = [-2, -1, 0, 1, 2, 3][k] if k < 6 else 0
            pivot(o, v.WET_LIP + Vector((idx * 4.45, 0, 0)))
            for j in range(3):
                drive(o, 'scale', j, 'max(s,0.0001)', s='s_roof')
            o['q_airborne'] = True      # runoff leaving the downpipe shoe
    # ---------------------------------------------------------- the same rain pulse on the bench (falls in from above)
    cams = shots(scene, v, model_x, model_y)
    for drop, x, y, land, t in pulse:
        surface = -.595 + (.11 if t == 14 else .14) + .005
        cam = cams_at(cams, frame(land - .7))
        z_top = surface + 1.0
        from bpy_extras.object_utils import world_to_camera_view
        while z_top < 12 and world_to_camera_view(scene, cam, Vector((x, y, z_top)))[1] < 1.03:
            z_top += .25
        z_top += .3
        speed = 7.5
        f_land = land * FPS + 1
        f_top = f_land - (z_top - surface) / speed * FPS
        drop.location = (x, y, z_top)
        drop.keyframe_insert('location', frame=f_top)
        drop.location = (x, y, surface)
        drop.keyframe_insert('location', frame=f_land)
        drop.location = (x, y, surface - .08)
        drop.keyframe_insert('location', frame=f_land + 10)
        AR._set_interp(drop, 'location', [f_top, f_land, f_land + 10], 'LINEAR', 'AUTO')
        for f, s in ((f_land, 1), (f_land + 10, .002)):
            drop.scale = Vector((.012, .012, .035)) * s
            drop.keyframe_insert('scale', frame=f)
        AR._set_interp(drop, 'scale', [f_land, f_land + 10], 'LINEAR', 'AUTO')
        drop['q_airborne'] = True
        drop['q_contact_ok'] = True
        present([drop], [(t if t == 14 else 20.3, 27)])
    # ---------------------------------------------------------- hook FX: wraps hidden at the water surface
    for o in scene.objects:
        if o.name.startswith('Shoe impact spray'):
            o['q_fx'] = True        # ballistic droplets born and absorbed at zero scale in the drain surface
        if o.name.startswith('Air caught on the impact crown'):
            o['q_pop_ok'] = True    # flat foam riding the impact ripples: bbox height, not a pop
    bake_python_drivers(scene)
    look_and_props(scene, v, AL, AR)
    scene.camera = cams[0][2]
    scene['v5_engine_map'] = str([(s[0], s[1], s[2], s[9]) for s in SHOT_SPECS])
    scene['v5_exposure_CYCLES'] = 0.40
    scene['v5_exposure_EEVEE'] = 0.44     # measured: EEVEE wides read ~3% darker than Cycles at 0.40
    return scene


def whitewater(v, c, name):
    """Aerated running water for EEVEE and Cycles: streaks slide along the flow (simple-expression drivers on the
    mapping), foam where the noise peaks, partly transmissive so it still reads as water on a phone."""
    mat = c.material(name, '9cc9bd', rough=.10)
    n, link = mat.node_tree.nodes, mat.node_tree.links.new
    bsdf = n['Principled BSDF']
    bsdf.inputs['IOR'].default_value = 1.333
    tc, mp = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeMapping')
    link(tc.outputs['Object'], mp.inputs['Vector'])
    mp.inputs['Scale'].default_value = (1.0, .45, .45)
    for axis, rate in ((1, .06), (2, .09)):
        mp.inputs['Location'].driver_add('default_value', axis).driver.expression = f'frame*{rate}'
    tex = n.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = 7.0
    tex.inputs['Detail'].default_value = 8.0
    link(mp.outputs[0], tex.inputs['Vector'])
    foam = v.ramp(mat, tex.outputs['Fac'], [(.46, 0.), (.60, 1.)])
    link(v.mix(mat, foam, '8fc2b4', 'f2f6f1'), bsdf.inputs['Base Color'])
    link(v.mix(mat, foam, (.6, .6, .6, 1), (.0, .0, .0, 1)), bsdf.inputs['Transmission Weight'])
    link(v.mix(mat, foam, (.06, .06, .06, 1), (.55, .55, .55, 1)), bsdf.inputs['Roughness'])
    return mat


def cams_at(cams, f):
    cam = cams[0][2]
    for f0, _f1, c in cams:
        if f >= f0:
            cam = c
    return cam


MOTION = dict(arc=2.2, push=2.0, rise=1.5, drift=.10)   # multipliers on SHOT_SPECS; drift = aim travel / framed height
# close shots on flat concrete/water read as held at the base rates (lookgate proxy): more arc and aim drift
MOTION_BOOST = {'Mulut paip', 'Mulut paip semula', 'Hujan tadi', 'Mulut tinggi', 'Kembali ke dasar', 'Bukaan tertutup',
                'Kaki saluran', 'Jalur basah'}


def shots(scene, v, model_x, model_y):
    """Hard cuts between eased, never-static cameras. Baked per frame (LINEAR), so ease_curves() cannot
    flatten the shot ends into holds. Returns [(first frame, last frame, camera)]."""
    import math
    from mathutils import Vector
    named = dict(bead=v.BEAD, bead_low=(v.BEAD[0], v.BEAD[1], v.BEAD[2] - .021), low=(3.10, .54, -1.38),
                 toe=(4.42, .83, -1.75), basin=(.20, 1.30, -.56), model=(model_x, model_y, -.37),
                 gauge=(model_x + .60, model_y, -.34))
    out = []
    for (start, end, title, look, view, az, el, move, lens, _eng, arc, rise, push, _ref) in SHOT_SPECS:
        look = Vector(named[look] if isinstance(look, str) else look)
        goal = Vector(named[move] if isinstance(move, str) else (move or look))
        rig = v.Rig(scene)
        rig.cam.name = title
        f0, f1 = frame(start), frame(end - 1 / FPS)
        n = max(1, f1 - f0)
        # lookgate round 1 read 59% held: rates doubled (A/B clip that passed: ~4 deg/s arc, ~7 %/s push) and a
        # lateral aim drift added, so no 1 s window is static. Identical specs keep identical moves.
        boost = title in MOTION_BOOST
        arc_m = arc * MOTION['arc'] * (1.35 if boost else 1.0)
        drift = MOTION['drift'] * (2.6 if boost else 1.0)
        push_m = max(-.38, min(.38, push * MOTION['push']))
        rise_m = rise * MOTION['rise']
        dsign = 1 if arc >= 0 else -1
        a0 = math.radians(az)
        side = Vector((math.cos(a0), math.sin(a0), 0))           # screen-horizontal at the start azimuth
        for f in range(f0, f1 + 1):
            t = (f - f0) / n
            u = .8 * t + .2 * (3 * t * t - 2 * t * t * t)       # gently eased, never at rest (end speed 0.8x mean)
            tgt = look.lerp(goal, u) + side * (dsign * drift * view * (u - .5))
            rig.pose(tuple(tgt), view * (1 + push_m * u), az + arc_m * (u - .5), el + rise_m * (u - .5), tuple(tgt),
                     lens, 6.3 if lens < 55 else 7.1, f)
        for ob in (rig.cam, rig.aim, rig.focus):
            for fc in _fcurves_of(ob):
                for k in fc.keyframe_points:
                    k.interpolation = 'LINEAR'
        rig.cam['q_airborne'] = True
        marker = scene.timeline_markers.new(title, frame=f0)
        marker.camera = rig.cam
        out.append((f0, f1, rig.cam))
    return out


def bake_python_drivers(scene):
    """--disable-autoexec stops every non-simple driver. Bake frame-only Python drivers to per-frame keys."""
    import math
    env = {k: getattr(math, k) for k in dir(math) if not k.startswith('_')}
    env.update(min=min, max=max, abs=abs)
    baked = 0
    for ob in list(scene.objects) + [o.data.shape_keys for o in scene.objects
                                     if o.type == 'MESH' and o.data.shape_keys]:
        ad = getattr(ob, 'animation_data', None)
        if not ad:
            continue
        for fc in list(ad.drivers):
            d = fc.driver
            if d.type != 'SCRIPTED' or d.is_simple_expression or len(d.variables):
                continue
            path, idx, expr = fc.data_path, fc.array_index, d.expression
            ad.drivers.remove(fc)
            vals = [eval(expr, {'__builtins__': {}}, dict(env, frame=f)) for f in range(1, SECONDS * FPS + 2)]
            target = ob
            target.keyframe_insert(path, index=idx, frame=1)
            curve = next(c for c in _fcurves_of(target) if c.data_path == path and c.array_index == idx)
            curve.keyframe_points.clear()
            curve.keyframe_points.add(len(vals))
            co = []
            for i, val in enumerate(vals):
                co += [i + 1, float(val)]
            curve.keyframe_points.foreach_set('co', co)
            curve.keyframe_points.foreach_set('interpolation', [1] * len(vals))   # LINEAR
            curve.update()
            baked += 1
    left = sum(1 for o in scene.objects if o.animation_data for fc in o.animation_data.drivers
               if not fc.driver.is_simple_expression)
    scene['v5_baked_python_drivers'] = baked
    scene['v5_nonsimple_drivers_left'] = left
    print(f'v5: baked {baked} Python drivers; {left} non-simple drivers left', flush=True)


def _fcurves_of(idblock):
    import arrive as AR
    return AR._fcurves(idblock)


# ------------------------------------------------------------------ look: scans, sky, grade, props (from the A/B)
def _lin(hexs):
    h = hexs.lstrip('#')
    cc = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in cc]


def _tint_for(hexs, scan_mean=0.30, cap=1.0):
    return tuple(min(cap, x / scan_mean) for x in _lin(hexs))


def material_map():
    m = {
        'Limewash on cement render': ('painted_plaster_wall', dict(scale=1.0, tint=_tint_for('ded7bb', 0.55), wear=0.25)),
        'Folded zinc • spangle, brushing and rain film': ('metal_plate', dict(scale=1.0, tint=(0.85, 0.88, 0.88), wetness=0.3)),
        'Chalked grey rainwater uPVC': ('weathered_pvc_tank', dict(scale=1.0, tint=_tint_for('b9c0b8', 0.45), wear=0.2)),
        'aerial_asphalt_01': ('asphalt_02', dict(scale=1.0, tint=(0.80, 0.82, 0.85), wetness=0.5)),
        'aerial_grass_rock': ('sparse_grass', dict(scale=1.0)),
        'excavated_soil_wall.001': ('red_laterite_soil_stones', dict(scale=1.0)),
        'excavated_soil_wall.003': ('brown_mud_02', dict(scale=1.0, wetness=0.3)),
        'excavated_soil_wall.004': ('brown_mud_02', dict(scale=0.8, wetness=0.7)),
        # A/B gap: the parent-rock layer read over-scaled at 1.0
        'excavated_soil_wall.002': ('rocks_ground_02', dict(scale=0.35)),
        'excavated_soil_wall': ('dirt_floor', dict(scale=1.0, wetness=0.3)),
    }
    for hx in ('85533f', '89513e', '814d3e', '694a3e'):
        # A/B gap: roof grime blotches were large; lower wear here and 4x finer grime noise below
        m['Oxide clay ' + hx] = ('dirty_concrete', dict(scale=0.6, tint=_tint_for(hx, 0.34), wear=0.2))
    return m


def look_and_props(scene, v, AL, AR):
    import bpy
    from mathutils import Vector
    import probe
    mp = material_map()
    cache = {}
    n_slots = 0
    for o in list(scene.objects):
        if o.type != 'MESH':
            continue
        for i, sl in enumerate(o.material_slots):
            if sl.material is None or sl.material.name not in mp:
                continue
            tex, kw = mp[sl.material.name]
            ws = AL._world_scale(o)
            key = (sl.material.name, tuple(round(x, 3) for x in ws))
            if key not in cache:
                cache[key] = AL.apply_pbr(o, tex, slot=i, name='v5_%s_%s' % (tex, sl.material.name[:18]), **kw)
                if sl.material.name.startswith('Oxide clay'):
                    for nd in cache[key].node_tree.nodes:
                        if nd.bl_idname == 'ShaderNodeTexNoise':
                            nd.inputs['Scale'].default_value = 12.0
            if sl.link == 'OBJECT':
                sl.material = cache[key]
            else:
                o.data.materials[i] = cache[key]
            n_slots += 1
    print(f'v5: apply_pbr on {n_slots} slots, {len(cache)} materials', flush=True)
    # sky: overcast HDRI lights the scene; the builder's partly-cloudy sky stays what the camera sees
    AL.set_hdri('overcast_soil', strength=0.35, rotation_deg=110.0, background_strength=0.6, scene=scene)
    nt = scene.world.node_tree
    mix = next((nd for nd in nt.nodes if nd.bl_idname == 'ShaderNodeMixShader'), None)
    sky = next((r / 'hdri' / 'kloofendal_48d_partly_cloudy_2k.hdr' for r in v.C.ASSET_ROOTS
                if (r / 'hdri' / 'kloofendal_48d_partly_cloudy_2k.hdr').is_file()), None)
    if sky is not None and mix is not None and mix.inputs[2].is_linked:
        cam_bg = mix.inputs[2].links[0].from_node
        env = nt.nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(str(sky), check_existing=True)
        mpn = nt.nodes.new('ShaderNodeMapping')
        mpn.inputs['Rotation'].default_value.z = 1.88
        nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'], mpn.inputs[0])
        nt.links.new(mpn.outputs[0], env.inputs[0])
        nt.links.new(env.outputs['Color'], cam_bg.inputs['Color'])
    for ob in scene.objects:
        if ob.type == 'LIGHT' and ob.name.startswith('Cool bounce into the cut'):
            ob.data.energy *= 0.25
    vs = scene.view_settings
    vs.view_transform = 'AgX'
    vs.look = 'AgX - High Contrast'
    vs.exposure = 0.4
    for nm in ('Detained water with suspended silt', 'Shallow silted channel', 'Moving rainwater • entrained air',
               'Clear rain • lensing at the lap'):
        m = bpy.data.materials.get(nm)
        if m is not None and hasattr(m, 'use_raytrace_refraction'):
            m.use_raytrace_refraction = True          # EEVEE wides: water refracts instead of rendering clear
    # props (1k glTF): porch and verge. v5: the aircon (A/B clipped Window sill.002, then a door at x .55) now sits
    # under the window, scaled to a 1 m unit
    props = [('plastic_monobloc_chair_01', -2.25, 8.2, 200.0, 1.0),
             ('exterior_aircon_unit', -1.62, 8.95, 0.0, 0.55),   # 1 m unit under the window sill (z top < sill .84)
             ('potted_plant_02', 2.2, 8.9, 15.0, 1.0),
             ('wooden_bucket_01', 0.62, 7.62, 30.0, 1.0),
             ('boulder_01', -3.75, 1.35, 35.0, 0.55)]
    deps = bpy.context.evaluated_depsgraph_get()
    roots, ground = [], {}
    for mid, x, y, yaw, sc in props:
        ok, loc, _n, _o, _d = probe._ray(scene, deps, Vector((x, y, 1.6)), Vector((0, 0, -1)), 12.0)
        z = loc.z if ok else 0.0
        r = AL.append_model(mid, location=(x, y, z), rotation=(0, 0, yaw), scale=sc, name='v5_prop_' + mid)
        roots.append(r)
        ground[r.name] = z
    AR._sync(scene)
    deps = bpy.context.evaluated_depsgraph_get()
    for r in roots:
        lo, hi = AR.world_bbox(r, scene, deps)
        r.location.z += ground[r.name] - lo.z
    AR._sync(scene)


if __name__ == '__main__':
    if 'bpy' not in sys.modules:
        folder = working_dir(SCRIPT, '--preview' in sys.argv)
        folder.mkdir(parents=True, exist_ok=True)
        guard = folder / 'sources-v5.sha256'
        digest = extended_digest(SCRIPT)
        if not guard.is_file() or guard.read_text() != digest:
            for stale in ('timeline.blend', 'sources.sha256'):
                (folder / stale).unlink(missing_ok=True)
            guard.write_text(digest)
    R.launch(SCRIPT, build, SECONDS)
