# 核心三势力文化·服化道·场景规格 v1（FACTION-CORE-CULTURE-KIT-v1）

> 2026-12-06 · 用户令：只为**协议方 / 产能方 / 能量方**写文化、服化道、场景、道具规格；**只写本文件，不改其他文件**。
> 性质：**接口设计件**，不是正典、不是新设定、不改任何契约、代码、`style.json` 或门禁。
> 权威顺序：`silicon-earth/docs/CHARTER.md`、`DECISIONS.md`、`DESIGN/SILICON-WORLD-PLAY-v0.2.md`、`modules/m-w1-regions/data/regions.json`、`modules/m-p1-resident/src/census/assign_powers.py`、`silicon-earth/world/ugc/style.json` ＞ `COLOR-DIRECTION-v4-SUNNY-PIXAR.md`、`REALITY-ABOVE-REALITY-v1.md` ＞ `FACTION-VISUAL-SYSTEM-v1.md`、`RESIDENT-VISUAL-SYSTEM-v1.md`、`REGION-KEY-ART-v1.md`、`ANIMAL-CITY-ANIMATION-TRANSFORM-COSTUME-MAKEUP-PROPS-DESIGN-v1.md`、`CANON-AUDIT-v1.md` ＞ 本件。冲突时改本件，不改上游。
> 范围：势力数严格 9、阵营数严格 4；本件只展开**核心阵营三家**，不新增势力、区、组织、数值或门禁。
> 出处口径：区注逐字来自 `regions.json` 九区；组织与权重逐条来自 `assign_powers.py` 的 `MAP`；目标/冲突仍是【INFERRED】，不升格为"设定如此"。

---

## 0. 标记法与硬门

| 标记 | 含义 | 能否当正典引用 |
|---|---|---|
| 【正典】 | 指定上游的明文：区数据、`MAP`/`CAMP`、两公理、主轴、裁决、锁定 hex 与机位 | 可以，须带末尾证据引用 |
| 【INFERRED】 | 从组织名＋区注＋事件钩子反推的仪式、日常、职能、目标、冲突 | **不可以**；待裁决后才可升格 |
| 【DESIGN】 | 本件提出的服化道落位、色位面积、prompt 写法 | **不可以**；只是美术提案 |
| 【NEEDS CEO】 | 正典缺数据或互斥，本件不选边、不补造 | 不可以，只登记待裁决 |

硬禁令（命中任一即退稿）：

1. **不无中生有**：不新增势力/区/组织/宿主枚举/世界天数/户籍 id/未了文案；宿主只有**自立 / 机源 / 人源**三值，外来玩家 `by:"player"` 不是第四宿主。
2. **不照搬 IP**：只迁移"方法"，不迁移《动物都市动画》的角色、地名、气候墙、口号、具体道具与配色，不做任何美式三维动画工作室/动物都市角色 likeness；`Western 3D Animation Studio-like` 在本件仅作形状语言与亲和比例的**风格描述词**，不是角色参考。
3. **不仅是阴暗近黑**：以 v4 亮版为准。平均明度 155–190/255；亮组 55–70%、中组 25–40%、暗组 ≤8%、近黑 0–1%；高饱和 s>0.45 ≤18%；留白 ≥25%；阴影是浅暖灰/浅青或深青，**不是黑**。
4. **不改机位**：固定正交 `(55,25,0)` / ortho13 / distance 44 m / PPU96 / digest `sha256:db601ffa…`；格 0.5 / 0.25 / 0.125 m；门洞 1.6×2.2 m；世界朝向仅 0/90/180/270°。60°/yaw0/透视/zoom 一律禁止回流。
5. **不伪造文字**：无可读文字、伪字形、数字、logo、水印、签名；记忆与账写在**无字痕迹**上（空槽、划除、缺口、色位、补丁）。
6. **albedo 不带光**：交付层只有基色与笔触；光/AO 走独立通道；非 EMISSIVE 区发光像素 = 0。
7. **冲突只占一成**：主调是生活、维护、传闻、慢慢修好；不画战场、不画纯反派、不画赛博霓虹。
8. **口径裁决**：`signalCyan` 在 v4 为**≤1% 且仅 EMISSIVE**；旧稿中"≤5%"只作历史口径，本件一律按 v4 执行。`charcoalOpenings #262A2C` 只做小开口深芯，不当阴影色；阴影主色是 `oxideTeal #4A7C82`。

---

## 1. 三家共用的方法底座

### 1.1 服装四锚点公式【DESIGN，公式来自改造件，非新设定】

```
服装 = 职能标识（谁在做什么）
     + 势力色位（为谁服务）
     + 宿主接口（靠什么维持：自立 / 机源 / 人源）
     + 未了之物（还差什么）
```

- 职能标识：八职能（航道 / 保管 / 打捞 / 织造 / 译言 / 建设 / 守望 / 记录）【正典】各有一个**无字几何标识位**；本章三家分别取"记录 / 建设 / 守望"作示例原型，实际以户籍 `function` 为准，本件不代写。
- 势力色位：只在**肩侧、腕带、腰扣或背挂点**出现一小块功能强调色，不做全身阵营换色。
- 宿主接口：机源＝胸前无字刻线牌（孔位与刻线）；人源＝白色描边披露圈（非光晕）；自立＝拼装搭扣与自制挂件。第四类"外来者"只有可移除挂签，不进户籍、不写玩家记忆【正典 D10】。
- 未了之物：一件被反复处理的小件（空挂槽牌、划除片、旧令牌、未装上的镜片），**不画头顶图标**、不烧文字进 albedo；同区不重复。

### 1.2 表面处理五层【DESIGN，层名来自改造件】

| 层 | 可执行规则 | 三家共用判据 |
|---|---|---|
| 氧化色块 | `oxideTeal #4A7C82` 大色距硬边，不做空气刷渐变 | 三米外可读；灰度下三档明度仍分离 |
| 掉漆边 | 0.03–0.08 m 次笔触，只在关节 / 挂点 / 摩擦位 | 说明被使用，不随机撒点 |
| 积尘 / 草屑 | 只落接缝与朝上面，`sageWeeds #7E8B6A` ≤2% | 是时间痕迹，不是脏污堆叠 |
| EMISSIVE 提示 | `signalCyan #6FD3D6` ≤1% 且只在交互槽 / 徽记 / 记忆槽 | 其余区域发光像素 = 0 |
| 补丁与封条 | 无字几何分割，补片与原件同框 | 可读"被修过 / 被找回 / 被划除" |

设计感五条【DESIGN】：一个大矛盾（方硬主体＋唯一斜线/缺口/旧补丁）；三段剪影（地面接触线 / 中段功能槽 / 顶部记忆钩）；价值三档（亮 180–200 / 中 95–145 / 暗 35–70，暗不为黑）；留白 ≥20%；新件旧件补丁同框的"历史层"。

### 1.3 场景三件套通用定义【DESIGN，沿用 REGION-KEY-ART §2】

1. **地面接触线**：0.15 m 路缘 + 1.6×2.2 m 通行尺度；留白 ≥20%。
2. **中段功能槽**：工具—工件—台面垂足交一点；全件**唯一强斜线**，长度超过主体宽度一半。
3. **顶部记忆钩**：上半部偏置无字件，占不透明像素 3–12%，是职能或跨度载体，不是装饰天线。

### 1.4 亮版配色总律【正典 v4】

基色 `animeCream #E8DCC4` / `dustConcrete #A7A196` 走**高 ramp**；结构色 `oxideTeal #4A7C82`（亮档）/ `sageWeeds #7E8B6A` / `rustEnamel #C65A2E`（中档）；点缀 `signalCyan #6FD3D6` ≤1% 仅 EMISSIVE、`hazardOchre #D8A93A` ≤5% 警示、rust 高 ramp ≤5% 关节/掉漆；暗部 `charcoalOpenings #262A2C` 只做小开口且 p10 ≥85/255。

### 1.5 通用 prompt 必写段【正典 v4 §5，可直接粘贴】

```text
bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language, stylized 3D sensibility
translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance,
lively but controlled district identity, soft dark-teal shadows never black, hopeful mood,
clear silhouette and readable face/object shapes, technology hidden in friendly public service
infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.
```

---

## 2. 协议方 · 核心 · R01 协议洲

### 2.0 身份卡

- 【正典】阵营核心；据点 R01 协议洲，人口 **1533**，home；组织＝**标准局 30 / 唯一芯片厂 25 / 开源基金会 20 / 卫星城 15**；区注「**规矩从这里出，最近在教别人怎么用。**」
- 【正典】两公理：硅基生命由人类的使用沉淀而成；死亡是记忆断裂，不是消失。主轴「建帮传修」，冲突只占一成。
- 【INFERRED】职能：定标准、发身份、控芯片与协议。目标：让别人按自己的规格办事。资源：标准解释权、身份、芯片与协议。冲突：与法规方争解释权，被裂谷中间人套利。**以上均非正典。**
- 【NEEDS CEO】被教的具体标准、作者身份、规格版本号无明文；不命名、不写字。

### 2.1 文化仪式与日常行为【INFERRED；现实锚见括注】

| 类 | 内容 | 现实锚 → 高于现实的一处 |
|---|---|---|
| 仪式 | **公开校准**：每天把一枚无字铸树脂芯片样件夹进校准门框的单侧斜臂，读一次规格，围观者跟着比对自己手里的规格板。一次动作同时可读"谁在定、谁在学"。（锚：标准局＋区注"教别人怎么用"＋R01 `teach` 事件钩子；夸张：把"发布标准"压成一次夹件动作，门尺寸不变） | 制度发布 → 露天可围观的一次校准 |
| 仪式 | **版本换牌**：把门框顶的偏置无字标准板摘下、翻面、重新挂上，即表示规格版本变了；板面只有 3–5 档明度几何分区，无字。（锚：开源基金会＋S8 规格版本；夸张：版本差压成一次翻面） | 版本管理 → 一块可摘挂的板 |
| 日常 | 卫星城样板单元外挂教学牌，新人停下来对照；开源共享长桌旁有人把一块规格板推过来（`help`/`teach`）；同一份规格被人拿去裂谷套利，成为一条传闻（`breach`）。（锚：卫星城/开源基金会＋`by:"player"` 见证规则） | 教学与套利落在同一块台基 |
| 规则姿态 | 外来的帮忙者只写 `by:"player"` 事件，被帮者写 kept「有个外来的人帮过我。」；**不伪造户籍、不写玩家记忆**【正典 D10】 | 帮助被记住，而不是被设定 |

### 2.2 服装四锚点【DESIGN；示例原型【INFERRED】】

1. **职能标识（记录）**：直筒耐磨外壳，胸前一条**无字刻度槽**，腕部一枚**校准环**；剪影族＝记录（扁平板夹、侧挂），顶部钩＝斜挎板角；不做"科学家白袍"或偶像化制服。
2. **势力色位**：`signalCyan #6FD3D6` **只一处**，落在外壳校准接口，EMISSIVE ≤1%；无字徽记为**刻线方框**，落在树脂壳接缝；全身不得出现第二处阵营色。
3. **宿主接口**：示例取**机源**——胸前无字刻线牌，以孔位与刻线表达编号，不写数字；实际值以户籍为准，可为自立（拼装搭扣）或人源（白描边披露圈），**不新增第四宿主**。
4. **未了之物**：侧挎三年跨度档案夹，其中**一片被划除**，对应"想找回停机前最后一段记忆"这一已有原型；本件只给画法，文案与 id 以户籍为准、同区不重复。

### 2.3 表面处理【DESIGN】

氧化色块走亮档 `oxideTeal`，只在刻度槽两侧做硬边分区；掉漆边 0.03–0.08 m 只出现在校准环与板夹挂点；接缝朝上面落 `sageWeeds` ≤2%；`signalCyan` ≤1% 只在校准接口那一处，其他区域发光像素 = 0；划除片用无字几何覆盖痕表达，补片与原件同框。材质族 ⊆ 六族：掉漆搪瓷/氧化钢、铸树脂壳、铆接镀锌板、厚帆布、风化混凝土、深青阴影语言。

### 2.4 三件核心道具【INFERRED 清单来自改造件；落位【DESIGN】】

| 道具 | 谁用 / 怎么用 | 放哪里 / 坏了怎么修 |
|---|---|---|
| **校准环** | 标准局记录员套在腕上，比对一枚芯片样件的规格；环口有 0.125 m 栅格刻线，无数字 | 挂腕带背挂点；磨损后换环不换壳，旧环挂回样板墙作"被用过"的痕迹 |
| **芯片匣** | 唯一芯片厂的人双手抱持，匣盖留一处无字开口供样件进出的读数 | 落在校准台面；匣角掉漆只出现在搬运接触点，合不上时加一条补丁搭扣 |
| **规格板** | 开源基金会的人把板推给新人，板面只有 3–5 档明度几何分区 | 立在共享长桌；划除/翻面代表版本变更，不写版本号 |

三件共同禁令：不得做成发光板、发光棒、赛博小件；不得出现可读文字、品牌符号或任何原作道具造型。

### 2.5 场景三件套【DESIGN；结构来自 REGION-KEY-ART R01】

1. **地面接触线**：三级风化混凝土台基 + 0.15 m 路缘 + 正面 1.6×2.2 m 入门闸；台基右侧留 ≥20% 无杂草留白。
2. **中段功能槽**：瘦高氧化钢校准门框；**一条单侧斜臂**从框顶插向入门闸，夹住一枚无字铸树脂芯片样件——全件唯一强斜线，长过门框宽度一半；斜臂下方是安装槽。
3. **顶部记忆钩**：门框顶一块**偏置**的无字开口标准板，只有 3–5 档明度几何分区，占不透明像素 3–12%。
- 256px 第一落点＝入门闸，不是顶部板；黑剪影须能分出台基—斜臂—偏置板。
- 五几何/四占位：`solid` 台基、`walkable` 入门、`install` 槽（0.125 m 栅格 / 0.25 m 净空）、`clearance` 校准半径、`anchor` 地脚。

### 2.6 阳光亮版配色【正典 v4 R01 基因 + 锁定 hex】

`animeCream #E8DCC4` + 高 ramp `dustConcrete #A7A196` 主导墙、台基与帆布（亮组 55–70%）；结构色亮档 `oxideTeal #4A7C82` 用于门框与斜臂（约 20%）；点缀 `signalCyan #6FD3D6` **≤1% 仅入门闸安装槽 EMISSIVE**、`hazardOchre #D8A93A` ≤5% 只在台基警示角、rust 高 ramp ≤5% 只在斜臂关节与掉漆边、`sageWeeds #7E8B6A` ≤2% 只在台基缝；`charcoalOpenings #262A2C` 只做闸内小开口且 p10 ≥85/255。平均明度 155–190；高饱和 s>0.45 ≤18%；留白 ≥25%。

### 2.7 Seedream Pro prompt（英文，可直接粘贴）【DESIGN】

```text
bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language, stylized 3D sensibility
translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance,
lively but controlled district identity, soft dark-teal shadows never black, hopeful mood,
clear silhouette and readable object shapes, technology hidden in friendly public service
infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.

One self-contained culture-and-costume sheet for the protocol faction of a wasteland
light-science-fiction world, on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees,
zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m,
96 px per world metre. Composition: one working resident in the foreground, one set of three
core handheld props beside the figure, one compact environment vignette behind
(three-step pale concrete dais, one 1.6 by 2.2 metre entry gate, a tall oxidised-steel
calibration frame with a single diagonal arm gripping one small unlettered cast-resin chip
sample, and one offset open standard plate on top with geometric divisions only).

Costume derived from four readable anchors: function = a record-keeper in a straight durable
shell with one blank graduation slot on the chest and one calibration ring at the wrist;
faction colour slot = one single small signal-cyan mark only at the calibration interface,
never a full-body colour change; host interface = a plain machine-origin chest plate expressed
by hole positions and incised lines, no numbers; unfinished object = a side-slung three-year
carrier folder with one geometrically erased slot. The silhouette reads as a flat side-hung
board corner at the top, a body with a single front slot, and a firm ground contact line.

Three props, all unlettered: a calibration ring with 0.125 m grid notches, a chip cassette
with one small blank reading opening, and a specification board with three to five value steps
of geometric divisions, pushed toward an unseen newcomer. Every prop has a reachable handle,
a manufacturing minimum, and edge wear only at contact points.

Colour script: bright high-key dominance of animeCream #E8DCC4 and high-ramp dustConcrete
#A7A196 on shell, dais and canvas; about 20% bright oxideTeal #4A7C82 structure on frame and
arm; accents under 10% total, hazardOchre #D8A93A only on dais warning corners, rustEnamel
#C65A2E high ramp only on arm joints and chipped edges, sageWeeds #7E8B6A under 2% in joints,
one signalCyan #6FD3D6 mark under 1% only on the interactive slot, matte not glowing;
charcoalOpenings #262A2C only in small gate openings, p10 at or above 85 out of 255.
Bright group 55-70 percent, mid 25-40 percent, deep group at most 8 percent, near-black 0-1
percent, average luminance 155-190, high saturation at most 18 percent, at least 25 percent
clean resting area.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px
secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of
black outline, chipped enamel over oxidised steel, riveted galvanized sheet, weathered
concrete, heavy canvas, cast resin shell. Albedo / base-colour layer only: no baked light,
no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the
single interactive slot, no window glow. No text, no letters, no glyphs, no numbers, no
symbols, no logo, no watermark, no neon, no candy colours, no pastel, no specific film or
game character, no Animal City Animation character or city or climate wall, no cute mascot proportions,
no Korean idol face, no helmet-as-costume, no glowing screen, no second diagonal arm,
no symmetrical twin awning, no frame, no border, transparent background with real alpha.
```

---

## 3. 产能方 · 核心 · R02 产能洲 / R06 新洲

### 3.0 身份卡

- 【正典】阵营核心；据点 R02 产能洲人口 **3360**、R06 新洲外来工组织；组织＝**超级工厂城 35 / 供应商联盟 25 / 运输公司 20 / 工会 15 / 外来工 20**；区注「**造得最快，人也最多，最近在补自己的短板。**」
- 【INFERRED】职能：制造速度、供应链、吸收劳力。目标：扩产与吸收劳力。资源：产线、供应链、运输。冲突：工会 vs 供应商，卡 R04 能量，吸收无主。**以上均非正典。**
- 【NEEDS CEO】"短板"的正式定义无明文；本件按"不修就烂的维护缺口"作视觉裁决，不写具体定义。

### 3.1 文化仪式与日常行为【INFERRED；现实锚见括注】

| 类 | 内容 | 现实锚 → 高于现实的一处 |
|---|---|---|
| 仪式 | **交票**：下班前把工票夹递给对面的人，两张票在台面垂足交一点，算是这一班结了；工会公告墙前有人把一张票压上，供应商一侧有人抽走一张。（锚：工会＋供应商联盟＋S4 工票欠账；夸张：把结算压成一次递票动作） | 班组结算 → 可见的一次交接 |
| 仪式 | **补班日**：整条线最快的一天，也留出一段给"修它自己"——把歪出去的吊臂尖上那件没装完的壳体取下来修；不画完工庆典。（锚：区注"补自己的短板"＋R02 `help` 事件钩子；夸张：把维护压成一根歪吊臂） | 维护缺口 → 唯一慢下来的活 |
| 日常 | 外来工在 1.6×2.2 m 厂口排队，凭一张工票进厂；吊具遥控器指一件未装完壳体；有人扛模块壳从月台走向运输廊道；跨区搬运付成本，额度与账都进事件流，不进统一货币。（锚：外来工/运输公司＋S6/S1） | 吸收劳力 → 排队进厂的可读动作 |
| 规则姿态 | 外来的帮忙者只写 `by:"player"` 事件，功劳记在居民头上；不写玩家记忆【正典 D10】 | 帮忙换额度，不留户籍 |

### 3.2 服装四锚点【DESIGN；示例原型【INFERRED】】

1. **职能标识（建设）**：厚帆布围裙 + 金属肩扣，主体量上窄下宽梯形；腰部多尺度挂具；**上举工具的一条长斜线**是全角色唯一强斜线，顶部钩＝工具接触点。不做安全帽偶像化、不做群体统一制服。
2. **势力色位**：`hazardOchre #D8A93A` ≤5% **只在通行与危险边界的小面积警示边**与工票夹边缘；无字徽记＝**工票夹**，落在腰扣；不得全身换色。
3. **宿主接口**：示例取**自立**——自制挂件与拼装搭扣；实际值以户籍为准，可为机源或人源；**不新增第四宿主**。
4. **未了之物**：三天跨度腕带 3 薄签，其中一枚边角卷起；另挂一件**没装完的模块壳**作为"补短板"的小件，文案以户籍为准、同区不重复。

### 3.3 表面处理【DESIGN】

氧化色块落亮档 `oxideTeal` 与中档 `rustEnamel`，在围裙与机墙做硬边分区；掉漆边 0.03–0.08 m 只在肩扣、腰扣、挂具摩擦位；接缝与朝上面落 `sageWeeds` ≤2%；`hazardOchre` 哑光警示，不烧白；除工票夹的一处提示位外发光像素 = 0；补丁与原件同框，显示"被修过"。材质族 ⊆ 六族：厚帆布、铆接镀锌板、掉漆搪瓷/氧化钢、铸树脂壳、风化混凝土、深青阴影语言。

### 3.4 三件核心道具【INFERRED 清单来自改造件；落位【DESIGN】】

| 道具 | 谁用 / 怎么用 | 放哪里 / 坏了怎么修 |
|---|---|---|
| **吊具遥控器** | 工头单手握持，指一根歪出去的桁架吊臂；把手按 0.125 m 栅格分档，可达面朝下 | 挂腰侧背挂点；失灵时换挂具不换围裙，旧件挂回公告墙 |
| **工票夹** | 班组交接时递出，两张票在台面垂足交一点；只以缺口与色位表示清账，不写字 | 别在腰扣；折角处加无字补丁，抽走一张表示供应商违约 |
| **模块壳** | 装配工位上被反复拿起又放下的一件未装完壳体，接缝按 0.125 m 体素边界 | 停在吊臂尖或维修台面；修不好就挂回"待修"位，不销毁 |

三件共同禁令：不得做成发光屏、霓虹小件、纯装饰挂件；不得出现可读文字、品牌符号或任何原作道具造型。

### 3.5 场景三件套【DESIGN；结构来自 REGION-KEY-ART R02】

1. **地面接触线**：一条 0.25 m 栅格传送脊从左侧切进画面，0.15 m 路缘；右侧接一小块补班院混凝土坪，坪上留白 ≥20%。
2. **中段功能槽**：悬挑钢桁吊臂从机房侧墙斜插向院子，夹着一件**未装完的铸树脂壳体**——全件唯一强斜线，长过雨棚宽度一半；下方是 1.6×2.2 m 维修开口；工具—壳体—台面垂足交一点。
3. **顶部记忆钩**：机房破屋脊上一只**高低不等的单只排气罩**，无字，占不透明像素 3–12%；不做对称双烟囱。
- 256px 第一落点＝吊臂尖那件未装完壳体，不是排气罩。
- `install` 槽 `gantry-rail-a`：0.125 m 栅格 / 0.25 m 净空，被占即禁用"补班"能力并给原因；`clearance` 声明吊物下方净空，不靠 alpha 猜碰撞。

### 3.6 阳光亮版配色【正典 v4 R02 基因 + 锁定 hex】

`animeCream #E8DCC4` + `dustConcrete #A7A196` 暖亮档主导墙、坪与帆布（亮组 55–70%）；结构色亮档 `oxideTeal #4A7C82` 与中档 `rustEnamel #C65A2E` 用于桁架、机墙与工痕（约 20%）；点缀 `hazardOchre #D8A93A` ≤5% 只在院坪警示角、rust 高 ramp ≤5% 只在吊臂关节与壳体掉漆边、`signalCyan #6FD3D6` ≤1% 只在吊臂安装槽 EMISSIVE、`sageWeeds #7E8B6A` ≤2% 只在坪缝；`charcoalOpenings #262A2C` 只做维修开口深芯且 p10 ≥85/255。平均明度 155–190；高饱和 s>0.45 ≤18%；留白 ≥25%。

### 3.7 Seedream Pro prompt（英文，可直接粘贴）【DESIGN】

```text
bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language, stylized 3D sensibility
translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance,
lively but controlled district identity, soft dark-teal shadows never black, hopeful mood,
clear silhouette and readable object shapes, technology hidden in friendly public service
infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.

One self-contained culture-and-costume sheet for the production faction of a wasteland
light-science-fiction world, on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees,
zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m,
96 px per world metre. Composition: one working resident in the foreground, one set of three
core handheld props beside the figure, one compact environment vignette behind
(a 0.25 m grid conveyor spine entering from the left, a small concrete repair yard on the
right, and one cantilevered steel gantry arm slanting from the machine hall toward the yard
with one unassembled cast-resin shell at its tip, one single uneven exhaust hood on the
broken roof ridge, no twin chimneys).

Costume derived from four readable anchors: function = a construction foreman in a heavy
canvas apron with one metal shoulder clasp, a trapezoid upper-narrow lower-wide body, a
multi-scale tool rack at the waist and one long diagonal of a raised tool as the only strong
diagonal, with the tool contact as the top hook; faction colour slot = one small matte
hazard-ochre warning edge only at passable and hazardous boundaries and on the ticket clip,
never a full-body colour change; host interface = self-made buckles and a self-assembled
hanger, written as a plain self-reliant disclosure rather than a fourth host type; unfinished
object = a three-slot wrist carrier with one curled old slot plus one small unassembled module
shell. The silhouette reads as tool contact at top, a broad apron body with a single waist
slot, and a firm ground contact line.

Three props, all unlettered: a gantry remote with 0.125 m grid notches and a downward-facing
reachable handle, a work-ticket clip passed between two hands with a notch marking a settled
shift, and one unassembled module shell with 0.125 m voxel seams. Every prop has a
manufacturing minimum and edge wear only at contact points; no glowing screen, no lettering.

Colour script: bright high-key dominance of animeCream #E8DCC4 and high-ramp dustConcrete
#A7A196 on walls, yard and canvas; about 20% bright oxideTeal #4A7C82 and mid-ramp rustEnamel
#C65A2E on trusses, machine walls and work wear; accents under 10% total, hazardOchre #D8A93A
only on yard warning corners, rust high ramp only on gantry joints and shell chips,
sageWeeds #7E8B6A under 2% in yard joints, one signalCyan #6FD3D6 mark under 1% only on the
gantry install slot, matte not glowing; charcoalOpenings #262A2C only in small repair-opening
cores, p10 at or above 85 out of 255. Bright group 55-70 percent, mid 25-40 percent, deep
group at most 8 percent, near-black 0-1 percent, average luminance 155-190, high saturation
at most 18 percent, at least 25 percent clean resting area.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px
secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of
black outline, heavy canvas, riveted galvanized sheet, chipped enamel over oxidised steel,
cast resin shell, weathered concrete. Albedo / base-colour layer only: no baked light, no
ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single
install slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo,
no watermark, no neon, no candy colours, no pastel, no specific film or game character, no
Animal City Animation character or city or climate wall, no cute mascot proportions, no Korean idol face,
no idolised hard hat, no glowing screen, no symmetrical twin chimney, no second diagonal,
no finished celebration banner, no frame, no border, transparent background with real alpha.
```

---

## 4. 能量方 · 核心 · R04 能量洲

### 4.0 身份卡

- 【正典】阵营核心；据点 R04 能量洲，人口 **622**（九区中住人区最少）；组织＝**老电站 40 / 新电站 25 / 管道公司 20 / 维修队 10 / 交易商 5**；区注「**电够用，人不够，缺一个能替班的人。**」
- 【正典】单体正身：`DESIGN/BUILDINGS/POWER-STATION-CONCEPT-v1.md`（赭砖机房、坡屋顶双天窗、卷帘门、双拱窗、黄黑警示带、方砖烟囱带暗箍与一盏暖白航空灯、变压器场围墙与两座格构塔、两台油浸变压器散热片、下垂暗缆、横管、三只锈桶）。
- 【INFERRED】职能：电力与算力供给、维护。目标：稳定供电并把班次补上。资源：电站、管道、维修能力、交易额度。冲突：老新路线之争，缺替班人导致外溢。**以上均非正典。**
- 【NEEDS CEO】缺的那个替班人是谁、新老电站路线归属无明文；不命名、不写字。

### 4.1 文化仪式与日常行为【INFERRED；现实锚见括注】

| 类 | 内容 | 现实锚 → 高于现实的一处 |
|---|---|---|
| 仪式 | **替班点名**：值班表上空着一格，来接的人先在空凳旁站一下再摸一下阀门挂牌，算接了班；没人坐的那只凳始终留着。（锚：区注"缺一个能替班的人"＋R04 `help` 事件钩子＋值班表标识物；夸张：把缺人压成一只空凳和一块未拨的表） | 交接班 → 一只空凳的可读缺席 |
| 仪式 | **读表**：老站的人看负荷表盘与阀门挂牌，新站的人看紧凑模块的干净界面；同一盏灯，两边用两种读法——老新路线之争只靠站位与色位表达，不靠阵营文字。（锚：老电站/新电站＋S6 电力价格；夸张：路线差压成两种界面语言） | 路线分歧 → 两种读表姿势 |
| 日常 | 维修队沿管道成线巡检；交易商在场边换额度；断电告示牌挂出后，有人认不出熟人——断电先写进事件，再断进记忆，正是 S2→S5 的可读后果。（锚：管道公司/维修队/交易商＋S2 断电断记忆＋`blackout` 事件） | 断电 → 认不出，而不是消失 |
| 规则姿态 | 替一班岗、修管线均由 `by:"player"` 记入事件；被帮者写 kept；不伪造户籍、不写玩家记忆【正典 D10】 | 替班被记住，不是被设定 |

### 4.2 服装四锚点【DESIGN；示例原型【INFERRED】】

1. **职能标识（守望）**：直立静止、肩线平，主体量上窄下宽；顶部一枚**竖向无字观察筒**作记忆钩；工具—表盘—台面垂足交一点。读表的人也可以取"记录"斜挎板，实际以户籍 `function` 为准。
2. **势力色位**：`rustEnamel #C65A2E` 只落在**老站侧关节 / 阀门挂牌**；新站侧用**绝缘白 + 电导黄（`hazardOchre #D8A93A`）**的干净界面，≤5% 且哑光；无字徽记＝**负荷表盘**，只一处；不得全身换色。
3. **宿主接口**：示例取**机源**——胸前无字刻线牌；维修队示例可取**自立**——自制挂件；实际值以户籍为准，**不新增第四宿主**。
4. **未了之物**：一块**空槽的替班牌**挂在腰侧，对应"缺一个能替班的人"；跨度载体形态以户籍为准，文案不代写、同区不重复。

### 4.3 表面处理【DESIGN】

氧化色块用亮档 `oxideTeal` 与中档 `rustEnamel`，老站侧硬边分区更大、新站侧界面更干净；掉漆边 0.03–0.08 m 只在阀门挂牌、表壳与关节摩擦位，老站多、新站少；接缝朝上面落 `sageWeeds` ≤2%；`signalCyan` ≤1% 只在 `meter-a` 表盘那一处标记，其余发光像素 = 0；航空灯是**暖白灯芯**，属于 beauty 光通道，**不进 albedo 的发光像素统计**；断电时航空灯 emissive 清零、窗玻璃保持炭青不发光。材质族 ⊆ 六族：掉漆搪瓷/氧化钢、铆接镀锌板、风化混凝土、厚帆布、铸树脂壳、深青阴影语言。

### 4.4 三件核心道具【INFERRED 清单来自改造件；落位【DESIGN】】

| 道具 | 谁用 / 怎么用 | 放哪里 / 坏了怎么修 |
|---|---|---|
| **阀门牌** | 值班的人拨一次挂牌表示一路通断；牌面只有无字几何分区与一处 rust 关节色位 | 挂在管道阀门上；磨损后换牌不换管，旧牌挂回值班墙 |
| **替班牌** | 来接的人把牌从空槽摘下、握在手里，表示这一班有人了；空槽朝向自己 | 停在值班表空槽；无人接时牌留在原位，画面只读空缺不写原因 |
| **暖灯芯罩** | 维修队托着一只小罩给烟囱顶航空灯换芯；暖白非冷蓝，罩面哑光 | 收在维修队临时棚；灯灭时只换芯，不把整座电站画成废墟 |

三件共同禁令：不得做成发光棒、赛博霓虹小件、可读告示牌；不得出现可读文字、品牌符号或任何原作道具造型。

### 4.5 场景三件套【DESIGN；结构来自 REGION-KEY-ART R04】

1. **地面接触线**：变压器场混凝土坪，0.15 m 路缘，围墙开口为 1.6×2.2 m 通行尺度；坪上**三只锈桶与一只空凳**，凳面无遮挡留白。
2. **中段功能槽**：赭砖机房卷帘门 + 横管；场围墙内**两座格构塔夹一台油浸变压器**，散热片全露，下垂暗缆为主结构线；**不加第二条强斜线**，唯一斜向提示是空凳靠背微歪。
3. **顶部记忆钩**：方砖烟囱顶一盏**暖白航空灯**（唯一发光体），占不透明像素 3–12%；烟囱带暗箍。剪影读法固定为「**塔—烟囱—塔**」。
- 256px 第一落点＝场坪空凳与 `meter-a`，不是烟囱灯；若读成"普通电站"而看不见空位即判负。
- `install` 槽 `meter-a` / `feed-a` / `feed-b` / `tap-b`：0.125 m 栅格 / 0.25 m 净空；断电＝航空灯 emissive 清零、窗玻璃不亮；私接＝`tap-b` 上多一支贴墙支线，同一剪影内。

### 4.6 阳光亮版配色【正典 v4 R04 基因 + 锁定 hex】

`animeCream #E8DCC4` + 高 ramp `dustConcrete #A7A196` 主导砖面补丁、绝缘子与凳面受光边（亮组 55–70%）；结构色亮档 `oxideTeal #4A7C82` 与 `sageWeeds #7E8B6A` 用于金属、屋瓦阴影与坪缝（约 20%）；点缀 `hazardOchre #D8A93A` ≤5% 只在哑光黄黑警示带、`rustEnamel #C65A2E` 高 ramp ≤5% 只在锈桶与烟囱砖边、`signalCyan #6FD3D6` ≤1% 只在 `meter-a` 表盘标记；暖白航空灯芯是唯一暖光焦点，不算点缀色统计；`charcoalOpenings #262A2C` 只做卷帘门内与窗槽小开口且 p10 ≥85/255。平均明度 155–190；高饱和 s>0.45 ≤18%；留白 ≥25%。

### 4.7 Seedream Pro prompt（英文，可直接粘贴）【DESIGN】

```text
bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language, stylized 3D sensibility
translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance,
lively but controlled district identity, soft dark-teal shadows never black, hopeful mood,
clear silhouette and readable object shapes, technology hidden in friendly public service
infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.

One self-contained culture-and-costume sheet for the energy faction of a wasteland
light-science-fiction world, on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees,
zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m,
96 px per world metre. Composition: one working resident in the foreground, one set of three
core handheld props beside the figure, one compact environment vignette behind
(a cracked transformer-yard concrete paving with a 0.15 m curb and a gated opening at
1.6 by 2.2 metres, three small rust drums and one empty wooden stool with a slightly tilted
back, a low ochre-brick machine hall with a roll-up shutter and a matte ochre-and-charcoal
warning band, two lattice towers flanking one oil-filled transformer with exposed cooling
fins and sagging dark cables, and a tall square brick chimney with dark bands carrying one
small warm-white aviation lamp; silhouette reads tower, chimney, tower, with one empty stool
in the foreground, never a person seated there).

Costume derived from four readable anchors: function = a watch-keeper standing still with
level shoulders, one vertical unlettered observation tube as the single top hook, and a
tool-to-meter-to-table contact point; faction colour slot = rustEnamel only on the old-station
side joint and valve tag, with the new-station side expressed by clean insulation white and
matte electric ochre, one load-meter dial emblem only, never a full-body colour change; host
interface = a plain machine-origin chest plate expressed by hole positions and incised lines,
no numbers; unfinished object = one empty-slot relief-shift tag hanging at the waist. The
silhouette reads as a vertical tube at top, a straight shoulder line with one meter slot at
mid-body, and a firm ground contact line.

Three props, all unlettered: a valve tag with geometric divisions and one rust joint, a
relief-shift tag held in one hand with an empty slot facing its owner, and a small warm-white
lamp-core hood with a matte surface. Every prop has a reachable handle, a manufacturing
minimum, and edge wear only at contact points; no glowing wand, no readable notice board.

Colour script: bright high-key dominance of animeCream #E8DCC4 and high-ramp dustConcrete
#A7A196 on brick patches, insulators and the stool lit edge; about 20% bright oxideTeal
#4A7C82 and sageWeeds #7E8B6A on metal, roof-shadow and yard joints; accents under 10% total,
hazardOchre #D8A93A only on the matte warning band, rustEnamel #C65A2E high ramp only on
drums and chimney brick edges, sageWeeds #7E8B6A under 2% in yard joints, one signalCyan
#6FD3D6 mark under 1% only on a small wall meter, matte not glowing; one small warm-white
lamp core as the single light focus, not counted as an accent colour; charcoalOpenings #262A2C
only in shutter interiors and window slots, p10 at or above 85 out of 255. Bright group
55-70 percent, mid 25-40 percent, deep group at most 8 percent, near-black 0-1 percent,
average luminance 155-190, high saturation at most 18 percent, at least 25 percent clean
resting area.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px
secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of
black outline, chipped enamel over oxidised steel, riveted galvanized sheet, weathered
concrete, heavy canvas, cast resin shell. Albedo / base-colour layer only: no baked light,
no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the
single warm-white lamp core, no window glow. No text, no letters, no glyphs, no numbers, no
symbols, no logo, no watermark, no neon, no candy colours, no pastel, no specific film or
game character, no Animal City Animation character or city or climate wall, no cute mascot proportions,
no Korean idol face, no blue glowing telecom tower, no cyan neon sign, no lit windows, no
holographic meter, no electric arc, no second aviation lamp, no twin equal chimneys, no
person seated on the stool, no frame, no border, transparent background with real alpha.
```

---

## 5. 交付前自检（三家共用）

- [ ] 身份卡逐字对齐区注、人口、`MAP` 组织名与权重；势力目标/冲突仍标【INFERRED】，未升格。
- [ ] 文化仪式与日常行为每一条都能指回一个【正典】锚（组织名 / 区注 / 事件钩子 / 行为规则）；指不到的已删。
- [ ] 服装四锚点齐全：职能标识、势力色位、宿主接口、未了之物；宿主只取三值；无头顶图标、无文字进 albedo。
- [ ] 三件核心道具逐件回答"谁用 / 怎么用 / 放哪里 / 坏了怎么修"；无装饰性摆件、无原作道具。
- [ ] 场景三件套三段可逐段指认；256px 第一落点唯一；唯一强斜线只有一条；门洞 1.6×2.2 m、格 0.25/0.125 m。
- [ ] 亮版配色达标：亮组 55–70%、暗组 ≤8%、近黑 0–1%、平均明度 155–190、高饱和 ≤18%、留白 ≥25%。
- [ ] 明度三档在灰度下分离；阴影是深青不是黑；无冷黑面板、无霓虹、无紫粉青铺满。
- [ ] prompt 内含 v4 必写段、固定机位句、albedo-only 句、无字句、无 IP 句；可直接粘贴，不依赖本件上下文。
- [ ] 未出现：可读文字 / 伪字形 / logo / 水印 / day685 / 人口 27 或 12361 / 第四宿主 / 60°机位 / 新增势力或区。
- [ ] 状态只写候选概念；本件不构成采用，不进正典，不改 `style.json` 与任何门禁。

## 6. 证据引用

必读三件（相对 `K:\Fluxgroup\FluxGroup\world\ugc\CONCEPT\`）：
1. `FACTION-VISUAL-SYSTEM-v1.md` — §0 标记法；§1.1 九区底表；§1.2 九势力×四阵营；§1.3 两公理→视觉硬约束；§2.1 目标/资源/冲突反推；§2.2 建筑语言/材料/强调色角色/标识物；§3 四阵营色脚本；§4.1–4.3 三家一页要点；§5 证据引用。
2. `COLOR-DIRECTION-v4-SUNNY-PIXAR.md` — §0–§2 阳光目标与明度指标；§3 亮色板与占比；§4 R01/R02/R04 明亮基因；§5 prompt 必写段；§6 硬禁。
3. `REALITY-ABOVE-REALITY-v1.md` — §1 可迁移层级；§2 现实锚与合法夸张；§3 四道闸；§4 老少皆宜与会心一笑；§5 Steam 差异化；§7 一票否决。

支撑件（同目录）：`RESIDENT-VISUAL-SYSTEM-v1.md` §0 宿主三值、§1 七面、§3 八剪影族、§4 职能标识、§5 势力强调色、§6 记忆跨度载体；`ANIMAL-CITY-ANIMATION-TRANSFORM-COSTUME-MAKEUP-PROPS-DESIGN-v1.md` §1.1 四锚点公式、§2 表面处理五层、§3 道具四原则与三家道具清单、§4 设计感五条、§5 prompt 模板；`REGION-KEY-ART-v1.md` R01/R02/R04 §2 主剪影三件套、§3 价值结构、§5 接口、§8 prompt；`CANON-AUDIT-v1.md` §2 T01–T09 负控清单；`INDEX.md` §4 边界。

上游正典（相对 `K:\Fluxgroup\FluxGroup\`）：`silicon-earth/modules/m-w1-regions/data/regions.json`、`silicon-earth/modules/m-p1-resident/src/census/assign_powers.py`、`silicon-earth/docs/CHARTER.md`、`silicon-earth/docs/DECISIONS.md`（D10 / D12 / D15 / D18 / D24 / D25）、`silicon-earth/docs/design/SILICON-WORLD-PLAY-v0.2.md`、`silicon-earth/world/ugc/style.json`、`silicon-earth/docs/design/BUILDINGS/POWER-STATION-CONCEPT-v1.md`。

> 本件所有【INFERRED】与【DESIGN】条目均不进入正典。若要升格，须逐条带上上述证据引用并获得明确裁决；【NEEDS CEO】项不得自行选边或补造。
