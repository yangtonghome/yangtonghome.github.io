# animation.py -- master camera choreography, day-morning light arc, water, wind-driven cloth, bobbing boats, smoke and leaves
from common import *
import bpy, math, random, json
from mathutils import Vector, Quaternion

FPS=24; TWO_PI=2.0*math.pi

def _clamp(v,lo,hi): return lo if v<lo else hi if v>hi else v

def _hermite(vals, ts, t, bound=True):
    n=len(vals)
    if t<=ts[0]: return vals[0]
    if t>=ts[-1]: return vals[-1]
    i=0
    while i<n-2 and t>ts[i+1]: i+=1
    v0=vals[i]; v1=vals[i+1]; t0=ts[i]; t1=ts[i+1]; h=t1-t0; s=(t-t0)/h
    def slope(j):
        # endpoint tangents match adjacent secants: avoids cubic overshoot/speed kicks on linear dolly tracks (no artificial ease-in/out at hard cuts)
        if j==0: return (vals[1]-vals[0])/(ts[1]-ts[0])
        if j==n-1: return (vals[-1]-vals[-2])/(ts[-1]-ts[-2])
        return (vals[j+1]-vals[j-1])/(ts[j+1]-ts[j-1])
    m0=slope(i); m1=slope(i+1)
    h00=2*s*s*s-3*s*s+1; h10=s*s*s-2*s*s+s; h01=-2*s*s*s+3*s*s; h11=s*s*s-s*s
    val=h00*v0+h10*h*m0+h01*v1+h11*h*m1
    if bound: val=_clamp(val,min(v0,v1),max(v0,v1))
    return val

def _pose(keys,t):
    ts=[k['t'] for k in keys]
    out={}
    for field in ('lens','fstop','focus'):
        vals=[k[field] for k in keys]; v=_hermite(vals,ts,t,True); out[field]=max(0.01,v)
    out['pos']=tuple(_hermite([k['pos'][j] for k in keys],ts,t,True) for j in range(3))
    out['tgt']=tuple(_hermite([k['tgt'][j] for k in keys],ts,t,False) for j in range(3))
    return out

def _handheld(t, phase, amp):
    # gentle low-frequency organic drift (camera operator breathing / walking, not camera shake)
    return Vector((amp*.65*math.sin(TWO_PI*0.72*t+phase)+amp*.35*math.sin(TWO_PI*1.51*t+phase*1.7+.4), amp*.55*math.cos(TWO_PI*0.63*t+phase*.6)+amp*.25*math.sin(TWO_PI*1.83*t+phase), amp*.45*math.sin(TWO_PI*0.81*t+phase*1.2+.8)))

def shot_defs():
    # indices are 0-based film frames; durations sum to 1440 = 60.000 s
    return [
        dict(id='C1',name='晨雾·春郊入画',dur=132,lens=24.0,fstop=2.3,hand=.006,look_noise=.004,keys=[
            dict(t=0.0,pos=(-265.5,-19.2,1.45),tgt=(-251.0,-20.6,1.55),lens=24.0,fstop=2.3,focus=12.0),
            dict(t=0.33,pos=(-257.5,-19.1,1.54),tgt=(-246.5,-21.8,1.70),lens=24.0,fstop=2.3,focus=10.5),
            dict(t=0.66,pos=(-249.6,-19.0,1.63),tgt=(-239.8,-22.3,1.60),lens=24.0,fstop=2.3,focus=8.8),
            dict(t=1.0,pos=(-243.8,-18.9,1.72),tgt=(-237.3,-22.5,1.50),lens=24.0,fstop=2.3,focus=6.8),
        ]),
        dict(id='C2',name='汴河码头·漕运全景',dur=144,lens=26.0,fstop=3.4,hand=.004,look_noise=.004,keys=[
            dict(t=0.0,pos=(-76.0,-17.60,2.55),tgt=(-38.0,-6.5,2.0),lens=26.0,fstop=3.4,focus=30.0),
            dict(t=0.35,pos=(-62.56,-16.46,2.25),tgt=(-30.0,-7.0,1.8),lens=26.0,fstop=3.4,focus=24.0),
            dict(t=0.70,pos=(-49.12,-15.33,1.96),tgt=(-35.5,-9.2,1.2),lens=26.0,fstop=3.4,focus=13.0),
            dict(t=1.0,pos=(-37.45,-14.35,1.70),tgt=(-35.8,-9.8,0.75),lens=26.0,fstop=3.4,focus=5.6),
        ]),
        dict(id='C3',name='漕船装卸后·卷缆与烟火',dur=156,lens=50.0,fstop=2.2,hand=.006,look_noise=.004,keys=[
            # approach the open deck sooner and lock onto the cookware/rope/utensil cluster; no wall-filling mid-shot
            dict(t=0.0,pos=(-37.80,-14.50,1.72),tgt=(-38.10,-9.6,0.55),lens=50.0,fstop=2.2,focus=5.0),
            dict(t=0.28,pos=(-37.60,-13.20,1.62),tgt=(-37.20,-9.3,0.50),lens=50.0,fstop=2.2,focus=4.0),
            dict(t=0.55,pos=(-37.20,-11.60,1.55),tgt=(-35.90,-8.95,0.45),lens=50.0,fstop=2.2,focus=3.1),
            dict(t=0.80,pos=(-37.00,-10.80,1.50),tgt=(-35.80,-8.95,0.45),lens=50.0,fstop=2.2,focus=2.4),
            dict(t=1.0,pos=(-38.00,-10.00,1.50),tgt=(-35.80,-8.95,0.45),lens=50.0,fstop=2.2,focus=2.7),
        ]),
        dict(id='C4',name='虹桥显现·贯木拱与十千脚店',dur=156,lens=28.0,fstop=4.2,hand=.004,look_noise=.005,keys=[
            dict(t=0.0,pos=(-30.8,-26.2,1.62),tgt=(-20.2,-19.8,3.0),lens=28.0,fstop=4.2,focus=12.0),
            dict(t=0.28,pos=(-25.3,-27.2,2.20),tgt=(-19.6,-20.0,3.4),lens=28.0,fstop=4.2,focus=10.0),
            dict(t=0.55,pos=(-19.8,-26.8,3.10),tgt=(-9.5,-15.5,3.9),lens=28.0,fstop=4.2,focus=15.5),
            dict(t=0.80,pos=(-15.2,-25.6,3.75),tgt=(0.3,0.0,4.1),lens=28.0,fstop=4.2,focus=26.0),
            dict(t=1.0,pos=(-11.8,-23.2,4.28),tgt=(0.9,0.9,4.2),lens=28.0,fstop=4.2,focus=27.0),
        ]),
        dict(id='C5',name='虹桥核心·桥下放桅舟与桥市',dur=192,lens=30.0,fstop=3.1,hand=.005,look_noise=.004,keys=[
            dict(t=0.0,pos=(-11.8,-23.2,4.28),tgt=(0.9,0.9,4.15),lens=30.0,fstop=3.1,focus=20.0),
            dict(t=0.18,pos=(-9.5,-16.5,2.6),tgt=(-2.0,4.2,2.7),lens=30.0,fstop=3.1,focus=14.0),
            dict(t=0.50,pos=(-22.0,0.9,-0.45),tgt=(-6.8,7.0,1.6),lens=30.0,fstop=3.1,focus=11.0),
            dict(t=0.60,pos=(-19.8,0.7,-0.15),tgt=(-5.5,7.0,1.7),lens=30.0,fstop=3.1,focus=11.0),
            dict(t=0.72,pos=(-17.0,0.6,0.10),tgt=(-4.2,7.0,2.0),lens=30.0,fstop=3.1,focus=10.0),
            dict(t=0.84,pos=(-12.0,0.4,2.4),tgt=(-2.5,6.2,3.0),lens=30.0,fstop=3.1,focus=9.0),
            dict(t=0.93,pos=(-8.4,-2.5,4.5),tgt=(1.2,7.0,4.2),lens=30.0,fstop=3.1,focus=13.0),
            dict(t=1.0,pos=(-9.2,-3.6,5.45),tgt=(2.2,9.5,4.35),lens=30.0,fstop=3.1,focus=16.0),
        ]),
        dict(id='C6',name='北岸桥头街市·伞棚与烟火',dur=156,lens=35.0,fstop=3.1,hand=.016,look_noise=.006,keys=[
            dict(t=0.0,pos=(9.2,22.1,3.35),tgt=(14.0,22.6,2.3),lens=35.0,fstop=3.1,focus=7.0),
            dict(t=0.22,pos=(13.6,22.21,2.98),tgt=(16.8,25.4,2.2),lens=35.0,fstop=3.1,focus=7.0),
            dict(t=0.55,pos=(20.2,22.38,2.42),tgt=(22.4,25.9,2.1),lens=35.0,fstop=3.1,focus=6.0),
            dict(t=0.80,pos=(25.2,22.50,1.99),tgt=(28.6,25.6,2.2),lens=35.0,fstop=3.1,focus=6.0),
            dict(t=1.0,pos=(29.2,22.60,1.65),tgt=(31.0,24.2,2.0),lens=35.0,fstop=3.1,focus=5.0),
        ]),
        dict(id='C7',name='城门楼·夯土城垣与木构门楼',dur=132,lens=28.0,fstop=4.2,hand=.003,look_noise=.003,keys=[
            dict(t=0.0,pos=(166.5,23.35,1.72),tgt=(204.5,23.5,7.0),lens=28.0,fstop=4.2,focus=27.0),
            dict(t=0.45,pos=(171.50,23.50,2.81),tgt=(204.5,23.5,8.0),lens=28.0,fstop=4.2,focus=26.0),
            dict(t=0.80,pos=(175.38,23.75,3.66),tgt=(204.4,23.5,8.3),lens=28.0,fstop=4.2,focus=25.0),
            dict(t=1.0,pos=(177.6,23.85,4.15),tgt=(204.3,23.5,7.8),lens=28.0,fstop=4.2,focus=24.0),
        ]),
        dict(id='C8',name='入城·孙羊正店灯笼与赵太丞家',dur=156,lens=33.0,fstop=3.1,hand=.008,look_noise=.005,keys=[
            dict(t=0.0,pos=(197.5,23.50,1.85),tgt=(209.0,23.5,2.75),lens=33.0,fstop=3.1,focus=9.5),
            dict(t=0.14,pos=(207.20,23.507,1.843),tgt=(221.8,24.2,2.6),lens=33.0,fstop=3.1,focus=14.0),
            dict(t=0.32,pos=(219.68,23.516,1.834),tgt=(238.5,26.9,4.8),lens=33.0,fstop=3.1,focus=19.0),
            dict(t=0.48,pos=(230.76,23.524,1.826),tgt=(249.5,24.3,2.5),lens=33.0,fstop=3.1,focus=18.5),
            dict(t=0.65,pos=(242.55,23.5325,1.8175),tgt=(255.5,27.0,2.2),lens=33.0,fstop=3.1,focus=13.5),
            dict(t=0.83,pos=(255.02,23.5415,1.8085),tgt=(264.8,26.6,2.4),lens=33.0,fstop=3.1,focus=10.0),
            dict(t=1.0,pos=(266.8,23.55,1.80),tgt=(277.8,27.8,3.0),lens=33.0,fstop=3.1,focus=11.5),
        ]),
        dict(id='C9',name='午后天光·屋脊与城楼升镜',dur=84,lens=24.0,fstop=3.1,hand=.002,look_noise=.003,keys=[
            dict(t=0.0,pos=(266.8,23.55,1.80),tgt=(277.8,28.0,2.8),lens=24.0,fstop=3.1,focus=12.0),
            dict(t=0.20,pos=(263.0,21.8,6.0),tgt=(279.0,32.0,3.5),lens=24.0,fstop=3.1,focus=16.0),
            dict(t=0.40,pos=(259.5,20.5,10.5),tgt=(264.5,39.8,5.5),lens=24.0,fstop=3.1,focus=18.0),
            dict(t=0.60,pos=(256.5,20.0,14.0),tgt=(245.0,36.4,6.5),lens=24.0,fstop=3.1,focus=19.0),
            dict(t=0.80,pos=(254.7,18.8,17.0),tgt=(233.8,26.3,6.0),lens=24.0,fstop=3.1,focus=22.0),
            dict(t=1.0,pos=(254.0,18.0,19.0),tgt=(198.2,23.9,5.5),lens=24.0,fstop=3.1,focus=48.0),
        ]),
        dict(id='C10',name='高空回望·汴京一图全景',dur=132,lens=24.0,fstop=4.2,hand=.004,look_noise=.003,keys=[
            # same 24mm as C9 (no lens snap); shortened, slower aerial pullback ~11.5 m/s keeping city/river/gate as subject, not a minimap
            dict(t=0.0,pos=(254.0,18.0,19.0),tgt=(195.0,24.0,5.5),lens=24.0,fstop=4.2,focus=50.0),
            dict(t=0.20,pos=(260.0,6.0,29.0),tgt=(175.0,22.0,-8.0),lens=24.0,fstop=4.2,focus=90.0),
            dict(t=0.40,pos=(265.0,-6.0,38.0),tgt=(150.0,20.0,-12.0),lens=24.0,fstop=4.2,focus=120.0),
            dict(t=0.60,pos=(271.0,-17.0,45.0),tgt=(135.0,19.0,-15.0),lens=24.0,fstop=4.2,focus=140.0),
            dict(t=0.80,pos=(278.0,-24.0,50.0),tgt=(120.0,18.0,-20.0),lens=24.0,fstop=4.2,focus=175.0),
            dict(t=1.0,pos=(286.0,-31.0,56.0),tgt=(110.0,17.0,-22.0),lens=24.0,fstop=4.2,focus=200.0),
        ]),
    ]

def make_camera_animation():
    scene=bpy.context.scene; defs=shot_defs(); total=sum(d['dur'] for d in defs)
    assert total==1440, total
    cd=bpy.data.cameras.new('CAM_Cinematic_Master_Data'); cd.lens=24.0; cd.sensor_width=36.0; cd.sensor_fit='HORIZONTAL'; cd.clip_start=.05; cd.clip_end=1400.0; cd.dof.use_dof=True; cd.dof.aperture_fstop=3.1; cd.dof.focus_distance=10.0
    cam=bpy.data.objects.new('CAM_Cinematic_Master',cd); coll('10_Cameras').objects.link(cam); scene.camera=cam
    cam.rotation_mode='QUATERNION'; cam.location=Vector((0,0,2)); cam.rotation_quaternion=(1,0,0,0)
    starts=[]; idx=0; labels=[]
    expo_map={'C1':.12,'C2':.08,'C3':.08,'C4':.00,'C5':.00,'C6':.02,'C7':.02,'C8':.10,'C9':.16,'C10':.18}
    for d in defs:
        s=idx; e=idx+d['dur']-1; idx+=d['dur']; starts.append((s,e,d));
        scene.timeline_markers.new(d['id']+' '+d['name'], frame=s+1)
        labels.append((d['id'],d['name'],s+1,e+1,d['dur']/24.0))
    # bake camera every frame so cuts are exact and lens/DOF follow the shot; keep quaternion hemisphere continuous inside each shot
    prev_q=None; prev_shot=None
    for fidx in range(1440):
        shot=None
        for s,e,d in starts:
            if s<=fidx<=e: shot=d; t=(fidx-s)/(e-s); break
        p=_pose(shot['keys'],t); phase=(starts.index((next(x[0] for x in starts if x[2] is shot),next(x[1] for x in starts if x[2] is shot),shot))+1)*0.73
        hh=_handheld(t*shot['dur']/24.0 + fidx/24.0, phase, shot['hand'])
        pos=Vector(p['pos']); tgt=Vector(p['tgt']);
        pos=pos+hh; tgt=tgt+hh*shot['look_noise']/max(.001,shot['hand'])
        direction=(tgt-pos).normalized(); q=direction.to_track_quat('-Z','Y')
        # q and -q are the same orientation: keep one hemisphere inside a shot so sub-frame interpolation never passes through zero
        if prev_shot==shot['id'] and prev_q is not None and sum(q[i]*prev_q[i] for i in range(4))<0.0:
            q=Quaternion((-q[0],-q[1],-q[2],-q[3]))
        prev_q=q.copy(); prev_shot=shot['id']
        f=fidx+1; cam.location=pos; cam.rotation_quaternion=q; cam.keyframe_insert(data_path='location',frame=f); cam.keyframe_insert(data_path='rotation_quaternion',frame=f)
        cd.lens=p['lens']; cd.dof.aperture_fstop=p['fstop']; cd.dof.focus_distance=p['focus']; cd.keyframe_insert(data_path='lens',frame=f); cd.dof.keyframe_insert(data_path='aperture_fstop',frame=f); cd.dof.keyframe_insert(data_path='focus_distance',frame=f)
        scene.view_settings.exposure=expo_map[shot['id']]; scene.keyframe_insert(data_path='view_settings.exposure',frame=f)
    scene['QM_SHOTS']=json.dumps(labels,ensure_ascii=False)
    return cam, labels, defs

def make_reference_cameras():
    refs=[
        ('CAM_Ref_RuralWangJiama',(-253.0,-20.4,1.55),(-238.0,-22.1,1.2),28.0,40.0,7.5),
        ('CAM_Ref_HarborLow',(-52.0,-8.0,0.20),(-36.0,-7.5,1.5),24.0,28.0,6.0),
        ('CAM_Ref_HongqiaoSouthWest',(-10.5,-17.2,2.4),(0.0,0.0,4.1),24.0,28.0,10.0),
        ('CAM_Ref_BridgeUnderside',(-14.0,2.2,-0.35),(-0.5,7.0,2.4),24.0,20.0,5.0),
        ('CAM_Ref_BridgeDeckWalk',(-10.2,17.2,3.2),(0.0,1.0,4.5),30.0,24.0,12.0),
        ('CAM_Ref_TenThousand',(-30.5,-22.6,2.0),(-20.0,-18.0,4.2),35.0,32.0,8.0),
        ('CAM_Ref_InnerStreet',(215.5,23.2,1.9),(238.5,28.0,4.0),40.0,28.0,10.0),
        ('CAM_Ref_SunYangFront',(226.0,22.8,1.8),(238.5,26.7,4.3),50.0,24.0,8.0),
        ('CAM_Ref_LiuClinic',(250.0,23.4,1.8),(277.8,27.8,2.7),35.0,56.0,12.0),
        ('CAM_Ref_GateFront',(176.0,23.8,3.6),(204.5,23.5,8.5),28.0,56.0,22.0),
        ('CAM_Ref_AerialPanorama',(285.0,-55.0,52.0),(52.0,14.0,3.5),20.0,64.0,230.0),
    ]
    out=[]
    for name,pos,tgt,lens,fstop,focus in refs:
        cd=bpy.data.cameras.new(name+'_Data'); cd.lens=lens; cd.sensor_width=36.0; cd.sensor_fit='HORIZONTAL'; cd.clip_start=.05; cd.clip_end=1400.0; cd.dof.use_dof=True; cd.dof.aperture_fstop=fstop; cd.dof.focus_distance=focus
        ob=bpy.data.objects.new(name,cd); coll('10_Cameras').objects.link(ob); ob.location=Vector(pos); ob.rotation_euler=(Vector(tgt)-Vector(pos)).to_track_quat('-Z','Y').to_euler(); out.append(ob)
    return out

# ------------------------------- dynamics -------------------------------
def keyframes_set(step=4):
    ks=list(range(1,1441,step))
    if 1440 not in ks: ks.append(1440)
    return ks

def animate_water():
    w=ANIM_STATE.get('water');
    if not w or 'object' not in w: return 0
    obj=w['object']; names=['Wave1_C','Wave1_S','Wave2_C','Wave2_S','WaveChop_C','WaveChop_S']; keys=keyframes_set(2)
    for f in keys:
        tt=(f-1)/24.0
        d1=tt*0.95+0.4; d2=tt*1.35-0.8; d3=tt*2.2+1.1;
        vals={'Wave1_C':.80*math.sin(d1),'Wave1_S':-.80*math.cos(d1),'Wave2_C':.75*math.sin(d2),'Wave2_S':-.75*math.cos(d2),'WaveChop_C':.45*math.sin(d3),'WaveChop_S':-.45*math.cos(d3)}
        for nm in names:
            kb=obj.data.shape_keys.key_blocks.get(nm)
            if kb is not None: kb.value=vals[nm]; kb.keyframe_insert(data_path='value',frame=f)
    # animated 4D ripple noise weights
    try:
        for node,spd,mul in [(w.get('noise4d'),1.6,1.0),(w.get('micro4d'),3.0,1.6)]:
            if node is None: continue
            for f in keys:
                node.inputs['W'].default_value=spd*((f-1)/24.0)*mul
                node.inputs['W'].keyframe_insert(data_path='default_value',frame=f)
    except Exception as ex:
        print('WATER_W_KEYFRAME_SKIP',repr(ex))
    return len(keys)

def animate_cloths():
    n=0; keys=keyframes_set(3)
    for c in ANIM_STATE.get('cloths',[]):
        obj=c.get('obj');
        if obj is None or not hasattr(obj,'data') or obj.data.shape_keys is None: continue
        ks=obj.data.shape_keys.key_blocks; spd=float(c.get('speed',.7)); ph=float(c.get('phase',0.0)); amp=float(c.get('amp',.05));
        for f in keys:
            tt=(f-1)/24.0; th=TWO_PI*spd*tt+ph
            kbA=ks.get('WindA'); kbB=ks.get('WindB'); kbG=ks.get('Gust');
            if kbA is not None: kbA.value=.82*math.sin(th)+.12*math.sin(2.3*th+ph*.5); kbA.keyframe_insert(data_path='value',frame=f)
            if kbB is not None: kbB.value=.82*math.cos(th)+.10*math.cos(2.1*th+ph*.7); kbB.keyframe_insert(data_path='value',frame=f)
            if kbG is not None: kbG.value=.38*math.sin(TWO_PI*spd*.33*tt+ph*.6)+.15*math.cos(TWO_PI*spd*1.8*tt+ph)
            if kbG is not None: kbG.keyframe_insert(data_path='value',frame=f)
        n+=1
    return n

def animate_boats():
    n=0; keys=keyframes_set(4)
    for b in ANIM_STATE.get('boats',[]):
        obj=b.get('obj'); x=b['x']; y=b['y']; z=b['z']; ph=b['phase']; spd=b['speed']; bob=b['bob']; roll=b['roll']; pitch=b['pitch']; rz=math.radians(b['rot'])
        for f in keys:
            tt=(f-1)/24.0; th=TWO_PI*spd*tt+ph;
            obj.location=(x,y,z+bob*math.sin(th)+.3*bob*math.sin(1.7*th+.6));
            obj.rotation_euler=(math.radians(roll)*(math.sin(th+.35)+.3*math.sin(2.1*th)),math.radians(pitch)*math.sin(th+.9),rz+math.radians(.45)*math.sin(.7*th+.2));
            obj.keyframe_insert(data_path='location',frame=f); obj.keyframe_insert(data_path='rotation_euler',frame=f)
        n+=1
    return n

def animate_lamps():
    n=0; keys=keyframes_set(6)
    for l in ANIM_STATE.get('lamps',[]):
        obj=l.get('obj');
        if obj is None: continue
        ph=l.get('phase',0.0); amp=math.radians(l.get('amp',1.5));
        for f in keys:
            tt=(f-1)/24.0; th=TWO_PI*.62*tt+ph+0.3*tt;
            obj.rotation_euler=(amp*math.sin(th),amp*.55*math.cos(th*.8+ph*.4),0.0)
            obj.keyframe_insert(data_path='rotation_euler',frame=f)
        n+=1
    return n

def animate_smoke():
    n=0; keys=keyframes_set(6); wkey_tried=0; wkey_fail=0
    for s in ANIM_STATE.get('smoke',[]):
        obj=s.get('obj'); noise=s.get('noise'); gain=s.get('gain');
        if obj is None: continue
        base=obj.location.copy(); ph=s.get('phase',0.0); spd=s.get('speed',.5); drift=float(s.get('drift',0.0));
        for f in keys:
            tt=(f-1)/24.0; th=TWO_PI*spd*tt+ph;
            obj.location=(base.x+drift*math.sin(th*.5)+.03*math.sin(th*1.4), base.y+drift*.6*math.cos(th*.45)+.02*math.sin(th*1.8), base.z+.05*math.sin(th*.7))
            sc=1.0+.035*math.sin(th*.9)+.018*math.sin(th*2.1+ph)
            obj.scale=(sc,sc,sc); obj.keyframe_insert(data_path='location',frame=f); obj.keyframe_insert(data_path='scale',frame=f)
        try:
            if noise is not None:
                for f in keys:
                    noise.inputs['W'].default_value=spd*1.9*((f-1)/24.0)+ph; noise.inputs['W'].keyframe_insert(data_path='default_value',frame=f)
                wkey_tried+=1
            if gain is not None:
                for f in keys:
                    gain.outputs[0].default_value=float(s.get('density',1.0))*(1.0+.10*math.sin(TWO_PI*spd*.8*((f-1)/24.0)+ph)); gain.outputs[0].keyframe_insert(data_path='default_value',frame=f)
        except Exception as ex:
            wkey_fail+=1; print('SMOKE_NODE_KEYFRAME_SKIP',repr(ex))
        n+=1
    return n

def animate_leaves():
    # deliberate omission: free-floating flat leaf quads read as CG confetti in the close C3 walk; wind is carried by cloth/flag/awning deformation instead
    return 0
    rng=random.Random(4811); mats=[M(LEAF_W),M(LEAF_G),M(LEAF_B)]; objs=[]
    # reusable small leaf-shaped cards, each a single folded quad; gently windblown through the world
    leaf_proto=[]
    for k in range(10):
        x=(-240+k*13.5)%120 - 10; y=(k*0.47-4.2);
        # positions spread along river / bridge market / inner street
        if k<4: x=-42+k*9.0; y=2.5-k*0.6; z0=.30
        elif k<7: x=1.0+(k-4)*3.2; y=2.2+(k-4)*1.2; z0=.55
        else: x=210.0+(k-7)*14.0; y=8.5+(k-7)*1.5; z0=1.6
        me=bpy.data.meshes.new('LEAF_Card_%02d'%k)
        me.from_pydata([(-.11,0,.03),(.0,.04,.0),(.12,0,.03),(.0,-.02,-.02)],[],[(0,1,2),(0,2,3)]); me.update(); me.materials.append(mats[k%3])
        ob=bpy.data.objects.new('WIND_Leaf_%02d'%(k+1),me); coll('09_Atmosphere').objects.link(ob); ob.scale=(1.0,1.0,1.0);
        phase=rng.uniform(0,6.28); dx=rng.uniform(.6,1.8); dy=rng.uniform(-1.1,1.1); dh=rng.uniform(.2,.8);
        for f in keyframes_set(4):
            tt=(f-1)/24.0; th=tt*1.0+phase;
            px=x+dx*math.sin(th)+.22*math.sin(3.1*th+phase*1.4); py=y+dy*math.sin(th*.72+phase*.3); pz=max(.05,z0+dh*.5*math.sin(th*.85)+.10*math.sin(2.7*th))
            ob.location=(px,py,pz); ob.rotation_euler=(.35*math.sin(th*1.4+phase),.25*math.cos(th*.9+phase),th*1.6+phase)
            ob.keyframe_insert(data_path='location',frame=f); ob.keyframe_insert(data_path='rotation_euler',frame=f)
        objs.append(ob)
    return len(objs)

def _table_interp(keys,u):
    ts=[k[0] for k in keys];
    if u<=ts[0]: return keys[0][1]
    if u>=ts[-1]: return keys[-1][1]
    i=0;
    while i<len(keys)-2 and u>keys[i+1][0]: i+=1
    a=keys[i]; b=keys[i+1]; s=(u-a[0])/(b[0]-a[0]); s=s*s*(3-2*s);
    da=a[1]; db=b[1]
    dirv=tuple(da[0][j]+(db[0][j]-da[0][j])*s for j in range(3))
    en=da[1]+(db[1]-da[1])*s
    col=tuple(da[2][j]+(db[2][j]-da[2][j])*s for j in range(3))
    return dirv,en,col

def animate_lighting():
    sun_obj=bpy.data.objects.get('LIGHT_Sun_SpringAfternoon');
    if sun_obj is None: return 0
    # montage arc: misty dawn -> bright late morning -> warm midday -> gentle golden afternoon/late daylight (not blue-hour night)
    sk=[
        (0.00,((0.55,-0.42,0.17),3.2,(1.0,0.93,0.83))),
        (0.09,((0.72,-0.38,0.30),3.9,(1.0,0.92,0.80))),
        (0.18,((0.80,-0.34,0.44),4.5,(1.0,0.92,0.80))),
        (0.32,((0.76,-0.46,0.61),4.9,(1.0,0.91,0.79))),
        (0.52,((0.62,-0.58,0.77),5.2,(1.0,0.90,0.78))),
        (0.65,((0.55,-0.62,0.82),4.9,(1.0,0.90,0.77))),
        (0.75,((0.50,-0.62,0.86),4.7,(1.0,0.89,0.75))),
        (0.85,((0.22,-0.60,0.70),4.5,(1.0,0.87,0.72))),
        (0.91,((-0.30,-0.52,0.51),4.1,(1.0,0.84,0.68))),
        (0.97,((-0.60,-0.44,0.42),3.8,(1.0,0.80,0.62))),
        (1.00,((-0.72,-0.42,0.39),3.6,(1.0,0.78,0.60))),
    ]
    sun_obj.rotation_mode='QUATERNION'
    keys=keyframes_set(6)
    for f in keys:
        u=(f-1)/1439.0; dirv,en,color=_table_interp(sk,u); vec=Vector(dirv).normalized(); ray=-vec; quat=ray.to_track_quat('-Z','Y');
        sun_obj.rotation_quaternion=quat; sun_obj.keyframe_insert(data_path='rotation_quaternion',frame=f)
        ld=sun_obj.data; ld.energy=en; ld.color=color; ld.keyframe_insert(data_path='energy',frame=f); ld.keyframe_insert(data_path='color',frame=f)
    # camera-side sky sun disc and halo follow the same sun direction (Node socket keyframes)
    try:
        w=bpy.data.worlds.get('World_Bianjing');
        if w and w.use_nodes:
            nt=w.node_tree; comb=[n for n in nt.nodes if n.type=='COMBXYZ'];  # Blender 5.3 identifier for ShaderNodeCombineXYZ
            for cb in comb:
                for f in keys:
                    dirv,en,color=_table_interp(sk,(f-1)/1439.0); vec=Vector(dirv).normalized();
                    for i in range(3): cb.inputs[i].default_value=vec[i]; cb.inputs[i].keyframe_insert(data_path='default_value',frame=f)
    except Exception as ex:
        print('WORLD_SUN_KEYFRAME_SKIP',repr(ex))
    # world fill left static: animated BG strength also dimmed the camera sky; sun energy/colour carries the day arc
    # (BG_C camera strength 1.0 and BG_L lighting fill 0.58 are set in setup_world)
    return len(keys)

def setup_cinematic_master():
    print('ANIM water',animate_water(),flush=True)
    print('ANIM cloths',animate_cloths(),flush=True)
    print('ANIM boats',animate_boats(),flush=True)
    print('ANIM lamps',animate_lamps(),flush=True)
    print('ANIM smoke',animate_smoke(),flush=True)
    print('ANIM leaves',animate_leaves(),flush=True)
    print('ANIM light keys',animate_lighting(),flush=True)
    cam,labels,defs=make_camera_animation(); print('ANIM camera frames',1440,flush=True)
    refs=make_reference_cameras(); bpy.context.scene.frame_set(1)
    return {'camera':cam.name,'shot_labels':labels,'refs':[o.name for o in refs]}
