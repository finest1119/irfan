"""Run Blender on friction_drive.blend with --python check_handling.py to measure the actual skinned hand."""
import bpy
from mathutils import Vector
import math
scene=bpy.context.scene
hand=bpy.data.objects['Bar · articulated left hand and forearm']
old=bpy.data.objects['Removable smooth roller cartridge']
new=bpy.data.objects['Replacement rubber roller cartridge']
wheel=bpy.data.objects['Rear wheel']
roller=bpy.data.objects['Driven roller']
rig=hand.parent

def pose(local_seconds):
    f=1+round(local_seconds*8);scene.frame_set(f)
    return f

def pad_gaps(cartridge,sec):
    pose(sec)
    hand_mesh=hand.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv=cartridge.matrix_world.inverted()
    verified=[]
    print('PAD GAP mm at local',sec)
    for group in hand.vertex_groups:
        ids=[v.index for v in hand.data.vertices if any(g.group==group.index and g.weight>.5 for g in v.groups)]
        pts=[inv @ (hand.matrix_world @ hand_mesh.data.vertices[j].co) for j in ids]
        def surface(q,r,lo,hi):
            d=math.hypot(q.x,q.z)-r
            end=max(lo-q.y,q.y-hi)
            return math.hypot(max(0,d),max(0,end))+min(max(d,end),0)
        vals=[min(surface(q,.031,-.1845,-.0795),surface(q,.034,-.1925,-.1835)) for q in pts]
        near=min((abs(x) for x in vals),default=math.inf)
        depth=min(vals,default=math.inf)
        print(group.name,round(1000*near,2),round(1000*depth,2))
        assert depth>-.002,(group.name,depth)
        if near<.004:verified.append(group.name)
    assert len(verified)==5,(sec,verified)
    return (rig.matrix_world.translation-cartridge.matrix_world.translation).copy()
# Hand and cartridge translate together during extraction and transport and during insertion.
for cart,ts in ((old,[8.625,9.0,9.375,9.625]),(new,[11.0,11.25,11.75,12.5])):
    offsets=[pad_gaps(cart,t) for t in ts]
    assert max((p-offsets[0]).length for p in offsets)<.001
pose(7.125)
angle=(wheel.rotation_euler.y,roller.rotation_euler.y)
for f in range(59,118):
    scene.frame_set(f)
    assert abs(wheel.rotation_euler.y-angle[0])<.00001
    assert abs(roller.rotation_euler.y-angle[1])<.00001
# The locked before/after comparison windows are exactly 15 s apart.
def wheel_step(frame):
    scene.frame_set(frame-1);prev=wheel.rotation_euler.y
    scene.frame_set(frame);return wheel.rotation_euler.y-prev
for f in range(14,38):
    assert abs(wheel_step(f)-wheel_step(f+120))<.00001
pose(14.25)
eva=hand.evaluated_get(bpy.context.evaluated_depsgraph_get())
gap=min(((hand.matrix_world @ v.co)-roller.matrix_world.translation).length for v in eva.data.vertices)
print('Hand clearance from axle at release, metres',round(gap,4))
assert gap>.35
print('Verified pad contact, stationary exchange, coupled carrier trajectories and withdrawal')
