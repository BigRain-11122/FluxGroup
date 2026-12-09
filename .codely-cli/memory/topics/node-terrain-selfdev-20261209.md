# 节点化地形（自研）与研究结论 — 2026-12-09

## 一、CEO 裁决
「无许可你也可以去学习研究，把这个地形工具自研做好」——只读思路，不拷受许可限制的代码。

## 二、架构裁决（已落地）
- **操作图 JSON 是真源，不是高度图资产**：地形=算法(seed+节点序列)，服务端可复用；1km 高度图 8MB+，图 JSON <10KB 可 diff。
- **每个节点都有 mask 输入**，统一 `out = lerp(in, op(in), mask)`（World Machine 律）。这是节点图能长成工程的根本。
- **整场拓扑序求值**（`SiField[] Evaluate(res, meters)`），禁止逐点递归——上一版 Warp 会重算上游、Slope 算三次、四个 splat 出口各跑一遍高度链，成本随深度爆炸。
- 分辨率不够时可切 tile+halo（1024² 切 4×4、overlap=0.25，边界多算一圈才无缝）。

## 三、已实现算子（18）
Const / Fbm / Ridged / Voronoi / Warp / Slope / Terrace / Remap / Add / Mul / Lerp / Clamp01 / Blur / HeightMask / RadialMask / SelectHeight / SelectSlope / Erosion
- `Erode()`：一次水滴模拟同时产出 **Height / Flow / Wear / Deposit** 四路（Lague 公开思路，MIT 仅参考）。
- `BlurField()`：可分离高斯，mask 软化必备。

## 四、许可红线（工程硬约束）
- **MIT 可拷代码**：SebLague/Hydraulic-Erosion(1047★)、bshishov/UnityTerrainErosionGPU(156★)、Siccity/xNode(3752★)、alelievr/NodeGraphProcessor(2704★)、nerthus(76★)、TTG(73★)。
- **GPL-3.0 只能读思路**：ottolink-dev/Hesiod(282★，最像 WM 的开源)、aidan-clyens/TerrainGenerator、ymir。
- **无 license 默认保留版权，一行都不许拷**：keijiro/KvantLattice、ACskyline/PVTUT、weigert/SimpleErosion。
- 注：`sebh/TerrainTool`、`SebLague/TerrainTool`、`keijiro/Terrain` 在 GitHub 均 404，不存在。

## 五、老牌软件抄什么
- **World Machine**：Erosion 一个 pass 出四路；每设备都有 mask；mask falloff `smoothstep(lo,lo+f,h)*(1-smoothstep(hi,hi+f,h))`；Macro 折叠子图。
- **Gaea 2**：侵蚀拆 13 个单职责节点（先做 1 个）；Flow→河流/湿度/植被，Wear→岩土混合，Deposit→冲积扇；Biome 是规则表不是手绘图。
- **World Creator**：每个滤镜都有 mask + blend mode（add/max/min/sub），直接出 splat/flow/normal 三图。
- **Houdini HF**：`slope=1-N.y`、`curvature=∇²h`；Remap+Distort+Terrace 三件套。
- **Gaia 不是节点图**（stamp+spawner），值钱的是 `{高度带, 坡度, 噪声mask, 密度, prefab}` 规则表。

## 六、实测数据
- 单张合并网格：`compute 823ms / submit 904ms / total 2813ms`（旧逐块写资产 137s，差约 48×）。
- 重烘后材质 `_Layer*Normal` 命中 **4 条**（此前 0）。

## 七、两个必踩的坑（已修）
1. **Unity 材质槽只序列化 Properties 里声明过的属性**：着色器里只写 `TEXTURE2D(_Layer0Normal)` 而不在 Properties 声明，`mat.SetTexture` 静默不成项——材质文件里查不到该槽。验收：`rg _Layer\dNormal 材质.mat`。
2. **CS2001 幽灵文件**：`Packages/manifest.json` 残留指向已删除本地包的 `file:` 依赖（如 `cn.tuanjie.ai.generators`）→ 编译清单出现不存在的 .cs。正法：删该依赖 + 删陈旧 `packages-lock.json`（备份 .bak）+ 重启编辑器。

## 八、当前美术短板（待修）
1. 草过艳（tint 与贴图饱和度叠加），需压到 hue 85–95°/sat ≤40%。
2. 米色斑块无细节、边缘像贴纸：该层 tiling 过低 + sharpness=6 切太硬；需分层参数化。
3. 缺尺度层次：0.5m 细节 / 4–8m 斑块 / 30–60m 区域三级，目前只有中频。
4. 侵蚀 Flow/Wear 尚未接进 splat 权重（河床、冲积扇未出现）。