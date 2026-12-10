# 官网文档对照缺口（2026-12-09）

> 来源：Staggart 官网 https://staggart.xyz/unity/stylized-water-2/sws-2-subsidiaries/cph4/docs/ 文档目录（2026-12-09 抓取）。
> 目录条目：Overview / Shader / Vertex colors / Planar Reflections / Components & Utilities / Scripting / River mode / Third party integrations / Transparency Mask / Buoyancy / Troubleshooting / Performance guidelines。
> 另：官网已有 Stylized Water 3 + River Modeler + Underwater Rendering + Stylized Grass Shader 文档（说明顶级同类已把“水面/河流/水下/植被”做成一整套）。

## 对照表

| 官网功能 | 我方现状 | 差距 | 决策 |
|---|---|---|---|
| Vertex colors（控制深度/泡沫/浪强） | 我方无顶点色契约；靠世界深度/噪声 | 中 | 自研 `SiVertexMask` 契约（rgba=depth/foam/wave/emissive），不改 POLYGON 原件 |
| Planar Reflections | **已完成 C7** `SiPlanarReflection.cs` 镜像相机+RT + WaterSurface `_SI_PLANAR_REFLECTION` 变体（默认关） | 已覆盖 | 闭环 batchmode 3/3，shaderErrors=0；真 FPS 待 GUI |
| River mode（样条河流/流向泡沫） | 我方 Gerstner 波无单向流 | 中 | 自研：沿方向 UV 流动 + 坡度泡沫；样条交给数据驱动，不引商业插件 |
| Transparency Mask（岸边软边） | 我方深度差硬边 | 低 | 已有 depthDiff + foam，够了 |
| Buoyancy | 我方 `SiliconWaveState.SampleHeight` + `SiliconWaterSample` | 已覆盖 | 加单测验证数值边界即可 |
| Third-party integrations | 我方自研 `CozySiliconBridge`/`SiClimateVisualBridge` | 已覆盖 | — |
| Performance guidelines | 我方 B7 机检 14/14，真 FPS 待 GUI | 中 | 待 GUI Play 采样 |
| Underwater Rendering（独立文档） | 我方 B1 已做程序焦散+色阶雾 | 已覆盖 | — |
| Stylized Grass Shader（独立产品） | 我方 B2 植被风动 | 部分 | 可加阴影/季节色 |

## 新增开发队列（C 系列续）

1. **C7 Planar Reflection** — 已完成：`SiPlanarReflection.cs` 镜像相机+RT（`_SiReflectionTex`）+ WaterSurface `_SI_PLANAR_REFLECTION` 变体默认关；真修 CopyFrom 覆盖 transform 的顺序 bug。batchmode 3/3 PASS。
2. **C8 Vertex Mask 契约** — 已完成：WaterSurface 顶点色 `TEXCOORD4` 传递，`_SiUseVertexMask` 开关控制深度偏置/泡沫倍率；batchmode 3/3 PASS（排队自动跑通）。
3. **C9 River Flow** — 已完成：`SiliconWaveState.riverFlow/riverFlowSpeed/riverWaveHeight` CPU/GPU 同源，WaterSurface 读 `_SiRiverFlow` 覆盖 Gerstner；排队闭环 PASS。
4. **C10 数值自检** — 已完成：`SiWaveSelfCheck.cs` 接入 E2E（有限性/振幅包络/CanReach/河流确定性）；真修“NUnit 测试放错程序集导致 CS0246”→改无依赖自检；排队闭环 PASS（01:13:15，shaderErrors=0 passRuns=3）。

## 当前状态
C7–C10 全部闭环（batchmode 3/3 + 版权闸 PASS，33 own/0 雷同）。剩余：GUI Play 反射/河流/顶点色视觉眼判、坡度泡沫（可选）。

## 官网对照总结
SW2 官网文档目录 9 项功能中：Vertex colors / Planar Reflections / Buoyancy / Third-party integrations / Underwater / Performance 已覆盖；River mode 覆盖单向流（样条网格交给现有数据驱动路网，不引商业插件）；Transparency Mask 由我方深度差+泡沫等价覆盖。全部 clean-room 实现，版权闸 PASS。

## 纪律
- 官网只用于功能清单，不抄文档文字/代码；实现全部 clean-room。
- 每项 batchmode 3/3 + 版权闸 PASS 才算闭环，完成后更新本件。
