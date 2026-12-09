# 道具与模块化建筑套件概念规格 v1（PROP-ARCH-KIT-v1）

> 日期：2026-12-06 · 席位：游戏道具与模块化建筑概念总监 · 性质：**只写本件**。不改代码、不改契约、不改 schema、不烘资产、不登记 Work、不报验收通过。
> 对象：`silicon-earth/world/ugc/tools/voxel-kits.mjs` 的 `KITS` 全 16 件（建筑 4 / 地面 4 / 道具 5 / 自然 1 / NPC 2），即 `asset.prompts.json` 的 16 个 id。
> 权威顺序：`silicon-earth/CONTRACTS/art-world-v1.json` > `silicon-earth/world/ugc/style.json` > `DECISIONS.md` D18/D22/D24 > `silicon-earth/world/ugc/DESIGN/*`（AESTHETIC-DEFINITION-v1 / PROFESSIONAL-ART-STUDY-v1 / COLOR-DIRECTION-v2 / WORLD-UNDERSTANDING-v1 / 四份 `BUILDINGS/*-CONCEPT-v1` > `silicon-earth/world/ugc/CONCEPT/*` > 本件。冲突按权威顺序裁决，本件不自造结论。
> 几何真相：`tools/voxel-kits.mjs`；能力接口真相：`REVISION-20261205/ENGINE-INTERFACE.md`、`W3-ENGINE-GATE.md`。

## 0 标签、用词与引用规则

| 标签 | 含义 |
|---|---|
| `[CANON]` | 可在明列正典中逐字指出（契约 / style.json / 源码 / 上游概念件）。直接引用，不重新证明，也不降格。 |
| `[读件]` | 2026-12-06 对 `tools/voxel-kits.mjs` 只读执行 `buildKits()` 得到的逐件事实（材质键集合、键数、`voxelM`、`anchor`、坐标）。属事实；与概念件描述冲突时以源码为准，并登记差异。 |
| `[INFERRED]` | 由正典推导的美术转译、`[M*]`/`[B*]`/`[建议初值]`，以及本席的综合判断。**不是正典、不是硬闸**，不得写进契约或门禁。 |
| `[NEEDS CEO]` | 正典互斥、数据缺失或超出本席权限。写"待裁决"，不自行选边。 |

**用词禁令** `[CANON]`：禁用「高级 / 更好看 / 电影感 / 氛围感 / 精致 / 质感拉满 / 炫酷 / 史诗 / 干净 / 脏 / 有味道 / 到位」。本件中题目里的「AAA 级」只按 §1.5 的可检代理理解，不作形容词使用。每个形容词必须绑定数值、工具或可指认画内位置。
**证据规则** `[CANON]`：盲评结论带图路径与 sha256；技术 PASS 不覆盖审美判负，审美判负亦不得由技术 PASS 抵消。本件零出图、零机检，所有验收状态 `NOT ASSESSED`。

---

## 1 不可动的地基：12m 块与 0.25 / 0.125 栅格

### 1.1 尺寸与栅格

| 项 | 值 | 来源 |
|---|---|---|
| 装配块 | 12 m × 12 m；4×4 块 = 48 m 工坊域 | `[CANON]` art-world-v1.json `workshop` |
| 结构格 | 0.25 m = 250 mm（`VOXEL_M=0.25`） | `[CANON]` art-world-v1.json `voxel` / 源码 |
| 挂点格 / 细节格 | 0.125 m = 125 mm；只用于收口、挂钩、面层与贴花，**不做承重体素** | `[CANON]` art-world-v1.json `voxel` / CORNER-SHOP §1 |
| 标高吸附 | 0.05 m = 50 mm | `[CANON]` art-world-v1.json `terrain` |
| 地形格 | 0.5 m；相邻块共享边顶点，同坐标高度逐位相等 | `[CANON]` art-world-v1.json `terrain` |
| 坐标存储 | 世界坐标整数毫米；XZ 地面、Y 向上 | `[CANON]` art-world-v1.json `units` |
| 体素计数 | 12 m 块 = 48×48 体素；地面件为 48×48×1（y=0 一层）；8×8 m 单体 = 32×32 体素，块内退 2 m | `[读件]` / `[CANON]` 四份建筑概念 |
| 门 / 路缘 / 台阶 | 门 1.6 × 2.2 m；路缘 0.15 m；上台阶容差 ≤0.2 m | `[CANON]` art-world-v1.json `fixtures` |
| 世界朝向 | 0 / 90 / 180 / 270；相机 yaw 25° 只作投影，不进世界朝向 | `[CANON]` art-world-v1.json `placement` |

### 1.2 机位与光栅

正交；Euler(55°, 25°, 0°)；`orthographicSize=13`；`distance=44 m`；`cameraDigest = sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`；96 px·m⁻¹；12 m 块 = 1152 源像素 `[CANON]` style.json / art-world-v1.json。相机只 pan，不 zoom / yaw `[CANON]`。
`anchor`（世界原点落在画幅高度的比例）：默认 0.8；12 m 深地面/满块件取 0.985；`shop-repair` 实测 0.95（0.93 会切屋脊）`[读件]`。

### 1.3 渲染可见面口径（造型的第一约束）

渲染器**只画顶面与朝南（−z）面**；因此屋脊只能沿 X，台阶 / 坡面必须朝南才可见；悬挑会挡住身后的墙，挂点须落在檐下或顶面 `[CANON]` 源码文件头 + 四份建筑概念。任何"藏在北墙或东西立面"的状态线索在定版机位下不可读，本规格不接受。

### 1.4 材质与通道硬约束

- 单件材质键 ≤12；`PALETTE` 当前 **28 键**、上限 29；新键只能追加在末尾（材质通道灰度 = 序号 × 9，改序号旧图对不上）`[CANON]` 源码约束 / `[读件]` 计数。
- `EMISSIVE = { glassLit, sign, lamp }` `[CANON]` 源码；非 EMISSIVE 区发光像素 = 0 `[CANON]` style.json.gates。
- 8 通道同源同矩形：`beauty / albedo / normal / depth / mask / material / emissive / ao`；albedo 只含基色 + 笔触，无 AO / 接触影 / 窗光 / 时刻色；normal 仅 4 轴；AO 4 档 `[CANON]` AESTHETIC §7 / Q1。
- 预算：源 PNG ≤4,194,304 B；alpha 羽化 ≤2 px；IoU ≥0.90；`p95 |L_albedo − L_beauty| / 255 ≤ 0.3`；色角色 48–64（target 56）、全局像素色 96–256（target 192）、单件 16–96 `[CANON]` style.json.gates / raster。`runtimeBudget` 仍 `NOT_ASSESSED` `[CANON]`。

### 1.5 「AAA 级」的可检代理（不是口碑指标）

家族内零漂移（机位 digest、色 hex、描边宽度、笔触宽度带一致）；单件 ≤12 材质族 / ≤96 色 / ≤4 MB；50% 缩略保住剪影 + 恰好 1 个记忆钩；每栋 ≥1 个可参与接口与 ≥3 个生长状态 `[CANON]` AESTHETIC §1；口碑、CCU、成本不在本件范围。

---

## 2 现有 KITS 清单（16 件，逐件读件）

下表 `voxelM` / `anchor` / 键数 / 材质键为 2026-12-06 只读执行 `buildKits()` 的实测输出 `[读件]`；尺寸取 `asset.prompts.json` `[CANON]`。

| # | id | kind | asset | voxelM | anchor | 键数 | 材质键（源码实际集合） |
|---:|---|---|---|---:|---:|---:|---|
| 1 | `shop-repair` | building | `bld-repair-01` | 0.25 | 0.95 | 12 | brick glass leaf metal roof roofDark sign stone teal trim wall wood |
| 2 | `station-power` | building | `bld-power-01` | 0.25 | 0.985 | 12 | brick brickDark glass hazard lamp metal metalDark roof roofDark stone stoneDark trim |
| 3 | `shop-corner` | building | `bld-shop-02` | 0.25 | 0.8 | 12 | brick glass metal roofDark sign stone stoneDark trim wall wallDark wood woodDark |
| 4 | `house-gable` | building | `bld-house-01` | 0.25 | 0.8 | 12 | brick brickDark glass leaf leafDark metalDark stone teal trim wall wallDark wood |
| 5 | `ground-road` | ground | `gnd-road-01` | 0.25 | 0.985 | 7 | asphalt coal hazard metal metalDark roofDark stoneDark |
| 6 | `ground-sidewalk` | ground | `gnd-sidewalk-01` | 0.25 | 0.985 | 6 | coal hazard metalDark stone stoneDark trim |
| 7 | `ground-lot` | ground | `gnd-lot-01` | 0.25 | 0.985 | 7 | coal leaf leafDark stone stoneDark trim wallDark |
| 8 | `ground-grass` | ground | `gnd-grass-01` | 0.25 | 0.985 | 5 | grass hazard leaf leafDark trim |
| 9 | `lamp-street` | prop | `prop-lamp-01` | 0.25 | 0.8 | 3 | lamp metal stone |
| 10 | `sign-standing` | prop | `prop-sign-01` | 0.25 | 0.8 | 4 | lamp stone trim woodDark |
| 11 | `crate-stack` | prop | `prop-crate-01` | 0.25 | 0.8 | 5 | brick metal metalDark wood woodDark |
| 12 | `bench-park` | prop | `prop-bench-01` | 0.25 | 0.8 | 3 | metalDark wood woodDark |
| 13 | `fence-iron` | prop | `prop-fence-01` | 0.25 | 0.8 | 4 | metal metalDark stone trim |
| 14 | `tree-street` | nature | `nature-tree-01` | 0.25 | 0.8 | 3 | leaf leafDark trunk |
| 15 | `resident-fine` | npc | `npc-resident-01` | **0.125** | 0.8 | 5 | roof roofDark skin teal tealDark |
| 16 | `mechanic-fine` | npc | `npc-mechanic-01` | **0.125** | 0.8 | 7 | metal roofAlt roofDark skin tealDark trim woodDark |

**读件补充**：`buildKits()` 输出 16 件与 `asset.prompts.json` 的 16 个 id 一一对应；四栋建筑均恰好 12 键、**无余量**，新增挂点不得引入第 13 键 `station-power` `[CANON]` POWER-STATION §2。两件 NPC 用 0.125 m 细体素（14 格 = 1.75 m），其余 14 件用 0.25 m `[读件]`。

**尺寸口径**：地面 4 件 12×12 m；`bld-power-01` 12×12 m；`bld-repair-01` 8×8 m（台基 8.5 m × 8.5 m `[读件]`）；`bld-shop-02` / `bld-house-01` 8×8 m；`prop-lamp-01` h6 m；`prop-sign-01` h2.5 m；`prop-crate-01` 1×1 m；`prop-bench-01` 2×0.6 m；`prop-fence-01` 2 m；`nature-tree-01` h8 m（`asset.prompts.json`）；NPC h1.75 m `[CANON]`。
**冲突登记**：`streetTree()` 注释标"约 5 m"，`asset.prompts.json` 标 h8 m `[读件]` vs `[CANON]`；按 `asset.prompts.json` 记录，实际高度须以渲染 meta 复核，本件不裁决 `[NEEDS CEO]`。

---

## 3 五几何与四占位（接口底座）

五类几何：`solid / walkable / install / clearance / anchor`；四类占用：`solid / walkable / install / clearance`——**`anchor` 不是占用类，无体积、不产生占用** `[CANON]` style.json.modular / ENGINE-INTERFACE §三 / W3 §二.4。

| 几何类 | 本套件含义 | 占用 | 判定口径 |
|---|---|---|---|
| `solid` | 台基、主体墙、屋顶、烟囱、水箱、货箱、树篱、地面底板 | `solid` | 参与碰撞；不按 sprite alpha 自动生成 Collider `[CANON]` |
| `walkable` | 门口踏步、门前带、装卸平台、地面件顶面、屋顶检修带 | `walkable` | 另取行走面；踏步高差 ≤0.2 m；坡高 250 mm 须按坡道处理并登记豁免 `[CANON]` + POWER-STATION §8.3 |
| `install` | 门柱帽、雨棚挂点、吊点梁与挂钩、法兰、表计位、电缆终端、分段导光边 | `install` | 0.125 m 吸附；可挂件但不得改主体剪影与材质键数 `[CANON]` + 四份建筑概念 |
| `clearance` | 门前、检修带、场内通道、塔基回转、角眼视廊、雨棚下、维修台前 | `clearance` | 被 `solid`/`install` 占用即禁用能力，**不自放行** `[CANON]` W3 §二.6 |
| `anchor` | `entry`、`service`、`sign.south.rail`、`gh-balcony-rail` 等定位点 | 无 | 仅定位；坐标写整数毫米，吸附 0.125 m `[CANON]` |

**净空被占的标准响应** `[CANON]` W3 §二.6：`Enabled=false` + `DisabledReason=clearance.occupied` + blocker `instanceId` + 格位毫米坐标。实例自身的实体不算 blocker；同一 XZ 不同 Y 不互撞（墙牌共面不同高）。

**事件接口纪律** `[CANON]` CORNER-SHOP §5 / POWER-STATION §1 / W3：作者包**禁写** `effects`/`affects`；作者只提参数与挂点，状态由世界侧写入并派生；状态切换只换**预烘变体**（albedo 笔触层 / roughness / emissive），`depth / normal / material / mask / ao` 一律复用草模原件；玩家机不跑 AI、不实时改几何。

---

## 4 每类视觉语法

### 4.1 建筑（4 件）

1. **三段剪影** `[INFERRED]` AESTHETIC §3.1：①地面接触线（落 `groundRowPx`，0.05 m 吸附）②中段功能槽（门 1.6×2.2 m）③顶部记忆钩（全件唯一，上半部，面积 3–12% 不透明像素）。任一段在缩略中消失即不交付。
2. **主体量** 切角长方体，切角 0.25 m 整数倍；上窄下宽；外露斜撑 / 竖撑 ≥2 处方向与切角同向；不得出现无支撑悬空体块 `[INFERRED]` AESTHETIC §3.1。
3. **一件一钩**，四件各自锁定，不得互换或叠加：
   - `bld-repair-01`：敞开的维修台 + 外壳打开的轮毂 + 三个空挂槽；第二锚为**无字齿轮圆徽** `[CANON]` REPAIR-SHOP §0。`[读件]` 注意：源码 `repairShop()` 无机械臂 / 机器人 / 齿轮徽体素，概念与草模存在缺口（§8.3）。
   - `bld-power-01`：**左塔—中烟囱—右塔**三点剪影 + 横过机房南脸的黄黑警示带；"两塔夹一烟囱"是唯一钩 `[CANON]` POWER-STATION §3。
   - `bld-shop-02`：**「角眼」**——南东角 3 级 × 2 体素斜切 + 贯穿两层的折线玻璃角窗 + 每级一条 1 体素青绿导光边连成折线 `[CANON]` CORNER-SHOP §0。`[读件]` 源码 `cornerShop()` 仍有条纹雨棚与 `sign` 假字形带，概念为改版意图（§8.3）。
   - `bld-house-01`：阳台晾衣绳上**一件**青绿衣物（`teal`，x11–12 / y14–15 / z4）`[CANON]` GABLE-HOUSE §1。
4. **可读纪律**：只顶面与南面承载语义；顶面是第二信息面（天窗、烟囱顶灯、压顶、油箱顶）；屋檐比墙外伸 1 体素会挡住上沿，挂点低于檐 `[CANON]` POWER-STATION §3。
5. **反样板间**：不画人、不摆拍家具、不加第二记忆钩；不做圆润卡通小屋、对称等高双烟囱、三雨棚、满墙橙黄条纹 `[CANON]` PROFESSIONAL §2.5。

### 4.2 地面（4 件）

- 48×48×1 体素、y=0 一层，**材质即地表**；`ground(m, fn)` 逐格由 `fn(x,z)` 给出；`hash` / `vnoise` 给确定性色差，同坐标永远同结果 `[读件]`。
- 只顶面可见，因此无"物体剪影"语义，也无坡面 / 台阶语义。记忆钩按**表面母题**读取 `[INFERRED]`：road=井盖 + 中线虚线（带磨损）+ 雨水口；sidewalk=4×4 板缝 + 盲道 + 排水格栅；lot=旧水泥板 + 车辙 + 砾石斑；grass=三种绿值噪声色块 + 稀疏花点。
- 拼贴纪律：相邻块共享边顶点、同坐标高度逐位相等；纹理可平铺，不得在块边出现断缝或孤立高对比图形 `[CANON]` art-world-v1.json `terrain` + `[INFERRED]` 平铺要求。
- 键数 5–7，远低于 12，余量留给季节 / 湿润笔触而非新材质键 `[读件]`。

### 4.3 道具（5 件）

- 0.25 m 结构 + 0.125 m 细节；3–5 键；一件一钩 `[读件]`：lamp=自发光灯头（`lamp`）；sign=留空米白面板 + 顶灯；crate=三层开盖箱 + 露出的工具；bench=两条木座面 + 金属脚；fence=石帽柱 + 隔格竖栏空隙。
- 道具是**接口的物理载体**：挂点 / 净空 / 能力位主要由这一类承载；但源码未为 5 件声明 anchor id，本规格**不代为发明**，由实现席按 `^[a-z][a-z0-9-]{2,47}$` 补登 `[读件]` + `[CANON]` idPattern。
- 道具不写可读文字；招牌面板留空供 UGC 另挂作品 `[CANON]` CORNER-SHOP §4.4。

### 4.4 自然（1 件）

- `streetTree()`：树干 2×9 体素，树冠 `sphere(r=6)` 且 `(x+2y+z)%7==0` 留零星空隙、下半用 `leafDark` `[读件]`。视觉语法 = 短干 + 分层块状冠 + 冠内空隙；不做逐叶、不做真人树形照片细节。
- 关键差异：唯一将"自然侵入"作为主体的套件；`leaf/leafDark` 同时用于建筑接缝草与住宅树篱，跨件色档必须一致 `[CANON]` AESTHETIC §5。

### 4.5 NPC（2 件）

- 0.125 m 细体素；14 格 = 1.75 m；躯干 5 宽、手臂在 x=2 / 8、头 y10–13；鞋头朝南 `[读件]`。
- `resident-fine` 5 键（工装裤 + 青绿衬衫 + 肤色头手）；`mechanic-fine` 7 键（青绿连体工装 + 蓝灰衬衫 + 工装腰带 + 皮靴 + 帽檐 + 右手扳手）`[读件]`。
- **NPC 不进入建筑资产**：建筑 albedo 出现 `people/characters` 即判负；NPC 是独立套件，无脸细节、不做幼态吉祥物比例 `[CANON]` AESTHETIC §13 / style.json.negative。

---

## 5 材料分区：28 材质键 → 9 色板角色

`style.json.paletteRoles` 九角色 hex 为唯一色锚 `[CANON]`。下表把源码 28 个材质键映射到角色，**映射为本席推导** `[INFERRED]`（部分映射已在四份建筑概念中明示，仍以角色 hex 为准）。角色 ≠ 材质键：单角色可在材质区内做 3–5 档笔触，不新增键。

| 色角色 | hex | 归属材质键（源码键名） | 在本套件中的语义 |
|---|---|---|---|
| `rustEnamel` | `#C65A2E` | `brick` `brickDark` `wood` `woodDark` `trunk` | 砖机房 / 烟囱 / 围墙 / 瓦垄 / 旧木 / 树干；掉漆露底用 `oxideTeal` |
| `oxideTeal` | `#4A7C82` | `teal` `tealDark` `roof` `roofAlt` `metal` `metalDark` | 氧化金属、暗青阴影体块、百叶 / 晾衣 / 雨棚；**阴影块而非黑描边** |
| `signalCyan` | `#6FD3D6` | `sign`（EMISSIVE）、`glass` 的低饱和反射侧 | 可交互 / 导光；仅 EMISSIVE 区发光，面积 ≤5% |
| `dustConcrete` | `#A7A196` | `stone` `stoneDark` `wall` `wallDark` `trim` `asphalt` | 台基 / 墙 / 窗框 / 路面 / 石帽；接缝积尘与 `sageWeeds` |
| `charcoalOpenings` | `#262A2C` | `roofDark` `coal` `glass`（洞口平色） | 洞口、凹槽、电缆、煤黑描边；**不得当阴影色** `[CANON]` AESTHETIC §4 |
| `animeCream` | `#E8DCC4` | `trim`（亮档）、`glassLit`（暖光侧） | 受光面 / 石框 / 陶瓷绝缘子 / 手绘高光形状 |
| `hazardOchre` | `#D8A93A` | `hazard` | 警示带 / 门槛 / 压顶 / 中线 / 过载热斑；全场唯一高饱和强调色 |
| `sageWeeds` | `#7E8B6A` | `leaf` `leafDark` `grass` | 自然侵入、树冠、花坛、缝内草；50% 缩略仍是整团 |
| `skinWarm` | `#E8B89A` | `skin` `lamp`（暖白核心） | 人物头手；灯具暖白非冷蓝 |

**发光归属** `[CANON]`：`EMISSIVE = { glassLit, sign, lamp }`。`station-power` 只用 `lamp`（烟囱顶 3×3 航空灯），夜间窗玻璃保持不发亮 `[CANON]` POWER-STATION §2；`house-gable` 源码无 `glassLit`，夜光须由窗区几何生成 emissive，**禁止换成第 13 键** `[CANON]` GABLE-HOUSE §4.3。

**分区工艺** `[CANON]` AESTHETIC §5 / Q1：引擎 ID 图 `material = matId × 9` 不动；AI 条件用独立伪彩语义图（族间色相 ≥30°、明度一致、最近邻缩放，禁双线性）；逐族二值 mask 内缩 2 px 为安全区，边界区只许改色不许改形；跨材质渐变 ≤1%、分区一致率 ≥0.95 为 `[INFERRED]` 建议初值，**未立闸**。

---

## 6 磨损逻辑：两层、按功能、确定性

### 6.1 两层分离

| 层 | 谁负责 | 可改什么 | 禁改什么 |
|---|---|---|---|
| 体素层 | `voxel-kits.mjs`（程序化锁死） | **只换材质键**：`(x*3+z*5)%5` 瓦垄深档、`(x*7+z*13+y*5)%11` 深砖、`(x*5+y*3)%13` 墙色差、`hash>0.22` 中线磨损、补丁描边、裂缝、树冠空隙 `[读件]` | 不改体素位置、不改键数、不改 anchor、不改剪影 |
| albedo 笔触层 | AI，仅安全内区 | 边缘掉漆带 0.03–0.08 m、缝内积尘与草屑、3–5 档明度、笔触方向 `[CANON]` AESTHETIC §5–§6 | 不跨材质渐变、不把 AO / 接触影 / 窗光画进底色、不改材质归属 |

### 6.2 磨损按功能发生（谁在这里、修什么、修到哪一步）

`[INFERRED]` 以下均从源码已有材质替换与四份建筑概念的语义锚推导，不是新体素：

| 功能区 | 可指认的磨损证据（源码已有） | 语义 |
|---|---|---|
| 通行面 | 踏石缝草、门前坡警示漆、中线虚线磨损 `hash>0.22` | 被反复走过 |
| 载荷 / 装卸 | 卷帘门横档奇偶分色、货箱角铁与 X 压条、吊点梁 | 被反复使用 / 挂过东西 |
| 水 / 湿区 | 雨水口栅条、排水格栅、路缘石、墙基石压边 | 长期受水与积尘 |
| 热 / 能量 | 烟囱箍带 `y%8`、`金属散热片交替`、电缆 `roofDark` 斜线 | 长期运行 / 配额状态 |
| 自然侵入 | `lotGround` 草斑、`gableHouse` 树篱、花坛 `teal/trim` 花点 | 有人管或没人管 |

### 6.3 纪律

1. 磨损**不新增材质键**、不改剪影、不改锚点、不改四类占用 `[CANON]`。
2. 磨损只在材质区内与接缝 / 边缘出现；跨材质渐变即 Reject `[CANON]` AESTHETIC §9。
3. 净空盒内**不得**用"堆磨损道具 / 杂物"充填：净空是 `clearance`，被占即禁用能力 `[CANON]` W3。
4. 磨损笔触宽：主 8–24 px、次 3–8 px（96 px·m⁻¹ 下 0.08–0.25 m / 0.03–0.08 m）；<2 px 高频在 50% 缩略视为丢失 `[INFERRED]` AESTHETIC §6.2。
5. 一次只改一个变量（方向 / 明度档 / 磨损形态择一），禁止"整体再润一遍" `[CANON]` AESTHETIC §6.6。

---

## 7 挂点 / 净空 / 事件接口

### 7.1 已声明的挂点（只列正典明示，不代发明）

| 资产 | 挂点 / 锚点 id | 位置与用途 | 来源 |
|---|---|---|---|
| `bld-power-01` | `entry`、`yard-entry`、`service`、`meter-a`、`tap-b`、`feed-a`/`feed-b`、`exhaust-a`、`roof-a`/`roof-b` | `meter-a` 在檐下 y14–15（低于檐 y18）；`tap-b` 贴内墙不越剪影；`exhaust-a` 是唯一 emissive 区 | `[CANON]` POWER-STATION §5.3 |
| `bld-shop-02` | `entry.south`、`loading.west`、`sign.south.rail`、`corner.hook.eye`、`hoist.west` | 空白挂轨零字形；挂钩 `x=3+½`；吊点梁静态非机械臂 | `[CANON]` CORNER-SHOP §4–§5 |
| `bld-house-01` | `gh-entry-front`、`gh-porch-post-l`/`gh-porch-post-r`、`gh-balcony-rail`、`gh-window-south` | 门柱只挂小件（≤1 体素）；窗区只标区域不改 albedo | `[CANON]` GABLE-HOUSE §4.2 |
| `bld-repair-01` | `entry` `[6.0,0.15,0]`、`service` `[8.0,0.9,-1.2]`、雨棚 `[6.0,2.6,0]`、3 个空挂槽 | 服务净空被占则 `service.repair` 禁用 | `[CANON]` REPAIR-SHOP §5 |
| 其余 12 件 | **源码未声明 anchor id** | 本规格不代为发明；由实现席按 idPattern 补登并走采用链 | `[读件]` / `[CANON]` |

### 7.2 净空（被占即禁用，不是提示）

- `bld-power-01`：卷帘门前 3.0×1.5 m 高 2.75 m；变压器 A/B 检修带各 1.0×2.25 m；场内通道 1.25×3.5 m；塔基回转 1.25 m + 0.5 m 环。靠墙侧无检修净空，禁止在围墙侧再贴 prop `[CANON]` POWER-STATION §5.2。
- `bld-repair-01`：门前 `[4.5,0,-1.6 → 7.5,2.2,0]`；雨棚下 `[3,0,-2.5 → 9,2.2,0]`；维修台前 `[7.0,0,-2.0 → 8.9,1.8,-0.5]`；机械臂回转扇形。测试货架放进净空必须 `enabled===false` `[CANON]` REPAIR-SHOP §5 / §8.4。
- `bld-shop-02`：门前 2 m、装卸 2 m、角眼视廊局部 `x≥20 && z≤14`、屋顶检修 1 m `[CANON]` CORNER-SHOP §4.5。
- `bld-house-01`：门前 `x13–19/z0–6/y0–9`、阳台下 `x10–21/z4–6/y0–9`，`clearance` 盒内 `solid` 体素数 = 0 `[CANON]` GABLE-HOUSE §4.1 / §7。

### 7.3 事件接口与状态变体

| 世界状态 | 视觉读法（零文字） | 通道变化 | 挂点 |
|---|---|---|---|
| 标称供能 | 两变压器散热片全露、烟囱灯暖白慢亮、警示带连续 | 无 | — |
| 配额收紧 | 一侧散热片被盖板遮住；表计搪瓷标记由氧化青转赭黄（哑光） | albedo 笔触 + roughness | `meter-a` |
| 尖峰 / 过载 | 电缆斜线与套管顶赭黄热斑（画在 albedo 的色块，**非 emissive**） | albedo 笔触 | `feed-a`/`feed-b` |
| 黑市私接 | 多出一支贴墙支线，仍在同一剪影与 mask 内，不新增第二个物体 | albedo 笔触 | `tap-b` |
| 断电 | 航空灯 emissive 区清零；窗玻璃保持不发亮 | emissive | `exhaust-a` |
| 有人住 / 记得 / 记错 / 没人管（住宅） | 衣物在 / 只剩空绳 / 换 `trim` 米白 / 绳断 | emissive 选择、植物色角色、挂点占用三处，不改剪影 | `gh-balcony-rail` 等 |

`[CANON]` POWER-STATION §1 / GABLE-HOUSE §1 / WORLD-UNDERSTANDING §0–§2：两公理"使用沉淀 / 死亡即记忆断裂"必须落在可读痕迹上；只表现"有很多建筑"即降格为普通沙盒。

---

## 8 套件家族一致性

### 8.1 跨 16 件不变量（家族零漂移）

机位 digest / 96 px·m⁻¹ / 0.25–0.125–0.05 m 栅格 / 整数毫米 / 四档世界朝向 / 9 角色 hex / 3–5 明度档 / 主笔 8–24 px 次笔 3–8 px / 1 px 暗青收边而非黑描边 / 一件一钩 / 零文字 / 单件 ≤12 键 / 8 通道同源同矩形 / alpha 真透明 ≤2 px 羽化 `[CANON]` style.json + AESTHETIC §9。

### 8.2 家族差异（一眼同族，不同记忆点）

| 家族 | 主导角色 `[INFERRED]` | 身份语法 | 明确不继承 |
|---|---|---|---|
| 维修铺 | `oxideTeal` + `rustEnamel` 点色 | 深洞口 + 斜吊臂 + 无字齿轮徽；条纹雨棚**仅一条** | 四层楼、三雨棚、机械臂空载 |
| 发电站 | `rustEnamel` + `hazardOchre` 唯一黄 | 两塔夹一烟囱 + 黄黑警示带 | 霓虹、发光招牌、第二主角 |
| 街角店 | `animeCream` + `signalCyan` 导光边 | 角眼折线亮边 + 空白挂轨 | 雨棚、机械臂 / 机器人、齿轮徽、人字顶 / 烟囱、橘锈 |
| 住宅 | `rustEnamel` 瓦 + `sageWeeds` | 阳台一件青绿晾衣 | 第二件衣物、门柱变招牌、加层 |
| 地面 | `dustConcrete` / `charcoalOpenings` | 表面母题而非物体剪影 | 地面摆道具、块边断缝 |
| 道具 | 随宿主家族 | 一件一钩、3–5 键 | 可读文字、第二个物体 |
| NPC | `oxideTeal` + `skinWarm` | 0.125 细体素、无脸细节 | 幼态吉祥物比例、进入建筑资产 |

### 8.3 草模 vs 概念缺口登记（本件只报告，不改代码）

| # | 项目 | 源码 `[读件]` | 概念 `[CANON]` | 处置 |
|---:|---|---|---|---|
| 1 | `shop-corner` 雨棚 / 字形 | 有条纹雨棚 + `sign` 假字形带 | 零雨棚、零字形、空白挂轨 | 概念为改版意图；落地须实现席改函数并重出 8 通道 |
| 2 | `shop-corner` 材质键 | `brick` `woodDark`（无 `metalDark`/`glassLit`） | 概念列 `metalDark` `glassLit`（无 `brick`/`woodDark`） | 两版均为 12 键；差异须 reconciliation，本件不裁决 |
| 3 | `shop-repair` 机械臂 / 机器人 / 齿轮徽 | 函数体无对应体素 | D1 / PROFESSIONAL 作为唯一记忆钩 | 缺口；概念与草模未对齐 |
| 4 | `house-gable` 前门 | 4 体素 = 1.0 m 宽、8 体素 = 2.0 m 高 | 契约 1.6 × 2.2 m；概念拟 7 / 9 体素 | 待实现席 reconcile，落地前不报 walkable 全绿 |
| 5 | `station-power` 场门 / 坡 | 净宽 1.5 m、坡高 250 mm | 契约门宽 1.6 m、踏步容差 ≤0.2 m | 按"人员检修口 + 坡道"定位，豁免由 R5 裁决 |
| 6 | 16 套件机位遗留 | `ugc-package.schema.json` 钉 60°/yaw0 | 定版 55/25 | 既有冲突，按定版判负，不得靠放宽机位绕过 `[CANON]` ENGINE-INTERFACE §四 |
| 7 | v5 替代色板 | 未进 `style.json` | `COLOR-DIRECTION-v2` 提 70/20/10 低饱和 remap | 仅概念图有效；`sootCharcoal` 主导暗部与 `charcoalOpenings`「不得当阴影色」互斥 `[NEEDS CEO]` |

---

## 9 Hero 件优先级

`[INFERRED]` 排序依据：接口复杂度 × 概念成熟度 × 12 键压力 × 生长态潜力；属本席制作排序，不是门槛。风格冻结必须在 Hero 过 G3 与盲评之后，其余件复用已冻 seed、一次只改一个变量 `[CANON]` AESTHETIC §10 S7/S8。

| 优先 | 资产 | 理由（可指认） |
|---:|---|---|
| **P0 Hero** | `bld-repair-01` | 首街第一处 UGC 服务点；`service.repair` 能力 + 3 空挂槽 + 维修台；12 键无余量；anchor 0.95 有实测余量；Q1 / ART-OPT 工艺资料最全 |
| P1 | `bld-power-01` | 12 m 满块压力件；12 键恰好用满；五几何与挂点最全（8 类挂点）；12 m 深块 anchor 0.985 上沿验证 |
| P2 | `bld-house-01` | 住宅"有个地方属于你"；≥3 生长态；四窗 + 晾衣钩；但门洞需先 reconcile |
| P3 | `bld-shop-02` | 家族差异件；空白挂轨是 UGC 承载面；须先清雨棚与假字形 |
| P4 | 4 件地面 | 拼贴基底；先于建筑验证共享边 / 平铺 |
| P5 | 5 件道具 | 挂点物理载体；单件 3–5 键，可批量出变体 |
| P6 | `nature-tree-01` | 唯一自然件；高度口径须先复核 |
| P7 | 2 件 NPC | 0.125 细体素独立管线；不进建筑资产，可后置 |

---

## 10 Reject Checklist

### 10.1 硬拒（命中即不交付，不进 Work / 交付 / 证据）`[CANON]`

1. 机位非正交 55/25/0、`cameraDigest` 不一致、出现透视收敛 / 鱼眼；或沿用 60°/yaw0 遗留口径。
2. 可读文字 / 拉丁 / 汉字 / 数字 / 伪字形 / 二维码 / 条形码 / 签名 / 水印；`sign` 假字形带；第二枚图形徽。
3. 霓虹 / 青紫辉光 / HDR bloom / `signalCyan` >5% 或非 EMISSIVE 区发光；夜景窗光画进 albedo。
4. albedo 出现投影 / 接触影 / AO / 高光渐变 / 蜡感；`p95 |L_albedo − L_beauty|/255 > 0.3`。
5. 第二物体 / 新增突起 / 剪影漂移 / 原点行偏移 ≠0 px / 占地变化 >1 体素 / IoU <0.90。
6. 第 13 个材质键；跨材质渐变；材质 ID 被 AI 改写；normal 轴 ≠4；AO 非 4 档；alpha 羽化 >2 px；双线 / 断线 / 纯黑描边。
7. 色板外颜色（粉 / 紫 / 霓虹绿 / 非色板青 / 三高饱和平均铺开）；单件 >96 色；全局 >256 色。
8. 净空被 `solid`/`install` 占用却静默放行；作者包内写 `effects`/`affects`；变体重算几何而非只换预烘通道。
9. 一件多个记忆钩；把建筑变成圆角等距 icon / 3D 渲染感 / 样板间摆拍；NPC 进入建筑 albedo。
10. 招牌雨棚（街角店）、机械臂空载、四层楼、三雨棚、对称等高双烟囱——按家族分别命中即拒（§8.2）。

### 10.2 报告项（只记录，不得当门禁）`[INFERRED]`

- 角眼 576² 边缘能量保留 ≥0.7；256² 五人评审 ≥4 人第一落点为记忆钩。
- 材质族分类一致率 ≥0.95、跨区渐变像素 ≤1%；50% 缩略边缘能量保留 ≥0.7。
- 面积带：`rustEnamel` 15–40%、`oxideTeal` 10–30%、`dustConcrete` 20–45%、`animeCream` 5–20%、`charcoalOpenings` ≤10%、`hazardOchre` ≤5%、`sageWeeds` ≤10%、`skinWarm` ≤3%、`signalCyan` ≤5%。
- 70/20/10 低饱和色脚本占比（仅概念图 v5，未进 style.json）。
- 上述全部为 `[建议初值]`，**未经 A/B 与 gate-rigor 六问不得写进契约或阻断门禁**。

---

## 11 Seedream Pro 生成提示词（待验组装稿）

### 11.1 边界

`[INFERRED]` 上游件**没有任何 Seedream Pro 运行记录或参数标定**；以下是把 `style.json.prompt` 的 CANON 前缀 / 后缀、`COLOR-DIRECTION-v2 §4` 的 v5 核心段、`PROFESSIONAL-ART-STUDY §3` 的形状段、AESTHETIC §5 的材质段组装成的**待验提示词**，不是已验证配方。尺寸 / seed / 步数不在本件范围；拿不到 history receipt 与实测值前不得声称通过。AI **只交 albedo**，其余 7 通道程序化回写 `[CANON]` Q1 §6.1。

### 11.2 主模板（正向，按块组装）

```text
[1 风格前缀 · CANON, style.json.prompt.stylePrefix]
wasteland light science-fiction game asset, Western AAA Studio-style fixed orthographic top-down view,
brush-painted heavy impasto texture, cartoon PBR, anime-leaning colour palette,
isolated modular world asset

[2 镜头 · CANON, art-world-v1.json + style.json]
Fixed orthographic top-down three-quarter view, camera Euler X 55 degrees, yaw Y 25 degrees,
roll Z 0, zero perspective convergence, no lens distortion, cameraDigest
sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a,
96 px per world metre, one 12 m module, square 1:1, 1152x1152 source pixels,
fully transparent field with no ground plane, real alpha.

[3 主体 · 按 §11.3 逐件替换 subject；只写画面上看得到的东西，尺寸放 meta 不写进 prompt]

[4 形状 / 叙事 · CANON 重组, PROFESSIONAL-ART-STUDY §3]
One dominant asymmetrical silhouette, one readable memory hook only, hard-edged
selection-like material zones, strong value hierarchy, functional clutter clusters
that answer who works here / on what / with what / to what stage. No mascot proportions,
no staged furniture, no second focal point.

[5 色彩 · DESIGN INITIAL, COLOR-DIRECTION-v2 §4；仅概念图 v5，未进 style.json]
Mature restrained production concept art, NOT candy coloured, NOT pastel, NOT bright
teal-orange toy. Controlled 70/20/10 colour script: 70% desaturated ashConcrete #8B8577
and sootCharcoal #202624, 20% muted slateTeal #4A5D5B, 10% patinaCream #C8BEA6 highlights,
only 2-3% muted rust #8A4A32 and ochre #B89346 accents, signal cyan #6FD3D6 under 1%
on badge and slots. Value hierarchy first, no uniform saturation, no secondary hue family.

[6 材质分区 · CANON AESTHETIC §5]
chipped enamel over oxidized steel with visible brush drag; riveted galvanized sheet,
matte cartoon-PBR, restrained specular; weathered concrete, dust and sage weeds in joints,
short dab strokes; heavy canvas with folded seams and long impasto strokes; cast resin shell
with painted joint seams. Dark teal shadow mass, NOT black outline. Brush direction bound
per material family, 3 to 5 value ramps per colour role, brush edges visible only at native size.

[7 通道后缀 · CANON, style.json.prompt.styleSuffix]
albedo base-colour layer only with visible brushwork, light and ambient occlusion delivered
as separate channels, 48 to 64 colour roles with 3 to 5 value ramps each, one object only,
transparent background with real alpha
```

### 11.3 逐件 subject 段（16 件；主体来自 `asset.prompts.json` `[CANON]`，按 albedo-only 口径改写为 `[INFERRED]`）

| 资产 | subject 段（替换主模板 `[3]`） |
|---|---|
| `bld-repair-01` | One two-storey repair workshop module, gabled stepped roof with two unequal chimneys, rolling shutter open onto a deep dark garage bay with a repair bench and one open-cased hub, one diagonal articulated arm gripping the hub, three EMPTY hanging slots, one unlettered gear enamel badge, one striped awning only. |
| `bld-power-01` | One wasteland brick power station on a concrete slab, low machine hall with two arched windows and one ochre-and-charcoal warning band across the south wall, tall square chimney with a small warm-white lamp on its cap, a transformer yard with two lattice towers flanking the chimney and two oil transformers with cooling fins linked by dark cables, three small rust drums. Silhouette reads two towers flanking one chimney. |
| `bld-shop-02` | One neighbourhood corner shop, flat roof with low cream parapet, its south-east corner cut into THREE stepped diagonal facets, each facet with a tall glass bay and one unlettered cyan guide-light strip forming one continuous zigzag, one flat display window, one plain wooden entrance, one blank cream mounting rail above the door with absolutely no glyphs, one rooftop water tank and one small condenser at the far rear. NO awning. |
| `bld-house-01` | One lived-in two-storey gable house with ridge running left-right along X, stepped red-tile roof with one small dormer, one brick chimney, cream plaster walls, teal shutters, wood front door behind two low brick gate posts, stepping stones through a narrow front garden, low hedges and two flower strips, one small south balcony with ONE teal garment on a clothesline. |
| `gnd-road-01` | Asphalt road surface seen from directly above, cracked asphalt with faded ochre lane dashes, one manhole cover, one storm drain, one patched area, curb edges on both sides. Flat surface only, no objects. |
| `gnd-sidewalk-01` | Raised concrete sidewalk seen from directly above, 4-by-4 paving joints, one curb line, tactile paving strip, one small drain grate, a few cracks. Flat surface only, no objects. |
| `gnd-lot-01` | Empty gravel lot seen from directly above, gravel with patchy variation, scattered stones, weed clumps, one old concrete slab with a crack, two wheel ruts. Flat surface only, no objects. |
| `gnd-grass-01` | Short grass surface seen from directly above, three green tonal patches, sparse flower dots. Flat surface only, no objects. |
| `prop-lamp-01` | One vintage street lamp, thin iron pole on a small stone base, one small lantern head with a warm-white lamp core. |
| `prop-sign-01` | One standing shop sign, low stone foot, two dark wooden posts, one BLANK cream panel with a dark wooden backboard, one small lamp on top. No glyphs. |
| `prop-crate-01` | One stack of three wooden shipping crates with metal corner braces and crossed slats, the top crate open with a wrench, a handle and one iron part visible inside. |
| `prop-bench-01` | One park bench, two wooden slats for the seat and two for the backrest, dark metal legs and armrests, light edge wear. |
| `prop-fence-01` | One short iron railing section, two concrete posts with pale caps, two horizontal rails and vertical bars with alternating gaps. |
| `nature-tree-01` | One street tree, short trunk and one blocky layered canopy with small intentional gaps, dark green lower canopy. |
| `npc-resident-01` | One stylized resident, work trousers and teal shirt, skin-toned head and hands, simple blocky proportions, no face detail. Fine voxel scale. |
| `npc-mechanic-01` | One stylized mechanic in teal overalls over a blue-grey shirt, work belt, boots, cap brim, holding a metal wrench in the right hand. Fine voxel scale. |

### 11.4 区域段（多条件门控时按族分区喂，逐区只改一族）

| 族 | prompt 段（只描述表面，不描述光） |
|---|---|
| 砌体 / 混凝土 | `weathered concrete and chipped enamel, dust and sage weeds in joints, vertical brush drag, 3 to 5 value ramps, no lettering` |
| 金属 / 散热 | `riveted galvanized sheet, restrained matte specular, 3 to 5 value ramps, edge wear only at seams, no gradient` |
| 帆布 | `heavy folded canvas, 4 to 6 creases along the seam, long impasto stroke, no fabric photo folds` |
| 玻璃 / 开口 | `flat charcoal opening shape, one narrow reflection strip, no glow, no window light` |
| 警示 | `matte ochre hazard stripes, brush drag, continuous band, no glyph, no numeral` |
| 发光 | `warm-white lamp core only or thin unlettered cyan guide strip, preserve original mask, no bloom` |

### 11.5 负向片段（分组精确打击，按区取用，不全组同时塞）

```text
# A 油腻 / 塑料（防把光烘进 albedo）
plastic, waxy, airbrushed, beauty filter, over-smoothed, glossy, oily sheen,
specular gradient in base colour, baked shadow, baked highlight, contact shadow,
HDR bloom, octane render, 3d render, CGI, photorealistic, oversaturated

# B 几何漂移 / 已判负结构
perspective distortion, fisheye, multiple objects, extra parts, floating pieces,
altered silhouette, shifted anchor, skewed grid, warped edges, new protrusion,
jittered outline, double outline, broken contour, extra storey, second awning,
any awning on the corner shop, articulated arm on the power station

# C 分区 / 语义漂移（含霓虹与乱码）
cross-material gradient, blended materials, wrong material region, random glow,
unlit emissive, neon, cyberpunk, holographic sign, purple, pink, neon green,
text, letters, digits, CJK, glyphs, pseudo glyphs, numbers, symbols, unreadable lettering,
mojibake, QR code, barcode, watermark, logo, signature, badge lettering, people, animals

# D 笔触丢失 / 样板间味
flat vector, pure flat colour, no brush texture, smooth fill, micro-photo detail,
photo artifacts, noise grain, showroom staging, magazine cover, staged furniture,
golden hour lighting, cozy candlelight, symmetrical decoration, window glow

# E 本项目常驻（style.json.negative，heavy black outline 必须保留）
heavy black outline, grid, frame, border, background scenery, landscape, sky,
blurry, low quality, jpeg artifacts
```

### 11.6 使用纪律

1. 条件权重：hard = `mask`(inpaint/seg) + `material`(seg)；mid = `depth`；soft = `normal` + `albedo`；`ao`/`emissive` 只作禁区 / 保留区遮罩；`beauty` **禁止输入** `[CANON]` REPAIR-SHOP §7.1。
2. 形态与色脚本冲突时，机位 digest、门 1.6×2.2 m、原点行、占地、material ID、normal 4 轴、AO 4 档、emissive 区域**程序化锁死**，提示词只影响 albedo 表面 `[CANON]` COLOR-LIGHT-SCRIPT §10.4。
3. 分区逐次 edit（一次只改一族），每次原样重贴主模板的 `[2]` 镜头段与约束。
4. 伪彩色相只进条件图；成品 albedo 出现与 semseg 同形同色相的紫 / 红 / 青块即 Reject `[INFERRED]`。
5. 若服务端路由不是 Seedream Pro，按路由实测记录，**不冒充**任何具体模型 `[CANON]` GABLE-HOUSE §6 同类口径。

---

## 12 gate-rigor 六问自答（本件新增项）

本件**不新立硬闸**；§10.2 的候选阈值全部标 `[INFERRED]` / `[建议初值]`。六问逐条自答：

| 问 | 答 |
|---|---|
| ① 标定依据 | 引用的阈值来自 style.json / art-world-v1.json / Q1 本地实测口径 `[CANON]`。本件新增的表面母题、面积带、家族差异、Hero 排序是几何 / 语义判断，不是统计阈值；未标定的 70/20/10、边缘能量、一致率只作报告项。 |
| ② 负控 / 反例 | §10.1 是应拒样例清单；本次**零渲染、零机检**，全部 `NOT ASSESSED`。落地须以 G3 A/B 批真跑一次，把正反结果写回。 |
| ③ 能力边界 | 机检判不了"像不像废土轻科幻""记忆钩动不动人""磨损是否说明修了什么"——交三距离盲评。本机无盲评与实机试玩记录，不得声称通过。 |
| ④ 唯一判据 | 阈值只在 style.json.gates / art-world-v1.json / AESTHETIC §4–§7 定义一次；本件只引用。凡本件出现数字且标 `[INFERRED]`，它就不是判据。 |
| ⑤ 失效条件 | 不适用于非 12 m 模块、非 55/25 机位、3D/PBR 支线；变体不重判机位；契约冲突（§8.3 七项）未裁决前不报绿。 |
| ⑥ 验证记录 | 本次 **零渲染、零机检**，状态全 `NOT ASSESSED`。记录模板：`日期 / 命令 / 样本数 / IoU p50,p95 / baked p95 / 色数 / 反例命中数 / 通过数`。无记录 = 据说能跑，按未通过处理。只读执行过 `buildKits()` 材质统计（§2），仅用于事实清单，不是验收证据。 |

---

## 13 边界与未裁决

1. 本件是概念规格，**未改** `voxel-kits.mjs`、`style.json`、`art-world-v1.json`、任何 schema、`asset.prompts.json` 或资产；没有计算新 digest，没有出图，没有 A/B 记录。
2. §8.3 七项草模 / 概念 / 契约缺口只登记不代决；落地须由实现席 reconcile 后另立任务，走 G1→G5 与 gate-rigor 补正。
3. 12 件未声明 anchor id 的套件，本规格**不发明**挂点数据；须由实现席按 `^[a-z][a-z0-9-]{2,47}$` 补登并走采用链。
4. v5 低饱和色板未进 `style.json`；`sootCharcoal` 主导暗部与 `charcoalOpenings`「不得当阴影色」互斥 `[NEEDS CEO]`。生产资产仍按 style.json 角色与 `p95 ≤0.30` 判。
5. `runtimeBudget` 仍 `NOT_ASSESSED`；G4 只判源 PNG ≤4 MB，不宣称运行时达标。
6. 任何把本件 `[INFERRED]` / `[建议初值]` 直接写进契约或门禁的动作，视为越过本席边界。

*生成：2026-12-06 · 游戏道具与模块化建筑概念总监 · 只写本件。*
