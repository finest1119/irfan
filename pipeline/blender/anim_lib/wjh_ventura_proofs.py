"""Isolated WJH Ventura storm fixtures (slope/slump, flow/overland_sheet, atmo/vapor_band).

Solo proofs only: the modules stay UNTESTED/unregistered until gates 3a, 3b and the
chief's 3c strip review pass. Target-local metric coordinates, +Z up.
"""
import math

CASES = {
    "slump": ("slope.slump", 90),
    "overland_sheet": ("flow.overland_sheet", 90),
    "vapor_band": ("atmo.vapor_band", 120),
}
BOUNDS = {
    "slump": ((-4.6,4.6),(-3.2,7.2),(-.9,4.6)),
    "overland_sheet": ((-.8,.8),(-1.35,1.25),(0,.05)),
    "vapor_band": ((-.75,.45),(-1.55,1.0),(.3,1.25)),
}
# Module defaults (9 x 7 m slope, 4.5 m rise, 0.9 m thick, 4.2 m travel): S07 scale.
SLUMP = dict(size=(9.0,7.0), rise=4.5, thickness=.9, travel=4.2, rocks=6, seed=7)


def specimen(scene, name, c):
    t = c.object_in(scene, "Ventura datum")
    if name == "slump":
        run, rise, w = SLUMP["size"][1], SLUMP["rise"], SLUMP["size"][0]
        grass = c.material("Hillside grass and soil",(.20,.22,.09),.8)
        # Builder-owned slope: foot at y=0, crest at (y=run, z=rise), flat top behind.
        c.mesh(scene,"Hillside slope",
               [(-w*.65,0,0),(w*.65,0,0),(w*.65,run,rise),(-w*.65,run,rise),
                (w*.65,run+.8,rise),(-w*.65,run+.8,rise)],
               [(0,1,2,3),(3,2,4,5)],grass,t)
        c.box(scene,"Two-lane road",(0,-2.0,-.03),(12,4.0,.06),c.material("Wet asphalt",(.045,.047,.05),.25),t)
        c.box(scene,"Road shoulder",(0,-.15,-.028),(12,.3,.058),c.material("Gravel shoulder",(.33,.30,.25)),t)
        for x in (-4,-1.5,1,3.5):
            c.box(scene,"Lane dash",(x,-2.0,.002),(1.4,.12,.004),c.material("Lane paint",(.85,.80,.45)),t)
        return t,dict(SLUMP),(16,-14,10),(0,1.6,1.6),14.5
    if name == "overland_sheet":
        dirt = c.material("Dry canyon floor",(.42,.33,.22),.85)
        c.box(scene,"Canyon floor",(0,0,-.05),(1.9,2.9,.1),dirt,t)
        paths = [[(0,1.2,0),(.05,.4,0),(-.05,-.4,0),(0,-1.3,0)],
                 [(-.75,.95,0),(-.35,.55,0),(0,.2,0)],
                 [(.75,.45,0),(.35,0,0),(0,-.4,0)]]
        return t,dict(paths=paths,widths=[(.16,.46),(.14,.26),(.14,.26)],starts=[.45,0,.15],
                      span=.55,stations=24,deepen=.015,deepen_start=.75),(.4,-2.6,3.8),(0,-.05,0),3.3
    sea = c.material("Pacific",(.03,.12,.25),.3)
    land = c.material("Coastal relief",(.30,.28,.17),.85)
    c.box(scene,"Ocean",(0,-.55,-.02),(2.4,2.5,.04),sea,t)
    c.box(scene,"Coast",(0,1.05,0),(2.4,.7,.06),land,t)
    path = [(-.55,-1.45,.35),(-.3,-.6,.35),(0,.2,.35),(.2,.85,.35)]
    return t,dict(path=path,width=(.22,.36),thickness=.12,stations=28,stall_at=.55,
                  towers=7,tower_height=.8,flow_speed=4.0),(1.6,-3.2,3.0),(0,-.2,.4),3.6


def sample(scene, dg, name):
    if name == "slump":
        mass = scene.objects["Slide mass"].evaluated_get(dg).data
        # Downslope travel of the whole mass (mean -y) plus rock travel off the toe.
        rocks = [o for o in scene.objects if o.name.startswith("Slide rock") and o.type == "MESH"
                 and o.name != "Slide mass"]
        return (-sum(v.co.y for v in mass.vertices)/len(mass.vertices)
                - sum(o.matrix_world.translation.y for o in rocks)*.01)
    if name == "overland_sheet":
        return sum((v.co-d.co).length for o in scene.objects if o.name.startswith("Runoff sheet")
                   for v,d in zip(o.evaluated_get(dg).data.vertices,o.data.vertices))
    band = scene.objects["Atmospheric river band"].evaluated_get(dg).data
    towers = [o for o in scene.objects if o.name.startswith("Storm tower")]
    return max(v.co.y for v in band.vertices) + sum(o.scale.z for o in towers)


def verify(name, values):
    if not values[0] < values[2] < values[-1]:
        raise ValueError(f"{name} failed start/middle/end material test: {values}")
    if any(b < a-1e-4 for a,b in zip(values,values[1:])):
        raise ValueError(f"{name} reversed at a sampled stage: {values}")
    if len(set(round(v,3) for v in values)) < 3:
        raise ValueError(f"{name}: fewer than three measured stages {values}")
