# 硅基世界自研天气系统设计规格（SiliconWeather v0.1）

- 日期 2026-12-08｜工程 `D:\FluxGroup\silicon-earth\engine`｜团结 2022.3.62t19 + URP 14.2.0-t1。
- 性质：**只读拆解 COZY 3.6.23 的架构思路，全部实现另起炉灶**。证据只用于说明"为什么这样分层"，不作为代码模板。
- 引用前缀：`C/` = `Assets/_External/Vendor/ThirdParty/VFX/MISC-049/Packages/com.distantlands.cozy.core/`；行号取自本轮实读。
- 美术约束：`ART-DIRECTION.md` 固定正交俯视、大轮廓、材质分区、发光独立、无硬烘焙日光。

---

## ① COZY 架构拆解（证据 + 提炼的思路）

**1.1 单中心 + 五阶段帧循环。** `CozyWeather`（"weather sphere"）自己是 `CozySystem`，持有所有渲染目标与全局状态字段（`C/Runtime/Core/CozyWeather.cs:262-263, 409`）；`Update()` 每帧固定发五段事件：`FrameReset → UpdateWeatherWeights → UpdateFXWeights → PropogateVariables → CozyUpdateLoop`（`CozyWeather.cs:357-372, 669-676`）。提炼：把"清零 / 决策 / 效果强度 / 写渲染 / 连续运动"拆成有序流水线，而不是让每个模块各自在 Update 里抢写全局状态。

**1.2 时间轴是 0–1 归一化标量。** `CozyTimeModule.currentTime` 为 `MeridiemTime`（0–1 覆盖一天），`ManageTime()` 用 `modifiedTimeSpeed × Time.deltaTime` 推进，`modifiedTimeSpeed = timeMovementSpeed × ... ÷ 1440`，越界时 `ConstrainTime()/ChangeDay()` 进位到日/年（`C/Runtime/Modules/CozyTimeModule.cs:103, 228, 238`）。日出/日落默认 `0.25 / 0.75`（同文件 `:183`）。`modifiedDayPercentage` 可经 Transit 模块重映射（`:22`）。提炼：一切颜色/光照查表都以单一 `t∈[0,1]` 为键，模块不各自读时钟。

**1.3 天气是"加权混合"而非硬切换。** `CozyEcosystem` 维护 `List<WeatherRelation{profile, weight}>`，可选 manual/forecast/dailyForecast/automatic/random 五种选天策略（`:20`）；切换时 `SetWeather(prof, transitionTime)` 把新 profile 以 weight=0 插入并渐入（`:269`），`UpdateEcosystem()` 递减计时器、`ClampEcosystem()` 归一化权重和为 1（`:167, 229`）。`CozyWeatherModule` 汇总全局与各 biome 的加权 profile、`UpdateWeatherByWeight()` 做最终归一化（`:204, 274`），最强 profile 变化时才 `RaiseOnWeatherChange()`（`:107-120`）。`WeatherProfile.SetWeatherWeight(w)` 把权重广播给每个 `FXProfile.PlayEffect(w)`（`C/Runtime/Data/WeatherProfile.cs:35`）。提炼：状态机输出的是**连续权重向量**，视觉层按权重叠加；事件只在"最强态"跳变时发一次。

**1.4 模块靠事件解耦，靠权重/优先级合并。** `CozyModule.InitializeModule()` 订阅上述五个静态事件（`:83`），子类只需 override 对应钩子（`:104-116`）；`SystemTimeModule` 与 `CozyTimeModule` 互斥由 `CheckIfModuleCanBeAdded` 守卫（`CozyTimeModule.cs:45-55`）。多 `CozySystem` 时按 `priority` 分组、`targetWeight` 分配，主系统权重 = `1 - Σbiome`（`C/Runtime/Core/CozySystem.cs:9-19`；`C/Runtime/Core/CozyBiomeModule.cs:113-164`）。提炼：模块可插拔 + 空间权重混合，是"多区域天气"的关键。

**1.5 Profile 用 ScriptableObject 分层。** 所有配置继承空壳 `CozyProfile : ScriptableObject`（`C/Runtime/Core/CozyProfile.cs:11-13`）；`AtmosphereProfile` 的每个字段是 `VariableProperty{mode=constant|interpolate, colorVal/gradientVal, floatVal/curveVal, overrideValue}`（`C/Runtime/Utility/CustomProperty.cs:14-26, 47, 53`），按 `t` 求值 `GetColorValue(t)/GetFloatValue(t)`（`C/Runtime/Modules/CozyAtmosphereModule.cs:47-140`）。`ForecastProfile` 资产只是 `profilesToForecast` 的 GUID 列表 + `initialProfile/forecastLength/startWeatherWith`（`C/Content/Resources/Profiles/Forecast Profiles/Simple Forecast Profile.asset:13-27`）；天气 profile 自身带 `minTime/maxTime/chance/forecastNext/FX[]`（`C/Runtime/Data/WeatherProfile.cs:14-29`）。提炼：**曲线/渐变即"昼夜色温表"，天气 profile 即"状态节点"，forecast 即"转移表"**——三层 SO 分离。

**1.6 渲染出口是全局 shader 变量。** `UpdateShaderVariables()` 集中 `Shader.SetGlobalColor/Float/Texture`（`CozyWeather.cs:754, 807-880`），ID 用 `Shader.PropertyToID` 缓存（`C/Runtime/Utility/CozyShaderIDs.cs:9+`）；同时写 `RenderSettings.ambientSkyColor` 等 Trilight（`CozyWeather.cs:967-968`）。风把 `CZY_WindTime/CZY_WindDirection` 写全局（`CozyWindModule.cs:60-88`），气候把 `CZY_WetnessAmount/CZY_SnowAmount` 写全局（`CozyClimateModule.cs:91-92`）。提炼：唯一写入口 + ID 缓存 + 全局参数广播，是 shader 联动的正确姿势（**变量名与 ID 表不得照抄**）。

---

## ② 自研模块清单与数据流

单一宿主 `SiliconWeatherSystem`（等价 weather sphere，但自写字段/命名），模块通过本地事件总线挂五段钩子，**不继承、不引用任何 COZY 类型**：

| 模块 | 职责 | 输入 → 输出 |
|---|---|---|
| `TimeEngine` | 唯一时钟：`t∈[0,1]`、日/年进位、倍速/暂停、日出日落角 | Profile(时长/倍速曲线) → `DayContext{t, sunAltitude, isNight}` |
| `WeatherStateMachine` | 选态、状态权重向量、驻留计时、转移判定、crossfade | `DayContext` + `ClimateContext` + ForecastProfile → `WeatherWeights{晴,多云,雨,雪,雾,雷}` |
| `SkyController` | 按 `t` 采样昼夜色卡，驱动太阳/月亮方向、天穹色、环境光、Volume 白平衡 | `DayContext` + AtmosphereProfile → 全局 shader 变量 + RenderSettings/Volume |
| `PrecipitationController` | 按雨/雪权重生成/回收 URP 粒子，控制发射率、碰撞湿痕 | `WeatherWeights` + `WindContext` → 粒子系统启用与强度 |
| `WindController` | Perlin 风向缓变、阵风、全局风矢量、驱动植被/云/雪偏移 | Profile → `_SW_WindDir/_SW_WindStrength` + `WindZone` |
| `FogController` | 雾浓度/高度/颜色分层，按天气权重叠加 | `WeatherWeights` + AtmosphereProfile → 全局 `_SW_Fog*` + Volume Fog |

数据流：`TimeEngine → WeatherStateMachine → {Sky, Precipitation, Wind, Fog} → ShaderGlobals/Volume/Particles`；`Wind/Climate` 的湿度、温度回灌 `WeatherStateMachine` 作为转移条件。每个模块只写自己名下的变量，宿主统一 flush。

---

## ③ 24 小时循环需求

- **太阳高度角**：自写 `alt = sin(2π(t - 0.25)) × maxAlt`（t=0 午夜 -90°、0.25 日出 0°、0.5 正午 +90°、0.75 日落 0°）。用 `smoothstep` 定义 dawn 0.22–0.28 / dusk 0.72–0.78 过渡带，避免硬切。
- **昼夜色温/环境光/天空色**：`AtmosphereProfileSW` 用自研 `CurveProperty`（`constant | curve | gradient`）按 `t` 采样：skyZenith/horizon、sunlightColor（暖 2600K→中性 5600K）、ambientZenith/equator、ambientMultiplier；夜间天顶取冷蓝紫而非纯黑。`RenderSettings.ambientMode = Trilight` 由 SkyController 独占写入。
- **与 SiliconToon 联动**：`SiliconToonCore.hlsl` 的 `SiliconToonLighting(..., ambientMin)` 已用 half-lambert + ramp。"夜晚压暗不死黑"落地为：①主光 `_SW_LightColor` 按色温曲线降强度；②`_SW_AmbientMin` 夜晚保底 0.18–0.25（白天 0.05），由 `shade = lerp(ambientMin, ramp, stepped)` 托底；③夜间 ramp 暗带染冷色而非乘黑；④发光（招牌/窗）走独立 emission 材质，不参与压暗，符合"发光独立 / 无硬烘焙日光"。禁止改动核心库函数签名以外的第三方代码——核心库本身即我方原创。

---

## ④ 天气状态机（数据驱动）

- **状态**：`Clear / Cloudy / Rain / Snow / Fog / Storm(雷)`。每态一个 `WeatherProfileSW : ScriptableObject`：`{minDwell, maxDwell, weightCurves, nextAllowed[], fxRefs}`。
- **转移条件**（全部可配置，读 `ForecastProfileSW` 转移表）：驻留超时 + `chance` 曲线（随 t 变化）+ 温度阈值（Snow 需 `temp<0`，Rain 需 `temp≥0`）+ 湿度（Fog 需 humidity 高且 wind 低）+ 前置态（Storm 仅允许 Rain→Storm→Rain）。禁止出现直接 Clear→Storm 的跳变。
- **混合机制**：切换时旧态权重按 `transitionTime`（建议 8–20s 游戏时间）线性/曲线渐出、新态渐入，权重归一化为 1；各 Controller 按权重叠加效果；仅"最强态"改变时发 `OnWeatherChanged` 事件一次（供 UI/音频订阅）。
- **Profile 分层**：`ForecastProfileSW`（状态序列/转移表）→ `WeatherProfileSW`（单态时长/概率/FX 引用）→ `AtmosphereProfileSW`（昼夜色卡）三者独立 SO，禁止把颜色曲线塞进天气态。

---

## ⑤ 与 SiliconToon 的结合点（三层分工）

| 层 | 承载内容 | 规则 |
|---|---|---|
| 全局 shader 变量（我方前缀 `_SW_`） | `_SW_TimeOfDay`、`_SW_SunDir`、`_SW_LightColor`、`_SW_AmbientMin`、`_SW_WindDir/Strength`、`_SW_Wetness`、`_SW_SnowAmount`、`_SW_FogDensity/Color` | 只由宿主 flush；`SiliconToonCore.hlsl` 按我方语义消费；**不出现 `CZY_` 字样** |
| URP Volume / 后处理 | 白平衡（昼夜色温）、ColorAdjustments（雾天降饱和）、Bloom（夜间发光）、Vignette、URP Fog | 全局色调，不改材质分区；俯视角下 Bloom 阈值需实测防吞轮廓 |
| 粒子 / 组件 | POLYGON 资产做测试场景；URP Particle System 做雨丝、雪片、云卡；`WindZone` 受 WindController 驱动 | 雨/雪材质用自研 SiliconToon 变体或 URP Unlit；禁止复用 COZY 的 prefab/贴图/noise |

---

## ⑥ 版权红线

- **允许（参考思路）**：记"解决什么问题/有何取舍"——单中心五段循环、t∈[0,1] 时间轴、加权混合状态、SO 三层配置、全局参数广播、事件解耦、权重/优先级合并。仅登记来源名称/版本/日期/思路摘要。
- **禁止（复制表达/素材）**：COZY 的 `.cs/HLSL/ShaderLab` 文本、注释、类名/变量名组合、事件名、`CZY_` ID 表与 GUID、`.asset/.prefab/.mat`、贴图/噪声/音频、任何 COZY 文件直接复制或改名/转格式后复用。改名不改变复制性质。
- **口径**：`SiliconWeather 原创性声明`——作者硅基世界；参考来源仅"通用昼夜/天气状态机原理 + COZY 3.6.23 仅作功能与表现问题参考，不作代码或资源来源"；声明不复制任何 COZY 代码、shader、贴图、音频、Profile/预设/材质/prefab/GUID。与 `subsidiaries/cph4/tools/silicon-toon-IP.md` 三层边界 A/B/C 及相似度闸一致；验收前不删第三方文件，引用扫描为 0 后再移除。

---

## ⑦ 分阶段路线与验收判据

| 阶段 | 内容 | 验收 |
|---|---|---|
| P0 基线 | 本 spec + IP 声明落档；相似度闸脚本基线 | 无头编译 0 error；`COZY` 引用仅存 ThirdParty |
| P1 时间/天空 | TimeEngine + SkyController + AtmosphereProfileSW；24h 昼夜与 SiliconToon 托底 | 无头编译 0 error；场景抽查 t=0/0.25/0.5/0.75 四帧，夜间不死黑、轮廓可读 |
| P2 状态机 | WeatherStateMachine + 六态 ProfileSW + forecast 转移 + crossfade | 无头编译 0 error；抽查晴→雨→雷→雪→雾→晴各态切换无跳变，事件只发一次 |
| P3 效果 | Precipitation/Wind/Fog + 全局 `_SW_*` 接线 + Volume | 无头编译 0 error；抽查雨雪雾三态粒子/风/雾同步，材质分区不变 |
| P4 交付 | POLYGON 测试场景联验；IP 相似度闸 + 资源哈希；第三方引用清零 | 无头编译 0 error；场景抽查全态 + 重复拼接/接缝/发光独立；`check_ip_originality.py` PASS 后再提移除 MISC-049 |

每阶段均需：团结 2022.3.62t19 无头编译 `CS_ERRORS=0` + `SHADER_ERRORS=0`，并留一条同机位场景抽查记录（时间、状态、截图路径）。
