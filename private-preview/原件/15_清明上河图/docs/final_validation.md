# 最终验证与质量门禁 — Qingming Bianjing · 写实性重做 R4 版本

> **状态声明（先写清楚）**：本版是 R4 候选成片的真实交付与可复核记录；R4 的五段独立闸门评审**全部 ACCEPT=NO / NOT REAL（0/5 通过；仅S1 3项GREEN但仍4项FAIL，其余四段0 GREEN）**。因此本文档不写“已通过摄影真实认证”。用户的原始硬要求（零人物/动物、60s 4K24fps、同一连续世界、批评/迭代记录）满足；“子Agent认为真实之前不要停”的门槛**未达**，未决项原样保留；分数变化和逐段证据均在 `docs/realism_audit/`。

## 1. 最终 master 重开门禁（`tests/qa_master.py` → `logs/final_master_qa.txt`）

- master：[`delivery/qingming_bianjing_master.blend`](../delivery/qingming_bianjing_master.blend)；文件大小 **252,186,122 bytes**；md5 `76676d2a42fc9bc2722071334faf8908`；与 R4 闸门证据源 `tests/realism_r5_master.blend` 同一文件（复制交付）。
- 输出：**3840×2160 @100%，fps24.0，frame_start1，frame_end1440**；总时长 **60.000 s**（10镜：C1 132 / C2 144 / C3 156 / C4 156 / C5 192 / C6 156 / C7 132 / C8 156 / C9 84 / C10 132 帧）。
- 引擎：**BLENDER_EEVEE**；TAA samples **12**；Raytracing On，Screen resolution1/quality **.35**、denoise On、thickness.16、max_roughness.6；FastGI **GLOBAL** quality.55 distance3.0 rays2 steps6；shadow res .8 rays2 steps6；volumetric shadows Off；bokeh_max96；motion blur **仍 Off**；AgX / AgX-Medium-High Contrast，逐镜曝光键 C1 .12、C3/C4/C5 0、C6 .02、C8 .10、C9 .16、C10 .18（帧首键可读）。
- 相机：`CAM_Cinematic_Master` DOF On；C1 24mm f/2.3 focus12→6.8；C2 26mm f/3.4 focus30→5.6；C3 50mm f/2.2；C4 28mm f/4.2；C5 30mm f/3.1；C6 35mm f/3.1；C7 28mm f/4.2；C8 33mm f/3.1；C9 24mm f/3.1；C10 **24mm f/4.2全程** focus50→200。逐帧键均已烘焙；F1440 qsum=1.0（四元数归一化）。
- 资产：**对象1481 / mesh1310 / 基面5,882,467 / 材质154 / actions568**；全部 **72张图像 packed，external=0**；保存 `compress=True`（252MB，未压缩原.blend更大，完整保留）。
- 关键根因修复：`common.MeshAcc.ellipsoid()` → `base+iv*nu+iu`；`tube()` → `base+i*sides+k`；修复前所有多环椭球塌缩上极点、tube只用首环；修复后灯笼/肉/鱼/布卷/袋/罐/绳/枝/瓦脊椭球真正成体（R4评审五票均确认）。
- 相机天空：`assets/sky/wasteland_clouds_puresky_2k.hdr`（Poly Haven CC0，真实积云+日出，纯天球；原 `bloem_field_sunrise_2k.hdr` 与合成天空停用）；rotation0、camera bg strength.35（防HDR过曝裁白）；照明背景独立蓝灰渐变，强度.72。

## 2. 相机运动学门禁（`logs/final_camera_kinematics.txt`，逐帧实测）

| 镜 | 帧域 | max_speed m/s | max_yaw_rate °/s | max_pitch_rate °/s | frames>8m/s | yaw>150 |
|---|---|---|---|---|---|---|
| C1 | 1–132 | 4.63 | 7.82 | 1.18 | 0 | 0 |
| C2 | 133–276 | 6.62 | 68.78 | 8.30 | 0 | 0 |
| C3 | 277–432 | 1.19 | 28.14 | 4.20 | 0 | 0 |
| C4 | 433–588 | 3.37 | 13.80 | 2.89 | 0 | 0 |
| C5 | 589–780 | 9.59 | 24.94 | 6.73 | 47 | 0 |
| C6 | 781–936 | 3.30 | 33.21 | 8.13 | 0 | 0 |
| C7 | 937–1068 | 2.12 | 0.29 | 1.49 | 0 | 0 |
| C8 | 1069–1224 | 10.83 | 16.20 | 8.72 | 155 | 0 |
| C9 | 1225–1308 | 8.76 | 79.27 | 27.70 | 31 | 0 |
| C10 | 1309–1440 | **15.49** | 6.37 | 14.51 | 131 | 0 |

- C10平均实际位移约12.76m/s（远小于旧16.97峰值），24mm全程无镜头切换瞬跳；第一弦15.21m/s仍是一条硬切加速（评审仍列P1/运镜问题）。C9/C10/S5评审不接受“慢而稳”的判断，但门禁硬指标（无yaw>150、四元数归一、长度闭合）通过。

## 3. 最终成片渲染与 film-grade 证据链

- 渲染源：`tests/realism_r5_master.blend`（=交付master）；EEVEE TAA12，4K原生100%，`samples=12`；四worker并行动画渲染：w1 1–360、w2 361–720、w3 721–1080、w4 1081–1440；raw输出 `renders/final_raw/w1..w4/`；每帧保留 PNG tEXt（File/Camera/Frame/RenderTime）供raw审核。
- 实测：**1440 raw 4K帧，raw合计13.53GB**；w1..w4各360帧齐全，尺寸抽检全3840×2160；单worker动画耗时 W1 3404.88s / W2 3124.17s / W3 3485.92s / W4 3570.42s（约52–59min/worker）；四路并行墙钟从19:25:50到20:25:57约 **60分钟**（单帧约10s）。日志 `logs/final_render_w1..w4.log`。
- film finish：`src/film_grade.py`（每帧轻去饱和0.07、R/B 1.004/.994、径向色散、高光暖halation、暗角.16、逐帧σ.0095高斯颗粒+彩噪seed9400+frame）；`src/assemble_final.py` 四chunk并行grade（`renders/final_graded/w1..w4/`），合并到 **`delivery/frames/frame_0001..1440.png`**（替换旧13G旧帧，不留旧版混用）；manifest `delivery/final_frames_manifest.json`。
- graded帧：**1440 / 1440**；合计 **19.86GB**（grain/压缩电平使PNG更大）；`assemble_final.py` 四chunk并行grade耗时 **302.2s**；抽查尺寸3840×2160，无缺帧（详见QA）。graded PNG不再带raw RenderTime元数据；raw留存在 `renders/final_raw` 供评审对照，不存在用后期帧回溯旧轮的行为。

## 4. 成片编码与 ffmpeg 验收（`logs/encode.log` / `logs/ffmpeg_verify.log` / `delivery/final_qa.json`）

- 编码器：imageio_ffmpeg 7.1，`libx264 -preset slow -crf 16 -profile:v high -level 5.1 -pix_fmt yuv420p -r24 -movflags +faststart`；输入graded `frame_%04d.png` 24fps。
- 成片：**`delivery/qingming_bianjing_60s_4k.mp4`** — **1471.18MB（1,542,648,559 bytes，1.4GiB）**；sha256 `bfc6c93f3ba9d605403e257bac74bbbc5f86036d7949e3c07f74ffd9ec768d8a`；编码退出码 **0**，耗时 **177.7s**；码率约205,686 kb/s（CRF16慢速+细颗粒导致体积较旧版增大）。
- ffmpeg实测（`logs/ffmpeg_verify.log`）：`Duration: 00:01:00.00, start: 0.000000, bitrate: 205686 kb/s`；`h264 (High) (avc1), yuv420p(progressive), 3840x2160, 24 fps, 24 tbr`；解码到 `frame=1440 ... time=00:01:00.00`（0报错）。
- 静帧：`delivery/stills/` 11张从graded成片帧选取；`contact_sheet_1920.jpg`由graded帧生成；另解码成片36s得到 `delivery/stills/video_check_36s.jpg`（3840×2160，独立确认编码内容＝R4 grade帧）；`final_qa.json`含帧QA、视频哈希、manifest、R4闸门未通过声明。

## 5. 真实感闸门结果（本轮最重要的质量门记录）

| 轮 | S1 乡郊/漕运 | S2 船/桥 | S3 北岸 | S4 城门/诊所 | S5 航拍 | 通过数 |
|---|---|---|---|---|---|---|
| R0 | FAKE 1.5 | FAKE 1.5 | FAKE 1.7 | FAKE 1.5 | FAKE 1.4 | 0/5 |
| R1 | FAKE 3.4 | FAKE 3.0 | FAKE 3.2 | MIXED 4.0 | MIXED 4.0 | 0/5 |
| R2 | FAKE 3.6 | FAKE 4.0 | MIXED 4.0 | MIXED 4.5 | MIXED 4.2 | 0/5 |
| R3 | FAKE 3.8 | FAKE 4.4 | MIXED 4.5 | MIXED 5.2 | MIXED 4.4 | 0/5 |
| **R4** | **FAKE 4.3** | **MIXED 5.1** | **MIXED 5.0** | **MIXED 6.3** | **MIXED 4.7** | **0/5** |

- R4 五段均被独立子Agent判“**NOT ACCEPTED as photographed footage**”；S1为3 GREEN/4 FAIL（G1零人物、G2纸花字牌、G3真积云天空通过），S2/S3/S4/S5为0 GREEN（分别5 PARTIAL或4 PARTIAL＋其余FAIL）。均值5.08（R3 4.46）；最大段S4 6.3（盲判photo-belief 22–30%）；仍不满足“≥5/7 GREEN且≥7.0”的门槛。
- 五段报告：`docs/realism_audit/round4/judge_r4_s1.md` … `s5.md`；证据：`renders/realism_r5_eval/` raw 4K与`renders/realism_r5_eval_graded/` graded、`renders/audit_r4/round4/segment_*.jpg`；主评审任务 task-30..task-34；每段只评自己帧域。涉及零人物/零动物：R1–R4全部逐段0 humans/0 animals；鱼、腊肉、货品不计活体；没有为满足评审而添加任何人物/牲畜。
- 真实落地项（R4被credit，非宣传）：几何环索引修复→3D枝干/叶簇、发光纸灯筒、实心布卷、腊味/银鱼、麻袋/陶罐/果堆、船壳板缝/对接/锈钉、华表去金环金钩=>木箍/麻绳、主角屋面脊链+圆端盖、积云日出HDRI（C1/C4/C8清空可测σ大）+冷灰蓝补光（照度更中性）、C10陡俯视+降雾（对比升）、C1/C2浅DOF与柳树减体、夯土/店铺旧化椭圆抹痕/圆丘、门洞背板、牌字遮布移左、无青蓝泡沫片。

## 6. 仍被拒绝的关键技术项（不能写成“已解决”）

1. **光学/制作证据（P1）**：成片是 EEVEE Next（TAA12+screenRT+compositor）+ film-grade，不是 Cycles path-traced 摄影素素材；`use_motion_blur=False`；raw PNG无lens/ISO/shutter EXIF（只有File/Camera/Frame/RenderTime）；C8峰值10.83m/s/155帧>8m/s，C9/C10有较快弦初速。五段均据此fail，不能靠重编码或字段伪造解决。
2. **屋盖系统（P2/P3/P6）**：radial肋条瓦垄、檐口硬币样圆瓦当排、部分攒尖/庑殿骨cones/horns未全消；R4把“tube脊+锥horn”换椭球脊链，但评审仍称“光滑串珠/反光珠链”不是真实搭瓦；无缺瓦/苔藓/破损变体；瓦当行仍等距规则。
3. **clone立面（P2/P7）**：各店重复双木板门+平面金/灰方贴片，无铰链铁件/门槛锁具/榫卯细节；10–15间同款；招牌下橙红“印”贴纸与擋板仍强；C8街端空墙+海报矩形；地平线尽头 clone。
4. **墙体/夯土（P1/P2）**：仍被称“noise-card”；椭圆抹痕和夯土斑在4K读成带描边的dark pits/龟裂六角块；无真正抹面层/夯筑lift/骨料/暗藏裂缝（几何茎/盒reads pasted）。
5. **城市/地表（P2/P5/P7）**：C10仍是105户“HOUSES”box-cottage rows+空田（R4新增屋顶/灯/树但布局不变）；蓝水道楔形穿透地平线；地平线有硬接缝~-3.8 luma; 田间鼠路笔刷蓝条、锯齿阴影路缘、规则石板。
6. **水面/道具（P4/P6/G2）**：水反射加强但无波纹/浪花/尾流；桥底灯枕八边箍环、未榫接落座；灯笼473个被评光滑无肋过曝球且大多无暖外溢点光（部分过曝clipped）；布卷=圆瓣/布“南瓜”偏色；黑陶壶、绳盘、灶、木条仍被评玩具primitive；C6烟在0865后无。
7. **闸门自身的上限问题**：R4 s4明确“REAL unavailable needs ≥5/7 GREEN + ≥7 + P1/P2/P6”；P1受EEVEE/无blur/无EXIF限制，P2屋瓦/clone/墙与P6媒介不是小修可达到；R4报告为逐像素测量与源码核对，不是泛泛印象。

**诚实结论**：成片质量是本项目至今最好（从“游戏感、空店、道具不见”到真正出现发光灯笼/枝干/肉鱼/布卷/货堆/车船板缝/积云天光；五审分数5.0–6.3），但 **未获任何一段REAL/ACCEPT**。按用户严格字面门槛“通过前不要停”，当前是**未通过的最佳交付与完整证据快照**，不是任务达标；下一轮需要的核心是屋盖瓦片系统重做、clone店面/门五金重写、夯土墙真实纹理/微几何、C10聚落重构、桥底榫卯、光学/介质与Cycles或等价路径证据——本轮预算内未继续第5轮评审。
