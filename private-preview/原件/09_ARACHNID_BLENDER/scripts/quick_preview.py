import bpy, sys, time, os
scene=bpy.context.scene
scene.frame_set(0); bpy.context.view_layer.update()
out='/Users/yang/Downloads/blender测试/spider_run/checks/hero_v4.png'
scene.render.engine='CYCLES'; scene.cycles.samples=32; scene.cycles.use_adaptive_sampling=True; scene.cycles.use_denoising=True
scene.render.resolution_x=960; scene.render.resolution_y=540; scene.render.resolution_percentage=100
scene.render.filepath=out; scene.render.image_settings.file_format='PNG'
t=time.time(); bpy.ops.render.render(write_still=True); print('RENDERED',time.time()-t,'LOOK',scene.view_settings.look,'EXP',scene.view_settings.exposure)