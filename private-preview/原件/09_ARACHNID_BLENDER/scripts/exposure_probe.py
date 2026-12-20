import bpy, time
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update(); s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
s.render.engine='CYCLES'; s.cycles.samples=40
for exp in [-0.25,-0.40]:
    s.view_settings.exposure=exp
    s.render.filepath=f'/Users/yang/Downloads/blender测试/spider_run/checks/cycles_ev_{int(exp*100)}.png'
    t=time.time(); bpy.ops.render.render(write_still=True); print('done',exp,round(time.time()-t,2))