"""Anak Jati Kedah EEVEE look kit. Call bar_v4 first in an empty scene."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline/cutaway"))
import cutlib as C

# sRGB swatches from a 24-colour median cut of the private fish-reel opening.
SKY, HORIZON, GRASS, HILL = "a5dffa", "bfeefd", "a0c96c", "638849"
TIMBER, CLAY, INK, CREAM = "b78452", "8d5237", "293a2d", "f2f9d4"


def toon(name, swatch):
    key = "AJK • " + name
    old = bpy.data.materials.get(key)
    if old:
        return old
    mat = bpy.data.materials.new(key)
    rgba = C.color(swatch)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    nodes.clear()
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    rgb = nodes.new("ShaderNodeShaderToRGB")
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    stops = ramp.color_ramp.elements
    stops.remove(stops[1])
    for i, (at, gain) in enumerate(((0, .48), (.22, .74), (.50, 1.0))):
        el = stops.new(at) if i else stops[0]
        el.color = tuple(v * gain for v in rgba[:3]) + (1,)
    emit = nodes.new("ShaderNodeEmission")
    out = nodes.new("ShaderNodeOutputMaterial")
    link(diffuse.outputs[0], rgb.inputs[0])
    link(rgb.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], emit.inputs[0])
    link(emit.outputs[0], out.inputs["Surface"])
    return mat


def outline(scene, width=1.4):
    scene.render.use_freestyle = True
    lines = scene.view_layers[0].freestyle_settings.linesets[0]
    lines.select_crease = False
    lines.linestyle.color = C.color(INK)[:3]
    lines.linestyle.thickness = width
    # Only outlined set pieces enter the line pass. Fine face hairs, lettering
    # and garment seams keep their own material edges at close camera distances.
    group = bpy.data.collections.get("AJK ink contours")
    if not group:
        group = bpy.data.collections.new("AJK ink contours")
        scene.collection.children.link(group)
    lines.select_by_collection = True
    lines.collection = group
    return group


def sky(scene):
    world = bpy.data.worlds.new("Laman daylight")
    scene.world = world
    world.use_nodes = True
    nodes, link = world.node_tree.nodes, world.node_tree.links.new
    tex = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = C.color(HORIZON)
    ramp.color_ramp.elements[1].position = .7
    ramp.color_ramp.elements[1].color = C.color(SKY)
    link(tex.outputs["Generated"], sep.inputs[0])
    # World rays point back at the observer in these coordinates.
    height = nodes.new("ShaderNodeMath")
    height.operation = "ABSOLUTE"
    link(sep.outputs["Z"], height.inputs[0])
    link(height.outputs[0], ramp.inputs["Fac"])
    link(ramp.outputs[0], nodes["Background"].inputs[0])
    ray = nodes.new("ShaderNodeLightPath")
    strength = nodes.new("ShaderNodeMath")
    strength.operation = "MULTIPLY_ADD"
    strength.inputs[1].default_value, strength.inputs[2].default_value = .92, .08
    link(ray.outputs["Is Camera Ray"], strength.inputs[0])
    link(strength.outputs[0], nodes["Background"].inputs[1])
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.rotation_euler = tuple(map(math.radians, (36, -28, -24)))
    sun.data.energy, sun.data.angle = 2.8, math.radians(5)
    return sun


def cloud_card(x, y, z, scale=1):
    # Scalloped flat cloud with one continuous rim.
    pts = [(-1,0),(-1.06,.12),(-1,.24),(-.86,.30),(-.70,.27),
           (-.56,.47),(-.35,.53),(-.12,.47),(.03,.36),(.20,.54),
           (.45,.59),(.66,.53),(.78,.40),(.78,.32),(.94,.31),
           (1.08,.20),(1.09,.07),(1.03,0)]
    obj = C.section("Cloud", pts, -.012, .012, toon("Cloud", "fff9e7"))
    obj.location, obj.scale = (x,y,z), (scale,scale,scale)
    return obj


def setup(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.resolution_percentage, scene.render.fps = 100, 30
    scene.eevee.taa_render_samples = 32
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    sky(scene)
    return outline(scene)


def camera(scene, location, target, width=None, lens=43):
    cam = scene.camera
    if cam is None:
        data = bpy.data.cameras.new("Laman lens")
        cam = bpy.data.objects.new("Laman camera", data)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.location = Vector(location) + ((Vector(location)-Vector(target)).normalized()*14 if width else Vector((0,0,0)))
    cam.rotation_euler = (Vector(target)-Vector(location)).to_track_quat("-Z","Y").to_euler()
    cam.data.type = "ORTHO" if width else "PERSP"
    if width:
        cam.data.ortho_scale = width
    cam.data.lens = lens
    return cam


def page_plates(scene, cam):
    """Parent screen-space type to a fixed lens. Call after setting output aspect."""
    frame = cam.data.view_frame(scene=scene)
    points = [p if cam.data.type == "ORTHO" else p / abs(p.z) for p in frame]
    w = max(p.x for p in points) - min(p.x for p in points)
    h = max(p.y for p in points) - min(p.y for p in points)
    font = bpy.data.fonts.load(str(ROOT / "assets/fonts/Montserrat-Bold.ttf"), check_existing=True)
    objects = []
    for label, line, size in (("Anak Jati Kedah", .398, .042), ("Ilustrasi 3D", .372, .028)):
        for shadow in (True, False):
            curve = bpy.data.curves.new(label, "FONT")
            curve.body, curve.font, curve.size = label, font, size*w
            obj = bpy.data.objects.new(label, curve)
            scene.collection.objects.link(obj)
            obj.parent = cam
            obj.location = (-.43*w, (line-.0015*shadow)*h, -1-.002*shadow)
            curve.offset = .0014*w if shadow else 0
            mat = bpy.data.materials.new(label + (" keyline" if shadow else " lettering"))
            mat.use_nodes = True
            emit = mat.node_tree.nodes.new("ShaderNodeEmission")
            emit.inputs[0].default_value = C.color(INK if shadow else "ffffff")
            mat.node_tree.links.new(emit.outputs[0],mat.node_tree.nodes["Material Output"].inputs[0])
            curve.materials.append(mat)
            obj.visible_shadow = False
            objects.append(obj)
    return objects


def bar_v4():
    """Build v3's character stage without its studio or turnaround renders."""
    src = ROOT / "page4/character_bar/build_bar_v3.py"
    stage, boundary, _ = src.read_text().partition("def workshop():")
    if not boundary:
        raise RuntimeError("Bar v3 character stage boundary missing")
    env = {"__file__": str(src), "__name__": "bar_v3_model"}
    exec(compile(stage, str(src), "exec"), env)
    scene = bpy.context.scene
    palette = {"Indigo cotton twill":"879972", "Rolled reverse denim":"bac29b",
               "Collar facing":"688166", "Clay canvas":"aa623e", "Graphite drill":"4a5751",
               "Oiled work leather":"344b49", "Crepe outsole":"243537", "Black hair":"332923"}
    for obj in list(scene.objects):
        if obj.name.startswith("Waxed lace"):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        for slot in obj.material_slots:
            if slot.material and slot.material.name in palette:
                name = slot.material.name
                slot.material = toon(name, palette[name])
    # Keep Bar's v3 beard pigment and dark irises. Quantise the light on his
    # textured face instead of replacing the texture with one uniform skin tone.
    env["tint"].inputs[2].default_value = (.90,.82,.76,1)
    skin = env["body"].data.materials[0]
    nodes, link = skin.node_tree.nodes, skin.node_tree.links.new
    # Lift the warm albedo before beard pigment and toon lighting. With the
    # Standard view, 2.08x scene-linear gives roughly 1.4x midtone sRGB value.
    lift = nodes.new("ShaderNodeVectorMath")
    lift.operation = "SCALE"
    lift.label = "Sawo matang cerah"
    lift.inputs["Scale"].default_value = 2.08
    link(env["tint"].outputs[0], lift.inputs[0])
    link(lift.outputs["Vector"], env["pigment"].inputs[1])
    rgb = nodes.new("ShaderNodeShaderToRGB")
    link(nodes.new("ShaderNodeBsdfDiffuse").outputs[0],rgb.inputs[0])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    for el,v,col in zip(ramp.color_ramp.elements,(0,.39),(.78,1)):
        el.position,el.color = v,(col,col,col,1)
    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type, mix.inputs[0].default_value = "MULTIPLY",1
    link(rgb.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],mix.inputs[1])
    link(env["pigment"].outputs[0],mix.inputs[2])
    emit = nodes.new("ShaderNodeEmission")
    link(mix.outputs[0],emit.inputs[0])
    link(emit.outputs[0],nodes["Material Output"].inputs[0])
    straw, band = toon("Mengkuang","dfb866"), toon("Hat ribbon","426b53")
    head = env["bones"]["Head"]
    for name,z,rx,ry,rz,mat in (("Topi brim",1.785,.211,.192,.019,straw),
                                ("Topi crown",1.815,.127,.117,.091,straw),
                                ("Topi ribbon",1.803,.128,.119,.021,band)):
        pos = head @ Vector((0,.020,z))
        part = C.sphere(name,pos,(rx,ry,rz),mat)
        part.rotation_euler = head.to_euler()
    for sign,side in ((1,"l"),(-1,"r")):
        rows=[]
        for z,a,b,cy in ((.135,.083,.103,.041),(.19,.084,.092,.052),(.32,.091,.098,.064),(.348,.094,.100,.066)):
            rows.append([(sign*.113+a*math.cos(t),cy+b*math.sin(t),z) for t in env["angles"]])
        env["cloth"]("But getah",rows,toon("Boot rubber","344b49"),lambda p:"calf_"+side)
    return env["rig"]
