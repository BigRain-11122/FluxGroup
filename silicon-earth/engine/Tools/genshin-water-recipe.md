# 原神观感水体 · URP 自研算法配方（调研件）

> 调研日期 2026-12-08；只读调研，未改任何工程代码/资产；本件是唯一产物。
> 目标：硅基世界自研 URP 风格化水体，观感对标原神，工程上超过商业 StylizedWater2，且版权干净。
> 口径：数值均为区间（真机再收敛）；每条建议后带 `[记号]`，记号见 §0；`[IP]`＝工程推断（含公开画面观察），未读取任何游戏/商业源码。

## 0. 来源索引

| 记号 | URL / 文件 |
|---|---|
| C-G | https://catlikecoding.com/unity/tutorials/flow/waves/ |
| S-Core | `Assets/SiliconToon/Shaders/Includes/SiliconToonCore.hlsl` |
| S-Wx | `Assets/SiliconWeather/Runtime/SiliconWeatherSystem.cs`、`subsidiaries/cph4/tools/silicon-weather-rendering.md` |
| S-IP | `subsidiaries/cph4/tools/github-toon-research.md`、`subsidiaries/cph4/tools/silicon-toon-IP.md` |
| GH-1 | https://github.com/ColinLeung-NiloCat/UnityURPToonLitShaderExample |
| GH-2 | https://github.com/ChiliMilk/URP_Toon |
| GH-3 | https://github.com/Delt06/urp-toon-shader |
| GH-4 | https://github.com/aniruddhahar/URP-WaterShaders |
| GH-5 | https://github.com/flamacore/UnityHDRPSimpleWater |
| SW2 | https://assetstore.unity.com/packages/vfx/shaders/stylized-water-2-113434 |
| IP | 工程推断（公开画面观察 + 本项目约束） |

## 1. 原神水体"卡通感"拆解 → 可参数化路径

| 观感 | 具体处理（推断） | 可参数化实现 | 来源 |
|---|---|---|---|
| 色阶化深浅 | 近岸青绿→远水深蓝，2–3 级硬边，不是连续渐变 | 屏幕深度差 `d` 送 `SiliconToonStepAA(d, 0.02–0.08)`，再喂 `SiliconToonRampColor(t, shallow/mid/deep)` 三色调色板 | IP + S-Core |
| 硬边泡沫线 | 岸线 + 波峰两条细白线，宽 0.05–0.2m，远处不断裂 | `depthDiff` 阈值 + `fwidth` 抗锯齿，泡沫 2 档色阶，阈值随波峰微调 | IP + S-Core |
| 低对比高光块 | 日反光是大块柔边亮斑，非细长 GGX 条 | `N·H` 经 2–3 档 `SiliconToonStep`，roughness 0.35–0.6，强度压到 0.15–0.35 | IP + S-Core + GH-1 |
| 天空/环境色联动 | 水面吃天顶/地平线色，早晚暖、夜冷 | Fresnel 权重 lerp 进 `_SW_FogColor`（或新增 `_SW_Sky*` 镜像天空 Gradient） | IP + S-Wx |
| 波浪节奏 | 长波主导、短波细碎、整体慢（周期数秒） | 3–4 组 Gerstner + 低频滚动噪声法线；`c=√(g/k)` 让长波更快 | C-G + IP |

共性：`SiliconToonCore` 的"窄 smoothstep 色阶 + 三色 ramp + fwidth 抗锯齿"就是这套观感的统一底座。[S-Core]

## 2. URP 自研实现配方

### 2.1 顶点 Gerstner 波

单波公式（`k=2π/λ`，`f=k(dot(D,p.xz)−c·t)`，`a=S/k`，`c=√(g/k)`）：`P.xz += D·a·cos(f)`；`P.y += a·sin(f)`；切/副切线按导数式累加，`N=normalize(cross(B,T))`。[C-G]
稳定闸：`Σ S_i ≤ 1`（超出会打结），`λ > 2×` 网格边长；需严格循环取 `λ=64/16`（c 比 2:1）。[C-G]

| 波（float4 打包 D.xy,S,λ） | 方向 D | 陡度 S | 波长 λ(m) | 角色 |
|---|---|---|---|---|
| A | (1, 0.15) | 0.18–0.28 | 12–20 | 主涌浪 |
| B | (0.7, 0.7) | 0.10–0.18 | 6–10 | 次波 |
| C | (−0.3, 1) | 0.06–0.12 | 3–5 | 碎波 |
| D | (0.9, −0.4) | 0.03–0.07 | 1.2–2.5 | 细纹（移动端关） |

`ΣS≈0.37–0.65`，留打结余量；参数可由 `_SW_WaveAmp`（风/雨权重）整体缩放。[C-G + IP + S-Wx]

### 2.2 片元（按绘制顺序）

1. 深浅 ramp：`d = sceneDepth−surfaceDepth`（屏幕 UV 采 `_CameraDepthTexture`，URP 需开 Depth Texture）；`t = SiliconToonStepAA(d, 0.02–0.08)` → `SiliconToonRampColor(t, shallow, mid, deep)`。[S-Core + IP]
2. 泡沫带：`foam = step(nTh, n)·(1−smoothstep(d0,d1,d)) + crestMask`，n=世界 UV 噪声，nTh 0.45–0.65，带宽 0.05–0.2m，2 档色阶 + `fwidth` 抗锯齿。[IP + S-Core]
3. 菲涅尔边缘光：`f=pow(1−saturate(dot(N,V)), 3–5)` → `SiliconToonStep(f, 2–3, 0.03–0.08)`；边缘色取 `_SW_FogColor`/天空色。[S-Core + IP + S-Wx]
4. 太阳高光色块：`h=normalize(V+L)`，`specRaw=SiliconGGX(ndh, 0.35–0.6)·saturate(N·L)` → `SiliconToonStep(specRaw, 2–3, transition)`，乘 `_SW_LightColor`。[S-Core + IP]
5. 世界 UV 连续：噪声/泡沫用 `positionWS.xz·scale`（复用 `SiliconToonTriplanarUV` 地面分支），沿 `D` 滚动，用 repeat sampler 且避免 `frac` 接缝。[S-Core + IP]
6. 透明/深度：`Queue=Transparent`、`Blend SrcAlpha OneMinusSrcAlpha`、`ZWrite Off`；泡沫处 alpha 0.85–0.98；水底地形先画避免排序错；仅不透明变体可 `ZWrite On`。[IP]
7. 天气接入口：include `SiliconToonCore.hlsl`，读 `_SW_SunDir/_SW_LightColor/_SW_AmbientMin/_SW_FogColor` 并用 `SiliconWeatherActive()` 判定；建议新增 `_SW_WaterTint`（浅/中/深打包）与 `_SW_FoamBoost`（雨 1.2–1.6×），由 `SiliconWeatherSystem` 每帧一次 flush；禁用 `SetGlobal*` 覆盖 `UnityPerMaterial` 字段。[S-Wx + S-Core]

### 2.3 边界

- 不引入 Tidework / StylizedWater2 源码；只复用自研 `SiliconToonCore.hlsl`。[S-IP]
- SW2 仅作视觉/性能对照物（购买安装），不反编译、不抄参数。[IP + SW2]

## 3. 版权

可借鉴（MIT：学思路 + 独立实现 + 文件头署名 + ThirdPartyLicenses 放全文；星数为 GitHub API 2026-12-08 实测约数）：[S-IP]

| 仓库 | ★约 | 许可 | URL | 可借鉴点 |
|---|---|---|---|---|
| ColinLeung-NiloCat/UnityURPToonLitShaderExample | 7.9k | MIT | GH-1 | 色阶 AA、单 CBUFFER |
| ChiliMilk/URP_Toon | 1.4k | MIT | GH-2 | 阴影衰减并入 ramp |
| Delt06/urp-toon-shader | 0.5k | MIT | GH-3 | 数值 step / ramp 双档 |
| aniruddhahar/URP-WaterShaders | 0.3k | MIT | GH-4 | URP 水深/折射管线组织 |
| flamacore/UnityHDRPSimpleWater | 0.3k | MIT | GH-5 | 参数组织（HDRP，仅思路） |

禁区（不得复制代码/常量表/文件结构）：[S-IP]

- stalomeow/StarRailNPRShader ★约1.0k **GPL-3.0** https://github.com/stalomeow/StarRailNPRShader — 只可读思路。[S-IP]
- PaoloESAN/gacha-setup ★约0.07k **GPL-3.0** https://github.com/PaoloESAN/gacha-setup — 同上。[IP]
- Hoyotoon/MMDGenshin ★约0.14k **无许可** https://github.com/Hoyotoon/MMDGenshin — 无许可＝保留所有权利。[IP]
- hecomi/UnityWaterSurface ★约0.26k **无许可** https://github.com/hecomi/UnityWaterSurface — 同上。[IP]
- StylizedWater2 为商业付费资产：不得复制其 shader/参数/贴图，仅做对照。[SW2 + IP]

合规口径：算法/思想不受版权保护；本配方全部为独立实现，文件头按 S-IP 模板署名，MIT 全文入库，GPL/无许可/商业资产零代码入库。[S-IP]

## 4. 性能

| 项 | 移动/WebGL 可选档 | PC 1080p/60 档 | 来源 |
|---|---|---|---|
| Gerstner 波数 | 2–3（关 D 细纹） | 3–4（上限 6） | C-G + IP |
| 顶点网格 | ≤64×64/块 | 128×128–256×256/块 | IP |
| 贴图采样/像素 | 2–3（深度 + 1 噪声） | 4–6（+ 细节噪声/反射） | IP |
| 变体数 | 2（波数 × 泡沫合并） | 4–6（波数 × 泡沫 × 折射） | IP |
| 带宽 | 深度 R16/R32 1 张 + 噪声 256–512² 单通道 | 同左 + 噪声 512–1024²；可选 1/2 分辨率反射 RT | IP |
| 水体帧时预算 | ≤2–3 ms | ≤1.5–2.5 ms（GTX1060/RX580 级） | IP |

PC 首发既有约束（阴影 100–150m、后处理全栈）会挤压水体预算，验收按整帧 60fps 而非水体单独达标。[工程推断 + `subsidiaries/cph4/tools/silicon-world-style-gap-20261208.md`]

## 5. 验收判据（"更强且原创"）

1. 原创性：新 shader 与 GH-1..GH-5、SW2 做源码比对，0 段 ≥8 行连续复制；文件头署名 + MIT 全文齐备；无第三方资产入库。[IP + S-IP]
2. 观感：同场景/相机/时刻/后处理与 SW2 并排 ≥6 组（晨/午/昏/夜/雨/岸线特写），≥3 人盲测中我方"更像原神卡通感"胜出 ≥4/6 组。[IP + SW2]
3. 硬指标：运行时钳制 `ΣS≤1`，波峰无打结；1080p 连续 10s 录屏泡沫线无锯齿闪烁；昼夜切换水色无跳变。[C-G + IP + S-Wx]
4. 性能：同分辨率同画质下水体 pass GPU 时间 ≤ SW2 的 0.8×，或持平但 §5.2 盲测胜出；无深度纹理档自动降级不黑屏。[IP]
5. 工程一致：复用 `SiliconToonCore` ramp 与 `_SW_*` 全局，不新增第三方包；无头编译 `CS_ERRORS=0 / SHADER_ERRORS=0`；改动仅限水体相关文件。[S-Core + S-Wx + IP]

## 6. 证据边界

- 原神为闭源商业游戏，§1 全部为公开画面观察推断，未接触其 shader/源码；这是"观感对标"而非"算法还原"。[IP]
- SW2 商品页动态内容未完整取回，其具体参数未作事实引用，仅作对照物；GPL/无许可项目零代码引用。[SW2 + S-IP]
- 星数/许可为 GitHub API 2026-12-08 实测约数，可能随时间漂移。[IP]
