#!/usr/bin/env python3
"""Render a list of review frames from a saved .blend without modifying it."""
import os, sys, time, argparse
import bpy
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--blend', required=True); ap.add_argument('--frames', required=True); ap.add_argument('--outdir', required=True); ap.add_argument('--prefix', default='review'); ap.add_argument('--samples', type=int, default=None); ap.add_argument('--pct', type=int, default=100); ap.add_argument('--exposure', type=float, default=None)
args = ap.parse_args(argv)
os.makedirs(args.outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend))
sc = bpy.context.scene
if args.samples is not None: sc.eevee.taa_render_samples = args.samples
sc.render.resolution_percentage = args.pct
if args.exposure is not None: sc.view_settings.exposure = args.exposure
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
frames = [int(x) for x in args.frames.split(',')]
for f in frames:
    t = (f - 1) / 24.0
    sc.frame_set(f); bpy.context.view_layer.update(); bpy.context.evaluated_depsgraph_get().update()
    sc.render.filepath = os.path.join(os.path.abspath(args.outdir), f'{args.prefix}_f{f:04d}.png')
    t0 = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t0
    print(f'REVIEW_RENDER frame={f} t={t:.3f} shot={sc.camera.name} time={dt:.2f}s file={sc.render.filepath}')
print('REVIEW_DONE', len(frames))