# 硅基世界：单图模型 + 地形 PBR + 并行会话事故（2026-12-09）

## 一、CEO 设计裁决（不可再改回去）
原话：「单地图不要太大，不做无缝加载，没有意义，就传到另外个 scene 懂吗」
- **一张图 = 一个 scene**，尺寸 16×16 个 64m 块 = **1024m × 1024m**，正好铺满一张 2048 控制图集（16×16 个 128px 单元）。
- **禁**：AOI 流送、chunk 常驻、additive 叠场景、无缝加载。
- 换图 = `SiSceneTransition`（DontDestroyOnLoad + 全屏黑场）→ `SceneManager.LoadSceneAsync(Single)` → 淡入；`SiMapCatalog` 管地图列表与 Next/Prev。
- 地形提交为**一张合并网格**（256 块合成 278,784 顶点 / 524,288 三角形），场景里 **1 个 renderer、1 个 draw call、1 个材质**。
- 证据：`[SIBLOCK] combined verts=278784 tris=524288`；`[SIMAP] Build OK ... renderers=1`。

## 二、性能实测（本机 32 逻辑核）
- 纯计算 256 块：`computeMs=849`（并行，`SiParallel.For2D`）。
- 资产提交：单网格 `submitMs=1957`；此前"每块一个 .asset"实测 **137 秒**（256 次 CreateAsset）——**单图就该一张网格**。
- 判定：瓶颈是资产 I/O，不是算力。

## 三、地形美术（CEO：「地形的美术表现一定一定要丰富和高级」）
根因不是着色器不行，而是**只用了 BaseColor**：`Assets/Art/StylizedTerrain/PBR/` 有 **24 套完整 PBR**
（BaseColor / Normal / Height / AO / Roughness / MetallicRoughness / AO_rough）。
- 已接：4 层法线按 splat 权重混合（`_SiNormalStrength`），草地立刻出现草束与颗粒。
- **坑（已修）**：坡度判定若用被法线贴图/微法线扰动后的 n，平地被判成陡坡，整片盖成岩层 → 表现就是"刷漆色块"。坡度**必须**用几何法线 `i.normalWS.y`。
- 仍待接：Roughness / AO / Height 贴图；植被与散石（真正的"丰富"靠几何散布，不靠单张贴图）。

## 四、并行会话事故（跨会话，最贵教训）
现象：同一工作树里有 **6 个 codely 会话**同时开工；另一个会话执行了
`git checkout merge-main-20261209` + 清理未跟踪文件，导致：
- 5 个新建文件消失、`SiTerrainBlockGenerator` 回退到旧版；
- **从未提交的**天气内核（`SiliconAtmosphere` / `SiliconAtmosphereHost` / `SiClimateVisualBridge`）、
  水系统导波（`SiliconWaveField` / `SiFoliageInteractor` / `SiliconPlanarReflection`）、
  E2E 探针、`SiFullDistrictBuilder` **全部丢失**（git 历史查无此文件，只在 `D:\FluxGroup-store\sv5` 有旧快照）。
纪律（写死）：
1. **小步提交**：写完一个可编译单元立刻 `git commit`（路径限定），不要攒。
2. **每次跑批前先确认分支**：`git rev-parse --abbrev-ref HEAD` 与 `git log -1`，发现被切走先停下。
3. 恢复手段：`git checkout <我的提交> -- <paths>`（跨分支取文件），不要 `git checkout <branch>`（会掀掉别人的工作树）。
4. 事故发生时先 `git reflog` 看是谁切的分支，不要盲删重建。
