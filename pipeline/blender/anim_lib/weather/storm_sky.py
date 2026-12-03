"""Blend the existing daylight world toward storm cloud, and bend rooted foliage."""
from math import cos, radians, sin

import bpy
from mathutils import Vector

from ..core import Progress, drive


def sway_palm(plant, control, bend, phase):
    """Deform in one rooted coordinate system, even for separate trunk rings."""
    inverse = plant.matrix_world.inverted_safe()
    parts = []
    trunk_heights = []
    for obj in (plant, *plant.children_recursive):
        if obj.type != 'MESH' or not len(obj.data.vertices):
            continue
        local = inverse @ obj.matrix_world
        coords = [local @ v.co for v in obj.data.vertices]
        name = obj.name.lower()
        blade = any(word in name for word in ("frond", "leaf", "leaflet"))
        crown = blade or "crown" in name
        if not crown:
            trunk_heights.extend(v.z for v in coords)
        parts.append((obj, local, coords, crown, blade))
    if not parts or not bend:
        return
    heights = trunk_heights or [v.z for _, _, coords, _, _ in parts for v in coords]
    base, top = min(heights), max(heights)
    height = top - base
    if height < .0001:
        return

    # A circular arc has zero slope at the root. Its tangent angle grows
    # linearly with height. Carry the whole crown on the final cross-section.
    radius = height / bend
    gust = f"(1-(1-p)**3)*(.53+.47*sin(4.5*pi*p+{phase}))"
    for index, (obj, local, coords, crown, blade) in enumerate(parts):
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        if not obj.data.shape_keys:
            obj.shape_key_add(name="Basis")
        key = obj.shape_key_add(name="Rooted trunk arc", from_mix=False)
        to_mesh = local.to_3x3().inverted_safe()
        for point, v in zip(key.data, coords):
            z = height if crown else min(height, max(0, v.z - base))
            angle = bend * z / height
            s, c = sin(angle), cos(angle)
            overhang = v.z - base - z
            dx = (radius-v.x)*(1-c) + overhang*s
            dz = (radius-v.x)*s - z + overhang*(c-1)
            point.co += to_mesh @ Vector((dx, 0, dz))
        drive(key, "value", control, gust)

        if not blade:
            continue
        distances = [v.xy.length for v in coords]
        inner = min(distances)
        span = max(distances) - inner
        if span < .0001:
            continue
        flex = obj.shape_key_add(name="Frond gust and flutter", from_mix=False)
        flex.slider_min = -1
        for point, v, distance in zip(flex.data, coords, distances):
            weight = ((distance-inner)/span)**1.7
            # A blade facing into the wind lifts while the opposite blade dips.
            direction = v.x / max(distance, .0001)
            tip = Vector((.47, .05, -.51*direction))
            point.co += to_mesh @ (tip * (weight*span))
        drive(flex, "value", control,
              f"(1-(1-p)**3)*(.32+.47*sin(4.5*pi*p+{phase-.43})"
              f"+.21*sin(13*pi*p+{phase+index*.79}))")


def build(scene, target, frame_start, frame_end, **params):
    prog = Progress(scene, "weather/storm_sky", frame_start, frame_end,
                    params.get("registry"), params.get("region"))
    if scene.world:
        scene.world = scene.world.copy()
    else:
        scene.world = bpy.data.worlds.new("Daylight to squall")
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    out = next(n for n in tree.nodes if n.type == 'OUTPUT_WORLD' and n.is_active_output)
    surface = out.inputs["Surface"]
    daylight = surface.links[0].from_socket if surface.links else tree.nodes.new("ShaderNodeBackground").outputs[0]
    storm = tree.nodes.new("ShaderNodeBackground")
    storm.inputs["Strength"].default_value = params.get("strength", .48)
    if params.get("storm_image"):
        tex = tree.nodes.new("ShaderNodeTexEnvironment")
        tex.image = params["storm_image"]
        color = tex.outputs["Color"]
    else:
        coords = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 5
        noise.inputs["Detail"].default_value = 4
        tree.links.new(coords.outputs["Normal"], noise.inputs["Vector"])
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = .25
        ramp.color_ramp.elements[0].color = (.013,.033,.040,1)
        ramp.color_ramp.elements[1].position = .78
        ramp.color_ramp.elements[1].color = (.33,.43,.38,1)
        tree.links.new(noise.outputs["Fac"], ramp.inputs[0])
        color = ramp.outputs[0]
    tree.links.new(color,storm.inputs["Color"])
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(daylight,mix.inputs[1])
    tree.links.new(storm.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],surface)
    drive(mix.inputs[0],"default_value",prog.control,"p")
    sun = params.get("sun")
    if sun:
        sun.data = sun.data.copy()
        drive(sun.data,"energy",prog.control,f"{sun.data.energy}*(1-.84*p)")
    bend = max(-radians(20), min(radians(20), float(params.get("bend", radians(18)))))
    for index, plant in enumerate(params.get("sway_objects", (target,))):
        sway_palm(plant, prog.control, bend, index*.52)
    return prog.result()
