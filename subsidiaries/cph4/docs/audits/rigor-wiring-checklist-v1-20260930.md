# 严谨性接线清单 v1.0（外审出件 · 2026-09-30 · D-20260930-41 §4 收口）

> 用途：把四范式＋强制附款落成**该司可直接嵌入的接线**——放哪、何时跑、失败怎么办。
> 形态：清单式，每行一条，可直接转成票据与 CI 步骤。
> 效力：建议件；司内采纳后并入 `research/PREREG_TEMPLATE.md` 与预注册流水线。

---

## A 接线总表

| # | 接点 | 何时跑 | 命令/载体 | 失败动作 |
|---|---|---|---|---|
| **A1** | **预注册前置闸** | 每份新预注册**开跑前** | `python subsidiaries/cph4/tools/banned_direction_gate.py --prereg research/<BATCH>.md` | exit 1 → **批不受理**；命中须补 `new_data`/`new_mechanism` 例外句 |
| **A2** | **派工单生成** | 每周一轮 | `python subsidiaries/cph4/tools/banned_dispatch.py --days 7` | 命中件 7 天限期补例外，逾期判不受理并入浪费账 |
| **A3** | **跨起点检验** | 任何含绩效结论的批**出件前** | 模板范式三（`subsidiaries/cph4/docs/audits/rigor-templates-v1-20260930.md`） | 无全起点分布 → **退回**；3 年窗最差为负且正比例 <80% → **降级为候选** |
| **A4** | **扣搜索校正** | 任何"扫描后择优"的批**出件前** | `subsidiaries/cph4/docs/audits/dsr_pbo_fourasset.py` 为范式 | PBO >25% 或 DSR <95% → **降级或重设计**；卡线须标注不确定性来源 |
| **A5** | **偏差窗口定界** | 因子含未来函数且无点位时点数据时 | 范式二（缩短窗口＋逐年集中度） | 收益随窗口**大幅波动**或**集中于个别年份** → **判定不可信** |
| **A6** | **分口径记账** | 每份交付 | 范式四 | 多偏差/多口径未分开 → **退回重写** |
| **A7** | **健康度快照** | 每周一轮 | `python subsidiaries/cph4/tools/research_health_baseline.py --days 7` | 指标须带**校准假阳率**，否则不得发布 |
| **A8** | **监督摘要** | 每 12 小时（**待 CPH4 注册**） | `subsidiaries/cph4/tools/quant-oversight-digest.ps1` → `subsidiaries/cph4/docs/audits/oversight-digest.txt` | 一行异常即人工介入 |

---

## B 范式一·强制附款（**词形匹配 ≠ 语义合规**）

**任何基于正则/关键词的合规指标**：
1. 先标**"提及口径"**，不得直接称合规率；
2. 发布前**抽样核验上下文**，给出真实率＝真做/命中；
3. 真实率 **<60% → 不得单独使用**，须改为要求**方法学动词共现**的判定式；
4. **校准结果与原始读数并排发布**（禁只发校准后数字）。

**依据**：本会话 6 次自我更正，其中 **4 次同型**（`bannedHit`、PS 正则失效、基线 50.7% 虚高、`DSR` 出现在 N/A 中）。

---

## C 首验对照表（跑前写死 · 2026-10-30）

| 判据 | 基线 09-30（校准后） | 目标 10-30 |
|---|---|---|
| 新增试验数（30 天） | 待起算 | **≤500** |
| 禁开方向命中 | **15 / 391** | **≤5** |
| 机构引用率 | 5.4%（未校准） | 上升 |
| **跨起点合规率** | **9.7%** | **≥25%** |
| **扣搜索合规率** | **43.8%** | **≥60%**（N/A 单列） |
| 数据缺口未解 | **5 / 7** | **≤3** |
| 监督摘要任务在役 | **未注册** | **已注册** |

---

## D 落地依赖（**哪些不是该司自己能完成的**）

| 项 | 依赖方 | 状态 |
|---|---|---|
| **点位时点净利润（含公告日）** | **CEO / 数据供给** | **未到手·外审无法自解** |
| 退市股行情 | 同上（退市名单已取） | **DATA_GAP** |
| 逐日历史 ST 状态 | 同上 | **未到手** |
| 指数成分史 / 2016 前 ETF / 真实成交 | 同上 | **未到手** |
| **监督摘要计划任务注册** | **CPH4**（外审沙箱禁 CIM） | **待办** |
| 硬闸接入预注册流水线 | BigMoney（模板已改，待其生效确认） | **待确认** |
| 18 件派工单消费 | BigMoney | **待回执** |

---

## E 溯源
- 上级令：`subsidiaries/cph4/docs/audits/ORDER-retail-quant-research-track-20260930.md`
- 范式件：`subsidiaries/cph4/docs/audits/rigor-templates-v1-20260930.md`（含强制附款）
- 基线件：`subsidiaries/cph4/docs/audits/research-health-baseline-20260930.md` ＋ 校准件 `subsidiaries/cph4/docs/audits/baseline-calibration-20260930.md`
- 工具：`subsidiaries/cph4/tools/banned_direction_gate.py`（自校准 PASS）·`subsidiaries/cph4/tools/banned_dispatch.py`·`subsidiaries/cph4/tools/research_health_baseline.py`·`subsidiaries/cph4/tools/quant-oversight-digest.ps1`
- 集团法：`subsidiaries/cph4/docs/audit-charter.md` 附录 A（六律）/ 附录 B（量化问责面）
