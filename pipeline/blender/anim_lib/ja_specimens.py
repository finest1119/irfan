"""Locked-camera module proofs in target-local metric coordinates."""
CASES = {"groundwater_seep":("flow.groundwater_seep",68),
         "groundwater_level":("flow.groundwater_level",90),
         "pump":("machine.pump",117),
         "shotcrete_coat":("build.shotcrete_coat",34),
         "valve_flap":("flow.valve_flap",60),
         "sand_clog":("flow.sand_clog",55),
         "gravel_pour":("fill.gravel_pour",72)}

BOUNDS = {"groundwater_seep":((-1.43,1.43),(-.86,.86),(-.02,.14)),
          "groundwater_level":((-2,2),(-.24,.24),(-.65,.69)),
          "pump":((.98,2.55),(-.24,.24),(0,1.04)),
          "shotcrete_coat":((-1.1,1.1),(-.8,.85),(0,1.35)),
          "valve_flap":((-.61,.61),(-.65,.61),(-.2,.77)),
          "sand_clog":((-.42,.42),(-.41,.41),(-1.08,.54)),
          "gravel_pour":((-.34,.34),(-.34,.34),(0,.64))}


def specimen(scene,name,c):
    from anim_lib.process_geometry import disk, tube
    t=c.object_in(scene,"Process datum")
    sand=c.material("Florida sand",(.61,.41,.21))
    clay=c.material("Sandy clay",(.38,.22,.103))
    pale=c.material("Cured concrete",(.60,.61,.55))
    if name=="groundwater_seep":
        c.box(scene,"Sand bed",(0,0,-.15),(2.98,1.84,.30),sand,t)
        for i in range(3):
            c.box(scene,"Pit back strata",(0,.95,i*.10-.02),(3.02,.12,.1),[clay,sand,pale][i],t)
        return t,{},(2.1,-5.2,4.2),(0,0,.025),6.35
    if name=="groundwater_level":
        c.box(scene,"Section bed",(0,0,-1.02),(4.06,.62,.14),clay,t)
        c.box(scene,"Section exposure",(0,.28,-.105),(4.06,.075,1.68),sand,t)
        metal=c.material("Riser steel",(.16,.20,.18))
        for x in (-.65,.65):
            tube(scene,"Wellpoint screen",[(x,0,-.6),(x,0,1.04)],.042,metal,t)
        return t,{},(1,-6,1.75),(0,0,-.05),7.55
    if name=="pump":
        c.box(scene,"Discharge pavement",(.42,0,-.07),(4.5,1,.14),pale,t)
        return t,{},(2,-6,2.4),(.48,0,.48),8.15
    if name=="shotcrete_coat":
        return t,{},(3.3,-5,3.45),(0,0,.55),5.55
    if name=="valve_flap":
        disk(scene,"Main drain pot",.78,-.37,-.01,pale,t,.565)
        return t,dict(open_degrees=32),(1.3,-4,2.45),(0,0,.18),3.36
    if name=="sand_clog":
        c.box(scene,"Supply sand",(0,0,-.97),(1.65,1.30,.38),sand,t)
        return t,{},(.85,-4,-1.9),(0,0,-.21),2.96
    return t,{},(.92,-1.45,1.05),(0,0,.32),1.78


def measure(scene,dg,name):
    def obj(label):
        return scene.objects[label].evaluated_get(dg)
    if name=="groundwater_seep":
        return obj("Coalescing seep").scale.x
    if name=="groundwater_level":
        return -sum(v.co.z for v in obj("Groundwater section").data.vertices)
    if name=="pump":
        return max(v.co.x for v in obj("Discharge jet").data.vertices)+obj("Outfall splash").scale.x
    if name=="valve_flap":
        return -obj("Threaded insert").location.z-obj("Flap hinge").rotation_euler.x
    if name=="sand_clog":
        return sum(o.evaluated_get(dg).location.z for o in scene.objects
                   if o.name.startswith("Lodged filter grain"))
    if name=="shotcrete_coat":
        return sum((v.co-d.co).length for o in scene.objects if o.name.startswith("Mortar patch")
                   for v,d in zip(o.evaluated_get(dg).data.vertices,o.data.vertices))
    # Count actual descent toward the receiver across the entire pebble load.
    return -sum(o.evaluated_get(dg).location.z for o in scene.objects
                if o.name.startswith("Filter pebble"))
