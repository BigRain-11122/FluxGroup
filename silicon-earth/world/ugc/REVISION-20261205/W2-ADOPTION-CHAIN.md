# W2 · UGC 采用链交付报告（2026-12-06）

> 席位：W2 UGC 采用链（job 14，`silicon-earth/docs/STATUS.md` L62）
> 授权：仅新增 `tools/{pkg-check.mjs,world-run.mjs,session.mjs}` 与 `rules/adopt.js`；
>       产物只写 `subsidiaries/media/**/candidates/**`、`receipts/candidates/**` 与本文件。
> 依据：`PLAN-v2.md` P0–P3、`DECISIONS.md` D15 / D16 / D25、`WORLD-CLASS-BARS-v1.md` §1–§3。
> 状态：**候选可复算，不是验收通过**。没有 exe、没有引擎实机、没有真人试玩；A1–A4 = NOT_ASSESSED。

---

## 0 结论速览

| 目标 | 结果 | 证据 |
|---|---|---|
| ① pkg-check 校验 `flux.ugc-package/1`、禁 effects/affects、digest/证据绑内容 | **PASS 2/2**，反例 5/5 被拒 | §3.1 / §3.2 |
| ② world-run 读真 day573 time/events/state，两次逐字节相同 | **PASS**，文件 sha256 完全一致 | §3.3 |
| ③ session 三进三出，产出 `accept-first-street.json` 字段草案 | **PASS**，A5/A6/A7/A8/A9/A10 均为 true | §3.4 |
| ④ `rules/adopt.js` 由世界规则写采用，review pass 只解锁候选 | **PASS**，pending / adopted / refused 三态齐全 | §3.5 |

三条铁律均已落地：作者包禁 `effects`/`affects`（机检拒收）；`review.status=pass` 且零 trials 时
`adoption.status=pending`，不是 `adopted`；证据 digest 与作品 digest 不一致即失效。

---

## 1 唯一新增写集

```
silicon-earth/world/ugc/tools/pkg-check.mjs     # P0 机检（零依赖，契约正身为唯一真源）
silicon-earth/world/ugc/tools/world-run.mjs     # P1 最小世界核 + 确定性回放
silicon-earth/world/ugc/tools/session.mjs       # P3 三进三出编排 + 回执草案
silicon-earth/world/ugc/rules/adopt.js          # 世界侧采用规则（CommonJS，纯函数）
```

候选产物（均非验收位）：

```
silicon-earth/world/ugc/subsidiaries/media/w2-adoption/candidates/packages/memorial-ornament@1.0.0/{package.json,*.png}
silicon-earth/world/ugc/subsidiaries/media/w2-adoption/candidates/packages/low-power-tool@1.0.0/{package.json,*.png}
silicon-earth/world/ugc/subsidiaries/media/w2-adoption/candidates/negative/{bad-effects,bad-affects,bad-digest,bad-review-binding,bad-adoption.json}
silicon-earth/world/ugc/subsidiaries/media/w2-adoption/candidates/{three-visits.json,three-visits.used.json,plan.draft.json,events-excerpt.jsonl}
silicon-earth/world/ugc/subsidiaries/media/w2-adoption/candidates/world-run/{replay-a.json,replay-b.json}
silicon-earth/world/ugc/receipts/candidates/accept-first-street.draft.json
silicon-earth/world/ugc/receipts/candidates/world-run.replay.json
```

**`receipts/accept-first-street.json` 不存在**（已机检 `Test-Path = False`），不冒充已验收。
`subsidiaries/media/` 被 `.gitignore:424` 忽略；候选包通道是 1×1 占位 PNG，只为 digest/机检链路，不是美术资产。

---

## 2 关键设计

### 2.1 digest 公式（pkg-check 与 adopt.js 共用同一实现）

```
digest = sha256: canonical({
  workId, version, role,
  params: { values },
  channels: { <channelName>: 'sha256:<原始文件字节哈希>' }
})
```

- `canonical` = 键按字节序排序的紧凑 JSON；不含 review/证据本身。
- 覆盖 D15 要求：workId / version / role / params.values / 通道文件哈希。
- `pkg-check --stamp <dir>` 仅为候选样例重钉 `work.digest` 并同步 `review.contentDigest`。
- `review.contentDigest`、`adoption.workDigest`、`evidence.dryrun.digest`、
  `evidence.review.contentDigest` 必须全部等于该 digest；内容一改旧证据即失效。

### 2.2 真数据与 day685 边界（D25）

只读三份恢复件，任何一份与另一份不一致即**拒绝运行并报错**，绝不补造：

```
silicon-earth/modules/m-w2-clock/data/time.json      day=573 seq=573
silicon-earth/modules/m-w2-clock/data/events.jsonl   573 行 E0001–E0573
silicon-earth/modules/m-w3-settle/data/state.json    9 区结算态（settle.py 从真事件派生）
```

机检一致性：事件数=seq、最大事件号=seq、末事件 day=time.day、state.day=time.day、
逐区事件数与 settle 计数相同。`day685: ABSENT: not reconstructed, not asserted` 写进每份产物。
`--days 30` 解释为「真实快照末尾 30 天窗口（544–573）」，**不是再推进 30 天**；
`--seed 7` 只是确定性运行标签，代码里没有 PRNG。

### 2.3 评审 ≠ 采用（D15）

`rules/adopt.js evaluateAdoption()` 的决策顺序：

1. 包内出现 `effects`/`affects` → 直接抛错；
2. `review.contentDigest` 与作品 digest 不符 → `refused`（旧证据失效）；
3. 未 `review.status=pass` → `pending`（连候选都未解锁）；
4. 世界派生需求 ≤ 0 → `pending`；
5. harmful trials > helpful → `refused` + `refusedReason`；
6. helpful trials < 2 → **`pending`（评审通过仍不 adopted，这是关键门）**；
7. 上述全过 → `adopted`，`by=world`。

世界需求从**全部 573 条真实事件 + 9 区结算态**派生（`memorial=31`、`tool=44`），
不手填；末 30 天窗口只用于离线 tick 回放。effects 只由 `params.values` 经世界规则计算。

---

## 3 命令与输出（实跑）

### 3.1 P0 正例：`node tools/pkg-check.mjs <两包> --json`（rc=0）

```
checked=2 passed=2 failed=0 ok=true
memorial-ornament@1.0.0  digest=sha256:f5aeb912c5ca074ec43d08ed1bcadbb802640da3f237f57c6e502d664ea9737a
low-power-tool@1.0.0     digest=sha256:a8e5bf23b07f3c3f0c714436637918cd646eac3107f7221ced95c1b39143b5a0
checks: noEffectsOrAffects=true schema=true channels=true digest=true reviewBinding=true
```

### 3.2 P0 反例（全部 rc=1）

```
bad-effects          → 作者包禁 effects/affects: effects
bad-affects          → 作者包禁 effects/affects: work.params.values.affects
bad-digest           → work.digest 不符（声明 1111… / 实算 f5ae…）
bad-review-binding   → review.contentDigest 未绑定内容（2222… != f5ae…）
--adoption bad-adoption.json → 采用证据未绑定内容：evidence.dryrun.digest=3333…
```

### 3.3 P1：`node tools/world-run.mjs --days 30 --seed 7 --json`（rc=0，连跑两次）

```
replayDigest      = sha256:ee39de0ccbebc75730c8a3858d43c2496df58209c06f99471cbf863860f26f79
sha256a           = sha256:437154ec98a3d2cb8e1b1a810232a6e059e8458dc396bad65c52517c7cb85986
sha256b           = sha256:437154ec98a3d2cb8e1b1a810232a6e059e8458dc396bad65c52517c7cb85986
byteIdentical     = true
sourceDay         = 573   day685 = ABSENT
offlineTickBatches= 30    windowEvents = 30（day 544–573）
```

跨进程复核（PowerShell `Get-FileHash`）：`replay-a.json` 两次运行哈希均为
`437154EC98A3D2CB8E1B1A810232A6E059E8458DC396BAD65C52517C7CB85986`，
与 `replay-b.json` 相同 → **两次逐字节相同**。

### 3.4 P3：`node tools/session.mjs --script subsidiaries/media/w2-adoption/candidates/three-visits.json --json`（rc=0）

```
ok=true  deterministicTwice=true
A5=true A6=true A7=true A8=true A9=true A10=true
adoptionStatuses = [pending, adopted, refused]   # 评审-only / 世界采用 / 拒绝
plan = { who: P0702, next: repair,
         why: "裂谷(R07) positivity=31 state=dispersing realEvents=62; P0702 appears 15x
               in that region; derivedNeeds memorial=31 tool=44" }
receiptDraft = silicon-earth/world/ugc/receipts/candidates/accept-first-street.draft.json
```

回执草案字段：`schema=flux.accept-first-street-draft/1`、`status=candidate`、
`accepted=false`、`source.day=573`、`day685=ABSENT`、A1–A4=NOT_ASSESSED、
`checks{A5..A10}`、`adoptionGate{cases,evidenceBinding,records}`、
`artifacts{...}`、`events[18]`（含 `player.enter/leave`×3、`session.intent`×3、
`world.tick{source:offline}`×2、`resident.decide`+`effect.applied`、
`work.demanded→work.trialed→work.feedback` 同 workId、`work.refused` 带 reason、`plan.generated`）。
同一 `saveId=save-w2-day573` 贯穿全部事件；离线 6h/12h 对 1h/tick，偏差 0%。

### 3.5 adopt.js 门单测（node 内联，rc=0，12/12）

```
reviewOnlyPending=true worldAdopted=true harmfulRefused=true refusedHasReason=true
effectsFromParams=true rulesId=true bindingOk=true bindingDetectsDrift=true
deterministic=true forbiddenThrows=true schemaShape=true noExtraFields=true
adopted effects = [{needs.memorial.comfort, 9.17, score}, {needs.memorial.served, 31, residents}]
```

---

## 4 边界 / 未验收（如实标注）

- **P2 / T 门 NOT ASSESSED**：`contracts/ugc-package.schema.json` 钉 `pitchDeg=60,yawDeg=0`，
  与 `art-world-v1.json` 的定版 55/25 冲突；按授权**未改契约**，故本机的候选包只满足当前 schema，
  不满足定版机位。引擎装载、`loaded=2, fallback=0`、截图均未做。
- **P4 / P5 NOT ASSESSED**：无 `build/win64/FluxStreet.exe`、无真人存档、无真人试玩。
- **A1–A4 NOT_ASSESSED**：回执草案只覆盖 A5–A10（另含 A8/A9 草案），不冒领 A1–A4。
- **G0 未复跑**：新文件均 untracked，`verify-pin`/`judge`/变异测试由判据席收口；工作树既有漂移
  （`style.json`、`tools/*` 等 subsidiaries/cph4/tools/asset_index.py 状态，D22/D24 的 DECISIONS 改动）先于本任务存在，本任务未触碰。
- **候选通道为占位 PNG**：只验证机检/digest 链，不构成美术验收或 A4 的"随包内容可用"。
- **回放时间非墙钟**：session 时间戳来自确定性脚本；A7 用脚本墙钟差与 tick 数对齐证明，
  不冒充真实世界当前时间。day685 仍缺，`cli.py merge` 未推进。

---

## 5 写集合规声明

- 已写：4 个授权代码文件 + 本文件 + `subsidiaries/media/w2-adoption/candidates/**` + `receipts/candidates/**`。
- **未写**：`contracts/**`、`DECISIONS.md`、`m-a4-engine/**`、任何 `tools/**` 既有文件、
  `receipts/accept-first-street.json`、`examples/**`、`scripts/**`、`test/**`。
- `git diff --stat -- contracts DECISIONS.md m-a4-engine` 中显示的改动均为**任务开始前既有**；
  本轮未向这些路径写入任何字节。
- 未执行 `git add` / `git commit` / `--update` 重钉。

---

## 6 复算入口

```bash
cd K:/Fluxgroup/FluxGroup/silicon-earth/world/ugc
node tools/pkg-check.mjs subsidiaries/media/w2-adoption/candidates/packages/* --json
node tools/world-run.mjs --days 30 --seed 7 --json     # 连跑两次比 sha256a/b
node tools/session.mjs --script subsidiaries/media/w2-adoption/candidates/three-visits.json --json
# 反例：node tools/pkg-check.mjs subsidiaries/media/w2-adoption/candidates/negative/bad-effects --json（应 rc=1）
```
