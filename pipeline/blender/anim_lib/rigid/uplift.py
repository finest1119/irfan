"""Lift a rigid target relative to its rest frame and heave a fixed soil collar."""
import math
import bpy
from mathutils import Vector
from random import Random


from ..core import (Progress, anticipation, drive, emit_debris, material, mesh, object_in,
                    overshoot_settle, recoil)


def build(scene, target, frame_start, frame_end, **params):
    height = params.get("height", .75)
    tilt = math.radians(params.get("tilt_degrees", 3.0))
    rx, ry = params.get("rim_radii", (1.25, .78))
    ground = params.get("ground_z", 0.0)
    soil_height = params.get("heave", abs(height)*.29)
    if min(rx, ry) <= 0:
        raise ValueError("Rim radii must be positive")
    prog = Progress(scene, "rigid/uplift", frame_start, frame_end,
                    params.get("registry"), params.get("region"))
    # Insert the motion in the target's parent space; keep its authored transform
    # and child hierarchy. A second shot can add a new mount without replacing keys.
    datum = object_in(scene, "Uplift rest frame", parent=target.parent)
    datum.matrix_parent_inverse = target.matrix_parent_inverse.copy()
    datum.matrix_basis = target.matrix_basis.copy()
    mount = object_in(scene, "Uplift motion", parent=datum)
    # Preserve the object's own animation channels. The inverse cancels the copy
    # of the static basis on the rest frame at installation.
    rest = target.matrix_basis.copy()
    target.parent = mount
    target.matrix_parent_inverse = rest.inverted()
    # The leading end breaks free first, then the far end catches up.
    vertical = f"{height}*({overshoot_settle(.30)}+.035*{anticipation()})"
    pitch = f"{tilt}*(.38*p+.22*{recoil()}-1.42*{anticipation()})"
    drive(mount, "location", prog.control, vertical, 2)
    drive(mount, "rotation_euler", prog.control, pitch, 1)

    rng = Random(42)
    n = 96
    rings = (.965, 1.07, 1.22, 1.44)
    weights = (.8, 1., .45, 0.)
    soil_mat = params.get("soil_material") or material("Loosened rim sand", (.36,.201,.09))
    core_mat = material("Fresh sand fracture", (.21,.122,.062))
    # Duplicate the boundary of each irregular plate. Its two walls begin
    # touching, then diverge as the centre heaves and the unsupported lip slips.
    rim_noise = [rng.uniform(-.018, .018) for _ in range(n)]
    boundaries = [0, 9, 17, 28, 36, 46, 55, 66, 75, 84, n]
    for sector, (start, end) in enumerate(zip(boundaries, boundaries[1:])):
        verts, faces, raised, slumped = [], [], [], []
        cols = end-start+1
        for row, (radius, weight) in enumerate(zip(rings, weights)):
            for col in range(cols):
                i = (start+col) % n
                a = math.tau*i/n
                a += .043*math.sin(row*2.4+a*9)
                r = radius+rim_noise[i]+.012*math.sin(7*a)
                z = ground+.024+.012*math.sin(11*a+row)
                verts.append((rx*r*math.cos(a), ry*r*math.sin(a), z))
                split = .019*weight*(1-2*col/(cols-1))
                crest = soil_height*weight*(.91+.16*math.sin(5*a))
                raised.append((rx*(r+.040*weight)*math.cos(a+split),
                               ry*(r+.040*weight)*math.sin(a+split), z+crest))
                slip = (.135, .060, .012, 0)[row]*(.9+.2*math.sin(3*a))
                slumped.append((-rx*slip*math.cos(a), -ry*slip*math.sin(a),
                                -soil_height*(1.26,.47,.08,0)[row]))
                if row and col:
                    k = row*cols+col
                    faces.append((k-cols-1,k-1,k,k-cols))
        plate = mesh(scene, "Rim soil plate", verts, faces, soil_mat, datum)
        plate.data.materials.append(core_mat)
        plate.shape_key_add(name="Basis")
        pressure = plate.shape_key_add(name="Heave and split", from_mix=False)
        slip_key = plate.shape_key_add(name="Slump into void", from_mix=False)
        for i, co in enumerate(raised):
            pressure.data[i].co = co
            for axis in range(3):
                slip_key.data[i].co[axis] += slumped[i][axis]
        drive(pressure, "value", prog.control, "sin(pi*p/2)")
        start_slip = .34+.12*math.sin(sector*2.1)
        drive(slip_key, "value", prog.control,
              f"sin(pi/2*min(1,max(0,(p-{start_slip})/{1-start_slip})))**2")
        solid = plate.modifiers.new("Exposed sand walls", "SOLIDIFY")
        solid.thickness = .09*min(rx,ry)
        solid.material_offset_rim = 1

    # Grains ride the enamel rim, then spill in little fans over the outside
    # shoulder onto undisturbed bed. Use the evaluated mount at each sample.
    sand = []
    local = []
    original_frame, subframe = scene.frame_current, scene.frame_subframe
    matrices = {}
    for f in range(frame_start, frame_end+1):
        scene.frame_set(f)
        matrices[f] = mount.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_basis.copy()
    scene.frame_set(original_frame, subframe=subframe)
    for i in range(46):
        a = (-1.42 if i % 2 else 1.65) + rng.uniform(-.45,.45)
        r = rng.uniform(.011,.023)*min(rx,ry)
        rim_point = Vector((rx*.98*math.cos(a),ry*.98*math.sin(a),.050+r))
        birth = prog.frame_at(.26+.50*i/45)
        pos = matrices[birth] @ rim_point
        # Reach the outer toe just as gravity brings the grain down.
        bed = ground
        if pos.z-r <= bed:
            continue
        local.append(rim_point)
        flight = math.sqrt(max(.001,2*(pos.z-r-bed)/9.81))
        speed = .50/flight
        velocity = (rx*speed*math.cos(a), ry*speed*math.sin(a), 0)
        sand.append((birth,pos,velocity,r,bed))
    debris = emit_debris(scene,datum,"Loose rim sand",sand,soil_mat,seed=47,rebound=.04,friction=.13,
                         carry_start=frame_start,carried=lambda i,f: matrices[f] @ local[i])
    return prog.result(debris)
