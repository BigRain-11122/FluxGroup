# m-e-economy · 经济系统

> 一期只做纯函数内核与自测，不接世界权威写盘。顶层设计见 `docs/design/ECONOMY-SYSTEM-TOP-DESIGN-v1.md`。

## 一句话

把现有 `supply.py` 的配额/价格接成一本守恒账：一个整数账、四条恒等式、一个稳定器。

## 四条恒等式

```text
I1 发行 − 回收 = 存量变化
I2 发行 ≤ R04 物理容量
I3 玩家净发行 = 0（所得只能是居民池转移）
I4 债服务 ≤ 未来配额 × 上限；不可交易、不可继承
```

## 运行与验收

```powershell
$env:PYTHONIOENCODING='utf-8'
python modules/m-e-economy/economy.py --self-test
python modules/m-e-economy/economy.py --stress --residents 1000000
python tools/module_map.py --check
```

`--self-test` 内每条不变式都有故意破坏样本，必须打红；恒真断言不算负控。
`--stress` 只走九区聚合，不按居民逐日 tick；一百万人是规模参数，不是循环次数。

## 写集与红线

只写 `modules/m-e-economy/`、`docs/ECONOMY-SYSTEM-TASKS.json`、本线 `docs/design/ECONOMY-*`、`docs/reports/ECONOMY-AUTOLOG.md`。
禁改契约、世界 data/、引擎与他人模块；禁第四经济；禁真钱通道；禁 push。
`tools/world_ops.py validate` 的 `reads_notes` 是既有问题，标 NOT_ASSESSED，不为变绿改验收。

## 状态

- 已落地：纯函数内核、负控自测、百万聚合压测、任务台账、顶层设计。
- 未落地：世界权威接线、阈值标定、三处留痕适配、对账报告（见台账 ECON-03~11）。
