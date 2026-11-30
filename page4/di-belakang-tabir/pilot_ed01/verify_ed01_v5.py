"""Mac verification for build_ed01_v5.py. Opens out_v5/preview/timeline.blend IN MEMORY (never saves) and runs one
mode per Blender call:

  B=/Applications/Blender.app/Contents/MacOS/Blender; T=out_v5/preview/timeline.blend
  $B -b $T --disable-autoexec -P verify_ed01_v5.py -- stills  [--times 0.72 2.2 ...] [--res 1080 1920]
  $B -b $T --disable-autoexec -P verify_ed01_v5.py -- pops                       (check_pops 1..2016, cuts whitelisted)
  $B -b $T --disable-autoexec -P verify_ed01_v5.py -- camera                     (camera clearance, every 6 frames)
  $B -b $T --disable-autoexec -P verify_ed01_v5.py -- probe                      (floating + interpenetration, v5 parts)
  $B -b $T --disable-autoexec -P verify_ed01_v5.py -- preview [--range a b]      (540x960, every 3rd frame, hybrid)
  $B -b $T --disable-autoexec -P verify_ed01_v5.py -- vram --frame 900           (Cycles master settings, 1 frame)
Stills use the per-beat engine map at master settings (EEVEE 64 spp / Cycles 64 spp adaptive + OIDN).
"""
import argparse
import json
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(HERE.parents[2] / 'pipeline' / 'quality')]
import build_ed01_v5 as B  # noqa: E402
import arrive  # noqa: E402
import probe  # noqa: E402

OUT = HERE / 'out_v5'
PREFLIGHT = [0.72, 2.2, 4.9, 8.7, 20.5, 32.5, 43, 53, 55.6, 62.5, 72.5, 81]
MIDS = [12.3, 19.0, 23.1, 36.4]
TOUCHED = ('v5_prop', 'Hypothesis', 'Inclined debris rack bar', 'Welded rack crossbar', 'Dark wet witness',
           'Damp wall', 'Overflow only above', 'Hujan tadi • low outlet', 'Inflow from terrace drains',
           'Same rainfall pulse', 'Air fleck', 'Twin replay • retained peak', 'Runoff from the open shoe',
           'Storage between gauge', 'Downstream tailwater', 'Interlocking fractured riprap', 'Twin replay',
           'Culvert lip', 'Wet stain below', 'Foam boil', 'Damp wall')


def log(*a):
    print('[v5verify]', *a, flush=True)


def setup(scene, engine, res, samples=None, preview=False):
    B.configure(scene, False, False, engine)
    scene.render.use_simplify = False
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.image_settings.file_format = 'PNG'
    if samples:
        if engine == 'CYCLES':
            scene.cycles.samples = samples
            scene.cycles.adaptive_threshold = .05 if preview else .028
            scene.cycles.max_bounces = 6 if preview else 12
        else:
            scene.eevee.taa_render_samples = samples
    if preview:
        scene.render.use_motion_blur = False


def touched(o):
    a = o
    while a is not None:
        if a.name.startswith(TOUCHED):
            return True
        a = a.parent
    return False


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('mode')
    ap.add_argument('--times', nargs='*', type=float)
    ap.add_argument('--res', nargs=2, type=int, default=[1080, 1920])
    ap.add_argument('--range', nargs=2, type=int)
    ap.add_argument('--frame', type=int, default=900)
    ap.add_argument('--samples', type=int)
    ap.add_argument('--engine', choices=['CYCLES', 'EEVEE'])
    ap.add_argument('--tag', default='')
    a = ap.parse_args(argv)
    scene = bpy.context.scene
    cuts = list(B.CUT_FRAMES)
    if a.mode == 'stills':
        d = OUT / 'stills'
        d.mkdir(parents=True, exist_ok=True)
        rows = []
        for t in (a.times or PREFLIGHT + MIDS):
            f = B.frame(t)
            eng = a.engine or B.engine_at(f)
            setup(scene, eng, a.res, a.samples)
            scene.frame_set(f)
            scene.render.filepath = str(d / f'DBT_v5_{t:05.2f}{a.tag}.png')
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            rows.append(dict(t=t, frame=f, engine=eng, camera=scene.camera.name, seconds=round(time.time() - t0, 1)))
            log(rows[-1])
        (d / ('stills_%dx%d.json' % tuple(a.res))).write_text(json.dumps(rows, indent=1))
    elif a.mode == 'pops':
        rep = arrive.check_pops(scene, 1, 2016, whitelist_frames=cuts, report_path=str(OUT / 'check_pops_v5.json'))
        log('pops', rep['pass'], {k: len(v) for k, v in rep['flagged'].items()})
    elif a.mode == 'camera':
        fr = list(range(1, 2017, 6)) + [c for c in cuts] + [c - 1 for c in cuts[1:]]
        res = probe.camera_clearance(scene, None, sorted(set(fr)))
        (OUT / 'probe_camera_v5.json').write_text(json.dumps(res, indent=1, default=str))
        log('camera issues', len(res), sorted({e['frame'] for e in res})[:40])
    elif a.mode == 'probe':
        frames = sorted({(f0 + f1) // 2 for f0, f1 in zip(cuts, cuts[1:] + [2017])} | {B.frame(t) for t in PREFLIGHT})
        mine = [o for o in scene.objects if o.type == 'MESH' and touched(o)]
        flo = [e for e in probe.floating_objects(scene, frames) if touched(bpy.data.objects[e['object']])]
        # interpenetration: v5 parts against anything their bbox meets at the sampled frames
        pairs = set()
        meshes = [o for o in scene.objects if o.type == 'MESH']
        for f in frames:
            scene.frame_set(f)
            deps = bpy.context.evaluated_depsgraph_get()
            boxes = {o.name: arrive.world_bbox(o, scene, deps) for o in meshes}
            for m in mine:
                lo, hi = boxes[m.name]
                for o in meshes:
                    if o is m or (touched(o) and o.name < m.name and o in mine):
                        continue
                    l2, h2 = boxes[o.name]
                    if all(lo[i] <= h2[i] and l2[i] <= hi[i] for i in range(3)):
                        pairs.add(tuple(sorted((m.name, o.name))))
        pen = probe.interpenetration(scene, frames, pairs=sorted(pairs))
        rep = dict(frames=frames, n_pairs_tested=len(pairs), floating=flo, interpenetration=pen,
                   floating_objects=sorted({e['object'] for e in flo}),
                   pairs_flagged=sorted({f"{e['a']}<->{e['b']}" for e in pen}))
        (OUT / 'probe_v5.json').write_text(json.dumps(rep, indent=1, default=str))
        log('floating', rep['floating_objects'])
        log('pairs', len(pairs), 'flagged', rep['pairs_flagged'])
    elif a.mode == 'preview':
        d = OUT / ('preview_proxy' if a.engine else 'preview_low') / 'frames'
        d.mkdir(parents=True, exist_ok=True)
        lo, hi = a.range or (1, 2016)
        res = (270, 480) if a.engine else (540, 960)        # --engine EEVEE = fast motion proxy (all EEVEE, 270x480)
        t0 = time.time()
        n = 0
        runs = [(lo, hi, a.engine)] if a.engine else B.engine_runs(lo, hi, 3)
        for s0, s1, eng in runs:
            setup(scene, eng, res, a.samples or (16 if eng == 'EEVEE' else 12), preview=True)
            scene.frame_start, scene.frame_end, scene.frame_step = s0, s1, 3
            scene.render.filepath = str(d / 'f_')
            bpy.ops.render.render(animation=True)
            n += len(range(s0, s1 + 1, 3))
            log(f'{s0}..{s1} {eng} done, {n} frames, {(time.time() - t0) / n:.2f} s/frame')
    elif a.mode == 'probeall':
        frames = sorted({(f0 + f1) // 2 for f0, f1 in zip(cuts, cuts[1:] + [2017])})
        t0 = time.time()
        rep = probe.run_all(scene, frames=frames, report_path=str(OUT / 'probe_runall_v5.json'), verbose=False)
        sm = rep['summary']
        log('run_all', len(frames), 'frames', f'{time.time() - t0:.0f} s', 'camera frames', sm['camera_issue_frames'],
            'floating', len(sm['floating_objects']), 'pairs', len(sm['interpenetrating_pairs']))
    elif a.mode == 'drivers':
        # Runs under --disable-autoexec like the launcher: every driver must be a simple expression, and the
        # driven values must actually change over time.
        ids = list(bpy.data.objects) + list(bpy.data.shape_keys) + list(bpy.data.materials) + list(bpy.data.worlds)
        ids += [m.node_tree for m in bpy.data.materials if m.node_tree]
        total = bad = 0
        for idb in ids:
            ad = getattr(idb, 'animation_data', None)
            for fc in (ad.drivers if ad else []):
                total += 1
                if fc.driver.type == 'SCRIPTED' and not fc.driver.is_simple_expression:
                    bad += 1
                    log('NON-SIMPLE', idb.name, fc.data_path, fc.driver.expression)
        probes = {'Rain over the row': ('location', 2), 'Catchlight in outlet runoff': ('location', 0),
                  'Last bead at the soldered lap': ('location', 2), 'Hujan tadi • low outlet': ('scale', 0),
                  'Storage between gauge and outlet': ('scale', 2), 'Inflow from terrace drains': ('scale', 0)}
        out = {}
        for name, (path, i) in probes.items():
            vals = []
            for f in (1, 12, 30, 120, 600, 700, 1100):
                scene.frame_set(f)
                ob = bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
                vals.append(round(getattr(ob, path)[i], 4))
            out[name] = vals
        log('drivers', total, 'non-simple', bad, json.dumps(out))
        (OUT / 'drivers_v5.json').write_text(json.dumps(dict(total=total, non_simple=bad, samples=out), indent=1))
    elif a.mode == 'vram':
        setup(scene, 'CYCLES', (1080, 1920))
        scene.frame_set(a.frame)
        stats = []

        def grab(sc, *_):
            try:
                stats.append(bpy.app.handlers and sc.statistics(bpy.context.view_layer))
            except Exception:
                pass
        scene.render.filepath = str(OUT / f'vram_f{a.frame}.png')
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        log('cycles master frame', a.frame, scene.camera.name, f'{time.time() - t0:.1f} s')


main()
