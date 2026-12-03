"""Pool Pop. Run from Blender 5.3 with -b --factory-startup --python-exit-code 1 -P this_file.
The shot sheet owns half-open 30 fps frame coordinates. The companion
ed_pool_pop_animatic.py renders a CPU studio-light pass of this saved scene.
"""
import json
import math
import re
import sys
from importlib import import_module
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/ed-pool-pop'
sys.path[:0] = [str(ROOT/'pipeline/blender'), str(ROOT/'pipeline/cutaway')]
from anim_lib import core
import cutlib

FPS = 30
sheet = (OUT/'SHOTLIST.md').read_text()
shots = [(name,int(a),int(b)) for name,a,b in re.findall(
    r'\| \*\*(S\d+)(?: P)?\*\* \| [^|]+ \| [^|]*?\((\d+)–(\d+)\)', sheet)]
# SHOTLIST uses zero-based picture offsets. Blender frames 1..2237 present those
# same pictures at t=(frame-1)/30, including the first picture at t=0.
shots = [(name, a + 1, b + 1) for name, a, b in shots]
assert len(shots) == 29 and all(a[2]==b[1] for a,b in zip(shots,shots[1:]))
plan = json.loads(re.search(r'```json\s*(.*?)\s*```',sheet,re.S)[1])
# Normalized cues use job L's approved 30 fps endpoints as editorial coordinates.
original = [0,80,153,232,307,375,452,538,628,688,763,818,900,978,1016,1118,
            1216,1316,1351,1442,1530,1606,1708,1801,1854,1974,2041,2165,2260,2340]

def frame(cue):
    for i, (_,a,b) in enumerate(shots):
        if cue <= original[i+1]:
            return round(a+(b-a)*(cue-original[i])/(original[i+1]-original[i]))
    raise ValueError(cue)

def engine_ranges():
    c = plan['cuts']
    return [[c[0]+1,c[1]+1],[c[2]+1,c[3]+1]]

def empty(name,loc=(0,0,0),parent=None):
    obj=core.object_in(scene,name,parent=parent)
    obj.location=loc
    return obj

def block(name,loc,size,mat,parent=None,bevel=0):
    obj=core.box(scene,name,loc,size,mat,parent)
    if bevel:
        mod=obj.modifiers.new('Rounded edge','BEVEL')
        mod.width=bevel
        mod.segments=3
        obj.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return obj

def tex(asset, color, meters):
    """Metre-scaled box projection also works on section meshes without UVs."""
    m = core.material(asset, color)
    tree = m.node_tree
    bsdf = tree.nodes['Principled BSDF']
    coord = tree.nodes.new('ShaderNodeTexCoord')
    scale = tree.nodes.new('ShaderNodeVectorMath')
    scale.operation = 'SCALE'
    tree.links.new(coord.outputs['Object'], scale.inputs[0])
    scale.inputs['Scale'].default_value = 1 / meters

    def stock_map(kind):
        path = next(ROOT / item['path'] for item in assets[asset]['files']
                    if '_' + kind + '_' in item['path'])
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = bpy.data.images.load(str(path), check_existing=True)
        if kind != 'diff':
            node.image.colorspace_settings.name = 'Non-Color'
        node.projection = 'BOX'
        node.projection_blend = .18
        tree.links.new(scale.outputs['Vector'], node.inputs['Vector'])
        return node.outputs['Color']

    # Colourize the stock value variation, including the darker pores and joints.
    tint = tree.nodes.new('ShaderNodeMixRGB')
    tint.blend_type = 'OVERLAY'
    tint.inputs[0].default_value = .82
    tint.inputs[1].default_value = (*color, 1)
    tree.links.new(stock_map('diff'), tint.inputs[2])
    tree.links.new(tint.outputs[0], bsdf.inputs['Base Color'])
    tree.links.new(stock_map('rough'), bsdf.inputs['Roughness'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .29
    bump.inputs['Distance'].default_value = .023 * meters
    tree.links.new(stock_map('disp'), bump.inputs['Height'])
    tree.links.new(bump.outputs[0], bsdf.inputs['Normal'])
    return m

def section_sand(name, dark, light, wet=False):
    # The stock diffuse is low-contrast (mostly 0.06–0.33 in linear space).
    # Expand its actual grain values; retain stock displacement and roughness.
    mat = tex('coast_sand_01', light, 1.55)
    mat.name = name
    tree = mat.node_tree
    shader = tree.nodes['Principled BSDF']
    albedo = next(n for n in tree.nodes if n.type == 'TEX_IMAGE' and '_diff_' in n.image.name)
    coords = next(n for n in tree.nodes if n.type == 'TEX_COORD')
    # Sedimentary lenses vary at a larger scale so they survive a phone downsample.
    stretch = tree.nodes.new('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (.9, .9, 3.2)
    tree.links.new(coords.outputs['Object'], stretch.inputs[0])
    lenses = tree.nodes.new('ShaderNodeTexNoise')
    lenses.inputs['Scale'].default_value = 2.1
    lenses.inputs['Detail'].default_value = 2.5
    tree.links.new(stretch.outputs[0], lenses.inputs['Vector'])
    grain = tree.nodes.new('ShaderNodeMixRGB')
    grain.inputs[0].default_value = .39
    tree.links.new(albedo.outputs[0], grain.inputs[1])
    tree.links.new(lenses.outputs['Fac'], grain.inputs[2])
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    for stop, value, rgb in zip(ramp.color_ramp.elements, (.225, .365), (dark, light)):
        stop.position = value
        stop.color = (*rgb, 1)
    tree.links.new(grain.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], shader.inputs['Base Color'])
    if wet:
        damp_sand = ramp.color_ramp.elements.new(.296)
        damp_sand.color = (.128,.136,.137,1)
        roughness = shader.inputs['Roughness'].links[0].from_socket
        damp = tree.nodes.new('ShaderNodeMath')
        damp.operation = 'MULTIPLY'
        damp.inputs[1].default_value = .69
        tree.links.new(roughness, damp.inputs[0])
        tree.links.new(damp.outputs[0], shader.inputs['Roughness'])
    return mat

def area_stage(name):
    global stage
    stage=empty(name,(len(stages)*160,0,0))
    stages.append(stage)
    return stage

def at(name,xyz):
    return empty(name,xyz,stage)

def land(name,xyz,size,mat,bevel=0):
    return block(name,xyz,size,mat,stage,bevel)

def process(module,target,lo,hi,**params):
    start, stop = frame(lo), frame(hi)
    if module == 'fx/xray_fade' and lo == 1442:
        # S20 specifies the fade independently from the following arrow growth.
        cue = re.search(r'^\| S20 \| `xray_p` f(\d+)–(\d+)', sheet, re.M)
        start, stop = (int(n) + 1 for n in cue.groups())
    if module == 'build/shotcrete_coat':
        _, shot_start, shot_stop = shots[6]
        if min(stop, shot_stop - 1) - max(start, shot_start) < 75:
            raise ValueError('S07 needs 75 visible spray intervals within the shot.')
    print(f'{module} {start}..{stop}',flush=True)
    # Screen-space regions follow the material in the centered process close-ups.
    # Extended shots with several camera marks use the entire moving view.
    closeups={307:(.12,.23,.87,.83),457:(.15,.28,.89,.73),763:(.18,.32,.84,.78),
              818:(.12,.24,.88,.78),906:(.17,.31,.86,.80),1028:(.12,.24,.88,.78),
              1356:(.11,.28,.92,.73),1376:(.12,.40,.92,.73),1810:(.18,.22,.87,.77),
              2050:(.12,.30,.87,.76)}
    if lo in closeups: params.setdefault('region',closeups[lo])
    bpy.context.view_layer.update()
    return import_module('anim_lib.'+module.replace('/','.')).build(
        scene,target,start,stop,registry=registry,**params)

def model(name,folder):
    path=next((ROOT/'assets/cc0/polypizza'/folder).glob('*.glb'))
    bpy.ops.import_scene.gltf(filepath=str(path))
    parts=[o for o in bpy.context.selected_objects if o.type=='MESH']
    bpy.context.view_layer.update()
    from mathutils import Matrix
    transforms=[o.matrix_world.copy() for o in parts]
    for o, transform in zip(parts,transforms):
        o.data=o.data.copy(); o.data.transform(transform); o.parent=None
        o.matrix_world=Matrix.Identity(4)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join()
    obj=parts[0]
    obj.name=name
    # Applied GLTF transforms preserve the silhouette and +Z up for all instances.
    obj.matrix_world = __import__('mathutils').Matrix.Identity(4)
    for col in list(obj.users_collection): col.objects.unlink(obj)
    return obj.data

def palm(x,y,index,height):
    data=palms[index%len(palms)]
    ob=core.object_in(scene,'Wind palm',data,stage)
    low=min(v.co.z for v in data.vertices)
    high=max(v.co.z for v in data.vertices)
    scale=height/(high-low)
    ob.scale=(scale,)*3
    ob.rotation_euler.z=index*1.3
    ob.location=(x,y,-low*scale)
    return ob

def house(x,accent):
    land('Stucco ranch',(x,6.8,1.35),(7.8,4.2,2.7),plaster,.06)
    profile=[(x-4.3,2.66),(x,3.79),(x+4.3,2.66)]
    roof=cutlib.section('Clay barrel-tile roof',profile,4.45,9.12,terracotta)
    roof.parent=stage
    land('Painted rear door',(x+.4,4.67,1.03),(1,.09,2.05),accent,.025)
    for offset in (-2.05,2.46):
        land('Window casing',(x+offset,4.64,1.42),(1.76,.14,1.21),coping,.035)
        land('Window glass',(x+offset,4.55,1.42),(1.59,.045,1.03),glass)
        land('Window mullion',(x+offset,4.51,1.42),(.065,.05,1.04),coping)
    for k in (-1,1): land('Porch post',(x+3.64*k,4.25,1.23),(.12,.12,2.46),coping)

def strand(name, points, radius, mat, parent):
    ob = cutlib.strand(name, points, radius, mat)
    ob.parent = parent
    return ob

def patio(x):
    for offset, angle in ((-1.3, -.25), (.13, .26)):
        chair = at('Slatted patio chair', (x + offset, 3.02, .03))
        if stage.name == 'After the storm' and x > 0 and offset < 0:
            chair.location = (1.12,-2.40,.03)
        chair.rotation_euler.z = angle
        for side in (-.24, .24):
            strand('Bent aluminium legs', [(side,-.26,.01),(side,-.21,.42),
                   (side,.18,.42),(side,.29,.01)], .025, rail, chair)
            strand('Armrest', [(side,-.15,.43),(side,-.15,.62),(side,.21,.62)],
                   .024, rail, chair)
        for j in range(6):
            block('Seat webbing', (0,-.22+.077*j,.43), (.47,.065,.033), teal, chair)
        for j in range(7):
            slat = block('Backrest webbing', (0,.19+.019*j,.48+.07*j),
                         (.48,.037,.062), coral, chair)
            slat.rotation_euler.x = -.24

def landscaping():
    # The deck is surrounded by planting and a continuous ground plane outside
    # the camera-facing section, so a low camera sees a real local horizon.
    for x in (-8.1, 8.1):
        land('Mulched border',(x,4.31,.016),(.83,3.40,.08),mulch)
        for j in range(7):
            shrub = rounded('Wax myrtle', (x+.13*math.sin(j),2.83+.48*j,.42),
                            (.49,.55,.46+.11*math.sin(2*j)),grass,stage)
            shrub.rotation_euler.z = j
        for j in range(5):
            land('Boundary post',(x, 2.42+j*.86,.59),(.09,.10,1.24),fence,.01)
        for z in (.29,.57,.86,1.10):
            land('Fence boards',(x,4.14,z),(.07,3.60,.18),fence,.012)
    patio(-4.35); patio(4.35)
    # A tree line behind the neighbourhood breaks the bare pure-sky horizon.
    land('Distant neighbourhood lawn',(-38,8,-.30),(60,85,.22),grass)
    for j in range(16):
        y=-20+2.9*j
        rounded('Distant canopy',(-29+1.7*math.sin(j),y,1.15),
                (2.7,2.56,1.4+.7*math.sin(j*1.8)),hedge,stage)

def ladder(x):
    # Steps and curved stainless handrails sit inside the west return.
    for y in (.07,.65):
        strand('Ladder gooseneck',[(x-3.32,y,.045),(x-3.32,y,.60),
               (x-3.26,y,.74),(x-3.12,y,.78),(x-2.92,y,.69),
               (x-2.86,y,.51),(x-2.86,y,-1)], .034,rail,stage)
    for z in (-.82,-.53,-.24,.05):
        land('Ladder tread',(x-2.86,.36,z),(.13,.58,.043),rail,.01)

def surroundings():
    house(-4.35,coral); house(4.35,teal); landscaping()
    land('Low stucco garden wall',(0,2.3,.29),(.21,4.8,.58),fence,.045)
    land('Wall cap',(0,2.3,.615),(.29,4.9,.075),coping,.025)
    land('Rear lawn',(0,37,-.10),(82,70,.20),grass)
    return [palm(-8.5,2.7,0,5.7),palm(1.25,4.25,1,5.0),palm(8.4,2.35,2,5.6)]

def plots():
    for x in (-4.35,4.35):
        # Continue the cut below the deepest water-table pose. A downward
        # camera should still see saturated sediment at the foot of the frame.
        land('Deep saturated sand section',(x,.12,-7.06),(8.64,3.96,7.96),aquifer)
        # Soil is a continuous extruded cut, with a recess down to the deep end.
        profile=[(x-4.32,-3.1),(x+4.32,-3.1),(x+4.32,0),(x+3.18,0),
                 (x+3.18,-1.70),(x-3.18,-1.70),(x-3.18,0),(x-4.32,0)]
        ob=cutlib.section('Excavated sand section',profile,-1.86,2.15,sand)
        ob.parent=stage
        for side in (-1,1):
            land('Loam',(x+side*3.75,.13,-.11),(1.12,4.02,.2),loam)
            land('Grass margin',(x+side*3.75,.13,0),(1.12,4.02,.055),grass)
        land('Sand backfill',(x,2.75,-1.54),(8.64,1.28,3.07),sand)
        land('Rear turf',(x,2.75,0),(8.64,1.28,.05),grass)

def pool(x,closed=True,raised=False,full=False):
    root=at('Pool shell and coping',(x,0,0))
    slab=block('Deep end floor',(0,0,-1.60),(6.23,3.61,.20),concrete,root,.035)
    for side in (-1,1):
        block('Tiled return wall',(side*3.045,0,-.74),(.18,3.62,1.68),concrete,root,.025)
        block('Coping return',(side*3.045,0,.075),(.29,3.83,.12),coping,root,.03)
    for side in ((-1,1) if closed else (1,)):
        block('Tile band and shell',(0,side*1.745,-.74),(6.24,.18,1.68),concrete,root,.025)
        block('Rim stone',(0,side*1.745,.075),(6.36,.30,.12),coping,root,.03)
    for side in (-1,1):
        block('Waterline mosaic',(side*2.947,0,-.15),(.022,3.35,.46),tile,root)
    block('Back mosaic',(0,1.638,-.15),(5.93,.025,.46),tile,root)
    if closed: block('Front mosaic',(0,-1.638,-.15),(5.93,.025,.46),tile,root)
    for j in range(3):
        block('Shallow-end entry step',(2.71-j*.25,1.03,-.34-j*.24),
              (.52,1.05,.20),coping,root,.045)
    if raised:
        root.location.z=.711
        root.rotation_euler.y=math.radians(3.8)
    if full: block('Full pool water',(0,0,-.78),(5.89,3.30,1.49),water,root,.025)
    return root,slab

def shell_finish(root, closed=True):
    # The outside of a buried shell carries earth staining up to the coping.
    for side in (-1, 1):
        block('Earth-stained shell return',(side*3.145,0,-.70),
              (.022,3.56,1.53), shell_dirty,root,.009)
    front = block('Earth-stained outer face',(0,-1.847,-.70),
                  (6.22,.036,1.53),shell_dirty,root,.01)
    if not closed:
        block('Front coping stone',(0,-1.745,.075),(6.36,.30,.12),coping,root,.03)
    # A small irregular pool rests horizontally on the deep side.
    vertices=[(0,0,.012)]
    for i in range(40):
        t=i*math.tau/40
        r=1+.14*math.sin(3*t+.8)+.075*math.cos(5*t-.4)
        vertices.append((1.08*r*math.cos(t),.90*r*math.sin(t),0))
    puddle=core.mesh(scene,'Muddy heel puddle',vertices,
                     [(0,1+i,1+(i+1)%40) for i in range(40)],silt,root)
    puddle.location=(-1.84,.06,-1.487)
    # Damp soil adhesion marks just beneath the lifted coping.
    for side in (-1,1):
        for j in range(12):
            z=-.24-.30*(.5+.5*math.sin(j*1.8))
            u=-2.93+j*.53
            core.mesh(scene,'Vertical mud streak',
                [(u-.06,side*1.87,z+.16),(u+.10,side*1.87,z+.16),
                 (u+.035,side*1.87,z-.23-.07*math.sin(j)),(u-.037,side*1.87,z-.10)],
                [(0,1,2,3)],mulch,root)
    return front

def sod_blades(slab, top, rng):
    # Seed tufts on the actual folded surface using barycentric coordinates.
    # The blade width and lean vary so the torn edge has a grassy silhouette.
    verts, faces = [], []
    for _ in range(64):
        i = rng.randrange(len(top))
        u, v = rng.random(), rng.random()
        if u + v > 1:
            u, v = 1-u, 1-v
        point = (Vector((0,0,.072))*(1-u-v) + Vector(top[i])*u
                 + Vector(top[(i+1) % len(top)])*v)
        for _ in range(3):
            yaw = rng.uniform(0,math.tau)
            width = rng.uniform(.003,.007)
            spread = Vector((math.cos(yaw),math.sin(yaw),0))
            tip = point + Vector((.013,-.005,rng.uniform(.022,.047))) + spread*.013
            start = len(verts)
            verts.extend((point-spread*width, point+spread*width, tip))
            faces.append((start,start+1,start+2))
    core.mesh(scene,'Bent lawn blades on torn sod',verts,faces,hedge,slab)

def deck_damage(x, control=None):
    # Torn sod and separate concrete units advance with the library heave.
    # The same end transforms dress the comparison frames after the storm.
    from random import Random
    rng = Random(106)
    for side in (-1, 1):
        for j in range(9):
            dx = -2.82 + .706*j
            tilt = rng.uniform(.11,.39) * -side
            height = rng.uniform(.07,.23)
            paver = land('Split apron paver',(x+dx,side*2.09,.052),
                         (.68,.48,.11),pavers,.019)
            # Jagged, folded tongues of rooted sod peel up between pavers.
            # Unequal edges and a torn notch interrupt the silhouette even in profile.
            length, width = rng.uniform(.25,.45), rng.uniform(.12,.26)
            rim = [(-1,-.4),(-.71,-.8),(-.21,-.67),(.05,-1),(.44,-.54),
                   (.92,-.63),(.76,-.19),(1,.18),(.25,.39),(.49,.84),
                   (-.12,.69),(-.58,1),(-.73,.42),(-1,.28)]
            edge = [(u*length*rng.uniform(.86,1.1),v*width*rng.uniform(.78,1.2))
                    for u,v in rim]
            count = len(edge)
            base_rim = [(u*.94,v*.91,-rng.uniform(.045,.10)) for u,v in edge]
            top_rim = [(u,v,.04 + .055*(u/length)**2 + rng.uniform(-.023,.025))
                       for u,v in edge]
            verts = base_rim + top_rim + [(0,0,.072)]
            faces = [tuple(reversed(range(count)))]
            for i in range(count):
                k = (i+1) % count
                faces.extend([(i,k,count+k,count+i),(2*count,count+i,count+k)])
            sod = core.mesh(scene,'Ripped sod with root ball',verts,faces,mulch,stage)
            sod.data.materials.append(hedge)
            for i in range(count):
                sod.data.polygons[2+2*i].material_index = 1
            sod_blades(sod,top_rim,Random(372+side*17+j))
            sod.location=(x+dx+rng.uniform(-.14,.14),side*(2.40+rng.uniform(-.12,.12)),.025)
            sod.rotation_euler.z=rng.uniform(-.64,.64)
            peel = tilt * rng.uniform(1.8,3.1)
            moving = [(paver,.052,height,tilt),(sod,.025,height*.59,peel)]
            if j in (1,4,7):
                # Detached earth starts at the torn edge, then rolls onto the paving.
                lump = rounded('Loose soil clod',(sod.location.x+.16,sod.location.y+side*.17,.02),
                               (.082,.062,.052),mulch,stage)
                for v in lump.data.vertices:
                    v.co *= 1+.18*math.sin(5*v.co.x+3*v.co.y-2*v.co.z)
                moving.append((lump,.02,.033,-side*.78))
            for ob, base, rise, tilt in moving:
                if control is None:
                    ob.rotation_euler.x = tilt
                    ob.location.z = base + rise
                else:
                    core.drive(ob,'rotation_euler',control,f'{tilt}*p',0)
                    core.drive(ob,'location',control,f'{base}+{rise}*p',2)

def sound_deck(x):
    for side in (-1,1):
        for j in range(8):
            land('Level deck paver',(x-2.78+j*.795,side*2.18,.022),
                 (.78,.68,.078),pavers,.014)
        for j in range(5):
            land('Return deck paver',(x+side*3.45,-1.48+j*.74,.022),
                 (.56,.73,.078),pavers,.014)

def apron():
    for j in range(4):
        for i in range(12):
            x = -8.25+i*1.50 + .38*(j%2)
            land('Jointed approach paver',(x,-2.96-.79*j,-.054),
                 (1.478,.774,.105),pavers,.012)
    land('Subgrade below joints',(0,-4.53,-.12),(18.7,5.38,.11),mulch)
    land('Front lawn',(0,-19.74,-.14),(50,28.6,.24),grass)
    for side in (-1,1):
        land('Side lawn',(side*17,0,-.13),(16.8,20,.23),grass)

def test_stake(x):
    # Stationary vernier painted at one-inch intervals. A separate triangular witness
    # rides with the shell. Close framing preserves the true one-inch displacement.
    land('Survey post',(x,-2.12,-1.37),(.12,.08,.74),coping,.006)
    for k in range(-9,6):
        land('Inch graduation',(x,-2.165,-1.34+k*.0254),(.115 if k in (0,1) else .060,.012,.007),coral if k==1 else teal)

def witness(root):
    m=cutlib.section('Moving witness tip',[(-2.95,-1.34),(-2.71,-1.368),(-2.71,-1.312)],-2.18,-2.17,coral)
    m.parent=root

def band(x,lo,hi,src,dst,d0=0,d1=0):
    for side in (-1,1):
        process('flow/groundwater_level',at('Saturated shoulder',(x+side*3.75,-1.91,0)),lo,hi,
                size=(1.12,.034),bottom=-3.08,levels=(src,dst),depression=(d0,d1),
                wells=((-side*.55,0),),radius=.44,material=aquifer)
    land('Saturated bed',(x,-1.90,-2.70),(6.4,.04,.73),aquifer)

def level(target,lo,hi,src,dst,**kwargs):
    return process('flow/liquid_level',target,lo,hi,levels=(src,dst),**kwargs)

def lift(root,lo,hi,height,tilt=0,**kw):
    return process('rigid/uplift',root,lo,hi,height=height,tilt_degrees=tilt,rim_radii=(3.13,1.83),soil_material=sand,**kw)

def ground_grid():
    nx,ny=169,67
    pts=[(13*(i/(nx-1)-.5),6*(j/(ny-1)-.5),0) for j in range(ny) for i in range(nx)]
    faces=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    return core.mesh(scene,'Turf to excavate',pts,faces,grass.copy(),stage)

def hero_site(name):
    area_stage(name); plots(); surroundings()
    return pool(-4.35,False)

def valve_fixture(position):
    o=at('Main drain pot',position)
    o.scale=(.47,)*3
    return o

def extra_progress(result,lo,hi,start,end):
    for t,p in ((lo,start),(hi,end)):
        result.progress['progress']=float(p)
        result.progress.keyframe_insert(data_path='["progress"]',frame=frame(t))

def shell_tests():
    root,slab=hero_site('Bare sand load test')
    # The deep-end floor drains toward the valve. A gradual shore travels across
    # this shallow crossfall as water enters, instead of two flat planes crossing.
    for v in slab.data.vertices:
        if v.co.z > 0:
            v.co.z += .027 * (v.co.x + 3.115) + .010 * (v.co.y + 1.805)
    witness(root); test_stake(-7.31)
    band(-4.35,544,618,-2.08,-1.08)
    lift(root,553,628,.0508,1.5)
    lift(root,688,763,-.0508,-1.5,ground_z=-.05)
    lift(root,818,894,.0254)
    # Back-to-back phase calls drive one physical hinge. Reuse the seated body
    # and keep the library's two independent component curves on nested pivots.
    v=valve_fixture((-6.88,-2.02,-1.48))
    seat=process('flow/valve_flap',v,628,688,mode='seat_lift')
    hinge=next(o for o in v.children_recursive if o.name.startswith('Flap hinge'))
    flow=process('flow/valve_flap',v,688,763,mode='flow',start_degrees=0,open_degrees=32)
    hinges=[o for o in v.children_recursive if o.name.startswith('Flap hinge') and o!=hinge]
    control_hinge=hinges[0]
    # Copy only the library's incremental hinge drive; its duplicate sleeve never renders.
    glove(hinge.parent,(.60,.07,.32),1.35)
    pivot=empty('Second flap travel',tuple(hinge.location),hinge.parent)
    control_hinge_copy=control_hinge.copy(); scene.collection.objects.link(control_hinge_copy)
    control_hinge_copy.parent=pivot; control_hinge_copy.location=(0,0,0)
    hinge.parent=control_hinge_copy; hinge.location=(0,0,0)
    duplicate=control_hinge.parent.parent
    for obj in reversed(list(duplicate.children_recursive)): bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.objects.remove(duplicate,do_unlink=True)
    extra_progress(flow,763,800,1,0)
    extra_progress(seat,763,800,1,.65)
    level(at('Admitted water',(-4.35,.15,-1.51)),688,763,.006,.105,size=(5.86,2.85),material=water)
    jam=process('flow/sand_clog',v,763,818,section=True)
    packed=next(o for o in v.children_recursive if o.name.startswith('Threaded insert') and o!=hinge.parent and
                any(c.name.startswith('Grate bar') for c in o.children))
    seated=next(o for o in v.children_recursive if o.name.startswith('Threaded insert') and o!=packed)
    jam_hinge=next(child for child in packed.children if child.name.startswith('Flap hinge'))
    jam_motion=jam_hinge.copy(); scene.collection.objects.link(jam_motion)
    jam_motion.parent=hinge.parent; jam_motion.location=(0,0,0)
    hinge.parent=jam_motion
    for part in list(packed.children):
        if part.name.startswith('Grate bar'):
            part.parent=seated
    for child in list(packed.children_recursive): bpy.data.objects.remove(child,do_unlink=True)
    bpy.data.objects.remove(packed,do_unlink=True)
    root,_=hero_site('Gravel pocket matched retest')
    witness(root); test_stake(-7.31)
    pocket=at('Filter excavation',(-6.88,-2.03,-1.83))
    process('fill/gravel_pour',pocket,906,978)
    carrier=empty('Withdraw feed chute',parent=pocket)
    for part in list(pocket.children_recursive):
        if part.name.startswith(('Feed hopper','Chute stand')): part.parent=carrier
    clear=core.Progress(scene,'Withdraw empty hopper',frame(978),frame(1016),registry)
    core.drive(carrier,'location',clear.control,'1.1*p',0)
    core.drive(carrier,'location',clear.control,'.18*p',2)
    v=valve_fixture((-6.88,-2.02,-1.47))
    process('flow/valve_flap',v,978,1016,mode='seat_lift',open_degrees=0)
    # The same seated part takes groundwater from underneath on the retest.
    fixed=next(o for o in v.children_recursive if o.name.startswith('Threaded insert'))
    ret=process('flow/valve_flap',v,1028,1112,mode='retest')
    copies=[o for o in v.children_recursive if o.name.startswith('Threaded insert') and o!=fixed]
    for part in list(copies[0].children):
        if part.name.startswith(('Pressure head','Flap hinge','Trickle source')):
            if part.name.startswith('Flap hinge'):
                old=next(c for c in fixed.children if c.name.startswith('Flap hinge'))
                for c in old.children_recursive: bpy.data.objects.remove(c,do_unlink=True)
                bpy.data.objects.remove(old,do_unlink=True)
            part.parent=fixed
    for child in list(copies[0].children_recursive): bpy.data.objects.remove(child,do_unlink=True)
    bpy.data.objects.remove(copies[0],do_unlink=True)
    cover=land('Section concrete jacket',(-6.88,-1.87,-1.62),(.89,.16,.17),concrete)
    process('fx/xray_fade',cover,978,1016,opening=False)
    band(-4.35,1028,1112,-2.08,-1.08)
    lift(root,1028,1112,0)

def rounded(name,loc,size,material,parent):
    obj=cutlib.sphere(name,loc,size,material); obj.parent=parent
    return obj

def glove(parent,loc,scale=1):
    hand=empty('Work glove',loc,parent); hand.scale=(scale,)*3
    rounded('Glove palm',(0,0,0),(.092,.060,.046),coping,hand)
    for k in range(4):
        rounded('Gripping finger',(.067,.034-.023*k,-.027),(.052,.014,.028),coping,hand)
    rounded('Thumb',(.013,-.057,-.025),(.042,.023,.024),coping,hand)
    rounded('Cuff',(-.079,0,.010),(.043,.061,.053),teal,hand)
    return hand

def retarget_idle(rig, start, end):
    """Transfer the stock torso performance between the two rest-bone bases.
    The arm IK below pins the wrists, independently of the actor's breathing.
    """
    source_path = ROOT/'assets/mixamo/anims/Idle.fbx'
    bpy.ops.import_scene.fbx(filepath=str(source_path),use_anim=True)
    source = next(o for o in bpy.context.selected_objects if o.type == 'ARMATURE')
    curves = {(fc.data_path, fc.array_index): fc for fc in core.action_curves(source)}
    control = core.Progress(scene,'Operator holds pump hose',start,end,registry)
    pairs = [('Spine','spine_01'),('Spine1','spine_02'),('Spine2','spine_03'),
             ('Neck','neck_01'),('Head','Head'),('LeftShoulder','clavicle_l'),
             ('RightShoulder','clavicle_r')]
    for src, dst in pairs:
        src = 'mixamorig:' + src
        rest = source.matrix_world @ source.data.bones[src].matrix_local
        basis = rig.data.bones[dst].matrix_local.to_quaternion().inverted() @ rest.to_quaternion()
        path = source.pose.bones[src].path_from_id('rotation_quaternion')
        bone = rig.pose.bones[dst]
        # Sample original quaternions in clip time. Blend keyed poses with
        # smooth tangents and progress exactly on the scene's recorded clock.
        prev = Quaternion()
        for f in list(range(start,end,3)) + [end]:
            t = 24 + control.fcurve.evaluate(f) * (end-start)
            rot = Quaternion([curves[path,i].evaluate(t) for i in range(4)]).normalized()
            q = basis @ rot @ basis.inverted()
            q.make_compatible(prev)
            bone.rotation_quaternion = q
            bone.keyframe_insert(data_path='rotation_quaternion',frame=f,group=dst)
            prev = q
    for fc in core.action_curves(rig):
        for key in fc.keyframe_points:
            key.handle_left_type = key.handle_right_type = 'AUTO_CLAMPED'
    rig.animation_data.action.name = 'Mixamo Idle — Quaternius pump operator'
    bpy.data.objects.remove(source,do_unlink=True)

def raincoat(body, coat, rig):
    """Tailor the waterproof outer layer to the weighted skin in bind pose."""
    pants = core.material('Navy rain trousers',(.031,.066,.085),.50)
    boots = core.material('Rubber boot leather',(.041,.030,.021),.32)
    skin = core.material('Operator complexion',(.49,.235,.135),.50)
    tape = core.material('Reflective jacket piping',(.87,.85,.59),.39)
    mats = [skin, coat, pants, boots, tape]
    body.data.materials.clear()
    for m in mats:
        body.data.materials.append(m)
    for poly in body.data.polygons:
        x,y,z = poly.center
        if z < .23:
            idx = 3
        elif z < .935:
            idx = 2
        elif z < 1.54 and abs(x) < .725:
            idx = 4 if 1.263 < z < 1.29 or .52 < abs(x) < .548 else 1
        else:
            idx = 0
        poly.material_index = idx
    offsets = [v.normal.copy() * (.025 if .935 < v.co.z < 1.54 and abs(v.co.x)<.725 else .012
               if v.co.z < .935 else 0) for v in body.data.vertices]
    for v, offset in zip(body.data.vertices,offsets):
        v.co += offset

    # Open-front storm hood, heavy folded hem, collar and centre-front zip.
    # Skin hood and trims to their supporting joints in the same bind space.
    def skin_to(ob, bone):
        ob.parent=rig
        group=ob.vertex_groups.new(name=bone)
        group.add(list(range(len(ob.data.vertices))),1,'REPLACE')
        mod=ob.modifiers.new('Follow operator','ARMATURE'); mod.object=rig
    verts=[]
    for z,rx,ry,cy in [(1.49,.125,.10,.035),(1.59,.153,.144,.031),
                        (1.70,.155,.151,.024),(1.80,.14,.15,.016),
                        (1.845,.115,.13,.021),(1.87,.036,.065,.024)]:
        for i in range(17):
            a=math.radians(-48+276*i/16)
            verts.append((rx*math.cos(a),cy+ry*math.sin(a),z))
    faces=[(j*17+i,j*17+i+1,(j+1)*17+i+1,(j+1)*17+i)
           for j in range(5) for i in range(16)]
    hood=core.mesh(scene,'Open storm hood',verts,faces,coat)
    skin_to(hood,'Head')
    hem=hood.modifiers.new('Sewn hood hem','SOLIDIFY'); hem.thickness=.009
    for poly in hood.data.polygons: poly.use_smooth=True
    # A short chest zip sits proud of the jacket, following the upper spine.
    zip_mesh=core.mesh(scene,'Raincoat chest zip',
        [(-.009,-.15,1.25),(.009,-.15,1.25),(.009,-.119,1.50),(-.009,-.119,1.50)],
        [(0,1,2,3)],pants)
    skin_to(zip_mesh,'spine_03')

def worker(pos,coat,lo,hi):
    person=at('Pump operator and discharge line',pos)
    path=next((ROOT/'assets/cc0/quaternius/UBC_Standard').rglob('Superhero_Male_FullBody.gltf'))
    # The Standard zip ships two normals under their glTF image names,
    # while the URI has an extra "_png". Resolve those stock names before
    # importing so the packed scene remains portable with no missing maps.
    import tempfile
    from urllib.parse import unquote
    doc=json.loads(path.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        for item in doc['images'] + doc['buffers']:
            source=path.parent/unquote(item['uri'])
            if not source.exists():
                source=path.parent/item['name']
            (Path(tmp)/source.name).symlink_to(source)
            item['uri']=source.name
        patched=Path(tmp)/path.name
        patched.write_text(json.dumps(doc))
        bpy.ops.import_scene.gltf(filepath=str(patched),import_pack_images=True)
    objects=list(bpy.context.selected_objects)
    rig=next(o for o in objects if o.type=='ARMATURE')
    body=next(o for o in objects if o.name.startswith('SuperHero_Male'))
    retarget_idle(rig,frame(lo),frame(hi))
    raincoat(body,coat,rig)
    rig.parent=person
    for sign,side in ((-1,'r'),(1,'l')):
        hand=empty('Wrist on discharge grip',(sign*.148,-.35,1.14+.04*sign),person)
        ik=rig.pose.bones['lowerarm_'+side].constraints.new('IK')
        ik.target=hand; ik.chain_count=2; ik.use_stretch=False
        # Curl the fingers around the hose, retaining their skin weights.
        for finger in ('index','middle','ring','pinky'):
            for joint in ('01','02','03'):
                bone=rig.pose.bones[f'{finger}_{joint}_{side}']
                bone.rotation_mode='XYZ'; bone.rotation_euler.z=sign*.54
    # The grips sit just past each IK wrist, under the finger pads.
    strand('Ribbed discharge hose',[(-1.45,-1.70,-1.1),(-.83,-.86,.13),
        (-.53,-.53,.94),(-.22,-.41,1.075),(.22,-.41,1.17),
        (.62,-.32,1.02),(.92,-.17,.21),(1.45,-.10,.045)],
        .042,teal,person)
    return person

def skimmer():
    # The grille remains visible through lightly tinted water. Its top edge
    # is 55 mm below the final mean waterline, including clearance for waves.
    x,y,z=-4.35,1.575,-.49
    land('Inset skimmer surround',(x,y,z),(.80,.08,.32),coping,.018)
    land('Shadow inside skimmer mouth',(x,y-.051,z),(.69,.026,.254),loam,.012)
    for i in range(7):
        land('Skimmer grille rib',(x-.27+.09*i,y-.073,z),(.013,.014,.248),rail)
    lid=rounded('Flush skimmer access lid',(x,2.04,.065),(.23,.23,.022),coping,stage)
    land('Lid lifting slot',(x,2.04,.087),(.10,.019,.006),loam)
    return lid

def construction():
    area_stage('Excavation'); surroundings()
    soil=ground_grid(); soil.location.x=-4.35
    # Flat center soil is displaced at the two bucket contact paths.
    land('Soil exposed below excavation',(-4.35,0,-2.48),(8,6,1.24),sand)
    land('Deep saturated formation',(-4.35,-2.93,-4.82),(8,.24,4.0),aquifer)
    land('Sand section face',(-4.35,-2.97,-.95),(8,.10,1.9),sand)
    land('Saturated sand',(-4.35,-3.04,-1.90),(8,.035,1.85),aquifer)
    land('Organic surface horizon',(-4.35,-3.04,-.09),(8,.13,.18),mulch)
    land('Turf edge',(-4.35,-3.05,.005),(8,.14,.045),grass)
    land('Section survey staff',(-5.47,-3.14,-.75),(.11,.055,2.15),coping,.008)
    for i in range(7):
        land('One-foot interval',(-5.47,-3.172,-.305*i),(.108,.012,.026),coral)
    # The wet band begins three feet below the lawn; irregular capillary
    # fingers feather the contact against the dry sand.
    for i in range(22):
        x=-8.23+i*.36
        raised=.06+.04*math.sin(i*2.61)
        rounded('Damp capillary fringe',(x,-3.066,-.985),(.24,.014,raised),aquifer,stage)
    process('remove/dig',soil,232,307,contact=(-2.15,0,0),length=4.3,width=1.3,depth=1.49,
            base_xy=(-2.76,1.34),spoil_xy=(-4.68,-1.76))
    # Dig supplies the exact rest-minus-current-depth mask. Expose the
    # sand stock map where the bucket has removed the turf.
    material=soil.data.materials[0]; tree=material.node_tree
    mix=next(n for n in tree.nodes if n.type=='MIX_RGB' and n.blend_type=='MULTIPLY')
    revealed=tree.nodes.new('ShaderNodeMixRGB')
    tree.links.new(mix.inputs[0].links[0].from_socket,revealed.inputs[0])
    tree.links.new(mix.inputs[1].links[0].from_socket,revealed.inputs[1])
    grain=tree.nodes.new('ShaderNodeTexImage')
    grain.image=bpy.data.images.get('coast_sand_01_diff_2k.jpg')
    grain.projection='BOX'; grain.projection_blend=.15
    tree.links.new(next(n for n in tree.nodes if n.type=='VECT_MATH').outputs['Vector'],grain.inputs[0])
    tree.links.new(grain.outputs[0],revealed.inputs[2])
    tree.links.new(revealed.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
    bounce=bpy.data.lights.new('Sand bank bounce','AREA')
    bounce.energy=320; bounce.shape='DISK'; bounce.size=4.0
    bounce.color=(1,.92,.80)
    fill=core.object_in(scene,'Excavation fill',bounce,stage)
    fill.location=(-2.38,1.72,2.50)
    fill.rotation_euler=Vector((-1.55,-1.44,-3.88)).to_track_quat('-Z','Y').to_euler()
    bed=at('Exposed sandy floor',(-3.91,.37,-1.393))
    process('flow/groundwater_seep',bed,307,375,size=(1.9,.81),rise=.18,water_material=seep_water)
    # The newly dug basin intersects the rising free surface. The water
    # starts below the floor so the pore stains lead the expanding shoreline.
    level(bed,307,375,-.14,.37,bottom=-.22,size=(4.40,2.18),wobble=.012,material=seep_water)
    area_stage('Wellpoint pit'); plots(); surroundings()
    land('Dry excavation bed',(-4.35,0,-1.73),(6.32,3.69,.12),sand)
    bed=at('Pit water',(-4.35,0,-1.67))
    level(bed,380,470,.47,.008,size=(6.28,3.58),material=silt)
    band(-4.35,380,470,-1.07,-1.56,0,.50)
    pump=at('Wellpoint pump at edge',(-4.35,2.09,.04))
    process('machine/pump',pump,380,538,mode='wellpoint',wells=((-2,0),(2,0)),reach=2.0)
    # The pump and drawdown continue on the same set during the first part of S07.
    stages.append(stage)
    process('build/shotcrete_coat',at('Shotcrete bed',(-4.35,0,-1.61)),457,532,
            size=(6.12,3.45,1.62),material=concrete)
    nozzle=next(o for o in stage.children_recursive if o.name.startswith('Moving shotcrete nozzle'))
    glove(nozzle,(.45,-.29,.57))
    shell_tests()

def storm():
    area_stage('Hurricane'); plots(); trees=surroundings()
    pool(-4.35,True,full=True)
    shell,_=pool(4.35,False)
    # S19 measures the deep rim relative to its original coping. A 3.8 degree final
    # pitch contributes .203 m at the near end. uplift.py settles at .38 * tilt.
    heave=lift(shell,1356,1442,.711,0,heave=.26)
    # The rectangular deep-end coping stays visible throughout the heave.
    # Couple its final pitch to the same eased uplift control; a large initial
    # rocking impulse would bury the long rigid lip before it cleared the soil.
    core.drive(shell,'rotation_euler',heave.progress,f'{math.radians(3.8076)}*p',1)
    front=shell_finish(shell,closed=False)
    process('fx/xray_fade',front,1442,1472,cap_material=shell_dirty)
    deck_damage(4.35,heave.progress); ladder(-4.35); sound_deck(-4.35)
    # Cover the section up to the low camera for the exterior pop. The
    # library fade opens that ground with the wall during the S20 x-ray.
    fore=land('Storm lawn in front of deck',(0,-10,-.15),(23,14,.26),grass)
    process('fx/xray_fade',fore,1442,1472,point=(0,6.99,0))
    flank=land('Unbroken east lawn',(13.0,.0,-.15),(8.8,7,.26),grass)
    process('fx/xray_fade',flank,1442,1472)
    joint=land('Deck transition',(4.35,-3.60,-.045),(7.38,.88,.09),pavers)
    process('fx/xray_fade',joint,1442,1472,point=(0,.43,0))
    # Illuminate the exposed section from below the exterior lawn. This
    # reveals the plugged valve and the arrow/slab contact in S18/S20/S21.
    light=bpy.data.lights.new('Section bounce','AREA')
    light.size=2.15; light.color=(.84,.92,1)
    for shot_index, watts in ((17,138),(18,95),(19,78),(20,60)):
        _, first, stop = shots[shot_index]
        for t in (first+3, stop-4):
            light.energy=watts
            light.keyframe_insert(data_path='energy',frame=t)
    bounce=core.object_in(scene,'Section bounce beneath deck',light,stage)
    bounce.location=(3.1,-4.1,-1.42)
    bounce.rotation_euler=Vector((1.25,2.20,.18)).to_track_quat('-Z','Y').to_euler()
    slab=land('Deck bearing against rim',(4.35,-2.82,-.11),(6.35,1.08,.30),pavers)
    process('break/crack',slab,1376,1442,contact=(-2.95,.48,.15),direction=(1,-.13),
            length=5.58,width=.093,depth=.13,branches=6)
    sky=process('weather/storm_sky',stage,1124,1198,sway_objects=trees,storm_image=image('approaching_storm'),sun=sun)
    extra_progress(sky,2159,2165,1,0)
    process('weather/rain',at('Rain on street',(-3.8,0,-.03)),1128,1442,size=(9,4),height=2.6,
            rate=20,onset_frames=frame(1178)-frame(1128))
    band(4.35,1148,1216,-1.10,-.28)
    worker((5.67,2.13,.02),coral,1216,1310)
    bed=at('Old pool sump',(4.35,0,-1.50))
    level(bed,1216,1310,1.45,.012,size=(5.88,3.31),material=water)
    process('machine/pump',at('Portable sump pump',(5.12,.37,-1.43)),1216,1310,lower=1.63,reach=1.72)
    process('flow/sand_clog',valve_fixture((4.35,-2.41,-1.58)),1316,1351,packed=True,section=True)
    face=land('Wet soil below lifted shell',(4.35,-1.89,-2.15),(6.4,.52,1.25),aquifer)
    process('fx/xray_fade',face,1442,1472,cap_material=aquifer)
    press=at('Uplift at slab underside',(4.35,-2.24,-.96))
    anchors=[(i*1.11,0,-.05*i,.92-.115*i) for i in range(-2,3)]
    force = core.material('Amber groundwater force',(.82,.24,.009),.49)
    shader = force.node_tree.nodes['Principled BSDF']
    shader.inputs['Emission Color'].default_value=(.82,.20,.003,1)
    shader.inputs['Emission Strength'].default_value=.28
    process('fx/pressure_arrows',press,1460,1530,anchors=anchors,material=force)
    process('fx/pressure_arrows',press,1530,1595,mode='merge')
    area_stage('Scale on lawn'); surroundings()
    land('Scale lawn',(0,-7,-.15),(70,34,.3),grass)
    beam=at('Illustrative balance',(-4.35,0,1.13))
    process('rigid/balance_beam',beam,1650,1700,start_degrees=13,end_degrees=0,arm=1.33,pan_size=(1.87,1.73))
    car=core.object_in(scene,'Source sedan',car_mesh)
    fleet=process('rigid/stack_drop',beam['jb_left_pan'],1612,1690,
                  count=40,grid=(2,4),car_size=(.84,.36,.31),drop_height=8.5,car=car)
    paints=[core.material('Automotive enamel',rgb,.23) for rgb in
            ((.83,.029,.018),(.018,.40,.68),(.96,.57,.023),(.76,.81,.72),(.06,.47,.26))]
    for i,vehicle in enumerate(fleet.debris):
        for slot in vehicle.material_slots:
            if slot.material and slot.material.name.startswith('LightBlue'):
                slot.link='OBJECT'; slot.material=paints[(i+i//8)%5]
    pan=beam['jb_right_pan']
    tank=core.material('Clear tank glazing',(.62,.90,.97),.09)
    tank.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.10
    for side in (-1,1):
        block('Tank end glass',(side*.78,0,.55),(.025,.92,1.10),tank,pan,.009)
        block('Tank side glass',(0,side*.46,.55),(1.58,.025,1.10),tank,pan,.009)
        block('Glass top edge',(0,side*.46,1.10),(1.60,.019,.025),rail,pan)
        for y in (-.46,.46):
            block('Tank corner seam',(side*.78,y,.55),(.019,.019,1.10),rail,pan)
    for k in range(1,8):
        block('Tank level graduation',(.64,-.484,.13*k),(.13,.009,.013),coping,pan)
    bpy.data.objects.remove(car,do_unlink=True)
    level(beam['jb_right_pan'],1708,1798,.97,.015,size=(1.52,.85),material=water)
    process('rigid/balance_beam',beam,1740,1798,start_degrees=0,end_degrees=-17)
    area_stage('Underwater buoyancy'); plots(); surroundings()
    pool(-4.35,False)
    # Open front reveals the submerged ball; rear water has a readable surface at z=-.07.
    land('Turquoise water section',(-4.35,1,-.79),(5.86,1.25,1.44),water)
    process('rigid/buoyancy_pop',at('Release at waterline',(-4.35,.03,-.07)),1810,1846,depth=.89,radius=.28)
    area_stage('Full pool under rain'); plots(); surroundings()
    shell_finish(pool(4.35,True,raised=True)[0]); deck_damage(4.35); ladder(-4.35)
    pool(-4.35,False)
    bed=at('Protected pool water',(-4.35,0,-1.50))
    level(bed,1974,2036,1.445,1.497,size=(5.88,3.3),material=clear_water,wobble=.011)
    process('fx/pressure_arrows',at('Opposing loads',(-4.35,-1.97,-1.64)),1859,1974,mode='balance')
    skimmer(); worker((-4.92,2.14,.036),jacket,1974,2041)
    impacts=at('Coping ripples',(-4.35,0,-.012))
    process('weather/rain',impacts,1859,2041,size=(6,3.3),onset=False,rate=22)
    # Macro framing magnifies the airborne streaks. Keep their impact timing
    # and water rings, and use a raindrop-sized profile in this setup.
    from mathutils import Matrix
    for mesh in {o.data for o in impacts.children_recursive if o.name.startswith('Rain streak')}:
        mesh.transform(Matrix.Scale(.22,4))
    area_stage('Skimmer tile line'); plots(); surroundings()
    shell_finish(pool(4.35,True,raised=True)[0]); deck_damage(4.35)
    pool(-4.35,False); ladder(-4.35); skimmer()
    worker((-4.92,2.14,.036),jacket,2041,2165)
    bed=at('Waterline on tile',(-4.35,0,-1.50))
    falling=level(bed,2050,2140,1.497,1.1922,size=(5.88,3.3),material=clear_water,wobble=.011)
    surface=at('Falling surface for impacts',(-4.22,1.17,-.003))
    core.drive(surface,'location',falling.progress,'-.003-.3048*p',2)
    # A curled storm leaf follows the true free surface, giving scale to the ripples.
    leaf=core.mesh(scene,'Drifting storm leaf',[(-.12,0,0),(-.045,-.043,.006),
         (.10,-.015,.009),(.14,0,.018),(.08,.022,.006),(-.04,.048,.009),(0,0,.019)],
         [(i,(i+1)%6,6) for i in range(6)],coral,surface)
    core.drive(leaf,'location',falling.progress,'.24-.38*p',0)
    core.drive(leaf,'location',falling.progress,'-.26+.16*p',1)
    core.drive(leaf,'rotation_euler',falling.progress,'.4+.4*p',2)
    land('Gauge strip on tile',(-4.70,1.581,-.18),(.068,.014,.47),coping,.002)
    for k in range(9):
        land('Two-inch graduation',(-4.70,1.570,.027-k*.0508),(.060 if k%2==0 else .034,.008,.008),teal)
    for z in (-.003,-.308): land('Tape witness',(-4.73,1.61,z),(.17,.025,.016),coral)
    process('machine/pump',at('Drain-down pump',(-2.39,.6,-1.45)),2046,2159,reach=1.45)
    process('weather/rain',surface,2046,2159,size=(2.50,.84),height=1.35,onset=False,rate=48)

def image(asset):
    path=ROOT/assets[asset]['files'][0]['path']
    return bpy.data.images.load(str(path),check_existing=True)

def lighting():
    world=bpy.data.worlds.new('Florida daylight')
    scene.world=world
    world.use_nodes=True
    tree=world.node_tree
    env=tree.nodes.new('ShaderNodeTexEnvironment'); env.image=image('kloofendal_48d_partly_cloudy_puresky')
    bg=tree.nodes.get('Background')
    # Preserve the cloudy HDRI highlights while enriching the blue sky.
    saturation=tree.nodes.new('ShaderNodeHueSaturation')
    saturation.inputs['Saturation'].default_value=1.65
    tree.links.new(env.outputs[0],saturation.inputs['Color'])
    tree.links.new(saturation.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.89
    cloud=tree.nodes.new('ShaderNodeValToRGB')
    cloud.color_ramp.elements[0].position=.17
    cloud.color_ramp.elements[0].color=(.045,.25,.90,1)
    cloud.color_ramp.elements[1].position=.69
    cloud.color_ramp.elements[1].color=(1.03,1.12,1.18,1)
    middle=cloud.color_ramp.elements.new(.40); middle.color=(.18,.43,.87,1)
    tree.links.new(env.outputs[0],cloud.inputs[0])
    sky=tree.nodes.new('ShaderNodeBackground')
    tree.links.new(cloud.outputs[0],sky.inputs['Color'])
    camera_ray=tree.nodes.new('ShaderNodeLightPath')
    mixed=tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(camera_ray.outputs['Is Camera Ray'],mixed.inputs[0])
    tree.links.new(bg.outputs[0],mixed.inputs[1]); tree.links.new(sky.outputs[0],mixed.inputs[2])
    tree.links.new(mixed.outputs[0],tree.nodes.get('World Output').inputs['Surface'])
    data=bpy.data.lights.new('Morning sun','SUN')
    data.energy=5; data.color=(1,.93,.82); data.angle=math.radians(2.8)
    obj=core.object_in(scene,'Morning sun',data)
    obj.rotation_euler=Vector((.55,.62,-.62)).to_track_quat('-Z','Y').to_euler()
    return obj

# Local camera target, horizontal field in metres, lens and unitless eye direction.
# Very close stakes use consistent lateral scale in each of the three paired shots.
def cameras():
    global camera
    data=bpy.data.cameras.new('35–50 mm camera')
    camera=core.object_in(scene,'Pool Pop camera',data); scene.camera=camera
    focus=empty('Camera subject')
    track=camera.constraints.new('TRACK_TO'); track.target=focus
    track.track_axis='TRACK_NEGATIVE_Z'; track.up_axis='UP_Y'
    data.sensor_fit='VERTICAL'; data.sensor_height=36; data.clip_start=.024; data.clip_end=95
    data.dof.use_dof=True; data.dof.focus_object=focus; data.dof.aperture_fstop=7.1
    # Coordinates of the actual proof marker. Identical scales, path and datum at S08/12/15.
    marker=(-7.06,-2.04,-1.34)
    # Sight along the damaged deck from its shallow-end corner. The far rim
    # clears the full pool, while the near rim clears the deep-end puddle.
    deck_eye=Vector((7.00,-2.87,1.96))
    deck_focus=Vector((2.22,-1.40,.68))
    close_eye=Vector((6.72,-2.55,1.92))
    close_focus=Vector((1.87,-1.33,.64))
    deck_width=(deck_eye-deck_focus).length*(36*9/16)/35
    specs=[
      (0,(-1.30,-.20,.48),5.36,35,(7.9,-4.7,.97)),
      (0,(2.0,-.55,.18),10.5,43,(.40,-1,.39)),
      (1,(-4.35,-2.85,-.78),5.0,40,(.18,-1,.34)),
      (1,(-4.63,.05,-.16),6.5,40,(.34,-1,.64)),
      (1,(-4.27,.03,-.47),3.41,38,(.80,.57,1.09)),
      (2,(-4.35,.42,-.72),6.8,40,(.5,-1,.6)),
      (3,(-4.35,.25,-.82),6.3,45,(.25,-1,.62)),
      (4,marker,1.05,40,(.12,-1,.26)),
      (4,(-6.88,-2.02,-1.40),.92,50,(.20,-1,.77)),
      (4,(-6.88,-2.02,-1.42),1.75,40,(.19,-1,.63)),
      (4,(-6.88,-2.05,-1.66),.67,50,(.14,-1,.30)),
      (4,marker,1.05,40,(.12,-1,.26)),
      (5,(-6.88,-2.03,-1.68),1.05,45,(.32,-1,.52)),
      (5,(-6.88,-2.02,-1.42),.95,45,(.16,-1,.66)),
      (5,marker,1.05,40,(.12,-1,.26)),
      (6,(0,0,.04),14.7,35,(.34,-1,.56)),
      (6,(4.43,.15,-.65),6.65,40,(.33,-1,.70)),
      (6,(4.35,-2.41,-1.60),.55,50,(.11,-1,.16)),
      (6,(4.06,-.66,.50),6.65,35,(.68,-1,.22)),
      (6,(4.35,-1.93,-1.18),5.35,40,(.16,-1,.045)),
      (6,(4.35,-2.06,-1.31),3.00,45,(.22,-1,.12)),
      (7,(-4.35,0,1.49),5.45,45,(.10,-1,.27)),
      (7,(-4.35,0,1.17),5.23,45,(.14,-1,.22)),
      (8,(-4.35,.03,-.14),1.73,35,(.25,-1,.12)),
      (9,(-3.15,-.82,-.50),8.6,40,(.44,-1,.40)),
      (9,(-4.78,1.66,.49),3.28,42,(.36,-1,.48)),
      (10,(-4.49,1.59,.27),2.37,45,(.37,-1,.40)),
      (0,(-1.26,-.17,.48),5.49,35,(7.9,-4.9,.95)),
      (0,(-1.30,-.20,.48),5.36,35,(7.9,-4.7,.97))]
    def mark(t,idx,fraction,pan=0):
        sid,pt,w,lens,angle=specs[idx]
        target=Vector(pt)+stages[sid].location
        # Keep both endpoints in motion, dolly relative to the centered mark.
        d=Vector(angle).normalized()*w*lens/(36*9/16)
        if idx==26:
            # Track along the hose to the skimmer. The lowering water uncovers
            # successive graduations throughout the move, even on a small screen.
            target+=Vector((-.30*(1-fraction),-.10*(1-fraction),.20-.35*fraction))
            camera.location=target+d*(1.30-.34*fraction)+Vector((pan*w,0,0))
        elif idx in (7,11,14):
            # Identical fixed-subject 40 mm proof dolly on all three tests.
            camera.location=target+d+Vector(((fraction-.5)*.60+pan*w,0,0))
        else:
            target.x+=(fraction-.5)*min(.6,.14*w)
            camera.location=target+d*(1.045-.09*fraction)+Vector((pan*w,0,0))
        focus.location=target+Vector((pan*w*.58,0,0))
        for o in (camera,focus): o.keyframe_insert(data_path='location',frame=t)
        data.lens=lens; data.keyframe_insert(data_path='lens',frame=t)
        # Layer the comparison dolly on the existing continuous move. Its two
        # zero anchors preserve the S02 push and S27 skimmer track exactly
        # between the settled S02 mark and the outgoing W10 whip.
        if idx in (0,27,28):
            travel=1-fraction if idx==27 else fraction
            if idx==28:
                _,start,stop=shots[idx]
                travel=(t-start+1)/(stop-start)
            truck=Vector((pan*deck_width,0,0))
            camera.delta_location=deck_eye.lerp(close_eye,travel)+truck-camera.location
            focus.delta_location=deck_focus.lerp(close_focus,travel)+.58*truck-focus.location
        elif (idx==1 and fraction==0) or (idx==26 and fraction==1):
            camera.delta_location=focus.delta_location=(0,0,0)
        else:
            return
        for o in (camera,focus): o.keyframe_insert(data_path='delta_location',frame=t)
    for i,(_,a,b) in enumerate(shots):
        jumped=i and specs[i][0]!=specs[i-1][0]
        entry=a if jumped or not i else a+min(18,(b-a)//4)
        if i==4:
            entry=a+7
        if i==18:
            # Complete the O2 transit on the shot boundary so the first S19
            # picture already shows the shell before uplift starts.
            entry=a
        exit=b-1
        if i==17:
            exit=plan['occluded'][1][0]+1
        if i+1<len(shots) and specs[i+1][0]!=specs[i][0]:
            mark(exit-5,i,.92); mark(exit,i,1,.45)
        else: mark(exit,i,1)
        if jumped:
            mark(a,i,0,-.06 if i==27 else -.45); entry=a+5
        mark(entry,i,.0)
    for owner in (data,camera,focus):
        for curve in core.action_curves(owner):
            for k in curve.keyframe_points:
                k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'

def illustration():
    import subprocess
    import tempfile

    tree=bpy.data.node_groups.new('Pool Pop annotations','CompositorNodeTree')
    scene.compositing_node_group=tree
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    nodes=tree.nodes
    background=nodes.new('CompositorNodeRLayers').outputs['Image']

    def plate(name, text, point, font_size, opacity, stroke=2):
        nonlocal background
        with tempfile.NamedTemporaryFile(suffix='.png') as tmp:
            subprocess.run([str(ROOT/'.venv/bin/python'), '-c', """
import sys
from PIL import Image, ImageDraw, ImageFont
path, text, x, y, size, stroke = sys.argv[1:]
im=Image.new('RGBA',(1080,1920))
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',int(size))
ImageDraw.Draw(im).text((int(x),int(y)),text,font=font,fill='white',
                        stroke_width=int(stroke),stroke_fill=(12,18,23,255))
im.save(path)
""",tmp.name,text,str(point[0]),str(point[1]),str(font_size),str(stroke)],check=True)
            image=bpy.data.images.load(tmp.name)
            image.name=name
            image.pack()
        source=nodes.new('CompositorNodeImage')
        source.image=image
        size=nodes.new('CompositorNodeScale')
        size.inputs['Type'].default_value='Render Size'
        tree.links.new(source.outputs['Image'],size.inputs['Image'])
        over=nodes.new('CompositorNodeAlphaOver')
        tree.links.new(background,over.inputs['Background'])
        tree.links.new(size.outputs[0],over.inputs['Foreground'])
        background=over.outputs[0]
        for f,value in opacity:
            over.inputs['Factor'].default_value=value
            over.inputs['Factor'].keyframe_insert(data_path='default_value',frame=f)

    plate('3D illustration overlay','3D illustration',(63,174),34,
          [(shots[0][1],1),(shots[1][2]-1,1),(shots[2][1],0),
           (shots[15][1]-1,0),(shots[15][1],1),(shots[-1][2]-1,1)])
    timing=json.loads((OUT/'voice/audio/timings.json').read_text())
    mechanism=next(b for b in timing['beats'] if b['id']=='L13')
    spoken=next(w['start'] for w in mechanism['words'] if w['word']=='80')
    cue=round(spoken*FPS)+shots[0][1]
    end=shots[20][2]-1
    scene['load_tag_frames']=[cue-7,cue,end-7,end]
    plate('Pressure load overlay','≈ 80 tons',(80,414),102,
          list(zip(scene['load_tag_frames'],(0,1,1,0))),stroke=9)
    tree.links.new(background,nodes.new('NodeGroupOutput').inputs['Image'])

def build():
    global hedge,seep_water,clear_water,jacket,mulch,rail,shell_dirty,pavers,scene,assets,palms,car_mesh,stages,registry,sun,grass,sand,loam,concrete,coping,tile,terracotta,plaster,fence,glass,water,coral,teal,silt,aquifer
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_EEVEE'; scene.eevee.taa_render_samples=48; scene.eevee.use_raytracing=True
    scene.view_settings.view_transform='AgX'; scene.render.use_motion_blur=True
    scene.view_settings.look='AgX - Medium High Contrast'
    # Ease into and out of each underground insert within its existing transit.
    for t,ev in ((shots[16][2]-6,0),(shots[17][1]+5,-.40),(shots[18][1]-5,-.40),
                 (shots[18][1],-.28),(shots[18][1]+12,0),(shots[19][1],0),
                 (shots[19][1]+16,-.78),(shots[20][1]-1,-.78),(shots[20][1]+9,-.68),
                 (shots[20][2]-6,-.68),(shots[21][1],0)):
        scene.view_settings.exposure=ev
        scene.view_settings.keyframe_insert(data_path='exposure',frame=t)
    scene.render.motion_blur_shutter=.35
    scene.render.fps=FPS; scene.frame_start=shots[0][1]; scene.frame_end=shots[-1][2]-1
    scene.render.resolution_x=1080; scene.render.resolution_y=1920; scene.render.resolution_percentage=100
    scene.cycles.use_denoising=True; scene.cycles.samples=48
    scene['cycles_ranges']=json.dumps(engine_ranges()); scene['shot_ranges']=json.dumps(shots)
    scene['range_convention']='30 fps; start inclusive, stop exclusive'
    registry=core.CutRegistry()
    for f in plan['cuts']: registry.declare_cut(f+1)
    for a,b in plan['whips']: registry.declare_whip(a+1,b+1)
    for a,b in plan['occluded']: registry.declare_occluder(a+1,b+1)
    cutlib.ASSET_ROOTS=(ROOT/'assets/polyhaven/library',*cutlib.ASSET_ROOTS)
    assets={a['id']:a for a in json.loads((ROOT/'pipeline/quality/library.json').read_text())['assets']}
    grass=tex('leafy_grass',(.095,.41,.023),1.15)
    sand=section_sand('Dry quartz sand', (.16,.087,.038), (.65,.46,.265))
    concrete=tex('concrete_floor_01',(.53,.54,.48),1.15)
    tile=tex('blue_floor_tiles_01',(.10,.43,.55),.73)
    plaster=tex('white_plaster_02',(.79,.72,.58),1.75)
    fence=tex('painted_plaster_wall',(.67,.52,.33),1.65)
    terracotta=tex('clay_roof_tiles_02',(.54,.17,.08),1.2)
    pavers=tex('grooved_concrete_driveway',(.60,.48,.34),1.22)
    shell_dirty=tex('excavated_soil_wall',(.46,.32,.19),1.25)
    hedge=tex('leafy_grass',(.065,.18,.041),1.08)
    mulch=tex('brown_mud_leaves_01',(.29,.13,.048),.60)
    rail=core.material('Brushed stainless steel',(.58,.68,.70),.24)
    rail.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.83
    mat=core.material
    coping=mat('Limestone bullnose',(.77,.75,.65),.52)
    glass=mat('Reflected blue glazing',(.115,.27,.34),.19); water=mat('Pool turquoise',(.026,.42,.50),.13)
    shader=water.node_tree.nodes['Principled BSDF']
    shader.inputs['Metallic'].default_value=.21; shader.inputs['Transmission Weight'].default_value=.55
    shader.inputs['IOR'].default_value=1.333
    clear_water=water.copy(); clear_water.name='Clear water at skimmer'
    bsdf=clear_water.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Alpha'].default_value=.43
    jacket=mat('Saffron polyurethane slicker',(.92,.43,.020),.33)
    coral=mat('Coral enamel',(.79,.20,.07)); teal=mat('Seaglass teal',(.035,.23,.23))
    loam=mulch; silt=mat('Water carrying silt',(.115,.081,.040),.15)
    seep_water=mat('Groundwater carrying fine sediment',(.16,.23,.20),.11)
    seep_water.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.333
    aquifer=section_sand('Waterlogged quartz sand', (.055,.065,.073), (.255,.231,.195), wet=True)
    palms=[model('Palm asset',p) for p in ('DsrrAYmucG','P0tgwyXBgr','nr1B5DbICA')]
    car_mesh=model('Quaternius sedan','unqqkULtRU')
    extents=[max(v.co[i] for v in car_mesh.vertices)-min(v.co[i] for v in car_mesh.vertices)
             for i in (0,1)]
    if extents[1]>extents[0]:
        car_mesh.transform(Matrix.Rotation(math.pi/2,4,'Z'))
    stages=[]; sun=lighting()
    area_stage('After the storm'); plots(); surroundings()
    pool(-4.35,True,full=True); shell_finish(pool(4.35,True,raised=True)[0])
    deck_damage(4.35); ladder(-4.35); sound_deck(-4.35); apron()
    # Aftermath of the same branching fissure in the first row of paving.
    for i in range(3):
        x=1.44+i*1.72
        strand('Open deck fracture',[(x,-2.62,.004),(x+.33,-2.73,.004),
               (x+.53,-2.69,.004),(x+.80,-2.91,.004),(x+1.06,-2.87,.004),
               (x+1.44,-3.05,.004)],.022,loam,stage)
    # A real counter-height serving surface supplies scale beside the raised deep end.
    land('Poolside cabinet',(1.40,1.92,.43),(.89,.55,.86),plaster,.025)
    land('Serving counter',(1.40,1.92,.889),(.97,.63,.051),coping,.022)
    # Drips off the raised rim land in a narrow puddle; surface rings on the full
    # pool catch the daylight. Keep the droplets local in the post-storm scene.
    wet=land('Puddle below exposed rim',(2.12,-1.98,.014),(1.30,.41,.022),silt,.065)
    for x,y,z,w,l in [(2.12,-1.98,.029,1.08,.28),(-4.35,.4,-.032,3.1,1.6)]:
        for a,b in [(0,153),(2165,2339)]:
            process('weather/rain',at('Residual roof and coping drips',(x,y,z)),a,b,size=(w,l),
                    height=.19,rate=4,onset=False,seed=43+a)
    # A faint, counter-height outline brackets the actual serving counter at closing.
    outline_mat=core.material('Morning counter outline',(.93,.72,.29))
    nodes=outline_mat.node_tree.nodes; links=outline_mat.node_tree.links
    mix=nodes.new('ShaderNodeMixShader')
    links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
    links.new(nodes['Principled BSDF'].outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],nodes['Material Output'].inputs['Surface'])
    fade=core.Progress(scene,'Counter comparison',frame(2171),frame(2260),registry)
    core.drive(mix.inputs[0],'default_value',fade.control,'.65*p')
    outline=cutlib.strand('Counter-height reference edge',[(.90,1.57,.02),(.90,1.57,.915),
                        (1.90,1.57,.915),(1.90,1.57,.02)],.016,outline_mat)
    outline.parent=stage
    construction(); storm(); cameras(); illustration()
    for name,a,b in shots: scene.timeline_markers.new(name,frame=a)
    registry.write(OUT/'gate-plan.json')
    scene.frame_set(scene.frame_start); bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    target=OUT/'pool_pop.blend'
    if '--save-to' in sys.argv: target=Path(sys.argv[sys.argv.index('--save-to')+1])
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)

if __name__=='__main__':
    build()
