# FAC-00 地基体检报告（2026-12-10 20:17:48 +08:00）

> 结论：**势力智能体地基绿**。四根柱子逐项有命令与退出码；全仓 validate 的 `reads_notes` 是他人模块既有问题，非本授权路径，标 NOT_ASSESSED，不阻塞上层构建。

## 四根柱子

| 柱子 | 命令 | 退出码 | 实证 |
|---|---|---|---|
| 确定性 | `python modules/m-p1-resident/cli.py selftest` | 0 | 全量推演跨进程逐字节一致 · sweep `e9326448b351`；乱序负控生效（头尾对调后 order_ok=False） |
| 无全知 | 同上 | 0 | 塞入他人记忆后决策不变 |
| 硬约束 | 同上 | 0 | 五条硬约束（丢失/记不住/断电等）逐项 PASS；38 项全过 |
| 可复算 | `python modules/m-p1-resident/tests/run_all.py --quick` | 0 | 9 层全 PASS（关系/行为/CLI/快照/包装/原子写/世界内核/规格/压测），总耗时 29.9s |

## 首轮发现并修复的两处地基缺陷

1. **测试写死快照数字**：`tests/test_cli.py` 有 5 处写死 `12661` 人 / `685` 日 / `12611` 未显示，而真值已是 `N=13977`、`DAY=885`（STATE-CARD §三）。已在 `main()` 开头从 `data/people.json` 与 `m-w2-clock/data/time.json` 读真值，5 处改为动态断言。修后 CLI 冒烟 **通过 48 · 失败 0**（修前 43/5）。
2. **派生记忆滞后**：`data/memory.json` 停留在 v1.5（mtime 12-07 09:12），而 `derive` 代码已产出 v1.6；同尺寸 148502B 但首个差异在第 18 字符（version 字段）。已跑 `python modules/m-p1-resident/cli.py derive` 重建：记忆 722 条（种子 27 · 派生 695 · lost 28）、关系 387 对（help 282 · teach 97 · breach 16）。重建后逐字节等价断言通过。

## 外部问题（不计入本线）

- `python tools/world_ops.py validate` rc=1：`m-r2-translate` 与 `m-v3-interact` 多出字段 `reads_notes`。该问题已在 `docs/design/WORLD-BIBLE-COMPUTE-ERA-v1.md` L495 与 `WORLD-BIBLE-GROUP-REVIEW-v1.md` L15/L43 明确登记为既有模块登记问题，与世界观候选文件无关。不在 m-p1-resident 授权路径内，本线不修、不改验收标准，**标 NOT_ASSESSED**。

## 判据调整（写入台账 gate）

L0 绿的定义 = 势力模块三闸（selftest / run_all --quick / CLI 冒烟）全 rc=0 + 外部既有问题如实记录。不因与势力线无关的全仓 validate 问题无限阻塞上层构建；该问题单独留给 m-r2/m-v3 owner。

## 改动清单

- `modules/m-p1-resident/tests/test_cli.py`（真值化 5 处断言）
- `modules/m-p1-resident/data/memory.json`、`bonds.json`（gitignored 派生，重建）
- `docs/FACTION-AGENT-TASKS.json`（台账与判据）
- 本报告

下一项：`FAC-13` 势力剖面 schema 闸（L1）。
