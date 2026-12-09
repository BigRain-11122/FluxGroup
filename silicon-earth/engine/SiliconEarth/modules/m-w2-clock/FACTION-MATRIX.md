# m-w2-clock · 势力矩阵微调事件抽样（S4）

> 2026-12-04 · 分支 feat/faction-matrix · 实现=`engine.py` 的 `faction_bias / pick_type / trace_faction`
> 上游：契约 `CONTRACTS/factions.schema.json`（只读）· 设计 `DESIGN/SILICON-WORLD-GEOPOLITICS-v1.md` §五（12 条边）/ §九（消费提案）
> 本文只用世界内名词；结构出处与对照留在 DESIGN 分析层，不在这里重复。

## 一 做了什么、没做什么

| 做了 | 没做 |
|---|---|
| 每天抽样前，按本区所接的矩阵边算一组 **0.5–1.5 的类型倍率**，乘进 home/badland 的类型抽样（`rng.choices` 替换 `rng.choice(WEIGHTS...)`） | 不新增事件、不改 `text`、不改 `weights`/`causes` 结构 |
| 受矩阵影响的事件在 `data/faction-trace.jsonl` 追加一行留痕 | 不碰意图消费段、单写者、锁、原子写、修尾 |
| 纯函数 `faction_bias(region_id, day)`：同契约、同区、同日必同结果 | 不推进代数（`CURRENT_ERA=1`，越阈前恒为 1）、不写 heat ledger（契约升 v0.2 时再做） |

## 二 数据从哪来

- **边**：契约 `relations` 里 `era ≤ CURRENT_ERA(=1)` 的 14 条（FX01–FX06、FX08–FX15；FX07/16/17/19 二代、FX18 三代、FX20 四代暂不生效）。
- **边落在哪个区**：`factions[].home_region`。一条边的 a/b 两方各在自己的 home 区生效；hidden 只在 badland 区生效。
- **契约缺失 / 字段不对 / 外键悬空** → 空矩阵：倍率全 1、无留痕，世界照常推进（同意图消费的纪律）。`tests/test_restart_consistency.py` 的最小世界就没有 CONTRACTS，照样跑通。

每区当前接到的边（Rxx 来自 `regions.json`）：

| 区 | kind | 势力 | 生效的边 |
|---|---|---|---|
| R01 协议洲 | home | 协议方 | FX01 紧张(a) · FX03 共生(a) · FX04 支配(b) |
| R02 产能洲 | home | 产能方 | FX01 紧张(b) · FX02 支配(b) · FX08 共生(a) · FX11 暗面(a，home 不生效) |
| R03 法规洲 | home | 法规方 | FX04 支配(a) · FX06 暗面(a，home 不生效) · FX10 支配(a) |
| R04 能量洲 | home | 能量方 | FX02 支配(a) · FX05 紧张(a) |
| R05 资本洲 | home | 资本方 | FX03 共生(b) · FX05 紧张(b) · FX06 暗面(b，home 不生效) · FX09 支配(a) · FX15 暗面(a，home 不生效) |
| R06 新洲 | home | 无主 | FX08 共生(b) · FX09 支配(b) |
| R07 裂谷 | badland | 裂谷派系 | FX13 共生(a) · FX14 共生(a) |
| R08 封锁区 | badland | 封锁区 | FX10 支配(b) · FX11 暗面(b) · FX12 共生(b) · FX14 共生(b) |
| R09 边境 | badland | 边境帮派 | FX12 共生(a) · FX13 共生(b) · FX15 暗面(a) |

与 §五 12 条边的对应：①协议↔产能=FX01 ②产能↔能量=FX02 ③协议↔资本=FX03 ④法规→各核心=FX04/FX10 ⑤资本↔能量=FX05 ⑥法规↔资本=FX06 ⑦三核心→新洲=FX08/FX09（FX07 二代）⑧法规↔封锁=FX10 ⑨产能↔封锁=FX11 ⑩烂地三角=FX12/13/14 ⑪资本↔边境=FX15 ⑫母体内裂=FX16（二代，暂不生效）。

## 三 边 → 倍率 → 为什么

每条边先算当日幅度 `amp = intensity × flare × 0.5`，`flare ∈ [0.5, 1.5]` 由种子 `day×104729 + 区号` 决定（同一条边今天可能更紧或更松）。再按下表乘到倍率上：`倍率[类型] ×= 1 + 系数 × amp`，多条边连乘，最后夹到 **[0.5, 1.5]**。

| 关系型 | 作用辖区 | 推哪些类型（系数） | 为什么 |
|---|---|---|---|
| symbiosis 共生 | a、b 双方 | help +1 · teach +1 · build +0.5 · repair +0.5 · slip −1 · breach −1 | 契约定义"互相触发正事件"：活儿有人搭手、手艺有人教，失手与背约都少 |
| tension 紧张 | a、b 双方 | slip +1 · breach +0.6 · teach −1 · build −0.5 · weather +0.5 | 契约定义"互相触发损耗事件"：断供抬价先表现为失手，其次背约；教与建被挤掉，远处的坏消息多起来 |
| dominance 支配 | 只压 b 侧 | b：breach +1 · slip +0.5 · build −1；a：teach +0.5 | 契约定义"单向施加于 b"：被支配的一方答应的事做不到、开工的少；施加方只多一件事——把自己那套教出去（不算施加，不记 memory） |
| hidden 暗面 | 仅 badland 区（a、b 都算） | slip +1 · repair +0.5 · teach −1 | 契约定义"暗面通道，只在封锁/边境/裂谷之间成立"：东西悄悄没了，也被悄悄修好，正经手艺没人教 |

**基线池**：`WEIGHTS[kind]` 的计数（home：build 1 / help 2 / teach 1；badland：repair 1 / help 1 / weather 1）。WEIGHTS 本身没有损耗类，tension/dominance/hidden 的倍率要有落脚点，所以**矩阵生效时**池里额外加入 `COST_BASE = {slip: 0.15, breach: 0.10}` 的低基线；关掉时池回到纯 WEIGHTS。10% 的 weather 门槛、连续好事后的 slip/breach 分支、30% 的翻译规则分支都不受矩阵影响，照旧。

每区倍率范围（第 1–90 天实测，只列 ≠1 的类型）：

| 区 | build | help | teach | repair | weather | slip | breach |
|---|---|---|---|---|---|---|---|
| R01 协议洲 | 0.54–0.91 | 1.20–1.50 | 0.58–1.27 | 1.10–1.29 | 1.09–1.26 | 0.57–1.34 | 0.57–1.32 |
| R02 产能洲 | 0.50–0.82 | 1.16–1.45 | 0.59–1.16 | 1.08–1.22 | 1.09–1.26 | 0.79–1.50 | 0.81–1.50 |
| R03 法规洲 | — | — | 1.16–1.49 | — | — | — | — |
| R04 能量洲 | 0.78–0.92 | — | 0.62–1.09 | — | 1.08–1.22 | 1.15–1.45 | 1.09–1.27 |
| R05 资本洲 | 0.88–1.16 | 1.20–1.50 | 0.81–1.41 | 1.10–1.30 | 1.08–1.22 | 0.51–1.05 | 0.50–0.92 |
| R06 新洲 | 0.70–1.01 | 1.15–1.45 | 1.15–1.45 | 1.08–1.22 | — | 0.62–0.99 | 0.67–1.13 |
| R07 裂谷 | 1.16–1.44 | 1.34–1.50 | 1.34–1.50 | 1.16–1.44 | — | 0.50–0.71 | 0.50–0.71 |
| R08 封锁区 | 0.62–1.15 | 1.34–1.50 | 0.78–1.50 | 1.29–1.50 | — | 0.51–1.22 | 0.50–1.01 |
| R09 边境 | 1.18–1.50 | 1.37–1.50 | 0.93–1.50 | 1.27–1.50 | — | 0.50–0.85 | 0.50–0.69 |

（"—" = 恒为 1。badland 区的池里没有 build/teach，这两列的倍率算出来但不参与抽样；home 区的池里没有 repair，同理。）

读法举例：产能洲（R02）接了紧张 + 被支配 + 共生三条生效边 → 失手/背约接近上限 1.5、建设压到下限 0.5，但 help 仍高——这就是 §五 ①"紧张+共生"在抽样层的样子。法规洲（R03）三条边全是施加方且两条暗面在 home 不生效 → 只剩 teach 偏高。

## 四 留痕

`modules/m-w2-clock/data/faction-trace.jsonl`（已 gitignore，只追加，与 events.jsonl 同样 fsync；写失败只打 stderr，不阻断推进）。只有**走了加权抽样且倍率 ≠ 1** 的那一天那一区才记：

```json
{"day": 1, "region": "R08", "edge": "FX12", "multiplier": 1.5, "type": "help", "event_id": "E0001"}
```

- `edge`：对被选中类型推力最大的那条边（被选类型没有直接推力时，取当日推力最大的边）
- `multiplier`：被选中类型当日的倍率（保留 3 位）
- `type` / `event_id`：方便对回 events.jsonl

## 五 如何关掉

```
set SILICON_NO_FACTION_BIAS=1      （也认 true / yes / on）
python modules/m-w2-clock/engine.py 30
```

关掉后：倍率全 1 → 池回到纯 WEIGHTS → 走旧版 `rng.choice(pool)` → 不写留痕。此时事件流与改动前**逐字节一致**（同一天同一种子结果确定，这条在开关两侧都成立）。

## 六 验证记录（2026-12-04，隔离工作树）

| 项 | 结果 |
|---|---|
| `python tools/sim_test.py` | **10/10 通过**（T2 并发 300/300 唯一、T6 最高 38% 损失 30%、T12 有事件 9/9 数值变化 8 块 状态 4 种 带因果 51/60） |
| `python modules/m-w2-clock/engine.py 30` | rc=0 · 30 天里 **18 天**有矩阵留痕 |
| `python tools/world_ops.py validate` | rc=0 |
| `python modules/m-w2-clock/tests/test_restart_consistency.py` | OK（无 CONTRACTS 的最小世界，分批推进与连续推进逐字节一致） |
| 开关对比（临时副本，各 120 天，同一起点） | 开：`{help 46, weather 22, teach 18, repair 12, build 8, slip 7, breach 4, blackout 3}` · 最高 38% · 损失 30% · 留痕 74<br>关：`{help 45, weather 22, teach 17, repair 13, build 15, slip 4, breach 1, blackout 3}` · 最高 38% · 损失 25% · 留痕 0<br>→ 分布不同（build 8↔15、slip 7↔4、breach 4↔1），两侧都过 T6 |

复算开关对比：把仓库复制到临时目录、清空 `modules/m-w2-clock/data/` 后 `python tools/setup.py`，再分别在设/不设 `SILICON_NO_FACTION_BIAS=1` 下跑 `engine.py 120`，统计 events.jsonl 的 type 分布。

## 七 已知边界

- 倍率是"微调"：单区单类的概率变动在几个百分点量级，想看到更硬的势力事件（§九 的每日 ≤N 条势力事件、blackout 簇）要另开提案，本模块不抢 writer。
- 代数固定为 1；FX16 越阈与代数推进未实现，二代以后的边不会生效。
- `module.json` 的 `writes` 未登记 `data/faction-trace.jsonl`（本任务限定只改 engine.py / data / 本文；与既有的 `intent-conversions.jsonl` 同样未登记，validate 不查此项）。
