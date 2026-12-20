# render_frames.py -- render a frame range of the master camera animation to PNG files (resumable)
import sys, os, argparse, time, glob
sys.path.insert(0, '/Users/yang/Downloads/清明上河图/src'); import bpy
from common import apply_scene_profile
raw=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap=argparse.ArgumentParser()
ap.add_argument('--blend',default='/Users/yang/Downloads/清明上河图/delivery/qingming_bianjing_master.blend')
ap.add_argument('--start',type=int,default=1); ap.add_argument('--end',type=int,default=1440)
ap.add_argument('--outdir',default='/Users/yang/Downloads/清明上河图/delivery/frames')
ap.add_argument('--width',type=int,default=3840); ap.add_argument('--height',type=int,default=2160)
ap.add_argument('--engine',default='BLENDER_EEVEE'); ap.add_argument('--samples',type=int,default=32)
ap.add_argument('--camera',default='CAM_Cinematic_Master'); ap.add_argument('--exposure',type=float,default=None)
ap.add_argument('--skip-existing',action='store_true')
a=ap.parse_args(raw); os.makedirs(a.outdir,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=a.blend); sc=bpy.context.scene
if a.camera: sc.camera=bpy.data.objects[a.camera]
# keep the scene's keyed per-shot exposure; only override if explicitly requested
apply_scene_profile(engine=a.engine, samples=a.samples, exposure=a.exposure)
sc.render.resolution_x=a.width; sc.render.resolution_y=a.height; sc.render.resolution_percentage=100
sc.render.fps=24; sc.render.fps_base=1.0
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.color_depth='8'; sc.render.image_settings.compression=20
sc.frame_start=a.start; sc.frame_end=a.end; sc.render.filepath=os.path.join(a.outdir,'frame_')
# optional chunked resumable loop by single frames; animation=True renders full range in one Blender call
t0=time.time()
if a.skip_existing:
    for f in range(a.start,a.end+1):
        out=os.path.join(a.outdir,'frame_%04d.png'%f)
        if os.path.isfile(out) and os.path.getsize(out)>1000: continue
        sc.frame_set(f); sc.render.filepath=out; bpy.ops.render.render(write_still=True); print('FRAME_DONE',f,round(time.time()-t0,2),flush=True)
else:
    bpy.ops.render.render(animation=True)
print('RANGE_DONE',a.start,a.end,round(time.time()-t0,2),flush=True)