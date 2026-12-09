# 硅基世界 · 天气 / 水 / 云 / 季节 调研与架构（2026-12-08）

> 方法：GitHub API 按星排序（2026-12-08 实测）+ URP 14 官方文档 + 现有自研代码审查。
> 原则：能复用高星 MIT 思路就复用，不复制代码；官方没有的能力自研，不硬套商业资产。

## 1. GitHub 高星实证

### 风格化水
| 项目 | 星 | 许可 | 更新 | 可取之处 |
|---|---:|---|---|---|
| MatrixRex/Uber-Stylized-Water | 552 | MIT | 2026-10 | 参数组织/可定制性，Unity 6 |
| danielshervheim/unity-stylized-water | 1119 | BSD-3 | 2021-03 | 深浅色/泡沫/深度差 |
| IronWarrior/ToonWaterShader | 828 | Unlicense | 2019-01 | 噪声波 + 深度泡沫教程 |
| terminalia/UnityToonWaterShader | 13 | MIT | 2021-02 | 吉卜力风色块 |

### 云
| 项目 | 星 | 许可 | 更新 | 备注 |
|---|---:|---|---|---|
| jiaozi158/UnityVolumetricCloudsURP | 533 | MIT | 2025-05 | URP 体积云，4K 成本高 |
| jaagupku/volumetric-clouds | 212 | MIT | 2023-03 | 体积云参考 |

### 天气 / 昼夜 / 季节
| 项目 | 星 | 许可 | 更新 | 备注 |
|---|---:|---|---|---|
| EnricoMonese/DayNightCycle | 37 | MIT | 2020-10 | 昼夜色卡/光强组织 |
| Slord6/WeatherSystem | 25 | none | 2018-10 | 旧，仅思路 |
| RayznGames/Dyna-Wet | 9 | none | 2026-04 | 湿效果思路 |
| 季节系统 | — | — | — | 无高星开源，自研 |

结论：天气与季节没有可用的高星开源，自研状态机 + 程序化粒子是最可控路线；水/云参考 MIT 项目的参数与算法思路，不复制代码。

## 2. URP 14 官方能力边界（实测文档）

1. **有**：Decal Renderer Feature（可投影材质到物体）、SSAO（屏幕空间环境光遮蔽）、Volume 后处理、Lighting Settings 距离雾。
2. **没有**：内置水体（URP 14 无 Water System）、内置体积雾、内置体积云。
3. 雾：URP 用 Lighting Settings 的线性/指数雾；高度雾/体积雾需自研或后处理。
4. 水面反射：URP 14 无内置平面反射，需要 Render Feature 或自研；SSR 需要第三方/自研。

## 3. 架构（从时间到性能，十二层）

1. **时间层**：SiliconClock（虚拟 24h，可选真实时间）+ Season（春夏秋冬）。
2. **天气层**：SiliconWeatherDirector（自动天气循环、季节降雨概率、权重过渡）。
3. **天空层**：Sky（渐变 + 太阳/月亮 + 星 + 云覆盖）；体积云仅 Ultra。
4. **光照层**：太阳/月亮双光源、色温、强度、阴影；`_SW_*` 统一出口。
5. **雾层**：URP 距离雾 + 自研高度雾；体积雾仅 Ultra。
6. **水层**：Gerstner + 深浅 + 泡沫 + 菲涅尔 + 高光 + 雨滴涟漪 + 风浪；反射（平面/SSR）第二批。
7. **地表层**：湿滑（roughness/反射）、积雪（snow amount/法线）、落叶（decal/粒子）。
8. **植被层**：风动、季节换色、落叶。
9. **粒子层**：雨/雪/落叶/尘土/鸟群/蒸汽。
10. **后处理层**：Bloom/ToneMapping/Color Grading（时段 LUT）/Vignette/DoF/Film Grain/SSAO/Decal。
11. **音频层**：雨/风/雷/城市底噪（AudioMixer + 权重）。
12. **性能层**：分档；体积云/SSR/体积雾仅 Ultra；GPU 粒子。

## 4. 首批实现（本轮）

1. `SiliconWeatherDirector`：自动天气循环 + 季节，驱动 `SiliconWeatherSystem`。
2. `SiliconWeatherParticles`：程序化雨/雪粒子，随权重启停/强度，跟随相机。
3. Sky：加 `_SiCloudCover` 噪声云覆盖（便宜，PC/Deck 可跑）。
4. Water：加雨滴涟漪（`_SW_WeatherRain` 驱动）。
5. WeatherSystem：写 `_SiCloudCover/_SW_Wetness/_SW_Snow/_SW_Season` 全局。

## 4b. 首批实现状态（2026-12-08）

- [x] SiliconWeatherDirector：自动天气循环 + 四季（春多雨/夏晴雷/秋雾/冬雪）。
- [x] SiliconWeatherParticles：程序化雨/雪粒子，随权重启停，跟随相机。
- [x] Sky：`_SiCloudCover` 噪声云覆盖，天气系统按 cloudy/rain/storm/snow 写。
- [x] Water：`_SW_WeatherRain` 驱动雨滴涟漪；`_SW_WeatherWind/Storm` 驱动波高；`_SW_Fog` 叠雾。
- [x] WeatherSystem：写 `_SW_WeatherRain/Wind/Storm`、`_SiCloudCover`、`_SW_Wetness`、`_SW_Snow`。
- [ ] 体积云（Ultra，参考 jiaozi158 MIT）。
- [ ] 水面平面反射/SSR。
- [ ] 湿地面/积雪 shader（`_SW_Wetness/_SW_Snow` 已备）。
- [ ] 植被风动/季节换色。
- [ ] 时段 LUT 后处理。
- [ ] 音频层。

## 5. 后续路线

1. 体积云（Ultra）：参考 jiaozi158（MIT），只在 4K/高档启用。
2. 水面反射：平面反射 Render Feature；或 SSR。
3. 湿地面/积雪：Ground/Building 加 `_SW_Wetness/_SW_Snow`。
4. 植被风动/季节换色：顶点风 + 季节色卡。
5. 后处理时段 LUT：Volume Profile + 四时段参数。
6. 音频层：AudioMixer + 天气权重。
