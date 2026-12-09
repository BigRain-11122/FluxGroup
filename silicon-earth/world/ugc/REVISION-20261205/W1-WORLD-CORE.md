# W1 世界内核交付报告（job 13 · 2026-12-06）

> 授权边界：只改 `silicon-earth/modules/m-w2-clock/**`、`m-w3-settle/**`、`m-p1-resident/**`、`tools/act.py` 及其测试；本报告是 `silicon-earth/world/ugc/REVISION-20261205/` 下唯一新增文件。未改 `silicon-earth/world/ugc/**` 其他文件、`DECISIONS.md`、`m-a4-engine`、`CONTRACTS/`、`tools/world_ops.py`。未手搓 `people.json`。

## 1. 三动作可验证链（帮 / 问 / 记）

`tools/act.py` v1 → v2：原来只接 `help`，现在 `--act help|ask|mark` 三条都落同样的四条腿。事件流 + 某人记忆 + 区域数值 + 页面，缺一条 verify 就 FAIL。

契约 `CONTRACTS/world.schema.json` 的 `event.type` 枚举不含 ask/mark，且不在本席授权范围，因此不改契约；用现有类型 + `by:"player"` + **恰好一个真实居民 actors** 分流，普通 teach/build 语义一字未动：

| UI 动作 | event.type | weights.positive | 被留痕者的派生记忆 |
|---|---|---|---|
| 帮 help | `help` | 2 | kept「有个外来的人帮过我。」 |
| 问 ask | `teach` | 1 | kept「有个外来的人问过我一件事，我把知道的说了。」 |
| 记 mark | `build` | 1 | kept「有个外来的人把我的事记了下来。」 |

- 玩家身份：`by:"player"`，`actors` 只放真实 P 号，`people.json` 人口不变、不产生玩家记忆（D10 / I10）。
- 记忆：`m-p1-resident/src/memory.py` v1.6，玩家单人动作优先于普通规则；源记忆仍只来自 `seed.json` + 事件流纯函数。
- 数值：`m-w3-settle/settle.py` v0.3 抽出纯函数 `compute()`，三动作的 `weights` 与事件数进入区域 positivity/events，无后门。
- 幂等：同一天、同一动作、同一人、同一文案、同一权重只写一次；重跑打印「幂等跳过」且字节不变。
- 可注入：`SILICON_EVENTS/TIME/LOCK/PEOPLE/MEMORY/STATE/REGIONS/...` 环境变量让测试在临时世界跑；`engine` 的锁/修尾函数加可选路径参数，缺省行为不变。

## 2. 真实快照与崩溃重放

- `m-w2-clock/engine.py` v0.4 加两道重放闸：循环前 `days_in()` 拒绝已写过的天；写之前再核一次。append 与 `time.json` 之间掉电也不会把同一天写第二遍。
- day573 原字节未动。作业前后 SHA-256 完全一致：
  - `modules/m-w2-clock/data/time.json` = `BEC5AE07E478EA7F57020E196CEC9548BF39EDB8B42E5F7565F9C34F5B040A90`
  - `modules/m-w2-clock/data/events.jsonl` = `8A96137479AB747675F330CD22E73F2F3145ADF4966F00BA81F08A22B9B5F2AE`
  - `time.json` 仍 `{"version":"1.0","day":573,"seq":573}`；事件 573 行/573 天，末条 `E0573`。**未造 day685**，未写任何真实事件，未跑真实 engine/act/settle/derive。
- 所有写操作都在 `tempfile` 隔离世界，由 `SILICON_*` 环境变量指路。

## 3. 新增测试（不降覆盖）

`modules/m-p1-resident/tests/test_world_core.py`（31 断言，全绿），已登记进 `run_all.py` 第十层，原有九层全部保留：
- 三动作各验：事件形状、不伪造户籍、某人记忆、区域数值（events=11、positivity=60+权重）、`act.py --verify` 四条腿、重复调用幂等；
- 确定性：两个独立隔离世界各跑 `engine.py 1` + `settle.py` + `cli.py derive`，事件/时钟/结算/记忆/关系五文件 SHA-256 逐字节一致；
- 崩溃重放：时钟在 11 且事件已有 11、以及时钟停在 10 但事件已有 11 两种掉电姿势，均不重复写第 11 天，事件 id 无重复。
- 同步扩充 `tests/harness.py` 的独立重算口径、`tests/test_memory.py` 的玩家 ask/mark 用例（新增断言，未删旧断言）。

## 4. 真实命令与真实输出

```
python tools/world_ops.py validate
  区域 9 · 人 12661 · 记忆 441 · 事件 573 · 关系 251
  模块 19 个登记，其中可执行 9 个
  ✓ 19 个模块 · 契约 · 单写者 · 外键 · 事件流 全部通过
  EXIT=0
```

```
python modules/m-p1-resident/tests/test_world_core.py
  世界内核：通过 31 · 失败 0      EXIT=0
python modules/m-p1-resident/tests/test_memory.py
  通过（无失败项）                EXIT=0
```

```
python modules/m-p1-resident/tests/run_all.py --quick
  规则单测/跨度时效/记忆单测/关系单测/行为派生/CLI 冒烟/原子写回归/
  世界内核三动作与幂等/高强度压测  全部 PASS
  数据与规格闸                    FAIL (0.8s)
  EXIT=1
```

**如实记录唯一红灯**：`cli.py selftest` 的「实质被记住覆盖率在 3%–5%」失败，实测 `327 人 · 2.58%`（441 条记忆 / 12661 人）。这是真实 day573 快照的既有数据比例，不是 `people.json` 缺失——`people.json` 存在且 validate 的外键全过；也不是本次改动造成（本次零真实数据写入）。本席没有改这条闸的阈值，也没有手搓 people.json 或记忆去凑覆盖率。其余自检项（真实 memory==重算、derive 幂等、规格==契约、记忆跨度时效）全绿。

## 5. 边界与后续

- 未做：契约层原生 `ask`/`mark` 事件类型（需总控改 `CONTRACTS/world.schema.json`，本席无授权）；页面 `entry.html` 未重生（verify 第四腿在隔离世界用临时页面验证，真实页面需表现层按新文案重跑 `build_entry.py`）。
- 未做：30 天双回放（真实时钟不可写）；用隔离世界等价验证了单日双回放逐字节一致 + 重放闸，完整 30 天回放需单独授权复制快照。
- 落地文件：`tools/act.py`、`modules/m-w2-clock/engine.py`、`modules/m-w3-settle/settle.py`、`modules/m-p1-resident/src/{memory.py,paths.py}`、`modules/m-p1-resident/tests/{harness.py,test_memory.py,test_world_core.py,run_all.py}`。均未提交（按治理制度，提交由集成席处理）。
