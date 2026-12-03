"""Bake a buoyant sphere through the waterline with drag, displaced water and spray."""
import math
from random import Random

from ..core import Progress, action_curves, drive, material, mesh, object_in, stagger


def _sphere(scene,name,parent,materials,panels=False):
    n,m = (48,24) if panels else (12,8)
    verts = [(0,0,1)]
    for j in range(1,m):
        a = math.pi*j/m
        for i in range(n):
            b = math.tau*i/n
            verts.append((math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)))
    verts.append((0,0,-1))
    bottom = len(verts)-1
    faces, colors = [],[]
    for j in range(m):
        for i in range(n):
            a,b = 1+n*max(0,j-1)+i,1+n*max(0,j-1)+(i+1)%n
            if j==0:
                face = (0,a,b)
            elif j==m-1:
                face = (a,bottom,b)
            else:
                face = (a,a+n,b+n,b)
            faces.append(face)
            colors.append((i//(n//8))%len(materials) if panels and 1<j<m-2 else 0)
    obj = mesh(scene,name,verts,faces,materials[0],parent)
    for mat in materials[1:]:
        obj.data.materials.append(mat)
    for face,idx in zip(obj.data.polygons,colors):
        face.material_index, face.use_smooth = idx,True
    return obj


def _heights(radius,depth):
    # Fraction of a sphere beneath a plane = spherical cap volume / sphere volume.
    # Integrate in units of radii, then scale to the requested staging size.
    z,v = -depth/radius,0.
    heights = [z*radius]
    dt = .001
    while v>=0 and len(heights)<20000:
        h = max(0,min(1,(1-z)/2))
        sub = h*h*(3-2*h)
        # Effective displaced mass includes entrained water, which falls to zero in air.
        a = (9.81/radius)*(sub-.09)/(.09+.38*sub)-.61*sub*v*abs(v)
        v += a*dt
        z += v*dt
        heights.append(z*radius)
    if heights[-1] <= radius or v>=0:
        raise ValueError("Release needs enough submerged travel to clear the surface")
    return heights


def _water_motion(scene,target,prog,radius,first,wet):
    rng = Random(24)
    verts,faces = [],[]
    n = 64
    for row in range(3):
        for i in range(n):
            a = math.tau*i/n
            r = (.73,.92,1.0)[row]
            tip = (.65+.22*math.cos(7*a)+.13*math.cos(11*a+.8)) if row==2 else row*.13
            verts.append((r*math.cos(a),r*math.sin(a),tip))
    faces = [(row*n+i,row*n+(i+1)%n,(row+1)*n+(i+1)%n,(row+1)*n+i)
             for row in range(2) for i in range(n)]
    crown = mesh(scene,"Breaching water crown",verts,faces,wet,target)
    wave = stagger("p",first,1-first)
    for axis in (0,1):
        drive(crown,"scale",prog.control,f"{radius}*(2.75*{wave}**.60)",axis)
    drive(crown,"scale",prog.control,f"{radius}*.90*sin(pi*{wave})**1.5",2)
    crown.location.z = -.013*radius
    crown.shape_key_add(name="Crown")
    recede = crown.shape_key_add(name="Receding lip")
    for i,point in enumerate(recede.data):
        a = math.tau*(i%n)/n
        point.co = (math.cos(a),math.sin(a),0)
    drive(recede,"value",prog.control,f"{wave}**2")
    # Two narrow waves leave the contact line in succession as the ball emerges.
    for delay in (0,.13):
        phase = stagger("p",first+delay*(1-first),(1-first)*(1-delay))
        verts = [(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z)
                 for r,z in ((.965,0),(.985,.025),(1,0)) for i in range(n)]
        ring = mesh(scene,"Radiating breach wave",verts,faces,wet,target)
        for axis in (0,1):
            drive(ring,"scale",prog.control,f"{radius}*{3.6-delay*5}*{phase}**.68",axis)
        drive(ring,"scale",prog.control,f"{radius}*sin(pi*{phase})",2)
        ring.location.z = .001
    template = _sphere(None,"Spray bead",None,[wet])
    drops = []
    for i in range(22):
        a = i*math.tau/22+rng.uniform(-.08,.08)
        begin = first+rng.uniform(.04,.18)*(1-first)
        life = rng.uniform(.45,.77)*(1-first)
        age = stagger("p",begin,life)
        drop = object_in(scene,"Breach droplet",template.data,target)
        for axis,coord in enumerate((math.cos(a),math.sin(a))):
            drive(drop,"location",prog.control,f"{radius*coord}*(.72+1.72*{age})",axis)
        drive(drop,"location",prog.control,f"{rng.uniform(1.1,2.3)*radius}*4*{age}*(1-{age})",2)
        for axis in range(3):
            drive(drop,"scale",prog.control,f"{radius*rng.uniform(.023,.051)}*sin(pi*{age})",axis)
        drops.append(drop)
    import bpy
    bpy.data.objects.remove(template)
    return drops


def build(scene,target,frame_start,frame_end,**params):
    """Target is a stationary waterline datum. depth measures to ball centre."""
    radius,depth = params.get("radius",.32),params.get("depth",.94)
    if radius<=0 or depth<=radius:
        raise ValueError("The ball must start completely submerged")
    heights = _heights(radius,depth)
    prog = Progress(scene,"rigid/buoyancy_pop",frame_start,frame_end,
                    params.get("registry"),params.get("region"))
    ball = params.get("ball")
    if ball is None:
        vinyl = [material("Vinyl "+name,rgb,.26) for name,rgb in (
            ("cream",(.93,.84,.60)),("orange",(.91,.115,.027)),
            ("gold",(.96,.63,.025)),("blue",(.035,.33,.55)))]
        ball = _sphere(scene,"Striped beach ball",target,vinyl,True)
        ball.scale = (radius,)*3
    else:
        ball.parent = target
    release = .11
    hand = params.get("hand")
    if hand:
        # Caller positions the fingers at the wet top. Retract laterally before lift.
        x = hand.location.x
        drive(hand,"location",prog.control,f"{x}-{radius*2.9}*{stagger('p',0,.36)}",0)
    crossing = next(i for i,z in enumerate(heights) if z>=-radius)
    first = release+(1-release)*crossing/(len(heights)-1)
    for frame in range(frame_start,frame_end+1):
        p = prog.fcurve.evaluate(frame)
        k = max(0,min(len(heights)-1,(len(heights)-1)*(p-release)/(1-release)))
        i = int(k)
        z = heights[i]+(k-i)*(heights[min(i+1,len(heights)-1)]-heights[i])
        # Slight downward preload as the hand leaves, returning to the release depth.
        if p<release:
            z -= .034*radius*math.sin(math.pi*p/release)**2
        ball.location.z = z
        ball.keyframe_insert(data_path="location",index=2,frame=frame)
    for curve in action_curves(ball):
        if curve.data_path == "location" and curve.array_index==2:
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"
    drive(ball,"rotation_euler",prog.control,".17+1.6*p",1)
    drive(ball,"rotation_euler",prog.control,".35+.72*p",2)
    wet = params.get("splash_material") or material("Aerated water",(.23,.70,.77),.16)
    drops = _water_motion(scene,target,prog,radius,first,wet)
    for i in range(7):
        bubble = _sphere(scene,"Trailing bubble",target,[wet])
        a = i*2.4
        start = .012+i*.047
        age = stagger("p",start,.49)
        bubble.location = (radius*.84*math.cos(a),radius*.84*math.sin(a),0)
        drive(bubble,"location",prog.control,f"{-depth+radius*.41}*(1-{age})",2)
        for axis in range(3):
            drive(bubble,"scale",prog.control,f"{radius*(.038+.009*(i%3))}*sin(pi*{age})",axis)
    return prog.result(drops)
