# 机器分工正典 v1（2026-12-09）

> 由 subsidiaries/cph4/tools/fleet/doc_map.py --render 从 MACHINES-v1.json 生成，不要手改。


## 规则

- M1 一台机器同一时刻只开工一个模块（切片可并行，但同一模块的同一片只能一人）
- M2 engine 工作树只有一个持有者（团结单实例），其余机器只读产物
- M3 GPU 单卡：同时只有一个烘焙/渲染任务
- M4 一分支一推送者；非持有者只读，要改提卡
- M5 机器不在线 → 模块只能 queued/blocked，并写原因

## 机器

| 机器 | 英文 | 角色 | 可做 | 禁做 | 锁 | 归属模块 |
|---|---|---|---|---|---|---|
| 公司生产力机 | DASHENG | 模块代码与测试主力；自媒体产线执行 | 模块代码/测试（L1/L2 切片）、自媒体剪辑与发布、游戏工程构建 | 同时开第二个 engine 实例、占 GPU 做长烘焙 | 无独立锁；engine 需排队 | m-p1-resident、m-w3-settle、m-f5-onboard、m-b1-output、m-v3-interact |
| 传家宝 | FLUXGROUP | 3D 渲染与烘焙；engine 工程唯一持有者 | engine 工程（唯一）、m-a2-bake / m-a3-scene / m-a4-engine、截图与探针 | 同时开两个编辑器、被其他机器抢占 engine 锁 | engine 单实例锁（唯一持有者）、GPU 单卡 | m-a2-bake、m-a3-scene、m-a4-engine、m-a1-tile |
| 小钢炮 | BIGMONEY | 金融线数据与回测 | quant 数据/因子/回测、m-w1-regions / m-w2-clock 数据类切片 | 大模型推理、长时间占 GPU | 无（8G 显存，仅轻量） | m-w1-regions、m-w2-clock、m-w4-history |
| MacBook | MacBook | 契约、平台、合并与文档（总控职责所在） | CONTRACTS 变更（唯一）、合并 main（--no-ff）、文档与正典维护、m-f1/m-f2/m-f4 | 开 engine 工程、GPU 任务 | 合并串行（唯一合并者） | m-f1-contracts、m-f2-service、m-f4-qa、m-b4-billing |
| 算力大脑 | BigCompute | 本地模型与批量文本（台词/翻译/摘要） | 本地模型推理、批量文本生产、m-r2-translate 词表 | 写 git 业务路径、占 engine | 模型驻留（GPU 显存） | m-r2-translate、m-r1-intake、m-b3-archive |
