# D2 概念设计 · 街角商店单体 v1（CORNER-SHOP-CONCEPT-v1）

> 日期：2026-12-06 · 席位：D2 概念设计席 · 交付性质：**设计文档 only**。不改代码、不改契约、不出图、不建 Work 包、不报验收通过。
> 对象：`silicon-earth/world/ugc/tools/voxel-kits.mjs` 中 `shop-corner` / `bld-shop-02`（`cornerShop()`，8×8m，anchor 0.8，12 个材质键）。
> 同族参照：`shop-repair` / `bld-repair-01`（`repairShop()`）与 `REVISION-20261205/ART-OPT-REPAIR-SHOP-20261205.md`。
>
> **权威链（数值只从这些文件抄，不从本文发明）**
> - `silicon-earth/CONTRACTS/art-world-v1.json`：55/25/0 正交、ortho13、dist44、96px/m、12m 块、0.25m 结构 / 0.125m 挂点 / 0.05m 标高、门 1.6×2.2m、路缘 0.15m、台阶容差 0.2m、世界朝向 0/90/180/270。
> - `silicon-earth/world/ugc/style.json`：cameraDigest `sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`、48–64 色角色 ×3–5 笔触档、单件 16–96 色、α 羽化 ≤2px、IoU ≥0.9、p95 自带光影 ≤0.3、≤4MB/件。
> - `silicon-earth/docs/WORLD-CLASS-BARS-v1.md` §3–§4：Work 不可变 / Placement 锁版 / Adoption 由世界写 effects；正交 55/25；50% 缩略可读；零假绿。
> - `REVISION-20261205/SCALE/Q1-CELSHADED-MATERIAL-BENCH.md`：AI 只交 albedo，depth/normal/ao/material/mask/emissive 程序化回写；材质分区与负面词分组。
> - `silicon-earth/world/ugc/contracts/{ugc-package,placement,adoption}.schema.json`、`REVISION-20261205/W2-ADOPTION-CHAIN.md`、`ENGINE-INTERFACE.md`：采用链字段与五类几何 / 四类占用。
>
> 状态标注：本文中的 `[锁]` = 上述权威已有；`[建议初值]` = 待 A/B 标定并按 gate-rigor 六问补正后才可立闸，**现在不得当门禁用**。

---

## 0 设计裁决：同族、不同记忆点

**保留同族**（一眼看去是同一条街的店）：8×8m 占地、12m 块内退 2m、台基—主体—平屋面—女儿墙的体积比、米白墙 / 氧化青绿 / 灰尘混凝土 / 深板岩开口的同一套色板角色、0.25m 结构 + 0.125m 挂点、96px/m 与固定机位。

**明确不继承的记忆点**：
1. 维修铺的**橘白条纹雨棚**（本件不设任何雨棚，连一片都不设）；
2. 维修铺的**机械臂 + 小机器人 + 齿轮徽章**（本件无机械臂、无人形、无圆徽章）；
3. 维修铺的**人字顶 / 双烟囱 / 屋顶风扇阵列**（本件平顶 + 单一水箱 + 单个天窗 + 一个小外机 + 一根静挂点梁）；
4. 现 `cornerShop()` 的**招牌带 + 7 组 `roofDark` 假字形**（本件基线资产零字形，招牌位只留**空白挂轨**，供 UGC 另挂作品）。

**本件唯一记忆钩（one memory hook）**：
> **「角眼」——南东角被 3 级 × 2 体素的阶梯斜切，切面上嵌贯穿两层的折线玻璃角窗；每段窗眉一条 1 体素高的青绿导光边，三段在屏幕上连成一道折线亮边。**

它靠**剪影 + 材质分区 + 一条受控自发光边**被记住，不靠文字、不靠条纹布、不靠附加机器。缩到 50%（576²）仍应第一眼看到角部缺口与折线亮边；缩到 256² 评审时第一落点应为角眼而非门或屋顶设备。

命名：`bld-shop-02` 沿用；内部钩名 `corner-eye`。建议 `role` 采用 `venue`（沿用 UGC 包 schema 枚举，不改契约）。

---

## 1 机位、栅格与坐标合同

| 项 | 值 | 状态 |
|---|---|---|
| 投影 / 机位 | 正交；Euler X=55° / Y=25° / Z=0°；ortho13；dist44 | `[锁]` |
| cameraDigest | `sha256:db601ffa…4336053a` | `[锁]`；任何 AI 条件必须绑 digest，不绑文档文字 |
| 采样 | 96 px/m；12m 块 = 1152²；源图 1152² RGBA8；PPU96 | `[锁]` |
| 块 / 占地 | 12m 块；单体 8×8m = 32×32 体素；块内退 2m（局部原点 = 块内 2000mm,2000mm） | `[锁]` + `[建议初值]`（退距为本件布局） |
| 结构格 | 0.25m = 250mm；坐标全部存整数毫米 | `[锁]` |
| 挂点 / 面层格 | 0.125m = 125mm；只用于导光边、门洞收口、挂钩、季节贴花，**不做承重体素** | `[锁]` |
| 标高 | 0.05m = 50mm；y=0 层顶 = 250mm | `[锁]` |
| 可见面口径 | 渲染器只画顶面与朝南（−z）面；yaw 25° 只作投影，不进世界朝向 | `[锁]`（voxel-kits 文件头） |
| 世界朝向 | 0 / 90 / 180 / 270；放置者可把角眼转向相机侧 | `[锁]` |

**坐标写法**：本文 `x/y/z` 为体素索引，`n 体素 = n×250mm`；挂点写 `n+½` 表示 `n×250+125mm`。例：门洞 `x=16..23` = 4000..6000mm（局部）。

---

## 2 体块设计（固定俯视下的角部可读性）

### 2.1 体积剖面（体素索引，局部原点 = 台基西南角）

| 层 | y 体素 | 标高 | 体块 | 材质 |
|---|---|---|---|---|
| 台基 | 0 | 0–250mm | x0..31, z0..31 全铺 | `stone` |
| 主体墙 | 1..17 | 250–4500mm | x1..30, z5..30，按 2.2 斜切规则削角 | `wall`，色差 `wallDark` 由 `(x*5+y*3)%13===0` 确定性给出 |
| 踢脚 / 橱窗台 | 1 | 250–500mm | x1..24, z=5 | `stoneDark` |
| 平屋面 | 18 | 4500–4750mm | x1..30, z5..30 | `roofDark` |
| 女儿墙 | 19 | 4750–5000mm | 屋面四周 1 体素；南面 z=5 保持连续，不遮角眼（投影验算见 2.4） | `wall` / `trim` 压顶 |

### 2.2 角眼斜切规则（本件的几何身份）

```
对 z = 5..8：保留墙体的 x 上限 xmax(z) = 24 + 2*(z-5)
              z=5 → x≤24；z=6 → x≤26；z=7 → x≤28；z=8 → x≤30（不削）
削去（每层）：z=5 的 x25..30、z=6 的 x27..30、z=7 的 x29..30
南向台阶立面（渲染器可见）位于：
  R1: z=6, x=25..26
  R2: z=7, x=27..28
  R3: z=8, x=29..30
```

- 每段台阶立面 **2 体素宽 = 500mm**，共 3 段；在 96px/m 下每段 48px，折线总跨度约 1.5m（144px），50% 缩略后仍有 72px 可读宽度 `[建议初值]`。
- 玻璃：三段 R 上 `y=2..16` 填 `glass`；夜变体同位置换 `glassLit`（EMISSIVE 集合内）。
- 框：`y=2 / 10 / 17` 横向 `metalDark` 压条，段间竖梃 `metal`；角眼上沿 `y=17` 一条 `trim` 收口。
- 导光边：每段 `y=11` 一整条 `sign`（共 6 体素、1.5m），**连续折线、零字形、零孔洞**；白天为青绿色实体边，夜间由 emissive 通道点亮。它不是招牌，不承担任何文字语义。

### 2.3 其余体块（刻意退到角眼之后）

| 件 | 体素范围 | 意图 |
|---|---|---|
| 主橱窗 | x=2..13, y=2..9, z=5；`glass` + `metalDark` 中梃 + `trim` 窗台 | 一层大面积透明面，与角眼玻璃同族但**平直面**，衬托折面 |
| 入口 | x=16..23, y=1..10, z=5；`wood` 门框 + `glass` 上亮子 | 见 §4.1 净开口 |
| 屋顶水箱 | x=4..10, z=18..24, y=19..25；`metal`，顶 `roofDark` | 单件高体块，放在**西北后区**；无风扇阵列 |
| 屋顶天窗 | x=13..18, z=11..17, y=19；`glass` + `trim` 框 | 给屋顶一条次级水平亮面，不与角眼同向 |
| 外机 | x=21..24, z=20..23, y=19..21；`metal`/`metalDark` 格栅 | 小、靠后、低，避免与角眼抢焦点 |
| 装卸吊点梁 | x=3, z=20, y=19..23；`metalDark`；末端 `x=3+½, z=20, y=23` 为 0.125m 挂钩 | **静态**梁，不是机械臂；不夹取任何工件 |
| 门前踏石 / 货箱 | x=16..23, z=1..4 低位 `stone`；货箱 1 只，x=27..30, z=1..3 | 货箱靠角眼外侧但不遮挡：高度 ≤3 体素（750mm） |

### 2.4 角部视觉走廊（防遮挡的硬设计规则）

- **保留区**：局部 `x≥20 且 z≤14` 的屋面与立面，除角眼本体外不得放任何屋顶设备、招牌、雨棚、旗帜或货堆。
- 屋顶设备集中在 `z≥11` 且 `x≤18`；按 55/25 投影粗算：水箱屏幕横向约 11–19（体素量级），角眼约 25–30，二者不重叠。
- 南面女儿墙 `y=19, z=5` 的屏幕纵向约 6.5–7.0（体素量级），角眼玻璃顶 `y=16, z=8` 约 2.6，故女儿墙在角眼上方、不压切面 `[建议初值]`（须以 `voxel-render2` 实渲与深度图复核）。
- 50% 缩略第一落点为角眼（人评 5/7 起）；若第一落点落到水箱或入口，先降水箱高度/饱和度，再重审，不允许靠加字解决。

---

## 3 材质分区（≤12 键；与色板角色对应）

| 体素材质键 | 用在哪里 | style.json 色板角色 | 笔触/工艺口径 |
|---|---|---|---|
| `wall` | 主体墙、女儿墙 | `animeCream` #E8DCC4 | 厚笔刷米白，3–5 档明度，不烘 AO |
| `wallDark` | 墙面确定性色差砖 | `animeCream` 暗档 | 同一角色的第 2–3 档，不新增色相 |
| `stone` / `stoneDark` | 台基、踢脚、踏石；暗档用于地砖缝 | `dustConcrete` #A7A196 | 灰尘混凝土、接缝草屑 `sageWeeds` 只在 albedo 笔触内 |
| `trim` | 窗台、角眼上沿、空白挂轨 | `animeCream` 亮档 | 干净硬边，1px 暗青收边而非黑描边 |
| `roofDark` | 平屋面、水箱顶 | `charcoalOpenings` #262A2C | 深板岩，镜面反射受控 |
| `metal` / `metalDark` | 角眼框、水箱身、外机格栅、吊点梁 | `oxideTeal` #4A7C82 附近 | 铆接镀锌，克制高光；暗档做开口与格栅 |
| `glass` | 主橱窗、角眼玻璃、天窗（日） | `signalCyan` #6FD3D6 低饱和 | 一条 6–10px 环境反射条，**面朝向不得变** |
| `glassLit` | 同位置夜变体 | 暖光，仅 emissive 通道驱动 | 只允许 EMISSIVE 集合；非发光区 glow=0 |
| `sign` | 角眼三段导光边（6 体素） | `signalCyan` | 连续条带、无字形、无logo；夜间 emissive |
| `wood` | 入口木门框 | 暖米色暗档（`animeCream` 低明度侧） | 干净硬边、无橘锈；若门框改用 `metalDark` 可降到 11 键 |

合计 **12 键**（wall, wallDark, stone, stoneDark, trim, roofDark, metal, metalDark, glass, glassLit, sign, wood）。**不用** `brick`/`woodDark`/`teal`/`lamp`/`roofAlt`：橘锈与帆布语义留给维修铺，这是色板层面的家族区分。

**通道纪律**（Q1 §6）：材质语义、ID 图、normal 四轴、depth、mask alpha、ao 四档、emissive 区域全部程序化锁定；AI 只允许在材质区内改 albedo 的笔触方向与色阶内色差，不得改剪影、不得跨材质渐变、不得把光/AO 画进底色。

---

## 4 开口、挂点、净空

### 4.1 门（可直接落位的最小通行口径）

- 毛洞：`x=16..23`（8 体素 = 2000mm），`y=1..10`（10 体素 = 2500mm），`z=5`。
- 0.125m 收口：左右门套各 125mm、上楣 125mm → **净宽 1750mm ≥ 1600mm `[锁]`**，**净高 2375mm ≥ 2200mm `[锁]`**。
- 门槛：台基顶 250mm，与 150mm 路缘 `[锁]` 之间加一块 **125mm 中间踏面**（0.125m 面层，不做结构体素），两级高差各 125mm ≤ 200mm 台阶容差 `[锁]`。
- 净空体：门前 `z=-2..0m`（局部，即块内退距范围）× `x=15..24` 保持 `clearance`，不得被其他资产占用。

### 4.2 橱窗

- 主橱窗 `x=2..13, y=2..9, z=5`，3000×2000mm；中梃 `x=7`；窗台 `y=2, z=4` 外挑 1 体素。
- 角眼折面玻璃见 §2.2。两类玻璃共用 `glass`/`glassLit` 材质族，但**分区独立**：主橱窗是一块矩形 install 区，角眼是三段 install 区，便于雨湿/积雪/夜灯分别掩码。

### 4.3 装卸（西面巷侧，不抢角眼）

- 内凹装卸口：`x=1..2, z=16..24, y=1..9`（宽 2250mm、高 2250mm），卷帘面 `metal`/`metalDark` 交替；凹进 1 体素（250mm）。
- 装卸平台：`x=-0.5..0m, z=15..25`，`walkable`；净空体 `x=-2..0m, z=14..26`，`clearance`。
- 屋顶静态吊点梁见 §2.3；挂钩为中心 `x=750mm, z=5000mm, y=5750mm`（`x=3+½`），0.125m 挂点精度。
- **不是机械臂**：无关节、无夹爪、无工件，避免与维修铺同记忆点。

### 4.4 招牌挂点（空白，不是文字）

- 门上空白挂轨：`x=16..23, y=12, z=4`，8 体素 = 2000mm，`trim` 材质，`install` 几何；挂轨本体**零字形、零徽章、零编号**。
- 0.125m 挂点：`x=16+½ / 19+½ / 22+½`，`y=12+½`，`z=4-½`；UGC 的 `sign` 类作品通过 Placement 的锚点 `sign.south.rail` 挂到这里，作品自身走采用链。
- 角眼导光边与空白挂轨是**两个不同几何对象**：前者是建筑自带的一体化灯边，后者是可被 UGC 替换/占用的安装位。

### 4.5 五类几何 / 四类占用映射

| 几何类 | 本件内容 |
|---|---|
| `solid` | 台基、主体墙、平屋面、女儿墙、水箱、外机、踏石 |
| `walkable` | 门前踏步与 125mm 中间踏面、橱窗前带、装卸平台、屋顶检修带 |
| `install` | 角眼框与三段导光边、橱窗中梃、空白挂轨、吊点梁与挂钩 |
| `clearance` | 门前 2m、装卸 2m、角眼视廊 `x≥20&&z≤14`、屋顶检修 1m |
| `anchor` | `entry.south`、`loading.west`、`sign.south.rail`、`corner.hook.eye`、`hoist.west`（anchor 不是占用类） |

碰撞与导航由这些毫米盒 + 0.5m 通行格生成，**禁止按 sprite alpha 自动生成 Collider**。净空被占 → 能力状态 `Disabled` 并回原因与 blocker id。

---

## 5 UGC 采用链接口（Work / Placement / Adoption）

### 5.1 Work（作者包，内容寻址、不可变）

- `workId: bld-shop-02`，`version: 1.0.0`，`role: venue`；`workId` 与全部参数键满足 `^[a-z][a-z0-9-]{2,47}$`。
- `digest = sha256:canonical({workId,version,role,params.values,channels})`；`review.contentDigest`、`adoption.workDigest`、证据 digest 必须等于它。
- 作者包**禁写** `effects` / `affects`；本文列出的 effects 只是**世界规则应算出的输出形状**，不是作者声明。
- 建议参数（写进 `params.schema` + `params.values`；改任一值即新版本、新 digest）：

| 参数键 | 类型 | 默认 | 约束 | 含义 |
|---|---|---|---|---|
| `cornerEyeBays` | integer | 3 | 3..3（锁身份） | 角眼台阶段数；非 3 即不是本件 |
| `blankSignRail` | boolean | true | — | 空白挂轨是否随包提供；UGC 招牌另作 Work 挂到锚点 |
| `loadingBay` | boolean | true | — | 西面装卸口是否启用；关闭时净空释放 |
| `stallSlots` | integer | 1 | 0..2 | 门前可挂摊位数，仅通过 0.125m 挂点，不改主体剪影 |
| `nightDisplay` | boolean | true | — | 夜间 emissive 是否启用（只影响 emissive 通道） |
| `openHour` / `closeHour` | number | 8 / 20 | 0..24 | 世界据此派生人流/照看效果，**作者不声明效果** |
| `structureM` | number | 0.25 | 0.25 | 结构格锁；`attachmentM` 固定 0.125 |

### 5.2 Placement（世界侧写，采用即锁版）

```
instanceId: pl-<...>            work: {workId,version,digest}
spot: {worldId, plotId, x, y, z, yaw∈{0,90,180,270}}
owner: {kind: player|resident|world, id}
state: trial|adopted|retired     locked: {version, digest}   adoptedAt: <UTC>
```
- 坐标以**整数毫米**存；块只存 `instanceId` 索引，跨块单实例。
- 放置校验四件套：版本/摘要与锁版一致、四档朝向、0.5m 通行格占用、净空是否被占。
- 建议放置默认：`yaw=0` 使角眼朝南东；若相机 25° 投影下角眼被邻件遮挡，放置者可选 `yaw=90/180/270`，**不得通过修改资产朝向角解决**。
- 反例：挂了带字招牌的 UGC Work 到 `sign.south.rail` → 采用评审 fail；装卸净空被货堆占用 → `loading` 能力 Disabled 且给原因。

### 5.3 Adoption（世界写 effects）

- 决策顺序沿用 `rules/adopt.js`：包内 effects/affects → 抛错；证据 digest 漂移 → refused；非 `review.status=pass` → pending；世界派生需求 ≤0 → pending；harmful > helpful → refused + reason；helpful < 2 → **pending**；全过 → `adopted`，`by=world`。
- 建议规则 id / 版本：`rules/venue-corner-shop` / `0.1.0` `[建议初值]`（由世界席定，作者不写）。
- 效果形状（由 params + 573 条真实事件 + 9 区结算态派生，不手填，最多 12 条）：

```
{metric:"venue.footfall",        value:<derived>, unit:"resident/day"}
{metric:"venue.shelterCapacity", value:<derived>, unit:"person"}
{metric:"corner.landmarkRecall", value:<derived>, unit:"visit"}
{metric:"needs.comfort.served",  value:<derived>, unit:"resident"}
```

- 被采用后作者发新版不自动跟随旧 Placement；升级须放置者显式改 `locked.{version,digest}`。

---

## 6 昼夜 / 天气 / 四季响应

**总律**：albedo 永远是中性光本色；时间、天气、季节全部由引擎读通道实时算。本件 baseline 不带任何时刻色，任何"画上去的夜景/雪/雨"一律判失败。

| 驱动 | 读哪些通道 | 本件响应 |
|---|---|---|
| 昼夜 | `emissive` + 时间色表 + `normal` | 夜间 `glassLit`（主橱窗 + 角眼玻璃）与 `sign`（三段导光边）按天黑程度渐亮；白天 emissive 强度 0。非 EMISSIVE 材质区发光像素必须为 0 |
| 太阳 / 阴影 | `normal` 四轴 + `depth` + `mask` | 顶面（水箱、女儿墙、屋面）与南向立面分档受光；影子按太阳方向斜切投影，落到别的物体时用 depth 比较，不盖前面的人 |
| 雨 | `material` + `normal` | `stone`/`stoneDark`/`roofDark`/`metal` 变暗并给受控反光；玻璃保留一条反射条；门前 125mm 踏面用材质掩码限定湿区，不扩大到整块台基 |
| 雾 / 霾 | `depth` | 远距淡出，与角眼视廊无关；不得靠改 albedo 降对比 |
| 冬 / 积雪 | `normal`（朝上）+ `material` | 女儿墙顶、屋面、水箱顶、天窗框积雪渐厚；垂直玻璃与导光边不积雪；雪不画进 albedo |
| 春 / 夏 / 秋 | `material` 接缝区 + 0.125m 贴花槽 | `dustConcrete` 接缝的 `sageWeeds` 笔触按季节调色；贴花只在 0.125m 面层，不改体素剪影；本件无落叶树，不做形态换图 |
| 风 | 无 | 本件无帆布/旗/晾衣，故**不产出摆动序列**；若 UGC 挂布质招牌，摆动帧由该 Work 自己提供 |

**动画/变体纪律**：程序化几何、原点行、材质语义、季节/破损预烘全部由草模与工具出；AI 不得写这些通道。

---

## 7 AI prompt 与负面词

### 7.1 机器人提示词（albedo only，禁字形）

```text
[stylePrefix] wasteland light science-fiction game asset, Western AAA Studio-style fixed orthographic
top-down view, brush-painted heavy impasto texture, cartoon PBR, anime-leaning colour palette,
isolated modular world asset.

Scene: ONE corner shop building on a chipped concrete slab, square 1:1, isolated on a fully
transparent field with no ground plane. Fixed orthographic camera Euler X 55°, Y 25°, Z 0°,
zero perspective convergence, cameraDigest sha256:db601ffa…4336053a, 96 px per world metre,
12 m block, source 1152×1152.

Subject: a single-storey-plus-parapet neighbourhood corner shop, 8 m × 8 m footprint. Its
south-east corner is cut into THREE stepped 0.5 m-wide diagonal facets; each facet carries a
tall two-storey glass bay, framed in oxide-teal painted steel with cream trim; a single
unlettered cyan guide-light strip sits under each facet at the same height, forming one
continuous zigzag of light around the corner. Flat dark roof with a low cream parapet, one
 galvanized rooftop water tank at the far rear-left, one small skylight, one small condenser,
one static hoist bracket at the rear. South face: one broad flat display window and one plain
wooden entrance with glass transom. West face: a recessed loading hatch. Above the entrance,
ONE BLANK cream mounting rail with three small empty hook points — absolutely no glyphs,
letters, numbers, logos or badges on it. Dusty concrete plinth, a single small crate and one
flat stepping stone at the entrance.

Colour anchors (colour roles only, 3–5 value ramps each): animeCream #E8DCC4 walls and trim;
dustConcrete #A7A196 plinth with sage #7E8B6A in joints; oxideTeal #4A7C82 steel frames;
signalCyan #6FD3D6 only on the three guide-light strips and restrained glass reflection;
charcoal #262A2C roof, opening shadows and grilles. No orange, no rust-red, no pink, no purple,
no neon green. No second hue family.

Important details: hard-edged colour zones, visible brush drag and edge wear within each
material region, matte cartoon-PBR response, restrained specular, 1 px teal-dark contour only
where value separation fails. Albedo / base colour ONLY: no cast shadow, no contact shadow, no
AO, no highlight, no glow, no time-of-day tint, no rim light in this file. Lighting and
emissive are separate channels.

[styleSuffix] albedo base-colour layer only with visible brushwork, light and ambient occlusion
delivered as separate channels, 48 to 64 colour roles with 3 to 5 value ramps each, one object
only, transparent background with real alpha.
```

### 7.2 负面词（分组精确打击，不堆 40 个互相打架的词）

```
# A 油腻 / 塑料
plastic, waxy, airbrushed, beauty filter, over-smoothed, glossy, oily sheen,
specular gradient in base colour, baked shadow, baked highlight, contact shadow,
HDR bloom, octane render, 3d render, CGI, photorealistic, oversaturated

# B 几何漂移 / 结构
perspective distortion, fisheye, multiple objects, extra parts, floating pieces,
altered silhouette, shifted anchor, skewed grid, warped edges, new protrusion,
jittered outline, double outline, broken contour, striped awning, any awning,
gabled roof, two chimneys, roof fan array, articulated arm, robot, satellite dish

# C 分区 / 语义漂移
cross-material gradient, blended materials, wrong material region, random glow,
unlit emissive, neon, text, letters, digits, CJK, pseudo glyphs, QR code, barcode,
watermark, logo, signature, badge, people, animals, readable signage, signboard lettering

# D 笔触丢失
flat vector, pure flat colour, no brush texture, smooth fill, micro-photo detail,
photo artifacts, noise grain
```

补充风格锁 `style.json.negative` 已含 `heavy black outline`（要暗青阴影块、不要纯黑描边）与 `window glow`（本件夜光只走 emissive 通道，不在 albedo 上画）。

### 7.3 生成路线的现实约束

- 参考 `ART-OPT-REPAIR-SHOP-20261205.md` §六：本地路由曾把 Sunburst 换成 Seedream，结果色数 24,858、仍有喷笔渐变与烘焙光。因此**不得把 AI 直出当 albedo/资产**。
- 采用 Q1 §3.3 的受约束重绘：inpaint(mask) + segmentation(material 伪彩重编码) 双硬条件，depth 中，normal/albedo 软；产出后**程序化回写** 7 个通道，只保留 AI 的 albedo。
- 若服务端不能保证 1152²/RGBA8/≤96 色，本件只保留为概念，不进 Work 链。

---

## 8 验收判据

### 8.1 已有硬闸（照抄权威，不新立）

| 项 | 判据 | 来源 |
|---|---|---|
| 机位 | 正交 55/25/0、ortho13、digest = `sha256:db601ffa…4336053a`；`art_world_check.py` 16/16 | art-world-v1.json / style.json |
| 剪影与边界 | IoU ≥0.90；边界洁净 ≥0.995；单物体、最大连通域 ≥0.98；α 羽化 ≤2px | style.json gates / G2 / G3 |
| 自带光影 | `p95 |L_albedo − L_beauty| / 255 ≤ 0.3`（不透明像素，L=0.299R+0.587G+0.114B） | style.json gates |
| 预算 | 单件 ≤4,194,304 B（源 PNG）；全局色 ≤256、单件 16–96 色 | style.json raster/gates |
| 通道 | 8 通道同源同矩形；`beauty` 不进 AI 输入；`ao` 不进 albedo；非 EMISSIVE 区 glow=0 | Q1 §3 / §5 |
| 采用链 | `pkg-check` PASS；包内零 effects/affects；review pass 且 helpful ≥2 才 adopted；拒绝样本带 reason | WORLD-CLASS-BARS §3 / W2 |
| 网格 | 结构坐标全为 250mm 整数倍；挂点/面层 125mm；世界 mm 整数；≤12 材质键 | art-world-v1.json / voxel-kits |

### 8.2 本件新增判据（全部 `[建议初值]`，A/B + gate-rigor 前不得当门禁）

| 维度 | 候选判据 | 验法 |
|---|---|---|
| 记忆钩几何 | 斜切恰为 3 段 ×2 体素；R1/R2/R3 位置与 §2.2 规则逐体素一致；`cornerEyeBays` 只能为 3 | 对 `cornerShop()` 输出做体素集合比对 |
| 角部可读 | 576²（50%）下角眼区域边缘能量保留 ≥0.7；256² 五人评审中 ≥4 人第一落点为角眼 | 缩略评审 + 边缘能量统计 |
| 视觉走廊 | 局部 `x≥20 && z≤14` 内除角眼外零屋顶/招牌/货堆体素；角眼与水箱屏幕包围盒不重叠 | depth + 投影包围盒机检 |
| 开口 | 门净宽 ≥1600mm、净高 ≥2200mm；两级踏面各 ≤200mm；门前/装卸净空零占用 | 毫米盒 + 0.5m 通行格检查 |
| 零字形 | 基线资产 albedo 与 emissive 中可读字符/伪字形 = 0；`sign` 材质仅出现在三段导光边，内部孔洞 = 0；空白挂轨无徽章 | 机检 + 人评双签 |
| 家族区分 | 基线资产无条纹雨棚、无机械臂/机器人、无齿轮徽章、无人字顶/烟囱；橘锈色角色不出现 | 清单式 checklist |
| 材质分区 | 每材质族分类一致率 ≥0.95；跨区渐变像素 ≤1%；单材质区亮度主平台 3–5 | Q1 §5.3 伪彩图比对 |
| 响应正确性 | 日间 emissive=0；夜间仅 `glassLit`+`sign` 亮；积雪只落在朝上且非玻璃材质；雨湿只落在 stone/roofDark/metal 材料区 | 通道掩码交叉统计 |
| 采用链 | 本件作为 Work 走完 trial → 反馈 → 采用；净空占用反例必须返回 Disabled + 原因 | `pkg-check` / `session.mjs` 反例 |

**Reject Checklist（出现即打回）**：任何文字/伪字形/QR/签名；任何雨棚（尤其三雨棚）；机械臂或机器人；人字顶或烟囱阵列；把角眼变成圆角等距 icon；透视收敛或机位漂移；色板出现粉/紫/霓虹绿/橘锈；光/影/雪画进 albedo；非 EMISSIVE 发光；第二个物体；α 非真透明；角眼被屋顶设备或招牌遮住；用"多写几块字"充当记忆点。

---

## 9 边界与未裁决

1. 本文是概念设计，**未改** `voxel-kits.mjs`、`style.json`、任何 schema、任何资产或 Work 包；没有计算新 digest，没有跑渲染，没有 A/B 记录。
2. 当前 `cornerShop()` 仍含条纹雨棚与 `sign` 假字形带；本文给出的是**改版设计意图**，不是现状描述。落地需由对应实现席改体素函数并重出 8 通道。
3. `ugc-package.schema.json` 仍钉 `pitchDeg=60/yawDeg=0`，与定版 55/25 冲突（ENGINE-INTERFACE §四.1）。本文按定版写；schema 未改前，任何按本文出的包在当前 schema 下会判负——这是既有冲突，不得靠放宽机位绕过。
4. §8.2 全部阈值与 §5 参数/效果名均为 `[建议初值]`；立闸前须补：标定依据、负控样本、能力边界、唯一判据、失效条件、A/B 验证记录（gate-rigor 六问）。
5. "12m 块内退 2m"让门前/装卸净空各只有 2m，若相邻块再摆摊位可能压占净空；需在 Placement 层用 clearance 规则裁决，本文不替世界席决定。
6. 屏幕投影粗算（§2.4）用于设计取舍，不冒充实测；最终以 55/25 实渲 + depth 图 + 缩略评审为准。

---

*生成：2026-12-06 · D2 概念设计席 · 只写设计文档。*
