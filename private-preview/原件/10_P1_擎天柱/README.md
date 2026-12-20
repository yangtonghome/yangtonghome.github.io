# 擎天柱 · 余烬信号 / EMBER SIGNAL — 源码与重建运行手册

## 定位与输入边界
- 工作目录：`/Users/yang/Downloads/擎天柱`。任务启动时工作区为空；本次会话**没有收到8张参考帧文件**，只收到任务文本列出的8个时间锚点（Paramount 006/018/029/048/102/123s，ILM 080/088s）。因此本片是依据文字锚点与造型要求做的原创程序化3D制作，**不做像素级对照、不声称逐帧还原或还原度百分比**。
- 长头卡车造型（红驾驶室、蓝卧铺、红蓝火焰清漆、竖格栅、双烟囱、保险杠、油箱、车灯）与人形造型（分体胸窗、蓝核、蓝冠盔银面罩蓝眼、肩甲、金铜腹肋、可动指节、6轮、腿甲靴足等）均用 `bmesh` 程序化生成；内部连接/尺寸/避让轨迹/暂存角色标为推断/设计。
- 全部装配、关键帧、事件、标题由 `scripts/ember_spec.py` 与 `scripts/ember_rig.py` 求值；没有读取或下载外部3D模型/图片。

## 工具链与绝对路径
```bash
cd /Users/yang/Downloads/擎天柱
BL='/Users/yang/Downloads/擎天柱/.tools/apps/Blender-4.5.4/Blender.app/Contents/MacOS/Blender'
PY='/Users/yang/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3'
FF='/Users/yang/Downloads/擎天柱/.tools/py/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1'
FP='/Users/yang/Downloads/擎天柱/.tools/npm/node_modules/.pnpm/ffprobe-static@3.1.0/node_modules/ffprobe-static/bin/darwin/arm64/ffprobe'
NODE='/Users/yang/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/node/bin/node'
```
Blender 使用4.5.4 LTS；不使用系统 `/Applications/Blender.app`（5.3.1）。FFmpeg 为7.1（imageio-ffmpeg自带二进制）；ffprobe-static 3.1.0。

## 重建步骤（已实际运行）
```bash
# 1) 程序化纹理 (无外部素材)
$PY scripts/generate_textures.py

# 2) 最终 .blend (49根装配 / 46材质构造→保存重开保留44 / 81 actions / 24fps烘焙)
$BL --background --factory-startup --python scripts/build_ember_signal.py -- --stage final

# 3) 灰模QC阶段 (替换英雄材质为MAT_Clay_QC_Silhouette，几何/动画不变)
$BL --background --factory-startup --python scripts/build_ember_signal.py -- --stage clay
$BL --background --factory-startup --python scripts/render_review.py -- --blend "$PWD/renders/review/clay_pass/clay_scene.blend" --frames 104,300,357,419,480,601 --outdir "$PWD/renders/review/clay_pass/final_v15" --prefix clay_v15 --samples 16

# 4) 结构/速度/相机审计 -> assembly_manifest.json, docs/audit_report.json
$BL --background --factory-startup --python scripts/audit_blend.py

# 5) 6Hz 密集碰撞审计 -> docs/collision_report.json（v15：289帧/非预期14事件4对；残余如实列明）
$BL --background --factory-startup --python scripts/collision_audit.py -- --step 4 --out docs/collision_dense_final.json
$BL --background --factory-startup --python scripts/collision_diag.py -- --frames 417,429,489,509 --only-unexpected --out docs/collision_diag_final_residual.json
python3 scripts/make_collision_report.py

# 6) 正式全帧渲染：1152帧，1280x536 RGB8 PNG，24fps，EEVEE 32spp，AgX+Compositor
# 4块并行（已实际跑：1-288 / 289-576 / 577-864 / 865-1152）；也可单进程跑全片（约40-50min）
$BL --background --factory-startup --python scripts/render_frames.py -- --start 1 --end 288 --outdir "$PWD/renders/frames" --samples 32
$BL --background --factory-startup --python scripts/render_frames.py -- --start 289 --end 576 --outdir "$PWD/renders/frames" --samples 32
$BL --background --factory-startup --python scripts/render_frames.py -- --start 577 --end 864 --outdir "$PWD/renders/frames" --samples 32
$BL --background --factory-startup --python scripts/render_frames.py -- --start 865 --end 1152 --outdir "$PWD/renders/frames" --samples 32

# 7) 标题层 + 标题淡入/淡出 + 尾部渐暗 (47.2->48.0, 保留亮度因子0.22，非黑帧)
$PY scripts/composite_titles.py --raw-dir renders/frames --out-dir renders/frames_overlay --start 1 --end 1152

# 8) H.264/AAC 编码
$FF -y -framerate 24 -i renders/frames_overlay/frame_%04d.png -i audio/ember_signal_audio.wav \
  -map 0:v:0 -map 1:a:0 -c:v libx264 -profile:v high -preset slow -crf 16 -pix_fmt yuv420p \
  -r 24 -c:a aac -b:a 320k -ar 48000 -ac 2 -movflags +faststart -t 48 -shortest \
  -vf 'format=yuv420p' "$PWD/擎天柱-余烬信号.mp4"

# 9) 独立全量核验
$PY scripts/verify_video.py
$PY scripts/verify_audio_alignment.py
$NODE scripts/run_playback_check.mjs
```
（说明：最终blend的phase_window文本元数据已同步为v15窗口；几何/动画/相机/材质未改。`scripts/make_collision_report.py`汇总`docs/collision_dense_final.json`与子件诊断，产出最终`docs/collision_report.json`。）

## 时间表与镜头
- 帧映射 `t=(f-1)/24`，f=1..1152，48.000s，24fps，1280×536（2.388:1）。
- 镜头：S_A 1-120；S_B 121-162；S_C 163-198；S_D 199-220；S_E 221-240；S_F 241-600（10-25s一镜到底）；S_G 601-744；S_H 745-888；S_I 889-1008；S_J 1009-1152。镜头焦距36–48mm，f/2.8–4.6；切镜仅发生在帧121,163,199,221,241,601,745,889,1009。
- 进度 `progress01=3x²-2x³`，x=(t−10)/14.8；25/50/75%约帧357/419/480；25s定格。
- 标题：amber小标+发光白`EMBER SIGNAL`(DIN Alternate Bold 46px，tracking11，宽425.5px)+`OPTIMUS PRIME`(AvenirNext Medium 26px，tracking9，308.5px)+`HAWTHORN TERMINAL / 07`(17px，tracking5，330px)，位于右侧x≈812–1245、y≈130–282羽化深色带；淡入42.35–43.70s，保持至46.70s，淡出46.70–47.55s；尾暗47.20–48.0s（factor1→0.22）；不压头/面/喷字。
- 46条EVENTS在v15中按实测里程碑**重定时**（原audio已由audio-director按新版EVENTS重生成；TITLE/TAIL/旋律结构/seed不变）：胸窗枢轴12.50、后轮高舞台13.55、前桥外桥落位11.45、头提取18.45、肩轴19.05、肘锁19.50、手释放19.80、后轮入髋24.05等。

## 已知局限/残余穿插（如实声明）
- 安全编排迭代后将6Hz采样下非预期穿插从v7的257事件/38对降到v15的14事件/4对（289个采样帧）：
  - ChassisFrame↔Foot_L/R：帧489,493,497,501,505,509（t≈20.33–21.33s），底盘远后倾转轨扫过折叠脚跟/脚背/鞋底/趾罩，最大140/136相交面对；未消除。
  - ChromeGrille↔AbdomenArmor：帧429（t=17.833s）1帧，636相交面对；未消除。
  - ChassisFrame↔Pelvis_Hip：帧417（t=17.333s）1帧，82相交面对；未消除。
- 最终锁定阶段（帧510–1152采样；尤其25–48s英雄保持）**无未预期对相交**；上表残余均在过渡中，不是刻意保留的关节嵌合。允许清单中的机械接触单独统计（3182事件；如肩轴/上臂、前臂/手、骨盆/大腿、膝/胫、胫甲/胫、烟囱/折肩甲、卡车前桥/前轮毂杯等），不当作“穿模”。
- 审计为6Hz采样（每4帧+1152），**不是全1152帧连续证明**；两采样间瞬时接触可能漏检。报告不写“无穿模/零穿插”，只写所测范围内事实。
- staging视觉妥协：为避免穿模，前桥、油箱、烟囱、后轮组在14–24s部分阶段被置于左侧外舞台（画面中短暂“分件悬停”），这是设计性分解/安全车道，非最终造型；25s全部收齐。
- 输入边界：无参考图文件、无像素对照；几何/内部连接推断，镜头/标题/灯光/音效设计。音频只做数值/结构/对齐核验，未做主观监听；浏览器播放为headless Chrome真实HTMLVideoElement（muted以满足自动播放），不是解码层替代。
- 环境几何（地板/墙体）不在此装配对碰撞审计内；渲染中进行了接地/构图目视QC。

## 交付路径
- `ember-signal.blend` — 最终49装配绑定/烘焙工程（重建后）。
- `擎天柱-余烬信号.mp4` — 48.000s H.264/AAC成片。
- `验收记录.md` — 实测证据汇总。
- `assembly_manifest.json` / `docs/audit_report.json` / `docs/collision_report.json` / `docs/video_verify.json` / `docs/audio_alignment.json` / `docs/playback_report.json`。
- `renders/keyframes/`（最终合成关键帧）、`renders/review/`（灰模/材质/标题/播放质量审片证据）。