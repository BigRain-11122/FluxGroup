# R-20261207 高精度体素建模流程（SOP v1）

> 目标：把体素资产从"结构对"做到"高精度、MagicaVoxel 质感"，并形成可复现、可量化、可验收的建模流程。
> **v2（2026-12-07）**：四路调研（工具链/工艺/程序化生成/本地样本第一手核查）全部回填。证据来自 GitHub API 当日快照、Froxel 官方文档、MagicaVoxel 官方更新日志、48 个 `.vox` + 18 张标杆图本地实测。
> 关联落地件：`voxel-highprec-surface-v1.json`（13 面清单）、`voxel-material-slot-design-v1.md`（材质分槽设计）、`subsidiaries/cph4/tools/voxel_silhouette_iou.py`、`subsidiaries/cph4/tools/voxel_quality_benchmark.py`。
> 关联：`voxel-highprec-surface-v1.json`（13 面领域清单）、`R-20261207-voxel-model-quality-playbook.md`（判据）、`R-20261207-magica-sample-breakdown.md`（示例拆解）。

## 0. 一句话

高精度 = **剪影先过关（IoU）→ 三级细节有密度（flat/edge 指标）→ 材质分槽出质感 → 光与色板按标杆 → 引擎真实机位验收**。每一步都有机器可判的量，不靠"看着高级"。

---

## 1. 流程总览（10 步门禁）

| 步 | 工序 | 出口判据 | 工具/落点 | 状态 |
|---|---|---|---|---|
| 1 | 锁技术框 | 分辨率/尺度/机位/色板/无LOD 写入资产卡 | 面清单 S01 | 已具备 |
| 2 | 收参考 + 三视图 | 主视与前/侧/顶格距一致 | S02 | 缺操作细则 |
| 3 | Blockout / visual hull | 主体剪影可数凸点 3–5 | S03 | 缺工具 |
| 4 | **剪影 IoU 闸** | IoU ≥ 阈值（默认 0.95，待测标定） | `subsidiaries/cph4/tools/voxel_silhouette_iou.py` | **已落地+三态验证** |
| 5 | 单格细化（三级细节） | flat_frac 与 edge_density 进标杆区间 | S05/S06 | 缺量化目标 |
| 6 | 材质与色板分槽 | ≤44 色，主60/辅30/强调10，MATL 分槽 | S07 | shader 未分槽 |
| 7 | AO/软阴影/GI 烘焙 | 4 档 AO，暗部>45/255 | S08 | 部分具备 |
| 8 | URP LookDev | 明度跨度≥60，中心亮于两侧≥20 | DesktopTheme Volume | 已具备 |
| 9 | **质量基准尺** | 对标标杆表的八项指标 | `subsidiaries/cph4/tools/voxel_quality_benchmark.py` | **已落地+已测** |
| 10 | 引擎验收 + 清单 | 生产管线 verdict=PASS | `run_voxel_pipeline.ps1` | 已具备 |

**硬门**：第 4 步不过不进细节；第 9 步不达标不入资产库。审美判负覆盖技术 PASS。

---

## 2. 已落地工具（本轮新增）

### 2.1 剪影 IoU 闸 — `subsidiaries/cph4/tools/voxel_silhouette_iou.py`
- Otsu 阈值 + 最大连通域抠主体，统一画布算 IoU/Precision/Recall。
- 三态验证：自己比自己 IoU=1.0 PASS / 噪声图 0.0035 FAIL / 当前 workshop 样件 0.546 FAIL。
- 用法：`python voxel_silhouette_iou.py <reference> <render> [--pass-iou 0.95]`
- 注意：量的是主体轮廓，不量颜色/细节；遮挡物需上游掩膜抠掉。

### 2.2 质量基准尺 — `subsidiaries/cph4/tools/voxel_quality_benchmark.py`
- 八项指标：luma p10/p50/p90、spread、dark/bright frac、center_vs_side、palette_slots、edge_density、flat_frac。
- 全部来自既有两份正本，可复算。
- 用法：`python voxel_quality_benchmark.py <image>... [--out report.json]`

### 2.3 高精度验收闸 — `subsidiaries/cph4/tools/voxel_highprec_gate.py`（两工具合并入口）
- 把剪影 IoU + flat_frac + edge_density 串成一道闸，供第 4/9 步调用。
- 阈值：IoU≥0.95、flat≤0.5、edge≥0.10；`--self-test` 三态负控（正控 1.0 / 噪声 IoU 0.019 / 常数图 flat 1.0）全过。
- 用法：`python voxel_highprec_gate.py <reference> <render> [--out json]`（退出码 0=PASS，1=FAIL）。
- **当前 workshop 样件实测 = FAIL**：IoU 0.546、flat 0.753、edge 0.147（后两项中 flat 不过）。这是流程诚实判负——它准确指出样件还在"剪影关+细节关"，不能靠"看着差不多"过关。

---

## 3. 标杆锚点（基准尺实测，2026-12-07）

| 图 | spread | dark | bright | center−side | palette | edge | flat |
|---|---|---|---|---|---|---|---|
| MagicaVoxel sample0 | 160.9 | 0.333 | 0.059 | **+72.7** | 111 | **0.270** | **0.311** |
| sample3 | 65.8 | 0.719 | 0.007 | +11.6 | 37 | 0.359 | 0.353 |
| metin-0（高手作品） | 93.5 | 0.004 | 0.085 | −23.2 | 90 | 0.081 | 0.629 |
| **当前 workshop 样件** | 184.3 | 0.124 | 0.590 | **−30.9** | 62 | **0.147** | **0.753** |

### 当前样件三大差距（客观，非主观）
1. **细节密度不足**：flat_frac 0.753 vs 标杆 0.311 —— 75% 画面是纯色平面，微形严重不足。
2. **边缘细节弱**：edge_density 0.147 vs 0.270 —— 只有标杆一半。
3. **构图落点反向**：center−side −30.9 vs +72.7 —— 中心比两侧暗，标杆是中心亮。
4. 附带：bright_frac 0.590 偏高（背景+提亮过头），样件偏白。

> 结论：当前样件"结构对、细节欠"，正卡在手册第 4 步（剪影 IoU 0.546 FAIL）与第 5 步（细节密度）。这印证流程门禁有效——它准确指出了该先修什么。

---

## 4. 调研证据章节

### 4.1 工具链与编辑器选型（已回填 · GitHub API 当日快照）

**前提纠错**：官网 `sample0-7` 是画廊图不是可下载工程；真正示例工程在 `voxel-model/vox/`（scan/procedure/monument/character/anim/svo）。

| 工具 | star / 许可 / 维护 | 定位 | 采纳 |
|---|---|---|---|
| MagicaVoxel 0.99.7.2（闭源免费） | 官网「Free to use for any project」，禁转售；未见 1.0 发布 | DCC 权威上游；256³ 单物体画布，512³ 渲染体积 | ✅ `.vox` 直进 VoxelForge；精度基线用 126³ 实测样例，别拿 512³ 当单资产常态 |
| ephtracy/voxel-model | 1400★ MIT 2026-04 | `.vox` v150 规范 + 样例工程 | ✅ 格式唯一真源；monu8(277k)/menger(160k)/dragon(40k)/T-Rex(9帧+MATT) 固化回归集 |
| theromis/Froxel | 17★ MIT 2026-12-06 | `.vox` 编辑器 + GPU 光追 + 网格按体素尺寸体素化 + 共面合并无 T-junction | ✅ 校验/批渲染/网格→体素；【参考算法】共面合并对照 VoxelMeshBuilder |
| Forceflow/cuda_voxelizer | 656★ MIT 2026-11 | 网格→`.vox`/binvox，CPU 回退 | ✅ 高精度扫描件主入口 |
| bonsairobo/block-mesh-rs | 245★ MIT | greedy_quads 减面到 1/3 | 【参考算法】⚠️ 必须按**同色+同AO档+同材质**分组，否则破坏顶点色/AO/GI UV 语义 |
| vercidium-patreon/meshing | 682★ MIT | C# greedy meshing（ChunkMeshActual.cs） | 【参考算法】最接近本项目，可对照移植 |
| vengi-voxel/vengi | 1463★ 许可标注矛盾 | 批量格式转换/调色板治理 | ⚠️ API=NOASSERTION（README 写 MIT），接入前法务核 LICENSE |
| goxel / blockbench | 3267★/6311★ GPL-3.0 | 备选 DCC / 低模道具 | ⚠️ GPL 只用产物不嵌代码；blockbench 不做 10 万级雕刻 |
| Unity-SRP-VXGI / voxel-cone-tracing | 822★/959★ | 体素锥追踪 GI | ❌ 自建 SRP / OpenGL Demo，只借算法；URP 侧继续用自有 VoxelLit.shader |

**关键结论**：GitHub 上无「高星+近两年活跃+直接可用 URP+方块体素（非平滑等值面）」现成 asset。URP 渲染侧继续用自有 `VoxelLit.shader` + SRP Batcher 是正确取舍，外部只取算法。**不引入**：SVO 运行时、Surface Nets/Dual Contouring 平滑面、带 LOD 的库（Tantenfisch/Voxels）、GPL 代码复制。

### 4.2 高精度建模具体工艺（已回填 · Froxel 文档 + 官方更新日志 + 本地实测）

**总判断**：高精度 = 分辨率 + 曲面台阶治理 + 分尺度表面起伏 + 材质/法线/AO/路径追踪四件事叠加。用户反感的"低质量方块堆砌"= 低分辨率 + 单材质 + 无曲面处理 + 无光影后期。注意：官方高保真图很多是**高分辨率 + 路径追踪**，极致圆润作品来自 **MagicaCSG SDF**，不能当"纯方块堆砌也能达到"的证据。

**4.2.1 密度三层含义**
1. 体素总量：高精细样本 10⁵–10⁶ 体素（monu3 112×112×120/848,469/填充率56.4%），低模 10²–10³（chr_man 20×21×20/358）。
2. 剪影/曲面有效细分：靠三视图/深度雕刻、圆角体素、SDF 平滑、倒角，不是提高填充率。
3. 离散感视觉补偿：光滑法线 + AO + 材质高光 + 路径追踪，让剩余台阶不被读成方块。
- 目标规划：最终屏幕主体高度 ≥100–200 格；20–60 格只适合风格化小物。

**4.2.2 台阶（staircase）处理四件套**（去塑料感核心）
- `smooth`：26 邻域填坑去尖，颜色取多数；在细枝/薄壁/微细节之前做。
- `deterrace`：`mode=blocks,size=2..4` 重量化台阶；`mode=stagger,run=2,jitter=0.3,seed=4` 打断长直台阶成锯齿。
- `blend_shapes`：SDF smooth-min 合并球/椭球/胶囊/圆环，`k=2..6` 格圆角过渡，避免"球+砖"拼接。
- 导出倒角：`bevel=0..0.4` 格，`bevelMode=edges` 只倒外轮廓（`cubes` 会玩具积木感）。
- 补偿：normal mapped voxels、Voxel Shapes（Lego/Marching Cubes/Sphere/Cylinder/Clay）、`colorAtlas`+`aoStrength`/`bake`。

**4.2.3 有限色板做质感**
- 导入网格先 `reduce_palette colors=6..8, despeckle=1..2` 聚色，保留眼/高光色。
- 用"暗—中—亮"色阶表达受光面，不逐格随机噪声。
- AO 手动控制：`cavity_tint` 压暗裂缝/根叉/凹陷、提亮脊线；`joints` 切 1 格真缝填 dirt → `weather` 崩边 → `moss`（`style=cushions` 分离团块）。
- 边缘高光：`radial_relief` 斜面 `light=true` 提棱、`shade` 压槽底；高光来自 `_metal`/`_glass` + HDR/路径追踪。

**4.2.4 可复现 SOP（Froxel 带命令版）**
1. `measure_sheet`：测每视图格距/格数，front/side/top 不一致先修图。
2. `carve_from_views views=[front,side,top] size=[...] slots=[...] smooth=1`（0.08m/格）；圆形体加 `depthPath` + `calibrate=hull`。
3. `compare_silhouette ... view=front orthographic=true`：屏蔽场景元素，`preset=game`；判 iou/missing/excess。
4. 单格细化：`carve` 清拱下间隙、`fill_tube` 补薄件、`smooth` 只大形阶段；`fit_to_views roundWeight=0.3`；`optimize_to_views minFeature=2`（20–60 格）；`components keep_largest --connectivity 6` 去漂浮碎片。
5. `paint_from_views ... newSlots=10`（不给 newSlots 颜色落旧槽看起来没变化）；`project_paint normalLimit=60` 保护眼/腹；曲面徽记用 `decal`。
6. `preview preset=game` + `export_mesh` + `colorAtlas` + `aoStrength=0.8` + `aoRadius=3`；阴影 baking 用 `bake` 参数组（写 `KHR_materials_unlit`，引擎须 unlit 否则重复受光）。
7. 不推荐：图生 3D 直接出体素（Hunyuan3D-2mv turbo 把台阶读成楼梯、屋顶压平、柱子断裂）。

**4.2.5 关键风险**：不要把 MagicaVoxel 路径追踪渲染图当引擎内表现——必须走 `colorAtlas`/`bake`/`aoStrength` 烘焙，或在引擎重建等效材质，否则 AO 与反射全丢。这正是我们要做材质分槽（4.4.1/设计件）的原因。

### 4.3 程序化 / AI 辅助生成边界（已回填 · GitHub API 当日快照）

**核心结论：没有任何 AI 能直出生产级体素 `.vox`。** 可落地路线 = AI 出概念/深度 → 网格体素化出粗胚 → 程序化细节 → 人工精修限色板 → 离线 AO/GI → 引擎闸门。

**三张裁决清单**

| 等级 | 方法/工具 | 理由 |
|---|---|---|
| ✅ 进生产（工具/组件） | `Forceflow/cuda_voxelizer`(656★ MIT 活跃，网格→`.vox` 唯一实证直连)、`elalish/manifold`(2464★ Apache 拓扑清理)、`EmmetOT/IsoMesh`(333★ MIT 角色倒角)、本地 VoxelForge 全套、`OpenSimplex2`(CC0 填充)、WFC 局部填充(3D 需自研) | 许可干净、活跃、只做转换/清理/填充 |
| ⚠️ 只做概念/粗胚 | Hunyuan3D-2(15696★)、InstantMesh(4638★ Apache)、TripoSR(7616★ MIT)、TRELLIS mesh 分支(14494★ MIT)、DVD(64³ 稀疏体素+预测熵, arXiv:2605.07971)、3DGS 类 | 直出有碎屑/白洞/阶梯化/细节丢失；DVD 方向最对但仅 64³ scaffold |
| ⛔ 禁用 | AI 直出终版体素/自由取色、Hunyuan3D-2 许可未裁定前入库、DUSt3R/MASt3R(CC BY-NC-SA)、VGGT(研究许可)、GPL 代码进运行时(Blockbench/parse-magica-voxel)、Mesh Shader、GPU readback、LOD/SVDAG、>44 色、<0.125m 体素 | 许可红线/质量不达标/CEO 令 |

**失败根因（有论文命名）**：DVD 论文明确"avoid continuous-to-discrete thresholding"——连续场阈值化同时产生碎屑（阈值边缘孤立体素）和白洞（内部未占据）。本地硬证据：Hunyuan3D-2mv 出滑梯视图 IoU 0.96–0.99（几何"对"）但柱体毛糙、白洞碎屑、梯子整件丢失，同物件手工 `.vox` 最干净。

**必须人工/规则介入（不可自动化）**：剪影与 IoU 判定、三级细节节奏、6–8 槽限色板、语义材质与语义发光、4 档 AO 与烘焙参数、最终引擎机位审美验收。

**最小改造顺序**：P0 接 `cuda_voxelizer` 做网格→`.vox` 转换层 + `VoxelMeshBuilder` 补贪心合并（现 1.8–2.4k 面收益未吃到）；P1 DVD 64³+预测熵做"待补洞热图"指导人工；P2 评估 IsoMesh 角色倒角，建筑/地表不动。

### 4.4 本地样本第一手核查（已回填 · 48 个 .vox + 18 张标杆图实测）

**4.4.1 重要纠错：材质数据模型写反了**
- `.vox` v150 的 `XYZI` 每体素只有 `colorIndex`，**不带 material id**。真实映射是 `体素 → 槽索引 → MATL 记录`，不是"逐体素材质 ID"。
- MATL 真实字段（扩展规范）：`_type`(_diffuse/_metal/_glass/_emit)、`_weight`、`_rough`、`_spec`、`_ior`、`_att`、`_flux`、`_plastic`；Froxel 另有 `_alpha/_trans/_motion/_motion_amount`。
- **官方 43 个示例零 MATL**（动画里 255 个旧 MATT 且 DICT 为空）——官方是几何/色板标杆，不是材质标杆，材质标杆必须自建。
- 落地：内部数据模型改为 `voxel → paletteSlot → MaterialRecord(type, weight, rough, spec, ior, att, flux, plastic)`。

**4.4.2 分辨率阶梯锚点（全部实测，可核验）**

| 资产类别 | 官方示例 | SIZE | 体素数 | 实到用色 |
|---|---|---|---:|---:|
| 角色 | chr_sol / cat / knight | 20×21×20 | 294 / 563 / 398 | 12–21 |
| 动画 | T-Rex（8帧）/ deer（4帧） | 24–31 格 | 351–1287/帧 | 5–30 |
| 地标 | monu3 / monu6 / monu7 | 84–126³ | 226k–**848,469** | 6–12 |
| 扫描 | dragon | 126×57×89 | 40,265 | 1 |
| 程序 | menger / maze | 81–100³ | 10,990–160,000 | 1 |

- 建模网格最大边长实测 **126**；SVO 16k³ 属扫描/离线层，**不是建模精度指标**。
- **色板结论改写**：256 槽是寻址空间，实到用色 1–30（多数 ≤12）才是质量门；细节不靠色数——Aerialod 图量化色仅 968 却达梯度 0.304。

**4.4.3 细节密度与明度门槛（分夜景/中间调两套）**
- 细节密度：梯度>20 占比 ≥0.12，英雄件 ≥0.25；由几何/AO 产生，**不能靠增加色数或噪点贴片**。
- 明度跨度：MV 六个 sample 138–162，CSG 95–136，Aerialod 96–125。夜景暗部 0.31–0.72（语义自发光），中间调暗部 0.006–0.046——**统一曝光曲线会误杀其中一类**。
- 高端作品饱和仅 0.10–0.48，对比来自明度与材质而非堆饱和。

**4.4.4 Froxel 可移植精度参数（源码级）**
- AO：`MAX_RADIUS=8`、strength≈0.8、per-corner 独立着色写 `COLOR_0`、**只有 alpha=255 的槽遮挡（透明槽漏光）**。现有"4 档常量 AO"抽象不同，应改为半径/强度/遮挡掩码三参数。
- 软阴影：光源角直径 0.1–30°（角度越大越软），默认 elevation/azimuth/disc 30°。
- GI：bounces 4–8、indirectClamp≈8、NEE+RIS=8、stochastic GI、发光面 bounce>0 不再二次发光。
- 降噪：albedo+normal 双 guide 的边缘保持/OIDN。
- 导入精度：`--voxel-size 0.08`（米/格）；`--bake` 光追 AO+带影太阳进 color atlas；`bake_scene` 多 `.vox` 联合烘焙。

**4.4.5 工具级工艺步骤（Froxel 已验证，缺于现有正本）**
`fit_to_views`（视图拟合）/ `compare_silhouette`（剪影比对）/ `surface_stroke`（曲面刻缝）/ `pixelate_views` / `optimize_to_views`（20–60 格生物）/ `import_mesh --voxel-size` / 倒角与多部件动画结构。

**证据边界**：图像指标基于本地缩略图（≤768px）复算；量化色数为 4bit/channel 离散化唯一色数；本地缺 sample5 及部分 Aerialod 截图；未解压 7z 内 `.rsvo`。

---

## 5. 可执行结论与最小改造顺序（按调研定案）

**立即执行（P0）**
1. 任何新资产先过第 4 步剪影 IoU，不过不做细节（工具已落地）。
2. 细化阶段用 `voxel_quality_benchmark.py` 盯 flat_frac/edge_density，目标向 sample0 靠（flat 0.31 / edge 0.27；当前 0.75/0.147）。
3. **材质分槽**（`voxel-material-slot-design-v1.md`）：VoxelLit.shader 只有顶点色+单 smoothness，金属/玻璃/发光无分槽——这是 MagicaVoxel 质感的核心断链。先做方案 A 的 Emit + Metal 两类。
4. 数据模型纠错：`体素→槽索引→MATL 记录`（不是逐格材质 ID），修正既有手册与解析/网格链路。

**下一步（P1）**
5. 接 `Forceflow/cuda_voxelizer`（MIT）做 AI/手雕网格→`.vox` 转换层；`elalish/manifold` 做体素化前拓扑清理。
6. `VoxelMeshBuilder` 补贪心合并，**必须按同色+同AO档+同材质分组**，否则破坏顶点色/AO/GI UV 语义；不是 LOD，符合 CEO 令。
7. 固化高精度回归集：monu8(277k)/menger(160k)/dragon(40k)/T-Rex(9帧+MATT)。

**评估（P2）**
8. IsoMesh 做角色/生物 1 体素倒角，建筑/地表保持硬棱面不动。
9. DVD 64³ + 预测熵做"待补洞热图"指导人工精修——只做 scaffold，禁直出。

**硬约束再确认**：不做 LOD/SVDAG；URP 单一渲染栈（GitHub 无现成 URP 方块体素 asset，自有 VoxelLit.shader 是正确取舍）；AI 只出概念/深度/粗胚；明度跨度与细节密度分夜景/中间调两套门槛；审美判负覆盖技术 PASS。

## 6. 变更记录
- v1（2026-12-07）：整合既有正本 + 落地两个工具 + 实测标杆锚点与当前差距；调研章节留位。
- v2（2026-12-07）：四路调研全部回填（4.1 工具链 / 4.2 工艺 / 4.3 程序化边界 / 4.4 本地样本），给出 P0/P1/P2 最小改造顺序；记录两处纠错（材质数据模型、sample0-7 非工程）。
