"""Quality v5, method 1: real scanned materials, real HDRI skies and real props inside Blender.

Library: pipeline/quality/library.json (curated Poly Haven CC0 set). Files: assets/polyhaven/library/ (gitignored),
downloaded by `python pipeline/quality/fetch_library.py [--only ID]`.

Use from any builder script (Blender 4.2+ / 5.x, macOS Metal or Windows CUDA/OptiX):

    import sys, pathlib
    sys.path.insert(0, str(REPO_ROOT / "pipeline" / "quality"))
    import assetlib as AL
    AL.set_hdri("overcast_soil", strength=1.0, rotation_deg=40)
    AL.apply_pbr(ground, "brown_mud_02")                       # box mapping in real-world metres
    AL.apply_pbr(wall, "concrete_wall_007", wear=0.4, wetness=0.3)
    plant = AL.append_model("potted_plant_01", location=(1, 0, 0), rotation=(0, 0, 30))
    AL.list_assets("texture", "concrete")                      # -> ['concrete_floor_01', ...]

Conventions
- apply_pbr `scale`: 1.0 = the scan's real size (library real_size_m, e.g. a 2 m x 2 m soil patch); 2.0 = pattern
  twice as large. Box mapping follows the object's scale, so a scaled cube keeps metre-true texture.
  With projection='uv', UVs are multiplied by 1/scale (scale 0.25 = 4 repeats across the UV square).
- Relief: displacement is BUMP by default (EEVEE-safe, no subdivision, VRAM-light). Box mapping drives the bump from
  the height (disp) map, because a tangent-space normal map does not match box-projected coordinates; with real UVs
  the nor_gl map is used too. displacement='true' wires real displacement (Cycles + a subdivided mesh only).
- Rotation arguments are in degrees.
- Run headless self-test:
    Blender -b --factory-startup --python pipeline/quality/assetlib.py -- --selftest
"""
import json
import math
import os
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("ASSETLIB_ROOT") or HERE.parent.parent)   # repo root (Mac or C:\Users\fines\irfan-bm)
LIBRARY_JSON = HERE / "library.json"
FETCH_HINT = "python pipeline/quality/fetch_library.py --only %s"

_LIB = None
_MODEL_SRC = {}   # model_id -> list of source objects of the first import (reused for later instances)


class AssetMissing(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------------ library
def _library():
    global _LIB
    if _LIB is None:
        if not LIBRARY_JSON.exists():
            raise AssetMissing("library.json not found at %s" % LIBRARY_JSON)
        data = json.loads(LIBRARY_JSON.read_text(encoding="utf-8"))
        _LIB = {e["id"]: e for e in data["assets"]}
    return _LIB


def _path(f):
    return ROOT.joinpath(*f["path"].split("/"))


def _entry(asset_id, kind):
    lib = _library()
    e = lib.get(asset_id)
    if e is None:
        near = [k for k, v in lib.items() if v["kind"] == kind and (asset_id.lower() in k.lower())]
        raise AssetMissing("'%s' is not in pipeline/quality/library.json (kind %s)%s. See list_assets('%s')."
                           % (asset_id, kind, "; close: %s" % near if near else "", kind))
    if e["kind"] != kind:
        raise AssetMissing("'%s' is a %s, not a %s" % (asset_id, e["kind"], kind))
    missing = [f["path"] for f in e.get("files", []) if not _path(f).exists()]
    if missing or not e.get("files"):
        raise AssetMissing("asset '%s' is not downloaded (%d file(s) missing under %s). Run from the repo root:\n    %s"
                           % (asset_id, len(missing), ROOT, FETCH_HINT % asset_id))
    return e


def _maps(e):
    return {f["map"]: _path(f) for f in e["files"] if f["map"] not in ("include",)}


def list_assets(kind=None, tag=None, installed=False):
    """Ids in the library, filtered by kind ('texture'|'hdri'|'model') and a tag substring; optionally only on disk."""
    out = []
    for aid, e in _library().items():
        if kind and e["kind"] != kind:
            continue
        if tag and not any(tag.lower() in t.lower() for t in e.get("tags", [])) and tag.lower() not in aid.lower():
            continue
        if installed and not all(_path(f).exists() for f in e.get("files", [])):
            continue
        out.append(aid)
    return out


def asset_info(asset_id):
    return dict(_library()[asset_id])


# ------------------------------------------------------------------------------------------------ helpers
def _image(path, data=False):
    img = bpy.data.images.load(str(path), check_existing=True)
    if data:
        img.colorspace_settings.name = "Non-Color"
    if not img.size[0]:
        raise AssetMissing("unreadable image %s; re-fetch with %s" % (path, FETCH_HINT % path.parent.name))
    return img


def _rgb(c):
    if isinstance(c, str):
        h = c.lstrip("#")
        c = tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
        c = tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)   # sRGB hex -> linear
    return (float(c[0]), float(c[1]), float(c[2]), 1.0)


def _mix_rgb(nt, blend, fac, a, b):
    """ShaderNodeMix in RGBA mode; a/b are sockets or RGBA tuples. Returns the colour output socket."""
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type, n.blend_type = "RGBA", blend
    if isinstance(fac, (int, float)):
        n.inputs[0].default_value = fac
    else:
        nt.links.new(fac, n.inputs[0])
    for sock, v in ((n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, tuple):
            sock.default_value = v
        else:
            nt.links.new(v, sock)
    return n.outputs[2]


def _math(nt, op, a, b=None, c=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _node_tree(idblock):
    if idblock.node_tree is None:   # Blender 4.x: node trees are created by use_nodes
        idblock.use_nodes = True
    return idblock.node_tree


def _world_scale(obj):
    """World scale from the parent chain, without relying on a possibly stale matrix_world
    (objects parented/scaled by Python since the last depsgraph update)."""
    m = obj.matrix_basis.copy()
    o = obj
    while o.parent is not None:
        m = o.parent.matrix_basis @ o.matrix_parent_inverse @ m
        o = o.parent
    return m.to_scale()


def _set_render_method(mat, cutout):
    if hasattr(mat, "surface_render_method"):        # 4.2+
        mat.surface_render_method = "DITHERED"
    elif cutout:
        mat.blend_method = "HASHED"


# ------------------------------------------------------------------------------------------------ apply_pbr
def apply_pbr(obj, tex_id, scale=1.0, projection="box", tint=None, wear=0.0, wetness=0.0,
              displacement="bump", bump_strength=1.0, box_blend=0.2, slot=None, name=None):
    """Give `obj` a scanned PBR material from the library. Returns the material.

    tint: RGB tuple (linear 0..1) or '#rrggbb' multiplied into the albedo.
    wear: 0..1 grime/scuff layer (darker, rougher noise patches).
    wetness: 0..1 darkens the albedo and drops roughness (wet concrete/soil after rain).
    slot: material slot index to replace; None replaces every slot (or adds one).
    """
    e = _entry(tex_id, "texture")
    maps = _maps(e)
    if projection not in ("box", "uv"):
        raise ValueError("projection must be 'box' or 'uv'")
    if projection == "uv" and (obj.type != "MESH" or not obj.data.uv_layers):
        print("[assetlib] %s has no UVs; using box mapping for %s" % (obj.name, tex_id))
        projection = "box"
    tile = e.get("real_size_m") or [2.0, 2.0]
    tile_m = max(0.05, float(tile[0]) * float(scale))

    mat = bpy.data.materials.new(name or "PBR_%s" % tex_id)
    nt = _node_tree(mat)
    N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    L.new(bsdf.outputs[0], out.inputs["Surface"])

    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    if projection == "box":
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        s = _world_scale(obj)   # v5 audit fix: include parent scale (glTF children, parented parts)
        mp.inputs["Scale"].default_value = (s[0] / tile_m, s[1] / tile_m, s[2] / tile_m)
    else:
        L.new(tc.outputs["UV"], mp.inputs["Vector"])
        inv = 1.0 / max(1e-4, float(scale))
        mp.inputs["Scale"].default_value = (inv, inv, inv)

    def tex(key, data=True):
        t = N.new("ShaderNodeTexImage")
        t.image = _image(maps[key], data=data)
        if projection == "box":
            t.projection, t.projection_blend = "BOX", box_blend
        L.new(mp.outputs[0], t.inputs["Vector"])
        return t

    # albedo (+ tint, wear, wetness)
    col = tex("diff", data=False).outputs["Color"]
    if tint is not None:
        col = _mix_rgb(nt, "MULTIPLY", 1.0, col, _rgb(tint))

    # roughness / metal (separate maps, or packed ARM: R=AO, G=rough, B=metal)
    metal = None
    if "rough" in maps:
        rough = tex("rough").outputs["Color"]
        rough = _math(nt, "ADD", rough, 0.0)   # colour -> float
    else:
        sep = N.new("ShaderNodeSeparateColor")
        L.new(tex("arm").outputs["Color"], sep.inputs[0])
        rough, metal = sep.outputs[1], sep.outputs[2]
    if "metal" in maps:
        metal = tex("metal").outputs["Color"]
    if metal is not None:
        L.new(metal, bsdf.inputs["Metallic"])

    if wear > 0:
        noise = N.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 3.0
        noise.inputs["Detail"].default_value = 6.0
        L.new(mp.outputs[0], noise.inputs["Vector"])
        mask = N.new("ShaderNodeMapRange")
        mask.inputs["From Min"].default_value = 0.62 - 0.22 * wear
        mask.inputs["From Max"].default_value = 0.70 - 0.12 * wear
        L.new(noise.outputs["Fac"], mask.inputs["Value"])
        m = _math(nt, "MULTIPLY", mask.outputs["Result"], min(1.0, 0.35 + 0.65 * wear))
        grime = _mix_rgb(nt, "MULTIPLY", 1.0, col, (0.42, 0.36, 0.30, 1.0))
        col = _mix_rgb(nt, "MIX", m, col, grime)
        rough = _math(nt, "MULTIPLY_ADD", m, 0.18, rough)
    if wetness > 0:
        col = _mix_rgb(nt, "MULTIPLY", 1.0, col, (1 - 0.5 * wetness,) * 3 + (1.0,))
        rough = _math(nt, "MULTIPLY", rough, 1.0 - 0.85 * min(1.0, wetness))
        bsdf.inputs["Coat Weight"].default_value = 0.35 * wetness
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    L.new(col, bsdf.inputs["Base Color"])
    L.new(_math(nt, "MINIMUM", _math(nt, "MAXIMUM", rough, 0.0), 1.0), bsdf.inputs["Roughness"])

    # relief
    normal = None
    if projection == "uv":
        nm = N.new("ShaderNodeNormalMap")
        L.new(tex("nor_gl").outputs["Color"], nm.inputs["Color"])
        normal = nm.outputs["Normal"]
    height = tex("disp").outputs["Color"] if "disp" in maps else None
    if height is None and projection == "box":   # no height map: luminance of the albedo is a fair stand-in
        height = col
    if displacement == "true" and height is not None:
        dn = N.new("ShaderNodeDisplacement")
        dn.inputs["Scale"].default_value = 0.02 * tile_m * bump_strength
        dn.inputs["Midlevel"].default_value = 0.5
        L.new(height, dn.inputs["Height"])
        L.new(dn.outputs[0], out.inputs["Displacement"])
        for holder in (mat, getattr(mat, "cycles", None)):
            if holder is not None and hasattr(holder, "displacement_method"):
                holder.displacement_method = "BOTH"
        if normal is not None:
            L.new(normal, bsdf.inputs["Normal"])
    else:
        if height is not None and displacement != "none":
            bump = N.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = min(1.0, 0.8 * bump_strength)
            bump.inputs["Distance"].default_value = 0.01 * tile_m * bump_strength
            L.new(height, bump.inputs["Height"])
            if normal is not None:
                L.new(normal, bump.inputs["Normal"])
            normal = bump.outputs["Normal"]
        if normal is not None:
            L.new(normal, bsdf.inputs["Normal"])
        for holder in (mat, getattr(mat, "cycles", None)):
            if holder is not None and hasattr(holder, "displacement_method"):
                holder.displacement_method = "BUMP"

    if obj.type in ("MESH", "CURVE", "SURFACE", "META", "FONT"):
        mats = obj.data.materials
        if slot is not None:
            while len(mats) <= slot:
                mats.append(None)
            mats[slot] = mat
        elif len(mats) == 0:
            mats.append(mat)
        else:
            for i in range(len(mats)):
                mats[i] = mat
    mat["assetlib"] = tex_id
    return mat


# ------------------------------------------------------------------------------------------------ set_hdri
def set_hdri(hdri_id, strength=1.0, rotation_deg=0.0, background_strength=None, scene=None):
    """World = library HDRI. rotation_deg turns the sky (and its sun) about Z. background_strength (optional) sets
    what the camera sees separately from the light the HDRI casts (e.g. 0.6 for a calmer visible sky)."""
    e = _entry(hdri_id, "hdri")
    sc = scene or bpy.context.scene
    world = sc.world or bpy.data.worlds.new("World")
    sc.world = world
    nt = _node_tree(world)
    N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rotation_deg))
    env = N.new("ShaderNodeTexEnvironment")
    env.image = _image(_maps(e)["hdri"], data=False)
    L.new(tc.outputs["Generated"], mp.inputs["Vector"])
    L.new(mp.outputs[0], env.inputs["Vector"])
    bg = N.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    L.new(env.outputs["Color"], bg.inputs["Color"])
    out = N.new("ShaderNodeOutputWorld")
    if background_strength is None:
        L.new(bg.outputs[0], out.inputs["Surface"])
    else:
        cam_bg = N.new("ShaderNodeBackground")
        cam_bg.inputs["Strength"].default_value = background_strength
        L.new(env.outputs["Color"], cam_bg.inputs["Color"])
        lp = N.new("ShaderNodeLightPath")
        mix = N.new("ShaderNodeMixShader")
        L.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
        L.new(bg.outputs[0], mix.inputs[1])
        L.new(cam_bg.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
    world["assetlib"] = hdri_id
    return world


# ------------------------------------------------------------------------------------------------ append_model
def _fix_cutouts(model_dir, mats):
    """Poly Haven's glTF ships leaf cards as JPG; wire the separate *_alpha map (or key the black background)."""
    tex_dir = model_dir / "textures"
    for m in mats:
        if m is None or m.node_tree is None:
            continue
        N, L = m.node_tree.nodes, m.node_tree.links
        p = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
        if p is None or not p.inputs["Base Color"].is_linked:
            continue
        src = p.inputs["Base Color"].links[0].from_node
        img = getattr(src, "image", None)
        if img is None or ("_diff_" not in img.name and "_diff_" not in os.path.basename(img.filepath)):
            continue
        base = os.path.basename(bpy.path.abspath(img.filepath)) or img.name
        alpha_path = tex_dir / base.replace("_diff_", "_alpha_")
        if alpha_path.exists():
            at = N.new("ShaderNodeTexImage")
            at.image = _image(alpha_path, data=True)
            if src.inputs["Vector"].is_linked:   # follow the same UV map / transform as the colour map
                L.new(src.inputs["Vector"].links[0].from_socket, at.inputs["Vector"])
            for lk in list(p.inputs["Alpha"].links):
                L.remove(lk)
            L.new(at.outputs["Color"], p.inputs["Alpha"])
            _set_render_method(m, True)
            m["assetlib_alpha"] = alpha_path.name
        elif any(k in base for k in ("leaves", "leaf", "grass")):
            sep = N.new("ShaderNodeSeparateColor")
            L.new(src.outputs["Color"], sep.inputs[0])
            mx = _math(m.node_tree, "MAXIMUM", _math(m.node_tree, "MAXIMUM", sep.outputs[0], sep.outputs[1]), sep.outputs[2])
            mr = N.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.035, 0.11
            L.new(mx, mr.inputs["Value"])
            for lk in list(p.inputs["Alpha"].links):
                L.remove(lk)
            L.new(mr.outputs["Result"], p.inputs["Alpha"])
            _set_render_method(m, True)
            m["assetlib_alpha"] = "black-key"


def _import_gltf(e):
    gltf = _maps(e)["gltf"]
    before = set(bpy.data.objects)
    before_mats = set(bpy.data.materials)
    res = bpy.ops.import_scene.gltf(filepath=str(gltf))
    if "FINISHED" not in res:
        raise RuntimeError("glTF import failed for %s (%s)" % (e["id"], gltf))
    new = [o for o in bpy.data.objects if o not in before]
    if not new:
        raise RuntimeError("glTF import of %s created no objects" % e["id"])
    _fix_cutouts(gltf.parent, [m for m in bpy.data.materials if m not in before_mats])
    return new


def append_model(model_id, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), scale=1.0, collection=None,
                 name=None):
    """Import a library glTF model; returns one root EMPTY (named after the model) that parents all its parts.
    rotation is XYZ Euler in degrees; scale is a float or (x, y, z). Later calls for the same model reuse its mesh
    and material data (linked duplicates), so ten crates cost one crate of memory."""
    e = _entry(model_id, "model")
    src = [o for o in _MODEL_SRC.get(model_id, []) if o.name in bpy.data.objects]
    if src:
        mapping = {}
        for o in src:
            c = o.copy()          # shares mesh/material data
            mapping[o] = c
        for o, c in mapping.items():
            c.parent = mapping.get(o.parent)
            if c.parent is not None:
                c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        new = list(mapping.values())
        target = collection or bpy.context.collection
        for c in new:
            target.objects.link(c)
    else:
        new = _import_gltf(e)
        _MODEL_SRC[model_id] = new
        if collection is not None:
            for o in new:
                for col in list(o.users_collection):
                    col.objects.unlink(o)
                collection.objects.link(o)
    root = bpy.data.objects.new(name or model_id, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.25
    (collection or (new[0].users_collection[0] if new[0].users_collection else bpy.context.collection)).objects.link(root)
    for o in new:
        if o.parent is None:
            mw = o.matrix_world.copy()
            o.parent = root
            o.matrix_world = mw
    root.location = location
    root.rotation_euler = tuple(math.radians(a) for a in rotation)
    root.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else tuple(scale)
    root["assetlib"] = model_id
    return root


def model_parts(root):
    """All descendant objects of an append_model() root (meshes etc.), for animation or probing."""
    return [o for o in root.children_recursive]


# ------------------------------------------------------------------------------------------------ engine
def use_eevee(scene=None, samples=32):
    """Pick EEVEE across versions: 'BLENDER_EEVEE_NEXT' (4.2-4.4) or 'BLENDER_EEVEE' (5.x)."""
    sc = scene or bpy.context.scene
    ids = [i.identifier for i in sc.render.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
    return sc.render.engine


# ------------------------------------------------------------------------------------------------ selftest
def _clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def _pixel_stats(png):
    img = bpy.data.images.load(str(png), check_existing=False)
    w, h = img.size
    px = [0.0] * (w * h * 4)
    img.pixels.foreach_get(px)
    n = w * h
    magenta = 0
    lum_sum = lum_sq = 0.0
    for i in range(0, len(px), 4):
        r, g, b = px[i], px[i + 1], px[i + 2]
        if r > 0.85 and b > 0.85 and g < 0.2:
            magenta += 1
        y = 0.2126 * r + 0.7152 * g + 0.0722 * b
        lum_sum += y
        lum_sq += y * y
    mean = lum_sum / n
    std = math.sqrt(max(0.0, lum_sq / n - mean * mean))
    bpy.data.images.remove(img)
    return {"w": w, "h": h, "magenta_frac": magenta / n, "luma_mean": mean, "luma_std": std}


def selftest():
    out_dir = HERE / "_selftest"
    out_dir.mkdir(exist_ok=True)
    png = out_dir / "assetlib.png"
    problems = []
    need = ["brown_mud_02", "concrete_floor_01", "metal_plate", "potted_plant_01", "noon_grass"]
    for aid in need:
        try:
            _entry(aid, _library()[aid]["kind"])
        except AssetMissing as ex:
            print(str(ex))
            print("SELFTEST FAIL: assets missing")
            return False

    _clear_scene()
    sc = bpy.context.scene
    print("[assetlib] engine:", use_eevee(sc, samples=32))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 540, 960, 100
    try:
        sc.view_settings.view_transform = "AgX"
    except Exception:
        pass

    set_hdri("noon_grass", strength=1.0, rotation_deg=60)

    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
    ground = bpy.context.object
    ground.name = "selftest_ground"
    m_ground = apply_pbr(ground, "brown_mud_02", scale=1.0)   # box mapping, real-world metres

    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.55, 0.35, 0.5))
    box = bpy.context.object
    box.name = "selftest_box"
    box.scale = (1.0, 1.0, 1.0)
    m_box = apply_pbr(box, "concrete_floor_01", scale=0.5, wear=0.5)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.25, -0.75, 0.2))
    plate = bpy.context.object
    plate.name = "selftest_plate"
    plate.scale = (0.8, 0.5, 0.4)
    plate.rotation_euler = (0, 0, math.radians(20))
    m_plate = apply_pbr(plate, "metal_plate", projection="uv")    # cube primitive has UVs -> normal-map path

    # v5 audit: box mapping must include PARENT scale (glTF children, parented parts)
    par = bpy.data.objects.new("selftest_scaled_parent", None)
    sc.collection.objects.link(par)
    par.scale = (2.0, 2.0, 2.0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -5))
    kid = bpy.context.object
    kid.name = "selftest_scaled_child"
    kid.parent = par
    m_kid = apply_pbr(kid, "concrete_floor_01")
    mp_kid = next(n for n in m_kid.node_tree.nodes if n.type == "MAPPING")
    want = 2.0 / max(0.05, float(_library()["concrete_floor_01"].get("real_size_m", [2.0])[0]))
    if abs(mp_kid.inputs["Scale"].default_value[0] - want) > 1e-4:
        problems.append("box mapping ignores parent scale (%.3f, want %.3f)"
                        % (mp_kid.inputs["Scale"].default_value[0], want))
    bpy.data.objects.remove(kid, do_unlink=True)
    bpy.data.objects.remove(par, do_unlink=True)

    plant = append_model("potted_plant_01", location=(0.75, 0.55, 0.0), rotation=(0, 0, 25))
    plant2 = append_model("potted_plant_01", location=(-1.3, -0.6, 0.0), rotation=(0, 0, 140), scale=0.8)
    parts = model_parts(plant)
    if not parts or not any(o.type == "MESH" for o in parts):
        problems.append("plant model has no mesh parts")
    if len(model_parts(plant2)) != len(parts):
        problems.append("second plant instance part count differs")
    else:
        shared = all(a.data is b.data for a, b in zip(sorted(parts, key=lambda o: o.name),
                                                       sorted(model_parts(plant2), key=lambda o: o.name))
                     if a.type == "MESH")
        if not shared:
            problems.append("second plant instance does not share mesh data")
    if not any(m.get("assetlib_alpha") for m in bpy.data.materials):
        problems.append("no foliage cut-out alpha was wired")

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 35
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = (0.2, -4.2, 2.3)
    target = bpy.data.objects.new("cam_target", None)
    sc.collection.objects.link(target)
    target.location = (0.0, 0.0, 0.45)
    con = cam.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    sc.camera = cam

    # every image the scene uses must have pixels
    for img in bpy.data.images:
        if img.type == "IMAGE" and img.source == "FILE" and img.users and not img.has_data:
            img.reload()
        if img.type == "IMAGE" and img.source == "FILE" and img.users and img.size[0] == 0:
            problems.append("image has no pixels: %s" % img.name)
    for m in (m_ground, m_box, m_plate):
        n_img = sum(1 for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image)
        if n_img < 3:
            problems.append("%s has only %d image maps" % (m.name, n_img))
    if not any(l.to_socket.name == "Metallic" for l in m_plate.node_tree.links):
        problems.append("metal_plate metal map not wired to Metallic")

    sc.render.filepath = str(png)
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    if not png.exists():
        print("SELFTEST FAIL: no render written")
        return False
    st = _pixel_stats(png)
    print("[assetlib] render %dx%d magenta=%.4f luma mean=%.3f std=%.3f"
          % (st["w"], st["h"], st["magenta_frac"], st["luma_mean"], st["luma_std"]))
    if (st["w"], st["h"]) != (540, 960):
        problems.append("render size %dx%d" % (st["w"], st["h"]))
    if st["magenta_frac"] > 0.001:
        problems.append("missing-texture magenta in %.2f%% of pixels" % (100 * st["magenta_frac"]))
    if st["luma_std"] < 0.03:
        problems.append("render is nearly flat (luma std %.3f)" % st["luma_std"])
    if not 0.05 < st["luma_mean"] < 0.9:
        problems.append("render exposure off (luma mean %.3f)" % st["luma_mean"])
    print("[assetlib] wrote", png)
    if problems:
        for p in problems:
            print("  -", p)
        print("SELFTEST FAIL")
        return False
    print("SELFTEST PASS")
    return True


def _argv():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


if __name__ == "__main__":
    args = _argv()
    if "--selftest" in args:
        ok = selftest()
        sys.exit(0 if ok else 1)
    elif "--list" in args:
        i = args.index("--list")
        kind = args[i + 1] if len(args) > i + 1 else None
        for aid in list_assets(kind):
            print(aid)
    else:
        print(__doc__)
