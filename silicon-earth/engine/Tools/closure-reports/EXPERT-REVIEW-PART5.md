# 第五批落实：水体 / 天气 / 24h / 四季 专项（2026-12-09 13:0x）

> 用户令："还有什么没做完的给我做完，好好看一下卡通风格化水体 天气 24小时 四季等有没有完善"。

## 一、本轮查出并修掉的 4 个"系统级空转"

| # | 问题 | 严重性 |
|---|---|---|
| 38 | **主场景水面用的是 SW2 商业材质**，自研 `SiliconWaterSurface` 从未上主场景 → 水体那套色阶/泡沫/菲涅尔/河流/反射在游戏里全白做 | 致命 |
| 39 | **`_SW_Season` 无任何 shader 读取** → 四季只有数据没有视觉 | 致命 |
| 40 | **生产场景没有天气粒子**（`SiliconWeatherParticles` 只认旧 SiliconWeatherSystem，主场景没挂） → 雨雪永远不出现 | 致命 |
| 41 | **生产场景没有真雾**（雾只写 `_SW_FogDensity` 全局，无渲染器采样） → 雾天不起雾 | 致命 |

## 二、本轮新增/修复 12 项

| # | 项目 | 修法 |
|---|---|---|
| 42 | 四季视觉出口 | Core 新增 `_SW_Season` + `SiliconSeasonTint()`（春鲜/夏翠/秋琥珀/冬冷白） |
| 43 | 地面接季节 | Ground albedo 过 `SiliconSeasonTint` |
| 44 | 植被接季节 + 吃光色 | Foliage 改 `SiliconSeasonTint(_BaseColor) * ramp * mainL.color`（修夜间草偏亮） |
| 45 | 主场景水面换自研 | SceneBuilder 优先 `SiliconToon/WaterSurface`，SW2 仅 fallback |
| 46 | 四季数据源 | `SiliconAtmosphereHost` 新增 `SiliconChronos`（dayLengthSeconds/startHour），每帧 Tick |
| 47 | 四季全局写入 | 宿主每帧写 `_SW_Season` |
| 48 | 真雾驱动 | 宿主按 `atmosphere.Current.fog/storm` 写 `RenderSettings.fog/fogDensity` |
| 49 | 粒子支持新内核 | `SiliconWeatherParticles` 优先读 `SiliconAtmosphereHost.Atmosphere`，旧系统仅 fallback |
| 50 | 粒子延迟查找 | 加 `Start()` 二次查找宿主，避免 Awake 顺序问题 |
| 51 | 粒子挂进场景 | SceneBuilder 挂 `SiliconWeatherParticles` |
| 52 | 24h 光照链 | 宿主新增 `driveSunlight`：无 COZY 时由 Chronos 写 `_SW_SunDir/_SW_LightColor/_SW_AmbientMin` |
| 53 | 避免双写 | SceneBuilder 检测到 COZY 时 `driveSunlight=false` |

## 三、四大系统完善度（诚实评估）

### 卡通风格化水体
- ✅ 自研 shader 已在主场景（本轮修）
- ✅ 深浅色阶 / 泡沫 / 菲涅尔 / 太阳高光 / 顶点色 mask / 河流单向流 / 平面反射 / 水下焦散
- ✅ CPU/GPU 波场自洽（0.00°，E2E 断言在）
- ⚠️ 附加光未加（水面不吃点光）
- ⚠️ 双雾（URP MixFog + `_SW_FogDensity` 叠加，水面可能被压两次）

### 天气
- ✅ 6 通道内核（晴/云/雨/雪/雾/暴风）+ 确定性种子 + 过渡
- ✅ 雨雪粒子（本轮接入场景 + 新内核）
- ✅ 真雾（本轮内核驱动 RenderSettings）
- ✅ 雪/湿地面（全局名统一）
- ✅ 植被风动
- ❌ 雷电事件
- ❌ 天气音效

### 24 小时
- ✅ Chronos 内核（太阳高度/方位/昼长/黄金时刻/季节）
- ✅ 运行时驱动（本轮 AtmosphereHost）
- ✅ 阳光方向/颜色/环境光（本轮 Chronos 驱动，无 COZY 时）
- ✅ 天空色调（Sky 属性已移出 Properties）
- ✅ 四时段 Volume（SceneBuilder 已挂 SiVolumeDriver + 4 Profile）
- ⚠️ 旧 `SiliconClock` 仍在 `SiliconWeatherSystem` 内（主场景不用，但未删）

### 四季
- ✅ Season 计算（7 天/季，28 天/年）
- ✅ 季节视觉（地面/植被色调，本轮新增）
- ✅ 季节积雪（SnowCover 链路）
- ✅ 季节事件（本轮修 NewSeason 触发）
- ⚠️ 水体/建筑无季节变化
- ⚠️ 秋季落叶、春季花开等装饰未做

## 四、闭环实测
```
cs=0  shaderErr=0
[SI-E2E] RUN=1/2/3  PASS=53 FAIL=0
[SIBATCH] FINAL verdict=PASS shaderErrors=0 passRuns=3
```
