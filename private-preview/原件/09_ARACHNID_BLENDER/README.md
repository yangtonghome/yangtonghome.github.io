# 09 · ARACHNID — Studio Exploration Mech（Blender 硬表面）

来源：`session-384455e1-ef5c-41fb-b355-53fb9e36ed6e` · `/Users/yang/Downloads/blender测试` · 2026-12-19 22:15–23:45 · 单会话直接交付（只有一条原始 Prompt，无追加追问）
DSH Blender 项目：`ARACHNID — Studio Exploration Mech` · UUID `1f5bffa3-2f9e-4fdd-b11c-5d1847ba7c1c` · 最终 revision 12 · 最后 QC-3D **100 / Grade A**（issues `[]`）

## 这是什么

一只紧凑的橙色/石墨色 **六肢工业硬表面探索机甲**：四条月牙甲行走腿 + 两条更小、灵活的机械手；圆形橙色传感器头 + 同心环主眼与辅助光学；黑色石墨中脊带、翻盖式舱盖、散热槽、铆钉/螺栓、波纹管线；拉丝钛活塞、机加工环轴承、橡胶足垫与克制的琥珀发光。约 48,400 m²（220 m × 220 m）的无缝暖色工作室、3 点+轮廓/洗地软箱灯、70mm 相机、DOF、AgX High Contrast 与轻 Fog Glow。

- 尺度：1 BU = 1 m；跨腿 **2.614 m** × 前后 **2.144 m** × 高 **1.241 m**；4 颗橡胶触点最低点 **Z=0**；地面平面 Z=−0.0025m。
- 场景：**528 objects** / 506 mesh datablocks / 10 collections / **170,404 triangles**（84,413 polygons）/ 17 已分配 PBR 材质 / 6 盏面积灯 / 1 相机 / 1 armature / 12 actions。
- 骨架：**40 骨**；4 条 2 骨 IK 行走链（world-planted ankle target + pole target）+ 16 FK 机械手骨；4 个 foot COPY_ROTATION；piston/cable/rotor/sensor 副运动骨。
- 步态：对角步态（FR+RL / FL+RR），period 0.55 s，stride 0.649 m，swing 0.25 s，加速后 v=1.18 m/s；241 帧（0–240）@24 fps，总 10.04 s；6 s 后相机停止跟随并缓回 0.10 m，机器人由步态自然走出画框，无淡出、无停顿。
- 结果显示：6.0 s 前 **100% 入画**；8.5 s 只剩 **8.6%** 尾部；9.5 s 与 10 s **0%**（空工作室暖色停留）。

## 文件索引

### 报告与数据

| 文件 | 说明 |
|---|---|
| `REPORT.md` | 完整生产报告（37 KB）：维度与落地、集合/物体/三角数、40 骨 rig、IK/FK、241 帧步态与相机运动、材质 8 轮、灯光表、QC/12 项缺陷修复、wall-clock、复现命令 |
| `qc_summary.json` | 本地几何/骨架/入画遥测：IK 最大误差 2e-6 m、foot orientation error 0、planted slide 0、min planted feet 2、0 个零着地帧、三角数、逐帧可见比例 |
| `dsh_project_state.json` | DSH 项目状态快照：UUID、rev12、settings（CYCLES 96 spp、lens 70mm、exposure −0.25、frame 1–241）、checkpoints、lastQC 100/A、artifacts |
| `README.md` | 本索引 |

### 可复现场景与脚本

| 文件 | 说明 |
|---|---|
| `arachnid.blend` | 保存的 Blender 5.3.1 场景（约 1.9 MB）：528 对象、40 骨 armature、17 材质、6 灯、1 相机、frame 0–240 @24 fps |
| `scripts/arachnid_build.py` | 纯 bpy build / rig / animation 入口，`Blender --background --factory-startup --python ...` 运行；import 下列六个模块 |
| `scripts/arachnid_core.py` | 1 BU=1m、几何 helper、PBR 材质库（17 assigned；Clay 只是 pass 0 占位） |
| `scripts/arachnid_body.py` | dome、黑脊带、凸板、4 hub、vents/hatches、紧固件 |
| `scripts/arachnid_heads.py` | 传感器外壳、石墨面罩、主眼/辅眼、光学、gimbal、底盘、腹部、后罩 |
| `scripts/arachnid_limbs.py` | 4 月牙行走腿、2 机械手、活塞、关节、脚与橡胶垫、波纹管、垂线 |
| `scripts/arachnid_studio.py` | 无缝地台、6 盏面积灯软箱 rig、70mm 相机、DOF、AgX、Fog Glow compositor |
| `scripts/arachnid_rig.py` | 40 骨、IK/FK、241 帧步态、相机编排、验证指标 |
| `scripts/dsh_arachnid_custom.py` | 115,527 字符单文件 DSH customScript（script rev11 / 最终 checkpoint12），已安全校验，可 headless 运行 |
| `scripts/render_final_still.py` | 最终 1920×1080 Cycles hero still |
| `scripts/render_animation_preview.py`、`scripts/encode_preview_video.py` | 241 帧 EEVEE PNG 序列与 H.264 MP4 编码 |
| `scripts/render_beauty_frames.py` | 5 张 1920×1080 Cycles 动画帧（f0048/0096/0144/0180/0204） |
| `scripts/render_contact_tiles.py`、`scripts/compose_contact_sheet.py` | 4 视角 QC 渲染与 PIL 拼图 |
| `scripts/eevee_test.py`、`lookdev_probe.py`、`exposure_probe.py`、其他 probe/debug 脚本 | 迭代期测试与调试记录，全部保留供追溯 |

### 最终渲染原件（`renders/`）

| 文件 | 规格 / 说明 |
|---|---|
| `renders/arachnid_hero_1920x1080.png` | **Cycles** GPU METAL，1920×1080，96 spp adaptive、OIDN、AgX HC、exposure −0.25、Fog Glow；25.68 s；约 2.25 MB |
| `renders/arachnid_qc_contact_sheet.png` | 精选 **4 视角 QC**，1920×1080：HERO 3/4、FRONT ELEVATION、REAR 3/4、TOP PLAN（EEVEE 工作室，PIL 拼图） |
| `renders/arachnid_qc_contact_sheet_dsh.png` | DSH 工作室 4 视图 artifact，1284×724，QC-3D 100/A（rev11）；DSH 还有 rev10 的 1284×724 与 rev7 的 644×516 clay sheet |
| `renders/arachnid_walk_preview_960x540.mp4` | **10.04 s / 241 帧 / 24 fps / 960×540 / H.264 yuv420p** EEVEE 预览 MP4，2,396,301 bytes；`PREVIEW_DONE 140.8`；无 fade；末尾空棚保留 |
| `renders/anim_beauty_f0048.png` | Cycles 1920×1080 美帧，frame48，t=2.0 s（起步） |
| `renders/anim_beauty_f0096.png` | frame96，t=4.0 s（巡航） |
| `renders/anim_beauty_f0144.png` | frame144，t=6.0 s（最后完整入画帧） |
| `renders/anim_beauty_f0180.png` | frame180，t=7.5 s（出框中，可见约 39.2%） |
| `renders/anim_beauty_f0204.png` | frame204，t=8.5 s（只剩尾部约 8.6%） |
| `renders/detail/01_sensor_optics.png` | 560×370 原生像素裁切：传感器光学/同心环主眼/辅眼/石墨面罩 |
| `renders/detail/02_shoulder_hub_and_crescent.png` | 500×390：肩部轮毂/环轴承/月牙甲/拉杆 |
| `renders/detail/03_leg_armor_piston_foot.png` | 590×780：腿甲分层/石墨缝/拉丝活塞/踝与脚 |
| `renders/detail/04_manipulators_and_claws.png` | 800×490：机械手/腕杆/掌/两钳指+中央拇指 |

![Cycles hero](renders/arachnid_hero_1920x1080.png)
![4-view QC](renders/arachnid_qc_contact_sheet.png)

### 建造流程证据（`workflow/`，全部保留）

| 文件 | 说明 |
|---|---|
| `01_clay_contact_sheet.png` | DSH neutral clay 四视角 QC（644×516，rev7，100/A）——色材质前的剪影/比例检查 |
| `02_first_geometry_rig_preview.png` | 首版 PBR/rig 集成 Cycles 预览（过亮基线，照明/金属未调） |
| `03_lighting_scale_v1.png` | 降低主/辅光并试构图（960×540） |
| `04_dark_metal_material_pass_v2.png` | gunmetal / graphite / orange 暗金属材质重调 |
| `05_final_roughness_emissive_tune_v3.png` | exposure −0.15 + coat/roughness 微调探针 |
| `06_first_eevee_walk_preview_f144.png` | 早期 EEVEE 行走预览 t6（960×540） |
| `07_iteration_eye_closeup.png` | 终版前的眼睛缺陷检查（660×510） |
| `08_iteration_hub_closeup.png` | 终版前的轮毂缺陷检查（660×420） |
| `09_pre_final_cycles_preview.png` | 月牙压平、眼环压暗后的终版前 Cycles 预览 |
| `10_dsh_studio_contact_sheet.png` | DSH studio 4-view 色彩 QC 拼图（1284×724） |

## QC 与修复摘要

- **DSH QC-3D**：最终 **100 / Grade A, zero issues**（528 objects；执行于 rev11 后 checkpoint rev12）；此前 rev5 为 **82 / B + 4 个 `FLAT_UNBEVELED_PRIMITIVE`**（四腿脚部紧固件），在 `add_bolts()` 全局加 1.5 mm chamfer + smooth shading 后重跑=100/A。Clay/Studio contact sheets 均 QC-3D 100/A。
- **本地遥测**（241 帧）：IK 最大 2e-6 m；foot orientation 0 rad；planted foot slide 0 m；最少 2 足着地；**0 个零着地帧**；采样 min Z=0.000；每帧 rigged mesh 86,326 点。
- **12 项关键修复**（详见 REPORT §8）：控制点插值 bug（±2.1m→±1.307m）；skinned mesh 不随 armature 平移（脚沉地/旋子脱离）；机械手触地 −0.0305m→抬高7cm 后 0；hero 构图；9.5s 尾部残留 3.5%→改步态/相机；foot orientation target bug；眼睛全白/不透→新 iris 开口+径向发光；hub 过 chrome→暗机加工轴承+琥珀 C 弧；腕/掌断连→加腕杆+领；过亮/苍白橙甲与弱拉丝金属→材质再调；DSH beauty 作业卡住；DSH 首次上传截断（51k/115k）。
- **渲染端**：Cycles hero 25.68 s；EEVEE preview 241 帧 140.8 s；5 个 Cycles 美帧总计 120.3 s；DSH `preview_still` beauty 作业约2分38秒停在94%、随后取消且无注册 artifact——最终 hero 与 5 帧用**同一个保存的 .blend** 经本地 headless Blender CLI 渲染，DSH QC、checkpoints 与两张 contact sheets 完整保留。

## 明确的限制（不要省略）

1. **造型偏差**：月牙上腿甲是平滑 lofted 凸壳 + 叠板 + 石墨缝，比参考中的硬朗、扁平切面刀片更圆润；轮廓、配色、六肢架构、轮毂轴承、光学与活塞逻辑忠实，但装甲表面语言不够棱角。
2. **动画质量分层**：完整 10s 预览是 **EEVEE 960×540**；仅 5 张 1920×1080 Cycles 帧是 beauty 级；完整 241 帧 Cycles 动画未渲染。
3. **DSH 运维事实**：above beauty stall/cancel；不要把它当作 DSH 渲染成功 artifact。
4. **原件包 vs 工作区**：为了预展/转发，本目录是**精选原件包**（约27 MB、50文件）；工作区里还有 `renders/walk_frames/`（241 PNG，132 MB）、`checks/`（39 测试图，约19.7 MB）、`ref_inspect/`（12 图）、`arachnid.blend1`、原参考图 `/Users/yang/Downloads/Fairy-RSI/blender-research/previews/spider_hero_refined.webp` 与 `spider_concept_sheet.webp`，未复制到本目录；MP4 已包含同一 241 帧动画。

## 从零复现（原会话命令）

```bash
cd '/Users/yang/Downloads/blender测试'
# 1) 建场景/骨架/动画/studio/QC（build 3.01s）
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python spider_run/scripts/arachnid_build.py
# 2) 最终 1920x1080 Cycles hero
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python spider_run/scripts/render_final_still.py
# 3) 10s EEVEE 预览 241 帧 + MP4
/Applications/Blender.app/Contents/MacOS/Blender --background spider_run/arachnid.blend --python spider_run/scripts/render_animation_preview.py
python3 spider_run/scripts/encode_preview_video.py
# 4) 五张 1080p Cycles 动画帧
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python spider_run/scripts/render_beauty_frames.py
# 5) 四视角 QC 拼图
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python spider_run/scripts/render_contact_tiles.py
python3 spider_run/scripts/compose_contact_sheet.py
```
（这些脚本按原会话的绝对路径写死工作区；移机时需把 `arachnid_*.py` 里的 `/Users/yang/Downloads/blender测试` 换成实际路径。）

## 预展里的放映方式

展示页中 09 不是静图卡片：点击进入后会打开一个**离线内联 viewer**（约 6.3 MB），7 个视图切换：
1. 主视觉（Cycles hero 1920×1080）
2. 行走 10s（EEVEE MP4，点击暂停/继续；Space 也可暂停）
3. 美帧 ×5（f0048/0096/0144/0180/0204，t=2.0/4.0/6.0/7.5/8.5 s）
4. 四视角 QC（可切换到 DSH 工作室拼图）
5. 细节 ×4（传感器 / 肩部轮毂 / 腿甲活塞脚 / 机械手）
6. 流程 ×10（黏土→首版→灯光/材质→眼睛/轮毂→终版前 Cycles→DSH 四视图）
7. 数据牌（QC-3D 100/A、170,404 tris、40 bones、2 µm IK、10.04 s，以及限制/运维备注）

viewer 内包含 hero、MP4、5 帧与 QC 均是压缩后的视觉副本；`renders/` 下的原件 PNG 保留无损版本。原会话的 walk_frames PNG 序列与 checks 等未内嵌，以免单页过大。
