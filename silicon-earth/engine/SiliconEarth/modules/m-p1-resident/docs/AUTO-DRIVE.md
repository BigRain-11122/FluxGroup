# m-p1-resident · 自驱推进机制与任务队列 v1.0

> 这个文件是**自动推进的燃料库和台账**，不是给人看的散文。
> 每日推进任务醒来第一件事读它，从「待办」里取第一项做完；做完把状态改成 done 并附证据。
> 任何 AI（包括人工会话）都可以往里追加待办；**只追加、不删除别人的条目**，作废就标 `dropped` 并写原因。

## 一 循环怎么转（四层，缺一不可）

| 层 | 什么时候 | 干什么 | 落点 |
|---|---|---|---|
| 感知 | 每日 09:47 | 只读跑四闸 + 行为漂移，报告不修 | 体检任务 |
| 决策 | 每周日 21:30 | 把体检发现、代码坏味、文档过时**转成新待办追加进本文件** | 本文件「待办」表 |
| 执行 | 每日 10:20 | 从「待办」取**一项**，做完、三闸全绿、commit、写证据 | 本文件 + git |
| 自省 | 每周六 20:00 | 核对本文件 done 条目是否名副其实、有没有空转与回归 | 复盘任务 |

感知只报不修，执行只修不扩张，决策负责让队列永不为空，自省负责防止自嗨。

## 二 取任务的硬规则（执行层照做，不许自由发挥）

1. **一次只做一项**，按「优先级」列升序取第一个 `status=pending` 的条目；做完立即收工，不顺手做第二项。
2. 动手前把该项状态改成 `doing` 并写 `taken_by` / `taken_at`，避免多个会话抢同一项。
3. 完成的定义（三闸缺一不算完成）：
   `cli.py selftest` rc=0 且 `tests/run_all.py --quick` rc=0 且 `tools/world_ops.py validate` rc=0；
   改到行为必须附 `behavior_snapshot diff` 的人数变化与解释。
4. 一项一个 commit（不 push），message 以 `auto-drive <条目ID>:` 开头；代码+测试+spec+文档同一次提交。
5. **同一项连续失败 2 次**：状态退回 `pending`，在「阻塞记录」写复现命令/期望/实际/已排除项，**换下一项，不硬做**。
6. 跑前先看 `git status --short`：若授权路径内已有别人的未提交改动，**本轮让路**，只写一条「检测到工作树被占用，本轮不执行」，不改任何文件。

## 三 禁止清单（碰到就直接停并把原因写进「阻塞记录」）

- `data/regions/*.json`、`data/seed.json`、`data/people.seed27.json` 等**源数据**的任何写入；
  T8 迁移的真实写盘（`migrate-needs --apply --yes`）**永远等人工批准**，不许自动执行。
- `git push`、改 git 配置、`reset --hard`、删文件。
- 改 `m-w2-clock` / `m-w3-settle` / `m-v3-interact` / `m-a1..a4`（只读 `events.jsonl`、`time.json` 可以）。
- 给 `CONTRACTS/`、`tools/` 改已有语义；纯新增可以，但必须单独 commit 并注明「仅新增不改旧语义」。
- 加 LLM 决定行为；为让测试变绿而放宽验收标准或阈值。
- 新拉模型、并行跑压测抢本机资源；重复跑同一个已通过的全量压测。

## 四 待办队列

| ID | 待办 | 优先级 | 状态 | 边界 | 证据 |
|---|---|---|---|---|---|
| AD-001 | `tests/behavior_snapshot.py` 增只读比对模式（`diff` 不落任何盘，去掉 dump 与只读巡检的冲突） | P1 | done | 模块内 tests/ | 2026-12-02 体检执行会话实际踩到：dump 会写 data/behavior/ 与「全程只读」自相矛盾 |
| AD-002 | `tests/test_cli.py` 增 census 端到端用例（在**临时目录**跑 merge/split 往返等价） | P2 | done | 模块内 tests/，禁写真实 data/ | T9 遗留：census 八模块当时只验「可 import」 |
| AD-003 | `docs/behavior-contract.md` 补 `test_cli.py` 与 `migrate-needs` 两处的消费影响说明 | P3 | done | 模块内 docs/ | 文档现只提 test_behavior，命令面已扩 |
| AD-004 | `tests/stress.py` 里 unfinished=0 的提示语改为指向本方案与 T8 文档 | P3 | done | 模块内 tests/ | 现在只说「属设计决策」，没给去处 |
| AD-005 | `tools/world_ops.py` 第 8 步 `eids_all` 重复赋值清理（第 7.5 步已提前定义） | P4 | done | 平台 tools/，**单独 commit 注明仅清理不改语义** | T7 提交说明里已登记的遗留 |
| AD-006 | T8 兜底可达实际写盘（比例待定） | — | done（人工口头授权后执行） | 源数据，比例=10% | CEO 会话令「你自己决定」(2026-12-03)→ 拍板 10%：1266 人清空留 needs_orig，diff 1147 人全为预期两类，三闸全绿，commit 75f5aab81；回滚= migrate-needs --revert |
| AD-007 | `spec/agent-spec.json` 的 commands 只登记 8 条 CLI 命令，与 cli.py 实际 18 命令面脱节（缺 bonds/merge/split/import/gen/wave2/life/powers/coverage/grow 及 migrate-needs --revert）；README §三 census 目录图漏 `grow`。补齐 spec.commands 与 README 该处，纯文档零代码 | P2 | done（人工代做 936872378） | 只许动 spec/agent-spec.json、README.md，禁改 src/ 与 tests/ | cli.py:57-105 实有 18 命令；spec/agent-spec.json:250-262 仅 8 条 CLI 入口；README.md:50 枚举 8 项漏 grow（behavior-contract.md:111 已按 18 清点）；git 2f4241736（--revert 落地）只同步了 cli 用法未同步 spec |
| AD-008 | `cli.py split` 零闸门直写源数据：默认直接覆盖 `data/regions/R01..R09.json`（git 跟踪的户籍真源），无预演、无双开关。改法对齐 migrate-needs：默认 dry-run 只报各区拟写人数与现有文件差异，写盘需 `--apply --yes`；另加 `--parts-out <目录>` 供测试改道（替代 monkeypatch）。同步更新 test_cli 第 7 节调用方式与 behavior-contract 第 118 行「真跑」语义、README/MODULE 的 split 用法行 | P1 | done（人工代做 ece7e2f2a） | 只许动 src/census/parts.py、cli.py、tests/test_cli.py、docs/behavior-contract.md、README.md、MODULE.md；禁碰 data/ | parts.py:30-44 split 对 paths.PARTS 直接 dump_json，无任何开关；paths.py:14 PARTS=data/regions；本文件§三声明 regions 源数据禁自动写；同目录的 migrate-needs 写盘有 --apply --yes 闸门（test_cli.py:146-148 实测 --apply 缺 --yes 返回 2），split 同目标零闸门——执行层一次「同步分区」即可静默覆盖 9 个源文件 |
| AD-009 | `derive`/`bonds` 命令级零覆盖且不可测：CLI 层 derive 无输出改道参数，只能写真实 data/memory.json+bonds.json，测试永远只能「不真跑」。改法：memory/bonds 的 main 与 cli 层暴露 out 改道（底层 derive 已接受 out_path，仅上层未透出），test_cli 增端到端「derive 到临时目录与真实 memory/bonds 逐字节等价、真实 data/ 哈希不变」，顺带补 show 成功路径用例（现仅覆盖缺参与查无此人） | P2 | done（人工代做 ece7e2f2a） | 只许动 src/memory.py、src/bonds.py、cli.py、tests/test_cli.py；禁写真实 data/ | cli.py:74-82 derive 调 memory_mod.main()/bonds_mod.main() 无任何 out 参数；memory.py:40、bonds.py:30 out_path 默认直落 paths.MEMORY/BONDS；test_cli.py:9-11 自述「derive/import/gen 只查入口存在不真跑」，CENSUS_MODULES(test_cli.py:34-43) 亦不含 derive/bonds——命令面唯一没被端到端验证的派生写盘链 |
| AD-016 | **13 个测试文件是「孤岛」——写了但从未进验收闸，其中一个实测已红**：run_all 只跑 9 层，tests/ 实有 19 个 test_*.py，`test_agent_core / test_admit / test_action_entry / test_codex / test_group_calib / test_intents_producer / test_intent_loop / test_opportunities / test_playable_slice / test_rituals / test_ritual_event / test_t8_reach / test_wave3_factions` 均不被 run_all、selftest、test_cli、test_packaging、stress 任何入口引用。改法：①在 run_all stages 增「认知核心」「意图闭环」「 rituals/仪式事件」「机会与玩法切片」「势力与入籍」「T8 可达」等层（合并同类以控制耗时，quick 模式只挂轻层、压测层不挂）；②`test_agent_core.py` 当前 rc=1，两条 FAIL（300 人动作多样性熵 0.72 < 阈值 0.8；「能量洲由在修变富余」势力剖面变化 0% < 阈值 10%）——先复现判定是断言阈值过时还是 T17 之后的真实回归，**若为回归按§二5 退回并写阻塞，不许放宽阈值让它变绿（§三明令）**；③同步 README 层数与 behavior-contract 消费说明 | P1 | pending | 只许动 tests/run_all.py、tests/test_*.py、README.md、docs/behavior-contract.md；src/ 仅允许在「证明是真回归且能定位」时同一次提交内改；禁碰 data/、CONTRACTS/、spec/、其他模块 | `tests/run_all.py:58-70` 仅 9 层清单；tests/ 目录 26 个 .py 中 19 个为 test_*.py；对本轮 13 个逐个 Select-String 五个入口文件均「无人引用（孤岛）」（fingerprint 例外，被 selftest.py 引用）；实测 `python modules/m-p1-resident/tests/test_agent_core.py` → `RC=1`，FAIL 两行原文见上；对照 `tests/test_admit.py` rc=0 证明孤岛并非全部坏掉、是真的没被跑过。台账连带影响：AD-006 配套测试 `test_t8_reach.py`（commit 09f049d4b 新增 78 行）同属孤岛，即 AD-006 的三闸证据实际不含它 |
| AD-010 | 势力账本三原则落进 factions.schema v0.2：heat(a,b) 按半衰期衰减（对齐 REFERENCES #4 记忆分档）、每笔账可落到具体居民记忆、提供主动修复/拒绝和解动作面、第三方按亲疏间接感知不连坐。触发时机=矩阵被 m-w2-clock 真正消费时一并升版，勿提前造空壳 | P2 | pending | CONTRACTS/factions.schema.json + DESIGN/，禁改居民数据与 src/ | 全球玩家共识级教训：Civ6 grievance 只涨不减+连坐+不可宽恕被中欧美玩家一致骂废（来源见 RESEARCH-REVISE-v1.1.md §一/§二 M1，含 CivFanatics/RPS/知乎/b站原话） |
| AD-011 | 二代协议分裂机制防「身份断层」：协议切换永不做时代强制令；切换者写 改宗记忆（lost+kept，断代成为可拥有的伤）；新协议扩展而非替换可读记忆域。先在 DESIGN 定机制，代码随二代玩法立项 | P3 | pending | DESIGN/（机制定义），暂不动代码与数据 | Humankind 首发最大败笔=每时代换文化被骂「换掉了身份和国家」，Humankind 2 官方已改为非强制+深化身份（RESEARCH-REVISE-v1.1.md §二 M2，官方社区与科隆公布原文） |
| AD-012 | 势力叙事节点居民：每势力定义 3~5 个具名节点人物（如老电站总调度、标准局局长），其个人记忆=势力 institutional memory，节点更替=势力「换脑子」；spec group_* 扩展点的具体化设计稿 | P2 | pending | spec/ + DESIGN/（设计稿），实现归后续群体行为扩展 | CK3「角色=棋盘」卖 300 万份、Old World 外交状态直接由记忆与关系修改（设计师手记原话）——势力记忆必须有承载体，否则矩阵是死表（RESEARCH-REVISE-v1.1.md §三.1） |
| AD-013 | snapshot.schema.json v0.1：世界→客户端只读下发协议定契约——schema_version/day/seq/events_from_to/rules_hash/sha256/增量游标；版本不匹配拒渲的协商规则写进 note | P1 | done（人工代做 c918d7f7d） | 只许新建 CONTRACTS/snapshot.schema.json + 自校验脚本，禁改既有契约与 src/ | 评审会决议 REVIEW-VERDICT-v1 §四.1 与技术席 P0：现在所谓"快照"=build_entry.py 静态 HTML，无版本号无法灰度，M1 异步互见的地板 |
| AD-014 | 确定性指纹：time.json 增 world_seed/rules_hash/people_hash 三字段（engine 侧提案格式先行）；next_action/sweep 的 RNG 输入与 tie-break 按 id 排序固化；selftest 增「同输入跨进程逐事件字节一致」项 | P1 | done（模块侧 6779b9e96；engine 侧 time.json 字段属 m-w2-clock 独占，提案已随 AD-015 note 与本单交付） | src/ + tests/；**只读 data/，不改 time.json 本体**（m-w2-clock 独占，格式以提案交对方） | 技术席 P0：engine 用 Random(day*7919) 但 members 顺序取 people.json 列表序，一次 split/merge 重排即改变世界史；可复算承诺没有指纹=空头 |
| AD-015 | factions id 命名空间提案：官方保留 ^F\d{2}$，mod 用反向域名（如 io.modname.faction.xxx）+mod_id 前缀+包体/条数上限；连同「mod 文本=不可信输入」的注入面净化要求（45 个 LLM 叙事节点消费 trigger 字段前必须包裹）写成 schema note | P2 | done（人工代做 cc59fc2f2） | 只许改 CONTRACTS/factions.schema.json 的 note/description 与新增提案文档，不动既有字段语义 | 技术席：faction 限 ^F\d{2}$ 最多 99 个必然与 mod 撞号；relation.trigger 自由文本直入 LLM 输入，llm_policy.gate 只净化输出 |

## 五 完成台账

| ID | 完成时间 | commit | 三闸 | diff |
|---|---|---|---|---|
| AD-001 | 2026-12-02 | e843a087b | selftest 0 · quick 0 · validate 0 | behavior diff 0 人变化：仅改快照工具命令面与测试，未触规则引擎，无行为漂移 |
| AD-002 | 2026-12-02 | 16a13244d | selftest 0 · quick 0 · validate 0 | behavior diff 0 人变化：纯测试新增（census merge/split 端到端两轮往返），未触引擎，无行为漂移 |
| AD-003 | 2026-12-02 | 51312e92e | selftest 0 · quick 0 · validate 0 | 纯文档改动（behavior-contract 补两处消费影响说明），未触代码与引擎，diff 必然 0 人 |
| AD-004 | 2026-12-02 | 7d9bdd487（人工代做） | selftest 0 · quick 0 · validate 0 | 本会话未改代码，仅核验：提示语已指向 T8 与 AUTO-DRIVE(AD-006)，压测实际打印正确，85 项全过；按「done 名副其实」登记 |
| AD-005 | 2026-12-02 | 4e09ed76a（人工代做） | selftest 0 · quick 0 · validate 0 | 本会话未改代码，仅核验：第 8 步与 7.5 步重复的 `eids_all` 赋值已删、注释已标注，validate 19 模块全通过；未新增 tools/ 提交（改动已由他人在 4e09ed76a 落地） |
| AD-008+009 | 2026-12-03 | ece7e2f2a + afff978f3（人工代做） | selftest 0 · quick 0 · validate 0 | split 预演/双开关/改道三态实测；derive --out 与真实 data 逐字节等价；冒烟 42→48 断言；真实 data/ 目录哈希前后不变（948fc082/830d9393）；纯工具与测试改动，无行为漂移 |
| AD-007 | 2026-12-03 | 936872378（人工代做） | selftest 0 · quick 0 · validate 0 | spec.commands 8→19 与 cli 18 命令面逐字对齐（自校验脚本 PASS：spec 仍缺=无）；README 补 grow；纯文档零代码，无行为漂移 |
| AD-013 | 2026-12-03 | c918d7f7d（人工代做） | selftest 0 · quick 0 · validate 0 | snapshot.schema v0.1 + 自校验 7 项（可实现/可复算/五类负控全拒）；run_all 9→10 层；README 层数同步；无行为漂移 |
| AD-014 | 2026-12-03 | 6779b9e96（人工代做） | selftest 0 · quick 0 · validate 0 | 指纹脚本 + selftest 34→38（含跨进程逐字节一致与真打乱负控）；负控首版被抓未真打乱，修正后有效；sweep_digest=b6163f53… 记录在案 |
| AD-015 | 2026-12-03 | cc59fc2f2（人工代做） | selftest 0 · quick 0 · validate 0 | note 五条纪律在位、字段语义零变化（机检 13 项全 True）；如实记录 schema 防不了伪装号段→加载器按 mod_id 前缀隔离成验收项；无行为漂移 |

> **本轮收口（2026-12-02 执行体 run3）**：AD-001~005 全部 done、AD-006 保持 blocked-人工。四闸复跑：selftest 0 · quick 0 · validate 0 · behavior diff 0 人（跨度外 29 人 67 条，属既有基线，无新增漂移）。**队列已空，等决策层补充待办。**
>
> **本轮收口（2026-12-03 执行体 run5）**：工作树干净、分支正确，队列无 pending（AD-001~005 done、AD-006 blocked-人工），未取任务未改代码。四闸复跑：selftest 0 · quick 0 · validate 0 · behavior diff 0 人（跨度外 29 人 67 条，与既有基线一致，含他人 `migrate-needs --revert` 提交 2f4241736 后仍无漂移）。**队列已空，等决策层补充待办。**
>
> **本轮收口（2026-12-03 决策层）**：巡检前 pending=0（AD-001~005 done、AD-006 blocked-人工），按§七补盲。新增 AD-007（spec/README 命令面与代码脱节）、AD-008（split 直写源数据零闸门，P1）、AD-009（derive/bonds 命令级不可测）共 3 条，未凑数。台账回看近 7 天：AD-001~005 五条 done 的 commit（e843a087b/16a13244d/51312e92e/7d9bdd487/4e09ed76a）逐条 git 核验存在，AD-005 改的是平台 tools/world_ops.py（在模块路径过滤之外，已单独 show 确认），三闸证据齐全，无「只改代码未补测试/文档」的悬空项；唯一遗漏是 2f4241736 落地 --revert 时未回填 spec.commands，已并入 AD-007。未跑压测与模型，全程只读巡检 + 本文件单文件追加。
>
> **本轮收口（2026-12-03 人工执行批次）**：CEO 令「现在就给我去修好问题」后，人工代做六项：AD-008/009（ece7e2f2a+afff978f3）、AD-007（936872378）、AD-013（c918d7f7d）、AD-014（6779b9e96）、AD-015（cc59fc2f2），每项独立 commit + 三闸复跑。基线变化：selftest 34→38 项、run_all 9→10 层、CLI 冒烟 48 断言。零漂移双验证：sweep_digest 与 AD-014 提交时逐字节一致（b6163f53…），对 _t8_pre 基线的 diff 仍只有 T8 那一次 1,147 人两类变化，本轮六项全部零行为漂移。真实 data/ 全程只读（目录哈希 948fc082/830d9393 前后不变）。剩余 pending 3 条（AD-010/011/012）均为等触发时机的设计项，非欠账。
>
> **自省新增两条纪律（本批次踩坑实录，已入 LESSONS.jsonl）**：①负控自身必须被负控——两次"假负控"（`or True` 恒真、`people[:10]+people[10:]` 未真打乱），任何"证明检查器有效"的断言要先证明它会失败；②测试输出与临时文件一律在 Python 内捕获或读写，不经 shell 重定向——PowerShell 默认写 UTF-16，会伪装成解码失败/数据损坏。
>
> **本轮收口（2026-12-06 决策层）**：巡检前 pending=3（AD-010/011/012）、doing=0、blocked=0，按§七「≥2 只补 1 条最有价值」新增 AD-016 一条，未凑数。台账回看近 7 天：AD-001~005、007~009、013~015 及 AD-006 共 12 个登记 commit（e843a087b/16a13244d/51312e92e/7d9bdd487/4e09ed76a/75f5aab81/936872378/ece7e2f2a/afff978f3/c918d7f7d/6779b9e96/cc59fc2f2）逐条 `git log -1` 核验全部存在、message 与 diff 说明相符，无悬空项。**新发现的台账缺口不是「没提交」而是「提交在但测试没进闸」**：12-03 之后 T15/T17/T8-30% 三笔新工（deb0c6e6e/614c7d60e/09f049d4b）各带新代码与新测试，但 run_all 层清单未随之扩展，导致新增测试全部成为孤岛，AD-006 的三闸证据实际不含其配套 test_t8_reach；并已实测 test_agent_core rc=1（两条 FAIL 见 AD-016 证据列）——即「三闸全绿」目前证明不了认知核心不回归。本轮只读巡检（跑 test_agent_core/test_admit 两个单元文件，未跑压测与模型，未碰 data/），全程仅追加本文件。
>
> **下轮候选（本轮已达「只补 1 条」上限，未新增，留此备忘）**：`src/census/llm_fill.py`（366 行，T15 deb0c6e6e 引入）零测试引用，且写 `data/voices/*.jsonl` 与 manifest 用裸 `open(...,"w"/"a")`（llm_fill.py:262、270、356、364）而非全模块统一的 `store.dump_json` 原子写（migrate_needs.py:16 明写「与全模块同一原子写」），中断即留半行 JSONL；另 cli.py 全文无 `llm_fill`/`agent_core`/`cognition` 注册（Select-String 零命中），故 AD-007 刚对齐的 spec.commands=19 与 README 命令面已经再次滞后于 T15/T17 的两个新入口。二者各可成一条，下轮连同 AD-016 执行结果一并评估。
>
> **本轮附带实测（给上面那条候选补证据）**：巡检结束前 `git status --short` 显示 `data/voices/resident-voices.jsonl` 与 `manifest-residents-latest.json` 处于 M（未提交）状态，mtime 2026-12-06 21:24:40、前者已达 1.79 MB——正是 llm_fill.py 的 OUT_R/MANIFEST_R（262/270 行裸 `open(...,"a"/"w")`）。本会话从未写 data/，即该路径此刻有会话外进程在做非原子追加写，「中断留半行 JSONL」不是假想风险而是活跃风险，下轮可据此把候选转正。
> **本层自查失误（记入纪律，避免重犯）**：曾在模块目录内用相对 pathspec `modules/m-p1-resident` 跑 `git status`，git 只报了一句 `could not open directory .../modules/m-p1-resident/modules/` 就返回空，被我误读成「工作树干净」。以后核验工作树一律从仓库根跑或用绝对 pathspec，并把 stderr 当失败信号而不是空结果。

## 六 阻塞记录

| 时间 | 条目 | 复现命令 | 期望 | 实际 | 已排除 |
|---|---|---|---|---|---|
| 2026-12-02 | AD-006 | `cli.py migrate-needs --ratio X --apply --yes` | 人工批准后写盘 | 未获批准，保持 dry-run | 已排除脚本问题：预演 rc=0、缺 --yes 正确拒绝、regions 哈希未变 |
| 2026-12-02 23:15 | 本轮执行层（run4） | `git status --short` | 授权路径干净、可取 pending 项 | 检测到工作树被占用，本轮不执行：`src/migrate_needs.py` 存在非本会话的未提交改动（migrate-needs --revert 在途工作，test_cli.py 亦已出现配套 --revert 断言） | 非本会话产出（本会话只跑过 git 只读检查）；未触碰任何源码/测试/源数据，仅此一行登记 |

## 七 自省（决策层与自省层照做）

- 每次复盘核对：done 条目的 commit 是否真含测试与文档、三闸是否真跑过、有没有「改了但没提交」的悬空项。
- 空转检测：同一命令在同一轮里跑第二次即判空转，写进复盘并停止。
- 队列快空了（pending 且非 blocked 的项 < 2）时，决策层必须现场巡检生成新待办：
  优先找「文档与代码不一致」「测试盲区」「只读命令却写盘的脚本」这三类，它们最容易真咬人。
- 每次推进最多新增 3 条待办，不许为了凑数造待办。
