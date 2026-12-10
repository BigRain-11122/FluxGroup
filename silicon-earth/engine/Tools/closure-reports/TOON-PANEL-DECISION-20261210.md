# 卡通 PBR 渲染 · 四路调研 + 专家团裁决 + 开工交付（2026-12-10）

> 用户令：「全面调研以后，拉起所有专家，给我开工」。本文是一整个面：调研结论 → 专家团打分 → 裁决 → 本轮已开工产物 → 未验证项 → 下一步。
> 项目定性（CEO 令）：3D 俯视角正交 · 卡通风格化 PBR · URP · 团结引擎。不做 2D。

## 一、四路调研结论（全在实现里，不靠记忆复述）

| 路 | 决定性发现 |
|---|---|
| 场景美术 | **没有可交付的真实首街**：FirstStreet 只 2 张地砖；SiliconEarth_Main 是地形/水容器无建筑；48 件街景只在 `UgcStreetProof.cs` 内存拼装、未存场景；Showcase 76 文件零首街定妆图 |
| 法务 | **POLYGON 48 包 4.19GB 是 Reference 禁入 Steam 包**（Synty L1 淘宝转售红线）；`engine/Assets/Art/PolygonToon/` 有 303 个违规衍生材质待清 |
| shader | 12 支体系完整；NPR v2 五函数**仅 RimG 真接线**，RampLUT/Matcap/Dither/AnisoSpec 零调用（上轮误报"已落 Core"，本轮纠正）；TriplanarUV 也零调用；`_SiSeasonTint`/`_SW_Fog*` 天气断链；三支水体重复；2615 材质中 1811(69%) 仍 URP/Lit |
| 性能 | 变体闸失守（taxonomy ≤768，但 `SiShaderVariantBudget` 硬门 8192/32768 让 Ground 23048 判 PASS）；1440p60 零真机采样；`SiToonVerifyAll` 回执停 shaders=7 而源码 9 支；5 个 URP 资产共用 1 renderer 且 GUID 无 meta |
| 差距纠偏 | 14 能力面清单是 12-08 快照，Gamma/描边/后处理/NPR v2 已闭环，**勿当待办**；水体方向错（对标 SW2 波高 0.1/陡度 0/波数 2/平面反射默认关，我方 0.3m/0.5） |

## 二、专家团打分裁决（jev_ask，四席）

| 席 | A 真实街角 | B NPR效果 | C 天气水体 | D 工程地基 | 立场 |
|---|---|---|---|---|---|
| 美术总监（视觉说服力） | **0.92 压倒** | 低 | 低 | 0.01 | "零张首街定妆图，shader 再好也无说服力" |
| 技术（编辑器占用下可静态自验） | 中 | 中 | 低 | **0.63 最高** | "能做"≠"该做" |
| 风险（法务/返工） | 0.10 低 | 0.09 | 0.03 | **0.78 最高** | POLYGON 禁入包让堆 shader 踩雷 |
| **总控裁决** | **A 主攻 0.69** | 0.01 | 0 | D 次 0.30 | 先有真实街角，D 待编辑器空闲并行 |

**翻案条件**：若编辑器空闲窗口出现，立即并行 D 的真编译闸（`SiToonVerifyAll`/`SiToonPostContract`）；若 CEO 只要工程健康不要视觉，翻为 D 主攻。

## 三、本轮已开工产物（DONE · 静态闸绿）

### 3.1 街角生产场景构建器
- `engine/Assets/Editor/SiStreetCornerBuilder.cs`：幂等，从 `CONTRACTS/art-world-v1.json` 读定版机位（orthographic / euler 55,25,0 / orthoSize 13 / PPU96），用**自研 kits16 全部 16 件**（shop-corner/repair/house-gable/sign-standing/lamp-street/tree-street/mechanic-fine/…/四种 ground），19 个摆件，保存 `Assets/Scenes/StreetCorner.unity`，写回执 `street-corner-receipt.json`。
- **法务硬门内置**：`CountPolygonRefs` 断言场景内 `_External` 引用数=0，否则 FAIL。
- **诚实声明**：beauty 图是 voxel-render2 烘焙成品，SpriteRenderer 直接呈现正交构图；**不冒充 SiliconToon PBR**（PBR 验证由独立 proof 负责）。

### 3.2 静态闸 `engine/Tools/verify_street_corner.py`
- **19 项全 PASS**：C# 结构 / 机位契约一致 / 无透视相机 / 19 摆件 / 16 件 kits beauty 全存在 / POLYGON 零引用 / 幂等 / 回执 / PPU96 / 无假绿声明。

## 四、未验证（诚实列出，不得当绿）

| 项 | 原因 | 复验动作 |
|---|---|---|
| **场景真生成** `StreetCorner.unity` | 编辑器被并行 water 线占用（10 Tuanjie + 25 ShaderCompiler + ILPP 1），CANON 禁开第二实例 | 编辑器空闲后 `-executeMethod SiStreetCornerBuilder.RunBatch -logFile Logs/corner-build.log` |
| C# 真编译 | 同上 | 同上，看 `CS_ERRORS=0` |
| 首街定妆图（四相位） | 依赖场景先生成 | 场景生成后 `SiToonPostProof` 同机位截图 + MAD/亮度回执 |
| NPR v2 四函数真接线像素证据 | RampLUT/Matcap/Dither/AnisoSpec 零调用（本轮纠偏） | B 方向（本轮裁决不做，留档） |

## 五、下一步（按裁决顺序）

1. **等编辑器绿窗口** → 跑 `SiStreetCornerBuilder.RunBatch` 生成场景 + 回执（A 闭环）。
2. 场景生成后 → `SiToonPostProof` 出首街四相位定妆图，人眼过审替换"两面墙"proof。
3. D 次方向并行：`SiToonVerifyAll.Run`（9 支）+ `SiToonPostContract.Run` 重跑过期闸；变体预算口径对齐 taxonomy。
4. 后续波次（本轮不做）：B 把 NPR v2 四函数接线 + 出 ramp/matcap 贴图；C 天气断链 + 水体合并。

## 六、交付地址（完整绝对路径）

- 裁决与交付全文：`D:\FluxGroup\silicon-earth\engine\Tools\closure-reports\TOON-PANEL-DECISION-20261210.md`
- 街角构建器：`D:\FluxGroup\silicon-earth\engine\Assets\Editor\SiStreetCornerBuilder.cs`
- 静态闸：`D:\FluxGroup\silicon-earth\engine\Tools\verify_street_corner.py`
- 调研全文（记忆）：`D:\FluxGroup\silicon-earth\.codely-cli\memory\topics\toon-render-research-20261210.md`
