# 烂地文化·服化道·场景道具规格 v1（FACTION-BADLAND-CULTURE-KIT-v1）

> 性质：世界观/势力设定席交给美术、UGC、叙事的**接口设计件**；不是正典、不是新设定。
> 冲突时以 `CHARTER.md`、`DECISIONS.md`、`DESIGN/SILICON-WORLD-PLAY-v0.2.md`、`modules/m-p1-resident/src/census/assign_powers.py`，以及 `silicon-earth/world/ugc/CONCEPT/COLOR-DIRECTION-v4-SUNNY-WESTERN-3D-STUDIO.md`、`REALITY-ABOVE-REALITY-v1.md` 为准。
> 范围：只覆盖代码正身的**烂地三派**（裂谷派系 / 封锁区 / 边境帮派）及其 R07 / R08 / R09。不新增势力、不新增区、不改数值、不指定"别人没有的那件东西"究竟是什么。
> 已读并已执行：`FACTION-VISUAL-SYSTEM-v1.md`（九势力身份表、烂地禁令、反推标记）、`COLOR-DIRECTION-v4-SUNNY-PIXAR.md`（阳光亮版取代旧灰暗口径）、`REALITY-ABOVE-REALITY-v1.md`（现实锚与四道闸）。

---

## 0. 口径与共用底座

### 0.1 标记法（沿用 FACTION-VISUAL-SYSTEM-v1 §0；反推不得升格）

| 标记 | 含义 | 能否当正典引用 |
|---|---|---|
| 【正典】 | 指定六件的明文：区数据、`MAP`/`CAMP`、两公理、主轴、裁决 | 可以，但须带末尾证据引用 |
| 【INFERRED】（反推） | 从组织名＋区注＋九系统反推的仪式、行为、职能、道具用法 | **不可以**；待裁决才可升格 |
| 【DESIGN】 | 本件提出的色位映射、场景三件套摆法、prompt 组装 | **不可以**；只是美术提案 |
| 【NEEDS CEO】 | 仓库明文缺失，本件**明确不猜**的槽位 | 否；须由裁决填入 |

硬禁：
1. 不把【INFERRED】写成"设定如此"；没有独立烂地势力设定文档，仪式与目的至今是反推（FACTION-VISUAL-SYSTEM §0 禁令 1）。
2. 势力/区/阵营数量严格等于 9 / 9 / 4；`CAMP` 只有四档。
3. 冲突只占一成；主轴是**建、帮、传、修**，不是"打"（CHARTER L17）。烂地是压力阀，不是战场，也不是犯罪窝点（FACTION-VISUAL-SYSTEM §3）。
4. 不做阴暗近黑、冷黑科技面板、霓虹赛博；v4 已作废"灰炭主导 / sootCharcoal 70% / 近黑 12%"等旧口径。凡旧规格里 R07–R09 的暗色脚本，本件一律按 v4 改亮。
5. 不照搬任何现成 IP 的角色、区名、气候墙、口号、配色、服装、道具与标志性物件；prompt 里出现"Western 3D Animation Studio-like"只取 v4 §5 的形状语言与亲和力口径，不取任何具体角色。
6. 玩家是外来者：接口只走 `by:"player"`，功劳写进被帮者的 kept「有个外来的人帮过我。」，不写玩家记忆、不伪造户籍。
7. 零可读文字、零伪字形、零 logo、零水印；一切归属、版本、记忆状态用形状、缺口、材质与色位表达。

### 0.2 三派底层事实【正典】

| 派系 | 阵营 | 区 / 人口 / kind | 组织与权重（`MAP` 原文） | 区注（原文，逐字） |
|---|---|---|---|---|
| 裂谷派系 | 烂地 | R07 裂谷 / 99 / badland | 第三条街的人30 / 两边都给钱的中间人20 / 中立电台15 / 修路的20 | 两边都说是自己的，两边都不修路。 |
| 封锁区 | 烂地 | R08 封锁区 / 117 / badland（另 R09 走私线5） | 自造厂40 / 黑市30 / 流亡政府20 / 藏东西的10 / 走私线5 | 什么都自己攒，最近攒出了一样别人没有的东西。 |
| 边境帮派 | 烂地 | R09 边境 / 148 / badland | 管活的35 / 管死的25 / 管记忆的20 | 排队的人越来越长，管事的只有三个人。 |

两条公理对烂地的硬约束【正典 → DESIGN】：硅基生命由人类的使用沉淀而成 → 路、院、闸必须显示"被用过、被改过、还没修完"；死亡是记忆断裂不是消失 → 封条、名牌、号牌、空窗口必须能被抹掉、能被重新挂上，画面要能读出"记不住"的状态。

### 0.3 共用阳光亮版色脚本【正典：v4】

- 平均明度 155–190 / 255；亮组（175–225）55–70%；中组（110–175）25–40%；暗组（60–110）≤8%；近黑（<40）0–1%，只作极小开口深芯，且 `p10 ≥ 85/255`。
- 主族：`animeCream #E8DCC4` + `dustConcrete #A7A196` 高 ramp，用于墙、路板、台基、帆布；保留留白 ≥25%。
- 结构：`oxideTeal #4A7C82` 明亮档、`sageWeeds #7E8B6A`、`rustEnamel #C65A2E` 中档。
- 点缀：`signalCyan #6FD3D6` ≤1% **仅 EMISSIVE**；`hazardOchre #D8A93A` ≤5% 警示；rust 高 ramp ≤5% 只在关节/掉漆。
- 深部：`charcoalOpenings #262A2C` **只做小开口**，不得大面积铺底；阴影是浅暖灰/浅青，不是黑。
- 高饱和 s>0.45 ≤18%，只落在交互、警示、织物与主色小面积；色角色 48–64，单件 16–96；albedo 不带光，光/AO 走独立通道。

### 0.4 服化道共用公式【INFERRED；来自 ANIMAL-CITY-ANIMATION-TRANSFORM-COSTUME-MAKEUP-PROPS-DESIGN-v1 §1–§3】

- **服装四锚点**＝职能标识（八职能之一的无字几何位）＋势力色位（只在肩侧/腕带/腰扣/背挂点出现一小块）＋宿主接口（按三值披露，不新增枚举）＋未了之物（一个与 `unfinished` 对应的小件）。
- 宿主只有 **自立 / 机源 / 人源** 三值（RESIDENT-VISUAL-SYSTEM §0.1）；烂地常见自立拼装搭扣与机源外露接口；三派里具体人源归属【NEEDS CEO】，本件不分配、不画居民徽记。
- 表面处理＝氧化色块（大色距硬边，不做空气刷渐变）＋掉漆边（0.03–0.08 m，只在关节/挂点/摩擦位）＋积尘草屑（只落接缝与朝上面，`sageWeeds` ≤2%）＋EMISSIVE 提示（cyan ≤1%）＋补丁/封条（无字几何分割）。
- 道具四问：谁用 / 怎么用 / 放哪里 / 坏了怎么修。每件须有多尺度可达把手、制造下限、边磨、无字可追溯；禁止纯装饰挂件、发光棒、霓虹小件。
- 以下八职能与烂地组织对应【INFERRED】：修路的＝建设；中立电台＝译言；第三条街的人＝航道；中间人＝保管；自造厂＝建设；藏东西的＝保管；黑市＝译言；流亡政府＝记录；管活的＝守望；管死的＝保管；管记忆的＝记录。

### 0.5 三派色脚本映射【DESIGN；v4 覆盖旧 v2】

| 派系 | 旧口径（作废部分） | v4 亮版保留的**角色规则** | 落地色 |
|---|---|---|---|
| 裂谷 | 旧"70% ashConcrete+sootCharcoal+slateTeal"作废 | 争议双方色各半；电台保持中性灰 | 双方＝`oxideTeal` 与 `sageWeeds` 各半；电台＝`dustConcrete` 高 ramp 中性哑光；桥锚 slot 唯一 cyan ≤1% |
| 封锁 | 旧"sootCharcoal 70% / 近黑 12%"作废，**"暗底"不再执行** | 单一自制识别色、不用外部阵营色 | 底＝`dustConcrete` 高 ramp + `animeCream`；唯一自制识别色＝`hazardOchre` ≤5%；结构 `oxideTeal` + `rustEnamel` |
| 边境 | 旧"70% ashConcrete+sootCharcoal+slateTeal"作废 | 生/终/忆三色**只标窗口，不标人** | 三窗＝`sageWeeds` / `dustConcrete` 高 ramp / `oxideTeal`（对应生/终/忆的牌边）；`hazardOchre` 队列 ≤5%；记忆闸 slot cyan ≤1% |

> FACTION-VISUAL-SYSTEM §2.2 的封锁区"暗底＋单一自制识别色"是【DESIGN】且与 v4 硬禁冲突：保留"单一自制识别色、不用外部色"的识别逻辑，删除"暗底"，改为浅混凝土＋奶油高 ramp。

### 0.6 交付前共用判据

一张图必须能回答：谁在这里、靠什么活、谁维护、谁欠谁、哪件事还没做完（WORLD-UNDERSTANDING §9）。256 px 下三段剪影（地面接触线 / 中段功能槽 / 顶部记忆钩）与一个功能接口分别可指认；黑剪影、灰度三档、零伪文字、EMISSIVE ≤1%、无光 albedo、`p10 ≥ 85/255` 全部通过才算候选。prompt 结果本身不构成可交付证明；参数与 history receipt 未标定前，以下 prompt 均为【DESIGN；待验组装稿】，不得冒充已验证配方。

---

## 1. 裂谷派系 · 烂地 · R07 裂谷

### 1.1 身份卡【正典】

阵营烂地；R07（99）；组织＝第三条街的人 / 两边都给钱的中间人 / 中立电台 / 修路的；区注「两边都说是自己的，两边都不修路。」；职能概括【INFERRED】＝中立传闻、套利、修路。九系统映射【DESIGN】＝S1 距离=代价 / S8 中立传闻 / S3 修路 / S7 灰区站队。主轴落点【INFERRED】＝**修 + 传**。

### 1.2 文化仪式与日常行为【INFERRED；反推依据逐条可核对】

| 仪式 / 行为 | 反推内容 | 反推依据（明文） |
|---|---|---|
| 双署名挂牌 | 一块路牌由**两侧不同材料**的两半并挂，牌面无字，只靠材质与榫缺表示"两边都签过"。任一半被摘下，路回到"未归属"而不是"归另一方" | 区注「两边都说是自己的」＋标识物「双署名路牌」 |
| 三版同播 | 中立电台把同一件事分成**目击 / 转述 / 档案**三版，以三片不同厚度的无字频率片挂在同一根横杆上；不裁决哪版为真，只保证三版都在 | S8 三版传闻＋组织「中立电台」＋强调色"电台保持中性灰" |
| 只补脚下 | 修路的人只补自己这一侧的板，**不跨过争议线**；路断在争议线前是"还没修完"的状态，不是废墟 | 区注「两边都不修路」＋玩家接口「修了才会变」＋主轴"修" |
| 走过去才见人 | 距离就是代价；人只在步行可达的街屋与天线棚旁碰得到 | 玩家接口「走过去才能碰到人」＋S1 |
| 收两份只传话 | 中间人从两边各拿一份，只做传递与见证，不做归属裁决 | 组织「两边都给钱的中间人20」＋S7 灰区站队 |

禁止：把中间人画成黑帮、把电台画成宣传塔、把断桥画成战场工事、给任何牌子加字或旗。

### 1.3 服装四锚点【INFERRED】

| 锚点 | 裂谷落法 |
|---|---|
| 职能标识 | 修路的＝建设（胸前无字路板榫形位）；电台＝译言（腕部三片厚薄不同的无字片）；第三条街的人＝航道（肩侧可折路向标）；中间人＝保管（腰间双夹层无字信封扣） |
| 势力色位 | 拼装外披**左右两侧不同材质**，领口一枚无字双署标记；小块 `oxideTeal` 或 `sageWeeds` 只占单侧一处，不全身换色；中间人不站队、不用阵营色 |
| 宿主接口 | 三值披露，不新增：自立＝拼装搭扣与旧枕木扣；机源＝外露接口与散热片；人源归属【NEEDS CEO】，本件不分配 |
| 未了之物 | 一块没装上的路板标片 / 可折叠电台片 / 缺一格的三版频率片，三选一，每人只带一件 |

### 1.4 表面处理【INFERRED】

- 氧化：`oxideTeal` / `sageWeeds` 大色距硬边块，像被设计过的花纹；两侧色块面积各半，不做渐变过渡。
- 掉漆：0.03–0.08 m 次笔触只在拼缝、桥锚、腕扣等摩擦位；铁皮与枕木接缝保留硬边。
- 积尘：只落朝上面与接缝，`sageWeeds` ≤2%；电台杆保持 `dustConcrete` 高 ramp 中性哑光，**不发光、不做信号灯**。
- EMISSIVE：`signalCyan` ≤1%，只落在桥锚安装槽；其余像素发光数为 0。
- 补丁/封条：无字几何分割，补片与原件同框；断口深部只用 `charcoalOpenings` 极小开口，`p10 ≥ 85/255`。

### 1.5 三件核心道具【INFERRED；道具名沿用服化道 kit §3.2 清单】

1. **桥锚扣**：修路的人用；卡进 0.125 m 栅格的桥锚槽，扣住临时窄桥；平时挂在腰侧挂点；坏了换一枚同规格扣，不换桥面。无字，只有榫口与一处 cyan 槽。
2. **电台频率片**：电台的人用；三片厚薄不同，播报时挂上横杆、播完取下叠收；放在天线棚的挂板上；边缘磨圆即可继续用。无字，不用发光。
3. **修路标**：第三条街的人用；插在补好的路板尽头表示"这一段补过了"；插在路边浅色混凝土缝里；弯了掰直或换一根旧枕木桩。无字，只留一个缺口表示方向。

禁止：写字、写频率数字、信号灯、天线发光、武器化、品牌符号。

### 1.6 一个场景三件套【DESIGN；v4 亮版；基于 FACTION-VISUAL-SYSTEM §4.7 建筑语言】

1. **地面接触线**：一段 `dustConcrete` 高 ramp 浅色路板在争议线前断开，0.15 m 路缘切进空处；近侧立一个 1.6×2.2 m 无字标记门框；地面大面积留白 ≥25%，断口下方只用小面积 `charcoalOpenings` 浅青深芯，不是黑坑。
2. **中段功能槽**：窄钢 plank 桥轻微上仰跨过断口——全件**唯一强斜线**，长度超过路板宽度一半；桥旁并挂两块不同材料的无字双署名路牌；桥面一处未完工路面标记；只有桥锚槽有 cyan ≤1%。
3. **顶部记忆钩**：电台天线棚细杆，顶上一根无字横杆，横杆挂三片厚薄不同的频率片；占不透明像素 3–12%；中性哑光、不发光。

画面判据：谁宣称拥有这条路、谁在收两份钱、路断在哪一步；256 px 第一落点是窄桥远端，不是电台杆。

### 1.7 阳光亮版配色【DESIGN；v4 R07 基因】

`light concrete + cream` 主导（`animeCream #E8DCC4` + `dustConcrete #A7A196` 高 ramp，亮组 ≥55%）；结构 `oxideTeal #4A7C82` 与 `sageWeeds #7E8B6A` 各半表示争议双方；电台中性灰由 `dustConcrete` 高 ramp 承担；`rustEnamel #C65A2E` ≤5% 只在桥锚掉漆；`hazardOchre #D8A93A` ≤5% 只在断口警示角；`signalCyan #6FD3D6` ≤1% 只在桥锚槽 EMISSIVE；留白 ≥25%，近黑 ≈0，暗组 ≤8%。

### 1.8 Seedream Pro prompt（英文，可直接粘贴）【DESIGN；待验】

**A. 服化道 sheet（一名居民 + 三件道具）**

```text
Bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language but no existing IP, stylized 3D sensibility translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance, lively but controlled badland identity, soft dark-teal shadows never black, hopeful mood, clear silhouette and readable object shapes, technology hidden in friendly public service infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.

ROLE/PURPOSE: production 2D costume-and-prop sheet for a fixed-orthographic wasteland light-science-fiction world; one working resident of the Rift faction and exactly three handheld props, not a building, no scene behind the subject.
SUBJECT: one road-repair resident from a contested badland road. Costume derived from four visible anchors: function = construction, shown by one unlettered road-slab tenon mark on the chest; faction colour slot = a patched outer cloak with two different materials on left and right, one small oxide-teal tab on one side only, one unlettered double-signature tab at the collar, the middleman counterpart carries no faction colour at all; host interface = self-reliant assembly buckles and reclaimed sleeper-wood fasteners, no invented identity badge; unfinished object = one not-yet-installed road marker plate. Three props only, each with a reachable multi-scale handle, manufacturing minimum and edge wear: a bridge anchor clasp with one tiny cyan slot, three unlettered radio frequency tabs of different thickness, and a road repair marker peg with one notch. Each prop reads as used, repairable and wordless.
VIEW: fixed orthographic top-down three-quarter, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13; square 1:1.
SURFACE: designed hard-edged oxidation blocks in oxide teal and sage green, equal area on the two cloak halves, no airbrush gradient; 0.03-0.08 m chipped edges only at joints, clasps and friction points; sage dust only in upward joints under 2 percent; signal cyan under 1 percent only in the single bridge-anchor slot, all other emissive pixels zero; patches and original panels share one frame; deepest openings are small charcoal-teal cores with p10 at least 85 of 255, never black.
COLOUR: average luminance 155-190 of 255, bright group 55-70 percent, mid 25-40 percent, dark at most 8 percent, near-black 0-1 percent; cream #E8DCC4 and light concrete #A7A196 high ramp dominate, oxide teal #4A7C82 and sage #7E8B6A as structure, rust #C65A2E under 5 percent on chipped joints, ochre #D8A93A under 5 percent on warning corners only, cyan #6FD3D6 under 1 percent emissive only; at least 25 percent clean resting area; three value bands readable in grayscale; at 256 px the function tool, the double-signature tab and the unfinished plate stay separately nameable.
OUTPUT: albedo base-colour layer only, no baked light, no ambient occlusion, no contact shadow, no key light, no glow, transparent background with real alpha, real material behaviour on galvanised sheet, reclaimed wood, chipped enamel, heavy canvas and cast resin, not plastic.
EXCLUDE: text, letters, glyphs, numbers, serial marks, radio frequency numbers, logo, watermark, signature, flag, faction lettering, glowing antenna, signal lamp, weapon, crime den, battlefield, military insignia, Animal City Animation characters or props, animal ears, celebrity face, neon, candy colours, near-black mass, duplicate props, second character, perspective convergence, frame, border, background scenery.
```

**B. 场景三件套（R07 vignette）**

```text
Bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language but no existing IP, stylized 3D sensibility translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance, lively but controlled badland identity, soft dark-teal shadows never black, hopeful mood, clear silhouette and readable object shapes, technology hidden in friendly public service infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.

One self-contained environment vignette on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre. Square 1:1, 1152x1152.
Subject: a road ending at a contested line in a sunny wasteland light-science-fiction world. A light concrete slab ends with a 0.15 m curb in front of open air; the small void below is charcoal-teal, never black. A 1.6 by 2.2 metre unlettered marker gate stands on the near side and most of the ground is empty clean resting space. A narrow steel plank bridge crosses the gap at a slight upward angle, the only strong diagonal in the image and longer than half the slab width; beside it two unlettered signboards of different materials hang together on one post, and one unfinished road marking sits on the deck. A slender radio mast in a small canvas shelter carries one unlettered crossbar with three tabs of different thickness, matte and not glowing. The silhouette reads as broken light slab, narrow angled bridge, neutral radio crossbar.
Colour: cream #E8DCC4 and light concrete #A7A196 high ramp dominate at least 55 percent bright; oxide teal #4A7C82 and sage #7E8B6A split the two claimant sides; rust #C65A2E under 5 percent on bridge anchors and chipped edges; ochre #D8A93A under 5 percent on the broken-edge warning corner; one signal cyan #6FD3D6 mark under 1 percent on the single bridge-anchor slot, matte not glowing; small charcoal-teal openings only, p10 at least 85 of 255; dark group at most 8 percent, near-black 0-1 percent; saturation s at most 0.22 outside accents; at least 25 percent clean empty space.
Hand-painted hard-edged material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps, soft teal shadows instead of black outline, three value bands readable in grayscale, weathered concrete, riveted galvanised sheet, chipped enamel, heavy canvas, reclaimed sleeper wood.
Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow, no signal lamp. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no flag, no neon, no candy colours, no pastel, no canyon landscape, no battlefield, no armed figures, no queue of people, no second bridge, no second crossbar, no Animal City Animation characters or districts.
```

---

## 2. 封锁区 · 烂地 · R08 封锁区

### 2.1 身份卡【正典】

阵营烂地；R08（117），另 R09 走私线5；组织＝自造厂 / 黑市 / 流亡政府 / 藏东西的 / 走私线；区注「什么都自己攒，最近攒出了一样别人没有的东西。」；职能概括【INFERRED】＝自造、黑市、独有技术或物件。九系统映射【DESIGN】＝S6 独有物件/价格 / S3 自造 / S8 黑市消息 / S9 攒出之物成大事。主轴落点【INFERRED】＝**建 + 帮**。

**【NEEDS CEO】**"别人没有的那件东西"是什么，仓库无正典：本件只做封存容器、承托架与工艺痕迹，不指定内容、不命名、不展示、不发光。

### 2.2 文化仪式与日常行为【INFERRED；反推依据逐条可核对】

| 仪式 / 行为 | 反推内容 | 反推依据（明文） |
|---|---|---|
| 试装礼 | 不匹配旧件在承托架上试装；合适就留一块无字补丁，不合适换一块再试。同一件被反复改，是"攒"的可见证据 | 组织「自造厂40」＋公理"被使用沉淀"＋主轴"建" |
| 封存礼 | 攒出的东西不展示内容，只用钝角封边与一块无字珐琅补片表达"封住、还在"；谁封的用一枚自制压痕表示 | 组织「藏东西的10」＋区注＋标识物「封存箱」 |
| 暗记交接 | 黑市在台面用无字几何暗扣交换消息与物件，不挂招牌、不写字、不点灯；按以物易物与消息交换的公共服务表达，不画成窝点 | 组织「黑市30 / 走私线5」＋标识物「黑市暗记」 |
| 流亡留印 | 离开原籍的人在这里留一枚无字压痕，表示"不在原来名册上，但这里还记得你" | 组织「流亡政府20」＋标识物「流亡印章」＋公理"记忆断裂不是消失" |
| 试用回馈 | 作品走 Work → Placement → Adoption；作者只提参数，世界算后果并决定采用范围；评审通过不等于采用 | DECISIONS D15（FACTION-VISUAL §0 硬禁 6 同源） |

禁止：展示容器内容、给容器写字或编号、画霓虹黑市招牌、画地下堡垒、画犯罪交易场面、把自造厂画成兵工厂。

### 2.3 服装四锚点【INFERRED】

| 锚点 | 封锁区落法 |
|---|---|
| 职能标识 | 自造厂＝建设（胸前无字拼件接口位）；藏东西的＝保管（腰侧封边扣）；黑市＝译言（袖口暗扣夹层）；流亡政府＝记录（背挂点无字压痕板） |
| 势力色位 | **单一自制识别色**：`hazardOchre #D8A93A` 只在腕带或腰扣一处小面积；不用任何外部阵营色、不做全身第二色系；"暗底"按 v4 作废，改浅色帆布与浅混凝土高 ramp |
| 宿主接口 | 三值披露，不新增：自立＝自制拼装搭扣；机源＝外露接口与散热片；人源归属【NEEDS CEO】 |
| 未了之物 | 一枚没焊上的拼件 / 缺一角的封存扣 / 一张未压痕的无字牌，三选一，每人只带一件 |

### 2.4 表面处理【INFERRED】

- 氧化：`oxideTeal` 结构块＋`rustEnamel` 中档焊口，硬边分区；拼件之间**不做渐变**，每块保留自己的旧色。
- 掉漆：0.03–0.08 m 只在焊口、门轴、关节与承托架摩擦位；不做随机撒点。
- 积尘：只落浅色坪面接缝与朝上面，`sageWeeds` ≤2%；棚内保持干净可读。
- EMISSIVE：`signalCyan` ≤1% 只在承托架安装槽；封住容器**不发光、不露内容、不投影**。
- 补丁/封条：无字珐琅补片与原件同框；压痕与封边用几何缺口表达，不用可读文字。

### 2.5 三件核心道具【INFERRED；道具名沿用服化道 kit §3.2 清单】

1. **自制焊件**：自造厂的人用；在承托架上把两块不匹配旧件接起来；挂在工坊挂钩上；焊口开裂就补一块补丁而不是换整件。无字，只有焊瘤与一处 ochre 识别点。
2. **封存箱**：藏东西的用；钝角封边＋一块无字珐琅补片，放在内院承托架上；封边松了重新压一道痕。内容【NEEDS CEO】，画面永不展示。
3. **黑市暗扣**：黑市与走私线用；在台面上以无字几何缺口对接表示消息已收到；平时收在袖口夹层；磨圆继续用。不发光、不写字。

禁止：开箱、露出神器、发光容器、全息投影、价签文字、霓虹招牌、枪械与囚笼。

### 2.6 一个场景三件套【DESIGN；v4 亮版；基于 FACTION-VISUAL-SYSTEM §4.8 建筑语言】

1. **地面接触线**：压实浅色废料坪，0.25 m 堆叠痕迹、0.15 m 路缘；工坊 1.6×2.2 m 开口；坪面留白 ≥25%，不堆满小零件，不铺暗底。
2. **中段功能槽**：由不匹配旧件拼成的自造门架，一条斜撑插入低承托架——全件**唯一强斜线**，长度超过容器宽度一半；承托架是安装/取放工位，只有此处有 cyan ≤1%。
3. **顶部记忆钩**：一只略超尺寸的封住容器，钝角封边＋一块无字珐琅补片，占不透明像素 3–12%，只在上半部；不发光、不露内容。

画面判据：谁在攒、攒出的东西藏在哪、哪道门不让谁进；256 px 第一落点是承托架，不是容器本体。

### 2.7 阳光亮版配色【DESIGN；v4 R08 基因】

`pale concrete + cream` 主导（`dustConcrete #A7A196` 高 ramp + `animeCream #E8DCC4`，亮组 ≥55%）；结构 `oxideTeal #4A7C82` + `rustEnamel #C65A2E` 中档；**唯一自制识别色** `hazardOchre #D8A93A` ≤5% 只在自造标记与承托架警示角；`signalCyan #6FD3D6` ≤1% 只在承托架槽 EMISSIVE；`charcoalOpenings #262A2C` 只作门架内极小开口，`p10 ≥ 85/255`；留白 ≥25%，暗组 ≤8%，近黑 ≈0。**旧"暗底 / 近黑 12%"口径作废。**

### 2.8 Seedream Pro prompt（英文，可直接粘贴）【DESIGN；待验】

**A. 服化道 sheet（一名居民 + 三件道具）**

```text
Bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language but no existing IP, stylized 3D sensibility translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance, lively but controlled badland identity, soft dark-teal shadows never black, hopeful mood, clear silhouette and readable object shapes, technology hidden in friendly public service infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.

ROLE/PURPOSE: production 2D costume-and-prop sheet for a fixed-orthographic wasteland light-science-fiction world; one working resident of the Lockdown Zone and exactly three handheld props, not a building, no scene behind the subject.
SUBJECT: one self-made workshop resident from a bright sunny badland yard. Costume derived from four visible anchors: function = construction, shown by one unlettered mismatched-part socket on the chest; faction colour slot = one single self-made ochre tab on the wrist or waist only, no external faction colour anywhere, light canvas and pale concrete high ramp instead of a dark base; host interface = self-reliant handmade buckles or exposed machine-source connectors, no invented identity badge; unfinished object = one unwelded small part, one chipped sealing clasp or one unstamped blank tab. Three props only, each with a reachable multi-scale handle, manufacturing minimum and edge wear: a handmade welded patch with visible weld beads and one ochre mark, a sealed container with blunt sealed edges and one unlettered enamel patch, and a black-market token with a geometric notch, wordless and matte. Never show the contents of the sealed container.
VIEW: fixed orthographic top-down three-quarter, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13; square 1:1.
SURFACE: hard-edged oxide-teal structure and rust-enamel weld zones, no gradient between mismatched parts; 0.03-0.08 m chipped edges only at welds, hinges and friction points; sage dust only in upward joints under 2 percent; signal cyan under 1 percent only in the single cradle slot, all other emissive pixels zero; unlettered enamel patches and original panels share one frame; small charcoal-teal core openings only, p10 at least 85 of 255, never black.
COLOUR: average luminance 155-190 of 255, bright group 55-70 percent, mid 25-40 percent, dark at most 8 percent, near-black 0-1 percent; pale concrete #A7A196 high ramp and cream #E8DCC4 dominate, oxide teal #4A7C82 and rust #C65A2E as structure, ochre #D8A93A under 5 percent as the single self-made identification colour, cyan #6FD3D6 under 1 percent emissive only; at least 25 percent clean resting area; three value bands readable in grayscale; at 256 px the socket, the ochre slot and the unfinished part stay separately nameable.
OUTPUT: albedo base-colour layer only, no baked light, no ambient occlusion, no contact shadow, no key light, no glow, transparent background with real alpha, believable chipped enamel, oxidised steel, riveted sheet, heavy canvas and cast resin, not plastic.
EXCLUDE: text, letters, glyphs, numbers, serial marks, logo, watermark, signature, glowing artifact, open container, revealed contents, hologram, neon black-market sign, written price tag, weapon, bunker, crime den, military factory, Animal City Animation characters or props, animal ears, celebrity face, neon, candy colours, near-black mass, duplicate props, second character, perspective convergence, frame, border, background scenery.
```

**B. 场景三件套（R08 vignette）**

```text
Bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language but no existing IP, stylized 3D sensibility translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance, lively but controlled badland identity, soft dark-teal shadows never black, hopeful mood, clear silhouette and readable object shapes, technology hidden in friendly public service infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.

One self-contained environment vignette on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre. Square 1:1, 1152x1152.
Subject: a self-built workshop sealing yard in a sunny wasteland light-science-fiction world. A compacted pale concrete yard with visible 0.25 m stacking marks, a 0.15 m curb and a 1.6 by 2.2 metre workshop opening; most of the yard is empty clean resting space, not a scrap pile. A gantry assembled from mismatched old parts carries one single diagonal brace into a low cradle, the only strong diagonal in the image and longer than the container width. On the cradle sits one slightly oversized sealed container with blunt sealed edges and one unlettered enamel patch, no writing, no glow, no visible contents. A clean light canvas shelter covers the rear of the yard. The silhouette reads as pale scrap yard, mismatched diagonal gantry, sealed wordless container.
Colour: pale concrete #A7A196 high ramp and cream #E8DCC4 dominate at least 55 percent bright; oxide teal #4A7C82 and rust #C65A2E as structure; ochre #D8A93A under 5 percent only on self-made marks and cradle warning corners; one signal cyan #6FD3D6 mark under 1 percent on the single cradle slot, matte not glowing; small charcoal-teal openings inside the gantry only, p10 at least 85 of 255; dark group at most 8 percent, near-black 0-1 percent; saturation s at most 0.22 outside accents; at least 25 percent clean empty space.
Hand-painted hard-edged material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps, soft teal shadows instead of black outline, three value bands readable in grayscale, no gradient between mismatched parts, chipped enamel over oxidised steel, riveted galvanised sheet, weathered concrete, heavy canvas, cast resin shell.
Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no serial number, no logo, no watermark, no open container, no visible contents, no glowing crate, no hologram, no neon sign, no underground bunker, no battlefield, no armed figures, no Animal City Animation characters or districts.
```

---

## 3. 边境帮派 · 烂地 · R09 边境

### 3.1 身份卡【正典】

阵营烂地；R09（148）；组织＝管活的 / 管死的 / 管记忆的；区注「排队的人越来越长，管事的只有三个人。」；职能概括【INFERRED】＝生死与记忆的三重管束。九系统映射【DESIGN】＝S1 排队距离 / S5 管记忆 / S2 管活与死 / S8 口岸消息。主轴落点【INFERRED】＝**帮 + 传**。

**【NEEDS CEO】**三名管事者的具体身份与关口判定规则无正典：本件不画人、不写判定规则、不画武装执法人员。

### 3.2 文化仪式与日常行为【INFERRED；反推依据逐条可核对】

| 仪式 / 行为 | 反推内容 | 反推依据（明文） |
|---|---|---|
| 三窗分流 | 活 / 终 / 忆三个窗口各管一件事；三色只标窗口边框，不标人的身份；没人的窗口**仍开着**，表示"还缺一个人"而不是关闭 | 组织三名管事者＋强调色"三色只标窗口不标人"＋FACTION-VISUAL §4.9 缺口式治理 |
| 号牌等待 | 排队领无字号牌，队伍越来越长；三个人轮流在值班棚里值守，队列长度本身就是信息 | 区注＋标识物「排队号牌」＋S1 |
| 记忆补段 | 记忆窗口不删除人，只把"别人记得的版本"补一段、换一版；见到的是记录版本而不是本人 | 公理"死亡是记忆断裂不是消失"＋S5 kept→faded→unrecognized＋玩家接口 |
| 换身份过闸 | 外来者付出时间排队、换一个身份代活一天；功劳记在居民头上，不写玩家记忆 | 玩家接口＋DECISIONS D10 |
| 队尾传话 | 队尾的帆布棚交换口岸消息，走私线在队列外围活动；按传闻与等待的日常表达，不画成犯罪交易 | 组织「走私线5」（R09）＋S8 口岸消息＋烂地禁令 |

禁止：把关口画成军事检查站、囚笼或战场；画武装警卫与人群；给窗口写"生/死/记忆"字样；把三个人画成执法英雄或反派。

### 3.3 服装四锚点【INFERRED】

| 锚点 | 边境落法 |
|---|---|
| 职能标识 | 管活的＝守望（肩侧无字值守几何位）；管死的＝保管（腰侧终版台账扣）；管记忆的＝记录（胸前可换页无字板）；队尾传话者＝译言（袖口消息夹层） |
| 势力色位 | 三色只落在**窗口对应的袖口/挂牌边**一小块：`sageWeeds`＝生、`dustConcrete` 高 ramp＝终、`oxideTeal`＝忆；只标职能窗口，不标人、不全身换色 |
| 宿主接口 | 三值披露，不新增：自立＝拼装搭扣；机源＝外露接口与散热片；人源归属【NEEDS CEO】 |
| 未了之物 | 缺一格的号牌夹 / 空白无字口岸压痕板 / 一页没归档的无字台账片，三选一，每人只带一件 |

### 3.4 表面处理【INFERRED】

- 氧化：`oxideTeal` 锚框与 `sageWeeds` 牌边，硬边分区；三窗色位只在牌边与闸框，不在人身上。
- 掉漆：0.03–0.08 m 只在闸轴、绳栏桩与号牌挂点；台账与压痕板保持整齐可读的干净面。
- 积尘：只落排队坡道接缝与朝上面，`sageWeeds` ≤2%。
- EMISSIVE：`signalCyan` ≤1% 只在记忆闸安装槽；其余窗口不发光、不点灯。
- 补丁/封条：无字压痕与缺口表达"已记 / 待记 / 版本已换"；深部只用 `charcoalOpenings` 小开口，`p10 ≥ 85/255`。

### 3.5 三件核心道具【INFERRED；道具名沿用服化道 kit §3.2 清单】

1. **通行牌**：管活的用；把无字缺口牌翻到"可过/待记"两种朝向；放在窗口台面卡槽；磨圆边仍可用，不写字。
2. **记忆闸片**：管记忆的用；把一页无字版本片插进闸框槽表示"这一版被记住"；收在胸前可换页板里；版本旧了换片不换框。
3. **队号扣**：值守者用；把队号几何扣扣在绳栏上表示排到哪一位；挂在值班棚挂钩；掉了补扣，不重新编号。

禁止：可读号数、护照印章文字、发光闸机、霓虹口岸、武器、警徽、人群。

### 3.6 一个场景三件套【DESIGN；v4 亮版；基于 FACTION-VISUAL-SYSTEM §4.9 建筑语言】

1. **地面接触线**：一条浅色混凝土排队坡道，0.15 m 路缘与绳栏；坡道尽头三座闸共用一道 1.6×2.2 m 通行尺度；坡道上只有无字随身物件与号牌扣，不画人；留白 ≥25%。
2. **中段功能槽**：三座相邻镀锌闸框高低不等；"忆"那闸**向前倾**——全件唯一强斜线，长度超过闸框宽度一半；另两闸直立，其中一扇无人值守却仍开着。
3. **顶部记忆钩**：高杆挂三片高低不同的无字标牌，牌边分别带生/终/忆三色小块；占不透明像素 3–12%；哑光不发光。

画面判据：谁在排队、三个人分别管什么、哪个窗口没人但还开着；256 px 第一落点是前倾的"忆"闸，且能数出"三"。

### 3.7 阳光亮版配色【DESIGN；v4 R09 基因】

`light concrete + cream` 主导（`dustConcrete #A7A196` 高 ramp + `animeCream #E8DCC4`，亮组 ≥55%）；`oxideTeal #4A7C82` 闸框与杆；三窗牌边＝`sageWeeds` / `dustConcrete` 高 ramp / `oxideTeal`；`hazardOchre #D8A93A` ≤5% 只在队列分道警示；`signalCyan #6FD3D6` ≤1% 只在记忆闸槽 EMISSIVE；`charcoalOpenings #262A2C` 只作闸内小开口，`p10 ≥ 85/255`；留白 ≥25%，暗组 ≤8%，近黑 ≈0。

### 3.8 Seedream Pro prompt（英文，可直接粘贴）【DESIGN；待验】

**A. 服化道 sheet（一名值守者 + 三件道具）**

```text
Bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language but no existing IP, stylized 3D sensibility translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance, lively but controlled badland identity, soft dark-teal shadows never black, hopeful mood, clear silhouette and readable object shapes, technology hidden in friendly public service infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.

ROLE/PURPOSE: production 2D costume-and-prop sheet for a fixed-orthographic wasteland light-science-fiction world; one duty resident of the Border gang and exactly three handheld props, not a building, no scene behind the subject.
SUBJECT: one overworked checkpoint keeper at a three-window border yard. Costume derived from four visible anchors: function = record keeping, shown by one unlettered replaceable page board on the chest; faction colour slot = a single small sage-green badge edge on the cuff marking the life window only, never a full-body colour and never a colour on the person for the other windows; host interface = self-reliant assembly buckles or exposed machine-source connectors, no invented identity badge; unfinished object = a queue-tag clip with one missing slot, a blank unlettered stamp plate or one unfiled wordless ledger tab. Three props only, each with a reachable multi-scale handle, manufacturing minimum and edge wear: a passage tag with two unlettered notch orientations, a memory-gate tab that slides into a frame slot, and a queue number clasp with a geometric notch. All three stay wordless and matte.
VIEW: fixed orthographic top-down three-quarter, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13; square 1:1.
SURFACE: hard-edged oxide-teal structure and sage badge edges, no gradient; 0.03-0.08 m chipped edges only at gate pivots, rope-posts and tag hangers; ledger and stamp plates stay clean and readable; sage dust only in upward joints under 2 percent; signal cyan under 1 percent only in the single memory-gate slot, all other emissive pixels zero; small charcoal-teal core openings only, p10 at least 85 of 255, never black.
COLOUR: average luminance 155-190 of 255, bright group 55-70 percent, mid 25-40 percent, dark at most 8 percent, near-black 0-1 percent; light concrete #A7A196 high ramp and cream #E8DCC4 dominate, oxide teal #4A7C82 and sage #7E8B6A as structure, ochre #D8A93A under 5 percent on lane warnings only, cyan #6FD3D6 under 1 percent emissive only; at least 25 percent clean resting area; three value bands readable in grayscale; at 256 px the page board, the cuff slot and the unfinished tab stay separately nameable.
OUTPUT: albedo base-colour layer only, no baked light, no ambient occlusion, no contact shadow, no key light, no glow, transparent background with real alpha, believable riveted galvanised sheet, weathered concrete, chipped enamel, heavy canvas and cast resin, not plastic.
EXCLUDE: text, letters, glyphs, numbers, queue digits, written permit, passport stamp text, logo, watermark, signature, flag, national emblem, glowing checkpoint, neon customs gate, weapon, armed guard, prison fence, crowd of people, crime den, battlefield, Animal City Animation characters or props, animal ears, celebrity face, neon, candy colours, near-black mass, duplicate props, second character, perspective convergence, frame, border, background scenery.
```

**B. 场景三件套（R09 vignette）**

```text
Bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language but no existing IP, stylized 3D sensibility translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance, lively but controlled badland identity, soft dark-teal shadows never black, hopeful mood, clear silhouette and readable object shapes, technology hidden in friendly public service infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.

One self-contained environment vignette on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre. Square 1:1, 1152x1152.
Subject: a sunny three-window border yard with a long queue in a wasteland light-science-fiction world. A long pale concrete queued ramp with a 0.15 m curb and rope barriers leads to three adjacent gates sharing one 1.6 by 2.2 metre passage scale; on the ramp there are only unlettered personal objects and number clasps, no people, and at least 25 percent of the ground is clean empty space. The three galvanised gate frames are of unequal height; the third gate leans forward at a diagonal, the only strong diagonal in the image and longer than the width of one gate frame, while the other two stay upright and one unattended window remains open. A tall pole carries three unlettered badge tabs at different heights with tiny sage, pale-concrete and oxide-teal edges marking the three windows only, not any person; matte and not glowing. A clean light canvas shelter sits at the tail of the queue. The silhouette reads as pale queued ramp, three unequal gates with one leaning, three tabs on a pole.
Colour: light concrete #A7A196 high ramp and cream #E8DCC4 dominate at least 55 percent bright; oxide teal #4A7C82 on gate frames and pole, sage #7E8B6A on one tab edge only; ochre #D8A93A under 5 percent on lane division warnings; one signal cyan #6FD3D6 mark under 1 percent on the single leaning-gate slot, matte not glowing; small charcoal-teal openings inside the gates only, p10 at least 85 of 255; dark group at most 8 percent, near-black 0-1 percent; saturation s at most 0.22 outside accents.
Hand-painted hard-edged material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps, soft teal shadows instead of black outline, three value bands readable in grayscale, riveted galvanised sheet, weathered concrete, chipped enamel, heavy canvas, cast resin shell.
Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow, no signal lamp. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no border signage, no written permit, no flag, no armed guard, no crowd of people, no prison fence, no neon checkpoint, no symmetrical three gates, no second leaning gate, no illuminated tab board, no battlefield, no Animal City Animation characters or districts.
```

---

## 4. 自检与未决

### 4.1 逐条自检（交付前）

1. **标记齐全**：每条仪式/行为/道具带【INFERRED】，色位与三件套带【DESIGN】，正典空缺带【NEEDS CEO】；缺标退回。
2. **现实锚**：每个元素可指到一个组织名、区注、公理或九系统；指不到即删（REALITY-ABOVE-REALITY §3 闸 1）。
3. **夸张边界**：夸张只作用在色位面积、顶部记忆钩与斜撑；不改 0.25/0.125 m 栅格、1.6×2.2 m 门尺度、55/25/ortho13 机位与事件因果。
4. **老少两层**：小孩能指出"在修路/在封箱/在排队"，大人能指出"两边都不修/评审不等于采用/三个人管不过来"；两层都成立才可交付。
5. **亮版闸**：亮组 ≥55%、暗组 ≤8%、近黑 0–1%、`p10 ≥ 85/255`、留白 ≥25%、EMISSIVE ≤1%、albedo 无光；旧灰炭口径一律退回。
6. **烂地闸**：三派读起来是"没修完的公共服务与压力阀"，不是战场、不是犯罪窝点；冲突面积 ≤10%。
7. **IP 闸**：无动物都市角色/地名/气候墙/口号/标志性道具；无 celebrity face、无动物耳尾拟真装。
8. **文字闸**：零可读文字、零伪字形、零编号、零 logo、零水印。
9. **缩略闸**：256 px 下每派三段剪影＋一个功能接口分别可指认；黑剪影与灰度三档通过。
10. **状态闸**：prompt 是【DESIGN；待验】；未拿 history receipt 与实测值不得声称通过，作品≠采用。

### 4.2 明确未决（本件不猜）

- "别人没有的那件东西"的内容、名称、能力：【NEEDS CEO】。
- 边境三名管事者的身份与三窗判定规则：【NEEDS CEO】。
- 三派中具体居民的人源宿主归属与户籍字段：【NEEDS CEO】。
- 39 vs 34 组织名计数分歧（WORLD-UNDERSTANDING L122）：本件不裁决。
- 任何数值、权重、天数、人口：本件不新增、不修改。

### 4.3 证据引用（路径 + 行号；均经上述三件必读文档转录）

1. `silicon-earth/modules/m-w1-regions/data/regions.json` — L50 / L57 / L64：R07 / R08 / R09 的 id、name、kind、population 与三条区注（经 FACTION-VISUAL-SYSTEM-v1 §1.1 与 §5 转录）。
2. `silicon-earth/modules/m-p1-resident/src/census/assign_powers.py` — L16–L35 `MAP`、L37–L39 `CAMP`：三派组织与权重、烂地阵营（经 FACTION-VISUAL-SYSTEM-v1 §1.2 转录）。
3. `silicon-earth/docs/design/WORLD-UNDERSTANDING-v1.md` — L10–L15 两公理、L17–L22 六入口与主轴、L86–L98 九系统、L110–L116 美术约束。
4. `silicon-earth/docs/CHARTER.md` — L9–L18 产品定义、六入口、主轴与"政治战乱占一成"；L21–L28 两公理。
5. `silicon-earth/docs/DECISIONS.md` — D10 L64–L71 外来玩家 `by:"player"`；D15 L134–L145 作品/落位/采用三分；D18 L173–L193 机位；D24 L264–L276 `style.json` 新风格正典；D25 L277–L288 仅 day573 快照为历史证据。
6. `silicon-earth/world/ugc/CONCEPT/FACTION-VISUAL-SYSTEM-v1.md` — §0 标记与硬禁、§1.1/§1.2 底表、§2.2 建筑语言/材料/强调色/标识物、§2.3 玩家接口、§3 四阵营色脚本、§4.7–§4.9 逐派一页。
7. `silicon-earth/world/ugc/CONCEPT/COLOR-DIRECTION-v4-SUNNY-WESTERN-3D-STUDIO.md` — §1 气质四支柱、§2 明度与色彩目标、§3 亮色板、§4 九区明亮基因、§5 Prompt 必写段、§6 硬禁（覆盖旧 v2/v3 灰暗口径）。
8. `silicon-earth/world/ugc/CONCEPT/REALITY-ABOVE-REALITY-v1.md` — §2 硅基现实锚、§3 四道闸、§4 老少皆宜、§5 Steam 差异化、§7 一票否决。
9. `silicon-earth/world/ugc/CONCEPT/ANIMAL-CITY-ANIMATION-TRANSFORM-COSTUME-MAKEUP-PROPS-DESIGN-v1.md` — §1.1 四锚点公式、§1.2 中间人原型、§2 表面处理层、§3.1–§3.2 道具四原则与 R07/R08/R09 道具清单。
10. `silicon-earth/world/ugc/CONCEPT/RESIDENT-VISUAL-SYSTEM-v1.md` — §0.1 宿主只有自立/机源/人源三值、§11 prompt 组装与负面词口径。

> 本件所有【INFERRED】与【DESIGN】条目均不进入正典；若要升格，须逐条带上上述证据引用并获得明确裁决。
