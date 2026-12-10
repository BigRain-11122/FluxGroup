# 硅基世界 · UI 视觉系统 v1（HUD / 图标 / 信息设计概念）

> 日期：2026-12-06 · 席位：游戏 UI/UX 与信息设计总监 · 性质：**概念件**。不改代码、不改契约、不改门禁、不改 `style.json`。
> 范围：游戏内 HUD、世界层叠痕、图标与信息设计。`UGC-UI-CANON-v1.md` 作用于 UGC 工具界面（`silicon-earth/world/ugc/demo/`），两者互不覆盖；只有共用令牌（字号下限、间距节奏、结论先行、破坏性动作配色、主按钮唯一）互相借用，借用处标 `[INFERRED]`。
> 依据：`silicon-earth/docs/design/SILICON-WORLD-PLAY-v0.2.md`、`silicon-earth/docs/design/WORLD-UNDERSTANDING-v1.md`、`silicon-earth/docs/CHARTER.md`、`silicon-earth/world/ugc/style.json`、`silicon-earth/world/ugc/DESIGN/AESTHETIC-DEFINITION-v1.md`、`silicon-earth/world/ugc/DESIGN/COLOR-DIRECTION-v2.md`、`silicon-earth/world/ugc/DESIGN/PROFESSIONAL-ART-STUDY-v1.md`；辅助：`UGC-UI-CANON-v1.md`、`PROMPT-SPEC-v1.md`、`REVISION-20261205/ART-OPT-REPAIR-SHOP-20261205.md`。
> 权威顺序：`CHARTER.md` / `DECISIONS.md` > `SILICON-WORLD-PLAY-v0.2.md` > `style.json` > `AESTHETIC-DEFINITION-v1.md` > `COLOR-DIRECTION-v2.md` / `PROFESSIONAL-ART-STUDY-v1.md`（概念图口径）> 本件。`WORLD-UNDERSTANDING-v1.md` 自述为理解件、非新正典，本件引用其代码映射与反推时逐项标注。

| 标签 | 含义 |
|---|---|
| `[正典]` | 上述依据中已有明文或已跑数据，本件只是搬运 |
| `[INFERRED]` | 本件提出的信息设计/视觉/工程解释，未被任何依据明文确认；不是正典，不进契约 |
| `[冲突·待裁决]` | 依据之间口径不一致，本件不选边，只在 UI 上规避写死 |

**用词禁令 `[正典]`**：沿用 `AESTHETIC-DEFINITION-v1.md` §0，禁止「高级 / 更好看 / 电影感 / 氛围感 / 精致 / 质感拉满 / 炫酷 / 史诗 / 干净 / 脏 / 有味道 / 到位」等不可指认的词。本件里「AAA」只指可检代理：家族内零漂移、缩略可读、出处可查、状态三件套齐全；**不指口碑、CCU 或成本** `[正典，AESTHETIC-DEFINITION-v1.md §1 翻译]`。

**一句话**：**非读心式 UI = 世界的内部状态（记忆 / 账 / 名声 / 传闻 / 站队 / 年代）在画面上有位置、有形状、有出处；玩家不打开菜单、不猜规则，也能回答「谁记得我、我欠谁、谁在传什么、现在是哪个年代」。** `[INFERRED，据六层模型「表现 = 能被看见」与两公理反推]`

---

## 0 判据与范围（先立闸，不然会做成表单）

### 0.1 三条硬判据：`SILICON-WORLD-PLAY-v0.2.md` §1 原文 `[正典]`

1. 一个动作至少在 3 套系统留下痕迹（事件流 / 某个人的记忆 / 某个区的数值）。
2. 离开 3 天回来，世界变了，而且变化跟你有关。
3. 整局不打架也不掉队——非战斗向也成立。

反判据 `[正典]`：**如果玩法能写成「点开菜单 → 选一项 → 加一个数」，那就不是大世界，是表单。**

### 0.2 UI 侧三条转写 `[INFERRED]`

| # | 判据 | 可验方法 |
|---|---|---|
| U1 | 一个动作完成后，三处留痕（事件流 / 某人记忆 / 区数值）在**同一屏内**各有可指认的位置，且每处都能点开出处 | 逐动作截图 + 三处各点一次，能读到 event id / 目击者 / 区字段名 |
| U2 | 离开 3 天回来，界面显示「变了什么」与「跟你的哪个动作有关」的对照，不要求玩家回忆 | 对照卡可导出，含当日值与今日值 |
| U3 | 任何状态都以「形状 + 文案标签 + 出处」三件套出现，缺一即为读心式 | 逐个状态检查三通道；只用颜色/透明度表达的状态 = 不交付 |

### 0.3 本件不做 `[INFERRED]`

- 不改九系统的判定逻辑、不改事件型、不改派生规则；UI 只读派生数据。
- 不做关卡 / 通关 / 排行榜 / 每日任务——正典明确「没有」`[正典]`。
- 不做 UGC 工具编辑器界面（归 `UGC-UI-CANON-v1.md`）。
- 不承诺任何生成图可进资产链：概念图与 albedo 的裁定见 §8.1。

---

## 1 数据锚点（不重造，冲突标出）

| 锚点 | 盘上真值 | 出处 | UI 用法 |
|---|---|---|---|
| 区域 | 9 块 = 6 住人 + 3 烂地 | `[正典]` v0.2 §2、WORLD-UNDERSTANDING §4 | 九区用九个地标符，不用九个色块 `[INFERRED]` |
| 人口 | 12361（v0.2） vs 12661（regions.json） | `[冲突·待裁决]` WORLD-UNDERSTANDING §10 | **UI 不写死总人口**；只显示当前区的运行时值并标字段名 `[INFERRED]` |
| 势力 / 阵营 | 9 方 / 4 档（核心·依附·底层·烂地） | `[正典]` v0.2 §2、WORLD-UNDERSTANDING §5 | 9 枚徽章形状 + 4 种边框，不用 9 种颜色 `[INFERRED]` |
| 组织 | 39（v0.2） vs 34（代码 MAP） | `[冲突·待裁决]` WORLD-UNDERSTANDING §10 | UI 不显示组织总数 |
| 记忆跨度 | 三年 5072 / 三天 3656 / 全部 2443 / 记不住 1190 | `[正典]` v0.2 §2 | 四种跨度是四种字形/边框，不是四个透明度 `[INFERRED]` |
| 记忆状态 | `kept → faded → unrecognized` | `[正典]` v0.2 §5 | 三态各有形状 + 文字标签 `[INFERRED]` |
| 事件 | 一天一条，带因果与目击者 | `[正典]` v0.2 §2 | 事件卡必带天号、causes、witnesses、`help/teach/breach` 型 `[INFERRED]` |
| 天数 | 371（v0.2） vs day573 恢复 vs 685（README/D10） | `[冲突·待裁决]` WORLD-UNDERSTANDING §10 | UI 只显示运行时「第 N 天」，不写死 |
| 事件型 | `help` / `teach` / `breach` | `[正典]` v0.2 §4 | 账与关系图标只认这三型 `[INFERRED]` |
| 传闻 | 目击 / 转述 / 档案三版；听到哪版取决于谁告诉你；`witnesses`+`causes` 已有、**缺转述** | `[正典]` WORLD-UNDERSTANDING §7.8、v0.2 §3.8 | 三版并排显示；转述版在能力落地前显示「未实现」而非伪造内容 `[INFERRED]` |
| 纪年 | 大事命名年代；大事之后所有人记忆多一个时间锚；`m-w4-history` 空位 | `[正典]` v0.2 §3.9 | 年代代号常驻；该空位未填前 UI 显示「待命名」，不造年代名 `[INFERRED]` |
| 三资源 | 时间（天）/ 算力 / 名声；**不是金币**，九方各记各的账 | `[正典]` v0.2 §5 | HUD 只出现这三件；禁止货币符号、金币图标 `[INFERRED]` |
| 六入口 | 只是入口层：决定从哪开始、怎么重来，不决定能做什么 | `[正典]` v0.2 §7 | 呈现为「起点/重来方式」，**不做成六个常驻技能按钮** `[INFERRED]` |
| 三档时间 | 30 秒 / 10 分钟 / 30 天 | `[正典]` v0.2 §4 | 直接作为 HUD 三层 `[INFERRED]` |
| 六层链 | 表现（能被看见）→ 交互（能被进入）→ 生意 | `[正典]` CHARTER §三 | 派生数据不许手写、必须从事件流派生 `[正典]`；UI 只读不写 |
| 相机 | orthographic、euler(55,25,0)、orthoSize 13、distance 44 m、`sha256:db601ffa…` | `[正典]` style.json / AESTHETIC §1 | UI 是屏幕层，不改相机；含世界的参考图仍守 55/25/ortho13 `[INFERRED]` |

---

## 2 HUD 信息层级

### 2.1 三档时间 → 三层信息 `[正典 数据 / INFERRED 映射]`

| 档 | 正典原文（v0.2 §4） | 玩家得到什么 `[正典]` | UI 层 `[INFERRED]` | 常驻性 `[INFERRED]` |
|---|---|---|---|---|
| 30 秒 | 抬头看：哪个区在亮、哪个人今天被忘掉 | 一个「今天值得去的地方」 | **L1 观察层**：顶栏天号 + 唯一推荐去处 + 区亮度 + 名牌淡去标记 | 常驻，不弹窗 |
| 10 分钟 | 走过去、做一件事、记一笔 | 一条事件 + 一次关系变动 | **L2 行动层**：走到 / 做 / 记三步条 + 三处留痕回执 | 交互时出现，完成后收起 |
| 30 天 | 回来看：你做过的事变成了什么 | 后果、传闻、有人记得/没人记得 | **L3 回望层**：当日 vs 今日对照卡 + 年代 | 抽屉，主动展开 |

### 2.2 四区布局 `[INFERRED]`

```
┌──────────────────────────────────────────────────────────────┐
│ L1 顶栏  第N天 │ 年代代号 │ 今天值得去：R04 │ 时间 算力 名声    │ ← 锚顶边，安全区内缩
├──────────┬────────────────────────────────────┬──────────────┤
│ 世界层   │                                    │ L3 侧抽屉    │
│ 叠痕     │            视口（九区之一）          │ 账 / 名声    │
│ 区亮度   │     名牌三态 + 事件接口 + 留痕章     │ 传闻 / 纪年  │
│ 名牌状态 │                                    │ （按需展开） │
├──────────┴────────────────────────────────────┴──────────────┤
│ L2 底部行动条  走到 → 做（help/teach/breach）→ 记一笔          │ ← 锚底边，安全区内缩
└──────────────────────────────────────────────────────────────┘
```

分区职责 `[INFERRED]`：

| 区 | 只放 | 绝不放 |
|---|---|---|
| L1 顶栏 | 天号、年代、「今天值得去」1 个、三资源 | 账明细、传闻全文、任何需要选中目标的动作 |
| 世界层叠痕 | 名牌三态、区亮度、事件接口、三枚留痕章 | 常驻大面板、文字段落 |
| L2 底栏 | 走到 / 做 / 记、三处留痕回执 | 弹窗、可滚列表 |
| L3 抽屉 | 账、名声版本带、传闻三版、纪年对照 | 高频操作按钮 |

层级优先级 `[INFERRED]`：P0 = 天号 / 算力 / 「是否被忘」风险（≤3 项，常驻）；P1 = 区状态 / 附近人 / 三处留痕（世界层）；P2 = 走到 / 做 / 记 与账变动（行动层）；P3 = 账本 / 名声版本 / 传闻三版 / 纪年（抽屉）。**P0 超过 3 项即判负**——常驻项越多，玩家越只能读条不能读世界。

### 2.3 非读心三件套 `[INFERRED]`

任何状态必须同时给出：

1. **形状**：线型 / 边框 / 徽章外形，灰度下可分辨。
2. **文案标签**：真实字串，不是图标独自承担语义（如「认不出」「未清」「转述」）。
3. **出处**：可点开的 event id / 目击者 / 区字段名。`WORLD-UNDERSTANDING-v1.md` §3 正典：派生数据不许手写、必须从事件流派生，故出处必须是运行时引用，不是 UI 自己编的说明。

缺任一项 → 该状态不交付。只用颜色或透明度表达状态 → 判负（见 §7.3）。

### 2.4 工程约束 `[INFERRED，来自 game-ui-ux 技能；团结引擎版本 2022.3.62t17 D12 正典]`

- **锚点 + 容器，不写绝对像素**。参考分辨率 1920×1080，缩放策略 `Scale With Screen Size` 等价物；超宽/手机用 `expand` 思路把多余空间留给 HUD 角向外锚定。
- **安全区内缩**：天号、暂停/返回、算力、行动条按 OS 安全矩形重算锚点，分辨率或朝向变化时重算，不在启动时算一次。
- **事件驱动**：HUD 订阅 `day_changed` / `trace_written` / `memory_state_changed` / `rumor_heard` 等事件才刷新；禁止每帧轮询世界状态（正典：单写者推进，UI 只读表现）。
- **屏幕栈**：抽屉 / 详情 / 确认弹窗为 push，返回为 pop；弹窗内焦点被困住，关闭后焦点回到触发控件。
- **初始焦点 + 显式邻居**：每个界面打开时必有焦点控件；焦点样式与悬停样式不同，且不靠颜色单独区分（§7.3）。
- **字符串外置**：所有文案进字符串表，容器按内容伸缩；数字与日期格式随区域设置。
- **字号与间距**：正文 11–13 px、下限 10 px、间距只用 4/6/8/12 `[正典，UGC-UI-CANON-v1.md §3.11–3.12]`；常驻数字比正文大一级 `[INFERRED]`。

---

## 3 三处留痕：可读但不成表单

### 3.1 三处是什么 `[正典，v0.2 §1 判据 1、§8 一期理由]`

事件流 / 某个人的记忆 / 某个区的数值。三套共用同一份事件流、零新增数据源。

### 3.2 UI 表达：三枚痕迹章 `[INFERRED]`

一个动作完成后，画面上出现三枚**物件化角标**，而不是一个勾选清单：

| 痕迹章 | 落点 | 形状 | 点开看到 | 出处 |
|---|---|---|---|---|
| 事件章 | L2 底栏新增一条 | 天号方块 + 事件型字形（`help`/`teach`/`breach`） | 事件正文、`causes`、`witnesses` 列表 | event id `[正典 字段]` |
| 记忆章 | 被目击者名牌角 | 小刻痕 + 该人的记忆跨度边框 | 他记住的那句话、`kept/faded/unrecognized` 状态 | 目击者 id + memory 记录 `[正典 字段]` |
| 区章 | 所在区状态环 | 一格变化 + 区名 | 变化的字段名与前后值 | 区 id + 字段名（**字段名由契约定，本件不指定**）`[INFERRED]` |

三章**同时出现、可各自点开、可回看**；这就是 U1 的可验形态。

### 3.3 为什么不是表单 `[正典反判据 + INFERRED 设计约束]`

- 不出现「已完成 1/3」「留痕进度条」「三处勾选框」。
- 不出现「点开菜单 → 选一项 → 加一个数」的交互链。
- 三章是世界上的痕迹（名牌角、区环、事件条），不是待办事项；玩家看到的是「有人记住了、这块地变了」，不是「系统确认你完成了一步」。
- 结论先行：回执先给「写了三处 / 哪三处」，再列明细；规则码放行尾、缩小（借用 `UGC-UI-CANON-v1.md` §3.4）`[INFERRED]`。

### 3.4 30 天回望 `[正典 数据 / INFERRED 呈现]`

抽屉里把三章转成对照卡：当日写入值 vs 今日运行时值，并列出「跟你有关的哪一步」链接。正典判据 2「离开 3 天回来，世界变了，而且变化跟你有关」由此可读；不要求玩家记忆。

---

## 4 关系 / 账 / 名声 / 传闻 / 纪年 的可视化

### 4.1 关系与账（欠与还）`[正典 数据 / INFERRED 视觉]`

- 事件型只有 `help` / `teach` / `breach` 三类 `[正典 v0.2 §4]`；图标只认这三型，不自造第四类。
- 「帮一次记一次，欠着不还，别人会替你说出去」`[正典]`：账不是私密的数字表，未清的边会被传闻引用。UI 把**未清账**画成一条带缺口的边，缺口旁标记目击者数；缺口只在有 `witnesses` 时出现，无目击者不画缺口 `[INFERRED]`。
- 线型语义 `[INFERRED]`：实线 = 已结清的 `help`/`teach`；带缺口实线 = 未清；断裂线 = `breach`。线宽按次数分档并封顶，不做连续粗细（避免读成数值大小）`[INFERRED]`。
- 站队不是开关：有生效日期与理由，可被反证推翻 `[正典 WORLD-UNDERSTANDING §7.7]`。势力徽章必须带「生效日 + 理由」两行小字；**禁止 on/off 滑块式站队控件** `[INFERRED]`。

### 4.2 名声（被记住）`[正典 定义 / INFERRED 视觉]`

- 正典定义：名声 = 记得你的人 × 他们记得的版本；`kept → faded → unrecognized`；1190 个「记不住」的人是天然特殊阶层 `[正典 v0.2 §5、§2]`。
- **不用单一进度条** `[INFERRED]`。用两件：(a)「记得你的人 N」等宽数字；(b)「版本带」——每一格是一个人的记忆句缩写，按来源分栏。数字与版本带并列，玩家能看见「人多但版本错」与「人少但版本准」的区别 `[INFERRED]`。
- 三态与特殊阶层 `kept` 实线框 + 名字；`faded` 虚线框 + 名字 + 「淡」标签；`unrecognized` 无名字、只留位置符 + 「认不出」标签；`记不住` 用独立「无跨度」刻痕，**不等于** `unrecognized` `[正典 状态名 / INFERRED 视觉]`。
- 「成功即负债」`[正典 WORLD-UNDERSTANDING §8]`：名声上升时，抽屉里出现「因名声新出现的索取 / 门槛」条目，每条带来源；不做成惩罚倒计时 `[INFERRED]`。

### 4.3 传闻与真相（世界在说话）`[正典 数据 / INFERRED 视觉]`

- 三版：目击 / 转述 / 档案；人听到什么取决于谁告诉他；转述会走形；`witnesses`+`causes` 已有但**缺转述** `[正典]`。
- UI 三卡并排，线型区分：目击 = 实线、转述 = 虚线、档案 = 点线；每卡必有「谁告诉你的」一行与三版不一致处的高亮 `[INFERRED]`。
- 转述能力未落地时，转述卡显示「未实现 · 无内容」，**不填空洞的假引文** `[INFERRED]`。
- 禁止把任一版标为「真相」单选答案 `[INFERRED]`——正典说人们相信的与发生的不一样。

### 4.4 事件、纪年与「悬着的事」

- 事件卡字段 `[正典]`：天号、年代代号、事件型（`help`/`teach`/`breach`）、`causes`、`witnesses`、区 id。`[INFERRED]` 排版：结论一行（发生了什么）在上，因果与目击在下，规则码在行尾。
- 纪年 `[正典]`：大事命名年代，后来的人只用年代说话；大事之后所有人记忆多一个时间锚。UI：年代代号常驻 L1；每张事件卡带年代 + 天号；点年代展开「这件大事之前 / 之后」`[INFERRED]`。`m-w4-history` 空位未填前显示「待命名」`[正典 空位 / INFERRED 呈现]`。
- **「任务」在此世界的合法形态** `[正典 数据 / INFERRED UI 翻译]`：正典明确没有每日任务 / 关卡 / 排行榜，故不做任务日志。可呈现的是三种「悬着的事」：
  1. 居民**未了的事**——每人一句，同区不重复 `[正典 WORLD-UNDERSTANDING §6]`；
  2. **承诺**——有生效日期与理由，可被反证推翻 `[正典 §7.7]`；
  3. **在办的大事**——跨几十天，断一天就是背信 `[正典 v0.2 §7]`。
  呈现为「悬着」清单：只有一句话 + 生效日 + 来源，**不用勾选框、不用百分比进度条、不设完成奖励** `[INFERRED]`。

---

## 5 图标体系

### 5.1 构造令牌（全部可指认）`[正典]`

- 96 px 缩略下剪影三段可逐段指认；黑剪影测试仍可识别 `[正典 AESTHETIC §3.2 / PROFESSIONAL §4]`。
- 每个颜色角色 3–5 档明度；主笔触 8–24 px、次笔触 3–8 px；50% 缩略边缘能量保留 ≥0.7 `[正典 style.json / AESTHETIC §6]`。
- 暗部用 `oxideTeal #4A7C82` 系，不用纯黑；1 px 描边只在明度分离失败处加 `[正典]`。
- 每图恰好 1 个记忆钩，面积 3–12%；不得靠加钩数补可读性 `[正典]`。
- UI 落地尺寸 16 / 24 / 32 / 48 px 为 `[INFERRED]`；16 px 档只保留「芯形 + 边框」，不放记忆钩 `[INFERRED]`。

### 5.2 家族清单

| 家族 | 数量 | 语义来源 | 形状约定 `[INFERRED]` |
|---|---|---|---|
| 九系统 | 9 | `[正典]` v0.2 §3 | 在场=足印/距离；体征=温度+算力双针；建造与损耗=半修半损；关系与账=两向缺口边；记忆与名声=人形回声；产能与交换=出力→额度（非货币）；势力与秩序=徽章+生效日；传闻与真相=三版叠片；纪年=时间锚 |
| 六入口 | 6 | `[正典]` v0.2 §7 | 重来=回卷；被记住=写入刻痕；换身份=借壳；见不到的人=拼影；做成大事=长线锚；地方属于你=接管界桩。**只作起点呈现，不作常驻技能** |
| 九势力徽章 | 9 | `[正典]` 九方映射 | 每方一个固定外形（标准/工厂/电塔/审查/评级/互助/中立电台/自造/三人治理），**靠形状不靠色** |
| 四阵营边框 | 4 | `[正典]` 核心/依附/底层/烂地 | 双线/单线/虚线/缺口线；与势力徽章叠加，不互相替代 |
| 九区地标符 | 9 | `[正典]` WORLD-UNDERSTANDING §4 区注 | R01 标准芯片卫星 / R02 工厂货运 / R03 审查清账 / R04 电站管道维修 / R05 评级结算 / R06 互助小生意 / R07 中立电台修路 / R08 自造黑市 / R09 三人治理走私线 |
| 三资源 | 3 | `[正典]` v0.2 §5 | 时间=天轮；算力=电池；名声=人形回声。**禁止金币符号** |
| 事件与账 | 3+ | `[正典]` `help/teach/breach` | 托举 / 传递 / 断裂；未清状态加缺口 |
| 记忆状态 | 4 | `[正典]` `kept/faded/unrecognized` + 记不住阶层 | 实线框 / 虚线框 / 位置符 / 无跨度刻痕 |
| 传闻三版 | 3 | `[正典]` 目击/转述/档案 | 实线 / 虚线 / 点线叠片 |
| 纪年锚 | 1+ | `[正典]` 大事命名年代 | 钉形 + 年代字位；未命名时字位留空写「待命名」 |

### 5.3 命名与家族一致性 `[正典 / INFERRED]`

- 图标 id 用 `^[a-z][a-z0-9-]{2,47}$` `[正典 style.json modular.idPattern]`，本件把它借到图标命名空间 `[INFERRED]`。
- namespace 用 `official:` 或 `u:<user>:<id>` `[正典 AESTHETIC §11]`。
- 同族跨件色 hex、笔触宽度带、描边宽度必须一致；一次编辑只改一个变量，禁止「整体再润一遍」`[正典 AESTHETIC §6、§9.2]`。
- 每族冻结一个 seed；变体只换一个变量；家族漂移项非零即判负 `[正典 AESTHETIC §8、§9.2]`。

### 5.4 禁用 `[正典 / INFERRED]`

- 不用 emoji、不用真实品牌 logo、不用真实人物肖像 `[正典 PROMPT-SPEC §9]`。
- 图标内**不含任何文字或伪文字**（见 §6）；势力徽章用无字齿轮徽这类非语言符号 `[正典 PROFESSIONAL §2.4「unlettered gear enamel badge」]`。
- 图标不靠发光密度区分：`signalCyan` 只给可交互/焦点且在 EMISSIVE 等价区，面积 ≤5% `[正典 style.json / AESTHETIC §4]`，UI 翻译见 §7.4 `[INFERRED]`。

---

## 6 字体与字形规则（禁伪文字）

### 6.1 「伪文字」的四条禁令

1. **生成图零文字** `[正典]`：`style.json` negative、`PROMPT-SPEC-v1.md` §4、`AESTHETIC-DEFINITION-v1.md` negative 均列 `text, letters, watermark, logo, signature`。UI 参考图、图标板、年代横幅的参考图一律不得出现字母、文字、水印、署名。
2. **交付界面零占位串** `[INFERRED]`：不得出现 lorem ipsum、乱码、AI 自造字母、未替换的 `TODO`、内部 id（如 `p-0001#r-main`）作为正文。内部 id 只可进 `title` 或调试层 `[正典 UGC-UI-CANON §3.8]`。
3. **装饰性符号必须非语言** `[正典 + INFERRED]`：刻痕、槽位、无字齿轮徽、缺口、钉形允许；形似文字但不构成任何语言的「符文」禁止。判定法：拿去 OCR 必须识别为 0 字；识别为字但不是有效词 = 伪文字，判负 `[正典 PROMPT-SPEC §8「OCR 无文字或人工复核」]`。
4. **文字不进贴图** `[正典]`：`style.json` 与 `AESTHETIC` 的 albedo 规则是基色 + 笔触，无字；界面文字由字符串表在引擎里排版，不烘焙进图标或底板 `[INFERRED]`。

### 6.2 字体规则 `[全部 INFERRED——正典未指定任何字体]`

| 项 | 规则 | 理由 |
|---|---|---|
| 正文字族 | 一个覆盖简体中文的开源黑体（如 Source Han Sans / Noto Sans SC），**须先核授权与字形覆盖** | OS 语言为 zh-CN；不得用缺字的西文字族兜底 |
| 数字 | 等宽 / tabular numerals，天号、年代、N 人、字段名一律用同一套 | 数字跳动会让「第 N 天」读成动画 |
| 标题与年代 | 与正文同字族，靠字重与字号区分；不引入第二字族，除非有授权与覆盖证明 | 家族一致性原则 `[正典 AESTHETIC §9.2]` 的排版翻译 |
| 字号 | 正文 11–13 px、下限 10 px `[正典 UGC-UI-CANON §3.11]`；P0 数字大一级；按参考高度百分比设置，不写死 | 缩放策略 |
| 行距与间距 | 行距按字号的固定比例；间距只用 4/6/8/12 `[正典 UGC-UI-CANON §3.12]` | 节奏统一 |
| 文案口吻 | 「结论先行」：先说发生了什么，再说规则码 `[正典 UGC-UI-CANON §3.4]`；不写不可指认的评价词（见页首用词禁令） | 用词禁令 |
| 多语言 | 字符串外置、容器按内容伸缩、图标与文字分离 | 本地化就绪 |

---

## 7 颜色与无障碍

### 7.1 权威 `[正典]`

- UI 使用 `style.json` 锁定的 9 个色角色 hex；`COLOR-DIRECTION-v2.md` §3 的替代色板**明写「仅用于概念图 v5」**，不改 `style.json`。本件不替换任何 hex。
- 数值权威：`art-world-v1.json` > `style.json` > D24 > `AESTHETIC-DEFINITION-v1.md`；本件不新增可阻断门禁的阈值。
- 把 v2 的 70/20/10 与饱和度规则借到 UI 界面属 `[INFERRED]`：70% 低饱和灰/炭/板岩、20% 次级结构色、≤10% 点缀；非点缀区 s ≤0.22；亮/中/暗三档明度分开，暗部不是纯黑。

### 7.2 对比度实测（WCAG 2.x 公式，本地计算可复算）

阈值（AA 正文 ≥4.5:1、大字 ≥3:1、非文本 ≥3:1）为外部标准，标 `[INFERRED]`；下列比值为按 `L=0.2126R+0.7152G+0.0722B`（sRGB 线性化）实算值。

| 前景 | 在 `#262A2C` 上 | 在 `#202624` 上 | UI 允许用途 `[INFERRED]` |
|---|---:|---:|---|
| `animeCream #E8DCC4` | 10.67 | 11.34 | 正文 / P0 数字 |
| `patinaCream #C8BEA6` | 7.84 | 8.34 | 正文 / 次级文字 |
| `dustConcrete #A7A196` | 5.64 | 6.00 | 正文 / 中性文字 |
| `signalCyan #6FD3D6` | 8.25 | 8.77 | 可交互 / 焦点文字（≤5% 面积） |
| `hazardOchre #D8A93A` | 6.66 | 7.08 | 警示文字 |
| `ochreAccent #B89346` | 5.03 | 5.35 | 警示文字（v2 概念口径） |
| `ashConcrete #8B8577` | 3.94 | 4.19 | **仅大字 / 非文本**，不作正文 |
| `rustEnamel #C65A2E` | 3.38 | 3.59 | **仅非文本 / 大字**，且必须配文字标签 |
| `oxideTeal #4A7C82` | 3.10 | 3.30 | **仅非文本**（阴影 / 边框），恰好过 3:1 |
| `rustAccent #8A4A32` | 2.14 | 2.28 | **不得单独承载语义**；仅填充 + 浅色文字/描边 |
| `slateTeal #4A5D5B` | 2.07 | 2.21 | **不得单独承载语义**；同上 |

浅底板校验 `[INFERRED]`：在 `#A7A196` 上只有 `charcoalOpenings #262A2C`（5.64）与 `sootCharcoal #202624`（6.00）过正文线；任何浅色前景（如 `#E8DCC4` 仅 1.89、`signalCyan` 仅 1.46）禁用于浅底。在 `#E8DCC4` 上 `signalCyan` 仅 1.29 → **禁止青字压米底**。

### 7.3 状态编码三通道（色盲与灰度）`[INFERRED]`

- 状态**绝不靠色相或透明度单独表达**；每个状态同时给形状（实线/虚线/点线/缺口/钉形）+ 文案标签 + 出处（§2.3）。
- 九势力靠徽章外形 + 四阵营边框，不靠 9 种色 `[正典 数据 / INFERRED 视觉]`。
- 灰度测试：转灰度后仍需分出亮/中/暗三组，暗组 15–25%、亮组 10–20% `[正典 COLOR-DIRECTION-v2 §5]`。
- 焦点样式与悬停样式形状不同；提供减少动效 / 减少闪烁开关；触摸目标随 UI 缩放 `[INFERRED，game-ui-ux §6]`。

### 7.4 面积与按钮 `[正典 / INFERRED]`

- `signalCyan` 只给可交互 / 焦点，面积 ≤5%，非对应区为 0 `[正典 style.json / AESTHETIC §4]`；UI 翻译：非 EMISSIVE 等价区的青色像素为 0 `[INFERRED]`。
- `hazardOchre` ≤5%，只给警示 / 破坏性动作；破坏性动作与常规导入类动作分开配色 `[正典 style.json / UGC-UI-CANON §3.9]`。
- 整屏实心主色只给一个主按钮；L3 抽屉里的提交类动作是唯一实心按钮，其余描边 `[正典 UGC-UI-CANON §3.10 / INFERRED 场景翻译]`。
- L1 常驻区底色用深炭（`#262A2C` / `#202624`），不用纯黑；浅底板只配深色字（§7.2）`[正典 材质语法 / INFERRED]`。

---

## 8 风格参考提示词（Seedream Pro / Midjourney）

### 8.1 前置裁定 `[正典]`

- 这些图**只做风格参考，不是交付件、不进 albedo**。既有裁定：AI 直出曾路由到 `doubao-seedream-5-5-261028`，色数约 24,858、仍有喷笔渐变与烘焙光，判为「第二版概念图，不是 albedo/交付件」`[正典 ART-OPT-REPAIR-SHOP §六、REVERSAL-D24 E5]`。
- 记录**实际路由模型**，不冒充未使用的模型 `[正典 GABLE-HOUSE §150]`。用户点名的 Seedream Pro 若被服务端路由到 `doubao-seedream-5-5-261028`，按实测记录。
- 参考图含世界画面时仍守 55/25/ortho13 与 `sha256:db601ffa…`；UI 是屏幕层，不得改变相机机位 `[正典 style.json / AESTHETIC §1，INFERRED 叠加规则]`。

### 8.2 Seedream Pro（HUD 空板 / 图标板）`[INFERRED 参数与措辞]`

风格前缀用 `style.json prompt.stylePrefix`，后缀用 `prompt.styleSuffix`，负面用 `prompt.negative`，再叠 `COLOR-DIRECTION-v2` §3 的 70/20/10 与「零文字」。

```text
HUD reference plate only, empty interface chrome, three horizontal bands and one side drawer,
no labels, no numerals, no glyphs, blank inset panels with hard-edged selection-like divisions,
controlled 70/20/10 colour script: 70% desaturated ashConcrete #8B8577 and sootCharcoal #202624,
20% muted slateTeal #4A5D5B, 10% patinaCream #C8BEA6, rust #8A4A32 and ochre #B89346 accents
under 3%, signal cyan #6FD3D6 under 1% on interactive markers only. Value hierarchy first:
deep charcoal base, mid slate structure, narrow cream highlight. No uniform saturation,
no secondary hue family, no filled typography, no placeholder blocks that resemble letters.
[stylePrefix]  ...  [styleSuffix]
```

```text
Icon sheet reference, nine separate empty badge silhouettes in one row, unlettered gear enamel
badge, tally slots and notch marks only, one memory hook per badge, silhouette legible at 96px,
three to five value ramps per colour role, hard-edged material zones, dark teal shadow mass not
black, no text, no letters, no runes, no pseudo-writing, no watermark, no logo.
[stylePrefix]  ...  [styleSuffix]
```

参数 `[INFERRED]`：记录 seed / 模型版本 / task id；分辨率按当次可用档，不冒充 1152² 交付规格；生成后跑 OCR 与 §8.5 验收。

### 8.3 Midjourney（纪年横幅 / 三版传闻卡）`[INFERRED 参数]`

```text
Blank chronicle banner reference, empty nameplate with one nail-shaped anchor glyph and three
tally slots, no writing, restrained 70/20/10 palette ashConcrete #8B8577 sootCharcoal #202624
slateTeal #4A5D5B patinaCream #C8BEA6, hard-edged brush-painted zones, strong value hierarchy,
unlettered enamel badge, museum-grade stylized game UI chrome --ar 16:9 --style raw
--no text, letters, glyphs, runes, pseudo-writing, lorem ipsum, watermark, logo, signature,
neon, candy colours, glossy plastic, mascot proportions
```

```text
Three stacked rumour-card frames, solid line, dashed line, dotted line, each frame empty with a
small source slot, no quotes, no captions, desaturated ash and slate base, signal cyan accent
under one percent --ar 16:9 --style raw --no text, letters, numbers, watermark, logo
```

`--ar` / `--style raw` / `--no` 之外的版本参数按当次可用模型填写并记录，`[INFERRED]`；本件不假定具体 `--v` 值。

### 8.4 合并负面词表 `[正典 拼合 / INFERRED 增补]`

`style.json prompt.negative` + `PROMPT-SPEC-v1.md` §4 + 本件伪文字禁令：

```text
photorealistic, 3d render, octane, text, letters, glyphs, runes, pseudo-writing, lorem ipsum,
watermark, logo, signature, people, characters, animals, perspective distortion, fisheye,
multiple objects, grid, frame, border, background scenery, landscape, sky, neon, oversaturated,
heavy black outline, anime face, blurry, low quality, jpeg artifacts, airbrushed gradient,
baked shadow, contact shadow, glossy plastic, candy colours, mascot proportions
```

### 8.5 参考图验收（呈图前必查）`[正典 拼接]`

1. **黑剪影测试**：填黑后仍能认出结构（HUD = 三带一抽屉；图标 = 徽章剪影；年代 = 钉形 + 槽位）`[正典 PROFESSIONAL §4]`。
2. **256 px 缩略**：第一落点落在主结构，不落在点缀色或徽章 `[正典 COLOR-DIRECTION-v2 §5]`。
3. **灰度三档**：亮 10–20%、暗 15–25%，暗部非纯黑 `[正典 COLOR-DIRECTION-v2 §5]`。
4. **饱和度审计**：s > 0.35 像素占比 ≤5%，只落在允许点缀区 `[正典 COLOR-DIRECTION-v2 §5]`。
5. **OCR = 0 字**：生成图含任何可识别文字或伪文字即判负 `[正典 PROMPT-SPEC §8]`。
6. **机位**：含世界的参考图跑 `silicon_camera_check.py`，`|pitch−55|≤4`、`|yaw−25|≤4` `[正典 AESTHETIC §15]`。
7. 参考图 PASS 不等于资产 PASS；`art_world_check` / `asset-check` / G3/G4 仍独立生效 `[正典]`。

---

## 9 验收清单与未决

### 9.1 交付勾选 `[正典 判据 + INFERRED 转写]`

- [ ] U1：一个动作后三枚痕迹章同屏可指认，三处各自点开有出处（event id / 目击者 / 区字段名）
- [ ] U2：离开 3 天回来有「当日 vs 今日」对照，并链回自己的动作
- [ ] U3：每个状态都有形状 + 文案标签 + 出处；无「仅靠颜色/透明度」的状态
- [ ] 反表单：屏幕上无「已完成 1/3」、无勾选式留痕、无「点菜单→选一项→加一个数」
- [ ] P0 常驻项 ≤3；六入口未做成常驻技能按钮
- [ ] 账：只有 `help/teach/breach` 三型；未清边带目击者数；站队徽章带生效日与理由
- [ ] 名声：数字 + 版本带并列；`kept/faded/unrecognized/记不住` 四符可分辨
- [ ] 传闻：目击/转述/档案三卡线型不同，各有「谁告诉你的」；未实现转述不填假引文
- [ ] 纪年：年代代号常驻；未命名时显示「待命名」；无自造年代
- [ ]「悬着的事」无勾选框、无百分比、无每日任务/排行榜
- [ ] 图标：16/24/32/48 四档黑剪影可读；同族 hex / 笔宽 / 描边零漂移
- [ ] 字体：OCR 零文字、无占位串、无内部 id 正文；数字等宽对齐
- [ ] 色：正文仅用 §7.2 过 4.5:1 的前景；浅底只配深色字；青字不压米底
- [ ] 灰度三档分层；状态不靠色相单独编码
- [ ] 缩放/安全区/初始焦点/焦点样式/事件驱动刷新均验过，报告实际分辨率

### 9.2 未决（本件不选边）`[冲突·待裁决 / 正典未决]`

- 人口 12361 vs 12661；天数 371 vs 573 vs 685；组织 39 vs 34 → UI 一律不写死这些常量。
- `WORLD-UNDERSTANDING-v1.md` §10 另列：CHARTER v1.0 vs D13 的 v2.0、两条世界线（silicon-earth 九区 vs FluxVerse 赛博上海）待用户裁决 → 本件只服务 silicon-earth 九区。
- `style.json` 的 `runtimeBudget = NOT_ASSESSED` → 本件不提运行时内存预算。
- `m-w4-history` 空位、传闻「缺转述」、`settle.py` 只加不减、3D 底座缺失 → 对应 UI 位显示「待命名 / 未实现 / 待接入」，不伪造内容。
- 所有 `[INFERRED]` 阈值（如面积 ≤5%、图标尺寸、对比度门槛）未经 gate-rigor 六问与 A/B 前不得写进契约或阻断门禁 `[正典 AESTHETIC §16 制度]`。

---

> 收尾：本件只给信息与视觉的**可读结构**。世界的重量来自「你改不动全局」，界面的职责是让人看见改不动的那一点、以及那一点留下的三处痕迹；不是把世界做成一张表单。
