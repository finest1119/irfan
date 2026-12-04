"""Original conveyor warehouse, one tracked parcel, continuous cause-to-effect camera."""
from math import pi,sin
import scene_lib as L
import scene_lib_v2 as S
import wjh_oneshot as W
from scene_lib_v2_moon_illusion import cycles
V=W.View
# Arrival poses are fractions of the recorded beat. Follow the labelled box to
# the scanner, rise to see the fork, then settle on the grouped parcels.
VIEWS = {
    'hook': [(0, V((-11,-5,4),(-9,2,1.6),40)),
             (.24, V((-10.4,-.7,3.5),(-8.8,1.95,2),44)),
             (.72, V((-11.5,-2,4.7),(-8.5,2,1.8),38))],
    'label': [(0, V((-9.7,.3,4.2),(-8.7,1.9,2.16),45)),
              (.45, V((-9,-.1,4.5),(-8.7,1.9,2.16),48)),
              (.80, V((-9,-2.3,3.1),(-8.4,2,1.9),39))],
    'scan': [(0, V((-7,-3,4),(-6.8,2,1.85),40)),
             (.24, V((-3.8,-1.6,3.5),(-2,2,2.05),43)),
             (.54, V((-2.5,-.8,3.8),(-2,1.8,2.7),45)),
             (.85, V((-2,-4,4.2),(-1.7,2,1.7),38))],
    'divert': [(0, V((-.5,-3,4.4),(0,2,1.7),40)),
               (.22, V((4.1,-2,5.4),(5,2,1.5),40)),
               (.52, V((4.4,1.6,7.8),(5,4.9,1.4),37)),
               (.82, V((6,.7,3.8),(5,5,1.7),43))],
    'group': [(0, V((7,.3,4.4),(7,5,1.7),40)),
              (.22, V((9.4,1.2,3.5),(10,5,1.7),44)),
              (.57, V((12,-1.5,6),(12,5,1.4),38)),
              (.84, V((15,0,4.1),(14,5.3,1.3),41))],
    'outro': [(0, V((15,-4,7),(13,5,1.5),39)),
              (.30, V((8,-10,8),(5,3.5,1.5),35)),
              (.67, V((-4,-10,6),(-3,2,1.7),38))]
}
def b_parcel(ctx,p):
 tl=W.TL(ctx);cycles(ctx.scene)
 S.daylight(ctx,sun_az=-65,sun_elev=35,sky_strength=.6,sun_energy=1,hdri=False,exposure=-.5)
 concrete=W.material('Warehouse floor','9b9b91',.82,bump=.15)
 steel=W.material('Galvanised frames','97a4ac',.3,.75)
 rubber=W.material('Conveyor belt rubber','303c45',.8,bump=.1)
 yellow=W.material('Safety yellow','d8ab38',.55,.15)
 board=W.material('Corrugated cardboard','ad8558',.85,bump=.2)
 tape=W.material('Packing tape','c6a878',.48,coat=.2)
 paper=W.material('Label paper','eeeada',.85)
 dark=W.material('Nonfunctional barcode ink','283139',.8)
 W.box('Warehouse slab',(0,4,-.2),(38,24,.4),concrete,.1)
 for x in (-15,-5,5,15):
  W.box('Steel structural column',(x,12,5),(.3,.3,10),steel,.03)
  W.box('Column foot plate',(x,12,.06),(.7,.7,.12),steel,.03)
  for dx in (-.22,.22):W.oval('Anchor bolt',(x+dx,11.78,.15),(.05,.05,.07),steel)
 W.box('Back warehouse wall',(0,13,5),(36,.3,10),concrete,.08)
 for x in range(-16,18,3):W.box('High window',(x,12.82,7),(2.1,.05,3),W.glow('Window daylight','d7e6ee',.8),.03)
 def conveyor(x,y,length,width=2):
  W.box('Belt deck',(x,y,1.1),(length,width,.18),rubber,.04)
  for sy in (-1,1):
   W.box('Side channel',(x,y+sy*(width/2+.09),1),(length,.16,.4),steel,.025)
   for lx in (-length/2+.3,length/2-.3):W.box('Grounded conveyor support',(x+lx,y+sy*.7,.45),(.15,.15,.9),steel,.025)
  for j in range(int(length/.35)):
   xx=x-length/2+.2+j*.35
   W.stroke('Exposed roller ends',[(xx,y-width/2-.15,1.09),(xx,y+width/2+.15,1.09)],.045,steel)
 conveyor(-4,2,24)
 conveyor(10,5,8,2)
 W.box('Supported transfer deck',(5,3.5,1.1),(3.6,5,.18),rubber,.04)
 for x in (3.5,6.5):
  for y in (1.4,5.6):W.box('Transfer table leg',(x,y,.5),(.16,.16,1),steel,.02)
 for x in (-13,9):W.box('Safety floor stripe',(x,2,.014),(.1,8,.025),yellow)
 # Scan gantry and shielded optical heads.
 for x in (-2.7,-1.3):
  for y in (.6,3.4):W.box('Scanner gantry',(x,y,2),(.15,.15,2),steel,.025)
  W.box('Scanner overhead',(x,2,3),(.2,3,.2),steel,.03)
 W.box('Optical scanner',(-2,2,3),(.8,.7,.35),rubber,.05)
 W.box('Scanner indicator',(-2,1.64,3),(.35,.02,.08),W.glow('Green scan light','68e5bd',1.3),.01)
 root=W.group('Tracked parcel',(-9,2,1.68))
 W.box('Parcel box',(0,0,0),(1.4,1.05,.95),board,.045,root)
 W.box('Center packing tape',(0,0,.482),(.18,1.04,.014),tape,.004,root)
 W.box('Folded tape end',(0,-.528,.35),(.18,.012,.25),tape,.004,root)
 for edge in (-.57,.57):
  W.box('Carton flap crease',(edge,0,.477),(.012,1,.004),board,.002,root)
 W.box('Fictitious label',(.33,-.1,.491),(.48,.6,.008),paper,.005,root)
 for j in range(12):W.box('Decorative nonworking stripe',(.15+j*.028,-.1,.498),(.01+(j%2)*.005,.36,.004),dark,0,root)
 a=tl.bstart('scan');b=tl.bstart('divert');c=tl.bstart('group')
 def path(t):
  x=-9.8+.8*W.ramp(t,0,1.8)+7*W.ramp(t,a-2,5)+7*W.ramp(t,b-2,5)+5*W.ramp(t,c-2,5)
  y=2+3*W.ramp(t,b+3,5)
  return (x,y,1.68)
 W.bake(tl,root,'location',path)
 W.bake(tl,root,'rotation_euler',lambda t:(0,0,.15*W.ramp(t,b+3,3)*(1-W.ramp(t,c,3))))
 for y in (4,8):
  W.box('Pallet base',(14,y,.15),(3,2,.3),board,.04)
  for i in range(3):
   for j in range(2):W.box('Grouped parcels',(13.1+i*.85,y-.45+j*.9,.7),(.8,.8,.8),board,.035)
 W.light('Warehouse overhead key',(0,0,10),(0,3,0),2800,'e8eff6',10)
 W.light('Loading bay warm rim',(15,5,7),(6,3,1),1600,'ffe1b5',7)
 W.camera(ctx,tl,VIEWS,aperture=16)
S.V2_BUILDERS['parcel_sorting_oneshot']=b_parcel
