# m-w2-clock · 时间与推进

- **域**：世界
- **状态**：usable
- **owner**：未指派
- **职责**：一天一拍、逐日推进、落盘状态；世界不为访客暂停
- **输入**：分区、居民户籍、翻译规则与已有事件流
- **输出**：time.json / events.jsonl
- **怎么跑**：`python modules/m-w2-clock/engine.py 1`，在有写权限的世界或隔离副本运行
- **怎么验**：`python modules/m-w2-clock/tests/test_restart_consistency.py`、`python modules/m-p1-resident/tests/test_intent_loop.py`、`python modules/m-p1-resident/tests/test_ritual_event.py` 与 `python tools/world_ops.py validate`
- **下一步**：从「一天一条」升级为「八拍一日」

## 节日事件（B41 接入，2026-12-04）

节日表与纪念窗（±7 天）只有 `modules/m-p1-resident/src/cognition/rituals.py` 一份真理，本模块**不复制窗口规则**：
只在节日的"正日"（delta==0）替它写一条 `gather` 事件，落在事件流里，由记忆与编年史照常接走。

- 区：`scope` 是区（如 R09）就落在该区；`scope=world` 则落在当日确定的一个区（种子 `day*31337+29`，同日可复算）。
- actors：该区当天确定的两名居民；witnesses 按 20 人上限抽；`causes` 指向本区上一条事件。
- 权重：`{positive:1, cost:0}`——节日只记好，不改任何既有类型的代价。
- 追溯：每次写事件同时向 `data/festival-trace.jsonl` 追加 `{day, festival_id, festival_day, event_id}`。
- 降级：`rituals.py` 缺失/报错、节日表为空、当天无正日 → 不写。世界照常推进（同意图消费的纪律）。
- 契约：`CONTRACTS/world.schema.json` 1.6 起 `event.type` 枚举收 `gather`（只做加法，不改旧语义）。

## 重启一致性

开工时从已有事件恢复各区域的连续无损事件计数。带成本的事件重置本区计数，显式零成本的事件累加，无权重的旧记录不改变计数。生成新事件后按同样规则更新。既有历史原样保留，规则变化从下一条事件生效。

回归在隔离目录比较连续推进 60 天与四次独立进程分批推进，检查事件流和时钟逐字节一致，并检查前 15 天的历史在续跑后保留原样。

## 不许做
- 不改其他模块目录
- 不私改 `CONTRACTS/`
- 不用假数据以外的外部依赖做原型

## 交接
改完请更新 `module.json` 的 `status` 与 `next`，并在交付里写：改了哪些文件、怎么跑、输出长什么样。
