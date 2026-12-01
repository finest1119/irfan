"""Stills from the prepared SME-02 v1 timeline (EEVEE, master settings from build_sme02_v1._configure).

blender -b out_v1/full/timeline.blend --factory-startup --disable-autoexec --python-exit-code 1 \
        -P stills_sme02_v1.py -- <out_dir> [--pct 100] [--samples 16] <t1> <t2> ...

Writes still_<frame>_<t>s.png and appends a timing line per still to <out_dir>/stills_log.txt.
"""
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_sme02_v1 as B  # noqa: E402  (patches reel_v4_render; does not launch)

argv = sys.argv[sys.argv.index('--') + 1:]
out = Path(argv.pop(0))
pct, samples = 100, B.EEVEE_SAMPLES
while argv and argv[0].startswith('--'):
    flag = argv.pop(0)
    if flag == '--pct':
        pct = int(argv.pop(0))
    elif flag == '--samples':
        samples = int(argv.pop(0))
times = [float(t) for t in argv]
scene = bpy.context.scene
B._configure(scene, False, False)
scene.render.resolution_percentage = pct
scene.eevee.taa_render_samples = samples
out.mkdir(parents=True, exist_ok=True)
log = open(out / 'stills_log.txt', 'a', encoding='utf-8')
print(f'EEVEE {scene.render.engine} {samples} spp {scene.render.resolution_x}x{scene.render.resolution_y} @ {pct}%', flush=True)
for t in times:
    f = B.frame(t)
    scene.frame_set(f)
    scene.render.filepath = str(out / ('still_%04d_%05.2fs.png' % (f, t)))
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    line = 'frame %d  t=%.2f s  %.1f s  (%d spp, %d%%)' % (f, t, time.time() - t0, samples, pct)
    print(line, flush=True)
    log.write(line + '\n')
    log.flush()
