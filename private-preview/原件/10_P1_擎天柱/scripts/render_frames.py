#!/usr/bin/env python3
"""Render final ember-signal.blend frames to PNG. CLI: -- --start N --end M --outdir path [--samples 32]."""
import os, sys, time, argparse
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--blend', default='/Users/yang/Downloads/擎天柱/ember-signal.blend'); ap.add_argument('--start', type=int, required=True); ap.add_argument('--end', type=int, required=True); ap.add_argument('--outdir', default='/Users/yang/Downloads/擎天柱/renders/frames'); ap.add_argument('--samples', type=int, default=32); ap.add_argument('--prefix', default='frame')
args = ap.parse_args(argv)
os.makedirs(args.outdir, exist_ok=True)
import bpy
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend))
sc = bpy.context.scene
sc.eevee.taa_render_samples = args.samples
sc.render.resolution_percentage = 100
sc.render.resolution_x = 1280; sc.render.resolution_y = 536
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
sc.render.use_file_extension = True
print('RENDER_JOB', args.start, args.end, 'samples', args.samples, 'engine', sc.render.engine, 'res', sc.render.resolution_x, sc.render.resolution_y, 'fps', sc.render.fps, flush=True)
t_start = time.time()
for f in range(args.start, args.end + 1):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    bpy.context.evaluated_depsgraph_get().update()
    path = os.path.join(args.outdir, f'{args.prefix}_{f:04d}.png')
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    if f % 12 == 0 or f in (args.start, args.end):
        print(f'FRAME_DONE {f} t={(f-1)/24:.3f} dt={dt:.2f}s elapsed={time.time()-t_start:.1f}s bytes={os.path.getsize(path)}', flush=True)
print('RENDER_CHUNK_DONE', args.start, args.end, 'count', args.end-args.start+1, 'elapsed', round(time.time()-t_start,1), flush=True)