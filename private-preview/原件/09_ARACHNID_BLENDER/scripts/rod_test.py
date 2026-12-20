import bpy, time
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update(); s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
m=bpy.data.materials['MAT_Titanium_Brushed']; nt=m.node_tree; bs=nt.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value=(0.82,0.84,0.88,1.0)
for nm in ['Anisotropic IOR Level','Anisotropic']:
    if bs.inputs.get(nm): bs.inputs[nm].default_value=0.25
for l in nt.links:
    if l.to_node==bs and l.to_socket.name=='Roughness' and l.from_node.bl_idname=='ShaderNodeMapRange':
        l.from_node.inputs['To Min'].default_value=0.24; l.from_node.inputs['To Max'].default_value=0.34
s.render.engine='CYCLES'; s.cycles.samples=40
s.render.filepath='/Users/yang/Downloads/blender测试/spider_run/checks/rod_test.png'
t=time.time(); bpy.ops.render.render(write_still=True); print('done',round(time.time()-t,2))