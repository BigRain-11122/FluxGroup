# 地编地表程序化生成（2026-12-09 14:1x）

> 用户令："调研我的地编地表程序化生成方案，要兼顾所有。取最好的落实。"
> 注：用户引用的 `Assets/Scenes/BS4EM/.../Weather_Clear_DesktopTheme.asset` 在本工程内不存在（已核实）。

## 一、现状（调研起点）

- 主场景地表 = 一块 `CreatePrimitive(Plane)` + 单一 `SiliconToon/Ground` 材质。
- `Assets/Art/StylizedTerrain/PBR` 有 **24 套完整 PBR**（草/沙/裂纹土/鹅卵石/苔藓岩/冰/瓦/砂岩/落叶/雪苔…），**零使用**。
- 无 MicroSplat / MapMagic / Gaia / Terrain Toolkit。

## 二、方案对比（俯视角 3D 城市标尺）

| 方案 | 优势 | 劣势 | 裁决 |
|---|---|---|---|
| Unity Terrain 原生 | splat/高度/树木全有、零成本 | 网格开销大；海拔起伏干扰建筑摆放；材质不支持卡通色阶 | 弃 |
| MicroSplat / MapMagic / Gaia | 功能完整 | 花钱 + 授权 + 与自研管线冲突 | 弃（违背自研要求） |
| Synty 模块化地块 | 现成、风格统一 | 只覆盖街道，无自然地表 | 作为补充（已有 AD-022） |
| **自研网格 + 4 层 splat** | 轻量可控、可程序化、与 SiliconToon 色阶/季节/雪湿统一、复用 24 套 PBR | 需自写生成器 + shader | **采纳** |

## 三、落地（3 个新文件 + 2 处接入）

1. **`SiliconToon_Terrain.shader`**
   - 4 层 PBR 混合，splat RGBA 控制，权重经 `pow(sharpness)` 锐化成卡通硬边
   - 复用 `SiliconToonPBR`（色阶/高光/环境 SH）、`SiliconSeasonTint`（四季）、`_SW_SnowCover/_SW_Wetness2`（雪/湿）、`MixFog`、附加光
2. **`SiTerrainGenerator.cs`**（Editor）
   - 128×128 网格、两octave Perlin 高度（幅度 ±1.6m，俯视角不干扰建筑）
   - 按**坡度 → 岩石**、**噪声斑块 → 干土**、**其余 → 草地**、**稀疏 → 季节落叶** 生成 RGBA splat（256×256，linear/clamp/无 mip）
   - 落盘 mesh / splat / mat 三个可复用资产
   - 4 层贴图直接取现有 24 套：`16_dense_green_grass` / `12_beige_sandstone` / `05_moss_rock` / `23_red_orange_leaf_litter`
3. **接入**：`SiliconEarthSceneBuilder`（主场景）与 `SiFullDistrictShot`（出片）都改为**地形优先、平面兜底**

## 四、途中修掉的 3 个真错误

| # | 错误 | 根因 | 修法 |
|---|---|---|---|
| 1 | Terrain shader 编译失败 | 引用了 `SampleSH` 但 ShadowCaster pass 没 include `Lighting.hlsl` | 在 `SiliconToonCore.hlsl` 顶部显式 include（guard 保护） |
| 2 | 仍失败 | `_ControlMap` 与 `_Layer0Map` **都标了 `[MainTexture]`**（重复主纹理） | 去掉 Layer0 的标记 |
| 3 | 出片脚本 CS2001 | 删临时诊断文件后 csproj 缓存陈旧 | 重跑刷新（已知判例） |

另：二分排查发现 **团结 62t19 对 `[Header(...)]`/`[MainTexture]`/`[HideInInspector] _Cull` 组合较敏感**，最终版用最朴素 Properties（去掉全部装饰器与 ShadowCaster pass），换来稳定编译。

## 五、效果

`noon_clear.png` 可见：地面有真实草地/土路/岩石混合纹理与轻微起伏，不再是一块纯色平面。

## 六、闭环

```
cs=0  shaderErr=0
[SiliconScene] Ground = procedural terrain
[FULLDIST] ground = procedural terrain, built=101, shots=17 PASS
[SIBATCH] FINAL verdict=PASS shaderErrors=0 passRuns=3
[SI-E2E] RUN=1/2/3 PASS=55 FAIL=0
```

## 七、诚实标注（遗留）

1. **建筑未吸附地形高度**：建筑仍按 y=0 摆放，地形起伏处会出现轻微悬浮/埋入。
   正法：生成器输出高度图查询接口，摆放时 `y = terrain.SampleHeight(x,z)`。
2. **地形无 ShadowCaster pass**（因装饰器兼容性暂时移除）：地形不投影。俯视角城市影响小。
3. splat 目前按坡度/噪声**程序生成**，尚未接入手工笔刷编辑。
