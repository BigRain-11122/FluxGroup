# 审查 C · 工程集成 + MMO 大世界契合度（只读）
- 2026-12-08 · 只读审查：未改任何文件、未启动团结/引擎；证据行号相对 `D:\FluxGroup\silicon-earth\engine`。
- 一句话：**描边 Feature 属实且配置正确（唯一全绿项）；材质迁移"按路径分档"的前提被 POLYGON 共用材质证伪（BLOCK）；两套截图证据集体过期、最后一次 proof 崩溃未跑；版权链有一句可被证伪的绝对声明。**

## 1 描边 Feature —— PASS（3 处 P2）
| 检查项 | 实测 | 判定 |
|---|---|---|
| 子资产 | `Assets\Settings\VoxelForgeRenderer.asset:3` `& -8319994166672442817`，`:13` m_Name=SiToonOutline | ✅ |
| 注册 | `:65-66` m_RendererFeatures: {fileID: -8319994166672442817} | ✅ |
| ID 映射 | `:67` map=3fba2afa6271898c；fileID 无符号 0x8c897162fa2aba3f 按小端字节序 = 3f ba 2a fa 62 71 89 8c，**逐字节吻合** | ✅ |
| PassNames | `:24-25` = SiToonOutline；`Building:187 / Character:187 / Simple:148` 均有 `LightMode="SiToonOutline"` | ✅ |
| event/override/queue | `:18` 300=AfterRenderingOpaques；`:30` 0=None；`:19` Opaque 与三支 `"Queue"="Geometry"` 自洽 | ✅ |
| 运行证据 | `Logs/si-outline-feature.log:668,679,749` created=1 verified=1 shaderErrors=0 | ✅ |
- **P2-1 幂等只防重复、不纠错**：`SiToonOutlineFeatureSetup.cs:68` 命中 PassNames 即 `:72-73` already++/continue，已存在但误配 event/queue 的 feature 永不被修。修法：命中后回读比对 event/queue/override 并覆写；判据：故意把 Event 改成 500 复跑，须自动纠正回 300 且日志可证。
- **P2-2 重复注册窗口**：`:63-69` 仅遍历 `RenderObjects` 类型，其它类型 feature 若也带该 pass 会再建一个。修法：按 "同名 feature 计数==1" 判；判据：人为塞一个同 pass 的其它 feature，复跑不新增。
- **P2-3 非持久分支静默**：`:90` `if (EditorUtility.IsPersistent(rd))` 为 false 时仍走 `:93` 取 localId 再 ApplyModifiedProperties，可能 created++ 但不落盘。修法：else 直接 return false 并 LogError；判据：该分支下 SUMMARY 必为 FAIL。

## 2 材质迁移 —— P0×1 / P1×3 / P2×2
- **P0 分档前提被证伪（BLOCK）**：POLYGON 一个 atlas 材质被地表/门/树共用——`SM_Generic_Ground_01.prefab`、`SM_Bld_Door_01.prefab`、`SM_Generic_Tree_01.prefab` 的 m_Materials 全部指向 guid `dd41db2c…ab101` = `AD-048/PolygonStarter/Materials/PolygonStarter_Mat_01.mat`；该路径不含任何关键词，落到 `SiToonMaterialMigrator.cs:109 return "Ground"`。结果：门与树被刷成 Ground（无描边 + 世界投影 UV），Building/Simple 两档在真实 poly 资产上直接落空。
  修法：分档键由"材质路径"改为"使用方 prefab/场景角色 + 材质槽"，先建 material→role 计数表，冲突材质出实例化 clone；判据：迁移一条真实街区后同一 atlas 在地表/门/树三处分别呈现 Ground/Building/Simple（截图 + 材质实例清单）。
- **P1 默认桶过大**：`Logs/si-migrator-scan2.log:640` urpLit=2021 中 Ground=1441（71%）全部走 `:109` 兜底＝"没认出来的一律当地表"。修法：兜底改 NEEDS-REVIEW 不入档并输出未分类清单；判据：兜底比例 <10%。
- **P1 透明/玻璃零护栏**：迁移器全程不读 `_Surface/_SrcBlend/_DstBlend/_ZWrite/queue`；实测 POLYGON 1771 个 URP/Lit 材质中 1 个 `_Surface: 1`（`PolygonDog_Glass_01.mat`），换到 Ground（`SiliconToon_Ground.shader:48 "Queue"="Geometry"`）即变不透明。修法：按 `_Surface/_SURFACE_TYPE_TRANSPARENT` 单独分档或跳过；判据：迁移前后 renderQueue 与 transparent keyword 守恒。
- **P1 快照/回滚不闭合**：`:91 SaveAssets()` 先落盘、`:92 WriteSnapshot` 后写 → 中间被杀即"盘已改、无快照"；`DoRollback` 用 `Shader.Find(row.oldShader)` 按名字还原（:139-141），而头注释 `:6` 承诺存的是 **GUID**，包升级/改名即回滚失效。修法：先快照后落盘（或 temp+swap 事务）+ 存 GUID 反查；判据：apply 后强杀进程，rollback 还原数 == changed 且 0 失败。
- **P2 "属性零改值"的真实边界**：`_BaseMap/_BaseColor/_BumpMap/_Metallic/_Smoothness` 同名可继承、`_BaseMap_ST`+TRANSFORM_TEX 也在（Ground:10-17、:91、:155）✅；但 Simple 无 `_BumpMap/_Metallic/_Smoothness`（Simple:9-11）→ 253 个 Simple 材质丢法线与光滑度；URP/Lit 的 `_ALPHATEST_ON` 语义在 Simple 变成无条件 `clip(albedo.a-_Cutoff)`（Simple:124），行为不等价。修法：迁移后跑属性守恒审计 + 不支持属性显式清单；判据：守恒差 0。
- **P2 dry-run 也打 PASS**：`:99` `VERDICT=PASS` 只代表 failed==0，与 ARCHITECTURE §4b 自认的"假绿"同类。修法：改打 `VERDICT=SCANNED`。

## 3 场景集成 —— P1×2 / P2×2（另 3 项做法正确）
- **P1 Showcase 注释与实现不符**：`SiliconToonShowcase.cs:3` 称"搭一块 POLYGON 街景"，全脚本为 `CreatePrimitive`（`:46,57,71,80`），零 prefab 引用（ARCHITECTURE:47 已诚实标注"占位"，属注释级误导）。
- **P1 两套截图均过期，且最后一次 proof 崩溃**：`Showcase/*.png` 15:32:35 早于 Building.shader 15:33:20 与 Character.shader 15:51:41；`Showcase/Polygon/*.png` 15:46:55 早于 Character.shader，且 `Logs/si-polygon-proof3.log:135` 栈为 `HandleProjectAlreadyOpenInAnotherInstance`（工程被另一实例占用）→ 该次无 SUMMARY、无新图。即"POLYGON 实证"只对 15:46 那版 shader 成立。修法：截图/ shader mtime 守卫，图旧于 shader 即 FAIL 并重渲染；判据：CI 断言 `png.mtime >= max(shader.mtime)`。
- **P2 PASS 判据过弱**：`SiToonPolygonProof.cs:134` 仅 `instantiated>0 && swapped>0` 即 PASS，不校验像素；ARCHITECTURE:48 的"夜间不死黑、无洋红"无机器判据。修法：加均值亮度下限、洋红像素占比==0、四时刻直方图差阈值；判据：故意把 shader 写成洋红必须 FAIL。
- **P2 取景稳健性**：`:111` orthoSize=max(6,radius*1.25)、`:113` 机位 center+dir*3r，未按 960×540 的宽高比扩边，横向主体易出框；`:104` 用 Renderer.bounds 累加且未剔背景体。修法：按 aspect 取 max(w, h/aspect) + 渲染体白名单；判据：3 条街区内无出框、主体占画面 40~70%。
- 正确项：材质 `new Material(src)` 只克隆不写盘（:165）✅；`InstantiatePrefab` 且不存场景 ✅；`SetHour` 内部 `EnsureInitialized`（`SiliconWeatherSystem.cs:186`）绕开 EditMode 无 Awake 坑 ✅。

## 4 MMO 14 能力面（对照 `subsidiaries/cph4/tools/genshin-mmorpg-shader-gap.md`）
| # | 能力面 | 当前实测状态 | 结论 |
|---|---|---|---|
| 1 | 世界 UV/无缝 | `SiliconToonTriplanarUV` 零调用；Ground 仅 XZ worldUV 且 `_SiUseWorldUV=0`(Ground:40,167) | **P0 缺** |
| 2 | 色阶/LUT 一致 | 三色板同源；bands 分裂 4/4/4/3，Building 夜窗、Character rim 私算 | P0 部分 |
| 3 | 多区域/事件 | 单 host 无优先级刷全局 `_SW_*`，无区域回滚 | **P0 缺** |
| 4 | LOD/视距 | 静态 LOD 300/250/200/150，`m_EnableLODCrossFade: 0`(URP:43) | P1 |
| 5 | 角色蒙皮 | `ENABLE_VS_SKINNING` 有(Character:78)；proof 十字形，无蒙皮实例化 | **P0 缺(未验证)** |
| 6 | 阴影预算 | 4 级联/软阴影/120m(URP:91-92,100)；但仅 Ground 有 `_ADDITIONAL_LIGHTS`(Ground:74)，**Building/Character/Simple/Water 全无** → 夜间路灯打不亮建筑与角色 | **P0 缺** |
| 7 | 透明排序 | Water/Particle 已 Transparent(Water:46)；排序与深度策略未验 | P1 |
| 8 | 后处理/描边 cost | Volume 全空（`ShowcaseVolumeProfile.asset` components 5 个 null）；描边两套实现 | **P0 缺** |
| 9 | SRP Batcher/变体 | 开(URP:106)，无逐 shader 变体计数实测 | P1 |
| 10 | 昼夜天气 | `_SW_*` 按时段写入，但 sunrise/sunset 的 `_SW_LightColor` 同为 0.234 灰（proof2.log:744,786）→ 无晨昏暖色 | P1 |
| 11 | 平台档/色彩 | **`m_ActiveColorSpace: 0`=Gamma**（ProjectSettings.asset:53）；PCQualityAutoSelect 16:16 编译红、16:19 改后无复验 | **P0 缺** |
| 12 | 法线细节 | `_BumpMap` 声明但零采样，PBR 无切线法线 | P1 |
| 13 | 接触阴影/贴花 | 无 Decal/SSAO | P2 |
| 14 | 分区流送/材质落盘 | 2021 材质仍 URP/Lit，无流送单位 | **P0 缺** |
- 文档勘误 2 处（引用前须改）：gap #6 写 ShadowDistance=50m，实测 URP:91=**120**；gap #7 写"无自研 water"，16:06 起 `SiliconToon/Water` 已落盘并通过 7 支编译诊断（si-verify-all.log:740）。
- **距离 MMO 级可用的最短 3 步**：① 色彩地基——Gamma→Linear(ProjectSettings.asset:53) + 四时刻 Volume 实参 + 迁移分档改角色驱动，落一条真实街区；② 世界贴合——Triplanar 接线替换 Ground XZ-only，并给 Building/Character/Simple/Water 补 `_ADDITIONAL_LIGHTS`（夜间城市观感的最大单点收益）；③ 角色闭环——蒙皮 proof 复验 + 描边统一到 Core helper，同时出变体数/帧时基线。

## 5 版权链 —— P1×3 / P2×1
- **P1 NOTICE 的绝对声明可被证伪**：`NOTICE.md:31` 称"未复制其任何代码、**变量名**、常量、贴图、shader 名或 GUID"，但同名属性实存：SW2 `Shaders/Libraries/Input.hlsl:11 _ShallowColor / :46 _WaveSpeed / :66 _FoamColor / :92 _WaveHeight` ↔ `SiliconToon_Water.shader:11/20/13/19`（`_BaseColor` 属 Unity 约定不计）。这些是水体通用词，法律风险低，但表述绝对化即自设把柄。修法：改为"命名取通用水体术语，未复制其结构/函数/常量/贴图/GUID"；判据：NOTICE 内不再出现可被逐个字段反证的全称否定句。
- **P1 原创闸有盲区**：`subsidiaries/cph4/tools/check_ip_originality.py:27-31` THIRD_PARTY 只含 MK/MISC-049/MISC-060，**不含 `Assets/StylizedWater2`**（水体最近源）；`OWN`(:22) 仅 `Assets/SiliconToon`，`Assets/SiliconWeather` 5 个 .cs 完全不扫（COZY 比对源其实在库内）。今日实跑 `OWN_FILES=10 THIRD_FILES=252 DUP_WINDOWS=0 VERDICT=PASS`，故该 PASS 对"水体↔SW2""天气↔COZY"两组关系**不可证**。修法：SW2 入 THIRD_PARTY、OWN 扩到 SiliconWeather；判据：注入 8 行 SW2/COZY 片段做负控必须判红。
- **P1 MIT 全文缺失**：`NOTICE.md:21` 写"MIT License 全文见同目录 `MIT-<repo>.txt`"，而 `ThirdPartyLicenses/` 实际只有 NOTICE.md（+meta），4 份 `MIT-*.txt` 全部不存在 → 不满足 MIT"保留版权声明与许可全文"的条件。修法：补 4 份原文；判据：目录内文件数=5 且逐份含 Copyright+许可正文。
- **P2 研究件齐全** ✅：`genshin-mmorpg-shader-gap.md`(10.9K/16:00)、`genshin-water-recipe.md`(8.8K/16:03)、`stylizedwater2-analysis.md`(17.4K/16:07) 三份均落盘。

## 6 未完成项诚实性（抽查 3 个 [x]）
- item 7（描边注册）**真** ✅：YAML + 日志 + 4 支 shader pass 三重对得上（见 §1）。
- item 6（迁移 dry-run 数字）**真** ✅：与 `si-migrator-scan2.log:640` 逐字一致（"零改值"另有 §2 P2 边界）。
- item 8（POLYGON 实证）**部分假** ❌：数字真（`si-polygon-proof2.log:807` = instantiated=6/skipped=0/swapped=24/shots=4），但两套截图均早于最终 shader 改动、最后一次复跑因"工程被占用"崩溃，且"无洋红/不死黑"无机器判据 → 结论超前于证据。
- 附：ARCHITECTURE 未登记 16:04-16:19 新增的 `SiToonWaterProof`/`SiToonLinearize`/`PCQualityPresetBuilder`/`PCQualityAutoSelect`；后者在 `si-linearize.log:911-915` 有 3 个 CS 错误（只读属性被赋值），16:19 已改但**此后无任何编译日志**，故"当前工程可编译"与"Gamma 已转 Linear"均不可证（ProjectSettings 仍是 0）。

## 7 总裁决
- 描边链路：**放行**（唯一可通过项；3 个 P2 可在下次改动时顺带修）。
- 材质迁移：**BLOCK**。P0 未解前维持禁令，不得对 2021 个 URP/Lit 材质执行 `-apply`；先做"材质→角色"映射表与透明护栏，再单街区灰度。
- 场景证据：**需重出**。两套截图过期 + 最后一次 proof 崩溃；并补像素级判据（洋红/亮度/直方图）。
- 版权链：**条件放行**。改 NOTICE 绝对声明、补 4 份 MIT 全文、把 SW2 与 SiliconWeather 纳入原创闸并做负控。
- MMO 契合度：14 面中 8 面标 P0（#1/2/3/5/6/8/11/14，其中 #2 为部分），当前处于"单场景风格化可看、大世界不可用"阶段；最短路径按 §4 三步走，第 ① 步（Linear + Volume + 角色驱动分档）是后续一切观感结论的前置。
