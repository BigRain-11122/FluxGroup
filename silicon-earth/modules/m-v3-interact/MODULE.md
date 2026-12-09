# m-v3-interact · 交互与介入

- **域**：表现
- **状态**：usable
- **owner**：未指派
- **职责**：进入、点击一个人、做一件事、看后果
- **输入**：世界状态
- **输出**：用户动作 / 人物页
- **怎么跑**：`python modules/m-v3-interact/src/memory_chain.py --person P0101`（人物记忆链）· `python modules/m-v3-interact/src/director.py` · `python modules/m-v3-interact/src/presence.py present --region R01 --day 5` · `python modules/m-v3-interact/src/receipt.py --player P0101 --from 5 --to 9`
- **怎么验**：`python modules/m-v3-interact/tests/test_memory_chain.py` · `python modules/m-v3-interact/tests/test_director.py` · `python modules/m-v3-interact/tests/test_multi_player.py`
- **下一步**：把记忆链与对账单接进人物页（people.html）：点一个人直接看这条链，回来先看到「谁替你做了什么」

## 不许做
- 不改其他模块目录
- 不私改 `CONTRACTS/`
- 不用假数据以外的外部依赖做原型
- 订单不写 `events.jsonl`（订单是账，不是世界事件）；不接真实收款

## 多真人最小闭环 v1（B37 · 2026-12-05）

**是什么**：两名真人同区 → A 离开 → 同区居民替 A 把今天最该做的那件事做掉 → A 回来看到「谁替你做了什么、动了多少」。

| 件 | 文件 | 入口 |
|---|---|---|
| ① 在场登记 | `src/presence.py` | `check_in(player_id, region_id, day)` / `check_out(player_id, day)` / `present(region_id, day)` |
| ② 代做（决策在 m-p1-resident） | `modules/m-p1-resident/src/delegate.py` | `act_for(player_id, day, shop_id)` |
| ③ 回来对账 | `src/receipt.py` | `receipt(player_id, from_day, to_day)` |

- **存储**：`data/presence.json`（玩家 id / 区域 / 最后在线日 / 状态 present\|away；tmp+`os.replace` 原子写，同日重复 `check_in` 逐字节一致）· `data/delegations.jsonl`（一行一次代做：`{day, player_id, by_resident, order_id|None, reason, settlement}`）
- **钱从哪出**：代做的单挂在**玩家**账上（`actor=resident/<player_id>`，钱包按 player_id 扣）；**决策人**写在 `by_resident`。所以对账单的「总支出」必然等于账本 `entries` 里该玩家的金额之和。
- **不做的三种**（都返回 `None` + `act_for.last_reason`，不抛栈）：玩家还在场（present，自己的事自己做）· 同区除玩家外没有居民 · 玩家没登记过在场。另外没货/没钱也只记一条 `order_id=None` 的回执，不硬凑单。
- **幂等两道**：同一天同一玩家已有出单回执 → 直接返回原回执（`replay=true`）；`request_id = delegate-<player>-<day>-<动作>` 让账本自己认单。
- **怎么验**：`python modules/m-v3-interact/tests/test_multi_player.py` → rc 0（21 项：在场 / 离场 / 代做 / 幂等 / 三种不该代做 / 对账 / 汇总对齐账本 / 空区间 / events.jsonl 与 people·bonds 只读 / 确定性）

### 一次真实的两天（第 5 天）

```
check_in P0101 R01 → check_in P0102 R01 → present('R01',5) = ['P0101','P0102']
check_out P0101    → present('R01',5) = ['P0102']
act_for('P0101', 5, 'S01') → 单 O0001 · 由 P0102 代做 · 动作 unfinished · lamp-bulb×2 = 10
receipt('P0101', 5, 9) → 1 笔 · 总支出 10 · 钱包 90 · 剩余库存 lamp-bulb=8
```

## 记忆链 v1（B2 · 2026-12-05）

**是什么**：点开一个人，看**他自己**的那条链——身份 → 记忆链（按天）→ 认不出的 → 关系 → 今天最该做的事。
纯函数、只读、确定性；不另造一套 viewer 口径，全部借 `m-p1-resident` 的正本。

- **文件**：`src/memory_chain.py`（`chain(person_id, day, data=None)`）· `tests/test_memory_chain.py`
- **怎么跑**：`python modules/m-v3-interact/src/memory_chain.py --person P0101 [--day N] [--json]`
  （`--data-dir` 只给测试换读哪份 people/memory/bonds；缺省读仓里的真实数据）
- **怎么验**：`python modules/m-v3-interact/tests/test_memory_chain.py` → rc 0（26 项，12 组）

### 口径（借，不抄）

| 面 | 正本 | 落法 |
|---|---|---|
| 看得见什么 | `memory_sys.visible_memories` | 跨度外的记忆"看不见、没删"：只报 `hidden_count`，不列内容 |
| 今天做什么 | `agent_core.decide` | 与 `agent_core.py next` 同一条取数路径（context → 当日意图 → decide） |
| 关系 trust | `social.trust` | 一个"与谁"一行，双向多条合成一行再直接调它算 |
| 认不出的 | `kind=lost` 且 `unrecognized` 非空 | 只从**看得见**的记忆里单列（跨度外的不列，否则等于偷看） |

### 输出

- `person`：id / called / region_id / power / org / role / memory_span / unfinished
- `visible`：跨度内记忆，按 `day` 升序（同日按 id）；条目就是 `{day, kind, text, event_id}`
- `hidden_count`：跨度外条数（看不见 ≠ 删了）
- `loss`：`{event_id, text}`（"认不出"的单列视图，仍属于 visible）
- `bonds`：`{with, helped, taught, breached, last_day, trust}`，按最近往来倒序
- `today`：`{action, text, reasons, scores}`（action 由 decide 定，text 只是人话）
- 查无此人 → `None`；CLI rc=1 并说明原因（不抛栈）

### 人读样例（P0101 · 第 830 天）

- 解歧义 · R01 · 协议方 · 开源基金会；跨度**三天** → 此刻**看得见 0 条 / 共 2 条**（第 1、50 天都在跨度外）
- 关系 1 条（P0102 · 教 1 · 最近第 64 天 · trust +0.00）
- 今天最该做：`unfinished` —— 回到街区，把那件未了的事往前推一步（与 `agent_core.py next P0101 --day 830` 一致）

## 节奏导演 v1（B38 · 2026-12-04）

**是什么**：每天只突出一件事的"讲故事者"（承 RimWorld）。读玩家画像 + 今日机会表（`m-p1-resident` 的 `opportunities.build(...)`）+ 九区状态，输出固定的 `{focus, side[], tension, why}`。纯函数、确定性（同输入同输出，且与输入顺序无关）、零模型、无状态、不写盘。

- **文件**：`src/director.py`（`direct(profile, opportunities, day, regions)`）· `tests/test_director.py`
- **怎么跑**：`python modules/m-v3-interact/src/director.py --identity creator --minutes 20 --familiarity 0.3`（真实九区表，只读；`--json` 机读；`--day N` / `--last-big N` 指定公开日与上次大事日）
- **怎么验**：`python modules/m-v3-interact/tests/test_director.py` → rc 0（57 项：六条验收 + 纯函数 / 解析 / 跌档 / 真实表冒烟）

### 规则（顺序即优先级）

| # | 规则 | 怎么落 |
|---|---|---|
| 1 | 时间是硬的 | effort 上限 ≤ minutes 才能当焦点（`5–10 分钟` 按 10 算）；全表都超时才退而取最高分，why 记 `fallback:over-budget` |
| 2 | 大事有间隔（N=5） | `blackout_help`（断电）/ `mediate`（背约）/ 跌档区的 `street_need` 是大事：今天刚发生（距上次 0 天＝新闻）或 ≥5 天可当焦点，否则 −100 降权（只剩它时仍给焦点，理由码写明冷却） |
| 3 | 死水有提权 | 连续 ≥3 天无大事 → 最好的那件世界需要类（`street_need` / `blackout_help` / `mediate`，不在冷却、合时间）+50 成焦点，tension=mid |
| 4 | 匹配定名次 | 身份亲和（creator→partner 4.0 / 创作类 4.0；resident→街区·居民自发 2.5；visitor→回访 3.0）+ 熟悉度（<0.5：回访 +2·(1−f)、≤5 分钟首动作 +1.5·(1−f)；≥0.5：深承诺 +f）+ 时间余量、区档位轻重微倾斜 |
| 5 | 并列按内容定序 | 分数→类→种类→区→称呼→person_id→文案，不看输入顺序 |

### 输出

- `focus`：原条目字段原样 + `score` / `reasons`（逐条加分）/ `cls` / `big`；表空时为 None
- `side`：焦点之后的前 5 条；同文同人的重复只留一条，同一种类先最多 2 条（含焦点那类），不够再按分数补齐
- `tension`：`high` 焦点是大事 · `mid` 连续 ≥3 天无大事 · `low` 平常日子（大事过后的喘息 / 新世界头两天）
- `why`：决策级理由码，例如 `focus=street_need@R07:eligible | tension=mid:quiet=3d | tension:quiet=3d≥3→boost=street_need@R07 | side=5/50:dedup=0:kind-cap=47`

### 真实九区表样例（本工作树初始化态）

- visitor · 熟悉度 0.1 · 5 分钟 · 第 0 天 → `[resident_intent] 去街口看看 解歧义 今天在忙什么，五分钟就能搭上话。`（R01 · low）
- resident · 0.6 · 20 分钟 · `--day 12 --last-big 9`（静默 3 天）→ `[street_need] R07 正在dispersing：需要人手把日常维持下去。`（mid，提权）
- creator · 0.3 · 40 分钟 · `--day 12 --last-big 11`（昨天有大事）→ `[resident_intent] 改装 要把要紧的事写下来，你可以帮他记。`（R08 · low；当天表里没有 partner，靠创作线索选中）

### 已知局限（接手先看）

- **无状态**：画像里没有 `last_boost_day`，静默期每天都会提权同类；要换节奏得由调用方给状态或扩画像字段
- `last_big_event_day` 由调用方维护；None＝从未有大事，静默天数按公开日计（新世界第 0–2 天不会提权）
- 区状态跌档只有调用方给 `prev_state`（或 `prev_band`）才判得出；`{rid: (positivity, band)}` 形态判不了，导演不猜
- 创作类靠 kind（`tool` / `prop` / `sign`）与文案线索（写下来 / 帮他记 / 作品 / 创作；`goal:progress>0`）识别；`creative()` 的行要混进表里才看得见
- 权重全是手调常量（文件顶部），没用试玩数据标定；`module.json` 的 `writes` / `run` / `verify` 尚未登记这两个新文件（本次限定只写三处，集成时补）
