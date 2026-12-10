# 硅基地球 · 模块地图

> 由 `tools/world_ops.py doc` 生成，**不要手改**。模块边界与状态来自各模块的 module.json。

状态：`empty` 未开工 / `building` 在写 / `usable` 能跑 / `stable` 稳定

| 域 | 模块 | 名称 | 状态 | 独占写 | 下一步 |
|---|---|---|---|---|---|
| 平台 | `m-f1-contracts` | 契约与数据 | usable | — | 加事件与模块的校验规则 |
| 平台 | `m-f2-service` | 服务与 API | building | modules/m-f2-service/src/<br>modules/m-f2-service/MODULE.md | Integrate the region view into the Tuanjie client and verify version handling |
| 平台 | `m-f4-qa` | 质量闸 | building | tools/world_ops.py | 把 world_ops validate 扩展成契约测试 |
| 平台 | `m-f5-onboard` | 协作与接入 | usable | START-HERE.md<br>MODULES.md<br>TASKS.json<br>HANDBOOK.md<br>modules/m-f5-onboard/<br>tools/deliver.py | 把任务板做成机器可读并自动分配 |
| 世界 | `m-w1-regions` | 地理与区域 | usable | modules/m-w1-regions/data/regions.json | 补地理关系（谁挨着谁） |
| 世界 | `m-w2-clock` | 时间与推进 | usable | modules/m-w2-clock/data/time.json<br>modules/m-w2-clock/data/events.jsonl<br>modules/m-w2-clock/engine.py<br>modules/m-w2-clock/intervene.py<br>modules/m-w2-clock/MODULE.md<br>modules/m-w2-clock/tests/ | 从「一天一条」升级为「八拍一日」 |
| 世界 | `m-w3-settle` | 状态结算 | usable | modules/m-w3-settle/data/state.json<br>modules/m-w3-settle/settle.py<br>modules/m-w3-settle/supply.py<br>modules/m-w3-settle/tests/<br>modules/m-w3-settle/ladder.py | 把年龄/人口变化也纳入结算 |
| 世界 | `m-w4-history` | 历史与纪年 | usable | modules/m-w4-history/data/history.json | 在纪年之上做「谁记得」：按年代回放见证人与后果链 |
| 人 | `m-p1-resident` | 居民智能体 | usable | modules/m-p1-resident/data/people.json<br>modules/m-p1-resident/data/regions/<br>modules/m-p1-resident/data/seed.json<br>modules/m-p1-resident/data/memory.json<br>modules/m-p1-resident/data/bonds.json<br>modules/m-p1-resident/data/behavior/<br>modules/m-p1-resident/data/voices/<br>modules/m-p1-resident/data/origin-map.json<br>modules/m-p1-resident/data/people.seed27.json<br>modules/m-p1-resident/cli.py<br>modules/m-p1-resident/README.md<br>modules/m-p1-resident/MODULE.md<br>modules/m-p1-resident/AGENT-DESIGN.md<br>modules/m-p1-resident/subsidiaries/cph4/docs/<br>modules/m-p1-resident/module.json<br>modules/m-p1-resident/spec/<br>modules/m-p1-resident/src/<br>modules/m-p1-resident/tests/<br>modules/m-p1-resident/data/census/ | 接 LLM 只做「他说一句」；行为规则扩到群体；入籍流程单列 |
| 镜 | `m-r1-intake` | 现实采集 | empty | modules/m-r1-intake/data/raw.jsonl | 手工录入版先行，自动采集后补 |
| 镜 | `m-r2-translate` | 翻译规则 | usable | modules/m-r2-translate/data/rules.json<br>modules/m-r2-translate/data/lexicon.json<br>modules/m-r2-translate/src/<br>modules/m-r2-translate/tests/<br>modules/m-r2-translate/MODULE.md<br>modules/m-r2-translate/module.json | 词表接到 m-r1-intake 的 raw_event 上，按事件类型自动换说法 |
| 表现 | `m-v3-interact` | 交互与介入 | usable | modules/m-v3-interact/show.py<br>modules/m-v3-interact/build_people.py<br>modules/m-v3-interact/check.py<br>modules/m-v3-interact/check_people.py<br>modules/m-v3-interact/dist/<br>modules/m-v3-interact/src/<br>modules/m-v3-interact/data/<br>modules/m-v3-interact/tests/ | 把记忆链与对账单接进人物页（people.html）：点一个人直接看这条链，回来先看到「谁替你做了什么」 |
| 生意 | `m-b1-output` | 内容与分发 | usable | modules/m-b1-output/make.py<br>modules/m-b1-output/check.py<br>modules/m-b1-output/chronicle.py<br>modules/m-b1-output/MODULE.md<br>modules/m-b1-output/module.json<br>modules/m-b1-output/tests/<br>modules/m-b1-output/out/ | 把成文日报接进 BigStream 发布（配图） |
| 生意 | `m-b3-archive` | 保管 | usable | modules/m-b3-archive/data/ | 接真实用户内容（话/影像）与跨卷索引，先定一条真实内容的入库路径 |
| 生意 | `m-b4-billing` | 结算与定价 | building | modules/m-b4-billing/data/ | 把定价分界接到人和前端：调用方先 pricing.classify 判 free/charged（unknown 按 free 打标），charged 再走 place() 结算；随后才谈现实收款（另立项） |
| 表现 | `m-a1-tile` | 2D 体素块库 | building | modules/m-a1-tile/data/<br>modules/m-a1-tile/src/<br>engine/Assets/Art/ | 第二块：同一建筑换皮 + 街角变体，验证建模量=1块×N |
| 表现 | `m-a4-engine` | 团结工程基座 | building | engine/Assets/_Core/<br>engine/Assets/Scenes/<br>engine/Assets/Editor/<br>engine/Assets/RegionView/<br>engine/Assets/UGC/<br>engine/Assets/UGC.meta<br>engine/Packages/<br>engine/ProjectSettings/<br>engine/OWNERS.json<br>engine/README.md<br>engine/.gitignore<br>engine/.gitattributes<br>modules/m-a4-engine/subsidiaries/cph4/docs/ | 首街第 2 步订单可结算的客户端读取；把 RegionView 拆独立 asmdef+测试；接入第一条 feat/* 分支跑通三闸 |
| 表现 | `m-a2-bake` | 3D→2D 烘焙管线 | empty | modules/m-a2-bake/src/<br>modules/m-a2-bake/pipeline/ | 先定相机角度/正交尺寸/输出格式，再烘第一张 |
| 表现 | `m-a3-scene` | 场景拼装器 | empty | modules/m-a3-scene/src/<br>modules/m-a3-scene/out/ | 先用 3 种 tile 拼出 4x4 地块 |

## 依赖顺序（不许跳）

契约 → 区域/人（静态定义）→ 时间与事件（世界会动）→ 状态结算（世界会变）
→ 记忆/关系（人会有过去）→ 表现（能被看见）→ 交互（能被进入）→ 生意（能被付钱）

## 铁律

1. 一模块一目录一 owner；**只写自己声明的 writes**
2. 同一路径只能有一个 writer（validate 会查）
3. 契约只加不改义；改契约走总控
4. 每模块必须能单独跑、单独验（run 与 verify 非空）

