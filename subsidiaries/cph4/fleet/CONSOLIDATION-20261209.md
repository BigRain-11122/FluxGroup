# 整理收口 2026-12-09（第二轮）

> 一条原则：**同一份内容只留一处**；删前有快照，删后能复算。

## 一、UGC 三处 → 一处

| 位置 | 文件数 | 处置 |
|---|---|---|
| `silicon-earth/ugc`（正身） | 979 | 保留；吸收 engine 副本的 33 件更新版本 |
| `silicon-earth/engine/SiliconEarth/ugc` | 972 | **删除**（33 件全为旧，0 件独有内容） |
| `silicon-earth/world/ugc` | 1460 | 保留（内容侧，与 UGC 管线是分工不是副本） |

判据与证据：

- 逐文件 SHA256 对比：972 个同名文件里 33 个内容不同，**全部是 engine 那份更新**（mtime 与内容一致指向 engine 为活跃副本）。
- 外层独有 7 件（`NIGHT-SHIFT-20261209.md`、`UGC-TOOL-REBUILD.md` 与 5 张 relight/street PNG），已保留。
- 全仓 `rg "engine/SiliconEarth/ugc"` = **0 处引用**。
- 删前快照：`D:\FluxGroup-store\backups\ugc-engine-copy-20261209`。
- 合并后复算：两份差异 = **0**。

## 二、残壳清理

| 项 | 处置 |
|---|---|
| `subsidiaries/cph4/`（嵌套副本，仅 `.codely-cli` + `CODELY.md`，0 跟踪文件） | 移到 `_attic/trash/20261209-cph4-nested` |

## 三、本轮不动、但记录在案的

| 项 | 为什么不动 |
|---|---|
| `.git` 8.44GB | 瘦身要重写历史（不可逆），等 CEO 拍板 |
| 13 个 stash | 其中 `audit-pre-filter-20261209` 是事故快照，删了不可回；等拍板 |
| 子仓 1 错 4 警（GimmeAll 伪远程等） | 属各子仓 owner 的推送权，不代推 |
| `subsidiaries/cph4/` 根散落 .md | 只告警；移动会打断既有引用，先靠 README 登记 |
| `subsidiaries/domain/BigDomain` `subsidiaries/compute/BigCompute` | 存量仓，只登记不派活 |

## 四、复算命令

```bash
python subsidiaries/cph4/tools/fleet/lines_check.py            # 条线 11 / 顶层 28 → 通过
python subsidiaries/cph4/tools/fleet/subsidiary_dirs.py --check # 子公司槽位 → 通过
git ls-files silicon-earth/engine/SiliconEarth/ugc | wc -l   # 0
```
