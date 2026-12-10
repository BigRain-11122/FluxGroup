# COZY 天气资源包深度研究 · 全面对标基线（2026-12-10）

- 对象：`COZY 3: Stylized Weather v3.6.23`（Distant Lands，UPM 真身 `com.distantlands.cozy.core`）。
- 包根：`D:\FluxGroup\silicon-earth\engine\Assets\_External\Vendor\ThirdParty\VFX\COZY\Packages\com.distantlands.cozy.core`
- 性质：只读研究，未改任何文件；路径 `P` = 包根，`E` = `D:\FluxGroup\silicon-earth\engine`，`D` = `D:\FluxGroup\silicon-earth\docs`。
- 行号均为本轮实读；结论分「已实证」和「待动态复核」两档。

## 0. 包体身份与规模（已实证）

- `P/package.json:1-5`：name `com.distantlands.cozy.core`、version `3.6.23`、unity `2022.3`；5 个 Samples（Core/Biome/UI/Fog Cards URP/Legacy Integrations）。
- 源码：133 个 `.cs` = Runtime 76 + Editor 56 + Samples 1（本轮 glob 复核 Runtime=76、全包=133）。
- 渲染：`Runtime/Shaders` 22 个 `.shader` 全为 `RenderPipeline=UniversalPipeline`（实读 `Stylized Sky (Desktop).shader:37-55`），另 33 个 Amplify Function `.asset`；全包 `.shader` 24（含 Editor/Samples）。
- 内容：`Content/Resources/Profiles` 170 个 `.asset`（天气 31 含 Legacy 6、FX 94、氛围 24、气候 3、大气 3、预报 2、时间 3、卫星 6、WRC 3、其他 1）；全包 `.mat` 91、`.prefab` 99、`.png` 168、`.wav` 18、`.vfx` 0。
- 集成态：`E/ProjectSettings/ProjectSettings.asset:878` = `COZY_WEATHER;COZY_3_AND_UP;COZY_URP`（仅 Standalone）；`E/OWNERS.json:30` vendor 冻结；`.gitignore:30-40` 只放行 `.cs/.asmdef/.meta/.md/.json`。
- Editor define：`P/Editor/E_AddCozyDefines.cs:22-56` 静态构造写 `COZY_WEATHER/COZY_3_AND_UP`，并按 `manifest.json` 探测 URP/HDRP 写 `COZY_URP/COZY_HDRP`；`COZY_WEATHER` / `COZY_3_AND_UP` 运行时代码未使用；BUTO/ZEPHYR/TVE 不由本包写入。

## 1. 总体架构（可复述版）

```
场景对象 CozyWeather（天气球，单例懒发现）
 ├─ CozySystem 权重/优先级集合（自身 + 各 CozyBiome）
 ├─ 五段帧管线 Update：
 │    FrameReset → UpdateWeatherWeights → UpdateFXWeights
 │    → PropogateVariables → CozyUpdateLoop
 ├─ 模块（CozyModule 子类，组件式可插拔，订阅上述静态事件）
 │    Time/Transit/Weather/Climate/Wind/Ambience/Atmosphere/
 │    Satellite/Reflections/Events/Interactions/SaveLoad + 插件胶水
 ├─ 数据层（ScriptableObject）
 │    Perennial(时钟) + Climate(温湿曲线) + Forecast(候选池+后继约束)
 │    + Weather(单态时长/概率/FX[]) + Atmosphere(昼夜曲线)
 │    + FXProfile 族(PlayEffect(weight))
 └─ 输出：Shader.SetGlobal* (CZY_* ~126 个) + RenderSettings + Light/Volume/粒子/音频
```

我方关系（`D/ATMOSPHERE-STACK-v1.md:9,13-14` 折中裁定）：世界快照 `weather.py` 为权威 → `SiWorldAtmosphere` 客户端口径 → `SiCozyDriver` 驱动 Cozy；`CozySiliconBridge` 只读 `CZY_*` 写 `_SW_*/_Si*`。

## 2. 核心调度（已实证）

- `CozySystem`：`P/Runtime/Core/CozySystem.cs:11-35` 只含 `weight/targetWeight/priority`，`OnEnable` 调 `CozyWeather.instance.SetupSystems()`，`SkipTime()` 空实现。
- 单例：`P/.../CozyWeather.cs:23,1249-1267`，`instance` 用 `FindAnyObjectByType` 懒发现并缓存，**缓存不失效、无显式赋值**；`[ExecuteAlways]`；无 `Start()`。
- 初始化：`CozyWeather.cs:446-481`：`SetupReferences → ResetModules → ResetVariables → ResetQuality → UpdateShaderVariables → GrabShaderIDs`；`dontDestroyOnLoad && isPlaying` 才 `DontDestroyOnLoad`。
- 帧循环：`CozyWeather.cs:669-676` 五段事件；模块只订阅需要的阶段（`P/Runtime/Core/CozyModule.cs:65-118`）。
- 时间推进：`P/Runtime/Modules/CozyTimeModule.cs:77-85,228-242`，`currentTime += modifiedTimeSpeed × Time.deltaTime`，速度 `timeMovementSpeed × 曲线 /1440`，跨午夜/跨年触发事件。
- 天气推进：`P/Runtime/Core/CozyEcosystem.cs:167-186`，`weatherTimer -= Time.deltaTime × modifiedTimeSpeed`，`while(timer<=0) SetNextWeather()`。
- 系统登记：`CozyWeather.cs:456-463` 把自身置首位 + `FindObjectsByType<CozySystem>` 按 priority 收集；`SetupSystems` 由各系统 `OnEnable` 触发。
- 对外 API：`CozyWeather.instance`、`GetModule<T>()`、`ActiveAndEnabledModules`、`Events`（12 个 static event，`CozyWeather.cs:276-320`）、`dayPercentage/yearPercentage/modifiedDayPercentage`、风/气候模块属性。
- 模块开关：靠 Add/Remove + enable/disable，不靠 define（`CozyModule.cs:65-99`；`CozyWeather.cs:1073-1177`）。

## 3. 天气状态机与概率（已实证）

- 无天气 ID/enum：身份 = `WeatherProfile` 资产引用；状态 = `currentWeather` + `List<WeatherRelation{profile,weight,transitioning}>`（`CozyEcosystem.cs:17,48-51`）。
- 五种选天：`manual/forecast/dailyForecast/automatic/random`（`CozyEcosystem.cs:20-27`，默认 forecast）；空配置兜底 `Resources.Load("Profiles/Weather Profiles/Partly Cloudy")` 与 `Complex Forecast Profile`（`:70-136`）。
- 时长：`WeatherProfile.minTime/maxTime`（默认 0.25~0.35 游戏日，`P/Runtime/Data/WeatherProfile.cs:20-28`）；跨午夜 `duration = ceil(end)-start`（`CozyEcosystem.cs:32-37`）。
- 切换：`SetWeather(prof,time)` 插 weight=0 的新关系并起协程，各关系 `Mathf.Lerp(start,target,t/time)`（`CozyEcosystem.cs:269-293`；`P/Runtime/Utility/CozyUtilities.cs:31-50`）。
- 加权采样：上一条预报的 `endTime` 为采样时刻，`baseChance × ∏ChanceEffector` 累积区间命中；候选集由 `forecastNext + forecastModifierMethod` 交集/差集过滤（`CozyEcosystem.cs:297-307,349-433`；`P/Runtime/Utility/WeightedRandomChance.cs:18-45`）。
- Effector 维度：Temperature/Precipitation/YearPercentage/Time/AccumulatedWetness/AccumulatedSnow/Custom（`P/Runtime/Utility/Weighted Random Chance/ChanceEffector.cs:14-94`）。
- 模块侧：`CozyWeatherModule.UpdateWeatherWeights()` 合并全局 + 各 biome 权重→归一化→最强 profile 变化才 `RaiseOnWeatherChange()`（`P/Runtime/Modules/CozyWeatherModule.cs:107-130,204-290`）。
- Biome：`CozyBiome : CozySystem`（`P/Runtime/Core/CozyBiome.cs:18-149`），Local/Global + Distance/Time 过渡；`CozyBiomeModule` 按 priority 分组、高优先级先归一化再占权重（`P/Runtime/Core/CozyBiomeModule.cs:113-155`）；跨 biome 是权重混合，不是空间形变。

## 4. 模块矩阵（21 个全读；价值 = 对自研对标价值）

| 模块 | 职责/每帧 | 依赖 | 价值 |
|---|---|---|---|
| CozyTimeModule | 主时钟、日/年进位、SkipTime 广播 | Perennial/Transit | **高** |
| CozyTransitModule | 日照曲线、7 时段事件、整点/整分 | TimeModule | **高** |
| CozyWeatherModule | 天气权重聚合、云/滤镜 18 量 | Ecosystem/Biome | **高** |
| CozyClimateModule | 温湿/积雪/地下水积分、写 2 全局 | ClimateProfile | **高** |
| CozyWindModule | Perlin 风向、WindZone、写 2 全局 | WindFX | **高** |
| CozyAtmosphereModule | 曲线→约 100 渲染字段、biome Lerp | AtmosphereProfile | **高** |
| CozyAmbienceModule | 氛围加权随机 + 协程淡入淡出 | AmbienceProfile | **高** |
| CozySatelliteModule | 月轨/8 相/月光/镜头光晕 | SatelliteProfile | **高** |
| CozyEventModule | 12 UnityEvent + biome 进出边沿 | Weather Events | **高** |
| CozyReflectionsModule | Cubemap 节流重绘，6 面分帧 | URP CameraData | **高** |
| CozyInteractionsModule | 源量→曲线→材质/Terrain/全局映射表 | MaterialManager | **高** |
| CozyPureNatureModule | 9 变量植被风场 | WindModule + TVE define | 中高 |
| CozyMicrosplatModule | 5 个 `_Global_*` 写入、频率档 | 仅 property 名 | 中 |
| CozySaveLoadModule | 8 字段 JSON 快照 → PlayerPrefs | JsonUtility | 中 |
| SystemTimeModule | 系统墙上时钟驱动（继承 TimeModule） | DateTime | 中 |
| CozyDateOverride | 日期源抽象（5 个抽象方法） | TimeModule | 中 |
| CozyTVEModule | TVE 植被四通道同步 | TVE 插件 | 低（无插件） |
| CozyButoModule | 体积雾桥接（整类 `#if BUTO`） | Buto 插件 | 低 |
| CozyDebugModule / ExampleModule / CozyTimeOverride | 空占位/模板/骨架 | 无 | 低 |

证据：各文件见 `P/Runtime/Modules/` 对应 `*.cs`，行号详见四路原始报告（结构要点：`CozyClimateModule.cs:61-92`、`CozyWindModule.cs:68-101`、`CozyAtmosphereModule.cs:20-38,45-165,171-308`、`CozySatelliteModule.cs:62-150`、`CozyReflectionsModule.cs:158-190`、`CozyInteractionsModule.cs:43-110`、`CozyWeatherModule.cs:107-201`、`CozySaveLoadModule.cs:16-23,70,104-157`）。

## 5. 数据与表现层（已实证）

- 继承：`CozyProfile : ScriptableObject`（`P/Runtime/Core/CozyProfile.cs:10`）；Ambience/Atmosphere/Climate/Forecast/MaterialManager/Perennial 继承它；`WeatherProfile`/`SatelliteProfile`/`FXProfile` 直接继承 SO。**包内没有 TimeProfile 类**，Time Profiles 资产实际是 `PerennialProfile`（`Cozy Time Default.asset:11` guid 命中）。
- 组合链：`Perennial(时间) → Climate.GetTemperature/Humidity(年曲线×日曲线) → ChanceEffector 筛 Weather/Ambience → FX[].PlayEffect(weight) → 模块状态 → Atmosphere 曲线采样 → 全局 shader/Light`。
- FX 契约：`FXProfile.PlayEffect(float weight) + InitializeEffect(CozyWeather)`（`P/Runtime/Data/FX/FXProfile.cs:20-35`）；`MultiFXProfile` 用子 `intensityCurve.GetChance(weather) × 父 weight` 递归组合（`MultiFXProfile.cs:23-42`）。
- 各 FX 落地：CloudFX 累加 clamp 后写 6 类云量+雾密度；PrecipFX 写雨雪速度；WindFX 写风四量（无 clamp）；ThunderFX 管 prefab/距离/音频；AudioFX `volume=max×curve(weight)`；FilterFX 写饱和度/明度/三色；VisualFX 写 Volume.weight；ParticleFX `rateOverTime=Lerp(0,orig,weight)`；ClimateFX ±50 温湿偏移；EventFX 0.5 阈值边沿。
- 全局输出：`P/Runtime/Utility/CozyShaderIDs.cs:9-134` 声明 126 个 int，`:136-259` 绑定 124 个；`CozyWeather.UpdateShaderVariables()`（`CozyWeather.cs:754-941`）集中写雾 5 色/4 起点、天空/星系/彩虹、云 6 覆盖/9 luxury 纹理、滤镜、太阳/月亮/光晕、风速与风向、DayPercentage 等。
- 已实证写入点：太阳方向 `CozyWeather.cs:928`（`-sunTransform.forward`）、雾强 `:779`、云量/雨云 `:817-818`、太阳尺寸 `:856`；雪/湿 `CozyClimateModule.cs:91-92`；风 `CozyWindModule.cs:100-101`；月方向 `CozySetMoonDirection.cs:21`。

## 6. 我方集成现状（已实证 + 存疑）

- 不存在「Cozy → SiWeatherSnapshot」转换；真实方向 = 快照 → `SiWorldAtmosphere`（权威）→ `SiCozyDriver` 回摆 Cozy；另有独立渲染桥 `CozySiliconBridge`（只读 CZY_*）。**二者都不是双向同步**（`SiCozyDriver.cs:58-101`；`CozySiliconBridge.cs:46-55,117-140`）。
- 天气映射：`rain/snow → Light/Heavy Precipitation`、`fog → Dense Fog`、`storm → Thunder Storm`、`cloudy → Mostly/Overcast`、default `Clear`，强制 manual + `SetWeather(wanted,12s)`（`SiCozyDriver.cs:77-137`）。
- 气候映射：`localTemperatureFilter` 增量注入并钳 ±30，`snow_cover → climate.snowAmount`（`SiCozyDriver.cs:89-97`）；时间映射 `WorldDay-1 → currentDay`（`:71`）。
- 桥接映射：`CZY_SunDirection→_SW_SunDir/_SiSunDirection`、`CZY_SunColor→_SW_LightColor/_SiSunColor`、`CZY_Zenith/Horizon→_SiSkyTop/_SiSkyHorizon`、`CZY_FogIntensity×0.003→_SW_FogDensity`、`Cumulus/Nimbus→_SiCloudCover` 并派生 rain/storm/wet/snow、`CZY_SunSize×0.03→_SiSunSize`（`CozySiliconBridge.cs:64-96,117-140`）。
- 启用态：脚本已恢复（COZY 目录 `*.cs.bak` 零命中，对照 `E/Tools/cozy_decision.md:12`）、程序集已引用（`SiliconEarth.Weather.Cozy.asmdef:2-7`）、编译终验 `API_MISSING=0 DEAD_MB=0`（`E/Logs/cozy-final-verify.log:601`）、主场景 prefab 存在（`SiliconEarth_Main.unity:1041-1054,1119-1121`）。
- **存疑（待动态复核）**：静态检索当前所有 `.unity` 未命中 `SiCozyDriver/CozySiliconBridge/SiWorldAtmosphere` 的 meta GUID；`SiAtmosphereSetup` 日志 `VERDICT=PASS`（`E/Logs/si-atmos-setup.log:757`）与场景检索不一致；主场景 `Weather System` 仍是旧组件字段（`SiliconEarth_Main.unity:1659-1689`）。桥接只在新建场景构建器挂载（`E/Assets/Editor/SiliconEarthSceneBuilder.cs:42`）。
- 决策时间线：12-08 `REUSE-FIRST-PLAN.md:19,38-39` 曾定「Cozy 为主」→ 同日 `FULL-CLEANROOM-PLAN.md:4,9,19-21` 与 `silicon-weather-spec.md:4,70-74` 反转为 clean-room → 12-09 `D/ATMOSPHERE-STACK-v1.md:9,13-14` 折中「世界权威+Cozy渲染执行」→ 12-10 风格化统一 `Si_ToonBase`（`:87-98`）。`D/DECISION-LOG.md` / `D/DECISIONS.md` 对 Cozy 0 命中，未进正式裁决索引。

## 7. 原包缺陷清单（不可照抄；自研须规避）

1. `P/Runtime/Core/CozyWeather.cs:771-772`：`CZY_FogLitColorID/CZY_FogShadowColorID` 仅在 `CozyShaderIDs.cs:14-15` 声明、**从未绑定 PropertyToID**（`:136-259` 无对应行），却被调用写入，且 lit/shadow 两个值互换 —— 死参数 + 语义反转（本轮交叉核对确认，修正了「未使用」的弱结论）。
2. `P/Runtime/Utility/Weighted Random Chance/ChanceEffector.cs:49-57` vs `:87-95`：实时/预测两条路径把 Snow 与 Wetness 写反；预测路径缺 `LimitType.Custom`，自定义 effector 在预报时静默当 1。
3. `P/Runtime/Core/CozyEcosystem.cs:307`：`EcosystemStyle.random` 用 `Random.Range(0, len-1)` 漏掉末项；`:357,377` 的 GetChanceAtTime 与第 2 条相关；全程 `UnityEngine.Random` 无种子，不可复现。
4. 不同 FX 的 transition 不一致：Cloud/Audio/Particle/Thunder/Visual/Precip 用 `transitionTimeModifier`，Wind/Climate/Filter 用裸 weight，Event 用 0.5 阈值（`CloudFX.cs:72`、`AudioFX.cs:44`、`WindFX.cs:47`、`ClimateFX.cs:35`、`FilterFX.cs:42`、`EventFX.cs:42`）。
5. `P/Runtime/Modules/CozyClimateModule.cs:149-154`：反初始化清的是 `CZY_WindTime/CZY_WindDirection`，与气候无关。
6. `P/Runtime/Modules/CozySaveLoadModule.cs:117`：`Load(slot)` 忽略 slot 恒读 `CZY_Save_0`；`:155-157` 重复 `SetupReferences`；存档无版本号、SO 引用跨场景易失效。
7. `P/Runtime/Core/CozyBiome.cs:121-134`：`SetWeightByTime` 空保护后未 return，可能空引用。
8. 单例静态缓存不失效（`CozyWeather.cs:1251-1267`）；帧总线是 static event + 共享可变天气球字段，模块顺序依赖启用顺序、biome Lerp 串行无双缓冲。
9. 大量硬编码 `Resources.Load` 字符串兜底，资产缺失静默 null（`CozyWeatherModule.cs:87-90`、`CozyEcosystem.cs:73-78`、`CozyWeather.cs:583-650`）。
10. `CozyVolume.Transition()` 的 `setWeather` 分支被注释（`P/Runtime/Utility/CozyVolume.cs:70`），触发器选 transition 时天气不变。
11. 序列化漂移：`Clear.asset:14-16` 仍有代码已删除字段；`Complex Forecast Profile.asset:43+` 用 `startTime/endTime` 而代码为 `startTicks/endTicks`。
12. 编译/发布治理冲突：`E/Tools/thirdparty.lock.json:4-7` 写 release 排除，`E/Tools/closure-reports/RELEASE-EXCLUSION-ANALYSIS.md:33` 写 release_allow，`review-compliance.md:8,13,19` 指出未授信；EULA 全文缺失，COZY 只能按 EULA 授权使用，不可称「完全属于我」。
13. 我方工具路径失效：`E/Tools/cozy_toggle.py:13`、`probe_cozy_guid_map.py:17`、`fix_cozy_meta.py:18` 硬编码 `VFX/MISC-049/...`，实际目录 `VFX/COZY/...`，现运行零命中。

## 8. 对标的可用结论与红线

- **值得抄的思路（思路层，不是代码层）**：五阶段帧管线；单一 `t∈[0,1]` 时间轴 + 曲线采样；天气=连续权重向量 + 事件只在最强态跳变一次；Forecast 后继约束 + 7 维加权概率；FX 统一 `PlayEffect(weight)` + MultiFX 递归门控；`PropertyToID` 预绑定；气候积分器 + 全局契约；Cubemap 分帧节流；事件总线 + 边沿触发。
- **IP 红线（`E/Tools/silicon-weather-spec.md:70-74` 仍有效）**：禁止复制 COZY 的 `.cs/HLSL/ShaderLab`、注释、类名/变量名组合、事件名、`CZY_*` ID 表与 GUID、`.asset/.prefab/.mat`、贴图/噪声/音频；改名或转格式不改变性质。只登记来源/版本/日期/思路摘要。
- **我方更优处**：世界权威天气（weather.py → 快照）避免 Cozy 纯随机脱离世界叙事；clean-room 自研运行时零第三方依赖；正交俯视 + SiliconToon 卡通材质分区是 Cozy 写实向预设不具备的美术口径。
- **Cozy 更强处**：内容量（170 Profile / 94 FX / 168 贴图 / 18 音频）、成熟云/雾/天空风格族、月相与体积雾/植被插件生态、Editor 可视化调参与 Setup Wizard。

## 9. 全面对标前必须回答的 10 个问题（动态验收清单）

1. 主场景是否真有 `SiCozyDriver/CozySiliconBridge/SiWorldAtmosphere` 实例？setup 日志 PASS 与场景 GUID 检索为何不一致？
2. 三者同场时谁最终写 `_SW_*`（order -60 / Update / order 80）？逐帧帧序实测证据在哪？
3. Cozy 是否确实在桥 `Update` 之前写入 `CZY_ZenithColor/CZY_HorizonColor/CZY_FogIntensity/CZY_SunSize`？
4. `Resources.Load<WeatherProfile>` 六个档是否全部存在并进包？缺档降级是否可接受？
5. 世界 `snow_cover → climate.snowAmount → CZY_SnowAmount → _SW_SnowCover` 是否闭环？雪天粒子是雪还是雨？
6. `currentDay = WorldDay-1` 与 `YearPhaseOfDay(day)` 365 天口径是否一致？跨日/跨季谁先谁后？
7. `localTemperatureFilter` 累加 ±30 在 R01→R09 跨区是否残留？
8. 墙钟回退（`CozySiliconBridge.cs:102-114`）是否违反「客户端不发明世界状态」红线？发布包无 `region-view.json` 时表现？
9. 发行到底排除还是放行 COZY？干净发布工程、EULA/署名、包体大小如何处置？
10. 同机位 A/B 的云/雾/体积光/GI 帧时间与显存基线在哪？无此数据无法裁定「保留 Cozy 渲染」还是「全自研替换」。

## 10. 交付边界

- 本报告只做研究基线，不含代码修改与裁决；第 9 节 10 问是当前真正的未知项，需动态实测/跨会话裁定后填入。
- 相关原始证据：四路调研输出文件在 `C:\Users\sjs20\.codely-cli\tmp\990993b191f23fa54013f7953893665929b5b0cfb041f02ea0553509ebd84ddd\tasks\a319a14d-7a80-43f9-b0e7-c98d3ec07af9\`。
