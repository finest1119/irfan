"""New SME-01 insert. Blender --background --threads 2 --python build_cutaway.py -- --preview
Build and animate a stand-alone close-up of the bicycle blender's friction drive.
No external libraries, textures or scene-building dependencies. All dimensions in metres.
Without --preview, save the editable animation only. The render mode is CPU preview only.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent
TAU = 2 * math.pi
PREVIEW_FPS = 8
scene = bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.render.threads_mode = 'FIXED'
scene.render.threads = 2
scene.cycles.samples = 4
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_min_samples = 2
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 3
scene.cycles.transparent_max_bounces = 2
scene.render.resolution_x, scene.render.resolution_y = 216, 384
scene.render.resolution_percentage = 100
scene.render.fps = PREVIEW_FPS
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = .25
scene.render.use_persistent_data = True
scene.view_settings.view_transform = 'AgX'
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 95
scene.frame_start, scene.frame_end = 1, 24 * PREVIEW_FPS
scene.world.color = (.13, .16, .2)
scene.unit_settings.system = 'METRIC'

def mat(name, color, metal=0., rough=.44, grain=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    if grain:
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = grain
        noise.inputs['Detail'].default_value = 2
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .17
        bump.inputs['Distance'].default_value = .002
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    return m

blue = mat('Baked indigo enamel',(.019,.10,.17),.58,.34,35)
steel = mat('Turned steel',(.39,.47,.46),.82,.27,120)
silver = mat('Machined face',(.66,.72,.68),.72,.23)
dark = mat('Darkened iron',(.042,.067,.076),.68,.38)
rubber = mat('Fibre reinforced rubber',(.025,.035,.039),.02,.68,130)
tread = mat('Worn shoulder tread',(.060,.071,.076),.03,.63,105)
brass = mat('Yellow timing witness',(.96,.56,.06),.34,.32)
chalk = mat('Off-white witness',(.95,.89,.69),.04,.59)
navy = mat('Workshop blue',(.021,.047,.069),.25,.62,90)
mint = mat('Blueprint grid',(.047,.104,.133),.12,.72)
red = mat('Melon pulp',(.71,.072,.057),.02,.39,70)
red2 = mat('Juice',(.83,.12,.089),.04,.20,65)
green = mat('Rind',(.095,.36,.12),.04,.50)
rim = mat('Perspex cut edges',(.32,.63,.64),.30,.24)
glass = mat('Cutaway glass',(.25,.56,.65),.03,.12)
glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.85
glass.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.5

def finish(obj, name, m, parent=None, bevel=0):
    obj.name = name
    obj.data.materials.append(m)
    if parent:
        obj.parent = parent
    if bevel:
        mod=obj.modifiers.new('Edge radius','BEVEL')
        mod.width,mod.segments=bevel,2
        obj.modifiers.new('Machined normals','WEIGHTED_NORMAL')
    return obj

def cube(name, at, size, m, parent=None, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at)
    o=bpy.context.object
    for v in o.data.vertices:
        v.co.x*=size[0];v.co.y*=size[1];v.co.z*=size[2]
    return finish(o,name,m,parent,bevel)

def cyl(name, at, rad, depth, m, parent=None, n=48, axis='Y', bevel=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=rad,depth=depth,location=at)
    o=bpy.context.object
    if axis=='Y':o.rotation_euler.x=math.pi/2
    for p in o.data.polygons:
        if len(p.vertices)==4:p.use_smooth=True
    return finish(o,name,m,parent,bevel)

def tube(name,points,r,m,parent=None,closed=False):
    c=bpy.data.curves.new(name,'CURVE')
    c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=2
    s=c.splines.new('POLY');s.points.add(len(points)-1)
    for p,coord in zip(s.points,points):p.co=(*coord,1)
    s.use_cyclic_u=closed
    o=bpy.data.objects.new(name,c); scene.collection.objects.link(o)
    return finish(o,name,m,parent)

def ring(name,at,rad,r,m,parent=None,axis='Y'):
    bpy.ops.mesh.primitive_torus_add(major_segments=96,minor_segments=12,
        location=at,major_radius=rad,minor_radius=r)
    o=bpy.context.object
    if axis=='Y':o.rotation_euler.x=math.pi/2
    for p in o.data.polygons:p.use_smooth=True
    return finish(o,name,m,parent)

def empty(name,at=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None);scene.collection.objects.link(o)
    o.location=at;o.parent=parent
    return o

def point(center, radius, angle, y):
    return (center[0]+radius*math.cos(angle),y,center[1]+radius*math.sin(angle))

def local_ring(x,z,rad,a,y):
    return point((x,z),rad,a,y)

def key(o,prop,f):
    o.keyframe_insert(data_path=prop,frame=f)

def camera(name,pos,aim,lens):
    bpy.ops.object.camera_add(location=pos)
    o=bpy.context.object; o.name=name
    o.data.lens=lens; o.data.sensor_fit='VERTICAL'
    o.data.dof.use_dof=True;o.data.dof.aperture_fstop=8
    aim_camera(o,pos,aim)
    return o

def aim_camera(o,pos,aim):
    o.location=pos
    delta=Vector(aim)-Vector(pos)
    o.rotation_euler=delta.to_track_quat('-Z','Y').to_euler()
    o.data.dof.focus_distance=delta.length

def area(name,at,aim,watts,color,size):
    bpy.ops.object.light_add(type='AREA',location=at)
    o=bpy.context.object;o.name=name;o.data.energy=watts;o.data.color=color
    o.data.shape='DISK';o.data.size=size
    o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()

# Bench section of the same mechanism as the existing pilot: one small roller
# tangent to the rear tyre, belt to a second pulley, right-angle drive to the blade.
wheel_x,wheel_z=-.36,.72
tyre_rad=.55
roller_rad=.096
angle=math.radians(48)
rx=wheel_x+(tyre_rad+roller_rad)*math.cos(angle)
rz=wheel_z+(tyre_rad+roller_rad)*math.sin(angle)
px,pz=rx+.275,rz+.255
wheel=empty('Rear wheel',(wheel_x,0,wheel_z))
roller=empty('Driven roller',(rx,0,rz))
upper=empty('Belt driven pulley',(px,0,pz))
old=empty('Removable smooth roller cartridge')
sleeve=empty('Replacement rubber roller cartridge')
blade=empty('Vertical spindle',(px,-.017,pz+.095))
cube('Enamelled workshop backboard',(0,.42,1.2),(5,.06,5),navy,bevel=.025)
for i in range(-18,23):
    x=i*.1
    tube('Drafting grid vertical',[(x,.383,-1),(x,.383,3.3)],.00055,mint)
    tube('Drafting grid horizontal',[(-2,.383,x),(2,.383,x)],.00055,mint)
ring('Rear tyre casing',(0,0,0),.515,.035,rubber,wheel)
for off in [-.016,.016]:
    ring('Alloy rim lip',(0,off,0),.484,.008,silver,wheel)
for i in range(30):
    a=i*TAU/30
    tube('Crossed spoke',[point((0,0),.049,a-.70,.023*(-1)**i),point((0,0),.477,a,0)],.0022,steel,wheel)
for i in range(64):
    a=i*TAU/64
    pts=[point((0,0),.530,a-.016,-.026),point((0,0),.549,a+.014,0),point((0,0),.532,a-.014,.026)]
    tube('Chevron in tyre',pts,.002,tread,wheel)
cyl('Rear hub',(0,0,0),.053,.084,dark,wheel,bevel=.004)
cyl('Hex axle cap',(0,-.052,0),.018,.025,silver,wheel,6,bevel=.002)
tube('Tyre chalk line',[point((0,0),.497,angle,-.030),point((0,0),.538,angle,-.028)],.006,chalk,wheel)
ring('Rear tyre yellow witness',(0,-.026,0),.505,.0016,brass,wheel)
for hub,r in [(roller,.067),(upper,.057)]:
    cyl('Belt groove',(0,.086,0),r,.032,dark,hub,bevel=.002)
    for yy in [.063,.107]:
        cyl('Pulley rim',(0,yy,0),r+.004,.006,steel,hub,bevel=.001)
    cyl('Steel spindle',(0,.026,0),.018,.189,silver,hub,bevel=.002)
    if hub==upper:cyl('Hex key',(0,-.14,0),.016,.012,dark,hub,6,bevel=.001)
cyl('Polished friction drum',(0,0,0),roller_rad-.002,.141,steel,old,bevel=.003)
cyl('Roller front face',(0,-.076,0),roller_rad-.004,.007,silver,old,bevel=.002)
tube('Timing witness on roller',[(.026,-.082,0),(.085,-.082,0)],.0045,chalk,old)
# A distinct dark ribbed replacement cartridge, with a gold inner timing marker.
cyl('Replacement barrel core',(0,0,0),.087,.136,dark,sleeve,bevel=.004)
cyl('Replacement gold end plate',(0,-.074,0),.072,.009,brass,sleeve,bevel=.002)
cyl('Inset indigo bearing cap',(0,-.081,0),.059,.007,blue,sleeve,bevel=.002)
tube('Replacement white timing bar',[(.031,-.087,0),(.055,-.087,0)],.004,chalk,sleeve)
# The pull grips are integral to their cartridges; the axle stays on the backplate.
for cartridge,finish_mat in ((old,silver),(sleeve,dark)):
    cyl('Cartridge pull collar',(0,-.132,0),.031,.105,finish_mat,cartridge,bevel=.004)
    cyl('Pull lip',(0,-.188,0),.034,.009,finish_mat,cartridge,bevel=.003)
    for k in range(24):
        ang=k*TAU/24
        tube('Machined grip flute',[(.031*math.cos(ang),-.103,.031*math.sin(ang)),
            (.031*math.cos(ang),-.181,.031*math.sin(ang))],.0014,tread,cartridge)

sleeve_vertices=[]
sleeve_faces=[]
for y,rad in [(-.073,.089),(-.074,.094),(.074,.094),(.073,.089)]:
    for i in range(72):
        a=i*TAU/72
        sleeve_vertices.append((rad*math.cos(a),y,rad*math.sin(a)))
for band in range(4):
    for i in range(72):
        j=(i+1)%72
        sleeve_faces.append((band*72+i,band*72+j,((band+1)%4)*72+j,((band+1)%4)*72+i))
sleeve_mesh=bpy.data.meshes.new('Axial rubber sleeve wall')
sleeve_mesh.from_pydata(sleeve_vertices,[],sleeve_faces)
for poly in sleeve_mesh.polygons:poly.use_smooth=True
wall=bpy.data.objects.new('Moulded sleeve barrel',sleeve_mesh)
scene.collection.objects.link(wall)
finish(wall,wall.name,rubber,sleeve)
for yy in [-.073,-.035,.003,.04,.073]:
    ring('Annular rubber sleeve',(0,yy,0),roller_rad-.003,.004,rubber,sleeve)
for i in range(30):
    a=i*TAU/30
    tube('Rubber grip rib',[(math.cos(a)*.093,-.078,math.sin(a)*.093),
                           (math.cos(a+.045)*.093,.078,math.sin(a+.045)*.093)],.0047,tread,sleeve)
# Narrow endless belt seen behind the roller. Use physically tangent straight runs.
dx,dz=px-rx,pz-rz
axis=math.atan2(dz,dx)
tilt=math.acos((.067-.057)/math.hypot(dx,dz))
low_a=axis+tilt
path=[]
for i in range(33):path.append(point((rx,rz),.068,low_a+(TAU-2*tilt)*i/32,.086))
for i in range(33):path.append(point((px,pz),.058,axis-tilt+2*tilt*i/32,.086))
tube('Continuous fibre drive belt',path,.005,rubber,closed=True)
lengths=[]
for k,start in enumerate(path):
    end=path[(k+1)%len(path)]
    lengths.append((Vector(end)-Vector(start)).length)
perimeter=sum(lengths)
def beltpoint(dist):
    dist%=perimeter
    for k,length in enumerate(lengths):
        if dist<=length+1e-9:
            return Vector(path[k]).lerp(Vector(path[(k+1)%len(path)]),dist/length)
        dist-=length
    return Vector(path[0])
marks=[cyl('Brass belt travel witness',(0,0,0),.005,.012,brass,n=10) for _ in range(7)]
# Gear faces, teeth and shaft make the right angle and blade load visible.
cyl('Bevel pinion hub',(0,-.024,0),.044,.026,brass,upper,bevel=.004)
for i in range(12):
    a=i*TAU/12
    o=cube('Input pinion tooth',point((0,0),.045,a,-.027),(.013,.023,.012),brass,upper,bevel=.002)
    o.rotation_euler.y=-a
cyl('Blade crown gear',(0,0,-.052),.048,.014,steel,blade,axis='Z',bevel=.003)
for i in range(12):
    a=i*TAU/12
    o=cube('Crown tooth',(.044*math.cos(a),.044*math.sin(a),-.060),(.012,.015,.01),silver,blade,.001)
    o.rotation_euler.z=a
cyl('Vertical drive shaft',(0,0,.045),.010,.204,silver,blade,axis='Z',bevel=.0015)
for i in range(4):
    a=i*math.pi/2
    o=cube('Blender blade',(.04*math.cos(a),.04*math.sin(a),.155),(.09,.014,.007),silver,blade,.002)
    o.rotation_euler=(.14*(1 if i%2 else -1),0,a+.15)
# Mount brackets go behind the cut into the guard.
for cx,cz in [(rx,rz),(px,pz)]:
    cyl('Cast rear bearing',(cx,.185,cz),.060,.095,blue,bevel=.007)
    cyl('Bearing insert',(cx,.128,cz),.038,.014,steel,bevel=.002)
    for side in [-1,1]:
        cyl('Bronze bearing fastener',(cx+.043*side,.127,cz),.005,.013,brass,n=6)
tube('Return edge of guard',[(rx-.074,.147,rz-.07),(rx+.06,.147,rz-.12),(px+.124,.147,pz-.01),(px+.110,.147,pz+.133)],.013,blue)
# Retain the rear half of the vessel and the rolled front/back cut surfaces, so the blade can be seen.
jug_base=pz+.225
profile=[(.086,0),(.087,.019),(.130,.27),(.133,.295),(.143,.302),(.143,.309),(.131,.309),(.125,.294),(.079,.018),(.078,.006)]
verts=[];faces=[]
for i in range(41):
    a=math.pi*i/40
    for radius,z in profile:
        verts.append((px+radius*math.cos(a),-.017+radius*math.sin(a),jug_base+z))
for i in range(40):
    for j in range(len(profile)-1):
        k=i*len(profile)+j
        faces.append((k,k+len(profile),k+len(profile)+1,k+1))
mesh=bpy.data.meshes.new('Sectioned jug glass mesh');mesh.from_pydata(verts,[],faces)
jar=bpy.data.objects.new('Rear half of locked jug',mesh);scene.collection.objects.link(jar);finish(jar,jar.name,glass)
for side in [-1,1]:
    tube('Polished glass edge',[(px+side*radius,-.017,jug_base+z) for radius,z in profile],.0025,rim)
for k in range(3):
    ring('Bayonet collar',(px,-.017,jug_base-.006-.009*k),.082,.005,blue,axis='Z')
fruit=[]
for i in range(7):
    a=i*2.40;rr=.049*(.6+.4*math.cos(i)**2)
    xyz=(px+rr*math.cos(a),-.020+rr*math.sin(a),jug_base+.048+.022*i)
    o=cube('Cut watermelon',xyz,(.043+.007*(i%2),.039,.044),red,bevel=.008)
    o.rotation_euler=(i*.31,-i*.46,i*.14);fruit.append((o,xyz))
liquid=cyl('Blending fruit pulp',(px,-.017,jug_base+.052),.081,.096,red2,axis='Z',bevel=.004)
bpy.ops.object.camera_add()
cam=bpy.context.object;cam.name='Friction drive section camera';cam.data.lens=42
cam.data.sensor_fit='VERTICAL';cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=8
scene.camera=cam
area('Softbox reflected in roller',(-1.2,-2.3,3.3),(0,0,1.1),230,(1,.88,.70),2.15)
area('Cool sky fill',(1.5,-1.4,2.6),(0,0,1.2),130,(.56,.8,1),1.65)
area('Thin warm rim',(-.9,.18,2.9),(0,0,1.2),100,(1,.72,.38),.9)
def ease(t):
    t=min(1,max(0,t));return t*t*(3-2*t)
import sys
sys.path.insert(0,str(OUT))
from bar_hand import left_hand
arm,grip,skin=left_hand(scene,mat,empty)
def motion_path(t,keys):
    if t<=keys[0][0]:return Vector(keys[0][1])
    for (a,lo),(b,hi) in zip(keys,keys[1:]):
        if t<=b:return Vector(lo).lerp(Vector(hi),ease((t-a)/(b-a)))
    return Vector(keys[-1][1])
# Out-of-shot trays are on the left, beyond the hand/axle working envelope.
park=(-.98,-.28,.23);supply=(-1.01,-.29,.49)
origin=(0,0,0);axial_clear=(0,-.22,0);show_cartridge=(-.18,-.22,.060)
old_keys=[(0,origin),(8.55,origin),(9.05,axial_clear),(9.30,show_cartridge),
    (9.60,show_cartridge),(10.20,park)]
new_keys=[(0,supply),(10.61,supply),(11.05,show_cartridge),(11.38,show_cartridge),
    (11.74,axial_clear),(12.55,origin)]
hand_keys=[(0,park),(7.35,park),(8.0,(.024,-.016,.044)),*old_keys[1:],
    (10.43,supply),*new_keys[1:],(12.9,(0,-.017,.027)),(13.25,(-.09,-.040,.095)),(14.25,park)]
def pose_hand(t):
    arm.location=Vector((rx,-.145,rz))+motion_path(t,hand_keys)
    grip.value=ease((t-7.96)/.59)*(1-ease((t-12.55)/.56))*(1-.95*ease((t-10.23)/.13)*(1-ease((t-10.40)/.16)))
    key(arm,'location',f);key(grip,'value',f)

turns=roll=0
stop_angle=0
for f in range(1,scene.frame_end+1):
    t=(f-1)/PREVIEW_FPS
    brake=1-ease((t-6.44)/.66);restart=ease((t-14.6)/.7)
    trial_time=t if t<14.6 else t-15
    cadence=.31*(brake+restart)*(1+.11*math.sin(2.9*trial_time))
    if f>1:
        turns+=cadence/PREVIEW_FPS
        roll+=cadence/PREVIEW_FPS*tyre_rad/roller_rad*(.155*brake+restart)
    wheel.rotation_euler.y=-TAU*turns
    roller.rotation_euler.y=TAU*roll
    upper.rotation_euler.y=TAU*roll*.067/.057
    blade.rotation_euler.z=-upper.rotation_euler.y
    for ob in (wheel,roller,upper,blade):key(ob,'rotation_euler',f)
    for j,m in enumerate(marks):
        m.location=beltpoint(j*perimeter/len(marks)-roll*TAU*.067)
        key(m,'location',f)
    if t<7.15:stop_angle=roller.rotation_euler.y
    for cartridge,keys in ((old,old_keys),(sleeve,new_keys)):
        cartridge.location=Vector((rx,0,rz))+motion_path(t,keys)
        cartridge.rotation_euler.y=(min(stop_angle,roller.rotation_euler.y) if cartridge==old else max(0,roller.rotation_euler.y-stop_angle))
        key(cartridge,'rotation_euler',f);key(cartridge,'location',f)
    pose_hand(t)
    blend=ease((t-17.4)/5.6)
    for j,(ob,xyz) in enumerate(fruit):
        aa=blend*(j*.16+2.1)
        dx=xyz[0]-px;dy=xyz[1]+.017
        ob.location=(px+(dx*math.cos(aa)-dy*math.sin(aa))*(1-blend*.65),
                     -.017+(dx*math.sin(aa)+dy*math.cos(aa))*(1-blend*.65),
                     xyz[2]+(jug_base+.025-xyz[2])*blend)
        ob.scale=(max(.002,1-blend),)*3;key(ob,'location',f);key(ob,'scale',f)
    liquid.scale=(.80+.2*blend,.80+.2*blend,.01+.99*blend)
    liquid.location.z=jug_base+.007+.048*blend;key(liquid,'scale',f);key(liquid,'location',f)
    # The two main tests share a locked camera; track up the shaft only after the comparison.
    track=ease((t-20.0)/2.9)
    service=ease((t-6.5)/1.05)*(1-ease((t-13.45)/1.10))
    aim=Vector((rx-.035,-.015,rz+.00)).lerp(Vector((px,-.02,jug_base+.075)),track)
    aim+=Vector((-.19*service,0,.09*service))
    pos=aim+Vector((.57+.07*track,-1.32+.43*track-.90*service,.39+.08*track+.42*service))
    aim_camera(cam,pos,aim)
    for prop in ('rotation_euler','location'):key(cam,prop,f)
    key(cam.data.dof,'focus_distance',f)
scene.frame_set(1)
scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'friction_drive.blend'))
if '--preview' in sys.argv or '--check' in sys.argv:
    folder=OUT/'.drive-preview'
    folder.mkdir(exist_ok=True)
    # This scene is deliberately constrained to a tiny CPU preview. One process, two CPU threads.
    frames=[62,66,69,73,76,80,83,86,90,94,97,101,104,107,110,113,117,128,153] if '--check' in sys.argv else range(1,scene.frame_end+1)
    for f in frames:
        path=folder/f'{f:04d}.jpg'
        if path.exists():continue
        scene.frame_set(f);scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        if f%12==0:print(f'CPU preview {f}/{scene.frame_end}',flush=True)
