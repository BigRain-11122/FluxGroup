# 隔离样本订单（ORDER-SETTLE v0.1）

> 用法：先把模块目录复制到临时位置（测试就是这么做的），`billing.py init --day 1` 后按下面顺序跑。
> 样本里的 `day` 全是 **1**：账本不在第 1 天时，多半会得到 `DAY_MISMATCH`——那是契约在拦跨日补单，不是 bug。

| 顺序 | 文件 | 下单人 | 预期 | 账实变化 |
|---|---|---|---|---|
| 1 | `o0001-resident-buy.json` | 居民 P0101 | **成交** 24 | wrench 3→1，钱包 100→76，店铺收入 24 |
| 2 | `o0002-player-authorized.json` | 真人 player-01（owner 授权） | **成交** 15 | lamp-bulb 10→7，钱包 100→85 |
| 3 | `o0003-out-of-stock.json` | 居民 P0101 | **拒绝** OUT_OF_STOCK | 库存/钱包不动（cable-10m 现存 0） |
| 4 | `o0004-unauthorized.json` | 真人 player-02（不在名单） | **拒绝** UNAUTHORIZED | 全不动 |
| 5 | `o0005-no-funds.json` | 居民 P0102（店铺 S02） | **拒绝** INSUFFICIENT_FUNDS | 工具箱 60 > 钱包 50，全不动 |
| 6 | `o0009-replay-same-request.json` | 居民 P0101，**复用 1 号的 request_id** | **重放**：返回 1 号结果（replay=true） | 一行明细都不新增（夹带的 lamp-bulb×5 不生效） |
| 7 | `o0010-cross-day.json` | 居民 P0101，day=2 | **拒绝** DAY_MISMATCH | 全不动 |
| 8 | `o0011-smuggled-price.json` | 居民 P0101，自带 `total:1` | **拒绝** BAD_ORDER | 契约外字段直接拒，不给"夹带价格"留口 |
| 9 | 再跑一次 `o0003` | — | **重放**同一拒绝 | 拒绝也留档，不许重试成成交 |

跑完 `python modules/m-b4-billing/billing.py verify` 应打印「四条全过」；`report --shop S01` 可看收入与库存。

负控（验 `verify` 真的会红）：把账本里的库存改成负数、给钱包凭空加钱、或让明细指向一张不存在的订单，`verify` 必须逐条报出来——`tests/test_ledger.py` 的 C 段就是这么测的。
