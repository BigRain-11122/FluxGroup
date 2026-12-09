# 居民域合并归档 · 2026-12-02

> 本目录是**历史件**，不是可运行模块。不要把它加回 `tools/world_ops.py` 的 `MODULES`——
> `scaffold` 会把它们重新生成成空壳，等于把已合并的东西又拆开。

## 一 做了什么

把散在五个模块 + `tools/` 十个一次性脚本里的居民相关资产，合并成一个模块：

```
modules/m-p1-resident/     ← 居民智能体（唯一入口 cli.py）
```

合并前：`m-p1-census`（户籍）+ `m-p2-memory`（记忆）+ `m-p3-bonds` / `m-p4-behavior` /
`m-b2-citizen`（三个空位，只有 module.json 和 MODULE.md）。

合并后，空位里承诺的能力这样落地：

| 旧空位 | 现在的实现 | 位置 |
|---|---|---|
| `m-p3-bonds` 关系与相助 | 从事件流派生 help/teach/breach | `src/bonds.py` → `data/bonds.json` |
| `m-p4-behavior` 需求与行为 | 确定性规则推演「今天最该做什么」 | `src/agent.py` → `cli.py next <P>` |
| `m-b2-citizen` 身份与入籍 | 未实现；三档身份属业务设计，写入 `MODULE.md` 的「下一步」 | — |

## 二 文件映射

| 旧路径 | 新路径 |
|---|---|
| `modules/m-p1-census/data/regions/R01..R09.json` | `modules/m-p1-resident/data/regions/` |
| `modules/m-p1-census/data/people.seed27.json` | `modules/m-p1-resident/data/people.seed27.json` |
| `modules/m-p1-census/data/origin-map.json` | `modules/m-p1-resident/data/origin-map.json` |
| `modules/m-p1-census/data/people.json`（生成物） | `modules/m-p1-resident/data/people.json` |
| `modules/m-p2-memory/data/seed.json` | `modules/m-p1-resident/data/seed.json` |
| `modules/m-p2-memory/data/memory.json`（派生） | `modules/m-p1-resident/data/memory.json` |
| `modules/m-p2-memory/derive.py` | `modules/m-p1-resident/src/memory.py`（入口 `cli.py derive`） |
| `tools/census_merge.py` | `cli.py merge` |
| `tools/split_census.py` | `cli.py split` |
| `tools/import_census.py` | `cli.py import` |
| `tools/gen_residents.py` | `cli.py gen` |
| `tools/gen_wave2.py` | `cli.py wave2` |
| `tools/gen_silicon_life.py` | `cli.py life` |
| `tools/assign_powers.py` | `cli.py powers` |
| `tools/check_coverage.py` | `cli.py coverage` |
| `tools/grow_coverage.py` | `cli.py grow` |
| `tools/migrate_v01_to_v02.py` | 无替代（v0.1→v0.2 一次性迁移，已完成） |

本归档目录里保留的是旧模块的 `module.json` / `MODULE.md` / `derive.py`，以及十个旧脚本原件，
供查证与回滚；`memory.json` 是派生文件，未归档（可由事件流重建，且与新版逐条相同）。

## 三 怎么回滚（只读参考，别直接覆盖）

完整快照在提交 `532a4f30f`（"restore(silicon-earth)"）里，合并前的状态也在
`855bd44bc` 这一笔本地提交里。回滚某一件：

```bash
# 看旧文件
git show 855bd44bc:silicon-earth/modules/m-p2-memory/derive.py

# 恢复到工作区（会覆盖同名文件，先确认）
git checkout 855bd44bc -- silicon-earth/modules/m-p2-memory
```

整仓回滚（慎用，会丢合并后的改动）：

```bash
git checkout 855bd44bc -- silicon-earth
```

## 四 事故记录（同日）

2026-12-02 10:56:34，另一个进程对本仓执行了 `git reset` 到 `origin/main`，
而 `silicon-earth/modules` 当时只在本地提交 `855bd44bc` 里、不在 origin 上，
于是工作区被整树抹掉。已从 `855bd44bc` 全量恢复并以 `532a4f30f` 提交固化。
本归档的移动都发生在此次恢复之后。

教训（已写入交接）：**只在索引里不算保存，要落到提交**；跨会话共享工作树时，
`git reset --hard` 会带走别人未提交的活。
