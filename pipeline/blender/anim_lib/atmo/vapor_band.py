"""A long, narrow atmospheric-river band streams in off the ocean, reaches the coast,
slows to a stall and piles cloud towers over one spot (WJH Ventura S03/S04/S06).

STATUS: CODE ONLY, UNTESTED (written 4 Dec 2026 on CPU while the Mac GPU rendered AJK G3;
revised 4 Dec 2026 after chief 3c: tail already laid and narrow at frame 1 with an eased
opening widen; towers start at zero size inside the band head, only after it arrives).
Before any episode uses it: run alone in Blender, pass gate 3a (anim_lint) and 3b
(smoothness_qc), get the chief's 3c strip review, then register it in REGISTRY.md.

Target-local frame at map scale (1 unit = whatever the builder's relief map uses), +Z up.
`path` is the band's centreline from the ocean end to the landfall point, at cloud
altitude. The head advances by staggered station shape keys (no pops), decelerating into
`stall_at` because the master curve is eased and the last stations get longer windows.
After the stall the band keeps flowing internally (scrolling noise in its material, so
the viewer sees vapor still arriving) while towers grow over the landfall point.

Stages (0 / 25 / 50 / 75 / 100 %):
  band offshore / head crosses mid-ocean / head reaches the coast and slows /
  head stopped, first towers rise / towers full, band still streaming
Contact: towers rise from the band's head position, never from empty sky.

build(scene, target, frame_start, frame_end,
      path=[(x, y, z), ...], width=(w_tail, w_head), thickness=.25, stations=28,
      stall_at=.55, towers=7, tower_height=1.6, flow_speed=4.0, registry, region, material)
"""
import math
from random import Random

import bmesh
import bpy

from ..core import Progress, drive, material, mesh, object_in, stagger


def _resample(points, n):
    seg = [math.dist(points[i], points[i + 1]) for i in range(len(points) - 1)]
    total = sum(seg)
    out, acc, k = [], 0.0, 0
    for s in range(n):
        t_len = total * s / (n - 1)
        while k < len(seg) - 1 and acc + seg[k] < t_len:
            acc += seg[k]
            k += 1
        t = 0 if seg[k] == 0 else min(1, (t_len - acc) / seg[k])
        a, b = points[k], points[k + 1]
        out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
    return out


def _vapor_material(flow_speed, control):
    mat = bpy.data.materials.new("Atmospheric river vapor")
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (.86, .91, .97, 1)
    bsdf.inputs["Roughness"].default_value = .9
    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 6
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .35, .75
    link(coord.outputs["Object"], mapping.inputs["Vector"])
    link(mapping.outputs["Vector"], noise.inputs["Vector"])
    link(noise.outputs["Fac"], ramp.inputs["Fac"])
    link(ramp.outputs["Color"], bsdf.inputs["Alpha"])
    for attr, value in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try:
            setattr(mat, attr, value)
            break
        except (AttributeError, TypeError):
            continue
    # Internal streaming: scroll the noise along local X forever, also after the stall.
    curve = mapping.inputs["Location"].driver_add("default_value", 0)
    var = curve.driver.variables.new()
    var.name = "p"
    var.targets[0].id = control
    var.targets[0].data_path = '["progress"]'
    curve.driver.expression = f"-{flow_speed}*p"
    return mat


def _puff(name, radius, seed, mat, parent, scene):
    data = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=radius)
    rng = Random(seed)
    for v in bm.verts:
        v.co *= 1 + rng.uniform(-.12, .12)
        if v.co.z < 0:
            v.co.z *= .35           # flat cloud base
    bm.to_mesh(data)
    bm.free()
    data.materials.append(mat)
    for poly in data.polygons:
        poly.use_smooth = True
    return object_in(scene, name, data, parent)


def build(scene, target, frame_start, frame_end, **params):
    path = params.get("path")
    if not path or len(path) < 2:
        raise ValueError("atmo/vapor_band needs a path of at least two points")
    n = params.get("stations", 28)
    w_tail, w_head = params.get("width", (.5, .9))
    thick = params.get("thickness", .25)
    stall_at = params.get("stall_at", .55)
    if not .2 <= stall_at <= .9:
        raise ValueError("stall_at must leave time for both the approach and the towers")
    prog = Progress(scene, "atmo/vapor_band", frame_start, frame_end,
                    params.get("registry"), params.get("region"))
    mat = params.get("material") or _vapor_material(params.get("flow_speed", 4.0), prog.control)
    st = _resample(path, n)
    final = []
    for j, (x, y, z) in enumerate(st):
        a, b = st[max(0, j - 1)], st[min(n - 1, j + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        norm = math.hypot(dx, dy) or 1
        w = (w_tail + (w_head - w_tail) * j / (n - 1)) / 2
        h = thick * (.6 + .4 * math.sin(math.pi * j / (n - 1)))
        px, py = -dy / norm * w, dx / norm * w
        final.append([(x - px, y - py, z), (x + px, y + py, z), (x + px * .7, y + py * .7, z + h),
                      (x - px * .7, y - py * .7, z + h)])
    # Frame 1 already shows the offshore tail (first `lead` stations) at 60 % width; an eased
    # "Opening widen" key brings it to full width while the head starts to advance.
    lead = max(2, n // 9)
    def narrow(j):
        cx = sum(q[0] for q in final[j]) / 4
        cy = sum(q[1] for q in final[j]) / 4
        cz = sum(q[2] for q in final[j]) / 4
        return [(cx + (q[0] - cx) * .6, cy + (q[1] - cy) * .6, cz + (q[2] - cz) * .6) for q in final[j]]
    verts = [narrow(min(j, lead))[c] for j in range(n) for c in range(4)]
    faces = []
    for j in range(n - 1):
        for c in range(4):
            k, kn = j * 4 + c, j * 4 + (c + 1) % 4
            faces.append((k, kn, kn + 4, k + 4))
    faces.append((3, 2, 1, 0))
    last = (n - 1) * 4
    faces.append((last, last + 1, last + 2, last + 3))
    band = mesh(scene, "Atmospheric river band", verts, faces, mat, target)
    for poly in band.data.polygons:
        poly.use_smooth = True
    band.shape_key_add(name="Basis")
    opening = band.shape_key_add(name="Opening widen", from_mix=False)
    for j in range(n):
        for c in range(4):
            opening.data[j * 4 + c].co = final[min(j, lead)][c]
    open_s = stagger("p", 0.0, stall_at * .3)
    drive(opening, "value", prog.control, f"({open_s})**2*(3-2*{open_s})")
    # Station windows lengthen towards the coast: the head visibly decelerates into the stall.
    weights = [1 + 1.8 * (k / (n - 1)) ** 2 for k in range(lead + 1, n)]
    total = sum(weights)
    t = 0.0
    for k in range(lead + 1, n):
        win = stall_at * weights[k - lead - 1] / total
        key = band.shape_key_add(name=f"Head station {k}", from_mix=False)
        for j in range(k, n):
            for c in range(4):
                d = [final[k][c][i] - final[k - 1][c][i] for i in range(3)]
                co = key.data[j * 4 + c].co
                key.data[j * 4 + c].co = (co[0] + d[0], co[1] + d[1], co[2] + d[2])
        drive(key, "value", prog.control, stagger("p", t, win * 1.5 if t + win * 1.5 <= 1 else win))
        t += win
    # Pile-up: the last quarter of the band swells once it is parked.
    pile = band.shape_key_add(name="Stalled pile-up", from_mix=False)
    for j in range(int(n * .75), n):
        swell = (j - n * .75) / (n * .25)
        for c in range(4):
            pile.data[j * 4 + c].co.z += thick * 1.2 * swell * (1 if c >= 2 else .2)
    pile_s = stagger("p", stall_at, 1 - stall_at)
    drive(pile, "value", prog.control, f"({pile_s})**2*(3-2*{pile_s})")

    # Towers over the landfall point, staggered, with a gentle overshoot and settle.
    rng = Random(params.get("seed", 11))
    hx, hy, hz = st[-1]
    tower_mat = params.get("tower_material") or material("Storm tower cloud", (.80, .83, .88), .95)
    count = params.get("towers", 7)
    height = params.get("tower_height", 1.6)
    for i in range(count):
        # Keep every tower root inside the band head (half width w_head / 2).
        ox, oy = rng.uniform(-w_head, w_head) * .3, rng.uniform(-w_head, w_head) * .3
        r = w_head * rng.uniform(.35, .6)
        puff = _puff(f"Storm tower {i}", r, i, tower_mat, target, scene)
        puff.location = (hx + ox, hy + oy, hz + thick * .3)
        s = stagger("p", stall_at + (1 - stall_at) * .6 * i / max(1, count - 1), (1 - stall_at) * .4)
        grow = f"(({s})**2*(3-2*({s}))+0.06*sin(pi*({s}))**2)"
        # Zero size until its window opens (after the head has parked), so nothing shows early.
        drive(puff, "scale", prog.control, f"{grow}", 0)
        drive(puff, "scale", prog.control, f"{grow}", 1)
        drive(puff, "scale", prog.control, f"{height / r * .5}*{grow}", 2)
    return prog.result()
