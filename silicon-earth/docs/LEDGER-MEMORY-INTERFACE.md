# 账本—记忆接口契约（FAC-14 / AD-010 接口半）

> 定义：势力账本的一笔账（ledger_entry）如何经 `event_id` 锚点落进一个具体居民的记忆（memory_sys 现有结构）。
> 本文件是接口契约的可读说明；机器真源在 `modules/m-p1-resident/spec/ledger-memory-interface.json`，自校验在 `modules/m-p1-resident/tools/verify_ledger_interface.py`。
> 纯接口：不改既有 `memory.json` 语义，不写任何 `data/`，不接运行时（落地归 FAC-02）。

## 一 为什么要这个接口

FAC-01 把 `ledger_entry.event_id` 暂时定为占位哨兵 `__none__`，注明「真实 event_id 格式由 FAC-14 定义」。本接口补齐三件事：

1. `event_id` 的**合法格式**与唯一真值源；
2. 账本四字段到 memory_sys 的**映射口径**（resident_id / event_id / day / kind）；
3. 五类**坏锚拒收规则**，保证「每笔账落到具体居民记忆」不是空话。

## 二 event_id 格式与真值源

- 格式：`^E\d{4}$`（如 `E0001`）。
- 真值源：`modules/m-w2-clock/data/events.jsonl` 的 `id` 字段（当前 958 条，id 唯一）。
- 唯一哨兵：`__none__` = 无事件锚。种子记忆、纯状态账目用它，不许编造同形 id 冒充锚点。
- 居民记忆里 `event_id` 就是事件 id 或 `null`，来自 `memory.py derive v1.6`；本接口与之一致。

## 三 四字段对账（账本 → memory_sys）

| 账本字段 | memory_sys 字段 | 约束 |
|---|---|---|
| `resident_id` | `person_id` | `^P\d{4}$`；被锚事件为真实事件时，账主必须是该事件 `actors` 之一 |
| `event_id` | `event_id` | 真实事件 id 或 `__none__` |
| `day` | `day` | 非负整数，不得超过世界公开日 `time.json.day`（当前 885）；与 `memory_day()` 读取口径一致 |
| `kind` | `kind` | grievance→lost，repair→kept，reconcile→given，refuse→taken；refuse 独立成 taken，不并入 reconcile |

四个 memory kind（given/taken/kept/lost）取自 `CONTRACTS/world.schema.json` 的 `memory.kind` 枚举，映射后落在合法集合内。

## 四 五类坏锚（全拒）

按校验顺序，短路规则保证每类错误打在目标规则上，不被别的规则顺带拒：

1. **无事件锚**：event_id 缺失/空/非法格式且非 `__none__` —— 锚点不存在（短路，跳过其余锚点规则）。
2. **孤账**：event_id 形如 `^E\d{4}$` 但不在事件流 —— 指向不存在的事件（短路，跳过 actor / day 核对）。
3. **跨居民**：事件真实存在但 `resident_id` 不在该事件 `actors` —— 把账挂到没在场的人头上（非全知约束）。
4. **未来日**：`day > 世界公开日`（或被锚事件日超世界公开日）—— 记了还没发生的账。
5. **重复账**：同一 `(resident_id, event_id, kind)` 三元组出现两次 —— 同一笔账重复落记忆（独立遍历，不短路）。

哨兵 `__none__` 账合法：不做事件/actor/day 核对，不误伤种子记忆。

## 五 派生可重建

`memory.json` 仍是 `seed.json + events.jsonl` 的纯函数（`memory.py derive`）。账本只提供锚点格式，**不新增派生写入路径**。自校验在临时目录重算 memory 并与真实文件逐字节比对（当前共识哈希 `c53c7ca560e1…`），只读真实 `data/`，绝不写盘；另用「未来日篡改必被拒」证明逐字节比较不是恒真摆设。

## 六 自校验与验收

跑法：

```
python modules/m-p1-resident/tools/verify_ledger_interface.py
```

17 项全过：契约结构 5 项 + FAC-01 契约对账 2 项 + 真值源 1 项 + 正控 2 项 + 五类坏锚负控 5 项 + 元负控 1 项 + 派生重建 1 项（含篡改元负控）。

- **负控纪律**：每类坏样本只破坏一条规则；元负控放水器恒 0 拒——若放水器拒了任何坏样本，说明样本本身非法、负控不成立，必须重造。
- 四闸（selftest / run_all --quick / test_cli / 本 verify）全绿才允许本任务标 done。

## 七 下游引用

- FAC-02（账本运行时）按本接口把每笔账落到 `resident_id + event_id`。
- FAC-03（叙事节点）的「机构记忆锚点」必须引用本接口定义的 `event_id` 格式。
