# 待建清单（BACKLOG）

> 这些**不是今天的活**，也没有可跑的 verify。写在这里是为了不丢，不是为了领。
> 领活只从 `TASKS.json` 里领。

## 已闭环（本件只作记录）

| # | 事项 | 结果 |
|---|---|---|
| **B18** | 崩溃重放写重同一天 | ✅ 已修：`engine.py` 推进前检查该 day 是否已有事件，有则 rc=2 拒绝 |
| **B19** | `release` 可被任人调用 | ✅ 已修：必须带持有者；`done` 的任务不许 release；原子写 |
| **B7** | 相助记账 | ✅ 已实现：`cli.py bonds` 从事件流派生 help/teach/breach |
| **B8** | 需求与行为 | ✅ 已实现：`cli.py next` 规则版推演「今天最该做什么」 |

## 待建

| # | 目标 | 所属模块 | 卡住的原因 |
|---|---|---|---|
| B1 | 九区地球视图 | —（m-v1-globe 已删，改由 m-a1/a2/a3 承接） | 已作废 |
| B2 | 点开一个人看记忆链 | m-v3-interact | **已完成 2026-12-05**：modules/m-v3-interact/src/memory_chain.py（七面→记忆链→认不出的→关系→今天最该做；trust 与 social.trust 同口径、与 agent_core next 同结论、只读），测试 26 项 PASS |
| B3 | 现实→硅基翻译 20 条 | m-r2-translate | 无实现 |
| B4 | 每日日报 | m-b1-output | **已完成 2026-12-05**：modules/m-b1-output/make.py 扩成 3–6 句成文（旧一行保留为 --oneline），真实第 830 天日报已出；测试 13 项 |
| B5 | 只读接口 /today | m-f2-service | 无实现 |
| B6 | 纪年 | m-w4-history | **已完成 2026-12-05**：modules/m-w4-history/history.py + cli.py eras，真实 848 条事件分出 3 个年代（1–276/277–553/554–830），边界可溯源；测试 10 项 |
| B9 | 入籍 / 命名 | m-p1-resident | 未实现；三档身份属业务设计，接口在模块 README 留位 |
| B10 | 保管 | m-b3-archive | **已完成 2026-12-05**：modules/m-b3-archive/archive.py（命名卷+sha256+前缀唯一/多候选+篡改报 CORRUPT），实存 week-812-818（8 条，sha 42cde6c0）；测试 11 项 |
| B11 | 结算与定价 | m-b4-billing | 无实现 |
| B12 | 声音与氛围 | —（m-v4-audio 已删） | 已作废 |
| B13 | 现实采集 | m-r1-intake | 无实现 |
| **B17** | writer 身份校验：`engine.py` 启动比对声明主机 | m-w2-clock | 未做；当前靠"只准一台机器跑"的制度 |
| **B20** | guard 真门禁：pre-commit/pre-push，身份来自远端 | m-f4-qa | 未做；现在 guard 是自检，`--agent 总控` 可放行一切 |
| **B21** | 验收标准防篡改：erify/cceptance 移出 worker 可改的 TASKS.json | m-f4-qa | **已落地（2026-12-05 复核）**：权威命令在 CONTRACTS/verify.json、权威标准在 CONTRACTS/acceptance.json（只有集成席能改）；deliver.py 只认权威命令；world_ops validate 9.5 双向查漂移。负控实证：把 TASKS.json 的 T01 verify 改成 echo hacked → validate rc=1 并命中「疑似被改」，还原后 rc=0 |
| **B22** | 运行时状态出仓：`git rm --cached` + `.gitignore` + `setup.py` | m-f1-contracts | 未做；现在 state/memory 仍被跟踪，与 D2 矛盾 |
| **B23** | 远端租约 + fencing（并行前置） | m-f5-onboard | 未做；v1 因此只能单机串行 |
| **B16** | 1000 天长跑漂移观测 | m-w2-clock | 未跑；无基线 |
| **B24** | 居民第三波生成器：按势力格局定向补人（烂地三区：封锁区=自造厂/黑市/流亡政府/藏东西的；边境=管活的/管死的/管记忆的；裂谷=中间人/中立电台/修路的；住人区补组织深度），目标数可配、七面完整、未了的事同区不重复、势力/组织落到位 | m-p1-resident | **已落地 2026-12-04**：`src/census/gen_wave3.py`（`--per-badland/--home-add/--seed/--dry-run/--apply`，可传 `--people/--regions` 供测试）+ 验收 `tests/test_wave3_factions.py`（9 项全过）；首批 12,661→13,977（+1,316），烂地三区每势力到 120，validate 全绿 |
| **B25** | `tools/deliver.py` 子进程捕获按 GBK 解码：验证输出含非 GBK 字符时读线程抛 UnicodeDecodeError（结果仍正确） | m-f5-onboard | 未做；改 `encoding="utf-8", errors="replace"`。2026-12-03 T02 交付实锤 |
| **B26** | 首街第 2 步「订单可结算」契约：订单/库存/授权最小结算（ROADMAP 分工表第 2 行，D13） | **m-b4-billing（提案）** | **v0.1 已落地待评审**：`CONTRACTS/order.schema.json`（draft）+ `src/ledger.py`（幂等/授权/不超卖不透支/账实相符 四条机检）+ 11 张隔离样本 + 23 项测试全过；**还差** 契约评审转正、把真人操作与居民决定接进下单入口（现在只有账本、没人下单） |
| **B27** | UGC 运行时加载：Addressables 本地组+远端组，按 ugc-package 清单加载入口资产与依赖，版本不符拒载；采用事件入 world.schema（随 B26 评审） | m-a4-engine（集成席）+ m-w3-settle（事件） | 未做；D18 已定架构，清单闸（engine/Assets/UGC）已落地，加载器待 Addressables 包接入（版本需同机验证） |
| **B28** | 开放世界街区流式：九区→街区→地块三级地址、附加场景按快照游标换入换出、新增街区=内容包+区登记 | m-a3-scene（传家宝，engine/Assets/WorldScene） | 未做；依赖 m-a1-tile 第二块 tile 与 m-a2-bake 首张烘焙 |

| **B29** | 居民智能·闭环：认知核心的意图接进 behavior 契约→m-w2-clock 事件引擎（决策→事件→记忆/关系→下一次决策），v1 规则版并存到切换验收 | m-p1-resident（提案）+ m-w2-clock（消费） | 未做；认知核心 v1.1 已交付（T18），需 m-w2-clock 侧消费提案 |
| **B30** | 居民智能·工作记忆与遗忘：显著性表（今天的威胁/债务/机会）、按跨度遗忘、跨协议区"读不懂你的记忆"（跃迁一） | m-p1-resident | 未做 |
| **B31** | 居民智能·关系与群体：bonds 升级为信任/互惠分值、名声（被记住）、同势力/同街区影响进引擎（group_* 规则提案） | m-p1-resident + m-w2-clock | 未做 |
| **B32** | 居民智能·表达：族源×职能×跨度语料库、对话意图（求/帮/记）、上台预算（≤N/日调模型） | m-p1-resident | 未做；文本槽管线（T15）已就绪 |
| **B33** | 居民智能·学习：每日抽样反思（模型起草、规则校验、落事件）；习惯=过去动作频次→倾向 | m-p1-resident | 未做（远期） |
| **B34** | 居民智能·第三波生成器：按势力格局定向补人（烂地三区、组织深度），带验收后登记任务 | m-p1-resident | **已随 B24 落地**（2026-12-04，见 B24 行）；剩余：把新居民按组织接进"他说一句"批量（`llm_fill.py --residents`，首批 24 人 0% 兜底） |

| **B35** | 居民智能·经济：`supply(day, region)` 供给函数（能量方事件→各区算力配额）、recharge 排队/价格/黑市——"先做会丢，经济自然长出"（GEOPOLITICS 跃迁二） | m-w2-clock（供给）+ m-w3-settle（配额结算）+ m-p1-resident（消费） | 未做；AI-SIM 总纲 S3 |
| **B36** | 居民智能·评测与规模：行为电池 ≥30 项（适应/记忆/互惠/规范/稳定）、对标评测表（vs Generative Agents/Shadows of Doubt/RimWorld 等的可量化指标）、十万人性能基线 | m-f4-qa + m-p1-resident | 未做；AI-SIM 总纲 S6，对标口径见 DESIGN/AI-SIM-MASTERPLAN-v1.md §六 |

| **B37** | 多真人扩展（D19 三步）：①玩家居民身份与授权契约（承 D10）②权威即服务（m-f2-service 动作排队串行结算，客户端提交意图票）③按玩家分配机会与反破坏（配额/权限/名声） | m-f2-service + m-f1-contracts + m-v3-interact | 未做；单人可持续先落地（机会生成器 T22 + 九区不断档机检），多人按同一契约扩 |
| **B38** | 单人可持续·节奏导演（承 RimWorld 讲故事者）：按玩家熟悉度/身份/可投入时间匹配机会、张力曲线、大事间隔；玩家介入改变居民决策并可追溯 | m-v3-interact | 未做；AI-SIM S5 |

| **B39** | 首街缝合切片玩法化（D20）：维修店=经营×关系×侦探×收藏×创作，一套动词（帮/问/记/建）、教程在世界里、首十秒只有一个按钮"搭把手"；验收仍按 D13 | m-v3-interact（交互）+ m-a4-engine（呈现）+ m-b1-output（包装文案） | 未做；设计正身 DESIGN/GAME-DESIGN-SYNTHESIS-v1.md；包装件（商店页四支柱/截图清单/反感自检）随首个可玩切片出 |

| **B40** | 人物图鉴与记忆纪念物（长青·收藏）：七面靠"问"逐步揭开成图鉴条目；被记住的事变成可摆的纪念物（店铺/街区）；图鉴=探索地图不是清单 | m-v3-interact + m-p1-resident | 未做；EVERGREEN-DEEPDIVE §二 |
| **B41** | 仪式与节日（长青·关系可庆祝）：居民"未了的事"里程碑事件；纪年日历（如"第二协议发布日"）成为可参与的节日 | m-w4-history + m-v3-interact | 未做 |
| **B42** | 街区发展阶梯（长青·玩家改变世界形态）：在 D15 之上加"结构基线迁移"——持续动作累积到阈值改变区的结构等级，进度看得见 | m-w3-settle + m-w1-regions | 未做；需裁决基线迁移规则 |
| **B43** | 可分享的编年史卡（长青·可复述可传播）：每周自动生成"这条街发生了什么"的图文卡（从事件流派生，确定性） | m-b1-output + m-v3-interact | 未做 |

| **B44** | 街区发展阶梯·零和化（D22 裁决）：ladder.py 代码已合入但**真实世界基线写回暂停**——缩放阈值下历史回放 36 次迁移全为上漂（事件流净偏正，新洲到顶 95），重算后六区全 growing，复发 D15 要修的病。改为零和：某区升 +3 必须由 90 天窗最差的区付 −3，无付款区则不迁（结构位是相对的，世界不整体变好）；每步 ±3、90 天窗、30 天防抖不变；写回前先跑 settle 复核九区状态分布不得回到"六区 growing"。验收=test_ladder 含零和用例 + 真实回放迁移列表含付款区 + 复核分布 | m-w3-settle | 未做；ladder 未接 advance.py，module.json writes 未登记 ladder 三路径 |
