"""Small staging primitives for the WJH continuous-camera sets. All positions are metres.

TL and bake come from the king-tides episode. A Route uses the *rounded render frame*
offset of each beat, including its audio tail. Loading a beat or a frame-range job
therefore samples the same trajectory, with neighbours available for motion blur.
"""
from bisect import bisect_right
from math import atan2, ceil, cos, dist, exp, hypot, log, pi, sin
from typing import NamedTuple

import bpy
from mathutils import Vector

import scene_lib as L
import scene_lib_v2 as S
from scene_lib_v2_tides import TL, bake, smoother
from scene_lib_v2_winter import set_keys


class View(NamedTuple):
    eye: tuple
    aim: tuple
    lens: float = 38.0


def mix(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def between(a, b, u):
    return View(mix(a.eye, b.eye, u), mix(a.aim, b.aim, u), a.lens + (b.lens - a.lens) * u)


def closer(view, fraction):
    return View(mix(view.eye, view.aim, fraction), view.aim, view.lens)


# Quality v5 (30 Nov 2026): opt-in via episode "render": {"quality_v5": true} (set by render_episode_v2).
# Holds become a constant-speed eased orbit + push around the aim, so lookgate reads the camera as moving
# (~2 deg/s arc; >= ~5% frame width per second). Authored marks and whips are unchanged.
V5 = {"on": False, "deg_per_s": 3.5, "max_deg": 40.0, "push": 0.18, "ramp_s": 0.45,
      # Camera v6 (1 Dec 2026, research/CAMERA-GAP-STARSHIP.md). Opt-in: "quality_v5": {"camera": "v6", ...}.
      # The defaults below leave "v5" behaviour unchanged.
      "camera": "v5",        # "v6": one-way drift per mark (View move), Follow aims, 4 s auto-split with a warning
      "split_s": 0.0,        # auto-split length; 0 = 9 s (v5) / 4 s (v6)
      "drift_pct": 7.0,      # v6 hold drift, on-screen %W/s (ME median hold ~6, keep 6-8)
      "whip_peak": 1.0,      # v6: >= 1.15 switches the whip to a 9th-order ease (+31 % peak, same duration)
      "whip_shutter": 0.0,   # v6: > 0 keys motion_blur_shutter up to this value mid-whip (e.g. 0.6)
      "follow_omega": 6.0}   # v6 Follow: critically damped spring, rad/s (lag ~2/omega s, minus the lead)

# v6 per-mark moves: a VIEWS entry may be (fraction, view, move). Default "push" (toward the contact).
MOVES = ("push", "rise", "rise-", "track", "track-", "orbit", "orbit-", "hold")
PUSH_CAP = 0.45              # v6: never push more than 45 % of the eye-aim distance within one mark


class Follow:
    """v6 aim that tracks a moving subject: aim = spring(subject(t + lead)) + aim_offset, eye = aim + offset.

    subject_fn(t) -> (x, y, z) in global seconds (e.g. lambda t: d(t)["pos"]). The spring is a critically damped
    response evaluated as a convolution over the past (pure function of t, so separately rendered beats agree).
    Under camera v5 a Follow is frozen at its arrival time."""

    def __init__(self, subject_fn, offset, lead=0.15, lens=38.0, aim_offset=(0.0, 0.0, 0.0)):
        self.subject, self.offset, self.lead, self.lens, self.aim_offset = subject_fn, tuple(offset), lead, lens, aim_offset

    def at(self, t):
        w = max(1.0, float(V5["follow_omega"]))
        dt = 1.0 / 48.0
        n = int(8.0 / w / dt) + 1
        acc, wsum = [0.0, 0.0, 0.0], 0.0
        for i in range(n):
            tau = (i + 0.5) * dt
            k = w * w * tau * exp(-w * tau)
            p = self.subject(max(0.0, t + self.lead - tau))
            for j in range(3):
                acc[j] += k * p[j]
            wsum += k
        aim = tuple(acc[j] / wsum + self.aim_offset[j] for j in range(3))
        return View(tuple(a + o for a, o in zip(aim, self.offset)), aim, self.lens)


def resolve(view, t):
    return view.at(t) if isinstance(view, Follow) else view


def _turn_rate(view):
    """rad/s of view-direction turn that moves distant background V5['drift_pct'] % frame width per second
    (36 mm vertical sensor, 9:16 -> 20.25 mm wide)."""
    return V5["drift_pct"] / 100.0 * 20.25 / view.lens


def _elevate(view, rad):
    ex, ey, ez = view.eye
    ax, ay, az = view.aim
    dx, dy, dz = ex - ax, ey - ay, ez - az
    h = hypot(dx, dy) or 1e-6
    r = hypot(h, dz)
    el0 = atan2(dz, h)
    el = el0 + max(-0.6, min(0.6, rad))       # relative clamp: never snaps a low/top mark
    el = max(min(el0, -1.45), min(max(el0, 1.45), el))
    s = r * cos(el) / h
    return View((ax + dx * s, ay + dy * s, az + r * sin(el)), view.aim, view.lens)


def drift(view, move, secs, d0=None):
    """v6: one motivated, one-way drift of `secs` seconds at ~V5['drift_pct'] %W/s on screen."""
    if secs <= 0 or move == "hold":
        return view
    d = dist(view.eye, view.aim) or 1e-6
    if move == "push":
        d0 = d0 or d
        floor = (1.0 - PUSH_CAP) * d0
        k = V5["drift_pct"] / 50.0               # scale rate whose frame-edge speed is drift_pct %W/s
        target = d * exp(-k * secs)
        if target >= floor:
            return closer(view, 1.0 - target / d)
        # push budget spent: keep moving one way as a slow lateral track instead of parking
        used = log(d / floor) / k if d > floor else 0.0
        return drift(closer(view, max(0.0, 1.0 - floor / d)), "track", secs - used)
    if move in ("orbit", "orbit-"):
        deg = min(V5["max_deg"], _turn_rate(view) * secs * 180.0 / pi)
        return orbit(view, -deg if move == "orbit-" else deg, 0.0)
    if move in ("rise", "rise-"):
        rad = _turn_rate(view) * secs
        return _elevate(view, -rad if move == "rise-" else rad)
    if move in ("track", "track-"):
        fx, fy = view.aim[0] - view.eye[0], view.aim[1] - view.eye[1]
        h = hypot(fx, fy) or 1e-6
        rx, ry = fy / h, -fx / h                       # screen right, horizontal
        s = V5["drift_pct"] / 100.0 * 20.25 / view.lens * d * secs * (-1 if move == "track-" else 1)
        sh = (rx * s, ry * s, 0.0)
        return View(tuple(a + b for a, b in zip(view.eye, sh)), tuple(a + b for a, b in zip(view.aim, sh)), view.lens)
    raise ValueError("unknown camera move %r (one of %s)" % (move, ", ".join(MOVES)))


def _accent(view, d0, sign):
    """v6 auto-split mark: a 22 deg one-way orbit, plus a 12 % push while the push budget lasts."""
    v = orbit(view, 22.0 * sign, 0.0)
    if 0.88 * dist(v.eye, v.aim) >= (1.0 - PUSH_CAP) * d0:
        v = closer(v, 0.12)
    return v


def _apply(view, t, ops, d0=None):
    v = resolve(view, t)
    d0 = d0 or dist(v.eye, v.aim)
    for kind, move, secs in ops:
        if kind == "move":
            v = drift(v, move, secs, d0)
        else:
            v = _accent(v, d0, -1 if move == "orbit-" else 1)
    return v


def nonic(u):
    """Symmetric 9th-order smoothstep: same start/end as smoother(), peak speed x1.3125."""
    u = max(0.0, min(1.0, u))
    return u ** 5 * (126 + u * (-420 + u * (540 + u * (-315 + u * 70))))


def orbit(view, deg, push):
    ex, ey, ez = view.eye
    ax, ay, az = view.aim
    r = deg * pi / 180.0
    dx, dy = ex - ax, ey - ay
    eye = (ax + dx * cos(r) - dy * sin(r), ay + dx * sin(r) + dy * cos(r), ez)
    return closer(View(eye, view.aim, view.lens), push)


def cruise(s, total, ramp):
    """0..1 progress with short eased ramps and constant speed between (never parked mid-hold)."""
    if total <= 0:
        return 1.0
    r = min(ramp / total, 0.3)
    t = max(0.0, min(1.0, s))
    v = 1.0 / (1.0 - r)                      # cruise speed so the area is 1
    if t < r:
        return 0.5 * v * t * t / r
    if t > 1.0 - r:
        u = 1.0 - t
        return 1.0 - 0.5 * v * u * u / r
    return 0.5 * v * r + v * (t - r)


class Route:
    """Arrival marks in script order. Each hold has a small dolly, followed by a quintic whip."""
    def __init__(self, tl, beat_views):
        self.end = tl.t_of_G(tl.total)
        self.frame = 1.0 / tl.fps
        self.v6 = bool(V5["on"]) and V5.get("camera") == "v6"
        if self.v6:
            self._init_v6(tl, beat_views)
            return
        arrivals = []
        for i, beat in enumerate(tl.beats):
            start = tl.off[i] / tl.fps
            end = self.end if i == len(tl.beats) - 1 else (tl.off[i] + tl.n[i]) / tl.fps
            views = beat_views[beat["id"]]
            for item in views:              # (fraction, view) or v6 (fraction, view, move); move ignored here
                fraction, view = item[0], item[1]
                ta = start + fraction * (end - start)
                arrivals.append((ta, resolve(view, ta)))
        arrivals.append((self.end, arrivals[0][1]))

        # A slower voice can extend a written beat. Give it another closer framing
        # before nine seconds elapse. The authored arrival and the final loop stay fixed.
        self.legs = []
        for (start, view), (end, destination) in zip(arrivals, arrivals[1:]):
            count = max(1, ceil((end - start) / float(V5.get("split_s") or 9.0)))
            span = (end - start) / count
            for i in range(count):
                a = closer(view, 0.105) if i % 2 else view
                b = destination if i == count - 1 else (view if i % 2 else closer(view, 0.105))
                duration = min(span * 0.42, 2.0, 0.70 + dist(a.eye, b.eye) / 23)
                t = start + span * i
                if V5["on"]:
                    hold = max(0.0, span - duration)
                    deg = min(V5["max_deg"], V5["deg_per_s"] * hold) * (1 if len(self.legs) % 2 == 0 else -1)
                    drift = orbit(a, deg, V5["push"])
                else:
                    drift = closer(a, 0.043)
                self.legs.append((t, t + span - duration, t + span, a, drift, b))
        self.starts = [leg[0] for leg in self.legs]

    # ------------------------------------------------------------------ camera v6 (opt-in)
    def _init_v6(self, tl, beat_views):
        marks = []
        for i, beat in enumerate(tl.beats):
            start = tl.off[i] / tl.fps
            end = self.end if i == len(tl.beats) - 1 else (tl.off[i] + tl.n[i]) / tl.fps
            for item in beat_views[beat["id"]]:
                move = item[2] if len(item) > 2 else "push"
                if move not in MOVES:
                    raise ValueError("beat %s: unknown camera move %r" % (beat["id"], move))
                marks.append((start + item[0] * (end - start), item[1], move, beat["id"]))
        marks.append((self.end, marks[0][1], "hold", "loop"))
        split = float(V5.get("split_s") or 4.0)
        ease = nonic if float(V5.get("whip_peak", 1.0)) >= 1.15 else smoother
        self.ease = ease
        self.legs, self.v6legs = [], []
        for (start, view, move, bid), (end, dest, _m, _b) in zip(marks, marks[1:]):
            count = max(1, ceil((end - start) / split - 1e-9))
            if count > 1:
                print("[camera v6] WARN beat %s: the mark at %.2f s holds %.1f s (> %.1f s); a mark is missing. "
                      "Auto-split into %d one-way steps." % (bid, start, end - start, split, count))
            span = (end - start) / count
            v0 = resolve(view, start)
            d0 = dist(v0.eye, v0.aim)
            prefix = []
            for i in range(count):
                t = start + span * i
                last = i == count - 1
                a_ops = list(prefix)
                # whip length from the resolved end points (same formula as v5)
                pa = _apply(view, t + span, a_ops + [("move", move, 0.0)], d0)
                pb = resolve(dest, t + span) if last else _accent(pa, d0, -1 if move == "orbit-" else 1)
                duration = min(span * 0.42, 2.0, 0.70 + dist(pa.eye, pb.eye) / 23)
                hold = max(0.0, span - duration)
                b_ops = None if last else a_ops + [("move", move, hold), ("accent", move, 0.0)]
                drift_pose = _apply(view, t + span - duration, a_ops + [("move", move, hold)], d0)
                self.legs.append((t, t + span - duration, t + span, resolve(view, t), drift_pose,
                                  resolve(dest, t + span) if last else _apply(view, t + span, b_ops, d0)))
                self.v6legs.append((view, a_ops, move, hold, d0, dest if last else view, [] if last else b_ops,
                                    None if last else d0))
                if not last:
                    prefix = b_ops
        self.starts = [leg[0] for leg in self.legs]

    def _at_v6(self, t):
        if t >= self.end:
            return resolve(self.v6legs[-1][5], self.end)
        k = max(0, bisect_right(self.starts, t) - 1)
        start, depart, end = self.legs[k][:3]
        view, a_ops, move, hold, d0, dest, b_ops, d0b = self.v6legs[k]
        if t < depart:
            u = cruise((t - start) / (depart - start), depart - start, V5["ramp_s"]) if depart > start else 1.0
            return _apply(view, t, a_ops + [("move", move, hold * u)], d0)
        travel = end - depart
        settle = min(self.frame * 1.25, travel * 0.20)
        b = _apply(dest, t, b_ops, d0b)
        if t >= end - settle:
            return b
        a = _apply(view, t, a_ops + [("move", move, hold)], d0)
        return between(a, b, self.ease((t - depart) / (travel - settle)))

    def whips(self):
        """(depart, end) of every whip, for motion-blur keys and story maps."""
        return [(leg[1], leg[2]) for leg in self.legs]

    def at(self, t):
        if self.v6:
            return self._at_v6(t)
        if t >= self.end:
            return self.legs[-1][-1]
        start, depart, end, a, drift, b = self.legs[max(0, bisect_right(self.starts, t) - 1)]
        if t < depart:
            if V5["on"]:
                u = cruise((t - start) / (depart - start), depart - start, V5["ramp_s"])
                return self._v5_pose(a, drift, u)
            return between(a, drift, smoother((t - start) / (depart - start)))
        # Land one frame before the next mark so both independently rendered beat
        # endpoints (and their subframe blur neighbourhoods) agree at the handoff.
        travel = end - depart
        settle = min(self.frame * 1.25, travel * 0.20)
        if t >= end - settle:
            return b
        return between(drift, b, smoother((t - depart) / (travel - settle)))


def _v5_pose(self, a, drift, u):
    # interpolate the orbit angle (not the chord) so the arc keeps its distance to the aim
    ax, ay, _ = a.aim
    import math
    a0 = math.atan2(a.eye[1] - ay, a.eye[0] - ax)
    a1 = math.atan2(drift.eye[1] - ay, drift.eye[0] - ax)
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    deg = math.degrees(d) * u
    return orbit(a, deg, V5["push"] * u)


Route._v5_pose = _v5_pose


def camera(ctx, tl, beat_views, aperture=14.0):
    route = Route(tl, beat_views)
    cam = ctx.camera(route.at(0).eye, target=route.at(0).aim, lens=route.at(0).lens)
    cam.data.clip_start, cam.data.clip_end = 0.025, 15000.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = ctx.cam_target
    cam.data.dof.aperture_fstop = aperture
    # The same 36 mm vertical gate for the whole episode, including hero_camera's copy.
    cam.data.sensor_height = 36.0
    frames = tl.frames()
    poses = [route.at(tl.t_of_G(g)) for g in frames]
    local = [tl.lf(g) for g in frames]
    set_keys(cam, "location", local, [p.eye for p in poses])
    set_keys(ctx.cam_target, "location", local, [p.aim for p in poses])
    set_keys(cam.data, "lens", local, [(p.lens,) for p in poses])
    ctx.scene.render.use_motion_blur = True
    ctx.scene.render.motion_blur_shutter = 0.42
    ws = float(V5.get("whip_shutter") or 0.0)
    if route.v6 and ws > 0.42:
        _key_whip_shutter(ctx.scene, tl, route, ws)
    return cam


def _key_whip_shutter(scene, tl, route, peak, base=0.42):
    """v6 opt-in: shutter base -> peak -> base across each whip that touches this beat's frames (bell via Bezier).
    UNVERIFIED in EEVEE: confirm on a proxy that the animated shutter is honoured."""
    frames = tl.frames()
    t0, t1 = tl.t_of_G(frames[0]), tl.t_of_G(frames[-1])
    r = scene.render
    try:
        r.motion_blur_shutter = base
        r.keyframe_insert("motion_blur_shutter", frame=tl.lf(frames[0]))
        for depart, end in route.whips():
            if end < t0 or depart > t1:
                continue
            for t, v in ((depart, base), ((depart + end) / 2, peak), (end, base)):
                r.motion_blur_shutter = v
                r.keyframe_insert("motion_blur_shutter", frame=tl.lf(tl.G(t)))
        r.motion_blur_shutter = base
    except Exception as ex:   # keep the render going with the fixed shutter
        print("[camera v6] whip shutter keys skipped:", ex)


def ramp(t, start, duration):
    return smoother((t - start) / duration)


def group(name, loc=(0, 0, 0), parent=None):
    o = L.link(bpy.data.objects.new(name, None))
    o.parent = parent
    o.location = loc
    return o


def material(name, hex_color, rough=0.48, metal=0.0, coat=0.0, bump=0.0):
    return S.pbr(name, L.hexc(hex_color), rough, metal, coat, var=0.055, var_scale=3, bump=bump)


def glass(name, hex_color, ior, alpha=0.45):
    m = material(name, hex_color, rough=0.09, coat=0.35)
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["IOR"].default_value = ior
    p.inputs["Transmission Weight"].default_value = 0.30
    p.inputs["Alpha"].default_value = alpha
    m.surface_render_method = "BLENDED"
    return m


def glow(name, hex_color, strength=1.8):
    return S.emis(name, L.hexc(hex_color), strength)


def mesh(name, verts, faces, mat, loc=(0, 0, 0), parent=None, bevel=0.0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    data.materials.append(mat)
    o = S.obj(name, data, loc, parent=parent)
    if smooth:
        for face in data.polygons:
            face.use_smooth = True
    if bevel:
        edge = o.modifiers.new("Machined edge", "BEVEL")
        edge.width, edge.segments = bevel, 3
        o.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return o


def prism(name, profile, offset, mat, loc=(0, 0, 0), parent=None, bevel=0.0):
    """Extrude a planar polygon. The profile winds counterclockwise looking toward its base."""
    n = len(profile)
    back = [tuple(a + b for a, b in zip(p, offset)) for p in profile]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    return mesh(name, list(profile) + back, faces, mat, loc, parent, bevel)


def box(name, loc, size, mat, bevel=0.0, parent=None):
    x, y, z = (v / 2 for v in size)
    base = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z)]
    return prism(name, base, (0, 0, 2*z), mat, loc, parent, bevel)


def lathe(name, loc, profile, mat, parent=None, steps=36):
    """Revolve (radius, height) stations; explicitly connect the first and last if modelling a rim."""
    verts = [(r*cos(2*pi*i/steps), r*sin(2*pi*i/steps), z) for r, z in profile for i in range(steps)]
    faces = [(j*steps+i, j*steps+(i+1)%steps, (j+1)*steps+(i+1)%steps, (j+1)*steps+i)
             for j in range(len(profile)-1) for i in range(steps)]
    faces += [tuple(reversed(range(steps))), tuple(range(len(verts)-steps, len(verts)))]
    return mesh(name, verts, faces, mat, loc, parent, smooth=True)


def oval(name, loc, radii, mat, parent=None):
    key = "WJH smooth sphere " + mat.name
    data = bpy.data.meshes.get(key)
    if data:
        return S.obj(name, data, loc, scale=radii, parent=parent)
    profile = [(max(0.001, cos(pi*(j/16-0.5))), sin(pi*(j/16-0.5))) for j in range(17)]
    o = lathe(name, loc, profile, mat, parent, steps=32)
    o.data.name = key
    o.scale = radii
    return o


def stroke(name, points, radius, mat, parent=None, cyclic=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 1
    data.bevel_depth, data.bevel_resolution = radius, 2
    data.use_fill_caps = True
    s = data.splines.new("POLY")
    s.points.add(len(points) - 1)
    for point, xyz in zip(s.points, points):
        point.co = (*xyz, 1)
    s.use_cyclic_u = cyclic
    data.materials.append(mat)
    return S.obj(name, data, parent=parent)


def light(name, loc, target, energy, color, size, kind="AREA", parent=None, cone=0.85):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = L.hexc(color)[:3]
    if kind == "AREA":
        data.shape, data.size = "DISK", size
    elif kind == "SPOT":
        data.spot_size, data.spot_blend, data.shadow_soft_size = cone, 0.67, size
    o = S.obj(name, data, loc, parent=parent)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
