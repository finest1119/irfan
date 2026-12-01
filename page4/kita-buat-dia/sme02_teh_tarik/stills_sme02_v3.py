"""Stills from the prepared SME-02 v3 timeline, each with the engine its beat uses in the master (ENGINE_MAP).

blender -b out_v3/full/timeline.blend --factory-startup --disable-autoexec --python-exit-code 1 \
        -P stills_sme02_v3.py -- <out_dir> [--pct 100] [--engine CYCLES|EEVEE] <t1> <t2> ...

Cycles: OptiX, 64 spp adaptive + OIDN. EEVEE: 16 spp. Writes still_<frame>_<t>s.png and a timing line per still.
"""
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_sme02_v3 as B  # noqa: E402  (patches reel_v4_render; does not launch)

argv = sys.argv[sys.argv.index('--') + 1:]
out = Path(argv.pop(0))
pct, force = 100, None
while argv and argv[0].startswith('--'):
    flag = argv.pop(0)
    if flag == '--pct':
        pct = int(argv.pop(0))
    elif flag == '--engine':
        force = argv.pop(0)
times = [float(t) for t in argv]
scene = bpy.context.scene
out.mkdir(parents=True, exist_ok=True)
log = open(out / 'stills_log.txt', 'a', encoding='utf-8')
for t in times:
    eng = force or B.engine_at_t(t)
    B._configure(scene, False, False, eng)
    scene.render.resolution_percentage = pct
    f = B.frame(t)
    scene.frame_set(f)
    scene.render.filepath = str(out / ('still_%04d_%05.2fs.png' % (f, t)))
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    spp = scene.cycles.samples if eng == 'CYCLES' else scene.eevee.taa_render_samples
    line = 'frame %d  t=%.2f s  %s/%s %d spp  %.1f s  (%d%%)' % (f, t, eng, scene.cycles.device, spp, time.time() - t0, pct)
    print(line, flush=True)
    log.write(line + '\n')
    log.flush()
