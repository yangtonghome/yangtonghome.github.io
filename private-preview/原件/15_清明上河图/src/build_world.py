# build_world.py -- master scene assembly driver
import sys, os, time, json
PROJECT_DIR='/Users/yang/Downloads/清明上河图'
if PROJECT_DIR+'/src' not in sys.path: sys.path.insert(0,PROJECT_DIR+'/src')
import bpy
from common import *
from landscape import build_landscape
from market_a import build_market_a
from market_b import build_market_b
from market_c import build_market_c
from market_d import build_market_d
from props import build_atmo_haze

def clear_everything():
    # remove objects/collections; keep only what we rebuild
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    COLLS.clear(); ANIM_STATE['cloths'].clear(); ANIM_STATE['boats'].clear(); ANIM_STATE['smoke'].clear(); ANIM_STATE['lamps'].clear(); ANIM_STATE['leaves'].clear(); ANIM_STATE['water']=None

def build_all(save_path=None, engine='BLENDER_EEVEE', samples=24, exposure=0.0, include_anim=True, compress=False, pack=False):
    t0=time.time()
    clear_everything()
    setup_world()
    apply_scene_profile(engine=engine, samples=samples, exposure=exposure)
    apply_scene_profile(engine=engine, samples=samples, exposure=exposure)
    add_sun_light()
    build_landscape(); print('STEP landscape', round(time.time()-t0,1), flush=True)
    sup_a=build_market_a(); print('STEP market_a', round(time.time()-t0,1), flush=True)
    mb=build_market_b(); print('STEP market_b', round(time.time()-t0,1), flush=True)
    mc=build_market_c(); print('STEP market_c', round(time.time()-t0,1), flush=True)
    md=build_market_d(); print('STEP market_d', round(time.time()-t0,1), flush=True)
    # alpha haze billboards removed: they read as hard rectangular translucent panes near the camera; deep compositor Mist + haze sky now carry atmosphere
    print('STEP atmo_haze skipped (compositor mist only)', round(time.time()-t0,1), flush=True)
    if include_anim:
        from animation import setup_cinematic_master
        state=setup_cinematic_master()
        print('STEP animation', round(time.time()-t0,1), flush=True)
    else:
        state={}
    # compositor haze + halation for photographed finish (depth mist pass)
    setup_post_compositor()
    # stats / sanity
    n_obj=len(bpy.data.objects); n_mesh=sum(1 for o in bpy.data.objects if o.type=='MESH')
    polys=sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH')
    tally=sorted(((len(o.data.polygons),len(o.data.vertices),o.name,[m.type for m in o.modifiers]) for o in bpy.data.objects if o.type=='MESH'),reverse=True)[:15]
    for it in tally: print('HEAVY',it,flush=True)
    print('SCENE_STATS objects=%d meshes=%d base_polys=%d mats=%d chars=%d lamps=%d boats=%d cloths=%d smokes=%d'%(n_obj,n_mesh,polys,len(bpy.data.materials),len(ANIM_STATE['cloths']),len(ANIM_STATE['lamps']),len(ANIM_STATE['boats']),len(ANIM_STATE['cloths']),len(ANIM_STATE['smoke'])), flush=True)
    t1=time.time(); bpy.context.view_layer.update(); print('DEPSGRAPH_EVAL',round(time.time()-t1,2),flush=True)
    if save_path:
        if pack:
            try: bpy.ops.file.pack_all()
            except Exception as ex: print('PACK_WARN', repr(ex))
        bpy.ops.wm.save_as_mainfile(filepath=save_path, compress=compress, relative_remap=False)
        print('SAVED', save_path, os.path.getsize(save_path), flush=True)
    return {'objects':n_obj,'meshes':n_mesh,'polys':polys,'state':state}

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument('--out',default=PROJECT_DIR+'/tests/build_test.blend'); ap.add_argument('--engine',default='BLENDER_EEVEE'); ap.add_argument('--samples',type=int,default=24); ap.add_argument('--no-anim',action='store_true'); ap.add_argument('--compress',action='store_true'); ap.add_argument('--pack',action='store_true'); ap.add_argument('--exposure',type=float,default=0.0)
    raw=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    a=ap.parse_args(raw); build_all(save_path=a.out, engine=a.engine, samples=a.samples, exposure=a.exposure, include_anim=not a.no_anim, compress=a.compress, pack=a.pack)
