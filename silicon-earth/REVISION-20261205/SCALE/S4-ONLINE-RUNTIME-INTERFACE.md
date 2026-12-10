# S4 · 在线世界运行时接口设计（2026-12-06）

> 席位：S4 在线接口席（job 24，`silicon-earth/docs/STATUS.md` 新北极星车道）。
> 授权性质：**只做设计报告**。不写实现代码、不改 `CONTRACTS/`、不改任何既有契约或模块写集。
> 状态：本文所有接口名、字段、枚举、状态机均为**草案**（标注 `draft`）；没有服务端、没有 netcode、没有压测、没有实机联调。
> **不声称可运行**：S1–S5 阶段门一律 NOT ASSESSED，本文不构成任何验收回执。
> 依据：`DECISIONS.md` D2/D3/D7/D8/D10/D15/D22/D25/D26；`silicon-earth/world/ugc/REVISION-20261205/{W1,W2,W3,RUNTIME-DATA-RECOVERY,ENGINE-INTERFACE}.md`；
> `CONTRACTS/world.schema.json` 1.4；`modules/m-w2-clock/engine.py`、`m-w3-settle/settle.py`、`m-p1-resident/src/memory.py`、`m-f2-service/src/region_view.py`（只读）。

---

## 0 结论速览

| 问题 | 本文给出的设计口径 |
|---|---|
| 玩家命令如何不写重复 | 客户端生成稳定 `commandId`；服务端去重键 `(realmId, principalId, commandId)`；**去重标记与生效事件在同一片原子提交**；同键同载荷回原回执，同键异载荷 409。 |
| 断线/重连如何补偿 | 服务端是唯一权威；在途命令由分片决定完成或中止并留回执；客户端只重发**意图（commandId）**，从 `lastAppliedCursor` 拉 delta 或整快照；本地乐观态只做显示，不写世界。 |
| 跨片事件如何排序 | 片内 `shardSeq` 全序；跨片用向量时钟 + `causes` 做因果偏序；独立事件用稳定展示序 `(day, shardId, shardSeq, eventId)`；**没有全局单一可变时钟**。 |
| 快照如何可信 | 不可变、内容寻址、`snapshotId = digest(manifest)`；`cursor` 为向量 + 世界 `day/seq`；签名覆盖 manifest 规范字节；链到 `parentSnapshotId`；客户端先验签再验摘要再验游标单调。 |
| 客户端如何绝不写世界 | 只有命令入口；作品只交参数与内容摘要；`weights/effects/affects/memory/state/state.json` 一律世界侧派生；无写凭证；命令/回执/审计全留痕。 |
| 观测与审计 | 全链路 `traceId/commandId/shardId/leaseEpoch/eventId/vc/cursor/digest/decision/reason.chain/timings`；只追加、摘要成链；指标按 D26 §5 目标列示但**未实测=NOT ASSESSED**。 |

**一句话**：把现有离线链「事件流 → 派生记忆 → 结算 → 只读区域视图」原样升级为**分片权威 + 去重命令 + 签名只读快照**，不改造世界语义，不给客户端开写口。

---

## 1 对齐基线（硬约束继承表）

| 裁决 | 原始约束 | 本设计的继承方式 |
|---|---|---|
| **D2** | `events.jsonl/time.json/state.json/memory.json` 不进 git，是运行时/派生物 | 在线运行态只存在权威存储与快照服务；git 只放代码、契约、设计报告与判据。快照摘要可入回执，但**快照内容与世界状态不进 git**。 |
| **D3** | 单机单 writer；其他进程只读 | 升级为 D26 的**每分片单 writer**；未落地远端租约与 fencing 前，禁止任何第二权威进程（承 D7/D8）。 |
| **D7** | 无远端租约/fencing 前不建 worktree、不开第二推进会话 | 本文的 lease/fencing 状态机（§7.2）是**前置条件**；在它落地并有证据前，在线链不得从「设计」转「运行」。 |
| **D8** | 远端租约 + `(owner, lease_epoch)` fencing + 事件 ID 带节点维度 | `ShardEvent.producedBy{shardId,writerInstance,leaseEpoch}` 与写前 fencing 比对直接继承；事件 ID 全局唯一且带片维度。 |
| **D10** | 玩家是外来者，动作记 `by:"player"`，不造户籍、不写玩家记忆 | 命令主体系外部 `principalId`，**不得携带 P 号**；落事件时保留 `by:"player"`，`actors` 只放真实居民；被帮者记忆由世界派生，玩家无记忆条目。 |
| **D15** | Work / Placement / Adoption 三分；作者只提参数、包禁 `effects/affects`；评审≠采用；采用即锁版；证据绑内容 | 命令载荷只带 `workId/version/digest/params/channels`；`adoption` 只能由世界规则写；`Placement.locked{version,digest}` 不可由客户端改；所有证据携带 `contentDigest`。 |
| **D22** | M1 = P0–P5 + A1–A10 是必经验证切片，不因新愿景作废 | 在线接口不替代 A1–A10；S0/S1 门必须先有 M1 证据；day685 缺失事实不掩盖。 |
| **D25** | day573 为真实快照，day685 ABSENT，禁止造 day1 | 本文所有 `day/seq` 语义以真实快照为界；不生成历史、不把 day573 冒充当前世界。 |
| **D26** | 每片单写者 + lease/fencing；跨片签名事件与只读快照；渲染端只读；CCU 每门需实测；95% 好评是可机检质量门 | 本文是 D26 §2 的接口展开；§14 把接口映射到 S1/S2 门，全部标 NOT ASSESSED；不跳门。 |

---

## 2 现有离线链（事实面，只读，不修改）

| 层 | 现状文件/程序 | 现状形状 | 在线升级点（仅设计） |
|---|---|---|---|
| 时钟 | `m-w2-clock/data/time.json` | `{"version":"1.x","day":573,"seq":573}` | `day/seq` 进入快照 `cursor`；世界日不是墙钟。 |
| 事件流 | `m-w2-clock/data/events.jsonl` | `E####` 行；`day/region_id/type/text/actors/causes/by/weights/witnesses` | 每事件增 `shardId/shardSeq/vc/producedBy/eventDigest`；原字段语义不变。 |
| 崩溃闸 | `engine.py` | `days_in()` 循环前 + 写前二次核；append 后 fsync，`time.json` 最后原子写 | 在线等价物=去重键与生效事件同事务；重放不产生第二次效果。 |
| 记忆 | `m-p1-resident/src/memory.py` | `M####{person_id,day,kind∈given/taken/kept/lost,text,event_id,unrecognized}`；纯函数派生 | 事件 → 记忆仍是世界侧派生；命令不能写记忆。 |
| 结算 | `m-w3-settle/settle.py` | `compute()` 纯函数：`regions+baseline+bands+events → positivity/state/events`；状态带由数值推导 | 结算在片内按已提交事件确定；`settleRulesDigest` 进快照。 |
| 只读视图 | `m-f2-service/src/region_view.py` | `schema_version/day/seq/regions`；导出前重读 `time.json`/`state.json` 字节并核对事件数，不一致即拒绝 | 这就是只读快照的原型：冻结读 → 一致性核 → 输出；在线版加版本、游标、签名。 |
| 采用链 | W2 `pkg-check/world-run/session` | digest 绑内容；禁 `effects/affects`；两次回放逐字节一致；A5–A10 草案 | 命令预检、确定性回放、重连脚本三处可借鉴，详见 §13。 |

**事实边界**：day573 事件/时钟恢复成功；day685 事件流、`people.json`、`memory.json`、`bonds.json` 缺（D25）。本文不补造、不推进世界、不调用 `cli.py merge`。

---

## 3 总体拓扑与不变量

```
                    ┌──────────────────────────────────────────────┐
                    │ 团结客户端（只读世界）                        │
                    │  本地 prediction / UI cache：显示用，不落世界 │
                    └──────┬──────────────────────────▲─────────────┘
       command envelope    │                          │ signed snapshot / delta / receipt
       (intent only)       ▼                          │
                    ┌──────────────┐          ┌───────┴────────────┐
                    │ 网关/命令路由 │          │ 快照服务（只读）    │
                    │ 去重预检      │          │ freeze→digest→sign │
                    └──────┬───────┘          └───────▲────────────┘
                           │ route by shard                  │ frozen read
       ┌───────────────────┼───────────────────┐             │
       ▼                   ▼                   ▼             │
 ┌───────────┐       ┌───────────┐       ┌───────────┐        │
 │ 片 A 权威 │       │ 片 B 权威 │       │ 片 N 权威 │        │
 │ lease/epoch│      │ lease/epoch│      │ lease/epoch│       │
 │ 单 writer  │      │ 单 writer  │      │ 单 writer  │        │
 └─────┬─────┘       └─────┬─────┘       └─────┬─────┘        │
       │ event+vc           │ event+vc           │              │
       └────────► 跨片事件总线（签名 / outbox / 重放) ──────────┘
                           │
                    ┌──────▼────────────────────────────┐
                    │ 派生：memory / settlement / region │
                    │ 纯函数 + rulesDigest，可复算       │
                    └─────────────────────────────────────┘
```

**不变量（设计必须保持，验收必须逐条机检）**

| ID | 不变量 |
|---|---|
| I1 | 每片同一时刻至多一个持有有效 `leaseEpoch` 的 writer；旧 epoch 的写一律 FENCED_REJECT。 |
| I2 | 同一 `commandId` 在世界里最多产生一份效果；去重标记与效果同片原子提交。 |
| I3 | 客户端不得直接写事件、记忆、结算、采用、落位或任何世界文件/库；只有命令入口。 |
| I4 | 事件一旦提交不可变；修订只能追加新事件并以 `causes` 指回。 |
| I5 | 跨片只传带签名的事件；接收片验签、验因果、验重复后才可派生。 |
| I6 | 快照是不可变一致割；发布前一致性核不通过就不签名、不发布。 |
| I7 | 所有派生（记忆/结算/采用）是规则 + 事件的函数；同输入同输出（W2 双回放逐字节一致口径）。 |
| I8 | 玩家身份外来：`by:"player"`，不造 P 号，不写玩家记忆（D10）。 |
| I9 | 作品只带参数；`effects/affects/adoption` 不由客户端给（D15）。 |
| I10 | 任何阶段门无证据即 NOT ASSESSED，不用本文绕过 D22/D26 停线条件。 |

---

## 4 标识与命名空间（草案）

| 名称 | 形状（draft） | 规则 |
|---|---|---|
| `realmId` | `rl_<opaque>` | 世界实例；不同 realm 的去重域与快照链隔离。 |
| `shardId` | `sh_<region或域>_<index>` | 分片单位建议按区域/世界域（D26），不按玩家；与 `region_id=R\d{2,}` 建立显式映射表，**映射本身由世界侧维护**。 |
| `principalId` | `pl_<opaque>` | 玩家外部身份；**不是** `P\d{4,}`，不进户籍表。 |
| `sessionId` | `ss_<opaque>` | 一次连续在线会话；重连保留同一 `sessionId`，重开游戏换新。 |
| `commandId` | ULID/UUIDv4，客户端生成 | 全链路稳定；重试、断线重发不得更换。 |
| `idempotencyKey` | `sha256(canonical({realmId,principalId,commandId}))` | 服务端去重键；与载荷摘要分开存。 |
| `payloadDigest` | `sha256(canonical(payload))` | 同键异摘要必须 409，不能静默改效果。 |
| `eventId` | `E<全局递增>` | 兼容 `CONTRACTS/world.schema.json` 的 `^E\d{4,}$`；全局唯一由片内 writer 分配时带片前缀内码，避免两片撞号（D8 节点维度）。 |
| `shardSeq` | 整数，片内严格 +1 | 片内全序；事件 ID 与 shardSeq 一一对应。 |
| `vc` | `{shardId: shardSeq, ...}` | 事件发出时的因果向量；跨片偏序依据。 |
| `cursor` | `{realm, day, seq, shards:{...}, eventDigestChainLast}` | 全局读位置；`day/seq` 承 `time.json`。 |
| `snapshotId` | `sha256(canonical(manifest))` | 内容寻址；同 id 必同字节。 |
| `leaseEpoch` | 单调递增整数 | 与 `writerInstance` 绑定；写前 fencing 比对。 |

> 所有具体字符串格式均为**草案**，需独立契约裁决；本文不修改 `CONTRACTS/`。

---

## 5 接口面（draft：语义定义，非实现）

| # | 接口（draft 名） | 输入要点 | 输出要点 | 失败语义 |
|---|---|---|---|---|
| C1 | `submitCommand` | `CommandEnvelope`；客户端仅给意图与参数 | `CommandReceipt`（含 `status/commandId/eventIds/cursorAfter/dedupeHit`） | `REJECTED` 预检失败；`CONFLICT` 同键异载荷；`FENCED` 路由到旧 epoch → 重路由 |
| C2 | `getCommandReceipt` | `commandId` 或 `idempotencyKey` | 同一份权威回执，含 `appliedAt`、`eventIds`、`reason.chain` | 未到去重保留期返回 `EXPIRED`，需按新 `commandId` 重提（不自动重放） |
| C3 | `getEvents` | `cursor`、`shardId?`、`vc?` | 按片内序 + 因果就绪的事件批；带 `nextCursor` 与 `eventDigest` | 游标不在保留窗 → 指示走 C4 快照 |
| C4 | `getSnapshot` | `snapshotId` 或 `cursor` | `SnapshotEnvelope` + manifest + 工件引用 | 验签/摘要/游标不连续 → 客户端拒绝并告警，不降级显示 |
| C5 | `resumeSession` | `ResumeRequest`（`lastAppliedCursor`、`lastAckedCommandIds`、本地挂起 commandId 列表） | `ResumeResponse`：`SNAPSHOT`/`DELTA`/`NONE` + 回执补发 + 冲突列表 | 身份/会话不匹配 → `REAUTH` |
| C6 | `getWorldAudit` | `traceId/commandId/eventId` 范围 | 只追加审计记录与摘要链位置 | 审计域外查询拒绝 |

**公共响应头/字段（每条响应都带）**：`traceId`、`spanId`、`serverCursor`、`serverDay`、`schemaVersion`、`rulesDigest`、`serverDigest`、`latencyBreakdown`、`resultCode`。
**公共禁止**：任何 C1–C6 都不接受 `weights`、`effects`、`affects`、`memory`、`state`、`positivity`、`adoption.status`、`placement.locked` 的客户端赋值；出现即 `REJECTED` 并记审计。

---

## 6 数据结构草案（字段表；示意，不是契约）

### 6.1 `CommandEnvelope/1-draft`

| 字段 | 类型 | 来源 | 约束/用途 |
|---|---|---|---|
| `schema` | string | 客户端 | 固定 `flux.command/1-draft`；版本不匹配拒收 |
| `commandId` | ULID | 客户端 | 重试/重连不变；去重核心 |
| `idempotencyKey` | digest | 客户端或网关计算 | 与 §4 公式一致；不一致 `REJECTED` |
| `realmId` / `principalId` / `sessionId` | string | 客户端 | `principalId` 非 P 号（D10） |
| `clientSeq` | integer | 客户端 | 每会话 +1，仅用于缺口检测，不作权威序号 |
| `op` | enum draft | 客户端 | `player.help / player.ask / player.mark / ugc.publish / placement.create / placement.upgrade / work.trial.feedback`；新增需裁决 |
| `target` | object | 客户端 | `regionId?` / `shardHint?` / `workId?` / `placementId?`；**路由以世界侧为准** |
| `payload` | object | 客户端 | 只有参数：`params.values`、不可变 `workId/version/digest`、通道引用；禁 `effects/affects`（D15/W2） |
| `payloadDigest` | digest | 客户端 | 同键异摘要 → `CONFLICT` |
| `issuedAt` | timestamp | 客户端 | 仅可观测，**不可信**，不参与权威排序 |
| `clientCaps` | object | 客户端 | schema/渲染能力；不参与世界语义 |

### 6.2 `CommandReceipt/1-draft`

| 字段 | 类型 | 说明 |
|---|---|---|
| `schema` / `commandId` / `idempotencyKey` / `payloadDigest` | — | 与原命令一一绑定 |
| `status` | enum | `RECEIVED/VALIDATED/ROUTED/QUEUED/APPLIED/DERIVED/SNAPSHOTTED/ACKED/DUPLICATE/CONFLICT/REJECTED/FENCED/PARTIAL/EXPIRED` |
| `shardId` / `leaseEpoch` | — | 生效片与 fencing 证据 |
| `eventIds` / `shardSeqs` | array | 本次命令产生的事件（零效果也必须给出空数组与原因） |
| `cursorBefore` / `cursorAfter` | cursor | 生效前后读位置 |
| `decision` / `reason.chain` | string/array | 世界侧判定与可追溯理由（承 D16 A8） |
| `dedupeHit` / `retryCount` | bool/int | 审计与指标 |
| `createdAt` / `appliedAt` | timestamp | 服务端时间 |
| `receiptDigest` | digest | 回执自身摘要，便于审计链 |

### 6.3 `ShardEvent/1-draft`（兼容现有 `event` 语义）

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` / `day` / `region_id` / `type` / `text` / `actors` / `causes` / `by` / `weights` / `witnesses` | 现有字段 | 语义与 `world.schema.json` 1.4 **完全一致**，不改含义 |
| `shardId` / `shardSeq` | — | 片内全序；writer 唯一分配 |
| `vc` | map | 发出时因果向量 |
| `sourceCommandId` / `sourcePayloadDigest` | — | 玩家命令来源；居民自主事件为 `null`/`world` |
| `producedBy` | `{shardId,writerInstance,leaseEpoch}` | D8 节点维度与 fencing 证据 |
| `eventDigest` | digest | 规范字节摘要；跨片签名覆盖它 |
| `crossShard` | bool | 是否进入跨片总线 |
| `signature` / `signerKeyId` | — | 仅跨片事件必填；片内事件由事件流与摘要保证 |

**保持 D10**：玩家事件 `by:"player"`、`actors` 只放真实居民；`sourcePayloadDigest` 不写入玩家户籍/记忆。

### 6.4 `MemoryRecord/1-draft` 与 `RegionSettlement/1-draft`

- `MemoryRecord`：沿用 `M####{person_id,day,kind,text,event_id,unrecognized}`；追加 `derivedFromEventDigest`、`rulesDigest`、`shardId`。**玩家没有 MemoryRecord**。
- `RegionSettlement`：沿用 `state.json{version,day,regions[{id,name,positivity,state,events}]}`；追加 `shardId`、`appliedVC`、`settleRulesDigest`。状态带仍由 positivity 推导，禁止手填。

### 6.5 `SnapshotManifest/1-draft` 与 `SnapshotEnvelope/1-draft`

| 字段 | 说明 |
|---|---|
| `schema` / `snapshotId` / `version` | `flux.snapshot/1-draft`；`version` 片内单调；`snapshotId=digest(manifest)` |
| `realmId` / `parentSnapshotId` | 链到前一版；首版 `null` |
| `cursor` | `{day,seq,shards:{...},eventDigestChainLast}` |
| `artifacts[]` | `[{name, digest, bytes, schema}]`：事件截面、记忆截面、结算截面、区域视图、可选渲染摘要 |
| `rulesDigest` / `cameraDigest` | 规则集与机位摘要（后者沿用 `sha256:db601ffa…` 口径，不在本席改动） |
| `frozenAt` / `publishedAt` / `signerKeyId` | 时间证据；签名者标识 |
| `signature` | `sign(canonical(manifest 去 signature 字段))`；算法候选 Ed25519，**最终由 S5 安全席裁决** |
| `day685Boundary` | 若快照源自 day573，必须写 `ABSENT: not reconstructed, not asserted`（承 W2/D25） |

`SnapshotEnvelope = {manifest, artifacts 引用, signature}`。工件不可变；快照只发布**已冻结且一致性核通过**的读。

### 6.6 `ResumeRequest` / `ResumeResponse` / `AuditRecord`

| 结构 | 关键字段 |
|---|---|
| `ResumeRequest/1-draft` | `sessionId/principalId/lastAppliedCursor/lastAckedCommandIds/pendingCommandIds[]/clientSchemaVersion`；**只含命令 ID，不含效果** |
| `ResumeResponse/1-draft` | `resumeMode∈SNAPSHOT/DELTA/NONE`、`snapshotEnvelope?`、`events?`、`replayedCommandIds[]`、`conflictingCommandIds[]`、`serverCursor`、`dedupeHorizon` |
| `AuditRecord/1-draft` | `traceId/spanId/sessionId/principalId/commandId/idempotencyKey/shardId/leaseEpoch/eventIds/vc/cursorBefore/cursorAfter/actor∈{player,resident,world,system}/op/decision/reason.chain/requestDigest/responseDigest/dedupeHit/retryCount/timing{preflight,route,apply,derive,publish}/resultCode/chainPrev/chainDigest/signerKeyId` |

---

## 7 状态机（草案；ASCII 表示）

### 7.1 命令生命周期（一次效果）

```
SUBMITTED → PREFLIGHT(鉴权/schema/digest/禁字段)
   ├─ 不合法 ─────────────────────────────→ REJECTED(终态，留回执)
   ├─ 同键同载荷 ─────────────────────────→ DUPLICATE(终态，回原回执，不生效)
   ├─ 同键异载荷 ─────────────────────────→ CONFLICT(409，终态)
   └─ 新命令 → ROUTED → QUEUED(shard) → APPLIED
                                          │  原子：事件落盘 + 去重标记 + 回执
                                          ▼
                                      DERIVED(memory/settle)
                                          ▼
                                   SNAPSHOT_PENDING → ACKED(终态)
异常分支：FENCED(路由撞旧 epoch)→重新路由；EXPIRED(超出去重保留窗)→需新 commandId；
         PARTIAL(跨片 saga 未齐)→保持 pending 回执，补齐后转 ACKED；
         ABORT(世界侧决定不生效)→写零效果事件/拒绝事件 + reason.chain，仍回执。
```

**"只一次效果"的证明口径**：传输至少一次；`APPLIED` 时片内事务同时写事件、去重标记和回执；重放命中 `DUPLICATE` 直接回原回执。跨片命令由每片各自用同一 `commandId` 去重，协调者只在所有参与片都 `APPLIED` 后才发 `ACKED`；补偿是带 `causes` 的新命令，不是偷偷回滚。

### 7.2 分片权威租约 / fencing

```
UNCLAIMED → LEASE_REQUESTED → LEASED(epoch=e, owner=o) → ACTIVE
ACTIVE --heartbeat(≤leaseTTL)---------------------------> ACTIVE
ACTIVE --心跳超时/主动交还/被抢占----------------------> SUSPENDED → REVOKED(e 退役) → UNCLAIMED
旧 writer 在 REVOKED 之后的任何写 ─────────────────────→ FENCED_REJECT（不进事件流）
```
写路径每次 compare：`leaseEpoch == 当前有效 epoch` 才允许追加；事件携带 `producedBy.leaseEpoch`。这是 D7/D8 解禁多权威的**前置门**，未实现前不得宣称支持多 writer。

### 7.3 会话 / 重连补偿

```
OFFLINE → HANDSHAKE(鉴权) → SYNC_DECIDE
   ├─ 游标在保留窗且缺口小 → DELTA_SYNC → CATCH_UP → ONLINE
   ├─ 游标过期/验签失败/分叉 → SNAPSHOT_SYNC → CATCH_UP → ONLINE
   └─ 身份不符 → REAUTH
ONLINE --掉线--> SUSPENDED(只缓存 commandId 与意图) → OFFLINE
任意步验签/摘要失败 → QUARANTINE → HANDSHAKE（不降级显示旧世界）
```
补偿规则：服务端决定在途命令的完成/中止；客户端重发同一 `commandId` 只会取回原回执；`pendingCommandIds[]` 让服务端补发回执；本地 UI 的乐观态按权威 `cursorAfter` 覆盖，**从不回写**。

### 7.4 跨片事件

```
CREATED → SIGNED → OUTBOX → IN_FLIGHT → DELIVERED → VERIFIED → BUFFERED(vc 未满足)
   → APPLIED(派生) → VISIBLE_IN_SNAPSHOT
失败：BAD_SIGNATURE → QUARANTINE；DUPLICATE → 丢弃并按原 eventId 记账；
     因果缺片 → BUFFERED 重试；超期 → DLQ + 审计告警（不得静默补造）
```

### 7.5 快照发布

```
BUILD_START → FROZEN_READ(事件/记忆/结算/区域视图同一割)
   → CONSISTENCY_CHECK(重读字节 + day/seq/事件数/计数一致，承 region_view.py)
   → DERIVE_ARTIFACTS → DIGEST → SIGN → PUBLISH → SUPERSEDED
失败：CONSISTENCY_CHECK 不过 → ABORT（不签名、不发布）；
     同 version 不同 snapshotId → FORK_ALERT（客户端停显并上报）
```

---

## 8 关键时序（设计语义）

### 8.1 首次提交
客户端生成 `commandId` 与 `payloadDigest` → C1 → 预检（schema、禁字段、digest 绑定、D10/D15 身份规则）→ 路由到片 → fencing 校验 → 原子 `APPLIED`（事件 + 去重 + 回执）→ 派生记忆/结算 → 快照发布 → `ACKED` 带 `cursorAfter` 与 `eventIds`。客户端只显示返回值。

### 8.2 重复提交 / Ack 丢失
客户端未收到回执，用**同一** `commandId` 重发：命中 `DUPLICATE` → 返回原 `CommandReceipt`（含原 `eventIds/leaseEpoch/cursorAfter`），世界不多一条事件、不多一次结算。若首提实际未生效，则按正常路径首次生效。若载荷被改，返回 `CONFLICT`，防"同键换内容"绕过。

### 8.3 断线补偿
重连 → C5 带 `lastAppliedCursor` + `lastAckedCommandIds` + `pendingCommandIds` → 服务端决定 `DELTA_SYNC` 或 `SNAPSHOT_SYNC` → 补发回执、按因果就绪推事件 → 客户端验签/验摘要/验游标单调 → 覆盖本地显示态。缺口中的命令由 `commandId` 恢复，不靠客户端重算世界。

### 8.4 跨片事件可见
片 A 提交事件（`vc{A:n}`、`causes`）→ 签名进 outbox → 片 B 验签、验 `vc` 依赖满足、验未重复 → 才派生 B 侧记忆/结算 → 新快照的 `cursor` 反映 `appliedVC`。顺序不满足时 B 缓冲，不提前显示。

---

## 9 跨片事件顺序规则（R1–R5）

- **R1 片内全序**：每片唯一 writer 按 `shardSeq=1,2,3…` 追加；事件 ID 与 `shardSeq` 一一对应。
- **R2 因果偏序**：事件带 `vc` 与 `causes`；接收片仅在 `appliedVC[s] ≥ cause.seq`（对每条依赖）时方可应用，否则 `BUFFERED`。
- **R3 稳定展示序**：彼此独立的事件在快照中按 `(day, shardId, shardSeq, eventId)` 排定；这是**展示序**，不是改写权威顺序。
- **R4 无全局标量大钟**：`cursor` 是向量；墙钟 `issuedAt` 不参与排序；`day/seq` 承世界时钟，不参与跨片并发裁决。
- **R5 一致割**：快照只包含所有依赖都已应用的事件；不允许"看到果看不到因"。客户端若发现 `cursor` 不被快照 frontier 支配，必须请求增量而非自行推断。

---

## 10 快照版本 / 游标 / 签名

1. **版本**：`version` 每 realm 单调递增；快照不可变；新快照链到 `parentSnapshotId`。
2. **游标**：`cursor={day,seq,shards:{shardId:shardSeq},eventDigestChainLast}`；`day/seq` 与 `time.json` 同源；`eventDigestChainLast` 用于检测事件流回退/分叉。
3. **签名**：`signature = sign(canonical(manifest 去掉 signature))`；覆盖 `snapshotId/version/cursor/artifacts digest/rulesDigest/parentSnapshotId/frozenAt/signerKeyId`。算法候选 Ed25519，密钥轮换与 pin 由 S5 裁决，**本席不选定、不声称安全已验**。
4. **客户端校验顺序**：验签 → 验 `snapshotId == digest(manifest)` → 逐工件验摘要 → 验 schemaVersion → 验 `parentSnapshotId` 链 → 验 `cursor` 相对本地单调。任一失败：拒绝、告警、停留上一份可信快照。
5. **一致性核（承 `region_view.py`）**：冻结读后重读 `time/state` 字节并核对事件数与 `day/seq`；不一致则 `ABORT`，不签、不发。
6. **保留窗**：delta 与 dedupe 的保留期是容量/成本参数（草案 ≥7 天），**须由 S3 成本席与 S5 运维席定案**；窗口外一律走整快照，不静默重放。

---

## 11 客户端绝不写世界（硬边界）

| 允许 | 禁止 |
|---|---|
| 发送 `CommandEnvelope`（意图 + 参数 + 摘要） | 直接写 `events.jsonl/time.json/state.json/memory.json/bonds.json` 或任何权威库 |
| 本地 UI prediction / 缓存快照 | 把 prediction 结果回传为世界事实 |
| 提交不可变作品包（内容寻址）及其参数 | 在包内给 `effects/affects` 或指定 `weights/positivity/adoption` |
| 请求试用/反馈命令 | 自己写 `review.status=pass` 或 `adoption.status=adopted`（D15 评审≠采用） |
| 请求落位/升级 | 改 `Placement.locked{version,digest}` 或绕过占用/净空校验（D21） |
| 验证签名并只读显示 | 持有世界写凭证或直连分片写端口 |

**执行保障（设计层）**：网关拒收禁字段并记 `AuditRecord`；世界侧不出写凭证；`by:"player"` 只留在事件流与他人记忆（D10）；采用规则只在世界侧运行（D15/W2 `adopt.js` 口径）；所有命令与回执可追溯到 `principalId`/`traceId`。

---

## 12 观测与审计字段

**必带追踪字段**：`traceId`、`spanId`、`sessionId`、`principalId`、`commandId`、`idempotencyKey`、`shardId`、`leaseEpoch`、`eventIds`、`shardSeq`、`vc`、`cursorBefore/After`、`snapshotId`、`payloadDigest/eventDigest/receiptDigest`、`decision`、`reason.chain`、`dedupeHit`、`retryCount`、`actor`（`player/resident/world/system`）、`resultCode`。

**时延分段**：`preflight → route → apply → derive → publish`；累加为端到端；客户端可附 `clientObserved`（仅诊断）。

**指标（目标来自 D26 §5，全部 NOT ASSESSED）**：命令 p50/p95/p99；去重命中率；重复效果计数（目标 0）；跨片事件投递延迟 p95；快照发布滞后；签名验证失败数；fenced writer 次数；重连 delta/snapshot 比例；派生复算分叉数（目标 0）；crash-free sessions（目标 ≥99.9%）。**没有实测，不写达标。**

**审计存储**：只追加、摘要成链（`chainPrev/chainDigest`），与事件流同源但独立；保留期与查询权限由 S5 裁决；审计记录不得被命令删除或改写。

---

## 13 借鉴 W2（读文件，不修改；候选≠验收）

| W2 已做 | 本设计借鉴 |
|---|---|
| `pkg-check.mjs`：禁 `effects/affects`、digest 绑内容、反例 5/5 拒收 | C1 预检规则与 `payloadDigest` 绑定；同键异载荷拒收。 |
| `world-run.mjs`：真 day573 只读、两次回放 SHA 一致 | I7 确定性与快照冻结一致性核；`day685=ABSENT` 写入边界字段。 |
| `session.mjs`：三进三出、同一 `saveId`、A5–A10 草案 | C5 重连脚本与回执补发的语义原型。 |
| `rules/adopt.js`：评审通过仍 `pending`，世界派生采用 | §11 采用只能世界写；命令不携带 adoption 结果。 |

**边界**：W2 自报「候选可复算，不是验收通过」；A1–A4 NOT_ASSESSED、无 build/真人试玩。本文引用其**设计口径**，不继承其验收状态，也不把它当在线证据。

---

## 14 阶段门映射（D26；只为对齐，不给通过）

| 门 | 本设计提供 | 还缺什么 | 当前状态 |
|---|---|---|---|
| S0 单机可玩 | 不替代 M1 | A1–A10 正式回执、T 门构建、DIRECTOR-REVIEW | **NOT ASSESSED** |
| S1 100 CCU | 命令幂等、重连补偿、快照签名、状态机的接口草案 | 服务端实现、压测、10 分钟稳定证据 | **NOT ASSESSED** |
| S2 1,000 CCU | 分片单写者 + 跨片事件顺序 + 去重原子提交 | lease/fencing 实装、跨片 p95 数据、零重复结算实测 | **NOT ASSESSED** |
| S3–S5 | 审计字段、观测字段可支撑 | 自动扩缩容、全球部署、反作弊、成本与可用性实测 | **NOT ASSESSED** |

停线条件承 D26 §6：任一阶段门连续两轮不过、成本无收敛、体验与可生长冲突或 CEO 改口，即重开裁决；不得用本文的"设计完整"绕过。

---

## 15 未决项 / 风险（本席不代决）

| 项 | 现状 |
|---|---|
| 在线 `day` 语义 | 离线一天一批事件；在线连续命令如何映射 `day` 与 `seq` **未裁决**。本文只要求沿用 `time.json` 的 `day/seq` 字段，不定义新推进规则。 |
| 真实世界时点 | day573 可证，day685 缺（D25）；任何"当前世界"声明仍 BLOCK。 |
| 签名算法与密钥轮换 | 候选 Ed25519 + pin，需 S5 安全席裁决。 |
| 去重保留窗 / delta 保留窗 | 草案 ≥7 天，需 S3 成本席定案；窗口外走整快照。 |
| 跨片事务 | 采用 saga/outbox + 补偿命令；是否允许更强一致性需独立裁决。 |
| 契约落地 | 本文所有 `*-draft` 字段、枚举、接口名**未写入** `CONTRACTS/`；落地须走契约变更流程。 |
| 引擎侧 | T 门 BLOCK（W3 骨架、无实机编译/截图）；机位 60/0 与 55/25 的契约冲突未修，本文不动。 |
| 性能与容量 | 无服务端、无压测、无 CCU 数据；所有延迟/成本数字 NOT ASSESSED。 |

---

## 16 合规声明

- **已写**：仅本文件（新建 `SCALE/` 目录）。
- **未写**：任何实现代码、任何 `CONTRACTS/` 文件、`DECISIONS.md`、既有模块与工具、`silicon-earth/world/ugc/**`、`m-a4-engine/**`。
- **未做**：运行世界推进、生成/伪造世界数据、调用 netcode/服务端、压测、引擎编译、提交（`git add/commit` 未执行）。
- **性质**：设计与状态机草案；**不声称可运行、不构成验收回执、不推进任何阶段门**。
