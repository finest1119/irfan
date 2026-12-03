"""Excavate adjoining lanes of a pool footprint and deposit both loads on the bank."""
import math
from bisect import bisect_right

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from random import Random

from ..core import Progress, action_curves, box, drive, material, mesh, object_in, stagger


def _exposed_soil(target, depth):
    # Rest Z minus shaded local Z follows the moving tooth, even on a
    # sloping or uneven top. Copy material slots to isolate other users.
    attr = target.data.attributes.new("Soil rest elevation", "FLOAT", "POINT")
    for item, vertex in zip(attr.data, target.data.vertices):
        item.value = vertex.co.z
    if not target.data.materials:
        target.data.materials.append(material("Soil", (.38,.22,.09)))
    for slot in target.material_slots:
        if slot.material is None:
            continue
        mat = slot.material.copy()
        slot.material = mat
        mat.use_nodes = True
        tree = mat.node_tree
        for bsdf in list(tree.nodes):
            if bsdf.type != "BSDF_PRINCIPLED":
                continue
            base = bsdf.inputs["Base Color"]
            old = base.links[0].from_socket if base.links else None
            dark = tree.nodes.new("ShaderNodeMixRGB")
            dark.blend_type = "MULTIPLY"
            dark.inputs[1].default_value = base.default_value
            dark.inputs[2].default_value = (.46,.32,.23,1)
            if old:
                tree.links.new(old,dark.inputs[1])
            coords = tree.nodes.new("ShaderNodeTexCoord")
            xyz = tree.nodes.new("ShaderNodeSeparateXYZ")
            tree.links.new(coords.outputs["Object"],xyz.inputs[0])
            rest = tree.nodes.new("ShaderNodeAttribute")
            rest.attribute_name = attr.name
            delta = tree.nodes.new("ShaderNodeMath")
            delta.operation = "SUBTRACT"
            tree.links.new(rest.outputs["Fac"],delta.inputs[0])
            tree.links.new(xyz.outputs["Z"],delta.inputs[1])
            gain = tree.nodes.new("ShaderNodeMath")
            gain.operation = "MULTIPLY"
            gain.use_clamp = True
            gain.inputs[1].default_value = 3/depth
            tree.links.new(delta.outputs[0],gain.inputs[0])
            tree.links.new(gain.outputs[0],dark.inputs[0])
            tree.links.new(dark.outputs[0],base)


def _interpolate(times, values, t):
    """Monotone cubic through the poses, with zero velocity at reversals."""
    k = min(len(times)-2, max(0, bisect_right(times,t)-1))
    h = times[k+1]-times[k]
    u = min(1,max(0,(t-times[k])/h))

    def tangent(i):
        if i == 0 or i == len(times)-1:
            return 0
        left = (values[i]-values[i-1])/(times[i]-times[i-1])
        right = (values[i+1]-values[i])/(times[i+1]-times[i])
        return 2*left*right/(left+right) if left*right > 0 else 0

    return ((1-u)**2*((1+2*u)*values[k]+u*h*tangent(k))
            + u*u*((3-2*u)*values[k+1]+(u-1)*h*tangent(k+1)))


def _profile(owner, prop, axis, prog, samples):
    # A driver mapping keeps the articulated rig and cut scrub-able from the
    # same master property, including when a caller retimes its two keys.
    # Blender merges F-curve abscissae within ~0.01. Use milliprogress
    # on the lookup axis to retain every sampled subframe.
    fc = drive(owner,prop,prog.control,"1000*p",axis)
    for mod in list(fc.modifiers):
        fc.modifiers.remove(mod)
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(samples))
    coords = [(1000*prog.fcurve.evaluate(prog.start+t*(prog.end-prog.start)),value)
              for t,value in samples]
    # Assign the whole array once. Per-key coordinate writes can reorder the
    # collection while it is being populated and silently move a key to zero.
    fc.keyframe_points.foreach_set("co",[v for pair in coords for v in pair])
    fc.extrapolation = 'CONSTANT'
    for key in fc.keyframe_points:
        key.interpolation = 'LINEAR'
    fc.update()


def _plate(scene,name,outline,thickness,mat,parent):
    n = len(outline)
    verts = [(x,y,z) for y in (-thickness/2,thickness/2) for x,z in outline]
    faces = [tuple(range(n)),tuple(reversed(range(n,2*n)))]
    faces += [(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
    obj = mesh(scene,name,verts,faces,mat,parent)
    bevel = obj.modifiers.new("Worn plate edges","BEVEL")
    bevel.width,bevel.segments = thickness*.09,2
    return obj


def _pin(scene,name,parent,x,z,radius,span,mat):
    n = 20
    verts = [(x+radius*math.cos(i*math.tau/n),y,z+radius*math.sin(i*math.tau/n))
             for y in (-span/2,span/2) for i in range(n)]
    faces = [(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
    faces += [tuple(range(n)),tuple(reversed(range(n,2*n)))]
    return mesh(scene,name,verts,faces,mat,parent)


def _machine(scene,target,base,w,boom_len,stick_len):
    steel = material("Manganese cutting steel",(.13,.155,.16),.38)
    paint = material("Ochre excavator enamel",(.91,.405,.033),.38)
    dark = material("Rubber tracks",(.043,.053,.054))
    glass = material("Smoked cabin glass",(.085,.205,.24),.22)
    pin_mat = material("Machined pivots",(.48,.51,.50),.32)
    chassis = object_in(scene,"Tracked undercarriage",parent=target)
    chassis.location = base
    for side in (-1,1):
        track = _plate(scene,"Track belt",[(-.51*w,.12*w),(-.42*w,.026*w),
                       (.38*w,.026*w),(.49*w,.12*w),(.41*w,.25*w),(-.42*w,.25*w)],
                       .20*w,dark,chassis)
        track.location.y = side*.28*w
        for i in range(4):
            _pin(scene,"Track roller",track,(i-1.5)*.21*w,.138*w,.075*w,.206*w,steel)
    cab = object_in(scene,"Slewing house",parent=chassis)
    box(scene,"Counterweight",(-.13*w,0,.36*w),(.82*w,.64*w,.26*w),paint,cab)
    box(scene,"Engine grille",(-.38*w,0,.508*w),(.27*w,.56*w,.045*w),steel,cab)
    box(scene,"Operator cab",(-.10*w,.18*w,.67*w),(.39*w,.25*w,.43*w),glass,cab)
    box(scene,"Cab roof",(-.10*w,.18*w,.907*w),(.44*w,.30*w,.055*w),paint,cab)
    boom = object_in(scene,"Boom shoulder",parent=cab)
    boom.location.z = .51*w
    stick = object_in(scene,"Dipper hinge",parent=boom)
    stick.location.x = boom_len
    wrist = object_in(scene,"Bucket wrist",parent=stick)
    wrist.location.x = stick_len
    # In each joint frame +X follows the pin-to-pin chord.
    for joint,span,elbow in ((boom,boom_len,.18*w),(stick,stick_len,.018*w)):
        outline = [(-.07*w,-.065*w),(.40*span,elbow-.07*w),(span,-.055*w),
                   (span+.052*w,.015*w),(.94*span,.075*w),
                   (.38*span,elbow+.12*w),(-.08*w,.105*w)]
        _plate(scene,"Welded box section",outline,.145*w,paint,joint)
        _pin(scene,"Pivot pin",joint,0,0,.087*w,.205*w,pin_mat)
    bucket = object_in(scene,"Cutting lip",parent=wrist)
    bucket.location = (-.32*w,0,-.41*w)
    # Open mouth between the teeth and upper hinge. Only the curved back
    # spans the cheeks, so the heaped load stays visible from above.
    outline = [(0,0),(.20*w,-.024*w),(.42*w,.051*w),(.49*w,.20*w),
               (.46*w,.37*w),(.32*w,.41*w),(.22*w,.26*w)]
    for side in (-1,1):
        cheek = _plate(scene,"Bucket cheek",outline,.026*w,steel,bucket)
        cheek.location.y = side*.386*w
    verts = [(x,y,z) for y in (-.389*w,.389*w) for x,z in outline[:6]]
    scoop = mesh(scene,"Rolled bucket back",verts,
                 [(i,i+1,i+7,i+6) for i in range(5)],steel,bucket)
    scoop.modifiers.new("Steel skin","SOLIDIFY").thickness = .025*w
    for i in range(5):
        tooth = _plate(scene,"Bucket tooth",[(0,0),(.11*w,.029*w),(.14*w,.068*w)],
                       .085*w,pin_mat,bucket)
        tooth.location.y = (i-2)*.156*w
    _pin(scene,"Wrist pin",wrist,0,0,.065*w,.49*w,pin_mat)
    # Opposed cylinder and piston share an axis between two moving pin eyes.
    for proximal,distal,start,end,span in [
            (cab,boom,(.21*w,0,.37*w),(.44*boom_len,0,.16*w),boom_len*.26),
            (boom,stick,(.48*boom_len,0,.20*w),(.10*stick_len,0,.12*w),boom_len*.32)]:
        mounts = []
        for part,point in ((proximal,start),(distal,end)):
            eye = object_in(scene,"Hydraulic pin eye",parent=part)
            eye.location = (point[0],-.10*w,point[2])
            mounts.append(eye)
        for a,b,rad,extent,mat in [(mounts[0],mounts[1],.046*w,span,paint),
                                   (mounts[1],mounts[0],.026*w,span*1.45,pin_mat)]:
            aim = object_in(scene,"Ram axis",parent=a)
            tracking = aim.constraints.new("DAMPED_TRACK")
            tracking.target,tracking.track_axis = b,'TRACK_X'
            rod = _pin(scene,"Hydraulic cylinder",aim,0,0,rad,extent,mat)
            rod.rotation_euler.z = -math.pi/2
            rod.location.x = extent/2
    return chassis,cab,boom,stick,wrist


def _soil_cut(target,prog,poses,times,contact,w,depth,tolerance,ramp):
    _,_,top = contact
    surface = [(v.index,*v.co) for v in target.data.vertices if abs(v.co.z-top)<=tolerance]
    weights = [0.] * len(target.data.vertices)
    for poly in target.data.polygons:
        if poly.normal.z > .6:
            area = poly.area*poly.normal.z/len(poly.vertices)
            for index in poly.vertices:
                weights[index] += area
    last = {}
    volumes = [0.,0.]
    if target.data.shape_keys is None:
        target.shape_key_add(name="Basis")
    for k, (t,pose) in enumerate(zip(times,poses)):
        x,y,z,yaw,curl,rock = pose
        if z >= top+tolerance:
            continue
        changes = []
        for index,vx,vy,vz in surface:
            dx,dy = vx-x,vy-y
            across = (-dx*math.sin(yaw)+dy*math.cos(yaw))/w
            along = (dx*math.cos(yaw)+dy*math.sin(yaw))/w
            grit = math.sin(23*vx+7*vy)*math.cos(19*vy-3*vx)
            width = .41+.048*grit+.022*math.sin(13*vx)
            u = abs(across)/width
            v = abs(along)/(.13+ramp)
            if u >= 1 or v >= 1:
                continue
            cut = max(0,vz-z)*(1-u**4)*(1-v*v)**2*(1+.065*grit)
            increment = cut-last.get(index,0)
            if increment > .00002*depth:
                changes.append((index,increment))
                last[index] = cut
                volumes[int(t>.5)] += weights[index]*increment
        if changes:
            key = target.shape_key_add(name=f"Lip contact {k}",from_mix=False)
            for index,increment in changes:
                key.data[index].co.z -= increment
            duration = prog.end-prog.start
            start = prog.fcurve.evaluate(prog.start+times[k-1]*duration)
            stop = prog.fcurve.evaluate(prog.start+t*duration)
            if stop<=start:
                raise ValueError("Cannot resolve consecutive contact samples")
            drive(key,"value",prog.control,stagger("p",start,stop-start))
    if len(last)<8 or min(volumes)<=0:
        raise ValueError("The two bucket paths need a tessellated top within surface_tolerance")


    return volumes


def _loads(scene,target,prog,pose_at,w,depth,top,volumes):
    """The same rough grains fill the bucket, slide out, fall and make the pile."""
    rng = Random(873)
    rock = bpy.data.meshes.new("Loam clod")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1)
    for v in bm.verts:
        v.co *= rng.uniform(.77,1.13)
    bm.to_mesh(rock)
    bm.free()
    rock.materials.append(material("Moist earth",(.26,.135,.057)))
    rock.materials.append(material("Crumb faces",(.31,.174,.077)))
    soil_nodes = rock.materials[0].node_tree
    noise = soil_nodes.nodes.new("ShaderNodeTexNoise")
    coords = soil_nodes.nodes.new("ShaderNodeTexCoord")
    soil_nodes.links.new(coords.outputs["Object"],noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 34/w
    colors = soil_nodes.nodes.new("ShaderNodeValToRGB")
    colors.color_ramp.elements[0].color = (.14,.067,.024,1)
    colors.color_ramp.elements[1].color = (.37,.216,.10,1)
    soil_nodes.links.new(noise.outputs["Fac"],colors.inputs[0])
    soil_nodes.links.new(colors.outputs[0],soil_nodes.nodes.get("Principled BSDF").inputs["Base Color"])
    for poly in rock.polygons:
        poly.material_index = int(rng.random()<.22)
    grains = []
    # A staggered, overlapping packing gives the load a crown above both cheeks.
    for scoop,(collect,dump) in enumerate(((.129,.37),(.612,.866))):
        for layer in range(3):
            for row in range(3-layer//2):
                for col in range(5-layer):
                    r = w*rng.uniform(.078,.106)
                    obj = object_in(scene,"Scoop load to spoil",rock,target)
                    obj.scale = (1.18*r,r,.86*r)
                    obj.rotation_euler.z = rng.uniform(-math.pi,math.pi)
                    obj.rotation_euler.y = rng.uniform(-.42,.42)
                    rotation = obj.rotation_euler.to_matrix()
                    hull = [rotation @ Vector(tuple(v.co[i]*obj.scale[i] for i in range(3)))
                            for v in rock.vertices]
                    offset = Vector(((.135+row*.102+.019*layer+rng.uniform(-.02,.02))*w,
                                     ((col-(4-layer)/2)*.137+rng.uniform(-.02,.02))*w,
                                     (.080+.134*layer+.047*row+rng.uniform(-.025,.025))*w))
                    enter = collect+rng.uniform(0,.07)
                    release = dump+.012*row+.009*(2-layer)+rng.uniform(0,.014)
                    grains.append(dict(obj=obj,offset=offset,hull=hull,enter=enter,release=release,
                                       lateral=rng.uniform(-.6,.6)*w,state="carried",scoop=scoop))
    duration = prog.end-prog.start
    fps = scene.render.fps/scene.render.fps_base
    dt = 1/fps
    def carried(g,t):
        x,y,z,yaw,angle,_ = pose_at(t)
        axes = Matrix.Rotation(yaw,3,'Z') @ Matrix.Rotation(angle,3,'Y')
        local = g["offset"].copy()
        slide = min(1,max(0,(t-g["release"]+.052)/.052))
        local.x -= slide*slide*.26*w
        local.z -= slide*slide*.047*w
        return Vector((x,y,z))+axes @ local
    for g in grains:
        buried = carried(g,g["enter"])
        buried.z = min(buried.z,top-depth*.73-max(v.z for v in g["hull"]))
        g["buried"] = buried
    # Reconstruct a granular heap at its angle of repose. Accumulate the
    # measured excavated volume only after the corresponding clods hit ground.
    # Surface fragments ride down the growing slope instead of stacking on
    # unsupported points high above the bank.
    centre = sum((carried(g,g["release"]) for g in grains),Vector())/len(grains)
    ground_mesh = BVHTree.FromPolygons([v.co for v in target.data.vertices],
                                       [p.vertices[:] for p in target.data.polygons])
    def ground(x,y):
        hit = ground_mesh.ray_cast((x,y,top+2*depth),(0,0,-1))[0]
        return hit.z if hit is not None else top

    axis_x,axis_y,slope = 1.11,.90,.76
    def radius(volume):
        return (3*volume/(math.pi*axis_x*axis_y*slope))**(1/3)
    def mound(x,y,reach):
        dx,dy = (x-centre.x)/axis_x,(y-centre.y)/axis_y
        a = math.atan2(dy,dx)
        ragged = 1+.054*math.sin(5*a)+.028*math.sin(11*a+.6)+.025*math.sin(x*24+y*15)
        return slope*max(0,reach-math.hypot(dx,dy)/ragged)
    extent = radius(sum(volumes))*1.16
    verts,faces = [(centre.x,centre.y,ground(centre.x,centre.y)-.016*w)],[]
    n = 48
    for row in range(1,15):
        for i in range(n):
            a = i*math.tau/n
            x = centre.x+axis_x*extent*row/14*math.cos(a)
            y = centre.y+axis_y*extent*row/14*math.sin(a)
            verts.append((x,y,ground(x,y)-.016*w))
            k = 1+(row-1)*n+i
            nxt = 1+(row-1)*n+(i+1)%n
            faces.append((0,k,nxt) if row==1 else (k-n,k,nxt,nxt-n))
    pile = mesh(scene,"Deposited spoil pile",verts,faces,rock.materials[0],target)
    basis = pile.shape_key_add(name="Basis")
    previous = basis
    counts = [sum(g["scoop"]==s for g in grains) for s in (0,1)]
    deposited,visible = 0.,0.
    for f in range(prog.start,prog.end+1+math.ceil(fps*2)):
        t = (f-prog.start)/duration
        reach = radius(visible)
        for g in grains:
            if g["state"]=="carried":
                pos = carried(g,max(g["enter"],min(t,g["release"])))
                fraction = min(1,max(0,(t-g["enter"])/.042))
                pos = g["buried"].lerp(pos,fraction*fraction*(3-2*fraction))
                if t >= g["release"]:
                    yaw = pose_at(g["release"])[3]
                    g["vel"] = Vector((-.44*w*math.cos(yaw)-math.sin(yaw)*g["lateral"],
                                       -.44*w*math.sin(yaw)+math.cos(yaw)*g["lateral"],-.48*w))
                    g["state"] = "fall"
            else:
                pos,vel = g["pos"].copy(),g["vel"]
                if g["state"]=="fall":
                    pos += vel*dt
                    pos.z -= 4.905*dt*dt
                    vel.z -= 9.81*dt
                else:
                    pos.x += vel.x*dt
                    pos.y += vel.y*dt
                    vel *= .91
                bed = ground(pos.x,pos.y)+max(0,mound(pos.x,pos.y,reach)-.016*w)
                foot = min(v.z for v in g["hull"])
                if pos.z+foot<=bed or g["state"]=="land":
                    if g["state"]=="fall":
                        s = g["scoop"]
                        deposited += volumes[s]/counts[s]
                        outward = Vector((pos.x-centre.x,pos.y-centre.y,0))
                        vel.x,vel.y,vel.z = (outward.normalized()*rng.uniform(.55,1.4)*w)
                        g["state"] = "land"
                    pos.z = bed-foot
            g["pos"] = pos
            g["obj"].location = pos
            g["obj"].keyframe_insert(data_path="location",frame=f)
        next_volume = visible+.33*(deposited-visible)
        if next_volume-visible > sum(volumes)*.0001:
            visible = next_volume
            key = pile.shape_key_add(name=f"Loam deposited {f}",from_mix=False)
            key.relative_key = previous
            for vert,(x,y,z) in zip(key.data,verts):
                vert.co.z = z+mound(x,y,radius(visible))
            key.value = 0.
            key.keyframe_insert(data_path="value",frame=f)
            key.value = 1.
            key.keyframe_insert(data_path="value",frame=f+1)
            previous = key
        elif all(g["state"]=="land" and g["vel"].length<.003 for g in grains):
            break
    for g in grains:
        for fc in action_curves(g["obj"]):
            for key in fc.keyframe_points:
                key.interpolation = 'LINEAR'
    return [g["obj"] for g in grains]


def build(scene,target,frame_start,frame_end,**params):
    length,w,depth = (params.get("length",6.8),params.get("width",2.25),params.get("depth",1.83))
    x0,y0,top = params.get("contact",(-length/2,0,0))
    ramp = params.get("lip_fraction",.10)
    if min(length,w,depth)<=0 or target.data.users>1 or not 0<ramp<.5:
        raise ValueError("Use positive dimensions, single-user soil and lip_fraction in (0,.5)")
    prog = Progress(scene,"remove/dig",frame_start,frame_end,params.get("registry"),params.get("region"))
    bx,by = params.get("base_xy",(x0-.17*length,y0+.65*w))
    sx,sy = params.get("spoil_xy",(x0+.22*length,y0-1.75*w))
    # Two 30 fps bites with distinct approach, drag/curl, lift, swing, tip,
    # and empty return. Positive heights are in bucket widths, cuts in depths.
    stops = [
        (0,.95,-.33,.38,-.58),(.068,.95,-.33,0,-.42),
        (.126,.84,-.33,-.74,-.22),(.16,.73,-.33,-.91,-.11),
        (.225,.35,-.33,-.92,.33),(.266,.18,-.33,-.83,.54),
        (.295,.12,-.33,.32,.68),(.326,.15,-.52,.80,.68),
        (.364,None,0,.83,.43),(.412,None,0,.63,-1.14),
        (.454,None,0,.72,-1.26),(.498,.62,-.56,.85,-.64),
        (.537,.975,.27,.45,-.55),(.558,.975,.27,0,-.43),
        (.62,.86,.27,-.83,-.23),(.659,.70,.27,-1,-.13),
        (.704,.44,.27,-1,.29),(.735,.28,.27,-.81,.44),
        (.762,.18,.27,-.39,.58),(.784,.13,.18,.06,.66),
        (.805,.14,-.34,.33,.70),(.831,.18,-1.01,.60,.54),(.866,None,0,.78,-.40),
        (.879,None,0,.75,-.77),(.903,None,0,.72,-1.17),
        (.947,.31,-1.39,.72,-.92),(1,.46,-.75,.63,-.55)]
    times,polar,angles,heights,curls = [],[],[],[],[]
    for t,u,v,z,angle in stops:
        x,y = (sx,sy) if u is None else (x0+length*u,y0+v*w)
        times.append(t)
        polar.append(math.hypot(x-bx,y-by))
        yaw = math.atan2(y-by,x-bx)
        if angles:
            yaw = angles[-1]+math.remainder(yaw-angles[-1],math.tau)
        angles.append(yaw)
        heights.append(top+z*(w if z>=0 else depth))
        curls.append(angle)

    def pose_at(t):
        radius,yaw,z,curl = (_interpolate(times,channel,t) for channel in
                             (polar,angles,heights,curls))
        rock = .036*(math.sin(4*math.pi*t-.7)+.45*math.sin(12*math.pi*t))*math.sin(math.pi*t)
        return bx+radius*math.cos(yaw),by+radius*math.sin(yaw),z,yaw,curl,rock

    samples = sorted({round(t,8) for t in times+[i/180 for i in range(181)]})
    poses = [pose_at(t) for t in samples]
    boom_len = .55*(max(polar)+.54*w)
    stick_len = boom_len*.94
    chassis,cab,boom,stick,wrist = _machine(scene,target,(bx,by,top),w,boom_len,stick_len)
    channels = [[] for _ in range(5)]
    for t,(x,y,z,yaw,curl,rock) in zip(samples,poses):
        radius = math.hypot(x-bx,y-by)
        reach = radius+w*(.32*math.cos(curl)+.41*math.sin(curl)-.51*math.sin(rock))
        rise = z-top+w*(.41*math.cos(curl)-.32*math.sin(curl)-.51*math.cos(rock))
        distance = math.hypot(reach,rise)
        def acos(v):
            return math.acos(min(1,max(-1,v)))
        shoulder = -math.atan2(rise,reach)-acos((distance**2+boom_len**2-stick_len**2)/
                                                (2*distance*boom_len))
        elbow = acos((distance**2-boom_len**2-stick_len**2)/(2*boom_len*stick_len))
        for seq,val in zip(channels,(yaw,rock,shoulder-rock,elbow,curl-shoulder-elbow)):
            seq.append((t,val))
    for seq,obj,axis in zip(channels,(cab,cab,boom,stick,wrist),(2,1,1,1,1)):
        _profile(obj,"rotation_euler",axis,prog,seq)
    _exposed_soil(target,depth)
    volumes = _soil_cut(target,prog,poses,samples,(x0,y0,top),w,depth,
              params.get("surface_tolerance",.08),ramp)
    return prog.result(_loads(scene,target,prog,pose_at,w,depth,top,volumes))
