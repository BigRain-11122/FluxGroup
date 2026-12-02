# 裁决记录（优先于流程文档）

> 群审发现文档与代码冲突时，**以本件为准**。

---

## D1 仓库布局（新人席实证）

- **git 根是 `D:\FluxGroup`**，不是 `silicon-earth`。远程 `git@github.com:BigRain-11122/FluxGroup.git`。
- `silicon-earth/` 是子目录；所有命令先 `cd silicon-earth`。
- `git worktree` 出来的工作区包含整个 FluxGroup。**但 v1 不用 worktree**，见 D7。

## D2 运行时状态不进 git

| 文件 | 进 git？ |
|---|---|
| `events.jsonl` / `time.json` / `state.json` / `memory.json` | **否**（运行时/派生物） |
| `seed.json` | 是（源数据） |
| `TASKS.json` | 是（协作状态） |

## D3 单机单 writer 是硬约束

- `engine.lock` 只是本地文件，跨机无效。
- 只有一台机器跑 `engine.py`，其余只读。

## D4 交付只认 `tools/deliver.py`

- 非持有者拒；无 verify 拒；verify 非 0 拒；通过置 `done` 并留证。

## D5 `world_ops.py release` 不再是交付入口

- 它不跑 verify、不校验持有者，只应被理解为"放弃任务"。
- 代码层尚未强制（world_ops 文件编辑受限），进 BACKLOG B19。
- 文档层已统一：交付一律走 `deliver.py`。

## D6 崩溃重放会写重同一天

- 事件逐条 fsync，`time.json` 最后写；断电重启会把同一天再写一遍，`validate` 仍绿。
- 修法：推进前查该 day 是否已存在，有则拒绝。进 BACKLOG B18。

---

## D7 **并行撤回：v1 只支持单机、单工作区、串行**（冲突席实证）

**原因**：worktree 把目录隔开了，也把锁隔开了。`engine.lock` / `TASKS.lock` 都是各自工作区里的本地文件，跨 worktree 零共享。

实测：两份副本同时 `claim` 都成功；同时 `engine.py 3` 都成功，生成同一批事件 ID；合并时才冲突。**两个 AI 都守规矩，一样炸。**

**裁决**：在远端租约与 fencing 落地之前，**不建 worktree、不开并行会话、不用第二台机器推进**。

> 2026-12-02 补充：本条的"不并行"只约束**推进世界（数据层）**。**代码层按分区并行已解禁**，见 D11 与 `PARALLEL.md`。

## D8 并行前置条件（三件齐了才解禁）

1. 远端租约：claim 推 `refs/leases/<task>`，`--force-with-lease` 抢，远端为准。
2. fencing：事件带 `(owner, lease_epoch)`，pre-push 校验。
3. 状态出仓 + 事件 ID 带节点维度。

## D9 `guard` 身份是自报，不是凭证

- `--agent 总控` 可放行一切（实测）。当前只是自检，不是门禁。
- 真门禁要挂 pre-commit/pre-push，身份来自远端任务板或凭证。进 BACKLOG B20。

## D10 玩家不是居民：动作以 `by:"player"` 记，不伪造户籍

- 玩家是外来者，进世界时没有 P 号（入籍 B9 未做）。要让「帮」真落进世界，只能二选一：
  给玩家开一条假居民记录（会污染人口、拆分文件与记忆链），或让事件显式声明"这是外来者做的"。
- **裁决取后者**：`CONTRACTS/world.schema.json` 1.3 给事件加可选 `by:"player"`；
  此时 `actors` 只放被帮的人，`derive.py` v0.4 给被帮的人写 kept「有个外来的人帮过我。」，
  **不写任何"玩家记忆"**（不是居民就不进记忆表）。
- 好处：人口仍 12661，户籍仍只有居民；玩家痕迹在事件流与别人记忆里，正好符合"被记住"的设计。
- 验收一条命令：`python tools/act.py --verify E0686`（事件 / 记忆 / 结算 / 页面 四条腿，缺一条 FAIL）。

---

## D11 分层并行：代码可并行，数据仍单写者（2026-12-02，CEO 令「每台机器或每个 AI 负责一个模块」）

D7 的"串行"针对的是**世界状态**，不是所有工作。本裁决把它拆开：

| 层 | 并行 | 依据 |
|---|---|---|
| 代码层（模块开发） | **允许按分区并行** | 写集不相交即可；写集由 `module.json: writes` 声明，`tools/plan_check.py` 机检 |
| 数据层（推进世界） | **仍禁止** | D3/D7，解禁看 D8 |
| 发布层（合 main） | **仍串行** | 只由总控 `--no-ff` |

并行单位定为**分区（parcel）**：同一分区同一时刻只有一个 owner，跨分区可同时开工。分区表正身=`PLAN.json`，说明=`PARALLEL.md`。

**为什么按分区而不是按模块**：模块之间有共享文件（契约、事件流、状态）。按模块派工会撞在这些共享文件上；按"写集不相交"切出来的分区天然不撞，且可机检。

**新增机检**：`python tools/plan_check.py`——覆盖性、重复登记、退役写集、同分区多 owner、跨分区写集相交，五项全查。

---

## 现在的诚实状态

- 五席已回：**全部不通过**（流程、红队、新人、运维、冲突）。
- 已修：guard 认身份并按任务反查模块、扫描全仓与分支差异；deliver 带验收；流程收缩为串行。
- 未修：远端租约、fencing、崩溃重放、事件 ID、claim 原子写、release 门禁、文档与代码完全对齐。
- **能力边界：单机、单工作区、串行。超出这个边界的任何承诺都是假的。**
