"""Ascending seepage into porous sand. Local Z=0 is the sand surface."""
import math
from random import Random

from ..core import drive, material, stagger
from ..process_geometry import blob, start, tube


def build(scene,target,frame_start,frame_end,**params):
    width,length = params.get("size",(2.8,1.65))
    rise = params.get("rise",.13)
    if min(width,length,rise)<=0:
        raise ValueError("Positive seep footprint and film height required")
    prog,root = start(scene,target,"flow/groundwater_seep",frame_start,frame_end,params)
    wet = params.get("water_material") or material("Suspended silt",(.19,.124,.052),.15)
    soaked = material("Wet packed sand",(.12,.071,.029),.48)
    rng = Random(194)
    pores = [(-.22,-.13),(.17,.13),(.21,-.15),(-.12,.16),(0,-.10)]
    debris=[]
    for i,(u,v) in enumerate(pores):
        x,y=u*width,v*length
        local = stagger("p",.048*i,1-.048*i)
        for label,mat,delay,height in (("Capillary stain",soaked,0,.022),
                                       ("Coalescing seep",wet,.08,rise)):
            q=stagger(local,delay,1-delay)
            obj=blob(scene,label,mat,root,(x,y,-.0008),(1,1,1),i)
            for axis,scale in enumerate((width*(.28+.009*math.sin(i)),length*.32,height)):
                # Pore saturation spreads by capillarity before free water ponds.
                growth=f"sqrt({q})" if label=="Capillary stain" else q
                drive(obj,"scale",prog.control,f".0001+{scale}*({growth})",axis)
        # Sand grains settle into the wet bed as their pore starts flowing.
        for j in range(5):
            grain=blob(scene,"Loosened quartz",soaked,root,
                       (x+rng.uniform(-.12,.12),y+rng.uniform(-.1,.1),.02),(.027,.022,.024),j)
            drive(grain,"location",prog.control,f".018-.046*({local})",2)
            debris.append(grain)
        bead=blob(scene,"Water breaching pore",wet,root,(x,y,0),(.073,.066,1),i)
        drive(bead,"scale",prog.control,f".001+.12*sin(pi*({local}))**2",2)
    # Rivulets bridge adjoining wet patches before the film coalesces.
    # The channel follows the bed from the pore toward the centre of the pit.
    for i,(u,v) in enumerate(pores):
        dx,dy=-u*width,-v*length
        points=[]
        for j in range(13):
            t=j/12
            bend=.035*math.sin(math.pi*t)*math.sin(2*math.pi*t+i)
            points.append((dx*t+dy*bend,dy*t-dx*bend,.002*math.sin(math.pi*t)))
        thread=tube(scene,"Seep rivulet",points,.014,wet,root,8)
        thread.location=(u*width,v*length,-.003)
        run=stagger("p",.11+i*.047,.41)
        for axis in (0,1):
            drive(thread,"scale",prog.control,f".001+({run})",axis)
        drive(thread,"scale",prog.control,f".001+.66*({run})",2)
    return prog.result(debris)
