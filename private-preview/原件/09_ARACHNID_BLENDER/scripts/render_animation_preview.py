import bpy, os, time
scene=bpy.context.scene
out_dir='/Users/yang/Downloads/blender测试/spider_run/renders/walk_frames'
os.makedirs(out_dir, exist_ok=True)
scene.render.engine='BLENDER_EEVEE'
e=scene.eevee
e.taa_render_samples=32
if hasattr(e,'use_raytracing'): e.use_raytracing=True
if hasattr(e,'use_shadows'): e.use_shadows=True
if hasattr(e,'shadow_ray_count'): e.shadow_ray_count=2
if hasattr(e,'shadow_step_count'): e.shadow_step_count=8
scene.render.resolution_x=960; scene.render.resolution_y=540; scene.render.resolution_percentage=100
scene.render.fps=24; scene.render.fps_base=1.0
scene.frame_start=0; scene.frame_end=240
scene.render.film_transparent=False
scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGB'; scene.render.image_settings.color_depth='8'; scene.render.image_settings.compression=25
scene.view_settings.exposure=-0.25
t0=time.time()
os.makedirs(out_dir,exist_ok=True)
for f in range(241):
    scene.frame_set(f); bpy.context.view_layer.update()
    scene.render.filepath=os.path.join(out_dir, 'frame_%04d.png'%f)
    bpy.ops.render.render(write_still=True)
    if f%12==0: print('PREVIEW_FRAME', f, round(time.time()-t0,1), flush=True)
print('PREVIEW_DONE', round(time.time()-t0,2), 'frames', len([x for x in os.listdir(out_dir) if x.endswith('.png')]), flush=True)