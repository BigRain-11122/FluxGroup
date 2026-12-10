# m-p1-resident · 居民智能体状态卡（2026-12-08 整理）

> 一页讲清"它是什么、怎么跑、真值口径、刚修了什么、下一步"。接手先读本卡 → `AGENT-DESIGN.md`（白皮书）→ `spec/agent-spec.json`（机器规格）→ `src/agent.py`（规则）→ `tests/`（判据）。
> **权威顺序**：实现与测试 > agent-spec.json > 文档。三者冲突先改代码与测试，再同步文档。

## 一 它是什么（一句话）
居民智能体 = 一份可复算的当下：`resident_agent(p) = (identity, memory, bonds, next_action)`。
- 身份七面来自户籍；记忆/关系由事件流纯函数派生；`next` 是确定性规则（**不是 LLM NPC**）。
- 硅基生命由使用沉淀而成；死亡=记忆断裂（`lost`/`unrecognized` 是一等公民）；对外永不宣称意识。
- 只读世界：`m-w2-clock` 的 `events.jsonl` + `time.json`（只取公共日），`m-w1-regions` 的 regions.json。不写世界。

## 二 怎么跑（都从 `engine/SiliconEarth/` 目录执行）
```
python modules/m-p1-resident/cli.py selftest          # 数据与规格闸（38 项）
python modules/m-p1-resident/tests/run_all.py         # 全量闸（11 层：单测+随机世界+负控+并发+真实全量）
python modules/m-p1-resident/cli.py next P0101        # 一个人的下一件事（确定性）
python modules/m-p1-resident/cli.py behavior --day <公共日>   # 全量行为清单（只读）
```
- 全量闸耗时约 20 秒；真实数据只读，前后哈希必须一致。
- 一键总闸：`engine/run_checks.ps1`（含本模块全量闸，软性告警）。

## 三 真值口径（2026-12-08，别再用旧数）
- **人数 = 13,977**（从 `data/people.json` 读，不再写死 12,661）；宣传口径才是「389 个被记住的人」。
- **公共日 = 885**（从 `data/time.json` 读，不再写死 685）。`list` 默认 50 人，未显示 = `N-50`。
- 断言一律从真值文件读（`N_PEOPLE`/`DAY`），**禁写死快照数字**——数据扩编后测试必须仍绿。

## 四 本次整理修了什么（两族假红，均可复现）
1. **断言写快照**：`test_cli.py` 写死 12661/685/12611 → 改为从 `people.json`/`time.json` 读真值。修后 CLI 冒烟 48/0。
2. **Windows 子进程编码**：`test_behavior.py` 的 5 处 `subprocess.run` 默认 GBK 输出中文，测试用 utf-8 解码 → 乱码 + `print|diff` 自比对失败。加 `env` 设 `PYTHONIOENCODING=utf-8`。修后行为派生 33/0。
- 结果：`run_all.py` **11 层全 PASS**（选代21.6s），`selftest` 38/38。
- 搬家验证：modules 从 `D:\FluxGroup\silicon-earth\modules` 移到 `engine\SiliconEarth\modules` 后，`src/paths.py` 的 `ROOT=上两级` 解析仍正确，跨模块输入（`m-w2-clock`/`m-w1-regions`）没断——已实测。

## 五 数据与契约（别踩）
| 文件 | 进 git | 性质 |
|---|---|---|
| `data/regions/R01..R09.json` | 是 | 源（分区户籍） |
| `data/seed.json` / `data/people.seed27.json` / `data/origin-map.json` | 是 | 源（禁派生回写） |
| `data/people.json` / `memory.json` / `bonds.json` | 否 | 派生（`cli.py derive/bonds/merge` 重建） |
- 铁律：不手写派生；种子不回写；玩家不是居民（动作记 `by:"player"`）；一人一件未了的事。

## 六 待办
- `subsidiaries/cph4/docs/AUTO-DRIVE.md` 挂起项：AD-010（势力账本 v0.2）、AD-011（协议分裂防身份断层）、AD-012（势力叙事节点居民）。
- engine 侧 `time.json` 加 seed/hash 指纹为提案（`DESIGN/PROPOSAL-engine-fingerprint-v1.md`），待 m-w2-clock owner 采纳。
- LLM 只做「点开一个人，他说一句」；规则版先行，别上万人上模型。
