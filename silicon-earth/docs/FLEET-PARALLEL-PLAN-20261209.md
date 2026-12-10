# 机队分机器分模块并行 · 制作人规划（2026-12-09）

> **性质**：制作人侧规划件。回答 CEO「我是机队分机器分模块同时推进，制作人帮我规划」。
> **纪律**：先结论后证据；一切以 2026-12-09 磁盘实测为准；不反对即按推荐执行。
> **一句话结论**：并行**规划**早已存在（`CONCURRENCY.md` / `PARALLEL.md` / `OWNERS-world.json`），卡住的不是没方案，而是**执行面与分配表双双失真**——今天硅基线真正能产出的机器只有 1 台，"分机器并行"在硅基线内**当前不成立**；成立的并行只有两条（公司级跨线、读—写分离）。

---

## 一、先说结论：今天能并行什么、不能并行什么

| 并行轴 | 今天是否成立 | 依据 |
|---|---|---|
| 公司级跨线并行（硅基线 ∥ 其他线） | **成立** | LINES-v1 R1–R7 已定义线 A/B/0/X；硅基线只占 L1-world |
| 硅基线内「读—写分离」（只读判据 ∥ 引擎实操） | **成立** | MacBook 工位=文本/判据/账本，写集天然不相交 |
| 硅基线内「分机器并行写」 | **不成立** | 见 §二 六条硬阻塞 |
| 模块内切片并行 | **不成立** | 需先补 `slice` 字段 + 租约 + 第二写者隔离 |

---

## 二、六条硬阻塞（全部 2026-12-09 实测）

1. **引擎单实例**：团结装在 `C:\Program Files\Tuanjie` + `D:\Tuanjie`，工程在 `D:\FluxGroup\silicon-earth\engine`——**只有公司生产力机能开编辑器**。19 个模块里需引擎实操的（m-a4-engine、m-a2-bake、m-a3-scene）无法外派。
2. **世界推进单机串行**：`engine/settle/derive` 串行，且写 `data/`。m-w2-clock（时钟/事件）、m-w3-settle（结算）必须锁在同一台机。
3. **跨机执行面当前不通**：FleetLink `:8790/health` 在传家宝、**小钢炮**均**超时**；MacBook `:8792` 不可达。tailscale 显示三台在线，但**没有监听**。→ **今天投不出任何卡**（`CROSS-MACHINE-EXEC-v1` §七.1：卡能跑的前提是节点有认领任务或 lane_agent）。
4. **小钢炮被 CEO 停用**（2026-11-14 令「小钢炮和算力都没开机 不用管」），而 `OWNERS-world.json` 把**世界线核心 8 个模块**（p1/r1/r2/v3/w1/w2/w3/w4）划给了它。
5. **算力大脑未装机**（不在 tailnet），`PLAN.json` 里 m-r1-intake、m-r2-translate 因此 `blocked`。
6. **无租约 + 已有第二写者**：`TASKS.json` 18 条任务 `claimed_by`/`lease_until` **全为 null**；且 17:44:50 实测 `engine/Assets` 有 16 个已跟踪文件被改 + 2 个新 Editor 脚本未跟踪——**另一会话正在同一仓库写地形图集/质量档线**。这是 15:22 事故的同构现场，不是并行，是竞态。

---

## 三、机器实况（今天实测，**推翻三份旧台账**）

| 机器 | 实测状态 | 硅基线能承载什么 |
|---|---|---|
| **公司生产力机**（本机） | 在线；engine 宿主；团结已装 | **全部引擎实操**（唯一）；白天 09:00–19:00 只接轻 CPU |
| **传家宝** | tailscale 在线，**FleetLink 无响应** | 仅 2D 物料/截图/宣传图；工位禁令：不得打包构建、不得文本批量生成、不得声音 |
| **小钢炮** | tailscale 在线，**FleetLink 无响应**，**CEO 停用** | **不排产**；工位=声音 |
| **MacBook**（主控） | FleetLink 本就不支持（Windows-only）；`:8792` 不可达 | 文本/判据/账本/合规/调度；**不写仓**（`enabled=false` by design） |
| **算力大脑** | 未装机、不在 tailnet | 无 |

**台账失真三处（须对齐）**：
- `MACHINE-ROSTER.json` 记传家宝 `OFFLINE-FLAPPING`、小钢炮 `PAUSED-BY-CEO`（offline 7d）→ **实测两台 tailscale 均在线**（监听未起）。
- `STATIONS.json` 记 visual/audio `status: offline` → 同上失真。
- `subsidiaries/cph4/tools/fleet-nodes.json` 记 bm-a `root: C:/Users/sjs20/Desktop/FluxGroup` → **该路径不存在**，实际为 `D:\FluxGroup`。

---

## 四、已存在的并行规划（不要重造，要对齐）

| 文件 | 内容 |
|---|---|
| `silicon-earth/docs/CONCURRENCY.md` | 多机并行规划 v1（2026-12-09）：三层并行单位、机器能力分工表、开工五步、六条合并门、冲突处置 |
| `silicon-earth/docs/PARALLEL.md` | 并行协议 v2：一模块一 owner 一写集、在飞≤4、同机串行、lane 与分支命名 |
| `silicon-earth/PLAN.json` | 19 模块的 `lane/owner/machine/state/depends_on/acceptance`；`in_flight_max=4` |
| `silicon-earth/engine/SiliconEarth/OWNERS-world.json` | 「哪个模块归哪台机器」现成登记表（建议分配，集成席可调） |
| `silicon-earth/engine/OWNERS.json` | engine 工程文件夹→机器/模块所有权表 |
| 门禁脚本 | `plan_check.py` / `lanes.py` / `slices.py` / `world_ops.py` / `ready.py` / `deliver.py` / `engine_guard.py` |

### 4.1 双树漂移（**最危险的一条**）

仓库里有**两套** `modules/` + `tools/` + `TASKS.json` + `PLAN.json`：

| | 权威树 | 镜像树 |
|---|---|---|
| 模块 | `silicon-earth/modules/`（19 份，**m-p1-resident 3 片、m-w2-clock 4 片**） | `silicon-earth/engine/SiliconEarth/modules/`（19 份，**全部无 slices**） |
| 工具 | `silicon-earth/tools/`（`slices.py` 读这棵） | `silicon-earth/engine/SiliconEarth/tools/`（41 py，整套重复） |
| 任务 | `silicon-earth/TASKS.json`（脚本与文档**只引用这一份**） | `engine/SiliconEarth/TASKS.json`（逐字节相同 18959B，但**无任何脚本引用**） |
| 计划 | `silicon-earth/PLAN.json`（8666B，`plan_check.py` 读这份） | `engine/SiliconEarth/PLAN.json`（8780B，逐行文本相同） |

**后果**：`slices.py` 读权威树，按镜像树做判断会得出「0 切片」的**错误结论**。本会话 15:4x 就犯过这个错（据镜像树断言 m-w2-clock 整模块独占），**此处更正**：m-w2-clock 在权威树有 4 片（engine/data/tests/docs），m-p1-resident 有 3 片（data/code/docs）。

### 4.2 机器分配双源冲突（10+ 处）

| 模块 | `PLAN.json` machine | `OWNERS-world.json` | 冲突性质 |
|---|---|---|---|
| m-w1/w2/w3/w4 | 公司生产力机 | **小钢炮** | 划给停用机 |
| m-p1-resident | 公司生产力机 | **小钢炮** | 划给停用机 |
| m-v3-interact | 传家宝 | **小钢炮** | 划给停用机 |
| m-r1/r2 | **算力大脑**（blocked） | 小钢炮 | 两源都不可用 |
| m-f1/m-f4 | MacBook | 公司生产力机 | 可调和 |
| m-b1/b3 | 小钢炮 | 待分配 | 划给停用机 |
| m-f2/f5 | MacBook | 待分配 | 可调和 |

另有 **owner 双源冲突 13 处**：`module.json` 有 **11 个「未指派」**，而 `PLAN.json` 全有 owner（世界席/人席/表现席/平台席/生意席/长线席/集成席/引擎席）。

---

## 五、规划：机器 × 模块分配（制作人定版）

### 5.1 分配原则（按硬约束推导，不是按意愿）

1. 需开编辑器 / 需构建 / 需 batchmode 验证 → **只能公司生产力机**。
2. 写 `data/` 且参与世界推进（settle/derive） → **只能公司生产力机**（单机串行）。
3. 纯文本/判据/账本/合规，且**不写仓** → MacBook。
4. 2D 物料/截图/宣传图 → 传家宝（且须先恢复 FleetLink）。
5. 划给**停用机或未装机**的模块 → 一律改派公司生产力机，**不空等**。

### 5.2 定版分配表

| 组 | 模块 | 机器 | 理由 |
|---|---|---|---|
| **G1 引擎实操**（串行） | m-a4-engine、m-a2-bake、m-a3-scene | **公司生产力机** | 需编辑器/烘焙/场景；`OWNERS.json` 已把 RegionView/UGC/SiliconToon/SiliconWeather 归本机 m-a4 |
| **G2 世界推进**（串行） | m-w1-regions、m-w2-clock、m-w3-settle、m-w4-history | **公司生产力机** | 写 `data/`；settle/derive 单机串行；**从「小钢炮」改派** |
| **G3 居民与表现** | m-p1-resident、m-v3-interact、m-b1-output | **公司生产力机** | 写 `data/` + 页面；**从「小钢炮/传家宝」改派** |
| **G4 镜与 UGC 入口** | m-r1-intake、m-r2-translate | **公司生产力机**（临时） | 算力大脑未装机 → 解除 `blocked`；**从「算力大脑」改派** |
| **G5 平台与契约** | m-f1-contracts、m-f4-qa、m-f5-onboard、m-f2-service | **MacBook（只读判据）** + 公司生产力机（写仓） | 判据/校验规则由 Mac 出结论，写仓动作回本机 |
| **G6 商业** | m-b3-archive、m-b4-billing | **公司生产力机**（临时） | 拍板 4 已推迟商业侧；**从「小钢炮/待分配」改派** |
| **G7 资产块** | m-a1-tile | **传家宝**（待 FleetLink 恢复） | 2D tile 资产属视觉工位；**恢复前挂公司生产力机** |

**结论**：19 个模块今天**全部落在公司生产力机**（G7 待恢复后外派），MacBook 承担 G5 的只读判据。**这不是"分机器并行"，是"单机串行 + 一台只读辅助"**——在 §二 六条阻塞解除前，这是唯一诚实的排法。

### 5.3 排期（两周）

| 周 | 主线 | 内容 |
|---|---|---|
| **W1** | 机制期（拍板 2 推荐：接受） | ①B23 远端租约+fencing ②B17 writer 身份校验 ③B20 真门禁（**禁 `--agent 总控` 放行一切**）④B22 运行时状态出仓 ⑤权威源收敛（§六） |
| **W1 并行** | 读—写分离 | MacBook 出 G5 判据/验收清单（不写仓）；本机做 G1/G2 |
| **W2** | 首街切片（拍板 1 推荐 A：冻结扩张） | G1+G2+G3 合力做 B39 + ROADMAP 首街 4 步；渲染 P0 可并行保留 |
| **W2 末** | 并行解锁判定 | 若 B23/B17/B20 全绿 → 开放 G2/G3 切片并行；否则转「单写者 + worktree」长期方案 |

### 5.4 串行点（不可并行，必须排班）

1. 团结编辑器单实例（本机唯一）。
2. 世界推进 `engine/settle/derive`（单机串行）。
3. git 推送（一分支一推送者；B23 落地前**只允许一个推送者**）。
4. 传家宝 GPU 串行（同一时刻只跑 1 张）。

---

## 六、必须先做的纠偏（今天，不需拍板）

| # | 动作 | 判据 |
|---|---|---|
| 1 | **权威树二选一**：定 `silicon-earth/` 根树为唯一权威；`engine/SiliconEarth/` 下的 `modules/`、`tools/`、`TASKS.json`、`PLAN.json` 降为只读镜像或删除 | `slices.py` 与 `plan_check.py` 读到的路径唯一 |
| 2 | **机器分配单源**：以本件 §5.2 为准，回写 `PLAN.json` 的 `machine` 与 `module.json` 的 `owner`；`OWNERS-world.json` 标为「已被 PLAN 取代」或反向 | `plan_check.py` 无 owner/machine 冲突 |
| 3 | **停用机/未装机模块改派**：w1/w2/w3/w4/p1/v3/b1/b3/b4/r1/r2 从「小钢炮/算力大脑」改派公司生产力机 | `PLAN.json` 无 `blocked`、无停用机 |
| 4 | **PLAN 补 `done` 态**并回写 14 条已完成任务（现无 done 态可表达，条目全部仍 queued/in_flight） | TASKS 14 done 与 PLAN 一致 |
| 5 | **台账对齐**：按 §三 修正 `MACHINE-ROSTER.json`、`STATIONS.json`、`subsidiaries/cph4/tools/fleet-nodes.json`（bm-a root 指向不存在的 Desktop 路径） | 三份与实测一致 |
| 6 | **本机计划任务**：本机只有 `FluxGroup-StructureCheck`（S4U）与 `HQ-MemoryBudgetGate`（**logon=Interactive，违反 S4U 律**）；**无 `HQ-ProductionClaim`** → 本机当前**无法认领卡** | 任务改 S4U；补认领任务 |
| 7 | **车道文件过期**：`subsidiaries/cph4/fleet/lanes/*.json` 5 份 mtime 停在 2026-12-02 10:55（7 天前），按 `lanes.py` STALE_MIN=120 全部应告警 | 车道看板可刷新 |
| 8 | **第二写者隔离**：在 B23 落地前，另一会话与本会话须走 worktree，不再同仓直写 | `git status` 无他人未提交改动 |

---

## 七、要 CEO 拍板的（不反对即按推荐执行）

| # | 事项 | 推荐 | 理由 |
|---|---|---|---|
| P1 | **小钢炮是否解除停用** | **否**（维持停用） | 世界线模块已改派本机；解除需重装 TTS venv 且工位=声音，与硅基线不合 |
| P2 | **算力大脑是否入网** | **推迟**到首街切片可玩后 | r1/r2 已临时改派本机；入网成本（OS/驱动/装机）不阻塞当前主线 |
| P3 | **是否接受两周机制期** | **接受** | 与拍板 2 同源；今天已实证两次同构事故（15:22 丢 2878 项、17:34 历史被压成单提交） |
| P4 | **传家宝是否恢复 FleetLink** | **是**，但只用于 2D 物料 | 恢复后 G7（m-a1-tile）可外派；不恢复则 G7 留本机 |

---

## 八、生效判据

| 规划 | 生效判据 |
|---|---|
| §5.2 分配表 | `plan_check.py` rc=0；`PLAN.json` 无 `blocked`、无停用机；`module.json` 无「未指派」 |
| §六 纠偏 | 权威树唯一；owner/machine 无双源冲突；PLAN 有 done 态且与 TASKS 一致 |
| 并行解锁 | B23 租约代码存在且双写者实跑通过；`--agent 总控` 不再能放行一切 |
| 读—写分离 | MacBook 侧产物不进仓，经契约汇入；本机 `git status` 无他人改动 |
| 首街切片 | 玩家无指导下 5 分钟完成一次行动并看见后果；第一次回访能找到上次决定的后果 |

---

## 九、验证声明

1. 本件所有机器状态、端口、git 状态、文件计数均为 **2026-12-09 17:4x 本机实测**；模块/车道/任务源事实来自同日只读普查。
2. **17:34 二次变更**：`HEAD` 为单提交 `74205d2a2 chore: 重建干净历史基线（2026-12-09）`；`git stash list` 为空、reflog 为空。→ 隔离区 `stash-748bed8a9-FULL.zip`（45,150,866B）成为该批字节**唯一权威副本**，须长期保留。
3. 本件为新增文件；已按「未跟踪产物不过夜」纪律本地提交（**不推送**）。
4. 未改工程代码、未改 `PLAN.json`/`TASKS.json`/`module.json`、未对外。规划≠已实施，实施进度按 §八验收。
5. **本会话更正**：15:4x 曾据镜像树断言「m-w2-clock 无 slices → 整模块独占」，**该结论错误**；权威树 `silicon-earth/modules/m-w2-clock/module.json` 有 4 片（engine/data/tests/docs）。
