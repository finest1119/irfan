"""Muddy runoff advances as thin sheets along ground paths, joins, and can deepen
(WJH Ventura S05 ridge rivulets -> canyon torrent; S08 Calleguas Creek across PCH).

STATUS: CODE ONLY, UNTESTED (written 4 Dec 2026 on CPU while the Mac GPU rendered AJK G3;
revised 4 Dec 2026 after chief 3c: first threads already trickling at frame 1 (`primed`),
and the default silt material streams downstream along each sheet (`flow_speed`)).
Before any episode uses it: run alone in Blender, pass gate 3a (anim_lint) and 3b
(smoothness_qc), get the chief's 3c strip review, then register it in REGISTRY.md.

Target-local frame, metres, +Z up. Each path is a polyline of ground points (x, y, z);
the sheet rides `lift` above them. The wet front advances by staggered station shape
keys (the break/crack technique): every station behind the front is fully laid, the
front interpolates continuously between two stations, so there are no pops at any
subframe. Paths may start late (`starts`) so side rivulets reach a trunk path before the
trunk itself floods (joining). `deepen` raises the whole sheet after it has arrived,
for a road that goes from wet to covered.

Stages (0 / 25 / 50 / 75 / 100 %):
  dry ground / first threads run / threads join the trunk / trunk front reaches the end /
  sheet deepens and ripples settle
Contact: the front edge darkens the ground it crosses on the same frame (the sheet IS the
wetting edge; the builder may add a darker wet-ground decal under each path).

build(scene, target, frame_start, frame_end,
      paths=[[(x, y, z), ...], ...], widths=[(w0, w1), ...], starts=[0, .2, ...],
      span=.55, stations=24, lift=.012, deepen=0.0, deepen_start=.75,
      ripple=.006, primed=2, flow_speed=8.0, registry, region, material)
"""
import math

import bpy

from ..core import Progress, drive, material, mesh, stagger


def _resample(points, n):
    seg = [math.dist(points[i], points[i + 1]) for i in range(len(points) - 1)]
    total = sum(seg)
    if total <= 0:
        raise ValueError("overland path needs length")
    out, acc, k = [], 0.0, 0
    for s in range(n):
        target = total * s / (n - 1)
        while k < len(seg) - 1 and acc + seg[k] < target:
            acc += seg[k]
            k += 1
        t = 0 if seg[k] == 0 else min(1, (target - acc) / seg[k])
        a, b = points[k], points[k + 1]
        out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
    return out, total


def _silt_material(control, flow_speed):
    # Sediment streaks ride the flow: UV u is arc metres along each path, so scrolling the
    # noise along u reads as muddy water still moving after the front has passed.
    mat = bpy.data.materials.new("Silt runoff")
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = .15
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "Flow"
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 3.0, 1.0)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.0
    noise.inputs["Detail"].default_value = 4
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .3, .7
    ramp.color_ramp.elements[0].color = (.045, .032, .016, 1)
    ramp.color_ramp.elements[1].color = (.30, .225, .12, 1)
    link(uv.outputs["UV"], mapping.inputs["Vector"])
    link(mapping.outputs["Vector"], noise.inputs["Vector"])
    link(noise.outputs["Fac"], ramp.inputs["Fac"])
    link(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    curve = mapping.inputs["Location"].driver_add("default_value", 0)
    var = curve.driver.variables.new()
    var.name = "p"
    var.targets[0].id = control
    var.targets[0].data_path = '["progress"]'
    curve.driver.expression = f"-{flow_speed}*p"
    return mat


def build(scene, target, frame_start, frame_end, **params):
    paths = params.get("paths")
    if not paths:
        raise ValueError("flow/overland_sheet needs at least one path")
    n = params.get("stations", 24)
    widths = params.get("widths") or [(.15, .6)] * len(paths)
    starts = params.get("starts") or [0.0] * len(paths)
    span = params.get("span", .55)
    lift = params.get("lift", .012)
    deepen = params.get("deepen", 0.0)
    deepen_start = params.get("deepen_start", .75)
    ripple = params.get("ripple", .006)
    if n < 3 or not 0 < span <= 1 or any(not 0 <= s <= 1 - span + 1e-9 for s in starts):
        raise ValueError("stations >= 3 and every start + span must fit in 0..1")
    prog = Progress(scene, "flow/overland_sheet", frame_start, frame_end,
                    params.get("registry"), params.get("region"))
    mat = params.get("material") or _silt_material(prog.control, params.get("flow_speed", 8.0))
    primed_default = params.get("primed", 2)
    sheets = []
    for idx, (pts, (w0, w1), start) in enumerate(zip(paths, widths, starts)):
        st, total = _resample(pts, n)
        final = []
        for j, (x, y, z) in enumerate(st):
            a, b = st[max(0, j - 1)], st[min(n - 1, j + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            norm = math.hypot(dx, dy) or 1
            w = (w0 + (w1 - w0) * j / (n - 1)) / 2
            # Rounded front: the last two stations taper so the head reads as a lobe.
            px, py = -dy / norm * w, dx / norm * w
            final.append(((x - px, y - py, z + lift), (x, y, z + lift * 1.6), (x + px, y + py, z + lift)))
        # A path that starts with the shot is already trickling over its first `primed`
        # stations at frame 1; a late path starts collapsed onto station 0 with a narrow mouth.
        primed = min(primed_default, n - 2) if start == 0 else 0
        x0, y0, z0 = st[0]
        verts = []
        for j in range(n):
            for c in range(3):
                if primed:
                    verts.append(final[min(j, primed)][c])
                else:
                    fx, fy, fz = final[0][c]
                    verts.append((x0 + (fx - x0) * .2, y0 + (fy - y0) * .2, fz))
        faces = []
        for j in range(n - 1):
            for c in range(2):
                k = j * 3 + c
                faces.append((k, k + 1, k + 4, k + 3))
        sheet = mesh(scene, f"Runoff sheet {idx}", verts, faces, mat, target)
        for poly in sheet.data.polygons:
            poly.use_smooth = True
        uvs = sheet.data.uv_layers.new(name="Flow")
        for loop in sheet.data.loops:
            j, c = divmod(loop.vertex_index, 3)
            w = (w0 + (w1 - w0) * j / (n - 1)) / 2
            uvs.data[loop.index].uv = (total * j / (n - 1), (c - 1) * w)
        sheet.shape_key_add(name="Basis")
        # Mouth opens to full width first, then the front marches station by station.
        step = span / (n - 1 - primed)
        if not primed:
            mouth = sheet.shape_key_add(name="Mouth", from_mix=False)
            for j in range(n):
                for c in range(3):
                    mouth.data[j * 3 + c].co = final[0][c]
            drive(mouth, "value", prog.control, stagger("p", start, step * 1.5))
        for k in range(primed + 1, n):
            key = sheet.shape_key_add(name=f"Front station {k}", from_mix=False)
            for j in range(n):
                for c in range(3):
                    base = key.data[j * 3 + c].co
                    if j >= k:
                        d = [final[k][c][i] - final[k - 1][c][i] for i in range(3)]
                        key.data[j * 3 + c].co = (base[0] + d[0], base[1] + d[1], base[2] + d[2])
            # Overlap neighbouring stations by 60 % so the front speed never steps.
            drive(key, "value", prog.control, stagger("p", start + step * (k - 1 - primed), step * 1.6))
        if deepen:
            deep = sheet.shape_key_add(name="Deepen", from_mix=False)
            for v in deep.data:
                v.co.z += deepen
            drive(deep, "value", prog.control,
                  f"({stagger('p', deepen_start, 1 - deepen_start)})**2*(3-2*{stagger('p', deepen_start, 1 - deepen_start)})")
        if ripple:
            for label, wave, expr in (("Ripple crest", math.sin, "sin(6*pi*p)"),
                                      ("Ripple trough", math.cos, "cos(6*pi*p)")):
                rk = sheet.shape_key_add(name=label, from_mix=False)
                rk.slider_min = -1
                for j in range(n):
                    for c in range(3):
                        rk.data[j * 3 + c].co.z += ripple * wave(9 * j / (n - 1) + c)
                drive(rk, "value", prog.control, expr)
        sheets.append(sheet)
    result = prog.result()
    result.debris.extend([])  # sheets carry no particles; floating debris is the builder's job
    return result
