# DS2bit-fp8 展厅 · 原件索引

本目录是「DS2bit-fp8」展厅的展示资产：6 组 HTML 最终动画原件、5 组成片展示 MP4、11 张 16:9 海报、5 个轻量 video viewer，以及 01 的 QA 报告与接触表。主页面是同级上方的 `DS2bit-fp8.html`；页面通过相对路径 `原件/DS2bit-fp8/...` 读取这里的文件。

## 目录结构

- `media/` — 最终交付 HTML（04 / 05 / 06 / 07 / 08 / 09）与展示版 MP4（01 / 02 / 03 / 10 / 11）。
- `viewers/` — 5 个轻量 video viewer（仅含 `<video>` 与控件；素材仍从 `media/` 读取）。
- `posters/` — 11 张 960×540 JPEG，用于 catalogue 卡片与视频 poster。
- `docs/` — 01《Rally in the Rain → Sun》的 QA 报告与最终接触表。
- `README.md` — 本索引。

## 展品一览

| # | 标题 | 类型 | 最终文件（本目录） | 文件大小 | 原始 Prompt 字符数 |
|---|---|---|---|---|---|
| 01 | Rally in the Rain → Sun · 雨中拉力 | Blender 3D · 60s 拉力短片 + 立体声 | `01-rally-rain-sun-720p.mp4` + `viewers/01-rally-rain-sun.html` | 13.56 MB | 6549 |
| 02 | ARACHNID · 虚空虫族探索机甲 | Blender 3D · 行走动画 | `02-arachnid-walk-960x540.mp4` | 3.18 MB | 9897 |
| 03 | 清明上河图 · 汴京晨河（R5 Final） | Blender 3D · 60s 4K 长卷 | `03-qingming-r5-720p.mp4` | 12.65 MB | 576 |
| 04 | 环上骑行 · 鹈鹕与土星环 | Canvas 2D 实时动画 | `04-saturn-ring.html` | 151 KB | 202 |
| 05 | 外滩 · 日食 — 昼夜与日全食 | Three.js / WebGL2 电影感场景 | `05-bund-eclipse.html` | 820 KB | 111 |
| 06 | 一日一线 · 一个普通人的一天 | Canvas 2D 叙事动画 | `06-one-line.html` | 92 KB | 69 |
| 07 | 纽约 · 星月夜 — New York Afterglow | Three.js / WebGL2 3D 夜景 | `07-ny-starlight.html` | 657 KB | 44 |
| 08 | 紫禁之巅 · 虚空之镜 | WebGL2 / GLSL 实时故宫夜景 | `08-forbidden-city.html` | 439 KB | 109 |
| 09 | 鹈鹕狂飙：罪恶海岸 · PELICAN VICE | HTML5 开放世界飞车游戏 | `09-pelican-vice.html` | 382 KB | 69 |
| 10 | 擎天柱 · 余烬信号 / EMBER SIGNAL | Blender 3D · 48s 变身短片 + 声音 | `10-ember-signal-1280x536.mp4` | 6.67 MB | 3194 |
| 11 | 倒着下的雨 / Rain Falling Backwards | Blender EEVEE · 8s 无缝循环 | `11-rain-falls-backwards-1080p.mp4` | 12.01 MB | 386 |

## 展示版说明（如实）

- **01 Rally in the Rain → Sun**：本目录 `media/01-rally-rain-sun-720p.mp4` 是 1080p 原片 `out/rally_final.mp4`（1920×1080 / 24 fps / 1440 帧 / 60.000 s / H.264 CRF16 + AAC 192k 48 kHz stereo，222.65 MB）的 **720p 展示转码**（1280×720 / 24 fps / 1440 帧 / 60.000 s / H.264 CRF28 + AAC 128k 48 kHz stereo，13.56 MB，`+faststart`）。原片超过 GitHub 100 MB 单文件上限，未上传；`.blend`、`src/scene.py`、`src/audio.py`、1440 张 PNG、12 条 stems 与完整 QA 均留在源工作区。
- **01 的版式**：主页面首项 01 采用「Prompt 在上、视频在下」陈列；其余 10 项沿用「最终动画在上、Prompt 在下」。
- **03 清明上河图**：本目录 `media/03-qingming-r5-720p.mp4` 是 964,201,521 B 的 4K 原片（3840×2160 / 60.000s / 1440 帧）的 **720p 展示转码**（1280×720 / 24 fps / 60.000s，无音轨，12.65 MB）。原片、835 MiB master、scripts、stills 与 QA 报告仍留在源工作区。
- **10 擎天柱**：本目录 `media/10-ember-signal-1280x536.mp4` 由 48s 源成片（约 53 MB）转码为 1280×536 / 24 fps / H.264 + AAC 48 kHz 双声道，6.67 MB。`.blend`、stills、音频分轨、验收记录仍留在源工作区。
- **02 / 11**：`02-arachnid-walk-960x540.mp4` 与 `11-rain-falls-backwards-1080p.mp4` 是各自工作区的最终 MP4。
- **04 / 05 / 06 / 07 / 08 / 09**：直接运行各工作区最终交付的自包含 HTML（不依赖 CDN）。
- **01 旧项处理**：原 01「3D 鹈鹕骑自行车」已从展厅移除；旧 `media/01-pelican-ride.html` 与 `posters/01.jpg` 已不再作为展品，前者改写为跳转到新 viewer 的占位页，后者替换为 Rally 海报。

## 01 QA / 接触表

- `docs/01-rally-qa_report.md` — 帧数/时长、480 Hz 物理断言、三处坑洞、雨刷/玻璃/天气、12 stems 音频检查、已知边界。
- `docs/01-rally-contact_sheet.png` — 8 镜头 × 多阶段抽查的最终接触表。

## 来源与原始 Prompt

- 01 工作区：`/Users/yang/Documents/deepseek-harness/default-workspace/cc影片`（DSH 项目 `716e4707-ea2e-469e-88a9-2d1531b399a5`，修订 3）。
- 02–11 工作区：`/Users/yang/Documents/deepseek-harness/DS1测试10案例/D2-虚空虫族` … `D11-有思想的雨滴`。
- 模型：`ds2bit-fp8h-tail`。
- 原始 Prompt 取自各项目对应 DSH 会话日志的第一条用户消息，逐字照录、不润色（包括错字与口误），每项目仅 1 条初始 Prompt，无追加追问。01 取自 `session-70e14954-6c16-409e-aa04-c8b3a336f6e1`，共 6,549 字符。
- 会话与时间见主页面每个 sample 的 brief 元数据行；完整 session id 亦写入 `DS2bit-fp8.html` 的 `SAMPLES` 数据。

## 边界与诚实声明

- 01《Rally in the Rain → Sun》为程序化 Blender EEVEE 风格化 CG：森林/地形为低模程序化资产，轮胎接触为 clamped-hub 简化模型，轮拱刻意加宽以露出悬架/差速器；不是实拍、不是 4K、不是摄影级写实。音轨由程序化 12 stems 合成，未做人工听审；Cycles 预估约 81 h 超过 6 h 上限，故最终采用 1080p EEVEE。
- 03 是 EEVEE Next 电影式 CG 重建，不是摄影实拍或历史测绘级复原；独立 realism gate 约 5.1/10、R5-V 0/9 GREEN，未宣称摄影级。
- 10 题面提到 8 张参考静帧但在工作区不存在；造型、内部连接、镜头与音效据文字重建，整体偏 stylized / blocky，不是逐帧还原。
- 11 技术项独立 QA PASS；反向水珠空间分布保留 1 项艺术 WARN。
- 02 为全程序化硬表面重建，未使用外源模型或贴图。
- 这些均为**最终动画 + Prompt** 展示；工作区里的中间稿、script、日志不在本目录。
