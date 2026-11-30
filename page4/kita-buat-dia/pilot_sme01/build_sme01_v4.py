"""One continuous camera in Bar's stall. Render via python3 build_sme01_v4.py [--preview]."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1])]
from reel_v4_render import FPS, frame, keys, launch, visible


def build():
    import bpy
    from math import sin,cos,pi,tau
    from mathutils import Matrix,Vector,Quaternion
    import build_sme01_v3 as v
    v.RIG=v.bar_figure()
    v.HEAD_REST=v.RIG.pose.bones["Head"].rotation_quaternion.copy()
    v.workwear_finish()
    scene=v.SCENE=v.C.render_settings("CPU")
    scene.unit_settings.system='METRIC'
    v.lighting()
    p=v.P=v.palette()
    v.location()
    v.REAR,v.CRANK,v.PEDALS,v.CHAIN=v.bike()
    v.ROLLER,v.PULLEY,v.SHAFT,v.OLD,v.GRIP,guard=v.drive()
    trace=v.power_trace()
    for ob in trace: visible([ob,*ob.children_recursive],[(8.6,12.8)])
    v.CHUNKS,v.VOLUMES,v.FULL_HEIGHT,(v.FILL,v.FOAM),cup=v.glassware()
    v.LOAD=[c.location.copy() for c in v.CHUNKS]
    v.LAP=v.make_lap_shapes()
    V=Vector
    roller=(v.RX,-.119,v.RZ)
    jar=V((v.JX,v.JY,v.JBASE))
    top=jar.z+.297
    # Keep the safety shield closed during every test; the transparent face is an optical section.
    keys(guard,"location",[(0,(0,0,0)),(23.2,(0,0,0)),(23.65,(.77,-.12,.17)),(25.9,(.77,-.12,.17)),
                            (26.6,(0,0,0)),(32.15,(0,0,0)),(32.6,(.77,-.12,.17)),
                            (36.3,(.77,-.12,.17)),(36.9,(0,0,0))])
    # The reviewed hand uses Bar v3's original mesh, UVs, articulated grip and blue cuff.
    with bpy.data.libraries.load(str(HERE/'review/friction_drive.blend'),link=False) as (src,dst):
        dst.objects=[n for n in src.objects if n.startswith('Bar ·')]
    for ob in dst.objects:
        scene.collection.objects.link(ob)
        ob.animation_data_clear()
        if ob.type=='MESH' and ob.data.shape_keys: ob.data.shape_keys.animation_data_clear()
    # DELL-LOCAL (Chief review 30 Nov): close-up hand, sleeve and cuff use the rig's approved Bar v3 materials.
    swap={'Bar · v3 sawo matang skin':bpy.data.objects["SuperHero_Male"].data.materials[0],
          'Bar · indigo cotton work shirt':bpy.data.materials.get("Indigo cotton twill"),
          'Bar · reverse denim double roll':bpy.data.materials.get("Rolled reverse denim")}
    for ob in dst.objects:
        for slot in getattr(ob,'material_slots',()):
            if slot.material and swap.get(slot.material.name):
                slot.material=swap[slot.material.name]
    hand=bpy.data.objects['Bar · manual handling pose']; hand.scale=(.84,)*3
    grip=bpy.data.objects['Bar · articulated left hand and forearm'].data.shape_keys.key_blocks[-1]
    parked=(-.62,-.52,.63)
    actions=[]
    def handle(path):
        actions.extend(path)
    handle([(17.1,parked),(17.55,(.108,-.062,.757)),(17.92,(.184,-.060,.766)),
            (18.19,(.105,-.060,.757)),(18.5,(.182,-.062,.766)),(18.85,parked)])
    handle([(23.4,parked),(23.82,roller),(24.36,(v.RX,-.32,v.RZ)),(24.75,(.11,-.37,.78)),
            (24.94,(.14,-.38,.84)),(25.40,(v.RX,-.32,v.RZ)),(25.9,roller),(26.4,parked)])
    handle([(32.45,parked),(33, (.41,-.04,.895)),(34.4,(.46,-.04,.94)),(35,(.56,-.035,1.01)),
            (36,(.55,.02,1.00)),(36.65,parked)])
    board=V((.47,.98,.94))
    handle([(43.0,parked),(43.35,(.58,-.19,top)),(43.75,(.57,-.18,top+.15)),
            (44.12,(.575,-.15,1.22)),(44.48,(.57,-.15,top+.16)),(44.92,(.47,.97,1.014)),
            # DELL-LOCAL round 2: the hand rides the cleaver's handle (rest centre .328,.98,1.040), not the blade spine.
            *[(t,(.328+dx,.986,1.058+dz)) for t,dx,dz in [(45.24,0,.06),(45.65,0,-.048),(46,.025,.04),
                                                          (46.38,.025,-.047),(46.65,.08,0)]],
            (47.3,(.57,-.18,top+.09)),
            (47.72,(.57,-.19,top+.11)),(48.05,(.58,-.19,top)),(48.3,parked)])
    handle([(53.65,parked),(54,(.62,-.25,top+.015)),(54.6,(.61,-.28,top+.040)),
            (55.2,(.60,-.285,top+.008)),(55.72,(.59,-.279,top+.010)),
            (56.0,(.64,-.24,top)),(56.4,(.59,-.28,top)),(56.75,parked)])
    fold=(.68,.89,.916); edge=(.68,.87,.916); counter=(.888,-.106,1.041)
    handle([(65.9,parked),(66.45,(.94,.815,.977)),(67.02,(.89,.785,1.111)),
            (67.92,(.888,-.164,1.176)),(68.33,(.888,-.164,1.098)),(68.62,parked)])
    handle([(70.9,parked),(71.35,(.725,-.19,1.316)),(72.1,(.867-.111,-.166,1.414)),
            (73.4,(.866-.111,-.167,1.414)),(74.1,(.726,-.19,1.316)),(74.4,parked)])
    keys(hand,'location',actions)
    grip_events=[(0,0)]
    for start,end in [(17.35,18.6),(23.79,24.72),(24.98,25.96),(32.95,36.1),(43.32,44.97),
                      (45.27,47.74),(53.99,56.47),(66.4,68.45),(71.32,74.13)]:
        grip_events.extend([(start-.10,0),(start,1),(end,1),(end+.11,0)])
    keys(grip,'value',grip_events)
    visible([hand,*hand.children_recursive],[(17.2,18.85),(23.55,26.4),(32.63,36.52),(43.22,48.22),
                                                   (53.85,56.66),(66.22,68.57),(71.24,74.32)])
    # Cotton drapes across the exposed top tread, well clear of the guarded roller.
    cloth=v.empty('Wiping cloth at the contact patch',(0,0,0))
    vs=[];fs=[]
    for j in range(11):
        y=(j-5)*.014
        for i in range(15):
            x=(i-7)*.010
            z=.008-.77*max(0,abs(y)-.020)-1.4*x*x+.004*sin(95*x+21*y)
            vs.append((x,y,z));k=len(vs)-1
            if i and j: fs.append((k-16,k-15,k,k-1))
    towel=v.C.mesh('Cotton face of the wiping rag',vs,fs,p['linen'])
    towel.parent=cloth
    towel.modifiers.new('Cotton edge thickness','SOLIDIFY').thickness=.002
    for col in [1,12]:
        hem=v.tube('Woven petrol stripe',[vs[row*15+col] for row in range(11)],.0022,p['enamel'])
        hem.parent=cloth
    keys(cloth,'location',[(17.52,(.108,0,.738)),(17.92,(.184,0,.746)),(18.19,(.105,0,.738)),
                           (18.5,(.182,0,.746)),(18.75,(.06,-.11,.755)),(55.86,(.59,-.273,top)),
                           (56.07,(.64,-.233,top)),(56.40,(.59,-.270,top)),(56.65,(.67,-.32,top+.045))])
    visible([cloth,*cloth.children_recursive],[(17.51,18.73),(55.85,56.6)])
    # The physically fitted transparent guard stays in place when pedalling.
    # For this one insert its near side is optically sectioned to expose the belt plane.
    section_parts=[guard,*guard.children_recursive]+[o for o in scene.objects if
                   o.name.startswith(('Guard return','Bright sawn edge','Bolted gearbox cradle','Cradle bolt'))]
    visible(section_parts,[(0,29.95),(41.14,84)])
    for parts,new in [(v.OLD,False),(v.GRIP,True)]:
        for ob in parts:
            orig=ob.location.copy()
            offsets=([(23.82,(0,0,0)),(24.36,(0,-.201,0)),(24.74,(-.21,-.25,.025))] if not new else
                     [(24.94,(-.18,-.26,.06)),(25.4,(0,-.201,0)),(25.9,(0,0,0))])
            keys(ob,'location',[(t,orig+V(off)) for t,off in offsets])
            visible([ob],[(24.94,84)] if new else [(0,24.76)])
    # Show the belt leaving its groove and the ruler touching the same two sheave faces.
    belt=bpy.data.objects['Endless reinforced drive belt']
    belt.shape_key_add(name='In the groove')
    jumped=belt.shape_key_add(name='Outboard on upper sheave')
    for vert in jumped.data:
        weight=v.ease(v.RZ,v.GZ,vert.co.z)
        vert.co.y-=.078*weight
        vert.co.x+=.018*weight
    keys(jumped,'value',[(0,0),(30.1,0),(30.45,.35),(30.80,1),(35.6,1),(36.23,0)])
    sheaves=[ob for ob in v.PULLEY.children if ob.name.startswith(('Grooved sheave','Machined pulley flange','Turned flange lip','Chalk timing witness'))]
    for ob in sheaves:
        orig=ob.rotation_euler.copy()
        keys(ob,'rotation_euler',[(0,orig),(29.95,orig),(30.4,(orig.x+.27,orig.y,orig.z)),
                                  (34.65,(orig.x+.27,orig.y,orig.z)),(35.45,orig)])
    rule=v.beam('Straight yellow folding rule',(.30,.026,v.RZ-.026),(.62,.026,v.GZ+.054),.021,.010,p['trace'])
    for i in range(18):
        u=i/18
        point=V((.30,.017,v.RZ-.026)).lerp(V((.62,.017,v.GZ+.054)),u)
        mark=v.tube('Rule graduation',[point,point+V((.006,0,-.003))],.00075,p['iron'])
        visible([mark],[(33.05,35.56)])
    visible([rule],[(33.05,35.56)])
    tap=v.box('Yellow folding rule • double tap',(.25,-.145,v.RZ+.047),(.16,.017,.012),p['trace'],.002)
    keys(tap,'rotation_euler',[(t,(0,angle,0)) for t,angle in
         [(22.57,-.50),(22.83,-.34),(22.98,.025),(23.09,-.29),(23.25,.025),(23.38,-.48)]])
    visible([tap],[(22.62,23.38)])
    # Move the compact Bar rig's yellow rule through two audible taps, then park it again.
    ruler=bpy.data.objects["Bar's folding rule on the counter"]
    rule_rest=ruler.location.copy()
    keys(ruler,'location',[(t,rule_rest+V(off)) for t,off in
         [(22.62,(0,0,0)),(22.85,(0,0,.045)),(22.98,(0,0,0)),(23.12,(0,0,.039)),(23.25,(0,0,0)),
          (76.4,(0,0,0)),(77,(0,0,.055)),(77.29,(0,0,0)),(77.62,(0,0,.05)),(77.92,(0,0,0))]])
    wedge=v.wedge('Chunk trapped against a stationary wing',(v.JX+.042,v.JY-.043,v.JBASE+.053),.099,.3)
    wedge.rotation_euler.y=.43
    # DELL-LOCAL (Chief review 30 Nov): the wedge lands flat on its cut face (same pose as the market
    # sample, which steps aside while it is cut) instead of standing with its rind buried in the board.
    # Seeded red face up (-pi/2 about X); the tip points at the camera and the rind arc lies at the back of the board.
    tip=V((.47,.925,.935+.099*.22))
    spin=pi+.15
    keys(wedge,'location',[(41,tuple(wedge.location)),(44.12,tuple(wedge.location)),(44.50,(.57,-.15,top+.12)),(44.94,tip)])
    keys(wedge,'rotation_euler',[(41,(0,.43,0)),(44.12,(0,.43,0)),(44.94,(-pi/2,0,spin))])
    visible([wedge,*wedge.children_recursive],[(40.7,45.63)])
    sample=scene.objects.get('Market sample')
    if sample:
        visible([sample,*sample.children_recursive],[(0,44.9),(48.03,84)])
    # DELL-LOCAL (Chief review 30 Nov, round 2): a real cleaver instead of a grey card. Blade 4 mm thick
    # with a ground bevel and honed edge, brushed steel, steel bolster, black handle with three brass rivets.
    steel=v.C.material('Brushed cleaver steel','b7c0c2',rough=.30,metal=.95)
    v.response(steel,.22,.40,24,.00004,(1,70,70))
    sb=steel.node_tree.nodes['Principled BSDF']
    if 'Anisotropic' in sb.inputs: sb.inputs['Anisotropic'].default_value=.55
    honed=v.C.material('Honed cleaver edge','e3e9ea',rough=.10,metal=1)
    black=v.C.material('Black cleaver handle','151617',rough=.42)
    v.response(black,.34,.52,60,.00008,(1,8,8))
    cleaver=v.empty('Cleaver',(.48,.98,1.012))
    x0,x1,zb,ze,zt,hw=-.085,.085,-.0215,-.0095,.046,.002
    def prism(name,xs,profile,material):
        # profile: (y,z) loop in the blade's cross-section, extruded along X between xs
        vs=[(x,y,z) for x in xs for y,z in profile]
        n=len(profile)
        fs=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        ob=v.C.mesh(name,vs,fs,material); ob.parent=cleaver; return ob
    # blade body: flat sides, slightly rounded spine; the front corner is rounded in the XZ outline
    body=v.section('Cleaver blade',[(x0,ze),(x1,ze),(x1,zt-.010),(x1-.010,zt),(x0,zt)],-hw,hw,steel)
    body.parent=cleaver
    prism('Cleaver ground bevel',(x0,x1),[(-hw,ze),(hw,ze),(.0004,zb+.0012),(-.0004,zb+.0012)],steel)
    prism('Cleaver honed edge',(x0,x1),[(-.0004,zb+.0012),(.0004,zb+.0012),(0,zb)],honed)
    bolster=v.box('Cleaver steel bolster',(x0-.006,0,.028),(.012,.016,.024),steel,.002); bolster.parent=cleaver
    grip=v.box('Cleaver black handle',(x0-.012-.055,0,.028),(.110,.020,.026),black,.006); grip.parent=cleaver
    for k in range(3):
        for side in (-1,1):
            r=v.disk('Cleaver brass rivet',(x0-.034-k*.034,side*.0101,.028),.0032,.0012,p['brass'])
            r.parent=cleaver
    knife=cleaver
    keys(cleaver,'location',[(t,V((.48,.98,1.012))+V((dx,0,dz))) for t,dx,dz in [(45.24,0,.06),(45.65,0,-.048),
                            (46,.025,.04),(46.38,.025,-.047),(46.65,.08,0)]])
    visible(cleaver.children_recursive,[(45.22,46.63)])
    # DELL-LOCAL (Chief review 30 Nov, round 2): four thin wedge pieces in a row, red seeded face up,
    # tip to the camera, rind arc at the back. They read as triangular sectors, not logs.
    for i in range(4):
        at=tip+V(((i-1.5)*.036,0,-.099*.22*.4))
        piece=v.wedge('Diced melon',at,.099,0)
        piece.rotation_euler=(-pi/2,0,spin+(i-1.5)*.10)
        piece.scale=(.26,.6,1)
        keys(piece,'location',[(45.6,at),(46.7,at),(47.25,jar+V(((i%2-.5)*.045,0,.37))),
                               (47.66,jar+V(((i%2-.5)*.043,.01,.065)))])
        visible([piece,*piece.children_recursive],[(45.61,48.03)])
    lids=[o for o in scene.objects if o.name.startswith('Bayonet lid')]
    opening=[(0,0),(43.32,0),(43.77,.15),(47.72,.15),(48.04,0),(53.95,0),(54.45,.042),
             (55.33,0),(71.4,0),(71.67,.18),(74.3,.18)]
    for ob in lids:
        orig=ob.location.copy()
        keys(ob,'location',[(t,orig+V((.20*h/.15,0,h))) for t,h in opening])
        visible([ob],[(0,71.63)])
    gasket=v.hoop('Silicone lip in near section',0,0,0,.100,.006,p['rubber'])
    gasket.rotation_euler.x=pi/2
    gasket.location=(v.JX,v.JY,top+.001)
    gasket.data.bevel_resolution=3
    foldseal=v.tube('Pinched loop in seal',[(v.JX+x,v.JY-.10+y,top+z) for x,y,z in
                     [(-.049,.012,.001),(-.025,.004,.014),(-.005,0,.029),(.012,.002,.018),(.034,.007,.001)]],.006,p['rubber'])
    foldseal.shape_key_add(name='Folded gasket')
    flat=foldseal.shape_key_add(name='Seated gasket')
    for point in flat.data: point.co.z=top+.002
    keys(flat,'value',[(0,0),(54.6,0),(55.25,1)])
    visible([foldseal],[(49.68,55.28)])
    liner=v.box('White test napkin',(.885,-.074,1.039),(.144,.16,.003),p['linen'])
    for i in range(6):
        bead=v.C.sphere('Escaped melon drop',(0,0,0),(.0045,.004,.006),p['juice'])
        start=50.18+i*.15
        dest=V((-.24-i*.016,-.13,1.12+i*.012))
        keys(bead,'location',[(start,jar+V((0,-.10,.306))),(start+.16,jar+V((-.33,-.12,.35))),
                              (start+.42,dest),(53.64,dest)])
        visible([bead],[(start,53.65)])
    # Service glass stays empty until the pour. The two tabletop tests share one camera scale.
    tableparts=[o for o in scene.objects if o.name.startswith(('Folding table plank','Table trestle'))]
    for ob in tableparts:
        orig=ob.location.copy()
        keys(ob,'location',[(t/12,orig+V((.0045*sin(t*1.8),0,.0022*sin(t*2.2)))) for t in range(720,760)]+
             [(63.43,orig)]+[(t/12,orig+V((.0032*sin(t*1.8),0,.001*sin(t*2)))) for t in range(777,794)]+[(66.27,orig)])
    cupmove=[(0,fold),(60,fold),(61.0,(.72,.884,.916)),(62.65,(.88,.866,.916)),(63.45,(.91,.861,.916)),
             (64.75,(.91,.861,.916)),(65.9,(.94,.86,.916)),(66.49,(.94,.86,.916)),(66.98,(.89,.83,1.05)),
             (67.93,(.888,-.106,1.12)),(68.32,counter),(78.10,counter),(79.5,(-.711,-.35,1.27)),
             (81.15,(-.687,-.37,1.283)),(83,(-.687,-.37,1.283))]
    keys(cup,'location',cupmove)
    drink=next(o for o in cup.children if o.name.startswith('Melon juice'))
    keys(drink,'scale',[(0,(1,1,.001)),(71.79,(1,1,.001)),(73.60,(1,1,1))])
    for obj in cup.children:
        if obj!=drink and not obj.name.startswith(('Pressed kopitiam','Condensation bead')):
            visible([obj,*obj.children_recursive],[(73.4,84)])
    # Lift and tip the actual v3 jar. Group its glass, handle, graduation marks and liquid.
    jug=v.empty('Service jug pivot',jar)
    vessel=[o for o in scene.objects if o.parent is None and o.name.startswith(
         ('Fluted locking blender jug','Pressed glass jug handle','Kiln-fired measure','Litre numeral','Pulp and juice inside the glass'))]
    for ob in vessel: v.mount(ob,jug)
    visible([bpy.data.objects['Pulp and juice inside the glass']],[(0,41.05),(43.76,84)])
    # DELL-LOCAL (Chief review 30 Nov, round 2): the jug pours from just left of the glass (x shifted -.111,
    # the holding hand moves with it) so the stream is one smooth gravity arc instead of a kinked pipe.
    jx=.665-.111
    keys(jug,'location',[(0,jar),(71.31,jar),(71.72,(.675-.111,-.106,1.39)),(72.06,(jx,-.106,1.397)),
                         (73.48,(jx,-.106,1.397)),(74.08,jar)])
    keys(jug,'rotation_euler',[(0,(0,0,0)),(71.55,(0,0,0)),(72.06,(0,.95,0)),(73.44,(0,.95,0)),(74.02,(0,0,0))])
    lip=V((jx,-.106,1.397))+Quaternion((0,1,0),.95)@V((.106,0,.292))
    # Ballistic stream: leaves the lip at 0.08 m/s sideways, 0.15 m/s down, then falls freely to the glass bottom.
    T=(-.15+(0.15**2+4*4.905*(lip.z-1.07))**.5)/(2*4.905)
    taus=[T*(k/9)**1.35 for k in range(10)]
    arc=[V((lip.x+.08*s,lip.y,lip.z-.15*s-4.905*s*s)) for s in taus]
    column=v.tube('Continuous red pour',arc,.0085,p['juice'])
    spline=column.data.splines[0]
    for k,pt in enumerate(spline.points):
        pt.radius=1-.42*(k/9)          # the stream necks down as it speeds up
    for fr in range(frame(71.96),frame(73.53)+1,2):
        tt=fr/FPS
        for k,pt in enumerate(spline.points):
            u=k/9
            w=.0022*u*sin(23*tt+6.5*u)
            pt.co=(arc[k].x+w,arc[k].y+.6*w*cos(17*tt+4*u),arc[k].z,1)
            pt.keyframe_insert(data_path='co',frame=fr)
    visible([column],[(71.96,73.53)])
    # Splash where the stream meets the rising juice: a pulsing ripple ring and a few hopping droplets.
    def level(tt):
        u=min(1,max(0,(tt-71.79)/1.81)); return 1.041+.154*u*u*(3-2*u)
    ripple=v.hoop('Pour ripple',0,0,0,.013,.0016,p['juice'])
    ripple.rotation_euler.x=pi/2
    for fr in range(frame(72.0),frame(73.53)+1,2):
        tt=fr/FPS
        ripple.location=(arc[-1].x,arc[-1].y,level(tt)+.0015)
        ripple.scale=(1+.25*sin(31*tt),)*3
        ripple.keyframe_insert(data_path='location',frame=fr)
        ripple.keyframe_insert(data_path='scale',frame=fr)
    visible([ripple],[(72.05,73.53)])
    for i in range(5):
        a=tau*i/5+.4
        drop=v.C.sphere('Pour splash drop',(0,0,0),(.0022,.0022,.003),p['juice'])
        for j in range(6):
            t0=72.1+i*.05+j*.24
            base=V((arc[-1].x,arc[-1].y,level(t0)))
            out=V((.016*cos(a+j),.016*sin(a+j),0))
            keys(drop,'location',[(t0,base),(t0+.09,base+out*.6+V((0,0,.014))),(t0+.18,base+out)])
        visible([drop],[(72.1,73.5)])
    # Add a ribbed zinc extension to the canvas awning, where the first drops land.
    for i in range(18):
        x=.14+i*.066
        v.tube('Rolled zinc rib',[(x,.26,2.407),(x,1.50,2.594)],.020,p['steel'])
    zinc=v.box('Awning zinc extension',(.703,.88,2.498),(1.20,1.29,.019),p['steel'])
    zinc.rotation_euler.x=.15
    for i in range(14):
        x=.18+(i*.283)%1.05; y=.31+(i*.193)%1.07; at=2.405+(y-.26)*.15
        bead=v.C.sphere('Rain tapping zinc',(x,y,at),(.009,.009,.019),p['water'])
        for t in [76.65+i*.165,79.48+i*.112]:
            keys(bead,'location',[(t,(x,y,at+.36)),(t+.23,(x,y,at+.014)),(t+.29,(x,y,at+.007))])
        visible([bead],[(76.65+i*.165,77.01+i*.165),(79.48+i*.112,79.84+i*.112)])
    # The same cadence, load and chalk scale return after each change. Integrate the speeds
    # independently so changing grip cannot teleport the roller through a stopped hand.
    intervals=[(0,2.8),(7.2,13.72),(14.02,17.10),(19.28,22.53),(26.75,32.1),(37.03,42.54),
               (48.32,53.55),(56.94,63.34),(64.9,66.00),(68.65,70.88)]
    limbs=[v.RIG.pose.bones[b+'_'+s] for s in ('l','r') for b in ('thigh','calf','foot')]
    prev={}; turns=roll=0.; old_t=0.
    for f in range(1,83*FPS+3,3):
        t=(f-1)/FPS
        rate=sum(v.ease(a,a+.3,t)*(1-v.ease(b-.31,b,t)) for a,b in intervals)*.65
        gain=(.045+.15*(.5+.5*sin(t*7))**6) if 13.4<t<26.7 or t<3 else 1.
        turns+=(t-old_t)*rate
        roll+=(t-old_t)*rate*gain*v.RING_TEETH/v.COG_TEETH*.353/.061
        old_t=t
        angle=v.drive_pose(turns)
        v.ROLLER.rotation_euler.y=tau*roll
        v.PULLEY.rotation_euler.y=tau*roll*.055/.045
        v.SHAFT.rotation_euler.z=-v.PULLEY.rotation_euler.y
        v.lap_pose(angle,f)
        v.gaze(t,turns)
        head=v.RIG.pose.bones['Head']
        basket_look=v.ease(73.70,74.45,t)*(1-v.ease(75.12,75.73,t))
        calf_look=v.ease(74.94,75.51,t)*(1-v.ease(76.0,76.76,t))
        head.rotation_quaternion=head.rotation_quaternion @ Quaternion((0,0,1),-.34*basket_look) @ Quaternion((1,0,0),.24*calf_look)
        progress=.97*v.ease(48.35,50.35,t)
        if t>71.9: progress-=.49*v.ease(71.95,73.50,t)
        v.contents(progress,t)
        for ob in (v.REAR,v.CRANK,*v.PEDALS,v.ROLLER,v.PULLEY,v.SHAFT):
            ob.keyframe_insert(data_path='rotation_euler',frame=f)
        v.CHAIN[0].keyframe_insert(data_path='default_value',frame=f)
        for b in [*limbs,v.RIG.pose.bones['Head']]:
            q=b.rotation_quaternion.copy()
            if b.name in prev and q.dot(prev[b.name])<0:
                q.negate(); b.rotation_quaternion=q
            prev[b.name]=q
            b.keyframe_insert(data_path='rotation_quaternion',frame=f)
            if b in limbs: b.keyframe_insert(data_path='location',frame=f)
        for ob in [v.FOAM,*v.CHUNKS]:
            for prop in ('location','rotation_euler','scale'): ob.keyframe_insert(data_path=prop,frame=f)
        v.FILL.keyframe_insert(data_path='value',frame=f)
    # During the reveal the real skinned rider holds the glass out with his left hand.
    # The other hand rolls off its grip and points down towards the pedal.
    for side,sign,goal in [('l',1,V((-.72,-.35,1.333))),('r',-1,V((-.63,.18,1.015)))]:
        names=[part+'_'+side for part in ('upperarm','lowerarm','hand')]
        upper,lower,hb=[v.RIG.pose.bones[n] for n in names]
        finger=v.RIG.data.bones['middle_01_'+side]
        rest_palm=(finger.head_local-hb.bone.head_local)*.85
        grip0=V((v.GRIP_CENTRE[0],-sign*v.GRIP_CENTRE[1],v.GRIP_CENTRE[2]))
        rot=Matrix.Rotation(.72,4,'X') @ Matrix.Rotation(-sign*pi/2,4,'Z')
        old_q={}
        for t,u in [(76.0,0),(78.10,0),(79.5,.85),(81.15,1),(83,1)]:
            point=grip0.lerp(goal,u)
            wrist=v.BIKE_TO_RIG @ point-rot.to_3x3() @ rest_palm
            arm=v.limb_matrices(upper.bone,lower.bone,hb.bone,upper.head.copy(),wrist,V((sign*.38,1,-.45)))
            end=rot @ hb.bone.matrix_local;end.translation=wrist
            v.set_chain(v.RIG,names,(*arm,end))
            for bone in (upper,lower,hb):
                q=bone.rotation_quaternion.copy()
                if bone.name in old_q and q.dot(old_q[bone.name])<0:
                    q.negate(); bone.rotation_quaternion=q
                old_q[bone.name]=q
                bone.keyframe_insert(data_path='rotation_quaternion',frame=frame(t))
                bone.keyframe_insert(data_path='location',frame=frame(t))
        if side=='r':
            for j in range(1,4):
                digit=v.RIG.pose.bones[f'index_{j:02}_r']
                keys(digit,'rotation_quaternion',[(78.1,digit.rotation_quaternion.copy()),(80.8,Quaternion()),(83,Quaternion())])
    for ob,rest in zip(v.CHUNKS,v.LOAD):
        # Peel away the near fruit in the optical section so the trapped blade is visible.
        stop=40.88 if rest.y<v.JY+.037 else 43.68
        visible([ob,*ob.children_recursive],[(0,7.27),(13.36,stop),(47.69,50.45)])
    visible([v.FOAM,*v.FOAM.children_recursive],[(48.45,71.53)])
    # Hero, inserts and payoff all ride one lens in a single physically connected stall.
    # Offset and aim are keyed separately so the optical axis tracks parts during a move.
    hero=(-.28,.05,1.03); pedal=(-.36,-.06,.34); jam=(.57,-.18,1.19)
    roll=(v.RX,-.10,v.RZ); lipview=(v.JX,-.23,top); glass=(.89,-.106,1.13)
    scene.camera=cam=v.camera('Continuous workshop camera',(0,-1,1),hero,43,hero,5.6)
    track=v.empty('Optical axis',hero)
    con=cam.constraints.new('TRACK_TO');con.target=track;con.track_axis='TRACK_NEGATIVE_Z';con.up_axis='UP_Y'
    cam.data.dof.focus_object=track
    wide=(-2.20,-3.42,.61); close=(.20,-.46,.19); test=(.20,-.53,.15)
    views=[(0,pedal,(.20,-.62,.20)),(.6,pedal,(.20,-.62,.20)),(1.45,(.57,-.17,1.27),(.24,-.62,.17)),
           (2.80,(.57,-.17,1.27),(.24,-.62,.17)),(4.05,hero,wide),(5.8,(.00,.88,1.00),(-.61,-1.95,.55)),
           (7.2,hero,wide),(8.96,roll,(.39,-.90,.25)),(10.9,(.46,.032,.92),(.24,-.72,.38)),
           (12.5,jam,close),(13.55,jam,close),(14.07,roll,test),(17.0,roll,test),(17.47,(.145,0,.741),(-.06,-.50,.13)),
           (18.52,(.145,0,.741),(-.06,-.50,.13)),(18.94,roll,test),
           (19.5,roll,test),(22.52,roll,test),(23.08,roll,(.22,-.70,.18)),(25.82,roll,(.22,-.70,.18)),
           (26.75,roll,test),(29.66,roll,test),(30.49,(.47,.037,.91),(-.13,-.82,.08)),
           (32.76,(.465,.045,.89),(-.115,-.87,.095)),(35.85,(.465,.045,.89),(-.115,-.87,.095)),
           (37.14,(.465,.046,.90),(-.23,-.39,.56)),(40.65,(.465,.046,.90),(-.23,-.39,.56)),
           (41.42,(.585,-.215,1.166),(-.13,-.35,.09)),(43.65,(.585,-.215,1.166),(-.13,-.35,.09)),(44.94,tuple(board),(.12,-.40,.27)),
           (46.65,tuple(board),(.12,-.40,.27)),(47.66,lipview,(.23,-.45,.25)),(49.65,jam,(.14,-.51,.42)),
           (50.29,lipview,(.16,-.37,.16)),(51.32,(-.25,-.10,1.15),(.05,-.78,.17)),
           (52.89,lipview,(.12,-.32,.14)),(56.65,lipview,(.12,-.32,.14)),(58.9,(.85,-.077,1.07),(.09,-.40,.18)),
           (60.28,(.79,.865,.99),(.18,-.70,.21)),(65.91,(.79,.865,.99),(.18,-.70,.21)),
           (66.88,(.83,.66,1.12),(.21,-.77,.25)),(68.3,glass,(.18,-.70,.21)),(70.94,glass,(.18,-.70,.21)),
           (71.62,(.83,-.13,1.30),(.24,-.92,.26)),(73.8,(.83,-.13,1.30),(.24,-.92,.26)),
           (74.65,(-.17,.72,1.01),(-.6,-1.67,.42)),(75.6,pedal,(.27,-.98,.51)),
           (76.91,(.71,.60,2.46),(.31,-.72,.45)),(79.12,(.71,.60,2.46),(.31,-.72,.45)),
           (80.48,(-.58,-.12,1.31),(-.52,-1.53,.32)),(82.95,hero,wide)]
    keys(track,'location',[(t,aim) for t,aim,delta in views])
    keys(cam,'location',[(t,V(aim)+V(delta)) for t,aim,delta in views])
    return scene


if __name__=='__main__':
    launch(Path(__file__).resolve(),build,83)
