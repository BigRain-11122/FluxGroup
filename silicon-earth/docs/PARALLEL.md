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

真正需要串行的不是"模块"，而是**一个动作**：推进世界（`engine.py` / `settle.py` / 居民 CLI `derive`）。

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

## 五、机器和任务的来源

PLAN.json 维护模块负责人、机器和依赖。TASKS.json 维护已登记任务与租约。产品关键路径见 ROADMAP，当前是区域视图接入团结、订单结算、共居、作品采用。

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
python tools/ready.py                 # 环境与分工检查
python tools/lanes.py --check         # 车道撞车/信息新鲜度（两车道同改一文件就不许合）
```

四条全绿才允许合并；合并后在 main 上再跑一遍。

---

## 十二、车道（2026-12-04 立）：各司其职、信息一屏

**一个模块只属于一条车道**，车道写在 `PLAN.json` 的 `lane` 字段；跨车道要东西走文件契约，
或者把活交给那条车道的 owner——**不许两头都写**。

| 车道 | 名称 | 模块 | 跨车道的交接物 |
|---|---|---|---|
| A | 世界构建 | m-w1-regions / m-w2-clock / m-w3-settle / m-w4-history / m-p1-resident / m-v3-interact / m-b1-output / m-r2-translate | `world.schema.json`、`snapshot.schema.json` |
| B | UGC | m-a1-tile / m-r1-intake（+ `silicon-earth/world/ugc/**` 镜像） | `ugc-package.schema.json`、块契约 |
| C | 商业化 | m-b4-billing / m-b3-archive（+ `CONTRACTS/order.schema.json`） | `order.schema.json`（账本，不写事件流） |
| D | 表现引擎 | m-a2-bake / m-a3-scene / m-a4-engine | 只读快照（`m-f2-service` 导出） |
| E | 平台 | m-f1-contracts / m-f2-service / m-f4-qa / m-f5-onboard | 契约与门禁脚本 |

**分支命名**：`feat/<车道小写>-<主题>`（如 `feat/c-order-entry`）。看板按名字归车道；
看不出名字时按改动路径反推（80% 落在同一车道模块的 writes 内才算）。

**信息同步（快 + 准）**：

```bash
python tools/lanes.py          # 一屏：车道/在飞分支/撞车/告警，并刷新 REPORTS/LANES.{md,json}
python tools/lanes.py --check  # 只取 rc：0 干净 / 1 有告警 / 2 有撞车
```

- 机器读 `REPORTS/LANES.json`（含 `generated_at` 与 `head` sha），人读 `REPORTS/LANES.md`。
- **超过 120 分钟没刷新 = 旧信息**；supervisor 每轮（约 10 分钟）自动刷一次，`wave_integrate` 合并前后各刷一次。
- **撞车的定义只有一个**：两条 24 小时内有提交的分支改同一个文件 → `rc=2`，`wave_integrate` 会拒绝合入，
  先收口再排队。两条都超过 24 小时没动的，降级为告警（陈旧待收口），否则历史遗留分支会让看板永远红。


## 新机器与 AI 接手顺序

1. 总控从 ROADMAP 选一个可独立验收的交付，在任务板登记模块、任务、分支基线和前置依赖。PLAN 记录当前机器与 owner。正在进行的 owner 先交班再转交。
2. 每个工作者使用自己的分支与工作区。先读 START-HERE、module.json 和对应契约，运行就绪检查。以合成样本或隔离副本做写入测试。跨机器传递基准提交、接口版本和可复现命令，运行时目录、许可证与本机缓存由各机器本地准备。
3. 修改限于模块 writes。跨模块通过版本化契约和样本协作，接口变更由总控协调生产端与消费端。多人可并行开发，正式世界运行时由现行单写者串行结算。
4. 交付记录模块、分支或提交、改动路径、输入输出版本、验收命令及结果、剩余阻塞。总控按依赖顺序合并并复跑整体校验。
5. UGC 底座由专用机器承担，世界侧在交接时对齐作品标识、版本、采用事件与测试样本。团结场景端可先使用平台模块导出的区域视图进行独立联调。

## 架构调整的判据

保留 FluxGroup 单仓与硅基模块目录。按独立职责、独占写入、可版本化接口和独立验收判断是否拆模块。代码目录够用时，在原模块内实现。出现需要独立部署、独立授权或持续交付冲突的证据，再评估拆仓，并记录迁移与回滚。跨模块契约先确认生产者、消费者、兼容范围和失败行为，再并行发任务。

模块地图由 module.json 生成，PLAN.json 负责机器与依赖，TASKS.json 负责当前任务。进场的 ready.py 会检查分工。合并前用 plan_check 和 world_ops validate 验证计划与写集，并执行相关接口验收。正式世界状态由指定 writer 串行结算。
---

## 十三、模块内切片（2026-12-09 立）：多机并行同一模块

v2 的「一模块一 owner」把一台机器钉死在一个模块上，模块少的线吃不饱。
v3 增加一层：**模块内切片（slice）**——一个模块切成互不相交的写片，一片一个 owner。

- 切片定义写在 `modules/<id>/module.json` 的 `slices`（`id` / `name` / `paths`）。
- 有切片的模块：`slices` 的并集必须**恰好等于** `writes`；没切片 = 整模块独占。
- 领活时在任务里写 `"slice": "<片名>"`：同模块不同切片 → 放行；同切片或任一方没写 → 独占。
- 机检：`python tools/slices.py --check`（片间重叠 / 越界 / 漏覆盖 = rc 2），负控 `--selftest`。
- 一屏：`python tools/slices.py`（模块 → 切片 → 当前持有人）。

完整规划（机器分工、物理限制、合并门）见 **`CONCURRENCY.md`**。
