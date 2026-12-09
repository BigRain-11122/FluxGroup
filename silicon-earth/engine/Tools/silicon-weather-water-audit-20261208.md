# 硅基世界 · 着色器 / 天气 / 24h / 水面 集成审查（2026-12-08）

> 范围：Assets/SiliconToon（7 shader + 3 HLSL）、Assets/SiliconWeather（3 运行时 + 探针）、场景挂载。
> 结论：光线/天空/水昼夜已接线；但天气的雾、水、粒子、季节没有真正结合，且水面有 2 个技术硬伤。

## 0. 结论先行

1. **已接上的**：Ground/Building/Character/Simple 读 `_SW_*`（光向/光色/环境托底）；Sky 读 `_Si*`（天空/太阳/星/曝光）；Water 读 `_SW_LightColor` 做昼夜 tint；Building 用 `_SW_AmbientMin` 做窗灯夜间权重。
2. **没接上的**：`_SW_FogDensity/_SW_FogColor` 零消费；天气状态机不产生雨雪云；水面不接雨/风/雾/季节；场景没有挂 `SiliconWeatherSystem`，也没有使用 `SiliconToon/Water`。
3. **水面 2 个硬伤**：片元对已位移坐标二次算波（法线/高光偏移）；水面深度用 NDC z 直接喂 `LinearEyeDepth`（浅水/泡沫阈值可能差 2 倍）。

## 1. P0 · 集成断裂 / 画面不生效

1. **雾是空转**：`SiliconWeatherSystem` 每帧写 `_SW_FogDensity/_SW_FogColor`，但全工程 shader 只有 Core 里两行声明、零引用。雾只走 URP 内置雾，天气的 fog/rain/storm 权重不影响画面。
   - 证据：`grep _SW_Fog Assets/SiliconToon/Shaders` 只命中 `SiliconToonCore.hlsl:17-18`。
2. **场景未接线**：`Assets/Scenes` 搜 `SiliconWeatherSystem|SiliconToon/Water` 零命中。整套天气/水只存在于 shader 与脚本层，演示场景里没挂。
3. **天气无可见表现**：状态机只有 Clear/Cloudy/Rain/Snow/Fog/Storm 权重，没有雨雪粒子、云、闪电、湿地面、水面涟漪；`Update` 只写全局变量。
4. **水面不接天气**：雨不增涟漪/泡沫、风不增浪、暴风不改变波高、雾不影响水色；只接了昼夜 tint。
5. **水面片元双重位移**：顶点 `o.positionWS = disp`（已位移），片元又对 `i.positionWS` 调 `SiliconGerstnerWaves` 算法线；波相位基于位移坐标，波高越大法线/高光偏得越多。
6. **水面深度线性化风险**：`surfaceDepthRaw = i.screenPos.z / i.screenPos.w` 是 NDC [-1,1]，`LinearEyeDepth` 期望 [0,1]；浅水/泡沫阈值可能差 2 倍，且平台差异。
7. **两套光照源**：`_SW_LightColor` 与 URP `GetMainLight()` 并存；`ApplyMainLight` 只在 `targetSunLight` 非空时同步主光。水面高光取 URP 主光、tint 取 `_SW_LightColor`，两者可能不同步。

## 2. P1 · 一致性 / 可维护性

8. **24h 是加速循环**：`SiliconClock` 默认 `cycleSeconds=120`（2 分钟一天），不是真实北京时间；要真实 24h 需 `cycleSeconds=86400` 或从 `DateTime.Now` 取小时。
9. **无季节**：`WeatherKind` 无 Spring/Summer/Autumn/Winter；植被/地表不换色、无落叶/积雪。
10. **COZY 与自研并存未融合**：ThirdParty COZY 有完整云/粒子/雾，但场景未接；两套同时启用会抢光照/雾/全局变量。
11. **Water 的 `_Surface/_Blend/_SrcBlend/_DstBlend/_ZWrite` 属性无效**：Blend/ZWrite 硬编码，属性只占位。
12. **Water 声明 `_MAIN_LIGHT_SHADOWS` 但 `GetMainLight()` 未传 shadowCoord**：水面不接收阴影，变体浪费。
13. **Water 的 `ENABLE_VS_SKINNING` 变体无意义**：水面无蒙皮，徒增变体。
14. **天气没有金色时刻输出**：`GoldenHourFactor` 算了但 System 未写 `_SW_` 金色强度。
15. **天空无云**：Sky 只有渐变+太阳+星星，Cloudy/Storm 无视觉。
16. **水面无反射**：只有菲涅尔+高光，没有平面反射/SSR；夜景水面会干。
17. **无雨天湿滑/雪覆盖**：Ground/Building 无 wetness/snow amount，天气变化地面不变。
18. **无植被风动**：天气 wind 权重无视觉。

## 3. P2 · 审美 / 性能

19. 水面泡沫/菲涅尔魔数（0.75/0.35/0.18/0.9）未暴露参数。
20. 水面 `LOD 200` 无分级；大面积水面 4 波全像素计算。
21. 天空 `StarField` floor(dir*220) hash，4K 下可能闪烁/走样。
22. 水面透明排序（Transparent + ZWrite Off）在多层水面/桥下需实测。
23. 水面无水下效果（从水下看会消失）。
24. `SiliconToonPBR` 的阴影乘 1.6 需实测，防过曝/欠曝。

## 4. 已修（本轮）

1. 水面片元改用原始世界坐标算法线（Varyings 增加 rawWS），消除双重位移。
2. 水面深度改用 `-TransformWorldToView(displacedWS).z`，不再把 NDC z 直接喂 `LinearEyeDepth`。
3. 天气系统新增 `_SW_WeatherRain/_SW_WeatherWind/_SW_WeatherStorm` 全局；水面据此调波高/泡沫，并叠 `_SW_FogColor/_SW_FogDensity`。

## 5. 下一步建议

1. 把 `SiliconWeatherSystem` 挂进主场景，水面用 `SiliconToon/Water` 材质。
2. 雨/雪/云：先用程序化粒子（ParticleSystem 动态生成）随 `rain/snow` 权重启停；云用 Sky shader 加一层噪声云。
3. 湿地面/积雪：Ground/Building 加 `_SW_Wetness/_SW_Snow` 参数。
4. 季节：加 `Season` 枚举，驱动地表/植被换色与落叶/积雪。
5. 统一光照：强制同步 `targetSunLight`，或让所有 shader 只用 `_SW_LightColor`。
