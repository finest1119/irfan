"""Isolated Pool Pop fixtures, bounds and evaluated stage measurements."""
import math

CASES = {
    "xray_fade": ("fx.xray_fade", 76),
    "storm_sky": ("weather.storm_sky", 74),
    "rain": ("weather.rain", 50),
    "pressure_arrows": ("fx.pressure_arrows", 135),
    "stack_drop": ("rigid.stack_drop", 78),
    "balance_beam": ("rigid.balance_beam", 108),
    "buoyancy_pop": ("rigid.buoyancy_pop", 36),
}
FIRST_INTERVAL = {"xray_fade":38, "pressure_arrows":70, "balance_beam":50}
BOUNDS = {
    "xray_fade": ((-1.35,1.35),(-.65,.65),(-.68,.68)),
    "storm_sky": ((-1.3,1.3),(-.5,.5),(0,2.7)),
    "rain": ((-1.2,1.2),(-.85,.85),(0,1.65)),
    "pressure_arrows": ((-1.3,1.3),(-.4,.4),(-1.88,.20)),
    "stack_drop": ((-1.3,1.3),(-.75,.75),(0,1.85)),
    "balance_beam": ((-1.8,1.8),(-.45,.45),(-.97,.5)),
    "buoyancy_pop": ((-.65,.65),(-.55,.55),(-1.15,1.2)),
}


def specimen(scene, name, c):
    t = c.object_in(scene, "Specimen datum")
    if name == "xray_fade":
        t = c.box(scene, "Deck section", (0,0,0),(2.7,1.3,1.36),
                  c.material("Cast limestone",(.68,.55,.39)))
        # The valve lies behind the near face and in front of the section plane.
        brass = c.material("Brass valve",(.77,.38,.055),.3)
        pipe = c.material("Buried conduit",(.055,.18,.20))
        c.box(scene,"Conduit",(0,-.32,-.09),(2.6,.17,.16),pipe)
        c.box(scene,"Valve body",(.04,-.33,.04),(.58,.35,.39),brass)
        c.box(scene,"Stem",(.04,-.33,.30),(.09,.09,.23),pipe)
        c.box(scene,"Red handle",(.04,-.33,.42),(.64,.15,.075),c.material("Valve red",(.69,.047,.014)))
        return t,dict(opening=False),(2.5,-7,2.25),(0,0,0),5.9
    if name == "storm_sky":
        bg = scene.world.node_tree.nodes["Background"]
        bg.inputs[0].default_value = (.27,.60,.91,1)
        c.box(scene,"Pool lawn",(0,0,-.09),(5.1,2.8,.18),c.material("Turf",(.12,.36,.075)))
        c.box(scene,"Ground plane",(0,0,-.205),(180,180,.05),c.material("Distant grass",(.11,.23,.085)))
        water = c.material("Swimming pool",(.035,.46,.51))
        c.box(scene,"Pool surface",(0,-.55,.015),(3.15,1.18,.035),water)
        palms = [palm(scene,c,(x,y,0),h) for x,y,h in ((-.87,.50,2.15),(.56,.68,1.55))]
        return t,dict(sway_objects=palms,sun=scene.objects["Key sun"]),(.8,-7,2.2),(0,0,1.2),6.0
    if name == "rain":
        c.box(scene,"Pool water",(0,0,-.10),(2.65,1.65,.20),
              c.material("Turquoise water",(.032,.26,.33),.31))
        for y in (-.865,.865):
            c.box(scene,"Wet coping",(0,y,-.03),(2.84,.08,.12),c.material("Coping",(.70,.66,.46)))
        c.box(scene,"Storm backdrop",(0,1.1,1),(4,.16,2.5),c.material("Wet slate",(.032,.072,.088)))
        return t,{},(.68,-5,3.65),(0,0,.48),5.15
    if name=="pressure_arrows":
        slab = c.box(scene,"Sloping pool floor",(0,0,.085),(2.85,.91,.17),c.material("Pool porcelain",(.60,.76,.72)))
        slab.rotation_euler.y = -math.atan(1/6)
        c.box(scene,"Groundwater section",(0,.69,-.94),(3.25,.08,2.34),
              c.material("Deep aquifer",(.014,.070,.095)))
        return t,{},(.24,-5.6,-1.5),(0,0,-.77),5.35
    if name=="stack_drop":
        c.box(scene,"Suspended weighing tray",(0,0,-.06),(2.62,.80,.12),
              c.material("Weighing enamel",(.075,.24,.22)))
        return t,{},(1.15,-6,2.5),(0,0,.79),5.3
    if name=="balance_beam":
        return t,{},(.35,-7,2.6),(0,0,-.28),7.45
    return ball_specimen(scene,c,t)


def sample(scene,name):
    if name == "xray_fade":
        front = scene.objects["Deck section"]["jb_section_front"]
        mix = next(n for n in front.data.materials[0].node_tree.nodes if n.type=="MIX_SHADER")
        return mix.inputs[0].default_value
    if name == "storm_sky":
        return scene.objects["Key sun"].data.energy
    if name == "rain":
        return sum(o.scale.z for o in scene.objects if o.name.startswith("Rain streak"))
    if name=="pressure_arrows":
        field = scene.objects["Slab pressure field"]
        # Length of the central resultant in evaluated space.
        from mathutils import Vector
        center = field.children[2]
        arrow = center.children[0]
        return (arrow.matrix_world.to_3x3() @ Vector((0,0,1))).length
    if name=="stack_drop":
        return sum(1 for o in scene.objects if "touchdown_frame" in o
                   and o["touchdown_frame"] <= scene.frame_current
                   and abs(o.location.z-o["support_z"]) < .04)
    if name=="balance_beam":
        return math.degrees(scene.objects["Scale beam pivot"].rotation_euler.y)
    return scene.objects["Striped beach ball"].matrix_world.translation.z


def finish_fixture(scene,name,target,result,region):
    from anim_lib import core as c
    if name == "xray_fade":
        from anim_lib.fx import xray_fade
        xray_fade.build(scene,target,39,77,opening=True,registry=result.cuts,region=region)
    elif name == "pressure_arrows":
        from anim_lib.fx import pressure_arrows
        pressure_arrows.build(scene,target,71,136,mode="merge",registry=result.cuts,region=region)
    elif name == "balance_beam":
        from anim_lib.rigid import balance_beam
        drain_result = balance_beam.build(scene,target,51,109,end_degrees=-19,registry=result.cuts,region=region)
        left,right = target["jb_left_pan"],target["jb_right_pan"]
        load = c.box(scene,"Calibration weight",(0,0,.18),(.53,.39,.36),
                     c.material("Calibration iron",(.38,.30,.19)),left)
        c.drive(load,"location",result.progress,".18+.64*(1-p)**2",2)
        water = c.box(scene,"Water weight",(0,0,.22),(.60,.45,.44),
                      c.material("Water block",(.042,.48,.63)),right)
        drain = drain_result.progress
        c.drive(water,"scale",drain,"1-.97*p",2)
        c.drive(water,"location",drain,".22*(1-.97*p)",2)


def verify(name,values):
    if name=="xray_fade" and not (values[0]>.999 and abs(values[2])<.001 and values[-1]>.999):
        raise ValueError(f"Section did not close and reopen {values}")
    if name=="balance_beam" and not (abs(values[0]-15)<.01 and abs(values[-1]+19)<.01):
        raise ValueError(f"Beam failed the loaded and drained positions {values}")
    if name=="stack_drop" and not (values[0]==0 and values[-1]==40 and
                                    all(abs(n-10*i)<=2 for i,n in enumerate(values))):
        raise ValueError(f"Incorrect number of cars in contact {values}")
    if name=="buoyancy_pop" and not (values[0]<-.32 and values[-1]>.32):
        raise ValueError(f"Sphere never cleared the water {values}")
    if len(set(round(v,3) for v in values)) < 3:
        raise ValueError(f"{name}: fewer than three measured stages {values}")


def palm(scene,c,pos,h):
    root = c.object_in(scene,"Rooted palm")
    root.location = pos
    bark = c.material("Ringed palm bark",(.33,.19,.075))
    leaf = c.material("Palm leaf",(.075,.29,.075))
    for j in range(12):
        z = h*(j+.5)/12
        w = .12*(1-.45*j/12)
        c.box(scene,"Trunk segment",(.07*(z/h)**2,0,z),(w,w,h/12+.008),bark,root)
    for j in range(11):
        a = math.tau*j/11
        verts,faces = [],[]
        for k in range(8):
            v = k/7
            radial = v*h*.36
            w = .08*math.sin(math.pi*v)
            z = h + h*(.13*math.sin(math.pi*v)-.13*v)
            for side in (-1,0,1):
                verts.append((.07+radial*math.cos(a)-side*w*math.sin(a),
                              radial*math.sin(a)+side*w*math.cos(a),z-.035*abs(side)))
            n = k*3
            if k:
                faces.extend([(n-3,n-2,n+1,n),(n-2,n-1,n+2,n+1)])
        c.mesh(scene,"Arched frond",verts,faces,leaf,root)
    return root


def ball_specimen(scene,c,t):
    from anim_lib.rigid.buoyancy_pop import _sphere
    tile = c.material("Pool tile",(.15,.50,.53))
    c.box(scene,"Tiled pool wall",(0,.75,-.715),(4,.13,1.43),tile)
    grout = c.material("Underwater grout",(.090,.31,.35))
    for j in range(7):
        c.box(scene,"Grout joint",(0,.68,-j*.23),(4,.014,.012),grout)
    for j in range(-5,6):
        c.box(scene,"Grout joint",(j*.35,.68,-.715),(.013,.014,1.43),grout)
    coping = c.material("Sunlit coping",(.76,.69,.51))
    c.box(scene,"Waterline coping",(0,.75,.045),(4,.22,.09),coping)
    water = c.material("Sectioned pool water",(.024,.33,.40),.17)
    tree = water.node_tree
    mix = tree.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = .82
    tree.links.new(tree.nodes["Principled BSDF"].outputs[0],mix.inputs[1])
    tree.links.new(tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes["Material Output"].inputs["Surface"])
    c.box(scene,"Cut water volume",(0,-.02,-.72),(4,1.25,1.44),water)
    hand = c.object_in(scene,"Releasing hand")
    hand.location = (-.37,0,-.54)
    skin = c.material("Wet skin",(.55,.25,.12),.44)
    palm = _sphere(scene,"Palm",hand,[skin])
    palm.scale=(.24,.125,.080)
    cuff = _sphere(scene,"Swim sleeve",hand,[c.material("Rashguard",(.026,.095,.12))])
    cuff.location=(-.34,0,.01)
    cuff.scale=(.25,.12,.105)
    for j in range(4):
        finger = _sphere(scene,"Finger",hand,[skin])
        finger.location=(.19+(1-abs(j-1.5))*.023,(j-1.5)*.059,-.031)
        finger.scale = (.155,.032,.043)
        finger.rotation_euler.y=.19
    thumb = _sphere(scene,"Thumb",hand,[skin])
    thumb.location=(.1,-.124,-.055)
    thumb.scale=(.126,.048,.053)
    thumb.rotation_euler.z=-.43
    return t,dict(hand=hand),(.28,-5,.40),(0,0,-.025),3.60
