# 《清明上河图》北宋汴京 · 写实性重做交付说明（R4 版本）

> 规格：唯一连续三维世界；10 镜；**60.000 s / 3840×2160 / 24 fps / 1440 帧**；**全片零人物、零动物**（器物中的鱼、腊肉是货品，不是活体）。
> 重要：本版通过 **R4 真实感闸门评审的全部实质修复**，五段分数升至 4.3–6.3 / 10；但五段**均未达到评审的 REAL / ACCEPT 门槛（0/5 通过）**。因此本 README 不写“已获摄影真实认证”，不粉饰未决项；评分卡与逐段证据见 `docs/realism_audit/SUMMARY.md` 与 `round4/judge_r4_s1..s5.md`。

## 一、核心交付物

| 文件 | 说明 |
|---|---|
| [delivery/qingming_bianjing_master.blend](../delivery/qingming_bianjing_master.blend) | R4 候选工程（252,186,122 bytes ≈241 MiB，`compress=True`）。1481 对象 / 1310 mesh / **5,882,467 基面** / 154 材质 / **72 张图像全部 packed、external=0**，actions 568。EEVEE Next：TAA12、RT Screen resolution1/quality.35/denoise On、FastGI GLOBAL .55/3.0m/2rays/6steps、shadow .8/2/6、bokeh96、AgX Medium-High Contrast、DOF开。相机、灯光、曝光、布料、水波、船/灯/烟/叶动画均烘焙。 |
| [delivery/qingming_bianjing_60s_4k.mp4](../delivery/qingming_bianjing_60s_4k.mp4) | **本轮重渲染的成片**：1440 帧（24fps×60s）、3840×2160、H.264 High@5.1 yuv420p CRF16 faststart；帧序来自 R4 master，经 `film_grade.py` 统一电影化收尾（轻去饱和、镜头色散、高光halation、暗角、σ.0095胶片颗粒+彩噪）。 |
| [delivery/frames/](../delivery/frames/) | **1440 张 4K 成片帧（已 film-grade，按 1–1440 连续）**；raw未经grade的渲染帧保存在 `renders/final_raw/w1…w4/`（保留原始 RenderTime/Camera/Frame 元数据，评审raw peers同源）。 |
| [delivery/stills/](../delivery/stills/) | 11 张 R4 成片 4K 代表静帧（C1/C2/C3/C4/C5/C6/C7/C8×2/C9/C10）+ 1920 接触表 + 从成片解码的 `video_check_36s.jpg`。 |
| [delivery/final_qa.json](../delivery/final_qa.json) | 帧数/尺寸校验、视频ffmpeg实测（帧数、时长、分辨率、fps）、大小/哈希、编码退出码、静帧清单、R4未通过闸门记录、grading manifest。 |
| [delivery/final_frames_manifest.json](../delivery/final_frames_manifest.json) | raw 4 chunk→graded 4 chunk→1440 成片帧的组装溯源。 |
| [docs/realism_audit/SUMMARY.md](../docs/realism_audit/SUMMARY.md) | R0→R4 累计总分表、真实修复/文案、根因发现（MeshAcc环索引）、每段未决项；逐段完整报告在 [round1](../docs/realism_audit/round1/)、[round2](../docs/realism_audit/round2/)、[round3](../docs/realism_audit/round3/)、[round4](../docs/realism_audit/round4/)。 |
| [docs/iterations.md](../docs/iterations.md) | 旧三轮世界构建 + 第二轮写实性专项 R1–R4 迭代、采纳/拒绝取舍与未通过记录。 |
| [docs/realism_research.md](../docs/realism_research.md) | 摄影真实感调研（47KB含来源）；[docs/final_validation.md](../docs/final_validation.md) 本轮最终QA、运动学、成片测量、闸门结果与限制。 |
| [renders/audit_r4/round4/](../renders/audit_r4/round4/) | R4 五段 graded 4K 抽帧的 1980×接触样张（每段一张）。 |

## 二、R4 这轮到底改了什么（为何是本轮最实质的一次）

### 1) 根因级几何修复（最重要）
- `src/common.py` 的 `MeshAcc.ellipsoid()`/`tube()` 环索引误写成 `base+len(ring)`（**每一圈都指向第一环顶点**）。后果：所有椭球塌缩到单个上极点，多段管只剩首截面 → 灯笼纸罩、腊味/银鱼瓣身、布卷、麻袋、陶罐、麻绳卷、籽粒、枝条、瓦脊椭球、字样装饰等设计几何在 R1–R3 根本不在像素里。
- R4 修正为 `base+iv*nu+iu` / `base+i*sides+k`。渲染尺寸/对象数几乎不变，但第一轮真正得到：**有主干分叉、带垂叶簇的柳/桃/阔叶树；发光纸灯笼筒体+木盖+麻绳+流苏；掏空的卷布实心团、绳盘；腊味瓣、整条银鱼；麻袋/果堆/陶罐/碗；船壳板缝、对接缝、铁钉；桥枕/横梁钉块；牌坊瓦脊椭球链。**
### 2) 天空、光色与空气
- 相机天空换 **CC0 Poly Haven `wasteland_clouds_puresky_2k.hdr`**（真实积云+日出 glow，纯天球），rotation0，背景强度 .35（HDR线值不压白）；C1/C4/C8 空天空可测得真实积云/日出/暖晕；C6多数窗口仍为蓝灰渐变无云（见R4 s3实测）。
- compositor Mist 调为 start5/depth95/max.30、冷灰中性 tint（比R3 .42减雾）；FogGlow threshold.82 strength.09；世界日光补光强度 .72、蓝灰渐变；各镜太阳颜色降低琥珀饱和；C1 f/2.3、C2 f/3.4 更浅景深；逐镜曝光键不变。
### 3) 屋盖/檐口/木作/墙体
- 主角楼与门楼屋面：tube脊+锥horn → 重叠圆椭球瓦脊链+桶形端盖；shop/gate 檐下全宽背板+封檐板继续闭合天缝；瓦垄维持7段重叠、瓦当圆盘端盖、苔藓/旧瓦；夯土/店铺/民屋旧化改低对比椭圆damp/peel与野抹圆丘，删全部直裂/黑杆/矩形贴块；夯土撞色涂抹与裂隙全部改圆椭圆。
- 墙仍旧受批“noise-card＋椭圆描边”；clone门板/金灰方片仍未系统重做，这是R4三票未过的共同点。
### 4) 道具/食物/生活痕迹
- 悬挂物：腊味瓣（带脂肪高光/绳结）、整条银鱼（头/尾/鳍）、布幔褶皱、印纸卡；蒸笼三叠竹笼落在石灶上，竹蒸笼冒蒸汽；铺内柜台/灶/架有碗陶、坛、壶、布、食物；胡餅、布帛、正店/孫記牌可读；灯笼纸筒发光体在农家门、街铺、桥、门楼多处出现。
- 纸马(王記紙馬)打印纸包/吊干纸/雕版墨碟；账桌/纸架；货车/木轮/布帘。
### 5) 相机/航拍
- C10：24mm全程（无24→19点头）、机位z19→56、注视z从5.5降到−22→陡俯视城/汴河；速度峰值15.49m/s(不是16.97)，C1 4.63/C2 6.62/C8 10.83/C9 8.76；yaw峰值无>150，四元数qsum=1.0。
### 6) 船/桥/水/田
- 船壳：6条板缝、对接缝、锈铁钉、封闭舷缘；绳盘连续helical内卷；甲板货为谷袋/陶罐/果堆/布卷/箱；水去青蓝矩形泡沫片（湿反光来自WATER shader与反射），桥枕根端木楔块、麻绳绑扎（视觉仍被批octagonal collar ribs）。
- 河道田垄：flat flush strips .012-.030m；地形延伸±52km、远山起伏；道路辙/湿斑/雨痕；外圈树/绿篱/竹丛；水面反射粗糙度 .035-.15、spec .62、coat .28（近处波光）；地台统一土色替代棋盘格（石铺仍被批）。

## 三、严格闸门结果（未通过；不粉饰）

| 轮 | 候选 | S1乡郊 | S2船桥 | S3北岸 | S4城门/诊所 | S5航拍 | REAL通过 |
|---|---|---|---|---|---|---|---|
| R0 | 旧交付 | FAKE1.5 | FAKE1.5 | FAKE1.7 | FAKE1.5 | FAKE1.4 | 0/5 |
| R1 | realism_r1 | FAKE3.4 | FAKE3.0 | FAKE3.2 | MIXED4.0 | MIXED4.0 | 0/5 |
| R2 | realism_r3(18:20) | FAKE3.6 | FAKE4.0 | MIXED4.0 | MIXED4.5 | MIXED4.2 | 0/5 |
| R3 | realism_r3(18:46) | FAKE3.8 | FAKE4.4 | MIXED4.5 | MIXED5.2 | MIXED4.4 | 0/5 |
| **R4** | **realism_r5(19:20，本轮成片)** | FAKE4.3 | MIXED5.1 | MIXED5.0 | **MIXED6.3** | MIXED4.7 | **0/5** |

R4 五票均明确 **ACCEPT=NO / NOT REAL**；仅S1拿到3项GREEN（零人物/闭合纸花闭合纹与字牌/积云天空）但仍4项FAIL；S2、S3、S4、S5均为0 GREEN。S4最接近(6.3；盲判photo-belief升至22–30%)。分数连续四轮上升（均值1.40→3.52→4.06→4.46→5.08），但“≥5 GREEN且≥7”的验收线没有达到；用户要求“子Agent认为真实之前不要停”，故本交付明确是**未通过闸门的最佳版本**，不是合格证。

## 四、各段R4仍有实据的未决项（概述，详见round4报告）
- **S1 (4.3 FAKE)**：屋面桶状肋条/檐口硬币瓦当排；规则棋盘石铺、蓝灰笔刷路辙/圆端、地台绿多边形；树冠/坡面叶群仍为扁平alpha片；C2金球状麻袋/布卷、黑陶壶、灯具为平滑发光球；船壳对接/钉/卷绳接触多数不credit。
- **S2 (5.1 MIXED)**：桥底仍是等距八角箍环+方木块、无榫窝/楔/绑扎；灯笼近景为过曝平面圆盘、布卷“南瓜”、绳盘“粘土圈”、黑壶“牛角”；华表从金环换成了木圈/绳结，但仍被叫“叉刃图腾”；屋面珠链代替瓦片；水仍平镜/秩条/无浪花尾流。
- **S3 (5.0 MIXED)**：无肋发光球（S3店铺灯调用未给point light，墙上无暖光池）；C6多个窗口天空方位为蓝灰渐变无云；clone双门板/方贴片、锯齿影边/蓝灰路带、灰椭圆贴墙、烟在0865后消失。
- **S4 (6.3 MIXED)**：径向肋锥+残角horn、檐口硬币排、墙noise+椭圆dark pits、牌上five-pent挡片/大红“印”、锯齿影边、空海报墙、店内空；光学无motion blur、C8 10.8m/s、EEVEE；graded 1px黄绿边（film_grade产物，raw无）。
- **S5 (4.7 MIXED，C9 5.9/C10 4.0)**：C10仍105户clone屋排、平绿场地毯、空田；语义蓝水道楔形穿地平线 razor seam；屋脊珠链带pin glint（不是搭瓦）；瓦垄/门clone；湿地无波纹/尾流/浪花；C9货物/招牌仍kit化。

## 五、仍严格满足/仍然承认的限制
- **零人物、零动物**：R1–R4全帧评审逐段确认0 humans/0 animals（鱼/腊肉是货品），未添加任何人物、牲畜、飞鸟；R1 s2曾将人物缺失当扣分，自R2起提示明确该硬约束不计负分，R4五审也按此执行。
- **引擎/光学**：成片仍是EEVEE Next（TAA12, screen-space RT, compositor/film-grade），**非Cycles路径追踪**；无motion blur；raw PNG带File/Camera/Frame/RenderTime但不带相机lens/ISO/shutter EXIF；这些正是五审中的P1/P2/P6否决主因，不伪造成“摄影机原始素材”。
- **闸门并未通过**；`delivery/frames`中1440帧为film-grade成片，raw证据留在 `renders/final_raw`；继续迭代需优先重建：屋瓦系统/檐口、clone店面与门五金、夯土/砖墙微结构（真实抹面/裂缝而不靠几何贴片）、C10聚落与地表、桥底榫卯、C3道具与铜器、镜头运动模糊/光学参数；这些是架构级工程，不是当前预算内小修能过7分线的。
