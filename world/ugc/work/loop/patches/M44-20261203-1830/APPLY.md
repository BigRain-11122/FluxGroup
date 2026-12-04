# M44 应用包（已落盘 + 反向验证 + 一键重放）

> 本目录同时是**材料源**和**重放源**：`work/loop/` 不在 worker 的还原面里，所以即使某一轮被
> 在飞 worker 的旧 `PROTECTED`（仍含 `tools/judge.mjs` / `test/run-all.mjs` 整文件 md5）
> 判 `tamper-protected` 回滚，这里的内容也会原样留下，可用根目录 `m44-apply.mjs` 一键重放。

## 1. 正文六件

| 路径 | 来源 | 说明 |
|---|---|---|
| `test/run-all.mjs` | 本目录 `run-all.mjs` | 按子进程退出码记成败；结束原子写 `test/.results.json`（含规则用例名） |
| `tools/judge.mjs` | 本目录 `judge.mjs` | 先删旧结果 → 跑 run-all → 只读结果文件；`problems[0]` 落 `testCode` |
| `tools/judge-results.mjs` | 本目录 `judge-results.mjs` | 结果结构 / 判据 / 原子读写纯模块 |
| `test/suite-baseline.json` | 本目录 `suite-baseline.json` | 覆盖地板：53 个单测文件 + 45 条用例名（按名只增不减） |
| `test/unit/judge-results.mjs` | 本目录 `judge-results.test.mjs` | 本轮新增单测（5 组） |
| `test/unit/worker-criteria-gate.mjs` | 本目录 `worker-criteria-gate.mjs` | 同步结构闸口径：放开四条、其余八条仍整文件钉死 + 结果通道标记 |
| `tools/ugc-auto-worker.mjs` | 不复制，`m44-apply.mjs` 幂等 splice | `PROTECTED` 去掉 judge / run-all；加 `HARNESS_FILES/MARKERS` + `harnessSnapshot / harnessRegressed` + `tamper-harness`；`dirHash` 跳过 `test/.results.json` 生成物 |

## 2. 落地后的语义

- `run-all` 每轮把结构化结果写到 `test/.results.json`（tmp→rename 原子写），末行仍打人读汇总，但**判官不再读它**；
- `judge` 先删旧 `test/.results.json`，再跑 `run-all`，然后只认这个文件：
  `schema / level / 组数自洽 / 失败组 / 覆盖地板`，任一条不过即 FAIL；
- `test/.results.json` 缺失（run-all 崩溃、被换空壳、只跑一半）= `results-missing` → FAIL；
- 地板按**名字**逐条比对：删一条单测 = `suite-shrunk`，删一条 manifest 用例 = `suite-cases` → FAIL。
  新增用例不需要改地板。
- `test/.results.json` 是生成物：不进 `stateHash`，否则每轮都被判成「有改动」，`no-change` 闸永远失效。

## 3. 落地后按顺序跑（本会话禁 shell，均未执行）

1. `node test/run-all.mjs --level unit` —— 期望 54 组（53 单测 + 1 规则回归）全绿，
   并确认 `test/.results.json` 出现、`schema` = `ugc.results/1`、`fail` = 0；
2. 反向验证（任务单验收）：
   - 临时把 `test/unit/` 下任一 `.mjs` 移走再跑 `node tools/judge.mjs` —— 期望 FAIL 且 `testCode` = `suite-shrunk`；
   - 把 `test/cases/manifest.json` 里一条用例注释掉再跑 —— 期望 `testCode` = `suite-cases`；
   - 验证完原样还原（地板清单不要动）；
3. `node tools/judge.mjs` —— 期望 `PASS` / `contractOk:true` / `removed:[]`；
4. `node tools/verify-pin.mjs --update` —— 重钉判据（`tools/judge.mjs`、`test/run-all.mjs`、`tools/judge-results.mjs`、
   `test/unit/judge-results.mjs`、`test/suite-baseline.json`、`test/unit/worker-criteria-gate.mjs` 必 CHANGED/ADDED）。

## 4. 若被在飞 worker 回滚

```bat
node m44-apply.mjs --check     :: NEED-APPLY / PASS
node m44-apply.mjs --apply     :: 锁龄 <120 分钟会拒写（等 worker 退出，或 --force 硬落）
```

重放后重复 §3。`--apply` 会先把将被覆盖/删除的正文件备份到本目录 `pre-apply-<ts>/`。

注意：**在飞 worker 进程内存里的 `PROTECTED` 是旧的**，这时硬落仍会被 `tamper-protected` 回滚一次；
等 worker 退出（锁文件消失）再 `--apply`，下一次 tick 的进程就会加载新判据。
