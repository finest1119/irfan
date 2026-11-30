"""Capture one half-resolution hero from the actual preview timeline for a Layout A cover."""
import argparse
from pathlib import Path
import sys

import bpy

ROOT=Path(__file__).resolve().parent
FRAMES={'KBD':('kita-buat-dia/pilot_sme01',103),'DBT':('di-belakang-tabir/pilot_ed01',55)}
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--preview',action='store_true',required=True)
ap.add_argument('episode',choices=FRAMES)
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
pilot,f=FRAMES[args.episode]
dest=ROOT/pilot/'out_v4/preview'
if Path(bpy.data.filepath).resolve()!=dest/'timeline.blend':
    raise ValueError('Load the matching v4 preview timeline first.')
scene=bpy.context.scene
scene.render.resolution_x,scene.render.resolution_y=540,960
scene.render.resolution_percentage=100
scene.cycles.device='CPU';scene.cycles.samples=24
scene.cycles.adaptive_min_samples=6;scene.cycles.adaptive_threshold=.055
scene.cycles.max_bounces=9;scene.cycles.transmission_bounces=7
scene.render.use_motion_blur=False;scene.render.use_persistent_data=False
scene.render.threads_mode='FIXED';scene.render.threads=3
scene.render.filepath=str(dest/'cover-proof.new.png')
scene.frame_set(f)
if 'FINISHED' not in bpy.ops.render.render(write_still=True):
    raise RuntimeError('Cover proof render failed')
(dest/'cover-proof.new.png').replace(dest/'cover-proof.png')
