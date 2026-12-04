"""Render v2 G2 stills (and optionally the clip range) on the Mac GPU. One job.
blender -b v2/scene.blend -P render_v2.py -- stills [S05 ...] | clip START END
"""
import sys, math, time
from pathlib import Path
import bpy, json
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
scene = bpy.context.scene
out = Path(bpy.data.filepath).parent
fps = 30
def F(t): return 1 + math.ceil(round(t * fps, 6))
STILLS = {'S01': 2.30, 'S03': 14.55, 'S05': 37.00, 'S07': 56.22, 'S09': 77.75,
          'S11': 100.62, 'S13': 117.80, 'S14': 128.80}
# v2.1: S03 buka-raga still (hens hopping out) and a hen close-up QC still on the S07 perch
_w = out / 'voice/words.json'
_w = _w if _w.exists() else out.parent / 'g2/voice/words.json'
T_OPEN = next(w['start'] for w in json.loads(_w.read_text()) if w['panel'] == 3 and w['text'] == 'buka')
STILLS['S03b'] = round(T_OPEN + .80, 2)
STILLS['HEN'] = 60.40
def hen_close():
    cam = scene.camera
    if cam.animation_data: cam.animation_data_clear()
    if cam.data.animation_data: cam.data.animation_data_clear()
    hens = [bpy.data.objects[f'Ayam {i}'] for i in range(1, 6)]
    tgt = sum((h.matrix_world.translation for h in hens[1:4]), Vector()) / 3 + Vector((0, 0, .17))
    way = Vector((.35, -1, .22)).normalized(); dist = 1.25
    cam.location = tgt + way * dist
    cam.rotation_euler = (-way).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = dist; cam.data.dof.aperture_fstop = 2.8
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 540, 960, 100
scene.render.image_settings.file_format = 'PNG'
print('ENGINE', scene.render.engine, 'GPU backend', bpy.context.preferences.system.gpu_backend if hasattr(bpy.context.preferences.system, 'gpu_backend') else 'n/a')
if args[0] == 'stills':
    names = args[1:] or list(STILLS)
    (out / 'stills/raw').mkdir(parents=True, exist_ok=True)
    for n in names:
        t0 = time.time()
        scene.frame_set(F(STILLS[n]))
        if n == 'HEN': hen_close(); scene.frame_set(F(STILLS[n]))
        scene.render.filepath = str(out / f'stills/raw/{n}.png')
        bpy.ops.render.render(write_still=True)
        print('STILL', n, 'frame', F(STILLS[n]), 't', STILLS[n], 'sec', round(time.time() - t0, 1))
else:
    a, b = int(args[1]), int(args[2])
    (out / 'clip/frames').mkdir(parents=True, exist_ok=True)
    scene.frame_start, scene.frame_end = a, b
    scene.render.filepath = str(out / 'clip/frames/f')
    scene.render.use_overwrite = False
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print('CLIP', a, b, 'sec', round(time.time() - t0, 1))
