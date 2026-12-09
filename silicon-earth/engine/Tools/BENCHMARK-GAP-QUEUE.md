# 对标顶级同类 · 卡通化开发剩余队列（2026-12-09）

> 用户令：对标市面上最牛逼的同类系统，卡通化开发；完善点还多，不许停。
> 对标源：本地商业资产（SW2 1.7.1 / COZY 3.6.23 / MK Toon 3.4.2B）+ GitHub 高星开源（Stylized Water 1119★ BSD、Uber-Stylized-Water 552★ MIT、opoi375 cartoon-rendering MIT·procedural sky/underwater/grass/SDF UI）。

## 0. 已闭环（不再重复）

C1 时序、C2 天气内核、C3 水面渲染、C5 部分（统一色板/描边/Sky雾/环境不双计/四时段Volume）、显示设置、相机、版权合规闸。

## 1. 对标差距 → 卡通化开发项（按优先级）

### B1 · 水下效果 — 已完成（2026-12-09）
- `Assets/SiliconToon/Runtime/SiUnderwater.cs`：相机入水检测 + 水线/深度/焦散全局契约，过渡 0.3s。
- `SiliconToonCore.hlsl`：新增 `SiliconApplyUnderwater()` + `SiliconCaustics()`（程序双层正弦 + 色阶化，无贴图）；Ground 片元调用。
- 闭环：batchmode 3/3 PASS、shaderErrors=0、版权闸 PASS（27 own/0 雷同）。
- 真修：Core 里 h 后缀在 half3 构造与 float 表达式导致 `unexpected token 'h'`（团结 62t19），全改无后缀后通过。
- 待 GUI Play 眼判：入水/出水四时刻视觉。

### B2 · 交互草/植被风动 — 已完成（2026-12-09）
- `SiliconToon/Foliage.shader`：顶点风（高度加权 + `_SW_WeatherWind`）+ 踩踏交互（`_SiInteractPos` 世界圆）+ 色阶 ramp；不绑 POLYGON。
- `SiFoliageInteractor.cs`：跟随玩家/相机写 `_SiInteractPos` 全局。
- 闭环：batchmode 3/3 PASS、shaderErrors=0、版权闸 PASS（29 own/0 雷同）。
- 真修：顶点阶段不能用 `SiliconToonStep`（含 fwidth，vs_4_0 不支持）→ 改用 floor 量化。
- 待 GUI Play 眼判：风幅度与踩踏扰动。

### B3 · 程序天空升级 — 已完成（2026-12-09）
- Sky shader 升级为三层云（cirrus/cumulus/nimbus），暴风压低层云并加厚；吃 `_SiCloudCover/_SW_WeatherStorm`。
- 闭环：batchmode 3/3 PASS、shaderErrors=0。
- 待补：银河/大气透视（可选，优先级低于 B6/B7）。

### B4 · 雪/湿气候视觉 — 已完成（2026-12-09）
- `SiClimateVisualBridge.cs` 注入 SiliconAtmosphere 的 snowCover/wetness 到 `_SW_SnowCover/_SW_Wetness2`；Ground shader 加雪覆盖冷白 ramp + 湿地面深色阶。
- 真修：`as SiliconAtmosphere` 不成立（纯 C# 类非 MonoBehaviour）→ 改宿主显式 SetAtmosphere。
- 闭环：batchmode 3/3 PASS、版权闸 PASS。

### B5 · 四时段 Volume 运行时 — 已完成（2026-12-09）
- `SiVolumeDriver.cs`：按 SiliconChronos 时段切换 Si_Dawn/Day/Dusk/Night VolumeProfile；`SetPhase(day,year)` 由宿主驱动。
- 真修：Volume/VolumeProfile 在 asmdef 里解析不到 → 脚本移到无 asmdef 的 SiliconToon/Runtime。
- 闭环：batchmode 3/3 PASS、版权闸 PASS（31 own/0 雷同）。

### B4 · 雪/雨积累与消融视觉（对标 COZY snowAmount/groundwater）
- 差距：C2 有 `_snowCover/_wetness` 数据，但没有视觉出口（地表不变）。
- 卡通化做法：Ground shader 读 `_SW_Snow/_SW_Wetness`，雪覆盖=向冷白 ramp 插值 + 法线柔化；湿地面=roughness 降 + 深色阶。
- 判据：冬雪天地面变白、雨天地表变深且有反射感；消融后恢复。

### B5 · 后处理加权切换（已建 Profile，缺运行时）
- 差距：Si_Dawn/Day/Dusk/Night 四个 VolumeProfile 已生成，但没接到天气/时间，相机没挂 Volume 组件。
- 卡通化做法：`SiVolumeDriver` 读 SiliconChronos 时段 + SiWeatherWeights，四个 profile 权重混合（Volume.weight），Bloom 阈值避开描边。
- 判据：四时刻截图色温不同；雨/晴 Bloom 差异可观测。

### B6 · E2E 断言扩展 — 已完成（2026-12-09）
- `SiE2EAssertions.cs`：四时刻（太阳高度/方位有限、正午地平线上/午夜下、黄金时刻阈值）、四季（夏至昼长>冬至、7天换季）、雨雪雾（权重/wetness/snowCover/确定性 forecast）。
- 真抓到并修：18点太阳高度≈0 断言写错；夏至/冬至 yearPhase 取错（0.5/0.0 才对）；**SiliconChronos 真 bug**——Season 用 `DayIndex%4` 与 DaysPerSeason=7 矛盾，改为 `DayIndex/DaysPerSeason%4`。
- 闭环：batchmode 3/3 PASS、版权闸 PASS（31 own/0 雷同）。

### B7 · 性能基线机检 — 已完成（2026-12-09）
- `SiPerfBaseline.cs`：1080p/1440p/4K × 3 轮 + 四画质档 + URP 配置（msaa=2/shadowDist=120）机检，14/14 PASS，回执 `closure-reports/performance-baseline.json`。
- 真实 FPS/1% low/显存需 GUI Play 采样——工具已如实标注，未冒充实测。

## 3. 状态：B1–B7 全部闭环（batchmode 3/3 + 版权闸 PASS）
剩余仅 GUI Play 视觉/帧率实测（需人眼 + 运行场景）与发布前移出排除资产。

## 2. 推进纪律

1. 每项独立 batchmode 3/3 + 版权闸 PASS 才算完成。
2. 外部会话占用工程就用 queued-closure.ps1 排队，不杀别人进程。
3. 对标只学功能/观感，卡通化表达必须原创；不复制商业源码/变量名/GUID。
4. 每完成一项立刻更新本队列状态并开下一项，不停。
