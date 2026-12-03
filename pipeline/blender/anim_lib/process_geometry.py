"""Target-local geometry shared by the Pool Pop process builders."""
import math

from mathutils import Vector

from .core import Progress, drive, mesh, object_in


def start(scene, target, name, first, last, params):
    progress = Progress(scene, name, first, last, params.get("registry"), params.get("region"))
    datum = object_in(scene, name + " datum", parent=target)
    datum.location = params.get("origin", (0, 0, 0))
    return progress, datum


def tube(scene, name, points, radius, mat, parent, sides=12):
    """Closed round section along a local polyline, with parallel transported rims."""
    pts = [Vector(p) for p in points]
    verts, faces = [], []
    ref = None
    for i, centre in enumerate(pts):
        tangent = (pts[min(len(pts)-1,i+1)] - pts[max(0,i-1)]).normalized()
        if ref is None:
            ref = Vector((0,1,0)) if abs(tangent.y)<.9 else Vector((1,0,0))
        ref = (ref-tangent*ref.dot(tangent)).normalized()
        other = tangent.cross(ref)
        for j in range(sides):
            a = math.tau*j/sides
            verts.append(centre+radius*(ref*math.cos(a)+other*math.sin(a)))
            if i:
                k, n = i*sides+j, i*sides+(j+1)%sides
                faces.append((k-sides,n-sides,n,k))
    faces += [tuple(reversed(range(sides))),tuple(range(len(verts)-sides,len(verts)))]
    obj = mesh(scene,name,verts,faces,mat,parent)
    for face in list(obj.data.polygons)[:-2]:
        face.use_smooth = True
    return obj


def disk(scene, name, radius, bottom, top, mat, parent, inner=0, sides=48):
    """Cylinder or open annular sleeve with real top, underside and bore."""
    rings = [(radius,bottom),(radius,top)]
    if inner:
        rings.extend([(inner,top),(inner,bottom)])
    verts = [(r*math.cos(math.tau*j/sides),r*math.sin(math.tau*j/sides),z)
             for r,z in rings for j in range(sides)]
    faces = []
    for i in range(len(rings) if inner else 1):
        k, n = i*sides, ((i+1)%len(rings))*sides
        faces.extend((k+j,k+(j+1)%sides,n+(j+1)%sides,n+j) for j in range(sides))
    if not inner:
        faces += [tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
    obj = mesh(scene,name,verts,faces,mat,parent)
    bevel = obj.modifiers.new("Machined arris","BEVEL")
    bevel.width = min(radius*.025,(top-bottom)*.12)
    bevel.segments = 2
    return obj


def blob(scene,name,mat,parent,location,scale,seed=0):
    sides, bands = 16, 8
    verts = [(0,0,-1)]
    for i in range(1,bands):
        lat = math.pi*(i/bands-.5)
        for j in range(sides):
            a = math.tau*j/sides
            r = math.cos(lat)*(1+.045*math.sin(3*a+seed)*math.cos(lat))
            verts.append((r*math.cos(a),r*math.sin(a),math.sin(lat)))
    verts.append((0,0,1))
    faces = []
    for j in range(sides):
        nxt = (j+1)%sides
        faces.extend([(0,1+nxt,1+j),(len(verts)-1,1+(bands-2)*sides+j,1+(bands-2)*sides+nxt)])
        for i in range(bands-2):
            k = 1+i*sides
            faces.append((k+j,k+nxt,k+nxt+sides,k+j+sides))
    obj = mesh(scene,name,verts,faces,mat,parent)
    obj.location,obj.scale = location,scale
    for f in obj.data.polygons:
        f.use_smooth=True
    return obj


def morph(obj,name,coords,control,expression):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    key = obj.shape_key_add(name=name,from_mix=False)
    for pt,co in zip(key.data,coords,strict=True):
        pt.co = co
    drive(key,"value",control,expression)
    return key
