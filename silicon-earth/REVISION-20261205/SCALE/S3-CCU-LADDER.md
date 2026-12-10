# S3 · CCU 规模阶梯路线（D26 S0–S5）

> 席位：S3 规模路线席（job 23，`silicon-earth/docs/STATUS.md`「新北极星」表）。
> 授权：**只调研 + 写本报告**。未改任何代码、契约、裁决、`STATUS.md`；未跑压测；未调用付费资源。
> 依据：`silicon-earth/docs/DECISIONS.md` D26 §4–§6、`WORLD-CLASS-BARS-v1.md` §0/§1/§5/§8/§9、`STATUS.md`、`silicon-earth/world/ugc/REVISION-20261205/W2-ADOPTION-CHAIN.md`、`W7-QA-PERF.md`、`ROADMAP-7X24.md`。
> 生成：2026-12-06（Asia/Shanghai）。公开基准复核日：2026-12-06（第三方页面自报更新日期见 §3.1）。

---

## 0 证据口径（先读，否则会误读全表）

### 0.1 数字标签（强制）

| 标签 | 定义 | 允许写法 |
|---|---|---|
| 【实测】 | ①本席 2026-12-06 在本机用命令直接读出的值；或 ②W2/W7/STATUS 已落盘的机器输出（注明"引自×报告，本席未复跑"） | 可写"实测"；引自报告必须带出处 |
| 【公开基准】 | 第三方公开文档 / benchmark / 报价，本席**未独立复算** | 只能写"公开基准"，**不得**写成实测 |
| 【内部估算】 | 由上述两类按公式推导的规划值；**含 D26 / WORLD-CLASS-BARS 的裁决门目标**（它们是必须达到的门，不是已达成的结果） | 只能写"内部估算 / 门目标"，**不得**写成实测 |
| `NOT ASSESSED` | 没有任何测量存在 | 不得填数字、不得写"约" |

**硬规则**：本席未执行一次 CCU、网络、成本压测。下表每一级「当前实测」列一律 `NOT ASSESSED`（S0 的三个本地文件字节数除外，那是本席实测）。任何把本报告的规划值读成"已达标"的用法都是假绿。

### 0.2 分母与术语

- **CCU**：同时在线玩家数（D26 §4 口径）。【公开基准】峰值/均值比常见 2×–5×；固定按峰值供给与按均值供给的算力成本可差 5×（Gameye / KinematicSoup）。
- **p95 延迟**：D26 §5 定的是**端到端命令回执 p95 ≤120 ms**，区域化口径另定；硅基世界是"持久化模拟 + 异步互见"，不是帧同步射击，故该值不按 60 Hz 对枪口径解释。【内部估算·D26 裁决值】
- **事件吞吐**：权威 writer 每秒落定（committed）的带 ID 事件数；不含客户端输入重试。
- **快照大小**：全量 = 单分片完整可恢复状态字节数；增量 = 单次下发 delta 字节数。
- **实例数**：权威 writer 容器数，**不含**只读副本、网关、数据库、监控。
- **服务器成本区间**：月 USD，含 compute + 出口带宽 + 状态存储/备份；**不含**人力（人力单列，见 §3.3）。
- **世界规模基线**：`WORLD-CLASS-BARS-v1.md` §1 的 12,661 人 / 9 区是**门槛目标口径**【内部估算】，不是在线实测人口。

### 0.3 本席实测的三个地基数字（唯一可作为数值锚点的实测）

| 量 | 值 | 出处 |
|---|---|---|
| day573 事件流 | **573 行 / 204,557 B / 357 B·条⁻¹** | 【实测】本席 2026-12-06 `Get-Content … | Measure-Object -Line` + `Get-Item.Length` |
| day573 九区结算态 | **1,272 B** | 【实测】本席同上（`m-w3-settle/data/state.json`） |
| 本机权威数据目录合计 | **206,096 B**（events 204,557 + time 46 + state 1,272 + baseline 221） | 【实测】同上，四项相加 |
| 30 天回放逐字节一致 | PASS | 【实测，引自 W2 §3.3，本席未复跑】`sha256a=sha256b=437154ec…` |

> 这三个数是**本地离线切片**，不能外推成在线快照大小；§2 里的 8–20 MB/分片全部是【内部估算】。

### 0.4 当前状态：所有规模门未开

| 事实 | 状态 | 出处 |
|---|---|---|
| T 门 | **BLOCK**（无引擎编译 / 实机截图） | 【实测，引自 STATUS.md 与 W7 §五】 |
| A1–A10 | **7 MISSING / 3 NOT_ASSESSED**，0 PASS | 【实测，引自 W7 §四】 |
| `build/win64/FluxStreet.exe`、`receipts/accept-first-street.json` | 不存在 | 【实测，引自 W2 §1 / W7 §四】 |
| day685 / people / memory / bonds | 缺失，不得冒充 | 【实测，引自 STATUS.md L2 / D25】 |
| 性能（帧时间 / 显存） | **NOT ASSESSED** | 【实测，引自 W7 §五】 |
| netcode / 后端 / 分片 / 运维 | 无 | 【文档事实，D26 §前言】 |

**结论：S0 未过，S1–S5 全部 `NOT ASSESSED`。** 本报告是路线规格，不是验收报告。

---

## 1 阶梯总表

| 级 | CCU | D26 门（原文要点） | 当前 | 本席判定 | 服务器成本量级（月，USD） |
|---|---:|---|---|---|---|
| S0 | 单机 | A1–A10 全绿 + T 门可构建 + DIRECTOR-REVIEW PASS | **BLOCK** | 停线，不得开 S1 | $0【内部估算·无后端】 |
| S1 | 100 | 10 min 稳定、命令幂等、断线重连、快照签名 | `NOT ASSESSED` | 门未开 | $0–$300【内部估算】 |
| S2 | 1,000 | 分片单写者、跨片事件 p95 数据、零重复结算 | `NOT ASSESSED` | 门未开 | $250（托管【公开基准】）/ $1.4k–5.6k【内部估算】 |
| S3 | 10,000 | 自动扩缩容、容量闸、反作弊与审计、成本/玩家月可测 | `NOT ASSESSED` | 门未开 | $12k–43k infra【内部估算】 |
| S4 | 100,000 | 全球部署、区域故障隔离、99.9% 可用性实测 | `NOT ASSESSED` | 门未开 | $100k–400k【内部估算】 |
| S5 | 500,000 | 头部榜单级并发与社区运营能力 | `NOT ASSESSED` | 门未开 | $300k–1.5M【内部估算】 |

> 全部成本为**量级区间**，由 §3.3 的公开单价推导；不是报价，不是账单。

---

## 2 逐级规格卡

### S0 · 单机可玩（0 CCU）

**前置门**：D26 §4 S0；WORLD-CLASS-BARS §0（真数/可复算/可生长/可参与/模块化）；G0 判据可信（`judge pinOk=true`、变异测试必被拦）；D22 M1 验证切片 P0–P5 + A1–A10 不作废。

**架构要求**：
- 本地确定性世界核，单写者串行；一个动作在事件流 / 记忆 / 区域数值三处留痕【内部估算·WORLD-CLASS-BARS §1 门目标】。
- day573 快照可恢复；day685 缺失如实标注，禁止造 day-1 世界冒充权威【内部估算·D25 门目标】。
- 禁止引入网络端点、外部工坊入口（A3）、默认缩放档与 ortho13/48 m 域漂移（D23）。
- 渲染端与权威数据分离：屏幕世界必须等于权威世界，但此处为单机同进程，不做 netcode。

**关键指标**：

| 指标 | 门目标 / 规划值 | 标签 | 当前实测 |
|---|---|---|---|
| 延迟 p95 | 60 fps ≈ 16.7 ms 帧预算 | 【内部估算·WORLD-CLASS-BARS §5 门目标】 | `NOT ASSESSED`（W7 §五） |
| 事件吞吐 | 573 行历史全量可回放 | 【实测，引自 W2 §3.3】 | 回放 PASS，在线不适用 |
| 快照大小 | 本机权威切片 206,096 B；九区结算态 1,272 B；事件 357 B/条 | 【实测】本席 | 全量存档 `NOT ASSESSED` |
| 状态存储 | 同上四项之和 | 【实测】本席 | 完整世界状态 `NOT ASSESSED` |
| 带宽 | 0（无网络） | 【内部估算】 | `NOT ASSESSED` |
| 实例数 | 0 服务器 | 【内部估算】 | `NOT ASSESSED` |
| 服务器成本 | $0/月 | 【内部估算·无后端】 | 账单 `NOT ASSESSED` |

**必交证据**：
1. `node tools/judge.mjs --json --level unit` → `pinOk=true`、`total=63`；变异判据必须 BLOCK。
2. `build/win64/FluxStreet.exe --selftest` rc=0；`meta.json.saveCount=1`；`strings` 网络端点 0 命中。【当前缺，W7 §四 A1/A3】
3. `receipts/accept-first-street.json` 正式件（非草案）+ A1–A10 逐项回执；三处留痕对照表。【当前缺，W2 §1】
4. `DIRECTOR-REVIEW` PASS；`world_ops.py validate` rc=0；day685/people 缺口书面标注。
5. Profiler `.data` 原文件 + 截图 + 构建 SHA + 300 s 采样窗 + 三次取中位数（W7 §五捕获计划）。
6. 证据分级：A=机器输出+已提交；未提交不算完成（ROADMAP §5.1 `commit_sha` 空值即未做）。

**停线条件**：T 门仍 BLOCK；A1–A10 任一 MISSING/NOT_ASSESSED；`pinOk=false` 或变异判据仍 PASS；day-1 世界被冒充权威；>500 积分未确认；产物无可复算证据路径；`cameraDigest` 漂移未重算（D23）。**当前已触发，S1 不得开。**

**失败回滚**：不改动世界数据；回退到最近一次 checkpoint 全绿的 commit；若已污染存档，从 git 可达对象恢复 day573 三件，重新走 `cli.py merge → engine.py → settle.py → region_view.py` 原序重建；`validate` rc≠0 即维持 BLOCK，禁止"先跑起来"（ROADMAP S10）。

---

### S1 · 100 CCU

**前置门**：S0 全绿且证据已提交；S4 席的在线世界运行时接口（幂等 / 重连 / 快照）可用；10 min 稳定性测试通过。

**架构要求**：
- 单权威 writer；命令带 `playerId + seq + commandHash` 幂等键，重复投递只落定一次【内部估算·门目标】。
- 重连用快照 + 事件游标恢复，不重放已确认副作用【内部估算·门目标】。
- 快照签名（sha256）随每次落盘；签名不符即拒收（承 W2 digest 绑定规则）。
- 设计上预留 lease/fencing 字段，即使单机不留无 fencing 多写者后门（D26 §2）。
- 渲染端只读；跨片能力在 S1 不启用。

**关键指标**：

| 指标 | 门目标 / 规划值 | 标签 | 当前实测 |
|---|---|---|---|
| 延迟 p95 | ≤120 ms 端到端；区域 RTT <80 ms 作为公开参照 | 【内部估算·D26 §5 门目标】/【公开基准】 | `NOT ASSESSED` |
| 事件吞吐 | 200–500 events/s（100 CCU × 2–5 cmd/s）；broker 参照 NATS JetStream 200k–400k/s | 【内部估算】/【公开基准】 | `NOT ASSESSED` |
| 快照大小 | 全量 8–20 MB/分片；增量 1–4 KB/客户端@20 Hz；公开参照 20 Hz/30 实体 30–50 Kbps/人 | 【内部估算】/【公开基准】 | `NOT ASSESSED` |
| 状态存储 | 50–200 MB（快照历史 + 事件尾） | 【内部估算】 | `NOT ASSESSED` |
| 带宽 | 1–1.6 TB/月（100 × 10–16 GB/CCU-月） | 【内部估算，由公开公式推导】 | `NOT ASSESSED` |
| 实例数 | 1–2 权威 writer + 1 只读副本 | 【内部估算】 | `NOT ASSESSED` |
| 服务器成本 | $0（Photon 100 CCU 免费档【公开基准】）～$300/月 自托管【内部估算】 | 混合 | `NOT ASSESSED` |

**必交证据**（落 `REVISION-20261205/SCALE/evidence/S1/`）：
1. 10 min soak 日志：客户端打点 p50/p95/p99 直方图 + 服务端 tick p95；采样窗、命令、rc、构建 SHA 齐备。
2. 幂等测试：同一 `commandId` 投递两次，事件流与区域数值只变化一次；两次快照 sha256 相等。
3. 重连测试：断网→重连→从事件游标恢复，副作用数不变；快照签名验签失败样本 1 例。
4. 停线判定表：p95 >120 ms 连续两轮即 FAIL（D26 §6）。

**停线条件**：幂等被绕过（重复结算）；重连丢状态；快照签名可伪造；p95 连续两轮 >120 ms；10 min 稳定未达；S0 证据未提交即开测。

**失败回滚**：停止新命令接入 → drain 现有连接 → 恢复最近一次**签名验证通过**的快照 → 从持久化事件日志按幂等键重放到停止点 → 全量快照 sha256 与回滚前一致才恢复写入；若重放出现重复结算，冻结写入并回到 S0 单机模式复算（W1 30 天逐字节回放作仲裁）。

---

### S2 · 1,000 CCU

**前置门**：S1 门 PASS 且有实测 p95；分片映射与权威路由设计评审通过；跨片事件签名方案定版（D26 §2）。

**架构要求**：
- 按世界域 / 区域分片；**每片唯一权威 writer + lease/fencing**，写入前校验 fencing token【内部估算·D26 §2 门目标】。
- 跨片只走带签名事件 + 只读快照异步互见；玩家命令路由到所属片；渲染端只读。
- 禁止全局共享可变状态、无 fencing 的多写者（D26 §2 红线）。
- 零重复结算：`eventId` 全局唯一 + 分片内幂等去重表；W1 30 天回放逐字节一致作为回归基线。

**关键指标**：

| 指标 | 门目标 / 规划值 | 标签 | 当前实测 |
|---|---|---|---|
| 延迟 p95 | 片内 ≤120 ms；跨片事件 p95 ≤500 ms（D26 未给跨片数值，属内部口径） | 【内部估算·门目标】 | 跨片 p95 **无数据**，`NOT ASSESSED` |
| 事件吞吐 | 2k–5k events/s；含跨片事件；broker 公开参照同上 | 【内部估算】/【公开基准】 | `NOT ASSESSED` |
| 快照大小 | 全量 8–20 MB/分片；增量 1–4 KB/客户端@20 Hz | 【内部估算】 | `NOT ASSESSED` |
| 状态存储 | 0.5–2 GB（多分片快照 + 事件日志） | 【内部估算】 | `NOT ASSESSED` |
| 带宽 | 10–16 TB/月 | 【内部估算，由公开公式推导】 | `NOT ASSESSED` |
| 实例数 | 5–10 权威 writer（200 CCU/片）+ 2 只读副本 | 【内部估算】 | `NOT ASSESSED` |
| 服务器成本 | Photon 1,000 CCU = $250/月【公开基准】；自托管 $1.4k–5.6k/月【内部估算】 | 混合 | `NOT ASSESSED` |

> 200 CCU/片是保守值：【公开基准】20 Hz 单线程约 5,000 连接、30 Hz 约 3,300（Altruist benchmark），本项目留 8–20× 余量给 12,661 居民模拟，属【内部估算】而非实测承载。

**必交证据**：
1. 分片映射表 + 每片 writer 的 lease 获取 / 续租 / 撤销日志；fencing token 递增连续。
2. 跨片事件 p95 直方图（必须**有数字**，D26 §4 明确要求）；缺数字即该门 FAIL，不得写"良好"。
3. 零重复结算证明：同一事件跨片重投 → 结算摘要恒等；两次全量回放逐字节一致（承 W2 `437154ec…` 基线）。
4. 反面测试：无 fencing 的第二 writer 尝试写入必须被拒；全局可变状态静态扫描 0 命中。

**停线条件**：跨片事件 p95 无数据；出现重复结算；fencing 失效或多写者可达；跨片事件签名缺失；S1 未开 S2。

**失败回滚**：对冲突片**撤销 lease** → fencing token +1 冻结旧 writer → 从该片最近签名快照恢复 → 跨片事件从持久化日志按 `eventId` 重放；若两片结算摘要分叉，冻结**全部**写操作，以权威事件日志为唯一仲裁重算（`world_ops.py validate` rc=0 才解冻）。禁止"删掉冲突事件继续跑"。

---

### S3 · 10,000 CCU

**前置门**：S2 PASS；自动扩缩容策略与容量闸上线；反作弊与审计链路可用；**成本/玩家月已有可测口径**（D26 §4 S3 硬要求）。

**架构要求**：
- HPA/ASG 按 p95 与队列深度扩容；冷启动预热池，避免峰值时扩不出（D26 §4 自动扩缩容）。
- 容量闸：准入控制（admission control），超限排队或明确拒绝并给原因，不允许静默降级到无 fencing 模式。
- 反作弊：客户端完整性 + 服务端权威校验；审计日志不可篡改（append-only + digest 链）。
- 成本遥测：按 `CCU-月` 归集 compute / egress / storage，能出 `$/CCU-月` 报表；这是 S3 的门，不是优化项。
- 【公开基准】Easy Anti-Cheat 经 EOS 无许可费 / 无按玩家收费；BattlEye 许可费不公开——选型需法务确认，本席不代决。

**关键指标**：

| 指标 | 门目标 / 规划值 | 标签 | 当前实测 |
|---|---|---|---|
| 延迟 p95 | 片内 ≤120 ms；跨区 ≤250 ms（D26 区域化口径另定，内部提案） | 【内部估算·门目标】 | `NOT ASSESSED` |
| 事件吞吐 | 20k–50k events/s；需分片键分区 | 【内部估算】 | `NOT ASSESSED` |
| 快照大小 | 8–20 MB/分片；增量 1–4 KB；分发量随 CCU 线性增长 | 【内部估算】 | `NOT ASSESSED` |
| 状态存储 | 5–20 GB | 【内部估算】 | `NOT ASSESSED` |
| 带宽 | 100–160 TB/月；公开单价 $0.07–0.085/GB → $7k–13.6k/月 | 【内部估算】/【公开基准】 | `NOT ASSESSED` |
| 实例数 | 25–40 权威 writer（250–400 CCU/片）+ 3 只读副本 + 扩缩容组 | 【内部估算】 | `NOT ASSESSED` |
| 服务器成本 | infra $12k–43k/月；含人力 $50k–100k/月；infra $1.2–4.3 /CCU-月 | 【内部估算，由公开单价推导】 | `NOT ASSESSED` |

> 成本锚点：【公开基准】5,000 CCU 月总预算 $27,230（compute $6,480 / 带宽 $3,750 / DevOps $17,000），折 infra $2.05/CCU-月、含人力 $5.45/CCU-月；S3 的 $/CCU-月 区间由此量级外推，属【内部估算】。

**必交证据**：
1. 扩缩容事件日志（scale-out/in 时间戳、触发指标、冷却期）+ 一次真实峰值演练；扩容期间 p95 不破 120 ms。
2. 容量闸测试：注入 110% 容量，记录排队 / 拒绝原因分布；无静默降级。
3. 反作弊：误封率与申诉处理回执；审计链 digest 连续、篡改样本被拒。
4. 成本报表：`$/CCU-月` 按 subsidiaries/compute/egress/storage 分项，附云账单截图或导出；**无账单则 NOT ASSESSED，不得用估算替代**。

**停线条件**：成本/玩家月超预算且无收敛路径（D26 §6 翻案条件）；容量闸失效导致雪崩；反作弊误封不可控；扩缩容触发 p95 破门连续两轮；审计链可篡改。

**失败回滚**：关闭自动扩缩容 → 固定实例数到最近一次已知良好容量 → 回滚配置/feature flag（不回滚世界数据）→ 若成本异常，退回 S2 拓扑并按分片键削减副本；任何数据分叉按 S2 回滚协议以权威事件日志仲裁。

---

### S4 · 100,000 CCU

**前置门**：S3 PASS；≥3 区域可用区；区域故障隔离演练方案评审通过；99.9% 测量方法（探针数量 / 窗口 / 排除项）先定版再测。

**架构要求**：
- 全球部署：按区域路由玩家到最近片；跨区只传只读快照 + 签名事件。
- 区域故障隔离：cell-based，单区故障爆炸半径 ≤ 1 个区域；区内有独立 lease/fencing 与快照。
- 99.9% 可用性**实测**【内部估算·D26 §4 门目标】；【公开基准】99.9%/30 天 = 43 min 12 s 停机预算，需 LB + 多实例 + 托管 DB + on-call；99.99% 才需主动多区故障转移，本项目门是 99.9%。
- 数据驻留与合规：S5 席负责，本席只标依赖。
- 【公开基准】Gameye：100k CCU 属"major title"，需多区部署与峰值弹性；250k+ 需已验证基础设施与多供应商故障转移。

**关键指标**：

| 指标 | 门目标 / 规划值 | 标签 | 当前实测 |
|---|---|---|---|
| 延迟 p95 | 区域内 ≤120 ms；跨区 ≤250 ms【内部估算·门目标】；可用性 99.9%【内部估算·D26 门目标】 | 混合 | `NOT ASSESSED` |
| 事件吞吐 | 200k–500k events/s；单节点 Kafka 公开参照 500k–1M/s（批量，4 vCPU/8 GB）→ 必须按分片键分区 | 【内部估算】/【公开基准】 | `NOT ASSESSED` |
| 快照大小 | 8–20 MB/分片；跨区只传增量 1–4 KB/客户端 | 【内部估算】 | `NOT ASSESSED` |
| 状态存储 | 50–200 GB（多区副本 + 事件历史） | 【内部估算】 | `NOT ASSESSED` |
| 带宽 | 1–1.6 PB/月；需谈量价（Cloudflare R2 零出口费为公开选项） | 【内部估算】/【公开基准】 | `NOT ASSESSED` |
| 实例数 | 250–400 权威 writer（≥3 区域）+ 区域只读副本 | 【内部估算】 | `NOT ASSESSED` |
| 服务器成本 | $100k–400k/月；$1–4 /CCU-月 | 【内部估算，由公开单价推导】 | `NOT ASSESSED` |

**必交证据**：
1. 三区域探针（≥3 个独立位置、10–30 s 探测间隔）连续 30 天可用性报告，含 43 min 12 s 预算消耗明细；探针分辨率不足则不算实测。
2. 区域故障转移演练：主动宕掉一整区，记录在途玩家恢复率、跨区快照一致性、爆炸半径；恢复后全量 digest 一致。
3. 跨区事件 p95 与区域内 p95 分列直方图（不许合并成一个"平均延迟"）。
4. 账单 + `$/CCU-月` 分项；反作弊 / 审计链延续 S3 证据。

**停线条件**：99.9% 未实测（写"目标 99.9%"不算）；故障转移未演练；单区故障波及 >1 区；数据驻留违规；跨区 p95 无数据；S3 未开 S4。

**失败回滚**：geo-DNS / 路由把流量切回健康区 → 从区域签名快照恢复 → 冻结故障区写入，防脑裂（fencing token 全局递增）→ 以权威事件日志重算差异；若出现区域状态分叉，降级为**只读世界**（禁止写操作）并开事故复盘，99.9% 破预算触发 D26 §6 翻案评审。

---

### S5 · 500,000 CCU

**前置门**：S4 PASS 且 99.9% 实测达标；多供应商故障转移能力；社区运营 / 反作弊 / 合规体系就位（S5 席交付）；头部榜单级并发压测方案评审通过。

**架构要求**：
- ≥5 区域、多供应商；按分片键分区的事件总线（单节点 broker 公开上限不足以承载本层估算吞吐）。
- 只读快照全球分发 + 增量订阅；任何"全量世界广播"设计在此层直接否决（算术见 §3.4）。
- 社区运营能力：举报 / 申诉 / 版本回滚 / 公告与补偿；付费不卖权力（BigDomain 红线，D26 §5）。
- DDoS：HTTP 层（launcher / 登录 / 支付）与游戏 TCP/UDP 层分开防护；后者需 Spectrum Enterprise / Magic Transit 一类产品，公开价格不透明。

**关键指标**：

| 指标 | 门目标 / 规划值 | 标签 | 当前实测 |
|---|---|---|---|
| 延迟 p95 | 区域内 ≤120 ms；跨区 ≤250 ms【内部估算·门目标】；D26 §5 体验门 | 混合 | `NOT ASSESSED` |
| 事件吞吐 | 1M–2.5M events/s；单节点公开上限 500k–1M/s（Kafka 批量）/ NATS 200k–400k/s（JetStream）→ 必须分区集群 | 【内部估算】/【公开基准】 | `NOT ASSESSED` |
| 快照大小 | 8–20 MB/分片；增量 1–4 KB/客户端；订阅复制倍数随 CCU 增长 | 【内部估算】 | `NOT ASSESSED` |
| 状态存储 | 250 GB–1 TB | 【内部估算】 | `NOT ASSESSED` |
| 带宽 | 5–8 PB/月；出口单价须商务谈判 | 【内部估算】 | `NOT ASSESSED` |
| 实例数 | 1,250–2,000 权威 writer（≥5 区域）+ 只读副本 | 【内部估算】 | `NOT ASSESSED` |
| 服务器成本 | $300k–1.5M/月 | 【内部估算，由公开单价推导】 | `NOT ASSESSED` |
| DDoS / 反作弊报价 | 企业档**无公开价** | `NOT ASSESSED` | `NOT ASSESSED` |

**必交证据**：
1. 500k CCU 压测报告：分区域 p50/p95/p99、事件落定吞吐、扩容曲线、容量闸行为；三次重复取中位数。
2. 多供应商故障转移演练（切云 / 切区）+ 恢复时间分布；社区运营 runbook + 至少一次事故复盘。
3. 成本 / CCU-月 分项 + 单位经济性收敛路径；95% 好评拆分门（crash-free ≥99.9%、p95 ≤120 ms、首小时 ≥70%、D7 ≥25%、退款 <2%、严重 bug 0）逐项来源或实测，未测写 `NOT ASSESSED`（D26 §5）。
4. 反作弊误封 / 申诉 SLA；DDoS 演练报告。

**停线条件**：头部并发连续两轮不过；成本/玩家月超预算无收敛；体验门与"可生长/可参与"冲突；CEO 明确改口（D26 §6 全部翻案条件）；S4 未开 S5。

**失败回滚**：切多供应商备份 → 退回 S4 拓扑（缩区 / 缩片）→ 冻结新玩家接入（保存量）→ 必要时降级只读世界并公告补偿；若单位经济性无收敛，按 D26 §6 重开裁决而不是继续加机器。

---

## 3 公开基准来源与内部估算推导

### 3.1 公开基准来源（本席未独立复算）

| # | 用途 | 关键数字 | 来源（页面自报更新日期） |
|---|---|---|---|
| 1 | 云主机单价 | c7g.4xlarge 16 vCPU/32 GiB，$0.580/h、$423.40/月（us-east-1）；3 年预留 $0.2808/h；Spot 低至 $0.0393/h（ap-south-2） | [Holori](https://calculator.holori.com/aws/ec2/c7g.4xlarge)（2026-11-07）、[DevZero](https://www.devzero.io/instances/aws/c7g.4xlarge)（2026-12）、[economize.cloud](https://www.economize.cloud/resources/aws/pricing/ec2/c7g.4xlarge)（2026-12-03） |
| 2 | 游戏服单价 | GameLift gen-6/7 Linux on-demand $0.044–0.063/vCPU/h；gen-6+ 出口免费（gen-5/中国仍 ~$0.09/GB）；Gameye $0.035 预留 / $0.070 按需每有效核 | [Gameye vs GameLift](http://www.gameye.com/gameye-vs-aws-gamelift)（2026-06） |
| 3 | 托管 CCU 档位 | Photon 100 CCU 免费（1 app/0.3 TB）、500 CCU $125/月、1,000 CCU $250/月、2,000 CCU $500/月；超额 $0.05/GB（美欧）、$0.10/GB（亚洲） | [TechAthletes 成本实测综述](https://note.com/tech_athletes/n/n0f84fe88577a?hl=en)（核对 2026-10-29）；[AccelByte 对比](https://accelbyte.io/blog/best-game-backend-providers-in-2026-a-fair-comparison) |
| 4 | 每实例承载 / tick | 20 Hz 单线程 ~5,000、8 核分片 ~40,000+；30 Hz ~3,300 / ~26,000+；60 Hz ~1,600 / ~12,000+。规划例：30 Hz、tick p95 <25 ms、100 玩家/实例、区域 RTT <80 ms、内存 <2 GB、tick 溢出 <1% | [Altruist BENCHMARK_RESULTS](https://github.com/Vulcaine/Altruist/blob/main/Benchmarks/BENCHMARK_RESULTS.md)、[Source Game 规划例](https://sourcegame.net/forum/article/how-to-optimize-game-server-performance-reduce-lag-cpu-usage-and-network-latency)（后者自述"planning examples, not universal standards"） |
| 5 | 带宽 / 影子 | 20 Hz/30 实体 30–50 Kbps/人；30 Hz 50–90 Kbps；60 Hz 100–180 Kbps；delta 压缩省 70–90%；CS:GO 10–15 KB/s；50 人@20 Hz@20 B/transform ≈ 960 KB/s 服务端出口 | [Godot/Unity 快照预算](https://gamineai.com/blog/snapshot-bandwidth-budgeting-co-op-sessions-godot-4-5-enet-vs-unity-netcode-for-gameobjects-2026)、[KinematicSoup 带宽](https://www.kinematicsoup.com/blog/why-is-my-multiplayer-bandwidth-cost-so-high)、[通用 netcode 指南](https://generalistprogrammer.com/tutorials/game-networking-complete-multiplayer-guide-2025) |
| 6 | 事件总线吞吐 | Kafka 500k–1M+ msg/s（批量，4 vCPU/8 GB）；NATS JetStream 200k–400k/s（持久化）；NATS core 11–12M/s；RabbitMQ 50k–100k/s | [Onidel 2025 基准](https://www.onidel.com/blog/nats-jetstream-rabbitmq-kafka-2025-benchmarks)、[Broker 对比](https://petrolmuffin.github.io/BrokersPerformance) |
| 7 | 出口单价 | AWS <10 TB $0.09/GB、10–50 TB $0.085、至 150 TB $0.07；CloudFront $0.085/GB 首 10 TB；Cloudflare R2 出口 $0；Bunny $0.005–0.01/GB | [Spendark 云出口指南](https://www.spendark.com/blog/cloud-egress-costs-guide)、[EgressCost 2026-11-21 核对](https://egresscost.com/cdn-pricing)、[CDN 供应商清单](https://github.com/network-infrastructure/cdn-providers) |
| 8 | 可用性数学 | 99.9%/30 天 = 43 min 12 s；99.99% = 4 min 19 s；99.9% 需 LB + 多实例 + 托管 DB + on-call；≥3 区域探针、10–30 s 间隔，60 s 探针有 ~1 min 分辨率盲区 | [Uptimera](https://www.uptimera.com/blog/sla-99-9-vs-99-99-explained)、[PingThat](https://pingthat.dev/subsidiaries/cph4/docs/uptime-sla-math)、[GoatHost SLA](https://goathost.gg/legal/sla) |
| 9 | CCU → 服务器量级 | 100=少量服、1k=50–200 服、10k=成本变材料、100k=多区必需、250k+=需已验证基础设施与多供应商故障转移；峰值/均值 2×–5× | [Gameye CCU 词条](https://gameye.com/glossary/ccu) |
| 10 | 全成本锚点 | 5,000 CCU 月 $27,230（compute $6,480 / egress $3,750 / DevOps $17,000 = 61%）；峰值 2,000 均值 300 的账单差异可达 5× | [Calcix 2026 预算指南](https://calcix.net/guides/business-startup/cost-to-run-multiplayer-game-servers-2026)、[KinematicSoup 成本](https://www.kinematicsoup.com/blog/how-much-does-it-cost-to-build-and-run-a-multiplayer-game) |
| 11 | 反作弊 / DDoS | EAC 经 EOS 无许可费、无按玩家费；BattlEye 许可费不公开。Cloudflare Spectrum 小服约 $100–500/月，10 Gbps×3 h 攻击附加 $5k–13k（第三方估算）；通用 TCP/UDP 游戏需 Spectrum Enterprise / Magic Transit | [EAC vs BattlEye](https://faun.dev/toolbox/battleye-vs-easy-anti-cheat)、[MineGuard](https://mineguard.pro/en/blog/cloudflare-vs-dedicated-ddos-protection-gaming)、[DDoS 防护对比](https://tech-insider.org/cloudflare-vs-akamai-prolexic-ddos-protection-gaming-2026) |
| 12 | 持久化参考 | 4000 玩家时全量位置快照最快 2.67 s 一次；持久状态应存为对创作内容的 delta；快照/崩溃恢复需等价 | [McGill 持久化论文](https://www.cs.mcgill.ca/~adenau/pub/persistance.pdf)、[存档系统实践](https://andrewaltimit.github.io/Documentation/subsidiaries/cph4/docs/gamedev/save-systems.html) |

> **可靠性提示**：#4/#5/#7/#10/#11 含二手评测与厂商对比页，量级可信、精确值不可信；任何进入验收的数字必须替换为本项目实测（§4）。

### 3.2 内部估算公式（全部标【内部估算】）

```
全量快照/分片 ≈ 12,661 人 × 512 B–1 KB + 9 区状态 + 事件尾
             ≈ 8–20 MB                      【内部估算，基数为门槛目标人口】
单事件字节   = 357 B                         【实测，本席：204,557 B / 573 行】
增量/客户端  ≈ 1–4 KB @20 Hz                【内部估算，基于 delta 省 70–90% 的公开基准】
带宽/CCU-月  = bytes/s × 2,628,000 s ÷ 1e9
             ≈ 10–16 GB                     【内部估算，代入 30–50 Kbps 公开基准】
writer 数    = CCU ÷ (250–400 CCU/writer)    【内部估算，公开 20 Hz 5,000/线程留 8–20× 余量】
subsidiaries/compute/月   = writer 数 × $106–423          【内部估算，公开单价派生】
egress/月    = GB/月 × $0.07–0.09            【内部估算，公开阶梯价；S4+ 需谈价】
总带宽/月    = CCU × (10–16 GB/CCU-月)       【内部估算】
```

### 3.3 成本模型与敏感性

| 级 | compute【内部估算】 | egress【内部估算】 | 其他【内部估算】 | 合计/月【内部估算】 | $/CCU-月【内部估算】 |
|---|---:|---:|---:|---:|---:|
| S1 | $50–150 | $90–144 | — | $150–300（或托管 $0【公开基准】） | $1.5–3.0 |
| S2 | $530–4,230 | $850–1,360 | $20–1,000 | $1.4k–5.6k（或托管 $250【公开基准】） | $1.4–5.6 |
| S3 | $3.2k–21k | $7k–13.6k | $2k–8k | $12k–43k | $1.2–4.3 |
| S4 | $32k–212k | $10k–80k（已谈价假设） | $58k–108k | $100k–400k | $1.0–4.0 |
| S5 | $159k–1.06M | $50k–400k（已谈价假设） | $91k–140k | $300k–1.5M | $0.6–3.0 |

- 含人力：以【公开基准】5k CCU $27,230/月（其中人力 $17,000）为锚外推；S3 全成本 $50k–100k/月【内部估算】。人力占比在小规模最大、大规模被 subsidiaries/compute/egress 反超。
- **最大杠杆**：峰值/均值 2×–5×【公开基准】。按峰值常驻 vs 按均值弹性，成本可差 5×【公开基准】；S3 起自动扩缩容直接决定单位经济性。
- **免费出口选项**：Cloudflare R2 $0/GB【公开基准】可显著改变 S4/S5 的 egress 行；但游戏 TCP/UDP 不走普通 CDN，需另测【内部估算】。
- **禁止**：以上任何数字不得写成"实测成本"；S3 门要求的是**有账单的** `$/CCU-月`，不是本表。

### 3.4 为什么 S4/S5 不能"全量快照广播"（算术否决）

【内部估算】单客户端 4 KB/50 ms 增量 = 80 KB/s；500k CCU = **40 GB/s = 320 Gbps** 单向下发；× 区域复制与重试即更高。全量 20 MB 快照 × 500k = 10 TB/次，任何一次全量推送都会打爆网络。因此 D26 §2 的"跨片只读快照 + 签名事件异步互见"不是风格选择，而是 S4/S5 唯一可行的架构；必须配合兴趣管理（远距离 5 Hz、近处全速）与 delta（省 70–90%【公开基准】）。该算术是【内部估算】，须由 §4 压测证伪或证实。

---

## 4 把 `NOT ASSESSED` 变成实测：捕获计划

| 指标 | 捕获方式 | 证据物 | 当前 |
|---|---|---|---|
| 延迟 p95 | 客户端打点 + 服务端 tick 双路；预热 60 s，连续 300 s，三次取中位数；分区域内/跨区两列 | `.jsonl` 原始打点 + p50/p95/p99 直方图 + 命令/rc/构建 SHA | `NOT ASSESSED` |
| 事件吞吐 | 压测注入已知 commandId 序列，统计落定事件数/s 与去重数 | 注入脚本 + 落定日志 + 幂等去重报表 | `NOT ASSESSED` |
| 快照大小 | 全量序列化 + gzip/zstd 后字节数；增量按客户端 ack 基线统计 | 快照文件 + sha256 + 大小分布 | 本机切片【实测】，在线 `NOT ASSESSED` |
| 状态存储 | 快照历史 + 事件日志磁盘占用，按分片分列 | `du` 输出 + 保留策略 | `NOT ASSESSED` |
| 带宽 | 服务端出口计数器 + 云账单双向核对 | 监控导出 + 账单 CSV | `NOT ASSESSED` |
| 实例数 | 编排系统实例清单 + 每片 writer 归属 | 分片映射表 + lease 日志 | `NOT ASSESSED` |
| 服务器成本 | 云账单按 CCU-月归集，分项 subsidiaries/compute/egress/storage | 账单导出 + `$/CCU-月` 报表 | `NOT ASSESSED` |
| 可用性 99.9% | ≥3 区域探针、10–30 s 间隔、30 天窗口，排除项先定版 | 探针记录 + 43 min 12 s 预算消耗表 | `NOT ASSESSED` |

**执行前置**：先补 `subsidiaries/cph4/docs/engine-reference/unity/VERSION.md` 与构建钉（W7 §五第 1 步），否则任何采样不可比；引擎相关项在 T 门 PASS 前保持 `NOT ASSESSED`。

---

## 5 全局停线 / 翻案 / 回滚阶梯

**全局停线（任一触发，相关级立即停）**：`judge pinOk=false` 或变异判据仍 PASS；day-1 世界冒充权威；>500 积分未确认；多 runner 重复提交；显存/内存低于闸值；产物无可复算证据路径（ROADMAP §5.3 S1–S10）；跨片 p95 无数据即自称 S2；成本无账单即自称 S3；99.9% 无探针即自称 S4。

**D26 §6 翻案条件**：任一阶段门连续两轮不过；单玩家月成本超预算且无收敛路径；95% 好评所需体验与"可生长/可参与"冲突；CEO 明确改口。触发即重开裁决，不得用"愿景很大"绕门。

**回滚阶梯**：

```
S5 失败 → 切多供应商 → 退 S4 拓扑 → 冻结新接入 → 只读世界 + 公告
S4 失败 → 切健康区 → 区域快照恢复 → fencing 防脑裂 → 只读世界 + 复盘
S3 失败 → 关自动扩缩容 → 固定到已知良好容量 → 配置回滚 → 退 S2
S2 失败 → 撤 lease → token+1 → 分片快照恢复 → 事件日志按 eventId 重放 → 冻结 + 仲裁
S1 失败 → drain → 签名快照恢复 → 幂等重放 → 退 S0 单机
S0 失败 → 不动世界数据 → 回最近 checkpoint 全绿 commit → 原序重建 day573
```

**共同仲裁规则**：任何数据分叉一律冻结写入，以权威事件日志为唯一真源重算；`world_ops.py validate` rc=0 且回放逐字节一致才解冻。禁止删冲突事件、禁止手写派生数据、禁止用估算冒充实测。

---

## 6 边界声明

- 本报告**未修改**任何代码、契约、`DECISIONS.md`、`STATUS.md` 或既有报告；只新增本文件与 `SCALE/` 目录。
- 本报告**未执行**任何网络压测、云资源创建或付费调用；§2 所有「当前实测」均为 `NOT ASSESSED`，S0 的三个字节数是本席本机文件读取。
- §3.1 的公开基准均为第三方页面，本席未独立复算；#4/#5/#7/#10/#11 含二手评测，只作量级参考，不得直接进验收。
- W2/W7 的结论为**引自报告**，本席未复跑；其 A1–A10 / 性能状态以 `STATUS.md` 为准。
- 任何「S0 已过 / S1–S5 已达」的说法在本报告口径下均不成立；下一步必须先补 S0 的 build、正式回执、A1–A10 与 Profiler 实测。
