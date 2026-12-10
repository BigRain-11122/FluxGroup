# L4 引擎席接口骨架说明（2026-12-05）

> 状态：**接口与数据结构骨架，不是可编译实现**。三份 `.cs` 只落接口、DTO、不可变定义与 TODO；
> 所有 `NotImplementedException` 均为显式占位，未做 Unity/团结编译、未进场景、未出实机截图。
> 本机 **`subsidiaries/cph4/docs/engine-reference/unity/VERSION.md` 不存在**（已全盘确认），因此凡涉及引擎版本、
> 相机 API、JSON 解析、Prefab/碰撞/导航、SHA-256 运行时可用性的地方一律标 **NOT ASSESSED**。
> 权限边界：只写 `.cs` 与本文件；未改任何 `.meta`，未改 `DECISIONS.md`，未提交。

---

## 一 权威链（唯一参数源）

| 层 | 文件 | 用途 |
|---|---|---|
| 相机/单位唯一真源 | `silicon-earth/CONTRACTS/art-world-v1.json` | 55/25/0、ortho13、dist44、96px/m、PPU96、48m 域、4×4×12m 块 |
| 作品版本契约 | `silicon-earth/world/ugc/contracts/ugc-package.schema.json` | `flux.ugc-package/1`，禁 `effects`/`affects` |
| 落位契约 | `silicon-earth/world/ugc/contracts/placement.schema.json` | `flux.placement/1`，采用即锁版 |
| 采用契约 | `silicon-earth/world/ugc/contracts/adoption.schema.json` | 世界结算；本轮未实现运行时 |
| 机位 digest 载体 | `silicon-earth/world/ugc/style.json`、`samples/*/sample.json` | `sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a` |
| 裁决 | `silicon-earth/docs/DECISIONS.md` D15 / D21 / D22 / D23 | 三分、四类占用、能力禁用、口径收敛、双定版 |

定版机位常量（`CameraContract`）：正交；Euler X=55° / Y=25° / Z=0°；`orthographicSize=13`；
`distance=44`；`aspect=16/9`；视平面 26×46.2222 m；地面覆盖 46.2222×31.7424 m；
`yawFixed=true`、`zoomFixed=true`、`pan=true`、`pixelSnap=screenPixel`；
1 单位=1 米、坐标存整数毫米；地形 0.5 m / 结构 0.25 m / 挂点 0.125 m / 标高 0.05 m；
世界朝向仅 0/90/180/270（相机 25° 只用于投影）。

**当前工程不在此基线上**：A4 = ortho8 / 旋转 0 / PPU32；FluxStreet = 60° / yaw0 / dist7.4 /
PPU192。`CameraContract` 声明的是**目标**，不是现状。

---

## 二 数据流

```
flux.ugc-package/1 (JSON + 通道文件)
        │  ① schema/digest / 禁 effects-affects / 通道齐全 / 相机匹配 / 版本与单位
        ▼
UgcPackageLoader  ──产出──▶  ImmutableWorkDefinition（无 setter、数组防御性拷贝）
                                   │  WorkId/Version/Digest/Channels/Params/CameraDigest
                                   │
flux.placement/1 (世界侧写，不进作者包)
        │  ② 锁版校验 / 朝向 / 毫米化 / 占用 / 锚点 / 权限 / 净空
        ▼
PlacementComposer ──产出──▶  PlacedInstance（跨块单实例）
                                   │  BlockIndexEntry（12m 块只存 instanceId 索引）
                                   └──▶  CapabilityStatus（净空被占 → Disabled + 定位 blocker）

ICameraRig（横切）：交付预览恢复定版机位；pan 量化到整屏幕像素；digest 校验贯穿到像素。
```

**不可混的三条**：`review.status=pass` 只解锁"可被采用"，不等于 `adopted`；作者只能给参数，
`effects`/`affects` 由世界结算；`Placement.locked{version,digest}` 写入后作者后续发版不自动跟随。

---

## 三 新增文件与接口面

| 文件 | 主要类型 | 责任 |
|---|---|---|
| `silicon-earth/modules/m-a4-engine/project/Assets/Scripts/SiliconCameraRig.cs` | `CameraContract`、`MmPoint3`、`ICameraRig`、`CameraCheck`、`CameraDigestRules` | 定版常量、pan-only、pixelSnap 意图、digest 比对；不绑定任何 `UnityEngine.Camera` API |
| `.../UgcPackageLoader.cs` | `IUgcPackageLoader`、`IChannelByteResolver`、`ImmutableWorkDefinition`、`ChannelSet`、`ParamDefinition`、`UgcPackageRules` | 五道加载校验 + 不可变定义；原始 DTO 一律不交给运行时 |
| `.../PlacementComposer.cs` | `IPlacementComposer`、`PlacementBatch`、`PlacedInstance`、`BlockIndexEntry`、`AssetDefinitionRef`、`GeometryPart`、`OccupancyMask`、`CapabilityStatus`、`PlacementGeometry`、`OccupancyRules` | 五类几何 / 四类占用、跨块单实例、事务回滚、净空禁用能力 |

五类几何：`solid` / `walkable` / `install` / `clearance` / `anchor`。
四类占用：`solid` / `walkable` / `install` / `clearance`（`anchor` 不是占用类）。

---

## 四 已发现的契约冲突与缺件（均未代决）

1. **相机角度冲突**：`ugc-package.schema.json` 把 `assets.pitchDeg` 钉为 `60`、`yawDeg` 钉为 `0`，
   与 `art-world-v1.json` 的 **55/25** 冲突。按定版实现 `CheckCamera` 会让**每一份符合当前 schema 的包都判负**；
   这是正确行为，不得放宽。R5 需重烘资产并重钉 schema 后才可能转绿。
2. **cameraDigest 无契约位**：`ugc-package.schema.json` 没有 `cameraDigest` 字段，它现在只在 `style.json` /
   sample / `SPEC-4K.json`。`PackageCameraDeclaration.CameraDigest` 是临时载体，需 R5 决定正式归属。
3. **通道口径不一**：schema 只强制 `beauty/normal/ao/mask` 四通道；ART-PIPELINE G4 要八通道。
   骨架默认走 schema 四通道（`ChannelPolicy.SchemaRequired`），`G4Extended` 待裁决，不得静默合并。
4. **坐标表示**：`flux.placement/1` 的 `x/y/z` 是 JSON number（米），权威要求整数毫米；
   舍入规则（负数方向、银行家还是截断）**NOT ASSESSED**，`PlacementRecord` 字段已改名 `Xmm/Ymm/Zmm` 占位。
5. **版本闸**：`requires.engine` 形如 `>=2022.3.62`；`module.json` duty 写 2022.3.62t17，
   ART-PIPELINE 记录"版本钉 t17 与实装 t15 不符"，且 VERSION.md 缺失 → 一律 NOT ASSESSED，
   不得报 true。
6. **Adoption 运行时缺位**：`adoption.schema.json` 存在，但世界结算器不在这三份骨架内；
   净空/能力只做到状态判定，不做后果写入。
7. **Prefab/碰撞/导航**：禁止按 sprite alpha 自动生成 Collider；应走毫米盒 + 0.5m 通行格。
   具体 API 全部 NOT ASSESSED。
8. **.meta**：按要求未创建/未修改。新 `.cs` 的 `.meta` 由导入器生成与否 NOT ASSESSED。
9. **权威运行时数据**：D22 记录本机零份 `time.json/events.jsonl/state.json/people.json` 备份，
   R5 第①步仍为 BLOCK；本轮骨架与此阻断无关，也不得用手搓 day-1 数据绕过。
10. **G0 判据漂移（本轮实测）**：`verify-pin` 退出码 1（`tools/silicon_art_post.py`、`style.json` CHANGED；
    `judge` 另报 7 条 `plot.schema.json` added），`judge` verdict=BLOCK / pinOk=false。
    这是本任务开始前既有的状态，不是这三份 `.cs` 造成的。**不得直接 `--update` 重钉**，
    须按 G0 规定先全绿 checkpoint 并在 PROCESS-LEDGER.md 记一行。

---

## 五 验收命令与当前现状

在 `K:\Fluxgroup\FluxGroup` 下执行（本轮已实跑，结果如实记录）：

| 门 | 命令 | 当前结果 |
|---|---|---|
| G0 判据可信 | `cd world\ugc && node tools\verify-pin.mjs && node tools\judge.mjs --json --level unit` | **BLOCK**。`verify-pin` rc=1；`judge` verdict=BLOCK / pinOk=false / testOk=true / 62 组 / 45 用例 / contractOk=true。见第四节第 10 条 |
| W 世界坐标 | `python silicon-earth\tools\art_world_check.py --json --params silicon-earth\CONTRACTS\art-world-v1.json` | **PASS**：`ok=true`、`passes=16`、`failures=[]`、digest `db601ffa…`，rc=0 |
| A 资产底座 | `cd world\ugc && node tools\asset-check.mjs samples\repair-shop\assets.json` | **PASS**：`ok=true`、`passes=33`、`failures=[]`，rc=0 |
| T 团结装载 | `UgcPackageLoader` / `PlacementComposer` 实机（目标 loaded=2、fallback=0、截图） | **BLOCK**：本轮只有接口骨架，无任何运行时实现，`NotImplementedException` 占位 |
| C# 语法/类型检查（**纯 .NET，不是引擎编译**） | 在仓库外临时 classlib 中放入三份 `.cs` 后 `dotnet build` | **PASS**：0 error / 52 warning（全部是 DTO 可为 null 的 CS8618/CS8601/CS8625，属反序列化占位预期）。这**只证明语法与基础类型自洽**；缺 VERSION.md 与版本化程序集定义，**引擎编译仍 NOT ASSESSED**，不声称可在团结工程编译 |

后续（R5，非本轮）：恢复权威运行时数据 → 冻结 P0/P1 契约 → 补齐三份骨架实现 → 实机 T 门 →
A1–A10 回执。任何机位/域改动都需重算 `cameraDigest` 并重跑 W/G0。

---

## 六 合规声明

- 已写：3 份 `.cs` + 本文件。
- 未写：任何 `.meta`、`DECISIONS.md`、契约 schema、`module.json`、场景、程序集定义。
- 已做：纯 .NET classlib 语法/类型检查（0 error / 52 nullable warning）；仓库外临时目录，已清理。
- 未做：引擎编译、运行、提交（`git commit`/`git add` 均未执行）。
- 未验证：所有引擎/版本限定 API、digest 重算实现、JSON 解析行为、坐标舍入、Prefab/碰撞/导航、
  实机截图与 T 门；全部保持 NOT ASSESSED 或 BLOCK 状态。
- 既有改动（非本任务）：`DECISIONS.md` 的工作区 `subsidiaries/cph4/tools/asset_index.py` 状态来自 2026-12-05 22:49 写入的 D22 段落，
  本任务未触碰；`verify-pin` 的漂移亦先于本任务存在。
