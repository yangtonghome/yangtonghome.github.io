import bpy, os, math, time
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
s.render.engine='BLENDER_EEVEE'; e=s.eevee; e.taa_render_samples=32
if hasattr(e,'use_raytracing'): e.use_raytracing=True
if hasattr(e,'use_shadows'): e.use_shadows=True
s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.color_depth='8'
s.view_settings.exposure=-0.25
tiles_dir='/Users/yang/Downloads/blender测试/spider_run/checks'
def make_cam(name, loc, target, lens=70.0, ortho_roll_z=0.0):
    cd=bpy.data.cameras.new(name+'_data'); cd.lens=lens; cd.sensor_width=36.0; cd.clip_start=0.05; cd.clip_end=250.0; cd.dof.use_dof=False
    ob=bpy.data.objects.new(name, cd); s.collection.objects.link(ob)
    ob.location=Vector(loc)
    if target is None:
        ob.rotation_euler=(0.0,0.0,ortho_roll_z)
    else:
        ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob
# front elevation from the robot's front (+X), 14-15 deg downward so the seamless floor fills the background
front=make_cam('QC_Cam_Front', (7.60, 0.0, 2.60), (0.05,0.0,0.55), lens=70.0)
# rear three-quarter from the rear-left, showing rear cowl, U-chevron and hub rings
rear=make_cam('QC_Cam_Rear3Q', (-4.00, 7.00, 2.70), (0.05,0.0,0.55), lens=70.0)
# top plan: camera directly above, rolled 90 deg so lateral span maps to horizontal screen
top=make_cam('QC_Cam_TopPlan', (0.05, 0.0, 10.0), None, lens=70.0, ortho_roll_z=math.radians(90.0))
shots=[('qc_tile_hero3q', bpy.data.objects['CAM_Arachnid_Hero']), ('qc_tile_front', front), ('qc_tile_rear3q', rear), ('qc_tile_top', top)]
t0=time.time()
for nm,cam in shots:
    s.camera=cam; s.frame_set(0); bpy.context.view_layer.update()
    s.render.filepath=os.path.join(tiles_dir, nm+'.png')
    t=time.time(); bpy.ops.render.render(write_still=True); print('TILE',nm,round(time.time()-t,2))
print('CONTACT_TILES_DONE',round(time.time()-t0,2))