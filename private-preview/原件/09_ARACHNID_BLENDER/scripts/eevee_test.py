import bpy, time, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'
print('ENGINE',s.render.engine)
e=s.eevee
print('EEVEE_ATTRS',[a for a in dir(e) if any(k in a.lower() for k in ['taa','sample','ray','shadow','gtao','bloom','volum','resolution','noise','nanite','global'])][:80])
for a in ['taa_render_samples','use_raytracing','use_gtao','use_shadows','use_shadow_jitter_viewport','shadow_ray_count','shadow_step_count','use_volumetric_shadows','use_fast_gi','use_hq_subsurface','use_bloom','ray_tracing_options']:
    if hasattr(e,a): print(' ',a,getattr(e,a))
for a in ['use_raytracing','taa_render_samples','use_taa_reprojection']:
    if hasattr(e,a):
        try: setattr(e,a,32 if 'samples' in a else (True if 'use_' in a else getattr(e,a)))
        except Exception as ex: print('set fail',a,ex)
if hasattr(e,'taa_render_samples'): e.taa_render_samples=32
if hasattr(e,'use_raytracing'): e.use_raytracing=True
if hasattr(e,'use_gtao'): e.use_gtao=True
if hasattr(e,'use_shadows'): e.use_shadows=True
s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
for f in [0,144]:
    s.frame_set(f); bpy.context.view_layer.update()
    out=f'/Users/yang/Downloads/blender测试/spider_run/checks/eevee_f{f}.png'
    s.render.filepath=out; s.render.image_settings.file_format='PNG'
    t=time.time(); bpy.ops.render.render(write_still=True); print('RENDERED',out,round(time.time()-t,2))