"""Section vectors anchored at the slab. Grow, combine, or show opposed loads."""
import math

from ..core import Progress, drive, material, mesh, object_in


def _arrow_mesh(scene,parent,mat):
    n = 24
    verts = [(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z)
             for z,r in ((-1,.084),(-.32,.084),(-.32,.19),(0,0)) for i in range(n)]
    faces = [(row*n+i,row*n+(i+1)%n,(row+1)*n+(i+1)%n,(row+1)*n+i)
             for row in range(3) for i in range(n)]
    faces.append(tuple(reversed(range(n))))
    return mesh(scene,"Hydrostatic vector",verts,faces,mat,parent)


def build(scene,target,frame_start,frame_end,**params):
    """anchors=(x,y,z,depth) in slab coordinates. Use the same target for merge."""
    mode = params.get("mode","grow")
    if mode not in ("grow","merge","balance"):
        raise ValueError("mode must be grow, merge or balance")
    prog = Progress(scene,"fx/pressure_arrows",frame_start,frame_end,
                    params.get("registry"),params.get("region"))
    if mode == "merge":
        field = target.get("jb_pressure_field")
        if field is None:
            raise ValueError("Build the preceding grow field on this target before merge")
        drive(field,'["merge"]',prog.control,"p")
        return prog.result()
    anchors = list(params.get("anchors",[(-1.08,0,-.18,1.20),(-.54,0,-.09,1.05),
                                         (0,0,0,.90),(.54,0,.09,.75),(1.08,0,.18,.60)]))
    if not anchors or min(d for x,y,z,d in anchors)<=0:
        raise ValueError("Provide at least one positive depth")
    field = object_in(scene,"Slab pressure field",parent=target)
    field["merge"] = 0.
    if mode == "grow":
        target["jb_pressure_field"] = field
    center = min(range(len(anchors)),key=lambda i:abs(anchors[i][0])+abs(anchors[i][1]))
    cx,cy,cz,_ = anchors[center]
    load = params.get("material") or material("Groundwater force",(.98,.42,.04),.32)
    weight = params.get("weight_material") or material("Pool weight",(.03,.56,.79),.32)
    for mat in (load,weight):
        if mat in (params.get("material"),params.get("weight_material")):
            continue
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value = mat.diffuse_color
        shader.inputs["Emission Strength"].default_value = .85
    for i,(x,y,z,depth) in enumerate(anchors):
        for sign in ((1,-1) if mode == "balance" else (1,)):
            carrier = object_in(scene,"Force application point",parent=field)
            carrier.location = (x,y,z+(params.get("slab_thickness",.16) if sign < 0 else 0))
            arrow = _arrow_mesh(scene,carrier,load if sign>0 else weight)
            if sign<0:
                arrow.rotation_euler.x = math.pi
            if mode=="balance":
                drive(arrow,"scale",prog.control,f"{depth}*(1+.14*sin(4*pi*p))",2)
                continue
            drive(arrow,"scale",prog.control,f"{depth}*p*(1+.045*sin(3*pi*p))",2)
            for axis,(start,finish) in enumerate(zip((x,y,z),(cx,cy,cz))):
                _merge_drive(carrier,"location",field,f"{start}+({finish-start})*m",axis)
            if i == center:
                # A short flare as the last vectors arrive, then settle on the resultant.
                gain = "1+1.05*m+.32*sin(pi*min(1,max(0,(m-.56)/.44)))**2"
            else:
                gain = "1-m*m"
            for axis in range(3):
                _merge_drive(carrier,"scale",field,gain,axis)
    return prog.result()


def _merge_drive(obj,prop,field,expr,axis):
    curve = obj.driver_add(prop,axis)
    var = curve.driver.variables.new()
    var.name = "m"
    var.targets[0].id = field
    var.targets[0].data_path = '["merge"]'
    curve.driver.expression = expr
