# 首街维修铺单体 · 概念设计 v1

> 席位：D1 概念设计席 · 日期：2026-12-06 · 性质：**设计文档**，不改代码 / 契约 / 图片 / 资产登记。
> 权威链：`silicon-earth/CONTRACTS/art-world-v1.json`（机位与尺寸）→ `DECISIONS.md` D18/D23/D24（机位不翻、旧平色口径被推翻）→ `silicon-earth/world/ugc/style.json`（风格与色板正典）→ `WORLD-CLASS-BARS-v1.md`（门槛）→ `REVISION-20261205/SCALE/Q1-CELSHADED-MATERIAL-BENCH.md`（AI 受约束重绘与区域遮罩）。
> `DESIGN/AESTHETIC-DEFINITION-v1.md` 尚未落盘，故按任务指定读上述 fallback 三件；本件不冒充该文档，也不改其将来口径。
> 几何真相：`tools/voxel-kits.mjs::repairShop()`（KITS 条目 `shop-repair` / `bld-repair-01` / `anchor=0.95`）；能力门真相：`samples/repair-shop/assets.json` + `tools/asset-check.mjs`。

## 0. 一句话定位与玩家记忆点

**一句话定位**：首街东段一块 12 m 装配块上的两层轻科幻维修铺——半卷帘车库敞着、机械臂正夹着工件在修，是玩家一眼能认出"这里可以介入、有活没干完"的第一处 UGC 服务点。

**玩家记忆点（唯一，且不靠文字）**：`敞开的维修台 + 外壳打开待修的轮毂 + 三个空挂槽`——车库洞口内那只被夹爪握住、爪—工件—台面垂足交于一点的轴承轮毂，加上旁边空着的三个模块挂槽，构成"待修物 / 可换件 / 可走路径"的三段读图。第二记忆锚是檐口一枚**无字齿轮图案**搪瓷圆徽（只允许图形，不允许任何字）。

**禁止的误读**：它不是一个"开店营业"的静物摆拍；不是四层楼；不是三条雨棚；机械臂不得空载悬停；招牌/徽章不得出现可读文字、伪字形、二维码或条形码。以上均为已判负元素（见 §8.6）。

## 1. 机位与尺度基线（不可协商）

| 项 | 定值 | 来源 |
|---|---|---|
| 投影 / 视角 | orthographic，Euler (55°, 25°, 0°)，无透视收敛、无镜头畸变 | `art-world-v1.json` camera；D24 §1 |
| 正交半高 / 距离 | orthoSize 13，distance 44 m，eye = followPoint − forward × 44 | 同上 |
| cameraDigest | `sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a` | `style.json.camera` |
| 栅格 | 96 px/m；12 m 装配块 = 1152 px；PPU96；世界坐标存整数毫米 | `art-world-v1.json` raster/units |
| 结构格 | 地形 0.5 m / 结构 0.25 m / 挂点与细节 0.125 m / 标高吸附 0.05 m | `art-world-v1.json` voxel/editing |
| 世界旋转 | 仅 0/90/180/270；相机 25° 只作投影，不进世界朝向 | `art-world-v1.json` placement |
| 画幅使用 | 单体放在 12 m 块内：8.5 m 台基 + 约 3.5 m 前方净地；`anchor=0.95` | `voxel-kits.mjs` KITS 注释（0.93 会切屋脊，0.95 在 48/96 px/m 均余 ≥11px） |

## 2. 100% / 50% / 256px 的剪影与视觉焦点

固定机位下的剪影骨架（由 `repairShop()` 决定，设计侧只描述、不修改）：8.5 m 见方破损水泥台基 → 8.0 m(X) × 7.0 m(Z) 两层主体 → 屋脊沿 X 的人字坡顶（坡 1:3）+ 两支高矮不同的砖烟囱 → 南立面一条雨棚（**仅一条**）→ 右侧圆形警示底座上的机械臂（**夹着工件**）→ 门口小机器人（3/4 背身面向维修台）。左上是唯一主光方向（约 5500 K、45°）；阴影块为暗青，不是纯黑描边。

| 观察档 | 像素 | 必须读到的剪影 | 第一视觉落点 | 判读方式 |
|---|---|---|---|---|
| **100%** | 1152²（源图，96 px/m） | 两层体块 + 人字屋顶 + 两烟囱 + 一条雨棚条纹 + 机械臂关节环与夹爪工件 + 敞开车库内维修台/模块槽 + 无字齿轮圆徽；笔触 3–5 档明度可逐区指认 | 车库洞口内的维修台（轮毂高光 200–230/255，直径 ≤40px@1536 等价） | 人眼近看：可指认 ≥3 处金属细节 + ≥3 处织物折痕 |
| **50%** | 576²（缩略一档） | 屋脊—烟囱—雨棚三段天际线不断；车库洞口仍是最大暗开口；机械臂与墙明度分离；雨棚条纹不合并 | 仍是门洞内维修台 | 笔触边缘能量保留 ≥0.7 为[建议初值]；不得出现双线/断线 |
| **256px** | 256²（缩略二档） | 只留"方台基 + 坡顶双烟囱 + 一条浅色雨棚横带 + 右侧机械臂斜线 + 中央暗洞口"五笔；记忆钩 ≥1 个可指认 | 5 人盲评中 ≥4/5 第一眼落在门洞内维修台 | 人工 5 人签名 + 图片 sha256；机器判不了"第一眼" |

**构图纪律**：机械臂饱和度自 0.44 收到 0.28–0.35（与檐口搪瓷橙不再同级争焦点）；雨棚条纹明度差 ≤40/255；前景只留台基前约 3.5 m 净地，不铺满 1/3 画幅。三处同级焦点（雨棚 / 机械臂 / 招牌）必须收敛成"洞口维修台"一处主焦点。

## 3. 体块与尺寸（0.25 m 结构 / 0.125 m 细节）

下表把 `repairShop()` 体素坐标（×0.25 m）翻成设计尺寸。**本表是描述，不是对构建器的改动**；若与构建器逐字节结果不符，以构建器为准。

| 部件 | 体素范围（x,y,z） | 设计尺寸 / 位置 | 几何类 |
|---|---|---|---|
| 破损水泥台基 | 0–33, 0, 0–33 | 8.5 × 8.5 m，厚 0.25 m | solid / walkable(上表面) |
| 两层主体 | 1–32, 1–22, 6–33 | 8.0 m(X) × 5.5 m(Y) × 7.0 m(Z) | solid |
| 墙基 / 两侧石压边 | y1–2 / x1、x32 | 0.5 m 高石基；0.25 m 石压边 | solid |
| 层间腰线 | y11, z5 | 高 2.75 m 处 0.25 m 收边 | solid |
| 卷帘车库门 | x5–18, y1–9, z5 | 3.5 m 宽 × 2.25 m 高，半开（露出维修位） | walkable / clearance |
| 人行木门 + 小窗 | x24–27, y1–9, z5 | 1.0 m 宽 × 2.25 m 高 + 门头灯 | walkable / clearance |
| 橱窗 | x29–31, y3–8, z5 | 0.75 × 1.5 m | solid(框) + glass |
| **唯一雨棚** | x3–20, z0–5, y10–12 | 4.5 m 宽 × 1.5 m 出挑，微上翘；青绿/米白条纹 | solid(上) / install(挂点) / clearance(下) |
| 二层三窗（含窗台/花箱） | wx=6/15/24, y14–20, z4–5 | 每扇 1.25 × 1.75 m，间距 2.5 m | solid + glass |
| 齿轮徽章招牌 | x9–22, y21–23, z5 | 3.5 × 0.75 m 搪瓷底板，**无字齿轮图案** | solid |
| 人字坡顶 + 屋脊压顶 | z4–35, y≈23–27 | 坡 1:3，脊高约 6.75–7.0 m，脊沿 X | solid |
| 双烟囱（高矮不同） | x7–9,y27–37；x24–26,y25–34 | 约 9.5 m / 8.75 m 顶标高 | solid / install(屋顶基座) |
| 机械臂安装区 | 右侧，圆形警示底座 | 底座 Φ≈1.25 m（5 体素）；法兰吸附格 0.125 m | install(法兰) / clearance(回转) |
| 门前踏石 / 货箱 / 盆栽 | x22–27,z0–2；x27–31；x2–4 | 0.25 m 结构、0.125 m 细节堆 | solid / walkable |
| 挂槽（设计锚点） | 维修台上方墙面 | 3 个 0.125 m 吸附格空挂槽 | install + anchor(service) |

**装配关系**：单体占 12 m 块的 8.5 m，留 3.5 m 作服务净地与檐下通行；`anchor=0.95` 保证 55° 俯角下屋脊与烟囱不被上沿切掉。世界朝向默认 0°（正面朝南，−Z）；旋转仅四档。

## 4. 材质分区与色板角色

色板正典=`style.json.paletteRoles`；48–64 色角色（目标 56）× 每角色 3–5 档明度，像素色全局 96–256（目标 192）、单件 16–96。`signalCyan #6FD3D6` 是 D24 新正典，**允许**；旧"禁青 / 无渐变 / 无喷笔"口径已被 D24 §2 推翻，不得沿用。单件材质族 ≤12。

| 区域（体素材质键） | 色板角色 / 锚色 | 材质语义（笔触方向） | AI 可绘 / 不可绘 |
|---|---|---|---|
| 主体墙 `wall/wallDark` | dustConcrete `#A7A196` + animeCream `#E8DCC4` | 氧化钢板上的旧漆，竖向刷拖 + 边缘掉漆 | 可绘刷痕与掉漆形态；不可改面朝向 |
| 石基/压边/窗台 `stone/stoneDark` | dustConcrete `#A7A196` | 风化混凝土，接缝积尘 + `sageWeeds #7E8B6A` 草屑 | 可绘尘斑；不可画投影进底色 |
| 檐口条带 / 门楣 `trim` | animeCream `#E8DCC4` | 厚帆布条纹，4–6 道折痕（明暗差 15–25/255）+ 下摆缝线 | 可绘折痕；条纹数不得合并 |
| 卷帘门/机械臂/金属件 `metal/metalDark` | oxideTeal `#4A7C82` | 铆接镀锌板，克制镜面、左上 1 条 ≤2px 连续高光线 + 3–5 处锈刻痕 | 可绘锈斑；高光形状须落在材质区内 |
| 雨棚主色 / 关节环 `teal/tealDark` | oxideTeal + signalCyan `#6FD3D6`（点缀） | 粉末搪瓷，饱和压低 | 可绘色差；青只作点缀，不新增色族 |
| 警示底座/地面条 `hazard` | hazardOchre `#D8A93A` | 警示漆，饱和度收敛；地面条改灰蓝 s≤0.15 | 橙只留关节环 + 底座，不得三义同色 |
| 徽章底板 `sign` | signalCyan `#6FD3D6` | 搪瓷圆徽，**无字齿轮图形** | 可绘图形；任何字/伪字形即打回 |
| 车库内腔 `roofDark`（洞口暗部） | charcoalOpenings `#262A2C` | 平面暗色形，不是画出来的阴影 | 不得烘 AO / 窗光；p10 提至 65–85/255 |
| 玻璃 `glass/glassLit` | glass 基色 + emissive 区 | 1 条 6–10px 环境反射条；夜间仅此区与 sign/lamp 发光 | 非 EMISSIVE 区发光像素 = 0 |
| 木门/货箱 `wood/woodDark` | rustEnamel 的暖褐邻域 | 旧木，木纹粗笔 | 可绘木纹；不得跨区渐变到金属 |
| 屋顶瓦垄 `roof/roofAlt/roofDark` | oxideTeal 深档 + charcoalOpenings | 人字瓦垄，三色确定性交替 | 可绘笔触；脊线不得漂移 |
| 绿植 `leaf/leafDark` | sageWeeds `#7E8B6A` | 盆栽与接缝草，短促点笔 | 可绘草屑；不得变成人物/动物 |

**阴影/描边口径**：暗青色阴影块（oxideTeal 深档 / charcoalOpenings），不是纯黑描边；只在明度分离失效处收 1px 暗轮廓。`albedo` 只给基色 + 笔触，光 / AO / 接触阴影 / 窗光一律独立通道。

## 5. 入口 / 维修位 / 服务净空 / 挂点 / 机械臂安装区

五类几何口径承 `ART-OPT-REPAIR-SHOP-20261205.md` §三；净空与能力门承 `samples/repair-shop/assets.json` + `asset-check.mjs`。

- **入口（entry）**：南面木门为人行主入口，锚点 `[6.0, 0.15, 0]`；门前踏石引导。卷帘洞口为车库/维修位入口，可走不封闭。契约门高取 `art-world-v1.json` `doorHeightM=2.2 m`；样板 `aperture` 高 2.6 m 与契约冲突 **尚未裁决**，本件只登记，不擅改任一侧。雨棚下净高按样板 2.2 m，且需 ≥1.5 倍机器人身高（约 165px@1536 等价）。
- **维修位（service）**：中央车库洞口内，维修台实体 + 外壳打开的待修轮毂 + 2–3 个可换模块 + 3 个空挂槽；锚点 `[8.0, 0.9, −1.2]`；能力 `service.repair`。小机器人 3/4 背身、手握工具接触工件、可见面部 ≤1 只眼。
- **服务净空（clearance）**：门口前净空 `[4.5,0,−1.6 → 7.5,2.2,0]`；雨棚下净空 `[3,0,−2.5 → 9,2.2,0]`（上方 solid、下方 2.0 m 无实体且可走）；维修台前净空 `[7.0,0,−2.0 → 8.9,1.8,−0.5]`；机械臂回转净空另占右侧扇形。净空被占 → 能力 `service.repair` **禁用并给原因**，不得静默允许（样板测试：把货架放进净空后 `enabled===false`）。
- **挂点（attach / install）**：雨棚挂点锚 `[6.0, 2.6, 0]`，吸附格 0.125 m；二层花箱、屋顶设备基座、三个模块挂槽同属 install。雨棚可换件只换皮 / 换棚，不改门路线与结构摘要。
- **机械臂安装区**：右侧圆形警示底座 Φ≈1.25 m，法兰吸附格 0.125 m；**夹爪必须夹住 30–50px@1536 的轮毂/轴承**，爪—工件—台面垂足交于一点；关节环用 rustEnamel `#C65A2E`，臂体用 oxideTeal，饱和度 0.28–0.35。空载悬停、正对镜头摆拍、与墙同色糊住即判负。

> 注：`voxel-kits.mjs` 的局部坐标与 `samples/repair-shop/assets.json` 的 12 m 块局部坐标是两套局部帧；本件分别引用其几何真相与能力门真相，**未把它们当作同一帧**；最终落位时的原点对齐属契约/装配层，不在 D1 设计席范围内。

## 6. 昼夜 0/6/12/18h、晴雨雾雪、四季的色彩与阴影响应

**总律**：`albedo` 永不重绘、永不烘光；引擎按时间/天气读 albedo + normal + emissive + material + depth + ao 重新打光、投影、起雾、积雪、雨湿（承 `UGC-ASSET-FRAMEWORK-v1.md` §六与 `NORTH-STAR-v1.md`）。效果为**零重绘**；同一资产 24 h 与四季可复现、可回滚。下列数值为设计响应口径，不是新门禁；新阈值须先标定再进 pin。

### 6.1 昼夜（一图四时段，色温 2000/6500/9000 K × 雾 × 自发光）

| 时刻 | 主光 / 色温 | 色彩响应 | 阴影响应 | 自发光 |
|---|---|---|---|---|
| **0 h 夜** | 无太阳，环境偏冷 9000 K | 墙面压向 oxideTeal 深档，暗部仍可辨（不用纯黑） | 无直射投影；仅檐下/洞口 AO 暗块，p10 不低于 65/255 | 仅 `sign`（齿轮徽）、`lamp`（门头灯）、`glassLit`（橱窗/二窗）；2000–2700 K 暖点 |
| **6 h 晨** | 低角度左上 45°，2000–3500 K | 暖光扫檐口与瓦脊，墙面回暖米色，冷影保留 | 长影向左下，长度最大档；雨棚下保持通行可读 | 自发光降到 30% 以下 |
| **12 h 午** | 高处，5500–6500 K（基准） | 中性，色板最准：rustEnamel 只作关节/底座点色 | 短影贴墙脚；洞口仍为最暗开口 | 自发光关闭 |
| **18 h 昏** | 低角度右上转左上，2700–4000 K | 暖橙压顶，青绿阴影块偏冷紫倾向但不出新色族 | 长影回归，机械臂投影与本体可分离 | 自发光渐升，2 秒内可与 12 h 区分 |

### 6.2 天气（晴 / 雨 / 雾 / 雪）

- **晴**：基准档；单一主光，接触阴影由引擎投影通道出，不在底色里。
- **雨**：`materialProps.wet` 生效——朝上/朝南面明度降一档、镜面克制上浮，暗部对比压缩；**不得**在 albedo 画水渍或积水；檐下保持干燥可读，雨帘按深度分层。
- **雾**：读 depth 做深度雾，远中近分层，最大去饱和 30% 为[设计目标]（承空气透视实验 30/50/70% 三档待验）；维修位作为可交互物在雾中仍一眼可找。
- **雪**：读 normal + `materialProps.snow`，只在朝上法线（屋顶、台基、窗台、雨棚上表面）积雪；立面、车库内腔、徽章不积雪；`season` 变体预烘，玩家机不做运行时 AI。

### 6.3 四季

| 季 | 色彩/附着响应 | 阴影响应 |
|---|---|---|
| 春 | 接缝草与花箱 `sageWeeds` 更活，露水微湿 | 基准影，柔 |
| 夏 | 基准色板，饱和度略高；无积雪 | 12 h 短影最硬 |
| 秋 | 搪瓷橙偏暖一档，接缝草转 `hazardOchre` 邻域，落叶预烘在台基缝 | 影偏长、偏暖 |
| 冬 | 朝上面积雪（见 §6.2），草休眠，整体冷一档但不出新色族 | 雪地反照抬高暗部，洞口仍为最暗开口 |

## 7. AI 重绘 prompt 与负面词（材质区域遮罩语义）

承 D24 新正典与 `Q1-CELSHADED-MATERIAL-BENCH.md`：**AI 只交 albedo，其余 7 通道（depth / normal / material / mask / ao / emissive / beauty）程序化回写草模版本**；AI 永不写几何、机位、原点、材质语义、AO 与发光区。

### 7.1 条件与区域遮罩（三层，互不替代）

| 层 | 内容 | 用途 |
|---|---|---|
| A 引擎 ID 图 | `material.png` 灰度 `matId × 9`，保持不动 | 引擎/打包器读；`PALETTE_DIGEST` 追来源 |
| B 语义伪彩图 | `{id}-semseg.png`：按 §4 材质族分 8–12 组，色相间距 ≥30°、明度统一，**最近邻**缩放 | segmentation 硬条件；禁止双线性插值（否则跨材质渐变） |
| C 逐区域二值 mask | `{id}-region-<family>.png`：区内 255 / 区外 0；内缩 2px 得"安全内区"，原区减安全区为"边界区" | 区域门控：安全区自由绘笔触，边界区只微调颜色不改形 |

条件权重：hard = `mask`(inpaint/seg) + `material`(seg)；mid = `depth`；soft = `normal` + `albedo`；`ao` / `emissive` 只作禁区/保留区遮罩，颜色权重 0；`beauty` **禁止输入**。多条件统一 resize 到管线尺寸、逐条件设 `controlnet_conditioning_scale`、重叠区互相遮罩。

### 7.2 分区 prompt 段（区域门控，逐区下发）

| 区域族 | prompt 段（只描述表面，不描述光） |
|---|---|
| wall / stone | `weathered concrete and chipped enamel, dust in joints, sage weeds, vertical brush drag, 3–5 value ramps` |
| metal / roof | `riveted galvanized sheet, restrained specular, visible brush edge, 3–5 rust nicks` |
| trim / teal | `stitched heavy canvas awning, 4–6 fold creases, impasto stroke edge` |
| wood | `old painted wood, coarse grain stroke` |
| sign | `round enamel badge, one unlettered gear pictogram, signalCyan only` |
| glass | `flat glass base, one 6–10px environment reflection bar, no glow` |

### 7.3 主 prompt（可直接复制，D24 新风格口径）

```text
Style: wasteland light science-fiction game asset, fixed orthographic top-down
three-quarter view, camera Euler X 55° / Y 25° / Z 0°, orthoSize 13, 96 px/m,
zero perspective convergence, no lens distortion. Brush-painted heavy impasto
albedo, cartoon PBR with restrained specular, anime-leaning colour palette.
Subject: ONE two-storey repair shop module on a chipped 8.5 m concrete slab —
gable roof with ridge along X and two unequal chimneys, ONE striped canvas
awning over the entrance, an open garage bay containing a repair bench with an
open-cased hub/bearing, 2–3 swappable modules and three EMPTY hanging slots, a
small robot seen 3/4 from behind holding a tool to the workpiece, one articulated
arm gripping the hub on a circular ochre hazard base, one round enamel badge
carrying a single unlettered gear pictogram. Keep exact silhouette, part
positions and relative sizes from the voxel draft.
Base-colour layer only: hard-edged material zones with 3–5 value ramps per
colour role, 48–64 colour roles, 16–96 colours in this asset, visible brushwork
that survives 50% downscale. Palette roles: rustEnamel #C65A2E (joint rings /
hazard base only), oxideTeal #4A7C82 (walls / arm / roof), signalCyan #6FD3D6
(badge / small accents), dustConcrete #A7A196 (slab / stone), charcoalOpenings
#262A2C (bay interior / grilles), animeCream #E8DCC4 (awning / trim),
hazardOchre #D8A93A (base stripes), sageWeeds #7E8B6A (weeds). Dark-teal shadow
mass, NOT black outline.
Constraints: albedo has NO cast shadow, NO contact shadow, NO baked AO, NO
window glow, NO rim light, NO key-light colour — light and AO are separate
engine channels. Real alpha outside the diorama. Keep cameraDigest
sha256:db601ffa...; keep slab footprint and anchor=0.95.
```

### 7.4 负面词（分组，精确打击致因，忌堆互相打架的词）

```text
# A 油腻/塑料（默认"美化"倾向）
plastic, waxy, airbrushed, beauty filter, over-smoothed, glossy, oily sheen,
specular gradient in base color, baked shadow, baked highlight, contact shadow,
HDR bloom, octane render, 3d render, CGI, photorealistic, oversaturated

# B 几何漂移 / 已判负结构
perspective distortion, fisheye, multiple objects, extra parts, floating pieces,
altered silhouette, shifted anchor, skewed grid, new protrusion, double outline,
broken contour, four storeys, extra floor, three awnings, second awning,
empty robot arm, unloaded gripper, arm hovering without workpiece

# C 分区/语义漂移
cross-material gradient, blended materials, wrong material region, random glow,
unlit emissive, neon, purple, pink, added hue family, ground-level orange band

# D 文字（无伪文字）
text, letters, Latin, CJK, digits, pseudo-glyphs, garbled sign, readable sign,
COMFOR, watermark, logo, signature, QR code, barcode

# E 笔触丢失 / 其他
flat vector, pure flat colour, no brush texture, smooth fill, micro-photo detail,
photo artifacts, people, characters, animals, vehicles, background scenery,
grey haze, vignette, checkerboard, shadow plane
```

### 7.5 生成与回写纪律

1. 由 8 通道草模出 semseg + region mask + inpaint 内区/边界区。
2. 组多条件：inpaint(mask) + segmentation(material) 双硬；depth 中；normal + albedo 软；emissive 区禁发光。
3. AI 只交 albedo；depth / normal / ao / emissive / material / mask 一律用草模覆盖，防几何漂移。
4. 分区逐次 edit（一次只改一族），每次原样重贴 §7.3 的 `Constraints` 与 `Preserve`。
5. 风格定稿在 G3 之后；对齐没过不定风格。

## 8. 验收判据

### 8.1 六面盲评（人工席，不合并总分）

承 `ART-OPT-REPAIR-SHOP-20261205.md` 六面基线 构图 2 / 光 2 / 色 3 / 材质 3 / 表演 1 / 叙事 1（各 0–5）。每面须给出"改成什么 → 怎么验"，审美判负不得被技术闸 PASS 覆盖。目标：叙事与表演两面优先拉起（夹爪夹工件、机器人 3/4 背身、3 空挂槽、20–30px 引导线）；构图收敛到单一主焦点；光统一左上 45° 单主光、bay_core/door_core 的 p10 = 65–85/255 且 <35/255 占比归 0。

### 8.2 缩略可读

- 100% / 50% / 256px 三档均保剪影与记忆钩；256² 第一落点命中维修台 ≥4/5 评审人，签名 + sha256 留证。
- 50% 后笔触边缘能量保留 ≥0.7（[建议初值]，待 16 套件正样本 + 二版概念图负样本标定）。
- 触发局部回退：任两档丢剪影或记忆钩（承 D24 翻案条件 4）。

### 8.3 G3 / G4

- **G3 对齐（go/no-go）**：alpha 与草模 mask 的 IoU ≥0.90；`p95 |L_albedo − L_beauty|/255 ≤ 0.30`；alpha 羽化 ≤2 px；原点行偏移 0 px、占地变化 ≤1 体素；每材质族分类一致率 ≥0.95、跨区渐变像素 ≤1%（末两项为[建议初值]）。
- **G4 预算**：单件源 PNG ≤4,194,304 B (4 MB)；`runtimeBudget` 仍 `NOT_ASSESSED`，需通道打包 / 压缩分档方案后定义；mip 与 4 MB 冲突须如实记，不宣称已解。
- 前置：G1 几何（占地/占位一致、同草模两次渲染逐字节一致）、G2 干净（边界洁净 ≥0.995、单物体、最大连通块 ≥0.98）。

### 8.4 净空能力门

- 门洞中心 must be walkable 且不被实体占；雨棚上实体、下 2.0 m 可走且有净空；维修台有实体 + install 锚点 + `service.repair` 能力。
- 把测试货架放进维修台净空 → 能力必须禁用（`enabled===false`）并说明原因；静默允许即 FAIL。
- 雨棚下净高 ≥2.2 m 且 ≥1.5 倍机器人身高；机械臂回转净空不得被货箱/盆栽侵占。

### 8.5 无伪文字

- 徽章仅一枚**无字齿轮图形**；全件无拉丁 / 汉字 / 数字 / 伪字形 / `COMFOR...` 类乱码 / 二维码 / 条形码 / 签名 / 水印。
- 招牌不得出现第二枚图形或第二色族；`signalCyan` 仅为 D24 允许的点缀色。

### 8.6 已判负元素（出现任一即打回，不得进 Work / 交付 / 证据）

1. **可读文字 / 伪文字**（§8.5）。
2. **四层楼 / 任何加层**：只允许地面层 + 二层 + 人字坡顶 + 两烟囱。
3. **三雨棚 / 第二雨棚**：只允许一条条纹雨棚。
4. **空载机械臂 / 摆拍**：夹爪必须夹住工件；机器人不得正对镜头空握。
5. 色板出现粉 / 紫 / 霓虹绿 / 非色板青；色数 >64（按 `style.json` 唯一口径）。
6. 颜色层出现投影 / AO / 窗光 / 边缘高光；机位非 55/25 / 非正交；非真 alpha。
7. 机器人消失 / 变人形；屋顶风扇数量不符；水泥边缘被磨平；变成通用圆角等距 icon 或 3D 渲染感。

## 9. 边界与未裁决项（只登记，不改）

- 本件是概念设计，不是 Work、不是 hero、不是验收证据；概念图来源/许可/seed/配方 `NOT ASSESSED`，不得冒充已登记资产。
- 契约冲突：`aperture=2.6 m`（样板）vs `doorHeightM=2.2 m`（`art-world-v1.json`）；`pixelColors` 全局/单件、`maxBakedLightContrast` max/p95、G4 文件/内存、`signalCyan` 与旧"禁青"四项口径须收敛到唯一判据。
- 16 套件的 60°/yaw0 遗留按 D22 R5 deferred，不得宣称已统一；`camera-sheet` 的 56/-12 与 55/25 二选一未决。
- §2/§6/§7 中标 `[建议初值]` 的数字在 A/B 验证与 gate-rigor 六问（标定依据 / 负控 / 能力边界 / 唯一判据 / 失效条件 / 验证记录）补齐前，不得写进契约或门禁。
- `voxel-kits.mjs` 与 `samples/repair-shop/assets.json` 的两套局部帧尚未对齐；原点/落位属装配层，D1 不裁决。
