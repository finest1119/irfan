"""Seeded showers. Each streak terminates at its own expanding surface ring."""
import math
from random import Random

from ..core import Progress, drive, mesh, object_in, material, stagger


def ring_geometry(n=48):
    verts = [(radius*math.cos(i*math.tau/n),radius*math.sin(i*math.tau/n),z)
             for radius,z in ((.86,0),(.94,.033),(1,0)) for i in range(n)]
    faces = [(row*n+i,row*n+(i+1)%n,(row+1)*n+(i+1)%n,(row+1)*n+i)
             for row in range(2) for i in range(n)]
    return verts,faces


def build(scene, target, frame_start, frame_end, **params):
    """target is the local waterline (may move). onset=False starts in steady rain."""
    prog = Progress(scene,"weather/rain",frame_start,frame_end,
                    params.get("registry"),params.get("region"))
    width,length = params.get("size",(2.65,1.65))
    height = params.get("height",1.65)
    rate = params.get("rate",52)  # nominal streak budget per second over the patch
    duration = (frame_end-frame_start)*scene.render.fps_base/scene.render.fps
    if min(width,length,height,rate) <= 0:
        raise ValueError("Rain dimensions and rate must be positive")
    steady = not params.get("onset",True)
    ramp_frames = params.get("onset_frames",frame_end-frame_start)
    if not 0 < ramp_frames <= frame_end-frame_start:
        raise ValueError("onset_frames must fit the interval")
    ramp_end = prog.fcurve.evaluate(frame_start+ramp_frames)
    rng = Random(params.get("seed",29))
    wet = params["ripple_material"].copy() if params.get("ripple_material") else material("Sky on capillary ridges",(.19,.63,.69),.20)
    # Object alpha controls each ring independently on transmissive or opaque pools.
    wet.use_nodes = True
    tree = wet.node_tree
    surface = next(n for n in tree.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output).inputs["Surface"]
    coat = surface.links[0].from_socket
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(tree.nodes.new("ShaderNodeObjectInfo").outputs["Alpha"],mix.inputs[0])
    tree.links.new(tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[1])
    tree.links.new(coat,mix.inputs[2])
    tree.links.new(mix.outputs[0],surface)
    drop_mat = params.get("drop_material") or material("Backlit rain",(.72,.88,.97),.25)
    verts,faces = ring_geometry()
    ring_template = mesh(None,"Capillary wave",verts,faces,wet)
    verts = [(0,0,0),(-.09,0,.20),(0,.09,.20),(.09,0,.20),(0,-.09,.20),(0,0,1)]
    faces = [(0,1+i,1+(i+1)%4) for i in range(4)] + [(5,1+(i+1)%4,1+i) for i in range(4)]
    streak_template = mesh(None,"Windblown streak",verts,faces,drop_mat)
    drops = []
    # Sample impact times, including boundary-crossing drops. A stratified
    # schedule avoids random empty spells in a tight macro shot.
    flight = .32/duration
    life = .39/duration
    count = math.ceil(rate*duration*(1+life+flight))
    for i in range(count):
        u = (i+rng.random())/count
        if not steady:
            # Inverse integral of intensity: linear onset, then a full shower.
            # Using the master at the nominated frame puts the changeover on cue.
            if ramp_frames == frame_end-frame_start:
                u = math.sqrt(u)
            else:
                ramp = (ramp_end+life)/(1+life+flight)
                mass = u*(1-ramp/2)
                u = math.sqrt(2*ramp*mass) if mass < ramp/2 else mass+ramp/2
        hit = -life+(1+life+flight)*u
        if not steady and hit < -.035:
            continue
        x,y = rng.uniform(-width*.47,width*.47),rng.uniform(-length*.47,length*.47)
        fall = stagger("p",hit-flight,flight)
        age = stagger("p",hit,life)
        drop = object_in(scene,"Rain streak",streak_template.data,target)
        drop.location = (x,y,0)
        drive(drop,"location",prog.control,f"{x}-.24*(1-{fall})",0)
        drive(drop,"location",prog.control,f"{height}*(1-{fall}**1.38)",2)
        drop.rotation_euler.y = -.14
        envelope = f"min(1,8*({fall}),8*(1-{fall}))"
        for axis,scale in enumerate((.13,.13,.23)):
            drive(drop,"scale",prog.control,f"{scale}*{envelope}",axis)
        ring = object_in(scene,"Impact ring",ring_template.data,target)
        ring.location = (x,y,.003)
        radius = rng.uniform(.14,.25)
        # Dissipate in place while the leading edge propagates outward.
        for axis in (0,1):
            drive(ring,"scale",prog.control,f"{radius}*{age}",axis)
        drive(ring,"scale",prog.control,f".3*sin(pi*{age})",2)
        drive(ring,"color",prog.control,f"min(1,18*{age})*(1-{age}**3)",3)
        drops.append(drop)
    import bpy
    for template in (ring_template,streak_template):
        bpy.data.objects.remove(template)
    return prog.result(drops)
