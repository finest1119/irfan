"""Hydrostatic relief insert: a threaded body and an edge-hinged check flap."""
import math

from ..core import drive, material, object_in, stagger
from ..process_geometry import disk, start, tube


def hardware(scene,root):
    brass=material("Weathered valve bronze",(.43,.235,.069),.36)
    dark=material("Valve gasket",(.044,.062,.064),.5)
    body=object_in(scene,"Threaded insert",parent=root)
    disk(scene,"Valve sleeve",.56,-.20,.015,brass,body,.39)
    disk(scene,"Annular seat",.48,.015,.067,dark,body,.37)
    pts=[]
    for j in range(121):
        a=math.tau*j/40
        pts.append((.56*math.cos(a),.56*math.sin(a),-.18+.00145*j))
    tube(scene,"Thread crest",pts,.018,brass,body,8)
    hinge=object_in(scene,"Flap hinge",parent=body)
    hinge.location=(0,.386,.079)
    cover=disk(scene,"Relief flap",.395,0,.043,material("Flap enamel",(.15,.43,.44),.31),hinge)
    cover.location.y=-.386
    tube(scene,"Hinge pin",[(-.17,0,0),(.17,0,0)],.041,brass,hinge)
    return body,hinge


def build(scene,target,frame_start,frame_end,**params):
    mode=params.get("mode","seat_lift")
    if mode not in ("seat","seat_lift","flow","retest"):
        raise ValueError("Expected seat, seat_lift, flow or retest")
    prog,root=start(scene,target,"flow/valve_flap",frame_start,frame_end,params)
    body,hinge=hardware(scene,root)
    seat=mode in ("seat","seat_lift")
    seat_end=.65 if mode=="seat_lift" else 1
    q=stagger("p",0,seat_end)
    if seat:
        travel=params.get("seat_height",.56)
        drive(body,"location",prog.control,f"{travel}*(1-({q}))",2)
        drive(body,"rotation_euler",prog.control,f"-3.8*(1-({q}))",2)
    if mode!="seat":
        onset={"seat_lift":seat_end,"retest":.5,"flow":0}[mode]
        lift=stagger("p",onset,1-onset)
        start_angle=math.radians(params.get("start_degrees",8 if mode=="flow" else 0))
        angle=math.radians(params.get("open_degrees",8 if mode=="seat_lift" else 45))-start_angle
        drive(hinge,"rotation_euler",prog.control,
              f"-({start_angle})-({angle})*({lift})*(1+.055*sin(5*pi*({lift})))",0)
        mat=params.get("water_material") or material("Clear groundwater",(.09,.57,.62),.21)
        if mode=="retest":
            # In a section view the rising head is visible below the seated
            # disc before the opening threshold at half load.
            column=disk(scene,"Pressure head",.353,0,1,mat,body)
            column.location.z=-.78
            drive(column,"scale",prog.control,".10+.70*min(1,2*p)",2)
        # A short sheet issues from the front crescent, spreading over the flange.
        lip=object_in(scene,"Trickle source",parent=body)
        lip.location=(0,-.34,.052)
        stream=tube(scene,"Valve trickle",[(0,-.43*t/24,.11*math.sin(math.pi*t/24)-.038*t/24)
                                         for t in range(25)],.025,mat,lip)
        for axis,scale in enumerate((3.8,1,1)):
            drive(stream,"scale",prog.control,f".001+{scale}*({lift})",axis)
    return prog.result()
