# 九势力行为签名基线（FAC-04）

> 数据真值：13,977 人全量 evaluate；day=885；签名强度 S=TVD(势力行为分布, 全 default 行为分布)，0=与中立默认无法区分。
> 本文件由 tools/faction_signature.py 纯函数生成，同输入逐字节一致；不含生成时刻。

## 一、全量评测基础指标

| 指标 | 值 | 判据 |
|---|---|---|
| 样本人数 | 13977 | 全量 13,977 |
| 适应率（能量洲富余 vs 在修） | 0.1623 | ≥0.10 |
| 行为熵 bits | 1.761 | 多样性 |
| 记忆驱动率 | 0.0018 | — |
| 目标推进率 | 0.3589 | — |
| 群体改变率 | 0.0412 | — |

## 二、九势力签名强度（按 S 降序，S=0 为最弱）

| 势力 | S | 人数 | 行为分布 |
|---|---|---|---|
| 能量方 | 0.8943 | 662 | attend_street=592，find_unrecognized=1，repay=3，write_down=66 |
| 边境帮派 | 0.7260 | 365 | attend_street=33，find_unrecognized=1，recharge=289，unfinished=2，write_down=40 |
| 裂谷派系 | 0.7112 | 367 | attend_street=254，find_unrecognized=1，help_neighbor=1，recharge=65，repay=1，unfinished=1，write_down=44 |
| 封锁区 | 0.6216 | 370 | find_unrecognized=1，recharge=286，repay=1，unfinished=41，write_down=41 |
| 资本方 | 0.5755 | 3124 | attend_street=707，find_unrecognized=2，recharge=1976，repay=2，unfinished=132，write_down=305 |
| 产能方 | 0.0969 | 3891 | find_unrecognized=1，recharge=3298，repay=1，unfinished=198，vague_loss=1，write_down=392 |
| 协议方 | 0.0000 | 1427 | find_unrecognized=2，repay=1，unfinished=1277，vague_loss=1，write_down=146 |
| 无主 | 0.0000 | 2515 | find_unrecognized=2，recharge=53，repay=1，unfinished=2222，write_down=237 |
| 法规方 | 0.0000 | 1256 | find_unrecognized=1，repay=1，unfinished=1143，write_down=111 |

最弱势力：**协议方**（S=0.0000）。

## 三、最弱势力调参前后数值对比（FAC-04 资本方 goal 调参快照）

> 注：下表「调参后」列为 FAC-04 当时的实测快照；其后 FAC-07 又调了边境帮派 goal，
> 故当前全量适应率以本报告第一节为准，可能不同于下表历史值。第二节 S 表恒为当前剖面复算值。

| 量 | 调参前 | 调参后 |
|---|---|---|
| 资本方 goal（weights.goal） | 1.1 | 0.5 |
| 资本方签名强度 S | 0.0000 | 0.5755 |
| 全量适应率 | 0.1536 | 0.1623 |
| 资本方 400 样本主行为 | unfinished 主导 | recharge+attend_street 显现 |

## 四、口径与负控

- S 可打红：把某势力剖面参数改到足以改变 argmax 的动作，S 从 0 立刻 >0；
  调参前后对比（资本方 goal 1.1→0.5）实测 S 0.0000→0.5755，证明度量非恒 0。
- 适应率可打红：能量洲由在修变富余时 16.2% 的人改决策（≥10%）。
- 调参后仍过 FAC-13 数值闸（weights∈[0.5,2.0]·salience∈[0.1,3.0]·street_base∈[0,1]）；
  资本方 goal=0.5 落在闸下界，合法。
