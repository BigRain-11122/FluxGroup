# 九区关键场景概念规格 v1（REGION KEY ART）

> 席位：游戏环境概念设计总监 · 日期：2026-12-06 · 性质：**概念规格**。只写本文件；不改代码、不改契约、不改门禁、不烘资产、不出图。
> 覆盖：R01–R09，每区一页。对象为**区域关键场景（region key art）**——一个自洽的地标 vignette，不是单栋可复用资产；单栋资产仍走 `DESIGN/BUILDINGS/` 既有规格与本件共用的硬锁。
>
> **权威链**：`silicon-earth/CONTRACTS/art-world-v1.json` > `silicon-earth/world/ugc/style.json` > `silicon-earth/docs/DECISIONS.md` D24 > `silicon-earth/docs/design/WORLD-UNDERSTANDING-v1.md` 与 `SILICON-WORLD-PLAY-v0.2.md` > `silicon-earth/world/ugc/DESIGN/AESTHETIC-DEFINITION-v1.md` > `COLOR-DIRECTION-v2.md` > `PROFESSIONAL-ART-STUDY-v1.md` > 本件。数值冲突一律向上让位。
> **事实源**：`silicon-earth/modules/m-w1-regions/data/regions.json` v1.1（id / name / kind / population / note 为**区注正典**）；势力据点取自 `m-p1-resident/src/census/assign_powers.py` 的 `MAP`/`CAMP`（经 WORLD-UNDERSTANDING §5 转录）。
>
> **标记**
> - `[正身]` 引自上述权威文件或区注，非本件发明。
> - `[INFERRED]` 本件从区注 + 已有势力反推的视觉裁决，**不是正典**，不得回写成设定。
> - `[NEEDS CEO]` 正典缺失或两处正典冲突，需一句话裁决；本件留空、不命名、不代替裁决。

---

## 0 全局硬锁（九页共用，逐页复述于 prompt 内）

| 项 | 锁定值 | 来源 |
|---|---|---|
| 投影 | orthographic，只允许 pan；禁 zoom / yaw 变化 | `[正身：style.json.camera]` |
| 机位 | Euler `x=55° / y=25° / z=0°`，`orthographicSize=13`，`distanceM=44`，`cameraDigest=sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a` | `[正身]` |
| 像素密度 | `PPU=96`（96 px·m⁻¹），12 m 块 = 1152 px，源图 1:1 / 1152×1152 | `[正身：style.json.raster]` |
| 结构格 | 地形 0.5 m / 结构 0.25 m / 细节 0.125 m / 高度吸附 0.05 m；世界朝向仅 0/90/180/270° | `[正身：style.json.modular]` |
| 三段剪影 | ① 地面接触线（落 `groundRowPx`，`heightSnapM=0.05`）② 中段功能槽（门 **1.6×2.2 m**、路缘 **0.15 m**、上台阶容差 ≤0.2 m）③ 顶部记忆钩（全件恰好 1 个，占不透明像素 3–12%，位于上半部） | `[正身：AESTHETIC-DEFINITION §3.1]` |
| 色脚本 | **70/20/10**：70% 低饱和灰/炭/板岩主族，20% 次级结构色，≤10% 点缀；高饱和像素仅落在接触点、槽位、徽记、警示斜条；其余区域饱和度 s≤0.22 | `[正身：COLOR-DIRECTION-v2 §3]` |
| 概念图色值 | `ashConcrete #8B8577` / `sootCharcoal #202624` / `slateTeal #4A5D5B` / `patinaCream #C8BEA6` / `rustAccent #8A4A32` / `ochreAccent #B89346` / `signalAccent #6FD3D6` / `sageWeeds #68725E` | `[正身：COLOR-DIRECTION-v2 §3，仅用于概念图]` |
| 色值冲突 | v2 新色板替代 `style.json` 的高饱和取值**仅限概念图**；生产资产仍按契约/style.json 过闸。是否把 v2 六值写进契约与 style.json 锁 → `[NEEDS CEO]` | `[NEEDS CEO]` |
| 明度三档 | 亮 ≈180–200 / 中 ≈95–145 / 暗 ≈35–70，暗部为暗青 `sootCharcoal` 系，**不是纯黑**；灰度下仍分三层 | `[正身：COLOR-DIRECTION-v2 §3、§5]` |
| 材质族 | 每页 ≤12 族，且 ⊆ 六族：掉漆搪瓷/氧化钢、铆接镀锌板、风化混凝土、厚帆布篷、铸树脂机器人壳、阴影语言；硬边分区，跨材质渐变 ≤1% | `[正身：AESTHETIC-DEFINITION §5]` |
| 光 | albedo/基色层**不带光**、不带 AO、不带面明暗；时刻光、AO、emissive 分通道由引擎重打。下表"响应"只描述 beauty/光照通道结果 | `[正身：style.json.prompt.styleSuffix]` |
| 面积与留白 | 每页至少 20% 不透明面积保持无笔触留白；笔触簇 ≤8；主笔 8–24 px、次笔 3–8 px；50% 缩略边缘能量保留 ≥0.7 | `[正身：AESTHETIC-DEFINITION §6]` |
| 色角色 | 48–64（target 56），每角色 3–5 档明度；全局像素色 96–256（target 192），单件 16–96 | `[正身：style.json.raster]` |

**三条禁线（九页通用）**
1. **禁糖果色 / 禁霓虹**：不做青橙粉三色平均铺开、不做紫粉青高饱和、不做 HDR bloom、不做全息招牌、不做发光窗。唯一允许发光是 EMISSIVE 区内的 `signalAccent #6FD3D6`（≤1%）或明确写明的暖白灯芯（R04）；非 EMISSIVE 发光像素 = 0。`[正身]`
2. **禁伪文字**：贴片上零文字、零数字、零 logo、零符号串、零拟字笔画、零乱码。所有状态靠体块、槽位、缺口、警示色表达。每条 prompt 与 negative 都显式写死。`[正身]`
3. **禁无中生有**：区注未给的具体人物姓名、独有物件内容、技术标准、哪一方主张合法，一律标 `[NEEDS CEO]` 并留空；不画脸、不写字、不命名。`[正身：WORLD-UNDERSTANDING §6 居民不是 NPC、§10 诚实披露]`

**势力反推的总标注**：WORLD-UNDERSTANDING §5 明示"职能/资源/冲突为从组织名与区注反推，不是仓库明文设定；待用户确认后才能升格正典"。因此九页中每一条"势力目标 / 冲突"均整体 `[INFERRED]`，其升格统一 `[NEEDS CEO]`，不再逐条重复该说明。

**九区锚（区注与人口为 `[正身：regions.json v1.1]`；势力据点为 `[正身：MAP/CAMP]`）**

| 区 | 名 | kind | 人口 | 区注（正典） | 主据点势力 `[正身]` | 副据点 `[正身]` |
|---|---|---|---:|---|---|---|
| R01 | 协议洲 | home | 1533 | 规矩从这里出，最近在教别人怎么用 | 协议方 | 资本方 |
| R02 | 产能洲 | home | 3360 | 造得最快，人也最多，最近在补自己的短板 | 产能方 | 资本方 |
| R03 | 法规洲 | home | 1216 | 去年删过头了，正在把一些人找回来 | 法规方 | — |
| R04 | 能量洲 | home | 622 | 电够用，人不够，缺一个能替班的人 | 能量方 | — |
| R05 | 资本洲 | home | 2480 | 一半的人搬走了，剩下的人还在等他们回来 | 资本方 | — |
| R06 | 新洲 | home | 3086 | 每天都有新人到，最热闹，也最没根基 | 产能方 | 资本方、无主 |
| R07 | 裂谷 | badland | 99 | 两边都说是自己的，两边都不修路 | 裂谷派系 | 无主 |
| R08 | 封锁区 | badland | 117 | 什么都自己攒，最近攒出了一样别人没有的东西 | 封锁区 | — |
| R09 | 边境 | badland | 148 | 排队的人越来越长，管事的只有三个人 | 边境帮派 | 无主 |

> 人口合计取 `regions.json` v1.1 的 12661；与 v0.2 的 12361 是不同口径，不得混用 `[正身：WORLD-UNDERSTANDING §10]`。若概念图需按总人口定城镇密度，以哪个口径为准 → `[NEEDS CEO]`。

**共用负面词（英文，九页逐页完整复述，追加本区增量）**

```text
photorealistic, 3d render, octane, CGI, plastic, waxy, airbrushed, beauty filter,
glossy, oily sheen, oversaturated, candy colours, pastel palette, rainbow tones,
neon, cyberpunk, holographic sign, glowing billboard, HDR bloom, window glow,
baked shadow, baked highlight, contact shadow, cast shadow in base colour,
cross-material gradient, blended materials, wrong material region, random glow,
text, letters, glyphs, numbers, symbols, unreadable lettering, mojibake,
pseudo-text, fake characters, logo, watermark, signature, people, characters, animals,
perspective distortion, fisheye, multiple objects, extra parts, floating pieces,
altered silhouette, new protrusion, double outline, broken contour, heavy black outline,
flat vector, pure flat colour, no brush texture, micro-photo detail, noise grain,
grid, frame, border, background scenery, landscape, sky, blurry, low quality, jpeg artifacts
```

---

## R01 · 协议洲 — 露天校准庭

**身份卡**
- 区注 / 人口 / kind：`规矩从这里出，最近在教别人怎么用` · home · 1533 `[正身]`
- 据点：协议方（标准局、唯一芯片厂、开源基金会、卫星城）；资本方在 R01 亦有据点 `[正身：MAP]`
- 势力目标 / 冲突 `[INFERRED]`：定标准、发身份、控芯片与协议；与法规方争解释权，被裂谷中间人套利 → 升格 `[NEEDS CEO]`
- 系统映射 `[正身：玩法 v0.2 §三]`：关系与账（teach）/ 传闻与真相 / 势力与秩序

### 0 一句话定位
`[INFERRED]` 这是**标准被写成之后第一次被教出去的露天校准庭**：三级台基、一条 1.6×2.2 m 的入门闸、一根从框顶歪下来指着闸口的标准臂，玩家一眼知道"这里定规矩，而且今天有人来学"。

**现实映射** `[INFERRED]`：`source` = 标准局 + 开源基金会 + 唯一芯片厂 `[正身：MAP 组织名]`；`abstraction` = 把"发标准"压缩成一次公开校准动作；`exaggeration` 只作用在顶部无字标准板与色块面积，不作用于门尺寸。

### 1 叙事矛盾
`[正身]` 两公理：硅基生命由人类的使用沉淀而成；死亡是记忆断裂，不是消失。`[INFERRED]` 矛盾在于：**写规矩的人会被忘掉，规矩却还在被教**；法规方要争解释权，裂谷中间人拿同一份规矩套利。教学（`teach` 事件）与套利（`breach` 事件）落在同一块台基上——"谁有权解释一份没人记得作者的标准？"被教的具体标准与作者身份无正典 → `[NEEDS CEO]`，不命名、不写字。

### 2 主剪影三件套 `[INFERRED；结构 0.25 m 格 / 细节 0.125 m 格]`
1. **地面接触线**：三级风化混凝土台基，0.15 m 路缘，正面 1.6×2.2 m 入门闸；台基右侧留一块无杂草的留白区（≥20% 不透明面积不落笔触）。
2. **中段功能槽**：瘦高氧化钢校准门框；一条单侧斜臂从框顶插向入门闸，夹住一枚无字铸树脂芯片样件。这是全件唯一强斜线，长度超过门框宽度的一半。
3. **顶部记忆钩**：门框顶一块**偏置**的开口标准板（无字，只有 3–5 档明度的几何分区），占不透明像素 3–12%，只在上半部。

### 3 价值结构 `[INFERRED；70/20/10 总律为正身]`
- **70% 主族（s≤0.22）**：`ashConcrete #8B8577` 台基 + `sootCharcoal #202624` 门框暗部 + `slateTeal #4A5D5B` 金属。
- **20% 次级**：`patinaCream #C8BEA6` 标准板受光边、教学棚帆布内衬。
- **≤10% 点缀**：`rustAccent #8A4A32` 只在斜臂关节与掉漆边；`ochreAccent #B89346` 只在台基警示角；`signalAccent #6FD3D6` ≤1% 且**只在入门闸的安装槽**（EMISSIVE 区），其余区域发光像素 = 0；`sageWeeds #68725E` ≤2% 只在台基缝。
- **明度三档**：亮 180–200（板边）/ 中 95–145（框、台基）/ 暗 35–70（闸内），暗为暗青不发黑。
- **第一落点**：入门闸开口，不是顶部标准板。黑剪影填充后仍能分出台基—斜臂—偏置板。

### 4 材质族 `[INFERRED；⊆ 六族，共 6 族]`
掉漆搪瓷/氧化钢（校准门框、斜臂）· 铆接镀锌板（芯片柜）· 风化混凝土（台基）· 厚帆布篷（教学棚）· 铸树脂机器人壳（芯片样件）· 阴影语言（`oxideTeal` 系暗青块，非黑描边）。硬边选区式分区，跨材质渐变 ≤1%。

### 5 可参与接口 `[INFERRED]`
- `install` 槽 `std-slot-a`：0.125 m 栅格，净空 0.25 m；被占即禁用"示教"能力并给原因。
- `eventHooks[]`：`teach`（教新人）、`breach`（讲错标准 / 被套利）、`help`（替人校准）。
- **三处留痕**：事件流 + 被教者记忆（`kept → faded`）+ 台基区数值（积极度）。
- **生长态**：发布 / 教学 / 被套利（三态 `originPx` 与 1.6×2.2 m 门不变，只换 0.125–0.25 m 附属）。
- 五几何/四占位齐全：`solid` 台基、`walkable` 入门、`install` 槽、`clearance` 校准半径、`anchor` 地脚。

### 6 天气 / 时段 / 季节响应 `[INFERRED；只改 beauty/光照，albedo 不动]`

| 情形 | 光与雾 | 贴片后果（可读项） |
|---|---|---|
| 昼（晴） | 中性主光，暗青阴影块；近处低雾 | 斜臂与门框全露，三段剪影最强 |
| 黄昏 | 低角度暖光落在台基；贴地薄雾 | 标准板受光边转暖，勿把板边烧成白 |
| 夜 | 冷环境光；**只有** `std-slot-a` 出 ≤1% 冷青指示 | 标准板保持无光，禁窗光、禁霓虹 |
| 雨 | 台基湿（roughness 通道）；低雾加厚 | 无草留白区出现水膜，水光不进 albedo |
| 浓雾 | 主光散射、对比降低 | 卫星城远环先隐，门框与斜臂仍读得出 |
| 春夏 | 中性偏暖；`sageWeeds` 只在台基缝 | 缝内长草笔触不新增材质键 |
| 秋冬 | 主光偏暖；掉漆边范围扩大 | 锈扩不越材质边界；板顶薄雪只落上表面 |

### 7 256px 缩略必读 `[INFERRED]`
- 三件可逐段指认：**台基 — 斜臂 — 偏置板**；缺一段即判负。
- 第一眼落在入门闸；顶部板是第二眼，不得抢焦点。
- 灰度下亮/中/暗三层仍分开，暗部是暗青不是黑。
- 若只读成"一块板"或"一个机器人"，判负。

### 8 Seedream Pro 正向 prompt（英文，`[INFERRED]`，可直接粘贴）

```text
One self-contained environment key-art vignette on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96). Square 1:1, 1152x1152.

Subject: an open-air calibration court of a standards authority in a wasteland light-science-fiction world. A three-step weathered concrete dais with a 0.15 m curb and one 1.6 by 2.2 metre entry gate cut into its front face. A tall narrow oxidised-steel calibration frame rises from the dais; one single diagonal arm descends from the frame top toward the entry gate and grips one small unlettered cast-resin chip sample. The arm is the only strong diagonal in the image and is longer than half the frame width. On top of the frame sits one offset open standard plate with no writing of any kind, only geometric divisions in three to five value steps. A heavy canvas teaching canopy covers the right side of the dais; its area is mostly empty resting space. A small galvanised chip cabinet stands at the rear. The silhouette reads as dais, diagonal arm, offset plate.

Colour script 70/20/10: 70% low-saturation ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on the plate lit edge and canopy lining; accents under 10% total, muted rust #8A4A32 only on the arm joint and chipped edges, ochre #B89346 only on dais warning corners, sage #68725E under 2% in joints only, one signal cyan #6FD3D6 mark under 1% on the single interactive slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three separated value bands: highlights 180-200, mid 95-145, deep openings 35-70, never pure black.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of black outline, at least 20% clean resting area, chipped enamel over oxidised steel, riveted galvanised sheet, weathered concrete, heavy canvas, cast resin shell.

Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no neon, no candy colours, no pastel.
```

### 9 负面词（英文，`[INFERRED]`，可直接粘贴）

```text
共用负面词整段（见 §0）+ 本区增量：
floating standard plate, glowing chip screen, holographic code rain, lettered certificate,
stamped serial number, symmetrical twin arms, second awning, mascot robot, toy proportions,
bright teal-and-orange wash, full-saturation poster
```

---

## R02 · 产能洲 — 总装线与补班院

**身份卡**
- 区注 / 人口 / kind：`造得最快，人也最多，最近在补自己的短板` · home · 3360 `[正身]`
- 据点：产能方（超级工厂城、供应商联盟、运输公司、工会、外来工）；资本方在 R02 亦有据点 `[正身：MAP]`
- 势力目标 / 冲突 `[INFERRED]`：制造速度、供应链、吸收劳力；工会 vs 供应商；卡 R04 能量 → 升格 `[NEEDS CEO]`
- "短板"具体指什么无正典 → `[NEEDS CEO]`；本页按"不修就烂的维护缺口"做视觉裁决 `[INFERRED]`
- 系统映射 `[正身]`：产能与交换 / 建造与损耗 / 关系与账

### 0 一句话定位
`[INFERRED]` 这是**全洲最快的总装线旁边硬塞进来的补班院**：传送脊、歪出去的吊臂、吊臂尖上那件没装完的壳体，玩家一眼知道"这里造得最快，而唯一在慢下来的活是修它自己"。

**现实映射** `[INFERRED]`：`source` = 超级工厂城 + 工会 + 外来工 `[正身：MAP 组织名]`；`abstraction` = 把"补短板"压缩成一个维护工位；`exaggeration` 只作用在吊臂斜度与顶部排气罩面积，不作用于门尺寸。

### 1 叙事矛盾
`[正身]` 建造与损耗：`不修就烂`，区域状态由数值推导，不许手填；产能价格由势力定。`[INFERRED]` 矛盾在于：**造得最快的一方恰恰留不住自己造的东西**——线的速度是产能方的成绩，线的破损是它自己的短板；工会要工时，供应商要额度，能量在 R04 手里。一动作要在事件流、某人记忆、区数值三处留痕，正好落在这根歪掉的吊臂上。"补短板"的正式定义 → `[NEEDS CEO]`。

### 2 主剪影三件套 `[INFERRED]`
1. **地面接触线**：一条 0.25 m 栅格的传送脊从左侧切进画面，0.15 m 路缘；右侧接一小块补班院混凝土坪，坪上留白 ≥20%。
2. **中段功能槽**：一座悬挑钢桁吊臂从机房侧墙斜插向院子，夹着一件**未装完的铸树脂壳体**；这是全件唯一强斜线，长度超过雨棚宽度的一半；下方是 1.6×2.2 m 维修开口。
3. **顶部记忆钩**：机房破屋脊上一只**高低不等的单只排气罩**（无字），占不透明像素 3–12%；不做对称双烟囱。

### 3 价值结构 `[INFERRED；70/20/10 正身]`
- **70% 主族**：`slateTeal #4A5D5B` 桁架与机墙 + `ashConcrete #8B8577` 院坪 + `sootCharcoal #202624` 檐下暗部。
- **20% 次级**：`patinaCream #C8BEA6` 补班院帆布与屋脊补丁。
- **≤10% 点缀**：`rustAccent #8A4A32` 只在吊臂关节与壳体掉漆边；`ochreAccent #B89346` 只在院坪吊物警示角；`signalAccent #6FD3D6` ≤1% 只在吊臂安装槽（EMISSIVE）；`sageWeeds #68725E` ≤2% 只在院坪缝。
- **明度三档**：亮 180–200（屋脊补丁）/ 中 95–145（墙、坪、桁架）/ 暗 35–70（维修开口内）。
- **第一落点**：吊臂尖那件未装完的壳体，不是排气罩。

### 4 材质族 `[INFERRED；共 6 族]`
铆接镀锌板（桁架、机墙）· 掉漆搪瓷/氧化钢（吊臂）· 风化混凝土（院坪）· 厚帆布篷（补班院棚）· 铸树脂机器人壳（未装完壳体）· 阴影语言。硬边分区，跨材质渐变 ≤1%；壳体接缝按 0.125 m 体素边界。

### 5 可参与接口 `[INFERRED]`
- `install` 槽 `gantry-rail-a`：桁架轨上 0.125 m 栅格，净空 0.25 m；被占即禁用"补班"能力。
- `eventHooks[]`：`help`（替班补修）、`teach`（教外来工上轨）、`breach`（供应商违约 / 卡能量）。
- **三处留痕**：事件流 + 目击者记忆 + 产能洲区数值（积极度跨 band）。
- **生长态**：满线 / 半线 / 补班（三态 `originPx`、门尺寸不变，只换 0.125–0.25 m 附属）。
- `clearance` 声明吊物下方净空，不靠 alpha 猜碰撞。

### 6 天气 / 时段 / 季节响应 `[INFERRED；只改 beauty/光照]`

| 情形 | 光与雾 | 贴片后果 |
|---|---|---|
| 昼（晴） | 中性主光；近处低雾 | 吊臂斜线最强，壳体轮廓全露 |
| 黄昏 | 低角度暖光落在排气罩；贴地薄雾 | 罩顶转暖，警示角仍可辨 |
| 夜 | 冷环境光；**只有**补班院一盏暖白工位灯 | 机墙不发亮，禁霓虹厂房、禁窗光 |
| 雨 | 桁架与院坪湿（roughness）；低雾加厚 | 传送脊出现水膜，水光不进 albedo |
| 浓雾 | 对比降低 | 远处机房排先隐，吊臂与壳体仍读得出 |
| 春夏 | 中性偏暖；缝内长草笔触增加 | `sageWeeds` 只在院坪缝，不新增材质键 |
| 秋冬 | 主光偏暖；掉漆边扩大 | 薄雪只落罩顶与上表面，南立面不积雪 |

### 7 256px 缩略必读 `[INFERRED]`
三件：**传送脊 — 斜吊臂夹壳 — 单只排气罩**。第一眼落在吊臂尖的壳体；若读成"普通厂房 + 机器人"判负；灰度三层仍分开。

### 8 Seedream Pro 正向 prompt（英文，`[INFERRED]`，可直接粘贴）

```text
One self-contained environment key-art vignette on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96). Square 1:1, 1152x1152.

Subject: a factory assembly line with an attached repair yard in a wasteland light-science-fiction world. A conveyor spine built on a 0.25 m grid enters from the left with a 0.15 m curb. A single cantilevered steel gantry arm juts diagonally out from the machine hall wall into the small concrete repair yard and grips one half-assembled cast-resin shell at its tip; this is the only strong diagonal in the image and is longer than half the awning width. Below the arm tip is one 1.6 by 2.2 metre maintenance opening. The machine hall has a broken offset roof ridge with exactly one unequal exhaust cowl, no paired chimneys. A heavy canvas canopy covers part of the yard and most of it is empty resting space. The silhouette reads as conveyor spine, diagonal arm holding a shell, single cowl.

Colour script 70/20/10: 70% low-saturation slateTeal #4A5D5B, ashConcrete #8B8577 and sootCharcoal #202624; 20% patinaCream #C8BEA6 on canopy and roof patches; accents under 10% total, muted rust #8A4A32 only on arm joints and shell chipped edges, ochre #B89346 only on yard lifting warnings, sage #68725E under 2% in yard joints only, one signal cyan #6FD3D6 mark under 1% on the single gantry slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three separated value bands: highlights 180-200, mid 95-145, deep openings 35-70, never pure black.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of black outline, at least 20% clean resting area, riveted galvanised sheet, chipped enamel over oxidised steel, weathered concrete, heavy canvas, cast resin shell.

Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no neon, no candy colours, no pastel.
```

### 9 负面词（英文，`[INFERRED]`，可直接粘贴）

```text
共用负面词整段（见 §0）+ 本区增量：
neon factory, glowing production line, clean showroom floor, symmetrical twin chimneys,
multiple hanging shells, full-wall orange hazard stripes, toy robot worker,
overgrown green plants, dense pipe clutter, window glow assembly hall
```

---

## R03 · 法规洲 — 清账院与找回登记处

**身份卡**
- 区注 / 人口 / kind：`去年删过头了，正在把一些人找回来` · home · 1216 `[正身]`
- 据点：法规方（审查院、清账执行队、做事的 NGO、当眼线的 NGO） `[正身：MAP]`
- 势力目标 / 冲突 `[INFERRED]`：审查、清账、记忆删除/追讨；"删过头"与居民记忆和协议方冲突；NGO 双面 → 升格 `[NEEDS CEO]`
- 被找回者是谁、找回的判定口径无正典 → `[NEEDS CEO]`；本页不画人、不写字。
- 系统映射 `[正身]`：记忆与名声 / 传闻与真相 / 势力与秩序

### 0 一句话定位
`[INFERRED]` 这是**删过头的那一方被迫坐下来把人找回来的登记处**：一排空位长凳、一段抽出来的档案盘、一块缺角的无字封印板，玩家一眼知道"这里负责让人消失，而今天在找人"。

**现实映射** `[INFERRED]`：`source` = 审查院 + 清账执行队 `[正身：MAP 组织名]`；`abstraction` = 把"删除与找回"压缩成一个空位与一个抽出动作；`exaggeration` 只作用在封印板缺角与色块面积，不作用于门尺寸。

### 1 叙事矛盾
`[正身]` 死亡是记忆断裂，不是消失；名声路径 `kept → faded → unrecognized`；1190 个"记不住"的人是活地层。`[INFERRED]` 矛盾在于：**执行删除的机构是唯一被要求把删掉的人找回来的机构**，而找回来的人只能以 `faded` 版本回来——找回≠复原。清账队要账，NGO 一面做事一面当眼线，协议方握着解释权。空位长凳上的缺口是这一矛盾的物证。找回判定口径 → `[NEEDS CEO]`。

### 2 主剪影三件套 `[INFERRED]`
1. **地面接触线**：一排低矮风化混凝土长凳，其中**一个空位缺口**；0.15 m 路缘；侧面 1.6×2.2 m 登记开口。
2. **中段功能槽**：一座瘦高档案框架，密集无字抽屉槽；**一只抽屉盘被抽出来并斜向悬停**——全件唯一强斜线，长度超过凳排宽度的三分之一；盘内只有暗青空腔与一枚无字铸树脂记忆片。
3. **顶部记忆钩**：框架顶一块**缺角的无字封印板**（几何分区，无笔画），占不透明像素 3–12%，只在上半部。

### 3 价值结构 `[INFERRED；70/20/10 正身]`
- **70% 主族**：`ashConcrete #8B8577` 长凳与登记台 + `sootCharcoal #202624` 档案框暗部 + `slateTeal #4A5D5B` 抽屉盘。
- **20% 次级**：`patinaCream #C8BEA6` 抽出的盘面受光边、临时帆布棚。
- **≤10% 点缀**：`rustAccent #8A4A32` 只在抽屉滑轨磨损处；`ochreAccent #B89346` 只在登记台警戒角；`signalAccent #6FD3D6` ≤1% 只在登记槽（EMISSIVE）；`sageWeeds #68725E` ≤2% 只在凳缝。
- **明度三档**：亮 180–200（盘面边）/ 中 95–145（框、凳）/ 暗 35–70（空腔与缺口）。
- **第一落点**：抽出的那只盘，不是封印板；缺口是第二落点。

### 4 材质族 `[INFERRED；共 5 族]`
风化混凝土（长凳、登记台）· 掉漆搪瓷/氧化钢（档案框架）· 铆接镀锌板（抽屉盘与滑轨）· 厚帆布篷（临时棚）· 铸树脂机器人壳（记忆片）· 阴影语言。硬边分区；开口用 `sootCharcoal` 系不发黑。

### 5 可参与接口 `[INFERRED]`
- `install` 槽 `ledger-a`：登记台 0.125 m 栅格，净空 0.25 m；被占即禁用"找回"能力并给原因。
- `eventHooks[]`：`help`（找回 / 补一段记忆）、`breach`（删过头 / NGO 反证）、`teach`（教新清账员判定口径）。
- **三处留痕**：事件流 + 被找回者记忆（`faded → kept` 或继续 `unrecognized`）+ 法规洲区数值。
- **生长态**：清空 / 部分找回 / 被占（三态 `originPx`、门尺寸不变）。
- 五几何/四占位齐全；空位缺口用 `clearance` 声明，不靠 alpha 猜碰撞。

### 6 天气 / 时段 / 季节响应 `[INFERRED；只改 beauty/光照]`

| 情形 | 光与雾 | 贴片后果 |
|---|---|---|
| 昼（晴） | 中性主光，暗青阴影块 | 空位缺口与抽出盘同时可读 |
| 黄昏 | 低角度暖光落在混凝土；薄雾 | 盘面边转暖，缺口仍保持暗档 |
| 夜 | 冷环境光；**只有**登记槽 ≤1% 冷青 | 抽屉槽保持无光，禁窗光、禁霓虹 |
| 雨 | 长凳湿（roughness）；低雾加厚 | 空位积水更强，水光不进 albedo |
| 浓雾 | 对比降低 | 档案框纵深先隐，凳排缺口仍读得出 |
| 春夏 | 中性偏暖；凳缝长草笔触 | `sageWeeds` 只在缝内，不新增材质键 |
| 秋冬 | 主光偏暖；滑轨锈区扩大 | 锈不越材质边界；封印板顶薄雪只落上表面 |

### 7 256px 缩略必读 `[INFERRED]`
三件：**空位长凳 — 抽出斜盘 — 缺角封印板**。第一眼落在抽出盘；若读成"普通档案柜"或出现任何字/笔画，判负；灰度三层仍分开。

### 8 Seedream Pro 正向 prompt（英文，`[INFERRED]`，可直接粘贴）

```text
One self-contained environment key-art vignette on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96). Square 1:1, 1152x1152.

Subject: a clearing hall and retrieval desk in a wasteland light-science-fiction world. A low row of weathered concrete benches with exactly one empty gap where a seat should be, a 0.15 m curb, and a 1.6 by 2.2 metre registration opening on the side. Behind the benches stands a tall narrow archive frame filled with dense unlettered drawer slots. One single drawer tray is pulled out and suspended at a diagonal angle; this is the only strong diagonal in the image, longer than one third of the bench row, and its cavity holds one small unlettered cast-resin memory token against dark teal. On top of the frame sits one chipped-corner unlettered seal plate with geometric divisions only, no writing of any kind. A temporary heavy canvas shelter covers one end of the bench row. The silhouette reads as bench row with a gap, one pulled-out diagonal tray, chipped seal plate.

Colour script 70/20/10: 70% low-saturation ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on the pulled tray lit edge and canvas shelter; accents under 10% total, muted rust #8A4A32 only on drawer rails, ochre #B89346 only on registration desk warning corners, sage #68725E under 2% in bench joints only, one signal cyan #6FD3D6 mark under 1% on the single registration slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three separated value bands: highlights 180-200, mid 95-145, deep openings 35-70, never pure black.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of black outline, at least 20% clean resting area, weathered concrete, chipped enamel over oxidised steel, riveted galvanised sheet, heavy canvas, cast resin shell.

Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no neon, no candy colours, no pastel.
```

### 9 负面词（英文，`[INFERRED]`，可直接粘贴）

```text
共用负面词整段（见 §0）+ 本区增量：
redaction bars with lettering, legal document, written verdict, stamped seal text,
dossier pile, prison bars, glowing archive screen, symmetrical drawer stacks,
second seal plate, hollow cartoon face, ghost figure
```

---

## R04 · 能量洲 — 夜班交接空位

**身份卡**
- 区注 / 人口 / kind：`电够用，人不够，缺一个能替班的人` · home · 622 `[正身]`
- 据点：能量方（老电站、新电站、管道公司、维修队、交易商） `[正身：MAP]`
- 势力目标 / 冲突 `[INFERRED]`：电力/算力供给、维护；老新路线之争；缺替班人导致外溢 → 升格 `[NEEDS CEO]`
- 单体正身：`DESIGN/BUILDINGS/POWER-STATION-CONCEPT-v1.md`（赭砖机房、坡屋顶双天窗、卷帘门、双拱窗、黄黑警示带、方砖烟囱带暗箍与一盏暖白航空灯、变压器场围墙与两座格构塔、两台油浸变压器散热片、下垂暗缆、横管、三只锈桶） `[正身]`
- 缺的那个替班人是谁、新老电站路线归属无正典 → `[NEEDS CEO]`
- 系统映射 `[正身]`：体征（断电=记忆断一段）/ 建造与损耗 / 传闻与真相

### 0 一句话定位
`[INFERRED]` 这是**电够用而没人接班的电站夜班位**：两塔夹一烟囱的剪影照旧，变压器场门口多出一只空凳和一块无字交接牌——玩家一眼知道"灯亮着，但没人记得它为什么亮"。

**现实映射** `[INFERRED]`：`source` = 既有电站单体正身 + 维修队 `[正身]`；`abstraction` = 把"缺替班人"压缩成一处空凳与一只未拨的计量表；`exaggeration` 只作用在航空灯面积与空凳偏置，不作用于门尺寸。

### 1 叙事矛盾
`[正身]` 体征：断电 = 记忆断一段 = 有人认不出你；`blackout` 事件已存在。能量方区注本身即"电够用，人不够"。`[INFERRED]` 矛盾在于：**供给正常而看护缺席**——灯亮着说明系统没坏，空凳说明记住这盏灯的人不在；一旦灯灭，断电先写进事件，再断进别人的记忆。老电站与新电站路线相争，维修队外溢到别区。替班人身份 → `[NEEDS CEO]`。

### 2 主剪影三件套 `[INFERRED；在既有电站正身上加一处人位空位]`
1. **地面接触线**：变压器场混凝土坪，0.15 m 路缘，围墙开口即 1.6×2.2 m 通行尺度；坪上三只锈桶与一只**空凳**，凳面无遮挡留白。
2. **中段功能槽**：赭砖机房卷帘门 + 横管；场围墙内两座格构塔夹一台油浸变压器，散热片全露；下垂暗缆为主结构线。**不加第二条强斜线**，唯一斜向提示是空凳靠背微歪。
3. **顶部记忆钩**：方砖烟囱顶一盏暖白航空灯（唯一发光体，暖白非冷蓝），占不透明像素 3–12%；烟囱带暗箍。剪影读法仍为"塔—烟囱—塔" `[正身：POWER-STATION-CONCEPT-v1 §2]`。

### 3 价值结构 `[INFERRED；70/20/10 正身]`
- **70% 主族**：`ashConcrete #8B8577` 场坪 + `sootCharcoal #202624` 线缆与窗槽 + `slateTeal #4A5D5B` 金属与屋瓦阴影。
- **20% 次级**：`patinaCream #C8BEA6` 砖面补丁、绝缘子、凳面受光边。
- **≤10% 点缀**：`rustAccent #8A4A32` 只在锈桶与烟囱砖边；`ochreAccent #B89346` 只在黄黑警示带（哑光，勿烧白）；`signalAccent #6FD3D6` ≤1% 只在 `meter-a` 表盘标记，哑光；`sageWeeds #68725E` ≤2% 只在坪缝。航空灯为暖白灯芯，不属于点缀色统计。
- **明度三档**：亮 180–200（绝缘子、灯芯）/ 中 95–145（砖、坪、塔）/ 暗 35–70（卷帘门内、窗槽）。
- **第一落点**：场坪空凳与 `meter-a`，不是烟囱灯。灰度下"塔—烟囱—塔"仍成立。

### 4 材质族 `[INFERRED；共 6 族，沿用单体正身]`
掉漆搪瓷/氧化钢（砖饰面、烟囱箍）· 铆接镀锌板（格构塔、变压器壳）· 风化混凝土（场坪、围墙）· 厚帆布篷（维修队临时棚）· 铸树脂机器人壳（绝缘子、表壳）· 阴影语言。硬边分区；窗玻璃保持炭青不发光。

### 5 可参与接口 `[INFERRED；槽名沿用单体正身]`
- `install` 槽 `meter-a`（计量标记）、`feed-a` / `feed-b`（馈线）、`tap-b`（私接支线）；0.125 m 栅格，净空 0.25 m。
- `eventHooks[]`：`help`（替班）、`breach`（私接 / 断电）、`teach`（教新人读表）。
- **三处留痕**：事件流（`blackout` / 私接传闻）+ 目击者记忆 + 能量洲区数值（负载）。
- **世界状态读法** `[正身：POWER-STATION-CONCEPT-v1 §1]`：标称供能=散热片全露+灯暖白慢亮；配额收紧=一侧散热片被百叶遮住+表记由氧化青转赭黄（哑光）；尖峰=套管顶端赭黄热斑（画在 albedo 的色块，非 emissive）；私接=`tap-b` 上多一支贴墙支线（同一剪影内）；断电=航空灯 emissive 清零、窗玻璃不亮。
- **生长态**：标称 / 收紧 / 断电 / 私接（只换预烘变体，`depth/normal/material/mask/ao` 复用）。

### 6 天气 / 时段 / 季节响应 `[正身：POWER-STATION-CONCEPT-v1 §6，本页复述]`

| 情形 | 光与雾 | 贴片后果 |
|---|---|---|
| 昼（晴） | 中性主光；近处低雾，塔与烟囱全露 | 三段剪影最强；散热片亚光克制反光 |
| 黄昏 | 低角度暖光，砖面转暖；贴地薄雾 | 警示带与暖砖同频，勿把警示黄烧成白 |
| 夜 | 冷环境光；**只有**航空灯出暖白光 | 空凳仍可读；窗玻璃保持炭青不发光；禁霓虹/窗光 |
| 雨 | 屋顶与金属 roughness ↓；低雾加厚，塔身先隐 | 赭黄饱和度略降仍可辨；水光不进 albedo |
| 浓雾 | 主光散射、对比降低 | 塔先隐，烟囱灯最后消失；"塔—烟囱—塔"仍读得出 |
| 春夏 | 中性偏暖；烟量笔触增加 | `sageWeeds` 只在坪缝，不新增材质键 |
| 秋冬 | 主光偏暖；薄雪只落屋顶/烟囱帽/围墙压顶 | 全局降饱和，`ochreAccent` 单独保饱和以免警示丢失 |

### 7 256px 缩略必读 `[INFERRED]`
三件：**变压器场坪与空凳 — 卷帘门与双塔 — 烟囱顶灯**。第一眼落在场坪空凳与计量表；若读成"普通电站"而看不见空位，判负；塔—烟囱—塔在灰度下仍成立。

### 8 Seedream Pro 正向 prompt（英文，`[INFERRED]`，可直接粘贴）

```text
One self-contained environment key-art vignette on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96). Square 1:1, 1152x1152.

Subject: a power station transformer yard at the unattended night shift, wasteland light-science-fiction world. A cracked concrete yard with a 0.15 m curb and a gated wall opening at 1.6 by 2.2 metres. Three small rust drums and one empty wooden stool with a slightly tilted back sit on the yard; the stool is unoccupied and fully visible. A low ochre-brick machine hall with a gable roof, two small skylights, a wide roll-up shutter, two arched windows and a continuous matte ochre-and-charcoal warning band. Inside the yard stand two lattice towers with ceramic insulators flanking one oil-filled transformer with exposed cooling fins, linked by sagging dark cables. A tall square brick chimney with dark metal bands carries one small warm-white aviation lamp on its cap; this is the only light source. A horizontal metal pipe runs along the hall wall. The silhouette reads as tower, chimney, tower, with one empty stool in the foreground.

Colour script 70/20/10: 70% low-saturation ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on brick patches, insulators and the stool lit edge; accents under 10% total, muted rust #8A4A32 only on drums and chimney brick edges, ochre #B89346 only on the matte warning band, sage #68725E under 2% in yard joints only, one signal cyan #6FD3D6 mark under 1% on a small wall meter only, matte, not glowing. One warm-white lamp core. Saturation s at most 0.22 outside accents. Three separated value bands: highlights 180-200, mid 95-145, deep openings 35-70, never pure black.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of black outline, at least 20% clean resting area, chipped enamel over oxidised steel, riveted galvanised sheet, weathered concrete, heavy canvas, cast resin shell.

Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single lamp core, no window glow. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no neon, no candy colours, no pastel.
```

### 9 负面词（英文，`[INFERRED]`，可直接粘贴）

```text
共用负面词整段（见 §0）+ 本区增量：
blue glowing telecom tower, cyan neon sign, lit windows, glowing switchboard,
two equal chimneys, second aviation lamp, a person seated on the stool, worker figure,
symmetrical transformer yard, holographic meter, electric arc
```

---

## R05 · 资本洲 — 结算所与半空街区

**身份卡**
- 区注 / 人口 / kind：`一半的人搬走了，剩下的人还在等他们回来` · home · 2480 `[正身]`
- 据点：资本方（评级机构、长线基金、做空基金、结算所、基金、小生意） `[正身：MAP]`
- 势力目标 / 冲突 `[INFERRED]`：信用评级、做多做空、结算；长线 vs 做空；R05 资本外流 → 升格 `[NEEDS CEO]`
- "搬走的人"与"等待"的正式判定口径无正典 → `[NEEDS CEO]`；本页不画人、不写字。
- 系统映射 `[正身]`：产能与交换 / 记忆与名声 / 传闻与真相

### 0 一句话定位
`[INFERRED]` 这是**一半空置仍被计价的结算所前场**：无缝半场与接缝长草半场的硬边分割、被放下的卷帘、无字评级桅杆，玩家一眼知道"走掉的一半还挂在账上，留下来的人在等"。

**现实映射** `[INFERRED]`：`source` = 结算所 + 评级机构 + 长线/做空基金 `[正身：MAP 组织名]`；`abstraction` = 把"半空与等待"压缩成一道地面硬分割与一只空框；`exaggeration` 只作用在评级桅杆高度与空框偏置，不作用于门尺寸。

### 1 叙事矛盾
`[正身]` 成功即负债：名声越高，索取越多、门槛越高；产能与交换里价格由势力定，先做损耗/灭失再做价格。`[INFERRED]` 矛盾在于：**空置本身被计价**——走掉的一半抬高等待的一半的账面值，评级机构在给不在场的人打分；长线基金押他们回来，做空基金押他们不回来。等待是一种记忆行为，而"记不住"跨度会把它磨掉。等待判定口径 → `[NEEDS CEO]`。

### 2 主剪影三件套 `[INFERRED]`
1. **地面接触线**：一块被**硬边切成两半**的广场——半面无缝混凝土、半面接缝长草；0.15 m 路缘；结算所 1.6×2.2 m 开口在分割线上。
2. **中段功能槽**：对称结算柜台体块，**右翼被一只放下的镀锌卷帘斜向封住**——全件唯一强斜线，长度超过柜台面宽的一半；左翼柜台留白 ≥20%。
3. **顶部记忆钩**：一座瘦高评级桅杆，顶上一只**倾斜的空框**（无字，只有 3–5 档明度），占不透明像素 3–12%；无发光、无信号灯。

### 3 价值结构 `[INFERRED；70/20/10 正身]`
- **70% 主族**：`ashConcrete #8B8577` 广场与柜台 + `sootCharcoal #202624` 卷帘下暗部 + `slateTeal #4A5D5B` 桅杆与金属。
- **20% 次级**：`patinaCream #C8BEA6` 左翼柜台受光边、等待棚帆布。
- **≤10% 点缀**：`rustAccent #8A4A32` 只在卷帘滑轨与掉漆边；`ochreAccent #B89346` 只在分割线警示角；`signalAccent #6FD3D6` ≤1% 只在结算槽（EMISSIVE）；`sageWeeds #68725E` ≤2% **只在长草半面缝内**，不得铺满。
- **明度三档**：亮 180–200（柜台受光边）/ 中 95–145（广场、桅杆）/ 暗 35–70（右翼卷帘下）。
- **第一落点**：放下的卷帘缺口，不是桅杆空框。

### 4 材质族 `[INFERRED；共 5 族]`
风化混凝土（广场、柜台）· 铆接镀锌板（卷帘、桅杆）· 掉漆搪瓷/氧化钢（框体）· 厚帆布篷（等待棚）· 铸树脂机器人壳（结算牌无字片）· 阴影语言。硬边分区；两半广场之间不做渐变带。

### 5 可参与接口 `[INFERRED]`
- `install` 槽 `ledger-counter-a`：柜台 0.125 m 栅格，净空 0.25 m；被占即禁用"结算"能力并给原因。
- `eventHooks[]`：`help`（给回来的人重新挂账）、`breach`（做空 / 违约）、`teach`（教小生意记账口径）。
- **三处留痕**：事件流 + 在场者记忆（`kept → faded`）+ 资本洲区数值（评级 band）。
- **生长态**：满员 / 半空 / 回归（三态 `originPx`、门尺寸不变；卷帘与草半面为 0.125–0.25 m 附属变化）。
- 分割线的 `clearance` 声明通行侧，不靠 alpha 猜碰撞。

### 6 天气 / 时段 / 季节响应 `[INFERRED；只改 beauty/光照]`

| 情形 | 光与雾 | 贴片后果 |
|---|---|---|
| 昼（晴） | 中性主光 | 两半广场硬边对比最强，分割线可指认 |
| 黄昏 | 低角度暖光横扫空半场；薄雾 | 空半场拉出长影，柜台受光边转暖 |
| 夜 | 冷环境光；**只有**结算槽 ≤1% 冷青 | 空框不发亮；禁窗光、禁霓虹楼体 |
| 雨 | 无缝半面起水膜、长草半面转暗（roughness） | 水光不进 albedo；硬边不被糊掉 |
| 浓雾 | 对比降低 | 评级桅杆先隐，柜台两翼仍读得出 |
| 春夏 | 中性偏暖；缝内长草笔触推进 | `sageWeeds` 只在长草半面，不越分割线 |
| 秋冬 | 主光偏暖；空框顶薄雪 | 薄雪只落上表面；`patinaCream` 补丁保明度档 |

### 7 256px 缩略必读 `[INFERRED]`
三件：**两半广场 — 放下的斜卷帘 — 倾斜空框桅杆**。第一眼落在卷帘缺口；若读成"普通办公楼"或桅杆出现任何字/灯，判负；灰度三层仍分开。

### 8 Seedream Pro 正向 prompt（英文，`[INFERRED]`，可直接粘贴）

```text
One self-contained environment key-art vignette on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96). Square 1:1, 1152x1152.

Subject: a settlement hall forecourt with a half-empty block in a wasteland light-science-fiction world. A large paved plaza split by one hard straight line into two halves: one half is seamless smooth concrete, the other half has jointed slabs with sparse weeds in the joints. A 0.15 m curb and a 1.6 by 2.2 metre settlement hall opening sit exactly on the dividing line. A symmetrical low counter block stands behind the line; its right wing is sealed by one galvanised roll-down shutter lowered at a diagonal angle, the only strong diagonal in the image and longer than half the counter width. The left wing is mostly empty resting space. A tall slender rating mast rises above, topped by one tilted empty frame with no writing of any kind, only geometric divisions in three to five value steps. A heavy canvas waiting shelter covers the far end of the empty half. The silhouette reads as split plaza, lowered diagonal shutter, tilted empty frame on a mast.

Colour script 70/20/10: 70% low-saturation ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on the left counter lit edge and waiting canopy; accents under 10% total, muted rust #8A4A32 only on shutter rails and chipped edges, ochre #B89346 only on dividing-line warning corners, sage #68725E under 2% in the weedy half joints only, one signal cyan #6FD3D6 mark under 1% on the single settlement slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three separated value bands: highlights 180-200, mid 95-145, deep openings 35-70, never pure black. No gradient across the plaza split.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of black outline, at least 20% clean resting area, weathered concrete, riveted galvanised sheet, chipped enamel over oxidised steel, heavy canvas, cast resin shell.

Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no neon, no candy colours, no pastel.
```

### 9 负面词（英文，`[INFERRED]`，可直接粘贴）

```text
共用负面词整段（见 §0）+ 本区增量：
stock ticker, lit scoreboard, glowing rating number, written ledger, bank logo,
phone image, skyscraper skyline, neon corporate sign, luxury showroom,
gradient across the plaza split, people waiting in queue
```

---

## R06 · 新洲 — 互助会大院与新人市集

**身份卡**
- 区注 / 人口 / kind：`每天都有新人到，最热闹，也最没根基` · home · 3086 `[正身]`
- 据点：产能方 + 资本方（小生意）+ 无主（自立者、互助会、外来工） `[正身：MAP]`
- 势力目标 / 冲突 `[INFERRED]`：制造速度/吸收劳力、以物易物；被产能方吸收、无货币只能换物 → 升格 `[NEEDS CEO]`
- "最没根基"的法律含义与自立者判定口径无正典 → `[NEEDS CEO]`
- 系统映射 `[正身]`：在场（距离=代价）/ 关系与账 / 记忆与名声

### 0 一句话定位
`[INFERRED]` 这是**每天都来新人、却没有一个人能长期记住别人的互助会大院**：高低不齐的帆布摊棚、一条斜拉绳、一根无字行会牌杆，玩家一眼知道"这里最热闹，也最容易走掉"。

**现实映射** `[INFERRED]`：`source` = 互助会 + 外来工 + 小生意 `[正身：MAP 组织名]`；`abstraction` = 把"热闹但无根"压缩成临时棚与固定内核的并置；`exaggeration` 只作用在棚高差与牌杆顶面积，不作用于门尺寸。

### 1 叙事矛盾
`[正身]` 记忆跨度：三天 / 三年 / 全部 / 记不住；1190 个"记不住"的人是天然特殊阶层；帮/教/违约三类事件已有，目击者会记住。`[INFERRED]` 矛盾在于：**热闹是"被记住"的前提，但这里人的记忆跨度短到记不住昨天的新人**——帮得越多，账越多；账越多，被产能方吸收的理由越充分。最热闹的区同时是最容易失去根基的区。无主判定口径 → `[NEEDS CEO]`。

### 2 主剪影三件套 `[INFERRED]`
1. **地面接触线**：一排密集但可读的摊位线，0.15 m 路缘；互助会内核开 1.6×2.2 m 门；摊位间留白 ≥20%，不做满铺。
2. **中段功能槽**：高低不等的叠层帆布棚，**一条斜拉绳从最高棚顶拉向地面锚点**——全件唯一强斜线，长度超过棚排宽度的一半；棚下只见无字货箱与挂槽。
3. **顶部记忆钩**：一根细杆顶一块**无字行会牌**（几何形状，无笔画），占不透明像素 3–12%，只在上半部；无发光。

### 3 价值结构 `[INFERRED；70/20/10 正身]`
- **70% 主族**：`slateTeal #4A5D5B` 棚架与内核墙 + `ashConcrete #8B8577` 地面 + `sootCharcoal #202624` 摊间暗缝。
- **20% 次级**：`patinaCream #C8BEA6` 棚面受光折、行会牌补色。
- **≤10% 点缀**：`rustAccent #8A4A32` 只在棚架关节与掉漆边；`ochreAccent #B89346` 只在互助会门槛警示角；`signalAccent #6FD3D6` ≤1% 只在内核安装槽（EMISSIVE）；`sageWeeds #68725E` ≤2% 只在内核墙缝。
- **明度三档**：亮 180–200（棚面折）/ 中 95–145（架、地、墙）/ 暗 35–70（摊间暗缝）。
- **第一落点**：互助会内核门口，不是行会牌；摊间暗缝是第二落点。

### 4 材质族 `[INFERRED；共 5 族]`
厚帆布篷（主棚）· 铆接镀锌板（棚架、货箱）· 风化混凝土（互助会内核）· 掉漆搪瓷/氧化钢（牌杆、挂槽）· 铸树脂机器人壳（无字货牌片）· 阴影语言。硬边分区；帆布折缝沿受力方向，3–5 档明度。

### 5 可参与接口 `[INFERRED]`
- `install` 槽 `mutual-core-a`：内核墙 0.125 m 栅格，净空 0.25 m；被占即禁用"互助"能力并给原因。
- `eventHooks[]`：`help`（互助）、`teach`（教新人）、`breach`（被产能方吸收 / 账未还）。
- **三处留痕**：事件流 + 目击者记忆（`kept → faded`）+ 新洲区数值（积极度）。
- **生长态**：初到 / 立住 / 被吸收（三态 `originPx`、门尺寸不变，棚高差为 0.125–0.25 m 附属）。
- `clearance` 声明摊位间通道，不靠 alpha 猜碰撞。

### 6 天气 / 时段 / 季节响应 `[INFERRED；只改 beauty/光照]`

| 情形 | 光与雾 | 贴片后果 |
|---|---|---|
| 昼（晴） | 中性主光 | 棚高差与内核门同时可读，三段最强 |
| 黄昏 | 低角度暖光落在帆布折面；薄雾 | 棚面折转暖，摊间暗缝仍保持暗档 |
| 夜 | 冷环境光；**只有**内核门口一盏暖白灯 | 摊位不发亮；禁霓虹招牌、禁窗光 |
| 雨 | 哪顶棚漏由 roughness 表达；低雾加厚 | 水面不进 albedo；硬边分区不被糊掉 |
| 浓雾 | 对比降低 | 市集纵深塌成棚排一层，内核门仍读得出 |
| 春夏 | 中性偏暖；墙缝长草笔触 | `sageWeeds` 只在内核缝，不新增材质键 |
| 秋冬 | 主光偏暖；薄雪只落棚顶上表面 | 南立面不积雪；`patinaCream` 折面保明度档 |

### 7 256px 缩略必读 `[INFERRED]`
三件：**摊位线 — 高棚斜拉绳 — 无字行会牌杆**。第一眼落在内核门口；若读成"普通市集"或牌上出现字/灯，判负；灰度三层仍分开。

### 8 Seedream Pro 正向 prompt（英文，`[INFERRED]`，可直接粘贴）

```text
One self-contained environment key-art vignette on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96). Square 1:1, 1152x1152.

Subject: a mutual-aid courtyard and newcomer market in a wasteland light-science-fiction world. A dense but legible row of market stalls with a 0.15 m curb and a 1.6 by 2.2 metre doorway in a small weathered concrete core building; the spaces between stalls are largely empty resting area. Layered heavy canvas awnings at unequal heights; one single diagonal guy-line runs from the highest awning top down to a ground anchor, the only strong diagonal in the image and longer than half the awning row. Under the awnings: unlettered cargo crates and empty hanging slots only. A slender pole at one end carries one unlettered guild badge board with geometric shapes only, no writing of any kind. A small galvanised rack and a chipped enamel marker stand beside the core doorway. The silhouette reads as stall row, one diagonal guy-line, badge board on a pole.

Colour script 70/20/10: 70% low-saturation slateTeal #4A5D5B, ashConcrete #8B8577 and sootCharcoal #202624; 20% patinaCream #C8BEA6 on awning lit folds and badge board; accents under 10% total, muted rust #8A4A32 only on awning joints and chipped edges, ochre #B89346 only on the core doorway warning corner, sage #68725E under 2% in core wall joints only, one signal cyan #6FD3D6 mark under 1% on the single core slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three separated value bands: highlights 180-200, mid 95-145, deep openings 35-70, never pure black.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of black outline, at least 20% clean resting area, heavy canvas, riveted galvanised sheet, weathered concrete, chipped enamel over oxidised steel, cast resin shell.

Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no neon, no candy colours, no pastel.
```

### 9 负面词（英文，`[INFERRED]`，可直接粘贴）

```text
共用负面词整段（见 §0）+ 本区增量：
neon night market, glowing stall signs, festive bunting, pastel canopy rainbow,
crowd of people, mascot vendor, written price tags, currency symbols,
overloaded small props, second badge pole, toy-cute proportions
```

---

## R07 · 裂谷 — 第三条街断口

**身份卡**
- 区注 / 人口 / kind：`两边都说是自己的，两边都不修路` · badland · 99 `[正身]`
- 据点：裂谷派系（第三条街的人、两边都给钱的中间人、中立电台、修路的）；无主据点亦含 R07 `[正身：MAP]`
- 势力目标 / 冲突 `[INFERRED]`：中立传闻、套利、修路；协议/产能领土争议；没有共同维护 → 升格 `[NEEDS CEO]`
- 哪一方主张合法无正典 → `[NEEDS CEO]`；本页保持中立，不判定归属。
- 系统映射 `[正身]`：传闻与真相（目击/转述/档案三版）/ 建造与损耗 / 势力与秩序

### 0 一句话定位
`[INFERRED]` 这是**两边都要、两边都不修的那道断口**：一段断在空处的路板、一座只有一边维护的窄桥、一根无字中立电台杆，玩家一眼知道"路是争的由头，桥是唯一还在发生的事"。

**现实映射** `[INFERRED]`：`source` = 第三条街 + 中立电台 + 修路的 `[正身：MAP 组织名]`；`abstraction` = 把"争议与无人维护"压缩成一个断口与一座临时桥；`exaggeration` 只作用在电台横杆与断口面积，不作用于门尺寸。

### 1 叙事矛盾
`[正身]` 传闻三版：目击 / 转述 / 档案；人听到什么取决于谁告诉他。建造与损耗：不修就烂。`[INFERRED]` 矛盾在于：**路的破损正是主张所有权的证据**——两边都说是自己的，所以两边都在等对方修；唯一得利的是拿两边钱的中间人和把三版传闻播出去的中立电台。修路的人在灰区套利。归属判定 → `[NEEDS CEO]`。

### 2 主剪影三件套 `[INFERRED]`
1. **地面接触线**：一段水泥路板在画面中断开，0.15 m 路缘切进空处；断口下方是 `sootCharcoal` 暗青负空间（不是纯黑）；近侧留有 1.6×2.2 m 通行尺度的标记门框。
2. **中段功能槽**：一座窄钢 plank 桥跨越断口，**带轻微上仰角度**——全件唯一强斜线，长度超过路板宽度的一半；桥面只有一个无字标记桩，无文字、无灯。
3. **顶部记忆钩**：一根细电台杆，顶上一根**无字横杆**（几何分区，3–5 档明度），占不透明像素 3–12%；不发光、不做信号灯。

### 3 价值结构 `[INFERRED；70/20/10 正身]`
- **70% 主族**：`ashConcrete #8B8577` 断口路板 + `sootCharcoal #202624` 断口暗部与缆线 + `slateTeal #4A5D5B` 桥体与电台杆。
- **20% 次级**：`patinaCream #C8BEA6` 桥面受光边、中间人帆布棚。
- **≤10% 点缀**：`rustAccent #8A4A32` 只在桥锚与掉漆边；`ochreAccent #B89346` 只在断口警示角；`signalAccent #6FD3D6` ≤1% 只在桥锚安装槽（EMISSIVE）；`sageWeeds #68725E` ≤2% 只在路板缝。
- **明度三档**：亮 180–200（桥面边）/ 中 95–145（路板、杆）/ 暗 35–70（断口下方）。
- **第一落点**：窄桥远端落点，不是电台杆；断口暗部是第二落点。

### 4 材质族 `[INFERRED；共 5 族]`
风化混凝土（路板）· 铆接镀锌板（窄桥）· 掉漆搪瓷/氧化钢（标记桩、电台杆）· 厚帆布篷（中间人棚）· 铸树脂机器人壳（无字标记片）· 阴影语言。硬边分区；断口负空间用 `sootCharcoal`，不得用纯黑贴片。

### 5 可参与接口 `[INFERRED]`
- `install` 槽 `bridge-anchor-a`：桥锚 0.125 m 栅格，净空 0.25 m；被占即禁用"修路"能力并给原因。
- `eventHooks[]`：`help`（修桥）、`breach`（套利 / 两边收款）、`teach`（把三版传闻讲给后来人）。
- **三处留痕**：事件流 + 目击者记忆（三版分歧）+ 裂谷区数值（通行状态）。
- **生长态**：断口 / 临时桥 / 被认领（三态 `originPx`、门尺寸不变，桥为 0.25 m 结构附属）。
- `clearance` 声明桥面净空；被占即禁用通行并给原因。

### 6 天气 / 时段 / 季节响应 `[INFERRED；只改 beauty/光照]`

| 情形 | 光与雾 | 贴片后果 |
|---|---|---|
| 昼（晴） | 中性主光 | 断口与窄桥对比最强，桥面边可指认 |
| 黄昏 | 低角度暖光落在路板；薄雾 | 断口暗部更暗，暖光不进入负空间 |
| 夜 | 冷环境光；**只有**电台杆顶无字标记不发亮的哑光面可见 | 禁霓虹电台、禁信号灯、禁窗光 |
| 雨 | 桥面湿滑（roughness）；低雾加厚 | 水光不进 albedo；断口仍保持暗档 |
| 浓雾 | 对比降低 | 对岸先消失，"归属"变成纯口述；本岸桥锚仍读得出 |
| 春夏 | 中性偏暖；路板缝长草笔触 | `sageWeeds` 只在近侧缝内，不新增材质键 |
| 秋冬 | 主光偏暖；薄雪只落路板上表面 | 桥面保持可辨，雪不覆盖桥锚槽位 |

### 7 256px 缩略必读 `[INFERRED]`
三件：**断路板 — 上仰窄桥 — 无字电台横杆**。第一眼落在桥的远端落点；若读成"普通小桥"或电台杆出现字/灯，判负；灰度下断口暗部仍可指认。

### 8 Seedream Pro 正向 prompt（英文，`[INFERRED]`，可直接粘贴）

```text
One self-contained environment key-art vignette on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96). Square 1:1, 1152x1152.

Subject: a broken road edge at a contested border chasm, wasteland light-science-fiction world. A weathered concrete road slab ends abruptly with a 0.15 m curb cut into open air; the void below reads as deep charcoal-teal, never pure black. A small 1.6 by 2.2 metre unlettered marker gate stands on the near side. A narrow steel plank bridge crosses the gap at a slight upward angle, the only strong diagonal in the image and longer than half the road slab width; its deck carries one unlettered marker post, no writing, no lamp. A slender radio mast beside the slab carries one unlettered crossbar with geometric divisions only, no writing of any kind, not glowing. A heavy canvas shelter for a middleman stands at one side of the slab. The silhouette reads as broken slab, narrow angled bridge, radio crossbar.

Colour script 70/20/10: 70% low-saturation ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on bridge deck lit edge and canvas shelter; accents under 10% total, muted rust #8A4A32 only on bridge anchors and chipped edges, ochre #B89346 only on the broken-edge warning corner, sage #68725E under 2% in near-side slab joints only, one signal cyan #6FD3D6 mark under 1% on the single bridge anchor slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three separated value bands: highlights 180-200, mid 95-145, deep openings 35-70, never pure black.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of black outline, at least 20% clean resting area, weathered concrete, riveted galvanised sheet, chipped enamel over oxidised steel, heavy canvas, cast resin shell.

Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow, no signal lamp. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no neon, no candy colours, no pastel.
```

### 9 负面词（英文，`[INFERRED]`，可直接粘贴）

```text
共用负面词整段（见 §0）+ 本区增量：
glowing radio antenna, red signal light, lit billboard, national flag, faction insignia with lettering,
grand suspension bridge, symmetrical twin bridges, canyon landscape, mountain background,
second crossbar, person on the bridge, written warning sign
```

---

## R08 · 封锁区 — 自造厂封存台

**身份卡**
- 区注 / 人口 / kind：`什么都自己攒，最近攒出了一样别人没有的东西` · badland · 117 `[正身]`
- 据点：封锁区（自造厂、黑市、流亡政府、藏东西的） `[正身：MAP]`
- 势力目标 / 冲突 `[INFERRED]`：自造、黑市、独有技术/物件；与法规方敌对；与边境走私 → 升格 `[NEEDS CEO]`
- **"别人没有的东西"具体是什么，无正典 → `[NEEDS CEO]`**。本页只做**封存容器与承托架**，不指定内容、不命名、不写字、不发光。
- 系统映射 `[正身]`：建造与损耗 / 传闻与真相 / 产能与交换

### 0 一句话定位
`[INFERRED]` 这是**什么都自己攒的地方刚攒出一件没有第二件可比的东西**：压实废料坪、拼件自造门架、被封住的无字容器，玩家一眼知道"他们造出来了，而且藏起来了"。

**现实映射** `[INFERRED]`：`source` = 自造厂 + 藏东西的 + 黑市 `[正身：MAP 组织名]`；`abstraction` = 把"独有"压缩成一个被封住、不可读的体块；`exaggeration` 只作用在容器尺寸与顶部补片面积，不作用于门尺寸。

### 1 叙事矛盾
`[正身]` 建造与损耗：不修就烂；价格由势力定，先做损耗与灭失再做价格。`[INFERRED]` 矛盾在于：**长期封闭自攒反而攒出了外部没有的东西**——封闭本来是劣势，现在成了唯一的议价权；法规方敌视它，边境与它走私。越想藏，越要靠传闻维持价值。独有物内容 → `[NEEDS CEO]`，本页不猜。

### 2 主剪影三件套 `[INFERRED]`
1. **地面接触线**：压实废料坪，0.25 m 栅格堆叠痕迹，0.15 m 路缘；自造厂 1.6×2.2 m 开口；坪面留白 ≥20%，不堆满小零件。
2. **中段功能槽**：一座由**不匹配旧件拼成的自造门架**，一条斜撑插入承托架——全件唯一强斜线，长度超过容器宽度的一半；承托架即安装/取放工位。
3. **顶部记忆钩**：一只**超尺寸的封住容器**（无字，只有钝角封边与一块无字珐琅补片），占不透明像素 3–12%，只在上半部；容器不发光、不露内容。

### 3 价值结构 `[INFERRED；70/20/10 正身]`
- **70% 主族**：`slateTeal #4A5D5B` 氧化钢与容器壳 + `ashConcrete #8B8577` 废料坪 + `sootCharcoal #202624` 门架内暗部。
- **20% 次级**：`patinaCream #C8BEA6` 容器补片受光边、棚内帆布。
- **≤10% 点缀**：`rustAccent #8A4A32` 只在拼件接口与掉漆边；`ochreAccent #B89346` 只在承托架警示角；`signalAccent #6FD3D6` ≤1% 只在承托架安装槽（EMISSIVE）；`sageWeeds #68725E` ≤2% 只在外沿缝。
- **明度三档**：亮 180–200（补片边）/ 中 95–145（壳、坪、架）/ 暗 35–70（门架内、容器封边凹槽）。
- **第一落点**：容器承托架，不是容器本体；"封住"由封边读，不由文字读。

### 4 材质族 `[INFERRED；共 6 族]`
掉漆搪瓷/氧化钢（主：容器与拼件）· 铆接镀锌板（门架、承托架）· 风化混凝土（废料坪）· 厚帆布篷（遮蔽棚）· 铸树脂机器人壳（珐琅补片底座）· 阴影语言。硬边分区；拼件之间不做渐变。

### 5 可参与接口 `[INFERRED]`
- `install` 槽 `cradle-a`：承托架 0.125 m 栅格，净空 0.25 m；被占即禁用"取放"能力并给原因。
- `eventHooks[]`：`help`（帮自造）、`breach`（走私 / 被查）、`teach`（教拼件工艺）。
- **三处留痕**：事件流 + 藏东西者记忆 + 封锁区区数值（独有物状态）。
- **生长态**：攒 / 封存 / 被查（三态 `originPx`、门尺寸不变，封边与补片为 0.125–0.25 m 附属）。
- `clearance` 声明承托架取放净空；被占即禁用能力并给原因。

### 6 天气 / 时段 / 季节响应 `[INFERRED；只改 beauty/光照]`

| 情形 | 光与雾 | 贴片后果 |
|---|---|---|
| 昼（晴） | 中性主光 | 拼件门架与封住容器同时可读 |
| 黄昏 | 低角度暖光落在容器补片；薄雾 | 补片转暖，封边凹槽仍保持暗档 |
| 夜 | 冷环境光；**只有**承托架槽 ≤1% 冷青 | 容器不发光；禁黑市霓虹、禁窗光 |
| 雨 | 废料坪与壳体湿（roughness）；棚内保持干 | 水光不进 albedo；拼件硬边不糊 |
| 浓雾 | 对比降低 | 场院向内收拢，承托架仍读得出 |
| 春夏 | 中性偏暖；外沿缝长草笔触 | `sageWeeds` 只在坪外沿缝，不新增材质键 |
| 秋冬 | 主光偏暖；薄雪只落容器顶与上表面 | 封边凹槽不积雪；补片保明度档 |

### 7 256px 缩略必读 `[INFERRED]`
三件：**压实废料坪 — 拼件门架斜撑 — 封住的无字容器**。第一眼落在承托架；若看见任何内容物、字、灯，判负；灰度三层仍分开。

### 8 Seedream Pro 正向 prompt（英文，`[INFERRED]`，可直接粘贴）

```text
One self-contained environment key-art vignette on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96). Square 1:1, 1152x1152.

Subject: a self-built workshop sealing platform in a wasteland light-science-fiction world. A compacted scrap concrete yard with visible 0.25 m stacking marks, a 0.15 m curb and a 1.6 by 2.2 metre workshop opening; most of the yard is empty resting space. A self-made gantry assembled from mismatched old parts carries one single diagonal brace into a low cradle; this is the only strong diagonal in the image and is longer than half the container width. On the cradle sits one oversized sealed container with blunt sealed edges and one unlettered enamel patch, no writing of any kind, no glow, no visible contents. A heavy canvas shelter covers the rear of the yard. The silhouette reads as scrap yard, mismatched diagonal gantry, oversized sealed container.

Colour script 70/20/10: 70% low-saturation slateTeal #4A5D5B, ashConcrete #8B8577 and sootCharcoal #202624; 20% patinaCream #C8BEA6 on the enamel patch lit edge and canvas shelter; accents under 10% total, muted rust #8A4A32 only on part joints and chipped edges, ochre #B89346 only on cradle warning corners, sage #68725E under 2% in outer yard joints only, one signal cyan #6FD3D6 mark under 1% on the single cradle slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three separated value bands: highlights 180-200, mid 95-145, deep openings 35-70, never pure black. No gradient between mismatched parts.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of black outline, at least 20% clean resting area, chipped enamel over oxidised steel, riveted galvanised sheet, weathered concrete, heavy canvas, cast resin shell.

Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no neon, no candy colours, no pastel, no visible contents inside the container.
```

### 9 负面词（英文，`[INFERRED]`，可直接粘贴）

```text
共用负面词整段（见 §0）+ 本区增量：
open container, revealed artefact, glowing artifact, glowing crate, hologram projection,
black-market neon sign, written label on crate, serial number, warning stencil,
scrap pile covering the whole yard, dense small parts, second container, underground bunker
```

---

## R09 · 边境 — 三闸关口

**身份卡**
- 区注 / 人口 / kind：`排队的人越来越长，管事的只有三个人` · badland · 148 `[正身]`
- 据点：边境帮派（管活的、管死的、管记忆的、走私线、互助会）；无主据点亦含 R09 `[正身：MAP]`
- 势力目标 / 冲突 `[INFERRED]`：生死与记忆的三重管束；只有三人管事；与封锁区勾连 → 升格 `[NEEDS CEO]`
- 三名管事者具体身份、关口判定规则无正典 → `[NEEDS CEO]`；本页不画人、不写字。
- 系统映射 `[正身]`：势力与秩序 / 记忆与名声 / 在场（距离=代价）

### 0 一句话定位
`[INFERRED]` 这是**三个人管着活、死、记忆，队伍却越来越长的关口**：一条排队坡道、三座高低不等的闸、一根三片无字标牌杆，玩家一眼知道"过不过由在场的人说了算，而且记忆那一闸最难走"。

**现实映射** `[INFERRED]`：`source` = 管活的 / 管死的 / 管记忆的 + 走私线 `[正身：MAP 组织名]`；`abstraction` = 把"三重管束"压缩成三座相邻闸门与一条长队；`exaggeration` 只作用在闸高差与标牌杆面积，不作用于门尺寸。

### 1 叙事矛盾
`[正身]` 名声 = 记得你的人 × 他们记得的版本；`kept → faded → unrecognized`；站队有生效日期与理由，可被反证推翻。`[INFERRED]` 矛盾在于：**管记忆的那个人决定你被不被记住，可他只有一个人，队伍却每天都在变长**——治理靠在场而非靠规则，走私线正好在队尾做生意。三人身份与判定规则 → `[NEEDS CEO]`。

### 2 主剪影三件套 `[INFERRED]`
1. **地面接触线**：一条长排队坡道，0.15 m 路缘，坡道尽头是三座闸共用的一道 1.6×2.2 m 通行尺度；坡道上只有**无字随身物件**与绳栏，无人。
2. **中段功能槽**：三座相邻的镀锌闸框，**高低不等**，其中"记忆"那一闸**向前倾**——全件唯一强斜线，长度超过闸框宽度的一半；另两闸保持直立。
3. **顶部记忆钩**：一根高杆上挂**三片高低不同的无字标牌**（几何分区，无笔画），占不透明像素 3–12%，只在上半部；不发光。

### 3 价值结构 `[INFERRED；70/20/10 正身]`
- **70% 主族**：`ashConcrete #8B8577` 坡道 + `sootCharcoal #202624` 闸内暗部 + `slateTeal #4A5D5B` 闸框与杆。
- **20% 次级**：`patinaCream #C8BEA6` 标牌受光边、队尾帆布棚。
- **≤10% 点缀**：`rustAccent #8A4A32` 只在闸关节与掉漆边；`ochreAccent #B89346` 只在坡道分道警示角；`signalAccent #6FD3D6` ≤1% 只在"记忆"闸安装槽（EMISSIVE）；`sageWeeds #68725E` ≤2% 只在坡道缝。
- **明度三档**：亮 180–200（标牌边）/ 中 95–145（坡道、闸框）/ 暗 35–70（记忆闸内）。
- **第一落点**：前倾的"记忆"闸，不是高杆标牌；记忆闸暗部是第二落点。

### 4 材质族 `[INFERRED；共 5 族]`
铆接镀锌板（三闸、杆）· 风化混凝土（排队坡道）· 掉漆搪瓷/氧化钢（标牌、绳栏桩）· 厚帆布篷（队尾棚）· 铸树脂机器人壳（无字通行片）· 阴影语言。硬边分区；闸框接缝按 0.125 m 体素边界。

### 5 可参与接口 `[INFERRED]`
- `install` 槽 `gate-memory-a`（另两闸各一辅槽）：0.125 m 栅格，净空 0.25 m；被占即禁用"记忆判定"能力并给原因。
- `eventHooks[]`：`help`（放行 / 补一段记忆）、`breach`（走私 / 绕过判定）、`teach`（教后来人三闸规则）。
- **三处留痕**：事件流 + 过关者记忆（`kept → faded → unrecognized`）+ 边境区数值（队列长度）。
- **生长态**：短队 / 长队 / 空闸（三态 `originPx`、1.6×2.2 m 门不变；队列物件为 0.125 m 附属）。
- `clearance` 声明三闸净空；被占即禁用对应能力并给原因。

### 6 天气 / 时段 / 季节响应 `[INFERRED；只改 beauty/光照]`

| 情形 | 光与雾 | 贴片后果 |
|---|---|---|
| 昼（晴） | 中性主光 | 三闸高差与前倾闸同时可读，队列长度可辨 |
| 黄昏 | 低角度暖光落在标牌；薄雾 | 标牌转暖，记忆闸内仍保持暗档 |
| 夜 | 冷环境光；**只有**记忆闸门口一盏暖白灯 | 另两闸不发亮；禁霓虹口岸、禁窗光 |
| 雨 | 坡道湿滑（roughness）；低雾加厚 | 无字随身物件转暗，水光不进 albedo |
| 浓雾 | 对比降低 | 队尾先消失，三闸仍读得出"三"这个数 |
| 春夏 | 中性偏暖；坡道缝长草笔触 | `sageWeeds` 只在缝内，不新增材质键 |
| 秋冬 | 主光偏暖；薄雪只落闸顶上表面 | 前倾闸仍可辨；`patinaCream` 标牌保明度档 |

### 7 256px 缩略必读 `[INFERRED]`
三件：**排队坡道 — 三座高低闸（记忆闸前倾）— 三片无字标牌杆**。第一眼落在前倾的记忆闸；若数不出"三"或标牌出现字/灯，判负；灰度三层仍分开。

### 8 Seedream Pro 正向 prompt（英文，`[INFERRED]`，可直接粘贴）

```text
One self-contained environment key-art vignette on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X 55, Y 25, Z 0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96). Square 1:1, 1152x1152.

Subject: a three-gate border checkpoint with a long queue in a wasteland light-science-fiction world. A long queued ramp with a 0.15 m curb leading to three adjacent gates sharing one 1.6 by 2.2 metre passage scale; on the ramp there are only unlettered personal objects and rope barriers, no people. The three galvanised gate frames are of unequal height; the third gate leans forward at a diagonal, the only strong diagonal in the image and longer than the width of one gate frame, while the other two stay upright. A tall pole beside the gates carries three unlettered badge tabs at different heights, no writing of any kind. A heavy canvas shelter sits at the tail of the queue. The silhouette reads as queued ramp, three unequal gates with one leaning, three tabs on a pole.

Colour script 70/20/10: 70% low-saturation ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on the tab lit edges and queue-tail canopy; accents under 10% total, muted rust #8A4A32 only on gate joints and chipped edges, ochre #B89346 only on lane division warnings, sage #68725E under 2% in ramp joints only, one signal cyan #6FD3D6 mark under 1% on the single leaning-gate slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three separated value bands: highlights 180-200, mid 95-145, deep openings 35-70, never pure black.

Hand-painted hard-edged selection-like material zones, brush drag 8-24 px main and 3-8 px secondary, 48-64 colour roles with 3-5 value ramps each, dark teal shadow mass instead of black outline, at least 20% clean resting area, riveted galvanised sheet, weathered concrete, chipped enamel over oxidised steel, heavy canvas, cast resin shell.

Albedo / base-colour layer only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow, no window glow. Transparent background with real alpha. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no neon, no candy colours, no pastel.
```

### 9 负面词（英文，`[INFERRED]`，可直接粘贴）

```text
共用负面词整段（见 §0）+ 本区增量：
border control signage, written permit, passport stamp, glowing checkpoint light,
neon customs gate, flag emblem, armed guard figure, queue of people,
symmetrical three gates, second leaning gate, illuminated tab board, prison fence
```

---

## 附录 A 呈图前自检（九页逐一执行，不新增门禁）

1. **机位**：`silicon_camera_check.py` 记录 pitch / yaw / fitError / tol / 图片 sha256，`|pitch−55|≤4`、`|yaw−25|≤4`；digest 与 §0 一致 `[正身]`。
2. **黑剪影**：填黑后三件套逐段可指认；每页 §7 的第一落点不跑偏 `[正身：PROFESSIONAL-ART-STUDY §1.5、§4]`。
3. **256px**：三档缩略下三段剪影、一个记忆钩、可走/不可走仍成立；边缘能量保留 ≥0.7 `[正身]`。
4. **灰度桥**：亮/中/暗三组可数；亮组 10–20%，暗组 15–25%；暗不是纯黑 `[正身：COLOR-DIRECTION-v2 §5]`。
5. **饱和度审计**：s>0.35 像素占比 ≤5%，只落在允许点缀区；青橙粉三色平均铺开即打回 `[正身]`。
6. **伪文字审计**：零文字、零数字、零 logo、零拟字笔画；出现即判负 `[正身]`。
7. **材质与光**：跨材质渐变 ≤1%；非 EMISSIVE 发光像素 = 0；`p95 |L_albedo − L_beauty| / 255 ≤ 0.30` `[正身]`。
8. **叙事四问**：谁在这里、靠什么活、谁维护、哪件事没做完——必须能从表面痕迹指出；指不出即不是本规格要的图 `[正身：WORLD-UNDERSTANDING §9]`。
9. **标签审计**：本页每个非正典裁决都带 `[INFERRED]`；每个正典空缺都带 `[NEEDS CEO]`；缺标即退回补标。

## 附录 B 本件未决（诚实披露）

- `[NEEDS CEO]` 概念图 v2 六色值是否写进 `art-world-v1.json` / `style.json` 锁；未裁决前生产资产仍按旧锁过闸。
- `[NEEDS CEO]` WORLD-UNDERSTANDING §5 的九势力"目标/资源/冲突"整体升格正典与否。
- `[NEEDS CEO]` R08 "别人没有的东西"的内容；R02 "短板"的正式定义；R04 替班人；R03 被找回者；R05 等待判定口径；R06 无主判定口径；R07 归属判定；R09 三名管事者与关口规则。
- 本件不提供未标定的雾密度、光强、镜头焦段等数字；三档时间（30 秒 / 10 分钟 / 30 天）的形态响应只写可读项，不代替世界侧数值 `[正身：玩法 v0.2 §四]`。
- 本件不评估口碑、CCU、成本；与美术硬闸互不替代。
