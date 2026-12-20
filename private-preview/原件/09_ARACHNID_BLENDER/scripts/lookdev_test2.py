import bpy, time, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/Users/yang/Downloads/blender测试/spider_run/arachnid.blend')
s=bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
# hero reframe test: 70mm, distance 8.0m, lower aim z=0.40
target=bpy.data.objects['CTL_Cam_Target']; cam=bpy.data.objects['CAM_Arachnid_Hero']
target.location=(0.0,0.0,0.40)
off=Vector((8.0*math.cos(math.radians(16.0))*math.sin(math.radians(60.0)), -8.0*math.cos(math.radians(16.0))*math.cos(math.radians(60.0)), 8.0*math.sin(math.radians(16.0))))
cam.location=target.location+off; bpy.context.view_layer.update()
# lighting pass
light_new={'LGT_Key_Softbox':(300,(1.0,0.82,0.62),4.2,2.8),'LGT_Fill_Softbox':(115,(0.85,0.90,1.0),3.4,2.4),'LGT_Rim_Amber_Back':(320,(1.0,0.48,0.20),2.4,1.3),'LGT_Rim_Warm_Back':(135,(1.0,0.75,0.50),2.4,1.4),'LGT_Top_Strip':(70,(1.0,0.90,0.80),4.8,3.2),'LGT_Floor_Warm_Wash':(170,(1.0,0.55,0.28),7.0,4.2)}
for ob in bpy.data.objects:
    if ob.type=='LIGHT' and ob.name in light_new:
        e,c,sx,sy=light_new[ob.name]; ob.data.energy=e; ob.data.color=c; ob.data.size=sx; ob.data.size_y=sy
def tweak(name, base=None, rr=None, coat=None, cr=None):
    m=bpy.data.materials[name]; nt=m.node_tree; bs=nt.nodes.get('Principled BSDF')
    if base is not None: bs.inputs['Base Color'].default_value=(*base,1.0)
    if coat is not None:
        for nm in ['Coat Weight','Clearcoat']:
            if bs.inputs.get(nm): bs.inputs[nm].default_value=coat
    if cr is not None:
        for nm in ['Coat Roughness','Clearcoat Roughness']:
            if bs.inputs.get(nm): bs.inputs[nm].default_value=cr
    if rr is not None:
        linked=None
        for l in nt.links:
            if l.to_node==bs and l.to_socket.name=='Roughness': linked=l.from_node
        if linked and linked.bl_idname=='ShaderNodeMapRange': linked.inputs['To Min'].default_value=rr[0]; linked.inputs['To Max'].default_value=rr[1]
        else: bs.inputs['Roughness'].default_value=rr[0]
def render(path, exp=0.0, look='AgX - Medium High Contrast'):
    s.view_settings.view_transform='AgX'
    for cand in (look, 'AgX - Medium High Contrast', 'Medium High Contrast'):
        try:
            s.view_settings.look=cand; print('LOOK_USED',cand); break
        except Exception: pass
    s.view_settings.exposure=exp
    s.render.filepath=path; s.render.image_settings.file_format='PNG'
    t=time.time(); bpy.ops.render.render(write_still=True); print('RENDERED',path,round(time.time()-t,2))
render('/Users/yang/Downloads/blender测试/spider_run/checks/test_v1_light.png',0.0,'AgX - Medium High Contrast')
# material pass: deeper metals, calmer coat, darker graphite
tweak('MAT_Orange_Armor_Main', base=(0.90,0.155,0.012), rr=(0.25,0.36), coat=0.40, cr=0.11)
tweak('MAT_Orange_Armor_Light', base=(0.98,0.20,0.018), rr=(0.22,0.32), coat=0.48, cr=0.09)
tweak('MAT_Orange_Trim_Gloss', base=(0.98,0.24,0.022), rr=(0.16,0.22), coat=0.62, cr=0.07)
tweak('MAT_Gunmetal_Dark', base=(0.085,0.095,0.12), rr=(0.38,0.48))
tweak('MAT_Gunmetal_Satin', base=(0.20,0.22,0.26), rr=(0.26,0.36))
tweak('MAT_Steel_Turned', base=(0.43,0.46,0.50), rr=(0.22,0.32))
tweak('MAT_Titanium_Brushed', base=(0.36,0.38,0.42), rr=(0.26,0.36))
tweak('MAT_Graphite_Stripe', base=(0.014,0.016,0.020), rr=(0.25,0.34), coat=0.32, cr=0.10)
tweak('MAT_Graphite_Insert', base=(0.022,0.025,0.030), rr=(0.42,0.55), coat=0.08)
tweak('MAT_Optic_Glass', base=(0.022,0.034,0.042), coat=0.9)
tweak('MAT_Rubber_Pad', base=(0.020,0.021,0.024))
tweak('MAT_Cable_Black', base=(0.026,0.028,0.032), rr=(0.50,0.62))
render('/Users/yang/Downloads/blender测试/spider_run/checks/test_v2_mat_high.png',0.0,'AgX - High Contrast')
render('/Users/yang/Downloads/blender测试/spider_run/checks/test_v3_mat_evminus.png',-0.15,'AgX - High Contrast')