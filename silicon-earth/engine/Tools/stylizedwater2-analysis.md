# StylizedWater2 商业资产逆向剖析（只读调研）

> 范围：`D:\FluxGroup\silicon-earth\engine\Assets\StylizedWater2/`（下称 `SW2/`）。工程根 = `D:\FluxGroup\silicon-earth\engine`。
> 方法：只读文件清点 + HLSL/C# 逐段阅读 + 现成日志/编译产物推断；**未运行引擎、未改任何工程文件**。行号为文件内 1-based 实读行。
> 授权事实：`SW2/package.json:4-8` 标注 `version 1.7.1` / `Staggart Creations`；几乎每个 HLSL 头部（如 `SW2/Shaders/Libraries/Waves.hlsl:1-3`）写明 `Copyright protected under Unity Asset Store EULA`。故下文严格区分"算法思想"与"表达"。

## 1. 资产清点（确切文件数）

`SW2/` 非 `.meta` 文件共 **230** 个，`.meta` 共 **261** 个（230 文件 + 31 目录）。

| 类别 | 数量 | 关键路径 |
|---|---|---|
| `.hlsl` 库 | 14 | `SW2/Shaders/Libraries/`：`Common.hlsl`(215行)、`ForwardPass.hlsl`(914行)、`Lighting.hlsl`(287行)、`Reflections.hlsl`(119行)、`Waves.hlsl`(89行)、`Features.hlsl`(134行)、`Foam.hlsl`(42行)、`Caustics.hlsl`(50行)、`Fog.hlsl`(80行)、`Vertex.hlsl`(139行)、`Tesselation.hlsl`(151行)、`Input.hlsl`(110行)、`URP.hlsl`(73行)、`Displacement.hlsl`(66行) |
| `.shader` | 1 | `SW2/Shaders/WaterCutoutMask.shader`（`Shader "Stylized Water 2/Cutout"`，L1） |
| `.watershader` | 1 | `SW2/Shaders/StylizedWater2_Standard.watershader`（471 行模板，由自定义 importer 宏展开） |
| `.shadergraph` / `.shadersubgraph` | 1 / 2 | `SW2/_Demo/DemoAssets/Materials/SWS_DemoFoliageShader.shadergraph`；`SW2/Shaders/SubGraphs/Sample Water Height|Normal.shadersubgraph` |
| `.cs` | 26 | `Runtime/` 12（含 `Rendering/PlanarReflectionRenderer.cs` 535行、`PipelineUtilities.cs` 611行、`Buoyancy.cs` 268行）；`Editor/` 14（含 `MaterialUI.cs` 1540行、`ShaderConfigurator.cs` 771行） |
| `.mat` | 43 | 主体 15 款：`SW2/Materials/StylizedWater2_{Clear,Desktop,Frozen,Lava,LavaFlow,Lowpoly,Mobile,Murky,Ocean,Realistic,River,Smooth,Swamp,Toon,ToxicGoop}.mat`；另有 Effects 7、Demo 20、遮罩 1 |
| `.unity` demo 场景 | 5 | `SW2/_Demo/{StylizedWaterDemo,RiverDemo,WavesExample,Diorama,ParticleShowcase}.unity` |
| 贴图 | 71 | `.png` 65 + `.exr` 5 + `.psd` 1；核心水体 13 张（`Materials/Textures/Normals/` 4、`Foam/` 6、`Caustics/` 2、`IntersectionNoise.png` 1），特效 14 张，Demo 36+5+1 |
| 其余 | 40 | prefab 27、fbx 10、watermesh 4、asset 9、terrainlayer 8、asmdef 2、json/md/pdf/txt/url/lighting 各 1 |

## 2. 主水体 shader 的功能与技术方案（逐项带证据）

载体是 `StylizedWater2_Standard.watershader` 模板：L179-185 `Tags`（Transparent / UniversalPipeline / `Queue=Transparent+%render_queue_offset%`）、L205-208 `ForwardLit` Pass（`Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha`）、L229-244 feature 关键字、L325-371 按顺序 include 各库；L384-425 第二个 `DepthOnly` Pass 承载位移预通道。

| # | 视觉效果 / 技术 | 证据（文件:行或函数） | 实现要点 |
|---|---|---|---|
| 1 | **Gerstner 四波叠加 + 顶点动画** | `Waves.hlsl:15/34/54/72` `GerstnerOffset4/ GerstnerNormal4/ Gerstner/ GetWaveInfo`；`Vertex.hlsl:76-84`；`ForwardPass.hlsl:269-281` | 4 分量 amp/freq/steepness/dir 打包；按 `_WaveCount` 循环累乘频率；`STEEPNESS_SCALE 0.01`；顶点与像素各算一次；蓝通道顶点色压浪 |
| 2 | **世界空间 UV 连续** | `Common.hlsl:63-78` `GetSourceUV`；属性 `_WorldSpaceUV`（模板 L18） | `lerp(meshUV, wPos.xz - _WaterPositionOffset.xz, state)`；可选 0.5 像素化 UV |
| 3 | **远近两级法线 + 双采样 RNM 混合** | `Features.hlsl:8-14,17-75` `BlendTangentNormals/SampleNormals`；模板 L107-115 | `_BumpMap` 双层反向滚动、`_BumpMapLarge` 按距离淡入、`_BumpMapSlope` 河道坡面 |
| 4 | **深度渐变（深/浅色 + 吸收）** | `ForwardPass.hlsl:139-167` `GetWaterDensity`、`:169-186` `GetWaterColor`、`:428-446` | `1-exp(-depth*k*0.1)`；`exp(-density*(depth+accumulation))` 消光 + `exp(-absorption*accumulation)` 散射 |
| 5 | **屏幕空间折射 + 色散 + 边缘回退** | `Features.hlsl:104-135` `ScreenEdgeMask/RefractionOffset`、`:137-152` `SampleOpaqueTexture`；`ForwardPass.hlsl:40-85` | `refract(-viewDir, normalWS, 1/1.333)`；采样偏移后深度复核，前景像素拒绝折射；RGB 分通道偏移 |
| 6 | **相交泡沫 shoreline** | `Features.hlsl:77-102` `SampleIntersection`；`ForwardPass.hlsl:449-501` | 深度梯度/顶点色 R 双源，Sharp=`step`+正弦波纹、Smooth=双噪声叠加；水面低于场景时剔除 |
| 7 | **浪尖/坡面表层泡沫** | `Foam.hlsl:15-50` `SampleFoamTexture`；`ForwardPass.hlsl:503-565` | 双 UV 层滚动 + 坡度拉伸，`crest/baseFoam/foamSlopeMask` 合成，`smoothstep` 溶解 |
| 8 | **焦散（含方向光投影）** | `Caustics.hlsl:9-27,29-54`；`ForwardPass.hlsl:572-599`；`SetupConstants.cs:76-99` | 两层流动图 `min()` 取交并乘 2，色度 `lerp(gray, rgb)`；CPU 按太阳旋转给 `CausticsProjection` 逆矩阵；阴影遮罩 |
| 9 | **反射：探针 / SSR / 平面反射** | `Reflections.hlsl:12-16,28-72,101-119`；`ForwardPass.hlsl:636-675`；`PlanarReflectionRenderer.cs:29-55` | Schlick Fresnel（`AIR_RI=1.000293`）；视空间 raymarch 12 步 + 厚度判定 + 屏幕边缘衰减；`_PlanarReflection` RT 按 alpha 混合 |
| 10 | **太阳/点光高光 + 闪片** | `Lighting.hlsl:132-161` `SpecularReflection`；`ForwardPass.hlsl:602-630` | Blinn-Phong `pow(NdotH, lerp(8196,64,size))`；`_SparkleSize` 对切线法线 y 做 `step`，随太阳高度淡出 |
| 11 | **次表面透光 translucency** | `Lighting.hlsl:31-54,82-125`；`ForwardPass.hlsl:753-771` | `pow(dot(-view,light),exp)` × 曲率 × 阴影；叠加主光与额外光；太阳接近地平线时衰减 |
| 12 | **地平线 Fresnel 色** | `ForwardPass.hlsl:730-737` | `pow(VdotN,_HorizonDistance)*_HorizonColor.a` 混 `_HorizonColor` |
| 13 | **顶点高度着色 / 边缘淡出 / 透明排序** | `ForwardPass.hlsl:436,742-750,879-911` | `_WaveTint*offset.y` 增色；`edgeFade=verticalDepth/(_EdgeFade*0.01)`；折射时 alpha 仅保留 edgeFade；河道用顶点绿通道再乘 alpha |
| 14 | **背面（水下）渲染分支** | `ForwardPass.hlsl:205,342-348,480-483,732-736,886-903`；模板 L338-341 | `IS_FRONT_VFACE` 区分正/背面，水下走 `ShadeUnderwaterSurface`（扩展模块） |
| 15 | **GPU 实例化 / DOTS / 绘制层 / Forward+** | 模板 L220-223、L289-315；`WaterObject.cs:33-63`（MPB 注入） | `multi_compile_instancing`、`instancing_options renderinglayer`、`_FORWARD_PLUS`、`_LIGHT_LAYERS` |
| 16 | **位移预通道（供其他物体采样水高）** | `DisplacementPrePass.cs:11-31,74`；`Displacement.hlsl:15-57`；模板 L405-425 | 500m range / 0.25m cell 的 RT，写入高度，`VOID_THRESHOLD=-1000` 判无效；ShaderGraph 暴露 `*_float` 节点 |
| 17 | **GPU 曲面细分** | `Tesselation.hlsl:66-132`；模板 L351-359 | 距离细分 `CalcDistanceTessFactor`，`fractional_odd`，自制三角边系数避免裂缝；`MAX_TESSELLATION_FACTORS 64/15` |
| 18 | **浮力 / 随浪起伏 / 网格生成** | `Buoyancy.cs:89-149,269`；`AlignToWaves.cs:78`；`WaterGrid.cs:98`；`WaterMesh.cs:62` | CPU 复算波高供物理；网格按 camera 吸附对齐 |
| 19 | **第三方雾/后处理集成钩子** | `Fog.hlsl:23-77`；模板 L247、L286-287 | `#ifdef` 分支接 Cloudy/Enviro/Azure/Cozy/Buto 等；`_WaterFogDisabled` 全局开关 |
| 20 | **昼夜颜色？——无内置昼夜系统** | 模板属性 L31-36 仅有 `_BaseColor/_ShallowColor/_HorizonColor`；`Lighting.hlsl:101-116` 只按太阳角度衰减 | 结论：依赖引擎光照，未自带时间/天气色轮（这是自研差异化空间） |

### 难懂片段的理解与置信度

- `Common.hlsl:169-196` `ReconstructWorldPosition`：同时算透视反投影和 `UNITY_MATRIX_I_VP` 的视口反投影，并对 reversed-Z 反转矩阵第二行（`viewToWorld._12_22_32_42 = -...`）。**理解**：Unity 逆 VP 矩阵在 reversed-Z 下的已知缺陷补丁。**置信度 0.75**（意图清楚，具体行索引需实机验证）。
- `ForwardPass.hlsl:58-62` `normalSign = ceil(dot(viewDir,waveNormal))`，为 0 时置 -1。**理解**：按正反面对深度法线方向取符号，避免水下背面梯度反号。**置信度 0.85**。
- `ForwardPass.hlsl:460` `interSecGradient = 1-saturate(exp(intersectionHeightDelta)/_IntersectionLength)`。**理解**：期望用负深度差做指数衰减；但 `DepthDistance()`（`Common.hlsl:86`）用 `length()` 保证非负，此处符号可疑，疑似该版本遗留问题。**置信度 0.5**（需运行时截图确认）。
- `Waves.hlsl:91-97` 循环内 `amp *= fadeFactor` 且 `i<=WAVE_COUNT`。**理解**：距离衰减会被多次乘算，波数越高衰减越快；非严格物理。**置信度 0.7**。

## 3. 版权边界（自研必须遵守）

**可借鉴（只取功能/数学思想，独立重写）**：Gerstner 四波求和并用解析法线做顶点位移；屏幕深度重建世界坐标求水体厚度；颜色消光/散射的指数模型；法线双层反向滚动 + RNM 合并；折射偏移后用深度遮挡修正；浪尖高度掩码 + 双 UV 泡沫；焦散双图取交；Fresnel 混反射/地平线色；Schlick 近似与屏幕 raymarch 反射；顶点色通道打包 R/G/B/A 掩码；位移高度 RT 供浮力采样。**这些是公开图形学方法，重写时须换数据布局、命名与调参。**

**禁止复制（具体表达）**：HLSL 函数体、结构体字段顺序、注释、宏组合方式、`CBUFFER` 排列、import 链与 `#pragma` 组合、任何贴图二进制与 .meta GUID、编辑器 UI 布局、C# 类名/命名空间/算法实现。下表字面量在自研中**一律不得出现**（枚举为主，非穷尽）：

- **Shader/资产名**：`Stylized Water 2/Standard`、`Stylized Water 2/Standard (Tessellation)`、`Stylized Water 2/Cutout`；`StylizedWater2_{Desktop,Toon,Ocean,...}.mat`、`StylizedWater_Desktop.prefab`、`SW2_ParticleMeshes.fbx`；GUID `d7b0192b9bf19c949900035fa781fdc4`（`SW2/Shaders/StylizedWater2_Standard.watershader.meta:2`）。
- **命名空间/类/宏**：`StylizedWater2`、`sc.stylizedwater2.runtime/editor`（`SW2/Runtime/sc.stylizedwater2.runtime.asmdef`）、`WaterSurface`、`WaveInfo`、`SceneData`、`TranslucencyData`、`WaterObject`、`WaterGrid`、`GetWaveInfo`、`GerstnerOffset4`、`GerstnerNormal4`、`SampleFoamTexture`、`SampleIntersection`、`SampleCaustics`、`RaymarchSSR`、`PopulateSceneData`、`GetWaterDensity`、`ForwardPassFragment`、`TIME_VERTEX`、`PackedUV`、`GetSourceUV`、`SCREENSPACE_REFLECTION_DISTORTION_MULTIPLIER`。
- **属性名**：`_BaseColor/_ShallowColor/_HorizonColor/_HorizonDistance/_ColorAbsorption/_WaveTint/_DepthVertical/_DepthHorizontal/_DepthExp/_EdgeFade/_IntersectionLength/_IntersectionNoise/_FoamTex/_FoamTexDynamic/_BumpMapLarge/_BumpMapSlope/_NormalSubTiling/_CausticsTex/_CausticsChromance/_SunReflectionSize/_PlanarReflectionsEnabled/_WaveSteepness/_WaveCount/_WaveDirection/_ShoreLineWaveStr/_CustomTime/_WaterPositionOffset`（模板 L12-170；`Input.hlsl:8-105`）。自研统一用 `_SiWater*` / `_SW*` 前缀。
- **独特常量**：`AIR_RI 1.000293`、`REFRACTION_IOR_RCP 0.7501875`、`STEEPNESS_SCALE 0.01`、`RAD2DEGREE 57.29578`、`FOAM_CHANNEL 0`、`CHROMASHIFT_SIZE 0.05`、`SPECULAR_POWER_RCP 0.01562`、`VOID_THRESHOLD -1000`、`SSR_SAMPLES 12/SSR_STEPSIZE 0.75/SSR_THICKNESS 1.0`、`MAX_WAVE_COUNT 5`、amp(0.3,0.35,0.25,0.25)/freq×1.3,1.35,1.25/steepness 12.0/dir(0.3,0.85,0.85,0.25) 等（`Waves.hlsl:76-81`）、`lerp(8196,64,...)`（`ForwardPass.hlsl:629`）、`_DistanceNormalsFadeDist (100,300)`、`_HorizonDistance 8`。
- **贴图/资源**：`SW2/Materials/Textures/` 下 13 张、`SW2/Materials/Effects/Textures/` 下 14 张及对应 `.meta` GUID，一张都不能拷入自研目录；泡沫造型应自绘或程序生成。

## 4. 工程健康（2022.3.62t19 + URP 14.2.0-t1）

- 版本实证：`ProjectSettings/ProjectVersion.txt:1-3` = `2022.3.62t19`（团结 1.11.2）；`Packages/manifest.json` = `com.unity.render-pipelines.universal: 14.2.0-t1`。资产自带 `SW2/package.json:6,11` 声明 unity 2021.3 / URP 10.3.2，向下兼容路径已在模板中用 `UNITY_VERSION >=` 分支覆盖（模板 L222、L270-279、L294-315）。
- **C# 编译成功**：`Library/ScriptAssemblies/sc.stylizedwater2.runtime.dll`(52,224B) 与 `sc.stylizedwater2.editor.dll`(1,223,168B) 均存在，时间戳 2026-12-08 15:51:49；`Library/Bee/artifacts/1900b0aE.dag/` 下有对应 `.pdb/.rsp/.ref.dll`。无断链证据。
- **Shader 编译部分成功但有外部雾集成错误**：`Logs/shadercompiler-TuanjieShaderCompiler.exe{5,7,9}.log` 显示 `Stylized Water 2/Standard (Tessellation)` 的 ForwardLit 各阶段有 `ok=1` 输出，但 Vertex/Hull/Fragment 片段报 `error: 1 plat 4 at Assets/_External/Vendor/ThirdParty/VFX/MISC-049/Packages/com.distantlands.cozy.core/Runtime/Shaders/Includes/StylizedFogIncludes.cginc(100/104): implicit truncation of vector type`。根因：`SW2/Shaders/StylizedWater2_Standard.watershader.meta:16-17` `autoIntegration:1 / fogIntegration:1`，`Fog.hlsl:23-77` 的 `#ifdef COZY` 分支调用了第三方雾函数；**错误在第三方雾库，不在 SW2 水体代码**，但会导致使用 COZY 雾时变体失效。关闭 `fogIntegration` 或修第三方 .cginc 即可（本轮未改）。
- **可选扩展文件缺失属预期**：`watershader.meta:35-50` 依赖列表含 `Shaders/Underwater/UnderwaterFog.hlsl`、`UnderwaterShading.hlsl`、`DynamicEffects/DynamicEffects.hlsl`，磁盘上均不存在；模板 L339-340、L348 的 include 被 `#ifdef UNDERWATER_ENABLED / DYNAMIC_EFFECTS_ENABLED` 包裹，而 `Editor/ShaderConfigurator.cs:446-462` 仅在 `underwaterInstalled/dynamicEffectsInstalled` 时生成对应 `multi_compile`，故不是断链。`Editor/WaterShaderImporter.cs:173` 注释亦说明这类缺失被视作 false positive。
- **GUID 完整性**：`SW2/` 内 26 个外部 GUID 引用中 17 个可在 `Library/PackageCache/com.unity.render-pipelines.{core,universal}@14.2.0-t1` 解析；余下 9 个中 2 个是 Unity 内置 `0000...e/f`，7 个集中在 demo 场景缺失脚本（`_Demo/RiverDemo.unity:8834,8970`、`_Demo/ParticleShowcase.unity:591,648`）与 demo 材质缺贴图（`_Demo/DemoAssets/Materials/SWS_DemoRock.mat:30`、`Materials/Effects/WaterRipple.mat:58`）。**核心 `StylizedWater2_Desktop.mat` / `Toon.mat` 的 `m_Shader` 正确指向 `d7b0192b...`**，即主水体 shader 未断链。
- 结论：核心运行时可直接借鉴其"能编译"这一事实作为参照，但不要继承它的第三方雾耦合与可选扩展式 importer 复杂度。

## 5. 自研 SiliconToon/Water 功能优先级

约定：自研路径 `Assets/SiliconToon/Shaders/SiliconToon_Water.shader` + `Includes/SiliconToonWaterCore.hlsl`，属性统一 `_SiWater*`，天气读既有 `Assets/SiliconToon/Shaders/Includes/SiliconToonCore.hlsl:14-24` 的 `_SW_SunDir/_SW_LightColor/_SW_AmbientMin/_SW_FogColor/_SW_FogDensity` 与 `SiliconWeatherActive()`。

**P0（首版必须有，对标 SW2 基本盘）**
1. 2–4 波 Gerstner + 解析法线 + 顶点/像素双路径，世界坐标 UV 连续（大地图不出现接缝）。
2. 深度渐变 + 指数吸收 + 折射（Opaque Texture） + Shoreline 泡沫，含 edge fade 与透明排序。
3. 主光高光 + Fresnel 反射（至少 probe），雾走项目内建路径，**不接任何第三方雾**。
4. 实例化 + URP 14.2 关键字与 Forward+ 分支，SRP Batcher 友好（per-material CBUFFER 一次声明）。

**P1（差异化 ① ② ③，SW2 没有）**
5. **① 天气联动**：`SiliconWeatherActive()` 为真时用 `_SW_SunDir` / `_SW_LightColor` / `_SW_AmbientMin` 驱动水体深浅色、泡沫色与高光强度，昼夜色轮随 `SiliconClock` 连续变化；SW2 只有静态颜色与太阳角度衰减（第 2 节 #20）。
6. **② 卡通色阶浪与泡沫**：复用 `SiliconToonStep()`（`SiliconToonCore.hlsl:32`）把波高、泡沫掩码、Fresnel 量化成 2–4 级硬边色块，贴合硅基世界 toon 语言；SW2 是连续 PBR-ish 渐变。
7. **③ 大世界 UV 连续 + 浅水透明排序**：世界 XZ 投影 UV 加 camera-relative 原点（避免 10km 外精度抖动），浅水区按深度分档 Queue/alpha 与场景半透明排序，避免 SW2 的 `edgeFade` 单通道方案在水下/浅滩穿插。
8. 焦散 (CPU 方向投影矩阵) 与位移高度 RT（供浮力/涟漪采样）按 SW2 的功能思路独立实现。

**P2（差异化 ④ ⑤ + 增强）**
9. **④ 气泡/涟漪粒子接口**：预置 VFX Graph/Particle System 与水体 shader 的 `SiWaterRipple` 事件通道（世界坐标 + 半径 + 强度），由粒子写 RT，水体采样；SW2 只有静态 prefab 特效（`SW2/Prefabs/Effects/` 12 个）。
10. **⑤ 硅基风格化专属**：低多边形水面 + 硬边白沫描线、夜间发光波纹（走 `_SW_*` 夜间色），与 SiliconToon 建筑/地面同一 ramp。
11. SSR/平面反射可裁剪为高档开关；曲面细分仅 PC 高档启用；河道坡面泡沫属可选模块，不进首版。

> 借鉴边界复述：只实现上述**功能与数学思路**；任何 shader 名、属性名、函数名、常量数值、贴图、GUID、目录结构均不得沿用 SW2 原文。
