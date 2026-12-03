"""Sand carried upward into the underside of a relief valve lodges against its grate."""
import bmesh
import math
from random import Random

from ..core import drive, ease_in_out, material, stagger
from ..process_geometry import blob, start, tube
from .valve_flap import hardware


def build(scene,target,frame_start,frame_end,**params):
    packed=params.get("packed",False)
    prog,root=start(scene,target,"flow/sand_clog",frame_start,frame_end,params)
    p=prog.control
    body,hinge=hardware(scene,root)
    if params.get("section",False):
        # Open only the front of the fixed insert. Keep the actual flap,
        # hinge and grate intact so the resisted lift can be seen in profile.
        for part in body.children:
            if part.type != 'MESH':
                continue
            bm=bmesh.new()
            bm.from_mesh(part.data)
            cut=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],
                                       plane_co=(0,-.14,0),plane_no=(0,1,0),
                                       dist=.00001,clear_inner=True)
            edges=[e for e in cut["geom_cut"] if isinstance(e,bmesh.types.BMEdge)]
            bmesh.ops.triangle_fill(bm,edges=edges,use_beauty=True)
            bm.to_mesh(part.data)
            bm.free()
    steel=material("Strainer steel",(.13,.19,.19),.4)
    for j in range(-3,4):
        x=j*.095
        reach=math.sqrt(.39**2-x*x)
        tube(scene,"Grate bar",[(x,-reach,-.12),(x,reach,-.12)],.019,steel,body)
    shades=[material("Silica grain",rgb) for rgb in ((.73,.48,.20),(.51,.29,.10),(.80,.62,.34))]
    rng=Random(742)
    debris=[]
    # Pack the upstream face from back to front. Each grain has the same
    # identity on its approach, against a bar, and in the final packed bed.
    for j in range(8):
        y=.30-j*.084
        for i in range(-4,5):
            x=i*.082+(j%2)*.025
            if x*x+y*y>.35**2:
                continue
            x+=rng.uniform(-.011,.011)
            land=-.166+rng.uniform(-.009,.009)
            grain=blob(scene,"Lodged filter grain",shades[rng.randrange(3)],root,
                       (x,y,land),(.053,.049,.044),rng.random()*6)
            if not packed:
                onset=.052*j+rng.uniform(0,.045)
                q=ease_in_out(stagger("p",onset,.30))
                depth=.68+rng.uniform(.015,.12)
                drive(grain,"location",p,f"{land}-{depth}*(1-({q}))",2)
                drive(grain,"location",p,f"{x}+{x*.80:.4f}*(1-({q}))",0)
            debris.append(grain)
    # Pressure tests the closed flap only after the last grain has lodged.
    # A first short lift and a smaller rebound both meet the same hard stop.
    attempt=stagger("p",0 if packed else .72,1 if packed else .28)
    amplitude=.055 if packed else .145
    drive(hinge,"rotation_euler",p,
          f"-{amplitude}*sin(2*pi*({attempt}))**2*(1-({attempt}))",0)
    return prog.result(debris)
