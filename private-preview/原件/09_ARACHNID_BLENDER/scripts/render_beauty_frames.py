import bpy, os, time
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='GPU'; s.cycles.samples=96; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=0.015; s.cycles.use_denoising=True
try: s.cycles.denoiser='OPENIMAGEDENOISE'
except Exception: pass
s.render.resolution_x=1920; s.render.resolution_y=1080; s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.color_depth='8'; s.render.image_settings.compression=30
s.view_settings.view_transform='AgX'; s.view_settings.exposure=-0.25
out_dir='/Users/yang/Downloads/blender测试/spider_run/renders'
frames=[48,96,144,180,204]
t0=time.time()
for f in frames:
    s.frame_set(f); bpy.context.view_layer.update()
    out=os.path.join(out_dir,'anim_beauty_f%04d.png'%f)
    s.render.filepath=out
    t=time.time(); bpy.ops.render.render(write_still=True); print('BEAUTY_FRAME',f,round(time.time()-t,2),out,os.path.getsize(out),flush=True)
print('BEAUTY_FRAMES_DONE',round(time.time()-t0,2))