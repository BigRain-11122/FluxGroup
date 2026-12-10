# SiliconToon 第三方技术参考署名（MIT）

SiliconToon 是硅基世界原创卡通渲染实现。算法思路参考下列开源项目（均为 MIT 许可，允许复制/修改/商用，条件为保留版权声明与许可全文）。**所有实现均为算法重写，未逐字复制任何上游源码**。

## 参考项目（GitHub API 实测星数 + 许可）

| 项目 | 星数 | 许可 | 借鉴的算法思路 | 仓库 |
|---|---|---|---|---|
| ColinLeung-NiloCat/UnityURPToonLitShaderExample | 7895 | MIT | 色阶光照三段拆分、inverted hull 描边、正交/透视描边补偿 | https://github.com/ColinLeung-NiloCat/UnityURPToonLitShaderExample |
| ChiliMilk/URP_Toon | 1356 | MIT | 阴影衰减驱动 ramp、阴影抗锯齿阶梯、多 pass 合批重排 | https://github.com/ChiliMilk/URP_Toon |
| Delt06/urp-toon-shader | 473 | MIT | ramp/step 双模式、CBUFFER 宏化防漂移、clip-space 等宽描边 | https://github.com/Delt06/urp-toon-shader |
| simplestargame/SimpleURPToonLitOutlineExample | 185 | MIT | object-space 法线外扩描边、精简共享库 | https://github.com/simplestargame/SimpleURPToonLitOutlineExample |

## 版权声明（上游原文）

- Copyright (c) 2020 ColinLeung-NiloCat
- Copyright (c) 2020 ChiliMilk
- Copyright (c) 2022 Vladislav Kantaev (Delt06)
- Copyright (c) 2022 simplestar-game

MIT License 全文见同目录 `MIT-<repo>.txt`。

## 禁区

- `stalomeow/StarRailNPRShader`（985★）为 **GPL-3.0**：仅阅读思路，任何代码/常量/文件结构不得复制进本工程，避免传染。
- 商业 Asset Store 资产（MK Toon / COZY）仅供功能对照，禁止复制其代码、shader、贴图、Profile、GUID。

## 硅基世界风格化水体（SiliconToon/Water）版权说明

- `Shaders/SiliconToon_Water.shader` 与 `Shaders/Includes/SiliconWaterCore.hlsl` 为**硅基世界原创实现**，2026-12-08。
- 已接入工程的商业资产 **StylizedWater2**（`Assets/StylizedWater2/`）仅作功能对照：**未复制其任何 shader 代码、贴图、shader 名或 GUID**；自研水体头文件内不引用、不 include、不依赖该资产。属性命名沿用图形学通用水体术语（如 `_ShallowColor`/`_WaveHeight` 等为业界通用叫法），属公有术语、非复制其专有表达。`check_ip_originality.py` 已把 `Assets/StylizedWater2` 纳入第三方比对源，实测自研水体对其 0 段 ≥8 行雷同（DUP_WINDOWS=0）。
- 水体算法基于公开数学原理（Gerstner 波色散、Schlick 菲涅尔、深度差泡沫、色阶量化），这些是公有领域数学公式，任何人可独立实现；本实现命名、参数、结构、注释均为我方自研。
- 差异化能力（强于商业水体）：与 SiliconWeather `_SW_*` 昼夜天气联动、色阶化浪/泡沫/高光（与 SiliconToon 地表/天空同一视觉语言）、世界 UV 连续、深浅三色 ramp、浅水透明排序。
- 依据钛金属律（算法不版权、表达版权）：本实现是"同原理的独立表达 + 自研命名/结构"，发布前由 `subsidiaries/cph4/tools/check_ip_originality.py` 硬闸复核。

## 地形 PBR 贴图（待确认来源）

- `Assets/Art/StylizedTerrain/PBR/` 有 **24 套 × 7 通道 = 168 张 1024² PNG**，**来源与授权尚未登记**。
- 现状与必须确认的三态（自产 / 购买随包 / CC0 下载）见
  `silicon-earth/docs/COMPLIANCE-TEXTURE-SOURCES-20261209.md`。
- **确认前不得对外发布含这些贴图的构建，也不得勾选「未使用第三方素材」。**
- 派生件 `<layer>_SiMask.png`（R=AO G=Roughness B=Height）由同目录三张自有通道合成，不引入新版权。

## 合规口径

1. 学算法思路 + 自己实现 + 本署名 = 最安全（算法本身不受版权保护，署名规避归属争议）。
2. 若将来直接复制上游代码片段，必须原样保留上游 MIT 头、放全文、改动处标 "modified"。
3. `subsidiaries/cph4/tools/check_ip_originality.py` 是发布前硬闸，PASS 才允许发布。

调研证据索引见 `subsidiaries/cph4/tools/github-toon-research.md`（18 条 raw URL + 行号）。
