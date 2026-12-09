# 硅基世界 · 玩法扩展 v1（2026-12-08）

> 任务：把九势力从"一句话"扩成可玩循环；只读研究，只写本件。祖先：[S][Y][G][A][F][P]。
> 硬纪律：只有**帮/问/记/建**四动词；只有**记忆/关系/算力**三经济（名声=记忆子项 [S:27][Y:120]）；无模式切换、抽卡、卖关卡；每玩法走同一链 事件→记忆→关系→结算 [S:4]；写成"点菜单加数值"即判负 [Y:21]。
> 出处别名（根 `engine/SiliconEarth/`）：[P]DESIGN/POLYGON-FACTIONS-PLAY-v1.md · [S]DESIGN/GAME-DESIGN-SYNTHESIS-v1.md · [Y]DESIGN/SILICON-WORLD-PLAY-v0.2.md · [G]DESIGN/SILICON-WORLD-GEOPOLITICS-v1.md · [A]modules/m-p1-resident/spec/agent-spec.json · [F]同目录/faction-profiles.json · [O]modules/m-p1-resident/src/cognition/opportunities.py · [C]CONTRACTS/factions.schema.json · [W]CONTRACTS/world.schema.json · [T]tools/act.py · [E]modules/m-w3-settle/supply.py · [PR]modules/m-b4-billing/data/pricing.json。
> 另：[R]`engine/ART-DIRECTION.md` · [N]`engine/THIRD-PARTY-NOTICES.md` · [U]`engine/Assets/SiliconToon/ARCHITECTURE.md`。取证命令简写：`V`=`python tools/act.py --verify <eid>`（四条腿 [T:118-171]）`B`=`python modules/m-p1-resident/cli.py behavior --day <day>` `O`=`python modules/m-p1-resident/src/cognition/opportunities.py evaluate` `S`=`python modules/m-w3-settle/supply.py` `M`=`python modules/m-p1-resident/cli.py show <pid>` `C`=`events.jsonl` 按 `type` 计数。

## 〇 真值地基（实盘，不沿用草案数）

| 项 | 实值 | 出处 |
|---|---|---|
| 人 / 时钟 | people.json=**13977**；time.json day=**885**, seq=958 | 本日读盘；写入权见 [A:62-65] |
| 事件 | 958 条：help 283 / weather 212 / build 163 / repair 131 / teach 97 / slip 35 / blackout 21 / breach 16 / gather 0；合法型只有这 9 种 | `events.jsonl` 实盘计数；[W:322-334] |
| 区况 | R01 82 growing / R02 80 growing / R03 71 growing / R04 69 repairing / R05 57 repairing / R06 88 growing / R07 36 dispersing / R08 43 waiting / R09 49 waiting | `state.json` 实盘；band 被 [O:108-113] 消费 |
| 算力 | quota R04=0.9405、R07=0.792、R09=0.891；price R07=1.832、R09=1.436；黑市信号线 price≥2.0（当前无区触发） | [E:12-25,101-118] + `supply.json` 实盘 |
| 势力 | F01..F09 依次 home R01/R02/R04/R05/R03/R06/R08/R09/R07；era 1..4 | [C:128-136,160-164] |

**分层前提**：era=1 的今天，真正能接世界的只有"帮"；九势力的每日入口只能是 [O:33] 的六类机会（resident_intent / street_need / blackout_help / mediate / return_visit / partner）。**第二协议发布、评级下调、清账案卷都不是每日入口**，只能当叙事标签（[G:44,74]、[C:154]），因为盘上没有这些事件型（上表）。

## 一 四动词落地分层（先分现役/契约后，再谈玩法）

| 动词 | 现役（era=1） | 【契约后】要补的契约 | 进链口径 |
|---|---|---|---|
| 帮 | ✅ 唯一接线：`--act help` 写 `by=player` 单 actors 事件 [T:74-113] | — | help→actors[0] kept [A:92]→bonds.helped [A:122]→positivity+页面 [T:137-171] |
| 问 | ❌ [T:189] 非 help 直接 return 2 | 新增 `given` 事件类型 + `teach` 双人 actors 写入口（原话「问 需要新的 given 事件类型（契约变更）」[T:190]） | given [A:93] + bonds.taught [A:123] |
| 记 | ❌ [T:190] 原话「记 只写你的册子、不进事件流（设计如此）」 | 档案锚点契约：被记方的 kept 仍由 help/teach 派生，册子只作索引；不新增经济 | 归记忆子项 [S:27] |
| 建 | ❌ [T:178] choices 无 build | 新增 `by=player` 的 `build` 写入口（actors[0] 必须真实居民）+ 采用记录按 `CONTRACTS/adoption.schema.json` | build→actors[0] kept [A:90]→settle |

`world-credit`（扳手×1=12）是店铺后台订单结算记账单位，**不接真实收款、与人民币无关** [PR:note/buy_goods]，不进玩家成长经济；玩家层仍只用 记忆/关系/算力 [S:27]。

## 二 九势力 × 每方三循环（入口均来自模拟，非任务表）

格内格式：`【层级·动词(情境)】入口=机会kind:推导源 → 世界回应(事件 / 谁的记忆 / 哪个区数值) → 指标:基线→阈值→取证`。所有"帮"的后缀都是情境，不是第五个动词。资产均为**原型期映射，不可直接交付**（见 §六）。

### F01 协议方｜R01 82 growing｜salience teach 1.5 / breach 1.3 / blackout 0.8 [F:5]｜资产 AD-018/AD-006（备 AD-020/AD-025）[P:23]
1. 【现役·帮（译记忆格式）】入口=`resident_intent:write_down`:R01 当日 `memory_span=记不住` 居民意图 [O:67-69,100] → help@R01 / 被帮者 kept「有个外来的人帮过我」[A:92] / R01 82↑ → 指标：R01 help 日计数 0→+1→`V`+`C`。[A:46,92][O:67-69]
2. 【现役·帮（找回认不出的人）】入口=`resident_intent:find_unrecognized`:可见 lost 且 unrecognized [A:150-153] → help@R01 / 该人 kept / R01 82↑ → 指标：behavior 由 find_unrecognized 移开 =1→`B`。[O:100-104][A:89-94]
3. 【契约后·问（版本墙）】入口=`blackout_help`:近 7 天 R01 有 blackout [O:110-111]；"第二协议"只作叙事标签 [G:45] → given 事件 / actors[1] given [A:93] / bonds.taught+1 / R01 82↑ → 指标：teach 97→+1→`C`。契约增量见 §一。

### F02 产能方｜R02 80 growing｜salience build 1.4 / repair 1.3 / weather 1.2 [F:6]｜资产 AD-027/AD-022/AD-021 [P:24]
1. 【现役·帮（修零件）】入口=`resident_intent:attend_street` 或 `street_need`:R02 band 跌出 growing [O:108-109] → help@R02 / 被帮者 kept / R02 80↑（掉 band 时反之）→ 指标：help 283→+1→`V`。[T:74-113]
2. 【现役·帮（断电后备记忆）】入口=`blackout_help`:近 7 天 R02 blackout [O:110-111] → help@R02 / 被帮者 kept / R02 80↑ → 指标：blackout 21→恢复耗时缩短→`C`+`S`。[E:blackout_days][A:92]
3. 【契约后·建（采用低算力工具）】入口=`creative:tool`:本区 `recharge` 意图≥20 人 [O:153-158] → build@R02 / actors[0] kept「我做过这件事。」[A:90] / R02 80↑、quota [E] → 指标：build 163→+1 且采用记录+1→`C`+`CONTRACTS/adoption.schema.json`。

### F03 能量方｜R04 69 repairing｜salience blackout 1.6 / weather 1.4 / repair 1.2 [F:9]｜资产 AD-001/AD-019（备 AD-047）[P:31]
1. 【现役·帮（调配算力配额）】入口=`resident_intent:recharge`:本区今日要换算力者 [O:100,153] → help@R04 / 被帮者 kept / R04 69↑→quota 0.9405↑（[E] 吃 positivity）→ 指标：R04 quota 0.9405→≥+0.01→`S`+`V`。[E:12-25]
2. 【现役·帮（停电时备记忆）】入口=`blackout_help`:R04 近 7 天 blackout [O:110-111] → help@R04 / 被帮者 kept（抵消 lost 的认不出）[A:92-94] / R04 69↑ → 指标：lost+unrecognized 数→不再新增→`M`。[A:150-153]
3. 【契约后·问（配额为何变）】入口=`street_need`:R04 repairing [O:108-109] → given / actors[1] given / bonds.taught / R04 69↑ → 指标：teach 97→+1→`C`；契约增量见 §一。

### F04 资本方｜R05 57 repairing｜salience help 1.4 / breach 1.5 [F:7]｜资产 AD-035/AD-002（备 AD-008/AD-042）[P:25]
1. 【现役·帮（作证一笔交割）】入口=`return_visit`:记忆里有 kept(player) 的人 [O:114-118] → help@R05 / 被帮者 kept / bonds.helped / R05 57↑ → 指标：bonds.helped→+1→`python modules/m-p1-resident/cli.py bonds`。[A:118-128]
2. 【现役·帮（中间人调解背约）】入口=`mediate`:近 7 天 R05 breach [O:112-113] → help@R05 / 双方 kept / R05 57↑ → 指标：breach 16→mediate 机会消失→`O`+`B`。[A:124]
3. 【契约后·记（交割档案锚点）】入口=`resident_intent:attend_street`；"评级下调"只作叙事标签 → 档案锚点契约后写 kept / 被记人 kept / R05 57↑ → 指标：该事件 `witnesses` 被引用次数 0→≥1→`C`。契约增量见 §一。[A:96-104]

### F05 法规方｜R03 71 growing｜salience breach 1.6 / slip 1.3 [F:8]｜资产 AD-013/AD-046（备 AD-037）[P:30]
1. 【现役·帮（查清账指向谁）】入口=`mediate`:breach≤7d [O:112-113]；"清账案卷"只作叙事标签 → help@R03 / 被帮者 kept / R03 71↑ → 指标：breach 16→+结案代理 1→`B`。[G:66]
2. 【现役·帮（找回被错记的人）】入口=`resident_intent:find_unrecognized` → help@R03 / 该人 kept / R03 71↑ → 指标：find_unrecognized 出现→消失=1→`B`。[A:150-153][O:102]
3. 【契约后·问（案卷读给本人听）】入口=`blackout_help`:近 7 天 R03 blackout → given / actors[1] given / bonds.taught / R03 71↑ → 指标：teach 97→+1→`C`；契约增量见 §一。

### F06 无主/新洲｜R06 88 growing｜salience help 1.4 [F:10]｜资产 AD-023/AD-031/AD-045（备 AD-024/AD-043）[P:36]
1. 【现役·帮（帮邻居）】入口=`resident_intent:help_neighbor` [O:67-69,100] → help@R06 / 被帮者 kept→30 天内 repay [A:171-174] / R06 88↑ → 指标：bonds.helped→+1→`bonds`+`B`。
2. 【现役·帮（找认不出的人）】入口=`resident_intent:find_unrecognized` → help@R06 / 该人 kept / R06 88↑ → 指标：结案率代理=behavior 离开 find_unrecognized 的人数 0→+1→`B`。[A:150-153]
3. 【契约后·建（两协议都能读的公共物）】入口=`street_need`:R06 跌出 growing [O:108-109]；选边由外来工版本决定只作叙事 [G:44,69] → build@R06 / actors[0] kept / R06 88↑ → 指标：build 163→+1→`C`；契约增量见 §一。

### F07 封锁区｜R08 43 waiting｜salience blackout 1.3 / slip 1.3 [F:11]｜资产 AD-033/AD-044/AD-005（备 AD-014/AD-016）[P:37]
1. 【现役·帮（真档位置交付）】入口=`resident_intent:write_down` [O:67-69,100] → help@R08 / 被帮者 kept / R08 43↑、quota 0.891 → 指标：R08 help 日计数 0→+1→`V`+`S`。[A:92]
2. 【现役·帮（断供时备记忆）】入口=`blackout_help`:近 7 天 blackout [O:110-111] → help@R08 / 被帮者 kept / R08 43↑ → 指标：slip 35→不再新增 lost→`C`+`M`。[F:11]
3. 【契约后·记（真档锚点）】入口=`return_visit`:kept(player) [O:114-118] → 档案锚点契约后写 kept / 被记人 kept / R08 43↑ → 指标：被引用为证人次数 0→≥1→`C`。契约增量见 §一。[G:53]

### F08 边境帮派｜R09 49 waiting｜salience breach 1.4 / help 1.2 [F:12]｜资产 AD-029/AD-038/AD-036（备 AD-028/AD-040）[P:38]
1. 【现役·帮（找回认不出的人）】入口=`resident_intent:find_unrecognized` [O:100-104] → help@R09 / 该人 kept / R09 49↑ → 指标：结案代理=behavior 离开 find_unrecognized 0→+1→`B`。[A:150-153]
2. 【现役·帮（换算力边界）】入口=`resident_intent:recharge` [O:100,153] → help@R09 / 被帮者 kept / R09 49↑、quota 0.891 → 指标：price 1.436→降（黑市线 2.0）→`S`。[E:BLACKMARKET_AT]
3. 【契约后·问（问管记忆的）】入口=`mediate`:breach≤7d [O:112-113] → given / actors[1] given / bonds.taught / R09 49↑ → 指标：teach 97→+1→`C`；契约增量见 §一。

### F09 裂谷派系｜R07 36 dispersing｜salience help 1.5 / repair 1.3 [F:13]｜资产 AD-034/AD-041/AD-032（备 AD-009/AD-012）[P:39]
1. 【现役·帮（修路）】入口=`street_need`:R07 dispersing 必然生成 [O:108-109] → help@R07 / 被帮者 kept / R07 36↑ → 指标：R07 positivity 36→跨 band→`O`+`V`。
2. 【现役·帮（做中间人）】入口=`mediate`:breach≤7d [O:112-113] → help@R07 / 双方 kept / R07 36↑ → 指标：breach 16→mediate 消失→`B`。[F:13]
3. 【现役·帮（找人）】入口=`resident_intent:find_unrecognized` → help@R07 / 该人 kept / R07 36↑ → 指标：名声代理=记得玩家的 records 数 0→+1→`M`。[Y:71][A:80]

## 三 跨势力连锁（事件链 + 可核验判据）

每条至少跨 3 系统、跨 2 势力；事件型只用上表 9 种，跨势力张力取 [C:139-158] 的 FX 号（叙事解释，不是新入口）。

| # | 事件链 | 可核验判据（命令 / 字段） |
|---|---|---|
| 1 | 帮（调配）@R04 → `repair`@R04（FX02 触发「电站检修或配额收紧」）→ `blackout`@R02 → `supply()` 对 R02 扣配额 → `breach`@R05（FX05）→ R09 price↑向黑市线靠 → R02 `lost/unrecognized` → `find_unrecognized` | `S` 的 `why` 含 `r04_blackout_days≥1`、`price(R09)` 上升；`C` 中 R02 blackout+1；`M` 见 lost+unrecognized。现存 proxy：R04 quota 0.9405 / R09 price 1.436 <2.0 |
| 2 | 帮（译格式）@R01 → FX01 tension → `build/repair`@R02 → `weather`@R02 → `supply()` 本区折扣 | `C` 中 R01 help、R02 build/repair、R02 weather 同日；`S` 的 `why(R02)` 含 `state=growing` 之外的 `local_blackout_days` 或 `energy_pos` [E:101-118] |
| 3 | 帮（作证）@R05 → FX03 symbiosis → 帮（译格式）@R01 → `teach`@R01/R05 → bonds.taught 双向 | `bonds` 中 a/b 跨 R01、R05 且 `taught` 增加；`C` 中 teach 97→+1 [A:123] |
| 4 | 帮（清账指向）@R03 → FX04 dominance → FX10 越境 → `slip`@R09（FX15 暗线）→ R09 price↑ | `C` 中 R03 help、R09 slip（基线 35）同窗口；`S` 的 `price(R09)` 变化；`why` 不含 `full` [E] |
| 5 | 帮（帮邻居）@R06 → FX08/FX07 → `teach`@R06（版本叙事）→ 玩家被两方同时记住 | `M` 中同一 pid 有来自 R01/R06 的 kept；`B` 出现 `return_visit` [O:114-118] |
| 6 | 帮（调解）@R05 → FX15 hidden → `breach`@R09 → `mediate` 机会 → 双方 kept | `C` 中 R09 breach+1；`O` 中 R09 `mediate` 出现；`bonds.breached` +1 [A:124] |
| 7 | 帮（做中间人）@R07 → FX13/FX12/FX14 → 帮@R08 → 帮@R09 → 名声扩散 | 三区各自 help 日计数均 +1；`M` 中 kept(player) 覆盖区数增加 [Y:71] |
| 8 | `breach`@R09 → `mediate` → 帮（找回）→ `lost/unrecognized` 被确认 → `find_unrecognized` 让位 | `B`：目标 pid 由 find_unrecognized 变为非该值；`C` 中 breach 与 help 同区同周 [A:150-153] |
| 9 | `blackout`@R02 → `lost/unrecognized` → `write_down`（记不住者）→ 帮（备记忆）→ kept 回写 | `M` 中 lost 与 kept 并存于同一 pid；`B` 中 write_down→repay [A:163-174] |
| 10 | `creative:tool`（recharge≥20）→ 【契约后】建@R02 → UGC 采用 → `affects` 改 power/cost → `supply()` R02 quota↑ | `O` 有 tool 机会；采用记录按 `adoption.schema.json`；`S` 的 `why(R02)` 与 quota 变化 [O:153-158] |
| 11 | FX16 越阈（第二协议）→ FX19 配额制 → `blackout`@R04 → FX17 记忆被收购 → FX18 边缘被引用 → FX20 觉醒 | `C` 中 era 由 1 升 2/3/4（[C:115,154-158]）；升级前恒为 1 [G:99] |

## 四 四代深时史的玩法化（每代一个可感知变化 + 一个新钩子）

| 代 | 玩家可感知变化 | 新机制钩子 | 出处 |
|---|---|---|---|
| 一 对峙 | 九区状态牌稳定；今天能去哪由 band 决定（R04 repairing、R07 dispersing、R08/R09 waiting） | `street_need` 机会：band 跌出 growing 才生成，玩家第一次感到"地方要人" | [G:80][C:161][O:108-109] |
| 二 分裂 | 跨协议区"读不懂你的记忆"：同一 pid 的记忆可见集随协议域变化，不是换皮 | **第二协议/记忆可见域**：`visible_memories` 只筛不删、不新增 kind，只加协议域过滤维度；FX16 越阈+发布仪式 | [G:44-45,99][A:73-82][C:154] |
| 三 代理 | 烂地人第一次被所有档案同时引用：`witnesses` 里同时出现核心与烂地居民 | **暗面通道**：hidden 关系只在 badland 生成且 `by≠player`；`mediate` 机会成为主入口 | [G:82][G:113][C:156][O:112-113] |
| 四 觉醒 | 无主者拒绝被写入；每个势力内部分成"有权写"与"被写"两边 | **记忆主权争夺**：seed 写入/引用权 + 真伪鉴定；"记"由册子升为档案锚点（需契约），FX20 方向反转 | [G:53-54,83,100][C:158] |

## 五 回访变化清单（离开 3 天 / 7 天，全部由上次动作引起）

| 上次做的动作 | 3 天后 | 7 天后 | 取证 |
|---|---|---|---|
| 帮了 R01 一个人 | 他 kept「有个外来的人帮过我」可见，下一步 `repay` | 若他 `memory_span=三天`，该条退出可见视图；bonds 仍欠但本人"不记得" | `M` + `B` + `S` 视图 [A:73-81,171-174] |
| 帮了"记不住"的人 | `write_down` 仍排第一（记忆断裂优先于还债） | 上次 help 的 kept 可能已超跨度，他继续把今天写下来 | `B` + `M` [A:162-167] |
| 帮（修零件）@R02 | R02 positivity 因 help 权重变化 | 不再维护则 band 回落 → `street_need` 出现 | `V` + `O` [T:137-155] |
| 帮（调配）@R04 | `supply()` 吃到的 positivity 变，quota 从 0.9405 移动 | 近 7 天 blackout 窗口滚动，`why` 的 `r04_blackout_days` 变化 | `S` [E:12-25] |
| 帮（备记忆）@R09 | 被帮者 kept，认不出的人少一个 | 若期间再 blackout，新的 `lost/unrecognized` 又把 `find_unrecognized` 顶到第一 | `M` + `B` [A:94,150-153] |
| 帮（找回认不出的人） | 目标 behavior 离开 `find_unrecognized` | 新 lost 事件重新生成案件，不是一次性任务 | `B` + `C` [A:150] |
| 帮（调解背约） | `mediate` 机会消失，bonds.breached 记一笔 | 欠方按 30 天窗口进入 `repay` | `O` + `bonds` + `B` [A:124,171-174] |
| 【契约后】问（版本墙） | 被问者 `given`「有人教过我一件事。」 | 转述走形，你听到的是别人记得的版本（当前仍缺转述实现） | `M` + `C` [A:93][Y:90-92] |
| 【契约后】建（工具被采用） | 采用记录 + 影响目标 power/cost 落地 | R02 positivity/quota 因采用改变，作品留在店里 | `adoption.schema.json` + `S` [O:144-165] |
| 帮（新洲选边） | R06 多一条 teach / kept | 外来工带回的版本改变一条街的归属叙事 | `C` + `M` [G:69] |
| 帮（护真档）@R08 | 被帮者 kept，真档位置还在 | 期间若出现 slip，档案转移传闻覆盖你的版本 | `M` + `C` [F:11][Y:88-92] |
| 帮（修路）@R07 | R07 positivity 从 36 上升 | 未续修则跌回 dispersing，中立电台不再播你的名字 | `O` + `V` [P:59] |
| 任意一次被帮 | `return_visit` 机会出现（memory:kept(player)） | 若记忆跨度到期，机会不再生成——"唯一的输是没人记得你" | `O` + `B` [O:114-118][Y:186] |

## 六 资产 / 美术 / 许可闸（玩法可玩化之前必须先过）

- **许可**：POLYGON 48 包为淘宝转售、无商业授权，**L1 红线：仅原型/参考，不进交付链、提审包、商用面** [N:12,18]。所以 §二所有 `AD-xxx` 都是**原型期映射，不可直接交付**；可玩化前换成自研 SiliconToon / 原创资产 [U:3-10,33]。草案里"48 套全归位无弃件"[P:45] 不成立：映射表实际只有 **47 个唯一 AD 号，缺 AD-004 Ancient Empire**（本日对 [P] 全文去重实测）。
- **统一美术**：固定正交俯视、2D Tile、清楚大轮廓、无硬烘焙日光 [R:3-5]；48m 编辑域 = 4×4 个 12m 装配块 [R:17,23]；SiliconToon 三色板共享、PBR/Simple 视觉一致 [U:9-10,21-25]；配色暖奶油+青绿+珊瑚 [S:37]。**禁大面积粉紫霓虹/赛博朋克**（总监复核 2026-12-08 原话）；草案"边境霓虹暗巷"[P:38] 方向作废，R09 改为**低饱和暖色棚屋 + 人格交易摊的皮克斯读法**，仍是"一眼读出谁的地盘"的信息资产（[P:11-14] 判据保留）。
- **自检**：无第五动词、无第二经济（world-credit 只在店铺后台 [PR]）、无模式切换/抽卡/卖关卡 [S:21,40]；每条循环都进同一事件流并可 `V` 取证 [T:4-7]。

## 七 指标取证基线表（阈值以实盘为基线，逐日复算）

| 指标 | 基线（2026-12-08） | 阈值 | 取证命令 |
|---|---|---|---|
| 玩家动作闭环 | `help` 283 / 958 | 每次动作 +1 且四腿齐（事件 / 记忆 / 结算 / 页面） | `V` [T:118-171] |
| 机会不断档 | 九区 ≥3 条/区，`first_minute_ok` | `pass=true`、`dead_regions=[]`、`kinds≥3` | `O` [O:32,340-353] |
| 决策被改写 | 当日 behavior 清单 | 目标 pid `before→repay` | `B` [O:233-253] |
| 区况 | R04 69 / R07 36 / R08 43 / R09 49 | 跨 band 才换状态，不做小数渐变 | `python modules/m-w3-settle/settle.py` [Y:60] |
| 算力 | R04 quota 0.9405 / R07 price 1.832 | 黑市信号 price≥2.0（当前无区触发） | `S` [E:BLACKMARKET_AT] |
| 事件型 | blackout 21 / breach 16 / slip 35 / teach 97 / build 163 | 对应循环 +1，且不出现第 10 种 type | `C` [W:322-334] |
| 记忆 / 关系 | 可见性只筛不删；bonds 无自指、无重复对 | `M` 见新锚点；`validate` 全绿 | `M` + `python tools/world_ops.py validate` [A:73-82,113-116] |
