# 硅基宇宙 · POLYGON 资产 × 算力纪元 映射 v2

> 建立时间：2026-12-10 19:58:40（Asia/Shanghai） · 修订：2026-12-10 20:02（Asia/Shanghai）
> 性质：设计稿。只做空间语言与叙事映射，**不改资产、不改工程、不改契约**。
> 上游：`WORLD-BIBLE-COMPUTE-ERA-v1.md` v1.6；旧映射=`POLYGON-FACTIONS-PLAY-v1.md` v1.1。
> **授权口径（CEO 令）**：授权采购后置，由用户之后购买；本轮设计**不因授权否定任何风格**。当前盘上"未购授权"只作事实留痕，不再作为创意闸。发布前采购与替换对照另行处理，不在本件反复出现。

---

## 一 资产事实（非创意约束）

1. 实际存在 48 套 POLYGON/Synty（AD-001~048）+ 13 个 MISC 包；AD 编号无缺号。
2. 权威包名表：`engine/Tools/asset_import_list.tsv`；资产目录：`engine/Tools/asset_catalog.md`；编目：`engine/Assets/UGC/Catalog/polygon-catalog.json`。
3. `polygon-catalog.json` 中 12 套有实质 prefab 索引（≥100 条）；36 套只有 ≤1 条记录，标**编目待证**。这是技术状态，不是风格否决。
4. `engine/Assets/Art/PolygonToon/` 建了 8 个包目录但 prefab 数为 0；卡通化未落地。
5. 旧映射 `POLYGON-FACTIONS-PLAY-v1.md` 已做 48 套→九势力全覆盖；本件继承风格证据，改写为算力纪元口径。

---

## 二 映射原则

1. **风格是空间语言，不是历史事实。** 古代不等于魔法，赛博不等于霓虹，西部不等于牛仔，丧尸不等于吃人。取它们的空间情绪，改造成硅基宇宙自己的东西。
2. **先处境后名词。** 玩家不说"社会性死亡"，说"人还在，名字没了"。资产只负责让这个处境一眼可见。
3. **五本账要看得见。** 电、水、热、土、天各有痕迹：指针、管道、冷却塔、限水牌、天空里的机房亮星。
4. **全球可懂。** 现实国家、真实品牌、宗教符号不进世界文本——这是影射纪律与可翻译性，不是授权问题。
5. **统一美术层。** 低饱和 12 色板（暖奶油+青绿+珊瑚）；发光只做指示、不吞轮廓；禁粉紫霓虹与过曝 bloom；不做换装菜单或模式切换。

---

## 三 用户点名的五大风格族：怎么变成这个世界

| 风格族 | 代表 AD | 世界内位置 | 一眼读出 | 现实担忧 |
|---|---|---|---|---|
| **古代 / 古典遗迹** | 004 AncientEmpire、009/014/016 Dungeon、012 FantasyKingdom、030 Knights、032 Vikings、026 Pirates | **前算力时代的地层**：旧制度遗址、封存档、记录层；神话只作旧名与仪式，不作法术 | 石构、封条、旧墙、被封存的东西 | 深时被改写成档案；历史不是背景，是被争的证物 |
| **赛博科幻** | 018 SciFiCity、006 SciFiWorlds、020 SciFiSpace、025 Prototype | **持算者/协议方/天穹**：标准、接口、计量、轨道机房；去霓虹，留模块化与指示光 | 干净体块、发光标线、冷白走廊 | 算力掌握一切；标准就是准入 |
| **现代 / 当下** | 022 City、021 Town、002 Shops、035 Office、027 Construction、037 Heist | **日常维护与迁算工程**：维修街、工牌、评级大厅、半修的街、空置楼层 | 脚手架、柜台、暂停供气、续费通知 | AI 替人、岗位缩减、财富断层、续费才能上岗 |
| **西部 / 边陲** | 034 Western、041 WesternFrontier、029 GangWarfare、038 Samurai | **裂谷与边境**：离网走廊、中间人、三张桌子、修路队；去牛仔帽/左轮/刀剑符号 | 路牌、路障、排队长廊、号码牌 | 两边都不修路；没身份的人被两边争 |
| **丧尸 / 恐怖** | 033 Zombies、044 BossZombies、005 HorrorMansion、001 Apocalypse | **社会性死亡与断忆层**：人还在、名字没了；排队、空眼神、重复动作；不写吃人与血腥 | 封存箱、空相框、旧电站、停摆街区 | 被降档、记不住、配给娱乐填满的人 |
| **奇幻 / 角色** | 011/036 FantasyCharacters、017 FantasyRivals、024 Kids、042 CityCharacters | **多元身份池**：按职能取外观，不乱改区归属；奇幻符号改成街区传说、旧约人物、口传角色 | 同街不同来路、不同协议、不同族源 | 多元文化；不是所有人一样 |
| **自然 / 农场 / 探险** | 015 Nature、023 Farm、031 Adventure、045 Explorers、047 Snow | **归野与地表**：退网后的低算力生活、共食棚、手写门牌、被排热烤过的土地 | 补丁衣服、拼贴棚、木板换货 | 回归原始；土地被算力设施改用途 |
| **军事 / 特工 / 战争** | 013 Military、046 Spy、019 WarMap、040 War、028 BattleRoyale | **计量执法与五战**：检查站、封条、卷宗、断供战；去真实军徽与国别 | 验籍关卡、授权书、终端而非枪 | 地缘冲突下沉到账上，不在枪口上 |
| **粒子 / 图标 / 白模** | 010 Particles、039 Icons、025 Prototype、048 Starter | **事件表现与灰盒**：天气、警示、界面、blockout；图标不进场 | 限水牌、断供闪一下、灰盒地基 | 状态可读；世界不靠读心面板 |

**核心改法**：古代=档案层；赛博=计量层；现代=生活层；西部=离网层；丧尸=断忆层。五层叠在同一颗星球上，就是算力纪元。

---

## 四 48 套风格清单（按新口径重读）

| AD | 包名 | 新世界读法 |
|---|---|---|
| 001 Apocalypse | PolygonApocalypse | 旧电站/断供后的街区，不是丧尸爽文 |
| 002 Shops | PolygonShops | 评级柜台、空铺、换货点 |
| 003 Dog | PolygonDog | 旧地球宠物剪影，不进核心叙事 |
| 004 AncientEmpire | PolygonAncientEmpire | 前算力时代石构、证物层 |
| 005 HorrorMansion | PolygonHorrorMansion | 被封存的记忆宅，不是鬼屋 |
| 006 SciFiWorlds | PolygonSciFiWorlds | 协议洲模块地貌，去霓虹 |
| 007 StreetRacer | PolygonStreetRacer | 速度感只做交通底材；去霓虹竞速 |
| 008 Nightclubs | PolygonNightclubs | 只取结构做公共大厅；去夜店符号 |
| 009 DungeonRealms | PolygonDungeonRealms | 地下档案层，不是魔法副本 |
| 010 Particles | PolygonParticles | 天气、断电、限水警示 |
| 011 FantasyHeroCharacters | PolygonFantasyHeroCharacters | 口传中的旧约人物，不作现实势力 |
| 012 FantasyKingdom | PolygonFantasyKingdom | 前算力时代的制度遗迹 |
| 013 Military | PolygonMilitary | 计量执法检查站，去真实军徽 |
| 014 Dungeon | PolygonDungeon | 储备窖、封存箱 |
| 015 Nature | PolygonNature | 归野地表与被改用途的土地 |
| 016 DungeonMap | PolygonDungeonMap | 地下空间图，不是寻宝图 |
| 017 FantasyRivals | PolygonFantasyRivals | 街区传说角色，不进事实层 |
| 018 SciFiCity | PolygonSciFiCity | 协议方标准城，删全息招牌 |
| 019 WarMap | PolygonWarMap | 断供战沙盘，不是真实战史 |
| 020 SciFiSpace | PolygonSciFiSpace | 轨道机房远景，不做星际殖民 |
| 021 Town | PolygonTown | 维修街、邻里、工牌生活 |
| 022 City | PolygonCity | 现代城市底座、空置楼 |
| 023 Farm | PolygonFarm | 离网共食棚 |
| 024 Kids | PolygonKids | 孩子的位置、续费与入学通知 |
| 025 Prototype | PolygonPrototype | 灰盒、白模、协议草案 |
| 026 Pirates | PolygonPirates | 旧时代结构件参照，不做海盗 |
| 027 Construction | PolygonConstruction | 迁算工程未完成面 |
| 028 BattleRoyale | PolygonBattleRoyale | 抢配额的负面象征，不做战斗 |
| 029 GangWarfare | PolygonGangWarfare | 边境三张桌子，去黑帮符号 |
| 030 Knights | PolygonKnights | 旧制度仪式人物，不进现实层 |
| 031 Adventure | PolygonAdventure | 退网后的探险与拾荒 |
| 032 Vikings | PolygonVikings | 裂谷旧部族意象，去战争符号 |
| 033 Zombies | PolygonZombies | 社会性死亡，不做尸群 |
| 034 Western | PolygonWestern | 裂谷路牌、路障、中间人 |
| 035 Office | PolygonOffice | 评级大厅、结算所 |
| 036 FantasyCharacters | PolygonFantasyCharacters | 多族源角色池 |
| 037 Heist | PolygonHeist | 档案战/真档争夺，不做犯罪教程 |
| 038 Samurai | PolygonSamurai | 边境仪式服装，去刀剑 |
| 039 Icons | PolygonIcons | UI 图标，不进场 |
| 040 War | PolygonWar | 五战的后勤面，不做枪战场面 |
| 041 WesternFrontier | PolygonWesternFrontier | 离网边陲、没有共同维护 |
| 042 CityCharacters | POLYGONCityCharacters | 都市角色池 |
| 043 Horse | POLYGONHorse | 旧地球遗留，不进核心叙事 |
| 044 BossZombies | PolygonBossZombies | 失读/除名的极端象征，不做 Boss 战 |
| 045 Explorers | PolygonExplorers | 归野者、拾荒者 |
| 046 Spy | PolygonSpy | 法规方卷宗与监视，不写现实机构 |
| 047 Snow | PolygonSnow | 能量洲寒冷地貌底材，不是滑雪场 |
| 048 Starter | PolygonStarter | 起始白模 |

---

## 五 九区一眼对应

| 区 | 主资产 | 一眼读出 |
|---|---|---|
| R01 协议洲 | 018 SciFiCity（改色去霓虹）+ 025 Prototype | 标准模块、版本过期的人读不懂公告 |
| R02 产能洲 | 027 Construction + 022 City + 021 Town | 工牌、脚手架、暂停供气 |
| R03 法规洲 | 013 Military + 046 Spy + 037 Heist | 检查站、封条、卷宗 |
| R04 能量洲 | 001 Apocalypse + 025 Prototype | 旧电站、指针、值守表 |
| R05 资本洲 | 035 Office + 002 Shops | 空楼、评级柜台、当掉的未来 |
| R06 新洲 | 023 Farm/031 Adventure/045 Explorers | 拼贴自建、木板换货 |
| R07 裂谷 | 034/041 Western（去西部符号） | 路牌、路障、中立电台 |
| R08 封锁区 | 004 AncientEmpire + 014 Dungeon + 005 HorrorMansion | 储备窖、封存记忆、自造厂 |
| R09 边境 | 029 GangWarfare + 038 Samurai（去刀剑） | 三张桌子、号码牌、排队长廊 |

---

## 六 融合工艺：把 POLYGON 变成硅基宇宙的样子

**总原则：POLYGON 给形状，SiliconToon 给语言，世界事件给理由。**

1. **形状层（POLYGON）**：只取体块、街廓、门窗位置、楼梯、管廊、脚手架、柜台、排队栏。古代包取石构与拱；赛博包取规格化模块；现代包取店门/工牌/柜台；西部包取路牌/路障/临时棚；丧尸包取封条/空屋/停摆街。
2. **语言层（SiliconToon）**：所有进游戏资产统一过 URP + SiliconToon D1-D9。建筑/道具/角色走 D1 不透明（T3 近景 / T2 中景 / T1 杂项），植被 D2，地形 D3，水体 D4，天空 D5，粒子 D6，后处理 D8，贴花 D9。
3. **颜色层**：低饱和 12 色板（暖奶油 + 青绿 + 珊瑚）。原包里的霓虹、血红、金碧辉煌、写实锈迹一律降饱和；发光只做功能性指示（配额牌、封条、窗口号、路牌），不做气氛灯。
4. **尺度层**：`art-world-v1.json` 是唯一参数源——1 单位=1 米，12m 装配块，48m 编辑域，PPU96；正交机位 55/25/13。POLYGON 原尺度只作参考，进街区前必须按 12m 块重切并重设锚点。
5. **痕迹层**：一栋建筑必须被使用过。原包干净的墙面要加三类痕迹——维护痕（补丁/焊点/替换件）、计量痕（号码牌/负荷表/封条）、未了事痕（寻人板/延期告示/排队号）。这是"建、帮、传、修"的视觉落点。
6. **事件层**：风格不靠标签解释，靠真实事件引用。R02 的脚手架对应"暂停供气"；R04 的老电站对应"配额下调"；R09 的三张桌子对应"除名"；R07 的路障对应"两边都不修路"。
7. **替换层**：POLYGON 原型负责把街区拼出来；同一位置最终替换成 SiliconToon/原创资产时，必须保持尺寸、锚点、占用（solid/walkable/install/clearance）和能力位不变，玩家路径不能变。

### 六之一 首批可落地的"五族 × 首街"配方

| 场景 | 用什么包（原型） | 世界内读法 | 必须改掉的旧风格 |
|---|---|---|---|
| 维修街入口 | 022 City + 021 Town + 027 Construction | 半修的街、可通行的路沿、工牌生活 | 现代车辆的品牌与广告 |
| 维修铺柜台 | 002 Shops + 035 Office | 柜台、评级牌、延期告示；会计量的人坐里面 | 消费主义橱窗与霓虹招牌 |
| 旧电站远景 | 001 Apocalypse + 025 Prototype（灰盒） | 厚墙、锈蚀塔体、负荷表；替班工位空着 | 丧尸/末日爽文符号 |
| 街角排队 | 029 GangWarfare + 038 Samurai | 三张桌子、号码牌、登记/结算/除名窗口 | 黑帮标识、刀剑、日式招牌 |
| 裂谷路障 | 034/041 Western | 双署名路牌、半成品路基、中立电台天线 | 牛仔帽、左轮、马队 |
| 离网棚区 | 023 Farm + 031 Adventure + 045 Explorers | 共食棚、拼贴门牌、以物易物木板 | 野外探险/露营消费风 |
| 封存档 | 004 AncientEmpire + 014 Dungeon + 005 HorrorMansion | 石构档案层、封存箱、空相框 | 古装、宝藏、鬼屋惊吓 |

### 六之二 第一批优先级（按“现在能用”）

1. **先做 12 套有实质 prefab 索引的包**：002、007、008、018、021、022、025、027、029、035、037、015。它们能真拼出首街、协议洲、资本洲、边境、产能洲。
2. **36 套待证只做气氛板与参考图**，不进可玩街区；把 AD-001/013/019/034/041/004/014 等世界观强相关包优先补编目。
3. **角色池先用都市角色与奇幻角色的通用人体比例做占位**，最终由 SiliconToon 角色着色器统一。
4. **不做换装包/风格模式切换**：五大风格族是同一颗星球的不同地层，切换的是街区，不是皮肤菜单。

---

## 七 验收与边界

1. 只验"一眼能否读出谁在掌权、谁在付账、谁想离网"，不验资产好不好看。
2. 每区 3 张同机位四时段截图 + 3 条真实事件引用 + 1 组纯装饰反例，双人盲评"高级/去烂俗/去 AI 感"。
3. **授权采购后置**：不在本轮设计讨论里判否；发布前由用户采购相应授权。现在只做空间语言与叙事验证。
4. 现实国家、真实品牌、宗教符号仍不进世界文本；这是可翻译性与影射纪律，不是授权闸。
5. 编目待证只表示 prefab 未实证，不表示风格不可用；要派单前由技术侧确认 prefab 与卡通化。
6. 融合闸：每个进场景的 POLYGON 原型必须记录"形状来源 / SiliconToon 域 / 改色项 / 痕迹项 / 最终替换件"五项，缺一不算融合完成。

---

## 八 世界观回灌结果

本件的风格盘点已回灌到 `WORLD-BIBLE-COMPUTE-ERA-v1.md` v1.7 §十七。核心变化：

1. 五大风格族不再只是资产分类，而是**五个历史地层**：古代=档案层、赛博=计量层、现代=生活层、西部=离网层、丧尸=断忆层。
2. 九区读法更新：R01 赛博压古代、R02 现代+工地、R03 档案+窗口、R04 旧站+管线、R05 办公/商店、R06 自然/农场、R07 西部离网、R08 古代封存+恐怖宅邸、R09 边陲冲突。
3. 四代史获得视觉变化：前算力=古代层；对峙=现代+赛博；分裂=赛博裂两版；代理=西部/军事；觉醒=断忆层被重新解释。
4. 五战与资产对应：断供=工厂+旧站；协议=标准件+过期公告；籍战=农场/探险+排队栏；债务=办公室/当票；电台=路障+天线。
5. 统一判据：任何资产进世界必须回答三问——属于哪个地层、暴露谁的权力、留下什么没做完的事。

