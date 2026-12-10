# 硅基世界自研卡通 Shader 设计规格 · SILICON-TOON v0.1

> 本次唯一写入文件；工程源码保持只读。
> 目标：团结 2022.3.62t19（`D:\Tuanjie\Editors\` 实测存在 2022.3.61t15 与 2022.3.62t19）+
> URP 14.2.0-t1。证据根：`URP = D:\FluxGroup\silicon-earth\engine\Library\PackageCache\com.unity.render-pipelines.universal@14.2.0-t1\`、`CORE = ...\com.unity.render-pipelines.core@14.2.0-t1\`、`MK = Assets\MK\MKToon\Shader\URP\`。

## 0. 硬约束（按用户两次校正落定）

1. **不参考、不迁移旧 `Assets\VoxelForge\Shaders\VoxelLit.shader`**：实测该文件存在，但 2217 个 `.mat` 中 0 个引用它；本规格不复用其任何结构或命名。
2. **一切"最新管线特性"以本机 URP 14.2.0-t1 源码为准**，每条带行号；不按 Unity 官方新版文档凭记忆列 API。
3. MK Toon 只作**参数语义/结构参考**，不复制其 HLSL；6 个 `.cs.bak` inspector 已禁用，`MK.Toon.*` 枚举定义不可依赖（源码内只剩 `[Enum(MK.Toon.Light)]` 等声明，见 `MK\Standard\StandardSimple.shader:44`）。
4. **测试素材固定用 `Assets\_External\Vendor\ThirdParty\POLYGON`（实测 48 套：AD-001…AD-048）**，不新造测试资产。
5. 实测迁移基线：`.mat` 共 **2217**（与口述 2453 不符，以磁盘为准），其中 URP/Lit **924**、MK Toon **0**；`Assets\Settings\VoxelForgeURP.asset`：MSAA=4(L28)、HDR+FP16(L26-27)、主光 2048 阴影(L47-48)、4 级级联(L92)、软阴影质量 2(L103)、SRP Batcher=1(L106)、LUT 64(L118)、每物体附加光 8(L50)。
6. 美术基准取自 `Assets\ART-DIRECTION.md`：固定正交俯视、12m 装配块/48m 域、无硬烘焙日光、发光独立、大轮廓优先、材质分区与接缝可见性为退件条件。

## 1. MK Toon 15 个 shader 参考基准（保留，不作实现来源）

`SubShader` 均为 3 档（SM4.5/3.5/2.5，例：`MK\Standard\StandardSimple.shader:163,161`），
通用 Pass = `ForwardBase`/`UniversalForwardOnly`/`ShadowCaster`/`Meta`/`DepthOnly`/`DepthNormals`/`DepthNormalsOnly`/`MotionVectors`/`Universal2D`；
`+Outline` 变体额外有 `Name "Outline" Tags { "LightMode" = "MKToonOutline" }`（`StandardSimpleOutline.shader:613`、`StandardPBSOutline.shader:682`、`StandardUnlitOutline.shader:346`）。
`StandardPBS.shader` 虽声明 `_OutlineSize`(L145) 却**无** Outline Pass——属性与 Pass 不一致，是自研时要避免的坑。

| Shader（`MK=` 下） | 用途 | 关键参数（源码行号） |
|---|---|---|
| `Standard\StandardSimple.shader:9` | 通用卡通（本轮最贴近） | `_LightBands`=4(L55)、`_DiffuseRamp`(L45)/`_SpecularRamp`(L48)/`_RimRamp`(L51)、`_Light`=1(L44)、`_Specular`=0(L124)、`_ReceiveShadows`=1(L123)、`_EnvironmentReflections`=1(L126) |
| `Standard\StandardSimpleOutline.shader:9` | 同上+描边 | 额外 `_Outline`=3(L142)、`_OutlineSize`=5(L148)、`_OutlineColor`(L150)、`_OutlineConstantSize`=0(L149)、`_OutlineFadeMin/Max`=0.25/2(L144-145) |
| `Standard\StandardSimpleRefraction.shader:9` | Simple+折射 | 额外 `_IndexOfRefraction`、`_RefractionDistortionMap` |
| `Standard\StandardPBS.shader:9` | PBR 卡通 | `_Workflow`(L20)、`_Metallic`(L36)、`_MetallicMap`(L37)、`_RoughnessMap`(L38)、`_Specular`=1(L163)、`_EnvironmentReflections`=2(L167)；无 Outline Pass |
| `Standard\StandardPBSOutline.shader:9` / `StandardPBSRefraction.shader:9` | PBS+描边 / +折射 | 描边属性同 SimpleOutline；Refraction 多 5 个折射属性 |
| `Standard\StandardUnlit.shader:9` / `Unlit+Outline:9` / `Unlit+Refraction:9` | 无光照/招牌/天空类 | 无 `_LightBands`/`_DiffuseRamp`/`_Specular`，仅 `_AlbedoMap`(L31 同类)、`_Contrast`/`_Hue`/`_Saturation`(L69-71) |
| `Particles\ParticlesSimple.shader:9` / `ParticlesPBS.shader:9` / `ParticlesUnlit.shader:9` | 粒子三档 | 比 Standard 多 `_Flipbook`、`_SoftFadeNear/FarDistance`、`_CameraFadeNear/FarDistance`、`_ColorBlend`；PBS 变体也声明 `_OutlineSize`(:141) 但无 Outline Pass |
| `Particles\…+Refraction.shader:9`（PBS/Simple/Unlit） | 粒子+折射 | 另加 `_RefractionDistortion` 系列 |

**属性映射参照（逐字核对，非猜测）**：`_BaseMap`→`_AlbedoMap`(StandardSimple:31)、`_BaseColor`→`_AlbedoColor`(:28)、`_BumpMap`→`_NormalMap`(:37)、`_BumpScale`→`_NormalMapIntensity`(:36)、`_EmissionMap`/`_EmissionColor`→同名(:39/:38)、`_Cutoff`→`_AlphaCutoff`(:30)、`_AlphaClip`→`_AlphaClipping`(:22)、`_Cull`→`_RenderFace`(:23)、`_ZWrite`→同名(:119)、`_MetallicGlossMap`→`_MetallicMap`(PBS:37)；两套都保留隐藏兼容别名 `_MainTex`(:153)/`_Color`(:154)。
**自研方案不做这层映射**：新 shader 直接采用 URP 属性名，924 个 URP/Lit 材质可原样 `shader=` 替换。

## 2. URP 14.2.0-t1 本机源码确认的可用框架

- 官方 `Shaders\Lit.shader`：`SubShader` Tags `"RenderType"="Opaque"`(L87)、`"RenderPipeline"="UniversalPipeline"`(L88)；Pass 顺序 `ForwardLit`(L100, `UniversalForward` L103)、`ShadowCaster`(L188/191)、`GBuffer`(L242)、`FacetGBuffer`(L327)、`GBufferSplat`(L389)、`VBuffer`(L500)、`MeshSelection`(L616)、`DepthOnly`(L774)、`DepthNormals`(L820)、`Meta`(L872)、`Universal2D`(L911)、`VGFacetGBuffer`(L947)。**Facet/VG/UNITY_TUANJIEGI(L310) 是团结分支特有**，不按上游文档推断。
- 前向宏（Lit L114-182，直接抄集合再裁剪）：`target 2.0`(L114)、`shader_feature_local` 材质开关(L124-137)、`multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN`(L141)、`_ADDITIONAL_LIGHTS_VERTEX/_ADDITIONAL_LIGHTS`(L142)、`_ADDITIONAL_LIGHT_SHADOWS`(L144)、`_REFLECTION_PROBE_BLENDING/_BOX_PROJECTION`(L145-146)、`_SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH`(L147)、`_SCREEN_SPACE_OCCLUSION`(L148)、`_DBUFFER_MRT1..3`(L149)、`_LIGHT_COOKIES`(L150)、`_LIGHT_LAYERS`(L151)、`_CLUSTERED_LIGHTING`(L152，注意不是 `_CLUSTERED_RENDERING`)、光照贴图 L163-171、`multi_compile_instancing`(L175)、`instancing_options renderinglayer`(L176)、`ENABLE_VS_SKINNING`(L179)。
- 携带关键字的 include 必须用 `#include_with_pragmas`：`APSKeywords.hlsl`(L156)、`CORE/ShaderLibrary/FoveatedRenderingKeywords.hlsl`(L157)、`ShaderLibrary/RenderingLayers.hlsl`(L158)、`ShaderLibrary/DOTS.hlsl`(L177)。
- SRP Batcher：`Shaders\UnlitInput.hlsl:6-11` 是最小模板——`CBUFFER_START(UnityPerMaterial)` 内含 `float4 _BaseMap_ST; half4 _BaseColor; half _Cutoff; half _Surface;`，贴图在 CBUFFER 外。`Shaders\LitInput.hlsl:13-33` 明确注释「Do not ifdef the properties here as SRP batcher can not handle different layouts」，并用 `UNITY_DEFINE_PROP`（`CORE\ShaderLibrary\Common.hlsl:400`）与 `UNITY_GDRP_NEXT_INDEX` 处理团结 GDRP 索引。
- 纹理/采样器声明：`ShaderLibrary\SurfaceInput.hlsl:9-16`（`TEXTURE2D(_BaseMap)`/`SAMPLER(sampler_BaseMap)`/`_BumpMap`/`_EmissionMap`），Lit 附属贴图在 `Shaders\LitInput.hlsl:161-168`。
- 光照 API：`ShaderLibrary\RealtimeLights.hlsl` 中 `GetMainLight()`(L97)、`GetMainLight(float4 shadowCoord)`(L118)、`GetMainLight(InputData, half4, AmbientOcclusionFactor)`(L138)、`GetAdditionalLight(uint,float3)`(L249)、`GetAdditionalLightsCount()`(L296)；阴影坐标 `ShaderLibrary\Shadows.hlsl:473 GetShadowCoord(VertexPositionInputs)`；`LitForwardPass.hlsl:98-100` 展示 `inputData.shadowCoord` 两种取值路径。屏幕常量宽度可用 `ShaderLibrary\Input.hlsl:92 _ScaledScreenParams`。
- **本机不存在的 include**（PackageCache 全盘搜索无结果）：`ShaderLibrary/Fog.hlsl`、`ShaderLibrary/ObjectMotionVectors.hlsl`、`ShaderLibrary/ProbeVolumeVariants.hlsl`；存在的是 `RenderingLayers.hlsl`、`MotionVectorsCommon.hlsl`、`CORE/.../FoveatedRenderingKeywords.hlsl`。自研 shader 禁止 include 这三个不存在的文件。
- 自定义 LightMode 可被原生 Renderer Feature 绘制：`Runtime\Passes\RenderObjectsPass.cs:86` 构造接受 `string[] shaderTags`，L106 逐个 `new ShaderTagId(passName)`；`Runtime\RendererFeatures\RenderObjects.cs:204-205` 把 `filter.PassNames` 传入。故 `SiToonOutline` 可用「Render Objects」Feature 的 Pass Names 配置驱动。

## 3. 文件组织（建议落地位置，本规格不创建）

```
Assets/SiliconToon/
  Shaders/  SiliconToon_Ground.shader / _Building.shader / _Character.shader
            / _Particle.shader / _Sky.shader
  ShaderLib/ SiToon_Input.hlsl        // CBUFFER + 贴图 + URP 属性别名（唯一权威）
             SiToon_Lighting.hlsl     // 分档/平滑阈值/ramp/附加光限流
             SiToon_Outline.hlsl      // 屏幕空间等宽描边
             SiToon_Projection.hlsl   // 世界坐标 12m 块投影（地表/建筑共用）
             SiToon_Debug.hlsl        // 单 keyword 调试视图
  Editor/   SiToonShaderGUI.cs / SiToonMaterialMigrator.cs / SiToonVariantReport.cs
  Tests/    EditMode：属性映射、变体预算、场景材质抽查
```

## 4. 主 shader 清单（5 支，共用 SiToon_Input.hlsl）

| Shader 名 | 服务范围 | 取舍 |
|---|---|---|
| `SiliconToon/Ground` | 街面/步道/地形/路沿 | 无描边、默认无法线贴图；世界坐标投影消 12m 块接缝；4 档；接收主光 4 级联软阴影 |
| `SiliconToon/Building` | 建筑/雨棚/搪瓷招牌 | 等宽描边 + 独立自发光槽；UV0 图集 + 可选细节法线；遮挡贴图 |
| `SiliconToon/Character` | 维修工等角色/道具 | 3 档 + 边缘光；描边宽度贴图；`ENABLE_VS_SKINNING`；不参与 GI 烘焙 |
| `SiliconToon/Particle` | 烟雾/雨滴/霓虹粒子 | 无 ShadowCaster/DepthNormals；Flipbook + 软/相机淡出；Alpha 混合 |
| `SiliconToon/Sky` | 背景穹顶（网格，非 skybox material） | 全无光照；`Queue=Background`、`ZWrite Off`、`Cull Off`；用 `UniversalForward` 由 DrawObjectsPass 绘制，避免依赖未核实的 Skybox tag |

## 5. Properties 表（`*` = 规格新增；其余均为 URP 14.2.0-t1 已核对属性名）

**Ground**（`_BaseMap` SurfaceInput:9；`_BaseColor`/`_Cutoff`/`_Surface` UnlitInput:6-11；`_BumpMap` SurfaceInput:13；`_OcclusionMap` LitInput:162）

| 属性 | 默认 | 用途 |
|---|---|---|
| `_BaseMap` / `_BaseColor` | white / (1,1,1,1) | 地表图集与色调，沿用 URP/Lit 原值 |
| `_BumpMap` / `_BumpScale` | bump / 1 | 默认关闭（`shader_feature_local _NORMALMAP`），仅近景开启 |
| `_OcclusionMap` / `_OcclusionStrength` | white / 1 | 路沿与墙脚接触暗部，替代烘焙日光 |
| `_EmissionMap` / `_EmissionColor` | black / (0,0,0,1) | 发光独立通道（`HDR`） |
| `_Cutoff` / `_AlphaClip` / `_Surface` / `_Blend` / `_Cull` / `_ZWrite` | 0.5/0/0/0/2/1 | 与 URP/Lit L11,48-56 同名同义，迁移零改值 |
| `_SiBands*` / `_SiRamp*` | 4 / `white` 1D LUT | 4 档色阶；ramp 槽做冷暖渐变，避免纯黑死阴影 |
| `_SiBandSoftness*` / `_SiShadowStrength*` | 0.08 / 0.75 | 档间仅 8% 过渡，阴影保留环境色 |
| `_SiWorldTile*` / `_SiSeamFade*` | 12 / 0.35 m | 世界坐标投影，跨 12m 块接缝不跳 |
| `_ReceiveShadows` | 1 | URP/Lit:60 同名，接入 4 级联软阴影 |

**Building**：在 Ground 之上增/改：`_SiOutlineWidth*`=0.9px、`_SiOutlineColor*`=(0.06,0.08,0.10,1)、`_SiOutlineConstantSize*`=1、`_SiWindowMask*`=`_EmissionMap.a` 复用、`_SiWindowIntensity*`=2.5（HDR）、`_SiBands*`=4、`_SiBandSoftness*`=0.05、`_SpecColor`/`_Smoothness`（URP/Lit:19/13，仅招牌高光）。

**Character**：`_BaseMap`/`_BaseColor`/`_BumpMap`/`_BumpScale`，`_SiBands*`=3、`_SiRamp*`、`_SiRimSize*`=1.2、`_SiRimColor*`=冷青、`_SiOutlineWidth*`=1.4px、`_SiOutlineMap*`（陶/石墨/光学分件宽度）、`_SiBandSoftness*`=0.1、`_ReceiveShadows`=1。

**Particle**：`_BaseMap`/`_BaseColor`/`_Cutoff`/`_Surface`/`_Blend`/`_SrcBlend`/`_DstBlend`（URP/Lit:52-55）、`_EmissionColor`；`_SiFlipbookRows*`=4、`_SiFlipbookSpeed*`=1、`_SiSoftFadeNear/Far*`=0/20、`_SiCameraFadeNear/Far*`=2/8、`_SiColorBlend*`=1。

**Sky**：`_SiSkyTop*`=(0.16,0.26,0.38)、`_SiSkyHorizon*`=(0.63,0.72,0.78)、`_SiGroundColor*`=(0.22,0.24,0.27)、`_SiSunDirection*`=(0.4,0.8,0.3)、`_SiSunColor*`=(1.0,0.88,0.72,1)、`_SiSunSize*`=0.02、`_SiExposure*`=1。

## 6. Pass 结构统一模板

所有 Lit 类 shader：`Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }`；
Pass 顺序 `ForwardLit(UniversalForward)` → `ShadowCaster` → `DepthOnly` → `DepthNormals` → `Meta` →（Building/Character 追加）`SiToonOutline`。
include 使用本机存在的 `CORE/ShaderLibrary/Core.hlsl`、`URP/ShaderLibrary/{Lighting,Shadows,SurfaceInput,Input,DOTS,RenderingLayers}.hlsl`、`CORE/ShaderLibrary/FoveatedRenderingKeywords.hlsl`；
`#pragma target 2.5`（对齐官方 `target 2.0` 的低成本基线，仅在 Debug 用 3.5）。
变体预算：材质开关一律 `shader_feature_local(_fragment)`；管线关键字按第 2 节裁剪——Ground/Building 保留 `LIGHTMAP_ON/DIRLIGHTMAP_COMBINED`，Character/Particle/Sky 去掉；Sky/Particle 不写 ShadowCaster/DepthNormals/Meta；目标 ≤ 每 shader 300 变体，用 `SiToonVariantReport` 无头统计。

## 7. 相对 MK Toon 的具体增强

1. **性能**：5 支 shader + 5 个共享 HLSL，替代 15 shader + 37 HLSL；砍掉 MK 的 hatching/sketch/iridescence/gooch/vertex-animation/dissolve 常驻关键字（这些 `shader_feature_local` 见 `StandardSimple.shader:198-220`），变体面数量级下降。
2. **批处理**：每个 shader 所有 Pass 共用**同一** `UnityPerMaterial` 布局（LitInput:13 的规则），MK Toon 的 3 档 SubShader + 每 Pass 独立 define（`StandardSimple.shader:161-163`）易破坏 SRP Batcher 合批。
3. **表现**：等宽屏幕描边（`_ScaledScreenParams`）在俯视角远近一致；MK `_OutlineSize`=5(L148) 是对象空间值，远小近粗。ramp 保持冷色底而不是纯黑，符合 ART-DIRECTION「发光吞轮廓/断缝为退件」。
4. **可控性**：属性名与 URP/Lit 一致 → 924 个材质零映射迁移；MK 需 `_BaseMap`→`_AlbedoMap` 等 10+ 项改写。
5. **管线契合**：显式覆盖 URP 14.2.0-t1 的 `_MAIN_LIGHT_SHADOWS_SCREEN`、4 档 `_SHADOWS_SOFT_*`、`_CLUSTERED_LIGHTING`、`ENABLE_VS_SKINNING`、GDRP 的 `UNITY_DEFINE_PROP`；不再依赖 `PackageRequirements` 分档（MK 用 `[7.0,11.99]`/`[12.0,99.99]`/`[17.0,99.99]` 等 gate，`StandardSimple.shader:174,343`，对 14.2.0-t1 是脆弱边界）。
6. **美术契约**：世界坐标 12m 投影直接对齐 ART-DIRECTION 的装配块规则；发光独立成 HDR 槽，便于夜晚同构图对照。

## 8. 团结 2022.3 HLSL 避坑

- **不要**include 本机缺失的 `Fog.hlsl`/`ObjectMotionVectors.hlsl`/`ProbeVolumeVariants.hlsl`；以第 2 节实测存在的路径为准。
- 携带关键字的 include 必须 `#include_with_pragmas`（Lit:156-158,177）；普通 `#include` 不声明关键字。
- `CBUFFER_START(UnityPerMaterial)` 内不得 `#if` 分支，且各 Pass 布局逐字一致；贴图/`sampler` 放 CBUFFER 外；用 `UNITY_DEFINE_PROP` 兼容 GDRP 索引。
- `1.0f` 这类字面量在本引擎实测可编译，**不作为风险项重复误判**。
- 关键字名以本机源码为准：`_CLUSTERED_LIGHTING`(Lit:152)、`_SHADOWS_SOFT_LOW/MEDIUM/HIGH`(Lit:147)；避免 MK 的 `_CLUSTERED_RENDERING` 写法。
- 自定义 `SiToonOutline` LightMode 必须在 URP Renderer 的「Render Objects」Pass Names 中登记（`RenderObjectsPass.cs:86,106`），否则不绘制。
- 不照抄官方 Lit 的 Facet/VG/GBufferSplat Pass（Lit:327-949）与 `UNITY_TUANJIEGI`(L310)：属于团结分支 GI 路线，本规格默认不走烘焙日光；需要时再单独评估。
- Meta Pass 必须包含 `_EmissionMap/_EmissionColor`，否则自发光不参与 GI；`_MainTex`/`_Color` 保留为隐藏别名以便第三方材质容错（URP/Lit:65-66 同样处理）。

## 9. 迁移与验证判据

**迁移脚本思路（只写迁移器代码，不手工改 2217 个 .mat）**：`SiToonMaterialMigrator` 先 `AssetDatabase.StartAssetEditing()`；白名单只取 `m_Shader` GUID = `933532a4fcc9baf4fa0491de14d08ed7`（URP/Lit，实测 meta）的 924 个 `.mat`；逐材质 `GetTexture/_BaseMap/_BumpMap/_EmissionMap/_OcclusionMap`、`GetColor/_BaseColor/_EmissionColor/_SpecColor`、`GetFloat/_Cutoff/_Smoothness/_Metallic/_BumpScale/_OcclusionStrength/_Surface/_Blend/_Cull/_ZWrite/_AlphaClip`，快照到 JSON；按用途（路径含 `Character`/`Ground`/`Building` 或 MeshRenderer 分组）选目标 shader；`shader = Shader.Find(...)` 后**回填同名属性**，禁止 `SetTexture("_AlbedoMap")` 之类猜测名；`EditorUtility.SetDirty`+`AssetDatabase.SaveAssets`；任一属性快照不一致即回滚该材质。第三方 1293 个 `.mat` 一律不动。

**无头编译判据**：用 `D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe -batchmode -force-d3d11 -quit -projectPath D:\FluxGroup\silicon-earth\engine -executeMethod SiToonCompileProbe.Run -logFile <log>`（`-force-d3d11` 而非 `-nographics`，依据 `subsidiaries\cph4\tools\run_voxel_pipeline.ps1:17-19` 的实测写法）。Probe 内 `AssetDatabase.Refresh(ForceSynchronousImport)`，逐个 `Shader.Find` 5 支并断言 `shader != null && shader.isSupported`，导出变体统计；日志必须 `Exiting batchmode successfully` 且**零** `Shader error in` / `failed to compile`；出现 include 找不到即判 FAIL。

**场景/材质抽查**：打开 `Assets\Scenes\FirstStreet.unity`、`StylizedTerrainShowcase.unity`，枚举 Renderer 统计 `sharedMaterial.shader.name`，断言 5 支目标 shader 均出现、无 `Hidden/InternalErrorShader`；抽样 30 个已迁移材质逐属性比对快照；Frame Debugger 检查 SRP Batcher 命中率、描边 Feature 只绘制一次、4 级联软阴影生效。

**POLYGON 测试方案（48 套）**：从 `Assets\_External\Vendor\ThirdParty\POLYGON` 选 AD-001（末日街景）、AD-006（科幻）、AD-015（自然）等，搭一块 12m×12m 混合块，固定同一正交机位做：白天/夜间两档、地表/建筑/角色各两种配色、12m 块相邻拼接；验收看接缝不跳、轮廓可读、发光不吞边、同材质同光照响应一致（对齐 ART-DIRECTION 验收条款）。再跑 `voxel_silhouette_iou.py` 比对轮廓 IoU，作为退件负控。
