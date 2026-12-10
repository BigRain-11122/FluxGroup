# 昼夜天空与光照 · URP 14.2.0-t1 实测可行方案

> 只读产物：仅读官方包缓存与工程配置，本轮未改任何 shader/asset。行号均为 1-based 实读。
> 缩写 `URP` = `Library/PackageCache/com.unity.render-pipelines.universal@14.2.0-t1`；
> `CORE` = 同级 `com.unity.render-pipelines.core@14.2.0-t1`；工程根 = `D:\FluxGroup\silicon-earth\engine`。
> 版本实证见 `subsidiaries/cph4/tools/silicon-toon-urp-skeleton.md` 抬头（`URP/package.json:L5-6`）。

**结论**：本版本走「自研 `_SW_*` 全局参数 + 真实 Directional Light + 程序化卡通天空穹顶 + 现有 Volume 后处理微调」这一条路；不要指望 Volume 的 Skybox/Fog override（包内不存在），也不要试图覆盖 `_MainLightPosition`（URP 每帧重写）。

## ① 全局 shader 变量（哪些能写、哪些不能）

- **本分支没有 `ShaderVariablesGlobal.hlsl`**：`CORE/ShaderLibrary` 目录无该文件；`CORE/ShaderLibrary/Common.hlsl:390-398` 只有 `GLOBAL_CBUFFER_START(name, reg)` 宏（非 ray-tracing 时退化为 `CBUFFER_START(name)`）；全包 grep `UnityPerFrame` 无命中。因此不要按「写进 ShaderVariablesGlobal / UnityPerFrame」设计接口。
- URP 自有全局是**声明在 CBUFFER 之外**的普通 uniform：`URP/ShaderLibrary/UnityInput.hlsl:40-45`（`_Time/_SinTime/_CosTime/_TimeParameters`）、`:209-215`（`unity_AmbientSky/Equator/Ground`、`unity_FogParams`、`unity_FogColor`）；`URP/ShaderLibrary/Input.hlsl:101-105`（`_MainLightPosition/_MainLightColor/_MainLightOcclusionProbes/_MainLightLayerMask`）。
- URP 自己就用 `SetGlobalVector` 写这些全局：`URP/Runtime/UniversalRenderPipeline.cs:2314-2316`（把 `RenderSettings.ambient*Color` 经 `CoreUtils.ConvertSRGBToActiveColorSpace` 后写入），`URP/Runtime/ForwardLights.cs:540-546`（每帧由可见光重算 `_MainLightPosition/_MainLightColor`）。**所以 `_MainLight*、_Time、unity_FogColor` 不能由天气脚本持久覆盖**；主光必须改真实 `Light`，镜像值放进 `_SW_*`。
- 工程已有契约：`Assets/SiliconToon/Shaders/Includes/SiliconToonCore.hlsl:14-18` 声明 `_SW_SunDir`(xyz=方向,w=启用标志)、`_SW_LightColor`(rgb=色,a=强度)、`_SW_AmbientMin`、`_SW_FogDensity`、`_SW_FogColor`，均在 CBUFFER 外；同文件 `:22-24` 的 `SiliconWeatherActive()` 用 `step(0.5h, _SW_SunDir.w)` 判定。它们可被 `Shader.SetGlobalVector/SetGlobalFloat` 写入，且不会破坏 SRP Batcher。
- 写入口建议（唯一 flush，ID 缓存；`Shader.PropertyToID` 的具体重载不在包内 → **待验证**）：
  ```csharp
  Shader.SetGlobalVector("_SW_SunDir", new Vector4(dir.x, dir.y, dir.z, enabled ? 1f : 0f));
  Shader.SetGlobalVector("_SW_LightColor", new Vector4(c.r, c.g, c.b, intensity));
  Shader.SetGlobalFloat("_SW_AmbientMin", ambientMin);
  ```
  颜色按线性空间传（参照 `UniversalRenderPipeline.cs:2314-2316` 的显式转换）；自定义 shader 是否需再做一次转换 **待验证**。
- 读取方式：自研 shader 只需 include `SiliconToonCore.hlsl`（`SiliconToon_Building.shader:79`、`SiliconToon_Ground.shader:79` 已 include），即可直接引用同名变量。**现状缺口**：两个 shader 片元仍传 `_SiAmbientMin` 等材质参数（`SiliconToon_Building.shader:136-141`、Ground `:162-164`），`_SW_*` 声明后未被消费；需在调用点用 `SiliconWeatherActive()` 做 `lerp(_SiAmbientMin, _SW_AmbientMin, active)` 之类的接线（属后续实现，本轮未改）。
- **不能全局写的**：`UnityPerMaterial` 里的属性，例如 `SiliconToon_Sky.shader:46-54` 的 `_SiSkyTop/_SiSkyHorizon/_SiSunDirection/...`。`Shader.SetGlobal*` 不会可靠覆盖它们（SRP Batcher 按 per-material CBUFFER 提交）；天空只有一份材质，用 `Material.SetVector/SetColor` 即可；若坚持全局驱动，须把这些字段移出 CBUFFER 并改成 `_SW_Sky*` 名字。

## ② 现有 Volume / Renderer 配置与可脚本化 override

- `Assets/Settings/VoxelForgeURP.asset`：`:13` = VoxelForgeURP，`:26` `m_SupportsHDR:1`，`:47` `m_MainLightShadowsSupported:1`，`:91` `m_ShadowDistance:50`，`:92` `m_ShadowCascadeCount:4`，`:106` `m_UseSRPBatcher:1`，`:136` `m_VolumeFrameworkUpdateMode:0`。枚举 0=`EveryFrame`（`URP/Runtime/Data/UniversalRenderPipelineAsset.cs:382-400`），故脚本改参数下一帧自动生效；若切到 `ViaScripting=1`，须显式 `Camera.UpdateVolumeStack()`（`URP/Runtime/UniversalAdditionalCameraData.cs:199-209`）。
- `Assets/VoxelForge/Art/DesktopThemeVolume.prefab:48-52`：`m_IsGlobal:1`、`priority:1`、`blendDistance:0`、`weight:1`、`sharedProfile` GUID `3ea7fa00904c34949a071ca09bb897b2`。该 GUID 在 `Assets` 内未检索到对应 `.meta`（`DesktopTheme.asset.meta` 是另一 GUID）→ **待验证**（可能是失效引用）。同名 profile 内容见 `Assets/VoxelForge/Art/DesktopTheme.asset`：Vignette `:13`、WhiteBalance `:41`、ColorAdjustments `:60`、Tonemapping `:88`、Bloom `:146`。
- 字段实证（C# 字段名 / 类型）：`ColorAdjustments` = `postExposure:17`、`contrast:23`、`colorFilter:29`、`hueShift:35`、`saturation:41`（`URP/Runtime/Overrides/ColorAdjustments.cs`）；`WhiteBalance` = `temperature:16`、`tint:22`（同目录 `WhiteBalance.cs`）；`LiftGammaGain` = `lift:16`、`gamma:22`、`gain:28`（同目录 `LiftGammaGain.cs`，工程实例在 `Assets/VoxelForge/Art/Sample0_NeonStation.asset:119-130`）。三者均可用 `profile.TryGet<T>(out t)`（`CORE/Runtime/Volume/VolumeProfile.cs:210`）后 `t.saturation.Override(v)`（`CORE/Runtime/Volume/VolumeParameter.cs:220-223` 同时置值与 overrideState）。
- 运行时必须取 `Volume.profile` 而不是 `sharedProfile`：`CORE/Runtime/Volume/Volume.cs:58-63` 明说改 sharedProfile 会影响所有 Volume 并改到磁盘资产；`:80-95` 的 `profile` 会复制一份实例。`Volume` 字段 `isGlobal:21`、`priority:41`、`blendDistance:48`、`weight:54`。
- **Skybox / Fog override 在本版本不可用**：`URP/Runtime/Overrides/` 目录无 `Skybox.cs`/`Fog.cs`，`CORE/Runtime/Volume/` 只有框架类；全包 `class Skybox :` / `class Fog :` grep 0 命中；工程 profile 也无 `m_Name: Skybox/Fog`。替代路径：天空走 `RenderSettings.skybox`（`URP/Runtime/UniversalRenderer.cs:1686-1689` 据此 enqueue `m_DrawSkyboxPass`，`URP/Runtime/Passes/DrawSkyboxPass.cs:10,30-56`），雾走 `RenderSettings.fog`（`URP/Runtime/DeferredLights.cs:1095` 有 `!RenderSettings.fog` 判断）或自研 `_SW_Fog*`；引擎侧 setter 行为 **待验证**。
- 其他 profile 基线可供比较：`DawnCool.asset`（WhiteBalance `temperature:-5`、`saturation:4`）、`NeonNight.asset`（`temperature:-12`、`tint:5`、`saturation:8`）；昼夜只改这些参数即可，不必新建 Volume。

## ③ 天空方案对比与推荐

| 方案 | 盘上事实 | 适配固定正交俯视卡通城市 |
|---|---|---|
| 程序化天空盒（自研） | `SiliconToon_Sky.shader` 已落地：三段渐变 + 硬边太阳 + 星点，零贴图采样 | **推荐**：色阶可控、随 `_SW_*` 连续变色、无 cubemap 内存；与 SiliconToon ramp 同一套美术语言 |
| URP 官方 Skybox | 包内**没有** skybox shader（`Shaders/` 下 `*Skybox*` 0 命中）；由 `DrawSkyboxPass.cs:10,30-56` 走引擎内建 skybox renderer list | 引擎内建 `Skybox/Procedural` 的参数是物理天空模型，卡通色阶与光照曲线难统一；**待验证**（源码不在包内） |
| 纹理 skybox（Cubemap/六面） | 同上，走同一 pass | 需美术产图 + 采样带宽 + 24h 多套贴图切换；俯视下天空露出面积小，性价比最低 |

- 推荐落地：沿用 `Assets/SiliconToon/Shaders/SiliconToon_Sky.shader` 的 **SubShader Tags `RenderPipeline=UniversalPipeline`、`Queue/ RenderType=Background`**（`:23-25`）+ **单 Pass `LightMode=UniversalForward`、`ZWrite Off`、`ZTest LEqual`、`Cull Off`**（`:30-35`），`#include Core.hlsl`（`:44`）；穹顶网格随相机平移不旋转，方向用 `positionOS`（`:80-83`）。相机 clearFlags 用 Skybox 并把材质赋给 `RenderSettings.skybox`，或用 SolidColor + 背景几何体二选一（后者不依赖引擎 skybox renderer list，**待验证**哪种在本分支更稳）。
- 已发现两处需修（本轮未改）：① `:6-13` 注释声称 `SetGlobal*` 驱动 `_Si*`，但 `:46-54` 把它们放在 `UnityPerMaterial` CBUFFER，见 §①；② `:42` 开了 `multi_compile_fog` 且顶点算 `fogFactor`（`:84`），片元却没调用 `MixFog`（URP 实现 `ShaderVariablesFunctions.hlsl:415-422`），应二选一：加 `MixFog(col, i.fogFactor)` 或删 fog 变体。
- 太阳高度权重 `_SW_SunDir.w` 与天空的 `_SiStarStrength/_SiExposure` 应由同一 `t` 采样结果写入，避免天空与主光脱相。

## ④ 昼夜光照与阴影稳定性

- 配置结构沿用 `subsidiaries/cph4/tools/silicon-weather-spec.md:34-38`：`AtmosphereProfileSW : ScriptableObject` 内自研 `CurveProperty{mode=constant|curve|gradient}`；**标量/角度用 `AnimationCurve.Evaluate(t)`，颜色用 `Gradient.Evaluate(t)`**（均为 UnityEngine 内建类型，源码不在 URP 包内 → **待验证**）。t∈[0,1]，`alt = sin(2π(t-0.25)) * maxAlt`，dawn/dusk 用 `smoothstep` 带（spec `:38`）。
- 主光**唯一真源**是场景 Directional Light：`light.transform.rotation = Quaternion.Euler(alt, azimuth, 0)`、`light.color`、`light.intensity`。URP 每帧据此写 `_MainLightPosition/_MainLightColor`（`ForwardLights.cs:540-546`），shader 经 `GetMainLight()` 读取（`RealtimeLights.hlsl:100,111`，带阴影版 `:118-123`）。同一帧把 `dir/color/intensity` 镜像进 `_SW_SunDir/_SW_LightColor` 供天空与卡通 ramp 使用；禁止直接 `Shader.SetGlobalVector("_MainLightPosition", ...)`。
- 阴影：工程 asset `m_ShadowDistance:50`（`:91`）与 4 级级联（`:92-96` split/border），bias `:97-98`。包内 `UniversalRenderPipelineAsset.cs:674` 默认值也是 50，setter `:1867-1870` 只有 `Mathf.Max(0, value)`，Editor 抽屉 `UniversalRenderPipelineAssetUI.Drawers.cs:846` 同样只钳下限 → **「引擎钳制为 50」的上限在本包源码中未见，标待验证**（可能是团结引擎侧/旧项目已知事实）。工程上按「距离绝不超过 50、24h 内不逐帧动画 shadowDistance」处理。
- 稳定性建议（工程判断，需截图验收）：固定正交相机视锥与 split；太阳角连续变化但 `m_ShadowDepthBias/m_ShadowNormalBias` 不变；若观察到级联跳变，优先把 `m_ShadowCascadeCount` 降到 1–2 而非拉大 distance；夜间保留 `_SW_AmbientMin` 0.18–0.25 托底（spec `:41`），不动发光材质。

## ⑤ 性能与批处理

- 全局参数只在天空/光照决策完成后 **每帧 flush 一次**，且先与上一帧比较（t 量化后再写）；不要在每个物件的 `Update` 里 `SetFloat`。
- SRP Batcher 已开：`VoxelForgeURP.asset:106`，`UniversalRenderPipeline.cs:282` 写入 `GraphicsSettings.useScriptableRenderPipelineBatching`。`_SW_*` 在 CBUFFER 外，不参与 per-material 布局；`UnityPerMaterial` 内字段顺序/数量在各变体保持一致（`silicon-toon-urp-skeleton.md` §4，`URP/Shaders/LitInput.hlsl:L15-33`）。
- 天空只有一份材质：材质属性变更用 `Material.SetVector`，成本 O(1)；墙体/地面/角色禁止逐材质写入昼夜色，统一读全局。
- 雾同理：用 `_SW_FogColor/_SW_FogDensity` 全局，避免给每个 toon 材质写 `_FogColor`；内建雾变量 `unity_FogColor` 由引擎/管线管理（`UnityInput.hlsl:215`），不要抢写。

## ⑥ 团结 2022.3 HLSL 避坑（以本机无头编译为准）

- **`1.0f` 后缀不是错误**：`Assets/SiliconToon/README.md:15` 记录 COZY 22 shader 的 865 处 `1.0f` 在 62t19 实测不报错；`subsidiaries/cph4/tools/silicon-toon-urp-skeleton.md` §5 同结论。不预设该写法会失败，也不据此改代码。
- 实测会报 `unexpected token` 的是结构/保留字：`point` 是 HLSL 保留字、`select` 不存在、`[loop]` 被 D3D11 拒绝（改 `while`）——`Assets/VoxelForge/README.md:116-118`。
- `#include_with_pragmas` 只能放在 HLSLPROGRAM 内（`Lit.shader:L156-177`，见 skeleton §5）；`CBUFFER_START` 必须配对 `CBUFFER_END` 且内部不写 `#if`（`LitInput.hlsl:L15`）。
- 天空 shader 当前 `#pragma target 2.5`（`SiliconToon_Sky.shader:38`），官方 forward 用 2.0（`Lit.shader:L114`）；2.5 在本机是否全平台通过 **待验证**，验收仍以无头编译 `CS_ERRORS=0 / SHADER_ERRORS=0` + 四时刻截图为准（spec `:77-90`）。本轮未执行编译，不宣称编译通过。
