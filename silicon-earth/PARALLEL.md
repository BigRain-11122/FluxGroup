# 并行开发协议 v2（一模块一 owner）

> v1 把 4-5 个模块捆成"分区"共用一个 owner，那等于一个人干四五件活，不是并行。
> v2 回到最朴素的单位：**一个模块，一个 owner，一个写集。**

依据：`CHARTER.md` §五、`PLAN.json`、`DECISIONS.md` D3/D7/D11。
机检：`python tools/plan_check.py`、`python tools/world_ops.py validate`。

---

## 一、为什么模块可以并行

仓库已经强制一条规则：**同一个路径只能有一个写者**（`validate` 会查）。
实测 21 个模块的写集**零冲突**——也就是说，两个模块不可能同时改同一个文件。

所以不需要再人为分组：**模块本身就是天然的并行单位。**

真正需要串行的不是"模块"，而是**一个动作**：推进世界（`engine.py` / `settle.py` / `derive.py`）。

---

## 二、三种活，三种纪律

| 你手上的活 | 纪律 | 为什么 |
|---|---|---|
| 写自己模块（代码/数据/文档） | **可并行**，只要在 `writes` 内 | 写集不相交 |
| 推进世界（跑 engine/settle/derive） | **单机单会话串行** | 两个写者会写重同一天、撞事件号 |
| 合并进 main | **串行**，只由总控 `--no-ff` | 合并后要在 main 上重跑三条机检 |

---

## 三、三条硬约束（机检会拦）

1. **同时在飞 ≤ 4 个模块。** 超过 4 个，验收和合并就排队，等于假并行。
2. **同一台机器同一时刻只开工一个模块。** 一台机器开两个 = 抢 CPU/显存/锁。
3. **机器不在线，模块不能进在飞。** 只能 `queued` 或 `blocked`，并写清原因。

---

## 四、开工四步

```bash
cd D:\FluxGroup\silicon-earth
python tools/ready.py                                   # 1 环境/契约/数据就绪
python tools/plan_check.py                              # 2 我的模块没跟别人撞、在飞没超
python tools/world_ops.py claim <Txx> agent-<你的名字>    # 3 领活（2 小时租约）
python tools/agent_ops.py status agent-<你的名字>         # 4 我该读什么、只许写哪里
```

不领活不开工；领了不提交会挡住下一个人。

---

## 五、岗位表（正身 = `PLAN.json`）

| 机器 | 负责人 | 在飞（第 1 件） | 排队 |
|---|---|---|---|
| **传家宝** | 表现席 | `m-a1-tile` 第一块 12m tile | → `m-a2-bake` → `m-a3-scene` → `m-v3-interact` |
| **公司生产力机** | 世界席 | `m-w2-clock` 保持绿 + 八拍一日 | → `m-w3-settle` → `m-w1-regions` → `m-w4-history` |
| **公司生产力机** | 人席 | 排队等世界席腾机 | → `m-p1-resident`（接 BigLife census） |
| **MacBook** | 平台席 / 总控 | `m-f4-qa` 负控自测 | → `m-f1-contracts` → `m-f5-onboard` → `m-f2-service` |
| **小钢炮** | 生意席 | `m-b4-billing` 收费分界 | → `m-b1-output` → `m-b3-archive` |
| **算力大脑** | 长线席 | **挂起**（未入网） | `m-r1-intake`、`m-r2-translate` |

关键路径只有一条：**`m-a1-tile` → `m-a2-bake` → `m-a3-scene`**。这条链上任何人卡住，P4 就停。

---

## 六、依赖怎么处理

- `depends_on` 写在 `PLAN.json`，机检查环、查是否存在。
- 依赖没完成时，模块只能 `queued`，不许进 `in_flight`。
- 等依赖时**不要空等**：用假数据在自己目录里把接口跑通，接口按契约写死。

---

## 七、冲突处理

| 情况 | 处置 |
|---|---|
| 两人改同一文件 | 理论上不可能（写集互斥）；真发生则后合并者 `git revert` 自己那次 |
| 契约不够用 | 提给总控，**不许自己扩字段** |
| 依赖模块没就绪 | 见上一节，用假数据推进 |
| verify 与验收标准打架 | 停手找总控，**不许为变绿改标准** |
| 分支分叉 | 不 rebase 别人已推的历史，由总控合并 |
| 长跑任务 | 在副本里跑，产物搬回自己 `writes` 内 |

---

## 八、契约冻结窗口

`CONTRACTS/` 一改，所有模块的假设都可能失效：

1. 只有总控改，改则 `version` +1。
2. 改完在 `REPORTS/` 留 `CONTRACT-CHANGE-<日期>.md`：改了什么、谁受影响、要重跑什么。
3. 接收方重跑 `ready.py` + `validate` 才能继续。
4. 窗口期内别人暂停提新代码，正在跑的不打断。

---

## 九、交班与交付

```bash
python tools/deliver.py <Txx> agent-<名字>
python tools/agent_ops.py handoff <Txx> agent-<名字> "做到哪、卡在哪、下一步"
```

贴输出不算交付，退出码 0 才算。交付后必须提交。

---

## 十、反模式

开两个会话写世界 · 一台机器同时开两个模块 · 在飞超过 4 个 · 不领活开工 ·
用 release 冒充交付 · 手写派生数据 · 贴输出代替退出码 · 为变绿改验收 · 自己扩契约。

---

## 十一、每次合并前跑

```bash
python tools/plan_check.py            # 在飞数/同机并行/写集相交/依赖环
python tools/world_ops.py validate    # 契约/外键/事件流
python tools/ready.py                 # 9 项环境
```

三条全绿才允许合并；合并后在 main 上再跑一遍。
