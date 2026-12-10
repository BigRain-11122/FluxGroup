# 全员外审交付清单（2026-09-30 · 外部专家会话收口）

> 目的：**让下一个会话/人不必读整段外审会话，即知本批做了什么、现在什么状态、接着做什么。**
> 覆盖：集团全域九单元（六业务线＋CPH4＋集团治理层＋FluxVerse）独立审计 → 改进清单 → 经既有裁决面派工 → 回收执。
> 边界：全程**只读被审仓**（跨仓写禁令未破）；集团层改动仅限 `subsidiaries/cph4/docs/`·`subsidiaries/cph4/tools/`·`subsidiaries/cph4/` 的台账与工具。
> 证据制：凡结论皆带路径/行号/数字；本会话**五次自我下调**全部留痕（见 §五）。

## 一 本会话产出（集团仓 12:20–13:00·27 提交）

| 件 | 路径 | 性质 |
|---|---|---|
| 全域外审总表 | `subsidiaries/cph4/docs/audits/group-wide-audit-improvement-list-20260930.md` | 九单元终局账＋XL-1~21 改进清单＋回执行＋自校准台账 |
| BigMoney 专件 | `subsidiaries/cph4/docs/audits/bigmoney-credibility-audit-20260930.md` | RW-1~7 修复单（含**旧数作废横幅**） |
| 可交付探针 | `subsidiaries/cph4/tools/deliverable-probe.ps1` | XL-7 三指标（可访问前台／已发布／到账）机器可跑 |
| 探针产物 | `subsidiaries/cph4/docs/audits/deliverable-metrics.json` | 首跑基线：fronts=16／pubbed=0／receipts=0 |
| 裁决台账 | `subsidiaries/cph4/docs/decisions.md` | **D-20260930-05 ~ D-24 共 20 行**＋**派工通告板**（集团→司投递面） |
| 物理件重排 | `subsidiaries/cph4/docs/orders.md` | CEO 待办按"解锁产出数"排序 |

## 二 全域终局账（一句话版）

**集团不缺血、不缺纪律，缺"把东西交到真人手里"。七个司里六个的下一步是同一批 CEO 账号与资质。**
- 已发布 **0** 款游戏／**0** 条视频（25 件成片躺在成品库）／**0** 个可访问前台（BigDomain）／**0** 笔成交（BigCompute 四源全零）
- 24h 内 **1337 commit** 中"实物"仅 **3.1%**，纯记账/空转 **30.3%**
- 7 日 **10,858 commit** 对集团级销项提及 **10**（≈**1:1086**）

## 三 当前状态（末轮实测）

**已送达并动工 3/7：**
| 司 | 交付物 | 外审验证 |
|---|---|---|
| **BigLife** | XL-17：`subsidiaries/cph4/tools/consumer_wiring.py`＋`cognition/CONSUMER-WIRING.md`＋接线数首跑=3 仓 wired | ✅ 5 项主证逐条抽验通过 |
| **BigCompute** | XL-8/D-12：`subsidiaries/cph4/tools/round_score.py` v1.1（selftest 38 PASS）＋七司重跑表 | ✅ 三面核实（规则/产物/独立性 53.4% vs 我 53.3%） |
| **BigMoney** | RW-1：**出场未来函数已修**（T+1 open）＋6 员新旧对照表 | ✅ 读码+读表+读断言三验通过 |

**未送达 4/7**（按既有送达律）→ 机器兜底缺失已派修（D-24）：BigDomain｜BigStream｜Biggame｜FluxVerse。
**⏳ 在飞**：BigCompute 验证集 v1.2（48h 窗）｜BigMoney RW-2/3/4（10-03 窗）｜哨兵修法（48h 窗）。

## 四 接手后立刻做（按序）

1. **核送达律执法**：`subsidiaries/cph4/fleet/evolution.md:45` 48h 无编号引用＝点名。首窗 10-01 03:07——**核它是否真跑**；若哨兵/夜轮未覆盖 `subsidiaries/cph4/docs/decisions.md`，按 D-24 改为人工核（`git log --format='%B'` 搜 `D-20260930-`）。
2. **验收 D-19（窗 10-02 12:00）**：每司一次 ack commit，须含**集团行号＋本司票号＋下一动作**三态，缺一不算。
3. **验收 BigCompute v1.2**：硬判据＝**人工标注 30 件＋一致率 ≥85%**（<85% 禁用于点名）；并要"`state/*.json` 数字闸"正反例测试。
4. **重跑两把尺**：`subsidiaries/cph4/tools/deliverable-probe.ps1` ＋ `round_score.py`，对照 D-12/D-17/D-23 基线（**两把尺禁互替**）。

## 五 待 CEO（唯一等人手项 · XL-1~5「开门批」）

| 序 | 物理件 | 立刻解锁（量化） |
|---|---|---|
| 1 | **11 平台账号**（视频号/公众号优先） | **25 件已渲染成品**首发＋M6 数据回流从"未测量"变真值 |
| 2 | **微信支付商户号＋企业主体＋小店/直播账号** | BigCompute「唯一出口」＋BigDomain 19.9 收款（现四源全零） |
| 3 | **服务器＋域名＋备案＋ICP** | BigDomain 可访问前台（现 0） |
| 4 | **券商模拟盘＋程序化报备** | BigMoney 唯一通往真金的门 |
| 5 | **48 包正版采购签字** | 拆上线即侵权面（索引件 `俯视角3D资产_POLYGON48包全景梳理.md` L12 已定红线，L201 采购预案 ⏳待裁） |

**需 CEO 一句话**：公众号开**订阅号**还是**服务号**？

## 六 本会话沉淀的六条方法（建议入章程）

1. **外审前置三步**：先 grep 官方索引件 → 再查既有立法 → 最后才提新立法。
   （实证：我几乎自造"投递层统一"新律，而 `subsidiaries/cph4/fleet/evolution.md:43-46` 09-24 早有「落台账≠送达」律＋三司合规先例）
2. **跨司交付验收最省做法**＝"把同一个数自己测一遍"（同法同数＝无造假空间）。
3. **"发现问题就改口径"是危险动作**：无 ground truth 的口径修改只换偏差（v1.1 照我投诉改后过冲：BigMoney 1.2%→53.3%）。
4. **冻结类令必须写"禁什么/不禁什么"**，否则次日被读成"不许提交"而瘫痪收口（RW-5 判据细化）。
5. **探针"全 OK"≠状态健康**：哨兵三探针全绿时集团正处 1:1086——**探针阈值须与律同源＋覆盖面须显式声明**（建议"探针自证表"）。
6. **核查工具的口径必须与所依律原文一致**：我两次收窄口径换来"一次放过＋一次冤枉"。

## 七 本会话自我勘正台账（诚实律留痕 · 五次）

| # | 原判 | 勘正后 | 根因 |
|---|---|---|---|
| 1 | XL-21"有上报、**无销项**" | "有销项、**无回写**" | 未查 ledger 侧 |
| 2 | XL-6 法务红线＝**新发现** | **重复发现**（官方索引 L12 早已记载且更严） | 未先 grep 索引 |
| 3 | BigLife 票件"**不存在**" | **存在**（`tasks/TASKS.md:407`） | 只用文件名模式检索 |
| 4 | 五司"**均含** decisions 读取行" | 四司直读＋**一司间接**（BigMoney 无直读指令） | 关键词命中≠读取指令 |
| 5 | BigDomain"**直读档**" | **读到位不出 ack**（水位机制不可靠） | 只验水位不验 ack |
| 6 | BigStream「发布准备度看板 **7 天未刷新**」 | **撤回**：`output/readiness.md` 系 **09-23 一次性准备度报告**（非每轮刷新面）；真正的"CEO 过程可见面"＝`subsidiaries/cph4/docs/status-export.json`，**实测 09-30 12:51:49 已刷新**；其轮 prompt **L5 明文「export 仅实况变化时刷新」**——我未先读轮内刷新律即下结论 | 未先读该司刷新律 |

> **第六条的元教训（与第 6 条方法呼应）**：*"文件旧"不等于"机制失效"*——判断"陈旧"前必须先读**该司自己的刷新律**（谁负责刷、什么条件刷）。六次勘正中，**四次源于"未先读被审方的规则"**。

## 八 溯源

- 派工令：`subsidiaries/cph4/docs/decisions.md` D-20260930-05 ~ D-24（20 行）＋派工通告板（集团→司唯一投递面）。
- 集团法依据：`subsidiaries/cph4/docs/governance.md` §6 禁重复开发·§10 诚实律；`subsidiaries/cph4/docs/executive-protocol.md`；`subsidiaries/cph4/fleet/evolution.md:43-46` 转办送达判据（本批延伸至 decisions 台账）。
- 会话提交：集团仓 12:20–13:00 共 **27** 提交（其中外审自产 23）。
