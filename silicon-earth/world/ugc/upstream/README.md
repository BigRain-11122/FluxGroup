# ugc/upstream · 上游分支的"不落产线的那部分"（参考件，不作正典）

> 归属：小钢炮（BIGMONEY）UGC 线。集成席只做「拉取 → 校验 → 归档」，不改内容。
> 本目录只放**不进入产线**的上游材料：世界层文档、调研笔记、地块公开数据样本。
> 真正要用的产线件（规则引擎/工具/测试/资产/契约）不在这里，它们覆盖在 `silicon-earth/world/ugc/` 本体（见 `../INTAKE.md`）。

## 一 三个上游分支（2026-12-04 拉取时的 HEAD）

| 分支 | HEAD | 日期 | 关系 | 处置 |
|---|---|---|---|---|
| `codex/ugc-import` | `6265dc18a` | 12-04 12:46 | **最新超集**（含 v2 全部 + 16 套件 8 通道渲染） | 主体 → 覆盖 `silicon-earth/world/ugc/` |
| `codex/ugc-import-v2` | `6c8aa424e` | 12-03 20:33 | `ugc-import` 的祖先（块契约 M53 / 13 层 / 单位表） | 已被上者包含，不再单独拉 |
| `codex/ugc-a1-hd` | `12132c84f` | 12-03 17:06 | 4K 档载荷（12m / 96px/m / PPU192，tile 1152px、atlas 3456px） | → `modules/m-a1-tile/data/voxel/tile12m-hd/`（19 件） |

分支树根与本仓不同（上游是 `world/`、`world-public/`、`research/` 三个顶层目录），所以**不做 git merge**，
只按路径覆盖落库；本地用同名分支跟踪远端（`git branch --track codex/ugc-import origin/codex/ugc-import`），
同步时以分支为准，用 `../INTAKE.md` §三 的配方。

## 二 本目录内容

| 目录/文件 | 来源 | 是什么 | 为什么放这 |
|---|---|---|---|
| `BRANCH-README.md` | 分支根 `README.md` | 上游自己写的世界建造说明 | 他们的导航，不是我们的；留档备查 |
| `world-subsidiaries/cph4/docs/`（6 篇） | `world/*.md` | 北极星、世界模型、宏大架构 v2、UGC 世界建造计划、2D 转型、参考研究、正典更新顺序 | 世界层文档与我们 `DESIGN/` 是两套正典，**不并入**，只作对照 |
| `research-silicon-city/`（20 篇） | `research/silicon-city/` | 体素美术管线、Tuanjie 锁定视角、VFX 规格、各席技能快照 | 调研参考（其中部分技能与我们 `subsidiaries/cph4/skills/` 同源） |
| `world-public/city-plots.json` | `world-public/` | 地块公开数据样本（他们的城区划分） | 我们的九区在 `m-w1-regions`，这个只作格式样本 |

## 三 读这些东西的规矩

1. **不作正典**：与 `DESIGN/`、`CONTRACTS/`、`modules/*/SPEC.md` 冲突时，一律以本仓正典为准（见 `INTAKE.md` §二 的采纳/不采纳判断）。
2. **不从这里 import**：工具、测试、资产一律用 `silicon-earth/world/ugc/` 本体里的那份；本目录只读。
3. **不批量拷进产线**：需要某一篇时，由该线 owner 摘取并写明来源，不要整目录搬。
