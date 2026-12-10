# S1 分片权威架构调研报告（job 21 · 2026-12-06）

> 席位：S1 架构调研席。**只做调研 + 写报告；未改任何代码、契约、配置。**
> 授权链：`DECISIONS.md` D26（全球同时在线北极星）→ `WORLD-CLASS-BARS-v1.md` → 本仓 `modules/**` 数据流 + `CONTRACTS/art-world-v1.json` / `CONTRACTS/world.schema.json`。
> 用户规则：任何 build 先搜 GitHub 高星现成项目，**星级 / 活跃 / 许可三查**。本报告即三查结果 + 边界设计 + 最小改造路径；**不是** build 授权，也不是压测或成本结论。

---

## 0. 调研方法与判据（先把口径钉死）

- 数据源：GitHub REST API `GET https://api.github.com/repos/{owner}/{repo}`，字段 `stargazers_count` / `license.spdx_id` / `pushed_at` / `archived` / `open_issues_count`。抓取日期 **2026-12-06**，星数为当日快照，会漂移。
- 活跃度标签（本报告内部描述性口径，**不是质量门**）：`pushed_at` 距今 ≤30 天 = 活跃；31–180 天 = 慢；>180 天或 `archived=true` = 停滞/归档。仅用于排序参考，不单独否决项目。
- 许可口径：`spdx_id` 为 `Apache-2.0` / `MIT` / `MPL-2.0` / `BSD-3-Clause` 视为 OSI 开源；`NOASSERTION` / `null` 必须查官网定性（见 §1.3），**不把"源码可见"当"可自由商用"**。
- 现成轮子只回答"能否复用"，**不回答"我们已能跑到 50 万 CCU"**。延迟、容量、成本、编译、压测一律 NOT ASSESSED（§4）。

---

## 1. 现成轮子清单（三查后分三类）

### 1.1 能直接用（许可干净 + 活跃 + 职责单一，可直接进候选采购/依赖清单）

| 名称 | 星数 | 许可 | 活跃（pushed_at） | 用途 | 适配结论 |
|---|---|---|---|---|---|
| etcd (`etcd-io/etcd`) | 52,698 | Apache-2.0 | 2026-12-04 活跃 | 分布式 KV、Lease、Compare-and-Swap | **直接可用**：每片租约 + 单调递增 `ModRevision` 天然可做 fencing token；替代 `engine.lock`（D8 远端租约）。注意 Redlock 式随机值不能当 fencing token。 |
| NATS Server (`nats-io/nats-server`) | 21,338 | Apache-2.0 | 2026-12-04 活跃 | 低延迟消息、JetStream 持久化流 | **直接可用**：跨片事件总线首选；JetStream 可做至少一次投递 + 消费者位点。 |
| Apache Kafka (`apache/kafka`) | 34,412 | Apache-2.0 | 2026-12-05 活跃 | 持久事件日志、分区有序 | **直接可用**：若需要长窗口回放/审计（D26 的"事件流"），按 `shardKey` 分区即天然单写者顺序。比 NATS 重，S2+ 再上。 |
| Apache ZooKeeper (`apache/zookeeper`) | 12,841 | Apache-2.0 | 2026-11-25 活跃 | 协调、顺序节点 | **直接可用**：`zxid` / znode version 可作 fencing token（Kleppmann 原文点名）；与 etcd 二选一，不必同时上。 |
| Socket.IO (`socketio/socket.io`) | 63,271 | MIT | 2026-12-03 活跃 | 双向传输、自动重连、room | **直接可用**：客户端重连 + 房间分区；注意自己实现命令幂等与快照/增量切换，transport 不等于权威。 |
| Protocol Buffers (`protocolbuffers/protobuf`) | 72,213 | BSD-3-Clause（API 显示 NOASSERTION，需按仓库 LICENSE 复核） | 2026-12-05 活跃 | 快照/事件二进制编码 | **直接可用**：快照签名、字节级确定性编码；与现有 JSON 契约并行，不替换。 |
| gRPC-Go (`grpc/grpc-go`) | 23,135 | Apache-2.0 | 2026-12-04 活跃 | 服务间 RPC | **直接可用**：片内命令入口、只读快照服务；不过客户端首选仍走 Socket.IO/QUIC。 |
| Agones (`agones-dev/agones`，原 `googleforgames/agones` 已迁组织) | 7,105 | Apache-2.0 | 2026-12-05 活跃 | K8s 上专用游戏服托管/扩缩 | **直接可用（S3+）**：一 Pod = 一分片单写者，天然落地"每片一进程"；依赖 K8s。 |
| Kubernetes (`kubernetes/kubernetes`) | 128,927 | Apache-2.0 | 2026-12-05 活跃 | 容器编排基座 | **直接可用（S3+）**：Agones 与扩缩容的前提。S0–S2 不需要。 |
| TiKV (`tikv/tikv`) | 16,983 | Apache-2.0 | 2026-12-04 活跃 | 分布式事务 KV，Region 级 Raft | **可直接用作参考实现**：Region=分片、单 leader 写、follower 读，与 D26 同构；是否引入为依赖属 S3 决策。 |
| Temporal (`temporalio/temporal`) | 24,892 | MIT | 2026-12-05 活跃 | 持久化工作流/Saga | **直接可用（限跨片长事务）**：用于 adoption/UGC 采用链这类跨片 saga；不用于世界每拍 tick（太重）。 |

### 1.2 需适配（轮子本身可用，但不能直接套在世界权威上）

| 名称 | 星数 | 许可 | 活跃 | 适配结论（关键差异） |
|---|---|---|---|---|
| Nakama (`heroiclabs/nakama`) | 13,814 | Apache-2.0 | 2026-12-04 活跃 | Go 游戏后端（match/leaderboard/chat）。**需适配**：世界核是 Python 且要求确定性逐字节回放；把 `engine.py`/`settle.py`/`memory.py` 移植进 Go runtime 才是"直接用"，否则只能经 gRPC 挂外挂，身份/租约/事件格式两套。建议 S2 后评估，不进最小路径。 |
| Colyseus (`colyseus/colyseus`) | 7,626 | MIT | 2026-11-28 活跃 | Node 多人框架，schema-based delta state sync + room + reconnect 与"只读快照"概念最接近。**需适配**：Python→Node 状态桥；可先借鉴其 delta 协议与 room 路由思想，不引运行时。 |
| `hashicorp/raft` | 9,184 | MPL-2.0 | 2026-11-29 活跃 | 嵌入式 Raft 库（Go）。**需适配**：只给共识，FSM/快照/租约要自己写。若自研分片 writer 且不想上 etcd，可用它；但 MPL 文件级 copyleft 要过法务。 |
| `googleforgames/open-match` | 3,429 | Apache-2.0 | 2026-07-12 慢（约 5 个月无 push） | 匹配框架，非世界权威。**需适配 + 谨慎**：仅当 S3 需要"把玩家分到片区"时才有价值；活跃度下滑，且本项目当前没有匹配玩法。注意 `open-match/open-match` 是 404，正身是 `googleforgames/open-match`。 |
| Mirror (`MirrorNetworking/Mirror`) | 6,422 | MIT | 2026-11-18 活跃 | Unity 网络库，客户端预测/快照插值参考。**需适配**：跑在团结引擎（D12 锁 2022.3.62t17）的兼容性未验；且它偏向"同屏实时同步"，不是"文明级异步互见"。仅作客户端技术参考。 |
| geckosio/snapshot-interpolation | 318（web 搜索，未 API 三查） | BSD-3-Clause | 未测 | 快照插值小库。**需适配**：星数低、未三查，不得进正式依赖；只作算法参考。 |
| cBournhonesque/lightyear | ~1.2k（web 搜索，未 API 三查） | 未测 | 未测 | Bevy/Rust netcode（tick、预测、快照插值）。**禁用为依赖**：引擎不符；仅读其设计文档。`mist-rs/lightyear` 是 404，正身 `cBournhonesque/lightyear`。 |
| Redis (`redis/redis`) | 77,973 | 三许可 RSALv2/SSPLv1/**AGPLv3**（Redis 8 起，2025-05 加回 OSI 选项） | 2026-12-04 活跃 | **限"效率锁"可用，正确性租赁禁用**：Kleppmann 论证 Redlock 无单调 fencing token，不能做 D26 的权威 fencing；AGPLv3 有网络 copyleft，商用前需法务确认。可作缓存/会话，不作权威锁。 |
| HashiCorp Consul (`hashicorp/consul`) | 30,141 | BUSL-1.1（API NOASSERTION；2023-08 从 MPL 改） | 2026-12-05 活跃 | 能做租约/服务发现，但许可非 OSI；且 etcd 已覆盖同样能力。**需法务 + 必要性双审**，默认不选。 |
| Hazelcast (`hazelcast/hazelcast`) | 6,639 | NOASSERTION（商业授权） | 2026-12-04 活跃 | 内存计算网格；Java 栈与 Python 世界核距离大。**需适配 + 法务**。 |
| KurrentDB（原 EventStoreDB）(`kurrent-io/KurrentDB`) | 5,890 | ESLv2 / Kurrent License（API NOASSERTION；24.10 起非 OSI，26.2 起多节点集群需授权） | 2026-12-04 活跃 | 事件溯源正统，但**无分片**（单 leader 写受限）+ 集群许可收费。**需适配 + 法务**：只适合 S1–S2 单集群验证，不能支撑 S4/S5 全球分片。 |

### 1.3 禁用及原因（三查任一红灯，或有硬性架构冲突）

| 名称 | 星数 | 许可 | 活跃 | 禁用原因 |
|---|---|---|---|---|
| Redpanda (`redpanda-data/redpanda`) | 12,670 | `license: null`（BSL 源可用） | **archived=true**，最后 push 2026-11-12 | 仓库已归档 + 非 OSI 许可。用 Kafka / NATS 替代。 |
| CockroachDB (`cockroachdb/cockroach`) | 32,658 | CockroachDB Software License（source-available 专有；2024-11 起） | 2026-12-03 活跃 | 许可非开源且强制 license key/telemetry。**不做依赖**；只把它"Region 级单写者 + follower read"作为架构参考。 |
| 无 fencing 的 Redis 单实例锁 / Redlock | — | — | — | **架构禁用**：租赁锁在 GC 停顿/网络分区下不保证互斥；必须有单调 fencing token 并在存储侧拒旧写。与 D8 直接冲突。 |
| Photon / SpatialOS / PlayFab 等闭源商业服务 | — | 专有 | — | 无源码、无三查基础（星数/许可不成立），且违反"禁止回到全局共享可变状态"的可审计要求；如要采购需另走商务/合规，不在本席结论内。 |

---

## 2. 每分片单写者的架构边界

> 对齐 D26 §2 与 D8。核心纪律：**一个分片在任一时刻只有一个权威 writer；租约只是"谁在写"，fencing 才是"旧 writer 必须被拒绝"。** 任何跨片状态变化只能通过带签名事件，渲染端只读。

### 2.1 分片键（shard key）

- **L1（权威/租约边界）= `region_id`**（`^R\d{2,}$`）。理由：现有事件流 `events.jsonl` 已以 `region_id` 为单位生成并记 `last_by_region`，`settle.py compute()` 也按区独立结算；`art-world-v1.json` 的 48m 编辑单元 / 12m 装配块是表现与落位单位，不是权威单位。用 `region_id` 分片，最小改造即可保持"一个动作三处留痕"不跨写者。
- **L2（落位/空间索引）= `(region_id, blockX, blockZ)`**，其中 block = 12m，坐标存整数毫米（art-world-v1 §units / §workshop）。跨块实例用一个 ID（D21 `instances.crossBlock=oneInstanceId`），由所属片持有，邻片只存索引。
- **玩家命令路由**：按"命令作用目标的归属片"路由——对某人 `help/ask/mark` → 该人 `region_id` 所在片；对作品落位 → 落位 block 所在片；玩家自身位置变化跨片 → 旧片发 `depart`、新片发 `arrive`，不迁移户籍（`people.json` 的 `region_id` 是稳定主键，D10 不伪造户籍）。
- **待裁决**：9 个区在 50 万 CCU 下必然过粗。S3 起需二级裂变（region × 空间格子 / 玩家哈希桶），并要求"分裂时事件 ID 与快照 digest 可追溯"。本席不预设裂变算法，列为 S3 门输入。

### 2.2 租约（lease）

- 每片一个 lease key，例如 `leases/shard/<region_id>`；writer 启动先 CAS 抢占，TTL 建议 10s，心跳 TTL/3（3s）；丢失心跳即放弃写，主动停止落盘。
- **替换 `engine.py` 的 `engine.lock`**：现实现是本机 `os.open(O_CREAT|O_EXCL)` + token + 50 天心跳（v0.3/v0.4），跨机无效（D3/D7）；etcd/ZK lease 是 D8 第 1 条的落地。
- 租约**只做效率与归属发现**，不做安全边界；GC 停顿导致过期 writer 仍活着时，靠 §2.3 fencing 兜底。

### 2.3 Fencing（D8 第 2 条）

- 租约获取时分配**严格单调递增 epoch**：etcd 用 `ModRevision`（或事务内 `revision`），ZK 用 `zxid`/版本。随机 UUID **不算** fencing token（Kleppmann）。
- 每条事件携带 `(owner_id, fence_epoch)`（D8 原话：`(owner, lease_epoch)`）。写入前，分片存储检查 `fence_epoch > last_committed_epoch`，否则拒写并记录告警。token 可跳号，必须单调。
- 该字段当前 `world.schema.json event` **没有**（`additionalProperties:false`）。本席不改契约；列为最小改造必须新增的可选字段（§3.3）。
- 与现有重放闸的关系：`engine.py` 的 `days_in()` 双闸防"同一天写两遍"（同 owner 内幂等）；fencing 防"两个 owner 同时认为自己是权威"（跨 owner 互斥）。两者互补，不可互相替代。

### 2.4 跨片事件（D26 "带签名的事件"）

- 格式（建议，未落契约）：`event_id(全局唯一，含源片维度)` + `src_shard` + `dst_shards[]` + `day` + `seq` + `type` + `actors` + `weights` + `causes`（可跨片引用复合 ID）+ `fence_epoch` + `signature = HMAC-SHA256(canonical_bytes, shard_key)`。
- **事件 ID 必须带节点/分片维度**（D8 第 3 条）：现 `E%04d` 是全序 seq，多片并发必撞；建议 `E-<shard>-%010d` 或内容寻址 ID，并保持与 day 单调可追溯。
- 投递路径：writer 在本地原子写"事件 + outbox"后由 relay 发到 NATS（S2）/ Kafka（S3），目标片订阅自己 topic。至少一次投递 + 消费端用 `(event_id, dst_shard)` 去重。
- **禁止两片同时写同一份记忆**：记忆归属按人的 `region_id` 定主片；外片动作只发 `memory_hint` 事件，由主片按 `derive.py` 纯函数派生"被记住"（承 D10 / W1 三处留痕，不写玩家记忆）。
- 采用链等长事务用 Temporal saga，不用跨片 2PC；失败补偿必须留痕到事件流。

### 2.5 只读快照

- 每片周期发布不可变快照：`{shardKey, day, seq, eventOffset, digest=sha256(state|memory|region), signature, createdAt}`，内容寻址写对象存储；etcd 里只放"当前快照指针"。
- 读者（团结引擎表现层、`region_view.py`、其他片、审计）**只读快照 + 增量流**，永不写权威数据。这与 D26 "渲染端只读"、D21 "分块只存索引"一致。
- 现 `state.json` / `memory.json` / `bonds.json` 都是 `events.jsonl` 的纯函数派生（W1 已抽出 `compute()` 与 memory derive），**天然可当快照源**，不需重写算法。
- 快照签名与 `cameraDigest` 思路同构（art-world-v1 §anchors 要求 `cameraDigest`）：读者验签失败即拒绝加载，防伪造世界（WORLD-CLASS-BARS §0.1 / D22 "禁止手搓"）。

### 2.6 重连与幂等

- **重连**：客户端保存最后已应用的 `(shardKey, snapshotDigest, seq)`；断线后 Socket.IO 自动重连 → 服务端判断 seq 是否仍在保留窗口：在则补增量，不在则下发全量快照 + 从此 seq 继续。跨片移动时先按新片快照重建，再补增量。
- **幂等**：命令带 `command_id`（客户端生成）+ `(player_id, day, shardKey)`，writer 侧去重；复用 W1 `act.py` 已验证的规则——"同日、同动作、同人、同文案、同权重只写一次，重跑打印幂等跳过且字节不变"。
- **确定性**：每片仍须满足"同输入逐字节一致回放"（W1 已在隔离世界验证单日双回放 + 30 天回放要求）。分片后回放输入 = 本片事件 + 跨片事件流（按 `src_shard, seq` 定序），不再是单一全局流。

---

## 3. 与当前 Python 世界权威的最小改造路径

> 原则：**不重写世界核**。Python 纯函数（`settle.compute()`、memory derive、`act.py` 三动作、`engine.py` 重放闸）已具备分片所需"确定性 + 可注入 + 幂等"三个性质，只在外面加租约/fencing/路由/快照壳。按 D26 S0→S5 阶梯推进，门不过不进下一阶。

### 3.1 最小改造的四步（每步可独立验证）

1. **S0（零改造，守门）**：保持现状——单机单 writer、D3/D7 纪律、A1–A10 与 T 门仍是前置门。世界权威缺 day685/people 全量（D25）的问题先按"如实标注"处理，不得造 day1 世界。
2. **S1（100 CCU，接口化）**：给 `engine.py` 加一层 **ShardRunner 适配器**——把 `acquire_lock()` 换成 etcd lease；事件写前打 `fence_epoch`；事件 ID 加片前缀；写 outbox。文件布局从"一个 data 目录"变成"每片一目录"，但 `engine.py` 核心、settle、memory 算法不动。加只读快照服务（gRPC/Socket.IO）与命令去重表。**验收**：S1 门四件——10 分钟稳定、命令幂等、断线重连、快照签名（D26 §4）。
3. **S2（1,000 CCU，多片）**：起 N 个 ShardRunner（仍 Python，一进程一片），NATS 传跨片事件，快照上对象存储，测跨片事件 p95 与"零重复结算"。**验收**：S2 门——分片单写者 + 跨片延迟 p95 数据 + 零重复结算。
4. **S3+（10k 以上）**：容器化，Agones/K8s 托管分片，扩缩容、容量闸、反作弊、成本计量。**验收**：S3 门——自动扩缩容、成本/玩家月可测。本席不承诺 S4/S5 可行性。

### 3.2 现有文件级落点（建议，不修改）

| 现有 | 最小改造方向 |
|---|---|
| `modules/m-w2-clock/engine.py` | `acquire_lock/release_lock/heartbeat` 由 etcd lease 适配器替换；保留 `days_in()` 双闸；事件加 `src_shard/fence_epoch`；`E%04d` → 带片前缀 |
| `modules/m-w3-settle/settle.py` | `compute()` 已是纯函数，按片调用；读本片事件 + 跨片事件投影 |
| `modules/m-p1-resident/src/memory.py` | 记忆按 `region_id` 定主片；外片只发 `memory_hint`；derive 仍是纯函数 |
| `tools/act.py` | 命令 ID 去重从"同日字节比对"升级为 `(command_id, player, day, shard)` 去重；三处留痕不变 |
| `CONTRACTS/world.schema.json` | 只**新增可选字段**（owner/fence_epoch/src_shard/signature/command_id）与事件 ID pattern；`additionalProperties:false` 下必须显式加，否则机检拒收。本席未改 |
| `CONTRACTS/art-world-v1.json` | **不动**：48m/12m/整数毫米/55-25-ortho13 是表现与空间索引常量，与分片键层级解耦 |
| `modules/m-f2-service` / `region_view.py` | 只读快照服务：验签 + 按片暴露，不写任何权威文件 |

### 3.3 必须先补的契约/机检（列为后续工作，本席未做）

- `world.schema.json` event 加可选 `owner / fence_epoch / src_shard / signature / command_id`，并改 id pattern 为带片维度（兼容旧 `E0001–E0573` 需要双 pattern 或迁移规则）。
- 新增 `snapshot.schema.json`、`lease-record.schema.json`。
- `tools/world_ops.py validate` 扩展：同片 fence_epoch 单调、跨片事件签名有效、快照 digest 与事件 offset 一致、无双写者。
- D22 的 M1（P0–P5 + A1–A10）继续是必经验证切片，**不得因分片改造跳过**。

---

## 4. NOT ASSESSED（明确未做，不冒充结论）

- **编译/构建**：团结引擎 T 门仍 BLOCK（无引擎编译、无实机截图）；本报告未跑任何 build。
- **压测/性能**：未做 100/1k/10k/100k/500k CCU 压测；p95 端到端延迟、crash-free、帧时间、显存均无实测数据。D26 §4 每门都要求实测证据，本席一条都没产生。
- **成本**：未算任何单玩家月成本、带宽、对象存储、K8s/Agones 资源；S3 的"成本可测"门未触及。
- **许可法务**：`NOASSERTION` 项（Redis/Consul/Hazelcast/KurrentDB/CockroachDB/Protobuf）只做了事实检索，**未做法务意见**；商用前必须复核具体版本 LICENSE。
- **GitHub 数据时效**：星数/推送时间是 2026-12-06 快照；`pushed_at` 是描述性活跃度，不代表维护质量或安全响应。
- **安全/反作弊/合规**：未评估；属 S5 范围。
- **分片数量与裂变算法**：9 区在 50 万 CCU 下是否够用、如何在线裂变、跨区邻接（DOMAINS 提到 `m-w1-regions` 待补地理邻接）——均未设计，列 S3 门输入。

---

## 5. 证据来源

- 本地：`silicon-earth/docs/DECISIONS.md`（D3/D7/D8/D10/D12/D18/D21/D22/D25/D26）、`WORLD-CLASS-BARS-v1.md`、`CONTRACTS/art-world-v1.json`、`CONTRACTS/world.schema.json`（event 定义 L290–L370、state_bands L376+）、`MODULES.md`、`DOMAINS.md`、`STATUS.md`、`modules/m-w2-clock/engine.py`、`modules/m-w3-settle/settle.py`、`silicon-earth/world/ugc/REVISION-20261205/W1-WORLD-CORE.md`。
- 在线：GitHub REST API 各仓库 `api.github.com/repos/{owner}/{repo}`（2026-12-06）；Kleppmann《How to do distributed locking》（fencing token 单调性论证）；Redis 8 许可（AGPLv3 三许可）；CockroachDB Software License；HashiCorp BUSL 1.1（2023-08）；KurrentDB ESLv2（24.10 起，26.2 集群授权）。
- 报告自身：`silicon-earth/REVISION-20261205/SCALE/S1-SHARDED-ARCH.md`（本文件，唯一新增）。

> 结论一句话：现成轮子足以覆盖**租约、事件总线、快照、编排**四层；缺的是"把 Python 确定性世界核包进每片单写者壳"这一层适配，以及 D8 要求的事件 fencing/节点维度 ID/签名——这些是契约与机检改动，不是采购能解决的。是否进入 S1 实现，由 CEO 按 D26 阶段门另行下令。
