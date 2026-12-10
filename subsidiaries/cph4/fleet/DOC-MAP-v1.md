# 文档总表 v1（2026-12-09）

> 由 subsidiaries/cph4/tools/fleet/doc_map.py --render 从 DOC-MAP-v1.json 生成，不要手改。

> 判据：一个文档只有一个身份（类别 + 归属线 + 归属机器 + 状态）。


## 一、文档清单

| 类别 | id | 标题 | 路径 | 归属线 | 机器 | 状态 |
|---|---|---|---|---|---|---|
| law | rules | 集团规则唯一入口 | subsidiaries/cph4/fleet/RULES.md | L0 | MacBook | live |
| law | brand | 品牌命名正典 | BRAND.md | L0 | MacBook | live |
| law | root-codely | L0 常设记忆 | CODELY.md | L0 | MacBook | live |
| status | now | 当前关注面 | NOW.md | L0 | MacBook | live |
| law | ai | AI 接入说明 | AI.md | L0 | MacBook | live |
| org | repo-map | 仓库总图（东西在哪/谁说了算/怎么自查） | REPO-MAP.md | L0 | MacBook | live |
| org | arch | 全集团分层架构（两条线×七层） | subsidiaries/cph4/fleet/ARCHITECTURE-v1.json | L0 | MacBook | live |
| org | arch-doc | 架构人读件（由 JSON 渲染） | subsidiaries/cph4/fleet/ARCHITECTURE-v1.md | L0 | MacBook | live |
| org | lines | 条线与写者 | subsidiaries/cph4/fleet/LINES-v1.json | L0 | MacBook | live |
| org | org-v3 | 组织架构 v3（含 12-09 修正） | subsidiaries/cph4/fleet/ORG-V3-20261202.md | L0 | MacBook | live |
| org | lab-charter | CPH4 实验室章程（六面） | subsidiaries/cph4/LAB-CHARTER.md | CPH4 | MacBook | live |
| org | naming | 命名法（四段式+退役名单） | subsidiaries/cph4/fleet/NAMING-v1.md | L0 | MacBook | live |
| org | subdirs | 子公司五槽位 | subsidiaries/cph4/fleet/SUBSIDIARY-DIRS-v1.md | L0 | MacBook | live |
| law | file-mgmt | 文件管理政策（A/B/C 三区） | subsidiaries/cph4/fleet/FILE-MANAGEMENT-v1.md | L0 | MacBook | live |
| org | nested | 嵌套子仓登记册 | subsidiaries/cph4/fleet/NESTED-REPOS-v1.md | L0 | MacBook | live |
| org | machines | 机器分工正典 | subsidiaries/cph4/fleet/MACHINES-v1.json | L0 | MacBook | live |
| org | machines-doc | 机器分工人读件 | subsidiaries/cph4/fleet/MACHINES-v1.md | L0 | MacBook | live |
| org | doc-map | 文档总表（本文件） | subsidiaries/cph4/fleet/DOC-MAP-v1.json | L0 | MacBook | live |
| line | se-readme | 硅基宇宙入口 | silicon-earth/README.md | L1 | 传家宝 | live |
| line | se-arch | 线 A 七层细则 | silicon-earth/docs/ARCHITECTURE-MODULES-v1.md | L1 | 传家宝 | live |
| line | se-start | 硅基宇宙开工必读 | silicon-earth/docs/START-HERE.md | L1 | 传家宝 | live |
| line | se-charter | 硅基宇宙章程 | silicon-earth/docs/CHARTER.md | L1 | 传家宝 | live |
| line | quant-readme | 金融线入口 | subsidiaries/quant/README.md | 金融 | 小钢炮 | live |
| line | media-readme | 自媒体线入口 | subsidiaries/media/README.md | 自媒体 | 公司生产力机 | live |
| line | gaming-readme | 游戏线入口 | subsidiaries/gaming/README.md | 游戏 | 公司生产力机 | live |
| line | cph4-readme | 实验室入口 | subsidiaries/cph4/README.md | CPH4 | MacBook | live |
| line | cangku-readme | 自媒体仓管 | subsidiaries/media/cangku/README.md | 自媒体 | 公司生产力机 | live |
| sop | concurrency | 多机并行规划（切片/合并门） | silicon-earth/docs/CONCURRENCY.md | L1 | 传家宝 | live |
| sop | parallel | 并行开发协议 v2 | silicon-earth/docs/PARALLEL.md | L1 | 传家宝 | live |
| status | review | 架构定版审查包（三席） | subsidiaries/cph4/fleet/ARCHITECTURE-REVIEW-20261209.md | L0 | MacBook | live |
| status | consolidation | UGC 并一处回执 | subsidiaries/cph4/fleet/CONSOLIDATION-20261209.md | L0 | MacBook | frozen |
| status | rebuild | 仓库重建回执 | subsidiaries/cph4/fleet/REPO-REBUILD-20261209.md | L0 | MacBook | frozen |
| law | orders | CEO 令台账 | subsidiaries/cph4/docs/orders.md | L0 | MacBook | live |
| archive | orders-arch | 令归档（只读） | subsidiaries/cph4/docs/orders-archive-2026-09.md | L0 | MacBook | archived |
| law | decisions | 决策台账 | subsidiaries/cph4/docs/decisions.md | L0 | MacBook | live |

## 二、类别定义

- **law**：法条与规则（唯一入口，改需令）
- **org**：组织、条线、架构（谁负责什么）
- **line**：各线正典入口（README / CHARTER）
- **sop**：工艺与产线（怎么做）
- **status**：现状与看板（当前在哪）
- **archive**：历史与归档（只读，不改）

## 三、机器分工

| 机器 | 角色 | 可做 | 禁做 | 锁 | 归属模块 |
|---|---|---|---|---|---|
| 公司生产力机（DASHENG） | 模块代码与测试主力；自媒体产线执行 | 模块代码/测试（L1/L2 切片）、自媒体剪辑与发布、游戏工程构建 | 同时开第二个 engine 实例、占 GPU 做长烘焙 | 无独立锁；engine 需排队 | m-p1-resident、m-w3-settle、m-f5-onboard、m-b1-output、m-v3-interact |
| 传家宝（FLUXGROUP） | 3D 渲染与烘焙；engine 工程唯一持有者 | engine 工程（唯一）、m-a2-bake / m-a3-scene / m-a4-engine、截图与探针 | 同时开两个编辑器、被其他机器抢占 engine 锁 | engine 单实例锁（唯一持有者）、GPU 单卡 | m-a2-bake、m-a3-scene、m-a4-engine、m-a1-tile |
| 小钢炮（BIGMONEY） | 金融线数据与回测 | quant 数据/因子/回测、m-w1-regions / m-w2-clock 数据类切片 | 大模型推理、长时间占 GPU | 无（8G 显存，仅轻量） | m-w1-regions、m-w2-clock、m-w4-history |
| MacBook（MacBook） | 契约、平台、合并与文档（总控职责所在） | CONTRACTS 变更（唯一）、合并 main（--no-ff）、文档与正典维护、m-f1/m-f2/m-f4 | 开 engine 工程、GPU 任务 | 合并串行（唯一合并者） | m-f1-contracts、m-f2-service、m-f4-qa、m-b4-billing |
| 算力大脑（BigCompute） | 本地模型与批量文本（台词/翻译/摘要） | 本地模型推理、批量文本生产、m-r2-translate 词表 | 写 git 业务路径、占 engine | 模型驻留（GPU 显存） | m-r2-translate、m-r1-intake、m-b3-archive |

## 四、机器规则

- M1 一台机器同一时刻只开工一个模块（切片可并行，但同一模块的同一片只能一人）
- M2 engine 工作树只有一个持有者（团结单实例），其余机器只读产物
- M3 GPU 单卡：同时只有一个烘焙/渲染任务
- M4 一分支一推送者；非持有者只读，要改提卡
- M5 机器不在线 → 模块只能 queued/blocked，并写原因
