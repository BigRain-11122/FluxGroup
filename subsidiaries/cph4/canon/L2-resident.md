# 分正典 · L2 居民域（人口生产）

> 本线唯一正典。**只写结论与指针**，过程与细节进 `subsidiaries/cph4/canon/LESSONS.jsonl`。
> 维护：人席　·　复核周期：季度　·　上次复核 2026-12-02　·　下次复核 2027-03-02

---

## 一、定位（一句话）

人口工厂：genes 基因库 → census 户籍 → 年轮迭代。硅基世界的"人从哪来"。

## 二、现状（可核验）

OSLoop 在跑；2026-12-02 已完成历史归一（旧史存 `archive/pre-fork-20261127`）。

2026-12-03 基线（三闸实测）：**selftest 38 项 · run_all 十层（CLI 冒烟 48 断言）· validate 19 模块**，全 rc=0。
- 写源数据一律预演 + `--apply --yes` 双开关：`split`、`migrate-needs`（含 `--revert` 回滚）；`derive/bonds/behavior --out` 可改道，命令面全部可端到端测。
- T8 兜底可达已执行（10%、1,266 人清空留 `needs_orig`，diff 1,147 人全为预期两类；commit 75f5aab81，可一键回滚）。
- 确定性地基：`tests/fingerprint.py` 世界指纹 + 全量推演摘要，selftest 含跨进程逐字节一致与真打乱负控；engine 侧 time.json 加 seed/hash 为提案（`DESIGN/PROPOSAL-engine-fingerprint-v1.md`，m-w2-clock 独占未动）。
- 新契约 `CONTRACTS/snapshot.schema.json` v0.1（下发协议：版本协商/增量游标/sha256），`test_snapshot.py` 7 项自校验为第十层。
- 自动推进机制：队列 `modules/m-p1-resident/subsidiaries/cph4/docs/AUTO-DRIVE.md`（AD-001~015：12 done、3 待时机）+ 感知/执行/决策/自省四层定时；本地夜压 `fuzz_lab` 单夜 944,420 随机世界零失败（计划任务 03:10）。
- 卖点口径统一为「**389 个被记住的人**」（12,661 是仪表盘数字，不作宣传口径）。

## 三、规则与契约指针

`silicon-earth/docs/DOMAINS.md` §三（人口层职责）· `subsidiaries/cph4/fleet/NESTED-REPOS-v1.md` ·
`silicon-earth/modules/m-p1-resident/subsidiaries/cph4/docs/AUTO-DRIVE.md`（任务队列与台账）·
`CONTRACTS/snapshot.schema.json`（下发协议）· `CONTRACTS/factions.schema.json`（势力与 mod 纪律）

## 四、经验与教训（结论行，细节在 LESSONS.jsonl）

- 两个写者推同一数据仓会分叉；数据分叉不能 rebase，只能先取证再定"谁活"。
- 提交信息必须与 diff 对账：工具回执"成功"不等于改到了；登记 done 前用 `git show --name-only` 核。
- 负控自身要先被证明会失败：`or True`、`xs[:10]+xs[10:]` 这类假负控比没测更危险。
- 验证不经 shell 重定向（PowerShell 默认写 UTF-16，会把好数据伪装成损坏）；在 Python 内捕获。

## 五、待决与下一步

- 见 `subsidiaries/cph4/fleet/PLAN.json`（主营）或本线 README；**待决项必须写在这里，不许只留在脑子里**
- 本线挂起：AD-010（势力账本 v0.2，等 m-w2-clock 消费矩阵时一并升版）、AD-011（协议分裂防身份断层）、AD-012（势力叙事节点居民）；engine 侧指纹字段待 m-w2-clock owner 采纳提案。

## 六、复核

| 项 | 值 |
|---|---|
| 上次复核 | 2026-12-03 |
| 下次复核 | 2027-03-02 |
| 复核人 | 人席 |
| 触发条件 | ①本线决策改变 ②本线出事故 ③季度到期，任一即复核 |
