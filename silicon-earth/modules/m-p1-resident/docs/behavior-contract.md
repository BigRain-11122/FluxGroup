# 行为契约 · intent 的消费者是谁（v1.0 · 2026-12-02）

> 修 D3：`next_action` 算出来的东西过去只有 `cli.py next` 打印一次，没有任何东西消费它。
> 本文件定义**消费契约**。本模块只负责生产 intent，**不负责让世界执行**。

## 一 产出是什么

```bash
python modules/m-p1-resident/cli.py behavior --day 685
# → modules/m-p1-resident/data/behavior/685.json（派生，不进 git）
```

```json
{
  "day": 685,
  "behaviors": [
    {"day": 685, "person_id": "P0101", "code": "recharge", "text": "去东一街换一点算力。"}
  ]
}
```

| 字段 | 含义 | 约束 |
|---|---|---|
| `day` | 这份清单对应世界的那一天 | 由调用者传入（通常取 `m-w2-clock/data/time.json` 的当前天数）；**所有时间判断都锚在这一天**，见 §二.4 |
| `person_id` | 谁 | 必须是 `people.json` 里真实存在的 id |
| `code` | 命中的规则码 | 必须 ∈ `spec.decision.rules[].code` |
| `text` | 这个人今天最该做的一件事（给人读的一句话） | 非空；不得当作已发生的事实 |

**它是 intent（意向），不是 event（事实）**。intent 说「他想去换算力」，
不等于「他去换了算力」。把 intent 当 event 用，等于凭空造历史。

## 二 性质与不变量

1. **派生**：`behavior = f(people, memory, bonds, day)`，纯函数。删掉可重建，永不手改。
2. **幂等**：同一个 day 重跑，字节一致。
3. **确定性**：无随机、无模型调用（AGENT-DESIGN §9）。
4. **时间基准 = 清单自己的 day**：「最近 30 天」以这份清单对应的 `day` 为锚
   （`build(day, ...)` 内部 `today=int(day)`）。**不读** `time.json`——
   清单是哪天的就用哪天算，这样补跑历史某天的 intent 才不会跟着今天的时钟漂。
   `cli.py show / next / stats` 不传 day，则读 `time.json` 的公开日（缺失退回记忆最大日）。
5. **只读事件流**：本命令**绝不**写 `events.jsonl` / `time.json` / `state.json`
   （唯一 writer 是 `m-w2-clock` / `m-w3-settle`，不变量 I9 / I12）。
6. **不进 git**：`data/behavior/` 已加进 `.gitignore`；它是当日快照，不是历史证据。

## 三 消费契约：谁读、何时读、怎么用

| 消费者 | 读什么 | 何时读 | 拿来做什么 |
|---|---|---|---|
| **m-w2-clock**（世界时钟） | `behavior/<day>.json` | 推进到第 day 天、写完当日世界事件**之后** | 可选地把少量 intent 转成真实事件（见 §四），或只做人口活跃度统计 |
| **m-v3-interact**（人物页/交互） | 同文件，或直接调 `agent.next_action` | 渲染某个人的主页时 | 展示「他今天最该做的一件事」；这是**只读展示**，最安全的消费方式 |
| **表现层 / LLM 台词** | `person_id` + `code` + 该人记忆 | 玩家点开一个人时 | 让他说一句符合这条 intent 的话（§10 允许的 LLM 边界；模型不可用时回落到 `text`） |
| **观测面 / 报表** | 整份文件的 `code` 分布 | 任意时刻 | 看今天全世界在忙什么（分布本身是设计健康度指标） |

**读取纪律**：消费者只能读，不得回写本目录；发现 intent 与自己的世界状态冲突，
以自己 + 事件流为准，把冲突记下来，**不要改 intent 去对齐**。

## 四 intent → 世界事件：只有 m-w2-clock 能做，且必须走这四步

把「他想去…」变成「他做了…」，是一次**写世界的动作**，因此必须满足：

1. **单 writer**：转换动作全部发生在 `m-w2-clock` 内。本模块不代为写入，
   也不接受「顺手帮我写一条」的请求。
2. **显式取舍**：12,661 条 intent 不应、也不能全部变成事件（每天一条事件是世界设定）。
   由 `m-w2-clock` 决定抽样规则（哪个区、哪条规则、每天最多几条），抽样种子与规则要在
   它自己的模块里可复算。
3. **事件字段合法**：转出来的事件必须过 `CONTRACTS/world.schema.json`，
   `actors` 语义按类型固定，`by` 字段**不得**伪装成 `player`。
4. **可追溯**：转换记录留在 `m-w2-clock` 侧（哪条 intent 被选中、为什么没选中其他），
   本模块不参与、不记账。

### 给 m-w2-clock owner 的提案（不自行实施）

要落地「世界真的按 intent 走」，建议按下面这样接，**改动全在你方**：

```
你的 engine 每天推进 day 后：
  1 读 modules/m-p1-resident/data/behavior/<day>.json
    （文件不存在 → 先跑我的 cli.py behavior --day <day>，或降级为不消费，世界照常推进）
  2 按你自己的抽样规则挑 ≤N 条（N 由你的节奏定，建议先 N=1~3）
  3 转成事件：code→type 的映射建议
       recharge / seek_company → build 或 repair（做事的人 = person_id）
       repay / find_unrecognized / vague_loss → help（双方取自 bond / unrecognized）
       write_down / unfinished → 不转事件（内心动作，留在 intent 层）
  4 正常写 events.jsonl；我这边的 derive/bonds 会自动把新事件吃进记忆与关系
```

注意事项（都是会咬人的）：

- **别把 repay 转成 help 时搞反方向**：intent 的 `person_id` 是**接受方**（他去还），
  而 help 事件的 `actors[0]` 是**给出方**。转反了会让债务关系反向累积。
- **闭环会自我放大**：intent→事件→新记忆→新 intent。若不做抽样上限，
  第 2 天可能出现「所有人互相还人情」的正反馈。建议对同一 `(a,b)` 每天最多转 1 条。
- **不要消费历史 intent**：`behavior/<day>.json` 只在当天有效，隔天记忆已经变了，
  旧 intent 是过期结论。
- **失败要能降级**：我的文件缺失或格式不对时，你必须能照常推进世界；
  不能出现「居民模块没跑，世界就卡住」的跨模块耦合。

我不改你的模块（铁律 1）。这份提案要落地，请在你方开一个任务，验收标准建议：
**转出来的事件 100% 过 schema，且世界推进不依赖我方可用性**。

## 五 测试

`tests/test_behavior.py` 覆盖：幂等（同 day 字节一致）、全量覆盖（一人一条、id 唯一且真实）、
**不写 events.jsonl**（写前后哈希不变）、同输入同输出、缺 day 报错。
时间基准（today 取清单自己的 day、time.json 缺失退回记忆最大日）在 `tests/test_rules.py` 的
「时间基准」用例组覆盖。
