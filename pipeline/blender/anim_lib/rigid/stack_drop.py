"""Drop forty linked car meshes into registered parking positions on a moving pan."""
import math

from ..core import Progress, drive, material, mesh, object_in, stagger


def _car(scene):
    verts,faces,indices = [],[],[]
    def hull(rings,mat):
        start = len(verts)
        for z,l,w in rings:
            verts.extend([(x*l,y*w,z) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))])
        faces.append(tuple(start+i for i in (3,2,1,0)))
        indices.append(mat)
        for r in range(len(rings)-1):
            a = start+4*r
            for j in range(4):
                faces.append((a+j,a+(j+1)%4,a+4+(j+1)%4,a+4+j))
                indices.append(mat)
        faces.append(tuple(start+4*(len(rings)-1)+i for i in range(4)))
        indices.append(mat)
    hull([(.15,.47,.45),(.26,.50,.50),(.53,.48,.48)],0)
    hull([(.53,.43,.45),(.92,.366,.41)],1)
    hull([(.92,.366,.41),(1,.37,.42)],0)
    for x in (-.30,.30):
        for y in (-.47,.47):
            base = len(verts)
            for side in (-.055,.055):
                for i in range(16):
                    a = math.tau*i/16
                    verts.append((x+.096*math.cos(a),y+side,.245+.245*math.sin(a)))
            faces.extend([tuple(base+i for i in reversed(range(16))),tuple(base+16+i for i in range(16))])
            indices.extend([2,2])
            for i in range(16):
                faces.append((base+i,base+(i+1)%16,base+16+(i+1)%16,base+16+i))
                indices.append(2)
    obj = mesh(None,"Die-cast estate",verts,faces,material("Car enamel",(.82,.18,.054),.26))
    obj.data.materials.append(material("Smoked glass",(.05,.12,.16),.22))
    obj.data.materials.append(material("Tyres",(.031,.041,.044)))
    for poly,idx in zip(obj.data.polygons,indices):
        poly.material_index = idx
    return obj


def build(scene,target,frame_start,frame_end,**params):
    """Target origin is the pan's load surface. Optional car is a local mesh with +Z up."""
    import bpy
    from mathutils import Matrix, Vector
    count = params.get("count",40)
    cols,rows = params.get("grid",(4,2))
    length,width,height = params.get("car_size",(.56,.27,.22))
    if min(count,cols,rows,length,width,height) <= 0:
        raise ValueError("Positive car dimensions, count and grid required")
    prog = Progress(scene,"rigid/stack_drop",frame_start,frame_end,
                    params.get("registry"),params.get("region"))
    asset = params.get("car")
    if asset:
        data = asset.data.copy()
        low = Vector(tuple(min(v.co[k] for v in data.vertices) for k in range(3)))
        high = Vector(tuple(max(v.co[k] for v in data.vertices) for k in range(3)))
        size = high-low
        data.transform(Matrix.Diagonal(Vector((1/size.x,1/size.y,1/size.z,1))) @
                       Matrix.Translation((-(high.x+low.x)/2,-(high.y+low.y)/2,-low.z)))
    else:
        template = _car(scene)
        data = template.data
        bpy.data.objects.remove(template)
    drop = float(params.get("drop_height",2.30))
    if drop <= 0:
        raise ValueError("drop_height must be positive")
    stack = []
    for i in range(count):
        layer,slot = divmod(i,cols*rows)
        row,col = divmod(slot,cols)
        obj = object_in(scene,f"Stack car {i+1:02}",data,target)
        obj.location = ((col-(cols-1)/2)*length*1.09,(row-(rows-1)/2)*width*1.18,0)
        obj.scale = (length,width,height)
        # Space actual touchdown times by frame, independent of master easing.
        hit_frame = frame_start + (frame_end-frame_start)*(.035+.92*i/max(1,count-1))
        hit = prog.fcurve.evaluate(hit_frame)
        fall = stagger("p",hit-.54,.54)
        rebound = stagger("p",hit,min(.05,1-hit))
        z = layer*height
        # The same wheel and roof elevations match exactly on every touchdown.
        drive(obj,"location",prog.control,
              f"{z}+{drop}*(1-{fall}**2)+{height*.16}*4*{rebound}*(1-{rebound})",2)
        drive(obj,"rotation_euler",prog.control,f".055*sin(pi*{fall})",1)
        obj["support_z"] = z
        obj["touchdown_frame"] = hit_frame
        stack.append(obj)
    return prog.result(stack)
