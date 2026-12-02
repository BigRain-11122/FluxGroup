# 硅基未来世界 · 域划分（2026-12-02）

> 为什么有这个文件：`life/` 与 `domain/` 曾被当成"待砍的子公司"，实际它们是硅基世界的**上游生产域**，不是独立业务。
> 本件定义「谁生产、谁消费、数据怎么流」，避免出现两套居民、两套商业化。

---

## 一、一句话

**硅基世界 = 一个世界，两个域：居民域（人从哪来）+ 商业化域（钱从哪来）。**

---

## 二、域表

| 域 | 生产（谁造） | 消费（谁用） | 落点模块 | 现状 |
|---|---|---|---|---|
| **居民域** | `life/BigLife`（独立仓·OSLoop 常开） | `silicon-earth/modules/m-p1-resident` | `m-p1-resident` | 生产在跑；衔接未接 |
| **商业化域** | `domain/BigDomain`（独立仓·OSLoop 已停） | 待接线 | `m-b4-billing`（空）+ `m-b1-output`（空） | 蓝图完成；无产物 |

---

## 三、居民域分工（关键，别再造第二套）

| 层 | 谁负责 | 产出 | 判据 |
|---|---|---|---|
| **人口层**（人从哪来） | `life/BigLife` | `genes/` 基因库 → `census/` 户籍（万人体量） | 户籍总数、年轮迭代记录 |
| **个体层**（人怎么活） | `m-p1-resident` | 规则决策、记忆链、关系、发言 | 单测 28 项全绿、`--day` 可推演 |
| **表现层**（人怎么被看见） | 待建 `m-a1/a2/a3` | 2D 体素块与场景 | 第一块 12m tile 出图 |

**数据流（单向，不许回写）**：

```
life/BigLife/genes ──生成──> census/ 户籍
                                  │
                                  └──导出──> silicon-earth/modules/m-p1-resident/data/
```

- 出生、改名、亲属关系一律以 `census` 为准；`m-p1-resident` 只读，不改户籍。
- 目前 `m-p1-resident` 用的是自带 `data/people.seed27.json`（27 位创始居民），**尚未接 `census`**——这是下一步要接的线，不是要重写的模块。

---

## 四、商业化域分工

| 层 | 内容 | 出处 | 状态 |
|---|---|---|---|
| 定位 | 归属感经济：卖"归属"不卖"地"；认同才付费 | `domain/BigDomain/BLUEPRINT.md` | 已定稿（2026-09-28 CEO 令） |
| 结构 | 七大智能体（聊天挖掘/策略生成/游戏共创/事件生长…） | 同上 §三 | 蓝图，未实现 |
| 计费落点 | 定价与结算 | `silicon-earth/modules/m-b4-billing` | 空模块 |
| 内容产出落点 | 内容与分发 | `silicon-earth/modules/m-b1-output` | 空模块 |

- 商业化**不新增模块**，直接填 `m-b1-output` 与 `m-b4-billing` 两个空位。
- 三条红线沿用 BigDomain 正典：禁炒地、禁包装溢价叙事、共治权永不出售。

---

## 五、物理位置为什么不搬

`life/` 与 `domain/` 保持现有路径不动，原因只有一条：

> **BigLife-OSLoop 计划任务指向 `D:\FluxGroup\life\BigLife\Tools\iteration_loop.ps1`，正在运行。搬路径 = 断生产。**

因此本轮只做"归属登记"（本文件 + `ORG-V3`），不做物理搬迁。将来若要合并进 `silicon-earth/`，前置条件是：

1. 停 `BigLife-OSLoop` 与 `BigLife-PoolGenLoop` 两个任务；
2. 用 `git subtree` 或保留独立仓 + 软链的方式合并，不丢提交史；
3. 搬迁后立刻改计划任务路径，并跑一轮验证产出恢复正常。

---

## 六、给任何 AI 的判定口径

1. 看到 `life/BigLife` 不要当"废弃子公司"，它是**居民域的生产端**。
2. 看到 `domain/BigDomain` 不要当"空壳概念"，它是**商业化域的唯一正典**。
3. 要加"人"相关能力，先问「这是人口层（BigLife）还是个体层（m-p1-resident）」。
4. 要加"钱"相关能力，先问「填的是 m-b1-output 还是 m-b4-billing」。
