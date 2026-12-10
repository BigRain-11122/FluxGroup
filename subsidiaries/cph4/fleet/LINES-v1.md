# 条线册 v1（人读版）

> 机读正身 = `LINES-v1.json`；机检 = `python subsidiaries/cph4/tools/fleet/lines_check.py`
> 目的：**一个路径只属于一条线，一条线只有一个写者**——从结构上不冲突，不靠记性。

---

## 一、七条铁律

| # | 规则 |
|---|---|
| R1 | 一个路径只属于一条线；嵌套必须用 `exclude` 显式挖掉，不许靠"最深前缀"猜 |
| R2 | 一条线同一时刻只有一个写者（人/机器/循环），其余只读 |
| R3 | 一个仓库只有一个推送者；其他克隆只读，要改先提卡给该线 owner |
| R4 | 每个常驻循环必须登记，且只准写自己线的路径 |
| R5 | 顶层新增目录/文件必须先登记，否则 pre-commit 告警 |
| R6 | 冲突时后到者停手，由该线 owner 裁决，不许两边各改各的 |
| R7 | 跨线依赖只读引用；要改对方数据走契约，不直接改 |

---

## 二、十一条线

| 线 | 名称 | 路径 | 写者 | 产出 | 状态 |
|---|---|---|---|---|---|
| L1 | 硅基未来世界 | `silicon-earth/` | 表现席 / 世界席 / 人席 | 团结工程 + tile + 世界内核 | 在飞 |
| L2 | 居民域（人口） | `silicon-earth/life/` | 人席 | genes / census / 年轮 | **P0 分叉** |
| L3 | 商业化域 | `subsidiaries/domain/` | 生意席 | 归属感经济 / 定价 | 循环已停 |
| L4 | BigStream 内容 | `subsidiaries/cph4/fleet/` 下 10 个内容目录 | 内容席 | 成片 / 短视频 / 账号 | 存量 |
| L5 | BigMoney 量化 | `subsidiaries/quant/` | 量化席 | 回测 / 策略 | 存量 |
| L6 | BigGame 游戏 | `subsidiaries/gaming/` | 游戏席 | 可玩包 | 存量，**伪远程** |
| L7 | 算力与模型 | `subsidiaries/compute/` | 算力席 | 本地模型 / 批处理 | 存量 |
| L8 | 中枢（含机队） | `subsidiaries/cph4/`（挖掉 L4 十个目录）、`subsidiaries/cph4/docs/`、`subsidiaries/cph4/docs/AI-KB/`、`fleet-inbox/` | 总控 | 调度 / 记忆 / 审计 / 法务 | 在跑 |
| L9 | 工具 | `subsidiaries/cph4/tools/` | 总控 | 共享脚本 + 门禁 | 在跑 |
| L10 | 仓内本地 | `subsidiaries/media/` `_attic/` `_data/` `build/` | 总控 | 媒体 / 归档 / 缓存 | 不进 git |
| L11 | 集团根与仓规则 | 根文件 + `.codely-cli/` | 总控 | NOW/AI/CODELY/REPO-MAP/hooks | 在跑 |

**嵌套说明**：`subsidiaries/cph4/` 是中枢的，但其中 10 个内容目录属于 L4——用 `exclude` 显式挖掉。机检会把"同一路径被两条线认领"判错。

---

## 三、已经发生过的冲突与对应规则

| 冲突 | 规则 | 现状 |
|---|---|---|
| BigLife 两侧同时推，历史分叉（领先 1277 / 落后 27,955） | R3 | **未决**，冻结一侧后按人判规则并增量 |
| 多窗口直推 main，反复非快进 | R3 | 推前必 `fetch` + `rebase`；推送者=主仓工作副本 |
| 33 个嵌套仓主仓看不见 | R3 | 已出册 `NESTED-REPOS-v1.md` |
| 顶层无主目录（build/data/state/research/_archive） | R5 | 已归位；`build/` 登记为本地工具区 |
| 循环写别人线 | R4 | 已登记 6 个；未登记即违规 |

---

## 四、怎么用

```bash
python subsidiaries/cph4/tools/fleet/lines_check.py     # 每日一次 / 合并前一次
```

- 退出 0：结构自洽
- 退出 1：有告警（当前 2 条：BigLife 分叉、GimmeAll 伪远程，都是真实未决问题）
- 退出 2：**路径重叠或顶层无主，必须当场修**

新开一条线 = 在 `LINES-v1.json` 加一条 + 跑机检过 + 在 `subsidiaries/cph4/docs/orders.md` 记一行。不许"先干起来再说"。
