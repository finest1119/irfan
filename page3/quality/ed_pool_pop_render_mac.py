"""Mac local final render for ED Pool Pop (chief, 3 Dec 2026).
blender -b output/ed-pool-pop/pool_pop.blend -P page3/quality/ed_pool_pop_render_mac.py -- START END ENGINE
Renders frames START..END (inclusive) to output/ed-pool-pop/frames/####.png, skipping frames that already exist.
ENGINE = eevee | cycles (Cycles uses Metal GPU, CPU fallback, denoise)."""
import bpy, os, sys
a = sys.argv[sys.argv.index('--') + 1:]
start, end, engine = int(a[0]), int(a[1]), a[2]
s = bpy.context.scene
out = os.path.abspath('output/ed-pool-pop/frames')
os.makedirs(out, exist_ok=True)
if engine == 'cycles':
    s.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'METAL'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        s.cycles.device = 'GPU'
    except Exception:
        s.cycles.device = 'CPU'
    s.cycles.use_denoising = True
else:
    s.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
s.render.image_settings.file_format = 'PNG'
for f in range(start, end + 1):
    p = os.path.join(out, '%04d.png' % f)
    if os.path.exists(p) and os.path.getsize(p) > 0:
        continue
    s.frame_set(f)
    s.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print('FRAME_DONE', f, flush=True)
