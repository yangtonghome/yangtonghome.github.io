# 15_清明上河图 · 原件包说明

来源：`session-f1119477-3b03-47ee-b4ca-c6a7646a22f2` · `/Users/yang/Downloads/清明上河图` · 2026-12-20 10:11–20:37。
展示页样例编号 **15**；标题《清明上河图 · 北宋汴京长卷（60s 4K）》；类别 Blender 3D · 4K 60s 写实长卷。

## 规格与真实状态
- 成片 60.000s / 3840×2160 / 24fps / 1440帧 / 10镜；H.264 High@5.1；1,542,648,559 bytes（1.4GiB）。
- master：`delivery/qingming_bianjing_master.blend`，252,186,122 bytes；1481 objects / 1310 mesh / 5,882,467 基面 / 154 材质 / 568 actions / 72 packed images。
- **R4 真实感闸门未通过**：0/5 REAL/ACCEPT（S1 4.3 FAKE、S2 5.1 MIXED、S3 5.0 MIXED、S4 6.3 MIXED、S5 4.7 MIXED）。本包是“未通过闸门的最佳交付与完整证据快照”，不是合格摄影真实认证；原评委报告与限制原样保留。
- 全片零人物、零动物（鱼/腊肉是货品）；这是硬约束，R1–R4逐段确认。

## 本原件包收录
- `film_60s_720p.mp4`：1280×720 展示副本（由4K成片转码，约21MB），供线上 viewer 按需播放；**源4K成片1.54GB仍在工作区**。
- `delivery/final_qa.json`、`delivery/final_frames_manifest.json`、`delivery/stills/contact_sheet_1920.jpg`（11镜接触表）、`delivery/stills/video_check_36s.jpg`（成片36s解码抽帧）。
- `viewer.html` + `viewer/`：5标签轻量 viewer；11张静帧压缩副本、hero/poster、接触表/抽帧副本。
- `docs/README_final.md`、`final_validation.md`、`iterations.md`、`realism_research.md`、`realism_audit/SUMMARY.md` + `round4/` 五份评委报告（s1–s5）。
- `research/historical_brief.md`、`research/visual_analysis.md`：历史与画面考据。
- `src/`：30个 `.py` 脚本（建模、动画、灯光、渲染、film-grade、组装验证等）。
- `logs/`：最终master QA、相机运动学、ffmpeg验证、交付完成日志。

## 未收录（超GitHub单文件100MB上限 / 体积过大）
- `delivery/qingming_bianjing_60s_4k.mp4`（1.54GB 4K源成片）— 仍在源工作区 `delivery/`。
- `delivery/qingming_bianjing_master.blend`（约241MB）— 仍在源工作区 `delivery/`。
- `delivery/frames/` 1440张4K graded PNG（19.86GB）、`renders/final_raw`（13.53GB）、`renders` 全部实验轮、7个中间 `.blend` — 仍在源工作区。
- 其余早期轮评论/报告等仍在源工作区 `docs/`。

## 边界摘要
- EEVEE Next（TAA12 + screen-space RT + compositor/film-grade），**不是 Cycles path-traced 素材**；motion blur Off；raw PNG 无 lens/ISO/shutter EXIF。
- R4已修：`MeshAcc.ellipsoid()/tube()` 环索引→真实枝干/叶簇、灯笼筒、实心布卷/绳盘、肉/鱼、罐/袋、船壳板缝、桥枕/瓦脊链；天空切真实积云日出HDRI。
- 未决：屋瓦/檐口规则珠链、clone店面/五金、夯土墙噪声贴片、C10箱式小屋/水道地平线接缝、水面无浪花、桥底箍环、部分灯笼过曝等；详见 `docs/realism_audit/round4/`。
