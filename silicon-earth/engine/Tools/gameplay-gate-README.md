# 玩法闭环闸 gameplay_gate.py（v1 · 2026-12-08）

## 跑法

```powershell
python 'D:\FluxGroup\silicon-earth\engine\subsidiaries\cph4\tools\gameplay_gate.py'
# 只跑负控（1 秒自检）：
python 'D:\FluxGroup\silicon-earth\engine\subsidiaries\cph4\tools\gameplay_gate.py' --self-test
```

脚本自定位引擎根目录，与当前工作目录无关；纯只读，不写报告、不改资产。
输出逐项 `PASS/FAIL/SKIP 闸名 明细` + `SUMMARY` + `VERDICT`；`rc=0` 表示无硬伤，`rc=1` 表示至少一闸 FAIL。

可追加到 `run_checks.ps1`（本席不修改该文件）：

```powershell
Write-Host '== GAMEPLAY GATE =='
python (Join-Path $e 'subsidiaries\cph4\tools\gameplay_gate.py')
$gg=$LASTEXITCODE
if($gg -ne 0){ $bad=$true }
```

## 闸与判据（期望值全部写死在脚本里，不从被测文件反推）

| 闸 | 判据 |
|---|---|
| G1_AD_ON_DISK | AD-001…AD-048 共 48 个目录都在 `Assets/_External/Reference/_Reference/POLYGON`，且每个目录至少有一个非 `.meta` 文件（防空壳）。 |
| G2_AD_MAPPING | 设计稿 `## 二` 章节内，48 个 AD 号逐一出现，且所在行归属九势力之一或「通用/事件资产」池；未点名即 FAIL。 |
| G3_SLICES_DESIGN | 设计稿 `## 四` 的切片 A/B/C 各有 ≥1 个已知 AD 号，且该目录真实存在。 |
| G4_SPEC_JSON | `DESIGN/spec/gameplay-systems-spec-v1.json` 可被 `json.load`；文件不存在则 SKIP 并标注，不判绿。 |
| G5A_VERBS | 每个系统 `allowed_verbs`/`verbs` 非空，且只含 帮/问/记/建。 |
| G5B_ECONOMY | 每个系统 `world_response.economy`（或同义键）只含 记忆/关系/算力。 |
| G5C_EVENTS | 每个系统 `world_response.events[].type`（或同义键）落在引擎九型白名单：build/help/teach/repair/gather/weather/blackout/slip/breach。 |
| G5D_METRICS | 每个系统 `metrics` 非空。 |
| G5E_ACCEPTANCE | 每个系统 `acceptance_criteria` 非空。 |
| G5F_STRUCTURE | `systems` 为非空 list/dict，元素均为对象。 |
| G5G_SLICES_SPEC | 规格三切片 A/B/C 各有 ≥1 个已知且落盘的 AD 资产（支持显式 `slices` 或 `systems[].slice` + `polygon_assets`）。 |
| G5H_CONTRACTS | 规格顶层 `contracts` 自报的 verbs / economies / event_types 也必须是上述白名单子集，防止「系统合规、总表偷换」。 |
| G6_NEG_CONTROL | 基线假系统须合法；7 个造假系统须全部被判红，否则本闸 FAIL。 |

字段兼容：顶层与 `world_response` 嵌套都查；中英文同义键（如 `allowed_verbs`、`polygon_assets`、`验收判据`）在脚本常量里列死，缺键即 FAIL。
`VERDICT=PASS_WITH_SKIPS` 表示规格文件尚未落盘、仅规格闸跳过，rc 仍为 0；文件到位后自动转为实检。

## 负控设计（故意造假，必须红）

1. 先验证基线系统（帮 / 记忆 / repair / 有指标 / 有验收）**不报错**，防止校验器「见谁都红」造成假绿。
2. 逐个造假并复用**同一个** `validate_systems()`：
   `verbs=['金币']`、`allowed_verbs=['金币']`、`economy=['金币']`、`events=['gold']`、
   嵌套 `world_response.events=[{'type':'gold'}]`、`metrics=[]`、`acceptance=[]`。
3. 每个案例必须命中预期错误码；漏掉任意一个 → G6_NEG_CONTROL=FAIL → 总闸 rc=1。
   其中「金币」动词正是禁止的第二经济，确保换皮/抽卡式规格不可能蒙混过关。

## 失败定位

- 看 FAIL 行的明细：`missing=` 是缺项，`violations=` 是被测系统 id + 违规 token，`bad_ad=` 是不存在或未落盘的资产号。
- G2 报 `missing=['AD-004']`：设计稿 `## 二` 未点名 AD-004（PolygonAncientEmpire）。本闸只读不改；由设计席在「通用/事件资产」池补一行 `AD-004`，闸即转绿。
- G5A/B/C 报 `:missing_field`：字段名不在兼容清单里，先看规格实际键名再决定是否扩别名（扩的是键名，不是放宽白名单）。
- G5G 报 `no_ad_asset`：该系统/切片没写 `polygon_assets` 或写成非 AD 号。
- G4 FAIL（非 SKIP）：JSON 语法/编码坏了，用 `python -m json.tool <文件>` 定位行号。
- 禁止用「改期望值」让闸转绿：白名单、48 套、A/B/C 都是独立真值；确需变更须走规格变更流程并同步本脚本常量。
