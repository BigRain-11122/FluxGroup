# 节点化地形：方案裁决与排期（2026-12-09）

来源：三条并行调研（渲染审计 / 美术总监 / 节点工具调研）+ 代码实测。

## 一、裁决
**操作图 JSON 作唯一数据源 + 纯 C# 确定性求值 → 烘焙高度/四层权重/顶点AO。**
- 不采购 MapMagic 2 / Gaia / TC2：产物绑场景资产，服务端拿不到；团结不接 Asset Store。
- 不接 Houdini：绑 DCC 授权，CI 跑不了；只借"参数→确定性重算"思想。
- 不把图存成 ScriptableObject 当真源（二进制、不可 diff、合并必冲突）。
- 不自写通用节点框架（端口只留 Height / Mask 两种 float 场）。

依据：1km@2048 的 R16 高度图 8MB、四层权重 32MB+；图 JSON <10KB，可 diff、可 review、可给 LLM 生成。
例外必须保留：侵蚀/手绘笔刷/外部 DEM 这类不可逆操作固化为 **stamp 资产（R16 + sha256）**，图中按 Input 节点引用。

## 二、现状与最大的坑（已定位）
`Assets/Scripts/World/SiTerrainGraph.cs` 已实现 11 个算子，方向正确，但：
1. **没有接入任何流程**（生成器仍走 `SiHeightField`，两套高度源并存，必须收敛为一套）。
2. **Eval 逐点递归且无记忆化**：Warp 会重算上游、Slope 算 3 次上游、四个 splat 出口各跑一遍高度链 → 单点成本随图深度成倍放大。

**正法：按 32m tile 切片，tile 内按拓扑序对整块 float[] 求值（不是逐点递归）。**
- 复杂度从"每点指数"变成 O(节点数 × 像素数)。
- tile 独立 + 采样带 2px halo → 可多线程；2048² × 14 节点 ≈ 60M float，8 线程约 150–300ms。
- 缓存：`cacheKey = hash(op, params, 上游keys, seed)`，参数改动只标脏下游；tile 级 LRU + 落盘。
- 图 hash 对**规范化 JSON 字节**算（固定字段序），不对对象算。

## 三、确定性与跨端（铁律）
- 随机只用 `SiWorldSeed.Hash2(seed,nodeId,cellX,cellZ)`（整数 hash，跨平台一致）。
- 禁：`Mathf.PerlinNoise`（官方未承诺跨平台/跨版本一致）、`UnityEngine.Random`、`Time`、字典遍历序。
- Burst 只用于预览加速，**不进 golden 路径**（不同 SIMD 目标会改浮点结果）。

## 四、最小算子集（14）
Output(Height/Splat) · Const/Seed · Fbm · Ridged · **Voronoi** · Add/Mul/Lerp/Clamp01 · Remap/Terrace · Warp · Slope · **HeightMask** · **RadialMask** · **Blur** · **SplatRule(4层)** · **VertexAO**
（现有 11 个可复用 8 个，缺 5 个：Voronoi / HeightMask / RadialMask / Blur / VertexAO；Erosion 只离线烘 stamp。）

## 五、编辑器交互排期
| 方案 | 投入 | 判 |
|---|---|---|
| 外部 JSON + 预览窗（列表 + 高度图 RT + 滑杆） | 1–2d | **P0 就做** |
| GraphView（UnityEditor.Experimental.GraphView） | 3–5d | P1，序列化仍写同一份 JSON |
| 自绘 IMGUI/UIElements 画布 | 2500–5000 行 | 不做 |
| GraphToolsFoundation | — | 不做（2022.3 无公开包） |

⚠ 团结 62t19 对编辑器 API 有裁剪风险（本项目已踩过 `[MainTexture]`/`[Header]`），GraphView 先用 20 行 demo 跑通再排期。

## 六、开源参考（实测星数/许可/活跃）
- `alelievr/NodeGraphProcessor` 2704★ MIT 2025-09 —— GraphView + DAG 处理器，**最值得抄架构**。
- `Siccity/xNode` 3752★ MIT 2024-08 —— 图存 SO（我们不用它的存储，只借鉴端口设计）。
- `aidan-clyens/TerrainGenerator` 142★ **GPL-3.0** —— 传染许可，只能读不能抄。
- 结论：**"高星 + 能用 + 对齐 4 层 splat/顶点 AO/服务端复用"的开源地形节点图不存在**，自研是正确的。

## 七、排期
- **P0（1–2d）**：graph 改 tile 求值 + JSON 读写 + 接入生成器（收敛两套高度源）。
- **P1（2–3d）**：补 5 个算子 + golden hash 测试 + cache 目录。
- **P2（3–5d）**：GraphView 视图 + 参数面板。

## 八、当前阻塞
团结许可失效（`No license activation found for this computer`），编辑器跑不起来 → 本轮所有改动无法出图验证。

---

## 九、GitHub 实测（2026-12-09 · GitHub API 实数）

| 仓库 | ★ | 许可 | 最近提交 | 可抄的点 |
|---|---|---|---|---|
| Jaysmito101/TerraForge3D | 1280 | MIT | 2026-10 | 最接近 World Machine 的开源：C++ 节点化 3D 地形+侵蚀+材质 |
| Mindwerks/worldengine | 1089 | MIT | 2026-11 | 板块模拟→大尺度高度 |
| alelievr/NodeGraphProcessor | 2704 | MIT | 2025-09 | GraphView + DAG 执行器，抄图执行架构 |
| Siccity/xNode | 3752 | MIT | 2024-08 | 成熟图编辑器交互（存 SO，我们不用其存储） |
| aidan-clyens/TerrainGenerator | 142 | GPL-3.0 | 2026-10 | Unity 程序化地形；传染许可，只读不抄 |
| escheiermann/low-poly-terrain-generator | 15 | MIT | 2022-03 | 低多边风格化做法 |

结论：Unity/URP + 节点化 + 四层 splat 的现成高星方案不存在，自研方向正确。

## 十、老牌工具的机制（抄机制，不抄格式）

- World Machine：Advanced Perlin（八度+persistence+粗糙度）、Erosion（hydraulic/thermal 分开）、Terrace、Warp、Select Height、Macro 宏节点。核心：下游一切由 mask 驱动 blend。
- Gaea：Erosion2 多通道输出 Height/Flow/Wear/Deposit —— 侵蚀不只改高度，还产出该长什么的权重。最值得抄。
- Gaia：不是节点图，是 stamp + spawner。学 biome→texture→spawn 三层规则表；不要拿它当节点编辑器对标。
- Houdini HeightField：HF Mask/Remap/Blur/Terrace 语义最干净，我们的算子照它命名。

## 十一、SiTerrainGraph 补算子优先级
1. Erosion（多通道 Height/Flow/Wear/Deposit）—— 直接喂 splat，是高级感最大来源
2. Blur —— mask 软化，几乎所有 blend 都要
3. Voronoi —— 地块/岩簇，比 FBM 更像块面
4. HeightMask / RadialMask —— 按高度/半径出 mask
5. Macro 宏节点 —— 子图折叠，防蜘蛛网

## 十二、当前验证状态（诚实记录）
- SiTerrainAtlas_Mat.mat（mtime 15:49）只有 5 个贴图槽，四个 _Layer*Normal 均未序列化 → 法线修复尚未生效，必须重烘。
- 原因：那次生成早于着色器补 Properties；Unity 对未声明属性不写材质槽。
- 验收：重烘后 rg "_Layer\dNormal" SiTerrainAtlas_Mat.mat 必须命中 4 条。
---

## 十三、深度调研补充（2026-12-09 · GitHub API 实测）

### 许可红线（最重要的工程约束）
- **MIT 可拷代码**：SebLague/Hydraulic-Erosion、bshishov/UnityTerrainErosionGPU、Siccity/xNode、alelievr/NodeGraphProcessor、danemadsen/nerthus、lazysquirrellabs/TTG
- **GPL-3.0 只能读思路**：ottolink-dev/Hesiod、aidan-clyens/TerrainGenerator、ymir
- **无 license 默认保留版权，一行都不许拷**：keijiro/KvantLattice、ACskyline/PVTUT、weigert/SimpleErosion

### 值得逐项对照的项目
| 仓库 | ★ | 许可 | push | 可抄点 |
|---|---|---|---|---|
| SebLague/Procedural-Landmass-Generation | 1255 | MIT | 2024-01 | chunk 归一化 + LOD 缝合 |
| SebLague/Hydraulic-Erosion | 1047 | MIT | 2024-01 | droplet 侵蚀 12 行核心（capacity/deposit/erode/speed/evaporate） |
| Siccity/xNode | 3752 | MIT | 2024-08 | port 类型系统 + 拓扑求值 |
| alelievr/NodeGraphProcessor | 2704 | MIT | 2025-09 | 每节点一个 Processor 类的范式 |
| alelievr/Procedural-Worlds-Editor | 287 | MIT | 2018-09 | World graph + Biome graph 双层分工 |
| bshishov/UnityTerrainErosionGPU | 156 | MIT | 2020-03 | 浅水方程 pipe-model + Kc/Ks/Kd 三参数 |
| ottolink-dev/Hesiod | 282 | GPL-3.0 | 2026-12 | mask=heightmap 律、Select* 族、tiling+overlap（只读） |
| danemadsen/nerthus | 76 | MIT | 2026-11 | 节点求值/序列化组织 |
| lazysquirrellabs/TTG | 73 | MIT | 2026-04 | Terrace 数学与 mesh 生成 |
| Unity-Technologies/TerrainToolSamples | 218 | 已归档 | 2020-10 | TerrainPaintUtility API（引擎侧唯一正道） |

注：Seneral/Node_Editor_Framework 2016★ MIT；simeonradivoev/UIElementNodeGraph 157★ MIT（剥壳版 ShaderGraph 编辑器，最适合抄 UI）。

### 老牌软件的机制（抄机制不抄格式）
- **World Machine**：Erosion 一个 pass 出 Heightfield/Flow/Wear/Deposits 四路；每个设备都有 mask 输入，统一 `lerp(in, op(in), mask)`；mask 带 falloff `smoothstep(lo,lo+f,h)*(1-smoothstep(hi,hi+f,h))`；Macro 折叠子图。
- **Gaea 2**：侵蚀拆成 13 个单职责节点（先做 1 个）；Flow→河流/湿度/植被，Wear→岩土混合与粗糙度，Deposit→冲积扇/可种植层；Biome 是规则表（高度带×坡度×Flow→材质）。
- **World Creator**：每个滤镜都有 mask + blend mode（add/max/min/sub），直接出 splat/flow/normal 三图给引擎。
- **Houdini HF**：Mask by Feature（slope/curvature/height/direction）是一等公民；`slope=1-N.y`、`curvature=∇²h`；Remap+Distort+Terrace 三件套。
- **Gaia（非节点图）**：Stamper 用 add/max/min/soft-light + smoothstep falloff；Spawner 规则表 `{height range, slope range, noise mask, density, prefab}`——真正值钱的是这张表。

### 2 天 ROI 五步（≈840 行）
1. 值类型 + mask 律（HeightField=R32+halo；SelectSlope/SelectHeight/SelectInterval；CombineMask min/max/diff）≈200 行
2. 节点执行骨架（`Node{inputs, mask, params}`，`out=lerp(in, op(in), mask)`；拓扑排序 + 参数哈希脏标记）≈150 行
3. 一个 erosion 四通道（Lague droplet，MIT）：一次 pass 写 Height/Flow/Wear/Deposit ≈250 行
4. 外形四件套（Terrace `t=floor(h*steps+0.5)/steps`；Warp；Curve；Blur）≈120 行
5. 分块 + halo + 缓存（1024² 切 4x4、overlap=0.25，边界多算一圈；结果按参数哈希落盘）≈120 行

### 不该抄
文件格式（.tmd/.terrain/.hda）、编辑器框架整套（xNode/NGP）、GPU-only 求值（KvantLattice 类不可 CPU 回读）、Gaea 的 13 个侵蚀节点全量、纯图层栈（World Creator 无 DAG）、GPL 与无 license 代码。