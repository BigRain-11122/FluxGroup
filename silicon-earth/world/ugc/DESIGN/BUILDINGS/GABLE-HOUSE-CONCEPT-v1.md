# 居民坡顶住宅单体 · 概念设计 v1

> 席位：D4 概念设计席 · 日期：2026-12-06 · 类型：**纯概念设计文档**
> 写集：仅本文件。不改 `style.json`、不改契约、不改 `voxel-kits.mjs`、不生成图、不登记资产、不提供验收证据。
> 设计对象：`tools/voxel-kits.mjs` → `gableHouse()` / `KITS` 条目 `house-gable`（`asset: bld-house-01`，`anchor: 0.8`）。
> 裁决优先级：`silicon-earth/CONTRACTS/art-world-v1.json`（契约）> `silicon-earth/world/ugc/style.json`（风格锁）> `WORLD-CLASS-BARS-v1.md`（门槛）> `Q1-CELSHADED-MATERIAL-BENCH.md`（工艺建议）。
> 已知冲突：`UGC-ASSET-FRAMEWORK-v1.md` §一写「俯角 60°」，与契约/实现/style.json 的 55°/25°/ortho13 不一致；按 Q1 §2 只登记不修，本文一律取 **55/25/ortho13**。

---

## 0 约束读取（数值只从正身文件来，不自己编）

| 来源 | 锁定项 | 本文采用值 |
|---|---|---|
| `art-world-v1.json` | 机位 / 单位 / 网格 | 正交；Euler(55°,25°,0°)；ortho 半高 13m；distance 44m；eye = followPoint − forward×44；yaw 只作投影不进世界朝向；1 engine unit = 1m；地面 XZ / 上 Y；坐标存整数毫米；`cameraDigest` 必带 |
| `style.json` | 光栅 / 色板 / 风格 | 96 px·m⁻¹；12m 块 = 1152px；48–64 色角色（目标 56）；192 像素色，单件 16–96；9 家族色板角色；厚笔触、3–5 明度档、暗青阴影块非黑描边 |
| `art-world-v1.json` | 地块与体素 | 12m 块 / 4 块每边 / workshop 48m；structure 0.25m；detail 与 attachment 0.125m；heightSnap 0.05m；世界朝向仅 0/90/180/270 |
| `voxel-kits.mjs` | 现草模 | `gableHouse()`：32×32 体素底板（8×8m）；材质键恰好 12 个；`PALETTE` ≤29 键；`EMISSIVE = {glassLit, sign, lamp}`；只画顶面与朝南 −z 面；屋脊沿 X |
| `WORLD-CLASS-BARS-v1.md` | 世界级门槛 | 8 通道同矩形同源、albedo 不带光、50% 缩略仍可读剪影与记忆钩、cameraDigest 一致、单件 ≤4MB；「有地方属于你」= 接管后投入才有状态，不修就烂回去 |
| `Q1-CELSHADED-MATERIAL-BENCH.md` | 受约束重绘工艺 | 几何/机位/材质语义/AO/深度/自发光/色板程序化；AI 只交 albedo；程序化回写其余 7 通道；区域一致性 ≥0.95 等均为 `[建议初值]`，**未立闸** |
| `art-world-v1.json` fixtures | 接口硬数 | 门宽 1.6m、门高 2.2m、路沿高 0.15m、踏步容差 0.2m |

**标记法**：`[既有闸]` = 已在 style.json / WORLD-CLASS-BARS 落文；`[候选初值]` = Q1 建议，A/B 与 gate-rigor 补正前不是门禁；`[设计判据]` = 本文为概念落地新提的可机检项。

---

## 1 叙事锚：有个地方属于你

「属于你」不靠产权牌，靠**被使用过的痕迹**。这栋房子只回答一个问题：*有人真的在这里过日子吗？* 玩家介入后，世界侧记录的是「这户还住着人 / 只是记得 / 记错了 / 没人管了」，不是前后对比图。

**唯一记忆钩：阳台晾衣绳上的一件青绿衣服**（`teal`，x11–12 / y14–15 / z4）。其余门窗、踏石、花坛是功能读数，不许升级成第二个焦点——一件资产只允许一个可读记忆钩。

| 视觉锚 | 体素证据（现草模） | 世界语义 | 记得 | 忘了 | 记错 | 无人维护 |
|---|---|---|---|---|---|---|
| 阳台晾衣（唯一钩） | x10–13 / y14–16 / z4，绳索 `metalDark`、衣物 `teal` | 日常在同一位置发生 | 衣物在、绳直 | 只剩空绳 | 衣物仍在但换成 `trim` 米白（色角色内，不改几何） | 绳断、无衣物 |
| 门前踏石 | x13–18 / y0 / z=0,2,4 | 走出来的一条路 | 石面干净、缝无草 | 缝里 `leafDark` 侵入 | 石位不变，门柱挂点空 | `grass`/`leafDark` 覆盖过半 |
| 门柱与院界 | x12、19 / y1–5 / z0，砖柱 + 石帽 | 归属边界与挂点 | 两柱完整 | 石帽积尘（`dustConcrete-dust`） | 只有一柱有挂点痕迹 | 树篱倒伏 |
| 南向窗光 | z6 四窗 + 阳台门；老虎窗 z9 | 有人在家 | 稳定亮起 | 只亮一扇 | 亮在「记错的那扇」（仅 emissive 区选择变化） | 全灭 |
| 花坛 | x3–12 / x19–28 / z0–2 | 有人浇水 | `teal`/`trim` 花点 | 花点稀疏 | — | `leafDark` 连片 |

**叙事纪律**：不画人、不画家具摆拍、不写门牌文字；所有状态变化只允许落在 emissive 区选择、植物色角色/覆盖密度、挂点占用三处，**不改剪影、不新增体素**。这样「一个动作在三处留痕」与「回访三结局（记得/忘了/记错）」才能在资产层被看见，而不是靠对话框。

---

## 2 体块、机位与 55/25 可读性

### 2.1 体块台账（体素坐标，1 体素 = 0.25m）

| 部件 | 体素范围 (x, y, z) | 实际尺寸 | 说明 |
|---|---|---|---|
| 底板 | 0–31, 0, 0–31 | 8×8m，y=0 | 台基即前院路面；位于 12m 块中央，四周各余 8 体素（2m）给道路/邻件 |
| 主体 | 1–30, 1–17, 6–29 | 7.5×4.25×6.0m | 下层墙 y1–9、腰线 y10、上层 y11–17 |
| 人字顶 | 0–31, 18–25, 5–30 | 檐高 4.5m / 脊高 6.25m | 屋脊沿 X；南坡 z5→z17 每 2 体素升 1 体素；三色瓦垄 + y25 脊压顶 |
| 老虎窗 | 13–17, 21–24, 9–12；檐 y25 | 1.25×1.0×1.0m | 南坡；玻璃 x14–16 / y21–23；平檐齐墙，不遮窗 |
| 烟囱 | 23–26, 18–28, 15–18；帽 22–27 / y29；金属件 y30 | 顶高 7.5m | 北偏右，不与屋脊争焦点 |
| 阳台 | 10–21, y10, z4–5 | 3.0×0.5m，离地 2.5m | 南挑；栏杆立柱 x10/14/17/21、扶手 y12 |
| 前院 | z0–5 | 深 1.5m | 门柱 x12/19、树篱 x1–2 与 x29–30、花坛两条、踏石中轴 |
| 南向窗 | z6：x5–9 与 x23–27，y2–6 / y12–16；阳台门 x14–17 / y11–16 | 单窗 1.25×1.25m | 玻璃区即夜间 emissive 候选区 |

12m 块 = 48 体素；本件占 32×32 体素，**不得为求「气派」扩到满块**。世界朝向只允许 0/90/180/270；相机 yaw 25° 只是投影，不许把房子转成斜的「迎镜头」。

### 2.2 固定机位下的可读性预算

pitch 55° → 竖直 1m 投影约 `cos55°×96 ≈ 55px`；地面纵深 1m 约 `sin55°×96 ≈ 79px`（X 向横向约 `cos25°×96 ≈ 87px/m`，均为概念估算，实机以渲染器为准）。

| 目标 | 几何量 | 55/25 下源像素（估算） | 判据 |
|---|---|---|---|
| 屋顶 | 南坡 run 3m / rise 1.5m；瓦垄 1 体素 | 坡面约 237px 深 + 82px 高；瓦垄 24px | 50% 缩略后瓦垄仍成行、屋脊不糊成一条线 |
| 门廊 | 前院深 1.5m；门 1.6×2.2m（目标值） | 前院约 118px；门约 140×121px | 50% 缩略能指认「台阶→门→两侧柱」 |
| 窗光 | 单窗 1.25×1.25m | 约 110×69px；emissive 同矩形 | 夜间缩略仍数得出亮窗数，不与墙同色糊住 |
| 记忆钩 | 衣物 0.5×0.5m | 约 27×14px | 缩到 256² 仍能指认「阳台上挂了东西」 |

渲染器只画顶面与朝南 −z 面：屋脊必须沿 X，新增任何细节只能落在顶面或南面；挑檐会挡住身后墙体，因此不在南坡加第二层挑檐。`anchor: 0.8` 沿用 KITS 现值；**须实机验屋顶/烟囱是否被上沿切掉**，若切则按 D18 对 `shop-repair` 的做法重钉 anchor（该件实测 0.95 才有余量），绝不通过改 55/25 解决。

---

## 3 材质分区（瓦 / 木 / 混凝土 / 植物）

**恰好 12 个材质键，不新增**：`stone, wallDark, trim, brick, teal, leafDark, leaf, wall, glass, wood, metalDark, brickDark`。`glassLit` 不进本件（见 §5）。

| 分区 | 材质键 | 色板角色锚（style.json） | 落位 | 表面规则 |
|---|---|---|---|---|
| 瓦 | `brick`, `brickDark` | `rustEnamel` #C65A2E / 深档 | 人字顶、老虎窗压檐、烟囱 | 瓦垄按 `(x*3+z*5)%5` 确定性换深档；只做 3–5 明度档的笔触色差，不做照片级陶瓦颗粒 |
| 木 | `wood`, `woodDark` | `rustEnamel-dust/deep` | 前门框、阳台地板、花坛边 | 可见刷痕方向与板缝，边缘磨损 1–2px，禁止塑料蜡感 |
| 混凝土 / 灰泥 | `stone`, `stoneDark`, `wall`, `wallDark`, `trim` | `dustConcrete` #A7A196 / `animeCream` #E8DCC4 | 台基、墙体、窗框、门柱石帽、腰线 | 积尘与接缝草屑只落在混凝土区；暗部用暗青阴影块，不用纯黑描边 |
| 植物 | `leaf`, `leafDark` | `sageWeeds` #7E8B6A / 深档 | 树篱、花坛、缝里侵入的草 | 用色块簇而非逐叶，50% 缩略仍是整团 |
| 开口 / 玻璃 | `glass` | `signalCyan` #6FD3D6 | 四窗、阳台门、老虎窗 | albedo 平色；夜间亮度只由 emissive 区给，颜色图里不许有窗光 |
| 青绿五金 / 百叶 | `teal`, `metalDark` | `oxideTeal` #4A7C82 / `charcoalOpenings` #262A2C | 百叶窗、晾衣、栏杆、空调格栅 | 金属哑光、受控高光形状可被材质遮罩定位，不做全域 gloss |

全局纪律：48 角色 / 192 像素色不变，单件 ≤96 色；每色角色 3–5 笔触档；albedo 不带朝向、AO、投影、时刻色与窗光（Q1 §6.1「程序化归属」）。

---

## 4 接口：入口 / 居住净空 / 挂点

### 4.1 五类几何与四种占位

| 类别 | 本件内容 | 占位语义 |
|---|---|---|
| `solid` | 主体 x1–30/y1–17/z6–29、屋顶 x0–31/y18–25/z5–30、烟囱、门柱、树篱 | 不可走、可碰撞 |
| `walkable` | 底板 y0、前院 z0–5、踏石 x13–18 | 可通行；踏步高差 ≤0.2m |
| `install` | 门柱帽 (12,5,0)/(19,5,0)、阳台栏杆 x10–21/y12/z4、空调 x28–30/y9–11/z5 | 可挂灯/牌/季节件，占用不改剪影 |
| `clearance` | 门前通道 x13–19/z0–6/y0–9；阳台下通行 x10–21/z4–6/y0–9 | 必须保持零 `solid` 体素；被占则禁用能力并给原因 |
| `anchor` | 见下表 | 世界坐标存整数毫米；吸附 0.125m |

### 4.2 挂点表（ID 符合 `^[a-z][a-z0-9-]{2,47}$`）

| anchor id | 体素位置 | 用途 | 约束 |
|---|---|---|---|
| `gh-entry-front` | (15.5, 0, 6) | 门前放置/交互锚 | 朝向按世界四档；不得越出门前 clearance |
| `gh-porch-post-l` | (12, 5, 0) | 左门柱帽挂点 | 只挂小件；高度 ≤1 体素 |
| `gh-porch-post-r` | (19, 5, 0) | 右门柱帽挂点 | 同上 |
| `gh-balcony-rail` | (10–21, 12, 4) | 阳台栏杆挂点带 | 0.125m 吸附；衣物占其中一段 |
| `gh-window-south` | (5–9 / 23–27, 2–6 与 12–16, 6) | emissive 窗区锚 | 只标区域，不改 albedo、不改窗框 |

### 4.3 与现草模的偏差登记（概念提出，实现席处理；本文不改代码）

| 项 | `gableHouse()` 现值 | 契约目标 | 设计处置 |
|---|---|---|---|
| 前门净宽 | 4 体素 = 1.0m | ≥1.6m（6.4 体素） | 目标 7 体素，x13–19，门柱仍在 x12/19 之外 |
| 前门净高 | 8 体素 = 2.0m | ≥2.2m（8.8 体素） | 目标 9 体素，y1–9 |
| 门槛高差 | y=1 体素 = 0.25m | 踏步容差 0.2m | z5 加 0.20m 踏步（4×0.05m），门槛 ≤0.20m |
| 上层净空 | y10–17 = 2.0m | 按 2.2m 居住净空 | 抬檐 1 体素至 y19（脊/烟囱随之 +1），并重做上沿裁切检查 |
| 夜间窗光 | 材质键无 `glassLit` | emissive 区必须存在 | 由窗区几何程序生成 emissive；**禁止把 `glass` 换成 `glassLit`**（会变第 13 个材质键） |

---

## 5 昼夜 / 天气 / 四季

**总原则**：albedo 永远只有一份、不带光；昼夜、雨、雪、季节全部是通道或着色器参数变化。任何「把光画进底色」的变体直接判负（style.json.negative 明确含 `window glow`；Q1 §5 把它列为失败首因）。

| 条件 | 变化落在哪 | 具体规则 | 禁止 |
|---|---|---|---|
| 昼 | 无 emissive；lighting 参数 | `glass` 区 albedo = `signalCyan-lit` 平色，玻璃内做 1 条窄环境反射条（材质区内） | 画投影、AO、金色时刻辉光 |
| 夜 | emissive 区 + `emissiveCurve`/`lampRadius` | 仅 §4.2 `gh-window-south` 与阳台门、老虎窗对应玻璃矩形亮起，色取灯色 #FFE4A0（`animeCream-lit` 角色）；「记错」变体只换亮的窗区 | albedo 换色、非 EMISSIVE 区发光、霓虹、全图 bloom |
| 雨 | `materialProps.wet` 位 | 瓦 / 混凝土 / 金属区湿档降 1 个笔触明度；水痕沿南面与瓦垄方向，檐口滴点由 install 区给 | 把湿痕烘进 albedo、新蓝色系、地面水洼贴片 |
| 雪 | `props` 通道 snow 位 + 顶法线 | 只积在 top 面：瓦垄顶、脊压顶、烟囱帽、门柱石帽、窗台上沿；≤1 体素（0.25m）；南立面与玻璃不积雪 | 雪画进颜色图、整面墙变白、蓝夜调 |
| 春 | 植物/花坛色角色 | `leaf`/`grass` 取 `sageWeeds-lit`，花点 `teal`/`trim`；墙 `animeCream-base`；瓦 `brick` 基档 | 粉色花海（离色板） |
| 夏 | 植物/瓦色角色 | `leafDark` 压深绿；瓦 `brickDark` 比例升高；玻璃不发光 | 新绿/霓虹绿 |
| 秋 | 植物→木色角色 | 落叶走 `wood`/`woodDark`（`rustEnamel-dust/deep`）；瓦 `brickDark`；混凝土 `dustConcrete-dust` | 橙超出 `rustEnamel`，紫色调 |
| 冬 | 顶面亮档 + emissive 时长 | 顶面积雪用 `trim`/`animeCream-lit`；`leafDark` 稀疏；窗光时长更长；混凝土 `dustConcrete-deep` | 整帧蓝 cast、把雪当新色角色 |

四季只重排**现有 48 角色 / 192 像素色**，不新增色相家族；常青树式处理——植物只换覆盖与色档，不换几何（框架 §2.2 seasons 变体口径）。

---

## 6 AI 提示词与负面词（可复制；仅用于 albedo 候选，不是交付件）

```text
Model: gpt-image-2.5-sunburst (若服务端路由到 Seedream，按路由实测记录，不冒充 Sunburst)
Quality: high
Size / Ratio: 1152×1152 (1:1)，96 px per world metre
Background: transparent PNG, verify real alpha (alpha feather ≤2 px)
Input role: voxel草模渲染 south/top faces only；Image 1 = geometry reference, not a beauty pass
```

```text
Scene: One isolated resident two-storey gable house, wasteland light science-fiction game asset, Western AAA Studio-style fixed orthographic top-down view, camera Euler X 55°, yaw Y 25°, roll Z 0°, zero perspective convergence, no lens distortion, 96 px per world metre, 8 m × 8 m slab inside a 12 m tile, ridge running left-right along X, isolated on a fully transparent field with no ground plane and no background scenery.

Subject: A lived-in but not staged two-storey house: stepped red-tile gable roof with one small dormer on the south slope, one brick chimney, cream plaster walls, teal shutters, a wood front door behind two low brick gate posts, stone stepping stones through a narrow front garden, low hedges and two flower strips, a small south balcony with ONE teal garment on a clothesline. The single readable memory hook is the garment on the line. No people, no furniture display, no extra storey, no extra props.

Important Details: Paint the base-colour layer in brush-painted heavy impasto cartoon-PBR with hard-edged colour zones and 3 to 5 value ramps per colour role; 48 to 64 colour roles total, flat hand-painted look, visible brush drag on tile and wood, dust and sage weeds only in concrete joints. Colour anchors: rustEnamel #C65A2E and its deep ramp for roof tiles, door frame and autumn leaves; oxideTeal #4A7C82 for shutters and the single garment; dustConcrete #A7A196 and animeCream #E8DCC4 for slab, walls, window frames and gate caps; charcoalOpenings #262A2C for rails and AC grille; sageWeeds #7E8B6A for hedges and flowers; signalCyan #6FD3D6 for glass; hazardOchre #D8A93A only as a tiny threshold mark. Shadow mass is dark teal, not a black outline. ALBEDO ONLY: all cast shadows, ambient occlusion, key light, rim light, rain wetness, snow and window glow belong to separate channels and are forbidden here. Depth inside openings is a flat dark colour shape, not a painted shadow.

Constraints: CAMERA/SCALE — Euler (55°, 25°, 0°), orthographic, ortho half-height 13 m, 96 px/m, 1152², slab footprint and 0.25 m structure grid unchanged. COLOUR — stay inside the anchored roles, no pink, purple, neon green or off-palette cyan; ≤192 global pixel colours, ≤96 in this asset. MATERIALS — exactly 12 material keys: tile, wood, concrete/plaster, plants, glass, teal hardware; no new material family. LIGHT — no cast shadow, no contact shadow, no baked AO, no window glow, no rim light, no reflection of the environment except one narrow flat shape inside glass. TEXT — no Latin, CJK, digits, pseudo-glyphs, QR code, logo, signature, watermark. BACKGROUND — real alpha outside the slab; no grey haze, vignette, checkerboard or shadow plane. CONTENT — one house only; no people, animals, vehicles, furniture staging, second storey, extra dormers or decorative clutter.

Preserve: exact silhouette and voxel geometry; south/top face visibility; ridge along X; roof tile stripe count; four south windows, balcony door and dormer window; balcony with one garment; gate posts and stepping stones; anchor positions.

Change: repaint the voxel reference into the flat-colour brush-painted albedo described above and replace any opaque field with transparent alpha. Do not redesign proportions or add objects.
```

```text
Negative (grouped, do not pile conflicting words):
# 油腻/塑料
plastic, waxy, airbrushed, beauty filter, over-smoothed, glossy, oily sheen,
specular gradient in base color, baked shadow, baked highlight, contact shadow,
HDR bloom, octane render, 3d render, CGI, photorealistic, oversaturated
# 几何漂移
perspective distortion, fisheye, multiple objects, extra parts, floating pieces,
altered silhouette, shifted anchor, skewed grid, warped edges, new protrusion,
jittered outline, double outline, broken contour, extra storey
# 分区/语义漂移
cross-material gradient, blended materials, wrong material region, random glow,
unlit emissive, neon, text, letters, watermark, logo, signature, people, animals
# 笔触丢失 / 样板间味
flat vector, pure flat colour, no brush texture, smooth fill, micro-photo detail,
photo artifacts, noise grain, showroom staging, magazine cover, staged furniture,
golden hour lighting, cozy candlelight, symmetrical decoration, window glow
```

**Reject Checklist（出现即打回）**：Euler 不是 55/25 或出现透视收敛；色板出现粉/紫/霓虹绿或非色板青，单件 >96 色；颜色层里有投影/AO/窗光/边缘高光；不是真 alpha；屋脊被改成纵向或屋脊切出画幅；四窗少一扇、晾衣变多人/多件、门柱变成招牌、新增第二层或额外装饰；变成通用圆角等距 icon、3D 渲染感或家居宣传图；把「有人住」画成摆拍人物或家具陈列。

---

## 7 验收判据（交接用；本文不声明任何一项已通过）

| 判据 | 类型 | 阈值 / 方法 | 证据状态 |
|---|---|---|---|
| 机位与光栅 | `[既有闸]` | 正交 Euler(55,25,0)、ortho13、digest=`sha256:db601ffa…`、96px/m、1152²；meta/配置比对 | NOT_ASSESSED |
| 8 通道同源 | `[既有闸]` | `beauty/albedo/normal/depth/mask/material/emissive/ao` 矩形全等、原点行一致；normal 仅 4 轴；material 灰度=序号×9 | NOT_ASSESSED |
| albedo 无自带光 | `[既有闸]` | `p95 of abs(L_albedo − L_beauty)/255 ≤ 0.3`（style.json 公式） | NOT_ASSESSED |
| 剪影与原点 | `[既有闸]` | IoU ≥0.90；原点行偏移 0px；占地变化 ≤1 体素 | NOT_ASSESSED |
| alpha 边缘 | `[既有闸]` | 羽化 ≤2px | NOT_ASSESSED |
| 预算 | `[既有闸]` | 源 PNG ≤4,194,304 B | NOT_ASSESSED |
| 色板与笔触档 | `[既有闸]` | 48–64 角色、全局 ≤192、单件 ≤96、每角色 3–5 明度档 | NOT_ASSESSED |
| 50% 缩略可读 | `[既有闸]` | 缩到 50% 仍能指认屋顶/门廊/窗光与唯一记忆钩 | NOT_ASSESSED |
| 发光归属 | `[既有闸]` | 非 EMISSIVE 区 emissive 像素 = 0；albedo 窗光像素 = 0 | NOT_ASSESSED |
| 材质分区一致率 | `[候选初值]` | 每族 ≥0.95、跨区渐变 ≤1%（Q1 §5.3；待 A/B 与 gate-rigor） | NOT_ASSESSED |
| 笔触存活 | `[候选初值]` | 50% 缩略边缘能量 ≥0.7 | NOT_ASSESSED |
| 接口净空 | `[设计判据]` | 前门净空 ≥1.6×2.2m；踏步 ≤0.2m；`clearance` 盒内 solid 体素数 = 0；5 个 anchor id 均存在且按 0.125m 吸附 | NOT_ASSESSED |
| 反样板间 | `[设计判据]` | 人物数=0、摆拍家具数=0、额外装饰件数=0；记忆钩数=1；材质键数=12 | NOT_ASSESSED |
| 季节/天气变体 | `[设计判据]` | 四季与雨雪只改通道/参数，albedo 字节不变；变体色全部落在 192 色板内 | NOT_ASSESSED |

> 上表是**概念交付的验收清单**，不是已完成的测试报告。任何项要写 PASS，必须由后续席位附真实命令与输出；agent 自报不算证据（WORLD-CLASS-BARS §0）。

---

## 8 边界与下一步

- 本文只完成概念裁定，**不生成候选图、不改草模、不补契约字段**。§4.3 的偏差是实现席必须 reconcile 的事项，不在本文偷改。
- 下一步由生产席按 G1→G5 走：先 reconcile 门洞/踏步/檐高与 anchor，再由程序化管线出 8 通道，AI 只交 albedo 并程序化回写其余 7 通道，最后按 §7 附证据判定。
- 禁止把本文件当宣传文案或样板间 brief 使用；任何「加一点装饰更好看」的改动，先回到 §1 的唯一记忆钩与 §3 的 12 键预算复核。
