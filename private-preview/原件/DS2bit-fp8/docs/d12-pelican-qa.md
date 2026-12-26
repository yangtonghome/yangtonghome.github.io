# 鹈鹕骑士 · PELI RIDE — 交付 QA

- 工作区：`/Users/yang/Documents/deepseek-harness/DS1测试10案例/D12--3D鹈鹕再测`
- 会话：`session-be5e6397-c49a-4b98-966a-d3a05ca5592a`（2026-12-26 10:27 → 13:25，Asia/Shanghai）
- 模型：`ds2bit-fp8h-tail`
- 交付文件：`pelican-ride-3d.html`（131,771 B，单文件）；展厅副本 `media/d12-pelican-ride-3d.html`
- 海报：`posters/d12.jpg`（1280×720，由真实页面抓取）
- 预览拼图：`docs/d12-pelican-contact-sheet.jpg`（三风格 + 氮气加速）

## 1. 核心实现核对

- 单文件 HTML / CSS / JS；仅通过 jsDelivr importmap 引入 Three.js r160 与 OrbitControls、EffectComposer、RenderPass、UnrealBloomPass、OutputPass、Reflector；无本地贴图或外部模型，其余全部为程序化几何与 Canvas 贴图。
- 鹈鹕：长喙 / 大喉囊 lofts、头 / 冠羽 / 身体、双翼及羽扇、双腿与蹼足、飞行员墨镜、皮夹克 / 花衬衫、棒球帽、围巾；自行车：车架、轮毂、辐条、车把、把立、前灯、车铃、曲柄、踏板、链条与飞轮。
- 三风格：赛博朋克（暗黑雨夜、Reflector 湿路面 + 车道 / 积水 shader、双排霓虹楼 + 远景天际线、Canvas 窗户、霓虹招牌、青 / 洋红雨丝、青 / 洋红轮廓光、Bloom）；迪士尼（蓝天落日、着色器海面 / 浪花 / 金反光列、木板栈道、立柱灯球、绳索栏杆、InstancedMesh 云与帆船、暖 bokeh、暖主光 + 天光阴影、无 Bloom）；潮玩盲盒（橙紫渐变摄影棚、Shadertoy 式天穹 / 地面、悬浮展示台与阴影、三点柔光箱、气泡、磨砂黏土 × 高光 PVC 撞色、三点布光）。
- 踩踏与联动：`phi = -distance / (WHEEL_R × 1.8)`，右踏板 `BB + (CRANK_R cos φ, CRANK_R sin φ, +0.23)`，左踏板相位 `φ + π`；车轮 `rotation.z = -distance / WHEEL_R`；`ankle = pedal + (0, 0.11, 0)`、脚底局部 `y = -0.09`，故脚底恒为 `pedal.y + 0.02`；闭式 IK 膝盖朝前；bob 驱动髋 / 肩；围巾 ribbon 波浪；车轮 / 曲柄同速联动。
- 特技：Space / 按钮翘头，`rigRoot` 绕轮轴支点旋转，后轮火花从接地点发射；Shift / 按钮氮气，FOV `48 + 25×boost + 1.4×wheelie`（竖屏起点 60），3D 速度线 + CSS 径向速度线 + 双喷口彩色尾迹。
- 交互：三风格按钮与 1 / 2 / 3 键；Space / Shift 点按与按住；HUD 摇杆；鼠标 / 触屏拖拽环绕、滚轮 / 双指缩放、双击复位；原生 / 页面内全屏由展厅提供；短窗紧凑 HUD。

## 2. 浏览器实测（Chrome 159 无头，Metal / GPU 开启）

- **帧率**：1440×900、DPR 1.5 下赛博初始 / 迪士尼 / 潮玩 / 回到赛博 / 氮气+翘头组合 / 恢复，均 **60.0–60.2 fps**；手机 390×844（DPR 2，渲染 DPR 1.5）**60 fps**。风格切换后短暂着色器编译，之后稳定 60 fps。
- **错误**：三风格、特技、移动端、直接无 debug 打开均无 console error / warning，无 pageerror。
- **踩踏**：连续 50 帧 trace 的 `|footSoleY − pedalTopY|` 最大 **1.11×10⁻¹⁶ m**；`auditPedals()` 12 相位 `ok=true, direction=true, contactError=0, maxLegError=0, kneesForward=true, reachOk=true`。
- **特技**：Space 轻点后 0.35 s 与 1.25 s 时 wheelie 0.97 → 1.00，1.35 s 保底后释放并回落；Shift 轻点 0.4 s 时 boost 0.96 / FOV 69.8，之后回落至 0；按住 Shift 时 boost=1、speed=8.50 m/s、FOV=73.00、氮气粒子 drawRange 206、CSS 速度层 opacity 0.72；按住翘头按钮时 wheelie=1、火花粒子 104；组合时 FOV≈74.4、速度约 27 km/h。
- **风格 / 键盘 / 复位**：Digit2 / Digit3 切换到达迪士尼 / 潮玩且 aria-pressed 正确；双击复位相机回 (3.7,3.0,6.6)、距离 7.57；OrbitControls 拖拽后方位变化，滚轮后距离由 7.57 → 5.74。
- **移动端**：390×844 无横向溢出，品牌面板与遥测无重叠，HUD 完整；触屏点按风格与翘头生效；短窗口 1120×630 与 368×207 无面板重叠，自动隐藏多余 UI、缩小 HUD、短焦构图使整只鹈鹕与车轮在 HUD 上方可见。

## 3. Blender 姿态参照与机械校验（独立子任务）

- 实际运行 Blender 5.3.1（DSH `blender_project` + `blender_script(run_headless, wait=true)`），工程 `Pelican · Dusk Cruiser 姿态参照`（id `ddd979a0-850a-48cc-a7c9-0f2797517102`），EEVEE 64 spp + AgX 渲染；DSH QC-3D **score 100 / Grade A / issues []**（145 meshes / 7 lights / 3 cameras / activeCamera `CAM_Main`）。
- 8 相位方向：φ 每相位 −45°，共 −360° → 从 +z 右侧看顺时针；齿轮比 1.8，1 曲柄圈 = 1.8 轮圈 = 5.65487 m。
- 全周 720 组腿部：`unreachable=0`；髋–踝距离 0.5999–0.9397 m（腿链 0.11–1.03 m）；最大伸展 91.2%（余量 90.3 mm）；膝角 70.3°–131.4°；膝前移 0.196–0.401 m 恒正。
- 8/8 相位：脚底最低 Z − 踏板顶面最高 Z ≤ **0.00006 mm**（k=2/6 精确 0）；踝丘质心 − (踏板 + (0,0.11,0)) ≤ **0.00364 mm**；脚底 / 踏板倾角 ≤0.02°；接触面 150×110 mm。
- 8/8 相位 BVH 穿插 **0/0**；最小净距 车架非链区 **10.14 mm**（k=0/4）、链区 **14.54 mm**（k=3）；脚↔链区侧向 37.5 mm、踏板平台↔链区 42.5 mm。
- 交付：`blender-pose-preview.png`、`blender-pose-side.png`、`pelican_pose_ref.blend`、`pelican_pose_ref.py`、`pelican_pose_validation.json`、`blender-pose-report.md`（均在工作区 `design/`；主预览 / 报告 / 校验数据另收进 `docs/d12-*`）。

## 4. 展厅线上复核（2026-12-26 13:41–13:46 Asia/Shanghai）

- 线上展厅：`https://yangtonghome.github.io/private-preview/DS2bit-fp8.html` HTTP 200 / 110,008 B，sha256 `f6ba2724a9f3…` 与本地一致；入口页 HTTP 200 / 38,852 B，sha256 `5bc663a5b805…` 与本地 `gate_new.html` 一致。
- 12 cards / 12 chips，num 01–12；初始选中 01《鹈鹕骑士 · PELI RIDE》，效果在上、Prompt 在下（`viewer.top < brief.top`），Prompt 折叠 1,026 字符。
- iframe 实际加载线上 `media/d12-pelican-ride-3d.html`（131,771 B，HTTP 200）：`ready=true`、`loadError=false`；1600×900 展厅视口下 iframe 1118×628，紧凑 HUD 高 102 px，brand / telemetry / HUD 无重叠；无 console error / warning。iframe 内切换迪士尼、按住氮气：dataset=`disney`、按钮 live、状态「氮气 NITRO」、CSS 速度层 opacity 0.719；展开 Prompt 后 1,026 字符。
- 自动巡游默认开启，12 s 后从 01 轮到 02；点击 chip 停止；02 Rally 的 Prompt 也在视频下方（`promptFirst=false`）、viewer 加载正常；切回 01 正常。全屏观看后 stage 1600×900，iframe 就绪且完整 UI 无重叠，Esc 正常退出。
- 手机 390×844：无横向溢出；初始 01 为效果在上、Prompt 在下；iframe 366×205 就绪，紧凑 HUD 高 67 px，品牌 / 遥测隐藏、无重叠；无错误。
- 6 个 D12 资产 URL 全部 HTTP 200（HTML、海报、接触表、QA、Blender 报告、姿态预览）；GitHub master 提交：`dc3cf3617a` HTML、`beb51459c0` 海报、`2067d9460c` docs、`28cba74a4e` README、`85db4012bd` 入口页、`9c6fa90d4b` 主页面。

## 5. 如实边界

- Blender 是姿态、碰撞与 IK 参照，不是网页运行时的渲染器；网页为 Three.js 实时程序化实现。关键踩踏协议一致；踏板 / 曲柄横向位置由 Blender 的 ±0.205 / ±0.120 m 略加宽到网页的 ±0.23 / ±0.135 m 以扩大避让；脚长、身体轮廓、冠羽等为网页风格化简化。
- 画面为风格化实时 3D，非摄影实拍；Three.js 经 CDN 加载，首次加载需联网；加载遮罩与 CDN 失败 / WebGL 初始化失败提示已实现。
- 60 fps 为测试机无头 Chrome + GPU 的结果；不同设备 / 浏览器可能不同。
