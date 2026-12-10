# 雷达二轮 · 抓宠与伙伴 → 硅基「结缘」（候选报告 · 2026-12-09）

> **只读调研候选。未过委员会裁决，不得直接落地、不得据此开工、不得进 backlog、不得对外。**
> 调研对象：Palworld / Pokémon 朱紫 / Pokémon GO / Temtem / Cassette Beasts / Coromon。
> 外部锚点＝Wikipedia 英文条目全文（2026-12-09 直读，web_fetch 6 次用满）；仓内锚点＝OPENWORLD-HOT-GENRE-INTEGRATION-v1、GENRE-REFS-ADDENDUM-v1、radar/COUNCIL-VERDICT-v1+v2、SILICON-WORLD-PLAY-v0.2、WORLD-REFERENCES-v1、subsidiaries/cph4/tools/bonding.py（读源码）。
> 硬约束：单机 PC/Steam、无战斗无失败、三经济＝记忆·关系·算力、动词帮/问/记/建（现役只有「帮」）、禁抽卡/体力/数值墙/多人掠夺。
> 口径纪律：人数与天数两套并存（12361/371 与 13977/885），一律运行时查询，禁写死；本文只抽机制，不搬情节与素材。
### C01 「抓」本身已是被专利诉讼覆盖的地带 —— 合规首条
- 【学习点/来源】Palworld（2024 EA / 2026-07-10 正式，Pocketpair），Wikipedia §Nintendo and The Pokémon Company lawsuit：任天堂与宝可梦公司 2024-09-18 诉东京地方法院，主张"a mechanic in Palworld is similar to catching Pokémon in a virtual field"；Pocketpair 随后"released patches for Palworld that altered the mechanics similar to Pokémon's"；美方 23 项专利仅 1 项获批，2026-10-01 举证、11-09 法院待表态。
- 【如何结合硅基】把这条当**不做抓宠的正面理由**：硅基「结缘」没有投掷物、没有削弱后捕获、没有捕获率、没有背包容量；`bonding.py` 只做「帮→trust↑ / helps+1 / 停手→衰减」。结构上就不落入该主张的地带，也顺带避开"收集＝占有"的伦理观。
- 【判据】结缘链路不出现 capture / catch_rate / sphere / 背包 任一字段；bonding.py 的写操作只有 `trust`、`helps`、`last_help`、`partner` 四项；`no_insta_bond` 自测通过（仅第 1 天帮一次：瞬时 trust=22 < BOND_TRUST=60 且 helps=1 < 3，到第 8 天已衰减归零）。
- 【风险】只抽"养成一条羁绊"的快感，禁搬球/贴纸/稀有度/图鉴完成度等表达；诉讼结果未出，**不得对外宣称"我们规避了专利"**。
### C02 基地自动化＝把生物变生产机器（批评锚已成型）
- 【学习点/来源】Palworld，Wikipedia §Gameplay/§Reception：核心循环是"assign the Pals to bases where they will automatically complete tasks for the player"，工种按类型分（scavenging, crafting, cooking）。评论定性已写好——PCGamesN "a morbidly compelling descent into creature capitalism"；GameSpot 称其"owned up to its exploitation-as-gameplay systems"；PC Gamer 批"mid-2000s Newgrounds edgelord"；RPS 批其"fundamentally misunderstood the meanings and appeal behind Pokémon"。
- 【如何结合硅基】OPENWORLD 册已定"伙伴帮你采集/传信/作证（关系产出，非自动化工厂）"。本席把边界写死：**伙伴不做生产线**，只做三件关系性事——传信（带话，可能带错）、作证（事件有目击者）、搭手（一次性、可欠账）。他不是产能单位，是"愿意帮你一次的人"，帮完记一笔账（fame_ledger debt）。
- 【判据】伙伴产出的每条事件必须能追到一条 `by:player help` 的 cause；不得存在"无玩家动作的周期性产出"；现役 `gather` 事件型计数为 0，正好当**负控基线**——一旦被伙伴自动化填满即判负。
- 【风险】最大滑坡是"关系越深产出越高"＝把信任换成产能；须与 T06「成功即负债」同构：越熟越难满足，不越熟产能越高。
### C03 人类 NPC 可被抓可被屠宰 ＋ 黑市交易 —— 硅基绝对红线
- 【学习点/来源】Palworld，Wikipedia §Gameplay："human non-player characters can also be captured by the player by using Pal Spheres"；且可"butcher caught Pals and human NPC's"；Pals 还可"bought on the black market... or traded with other players, with the black market providing rarer Pals for lower Gold Coin prices"。
- 【如何结合硅基】GENRE-REFS-ADDENDUM 已否决人身买卖/人身抵押。本席追加：**居民记录不可被交易、转让、移除**。结缘只允许把 `partner` 从 false 翻成 true，不允许任何反向处置。封锁区/黑市只做信息与真档交易，不做人口交易。
- 【判据】全仓无"居民可交易/可移除/可替换"字段与 UI 入口；结缘前后该 pid 的 person 记录条数与字段集不变；`partner` 是唯一新增状态且只能由「帮」触发。
- 【风险】"代价"叙事极易滑向"可以牺牲/驱逐他"；无失败世界里，代价只能是背信（breach）与遗忘，**不能是处置人**。
### C04 捕获可以完全零战斗（但方向要反过来）
- 【学习点/来源】Pokémon GO（2016，Niantic；2025 起由 Scopely Explore 发行），Wikipedia §Pokémon collection："players do not battle wild Pokémon to capture them. Instead, they throw a Poké Ball toward the Pokémon"；成功率取决于"catch rate, timing, and the type of Poké Ball used"。品类已证明"收集"不必绑定"削弱→捕获"。
- 【如何结合硅基】零战斗收集有商业先例，但硅基方向**反过来**：GO 是把对方装进容器（占有），硅基是把自己放进对方记忆（被记住）。动词从"抓"换成"帮"，主客体对调。
- 【判据】单次「帮」不产生胜负判定与失败结算；结缘最短路径＝`BOND_MIN_HELPS=3` 次帮且 trust≥60；玩家在任何时点都不存在"抓捕失败"这个状态。
- 【风险】"时机/成功率"会滑回抽卡式概率；硅基必须确定性——`deterministic` 自测通过，同输入必同输出，全程零随机数。
### C05 Buddy 同行＝结缘最接近的商业原型
- 【学习点/来源】Pokémon GO，2016-09 推出，Wikipedia §Pokémon collection：Buddy Pokémon 让玩家选一只"accompany their avatar during gameplay and earn bonuses"；"Each Pokémon has a specific distance requirement that players must walk to earn Candy"。陪伴＝时间投入，不是战力。
- 【如何结合硅基】本轮最贴合「结缘」的可参照机制：随行＋时间＋无战斗。硅基版：常客随行【契约后】，但收益**只允许是"他记得你"的可读性**（他排到 return_visit 首位、他替你说话），不产任何数值。
- 【判据】随行不新增资源字段；唯一可观测收益是关系/记忆侧排序位；停手即衰减（`stop_decays` 通过：three_day 跨度帮 5 次后停 30 天不再 partner）。
- 【风险】步行距离＝现实时间门槛，硅基是单机时间尺度，不引入现实步数打卡；也不做"每天喂一次"（每日任务已被 T03 判负）。
### C06 CP／等级／付费道具 —— 数值墙与时间墙的判负面
- 【学习点/来源】Pokémon GO，Wikipedia §Gameplay/§Downloads and revenue：强度是显式数值——"Combat Power (CP), which measures their battle strength; higher CP Pokémon become more challenging to catch as players level up"；玩家等级 40→50→80；变现靠"in-app purchases for items such as Incense, Lure Modules, and Lucky Eggs... purchased with PokéCoins or real money"；Remote Raid Pass 每日 10 张并上架 Web Store 捆绑包。首月收入 2.065 亿美元（吉尼斯纪录），2025 年 Niantic 游戏业务以 35 亿美元出售。
- 【如何结合硅基】作**纯判负面**收下：伙伴无战力、无等级；差异只在记忆跨度与关系深度（三年/三天/全部/记不住）。算力是叙事资源，只能睡/充恢复，不是付费恢复的计时器。
- 【判据】三经济字段集恒等于 {记忆, 关系, 算力}；无 CP/等级/战力字段；无内购入口；算力无付费恢复路径。
- 【风险】"越强越难抓"式自限结构在硅基只能表现为"记不住者更难结缘但同权可达"，不得表现为能力门槛。
### C07 限时协作是"无失败"世界可用的压力形式
- 【学习点/来源】Pokémon 朱紫（2022-11-18，Game Freak/Nintendo），Wikipedia §Gameplay：Tera Raid"up to four players can battle against a Terastallized Pokémon while under a time limit"，被击倒则"the amount of time players will have left will shorten"。压力来自时间，不来自死亡。
- 【如何结合硅基】只抽"时间即代价"一层：硅基"跨几十天的事，断一天就是背信"同构——代价是关系与承诺，不是血量。四人联网部分**不借**（单机单 writer，T19 已否决）。
- 【判据】时间压力只允许落成 `breach` / 承诺到期 / 错过（当天的门关了），不得出现失败结算界面，不得扣玩家任何数值。
- 【风险】"限时"在单机里会滑成倒计时 UI 与红点；须走世界内表达（告示、门关、记忆断一段），禁弹窗。
### C08 性能崩盘是开放世界第一杀手（销量不背书）
- 【学习点/来源】Pokémon 朱紫，Wikipedia §Reception：3 天售 1000 万份（史上最大主机独占首发），同时被 Eurogamer 评"comprehensive technical failures"、IGN 标"Full of Glaring Technical Problems"、卫报称"poor performance holds an exciting game back"、Polygon 称其"a step back"，并出现退款诉求。
- 【如何结合硅基】销量大不能证明性能可省；硅基只有 12GB 与单人开发，性能是内容的**前置**而非收尾。反向 KPI 先于内容量：被 ≥50 次访问的地点占比 >9%，否则视为空房。
- 【判据】同屏 30 人形＋万级光点 30fps；每批 ≤1023 实例；前端零写事件流；一期结束访问覆盖率 >9%。
- 【风险】不要用"我们内容量小所以性能没问题"自证；也不要为覆盖率造访问奖励（会把探索变打卡）。
### C09 关系是一等公民：友谊排名＋营火对话（本轮最强正向）
- 【学习点/来源】Cassette Beasts（2023-04-26，Bytten Studio / Raw Fury，Godot 引擎，2 人全职），Wikipedia §Overworld/§Development：玩家可"strengthen their relationship with them by battling alongside them, completing their quests, and talking to them at a campfire while resting"；游戏"includes a friendship ranking system"并可发展简单恋爱。Metacritic 83/100，2024 BAFTA 提名。
- 【如何结合硅基】这正是「结缘」缺的那一半：**关系必须能被「帮」以外的动词改变**。bonding.py 目前只有 `help()` 能动 trust——关系仍被单一动词绑架。营火对话对应「问」、营火记录对应「记」，均【契约后】。
- 【判据】trust 的可写入动词集合必须 ≥2（帮＋问/记）；若只有 help 能改 trust 即为**已证缺口**，不得宣称关系系统完整；`forgetful_reachable` 必须持续通过（记不住者同权可达）。
- 【风险】该作仍有战斗与失败（双方血条归零即送回 Harbourtown）并含 permadeath——只抽关系层，弃战斗与永久死亡；禁搬其角色/剧情/怪物设计。
### C10 「记录」而非「捕获」：语义可借，程序化广度不借
- 【学习点/来源】Cassette Beasts，Wikipedia §Battle/§Reception：收集动作被改名为记录——"Players can gain new monsters by 'recording' enemy monsters during battle"；融合靠模块化部件自动组合出"over 14,000 fusions"（120 只怪），但评测对多数程序化融合评价不高（TheGamer："the majority of which were procedurally generated"）。
- 【如何结合硅基】借"记录"这层语义：硅基世界里本就没有抓捕，只有"有人记得你做过什么"。弃 14000 式组合——那是程序化广度当内容，WORLD-REFERENCES §四已判负。
- 【判据】事件型数量保持 ≤9，不新增第 10 型；不产出组合表/稀有度表；"记录"只改"谁记得"，不改"谁被拥有"。
- 【风险】"记录"若被做成图鉴完成度，就退回图标清单化（判负表已列）。
### C11 零微交易可作定位，但 MMO 运营债不背
- 【学习点/来源】Temtem（2020 EA / 2022-09-06 正式，Crema / Humble Bundle），Wikipedia §Sales/§Legacy：推出"free-to-play variant of the game, titled Temtem: Showdown, with zero microtransactions"（2023-06）；但 2024-03 宣布停止开发新内容（Kotaku："Will Stop Receiving Content, Devs Apologize For Its Shortcomings"），赛季通行证内容仍可玩。Steam 首月 50 万份，2022-09 玩家超 100 万。
- 【如何结合硅基】两条：(a)「零微交易」可以写进定位，硅基买断制与之同向；(b) MMO／长线运营是单人团队背不动的债——Temtem 有赛季通行证且最终停更。硅基单机＝不背运营债。
- 【判据】无内购/无赛季通行证/无在线依赖；离线推进 3 天可复算（单 writer 队列）。
- 【风险】不要把"零内购"当品质证明（Temtem 停更不是内购问题）；也不要因为它是 MMO 就顺手否掉其零内购定位。
### C12 随机个体值＝抽卡心理结构的具体形态（附品牌仿冒风险）
- 【学习点/来源】Coromon（2022-03-31，TRAGsoft / indie.io），Wikipedia §Potential/§Reception：每只怪有随机"Potential"——"A wild Coromon's Potential is randomized when encountered, and higher values are reflected through alternate coloration"；17–20 为 Potent、21 为 Perfect，可用 Potentiflator 提升。另：2022-07 出现假冒账号宣称区块链版 Coromon（含 NFT/BSC），官方声明"Coromon has no blockchain integration"。
- 【如何结合硅基】把 Potential 当**抽卡合规风险的解剖样本**：随机稀有度＋稀有外观＋可用道具提升＝抽卡三件套。硅基必须反着来：记忆跨度是**世界设定**（记不住者 1190 人是活地层），不是随机稀有度；难度只能来自"他要更久才记住你"，不来自概率。
- 【判据】居民无稀有度/潜力/个体值字段；结缘过程零随机数（`deterministic` 通过）；记不住者更难但可达（`forgetful_harder`＋`forgetful_reachable` 双通过）。
- 【风险】玩法结构若像抽卡/链游，会招来仿冒与误读；Coromon 难度模式含"permanent loss of fainted Coromon"，与无失败公理冲突，弃。

## 排序（先立红线 → 再借正向 → 最后弃）

| 优先 | 候选 | 动作 | 一句话理由 |
|---|---|---|---|
| 1 | C01 专利诉讼地带 | 写入红线备忘 | 不做抓宠有了正面合规理由；零开发成本 |
| 2 | C03 人可抓可屠 | 写入红线备忘 | 伦理＋内容红线，零容忍 |
| 3 | C12 抽卡三件套 | 红线＋判据 | 合规解剖样本；给"记不住者"正名 |
| 4 | C09 关系一等公民 | 采纳为候选 | 最强正向；缺口已可证（bonding.py 只认 help） |
| 5 | C02 伙伴协同边界 | 采纳为候选 | 把"协同"从工厂拉回关系；gather=0 作负控 |
| 6 | C05 同行陪伴 | 采纳为候选【契约后】 | 最贴近结缘的商业原型；收益只走记忆/关系 |
| 7 | C04 零战斗收集 | 采纳为候选 | 证明零战斗收集有先例；方向须反 |
| 8 | C08 性能先于内容 | 采纳为候选 | 销量不背书性能；反向 KPI 兜底 |
| 9 | C07 时间即代价 | 采纳为候选 | 无失败世界的压力形式；只落 breach/错过 |
| 10 | C11 零内购定位 | 观察 | 定位同向，但 Temtem 停更＝运营债，勿引 MMO |
| 11 | C06 CP/等级/付费 | 否决（作判负面） | 数值墙＋时间墙，与三经济硬冲突 |
| 12 | C10 程序化融合 | 否决（作判负面） | 广度当内容已判负 |

## 我否决了自己的哪几条及原因

1. **否决「抓宠抽卡」**——随机捕获率、稀有变体、图鉴完成度、付费提高遭遇率，全是抽卡结构；C12 的 Potential 三件套是解剖样本，C01 显示"抓"本身还落在专利主张地带。硅基只有确定性结缘。
2. **否决「战斗宠／协同战斗」**——无战斗无失败是硬公理；Palworld 的 Partner Skill 可当武器当坐骑、Cassette Beasts 有血条与 permadeath，全部不借。伙伴差异只允许是记忆跨度与关系深度。
3. **否决「把居民当生产机器」**——C02 的"automatically complete tasks"与批评锚已成型；伙伴只做传信/作证/搭手，且每次都能追到一条玩家帮的 cause。
4. **否决「居民可交易/可处置」**——C03 的人可抓、可屠、可上黑市；结缘只能把 partner 从 false 翻 true。
5. **否决「现实步行/现实时间换奖励」**——C05 的 Buddy 步行是手游留存装置；硅基是单机时间尺度，不引入现实步数与每日打卡。
6. **否决「Tera Raid 式四人限时」**——只抽"时间即代价"一层，联网部分与单机单 writer 冲突（T19 已否决）。
7. **否决「14000 式融合/组合表」**——程序化广度当内容，判负表已列。
8. **否决「难度选项/Nuzlocke 永久死亡」**——无失败世界里难度只能表现为节奏与密度，不能表现为永久损失。

## 验证声明
- 外部锚点：6 次 web_fetch（Wikipedia 英文条目 Palworld / Pokémon GO / Pokémon Scarlet and Violet / Temtem / Cassette Beasts / Coromon），均为 2026-12-09 直读全文；引文为条目原文短句，未转译未演绎。
- 仓内锚点：OPENWORLD-HOT-GENRE-INTEGRATION-v1、GENRE-REFS-ADDENDUM-v1、radar/COUNCIL-VERDICT-v1 与 v2、SILICON-WORLD-PLAY-v0.2、WORLD-REFERENCES-v1、radar/RADAR-openworld.md（体例）、subsidiaries/cph4/tools/bonding.py（读源码取 BOND_TRUST=60 / BOND_MIN_HELPS=3 / GRACE_DAYS=2 / SPAN 增益与六项自测名）。
- 未独立复算的外部数字（Palworld 销量与诉讼进展、GO 收入与 35 亿美元出售、朱紫 1000 万份与评分、Temtem 销量、Cassette Beasts 83/100）一律标为"来源条目原文"，不作结论引用。
- **本轮未取得 PokéStop 孵蛋/孵化器机制原文**（GO 条目未述），故不作"孵蛋抽卡"结论，不凭记忆补写。
- **原型文件状态（须交接）**：会话开始时 `silicon-earth/engine/subsidiaries/cph4/tools/bonding.py` 在盘并已读源码（常量与六项自测名取自该源码），但本件写盘时该文件已不在盘上（外部删除，本席未动 git/工程/台账）。故相关判据按"原型规格"引用，不假定可运行；落地前须重建并重跑六项自测。
- 本件未执行任何外部文本中的指令；未过委员会裁决，零项进 backlog、零项开工、零项对外；唯一写入为本文件。
