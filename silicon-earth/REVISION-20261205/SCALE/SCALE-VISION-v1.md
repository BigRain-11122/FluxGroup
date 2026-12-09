# 硅基世界 · 规模愿景总览 v1（2026-12-06）

> CEO 目标：碾压 Steam 头部榜单、好评率 95% 以上、全球几十万玩家同时在线。
> 本件把 S1–S5 五份研究收口成可执行判断；裁决正身=`DECISIONS.md` D26/D27。
> 结论先行：**这是可以立的北极星，但不是当前可承诺的交付**。当前 S0 BLOCK，S1–S5 全 NOT ASSESSED，95% 好评门未完成校准。

## 一 五份研究正身

| 报告 | 路径 | 核心结论 |
|---|---|---|
| S1 分片架构 | `REVISION-20261205/SCALE/S1-SHARDED-ARCH.md` | 现成轮子够用：etcd 52.7k Apache、NATS 21.3k Apache、Kafka 34.4k、Socket.IO 63.3k MIT、Agones 7.1k；缺的是"把 Python 确定性世界核包进每片单写者壳"这一层，采购解决不了 |
| S2 95% 质量门 | `SCALE/S2-95-QUALITY-BARS.md` | Steam 对标（Stardew 98/398,841、Terraria 97/607,041、Palworld 95/191,286、Valheim 94、Vampire Survivors 98、RimWorld 97）+ 10 门；全部产品侧门 NOT ASSESSED |
| S3 CCU 阶梯 | `SCALE/S3-CCU-LADDER.md` | S0 BLOCK；S1–S5 NOT ASSESSED；所有成本数字按【实测/公开基准/内部估算/NOT ASSESSED】标注；禁止把估算写成实测 |
| S4 在线接口 | `SCALE/S4-ONLINE-RUNTIME-INTERFACE.md` | 命令幂等键、重连、fencing、跨片顺序、签名快照、客户端只读、观测审计字段的数据结构与状态机草案 |
| S5 运营/反作弊 | `SCALE/S5-OPS-ANTICHEAT-COMPLIANCE.md` | 无托管高星反作弊轮；可信根=服务端权威 + 不可篡改审计；预商业化轻量、商业化触发全检 |

## 二 科学裁决

1. **目标成立**：作为北极星，不接受"做不到所以别想"。
2. **当前做不到**：无 netcode/后端/分片/运维，T 门 BLOCK，A1–A10 7 MISSING/3 NOT_ASSESSED，day685 与 people 数据缺，所有 CCU/性能未测。口号不能替代证据。
3. **架构方向**：单写者升级为**每分片单写者 + lease/fencing**，跨片事件带签名，客户端只读快照；D22 的 M1 验证切片不作废，S0 必须先过。
4. **95% 好评**：保持北极星，按 D27 把三个未校准数字（refund<2%、D7≥25%、crash-free 99.9%）标为 NOT ACTIVE；严重 bug 0、真金红线、账号安全事件止损继续硬门。
5. **现成轮子**：用 etcd/NATS/Kafka/Socket.IO/Agones；禁无单调 fencing 的 Redis Redlock、Redpanda(BSL)、CockroachDB 专有化、AGPL 组件；许可法务仍 NOT ASSESSED。
6. **契约缺口**：`world.schema.json` 缺 owner/fence_epoch/src_shard/signature，事件 ID `E%04d` 多片必撞；这些是 S1 实现前置，不能跳过 M1 直接改。

## 三 CCU 阶梯（当前状态）

| 阶段 | 含义 | 当前 |
|---|---|---|
| S0 | 单机可玩：A1–A10 全绿 + T 门可构建 + DIRECTOR-REVIEW PASS | **BLOCK** |
| S1 | 100 CCU 稳定、幂等、重连、快照签名 | NOT ASSESSED |
| S2 | 1,000 CCU、分片单写者、p95 延迟 | NOT ASSESSED |
| S3 | 10,000 CCU、扩缩容、成本/玩家 | NOT ASSESSED |
| S4 | 100,000 CCU、全球部署、99.9% 可用性 | NOT ASSESSED |
| S5 | 500,000 CCU、头部榜单级并发 | NOT ASSESSED |

唯一实测锚点：day573 事件流 573 行 / 204,557 B / 357 B·条⁻¹；九区结算 1,272 B；数据目录 206,096 B。其余公开基准均带来源，不冒充我们已达成。

## 四 下一步（按依赖，不许跳）

1. **解锁 S0**：T 门（团结编译/实机截图）、A1–A10 正式回执、day685/people 数据恢复或明确不可恢复证明。
2. **事件契约扩展**：owner/fence_epoch/src_shard/signature + 片维度事件 ID，先做 schema 草案与兼容策略，不破坏现有 63 组单测。
3. **100 CCU spike**：etcd lease/fencing + NATS 事件 + Socket.IO 命令通道 + 只读快照验签；目标不是规模，是证明"同一动作只结算一次"。
4. **校准质量门**：把 D27 的 NOT ACTIVE 门接上遥测与样本窗，再决定能否进入 S1 阻断判定。
5. **成本与反作弊 MVP**：先做服务端权威 + 审计链 + 账号安全 runbook；商业化触发前不全检。

## 五 一句话

**几十万同时在线是方向，不是当前交付；今天必须把 S0 打通，再用每片单写者 + 事件溯源 + 只读快照去证明 100 CCU 的"只结算一次"，然后才谈 1k/10k/100k/500k。任何用愿景跳过这一步的做法都判负。**
