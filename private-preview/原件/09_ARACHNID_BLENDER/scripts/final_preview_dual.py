import bpy, time
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
s.render.filepath='/Users/yang/Downloads/blender测试/spider_run/checks/final_preview_cycles.png'
s.render.engine='CYCLES'; s.cycles.samples=40; s.cycles.use_adaptive_sampling=True; s.cycles.use_denoising=True
t=time.time(); bpy.ops.render.render(write_still=True); print('CYCLES',round(time.time()-t,2),'look',s.view_settings.look)
s.render.engine='BLENDER_EEVEE'; e=s.eevee; e.taa_render_samples=32
if hasattr(e,'use_raytracing'): e.use_raytracing=True
s.render.filepath='/Users/yang/Downloads/blender测试/spider_run/checks/final_preview_eevee.png'
t=time.time(); bpy.ops.render.render(write_still=True); print('EEVEE',round(time.time()-t,2))