# 硅基世界自研卡通 Shader · URP 代码骨架（14.2.0-t1）

> 只读调研产物。全部代码/拼写摘自本机包缓存，未改工程任何源码。
> 路径缩写：`URP` = `D:\FluxGroup\silicon-earth\engine\Library\PackageCache\com.unity.render-pipelines.universal@14.2.0-t1`；`CORE` = 同级 `com.unity.render-pipelines.core@14.2.0-t1`。`Lxx` 为该文件 1-based 行号（已逐条回查）。
> 版本实证：`URP/package.json` L5 `14.2.0-t1` / L6 `unity: 2022.3`，依赖 `core 14.2.0-t1`。

## 0. 本项目可用的 URP 最新特性 + 证据路径（以盘为准）

| 特性 | 盘上证据 | SiliconToon 用法 |
|---|---|---|
| Forward+ / Clustered | `URP/Runtime/UniversalRenderer.cs:L24` `ForwardPlus = 2`、L92 `isClusteredLighting`、L342 `forwardPlus=...`；`URP/ShaderLibrary/Clustering.hlsl:L6` `#if USE_CLUSTERED_LIGHTING`、L15 `ClusterIterator`；`Lit.shader:L152` `_CLUSTERED_LIGHTING` | 保留 `#pragma multi_compile _ _CLUSTERED_LIGHTING`，无需自己写灯光遍历 |
| RenderGraph | `URP/Runtime/UniversalRendererRenderGraph.cs:L234` `OnRecordRenderGraph(...)`；`UniversalRenderer.cs:L607` `CleanupRenderGraphResources()` | 自定义 Renderer Feature 走 RenderGraph |
| Renderer Feature | `URP/Runtime/ScriptableRendererFeature.cs:L59` `AddRenderPasses(ScriptableRenderer, ref RenderingData)`；`Runtime/RendererFeatures/DecalRendererFeature.cs` | 描边/面投影后处理可挂 Feature |
| SRP Batcher | `URP/Shaders/LitInput.hlsl:L16-33` `CBUFFER_START(UnityPerMaterial)`；`UniversalRenderPipeline.cs:L282` `GraphicsSettings.useScriptableRenderPipelineBatching = asset.useSRPBatcher`；`UniversalRenderPipelineAsset.cs:L699` 默认 `true` | 见 §4 |
| GPU Instancing / DOTS | `URP/Shaders/Lit.shader:L175-177` `multi_compile_instancing` + `instancing_options renderinglayer` + `DOTS.hlsl`；`URP/ShaderLibrary/DOTS.hlsl` | 顶点色参数需做 DOTS 镜像（§4） |
| Decal / DBuffer | `URP/ShaderLibrary/DBuffer.hlsl`、`URP/ShaderLibrary/DecalInput.hlsl`、`Runtime/RendererFeatures/DecalRendererFeature.cs`、`Shaders/Utils/DecalBufferEmit.shader` | Forward 里 `ApplyDecalToSurfaceData`（`LitForwardPass.hlsl:L266`） |
| SH / APV（自适应探针） | `URP/ShaderLibrary/Lighting.hlsl:L20` `SampleSHVertex`；`LitForwardPass.hlsl:L113-127` `USE_PROBE_SYSTEM` / `EVALUATE_SH_VERTEX`；`CORE/Runtime/Lighting/AdaptiveProbeSystem/Shaders/APSKeywords.hlsl`（实测存在）；`Lit.shader:L156` | 卡通环境和光走 `SampleSHVertex` / `SAMPLE_GI`，保留 APS 关键字 |
| Foveated / RenderingLayers | `CORE/ShaderLibrary/FoveatedRenderingKeywords.hlsl`（存在）；`Lit.shader:L157-158` | 原样 include_with_pragmas |
| TuanjieGI / GPUDriven | `Lit.shader:L310` `UNITY_TUANJIEGI`；`URP/ShaderLibrary/UnityInputGDRP.hlsl:L67-69` `UNITY_GDRP_NEXT_INDEX` / `UNITY_DEFINE_PROP` | **仅 GBuffer/VG pass 用**；手写 Surface shader 不用 GDRP 宏 |

## 1. ForwardLit Pass 完整结构

SubShader Tags（`Lit.shader:L84-91`）：`"RenderType"="Opaque"`、`"RenderPipeline"="UniversalPipeline"`、`"UniversalMaterialType"="Lit"`、`"IgnoreProjector"="True"`、`LOD 300`。

Pass 头与渲染状态（`Lit.shader:L100-113`）：
```hlsl
Name "ForwardLit"
Tags { "LightMode" = "UniversalForward" }
Blend[_SrcBlend][_DstBlend], [_SrcBlendAlpha][_DstBlendAlpha]
ZWrite[_ZWrite]
Cull[_Cull]
AlphaToMask[_AlphaToMask]
HLSLPROGRAM
#pragma target 2.0
#pragma vertex LitPassVertex
#pragma fragment LitPassFragment
```

CBUFFER 属性布局（`LitInput.hlsl:L15-33`，注意 L15 注释「Do not ifdef the properties here」）：
```hlsl
CBUFFER_START(UnityPerMaterial)
UNITY_DEFINE_PROP(float4, _BaseMap_ST, 0)          // L17
UNITY_DEFINE_PROP(float4, _DetailAlbedoMap_ST, UNITY_GDRP_NEXT_INDEX(_BaseMap_ST))
UNITY_DEFINE_PROP(half4, _BaseColor, ...)
UNITY_DEFINE_PROP(half4, _SpecColor, ...) ... UNITY_DEFINE_PROP(half, _Surface, ...)
CBUFFER_END                                       // L33
```
> 上为 GPUDriven 版写法。手写 toon 用 `UnlitInput.hlsl:L6-11` 的标准写法即可：`CBUFFER_START(UnityPerMaterial) float4 _BaseMap_ST; half4 _BaseColor; half _Cutoff; half _Surface; CBUFFER_END`（已在本包编译通过）。

核心 include 清单：`Lit.shader:L181-182` → `Shaders/LitInput.hlsl`（内含 `Core.hlsl`、`core/ShaderLibrary/CommonMaterial.hlsl`、`ShaderLibrary/SurfaceInput.hlsl`、`...ParallaxMapping.hlsl`、`ShaderLibrary/DBuffer.hlsl`，见 `LitInput.hlsl:L4-8`）与 `Shaders/LitForwardPass.hlsl`（内含 `ShaderLibrary/Lighting.hlsl`，`LitForwardPass.hlsl:L4`）。

函数签名：`struct Attributes`（`LitForwardPass.hlsl:L20-29`）、`struct Varyings`（L31-67）；`Varyings LitPassVertex(Attributes input)`（L153）；`void LitPassFragment(Varyings input, out half4 outColor : SV_Target0, [#ifdef _WRITE_RENDERING_LAYERS] out float4 ... : SV_Target1)`（L233-238）。Frag 主线：`InitializeStandardLitSurfaceData`(L255) → `InitializeInputData`(L262) → `ApplyDecalToSurfaceData`(L266) → `UniversalFragmentPBR`(L269) → `MixFog`(L270) → `OutputAlpha`(L271)。

## 2. 四个最小可编译 Pass 模板（摘自官方源码）

公共状态+pragma 逐字取自 `Lit.shader`；HLSL 函数签名取自对应 `.hlsl`。

**ShadowCaster**（`Lit.shader:L188-224`）：`ZWrite On / ZTest LEqual / ColorMask 0 / Cull[_Cull]`；`#pragma target 2.0`（L202）、`#pragma vertex ShadowPassVertex`、`#pragma fragment ShadowPassFragment`、`#pragma shader_feature_local _ALPHATEST_ON`、`#pragma multi_compile_fragment _ LOD_FADE_CROSSFADE`、`#pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW`、`multi_compile_instancing` + DOTS；include `LitInput.hlsl` + `Shaders/ShadowCasterPass.hlsl`。函数：`float4 GetShadowPositionHClip(Attributes)`(`ShadowCasterPass.hlsl:L33`，内部 `ApplyShadowBias` + `UNITY_REVERSED_Z` clamp)、`Varyings ShadowPassVertex(Attributes)`(L55)、`half4 ShadowPassFragment(Varyings):SV_TARGET`(L69，返回 0)。

**DepthOnly**（`Lit.shader:L774-800`）：`ZWrite On / ColorMask R / Cull[_Cull]`；`#pragma target 2.0`(L787)；`DepthOnlyVertex`/`DepthOnlyFragment`，`_ALPHATEST_ON`、`LOD_FADE_CROSSFADE`、instancing；include `LitInput.hlsl` + `Shaders/DepthOnlyPass.hlsl`。函数见 `DepthOnlyPass.hlsl:L26/L40`，Frag 返回 `input.positionCS.z`。

**DepthNormals**（`Lit.shader:L820-855`）：`ZWrite On / Cull[_Cull]`；`#pragma target 2.0`(L832)；`DepthNormalsVertex`/`DepthNormalsFragment`；`_NORMALMAP`、`_PARALLAXMAP`、`_ALPHATEST_ON`、`LOD_FADE_CROSSFADE`、`_WRITE_RENDERING_LAYERS`；include `LitInput.hlsl` + `Shaders/LitDepthNormalsPass.hlsl`。函数见 `LitDepthNormalsPass.hlsl:L58/L92`，支持 `_GBUFFER_NORMALS_OCT` 八面体打包。

**Meta**（`Lit.shader:L872-897`）：`Cull Off`；`#pragma target 2.0`(L883)、`#pragma vertex UniversalVertexMeta`(L887)、`#pragma fragment UniversalFragmentMetaLit`(L888)、`#pragma shader_feature EDITOR_VISUALIZATION`；include `LitInput.hlsl` + `Shaders/LitMetaPass.hlsl`。`UniversalFragmentMetaLit` 在 `LitMetaPass.hlsl:L6` 调 `InitializeStandardLitSurfaceData` → `InitializeBRDFData` → `UniversalFragmentMeta`；通用于 `ShaderLibrary/UniversalMetaPass.hlsl:L26/L37`（`Attributes` L6），底层 `ShaderLibrary/MetaInput.hlsl:L5-8`。Unlit 版 frag 名为 `UniversalFragmentMetaUnlit`(`Unlit.shader:L245`)。

## 3. multi_compile / shader_feature 变体清单（准确拼写）

摘自 `Lit.shader:L121-179`（ForwardLit）：
```hlsl
#pragma shader_feature_local _NORMALMAP
#pragma shader_feature_local _PARALLAXMAP
#pragma shader_feature_local _RECEIVE_SHADOWS_OFF
#pragma shader_feature_local _ _DETAIL_MULX2 _DETAIL_SCALED
#pragma shader_feature_local_fragment _SURFACE_TYPE_TRANSPARENT
#pragma shader_feature_local_fragment _ALPHATEST_ON
#pragma shader_feature_local_fragment _ _ALPHAPREMULTIPLY_ON _ALPHAMODULATE_ON
#pragma shader_feature_local_fragment _EMISSION / _METALLICSPECGLOSSMAP / _OCCLUSIONMAP
#pragma shader_feature_local_fragment _SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A
#pragma shader_feature_local_fragment _SPECULARHIGHLIGHTS_OFF / _ENVIRONMENTREFLECTIONS_OFF / _SPECULAR_SETUP
#pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
#pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
#pragma multi_compile _ EVALUATE_SH_MIXED EVALUATE_SH_VERTEX
#pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
#pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
#pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION / _DBUFFER_MRT1 _DBUFFER_MRT2 _DBUFFER_MRT3 / _LIGHT_COOKIES
#pragma multi_compile _ _LIGHT_LAYERS / _CLUSTERED_LIGHTING
#pragma multi_compile _ LIGHTMAP_SHADOW_MIXING / SHADOWS_SHADOWMASK / DIRLIGHTMAP_COMBINED / LIGHTMAP_ON / DYNAMICLIGHTMAP_ON / USE_LIGHTMAP_SINGLE
#pragma multi_compile_fragment _ LOD_FADE_CROSSFADE / DEBUG_DISPLAY
#pragma multi_compile_fog                 // L169 → FOG_LINEAR / FOG_EXP / FOG_EXP2；片元雾 _FOG_FRAGMENT 见 ShaderVariablesFunctions.hlsl:L356
#pragma multi_compile_instancing         // L175
#pragma instancing_options renderinglayer // L176
#pragma multi_compile_vertex _ ENABLE_VS_SKINNING // L179
#include_with_pragmas "Packages/com.unity.render-pipelines.core/Runtime/Lighting/AdaptiveProbeSystem/Shaders/APSKeywords.hlsl"   // L156
#include_with_pragmas "Packages/com.unity.render-pipelines.core/ShaderLibrary/FoveatedRenderingKeywords.hlsl"                   // L157
#include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/RenderingLayers.hlsl"                        // L158
#include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DOTS.hlsl"                                   // L177
```
> 最小 toon 只需保留：`_ALPHATEST_ON`、`_MAIN_LIGHT_SHADOWS*`、`_ADDITIONAL_LIGHTS*`、`_SHADOWS_SOFT*`、`multi_compile_fog`、`multi_compile_instancing`、`DOTS.hlsl`；其余按美术需求加。

## 4. SRP Batcher 兼容要点

1. CBUFFER 名字必须精确为 `UnityPerMaterial`（`LitInput.hlsl:L16`、`UnlitInput.hlsl:L6`）；每个材质属性一个字段，布局在所有变体中保持一致。
2. **不能**在 CBUFFER 内用 `#if/#ifdef` 切属性——`LitInput.hlsl:L15` 明文注释「SRP batcher can not handle different layouts」。关键字只影响*用法*，不影响*声明*。
3. **不放进 CBUFFER**：纹理/sampler（`TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);` 在 `LitInput.hlsl:L161+` / `SurfaceInput.hlsl`，必须在外面）、引擎全局（`_MainLightPosition` 等在 `UnityInput.hlsl`）、`CBUFFER_START(UnityPerDraw)` 的内容。
4. 若启用 DOTS instancing，需要在 `UnityPerMaterial` 之外镜像 `UNITY_DOTS_INSTANCING_START(MaterialPropertyMetadata)` + 静态缓存（`LitInput.hlsl:L40-107`），否则 CPU 侧偏移随变体变化。
5. 每个 Pass 都要带 `#pragma multi_compile_instancing` + `DOTS.hlsl`（`Lit.shader:L175-177`），Shadow/Depth/Meta 同样。
6. 验证：`UniversalRenderPipelineAsset.cs:L699` 默认 `m_UseSRPBatcher = true`；`UniversalRenderPipeline.cs:L282` 写入 `GraphicsSettings.useScriptableRenderPipelineBatching`。

## 5. URP 14.2 include 路径 + 团结 2022.3 HLSL 坑

- 路径必须写全 `Packages/com.unity.render-pipelines.universal/...`（`Lit.shader:L181-182`），core 侧写 `Packages/com.unity.render-pipelines.core/...`（`Lit.shader:L156-157`）；相对 include 仅用于同目录 pass 文件。`#include_with_pragmas` **只能出现在 HLSLPROGRAM 块内**（`Lit.shader:L156-177`），放到 HLSL 文件或 ShaderLab 顶层会解析失败。
- `#pragma target 2.0` 用于 Forward/Shadow/Depth/Meta（`Lit.shader:L114,202,787,832,883`）；`#pragma target 4.5` + `#pragma exclude_renderers gles3 glcore` 只用于 GBuffer 类 pass（`Lit.shader:L255-259`）。自研卡通 forward 用 2.0 即可。
- **`1.0f` 后缀不是错误，别再按这个误判改**：`engine/subsidiaries/cph4/tools/cozy_decision.md:L10` 当时标注「需实测确认」；`engine/Assets/SiliconToon/README.md:L15` 已记录结论——COZY 22 shader 的 865 处 `1.0f` 在团结 2022.3.62t19 实测不报错。官方源码也大量使用 `1.0`（如 `LitForwardPass.hlsl`），两种写法均可用，**以本机无头编译为准**。
- 真正会报 `unexpected token` 的是**结构/保留字**，实测已修清单见 `engine/Assets/VoxelForge/README.md:L114-118`：① `point` 是 HLSL 保留字（结构体字段改名 `hitPoint`）；② WGSL 的 `select` 在 HLSL 不存在（改三元）；③ D3D11 不接受 `[loop]`（改 `while`）；④ 动态分量作左值 `cell[axis] += ...`（改整向量整体更新）。Surface shader 侧对应：HLSL 必须包在 `HLSLPROGRAM/ENDHLSL` 内；`CBUFFER_START` 必须配对 `CBUFFER_END`；`struct` 语义（`: POSITION`/`: TEXCOORD0`）不可写成 C# 风格。

## 6. 卡通光照 fragment 骨架（可直接贴进 URP Forward）

> 下列为**自研胶水**；调用的 API 全部来自官方源码：`Core.hlsl`/`Lighting.hlsl:L4-9,27`/`RealtimeLights.hlsl:L97,118`/`ShaderVariablesFunctions.hlsl:L356,360`/`SurfaceInput.hlsl`/`UnlitInput.hlsl:L6-11`。

```hlsl
// pragma: target 2.0; vertex ToonPassVertex; fragment ToonPassFragment;
// shader_feature_local_fragment _ALPHATEST_ON; multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
// multi_compile_fragment _ _SHADOWS_SOFT; multi_compile_fog; multi_compile_instancing
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
TEXTURE2D(_RampMap); SAMPLER(sampler_RampMap);   // 建议 Clamp 采样
CBUFFER_START(UnityPerMaterial)
    float4 _BaseMap_ST; half4 _BaseColor; half _Cutoff; half _Surface;
    half _ToonSteps; half _RampOffset;           // 自研：色阶数 / ramp 偏移
CBUFFER_END

struct Attributes { float4 positionOS:POSITION; float3 normalOS:NORMAL;
                    float2 texcoord:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
struct Varyings { float4 positionCS:SV_POSITION; float2 uv:TEXCOORD0;
                  float3 normalWS:TEXCOORD1; float3 positionWS:TEXCOORD2;
                  half fogFactor:TEXCOORD3; UNITY_VERTEX_INPUT_INSTANCE_ID; UNITY_VERTEX_OUTPUT_STEREO };

Varyings ToonPassVertex(Attributes input)
{
    Varyings o = (Varyings)0;
    UNITY_SETUP_INSTANCE_ID(input); UNITY_TRANSFER_INSTANCE_ID(input, o);
    UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    VertexPositionInputs p = GetVertexPositionInputs(input.positionOS.xyz);
    o.positionWS = p.positionWS; o.positionCS = p.positionCS;
    o.normalWS = GetVertexNormalInputs(input.normalOS).normalWS;
    o.uv = TRANSFORM_TEX(input.texcoord, _BaseMap);
    #if !defined(_FOG_FRAGMENT)
        o.fogFactor = ComputeFogFactor(p.positionCS.z);
    #endif
    return o;
}

half4 ToonPassFragment(Varyings input) : SV_Target
{
    UNITY_SETUP_INSTANCE_ID(input); UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
    half4 tex = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, input.uv);
    Alpha(tex.a, _BaseColor, _Cutoff);                       // alpha clip（DepthOnlyPass.hlsl:L45 同款）
    InputData id = (InputData)0;
    id.positionWS = input.positionWS;
    id.normalWS = NormalizeNormalPerPixel(input.normalWS);
    id.shadowCoord = TransformWorldToShadowCoord(input.positionWS);
    id.fogCoord = InitializeInputDataFog(float4(input.positionWS, 1.0), input.fogFactor);
    Light l = GetMainLight(id.shadowCoord);                  // RealtimeLights.hlsl:L118（含阴影衰减）
    half ndl = dot(id.normalWS, l.direction) * 0.5 + 0.5;    // →[0,1]
    half band = floor(saturate(ndl) * _ToonSteps) / max(_ToonSteps - 1, 1); // step 色阶
    half3 ramp = SAMPLE_TEXTURE2D(_RampMap, sampler_RampMap,
                     float2(saturate(band + _RampOffset), 0.5)).rgb;       // ramp 采样
    half3 diffuse = l.color * ramp * l.shadowAttenuation;    // 主光 diffuse（Lambert 替代见 Lighting.hlsl:L27）
    half3 ambient = SampleSHVertex(id.normalWS);             // Lighting.hlsl:L20 / GlobalIllumination.hlsl
    half3 color = tex.rgb * _BaseColor.rgb * (diffuse + ambient);
    color = MixFog(color, id.fogCoord);                      // LitForwardPass.hlsl:L270
    return half4(color, OutputAlpha(tex.a * _BaseColor.a, IsSurfaceTypeTransparent(_Surface)));
}
```
> 需额外灯光时按 `LitForwardPass.hlsl:L72-150` 的 `InitializeInputData`（及 L153-230 顶点侧）补齐 `InputData`，再叠加 `GetAdditionalLightsCount()` 循环；描边另做背面外扩 pass，不在此骨架内。

## 7. 分支化性能优化清单（每支只留自身必需项）

| 分支 | 保留 Pass | 砍掉 | include / 变体裁剪 |
|---|---|---|---|
| 地表 | ForwardLit + ShadowCaster + DepthOnly（+DepthNormals 仅在需 SSAO 时） | Meta / GBuffer / Universal2D / 全部 VG* | 自写精简 Input：只 `Core.hlsl`+`SurfaceInput.hlsl`+`Lighting.hlsl`；砍 parallax/detail/spec/metallic 与 `LIGHTMAP_*` |
| 建筑 | ForwardLit + ShadowCaster + DepthOnly + DepthNormals | 同上 | 保留 `_ALPHATEST_ON`（窗/栏杆）；砍 `_NORMALMAP`/`_EMISSION`/`_DETAIL` |
| 角色 | ForwardLit + ShadowCaster + DepthOnly + DepthNormals | Meta / GBuffer / VG* | 保留 `_NORMALMAP` 与 `_ADDITIONAL_LIGHTS_VERTEX`；砍 parallax/spec |
| 粒子 | 仅 ForwardLit（或照 `Unlit.shader:L50` 的 Unlit pass） | ShadowCaster / DepthOnly / DepthNormals / Meta | 只 Core + 精简 Input；砍阴影与附加光；保留 instancing + fog + `_ALPHAMODULATE_ON` |
| 天空 | 仅 Background pass（`ZWrite Off / Cull Off`） | 全部光照/阴影/深度/Meta | 只 `Core.hlsl`；无任何 multi_compile（除 instancing） |

**变体估算**：变体数 ≈ 2^(本地 feature 数) × 各 multi_compile 可选项之积。官方 ForwardLit 约 阴影4×附加光3×软阴影5×雾4×feature≈2^10 → 十万量级；精简 toon 目标 阴影4×附加光2×雾4×软阴影2×feature 2 = 256。
**削减手法**：材质开关一律 `shader_feature_local`（官方做法 `Lit.shader:L121-138`，未用即剥离）；只有管线全局开关用 `multi_compile`（阴影/雾/附加光）；`#pragma skip_variants _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH DEBUG_DISPLAY LOD_FADE_CROSSFADE`（Unity 编译器指令，本包未用，需实测）；禁用 `_ _DETAIL_MULX2 _DETAIL_SCALED` 三态。
**Batcher**：SRP Batcher 按 shader variant 分桶 → 同用途多种材质必须共用同一支 shader（靠属性值区分，不得改 CBUFFER 字段顺序）；`shader_feature_local` 只改用法不改声明，故安全（`LitInput.hlsl:L15`）；每支内部所有变体 CBUFFER 布局一致，跨支无法合批。
**俯视正交专项**：固定相机 → 砍 `DEBUG_DISPLAY`/`_SCREEN_SPACE_OCCLUSION`/`_LIGHT_COOKIES`/`_ADDITIONAL_LIGHT_SHADOWS`/reflection probe/全部 `LIGHTMAP_*`；`_MAIN_LIGHT_SHADOWS_CASCADE` 在固定范围可退化为普通 `_MAIN_LIGHT_SHADOWS`；雾在 vertex 算（`ComputeFogFactor`，`LitForwardPass.hlsl:L172`）而非 `_FOG_FRAGMENT`（`ShaderVariablesFunctions.hlsl:L356`）；主光方向固定时 NdotL/ramp 坐标放 vertex，fragment 只做 1 次 ramp 采样；顶点色传材质 id（`Attributes` 加 `:COLOR`）避免 fragment 分支；`VertexLighting` 官方已在顶点阶段提供（`LitForwardPass.hlsl:L168`）。
