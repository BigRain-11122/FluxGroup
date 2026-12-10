# 大世界卡通渲染体系 · 对标原神（MMO 级）需求清单与架构建议

- 日期 2026-12-08 · 大世界渲染架构专家席 · 只读调研，未改任何工程文件。
- 工程：`D:\FluxGroup\silicon-earth\engine`；团结 2022.3.62t19 / URP 14.2.0-t1（`Packages/manifest.json:11`）。
- 证据记号（除注明外均相对工程根）：`A`=Assets/SiliconToon/ARCHITECTURE.md；`C`=Assets/SiliconToon/Shaders/Includes/SiliconToonCore.hlsl；`I`=同目录 SiliconToonInput.hlsl；`G/B/Ch/S/Sk/P`=Assets/SiliconToon/Shaders/SiliconToon_{Ground,Building,Character,Simple,Sky,Particle}.shader；`W/WS`=Assets/SiliconWeather/Runtime/{SiliconWeatherSystem,SiliconWeatherState}.cs；`U/R`=Assets/Settings/{VoxelForgeURP,VoxelForgeRenderer}.asset；`V`=Assets/Art/StylizedTerrain/ShowcaseVolumeProfile.asset；`SG`=subsidiaries/cph4/tools/silicon-world-style-gap-20261208.md；`GH`=subsidiaries/cph4/tools/github-toon-research.md；`PS`=ProjectSettings/ProjectSettings.asset。
- 口径：**【实】**=本地文件实证；**【公】**=公开 NPR/开放世界常识（本次离线，未核一手官方论文）；**【推】**=基于【实】的工程推断，**不是**原神官方做法。只引用已实测数字，未标定处一律写"待测"。

## 0 现状能力边界

- 已有"一家人"骨架：6 支 shader 共享唯一视觉函数源（`A:16`），三色 ramp + fwidth 色阶 + 色阶 GGX/Fresnel + 阴影衰减驱动 ramp（`C:32-36,68-72,125-169`），24h 时钟 + 六权重天气写 `_SW_*` 全局（`W:17,131-169`；`WS:13-25`）。
- 已接通但没落盘：`SiToonOutline` 是 Renderer 唯一 feature（`R:14-19,68`）；URP 开 SRP Batcher（`U:106`）、4 级联（`U:92`）、软阴影（`U:100`）；但 2021/2545 个材质仍是 URP/Lit，迁移只 dry-run 过（`A:43`；`SG:32`）。
- 已实现却零调用：`SiliconToonTriplanarUV`（`C:90`）、`SiliconToonEdge`（`C:78`）、`SiliconToonStepAA`（`C:43`）在 6 支 shader 中均无调用点（对比 `S:179` 仅调用了 `SiliconToonOutlineExpand`）；`I:11-12` 的 CBUFFER 宏也未被 shader 采用，`A:38` 承认"各 shader 保留内联 CBUFFER"。
- 观感链路断点：Volume 全空（`V:16-20`）；色彩空间仍是 Gamma（`PS:53`）；场景只有 2 个非城市样本（`SG:34`）；无自研水体（`SG:35`）、天气不可见（`SG:36`）。
- 已知未验证：SkinnedMeshRenderer 角色在 proof 中呈十字形（`A:47`）；`_BumpMap` 在 G/Ch 中声明但工程内无 `SAMPLE_TEXTURE2D(_BumpMap, ...)` 调用，法线来自顶点（`G:154`；`Ch:136`）。

## 0.5 对标口径（防止把推断当事实）

- **【公】原神级 NPR 的可观察特征**：多段 ramp/cel 明暗、面部定向阴影与头发遮罩、反向外壳描边、区域化色彩脚本、昼夜循环、PC/移动分档、开放世界分区流送。本次离线，**不宣称**其内部 shader 结构、参数数量或引擎实现细节。
- **【实】可核的同类工艺**：ramp 贴图与数值 step 双档、SDF 脸影需对称脸 UV + hair mask RenderFeature、四库描边全部 inverted hull（`GH:33-34,40-46,55-64,81`）。这些是**可借鉴的公开实现**，不是原神源码。
- **【推】本报告所有"MMO 必须"均从"多区域 + 多事件 + 长时驻留 + 多端"四条约束推导**：单点全局参数、单次迁移、单场景验证在此约束下不成立。

## 1 能力面清单（14 项）

| # | 能力面 | 现状缺口（证据） | 为什么 MMO 必须 | P | 验收判据 |
|---|---|---|---|---|---|
| 1 | 连续世界 UV / 面投影无缝 | 有 `SiliconToonTriplanarUV`（`C:90`）但零调用；Ground 仅 `positionWS.xz/_SiWorldTile` 且开关默认关（`G:40,167`）；无法线主轴选择 | 跨 chunk/国别拼接时纹理跳缝会直接暴露世界边界 | P0 | 相邻 12m 块与跨区同材质并排截图，接缝像素差=0；开关前后可复现 |
| 2 | 色阶/ramp 一致性与 LUT 档 | 全程序化三段 ramp（`C:68`），无 mask/LUT 档；bands 默认值 G/B/S=4、Ch=3（`G:32,B:31,S:24,Ch:28`）；Building 自建夜窗权重（`B:172-173`）、Character 自建 rim（`Ch:166-170`），违反 `A:16` | 多区域/多事件必须同一视觉语言，否则"切换即换游戏" | P0 | 同光同 albedo 的 T3/T1 四时段并排，色阶边界位置一致；差异仅物理细节 |
| 3 | 多区域/多事件风格切换 | 单一 host 每帧无条件刷全局 `_SW_*`（`W:76-81,143-166`）；无区域优先级/回滚；天气仅 6 权重通道（`WS:13-25`） | 两个区域两种天气同屏时会互抢全局；事件结束需恢复 | P0 | 双区异天气同屏无全屏跳变；事件 begin/end 参数可回滚 |
| 4 | 视距分级 / LOD 策略 | URP LOD crossfade 关（`U:43`）；shader 只有静态 `LOD 300/250/200/150`（`G:52,B:56,Ch:54,S:45`），无距离驱动分支 | 大世界 overdraw/draw 必按距离削减，否则端档不可控 | P1 | 近/中/远三档截图无 pop，差异阈值待标定；**先重新论证** |
| 5 | 角色蒙皮 + GPU instancing | `ENABLE_VS_SKINNING` 已声明（`Ch:78`）但 proof 呈十字形（`A:47`）；仅普通 `multi_compile_instancing`，无蒙皮实例化；无 face shadow/hair mask（`GH:81`） | 人群/NPC/载具是 MMO 基本负载；角色是最强风格载体 | P0 | SkinnedMeshRenderer 同屏 N 个，描边/阴影随骨骼，无十字；实例化命中数可测 |
| 6 | 阴影级联 / 软阴影预算 | ShadowDistance=50m、4 级联（`U:91-92`）、软阴影开（`U:100`）、额外光阴影开且 8 灯/物件（`U:50-51`）；Character 未声明 `_ADDITIONAL_LIGHTS` pragma（`Ch:74-79`） | 50m 在大世界不够；多事件多光源会打爆阴影图 | P0 | 远端阴影覆盖半径目标待测；级联边界无硬切；低档降级路径明确 |
| 7 | 透明排序（水体/玻璃/雨幕） | 6 支中仅 Particle 为 Transparent（`P:40-41`）；无自研 water（`SG:35`）；Scenes 零 SiliconToon/StylizedWater2 引用；工程有第三方 StylizedWater2 但未接入 | 雨幕+水面+玻璃同屏是开放世界常态 | P1 | 三种透明体同屏无穿帮；队列/深度写入策略可复现 |
| 8 | 后处理与描边 cost | Volume components 全空（`V:16-20`）；Renderer 仅一个 feature（`R:68`）；描边两套实现：Simple 用 Core helper（`S:179`），B/Ch 用 `dist*0.0015`（`B:225-226,Ch:224-225`） | 批量角色描边 pass 翻倍；调色是观感第一来源 | P0 | 四时段各一套 Volume 参数；描边有 PC/低档开关；draw call 增量实测 |
| 9 | SRP Batcher / 变体预算 | SRP Batcher 开（`U:106`），但 CBUFFER 按 pass 手工重复（`A:38`；`I:11-12` 宏未用）；目标 <300 变体/shader（`A:72`），日志级别 0（`U:185`）无实测 | 多分支 × 多区域 × 多档位会指数膨胀 | P1 | 打开变体日志，逐 shader 计数 ≤300；附 SRP Batcher 命中报告 |
| 10 | 昼夜天气联动与事件编排 | 全局写单点（`W:131-169`），`RequestWeather` 仅切目标权重（`W:192`）；天气本身不可见（`SG:36`） | 事件需与天气/时段叠加且可撤销 | P1 | 24h 四时刻 `_SW_*` 数值复现（`A:49`）；事件撤销后回到基线 |
| 11 | GPU 占用与档位（含移动端） | 已转 PC Steam（`SG:78`）但 Gamma 未改（`PS:53`）；MSAA4 + 8 灯（`U:28,50`）为 PC 档；无 LOD/变体/帧率基线（`SG:54`） | 用户明确要移动端档位；与 PC 首发令冲突，**需裁决** | P1 | 高/低两档显式列出关闭项；两档实测帧时，不填未测数字 |
| 12 | 法线细节 / 卡通 PBR 内核 | `SiliconToonPBR` 入参无 tangent-space 法线（`C:125-131`）；`_BumpMap` 零采样；法线走顶点（`G:154`） | 近景角色与地表需要法线细节，否则"塑料感" | P1 | 法线开关前后可见差异；真实编译诊断 0 error（`A:53` 假绿坑） |
| 13 | 接触阴影 / 贴花 / 体积感 | Renderer 只有一个 feature（`R:68`）；无 Decal/SSAO（`SG:44-49`） | 大场景物件"浮"会立刻显廉价 | P2 | 近景接触阴影可开关；低档可关且有替代 |
| 14 | 分区流送与材质落盘 | 2021 材质仍 URP/Lit（`A:43`）；场景仅 2 个非城市样本（`SG:34`）；皮肤路径未验证（`A:47`） | 流送单位必须是可复用的材质/变体集，而非临时换 shader | P0 | 一条真实 POLYGON 街区完成迁移并留四时段截图（`A:47`） |

## 2 最小可行升级顺序（先做 3 件，最接近原神观感）

1. **统一色彩地基**：`PS:53` Gamma→Linear → 四时段 Volume 参数（`V:16-20` 当前全空）→ 把 Building 夜窗、Character rim 的私算收敛回 `C`（`B:172-173,Ch:166-170`），并补可选 ramp/LUT 档（`GH:40-46`）。这是"高级感"最大杠杆。
2. **世界 UV + 一条真实街区落盘**：启用 `C:90` 的主轴投影替代 `G:167` 的 XZ-only，按材质分区（地表/墙/角色/发光）小步迁移一条 POLYGON 街区（`A:43,47`），保留四时段同机位截图。
3. **角色 NPR 闭环**：先过蒙皮十字形（`A:47`），再把 B/Ch 描边统一到 `C:54` 的等宽 helper（`S:179` 已验证路径），补 face shadow / hair mask Evaluate（`GH:81`，属【推】需美术确认）。阴影距离与 LOD 排在第四位，因二者是"距离问题"不是"风格问题"。

## 3 "看起来高级"的关键（不是堆 pass）

- **色阶/ramp 一致性**：三色板 + 同一 `SiliconToonStep` 是全体系的身份证（`A:1,16`；`C:32,68`）；bands 默认值已经分裂（`G:32,Ch:28`），先统一再谈特效。
- **光色统一**：天气单点覆盖光向/光色/环境托底是现有正确设计（`C:134-137`；`W:143-147`）；风险是各 shader 私算（`B:172`），必须收口。
- **抗闪烁**：`C:32-36,43-46` 已用 `fwidth`；但 StepAA/Edge 未接线，远距离色阶抖动尚未验收；接线前不要新增第二套抗锯齿。
- **世界 UV 连续性**：`C:90` 写完不用（`G:167`），这是跨区最显眼的破绽，优先级高于任何新特效。
- **材质分区而非单一大 shader**：`A:2` 的 T3/T2/T1/T0 分级是对的；扩功能应加"档"而非给每支加 keyword（`A:72` 的变体上限）。

## 4 冲突、边界与下一步

- **LOD 旧令已失效**：体素线"禁 LOD"见 `D:\FluxGroup\CODELY.md:39`，该令明示"覆盖体素线全部旧令"、现役为 3D URP 线；本报告把 LOD 列为 P1"重新论证"，不是沿用旧禁令。
- **平台令冲突**：用户提供移动端档位要求，工程当前令为 PC Steam 首发（`SG:78`）；本报告只要求"两档可用 + 明确关闭项"，不替用户改平台决策。
- **【公】/【推】不得升格**：第 0.5 节的原神特征未取得一手官方披露；任何"原神就是这样实现"的断言在本报告内均不成立。
- **验收纪律**：沿用 `A:53` 的真实编译诊断（`ShaderUtil.ShaderHasError` + `GetShaderMessages`），`-logFile` 零 Shader error 不算数。
