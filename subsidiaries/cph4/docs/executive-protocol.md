# Executive Protocol v1.0 — 极简执行协议

> 目标：每轮启动读文件<2KB，干活时间>90%，token花在产出上不是读规则上。

## 每轮启动只读一个文件

每个司启动时**只准读自己的 `state/runbook.md`**（<2KB），其他文档一律不读。runbook里写：
1. 我是谁（一句话定位）
2. 我现在在干什么（当前任务）
3. 下一步干什么（队列头一条）
4. 验收标准（怎么算完成）

其他所有文档（BLUEPRINT/CODELY/charter/audit）全归档到 `subsidiaries/cph4/docs/_archive/`，需要时再翻，不预读。

## 每轮结束只写两个文件

1. `state/heartbeat.txt`（一行：时间+干了什么）
2. `state/runbook.md`（更新下一步）

不写长报告、不写复盘、不写总结。产出物=git commit里的代码/图/数据，不是md文档。

## 输出密度律

- 写md文档=0分（除了真正的产出物：游戏截图/回测报告/调研结论）
- git commit有实际文件改动=1分
- 产出物能跑起来/能看/能用=2分
- 空转（读规则/讨论/复盘/写总结）=扣token

## 禁止项

- 禁止每轮读orders.md（240KB）——只看自己runbook里的任务
- 禁止写>500字的md文档（除了正式交付物）
- 禁止开会/复盘/讨论——直接干
- 禁止重复读同一个文件（缓存起来）

## 启动动作（本周）

1. 每司把当前最关键的信息压缩到 `state/runbook.md`（<2KB）
2. 其他所有规则文件移到 `subsidiaries/cph4/docs/_archive/`
3. 下次启动只准读runbook

## v1.1 接线执法（2026-09-29·CEO 令「产出落地很少，品质也很差」·P-2026-09-29-07）

> v1.0 的病：立了法没接线——OS 轮 prompt 未含本协议，纯簿记轮照跑（BigDomain R581-586 六连 trigger-check 纯记账轮实证）。v1.1 起本协议**已原文入法**七司轮 prompt（BigStream/BigDomain/BigLife/BigCompute/FluxVerse DevLoop/MiniGame EngineTick/BigMoney）——prompt 即执法面。

1. 计分法即执法：能跑/能看/能用=2 分；实际文件改动=1 分；纯 md 与纯记账=0 分。每轮主产出=分值最高一件。
2. 簿记预算：纯记账动作每轮 ≤5 处；等待态=一行声明收轮（waiting+ETA），禁每轮重扫同一等待对象+重刷 export。
3. 实况面三行律：各司对外实况面（status-export/自动化快照/协作看板本机行）必含：当前活一行/最近实物（文件或链接+时间戳）/下个里程碑（≤48h）。
4. 判负线：连续 24h 全部 commit=0 分=空转判负，值守轮点名。回访 2026-10-06：各司 0 分日计数+实况面三行新鲜度首报。
