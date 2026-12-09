# 美术审美审查结论（2026-12-08）

> 独立审查席输出，未运行引擎；以下为静态代码证据与参数级风险推断，需四时段截图复核。

## 1. 自洽性：骨架统一，成品分裂
- 共用三段 ramp/色阶（Core:24-56,76）是优点；但 Ground 与 Building 阴影/高光色、软化度、环境底各自写死且不同（Gnd:35-38 vs Bld:31-43），Sky 又用另一套 `_Si*`（Sky:9-16），无唯一色板权威。
- 廉价/AI 感具体点：
  1. `SiliconToonEdge`/`SiliconToonTriplanarUV` 只定义未调用（Core:86,98），无局部轮廓/接缝细节，只有一刀切深蓝描边（Bld:43-44）。
  2. 描边按 dist 线性外扩而非屏幕等宽（Bld:226），与注释矛盾。
  3. 环境项双重计入：Core:174 + Gnd:208 / Bld:165，阴影被托平、缺接触感。
  4. 世界投影 UV 默认关闭（Gnd:40），12m 块会跳缝。
  5. Sky hash 星点 + value noise 云（Sky:63-87,124）是典型程序化“算法味”。
  6. 工程侧主因：2545 材质中 2021 仍 URP/Lit、后处理为空、Gamma（Gap:32,33,82）——其中 Gamma 已修为 Linear，后处理仍空。

## 2. 昼夜断裂风险：高
- 夜：Building 无 `_ADDITIONAL_LIGHTS` 分支，只有窗灯；`nightWeight` 硬假设 `_SW_AmbientMin∈[0.06,0.22]`（Bld:172），天气未接管时=0 → 窗灯恒定 0.15 倍，立面死黑。
- 午：太阳盘+光晕 ×2.2（Sky:133）、`_SiExposure` 全局乘（Sky:139）、HDR 色（Sky:9-13），无 Tonemapping → 削顶发白；Ground 附加光逐盏叠加无上限（Gnd:196）。
- 窗灯吞轮廓：强度上限 8（Bld:40），`nightWeight=1` 时窗亮可远高于描边色（Bld:44），接 Bloom 会盖掉 0.9px 描边。
- Sky 走 `_Si*` 私有全局不算雾（Sky:43,48-56），Gnd/Bld 走 MixFog 与 `_SW_*`（Gnd:210，Core:145）→ 雨雾时段地平线色/光向脱节。

## 3. 与 SW2/COZY 冲突
- SW2 是连续菲涅尔/反射/细高光，与本体系 2–4 档硬色阶（Core:76,161）和 Recipe:11-15 的“2–3 级硬边、柔光大块”直接相冲；SW2 不读 `_SW_*`，昼夜不同步。
- COZY 自带时钟/季节/雨雪与 SiliconWeather 双时钟（Gap:27-28）；其云层与 Sky 程序云（Sky:75）并存、湿地面 PBR 与卡通色阶并列。
- Sky 不吃雾而 COZY 雾生效 → 天空与城市雾色断带（Sky:43）。

## 4. 最高优先级 3 条
- **A 色彩权威**：建四时段 Volume（Tonemapping/Bloom 受控/Color Adjustments），把 Ground/Building/Sky 的 tint 收成同一组全局参数，压太阳盘与 `_SiExposure`。
- **B 单一天气/雾权威**：Sky 改读 `_SW_*` 并补大气透视，修 `nightWeight` 回退与窗灯上限，SW2/COZY 只做粒子/云源或禁用重复视觉层。
- **C 轮廓与落地**：启用或删除 Edge/Triplanar（Core:86,98），按材质分档描边色/宽并让窗灯受轮廓对比约束；先迁移 Showcase 街+24 块地表留四时段截图，再全量。

边界：仅静态代码/文档审查，无实机截图；“发光吞轮廓/过曝”为参数级高风险推断，需四时段截图复核。
