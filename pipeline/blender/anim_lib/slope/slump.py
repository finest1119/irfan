"""A soaked soil mass slumps off a hillside onto the road at its foot (WJH Ventura S07).

STATUS: CODE ONLY, UNTESTED (written 4 Dec 2026 on CPU while the Mac GPU rendered AJK G3;
revised 4 Dec 2026 after chief 3c: crest-local crack, slip surface above the slope,
rocks carried inside the toe, unclamped settle overshoot).
Before any episode uses it: run alone in Blender, pass gate 3a (anim_lint) and 3b
(smoothness_qc) on a 4 fps test strip, get the chief's 3c strip review, then register
it in REGISTRY.md. Do not use in a G2/G3 scene until then.

Target-local frame, metres, +Z up. The road runs along X at y < 0. The slope rises
from its foot at y = 0 to its crest at (y = run, z = rise). The mass sits 2 mm above
the slope surface, so the builder's own slope mesh stays underneath it; a dark
"slip surface" sheet 1.5 mm above the slope is exposed as the mass leaves (no hole,
no visibility key).

Stages (0 / 25 / 50 / 75 / 100 %):
  intact, wet sheen / tension crack opens at the crest / mass slumps toward the road /
  toe crosses the shoulder, rocks leave the toe / mass settles, scarp exposed
Contact: the toe meets the asphalt on the same frame its arc coordinate crosses 0.
Debris: rocks are carried inside the toe, then released with gravity, bounce and rest.

build(scene, target, frame_start, frame_end,
      size=(width, run), rise, thickness, travel, registry, region,
      material, slip_material, rock_material, rocks=6, fence=True, seed=7)
"""
import math
from random import Random

from ..core import Progress, drive, emit_debris, material, mesh, object_in, stagger


def _ease(expr):
    return f"(({expr})**2*(3-2*({expr})))"


def build(scene, target, frame_start, frame_end, **params):
    width, run = params.get("size", (9.0, 7.0))
    rise = params.get("rise", 4.5)
    thick = params.get("thickness", 0.9)
    travel = params.get("travel", 4.2)          # arc metres the crest moves downslope
    nx, nv = params.get("resolution", (36, 28))
    if min(width, run, rise, thick, travel) <= 0:
        raise ValueError("slope/slump needs positive size, rise, thickness and travel")
    length = math.hypot(run, rise)
    prog = Progress(scene, "slope/slump", frame_start, frame_end,
                    params.get("registry"), params.get("region"))
    soil = params.get("material") or material("Saturated slide soil", (.155, .105, .060), .42)
    slip = params.get("slip_material") or material("Glistening slip surface", (.080, .055, .032), .18)
    rock_mat = params.get("rock_material") or material("Slide rock", (.30, .27, .23), .7)
    rng = Random(params.get("seed", 7))

    # Slump schedule on the master: crack 0-.2, slide .18-.82, settle .8-1.
    crack_s = stagger("p", 0.0, 0.22)
    slide_s = stagger("p", 0.18, 0.64)
    slide = f"({_ease(slide_s)}+0.035*sin(pi*min(1,max(0,(p-0.80)/0.20)))**2)"

    def ground(a):
        """Arc coordinate (0 = foot, length = crest; negative = across the road) -> (y, z)."""
        if a >= 0:
            return a / length * run, a / length * rise
        return a, 0.0

    def lens(u, v):
        # Thickest mid-slope, zero at the side and crest margins, blunt at the toe.
        side = math.sin(math.pi * u) ** 0.6
        along = math.sin(math.pi * min(1.0, 0.15 + 0.85 * v)) ** 0.5
        return side * along

    def slid_arc(v, amount):
        # The toe moves less than the head, so the mass shortens and bulges at the toe.
        return v * length - amount * travel * (0.62 + 0.38 * v)

    verts, faces = [], []
    jitter = [[rng.uniform(-.04, .04) for _ in range(nv + 1)] for _ in range(nx + 1)]
    for j in range(nv + 1):            # top surface
        for i in range(nx + 1):
            u, v = i / nx, j / nv
            y, z = ground(v * length)
            verts.append(((u - .5) * width, y, z + .004 + lens(u, v) * max(0, thick * .18 + jitter[i][j])))
    top = len(verts)
    for j in range(nv + 1):            # bottom (slip) surface
        for i in range(nx + 1):
            u, v = i / nx, j / nv
            y, z = ground(v * length)
            verts.append(((u - .5) * width, y, z - thick * lens(u, v)))
    row = nx + 1
    for j in range(nv):
        for i in range(nx):
            k = j * row + i
            faces.append((k, k + 1, k + row + 1, k + row))
            faces.append((top + k, top + k + row, top + k + row + 1, top + k + 1))
    for j in range(nv):                # side walls
        for i in (0, nx):
            k = j * row + i
            faces.append((k, k + row, top + k + row, top + k) if i == 0 else (k, top + k, top + k + row, k + row))
    for i in range(nx):                # toe and head walls
        faces.append((i, top + i, top + i + 1, i + 1))
        k = nv * row + i
        faces.append((k, k + 1, top + k + 1, top + k))
    mass = mesh(scene, "Slide mass", verts, faces, soil, target)
    for poly in mass.data.polygons:
        poly.use_smooth = True

    mass.shape_key_add(name="Basis")
    key = mass.shape_key_add(name="Slumped", from_mix=False)
    for j in range(nv + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / nv
            a = slid_arc(v, 1.0)
            y, z = ground(a)
            bulge = 1.0 + 0.55 * (1 - v)                 # compressed toe thickens
            k = j * row + i
            key.data[k].co = ((u - .5) * width * (1 + .06 * (1 - v)), y,
                              z + .004 + lens(u, v) * max(0, thick * .18 * bulge + jitter[i][j]))
            key.data[top + k].co = ((u - .5) * width * (1 + .06 * (1 - v)), y, z - .01)
    key.slider_max = 1.1          # the settle overshoot (up to 1.035) must not clamp at 1
    drive(key, "value", prog.control, slide)

    # Slip surface under the mass: exposed as it leaves (darker, glistening).
    sv, sf = [], []
    for j in range(nv + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / nv
            y, z = ground(v * length)
            sv.append(((u - .5) * width * .96, y, z + .0015))
    for j in range(nv):
        for i in range(nx):
            k = j * row + i
            sf.append((k, k + 1, k + row + 1, k + row))
    mesh(scene, "Exposed slip surface", sv, sf, slip, target)

    # Tension crack at the crest: a dark wedge that opens before the slide.
    # Its origin sits on the crest so the scale drivers open it in place (not about the foot).
    # Straddles the crest line, just upslope of the mass head (where the mass is thinnest).
    cy, cz = ground(length)
    gap = max(.08, .22 * thick)
    crack = mesh(scene, "Crest tension crack",
                 [(-width * .42, -gap, .02), (width * .42, -gap, .02),
                  (width * .42, gap, .02), (-width * .42, gap, .02),
                  (0, 0, -.6)],
                 [(0, 1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], slip, target)
    crack.location = (0, cy, cz)
    drive(crack, "scale", prog.control, f"0.06+0.94*{_ease(crack_s)}", 1)
    drive(crack, "scale", prog.control, f"0.3+0.7*{_ease(crack_s)}", 0)

    # Fence post rides a mid-slope vertex and leans as the ground moves under it.
    if params.get("fence", True):
        anchor = (nv * 6 // 10) * row + nx // 3
        post = mesh(scene, "Leaning fence post",
                    [(x, y, z) for z in (0, 1.3) for y in (-.05, .05) for x in (-.05, .05)],
                    [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)],
                    material("Weathered fence wood", (.32, .24, .16), .8), mass)
        post.parent_type = "VERTEX"
        post.parent_vertices = (anchor, anchor, anchor)
        drive(post, "rotation_euler", prog.control, f"-0.55*{slide}", 0)

    # Rocks carried in the toe, then released with gravity onto the road.
    particles, carried_paths = [], []
    for n in range(params.get("rocks", 6)):
        u = rng.uniform(.25, .75)
        v = rng.uniform(.04, .16)
        # Releases run on into the settle: the toe keeps shedding rocks as it comes to rest.
        release = rng.uniform(.55, .9)
        birth = prog.frame_at(release)
        radius = rng.uniform(.08, .2)
        # Centre low enough that the whole rock stays inside the toe (and under the slope).
        lift = .5 * .18 * thick * lens(u, v) - 1.05 * radius
        def carried(index, frame, u=u, v=v, lift=lift):
            p = prog.fcurve.evaluate(frame)
            s = min(1, max(0, (p - .18) / .64))
            s = s * s * (3 - 2 * s)
            y, z = ground(slid_arc(v, s))
            return ((u - .5) * width, y, z + lift)
        src = carried(n, birth)
        vel = (rng.uniform(-.3, .3), -rng.uniform(1.8, 3.2), rng.uniform(.2, .9))
        particles.append((birth, src, vel, radius,
                          lambda x, y: ground(y / run * length if y >= 0 else y)[1]))
        carried_paths.append(carried)
    debris = []
    if particles:
        debris = emit_debris(scene, target, "Slide rock", particles, rock_mat,
                             seed=params.get("seed", 7),
                             carried=lambda i, f: carried_paths[i](i, f), carry_start=frame_start,
                             loosen_frames=6)
    return prog.result(debris)
