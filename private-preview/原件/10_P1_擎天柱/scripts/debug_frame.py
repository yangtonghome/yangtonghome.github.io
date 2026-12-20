import bpy, os, sys, time
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]; f=int(args[0]); out=args[1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.getcwd(),'ember-signal.blend'))
sc=bpy.context.scene; cam=sc.camera; sc.frame_set(f); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
ce=cam.evaluated_get(dg); aim=bpy.data.objects['CTL_Camera_Aim'].evaluated_get(dg)
print('BEFORE render frame',f,'cam',tuple(round(v,2) for v in ce.matrix_world.translation),'aim',tuple(round(v,2) for v in aim.matrix_world.translation),'lens',cam.data.lens,'shift',cam.data.shift_x)
sc.render.filepath=out; t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER',time.time()-t)
dg=bpy.context.evaluated_depsgraph_get(); ce=cam.evaluated_get(dg); print('AFTER cam',tuple(round(v,2) for v in ce.matrix_world.translation))