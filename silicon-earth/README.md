# silicon-earth — 硅基世界（3D 主线）

> 归属：LINES-v1 **L1-world**。CEO 2026-12-08 令：切 3D 管线，使用 **URP** + 团结最新引擎。

## 先读

| 想知道 | 看这里 |
|---|---|
| 从哪开始 | `START-HERE.md` |
| 产品与硬边界 | `CHARTER.md` |
| 现在做到哪 | `STATUS.md`、`REVIEW-*.md`（每小时体检） |
| 路线 | `ROADMAP.md`、`BACKLOG.md`、`PLAN.json` |
| 模块（一模块一目录一 owner） | `MODULES.md` + `modules/<id>/module.json` |
| 引擎工程 | `engine/`（团结 2022.3.62t19，URP 14.2.0-t1） |

## 目录分工

- `engine/` — 团结工程本体（Assets / ProjectSettings / Packages）。**引擎工具态不进 git**：
  `engine/.codely-cli/`（UnityInsight 索引 + TJGenerators 扩展）已在 `.gitignore` 屏蔽。
- `modules/` — 世界模块，写者与路径写在各自 `module.json` 的 `writes`。
- `ugc/` — **引擎侧** UGC 管线（schema / cli / gen / contracts / 资产注册表）。
  内容侧的 UGC 在 `world/ugc/`，两边不是副本关系，别合并。
- `tools/` — 模块校验与交付脚本（`deliver.py` / `validate`）。

## 交付判据

`python tools/deliver.py <任务号> <agent>` 退出码 0；贴输出不算。
合并进 main 只由总控，一任务一分支，`--no-ff`。
