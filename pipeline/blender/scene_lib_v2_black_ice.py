"""Dawn on one continuous lane. The right shoulder is an open geological section.

y=0 is the near expansion joint, z=4 the shared pavement surface. The approach
rests on soil; beyond the joint a real deck and girders span the creek.
"""
from math import cos, pi, sin, tau
from random import Random

import scene_lib as L
import scene_lib_v2 as S
import wjh_oneshot as W

V = W.View
DRIVER = V((1.86, -11.54, 5.39), (2.10, .33, 4.34), 36)
JOINT = V((14.1, -3.1, 5.6), (4.38, .76, 3.39), 36)
BEAD = (4.08, -2.55, 4.035)
VIEWS = {
    "approach": [(0, DRIVER), (.46, V((1.90, -10.54, 5.29), (2.30, .29, 4.30), 35))],
    "overnight": [(0, V((2.16, -9.7, 5.29), (2.58, -.05, 4.38), 36)),
                  (.38, V((2.63, -7.9, 5.19), (3.07, -.41, 4.25), 37)),
                  (.69, V((4.23, -4.15, 4.73), BEAD, 39))],
    "under_wheels": [(0, V((7.4, -6.0, 5.73), (4.46, -3.20, 3.85), 36)),
                     (.30, V((9.85, -4.50, 3.05), (4.71, -2.48, 2.77), 37)),
                     (.61, V((10.9, -3.65, 3.57), (4.51, -.72, 3.18), 36))],
    "across_joint": [(0, JOINT), (.29, V((12.7, 2.15, 2.36), (4.20, 3.50, 2.89), 36)),
                     (.54, JOINT), (.82, V((7.65, -2.16, 5.12), (3.92, .16, 4.02), 37))],
    "driver_seat": [(0, V((6.08, -1.71, 4.48), (3.83, .31, 4.02), 41)),
                    (.35, V((6.65, -.73, 5.32), (3.75, .65, 4.02), 39)),
                    (.69, V((5.98, -3.05, 5.70), (3.49, 1.73, 4.02), 37))],
    "before_bridge": [(0, V((8.1, -20.8, 8.42), (2.05, -5.9, 4.47), 35)),
                      (.32, V((6.6, -17.25, 7.7), (2.05, -.9, 4.31), 36)),
                      (.60, V((2.61, -9.2, 5.48), (2.56, .50, 4.20), 38)),
                      (.83, V((1.94, -10.28, 5.31), (2.30, .39, 4.27), 36))],
}


def pavement(m):
    # Road, its same-colour deck overlay, and joints all have actual thickness.
    for y0, y1, kind in ((-220, -.042, "Approach"), (.042, 24, "Span"), (24.07, 215, "Far road")):
        W.box(kind+" wearing course", (0, (y0+y1)/2, 3.94), (9.80, y1-y0, .12), m["road"], .012)
    for y0, y1 in ((-220,-.04), (24.07,215)):
        for top, bottom, key in ((3.88,3.47,"base"), (3.47,2.80,"loam"), (2.80,-4.5,"clay")):
            W.box("Exposed "+key, (0, (y0+y1)/2, (top+bottom)/2), (9.78, y1-y0, top-bottom), m[key])
    W.box("Reinforced deck", (0, 12, 3.59), (9.79, 24, .58), m["concrete"], .045)
    for x in (-3.85, -1.32, 1.32, 3.85):
        for z, width, h in ((3.21,.42,.17),(2.89,.11,.48),(2.60,.42,.10)):
            W.box("Steel bridge girder", (x,12,z), (width,23.95,h), m["iron"], .019)
    for y in (.2, 12, 23.8):
        W.box("Pier crosshead", (0,y,2.40), (8.78,.58,.32), m["concrete"], .055)
        for x in (-2.8,2.8):
            W.box("Pier stem", (x,y,-.62), (.86,.54,5.74), m["concrete"], .053)
    for y in (0,24.035):
        for dy in (-.052,.052):
            W.box("Joint angle", (0,y+dy,4.004), (9.78,.027,.009), m["steel"])
        W.box("Recessed expansion seal", (0,y,3.979), (9.78,.078,.024), m["rubber"])
    for x in (-4.12,4.12,-.103,.103):
        for y0,y1 in ((-210,-.073),(.073,23.96),(24.12,210)):
            W.box("Paint following the same level", (x,(y0+y1)/2,4.0035), (.105,y1-y0,.007),
                  m["paint"] if abs(x)>1 else m["yellow"])
    for side, start in ((-1,0), (1,8)):
        for y in range(start,25,2):
            W.box("Rail stanchion", (side*4.69,y,4.39), (.11,.14,.78), m["iron"], .015)
        for z in (4.45,4.75):
            W.box("Galvanised rail", (side*4.69,(start+24)/2,z), (.13,24-start+.12,.10), m["steel"], .028)
    # A modest warm stratum stops at the joint. The aggregate above it breaks up the cut face.
    for k in range(3):
        pts=[(4.903,-12+11.92*j/45,2.97+.10*k+.043*sin(j*.30+k)) for j in range(46)]
        W.stroke("Stored soil warmth",pts,.030 if k==1 else .018,m["warm"])
    rng=Random(384)
    for i in range(63):
        W.oval("Road base aggregate",(4.895,rng.uniform(-10,-.12),rng.uniform(3.54,3.81)),
               (.026,rng.uniform(.034,.090),rng.uniform(.018,.044)),m["stone"])


def film(name, x,y,rx,ry,mat,z=4.014, parent=None):
    profile=[]
    for i in range(72):
        a=tau*i/72
        r=1+.066*sin(3*a+.56)+.049*cos(5*a)
        profile.append((rx*r*cos(a),ry*r*sin(a),0))
    return W.prism(name,profile,(0,0,.0035),mat,(x,y,z),parent)


def surface_action(tl,m):
    for x in (1.31,2.88):
        film("Wet headlamp track",x,-1.8,.49,1.55,m["wet"])
        film("Clear ice in the same headlamp beam",x,2.30,.55,2.12,m["ice"])
    film("Shoulder water",4.06,-2.65,.38,.57,m["wet"])
    film("Water at the expansion joint",3.83,-.51,.52,.40,m["wet"])
    film("Thin glaze over the edge line",3.84,.89,.65,.79,m["ice"])
    W.oval("Bead beside the painted line",BEAD,(.055,.063,.036),m["water"])
    start=tl.cue("across_joint","drop",.69)
    for i,(x,y) in enumerate(((3.86,-.52),(3.88,.91))):
        for k in range(3):
            ring=W.stroke("Surface wave",[(.25*cos(tau*j/60),.25*sin(tau*j/60),0) for j in range(60)],
                          .0055,m["ripple"],cyclic=True)
            ring.location=(x,y,4.022)
            def phase(t, k=k):
                return (t*.71+k/3) % 1
            W.bake(tl,ring,"scale",lambda t:(.002+phase(t),.002+phase(t),1))
            # The liquid crest thins away before it repeats. The ice loses its last crest altogether.
            W.bake(tl,ring.data,"bevel_depth",lambda t:.0055*sin(pi*phase(t))**2
                   *(1-W.ramp(t,start,.95) if i else 1))
    root=W.group("Air crossing both deck faces",(4.99,0,0))
    on,off=tl.bstart("across_joint"),tl.bstart("driver_seat")
    W.bake(tl,root,"scale",lambda t:(W.ramp(t,on-.35,.73)*(1-W.ramp(t,off-1.5,.9)),)*3)
    for k,(z,dy) in enumerate(((4.35,.42),(2.95,.72))):
        def path(u,z=z,dy=dy):
            return (.15+.075*sin(tau*u),dy+6.1*u,z+.11*sin(tau*u-.5))
        pts=[path(j/70) for j in range(71)]
        W.stroke("Cool air streamline",pts,.042,m["cool"],root)
        # Air curls round the exposed side edge, leaving the asphalt visible between the currents.
        end=pts[-1]
        W.stroke("Flow arrow",[(end[0],end[1]-.34,end[2]+.14),end,(end[0],end[1]-.34,end[2]-.14)],
                 .045,m["cool"],root)
        for i in range(4):
            grain=W.oval("Air tracer",pts[0],(.052,.19,.052),m["coldtip"],root)
            def phase(t,i=i): return (t*.24+i/4)%1
            W.bake(tl,grain,"location",lambda t:path(phase(t)))
            W.bake(tl,grain,"scale",lambda t:(.051*sin(pi*phase(t)),.19*sin(pi*phase(t)),.051*sin(pi*phase(t))))
    wrap=[(-.50+.76*sin(pi*j/44),1.19+.024*j,3.68+.69*cos(pi*j/44)) for j in range(45)]
    W.stroke("Air around the cut edge",wrap,.030,m["cool"],root)
    thaw=W.group("Sunlit patch thaws", (2.92,3.2,4.022))
    film("Liquid catching the dawn",0,0,.59,1.11,m["wet"],z=0,parent=thaw)
    sun=tl.cue("driver_seat","sunrise",.58)
    W.bake(tl,thaw,"scale",lambda t:(.01+.99*W.ramp(t,sun,2.2)*(1-W.ramp(t,tl.bstart("before_bridge"),2)),)*3)


def car(name, origin, m, open_cabin=False):
    root=W.group(name,origin)
    W.box("Sill and underbody",(0,0,.38),(1.76,3.98,.30),m["rubber"],.12,root)
    W.box("Painted beltline",(0,0,.58),(1.79,3.91,.37),m["car"] if open_cabin else m["other"],.14,root)
    W.box("Pressed bonnet",(0,1.34,.77),(1.72,1.28,.18),m["car"] if open_cabin else m["other"],.08,root)
    for x in (-.89,.89):
        for y in (-1.24,1.22):
            W.oval("Road tyre",(x,y,.312),(.135,.312,.312),m["rubber"],root)
            W.oval("Pressed wheel",(x*1.1,y,.312),(.057,.199,.199),m["steel"],root)
    for x in (-.75,.75):
        W.stroke("Windscreen pillar",[(x,.81,.80),(x*.90,.14,1.47)],.047,m["iron"],root)
        W.box("Headlamp lens",(x,1.96,.62),(.30,.085,.14),m["lamp"],.038,root)
        W.box("Tail lamp",(x,-1.94,.63),(.25,.046,.13),m["red"],.025,root)
    if open_cabin:
        # The camera passes the open windscreen above the dash. No opaque cabin proxy occupies the driver's seat.
        W.box("Upper dashboard",(0,.48,.89),(1.62,.43,.15),m["rubber"],.068,root)
        W.box("Rear roof section",(0,-.91,1.49),(1.39,1.11,.09),m["car"],.04,root)
        W.stroke("Steering wheel",[(-.32+.19*cos(tau*j/40),.27+.052*sin(tau*j/40),
                                    .99+.17*sin(tau*j/40)) for j in range(40)],.025,m["rubber"],root,True)
        for x in (-.75,.75):
            W.light("Paired low beam",(x,2.03,.63),(x*1.12,12,.0),2150,"ffedc4",.095,"SPOT",root,cone=.52)
    else:
        W.box("Roof and glazing",(0,-.22,1.015),(1.48,1.93,.72),m["glazing"],.22,root)
        W.box("Roof skin",(0,-.31,1.378),(1.32,1.46,.075),m["other"],.035,root)
    return root


def dawn(tl,m):
    rng=Random(227)
    W.box("Creek water",(0,10,-3.74),(1500,1500,.20),m["stream"])
    # Cut face is only on the camera side. The opposite bank is continuous through the horizon.
    for x,y,sx,sy in ((-98,-105,186,210),(-98,125,186,201),(99,-112,188,198),
                      (99,130,188,206),(113,-7,185,50)):
        W.box("Riverbank meadow",(x,y,-.30),(sx,sy,8.31),m["meadow"],.25)
    W.box("Side lane at the approach",(11.2,-9.4,3.92),(12.6,4.9,.16),m["road"],.040)
    W.prism("Far turnout", [(-4.90,28.3,3.89),(-4.90,34.4,3.89),(-17.55,63.2,3.89),(-21.45,61.3,3.89)],
            (0,0,.11),m["road"])
    for i in range(48):
        x=rng.choice((-1,1))*rng.uniform(24,135)
        y=rng.choice((-1,1))*rng.uniform(31,165)
        h=rng.uniform(3.4,6.8)
        W.box("Riverside trunk",(x,y,3.85+h*.32),(.32,.32,h*.70),m["bark"],.055)
        W.oval("Early winter canopy",(x,y,3.85+h*.75),(h*.33,h*.35,h*.44),m["trees"])
    for i in range(15):
        x=-185+i*28
        W.oval("Layered valley ridge",(x,165+rng.uniform(3,40),4),(50,38,rng.uniform(15,27)),m["ridge"])
    for x,y in ((-4.62,-9),(-4.62,5),(-4.62,19.4),(4.62,16.7),(-4.62,41),(4.62,39)):
        W.box("Lamp base",(x,y,4.17),(.42,.42,.39),m["concrete"],.045)
        W.stroke("Streetlight mast",[(x,y,4.2),(x,y,9.02),(x*.86,y,9.26),(x*.69,y,9.26)],.072,m["iron"])
        W.box("Streetlight shoe",(x*.69,y,9.22),(.64,.31,.12),m["iron"],.05)
        W.box("Light diffuser",(x*.69,y,9.14),(.58,.27,.038),m["lamp"],.016)
        W.light("Streetlight pool",(x*.69,y,9.09),(x*.45,y+.4,4),680,"ffe1a5",.95)
    sign=W.group("Bridge warning sign",(4.53,.99,4.0))
    W.box("Signpost",(0,0,.90),(.075,.09,1.8),m["steel"],.012,sign)
    for size,y,mat in ((.55,0,m["trim"]),(.493,-.036,m["yellow"])):
        W.prism("Reflective warning diamond",[(-size,y,1.78),(0,y,1.78+size),(size,y,1.78),
                (0,y,1.78-size)],(0,-.027,0),mat,parent=sign,bevel=.012)
    for side in (-1,1):
        W.stroke("Generic bridge pictogram",[(side*.19,-.074,1.56),(side*.136,-.074,1.68),
                 (side*.136,-.074,1.9),(side*.19,-.074,2.01)],.033,m["trim"],sign)
    car("Viewpoint car",(2.08,-11.30,4.009),m,open_cabin=True)
    lead=car("Car ahead",(11,-9.4,4.009),m)
    entry=tl.bstart("before_bridge")-6.5
    leave=tl.cue("before_bridge","ease",.02)
    def lead_pose(t):
        u=W.ramp(t,entry,6.15)
        gap=W.ramp(t,leave,6.4)
        depart=W.ramp(t,leave+7.0,9.2)
        # Enter from the domestic side lane, widen the following gap and take the far turnout.
        return (11-8.95*sin(pi*u/2)-21*depart, -9.4+8.8*(1-cos(pi*u/2))+17*gap+44*depart,4.009)
    W.bake(tl,lead,"location",lead_pose)
    W.bake(tl,lead,"rotation_euler",lambda t:(0,0,pi/2*(1-W.ramp(t,entry,6.15))+.41*W.ramp(t,leave+7,9)))


def b_black_ice(ctx,params):
    tl=W.TL(ctx)
    sun=S.daylight(ctx,sun_az=-65,sun_elev=5,sky_strength=.094,sun_energy=.60,
               hdri=False,cloud_gain=1.25,aerosol=.65,exposure=.25)
    morning=tl.cue("driver_seat","sunrise",.58)
    W.bake(tl,sun.data,"energy",lambda t:.60+1.55*W.ramp(t,morning,1.8)
           *(1-W.ramp(t,tl.bstart("before_bridge")+4,3)))
    L.fog(.004,L.hexc("c6d5db"),start=60)
    m={key:W.material("Frost "+key,color,r,metal,coat,bump) for key,color,r,metal,coat,bump in (
        ("road","343b43",.43,.06,.39,.19),("base","65707a",.89,0,0,.28),("loam","886c53",.85,0,0,.30),
        ("clay","775b48",.91,0,0,.35),("stone","8c908e",.86,0,0,.26),("concrete","a4abb0",.81,.02,0,.18),
        ("iron","486274",.40,.50,.12,.05),("steel","98a9b4",.28,.74,.15,0),("trim","253643",.53,.22,0,0),
        ("rubber","26303a",.77,0,0,.11),("paint","dedecb",.46,.03,.27,.05),("yellow","e9ba4e",.40,.08,.33,0),
        ("stream","4b8596",.23,.13,.6,.06),("meadow","929b87",.93,0,0,.18),("ridge","8099a4",.86,0,0,.10),
        ("bark","6b655b",.88,0,0,.21),("trees","657e73",.84,0,0,.20),("car","526a78",.25,.51,.65,0),
        ("other","a9654e",.28,.44,.62,0),("glazing","405965",.16,.4,.65,0))}
    m.update(wet=W.glass("Water on asphalt","58727c",1.333,.34), ice=W.glass("Transparent road ice","a9c7d3",1.31,.26),
             water=W.glass("Rain bead","9cd2df",1.333,.77),ripple=W.material("Water crest","87a8ad",.17,.18,.55),
             lamp=W.glow("Warm lamps","ffe3ad",3.1),red=W.glow("Rear lights","f55a47",1.7),
             cool=W.glow("Cold air","4ed1df",1.0),coldtip=W.glow("Air crest","b9eaf2",1.3),
             warm=W.glow("Soil heat","df9653",.80))
    pavement(m)
    surface_action(tl,m)
    dawn(tl,m)
    W.light("Open sky fill",(9,-3,11),(4,1,3.5),1250,"d2e7fa",8)
    W.light("Dawn skimming the ice",(-3,8,6.7),(4.0,.4,4.01),790,"ffdaac",3.5)
    W.camera(ctx,tl,VIEWS,aperture=19)


S.V2_BUILDERS["black_ice_oneshot"] = b_black_ice
