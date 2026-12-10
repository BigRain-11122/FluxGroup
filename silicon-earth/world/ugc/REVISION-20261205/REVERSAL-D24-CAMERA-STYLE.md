# L1 翻案审查包 · D24 机位与美术风格（2026-12-05）

> 席位：创意方向（CEO + game-designer）· 技术美术（technical-artist + unity-shader-specialist）· 引擎（unity-specialist + performance-analyst）· QA/资产（qa-lead + asset-audit）· 范围估时（scope-check + estimate）· 红队（决策委员会功能席）。
> 程序正身：`silicon-earth/docs/GOVERNANCE-7X24-v1.md` §二「科学翻案」七步与 §四 L1 车道。
> **本包边界**：只研究与出具翻案包。**未改** `silicon-earth/docs/DECISIONS.md`、**未改**任何代码、**未改** `silicon-earth/world/ugc/style.json` 与契约。落板文本在 §七，供 CEO/集成席执行。

---

## 〇 一句话裁决建议

**取 B：D18/D23 机位与 `cameraDigest=sha256:db601ffa…` 全部不动；正式推翻旧「平色 HD-2D、48–64 平涂、无渐变无喷笔」风格口径，把 `silicon-earth/world/ugc/style.json` 的「厚重笔触 / 卡通 PBR / 二次元配色 / 欧美 3A 工作室固定俯视」升为风格正典，并同步改 PBR 通道与出图默认值。** 委员会均分 **B 8.87 / A 6.52 / D 5.39 / C 2.37**；红队 5 条攻击全部被回应，其中 3 条转为 B 的强制前置条件。

理由根子只有一句：CEO 说的是**「我的参考图机位和视角是错的，你后面的图要纠正和统一」**——错的是参考图，不是 D18 的 55/25。把机位改成参考图的 63/26（选项 C）等于把被判定为错的东西写进契约，是反向执行。

---

## 一 证据清单（独立证据 ≥2，逐条可复算）

| 编号 | 证据 | 路径与数值 |
|---|---|---|
| E1 | CEO 最新原话（本次任务转达） | 「我的参考图机位和视角是错的，你后面的图要纠正和统一」；新美术方向「废土轻科幻，欧美 3A 工作室游戏固定俯视角，带笔触的厚重贴图画法，卡通 PBR，配色偏二次元」；差异化「硅基世界 / 可生长 / 可参与 / 映射现实 / 高于现实」；「以前定的不对可推翻」 |
| E2 | 机位闸实测 | `K:\Fluxgroup\.codely-cli\tmp\camera-check.json`：`image.png` 1536×1536、lines=530、轴族 mean 23.28°/118.61°（n=34/17，delta 2.37/1.04）、反解 **pitch=63、yaw=26、fitError=0.23、pass=false**；对照 `repair-shop-optimized-seedream.png` 58/27 fit0.36 pass=true、`bld-repair-01-p55-x96-s42-q56.png` 51/23 fit0.36 pass=true。工具正身 `K:\Fluxgroup\FluxGroup\world\ugc\tools\silicon_camera_check.py`：EXPECTED=(20.91,119.65)、TARGET=(55,25)、模块容差 4°、CLI `--tol` 默认 6°、`invert()` 在 pitch 20–70 / yaw 0–60 **整数网格**上搜索 |
| E3 | 机位/坐标唯一参数源 | `K:\Fluxgroup\FluxGroup\silicon-earth\CONTRACTS\art-world-v1.json`：`eulerDeg{x:55,y:25,z:0}`、`orthographicSize=13`、`distanceM=44`、`viewM 46.2222×26`、`groundFootprintM.depth=31.7424`（26/sin55°）、`pxPerM=96/ppu=96/pxPerBlock=1152`、48 m=4×4×12 m、0.5/0.25/0.125 m 格、旋转仅 0/90/180/270、`preview` 恢复 55/25/ortho13 |
| E4 | 新风格锁（刚改，未入库） | `K:\Fluxgroup\FluxGroup\world\ugc\style.json`：`digest=sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`；`colorRoles 48–64/target56`、`pixelColors 96–256/target192`、明确注「旧版 56 色平涂已废止」；`edgeTreatment` = thick brush-painted / 3–5 value ramps per colour role / no baked cast shadow in base colour；`prompt.stylePrefix` 含 "Western AAA Studio-style fixed orthographic top-down view, brush-painted heavy impasto texture, cartoon PBR, anime-leaning colour palette"；`gates` minIoU 0.9 / maxBakedLightContrast 0.3 / alphaFeather≤2px / maxAssetBytes 4194304；色板 `rustEnamel #C65A2E`、`oxideTeal #4A7C82`、`animeCream #E8DCC4` 等 9 角色 |
| E5 | 旧风格口径（与新风格直接冲突） | `K:\Fluxgroup\FluxGroup\world\ugc\REVISION-20261205\ART-OPT-REPAIR-SHOP-20261205.md`：概念图 sha256 `5a1860e3aaee09b48b0b2e9ddff90d969feb56d4083fdff0504e430e435744a2`、1536² / 3,252,860 B；实测 luma≈189.7、近白 63%、bay_core 58.7% 像素<35/255、约 23,678 色、RGB 无 alpha、G4 FAIL（9.00 MiB/通道 vs 4 MB）、G5 FAIL。其 §四提示词写 **"target 56 colours within 48–64 … no gradients, no airbrush, no dither"**，Reject Checklist 又禁「粉/紫/青/霓虹绿、色数>64、任意烘焙光」。§六实跑：Seedream 路由 `doubao-seedream-5-5-261028`、task `6b142831ce3dfcf98ec578f8`，第二版仍约 24,858 色、仍有喷笔渐变与烘焙光、机位未重测 |
| E6 | 既有裁决 | `K:\Fluxgroup\FluxGroup\silicon-earth\docs\DECISIONS.md` D18（55/25 定版、连带废止 60°/yaw0、PPU192、64 m 地块）、D22（C 方案 8.45 胜；D18–D21 降级为可验件底座；M61–M85 parked；翻案条件③「ortho/域规格按 D23 被改，全部样板 digest 需重算」）、D23（ortho13 与 48 m 双定版都不改；pan 承担裁切；翻案需 CEO 明确要求"一屏看全 48 m"并接受重算 digest 与重烘） |
| E7 | 上轮群审的已投入面 | `K:\Fluxgroup\FluxGroup\world\ugc\REVISION-20261205\PANEL-VERDICT.md`：R0 pin 从 77 项扩到 **93 项**、judge 增 pin 前置、变异测试已被拦；R2 demo 改正交 55/25/13/44；R4 `judge unit` 62 组、`art_world_check.py` **16/16 PASS（digest db601ffa…）**、`asset-check` **33/33 PASS**；deferred 明列 16 套件重烘与 cameraDigest 贯通、voxel-render2/camera-sheet 60°/56° 默认值、32px/m→96px/m 迁移 |
| E8 | 证据缺口（必须披露，不掩盖） | ① 同一「参考图」两处数值互斥：E5 记 pitch≈31.33°/yaw≈44.18°，E2 记 63/26；须以 sha256 钉住图片后重跑并留存命令与输出。② `camera-check.json` 未记录本次 `--tol` 实际值（4° 还是 6°）；③ `invert()` 为整数网格，fitError 0.23/0.36 不是连续最优；④ git 状态：`silicon-earth/docs/DECISIONS.md` = **M**（D22/D23 未提交）、`silicon-earth/world/ugc/style.json` = **??**（新文件未入库），风格变更尚未走 §二.7 落板；⑤ `silicon-earth/world/ugc/contracts/ugc-package.schema.json` L66–67 仍写 `pitchDeg const 60 / yawDeg const 0`，16 件 `assets/voxel/kits16/*-p60-x96.gb.json` 同为 60/0，"统一"目前**未完成**，不得宣称已统一 |

---

## 二 待裁决问题界定（把三件事分开）

1. **机位要不要翻？** 不翻。E1 明确错的是参考图；E2 证明该图在 55/25 闸下 PASS=false；新方向「欧美 3A 工作室游戏固定俯视角」与 D18 的正交定版同向（E3/E4）。选项 C 属误读。
2. **风格要不要翻？** 要翻。E4 与 E5 在"平涂 vs 厚重笔触、无渐变 vs 3–5 档明度、56 色平涂已废止 vs target 56 平色"上互斥；二者不能并存为正典，必须有一方被 D24 限定/废止。
3. **翻的边界在哪？** 只翻**风格口径 + 颜色/通道派生 + 出图默认值**；机位、距离、正交半高、坐标、网格、48 m 域、cameraDigest、两份样板 digest **全部保留**（D22 已把 D18–D21 定为可验件底座，E6/E7）。

---

## 三 选项（2–4 个；代价与收益写清）

| 选项 | 定义 | 收益 | 代价 / 影响面 |
|---|---|---|---|
| **A** | 保持 D18 全部参数与现有 8 通道/门，**只改 style 词面**（把风格描述换成厚重笔触/卡通PBR） | 零契约改动、零 digest 重算、最快 | 假绿：E4 已写笔触与 256 像素色，E5 的 Reject Checklist 与 gates 仍禁渐变/平色优先，两套判据并存；产出的笔触图会被旧门判负，或门被改绿（违反 GOVERNANCE §五停条件）。治标不治本 |
| **B** | **保持 55/25 定版机位与 `db601ffa…` 不变**；正式推翻旧平色风格口径；以 `silicon-earth/world/ugc/style.json` 为风格正典，重定颜色角色/笔触/卡通 PBR 通道规则与出图默认值 | 直接命中 E1 两句话；cameraDigest 与 16/16、33/33 判据不动；保留 D22/D23；厚重笔触+卡通PBR 支撑「碾压 Steam 2D/三渲二」 | 中：需重写 E5 §四提示词与 Reject Checklist 中被废止条目；`tools/sd/align.py` 默认 60/48 → 55/96、`voxel-render2.mjs` yaw0 → 25；维修铺样件 albedo 与相关通道重出；新增风格门须进 pin 与变异测试。**不重烘 16 套件**（D22 R5 已 deferred） |
| **C** | 把机位改到参考图近似（≈63/26），重写 `art-world-v1.json` | 与参考图一致 | 逆 CEO 原话；`cameraDigest` 失效、`art_world_check.py` 16/16 全废、两份样板 digest 全废、16 套件×8 通道 + 引擎相机 + 测试基线 + `ugc-package.schema.json` 全改；触发 D22 翻案条件③与 D23 翻案条件；>500 积分需 CEO 确认（GOVERNANCE §三）。高代价且方向错 |
| **D** | 机位改为可配置（编辑器/工具层可调），交付预览锁 55/25 | 编辑灵活 | D18 `yawFixed/zoomFixed`、D20「预览恢复定版机位」、D23「pan 承担裁切」已经给出该能力，新增配置面是重复造面；引入漂移与假绿新面；「统一」反而被削弱。中高代价 |

---

## 四 标准与权重（**开审前固定，打分后不调整**）

从 GOVERNANCE §〇 最高目标四件套、§三「零假绿」、D22 已用四标准派生；权重合计 100%。

| 代号 | 标准 | 权重 | 派生来源 |
|---|---|---|---|
| C1 | 守最高目标与差异化四件套（硅基/可生长/可参与/映射现实高于现实）+ 美术碾压 Steam 2D/三渲二 | **30%** | GOVERNANCE §〇 上线判据与目标句 |
| C2 | 直接命中 CEO 最新原话（参考图机位错→纠正统一；废土轻科幻/欧美 3A 工作室固定俯视/厚重笔触/卡通PBR/二次元配色） | **30%** | E1；CEO 是创意方向席最终裁决者（§一） |
| C3 | 判据可信与零假绿（cameraDigest、16/16 与 33/33 可复算、G1–G5、pin + 变异测试、不靠 self-report） | **20%** | GOVERNANCE §三；E7；D22 标准② |
| C4 | 已投入一致性与返工面（D18/D22/D23、样板 digest、16 套件、引擎相机、测试基线和解） | **12%** | D22 标准③；E6/E7 |
| C5 | 时间 / 成本 / 不可逆风险（重烘、重算 digest、>500 积分闸、对外发布） | **8%** | GOVERNANCE §三「预算」；D22 标准④ |

10 分制，加权总分 Σ(分数×权重)。**C1–C5 权重在五席打分前锁定，本包未做任何事后调权。**

---

## 五 逐席打分（各席独立；同一固定权重）

记号：`(c1,c2,c3,c4,c5) → 加权总分`。席位按 GOVERNANCE §一与 `PANEL-VERDICT.md` 抬头的到场席。

| 席位 | A | B | C | D |
|---|---|---|---|---|
| 创意方向席 | (7,6,4,10,9)→**6.62** | (9,10,8,8,7)→**8.82** | (4,2,2,1,1)→**2.40** | (6,5,5,7,6)→**5.62** |
| 技术美术席 | (7,6,3,10,9)→**6.42** | (9,10,9,8,7)→**9.02** | (4,2,2,1,1)→**2.40** | (6,5,4,7,6)→**5.42** |
| 引擎席 | (7,6,4,10,9)→**6.62** | (9,10,8,9,7)→**8.94** | (4,2,2,1,1)→**2.40** | (6,5,4,6,6)→**5.30** |
| QA/资产席 | (7,6,3,10,9)→**6.42** | (9,10,8,8,7)→**8.82** | (4,2,1,1,1)→**2.20** | (6,5,4,7,5)→**5.34** |
| 范围估时席 | (7,6,4,10,9)→**6.62** | (9,10,8,8,7)→**8.82** | (4,2,2,1,1)→**2.40** | (6,5,4,7,5)→**5.34** |
| 红队席 | (7,6,3,10,9)→**6.42** | (9,10,8,8,7)→**8.82** | (4,2,2,1,1)→**2.40** | (6,5,4,7,5)→**5.34** |
| **委员会均分** | **6.52** | **8.87** | **2.37** | **5.39** |

逐席依据（只写驱动分数的数值事实）：

- **创意方向席**：B 的 C2=10 因为「欧美 3A 工作室固定俯视」与 E3 的正交 55/25 同向且 E4 已写进 `stylePrefix`；C 的 C2=2 因为违反 E1 字面；D 的 C2=5 因为 CEO 没要求可配置，且 D18 `follow.yawFixed/zoomFixed=true` 已是锁。
- **技术美术席**：B 的 C3=9 高于他席，因为 B 保留 `db601ffa…` 与 16/16（E7）而把改动限制在 E4 的通道与 `align.py` 60/48→55/96、`voxel-render2` yaw0→25；A 的 C3=3 因为 E4 与新笔触门和 E5 的 Reject Checklist 并存必生假绿。
- **引擎席**：B 的 C4=9，因为不动 `art-world-v1.json` 的 `eulerDeg/orthographicSize/distanceM` 与两个团结工程相机；C 的 C4=1 要重建相机并重烘 16 套件×8 通道。
- **QA/资产席**：B 的 C3=8 是**条件分**——新增风格门必须进 `verify-pin.mjs` 93 项并过变异测试，否则该席改判 BLOCK；C 的 C3=1 因为 16/16 与 33/33 基线同时失效。
- **范围估时席**：A 的 C5=9（最省）；B 的 C5=7（中，重出样件）；C 的 C5=1（触发 >500 积分闸与 D22/D23 重算）；D 的 C5=5（新配置面+新门禁）。
- **红队席**：分数按"被攻击后仍站得住"给，B 的 C3=8 待 §六攻击回应闭环后才生效；A 的 C3=3 因假绿风险不可回应。

---

## 六 红队攻击首选方案 B（必做）与回应

| # | 攻击 | 证据 | 回应 / 处置 |
|---|---|---|---|
| R1 | 「CEO 说『以前定的不对可推翻』，B 只换风格不换机位，是不是没翻？」 | E1 字面 | **不成立**。E1 点名的"错"是**参考图的机位和视角**，并要求"后面的图纠正和统一"；D18 的 55/25 恰是纠正目标，E2 证明参考图 63/26 在闸下 FAIL。被推翻的是 E5 的平色风格口径，不是机位。 |
| R2 | 「改 style + 通道 = 变相改判据，会造假绿」 | GOVERNANCE §五；E7 pin 93 项 | **部分成立 → 转硬条件**。B 不得放宽任何既有门：`minIoU≥0.9`、`maxBakedLightContrast≤0.3`、`alphaFeather≤2px`、`maxAssetBytes≤4,194,304` 全部保持；新增"笔触在 50% 缩放下可辨/每色角色 3–5 档、像素色≤256、色角色 48–64"门必须写入 pin 93→>93 项并过变异测试；否则 B 自动降为 A 并上报。 |
| R3 | 「E4 和 E5 两个正典并存，B 没说废谁」 | E4「旧版 56 色平涂已废止」vs E5「no gradients, no airbrush」 | **成立 → 转硬条件**。D24 必须点名 E5 §四提示词中的平色/无渐变/`target 56 colours` 与 Reject Checklist 中相应条目为"被 D24 限定/废止"，仅保留其几何、55/25 机位、通道派生、净空与 alpha 要求。不点名就不算翻案完成。 |
| R4 | 「E2 里 PASS 的图其实不是 55/25：58/27 与 51/23 只落在 ±4 容差内，且 `--tol` 未记录、反解是整数网格」 | E2：`fitError 0.36`、`invert()` 整数步长、JSON 无 tol 字段 | **成立 → 转硬条件**。B 的新样件必须同时输出 `pitchDeg/yawDeg/fitError/tol/工具版本/图片 sha256`；`|pitch−55|>4` 或 `|yaw−25|>4` 判负，禁止只看 PASS 字样。E8① 的 31.33/44.18 vs 63/26 冲突须先以 sha256 钉图重测。**该冲突不影响本裁决方向**：无论错值是 63/26 还是 31/44，参考图都不是 55/25，E1 已判其错。 |
| R5 | 「16 套件仍是 60/0，B 凭什么说统一了？」 | E8⑤：`ugc-package.schema.json` L66–67、16 件 `kits16/*-p60-x96.gb.json` | **成立但不可在本轮解决**。D22 已把 16 套件重烘与 cameraDigest 贯通列入 R5 deferred；B 只承诺"新出图/新样件按 55/25 + 厚重笔触统一"，**不得**宣称全仓资产已统一。D24 要写明这一诚实边界，并把 60/0 遗留列入 R5 清单。 |

**结论**：B 得票最高且 5 条攻击均被回应，其中 R2/R3/R4 转为 B 的强制前置条件，R5 转为对外表述约束。按 GOVERNANCE §二.5，B 胜。

---

## 七 裁决建议（明确）

**裁决：取 B，按下列 D24 草案落板；落板由 CEO/集成席执行，本包不代写 `DECISIONS.md`。**

### D24 草案文本（供直接采用）

> **D24 机位维持定版、平色风格口径被推翻（2026-12-05，L1 翻案包 `silicon-earth/world/ugc/REVISION-20261205/REVERSAL-D24-CAMERA-STYLE.md`）**
> CEO 原话「我的参考图机位和视角是错的，你后面的图要纠正和统一」，并给定新美术方向「废土轻科幻、欧美 3A 工作室游戏固定俯视角、带笔触的厚重贴图画法、卡通 PBR、配色偏二次元」。
> 1. **D18/D23 机位与坐标定版不被推翻**：`art-world-v1.json` 的 `eulerDeg{55,25,0}`、`orthographicSize=13`、`distanceM=44`、`46.2222×26 m` 视口、`cameraDigest=sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a` 全部继续有效；参考图反解 63/26（`camera-check.json`, pass=false）按 CEO 判定为错图，不作为参数源。
> 2. **推翻旧平色风格口径**：`REVISION-20261205/ART-OPT-REPAIR-SHOP-20261205.md` §四中的 "target 56 colours within 48–64…no gradients, no airbrush, no dither" 及 Reject Checklist 中对应的平色/禁渐变条目被本件限定；其几何骨架、55/25 机位、通道派生规则、净空与 alpha 要求继续有效。
> 3. **风格正典 = `silicon-earth/world/ugc/style.json`**：48–64 色角色（每角色 3–5 档明度、像素色≤256）、厚重笔触、卡通 PBR（镜面克制）、二次元向色板；albedo 只给基色+笔触，光与 AO 仍走独立通道。
> 4. **既有门不降**：`minIoU≥0.9`、`maxBakedLightContrast≤0.3`、`alphaFeather≤2px`、`maxAssetBytes≤4,194,304`；新增笔触/色档门须进 `verify-pin.mjs` 并通过变异测试。
> 5. **出图默认值同步**：`tools/sd/align.py` 60/48 → 55/96；`voxel-render2.mjs` yaw0 → 25；交付预览恒 55/25/ortho13。16 套件 60/0 遗留按 D22 R5 deferred，不得宣称已完成统一。
> 6. **旧 Dxx 标记**：D18 不动；D22 继续有效（D24 不触发其翻案条件③）；D23 继续有效（未改 ortho/域）；本件只推翻上述风格口径。
> 7. **翻案条件**：见本包 §八。

### 执行清单（各车道，均须留命令与输出；本包不代执行）

- **L3 技术美术**：按 E4 重出维修铺 albedo + 独立 normal/ao/mask/material/emissive/depth；新样件过 `silicon_camera_check.py`（记录 pitch/yaw/fitError/tol/sha256）与 `art_world_check.py`（16/16、digest `db601ffa…` 不变）。
- **L4 引擎**：确认两个工程相机仍为 55/25/ortho13、PPU96；**不改** `art-world-v1.json`。
- **L5 批产**：改 `align.py` 与 `voxel-render2.mjs` 默认值；不启动 16 套件全量重烘（D22）。
- **L6 QA/资产**：新风格门进 `verify-pin.mjs`（93→>93 项），跑变异测试；`judge unit` 62 组、`asset-check` 33/33 不降覆盖。
- **CEO 闸**：若任一动作触发 >500 积分、不可逆或对外发布，按 GOVERNANCE §二.5 / §三停下取 CEO 一句话；本包未评估任何真金任务。

### 落板状态（诚实披露）

本次审查时 `git status`：`silicon-earth/docs/DECISIONS.md` = **M**（D22/D23 未提交）、`silicon-earth/world/ugc/style.json` = **??**（新文件未入库）。风格已经改在文件里但**尚未走翻案程序**，属"悄悄改"的边沿；D24 落板 + 提交是补齐程序的最低要求。

---

## 八 翻案条件（D24 自己什么情况下被翻回）

任一成立，L1 车重开且需 CEO 一句话：

1. **CEO 书面改口**：明确「按参考图 63/26 做」或给出新的目标 pitch/yaw → 重开选项 C，触发 D22 翻案条件③与 D23 重算，全部样板 digest 与 16 套件×8 通道重做。
2. **机位闸两次失败**：新样件重出两轮后仍 `|pitch−55|>4` 或 `|yaw−25|>4`，或 `fitError>0.36`（E2 实测基线）→ 暂停 B，退回 A 并上报，禁止用"PASS 字样"掩盖数值。
3. **判据被改绿**：新增风格门未进 pin，或变异测试下 `judge` 仍 PASS、`verify-pin` rc≠0 → 按 GOVERNANCE §五立即停，B 作废，回到 E5 旧口径并追责。
4. **风格在实机上不可读**：厚重笔触在 50% 缩放或 256² 缩略图下丢失剪影/记忆钩（E4 `detailDensity` 要求），或 A1–A10 真人验收中玩家无法一眼指认"待修物+空槽位+可走路径"（E5 §二叙事判据）→ 局部回退该资产的笔触档，机位不动。
5. **成本越闸**：B 的实际执行报价 >500 积分或需对外发布 → 未经 CEO 确认不得执行；若确认后仍超预算，重开选项 A。
6. **证据冲突坐实**：E8① 以 sha256 钉图重测后，若 63/26 与 31.33/44.18 分属**同一张**参考图且测量方法不可复算 → 该图整体判为不可作机位证据，D24 第 1 条改由 CEO 直接指定目标角。

---

## 九 复算入口（供审阅者自验，不需重跑本包）

```
# 机位闸（E2）
python K:\Fluxgroup\FluxGroup\world\ugc\tools\silicon_camera_check.py <image> --tol 4 --json <out.json>
# 参数源（E3）
K:\Fluxgroup\FluxGroup\silicon-earth\CONTRACTS\art-world-v1.json
# 风格正典（E4）
K:\Fluxgroup\FluxGroup\world\ugc\style.json
# 旧风格口径（E5）
K:\Fluxgroup\FluxGroup\world\ugc\REVISION-20261205\ART-OPT-REPAIR-SHOP-20261205.md
# 翻案程序（E6/E7）
K:\Fluxgroup\FluxGroup\silicon-earth\docs\GOVERNANCE-7X24-v1.md §二
K:\Fluxgroup\FluxGroup\silicon-earth\docs\DECISIONS.md D18/D22/D23
```

生成：2026-12-05 · L1 翻案审查席 · 证据以文件路径与实测数值为准，不以 self-report 为准。
