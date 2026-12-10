# 金融（BigMoney / FLUX Quant） · 条线正典

> 本件是这条线的**唯一入口**：读完这一份就能开工，不必先读别的。
> 上游法条：`subsidiaries/cph4/fleet/RULES.md`（规则）· `GIT-GOVERNANCE-v1.md`（谁能推哪个仓）· `FILE-MANAGEMENT-v1.md`（东西放哪）。

## 一、这条线是干什么的

量化研究与交易支撑：数据采集 → 因子/策略 → 回测 → 报告。产出物是研究结论与可复现的回测，不是代客实盘。

## 二、目录（这是我唯一的活动范围）

- `subsidiaries/quant/`

线外目录一律不动；跨线要东西走契约或交接单，不直接改。

## 三、正典入口（按这个顺序读）

1. `subsidiaries/quant/README.md`
2. `subsidiaries/quant/CODELY.md`（本线记忆）
3. `subsidiaries/quant/bigmoney/`（独立 git 仓，策略与数据管道）

## 四、谁写、谁推

小钢炮（bm-b）是唯一写者——但它当前 PAUSED-BY-CEO（2026-11-14 令），因此**该仓当前无人可推**；要动先请 CEO 放行或指定代写者。

## 五、交付判据（缺一条就不算完成）

- 回测必须给：区间、成本假设、样本外结果、最大回撤
- 数据与产物走 `D:\FluxGroup-store` 与仓外 data 面，不塞 git
- 结论要能被独立复算（脚本 + 参数 + 数据版本）

## 六、当前状态（截至 2026-12-09）

仓在 `subsidiaries/quant/bigmoney`（远端 BigMoney），本地与远端 0/0；数据通道仓 `BigMoney-data` 已删除（2026-12-09 远端瘦身）。

## 七、禁做

- 对外承诺收益
- 把行情原始数据/大 parquet 入库
- 在 PAUSED 状态下绕过 CEO 恢复自动跑

## 八、下一步

1. 等 CEO 决定：放行小钢炮，或把写者改派给其他机器
2. 把回测口径写成 `subsidiaries/quant/BACKTEST-CANON.md`

## 九、开工三步

1. 读本件 + 第三个「正典入口」；
2. 查机器可用性（`silicon-earth/PLAN.json` 的 machines）与在飞租约（`TASKS.json`），拿不到就开 worktree；
3. 只改本线目录 → 推前跑闸 → 推后验 `0 0`。
