# UGC 工具重构（POLYGON 3D 版）

> 2026-12-09。上一版 UGC 路线（体素草模 + 正交 60° 2D 六通道贴片）已按 CEO 12-08 令停线归库；
> 现役资产为 `Assets/_External/Reference/_Reference/POLYGON/AD-001…AD-048`（Synty POLYGON，3D 模块化）。
> 本文是重构的**面清单与验收**；产物是引擎内可跑的模块目录 + 建造窗口 + 地块校验，不是文档。

## 一、旧 → 新（逐面）

| 面 | 旧（体素/2D） | 新（POLYGON 3D） | 处置 |
|---|---|---|---|
| 内容单位 | 12m tile、96px/m、PPU 192 | 真实米制（1 Unity unit = 1m） | 保留米制，像素口径作废 |
| 资产表达 | 体素草模 + albedo/normal/depth/mask/material/emissive 六通道 | POLYGON prefab（MeshRenderer + URP 材质） | 换掉 |
| 资产登记 | `assets.registry.json` / `block.json` 手工条目 | 扫描 prefab 自动生成 `polygon-catalog.json` | 新建 |
| 地块 | 64m、32×32 格、四边 sockets | 64m 地块 + **2m 放置网格** + 四边接口 | 保留 64m 与边契约，换格 |
| 放置 | Canvas2D 拖拽 | SceneView 射线放置 + 网格吸附 + 90° 旋转 | 新建 |
| 校验 | `validate-plot.mjs`（Node） | `UgcPlotValidator`（C#，运行时/编辑器同一份） | 新建，判据同口径 |
| 打包分发 | `ugc-package` manifest + AssetBundle | 原样复用 `UgcManifest / UgcPackageLoader` | **不动** |
| 渲染 | Light2D + SpriteRelight | 现役 URP + SoToon/PolygonToon（可选） | 复用现役管线 |

## 二、分层与文件

```
Assets/UGC/
  Runtime/                     命名空间 SiliconEarth.Ugc（沿用现有 asmdef）
    PolygonModule.cs           一个可放置模块
    PolygonModuleCatalog.cs    目录（JSON 载入 + 查询）
    UgcPlot.cs                 地块/放置/四边接口（schema ugc.plot/2）
    UgcPlotValidator.cs        纯逻辑校验（可单测）
    UgcModuleInstance.cs       场景里的模块实例（顶层 MonoBehaviour）
  Editor/
    SiliconEarth.Ugc.Editor.asmdef
    PolygonCatalogueBuilder.cs 扫描 _Reference/POLYGON → catalog JSON（无头入口）
    UgcBuildWindow.cs          分类浏览 / 放置 / 旋转 / 导出
    UgcPlotChecks.cs           校验并写回执（无头入口）
  Catalog/polygon-catalog.json 生成物（入库，可追溯）
```

## 三、三条硬判据（不过就不算重构完成）

1. **目录可重生成**：同一批 prefab 连扫两次，模块数/尺寸一致（去重靠 id，内容哈希可后补）。
2. **建造闭环**：打开窗口 → 选模块 → 点场景放置 → 吸附 2m 网格 → R 转 90° → 撤销可回退。
3. **地块可校验**：越界/重叠/未知模块/非法边 四类都能被 `UgcPlotValidator` 判红并给出行号。

## 四、实测结果（2026-12-09 00:3x，团结 2022.3.62t19）

**目录扫描**（`PolygonCatalogueBuilder.RunBatch`，单进程无头）：

- 全量 prefab：**26,074**（48 包）
- 城市主线 12 包实扫：**8,282**
- 收录模块：**4,157**（building 791 / prop 2,265 / environment 626 / vehicle 319 / character 156）
- 收口挡掉：4,125（other/fx/attach/超 64m/占地 <0.25m²）
- id 撞名消歧：**40** 处（20 组，同名不同子目录）
- 输出：`Assets/UGC/Catalog/polygon-catalog.json`，**3.8 MB**（低于 20MB 单文件闸）
- 分层：tier 0 街道主件 **169**，tier 1 城市补充 3,988
- 用时：17.9 s

**判据自检**（`UgcPlotChecks.RunBatchSelfCheck`，退出码 0）：

- 合法地块：issues = **0**
- 非法地块：命中 `PLOT_EDGE_VALUE / MODULE_UNKNOWN / OUT_OF_BOUNDS / OVERLAP` 四类
- 回执：`engine/Logs/ugc-plot-receipt.json`

**界面实证**：建造窗口 `Silicon Earth/UGC/3. UGC Build Window`，按层级/包/类别/搜索筛选；
放置→2m 吸附→R 旋转→导出地块；未跑 GUI 截图（无头只能验证到"编译 + 目录 + 判据"三件）。

**未验证 / 待办**：窗口 GUI 未截图；EditMode 测试在仓但本机无头 `-runTests` 不出 XML（既有环境问题）。

## 五、边界

- 不改 `_Reference/POLYGON` 原件；catalog 只记录引用路径。
- 不改现有 `UgcManifest/UgcCatalog/AdoptionLog` 契约（包治理层与资产形态无关）。
- 体素线 `Assets/VoxelForge` 与 `ugc/*.md` 保留归档，不删除、不再新增。
- 玩家运行时不做 AI；本轮只解决"能不能拼、拼得对不对"。
