# 能源／发电站单体概念设计 v1

> 席位：**D3 概念设计席** · 2026-12-06 · 性质：**只写设计文档**；不改代码、不改契约、不改 schema、不烘资产。
> 对象：`station-power` / 资产 `bld-power-01`（`silicon-earth/world/ugc/tools/voxel-kits.mjs` 的 `powerStation()`，KITS `anchor=0.985`）。
> 权威链：`silicon-earth/CONTRACTS/art-world-v1.json` > `silicon-earth/world/ugc/style.json` > `silicon-earth/docs/WORLD-CLASS-BARS-v1.md` > `REVISION-20261205/SCALE/Q1-CELSHADED-MATERIAL-BENCH.md` > 本文。数值冲突一律以上位文件为准。
> 标记：`[正身]` = 引自上述文件；`[读件]` = 从 `powerStation()` 源码数出；`[设计]` = 本文裁决；`[建议初值]` = 无标定样本，只作报告项，不得进判决。

---

## 0 一句话概念

**这是"算力即石油"的地面炼厂。** 机房是提炼车间，烟囱排的是废热不是煤烟；变压器场是配给柜台，格构塔和电缆是输油管，围墙压顶的黄黑警示漆划出"谁被允许接电"的界线；散热片的开合、挂点上多出的一根支线、航空灯的明灭，代替一切文字告诉玩家：这里在供能、配额松紧、以及有没有人偷偷接了一路。

**两条禁止线（本文任何段落不得越）**
- **禁霓虹赛博**：无发光招牌、无青紫霓虹、无全息、无黑底、无辉光背景。唯一发光体是烟囱顶 3×3 航空灯 `[读件]`，且是暖白而非冷蓝。
- **禁乱码文字**：贴片上零文字、零数字、零 logo、零符号串、零拟字笔画。所有状态用管线／变压器／散热片／警示色表达。 Negative 里必须显式列 `text, letters, glyphs, numbers, symbols, unreadable lettering, mojibake`（见 §7）。

---

## 1 叙事锚：算力—配额—黑市如何落到这坨体块上

世界侧事实（不新造数据源）：算力是"帮"一个人要付的代价，耗尽即断电；产能方给额度、资本方抽成、无主者以物易物；功率是势力定的价，不是系统定的价 `[正身：SILICON-WORLD-PLAY-v0.2 §二/§五、UGC-DIRECTION-v2 §四]`。作者侧只提参数，**效果由世界写**；包内禁 `effects/affects` `[正身：UGC-DIRECTION-v2 §四]`。

因此本单体只交付**可被世界扰动的视觉状态接口**，不自行声明经济结果：

| 世界状态 | 贴片上的读法（零文字） | 世界侧写入 | 本文提供的挂点 |
|---|---|---|---|
| 标称供能 | 两只变压器散热片全露；烟囱顶灯暖白慢亮；警示带连续 | `grid.loadDelta ≈ 0` | — |
| 配额收紧 | 一侧散热片被百叶盖板遮住（预烘变体）；`meter-a` 上的搪瓷标记由氧化青转赭黄（哑光色块，**非发光**） | 配额规则收紧 | `meter-a` |
| 尖峰／过载 | 电缆斜线区与套管顶端出现赭黄热斑（画在 albedo 内的色块，不是 emissive）；烟囱排烟笔触加密 | `grid.loadDelta > 0` | `feed-a` / `feed-b` |
| 黑市私接 | `tap-b` 挂点上多出一支贴墙支线（预烘变体，仍在同一剪影与 mask 内，不新增第二个物体） | 私接事件／传闻 | `tap-b` |
| 断电 | 航空灯 emissive 区清零；窗玻璃保持炭青不发亮；散热片静止 | `blackout` 事件 `[正身：玩法 v0.2 §二]` | — |

**纪律**：状态切换只换**预烘变体**（albedo 笔触层／roughness／emissive），`depth / normal / material / mask / ao` 一律复用草模原件；玩家机不跑 AI、不实时改几何 `[正身：Q1 §6.1、§3.3 步骤 4]`。世界侧要扰动能量流，就写指标与选择变体；美术侧不替世界编数字。

---

## 2 体块事实清单（`powerStation()` 读件）

12m×12m = 48×48 体素，`VOXEL_M=0.25` ⇒ **1 体素 = 0.25m = 250mm**；`anchor=0.985`（12m 深块不被上沿切掉）`[读件]`。坐标 `(x,y,z)`，`y` 向上，渲染器只画顶面与朝南（−z）面 `[正身：voxel-kits.mjs 文件头]`。

| 区 | 体素范围 | 米 | 材质键 | 造型职责 |
|---|---|---|---|---|
| 场坪 | x0–47 y0 z0–47 | 12×12m，厚 0.25m | `stoneDark` | 全块承托；原点行 |
| 机房前坡／门槛警示 | x1–27 z1–5 y1；x10–19 z2–3 y1 | 6.75×1.25m；2.5×0.5m | `stone` + `hazard` | 入口导向（色块非文字） |
| 机房主体 | x1–27 y1–17 z6–31 | 6.75×4.25×6.5m | `brick`/`brickDark` | 主体剪影；南立面承载门与警示带 |
| 卷帘门 | x10–19 y1–10 z6 | **净宽 2.5m × 净高 2.5m** | `metal`/`metalDark` | 主入口，横条按 y 奇偶分档 |
| 拱窗 ×2 | wx=4,22；x(wx−1…wx+3) y5–13 z6 | 各 1.25×2.0m | `trim` 石框 + `glass` | 南立面开洞，不发光 |
| 警示带 | x9–20 y12–13 z6 | 3.0×0.5m | `hazard`/`roofDark` 交替 | 全asset记忆钩的一半 |
| 人字顶／阁楼 | x0–28 z5–32，檐 y18，脊 y25 | 檐 4.5m，脊 6.25m | `roof`/`metalDark`/`roofDark` + `stoneDark` 填实 | 屋脊沿 x（唯一可见朝向） |
| 南坡天窗 ×2 | sx=6,17；x5–11 / 16–22 z10–11 y20–21 | 各 1.75×0.5m | `trim` 框 + `glass` | 顶面可读的第二组亮块 |
| 烟囱 | y1–47；底 7×7(x33–39,z7–13)，上 5×5(x34–38,z8–12) | 高 11.75m，底 1.75m | `brick`/`brickDark` 每 8 层箍带 + `metalDark` 顶 | 最高剪影；顶 3×3(0.75m) `lamp` |
| 变压器场围墙 | x30–46 z18–46 环墙，y1–7，压顶 y8 | 4.0×7.0m，高 1.75m／压顶 2.0m | `brick` + `hazard`/`roofDark` 交替压顶 | 场界；大门缺口 z18 x40–45 |
| 场门 | x40–45 z18（柱 x40/45 y1–9） | **净宽 1.5m** | `metalDark` 柱 + `metal` 栏杆 | 场内检修口（见 §8.3 冲突登记） |
| 格构塔 ×2 | tx=30,40；4 柱于 (tx,z20),(tx+4,z20),(tx,z24),(tx+4,z24)，y1–30，横担 y31 | 占地 1.25m，高 7.5m／横担 7.75m | `metal` 柱 + `metalDark` 环梁/南面斜撑 + `trim` 绝缘子 ×2 | 记忆钩的另一半：两塔夹一烟囱 |
| 变压器 ×2 | bx=31,39；基座 7×7 z34–40，油箱 5×5 y3–10 | 基座 1.75m，油箱 1.25×2.0m | `stoneDark` 基座/`metalDark` 油箱/`metal` 散热片/`trim` 套管 | 配给柜台的实体；散热片是状态显示器 |
| 电缆 | 4 路 (ix,dx)=(31,0),(33,2),(41,0),(43,0)：y28→16、z22→34 斜下，再沿 z34–37 y15 | 每路约 3.0m 斜段 | `roofDark` | 塔→套管，输电管线的可读线 |
| 墙面管线 | 横 x2–26 y16 z5；立 x2 y1–15 z5 | 6.25m 横管 + 3.75m 立管 | `metal` | 机房侧"输油管" |
| 锈桶 ×3 | (24,1),(27,2),(25,3)，2×4×2 | 每只 0.5×1.0×0.5m | `brick`/`brickDark`/`metalDark` 盖 | 生活痕迹；**不得占净空**（§5） |

**材质总数恰好 12 键**：`stoneDark, stone, hazard, brick, brickDark, trim, glass, metal, metalDark, roof, roofDark, lamp` `[读件]`。等于 `style.json.detailDensity` 的 "at most 12 materials per asset" 上限，**没有余量**：任何新增挂点不得引入第 13 个材质键。
**自发光仅 `lamp`** `[读件]`；`EMISSIVE` 集合虽含 `glassLit/sign/lamp` `[正身：voxel-kits.mjs]`，本单体不使用前两者——夜间玻璃不发光。

---

## 3 固定机位可读性（55/25，零文字）

**机位锁定**：正交、Euler X=55°／Y=25°／Z=0、orthoSize=13、distance 44m、`cameraDigest=sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`、96px/m、12m 画幅 = 1152² `[正身：art-world-v1.json + style.json]`。相机 yaw 25° 只作投影，不进世界朝向；世界朝向只允许 0/90/180/270 `[正身：art-world-v1.json]`。

**唯一记忆钩（96px 下必须可指认）**：`左塔 — 中烟囱 — 右塔` 的三点剪影 + 横过机房南脸的黄黑警示带。其余细节都是这钩的注脚，不许再抢第二主角 `[正身：style.json.detailDensity "one readable memory hook per asset"]`。

落地规则：
1. **只画顶面与南面**：警示带、卷帘门、拱窗、散热片、塔的南面斜撑全部已在 −z 面 `[读件]`；不得把状态线索藏在北墙或东／西立面——那些面在定版机位下不可见。
2. **顶面是第二信息面**：两处天窗、烟囱顶灯、围墙压顶、变压器油箱顶都在顶面可读；挂点标记一律落在这些面上或南面。
3. **遮挡纪律**：屋檐 x0–28 比墙 x1–27 各外伸 1 体素，会挡住身后墙上沿 `[读件]`；`meter-a` 必须放在檐下 y14–15（低于檐 y18），不得贴 y16 以上。
4. **50% 缩略存活**：散热片 1 体素 = 24px（缩略 12px）、绝缘子 1 体素 = 24px（12px）、横管 1 体素粗 = 24px（12px）——都能保留；**单根孤立细线不要单独承载语义**，语义交给三处成组的色块。
5. **零文字**：不写厂名、不写编号、不写警示语。危险用黄黑交替，配额用盖板，私接用多出的支线，断电用灯灭。任何"看起来像字"的笔画按乱码处理，判负。

---

## 4 材质分区与配色（二次元向 × 废土轻科幻）

### 4.1 颜色角色分配

沿用 `style.json.paletteRoles` 九角色；**角色 ≠ 材质键**：单个角色可在 12 个材质键的区域内做 3–5 档笔触，不新增键 `[正身：style.json + Q1 §6.1]`。

| 色角色 | HEX | 在本单体上的归属 | 用法约束 |
|---|---|---|---|
| `rustEnamel` | `#C65A2E` | `brick`/`brickDark` 机房、烟囱、围墙、锈桶 | 主暖色；锈斑只在缝与箍带附近长 |
| `oxideTeal` | `#4A7C82` | `metal`/`roof`/`metalDark` 的受光侧与阴影块 | **暗青阴影块，不是黑描边** `[正身：style.json.edgeTreatment]` |
| `dustConcrete` | `#A7A196` | `stone`/`stoneDark` 场坪、坡、基座 | 缝隙草色用 `sageWeeds` 笔触，不新增材质键 |
| `animeCream` | `#E8DCC4` | `trim` 石框／绝缘子／套管 | 干净二次元亮块；只做边框与陶瓷 |
| `hazardOchre` | `#D8A93A` | `hazard` 门槛、警示带、围墙压顶、过载热斑 | **唯一高饱和强调色**；全场只此一处黄 |
| `charcoalOpenings` | `#262A2C` | `glass` 窗／天窗、`roofDark` 电缆与压顶暗档 | 洞是平色形状，不是画出来的阴影 |
| `signalCyan` | `#6FD3D6` | `meter-a` 上一小片哑光搪瓷标记 | **禁止做成辉光／霓虹**；只是色块，面积 ≤1 体素 |
| `sageWeeds` | `#7E8B6A` | 场坪接缝、砖缝笔触 | 只在 `dustConcrete`/`rustEnamel` 区域内 |
| `skinWarm` | `#E8B89A` | 航空灯暖白的核心色 | 仅 `lamp`，非冷白非蓝光 |

**配色读感**：暖砖 + 奶油边 + 氧化青阴影打底（二次元干净分色），赭黄只点警示，草绿只点缝，暖白只点灯——像"被阳光晒旧的工业绘本"，不像夜店。`[设计]`

### 4.2 AI 区域遮罩分组（对应 Q1 §4 的 Layer B/C）

12 键归 5 族，族间做伪彩语义图（最近邻，禁双线性），高风险族出逐区二值 mask：

| 族 | 材质键 | 区域 prompt 段 | 是否出逐区 mask |
|---|---|---|---|
| A 砌体／混凝土 | `stone, stoneDark, trim, brick, brickDark` | chipped enamel over old brick, dust in joints, sage weeds | 否（低风险） |
| B 金属／散热 | `metal, metalDark, roof, roofDark` | riveted galvanized sheet, restrained specular, edge wear | **是** |
| C 玻璃开口 | `glass` | flat charcoal shape, one narrow reflection strip, no glow | **是** |
| D 警示 | `hazard` | ochre hazard stripes, brush drag, no lettering | **是** |
| E 发光 | `lamp` | warm-white aviation lamp core only | **是**（当保留区，禁止扩散） |

运行纪律：`material.png` 灰度仍为 `matId×9`，`PALETTE` ≤29 键且新键只许追加 `[正身：voxel-kits.mjs 约束]`；本单体不追加键。

---

## 5 入口／维护净空／安装挂点

采用五类几何 `solid / walkable / install / clearance / anchor` 与四类占用 `solid / walkable / install / clearance`（`anchor` 不是占用类）`[正身：ENGINE-INTERFACE.md §三]`。世界坐标存**整数毫米**：1 体素 = 250mm，挂点吸附 = 125mm `[正身：art-world-v1.json]`。

### 5.1 入口

- **主入口（人／货）**：卷帘门 x10–19 z6，净宽 2.5m（2500mm）× 净高 2.5m（2500mm），高于契约 `doorWidthM=1.6` / `doorHeightM=2.2` `[正身：art-world-v1.json.fixtures]`。门前坡 x1–27 z1–5 为 `walkable`，坡高 1 体素 = 250mm，**超过** `stepUpToleranceM=0.2` 的容差——按坡道处理而非台阶，落地时需 R5 确认坡道豁免（登记于 §8.3）。
- **检修口**：场门 z18 x40–45，净宽 1.5m（1500mm），低于契约门宽 1.6m；**定位为人员检修口，不做货运入口**（冲突登记 §8.3）。

### 5.2 净空（`clearance`，被占即禁用能力）

| 净空位 | 体素范围 | 米 | 理由 |
|---|---|---|---|
| 卷帘门前 | x9–20 z0–5 y1–11 | 3.0×1.5m，高 2.75m | 门开启与搬运，禁止摆桶／货箱 |
| 变压器 A 检修带 | x38–41 z33–41 y1–14 | 1.0×2.25m | 散热器正面 4 体素（1.0m）抽拉空间 |
| 变压器 B 检修带 | x35–38 z33–41 y1–14 | 1.0×2.25m | 同上；A/B 两带重叠处共用 |
| 场内通道 | x41–45 z19–33 y1–10 | 1.25×3.5m | 场门 → 套管 z34–37 的作业路径 |
| 塔基回转 | 以 (tx+2,z22) 为中心 5×5 体素外扩 2 体素 | 1.25m + 0.5m 环 | 攀爬与吊装 |

**已发现的落地约束**：bx=31 的散热器贴 x30 围墙、bx=39 的贴 x45／x46 围墙，**靠墙侧没有检修净空**；净空只能布在内侧（表中 x38–41 / x35–38）。设计上接受此非对称，但禁止在围墙侧再贴任何 prop `[设计]`。
**规则接口**：净空被其他实例占用时返回 `Enabled=false` + `DisabledReason=clearance.occupied` + blocker `instanceId` + 格位毫米坐标 `[正身：W3-ENGINE-GATE.md §4]`。

### 5.3 安装挂点（`install` + `anchor`，吸附 0.125m / 125mm）

| ID | 体素／米位置 | 类型 | 用途（世界可挂什么） | 视觉约束 |
|---|---|---|---|---|
| `entry` | x14–15 z6 y1 / 3.5m, 1.5m | anchor | 主入口定位 | 落在卷帘门中线 |
| `yard-entry` | x42–43 z18 y1 / 10.5m, 4.5m | anchor | 检修口定位 | 场门缺口内 |
| `service` | x38 z37 y1 / 9.5m, 9.25m | anchor | 变压器检修位 | 两检修带交界 |
| `meter-a` | x20–22 y14–15 z5 / 5.0–5.5m, 3.5m, 1.25m | install | 配额表／计数器 | 檐下；哑光色块，禁发光 |
| `tap-b` | x45 z20–22 y4–5 / 11.25m, 5.0–5.25m, 1.0m | install | 黑市私接支线 | 贴内墙；不越剪影；与围墙同材质族 |
| `feed-a` / `feed-b` | (bx+2,bx+4) z37 y14 / 9.75/10.25m, 9.25m, 3.5m | install | 电缆终端／套管盖 | 沿用 `trim` 陶瓷，不加新键 |
| `exhaust-a` | x35–37 z9–11 y47 / 8.75–9.25m, 2.25–2.75m, 11.75m | install | 航空灯／排烟变体 | 唯一 emissive 区 |
| `roof-a` / `roof-b` | sx=6,17 z10–11 y20–21 / 1.25–2.75m、4.0–5.5m, 2.5m, 5.0m | install | 天窗维护框 | 顶面可读，不加 protrusion |

所有挂点均落在 0.125m 栅格上；新增挂点不得改变 `anchor=0.985`、占地 12×12m 或材质键数。

---

## 6 昼夜／天气／四季对光与雾的影响

**总纪律**：`albedo` 永远不带光、不带 AO、不带面明暗；时刻光、AO、emissive 分通道由引擎重打 `[正身：style.json.prompt.styleSuffix、Q1 §3.1/§6.1]`。下表只描述 **beauty／光照通道** 的结果，不改 albedo；变体预烘并复用同一 `depth/normal/material/mask/ao`。

| 情形 | 光 | 雾 | 贴片上的后果 |
|---|---|---|---|
| 昼（晴） | 中性主光；`oxideTeal` 暗青阴影块；`hazardOchre` 读得最准 | 近处低雾，塔与烟囱全露 | 三钩剪影最强；变压器散热片金属 restrained specular |
| 黄昏 | 低角度暖光，砖面 `rustEnamel` 转暖；灯开始起亮 | 贴地薄雾起 | 黄黑带与暖砖同频；注意别把警示黄烧成白 |
| 夜 | 冷环境光；**只有** `lamp` 出暖白光；窗玻璃保持 `charcoalOpenings`，不发光 | 中雾，靠雾做前后分层 | 灯灭＝断电（§1）；禁止霓虹／window glow |
| 雨 | 屋顶与金属 roughness ↓（湿）；场坪出现水膜（roughness 通道，不进 albedo） | 低层雾加厚、远景塔身先隐 | 赭黄饱和度略降但仍可辨；不得画进水光到 albedo |
| 浓雾 | 主光散射、对比降低 | 烟囱顶灯最后消失，塔身先消失 | 靠深度分层而非整屏蒙灰；剪影仍读得出"塔—烟囱—塔" |
| 雪／冬 | 顶面（屋顶、天窗框、烟囱帽、油箱顶、围墙压顶）积雪；南立面不积雪 | 中雾偏冷，视距略缩 | 全局降饱和，`hazardOchre` 单独保饱和以免丢失警示 |
| 春／夏 | 中性偏暖；接缝长草笔触；烟量笔触增加 | 低雾 | `sageWeeds` 只在砖缝／混凝土缝内，不加材质键 |
| 秋 | 主光偏暖；锈斑范围扩大（仍在同一材质区笔触层） | 薄雾 | 锈扩但不越过材质边界；不出现跨材质渐变 |

数值化的雾密度／光强预设一律 `[建议初值]`：须取 2 件资产 × 2 种子的真实渲染样本，给 p10/p50/p90 后才能从"报告项"升为判决项（见 §8.2 六问）。**本文档不提供任何未标定的雾／光数字。**

---

## 7 AI prompt 与负面词

### 7.1 主 prompt（底图／albedo 层，直接可用）

英文提示词沿用 `style.json.prompt.stylePrefix / styleSuffix` `[正身]`，主体描述只写形状与颜色，不写状态含义文字：

```text
Scene: One isolated modular world asset on a fully transparent field, no ground plane.
Fixed orthographic top-down three-quarter view, camera Euler X 55 degrees, yaw Y 25 degrees, roll Z 0, zero perspective convergence, no lens distortion, 96 px per world metre, the module reads as 12 m × 12 m. Square 1:1, 1152×1152 source pixels.

Subject: One wasteland light-science-fiction power station on a cracked concrete slab. A low ochre-brick machine hall with a gable roof, two small skylights on the south slope, a wide roll-up shutter door, two arched windows, and a continuous ochre-and-charcoal warning band across the south wall. A tall square brick chimney with dark metal bands and one small warm-white lamp on its cap. To the right, a low brick transformer yard enclosed by a wall with an ochre cap and an open gate; inside stand two lattice towers with ceramic insulators and two oil-filled transformers with exposed cooling fins, linked by sagging dark cables. A horizontal metal pipe runs along the hall wall. Three small rust drums sit near the entrance. The silhouette reads as two towers flanking one tall chimney.

Important Details: Hand-painted HD-2D base-colour layer only. Hard-edged colour zones, 48–64 colour roles with 3–5 brush-value ramps each, visible brush drag and chipped edges, heavy silhouette, dark teal shadow mass instead of black outlines. Colour anchors: rust #C65A2E on brick and chimney; oxide teal #4A7C82 on metal and roof shade; dust concrete #A7A196 on slab and plinth; cream #E8DCC4 on window frames and ceramic insulators; ochre #D8A93A on hazard band and wall cap only; charcoal #262A2C on windows, cables and openings; one small muted cyan #6FD3D6 enamel mark on a wall-mounted meter, matte, not glowing; sage green #7E8B6A in joints only. Albedo/base-colour only: no cast shadow, no ambient occlusion, no key light, no glow, no contact shadow in this file. Transparent background with real alpha.

[styleSuffix] albedo base-colour layer only with visible brushwork, light and ambient occlusion delivered as separate channels, 48 to 64 colour roles with 3 to 5 value ramps each, one object only, transparent background with real alpha
```

### 7.2 区域 prompt 段（多条件门控时按 Q1 §3.3 分区喂）

- 砌体区：`chipped enamel over old brick, dust and sage weeds in joints, hard-edged ochre-and-charcoal brush band, no lettering`
- 金属／散热区：`riveted galvanized sheet, restrained matte specular, 3 to 5 value ramps, edge wear only at seams, no gradient`
- 玻璃区：`flat charcoal opening shape, one narrow reflection strip, no glow, no window light`
- 警示区：`matte ochre hazard stripes, brush drag, continuous band, no glyph, no numeral`
- 发光区：`warm-white aviation lamp core only, preserve original mask, no bloom`

### 7.3 负面词（分组，按 Q1 §5.2 "精确打击致因，忌堆词"；按区取用，不全组同时塞）

```text
# A 油腻／塑料（防把光烘进 albedo）
plastic, waxy, airbrushed, beauty filter, over-smoothed, glossy, oily sheen,
specular gradient in base color, baked shadow, baked highlight, contact shadow,
HDR bloom, octane render, 3d render, CGI, photorealistic, oversaturated

# B 几何漂移
perspective distortion, fisheye, multiple objects, extra parts, floating pieces,
altered silhouette, shifted anchor, skewed grid, warped edges, new protrusion,
jittered outline, double outline, broken contour

# C 分区／语义漂移（含霓虹与乱码）
cross-material gradient, blended materials, wrong material region, random glow,
unlit emissive, neon, cyberpunk, holographic sign, glowing billboard,
text, letters, glyphs, numbers, symbols, unreadable lettering, mojibake,
watermark, logo, signature, people, animals

# D 笔触丢失
flat vector, pure flat colour, no brush texture, smooth fill, micro-photo detail,
photo artifacts, noise grain

# E 本项目常驻（style.json.negative）
heavy black outline, window glow, grid, frame, border, background scenery,
landscape, sky, blurry, low quality, jpeg artifacts
```

> `heavy black outline` 必须保留为负面：要的是**暗青阴影块**，不是纯黑描边 `[正身：Q1 §5.2]`。

---

## 8 验收判据

### 8.1 判据来源唯一化

**本文不新造门禁数字。** 所有判决阈值只在 `style.json.gates` 与 `Q1 §5.3` 定义一次，本文引用不复写、不改值；本文新增的结构检查项一律标 `[建议初值]` 或 `[设计]`，冲突时以上位文件为准（gate-rigor 第④问：唯一判据）。

### 8.2 判据表（引用正身，不重复定义）

| 维度 | 判据 | 来源 |
|---|---|---|
| 机位 | `pitch=55 / yaw=25 / roll=0`、`orthoSize=13`、`distance=44m`、`cameraDigest` 等于 style.json 锁定串；yaw 只作投影 | `[正身：art-world-v1.json + style.json]` |
| 栅格 | 结构 0.25m、挂点／细节 0.125m、地形 0.5m、高度吸附 0.05m；12m 块；世界坐标整数毫米 | `[正身：art-world-v1.json + style.json.modular]` |
| 材质 | 单件 ≤12 键（本件恰好 12）；`PALETTE` ≤29 且新键只追加；非 `EMISSIVE` 区发光像素 = 0 | `[正身：Q1 §5.3 + voxel-kits.mjs]` |
| 剪影几何 | AI albedo 的 alpha 与草模 `mask` IoU ≥0.90；原点行偏移 0px；占地变化 ≤1 体素 | `[正身：style.json.gates、Q1 §5.3]` |
| 自带光影 | `p95 ( abs(L_albedo − L_beauty) / 255 ) ≤ 0.3`，不透明像素 | `[正身：style.json.gates]` |
| alpha 羽化 | ≤2px | `[正身：style.json.gates]` |
| 色阶／笔触 | 单材质区主平台 3–5 档；单件 ≤96 色、全局 ≤256、色角色 48–64；50% 缩略边缘能量保留 ≥0.7 | 前三为 `[正身]`，边缘能量 `[正身：Q1 §5.3]` |
| 预算 | 源 PNG ≤4MB/件；8 通道同源同矩形；`manifestSchema=flux.sd-manifest/1` | `[正身：style.json.gates]` |
| 零文字／零霓虹 | 贴片无字、无数字、无 logo、无乱码笔画；唯一发光区为烟囱顶 `lamp`；无青紫霓虹与辉光 | `[设计]` + `[正身：style.json.negative]` |
| 五类几何／四类占用 | `solid/walkable/install/clearance/anchor` 齐全；净空被占返回 `Enabled=false` + `DisabledReason=clearance.occupied` + blocker + 毫米坐标 | `[设计]` + `[正身：W3-ENGINE-GATE.md]` |
| 记忆钩 | 96px 与 50% 缩略下可指认"两塔夹一烟囱 + 黄黑警示带"，且只有一个主钩 | `[设计]`，依据 `[正身：style.json.detailDensity]` |
| 状态变体 | 昼夜／天气／四季变体与草模共用 `depth/normal/material/mask/ao`；只换 albedo 笔触层／roughness／emissive | `[正身：Q1 §6.1]` |

### 8.3 gate-rigor 六问（新写判据必须自答）

| 问 | 本文件的答 |
|---|---|
| ① 标定依据 | 引用阈值的样本与分位来自本地实测：8 通道草模、192 色（48 角色×4 笔触档）、12 材质键、G3 的 IoU/bakedContrast 口径 `[正身：Q1 §2/§5.3]`。本文新增的记忆钩与挂点位置是**几何事实**（源码坐标），不是统计阈值；雾／光数值**未标定**，故一个都不写，只作报告项。 |
| ② 负控／反例 | 应拒样例清单：60°/yaw0 贴片、带文字／乱码笔画、霓虹或青紫辉光、非 `lamp` 区发光、阴影烘进 albedo、双物体、原点行偏移、13 个材质键、跨材质渐变、净空被 prop 占用。**本次未跑**（纯设计文档）→ 全部 `NOT ASSESSED`；落地时须 `G3` A/B 批真跑一次并把正反结果写回本节。 |
| ③ 能力边界 | 机检判不了"好不好看""像不像废土轻科幻""记忆钩动不动人""雾舒不舒服"——交缩略评审／人眼。本机无盲评与真人试玩记录，不得声称通过。 |
| ④ 唯一判据 | 阈值只在 `style.json.gates` / `Q1 §5.3` / `art-world-v1.json` 出现一次；本文只引用。若本文某行出现数字且标了 `[建议初值]`，它就不是判据。 |
| ⑤ 失效条件 | 不适用于非 12m 模块、非 55/25 机位、3D/PBR 支线（走 `WORLD-CLASS-BARS-v1.md §6`）；变体不重判机位；契约冲突未裁决前不报绿（见下）。 |
| ⑥ 验证记录 | 本次 **零渲染、零机检**：判据执行状态全 `NOT ASSESSED`。记录模板：`日期 / 命令 / 样本数 / IoU p50,p95 / baked p95 / 色数 / 反例命中数 / 通过数`。无记录=据说能跑，按未通过处理。 |

**冲突登记（只报告、不代决）**
1. `ugc-package.schema.json` 把 `pitchDeg=60 / yawDeg=0`，与 55/25 冲突；按定版实现应判负，不得放宽 `[正身：ENGINE-INTERFACE.md §四]`。
2. 样件 `aperture=2.6m` 与 `art-world-v1.json.doorHeightM=2.2m` 冲突，待 R5 `[正身：ART-OPT-REPAIR-SHOP]`。
3. **新发现**：场门净宽 1.5m < `doorWidthM=1.6m`；门前坡高 250mm > `stepUpToleranceM=0.2m`。本文按"人员检修口 + 坡道"定位，是否豁免由 R5 裁决；裁决前该入口不报 `walkable` 全绿。
4. `runtimeBudget` 在 style.json 标 `NOT_ASSESSED`，通道打包／压缩分档未定；G4 只判源 PNG ≤4MB，不宣称运行时达标。

### 8.4 本次明确 NOT ASSESSED

实机 60fps、GPU/内存预算、Prefab/碰撞/导航、跨块单实例实装、`blackout`/配额/私接的世界结算链、季节变体实拍、G4 通道打包压缩分档。本文不替这些块面作通过声明。

---

## 9 交接边界

- 本文是**概念设计**：不修改 `voxel-kits.mjs`、`style.json`、`art-world-v1.json`、任何 schema 或资产文件；后续落地须另立任务，走 G3 A/B 与 gate-rigor 补正后方可立闸。
- 下一棒：G3 受约束重绘（只交 albedo，其余 7 通道程序化回写）→ 缩略评审 → 五类几何／挂点数据化 → 世界侧变体接线。
- 任何把本文 `[建议初值]` 直接写进契约或门禁的动作，视为越过 D3 席位边界。

## 10 追加参考口径（CEO 点名）

用户追加要求：尤其参考废土二次元、未来科学、赛博机体、美式三维动画工作室、欧美 3A 工作室的设定。统一口径见 `silicon-earth/world/ugc/DESIGN/AESTHETIC-DEFINITION-v1.md` §12 参考库与 §13 反例边界；本单体取用边界：

- **未来科学 + 赛博机体**：只取"结构逻辑可读"（机房=提炼、变压器=配给、塔/电缆=输送），管线与散热片按功能分区，不堆发光、不做霓虹赛博；黄黑警示带是唯一警示语义。
- **废土二次元**：只取克制色板与磨损语义（氧化青绿/尘混凝土/橙锈），不做脏到不可读。
- **美式三维动画工作室 / 欧美 3A 工作室**：取形状语言与剪影优先、材质分区与光色分离；不取过度圆润幼态、不把 55/25 正交误读为透视或 60°。
- 冲突时服从 CEO 方向与 `art-world-v1.json` / `style.json` / D24；本节不新增阈值，所有判据仍按本文 `[锁]` 与 `[建议初值]` 标签执行。
