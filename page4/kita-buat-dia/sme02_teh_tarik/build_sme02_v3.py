"""Kita Buat Dia SME-02 v3: "Teh tarik kipas siling" (Bar the Builder v3, kedai kopi, 83 s).

Render CLI (same chain as the SME-01 v5 builder):

    python build_sme02_v3.py [--preview] [--cpu] [--until N]      # prepare if stale, then render frames
    python build_sme02_v3.py --prepare-only [--preview]            # write out_v3/<mode>/timeline.blend only

Frames: out_v3/{preview,full}/frames/f_####.png. Stills: stills_sme02_v3.py on the prepared timeline.

Scene: one fictional Malaysian kedai kopi on a Saturday morning. A three-blade ceiling fan turns a spool on its
lower hub; a round cord drives a crank pulley on a small steel frame hung from the ceiling BESIDE the fan (never
inside the blade sweep); the crank's connecting rod rocks a beam; the beam's left end carries the top mug, which
tilts and pours into the bottom mug. Bar v3 (standing, apron) does every action with IK arms and stepping legs,
and only after the regulator is at 0 and the blades have stopped. A pakcik reads the paper at the next table.

One source of truth for motion: FanSim (dial -> speed -> fan angle, phase-controlled stops so the rig always rests
with the top mug low and not pouring) -> crank angle -> beam angle (solved from the rod length) -> mug matrices ->
pour flow -> ballistic stream, landing, droplets, puddles, foam, cutaway bubbles. Everything is baked to per-frame
keys (no drivers, no hide_render toggles: things arrive by being carried, poured, grown or swung into place).
"""
from pathlib import Path
import hashlib
import math
import os
import random
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(ROOT / 'pipeline' / 'quality'), str(ROOT / 'pipeline' / 'cutaway')]
import reel_v4_render as R
from reel_v4_render import FPS, frame

SECONDS = 83
OUT = 'out_v3'
EEVEE_SAMPLES = 16
CYCLES_SAMPLES = 64
# Per-beat engine (seconds). Cycles OptiX 64 spp + OIDN for the hook, the pour/test lines and close-ups;
# EEVEE 16 spp for the wides. Switches sit inside camera moves.
ENGINE_MAP = [(0.0, 3.4, 'CYCLES'), (3.4, 13.6, 'EEVEE'), (13.6, 39.9, 'CYCLES'), (39.9, 41.2, 'EEVEE'),
              (41.2, 44.5, 'CYCLES'), (44.5, 49.4, 'EEVEE'), (49.4, 71.6, 'CYCLES'), (71.6, 76.8, 'EEVEE'),
              (76.8, 83.01, 'CYCLES')]


def engine_at_t(t):
    for a, b, e in ENGINE_MAP:
        if a <= t < b:
            return e
    return ENGINE_MAP[-1][2]


def engine_at(n):
    return engine_at_t((n - 1) / FPS)
EEVEE_EXPOSURE_OFFSET = 0.0
BLENDER_WIN = Path(r"C:\Program Files\Blender Foundation\Blender 5.3")
DEPS = [Path(__file__).resolve(), Path(R.__file__).resolve(), ROOT / 'page4/character_bar/build_bar_v3.py',
        HERE / 'production/SKRIP-BM-v1.md', ROOT / 'pipeline/cutaway/cutlib.py'] + [
    ROOT / 'pipeline/quality' / n for n in ('arrive.py', 'assetlib.py', 'library.json')]
LIBRARY_IDS = ['kiara_1_dawn', 'floor_tiles_06', 'interior_tiles', 'painted_plaster_wall', 'white_plaster_02',
               'marble_01', 'metal_plate', 'painted_metal_shutter', 'wood_planks', 'beige_wall_001',
               'plastic_monobloc_chair_01', 'pot_enamel_01', 'potted_plant_01', 'potted_plant_02', 'wooden_crate_01']


# ------------------------------------------------------------------ render CLI patches (no shared file edited)
def _working_dir(script, preview):
    return script.parent / OUT / ('preview' if preview else 'full')


def _source_digest(script):
    return hashlib.sha256(b''.join(p.read_bytes() for p in DEPS if p.is_file())).hexdigest()


def _devices(scene, cpu):
    """OptiX, then CUDA, then Metal + CPU, else CPU (Cycles only; EEVEE uses the GPU directly)."""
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


_orig_configure = R.configure


def _configure(scene, preview, cpu, engine='EEVEE'):
    _orig_configure(scene, preview, cpu)
    scene.cycles.texture_limit_render = '512' if preview else '2048'
    scene.render.use_persistent_data = False
    if engine == 'CYCLES':
        scene.render.engine = 'CYCLES'
        scene.cycles.samples = 1 if preview else CYCLES_SAMPLES
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = .18 if preview else .025
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
        if hasattr(scene.cycles, 'denoising_use_gpu'):
            scene.cycles.denoising_use_gpu = not preview
        scene.cycles.max_bounces, scene.cycles.transmission_bounces = 8, 8
        scene.cycles.glossy_bounces = 4
        scene.render.use_motion_blur = not preview
        scene.render.motion_blur_shutter = .32
        scene.view_settings.exposure = scene.get('q_exposure', scene.view_settings.exposure)
        return
    import assetlib as AL
    AL.use_eevee(scene, samples=4 if preview else EEVEE_SAMPLES)
    ee = scene.eevee
    for attr, val in (('use_raytracing', True), ('use_shadows', True), ('use_gtao', True),
                      ('shadow_ray_count', 2), ('shadow_step_count', 8), ('use_volumetric_shadows', False),
                      ('use_fast_gi', True)):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except Exception:
                pass
    if hasattr(ee, 'ray_tracing_options'):
        ee.ray_tracing_options.resolution_scale = '2' if preview else '1'
    scene.render.use_motion_blur = not preview
    scene.render.motion_blur_shutter = .32
    scene.view_settings.exposure = scene.get('q_exposure', scene.view_settings.exposure) + EEVEE_EXPOSURE_OFFSET


def _worker(script, build, seconds, argv):
    import argparse
    import bpy
    ap = argparse.ArgumentParser()
    for flag in ('--preview', '--prepare', '--cpu', '--head-check'):
        ap.add_argument(flag, action='store_true')
    ap.add_argument('--range', nargs=2, type=int)
    a = ap.parse_args(argv)
    folder = R.working_dir(script, a.preview)
    folder.mkdir(parents=True, exist_ok=True)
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
        raise SystemExit('Launch this script with python for preparation, resume and device recovery.')
    if (folder / 'sources.sha256').read_text() != R.source_digest(script):
        raise RuntimeError('Scene sources changed. Restart this build to prepare its new timeline.')
    scene = bpy.context.scene
    step = R.PREVIEW_STEP if a.preview else 1
    segments = []
    for n in range(a.range[0], a.range[1] + 1, step):
        e = engine_at(n)
        if segments and segments[-1][2] == e:
            segments[-1][1] = n
        else:
            segments.append([n, n, e])
    for lo, hi, e in segments:
        _configure(scene, a.preview, a.cpu, e)
        scene.frame_start, scene.frame_end, scene.frame_step = lo, hi, step
        scene.render.filepath = str(folder / 'frames' / 'f_')
        print(f'ENGINE {e} frames {lo}..{hi}', flush=True)
        if 'FINISHED' not in bpy.ops.render.render(animation=True):
            raise RuntimeError('Blender interrupted the frame range')


def _launch(script, build, seconds):
    """v3: R.launch with one change: a Blender batch never crosses an ENGINE_MAP switch, so every engine
    segment renders in a fresh Blender process (EEVEE and Cycles never share a process)."""
    if 'bpy' in sys.modules:
        R.worker(script, build, seconds, sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
        return
    import argparse
    import shutil
    import subprocess
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--cpu', action='store_true', help='Force CPU for the master')
    ap.add_argument('--until', type=int, help='Stop at this native frame, inclusive')
    a = ap.parse_args()
    if a.until is not None and not 1 <= a.until <= seconds * FPS:
        ap.error('--until is outside this reel')
    folder = R.working_dir(script, a.preview)
    frames = folder / 'frames'
    frames.mkdir(parents=True, exist_ok=True)
    blender = shutil.which('blender') or (str(BLENDER_WIN / 'blender.exe') if os.name == 'nt' else
                                          '/Applications/Blender.app/Contents/MacOS/Blender')
    flags = [blender, '-b', '--factory-startup', '--disable-autoexec'] + (['-t', '5'] if a.preview else [])
    tool = ['--python-exit-code', '1', '-P', str(script), '--', *(['--preview'] if a.preview else [])]
    cache, signature = folder / 'timeline.blend', folder / 'sources.sha256'
    digest = R.source_digest(script)
    if not cache.is_file() or not signature.is_file() or signature.read_text() != digest:
        subprocess.run([*flags, *tool, '--prepare'], check=True)
        for old in frames.glob('f_*.png'):
            old.unlink()
        signature.write_text(digest)
    size = R.PREVIEW_SIZE if a.preview else R.MASTER_SIZE
    step = R.PREVIEW_STEP if a.preview else 1
    numbers = range(1, (a.until or seconds * FPS) + 1, step)
    path = lambda n: frames / f'f_{n:04}.png'
    missing = [n for n in numbers if not R.png_ok(path(n), size)]

    def render(lo, hi, cpu):
        print(f'BATCH {lo}..{hi} {engine_at(lo)} (fresh Blender process)', flush=True)
        return subprocess.run([*flags, str(cache), *tool, '--range', str(lo), str(hi), *(['--cpu'] if cpu else [])]).returncode
    while missing:
        start = last = missing[0]
        for n in missing[1:]:
            if n != last + step or n - start >= 144 or engine_at(n) != engine_at(start):
                break
            last = n
        code = render(start, last, a.cpu)
        failed = [n for n in range(start, last + 1, step) if not R.png_ok(path(n), size)]
        if failed:
            print(f'Batch {start}..{last} returned {code}. Recovering {len(failed)} frame(s) on CPU.', flush=True)
            for n in failed:
                rc = render(n, n, True)
                if not R.png_ok(path(n), size):
                    raise RuntimeError(f'CPU retry failed at frame {n} (exit {rc})')
        missing = [n for n in missing if n > last]
    print(f'{len(numbers)} frames verified in {frames}', flush=True)


R.working_dir = _working_dir
R.devices = _devices
R.configure = _configure
R.worker = _worker
R.source_digest = _source_digest


# ================================================================== small maths
def smooth(u):
    u = min(1., max(0., u))
    return u * u * (3 - 2 * u)


def smoother(u):
    u = min(1., max(0., u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def lerp(a, b, u):
    return a + (b - a) * u


def times():
    return [(f, (f - 1) / FPS) for f in range(1, SECONDS * FPS + 1)]


# ================================================================== the rig: dimensions (metres, Z up, camera at -Y)
CEIL = 3.20
BLADE_Z, BLADE_R = 2.72, .62
SPOOL_Z, SPOOL_R = 2.55, .06
PUL_C = (1.555, -.10, 2.20)          # crank pulley centre (axle along Y)
PUL_R = .10
RATIO = SPOOL_R / PUL_R              # crank revs per fan rev
CRANK_R = .065
PIV = (1.45, 0., 1.75)               # beam pivot
ARM_R = .10                          # beam's short (rod) arm
ROD_L = math.hypot(PUL_C[0] - (PIV[0] + ARM_R), PUL_C[2] - PIV[2])
L_SHORT, L_LONG = .26, .40
TILT_OFF = math.radians(62)
MY = -.09                            # mug plane (in front of the hanger tubes)
MUG_R, MUG_H, MUG_IN = .041, .092, .0382
LIQ_BASE = .0055
G = 9.81
SPEEDS = {0: 0., 1: .55, 2: .75, 3: 1.05, 4: 1.3, 5: 1.6}   # fan rev/s per regulator notch
TABLE_RIG = (1.25, -.12)
TABLE_PK = (.08, .30)
TABLE_TOP = .76
TABLE_RAD = .38
REG_POS = (1.785, .50, 1.36)          # regulator plate face on the column (faces -X)
BAR_HOME = (1.30, .43, 0.)
BAR_COUNTER = (2.30, .90, math.pi)
BAR_WAY = (1.62, .88, 1.25)
BAR_SERVE = (.86, .50, math.radians(-58))
PAKCIK_AT = (.03, .93)


def beam_angle(theta_c):
    """Crank angle (rad) -> beam angle phi (rad, left end up when positive), solved from the rod length."""
    px = PUL_C[0] + CRANK_R * math.cos(theta_c)
    pz = PUL_C[2] + CRANK_R * math.sin(theta_c)

    def f(phi):
        ex = PIV[0] + ARM_R * math.cos(phi)
        ez = PIV[2] - ARM_R * math.sin(phi)
        return math.hypot(px - ex, pz - ez) - ROD_L
    lo, hi = -1.3, 1.3
    for _ in range(50):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


PHI_MAX = max(beam_angle(a * math.tau / 360) for a in range(360))
PHI_MIN = min(beam_angle(a * math.tau / 360) for a in range(360))
THETA_REST = min(range(720), key=lambda a: beam_angle(a * math.tau / 720)) * math.tau / 720 + .35
THETA_POUR = max(range(720), key=lambda a: beam_angle(a * math.tau / 720)) * math.tau / 720
POUR_START = math.radians(46)        # v3: top mug tilt at which tea leaves the lip (pours ~60 % of each crank cycle)


def pour_flow(phi):
    tau = phi + TILT_OFF
    return smooth((tau - POUR_START) / math.radians(12))


# ================================================================== fan: dial -> speed -> angle (rev)
class FanSim:
    """Piecewise fan angle in revolutions. stop() eases to rest at a crank phase where the top mug is low."""

    def __init__(self, theta0, omega0):
        self.segs = [(0., 'const', theta0, omega0, 0., 0.)]

    def _eval(self, seg, t):
        t0, kind, th0, w0, D, w1 = seg
        tau = max(0., t - t0)
        if kind == 'const':
            return th0 + w0 * tau, w0
        if kind == 'stop':
            if tau >= D:
                return th0 + w0 * D / 2, 0.
            return th0 + w0 * tau - w0 * tau * tau / (2 * D), w0 * (1 - tau / D)
        if kind == 'ramp':
            if tau >= D:
                return th0 + w0 * D + (w1 - w0) * D * .5 + w1 * (tau - D), w1
            u = tau / D
            return th0 + w0 * tau + (w1 - w0) * D * (u ** 3 - .5 * u ** 4), w0 + (w1 - w0) * smooth(u)

    def at(self, t):
        seg = self.segs[0]
        for s in self.segs:
            if s[0] <= t:
                seg = s
        return self._eval(seg, t)

    def stop_duration(self, t, crank0, min_travel=.75):
        th0, w0 = self.at(t)
        if w0 <= 1e-6:
            return th0, w0, 0.
        d = w0 * min_travel                  # fixed 1.5 s coast; the phase lock lands the rest phase
        return th0, w0, 2 * d / w0

    def stop(self, t, crank0, window=.35, lo=None):
        """Stop near t: the command moves within the window to the time whose coast is shortest."""
        best = None
        k = -window if lo is None else lo
        while k <= window + 1e-9:
            th0, w0, D = self.stop_duration(t + k, crank0)
            if best is None or D + abs(k) * .5 < best[0]:
                best = (D + abs(k) * .5, t + k, th0, w0, D)
            k += .05
        _s, tc, th0, w0, D = best
        self.segs.append((tc, 'stop', th0, w0, D, 0.))
        return tc, tc + D

    def start(self, t, omega, D=.8):
        th0, w0 = self.at(t)
        self.segs.append((t, 'ramp', th0, w0, D, omega))


# ================================================================== plan: one table of story events
class Track:
    """Keys (t, spec) blended with smoothstep; spec is 'rest', a point, or a callable(t) -> point."""

    def __init__(self, rest):
        self.rest = rest
        self.keys = [(-1., 'rest')]

    def add(self, t, spec):
        self.keys.append((t, spec))

    def _val(self, spec, t):
        if isinstance(spec, str):
            return self.rest(t)
        if callable(spec):
            return spec(t)
        return spec

    def at(self, t):
        from mathutils import Vector
        ks = sorted(self.keys, key=lambda k: k[0])
        prev = ks[0]
        nxt = None
        for k in ks:
            if k[0] <= t:
                prev = k
            else:
                nxt = k
                break
        a = Vector(self._val(prev[1], t))
        if nxt is None or prev[1] is nxt[1]:
            return a
        u = smooth((t - prev[0]) / max(1e-6, nxt[0] - prev[0]))
        return a.lerp(Vector(self._val(nxt[1], t)), u)


POUR_TIMES = [1.5, 17.0, 22.0, 29.0, 37.0, 47.0, 50.0, 82.0]   # v3: + 50 s (notch-1 retest)


def plan():
    """Story timing from SKRIP-BM-v1.md. Returns the event dict used by the build."""
    P = {}
    # top mug pouring at t = 1.5 s for the hook: choose the crank phase
    crank0 = 0.
    w3 = SPEEDS[3]
    target = -math.pi / 2 + .25
    crank0 = target - (w3 * 1.5) * RATIO * math.tau
    fan = FanSim(0., w3)
    dials = [(0., 3)]
    acts = {}

    def stop(t, key, lo=None):
        t, done = fan.stop(t, crank0, lo=lo)
        dials.append((t, 0))
        acts[key + '_off'] = t
        acts[key + '_still'] = done
        return done

    def start(t, notch, key):
        dials.append((t, notch))
        fan.start(t, SPEEDS[notch])
        acts[key + '_on'] = t

    # b3 14-25: miss, stop, lengthen the cord, restart, pendulum
    done = stop(17.45, 'e1', lo=0.)
    a = max(18.9, done + .15)
    acts['retie'] = a                         # tie a+.1..a+.7, mug a+.5..a+1.3
    start(a + 1.95, 3, 'e1')
    # b4 25-33: stop, swing the steel arm down, clamp the mug, drop the cord
    done = stop(24.0, 'e2', lo=-.2)
    a = max(25.2, done + .15)
    acts['clamp'] = a                         # a .. a+2.3
    start(min(28.1, a + 2.35) if a + 2.3 <= 28.1 else a + 2.35, 3, 'e2')
    # b5 33-43: flat tea, cutaway (35-39.6), stop, extend the beam, restart -> foam
    acts['cut_in'], acts['cut_out'] = 34.75, 39.9
    done = stop(39.0, 'e3')
    a = max(40.05, done + .15)
    acts['extend'] = a                        # a .. a+1.5
    start(a + 2.4, 3, 'e3')
    # b6 43-52: splashes reach the newspaper; off, wait for the blades, notch 1
    acts['splash0'] = acts['e3_on'] + 1.0
    done = stop(max(47.15, acts['splash0'] + 1.6), 'e4', lo=0., )
    a = max(48.6, done + .4)
    start(a, 1, 'e4')
    # b7 52-61: hot handle, steam, jerk; rubber hose sleeve; hold
    done = stop(51.9, 'e5', lo=-.3)
    a = max(53.9, done + .15)
    acts['handle'] = a                        # reach a, touch a+.65, jerk a+.9
    acts['sleeve'] = a + 2.25                 # pick, slide on (1.6 s)
    acts['hold'] = a + 4.55                   # hold until hold+1.7
    start(max(61.15, acts['hold'] + 2.0), 1, 'e5')
    # b8 61-70: clink and hairline crack, stop, rubber stop on the beam end, restart
    acts['crack_from'] = 61.5
    done = stop(64.3, 'e6', lo=-.8)
    a = max(65.9, done + .15)
    acts['stopper'] = a                       # a .. a+1.3
    start(a + 1.45, 1, 'e6')
    # b9 70-77: stop, serve the frothy mug to the pakcik, fit the spare mug
    done = stop(max(70.2, acts['e6_on'] + 1.8), 'e7', lo=0.)
    a = max(71.3, done + .15)
    acts['serve'] = a                         # reach a, lift a+.4 .. place a+3.0
    acts['spare'] = a + 4.9                   # pick spare .. clamp (1.5 s)
    start(max(79.35, acts['spare'] + 2.0), 1, 'e7')
    # b10 77-80: pakcik
    acts['pk_lower'] = acts['serve'] + 3.4
    acts['pk_look'] = 77.0
    acts['pk_fingers'] = 77.9
    acts['walk_in'] = 3.2
    acts['walk_out'] = max(80.0, acts['e7_on'] + .55)

    # Phase lock: the crank runs a touch fast or slow between marks so the top mug is mid-pour at every review
    # line, and is exactly back on its resting phase whenever the fan has coasted to a stop.
    def base(t):
        return crank0 + fan.at(t)[0] * RATIO * math.tau
    cons = [(0., 'rest')] + [(t, 'pour') for t in POUR_TIMES]
    cons += [(v, 'rest') for k, v in acts.items() if k.endswith('_still')]
    cons.sort()
    pts = []
    prev = 0.
    for t, kind in cons:
        if t == 0.:
            want = 0.
        else:
            want = (THETA_POUR if kind == 'pour' else THETA_REST) - base(t)
        k = round((prev - want) / math.tau)
        d = want + k * math.tau
        pts.append((t, fan.at(t)[0], d))
        prev = d

    def delta(t):
        w = fan.at(t)[0]
        if t <= pts[0][0]:
            return pts[0][2]
        for (t0, w0, d0), (t1, w1, d1) in zip(pts, pts[1:]):
            if t0 <= t <= t1:
                if w1 - w0 < 1e-6:
                    return d0
                return d0 + (d1 - d0) * min(1., max(0., (w - w0) / (w1 - w0)))
        return pts[-1][2]
    P.update(fan=fan, crank0=crank0, dials=dials, acts=acts, delta=delta, phase_pts=pts)
    return P


# ================================================================== Blender helpers
def build():
    import bpy
    import bmesh
    from mathutils import Vector as V, Matrix, Quaternion, Euler
    from mathutils.kdtree import KDTree
    import assetlib as AL
    import arrive
    import cutlib as C
    tau = math.tau
    rng = random.Random(202)
    scene_holder = {}

    # ------------------------------------------------------------ Bar v3 must be built first (its script clears the scene)
    def load_bar():
        import ast
        path = ROOT / 'page4/character_bar/build_bar_v3.py'
        tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
        end = next(i for i, n in enumerate(tree.body) if isinstance(n, ast.FunctionDef) and n.name == 'workshop')
        tree.body = [n for n in tree.body[:end] if ast.unparse(n) != 'OUT.mkdir(exist_ok=True)']
        env = {'__file__': str(path), '__name__': 'bar_v3_model'}
        exec(compile(tree, str(path), 'exec'), env)
        return env

    env = load_bar()
    scene = bpy.context.scene
    scene.name = 'SME02 kedai kopi'
    rig, body = env['rig'], env['body']
    for o in list(scene.objects):
        if o.name.startswith(('Yellow folding rule', 'Millimetre graduations', 'Scale numeral', 'Ruler pivot', 'Icosphere')):
            bpy.data.objects.remove(o, do_unlink=True)
    rig.name, body.name = 'Bar v3 rig', 'Bar v3 body'
    print('SME02: Bar v3 built', flush=True)

    def apply_mod(o, name):
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
            bpy.ops.object.modifier_apply(modifier=name)

    # Bar's approved pose becomes the rest pose; clothes are skinned to it so the arms, spine, head and legs can act.
    skinned = [o for o in scene.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for o in skinned:
        apply_mod(o, next(m for m in o.modifiers if m.type == 'ARMATURE').name)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    with bpy.context.temp_override(object=rig, active_object=rig, selected_objects=[rig]):
        bpy.ops.object.mode_set(mode='POSE')
        bpy.ops.pose.armature_apply(selected=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    dg = bpy.context.evaluated_depsgraph_get()
    for o in list(scene.objects):
        if o.type in ('CURVE', 'FONT') and o.parent is None:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            n = bpy.data.objects.new(o.name, me)
            scene.collection.objects.link(n)
            n.matrix_world = o.matrix_world.copy()
            bpy.data.objects.remove(o, do_unlink=True)
    deform = {b.name for b in rig.data.bones if b.use_deform}
    arm_bones = {b.name for b in rig.data.bones if any(k in b.name for k in
                 ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))}
    gnames = {g.index: g.name for g in body.vertex_groups}
    kd = KDTree(len(body.data.vertices))
    for v in body.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()
    bw = [{gnames[g.group]: g.weight for g in v.groups if gnames[g.group] in deform and g.weight > .01}
          for v in body.data.vertices]
    sleeves = ('Work shirt', 'Double roll')
    for o in list(scene.objects):
        if o.type != 'MESH' or o in skinned:
            continue
        o.vertex_groups.clear()
        if o.name.startswith('Trimmed beard'):
            g = o.vertex_groups.new(name='Head')
            g.add(list(range(len(o.data.vertices))), 1., 'REPLACE')
        else:
            allow_arm = o.name.startswith(sleeves)
            mw = o.matrix_world
            groups = {}
            for v in o.data.vertices:
                acc = {}
                for co, idx, d in kd.find_n(mw @ v.co, 5):
                    w = 1 / (d + .004) ** 2
                    for k, x in bw[idx].items():
                        if not allow_arm and k in arm_bones:
                            k = 'spine_03' if 'upperarm' in k or 'clavicle' in k else 'spine_02'
                        acc[k] = acc.get(k, 0.) + x * w
                s = sum(acc.values()) or 1.
                for k, x in acc.items():
                    if x / s < .02:
                        continue
                    if k not in groups:
                        groups[k] = o.vertex_groups.new(name=k)
                    groups[k].add([v.index], x / s, 'REPLACE')
        o.parent = rig
        o.matrix_parent_inverse = Matrix.Identity(4)
        m = o.modifiers.new('Bar v3 skin', 'ARMATURE')
        m.object = rig
        with bpy.context.temp_override(object=o, active_object=o):
            bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
    for o in skinned:
        m = o.modifiers.new('Bar v3 skin', 'ARMATURE')
        m.object = rig
    bar_parts = [o for o in scene.objects if o.parent == rig]
    for o in bar_parts:
        o.name = 'Bar · ' + o.name
    # skin tone matched to the SME-01 v5 face tone
    skin = body.data.materials[0]
    try:
        snt = skin.node_tree
        tinted, trim = snt.nodes['Mix (Legacy)'], snt.nodes['Mix (Legacy).001']
        tone = snt.nodes.new('ShaderNodeMixRGB')
        tone.inputs['Fac'].default_value = .85
        tone.inputs['Color2'].default_value = (.22, .105, .062, 1.)
        snt.links.new(tinted.outputs['Color'], tone.inputs['Color1'])
        snt.links.new(tone.outputs['Color'], trim.inputs['Color1'])
        snt.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .30
    except KeyError:
        print('SME02: Bar skin nodes differ; tone unchanged', flush=True)
    bpy.context.view_layer.update()
    PB = rig.pose.bones
    BAR_REST = {n: PB[n].head.copy() for n in ('hand_r', 'hand_l', 'upperarm_r', 'upperarm_l', 'foot_l', 'foot_r',
                                               'Head', 'spine_01', 'pelvis')}
    BAR_ML = {n: PB[n].matrix.copy() for n in ('spine_01', 'spine_02', 'Head', 'neck_01')}
    print('SME02: Bar rebound to his approved pose,', len(bar_parts), 'parts', flush=True)

    # ------------------------------------------------------------ materials
    def mat(name, hexc, rough=.5, metal=0., b=None, scale=5, grain=.02):
        m = C.material(name, hexc, b, scale=scale, grain=grain, rough=rough, metal=metal)
        return m

    def principled(m):
        return m.node_tree.nodes.get('Principled BSDF')

    def tint(hexs, mean=.30):
        h = hexs.lstrip('#')
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        lin = [((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c]
        return tuple(min(1.6, x / mean) for x in lin)

    pbr_cache = {}

    def scan(obj, tex, **kw):
        key = (tex, tuple(sorted((k, str(x)) for k, x in kw.items())))
        if key in pbr_cache:
            obj.data.materials.clear()
            obj.data.materials.append(pbr_cache[key])
            return pbr_cache[key]
        try:
            m = AL.apply_pbr(obj, tex, name=f'SME02 {tex}', **kw)
        except Exception as exc:
            print('SME02: PBR missing', tex, exc, flush=True)
            return None
        pbr_cache[key] = m
        return m

    tea = mat('Milky teh tarik', '9c6b3c', rough=.09)
    principled(tea).inputs['Subsurface Weight'].default_value = .25
    principled(tea).inputs['Subsurface Radius'].default_value = (.02, .012, .006)
    principled(tea).inputs['Coat Weight'].default_value = .8
    principled(tea).inputs['Coat Roughness'].default_value = .04
    principled(tea).inputs['Specular IOR Level'].default_value = .7
    tea_cut = mat('Teh tarik section', '8e6034', rough=.35)
    # v3: the falling stream, warm translucent amber-brown that reads against the cream wall in both engines
    tea_stream = mat('Teh tarik stream', '7a3f14', rough=.06)
    tsb = principled(tea_stream)
    tsb.inputs['Subsurface Weight'].default_value = .3
    tsb.inputs['Subsurface Radius'].default_value = (.03, .016, .006)
    tsb.inputs['Transmission Weight'].default_value = .22
    tsb.inputs['IOR'].default_value = 1.34
    tsb.inputs['Coat Weight'].default_value = .9
    tsb.inputs['Coat Roughness'].default_value = .03
    tsb.inputs['Emission Color'].default_value = (.80, .36, .10, 1.)
    tsb.inputs['Emission Strength'].default_value = .12
    rig_paint = mat('Kopitiam green enamel', '1d5a43', rough=.33, metal=.15, b='174a37', scale=30, grain=.004)
    foam = mat('Teh tarik foam', 'dcc39a', rough=.75, b='c9a676', scale=180, grain=.0015)
    enamel = mat('White enamel', 'f1eee6', rough=.18, b='e4ddcf', scale=40, grain=.002)
    rim_blue = mat('Blue enamel rim', '1f3f7a', rough=.22)
    steel = mat('Zinc-plated steel', '9aa0a3', rough=.36, metal=.85, b='7d8386', scale=30, grain=.004)
    dark_steel = mat('Black painted steel', '24272a', rough=.45, metal=.3, b='3a3d40', scale=25)
    rubber = mat('Black rubber', '161616', rough=.75)
    hose = mat('Red rubber hose', '9c2a1f', rough=.6, b='7d2018', scale=60, grain=.003)
    cord_m = mat('Cotton cord', 'd9cfb8', rough=.9, b='bfb39a', scale=300, grain=.001)
    fan_white = mat('Fan enamel', 'ece8df', rough=.32, b='dcd6ca', scale=12)
    brass = mat('Aged brass', 'b79a5b', rough=.35, metal=.8)
    bakelite = mat('Cream bakelite', 'e6dcc3', rough=.3)
    black_print = mat('Black print', '1b1b1b', rough=.6)
    crack_m = mat('Hairline crack', '1a110b', rough=.8)
    wood_dark = mat('Bentwood stain', '3a2318', rough=.38, b='532f1f', scale=8)
    iron = mat('Cast iron', '1d1d1d', rough=.55, metal=.5, b='2c2c2c', scale=20)
    glass_m = mat('Jar glass', 'ffffff', rough=.04)
    bs = principled(glass_m)
    bs.inputs['Transmission Weight'].default_value = 1.
    bs.inputs['IOR'].default_value = 1.45
    glass_m.surface_render_method = 'DITHERED'
    if hasattr(glass_m, 'use_raytrace_refraction'):
        glass_m.use_raytrace_refraction = True

    # cutaway section: world-space clip (keyed Y) with the cut faces shown in a section colour
    clip_ng = bpy.data.node_groups.new('SME02 section clip', 'ShaderNodeTree')
    clip_ng.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader')
    clip_ng.interface.new_socket('Cut colour', in_out='INPUT', socket_type='NodeSocketColor')
    clip_ng.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    gn = clip_ng.nodes
    gi, go = gn.new('NodeGroupInput'), gn.new('NodeGroupOutput')
    geo = gn.new('ShaderNodeNewGeometry')
    sep = gn.new('ShaderNodeSeparateXYZ')
    cutv = gn.new('ShaderNodeValue')
    cutv.name = 'Cut Y'
    cutv.outputs[0].default_value = -5.
    cmp_ = gn.new('ShaderNodeMath')
    cmp_.operation = 'LESS_THAN'
    transp = gn.new('ShaderNodeBsdfTransparent')
    back = gn.new('ShaderNodeBsdfDiffuse')
    mixb = gn.new('ShaderNodeMixShader')
    mixc = gn.new('ShaderNodeMixShader')
    L_ = clip_ng.links.new
    L_(geo.outputs['Position'], sep.inputs[0])
    L_(sep.outputs['Y'], cmp_.inputs[0])
    L_(cutv.outputs[0], cmp_.inputs[1])
    L_(gi.outputs[1], back.inputs['Color'])
    L_(geo.outputs['Backfacing'], mixb.inputs[0])
    L_(gi.outputs[0], mixb.inputs[1])
    L_(back.outputs[0], mixb.inputs[2])
    L_(cmp_.outputs[0], mixc.inputs[0])
    L_(mixb.outputs[0], mixc.inputs[1])
    L_(transp.outputs[0], mixc.inputs[2])
    L_(mixc.outputs[0], go.inputs[0])

    def clipped(m, cut_hex):
        m2 = m.copy()
        m2.name = m.name + ' · section'
        nt = m2.node_tree
        out = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial')
        src = out.inputs['Surface'].links[0].from_socket
        g = nt.nodes.new('ShaderNodeGroup')
        g.node_tree = clip_ng
        g.inputs['Cut colour'].default_value = C.color(cut_hex)
        nt.links.new(src, g.inputs[0])
        nt.links.new(g.outputs[0], out.inputs['Surface'])
        m2.surface_render_method = 'DITHERED'
        return m2

    # ------------------------------------------------------------ geometry helpers (after build_sme01_v3)
    def link(o):
        if o.name not in scene.collection.objects:
            scene.collection.objects.link(o)
        return o

    def empty(name, at=(0, 0, 0)):
        o = bpy.data.objects.new(name, None)
        link(o)
        o.location = at
        o.empty_display_size = .05
        return o

    def soften(o, w):
        b = o.modifiers.new('Edge radius', 'BEVEL')
        b.width, b.segments, b.limit_method = w, 2, 'ANGLE'
        b.harden_normals = True
        o.modifiers.new('Corner normals', 'WEIGHTED_NORMAL')
        return o

    def box(name, center, size, m, bevel=None):
        o = C.box(name, center, size, m)
        return soften(o, min(.004, min(size) * .18) if bevel is None else bevel)

    def beam_(name, a, b, w, d, m):
        o = C.beam(name, a, b, w, d, m)
        return soften(o, min(w, d) * .15)

    def tube(name, pts, r, m, caps=True):
        o = C.strand(name, pts, r, m)
        o.data.use_fill_caps = caps
        o.data.bevel_resolution = 3
        return o

    def lathe(name, at, profile, m, sides=48, smooth_all=True):
        verts, faces, rings = [], [], []
        for k, (r, h) in enumerate(profile):
            if r <= .0002 and k in (0, len(profile) - 1):
                rings.append([len(verts)])
                verts.append((0, 0, h))
                continue
            ring = []
            for j in range(sides):
                t = tau * j / sides
                ring.append(len(verts))
                verts.append((r * math.cos(t), r * math.sin(t), h))
            rings.append(ring)
        pairs = list(zip(rings, rings[1:]))
        if len(rings[0]) > 1 and len(rings[-1]) > 1:
            pairs.append((rings[-1], rings[0]))
        for lo, hi in pairs:
            for j in range(sides):
                k = (j + 1) % sides
                if len(lo) == 1:
                    faces.append((lo[0], hi[k], hi[j]))
                elif len(hi) == 1:
                    faces.append((lo[j], lo[k], hi[0]))
                else:
                    faces.append((lo[j], lo[k], hi[k], hi[j]))
        area = sum(r * z2 - r2 * z for (r, z), (r2, z2) in zip(profile, profile[1:] + profile[:1]))
        if area < 0:
            faces = [f[::-1] for f in faces]
        o = C.mesh(name, verts, faces, m)
        o.location = at
        for f in o.data.polygons:
            f.use_smooth = smooth_all
        return o

    def cyl(name, a, b, r, m, sides=24):
        a, b = V(a), V(b)
        o = lathe(name, (0, 0, 0), [(.0001, 0), (r, 0), (r, (b - a).length), (.0001, (b - a).length)], m, sides)
        o.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        return o

    def parent(o, p):
        mw = o.matrix_world.copy()
        o.parent = p
        o.matrix_parent_inverse = p.matrix_world.inverted()
        o.matrix_world = mw
        return o

    def faces_material(o, m, pred):
        if m.name not in [s.name for s in o.data.materials]:
            o.data.materials.append(m)
        idx = list(o.data.materials).index(m)
        for f in o.data.polygons:
            if pred(f.center):
                f.material_index = idx

    # ------------------------------------------------------------ baking helpers (per-frame keys, no drivers)
    from bpy_extras import anim_utils
    LINEAR = None

    def bake(idb, path, series, interp='LINEAR'):
        """series: [(frame, value or tuple)]; one fcurve per component, keys written in bulk."""
        nonlocal LINEAR
        v0 = series[0][1]
        n = len(v0) if hasattr(v0, '__len__') else 1
        idb.keyframe_insert(data_path=path, frame=series[0][0])
        ad = idb.animation_data
        bag = anim_utils.animdata_get_channelbag_for_assigned_slot(ad)
        for i in range(n):
            fc = bag.fcurves.find(path, index=i)
            kp = fc.keyframe_points
            kp.clear()
            kp.add(len(series))
            co = []
            for f, v in series:
                co += [f, float(v[i] if n > 1 else v)]
            kp.foreach_set('co', co)
            try:
                kp.foreach_set('interpolation', [1 if interp == 'LINEAR' else 0] * len(series))
            except Exception:
                for p in kp:
                    p.interpolation = interp
            fc.update()

    def bake_matrix(o, fn, frames=None):
        """Bake world matrices fn(t) -> Matrix into loc / quaternion / scale (object must have no parent)."""
        frames = frames or times()
        o.rotation_mode = 'QUATERNION'
        locs, rots, scs = [], [], []
        prev = None
        for f, t in frames:
            m = fn(t)
            l, q, s = m.decompose()
            if prev is not None and prev.dot(q) < 0:
                q = -q
            prev = q
            locs.append((f, tuple(l)))
            rots.append((f, tuple(q)))
            scs.append((f, tuple(s)))
        bake(o, 'location', locs)
        bake(o, 'rotation_quaternion', rots)
        bake(o, 'scale', scs)

    def bake_scalar(idb, path, fn, frames=None, interp='LINEAR'):
        frames = frames or times()
        bake(idb, path, [(f, fn(t)) for f, t in frames], interp)

    def bake_vec(idb, path, fn, frames=None):
        frames = frames or times()
        bake(idb, path, [(f, tuple(fn(t))) for f, t in frames])

    # ================================================================ the plan (pure python)
    PL = plan()
    fan, crank0, acts = PL['fan'], PL['crank0'], PL['acts']

    def fan_rev(t):
        return fan.at(t)[0]

    def fan_w(t):
        return fan.at(t)[1]

    delta = PL['delta']

    def crank(t):
        return crank0 + fan_rev(t) * RATIO * tau + delta(t)
    print('SME02 phase lock:', [(round(a, 2), round(d, 2)) for a, _w, d in PL['phase_pts']], flush=True)

    stop_installed = acts['stopper'] + .95
    ext0, ext1 = acts['extend'] + .45, acts['extend'] + 1.15

    def L_at(t):
        return lerp(L_SHORT, L_LONG, smooth((t - ext0) / (ext1 - ext0)))

    def phi_at(t):
        phi = beam_angle(crank(t))
        if t >= stop_installed:
            lim = PHI_MIN + math.radians(6)
            if phi < lim + math.radians(4):        # soft rubber: decelerates into the stop
                x = (phi - (lim + math.radians(4))) / math.radians(4)
                phi = lim + math.radians(4) * (1 + math.tanh(x)) * .5 + math.radians(4) * .5 * 0
                phi = max(phi, lim)
        return phi

    def beam_matrix(t):
        return Matrix.Translation(PIV) @ Matrix.Rotation(phi_at(t), 4, 'Y')

    def top_mug_matrix(t):
        phi = phi_at(t)
        L = L_at(t)
        el = V(PIV) + V((-L * math.cos(phi), 0, L * math.sin(phi)))
        return Matrix.Translation(el + V((0, MY, 0))) @ Matrix.Rotation(phi + TILT_OFF, 4, 'Y') @ \
            Matrix.Translation((0, 0, -MUG_H / 2))

    def lip_of(m):
        best = None
        for j in range(36):
            a = tau * j / 36
            p = m @ V((MUG_IN * math.cos(a), MUG_IN * math.sin(a), MUG_H))
            if best is None or p.z < best.z:
                best = p
        return best

    def flow_at(t):
        return pour_flow(phi_at(t)) if fan_w(t) > .02 or pour_flow(phi_at(t)) > 0 else 0.

    def landing_x(L, z_land):
        phi = PHI_MAX
        el = V(PIV) + V((-L * math.cos(phi), 0, L * math.sin(phi)))
        m = Matrix.Translation(el + V((0, MY, 0))) @ Matrix.Rotation(phi + TILT_OFF, 4, 'Y') @ \
            Matrix.Translation((0, 0, -MUG_H / 2))
        lip = lip_of(m)
        vx = .14
        T = math.sqrt(max(0., 2 * (lip.z - z_land) / G))
        return lip.x + vx * T, lip

    def top_mug_low(L, phi):
        el = V(PIV) + V((-L * math.cos(phi), 0, L * math.sin(phi)))
        m = Matrix.Translation(el + V((0, MY, 0))) @ Matrix.Rotation(phi + TILT_OFF, 4, 'Y') @ \
            Matrix.Translation((0, 0, -MUG_H / 2))
        pts = [m @ V((MUG_R * math.cos(tau * j / 24), MUG_R * math.sin(tau * j / 24), h))
               for j in range(24) for h in (0., .02, .045, .07, MUG_H)]
        pts += [m @ V((r * MUG_R * math.cos(tau * j / 12), r * MUG_R * math.sin(tau * j / 12), 0)) for j in range(12) for r in (.3, .7)]
        return pts

    # bottom mug stations (rim heights from the clink geometry)
    low_long = top_mug_low(L_LONG, PHI_MIN)
    low_short = top_mug_low(L_SHORT, PHI_MIN)
    K2x, lipL = landing_x(L_LONG, 1.40)
    K1x, lipS = landing_x(L_SHORT, 1.47)
    K2x -= .004
    K1x -= .004
    def lowest_over(pts, kx):
        inside = [p for p in pts if math.hypot(p.x - kx, p.y - MY) < MUG_R + .003]
        return min(p.z for p in inside) if inside else min(p.z for p in pts)
    K2_rim = min(lowest_over(top_mug_low(L_LONG, a * math.pi / 180), K2x) for a in range(-42, 42, 2)) - .0015
    K1_rim = min(lowest_over(top_mug_low(L_SHORT, a * math.pi / 180), K1x) for a in range(-42, 42, 2)) - .035
    print(f'SME02 rig: rod {ROD_L:.3f} phi {math.degrees(PHI_MIN):.1f}..{math.degrees(PHI_MAX):.1f} '
          f'K1 x {K1x:.3f} rim {K1_rim:.3f}  K2 x {K2x:.3f} rim {K2_rim:.3f}  drops {lipS.z - K1_rim:.2f} / '
          f'{lipL.z - K2_rim:.2f}', flush=True)
    MISS_X = K1x + .072
    B0 = V((MISS_X, MY, K1_rim - .015 - MUG_H))           # short cord station (base centre)
    H1 = V((MISS_X, MY - .062, 1.96))                    # v3: both cord hooks on one hook arm
    H2 = V((K1x, MY - .062, 1.96))
    B1 = V((K1x, MY, K1_rim - MUG_H))
    K1 = V((K1x, MY, K1_rim - MUG_H))
    K2 = V((K2x, MY, K2_rim - MUG_H))
    HINGE = V((PIV[0], MY, K1_rim - MUG_H / 2 - .005))
    SERVE_SPOT = V((TABLE_PK[0] + .20, TABLE_PK[1] - .14, TABLE_TOP + .001))
    SPARE_SPOT = V((TABLE_RIG[0] - .20, TABLE_RIG[1] + .16, TABLE_TOP + .001))
    HOSE_SPOT = V((TABLE_RIG[0] + .17, TABLE_RIG[1] + .20, TABLE_TOP + .009))
    STOP_SPOT = V((TABLE_RIG[0] + .27, TABLE_RIG[1] + .06, TABLE_TOP + .0125))

    # ---------------- bottom mug path
    R0 = acts['retie']
    CL = acts['clamp']
    SV = acts['serve']
    SP = acts['spare']

    def pend_amp(t):
        if t < R0 + 1.3:
            return 0.
        a = .08 * smooth((t - acts['e1_on'] - .1) / 1.1)
        if t > acts['e2_off']:
            a *= math.exp(-(t - acts['e2_off']) * 1.6)
        return a

    PEND_T = 2 * math.pi * math.sqrt((H2.z - (K1_rim - MUG_H) - .005) / G)

    def pend_offset(t):
        return pend_amp(t) * math.sin(tau * (t - R0) / PEND_T)

    def arc_path(a, b, t, t0, t1, lift=.06):
        u = smoother((t - t0) / (t1 - t0))
        p = a.lerp(b, u)
        p.z += lift * math.sin(math.pi * u)
        return p

    def bottom_base(t):
        """Base centre of the main bottom mug and its tilt about Y (pendulum)."""
        if t < R0 + .5:
            return B0 + V((0, 0, .0015 * math.sin(t * 7.1))), 0.
        if t < R0 + 1.3:
            return arc_path(B0, B1, t, R0 + .5, R0 + 1.3, .03), 0.
        if t < CL + .9:
            dx = pend_offset(t)
            ang = math.atan2(dx, H2.z - B1.z)
            p = B1 + V((dx, 0, .5 * dx * dx / max(.1, H2.z - B1.z)))
            return p, -ang
        if t < CL + 1.55:
            return arc_path(B1, K1, t, CL + .9, CL + 1.55, .025), 0.
        if t < ext0:
            return K1.copy(), 0.
        if t < SV + .4:
            return K1.lerp(K2, smooth((t - ext0) / (ext1 - ext0))), 0.
        if t < SV + 3.0:
            up = K2 + V((0, 0, .11))
            if t < SV + .9:
                return arc_path(K2, up, t, SV + .4, SV + .9, 0), 0.
            return arc_path(up, SERVE_SPOT, t, SV + .9, SV + 3.0, .10), 0.
        return SERVE_SPOT.copy(), 0.

    def bottom_matrix(t):
        p, ang = bottom_base(t)
        yaw = 0. if t < SV + .9 else -1.1 * smooth((t - SV - .9) / 2.1)
        return Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(ang, 4, 'Y')

    def spare_base(t):
        if t < SP + .5:
            return SPARE_SPOT.copy()
        if t < SP + 1.5:
            return arc_path(SPARE_SPOT, K2, t, SP + .5, SP + 1.5, .25)
        return K2.copy()

    def spare_matrix(t):
        return Matrix.Translation(spare_base(t)) @ Matrix.Rotation(math.radians(40), 4, 'Z')

    def receiver(t):
        """(base matrix, liquid level local z) of the mug that catches the stream, or None."""
        if t < SV + .4:
            return bottom_matrix(t)
        if t > SP + 1.5:
            return spare_matrix(t)
        return None

    # ---------------- main stream sampling
    AGES = [i * .02 for i in range(48)]
    lip_cache = {}

    def lip_state(t):
        k = round(t * 240)
        if k not in lip_cache:
            m0, m1 = top_mug_matrix(t - 1 / 240), top_mug_matrix(t + 1 / 240)
            l0, l1 = lip_of(m0), lip_of(m1)
            axis = (top_mug_matrix(t).to_3x3() @ V((0, 0, 1)))
            v = (l1 - l0) * 120 + V((axis.x, 0, 0)) * .14
            lip_cache[k] = (lip_of(top_mug_matrix(t)), v)
        return lip_cache[k]

    def main_level(t):
        return .066 + .004 * smooth((t - 29) / 8)

    def foam_thick(t):
        return .0016 + .015 * smooth((t - acts['e3_on'] - .9) / 2.2) + .008 * smooth((t - 61) / 8)

    def spare_level(t):
        return LIQ_BASE + .001 + .052 * smooth((t - acts['e7_on'] - 1.4) / 2.8)

    def land_z(t, p):
        rc = receiver(t)
        if rc is not None:
            loc = rc.inverted() @ p
            if math.hypot(loc.x, loc.y) < MUG_IN - .002:
                lev = main_level(t) if t < SV + .4 else spare_level(t)
                return (rc @ V((0, 0, lev))).z, 'mug'
            if math.hypot(loc.x, loc.y) < MUG_R + .002 and loc.z > MUG_H - .004:
                return (rc @ V((0, 0, MUG_H))).z, 'rim'
        if math.hypot(p.x - TABLE_RIG[0], p.y - TABLE_RIG[1]) < TABLE_RAD:
            return TABLE_TOP + .001, 'table'
        return 0., 'floor'

    def aim_x(t):
        """v3: where the stream is aimed (the spout's landing line). The hook shows the pour going in; the miss
        appears as the intro ends (the mug hangs beside it), then the clamp and the extension bring the mug under it."""
        x = lerp(B0.x, K1x, smooth((t - 12.0) / 1.6))
        return lerp(x, K2x, smooth((t - ext0) / (ext1 - ext0)))

    def stream_pts(t):
        """Visible stream samples (point, radius) from the lip down to where it lands, plus the landing info.
        v3: each parcel falls ballistically in z but arcs in x/y from the lip to the aim line (a steady, readable
        rope of tea, 9-12 mm thick, for most of each crank cycle)."""
        out = []
        landed = None
        for a in AGES:
            te = t - a
            fl = flow_at(te)
            if fl <= .02:
                if out:
                    break
                continue
            lip, v = lip_state(te)
            p = lip + V((0, 0, min(0., v.z) * a * .3 - .5 * G * a * a))
            drop = max(.05, lip.z - (K1_rim - .02))
            u = min(1., max(0., (lip.z - p.z) / drop))
            k = 1 - (1 - u) ** 2
            p.x = lip.x + (aim_x(te) - lip.x) * k
            p.y = lip.y + (MY - lip.y) * k
            z, kind = land_z(t, p)
            r = (.0047 + .0011 * fl) * max(.82, (.6 / math.sqrt(.36 + 2 * G * max(0., lip.z - p.z))) ** .25)
            if p.z <= z:
                pz = V((p.x, p.y, z))
                out.append((pz, r * 1.25))
                landed = (pz, kind, fl)
                break
            out.append((p, r))
        return out, landed

    # ---------------- sample everything once
    FR = times()
    STREAM = {}
    for f, t in FR:
        STREAM[f] = stream_pts(t)
    print('SME02: stream sampled', flush=True)

    # ================================================================ ROOM
    def room():
        flo = box('Terrazzo tiled floor', (.6, -1.0, -.01), (6.4, 5.6, .02), mat('floor', 'bbb3a4'), bevel=0)
        scan(flo, 'floor_tiles_06', scale=.55, tint=tint('cfc5b3', .5), wear=.35)
        ceil = box('Plaster ceiling', (.6, -1.0, CEIL + .03), (6.4, 5.6, .06), mat('ceil', 'efebe2'), bevel=0)
        scan(ceil, 'white_plaster_02', scale=1.2, tint=tint('f2ede2', .7))
        # back wall (tiled lower, painted upper)
        bw_lo = box('Tiled lower wall · back', (.6, 1.73, .62), (6.4, .06, 1.24), mat('t', 'c9dccf'), bevel=0)
        scan(bw_lo, 'interior_tiles', scale=.55, tint=tint('b9d3c6', .45), wear=.2)
        bw_hi = box('Painted upper wall · back', (.6, 1.73, 2.22), (6.4, .06, 1.96), mat('p', 'e9dfc6'), bevel=0)
        scan(bw_hi, 'painted_plaster_wall', scale=1., tint=tint('efe2c0', .55), wear=.35)
        box('Dado trim', (.6, 1.695, 1.25), (6.4, .02, .04), mat('Dado green', '2f6150', rough=.35), bevel=.004)
        # right wall
        rw_lo = box('Tiled lower wall · right', (3.82, -.6, .62), (.06, 4.7, 1.24), mat('t2', 'c9dccf'), bevel=0)
        scan(rw_lo, 'interior_tiles', scale=.55, tint=tint('b9d3c6', .45), wear=.2)
        rw_hi = box('Painted upper wall · right', (3.82, -.6, 2.22), (.06, 4.7, 1.96), mat('p2', 'e9dfc6'), bevel=0)
        scan(rw_hi, 'painted_plaster_wall', scale=1., tint=tint('efe2c0', .55), wear=.35)
        # left wall: open shopfront with folding timber shutters pushed back, morning street outside
        for y0, y1 in ((1.15, 1.76), (-3.8, -3.1)):
            o = box('Shopfront pier', (-2.33, (y0 + y1) / 2, CEIL / 2), (.18, y1 - y0, CEIL), mat('pier', 'e3d8bd'), bevel=.01)
            scan(o, 'painted_plaster_wall', scale=1., tint=tint('e8dbbb', .55), wear=.5)
        lintel = box('Shopfront lintel', (-2.33, -.98, 2.95), (.2, 4.3, .5), mat('lin', 'e3d8bd'), bevel=.01)
        scan(lintel, 'painted_plaster_wall', scale=1., tint=tint('e8dbbb', .55), wear=.5)
        shutter = box('Rolled shutter box', (-2.25, -.98, 2.62), (.24, 4.2, .16), mat('sh', '7f9a8e'), bevel=.01)
        scan(shutter, 'painted_metal_shutter', scale=.5, tint=tint('86a194', .45), wear=.35)
        for k in range(7):
            y = 1.0 - k * .13
            o = box(f'Folding timber shutter leaf {k + 1}', (-2.16 + (k % 2) * .03, y, 1.32), (.03, .12, 2.5),
                    mat('leaf', '6f8f7a'), bevel=.004)
            o.rotation_euler.z = math.radians(18 if k % 2 else -18)
            scan(o, 'wood_planks', scale=.5, tint=tint('6c8d78', .4), wear=.4)
        street = box('Street outside', (-5.5, -1.0, -.02), (6.0, 12.0, .02), mat('st', '8f8a82'), bevel=0)
        scan(street, 'floor_tiles_06', scale=1.6, tint=tint('9a958c', .45), wear=.6)
        facade = box('Shophouse facade across the street', (-8.2, -1.0, 3.0), (.3, 14.0, 6.0), mat('fa', 'e0c9a1'), bevel=0)
        scan(facade, 'beige_wall_001', scale=1.5, tint=tint('e4c79b', .55), wear=.4)
        for k in range(5):
            box(f'Facade window {k + 1}', (-8.04, -5.6 + k * 2.4, 3.6), (.04, 1.1, 1.4), mat('win', '33403f', rough=.15), bevel=.01)
            box(f'Five-foot-way column {k + 1}', (-7.4, -5.0 + k * 2.4, 1.4), (.32, .32, 2.8), mat('col', 'e7d8b8'), bevel=.01)
        # columns inside the shop (the right one carries the fan regulator)
        col = box('Shop column with regulator', (1.90, .52, CEIL / 2), (.22, .30, CEIL), mat('c', 'e9dfc6'), bevel=.01)
        scan(col, 'painted_plaster_wall', scale=1., tint=tint('efe2c0', .55), wear=.3)
        colt = box('Column tiles', (1.90, .52, .62), (.235, .315, 1.24), mat('ct', 'c9dccf'), bevel=.004)
        scan(colt, 'interior_tiles', scale=.55, tint=tint('b9d3c6', .45), wear=.2)
        col2 = box('Shop column · left', (-1.05, 1.0, CEIL / 2), (.26, .26, CEIL), mat('c2', 'e9dfc6'), bevel=.01)
        scan(col2, 'painted_plaster_wall', scale=1., tint=tint('efe2c0', .55), wear=.3)
        # counter along the back wall
        cf = box('Counter front · tiled', (2.75, 1.22, .48), (1.9, .05, .96), mat('cf', 'c9dccf'), bevel=.004)
        scan(cf, 'interior_tiles', scale=.4, tint=tint('d9e2d0', .45), wear=.25)
        ct = box('Counter top · stainless', (2.75, 1.42, .985), (1.95, .48, .05), mat('ctop', 'a5a9aa', metal=.8, rough=.3), bevel=.006)
        scan(ct, 'metal_plate', scale=.6, wear=.25)
        box('Counter body', (2.75, 1.46, .48), (1.9, .44, .94), mat('cb', '5d4a3a'), bevel=.004)
        # counter props
        top_z = 1.01
        kettle = lathe('Aluminium kettle', (2.25, 1.40, top_z),
                       [(.0001, 0), (.11, 0), (.12, .02), (.12, .14), (.09, .19), (.05, .21), (.045, .225),
                        (.0001, .23)], mat('alu', 'b9bdbf', rough=.28, metal=.9, b='a2a6a8', scale=20))
        tube('Kettle spout', [(2.36, 1.40, top_z + .06), (2.42, 1.40, top_z + .14), (2.47, 1.40, top_z + .2)], .012, kettle.data.materials[0])
        tube('Kettle handle', [(2.17, 1.40, top_z + .19), (2.20, 1.40, top_z + .29), (2.30, 1.40, top_z + .29), (2.33, 1.40, top_z + .19)], .008, black_print)
        for k, (x, hexc, word) in enumerate(((2.6, 'b8402f', 'TEH'), (2.78, '2f5b8a', 'KOPI'), (2.96, 'd1a640', 'GULA'))):
            tin = lathe(f'Canister {word}', (x, 1.52, top_z), [(.0001, 0), (.06, 0), (.06, .2), (.055, .205), (.0001, .205)],
                        mat(f'tin {word}', hexc, rough=.35, metal=.4))
            txt = bpy.data.curves.new(f'Canister label {word}', 'FONT')
            txt.body, txt.size, txt.align_x = word, .032, 'CENTER'
            to = bpy.data.objects.new(f'Canister label {word}', txt)
            link(to)
            to.location = (x, 1.459, top_z + .09)
            to.rotation_euler = (math.pi / 2, 0, 0)
            txt.materials.append(enamel)
        for k in range(3):
            jar = lathe(f'Biscuit jar {k + 1}', (3.18 + k * .17, 1.50, top_z),
                        [(.0001, 0), (.07, 0), (.075, .02), (.075, .2), (.05, .23), (.05, .26), (.0001, .26)], glass_m)
            lid = lathe(f'Biscuit jar lid {k + 1}', (3.18 + k * .17, 1.50, top_z + .26),
                        [(.0001, 0), (.056, 0), (.056, .025), (.0001, .03)], mat('lid', 'c2362d', rough=.4))
            for j in range(9):
                bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.028, depth=.008,
                                                    location=(3.18 + k * .17 + rng.uniform(-.03, .03), 1.50 + rng.uniform(-.03, .03), top_z + .02 + j * .018))
                b = bpy.context.object
                b.name = f'Biscuit {k}-{j}'
                b.rotation_euler = (rng.uniform(-.5, .5), rng.uniform(-.5, .5), 0)
                b.data.materials.append(mat('biscuit', 'c98d4a', rough=.8, b='a86e35', scale=90))
        for k in range(2):
            try:
                AL.append_model('pot_enamel_01', location=(2.48 + k * .5, 1.30, top_z), rotation=(0, 0, 30 + 70 * k),
                                scale=.9, name=f'Enamel tea pot {k + 1}')
            except Exception as exc:
                print('SME02: pot model missing', exc, flush=True)
        # signboard
        sign = box('Signboard', (2.75, 1.69, 2.55), (1.9, .04, .42), mat('sign', '1f4d3e', rough=.4), bevel=.01)
        txt = bpy.data.curves.new('Signboard lettering', 'FONT')
        txt.body = 'KEDAI KOPI BAR'
        txt.size, txt.align_x, txt.align_y = .17, 'CENTER', 'CENTER'
        txt.extrude = .004
        so = bpy.data.objects.new('Signboard lettering', txt)
        link(so)
        so.location = (2.75, 1.665, 2.58)
        so.rotation_euler = (math.pi / 2, 0, 0)
        txt.materials.append(mat('Sign cream', 'f0e2b8', rough=.3))
        txt2 = bpy.data.curves.new('Menu lettering', 'FONT')
        txt2.body = 'TEH TARIK  ·  KOPI O  ·  ROTI BAKAR'
        txt2.size, txt2.align_x = .06, 'CENTER'
        so2 = bpy.data.objects.new('Menu lettering', txt2)
        link(so2)
        so2.location = (2.75, 1.665, 2.38)
        so2.rotation_euler = (math.pi / 2, 0, 0)
        txt2.materials.append(mat('Sign yellow', 'e8b93c', rough=.3))
        # wall clock and shelf
        lathe('Wall clock', (.6, 1.70, 2.45), [(.0001, 0), (.16, 0), (.17, .02), (.17, .04), (.0001, .045)], enamel).rotation_euler.x = math.pi / 2
        box('Wall shelf', (-.2, 1.60, 1.85), (1.0, .22, .025), mat('shelf', '6b4a33'), bevel=.004)
        for k in range(6):
            lathe(f'Shelf tin {k + 1}', (-.6 + k * .16, 1.60, 1.8625),
                  [(.0001, 0), (.045, 0), (.045, .13), (.0001, .13)],
                  mat(f'shelf tin {k}', ('c84b31', 'e0b13b', '2f6b8a', '6a8a3a', 'b53a6a', 'd7d1c4')[k], rough=.35, metal=.35))
        # back tables with monobloc chairs (library)
        for (x, y) in ((-1.25, -1.2), (2.75, -1.35), (-1.35, .55)):
            marble_table((x, y), f'Back table {x:+.1f}')
            for k, yaw in enumerate((0, 120, 240)):
                a = math.radians(yaw + 25)
                try:
                    AL.append_model('plastic_monobloc_chair_01', location=(x + .55 * math.sin(a), y - .55 * math.cos(a), 0),
                                    rotation=(0, 0, yaw + 25), scale=1., name=f'Monobloc chair {x:+.1f} {k}')
                except Exception as exc:
                    print('SME02: chair model missing', exc, flush=True)
        for (mid, at, yaw) in (('potted_plant_01', (-2.0, 1.45, 0), 20), ('potted_plant_02', (3.55, -2.9, 0), -30),
                               ('wooden_crate_01', (3.5, 1.0, 0), 8)):
            try:
                AL.append_model(mid, location=at, rotation=(0, 0, yaw), scale=1., name='Prop ' + mid)
            except Exception as exc:
                print('SME02: prop missing', mid, exc, flush=True)
        # fluorescent tubes
        for (x, y) in ((-.8, -1.6), (2.3, -1.6), (2.4, .9), (-.9, .9)):
            cyl(f'Fluorescent tube {x:+.1f}', (x - .6, y, CEIL - .06), (x + .6, y, CEIL - .06), .014,
                emit_mat('Tube glow', (1., .98, .95), 6.))
            box(f'Tube batten {x:+.1f}', (x, y, CEIL - .035), (1.25, .06, .03), fan_white, bevel=.004)

    def emit_mat(name, rgb, strength):
        m = bpy.data.materials.get(name)
        if m:
            return m
        m = C.material(name, 'ffffff')
        b = principled(m)
        b.inputs['Emission Color'].default_value = (*rgb, 1)
        b.inputs['Emission Strength'].default_value = strength
        return m

    marble = None

    def marble_table(xy, name):
        nonlocal marble
        x, y = xy
        top = lathe(f'{name} · marble top', (x, y, TABLE_TOP - .022),
                    [(.0001, 0), (TABLE_RAD - .006, 0), (TABLE_RAD, .006), (TABLE_RAD, .016), (TABLE_RAD - .006, .022), (.0001, .022)],
                    mat('marble', 'e8e4dc'), sides=72)
        if marble is None:
            marble = scan(top, 'marble_01', scale=.7, tint=tint('ece8e0', .62))
        else:
            top.data.materials.clear()
            top.data.materials.append(marble)
        lathe(f'{name} · cast iron pedestal', (x, y, 0),
              [(.0001, 0), (.26, 0), (.25, .03), (.06, .07), (.035, .12), (.03, .62), (.05, .70), (.14, .72),
               (.14, TABLE_TOP - .022), (.0001, TABLE_TOP - .022)], iron, sides=40)
        for k in range(4):
            a = tau * k / 4 + .4
            box(f'{name} · foot {k}', (x + .2 * math.cos(a), y + .2 * math.sin(a), .012), (.06, .06, .024), iron, bevel=.006)
        return top

    def bentwood_chair(at, yaw, name):
        x, y = at
        root = empty(name, (x, y, 0))
        parts = []
        seat_z = .46
        seat = lathe(f'{name} · seat', (0, 0, seat_z - .025), [(.0001, 0), (.2, 0), (.21, .012), (.21, .025), (.0001, .025)], wood_dark)
        parts.append(seat)
        for k in range(4):
            a = tau * k / 4 + math.pi / 4
            top = V((.15 * math.cos(a), .15 * math.sin(a), seat_z - .025))
            bot = V((.21 * math.cos(a), .21 * math.sin(a), 0))
            parts.append(tube(f'{name} · leg {k}', [tuple(top), tuple(top.lerp(bot, .5) + V((0, 0, 0))), tuple(bot)], .013, wood_dark))
        parts.append(tube(f'{name} · leg ring', [(.165 * math.cos(tau * j / 32), .165 * math.sin(tau * j / 32), .17) for j in range(33)], .007, wood_dark))
        back = [(.17 * math.cos(math.pi + math.pi * j / 20 * 1.), .17 * math.sin(math.pi * j / 20) * .0 + .17, 0) for j in range(21)]
        pts = [(-.15, .15, seat_z), (-.17, .19, seat_z + .25), (-.13, .22, seat_z + .42), (0, .235, seat_z + .47),
               (.13, .22, seat_z + .42), (.17, .19, seat_z + .25), (.15, .15, seat_z)]
        parts.append(tube(f'{name} · bent back hoop', pts, .012, wood_dark))
        parts.append(tube(f'{name} · back splat', [(-.12, .205, seat_z + .3), (0, .222, seat_z + .33), (.12, .205, seat_z + .3)], .009, wood_dark))
        for p in parts:
            p.location += V((0, 0, 0))
            parent(p, root)
        root.location = (x, y, 0)
        root.rotation_euler.z = yaw
        return root

    room()
    marble_table(TABLE_RIG, 'Rig table')
    marble_table(TABLE_PK, 'Pakcik table')
    marble_table((1.45, -1.22), 'Foreground customer table')       # v3: near depth layer for the wides
    bentwood_chair((1.80, -1.42), math.radians(-120), 'Bentwood chair · foreground')
    bentwood_chair((PAKCIK_AT[0], PAKCIK_AT[1] + .02), 0., 'Pakcik bentwood chair')
    bentwood_chair((1.98, -.42), math.radians(100), 'Bentwood chair · right')
    print('SME02: room built', flush=True)

    # ================================================================ FAN
    fan_rotor = empty('Ceiling fan rotor', (0, 0, 0))
    lathe('Fan canopy', (0, 0, CEIL - .09), [(.0001, 0), (.05, 0), (.085, .06), (.09, .09), (.0001, .09)], fan_white)
    cyl('Fan downrod', (0, 0, CEIL - .08), (0, 0, 2.86), .013, fan_white)
    lathe('Fan motor housing', (0, 0, 2.70), [(.0001, 0), (.10, 0), (.13, .03), (.135, .08), (.12, .13), (.04, .16), (.0001, .16)], fan_white, sides=64)
    rot = [lathe('Fan lower hub', (0, 0, 2.62), [(.0001, 0), (.06, 0), (.085, .05), (.09, .08), (.0001, .08)], fan_white)]
    rot.append(lathe('Cord spool on the lower hub', (0, 0, SPOOL_Z - .03),
                     [(.0001, 0), (.075, 0), (.075, .008), (SPOOL_R, .012), (SPOOL_R, .048), (.075, .052), (.075, .06), (.0001, .06)],
                     brass))
    cyl('Spool shaft', (0, 0, SPOOL_Z + .03), (0, 0, 2.625), .016, steel).parent = None
    rot.append(bpy.data.objects['Spool shaft'])
    for k in range(3):
        a = tau * k / 3
        ca, sa = math.cos(a), math.sin(a)
        blade = box(f'Fan blade {k + 1}', (0, 0, 0), (.56, .12, .006), fan_white, bevel=.002)
        blade.matrix_world = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((.36, 0, BLADE_Z)) @ Matrix.Rotation(math.radians(9), 4, 'X')
        iron_ = beam_(f'Blade iron {k + 1}', (.10 * ca, .10 * sa, 2.735), (.22 * ca, .22 * sa, BLADE_Z + .008), .03, .006, steel)
        rot += [blade, iron_]
    for o in rot:
        parent(o, fan_rotor)
    fan_rotor.rotation_mode = 'XYZ'
    bake_scalar(fan_rotor, 'rotation_euler', lambda t: 0., interp='LINEAR') if False else None
    rots = [(f, (0., 0., -fan_rev(t) * tau)) for f, t in FR]
    bake(fan_rotor, 'rotation_euler', rots)

    # ================================================================ FRAME, crank, rod, beam, mugs
    # v3: one clean silhouette. A single galvanised post from the ceiling plate carries the crank wheel bracket,
    # the beam pivot, one cord hook arm and the fixed lower arm; beam, crank arm and rod are kopitiam-green.
    POST_Y = .035
    box('Ceiling mounting plate', (PIV[0] + .04, POST_Y, CEIL - .006), (.22, .12, .012), steel, bevel=.003)
    post_bot = HINGE.z - .035
    box('Rig post', (PIV[0], POST_Y, (post_bot + CEIL) / 2), (.03, .03, CEIL - post_bot), steel, bevel=.003)
    box('Rig post end cap', (PIV[0], POST_Y, post_bot - .004), (.036, .036, .008), dark_steel, bevel=.002)
    box('Crank wheel bracket', ((PIV[0] + PUL_C[0]) / 2 + .01, POST_Y, PUL_C[2]), (PUL_C[0] - PIV[0] + .05, .022, .03), steel, bevel=.003)
    cyl('Crank axle', (PUL_C[0], -.115, PUL_C[2]), (PUL_C[0], POST_Y, PUL_C[2]), .007, brass)
    cyl('Pivot axle', (PIV[0], -.05, PIV[2]), (PIV[0], POST_Y, PIV[2]), .008, brass)
    lathe('Pivot boss', (0, 0, 0), [(.0001, 0), (.02, 0), (.02, .03), (.0001, .03)], steel, sides=32).matrix_world = \
        Matrix.Translation((PIV[0], .006, PIV[2])) @ Matrix.Rotation(-math.pi / 2, 4, 'X')
    beam_('Cord hook arm', (PIV[0], POST_Y, H2.z), (min(H1.x, H2.x) - .025, H2.y, H2.z), .016, .016, steel)
    for hp in (H1, H2):
        tube(f'Cord hook {hp.x:.3f}', [(hp.x, hp.y, hp.z + .008), (hp.x, hp.y, hp.z - .012)], .0028, brass)
    box('Lower arm hinge block', (PIV[0], (POST_Y + MY) / 2, HINGE.z), (.03, POST_Y - MY + .02, .03), steel, bevel=.003)
    # cord from the spool to the pulley (a crossed round belt)
    for s in (1, -1):
        tube(f'Drive cord {"upper" if s > 0 else "lower"} run',
             [(0, s * SPOOL_R * .3, SPOOL_Z + s * .016), (PUL_C[0] - .02, PUL_C[1], PUL_C[2] + s * PUL_R * .96)], .0035, cord_m)
    crank_rotor = empty('Crank pulley rotor', PUL_C)
    # v3: an open spoked brass wheel (no solid disc), with one green crank arm out to the pin
    pul = lathe('Crank wheel rim', (0, 0, 0), [(PUL_R - .012, -.009), (PUL_R + .005, -.009), (PUL_R - .003, 0), (PUL_R + .005, .009),
                                                (PUL_R - .012, .009)], brass, sides=64)
    pul.rotation_euler.x = math.pi / 2
    pul.location = PUL_C
    hub = cyl('Crank wheel hub', (PUL_C[0], PUL_C[1] - .012, PUL_C[2]), (PUL_C[0], PUL_C[1] + .012, PUL_C[2]), .014, brass)
    spokes = [box(f'Crank wheel spoke {k}', (PUL_C[0], PUL_C[1], PUL_C[2]), (.007, .005, (PUL_R - .01) * 2), steel, bevel=.001) for k in range(3)]
    for k, s in enumerate(spokes):
        s.rotation_euler.y = k * math.pi / 3 + math.pi / 6
    crank_arm = beam_('Crank arm', (PUL_C[0], PUL_C[1] - .02, PUL_C[2]), (PUL_C[0] + CRANK_R, PUL_C[1] - .02, PUL_C[2]), .02, .008, rig_paint)
    pin = cyl('Crank pin', (PUL_C[0] + CRANK_R, PUL_C[1] - .02, PUL_C[2]), (PUL_C[0] + CRANK_R, -.06, PUL_C[2]), .006, brass)
    for o in [pul, hub, pin, crank_arm] + spokes:
        parent(o, crank_rotor)
    crank_rotor.rotation_mode = 'XYZ'
    bake(crank_rotor, 'rotation_euler', [(f, (0., -crank(t), 0.)) for f, t in FR])
    # connecting rod (pin -> beam's short arm), baked as world matrices
    rod = box('Connecting rod', (0, 0, ROD_L / 2), (.018, .009, ROD_L + .02), rig_paint, bevel=.002)
    rod_root = empty('Connecting rod pose')
    parent(rod, rod_root)

    def rod_matrix(t):
        th = crank(t)
        p = V((PUL_C[0] + CRANK_R * math.cos(th), -.055, PUL_C[2] + CRANK_R * math.sin(th)))
        phi = phi_at(t)
        e = V((PIV[0] + ARM_R * math.cos(phi), -.055, PIV[2] - ARM_R * math.sin(phi)))
        q = (p - e).to_track_quat('Z', 'Y')
        return Matrix.Translation(e) @ q.to_matrix().to_4x4()
    bake_matrix(rod_root, rod_matrix)
    # beam (local: pivot at origin, +X toward the rod arm) with the telescoping sleeve
    beam_root = empty('Rocking beam pose')
    bparts = [box('Rocking beam · inner bar', ((ARM_R + .02 - L_SHORT - .02) / 2, 0, 0), (ARM_R + .02 + L_SHORT + .02, .02, .028), rig_paint),
              cyl('Beam rod stub', (ARM_R, 0, 0), (ARM_R, -.06, 0), .006, brass)]
    for o in bparts:
        parent(o, beam_root)
    bake_matrix(beam_root, beam_matrix)
    sleeve_root = empty('Beam extension sleeve pose')
    sl = [box('Beam extension sleeve', (.10, 0, 0), (.22, .026, .034), steel),
          box('Beam end plate', (0, 0, 0), (.012, .04, .05), rig_paint, bevel=.003),
          box('Top mug clamp yoke', (0, (MY + MUG_R) / 2, 0), (.03, abs(MY) - MUG_R + .006, .024), rig_paint, bevel=.003)]
    for o in sl:
        parent(o, sleeve_root)

    def sleeve_matrix(t):
        return beam_matrix(t) @ Matrix.Translation((-L_at(t), 0, 0))
    bake_matrix(sleeve_root, sleeve_matrix)
    # rubber stop: on the table, then carried to the beam end
    stopper_root = empty('Rubber stop pose')
    stp = box('Rubber stop pad', (0, 0, 0), (.034, .034, .034), rubber, bevel=.006)
    parent(stp, stopper_root)
    ST = acts['stopper']

    def stopper_matrix(t):
        on_beam = sleeve_matrix(t) @ Matrix.Translation((.035, 0, -.026))
        on_table = arm_matrix(t) @ Matrix.Translation((-.055, 0, 0))
        if t < ST + .35:
            return on_table
        if t > ST + .95:
            return on_beam
        u = smoother((t - ST - .35) / .6)
        a, b = on_table.to_translation(), on_beam.to_translation()
        p = a.lerp(b, u)
        p.z += .12 * math.sin(math.pi * u)
        q = on_table.to_quaternion().slerp(on_beam.to_quaternion(), u)
        return Matrix.Translation(p) @ q.to_matrix().to_4x4()

    # ---------------- mugs
    MUG_PROFILE = [(.0001, 0), (.036, 0), (.039, .002), (MUG_R, .006), (MUG_R, MUG_H - .004), (MUG_R + .0006, MUG_H - .0015),
                   (MUG_R - .0008, MUG_H), (MUG_IN + .0004, MUG_H), (MUG_IN, MUG_H - .002), (MUG_IN, LIQ_BASE + .002),
                   (MUG_IN - .002, LIQ_BASE), (.0001, LIQ_BASE)]
    HANDLE_PTS = [(-MUG_R + .002 - .03 * math.sin(math.pi * k / 16) ** .8, 0, .049 + .025 * math.cos(math.pi * k / 16)) for k in range(17)]

    def make_mug(name, enamel_m, rim_m, section_cut=None):
        root = empty(name)
        body_ = lathe(f'{name} · enamel body', (0, 0, 0), MUG_PROFILE, enamel_m, sides=56)
        faces_material(body_, rim_m, lambda c: c.z > MUG_H - .006 or c.z < .003)
        handle = tube(f'{name} · handle', HANDLE_PTS, .0055, enamel_m)
        for o in (body_, handle):
            parent(o, root)
        parts = {'root': root, 'body': body_, 'handle': handle}
        return parts

    top = make_mug('Top mug', enamel, rim_blue)
    enamel_c, rim_c = clipped(enamel, 'cfc8b8'), clipped(rim_blue, '1a2f55')
    tea_c, foam_c = clipped(tea, '7d5430'), clipped(foam, 'cdb084')
    bot = make_mug('Bottom mug', enamel_c, rim_c)
    spare = make_mug('Spare mug', enamel, rim_blue)

    def liquid(name, root, m, foam_m=None):
        liq = lathe(f'{name} · tea', (0, 0, 0), [(.0001, 0), (MUG_IN - .0003, 0), (MUG_IN - .0003, 1.), (.0001, 1.)], m, sides=48)
        liq.location = (0, 0, LIQ_BASE)
        parent(liq, root)
        fo = None
        if foam_m is not None:
            fo = lathe(f'{name} · foam', (0, 0, 0), [(.0001, 0), (MUG_IN - .0003, 0), (MUG_IN - .0003, .55), (MUG_IN * .8, .9), (.0001, 1.)], foam_m, sides=48)
            parent(fo, root)
            mods = fo.modifiers.new('Foam bubbles', 'DISPLACE')
            tex = bpy.data.textures.new('Foam cells', 'VORONOI')
            tex.noise_scale = .004
            mods.texture = tex
            mods.strength = .0
        return liq, fo

    bot_liq, bot_foam = liquid('Bottom mug', bot['root'], tea_c, foam_c)
    spare_liq, spare_foam = liquid('Spare mug', spare['root'], tea, foam)
    # v3: a customer's half-drunk mug and saucer on the foreground table (near layer of the wides)
    cust = make_mug('Customer mug', enamel, rim_blue)
    cust['root'].location = (1.38, -1.30, TABLE_TOP + .006)
    cust['root'].rotation_euler.z = math.radians(150)
    c_liq, c_foam = liquid('Customer mug', cust['root'], tea, foam)
    c_liq.scale.z = .045
    c_foam.location.z = .0505
    c_foam.scale.z = .004
    lathe('Customer saucer', (1.38, -1.30, TABLE_TOP), [(.0001, 0), (.06, 0), (.075, .006), (.073, .008), (.058, .003), (.0001, .003)], enamel, sides=48)
    # cut faces of the tea and foam (inside the mug until the section opens)
    cap = C.mesh('Bottom mug · tea section face', [(-MUG_IN + .0006, 0, 0), (MUG_IN - .0006, 0, 0), (MUG_IN - .0006, 0, 1), (-MUG_IN + .0006, 0, 1)], [(0, 1, 2, 3)], tea_cut)
    cap.location = (0, -.0002, LIQ_BASE)
    parent(cap, bot['root'])
    fcap = C.mesh('Bottom mug · foam section face', [(-MUG_IN + .0006, 0, 0), (MUG_IN - .0006, 0, 0), (MUG_IN - .0006, 0, 1), (-MUG_IN + .0006, 0, 1)], [(0, 1, 2, 3)], foam)
    fcap.location = (0, -.0003, 0)
    parent(fcap, bot['root'])
    # top mug: rim clamp ring, the hairline crack, the hose sleeve, steam
    ring = lathe('Top mug clamp band', (0, 0, MUG_H / 2 - .009), [(MUG_R + .0004, 0), (MUG_R + .0034, 0), (MUG_R + .0034, .018),
                                                                (MUG_R + .0004, .018)], rig_paint, sides=56, smooth_all=False)
    parent(ring, top['root'])
    for zz in (MUG_H / 2 - .009, MUG_H / 2 + .009):
        parent(cyl(f'Top mug band bolt {zz:.3f}', (0, MUG_R + .002, zz), (0, MUG_R + .009, zz), .0028, steel), top['root'])
    crk = bpy.data.curves.new('Hairline crack', 'CURVE')
    crk.dimensions, crk.bevel_depth, crk.bevel_resolution = '3D', .0019, 2
    sp_ = crk.splines.new('POLY')
    cpts = []
    for j in range(13):
        z = MUG_H - .0005 - j * .0045
        a = math.radians(-62 + (5 if j % 2 else -5) + j * 1.2)
        cpts.append((MUG_R * 1.004 * math.cos(a), MUG_R * 1.004 * math.sin(a), z))
    sp_.points.add(len(cpts) - 1)
    for p, c in zip(sp_.points, cpts):
        p.co = (*c, 1)
    crack = bpy.data.objects.new('Hairline crack', crk)
    link(crack)
    crk.materials.append(crack_m)
    parent(crack, top['root'])
    bake_matrix(top['root'], top_mug_matrix)
    bake_matrix(bot['root'], bottom_matrix)
    bake_matrix(spare['root'], spare_matrix)
    # liquid levels and foam
    bake(bot_liq, 'scale', [(f, (1, 1, main_level(t) - LIQ_BASE)) for f, t in FR])
    bake(cap, 'scale', [(f, (1, 1, main_level(t) - LIQ_BASE - .0004)) for f, t in FR])
    bake(bot_foam, 'location', [(f, (0, 0, main_level(t) - .0004)) for f, t in FR])
    bake(bot_foam, 'scale', [(f, (1, 1, foam_thick(t))) for f, t in FR])
    bake(fcap, 'location', [(f, (0, -.0003, main_level(t) - .0006)) for f, t in FR])
    bake(fcap, 'scale', [(f, (1, 1, foam_thick(t) * .6)) for f, t in FR])
    bake(spare_liq, 'scale', [(f, (1, 1, spare_level(t) - LIQ_BASE)) for f, t in FR])
    bake(spare_foam, 'location', [(f, (0, 0, spare_level(t) - .0004)) for f, t in FR])
    bake(spare_foam, 'scale', [(f, (1, 1, .0008 + .010 * smooth((t - acts['e7_on'] - 1.8) / 2.5))) for f, t in FR])
    # clink -> crack growth
    clinks = []
    prev = None
    for f, t in FR:
        ph = phi_at(t)
        if prev is not None and prev[1] < prev[0] and prev[1] <= ph and prev[1] < PHI_MIN + math.radians(1.2) and t < stop_installed:
            clinks.append(t)
        prev = (prev[1] if prev else ph, ph)
    crack_clinks = [c for c in clinks if c >= acts['crack_from']][:2]
    print('SME02: clinks', [round(c, 2) for c in clinks if c > 55][:8], flush=True)
    lows = []
    for (fa, ta), (fb, tb), (fc, tc) in zip(FR, FR[1:], FR[2:]):
        if acts['crack_from'] - .2 <= tb <= acts['e6_off'] and phi_at(tb) < phi_at(ta) and phi_at(tb) <= phi_at(tc):
            lows.append(tb)
    print('SME02 v3: beam lows (clinks) 61-64 s', [round(x, 2) for x in lows], flush=True)
    c1 = lows[0] if lows else acts['crack_from'] + .4
    c2 = lows[1] if len(lows) > 1 else min(c1 + 1.2, acts['e6_off'] - .2)
    crk.bevel_factor_mapping_end = 'SPLINE'
    bake_scalar(crk, 'bevel_factor_end', lambda t: .02 + .48 * smooth((t - c1) / .12) + .5 * smooth((t - c2) / .12))
    # hose sleeve (on the table, then slid onto the top mug handle)
    hose_root = empty('Rubber hose sleeve pose')
    hs = lathe('Rubber hose sleeve', (0, 0, 0), [(.0062, -.024), (.0098, -.024), (.0098, .024), (.0062, .024)], hose, sides=24)
    parent(hs, hose_root)
    SL = acts['sleeve']
    on_handle_local = Matrix.Translation((-.071, 0, .048))

    def hose_matrix(t):
        on_tab = Matrix.Translation(HOSE_SPOT) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(.3, 4, 'Y')
        att = top_mug_matrix(t) @ on_handle_local
        if t < SL + .5:
            return on_tab
        if t < SL + 1.15:
            u = smoother((t - SL - .5) / .65)
            pre = top_mug_matrix(t) @ Matrix.Translation((-.071, 0, .11))
            a, b = on_tab.to_translation(), pre.to_translation()
            p = a.lerp(b, u)
            p.z += .08 * math.sin(math.pi * u)
            return Matrix.Translation(p) @ on_tab.to_quaternion().slerp(pre.to_quaternion(), u).to_matrix().to_4x4()
        if t < SL + 1.6:
            u = smoother((t - SL - 1.15) / .45)
            pre = top_mug_matrix(t) @ Matrix.Translation((-.071, 0, .11 - .062 * u))
            return pre
        return att
    bake_matrix(hose_root, hose_matrix)

    # ---------------- bottom-mug cords and the steel arm
    def cord_obj(name):
        cu = bpy.data.curves.new(name, 'CURVE')
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = '3D', .0022, 2
        s = cu.splines.new('POLY')
        s.points.add(1)
        o = bpy.data.objects.new(name, cu)
        link(o)
        cu.materials.append(cord_m)
        return o, cu
    cord_o, cord_cu = cord_obj('Bottom mug cord')
    ear_local = V((-.071, 0, .07))

    def cord_ends(t):
        bm = bottom_matrix(t)
        ear = bm @ V((0, -MUG_R + .002, MUG_H - .002))
        if t < R0 + .1:
            return H1.copy(), ear
        if t < R0 + .7:
            u = smoother((t - R0 - .1) / .6)
            return H1.lerp(H2, u) + V((0, 0, .05 * math.sin(math.pi * u))), ear
        if t < CL + 1.0:
            return H2.copy(), ear
        T1 = V((TABLE_RIG[0] - .02, TABLE_RIG[1] + .25, TABLE_TOP + .002))
        T2 = V((TABLE_RIG[0] + .10, TABLE_RIG[1] + .22, TABLE_TOP + .002))
        ear2 = bottom_matrix(CL + 1.6) @ V((0, -MUG_R + .002, MUG_H - .002))
        if t < CL + 1.9:
            return H2.copy(), ear
        if t < CL + 2.3:
            return arc_path(H2, T1, t, CL + 1.9, CL + 2.3, .04), arc_path(ear2, T2, t, CL + 1.9, CL + 2.3, .06)
        return T1, T2
    cs = []
    for f, t in FR:
        a, b = cord_ends(t)
        cs.append((f, a, b))
    for i in range(2):
        bake(cord_cu, f'splines[0].points[{i}].co', [(f, (*(a if i == 0 else b), 1.)) for f, a, b in cs])
    # v3: the fixed lower arm runs from the hinge straight to the near side of the mug's clamp band (no bar
    # through the mug); its length and droop follow the band when the beam is extended.
    arm_root = empty('Steel arm pose')
    arm_bar = box('Steel arm', (0, 0, 0), (1., .018, .022), rig_paint, bevel=0)
    arm_parts = [arm_bar, cyl('Steel arm hinge', (0, -.02, 0), (0, .03, 0), .01, brass)]
    for o in arm_parts:
        parent(o, arm_root)
    clamp_root = empty('Mug clamp ring pose')
    cr = lathe('Mug clamp band', (0, 0, -.009), [(MUG_R + .0006, 0), (MUG_R + .0036, 0), (MUG_R + .0036, .018), (MUG_R + .0006, .018)],
               rig_paint, sides=56, smooth_all=False)
    cr_screw = cyl('Clamp thumbscrew', (0, -MUG_R - .003, 0), (0, -MUG_R - .02, 0), .003, brass)
    cr_lug = box('Clamp lug', (MUG_R + .006, 0, 0), (.012, .024, .02), rig_paint, bevel=.002)
    for o in (cr, cr_screw, cr_lug):
        parent(o, clamp_root)
    ARM_SWING = (CL + .45, CL + 1.0)

    def band_center(t):
        s_ = smooth((t - ext0) / (ext1 - ext0))
        return V((lerp(K1x, K2x, s_), MY, lerp(K1.z, K2.z, s_) + MUG_H / 2 - .001))

    def arm_geom(t):
        d = band_center(max(t, ARM_SWING[1])) + V((MUG_R + .006, 0, 0)) - HINGE
        return math.atan2(d.z, -d.x), math.hypot(d.x, d.z)

    def arm_matrix(t):
        a1, _L = arm_geom(t)
        u = smoother((t - ARM_SWING[0]) / (ARM_SWING[1] - ARM_SWING[0]))
        return Matrix.Translation(HINGE) @ Matrix.Rotation(lerp(math.radians(-90), a1, u), 4, 'Y')
    bake_matrix(arm_root, arm_matrix)
    bake(arm_bar, 'scale', [(f, (arm_geom(t)[1], 1., 1.)) for f, t in FR])
    bake(arm_bar, 'location', [(f, (-arm_geom(t)[1] / 2, 0., 0.)) for f, t in FR])

    def clamp_matrix(t):
        if t < ARM_SWING[1]:
            return arm_matrix(t) @ Matrix.Translation((-arm_geom(t)[1] - MUG_R - .006, 0, 0))
        return Matrix.Translation(band_center(t))
    bake_matrix(clamp_root, clamp_matrix)
    # v3: the rubber stop rides on the lower arm (a bumper slid on near the hinge) until Bar moves it to the beam
    bake_matrix(stopper_root, stopper_matrix)

    # ---------------- stream curve (16 points), keyed per frame
    NP = 16
    scu = bpy.data.curves.new('Tea stream', 'CURVE')
    scu.dimensions, scu.bevel_depth, scu.bevel_resolution, scu.resolution_u = '3D', 1., 3, 3
    ssp = scu.splines.new('NURBS')
    ssp.points.add(NP - 1)
    ssp.use_endpoint_u = True
    ssp.order_u = 3
    stream = bpy.data.objects.new('Tea stream', scu)
    link(stream)
    scu.materials.append(tea_stream)
    scu.use_fill_caps = True
    co_series = [[] for _ in range(NP)]
    rad_series = [[] for _ in range(NP)]
    LAND = {}
    for f, t in FR:
        pts, landed = STREAM[f]
        LAND[f] = landed
        if len(pts) < 2:
            lip, _v = lip_state(t)
            for i in range(NP):
                co_series[i].append((f, (lip.x, lip.y, lip.z, 1.)))
                rad_series[i].append((f, 0.))
            continue
        # resample by arc length
        seg = [0.]
        for a, b in zip(pts, pts[1:]):
            seg.append(seg[-1] + (b[0] - a[0]).length)
        total = seg[-1] or 1e-6
        for i in range(NP):
            s = total * i / (NP - 1)
            k = 0
            while k < len(seg) - 2 and seg[k + 1] < s:
                k += 1
            u = (s - seg[k]) / max(1e-9, seg[k + 1] - seg[k])
            p = pts[k][0].lerp(pts[k + 1][0], u)
            r = lerp(pts[k][1], pts[k + 1][1], u)
            if i == 0:
                r *= .85
            co_series[i].append((f, (p.x, p.y, p.z, 1.)))
            rad_series[i].append((f, r))
    for i in range(NP):
        bake(scu, f'splines[0].points[{i}].co', co_series[i])
        bake(scu, f'splines[0].points[{i}].radius', rad_series[i])
    print('SME02: stream baked', flush=True)
    # v3: foam crown where the stream lands in a mug (grows with the flow, rides the landing point)
    crown_me = bpy.data.meshes.new('Landing foam crown')
    bm_ = bmesh.new()
    bmesh.ops.create_uvsphere(bm_, u_segments=20, v_segments=10, radius=1.)
    crng = random.Random(7)
    for v_ in bm_.verts:
        v_.co.z = max(-.15, v_.co.z) * (1 + .25 * crng.random())
        v_.co.x *= 1 + .12 * crng.random()
        v_.co.y *= 1 + .12 * crng.random()
    bm_.to_mesh(crown_me)
    bm_.free()
    for p_ in crown_me.polygons:
        p_.use_smooth = True
    crown_me.materials.append(foam)
    crown = bpy.data.objects.new('Tea stream landing foam', crown_me)
    link(crown)
    cl_, cs_, cr_ = [], [], []
    for f, t in FR:
        ld = LAND[f]
        if ld and ld[1] == 'mug':
            p_, _k, fl_ = ld
            w_ = .011 + .005 * fl_ + .002 * math.sin(t * 37.)
            cl_.append((f, (p_.x, p_.y, p_.z - .001)))
            cs_.append((f, (w_, w_ * .92, .0045 + .002 * fl_)))
        else:
            rc_ = receiver(t)
            q_ = (rc_ @ V((0, 0, LIQ_BASE + .03))) if rc_ is not None else V((K1x, MY, K1_rim - .04))
            cl_.append((f, tuple(q_)))
            cs_.append((f, (0., 0., 0.)))
        cr_.append((f, (0., 0., t * 9.)))
    bake(crown, 'location', cl_)
    bake(crown, 'scale', cs_)
    bake(crown, 'rotation_euler', cr_)

    # ---------------- puddles on the marble, droplets, newspaper stains
    events = []      # droplets: (t0, p0, v0, z_end, size)
    puddles = {'miss': [], 'swing': []}
    for f, t in FR:
        ld = LAND[f]
        if not ld:
            continue
        p, kind, fl = ld
        if kind == 'table':
            key = 'miss' if t < R0 + 1 else 'swing'
            puddles[key].append((t, p.copy(), fl))
            if f % 2 == 0:
                for _ in range(2):
                    a = rng.uniform(0, tau)
                    v = V((math.cos(a) * rng.uniform(.25, .6), math.sin(a) * rng.uniform(.25, .6), rng.uniform(.6, 1.2)))
                    events.append((t, p + V((0, 0, .002)), v, TABLE_TOP + .001, rng.uniform(.0016, .0028), None))
        elif kind == 'rim':
            for _ in range(2):
                a = rng.uniform(0, tau)
                v = V((math.cos(a) * .5, math.sin(a) * .5, rng.uniform(.4, .9)))
                events.append((t, p.copy(), v, TABLE_TOP + .001, rng.uniform(.0018, .003), None))
    # pendulum spills at the swing extremes
    for f, t in FR:
        if R0 + 2.5 < t < acts['e2_off'] and pend_amp(t) > .025 and f % 6 == 0:
            ph = math.cos(tau * (t - R0) / PEND_T)
            if abs(ph) < .25:
                bm = bottom_matrix(t)
                side = 1 if pend_offset(t) > 0 else -1
                p = bm @ V((side * MUG_R, 0, MUG_H))
                v = V((side * .55, rng.uniform(-.1, .1), .25))
                events.append((t, p, v, TABLE_TOP + .001, rng.uniform(.002, .0035), None))
    # b6 splashes to the newspaper: chosen hits on the paper's front face
    paper_hits = []
    s0, s1 = acts['splash0'], acts['e4_off'] + .2
    for f, t in FR:
        ld = LAND[f]
        if ld and s0 <= t <= s1 and ld[1] == 'mug' and f % 4 == 0:
            p = ld[0]
            for _ in range(3):
                a = rng.uniform(0, tau)
                v = V((math.cos(a) * .7, math.sin(a) * .7, rng.uniform(.8, 1.4)))
                events.append((t, p.copy(), v, TABLE_TOP + .001, rng.uniform(.0015, .0025), None))
            if len(paper_hits) < 9 and f % 8 == 0:
                u, w = rng.uniform(-.22, .2), rng.uniform(-.12, .12)
                paper_hits.append((t, p.copy(), u, w))
    print(f'SME02: {len(events)} droplets, {len(paper_hits)} newspaper hits, puddles {len(puddles["miss"])}/{len(puddles["swing"])}', flush=True)

    # puddle blobs grow with the poured volume
    def blob(name, seed):
        r_ = random.Random(seed)
        n = 28
        verts = [(0, 0, 0)] + [((1 + .25 * math.sin(3 * a + r_.uniform(0, 6)) + .12 * math.sin(7 * a + r_.uniform(0, 6))) * math.cos(a),
                                (1 + .25 * math.sin(3 * a + r_.uniform(0, 6)) + .12 * math.sin(5 * a)) * math.sin(a), 0)
                               for a in [tau * j / n for j in range(n)]]
        faces = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
        o = C.mesh(name, verts, faces, tea)
        for p in o.data.polygons:
            p.use_smooth = True
        o.modifiers.new('Meniscus', 'SUBSURF').levels = 2
        return o
    for key, pts_ in puddles.items():
        if not pts_:
            continue
        cen = sum((p for _t, p, _f in pts_), V()) / len(pts_)
        pud = blob(f'Tea puddle on the marble · {key}', 7 if key == 'miss' else 11)
        pud.location = (cen.x, cen.y, TABLE_TOP + .0008)
        cum = []
        acc = 0.
        tt = [x[0] for x in pts_]
        for f, t in FR:
            acc = sum(fl for tx, _p, fl in pts_ if tx <= t) / FPS
            r_ = .012 + .055 * math.sqrt(min(1., acc / 3.0)) if acc > 0 else 0.
            cum.append((f, (r_, r_ * .8, 1.)))
        bake(pud, 'scale', cum)

    # droplet pool
    drop_me = bpy.data.meshes.new('Tea droplet')
    bm_ = bmesh.new()
    bmesh.ops.create_uvsphere(bm_, u_segments=10, v_segments=6, radius=1.)
    bm_.to_mesh(drop_me)
    bm_.free()
    for p in drop_me.polygons:
        p.use_smooth = True
    drop_me.materials.append(tea)
    POOL = 70
    slots = [[] for _ in range(POOL)]
    for ev in sorted(events, key=lambda e: e[0]):
        t0, p0, v0, zend, size, tag = ev
        T = (v0.z + math.sqrt(max(0., v0.z ** 2 + 2 * G * (p0.z - zend)))) / G
        for s in slots:
            if not s or s[-1][0] + s[-1][5] + .05 < t0:
                s.append((t0, p0, v0, zend, size, T))
                break
    for k, s in enumerate(slots):
        if not s:
            continue
        o = bpy.data.objects.new(f'Tea droplet {k:02d}', drop_me)
        link(o)
        locs, scs = [], []
        for f, t in FR:
            cur = None
            for ev in s:
                if ev[0] - 1 / FPS <= t <= ev[0] + ev[5] + 1 / FPS:
                    cur = ev
                    break
            if cur is None:
                locs.append((f, tuple(s[0][1]) if t < s[0][0] else tuple(s[-1][1] + s[-1][2] * s[-1][5] + V((0, 0, -.5 * G * s[-1][5] ** 2)))))
                scs.append((f, (0., 0., 0.)))
                continue
            t0, p0, v0, zend, size, T = cur
            a = min(max(0., t - t0), T)
            p = p0 + v0 * a + V((0, 0, -.5 * G * a * a))
            grow = smooth(a / .04) * (1 - smooth((a - T + .03) / .03))
            locs.append((f, tuple(p)))
            scs.append((f, (size * grow,) * 3))
        bake(o, 'location', locs)
        bake(o, 'scale', scs)
    print('SME02: droplets baked', flush=True)

    # ---------------- cutaway bubbles (inside the bottom mug, in front of the section face)
    cut_in, cut_out = acts['cut_in'], acts['cut_out']
    bub_me = bpy.data.meshes.new('Entrained air bubble')
    bm_ = bmesh.new()
    bmesh.ops.create_uvsphere(bm_, u_segments=12, v_segments=8, radius=1.)
    bm_.to_mesh(bub_me)
    bm_.free()
    for p in bub_me.polygons:
        p.use_smooth = True
    bub_m = mat('Air bubble in tea', 'f3e6cc', rough=.08)
    principled(bub_m).inputs['Alpha'].default_value = .85
    principled(bub_m).inputs['Coat Weight'].default_value = 1.
    bub_me.materials.append(bub_m)
    lives = []
    for f, t in FR:
        if not (cut_in - .5 <= t <= cut_out + .3):
            continue
        ld = LAND[f]
        if ld and ld[1] == 'mug':
            loc = bottom_matrix(t).inverted() @ ld[0]
            for _ in range(int(2 + 3 * ld[2])):
                depth = rng.uniform(.012, .045)
                lives.append((t, loc.x + rng.uniform(-.003, .003), depth, rng.uniform(-.02, .02), rng.uniform(.0012, .0034), rng.uniform(.5, .95)))
    BPOOL = 90
    bslots = [[] for _ in range(BPOOL)]
    for lv in lives:
        for s in bslots:
            if not s or s[-1][0] + .32 + s[-1][5] + .05 < lv[0]:
                s.append(lv)
                break
    cut_frames = [(f, t) for f, t in FR if cut_in - 1 <= t <= cut_out + 1]
    for k, s in enumerate(bslots):
        if not s:
            continue
        o = bpy.data.objects.new(f'Entrained bubble {k:02d}', bub_me)
        link(o)
        parent(o, bot['root'])
        o.parent = bot['root']
        o.matrix_parent_inverse = Matrix.Identity(4)
        locs, scs = [], []
        for f, t in [(f, t) for f, t in FR]:
            cur = None
            for lv in s:
                if lv[0] <= t <= lv[0] + .32 + lv[5]:
                    cur = lv
                    break
            lev = main_level(t)
            if cur is None:
                locs.append((f, (0., -.004, lev - .01)))
                scs.append((f, (0., 0., 0.)))
                continue
            t0, x0, depth, drift, size, rise = cur
            a = t - t0
            if a < .32:
                u = smoother(a / .32)
                x = x0 + drift * .3 * u
                z = lev - depth * u
            else:
                u = smooth((a - .32) / rise)
                x = x0 + drift * (.3 + .7 * u)
                z = lev - depth * (1 - u)
            x = max(-MUG_IN + .004, min(MUG_IN - .004, x))
            g = smooth(a / .05) * (1 - smooth((a - .32 - rise + .06) / .06))
            locs.append((f, (x, -.0035, z)))
            scs.append((f, (size * g, size * g * .7, size * g)))
        bake(o, 'location', [x for x in locs])
        bake(o, 'scale', scs)
    # plunging jet under the surface (visible only through the section)
    jet = lathe('Plunging jet under the surface', (0, 0, 0), [(.0001, 0), (.0045, 0), (.0015, -1.), (.0001, -1.)], foam_c, sides=16)
    jet.parent = bot['root']
    jl, js = [], []
    for f, t in FR:
        ld = LAND[f]
        on = 1. if (ld and ld[1] == 'mug' and cut_in - .3 <= t <= cut_out + .3) else 0.
        loc = bottom_matrix(t).inverted() @ ld[0] if ld else V((0, 0, main_level(t)))
        jl.append((f, (loc.x, -.0045, main_level(t))))
        js.append((f, (on, on * .4, .03 * on)))
    bake(jet, 'location', jl)
    bake(jet, 'scale', js)
    # section opening (keyed world Y of the cut)
    cutnode = clip_ng.nodes['Cut Y']

    def cut_y(t):
        u = smooth((t - cut_in) / .7) * (1 - smooth((t - cut_out + .55) / .55))
        return lerp(-1.2, MY + .0, u) if u > .001 else -5.
    bake(clip_ng, 'nodes["Cut Y"].outputs[0].default_value', [(f, cut_y(t)) for f, t in FR])
    print('SME02: cutaway baked', flush=True)

    # ---------------- steam over the top mug (b7)
    steam_m = bpy.data.materials.new('Steam wisp')
    if steam_m.node_tree is None:
        steam_m.use_nodes = True
    nt = steam_m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    o_ = nt.nodes.new('ShaderNodeOutputMaterial')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'SPHERICAL'
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 3.
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul2 = nt.nodes.new('ShaderNodeMath')
    mul2.operation = 'MULTIPLY'
    sep_ = nt.nodes.new('ShaderNodeSeparateColor')
    tr_ = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeBsdfDiffuse')
    em.inputs['Color'].default_value = (1, 1, 1, 1)
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tc.outputs['Object'], grad.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    nt.links.new(grad.outputs['Fac'], mul.inputs[0])
    nt.links.new(noise.outputs['Fac'], mul.inputs[1])
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    nt.links.new(oi.outputs['Alpha'], mul2.inputs[1])
    nt.links.new(mul2.outputs[0], mx.inputs[0])
    nt.links.new(tr_.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o_.inputs['Surface'])
    steam_m.surface_render_method = 'BLENDED'
    HD = acts['handle']
    puff_me = bpy.data.meshes.new('Steam puff')
    puff_me.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [], [(0, 1, 2, 3)])
    puff_me.materials.append(steam_m)
    for k in range(7):
        o = bpy.data.objects.new(f'Steam puff {k}', puff_me)
        link(o)
        ph = k / 7
        locs, scs, alph = [], [], []
        for f, t in FR:
            life = 1.3
            a = ((t - HD + 1.2) / life + ph) % 1.
            act = smooth((t - HD + 1.6) / .8) * (1 - smooth((t - HD - 4.2) / 1.0))
            m = top_mug_matrix(t)
            base = m @ V((-.03 + .045 * (k % 3) / 2, 0, MUG_H + .005)) if k < 4 else m @ V((-.071, 0, .075))
            p = base + V((.012 * math.sin(7 * a + k), 0, .11 * a))
            locs.append((f, tuple(p)))
            s = (.012 + .035 * a) * (1 if k < 4 else .6)
            scs.append((f, (s, s, s * 1.3)))
            alph.append((f, (1, 1, 1, .55 * act * math.sin(math.pi * a))))
        bake(o, 'location', locs)
        bake(o, 'scale', scs)
        bake(o, 'color', alph)
    print('SME02: steam baked', flush=True)

    # ================================================================ REGULATOR (dial 0-5, the rig's only switch)
    regp = box('Fan regulator plate', (REG_POS[0] + .006, REG_POS[1], REG_POS[2]), (.012, .085, .12), bakelite, bevel=.004)
    knob_root = empty('Regulator knob pose', (REG_POS[0] - .002, REG_POS[1], REG_POS[2] - .012))
    knob = lathe('Regulator knob', (0, 0, 0), [(.0001, 0), (.019, 0), (.02, .006), (.017, .018), (.0001, .02)], mat('knob', '3a2a22', rough=.35), sides=24)
    knob.rotation_euler.y = -math.pi / 2
    knob.location = knob_root.location
    ptr = box('Regulator pointer', (knob_root.location.x - .021, REG_POS[1], REG_POS[2] - .012 + .012), (.002, .004, .014), enamel, bevel=.0005)
    for o in (knob, ptr):
        parent(o, knob_root)
    for n in range(6):
        a = math.radians(-110 + n * 44)
        txt = bpy.data.curves.new(f'Regulator numeral {n}', 'FONT')
        txt.body, txt.size, txt.align_x, txt.align_y = str(n), .011, 'CENTER', 'CENTER'
        to = bpy.data.objects.new(f'Regulator numeral {n}', txt)
        link(to)
        to.location = (REG_POS[0] - .0005, REG_POS[1] + .034 * math.sin(a), REG_POS[2] - .012 + .034 * math.cos(a))
        to.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
        txt.materials.append(black_print)

    def dial_at(t):
        val = 0
        ds = PL['dials']
        for k, (td, n) in enumerate(ds):
            if td <= t:
                val = n
        # turning takes .3 s
        for k in range(1, len(ds)):
            td, n = ds[k]
            if td - .3 <= t <= td:
                return lerp(ds[k - 1][1], n, smooth((t - td + .3) / .3))
        return val
    knob_root.rotation_mode = 'XYZ'
    bake(knob_root, 'rotation_euler', [(f, (math.radians(-110 + 44 * dial_at(t)), 0, 0)) for f, t in FR])

    # ================================================================ BAR: IK rig and the action plan
    def bar_world(t):
        return root_at(t)

    # rest (local) points
    rest_r = BAR_REST['hand_r'].copy()
    rest_l = V((-rest_r.x, rest_r.y, rest_r.z))
    sh_r, sh_l = BAR_REST['upperarm_r'], BAR_REST['upperarm_l']
    head_local = BAR_REST['Head'] + V((0, -.02, .08))
    print('SME02: Bar rest hands', tuple(round(x, 3) for x in rest_r), 'shoulders', tuple(round(x, 3) for x in sh_r), flush=True)
    ROOT_KEYS = [(-1., BAR_COUNTER)]

    def root_move(t0, t1, dest):
        ROOT_KEYS.append((t0, None))
        ROOT_KEYS.append((t1, dest))

    def root_state(t):
        ks = ROOT_KEYS
        cur = ks[0][1]
        for (ta, a), (tb, b) in zip(ks, ks[1:]):
            if b is None:
                continue
        # sequential resolution
        state = ks[0][1]
        i = 0
        while i < len(ks):
            tk, v = ks[i]
            if v is None:
                tb, dest = ks[i + 1]
                if t < tk:
                    return state, None
                if t < tb:
                    u = smoother((t - tk) / (tb - tk))
                    return tuple(lerp(a, b, u) for a, b in zip(state, dest)), (tk, tb, state, dest)
                state = dest
                i += 2
                continue
            if tk <= t:
                state = v
            i += 1
        return state, None

    def root_at(t):
        (x, y, yaw), mv = root_state(t)
        dip = 0.
        if mv:
            u = (t - mv[0]) / (mv[1] - mv[0])
            dip = -.018 * math.sin(math.pi * u)
        return Matrix.Translation((x, y, dip)) @ Matrix.Rotation(yaw, 4, 'Z')

    hands = {'R': Track(lambda t: root_at(t) @ rest_r), 'L': Track(lambda t: root_at(t) @ rest_l)}
    gaze = Track(lambda t: root_at(t) @ (head_local + V((0, -1.0, -.25))))

    def reach(side, t_reach, t_go, spec, t_back=.45, t_in=.45):
        hands[side].add(t_reach - t_in, 'rest')
        hands[side].add(t_reach, spec)
        hands[side].add(t_go, spec)
        hands[side].add(t_go + t_back, 'rest')

    def look(t0, t1, spec, ramp=.35):
        gaze.add(t0 - ramp, 'rest')
        gaze.add(t0, spec)
        gaze.add(t1, spec)
        gaze.add(t1 + ramp, 'rest')

    KNOB = V((REG_POS[0] - .035, REG_POS[1], REG_POS[2] - .012))

    def dial_hand(td):
        reach('L', td - .4, td + .1, KNOB + V((0, .0, -.01)), t_back=.4, t_in=.4)
        look(td - .55, td + .15, KNOB)

    for td, n in PL['dials'][1:]:
        dial_hand(td)

    def handle_pt(t, which='top'):
        m = top_mug_matrix(t) if which == 'top' else bottom_matrix(t)
        return m @ V((-.071, -.012, .05))

    def grip_bottom(t):
        return bottom_matrix(t) @ V((0, -.05, .05))

    # b3 retie: R hand carries the mug, L hand moves the cord tie from H1 to H2
    reach('R', R0 + .5, R0 + 1.3, grip_bottom)
    reach('L', R0 + .1, R0 + .7, lambda t: cord_ends(t)[0] + V((0, -.015, -.02)), t_in=.4, t_back=.4)
    look(R0, R0 + 1.4, lambda t: bottom_matrix(t) @ V((0, 0, .1)))
    look(acts['e1_on'] + .1, acts['e1_on'] + 2.6, lambda t: bottom_matrix(t) @ V((0, 0, .06)), ramp=.4)
    # b4 clamp: L swings the arm, R carries the mug, L drops the cord
    reach('L', CL + .45, CL + 1.0, lambda t: arm_matrix(t) @ V((-.17, -.02, 0)))
    hands['R'].add(CL + .45, 'rest')
    hands['R'].add(CL + .9, grip_bottom)
    hands['R'].add(CL + 1.55, grip_bottom)
    cord_grip = lambda t: cord_ends(t)[0] + V((0, -.015, -.01))
    hands['R'].add(CL + 1.9, cord_grip)
    hands['R'].add(CL + 2.3, cord_grip)
    hands['R'].add(CL + 2.75, 'rest')
    look(CL + .2, CL + 2.0, lambda t: bottom_matrix(t) @ V((0, 0, .08)))
    # b5 extension: L pulls the sleeve, R slides the clamp
    EX = acts['extend']
    reach('L', EX + .45, EX + 1.15, lambda t: sleeve_matrix(t) @ V((.02, -.03, .02)))
    reach('R', EX + .45, EX + 1.15, lambda t: clamp_matrix(t) @ V((0, -.06, -.01)))
    look(EX + .2, EX + 1.2, lambda t: sleeve_matrix(t).to_translation())
    # b6 wait for the blades: look up at the fan while the dial is at 0
    look(acts['e4_off'] + .35, acts['e4_on'] - .6, V((0, 0, BLADE_Z)), ramp=.4)
    look(acts['e1_off'] + .35, R0 - .2, V((0, 0, BLADE_Z)), ramp=.4)
    # b7 hot handle: touch, jerk, sleeve, hold
    HD = acts['handle']

    def jerk(t):
        h = handle_pt(t)
        u = smooth((t - HD - .9) / .22)
        shake = .012 * math.sin((t - HD) * 55) * (1 - smooth((t - HD - 1.6) / .5)) if t > HD + .9 else 0
        return h + V((.03 * u + shake, .10 * u, .09 * u))
    hands['R'].add(HD - .05, 'rest')
    hands['R'].add(HD + .6, handle_pt)
    hands['R'].add(HD + .88, handle_pt)
    hands['R'].add(HD + .9, jerk)
    hands['R'].add(HD + 1.7, jerk)
    hands['R'].add(HD + 2.1, 'rest')
    look(HD, HD + 2.2, lambda t: top_mug_matrix(t) @ V((0, 0, MUG_H)))
    reach('R', SL + .5, SL + 1.6, lambda t: hose_matrix(t).to_translation() + V((0, -.012, .0)))
    reach('L', SL + 1.15, SL + 1.6, lambda t: top_mug_matrix(t) @ V((0, -.05, .04)), t_in=.4)
    look(SL + .1, SL + 1.7, lambda t: hose_matrix(t).to_translation())
    HO = acts['hold']
    reach('R', HO, HO + 1.7, lambda t: top_mug_matrix(t) @ V((-.071, -.014, .048)), t_in=.5)
    look(HO - .2, HO + 1.7, lambda t: top_mug_matrix(t) @ V((0, 0, .05)))
    # b8 rubber stop
    reach('R', ST + .35, ST + .95, lambda t: stopper_matrix(t).to_translation() + V((0, -.02, .0)))
    look(ST + .1, ST + 1.0, lambda t: stopper_matrix(t).to_translation())
    look(acts['crack_from'] - .3, acts['e6_off'] - .7, lambda t: bottom_matrix(t) @ V((0, 0, .1)))
    # b9 serve: step toward the pakcik while carrying, place, step back; fit the spare mug
    root_move(acts['walk_in'], acts['walk_in'] + .85, BAR_WAY)
    root_move(acts['walk_in'] + .85, acts['walk_in'] + 1.7, BAR_HOME)
    reach('R', SV + .4, SV + 3.05, lambda t: grip_bottom(t), t_back=.5)
    root_move(SV + .95, SV + 2.05, BAR_SERVE)
    root_move(SV + 3.35, SV + 4.35, BAR_HOME)
    root_move(acts['walk_out'], acts['walk_out'] + .85, BAR_WAY)
    root_move(acts['walk_out'] + .85, acts['walk_out'] + 1.8, BAR_COUNTER)
    look(SV + .2, SV + 3.0, lambda t: bottom_matrix(t) @ V((0, 0, .1)))
    look(SV + 3.1, SV + 3.9, V((PAKCIK_AT[0], PAKCIK_AT[1] - .05, 1.25)))
    reach('R', SP + .5, SP + 1.5, lambda t: spare_matrix(t) @ V((0, -.05, .05)))
    look(SP + .3, SP + 1.6, lambda t: spare_matrix(t) @ V((0, 0, .06)))
    look(acts['pk_fingers'] - .1, acts['pk_fingers'] + 1.6, V((PAKCIK_AT[0], PAKCIK_AT[1] - .1, 1.3)))
    # idle: watch the rig while it runs
    look(5.2, 13.0, lambda t: V((1.25, MY, 1.75)), ramp=.6)
    look(acts['e3_on'] + .3, acts['splash0'] + .3, lambda t: V((1.2, MY, 1.6)), ramp=.4)
    look(acts['splash0'] + .6, acts['e4_off'] - .9, V((PAKCIK_AT[0], .55, 1.15)), ramp=.3)

    # IK constraints and targets
    ik = {}
    for side, bone, pole_local in (('R', 'lowerarm_r', V((-.55, .45, 1.05))), ('L', 'lowerarm_l', V((.55, .45, 1.05)))):
        tgt = empty(f'Bar IK hand {side}')
        pole = empty(f'Bar IK elbow pole {side}')
        c = PB[bone].constraints.new('IK')
        c.target, c.pole_target, c.chain_count = tgt, pole, 2
        c.pole_angle = math.radians(-90)
        ik[side] = (tgt, pole, pole_local)
    feet = {}
    for side, bone in (('l', 'calf_l'), ('r', 'calf_r')):
        tgt = empty(f'Bar IK foot {side}')
        pole = empty(f'Bar IK knee pole {side}')
        c = PB[bone].constraints.new('IK')
        c.target, c.pole_target, c.chain_count = tgt, pole, 2
        c.pole_angle = math.radians(-90)
        feet[side] = (tgt, pole, BAR_REST['foot_' + side].copy())
    # per-frame Bar
    from mathutils import Euler as E_
    rig_locs, rig_rots = [], []
    hand_series = {'R': [], 'L': []}
    pole_series = {'R': [], 'L': []}
    lean_vals, gaze_vals = [], []
    hip = BAR_REST['spine_01']
    for f, t in FR:
        rm = root_at(t)
        (x, y, yaw), _mv = root_state(t)
        rig_locs.append((f, tuple(rm.to_translation())))
        rig_rots.append((f, (0., 0., yaw)))
        inv = rm.inverted()
        need = 0.
        for side, sh in (('R', sh_r), ('L', sh_l)):
            p = hands[side].at(t)
            hand_series[side].append((f, tuple(p)))
            loc = inv @ p
            a = 0.
            for step in range(40):
                sh2 = hip + Matrix.Rotation(a, 3, 'X') @ (sh - hip)
                if (loc - sh2).length <= .50:
                    break
                a += math.radians(1.2)
            need = max(need, a)
        lean_vals.append(min(need, math.radians(40)))
        gz = inv @ gaze.at(t)
        d = gz - head_local
        yaw_h = math.atan2(d.x, -d.y)
        pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
        gaze_vals.append((max(-1.1, min(1.1, yaw_h)), max(-.9, min(.6, pitch))))
    # smooth lean
    k = 6
    lean_s = []
    for i in range(len(lean_vals)):
        w = lean_vals[max(0, i - k):i + k + 1]
        lean_s.append(sum(w) / len(w))
    bake(rig, 'location', rig_locs)
    rig.rotation_mode = 'XYZ'
    bake(rig, 'rotation_euler', rig_rots)
    for side in ('R', 'L'):
        tgt, pole, pl = ik[side]
        bake(tgt, 'location', hand_series[side])
        bake(pole, 'location', [(f, tuple(root_at(t) @ pl)) for f, t in FR])

    def basis_for(name, R3, ML):
        M = ML.to_3x3()
        return (M.inverted() @ R3 @ M).to_quaternion()

    sp1, sp2, hd = [], [], []
    prevq = {}
    for (f, t), a, (yw, pt) in zip(FR, lean_s, gaze_vals):
        R_half = Matrix.Rotation(a / 2, 3, 'X')
        q1 = basis_for('spine_01', R_half, BAR_ML['spine_01'])
        q2 = basis_for('spine_02', R_half, BAR_ML['spine_02'])
        Rg = Matrix.Rotation(yw * .85, 3, 'Z') @ Matrix.Rotation(pt * .85, 3, 'X')
        qh = basis_for('Head', Matrix.Rotation(-a, 3, 'X') @ Rg, BAR_ML['Head'])
        for key, q, lst in (('1', q1, sp1), ('2', q2, sp2), ('h', qh, hd)):
            if key in prevq and prevq[key].dot(q) < 0:
                q = -q
            prevq[key] = q
            lst.append((f, tuple(q)))
    bake(rig, 'pose.bones["spine_01"].rotation_quaternion', sp1)
    bake(rig, 'pose.bones["spine_02"].rotation_quaternion', sp2)
    bake(rig, 'pose.bones["Head"].rotation_quaternion', hd)
    # feet: planted, stepping during root moves
    for side, (tgt, pole, rest_f) in feet.items():
        series, pser = [], []
        off = .0 if side == 'l' else .45
        for f, t in FR:
            (x, y, yaw), mv = root_state(t)
            if mv:
                t0, t1, a, b = mv
                ma = Matrix.Translation((a[0], a[1], 0)) @ Matrix.Rotation(a[2], 4, 'Z')
                mb = Matrix.Translation((b[0], b[1], 0)) @ Matrix.Rotation(b[2], 4, 'Z')
                s0, s1 = t0 + off * (t1 - t0), t0 + (off + .55) * (t1 - t0)
                u = smoother((t - s0) / (s1 - s0))
                p = (ma @ rest_f).lerp(mb @ rest_f, u)
                p.z += .07 * math.sin(math.pi * u) if 0 < u < 1 else 0
            else:
                p = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z') @ rest_f
            series.append((f, tuple(p)))
            pser.append((f, tuple(root_at(t) @ V((rest_f.x * 1.3, rest_f.y - .6, .55)))))
        bake(tgt, 'location', series)
        bake(pole, 'location', pser)
    print('SME02: Bar action baked', flush=True)

    # ================================================================ PAKCIK (UBC base, sitting, batik shirt, songkok)
    def load_gltf(path):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path), bone_heuristic='BLENDER', import_pack_images=False)
        return [o for o in bpy.data.objects if o not in before]

    base_dir = ROOT / 'assets/cc0/quaternius/UBC_Standard'
    pk_objs = load_gltf(next(base_dir.rglob('Superhero_Male_FullBody.gltf')))
    prig = next(o for o in pk_objs if o.type == 'ARMATURE')
    pbody = next(o for o in pk_objs if o.type == 'MESH' and o.name.startswith('SuperHero_Male'))
    prig.name, pbody.name = 'Pakcik rig', 'Pakcik body'
    for o in pk_objs:
        if o.type == 'MESH' and o is not pbody:
            o.name = 'Pakcik ' + o.name
    hair_dir = next(base_dir.rglob('Rigged to Head Bone'))
    for hn, col in (('Hair_Buzzed.gltf', 'b8b4ae'), ('Hair_Beard.gltf', 'c9c5bd')):
        hs_ = load_gltf(next(p for p in hair_dir.rglob(hn) if 'glTF' in str(p)))
        hm = next(o for o in hs_ if o.type == 'MESH')
        hm.name = 'Pakcik ' + hn.split('.')[0]
        hm.parent = prig
        for m in hm.modifiers:
            if m.type == 'ARMATURE':
                m.object = prig
        hm.data.materials.clear()
        hm.data.materials.append(mat('Pakcik grey hair ' + hn, col, rough=.7, b='9a958e', scale=400))
        for o in hs_:
            if o is not hm:
                bpy.data.objects.remove(o, do_unlink=True)
    ual = load_gltf(next((ROOT / 'assets/cc0/quaternius/UAL_Standard').rglob('UAL1_Standard.glb')))
    src = next(o for o in ual if o.type == 'ARMATURE')
    src.animation_data_clear()
    anim = src.animation_data_create()
    anim.action = bpy.data.actions['Sitting_Idle_Loop']
    anim.action_slot = anim.action.slots[0]
    scene.frame_set(10)
    for b in prig.pose.bones:
        if b.name not in src.data.bones:
            continue
        basis = b.bone.matrix_local.to_quaternion().inverted() @ src.data.bones[b.name].matrix_local.to_quaternion()
        b.rotation_quaternion = basis @ src.pose.bones[b.name].matrix_basis.to_quaternion() @ basis.inverted()
    for o in ual:
        bpy.data.objects.remove(o, do_unlink=True)
    for a in [a for a in bpy.data.actions if a.users == 0]:
        bpy.data.actions.remove(a)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    # sit on the chair: feet on the floor, facing the camera (-Y)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = pbody.evaluated_get(dg)
    zs = [(pbody.matrix_world @ v.co) for v in ev.data.vertices]
    minz = min(p.z for p in zs)
    prig.location = (PAKCIK_AT[0], PAKCIK_AT[1], -minz + .005)
    bpy.context.view_layer.update()
    print('SME02: pakcik pelvis', tuple(round(x, 3) for x in prig.matrix_world @ prig.pose.bones['pelvis'].head), flush=True)
    # clothes painted from bone weights: batik short-sleeve shirt, dark slacks, black sandals
    gnm = {g.index: g.name for g in pbody.vertex_groups}
    SHIRT = {'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r'}
    PANTS = {'pelvis', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r'}
    FEET = {'foot_l', 'foot_r', 'ball_l', 'ball_r'}
    me = pbody.data
    for nm in ('pk_shirt', 'pk_pants', 'pk_feet'):
        if nm in me.attributes:
            me.attributes.remove(me.attributes[nm])
    at_s = me.attributes.new('pk_shirt', 'FLOAT', 'POINT')
    at_p = me.attributes.new('pk_pants', 'FLOAT', 'POINT')
    at_f = me.attributes.new('pk_feet', 'FLOAT', 'POINT')
    for v in me.vertices:
        w = {gnm[g.group]: g.weight for g in v.groups}
        at_s.data[v.index].value = sum(w.get(k, 0) for k in SHIRT) + .55 * w.get('lowerarm_l', 0) * 0 + .55 * w.get('neck_01', 0) * 0
        at_p.data[v.index].value = sum(w.get(k, 0) for k in PANTS)
        at_f.data[v.index].value = sum(w.get(k, 0) for k in FEET)
    soft = pbody.vertex_groups.new(name='pk_soft')
    belly = pbody.vertex_groups.new(name='pk_belly')
    loose = pbody.vertex_groups.new(name='pk_loose')
    for v in me.vertices:
        ws, wp = at_s.data[v.index].value, at_p.data[v.index].value
        w_arm = sum(g.weight for g in v.groups if gnm.get(g.group, '').startswith(('upperarm', 'clavicle', 'lowerarm')))
        if ws + wp - w_arm > .05:                      # v3: no smoothing on the arms or clavicles (sleeve stays on)
            soft.add([v.index], min(1., ws + wp - w_arm), 'REPLACE')
        wsp = sum(w_ for k_, w_ in ((gnm.get(g.group, ''), g.weight) for g in v.groups) if k_.startswith('spine'))
        if wsp > .05:                                  # v3: loose cloth on the torso only (no sleeve flare)
            loose.add([v.index], min(1., wsp), 'REPLACE')
        x, y, z = v.co
        g = math.exp(-((z - 1.02) / .13) ** 2 - (x / .16) ** 2) * max(0., -v.normal.y)
        if g > .01:
            belly.add([v.index], g, 'REPLACE')
    m_s = pbody.modifiers.new('Older build · soften muscles', 'SMOOTH')
    m_s.factor, m_s.iterations, m_s.vertex_group = 1.2, 18, 'pk_soft'
    m_b = pbody.modifiers.new('Older build · belly', 'DISPLACE')
    m_b.strength, m_b.vertex_group, m_b.mid_level = .075, 'pk_belly', 0.
    m_l = pbody.modifiers.new('Loose batik shirt', 'DISPLACE')
    m_l.strength, m_l.vertex_group, m_l.mid_level = .012, 'pk_loose', 0.
    arm_mod = next(m for m in pbody.modifiers if m.type == 'ARMATURE')
    with bpy.context.temp_override(object=pbody, active_object=pbody):
        bpy.ops.object.modifier_move_to_index(modifier=arm_mod.name, index=len(pbody.modifiers) - 1)
    pm = pbody.data.materials[0].copy()
    pm.name = 'Pakcik skin and clothes'
    pbody.data.materials[0] = pm
    pnt = pm.node_tree
    pbs = next(n for n in pnt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    srcc = pbs.inputs['Base Color'].links[0].from_socket if pbs.inputs['Base Color'].links else None
    skin_tone = pnt.nodes.new('ShaderNodeMix')
    skin_tone.data_type = 'RGBA'
    skin_tone.blend_type = 'MULTIPLY'
    skin_tone.inputs['Factor'].default_value = .9
    skin_tone.inputs[7].default_value = (.62, .42, .30, 1)
    if srcc:
        pnt.links.new(srcc, skin_tone.inputs[6])
    else:
        skin_tone.inputs[6].default_value = pbs.inputs['Base Color'].default_value
    # batik: wave + voronoi motifs
    tcp = pnt.nodes.new('ShaderNodeTexCoord')
    vor = pnt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 38.
    wav = pnt.nodes.new('ShaderNodeTexWave')
    wav.inputs['Scale'].default_value = 9.
    wav.inputs['Distortion'].default_value = 6.
    pnt.links.new(tcp.outputs['Object'], vor.inputs['Vector'])
    pnt.links.new(tcp.outputs['Object'], wav.inputs['Vector'])
    ramp = pnt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = C.color('1f5a63')
    ramp.color_ramp.elements[1].color = C.color('d9b26a')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .45, .62
    addm = pnt.nodes.new('ShaderNodeMath')
    addm.operation = 'MULTIPLY'
    pnt.links.new(vor.outputs['Distance'], addm.inputs[0])
    pnt.links.new(wav.outputs['Fac'], addm.inputs[1])
    pnt.links.new(addm.outputs[0], ramp.inputs['Fac'])

    def attr(name):
        n = pnt.nodes.new('ShaderNodeAttribute')
        n.attribute_name = name
        r_ = pnt.nodes.new('ShaderNodeMapRange')
        r_.inputs['From Min'].default_value, r_.inputs['From Max'].default_value = .42, .58
        pnt.links.new(n.outputs['Fac'], r_.inputs['Value'])
        return r_.outputs['Result']

    def mixc_(fac, a, b):
        n = pnt.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        pnt.links.new(fac, n.inputs['Factor'])
        if isinstance(a, tuple):
            n.inputs[6].default_value = a
        else:
            pnt.links.new(a, n.inputs[6])
        if isinstance(b, tuple):
            n.inputs[7].default_value = b
        else:
            pnt.links.new(b, n.inputs[7])
        return n.outputs[2]
    c1_ = mixc_(attr('pk_shirt'), skin_tone.outputs[2], ramp.outputs['Color'])
    c2_ = mixc_(attr('pk_pants'), c1_, C.color('2a2c30'))
    c3_ = mixc_(attr('pk_feet'), c2_, C.color('151210'))
    pnt.links.new(c3_, pbs.inputs['Base Color'])
    pbs.inputs['Roughness'].default_value = .62
    if pbs.inputs['Metallic'].links:
        pnt.links.remove(pbs.inputs['Metallic'].links[0])
    pbs.inputs['Metallic'].default_value = 0.
    bpy.context.view_layer.update()
    PPB = prig.pose.bones
    head_w = prig.matrix_world @ PPB['Head'].head
    head_tail = prig.matrix_world @ PPB['Head'].tail
    print('SME02: pakcik head', tuple(round(x, 3) for x in head_w), flush=True)

    def bone_child(o, bone):
        mw = o.matrix_world.copy()
        o.parent = prig
        o.parent_type = 'BONE'
        o.parent_bone = bone
        bpy.context.view_layer.update()
        o.matrix_world = mw
    # songkok and spectacles follow the head bone
    dg = bpy.context.evaluated_depsgraph_get()
    ev = pbody.evaluated_get(dg)
    hv = [prig.matrix_world @ v.co if False else pbody.matrix_world @ v.co for v in ev.data.vertices]
    head_pts = [p for p in hv if p.z > head_w.z - .02 and abs(p.x - head_w.x) < .12 and abs(p.y - head_w.y) < .14]
    top_z = max(p.z for p in head_pts)
    front_y = min(p.y for p in head_pts if p.z > head_w.z + .06)
    print('SME02: pakcik head top', round(top_z, 3), 'front', round(front_y, 3), flush=True)
    sk = lathe('Pakcik songkok', (0, 0, 0), [(.0001, 0), (.098, 0), (.1, .004), (.1, .085), (.096, .09), (.0001, .092)],
               mat('Black velvet songkok', '121212', rough=.9, b='1e1e1e', scale=300), sides=48)
    sk.scale = (.95, 1.08, 1.)
    sk.location = (head_w.x, (front_y + .095), top_z - .05)
    sk.rotation_euler.x = math.radians(-6)
    bone_child(sk, 'Head')
    specs = []
    for s in (-1, 1):
        specs.append(tube(f'Pakcik spectacle rim {s}', [(head_w.x + s * .034 + .022 * math.cos(tau * j / 24), front_y - .012, top_z - .115 + .016 * math.sin(tau * j / 24)) for j in range(25)], .0012, black_print))
        specs.append(tube(f'Pakcik spectacle arm {s}', [(head_w.x + s * .056, front_y - .01, top_z - .11), (head_w.x + s * .072, front_y + .09, top_z - .105)], .0011, black_print))
    specs.append(tube('Pakcik spectacle bridge', [(head_w.x - .013, front_y - .012, top_z - .11), (head_w.x, front_y - .016, top_z - .106), (head_w.x + .013, front_y - .012, top_z - .11)], .0011, black_print))
    for o in specs:
        bone_child(o, 'Head')
    # pakcik head and finger poses: snapshot quaternions
    head_ml = PPB['Head'].matrix.copy()
    head_q0 = PPB['Head'].rotation_quaternion.copy()

    def head_q(yaw, pitch):
        R3 = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'X')
        M = head_ml.to_3x3()
        return head_q0 @ (M.inverted() @ R3 @ M).to_quaternion()
    # newspaper
    paper_root = empty('Newspaper pose')
    np_me = bpy.data.meshes.new('Newspaper sheet')
    W_, H_ = .58, .40

    def paper_y(x):
        return .02 * (1 - (2 * x / W_) ** 2)
    vs, fs = [], []
    nx, nz = 24, 14
    for i in range(nx + 1):
        for j in range(nz + 1):
            x = -W_ / 2 + W_ * i / nx
            vs.append((x, paper_y(x), -H_ / 2 + H_ * j / nz))
    for i in range(nx):
        for j in range(nz):
            a = i * (nz + 1) + j
            fs.append((a, a + nz + 1, a + nz + 2, a + 1))
    np_me.from_pydata(vs, [], fs)
    uvl = np_me.uv_layers.new()
    for poly in np_me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vco = np_me.vertices[np_me.loops[li].vertex_index].co
            uvl.data[li].uv = ((vco.x + W_ / 2) / W_, (vco.z + H_ / 2) / H_)
    paper = bpy.data.objects.new('Newspaper', np_me)
    link(paper)
    sol = paper.modifiers.new('Paper thickness', 'SOLIDIFY')
    sol.thickness = .0015
    pmat = bpy.data.materials.new('Newsprint')
    if pmat.node_tree is None:
        pmat.use_nodes = True
    nt = pmat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    uvn = nt.nodes.new('ShaderNodeTexCoord')
    sepn = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uvn.outputs['UV'], sepn.inputs[0])
    lines = nt.nodes.new('ShaderNodeTexWave')
    lines.wave_type = 'BANDS'
    lines.bands_direction = 'Y'
    lines.inputs['Scale'].default_value = 60.
    nt.links.new(uvn.outputs['UV'], lines.inputs['Vector'])
    cols = nt.nodes.new('ShaderNodeTexBrick')
    cols.inputs['Scale'].default_value = 1.
    noise2 = nt.nodes.new('ShaderNodeTexNoise')
    noise2.inputs['Scale'].default_value = 140.
    nt.links.new(uvn.outputs['UV'], noise2.inputs['Vector'])
    txtv = nt.nodes.new('ShaderNodeMath')
    txtv.operation = 'MULTIPLY'
    nt.links.new(lines.outputs['Fac'], txtv.inputs[0])
    nt.links.new(noise2.outputs['Fac'], txtv.inputs[1])
    # column gutters and the masthead band are blank
    gut = nt.nodes.new('ShaderNodeMath')
    gut.operation = 'PINGPONG'
    gut.inputs[1].default_value = .125
    nt.links.new(sepn.outputs['X'], gut.inputs[0])
    gutm = nt.nodes.new('ShaderNodeMath')
    gutm.operation = 'GREATER_THAN'
    gutm.inputs[1].default_value = .012
    nt.links.new(gut.outputs[0], gutm.inputs[0])
    band = nt.nodes.new('ShaderNodeMath')
    band.operation = 'LESS_THAN'
    band.inputs[1].default_value = .78
    nt.links.new(sepn.outputs['Y'], band.inputs[0])
    m1 = nt.nodes.new('ShaderNodeMath')
    m1.operation = 'MULTIPLY'
    nt.links.new(gutm.outputs[0], m1.inputs[0])
    nt.links.new(band.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath')
    m2.operation = 'MULTIPLY'
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(txtv.outputs[0], m2.inputs[1])
    rampn = nt.nodes.new('ShaderNodeValToRGB')
    rampn.color_ramp.elements[0].color = C.color('e4dfd2')
    rampn.color_ramp.elements[1].color = C.color('6b6860')
    rampn.color_ramp.elements[0].position, rampn.color_ramp.elements[1].position = .28, .55
    nt.links.new(m2.outputs[0], rampn.inputs['Fac'])
    nt.links.new(rampn.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .85
    np_me.materials.append(pmat)
    parent(paper, paper_root)
    mast = bpy.data.curves.new('Newspaper masthead', 'FONT')
    mast.body, mast.size, mast.align_x = 'KHABAR SABTU', .052, 'CENTER'
    mo = bpy.data.objects.new('Newspaper masthead', mast)
    link(mo)
    mo.location = (0, paper_y(0) - .003, H_ / 2 - .07)
    mo.rotation_euler = (math.pi / 2, 0, 0)
    mast.materials.append(black_print)
    parent(mo, paper_root)
    photo = C.mesh('Newspaper photo block', [(-.25, paper_y(-.25) - .0012, .02), (-.05, paper_y(-.05) - .0012, .02), (-.05, paper_y(-.05) - .0012, .12), (-.25, paper_y(-.25) - .0012, .12)], [(0, 1, 2, 3)], mat('photo', '57534c', b='8a857a', scale=60))
    parent(photo, paper_root)
    # stains where the splashes land (grow from the impact)
    for k, (th, p0, u, w) in enumerate(paper_hits):
        st = blob(f'Tea splash stain {k}', 30 + k)
        st.data.materials.clear()
        st.data.materials.append(mat('Tea stain', '8a5d33', rough=.5))
        st.rotation_euler.x = math.pi / 2
        st.location = (u, -.0019 + .03 * (1 - (2 * u / W_) ** 2) * 0, w)
        parent(st, paper_root)
        st.parent = paper_root
        st.matrix_parent_inverse = Matrix.Identity(4)
        st.location = (u, paper_y(u) - .0022, w)
        st.rotation_euler = (math.pi / 2, 0, 0)
        hit = th + .42
        sz = rng.uniform(.006, .013)
        bake(st, 'scale', [(f, ((sz * smooth((t - hit) / .08),) * 2 + (1.,))) for f, t in FR])
        # the flying drop that makes the stain
    reading = Matrix.Translation((PAKCIK_AT[0] + .02, PAKCIK_AT[1] - .40, 1.10)) @ Matrix.Rotation(math.radians(-8), 4, 'X')
    lowered = Matrix.Translation((PAKCIK_AT[0] - .02, PAKCIK_AT[1] - .48, TABLE_TOP + .012)) @ Matrix.Rotation(math.radians(-88), 4, 'X') @ Matrix.Rotation(math.radians(8), 4, 'Z')
    PKL = acts['pk_lower']
    flinch_t = paper_hits[0][0] + .42 if paper_hits else 45.

    def paper_matrix(t):
        jit = .006 * math.sin(t * 1.3) + .004 * math.sin(t * 2.9)
        fl = .03 * math.exp(-max(0, t - flinch_t) * 5) * (1 if t > flinch_t else 0)
        m = Matrix.Translation((0, fl, jit)) @ reading
        if t < PKL:
            return m
        u = smoother((t - PKL) / 1.1)
        a, b = m.to_translation(), lowered.to_translation()
        p = a.lerp(b, u)
        p.y -= .06 * math.sin(math.pi * u)
        return Matrix.Translation(p) @ m.to_quaternion().slerp(lowered.to_quaternion(), u).to_matrix().to_4x4()
    bake_matrix(paper_root, paper_matrix)
    # pakcik IK hands on the paper edges; right hand raises two fingers at the end
    pk_ik = {}
    for side, bone, sx in (('R', 'lowerarm_r', -1), ('L', 'lowerarm_l', 1)):
        tgt = empty(f'Pakcik IK hand {side}')
        pole = empty(f'Pakcik IK elbow pole {side}')
        pole.location = (PAKCIK_AT[0] + sx * .45, PAKCIK_AT[1] - .25, .35)
        c = PPB[bone].constraints.new('IK')
        c.target, c.pole_target, c.chain_count = tgt, pole, 2
        c.pole_angle = math.radians(-90)
        pk_ik[side] = (tgt, sx)
    FG = acts['pk_fingers']
    pk_hand_rest = {'R': V((PAKCIK_AT[0] - .17, PAKCIK_AT[1] - .25, .66)), 'L': V((PAKCIK_AT[0] + .17, PAKCIK_AT[1] - .25, .66))}
    two_up = V((PAKCIK_AT[0] - .22, PAKCIK_AT[1] - .30, 1.17))   # v3: forearm up, beside the chest
    for side, (tgt, sx) in pk_ik.items():
        ser = []
        for f, t in FR:
            edge = paper_matrix(t) @ V((sx * (W_ / 2 - .03), .03, -.04))
            if side == 'R' and t > FG - .5:
                u = smoother((t - FG + .5) / .6)
                p = edge.lerp(two_up, u) if t < PKL + 1.1 else (pk_hand_rest['R'] if False else edge).lerp(two_up, u)
            else:
                p = edge
            ser.append((f, tuple(p)))
        bake(tgt, 'location', ser)
    # head: reading (down), look at mug, look up at the fan, back
    hq = []
    prev = None
    for f, t in FR:
        yaw, pitch = 0., .12
        if t > PKL - .2:
            u = smooth((t - PKL + .2) / .6)
            yaw, pitch = lerp(0, .25, u), lerp(.12, .38, u)
        if t > acts['pk_look']:
            u = smooth((t - acts['pk_look']) / .6)
            yaw, pitch = lerp(yaw, .05, u), lerp(pitch, -.55, u)
        if t > FG + .9:
            u = smooth((t - FG - .9) / .7)
            yaw, pitch = lerp(yaw, -.35, u), lerp(pitch, .02, u)
        if flinch_t < t < flinch_t + 1.2:
            pitch += -.12 * math.sin(math.pi * (t - flinch_t) / 1.2)
        q = head_q(yaw, pitch)
        if prev is not None and prev.dot(q) < 0:
            q = -q
        prev = q
        hq.append((f, tuple(q)))
    bake(prig, 'pose.bones["Head"].rotation_quaternion', hq)
    # two fingers: index and middle straighten, the rest curl
    for fing in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        for j in (1, 2, 3):
            bn = f'{fing}_{j:02d}_r'
            if bn not in PPB:
                continue
            pb = PPB[bn]
            q0 = pb.rotation_quaternion.copy()
            rest_q = pb.bone.matrix_local.to_quaternion()
            if fing in ('index', 'middle'):           # v3: straight, a little apart
                q1 = Quaternion((1, 0, 0, 0))
            else:                                       # v3: curl about the bone's local Z (tested on this rig)
                q1 = Quaternion((0, 0, 1), math.radians(-(80 if fing != 'thumb' else 40)))
            ser = []
            for f, t in FR:
                u = smooth((t - FG + .1) / .35)
                ser.append((f, tuple(q0.slerp(q1, u))))
            bake(prig, f'pose.bones["{bn}"].rotation_quaternion', ser)
    print('SME02: pakcik built', flush=True)

    # ================================================================ LIGHT AND SKY
    try:
        AL.set_hdri('kiara_1_dawn', strength=.30, rotation_deg=200., background_strength=.75, scene=scene)
    except Exception as exc:
        print('SME02: HDRI missing', exc, flush=True)

    def light(name, kind, at, aim, energy, color, size):
        d = bpy.data.lights.new(name, kind)
        d.energy, d.color = energy, color
        if kind == 'SUN':
            d.angle = size
        elif kind == 'AREA':
            d.size = size
        else:
            d.shadow_soft_size = size
        o = bpy.data.objects.new(name, d)
        link(o)
        o.location = at
        o.rotation_euler = (V(aim) - V(at)).to_track_quat('-Z', 'Y').to_euler()
        return d
    light('Saturday morning sun', 'SUN', (-4, -2.0, 2.6), (0, .2, .6), 5.0, (1., .74, .48), math.radians(1.6))
    sf = light('Open shopfront skylight', 'AREA', (-2.1, -.8, 1.6), (1., -.6, 1.2), 240., (.86, .92, 1.), 2.6)
    sf.shape, sf.size_y = 'RECTANGLE', 2.8
    light('Tube light fill · rig', 'AREA', (1.1, -.6, CEIL - .1), (1.2, -.1, 1.4), 70., (1., .97, .92), 1.3)
    light('Tube light fill · room', 'AREA', (.0, -1.6, CEIL - .1), (0, -1.6, 0), 80., (1., .97, .92), 2.0)
    light('Counter bounce', 'AREA', (2.6, .4, 2.3), (2.6, 1.4, .9), 70., (1., .9, .78), 1.4)
    light('Camera-side soft fill', 'AREA', (1.2, -2.6, 1.6), (1.1, 0, 1.4), 25., (1., .95, .9), 2.2)
    light('Warm key on the pour', 'AREA', (.35, -.75, 2.3), (1.25, MY, 1.65), 55., (1., .80, .6), .5)
    vs = scene.view_settings
    vs.view_transform = 'AgX'
    vs.look = 'AgX - Punchy' if 'AgX - Punchy' in [i.identifier for i in vs.bl_rna.properties['look'].enum_items] else 'None'
    vs.exposure = -.45
    scene['q_exposure'] = vs.exposure

    # ================================================================ CAMERA (one take, eased moves, motivated whips)
    cd = bpy.data.cameras.new('Kedai kopi camera')
    cam = bpy.data.objects.new('Kedai kopi camera', cd)
    link(cam)
    cd.sensor_fit, cd.sensor_height = 'VERTICAL', 36.
    cd.clip_start = .02
    cd.dof.use_dof = True
    cd.dof.aperture_blades = 9
    aim = empty('Camera aim')
    cd.dof.focus_object = aim
    tr = cam.constraints.new('TRACK_TO')
    tr.target, tr.track_axis, tr.up_axis = aim, 'TRACK_NEGATIVE_Z', 'UP_Y'
    cd.shift_y = -.07
    scene.camera = cam
    # v3 framing: the pour sits in the centre of every test beat, against the cream wall, Bar as a back layer
    HOOK = ((1.72, -.78, 1.22), (1.00, -.05, 1.90), 24., 4.5)
    HOOK2 = ((1.70, -.80, 1.23), (1.01, -.05, 1.91), 24., 4.5)
    HERO = ((1.98, -.74, 1.52), (1.22, MY, 1.64), 40., 4.)                 # recurring test angle (front-right)
    HERO2 = ((1.96, -.76, 1.53), (1.22, MY, 1.65), 40., 4.)
    HERO_WIDE = ((2.12, -1.10, 1.36), (1.26, MY, 1.38), 30., 5.)            # same axis, pulled back to the table
    HERO_WIDE2 = ((2.10, -1.12, 1.37), (1.26, MY, 1.39), 30., 5.)
    BAR_ACT = ((.50, -.50, 1.95), (1.27, .08, 1.62), 34., 4.5)              # hands at the rig, Bar's face in 3/4
    BAR_ACT2 = ((.54, -.54, 1.92), (1.27, .08, 1.60), 34., 4.5)
    hd_at = top_mug_matrix(acts['handle'] + .6) @ V((-.071, 0, .05))
    cr_m = top_mug_matrix(64.95)
    crack_at = cr_m @ V((MUG_R * math.cos(math.radians(-55)), MUG_R * math.sin(math.radians(-55)), MUG_H - .028))
    crack_n = (cr_m.to_3x3() @ V((math.cos(math.radians(-55)), math.sin(math.radians(-55)), 0))).normalized()
    stop_at = stopper_matrix(64.95).to_translation()
    crack_aim = crack_at.lerp(stop_at, .30)
    crack_cam = crack_aim + (V((crack_n.x, crack_n.y, 0)).normalized() * .30 + V((0, -.06, .05)))
    print('SME02 v3 crack shot: crack', tuple(round(x, 3) for x in crack_at), 'stop', tuple(round(x, 3) for x in stop_at),
          'cam', tuple(round(x, 3) for x in crack_cam), flush=True)
    a = acts
    marks = [
        (0.0, *HOOK),
        (2.9, *HOOK2),
        (4.7, (2.30, -3.05, 1.52), (.85, .30, 1.55), 26., 7.),           # pull back: the kedai kopi, Bar walks in
        (6.6, (2.10, -2.80, 1.40), (.80, .25, 1.66), 26., 7.),           # v3: foreground table, rig, Bar, pakcik
        (8.4, (1.95, -2.62, 1.44), (.80, .15, 1.78), 26., 7.),
        (9.4, (1.05, -1.55, 1.95), (.18, -.05, 2.55), 30., 5.),          # tilt to the spool on the hub
        (10.4, (1.35, -1.35, 2.05), (1.05, -.06, 2.42), 32., 5.),        # along the cord
        (11.5, (1.85, -1.05, 2.02), (1.52, -.06, 2.05), 34., 4.),        # crank and rod
        (12.7, (1.70, -.95, 1.70), (1.25, MY, 1.72), 38., 4.),           # beam to the mugs
        (14.0, *HERO_WIDE),                                              # b3 the miss
        (17.2, *HERO_WIDE2),
        (18.3, *BAR_ACT),                                                # fan stops, Bar retie
        (a['retie'] + 1.4, *BAR_ACT2),
        (a['e1_on'] + .4, *HERO_WIDE),                                   # pendulum spills
        (a['e2_off'] - .1, *HERO_WIDE2),
        (a['clamp'] - .2, *BAR_ACT),
        (a['clamp'] + 2.1, *BAR_ACT2),
        (a['e2_on'] + .45, *HERO),                                       # every drop goes in
        (32.6, *HERO2),
        (33.3, (1.40, -.30, 1.70), (K1x, MY, K1_rim - .02), 40., 3.),     # down into the flat tea
        (34.6, (1.38, -.28, 1.68), (K1x, MY, K1_rim - .02), 40., 3.),
        (35.2, (K1x - .19, -.43, K1_rim - .03), (K1x, MY, K1_rim - .04), 45., 4.),   # cutaway
        (a['cut_out'] - .1, (K1x - .20, -.44, K1_rim - .026), (K1x, MY, K1_rim - .04), 45., 4.),
        (a['cut_out'] + .5, *BAR_ACT),                                   # Bar extends the beam
        (a['extend'] + 1.6, *BAR_ACT2),
        (a['e3_on'] + .5, *HERO),                                        # foam rises
        (a['splash0'] + .3, (1.45, -.70, 1.62), (.55, .55, 1.25), 26., 5.),      # v3: pour near, paper behind
        (a['e4_off'] - .2, (1.43, -.71, 1.62), (.54, .55, 1.25), 26., 5.),
        (a['e4_off'] + .5, (.30, -2.20, 1.50), (.95, .20, 1.90), 28., 6.),      # off, wait for the blades
        (a['e4_on'] + .1, (.32, -2.18, 1.50), (.98, .20, 1.85), 28., 6.),
        (a['e4_on'] + .9, *HERO),                                        # notch 1: smooth stream
        (51.6, *HERO2),
        (a['handle'] - .3, tuple(hd_at + V((-.30, -.34, .12))), tuple(hd_at + V((.02, 0, -.02))), 40., 3.5),  # hot handle
        (a['hold'] + 1.9, tuple(hd_at + V((-.31, -.35, .11))), tuple(hd_at + V((.02, 0, -.02))), 40., 3.5),
        (a['e5_on'] + .5, *HERO),                                        # clink
        (a['e6_off'] - .3, *HERO2),
        (a['e6_off'] + .35, tuple(crack_cam), tuple(crack_aim), 40., 4.),   # v3: crack legible, rubber stop beside it
        (65.6, tuple(crack_cam + V((.006, .01, -.004))), tuple(crack_aim), 40., 4.),
        (a['stopper'] + .1, *BAR_ACT),
        (a['stopper'] + 1.3, *BAR_ACT2),
        (a['e6_on'] + .4, *HERO),                                        # soft stop, no contact
        (a['e7_off'] + .3, *HERO2),
        (a['serve'] - .3, (1.36, -.42, 1.72), (K2x, MY, K2_rim - .02), 40., 3.5),  # foam
        (a['serve'] + 1.1, (1.78, -1.10, 1.22), (.45, .55, 1.08), 28., 6.),      # v3: rig table front, Bar, pakcik back
        (a['serve'] + 3.0, (1.55, -1.15, 1.22), (.25, .50, 1.05), 30., 6.),
        (a['pk_look'] - .3, (.20, -.12, 1.24), (-.08, .72, 1.20), 40., 3.5),     # pakcik, kopi O
        (a['pk_fingers'] + 1.5, (.19, -.13, 1.24), (-.09, .72, 1.20), 40., 3.5),
        (79.9, (.20, -.14, 1.25), (-.08, .72, 1.21), 40., 3.5),
        (80.8, *HOOK),
        (83.0, *HOOK2),
    ]
    marks.sort(key=lambda m: m[0])
    cam.location = marks[0][1]
    for tk, cpos, apos, lens, fst in marks:
        cam.location = cpos
        cam.keyframe_insert('location', frame=frame(tk))
        aim.location = apos
        aim.keyframe_insert('location', frame=frame(tk))
        cd.lens = lens
        cd.keyframe_insert('lens', frame=frame(tk))
        cd.dof.aperture_fstop = fst
        cd.dof.keyframe_insert('aperture_fstop', frame=frame(tk))
    scene['q_camera_marks'] = [[round(m[0], 2), *m[1], *m[2], m[3]] for m in marks]
    cam['q_airborne'] = True

    # ================================================================ probe tags and the end
    for o in scene.objects:
        if o.name.startswith(('Tea droplet', 'Entrained bubble', 'Steam puff', 'Tea stream')):
            o['q_airborne'] = True
            o['q_contact_ok'] = True
    for o in [top['root'], bot['root'], spare['root'], hose_root, stopper_root]:
        o['q_airborne'] = True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, 100
    scene.render.fps = FPS
    scene['q_acts'] = {k: round(v, 3) for k, v in acts.items()}
    scene['q_dials'] = [[round(t, 3), n] for t, n in PL['dials']]
    scene.frame_set(1)
    print('SME02 v3 build complete; acts:', {k: round(v, 2) for k, v in acts.items()}, flush=True)
    return scene


if __name__ == '__main__':
    if 'bpy' not in sys.modules:
        if os.name == 'nt' and BLENDER_WIN.is_dir():
            os.environ['PATH'] = str(BLENDER_WIN) + os.pathsep + os.environ.get('PATH', '')
        if '--prepare-only' in sys.argv:
            import shutil
            import subprocess
            preview = '--preview' in sys.argv
            script = Path(__file__).resolve()
            folder = _working_dir(script, preview)
            (folder / 'frames').mkdir(parents=True, exist_ok=True)
            blender = shutil.which('blender') or str(BLENDER_WIN / 'blender.exe')
            subprocess.run([blender, '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
                            '-P', str(script), '--', *(['--preview'] if preview else []), '--prepare'], check=True)
            (folder / 'sources.sha256').write_text(_source_digest(script))
            print('prepared', folder / 'timeline.blend', flush=True)
            sys.exit(0)
    _launch(Path(__file__).resolve(), build, SECONDS)
