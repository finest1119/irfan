"""Quality v5 A/B on the DBT ED-01 pond pilot (read-only use of the v4 builder's scene).

The v4 builder (build_ed01_v4.py) prepares its timeline into out_v4/preview/timeline.blend. This script
opens that file IN MEMORY ONLY (it never saves) and renders the A/B from the wide beat
'Dari longkang ke kolam' (house, clay roof, gutters/downpipes, porch yard, road, concrete pond cut-away
with soil layers). Outputs go to ab_v5/ only.

  A      current look: the builder's own world, lights and AgX grade, rendered in EEVEE.
  B      the same scene upgraded with pipeline/quality: assetlib scans (apply_pbr) on plaster, roof,
         metal, uPVC, pond concrete, soil cut, asphalt and verge; an overcast HDRI; 5 library props on the
         porch/verge; and a deeper shadow floor (less world fill, lower cool bounce, AgX contrast).
  Bclip  B + a 6 s / 180-frame clip at 30 fps: a camera that never holds (eased arc + push), the inlet
         headwall arriving by grow_along (apply_pbr box mapping + Q_Clip on one object), then the pond
         water arriving by fill_from_lowest. Runs arrive.check_pops and probe.run_all, then renders.
  probe_base  the same clip camera / frozen visibility on the untouched scene, probe only (baseline).

Run (from anywhere; Blender 5.3):
  Blender -b out_v4/preview/timeline.blend -P ab_quality_v5.py -- --mode A --res 1080 1920 --out ab_v5/A_still.png
  Blender -b out_v4/preview/timeline.blend -P ab_quality_v5.py -- --mode B --res 1080 1920 --out ab_v5/B_still.png
  Blender -b out_v4/preview/timeline.blend -P ab_quality_v5.py -- --mode Bclip --res 540 960 --out ab_v5/B_frames
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "pipeline" / "quality"))
import assetlib as AL  # noqa: E402
import arrive  # noqa: E402
import probe  # noqa: E402

OUT = HERE / "ab_v5"
STILL_FRAME = 2010            # t = 83.7 s, inside the 'Dari longkang ke kolam' wide shot (78-84 s)
CLIP = (1837, 2016)           # 180 frames; the builder hides several FX at 2017, so the clip ends at 2016
CLIP_FPS = 30
PROBE_FRAMES = [1837, 1870, 1900, 1930, 1960, 2010]
POOL = "Storage between gauge and outlet"
INLET = ["Inlet headwall", "Cast inlet jamb", "Recessed form-tie plug", "Recessed form-tie plug.001",
         "Recessed form-tie plug.002", "Runoff below form tie", "Runoff below form tie.001"]


def log(*a):
    print("[ab_v5]", *a, flush=True)


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["A", "B", "Bclip", "probe_base"])
    ap.add_argument("--res", nargs=2, type=int, default=[1080, 1920])
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--out", required=True)
    ap.add_argument("--frame", type=int, default=STILL_FRAME)
    ap.add_argument("--range", nargs=2, type=int, help="render only this part of the clip")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-checks", action="store_true")
    ap.add_argument("--skip", default="", help="debug: comma list of B stages to skip (mats,sky,water,props)")
    # grade / sky (B)
    ap.add_argument("--hdri", default="overcast_soil")
    ap.add_argument("--hdri-rot", type=float, default=110.0)
    ap.add_argument("--hdri-strength", type=float, default=0.35)
    ap.add_argument("--bg-strength", type=float, default=0.6)
    ap.add_argument("--look", default="AgX - High Contrast")
    ap.add_argument("--exposure", type=float, default=0.4)
    ap.add_argument("--fill-scale", type=float, default=0.25, help="'Cool bounce into the cut' energy factor")
    ap.add_argument("--key-scale", type=float, default=1.0)
    ap.add_argument("--water", default="rt", choices=["none", "rt", "murky"],
                    help="EEVEE water: rt = raytraced refraction only; murky = + less transmission (silty)")
    # clip camera
    ap.add_argument("--arc", type=float, default=24.0, help="total yaw sweep in degrees")
    ap.add_argument("--push", type=float, default=0.40, help="fractional dolly-in over the clip")
    return ap.parse_args(argv)


# ------------------------------------------------------------------ shared render settings (A == B)
def render_settings(scene, w, h, samples):
    AL.use_eevee(scene, samples=samples)
    ee = scene.eevee
    for attr, val in (("use_raytracing", True), ("use_shadows", True), ("use_gtao", True),
                      ("shadow_ray_count", 2), ("shadow_step_count", 8)):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except Exception:
                pass
    scene.render.use_simplify = False          # the preview timeline carries simplify + 512 px textures
    scene.render.use_motion_blur = False
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    ims = scene.render.image_settings
    ims.file_format, ims.color_mode, ims.color_depth = "PNG", "RGB", "8"
    log("engine", scene.render.engine, "samples", samples, "res", w, h, "simplify off, motion blur off, raytracing on")


# ------------------------------------------------------------------ B: scanned materials
def _lin(hexs):
    h = hexs.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]


def _tint_for(hexs, scan_mean=0.30, cap=1.0):
    """Multiply tint that lands a ~scan_mean albedo scan on the builder's original colour."""
    return tuple(min(cap, v / scan_mean) for v in _lin(hexs))


# original material name -> (library texture, apply_pbr kwargs). Story colours kept via tint.
def material_map():
    m = {
        "Limewash on cement render": ("painted_plaster_wall", dict(scale=1.0, tint=_tint_for("ded7bb", 0.55), wear=0.35)),
        "Folded zinc • spangle, brushing and rain film": ("metal_plate", dict(scale=1.0, tint=(0.85, 0.88, 0.88), wetness=0.3)),
        "Chalked grey rainwater uPVC": ("weathered_pvc_tank", dict(scale=1.0, tint=_tint_for("b9c0b8", 0.45), wear=0.25)),
        # "concrete_floor_02" and ".001" (pond walls/slab/inlet headwall) are deliberately KEPT: it is already a scan and carries the builder's
        # wet-witness band at the peak water level, a story cue that a plain apply_pbr would erase.
        "aerial_asphalt_01": ("asphalt_02", dict(scale=1.0, tint=(0.80, 0.82, 0.85), wetness=0.5)),
        "aerial_grass_rock": ("sparse_grass", dict(scale=1.0)),
        "excavated_soil_wall.001": ("red_laterite_soil_stones", dict(scale=1.0)),       # lateritic subsoil
        "excavated_soil_wall.003": ("brown_mud_02", dict(scale=1.0, wetness=0.3)),       # topsoil
        "excavated_soil_wall.004": ("brown_mud_02", dict(scale=0.8, wetness=0.7)),       # wet silty clay
        "excavated_soil_wall.002": ("rocks_ground_02", dict(scale=1.0)),                 # weathered parent rock
        "excavated_soil_wall": ("dirt_floor", dict(scale=1.0, wetness=0.3)),             # fill / shoulder / bank
    }
    for hx in ("85533f", "89513e", "814d3e", "694a3e"):                                  # modelled clay pantiles
        m["Oxide clay " + hx] = ("dirty_concrete", dict(scale=0.6, tint=_tint_for(hx, 0.34), wear=0.5))
    return m


def upgrade_materials(scene):
    mp = material_map()
    cache, n_slots, n_mats = {}, 0, 0
    for o in scene.objects:
        if o.type != "MESH":
            continue
        for i, sl in enumerate(o.material_slots):
            if sl.material is None or sl.material.name not in mp:
                continue
            tex, kw = mp[sl.material.name]
            ws = AL._world_scale(o)
            key = (sl.material.name, tuple(round(x, 3) for x in ws))
            if key in cache:
                if sl.link == "OBJECT":
                    sl.material = cache[key]
                else:
                    o.data.materials[i] = cache[key]
            else:
                if sl.link == "OBJECT":   # apply_pbr writes mesh slots; keep the object link
                    mat = AL.apply_pbr(o, tex, slot=i, name="B_%s_%s" % (tex, sl.material.name[:18]), **kw)
                    sl.material = mat
                else:
                    mat = AL.apply_pbr(o, tex, slot=i, name="B_%s_%s" % (tex, sl.material.name[:18]), **kw)
                cache[key] = mat
                n_mats += 1
            n_slots += 1
    log("apply_pbr: %d slots upgraded with %d materials" % (n_slots, n_mats))
    return n_slots


# ------------------------------------------------------------------ B: sky + grade
def sky_and_grade(scene, a):
    AL.set_hdri(a.hdri, strength=a.hdri_strength, rotation_deg=a.hdri_rot, background_strength=a.bg_strength,
                scene=scene)
    for ob in scene.objects:
        if ob.type != "LIGHT":
            continue
        if ob.name.startswith("Cool bounce into the cut"):
            ob.data.energy *= a.fill_scale
        elif ob.name.startswith("Sunlit break across the street"):
            ob.data.energy *= a.key_scale
    # keep the builder's own visible sky (camera rays) while the overcast HDRI lights the scene:
    # overcast_soil's horizon is bare soil, which reads as a muddy band above the roofline
    sky = next((r / "hdri" / "kloofendal_48d_partly_cloudy_2k.hdr" for r in
                (REPO / "assets/polyhaven", REPO / "assets/cc0/polyhaven")
                if (r / "hdri" / "kloofendal_48d_partly_cloudy_2k.hdr").is_file()), None)
    nt = scene.world.node_tree
    mix = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeMixShader"), None)
    if sky is not None and mix is not None and mix.inputs[2].is_linked:
        cam_bg = mix.inputs[2].links[0].from_node
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(sky), check_existing=True)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value.z = 1.88          # the builder's sky rotation
        nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], mp.inputs[0])
        nt.links.new(mp.outputs[0], env.inputs[0])
        nt.links.new(env.outputs["Color"], cam_bg.inputs["Color"])
        log("visible sky: builder's kloofendal_48d_partly_cloudy (camera rays only)")
    vs = scene.view_settings
    vs.view_transform = "AgX"
    vs.look = a.look
    vs.exposure = a.exposure
    log("sky %s strength %.2f bg %.2f rot %.0f | look '%s' exposure %.2f | fill x%.2f key x%.2f"
        % (a.hdri, a.hdri_strength, a.bg_strength, a.hdri_rot, a.look, a.exposure, a.fill_scale, a.key_scale))


# ------------------------------------------------------------------ B: EEVEE water
WATER_MATS = ("Detained water with suspended silt", "Shallow silted channel")


def eevee_water(mode):
    """The builder's water is tuned for Cycles (transmission 0.94-0.96 + volume absorption). In EEVEE it renders
    nearly clear, so the silty pond reads as empty. B: raytraced refraction and, for 'murky', a lower
    transmission so the suspended silt reads (the story calls it detained water with suspended silt)."""
    if mode == "none":
        return
    for nm in WATER_MATS:
        m = bpy.data.materials.get(nm)
        if m is None:
            continue
        if hasattr(m, "use_raytrace_refraction"):
            m.use_raytrace_refraction = True
        if mode == "murky":
            p = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
            sock = p.inputs["Transmission Weight"] if p else None
            if sock is not None:
                if sock.is_linked:   # the section mix: scale its output
                    src = sock.links[0].from_socket
                    mul = m.node_tree.nodes.new("ShaderNodeMath")
                    mul.operation = "MULTIPLY"
                    mul.inputs[1].default_value = 0.55
                    m.node_tree.links.new(src, mul.inputs[0])
                    m.node_tree.links.new(mul.outputs[0], sock)
                else:
                    sock.default_value *= 0.55
    log("EEVEE water:", mode)


# ------------------------------------------------------------------ B: props
PROPS = [  # (model, x, y, yaw_deg, scale): porch of the house nearest the pond, and the verge beside the pond
    ("plastic_monobloc_chair_01", -2.25, 8.2, 200.0, 1.0),
    ("exterior_aircon_unit", -0.98, 9.02, 0.0, 0.85),
    ("potted_plant_02", 2.2, 8.9, 15.0, 1.0),
    ("wooden_bucket_01", 0.62, 7.62, 30.0, 1.0),
    ("boulder_01", -3.75, 1.35, 35.0, 0.55),
]


def _ground_z(scene, x, y, top=1.6):   # below the porch roof
    deps = bpy.context.evaluated_depsgraph_get()
    ok, loc, _n, obj, _d = probe._ray(scene, deps, Vector((x, y, top)), Vector((0, 0, -1)), 12.0)
    return (loc.z, obj.name) if ok else (0.0, None)


def add_props(scene):
    roots, ground = [], {}
    for mid, x, y, yaw, sc in PROPS:
        z, on = _ground_z(scene, x, y)
        r = AL.append_model(mid, location=(x, y, z), rotation=(0, 0, yaw), scale=sc, name="B_prop_" + mid)
        roots.append(r)
        ground[r.name] = z    # measured before the prop exists (a later ray would hit the prop itself)
        log("prop %-26s at (%.2f, %.2f, %.3f) on %s" % (mid, x, y, z, on))
    arrive._sync(scene)
    # settle each prop on its support: lift/lower the root so its lowest mesh point meets the ray hit
    deps = bpy.context.evaluated_depsgraph_get()
    for r in roots:
        lo, hi = arrive.world_bbox(r, scene, deps)
        r.location.z += (ground[r.name] - lo.z)
    arrive._sync(scene)
    return roots


# ------------------------------------------------------------------ clip setup
def freeze_visibility(scene, frame):
    """The builder keys hide_render on FX (runoff, catchlights, riprap). Freeze them at `frame` in memory so
    the 6 s A/B clip has no visibility toggles of its own (logged)."""
    from bpy_extras import anim_utils
    n = 0
    for o in scene.objects:
        ad = o.animation_data
        if not ad or not ad.action:
            continue
        bag = anim_utils.animdata_get_channelbag_for_assigned_slot(ad)
        if bag is None:
            continue
        for fc in list(bag.fcurves):
            if fc.data_path == "hide_render":
                v = fc.evaluate(frame)
                bag.fcurves.remove(fc)
                o.hide_render = v > 0.5
                n += 1
    log("froze %d hide_render curves at frame %d" % (n, frame))


def clip_camera(scene, a):
    scene.frame_set(STILL_FRAME)
    base = scene.camera
    tgt_obj = next((c.target for c in base.constraints if c.type == "TRACK_TO"), None)
    target = tgt_obj.matrix_world.translation.copy() if tgt_obj else base.matrix_world.translation + \
        base.matrix_world.to_quaternion() @ Vector((0, 0, -15))
    for m in scene.timeline_markers:   # markers bind cameras; unbind them (in memory) for the clip camera
        m.camera = None
    cd = base.data.copy()
    cd.name = "B clip lens"
    cam = bpy.data.objects.new("B clip camera", cd)
    scene.collection.objects.link(cam)
    aim = bpy.data.objects.new("B clip aim", None)
    scene.collection.objects.link(aim)
    con = cam.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
    cd.dof.focus_object = aim
    off0 = base.matrix_world.translation - target
    f0, f1 = CLIP
    n = f1 - f0
    for f in range(f0, f1 + 1):
        t = (f - f0) / n
        u = 0.6 * t + 0.4 * (3 * t * t - 2 * t * t * t)         # eased, but never at rest (end speed 0.6x mean)
        yaw = math.radians(a.arc * (0.5 - u))                   # arc right-to-left around the pond
        dist = 1.0 + a.push * (0.5 - u)                         # slow push in
        rot = Vector((off0.x * math.cos(yaw) - off0.y * math.sin(yaw),
                      off0.x * math.sin(yaw) + off0.y * math.cos(yaw), off0.z * (1.0 - 0.06 * (u - 0.5))))
        cam.location = target + rot * dist
        cam.keyframe_insert("location", frame=f)
        aim.location = target + Vector((0.0, 0.25 * (u - 0.5), -0.35 * (u - 0.5)))
        aim.keyframe_insert("location", frame=f)
    for ob in (cam, aim):
        for fc in arrive._fcurves(ob):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    cam["q_airborne"] = True
    scene.camera = cam
    log("clip camera: arc %.1f deg, push %.0f%%, target (%.2f, %.2f, %.2f)" % (a.arc, 100 * a.push, *target))
    return cam


def arrivals(scene):
    f0, f1 = CLIP
    # 1) the inlet headwall rises out of its footing (Q_Clip);
    #    its small embedded parts start growing when the rising cut reaches them (the wall keeps the builder's
    #    box-mapped scan; the apply_pbr + grow_along contract was checked by a separate headless render: pipeline/quality/_selftest/pbr_grow_f21.png)
    wall = bpy.data.objects["Inlet headwall"]
    w0, wdur = f0 + 8, 42
    arrive.grow_along(wall, w0, wdur, axis="Z", space="WORLD")
    lo_w, hi_w = arrive.world_bbox(wall, scene)
    grown = [wall.name]
    for nm in INLET[1:]:
        o = bpy.data.objects.get(nm)
        if o is None or o.type != "MESH":
            continue
        lo, hi = arrive.world_bbox(o, scene)
        frac = max(0.0, min(1.0, (lo.z - lo_w.z) / max(hi_w.z - lo_w.z, 1e-3)))
        # SINE in-out: invert roughly so the part starts as the cut passes its base
        s = math.acos(1 - 2 * frac) / math.pi
        start = int(round(w0 + s * wdur))
        arrive.grow_along(o, start, 10, axis="Z", space="WORLD")
        o["q_contact_ok"] = [wall.name]
        grown.append(o.name)
    # 2) the pond water arrives by filling from its lowest point (after the wall is up)
    pool = bpy.data.objects[POOL]
    arrive.fill_from_lowest(pool, w0 + wdur + 4, 66)
    log("arrivals: grow_along %s (f%d-%d); fill_from_lowest '%s' (f%d-%d)"
        % (grown, w0, w0 + wdur, POOL, w0 + wdur + 4, w0 + wdur + 70))
    return grown


def builder_fx(scene):
    """Pre-existing builder FX that move by drivers / looping keys (not part of this A/B)."""
    names = []
    for o in scene.objects:
        ad = o.animation_data
        if o.type == "MESH" and ad and len(ad.drivers):
            names.append(o.name)
    return names


def run_checks(scene, tag, pops=True):
    OUT.mkdir(exist_ok=True)
    res = {}
    if pops:
        t = time.time()
        rep = arrive.check_pops(scene, CLIP[0], CLIP[1], report_path=str(OUT / ("check_pops_%s_raw.json" % tag)),
                                verbose=True)
        fx = builder_fx(scene)
        rep2 = arrive.check_pops(scene, CLIP[0], CLIP[1], whitelist_objects=fx,
                                 report_path=str(OUT / ("check_pops_%s_fx_whitelisted.json" % tag)), verbose=True)
        res["check_pops_raw"] = {"pass": rep["pass"], "flagged": sorted(rep["flagged"])}
        res["check_pops_fx_whitelisted"] = {"pass": rep2["pass"], "flagged": sorted(rep2["flagged"]),
                                            "whitelisted_builder_fx": len(fx)}
        res["check_pops_s"] = round(time.time() - t, 1)
    t = time.time()
    pr = probe.run_all(scene, frames=PROBE_FRAMES, report_path=str(OUT / ("probe_%s.json" % tag)), verbose=False)
    res["probe"] = {"pass": pr["pass"], **{k: (v if len(v) < 60 else v[:60] + ["... %d total" % len(v)])
                                          for k, v in pr["summary"].items()},
                    "n_floating": len(pr["summary"]["floating_objects"]),
                    "n_pairs": len(pr["summary"]["interpenetrating_pairs"])}
    res["probe_s"] = round(time.time() - t, 1)
    (OUT / ("checks_%s.json" % tag)).write_text(json.dumps(res, indent=1))
    log("checks %s:" % tag, json.dumps(res)[:1500])
    return res


# ------------------------------------------------------------------ main
def main():
    a = parse()
    scene = bpy.context.scene
    t0 = time.time()
    out = Path(a.out)
    if not out.is_absolute():
        out = HERE / out
    if a.mode in ("B", "Bclip"):
        skip = set(a.skip.split(","))
        if "mats" not in skip:
            upgrade_materials(scene)
        if "sky" not in skip:
            sky_and_grade(scene, a)
        if "water" not in skip:
            eevee_water(a.water)
        if "props" not in skip:
            add_props(scene)
    if a.mode in ("Bclip", "probe_base"):
        scene.render.fps, scene.render.fps_base = CLIP_FPS, 1.0
        freeze_visibility(scene, STILL_FRAME)
        render_settings(scene, *a.res, a.samples)   # camera frame solving needs the final aspect
        clip_camera(scene, a)
        scene.frame_start, scene.frame_end = CLIP
        if a.mode == "Bclip":
            arrivals(scene)
        if not a.no_checks:
            run_checks(scene, "B" if a.mode == "Bclip" else "base", pops=(a.mode == "Bclip"))
        if a.mode == "probe_base" or a.no_render:
            log("done in %.0f s" % (time.time() - t0))
            return
        out.mkdir(parents=True, exist_ok=True)
        if a.range:
            scene.frame_start, scene.frame_end = a.range
        scene.render.filepath = str(out / "f_")
        t = time.time()
        bpy.ops.render.render(animation=True)
        n = scene.frame_end - scene.frame_start + 1
        log("rendered %d frames in %.0f s (%.1f s/frame)" % (n, time.time() - t, (time.time() - t) / n))
        return
    render_settings(scene, *a.res, a.samples)
    scene.frame_set(a.frame)
    out.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out)
    if a.no_render:
        return
    t = time.time()
    bpy.ops.render.render(write_still=True)
    log("%s still f%d (%s) rendered in %.1f s (total %.0f s)" % (a.mode, a.frame, scene.camera.name,
                                                                 time.time() - t, time.time() - t0))


main()
