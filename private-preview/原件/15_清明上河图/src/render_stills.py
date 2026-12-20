# render_stills.py -- render any frame or reference camera from the master blend
import sys, os, argparse, time
sys.path.insert(0, '/Users/yang/Downloads/清明上河图/src'); import bpy
from common import apply_scene_profile
raw=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap=argparse.ArgumentParser()
ap.add_argument('--blend',default='/Users/yang/Downloads/清明上河图/delivery/qingming_bianjing_master.blend')
ap.add_argument('--frames',default='1')
ap.add_argument('--outdir',default='/Users/yang/Downloads/清明上河图/renders/preview')
ap.add_argument('--prefix',default='frame')
ap.add_argument('--width',type=int,default=1600); ap.add_argument('--height',type=int,default=900)
ap.add_argument('--engine',default='BLENDER_EEVEE'); ap.add_argument('--samples',type=int,default=32)
ap.add_argument('--camera',default=None); ap.add_argument('--exposure',type=float,default=None)
a=ap.parse_args(raw)
bpy.ops.wm.open_mainfile(filepath=a.blend)
sc=bpy.context.scene
# keep the scene's keyed per-shot exposure; only override if explicitly requested
apply_scene_profile(engine=a.engine, samples=a.samples, exposure=a.exposure)
sc.render.resolution_x=a.width; sc.render.resolution_y=a.height; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.color_depth='8'
if a.camera: sc.camera=bpy.data.objects[a.camera]
os.makedirs(a.outdir,exist_ok=True)
frames=[int(x) for x in a.frames.split(',') if x.strip()]
for f in frames:
    sc.frame_set(f); out=os.path.join(a.outdir, '%s_%04d.png'%(a.prefix,f)); sc.render.filepath=out;
    t=time.time(); bpy.ops.render.render(write_still=True); print('STILL_DONE',f,round(time.time()-t,2),out,flush=True)
print('ALL_DONE')