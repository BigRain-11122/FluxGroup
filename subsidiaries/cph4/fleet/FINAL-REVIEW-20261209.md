# 终版审查（云 + 本地 + 正典三面）v1 · 2026-12-09

> 目的：定版前最后一次对齐。每一行都可复算；裁定分 GO / GO-WITH-DEBT / NO-GO。
> 本件只出裁定与最小动作，不替代 `REVIEW-20261209-SILICON-EARTH.md`（那是问题清单）。

---

## 一、云端 ↔ 本地 对齐（实测）

| # | 仓 | 云端体积 | 默认分支 | 最后推 | 本地 ↔ 远端 | 脏件 | 裁定 |
|---|---|---|---|---|---|---|---|
| 1 | FluxGroup（主仓） | 450 MB | main | 12-10 | **0/0** | 0 | GO |
| 2 | BigCompute | 113 MB | main | 11-17 | **0/0** | 0 | GO-WITH-DEBT（11-17 后再无推进） |
| 3 | BigDomain | 89 MB | main | 11-29 | **0/0** | 0 | GO |
| 4 | Biglife | 250 MB | main | 12-10 | **0/0** | 29 | GO-WITH-DEBT（29 件在飞） |
| 5 | BigMoney | **1.09 GB** | main | 12-10 | 原报 0/0 是**假绿**（追踪引用过期）；实为本地落后 **87** 提交 → 已 `merge --ff-only` 到 `e66a8a2d`，现 0/0 | 0 | **GO-WITH-DEBT**（写者 PAUSED；**600 条远端分支**） |
| 6 | BigGame | 1.52 GB | main | 12-10 | **0/0**（本次补推 4 提交） | 248 | GO-WITH-DEBT（248 件在飞） |
| — | SILICONVERSE | 350 MB | main | 12-08 | 已归档 | — | 归档，不参评 |

云端共 7 仓（6 在役 + 1 归档），本地 6 仓全部 `0/0`。本轮补推：BigGame `fab076b6..84214fcc`（PV 四笔）。

---

## 二、十道闸回执（主仓，2026-12-09 实跑）

| 闸 | 结果 |
|---|---|
| module_map --check | PASS（19 模块分层） |
| slices --check | PASS（片间无重叠/越界/漏覆盖） |
| plan_check --check | PASS（写集互斥 / 在飞 ≤4 / 同机单飞） |
| world_health --check | PASS |
| arch_check --check | PASS |
| doc_map --check | PASS |
| subsidiary_dirs --check | PASS |
| canon_check --check | PASS（19 模块正典不漂移） |
| gen_module_canon --check | PASS（生成件最新） |
| git_gov_check --check | PASS（仓拓扑/忽略/分叉/根白名单） |

---

## 三、逐线裁定（7 条）

| 线 | 裁定 | 依据 | 终版前必做 |
|---|---|---|---|
| **硅基宇宙**（silicon-earth） | **NO-GO** | P0 四条：①engine 无独立仓却有三份文档说它是（1975 件在主仓）；②Cozy 编译期硬依赖在 gitignore 区；③191 个 tracked 材质 + 2 个场景引用被忽略资产；④UGC 契约到引擎无产线（`StreamingAssets` 零包，`world/ugc` 1498 件素材） | ①engine 定性；②vendor 最小可编译集入库；③tracked 场景/材质换自研或入库引用资产；④UGC 产线 + 回执；⑤开一次编辑器验 Reimport All 零红 |
| **CPH4 实验室**（cph4） | **GO-WITH-DEBT** | 十闸全绿、正典齐（19+7）、法条与机检一一对应；债：`engine_guard` 未接电、writers 无机检、pre-commit 缺 Python 时 fail-open | 接 engine_guard 为第八闸；pre-commit 缺 python 改 `exit 1` |
| **金融**（quant） | **GO-WITH-DEBT** | 仓 0/0、数据面在仓外；债：唯一写者 bm-b 处于 PAUSED-BY-CEO → 该仓当前**无人可推** | CEO 放行或改派写者；补 `BACKTEST-CANON.md` |
| **自媒体**（media） | **GO-WITH-DEBT** | 本轮已修复「整条线 0 件入库」，cangku 五件恢复跟踪 | 补 `_External` 同类的「素材来源与授权」台账；拍一次端到端回执 |
| **游戏**（gaming） | **GO-WITH-DEBT** | BigGame 已推齐 0/0；工程 13.9 GB 在本地、远端 1.52 GB | 248 件在飞件按模块归口（提交或回滚）；补工程内 `docs/CANON.md` |
| **算力**（compute） | **NO-GO** | 唯一写者 bm-d 未装机、未入网；该线实质暂停（云端最后推 11-17） | 装机并登记，或明确归档 |
| **领域**（domain） | **GO-WITH-DEBT** | 仓 0/0；缺 README（正典已补） | 补 README；把「现实锚点 → world」写成契约 |

---

## 四、终版前最小动作清单（按依赖排序）

1. **给 engine 定性**（线 A 的一切都压在它上面）：独立仓 or 主仓子目录，写进 `silicon-earth/CANON.md` 与 `GIT-GOVERNANCE-v1.json`。
2. **vendor 最小可编译集入库**：Cozy Runtime（133 .cs）+ POLYGON 进构建子集；其余大件继续留本地。
3. **tracked 场景/材质去外部依赖**：`Hero_Toon.prefab`、`UgcStreetProof.unity`、`SiliconEarth_Main.unity`、191 个 `.mat`。
4. **UGC 产线**：`world/ugc` → AssetBundle → `StreamingAssets/ugc/<id>/<version>/` + 回执；无 rc=0 不许进包。
5. **开一次编辑器验收**：Reimport All → Console 零红 + 逐场景 MissingScript 计数回执（这是 P0 真假的唯一判据）。
6. **pre-commit fail-closed**：缺 python 时 `exit 1`；并把 `engine_guard.py` 接成第八闸。
7. **机器可用性单真源**：`MACHINES-v1.json` 定唯一真源，`PLAN.json` 引用；`available=false` 的机器不许派卡。
8. **两条线的工作区归零**：BigLife 29 件、BigGame 248 件按模块归口。

---

## 五、结论

- **可以定版的**：仓库结构（两线）、正典体系（19+7+索引）、十道闸、云端六仓对齐。
- **不能定版的**：硅基宇宙的引擎/资产/UGC 产线三条 P0，以及算力线（机器未装机）。
- 建议：先定「结构与治理」为 v1（已达标），把「引擎与内容产线」留作 v1.1，条件=上面 1–5 条做完并有编辑器回执。

---

## 六、未验证

- 云端分支保护：`gh api .../branches/main/protection` 未查（需权限，且属外部状态）。
- 编辑器内表现：只做静态与 GUID 比对，未开引擎、未构建、未跑测试。
- 第三方许可：`_External/SOURCES.md` 中 GUI/Shader/VFX/Water/MK-Toon 五项仍待补。
- 其余 4 台机器的接电状态：只在本机实测。

---

## 七、两路独立终审并入（2026-12-10 实测）

### 7.1 云端终审（关键数字）

| 发现 | 实测 | 影响 |
|---|---|---|
| **BigMoney 假绿** | 本地 `8890139f` / 云端 `e66a8a2d`，落后 **87** 提交；`git rev-parse origin/main` 停在旧值，`status` 报 0/0 | 已在本次 `merge --ff-only` 修正并复核 0/0 |
| 7 仓**全部无分支保护** | 4 公开仓 `404 Branch not protected`；BigGame/SILICONVERSE `403 Upgrade to GitHub Pro`（免费账号私有仓无法开保护） | main 可被强推，红线只能靠人 |
| 2 仓超 1 GB | BigGame **1483 MB**、BigMoney **1086 MB**；7 仓合计 3.70 GB；归档 SILICONVERSE 342 MB 仍占配额 | 逼近 GitHub 建议上限 |
| BigMoney 分支爆炸 | **600 条远端分支**（machine/* 590 + transfer/* 8 + main） | 每次 fetch 极慢（本次实测） |
| 不该入库的件 | 主仓：`ARCHIVE-LEDGER.jsonl` 19.3 MB、`INTAKE-PENDING.jsonl` 5.7 MB、`MK_Toon_ReadMe.pdf` 6.4 MB、15 个 `.mp4`、784 `.png`、1 个 6 KB **git.exe**；BigGame：152 `.wav`、`Temp/` 15、`Logs/` 9 | 体积与红线 |
| 云端树 | FluxGroup 根 = `silicon-earth` + `subsidiaries` + `.codely-cli` + 9 根文件，旧顶层目录**已清零** | ✓ 结构已落云 |

### 7.2 正典体系终审（关键发现）

| 发现 | 证据 | 处置 |
|---|---|---|
| **机器口径 14/19 冲突** | `MACHINES-v1.json` 给 5 台各派模块；`PLAN.json` 把 19 个全派公司生产力机，另 4 台 available=false | 语义分离：MACHINES 的 `modules` 改名 `can_take_modules`（能力面），并给 5 台加 `node` crosswalk（bm-a/b/c/d/m-1）；派单真源=PLAN.json |
| **canon_check 有个洞**（我自己的） | 根目录被算成 `silicon-earth/`，导致**六本子公司条线正典从未被检查** | 已修：根改仓库级；新增判据「`reads` 必须实存」；selftest 加两条负控 |
| 新判据立刻抓到 2 条真缺口 | `m-r2-translate` 读 `m-r1-intake/data/raw.jsonl`（该目录为空）、`m-v3-interact` 读 `m-b4-billing/data/ledger-state.json`（运行时才生成） | 约定 `?` 前缀 = 运行时依赖，显式标注并写入 `reads_notes`，不让闸静默变绿 |
| 契约版本面不全 | world 1.6 ✓ / module 1.1 ✓ / **ugc 无机器可读 version**（只在 title 写 v1.1）；11 份契约里 **6 份零模块引用** | ugc 已补 `"version":"1.1"`；零引用契约单列待归属 |
| 模块正典 4 本抽样各有硬伤 | `m-f1-contracts` 只列 2 份契约（实有 11）；`m-w2-clock` 产出名张冠李戴、两个活文件不在写集；`m-a4-engine` verify 命令混中文、engine 版本 t19 与 PLAN 的 t17 冲突；`m-b1-output` 产出无文件名、`out/` 不存在 | 已登记为待修项（见 §四 增补） |

### 7.3 裁定更新

- 云端：**BigMoney 由「假绿的 0/0」改为「已拉齐 0/0，但有 600 分支与 1 GB 体积债」**；7 仓无保护是终版前必须写明的已知风险。
- 正典体系：**GO-WITH-DEBT** —— 结构与防漂移闸成立，但模块契约的「产出/写集」与真实文件仍有 4 处不一致（抽样 4/19 命中）。
- 结论不变：**结构可定版，引擎与内容产线留 v1.1**。

### 7.4 §四 清单增补（本轮新增 4 条）

9. **BigMoney 分支清理**：删已合并的 `machine/*` 590 条与 `transfer/*` 8 条，只留 main（需 CEO 点头，属共享状态）。
10. **入库卫生**：`git.exe`(6 KB)、15 个 `.mp4`、152 个 `.wav`、`Temp/`、`Logs/`、19.3 MB `ARCHIVE-LEDGER.jsonl` 移出或 LFS；`.gitattributes` 加禁止规则。
11. **分支保护**：4 个公开仓开 main 保护（禁强推 + 要求 PR）；两个私有仓需 GitHub Pro 或把「可强推」写入风险台账。
12. **模块契约补齐**（4 处）：`m-f1-contracts` 契约列全 11 份；`m-w2-clock` 写集补 `faction-trace.jsonl`/`intent-conversions.jsonl`；`m-a4-engine` verify 纯命令化 + 版本对齐 t19；`m-b1-output` 产出定文件名并实现 `--out`。

---

## 八、2026-12-10 执行回执（CEO 授权「自己科学决策」后落地）

### 8.1 三条 P0 的裁定与落地

| P0 | 裁定 | 落地证据 |
|---|---|---|
| ① engine 定性 | **主仓子目录**，不建独立仓；SILICONVERSE 归档只读 | `subsidiaries/cph4/docs/decisions/ADR-20261210-P0-TRIAGE.md` ADR-1；`GIT-GOVERNANCE-v1.json` 增 `engine` 块；新闸 `silicon-earth/tools/engine_state_check.py` 判 E1（出现 `.git` 即红） |
| ② vendor 入库 | **当日勘正（CEO）**：付费资产**可入库暂存**，硬红线只有「不得进游戏包体」 | `engine/.gitignore` 改「全忽略 + Vendor 代码白名单」；实提交 **382 件 / 1.85MB**；适配层回归 `Assets/SiliconWeather/Integrations/Cozy`；新闸 `vendor_boundary_check.py`（出货面零 `_External`） |
| ③ tracked 缺失引用 | **改为「格式不一致」而非「缺资产」**（见 8.2），占位工厂默认拒绝执行 | `stub_external_refs.py`（`--apply` 需 `--force`）；E5 只告警 |
| ④ UGC 产线 | 工具链落地，**首包未出** | `ugc_manifest.py` / `ugc_receipt_check.py` / `UgcBundleBuilder.cs` / `docs/UGC-PIPELINE-v1.md`；实测：1 个包（`low-power-wrench-001`）过校验，但缺 `entry` 指向的 prefab，构建会走失败分支 |

### 8.2 新发现：GUID 格式不一致（推翻 P0-③ 的静态依据）

- 实测（2026-12-10）：`engine/Assets` 下 **912 个 tracked `.meta` 全部是团结 1.11 的 60 字加密 GUID**；**432 个 tracked YAML 的 3608 处引用全是 hex32**；两套格式**零交集**。
- 含义：静态扫描无法区分「资产落在忽略区」与「格式不同」；原报告「191 材质 + 1 prefab + 2 场景引用被忽略资产」的判断依据不成立（既可能真缺，也可能只是编码不同）。
- 处置：`engine_state_check.py` 把它降为 **E5 告警**；`stub_external_refs.py --apply` 强制 `--force`（防盲改毁引用）；真判据只剩编辑器 Reimport 回执。

### 8.3 编辑器实跑回执（唯一真判据，首次取得）

- 主树批处理（t19，206 秒）：`error CS` 0 条 · Tundra success · rc=0 —— **但这条不能证明 clone 能编**：主树有 Library 缓存，且归档/外部件都在盘上。
- **8.3.1 干净检出冷启动（唯一真判据，2026-12-10 补做）**：用 `git worktree` 检出 HEAD（只含 tracked 文件、无 Library）跑同一编辑器：

| 轮次 | 检出 | error CS | Missing Prefab Variant | rc |
|---|---|---|---|---|
| 冷启动 #1（`00f503d`） | worktree，无 Library | **39** | 1（`Hero_Toon`） | 1 |
| 冷启动 #2（`e6b41e4`） | 全新 worktree，无 Library | **0** | **0** | **0** |

- 两个真因与处置：
  1. `Assets/Editor/VoxelForgeCompileProbe.cs` 引用 `Assets/_Archive/VoxelForge`（被 gitignore）→ clone 必 CS0103×36。探针移入 `_Archive/VoxelForge/Editor` 并出跟踪。
  2. `Assets/Art/CharacterPipeline/Hero_Toon.prefab` 是 Prefab Variant，父预制体只在 `_External`（POLYGON AD-011，整包 262.7MB）→ 变体缺父。只入库父预制体本体（1.8MB，保留原 GUID）到 `Assets/Art/CharacterPipeline/Base/`。
- 隐性坑：**`Assets/_Archive` 被 gitignore 但仍参与编译**——本地绿、clone 红，属本仓一类结构性问题。
- 固化：`silicon-earth/tools/clone_compile_check.ps1`（临时 worktree → 删 Library → 冷启动 → 抓 error CS / Missing Prefab → 写 receipt，rc=0 才算过）。

### 8.4 闸与入库卫生

- 闸：11 道 → **13 道**（新增 `engine_state_check.py`、`vendor_boundary_check.py`）；`pre-commit` 缺 Python 由 SKIP 改 **fail-closed（exit 1）**，并接上 ENGINE-STATE-GATE。
- `git_gov_check.py` 根结构闸修正：linked worktree 不再被判「根下多出」（`git worktree list` 注册过的路径跳过）。
- 入库卫生：29 件 mp4/wav + `gitsilent/git.exe` + `MK_Toon_ReadMe.pdf` 出索引（磁盘保留）；`.gitignore` 补 `*.mp4/mov/wav/mp3/m4a` 与二进制规则，并用后置否定纠正 12-02 那条吞掉 `cangku` 的 `subsidiaries/media/`。
- 12 闸全 PASS（`git_gov` 由不通过转通过）；主仓提交 `697a675` 已推，本地/远端 **0/0**。

### 8.5 云端共享状态（本轮动了两处，均属可逆）

- **BigMoney**：删除 63 条**已完全并入 main** 的远端分支（`machine/*`）；剩下 **537 条未合并分支保留**——它们含 main 里没有的提交，删除会丢数据，须写者本人裁决。
- **分支保护**：5 个公开仓（FluxGroup / BigCompute / BigDomain / Biglife / BigMoney）开启 main 保护：**禁强推、禁删除**（不强制 PR，避免卡住单人工作流）。BigGame 为私有仓，免费账号仍 403，无保护。

### 8.6 仍未完成（如实记账）

1. **Reimport All 回执**：需完整重导一次（本次只是批处理冷启动）。
2. **UGC 首包**：`world/ugc` 只有 1 个 `package.json`，且缺入口 prefab → 产线可用但无米下锅。
3. **BigLife 29 件 / GimmeAll 248 件在飞**：属他人会话工作面，未动。
4. **BigMoney 537 条未合并分支**：需写者裁决。
5. **`.gitignore` 历史污染**：仍有 `subsidiaries/cph4/subsidiaries/cph4/...` 这类被早期批量替换写坏的路径（无害但误导），未清。

### 8.7 裁定更新

硅基宇宙由 **NO-GO** 调整为 **GO-WITH-DEBT**：①engine 定性闭环；②vendor 边界闭环（可入库暂存 / 出货面机检）；③**干净 clone 冷启动 0 error CS、0 Missing Prefab 已实测**（`e6b41e4`）；④UGC 产线可用但无素材。

v1.1 剩余解锁条件收窄为：**UGC 首包 + 一次 Reimport All 的美术引用抽查（GUID 格式混用是否真丢引用）**。
