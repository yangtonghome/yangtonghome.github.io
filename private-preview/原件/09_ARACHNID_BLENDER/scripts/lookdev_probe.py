import bpy, time
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene
s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
s.frame_set(0)
print('MATERIAL_CHECK')
for on in ['GEO_Hub_AmberArc_FR','GEO_Eye_Main_CoreLens','GEO_Dome_StatusBar_FR_Glow']:
    if on in bpy.data.objects:
        ob=bpy.data.objects[on]; ms=[m.name for m in ob.data.materials]; print(on, ms)
        for m in ob.data.materials:
            bn=m.node_tree.nodes.get('Principled BSDF');
            if bn: print('  ', m.name, 'EmitColor', tuple(bn.inputs['Emission Color'].default_value), 'Strength', bn.inputs['Emission Strength'].default_value, 'Base', tuple(bn.inputs['Base Color'].default_value))
for ob in bpy.data.objects:
    if ob.type=='LIGHT': print('LIGHT',ob.name,'energy',ob.data.energy,'size',ob.data.size,ob.data.size_y,'color',tuple(ob.data.color))
for ob in bpy.data.objects:
    if ob.type=='LIGHT': ob['_base_energy']=ob.data.energy
for scale, exp in [(0.5,0.0),(0.35,0.0),(0.25,0.15),(0.35,0.35)]:
    for ob in bpy.data.objects:
        if ob.type=='LIGHT': ob.data.energy=ob['_base_energy']*scale
    s.view_settings.exposure=exp
    out=f'/Users/yang/Downloads/blender测试/spider_run/checks/energy_{int(scale*100)}_ev{exp}.png'
    s.render.filepath=out; s.render.image_settings.file_format='PNG'
    t=time.time(); bpy.ops.render.render(write_still=True); print('rendered',out,round(time.time()-t,2))