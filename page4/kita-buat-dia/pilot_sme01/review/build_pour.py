"""Animate the first serving, using the same isolated workshop studio as the drive insert.
Run after build_cutaway.py, using Blender background CPU and --threads 2.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(HERE/'friction_drive.blend'))
scene=bpy.context.scene
# Use a different camera and all-new turntable setup at a distance from the drive.
cx,cy,cz=8,0,1
pulp=bpy.data.materials['Juice'];glass=bpy.data.materials['Cutaway glass']
rim=bpy.data.materials['Perspex cut edges']
# Clear serving glass preserves the warmer melon hue through both walls at preview sample counts.
nodes=glass.node_tree.nodes
glass_surface=nodes['Principled BSDF']
glass_surface.inputs['Base Color'].default_value=(.96,.995,.985,1)
glass_surface.inputs['Roughness'].default_value=.05
glass_surface.inputs['Transmission Weight'].default_value=1
transparent=nodes.new('ShaderNodeBsdfTransparent')
blend=nodes.new('ShaderNodeMixShader')
blend.inputs[0].default_value=.36
glass.node_tree.links.new(transparent.outputs[0],blend.inputs[1])
glass.node_tree.links.new(glass_surface.outputs[0],blend.inputs[2])
glass.node_tree.links.new(blend.outputs[0],nodes['Material Output'].inputs['Surface'])

metal=bpy.data.materials['Turned steel'];base=bpy.data.materials['Baked indigo enamel']
def lathe(name,rings,material,count=60):
    verts=[];faces=[]
    for z,rad in rings:
        for i in range(count):
            ang=math.tau*i/count
            verts.append((rad*math.cos(ang),rad*math.sin(ang),z))
    for k in range(len(rings)-1):
        for i in range(count):
            j=(i+1)%count
            faces.append((k*count+i,k*count+j,(k+1)*count+j,(k+1)*count+i))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces)
    for p in mesh.polygons:p.use_smooth=True
    o=bpy.data.objects.new(name,mesh);scene.collection.objects.link(o)
    o.data.materials.append(material);o.location=(cx,cy,cz)
    return o
vessel=lathe('Tapered glass and inner wall',[(0,.001),(0,.053),(.008,.057),(.024,.058),(.170,.070),(.180,.072),(.184,.07),(.182,.067),(.17,.066),(.022,.054),(.017,.050),(.017,.001)],glass)
def torus(name,x,y,z,major,minor,m):
    bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=8,location=(x,y,z),major_radius=major,minor_radius=minor)
    o=bpy.context.object;o.name=name;o.data.materials.append(m)
    for poly in o.data.polygons:poly.use_smooth=True
    return o
torus('Upper rolled rim',cx,cy,cz+.182,.0697,.002,rim)
torus('Thick foot highlight',cx,cy,cz+.012,.054,.002,rim)
drink=lathe('First portion',[(.018,.001),(.018,.050),(.024,.054),(.160,.066),(.161,.065),(.160,.061),(.158,.0001)],pulp)
# The nozzle is above the frame. The stream thins before the level settles.
bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=1,depth=2)
stream=bpy.context.object;stream.name='Pour from out-of-frame pitcher';stream.data.materials.append(pulp)
for p in stream.data.polygons:p.use_smooth=True
bpy.ops.mesh.primitive_cylinder_add(vertices=80,radius=.085,depth=.006,location=(cx,cy,cz-.003))
coaster=bpy.context.object;coaster.name='Serving mat';coaster.data.materials.append(base)
bpy.ops.mesh.primitive_cube_add(size=1,location=(cx,cy,cz-.04))
bench=bpy.context.object;bench.scale=(4,4,.063);bench.data.materials.append(bpy.data.materials['Workshop blue'])
bpy.ops.object.camera_add(location=(cx+.17,cy-.48,cz+.265))
camera=bpy.context.object;camera.name='First serving detail';camera.data.lens=45;camera.data.sensor_fit='VERTICAL'
aim=Vector((cx,cy,cz+.103));direction=aim-camera.location
camera.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
camera.data.dof.use_dof=True;camera.data.dof.aperture_fstop=8;camera.data.dof.focus_distance=direction.length
scene.camera=camera
for xyz,power,color,size in [((-.44,-.6,.71),25,(1,.83,.64),.55),((.52,-.12,.49),20,(.65,.84,1),.40),((-.15,.36,.42),27,(1,.92,.79),.35)]:
    loc=Vector((cx,cy,cz))+Vector(xyz)
    bpy.ops.object.light_add(type='AREA',location=loc)
    o=bpy.context.object;o.data.shape='DISK';o.data.size=size;o.data.energy=power;o.data.color=color
    o.rotation_euler=(aim-loc).to_track_quat('-Z','Y').to_euler()
scene.cycles.max_bounces=6;scene.cycles.transmission_bounces=4;scene.cycles.samples=5
scene.render.fps=8;scene.frame_end=32
for f in range(1,33):
    t=(f-1)/31;u=min(1.,t/.91);p=u*u*(3-2*u)
    diameter=.81+.19*p
    drink.scale=(diameter,diameter,.025+.975*p);drink.location.z=cz+.018*(1-drink.scale.z)
    for prop in ['scale','location']:drink.keyframe_insert(data_path=prop,frame=f)
    bottom=cz+.019+.140*p
    top=cz+.40
    if t>.84:top=bottom+(top-bottom)*(max(0,1-(t-.84)/.12))
    radius=max(.00001,.0044*min(1,.12+8*t)*min(1,max(0,1-(t-.81)/.14)))
    stream.scale=(radius,radius,max(.0001,(top-bottom)/2))
    stream.location=(cx-.006+.001*math.sin(t*17),cy,(top+bottom)/2)
    for prop in ['scale','location']:stream.keyframe_insert(data_path=prop,frame=f)
scene.frame_set(1)
scene.render.filepath='//.pour-preview/'
if '--preview' in sys.argv:
    folder=HERE/'.pour-preview';folder.mkdir(exist_ok=True)
    for f in range(1,33):
        path=folder/f'{f:04d}.jpg'
        if path.exists():continue
        scene.frame_set(f);scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
