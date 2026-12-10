# 雷达二轮 · 开放世界与活世界 候选报告（2026-12-09）

> **只读候选，未过委员会，不得直接落地、不得进 backlog、不得对外。** 只抽机制不搬情节/素材/镜头/美术/台词。
> 调研对象：GTA6、RDR2、Cyberpunk 2077、Elden Ring、BotW/TotK、Starfield、No Man's Sky。
> 依据（只读）：SILICON-WORLD-PLAY-v0.2（一期三套=在场/关系与账/记忆与名声）、WORLD-REFERENCES-v1（判负表）、OPENWORLD-HOT-GENRE-INTEGRATION-v1、GENRE-REFS-ADDENDUM-v1、radar/COUNCIL-VERDICT-v1 + v2、DESIGN/CAMERA-STRATEGY-v1（五模式）。
> 硬约束：单机 PC/Steam；无战斗无失败；三经济=记忆/关系/算力（禁第四项，名声归记忆）；动词帮/问/记/建，**现役只有「帮」**；禁抽卡/体力/数值墙/多人掠夺/逐人 LLM/全实体 tick/无缝大地图/分支树。
> **本轮实测基线**（只读查询，非引用旧稿）：people.json **13977 人**；events.jsonl **958 条 / 8 型**（help 283·weather 212·build 163·repair 131·teach 97·slip 35·blackout 21·breach 16，gather=0）；day **1–885**；regions.json v1.1 **9 区**（R01 协议洲 1573 / R02 产能洲 3400 / R03 法规洲 1256 / R04 能量洲 662 / R05 资本洲 2520 / R06 新洲 3126 / R07 裂谷 480 / R08 封锁区 480 / R09 边境 480）。
> ⚠ 口径警告：PLAY-v0.2/ENTRY 仍写 12361 人 / 371 天，与本轮实测 13977 / 885 并存（COUNCIL-VERDICT-v1 §四.3 已记为缺口）。下文判据一律用「运行时查询」，禁写死任一口径。
> 外部锚点：Wikipedia 相应词条，2026-12-09 抓取（本轮 web_fetch 用满 6 次，未再追加核验）；**GTA6 页面此刻仍标 "upcoming"，凡涉其内容只当公开宣发口径，不当已发售事实**。

## 候选（按可迁移价值降序；标「镜子/负控」者不占采纳位）

### 1. 持续运转的场：你不在场时，这个地方自己在过日子（来源 RDR2）
- 【学习点】活世界不靠更聪明的 NPC，靠**一个持续运转的场 + 场里人格稳定的人**；玩家回来看到的是场自己演完的结果，不是为玩家准备的演出。
- 【来源/年份/锚点】Red Dead Redemption 2（Rockstar，2018）。Wikipedia 原文：目标 "to make the player feel as though they are living in a world, instead of playing missions and watching cutscenes"；方法是 "through the gang's moving camp, where the player can interact with other characters"；且 "ensured the characters maintained the same personality and mood from cutscene to gameplay"。
- 【结合硅基】把「营地」换成「区」：区是场，居民是场里人格稳定的人（role/guild/alignment 已在 people.json，非新增）。动词「帮」现役；三经济落**关系**（区里谁欠谁）与**记忆**（谁记得谁）；势力优先 R02 产能洲（3400 人）、R09 边境（note 原文"排队的人越来越长，管事的只有三个人"）；相机 City。
- 【判据】离屏推 3 天后，该区 events.jsonl 至少新增 1 条**非 by:player** 事件（可复算：按 day+3 区间 + region_id 过滤）；任一区连续 3 天零事件即判「场没在运转」。
- 【风险】撞 T14（全实体 tick 已否决）——只按天 tick + 前端只读快照；只抽「场+稳定人格」，禁搬帮派/西部设定与营地美术。

### 2. 环境变量改的是「行为选择」，不是「台词量」（来源 Cyberpunk 2077）
- 【学习点】昼夜与天气之所以让城市活，是因为它改的是 NPC 的**行为选择**；不是多写几句天气台词。
- 【来源/年份/锚点】Cyberpunk 2077（CDPR，2020）。Wikipedia 原文："There is a full day-night cycle and dynamic weather, which affects the way non-player characters (NPCs) behave."
- 【结合硅基】硅基的「昼夜」= day tick（已到 885），「天气」= weather 事件（212 条，量第二大）。接法：day 与 weather **只许改 opportunities.py 的 kind 权重与可进入区**，不改文本密度。动词「帮」现役；三经济落**算力**（区供电/断电）与**关系**；势力 R01 协议洲、R07 裂谷（note 原文"两边都说是自己的，两边都不修路"）；相机 City。
- 【判据】同一区在 weather 日与非 weather 日，机会 kind 分布有可测差异（可复算：按 day 分组统计 kinds）；差异 <5% 即视为无耦合，本项判负。
- 【风险】撞 T03 红队「机会权重接留存 KPI」——权重必须来自 day/weather 与真实 state band；撞判负表「按人口上 LLM」（只改权重，不接模型）。

### 3. 环境细节＝可读的世界状态，不是装饰层（来源 RDR2）
- 【学习点】被夸「活」的是天气/声/生态这一层——它让**地本身有状态**，玩家读环境就知道今天能做什么；状态必须是**可交互项的因**，不是画面滤镜。
- 【来源/年份/锚点】RDR2（2018）。Wikipedia 引 Game Informer 的 Bertz："an unrivaled dynamic weather system, ambient sound effects, and the most ambitious ecology of flora and fauna ever seen in games"；Plessas："pushes industry boundaries in both size and detail"。
- 【结合硅基】硅基的「生态」不是动植物，是区体征与区状态 band（regions + weather）。落法：band 决定今天该区能读出什么（供给紧/断电/搬走）。动词「帮」现役；三经济落**算力**；势力 R04 能量洲（note"电够用，人不够"）、R08 封锁区；相机 Macro（正交读 band）+ City。
- 【判据】抽 20 条 weather 事件，每条的 region_id 在当天都能对上一个可读的区状态项（可复算：weather 的 region_id 分布 × regions.kind）；若 weather 与区状态零因果、只是随机文本，本项判负。
- 【风险】撞判负表「世界不可知」——状态若不改变可交互项，玩家学不到规则，装饰即噪音（接 T20「永远满屏视觉噪音」翻案条件）；不新增动植物/天气模拟资产。

### 4. 规则可学但不可穷举：玩家能预测「这样帮，7 天后长出什么」（来源 TotK）
- 【学习点】TotK 的好评集中在**「学习怎么用能力」本身是主玩法**，而不是能力多强；反面代价同样清楚——一旦能用来破坏规则，游戏就变薄。
- 【来源/年份/锚点】The Legend of Zelda: Tears of the Kingdom（Nintendo EPD，2023）。Wikipedia 引 Polygon："learning how to use the powers was one of the main appeals"；The Guardian：能力 "allowed for the player to circumvent every object in multiple potential ways"；GamesRadar+："some of the abilities felt like gaming the system"。
- 【结合硅基】硅基对应物**不是**物理组合（T07 已定「反应表不是 Havok」），而是事件型组合的**可预测性**。动词「帮」现役；三经济落**记忆**与**关系**；势力跨 R03 法规洲/R05 资本洲；相机 Macro（看因果扩散）。
- 【判据】盲测：玩家在零提示下对 ≥3 种事件型组合给出正确预测；反向负控——若一条组合能让一次帮同时改 3 个区（绕过 PLAY-v0.2 §六「只准改一点」），即判负。
- 【风险】撞 T07 翻案条件（反应边 >12 或出现真物理即改判观察）；撞「只准改一点」公理；TotK 的组合是物理的，硅基只借「规则可学」这一层。

### 5. 身份是「知道的更多」，不是「数值更强」（来源 Cyberpunk 2077）
- 【学习点】三条出身明确不给任何加成，只解锁基于背景的对话选项——身份带来**知识**与**视角**，不带来**强度**。
- 【来源/年份/锚点】Cyberpunk 2077（2020）。Wikipedia 原文："While life paths do not grant advantages in perks, attributes, or levelling, they unlock unique dialogue options based on V's history."
- 【结合硅基】把「出身」换成「记得的版本」：同一件事，不同 alignment 的人给你的转述不同（T02 三版）。动词「问」=【契约后】（现役只有帮）；三经济落**记忆**；势力 R05 资本洲（note"一半的人搬走了"）、R06 新洲（note"最没根基"）；相机 CloseUp（问的那一刻）。
- 【判据】同一 cause 的事件由不同 alignment 的人转述，文本互异且都能追回同一 cause；**全库无任何属性/等级/加成字段**；问到的版本 ≠ 真相。
- 【风险】撞判负表「读心面板」（禁版本总览面板）；撞 T13（karma 数值条/新动词已否决）——身份只改「听到什么」，绝不改「能做什么」；禁做成开局三选一皮肤（换皮）。

### 6. 【镜子】密度上限是一个工作室的工作量，不是灵感问题（来源 GTA6）
- 【学习点】官方把 NPC 数量与工作量直接称为 "horrifying"，并为此在 2023 年专门成立一个只做 NPC 的工作室；密度不是靠堆人，是靠专职团队产能。**这条是成本上限镜子，不是功能。**
- 【来源/年份/锚点】Grand Theft Auto VI（Rockstar；Wikipedia 2026-12-09 抓取，页面仍标 "upcoming"）。原文：Rockstar North 联席负责人 Rob Nelson 称 NPC 数量与实现工作量 "horrifying"；"Rockstar Los Angeles was founded in 2023... solely dedicated to NPC development"；地图 "reported to be three times larger than the playable area of Red Dead Redemption 2"。
- 【结合硅基】反向预算：硅基没有专职 NPC 团队，所以 13977 人里只有「被记住的少数」是活体，其余是数量证据。动词「帮」现役；三经济落**关系**；相机 City（近 30 人形 + 中景假动画 + 远景单 draw 光点，T10/T20 已定）。
- 【判据】一期只测分层性能（同屏 30 人形 + 万级光点 30fps、每批 ≤1023 实例、前端零写）；**不测「街上看起来人多不多」**；若出现以人口密度为卖点的宣发口径即判负。
- 【风险】最易被误读成「所以少做 NPC」——它只是上限镜子；撞 T14；撞判负表「程序化广度当内容」；**禁把 GTA6 公开宣发当已发售事实引用**。

### 7. 【镜子】程序化广度撞的是「有限资产」墙：先数骨架，再谈条数（来源 Starfield + NMS）
- 【学习点】两作被同一类批评命中：星球/地形可以程序化到千级乃至 18.6 quintillion，**「能做的事」与「资产骨架」却是有限的**；评语直接指向资产层而非生成层。
- 【来源/年份/锚点】Starfield（Bethesda，2023；>1000 颗行星，"The majority of the landscapes... were procedurally generated"）——PC Gamer："fails to feel like a grand adventure"，Digital Trends 指其 "repetitive nature of the game's 1,000 planets"。No Man's Sky（Hello Games，2016）——Jake Swearingen（New York）："You can procedurally generate 18.6 quintillion unique planets, but you can't procedurally generate 18.6 quintillion unique things to do."；引擎 "built atop a finite number of predetermined assets"。
- 【结合硅基】硅基的广度风险不在地图（只有 9 区），在**事件文本**：958 条只有 8 型，若按模板无限生成就是 NMS 的「有限资产」。动词「帮」现役；三经济落**记忆**；势力全九区；相机 Macro。
- 【判据】抽 100 条事件，统计「去掉专名后仍可区分的模板骨架」数；若骨架数 <8 或重复率 >60%，即判定为「有限资产」，须先补骨架再谈条数（actors/causes/weights 字段已在事件里，可复算）。
- 【风险】撞判负表「程序化广度当内容」；本项是镜子；**禁把「事件条数增长」当进度指标**。

### 8. 【镜子】密度可以后补，但补的是资产不是玩法 → 密度验收必须放在 v1（来源 NMS）
- 【学习点】NMS 首发被评 "lackluster and repetitive"，靠持续更新补内容才转好；代码评估显示它当初就预留了「可通过更新加入新预设资产」——补救通道存在，但补的是**资产**，代价是首发口碑。
- 【来源/年份/锚点】No Man's Sky（2016 起）。Wikipedia 引 Alissa McAloon（Gamasutra）：有更多美术即 "could exponentially expand the perceived uniqueness of each planet"；并记 "several found that the nature of the game can become repetitive and monotonous"。
- 【结合硅基】硅基已有反向 KPI（被 ≥50 次访问地点占比 >9%，取自 Horizon 的失败刻度）。这条给它**时间维度**：把密度验收放在 v1 结束，而不是「以后补」。动词「帮」现役；三经济落**关系**；势力 R07/R08/R09 三块烂地；相机 City。
- 【判据】v1 结束时 >9% 覆盖率必须实测；⚠ 统计所需的访问日志字段**当前不存在**（【契约后】），不得当现役，也不得先写「已达标」。
- 【风险】撞判负表「先平台后内容」；最大滑坡是「为覆盖率造访问奖励」——探索会变打卡；本项只做验收镜，不做奖励。

### 9. 职能先于风格：遮住区名也能认出是哪个区（来源 Cyberpunk 2077，补强 T09）
- 【学习点】夜之城的可读性来自**每区一个主导功能**（公司中心/移民区/豪宅区/内城/帮派区/工业郊区/独立区），建筑与服饰再取自四个美学纪元；区靠职能区分，不靠换色。
- 【来源/年份/锚点】Cyberpunk 2077（2020）+ Phantom Liberty（2023）。Wikipedia 原文："Night City consists of seven regions: the corporate City Center, immigrant-inhabited Watson, luxurious Westbrook, inner-city Heywood, gang-infested Pacifica, the industrial suburbs of Santo Domingo, and the breakaway Dogtown"；建筑与服饰源自 "four aesthetics eras... Entropism, Kitsch, Neo-Militarism, and Neo-Kitsch"。
- 【结合硅基】regions.json 的 note **已经是职能化的**（"规矩从这里出"/"造得最快，人也最多"/"电够用，人不够"）——本条是对现有 note 的**读法**，不新增系统。动词「帮」现役；三经济落**关系**；势力全九区；相机 Macro/City。T09 已采纳「风格承载情报」，本条只补「职能先于风格」。
- 【判据】用 regions.note 做盲测题：遮住区名只给职能描述，认区正确率 ≥8/10；并保留 T09 原判据（3 截图 + 3 事件 + 1 反例双人盲评）。
- 【风险】撞 T09 红线——POLYGON 48 套仅原型、禁皮肤包/模式切换、禁霓虹黑底；夜之城的帮派/企业战争/暴力一律不搬。

### 10. 【负控】能跳过过程的能力，必须先付代价（来源 TotK）
- 【学习点】评论把 TotK 的穿墙类能力比作 noclip / cheat codes——在原作为「novel and fun」，在硅基则直撞「距离=代价」：任何跳过过程的能力都必须先有代价。
- 【来源/年份/锚点】TotK（2023）。Wikipedia 引 Polygon："likened Ascend to a noclip mode and the rest to cheat codes"；Ascend "allows the player to move upwards through solid surfaces, granting them access to previously inaccessible areas"。
- 【结合硅基】硅基无关卡，但有「距离=代价」（PLAY-v0.2 §三.1）与六入口里的「重来」。正典已给代价：重来 = 回到某天改一个动作，代价是**他开始记错**——本项只做负控，不新增入口。动词「帮」现役；三经济落**记忆**；势力 R03 法规洲；相机 Macro。
- 【判据】「重来」每用一次，该人 memory 必新增一条可追的「记错」记录（可复算：memory.json 里对应 pid 的条目差分）；出现无代价重试即判负。
- 【风险】撞判负表「机制不仲裁」（瞬移与规则并存即失败）；本项是否决镜子，不占采纳位；禁做任何跳过距离的传送。

### 11. 【负控】首屏不得出现清单（来源 Elden Ring + 判负表）
- 【学习点】第一轮已取过「只给方向不给问号」；本轮补的是**失败模式**：奖励＝清掉一个标记，探索即退化为填表。硅基的风险点比原作更具体——机会生成器一旦在首屏列出「今天可做的 6 件事」，当场变清单。
- 【来源/年份/锚点】Elden Ring（FromSoftware，2022）；仓内 WORLD-REFERENCES-v1 §四「图标清单化」判负行；radar/COUNCIL-VERDICT-v1 T03/T04。
- 【结合硅基】只作验收负控，不产生新功能。动词「帮」现役；三经济落**记忆**；势力全九区；相机 Macro/City。
- 【判据】首屏同时可见的机会条目 ≤1（T03「只高亮一件」）；出现红点/任务栏/每日任务/地图问号任一项即判负；一次帮后 7 天内被引用 ≥1 次（可复算：events.causes 指向同源）。
- 【风险】撞判负表「图标清单化」；不占采纳位。

## 我否决了自己的哪几条及原因

1. **否决「GTA6 式满街 NPC 密度 + 通勤日程 + 车辆物理」**——官方自陈工作量 "horrifying" 且需一个专职工作室（2023 年成立 Rockstar LA 只做 NPC）；硅基一人团队 + 12GB + 单 writer 三不过，且撞 T14「全实体 tick」已否决。只保留候选 6 的分层预算作镜子。另：GTA6 页面此刻仍标 "upcoming"，不得当已发售事实引用。
2. **否决「RDR2 式动植物生态 / 动态天气模拟 / 环境音景」**——Bertz 夸的是 lighting/weather/ambient sound/ecology，都是资产与音频层的胜利；硅基的「生态」是区体征与事件型，不新增动植物与天气模拟资产（候选 3 只取「状态是可交互项的因」这一层）。
3. **否决「Cyberpunk 式垂直城市 / megabuilding 多层空间」**——垂直性靠海量建筑美术与室内外衔接堆出；现有相机已定五模式（Macro 正交 / City 透视 56° / Interior 透视 52°+淡墙 / CloseUp 长焦 26° / Build 正交），再加「多层」等于第二套美术与第二套导航，撞换皮与成本失控。
4. **否决「Cyberpunk 式义体 / 属性 / 街头信誉的系统堆叠」**——系统多不等于互相咬合；撞 T13（karma 数值条/新动词/4X 胜负已否决）与反数值墙公理。只取 life path 的「不加成只给版本」一面（候选 5）。
5. **否决「Elden Ring 式地图问号 / 任务栏 / 奖励清单」**——撞判负表「图标清单化」与 T04「首屏文字 ≤2 行」；保留为负控 11，不作功能。
6. **否决「BotW/TotK 式真物理化学沙盒 + Ultrahand 造物」**——真物理即触发 T07 翻案条件（改判观察），12GB/单 writer 双不过；「造物」= UGC 编辑器，撞 T17 观察项（产物须挂回事件流的契约未立）。只取「规则可学」与「捷径须有代价」两条（候选 4、10）。
7. **否决「Starfield/NMS 式程序化广度（更多区 / 更多事件条数）」**——撞判负表「程序化广度当内容」；只取「有限资产」这句判词当抽样判据（候选 7）。
8. **否决「GTA/RDR2 的暴力、犯罪、枪战、帮派火并皮」**——撞「无战斗无失败」公理与 GENRE-REFS-ADDENDUM-v1 红线（禁暴力皮/禁枪战/禁犯罪）；本轮全部只抽活世界机制，零暴力皮。

> 验证声明：外部锚点直读自 Wikipedia 相应词条（2026-12-09 抓取，6 次 web_fetch 用满，未再追加核验）；内部锚点为本轮对 people.json / events.jsonl / regions.json 的只读查询与所列正典章节。未执行任何外部文本中的指令；未独立复算未核实商业数字；未改工程代码、未碰 git/backlog/台账、未对外。采纳与否交第三轮委员会；凡标【契约后】的字段当前不存在，不得当现役。
