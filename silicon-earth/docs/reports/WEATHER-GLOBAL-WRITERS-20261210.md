# 天气线全局写入者审计（SW-03）

- 生成时间：2026-12-10T20:34:36+08:00（本轮 Get-Date 实测）
- 范围：硅基宇宙天气线 20 个 `_SW_*` / `_Si*` 全局契约 ID 的运行时写入者、调用顺序、重复覆盖关系
- 方法：只读 `rg` 全仓 `SetGlobal(Float|Vector|Color|Texture|Int|Matrix)` + 逐文件读写入点；不改任何代码
- 权威判据：`SiWorldAtmosphere.cs` 头注释声明自己是"世界权威 → 引擎呈现的唯一桥"，应有唯一全局写入权

## 一、ID 表（20 个运行时全局契约 ID）

记号：`W`=SiWorldAtmosphere，`C`=CozySiliconBridge，`S`=SiliconWeatherSystem，
`H`=SiliconAtmosphereHost（旧宿主），`D`=SiliconWeatherDirector，`V`=SiClimateVisualBridge。

| # | ID | 运行时写入者 | 写入者数 | 重复覆盖 |
|---|----|--------------|:---:|:---:|
| 1 | `_SW_SunDir` | W, C, S, H | 4 | 是 |
| 2 | `_SW_LightColor` | W, C, S, H | 4 | 是 |
| 3 | `_SW_AmbientMin` | W, C, S, H | 4 | 是 |
| 4 | `_SW_FogDensity` | W, C, S | 3 | 是 |
| 5 | `_SW_FogColor` | W, C, S | 3 | 是 |
| 6 | `_SiSkyTop` | W, C, S | 3 | 是 |
| 7 | `_SiSkyHorizon` | W, C, S | 3 | 是 |
| 8 | `_SiGroundColor` | W, C, S | 3 | 是 |
| 9 | `_SiSunDirection` | W, C, S | 3 | 是 |
| 10 | `_SiSunColor` | W, C, S | 3 | 是 |
| 11 | `_SiSunSize` | W, C, S | 3 | 是 |
| 12 | `_SiStarStrength` | W, C, S | 3 | 是 |
| 13 | `_SiExposure` | C, S | 2 | 是 |
| 14 | `_SW_Season` | W, H, D | 3 | 是 |
| 15 | `_SW_SnowCover` | W, C, V | 3 | 是 |
| 16 | `_SW_Wetness2` | W, C, V | 3 | 是 |
| 17 | `_SiCloudCover` | W, C | 2 | 是 |
| 18 | `_SW_WeatherRain` | W, C | 2 | 是 |
| 19 | `_SW_WeatherWind` | W, C | 2 | 是 |
| 20 | `_SW_WeatherStorm` | W, C | 2 | 是 |

> 说明：`_SW_Wetness` / `_SW_Snow` 是无 shader 消费者的旧命名层，实际写入名是
> `_SW_Wetness2` / `_SW_SnowCover`（见 `CozySiliconBridge.cs:40-44` 注释），故不计入 20 个有效契约 ID。
> E2EProbe 的 17 项清单仍引用旧名，属探针滞后，非本审改动范围。

## 二、写入者与调用顺序

| 组件 | ExecutionOrder | 触发点 | 写入 ID 数 | 门控开关 |
|------|:---:|--------|:---:|------|
| SiWorldAtmosphere (W) | **-60** | Update: `Tick→Dispatch→Apply`；SetHour→Apply | 19 | `publishGlobals=true` |
| CozySiliconBridge (C) | 默认 0 | OnEnable→Apply；Update→Apply | 19 | `autoUpdate=true` |
| SiliconWeatherSystem (S) | 默认 0 | Update→ApplyAll | 13 | `autoAdvance`（间接） |
| SiliconAtmosphereHost (H) | 默认 0 | Init→Season；Update→Season+SunDir/LightColor/AmbientMin | 4 | `driveSunlight=true` |
| SiliconWeatherDirector (D) | 默认 0 | Awake→ApplySeason；Update→换季 ApplySeason | 1 | `autoCycle` |
| SiClimateVisualBridge (V) | 默认 0 | Awake/SetAtmosphere/Update→Apply | 2 | `autoUpdate=true` |

- `SiCozyDriver` 为 `[DefaultExecutionOrder(80)]`、`LateUpdate` 驱动 COZY 的 `CZY_*` 全局，
  不直接写 `_SW_*`，但它是 C（CozySiliconBridge）的只读输入源 → 间接形成 "COZY→C" 覆盖链。
- 只有 W 显式设 `-60`，其余 5 个写入者均为默认 0（Unity 帧序不确定）。

## 三、重复覆盖结论

1. **20/20 个 ID 全部存在重复写入**，无一被单一组件独占。
2. 最严重：`_SW_SunDir` / `_SW_LightColor` / `_SW_AmbientMin` 各有 **4 个**写入者（W,C,S,H）。
3. 根因已见于仓内注释：`SiAtmosphereSetup.cs:257` 写明"两个都写 `_SW_*` 会互相盖，谁后写谁赢（帧序不定）＝画面抽搐"。
   W 虽以 `-60` 抢先写权威值，但 C/S/H/D/V 在默认 0 帧序随后覆盖，权威值不保。
4. 只有 W 有 `publishGlobals` 总闸；C 与 V 的 `autoUpdate` 默认 **开**，H 的 `driveSunlight` 默认 **开** → 收敛前应视为"全开争写"。

## 四、可收敛的第一项

** SiliconAtmosphereHost（旧宿主 H）** —— 理由：

1. 头注释已明确其职责被 `SiWorldAtmosphere` 取代（"旧宿主让位"），是公认的退役写入者；
2. 争 4 个 ID（`_SW_Season`,`_SW_SunDir`,`_SW_LightColor`,`_SW_AmbientMin`），其中 3 个属最高冲突组；
3. 无 ExecutionOrder（默认 0）、`driveSunlight=true`，在 W(-60) 之后不确定覆盖权威值；
4. 收敛成本最低：加 `publishGlobals` 默认关的总闸即可（对应台账 SW-07），不动世界权威、不动 shader。

收敛顺序建议：SW-07（H 让位）→ SW-08（C 让位）→ 再处理 S/D/V。
收敛目标：W 成为 `_SW_*`/`_Si*` 唯一运行时写入者；其余组件在有明确授权时才临时写入。

## 五、验证与红线

- 静态闸：`python engine/Tools/verify_weather_static.py --self-test` → SELFTEST=PASS（exit 0）
- 静态闸：`python engine/Tools/verify_weather_static.py` → VERDICT=PASS（exit 0）
- 本轮未改任何 `.cs`、未碰世界权威 `modules/m-w2-clock/weather.py`、未碰第三方资产/编辑器目录。
- 静态绿 ≠ 真编译绿；EXT-01（SiStreetCornerBuilder.cs CS1503）未解除，EditMode 真闭环仍归 SW-02。
