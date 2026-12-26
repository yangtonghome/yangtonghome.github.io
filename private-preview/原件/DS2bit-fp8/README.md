# DS2bit-fp8 展厅 · 原件索引

本目录是「DS2bit-fp8」展厅的展示资产：**7 组 HTML 最终动画 / 互动原件、5 组成片展示 MP4、12 张海报、5 个轻量 video viewer**，以及 02《Rally in the Rain → Sun》的 QA 报告与接触表、01《鹈鹕骑士》的预览拼图 / QA / Blender 姿态参照文档。主页面是同级上方的 `DS2bit-fp8.html`；页面通过相对路径 `原件/DS2bit-fp8/...` 读取这里的文件。

> 编号说明：新增的 D12《鹈鹕骑士》排在展厅首位，显示编号为 **01**；原 01–11 顺序后移为 **02–12**。旧资产文件名继续沿用原项目前缀（`01-rally-*` 现在显示为 02，`02-arachnid-*` 现在显示为 03，依此类推）；新作品统一使用 `d12-*` 前缀。

## 目录结构

- `media/` — 最终交付 HTML（01 鹈鹕骑士；05–10 旧 HTML 项目）与展示版 MP4（02 / 03 / 04 / 11 / 12）。
- `viewers/` — 5 个轻量 video viewer（仅含 `<video>` 与控件；素材仍从 `media/` 读取），沿用旧文件名。
- `posters/` — 12 张 16:9 预览海报；`01.jpg` 为 Rally（现显示 02），新首项为 `d12.jpg`。
- `docs/` — Rally 的 QA 报告与最终接触表（旧 `01-rally-*` 文件名，现显示 02）；D12 的 `d12-pelican-contact-sheet.jpg`、`d12-pelican-qa.md`、`d12-blender-pose-report.md` 与 `d12-blender-pose-preview.png`。
- `README.md` — 本索引。

## 展品一览（展厅显示编号）

| # | 标题 | 类型 | 最终文件（本目录） | 大小 | Prompt 字符数 |
|---|---|---|---|---|---|
| 01 | 鹈鹕骑士 · PELI RIDE — 3D 鹈鹕骑自行车 | Three.js / WebGL2 实时 3D 互动 | `media/d12-pelican-ride-3d.html` | 129 KB | 1026 |
| 02 | Rally in the Rain → Sun · 雨中拉力 | Blender 3D · 60s 拉力短片 + 立体声 | `media/01-rally-rain-sun-720p.mp4` + `viewers/01-rally-rain-sun.html` | 13.56 MB | 6549 |
| 03 | ARACHNID · 虚空虫族探索机甲 | Blender 3D · 行走动画 | `media/02-arachnid-walk-960x540.mp4` + `viewers/02-arachnid.html` | 3.18 MB | 9897 |
| 04 | 清明上河图 · 汴京晨河（R5 Final） | Blender 3D · 60s 4K 长卷 | `media/03-qingming-r5-720p.mp4` + `viewers/03-qingming.html` | 12.65 MB | 576 |
| 05 | 环上骑行 · 鹈鹕与土星环 | Canvas 2D 实时动画 | `media/04-saturn-ring.html` | 151 KB | 202 |
| 06 | 外滩 · 日食 — 昼夜与日全食 | Three.js / WebGL2 电影感场景 | `media/05-bund-eclipse.html` | 820 KB | 111 |
| 07 | 一日一线 · 一个普通人的一天 | Canvas 2D 叙事动画 | `media/06-one-line.html` | 92 KB | 69 |
| 08 | 纽约 · 星月夜 — New York Afterglow | Three.js / WebGL2 3D 夜景 | `media/07-ny-starlight.html` | 657 KB | 44 |
| 09 | 紫禁之巅 · 虚空之镜 | WebGL2 / GLSL 实时故宫夜景 | `media/08-forbidden-city.html` | 439 KB | 109 |
| 10 | 鹈鹕狂飙：罪恶海岸 · PELICAN VICE | HTML5 开放世界飞车游戏 | `media/09-pelican-vice.html` | 382 KB | 69 |
| 11 | 擎天柱 · 余烬信号 / EMBER SIGNAL | Blender 3D · 48s 变身短片 + 声音 | `media/10-ember-signal-1280x536.mp4` + `viewers/10-ember-signal.html` | 6.67 MB | 3194 |
| 12 | 倒着下的雨 / Rain Falling Backwards | Blender EEVEE · 8s 无缝循环 | `media/11-rain-falls-backwards-1080p.mp4` + `viewers/11-rain-backwards.html` | 12.01 MB | 386 |

## 展示版说明（如实）

- **01 鹈鹕骑士 · PELI RIDE（D12 新增）**：最终交付是单文件 HTML `media/d12-pelican-ride-3d.html`（131,771 B）；仅 Three.js r160 经 jsDelivr CDN 引入，几何、材质、Canvas 贴图、粒子与后处理参数全部内联程序化，无本地模型 / 贴图。采用**「最终效果在上、原始 Prompt 在下」**的统一版式（Prompt 位于效果窗下方）；短窗（iframe / 小窗口）自动进入紧凑 HUD 与短焦构图，全屏或桌面大窗恢复完整 UI。Three.js、OrbitControls、EffectComposer、RenderPass、UnrealBloomPass、OutputPass 与 Reflector 均由 CDN 加载，**首次加载需要联网**。
- **01 与 Blender 的关系**：Blender 5.3.1 工程 `Pelican · Dusk Cruiser 姿态参照` 用于姿态、比例与踩踏 / IK / 穿插校验（QC-3D 100 / Grade A；8 相位；360° 全周 720 组腿部 IK 0 不可达；脚底–踏板接触误差 ≤0.00006 mm；8/8 相位 BVH 穿插 0，最小净距 ≥10.14 mm）。网页版是 Three.js 实时程序化实现，**不是 Blender 渲染成片**；关键机械由 Blender 校验，踏板 / 曲柄横向位置由 ±0.205 / ±0.120 m 略加宽为 ±0.23 / ±0.135 m 以扩大避让。
- **02 Rally in the Rain → Sun**：本目录 `media/01-rally-rain-sun-720p.mp4` 是 1080p 原片（1920×1080 / 24 fps / 1440 帧 / 60.000 s / H.264 CRF16 + AAC 192k 48 kHz stereo，222.65 MB）的 **720p 展示转码**（1280×720 / 24 fps / 1440 帧 / 60.000 s / H.264 CRF28 + AAC 128k 48 kHz stereo，13.56 MB，`+faststart`）。原片超过 GitHub 100 MB 上限，未上传；`.blend`、`src/scene.py`、`src/audio.py`、1440 张 PNG、12 条 stems 与完整 QA 留在源工作区。**02 的 Prompt 也位于视频下方**，与全部展品统一为「效果 / 视频在上、原始 Prompt 在下」。
- **04 清明上河图**：本目录 `media/03-qingming-r5-720p.mp4` 是 964,201,521 B 的 4K 原片（3840×2160 / 60.000 s / 1440 帧）的 **720p 展示转码**（1280×720 / 24 fps / 60.000 s，无音轨，12.65 MB）。原片、835 MiB master、scripts、stills 与 QA 报告仍留在源工作区。
- **11 擎天柱**：本目录 `media/10-ember-signal-1280x536.mp4` 由 48 s 源成片（约 53 MB）转码为 1280×536 / 24 fps / H.264 + AAC 48 kHz 双声道，6.67 MB。`.blend`、stills、音频分轨、验收记录仍留在源工作区。
- **03 / 12**：`media/02-arachnid-walk-960x540.mp4` 与 `media/11-rain-falls-backwards-1080p.mp4` 是各自工作区的最终 MP4。
- **05 / 06 / 07 / 08 / 09 / 10**：直接运行各工作区最终交付的自包含 HTML（不依赖 CDN）；文件名沿用旧 04–09 前缀。
- **旧 01 项处理**：原 01「3D 鹈鹕骑自行车」曾从展厅移除，旧 `media/01-pelican-ride.html` 仍为跳转占位页、`posters/01.jpg` 为 Rally 海报。D12 新版鹈鹕骑士改用全新的 `d12-*` 文件，不覆盖旧占位与 Rally 海报；展厅显示编号 01，资产名保留 D12 前缀以便区分。

## QA / 接触表 / Blender 文档

- `docs/d12-pelican-contact-sheet.jpg` — D12 三风格与氮气加速的 2×2 预览拼图（1440×900）。
- `docs/d12-pelican-qa.md` — D12 性能、踩踏 / IK、特技 / FOV、响应式 / iframe 紧凑 HUD 与错误检查；以及 Blender 校验摘要。
- `docs/d12-blender-pose-report.md` — Blender 姿态参照的完整校验报告（8 相位、全周扫掠、接触、穿插净距、landmark、建议）。
- `docs/d12-blender-pose-preview.png` — Blender EEVEE 姿态参照主预览（1080×1080）。
- `docs/01-rally-qa_report.md` — Rally（现显示 02）帧数 / 时长、480 Hz 物理断言、三处坑洞、雨刷 / 玻璃 / 天气、12 stems 音频检查、已知边界。
- `docs/01-rally-contact_sheet.png` — Rally（现显示 02）8 镜头 × 多阶段抽查的最终接触表。

## 来源与原始 Prompt

- 01 工作区：`/Users/yang/Documents/deepseek-harness/DS1测试10案例/D12--3D鹈鹕再测`（会话 `session-be5e6397-c49a-4b98-966a-d3a05ca5592a`，2026-12-26 10:27 → 13:25 Asia/Shanghai）。
- 02 工作区：`/Users/yang/Documents/deepseek-harness/default-workspace/cc影片`（DSH 项目 `716e4707-ea2e-469e-88a9-2d1531b399a5`，修订 3；会话 `session-70e14954-6c16-409e-aa04-c8b3a336f6e1`）。
- 03–12 工作区（资产前缀仍为旧 02–11）：`/Users/yang/Documents/deepseek-harness/DS1测试10案例/D2-虚空虫族` … `D11-有思想的雨滴`（现显示 03–12）。
- 模型：`ds2bit-fp8h-tail`。
- 原始 Prompt 取自各项目对应 DSH 会话日志的第一条用户消息，逐字照录、不润色（包括错字与口误），每项目仅 1 条初始 Prompt，无追加追问。01 的 Prompt 为 1,026 字符，取自本工作区会话第一条用户消息；02 的 Rally Prompt 为 6,549 字符。
- 会话与时间见主页面每个 sample 的 brief 元数据行；完整 session id 亦写入 `DS2bit-fp8.html` 的 `SAMPLES` 数据。

## 边界与诚实声明

- **01 鹈鹕骑士**：Three.js 实时风格化 3D，非摄影实拍；Three.js 经 jsDelivr CDN 加载，首次加载需联网。画面为赛博朋克 / 迪士尼 / 潮玩盲盒三种视觉风格演绎；踩踏协议与 Blender 参照一致，但脚长、身体造型等为网页风格化简化。Blender 只做姿态参照与机械校验，不参与网页运行时渲染。
- **02 Rally**：程序化 Blender EEVEE 风格化 CG：森林 / 地形为低模程序化资产，轮胎接触为 clamped-hub 简化模型，轮拱刻意加宽以露出悬架 / 差速器；不是实拍、不是 4K、不是摄影级写实。音轨由程序化 12 stems 合成，未做人工听审；Cycles 预估约 81 h 超过 6 h 上限，故最终采用 1080p EEVEE。
- **04 清明上河图**：EEVEE Next 电影式 CG 重建，不是摄影实拍或历史测绘级复原；独立 realism gate 约 5.1/10、R5-V 0/9 GREEN，未宣称摄影级。
- **11 擎天柱**：题面提到 8 张参考静帧但在工作区不存在；造型、内部连接、镜头与音效据文字重建，整体偏 stylized / blocky，不是逐帧还原。
- **12 倒着下的雨**：技术项独立 QA PASS；反向水珠空间分布保留 1 项艺术 WARN。
- **03 ARACHNID**：全程序化硬表面重建，未使用外源模型或贴图。
- 这些均为**最终作品 + Prompt** 展示；工作区里的中间稿、script、日志不在本目录。
