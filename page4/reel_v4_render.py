"""Native Blender timeline and a restartable frame renderer. Run each pilot's v4 entry point."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zlib

FPS = 24
PREVIEW_STEP = 3   # native 360p motion samples at 8 fps; edit and audio clock at 24 fps
PREVIEW_SIZE = (360, 640)
MASTER_SIZE = (1080, 1920)


def frame(t):
    return 1 + round(t * FPS)


def keys(obj, prop, events):
    for t, value in events:
        setattr(obj, prop, value)
        obj.keyframe_insert(data_path=prop, frame=frame(t))


def visible(objects, intervals):
    for obj in objects:
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_render", frame=0)
        for start, end in intervals:
            keys(obj, "hide_render", [(start, False), (end, True)])


def ease_curves():
    import bpy
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for point in curve.keyframe_points:
                            if point.interpolation == 'BEZIER':
                                point.handle_left_type = point.handle_right_type = 'AUTO_CLAMPED'


def devices(scene, cpu):
    import bpy
    devices = []
    if not cpu:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        try:
            prefs.compute_device_type = 'METAL'
            prefs.refresh_devices()
            devices = list(prefs.devices)
        except (TypeError, RuntimeError):
            pass
    metal = any(d.type == 'METAL' for d in devices)
    for d in devices:
        d.use = d.type in {'METAL', 'CPU'} if metal else d.type == 'CPU'
    scene.cycles.device = 'GPU' if metal else 'CPU'
    print('Cycles:', ', '.join(d.name for d in devices if d.use) if metal else 'CPU', flush=True)


def configure(scene, preview, cpu):
    scene.render.engine = 'CYCLES'
    devices(scene, cpu)
    scene.render.resolution_x, scene.render.resolution_y = PREVIEW_SIZE if preview else MASTER_SIZE
    scene.render.resolution_percentage = 100
    scene.render.fps, scene.render.fps_base = FPS, 1.
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 16
    scene.cycles.samples = 1 if preview else 72
    scene.cycles.adaptive_min_samples = 1 if preview else 12
    scene.cycles.adaptive_threshold = .18 if preview else .028
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    if hasattr(scene.cycles, 'denoising_use_gpu'):
        scene.cycles.denoising_use_gpu = False
    scene.cycles.max_bounces = 5 if preview else 12
    scene.cycles.transmission_bounces = 4 if preview else 10
    scene.render.use_motion_blur = not preview
    scene.render.motion_blur_shutter = .32
    scene.render.use_persistent_data = preview and scene.cycles.device == 'CPU'
    scene.render.use_overwrite = True
    scene.render.use_placeholder = False
    scene.render.threads_mode = 'FIXED' if preview else 'AUTO'
    if preview:
        scene.render.threads = 5
        scene.render.use_simplify = True
        scene.render.simplify_subdivision_render = 0
        scene.cycles.texture_limit_render = '512'


def png_ok(path, size):
    # A killed OIIO writer can leave a valid signature and IHDR with no IEND.
    try:
        with path.open('rb') as f:
            head = f.read(24)
            if head[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' or struct.unpack('>II', head[16:]) != size:
                return False
            f.seek(-12, 2)
            return f.read() == b'\0\0\0\0IEND' + struct.pack('>I', zlib.crc32(b'IEND'))
    except (OSError, struct.error):
        return False


def working_dir(script, preview):
    return script.parent / 'out_v4' / ('preview' if preview else 'full')


def source_digest(script):
    sources = [script, Path(__file__), script.with_name(script.name.replace('_v4', '_v3')),
               script.parent/'production/SKRIP-BM-v2.md', script.parents[3]/'pipeline/cutaway/cutlib.py']
    if 'sme' in script.name:
        sources += [script.parents[2]/'character_bar/build_bar_v3.py', script.parent/'review/friction_drive.blend']
    return hashlib.sha256(b''.join(p.read_bytes() for p in sources)).hexdigest()


def worker(script, build, seconds, argv):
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
        ease_curves()
        scene.frame_start, scene.frame_end = 1, seconds * FPS
        configure(scene, a.preview, a.cpu)
        scene.frame_set(1)
        bpy.context.preferences.filepaths.save_version = 0
        # Keep source texture paths valid after moving the temporary scene into place.
        draft = folder / 'timeline.new.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(draft), compress=True, relative_remap=True)
        draft.replace(blend)
        return
    if not a.range:
        raise SystemExit("Launch this script with python3 for preparation, resume and device recovery.")
    if (folder/'sources.sha256').read_text() != source_digest(script):
        raise RuntimeError('Scene sources changed. Restart this build to prepare its new timeline.')
    scene = bpy.context.scene
    configure(scene, a.preview, a.cpu)
    scene.frame_start, scene.frame_end = a.range
    scene.frame_step = PREVIEW_STEP if a.preview else 1
    output = folder / 'frames'
    if a.head_check:
        output = folder / 'hook-check'
        output.mkdir(exist_ok=True)
        scene.frame_step = 1
        scene.cycles.samples = 3
        scene.render.use_motion_blur = True
        scene.render.use_persistent_data = False
    scene.render.filepath = str(output / 'f_')
    # A single animation job, with a single render depsgraph, per batch.
    if 'FINISHED' not in bpy.ops.render.render(animation=True):
        raise RuntimeError("Blender interrupted the frame range")


def launch(script, build, seconds):
    if 'bpy' in sys.modules:
        worker(script, build, seconds, sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
        return
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--cpu', action='store_true', help='Force CPU for the master')
    ap.add_argument('--head-check', action='store_true', help='Verify the first eight consecutive frames at preview size with the master shutter')
    ap.add_argument('--until', type=int, help='Stop at this native frame, inclusive')
    a = ap.parse_args()
    if a.until is not None and not 1 <= a.until <= seconds*FPS:
        ap.error('--until is outside this reel')
    folder = working_dir(script, a.preview)
    frames = folder / 'frames'
    frames.mkdir(parents=True, exist_ok=True)
    args = ['--preview'] if a.preview else []
    blender = shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
    flags = [blender, '-b', '--factory-startup', '--disable-autoexec']
    if a.preview:
        flags += ['-t', '5']
    tool = ['--python-exit-code', '1', '-P', str(script), '--', *args]
    cache = folder / 'timeline.blend'
    signature = folder / 'sources.sha256'
    digest = source_digest(script)
    if not cache.is_file() or not signature.is_file() or signature.read_text() != digest:
        subprocess.run([*flags,*tool,'--prepare'],check=True)
        for old in frames.glob('f_*.png'):
            old.unlink()
        signature.write_text(digest)
    if a.head_check:
        if not a.preview: ap.error('--head-check requires --preview')
        subprocess.run([*flags,str(cache),*tool,'--range','1','8','--head-check',*(['--cpu'] if a.cpu else [])],check=True)
        if not all(png_ok(folder/'hook-check'/f'f_{f:04}.png',PREVIEW_SIZE) for f in range(1,9)):
            raise RuntimeError('Incomplete hook check')
        print('Frames 1–8 verified with production shutter');return
    size = PREVIEW_SIZE if a.preview else MASTER_SIZE
    step = PREVIEW_STEP if a.preview else 1
    numbers = range(1,(a.until or seconds*FPS)+1,step)
    path = lambda n: frames / f'f_{n:04}.png'
    missing = [n for n in numbers if not png_ok(path(n),size)]
    while missing:
        start = missing[0]
        last = start
        for n in missing[1:]:
            if n != last+step or n-start >= 144: break
            last = n
        def render(lo, hi, cpu):
            return subprocess.run([*flags,str(cache),*tool,'--range',str(lo),str(hi),
                                   *(['--cpu'] if cpu else [])]).returncode
        code = render(start,last,a.cpu)
        failed = [n for n in range(start,last+1,step) if not png_ok(path(n),size)]
        if failed:
            print(f'Batch {start}..{last} returned {code}. Recovering {len(failed)} frame(s) on CPU.',flush=True)
            # Isolate a bad frame from the next frame and from a failed Metal context.
            for n in failed:
                rc = render(n,n,True)
                if not png_ok(path(n),size):
                    raise RuntimeError(f'CPU retry failed at frame {n} (exit {rc})')
        missing = [n for n in missing if n>last]
    print(f'{len(numbers)} frames verified in {frames}',flush=True)
