"""A wet shotcrete fan rasters across both walls of a rebar corner and its floor."""
import math
from random import Random

from mathutils import Vector

from ..core import box, drive, emit_debris, material, mesh, object_in
from ..process_geometry import start, tube


def build(scene, target, frame_start, frame_end, **params):
    width, length, height = params.get("size", (2.1, 1.40, 1.18))
    thick = params.get("thickness", .092)
    if min(width, length, height, thick) <= 0 or thick >= .18*min(width, length, height):
        raise ValueError("Coat must fit inside both walls")
    minimum_frames = math.ceil(2.5*scene.render.fps/scene.render.fps_base)
    if frame_end-frame_start < minimum_frames:
        raise ValueError(f"Shotcrete needs at least {minimum_frames} frame intervals (2.5 s)")
    prog, root = start(scene, target, "build/shotcrete_coat", frame_start, frame_end, params)
    back, side = length/2, -width/2
    steel = material("Oxidized reinforcing bar", (.26, .114, .048), .68)
    form = material("Excavated substrate", (.285, .203, .115))
    mortar = params.get("material") or material("Fresh shotcrete", (.53, .55, .53), .76)
    tool = material("Nozzle ferrule", (.17, .21, .22), .39)
    origins = [Vector(pt) for pt in ((width/2, back, 0), (side, back, 0), (side, -back, 0))]
    axes_u = [Vector(pt) for pt in ((-width, 0, 0), (0, -length, 0), (width, 0, 0))]
    axes_v = [Vector(pt) for pt in ((0, 0, height), (0, 0, height), (0, length, 0))]
    normals = [Vector(pt) for pt in ((0, -1, 0), (1, 0, 0), (0, 0, 1))]

    def point(panel, u, v):
        return origins[panel] + axes_u[panel]*u + axes_v[panel]*v

    box(scene, "Back form", (0, back+.037, height/2), (width, .074, height), form, root)
    box(scene, "Side form", (side-.037, 0, height/2), (.074, length, height), form, root)
    box(scene, "Floor form", (0, 0, -.037), (width, length, .074), form, root)
    # Two overlapping passes per face. The last point on each face is the
    # first on the next face, so a single gun can turn through both corners.
    strokes = [
        (0, [(1,.23), (.04,.23), (.04,.77), (1,.77)]),
        (1, [(0,.77), (.96,.77), (.96,.23), (0,.23), (0,0)]),
        (2, [(0,1), (0,.77), (.96,.77), (.96,.23), (.025,.23)])]
    legs = []
    total = 0.
    for panel, stops in strokes:
        for a,b in zip(stops,stops[1:]):
            distance = (point(panel,*a)-point(panel,*b)).length
            legs.append((panel,a,b,total,total+distance))
            total += distance

    def pose(p):
        distance = min(1,max(0,p))*total
        for panel,a,b,start_d,end_d in legs:
            if distance <= end_d:
                break
        t = (distance-start_d)/(end_d-start_d)
        # Round each reversal without stalling the material flow.
        t = t*(.4+.6*t*(3-2*t))
        return panel, a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t

    rng = Random(58)
    nx, ny = 32, 20
    patches = []
    for panel,normal in enumerate(normals):
        for j in range(8):
            v = (j+.5)/8
            tube(scene,"Horizontal steel",[point(panel,u,v)+normal*.031 for u in (0,1)],
                 .013,steel,root,8)
        for i in range(11):
            u = (i+.5)/11
            tube(scene,"Cross steel",[point(panel,u,v)+normal*.044 for v in (0,1)],
                 .013,steel,root,8)
        base = [point(panel,i/nx,j/ny)+normal*.002 for j in range(ny+1) for i in range(nx+1)]
        faces = [(k,k+1,k+nx+2,k+nx+1) for j in range(ny) for i in range(nx)
                 for k in [j*(nx+1)+i]]
        obj = mesh(scene,"Mortar patch",base,faces,form.copy(),root)
        mat = obj.data.materials[0]
        tree = mat.node_tree
        coords = tree.nodes.new("ShaderNodeTexCoord")
        xyz = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(coords.outputs["Object"],xyz.inputs[0])
        axis = (1,0,2)[panel]
        ramp = tree.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = origins[panel][axis]+normal[axis]*.002
        ramp.inputs["From Max"].default_value = origins[panel][axis]+normal[axis]*.040
        tree.links.new(xyz.outputs[axis],ramp.inputs[0])
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = form.diffuse_color
        mix.inputs[2].default_value = mortar.diffuse_color
        tree.links.new(ramp.outputs[0],mix.inputs[0])
        tree.links.new(mix.outputs[0],tree.nodes.get("Principled BSDF").inputs["Base Color"])
        obj.shape_key_add(name="Basis")
        patches.append((obj,base,[rng.uniform(.94,1.08)*thick for _ in base],[0.]*len(base)))

    nozzle = object_in(scene,"Moving shotcrete nozzle",parent=root)
    offset = Vector((.33,-1.02,.32)).normalized()*1.01
    tube(scene,"Nozzle tip",[offset,offset*1.32],.066,tool,nozzle)
    tube(scene,"Nozzle locking collar",[offset*1.05,offset*1.13],.080,
         material("Ochre gun coupling",(.78,.34,.065),.42),nozzle)
    tube(scene,"Gunite supply hose",[offset*1.28,offset*1.52,
         offset*1.69+Vector((.14,0,-.13)),offset*1.85+Vector((.28,0,-.37))],
         .077,material("Rubber feed hose",(.045,.058,.054)),nozzle)

    # A broken, granular plume. Noise advects down its length. The inner
    # stream stays dense, the outer envelope is mostly air between packets.
    def spray_material(label, threshold):
        mat = material(label,(.75,.73,.65),.86)
        tree = mat.node_tree
        uv = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.noise_dimensions = '4D'
        noise.inputs["Scale"].default_value = 24
        shift = tree.nodes.new("ShaderNodeVectorMath")
        shift.operation = 'ADD'
        tree.links.new(uv.outputs["Object"],shift.inputs[0])
        for axis in range(3):
            drive(shift.inputs[1],"default_value",prog.control,f"{offset[axis]*6:.5f}*p",axis)
        tree.links.new(shift.outputs[0],noise.inputs["Vector"])
        ramp = tree.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = threshold
        ramp.inputs["From Max"].default_value = threshold+.17
        tree.links.new(noise.outputs["Fac"],ramp.inputs[0])
        tree.links.new(ramp.outputs[0],tree.nodes.get("Principled BSDF").inputs["Alpha"])
        return mat

    rings = 24
    fans = []
    for radius,threshold in ((.43,.32),(1.,.51)):
        verts = [offset.copy() for _ in range(2*rings)]
        faces = [(i,(i+1)%rings,rings+(i+1)%rings,rings+i) for i in range(rings)]
        fan = mesh(scene,"Shotcrete spray cone",verts,faces,spray_material("Wet spray",threshold),nozzle)
        fan.shape_key_add(name="Basis")
        fans.append((fan,radius))

    samples = {}
    # Bake both the fan and wet mesh from the same surface footprint at the
    # same frame. Substeps prevent thin gaps on short caller-supplied shots.
    ru, rv = .18, .39
    prev_p = 0.
    for frame in range(frame_start,frame_end+1):
        p = prog.fcurve.evaluate(frame)
        panel,u,v = pose(p)
        changed = set()
        for step in range(1,5):
            q = prev_p+(p-prev_p)*step/4
            idx,cu,cv = pose(q)
            obj,base,relief,depth = patches[idx]
            for j in range(max(0,math.ceil((cv-rv)*ny)), min(ny,math.floor((cv+rv)*ny))+1):
                for i in range(max(0,math.ceil((cu-ru)*nx)), min(nx,math.floor((cu+ru)*nx))+1):
                    k = j*(nx+1)+i
                    r2 = ((i/nx-cu)/ru)**2+((j/ny-cv)/rv)**2
                    cover = min(1,max(0,(1-r2)*2.8))
                    # A thin wetting coat appears with the very first impact.
                    add = relief[k]*cover*min(1,.16+q*80)
                    if add > depth[k]:
                        depth[k] = add
                        changed.add(idx)
        for idx in changed:
            obj,base,_,depth = patches[idx]
            # Each key stores only this frame's new mortar relative to the
            # preceding deposited surface. Past deposits remain in place.
            prior = obj.data.shape_keys.key_blocks[-1]
            key = obj.shape_key_add(name=f"Wet coat {frame}",from_mix=False)
            key.relative_key = prior
            for k,pt in enumerate(key.data):
                pt.co = base[k]+normals[idx]*depth[k]
            key.value = 0
            key.keyframe_insert(data_path="value",frame=frame-1)
            key.value = 1
            key.keyframe_insert(data_path="value",frame=frame)
        prev_p = p
        _,_,_,depth = patches[panel]
        z = depth[round(v*ny)*(nx+1)+round(u*nx)]
        # A rounded internal corner intersects both adjoining wet faces.
        hit = point(panel,u,v)+normals[panel]*(z+.002)
        if panel==0:
            hit.x = max(hit.x,side+thick)
        elif panel==1:
            hit.y = min(hit.y,back-thick)
            hit.z = max(hit.z,thick)
        else:
            hit.x = max(hit.x,side+thick)
            hit.y = min(hit.y,back-thick)
        nozzle.location = hit
        nozzle.keyframe_insert(data_path="location",frame=frame)
        samples[frame]=(hit.copy(),panel)
        for fan,radius in fans:
            prior = fan.data.shape_keys.key_blocks[-1]
            key = fan.shape_key_add(name=f"Contact fan {frame}",from_mix=False)
            key.relative_key = prior
            for i in range(rings):
                a = math.tau*i/rings
                du,dv = math.cos(a)*ru*radius,math.sin(a)*rv*radius
                ray = axes_u[panel]*du+axes_v[panel]*dv
                key.data[i].co = offset+ray*.075
                x,y = min(1,max(0,u+du)),min(1,max(0,v+dv))
                surface = depth[round(y*ny)*(nx+1)+round(x*nx)]
                key.data[rings+i].co = point(panel,x,y)+normals[panel]*(surface+.007)-hit
            key.value = 0
            key.keyframe_insert(data_path="value",frame=frame-1)
            key.value = 1
            key.keyframe_insert(data_path="value",frame=frame)
    grains = []
    for i in range(28):
        birth = prog.frame_at((i+.65)/29)
        hit,panel = samples[birth]
        velocity = normals[panel]*rng.uniform(.40,.86)+Vector((rng.uniform(-.18,.18),-.07,.44))
        grains.append((birth,hit,velocity,rng.uniform(.016,.028),thick if panel==2 else .012))

    def incoming(index,frame):
        birth, landing, *_ = grains[index]
        source = samples[frame][0]+offset*1.14
        return source.lerp(landing,max(0,1-(birth-frame)/3))

    debris = emit_debris(scene,root,"Rebound aggregate",grains,mortar,seed=89,
                         carried=incoming,carry_start=frame_start)
    return prog.result(debris)
