# 日审 / 周省模板（7×24）

> 用法：日审复制 §A 到 `silicon-earth/REVIEW-<YYYYMMDD>.md`；周省复制 §B 到 `silicon-earth/WEEKLY-<YYYYMMDD>.md`。
> 路径根=`K:\Fluxgroup\FluxGroup\`。`VERDICT ∈ {PASS, REVISE, FAIL, NOT_ASSESSED}`。缺命令+输出即 `NOT_ASSESSED`。
> 门槛数值只在 `WORLD-CLASS-BARS-v1.md` 定义，本模板不复制；翻案走 `GOVERNANCE-7X24-v1.md` §二，指针见 `DECISION-LOG.md`。

## A 日审 REVIEW-<date>.md

```
date: <YYYY-MM-DD>
round: <n>
owner: <W8 治理席 / 轮值>
base: [STATUS.md, DECISION-LOG.md, WORLD-CLASS-BARS-v1.md]
```

### A1 六面 verdict（席位面）

| face | 席位 | bar 块 | VERDICT | evidence（路径+命令+rc/输出） | action（一行） |
|---|---|---|---|---|---|
| F1 产品 | game/systems/economy designer | B1–B3 | `<V>` | `<path;cmd;rc>` | `<next>` |
| F2 技美 | technical-artist + shader | B4, B6 | `<V>` | `<path;cmd;rc>` | `<next>` |
| F3 引擎 | unity-specialist | B5 | `<V>` | `<path;cmd;rc>` | `<next>` |
| F4 QA资产 | qa-lead + asset-audit | B8 | `<V>` | `<path;cmd;rc>` | `<next>` |
| F5 范围估时 | scope-check + estimate | B7, B9 | `<V>` | `<path;cmd;rc>` | `<next>` |
| F6 红队 | 决策委员会功能席 | 全部 | `<V>` | `<attack n;回应 n;path>` | `<next>` |

F2 必附 art-critique 六面分：构图/光/色/材质/表演/叙事 各 0–5，证据路径同 F2。

### A2 逐块面门槛（8 行必填，缺一行=该面 `NOT_ASSESSED`）

| block | BAR_REF | CMD | OUT(rc/关键值) | VERDICT | EVIDENCE 路径 | 回执指针 |
|---|---|---|---|---|---|---|
| B1 世界内核 | §1 | `tools/act.py --verify`; `world_ops.py validate` | `<out>` | `<V>` | `<path>` | W1-WORLD-CORE.md |
| B2 玩家参与 | §2 | 三进三出回执; 事件摘录 | `<out>` | `<V>` | `<path>` | W2-ADOPTION-CHAIN.md |
| B3 UGC 采用 | §3 | `pkg-check.mjs`; `asset-check`; `art_world_check` | `<out>` | `<V>` | `<path>` | W2-ADOPTION-CHAIN.md |
| B4 美术风格 | §4 | `style.json`; `art_world_check.py`; 缩略图; 实机截图 | `<out>` | `<V>` | `<path>` | WORLD-CLASS-STYLE-BENCH.md |
| B5 团结引擎 | §5 | T 门截图; Profiler/Memory; Windows 包 | `<out>` | `<V>` | `<path>` | W3-ENGINE-GATE.md |
| B6 3D/PBR | §6 | GLB + 五图 + 导入回执 | `<out>` | `<V>` | `<path>` | W5-PBR-NORMALIZE.md |
| B7 本地批产 | §7 | `silicon_art_batch.py` 日志; manifest; 通道 QC | `<out>` | `<V>` | `<path>` | W6-CHANNELS.md |
| B8 QA/上线闸 | §8 | `node tools/judge.mjs --json --level unit`; 变异测试; `node tools/checkpoint.mjs`; integration | `<out>` | `<V>` | `<path>` | W7-QA-PERF.md |

> 回执指针前缀=`world/ugc/REVISION-20261205/`。通用 gate 全绿不得替代本表。

### A3 停线条件（命中即 STOP，留证）

| code | 触发 | 本轮(Y/N) | 证据路径 |
|---|---|---|---|
| S1 PIN_FAIL | `pinOk≠true` 或变异判据仍 PASS | `<Y/N>` | `<path>` |
| S2 FORGED_WORLD | day1 冒充 day685 / 手写派生 | `<Y/N>` | `<path>` |
| S3 CREDIT_GT_500 | 未 CEO 确认 | `<Y/N>` | `<path>` |
| S4 MULTI_RUNNER | 同镜/同资产并发提交 | `<Y/N>` | `<path>` |
| S5 VRAM_LOW | 显存/内存低于闸值 | `<Y/N>` | `<path>` |
| S6 NO_EVIDENCE | 产物无命令+输出路径 | `<Y/N>` | `<path>` |
| S7 BLOCK_FAIL | 任一 B1–B8 `VERDICT=FAIL` | `<Y/N>` | `<path>` |

### A4 次日派单

| lane/job | face/block | 交付路径 | 验收命令 | 截止 | blocker |
|---|---|---|---|---|---|
| `<W#/L#>` | `<F#/B#>` | `<path>` | `<cmd>` | `<date>` | `<blocker或none>` |

### A5 结论

`REVIEW_VERDICT = PASS|REVISE|STOP`；`stop_codes = <S1..S7 或 none>`；`sign = <席位/签名>`；`STATUS.md 已覆盖写回 = Y/N`

## B 周省 WEEKLY-<date>.md

```
week: <YYYY-MM-DD ~ YYYY-MM-DD>
owner: <W8 治理席 / 轮值>
base: [DECISION-LOG.md, STATUS.md, REVIEW-*.md]
```

### B1 假绿复盘

| id | 假绿信号 | 真值命令 | 根因 | 出生地闸 | 复发次数 | 证据路径 |
|---|---|---|---|---|---|---|
| `<id>` | `<signal>` | `<cmd>` | `<cause>` | `<gate>` | `<n>` | `<path>` |

### B2 规则失效

| rule_id | 反例证据 | 失效类型 | 处置 | 证据路径 |
|---|---|---|---|---|
| `<rule>` | `<path;cmd;out>` | 误杀/漏放/过时/无标定 | 保留/改/废（+Dxx 或 TICKET） | `<path>` |

### B3 翻案触发

| Dxx | 触发条件（指针，不展开） | 本轮命中(Y/N) | 证据路径 | 动作 | CEO 确认 |
|---|---|---|---|---|---|
| D13/D22/D23/D24/D25 | `DECISION-LOG.md` §2 | `<Y/N>` | `<path>` | 开翻案包/不开 | `<Y/N或NA>` |

### B4 输出

`WEEKLY_VERDICT = PASS|REVISE|STOP`；`rule_changes = <list>`；`reversal_opened = <Dxx或none>`；`next_week_dispatch = <REVIEW-<date> / STATUS.md 指针>`

生成：2026-12-06 · W8/job 20 · 短字段、可机读、只指路径。
