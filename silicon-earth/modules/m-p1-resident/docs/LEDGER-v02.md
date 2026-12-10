# 势力账本 v0.2 运行时说明（AD-010 实现半 · FAC-02）

> 状态：FAC-02 实现落盘。契约半在 `CONTRACTS/factions.schema.json`（FAC-01），
> event_id 锚格式在 `spec/ledger-memory-interface.json`（FAC-14）。本文件只讲运行时纯函数，
> 不改数据、不改契约、不接 m-w2-clock（矩阵被真正消费属后续任务）。

## 一、四原则怎么落成纯函数

| 原则 | 函数 | 口径 |
|---|---|---|
| heat 半衰期衰减 | `heat(heat0,d0,day)` | `heat0*0.5^((day-d0)/30)`，单调不增、恒 ≥0；`day<=d0` 原值；零半衰期抛错 |
| 每笔账落具名居民记忆锚 | `make_entry` / `validate_entry` / `to_memory` | 每笔带 `resident_id`+`event_id`；四字段投影对齐 FAC-14；五类坏锚拒收 |
| 和解双方动作位、拒绝独立态 | `reconcile(a,b,refused)` | 双方动作位同真才 reconcile；refused 独立成 refuse，不并入 |
| 第三方按亲疏不连坐 | `perceived(heat,kinship)` | `heat×kinship`；无关方 kinship=0 感知 0；连坐开关吞掉 |

## 二、纯函数纪律

- 无随机、无全局态、无 I/O：世界日 `world_day` 与事件表 `event_ids` 一律调用方显式传入。
- 相同输入逐字节相同输出：`heat` 复算、账目投影、验证结果全部确定。
- 不写 `data/`、不改 `CONTRACTS/`，取证全在临时内存对象上做。

## 三、五类坏锚（FAC-14 bad_anchors）

1. 无事件锚：`event_id` 缺失/空/非 `^E\d{4}$` 且非哨兵 `__none__` —— 短路拒收。
2. 孤账：`^E\d{4}$` 但不在事件流 —— 拒收。
3. 跨居民：账主不在该事件 actors —— 拒收（传入 `event_ids` 时才查）。
4. 未来日：`day > world_day` —— 拒收。
5. 重复账：同 `(resident_id, event_id, kind)` 出现两次 —— 成组校验拒收。

哨兵 `__none__` 是合法「无事件锚」态（种子记忆/纯状态账目），不是坏锚。

## 四、kind 到 memory_sys 的映射（FAC-14 field_map）

`grievance→lost` · `repair→kept` · `reconcile→given` · `refuse→taken`。
`refuse` 独立成 `taken`，不与 `reconcile` 混同——对应「拒绝和解独立成态」。

## 五、负控证据

`tests/_ledger_negctl_probe.py`（临时探针，跑完即删）12 项全红：
单调反向 / 零半衰期 / heat0 越界 / 未知 kind / 单方动作位 / 拒绝独立态 /
无关方零感知 / 连坐开关 / 无事件锚 / 孤账 / 跨居民 / 未来日 / 重复账 / 元负控放水器 0 拒。
正式 `tests/test_ledger.py` 内建同类负控断言，随四闸常驻回归。

## 六、与上层的关系

FAC-04（九势力行为签名标定）、FAC-06/11（同势力互助/跨区弱互动）可调用本模块读取账目强度；
本模块不解释 `relations`，不改 `agent_core`/`social`，只提供可复算的账本数值与记忆锚投影。
