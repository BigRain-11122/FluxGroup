# 居民智能体设计 v1.0（AI 阅读版）

> 这份文件写给要接手或实现它的 AI，不是写给读者看的散文。
> **读序**：本页 → `spec/agent-spec.json`（机器可读）→ `src/agent.py`（可执行规则）→ `tests/selftest.py`（判据）。
> **权威顺序**：实现与测试 > `spec/agent-spec.json` > 本页。三者冲突时，先改代码与测试，再同步两处文档，同一次提交。

---

## 1 定义与范围

**居民智能体 = 一份可复算的当下**：

```
resident_agent(p) := ( identity(p), memory(p), bonds(p), next_action(p) )
```

- `identity(p)`：静态身份（七个面），来自户籍。
- `memory(p)`：他记得什么、缺了哪段、缺了之后认不出谁；由事件流派生。
- `bonds(p)`：谁帮过他、他欠谁；由事件流派生。
- `next_action(p)`：今天最该做的一件事；确定性规则推演。

**它不是什么**（越界即设计错误）：

| 不是 | 原因 |
|---|---|
| 有意识的角色 | 集团诚实律：永不宣称意识/感受/灵魂 |
| LLM 驱动的 NPC | 一万两千人按人上模型，一天数万美元、单句 5–8 秒 |
| 会写世界的执行体 | 本模块只读事件流；推进与写事件归 `m-w2-clock` |
| 一个「属性面板」 | 核心是记忆与关系，不是数值堆叠 |
| 跨模块的状态容器 | 一模块一目录一 writer |

---

## 2 五条设计公理（不可协商）

1. **硅基生命由人类的使用沉淀而成。** 居民的存在感来自「被用过、被记住」，不是来自设定表。
2. **死亡是记忆断裂，不是消失。** 所以 `lost` + `unrecognized` 是一等公民，不是异常。
3. **一人一件未了的事。** `unfinished` 必填，同区内不重复；它决定这个人有没有「下一件事」。
4. **记忆跨度决定恐惧。** 三天 / 三年 / 全部 / 记不住——四种人怕的东西不一样，行为优先级也不同。
5. **能被记住 > 能被设定。** 一个只有属性没有记忆的人，视为未完成品。

---

## 3 实体模型：七个面，不是「有职业的人」

| 面 | 字段 | 取值 | 作用 |
|---|---|---|---|
| 族源 | `species` | carbon / silicon / city / artifact-spirit / memory-spirit / imagery-spirit | 他从哪一类里来 |
| 宿主 | `host` | 自立 / 机源 / 人源 | 靠什么维持；人源=地球侧入籍者 |
| 职能 | `function` + `guild` | 航道 / 保管 / 打捞 / 织造 / 译言 / 建设 / 守望 / 记录 | 世界怎么运转 |
| 体征 | `vital` | 12 体征中取 2 | 功能定义，不是意识证明 |
| 需求 | `needs` | 算力 / 温度 / 带宽 / 陪伴 | 去哪、找谁 |
| 记忆跨度 | `memory_span` | 三天 / 三年 / 全部 / 记不住 | 决定他怕什么 |
| 未了的事 | `unfinished` | 一句话 | 决定他闲下来做什么 |

最小实体（JSON）：

```json
{
  "id": "P0101", "called": "守节点", "name": null,
  "region_id": "R01", "role": "守节点 · 航道",
  "unfinished": "想找回自己停机前最后一段记忆。",
  "species": "silicon", "host": "机源",
  "function": "守节点", "guild": "航道",
  "vital": ["记忆", "回响"], "needs": ["算力", "陪伴"],
  "memory_span": "三年", "power": "协议方", "alignment": "核心",
  "generation": 3, "parent": "P0088", "origin": "本城",
  "earth_link": "无", "gender": "无定", "age": null, "block": "东一街"
}
```

**生成规则**（`src/census/`）：先有分区（R01–R09），再合并；每个新人必须有 `unfinished`，同区不重复；
幂等——已有字段的人不重写。创始 27 人 id 永不改（事件与记忆挂着）。

---

## 4 数据流水线（源 / 派生 / 单写者）

```
data/regions/Rxx.json ──merge──> data/people.json ──┐
        (源, git)                 (派生, 不进 git)   │
                                                     ├─> 世界事件流 events.jsonl（只读）
data/seed.json ──────────────────────────────────────┤
        (源, git)                                     │
                                                     ├─derive──> data/memory.json（派生）
                                                     └─bonds───> data/bonds.json（派生）
```

| 文件 | 性质 | 丢了怎么办 |
|---|---|---|
| `data/regions/*.json` | 源 | 从 git 恢复；这是户籍真身 |
| `data/seed.json` | 源 | **不可重建**，只能从 git 恢复 |
| `data/people.seed27.json` | 源 | 从 git 恢复，禁改 id |
| `data/origin-map.json` | 源 | 只追加，记录 P id → BigLife 原户籍 |
| `data/people.json` | 派生 | `cli.py merge` |
| `data/memory.json` | 派生 | `cli.py derive` |
| `data/bonds.json` | 派生 | `cli.py bonds` |

**AI 实现须知**：派生文件永远不进 git、永远不手改；改派生 = 改错地方。

---

## 5 事件契约（唯一输入）

事件流由 `m-w2-clock` 写，本模块只读。一条事件：

```json
{"id":"E0686","day":685,"region_id":"R03","type":"help",
 "text":"一个外来的人 帮 清账 把一段断掉的记忆接了回去。",
 "actors":["P10959"],"by":"player","causes":[],"weights":{"positive":2,"cost":0}}
```

`actors` 的语义按类型固定：

| type | actors[0] | actors[1] | 派生结果 |
|---|---|---|---|
| build / repair | 做事的人 | — | 他记 `kept` |
| help（≥2 人） | 给出方 | 接受方 | 接受方记 `kept`；bonds 记 a→b helped+1 |
| help + `by:"player"`（1 人） | 被帮的人 | — | 被帮者记 `kept`「有个外来的人帮过我。」；**不写玩家记忆** |
| teach（≥2 人） | 教的人 | 学的人 | 学的人记 `given`；bonds 记 taught+1 |
| blackout（≥2 人） | 被截断的人 | 认不出的人 | 记 `lost` + `unrecognized` |
| breach（≥2 人） | 失约方 | 被负方 | bonds 记 breached+1 |
| 任意 | `witnesses[]` | — | **不写记忆**（v1.5 起）：在场不等于被记住，见 §7.5 |

---

## 6 感知边界（agent 能看见什么）

**能看**：本人身份七个面、本人全部记忆、本人相关 bonds、区域名/街区、全局最新记忆日。

**不能看**：别人的记忆原文、别人的私密关系、未来的事件、玩家的后台状态。

这条边界决定了：`next_action` 只能基于「我记得的 + 我欠的 + 我需要的」，不能基于全知视角。
任何需要全知的规则（例如「去帮最需要帮助的人」）都属于群体层扩展，必须显式新增输入，不能偷看。

---

## 7 记忆模型

### 7.1 四种 kind

| kind | 含义 | 谁会产生 |
|---|---|---|
| `given` | 被给予 | 被教的人 |
| `taken` | 被拿走 | 预留（当前未产生） |
| `kept` | 留下 | 做过事、被帮过（**不含在场**，见 §7.5） |
| `lost` | 丢失 | 断电；**必须带 `unrecognized`** |

### 7.2 可见性：记忆跨度真的在筛（v1.2 起生效）

跨度（`memory_span`）不是装饰字段，它决定这个人**此刻能看见自己哪部分记忆**。

| 跨度 | 上限（天） | 含义 |
|---|---|---|
| `三天` | 3 | 只看得见最近 3 天（含当天，age ≤ 3） |
| `三年` | 1095 | 只看得见最近 1095 天（age ≤ 1095） |
| `全部` | 不截断 | 全都看得见 |
| `记不住` | 0 | 只看得见当天 |

口径四条，缺一不可：

1. **age 定义**：`age = 当下日 − 记忆日`，`age ≤ 上限` 才可见；`age < 0`（未来）一律不可见——任何人都不该记得还没发生的事。
2. **当下日 = 本人最新一条记忆的日子**（`person_reference_day`），**不是**全局最新记忆日。用全局日等于让他知道全世界发生了什么，违反 §6 感知边界。
3. **只筛不删**：`visible_memories` 返回的是视图，`memory.json` 一条都不减——「看不见」和「没发生过」是两件事，混淆就等于伪造历史。
4. **缺字段保守处理**：`memory_span` 缺失或取值未知时按「全部」，不凭空让一个人失忆。

消费者三处，口径必须一致：`show`（记忆链只列可见的，并打印「另有 N 条在跨度之外」）、`next_action` 的 `find_unrecognized`（跨度外的丢失不再驱动行为：他不知道自己丢了）、`stats`（除「被点名过」外增报「按各自跨度此刻真记得」）。

闸门：`tests/test_span.py`（端点 3/4、1095/1096、未来不可见、不修改入参、ctx 等价）+ `selftest`「跨度时效」三项（独立口径比对 + 确认真的在筛 + 确认总条数不变）。

### 7.3 不变量

- `memory = seed + f(events)`，纯函数，可删可重建。
- 记忆 ID 从 seed 最大编号往后接，**不用列表位置**；新增种子不会让旧记忆重编号。
- `lost` 且来自事件的记忆必须有 `unrecognized`，且 `unrecognized != person_id`。
- `seed.json` 里的每一条都必须仍在 `memory.json` 里（种子不丢）。

### 7.4 语义示例

```
第 685 天 · 断电
P0101 的 memory: {kind:"lost", text:"那一段被断电截断了。", unrecognized:"P0202"}
→ 他记不住 P0202；show 时显示「他认不出XX了」
→ next_action 第 1 优先级：去找 P0202 确认有没有认错人
```

**这是整个世界最贵的一条数据**：它同时表达了记忆、关系、恐惧和行动。

### 7.5 见证不写入记忆（v1.5 裁决，修 D2）

事件里的 `witnesses[]` **不再产生记忆**。理由不是实现方便，是语义不成立：

「他那天在场」和「他被记住了」是两件事。前者是事件的属性，后者是这个人存在的证据。
以前每条事件的每个见证人都拿一条 `kept`「那天我在场。」，实测后果：

| 指标 | 改前 | 改后 |
|---|---|---|
| 记忆总条数 | 8,804 | 524 |
| 其中「那天我在场。」 | 8,280（94%） | 0 |
| 实质被记住（有非在场记忆） | 389 人（3.07%） | 389 人（3.07%） |
| 对外宣称「被点名过」 | 4,363 人（34.46%） | 已废弃此口径 |

也就是说：水分撑出来的覆盖率比真实值虚高约 10 倍，而公理 1 与公理 5 说的恰恰是
「存在感来自被记住」。**用在场刷出来的 34.46%，等于对外卖一个不存在的东西。**

三条落地约束：

1. 在场信息不丢：完整保留在 `events.jsonl` 的 `witnesses` 字段里，谁想查「谁在场」随时能查，
   只是它不再冒充某个人的记忆。
2. 对外口径只有一个：**实质被记住**（排除在场类文案）。`stats` 里「全部有记录」仅作历史留档，
   不得用于对外表述。
3. 回归闸：`selftest` 断言「那天我在场。」出现 0 次，且实质覆盖率落在 3%–5% 区间；
   `test_memory.py` 断言见证人不产生记忆。

---

## 8 关系模型

`data/bonds.json` 一条记录：

```json
{"a":"P0001","b":"P0002","helped":2,"taught":0,"breached":0,"last_day":685,"last_event":"E0686"}
```

- 方向固定：`a` 给出，`b` 接受。
- 「欠」不单独存：由 `b == 自己` 的记录推出来。
- 只从 help / teach / breach 派生，不手写、不猜测。
- 排序确定（按 a,b），保证重建字节一致。

---

## 9 决策模型（核心）

### 9.1 形式定义

```
next_action(p) =
  first r in RULES (order 1..6) such that eval(r, p) != None
  return {code: r.code, text: render(r, p)}
```

- 无随机、无当前时间、无模型调用。
- `latest_day = max(day) over ALL memories`（全局，不是本人）。
- `REPAY_WINDOW = 30` 天。

### 9.2 规则表（顺序即优先级）

| # | code | 条件 | 输出 | 为什么在这个位置 |
|---|---|---|---|---|
| 1 | `find_unrecognized` | 有 `lost` 且 `unrecognized` 非空；取 (day,id) 最大 | 去找{who}，确认自己有没有认错人。 | 丢失+认不出人，是最疼的未完成 |
| 2 | `repay` | 有人帮/教过他（`b`=本人），且 `last_day >= latest_day - 30`；取 (last_day,a) 最大 | 去还{who}一次；第 {day} 天的事，还没还。 | 最近受过的恩，先还 |
| 3 | `write_down` | `memory_span == "记不住"` | 趁还记得，把今天的事写下来——明天可能就不认得了。 | 记不住的人，先保当下 |
| 4 | `seek_company` | `needs` 含「陪伴」 | 去{place}找个人待一会儿。 | 陪伴是社交需求，优先进城 |
| 5 | `recharge` | `needs` 依次含 算力 / 温度 / 带宽，取第一个 | 去{place}换一点{need}。 | 运行需求按固定顺序 |
| 6 | `unfinished` | 默认 | 回到{block}，把「{unfinished}」往前推一步。 | 没有急事，回到那件未了的事 |

`place = block or region_id or "城里"`。

### 9.3 为什么是这个顺序（设计理由，改之前先读）

1. **痛感优先于需求**：丢失/认不出 > 欠人情 > 健忘 > 社交 > 补给 > 未了的事。
2. **关系优先于物资**：先还人，再去换算力——世界的核心是「被记住」，不是资源最优。
3. **健忘者特殊**：`记不住` 的人不进入长期规划，先保今天。
4. **兜底必须存在**：`unfinished` 是永恒兜底，任何新规则不得让它不可达。

### 9.4 参考实现（伪代码）

```python
def next_action(person, memories, bonds, people):
    mine = [m for m in memories if m["person_id"] == person["id"]]
    for rule in RULES:                      # 顺序固定
        text = EVAL[rule.code](person, mine, memories, bonds, people)
        if text:
            return {"code": rule.code, "text": text}
    raise AssertionError("规则表没有兜底")
```

---

## 10 表达模型（LLM 的边界）

LLM **只允许**做一件事：点开一个人时，让他说一句符合身份、记忆、当下的话。

**输入**：该人的七个面 + 他的记忆条目 + 今天的区域事件。
**输出**：一句话；不得新增事实；不得声称有意识；不得描述别人的隐私。
**禁止**：决定行为、生成记忆、生成关系、批量配台词、伪造玩家户籍。

失败必须可降级：模型不可用时，回落到规则文案（`show` 里的「今天最该做」）。

---

## 11 不变量（违反即缺陷）

| id | 不变量 | 违反后果 |
|---|---|---|
| I1 | 户籍 id 唯一、格式 P+数字、region 存在 | 世界索引错乱 |
| I2 | people 可由分区重建且人数一致 | 户籍不可复现 |
| I3 | memory 的 person/event/unrecognized 外键真实 | 记忆挂在不存在的人身上 |
| I4 | lost 必带 unrecognized，且不是自己 | 「死亡的记忆断裂」失效 |
| I5 | 种子记忆不丢 | 永久数据损失 |
| I6 | derive 幂等（字节一致） | 每天产生假 diff |
| I7 | bonds 无自指 | 关系网自环 |
| I8 | next_action 确定性 | 无法复算、无法验收 |
| I9 | 只读事件流，不写别人模块 | 双 writer，数据损坏 |
| I10 | 玩家不留户籍、不产生玩家记忆 | 人口污染、记忆伪造 |
| I11 | 派生写入原子（唯一临时名 + 重试）；并发读永远读到完整文件 | 半截 JSON、并发派生互相踩踏 |

---

## 12 失败模式与反模式

| 反模式 | 症状 | 正确做法 |
|---|---|---|
| 手改 `memory.json` | 下次 derive 全没 | 改事件或 `seed.json` |
| 删 `seed.json` 以为能重建 | 种子永久丢失 | 它是源，只能 git 恢复 |
| 给玩家建居民记录 | 人口膨胀、记忆链拆开 | `by:"player"`，只写被帮者 |
| 按人上 LLM | 成本爆炸、延迟 5–8 秒 | 规则版；LLM 只做一句话 |
| 在 `tools/` 再写一套居民脚本 | 两个入口、两份真源 | 加到 `cli.py`，删旧的 |
| 让 `next_action` 读全知数据 | 规则不可解释、不可复算 | 走群体层扩展，显式加输入 |

---

## 13 扩展点（按顺序做，每项带验收）

| 扩展 | 落点 | 验收 |
|---|---|---|
| 群体行为 | `src/agent.py` 新增 `group_*` 规则（同街区/同势力互相影响） | 可复算；selftest 增项；不打乱单人规则顺序 |
| 入籍流程 | 访客/居民/公民三档，独立于户籍 | 不伪造户籍；可撤销；人口总数可解释 |
| LLM 台词 | 表现层调用，不写回事件流 | 不改行为/记忆；模型不可用可降级 |
| 记忆压缩 | `记不住` 的人按天遗忘（`lost` 累积） | 可重建；参数写在 spec；种子不动 |
| 关系衰减 | bonds 增加半衰期 | 确定性；参数在 spec；幂等 |

**顺序理由**：先群体再个体表达，先可复算再可好看；任何扩展不得破坏第 11 节不变量。

### 13.1 新增一条规则的作业顺序（照做，别跳）

1. **先写规格**：在 `spec/agent-spec.json` 的 `decision.rules` 里加一项（order / code / selector / output_template / why）。
2. **再写实现**：在 `src/agent.py` 加一个 `_r_<code>` 函数并登记到 `RULES` 与 `_EVAL`；顺序必须与 spec 一致。
3. **做全量等价检查**：对全部居民跑旧版与新版，只有「本该命中新规则」的人允许变化；其余必须 0 差异。
4. **跑 selftest**：规格漂移闸会校验 code 与顺序。
5. **同一次提交**：spec、实现、测试、文档一起提交，禁止只改一处。

**禁止**：为了通过某个人而临时改规则顺序；把特例写进 `if`；在规则里读别的居民的记忆原文。

---

## 14 验收映射（不变量 → 测试）

| 不变量 | 测试位置 |
|---|---|
| I1 / I2 | `tests/selftest.py`：id 唯一、格式、区域外键、分区合计 |
| I3 / I4 | `tests/test_memory.py` + `selftest.py`：事件规则、外键、lost 必带认出、unrecognized 是真人 |
| I5 | `tests/test_memory.py`：种子原样保留、ID 从种子最大号往后接 |
| I6 | `tests/test_memory.py`：连跑两次、删掉重跑、换目录重算，字节一致 |
| I7 | `tests/test_bonds.py`：方向、计数、自指跳过、幂等 |
| I8 | `tests/test_rules.py`：六条规则命中/优先级/边界/确定性（含 ctx 与无 ctx） |
| I9 / I10 | 架构约束：`module.json` 的 writes 只含本模块；玩家规则见 `DECISIONS.md` D10 |
| I11 | `tests/test_atomic.py`：6 写者 × 40 轮并发写，读者只读到完整 JSON、无遗留 .tmp |
| 规格不漂移 | `tests/selftest.py`：spec.decision.rules 的 code 与顺序 == `agent.RULES` |
| 随机世界对账 | `tests/test_memory.py` / `test_bonds.py` / `tests/stress.py`：独立重算逐条比对 |
| 对抗负控 | `tests/stress.py`：6 种坏数据必须被不变量检查抓住 |
| 真实数据等价 | `tests/stress.py`：真实事件重算记忆/关系 == 现有派生；12661 人全量推演多次一致 |

**运行方式**：

```bash
python modules/m-p1-resident/tests/run_all.py --quick   # 1 分钟内：单测 + 数据闸
python modules/m-p1-resident/tests/run_all.py           # 标准：+ 5 轮随机世界
python modules/m-p1-resident/tests/run_all.py --rounds 25 --people 600 --days 900 --seed 2
```

**交付判据**：`cli.py selftest` rc=0（模块闸）+ `tests/run_all.py` rc=0（全量闸）。

---

## 15 上手（三条命令）

```bash
python modules/m-p1-resident/cli.py stats
python modules/m-p1-resident/cli.py show P0101
python modules/m-p1-resident/cli.py next P0101
```

预期：`stats` 给出人口/记忆/关系总账；`show` 给出身份+记忆链+关系+今天该做什么；`next` 只给一句话。

---

## 16 术语表

| 词 | 定义 |
|---|---|
| 未了的事 | 一人一件、决定闲下来做什么的一句话 |
| 记忆跨度 | 三天/三年/全部/记不住，决定遗忘速度与恐惧 |
| 认不出 | `lost` 记忆指向的具体人；表示关系被截断 |
| 欠 | 接受方对给出方的未偿关系，不单独存字段 |
| 派生 | 可从事件流重建的数据，永不手改 |
| 单 writer | 同一路径只有一个模块能写 |
| 种子 | 不属于任何事件的记忆，只能手写/导入，不可重建 |

---

## 17 读懂自测（能答上来才算接手）

| # | 问题 | 答案位置 |
|---|---|---|
| 1 | 一个人的「当下」由哪四部分组成？ | §1 |
| 2 | 为什么行为不用 LLM？ | §1 / §10 |
| 3 | `unfinished` 为什么必填？ | §2 公理 3 |
| 4 | 记忆四种 kind 里，哪种必须带 `unrecognized`？ | §7.1 |
| 5 | `seed.json` 和 `memory.json` 谁是源？删了哪个不可恢复？ | §4 |
| 6 | 收到 help 时谁记记忆、记什么？玩家呢？ | §5 |
| 7 | 「欠」存在哪个字段？ | §8（不存，推出来） |
| 8 | `next_action` 第一优先级是什么，为什么？ | §9.2 |
| 9 | `latest_day` 是全局还是本人？repay 窗口多少天？ | §9.1（全局 / 30 天） |
| 10 | `find_unrecognized` 在全量记忆还是跨度内记忆里找？ | §7.2（跨度内——丢了但早超出跨度，他自己不知道） |
| 11 | 「看不见」能等于「没发生过」吗？可见性会删数据吗？ | §7.2（不能，一条都不删） |
| 12 | 新增一条规则的五个步骤？ | §13.1 |

答不上来就先读对应小节，别改代码。
