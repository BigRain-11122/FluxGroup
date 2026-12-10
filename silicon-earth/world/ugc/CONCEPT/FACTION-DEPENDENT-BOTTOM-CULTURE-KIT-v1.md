# 依附与底层势力：文化 / 服化道 / 场景 / 道具规格 v1（FACTION-DEPENDENT-BOTTOM-CULTURE-KIT-v1）

> 2026-12-06 · 性质：**前期概念设定接口件**，不是正典、不是新设定、不是已验收资产。只写本件，不改 `style.json`、契约、代码、其它概念文档；本件零出图、零机检，所有验收状态 `[NOT ASSESSED]`。
> 对象只限代码正身里的两个依附势力（法规方、资本方）与一个底层势力（无主），不新增势力、区、组织、人口、天数或数值。
> 先读并合并执行：`FACTION-VISUAL-SYSTEM-v1.md`（势力正身与【正典】/【INFERRED】/【DESIGN】标记法）、`COLOR-DIRECTION-v4-SUNNY-PIXAR.md`（阳光亮版形色与 Prompt 必写段）、`REALITY-ABOVE-REALITY-v1.md`（基于现实高于现实的四道闸与一票否决）。
> 冲突裁决：`CHARTER.md` / `DECISIONS.md` / `regions.json` / `assign_powers.py` / `silicon-earth/world/ugc/style.json` > 上述三件 > 其余 `CONCEPT/*`。v2/v3 的「灰炭主导 / sootCharcoal 70% / 近黑 12%」口径已作废，本件一律走 v4 亮版高 ramp。

## 0. 标记法与硬边界

| 标记 | 含义 | 本件权利 |
|---|---|---|
| 【正典】 | 指定六件明文：区数据、`MAP`/`CAMP`、两公理、主轴、裁决、`style.json` 色角色 | 可以引用，须带路径 + 行号或 D 号 |
| 【INFERRED】 | 从组织名＋区注反推的职能、目标、资源、冲突 | **不可写成「设定如此」**；只能写「可推断」 |
| 【DESIGN】 | 本件提出的仪式、服装、道具、场景、配色落位 | **不可升格**；只是美术与叙事提案 |
| 【NEEDS CEO】 | 正典互斥、数据缺失、越权 | 只写「待裁决」，不选边、不补造 |
| 【NOT ASSESSED】 | 本轮未出图、未机检、未盲评 | 不写成通过或失败 |

**九条硬禁**（任一命中即本规格不适用）：

1. 不新增第十势力 / 第五阵营 / 第十区；势力数量严格 9，阵营 4，组织名与权重逐条来自 `assign_powers.py` 的 `MAP`。
2. 不把【INFERRED】写成设定：法规「删过头」、资本「搬走/等待」、无主「没根基」的正式判定口径均【NEEDS CEO】（`REGION-KEY-ART-v1.md` R03/R05/R06 身份卡）。
3. 不照搬任何 IP：不用动物都市角色、地名、气候墙、微缩围栏、口号、专属道具；不用明星脸、动物耳尾拟真装；Prompt 里显式禁 `specific IP`。
4. 不阴暗近黑：平均明度 155–190/255，亮组 55–70%，中组 25–40%，暗组 ≤8%，近黑 0–1% 仅极小开口，`charcoalOpenings #262A2C` 只做小开口且 p10 ≥85；阴影是浅暖灰 / 浅青。
5. 不把法规方画成纯恶人、资本方画成纯反派：法规方的核心动作是「把删过头的人找回来」；资本方的核心状态是「剩下的人还在等他们回来」，小生意与结算是公共服务；冲突靠职能、站位、缺口、色位表达（FACTION-VISUAL-SYSTEM §3 / RESIDENT-VISUAL-SYSTEM §5.2）。
6. 不无中生有：每条设计必须可指到现实锚（需求 / 制度 / 身体 / 情绪 / 材料 / 维护）与既有正身；指不到即删（REALITY-ABOVE-REALITY §3 闸 1）。
7. 世界内零可读文字：无字、无伪字形、无数字、无 logo、无水印、无签名；「被记住 / 欠账 / 封条有效」用形状、缺角、色位与物理状态表达（CANON-AUDIT T09）。
8. albedo 只给基色 + 笔触，光 / AO / 窗光走独立通道；非 EMISSIVE 区发光像素 = 0，`signalCyan #6FD3D6` ≤1% 仅交互槽（v4 §3/§6；D24）。
9. 机位与栅格不因势力另设：正交 Euler(55°,25°,0°)、orthoSize 13、PPU 96、结构 0.25 m / 细节 0.125 m / 高度 0.05 m 吸附、门 1.6×2.2 m、路缘 0.15 m；60°/yaw0 不得回流（D18/D23/D24；CANON-AUDIT C17/T08）。

**共用主轴**：所有仪式、服装、道具、场景都落在「建、帮、传、修」四字上，不落在「打」上；政治与战乱只是天气，占约一成（CHARTER L17）。玩家永远是外来者：接口以 `by:"player"` 入事件流，被帮者写 kept「有个外来的人帮过我。」，不写玩家记忆、不伪造户籍（D10；FACTION-VISUAL-SYSTEM §2.3）。

---

## 1. 三势力共用语法（先定后分）

### 1.1 服装四锚点公式【DESIGN，源自服化道改造件 §1.1】

```
服装 = 职能标识（谁在做什么）
     + 势力色位（为谁服务：唯一一处强调位置）
     + 宿主接口（靠什么维持：机源 / 人源 / 自立）
     + 未了之物（还差什么：手边或腰间一件被反复处理的对象）
```

- 职能标识只取八职能：航道 / 保管 / 打捞 / 织造 / 译言 / 建设 / 守望 / 记录（`RESIDENT-VISUAL-SYSTEM-v1.md` §1.4【正典】）。
- 势力色位是**一处**，不是全身换色：低饱和主色 ≥70%，点缀 ≤10%，高饱和只落工具接触点 / 徽记 / 载体提示位（同件 §5.1–§5.3）。
- 宿主接口：机源外露接口与散热片；人源接触件且 `skinWarm #E8B89A` ≤3%；自立者拼装搭扣。势力不指定宿主，按居民七面填写，禁止按势力硬派。
- 未了之物必与 `unfinished` 对应，同区不重复，不画成头顶图标（AGENT-DESIGN §3；RESIDENT-VISUAL-SYSTEM §6）。

### 1.2 表面处理五层【DESIGN，源自服化道改造件 §2 + v4 §3】

| 层 | 可执行规则 |
|---|---|
| 氧化色块 | `oxideTeal #4A7C82` 明亮档硬边分区，三米外可读；不做空气刷渐变 |
| 掉漆边 | 0.03–0.08 m 次笔触，只在关节 / 挂点 / 摩擦位，不随机撒点 |
| 积尘 / 草屑 | 只落接缝与朝上面，`sageWeeds #7E8B6A` ≤2%；是时间痕迹不是脏污堆叠 |
| EMISSIVE 提示 | `signalCyan #6FD3D6` ≤1%，只在交互槽 / 记忆槽；非 EMISSIVE 区发光像素 = 0 |
| 补丁与封条 | 无字几何分割，补片与原件同框；可读「被划除 / 被找回 / 被盖住」而不显示记忆原文 |

判据：灰度三档（亮 180–200 / 中 110–175 / 暗 ≥85）仍分离；50% 缩略不丢载体；阴影永不纯黑。

### 1.3 场景三件套与道具四原则【DESIGN，源自 REGION-KEY-ART §2 + ANIMAL-CITY-ANIMATION-TRANSFORM-COLOR-SCENE-PROP-LIGHT §1–§3】

- **三件套**：①地面接触线（0.15 m 路缘 + 1.6×2.2 m 开口 + 一处留白）②中段功能槽（唯一强斜线 + 一处负空间）③顶部记忆钩（上半部，不透明像素 3–12%）。三者缺一即退。
- **一件一钩**：全场景只一条强斜线、一个最深负空间、一个记忆钩；不堆第二焦点。第一落点必须是功能槽，不是顶部钩。
- **道具四原则**：职能化（落八职能之一）、多尺度可达（把手 / 挂牌分档，小件在大件内设并行入口）、制造下限（小件标准件偏大是可信细节）、无字可追溯（形状 / 缺口 / 色位表示版本与归属）。
- **同框五问**：谁在这里、靠什么活、谁维护、谁欠谁、哪件事还没做完；答不出即装饰性浪费（WORLD-UNDERSTANDING §9/§11）。

### 1.4 亮版色脚本总表【正典 hex；DESIGN 落位】

| 角色 | hex | 本三势力落位 | 面积纪律 |
|---|---|---|---|
| `animeCream` | `#E8DCC4` | 墙、台面、档案 / 评级 / 棚面受光边 | 高 ramp，主导 |
| `dustConcrete` | `#A7A196` | 长凳、广场、登记 / 结算柜台、内核墙 | 高 ramp，主导 |
| `oxideTeal` | `#4A7C82` | 档案框、结算桅杆、棚架与阴影体块 | 结构色，明亮档 |
| `sageWeeds` | `#7E8B6A` | 缝内草、旧布、补丁一档 | ≤2–10% |
| `rustEnamel` | `#C65A2E` | 中档：印章位 / 掉漆边 / 暖帆布 / 长线位 | ≤5% |
| `hazardOchre` | `#D8A93A` | 警示角 / 分割线 / 做空位 | ≤5% |
| `signalCyan` | `#6FD3D6` | 记忆槽 / 结算槽 / 内核安装槽，仅 EMISSIVE | ≤1% |
| `charcoalOpenings` | `#262A2C` | 只做抽屉腔、卷帘下、摊间缝等极小开口 | p10 ≥85，不当阴影色 |

六角色 hex 唯一来源：`silicon-earth/world/ugc/style.json` L42–L49；亮度 / 占比来自 `COLOR-DIRECTION-v4-SUNNY-PIXAR.md` §2–§3；「70/20/10」只是角色面积纪律，不是等量分配配方（CANON-AUDIT T07）。

---

## 2. 法规方 · 依附 · R03 法规洲

### 2.1 身份与证据边界

- 【正典】阵营依附；据点 R03（1216，home）；组织＝审查院 45 / 清账执行队 30 / 做事的 NGO 15 / 当眼线的 NGO 10；区注逐字「去年删过头了，正在把一些人找回来。」（`FACTION-VISUAL-SYSTEM-v1.md` §1.1–§1.2；`regions.json`）。
- 【INFERRED】职能＝审查、清账、记忆删除与追讨；目标＝把删过头的人找回来；资源＝卷宗、封条、执行权、NGO 眼线；冲突＝「删过头」与居民记忆冲突、与协议方争解释权、NGO 双面。反推依据即上列组织名与区注，不是明文设定。
- 【NEEDS CEO】被找回者是谁、找回判定口径无正典；本件不画具体人、不写字、不写「第几天找回几个」。
- 【DESIGN】价值层级：借核心的壳体，改功能痕迹；强调色只用于凭证与窗口位；**必须读出「这家机构正在纠正自己」**，禁止审讯室、黑牢、纯恶人制服（FACTION-VISUAL-SYSTEM §3 / RESIDENT-VISUAL-SYSTEM §5.2）。

### 2.2 文化仪式与日常行为【DESIGN；每条带现实锚】

| 仪式 / 行为 | 现实锚【正典 / INFERRED】 | 视觉落法【DESIGN】 | 系统映射 |
|---|---|---|---|
| **「找回登记」**：每个工作日把一枚无字记忆片从抽出的档案托盘放回登记槽；长凳永远留一个空位给还没找回的人 | 区注「正在把一些人找回来」＋审查院 / 清账执行队 | 空位缺口 + 一只斜向抽出的托盘 + 一枚亮边无字片；找回≠复原，只回到 `faded` | S5 记忆与名声 / S8 档案版传闻 |
| **「封条只在有效时压角」**：执行队巡查，只有当前有效的封条才压一枚印章位斜角；旧封条留刮除痕 | 标识物「封条编号、删除刮除痕」＋清账执行队 | 有效＝一处印章位点色 + 平整压痕；失效＝无字刮痕，不画腐烂或血腥 | S7 站队可反证 / S4 清账 |
| **「两类 NGO 同源异窗」**：做事的 NGO 在开放服务间帮人补一段记忆；当眼线的 NGO 在带观察窗的暗格做记录 | 组织名「做事的 NGO / 当眼线的 NGO」＋区注 | 两种窗口外观可区分但同源材料与色脚本；眼线是「记录岗」，不是反派岗 | S8 目击 / 转述 / 档案三版传闻 |
| **「反证推翻站队」**：居民拿档案版传闻推翻一次站队 | FACTION-VISUAL-SYSTEM §2.3 玩家接口（帮找回 / 见证清账 / 提供反证） | 外来玩家只以 `by:"player"` 记入；被帮者写 kept，功劳不记玩家 | S7 / S5 |
| **日常动线**：进门登记 → 办事抽盘 → 长椅等待 → 离开时空位仍在 | REGION-KEY-ART R03 §0/§2「市民的一天」 | 一排风化混凝土长凳、瘦高档案框架、缺角封印板；留白 ≥25% | S1 在场 / S5 |

### 2.3 服装四锚点【DESIGN】

| 锚点 | 法规方落法 |
|---|---|
| 职能标识 | **记录**（档案夹、无字槽夹）+ **保管**（封条夹）；剪影中轴直立、单侧档案托盘位 |
| 势力色位 | 一处 `oxideTeal #4A7C82` 明亮档档案角色，落在卷宗夹侧；`rustEnamel #C65A2E` 印章位只落**有效封条夹**，≤5% |
| 宿主接口 | 机源＝腕部外露校准接口 + 散热片；人源＝接触件 `skinWarm` ≤3%；不按势力硬派宿主 |
| 未了之物 | 一枚空槽记忆片 / 一只尚未盖上有效封条的夹子；同区不重复，位于腰间或手边 |

### 2.4 表面处理【DESIGN】

档案框用 `oxideTeal` 明亮档硬边氧化块（代替旧「深墨蓝」口径的暗部）；抽屉滑轨与封条夹关节有 0.03–0.08 m 掉漆边；盘缝与凳缝轻积尘，`sageWeeds` ≤2%；登记槽 `signalCyan` ≤1% 且仅 EMISSIVE；封条用无字斜压痕与刮除痕表达有效 / 失效；阴影为浅暖灰 / 浅青，抽出的托盘内腔保持可读，不做近黑。

### 2.5 三件核心道具【DESIGN；名称与职能来自既有道具清单】

| 道具 | 职能 / 尺度 | 无字与磨损证据 |
|---|---|---|
| **记忆令牌** | 记录；小件嵌在档案托盘亮边凹槽，手可单取；制造下限＝边角偏厚可握 | 亮边一处、无字面被划除一道；`signalCyan` 仅令牌槽 ≤1% |
| **档案托盘** | 保管；抽屉可抽出，深度大于令牌，把手分高低两档 | 滑轨 `rustEnamel` 掉漆边；盘内浅青空腔，不写字、不列年份 |
| **封条片** | 保管；薄片带一个斜角缺口，夹在档案框窗口位 | 有效＝印章位点色 + 平整压痕；失效＝无字刮除痕；不画可读编号 |

### 2.6 场景三件套【DESIGN；亮版重述 REGION-KEY-ART R03 §2】

1. **地面接触线**：一排低矮浅色混凝土长凳，**恰好一个空位缺口**；0.15 m 路缘；登记口 1.6×2.2 m 无字。
2. **中段功能槽**：瘦高档案框架，密集无字抽屉槽；**一只托盘斜向抽出**，全件唯一强斜线；盘内浅青空腔 + 一枚记忆令牌 —— 第一落点。
3. **顶部记忆钩**：框架顶一块**缺角无字封印板**，几何分区，占不透明像素 3–12%，只在上半部，无发光。
- 负空间＝长凳空位；生长态＝清空 / 部分找回 / 被占（门尺寸与原点不变，只换预烘通道）。

### 2.7 阳光亮版配色【DESIGN 落位；hex 正典】

`animeCream #E8DCC4` + `dustConcrete #A7A196` 高 ramp 占 70%（长凳、登记台、受光托盘边）；`oxideTeal #4A7C82` 明亮档占 20%（档案框、抽屉盘、阴影体块）；≤10%：`rustEnamel #C65A2E` 只在滑轨与印章位、`hazardOchre #D8A93A` 只在登记台警戒角、`sageWeeds #7E8B6A` ≤2% 只在凳缝、`signalCyan #6FD3D6` ≤1% 只在登记 / 记忆槽（EMISSIVE）；`charcoalOpenings #262A2C` 只做极小抽屉腔且可读。平均明度 155–190，留白 ≥25%。

### 2.8 Seedream Pro Prompt（英文，可直接粘贴）

```text
bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language, stylized 3D
sensibility translated to fixed orthographic 2.5D, warm daylight, clean cream and
light concrete dominance, lively but controlled district identity, soft dark-teal
shadows never black, hopeful mood, clear silhouette and readable object shapes,
technology hidden in friendly public service infrastructure, not cyberpunk, not
gloomy, not near-black, not candy oversaturated.

Subject: an R03 law-district "find-back and re-registration" public service
vignette of a silicon-based civilization. Foreground: a row of low pale concrete
benches with exactly one empty seat gap, a 0.15 m curb, one unlettered 1.6 x 2.2 m
registration opening. Middle: a slim archival cabinet with dense blank drawer
slots, one single drawer tray pulled out at a shallow diagonal as the only strong
diagonal in the image, its interior a readable light-teal cavity holding one small
cast-resin memory token. Top: a notched blank seal plate, geometric divisions only,
a small upper memory hook. Two calm, helpful record-keeper residents nearby in
functional costumes: cream and light concrete main fabric, one bright teal archive
colour slot on the folder side, a single small rust-enamel seal mark only on a
valid seal clip, exposed wrist interface, one empty memory slot at the belt.
Surface: designed hard-edged oxide-teal blocks, 0.03-0.08 m chipped edges only on
drawer rails, light dust in seams, one tiny cyan memory slot under one percent
emissive, a scratched-out blank field on the token showing forgetting without any
lettering. Bright 70/20/10 colour script: animeCream #E8DCC4 and dustConcrete
#A7A196 high ramp dominate, oxideTeal #4A7C82 structure, sageWeeds #7E8B6A and
rustEnamel #C65A2E small accents, hazardOchre #D8A93A on one warning corner,
charcoalOpenings #262A2C only in a tiny cavity kept readable, average luminance
155-190, at least 25 percent clean resting area. Albedo only: base colour and
brush strokes, no cast shadow, no contact shadow, no baked AO, no window glow,
no rim light, no key light. No text, no letters, no numbers, no glyphs, no fake
writing, no logos, no watermark, no signature, no animal characters, no specific
movie or game IP, no prison, no interrogation room, no villain uniform, no black
uniform, no pure black, no neon, no candy colours, no plastic toy look.
```

---

## 3. 资本方 · 依附 · R05 资本洲 / R01 / R02 / R06

### 3.1 身份与证据边界

- 【正典】阵营依附；据点 R05（2480）＋R01 / R02 / R06 小规模组织；组织＝评级机构 30 / 长线基金 25 / 做空基金 20 / 结算所 25 / 结算所 10 / 基金 5 / 小生意 10（逐条见 `MAP`）；区注逐字「一半的人搬走了，剩下的人还在等他们回来。」（`FACTION-VISUAL-SYSTEM-v1.md` §1.1–§1.2；`regions.json`）。
- 【INFERRED】职能＝信用评级、做多做空、结算；目标＝定价、评级与套利；资源＝评级、仓位、结算通道；冲突＝长线 vs 做空、资本外流与等待。反推依据即组织名与区注。
- 【NEEDS CEO】「搬走的人」与「等待」的正式判定口径无正典；本件不画具体离开者、不写价格数字、不写评级结果。
- 【DESIGN】价值层级：借核心壳体改功能痕迹；结算保持中性；长线 / 做空的两套对冲色角色只作**凭证上的两个小色位**，不是建筑色、不是人物色；**必须读出「留下来的人在等」，禁止贪婪脸谱、金条、钞票、华尔街反派**（FACTION-VISUAL-SYSTEM §2.2/§3）。

### 3.2 文化仪式与日常行为【DESIGN；每条带现实锚】

| 仪式 / 行为 | 现实锚【正典 / INFERRED】 | 视觉落法【DESIGN】 | 系统映射 |
|---|---|---|---|
| **「重新挂账」**：结算窗口每天把回来的人的无字身份片重新挂上柜台；空置半面仍被计价 | 区注「剩下的人还在等他们回来」＋结算所 / 评级机构 | 柜台左翼留白、右翼卷帘半下；重新挂上的片只有亮边，不写字 | S6 产能与交换 / S5 记忆与名声 |
| **「两枚位置夹对冲」**：长线夹与做空夹并置在同一枚评级片上，结算本身保持中性色 | 组织名「长线基金 / 做空基金」＋FACTION-VISUAL-SYSTEM §2.2「两套对冲色分给长线与做空，结算保持中性」 | `rustEnamel` 与 `hazardOchre` 各一小片，只在评级片夹位；柜台主体保持 cream / concrete | S6 价格与抽成 / S8 传闻 |
| **「等待棚」**：半空广场一侧有棚，留下来的人按时来等；等待是一种记住 | 区注「还在等他们回来」＋RESIDENT-VISUAL-SYSTEM「等待判定口径待裁决」 | 浅帆布棚 + 长凳 + 硬边分割线；不做悲伤人群，不画哭脸 | S1 在场 / S5 |
| **「小生意推车」**：R06 的小生意是可移动摊车不是门店；价格由势力定不由系统定 | `MAP` 小生意 10＋SILICON-WORLD-PLAY L75「价格由势力定」 | 无字价签用缺口档数表示档位；外来玩家只提参数，不写价格 | S6 价格与抽成 / S3 建造成本 |
| **日常动线**：进门看分割线 → 结算窗口办事 → 等待棚停留 → 离开时回执片更新 | REGION-KEY-ART R05 §0/§2 | 无缝半场 / 接缝长草半场硬边分割，不做渐变带；留白 ≥20% | S1 / S4 信用欠账 |

### 3.3 服装四锚点【DESIGN】

| 锚点 | 资本方落法 |
|---|---|
| 职能标识 | **保管 / 记录**（账片夹、结算回执夹）；剪影可在腰侧挂一只扁平卡片夹，不挂钱袋 |
| 势力色位 | 结算位保持中性 `animeCream` / `dustConcrete`；`rustEnamel` 与 `hazardOchre` 只作评级片上的两枚对冲小夹，各 ≤5%，不上身、不上建筑 |
| 宿主接口 | 机源＝腕部结算接口；人源＝接触件 `skinWarm` ≤3%；自立＝拼装搭扣（小生意摊主常见） |
| 未了之物 | 一张还没重新挂账的空置回执片 / 一枚账龄缺口片；同区不重复 |

### 3.4 表面处理【DESIGN】

评级大厅与柜台用 `animeCream` / `dustConcrete` 高 ramp；玻璃幕墙与抛光石只给克制的漫反射，不做镜面炫耀；卷帘滑轨与掉漆边 0.03–0.08 m `rustEnamel`；分割线警示角 `hazardOchre` ≤5%；结算槽 `signalCyan` ≤1% 且仅 EMISSIVE；两半广场之间**不做渐变带**；接缝长草半面的 `sageWeeds` ≤2% 只落缝内；卷帘下开口保持浅青可读，不做近黑。

### 3.5 三件核心道具【DESIGN；名称与职能来自既有道具清单】

| 道具 | 职能 / 尺度 | 无字与磨损证据 |
|---|---|---|
| **评级片** | 记录；薄片夹在评级桅杆或柜台小夹，边缘 3–5 档明度表示档位 | 两枚对冲小夹分色；无字、无分数、无 logo；边角磨白 |
| **结算扣** | 保管；扁平扣环可挂在柜台槽或腕带，小件嵌大槽体现制造下限 | 中性色主体；仅结算槽 `signalCyan` ≤1%；扣口有反复开合的亮边 |
| **空置封条** | 保管；贴于空置半面的柜台 / 楼层窗口，斜角缺口表示「还没回来」 | 无字斜压痕，不写编号；不画破败、不做犯罪现场 |

### 3.6 场景三件套【DESIGN；亮版重述 REGION-KEY-ART R05 §2】

1. **地面接触线**：广场被一道**硬边直缝**切成两半——半面无缝浅混凝土、半面接缝长草；0.15 m 路缘；结算所 1.6×2.2 m 开口正落在分割线上。
2. **中段功能槽**：对称结算柜台体块，**右翼被一只放下的镀锌卷帘斜向封住**，全件唯一强斜线；左翼柜台大面积留白 ≥20% —— 第一落点是卷帘缺口，不是桅杆。
3. **顶部记忆钩**：瘦高评级桅杆顶一只**略倾斜的空框**，无字、无发光、无信号灯，占不透明像素 3–12%。
- 负空间＝卷帘下与空置半面；生长态＝满员 / 半空 / 回归（原点与门尺寸不变，卷帘与草半面只作 0.125–0.25 m 附属变化）。

### 3.7 阳光亮版配色【DESIGN 落位；hex 正典】

`animeCream #E8DCC4` 高 ramp + `dustConcrete #A7A196` 占 70%（广场、柜台、等待棚帆布受光折）；`oxideTeal #4A7C82` 占 20%（桅杆、卷帘、金属）；≤10%：`rustEnamel #C65A2E` 只在卷帘滑轨与长线夹、`hazardOchre #D8A93A` 只在分割线与做空夹、`sageWeeds #7E8B6A` ≤2% 只在长草半面缝内、`signalCyan #6FD3D6` ≤1% 只在结算槽；`charcoalOpenings #262A2C` 只做卷帘下极小开口且可读。平均明度 155–190，留白 ≥25%。

### 3.8 Seedream Pro Prompt（英文，可直接粘贴）

```text
bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language, stylized 3D
sensibility translated to fixed orthographic 2.5D, warm daylight, clean cream and
light concrete dominance, lively but controlled district identity, soft dark-teal
shadows never black, hopeful mood, clear silhouette and readable object shapes,
technology hidden in friendly public service infrastructure, not cyberpunk, not
gloomy, not near-black, not candy oversaturated.

Subject: an R05 capital-district settlement forecourt vignette of a silicon-based
civilization, a place where people are still waiting for those who moved away.
Foreground: a plaza split by one hard straight seam, one half seamless pale
concrete, the other half jointed slabs with sparse sage weeds only inside the
joints, a 0.15 m curb, one unlettered 1.6 x 2.2 m settlement opening on the seam.
Middle: a symmetric settlement counter, the right wing half closed by a lowered
galvanized shutter at a shallow diagonal as the only strong diagonal, the left
wing counter mostly empty with generous clean resting space; this shutter gap is
the first landing point. Top: a slim rating mast with a slightly tilted blank
frame, no glyphs, no signal light, a small upper memory hook. Two or three calm,
patient residents wait under a light canvas shelter and a small pushcart vendor
stands at the edge; they look like neighbours, not villains. Costumes: cream and
light concrete main fabric, one neutral settlement colour slot, two tiny matte
position clips in rust enamel and ochre only on a rating card, never on the body
or the building, a wrist settlement interface, one blank re-registration receipt
at the belt. Surface: brushed metal with even edge wear, rust chips only on the
shutter rail, no gradient band across the plaza split, one tiny cyan settlement
slot under one percent emissive. Bright 70/20/10 colour script: animeCream #E8DCC4
and dustConcrete #A7A196 high ramp dominate, oxideTeal #4A7C82 structure,
sageWeeds #7E8B6A and rustEnamel #C65A2E small accents, hazardOchre #D8A93A at the
split warning corner, charcoalOpenings #262A2C only in a tiny readable cavity,
average luminance 155-190, at least 25 percent clean resting area. Albedo only:
base colour and brush strokes, no cast shadow, no contact shadow, no baked AO,
no window glow, no rim light, no key light. No text, no letters, no numbers, no
glyphs, no fake writing, no price digits, no logos, no watermark, no signature,
no gold bars, no banknotes, no animal characters, no specific movie or game IP,
no greedy villain face, no pure black, no neon, no candy colours, no plastic toy
look.
```

---

## 4. 无主 · 底层 · R06 新洲 / R07 / R09

### 4.1 身份与证据边界

- 【正典】阵营底层；据点 R06（自立者 45 / 互助会 25）、R07（不走的 15）、R09（互助会 15）；区注逐字「每天都有新人到，最热闹，也最没根基。」（`FACTION-VISUAL-SYSTEM-v1.md` §1.1–§1.2；`regions.json`）。
- 【INFERRED】职能＝无户籍劳力、互助、以物易物；目标＝不被收编、靠互助活下去；资源＝劳力、可换物品、互助账；冲突＝被产能方吸收、无货币只能换物。反推依据即组织名与区注。
- 【NEEDS CEO】「最没根基」的法律含义与自立者判定口径无正典；本件不写无主的正式身份定义、不新增行会数量。
- 【DESIGN】价值层级：拼贴、可拆、靠补丁差异建立层级，**不靠统一制服色**；**禁止贫困符号堆砌、禁止画成犯罪窝点**，要读出互助与选择（FACTION-VISUAL-SYSTEM §3 / RESIDENT-VISUAL-SYSTEM §5.2）。「不走的」是固定但无产权——固定 ≠ 有产权，画法必须区分（FACTION-VISUAL-SYSTEM §4.6）。

### 4.2 文化仪式与日常行为【DESIGN；每条带现实锚】

| 仪式 / 行为 | 现实锚【正典 / INFERRED】 | 视觉落法【DESIGN】 | 系统映射 |
|---|---|---|---|
| **「新人挂一块临时门牌」**：每天到的人先在互助会内核挂一块无字临时门牌，再打一个绳结记一笔互助账 | 区注「每天都有新人到」＋互助会 / 自立者 | 临时门牌为无字几何片；绳结板上的结数用形状不用数字 | S7 谁也不站 / S4 互助账 |
| **「共食棚分食」**：棚下共享一餐，高低不齐的摊棚之间有通行留白 | 区注「最热闹」＋共食棚【DESIGN，源自 FACTION-VISUAL-SYSTEM §2.2】 | 叠层帆布棚、无字货箱、斜拉绳；摊位间留白 ≥20% | S1 在场 / S4 |
| **「以物易物」**：无货币，用无字价签的缺口档数换物；小生意的价由势力定 | INFERRED「无货币只能换物」＋SILICON-WORLD-PLAY L75 | 价签是形状与缺口，不写价格；小件在大件内设并行入口 | S6 以物易物 / S3 |
| **「不走的守着固定据点」**：有人决定留下，据点固定但没有产权标记 | 组织名「不走的」＋FACTION-VISUAL-SYSTEM §4.6 | 固定结构 + 无产权符号：不挂封地牌、不挂门牌所有权刻线 | S7 / S5 |
| **「帮 / 教 / 换身份代活一天」**：外来者帮与教，功劳记在居民头上；居民可换一个身份代活一天【DESIGN 接口，非正典】 | D10 外来者 `by:"player"`；无主判定【NEEDS CEO】 | 被帮者载体写 kept；不写玩家记忆、不给玩家户籍；画面不标身份文字 | S5 只能靠被记住 / S7 |

### 4.3 服装四锚点【DESIGN】

| 锚点 | 无主落法 |
|---|---|
| 职能标识 | **织造**（拼贴、修补）为主，**建设**（棚架、摊车）为辅；剪影可辨一块斜拼布或一只挂具 |
| 势力色位 | **没有统一阵营色**：低饱和再生色靠补丁差异建立层级；`rustEnamel` / `hazardOchre` 只作小面积热闹点缀，不上全身 |
| 宿主接口 | 自立拼装搭扣为主（呼应自立者 / 互助会）；人源接触件 `skinWarm` ≤3%；机源接口可外露但必须是旧件 |
| 未了之物 | 绳结板上还没打的一个结 / 一块还没挂上去的临时门牌；同区不重复 |

### 4.4 表面处理【DESIGN】

回收板与二手布料按 3–5 档明度做硬边补丁，补片与原件同框；绳锚点、挂扣、关节有 0.03–0.08 m 掉漆边；帆布折缝沿受力方向；接缝轻积尘，`sageWeeds` ≤2%；`rustEnamel` / `hazardOchre` 小面积点缀；`signalCyan` ≤1% 只在互助会内核安装槽且仅 EMISSIVE；摊间暗缝保持浅青可读，**不做近黑、不做脏污堆叠**。

### 4.5 三件核心道具【DESIGN；名称与职能来自既有道具清单】

| 道具 | 职能 / 尺度 | 无字与磨损证据 |
|---|---|---|
| **互助绳结** | 保管（互助账）；绳结板挂在内核墙 0.125 m 栅格挂点，结数分档可触 | 用结的形状与位置表示欠 / 还，不写数字；绳端磨毛 |
| **摊车挂杆** | 织造 / 建设；横杆把手分高低两档，小件可挂在大车边缘 | 挂点掉漆、绳痕；无字价签用缺口档数表示 |
| **行会牌** | 译言 / 保管；细杆顶一块无字几何牌，上半部唯一记忆钩 | 双面不同材质拼片表示「谁也不站」；无字、无发光、无 logo |

### 4.6 场景三件套【DESIGN；亮版重述 REGION-KEY-ART R06 §2】

1. **地面接触线**：一排密集但可读的摊位线，0.15 m 路缘；互助会内核 1.6×2.2 m 门；摊位间留白 ≥20%，不做满铺。
2. **中段功能槽**：高低不等的叠层帆布棚，**一条斜拉绳从最高棚顶拉向地面锚点**，全件唯一强斜线；棚下只见无字货箱与挂槽 —— 第一落点是内核门口，绳是第二落点。
3. **顶部记忆钩**：一根细杆顶一块**无字行会牌**，几何形状，占不透明像素 3–12%，只在上半部，无发光。
- 负空间＝摊间通道；生长态＝初到 / 立住 / 被吸收（原点与门尺寸不变，棚高差只作 0.125–0.25 m 附属变化）。固定据点不配产权标记。

### 4.7 阳光亮版配色【DESIGN 落位；hex 正典】

`animeCream #E8DCC4` + `dustConcrete #A7A196` 高 ramp 占 70%（棚面受光折、内核墙、地面）；`oxideTeal #4A7C82` + `sageWeeds #7E8B6A` 占 20%（棚架、帆布、旧布）；≤10%：`rustEnamel #C65A2E` 与 `hazardOchre #D8A93A` 小面积热闹点缀、`signalCyan #6FD3D6` ≤1% 只在内核安装槽（EMISSIVE）；`charcoalOpenings #262A2C` 只做摊间极小暗缝且可读。平均明度 155–190，留白 ≥25%。靠补丁 3–5 档差异而非统一色建立层级。

### 4.8 Seedream Pro Prompt（英文，可直接粘贴）

```text
bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language, stylized 3D
sensibility translated to fixed orthographic 2.5D, warm daylight, clean cream and
light concrete dominance, lively but controlled district identity, soft dark-teal
shadows never black, hopeful mood, clear silhouette and readable object shapes,
technology hidden in friendly public service infrastructure, not cyberpunk, not
gloomy, not near-black, not candy oversaturated.

Subject: an R06 new-city mutual-aid courtyard vignette of a silicon-based
civilization, lively and friendly with newcomers arriving every day. Foreground:
a dense but readable row of stalls, a 0.15 m curb, one unlettered 1.6 x 2.2 m
mutual-aid core door, generous clean resting space between stalls, never packed.
Middle: layered canvas canopies of uneven heights, one single diagonal rope from
the tallest canopy to a ground anchor as the only strong diagonal, plain crates
and hanging slots beneath; the core doorway is the first landing point. Top: a
thin pole holding one blank geometric guild plate, no glyphs, no glow, a small
upper memory hook. A knot board hangs at the core wall and a few unlettered barter
tags use notch counts instead of prices. Residents and newcomers stand together
in patchwork costumes: reclaimed boards, second-hand cloth, three to five visible
patch values, no uniform faction colour, self-assembled buckles, one blank
temporary door tag, one knot still untied, wrist or belt host interface; warm and
helpful, not poor and not criminal. Surface: hard-edged patch zones, 0.03-0.08 m
chipped edges at rope anchors, light dust in seams, small sage and rust patches,
one tiny cyan mutual-core slot under one percent emissive, dark seams kept a
readable light teal. Bright 70/20/10 colour script: animeCream #E8DCC4 and
dustConcrete #A7A196 high ramp dominate, oxideTeal #4A7C82 and sageWeeds #7E8B6A
structure, rustEnamel #C65A2E and hazardOchre #D8A93A small lively accents,
charcoalOpenings #262A2C only in tiny readable gaps, average luminance 155-190,
at least 25 percent clean resting area. Albedo only: base colour and brush
strokes, no cast shadow, no contact shadow, no baked AO, no window glow, no rim
light, no key light. No text, no letters, no numbers, no glyphs, no fake writing,
no logos, no watermark, no signature, no animal characters, no specific movie or
game IP, no slum poverty cliches, no crime-den look, no pure black, no neon, no
candy colours, no plastic toy look.
```

---

## 5. 三势力同框对照与互斥【DESIGN】

| 维度 | 法规方（依附） | 资本方（依附） | 无主（底层） |
|---|---|---|---|
| 一句话 | 删过头的人正在被找回来 | 一半空置仍在计价，留下来的人在等 | 每天来新人，靠互助活，谁也不站 |
| 仪式动作 | 抽出托盘 → 放回令牌 → 压有效封条 | 看分割线 → 挂账 → 棚下等 | 挂门牌 → 打结 → 共食 → 换物 |
| 职能锚 | 记录 / 保管 | 保管 / 记录 | 织造 / 建设 |
| 强调色位 | 卷宗夹一处 teal；印章位 rust ≤5% | 结算中性；两枚对冲小夹 | 无统一色；补丁 3–5 档差异 |
| 场景唯一斜线 | 斜向抽出的档案托盘 | 放下的镀锌卷帘 | 斜拉绳 |
| 顶部记忆钩 | 缺角无字封印板 | 倾斜空框 | 无字行会牌 |
| 负空间 | 长凳空位 | 空置半面 / 卷帘下 | 摊间通道 |
| 明度重心亮版 | cream + pale concrete | cream 高 ramp | cream + rust 暖帆布 |
| 一律禁止 | 审讯室 / 纯恶人 | 金条 / 贪婪脸谱 | 贫困堆砌 / 犯罪窝点 |

**互斥判据**：三者的空位语义不同 —— 法规方的空位是「还没找回的人」，资本方的空面是「搬走但仍计价的人」，无主的空通道是「留给新人的路」；不得互换，不得用同一种空位画法表达三者。三者的强调色也不得互换：印章位 ≠ 对冲夹 ≠ 补丁差异。

---

## 6. 一票否决清单（呈图前自检）

1. 出现可读文字 / 伪字形 / 数字 / logo / 水印 / 签名 → 退（T09）。
2. 出现动物都市角色、地名、气候墙、微缩围栏、口号、专属道具，或任何具体 IP 角色 → 退。
3. 近黑大块、灰炭主导、冷黑科技面板、霓虹赛博、紫粉青高饱和铺满 → 退（v4 §6）。
4. 法规方画成纯恶人、资本方画成纯反派、无主画成贫困符号或犯罪窝点 → 退（FACTION-VISUAL-SYSTEM §3）。
5. 一个场景出现两条强斜线 / 两个记忆钩 / 无负空间 / 留白 <25% → 退。
6. 服装全身换阵营色、势力色位多于一处、未了之物画成头顶图标 → 退。
7. 道具带可读价格 / 编号，或发光代替表面变化，或道具不落八职能 → 退。
8. albedo 带光 / AO / 接触影 / 窗光；非 EMISSIVE 区发光 ≠0；`signalCyan` >1% → 退。
9. 把【INFERRED】仪式写成设定、把【DESIGN】写成已采用、写「第 685 天现状」或人口 12361/27 → 退（CANON-AUDIT T01/T02）。
10. 小孩看不出「它在做什么」，或大人看不出「它为什么这样做」 → 退（REALITY-ABOVE-REALITY §3 闸 3）。

> 本件所有 Seedream Pro 段落是**概念候选提示词**：未出图、未过 G-DESIGN/G-TECH/G-ART、未过 asset-check / IoU / 色数 / 引擎导入，不得当资产采用。作品 ≠ 采用，`review.status=pass` 只解锁可被采用，采用由世界结算（D15）。

---

## 7. 证据引用与待裁决

**必读三件**
- `silicon-earth/world/ugc/CONCEPT/FACTION-VISUAL-SYSTEM-v1.md`：§0 标记法；§1.1 九区底表；§1.2 九势力 × 四阵营；§1.3 两公理硬约束；§2.2 建筑 / 材料 / 色角色 / 标识物；§2.3 玩家接口与九系统；§3 四阵营价值层级；§4.4 法规方 / §4.5 资本方 / §4.6 无主；§5 证据引用。
- `silicon-earth/world/ugc/CONCEPT/COLOR-DIRECTION-v4-SUNNY-WESTERN-3D-STUDIO.md`：§1 目标；§2 明度与占比；§3 亮色板；§4 九区明亮基因（R03 / R05 / R06）；§5 Prompt 必写段；§6 硬禁。
- `silicon-earth/world/ugc/CONCEPT/REALITY-ABOVE-REALITY-v1.md`：§2 硅基现实锚；§3 四道闸；§4 老少皆宜；§5 Steam 差异化；§7 一票否决。

**补充**
- `silicon-earth/world/ugc/CONCEPT/ANIMAL-CITY-ANIMATION-TRANSFORM-COSTUME-MAKEUP-PROPS-DESIGN-v1.md`：§1.1 服装四锚点；§2 表面处理五层；§3.1 道具四原则；§3.2 R03/R05/R06 道具清单。
- `silicon-earth/world/ugc/CONCEPT/REGION-KEY-ART-v1.md`：R03 §0–§5、R05 §0–§5、R06 §0–§5（三件套与接口，旧暗 hex 只作结构参考，色以 v4 为准）。
- `silicon-earth/world/ugc/CONCEPT/RESIDENT-VISUAL-SYSTEM-v1.md`：§1.4 八职能；§5.2–§5.3 阵营层级与势力色位；§6.1 四种记忆跨度载体。
- `silicon-earth/world/ugc/CONCEPT/CANON-AUDIT-v1.md`：§0 标记；§1 C07/C09/C15/C17/C18/C20；§2 T01/T02/T07/T08/T09。
- `silicon-earth/world/ugc/style.json` L42–L49：九个色角色 hex 唯一来源。
- `silicon-earth/modules/m-w1-regions/data/regions.json`、`silicon-earth/modules/m-p1-resident/src/census/assign_powers.py`、`silicon-earth/docs/CHARTER.md`、`silicon-earth/docs/DECISIONS.md`（D10/D15/D18/D24/D25）：正身与裁决。

**【NEEDS CEO】待裁决，本件不选边**：R03 被找回者与找回判定；R05「搬走 / 等待」判定；R06「最没根基 / 无主」判定；39 vs 34 组织计数分歧；v5 替代色板是否升格。

**本件造闸六问**：标定依据＝只引用上述正典 / v4 / 既有概念件，未引入新阈值；负控＝第 6 节一票否决 + CANON-AUDIT T01–T09；能力边界＝判不了审美好坏、判不了待裁决口径、未跑机检；唯一判据＝hex 在 `style.json`、机位在 D18/D24、势力和区在代码正身；失效条件＝v2/v3 暗色口径不适用、day685 缺数据时「现状」呈图不适用、旧 60°/yaw0 套件只作参考件；验证记录＝2026-12-06 只读核对上述文档，**未出图、未机检、未盲评**。
