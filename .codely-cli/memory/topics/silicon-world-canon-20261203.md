# 硅基世界 · 认知正本（2026-12-03 重建 v2）

> 这份文件是"我现在对硅基世界的理解"的唯一落点。与盘上冲突时以盘上为准，并回来改本页。
> 权威顺序：实现与测试 > 契约（CONTRACTS/）> 规格（spec/）> 散文（DESIGN/、本页）。
> 查事入口：`silicon-earth/CHARTER.md`（总纲）→ `DECISIONS.md`（D1–D13）→ `ROADMAP.md` → `HANDOFF.md`（当前状态）。

## 一 世界是什么（六条公理，不可改）

1. 硅基生命由人类长期使用与协作沉淀而成（被用出来的，不是被造的）。
2. **死亡 = 维系身份的记忆断裂**（停机 / 短期丢失 / 不可恢复的断裂后果不同）。
3. 真人与居民共居共推进；行动记录区分角色、操作者、授权。
4. 世界开放成长（九区、九归属、已有组织是初始态）。
5. 行动由共同规则结算（AI 可提案与叙述，权威结算与写入）。
6. 作品通过"采用"进入历史（来源/版本/采用/后果可追溯）。

## 二 产品与阶段

- 硅基地球 = **可居住、能自生长、允许共同创造的未来文明游戏**；Steam 优先，团结引擎 `2022.3.62t17`，多平台分别构建。
- D13 首个可玩：**两名真人 + 几名硅基居民共营一家维修店**；至少一件事由居民主动发起，离线产生可追溯变化，回访可续办；随后接 UGC 采用。
- 首街四步：①区域可见 ②订单可结算 ③居民能接续 ④作品被采用。（①已交付并并入基线）
- 商业：首发假设=游戏买断；BigDomain 承接档案/纪念/创作服务；共治权永不出售。

## 三 架构分层与行动链

| 层 | 归属 | 约束 |
|---|---|---|
| 世界规则与结算 | Python 世界权威（离屏） | 单写者：engine/settle/derive 只在一台机器一个会话跑 |
| 事件与因果 | 事件流 events.jsonl | 唯一事实源；可重放、可派生 |
| 记忆/关系/区域状态 | 派生层 | 一律从事件流派生，**不许手写** |
| 居民智能 | m-p1-resident | 规则版；只读事件流与公共日 |
| 玩法与交互 | 团结客户端 | 只读快照；不写世界，不发明状态 |
| 美术与表现 | 团结工程与资产管线 | 固定俯视 2D + 预烘焙（D12 后不再引第二渲染栈） |

行动链：意图 → 权威校验结算 → 记事件与因果 → 派生库存/关系/记忆/区域 → 客户端读取呈现。

## 四 居民智能体（实装口径）

`resident_agent(p) = identity(七面) + memory + bonds + next_action`

- 七面：族源 / 宿主 / 职能 / 体征 / 需求 / **记忆跨度** / **未了的事**（一人一件，同区不重复）。
- 记忆四型：`given / taken / kept / lost`（+ `unrecognized` 认不出谁）；由事件流派生。
- 关系：`helped / taught / breached` 的有向对（bonds），由事件流派生。
- `next_action`：按"我记得的 + 我欠的 + 我需要的 + 今天几号"确定性推演；不许看别人记忆，不许全知。
- 事件 8 型：`build / help / teach / repair / weather / blackout / slip / breach`；`actors` 语义按类型固定（help=给出方→接受方；blackout=被截断→认不出；breach=失约→被负）。
- **见证（witnesses）不写记忆**（v1.5 起）：在场 ≠ 被记住。
- LLM 只做"他说一句"；只有 ~45 个势力叙事节点允许挂人格；全量上模型在成本与可复算性上都不成立。

## 五 客户端读协议（正典＝快照契约）

- 唯一只读协议：`CONTRACTS/snapshot.schema.json` v0.1 —— 版本协商（不匹配必须拒绝渲染并提示）、增量游标（from_seq/to_seq）、`counts/digests/rules_hash`、整份 `sha256`。
- **缺口**：生产端 `src/snapshot.py` 尚未落地；当前团结端消费的是 m-f2-service 的 `region_view.py`（day/seq/regions），属过渡件。
- 客户端纪律：只读、不猜、不部分渲染；版本/完整性失败即拒绝。

## 六 运行机制（谁在动世界）

- 推进世界：`m-w2-clock/engine.py`（单写者）+ `m-w3-settle/settle.py` + 派生；崩溃重放已被拒绝写重（D6/B18 已修）。
- 自动线：计划任务 `SiliconEarth-Weekend`（10 分钟一轮，supervisor 自愈 + autoloop 按 ROADMAP run→verify→commit）；停止开关=`.state/STOP`；规程=`WEEKEND-RUNBOOK.md`。当前为 Disabled，参数已修好。
- 交付门：`tools/deliver.py`（本人持有 + 改动落在 writes + guard + validate + check_state + 权威 verify → done）；交付后自动刷新 `HANDOFF.md`。
- 并行：模块为并行单位（一模块一 owner 一写集，在飞 ≤4，同机只开一个）；合并由**集成职责**串行执行（谁按 PLAN 领到谁承担，`--no-ff`）并在基线复跑三闸。**「总控」= CEO 本人，没有总控电脑**；本仓文档里的「总控」一律读作职责（D14，2026-12-03 CEO 令；正身 `cph4/fleet/RULES.md` §〇）。

## 七 数字与口径（会变，引用前先查）

- 世界：第 685 天 · 9 区（6 住人 + 3 烂地）· 12,661 居民 · 686 事件 · 524 记忆 · 305 对关系（2026-12-03 盘上）。
- 区状态：由 positivity 推导（growing ≥70 / repairing 55–69 / waiting 40–54 / dispersing 25–39 / stalled <25），不许手填。
- 宣传口径用"**被记住的人**"（389 级别），不用总人口数；总人口是仪表盘数字。
- 人口来源：`life/BigLife`（人口层）→ census 户籍 → `m-p1-resident`（只读，不改户籍）。

## 八 已作废（不要据旧记忆行事）

1. three.js / CityWeb / Vite 渲染栈与体素光栅化烘焙管线（D12 后禁；第二渲染栈不许复活）。
2. "硅基世界不是游戏"的旧定位（D13 已改为 Steam 优先的文明生活游戏）。
3. `DESIGN/proto/entry.html` + `PROGRESS.md` + autopilot + 双执行体那套玩法原型线（旧线；现役入口＝START-HERE + 模块 + HANDOFF）。
4. 旧数字口径（371 天 / 12,361 人 / 第 271 天地球页）。
5. "记忆撤离 / 异步互见"作为首发定义（现为玩法候选）。

## 九 现在的真缺口（按先后）

1. 快照生产端 `src/snapshot.py`（契约已定，未实现）——客户端要先有它才算架构闭环。
2. 订单/库存/交易/授权：首街第二步没有任何模块与契约，这是产品卡点。
3. 表现关键路径：`m-a1-tile → m-a2-bake → m-a3-scene`（tile 只有 1 张）。
4. 运行节奏：世界停在 685（自动线 Disabled）；任务板有 4 件可领但无人在产。
5. 治理欠账：B20 guard 真门禁 / B21 验收防篡改 / B22 状态出仓 / B23 远端租约。

## 十 交接与查事

- 换机器/换 AI：`git switch silicon-earth` → 读 `HANDOFF.md`（第〇节即本文的精简版）→ `python tools/ready.py`（12/12）。
- 交接页由 `tools/handoff.py` 生成、带指纹、`deliver.py` 交付后自动刷新。
- 记忆纪律：本页承载"理解"，盘上承载"事实"，git 承载"历史"；三者冲突时按 盘上 > 本页 > 记忆。
- 2026-12-03 18:44 复核（bm-a 交互窗）：本页对照 CHARTER v2.0 / DECISIONS D1–D14 / HANDOFF 15:31 / ROADMAP / MODULES（19 模块·9 可执行）/ `cph4/canon/L1-silicon-world.md` 逐项核对一致；基线 `silicon-earth` @ 456229f79（含 D14）。同窗新增 **D14：总控=CEO 本人，没有总控电脑**，CEO 可在任意机器任意时间下令、令到即最高优先，无令时各司其职自动化运作。
