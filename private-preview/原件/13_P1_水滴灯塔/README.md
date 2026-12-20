# 倒着下的雨 / Rain Falling Backwards

**8 秒 · 16:9 · 24 fps · 192 帧无缝循环**  
Blender 5.3.1 · EEVEE · 固定随机种子 20260117 · Geometry Nodes 周期运动

---

## 1. 交付物

| 文件 | 说明 |
|---|---|
| [rain_loop.py](</Users/yang/Downloads/水滴灯塔/rain_loop.py>) | 可独立运行的 Blender Python 脚本：建场景、装 GN 动画、渲染预览/成片/校验 |
| [rain_loop.blend](</Users/yang/Downloads/水滴灯塔/rain_loop.blend>) | 已保存工程；时间线 1–192 帧，含 Compositor、灯光、相机、全部 Geometry Nodes 动画 |
| [animation_manifest.json](</Users/yang/Downloads/水滴灯塔/animation_manifest.json>) | 固定种子、每颗反向水珠的落点/相位/时长/高度/尺寸/涟漪半径、雨层统计、状态摘要 |
| [preview/rain_loop_preview_2loops_960x540_24fps.mp4](</Users/yang/Downloads/水滴灯塔/preview/rain_loop_preview_2loops_960x540_24fps.mp4>) | **低清预览：960×540、24 fps、384 帧 = 连续两遍 8 s 循环（16.0 s）**，可直接看接缝 |
| [qa/seam_state_check.json](</Users/yang/Downloads/水滴灯塔/qa/seam_state_check.json>) | 第 1 帧与第 193 帧的逐对象几何 SHA-256 与相机状态；两者完全一致 |
| [qa/preview_seam_report.json](</Users/yang/Downloads/水滴灯塔/qa/preview_seam_report.json>) | 预览解码帧数/时长、循环起点像素对照、跨接缝帧差与未压缩探测帧的接缝运动检查 |
| [qa/preview_seam_strip.png](</Users/yang/Downloads/水滴灯塔/qa/preview_seam_strip.png>) | 接缝前后预览帧 #190–#195 连续对照图（#192 末帧 → #193 第二遍首帧） |
| [qa/raw_seam_strip.png](</Users/yang/Downloads/水滴灯塔/qa/raw_seam_strip.png>) | 未压缩探测帧 190–195 的实测接缝对照图（排除 H.264 噪声） |
| [qa/reverse_event_strip.png](</Users/yang/Downloads/水滴灯塔/qa/reverse_event_strip.png>) | 预览第 041–068 帧的 8 格动作分解：事件 #2 水珠从落点上升、金色涟漪由 0.55 m 连续收到 0.01 m（向内收拢） |
| [frames/final_1920x1080/rain_0001.png … rain_0192.png](</Users/yang/Downloads/水滴灯塔/frames/final_1920x1080>) | **成片帧序列：1920×1080，仅第 1–192 帧**（第 193 帧为校验帧，不在序列内） |
| [final/rain_loop_8s_1920x1080_24fps.mp4](</Users/yang/Downloads/水滴灯塔/final/rain_loop_8s_1920x1080_24fps.mp4>) | **成片 MP4：8.0 s、24 fps、1920×1080、16:9**，由第 1–192 帧 PNG 编码，192 帧，无重复帧 |
| [qa/final_contact_sheet.png](</Users/yang/Downloads/水滴灯塔/qa/final_contact_sheet.png>) | 成片 8 格抽检联系表（第 001/025/049/073/097/121/145/169 帧，覆盖整个 8 s 周期） |
| [qa/final_qa_report.json](</Users/yang/Downloads/水滴灯塔/qa/final_qa_report.json>) | 成片 QA：192 张互异 PNG、全 1920×1080、无 0193；MP4 解码 192 帧 / 8.0 s / 24 fps / 1920×1080；首末帧对源 PNG PSNR 41.07/40.61 dB |
| [qa/verify.log](</Users/yang/Downloads/水滴灯塔/qa/verify.log>) | 最终 verify 运行日志：7 个动画对象逐项相等，32 spp 探测帧差异仅 4.2×10⁻⁵ |

辅助脚本：[qa_seam.py](</Users/yang/Downloads/水滴灯塔/qa_seam.py>)、[qa_final_check.py](</Users/yang/Downloads/水滴灯塔/qa_final_check.py>)、[run_preview.sh](</Users/yang/Downloads/水滴灯塔/run_preview.sh>)、[run_final.sh](</Users/yang/Downloads/水滴灯塔/run_final.sh>)、[run_verify.sh](</Users/yang/Downloads/水滴灯塔/run_verify.sh>)。

---

## 2. 规格与成片

- 帧率 24 fps（fps_base = 1.0），成片帧范围 **1–192**，时长 **8.000 s**，画幅 **16:9**。
- 循环验证帧 **193** 仅用于状态/像素校验，不进入成片、不进入 PNG 序列。
- 石头：湿青石板采用不规则错缝排布与倒角；前景/中景青石板上覆一片不规则镜面积水，带两处凹湾与 6 块露出水面的湿石板岛。
- 机位：固定不动，高度仅 **0.34 m**；CAM_Main 位于 (0.12, -2.60, 0.34)，看向 (-0.05, 1.50, 0.42)，24 mm、f/3.0，焦点落在灯下水洼；积水/积水反光占画面下半部。
- 近处暖灯：(-1.45, 1.22) 铸铁灯柱与琥珀色灯罩；LGT_Lamp_Key(380 W) + LGT_Lamp_PoolSpot(1100 W) + LGT_Lamp_Fill(55 W)。
- 远处冷灰天光：石巷尽头的圆拱门后是 GEO_FarDawnVeil 冷灰渐变天幕，搭配 LGT_Dawn_Back(1250 W)、LGT_Dawn_Top(360 W)、LGT_Dawn_NearFill(180 W) 冷蓝灰补光。
- 调色：AgX · Medium High Contrast · exposure 0.55；Compositor Bloom 阈值 1.10、强度 0.45、尺寸 0.50（只让灯罩、反向水珠发光；金色涟漪保持细线）。

**成片文件（已导出）：1920×1080、EEVEE 32 spp、x264 CRF 17**

- PNG 序列：[frames/final_1920x1080](</Users/yang/Downloads/水滴灯塔/frames/final_1920x1080>) 下 rain_0001.png … rain_0192.png，共 192 张、全为 1920×1080 8-bit RGB、MD5 全部互异；第 193 帧不在序列内（qa_final_check.py 实测）。
- 成片 MP4：[final/rain_loop_8s_1920x1080_24fps.mp4](</Users/yang/Downloads/水滴灯塔/final/rain_loop_8s_1920x1080_24fps.mp4>)，3,279,328 bytes；解码实测 192 帧 / 24 fps / 8.0 s / 1920×1080 / H.264 High / yuv420p / faststart；首末帧对源 PNG 的 PSNR 41.07 dB / 40.61 dB。
- 实测耗时（本机 Apple M5 Pro / Metal）：预览 384 帧 385.7 s（1.00 s/帧）；成片 192 帧 **548.5 s（均 2.86 s/帧）+ 编码约 5.5 s**（总任务 554 s）。规格元数据见 [final/final_meta.json](</Users/yang/Downloads/水滴灯塔/final/final_meta.json>)。
- 预览为 960×540、EEVEE 24 spp、384 帧（两遍），3,891,406 bytes（385.7 s）——仅用于快速看运动与接缝；成片未混入任何预览帧或第 193 帧。预览映射见 [preview/preview_meta.json](</Users/yang/Downloads/水滴灯塔/preview/preview_meta.json>)。
- 可选运行参数：--width / --height / --samples 可覆盖；run_final.sh 已设为与成片一致的 1920×1080 / 32 spp / CRF 17。

---

## 3. 直接运行：后台命令

~~~bash
cd "/Users/yang/Downloads/水滴灯塔"

# A. 两遍循环低清预览（960x540，384 帧 = 16 s，24 fps，H.264）
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
  --python rain_loop.py -- --mode preview --width 960 --height 540 --samples 24 --loops 2

# B. 成片 PNG 1–192 + MP4（1920x1080，EEVEE 32 spp，x264 CRF 17；ffmpeg 由脚本自动查找）
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
  --python rain_loop.py -- --mode final-frames --width 1920 --height 1080 --samples 32 --engine eevee --crf 17

# C. 状态指纹 + 未压缩第 1/193 帧探测（960x540, 32 spp；不进成片）
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
  --python rain_loop.py -- --mode verify --width 960 --height 540 --samples 32 --engine eevee

# D. 抽检静帧
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
  --python rain_loop.py -- --mode still --frames 1,50,138 --width 960 --height 540 --samples 24
~~~

后台执行（日志落盘）：

~~~bash
nohup /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
  --python rain_loop.py -- --mode preview --width 960 --height 540 --samples 24 --loops 2 \
  > preview_render.log 2>&1 &

nohup /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
  --python rain_loop.py -- --mode final-frames --width 1920 --height 1080 --samples 32 --engine eevee --crf 17 \
  > final/render_final.log 2>&1 &
~~~

包装脚本：./run_preview.sh、./run_final.sh、./run_verify.sh；接缝 QA：python3 qa_seam.py。

---

## 4. 雨、反向水珠、涟漪、水面

### 4.1 固定相位公式（无缝的根本）

所有动画对象都用 Geometry Nodes 的 **Scene Time → Frame** 读当前帧，并把相位写成：

~~~
t   = (frame - 1 + period - phase) mod period
q   = t / period                       # 事件周期进度
p   = min(q / duty, 1)                 # 反向下落/涟漪进度，0→1
~~~

所有雨滴/水珠/涟漪的 period 都整除 192（16、24、32、48、64、96、192），积水波的时相直接用 2π·((frame-1) mod 192)/192。因此：

- 第 193 帧：frame-1 = 192 ≡ 0 (mod period)，所有对象的 t/q/p 与第 1 帧逐一相等；
- 第 193 帧只作为验证帧，scene.frame_end = 192；
- 所有雨滴的 phase 取 [1, period-1] 避开 0；反向事件发射帧避开 192/193；避免“接缝帧刚好回卷/新涟漪凭空弹出”，接缝两侧都是连续运动。

### 4.2 正常雨：远近两层严格区分

| 层 | 数量 | 颜色/材质 | 周期 | 速度 | 长度 | 可读特征 |
|---|---:|---|---|---|---|---|
| 近层·灯下暖雨 GEO_Rain_NearWarm | 10 | 蜂蜜金、灯下受光 | 16/24/32/48 | 0.94–5.06 m/s | 0.218–0.563 m | 近机位、较粗、长尾；弯曲水滴形，暖橙金 |
| 近层·冷雨 GEO_Rain_NearCool | 20 | 深青蓝、弱自发光 | 16/24/32/48 | 0.94–5.06 m/s | 0.218–0.563 m | 近机位、大、快、倾斜；青蓝 |
| 远层·冷雨 GEO_Rain_FarCold | 96 | 细、冷蓝灰、低发光 | 48/64/96 | 0.306–2.29 m/s | 0.101–0.278 m | 小而短、慢、密；深巷纵深处，DOF 微虚 |

- 所有正常雨 **向下** 运动；每颗都有自己的 x_top/y_top/z_top、period、phase、tilt（-0.11…+0.03 rad）、长度、粗细、instance_index。
- 3 个隐藏源网格 SRC_Streak_A/B/C 分别为细长尖尾、丰满泪滴头、针状长尾，均带不同弯曲系数；由 GeometryNodeCollectionInfo → Instance on Points (Pick Instance) 随机实例化，再 RealizeInstances。
- 不是整齐白线：倾斜角度、弯曲、尺寸、速度、冷暖、远近景深全部错开；相机内近层最多约 30 条、远层约 96 条，不均匀排列。

### 4.3 反向水珠：只在灯光照亮的水洼里，少量、上飞、各自不同

- **12 个落点** 全部位于暖灯水洼内（脚本断言 inside_puddle(..., margin=0.02) 为真），见 animation_manifest.json。
- 每颗水珠从自己的 (x0,y0,z0≈0.066) 出发，沿 x=x0+dx·p+arc·sin(πp)、y=y0+dy·p 略向灯心漂移/侧弯；
- 高度：z = z0 + lift · p · (1 + (ballistic-1)(1-p))，即“时间反演的重力上升”：多数 ballistic≈2，初速快、越飞越慢；较小的 ballistic≈1.3–1.5 更接近匀速/加速，速度各异；
- 尺寸包络：env = sin(πp)^0.9，出现→饱满→收束消失；size 0.034–0.105 m、stretch 1.5–2.1，水珠大小/长短明显不同；
- 材质 MAT_ReverseBead：蜂蜜金 Principled + 法线朝向驱动的发光强度（1.0→5.5），灯下产生金色光核与柔和光晕，但保留水滴形；
- 12 个事件周期 96/192 帧、时长 22–36 帧（0.92–1.50 s），共 16 次发射；平均并发 ≈2.3 颗、峰值约 5 颗（含接缝附近连续上升的 4 颗）。每帧并发由数据表确定。

| 事件 | 落点 (x,y) | 周期 P | 起始 phase | 时长帧 | 提升 lift (m) | 尺寸 size (m) | stretch | 涟漪起始半径 (m) | ballistic | 发射帧（1-based） |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | (-1.72, 0.35) | 192 | 8 | 30 | 0.55 | 0.044 | 1.8 | 0.42 | 1.70 | 9 |
| 1 | (-1.35, 0.55) | 192 | 22 | 22 | 0.82 | 0.070 | 1.6 | 0.34 | 2.00 | 23 |
| 2 | (-0.65, 0.85) | 96 | 40 | 28 | 1.20 | 0.092 | 2.1 | 0.55 | 1.45 | 41, 137 |
| 3 | (-1.55, 1.10) | 192 | 52 | 34 | 0.68 | 0.052 | 1.9 | 0.40 | 1.90 | 53 |
| 4 | (-0.90, 1.30) | 96 | 66 | 30 | 1.05 | 0.034 | 1.5 | 0.30 | 1.30 | 67, 163 |
| 5 | (-0.35, 1.45) | 192 | 80 | 24 | 0.90 | 0.105 | 2.0 | 0.62 | 1.55 | 81 |
| 6 | (-1.30, 1.80) | 192 | 180 | 36 | 0.72 | 0.062 | 1.7 | 0.37 | 2.00 | 181 |
| 7 | (-0.70, 1.90) | 96 | 88 | 31 | 1.35 | 0.048 | 1.8 | 0.48 | 1.50 | 89, 185 |
| 8 | (-1.75, 1.70) | 192 | 136 | 27 | 0.60 | 0.080 | 1.9 | 0.32 | 1.80 | 137 |
| 9 | (-0.25, 0.95) | 192 | 172 | 30 | 1.15 | 0.066 | 1.6 | 0.58 | 1.40 | 173 |
| 10 | (-1.05, 2.05) | 96 | 12 | 33 | 0.88 | 0.088 | 2.1 | 0.46 | 1.70 | 13, 109 |
| 11 | (-1.55, 0.25) | 192 | 177 | 28 | 1.00 | 0.038 | 1.5 | 0.36 | 2.00 | 178 |

### 4.4 涟漪：灯下反向水珠的内收金环 vs 普通雨的外扩冷环

- GEO_ReverseRipples（暖金）：每个反向事件在落点 (x0,y0) 同步实例化同一组 **2–4 条同心细圆环**（3 套 SRC_Rings_A/B/C）；半径随同一个 p 收缩：
  ~~~
  R(p) = rmax · (1 - p)^1.15   → 从 rmax 连续收拢到 0
  ~~~
  水珠上升越远，环越小、越靠近自己的落点；外环从 0.30–0.62 m 收至消失。
- GEO_NormalImpactRipples（冷蓝银，微弱）：8 个落点位于灯带之外的积水区（(0.45,-1.0)…(0.65,2.05)），短时 8–12 帧，半径 **外扩**：
  ~~~
  s(p) = sin(πp)^0.55 · [ rmin + (rmax-rmin)·p^0.75 ]   → 小→大→淡出
  ~~~
  它与向下雨滴、水面波动并存，强化“不是整段倒放”：同一水面上既有向内收的暖环（反向水珠），也有向外扩的冷环（正常雨打点）。
- 所有落点都已通过脚本来验证位于积水内。

### 4.5 积水水面运动

- GEO_PuddleWater（1441 个顶点）叠加 GN_PuddleWater_Shimmer 的周期 Z 位移：
  ~~~
  zoff(x,y,t) = 0.0040·sin(2.0x+1.25y+t)
              + 0.0026·sin(-1.35x+2.80y+2t+0.70)
              + 0.0014·sin(3.20x-1.90y+3t+1.35)
  t = 2π·((frame-1) mod 192)/192
  ~~~
- 水面是低粗糙度深色水材质（IOR 1.333、roughness 约 0.008–0.038、Coat 0.35），主要反射暖灯高光、拱门天光与雨丝；灯下金色光斑和涟漪倒影随水波移动。
- 水洼轮廓由平滑极坐标函数 + 两处前景凹湾 + 朝灯池的凸出构成；露出水面的 6 块湿石板岛打破“整块镜面”，保留青石质感，避免画面下半部只是一片死水。

---

## 5. 无缝验证（第 1 帧 ↔ 第 193 帧）

1. **几何状态指纹** — 用 evaluated_get(depsgraph).to_mesh() 取出全部 7 个动画物体在 frame 1 与 frame 193 的求值顶点集合，按坐标排序后做 SHA-256；所有 7 个对象逐一相等，机位矩阵/焦距/f-stop 也相等；组合摘要：**b00001b29641e8b1d18f7dbf42bf7b3915a682b0f33bf3175a0bd2614d89b0c5**。详见 qa/seam_state_check.json。
2. **未压缩像素对照** — 24 spp 探测帧 qa/raw2_f0001.png / qa/raw2_f0193.png：RGB 平均差 9×10⁻⁶、亮度平均差 9×10⁻⁶，最大像素差 1/255，PSNR 98.6 dB；正式 verify（32 spp，qa/seam_probe_f0001.png / f0193.png）：RGB 平均差 4.2×10⁻⁵、最大差 1/255、PSNR 91.85 dB（仅极端少量像素 1 级抗锯齿舍入，截图肉眼无差）；证明“同一状态”。
3. **未压缩接缝运动** — 连续帧亮度差（0–255）：188→189: 1.396，189→190: 1.431，190→191: 1.396，191→192: 1.480，**192→193（接缝）: 1.537**，193→194: 1.424；接缝差分/相邻均值 ≈ **1.08**，处于正常逐帧变化内。修正前因相位 0 回卷，该值为 2.36；修正后已消除。
4. **预览文件** — 解码 384 帧、960×540、24 fps、16.0 s，H.264 High / yuv420p；循环 A 起点与循环 B 起点（解码帧 #001 vs #193，H.264 重编码噪声）PSNR 40.7 dB、RGB 平均差 1.475；解码跨接缝相邻帧亮度差 1.756，局部均值 1.311（比值 1.34，H.264 GOP 噪声）；详见 qa/preview_seam_report.json；qa/preview_seam_strip.png 与 qa/raw_seam_strip.png 可直接目视“末帧→下一遍首帧”的连续性。
5. **成片不含重复帧** — 成片只编码 1–192 帧；193 只在 verify / seam_state_check 中使用，不追加到 PNG 序列或成片 MP4。

---

## 6. 复现要点 / 脚本结构

- 入口：build_scene() 生成静态环境；build_animation(cols) 生成隐藏源网格、7 个动画 GN 对象与 .blend 元数据；main() 按 --mode 调度。
- **纯数据 API**：不使用依赖 UI 上下文的 bpy.ops 建模；mesh 创建用 bmesh/from_pydata，相机、灯光、材质均直接建数据块，适合 --background --factory-startup 无头运行。
- **源网格** 在 99_Generator_SourceMeshes/SRC_* 集合中，hide_render=True / hide_viewport=True；GN 的 CollectionInfo 按 instance_index 选 A/B/C 变体。
- **无外部贴图**：rain_loop.blend 自包含（程序化 shader、Emission、Compositor node group），可在 Blender 打开逐帧播放。
- **改参数**：SEED、WARM_LANDING_POINTS、REVERSE_SCHEDULE、NORMAL_RIPPLE_POINTS/NORMAL_SCHEDULE、雨滴生成区间、CAM_*、灯光能量集中在脚本顶部/数据区；改后重跑 --mode build/preview 会自动刷新 manifest 与接缝摘要。

---

## 7. 校验命令与日志

~~~bash
# 状态/静帧验证（写 qa/seam_state_check.json、qa/seam_probe_f0001/f0193.png）
./run_verify.sh

# 接缝量化 + 拼图（读取预览 MP4 + qa/raw2_f*.png）
python3 qa_seam.py

# 检查预览容器
FF=$(python3 -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())")
"$FF" -hide_banner -i preview/rain_loop_preview_2loops_960x540_24fps.mp4
~~~

日志/元数据：[preview/render_preview.log](</Users/yang/Downloads/水滴灯塔/preview/render_preview.log>)、[qa/verify.log](</Users/yang/Downloads/水滴灯塔/qa/verify.log>)、[final/render_final.log](</Users/yang/Downloads/水滴灯塔/final/render_final.log>)、[preview/preview_meta.json](</Users/yang/Downloads/水滴灯塔/preview/preview_meta.json>)、[final/final_meta.json](</Users/yang/Downloads/水滴灯塔/final/final_meta.json>)、[qa/final_qa_report.json](</Users/yang/Downloads/水滴灯塔/qa/final_qa_report.json>)。

> 注：qa/raw2_f*.png 是未压缩探测帧（960×540、EEVEE 24 spp），不是成片；qa/preview_extract_*.png 是从预览 MP4 解码的检查帧；成片 PNG 序列在 frames/final_.../ 中。
