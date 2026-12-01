"""Mac-side verification for build_sme01_v5 (never saves the timeline).

  Blender -b out_v5/preview/timeline.blend -P verify_v5.py -- stills --times 1.5 8.5 --engine EEVEE --res 1080 1920 --out out_v5/stills
  Blender -b out_v5/preview/timeline.blend -P verify_v5.py -- proxy --res 540 960 --step 3 --engine MAP --out out_v5/proxy
  Blender -b out_v5/preview/timeline.blend -P verify_v5.py -- pops --range 1 1992 --out out_v5/checks/pops.json
  Blender -b out_v5/preview/timeline.blend -P verify_v5.py -- probe --every 24 --out out_v5/checks/probe.json
  Blender -b out_v5/preview/timeline.blend -P verify_v5.py -- bench --time 45.7 --out out_v5/checks/bench.png
"""
import argparse
import json
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(HERE.parents[2] / 'pipeline' / 'quality')]
import build_sme01_v5 as B  # noqa: E402  (patches reel_v4_render in-process)
import arrive  # noqa: E402
import probe  # noqa: E402

FPS = 24


def frame(t):
    return 1 + round(t * FPS)


def setup(scene, engine, w, h, samples, final=True):
    B._configure(scene, not final, False, engine)
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.use_simplify = False
    scene.cycles.texture_limit_render = '2048'
    if engine == 'CYCLES':
        scene.cycles.samples = samples
        scene.cycles.adaptive_threshold = .03 if samples >= 32 else .1
    else:
        scene.eevee.taa_render_samples = samples
    scene.render.use_motion_blur = samples >= 32


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['stills', 'proxy', 'pops', 'probe', 'bench', 'batch'])
    ap.add_argument('--times', nargs='*', type=float, default=[])
    ap.add_argument('--engine', default='EEVEE')
    ap.add_argument('--res', nargs=2, type=int, default=[1080, 1920])
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--step', type=int, default=3)
    ap.add_argument('--range', nargs=2, type=int)
    ap.add_argument('--every', type=int, default=24)
    ap.add_argument('--min-dist', type=float, default=.12)
    ap.add_argument('--time', type=float, default=45.7)
    ap.add_argument('--rt-scale', default=None, help="EEVEE ray-tracing resolution scale, e.g. '2' for half")
    ap.add_argument('--no-mblur', action='store_true')
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    scene = bpy.context.scene
    out = Path(a.out)
    if a.mode == 'stills':
        out.mkdir(parents=True, exist_ok=True)
        for t in a.times:
            f = frame(t)
            e = B.engine_at(f) if a.engine == 'MAP' else a.engine
            setup(scene, e, *a.res, a.samples)
            scene.frame_set(f)
            scene.render.filepath = str(out / f'KBD_v5_{t:05.2f}_{e[0]}.png')
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f'STILL t={t} f={f} {e} {time.time() - t0:.1f}s', flush=True)
    elif a.mode == 'proxy':
        out.mkdir(parents=True, exist_ok=True)
        lo, hi = a.range or (1, scene.frame_end)
        frames = list(range(lo, hi + 1, a.step))
        segs = []
        for n in frames:
            e = B.engine_at(n) if a.engine == 'MAP' else a.engine
            if segs and segs[-1][2] == e:
                segs[-1][1] = n
            else:
                segs.append([n, n, e])
        for s0, s1, e in segs:
            setup(scene, e, *a.res, a.samples, final=False)
            scene.render.use_motion_blur = False
            scene.frame_start, scene.frame_end, scene.frame_step = s0, s1, a.step
            scene.render.filepath = str(out / 'f_')
            scene.render.use_overwrite = False
            t0 = time.time()
            bpy.ops.render.render(animation=True)
            print(f'PROXY {e} {s0}..{s1} {time.time() - t0:.1f}s', flush=True)
    elif a.mode == 'batch':
        # master settings (motion blur on) over a consecutive range, timed as one animation job
        out.mkdir(parents=True, exist_ok=True)
        lo, hi = a.range
        e = a.engine
        setup(scene, e, *a.res, a.samples)
        scene.render.use_motion_blur = not a.no_mblur
        if a.rt_scale and hasattr(scene.eevee, 'ray_tracing_options'):
            scene.eevee.ray_tracing_options.resolution_scale = a.rt_scale
        scene.frame_start, scene.frame_end, scene.frame_step = lo, hi, 1
        scene.render.filepath = str(out / 'f_')
        t0 = time.time()
        bpy.ops.render.render(animation=True)
        dt = time.time() - t0
        print(f'BATCH {e} {a.res[0]}x{a.res[1]} {a.samples}spp rt={a.rt_scale or 1} mblur={not a.no_mblur} frames {lo}..{hi}: {dt:.1f}s, {dt / (hi - lo + 1):.2f} s/frame', flush=True)
    elif a.mode == 'pops':
        scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
        lo, hi = a.range or (1, scene.frame_end)
        rep = arrive.check_pops(scene, lo, hi, report_path=str(out), verbose=False)
        print('POPS', 'PASS' if rep['pass'] else 'FAIL', len(rep['flagged']), flush=True)
        for k, v in sorted(rep['flagged'].items()):
            print('  ', k, [(e.get('frame'), e.get('kind') or e.get('type')) for e in v][:8])
    elif a.mode == 'probe':
        scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
        frames = list(range(1, scene.frame_end + 1, a.every))
        rep = probe.run_all(scene, frames=frames, min_dist=a.min_dist, report_path=str(out), verbose=False)
        s = rep['summary']
        print('PROBE', 'PASS' if rep['pass'] else 'FAIL', 'camera', len(s['camera_issue_frames']),
              'floating', len(s['floating_objects']), 'pairs', len(s['interpenetrating_pairs']), flush=True)
        print(json.dumps(s)[:4000])
    elif a.mode == 'bench':
        out.parent.mkdir(parents=True, exist_ok=True)
        setup(scene, 'CYCLES', 1080, 1920, B.CYCLES_SAMPLES)
        scene.frame_set(frame(a.time))
        scene.render.filepath = str(out)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'BENCH cycles 1080x1920 {B.CYCLES_SAMPLES}spp t={a.time} {time.time() - t0:.1f}s', flush=True)


main()
