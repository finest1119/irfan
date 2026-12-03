"""A closed rectangular water volume in the local frame of a vessel datum."""
import math

from ..core import Progress, drive, material, mesh, object_in


def build(scene, target, frame_start, frame_end, **params):
    width, length = params.get("size", (2.7, 1.5))
    bottom = params.get("bottom", 0.0)
    low, high = params.get("levels", (.13, 1.30))  # Ordered start, end; may drain.
    wobble = params.get("wobble", .025)
    if min(width, length) <= 0 or min(low, high) <= bottom or low == high:
        raise ValueError("Use positive footprint and two distinct levels above the bed")
    prog = Progress(scene, "flow/liquid_level", frame_start, frame_end,
                    params.get("registry"), params.get("region"))
    mat = params.get("material") or material("Pool water", (.035,.46,.52), .22)
    n, m = 30, 18
    verts, faces = [], []
    for j in range(m+1):
        for i in range(n+1):
            x, y = (i/n-.5)*width, (j/m-.5)*length
            edge = min(i/n,1-i/n,j/m,1-j/m)
            verts.append((x,y,low + wobble*.65*math.exp(-edge*42)))
            k = j*(n+1)+i
            if i and j:
                faces.append((k-n-2,k-n-1,k,k-1))
    ring = (list(range(n+1)) + [j*(n+1)+n for j in range(1,m+1)]
            + [m*(n+1)+i for i in reversed(range(n))]
            + [j*(n+1) for j in reversed(range(1,m))])
    top_count = len(verts)
    for k in ring:
        x,y,_ = verts[k]
        verts.append((x,y,bottom))
    for j,k in enumerate(ring):
        nxt = (j+1)%len(ring)
        faces.append((k,top_count+j,top_count+nxt,ring[nxt]))
    faces.append(tuple(reversed(range(top_count,len(verts)))))
    water = mesh(scene, "Water with wetting edge", verts, faces, mat, target)
    for poly in list(water.data.polygons)[:n*m]:
        poly.use_smooth = True
    water.shape_key_add(name="Basis")
    level = water.shape_key_add(name="Waterline", from_mix=False)
    for k in range(top_count):
        level.data[k].co.z += high-low
    drive(level, "value", prog.control, "p")
    for name, trig, expr in [("Crest", math.sin, "sin(4*pi*p)"),
                             ("Trough", math.cos, "cos(4*pi*p)")]:
        key = water.shape_key_add(name=name, from_mix=False)
        key.slider_min = -1
        for k,(x,y,_) in enumerate(verts[:top_count]):
            key.data[k].co.z += wobble*trig(4*x/width+7*y/length)
        drive(key, "value", prog.control, expr)
    if params.get("inflow") is not None:
        x,y,z = params["inflow"]
        if abs(x) >= width/2 or abs(y) >= length/2 or z <= max(low,high)+abs(wobble)*2:
            raise ValueError("Inlet must sit inside the footprint above both waterlines")
        # Anchor at nozzle; bottom tracks the surface and penetrates its waves.
        nozzle = object_in(scene, "Inlet datum", parent=target)
        nozzle.location = (x,y,z)
        radius = min(width,length)*.033
        if params.get("inflow_splash",False):
            radius=min(radius,(width/2-abs(x))/2.12,(length/2-abs(y))/2.12)
        verts = [(radius*math.cos(i*math.tau/16),radius*math.sin(i*math.tau/16),h)
                 for h in (-1,0) for i in range(16)]
        faces = [(i,(i+1)%16,16+(i+1)%16,16+i) for i in range(16)]
        jet = mesh(scene,"Inflow jet",verts,faces,mat,nozzle)
        drive(jet, "scale", prog.control, f"{z-low+2*abs(wobble)}-({high-low})*p", 2)
        if params.get("inflow_splash", False):
            # Two quadrature keys form a travelling capillary wave. Deforming
            # the surface itself keeps rings clipped to the actual vessel.
            reach = min(width,length)*.34
            for label, wave, expr in (("Impact crest",math.cos,"cos(10*pi*p)"),
                                      ("Impact trough",math.sin,"sin(10*pi*p)")):
                key = water.shape_key_add(name=label, from_mix=False)
                key.slider_min = -1
                for k,(vx,vy,_) in enumerate(verts[:top_count]):
                    r = math.hypot(vx-x,vy-y)
                    key.data[k].co.z += radius*.66*math.exp(-2*r/reach)*wave(11*r/reach)
                drive(key, "value", prog.control, expr)
            # Scalloped continuous splash collar sits on the local moving wave.
            verts = []
            for band in range(3):
                for i in range(36):
                    a = math.tau*i/36
                    h = (0,.8+ .34*math.cos(6*a),-.55)[band]
                    r = radius*(.55,1.65,2.1)[band]
                    verts.append((r*math.cos(a),r*math.sin(a),radius*h))
            collar = mesh(scene,"Inlet splash crown",verts,
                          [(b+i,b+(i+1)%36,b+36+(i+1)%36,b+36+i)
                           for b in (0,36) for i in range(36)],mat,target)
            collar.location.x,collar.location.y = x,y
            phase = 4*x/width+7*y/length
            drive(collar,"location",prog.control,
                  f"{low}+({high-low})*p+({wobble})*cos(4*pi*p-({phase}))+{radius*.66}*cos(10*pi*p)",2)
            drive(collar,"scale",prog.control,"1+.23*sin(10*pi*p)",2)
    return prog.result()
