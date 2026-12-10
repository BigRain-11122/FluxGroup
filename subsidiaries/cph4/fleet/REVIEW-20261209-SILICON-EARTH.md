# 硅基宇宙条线·全量审查 v1（2026-12-09）

> 方法：三路独立审查（结构治理 / 引擎完整性 / 业务贴合）+ 主控机检复核。
> 原则：每条结论必须能被 `git`/磁盘命令复算；复核不了的写进「未验证」。
> 本件只列问题与修法，不做修改动作；修完在 §七 记收口。

---

## 一、结论摘要

| 档 | 条数 | 一句话 |
|---|---|---|
| P0 | 5 | 引擎「独立仓」是假的；新机 clone 编译必红；UGC 契约两头没有产线；5 机并行实际 1 机；本轮我自己的批量替换造成两处污染（已修） |
| P1 | 6 | engine_guard 未接闸且有幽灵路径；交付地址无 schema；机器可用性双真源；archive 仍在跟踪面；命名闸在搬迁上误报；UGC 无构建回执 |
| P2 | 3 | `.codely` 噪声；docs/archive 与外部资产边界；数字口径三处不一致 |

---

## 二、P0（会导致断链 / 假绿 / 假并行）

### P0-1　`silicon-earth/engine` 不是独立仓，但有三份文档说它是

- 证据：`Test-Path silicon-earth\engine\.git` = **False**；`git ls-files silicon-earth/engine` = **1975 件**（全部进主仓 main）。
- 矛盾：`MACHINES-v1.json`、`GIT-GOVERNANCE-v1.md` §二、`SILICONVERSE` 仓描述都说「engine 归传家宝唯一持有/唯一写者」；但 engine 的提交走主仓 main，而 main 的推送者只有公司生产力机 → **传家宝有写权无推权**，一提交就要跨机合。
- 影响：机队协作接口不存在；「engine 单实例」只是口头约束。
- 修法（二选一，需 CEO 拍板）：①把 engine 拆成真独立仓（`SILICONVERSE` 恢复在役，主仓删 `silicon-earth/engine`，只留接口契约）；②承认 engine 属主仓，改文档与写者矩阵，并把「谁开编辑器」写成主仓内的锁文件。

### P0-2　asmdef 引用被 gitignore 的程序集 → 新机 clone 编译必红

- 证据：`Assets/SiliconWeather/Integrations/Cozy/SiliconEarth.Weather.Cozy.asmdef` 引用 `DistantLands.Cozy.Runtime`；该程序集在 `Assets/_External/...`（ThirdParty/StylizedWater2、MK 同理）。
- 证据：`silicon-earth/engine/.gitignore:29` = `Assets/_External/*`（实测 check-ignore 命中）。
- 影响：除本机外任何机器拉下来，asmdef 悬空 → 编译失败 → 「5 机并行」从第一步就不可能。
- 修法：把**第三方程序集与其源码**从 `_External` 移出到可入库面（如 `Assets/Vendor/`，只忽略示例/贴图/模型等大件），或对每个 vendor 程序集写 `link.xml`/asmdef 引用 `Assembly-CSharp` 降级方案；先把 Cozy/SW2/MK 三个必须编译的包单独入库。

### P0-3　UGC 契约齐全，但「prefab 源 → AssetBundle → StreamingAssets」这条产线不存在

- 证据：契约侧 `silicon-earth/CONTRACTS/ugc-package.schema.json` v1.1 + `tools/ugc_package_check.py`（带 `--selftest` 负控，实测 PASS）；运行时侧 `UgcPackageLoader.cs` 约定 `StreamingAssets/ugc/<id>/<version>/<id>`。
- 证据：`silicon-earth/engine/Assets/StreamingAssets` 实测只有 `opportunities-view.json`，**零个 ugc 包**。
- 证据：`world/ugc` 实测 1498 文件 / 166 MB 素材，全在 git 里，却没有任何一条进得了引擎。
- 影响：这就是「硅基宇宙条线乱」的根：内容做了很多，到不了屏幕；且 `entry` 字段写的是 `Assets/...prefab` 源路径，与 loader 读的产物路径是两套坐标系。
- 修法：写 `silicon-earth/world/ugc/IMPORT-TO-ENGINE-v1.md`（源→打包→落位→回执四步）+ `tools/ugc_build_receipt.py`；**没有 rc=0 回执的包不得进 StreamingAssets**。这是本线最高优先级的产线补齐。

### P0-4　「5 台机并行」当前等于 1 台机

- 证据：`silicon-earth/PLAN.json` machines：公司生产力机 `available:true`；传家宝 `available:false / FLEETLINK-DOWN`；小钢炮 `PAUSED-BY-CEO`；MacBook `ACTIVE-READONLY`；算力大脑 `NOT-INSTALLED`。
- 证据：`dispatch_note` 自述「19 个模块今天全部落在公司生产力机」，`limits.one_machine_serial` 规定同机串行。
- 影响：m-w1/w2/w4 挂在 PAUSED 的小钢炮、m-r1/r2 挂在未装机的算力大脑 → 5 个模块**假在飞**。
- 修法：把机器可用性收敛成单一真源（见 P1-3），派卡前先过 `fleet_ready` 闸；不可用机器上的模块必须显式标 `blocked_on: <机器>`，不许显示在飞。

### P0-5　本轮我自己的两处污染（已修，但必须入册当判例）

1. **批量替换误伤契约标识**：`ugc/ → world/ugc/` 把 `silicon-earth/ugc/1` 改成了 `silicon-earth/world/ugc/1`（`UgcManifest.ApiConst`、schema const、测试、工具、样例共 28 文件 51 处）。已裁定为 `ugc/v1` 并修回（commit 312bc73）。
2. **首轮改写未剪枝嵌套仓 + 跑在旧索引上**：误改 BigLife 10410 件、BigCompute 310、BigDomain 427（已用 `git diff -G"注入前缀"` 精确回退）；另一次因 `git ls-files` 仍是旧路径，800 个文件被静默跳过、白跑一轮。
- 判例：①任何批量路径改写，先剪「目录自带 `.git`」的子树；②改写必须在搬迁完成、索引刷新之后；③改完必须跑一次「引用目标是否实存」的全仓扫描（本次这条扫描抓出了上面的 P0-5.1）。

---

## 三、P1（会导致返工 / 误判）

| # | 问题 | 证据 | 修法 |
|---|---|---|---|
| P1-1 | `engine_guard.py` 不在 pre-commit 六闸里，且 `OWNERS.json` 已有幽灵路径（`engine/subsidiaries/cph4/tools/` 等），要求的分支 `engine-baseline` 不存在 | `pre-commit` 的 `for g in` 只列 6 项；`git branch -a --list *engine*` 为空 | 建基线分支 → 接成第七闸 → `--owners` 归零 |
| P1-2 | 「交付件必须给绝对路径」只有一句话，没有 schema/模板 | `FILE-MANAGEMENT-v1.md` §五、`CODELY.md` §四.3 | `DELIVERY-v1.schema.json`（`absolute_path` + `file_url` 两必填），`deliver.py` 校验 |
| P1-3 | 机器可用性双真源：`PLAN.json.machines[].available` 与 `MACHINES-v1.json` 各写一份，会漂 | 二者的 available/状态字段表述不一致 | 定 `MACHINES-v1.json` 为唯一真源，`PLAN.json` 只引用 |
| P1-4 | 归并产生的 `docs/archive/ugc-dup-20261209`（66 件）仍在主仓跟踪面，且内部引用已失效 | `git ls-files` 命中；`PLAN-v2.md` 指向 `world/ugc/world/`（不存在） | 归档件移出跟踪面（`docs/archive` 进 gitignore）或加「归档不改」豁免 |
| P1-5 | 命名闸在**批量搬迁**上系统性误报（41 处全是既有内容），只能靠 `--no-verify` + 令注 | 本次两次搬迁实锚 | 闸加「纯移动/整树搬迁」豁免：staged 里 rename 数 > N 且内容相似度 ≥95% 时跳过 |
| P1-6 | UGC 无构建回执，`UgcBuildWindow.cs` 是手动菜单项，无 rc、无产物校验 | 见 P0-3 | 构建器落 `receipts/`，`deliver.py` 校验 |

---

## 四、P2（洁癖项，不影响正确性）

1. `.codely/`（CLI 工具输出）每次会话自动重生，已 gitignore，删了会回来——属工具行为。
2. `_Archive/VoxelForge` 自带 asmdef，Unity 会编译它；目前无引用（运气），建议移入 `_External` 或加 `UNITY_EDITOR` 守卫。
3. 数字口径三处不一致：`world/ugc` 实测 1498 件 / `CODELY.md` 记 1460 / CEO 记忆 1362 —— 需一次实测对账后统一。

---

## 五、最值得先做的三件（按投入产出）

1. **焊死 UGC 产线**（P0-3）：一页流程 + 一个回执工具，把「1498 件素材 ↔ 引擎 0 个包」这条断链接上。这是「乱」的直接病根。
2. **让新机 clone 能编译**（P0-2）：先把必须编译的三个 vendor 程序集挪出 `_External` 入库。否则任何并行都是空话。
3. **给 engine 定性**（P0-1）：独立仓 or 主仓子目录，二选一写进正典；顺带把 `engine_guard` 接成第七闸（P1-1）。

---

## 六、未验证（诚实列出）

- **Unity 打开后是否零红**：本次只做静态检查，没开编辑器；搬迁后需一次「打开 → 全量重导入 → Console 零红」的实机验证。
- **第三方许可**：`_External/SOURCES.md` 里 GUI / Shader / VFX / Water / MK-Toon 五项仍标「待补」。
- **世界推进双写风险**：`advance.py` 与 `m-w2-clock` 的写入无跨机租约（只有任务板锁），本次未做并发实测。

---

## 七、收口记录

| 日期 | 项 | 处置 | 证据 |
|---|---|---|---|
| 2026-12-09 | P0-5.1 接口标识被路径替换误伤 | 定为 `ugc/vN` 并全仓修回 | commit 312bc73，ugc_package_check --selftest PASS |
| 2026-12-09 | pre-commit 顶层白名单仍是旧 17 项 | 改为两线白名单 | 同上 commit，提交时不再报 `subsidiaries` 白名单外 |
| 2026-12-09 | **P0-6 自媒体线 0 件入库**（`subsidiaries/media` 整目录被 ignore，cangku 台账一起被吞） | `.gitignore` 改 `subsidiaries/media/*` + 三条否定；cangku 5 件已恢复跟踪 | `git ls-files subsidiaries/media` 由 0 → 5；`check-ignore` 命中否定行 |

---

## 八、治理审查并入（第二路，已抽样复核）

| 档 | 问题 | 复核证据 | 状态 |
|---|---|---|---|
| P0 | 自媒体线 0 件入库（见 P0-6） | `git ls-files subsidiaries/media` = 0；`check-ignore` 命中 `subsidiaries/media/` | **已修** |
| P0 | engine 写者与主仓写者名单矛盾（bm-c 有写权无推权） | `GIT-GOVERNANCE-v1.json` main.writers=[bm-a,bm-m-1]；engine holder=bm-c；engine 1975 件在主仓 | 待裁决（同 P0-1） |
| P1 | 正典里 `Tools`/`skills`/`agents` 三个路径磁盘不存在，闸只记警 → 永远绿 | `Test-Path` 全 False（真实路径已带 `subsidiaries/cph4/` 前缀） | 待修：修 JSON + 闸加 `--strict-paths` |
| P1 | `subsidiaries/compute`、`subsidiaries/domain` 无 README、未登记 | `Test-Path .../README.md` = False；SUBSIDIARY-DIRS 仅 4 条 | 待补 |
| P1 | writers/readonly 是死数据，无任何机检 | `git_gov_check.py` 全文无 `writers` 引用 | 待修：pre-push 校验推送者 |
| P1 | bigmoney 唯一写者 bm-b 处于 PAUSED → 该仓无人可推 | `GIT-GOVERNANCE-v1.json` writers=[bm-b]；机器状态 paused_by_ceo | 待 CEO 放行或设代写者 |
| P1 | 「历史不改」glob 把活账本一起冻结 | glob `docs/orders*`/`decisions*` 命中活文件 | 待收窄为 `*-archive*` |
| P1 | naming 豁免用子串匹配，`gaming/`、`media/` 整线放过 | `naming_check.py` EXEMPT 含两条整线 + `e in rel` | 待改严格前缀 |
| P1 | pre-commit 缺 python 时 fail-open（两道闸静默消失） | 读脚本文本确认 `else echo SKIP` | 待改 `exit 1` |
| P1 | hooksPath 未纳入机检；大件闸只看 HEAD 一提交 | `git_gov_check.py` 仅 `isfile(pre-commit)`；大件判据 `diff-tree HEAD` | 待补 |
| P2 | `--check` 吞掉 warns；分支不符即 continue 跳过其余判据；doc_map 里 `cph4` 死代码 | 读源码确认 | 待修 |

---

## 九、引擎侧审查并入（第三路，已回）

### 9.1 P0（新发现 2 条，比原 P0-2 更严重）

| 档 | 问题 | 证据 | 修法 |
|---|---|---|---|
| **P0-7** | **已入库的场景/预制体/材质引用着被忽略的资产** → 新机 clone 后丢引用、粉材质 | 逐 GUID 比对：`Assets/Scenes/UgcStreetProof.unity` → 20 个 POLYGON prefab；`SiliconEarth_Main.unity` → `_External/Vendor/ThirdParty/VFX/COZY/…/Cozy Weather Sphere.prefab`；`Art/CharacterPipeline/Hero_Toon.prefab` → 732 处 POLYGON；**191 个 tracked `.mat`** 共 243 处引用 POLYGON 贴图 | 三选一：①把进构建的 POLYGON/Cozy 最小子集拷进 `Assets/` 入库；②场景改用自研 SiliconToon 资产；③把 `_External` 从忽略区放回（体积不允许） |
| **P0-8** | **`Assets/UGC/Catalog/polygon-catalog.json` 4130 条路径全指向 Reference（被忽略）**，与自家「Reference 禁引用」规则直接冲突；消费方是 UGC Editor 五个脚本 | 见 `polygon-catalog.json:2` 起；`PolygonModuleCatalog.cs:12`、`Editor/PolygonCatalogueBuilder.cs` 等 | catalog 改指向入库资产，或明确标「仅本机探针数据」并从 git 移除 |
| P0-2 补充 | COZY 是**编译期硬依赖**：`SiliconEarth.Weather.Cozy.asmdef` 引 `DistantLands.Cozy.Runtime`，该程序集只在 `_External/Vendor/ThirdParty/VFX/COZY/…/Runtime`（133 .cs 全被忽略）；`SiCozyDriver.cs`、`SiAtmosphereSetup.cs`、`SiAtmosphereShots.cs` 直接引用其类型、无 `#if` 包裹 | 同上 | 最少可编译集（.cs+asmdef+必需 .meta）入库，或改条件编译 |

### 9.2 P1（引擎侧）

| # | 问题 | 证据 |
|---|---|---|
| 9-1 | 工程自带干净构建闸**现在就是红的** | `python Tools/verify_clean_build.py` → `G1_TRACKED=1975 FORBIDDEN_HITS=14`（`SiliconToon/Showcase/Polygon/polygon_*.png` 等）、`G2_BUILD_PATH_HITS=116`，退出码 1 |
| 9-2 | `Assets/_External` = **7.45 GB / 191,672 文件**塞在 Assets 里（POLYGON 4.19 GB、GUI 2.46 GB），Library 已 18.61 GB | 实测体积；每次全量重导入成本不可控 |
| 9-3 | 搬迁后无「tracked asmdef 不得引用 `_External` 程序集」的闸；除 Cozy 外 currently 无引用（MK 8 个 asmdef、SW2 2 个 tracked 侧零引用） | 建议加 CI 检查 |

### 9.3 P2（引擎侧，可顺手清）

- `Assets/Editor/ProjectReorgPlanner.cs` 搬迁映射表过时，且 `CreateFolder("Assets","_Reference")` 兜底会在 Apply 时**重建旧目录**。
- `UrpQualitySetup.cs` / `VoxelForgeCompileProbe.cs` 指向 `Assets/VoxelForge/…`（实际在 `_Archive`，也被忽略）。
- Build Settings 只登记 2 个场景（Map_01 / FirstStreet），主场景 `SiliconEarth_Main.unity` 未登记。
- `_External.meta` 与四个子目录 meta 缺失（无害但每次 clone 会变）。
- `.gitignore` 残留 3 条旧路径：`Assets/MK/`、`Assets/StylizedWater2/`、根 `silicon-earth/engine/Assets/Probe3D/`。
- `MK.Toon` 8 个 asmdef 对应 **0 个活动 .cs**（34 个 `.cs.bak`）、GUI 包 23 个 `.cs.bak` → 只能当参考，须写进 SOURCES.md 用途栏。

### 9.4 引擎侧未验证（重要）

- **团结的 GUID 是加密 base64**（912 个 tracked `.meta` 全是 64 字符），场景体里是 hex32，两套不可比；所以「引用断链」只验了「tracked → `_External` 明文 hex」这一个方向。
- 未开编辑器、未构建、未跑测试：**Missing Script 计数、场景加载丢引用数、Shader 编译结果**都拿不到。
- 结论：搬迁后必须做一次「打开引擎 → Reimport All → Console 零红 + 逐场景 MissingScript 计数回执」，否则 P0-7/P0-8 是否真断只有那一步能定。