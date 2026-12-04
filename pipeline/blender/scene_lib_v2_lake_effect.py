"""Continuous traverse through original lake/shore weather illustration."""
from math import sin,cos,tau
from random import Random
import scene_lib as L
import scene_lib_v2 as S
import wjh_oneshot as W
from scene_lib_v2_moon_illusion import cycles
V=W.View
VIEWS={
'hook':[(0,V((18,-30,24),(4,6,2),35)),(.5,V((17,-29,23),(4,6,2),35))],
'crossing':[(0,V((-12,-9,7),(-10,4,2.5),40)),(.5,V((-10,-8,7),(-8,4,2.5),40))],
'rising':[(0,V((-2,-9,9),(0,4,5),40)),(.5,V((0,-9,10),(2,4,6),40))],
'band':[(0,V((10,-12,10),(10,6,4),38)),(.5,V((12,-12,11),(12,6,4),38))],
'turn':[(0,V((17,-15,14),(16,7,3),38)),(.5,V((19,-14,15),(16,7,3),38))],
'outro':[(0,V((2,-23,16),(3,6,3),38)),(.6,V((0,-20,13),(0,5,3),38))]}
def b_lake(ctx,p):
 tl=W.TL(ctx);cycles(ctx.scene)
 S.daylight(ctx,sun_az=-45,sun_elev=23,sky_strength=.7,sun_energy=1.2,hdri=False,exposure=.3)
 soil=W.material('Earth cutaway','665b4a',.9,bump=.25)
 grass=W.material('Winter grass','849080',.9,bump=.15)
 stone=W.material('Shoreline granite','a4aaa5',.9,bump=.25)
 water=W.material('Lake water','285d70',.55,.0,.05,bump=.06)
 snow=W.material('Snow crystals','e6edf0',.8,bump=.08)
 cloud=W.material('Cloud water illustrative','cbd7dc',.95)
 wood=W.material('Weathered siding','b69572',.75,bump=.14)
 roof=W.material('Metal roof','526775',.5,.4)
 blue=W.glow('Cold flow guide','84d8f0',.7);warm=W.glow('Heat flow guide','f5b761',.7)
 W.box('Terrain cross section',(0,6,-1),(44,24,2),soil,.3)
 W.box('Water body',(-8,6,.1),(27,24,.3),water,.08)
 W.box('Downwind land',(15,6,.2),(14,24,.4),grass,.15)
 rng=Random(41)
 for i in range(80):
  W.oval('Shore stones',(5.4+rng.uniform(-.6,.6),rng.uniform(-5,17),.35),(rng.uniform(.15,.4),.3,.28),stone)
 for x,y in [(12,4),(17,4),(12,11),(18,11)]:
  W.box('House foundation',(x,y,.45),(2.8,2.2,.4),stone,.06)
  W.box('House siding',(x,y,1.45),(2.6,2,1.8),wood,.06)
  W.prism('Pitched roof',[(x-1.6,y-1.3,2.4),(x+1.6,y-1.3,2.4),(x,y-1.3,3.4)],(0,2.6,0),roof,bevel=.04)
  for dx in (-.7,.7):W.box('Recessed window',(x+dx,y-1.015,1.6),(.55,.03,.65),roof,.025)
  W.box('Front door',(x,y-1.03,1.15),(.5,.04,1.4),roof,.02)
 for j in range(6):
  y=1+j*1.4
  W.stroke('Cold air trajectory',[(-20,y,2),(-12,y,2.4),(-5,y,3.5),(1,y,6),(8,y,6.5),(19,y,5.5)],.035,blue)
 for j in range(6):
  x=-15+j*3
  W.stroke('Heat rising guide',[(x,4,.4),(x+.2,4,1.1),(x+.5,4,2)],.025,warm)
 for i in range(30):
  x=1+i*.6;y=5+sin(i*.6)*1.2
  W.oval('Cloud billow',(x,y,6+rng.uniform(-.6,.6)),(1.1,.9,.65),cloud)
 for i in range(110):
  x=rng.uniform(8,20);y=rng.uniform(3.5,7);z=rng.uniform(.5,5.3)
  o=W.oval('Illustrative precipitation',(x,y,z),(.045,.045,.085),snow)
  W.bake(tl,o,'location',lambda t,x=x,y=y,z=z:(x+.25*sin(t*.5),y+2*W.ramp(t,tl.bstart('turn')+3,5),.4+((z-t*.65)%4.9)))
 W.light('Soft sun fill',(-7,-8,15),(0,5,2),2300,'e5eefb',12)
 W.camera(ctx,tl,VIEWS,aperture=20)
S.V2_BUILDERS['lake_effect_oneshot']=b_lake
