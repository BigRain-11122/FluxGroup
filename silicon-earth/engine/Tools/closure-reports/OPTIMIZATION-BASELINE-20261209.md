# 优化基线（2026-12-09）— CPU 多线程 + GPU 合批

## 一、先纠一个错（方法论）
审计 v1 把"材质数量"当 draw call，721 个 renderer / 2 个材质算成 2 个 draw call —— 假绿。
真实规则：
- **SRP Batcher 不减少 draw call**，它只减少 SetPass（状态切换）；
- 静态合批：标记 BatchingStatic **且 PlayerSettings 开启静态合批**，同材质合并；
- GPU instancing：同材质 + 同网格 + 材质开 instancing，合并（每批上限 1023）；
- 其余：每个 renderer 1 次；阴影每个投影物再 1 次。

## 二、抓到的底层缺陷（已修）
1. **项目设置里静态合批、动态合批都是关的**（`m_StaticBatching=false, m_DynamicBatching=false`）。
   这意味着此前所有"标记静态"都是空操作。已通过审计工具 Apply 打开（可回滚）。
2. **地形块 1 块 1 材质**：9 块 = 9 材质 = 9 draw call；块数增长线性膨胀，MMO 规模必死。
3. 全项目 2788 个材质只有 89 个开 instancing（3.2%）。
4. 自研天空此前从未参与出图（探针 SolidColor），已修。

## 三、地形合批架构（本次核心改造）
- 控制图集：**2048x2048 / 16x16 单元 / 每单元 128px**，覆盖 16x16 个 64m 块（1024m×1024m）。
- 网格携带 **uv2 = 该块在图集中的单元原点**；着色器按 `_SiControlTiles` 采样单元内部，
  单元内收半纹素避免双线性吃到相邻块权重（防接缝）。
- 全地形 **共用 1 个材质**（`SiTerrainAtlas_Mat.mat`）+ 标记静态 → 静态合批合并。
- 超出 16x16 的块按 1km 分带另开图集（当前实现为取模，扩容前需分带）。

## 四、实测对比（SiliconEarth_Main）
| 指标 | 改造前 | 改造后 |
|---|---|---|
| draw call（估算，按真实规则） | 10 | **2** |
| 独立材质 | 10 | **2** |
| 静态 renderer | 0 | **9** |
| instancing 开启 | 0 | 9 |
| shader 错误 / 收口 | — | **0 / PASS** |

## 五、CPU 侧（已具备）
- `SiParallel`：纯数据并行，`For2D` 按总工作量判阈值（避免"33 行 < 256 → 静默串行"的假并行）。
- 确定性闸：par==ser 哈希一致，实测 **11.68×**（25 块，74ms vs 864ms）。
- 铁律：Unity API 只在主线程；跨层只允许 计算→提交→帧预算。

## 六、真测量（不许再拿估算当事实）
`SiPerfSampler` 已接入 `ProfilerRecorder`：Draw Calls / Batches / SetPass / Triangles / Vertices，
只有真实 GUI Play 才写回执，headless 一律 SKIP；marker 不可用时写 `renderStats=false`，不编数。

## 七、仍不扎实的地方（如实列出）
1. SRP Batcher 兼容码在本引擎取不到（反射 API 缺失），当前标 UNKNOWN —— 需要换成"运行期 SetPass 实测"来判定。
2. 16x16 图集上限 = 1km²；更大世界需要分带图集或 Texture2DArray。
3. 角色展示场景 720 个 SkinnedMeshRenderer = 720 draw call，属于资产组织问题（未合并），尚未处理。
4. 非凸 MeshCollider 仍有 25 个（1 主场景 + 24 展示场景），CPU 物理开销未清。
5. 材质数 2788、instancing 仅 89 —— 第三方 POLYGON 资产未批量开启，需按需逐包处理。
