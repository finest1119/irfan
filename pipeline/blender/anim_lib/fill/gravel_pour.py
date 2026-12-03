"""Baked gravel arriving in a geotextile pocket under a relief valve."""
import math
from random import Random

import bmesh
import bpy

from ..core import action_curves, box, material, mesh, object_in
from ..process_geometry import start, tube


def build(scene,target,frame_start,frame_end,**params):
    width,length,depth=params.get("size",(.6096,.6096,.29))
    if min(width,length,depth)<=0:
        raise ValueError("Filter pocket dimensions must be positive")
    prog,root=start(scene,target,"fill/gravel_pour",frame_start,frame_end,params)
    rng=Random(params.get("seed",137))
    fabric=material("Needle-punched filter fabric",(.19,.20,.17),.96)
    fabric_shader=fabric.node_tree.nodes.get("Principled BSDF")
    noise=fabric.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=140
    bump=fabric.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.32
    bump.inputs["Distance"].default_value=.007
    fabric.node_tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
    fabric.node_tree.links.new(bump.outputs[0],fabric_shader.inputs["Normal"])
    box(scene,"Filter pocket base",(0,0,-.015),(width,length,.03),fabric,root)
    # Open front is the section plane. Pleats bunch at both rear corners.
    for side in range(3):
        verts=[]
        for j in range(25):
            t=j/24
            fold=.007*math.sin(8*math.pi*t)+.003*math.sin(18*math.pi*t)
            for h in (0,.54,1):
                if side==0:
                    x,y=width*(t-.5),length/2+fold*h
                else:
                    x,y=(width/2+fold*h)*(1 if side==1 else -1),length*(t-.5)
                verts.append((x,y,depth*h+abs(fold)*h))
        faces=[(3*i+j,3*i+j+3,3*i+j+4,3*i+j+1) for i in range(24) for j in (0,1)]
        liner=mesh(scene,"Pleated fabric",verts,faces,fabric,root)
        liner.modifiers.new("Fabric hem","SOLIDIFY").thickness=.004
    sand=material("Retained native sand",(.59,.386,.167))
    box(scene,"Sand outside liner",(0,length/2+.047,depth*.46),
        (width+.09,.072,depth*.91),sand,root)
    colors=((.43,.40,.33),(.35,.30,.23),(.58,.54,.44),(.29,.30,.28),(.49,.43,.37))
    radius=min(width,length)/15
    masters=[]
    for i,rgb in enumerate(colors):
        data=bpy.data.meshes.new("Fractured river gravel")
        bm=bmesh.new()
        bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1)
        for v in bm.verts:
            v.co*=rng.uniform(.86,1.14)
        bm.to_mesh(data)
        bm.free()
        stone=object_in(scene,"Filter pebble",data,root)
        data.materials.append(material("Washed aggregate",rgb,.73))
        masters.append(stone)
    grains=[]
    # Fill in layers. An upper pebble can be placed only after its actual
    # supporting lower layer is present. Stagger the rows like packed gravel.
    fps=scene.render.fps/scene.render.fps_base
    mouth=(0,.045,depth+min(width,length)*.34)
    chute=material("Galvanized feed chute",(.30,.37,.36),.38)
    w=radius*1.65
    pts=[(-w,-w,0),(w,-w,0),(w,w,0),(-w,w,0),
         (-3*w,-2*w,.22),(3*w,-2*w,.22),(3*w,3*w,.22),(-3*w,3*w,.22)]
    chute_obj=mesh(scene,"Feed hopper",pts,[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],chute,root)
    chute_obj.location=mouth
    chute_obj.modifiers.new("Hopper sheet","SOLIDIFY").thickness=.005
    # A stand holds the feed hopper clear of the filter pocket.
    tube(scene,"Chute stand",[(width*.63,.045,-.015),(width*.63,.045,mouth[2]+.12),
         (.10,.045,mouth[2]+.12)],.013,chute,root)
    landing=[]
    layer_pitch=radius*1.48
    layers=max(1,round(depth/layer_pitch))
    nx=max(2,int(width/(radius*1.86)))
    ny=max(2,int(length/(radius*1.80)))
    footprints={}
    for k in range(layers):
        layer=[]
        for j in range(ny):
            for i in range(nx):
                x=((i+.5)/nx-.5)*(width-1.0*radius)+(.20 if (k+j)%2 else -.20)*radius
                y=((j+.5)/ny-.5)*(length-radius)+(.18 if k%2 else -.18)*radius
                x+=rng.uniform(-.22,.22)*radius
                y+=rng.uniform(-.22,.22)*radius
                # A particle lands on the highest existing support beneath
                # its footprint. Distances use oblate pebble contact geometry.
                z=radius*.75
                for px,py,pz in footprints.get(k-1,[]):
                    d2=((x-px)/(2.05*radius))**2+((y-py)/(2.05*radius))**2
                    if d2<1:
                        z=max(z,pz+1.48*radius*math.sqrt(1-d2))
                layer.append((x,y,z))
        layer.sort(key=lambda pt: math.hypot(pt[0],pt[1])+rng.uniform(-.09,.09))
        footprints[k]=layer
        landing.extend(layer)
    for i,(x,y,z) in enumerate(landing):
        proto=masters[i%len(masters)]
        obj=proto if i<len(masters) else object_in(scene,"Filter pebble",proto.data,root)
        obj.scale=(rng.uniform(1.04,1.19)*radius,rng.uniform(.9,1.03)*radius,.79*radius)
        obj.rotation_euler=(rng.uniform(-.19,.19),rng.uniform(-.19,.19),rng.uniform(0,math.tau))
        fall=math.sqrt(2*(mouth[2]-z)/9.81)
        flight=max(2,round(fall*fps))
        end=prog.end-flight-5
        if end<=prog.start:
            raise ValueError("Allow time for the discharge and last pebble to settle")
        # The last pebble finishes rolling on the last keyed frame. Earlier
        # releases sample the same eased master up to their own flight deadline.
        last_release=prog.fcurve.evaluate(end)
        birth=min(end,prog.frame_at(last_release*i/max(1,len(landing)-1)))
        # Before release the stone rests just inside the stock hopper.
        # Integrate the ballistic segment then an inelastic hop and lateral roll.
        for n in range(flight+6):
            t=min(n/flight,1)
            u=max(0,(n-flight)/5)
            xx=mouth[0]+(x-mouth[0])*t
            yy=mouth[1]+(y-mouth[1])*t
            zz=mouth[2]+(z-mouth[2])*t*t
            if n>=flight:
                zz+=radius*.33*4*u*(1-u)
            obj.location=(xx-.12*radius*t*(1-u),yy,zz)
            obj.rotation_euler.z+=.057*(1-u)
            obj.keyframe_insert(data_path="location",frame=birth+n)
            obj.keyframe_insert(data_path="rotation_euler",index=2,frame=birth+n)
        for curve in action_curves(obj):
            for key in curve.keyframe_points:
                key.interpolation='LINEAR'
        grains.append(obj)
    return prog.result(grains)
