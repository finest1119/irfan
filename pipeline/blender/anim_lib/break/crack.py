"""Open a real tapered cavity across a planar mesh face with branching cutters."""
import bmesh
import math
from random import Random

from ..core import Progress, drive, emit_debris, material, mesh, stagger


def _cutter(target, points, starts, width, depth, prog, name, inside):
    # A triangular wedge rises through the surface. The local leading edge
    # crosses z=0 continuously between adjacent stations, even at subframes.
    verts, faces, offsets = [], [], []
    for i,(x,y,z) in enumerate(points):
        before = points[max(0,i-1)]
        after = points[min(len(points)-1,i+1)]
        dx,dy = after[0]-before[0], after[1]-before[1]
        norm = math.hypot(dx,dy)
        taper = .18+.82*(1-(i/(len(points)-1))**2)
        wx,wy = -dy/norm*width*taper/2, dx/norm*width*taper/2
        offsets.append((wx,wy))
        verts.extend([(x-.02*wx,y-.02*wy,z-depth*.003),
                      (x+.02*wx,y+.02*wy,z-depth*.003), (x,y,z-depth*.14)])
        if i:
            a = 3*i-3
            for side in range(3):
                nxt = (side+1)%3
                faces.append((a+side,a+nxt,a+nxt+3,a+side+3))
    faces.extend([(2,1,0),tuple(range(len(verts)-3,len(verts)))])
    # A modifier dependency can evaluate an unlinked operand. It needs no
    # visibility switch and the operand cannot appear in the beauty render.
    obj = mesh(None,name,verts,faces,inside,parent=target)
    # Normals of end caps and sides must point outwards.
    # Keep the unlinked operand across .blend save/reopen.
    obj.use_fake_user = True
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="FIXED")
    bm.to_mesh(obj.data)
    bm.free()
    obj.shape_key_add(name="Basis")
    span = .071
    for i,start in enumerate(starts):
        key = obj.shape_key_add(name=f"Fracture station {i}", from_mix=False)
        # Open the two surface lips sideways while the buried tip deepens.
        # Existing fractured material stays removed as the front advances.
        wx,wy = offsets[i]
        for side, sign in enumerate((-1,1)):
            co = key.data[3*i+side].co
            co.x += sign*.98*wx
            co.y += sign*.98*wy
            co.z += depth*.09
        key.data[3*i+2].co.z -= depth*.96
        # The tip runs ahead; the remaining lip separation continues under load.
        front = stagger("p",start,min(span,1-start))
        opening = stagger("p",start,1-start)
        drive(key,"value",prog.control,f"0.57*{front}+0.43*{opening}")
    boolean = target.modifiers.new(name,'BOOLEAN')
    boolean.operation = 'DIFFERENCE'
    boolean.solver = 'MANIFOLD'
    boolean.material_mode = 'TRANSFER'
    boolean.object = obj


def _raised_bank(target, points, times, width, depth, prog):
    """Unite a low wedge of the original face material with one bank."""
    verts, faces, offsets = [], [], []
    for i, (x,y,z) in enumerate(points):
        a, b = points[max(0,i-1)], points[min(i+1,len(points)-1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        norm = math.hypot(dx,dy)
        nx, ny = -dy/norm, dx/norm
        lift = min(.006, .06*depth)
        reach = max(width*2.1, lift*6) * (.7+.3*math.sin(i*1.1))
        # The inner lip overlaps the Boolean void. The outer shoulder blends
        # below the pale slab surface so there is no second outline.
        verts.extend([(x,y,z-.001), (x+nx*reach,y+ny*reach,z-.0006),
                      (x,y,z-lift)])
        offsets.append(lift*math.sin(math.pi*(i+.5)/len(points))**.45)
        if i:
            k = 3*i
            for j in range(3):
                h = (j+1)%3
                faces.append((k-3+j,k-3+h,k+h,k+j))
    faces.extend([(2,1,0),tuple(range(len(verts)-3,len(verts)))])
    bank = mesh(None,"Buckled paver lip",verts,faces,
                target.data.materials[0] if target.data.materials else None,target)
    bank.use_fake_user = True
    bm = bmesh.new()
    bm.from_mesh(bank.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method="FIXED")
    bm.to_mesh(bank.data)
    bm.free()
    bank.shape_key_add(name="Basis")
    for i,start in enumerate(times):
        raised = bank.shape_key_add(name=f"Lift lip {i}",from_mix=False)
        raised.data[3*i].co.z += .001+offsets[i]
        drive(raised,"value",prog.control,stagger("p",start,1-start))
    union = target.modifiers.new("One raised bank","BOOLEAN")
    union.operation, union.solver, union.object = "UNION","MANIFOLD",bank


def build(scene, target, frame_start, frame_end, **params):
    """Target is a closed single slab; contact and direction use its local XY plane."""
    x,y,z = params.get("contact",(-1.32,0,0))
    dx,dy = params.get("direction",(1,0))
    length = params.get("length",2.64)
    width = params.get("width",.032)
    depth = params.get("depth",.13)
    branches = params.get("branches",3)
    if min(length,width,depth,math.hypot(dx,dy)) <= 0 or not 0 <= branches <= 6:
        raise ValueError("Use positive dimensions, a direction and 0–6 branches")
    prog = Progress(scene,"break/crack",frame_start,frame_end,
                    params.get("registry"),params.get("region"))
    norm = math.hypot(dx,dy)
    dx,dy = dx/norm,dy/norm
    rng = Random(131)
    points, times, chips = [], [], []
    count = 35
    for i in range(count):
        u = i/(count-1)
        side = length*(.032*math.sin(8*u)+.012*math.sin(25*u)+rng.uniform(-.014,.014)) if i else 0
        points.append((x+dx*u*length-dy*side,y+dy*u*length+dx*side,z))
        # The primary tip races ahead. A tight nose continues running under
        # load as the already-fractured upstream edge opens by millimetres.
        times.append(.91*(.39*u+.61*u**4))
    inner = params.get("fracture_material") or material("Exposed cement", (.24,.215,.18))
    _raised_bank(target,points,times,width,depth,prog)
    _cutter(target,points,times,width,depth,prog,"Main fracture",inner)
    for j in range(branches):
        i = round((.13+.68*(j+.3)/max(1,branches))*count)
        bx,by,_ = points[i]
        sign = (-1)**j
        branch, starts = [], []
        extent = rng.uniform(.038,.077)*length
        for k in range(6):
            u = k/5
            lateral = sign*extent*(u+.09*math.sin(9*u))
            forward = extent*(1.6*u+.09*math.sin(14*u))
            branch.append((bx+dx*forward-dy*lateral,by+dy*forward+dx*lateral,z))
            starts.append(times[i]+.12*u)
        _cutter(target,branch,starts,width*.38,depth*.48,prog,f"Hairline fork {j+1}",inner)

    # Spalls detach just beside the opening. A short hop carries them onto
    # the low (undisplaced) bank. Fine grit lands first and stays there.
    for i in range(0,count-1,2):
        px,py,_ = points[i]
        for dust in (False,True,True):
            radius = length*rng.uniform(.0013,.0024) if dust else length*rng.uniform(.003,.007)
            lateral = rng.uniform(.15,.27)*length
            vx = (dx*.042+dy*lateral)
            vy = (dy*.042-dx*lateral)
            birth = prog.frame_at(times[i]+.018)
            chips.append((birth,(px+dy*width*.5,py-dx*width*.5,z-1.2*radius),
                          (vx,vy,rng.uniform(.34,.61)),radius,z))
    debris = emit_debris(scene,target,"Cement spall and grit",chips,
                         params.get("chip_material") or material("Broken cement",(.43,.40,.35)),
                         seed=19,loosen_frames=3,aspect=(1.3,.78,.55))
    return prog.result(debris)
