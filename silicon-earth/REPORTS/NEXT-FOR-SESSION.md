# 下一会话接手清单（复盘器每轮生成，2026-12-05 01:57）

> 规则：先跑 `python tools/ready.py`，再领 TASKS 里可领的；TASKS 空了就从下面挑第一条**带验收命令**的落成任务再领。

| **B17** | writer 身份校验：`engine.py` 启动比对声明主机 | m-w2-clock | 未做；当前靠"只准一台机器跑"的制度 |
| **B20** | guard 真门禁：pre-commit/pre-push，身份来自远端 | m-f4-qa | 未做；现在 guard 是自检，`--agent 总控` 可放行一切 |
| **B22** | 运行时状态出仓：`git rm --cached` + `.gitignore` + `setup.py` | m-f1-contracts | 未做；现在 state/memory 仍被跟踪，与 D2 矛盾 |
| **B23** | 远端租约 + fencing（并行前置） | m-f5-onboard | 未做；v1 因此只能单机串行 |
| **B25** | `tools/deliver.py` 子进程捕获按 GBK 解码：验证输出含非 GBK 字符时读线程抛 UnicodeDecodeError（结果仍正确） | m-f5-onboard | 未做；改 `encoding="utf-8", errors="replace"`。2026-12-03 T02 交付实锤 |
| **B27** | UGC 运行时加载：Addressables 本地组+远端组，按 ugc-package 清单加载入口资产与依赖，版本不符拒载；采用事件入 world.schema（随 B26 评审） | m-a4-engine（集成席）+ m-w3-settle（事件） | 未做；D18 已定架构，清单闸（engine/Assets/UGC）已落地，加载器待 Addressables 包接入（版本需同机验证） |
| **B28** | 开放世界街区流式：九区→街区→地块三级地址、附加场景按快照游标换入换出、新增街区=内容包+区登记 | m-a3-scene（传家宝，engine/Assets/WorldScene） | 未做；依赖 m-a1-tile 第二块 tile 与 m-a2-bake 首张烘焙 |
| **B29** | 居民智能·闭环：认知核心的意图接进 behavior 契约→m-w2-clock 事件引擎（决策→事件→记忆/关系→下一次决策），v1 规则版并存到切换验收 | m-p1-resident（提案）+ m-w2-clock（消费） | 未做；认知核心 v1.1 已交付（T18），需 m-w2-clock 侧消费提案 |
