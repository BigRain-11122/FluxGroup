# R-20261014 巡班/调度架构科学性调研（dispatcher patrol architecture）

> 溯源：CEO 令 2026-10-14 12:4x「我这样是不是最科学理性的？还有什么其他更好的方案吗？帮我去调研，然后落地，一定要适配我的业务和架构。」（O-20261014-1245）
> 窗口：bm-a 委员会窗（CEO-PROXY 承建窗）。**结论先行：现有架构方向正确·无需推倒重来；落地=四点强化+当窗事故修复+一防再发闸。**

## 一、业界六面对照（对现架构的判定）

1. **巡防博弈论**（A级：Alpern et al. "Patrolling Games"·Operations Research/LSE；arXiv 2210.15045）——文献原题即「优化**随机化**（不可预测）巡防」：确定性时刻表可被「踩点」规避，最优混合策略含随机成分。→ 落地=轮转次序按日种子洗牌（切片归属不动=覆盖保证不变）。
2. **RBI 风险分级巡检**（API RP 580/581）——检查频次按「失效概率×后果」分档定间隔，不搞等距一刀切。→ 现有「晨检全雷达/日间标准/夜守护轻班」风险加权班表=**正法成立**。
3. **Google SRE 告警**（sre.google/workbook·多窗多燃速）——按症状分级响应（page/ticket）·告警疲劳=架构病（规则只增不减）。→ 现有「旗分流三班型+传感复用」=**正法成立**；新增=SLI 三线把「正常运转」变成可测面。
4. **调度 jitter**（systemd RandomizedDelaySec 族）——羊群效应用随机延迟散峰。→ **判不引入分钟级 jitter**：单机单席、:43 定点已避开 :00/:30 车道、可预测时点利于多窗让路协作；随机化只落在班内次序（第 1 面）。
5. **工作流引擎替代**（Temporal/Cadence vs cron）——业界共识「A workflow engine is earned, not assumed」：多步状态编排才值得引擎；本席=幂等巡班+LOG 锚点检查点已覆盖。→ **判过度工程不引入**。
6. **多实例重复执行防护**（ShedLock/锁文件=Spring 生态标准解）——同任务多实例并发=分布式锁根治。→ 落地=班前互斥锁（平台 durable cron 无去重文档记载·按无防护设防）。

## 二、平台事实（codely 官方文档·当日查证）

- **非交互模式存在**：`codely -p "提示词"`+`--approval-mode` → 事件班 schtasks 承载件可行（CLI 1.0.0-release.57 在位·C:\Users\sjs20\AppData\Local\Programs\Tuanjie Cowork\cli\bin\win32-x64\codely.exe）。
- durable scheduled_tasks 多会话去重行为**无文档记载** → 保守设防=锁门（ShedLock 同型）。

## 三、落地应用表

| 调研发现 | 落地动作 | 位 |
|---|---|---|
| 巡防博弈·随机化 | 轮转次序日种子洗牌律 | ROUND v3 步5 |
| 多实例锁 | 班前互斥锁（subsidiaries/media/logs/ceo-proxy-patrol.lock·<10min 跳班） | ROUND v3 步0 |
| 事件闭环缺复验 | 事件班 +90min 回访探针（一次性 durable cron） | ROUND v3 步0 |
| SLI 量化 | SLI 三线+23:43 日覆盖审计 | ROUND v3 新节 |
| headless 可行 | 承载件设计翻新排 10-15 晨检派单 | DEADLINES 行翻新 |
| 同窗事故实证 | fc1b936 陈旧树提交吃掉修法包 v1 十件→当窗全量修复 | 本批 commit |
| 防再发 | 推前反转闸 subsidiaries/cph4/tools/git-no-reversal-check.py | versioning §4.4⑤ |

## 四、替代架构判负（为什么不换）

- 纯事件驱动（无定期班）：传感器死掉=全局盲+慢漂移死线无人盯 → 判负（定期抽样+事件升级=业界标准混合式）。
- Temporal 类引擎：新重基建·与 CLI 会话判断层冲突·「earned not assumed」→ 判负。
- 多机多代理席：破坏唯一台账写手律·3 机规模不值得 → 判负。
- 全 schtasks 化判断层：判断需 LLM 会话·承载件（headless）仅补事件班缺口 → 部分采纳（承载件已排）。

## 五、验证声明

- 来源分级：A=学术论文/官方标准（1·2）；A=官方文档（3·6 官方生态标准解）；B=工程实践文（4·5）；平台事实=codely 官方文档当日抓取。
- 未验证面：durable cron 多会话实际触发行为（无文档·按无防护设防+锁门兜底）；承载件未实弹（排 10-15 晨检派单落地时首弹验证）。
- 现实证据：本调研执行中当场捕获 fc1b936 陈旧树提交回退事故（D-05/O-1215/两文件整删等十件）——多窗竞态非理论风险·反转闸为对症件。
