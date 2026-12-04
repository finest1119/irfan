#!/usr/bin/env python3
"""campath: offline camera-path check for a WJH one-shot episode (no Blender, no render).

  python pipeline/quality/campath.py EPISODE.json WORKDIR [--camera v5|v6] [--views FILE.py] [--range A-B]
                                    [--set KEY=VALUE ...]
                                    [--dump poses.json] [--json out.json]

It imports the episode's builder with bpy/mathutils stubbed, captures the VIEWS the builder hands to
wjh_oneshot.camera() (the builder is aborted right there), rebuilds wjh_oneshot.Route with the episode's
render.quality_v5 settings (--camera overrides the "camera" key), samples Route.at(t) at 24 fps and projects
a 3x6 grid of world-fixed points at aim depth through consecutive poses. A similarity fit of the projected
displacement gives the same "edge speed" (%W/s) as the optical-flow method in research/CAMERA-GAP-STARSHIP.md
(1-frame baseline for p90 and marks, 0.25 s baseline for still runs). Numbers describe the camera only:
moving subjects, parallax of near layers and texture are not modelled.

--views FILE.py: a file with views(d, tl) or views(tl) that replaces the builder's VIEWS (A/B of re-marked plans;
`d` is whatever object the builder passed as the first argument, or None).
Needs numpy. Exit code 0 always (a report, not a gate).
"""
import argparse
import importlib
import importlib.util
import json
import math
import os
import sys
import types

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FPS = 24
GATES = {"marks_per_10s": (">=", 2.5), "longest_still_s": ("<=", 1.5), "p90_1f": (">=", 50.0), "hold_proxy_s": ("<=", 1.2)}


class _Any:
    """Permissive stand-in for anything bpy-shaped."""
    def __init__(self, *a, **k): pass
    def __getattr__(self, name): return _Any()
    def __call__(self, *a, **k): return _Any()
    def __getitem__(self, k): return _Any()
    def __setitem__(self, k, v): pass
    def __iter__(self): return iter(())
    def __len__(self): return 0
    def __bool__(self): return False
    def __float__(self): return 0.0
    def __int__(self): return 0
    def __index__(self): return 0
    def __enter__(self): return self
    def __exit__(self, *a): return False
    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __truediv__ = __rtruediv__ = __matmul__ = \
        __neg__ = __pow__ = lambda self, *a: _Any()


def _stub(name):
    m = types.ModuleType(name)
    m.__getattr__ = lambda attr: _Any()
    sys.modules[name] = m
    return m


def smoother(u):
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


class TL:
    """scene_lib_v2_tides.TL without bpy (same arithmetic)."""
    def __init__(self, ctx=None, workdir=None):
        wd = workdir or TL.WORKDIR
        tm = json.load(open(os.path.join(wd, "audio", "timings.json")))["beats"]
        cp = os.path.join(wd, "captions.json")
        self.words = json.load(open(cp))["words"] if os.path.exists(cp) else []
        self.fps = TL.FPS
        self.beats = tm
        self.n = [int(round(b["duration"] * self.fps)) for b in tm]
        self.off = [sum(self.n[:i]) for i in range(len(tm))]
        self.k = 0
        self.total = sum(self.n)
        self.T = self.total / float(self.fps)

    def lf(self, G): return G - self.off[self.k]
    def G(self, t): return 1.0 + t * self.fps
    def t_of_G(self, G): return (G - 1.0) / self.fps

    def bstart(self, bid):
        return self.off[[b["id"] for b in self.beats].index(bid)] / float(self.fps)

    def bend(self, bid):
        i = [b["id"] for b in self.beats].index(bid)
        return (self.off[i] + self.n[i]) / float(self.fps)

    def cue(self, bid, word, frac=0.5, nth=0):
        hits = [x for x in self.words if x.get("beat") == bid and x["norm"].startswith(word.lower())]
        if len(hits) > nth:
            return hits[nth]["start"]
        a, b = self.bstart(bid), self.bend(bid)
        return a + frac * (b - a)

    def frames(self, pad=3):
        a = self.off[self.k] + 1 - pad
        return list(range(a, self.off[self.k] + self.n[self.k] + pad + 1))


class _Captured(Exception):
    pass


def load_route(ep_path, workdir, camera=None, views_file=None, overrides=None):
    ep = json.load(open(ep_path))
    rcfg = ep.get("render", {})
    TL.WORKDIR, TL.FPS = workdir, int(rcfg.get("fps", 30))
    for name in ("bpy", "mathutils", "bmesh", "scene_lib", "scene_lib_v2", "scene_lib_v2_winter", "arrive",
                 "assetlib", "probe", "scene_lib_v2_tides"):
        _stub(name)
    tides = sys.modules["scene_lib_v2_tides"]
    tides.TL, tides.smoother, tides.bake = TL, smoother, (lambda *a, **k: None)
    sys.modules["scene_lib_v2"].V2_BUILDERS = {}
    sys.modules["scene_lib_v2"].TEX = {"dir": os.path.join(workdir, "tex_v2")}
    sys.path.insert(0, os.environ.get("CAMPATH_BLENDER_DIR") or os.path.join(ROOT, "pipeline", "blender"))
    sys.modules.pop("wjh_oneshot", None)
    W = importlib.import_module("wjh_oneshot")
    q5 = rcfg.get("quality_v5")
    if q5:
        W.V5["on"] = True
        if isinstance(q5, dict):
            W.V5.update({k: v for k, v in q5.items() if k in W.V5})
    if camera:
        W.V5["camera"] = camera
    W.V5.update(overrides or {})
    got = {}

    def grab(ctx, tl, views, *a, **k):
        got["tl"], got["views"] = tl, views
        raise _Captured()
    W.camera = grab
    try:
        sys.modules["wjh_tracking_camera"] = types.ModuleType("wjh_tracking_camera")
        sys.modules["wjh_tracking_camera"].camera = grab
    except Exception:
        pass
    for d in rcfg.get("lib_dirs", []):
        sys.path.insert(0, os.path.join(ROOT, d))
    for mod in rcfg.get("libs", []):
        importlib.import_module(mod)
    builder = ep["beats"][0]["shot"]["builder"]
    fn = sys.modules["scene_lib_v2"].V2_BUILDERS[builder]
    ctx = types.SimpleNamespace(fps=TL.FPS, beat_start=0.0, scene=_Any(), camera=_Any(), cam_target=_Any(),
                                anchors={}, params={}, frames=1, words=[])
    try:
        fn(ctx, {})
    except _Captured:
        pass
    if "views" not in got:
        raise SystemExit("campath: the builder never called wjh_oneshot.camera()")
    tl, views = got["tl"], got["views"]
    if views_file:
        spec = importlib.util.spec_from_file_location("campath_views", views_file)
        vm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vm)
        d = None
        for obj in sys.modules[fn.__module__].__dict__.values():   # the builder's mechanism class, if any
            if isinstance(obj, type) and obj.__module__ == fn.__module__ and obj.__name__ in ("Descent",):
                d = obj(tl)
        try:
            views = vm.views(d, tl)
        except TypeError:
            views = vm.views(tl)
    return W, W.Route(tl, views), tl


# ------------------------------------------------------------------------------------------- projection

def _basis(eye, aim):
    f = [a - e for a, e in zip(aim, eye)]
    n = math.sqrt(sum(x * x for x in f)) or 1.0
    f = [x / n for x in f]
    r = [f[1], -f[0], 0.0]                      # f x Z  (camera keeps world Z up, no roll)
    rn = math.hypot(r[0], r[1]) or 1.0
    r = [x / rn for x in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    return f, r, u, n


def _project(pose, pts):
    """Points -> screen coordinates in frame-width units (sensor 36 mm vertical, 9:16)."""
    f, r, u, _ = _basis(pose.eye, pose.aim)
    k = pose.lens / 20.25
    out = []
    for p in pts:
        d = [a - b for a, b in zip(p, pose.eye)]
        z = max(1e-6, sum(a * b for a, b in zip(d, f)))
        out.append((k * sum(a * b for a, b in zip(d, r)) / z, k * sum(a * b for a, b in zip(d, u)) / z))
    return out


# Calibrated on Starship v5 against its measured FB-copy flow (CAMERA-GAP-STARSHIP rev 2): slow metrics use
# points at the aim depth only (median 4.7 vs flow 4.6 %W/s, below-5 56 vs 54 %); fast moves use the aim depth
# plus a background layer at 2x (15 fast moves vs 15 measured). 1-frame p90 reads far above flow, which
# saturates on blurred whips: compare it between camera versions, not against the flow number.
SLOW_DEPTHS = (1.0,)
FAST_DEPTHS = (1.0, 2.0)


def _grid(pose, DEPTHS=SLOW_DEPTHS):
    f, r, u, n = _basis(pose.eye, pose.aim)
    pts = []
    for iy in range(6):
        for ix in range(3):
            dn = n * DEPTHS[(ix + iy) % len(DEPTHS)]
            w = 20.25 / pose.lens * dn          # frame width at that depth
            sx, sy = (ix - 1) / 3.0 * w, (iy - 2.5) / 6.0 * w * 16 / 9
            pts.append(tuple(pose.eye[i] + f[i] * dn + r[i] * sx + u[i] * sy for i in range(3)))
    return pts


def _edge(np, a, b, base_frames, depths=SLOW_DEPTHS):
    """Similarity fit of grid displacement from pose a to pose b -> edge speed %W/s and scale step."""
    pts = _grid(a, depths)
    pa, pb = np.array(_project(a, pts)), np.array(_project(b, pts))
    P, D = pa, pb - pa
    A = np.zeros((2 * len(P), 4))
    A[0::2] = np.c_[np.ones(len(P)), np.zeros(len(P)), P[:, 0], -P[:, 1]]
    A[1::2] = np.c_[np.zeros(len(P)), np.ones(len(P)), P[:, 1], P[:, 0]]
    rhs = np.zeros(2 * len(P))
    rhs[0::2], rhs[1::2] = D[:, 0], D[:, 1]
    tx, ty, s, _r = np.linalg.lstsq(A, rhs, rcond=None)[0]
    return (math.hypot(tx, ty) + abs(s) * 0.5) * 100.0 * FPS / base_frames, s


def _runs(mask):
    out, i = [], 0
    while i < len(mask):
        if mask[i]:
            j = i
            while j < len(mask) and mask[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def analyse(route, t0, t1):
    import numpy as np
    ts = [t0 + k / FPS for k in range(int((t1 - t0) * FPS) + 1)]
    poses = [route.at(t) for t in ts]
    e1 = np.array([_edge(np, a, b, 1, FAST_DEPTHS)[0] for a, b in zip(poses, poses[1:])] + [0.0])
    sc = np.array([_edge(np, a, b, 1)[1] for a, b in zip(poses, poses[1:])] + [0.0])
    e6 = np.array([_edge(np, poses[i], poses[min(len(poses) - 1, i + 6)], 6)[0] for i in range(len(poses))])
    sp = np.convolve(e1, np.ones(5) / 5, "same")
    dur = len(ts) / FPS
    still = [(b - a) / FPS for a, b in _runs(e6 < 5)]
    holds = [h for h in still if h >= 0.5]
    whips, i = [], 0
    while i < len(sp):
        if sp[i] > 40:
            a = i
            while a > 0 and sp[a - 1] > 15:
                a -= 1
            b = i
            while b < len(sp) and sp[b] > 15:
                b += 1
            seg = sp[a:b]
            whips.append({"t": round(ts[a], 2), "dur": round((b - a) / FPS, 2), "peak": round(float(seg.max()), 1),
                          "zoom": "in" if sc[a:b].sum() > 0.05 else ("out" if sc[a:b].sum() < -0.05 else "-")})
            i = b
        else:
            i += 1
    res = {"range_s": [round(t0, 2), round(t1, 2)], "duration_s": round(dur, 2),
           "marks_per_10s": round(len(whips) / dur * 10, 2), "fast_moves": len(whips),
           "longest_still_s": round(max(still) if still else 0.0, 2),
           "still_runs_1s_per_min": round(sum(1 for s in still if s >= 1.0) / dur * 60, 2),
           "hold_proxy_s": round(sum(holds) / len(holds), 2) if holds else 0.0,
           "median_6f": round(float(np.median(e6)), 1), "p90_6f": round(float(np.percentile(e6, 90)), 1),
           "p90_1f": round(float(np.percentile(sp, 90)), 1), "pct_below_5": round(float((e6 < 5).mean() * 100), 1),
           "whip_peak_median": round(float(np.median([w["peak"] for w in whips])), 1) if whips else 0.0,
           "push_in_out": "%d:%d" % (sum(w["zoom"] == "in" for w in whips), sum(w["zoom"] == "out" for w in whips)),
           "whips": whips}
    res["gates"] = {k: ("PASS" if (res[k] >= v if op == ">=" else res[k] <= v) else "MISS") for k, (op, v) in GATES.items()}
    return res, ts, poses


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode")
    ap.add_argument("workdir")
    ap.add_argument("--camera", choices=["v5", "v6"])
    ap.add_argument("--views")
    ap.add_argument("--range", help="seconds A-B (default whole reel)")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                    help="override a wjh_oneshot.V5 key, e.g. --set whip_peak=1.3 --set drift_pct=6")
    ap.add_argument("--dump", help="write every 24 fps pose (eye, aim, lens) as JSON")
    ap.add_argument("--json", help="write the report as JSON")
    a = ap.parse_args(argv)
    over = {}
    for kv in a.set:
        k, _, v = kv.partition("=")
        try:
            over[k] = float(v)
        except ValueError:
            over[k] = v
    W, route, tl = load_route(a.episode, a.workdir, a.camera, a.views, over)
    t0, t1 = 0.0, route.end
    if a.range:
        t0, t1 = [float(x) for x in a.range.split("-")]
    res, ts, poses = analyse(route, t0, t1)
    res["camera"] = W.V5.get("camera", "v5") if W.V5.get("on") else "off"
    print("campath %s  camera=%s  %.1f-%.1f s" % (os.path.basename(os.path.dirname(os.path.abspath(a.episode))),
                                                res["camera"], t0, t1))
    for k in ("marks_per_10s", "fast_moves", "longest_still_s", "still_runs_1s_per_min", "hold_proxy_s", "median_6f",
              "p90_6f", "p90_1f", "pct_below_5", "whip_peak_median", "push_in_out"):
        print("  %-22s %-8s %s" % (k, res[k], res["gates"].get(k, "")))
    if a.dump:
        json.dump([{"t": round(t, 4), "eye": p.eye, "aim": p.aim, "lens": p.lens} for t, p in zip(ts, poses)],
                  open(a.dump, "w"))
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
