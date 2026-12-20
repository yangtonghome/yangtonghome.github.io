"""ARACHNID studio: seamless cove floor, tracked softbox rig, camera and color pipeline."""
import bpy, math
from mathutils import Vector, Matrix
from arachnid_core import *

TX0 = 0.0
CAM_TARGET_Z = 0.40
CAM_DIST_HERO = 8.2
CAM_AZ = math.radians(CAM_AZ_DEG)
CAM_EL = math.radians(CAM_EL_DEG)
STUDIO = {}

def cam_offset(d=CAM_DIST_HERO):
    return Vector((d * math.cos(CAM_EL) * math.sin(CAM_AZ), -d * math.cos(CAM_EL) * math.cos(CAM_AZ), d * math.sin(CAM_EL)))

def make_area_light(name, rel_pos, energy, color, size_x, size_y, spread_deg=160.0, rig=None, target=None):
    ld = bpy.data.lights.new(name + "_data", "AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    ld.spread = math.radians(spread_deg)
    ld.use_shadow = True
    ob = bpy.data.objects.new(name, ld)
    COLS["ARACHNID_Lights"].objects.link(ob)
    ob.parent = rig
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.location = Vector(rel_pos)
    tc = ob.constraints.new(type="TRACK_TO")
    tc.name = "AimAtStudioTarget"
    tc.target = target
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"
    return ob

def build_studio(scene):
    # ----- seamless floor/backdrop: one large semi-matte plane, no horizon because all camera rays look downward -----
    n = 44
    lo, hi = -110.0, 110.0
    zf = -0.0025
    verts = []
    for i in range(n + 1):
        x = lo + (hi - lo) * i / n
        for j in range(n + 1):
            y = lo + (hi - lo) * j / n
            verts.append((x, y, zf))
    faces = []
    for i in range(n):
        for j in range(n):
            a = i * (n + 1) + j; b = (i + 1) * (n + 1) + j; c = (i + 1) * (n + 1) + j + 1; d = i * (n + 1) + j + 1
            faces.append((a, b, c, d))
    make_mesh("Studio_Floor", verts, faces, [MAT["Studio_Floor"]], col="ARACHNID_Studio", smooth=True, sharp=None, recalc=True)

    # ----- camera target / tracked lights rig -----
    cam_col = COLS["ARACHNID_Cameras"]
    light_col = COLS["ARACHNID_Lights"]
    target = bpy.data.objects.new("CTL_Cam_Target", None)
    target.empty_display_type = "PLAIN_AXES"; target.empty_display_size = 0.25
    cam_col.objects.link(target)
    target.location = (TX0, 0.0, CAM_TARGET_Z)
    rig = bpy.data.objects.new("CTL_LightRig", None)
    rig.empty_display_type = "CUBE"; rig.empty_display_size = 0.30
    light_col.objects.link(rig)
    rig.location = (TX0, 0.0, 0.0)

    # key = camera-left warm large softbox; fill = camera-right cool-neutral softbox; rim = amber grazing back edge; top strip; amber floor wash
    lights = [
        ("LGT_Key_Softbox", (-3.75, -3.10, 4.35), 300.0, (1.0, 0.82, 0.62), 4.2, 2.8, 170.0),
        ("LGT_Fill_Softbox", (4.45, -2.20, 2.90), 115.0, (0.85, 0.90, 1.0), 3.4, 2.4, 175.0),
        ("LGT_Rim_Amber_Back", (-1.65, 4.15, 3.55), 320.0, (1.0, 0.48, 0.20), 2.4, 1.3, 72.0),
        ("LGT_Rim_Warm_Back", (1.45, 4.45, 3.45), 135.0, (1.0, 0.75, 0.50), 2.4, 1.4, 82.0),
        ("LGT_Top_Strip", (0.0, 0.25, 6.0), 70.0, (1.0, 0.90, 0.80), 4.8, 3.2, 150.0),
        ("LGT_Floor_Warm_Wash", (-2.3, 6.1, 4.6), 170.0, (1.0, 0.55, 0.28), 7.0, 4.2, 118.0),
    ]
    for args in lights:
        make_area_light(args[0], args[1], args[2], args[3], args[4], args[5], args[6], rig=rig, target=target)

    # ----- hero camera: 70 mm, 3/4 front-right studio composition, slight physical DOF -----
    cd = bpy.data.cameras.new("CAM_Arachnid_Hero_data")
    cd.lens = CAM_LENS_MM
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 220.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 6.3
    cd.dof.aperture_blades = 7
    cam = bpy.data.objects.new("CAM_Arachnid_Hero", cd)
    cam_col.objects.link(cam)
    off = cam_offset()
    cam.location = target.location + off
    tc = cam.constraints.new(type="TRACK_TO")
    tc.name = "TrackStudioTarget"
    tc.target = target
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"
    scene.camera = cam

    # ----- warm neutral studio ambience -----
    world = bpy.data.worlds.new("ARACHNID_Studio_World")
    world.use_nodes = True
    nt = world.node_tree; nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (-200, 0)
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (120, 0)
    bg.inputs["Color"].default_value = (0.09, 0.060, 0.038, 1.0)
    bg.inputs["Strength"].default_value = 0.22
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    # ----- final color pipeline: AgX, restrained Fog Glow halo, Cycles high-quality defaults -----
    scene.render.engine = "CYCLES"
    scene.view_settings.view_transform = "AgX"
    for cand in ("AgX - High Contrast", "High Contrast", "AgX - Medium High Contrast", "Medium High Contrast", "None"):
        try:
            scene.view_settings.look = cand
            break
        except Exception:
            pass
    scene.view_settings.exposure = -0.25
    scene.view_settings.gamma = 1.0
    scene.display_settings.display_device = "sRGB"
    scene.render.film_transparent = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 35
    scene.render.use_compositing = True
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    c = scene.cycles
    c.device = "GPU"
    c.samples = 96
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.018
    if hasattr(c, "adaptive_min_samples"): c.adaptive_min_samples = 16
    c.use_denoising = True
    try: c.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    if hasattr(c, "denoising_input_passes"): c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(c, "denoising_use_gpu"): c.denoising_use_gpu = True
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 4
    c.transmission_bounces = 6
    c.transparent_max_bounces = 8
    c.sample_clamp_indirect = 10.0
    if hasattr(c, "use_light_tree"): c.use_light_tree = True
    try: scene.render.use_motion_blur = False
    except Exception: pass

    # 5.3 compositor node group for subtle optical glare (legacy scene.node_tree was removed)
    ct = bpy.data.node_groups.new("ARACHNID_Compositor", "CompositorNodeTree")
    scene.compositing_node_group = ct
    try: scene.use_nodes = True
    except Exception: pass
    ct.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ct.nodes.new("CompositorNodeRLayers"); rl.location = (-520, 0)
    gl = ct.nodes.new("CompositorNodeGlare"); gl.location = (-220, 0)
    gl.inputs["Type"].default_value = "Fog Glow"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = 1.10
    gl.inputs["Strength"].default_value = 0.22
    gl.inputs["Size"].default_value = 0.45
    gl.inputs["Saturation"].default_value = 0.85
    gout = ct.nodes.new("NodeGroupOutput"); gout.location = (120, 0)
    ct.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ct.links.new(gl.outputs["Image"], gout.inputs[0])
    STUDIO.update({"camera": cam, "cam_target": target, "light_rig": rig, "floor": bpy.data.objects.get("Studio_Floor")})
    return STUDIO
