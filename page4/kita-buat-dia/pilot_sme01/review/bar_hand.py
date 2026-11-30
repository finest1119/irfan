"""Build Bar's left arm insert from the base mesh and fitting recipe used by the pilot.

Bar's arm is baked in relaxed and gripping poses using the real articulated finger bones.
The material reproduces the v3 tint over the original body UVs. Only the left arm and the
packed skin image are retained in the studio scene; reference assets are read-only.
"""
import ast
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

def left_hand(scene, material, empty):
    here=Path(__file__).resolve().parent
    bar_source=here.parents[2]/'character_bar/build_bar_v3.py'
    base_path=next((here.parents[3]/'assets/cc0/quaternius/UBC_Standard').rglob('Superhero_Male_FullBody.gltf'))
    nodes=ast.parse(bar_source.read_text()).body
    selected=[n for n in nodes if isinstance(n,ast.FunctionDef) and n.name in {'ramp','frame_point','fit_body'}]
    env={'V':Vector,'math':math}
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(bar_source),'exec'),env)
    fit=env['fit_body'];before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(base_path),bone_heuristic='BLENDER',import_pack_images=False)
    imported=set(bpy.data.objects)-before
    body=next(o for o in imported if o.name=='SuperHero_Male')
    rig=next(o for o in imported if o.type=='ARMATURE')
    rig.animation_data_clear()
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    coords=[v.co.copy() for v in body.data.vertices]
    rest_tree=BVHTree.FromPolygons(coords,[tuple(p.vertices) for p in body.data.polygons])
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for b in rig.data.edit_bones:
        b.head=env['frame_point'](b.head)
        b.tail=env['frame_point'](b.tail)
    bpy.ops.object.mode_set(mode='OBJECT')
    for v,co in zip(body.data.vertices,coords):v.co=fit(co)
    body.data.update()
    polygons=[p for p in body.data.polygons if min(coords[i].x for i in p.vertices)>.349]
    used=sorted({i for p in polygons for i in p.vertices})
    remap={idx:j for j,idx in enumerate(used)}
    def finger_pose(digit,angles):
        for j,deg in enumerate(angles,1):
            b=rig.pose.bones[f'{digit}_{j:02}_l']
            q=b.bone.matrix_local.to_quaternion()
            rot=Quaternion((0,0,1),math.radians(deg)) if digit=='thumb' else Quaternion((0,1,0),math.radians(deg))
            b.rotation_quaternion=q.inverted() @ rot @ q
    def evaluated():
        bpy.context.view_layer.update()
        return body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    def points():
        eva=evaluated()
        return [eva.vertices[idx].co.copy() for idx in used]
    flexions={'index':(34,65,53),'middle':(38,65,55),'ring':(40,66,54),'pinky':(40,65,51),'thumb':(15,19,19)}
    for d,full in flexions.items():finger_pose(d,[.08*x for x in full])
    opened=points()
    joint=rig.pose.bones['middle_01_l'].head.copy()
    grip_center=Vector((joint.x+.003,.057,1.399))
    # Close the original finger joints until their skinned pads first meet the solid handle.
    # Sweeping individual joints also lets a distal segment wrap around a proximal segment at rest.
    def distance(v):
        p=(v-grip_center)*1.36
        radial=math.hypot(p.x,p.z)
        # The front lip is wider and extends farther toward the viewer than the collar.
        def solid(radius,ylo,yhi):
            side=radial-radius
            end=max(ylo-(p.y-.145),p.y-.145-yhi)
            return math.hypot(max(0,side),max(0,end))+min(max(side,end),0.)
        return min(solid(.031,-.1845,-.0795),solid(.034,-.1925,-.1835))
    for digit,full in flexions.items():
        names={g.index for g in body.vertex_groups if g.name.startswith(digit+'_') and g.name.endswith('_l')}
        ids=[i for i in used if sum(g.weight for g in body.data.vertices[i].groups if g.group in names)>.4]
        state=[.08*v for v in full]
        def clearance(angles):
            finger_pose(digit,angles)
            geom=evaluated()
            return min(distance(geom.vertices[i].co) for i in ids)
        # Small steps across all three phalanges retain the natural flexion order.
        for step in range(14):
            for j in (0,1,2):
                trial=state.copy()
                trial[j]=min(full[j],trial[j]+full[j]/13)
                if clearance(trial)>-.00055:
                    state=trial
        # Refine each joint just above the contact surface.
        for j in (2,1,0):
            lo,hi=state[j],min(full[j],state[j]+full[j]/13)
            for _ in range(5):
                trial=state.copy();trial[j]=(lo+hi)/2
                if clearance(trial)>-.0006:lo=trial[j]
                else:hi=trial[j]
            state[j]=lo
        finger_pose(digit,state)
        print('GRIP',digit,tuple(round(a,2) for a in state),round(clearance(state)*1000,2),'mm',flush=True)
    closed=points()
    mesh=bpy.data.meshes.new('Bar v3 left arm and fingers')
    mesh.from_pydata([p-grip_center for p in opened],[],[[remap[i] for i in p.vertices] for p in polygons])
    uv=mesh.uv_layers.new(name='Bar skin UV');orig=body.data.uv_layers.active
    for dst,src in zip(mesh.polygons,polygons):
        dst.use_smooth=True
        for di,si in zip(dst.loop_indices,src.loop_indices):uv.data[di].uv=orig.data[si].uv
    hand=bpy.data.objects.new('Bar · articulated left hand and forearm',mesh);scene.collection.objects.link(hand)
    # Keep named contact pads in the editable mesh for geometric QA.
    for digit in ('index','middle','ring','pinky','thumb'):
        group=hand.vertex_groups.new(name='Pads · '+digit)
        ids={g.index for g in body.vertex_groups if g.name.startswith(digit+'_') and g.name.endswith('_l') and '_01_' not in g.name}
        weights=[j for j,idx in enumerate(used) if sum(g.weight for g in body.data.vertices[idx].groups if g.group in ids)>.45]
        group.add(weights,1.,'REPLACE')
    hand.shape_key_add(name='Relaxed grasp')
    grip=hand.shape_key_add(name='Pads closed around cartridge handle')
    for vertex,co in zip(grip.data,closed):vertex.co=co-grip_center
    # Retain the actual UBC skin color texture with the multiply correction of the v3 identity.
    skin=material('Bar · v3 sawo matang skin',(.33,.16,.096),0,.54,140)
    tree=skin.node_tree;bs=tree.nodes.get('Principled BSDF')
    bs.inputs['Subsurface Weight'].default_value=.08
    bs.inputs['Subsurface Scale'].default_value=.008
    albedo=tree.nodes.new('ShaderNodeTexImage')
    albedo.image=bpy.data.images.load(str(base_path.with_name('T_Superhero_Male_Dark.png')),check_existing=True)
    albedo.image.pack()
    tint=tree.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY'
    tint.inputs[0].default_value=1;tint.inputs[2].default_value=(.602,.511,.451,1)
    tree.links.new(albedo.outputs['Color'],tint.inputs[1]);tree.links.new(tint.outputs[0],bs.inputs['Base Color'])
    mesh.materials.append(skin)
    rig_parent=empty('Bar · manual handling pose')
    hand.parent=rig_parent
    # Native source arm size is scaled to the drive study's 1.5x pilot scale.
    # A left-to-right hand path exposes the hand dorsum and blue cuff to the close-up camera.
    rig_parent.rotation_euler.y=math.radians(30)
    rig_parent.scale=(1.36,)*3
    def cloth(name,sections,m):
        rows=[];N=56
        for x,offset in sections:
            mid=Vector((x,.073,1.443));row=[]
            for i in range(N):
                t=i*math.tau/N
                ray=Vector((0,math.cos(t),math.sin(t)))
                hit=rest_tree.ray_cast(mid+.24*ray,-ray,.32)[0]
                at=hit if hit is not None else mid+.078*ray
                row.append(fit(at+ray*offset)-grip_center)
            rows.append(row)
        verts=[co for row in rows for co in row]
        faces=[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j) for i in range(len(rows)-1) for j in range(N)]
        data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.materials.append(m)
        ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.parent=rig_parent
        for p in data.polygons:p.use_smooth=True
        return ob
    blue=material('Bar · indigo cotton work shirt',(.032,.097,.202),0,.73,120)
    denim=material('Bar · reverse denim double roll',(.105,.224,.321),0,.76,160)
    cloth('Bar · fitted indigo shirt sleeve',[(.145,.027),(.205,.029),(.26,.019),(.31,.016),(.35,.012),(.39,.009),(.407,.006)],blue)
    cloth('Bar · double-rolled blue cuff',[(.362,.008),(.366,.014),(.38,.014),(.385,.010),(.390,.016),(.405,.016),(.412,.009),(.412,.002)],denim)
    for o in imported:bpy.data.objects.remove(o,do_unlink=True)
    return rig_parent,grip,hand
