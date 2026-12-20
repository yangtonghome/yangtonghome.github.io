# 《雨夜自助洗衣店》 — Blender 脚本交付

## 交付物

| 文件 | 说明 |
|---|---|
| [laundromat.py](laundromat.py) | 完整、自包含的 Blender Python 场景脚本（从空场景生成几何、程序化材质、灯光、摄像机、动画与渲染设置） |
| [renders/laundromat.mp4](renders/laundromat.mp4) | 最终成片：1920×1080、24 fps、240 帧、10 秒、H.264 MP4、无音轨 |
| [laundromat.blend](laundromat.blend) | 运行脚本后保存的可检查工程（含最终渲染设置） |
| [renders/QC_opening_f0001.png](renders/QC_opening_f0001.png) | 开场帧（全分辨率检查静帧） |
| [renders/QC_middle_f0120.png](renders/QC_middle_f0120.png) | 中段帧（全分辨率检查静帧） |
| [renders/QC_end_f0240.png](renders/QC_end_f0240.png) | 结尾帧（全分辨率检查静帧） |
| [renders/QC_flicker_f0109.png](renders/QC_flicker_f0109.png) | 额外检查帧：F_R3 左灯管的低谷闪动 |
| [renders/QC_cloth_approach_f0180.png](renders/QC_cloth_approach_f0180.png) | 额外检查帧：靠近过程中开始看到滚筒内布料 |
| [renders/QC_contact_final.jpg](renders/QC_contact_final.jpg) | 五帧 QC 拼图 |
| [renders/QC_mp4_motion_strip.jpg](renders/QC_mp4_motion_strip.jpg) | 从最终 MP4 解码的 12 帧运动检查拼图 |
| [renders/QC_cloth_fall_sequence.jpg](renders/QC_cloth_fall_sequence.jpg) | 从最终 MP4 解码的布料释放/下落局部序列（f200–f240） |
| [renders/laundromat_render.log](renders/laundromat_render.log) | 最终后台渲染日志（240 帧、无 Shadow buffer 溢出、退出码 0） |

## 后台运行命令

```bash
cd "/Users/yang/Downloads/洗车"
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
  --python laundromat.py -- --render-mp4
```

脚本默认以 **EEVEE（Blender 5.3）** 渲染最终成片；`--samples 40`、全分辨率 100%、运动模糊打开（快门 0.32 帧）。
（`--engine cycles` 可选，但需自行重新做曝光标定；本次交付与全部 QC 静帧均为 EEVEE 结果。）

检查用静帧命令：

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
  --python laundromat.py -- --preview --frames 1,120,240 --scale 100 --samples 40 --tag qc
```

其它可选参数：`--scale 50..100`、`--samples N`、`--engine eevee|cycles`、`--motion-blur 0|1`。不带参数运行时只建场景并保存 `laundromat.blend`。

## 画面与镜头

- 没有收到参考图，按文字布局搭建：左侧落地玻璃 + 旧金属长凳；右侧 6 台深色滚筒洗衣机与 3 列上下叠放烘干机；后方折衣桌、纸价目表和折叠衣物。
- 一只蓝色塑料桶与浅水洼位于开场左下画面边缘（不占过道）；水洼只低角度镜面反射灯带，瓷砖其他区域保持 0.60–0.88 的粗糙度。
- 摄影机：固定 35 mm 镜头、人眼高度（约 1.6 m），从入口附近沿过道缓慢推近，随后温和上摇/右摇并靠近亮灯的烘干机开口；仅焦距（DOF 对焦距离）随距离缓拉，不变焦。全片单镜头、无剪接、无字幕、无片头、无人物。
- 门外：低饱和蓝灰雨夜，湿人行道/柏油路、暗砖立面与低亮度窗光、两盏较低的老式街灯（冷蓝白光）；50 条斜雨用半透明微发光条带沿不同风偏方向快速下落。
- 总物件 1144、材质 70、曲线/字体对象 44（建场日志可见）。
- 店内：旧双管荧光灯 7 具（14 根灯管），略偏暖；全部亮暗来自真实光源（灯管发光网格 + 面积灯、内部暖灯点光、街灯光斑）。
- 玻璃水珠：36 枚静态凝结水珠（2232 顶点）+ 18 颗各自不同起点、耗时、方向、停顿节奏的滑动水珠（带细尾迹），与窗外 50 条快速斜雨严格分开。

## 材质与「使用痕迹」

- 瓷砖、旧灰泥墙、天花、机器搪瓷漆、拉丝钢、滚筒钢、旧绿漆长凳均为程序化节点材质。
- 水痕：灰泥墙脚有低频/高频噪声驱动的可见水渍渐变 + 柔和的垂直旧漏水痕；窗帘与玻璃脚边有轻微锈迹。
- 机柜前角布置不规则剥漆片与露出的锈芯（`PaintChip_*`）；门圈金属边有小掉漆。
- 各机舱门把手/门闩附近有油膜椭圆以及指纹同心脊纹（`Fingerprint_*`、`_Ridge_*`），入口门拉手同样有指纹。
- 所有价格与说明都是带厚度的纸质贴纸 + 独立平面印刷字体，不用发光字体；只有灯管、机器状态 LED、滚筒内暖灯与街灯/邻街窗户发光。
- 滚筒内灯和琥珀色「IN USE」LED 只出现在运转的 A 列上层烘干机。

## 动画实现

- **滚筒**：仅 hero 烘干机转子旋转 1.5 圈/10 秒（3 条提升筋、4 道暗色内箍、每帧线性关键帧），其余 6 台洗衣机 + 5 台下层/上层烘干机完全静止且没有布料动画。
- **布料**：米白毛巾、褪红毛巾、灰绿 T 恤三件独立动画；每件按 提升筋接触点 被带起 → 脱离提升筋 → 受重力真实自由落体（`z = z_r + v0·dt − ½g·dt²`）→ 3 帧软弹跳/落定 → 底部静置，等待下一次接触。不是贴在筒壁上跟转。布料位于滚筒前端，方便最后透过玻璃观察。
- **闪动**：只动画 ceiling fixture `F_R3` 的左侧灯管（材质自发光强度 + 其独立面积灯能量）；108–126 帧短暂、不规则的连续低谷，右灯管与其他 13 根灯管保持恒定。
- **雨与玻璃水珠**：60 条雨痕按各自周期沿斜向轨迹循环下落；18 颗玻璃水珠各自有 2–4 段滑动/停顿区间、不同快慢和左右漂移方向；静态凝结珠不动。
- **运动克制**：镜头位置/朝向按解析缓动曲线逐帧线性取样，位置最大速度约 1.2 m/s（步行速度），结尾缓停；记录在 `camera_state()`。

## 本次 QC 与实际修正（节选）

1. 初版发现瓷砖网格边缘公式把整块砖误判为缝 → 修正为真实 0.46×0.50 m 老化瓷砖 + 细暗缝 + 脏污斑。
2. 初版水洼/蓝桶落在开场画幅下缘之外 → 重定位浅水洼（约 y=3.08）与蓝桶，使其进入左下画面边缘；调整起始视线微俯，并让 F_L4 灯带物理映在水洼中。
3. 玻纤/玻璃透射：Principled 折射让相机透射射线在室内/窗外目标上不稳定（且 Blender 5.3 会在透射射线里显示点光球）→ 改用「Fresnel 加权的 Glossy 反射 + Transparent 透射」清玻璃材质；对所有灯光物体关闭相机与透射可见性；据此可见窗外雨街与滚筒内布料。
4. 烘干机布料最初在径向太深且距门面太远，斜视角下被门圈挡住；灯在布料后方导致相机一侧背光 → 将三件布料及提升筋前移到滚筒前端，内部暖点光移到布料前上方，最终帧清晰可见米白毛巾、褪红布料和灰绿衣物。
5. 内灯/拉丝门圈过曝、滚筒内箍过亮 → 减少箍条到 4 道并使用暗滚筒钢、降低内灯功率与 LED 发光强度。
6. 纸贴纸布局挡住副行文字、胶带盖住「$5.00」最后一位 → 贴纸左移变窄、抬高到门圈上缘之外，状态纸条右移；副行均完整可读。
7. 指纹油膜太亮像霉点 → 降透明度并改用暗灰油膜 + 同心指纹脊线；机柜侧面板过空 → 加装冲压检修/散热格栅与锁扣。
8. 窗外暖窗过亮像白天、百叶倾斜成斑纹 → 压暗窗光、百叶改水平，补充冷蓝街灯晕光，回到低饱和蓝灰雨夜。
9. EEVEE 虚拟阴影池溢出（`Shadow buffer full`）→ 设 `shadow_pool_size='1024'`、提高 `gi_irradiance_pool_size`、把灯光的 `shadow_maximum_resolution` 调到 0.02–0.04 m、关闭街灯晕光点光的阴影；最终全分辨率检查为 0 条 Shadow buffer 警告。
10. 最终在所有 1920×1080、40 spp、带轻运动模糊的检查帧上复核：开场空间/雨窗/水洼反射、中段单管闪动、f180 起可见布料、f240 亮度与布料色彩、无可见穿模/漂浮/遮挡过道。

## 运行环境

- Blender **5.3.1**（macOS arm64，headless `--background --factory-startup`，不需要 Blender GUI/联网）。
- 脚本只使用 `bpy`、`bmesh`、`mathutils`、`math`、`random`、`sys`、`os`、`time`；除 Blender 自带 Bfont 字体外不加载任何外部资产或贴图。

## 实际时长与规格与验证

- `FRAME_START=1`、`FRAME_END=240`、`FPS=24`（240 帧 = 精确 10.0 秒，末帧时间 9.958 s 落在 10 s 区间内）。
- `RES_X=1920`、`RES_Y=1080`、比例 16:9、方形像素（`pixel_aspect=1`）。
- 成片由 Blender 内建 FFmpeg 写出：MPEG-4 容器、H.264、CRF `HIGH`、预设 `GOOD`、GOP 12、音轨 `NONE`。
- 最终后台渲染：`RENDER_EXIT=0`、`Video append frame` 计数 240、用时 2092.1 s（EEVEE 40 spp + 轻运动模糊）。
- 已用 ffmpeg（imageio_ffmpeg 自带 7.1）与 macOS 媒体元数据核验成片：时长 10.00 s、1920×1080（DAR 16:9）、24 fps、H.264 High / yuv420p、bitrate ≈5039 kb/s、仅 1 条视频流（无音轨）。
- 解码 MP4 的第 1、120、240 帧与全分辨率 QC 静帧逐像素对比，平均绝对差约 2.2–2.4/255（仅 H.264 压缩差异），内容一致；并抽查了 12 个时点与 f200–f240 的布料下落局部序列，确认镜头推近平滑、布料确实脱离提升筋下落、只有 1 根灯管在 108–126 帧附近短促抖动。
