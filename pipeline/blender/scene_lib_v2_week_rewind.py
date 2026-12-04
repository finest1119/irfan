"""Five miniatures on one sunlit desk calendar. X decreases as the dates rewind.

One Manhattan avenue joins its Saturday entry to its Thursday preparation area.
The three Wednesday places share one wide leaf. The station has a working hatch
with a real aperture: the camera travels through the centre, then backs out.
"""
from math import cos, pi, sin, tau
from random import Random

import scene_lib as L
import scene_lib_v2 as S
import wjh_oneshot as W

V = W.View
PAPER = 2.36
SAT = V((28,-9.5,7.54), (28,3.62,5.43), 38)
PORT = -15
UK = -30
ORB = -45
VIEWS = {
    "saturday_square": [(0,SAT), (.48,V((27.6,-7.65,7.02),(28,3.50,5.62),39))],
    "friday_brussels": [(0,V((14.7,-10.8,8.8),(14,-.2,3.49),37)),
                        (.40,V((13.55,-7.32,6.29),(14,-.45,3.78),37)),
                        (.68,V((14,-8.95,5.61),(14,-.68,4.75),39))],
    "thursday_new_york": [(0,V((-.4,-8.1,6.8),(0,3.50,3.52),36)),
                          (.36,V((.68,-4.65,5.89),(.2,3.42,3.37),38)),
                          (.67,V((.43,-1.67,4.36),(.17,2.69,3.02),37))],
    "wednesday_washington": [(0,V((-15.52,-9.90,5.91),(-15.30,-.49,3.35),39)),
                             (.49,V((-15.80,-7.10,5.42),(-15.02,-.29,3.24),37)),
                             (.76,V((-14.20,-8.37,6.42),(-14.69,.10,3.22),38))],
    "wednesday_britain": [(0,V((-30.35,-7.35,5.94),(-30.03,.30,4.25),39)),
                          (.39,V((-30.35,-6.00,5.48),(-30.11,.08,4.32),39)),
                          (.72,V((-30.18,-5.83,5.13),(-29.85,.23,4.11),38)),
                          (.88,V((-30.57,-2.53,6.65),(-30.61,-.02,4.79),39))],
    "wednesday_orbit": [(0,V((-45,-6.85,4.67),(-45,-1.1,4.48),35)),
                        (.29,V((-45,-3.56,4.53),(-45,2.68,4.14),35)),
                        (.49,V((-45,-.51,4.51),(-45,5.14,4.05),36)),
                        (.76,V((-44.98,-.27,5.11),(-45,5.23,4.03),36))],
    "forward_to_saturday": [(0,V((-45,-4.23,4.73),(-45,3.95,4.20),35)),
                            (.20,V((-39,-10.2,7.2),(-34,-5.15,2.90),36)),
                            (.43,V((-16,-10.7,8.2),(-10,-4.90,3.02),36)),
                            (.67,V((-.42,-9.1,7.0),(0,2.75,3.50),36)),
                            (.80,V((14,-10.2,7.2),(14,-.54,3.37),36)),
                            (.93,V((28,-10.45,7.85),(28,3.62,5.42),38))],
}


def disc(name,loc,r,h,mat,parent=None):
    return W.lathe(name,loc,[(r*.96,0),(r,.12*h),(r,.88*h),(r*.96,h)],mat,parent,52)


def calendar(tl,m):
    rng=Random(2811)
    W.box("Oak work table",(-7,-.1,1.60),(99,22.5,.78),m["oak"],.22)
    for x in (-52,38):
        for y in (-8,8):
            W.box("Trestle foot",(x,y,.68),(1.13,1.16,1.35),m["oak"],.11)
    W.box("Linen calendar cover",(-7.3,.75,2.02),(91.5,15.7,.17),m["cover"],.08)
    # Saturday, Friday, Thursday and ONE three-column Wednesday, each with a fore-edge.
    for x0,x1,tab in ((21,35,"gold"),(7,21,"sage"),(-7,7,"rust"),(-52,-7,"blue")):
        x=(x0+x1)/2
        for z,h,col in ((2.126,.042,"pageEdge"),(2.173,.052,"paper"),(2.226,.054,"pageEdge"),
                        (2.3065,.107,"paper")):
            W.box("Calendar leaf",(x,.83,z),(x1-x0-.075,14.5,h),m[col],.024)
        W.box("Index tab",(x1-.99,-6.53,2.27),(1.77,.74,.10),m[tab],.045)
        for y in (-4.99,6.65):
            W.box("Ruled calendar border",(x,y,2.361),(x1-x0-.58,.031,.008),m["rule"])
    for x in (-37.5,-22.5):
        W.box("Columns on the Wednesday leaf",(x,.82,2.361),(.026,11.6,.008),m["rule"])
    for x in range(-51,36,3):
        for y in (-6.33,-5.51):
            disc("Punched binding eyelet",(x,y,2.369),.124,.026,m["iron"])
        pts=[(x,-5.92+.48*cos(a),2.40+.66*sin(a)) for a in [pi*j/48 for j in range(49)]]
        W.stroke("Brass wire binding",pts,.073,m["brass"])
    for x,beat in ((20.99,"friday_brussels"),(6.99,"thursday_new_york"),(-7.01,"wednesday_washington")):
        hinge=W.group("Turning page corner",(x,-4.79,2.374))
        verts=[]
        for i in range(19):
            t=i/18
            verts.extend(((1.60*t,0,.19*t*t),(1.60*t,2.2*(1-t)+.01,.19*t*t+.035)))
        W.mesh("Curled paper leaf",verts,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(18)],m["paper"],parent=hinge)
        on=tl.bstart(beat)
        W.bake(tl,hinge,"rotation_euler",lambda t:(0,-1.82*W.ramp(t,on-1.45,1.35)
               *(1-W.ramp(t,tl.bstart("forward_to_saturday")+7,4.8)),0))
    W.box("Courtyard stone",(-7,5,-.20),(650,650,.38),m["paving"],.04)
    # Real scenery behind the calendar keeps the upper frame calm and sunlit.
    for i in range(16):
        x=-108+i*14;h=rng.uniform(5,12);y=rng.uniform(49,66)
        W.box("Reading terrace wing",(x,y,h/2),(12.8,5.8,h),m["limestone"],.21)
        W.box("Cornice",(x,y,h+.08),(13.05,6.08,.22),m["paper"],.07)
        for j in (-1,0,1):
            W.box("Recessed arcade",(x+j*3.2,y-2.94,h*.53),(2.06,.13,h*.60),m["farGlass"],.10)
    for i in range(21):
        x=-103+10*i;y=rng.uniform(29,44);h=rng.uniform(4,7)
        W.box("Courtyard tree trunk",(x,y,h*.32),(.44,.41,h*.65),m["oak"],.06)
        W.oval("Courtyard foliage",(x,y,h*.82),(h*.39,h*.35,h*.45),m["foliage"])


def figure(name,loc,coat,m,parent=None,greeting=False):
    """Unmarked clothed miniature, facing the camera side (-Y). All dimensions are local."""
    root=W.group(name,loc,parent)
    for s in (-1,1):
        W.box("Boot",(s*.093,-.045,.075),(.138,.21,.15),m["iron"],.038,root)
        W.oval("Trouser leg",(s*.09,0,.29),(.086,.096,.245),coat,root)
    W.oval("Coverall torso",(0,0,.657),(.218,.135,.287),coat,root)
    W.box("Collar",(0,-.025,.894),(.201,.15,.06),m["paper"],.026,root)
    W.oval("Face",(0,-.014,1.02),(.132,.126,.158),m["skin"],root)
    W.oval("Hair",(0,.019,1.109),(.13,.109,.084),m["hair"],root)
    for x in (-.048,.048):
        W.oval("Eye",(x,-.131,1.044),(.015,.011,.014),m["hair"],root)
    W.oval("Nose",(0,-.134,1.008),(.026,.028,.034),m["skin"],root)
    W.stroke("Expression",[(-.042,-.129,.979),(0,-.137,.968),(.042,-.129,.979)],.006,m["hair"],root)
    W.stroke("Coverall zip",[(0,-.123,.50),(0,-.140,.72),(0,-.087,.86)],.008,m["alloy"],root)
    for s in (-1,1):
        arm=W.group("Sleeve pivot",(s*.183,0,.803),root)
        if s<0 and greeting:
            arm.rotation_euler.y=1.70
        else:
            arm.rotation_euler.y=-s*.15
        W.oval("Sleeve",(0,0,-.139),(.073,.070,.163),coat,arm)
        W.oval("Hand",(0,-.012,-.306),(.057,.060,.075),m["skin"],arm)
    return root


def balloon(name,loc,radii,m,parent):
    centre=W.group(name,loc,parent)
    W.oval("Gored envelope",(0,0,0),radii,m["gold"],centre)
    rx,ry,rz=radii
    for i in range(12):
        a=tau*i/12
        pts=[(1.003*rx*cos(b)*cos(a),1.003*ry*cos(b)*sin(a),rz*sin(b))
             for b in [-pi*.47+j*pi*.94/40 for j in range(41)]]
        W.stroke("Foil seam",pts,.012,m["seam"],centre)
    return centre


def new_york(tl,m):
    root=W.group("One Manhattan avenue",(0,0,PAPER+.012))
    W.box("Avenue",(14,4.02,.085),(37.2,2.83,.17),m["slate"],.055,root)
    for y in (2.28,5.78):
        W.box("Kerbed sidewalk",(14,y,.115),(37.24,.69,.23),m["limestone"],.036,root)
    for x in range(-4,33,2):
        W.box("Avenue paint",(x,4.02,.178),(.83,.055,.012),m["paper"],.004,root)
    rng=Random(501)
    for side,y in ((-1,1.20),(1,6.90)):
        for x in (-3.45,-1.94,2.43,4.03,7,10,13,16,19,22,24.65,26.1,29.97,31.6):
            # Breaks in the near row open up BOTH views into the street.
            if side==-1 and 5<x<24:
                continue
            h=rng.uniform(1.40,3.56);w=rng.uniform(1.08,1.38)
            wall=m[rng.choice(("brick","limestone","stone"))]
            W.box("City block",(x,y,h/2+.02),(w,1.28,h),wall,.048,root)
            W.box("Setback crown",(x,y,h+.23),(w*.77,1.02,.43),wall,.046,root)
            for floor in range(1,int(h/.54)+1):
                for col in (-1,1):
                    W.box("Inset sash",(x+col*w*.22,y-.651,floor*.47),(.24,.032,.24),m["farGlass"],.014,root)
    sat=W.group("Saturday calendar entry",(28,3.73,0),root)
    canopy=balloon("Planned gold balloon",(0,0,3.07),(1.16,.96,1.40),m,sat)
    up=tl.cue("saturday_square","entry",.21)
    down=tl.bstart("forward_to_saturday")+2.0
    def lift(t):
        return .71*W.ramp(t,up-.42,1.65)*(1-W.ramp(t,down,3.2))
    W.bake(tl,canopy,"location",lambda t:(0,0,3.07+lift(t)))
    for sx,sy in ((-.70,-.40),(.70,-.40),(-.65,.46),(.65,.46)):
        W.box("Tether ballast",(sx,sy,.27),(.27,.23,.18),m["iron"],.025,sat)
        tether=W.stroke("Balloon tether",[(sx,sy,0),(sx*.72,sy*.62,.74),(sx*.26,sy*.25,1.52)],
                        .016,m["cord"],sat)
        tether.location=(0,0,.35)
        W.bake(tl,tether,"scale",lambda t:(1,1,1+lift(t)/1.52))
    # The Thursday balloon is off-route, on a padded assembly mat at the seam.
    W.box("Inflation pad",(.12,2.50,.259),(2.65,1.0,.054),m["sage"],.024,root)
    soft=balloon("Balloon losing gas",(.09,2.51,.99),(1.08,.52,.70),m,root)
    let=tl.cue("thursday_new_york","gas",.80)
    def loss(t):
        return W.ramp(t,let-.72,1.96)
    W.bake(tl,soft,"scale",lambda t:(1+.11*loss(t),1+.12*loss(t),1-.78*loss(t)))
    W.bake(tl,soft,"location",lambda t:(.09,2.51,.287+.70*(1-.78*loss(t))))
    for x,y in ((-1.03,2.16),(1.22,2.70)):
        o=figure("Ground crew",(x,y,.23),m["rust"],m,root)
        o.scale=(.67,)*3


def map_relief(name, parent, loc, outline, scale, m):
    # Unlettered, north-up locator reliefs. Place labels stay in the 2D overlay.
    x_span = max(x for x, z in outline) - min(x for x, z in outline)
    z_span = max(z for x, z in outline) - min(z for x, z in outline)
    W.box(name+" backing",loc,(x_span*scale+.14,.050,z_span*scale+.14),m["paper"],.023,parent)
    profile=[(scale*x,-.031,scale*z) for x,z in outline]
    W.prism(name,profile,(0,-.019,0),m["sage"],loc,parent)


def brussels(tl,m):
    root=W.group("Brussels meeting room",(14,-.15,PAPER+.01))
    W.box("Conference floor",(0,0,.08),(6.1,4.6,.16),m["sage"],.105,root)
    # A neutral colonnade gives the civic setting depth without insignia.
    for x in (-2.4,-1.45,-.5,.5,1.45,2.4):
        W.box("Stone pier",(x,1.91,1.09),(.21,.27,1.85),m["limestone"],.038,root)
    W.box("Lintel",(0,1.91,2.10),(5.22,.46,.22),m["stone"],.04,root)
    map_relief("Belgium locator",root,(-1.42,1.73,1.55),
               [(-.86,.28),(-.50,.51),(-.29,.46),(-.10,.59),(.14,.48),(.38,.57),
                (.59,.38),(.50,.19),(.76,.08),(.69,-.18),(.49,-.31),(.48,-.56),
                (.24,-.60),(-.06,-.41),(-.27,-.45),(-.48,-.20),(-.63,-.13)],.48,m)
    disc("Round table pedestal",(0,0,.16),.46,.82,m["brass"],root)
    disc("Walnut meeting table",(0,0,.97),1.87,.16,m["oak"],root)
    for i in range(8):
        a=tau*i/8
        if sin(a)<-.75:
            continue
        x,y=2.15*cos(a),1.68*sin(a)
        W.box("Conference chair",(x,y,.59),(.43,.40,.15),m["cover"],.055,root)
        W.box("Chair base",(x,y,.35),(.11,.11,.34),m["iron"],.022,root)
        W.box("Chair back",(x+.14*cos(a),y+.14*sin(a),.81),(.34,.12,.47),m["cover"],.048,root)
    hinge=W.group("Budget folio hinge",(0,.86,1.16),root)
    W.box("Folio cover",(0,-.69,.035),(2.55,1.39,.07),m["blue"],.035,hinge)
    W.bake(tl,hinge,"rotation_euler",lambda t:(-1.87*W.ramp(t,tl.bstart("friday_brussels")-.3,1.60),0,0))
    W.box("Unfilled budget sheet",(0,-.10,1.153),(2.33,1.37,.034),m["paper"],.018,root)
    W.stroke("Blank total rule",[(-.72,-.47,1.175),(.72,-.47,1.175)],.012,m["rule"],root)
    for i in range(7):
        x=.044+(i-3)*.493
        W.box("Annual folder tab",(x,-1.02,1.29),(.455,.14,.29),m[("blue","sage","rust")[i%3]],.037,root)
        W.box("Index inset",(x,-1.098,1.32),(.28,.012,.080),m["paper"],.007,root)


def harbour(tl,ctx,m):
    quay=W.group("American port",(PORT,0,PAPER+.01))
    W.box("Harbour basin",(0,0,.12),(8.2,4.42,.24),m["water"],.08,quay)
    W.box("Quayside",(0,1.52,.35),(8.25,1.40,.46),m["stone"],.05,quay)
    for x in (-3.5,-1.75,.0,1.75,3.5):
        W.box("Wharf fender",(x,.77,.35),(.19,.13,.54),m["iron"],.028,quay)
    for x in (-2.64,2.46):
        for d in (-.32,.32):
            W.stroke("Crane legs",[(x+d,1.13,.58),(x+d*.6,1.50,2.89)],.094,m["brass"],quay)
        W.stroke("Quayside boom",[(x-.56,1.62,2.63),(x,1.48,3.31),(x+.90,.28,2.63)],
                 .081,m["brass"],quay)
        W.stroke("Crane cable",[(x+.89,.29,2.62),(x+.89,.29,1.98)],.013,m["iron"],quay)
    map_relief("Mainland US locator",quay,(.06,1.43,1.15),
               [(-1.12,.59),(-.77,.52),(.15,.47),(.39,.37),(.48,.46),(.60,.27),(.84,.36),
                (1.07,.60),(1.13,.44),(.86,.18),(.76,-.08),(.57,-.26),(.67,-.57),(.56,-.56),
                (.42,-.29),(.16,-.32),(-.06,-.50),(-.17,-.39),(-.31,-.55),(-.46,-.30),
                (-.72,-.25),(-.96,-.13),(-1.08,.10),(-1.17,.35)],.63,m)
    W.box("Quayside map stand",(.06,1.48,.83),(.11,.12,.50),m["iron"],.018,quay)
    ship=W.group("Offshore container vessel",(-1.19,-.67,.23),quay)
    hull=[(-1.85,-.38,0),(1.27,-.38,0),(1.89,-.14,0),(2,0,0),(1.89,.14,0),(1.27,.38,0),(-1.85,.38,0)]
    W.prism("Ship hull",hull,(0,0,.46),m["cover"],parent=ship,bevel=.068)
    W.box("Deckhouse",(-1.43,.01,.71),(.53,.68,.54),m["paper"],.041,ship)
    W.box("Bridge glazing",(-1.42,-.34,.79),(.48,.031,.14),m["farGlass"],.014,ship)
    tagged=None
    for i in range(4):
        for j in range(2):
            x,y=-.83+i*.56,-.185+j*.37
            col=m[("rust","blue","sage")[(i+2*j)%3]]
            W.box("Unmarked cargo box",(x,y,.65),(.535,.34,.37),col,.022,ship)
            for dx in (-.20,-.10,0,.10,.20):
                W.box("Container ribs",(x+dx,y-.175,.65),(.017,.013,.29),col,.003,ship)
            if i==2 and j==0:
                tagged=W.box("Container carrying the proposed tag",(x,y,.99),(.535,.34,.31),m["rust"],.022,ship)
                W.stroke("Tag eyelet",[(x+.04,y-.175,1.06),(x+.11,y-.183,1.23)],.014,m["brass"],ship)
    S.anchor(ctx,"offshore_container",tagged,(.11,-.18,.20))
    on=tl.bstart("wednesday_washington")
    end=tl.bend("wednesday_washington")
    W.bake(tl,ship,"location",lambda t:(-1.19+2.2*W.ramp(t,on-.65,end-on+.75),-.67,.23))
    for j in range(3):
        W.stroke("Short wake",[(-1.82,-.31+j*.31,.015),(-2.23,-.42+j*.42,.019),
                 (-2.66,-.55+j*.55,.016)],.018,m["wake"],ship)


def kitchen(tl,m):
    root=W.group("British kitchen",(UK,0,PAPER+.01))
    W.box("Painted cabinet",(0,.32,.59),(4.71,1.95,1.17),m["blue"],.065,root)
    for x in (-1.56,0,1.56):
        W.box("Panelled cabinet door",(x,-.67,.61),(1.46,.07,1.01),m["sage"],.044,root)
        W.box("Drawer pull",(x,-.728,.96),(.37,.064,.044),m["brass"],.017,root)
    W.box("Worktop",(0,.32,1.21),(4.89,2.10,.16),m["limestone"],.058,root)
    # An open sash looks onto the sunlit terrace. No enclosing wall between the lens and the hob.
    for x in (-2.19,0,2.19):
        W.box("Window stile",(x,1.45,2.59),(.11,.12,2.68),m["paper"],.02,root)
    for z in (1.42,2.80,3.86):
        W.box("Window rail",(0,1.45,z),(4.48,.12,.11),m["paper"],.02,root)
    kettle=W.group("Enamel stovetop kettle",(-.61,-.03,1.31),root)
    disc("Hotplate",(0,0,0),.63,.071,m["iron"],kettle)
    W.lathe("Pale enamel body",(0,0,.073),[(.33,0),(.47,.06),(.54,.31),(.53,.54),
            (.44,.67),(.34,.74)],m["enamel"],kettle,64)
    W.lathe("Brass kettle lid",(0,0,.795),[(.36,0),(.37,.028),(.31,.097),(.17,.14)],m["brass"],kettle)
    W.oval("Lid knob",(0,0,.985),(.128,.12,.09),m["iron"],kettle)
    handle=[(.55*cos(a),.06,.57+.64*sin(a)) for a in [pi*j/42 for j in range(43)]]
    W.stroke("Arched kettle handle",handle,.080,m["iron"],kettle)
    spout=W.lathe("Rolled pouring spout",(-.37,-.12,.40),[(.17,0),(.152,.20),(.11,.48),(.12,.52),
                  (.091,.52),(.08,.41)],m["enamel"],kettle)
    spout.rotation_euler.y=-.86
    # Fine steam travels up from the spout rather than covering the face of the bill.
    for k in range(3):
        pts=[(-.75+.068*sin(tau*(j/30+.32*k)), -.11+.026*k, .76+j*.019) for j in range(31)]
        steam=W.stroke("Backlit steam wisp",pts,.015,m["steam"],kettle)
        W.bake(tl,steam,"location",lambda t,k=k:(.04*sin(t*1.6+k),0,.053*sin(t*2+k)))
        W.bake(tl,steam.data,"bevel_depth",lambda t,k=k:.009+.008*(1+sin(2*t+k))/2)
    bill=W.group("Two-line energy bill",(.93,-.14,1.301),root)
    bill.rotation_euler.x=-.14
    W.box("Bill backing",(0,.08,.56),(1.15,.13,1.14),m["oak"],.047,bill)
    W.box("Off-white statement",(0,-.006,.60),(1.07,.032,1.06),m["paper"],.022,bill)
    for z in (.39,.69):
        W.box("Statement rule",(-.10,-.026,z),(.66,.008,.016),m["rule"],parent=bill)
        W.box("Charge field",(.36,-.026,z+.035),(.12,.009,.085),m["sage"],.009,bill)
    W.box("Statement clip",(0,-.032,1.11),(.34,.09,.095),m["brass"],.03,bill)
    map_relief("Great Britain bill header",bill,(-.29,-.047,.888),
               [(-.19,.91),(.24,.89),(.09,.67),(.32,.59),(.20,.35),(.09,.24),(.28,.02),
                (.33,-.25),(.52,-.42),(.47,-.60),(.23,-.69),(-.12,-.65),(-.58,-.83),
                (-.45,-.65),(-.20,-.51),(-.42,-.49),(-.40,-.31),(-.25,-.13),(-.33,.03),
                (-.17,.19),(-.43,.25),(-.31,.45),(-.48,.47),(-.36,.68)],.125,m)


def station(tl,m):
    root=W.group("Orbital station cutaway",(ORB,0,PAPER+.01))
    W.box("Lower pressure module",(0,2.68,.32),(4.7,8.94,.64),m["alloy"],.29,root)
    W.box("Cabin floor",(0,2.72,.66),(4.12,8.56,.10),m["paper"],.045,root)
    for x in (-2.05,2.05):
        W.box("Equipment rack side",(x,3.14,1.74),(.24,7.60,2.02),m["stone"],.07,root)
        for y in (.04,1.44,2.84,4.24,5.64):
            W.box("Rack door",(x*.932,y,1.74),(.078,1.18,1.56),m["paper"],.038,root)
            W.stroke("Recessed grab handle",[(x*.907,y-.32,1.96),(x*.882,y-.32,2.04),
                     (x*.882,y+.22,2.04),(x*.907,y+.22,1.96)],.031,m["blue"],root)
        W.box("Daylit ceiling rail",(x,3.15,3.01),(.40,7.35,.19),m["paper"],.05,root)
        W.box("Soft light strip",(x*.944,3.14,2.902),(.088,7.12,.026),m["steam"],.012,root)
    # A round *empty* bore. The door pivots clear before the camera enters.
    y,z=-1.44,2.10
    verts=[]
    for yy in (y-.15,y+.15):
        for r in (1.65,1.39):
            verts.extend([(r*cos(tau*i/80),yy,z+r*sin(tau*i/80)) for i in range(80)])
    faces=[]
    for i in range(80):
        j=(i+1)%80
        for a,b in ((0,80),(80,240),(240,160),(160,0)):
            faces.append((a+i,a+j,b+j,b+i))
    W.mesh("Circular pressure hatch",verts,faces,m["alloy"],parent=root,bevel=.027)
    for i in range(16):
        a=tau*i/16
        W.oval("Captive hatch bolt",(1.53*cos(a),y-.174,z+1.53*sin(a)),(.061,.035,.061),m["brass"],root)
    door=W.group("Hatch hinge",(-1.44,y+.12,z),root)
    cap=disc("Round hatch door",(1.44,.07,0),1.405,.13,m["paper"],door)
    cap.rotation_euler.x=pi/2
    W.stroke("Hatch handle",[(1.22,-.071,-.16),(1.22,-.16,-.16),
             (1.60,-.16,-.16),(1.60,-.071,-.16)],.047,m["iron"],door)
    opening=tl.cue("wednesday_orbit","hatch",.14)
    W.bake(tl,door,"rotation_euler",lambda t:(0,0,1.84*W.ramp(t,opening-.20,1.18)))
    W.box("Crew photo riser",(0,5.94,.905),(3.20,1.23,.39),m["cover"],.055,root)
    W.box("Aft window sill",(0,7.0,1.11),(4.08,.23,.79),m["alloy"],.11,root)
    for x in (-2,2):
        W.box("Aft window upright",(x,7.0,2.09),(.17,.20,2.11),m["paper"],.05,root)
    W.oval("Earth limb outside the port",(0,9.6,1.72),(2.9,.57,1.11),m["earth"],root)
    for i in range(4):
        pts=[(-2.0+3.6*j/32,8.96,1.86+.16*sin(5*j/32+i)+.12*i) for j in range(33)]
        W.stroke("Cloud streets on the limb",pts,.034,m["wake"],root)
    # The established crew is on the rear step. Newcomers approach from the aisle,
    # then turn toward the lens. Six head silhouettes remain distinct in the photo.
    greeting=tl.cue("wednesday_orbit","welcomed",.34)
    photo=tl.cue("wednesday_orbit","photo",.78)
    for i,x in enumerate((-.88,0,.88)):
        figure("Resident crew",(x+.18,5.96,1.10),m["blue"],m,root,greeting=i!=1)
        arriving=figure("Arriving crew",(x,4.63,.71),m["sage"],m,root,greeting=i==1)
        y0=2.32+i*.32
        W.bake(tl,arriving,"location",lambda t,x=x,i=i,y0=y0:
               (x-.08+.15*(1-W.ramp(t,photo-.7,1.0)), y0+(4.63-y0)*W.ramp(t,greeting-.25+i*.18,2.65),.71))
        W.bake(tl,arriving,"rotation_euler",lambda t,i=i:(0,0,(-.64+i*.12)*(1-W.ramp(t,photo-.70,1.25))))
    W.light("Hatch bounce",(0,-.8,2.96),(0,4.8,1.45),145,"d7eafb",2.8,parent=root)
    W.light("Crew rim",(1.2,6.82,2.99),(0,4.63,1.49),85,"fff4d9",2.0,parent=root)


def b_week_rewind(ctx,params):
    tl=W.TL(ctx)
    S.daylight(ctx,sun_az=-32,sun_elev=38,hdri=False,cloud_gain=1.5,aerosol=.46)
    L.fog(.002,L.hexc("c6dce2"),start=48)
    m={key:W.material("Calendar "+key,color,r,metal,coat,bump) for key,color,r,metal,coat,bump in (
        ("oak","a27751",.51,0,.24,.10),("cover","28515b",.62,0,.18,.09),("pageEdge","c3b599",.83,0,0,.06),
        ("paper","f4edd9",.74,0,.04,.045),("rule","a3af9f",.65,0,0,0),("gold","edb546",.26,.55,.63,.02),
        ("seam","bd8b38",.38,.41,.39,0),("sage","89ad9c",.53,.09,.21,.04),("rust","c66a50",.46,.12,.24,.05),
        ("blue","527f9a",.49,.12,.24,.04),("brass","c39b57",.30,.64,.36,.025),
        ("iron","495968",.47,.42,.16,0),("alloy","b5c5cc",.29,.57,.44,.025),
        ("paving","a9b9b4",.85,0,0,.13),("limestone","d9c9a7",.73,0,.08,.11),
        ("stone","a8aaa0",.70,.03,.08,.11),("farGlass","556f7d",.26,.24,.45,0),
        ("foliage","79978a",.84,0,0,.16),("brick","b58068",.77,0,0,.13),
        ("slate","697478",.76,0,.08,.13),("cord","eee4c8",.75,0,0,.05),
        ("skin","bc8e70",.59,0,.05,0),("hair","55463e",.74,0,0,.06),
        ("water","498f9b",.26,.18,.56,.065),("wake","c4e1d9",.29,.05,.36,0),
        ("enamel","e1e5cb",.25,.28,.70,0),("earth","689ea5",.52,.04,.16,.09))}
    m["steam"]=W.glow("Steam and cabin diffusers","e4eee8",1.06)
    calendar(tl,m)
    new_york(tl,m)
    brussels(tl,m)
    harbour(tl,ctx,m)
    kitchen(tl,m)
    station(tl,m)
    W.light("Terrace fill",(-12,-17,26),(-7,1,2.5),7600,"e0f1fb",24)
    W.camera(ctx,tl,VIEWS,aperture=15)


S.V2_BUILDERS["week_rewind_oneshot"] = b_week_rewind
