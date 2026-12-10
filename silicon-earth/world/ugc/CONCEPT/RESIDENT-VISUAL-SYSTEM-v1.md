# 居民视觉识别系统 v1（RESIDENT-VISUAL-SYSTEM-v1）

> 性质：**2D 角色设计总监交给美术 / UGC / 叙事的接口设计件**。不是正典、不是新设定、不改任何既有契约与门禁。
> 权威顺序：`silicon-earth/CONTRACTS/*` > `silicon-earth/world/ugc/style.json` > `silicon-earth/docs/DECISIONS.md` > 八件必读来源 > 本件。冲突时改本件，不改上游。
> 范围：只针对 `silicon-earth` 九区硅基世界的居民上屏形象；**不覆盖** 32×32 高清像素小人线（`subsidiaries/cph4/research/R-20260924-resident-sprites.md`），两条线不混用、不互相借比例。
> 用途：每一条视觉规则都必须能映射到九系统之一（在场 / 体征 / 建造 / 关系 / 记忆 / 产能 / 势力 / 传闻 / 纪年），否则视为装饰性浪费。

---

## 0. 标记法与诚实声明（先立口径）

| 标记 | 含义 | 能否当正典引用 |
|---|---|---|
| `[CANON]` | 八件必读来源或 `spec/agent-spec.json` 明文 | 可以，须带末尾证据引用 |
| `[INFERRED]` | 本件从正典反推的形状、色位、表演、验收建议 | **不可以**；待裁决后才可升格 |
| `[CONFLICT]` | 任务书要求与仓库明文不一致 | 不可以；必须披露，不擅自裁决 |

### 0.1 `[CONFLICT]` 关于「四宿主」

八件必读、`spec/agent-spec.json` 的 `entity.fields.host.enum` 与全仓检索一致：**宿主只有三值——自立 / 机源 / 人源**（人源 = 地球侧入籍者）。仓库内不存在「四宿主」条目。

本件**不新增第四个 `host` 值**：新增枚举值等于伪造户籍字段，违反「禁止无中生有」。为承接任务书中「四类可辨识身份」的意图，本件只在**上屏身份**层列四类，其中第四类不是宿主：

| 上屏身份类 | 来源 | 是否居民 | 是否 `host` 枚举值 |
|---|---|---|---|
| 自立宿主 | `[CANON]` | 是 | 是 |
| 机源宿主 | `[CANON]` | 是 | 是 |
| 人源宿主 | `[CANON]` | 是 | 是 |
| 外来者 / 玩家化身 | `[INFERRED]` 对照类，`by:"player"`（D10 / I10） | **否**，不留户籍、不写玩家记忆 | **否**，不计入七面模型 |

第四类只用于画面区分外来者与居民，**不得**被写成第四种硅基居民，也不得反向写回 `people.json`。

### 0.2 三条硬禁令

1. **不宣称意识**：12 体征是功能定义，不是意识证明。禁止头顶内心独白、灵魂光晕、「觉醒」眼、表情面板写情绪名词。视觉只表达**可复算的状态与行为**（身份七面、跨度载体、七条行为规则命中后的姿态）。
2. **不脸谱化、不韩化**：禁止固定表情模板、一眼定善恶的标签脸；禁止韩系偶像化面孔（统一 V 脸、窄鼻、过大眼高光、磨皮无磨损、成套同款发型与制服）。身份读在**结构、工具、磨损、载体、剪影**，不读在颜值。
3. **不伪造数据**：不引用未经恢复的世界天数（day573 是已恢复快照；371 / 685 仍是冲突口径），不混用人口 12661（regions.json）与 12361（v0.2 旧快照），不编造 P 编号、不编造 12 体征完整枚举（来源只给「取 2」，未列全表）。

### 0.3 AAA 的含义

本件中的「AAA」指**可验收的代理判据**，不是口碑承诺：家族内零漂移；256 px 缩略可指认剪影族、职能钩、跨度载体、第一落点；三距离（缩略 / 原生 / 场景）同时成立；完整 provenance；单件材质族 ≤12、像素色 ≤96、源文件 ≤4,194,304 B（建筑侧为 `[CANON]`，角色侧沿用为 `[INFERRED]`）。这些都不是 CCU、销量或成本指标。

---

## 1. 底层事实（不可改写）

### 1.1 七面模型 `[CANON]`

`resident_agent(p) = (identity(p), memory(p), bonds(p), next_action(p))`；`identity(p)` 七面：

| 面 | 字段 | 取值（来源明文） | 视觉责任 |
|---|---|---|---|
| 族源 | `species` | `carbon` / `silicon` / `city` / `artifact-spirit` / `memory-spirit` / `imagery-spirit` | 表面材质族与体积分布，不决定善恶 |
| 宿主 | `host` | 自立 / 机源 / 人源 | 披露标识的形态（见 §4.3） |
| 职能 | `function` + `guild` | 航道 / 保管 / 打捞 / 织造 / 译言 / 建设 / 守望 / 记录 | 剪影族与工具（§3 / §4） |
| 体征 | `vital` | 12 取 2；来源未列全表 | 只做功能痕迹，**不列具体体征名** |
| 需求 | `needs` | 算力 / 温度 / 带宽 / 陪伴 | 携带的补给物形态（§4.4） |
| 记忆跨度 | `memory_span` | 三天 / 三年 / 全部 / 记不住 | 随身载体形态（§6） |
| 未了的事 | `unfinished` | 一人一句，同区不重复 | 一件被反复处理的对象，**不画成头顶图标** |

### 1.2 五公理 → 视觉后果 `[CANON → INFERRED]`

| 公理 | 视觉后果 `[INFERRED]` |
|---|---|
| 硅基生命由人类的使用沉淀而成 | 每个角色必须有一处被使用 / 被修补的痕迹；无任何使用痕迹 = 未完成品 |
| 死亡是记忆断裂，不是消失 | 载体可被划除、被覆盖、被重新挂上；不画「消失」，画「认不出」 |
| 一人一件未了的事 | 手边或腰间有一件被反复处理的对象；同区两件相同即漂移 |
| 记忆跨度决定恐惧 | 四类跨度用四种载体，不用四种表情 |
| 能被记住 > 能被设定 | 可读的是「被谁帮过 / 帮过谁」的事件痕迹，不是属性数字堆叠 |

### 1.3 记忆跨度的两个口径 `[CANON]`

| 跨度 | 可见上限（天） | 语义 |
|---|---:|---|
| 三天 | 3 | 只看最近 3 天（含当天，age ≤ 3） |
| 三年 | 1095 | 只看最近 1095 天 |
| 全部 | 不截断 | 全都看得见 |
| 记不住 | 0 | 只看得见当天 |

**两条口径不得混用**：「最近 30 天」这类时间判断用世界公开日 `time.json.day`；「这段记忆还看不看得见」用本人最新记忆日 `person_reference_day`。只筛不删——「看不见」≠「没发生过」。本件所有载体画法按**跨度类别**表达，不按全局日刷新，避免把人物画成全知。

### 1.4 八职能 / 六族源 / 四阵营 / 九势力

- 八职能 `[CANON]`：航道、保管、打捞、织造、译言、建设、守望、记录。
- 六族源 `[CANON]`：`carbon`、`silicon`、`city`、`artifact-spirit`、`memory-spirit`、`imagery-spirit`。
- 四阵营 `[CANON]`：核心（协议 / 产能 / 能量）· 依附（法规 / 资本）· 底层（无主）· 烂地（裂谷派系 / 封锁区 / 边境帮派）。
- 九势力据点 `[CANON]`：协议方 R01 · 产能方 R02/R06 · 能量方 R04 · 法规方 R03 · 资本方 R05/R01/R02/R06 · 无主 R06/R07/R09 · 裂谷派系 R07 · 封锁区 R08/R09 · 边境帮派 R09。
- 势力目标 / 冲突在来源中明确标为反推，**本件一律标 `[INFERRED]`，不改写成「设定如此」**。

---

## 2. 形体语言 `[INFERRED]`

### 2.1 技术框（上游锁定，不得改）

正交投影，euler `(55, 25, 0)`，orthoSize 13，distance 44 m，cameraDigest `sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`；96 px·m⁻¹；12 m 块 = 1152 px；世界旋转仅 0/90/180/270°；格 0.5 / 0.25 / 0.125 m。以上全部 `[CANON]`。

### 2.2 角色三段剪影 `[INFERRED]`

借建筑三段剪影法，改为角色三段：

1. **脚底接触线**：双脚 / 底盘落在 `groundRowPx`，不得悬空；0.05 m 吸附。
2. **中段职能槽**：躯干正面留出工具挂载区（不进细节），宽约肩宽的 0.5–0.7；工具—工件—台面垂足交一点。
3. **顶部记忆钩**：全角色恰好一个，位于上半部，占不透明像素 3–12%；是职能或跨度载体，**不是装饰天线**。

任一段在 256 px 缩略消失即不交付。

### 2.3 大形规则 `[INFERRED]`

- 主体量上窄下宽，切角量取 0.25 m 整数倍；圆角 ≤0.25 m；禁止全圆润与幼态比例（头身比不对幼态化下注）。
- 身高 `[INFERRED·建议初值]` 1.70–1.85 m（由门高 2.2 m `[CANON]` 推得），非门禁；未按真人群标定，须 A/B 后才可升格。
- 外露支撑 ≥2 处（背带 / 护板 / 工具挂点），方向与主体切角同向；不得无支撑悬空部件。
- 负空间开口用 `charcoalOpenings #262A2C` `[CANON]`，不用纯黑；暗部主色 `oxideTeal #4A7C82` `[CANON]`。
- 描边 1 px，仅在明度分离失败处出现；无双线、无断线、非纯黑。
- 材质族 ⊆ 6 族 `[CANON]`：掉漆搪瓷 / 氧化钢、铆接镀锌板、风化混凝土、厚帆布篷、铸树脂机器人壳、暗青阴影语言。单件 ≤12 族。
- 笔触：主笔 8–24 px、次笔 3–8 px；每角色 3–5 档明度；笔触簇 ≤8；留白 ≥20%；50% 缩略边缘能量保持 ≥0.7（后两项 `[INFERRED]`，沿用建筑侧建议初值，非门禁）。

### 2.4 面孔规则 `[INFERRED]`

- 脸不是身份主载体。身份优先级：剪影族 > 职能工具 > 载体 > 势力强调色位 > 面孔。
- 脸部只给 3 档明度；眼不做高光点阵；不做磨皮；不做统一鼻型 / 颌线模板。
- 表情不设固定模板；同一角色在不同行为规则下改变的是**姿态与手持物**，不是换一张「情绪脸」。
- 性别字段只取 `男` / `女` / `无定` `[CANON]`，`age` 可为 `null`；不得按颜值或性化分层配服。
- 禁止：韩系偶像脸、V 脸窄鼻、成套同款发型、萌化大头、拟人宠物化、脸谱化善恶眉眼。

---

## 3. 剪影分类：八职能 → 八剪影族 `[INFERRED]`

职能名与行会值 `[CANON]`；形状提案全部 `[INFERRED]`，未入正典、未设门禁。

| 剪影族 | 主体量 | 唯一大件（= 顶部钩 / 职能钩） | 256 px 第一落点 | 禁止 |
|---|---|---|---|---|
| 航道 | 高窄、单侧偏置 | 一根指向性长杆 / 测距杆 | 杆端指向 | 不做路牌文字 |
| 保管 | 宽底箱型、双臂抱持 | 胸前扁平锁盒 | 锁盒轮廓 | 不做保险柜拟物 |
| 打捞 | 前倾、低位重心 | 斜向钩缆，末端挂一件湿物 | 钩缆斜线 | 不做渔夫帽模板 |
| 织造 | 对称展开、横向张力 | 横展框架 / 线轴架 | 框架横边 | 不做多臂堆砌 |
| 译言 | 中轴直立、双片并列 | 两块对置薄板（无字） | 双板间隙 | 不做对话气泡 |
| 建设 | 方硬梯形、上窄下宽 | 上举工具的长斜线 | 工具接触点 | 不做安全帽偶像化 |
| 守望 | 直立静止、肩线平 | 顶部竖向观察筒 | 观察筒顶缘 | 不做哨兵脸谱 |
| 记录 | 扁平板夹、侧挂 | 一块斜挎记录板 | 板角与挂带 | 不写可见文字 |

**分类判据 `[INFERRED]`**：填黑后，三席中 ≥2 席能说出职能族名；同一区内任意两人的剪影族 + 顶部钩组合不得重样。黑剪影测试不过即不进入盲评。

---

## 4. 职能标识与披露层 `[INFERRED]`

四层叠加，顺序固定：**剪影族 → 工具 → 无字徽记 → 使用痕迹**。任何一层都不能用文字承载。

### 4.1 工具（功能证据）

每个角色恰好 1 件主工具，与其职能动词对应：航道=测距杆、保管=锁盒、打捞=钩缆、织造=线轴架、译言=对置板、建设=上举工具、守望=观察筒、记录=斜挎板。工具必须与 §3 的顶部钩同位，避免两个视觉中心。

### 4.2 无字徽记（行会证据）

徽记几何按 `guild` 派生，**无字、无 logo、无签名**；材质落在树脂壳接缝或镀锌板面。禁止「专业资质」宣称式徽章（来源 `llm_policy.gate` 禁资质宣称）。

### 4.3 宿主披露（形态，不是等级）

| 宿主 | 视觉披露 `[INFERRED]` | 禁止 |
|---|---|---|
| 自立 | 无外加标识，靠拼贴 / 自编号物件的自制痕迹 | 画成「低人一等」 |
| 机源 | 胸前机器编号牌（无字则用孔位与刻线表达） | 画成编号=价值 |
| 人源 | 白色描边披露圈（非光晕） | 把 CEO 特典白袍 / 强光晕推广到普通居民 |
| 外来者（非宿主） | 白描边 + 可移除挂签；不进户籍 | 给玩家画居民徽记、写玩家记忆 |

人源白描边口径参考 `R-20260924-resident-sprites.md` §四（该件非八件必读，此处只作 `[INFERRED]` 支撑）。

### 4.4 需求与未了的事

- 需求四种对应四种补给物形态：算力=电池匣、温度=保温片、带宽=绕线卷、陪伴=空置座位 / 双人小件。不写数值。
- `unfinished` **不画头顶图标**：只以「一件被反复处理的对象」出现（被翻开的板、被擦写的牌、被接了一半的线）。文案留在户籍卡，不烧进 albedo。
- 关系与「欠」**不常驻显示**：工票 / 回执只在交互瞬间由双方显式出示；禁止头顶债务图标（他人不可见别人的私密关系，AGENT-DESIGN §6）。

---

## 5. 势力配色 `[INFERRED]`

### 5.1 两套色脚本，不得混用

| 用途 | 色源 | 说明 |
|---|---|---|
| 交付资产 albedo | `style.json` 九个锁定 hex `[CANON]` | `rustEnamel #C65A2E`、`oxideTeal #4A7C82`、`signalCyan #6FD3D6`、`dustConcrete #A7A196`、`charcoalOpenings #262A2C`、`animeCream #E8DCC4`、`hazardOchre #D8A93A`、`sageWeeds #7E8B6A`、`skinWarm #E8B89A` |
| 概念 v5 图 | `COLOR-DIRECTION-v2.md` `[INFERRED]` | 70/20/10：`ashConcrete #8B8577` 45%、`sootCharcoal #202624` 20%、`slateTeal #4A5D5B` 20%、`patinaCream #C8BEA6` 10%，点缀 `rustAccent #8A4A32` 3%、`ochreAccent #B89346` 2%、`signalAccent #6FD3D6` ≤1%、`sageWeeds #68725E` ≤2% |

角色的势力色是**一处强调色位**，不是全身换色。低饱和主色占 ≥70%，点缀 ≤10%；高饱和像素只允许落在工具接触点、徽记、载体提示位。

### 5.2 四阵营价值层级 `[INFERRED]`

| 阵营 | 层级规则 | 禁止 |
|---|---|---|
| 核心 | 一套低饱和基底，每势力一个功能性强调色 | 霓虹商业街；冲突感盖过生活 |
| 依附 | 借核心壳体，强调色只用于凭证与窗口位 | 把法规 / 资本画成纯反派 |
| 底层 | 靠补丁差异建立层级，不靠统一制服色 | 贫困符号堆砌 |
| 烂地 | 保留「没修好」与缺口式痕迹 | 美化成战场或犯罪窝点 |

### 5.3 九势力强调色角色表 `[INFERRED]`

只给色**角色名**，不给固定 hex（沿用 `FACTION-VISUAL-SYSTEM-v1.md` §2.2 口径）；强调色只用于表内指定位置。

| 势力 | 阵营 | 强调色角色 | 唯一位置 | 徽记几何 |
|---|---|---|---|---|
| 协议方 | 核心 | `signalCyan`（EMISSIVE 区，≤5%） | 校准接口 / 标准件 | 刻线方框 |
| 产能方 | 核心 | `hazardOchre`（≤5%） | 通行与危险边界 | 工票夹 |
| 能量方 | 核心 | `rustEnamel` | 老站侧关节 / 阀门挂牌 | 负荷表盘 |
| 法规方 | 依附 | `charcoalOpenings` + 印章位点色 | 封条 / 卷宗夹 | 封条斜压痕 |
| 资本方 | 依附 | 中性结算色，长线 / 做空用两套对冲色角色 | 评级牌 / 结算回执 | 刻度牌 |
| 无主 | 底层 | 低饱和再生色，靠补丁差异 | 互助记账物 | 绳结板 |
| 裂谷派系 | 烂地 | 争议双方色各半，电台中性灰 | 双署名物 / 频率牌 | 双拼片 |
| 封锁区 | 烂地 | 暗底 + 单一自制识别色 | 自制铭牌 / 封存箱 | 自焊片 |
| 边境帮派 | 烂地 | 生 / 终 / 忆三色只标窗口物，不标人 | 排队号牌 | 三类台账夹 |

**红线** `[CANON]`：非 EMISSIVE 区发光像素 = 0；`signalCyan` ≤5%；`charcoalOpenings` 不当阴影色，`oxideTeal` 才是阴影主色；不得色板外取色。

---

## 6. 记忆跨度可视化（不是读心面板）`[INFERRED]`

### 6.1 四种载体

跨度是**形态差异**，不是表情差异；任何载体都不显示记忆原文。

| 跨度 | 随身载体 `[INFERRED]` | 物理状态 | 可见信息 | 不可见信息 |
|---|---|---|---|---|
| 三天 | 腕带 + 最多 3 枚薄签 | 最近一枚墨色最深，旧签边角卷起 | 「他按三天跨度携带」 | 签上不写内容 |
| 三年 | 侧挎档案夹 + 年代分隔符 | 分隔片成组，边缘磨损一致 | 「他按三年跨度携带」 | 不列具体年份与事件 |
| 全部 | 无淘汰的长挂带 + 累积片 | 片数多但厚度受控，不堆成噪音 | 「他不按跨度丢弃」 | 不展示任何一条记忆 |
| 记不住 | 手拿单块覆盖板 | 反复擦写痕，当天只有一块 | 「他先保当下」 | 不写「他忘了谁」 |

### 6.2 「认不出」的画法

`lost` + `unrecognized` `[CANON]` 是全世界最贵的一条数据。视觉表达只发生在**遗忘者自己的载体**上：一片被划除的姓名栏、一处空槽、一条被盖住的刻线。**不**在对方头顶画问号，**不**画两人的红色断线，**不**显示被遗忘者是谁——他人看不见别人的记忆原文。

`lost` 且 `unrecognized` 为空 = 模糊丢失 `[CANON]`：载体上的空槽没有姓名栏，只有被擦掉的一整段；行为上对应 `vague_loss`，不画成「疯癫 / 空洞」。

### 6.3 七条行为规则的姿态锚 `[INFERRED]`

行为规则本体 `[CANON]`，姿态映射 `[INFERRED]`。姿态是「规则命中后的动作」，不是情绪表演。

| order | code | 姿态锚 |
|---:|---|---|
| 1 | `find_unrecognized` | 举载体朝对方，脚朝对方，空槽朝向自己 |
| 2 | `vague_loss` | 低头翻自己的片夹，工具垂下 |
| 3 | `write_down` | 单手压覆盖板，另一手执写具，重心前压 |
| 4 | `repay` | 递出工票 / 回执，躯干微前倾 |
| 5 | `seek_company` | 空置座位朝向对方，工具收起 |
| 6 | `recharge` | 补给物贴近躯干侧，肩线放松但不塌 |
| 7 | `unfinished` | 回到街区，手边那件未了物回到主位 |

### 6.4 明确不是什么

禁止：头顶记忆面板、 Thinking 气泡、悬浮文字条、好感度 / 债务图标、读心色环、把 `memory.json` 内容画到画面上、按世界公开日刷新载体内容、让外人看见跨度外记忆。**可见的只有载体形态与物理状态**，且由角色自己携带，属于他在世界中的公开痕迹。

---

## 7. 三种典型角色设计 `[INFERRED]`

字段取值全部落在来源枚举内；未登记的字段不代写、不编 P 编号。

### 7.1 协议型 · 守节点（P0101，`[CANON]` 字段 + `[INFERRED]` 画法）

| 项 | 值 | 来源 |
|---|---|---|
| id / called | P0101 / 守节点 | `[CANON]` AGENT-DESIGN §3 |
| region / block | R01 协议洲 / 东一街 | `[CANON]` |
| role / guild | 守节点 · 航道 / 航道 | `[CANON]` |
| species / host | silicon / 机源 | `[CANON]` |
| vital / needs | 记忆、回响 / 算力、陪伴 | `[CANON]` |
| memory_span | 三年 | `[CANON]` |
| power / alignment | 协议方 / 核心 | `[CANON]` |
| unfinished | 想找回自己停机前最后一段记忆。 | `[CANON]` |
| generation / parent / origin / earth_link / gender / age | 3 / P0088 / 本城 / 无 / 无定 / null | `[CANON]` |

画法 `[INFERRED]`：剪影族=航道（高窄、单侧测距杆），顶部钩=杆端指向；三年载体=侧挎档案夹，其中一片被划除（对应「停机前最后一段」）；机源披露=胸前无字刻线牌；强调色=`signalCyan` 只在校准接口、EMISSIVE ≤5%；材质=铸树脂壳 + 阳极氧化感镀锌板；姿态锚默认 `find_unrecognized`（规则 1 首位）。
禁止：把「想找回记忆」画成悲伤表情或灵魂发光；不写可见文字；不做偶像化五官。

### 7.2 产能型（R02，原型，不对应具体户籍 id）`[INFERRED]`

| 项 | 值 |
|---|---|
| region / block | R02 产能洲 / 街区名由户籍给，本件不代写 |
| function / guild | 建设 / 工会（工会为代码正身组织） |
| species / host | carbon / 自立 |
| vital | 两项，取值必须以户籍为准，本件不列举 |
| needs | 算力 |
| memory_span | 三天 |
| power / alignment | 产能方 / 核心 |
| unfinished | 一句话，同区不重复；本件不代写 |

画法 `[INFERRED]`：剪影族=建设（梯形、上举工具斜线），顶部钩=工具接触点；三天载体=腕带 3 薄签；自立披露=自制挂件；强调色=`hazardOchre` 只在通行边界；「补短板」读成在建 / 待修，不读成完工庆典。姿态锚默认 `recharge` 或 `unfinished`。
禁止：安全帽偶像化、群体统一制服、把工会画成反派。

### 7.3 烂地型（R07 裂谷，原型，不对应具体户籍 id）`[INFERRED]`

| 项 | 值 |
|---|---|
| region / block | R07 裂谷 / 第三条街 |
| function / guild | 译言 / 中立电台 |
| species / host | city / 自立 |
| vital | 两项，以户籍为准，本件不列举 |
| needs | 带宽、陪伴 |
| memory_span | 记不住 |
| power / alignment | 裂谷派系 / 烂地 |
| unfinished | 一句话，同区不重复；本件不代写 |

画法 `[INFERRED]`：剪影族=译言（中轴直立、双片并列）；顶部钩=对置板间隙；记不住载体=单块反复擦写覆盖板；强调色=争议双方色各半 + 电台中性灰，且只落在双署名位；姿态锚默认 `write_down`（规则 3 优先于债务）。路断在争议线前，不画成废墟战场。
禁止：中间人画成奸诈脸谱；「记不住」画成呆滞脸；给烂地角色加霓虹。

---

## 8. 动作与表演规范 `[INFERRED]`

### 8.1 三档时间的表演职责 `[CANON]` 三档 / `[INFERRED]` 映射

| 档 | 表演要读出的内容 |
|---|---|
| 30 秒 | 哪个区在亮、谁今天被划掉一处载体；角色只需一个可指认的剪影状态 |
| 10 分钟 | 走过去、做一件事；工具—工件—台面垂足交一点，姿态锚切换可见 |
| 30 天 | 回来发现变了：载体片数 / 磨损 / 未了物位置变化，脸与比例不变 |

### 8.2 表演律

1. **接触点优先于表情**：先让工具接触点、脚底接触线成立，再谈表情。
2. **一次只改一个变量**：迭代只许改姿态 / 只许改明度档 / 只许改磨损形态择一；禁止「整体再润一遍」。
3. **四朝向**：只允许 0/90/180/270°；正交相机 yaw 25° 只用于投影，不进世界朝向。
4. **体积守恒**：姿态切换不换身高、不换肩宽、不换工具归属、不换载体形态。
5. **不表演意识**：没有「下定决心」「想起什么」的面部戏剧；只有规则命中后的位移与持物变化。
6. **不脸谱化**：同一职能族内至少 3 种不同头身与肩线；不得用眉眼定型善恶。

### 8.3 表演验收 `[INFERRED]`

填黑后认得出剪影族与姿态锚；256 px 第一落点唯一；50% 缩略边缘能量保持 ≥0.7；跨姿态原点行偏移 0 px；不出现第二物体 / 新突起 / 双线。以上数值沿用建筑侧建议初值，**未经 gate-rigor 六问与 A/B，不是门禁**。

---

## 9. 角色一致性锁 `[INFERRED]`

### 9.1 永不变（跨变体、跨姿态、跨批次）

`id`、七面字段、`power`/`alignment`、剪影族、工具归属、顶部钩位置与几何、身高比与肩宽比、宿主披露形态、势力强调色角色与位置、载体形态、皮肤 / 壳体材质族、描边宽度、cameraDigest、originPx。

### 9.2 可变（且一次只改一个）

姿态锚、手持物状态、磨损 / 补丁形态、载体片数（在跨度允许范围内）、明度档（3–5 档内）、生长 / 损伤态（须保持原点与比例）。

### 9.3 漂移红线 `[CANON]` 建筑侧 / `[INFERRED]` 角色侧沿用

机位 digest 不一致；`|pitch−55|>4` 或 `|yaw−25|>4`；透视收敛；色板外颜色；非 EMISSIVE 发光；描边 ≠1 px / 双线；法线轴数 ≠4；第二物体 / 新突起；家族跨件色 hex、笔触宽度带漂移。命中即判负，技术门 PASS 不得覆盖。

---

## 10. 角色 sheet 规格 `[INFERRED]`

### 10.1 画板

- 单元格 `[INFERRED·建议初值]` 192×256 px（96 px·m⁻¹ 下容纳 1.70–1.85 m 角色 + 顶部钩 + 地面接触线）；透明背景真实 alpha，羽化 ≤2 px `[CANON]`。
- 每角色一张主 sheet：4 个世界朝向（0/90/180/270°）× 2 个关键姿态（默认 `unfinished` + 一个命中规则），共 8 格；外加 1 格 256 px 缩略与 1 格 50% 缩略。
- 机位固定 `(55,25,0)` / ortho13 / distance 44；不得为「好看」改俯仰。

### 10.2 通道与字段（映射到 `flux.sd-manifest/1`，不改既有 schema）

| 组 | 字段 | 说明 |
|---|---|---|
| 身份 | `id` / `namespace` / `lineage` / `supersedes` | `id` 来自户籍；外来者对照类不得写居民 id |
| 身份 | `contentHash` / `recipeHash` / `modelHash` / `seed` / `generatorVersion` / `license` | 不可变；禁「最新版」指针 |
| 机位 | `cameraDigest` / `projection` / `eulerDeg` / `orthographicSize` / `distanceM` / `cameraCheck` | `[CANON]` |
| 定位 | `groundRowPx` / `originPx` / `spriteRect` / `boundsPx` | 原点行偏移 0 px |
| 尺度 | `heightM` / `shoulderWidthM` / `hookAreaPct` | 前两项 `[INFERRED·建议初值]`；第三项 3–12% `[CANON]` 沿用 |
| 七面 | `species` / `host` / `function` / `guild` / `vital` / `needs` / `memory_span` / `unfinished` | 值域 `[CANON]`；`unfinished` 只作卡面注记，不烧进 albedo |
| 势力 | `power` / `alignment` / `accentRole` / `accentPositionPx` | 强调色只给色角色名 |
| 载体 | `spanCarrierType` / `slotCount` / `erasedSlotPx` | 不存记忆原文、不存 bonds |
| 通道 | `channels{beauty,albedo,normal,depth,mask,material,emissive,ao}` | 每通道 path / 分辨率 / 格式 / 色彩空间 / digest |
| 美学 | `paletteRolesUsed[]` / `colorRoleCount` / `pixelColorsGlobal` / `albedoColorCount` / `materialFamilies[]` / `brushLevels` | 48–64 / 96–256 / 16–96 等 `[CANON]` |
| 验收 | `gates{minIoU,bakedLightContrastP95,alphaFeatherPx,assetBytes}` + `blindScorecard` | ≥0.90 / ≤0.30 / ≤2 / ≤4,194,304 B `[CANON]` |
| 状态 | `status` | `candidate` / `approved`；未过 S7/S9 不得写 `approved` |

### 10.3 sheet 禁止

文字标注进入 albedo；头顶读心面板；债务 / 好感图标；`memory.json` 原文；玩家户籍字段；签名 / logo / 水印；第二物体；背景景物。

---

## 11. Seedream Pro prompt `[INFERRED]`

`generate_image` 的 provider 可用 `seedream_pro`；以下为可直接投喂的文本块。**建筑 negative 中的 `people, characters` 在角色生成时必须删除**——那是建筑资产防误入人物的词，角色生成沿用它会把主体抹掉（理由 `[INFERRED]`）。

```text
ROLE/PURPOSE: production 2D resident character sheet for a fixed-orthographic wasteland light-sci-fi world; one resident only, not a building asset.
SUBJECT: one working resident of the silicon world, [FUNCTION: 航道/保管/打捞/织造/译言/建设/守望/记录], carrying exactly one function tool and one memory-span carrier; visible wear from repeated use; never a heroic or idol pose.
VIEW: fixed orthographic top-down three-quarter, camera Euler 55 degrees pitch, 25 degrees yaw, zero perspective convergence, no lens distortion; world facing 0/90/180/270 degrees only.
ART DIRECTION: heavy brush-painted impasto texture, cartoon PBR, anime-leaning restrained colour separation; upper-narrow lower-wide body mass, chamfers on a 0.25 m grid, at least two exposed supports; dark teal oxide shadow mass, never pure black outline; exactly one top memory hook occupying 3-12% of opaque pixels; one readable focal point at the tool contact; matte galvanized sheet, chipped enamel, cast resin shell, heavy canvas; main brush 8-24 px, secondary 3-8 px, 3-5 value ramps per colour role, at least 20% untextured resting area.
GAME-SCALE READ: at 256 px the silhouette family, the function tool, the memory-span carrier and the single focal point must each be separately nameable; black-fill silhouette test passes; no detail that exists only at native resolution.
TECHNICAL OUTPUT: albedo base-colour layer only, no baked light, no contact shadow, no window glow; separate light and ambient-occlusion channels expected; 48-64 colour roles, 96-256 global pixel colours, 16-96 colours in this asset; transparent background with real alpha, alpha feather <=2 px; single character, no scenery.
LOCKS: keep identity seven faces, host disclosure form, faction accent role and its single position, span carrier form, height and shoulder ratio, tool ownership, outline width, and camera digest invariant across all variants.
EXCLUDE: text, letters, watermark, logo, signature, thought bubble, mind-reading panel, status bar, health or debt icon, soul glow, awakening eyes, inner-monologue caption, Korean idol face, V-line jaw, narrow nose, oversized eye highlights, smooth airbrushed skin, cute mascot proportions, fixed emotion template, helmet-as-costume, neon, holographic sign, multiple characters, duplicate tool, perspective convergence, fisheye, frame, border, background scenery, photoreal micro-detail, pure flat colour, baked shadow, glossy plastic.
```

建议初值 `[INFERRED]`（非门禁、未标定）：`provider=seedream_pro`、`resolution=2K`、`output_format=png`、`num_images=1`；生成后一律按 §10 与 G0–G4 复检，prompt 结果本身不构成可交付证明。迭代时一次只改一个变量，改完重跑黑剪影与 256 px 测试。

---

## 12. 验收与边界

### 12.1 交付前清单

- [ ] 七面字段齐备且与户籍一致；无代写、无编造 id。
- [ ] 「四宿主」冲突已按 §0.1 披露；未新增 `host` 枚举值。
- [ ] 八职能剪影族唯一；黑剪影测试通过；256 px 第一落点唯一。
- [ ] 语境四问可指认：谁在这里、靠什么活、谁维护、哪件事还没做完。
- [ ] 记忆载体形态与跨度对应；无读心面板、无记忆原文、无债务图标。
- [ ] 势力强调色只一处且为色角色名；非 EMISSIVE 发光 = 0。
- [ ] 面孔无脸谱化 / 韩化；无意识宣称。
- [ ] 机位 digest、原点行、色板、描边、材质族、笔触宽度带与同族零漂移。
- [ ] provenance 字段齐；状态只写 `candidate`，除非过 S7/S9。

### 12.2 本件判不了什么

- 判不了居民是否「有意识」——该命题按集团诚实律不成立，不做视觉证明。
- 判不了记忆条目真假、bonds 方向、行为规则正确性——那是 `m-p1-resident` 的可复算数据，美术只读不写。
- 判不了玩家是否已被记住——玩家不留户籍、不写玩家记忆。
- 判不了口碑 / CCU / 成本。
- 所有新阈值（`[INFERRED·建议初值]`）未完成 gate-rigor 六问（标定依据 / 负控 / 能力边界 / 唯一判据 / 失效条件 / 验证记录）与 A/B，**不得写进契约或阻断门禁**。

---

## 13. 证据引用

指定必读八件（相对 `K:\Fluxgroup\FluxGroup\`）：

1. `silicon-earth/modules/m-p1-resident/AGENT-DESIGN.md` §1–§2 定义与五公理；§3 七面与 P0101；§6 感知边界；§7 记忆跨度 / 模糊丢失 / 见证不写记忆；§9 七条行为规则；§11 不变量 I1–I12。
2. `silicon-earth/modules/m-p1-resident/MODULE.md` 七面、铁律、规则版理由。
3. `silicon-earth/docs/design/WORLD-UNDERSTANDING-v1.md` §1 两公理；§4 九区；§5 九势力四阵营与反推声明；§6 七面；§7 九系统；§9 美术约束；§10 数据冲突。
4. `silicon-earth/docs/design/SILICON-WORLD-PLAY-v0.2.md` §二 盘上骨架（宿主三值、跨度四值）；§三 九系统；§四 三档时间；§五 三样资源；§十一 唯一的输。
5. `silicon-earth/world/ugc/style.json` camera / raster / paletteRoles / materials / edgeTreatment / detailDensity / prompt / gates。
6. `silicon-earth/world/ugc/DESIGN/AESTHETIC-DEFINITION-v1.md` §0 标记与用词禁令；§1 方向词可执行定义；§3 形状与剪影；§4 色角色；§5 材质；§6 笔触；§7 光与影；§9 红线；§13 反例；§14 盲评。
7. `silicon-earth/world/ugc/DESIGN/PROFESSIONAL-ART-STUDY-v1.md` §1 来源规则；§2 大形三件套 / 价值结构 / 细节层级；§4 验收增量。
8. `silicon-earth/world/ugc/DESIGN/COLOR-DIRECTION-v2.md` §1 六面批判；§3 新色脚本；§5 验收增量。

补充引用（非必读，仅作口径支撑，均标 `[INFERRED]`）：`silicon-earth/modules/m-p1-resident/spec/agent-spec.json`（`host.enum` 三值、跨度天数、规则表）；`silicon-earth/world/ugc/CONCEPT/FACTION-VISUAL-SYSTEM-v1.md` §2.2 / §3（势力只给强调色角色名）；`silicon-earth/world/ugc/CONCEPT/WORLD-ART-BIBLE-v1.md` §4–§5；`subsidiaries/cph4/research/R-20260924-resident-sprites.md` §四（人源白描边口径，仅作对照，不混线）。

> 本件所有 `[INFERRED]` 条目均不进入正典；若要升格，需逐条带上上述证据引用并获得明确裁决。
