"""Pool Pop's look and plate helpers for Blender 5.3. Import from an episode builder.

Pass the episode's scene to the setup functions. Importing this module does not
reset a scene, open the stock manifest, choose a device or start a render.
"""

import json
import math
import os
import sys
import tempfile
from pathlib import Path

import blf
import bpy
import imbuf
from bpy_extras.anim_utils import action_get_channelbag_for_slot
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
DAY_SKY = "kloofendal_48d_partly_cloudy_puresky"
PAGE_NAMES = {
    "WJH": "What Just Happened",
    "ED": "Everyday Decoded",
    "DBT": "Di Belakang Tabir",
    "KBD": "Kita Buat Dia",
    "SME": "Self-Made Engineer",
}


class Library:
    """Resolve Poly Haven stock by manifest ID. File paths are relative to the repo."""

    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()
        manifest = self.root / "pipeline/quality/library.json"
        with manifest.open(encoding="utf-8") as stream:
            self.assets = {row["id"]: row for row in json.load(stream)["assets"]}

    def _paths(self, asset_id):
        if asset_id not in self.assets:
            raise KeyError(f"Unknown Poly Haven ID {asset_id!r} in library.json")
        return [self.root / f["path"] for f in self.assets[asset_id]["files"]]

    def file(self, asset_id, extensions):
        """Return a downloaded manifest file with one of the supplied suffixes."""
        for path in self._paths(asset_id):
            if path.suffix.lower() in extensions and path.is_file():
                return path
        raise FileNotFoundError(f"Stage the {', '.join(extensions)} file for {asset_id!r} from library.json")

    def hdri(self, asset_id=DAY_SKY):
        path = self.file(asset_id, (".hdr", ".exr"))
        return bpy.data.images.load(str(path), check_existing=True)

    def model(self, asset_id):
        """Import into Blender's active scene. Return the imported objects, keeping their hierarchy."""
        path = self.file(asset_id, (".gltf", ".glb"))
        existing = set(bpy.data.objects)
        result = bpy.ops.import_scene.gltf(filepath=str(path), import_pack_images=True)
        if "FINISHED" not in result:
            raise RuntimeError(f"Could not import Poly Haven model {path}")
        return tuple(obj for obj in bpy.data.objects if obj not in existing)

    def material(self, asset_id, *, metres=1.15, tint=None):
        """Box-project PBR maps in metres on applied-scale geometry. Tint is linear RGB."""
        if metres <= 0:
            raise ValueError("metres must be positive")
        paths = self._paths(asset_id)

        def map_path(*tokens):
            for path in paths:
                if any(f"_{token}_" in path.stem.lower() for token in tokens):
                    if not path.is_file():
                        raise FileNotFoundError(path)
                    return path
            return None

        diffuse = map_path("diff", "diffuse", "albedo", "color", "col")
        if diffuse is None:
            raise ValueError(f"No diffuse map listed for {asset_id!r}")
        roughness = map_path("rough", "roughness")
        displacement = map_path("disp", "displacement", "height")
        metal = map_path("metal", "metallic", "metalness")
        material = bpy.data.materials.new(asset_id)
        material.use_nodes = True
        tree = material.node_tree
        nodes, link = tree.nodes, tree.links.new
        shader = nodes.get("Principled BSDF")
        coords = nodes.new("ShaderNodeTexCoord")
        scale = nodes.new("ShaderNodeVectorMath")
        scale.operation = "SCALE"
        scale.inputs["Scale"].default_value = 1 / metres
        link(coords.outputs["Object"], scale.inputs[0])

        def texture(path, *, data=False):
            node = nodes.new("ShaderNodeTexImage")
            node.image = bpy.data.images.load(str(path), check_existing=True)
            if data:
                node.image.colorspace_settings.name = "Non-Color"
            node.projection = "BOX"
            node.projection_blend = 0.18
            link(scale.outputs["Vector"], node.inputs["Vector"])
            return node.outputs["Color"]

        colour = texture(diffuse)
        if tint is not None:
            mix = nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "OVERLAY"
            mix.inputs[0].default_value = 0.82
            mix.inputs[1].default_value = (*tint, 1)
            link(colour, mix.inputs[2])
            colour = mix.outputs[0]
        link(colour, shader.inputs["Base Color"])
        if roughness:
            link(texture(roughness, data=True), shader.inputs["Roughness"])
        if metal:
            link(texture(metal, data=True), shader.inputs["Metallic"])
        if displacement:
            bump = nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.29
            bump.inputs["Distance"].default_value = 0.023 * metres
            link(texture(displacement, data=True), bump.inputs["Height"])
            link(bump.outputs["Normal"], shader.inputs["Normal"])
        return material


def set_format(scene, *, resolution=(1080, 1920), fps=30, exposure=0.0):
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.fps = fps
    scene.render.fps_base = 1
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = exposure
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35


def use_eevee(scene, samples=48):
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = samples
    scene.eevee.use_raytracing = True
    scene.eevee.use_fast_gi = True


def use_cycles(scene, samples=64):
    """Select adaptive, denoised Cycles for a declared hero range. Return the actual backend."""
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.device = "CPU"
    addon = bpy.context.preferences.addons.get("cycles")
    if addon:
        prefs = addon.preferences
        backends = ("METAL",) if sys.platform == "darwin" else ("OPTIX", "CUDA")
        for backend in backends:
            try:
                prefs.compute_device_type = backend
                prefs.refresh_devices()
                devices = prefs.get_devices_for_type(backend)
            except (TypeError, ValueError, RuntimeError):
                continue
            if any(device.type == backend for device in devices):
                for device in devices:
                    device.use = device.type == backend or (backend == "METAL" and device.type == "CPU")
                scene.cycles.device = "GPU"
                return backend
    return "CPU"


def world_sky(scene, library, asset_id=DAY_SKY, *, strength=0.89):
    """Use stock sky detail for lighting and reflections. Apply Pool Pop's camera ramp to daylight."""
    image = library.hdri(asset_id)
    world = bpy.data.worlds.new(asset_id)
    world.use_nodes = True
    nodes, link = world.node_tree.nodes, world.node_tree.links.new
    env = nodes.new("ShaderNodeTexEnvironment")
    env.image = image
    background = nodes.get("Background")
    background.inputs["Strength"].default_value = strength
    if asset_id == DAY_SKY:
        saturation = nodes.new("ShaderNodeHueSaturation")
        saturation.inputs["Saturation"].default_value = 1.65
        link(env.outputs["Color"], saturation.inputs["Color"])
        link(saturation.outputs["Color"], background.inputs["Color"])
        cloud = nodes.new("ShaderNodeValToRGB")
        low, high = cloud.color_ramp.elements
        low.position, low.color = 0.17, (0.045, 0.25, 0.90, 1)
        high.position, high.color = 0.69, (1.03, 1.12, 1.18, 1)
        cloud.color_ramp.elements.new(0.40).color = (0.18, 0.43, 0.87, 1)
        link(env.outputs["Color"], cloud.inputs["Fac"])
        sky = nodes.new("ShaderNodeBackground")
        link(cloud.outputs["Color"], sky.inputs["Color"])
        rays = nodes.new("ShaderNodeLightPath")
        mix = nodes.new("ShaderNodeMixShader")
        link(rays.outputs["Is Camera Ray"], mix.inputs[0])
        link(background.outputs[0], mix.inputs[1])
        link(sky.outputs[0], mix.inputs[2])
        link(mix.outputs[0], nodes.get("World Output").inputs["Surface"])
    else:
        link(env.outputs["Color"], background.inputs["Color"])
    scene.world = world
    return world


def _object(scene, name, data=None):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


def sun_and_fill(scene, *, origin=(0, 0, 0)):
    """Place the daylight key and the soft excavation bounce relative to a set origin."""
    sun = _object(scene, "Morning sun", bpy.data.lights.new("Morning sun", "SUN"))
    sun.data.energy = 5
    sun.data.angle = math.radians(2.8)
    sun.data.color = (1, 0.93, 0.82)
    sun.rotation_euler = Vector((0.55, 0.62, -0.62)).to_track_quat("-Z", "Y").to_euler()
    fill = _object(scene, "Sand bank bounce", bpy.data.lights.new("Sand bank bounce", "AREA"))
    fill.data.shape = "DISK"
    fill.data.energy = 320
    fill.data.size = 4
    fill.data.color = (1, 0.92, 0.80)
    fill.location = Vector(origin) + Vector((-2.38, 1.72, 2.50))
    fill.rotation_euler = Vector((-1.55, -1.44, -3.88)).to_track_quat("-Z", "Y").to_euler()
    return sun, fill


def camera_rig(scene):
    """Create a camera and its moving focus target. Set its first position with camera_mark."""
    camera = _object(scene, "Story camera", bpy.data.cameras.new("35–50 mm camera"))
    focus = _object(scene, "Camera subject")
    track = camera.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = focus, "TRACK_NEGATIVE_Z", "UP_Y"
    data = camera.data
    data.sensor_fit, data.sensor_height = "VERTICAL", 36
    data.clip_start, data.clip_end = 0.024, 95
    data.dof.use_dof = True
    data.dof.focus_object, data.dof.aperture_fstop = focus, 7.1
    scene.camera = camera
    return camera, focus


def camera_mark(scene, rig, target, width, *, eye=(0.4, -1, 0.39), lens=40, frame=None):
    """Frame a horizontal width in metres. Eye points from subject to camera. Optional frame keys the mark."""
    if width <= 0 or lens <= 0 or Vector(eye).length == 0:
        raise ValueError("Use a positive width and lens and a nonzero eye direction")
    camera, focus = rig
    render = scene.render
    aspect = (render.resolution_x * render.pixel_aspect_x) / (render.resolution_y * render.pixel_aspect_y)
    focus.location = target
    camera.data.lens = lens
    distance = width * lens / (camera.data.sensor_height * aspect)
    camera.location = Vector(target) + Vector(eye).normalized() * distance
    if frame is not None:
        for owner, path in ((camera, "location"), (focus, "location"), (camera.data, "lens")):
            owner.keyframe_insert(data_path=path, frame=frame)
            anim = owner.animation_data
            bag = action_get_channelbag_for_slot(anim.action, anim.action_slot)
            for curve in bag.fcurves:
                if curve.data_path == path:
                    for key in curve.keyframe_points:
                        if key.co.x == frame:
                            key.interpolation = "BEZIER"
                            key.handle_left_type = key.handle_right_type = "AUTO_CLAMPED"


def _plate_image(name, text, xy, size, stroke, font_path):
    # Draw on a transparent full-size plate and pack it, as in Pool Pop.
    # Use Blender's text rasterizer so the builders share one font path option.
    if font_path is None:
        candidates = (Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
                      Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/arialbd.ttf",
                      Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
        font_path = next((p for p in candidates if p.is_file()), None)
    font = blf.load(str(font_path)) if font_path else 0
    if font < 0:
        raise ValueError(f"Cannot load plate font {font_path}")
    canvas = imbuf.new((1080, 1920))
    blf.size(font, size)
    x, top = xy
    baseline = 1920 - top - size
    with blf.bind_imbuf(font, canvas):
        if stroke:
            blf.color(font, 0.025, 0.035, 0.045, 1)
            for angle in range(0, 360, 45):
                rad = math.radians(angle)
                blf.position(font, x + stroke * math.cos(rad), baseline + stroke * math.sin(rad), 0)
                blf.draw_buffer(font, text)
        blf.color(font, 1, 1, 1, 1)
        blf.position(font, x, baseline, 0)
        blf.draw_buffer(font, text)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "plate.png"
        imbuf.write(canvas, filepath=str(path))
        image = bpy.data.images.load(str(path), check_existing=False)
        image.name = name
        image.pack()
    return image


def _composite_output(scene):
    """Keep the existing grade and isolate a shared node tree before adding a plate."""
    scene.render.use_compositing = True
    effects = [e for e in scene.compositor_effects if e.enable_for_render and e.node_group]
    if effects:
        effect = effects[-1]
        tree = effect.node_group
        if tree.users > 1 or tree.library:
            effect.node_group = tree.copy()
            tree = effect.node_group
        output = next(n for n in tree.nodes if n.type == "GROUP_OUTPUT" and n.is_active_output)
        image_socket = next(s for s in output.inputs if s.type == "RGBA")
    else:
        tree = bpy.data.node_groups.new("Page compositing plates", "CompositorNodeTree")
        tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        scene.compositor_effects.new("Page compositing plates").node_group = tree
        image_socket = tree.nodes.new("NodeGroupOutput").inputs["Image"]
        tree.links.new(tree.nodes.new("CompositorNodeRLayers").outputs["Image"], image_socket)
    return tree, image_socket


def add_plate(scene, name, text, *, xy, size, stroke=2, font_path=None):
    """Add or update one named screen-space plate. Return its keyable opacity socket."""
    image = _plate_image(name, text, xy, size, stroke, font_path)
    tree, output = _composite_output(scene)
    key = f"ME plate / {name}"
    source = tree.nodes.get(key)
    if source is None:
        source = tree.nodes.new("CompositorNodeImage")
        source.name = key
        scale = tree.nodes.new("CompositorNodeScale")
        scale.inputs["Type"].default_value = "Render Size"
        tree.links.new(source.outputs["Image"], scale.inputs["Image"])
        over = tree.nodes.new("CompositorNodeAlphaOver")
        over.name = f"{key} / over"
        if output.is_linked:
            tree.links.new(output.links[0].from_socket, over.inputs["Background"])
        else:
            over.inputs["Background"].default_value = output.default_value
        tree.links.new(scale.outputs[0], over.inputs["Foreground"])
        tree.links.new(over.outputs[0], output)
    else:
        over = tree.nodes[f"{key} / over"]
    previous = source.image
    source.image = image
    source.label = text
    if previous and previous.users == 0:
        bpy.data.images.remove(previous)
        image.name = name
    return over.inputs["Factor"]


def page_plates(scene, page, *, watermark=True, font_path=None):
    """Stamp the exact Page name and locale tag. Return tag opacity for optional timed visibility."""
    name = PAGE_NAMES[page]
    stamp = add_plate(scene, "Page watermark", name, xy=(63, 246), size=42, stroke=3, font_path=font_path)
    stamp.default_value = float(watermark)
    tag = "Ilustrasi 3D" if page in ("DBT", "KBD") else "3D illustration"
    return add_plate(scene, "Illustration tag", tag, xy=(63, 174), size=34, font_path=font_path)
