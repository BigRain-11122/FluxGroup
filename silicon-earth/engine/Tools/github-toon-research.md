# 高星 URP 卡通 Shader 技术借鉴报告

调研日期 2026-12-08。方法：GitHub REST API + raw 源码逐行读取（只读网络），对照本地 `Assets/SiliconToon/Shaders/`（5 支 shader + `Includes/SiliconToonCore.hlsl`，164 行，含 `SiliconToonPBR`）。星数/许可为本次 API 实测，源码行号均为 raw 文件真实行号。

## 证据索引（下表记号 → 完整 raw URL）

| 记号 | URL |
|---|---|
| CL-Light | https://raw.githubusercontent.com/ColinLeung-NiloCat/UnityURPToonLitShaderExample/master/SimpleURPToonLitOutlineExample_LightingEquation.hlsl |
| CL-Shared | https://raw.githubusercontent.com/ColinLeung-NiloCat/UnityURPToonLitShaderExample/master/SimpleURPToonLitOutlineExample_Shared.hlsl |
| CL-Outline | https://raw.githubusercontent.com/ColinLeung-NiloCat/UnityURPToonLitShaderExample/master/NiloOutlineUtil.hlsl |
| CL-Shader | https://raw.githubusercontent.com/ColinLeung-NiloCat/UnityURPToonLitShaderExample/master/SimpleURPToonLitOutlineExample.shader |
| CM-Light | https://raw.githubusercontent.com/ChiliMilk/URP_Toon/master/Assets/ChiliMilkToonShader/Include/ToonLighting.hlsl |
| CM-Func | https://raw.githubusercontent.com/ChiliMilk/URP_Toon/master/Assets/ChiliMilkToonShader/Include/ToonFunction.hlsl |
| CM-Input | https://raw.githubusercontent.com/ChiliMilk/URP_Toon/master/Assets/ChiliMilkToonShader/Include/ToonInput.hlsl |
| CM-Outline | https://raw.githubusercontent.com/ChiliMilk/URP_Toon/master/Assets/ChiliMilkToonShader/Include/ToonOutlinePass.hlsl |
| CM-Shader | https://raw.githubusercontent.com/ChiliMilk/URP_Toon/master/Assets/ChiliMilkToonShader/Shader/Toon.shader |
| CM-README | https://raw.githubusercontent.com/ChiliMilk/URP_Toon/master/README.md |
| D-Utils | https://raw.githubusercontent.com/Delt06/urp-toon-shader/master/Packages/com.deltation.toon-shader/Assets/DELTation/ToonShader/Shaders/ToonShaderUtils.hlsl |
| D-Fwd | https://raw.githubusercontent.com/Delt06/urp-toon-shader/master/Packages/com.deltation.toon-shader/Assets/DELTation/ToonShader/Shaders/ToonShaderForwardPass.hlsl |
| D-Input | https://raw.githubusercontent.com/Delt06/urp-toon-shader/master/Packages/com.deltation.toon-shader/Assets/DELTation/ToonShader/Shaders/ToonShaderInput.hlsl |
| D-Outline | https://raw.githubusercontent.com/Delt06/urp-toon-shader/master/Packages/com.deltation.toon-shader/Assets/DELTation/ToonShader/Shaders/InvertedHullOutline.shader |
| D-Shader | https://raw.githubusercontent.com/Delt06/urp-toon-shader/master/Packages/com.deltation.toon-shader/Assets/DELTation/ToonShader/Shaders/ToonShader.shader |
| SG-Light | https://raw.githubusercontent.com/simplestargame/SimpleURPToonLitOutlineExample/main/Assets/SimplestarGame/SimpleURPToonLitOutlineExample/Resources/SimpleURPToonLitOutlineExample/SimpleURPToonLitOutlineExample_LightingEquation.hlsl |
| SG-Shared | https://raw.githubusercontent.com/simplestargame/SimpleURPToonLitOutlineExample/main/Assets/SimplestarGame/SimpleURPToonLitOutlineExample/Resources/SimpleURPToonLitOutlineExample/SimpleURPToonLitOutlineExample_Shared.hlsl |
| SG-Shader | https://raw.githubusercontent.com/simplestargame/SimpleURPToonLitOutlineExample/main/Assets/SimplestarGame/SimpleURPToonLitOutlineExample/Resources/SimpleURPToonLitOutlineExample/SimpleURPToonLitOutlineExample.shader |

## ① 四库速览

| 仓库 | ★ | 许可 | Unity / URP | 一句话核心 |
|---|---|---|---|---|
| ColinLeung-NiloCat/UnityURPToonLitShaderExample | 7895 | MIT | 教程=2022.3 LTS；完整版跨 2021.3/URP12 → Unity6/URP17（README 声明） | 把光照拆成 `ShadeGI`/`ShadeSingleLight`/`CompositeAllLightResults` 三段可替换函数，描边靠第二 pass + 法线外扩 + 正交/透视补偿。 |
| ChiliMilk/URP_Toon | 1356 | MIT | 2021.3.0f1c1（`ProjectSettings/ProjectVersion.txt`） | 三种阴影模式（DoubleShade / RampMap / SDF 脸影）+ 屏幕空间投影法线描边 + RenderFeature 重排 pass 恢复 SRP Batcher。 |
| Delt06/urp-toon-shader | 473 | MIT | 2021.3.0f1（同上） | UPM 包化的 toon 框架：ramp 贴图与数值 step 双模式、独立 inverted-hull 描边 shader、宏钩子定制 CBUFFER/光照。 |
| simplestargame/SimpleURPToonLitOutlineExample | 185 | MIT | 2021.3.0f1 或更高（README 明写） | 基于 ColinLeung 精简的 VRM 运行时 toon：object-space 法线外扩描边 + `shade`/`albedo` 双色 lerp，4 pass 共享一份 Shared.hlsl。 |
| stalomeow/StarRailNPRShader | 985 | **GPL-3.0** | — | 禁区：只可阅读思路，代码/文件不得复制进 MIT 工程。 |

## ② 可借鉴技术点（含行号）

### a) ramp 贴图 vs step 色阶

- Delt06 的 `get_ramp()` 三分支：`_RAMP_MAP` 时仅做 `(value+1)*0.5` 重映射（[D-Utils:129-145]）；`_RAMP_TRIPLE` 用两段 `smoothstep` 相加得到 3 段；默认单段 `smoothstep(ramp0, ramp0+smoothness, value)`。贴图采样用法：`SAMPLE_TEXTURE2D_LOD(_RampMap, sampler_RampMap, half2(brightness,0.5), 0)`（[D-Utils:179]），`get_ramp_color()` 再把 shadowTint 按 brightness lerp 后乘 ramp（[D-Utils:181-202]）。
- **关键**：Delt06 把阴影衰减直接并入 ramp 输入：`brightness = min(dot(N,L), dot(N,L)*main_light_attenuation)`（[D-Utils:147-151]），所以阴影区自然落到 ramp 暗段，无需单独乘黑。
- ChiliMilk：`SampleRampMap(H_Lambert)` 用 `sampler_LinearClamp` 固定 V 行 `_DiffuseRampV`（[CM-Input:195-199]）；`RampRadianceToon()` 把 ramp × lightAttenuation × 头发遮罩（[CM-Light:172-179]）；数值路径是 `DoubleShadowToon` 两段色（[CM-Light:154-156]）+ `StepFeatherToon`（[CM-Func:27-30]）。
- 抗锯齿阶梯有两套口径：`StepAntiAliasing(x,y)=saturate((x-y)/(fwidth(x-y)+HALF_MIN))`（[CM-Func:20-25]）；ColinLeung 用固定 `smoothstep(_CelShadeMidPoint±_CelShadeSoftness, NoL)`（[CL-Light:41]）。simplestargame 同源但把 `shadowAttenuation` 单列后乘（[SG-Light:36,44]）。
- **取舍**：ramp 贴图能让美术手绘渐变、角色皮肤/头发过渡更自然，代价是一次采样 + LUT/filter 管理；数值 step 零采样、跨平台稳、便于按对象调参数。城市远景批量场景选 step 正确，但高星库都保留 ramp 分支作为可选档位。

### b) 阴影接收怎么接 URP 主光

- 顶点算 `shadowCoord = GetShadowCoord(vertexPositionInputs)`（[D-Fwd:19,96]；[CL-Shared:144]），片元 `GetMainLight(shadowCoord)` 得到 `shadowAttenuation`（[SG-Shared:317]；[CL-Shared:339]）；ColinLeung 还演示手动 `TransformWorldToShadowCoord + MainLightRealtimeShadow` 注入（[CL-Shared:348-349]）。
- 最终衰减 = `shadowAttenuation * distanceAttenuation`（[D-Fwd:176]），再驱动 ramp（[D-Fwd:180-186]）或 `lerp(1, shadowAttenuation, _ReceiveShadowMappingAmount)` 后转 `_ShadowMapColor`（[CL-Light:50-52]）。
- 完整重载：`GetMainLight(inputData.shadowCoord, inputData.positionWS, shadowMask)`，并用 `#if defined(SHADOWS_SHADOWMASK) && defined(LIGHTMAP_ON)` 三分支兼容 shadowMask（[CM-Light:246-251,261]）。这在烘焙光照的城市里很关键。
- 防过曝：`max(indirectResult, mainLightResult + additionalLightSumResult)` 而非直接相加（[CL-Light:67-74]）。

### c) 描边算法：四库全部走 inverted hull（无 fwidth 描边）

| 仓库 | 算法 | 证据 |
|---|---|---|
| ColinLeung | Cull Front + WS 法线外扩；`GetOutlineCameraFovAndDistanceFixMultiplier` 透视按 VS 深度×FOV，正交按 `abs(unity_OrthoParams.y)*50` | [CL-Shader:394-397]、[CL-Shared:151-160]、[CL-Outline:22-50] |
| ChiliMilk | 屏幕空间法线投影：法线投到 clip 空间取 xy、aspect 校正、`positionCS.xy += 0.01*width*projectedNormal`，配 UV2 平滑法线 | [CM-Outline:24-39,49-55]、[CM-Func:7-12] |
| Delt06 | 独立 `DELTation/Inverted Hull Outline` shader；`CLIP_SPACE` 分支用 `TransformWorldToHClipDir` 保持屏幕等宽，另有 object-space 分支 | [D-Outline:16,49-64] |
| simplestargame | `positionOS + normalize(normalOS) * _OutlineWidth`，编译期 bool `isOutline` 注入同一份 Shared.hlsl | [SG-Shared:157-160,181-183]、[SG-Shader:150] |

**结论**：四个高星库没有一个用 `fwidth` 导数做轮廓线；屏幕空间方案是"法线投影到 clip 空间"而非导数法。我们 `SiliconToonCore.hlsl:54` 的 `SiliconToonEdge()` 是 fwidth 边缘检测，但当前 5 支 shader **均未调用**（仅定义），实际描边靠 Building/Character 的 `Outline` pass——这一点必须与高星实践对齐说明。

### d) SRP Batcher CBUFFER 布局

- 铁律：所有 pass 的 uniform 放进**同一个** `UnityPerMaterial` CBUFFER，否则 SRP batching 失效（[CL-Shared:72]、[SG-Shared:75]）；sampler 放 CBUFFER 外（[CL-Shared:75-79]）；非 per-material 的 `_LightDirection` 也放外面（[CL-Shared:127-129]）。ColinLeung 把 Outline 的 width/color/ZOffset 同列（[CL-Shared:118-123]）。
- Delt06 用宏统一布局，避免多 pass 手工同步：`#define TOON_SHADER_CBUFFER_START CBUFFER_START(UnityPerMaterial)` + `TOON_SHADER_CUSTOM_CBUFFER` / `TOON_SHADER_HOOK_INPUT_BUFFER` 注入点（[D-Input:7-23,45-47]）。ChiliMilk 同理把 toon/shadow/rim/outline 参数全塞一个 CBUFFER（[CM-Input:13-56]）。

### e) 如何避免多 SubShader / 多 pass 破坏合批

- 真正的杀手不是 SubShader 数量，而是默认渲染顺序 `Obj1.Pass1 → Obj1.Pass2 → Obj2.Pass1…` 打断 SRP Batcher；解决是用 RenderFeature 改成 `Obj1.Pass1 → Obj2.Pass1 → Obj1.Pass2 → Obj2.Pass2`（[CM-README「Multi Pass Batch」]）。
- 落地形态：ChiliMilk 把描边设为自定义 `LightMode="Outline"` 供 CustomForwardRenderer 使用（[CM-Shader:136,389]），并用两个 SubShader 分别承载不透明/透明变体而各自内部 pass 布局一致（[CM-Shader:102,355]）。ColinLeung 明说纯 shader 文件的 outline pass "NOT SRP-batching friendly"，必须配 C#（[CL-Shader:388-389]）。
- 我们的 `LightMode="SiToonOutline"` + Render Objects Feature 方向正确；但每支 shader 的 CBUFFER 字段是手工复制的，跨 pass 一致、跨 5 支不一致——建议按 d) 宏化。

## ③ 对"固定正交俯视卡通城市"的适用性

**适合**：数值 step + `fwidth` 抗锯齿（零采样、无 LUT 资产维护）；clip-space 等宽描边（[D-Outline:58-64]、[CM-Outline:24-39]）；ColinLeung 的正交描边补偿 `unity_OrthoParams.y*50`（[CL-Outline:40-50]）——这比我们现在的 `dist*0.0015` 更适合正交相机；单 CBUFFER + 自定义 LightMode；`GetMainLight(shadowCoord)` 主光阴影链；世界投影 UV（我们 `SiliconToonTriplanarUV`）；角色 rim/fresnel（[CM-Light:184-193]）。

**不适合（角色特化）**：SDF 脸影需对称脸 UV + ObjectSpace forward/left 脚本 + hair mask RenderFeature（[CM-Light:143-148]、[CM-Input:169-188]）；各向异性高光/specularShift（[CM-Light:77-108]）；UV2 平滑法线描边需模型 Read/Write 且按 `XXX_ol` 重命名导入（[CM-Func:7-12]、README）；`_IsFace` 面部豁免（[CL-Light:47]）；Delt06 皮毛 shader；ramp LUT 对大批量街景性价比低。

## ④ MIT 合规借鉴口径

四库许可原文：ColinLeung-NiloCat 2020（[LICENSE](https://raw.githubusercontent.com/ColinLeung-NiloCat/UnityURPToonLitShaderExample/master/LICENSE)）、ChiliMilk 2020（[LICENSE](https://raw.githubusercontent.com/ChiliMilk/URP_Toon/master/LICENSE)）、Vladislav Kantaev 2022（[LICENSE.md](https://raw.githubusercontent.com/Delt06/urp-toon-shader/master/LICENSE.md)）、simplestar-game 2022（[LICENSE](https://raw.githubusercontent.com/simplestargame/SimpleURPToonLitOutlineExample/main/LICENSE)）。MIT 允许复制/修改/商用，条件是**保留版权声明与许可全文**。

在本工程任一含借鉴算法的 `.hlsl`/`.shader` 头部保留如下模板：

```hlsl
// Portions of the lighting/outline technique are inspired by (MIT-licensed):
//   Copyright (c) 2020 ColinLeung-NiloCat — https://github.com/ColinLeung-NiloCat/UnityURPToonLitShaderExample
//   Copyright (c) 2020 ChiliMilk — https://github.com/ChiliMilk/URP_Toon
//   Copyright (c) 2022 Vladislav Kantaev — https://github.com/Delt06/urp-toon-shader
//   Copyright (c) 2022 simplestar-game — https://github.com/simplestargame/SimpleURPToonLitOutlineExample
// Licensed under the MIT License; see the full text in <本工程>/ThirdPartyLicenses/MIT-<repo>.txt.
// Adapted for SiliconToon (algorithm reimplemented, no verbatim source copy).
```

边界：①「学算法思路 + 自己实现 + 署名」——算法/思想不受版权保护，署名是工程礼貌且规避归属争议，最安全；②「直接复制代码/整文件改变量名」——允许，但必须原样保留上游 MIT 头、在 ThirdPartyLicenses 放全文、并在改动处标注 "modified"；③ GPL-3.0 的 StarRailNPRShader 只能读思路，任何代码/常量表/文件结构复制都会触发传染，禁止入库。

## ⑤ 我们缺失的 5 个关键点与落地建议

1. **阴影衰减未驱动色阶 + 无 ramp 可选档**：`SiliconToonCore.hlsl:32` 的 `SiliconToonStep` 只处理 NdotL，`SiliconToonLighting` 把 `mainLight.color`（含阴影衰减）整体乘上去；高星做法是 `brightness = min(dot(N,L), dot(N,L)*atten)` 再进 ramp（[D-Utils:147-151]）。建议在 Core 加 `SiliconToonStepAA(half atten)`（照 [CM-Func:20-25] 的 `saturate(v/(fwidth(v)+HALF_MIN))`），并在 Ground/Building/Character 的 Frag 里把 `mainLight.shadowAttenuation` 显式传入 `SiliconToonLighting`/`SiliconToonPBR`；再加 `#ifdef _SI_RAMP_MAP` 分支调用 `SiliconToonRampTexture()`（1D LOD 采样，照 [D-Utils:179]）。
2. **正交相机描边不等宽**：Building/Character 的 `OutlineVert`（Building L200-208 / Character L201-208）用 `dist*0.0015`，正交下 dist 变化无效。建议 Core 新增 `SiliconToonOutlineExpand(float3 posWS, half3 normalWS)`，内部照 [CL-Outline:22-50] 分流：`unity_OrthoParams.w != 0` 用 `abs(unity_OrthoParams.y)*50*0.00005`，否则用 `abs(positionVS.z)*FOV*0.00005`，两个 Outline pass 改为调用它。
3. **shadowMask / 烘焙 GI 不兼容 + `_RECEIVE_SHADOWS_OFF` 空声明**：Ground L70、Building L69、Character L67 声明了关键字却从未读取；主光只用两参 `GetMainLight(i.shadowCoord)`（Ground L168 / Building L142 / Character L144）。建议照 [CM-Light:246-251,261] 改三参重载并加 `#if defined(SHADOWS_SHADOWMASK) && defined(LIGHTMAP_ON)`，同时 `#ifdef _RECEIVE_SHADOWS_OFF` 时把 `mainLight.shadowAttenuation = 1`。
4. **缺 Meta pass**：Ground/Building/Character 只有 ForwardLit/Outline/ShadowCaster/DepthOnly；Delt06 有 `Name "Meta"` / `LightMode="Meta"`（[D-Shader:207-248]）。建议给 Ground/Building 补 Meta pass，否则 lightmap 烘焙与 GI 预览取不到正确 albedo/emission。
5. **CBUFFER 布局手工复制易漂移**：`SiliconToonCore.hlsl` 之外，5 支 shader + 每支 4 个 pass 各自重复整段 `UnityPerMaterial`（Ground L85/216/283 等）。建议新建 `Includes/SiliconToonInput.hlsl`，用 `#define SILICON_TOON_CBUFFER_START CBUFFER_START(UnityPerMaterial)` + `SILICON_TOON_CUSTOM_CBUFFER` 钩子（照 [D-Input:7-23]），5 支统一引用；Sky/Particle 的全局 uniform 保持 CBUFFER 外不变。

补充：`SiliconToonEdge` 已实现但 5 支 shader 均未调用——若要走"无额外 pass"路线，需明确它在正交俯视下的 `fwidth` 阈值标定；当前更稳妥的是沿用 inverted hull 并补上正交补偿。
