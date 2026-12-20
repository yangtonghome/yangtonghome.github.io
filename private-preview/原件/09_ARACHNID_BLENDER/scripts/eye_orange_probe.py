import bpy, time
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update(); s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
m=bpy.data.materials['MAT_Eye_Core']; nt=m.node_tree; bs=nt.nodes['Principled BSDF']
ramp=[n for n in nt.nodes if n.bl_idname=='ShaderNodeValToRGB'][0]; cr=ramp.color_ramp; els=list(cr.elements)
print('elements',[(round(e.position,2),tuple(round(c,3) for c in e.color[:3])) for e in els])
newcol=[(1.0,0.38,0.025,1.0),(1.0,0.18,0.012,1.0),(0.9,0.08,0.003,1.0),(0.35,0.015,0.0005,1.0)]
order=sorted(els,key=lambda e:e.position)
for e,c in zip(order,newcol): e.color=c
bs.inputs['Emission Strength'].default_value=1.55
s.view_settings.exposure=-0.25
s.render.filepath='/Users/yang/Downloads/blender测试/spider_run/checks/eye_orange_test.png'
t=time.time(); bpy.ops.render.render(write_still=True); print('done',round(time.time()-t,2))