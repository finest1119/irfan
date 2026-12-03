"""Open or close a cutlib section through a solid, using target-local planes."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import bmesh
from mathutils import Matrix, Vector

from ..core import Progress, drive, material


def build(scene, target, frame_start, frame_end, **params):
    """normal points toward the removable side. Reuse the target to close it."""
    opening = params.get("opening", True)
    prog = Progress(scene, "fx/xray_fade", frame_start, frame_end,
                    params.get("registry"), params.get("region"))
    front = target.get("jb_section_front")
    if front is None:
        spec = spec_from_file_location("ed_cutlib", Path(__file__).resolve().parents[3]
                                       / "cutaway" / "cutlib.py")
        cutlib = module_from_spec(spec)
        spec.loader.exec_module(cutlib)
        point = Vector(params.get("point", (0, 0, 0)))
        normal = Vector(params.get("normal", (0, -1, 0))).normalized()
        if not normal.length or target.type != "MESH":
            raise ValueError("A manifold mesh and nonzero local plane normal are required")
        distances = [(v.co-point).dot(normal) for v in target.data.vertices]
        if not min(distances) < 0 < max(distances):
            raise ValueError("Section plane must pass through the target")
        front = target.copy()
        front.name = target.name + " | dissolving section"
        scene.collection.objects.link(front)
        front.data = target.data.copy()
        # Inherit subsequent shell movement as well as its build-time transform.
        front.animation_data_clear()
        for constraint in list(front.constraints):
            front.constraints.remove(constraint)
        front.parent = target
        front.matrix_parent_inverse = Matrix.Identity(4)
        front.matrix_basis = Matrix.Identity(4)
        target.data = target.data.copy()
        cap = params.get("cap_material") or material("Exposed section", (.39, .25, .14))
        for half, direction in ((front, normal), (target, -normal)):
            if not half.data.materials:
                half.data.materials.append(cap)
            cutlib.bisect_solid(half, point, direction, cap)
        # The rear owns the section face, including when the front is transparent.
        bm = bmesh.new()
        bm.from_mesh(front.data)
        seam = [f for f in bm.faces if all(abs((v.co-point).dot(normal)) < 1e-6 for v in f.verts)]
        bmesh.ops.delete(bm, geom=seam, context="FACES")
        bm.to_mesh(front.data)
        bm.free()
        target["jb_section_front"] = front
        for slot in front.material_slots:
            mat = slot.material.copy() if slot.material else cap.copy()
            slot.material = mat
            mat.use_nodes = True
            tree = mat.node_tree
            out = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
            surface = out.inputs["Surface"]
            original = surface.links[0].from_socket
            mix = tree.nodes.new("ShaderNodeMixShader")
            tree.links.new(original, mix.inputs[1])
            tree.links.new(tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[2])
            tree.links.new(mix.outputs[0], surface)
            drive(mix.inputs[0], "default_value", front, "p")
        front["progress"] = 0.0 if opening else 1.0
    # Independent shot controls contribute deltas, so scheduling a return fade
    # never replaces the earlier driver or changes the already-authored poses.
    accumulate(front, prog, 1 if opening else -1)
    return prog.result()


def accumulate(front, prog, sign):
    anim = front.animation_data
    curve = anim.drivers.find('["progress"]') if anim else None
    if curve is None:
        curve = front.driver_add('["progress"]')
    driver = curve.driver
    count = len(driver.variables)
    initial = str(front["progress"]) if not count else driver.expression
    var = driver.variables.new()
    var.name = f"fade{count}"
    var.targets[0].id = prog.control
    var.targets[0].data_path = '["progress"]'
    driver.expression = f"{initial}{'+' if sign > 0 else '-'}{var.name}"
