"""Two opposed scale pans hang from a beam, remaining level around their pins."""
import math

from ..core import Progress, box, material, object_in


def _rod(scene,c,a,b,r,mat,parent):
    from mathutils import Vector
    v = Vector(b)-Vector(a)
    obj = box(scene,c,(Vector(a)+Vector(b))/2,(r,r,v.length),mat,parent)
    obj.rotation_euler = v.to_track_quat('Z','Y').to_euler()
    return obj


def _link(obj,axis,prog,term):
    anim = obj.animation_data
    curve = anim.drivers.find("rotation_euler",index=axis) if anim else None
    if curve is None:
        curve = obj.driver_add("rotation_euler",axis)
    driver = curve.driver
    n = len(driver.variables)
    previous = driver.expression if n else str(obj.rotation_euler[axis])
    var = driver.variables.new()
    var.name = f"load{n}"
    var.targets[0].id = prog.control
    var.targets[0].data_path = '["progress"]'
    driver.expression = f"{previous}+({term.replace('P',var.name)})"


def build(scene,target,frame_start,frame_end,**params):
    """Target origin is pivot. Angles in degrees, positive lowers the right pan."""
    prog = Progress(scene,"rigid/balance_beam",frame_start,frame_end,
                    params.get("registry"),params.get("region"))
    beam = target.get("jb_scale_beam")
    start = params.get("start_degrees",target.get("jb_scale_end",15))
    end = params.get("end_degrees",0)
    if beam and abs(target["jb_scale_end"]-start) > .0001:
        raise ValueError("The next beam interval must start at the preceding end angle")
    if beam is None:
        arm = params.get("arm",1.30)
        pw,pd = params.get("pan_size",(1.05,.79))
        suspension = params.get("suspension",.58)
        steel = material("Enamelled scale iron",(.065,.18,.20),.30)
        metal = material("Bronze scale fittings",(.64,.34,.095),.28)
        box(scene,"Scale plinth",(0,0,-1.07),(.78,.69,.12),steel,target)
        for y in (-.12,.12):
            _rod(scene,"Scale frame",(-.31,y,-1.02),(0,y,0),.09,steel,target)
            _rod(scene,"Scale frame",(.31,y,-1.02),(0,y,0),.09,steel,target)
        beam = object_in(scene,"Scale beam pivot",parent=target)
        target["jb_scale_beam"] = beam
        beam.rotation_euler.y = math.radians(start)
        box(scene,"Balance bar",(0,0,0),(2*arm+.10,.16,.12),metal,beam)
        box(scene,"Balance pointer",(0,-.17,.17),(.034,.034,.40),metal,beam)
        for side,key in ((-1,"left"),(1,"right")):
            hinge = object_in(scene,key.title()+" hanger pin",parent=beam)
            hinge.location.x = side*arm
            hinge.rotation_euler.y = -beam.rotation_euler.y
            target["jb_"+key+"_hinge"] = hinge
            # An outboard hanger leaves the volume above each pan free for stacked loads.
            _rod(scene,"Pan crosshead",(0,-pd*.49,0),(0,pd*.49,0),.028,metal,hinge)
            for x in (-pw*.47,pw*.47):
                for y in (-pd*.47,pd*.47):
                    _rod(scene,"Pan bridle",(0,y,0),(x,y,-suspension),.018,metal,hinge)
            tray = box(scene,key.title()+" scale tray",(0,0,-suspension-.032),
                       (pw,pd,.064),steel,hinge)
            deck = object_in(scene,key.title()+" load surface",parent=tray)
            deck.location.z = .032
            target["jb_"+key+"_pan"] = deck
    delta = math.radians(end-start)
    term = f"{delta}*(P+.105*sin(4*pi*P)*sin(pi*P)**2)"
    _link(beam,1,prog,term)
    for side,key in ((-1,"left"),(1,"right")):
        # Cancel the beam rotation at each pin; allow a small lagging pendulum.
        swing = f"{side*.040}*sin(4*pi*P)*sin(pi*P)**2"
        _link(target["jb_"+key+"_hinge"],1,prog,f"-({term})+{swing}")
    target["jb_scale_end"] = end
    return prog.result()
