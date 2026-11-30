"""Lightweight, self-contained cutaway motion study for the existing ED-01 pilot.

Run with Blender -b --factory-startup -t 2 -P build_picture.py -- --preview.
Only the small preview is rendered. All inputs come from the neighbouring Page pilot.
"""
from pathlib import Path
from math import cos, sin, pi, sqrt, exp
import random
import subprocess
import sys
import tempfile
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "out_v3" / "preview"
W, H, FPS = 270, 480, 12
rng = random.Random(127)
if "--preview" not in sys.argv:
    raise SystemExit("Use --preview for the small local review.")
scene = bpy.context.scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = .18
scene.cycles.max_bounces = 4
scene.render.threads_mode = "FIXED"
scene.render.threads = 2
scene.render.resolution_x, scene.render.resolution_y = W, H
scene.render.resolution_percentage = 100
scene.render.use_persistent_data = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 12
scene.view_settings.view_transform = "AgX"
scene.render.fps = FPS

def mat(name, base, secondary=None, rough=.62, metal=0, grain=0, bump=.04):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bs = nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*base,1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if secondary:
        coords = nodes.new('ShaderNodeTexCoord')
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = grain
        noise.inputs['Detail'].default_value = 3.5
        links.new(coords.outputs['Object'],noise.inputs['Vector'])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color=(*base,1)
        ramp.color_ramp.elements[1].color=(*secondary,1)
        links.new(noise.outputs['Fac'],ramp.inputs[0])
        links.new(ramp.outputs[0],bs.inputs['Base Color'])
        relief=nodes.new("ShaderNodeBump")
        relief.inputs["Distance"].default_value=.010
        relief.inputs["Strength"].default_value=bump
        links.new(noise.outputs['Fac'],relief.inputs["Height"])
        links.new(relief.outputs["Normal"],bs.inputs["Normal"])
    return m

wall=mat("Damp cast concrete",(.18,.20,.17),(.42,.42,.35),grain=29,bump=.29)
sawn=mat("Sawn stone and cement",(.10,.12,.11),(.52,.49,.4),grain=68,bump=.5)
clay=mat("Damp lateritic subsoil",(.078,.039,.024),(.26,.17,.097),grain=19,bump=.36)
soil=mat("Topsoil",(.045,.04,.025),(.13,.097,.056),grain=37,bump=.35)
rock=mat("Compacted roadbase",(.09,.10,.095),(.42,.39,.33),grain=83,bump=.4)
steel=mat("Weathered galvanised pipe",(.11,.15,.15),(.30,.36,.32),.35,.67,26,.17)
bolt=mat("Anchor bolts",(.30,.32,.28),None,.3,.79)
enamel=mat("Warm gauge enamel",(.83,.78,.63),None,.44,.12)
ink=mat("Gauge and identification enamel",(.018,.061,.065),None,.41,.15)
leafmat=mat("Leaf blade",(.13,.25,.045),(.43,.43,.105),.43,0,26,.16)
leafmat.node_tree.nodes.get("Principled BSDF").inputs["Subsurface Weight"].default_value=.14
water=mat("Water with visible sawn face",(.05,.26,.23),(.10,.38,.30),.16,.06,21,.05)
wb=water.node_tree.nodes.get("Principled BSDF")
wb.inputs["IOR"].default_value=1.333
wb.inputs["Transmission Weight"].default_value=.43
wb.inputs["Coat Weight"].default_value=.20
foam=mat("Aerated water",(.46,.69,.55),None,.34)
floor=mat("Studio slate",(.054,.091,.094),(.09,.148,.14),grain=3,bump=.04)

def cube(name,position,size,m,bevel=.012):
    bpy.ops.mesh.primitive_cube_add(size=1,location=position)
    o=bpy.context.object;o.name=name;o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(m)
    if bevel:
        mod=o.modifiers.new("Edge radius","BEVEL");mod.width=bevel;mod.segments=2
    return o

def tube(name,points,radius,m):
    cv=bpy.data.curves.new(name,"CURVE");cv.dimensions="3D"
    cv.resolution_u=2;cv.bevel_depth=radius;cv.bevel_resolution=2;cv.resolution_u=2
    sp=cv.splines.new("POLY");sp.points.add(len(points)-1)
    for pp,p in zip(sp.points,points): pp.co=(*p,1)
    o=bpy.data.objects.new(name,cv);scene.collection.objects.link(o);cv.materials.append(m)
    return o

def cylinder(name,point,r,depth,material,axis,verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=point)
    o=bpy.context.object;o.name=name;o.rotation_euler=Vector(axis).to_track_quat("Z","Y").to_euler()
    if material:o.data.materials.append(material)
    return o

def mesh(name,vs,faces,m):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],faces);me.update()
    o=bpy.data.objects.new(name,me);scene.collection.objects.link(o);me.materials.append(m);return o

def pipe(name,xa,xb,y,z,outer,inner):
    vs=[]
    for x,r in ((xa,outer),(xb,outer),(xb,inner),(xa,inner)):
        vs.extend((x,y+r*cos(2*pi*i/56),z+r*sin(2*pi*i/56)) for i in range(56))
    fs=[(a*56+i,a*56+(i+1)%56,((a+1)%4)*56+(i+1)%56,((a+1)%4)*56+i) for a in range(4) for i in range(56)]
    return mesh(name,vs,fs,steel)

def text(name,body,point,size,m):
    f=bpy.data.curves.new(name,"FONT");f.body=body;f.size=size;f.extrude=.001
    o=bpy.data.objects.new(name,f);scene.collection.objects.link(o);o.location=point;o.rotation_euler=(pi/2,0,0);f.materials.append(m);return o

# A swept cyclorama removes the hard horizon of a finite studio ground plane.
pts=[(-40,-1.39),(6,-1.39)]
for j in range(1,29):
    theta=(pi/2)*j/28
    pts.append((6+8*sin(theta), -1.39+8*(1-cos(theta))))
pts.append((14,36))
vs=[(x,y,z) for y,z in pts for x in (-60,60)]
backdrop=mesh("Continuous curved slate backdrop",vs,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(pts)-1)],floor)
for face in backdrop.data.polygons:face.use_smooth=True
cube("Cut lower stratum",(-.01,0,-.85),(7.13,2.88,1.05),clay)
# Exposed strata and individual rounded stones identify the cut plane.
for row in range(2):
    xs=[-3.53+i*7.04/20 for i in range(21)]
    z0=-1.04+row*.37
    line=[(x,-1.446,z0+.019*sin(2*x+row)+.010*cos(4*x)) for x in xs]
    tube("Seam in cut earth",line,.009,soil)
for j in range(38):
    x=rng.uniform(-3.46,3.45); z=rng.uniform(-1.30,-.36)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=(x,-1.441,z))
    stone=bpy.context.object;stone.name="Aggregate in cut soil"
    size=rng.uniform(.010,.037);stone.scale=(size*1.45,.004,size*.63);stone.data.materials.append(rock if j%3 else wall)
cube("Aggregate bedding",(-.45,0,-.255),(6.23,2.88,.13),rock)
cube("Basin slab",(-.46,0,-.095),(5.58,2.42,.2),sawn)
cube("Left wall",(-3.12,0,.78),(.24,2.42,1.76),wall)
# The inlet sill shares the outlet invert. The rear wall is constructed around its opening.
for xa,xb,lo,hi in ((-3,-2.52,0,1.65),(-1.16,2.20,0,1.65),(-2.52,-1.16,0,.35),(-2.52,-1.16,1.28,1.65)):
    cube("Inlet headwall",((xa+xb)/2,1.115,(lo+hi)/2),(xb-xa,.20,hi-lo),wall,.014)
cube("Inlet throat rear",(-1.84,1.61,.28),(1.54,1.08,.15),wall)
for x in [-2.60,-1.08]:cube("Intake cheeks",(x,1.57,.87),(.16,.97,1.20),wall)
cube("Recessed wet throat",(-1.84,1.151,.82),(1.35,.018,.93),mat("Shadowed damp channel",(.016,.029,.029),(.075,.088,.074),.38,grain=30),.008)
cube("Intake lintel",(-1.84,1.60,1.42),(1.68,1.05,.28),sawn)
# Cross-drilled outlet and bolted flanges, like the pilot construction.
right=cube("Outlet wall",(2.32,0,.78),(.24,2.42,1.76),wall,0)
bit=cylinder("Bore",(2.32,-.42,.55),.218,.54,None,(1,0,0))
mod=right.modifiers.new("Core hole","BOOLEAN");mod.operation="DIFFERENCE";mod.object=bit
bpy.context.view_layer.objects.active=right;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(bit,do_unlink=True)
mod=right.modifiers.new("Edge radius","BEVEL");mod.width=.012;mod.segments=2
pipe("Open steel outlet",2.15,3.20,-.42,.55,.21,.185)
for x in [2.185,2.46]:
    pipe("Flange joint",x-.019,x+.019,-.42,.55,.282,.206)
    for i in range(8):
        ang=2*pi*(i+.5)/8
        cylinder("Flange nut",(x+.023,-.42+.244*cos(ang),.55+.244*sin(ang)),.018,.022,bolt,(1,0,0),6)
pipe("Seam bead",3.115,3.148,-.42,.55,.220,.207)
cube("Receiving channel bed",(4.55,-.44,-.13),(4.21,.94,.15),wall)
cube("Receiving channel far bank",(4.55,.05,.09),(4.21,.10,.57),wall)
cube("Soil on rear bank",(0,1.41,.14),(5.14,.17,.19),soil)
# Miniature terrace row returns the cutaway to the same housing catchment as the
# source pilot. Its visible downpipe leads to the rear culvert at human scale.
plaster=mat("Weathered terrace limewash",(.43,.40,.31),(.77,.71,.55),grain=13,bump=.18)
tile=mat("Clay roof tile",(.29,.095,.043),(.55,.255,.115),grain=27,bump=.32)
window=mat("Dark window glazing",(.041,.074,.073),None,.19,.34)
trim=mat("Painted window trim",(.40,.46,.39),None,.55)
timber=mat("Timber doors",(.16,.092,.049),(.32,.18,.091),grain=31,bump=.13)
verge=mat("Roadside grass",(.098,.13,.040),(.24,.30,.094),grain=42,bump=.3)
cube("Uncut ground behind the rear headwall",(-.36,2.25,.10),(5.73,2.17,2.88),clay)
cube("Grass and paving backing",(-.36,2.21,1.52),(5.75,2.24,.10),verge)
cube("Porch paving",(-.35,2.16,1.596),(5.62,1.44,.11),sawn)
for idx,x in enumerate((-2.16,-.35,1.46)):
    y=2.56;front=y-.51
    cube("Terraced house", (x,y,2.13),(1.79,1.02,.97),plaster)
    for xw in (x-.44,x+.42):
        cube("Window frame",(xw,front-.017,2.19),(.54,.037,.57),trim)
        cube("Recessed glazing",(xw,front-.038,2.19),(.47,.014,.50),window)
        for dx in (-.086,.086):cube("Window mullion",(xw+dx,front-.054,2.19),(.014,.012,.48),trim,.001)
        cube("Window cross rail",(xw,front-.057,2.19),(.47,.010,.014),trim,.002)
    cube("Front door",(x+.005,front-.018,2.05),(.27,.036,.79),timber)
    vs=[(xx,yy,zz) for xx in (x-.9,x+.9) for yy,zz in ((y-.70,2.61),(y,3.07),(y+.70,2.61),(y,2.96))]
    mesh("Two-pitch clay roof",vs,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(3,2,1,0),(4,5,6,7)],tile)
    for j in range(17):
        xx=x-.865+j*.107
        tube("Roof tile ribs",[(xx,y-.7,2.62),(xx,y,3.079),(xx,y+.70,2.62)],.010,tile)
    tube("Ridge cap",[(x-.92,y,3.08),(x+.92,y,3.08)],.042,tile)
    tube("Rain gutter",[(x-.9,y-.70,2.59),(x+.9,y-.70,2.59)],.038,steel)
    tube("Downpipe",[(x-.76,y-.69,2.585),(x-.76,front-.04,2.51),(x-.76,front-.04,1.68),(x-.76,front-.15,1.64)],.028,steel)
# The gauge's major and minor marks are anchored to a single datum in every frame.
# Wet concrete records the highest waterline reached so far, just behind the ruler.
wet=mat("Concrete darkened by pond water",(.072,.092,.082),(.20,.22,.18),.42,grain=29,bump=.22)
wet_wall=cube("Wet band on back wall",(.52,1.010,.5),(3.30,.008,1),wet,.001)
cube("Enamel depth gauge",(.40,.980,.86),(.48,.045,1.50),enamel,.012)
for i in range(3,32):
    major=i%4==0
    length=.18 if major else .092 if i%2==0 else .055
    cube("Enamel scale division",(.174+length/2,.951,i*.05),(length,.007,.016 if major else .010),ink,.002)
    if major:text("Gauge depth",f"{i*.05:.1f}",(.378,.945,i*.05-.037),.117,ink)
for z in [.145,1.57]:cylinder("Gauge screw",(.41,.946,z),.014,.009,bolt,(0,1,0),12)
cube("Gauge title",(.40,.982,1.73),(.94,.050,.19),ink)
text("Gauge title lettering","ARAS AIR (m)",(-.013,.950,1.693),.129,enamel)
# Retain detail and scale at the exposed foreground edge.
for x in (-3.18,-3.08,2.27,2.38):
    for i in range(6):cylinder("Mesh bar cut end",(x,-1.216,.12+.281*i),.014,.008,steel,(0,1,0),12)
for i in range(15):cylinder("Slab reinforcement",(-3.06+i*.37,-1.216,-.107),.016,.01,steel,(0,1,0),12)

# Watertight basin mesh with an exposed sawn front face. The top responds to the inflow.
nx,ny=41,23
grid=[(-2.995+i*5.185/(nx-1),-1.201+j*2.20/(ny-1)) for j in range(ny) for i in range(nx)]
vs=[(x,y,.52) for x,y in grid]+[(x,y,.016) for x,y in grid]
N=nx*ny
faces=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
rim=list(range(nx))+[j*nx+nx-1 for j in range(1,ny)]+list(range(N-2,N-nx-1,-1))+[j*nx for j in range(ny-2,0,-1)]
for a,b in zip(rim,rim[1:]+rim[:1]):faces.append((b,a,a+N,b+N))
faces.append(tuple(reversed([q+N for q in rim])))
basin=mesh("Reservoir",vs,faces,water)
for f in basin.data.polygons[:(nx-1)*(ny-1)]:f.use_smooth=True
leaf=mesh("Floating leaf",[(0,-.02,.012),(.115,.02,.019),(.26,.012,.029),(.315,0,.010),(.20,-.064,.002),(.073,-.048,.002)],[(0,1,2,3,4,5)],leafmat)
midrib=tube("Leaf vein",[(0,-.02,.015),(.13,-.017,.021),(.31,.003,.015)],.004,enamel);midrib.parent=leaf
# A broad current emerges from the throat and fans out into the narrower pool.
rows,cols=13,9
flow=mesh("Water entering basin",[(0,0,0)]*(rows*cols),
    [(j*cols+i,j*cols+i+1,(j+1)*cols+i+1,(j+1)*cols+i) for j in range(rows-1) for i in range(cols-1)],water)
for face in flow.data.polygons:face.use_smooth=True
# Short, broken foam streaks travel from inside the culvert into the pool.
threads=[]
for i in range(26):
    points=[(0,0,0),(.006,.031,.003),(.002,.069,0)]
    o=tube("Runoff foam fleck",points,rng.uniform(.007,.015),foam)
    threads.append((o,rng.uniform(-.45,.45),rng.random(),rng.uniform(.58,.90)))
# Small bow waves spread across the receiving pool, downstream of the entering sheet.
bow_waves=[]
for phase,dx in ((0,-.15),(.44,.09),(.76,-.03)):
    points=[]
    for j in range(25):
        a=pi*(.13+.73*j/24)
        points.append((.50*cos(a),-.33*sin(a),.003*sin(2*a)))
    bow_waves.append((tube("Ripple from entering stream",points,.009,foam),phase,dx))
jet=mesh("Free jet after outlet",[(0,0,0) for _ in range(22*8)],[(i*8+k,i*8+(k+1)%8,(i+1)*8+(k+1)%8,(i+1)*8+k) for i in range(21) for k in range(8)],water)
for f in jet.data.polygons:f.use_smooth=True
cube("Receiving water",(4.55,-.42,-.036),(4.19,.85,.032),water)
rings=[]
for phase in (0,.50):
    points=[(.23*cos(pi*(.04+j*.95/32)),.23*sin(pi*(.04+j*.95/32)),0) for j in range(33)]
    rings.append((tube("Ripples at the pipe discharge",points,.006,foam),phase))

def orient(o,aim):o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,pos,aim,size,power,colour):
    ld=bpy.data.lights.new(name,"AREA");ld.energy=power;ld.shape="DISK";ld.size=size;ld.color=colour
    ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos;orient(ob,aim)
area("Tropical sky softbox",(-3,-5,8),(0,0,.5),6.8,1200,(1,.92,.77))
area("Cool fill",(4,-1,5),(.5,.3,.6),5,620,(.68,.86,1))
area("Raking edge light",(-2,4,5),(0,0,.4),3,780,(1,.83,.65))
scene.world.color=(.21,.28,.30)
camdata=bpy.data.cameras.new("42 mm cutaway camera");camdata.lens=43
cam=bpy.data.objects.new("Camera",camdata);scene.collection.objects.link(cam);scene.camera=cam
camdata.dof.use_dof=True;camdata.dof.aperture_fstop=7.1
focus=bpy.data.objects.new("Focus point",None);scene.collection.objects.link(focus);camdata.dof.focus_object=focus

def smooth(x):x=min(1,max(0,x));return x*x*(3-2*x)
def animate(t):
    # The cutaway starts at Reel second 14. Storage peaks near second 28,
    # then drains over twelve seconds while the head at the outlet stays positive.
    fill=smooth((t-4.6)/9.25)
    recession=max(0,t-14.05)
    drawdown=1-exp(-recession/8.2)
    level=.455+.77*fill-.72*drawdown
    incoming=(1-smooth((t-13.65)/2.8))
    turbulence=.20+.80*incoming
    wet_height=.455+.77*fill
    wet_wall.scale.z=wet_height
    wet_wall.location.z=wet_height/2
    for i,(x,y) in enumerate(grid):
        d=sqrt((x+1.82)**2+(y-.96)**2)
        z=level+(.026*sin(13*d-4*t)*exp(-d*1.2)+.009*sin(7*y+2*x-1.75*t))*turbulence
        basin.data.vertices[i].co.z=z
    progress=smooth((t-.8)/23.0)
    leaf.location=(-1.83+3.71*progress,.70-1.12*progress+.05*sin(.9*t),level+.020)
    leaf.rotation_euler.z=-.43+.24*sin(.58*t)
    def inflow_point(along,side):
        # Fade the current into the pool at its downstream edge.
        fall=1-smooth((along-.16)/.78)
        x=-1.84+side*(1+.16*along)+.018*sin(17*along-3*t)*along
        y=1.19-(1.42-.43*abs(side)+.035*cos(12*side))*along
        head=min(.53,max(.03,1.248-level))
        edge=max(0,1-(abs(side)/.645)**8)
        z=level+incoming*head*fall*(1-.11*(1-edge))
        z+=incoming*(.025*sin(24*along+6*side-5*t)+.013*cos(16*side-2*t))*fall
        return x,y,z
    for j in range(rows):
        for i in range(cols):
            flow.data.vertices[j*cols+i].co=inflow_point(j/(rows-1),(i/(cols-1)-.5)*1.25)
    for fleck,side,phase,speed in threads:
        along=(t*speed+phase)%1
        x,y,z=inflow_point(along,side)
        fleck.location=(x,y,z+.009)
        size=incoming*smooth(along/.12)*(1-smooth((along-.75)/.25))
        fleck.scale=(size,size,size)
    for crest,phase,dx in bow_waves:
        u=(t*.62+phase)%1
        crest.location=(-1.84+dx,.17-.20*u,level+.008)
        breadth=.18+.96*u
        visibility=incoming*sin(pi*u)
        crest.scale=(breadth,breadth,max(.001,visibility))
        # At the end of each ripple the crest slips under the pool surface.
        crest.location.z-=.038*(1-visibility)
    jetSpeed=.69*sqrt(2*9.81*max(.025,level-.39))
    h=.039+.076*min(1,max(0,(level-.455)/.77));flight=sqrt(2*(.37+h+.020)/9.81)
    for j in range(22):
        ztime=flight*j/21;zz=.37+h-.5*9.81*ztime*ztime
        w=sqrt(max(.001,.185**2-(.185-min(.18,h))**2))*.91
        for k in range(8):
            ang=2*pi*k/8
            scale=(1-.36*j/21)*(1+.04*sin(31*ztime-4*t))
            jet.data.vertices[j*8+k].co=(3.14+jetSpeed*ztime,-.42+w*cos(ang)*scale,zz+h*.90*sin(ang)*scale)
    for ring,phase in rings:
        u=(t*.87+phase)%1
        ring.location=(3.14+jetSpeed*flight+.03+.08*u,-.42,-.015)
        ring.scale=(.23+.75*u,.18+.67*u,max(.005,sin(pi*u)))
    # Cut directly between viewpoints; the ruler stays locked while the water rises and falls.
    if t<3.5:
        aim=Vector((-1.79,.70,.97));offset=(.82,-3.90,1.55)
    elif t<6:
        aim=Vector((2.74,-.35,.63));offset=(1.74,-5.25,1.52)
    elif t<20.5:
        aim=Vector((.38,.98,.94));offset=(.36,-3.65,.91)
    else:
        aim=Vector((3.11,-.41,.48));offset=(1.73,-4.02,1.15)
    cam.location=aim+Vector(offset)
    orient(cam,aim);focus.location=aim

def ff(args):
    subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-threads","2","-filter_threads","2","-filter_complex_threads","2","-y",*map(str,args)],check=True)

enc=["-an","-c:v","libx264","-preset","veryfast","-crf","17","-threads","2","-pix_fmt","yuv420p","-r",str(FPS)]
def render_picture(work):
    path=work/"mechanism";path.mkdir()
    # Six real samples per second at review size. Repeat each sample twice to
    # preserve hard cuts, travelling foam and small printed graduations.
    for i in range(159):
        animate(i/6);scene.render.filepath=str(path/f"{i:03d}.png");bpy.ops.render.render(write_still=True)
    ff(["-framerate","6","-i",path/"%03d.png","-vf","fps=12","-frames:v",318,*enc,work/"mechanism.mp4"])
    def still(i,source,sec,z0,z1,xf=.5,yf=.5,extra=""):
        frames=round(FPS*sec)
        filt=f"scale=540:960,zoompan=z='{z0}+({z1}-{z0})*(1-cos(PI*on/{frames}))/2':x='(iw-iw/zoom)*{xf}':y='(ih-ih/zoom)*{yf}':d={frames}:s={W}x{H}:fps={FPS}"+extra
        ff(["-i",PILOT/source,"-vf",filt,"-frames:v",frames,*enc,work/f"{i}.mp4"])
    def movie(i,start,sec):
        ff(["-ss",str(start),"-i",PILOT/"hook_6s.mp4","-t",str(sec),"-vf","fps=12,scale=270:480:flags=lanczos",*enc,work/f"{i}.mp4"])
    movie(0,0,3.5)
    still(1,"beat4_outflow.png",2,1.20,1.10,.80,.58)
    # Tilt the wide render toward the roof, then descend with the pilot drain shot.
    still(2,"beat2_inflow.png",4.5,1.62,1.39,.52,.035)
    movie(3,3,3)
    still(4,"beat2_inflow.png",1,1.03,1.09,.55,.56)
    # Return to the pilot's downstream view for the closing narration.
    still(7,"beat4_outflow.png",2.75,1.14,1.27,.78,.55)
    still(8,"beat4_outflow.png",2.75,1.56,1.67,.87,.60)
    seq=[work/f"{i}.mp4" for i in range(5)]+[work/"mechanism.mp4"]+[work/f"{i}.mp4" for i in (7,8)]
    playlist=work/"list.txt";playlist.write_text("".join("file '"+str(f)+"'\n" for f in seq))
    ff(["-f","concat","-safe","0","-i",playlist,"-c","copy","-movflags","+faststart",work/"base.mp4"])
    # Keep Python bytecode out of the review package.
    import runpy
    runpy.run_path(str(HERE/"water_accents.py"))["finish"](work/"base.mp4",HERE/"picture.mp4")
def save_editable():
    """Bake the scripted water surfaces into absolute shape keys for the editable insert."""
    animated_meshes=(basin,flow,jet)
    animate(0)
    for ob in animated_meshes:
        ob.shape_key_add(name="Basis")
        ob.data.shape_keys.use_relative=False
    for i in range(159):
        f=1+2*i
        animate(i/6)
        for ob in animated_meshes:
            coords=[tuple(v.co) for v in ob.data.vertices]
            shape=ob.shape_key_add(name=f"Hydraulic state {i:02}",from_mix=False)
            for pt,xyz in zip(shape.data,coords):pt.co=xyz
            shape.interpolation="KEY_LINEAR"
            keys=ob.data.shape_keys;keys.eval_time=shape.frame
            keys.keyframe_insert(data_path="eval_time",frame=f)
        for ob in [wet_wall,*[entry[0] for entry in threads],*[entry[0] for entry in rings],*[entry[0] for entry in bow_waves]]:
            ob.keyframe_insert(data_path="location",frame=f)
            ob.keyframe_insert(data_path="scale",frame=f)
        for ob,prop in ((cam,"location"),(cam,"rotation_euler"),(focus,"location"),(leaf,"location"),(leaf,"rotation_euler")):
            ob.keyframe_insert(data_path=prop,frame=f)
    # Keep camera cuts and foam respawns exact in the editable scene as well.
    for obj in [cam,focus,*[entry[0] for entry in threads],*[entry[0] for entry in rings],*[entry[0] for entry in bow_waves]]:
        action=obj.animation_data.action
        for layer in action.layers:
            for strip in layer.strips:
                for channelbag in strip.channelbags:
                    for curve in channelbag.fcurves:
                        for point in curve.keyframe_points:
                            point.interpolation="CONSTANT"
    scene.frame_start=1;scene.frame_end=318;scene.frame_set(1)
    scene.render.filepath="//render-preview/"
    # Open directly in camera view without a UI script or external asset dependency.
    for screen in bpy.data.screens:
        for area_ in screen.areas:
            if area_.type=="VIEW_3D":area_.spaces.active.region_3d.view_perspective="CAMERA"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"keratan-kolam.blend"),compress=True)

if __name__=="__main__":
    if "--scene-only" in sys.argv:
        save_editable()
        sys.exit(0)
    with tempfile.TemporaryDirectory(prefix=".build-",dir=HERE) as td:
        render_picture(Path(td))
    save_editable()
