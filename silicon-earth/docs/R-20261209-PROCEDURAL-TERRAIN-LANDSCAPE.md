# 程序化地形生产：GitHub 轮子尽职调查与落地裁决（R-2026-12-09）

> 目的：把"程序化地形生产"当成一条完整产线研究透——哪些环节已有成熟轮子、哪些必须自研、
> 哪些轮子许可不可用。结论一律以本机实测 + GitHub API 数据（star/许可/最后提交）为据。
> 采集时间：2026-12-09，工具：`gh search repos` / `gh repo view`。

## 〇、TL;DR

1. 运行时**不能**引入任何 Unity 地形插件（MapMagic/Gaia/Gaea 全部以 TerrainData 为数据源，
   吞回 Unity Terrain 依赖，WebGL/车机/服务端复用全废）——已有裁决不变。
2. 可**直接拷代码**（MIT/Apache/Unlicense）且对本项目有实质价值的只有 4 类：
   噪声库、侵蚀算法、Triplanar 法线映射、拓扑/水文算法。
3. 本轮落地 3 项：**FastNoiseLite 噪声地基**、**热力侵蚀（崖壁崩塌）**、**河网节点 + 河谷下切**。
4. 剩余缺口（材质全通道、尺度层次、装饰散布、高度图互导）本轮不动，避免半成品。

## 一、领域清单（12 项）× 现状 × 轮子 × 决策

| # | 环节 | 本项目现状 | GitHub 轮子（star/许可/最后提交） | 决策 |
|---|---|---|---|---|
| 1 | 基础噪声（Perlin/Simplex/Worley/分形） | 自研 value-noise Fbm/Ridged/Voronoi | **Auburn/FastNoiseLite 3592★ MIT 2026-10**；Auburn/FastNoise2 1667★ MIT 2026-11（SIMD 节点图，C++） | **用轮子**（本轮落地 #1） |
| 2 | 域扭曲（Domain Warp） | 节点 Warp（扭曲源必须是另一张场） | FastNoiseLite 自带 DomainWarp | **用轮子**（NoiseWarp 算子） |
| 3 | 水力侵蚀 | 自研水滴（Lague 思路，四路输出） | SebLague/Hydraulic-Erosion 1047★ MIT（2024-01）；dandrino/terrain-erosion-3-ways 966★ MIT（2022-11）；bshishov/UnityTerrainErosionGPU 156★ MIT（2020-03，浅水方程 GPU） | 保留自研（已过闸），GPU 版不适用 WebGL |
| 4 | 热力侵蚀（崖壁崩塌/碎石坡） | **完全没有** | 无独立高星轮子；worldengine 1089★ MIT 内含 thermal | **自研**（本轮落地 #2，算法稳定且可机检） |
| 5 | 洼地填平（priority-flood） | 已有（FlowAccumulate 内部） | Scrawk/Terrain-Topology-Algorithms 454★ MIT | 已有，不改 |
| 6 | 河网（D8 汇流/河道掩膜） | 已有（只在 Erosion 内部，不可引用） | Scrawk 同上；weigert/SimpleHydrology 759★ **无许可**（只能读思路） | **自研节点化**（本轮落地 #3） |
| 7 | 河宽 / 河谷下切 | **没有**（flow 不进高度、不进材质） | 无现成 MIT 轮子 | **自研**（Carve 算子，本轮落地 #3） |
| 8 | 材质混合（splat / PBR 全通道） | 4 层法线已接；Roughness/AO/Height 未接 | drParadox312/Unity-TerrainPainter 40★ MIT（2019，compute 版 splat） | 自研（下轮，job 40） |
| 9 | Triplanar（陡坡免拉伸） | `SiliconToonTriplanarUV` 已存在但**零调用** | bgolus/Normal-Mapping-for-a-Triplanar-Shader 162★ **Unlicense** | 直接借鉴公式（下轮） |
| 10 | 网格化 / LOD | 单图一张合并网格（278,784 顶点，1 draw call） | jinsek/MightyTerrainMesh 645★ MIT；Eldemarkki/Marching-Cubes-Terrain 601★ MIT | 不引入（单图裁决已定，voxel/LOD 不需要） |
| 11 | 装饰散布（植被/散石） | 没有规则表 | emrecancubukcu/Terrain-Decorator 501★ **无许可**；Gaia 是 stamp+spawner 非节点图 | 自研规则表（下轮） |
| 12 | 高度图互导（Gaea/WM 桥） | 没有导出/导入 | dem-net/DEM.Net 364★ other | 自研（下轮） |

### 只读思路（许可不可拷）
- `ottolink-dev/Hesiod` 282★ **GPL-3.0**：最像 World Machine 的开源节点图地形编辑器。
- `aidan-clyens/TerrainGenerator` 142★ **GPL-3.0**。
- `weigert/SimpleHydrology` 759★ / `SoilMachine` 327★ / `SimpleErosion` 135★：**无 LICENSE = 默认保留版权**，一行都不许拷。
- `keijiro/KvantLattice` 285★ 无许可；`ACskyline/PVTUT` 263★ 无许可。

## 二、本轮落地（3 项）

### 1) 噪声地基：FastNoiseLite（3592★ MIT）
- 落地方式：**原文入库**（不手写、不凭记忆重写），`Assets/Scripts/World/ThirdParty/FastNoiseLite.cs`
  （2506 行 / 105KB，MIT 头保留）+ `FastNoiseLite-LICENSE.txt`。
- 封装：`SiNoise`（`[ThreadStatic]` 实例，按 seed 复用；每次调用重设 freq/type → 并行安全）。
- 新算子：`Simplex`（OpenSimplex2 FBm/Ridged/PingPong）、`Cellular`（Worley）、`NoiseWarp`（噪声域扭曲）。
- 为什么换：自研 value-noise 在高频段各向异性与网格伪影明显；Simplex 是工程验证过的实现。

### 2) 热力侵蚀：`Thermal` 算子（自研）
- 物理：坡度超过休止角的部分搬到最低邻格；对角方向允许落差按 √2 放大（等坡度而非等高差）。
- 确定性：双缓冲（只读 cur / 只写 delta），与遍历顺序和线程数无关。
- 为什么必须有：水力侵蚀只搬"被水带走的"，陡崖会一直立着；热力侵蚀才生成崖底碎石坡。

### 3) 河网节点化 + 河谷下切：`Flow` / `Carve` 算子（自研）
- `Flow`：把原本只在 Erosion 内部用的 priority-flood + D8 汇流变成**可被下游引用的节点**。
- `Carve`：`h − depth · smoothstep(lo, hi, flow)`，让河网真正进高度（从而进 splat、进法线、进碰撞）。
- 为什么必须：此前 flow 只是个内部副产品，"河床/冲积扇"在画面里从未出现。

## 三、判据（闸门新增 10 条）

噪声：NOISE-ISO（三向梯度比 ≤1.30）/ NOISE-RANGE（[0,1] 且 span ≥0.5）/ NOISE-LIB（与旧 Fbm 平均 |Δ| ≥0.05）/ NOISE-DET（并串一致）。
热力：THERMAL-MASS（Σ 相对误差 ≤1e-4）/ THERMAL-ANGLE（最大落差降到 ≤60%）/ THERMAL-FLAT（负控：平地 |Δ|=0）/ THERMAL-DET。
河网：FLOW-NODE（coverage ∈[1%,15%] 且 max ≥0.9）/ CARVE-DEPTH（河道内下切 =1.2±0.01，河道外 =0）。

## 四、复跑

```powershell
$ed='D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe'
$p=Start-Process -FilePath $ed -ArgumentList @('-batchmode','-nographics','-quit',
  '-projectPath','D:\FluxGroup\silicon-earth\engine',
  '-executeMethod','SiliconEarth.EditorTools.SiTerrainAcceptance.Run',
  '-logFile',"$env:TEMP\si-terrain-prod1.log") -Wait -PassThru -NoNewWindow
$p.ExitCode
```
判据：exit=0 且 `[TERRAIN] ITEMS n=37 pass=37 fail=0` 且 `error CS` 计数 0。

## 五、未落地（明确不装样子）
- 材质全通道（Roughness/AO/Height）+ Triplanar 接线（job 40）。
- 三级尺度层次（0.5m / 4–8m / 30–60m）。
- 装饰散布规则表（高度带/坡度/噪声/密度/prefab）。
- 高度图导出/导入（Gaea/WM 互通）。
- GPU 侵蚀（compute shader）：WebGL 不支持，车机也不作为基线 → 永久不采用。

## 六、实测（2026-12-09，GATE_EXIT=0，n=37 pass=37 fail=0，error CS=0）

| 判据 | 实测 | 门槛 |
|---|---|---|
| NOISE-ISO | gx=8.565E-02 gz=8.543E-02 gdiag=7.72E-02 ratio=1.1095 | ≤1.30 |
| NOISE-RANGE | min=0.0468 max=0.9505 span=0.9037 | [0,1] 且 span≥0.5 |
| NOISE-LIB | 与旧 Fbm 平均 \|Δ\|=0.1692 | ≥0.05 |
| NOISE-DET | par=ser=`3FA3C9184B8087C0` | 哈希一致 |
| THERMAL-MASS | Σ 3.29E+05 → 3.29E+05，relErr=0 | ≤1e-4 |
| THERMAL-ANGLE | 最大落差 10 → 2（talus=2） | ≤ 原 60% |
| THERMAL-FLAT（负控） | maxDelta=0 | =0 |
| THERMAL-DET | a=b=`7294C5F72A7AAFDF` | 逐位相同 |
| FLOW-NODE | coverage=2.15% max=1 | [1%,15%] 且 ≥0.9 |
| CARVE-DEPTH | inRiver=8.8（下切 1.2）outRiver=10（0） | 1.2±0.01 / =0 |

复跑日志：`%TEMP%\si-terrain-prod2.log`；回执：`engine/subsidiaries/cph4/tools/closure-reports/terrain-acceptance.json`（37 条，verdict=PASS）。
