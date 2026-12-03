"""Section through an aquifer. Well distances are measured in the horizontal plane."""
import math

from ..core import material, mesh
from ..process_geometry import morph, start


def build(scene,target,frame_start,frame_end,**params):
    width, thickness = params.get("size",(4,.48))
    bottom = params.get("bottom",-.95)
    src,dst = params.get("levels",(.66,.46))
    d0,d1 = params.get("depression",(0,1.05))
    wells = tuple(params.get("wells",((-.65,0),(.65,0))))
    radius = params.get("radius",.68)
    if min(width,thickness,radius)<=0 or min(d0,d1)<0:
        raise ValueError("Use positive section dimensions and nonnegative cone depths")
    p,root = start(scene,target,"flow/groundwater_level",frame_start,frame_end,params)
    mat = params.get("material") or material("Saturated aquifer",(.036,.33,.38),.32)
    line = material("Capillary fringe",(.26,.76,.74),.25)
    # Strip the soil along a vertical plane. Rings follow the true radial
    # distance to each well, including wells just behind the section.
    n = 100
    def profile(level,depth):
        pts = []
        for i in range(n+1):
            x = width*(i/n-.5)
            for y in (-thickness/2,thickness/2):
                influence = max((math.exp(-.5*((x-wx)**2+(y-wy)**2)/radius**2)
                                 for wx,wy in wells),default=0)
                z = level-depth*influence
                if z <= bottom+.03:
                    raise ValueError("The saturated band must remain above its bed")
                pts.extend([(x,y,bottom),(x,y,z-.023),(x,y,z)])
        return pts
    faces = []
    for i in range(n):
        k=i*6
        faces.extend(tuple(k+j for j in f) for f in
                     ((0,6,7,1),(1,7,8,2),(2,8,11,5),(5,11,10,4),(4,10,9,3),(3,9,6,0)))
    faces.extend([(0,1,2,5,4,3),tuple(6*n+j for j in (3,4,5,2,1,0))])
    obj = mesh(scene,"Groundwater section",profile(src,d0),faces,mat,root)
    obj.data.materials.append(line)
    for i in range(n):
        for j in (1,2,3):
            obj.data.polygons[6*i+j].material_index=1
    morph(obj,"Piezometric surface",profile(dst,d1),p.control,"p")
    return p.result()
