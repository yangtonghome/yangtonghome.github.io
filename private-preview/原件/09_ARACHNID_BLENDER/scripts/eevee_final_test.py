import bpy,time
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
s.render.engine='BLENDER_EEVEE'; e=s.eevee; e.taa_render_samples=32
if hasattr(e,'use_raytracing'): e.use_raytracing=True
s.render.filepath='/Users/yang/Downloads/blender测试/spider_run/checks/eevee_final_evm25.png'
t=time.time(); bpy.ops.render.render(write_still=True); print('EEVEE',round(time.time()-t,2),'exp',s.view_settings.exposure)