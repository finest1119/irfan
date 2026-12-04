"""Original observatory terrace and optical bench; continuous camera, illustrative scale."""
from math import sin,cos,tau
from random import Random
import bpy
import scene_lib as L
import scene_lib_v2 as S
import wjh_oneshot as W
V=W.View
VIEWS={
'hook':[(0,V((0,-10,4.6),(0,4,4),40)),(.5,V((1,-10,4.8),(0,4,4),40))],
'orbit':[(0,V((-7,-5,5),(-7,3,2.3),40)),(.5,V((-6,-4,4.8),(-7,3,2.3),40))],
'horizon':[(0,V((0,-9,4.4),(0,5,4.2),40)),(.5,V((.5,-8,4.5),(0,5,4.2),40))],
'test':[(0,V((7,-5,4),(7,2,2.2),40)),(.5,V((8,-4,4),(7,2,2.2),40))],
'perception':[(0,V((14,-6,5),(14,2,2.5),40)),(.5,V((14,-5,4.8),(14,2,2.5),40))],
'outro':[(0,V((4,-13,6),(2,3,3),40)),(.55,V((1,-11,4.8),(0,4,4),40))]}

def cycles(scene):
 import os
 if os.environ.get('WJH_ENGINE','').lower()=='eevee':
  return  # 30 Nov: EEVEE fallback for deadline renders (Cycles ~31 s/frame on the M2 Pro)
 scene.render.engine='CYCLES';scene.cycles.samples=max(16,scene.eevee.taa_render_samples)
 scene.cycles.use_adaptive_sampling=True;scene.cycles.use_denoising=True
 scene.cycles.denoiser='OPENIMAGEDENOISE'
 try:
  prefs=bpy.context.preferences.addons['cycles'].preferences
  prefs.compute_device_type='METAL';prefs.get_devices()
  gpu=False
  for d in prefs.devices:
   d.use=d.type in ('METAL','CPU');gpu|=d.type=='METAL'
  scene.cycles.device='GPU' if gpu else 'CPU'
 except Exception:scene.cycles.device='CPU'

def b_moon(ctx,p):
 tl=W.TL(ctx);cycles(ctx.scene)
 S.daylight(ctx,sun_az=-60,sun_elev=8,sky_strength=.18,sun_energy=.8,hdri=False,exposure=.4)
 stone=W.material('Limestone weathered','969d9d',.84,bump=.15)
 metal=W.material('Anodised blue steel','34566a',.3,.7)
 brass=W.material('Brushed brass','c09b54',.35,.65)
 dark=W.material('Camera rubber','232d34',.7,bump=.1)
 white=W.material('Moon pale mineral','d9d9cc',.8,bump=.3)
 amber=W.glow('Optical lines amber','e6bb67',.9)
 teal=W.glow('Orbit line teal','64c9d2',.7)
 W.box('Terrace slab',(3,2,-.2),(38,24,.4),stone,.12)
 for x in range(-15,22,2):
  W.box('Paving joint',(x,2,.006),(.018,24,.012),dark)
 for y in range(-10,15,2):W.box('Paving joint',(3,y,.006),(38,.018,.012),dark)
 for x in range(-15,23,3):
  W.box('Balustrade post',(x,12,1),(0.12,.12,2),metal,.025)
 W.stroke('Continuous terrace rail',[(-15,12,2),(23,12,2)],.07,metal)
 # Grounded observatory telescope with tripod, mount and mechanical details.
 for dx,dy in ((-1,-.65),(1,-.65),(0,1.1)):
  W.stroke('Tripod leg',[(dx,1+dy,.05),(0,1,2.2)],.07,metal)
  W.box('Rubber foot',(dx,1+dy,.06),(.23,.23,.12),dark,.04)
 W.box('Azimuth mount',(0,1,2.3),(.55,.5,.5),metal,.07)
 W.stroke('Telescope tube',[(-.1,.3,2.65),(-.1,2.5,3.1)],.28,white)
 for y,z in ((.5,2.69),(2.4,3.08)):
  W.oval('Tube collar',(-.1,y,z),(.32,.08,.32),metal)
 W.oval('Objective glass',(-.1,2.51,3.1),(.24,.025,.24),dark)
 W.stroke('Finder scope',[(.29,1,2.91),(.29,1.7,3.05)],.07,metal)
 # Horizon moon is an illustrative astronomical backdrop, not a physical scale model.
 moon=W.oval('Distant moon',(0,140,22),(6,1,6),white)
 rng=Random(12)
 for i in range(65):
  x,z=rng.uniform(-4.9,4.9),rng.uniform(-4.9,4.9)
  if x*x+z*z<25:
   r=rng.uniform(.08,.42)
   W.oval('Shallow lunar crater',(x,138.98,22+z),(r,.028,r*.8),stone)
 for i in range(20):
  x=-38+i*4;h=rng.uniform(4,10)
  W.box('Distant roofline',(x,100,h/2),(3,4,h),metal,.1)
 # Orbit exhibit on a grounded plinth, always marked NOT TO SCALE in overlay.
 for x in (-7,7,14):
  W.box('Stone exhibit plinth',(x,2,.8),(5,3,1.6),stone,.14)
  W.box('Metal exhibit rim',(x,2,1.65),(5.15,3.15,.12),metal,.04)
 earth=W.oval('Earth orbit exhibit',(-7,2,2.5),(.65,.65,.65),W.material('Earth ocean','386e8f',.35,.1))
 W.stroke('Elliptical orbit',[(-7+2*cos(i*tau/100),2+1.2*sin(i*tau/100),2.5) for i in range(101)],.035,teal,cyclic=True)
 orb=W.oval('Moon orbit exhibit',(-5,2,2.5),(.19,.19,.19),white)
 W.bake(tl,orb,'location',lambda t:(-7+2*cos(t*.22),2+1.2*sin(t*.22),2.5))
 # Two photographic comparison plates, identical circular widths (not long-lens trick).
 for dx in (-1.15,1.15):
  W.box('Comparison panel',(7+dx,2.7,2.5),(2,.12,1.5),dark,.06)
  W.oval('Equal-width photographed Moon',(7+dx,2.61,2.65),(.36,.025,.36),white)
  W.stroke('Width gauge',[(6.64+dx,2.53,2.12),(7.36+dx,2.53,2.12)],.015,amber)
 W.box('Camera body',(7,.8,2),(1,.55,.6),dark,.09)
 W.lathe('Lens barrel',(7,.8,2.3),[(.3,0),(.3,.35),(.24,.38)],metal,steps=48)
 # Flat mounted Ponzo demonstration: exact equal world-space bars, no fake resizing.
 W.box('Optics demonstration backing',(14,2.5,2.8),(4,.15,2.2),dark,.06)
 for side in (-1,1):W.stroke('Perspective converging rail',[(14+side*1.6,2.4,1.85),(14+side*.4,2.4,3.75)],.025,stone)
 for z in (2.2,3.25):W.stroke('Equal length bar',[(13.35,2.35,z),(14.65,2.35,z)],.06,amber)
 for x in (-7,7,14):
  for dx in (-2.2,2.2):W.oval('Exhibit fastener',(x+dx,.62,1.72),(.055,.055,.02),brass)
 W.light('Soft warm key',(-6,-7,9),(3,2,2),2200,'ffe1af',8)
 W.light('Cool sky fill',(14,3,10),(6,2,2),1700,'c0dafa',10)
 W.camera(ctx,tl,VIEWS,aperture=16)
S.V2_BUILDERS['moon_illusion_oneshot']=b_moon
