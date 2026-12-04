"""Run from the repo root with .venv/bin/python -B path/to/test_module.py [module ...]."""
import argparse
import importlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
# Number of frame intervals from first keyed sample to last, as in SHOTLIST §C.
CASES = {"dig": ("remove.dig", 75), "liquid_level": ("flow.liquid_level", 62),
         "uplift": ("rigid.uplift", 86), "crack": ("break.crack", 66)}


# Keep additional proof fixtures in job-local files so parallel builders can register cases.
sys.path.insert(0, str(HERE))
import jb_proofs
import ja_specimens
import wjh_ventura_proofs
CASES.update(jb_proofs.CASES)
CASES.update(ja_specimens.CASES)
CASES.update(wjh_ventura_proofs.CASES)
# Gate 3c requires at least 2.5 seconds of visible spray on the cage.
CASES["shotcrete_coat"] = ("build.shotcrete_coat", 126)


def soil_block(scene, c):
    n, m = 100, 74
    verts, faces = [], []
    soil = c.material("Garden topsoil", (.40,.265,.115))
    for j in range(m+1):
        for i in range(n+1):
            x,y = (i/n-.5)*12.7-1.65,(j/m-.5)*10.7-1.75
            z = .018*math.sin(4*x+2*y)*math.cos(5*y)+.007*math.sin(16*x-9*y)
            verts.append((x,y,z))
            k = j*(n+1)+i
            if i and j:
                faces.append((k-n-2,k-n-1,k,k-1))
    ring = (list(range(n+1)) + [j*(n+1)+n for j in range(1,m+1)]
            + [m*(n+1)+i for i in reversed(range(n))]
            + [j*(n+1) for j in reversed(range(1,m))])
    base = len(verts)
    for k in ring:
        verts.append((*verts[k][:2],-2.24))
    for i,k in enumerate(ring):
        j = (i+1)%len(ring)
        faces.append((k,base+i,base+j,ring[j]))
    faces.append(tuple(reversed(range(base,len(verts)))))
    obj = c.mesh(scene,"Earth sample",verts,faces,soil)
    # Static flecking makes exposed and undisturbed earth readable at phone size.
    tree = soil.node_tree
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 38
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (.19,.115,.04,1)
    ramp.color_ramp.elements[1].color = (.56,.38,.19,1)
    tree.links.new(noise.outputs["Fac"],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],tree.nodes.get("Principled BSDF").inputs["Base Color"])
    return obj


def shell_fixture(scene, c):
    verts, faces = [], []
    rings = [(1.21,.75,-.86),(1.26,.80,.045),(1.12,.67,.055),(.98,.52,-.61)]
    for rx,ry,z in rings:
        for i in range(80):
            a = math.tau*i/80
            verts.append((rx*math.cos(a),ry*math.sin(a),z))
    for row in range(3):
        for i in range(80):
            a,b = row*80+i,row*80+(i+1)%80
            faces.append((a,b,b+80,a+80))
    faces.extend([tuple(reversed(range(80))),tuple(range(240,320))])
    shell = c.mesh(scene,"Cast pool shell",verts,faces,c.material("Porcelain",(.67,.80,.77)))
    shell.data.materials.append(c.material("Pool enamel",(.085,.43,.51)))
    for poly in shell.data.polygons:
        if 160 <= poly.index <= 239 or poly.index == 241:
            poly.material_index = 1
        poly.use_smooth = poly.index < 80 or 160 <= poly.index <= 239
    return shell


def paver_load(scene, c, control):
    # A travelling proof load starts directly over the crack origin. The
    # fracture outruns the wheel, leaving a view of both banks behind it.
    import bpy
    rig = c.object_in(scene,"Rolling load carriage")
    rig.location = (-1.32,0,.275)
    c.drive(rig,"location",control,"-1.32+2.66*p",0)
    tread = c.material("Pressure roller rubber",(.052,.059,.063))
    steel = c.material("Cast roller hub",(.30,.34,.35))
    paint = c.material("Testing yoke enamel",(.63,.24,.041))
    wheel = c.object_in(scene,"Roller axle",parent=rig)
    c.drive(wheel,"rotation_euler",control,"2.66*p/.275",1)
    for label,radius,length,mat,segments in [
            ("Rubber roller",.275,.20,tread,64),("Inset steel hubs",.19,.211,steel,48),
            ("Hexagonal axle nut",.059,.346,steel,6)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=segments,radius=radius,depth=length)
        obj = bpy.context.object
        obj.name, obj.parent = label,wheel
        obj.rotation_euler.x = math.pi/2
        obj.data.materials.append(mat)
        bevel = obj.modifiers.new("Machined edge","BEVEL")
        bevel.width,bevel.segments = .008,2
    for side in (-1,1):
        c.box(scene,"Fork leg",(0,side*.137,.185),(.12,.041,.43),paint,rig)
    c.box(scene,"Yoke bridge",(0,0,.404),(.14,.314,.074),paint,rig)
    c.box(scene,"Load ram",(0,0,.556),(.091,.095,.24),steel,rig)


def specimen(scene, name, c):
    if name in ja_specimens.CASES:
        return ja_specimens.specimen(scene,name,c)
    if name in jb_proofs.CASES:
        return jb_proofs.specimen(scene, name, c)
    if name in wjh_ventura_proofs.CASES:
        return wjh_ventura_proofs.specimen(scene, name, c)
    chalk = c.material("Glazed ivory", (.69,.66,.53))
    dark = c.material("Measuring ink", (.063,.14,.15))
    if name == "dig":
        return soil_block(scene,c), {}, (5.3,13.2,13.6),(-1.25,-.75,.50),22.8
    if name == "liquid_level":
        t = c.object_in(scene,"Tank datum")
        c.box(scene,"Cutaway tank base",(0,0,-.07),(2.85,1.69,.14),chalk,t)
        c.box(scene,"Rear wall",(0,.80,.77),(2.85,.10,1.54),chalk,t)
        for side in (-1,1):
            c.box(scene,"Tank end wall",(side*1.39,0,.76),(.08,1.65,1.52),chalk,t)
        for i in range(1,15):
            c.box(scene,"Depth graduation",(-1.13,.736,i*.1),(.18 if i%5==0 else .10,.02,.012),dark,t)
        c.box(scene,"Supply outlet",(.85,.20,1.75),(.19,.19,.20),dark,t)
        return t,dict(inflow=(.85,.20,1.65),inflow_splash=True),(3.0,-6,3.6),(0,0,.78),6.65
    if name == "uplift":
        t = shell_fixture(scene,c)
        # An actual opening lets the shell emerge, exposing a contrasting wall.
        n = 96
        verts = []
        for outer,z in [(False,-.93),(False,-.015),(True,-.015),(True,-.93)]:
            for i in range(n):
                a = math.tau*i/n
                x,y = math.cos(a),math.sin(a)
                if outer:
                    scale = max(abs(x),abs(y))
                    x,y = 1.93*x/scale,1.28*y/scale
                else:
                    x,y = 1.30*x,.84*y
                verts.append((x,y,z))
        faces = [(r*n+i,r*n+(i+1)%n,((r+1)%4)*n+(i+1)%n,((r+1)%4)*n+i)
                 for r in range(4) for i in range(n)]
        c.mesh(scene,"Cut soil bed",verts,faces,c.material("Undisturbed sand",(.40,.25,.12)))
        return t,dict(height=.91,ground_z=-.015), (2.5,-5.8,2.9),(0,0,.10),7.05
    t = c.box(scene,"Concrete paver",(0,0,-.32),(3.20,1.78,.64),chalk)
    # Mineral flecks and a small arris catch the light on the physical paver.
    stone = c.material("Precast concrete", (.52,.49,.44))
    t.data.materials[0] = stone
    tree = stone.node_tree
    noise = tree.nodes.new("ShaderNodeTexNoise")
    coords = tree.nodes.new("ShaderNodeTexCoord")
    tree.links.new(coords.outputs["Object"],noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 88
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (.22,.21,.19,1)
    ramp.color_ramp.elements[1].color = (.72,.70,.65,1)
    tree.links.new(noise.outputs["Fac"],ramp.inputs[0])
    shader = tree.nodes.get("Principled BSDF")
    tree.links.new(ramp.outputs[0],shader.inputs["Base Color"])
    bevel = t.modifiers.new("Rounded precast arris","BEVEL")
    bevel.width,bevel.segments = .026,3
    # Coordinates are local to the slab centre.
    return t, dict(contact=(-1.32,0,.32)),(-3.9,-1.25,5.9),(0,0,.015),4.32


def blender_run(name, folder):
    sys.dont_write_bytecode = True
    import bpy
    from mathutils import Vector
    sys.path.insert(0,str(HERE.parent))
    from anim_lib import core as c
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 2
    scene.render.resolution_x,scene.render.resolution_y = 270,480
    scene.render.resolution_percentage = 100
    if name in ("gravel_pour","dig"):
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = .65
    scene.render.fps = 30
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Neutral studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.32,.39,.42,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .65
    light = bpy.data.lights.new("Key sun",'SUN')
    light.energy,light.angle = 2.8,.04
    if name=="dig":
        # Broad fill keeps the freshly exposed pool floor readable below the lip.
        light.angle=.24
        scene.world.node_tree.nodes["Background"].inputs[1].default_value=.92
    sun = c.object_in(scene,"Key sun",light)
    sun.rotation_euler = Vector((.6,.65,-1.2)).to_track_quat('-Z','Y').to_euler()
    t,kwargs,eye,aim,scale = specimen(scene,name,c)
    cam = c.object_in(scene,"Locked proof camera",bpy.data.cameras.new("Proof camera"))
    if name == "pump":
        kwargs["mode"] = "wellpoint"
    if name == "shotcrete_coat":
        # Look across the muzzle-to-wall gap to see the fan in profile.
        eye, aim, scale = (5.1,-3.1,3.0), (0,-.66,.56), 7.05
    if name == "sand_clog":
        eye, aim, scale = (.40, -4.5, .38), (0, 0, -.47), 2.68
        # Cut pool floor on the same section plane as the valve sleeve.
        concrete = c.material("Pool slab section", (.46, .53, .53))
        for side in (-1, 1):
            c.box(scene, "Slab at drain", (side*.86, .32, -.035),
                  (.60, .90, .17), concrete, t)
        kwargs["section"] = True
        bed = scene.objects["Supply sand"]
        sand = c.material("Wet sand in section",(.31,.19,.095),.32)
        bed.data.materials[0] = sand
        tree = sand.node_tree
        grit = tree.nodes.new("ShaderNodeTexNoise")
        grit.inputs["Scale"].default_value = 91
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (.14,.078,.034,1)
        ramp.color_ramp.elements[1].color = (.55,.37,.16,1)
        tree.links.new(grit.outputs["Fac"],ramp.inputs[0])
        tree.links.new(ramp.outputs[0],tree.nodes.get("Principled BSDF").inputs["Base Color"])
    cam.location = eye
    cam.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = scale
    if name=="storm_sky":
        # Perspective rays sample different parts of the procedural cloud bank.
        cam.data.type = "PERSP"
        cam.data.lens = 36*(Vector(aim)-Vector(eye)).length/scale
    scene.camera = cam
    module, duration = CASES[name]
    scene.frame_start,scene.frame_end = 1,duration+1
    bpy.context.view_layer.update()
    builder = importlib.import_module("anim_lib."+module)
    # Project the fixed working-material bounds; omit studio backdrop and tools.
    from bpy_extras.object_utils import world_to_camera_view
    bounds = {**ja_specimens.BOUNDS, **jb_proofs.BOUNDS, **wjh_ventura_proofs.BOUNDS, "dig": ((-3.6,3.65),(-1.85,1.83),(-1.90,0)),
              "liquid_level": ((-1.35,1.35),(-.75,.75),(.13,1.34)),
              "uplift": ((-1.48,1.48),(-.98,.98),(-.12,1.1)),
              "crack": ((-1.34,1.42),(-.72,.65),(-.06,.06))}[name]
    pts = [world_to_camera_view(scene,cam,Vector((x,y,z))) for x in bounds[0]
           for y in bounds[1] for z in bounds[2]]
    region = [max(0,min(v.x for v in pts)),max(0,1-max(v.y for v in pts)),
              min(1,max(v.x for v in pts)),min(1,1-min(v.y for v in pts))]
    first_end = 1 + jb_proofs.FIRST_INTERVAL.get(name, duration)
    result = builder.build(scene, t, 1, first_end, region=region, **kwargs)
    if name in jb_proofs.CASES:
        jb_proofs.finish_fixture(scene, name, t, result, region)
    if name == "crack":
        paver_load(scene,c,result.progress)
    result.cuts.write(folder/"plan.json")
    # Verify monotonic progress and valid driver expressions after evaluation.
    prev = -1
    for frame in range(1,first_end+1):
        scene.frame_set(frame)
        p = result.progress["progress"]
        if not prev < p <= 1:
            raise ValueError(f"Non-increasing progress at {frame}: {p}")
        prev = p
    for owner in [*bpy.data.objects,*bpy.data.shape_keys]:
        if owner.animation_data:
            for curve in owner.animation_data.drivers:
                if not curve.is_valid or not curve.driver.is_valid:
                    raise ValueError(f"Invalid driver: {owner.name} {curve.data_path}")
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"scene.blend"))


def verify_dig_contact(scene,dg):
    from mathutils.bvhtree import BVHTree
    earth = scene.objects["Earth sample"]
    rest = BVHTree.FromPolygons([v.co for v in earth.data.vertices],
                                [p.vertices[:] for p in earth.data.polygons])
    lip = scene.objects["Cutting lip"]
    pile = scene.objects["Deposited spoil pile"]
    previous_z = 1.
    contacts = []
    pile_heights = []
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame)
        x,y,z = lip.evaluated_get(dg).matrix_world.translation
        start = (x,y,1)
        down = (0,0,-1)
        rest_z = rest.ray_cast(start,down)[0].z
        if previous_z>=0 and z<rest_z:
            hit,co,_,_ = earth.evaluated_get(dg).ray_cast(start,down)
            if not hit or rest_z-co.z<.001 or abs(z-co.z)>.05:
                raise ValueError(f"Bucket and soil did not meet on frame {frame}")
            contacts.append(dict(frame=frame,lip_z=round(z,4),soil_z=round(co.z,4),
                                 rest_z=round(rest_z,4)))
        previous_z = z-rest_z
        if frame in (1,56,76):
            pile_heights.append(round(max(v.co.z for v in pile.evaluated_get(dg).data.vertices),4))
        if frame in (39,scene.frame_end):
            surface = earth.evaluated_get(dg).data.vertices
            dug = [v.co for v in earth.data.vertices if v.co.z-surface[v.index].co.z>.28]
            if not dug:
                raise ValueError("Empty excavation footprint")
            dims=[round(max(v[k] for v in dug)-min(v[k] for v in dug),2) for k in (0,1)]
            if frame==39:
                first_size=dims
                if max(v.y for v in dug)>.51:
                    raise ValueError("Unworked lane disturbed before second pass")
            else:
                final_size=dims
                depth=max(v.co.z-surface[v.index].co.z for v in earth.data.vertices)
                if dims[0]<4.9 or dims[1]<2.6 or dims[1]<first_size[1]+.9 or depth<1.65:
                    raise ValueError(f"Pit failed pool footprint test: {first_size}, {dims}, {depth}")
    if len(contacts)!=2 or not pile_heights[0]<pile_heights[1]<pile_heights[2]:
        raise ValueError(f"Expected two contacts and two deposits: {contacts}, {pile_heights}")
    return dict(contacts=contacts,spoil_peak_z_f1_f56_f76=pile_heights,
                first_lane_m=first_size,finished_footprint_m=final_size,depth_m=round(depth,2))


def proof_render(name, folder):
    """Measure the working material after reopening the exact render scene."""
    import bpy
    scene = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    material_samples = []
    for fraction in (0, .25, .5, .75, 1):
        frame = scene.frame_start + round(fraction*(scene.frame_end-scene.frame_start))
        scene.frame_set(frame)
        if name in ja_specimens.CASES:
            value = ja_specimens.measure(scene,dg,name)
        elif name in jb_proofs.CASES:
            value = jb_proofs.sample(scene,name)
        elif name in wjh_ventura_proofs.CASES:
            value = wjh_ventura_proofs.sample(scene,dg,name)
        elif name == "crack":
            slab = scene.objects["Concrete paver"].evaluated_get(dg)
            # Sample the physical cavity itself independently of the flying chips.
            depth = 0.0
            for i in range(65):
                for j in range(31):
                    x, y = -1.43 + 2.92*i/64, -.85 + 1.7*j/30
                    hit, pos, _, _ = slab.ray_cast((x,y,.5), (0,0,-1))
                    if not hit:
                        raise ValueError("Crack unexpectedly pierced the slab")
                    depth += max(0, .32-pos.z)
            value = depth
        elif name == "dig":
            soil = scene.objects["Earth sample"]
            deformed = soil.evaluated_get(dg).data
            value = sum(v.co.z-d.co.z for v,d in zip(soil.data.vertices,deformed.vertices))
        elif name == "liquid_level":
            water = scene.objects["Water with wetting edge"].evaluated_get(dg)
            surface = [v.co.z for v in water.data.vertices if v.co.z > .01]
            value = sum(surface)/len(surface)
        else:
            shell = scene.objects["Cast pool shell"].evaluated_get(dg)
            value = shell.matrix_world.translation.z
        material_samples.append((frame, round(value,5)))
    values = [value for _,value in material_samples]
    if name in jb_proofs.CASES:
        jb_proofs.verify(name,values)
    elif name in wjh_ventura_proofs.CASES:
        wjh_ventura_proofs.verify(name,values)
    elif not values[0] < values[2] < values[-1]:
        raise ValueError(f"{name} failed start/middle/end material test: {values}")
    if name not in jb_proofs.CASES and name not in wjh_ventura_proofs.CASES and name not in ("uplift", "sand_clog") and any(b <= a for a,b in zip(values,values[1:])):
        raise ValueError(f"{name} reversed at a sampled material stage: {values}")
    if name == "sand_clog":
        grains = [o for o in scene.objects if o.name.startswith("Lodged filter grain")]
        hinge = scene.objects["Flap hinge"]
        previous = None
        max_lift = 0
        for frame in range(scene.frame_start, scene.frame_end+1):
            scene.frame_set(frame)
            heights = [g.location.z for g in grains]
            if previous and any(z < old-.00001 for z,old in zip(heights,previous)):
                raise ValueError("A sand grain moved down")
            if frame == scene.frame_start and max(heights) > -.78:
                raise ValueError("A sand grain started above the supply bed")
            lift = abs(hinge.rotation_euler.x)
            if lift > .001 and min(heights) < -.19:
                raise ValueError("Flap moved before the grate was packed")
            max_lift = max(max_lift, lift)
            previous = heights
        if max_lift < .07 or lift > .001 or min(heights) < -.19:
            raise ValueError("Missing packed, resisted, or seated valve stage")
    (folder/"measurements.json").write_text(json.dumps(material_samples))
    if name=="dig":
        (folder/"contact.json").write_text(json.dumps(verify_dig_contact(scene,dg)))
    scene.render.filepath = str(folder/"frames"/"f####")
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(animation=True)


def run_case(name, python, blender):
    from PIL import Image, ImageDraw
    module, duration = CASES[name]
    out = HERE/"_tests"/name
    out.mkdir(parents=True,exist_ok=True)
    tools = ROOT/"pipeline"/"quality"
    env = {**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
    with tempfile.TemporaryDirectory(dir=out,prefix="proof-") as temp:
        scratch = Path(temp)
        env.update(TMPDIR=temp,BLENDER_USER_CONFIG=temp)
        log = scratch/"blender.log"
        def blender_cmd(args):
            with log.open("w") as stream:
                ret = subprocess.run([blender,"-b","-noaudio",*args],stdout=stream,
                                     stderr=subprocess.STDOUT,env=env)
            if ret.returncode:
                raise RuntimeError(log.read_text()[-5000:])
        blender_cmd(["--factory-startup","--python-exit-code","2","--python",str(__file__),
                     "--","--prepare",name,temp])
        plan = scratch/"plan.json"
        def gate(script, args, output):
            return subprocess.run([python,str(tools/script),*map(str,args),"--report",str(output)],
                                  env=env).returncode
        lint_report = scratch/"lint.json"
        lint = gate("anim_lint.py",[HERE/(module.replace(".","/")+".py"),"--cuts",plan],lint_report)
        if lint:
            raise RuntimeError(lint_report.read_text())
        core_report = scratch/"core.json"
        core_lint = gate("anim_lint.py",[HERE/"core.py","--cuts",plan],core_report)
        if core_lint:
            raise RuntimeError(core_report.read_text())
        frames = scratch/"frames"
        frames.mkdir()
        before = time.monotonic()
        blender_cmd([str(scratch/"scene.blend"), "-t", "6", "--python-exit-code", "2",
                     "--python", str(__file__), "--", "--proof", name, temp])
        render_seconds = time.monotonic()-before
        smooth_report = scratch/"smooth.json"
        smooth = gate("smoothness_qc.py",[frames,"--fps","30","--shots",plan,"--strip",scratch/"gate-strip.png"],smooth_report)
        if smooth not in (0,1):
            raise RuntimeError("Smoothness gate could not analyze frames")
        images = sorted(frames.glob("*.png"))
        if len(images) != duration+1:
            raise ValueError(f"Expected {duration+1} frames, found {len(images)}")
        samples = sorted({0,*[round(i*30/4) for i in range(1,1+duration*4//30)],duration})
        if name=="dig":
            # The laden bucket and the clods in flight fall between 4 Hz samples.
            samples = sorted(set(samples) | {24,35,62,70})
        tile_w,tile_h = 135,240
        sheet = Image.new("RGB",(tile_w*len(samples),tile_h+22),"#182128")
        draw = ImageDraw.Draw(sheet)
        for col,k in enumerate(samples):
            with Image.open(images[k]) as frame:
                if frame.size != (270,480):
                    raise ValueError(f"Unexpected frame dimensions {frame.size}")
                sheet.paste(frame.convert("RGB").resize((tile_w,tile_h),Image.Resampling.LANCZOS),(col*tile_w,0))
            draw.text((col*tile_w+5,tile_h+4),f"f{k+1:03}   {k/30:.2f}s",fill="white")
        sheet.save(scratch/"strip.png")
        subprocess.run(["ffmpeg","-v","error","-y","-framerate","30","-start_number","1",
                        "-i",str(frames/"f%04d.png"),"-c:v","libx264","-crf","16",
                        "-pix_fmt","yuv420p","-movflags","+faststart",str(scratch/"clip.mp4")],check=True)
        report = dict(module=module,frames=len(images),fps=30,resolution=[270,480],
                      engine="Cycles CPU",samples=12,render_seconds=round(render_seconds,2),
                      material_samples=json.loads((scratch/"measurements.json").read_text()),
                      plan=json.loads(plan.read_text()),strip_frames=[k+1 for k in samples],
                      gate_exit={"3a":lint,"3a_core":core_lint,"3b":smooth},
                      lint=json.loads(lint_report.read_text()),core_lint=json.loads(core_report.read_text()),
                      smoothness=json.loads(smooth_report.read_text()))
        if (scratch/"contact.json").exists():
            report["dig_proof"] = json.loads((scratch/"contact.json").read_text())
        (scratch/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        for f in ("strip.png","clip.mp4","report.json"):
            (scratch/f).replace(out/f)
        print(f"{name}: exit {lint}/{smooth}, {render_seconds:.1f}s",flush=True)
        return smooth


if __name__ == "__main__":
    if "--prepare" in sys.argv:
        name,temp = sys.argv[-2:]
        blender_run(name,Path(temp))
    elif "--proof" in sys.argv:
        name, temp = sys.argv[-2:]
        proof_render(name, Path(temp))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("names",nargs="*",metavar="module")
        parser.add_argument("--blender",default="/opt/homebrew/bin/blender")
        args = parser.parse_args()
        names = args.names or list(CASES)
        if set(names)-set(CASES):
            parser.error("Choose from "+", ".join(CASES))
        sys.exit(max(run_case(name,sys.executable,args.blender) for name in names))
