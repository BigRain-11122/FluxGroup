# 硅基世界 · 玩法系统确定性规则 v1（2026-12-08）

> 配套 `DESIGN/spec/gameplay-systems-spec-v1.json`。本文件只解释规则，不改契约；冲突时以 JSON、agent-spec.json、world.schema.json 为准。

## 0 公共确定性契约（九系统共用）

1. 输入固定为：按 `(day,id)` 排序的事件流快照 + 世界公开日 + 区/人/记忆/关系快照 + 玩家所在区。除此之外不读系统时钟、不掷骰子、不问模型。
2. 时间基准同 `agent-spec.json`：`ctx.today` 显式值 > `time.json.day` > `max(memory.day)` 兜底。公共日只判「近 7 天」，记忆可见性仍用本人最新记忆日。
3. 输出是「机会提案」：一个动词 + 一个事件草案 + 引用的触发事件 id。规则按 `order` 升序，**首个命中即返回**；`default` 兜底为不生成机会。
4. 候选取 `max(day,id)`：按 day 降序、同日 id 字典序降序；仍并列取 id 字典序最小。同输入两次输出字节一致。
5. 动词只有 **帮 / 问 / 记 / 建**；事件型只有 `help/teach/breach/build/repair/blackout/weather/slip`；记忆 kind 只有 `given/taken/kept/lost`；经济只有记忆、关系、算力。
6. 收益不进钱包：`weights.cost` 是既有算力消耗口径，断电走 `blackout` → `lost` 记忆，关系走 `witnesses` 与 `kept` 记忆，没有金币/抽卡/皮肤/体力条。
7. 区字段只读 `positivity` 与由它推导的 `state` band；计算归 `m-w3-settle`，本规格不改任何数值公式。
8. `verb` 字段只准 `帮/问/记/建` 四值；帮修/调配/找回/转述/结案是四动词的情境，只写 `subaction`，不是独立动词。
9. 资产每个 AD 号都带 `prototype_only: true`：POLYGON 无商业授权，仅原型参照；实际只有 47 个唯一 AD 号（缺 AD-004），不声称 48 全归位。

## 1 与居民规则的接口：只读事件流，不写世界

- 与 `cli.py next` 同构：`agent.py next_action` 是 ordered_rules，本规格九条 `priority_chain` 也是 ordered_rules；差异只在输出是「机会提案」而不是「居民下一步」。
- 入口选择器复用居民规则：找人用 `find_unrecognized` 同款（`lost` + `unrecognized` 非空），模糊丢失用 `vague_loss` 同款（`lost` + `unrecognized` 空），偿还窗口同样 7/30 天口径。
- 玩法模块对 `events.jsonl`、`time.json`、`regions.json`、`people.json`、`memory.json`、`bonds.json` 全部只读；它们分别由 m-w2-clock / m-w1-regions / m-p1-resident 持有。
- 玩家确认一个动词后，**唯一**写操作是 `tools/act.py` 以 `by=player` 追加一条事件；`actors` 只放被帮/被讲的真实居民 P 编号，玩家没有 P 编号。
- 记忆、关系、区数值由既有派生链产生：事件 → `memory.json`（`derive_rules`）→ `bonds.json`（居民之间）→ `positivity/state`。玩法系统不写这三个派生文件，也不产生玩家记忆与玩家户籍。
- 关系经济在玩家侧表现为「目击者 + 被帮居民的 kept 记忆」叠加，不是给玩家新建一条 bond 行；玩家不是居民，`a/b` 外键不成立。
- 每个已执行动作必须三处留痕：事件流一条 `by=player` 事件、某人一条对应 `event_id` 的记忆、区状态原因链能查到该 `event_id`。缺一处即判失败。

## 2 weather / time 的关系

- `weather`、`slip`、`blackout` 都是既有事件型，只作为来自模拟的入口信号；不新增天气状态机、不新增季节数值、不写回时间文件。
- 势力敏感度只读 `faction-profiles.json` 的 salience：能量方 `blackout=1.6/weather=1.4`、产能方 `weather=1.2`、封锁区 `blackout=1.3/slip=1.3`、法规方 `slip=1.3`。近 7 天同区有该类事件且 salience>1.0 才开入口，不在本文件另造乘数公式。
- `drive_rules` 的算力/温度缺口仍由居民模块计算（blackout→算力 +0.5、weather→温度 +0.4、slip→温度 +0.2，再乘 salience）；玩法只消费「谁缺什么」，不替居民决定需求。
- 算力配额直接消费 `modules/m-w3-settle/supply.py` 的纯函数 `supply(day, regions_state, events)`，返回 `quota/price/why`，`price≥2.0` 的 `blackmarket` 就是黑市信号。该函数已在 m-w3-settle 实现、只是尚未接 m-w2-clock；SYS-02 只读调用、不等接线，`supply.json` 是派生物不当世界输入，quota/price 也不是第二货币。
- 三档时间不变：30 秒看哪个区在亮，10 分钟做一件事留一条事件，30 天看承诺到期/跨 band/有人忘了你。天气事件在这三档里只影响入口，不影响日历。

## 3 九系统的确定性链（每条首中即返；括号内为 `动词/事件型`，情境词是 subaction）

### SYS-01 维修店订单｜产能方｜AD-027/022/021/042
- 入口：同区近 7 天有居民发起的 `repair`（无 `by` 字段）；或同区可见 `lost` 且 `unrecognized` 空。
- 规则：订单未闭环 = 该事件 id 未出现在任何 `by=player` 的 repair 事件 `causes` 中；同区同日同事件集合必得同一订单。
- 回应：`repair/help` by=player → 当事人 `kept`；区 `positivity/state` 走既有公式。
- 链：`P1 入口 && 近7天blackout → ask_supply(问/teach)；P2 入口 && 未闭环 → repair_order(帮/repair)；P3 已帮 && 记不住 → memorize(记/help)；P4 default → none`。
- 指标：订单完成率、纪念物收藏数（均按 events.jsonl 可复算）。

### SYS-02 算力配额调配｜能量方｜AD-001/019/047
- 入口：同区近 7 天有 `blackout` 且 salience.blackout=1.6；或居民 `needs` 含算力且该 blackout 未处理；或 `supply()` 给出 `quota<1.0` / `price≥2.0`（`why` 含 blackmarket）。
- 规则：同一 blackout 事件 id 只允许一次闭环调配，判据同 SYS-01 的 `causes` 查重；恢复日 = 首个「有 by=player 动作且当日无新增 blackout」的日子。
- 回应：`repair/help` → 当事人 `kept`；原 blackout 仍按居民规则写当事人 `lost` + `unrecognized`。
- 链：`P1 入口 && blackout未引用 → emergency_repair(帮/repair)；P2 入口 && (近7天breach || supply.why含blackmarket) → ask_blackmarket(问/teach)；P3 待处理排队居民 → queue_help(帮/help)；P4 default → none`。
- 指标：断供恢复时间、blackout 簇减少数、配额回升天数（按同一 `supply()` 快照复算）。

### SYS-03 记忆寻人｜边境帮派｜AD-029/038/036
- 入口：同区可见 `lost` 且 `unrecognized` 非空（与居民 `find_unrecognized` 同选择器）；或近 7 天 `breach` 且 salience=1.4。
- 规则：案件 id = 该 `lost` 记忆的 `event_id`；结案 = 有 `by=player` 的 help 引用它；误判 = 结案后 7 天同一人又产生指向同一人的 `lost`。
- 回应：`teach` → `given`，`help` → 求助者 `kept`；走形来自不同居民各自派生，不新增字段。
- 链：`P1 入口 && 未结案 → find_unrecognized(问/teach)；P2 已有teach && 未结案 → close_case(记/help)；P3 结案后复失 → recheck(问/teach)；P4 default → none`。
- 指标：结案率、误判率。

### SYS-04 协议解读｜协议方｜AD-018/006/020/025
- 入口：同区可见 `lost` 且 `unrecognized` 空；或近 7 天 `teach` 且 salience=1.5。
- 规则：解读成功 = 由 `by=player` 的 teach 派生的 `given` 记忆且 `causes` 指向该 `lost` 的 event_id；不凭台词文本判定。
- 回应：`teach` → `given`，`help` → `kept`；跨协议「读不懂」就是 `lost` 的可见性差异。
- 链：`P1 入口 && lost未被teach引用 → vague_loss(问/teach)；P2 已有teach && 记不住 → record_reading(记/help)；P3 default → none`。
- 指标：跨协议解读成功率。

### SYS-05 选边建造｜无主｜AD-023/031/045/024/043
- 入口：同区近 7 天 ≥2 个不同 actor 的 `build` 且 positivity 在 waiting(40–54)/dispersing(25–39)；或近 7 天 `help` 且 salience=1.4。
- 规则：同一居民 build 事件只被一个 `by=player` 的 build 采用；采用数按区去重，不按作品数累加。
- 回应：`build` → 受益居民 `kept`；`teach` → `given`；区状态由既有 band 规则变化。
- 链：`P1 两个不同actor的build → ask_both_sides(问/teach)；P2 入口 && 未被采用 → build_shared(建/build)；P3 default → none`。
- 指标：街区采用数。

### SYS-06 传闻转述｜裂谷派系｜AD-034/041/032
- 入口：同区近 7 天有 `witnesses`≥2 的事件且同区有 help/repair；或 salience.help=1.5/repair=1.3。
- 规则：转述链以原事件 id 为锚，同一锚可转多个区；不同居民各自派生 `given` 造成版本差异，不写「传闻真假」新字段。
- 回应：`teach` → `given`，`help` → `kept`；名声覆盖区按 `region_id` 去重。
- 链：`P1 目击者中有本区居民 → ask_witness(问/teach)；P2 已有teach && 听众跨区 → relay(记/help)；P3 default → none`。
- 指标：名声覆盖区数。

### SYS-07 真档保全｜封锁区｜AD-033/044/005/014
- 入口：同区近 7 天 `blackout` 或 `slip` 且对应 salience>1.0；或同区可见 `lost` 且 `unrecognized` 空。
- 规则：保全 = help 引用该 lost 的 event_id 且 7 天内无 `breach` 再引用同一 id；断供造成的 `lost` 仍由居民规则派生。
- 回应：`help/repair` → `kept`；`blackout` 触发的 `lost` 照常发生。
- 链：`P1 入口 && 未保全 → secure_archive(记/help)；P2 当日blackout/slip → repair_cache(帮/repair)；P3 default → none`。
- 指标：真档保全数。

### SYS-08 评级作证｜资本方｜AD-035/002/008/042
- 入口：同区近 7 天 `breach`（salience=1.5）或 `help`（salience=1.4）。
- 规则：被引用次数 = `by=player` 的 help 事件 id 出现在其他事件 `causes` 中的去重事件数；引用链全在事件流，不是玩家记忆。
- 回应：`help` → 当事人 `kept`；`teach` → `given`。
- 链：`P1 breach未被help引用 → ask_rating(问/teach)；P2 有teach && 有入口 → witness(记/help)；P3 default → none`。
- 指标：被引用为证人的次数。

### SYS-09 清账案卷｜法规方｜AD-013/046/037
- 入口：同区近 7 天 `breach/slip` 且 salience=1.6/1.3；或同区有可见 `lost`（案件从真实事件生成）。
- 规则：同一 breach/slip 事件 id 一案；结案靠 help 引用；误判 = 7 天内同一 id 再被新 breach 的 causes 引用。
- 回应：`teach` → `given`，`help` → `kept`；案卷不新增事件型。
- 链：`P1 入口 && 未被teach引用 → ask_case(问/teach)；P2 有teach && 有未闭环lost → close_case(记/help)；P3 复现breach → recheck(问/teach)；P4 default → none`。
- 指标：结案率、误判率。

## 4 为什么不是九个独立小游戏

- **同一动词集**：九系统只用帮/问/记/建，没有第二套操作界面，也没有模式切换弹窗。
- **同一事件流**：九个系统的动作都追加到 `events.jsonl`，同一条事件被记忆、关系、区数值共同消费；动一处别处变。
- **同一经济**：产出只有记忆、关系、算力；AD 号是势力空间语言（看到厂房/黑市就知道谁在管），全部标 `prototype_only: true`，47 个唯一号、缺 AD-004，不作商业授权或换皮菜单。
- **同一入口源**：机会全部由模拟数据筛出（事件、记忆、bonds、needs、positivity、salience），没有任务表或每日清单；不打架也能推进。
- **唯一失败**：没人记得你做过什么——`kept/given` 过期、`unrecognized` 出现，就是输；不是分数归零。

## 5 验收与反例

- 用 JSON 的 P1–P11 断言逐条跑（P10 供给信号只读、P11 资产原型参照）：事件型/动词/kind 白名单、三处留痕、确定性、只读世界、无新经济、时间基准、受益人真实、指标可复算。
- 反例：某系统出现独立货币、任务面板、模式弹窗、随机掉落、玩家 P 编号或直接写 time/regions/memory/bonds 文件——任一出现即判该系统不合格。
