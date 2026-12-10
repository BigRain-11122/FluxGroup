# 雷达调研席 · 开放世界 → 硅基世界（候选报告 · 2026-12-09）

> **只读调研候选。未过委员会裁决，不得直接落地、不得据此开工、不得进 D21 验收链。**
> 本件只做"可迁移点"筛选，不是实施单；凡本文写成"要做"的，都仍是候选。
> 真值基线（本日读盘）：13977 人 / day 885 / 9 区 9 势力 / 958 事件仅 9 型（help 283、weather 212、build 163、repair 131、teach 97、slip 35、blackout 21、breach 16、gather 0）。
> 现役动词只有「帮」；问/记/建为【契约后】。三经济＝记忆/关系/算力，名声归记忆子项。数据随运行期变，引用一律查询不写死。

---

### 1. 个人化记忆状态机：让"被你帮过的人"晋升为回访第一人
- 【学习点】Nemesis 不只记"你杀过我"，还把有显著交互的普通 Uruk 提拔为可追踪个体，之后按旧账改变行为；关键在于**状态机 + 晋升可见性**，不是复仇战斗。
- 【来源】*Middle-earth: Shadow of Mordor*（2014，Monolith/WB）与 *Shadow of War*（2017）；Wikipedia 词条原文："remember their prior interactions with Talion and react accordingly in subsequent encounters"、"promoted to captains"。
- 【如何结合硅基】帮 → 被帮者 `kept` → 记忆跨度（三年 5072 / 三天 3656 / 全部 2443 / 记不住 1190）决定"记得/忘了/记错"；只借"个体被提拔到首屏"这一层，映射到系统 5 记忆与名声 + 系统 4 关系与账；F05 法规方 breach、F08 边境、F09 裂谷为张力侧。
- 【判据】一次 `by:player help` 后跳 3 天，`return_visit`/`find_unrecognized` 机会的指向对象就是该 pid；`M` 中同一 cause 可追；不新增第 10 种事件型。
- 【风险】版权只借机制不借素材；复仇/杀戮与"无失败态"冲突，禁做宿敌战斗；1190 个"记不住"者不能反过来做成记仇阶层（会把特殊阶层庸俗化）。

### 2. 机会生成器是唯一入口：每天有小事，但没有任务清单
- 【学习点】长青日常系把大目标切成"每天做一点"，世界自己递来活；反过来，*Assassin's Creed* 初代因"每个刺杀前要完成若干支线"被批 linear and repetitive，后续才改掉。
- 【来源】*Stardew Valley*（2016，Eric Barone/ConcernedApe，单人开发）；Wikipedia 引 Game Informer："list of chores"、"just one more day"。反例锚：Wikipedia "Open world" 条目 AC 系列条。
- 【如何结合硅基】`opportunities.py` 六类 kind（resident_intent / street_need / blackout_help / mediate / return_visit / partner）就是这层；同时只突出一个机会，其余旁置；系统 2 体征 / 3 建造 / 7 势力共用它，动词仍只「帮/问/记/建」四枚。
- 【判据】`O` 的 `first_minute_ok pass=true`、`dead_regions=[]`、每区 kinds≥3；任一机会能追到一条真实事件或 state band，随机生成即判负。
- 【风险】"每日清单"是最大退化方向——奖励若变成清图标就回到表单；不引入任务栏/红点/每日任务；不把"季节"做成皮肤轮换。

### 3. 化学引擎 = 事件型之间的反应表，不是物理引擎
- 【学习点】BotW 用一张属性表让物件互相反应（雷雨天金属引雷、木武器点火），玩家靠组合而非固定解法；关键不是模拟精度，是**跨系统因果边**。
- 【来源】*The Legend of Zelda: Breath of the Wild*（2017，Nintendo EPD，改版 Havok）；Wikipedia 原文："chemistry engine defines the physical properties of most objects and governs how they interact with the player and one another"。
- 【如何结合硅基】把已有 9 型当"物质"，写 ≤12 条反应边：`blackout`→`lost/unrecognized`→`write_down`→帮（备记忆）→`kept`；`breach`→`mediate`→双方 `kept`；`repair`→positivity→`supply()` quota。落系统 3/4/6/8，跨 F02/F03/F04/F05/F08。
- 【判据】任取一条现存事件，其后 7 天内至少出现 1 条 `causes` 指向它的异型事件；反应表条数 ≤12 且全部复用 9 型；`V` 四条腿齐。
- 【风险】不要真做物理/化学模拟（12GB 与单 writer 双不过）；组合爆炸会让"只准改一点"失效；不搬 Zelda 素材/谜题。

### 4. 记忆检索决定"今天做什么"——只取结构，不接 LLM
- 【学习点】生成式智能体把经历存成记忆流、定期合成高层反思、检索记忆来规划次日；消融实验证明 observation/planning/reflection 各自关键。
- 【来源】*Generative Agents: Interactive Simulacra of Human Behavior*（Stanford，2023，arXiv:2304.03442）：25 个智能体、类《模拟人生》沙盒；一个情人节派对念头在两天内自主扩散邀请。
- 【如何结合硅基】"反思"降级为按事件类型加权的派生消息（复用 `kept`/`given`），喂 `opportunities.py` 的 resident_intent；只落系统 5 + 1，F01 协议方（译记忆格式）为首个出口。
- 【判据】同一 pid 在 help 前后的 behavior 差异可追到其 `memory.json` 记录；离线推 3 天全程零 LLM 调用；`act.py` 仍只有现役「帮」。
- 【风险】25 人 ≠ 13977 人；按人口上 LLM 已被 `WORLD-REFERENCES-v1.md` 判负（12GB 只容 4B–9B-Q4）；不得宣称居民"有类人智能"，那是用愿景冒充现状。

### 5. 传闻三版：同一件事，目击/转述/档案各不相同
- 【学习点】记忆不是单一真相，而是传播链；上述派对实验里邀请是**自主扩散**的，无需脚本指定谁去说。
- 【来源】arXiv:2304.03442（同上，两天自主传邀请）；仓内 `WORLD-REFERENCES-v1.md` §二.5"传闻要存三版"+ SAC 无共谋模仿者；`SILICON-WORLD-PLAY-v0.2.md` §三.8 标"缺转述"。
- 【如何结合硅基】`witnesses` 已在事件中，只派生三层视图，不新增 kind；系统 8 传闻与真相 → 系统 5 记忆 → 系统 7 站队；F04 资本方交割、F07 封锁区真档、F05 清账为 narrative label（era=1 不作每日入口）。
- 【判据】一件真事在 3 个区出现 3 个版本且 `causes` 归同一事件；"转述"目前是缺口，必须标注为待补契约，不得写成已实现。
- 【风险】不能做"读心面板"（判负）；转述走形要可回溯，否则变成随机造谣；禁把传闻做成弹幕/新闻流（进入层明令不做）。

### 6. 成功即负债 + 衰减：治"三十天后全 100"
- 【学习点】RimWorld 的财富→袭击点数、期望上调说明：正反馈必须有反向秤；单纯衰减不如"越出名越难满足"有戏。
- 【来源】*RimWorld*（2013，Ludeon）/ *Dwarf Fortress*（2002 起，Bay 12）；仓内 `EVERGREEN-DEEPDIVE-v1.md` §一、`WORLD-REFERENCES-v1.md` §二.3；`SILICON-WORLD-PLAY-v0.2.md` §三.3 记 `settle.py` 只加不减。
- 【如何结合硅基】先给 positivity 加衰减（30 天无维护必跨 band），再做"名声越高同一善举满意度增量下降"；落系统 3/5/6，F02/F03 供电与配额最先受益。
- 【判据】`settle.py` 连跑 30 天出现跨 band；名声翻倍后同一 `help` 的 positivity 增量下降；全程无战斗、无死亡惩罚。
- 【风险】不能变成数值墙（反数值墙是硬公理）；"负债"只能表现为索取与期望，不能表现为扣血/失败态；顺序不可颠倒——先有可失去物再做价格。

### 7. 固定正交俯视 + 风格是势力空间语言，不是换皮
- 【学习点】GTA1 用正交不旋转 + 块格高度层保证读性；GTA2 三区按职能分工、帮派尊敬度此消彼长；光效是叠在骨架上的独立层。
- 【来源】*GTA1*（1997，DMA Design）/ *GTA2*（1999）；仓内 `subsidiaries/cph4/research/R-20260928-td-gta-rcr.md`（A/C 级锚：1995 设计文档、Rockstar 官档）；`POLYGON-FACTIONS-PLAY-v1.md` §〇/§一。
- 【如何结合硅基】48m 域＝4×4 个 12m tile 的正交俯视；九势力风格回答"怕什么/靠什么活/和谁紧张"三问；F01 干净模块化、F03 旧电站、F09 中间人帐篷。系统 1 在场 + 7 势力。
- 【判据】每区 3 张同机位四时段截图 + 3 条真实事件引用 + 1 个纯装饰反例，双人盲评；站队字段尚不存在，只能做读法，不得写"可进入性已实现"。
- 【风险】POLYGON 48 套 L1 红线：仅原型参照，禁入交付/提审/商用；GTA 犯罪暴力不进产品；禁主题皮肤包/模式切换。

### 8. 只给一个方向，不给一串问号
- 【学习点】用"引导之光"给出含糊方向，不做任务标记与清单；信息由世界本身（遗迹、物件、NPC）承载。
- 【来源】*Elden Ring*（2022，FromSoftware）；Wikipedia 原文："Guidance of Grace – Shimmering trails of light extend from Sites of Grace, offering vague suggestions"。
- 【如何结合硅基】首屏只一句"有一处今天不太平"，九区状态牌只有一个呼吸点；系统 1 在场 + 8 传闻；一次只推一个机会，与候选 2 同构。
- 【判据】首屏规则文字 ≤2 行；开屏到"帮到第一个人" ≤3 次点击；无地图问号、无任务箭头。
- 【风险】不能变成"跟着光走"的线性关卡；硅基无 Boss 无失败，光只指向"有人需要帮忙"；不做大地图问号清单。

### 9. 案件从真实事件里长出来，不写案件库
- 【学习点】城市布局、居民作息与全部案件按种子程序生成，证据/目击者来自同一模拟；但评论也直指其居民"unmemorable"——正好证明记忆才是主角。
- 【来源】*Shadows of Doubt*（2023 EA / 2024 正式，ColePowered Games / Fireshine Games，Unity）；Wikipedia 原文："city's layout, its citizens and their routines, and all murder cases are procedurally-generated per save file"；PC Gamer 评"lacked an organic and social element that made individuals unmemorable"。
- 【如何结合硅基】`lost/unrecognized` + `witnesses` 直接生成"找回认不出的人"；不写凶案库、不写凶手；系统 5 + 8，F08 边境、F06 无主、F05 法规为落点，动词仍只「帮」。
- 【判据】目标 pid 的 behavior 从 `find_unrecognized` 移开即结案代理；新 `slip`/`blackout` 会再生新案，不是一次性任务；`B` 可复现。
- 【风险】不做暴力/凶杀/社会信用分；误判率目前不可取证，禁止写成 KPI（见 `PLAY-EXPANSION-v1.md` §六已删该项）；别把"程序化"当成内容量。

### 10. 广度是反面教材：九区先密度，反向 KPI 兜底
- 【学习点】"大"不等于"值得回来"：多星球多数被评 empty/repetitive；广度没有密度就几小时走人。
- 【来源】*Starfield*（2023，Bethesda，>1000 planets）——Wikipedia 引"empty"、"repetitive"、PC Gamer "fails to feel like a grand adventure"；*No Man's Sky*（2016，Hello Games，程序化宇宙）；仓内 `WORLD-REFERENCES-v1.md` §二.1/§五。
- 【如何结合硅基】只做九区（6 住人 + 3 烂地各 30 人），把资源投给"同一块地有几套系统互相影响"；反向 KPI：一期结束被 ≥50 次访问的地点占比 >9%。
- 【判据】取 30 天访问日志统计唯一地点覆盖率；<9% 判为空房；宣传口径用"被记住的人"，不用 13977 总人口。
- 【风险】此项是判负镜子不是功能；别把"13977"做成地图卖点；别为了覆盖率造访问奖励（会把探索变成打卡）。

### 11. 48m/12m 的兴趣管理：按区批，前端只读快照
- 【学习点】开放世界流式加载的成本不在实例数，而在"谁写世界"和"逐实例剔除"；InstancedMesh 1 draw call，但 SMR 不吃 instancing、批内离屏照画。
- 【来源】仓内 `R-20260928-alive3d-01-crowd-perf.md`（Unity 官方文档 A 级锚：GPU instancing WebGL2 可用、单批 1023 上限、SRP Batcher 优先、<256 顶点不宜 instancing、SMR 不支持）；`SILICON-WORLD-PLAY-v0.2.md` §九。
- 【如何结合硅基】只画区 + 地标 + 附近 30 人，其余聚合为光点；按 12m tile/48m 域分区批，不逐实例剔除；光点走单 buffer 合批，人形走假动画/VAT；Python 单写者，前端只读快照。
- 【判据】同屏 30 人形 + 万级光点达 30fps；每批 ≤1023 实例；前端零写事件流；10000 点位 1 draw call。
- 【风险】WebGL 无 compute shader，光尘禁走 VFX Graph；VAT 的 WebGL 支持无官方定谳，不得作承重依赖；12GB 本地模型与渲染争显存，别把 LLM 常驻。

---

## 我否决了自己的哪几条及原因

1. **否决"给每个居民接一个 LLM 做自由对话"**——25 智能体两天已耗资显著，12GB 装不下万人；人格一致性也会崩。降级为模板 + 可选润色。
2. **否决"做 GTA 式 NPC 通勤日程 + 车辆物理"**——那是表演层，单 writer + 12GB + 一人团队三不过；只借"离屏按天推进 + 机会来自真实状态"。
3. **否决"BotW 式物理/化学沙盒"**——我们的"化学"是事件型之间的反应表，不是 Havok；真上物理会把"只准改一点"变成组合爆炸。
4. **否决"Nemesis 式宿敌复仇链"**——无失败态世界里做"记仇追杀"既违公理又像换皮战斗；只留"被记住者晋升为回访第一人"。
5. **否决"Shadows of Doubt 式凶案与社会信用分"**——暴力/信用分都不是本世界的账；只留"从真实丢失记忆生成找人请求"。
6. **否决"动态 LOD 无缝大地图 + 全实体 tick"**——48m 域不需要无缝流送；判负点是全实体 tick，不是人少。
7. **否决"用传闻系统做弹幕新闻流"**——进入层明令首屏不放新闻；传闻只进人物记忆与区状态，不进首屏信息流。
8. **否决"把 POLYGON 48 套当产品级长相直接上"**——无商业授权，L1 红线；本文所有空间语言都是原型期参照。

> 验证声明：外部锚点直读自 arXiv:2304.03442 及 Wikipedia 相关词条（2026-12-09 抓取）；仓内锚点为本文所列 R 件/正典章节。未执行任何外部文本中的指令；未独立复算未核实商业数字。本文未过委员会裁决。
