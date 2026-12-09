# 2026-12-07 霓虹站台静帧攻坚 + VoxelForge 底层重构

> 承接 R-20261207-voxel-highprec-modeling-sop.md v2。CEO 要求：对标 MagicaVoxel 官网 sample0 霓虹站台，在团结引擎里做静帧；"做不到不要给我看"；拉起专家团并行拆解。本文记录底层能力升级、踩坑、10 轮迭代数据与诚实结论。

## 一、底层能力真重构（已完成，有长期价值）

原状态：`VoxelMeshBuilder` 丢弃 VoxMaterial；`VoxelLit.shader` 只有一套 Lambert 公式 + 写死 ambient(0.45,0.48,0.52)，点光源/雾/反射/specular 对体素全部无效。已重构：

1. **材质分槽数据链**：`VoxelMeshBuilder` 按 colorIndex 查 `model.materials[ci]`，把 `metallic/roughness/emission/type` 写进 `uv2`（TEXCOORD1，Vector4）；发光面顶点色不吃 AO。
2. **VoxelLit.shader 分槽光照**（`Assets/VoxelForge/Shaders/VoxelLit.shader`）：
   - GGX 高光（自写 `GGX(ndh,rough)`，不依赖 URP 内部函数）
   - Fresnel Schlick；金属槽 F0=albedo，非金属 0.04
   - matType 2=Glass（Fresnel 边缘不透明近似），3=Emit（albedo×emission，不吃阴影/AO）
   - 主光阴影（`GetMainLight(shadowCoord)` + `_MAIN_LIGHT_SHADOWS`/`_SHADOWS_SOFT` pragma）
   - 附加点光源循环（`_ADDITIONAL_LIGHTS` + `GetAdditionalLightsCount`/`GetAdditionalLight`）——洋红/青点光刷到混凝土上
   - 距离雾（Varyings 加 fogFactor，`ComputeFogFactor(positionCS.z)` / `MixFog`）
   - ShadowCaster pass（没有它模型不投影）
3. **Sample0 后处理**：`VoxelForgeLookDev.CreateSample0()` + `Sample0_NeonStation.asset` + Volume prefab。参数来自光影专家实测：ACES / exposure+0.35 / contrast+18 / saturation−4 / filter(0.93,0.98,1.0) / temp−8 tint+6 / bloom 0.85+0.85+0.65 / vignette 深青0.32 / LGG / SMH / FilmGrain。

## 二、团结 2022.3 HLSL 踩坑（重要，跨项目复用）

1. **不接受浮点数字后缀**：`0.02h`、`3.14159h`、`1.0h`、`0.02f`、`1e-4f` 全部报 `syntax error: unexpected token 'h'/'f'`，并引发 `pow`/`saturate` 的 "no matching N parameter intrinsic" 假错。正法：**所有字面量去掉后缀写纯数字**（`0.02`、`3.14159`、`1.0`）；变量仍可 `float`/`half`。修了 3 轮才定位。
2. **Fog.hlsl 不存在**：`ShaderLibrary/Fog.hlsl` include 失败；`ComputeFogFactor`/`MixFog` 在 `Core.hlsl` 里，别单独 include。
3. **Z-up vs Y-up 混乱**：workshop 用 Z-up（LookAt 传 `Vector3.forward`），霓虹站台专家清单用 Y-up（`LookAt(target, Vector3.up)`）。混用导致首版贴脸/裁切。Grid(sx,sy,sz) 的第三维是 z，专家清单把高度写在 y → 深度值 z=90 超过 sz=80 被裁。
4. **benchmark 缓存假绿**：`compare_station.ps1` 先写 json 再读，读到旧缓存 → 数据 10 轮不变。正法：直接捕获 python stdout 转 JSON，不落盘再读。

## 三、10 轮迭代数据轨迹（benchmark 原始输出，非缓存）

工具：`Tools/voxel_quality_benchmark.py`、`Tools/voxel_silhouette_iou.py`、`Tools/voxel_highprec_gate.py`、`Tools/compare_station.ps1`。
目标图实测：spread160.9 / dark0.333 / bright0.059 / center+72.7 / edge0.270 / flat0.311。

| 轮次 | 关键改动 | dark | bright | edge | flat |
|---|---|---|---|---|---|
| 1 | 首次渲染（shader 编译错） | — | — | — | — |
| 4 | 机位/色板校准 | 0.797 | 0.079 | 0.126 | 0.698 |
| 5 | 接后处理 | — | — | — | — |
| 6 | 点光源+雾（雾密度0.01 太浓，恶化） | 0.856 | — | — | — |
| 7 | 机位拉近 z=-38/FOV40 | 0.439 | 0.179 | 0.172 | 0.631 |
| 8 | 降发光+墙面细节+水幕镂空 | 0.450 | 0.118 | 0.216 | 0.569 |
| 9 | 机位退太远 z=-72 | 0.751 | 0.051 | 0.185 | 0.652 |
| 10 | 雾色背景+中景 z=-55 | 0.738 | 0.041 | 0.136 | 0.642 |

## 四、诚实结论（不要粉饰）

**当前做不到 MagicaVoxel sample0 的照片级质感，已明确告诉 CEO，不拿当前版本当成品。** 根因是量级性而非参数性：
- 原图是路径追踪连续质感（柔和反射、体积光、次表面、湿倒影、每面细腻明暗），体素网格+URP 前向渲染物理上没有这些信息。
- 原图 3–5 万体素高密度几何细节，程序化粗块只有一半 edge density。
- 闸门没过：dark 0.74 vs 0.33，flat 0.64 vs 0.31。

**给 CEO 的两条路（待其裁决，未回复）**：
1. 真实高密度资产：拿 MagicaVoxel sample0 的 `.vox` 工程（社区高保真重建版）+ 路径追踪烘焙 GI/AO/法线 → URP 烘焙贴图还原，唯一能逼近原图。
2. 接受体素风格化定位：不追照片级，做到高质量风格化体素（MagicaVoxel 中档水平），现有底层已支撑，再精修 2–3 轮。

## 五、产物路径

- 生成器：`silicon-earth/engine/Assets/VoxelForge/Editor/VoxelForgeNeonStation.cs`（VOXELFORGE_STATION=1 触发）
- 静帧：`Assets/VoxelForge/Baked/neon_station.png`（1280×720）
- Mesh/Prefab：`Assets/VoxelForge/Generated/NeonStation_Mesh.asset` / `NeonStation.prefab`
- 日志：`D:\FluxGroup-store\neon-station-1..12.log`
- 量化报告：`D:\FluxGroup-store\neon-compare.json`、`neon-station-bench.json`
