# DS2bit-fp8 展厅 · 原件索引

本目录是「DS2bit-fp8」展厅的展示资产：7 组 HTML 最终动画原件、4 组成片 MP4、11 张 16:9 海报、4 个轻量 video viewer。主页面是同级上方的 `DS2bit-fp8.html`；页面通过相对路径 `原件/DS2bit-fp8/...` 读取这里的文件。

## 目录结构

- `media/` — 最终交付 HTML（01 / 04 / 05 / 06 / 07 / 08 / 09）与展示版 MP4（02 / 03 / 10 / 11）。
- `viewers/` — 4 个轻量 video viewer（仅含 `<video>` 与控件；素材仍从 `media/` 读取）。
- `posters/` — 11 张 960×540 JPEG，用于 catalogue 卡片与视频 poster。
- `README.md` — 本索引。

## 展品一览

| # | 标题 | 类型 | 最终文件（本目录） | 文件大小 | 原始 Prompt 字符数 |
|---|---|---|---|---|---|
| 01 | 鹈鹕骑士 · Pelican Ride — 3D 动态舞台 | Three.js 3D 实时交互 | `01-pelican-ride.html` | 182 KB | 997 |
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

- **03 清明上河图**：本目录 `media/03-qingming-r5-720p.mp4` 是 964,201,521 B 的 4K 原片（3840×2160 / 60.000s / 1440 帧）的 **720p 展示转码**（1280×720 / 24 fps / 60.000s，无音轨，12.65 MB）。原片、835 MiB master、scripts、stills 与 QA 报告仍留在源工作区。
- **10 擎天柱**：本目录 `media/10-ember-signal-1280x536.mp4` 由 48s 源成片（约 53 MB）转码为 1280×536 / 24 fps / H.264 + AAC 48 kHz 双声道，6.67 MB。`.blend`、stills、音频分轨、验收记录仍留在源工作区。
- **02 / 11**：`02-arachnid-walk-960x540.mp4` 与 `11-rain-falls-backwards-1080p.mp4` 是各自工作区的最终 MP4。
- **01 / 04 / 05 / 06 / 07 / 08 / 09**：直接运行各工作区最终交付的自包含 HTML。01 的 Three.js 经 jsDelivr CDN 加载；其余 HTML 不依赖 CDN。

## 来源与原始 Prompt

- 工作区：`/Users/yang/Documents/deepseek-harness/DS1测试10案例/D1-3D 鹈鹕` … `D11-有思想的雨滴`。
- 模型：`ds2bit-fp8h-tail`。
- 原始 Prompt 取自各工作区对应 DSH 会话日志的第一条用户消息，逐字照录、不润色（包括错字与口误），每项目仅 1 条初始 Prompt，无追加追问。
- 会话与时间见主页面每个 sample 的 brief 元数据行；完整 session id 亦写入 `DS2bit-fp8.html` 的 `SAMPLES` 数据。

## 边界与诚实声明

- 03 是 EEVEE Next 电影式 CG 重建，不是摄影实拍或历史测绘级复原；独立 realism gate 约 5.1/10、R5-V 0/9 GREEN，未宣称摄影级。
- 10 题面提到 8 张参考静帧但在工作区不存在；造型、内部连接、镜头与音效据文字重建，整体偏 stylized / blocky，不是逐帧还原。
- 11 技术项独立 QA PASS；反向水珠空间分布保留 1 项艺术 WARN。
- 02 为全程序化硬表面重建，未使用外源模型或贴图。
- 这些均为**最终动画 + Prompt** 展示；工作区里的中间稿、script、日志不在本目录。
