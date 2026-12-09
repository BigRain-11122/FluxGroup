# 团结 62t19 ShaderLab 编译坑（2026-12-09 · 跨项目复用）

> 实锚：SiTerrain 程序化地表 shader（SiliconToon/Terrain）从写出来到编译通过，连踩 3 个坑。
> 共同特征：**编辑器日志里没有具体错误文本**，只能靠二分与结构对齐定位。

## 一、四个硬坑

### 1. 重复 `[MainTexture]` 直接编译失败
- 错：`_ControlMap` 和 `_Layer0Map` 都写了 `[MainTexture]`。
- ShaderLab 只允许一个主纹理标记；第二个会编译失败且不给可读错误。
- 正法：主纹理只给最常用的那张（如控制图或 base map），其余不加。

### 2. `[Header(...)]` / `[MainTexture]` / `[HideInInspector] _Cull` 组合敏感
- 现象：同一套 HLSL 逻辑，加了这些装饰器就 hasError，去掉就通过。
- 实测：最终版用**最朴素 Properties**（无 Header、无 MainTexture、无 HideInInspector _Cull、
  无 `Cull[_Cull]` 引用、去掉 ShadowCaster pass）一次通过。
- 结论：团结 62t19 对 ShaderLab 装饰器组合的容错比 Unity 官方差；
  **优先用最朴素写法**，装饰器只在与官方模板完全一致时使用。

### 3. `ShaderUtil.GetShaderMessages` 返回空数组
- `ShaderUtil.ShaderHasError(shader)` = true，但 `GetShaderMessages()` 返回 **0 条**。
- 日志里只有 `[SIBATCH] SHADER ERROR <name>`，没有行号/原因。
- 正法（二分定位流程）：
  1. 把片元简化到最小（只采样 1-2 张图 + return）→ 若仍报错，问题在**结构**（Properties/CBUFFER/pass）
  2. 若通过 → 逐步加回 PBR/季节/雪湿调用，定位到具体调用
  3. 结构问题 → 去掉装饰器/减少 pass，逐个加回

### 4. 共享 HLSL 库引入新依赖会连坐所有 include 它的 pass
- 错：`SiliconToonCore.hlsl` 新增 `SampleSH()` 调用（来自 `Lighting.hlsl`），
  但 ShadowCaster/DepthOnly pass 只 include 了 Core.hlsl → **这些 pass 也报 SampleSH undeclared**
  （HLSL 会解析函数体，即使不调用）。
- 正法：在共享库顶部显式 `#include ".../Lighting.hlsl"`（有 include guard，重复无害）。
- 通用规则：**在共享 HLSL 库中引入新的外部函数前，先枚举所有 include 该库的 pass**，
  确认它们都满足新的 include 依赖。

## 二、配套排查经验

| 现象 | 判据/动作 |
|---|---|
| 删了 .cs 后报 CS2001 | csproj/Bee 缓存陈旧，重跑一次即愈（已知判例） |
| 只有 shader 名没有错误行 | 走 §3 二分流程；不要试图在日志里找 |
| 新 shader 首次 batchmode 报错 | 先确认不是"首次未导入"假红，重跑一次 |

## 三、程序化地表方案结论（同轮产出，供后续复用）

- 俯视角城市**不建议** Unity Terrain（网格开销 + 海拔干扰建筑 + 材质不卡通）。
- **自研网格 + 4 层 splat** 最优：轻量、可程序化、与自研色阶/季节/雪湿契约统一、复用现有 24 套 PBR。
- splat 生成规则（可直接复用）：坡度→岩石、噪声斑块→干土、其余→草地、稀疏→季节落叶；
  权重用 `pow(sharpness)` 锐化成卡通硬边。
- 生成物三件套：mesh(.asset) + splat(.png，**linear/无 mip/clamp**) + mat(.mat)。
- 遗留：建筑未吸附地形高度（需暴露 `SampleHeight(x,z)` 给摆放）。

## 四、文件锚点
- `Assets/SiliconToon/Shaders/SiliconToon_Terrain.shader`
- `Assets/Editor/SiTerrainGenerator.cs`
- `Assets/Art/StylizedTerrain/Generated/{SiTerrain_Mesh.asset, SiTerrain_Splat.png, SiTerrain_Mat.mat}`
- 台账 `Tools/closure-reports/TERRAIN-PROC-20261209.md`
