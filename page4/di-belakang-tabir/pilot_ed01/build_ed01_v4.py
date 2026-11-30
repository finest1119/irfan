"""ED Track A in BM. From the repo root: python3 page4/.../build_ed01_v4.py [--preview]."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from reel_v4_render import FPS, frame, keys, launch, visible


def build():
    import bpy
    import math
    import random
    from mathutils import Vector
    import build_ed01_v3 as v
    c = v.C
    p = v.materials()
    scene = c.render_settings('CPU')
    scene.unit_settings.system = 'METRIC'
    v.INVERT = -1.49                # low-flow pipe discharges just above the floor
    v.RELEASE = 17
    v.IMPACT = v.RELEASE + 24*v.DROP_FLIGHT
    v.pond(p)
    v.street(p)
    for obj in scene.objects:
        if obj.name.startswith(('Receiving channel invert','Receiving channel far bank','Compacted receiving bank','Stream bed')):
            obj.location.z -= .56
    v.lighting(scene)
    # The v3 loop kept live modifiers and its persistent render graph across still renders.
    # Bake static stacks once, before animated water and drivers are introduced.
    graph = bpy.context.evaluated_depsgraph_get()
    fixed = [(ob,bpy.data.meshes.new_from_object(ob.evaluated_get(graph),depsgraph=graph))
             for ob in list(scene.objects) if ob.type=='MESH' and len(ob.modifiers)]
    for ob,mesh in fixed:
        ob.modifiers.clear()
        ob.data = mesh
    v.hook_water(p)
    rand = random.Random(4104)
    rock = p['grains'][1]
    bottom = -1.54
    out = Vector((2.55,.81,v.INVERT+.165))
    direction = Vector((1,-.33,0)).normalized()
    # Cut a physically separate upper weir; its concrete chute returns to the tailwater.
    wall = bpy.data.objects['Outlet headwall']
    cutter = c.box('Weir former',(2.55,1.81,.35),(1.1,.72,.54),p['concrete'])
    mod=wall.modifiers.new('Overflow notch','BOOLEAN')
    mod.operation='DIFFERENCE'
    mod.object=cutter
    bpy.context.view_layer.objects.active=wall
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    route = [(2.34,1.81,.09),(2.80,1.81,.09),(3.10,1.68,-.12),
             (3.61,1.41,-.86),(4.12,1.03,-1.70),(4.44,.83,-1.96)]
    for i,(a,b) in enumerate(zip(route,route[1:])):
        a,b=Vector(a),Vector(b)
        c.beam('Overflow chute invert',a-Vector((0,0,.045)),b-Vector((0,0,.045)),.65,.09,p['concrete'])
        for sign in (-1,1):
            offset=Vector((0,sign*.34,.045))
            c.beam('Overflow channel kerb',a+offset,b+offset,.060,.19,p['concrete'])
    sheet = v.current('Overflow only above the notch',[Vector(q)+Vector((0,0,.028)) for q in route],
                      [.31,.31,.275,.225,.198,.175],[.035,.031,.028,.025,.022,.018],p['stream'])
    visible([sheet],[(53.2,66.9)])
    # Clear fresh water with a visible free surface in side section.
    def tank(name,x0,x1,y0,y1,base,material):
        surf=lambda x,y: 1.0+.008*math.sin(7*x+4*y)+.003*math.cos(9*y)
        ob=v.water_grid(name,v.span(x0,x1,44),v.span(y0,y1,25),0,surf,material)
        ob.location.z=base
        basis=ob.shape_key_add(name='Quiet surface')
        ripple=ob.shape_key_add(name='Rain ripple')
        for src,dst in zip(basis.data,ripple.data):
            x,y,z=src.co
            if z>.5: dst.co.z+=.014*math.cos(8*x-6*y)
        keys(ripple,'value',[(t,.5+.5*math.sin(t*2)) for t in range(0,85)])
        return ob
    pool=tank('Storage between gauge and outlet',-2.628,2.357,.014,2.432,bottom,p['pond'])
    depths=[(0,.72),(3,.70),(13.7,.10),(19.4,.10),(20.3,.16),(26.8,1.18),
            (29.5,1.18),(33,.96),(34.2,.96),(37.7,.14),(39,.83),(48,.92),
            (50,1.23),(53.2,1.63),(57,1.76),(66.9,1.70),(67,.85),(77.8,.50),(84,.40)]
    keys(pool,'scale',[(t,(1,1,h)) for t,h in depths])
    # Move only the front cut face behind the inspection plane, revealing the
    # upstream lip, obstruction and bars in air. The depth on the far wall stays true.
    section=pool.shape_key_add(name='Optical section through the intake')
    for coord in section.data:
        y=coord.co.y
        coord.co.y=1.34+(y-.014)*(2.432-1.34)/(2.432-.014)
    keys(section,'value',[(0,0),(28.45,0),(29.09,1),(47.75,1),(48.45,0)])
    # A damp witness rises in both rain episodes and stays on the wall during recession.
    band=v.B('Dark wet witness on outlet-side wall',(.80,2.425,bottom+.008),(2.18,.012,.016),p['stain'],.002)
    keys(band,'location',[(t,(.80,2.425,bottom+h)) for t,h in
                          [(0,1.18),(3,1.18),(4,.15),(20,.15),(27,1.18),(48,1.18),(54,1.72),(66.9,1.72),(67,1.18),(84,1.18)]])
    jet_start=out+direction*.84
    def spout(name,start,axis,span_x,drop,width):
        pts=[start+axis*(span_x*i/24)-Vector((0,0,drop*(i/24)**2)) for i in range(25)]
        return v.current(name,pts,[width*(1-.26*i/24) for i in range(25)],
                         [width*.40*(1-.2*i/24) for i in range(25)],p['stream'])
    jet=spout('Hujan tadi • low outlet',jet_start,direction,.67,.56,.136)
    tail=tank('Downstream tailwater',2.76,10.97,-.018,1.264,-1.945,p['water'])
    keys(tail,'scale',[(t,(1,1,h)) for t,h in [(0,.08),(14,.07),(16,.14),(19.3,.55),
                                               (19.5,.07),(21,.08),(25,.27),(32,.10),(38,.07),(55,.18),(58,.035),(66.8,.035),(68,.11),(84,.065)]])
    visible([jet],[(0,29.7),(34.4,38.4),(43,84)])
    # Test 1: follow a leaf along the identical runoff path in both drainage layouts.
    # A bench-scale duplicate makes both peaks visible in one locked portrait frame.
    # Both runs receive the identical rain pulse. Only the upstream geometry changes.
    model_y=-5.30
    model_x=-.48
    stand=v.B('Twin replay • plinth',(model_x,model_y,-.84),(2.90,1.52,.20),p['ink'],.035)
    v.B('Twin replay • bed',(model_x,model_y,-.67),(2.70,1.31,.14),p['aggregate'])
    v.B('Twin replay • far wall',(model_x,model_y+.46,-.41),(2.65,.08,.53),p['concrete'])
    kerb=v.B('Upstream sliding curb',(model_x-.54,model_y+.10,-.41),(1.43,.08,.53),p['concrete'])
    keys(kerb,'location',[(14,(model_x-.54,model_y+.10,-.41)),(16,(model_x-.54,model_y-.21,-.41)),
                          (19.79,(model_x-.54,model_y-.21,-.41)),(20,(model_x-.54,model_y+.10,-.41))])
    race=tank('Twin replay • water inside widened drain',model_x-1.24,model_x+.15,-.31,0,-.595,p['pond'])
    keys(race,'location',[(14,(0,model_y+.41,-.595))])
    keys(race,'scale',[(14,(1,1,.11)),(16,(1,2,.24)),(19.78,(1,2,.25)),(20,(1,1,.14)),(26.9,(1,1,.23))])
    gauge_x=model_x+.86
    gauge_base=-.59
    v.B('Twin replay • downstream staff',(gauge_x,model_y+.36,-.30),(.31,.055,.64),p['cream'])
    for i in range(12):
        v.B('Twin replay • staff graduation',(gauge_x-.06,model_y+.323,gauge_base+i*.051),
            (.14 if i%2==0 else .075,.014,.010),p['ink'],.001)
    water=tank('Twin replay • downstream level',model_x+.18,model_x+1.26,model_y-.37,model_y+.32,gauge_base,p['pond'])
    keys(water,'scale',[(14,(1,1,.05)),(16.2,(1,1,.09)),(19.20,(1,1,.52)),(20,(1,1,.055)),
                        (22.3,(1,1,.10)),(26.3,(1,1,.27)),(27,(1,1,.27))])
    for z,t in [(.52,19.15),(.27,25.92)]:
        stripe=v.B('Twin replay • retained peak',(gauge_x+.09,model_y+.321,gauge_base+z),(.11,.015,.023),p['vein'])
        visible([stripe],[(t,27)])
    for t in (14,20):
        for i in range(15):
            drop=c.sphere('Same rainfall pulse',(0,0,0),(.012,.012,.035),p['stream'])
            x=model_x-1.18+(i%5)*.212;y=model_y+.19+(i//5)*.075
            keys(drop,'location',[(t+.3+i*.052,(x,y,.34)),(t+.65+i*.052,(x,y,-.40))])
            visible([drop],[(t+.3+i*.052,t+.65+i*.052)])
    for ob in scene.objects:
        if ob.name.startswith('Twin replay') and 'retained peak' not in ob.name:
            visible([ob],[(14,27)])
    gauge=v.B('Downstream enamel staff',(3.93,.91,-1.36),(.26,.035,1.26),p['cream'],.009)
    for i in range(13):
        z=-1.94+.097*i
        v.B('Downstream gauge tick',(3.88,.887,z),(.135 if i%2==0 else .065,.012,.013),p['ink'],.002)
    for z in (-1.40,-1.68):
        v.B('Peak witness in model',(4.06,.887,z),(.09,.015,.025),p['vein'],.002)
    inlet=spout('Inflow from terrace drains',Vector((-1.47,2.41,-.23)),Vector((0,-1,0)),.88,.49,.40)
    visible([inlet],[(7.8,14),(20.7,28.4),(49,58)])
    high=Vector((2.14,.75,-.59))
    highpipe=v.tube('Hypothesis • raised intake',[high,high+Vector((.54,0,0))],.197,.161,p['outlet'],p['bore'])
    plug=v.B('Hypothesis • shutter on lower intake',(2.29,.89,out.z),(.09,.55,.51),p['concrete'])
    visible([highpipe,plug],[(28.7,34.35)])
    # Screen stands clear of the opening: the leaf cluster cannot seal its full area.
    grate=[]
    for i in range(10):
        yy=.43+i*.088
        grate.append(c.beam('Inclined debris rack bar',(1.85,yy,bottom+.035),(2.14,yy,bottom+.91),.019,.021,p['outlet']))
    for zz,xx in [(bottom+.08,1.87),(bottom+.85,2.12)]:
        grate.append(v.B('Welded rack crossbar',(xx,.83,zz),(.034,.87,.038),p['fastener']))
    visible(grate,[(0,28.7),(34.35,38.45),(42.8,84)])
    for i in range(12):
        leaf=v.leaf(p,.13+rand.random()*.095,rand.random()*math.tau)
        leaf.rotation_euler.y=-1.15
        y=.80+rand.uniform(-.18,.18); z=out.z+rand.uniform(-.10,.10)
        keys(leaf,'location',[(38.35,(1.19,y,z+.44)),(41.2,(2.28,y,z)),(42.75,(2.28,y,z)),
                              (42.82,(1.30,y+.10,z+.58)),(45.9,(1.99,y,z+.34)),(48.2,(1.99,y,z+.34))])
        visible([leaf,*leaf.children_recursive],[(38.4,49)])
    tracer=v.leaf(p,.32,.23)
    keys(tracer,'location',[(3,(.14,6.52,-.09)),(7.1,(.03,6.5,-.09)),(10,(-.49,6.46,-.09)),
                            (12,(-1.47,4.1,-.45)),(13.8,(-1.47,2.0,-.73))])
    visible([tracer,*tracer.children_recursive],[(3,14)])
    # Riprap rests on the channel bed; jagged facets remain legible through thin runoff.
    basalt=v.surface('Wet fractured basalt','333e3a','858878',13,.47,.0034,.08)
    for i in range(63):
        x,y=rand.uniform(4.04,5.20),rand.uniform(.31,1.16)
        r=rand.uniform(.058,.132)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,-1.94+r*.40))
        ob=bpy.context.object;ob.name='Interlocking fractured riprap'
        for vert in ob.data.vertices:
            vert.co*=rand.uniform(.83,1.14)
        ob.scale=(r,r*rand.uniform(.64,1.20),r*.67)
        ob.rotation_euler=(rand.random()*.49,rand.random()*.47,rand.random()*3)
        ob.data.materials.append(basalt)
        visible([ob],[(0,57.95),(62.6,84)])
    # Thin bright streaks give the overflow direction and split around raised rock crowns.
    for j in range(12):
        lane=rand.uniform(-.23,.23)
        stroke=v.S('Travelling foam on the overflow',[(0,0,0),(.038,.002,-.031),(.089,.009,-.086)],
                   rand.uniform(.004,.009),p['foam'])
        times=[];scales=[]
        for cycle in range(8):
            start=51.4+cycle*2.2+j*.135
            for k,pt in enumerate(route):
                time=start+k*.31
                times.append((time,(pt[0],pt[1]+lane,pt[2]+.066)))
                scales.append((time,(1,1,1) if 0<k<5 else (.003,.003,.003)))
        keys(stroke,'location',times);keys(stroke,'scale',scales)
        visible([stroke],[(53.25,66.9)])
    for j in range(19):
        x=4.23+rand.random()*.60; y=.49+rand.random()*.48
        pts=[(x,y,-1.855),(x+.072,y+.05,-1.862),(x+.15,y+.066,-1.87),(x+.21,y+.018,-1.877)]
        ob=v.S('Split current around stone',pts,.008,p['foam'])
        visible([ob],[(62.6,66.9)])
    for j in range(5):
        y=.53+j*.13; z=v.INVERT+.17+j*.035
        pts=[(1.64,y,z+.10),(1.83,y+.012,z+.065),(2.02,y+.021,z+.027),(2.27,.81+(j-2)*.031,v.INVERT+.17)]
        ob=v.S('Flow through a free screen slot',pts,.010,p['stream'])
        visible([ob],[(43.4,47.9)])
        marker=c.sphere('Air fleck through remaining slot',pts[0],(.018,.012,.009),p['foam'])
        for t in (43.4+j*.18,45.6+j*.18):
            keys(marker,'location',[(t+k*.28,point) for k,point in enumerate(pts)])
        visible([marker],[(43.4+j*.18,44.26+j*.18),(45.6+j*.18,46.46+j*.18)])
    # A physical bowl in exposed alluvium, then the same spot protected by stones.
    vs=[]; fs=[]
    for j in range(16):
        for i in range(24):
            x,y=3.84+i*.087,.18+j*.075
            z=-1.70-.205*math.exp(-((x-4.45)**2/.09+(y-.80)**2/.065))
            vs.append((x,y,z))
            k=len(vs)-1
            if i and j: fs.append((k-25,k-24,k,k-1))
    scour=c.mesh('Hypothetical local scour',vs,fs,p['soil'])
    basis=scour.shape_key_add(name='Scoured bowl')
    flat=scour.shape_key_add(name='Before impact')
    for vertex in flat.data: vertex.co.z=-1.696
    keys(flat,'value',[(57.9,1),(58.65,1),(61.5,0)])
    visible([scour],[(58,62.6)])
    # The scoured centre exposes darker wet alluvium, visible above the concrete invert.
    damp=v.surface('Freshly exposed wet earth','33271e','664c32',26,.54,.0035)
    scour.data.materials.append(damp)
    for poly in scour.data.polygons:
        if poly.center.z < -1.765: poly.material_index=1
    # A few bright bubbles travel continuously down both active water paths.
    for i in range(18):
        bead=c.sphere('Catchlight in outlet runoff',(0,0,0),(.016,.011,.007),p['foam'])
        u=f'((frame*0.016+{i/18:.4f})%1)'
        for j,expr in enumerate((f'{jet_start.x}+{.67*direction.x}*{u}',f'{jet_start.y}+{.67*direction.y}*{u}',
                                 f'{jet_start.z+.05}-.56*{u}**2')):
            bead.driver_add('location',j).driver.expression=expr
        visible([bead],[(0,29.7),(34.4,38.4),(43,84)])
    rain=[]
    for i in range(52):
        x,y=rand.uniform(-4.4,1.2),rand.uniform(6.3,9.6)
        ob=v.S('Rain over the row',[(0,0,0),(.011,0,-.13)],.004,p['stream'])
        ob.location=(x,y,0)
        ob.driver_add('location',2).driver.expression=f'3.8-((frame*.165+{i*.073})%3.6)'
        rain.append(ob)
    visible(rain,[(3,13.65)])
    # Hard cuts between independently blocked Track A cameras, all on the same model.
    low=(3.10,.54,-1.38); toe=(4.42,.83,-1.75); basin=(.20,1.30,-.56)
    def shot(start,end,title,look,view,az,el,move=None):
        rig=v.Rig(scene)
        rig.cam.name=title
        for t,target,size in [(start,look,view),(end-1/FPS,move or look,view*.94)]:
            rig.pose(target,size,az,el,target,46,6.3,frame(t))
        marker=scene.timeline_markers.new(title,frame=frame(start)); marker.camera=rig.cam
        return rig.cam
    first=shot(0,1.45,'Titis terakhir',v.BEAD,.11,20,-11,(v.BEAD[0],v.BEAD[1],v.BEAD[2]-.021))
    shot(1.45,3,'Mulut paip',low,1.72,37,17)
    shot(3,6.8,'Undur ke bumbung',(-1,7.4,2.1),5.7,5,16,(-1.0,6.85,1.3))
    shot(6.8,10.6,'Ikut daun',(.04,6.49,-.07),1.26,4,62,(-.50,6.49,-.07))
    shot(10.6,14,'Deret rumah',(-1.0,5.5,1.00),11.7,10,25)
    model_view=(model_x,model_y,-.37)
    shot(14,17.5,'Lebar longkang',model_view,5.5,6,38)
    for start,end in [(17.5,20.3),(24.6,27)]:
        shot(start,end,'Tolok hilir', (model_x+.60,model_y,-.34),2.58,8,26)
    shot(20.3,21.6,'Hujan yang sama',model_view,5.5,6,38)
    shot(21.6,24.6,'Masuk deras',(-1.4,2.0,-.57),3.0,-12,19)
    shot(27,29.7,'Ruang simpanan',basin,7.9,-15,15)
    shot(29.7,34.4,'Mulut tinggi',(2.15,.77,-.71),2.75,-41,22)
    shot(34.4,38.4,'Kembali ke dasar',(2.16,.81,-1.17),2.26,-37,27)
    shot(38.4,42.8,'Bukaan tertutup',(2.18,.80,-1.29),1.32,-49,21)
    shot(42.8,48,'Celah jeriji',(1.97,.83,-1.11),1.64,-52,28)
    shot(48,53.2,'Tinggi air',basin,7.45,-13,18)
    shot(53.2,58,'Limpah atas',(2.58,1.8,-.12),2.72,27,27,(3.54,1.38,-.83))
    for start,end in [(58,62.6),(62.6,67)]:
        shot(start,end,'Kaki saluran',toe,2.18,42,49)
    shot(67,69.6,'Mulut paip semula',low,1.72,37,17)
    shot(69.6,74.3,'Jalur basah',(.55,2.39,-.64),2.55,-10,13)
    shot(74.3,78,'Hujan tadi',low,1.72,37,17)
    shot(78,84,'Dari longkang ke kolam',(.65,2.10,-.12),15.10,7,20,(.65,2.5,.28))
    scene.camera=first
    return scene


if __name__=='__main__':
    launch(Path(__file__).resolve(),build,84)
