# Realism Authenticity Gates — Cumulative Record (R0 → latest)

> 目的：记录每一轮“真实 vs CG/游戏感”的独立子Agent裁定，避免只报进步而不报门槛。所有判决针对当轮实际提交的图像；**从未用修改后的帧回溯通过旧轮**。

## 总分表

| 轮 | 候选 master | 证据 | S1 乡郊/漕运 | S2 船/桥 | S3 北岸市集 | S4 城门/诊所 | S5 航拍 | 通过（REAL ≥7）数 |
|---|---|---|---|---|---|---|---|---|
| R0 | delivery master 12:53 | 原交付1440帧抽帧 | FAKE 1.5 | FAKE 1.5 | FAKE 1.7 | FAKE 1.5 | FAKE 1.4 | 0/5 |
| R1 | tests/realism_r1_master.blend 17:25 | graded 4K ev_0015..1440 | FAKE 3.4 | FAKE 3.0 | FAKE 3.2 | MIXED 4.0 | MIXED 4.0 | 0/5 |
| R2 | tests/realism_r3_master.blend 18:20（pre-HDRI） | graded 4K ev_0015..1440 | FAKE 3.6 | FAKE 4.0 | MIXED 4.0 | MIXED 4.5 | MIXED 4.2 | 0/5 |
| R3 | tests/realism_r3_master.blend 18:46（bloem HDRI＋后修） | graded 4K realism_r4_eval | FAKE 3.8 | FAKE 4.4 | MIXED 4.5 | MIXED 5.2 | MIXED 4.4 | 0/5 |
| R4 | tests/realism_r5_master.blend 19:20（环索引根治＋积云日出HDRI＋灯笼/布卷/枝干首次实显） | graded 4K realism_r5_eval | FAKE 4.3 | MIXED 5.1 | MIXED 5.0 | MIXED 6.3 | MIXED 4.7 | 0/5 |

**每轮全部 ACCEPT=NO：尚无 Seg 被裁定为 REAL（≥7 且多门 GREEN）。** 分数变化：R0 均值1.40 → R1 均值3.52 → R2 均值4.06 → R3 均值4.46 → R4 均值5.08，均判为未过摄影实拍门槛（R4 各段从 FAKE/MIXED 边界升至5.0–6.3，仍无 REAL；R4 s4 摄影师盲判 photo-belief 升至22–30%）。关键发现：R1–R3 的大面积道具/枝干/布匹不可见，根因是 common.MeshAcc 中 ellipsoid()/tube() 环索引错写为第一环（所有椭圆与管几何塌缩）；R4 修复后才第一次真正进入像素。

## R1/R2 批评的固定类别与回响

1. **渲染光与环境**：R0 纯 EEVEE平光/渐变天空；R1/R2 后加入Cine-Realism EEVEE（TAA12、screen RT .35、GI .55/2 rays、阴影.8）、深度 Mist、Fog Glow；R3 换为真实摄影HDRI天空（bloom_field_sunrise 2k，Poly Haven CC0），冷色日光补光、低琥珀偏色，去掉合成人造天空。仍被指“EEVEE provenance、运动模糊关闭；R2R3阶段未含全局介质散射（只有active wisps）”。
2. **屋顶/木作**：R1/R2 把光滑脊管和方盒端换瓦脊链、瓦当圆盘端盖、圆桶瓦片条、檐口封板与檐下挡板；R2 确认亮天缝大部修复；R3 加全幅檐下背板/封檐板. 仍被指屋面条纹化、吻兽 horns、radial hip fan、攒栌块状、铺面tarpaulin四面体。
3. **墙体/磨损**：R1 加 grime/dirt层级与chamfer；R2 加几何污渍（带抓黑杆负面）；R3 把直黑条/矩形补丁删除，换低对比椭圆 damp/peel；R3 夯土野抹、裂纹改椭圆；仍判墙体为马蹄噪波墙。
4. **植被**：R1 改为RGBA alpha叶片卡片、真实二/三级枝干；R2叶更密更绿→R2仍判为“leaf-card confetti on cone trunks/radial sticks”；R3减南岸柳树体量、加大叶片贴枝；仍待复核。
5. **室内**：R1 加暖色实数practical点光（柜台/灶）、地面杂物、墙污；R2加分店更多货物、也确认蒸笼落到灶面、蒸汽柔和（0700/0435有卷曲）；仍判“空无一人的道具陈列”和蒸笼墙面污 gather，后续再加内墙椭圆污渍（在R3外）
6. **道具与生活痕迹**：R1 喜饼/蒸笼接触、锅灶/碗陶器质感、肉/鱼/布goods几何（R3正式换lobes/鱼身/wavy cloth panels）；R2 表明“cured meat lobes/silver fish不可辨”在R2帧未入；R3替换后体量更复杂。仍判锅、灶、绳环、袋面=primitive。
7. **水面/船**：R1螺旋绳圈+gloss water+strakes；R2承认船影倒影、湿线、远水雾；R3稠密plank seam/butt joints+锈钉、移除水泡plate（R2发现青蓝矩形）；仍判船壳single grain slab、舄缘粗圆木圈、桥底肋=cylinders/lashing圈。
8. **城市/地形**：R1 unify soil/irregular field/outer trees/farmsteads/puddles/litter；R2确认flush furrows、compound courtyard walls、chimneys planted；R3重夯土墙椭圆抹痕、坡地 ridges、C10陡俯视摄城避免地平线seam；仍判 clone cottages、shed ribbons、road squiggle、horizon bare（R2中）。
9. **摄影后期/相机**：R1 输出film-grade(vignette/grain/halation/fringe)仅用于证据；R2确认0人物符合约束；R3调 fstop C1 2.3/C2 3.4、C10 24mm steep aerial，无 lens snap，速度15.49m/s峰值、pitch rate14.5°/s、无yaw>150；仍判 motion blur=False、DOF不可测、EEVEE(非Cycles)。

## 子Agent 明确未被接受的“必须项”

- 连续四轮（R1–R4）全无任何一段同时满足“≥5/7 gate GREEN 且评分≥7”；R4最高仅S1拿到3 GREEN但4 FAIL（FAKE4.3），其余四段0 GREEN。因此**不可宣称 REAL 或已通过**。
- R1 s2 曾把“0人物”权重当缺陷，R2 起明确：零人物/动物＝硬约束，不计负分；亦未加任何人物/动物。
- 评审要求包含 Cycles/path-trace、EXIF/photographic provenance、动作/微动/光学等超出 eevee4K动画可实现范围的严苛项；这些不能伪造。

## R4（最后一次已完整评审的门）— 为什么“明显变真”但仍不算通过

- **根因修复**：`src/common.py` MeshAcc 的 `ellipsoid()`/`tube()` 环索引错写为 `base+len(ring)`：所有椭球塌缩到顶点、所有多段管塌缩到首环，导致 R1–R3 中灯笼纸罩、腊味/银鱼、布卷、麻袋、枝干、檐口/檐脊椭球、绳圈等**有意几何根本不在像素里**。R4 改为 `base+iv*nu+iu` / `base+i*sides+k` 后这些首次真正成体。
- **R4 全部评审确认的实得项**：3D tapered枝干+挂叶簇；发光纸灯笼筒体、木盖、麻绳、流苏；腊味垂瓣带脂肪高光/绳结；整条银鱼（头/尾/鳍）；实心染织布卷；绳盘/麻袋/陶罐/果堆；船壳板缝、对接缝、铁钉、封闭舷缘；华表金环/金钩改木箍+麻绳；圆瓦脊链、桶形端盖；C1/C2/C6/C8 真实积云日出 HDRI；日光冷补光+低琥珀色；C10陡俯视降雾后对比增加；夯土矩形贴块/噪声杆改低对比椭圆+圆丘；门洞背板封天缝。
- **R4 五个评委仍拒绝的共同原因**（每条都带4K像素亲证）：
  1. **光学/制作证据**：EEVEE Next TAA12静帧批量、use_motion_blur=False、无lens/ISO/shutter EXIF、film-grade后期包装；评委的REAL条件明确把P1光学与P2木作/P6媒介作为必需GREEN，这在当前生产引擎下无法满足。
  2. **屋盖**：瓦垄仍是整齐肋条，檐口端盖像排成行的“硬币/药片”，攒尖/庑殿脊尖仍见角状/圆锥 horn（部分脊管已改珠链——R4 s5仍称“珠链不是搭瓦”）；未见错瓦、苔藓、破损、散瓦。
  3. **墙/门/招牌**：夯土墙仍被叫“noise-card”；椭圆修补在4K下成为灰暗椭圆+描边“scribbles”；各间仍 clone双木板门+平面金/灰方片；茶坊/楊家應症牌上遮片、橙红“印”贴纸依然抢眼；地平线尽头仍是空墙+海报矩形。
  4. **地面/城市**：棋盘石铺、方盒路缘、笔刷蓝灰路辙、锯齿状阴影边、规整梯田/屋排和105户“模型小镇”（HOUSES=105）不变；C10后期虽减雾但暖/绿地毯+clone天际仍在；水无波纹/尾流/浪花。
  5. **灯笼/货物**：R4灯具已成发光筒，但被评“无肋、无半透、无暖光外溢的平滑发光球”（全店铺灯调用仍无point light），部分过曝 clipped；布卷、绳盘、黑陶壶等被评 toy-primitive；C6天空窗口的部分方位几乎无云（HDRI积云主要在C1/C4/C8方向），C10地平线又有 razor seam与蓝水道楔形穿线。
- **结论**：R4 是真实的大跨步（props/树木/房屋/灯具在像素里终于存在；S4 6.3，盲判真实感22–30%），但五段无一达到 REAL，因此**未通过**。按用户“闸门通过前不要停止”的严格字面，任务不能宣称完成；按预算和可实现性，本轮交付为**当前最高质量但未获通过的版本**，问题清单与证据原样保留，不粉饰。
