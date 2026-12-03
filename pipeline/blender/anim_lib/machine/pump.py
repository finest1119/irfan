"""Submersible or header-fed pump with hose kick, priming front and outfall."""
import math

from ..core import box, drive, ease_in_out, material, object_in, stagger
from ..process_geometry import blob, disk, morph, start, tube


def build(scene,target,frame_start,frame_end,**params):
    mode = params.get("mode","submersible")
    lower = params.get("lower",0)
    reach = params.get("reach",1.25)
    if mode not in ("submersible","wellpoint") or reach<=0 or lower<0:
        raise ValueError("Expected a submersible or wellpoint pump and a positive jet reach")
    prog,root = start(scene,target,"machine/pump",frame_start,frame_end,params)
    p=prog.control
    rubber=material("Reinforced discharge hose",(.042,.058,.054),.62)
    metal=material("Pump gunmetal",(.16,.22,.22),.38)
    enamel=material("Pump safety enamel",(.84,.34,.048),.36)
    water=params.get("water_material") or material("Discharge",(.012,.27,.38),.19)
    body=object_in(scene,"Pump motor carrier",parent=root)
    body.location.x=-1
    seat=stagger("p",0,.26)
    drive(body,"location",p,f"{lower}*(1-({seat}))",2)
    onset=.26 if lower else 0
    run=stagger("p",onset,.075)
    age=f"max(0,p-{onset})"
    # Torque rocks the jacket on its mounts, then resolves into motor hum.
    kick=f".31*exp(-17*{age})*sin(11*pi*{age})"
    shake=f".035*({run})*sin(44*pi*{age})"
    rocking=f"({kick}+{shake})"
    drive(body,"rotation_euler",p,rocking,1)
    drive(body,"location",p,f"-1+.016*({run})*sin(43*pi*{age})",0)
    disk(scene,"Cast foot",.34,.015,.10,metal,body)
    disk(scene,"Intake screen core",.245,.09,.33,rubber,body)
    for i in range(16):
        a=i*math.tau/16
        tube(scene,"Screen rib",[(.29*math.cos(a),.29*math.sin(a),z) for z in (.10,.33)],
             .016,metal,body)
    disk(scene,"Motor jacket",.32,.32,.80,enamel,body)
    # A bolted junction box gives the cylindrical jacket a readable edge.
    box(scene,"Motor junction box",(.07,-.302,.59),(.25,.075,.20),metal,body)
    box(scene,"Motor box cover",(.07,-.349,.59),(.23,.023,.18),enamel,body)
    for x in (-.015,.155):
        tube(scene,"Cover screw",[(x,-.36,.65),(x,-.371,.65)],.015,metal,body,8)
    disk(scene,"Pump head",.29,.80,.89,metal,body)
    tube(scene,"Lifting bail",[(-.18,0,.86),(-.18,0,1.04),(.18,0,1.04),(.18,0,.86)],
         .034,rubber,body)
    if mode=="wellpoint":
        wells=tuple(params.get("wells",((-.65,.52),(.65,.52))))
        if not wells:
            raise ValueError("A wellpoint header needs at least one riser")
        header=[(-1,.11,.25),(-1,wells[0][1],.25)]
        for x,y in wells:
            if (x,y,.25)!=header[-1]:
                header.append((x,y,.25))
            tube(scene,"Wellpoint riser",[(x,y,.26),(x,y,-.85)],.038,metal,root)
        tube(scene,"Inlet header",header,.069,metal,root)
    path=[(-.75,0,.62),(-.52,0,.64),(-.33,0,.43),(-.16,0,.19),(.08,0,.13),
          (.37,0,.16),(.54,0,.33),(.66,0,.63),(.8,0,.88),(.99,0,.93)]
    hose=tube(scene,"Delivery hose",path,.076,rubber,root,16)
    # Shape keys bind the intake end to the lowering motor and leave the
    # discharge cuff fixed to the kerb support.
    verts=[v.co.copy() for v in hose.data.vertices]
    pressure=stagger("p",onset,.48)
    pulse=f"8*pi*{age}"
    for label,dx,dy,dz,expr in (
        ("Intake follows pump",0,0,lambda t: lower*max(0,1-2.5*t),f"1-({seat})"),
        ("Mount recoil at coupling",lambda t: .62*max(0,1-3*t),0,
         lambda t: -.25*max(0,1-3*t),rocking),
        ("Charged hose lifts",0,0,lambda t: .14*math.sin(math.pi*t),pressure),
        ("Pressure bulge crest",0,lambda t: .13*math.sin(math.pi*t)*math.cos(5*t),
         lambda t: .095*math.sin(math.pi*t)*math.cos(5*t),f"({run})*sin({pulse})"),
        ("Pressure bulge trough",0,lambda t: -.13*math.sin(math.pi*t)*math.sin(5*t),
         lambda t: -.095*math.sin(math.pi*t)*math.sin(5*t),f"({run})*cos({pulse})")):
        coords=[]
        for i,v in enumerate(verts):
            t=(i//16)/(len(path)-1)
            coords.append((v.x+(dx(t) if dx else 0),v.y+(dy(t) if dy else 0),v.z+dz(t)))
        key=morph(hose,label,coords,p,expr)
        key.slider_min=-1
    box(scene,"Kerb bracket",(.85,0,.42),(.12,.24,.84),metal,root)
    tube(scene,"Outlet coupling",[(.89,0,.93),(1,0,.93)],.092,metal,root)
    jet_origin=object_in(scene,"Discharge lip",parent=root)
    jet_origin.location=(1,0,.93)
    # A scaled parabola grows along its original trajectory. Its head meets
    # the pavement at the final range, at which point the splash spreads.
    path=[(reach*i/32,0,-.92*(i/32)**2) for i in range(33)]
    jet=tube(scene,"Discharge jet",path,.077,water,jet_origin,16)
    # At startup the nose flies from the cuff to the kerb under gravity.
    # Extend the centreline while preserving bore at the inlet throughout.
    flight=math.sqrt(2*.92/9.81)*scene.render.fps/scene.render.fps_base
    impact_frame=min(prog.end,prog.frame_at(onset)+flight)
    impact=prog.fcurve.evaluate(impact_frame)
    front=stagger("p",onset,max(.0001,impact-onset))
    flow=ease_in_out(pressure)
    # Increasing outlet velocity shifts the impact point across the pavement.
    throw=f"(.40+.60*({flow}))"
    original=[v.co.copy() for v in jet.data.vertices]
    for v in jet.data.vertices:
        v.co=(0,0,0)
    def jet_key(label,coords,expr):
        key=morph(jet,label,coords,p,expr)
        key.slider_min=-1
    jet_key("Front range",[(reach*(i//16)/32,0,0) for i in range(len(original))],
            f"({front})*{throw}")
    jet_key("Gravity drop",[(0,0,-.92*((i//16)/32)**2) for i in range(len(original))],
            f"({front})**2")
    bore=[]
    for i,v in enumerate(original):
        t=(i//16)/32
        bore.append((v.x-reach*t,v.y,v.z+.92*t*t))
    jet_key("Pressurized bore",bore,f"({front})*(.47+.53*({flow}))")
    for name,fn,phase in (("Jet crests",math.sin,"sin"),("Jet troughs",math.cos,"cos")):
        coords=[]
        for i in range(len(original)):
            t=(i//16)/32
            a=fn(2*math.tau*t)*math.sin(math.pi*t)
            coords.append((0,.037*a,.036*a))
        jet_key(name,coords,f"({pressure})*{phase}({pulse}-5)")
    landing=object_in(scene,"Travelling jet impact",parent=root)
    drive(landing,"location",p,f"1+{reach}*{throw}",0)
    wet=stagger("p",impact,max(.0001,1-impact))
    pool=blob(scene,"Outfall splash",water,root,(1,0,.006),(1,1,1))
    # The upstream edge stays wet as the jet reaches farther downstream.
    drive(pool,"location",p,f"1+{reach}*(.4+.30*({flow}))",0)
    for axis,extent in enumerate((f"(.13+{reach*.3}*({flow})+.30*({wet}))",
                                  f"(.12+.32*({wet}))",f"(.032+.04*({wet}))")):
        drive(pool,"scale",p,f".0001+({stagger('p',impact,.10)})*{extent}",axis)
    # Differently phased ballistic droplets fan away from the contact point.
    # Each re-entry and relaunch occurs under the surface of the puddle.
    spray=stagger("p",impact,.16)
    for j in range(10):
        angle=j*2.39996
        phase=f"((4.7*{age}+{j*.317:.3f})%1)"
        drop=blob(scene,"Outfall spray",water,landing,(0,0,0),(.027,.026,.041))
        for axis,extent in enumerate((.29*math.cos(angle),.24*math.sin(angle))):
            drive(drop,"location",p,f"{extent:.4f}*{phase}*({spray})",axis)
        drive(drop,"location",p,f"(.16+.28*({pressure}))*4*{phase}*(1-{phase})-.045",2)
        for axis,extent in enumerate((.031,.029,.043)):
            drive(drop,"scale",p,f"{extent}*({spray})*sin(pi*{phase})",axis)
    return prog.result()
