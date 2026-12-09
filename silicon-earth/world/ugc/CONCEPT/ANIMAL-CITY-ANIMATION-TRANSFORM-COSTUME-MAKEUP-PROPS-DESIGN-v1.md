# 动物都市方法改造硅基世界：服化道与设计感 v1

> 2026-12-06 · 用户追加令：研究服化道、设计感，结合硅基世界。
> 只迁移方法；不照搬角色、妆容、服装、道具、配色、口号或标志性物件。依据 `RESEARCH-ANIMAL-CITY-ANIMATION-CHARACTER-v1.md`、`RESEARCH-ANIMAL-CITY-ANIMATION-VISUAL-v1.md`、`RESEARCH-ANIMAL-CITY-ANIMATION-WORLD-v1.md` 与本工程 `WORLD-UNDERSTANDING-v1.md`、`RESIDENT-VISUAL-SYSTEM-v1.md`、`PROP-ARCH-KIT-v1.md`、`CANON-AUDIT-v1.md`。

## 0. 从动物都市学到的服化道总法

| 机制 | 动物都市事实 | 硅基世界改造 |
|---|---|---|
| 服装服务身体与职能 | 服装要落在“没有肩膀的动物”身上；配饰由角色功能和世界尺度推导 | 居民服装不是人类制服换皮，必须由`职能+行会+势力+宿主`四锚点决定；挂点/搭扣/接口按 0.125m 栅格 |
| 花纹是可设计图层 | 斑点比自然更清晰、边界更 purposeful；目标是三米外可读 | 硅基居民用氧化纹/掉漆边/补丁/关节磨痕做可设计图层，不用生物斑纹或人脸脸谱 |
| 表演优先于写实 | emotion first, realism second；clear silhouette = instant recognition | 角色先过黑剪影测试，再看表面细节；不做拟真毛发、不做韩化脸谱 |
| 主角用稀缺色跳出背景 | 冷环境用暖色主角；搭档用一小处同色呼应 | 每区主角用环境中稀缺的明度档或材质族；同行者只用一处小面积同标记呼应，禁止全身换色 |
| 材质诚实 | truth in materials：材料行为可信，造型仍可夸张 | 金属/混凝土/帆布/树脂/植物五族固定；光学行为可信，形体按体素与剪影夸张 |
| 道具是世界的证据 | 车辆和道具要和使用者一样多样；道具服务尺度与职业 | 每件手持物必须回答“谁用/怎么用/放哪里/坏了怎么修”，不得做装饰性摆件 |
| 设计感=受控矛盾 | 有机软化 + 历史分层 + 基础设施伪装；熟悉但动物化 | 每栋/每人只留一个大矛盾：方硬主体 + 唯一斜线/缺口/旧补丁；避免多焦点堆砌 |

## 1. 服装（Costume）改造

### 1.1 四锚点服装公式

```
服装 = 职能标识（谁在做什么）
     + 势力色位（为谁服务）
     + 宿主接口（靠什么维持：自立/机源/人源）
     + 未了之物（还差什么）
```

- 职能标识：航道/保管/打捞/织造/译言/建设/守望/记录，八职能各有一个无字几何标识位。
- 势力色位：只在肩侧、腕带、腰扣或背挂点出现一小块 `rustEnamel` / `hazardOchre` / `signalCyan`，不做全身阵营色。
- 宿主接口：机源有外露接口与散热片；人源有接触件但 `skinWarm` ≤3%；自立者用拼装搭扣。
- 未了之物：每人携带或佩戴一个与 `unfinished` 对应的小件（空挂槽牌、断齿、旧令牌、未装上的镜片）。

### 1.2 三种典型服装原型 [INFERRED]
1. **协议记录员**：直筒耐磨外壳，胸前无字刻度槽，腕部校准环，低饱和灰+一处 cyan 接口。
2. **产能工头**：厚帆布围裙+金属肩扣，腰间多尺度挂具，关节磨痕与工票夹；橙色只在小面积警示边。
3. **烂地中间人**：拼装外披，双侧不同材质，领口无字双署标记，随身携带可折叠电台片；不站队，不用阵营色。

禁止：任何原作角色服装轮廓、动物耳朵/尾巴拟真装、潮流化修身、韩式水光、可读文字、品牌 logo、全身第二色系。

## 2. 化妆 / 表面处理（Makeup）改造

硅基居民不画人类妆；“妆”是**表面处理层**：

| 表面层 | 可执行规则 | 用途 |
|---|---|---|
| 氧化色块 | `oxideTeal/slateTeal` 大色距硬边，不做空气刷渐变 | 像花纹一样被设计，三米外可读 |
| 掉漆边 | 0.03–0.08m 次笔触，只出现在关节/挂点/摩擦位 | 说明被使用，不随机撒点 |
| 积尘/草屑 | 只落接缝与朝上面，`sageWeeds` ≤2% | 时间痕迹，不是脏污堆叠 |
| EMISSIVE 提示 | `signalCyan` ≤1%，只在交互槽/徽记/记忆槽 | 非 EMISSIVE 区发光像素=0 |
| 补丁与封条 | 无字几何分割，补片与原件同框 | 记忆断裂、被找回、被清除的可视证据 |

判据：灰度下三档明度仍分离；表面纹理在 50% 缩略不丢；不做人脸明星脸谱；不宣称有意识/灵魂。

## 3. 道具（Props）改造

### 3.1 手持/佩戴道具四原则
1. **职能化**：道具必须服务八职能之一。
2. **多尺度可达**：把手、踏面、挂牌高度分档；小件在大件内设并行入口。
3. **制造下限**：小尺度物件的标准件偏大是可信细节，但不得引入微缩围栏梗。
4. **无字可追溯**：无文字；用形状/缺口/色位表示版本与归属。

### 3.2 道具清单 [INFERRED]
- 校准环、芯片匣、规格板（R01 协议）
- 吊具遥控器、工票夹、模块壳（R02 产能）
- 记忆令牌、档案托盘、封条片（R03 法规）
- 阀门牌、替班牌、暖灯芯罩（R04 能量）
- 评级片、结算扣、空置封条（R05 资本）
- 互助绳结、摊车挂杆、行会牌（R06 新洲）
- 桥锚扣、电台频率片、修路标（R07 裂谷）
- 自制焊件、封存箱、黑市暗扣（R08 封锁区）
- 通行牌、记忆闸片、队号扣（R09 边境）

禁止：原作道具造型、任何可读文字、纯装饰挂件、发光棒、赛博霓虹小件、品牌符号。

## 4. 设计感（Design Sense）改造

### 4.1 五条可检规则
1. **一个大矛盾**：方硬主体 + 唯一斜线/缺口/旧补丁；不做平均堆砌。
2. **三段剪影**：地面接触线 / 中段功能槽 / 顶部记忆钩，256px 仍可指认。
3. **价值三档**：亮 180–200、中 95–145、暗 35–70，暗不为黑；灰度下成立。
4. **留白 ≥20%**：功能槽与视觉休息区不被细节填满。
5. **历史层**：新件、旧件、补丁、工程伪装同框，显示“被改造过”。

### 4.2 与动物都市的关键差别
- 不用冷/暖分区法；我们用公共服务 + 记忆跨度决定区色。
- 不用物种体型阶梯；我们用 0.25m/0.125m 栅格与门洞/把手分级表达尺度。
- 不用类型片皮肤换梗；我们只换观察语法（阅读顺序/遮挡层数/留白比例），机位 digest 不变。
- 不用霓虹夜景；我们用低饱和灰炭 + 单点暖/冷提示，阴影为暗青。

## 5. Seedream Pro prompt 模板

```text
AAA game character costume and prop design sheet, premium restrained stylized 2.5D,
no text, no logos, no specific IP. One functional costume archetype and one handheld prop
for a silicon-earth resident. Costume derived from four anchors: function, faction colour
slot, host interface, unfinished object. Surface treated as designed oxidation blocks,
chipped edges, dust in joints, one signal-cyan interactive slot under 1 percent. Prop has
multi-scale reachable handle, manufacturing minimum, edge wear, no lettering. 70/20/10
palette ashConcrete #8B8577, sootCharcoal #202624, slateTeal #4A5D5B, patinaCream #C8BEA6,
tiny rust #8A4A32, ochre #B89346. Hard-edged selection-like material zones, brush edges,
three value bands readable in grayscale, dark teal shadow mass, no pure black, no neon,
no candy colours, no human celebrity face, no animal costume.
```

## 6. 验收
- 服装/道具能否指认职能、势力、未了之物？不能即退。
- 是否出现可读文字、IP 角色/服装/道具、霓虹、脸谱化？出现即退。
- 灰度三档是否分离、50% 缩略是否保留记忆钩？不保留即退。
- 是否仍遵守 70/20/10、EMISSIVE ≤1%、无光 albedo、正交 digest？任一不遵守即退。

本件为 `[INFERRED]` 改造规格，未改 `style.json` 或任何门禁；与技术研究报告合并后才作为最终 G-DESIGN 输入。
