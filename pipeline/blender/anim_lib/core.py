"""Blender 5.x process controls. Distances use local Blender units."""
import json
import math
from dataclasses import dataclass
from pathlib import Path
from random import Random

import bpy
import bmesh
from mathutils import Vector


class CutRegistry:
    """Share one registry across builders to export one timeline for both gates."""

    def __init__(self):
        self.plan = dict(cuts=[], whips=[], occluded=[], process_shots=[], process_regions={})

    def declare_cut(self, frame):
        self.plan["cuts"].append(int(frame))

    def declare_whip(self, start, end):
        self.plan["whips"].append([int(start), int(end)])

    def declare_occluder(self, start, end):
        self.plan["occluded"].append([int(start), int(end)])

    def process(self, name, start, end, region=None):
        names = {shot[2] for shot in self.plan["process_shots"]}
        label = name
        suffix = 1
        while label in names:
            suffix += 1
            label = f"{name}.{suffix}"
        self.plan["process_shots"].append([start, end, label])
        if region is not None:
            left, top, right, bottom = region
            if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
                raise ValueError("Region must be normalized left, top, right, bottom")
            self.plan["process_regions"][label] = list(region)
        return label

    def write(self, path):
        Path(path).write_text(json.dumps(self.plan, indent=2) + "\n")


def object_in(scene, name, data=None, parent=None):
    obj = bpy.data.objects.new(name, data)
    if scene is not None:
        scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def mesh(scene, name, verts, faces, mat=None, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    if mat is not None:
        data.materials.append(mat)
    return object_in(scene, name, data, parent)


def material(name, rgb, roughness=0.65):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = roughness
    return mat


def box(scene, name, center, size, mat, parent=None):
    verts = [(x*size[0]/2, y*size[1]/2, z*size[2]/2)
             for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
    obj = mesh(scene, name, verts, [(0,2,3,1),(4,5,7,6),(0,1,5,4),
                                    (2,6,7,3),(0,4,6,2),(1,3,7,5)], mat, parent)
    obj.location = center
    return obj


def action_curves(owner):
    anim = owner.animation_data
    for layer in anim.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(anim.action_slot)
            if bag:
                yield from bag.fcurves


def drive(owner, prop, control, expression, index=None):
    curve = owner.driver_add(prop) if index is None else owner.driver_add(prop, index)
    driver = curve.driver
    var = driver.variables.new()
    var.name = "p"
    var.targets[0].id = control
    var.targets[0].data_path = '["progress"]'
    driver.expression = expression
    return curve


# The master stays monotonic. Apply these secondary presets to a driven channel.
def ease_in_out(p="p"):
    return f"(({p})**2*(3-2*({p})))"


def anticipation(p="p"):
    return f"(-sin(pi*min(1,({p})/0.21))**2)"


def recoil(p="p"):
    return f"(sin(4*pi*({p}))*sin(pi*({p}))**2)"


def settle(p="p"):
    return f"(sin(pi*min(1,max(0,(({p})-0.62)/0.38))))**2"


def overshoot_settle(amount=0.27):
    return f"(p+{amount}*{settle()})"


def noise_sway(amplitude, phase=0):
    # Band-limited, deterministic vibration, windowed to rest at both ends.
    return (f"({amplitude}*sin(pi*p)**2*(0.65*sin(19*p+{phase})"
            f"+0.35*sin(37*p+{phase})))")


def stagger(p, start, span):
    if span <= 0:
        raise ValueError("stagger span must be positive")
    return f"min(1,max(0,(({p})-({start}))/({span})))"


@dataclass
class BuildResult:
    progress: object
    fcurve: object
    cuts: CutRegistry
    debris: list
    shot: str


class Progress:
    def __init__(self, scene, name, start, end, registry=None, region=None):
        if int(start) != start or int(end) != end or end <= start:
            raise ValueError("Expected increasing integer frame endpoints")
        self.start, self.end = int(start), int(end)
        self.control = object_in(scene, name + " control")
        self.registry = registry if registry is not None else CutRegistry()
        self.shot = self.registry.process(name, self.start, self.end, region)
        for frame, value in [(start, 0.0), (end, 1.0)]:
            self.control["progress"] = value
            self.control.keyframe_insert(data_path='["progress"]', frame=frame)
        self.control.id_properties_ui("progress").update(min=0, max=1)
        self.fcurve, = action_curves(self.control)
        # Shallow endpoint slopes keep first and last frames visibly in motion.
        a, b = self.fcurve.keyframe_points
        for key in (a, b):
            key.interpolation = 'BEZIER'
            key.handle_left_type = key.handle_right_type = 'FREE'
        span = end - start
        a.handle_right = (start + span/3, 0.17)
        b.handle_left = (end - span/3, 0.83)
        self.fcurve.update()

    def frame_at(self, fraction):
        lo, hi = self.start, self.end
        while lo < hi:
            mid = (lo + hi)//2
            if self.fcurve.evaluate(mid) < fraction:
                lo = mid + 1
            else:
                hi = mid
        return lo

    def result(self, debris=()):
        return BuildResult(self.control, self.fcurve, self.registry, list(debris), self.shot)


def emit_debris(scene, parent, name, particles, mat, seed=0, gravity=9.81, loosen_frames=0,
                carried=None, carry_start=None, aspect=(1.2, .9, 1.0),
                rebound=.22, friction=.58):
    """Bake point-particle trajectories to mesh instances, including bounce and rest.

    particles = (birth_frame, embedded_position, velocity, radius, floor_z).
    Inert grains occupy their source material before release. Integrate beyond
    the shot until at rest so the asset can be scrubbed or rendered out of order.
    Parent coordinates should be a stationary local metric frame with Z up.
    carried(index, frame) supplies pre-release positions from carry_start.
    Collision uses the lowest vertex of the rotated grain at its actual scale.
    """
    if gravity <= 0:
        raise ValueError("gravity must be positive")
    rng = Random(seed)
    data = bpy.data.meshes.new(name + " grain")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
    for v in bm.verts:
        v.co *= rng.uniform(0.76, 1.12)
    bm.to_mesh(data)
    bm.free()
    data.materials.append(mat)
    fps = scene.render.fps / scene.render.fps_base
    dt = 1 / fps
    instances = []
    for index, (birth, source, velocity, radius, floor) in enumerate(particles):
        obj = object_in(scene, name, data, parent)
        obj.scale = tuple(radius*s for s in aspect)
        # A carried grain has one continuous identity from loading through landing.
        if carried is not None:
            for f in range(scene.frame_start if carry_start is None else carry_start, birth):
                obj.location = carried(index, f)
                obj.keyframe_insert(data_path="location", frame=f)
        pos, vel = Vector(source), Vector(velocity)
        angle = rng.random()*math.tau
        spin = rng.uniform(-6, 6)
        frame = birth
        # Brittle aggregate tips out of its socket under load before free flight.
        # Bake this contact phase as well, so release never teleports a buried chip.
        if loosen_frames:
            start_z = pos.z
            for step in range(loosen_frames):
                phase = step/loosen_frames
                pos.z = start_z + 1.6*radius*phase*phase
                obj.location = pos
                obj.rotation_euler.y = angle
                obj.keyframe_insert(data_path="location", frame=frame)
                obj.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
                frame += 1
            pos.z = start_z + 1.6*radius
        def resting_z(x, y, rotation):
            elevation = floor(x, y) if callable(floor) else floor
            cosine, sine = math.cos(rotation), math.sin(rotation)
            lowest = min(v.co.z*obj.scale.z*cosine - v.co.x*obj.scale.x*sine
                         for v in data.vertices)
            return elevation - lowest

        while True:
            obj.location = pos
            obj.rotation_euler.y = angle
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
            if pos.z <= resting_z(pos.x, pos.y, angle) + 1e-5 and vel.length < 0.04:
                break
            angle += spin*dt
            pos += vel*dt
            pos.z -= gravity*dt*dt/2
            vel.z -= gravity*dt
            bed = resting_z(pos.x, pos.y, angle)
            if pos.z <= bed and vel.z < 0:
                pos.z = bed
                vel.z *= -rebound
                vel.x *= friction
                vel.y *= friction
                spin *= friction
                if vel.z < gravity*dt:
                    vel.z = 0
            frame += 1
        for curve in action_curves(obj):
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
        instances.append(obj)
    return instances
