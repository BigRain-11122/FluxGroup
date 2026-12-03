# 提案 · 世界指纹进 time.json（AD-014 的 m-w2-clock 侧，不自行实施）

> 2026-12-03，m-p1-resident 侧已交付（commit 6779b9e96）。`time.json` 归 **m-w2-clock 独占写**，本模块只读，故以提案交付，验收标准随文。
> 背景：技术评审席指认「`engine.py` 用 `Random(day*7919)` 但 `members` 取 `people.json` 列表顺序，一次 split/merge 重排即改变世界史；可复算承诺没有指纹=空头」。

## 一 要加什么

`time.json` 现仅 `{version, day, seq}`。建议增三字段（全部只增不改语义）：

```json
{
  "version": "1.0",
  "day": 685,
  "seq": 686,
  "world_seed": "7919",              // 引擎 RNG 基数，写死并显式化，禁止随手改
  "rules_hash": "07233fa9…",          // 规则指纹：spec + 四契约的联合摘要
  "people_hash": "b31ac2…",           // people.json 内容摘要（顺序敏感）
  "snapshot_schema": 1                // 可选：声明下发快照的协议版本，客户端协商用
}
```

- `rules_hash` / `people_hash` 的算法**直接复用** `modules/m-p1-resident/tests/fingerprint.py`（同一实现，两套口径必漂移）。
- `people_hash` 必须在校验 `people.json` 已按 id 升序规范化后再算；未规范化应拒绝推进并报警。

## 二 三处配套改动（都在 m-w2-clock 侧）

1. `engine.py` 取 `members` 前先 `sorted(by id)`，把「顺序依赖」变成显式不变量；
2. 每次推进（day/seq 变化）时重算 `people_hash`，发现与上次不同 → 在事件流写一条 `type=slip` 的「人口基准变更」提示（让世界史可解释）；
3. 推进前自检：若 `rules_hash` 与上次记录不同 → 拒绝沿用旧缓存/旧重放结果，日志显式提示「规则已变更，历史需重放」。

## 三 验收标准（给 m-w2-clock owner）

1. 同一 `people.json` + 同一 `day` 区间，**两台机器/两次进程跑出的事件序列逐字节一致**；
2. 故意把 `people.json` 行序打乱后重跑 → 引擎**必须报警**而非静默产出不同历史；
3. `time.json` 三新字段缺失时，老流程仍可运行（向后兼容，字段可选）；
4. `tools/world_ops.py validate` 全绿（19 模块，含 bonds/记忆/事件外键）。

## 四 我方已就位的部分

- `tests/fingerprint.py`：世界指纹 + 全量推演摘要，可当子进程调用；
- `selftest` 38 项含「全量推演跨进程逐字节一致」与「people 顺序规范化」与真打乱负控；
- `CONTRACTS/snapshot.schema.json` v0.1：下发协议（含 `rules_hash` 与增量游标语义），`tests/test_snapshot.py` 7 项自校验；
- 当前基线值（供对照）：`sweep_digest=b6163f53e7c6268ad81e2547…`、`rules_hash=07233fa9719b204f21f5dd27…`。
