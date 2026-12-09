# 硅基世界 · 色彩／光照／材质总脚本 v1（CONCEPT）

> 日期：2026-12-06（Asia/Shanghai） · 席位：色彩与灯光总监（概念整合席）
> 性质：**只整合，不立闸**。本件只读并引用 8 份上游件，**不改代码、不改契约、不改 style.json、不改门禁状态**。
> 本件把「AAA 级」拆成可复算的四项：家族内跨件零漂移、三距离逐段可读、通道可回滚、表现门有实测证据。除这四项外不承诺任何口碑指标。
> 数值权威顺序：`silicon-earth/CONTRACTS/art-world-v1.json` > `silicon-earth/world/ugc/style.json` > `DECISIONS.md` D24 > 设计件（`AESTHETIC-DEFINITION-v1.md` / `COLOR-DIRECTION-v2.md` / `P2-DYNAMIC-ENV-SPEC.md` / `P3-MATERIAL-REGION-REDRAW.md` / `Q1-CELSHADED-MATERIAL-BENCH.md` / `WORLD-UNDERSTANDING-v1.md`）。冲突按权威顺序裁决，本件不自造结论。

---

## 0 标签纪律与门禁状态（先读，后读正文）

### 0.1 三种标签

| 标签 | 含义 | 本件用法 |
|---|---|---|
| `[CANON]` | 权威件明示且已生效的事实或阈值：`style.json`、`art-world-v1.json`（经 style.json 转述）、D24、`WORLD-UNDERSTANDING-v1.md` §0–§9 标为正典的项、以及已记录的判负裁决 | 直接引用；不重新证明，也不降格 |
| `[INFERRED]` | 由 ≥1 条 CANON 推导，或把多处 CANON 重新组合成上游件未明文给出的排列 | 可指导概念稿；**不是新正典**，需 A/B 与盲评后才可升格 |
| `[DESIGN INITIAL]` | 上游件明确写「建议初值 / 设计初值 / 候选 / 待标定 / `[未测]` / `NOT_ASSESSED`」的数值或方案 | **不是已过闸**；不得写进契约、不得作为阻断门禁 |

### 0.2 本件不宣称任何通过

| 门 | 来源与当前状态 | 本件口径 |
|---|---|---|
| G0–G4（资产门） | `AESTHETIC-DEFINITION-v1.md` §10、§15；本件未重跑 | 继承，不宣称通过 |
| G-E0 截图矩阵（4 时刻×4 天气×4 季节＝64 张） | P2 §5：**NOT_RUN** | 64 张不存在，不得写「表现通过」 |
| G-E1 阴影方向一致 | P2 §0.1 / §5：**CODE-FIXED / NOT_RUN**（0.866 屏幕常数已移除，角度未标定） | 代码层已清 ≠ 门已过 |
| G-E2 无双阴影 | P2 §5：**NOT_ASSESSED** | 结构性条件可机检，尚未机检 |
| G-E3 色板稳定 | P2 §5：**PARTIAL**（资产门已有，环境切换后稳定性 NOT_ASSESSED） | 不写成 PASS |
| G-E4 性能 | P2 §5：**NOT_ASSESSED**（无 Profiler 实测） | 不写任何帧时间／显存数字 |
| G-E5 时钟确定性 | P2 §5：**NOT_ASSESSED**（无 24h 时钟） | 不写「确定性通过」 |
| 材质区域重绘 A0–A6 / B0–B5 | P3 §3 §6：全部 `[未测]`；A0 `[失败]`（作业 `18282532-24fa-42c3-a20d-40de5fbfbbf9`，`execution_interrupted` @ KSampler，无产物）；B3 `[BLOCKED]` | 失败记录原样保留；不挪用为通过证据 |
| 风格定稿 | `AESTHETIC-DEFINITION-v1.md` §10：定稿在 G3 之后 | 本件不是风格定稿件 |

**放行规则（继承 P2 §5）**：G-E0/G-E1/G-E2/G-E3 全 PASS 且无 S1 遗留才允许进入下一阶段；G-E4 在 Profiler 实测前恒为 NOT_ASSESSED。

---

## 1 数值地基（逐条指向来源）

### 1.1 已生效的锁定值 `[CANON]`

| 组 | 值 | 来源 |
|---|---|---|
| 相机 | orthographic；euler(55,25,0)；orthoSize 13；distanceM 44；digest `sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a` | `style.json.camera` |
| 栅格 | 96 px·m⁻¹；1152 px/块；12 m 画幅；alpha 羽化 ≤2 px | `style.json.raster` |
| 颜色容量 | 色角色 48–64（target 56）；全局像素色 96–256（target 192）；单件 16–96 | `style.json.raster` |
| 结构格 | terrain 0.5 m / structure 0.25 m / detail 0.125 m / heightSnap 0.05 m；朝向仅 0/90/180/270° | `style.json.modular` |
| 单件材质族 | ≤12 族 | `style.json.detailDensity` |
| albedo 不带光 | `p95 |L_albedo − L_beauty| / 255 ≤ 0.30`，不透明像素，`L=0.299R+0.587G+0.114B` | `style.json.gates` |
| 剪影／预算 | `minIoU=0.90`；单件 ≤4,194,304 B（源 PNG） | `style.json.gates` |
| 运行时预算 | `NOT_ASSESSED` | `style.json.gates.runtimeBudget` |
| 色板角色（9） | `rustEnamel #C65A2E`、`oxideTeal #4A7C82`、`signalCyan #6FD3D6`、`dustConcrete #A7A196`、`charcoalOpenings #262A2C`、`animeCream #E8DCC4`、`hazardOchre #D8A93A`、`sageWeeds #7E8B6A`、`skinWarm #E8B89A` | `style.json.paletteRoles` |
| 阴影语言 | 暗青阴影体块（oxideTeal 系），**不是纯黑描边**；base colour 内不得烘投影／接触影 | `style.json.materials`、`style.json.negative`、`style.json.edgeTreatment` |
| 5 材质族（笔触主体） | 掉漆搪瓷／氧化钢；铆接镀锌板；风化混凝土；厚帆布篷；铸树脂机器人壳 | `style.json.materials` 前 5 行 + `AESTHETIC-DEFINITION-v1.md` §5 |

### 1.2 概念稿 v5 替代色板 `[DESIGN INITIAL]`

来源：`COLOR-DIRECTION-v2.md` §3。该文件抬头明确「替代 style.json 中当前高饱和取值，**仅用于概念图 v5**」；下表**未写进 style.json，不构成色板锁**。

| 角色 | 旧值 `[CANON]` | v5 新值 `[DESIGN INITIAL]` | 原表占比 | 用途 |
|---|---|---|---:|---|
| `ashConcrete` 主导 | `dustConcrete #A7A196` | `#8B8577` | 45% | 台基、石阶、主体灰泥 |
| `sootCharcoal` 主导暗部 | `charcoalOpenings #262A2C` | `#202624` | 20% | 洞口、窗槽、深阴影体块 |
| `slateTeal` 次主导 | `oxideTeal #4A7C82` | `#4A5D5B` | 20% | 墙、机械臂、屋瓦阴影 |
| `patinaCream` 次高光 | `animeCream #E8DCC4` | `#C8BEA6` | 10% | 瓦面补丁、受光边、帆布 |
| `rustAccent` 点缀 | `rustEnamel #C65A2E` | `#8A4A32` | 3% | 夹爪、关节、少量掉漆 |
| `ochreAccent` 点缀 | `hazardOchre #D8A93A` | `#B89346` | 2% | 底座警示斜条 |
| `signalAccent` 点缀 | `signalCyan #6FD3D6` | `#6FD3D6` | ≤1% | 仅齿轮徽与 3 个挂槽提示 |
| `sageWeeds` | `#7E8B6A` | `#68725E` | ≤2% | 接缝草，不铺满 |

**冲突登记（本件不裁决）**：`AESTHETIC-DEFINITION-v1.md` §4 标 `charcoalOpenings`「洞口、凹槽；**不得当阴影色**」`[建议初值]`，而 v5 把 `sootCharcoal` 用作「主导暗部」`[DESIGN INITIAL]`。二者按权威层级分别生效：v5 仅概念图；生产资产仍按 style.json 角色与 `p95 ≤0.30` 判。原表占比未给出与 70/20/10 归类之间的换算，本件不擅自归一。

---

## 2 70/20/10 色脚本

### 2.1 总律 `[DESIGN INITIAL]`（`COLOR-DIRECTION-v2.md` §3，来源 Gamine  palette hierarchy 与 Wayline 有限色板原则）

- **70%** 低饱和灰／炭／板岩色主导；**20%** 次级结构色；**≤10%** 点缀色。
- 高饱和像素**只允许**落在：夹爪接触点、齿轮徽、挂槽提示、底座警示斜条；其余区域饱和度 `s ≤ 0.22`。
- 明度三档必须分开：亮（瓦面补丁／帆布）≈180–200；中（墙／臂／台基）≈95–145；暗（洞口）≈35–70；**暗部不是纯黑**。
- 灰度图黑剪影测试仍成立；灰度下三档明度仍分层。

### 2.2 九角色面积带 `[DESIGN INITIAL]`（`AESTHETIC-DEFINITION-v1.md` §4，原表标 `[建议初值]`）

| 角色 | 面积带（占不透明像素） | 附加纪律 |
|---|---:|---|
| `rustEnamel` | 15–40% | 主体结构漆面、掉漆边 |
| `oxideTeal` | 10–30% | 氧化金属、**暗部阴影体块** |
| `signalCyan` | ≤5% | 仅 EMISSIVE 区；非 EMISSIVE 区 = 0 |
| `dustConcrete` | 20–45% | 中性基底 |
| `charcoalOpenings` | ≤10% | 洞口凹槽；**不得当阴影色** |
| `animeCream` | 5–20% | 受光面、手绘高光形状 |
| `hazardOchre` | ≤5% | 危险／警示 |
| `sageWeeds` | ≤10% | 自然侵入、生长态 |
| `skinWarm` | ≤3% | 人物尺度接触件；建筑本体仅接触处 |

**层级**：每角色 3–5 档明度 `[CANON: style.json.edgeTreatment]`；`BRUSH_LEVELS=[0.84,0.95,1.06,1.17]` `[CANON: Q1 §2 本地实测 / palette.mjs]`。面积带偏离先记录，累计 5 件同方向才触发配方复审 `[DESIGN INITIAL: AESTHETIC §4]`。

**判负来源 `[CANON: 已记录裁决]`**：`COLOR-DIRECTION-v2.md` 对 v4 概念图六面独立批判，结论「按指令改，不通过」；根因为三组高饱和互补色平均铺开、缺 70% 低饱和主导色与 10% 精准点缀。本件继承该判负，不把它改写成通过。

---

## 3 九区 / 四阵营色彩变体

### 3.1 来源边界

- `[CANON]` 九区名称、人口、kind、区注来自 `WORLD-UNDERSTANDING-v1.md` §4（权威 `modules/m-w1-regions/data/regions.json`，合计 12661）；四阵营与九势力映射来自 §5（`assign_powers.py` 的 `MAP`/`CAMP`）。
- `[INFERRED]` **八份上游件均未定义「每区专属 hex」**。下表是「正典区注 → CANON 色角色 → 70/20/10 归类」的组合推导，不是新正典。
- `[DESIGN INITIAL]` 势力目标／冲突在 `WORLD-UNDERSTANDING-v1.md` §5 标为反推、§10 标「待裁决」，**不作为配色理由**；配色只依据区注职能与阵营归属。

### 3.2 九区变体表 `[INFERRED]`

| 区 | 名 / 人口 / kind `[CANON]` | 职能语义（区注）`[CANON]` | 70% 主导 | 20% 次级 | ≤10% 点缀 | 禁止 |
|---|---|---|---|---|---|---|
| R01 | 协议洲 / 1533 / home | 标准、芯片、开源、卫星城；理性规格化 | `dustConcrete`／v5 `ashConcrete` | `oxideTeal`／v5 `slateTeal` | `signalCyan` ≤1%，仅 EMISSIVE 徽 | 第二点缀族；非 EMISSIVE 发光 |
| R02 | 产能洲 / 3360 / home | 工厂城、供应商、运输、工会；密度最高 | `dustConcrete`＋`oxideTeal` | `rustEnamel` 漆带 | `hazardOchre` ≤2% 警示斜条 | 满墙橙黄条纹 |
| R03 | 法规洲 / 1216 / home | 审查院、清账队、NGO；缺人、找回、记忆修补 | `charcoalOpenings` 洞口体块（**非阴影色**）／v5 `sootCharcoal` | `animeCream`／v5 `patinaCream` 补丁 | `signalCyan` ≤1% 记忆槽提示 | 把洞口色当通用阴影 |
| R04 | 能量洲 / 622 / home | 老／新电站、管道、维修队；缺替班人 | `dustConcrete`／v5 `ashConcrete` | `oxideTeal` 管道 | `hazardOchre` 能源警示 | 霓虹式发光管 |
| R05 | 资本洲 / 2480 / home | 评级、基金、结算所；空置与期待 | `animeCream`／v5 `patinaCream` 亮组 | `oxideTeal`／v5 `slateTeal` | `signalCyan` ≤1% 结算徽 | 高饱和rust 大面积 |
| R06 | 新洲 / 3086 / home | 自立者、互助会、小生意；最热闹也最无根 | `dustConcrete`／v5 `ashConcrete` | `slateTeal`＋`sageWeeds` | `rustEnamel`／`hazardOchre` 各小面积 | 失去 70% 主调 |
| R07 | 裂谷 / 99 / badland | 第三条街、中间人、中立电台、修路的 | v5 `sootCharcoal`＋`dustConcrete` | `oxideTeal`／v5 `slateTeal` | `signalCyan` ≤1% 中立电台 EMISSIVE | 任一阵营色主导 |
| R08 | 封锁区 / 117 / badland | 自造厂、黑市、流亡政府、藏东西的 | `oxideTeal`＋`rustEnamel` 废料 | v5 `sootCharcoal` | `hazardOchre` 自造标记 | 赛博霓虹 |
| R09 | 边境 / 148 / badland | 管活／死／记忆的三人治理、走私线 | `dustConcrete`／v5 `ashConcrete` | `charcoalOpenings`／v5 `sootCharcoal` | `hazardOchre` 队列标记＋`signalCyan` ≤1% 记忆闸提示 | 二点缀族同时超 5% |

分区纪律 `[CANON]`：任何区变体仍须过同一套门——相机 digest 一致、albedo 不带光 `p95 ≤0.30`、IoU ≥0.90、alpha 羽化 ≤2 px、单件 ≤4,194,304 B、48–64 色角色、非 EMISSIVE 发光 = 0。

### 3.3 四阵营变体 `[INFERRED]`

| 阵营 | 成员 `[CANON]` | 色彩倾向（只重组 CANON 角色） | 点缀纪律 |
|---|---|---|---|
| 核心 | 协议方／产能方／能量方（R01／R02·R06／R04） | 规格化灰主导＋低饱和 `oxideTeal`／`slateTeal` 次级 | 每区只用一个 `signalCyan` **或** `hazardOchre` `[CANON: AESTHETIC §12.2]` |
| 依附 | 法规方／资本方（R03／R05·R01·R02·R06） | 炭／灰主导＋`patinaCream` 受光补丁 | `signalCyan` 仅用于追讨／结算提示，≤1% |
| 底层 | 无主（R06／R07／R09） | `ashConcrete`／`dustConcrete` 主导＋`sageWeeds` 修补痕迹 | `rustEnamel` 小面积，不超点缀预算 |
| 烂地 | 裂谷／封锁／边境（R07／R08／R09） | `sootCharcoal`＋`oxideTeal`＋废料 `rustEnamel` | 无统一阵营色；每区仍只留一个点缀族 |

`WORLD-UNDERSTANDING-v1.md` §9 `[CANON]`：势力冲突占一成，主调是生活、维护、传闻、慢慢烂掉与慢慢修好；因此烂地变体**不做赛博霓虹战场**，核心／依附也不得靠发光密度表达权力。

---

## 4 五材质族笔触规则

### 4.1 逐族规则

家族定义 `[CANON: style.json.materials]`；表面规则 `[CANON: AESTHETIC-DEFINITION-v1.md §5 表]`；具体数值若原表标 `[M*]` 则在此标 `[DESIGN INITIAL]`。

| 材质族 | 方向绑定 `[CANON §6.1]` | 宽度带 `[DESIGN INITIAL: §6.2 主 8–24 px / 次 3–8 px，96 px·m⁻¹ → 0.08–0.25 m / 0.03–0.08 m]` | 明度档 `[CANON: 3–5/角色]` | 必做 | 禁止 |
|---|---|---|---|---|---|
| 掉漆搪瓷／氧化钢 | 横向拖拽 | 主笔 8–24 px；掉漆带 0.03–0.08 m `[CANON §5]` | 3–5 | 底色 `rustEnamel`，露底 `oxideTeal`；同一磨损逻辑贯穿边缘与接缝 | 全图统一 gloss、空气刷过渡 |
| 铆接镀锌板 | 横向拖拽（金属族同向） | 主 8–24；铆钉按 0.125 m 栅格暗示 `[CANON §5]` | 3–5 | 亚光卡通 PBR；镜面只在 `animeCream` 笔触带 | 照片级反射、彩色反光 |
| 风化混凝土 | 短促点擦 | 次笔 3–8 px | 3–5 | 接缝积尘、裂缝、缝内 `sageWeeds` | 真实微细节、噪点颗粒 |
| 厚帆布篷 | 沿折缝长线 impasto | 主笔 8–24 px | 折面 3–5 | 折缝沿受力方向 | 布料物理褶皱照片 |
| 铸树脂机器人壳 | 沿接缝短线 | 次笔 3–8 px；接缝按 0.125 m 体素边界 `[CANON §5]` | 3–5 | 接缝用 `oxideTeal`；无第二条高光带 | 金属拉丝、镀铬 |

### 4.2 跨族通用纪律

- 单件 ≤12 族 `[CANON]`；引擎 ID 图 `material = matId × 9` 不动 `[CANON]`。
- AI 条件使用独立伪彩语义图：族间色相间距 ≥30°、明度统一、最近邻缩放，禁止双线性 `[DESIGN INITIAL: AESTHETIC §5 / P3 §2.3；30° 在 P3 §6.2 标[未测]]`。
- 逐族二值区域 mask 内缩 2 px 为安全区；边界区只许改色不许改形；跨材质渐变像素 ≤1%、分区一致率 ≥0.95 `[DESIGN INITIAL: AESTHETIC §5 / P3 §5]`。
- 任意两材质灰度差 <16 或出现跨材质渐变时，必须启用伪彩语义图 `[CANON: AESTHETIC §5 判别规则]`。
- 笔触簇：每族 1–3 簇、全件 ≤8 簇、≥20% 可面积留白；<2 px 高频噪点不计入笔触并在 50% 缩略视为丢失 `[DESIGN INITIAL: AESTHETIC §6.2–6.3]`。
- 每资产恰好 1 个可读记忆钩，面积 3–12% 不透明像素、位于上半部；50% 缩略边缘能量保留 ≥0.7 `[DESIGN INITIAL: AESTHETIC §6.4–6.5]`。
- 一次只改一个变量：只改笔触方向／只改明度档／只改磨损形态择一，禁止「整体再润一遍」`[CANON: AESTHETIC §6.6]`。

### 4.3 阴影语言（跨族）`[CANON: style.json.materials/negative + AESTHETIC §7]`

暗部用 `oxideTeal` 系暗青体块，不用 `#000000`；1 px 暗线只在明度分离失败处加，且仅存在于 beauty 预览；albedo 内不得有 AO、接触影、窗光或面明暗；高光是画进贴图的形状、按材质遮罩定位，只落在 `animeCream` 或 EMISSIVE `signalCyan` 区、面积 ≤8% 不透明像素 `[DESIGN INITIAL: AESTHETIC §7]`。

---

## 5 24h 关键帧色温与动态阴影

### 5.1 时钟与插值 `[DESIGN INITIAL: P2 §1.1–§1.2]`

- 唯一表现时钟 `hourLocal ∈ [0,24)`，Asia/Shanghai 墙钟；testRig 覆盖值必须写进截图 sidecar。
- 世界日只读 `modules/m-w2-clock/data/time.json` 的 `day`；**环境时钟不得写入** `time.json/events.jsonl/state.json/memory.json`（D2/D22/D25）；禁止把 day573 硬映射成钟点。
- 插值：相邻关键帧线性；角度先转单位向量再 slerp（避免 359°→0° 翻转）；CCT 经固定函数 `F(cctK) → 线性 RGB`，禁止逐帧手调 RGB。
- 月亮与太阳互斥可见：`moon.azimuth=(sun.azimuth+180) mod 360`、`moon.elevation=−sun.elevation`；月相 NOT_IN_SCOPE。
- 全场景**只有一个 Global Light2D**；日月是写入同一盏灯的两组关键帧，禁止叠两盏 Global。

### 5.2 季节日照 profile `[DESIGN INITIAL: P2 §1.3，待截图标定，非性能数字]`

| season | sunrise | sunset | maxEl |
|---|---:|---:|---:|
| spring | 6 | 18 | 70 |
| summer | 5 | 19 | 80 |
| autumn | 6 | 18 | 60 |
| winter | 7 | 17 | 45 |

几何：`sunAz=(hour×15°) mod 360`；`sunEl=seasonMaxEl×sin(π(hour−sunrise)/(sunset−sunrise))`（段内），段外取同式负值延长。

### 5.3 24h 关键帧色温表 `[DESIGN INITIAL: P2 §1.4，以 spring profile 为基准；6/18/0h 锚定 E10 场景预设，12h 与过渡帧待标定]`

| hour | 天体 | az/el (°) | cctK | gain | 锚点来源（P2 原表） |
|---:|---|---|---:|---:|---|
| 0 | moon | 0 / 70 | 7000 | 0.18 | E10 `night`：globalIntensity 0.35、lamp 3、sign 2.2、emissive 3.2 |
| 5 | moon→sun 过渡 | 75 / −5 → 255 / +5 | 4200 | 0.20 | 待标定 |
| 6 | sun | 90 / 0 | 3500 | 0.45 | E10 `dawn`：sunColor 1/0.95/0.82、global 0.9 |
| 7 | sun | 105 / 18 | 4300 | 0.70 | 待标定 |
| 12 | sun | 180 / 70 | 5600 | 1.00 | 新关键帧，待标定 |
| 17 | sun | 255 / 18 | 4000 | 0.60 | 待标定 |
| 18 | sun | 270 / 0 | 2800 | 0.45 | E10 `dusk`：sunColor 1.6/0.72/0.32、global 0.75 |
| 19 | moon | 285 / −5 → 105 / +5 | 7000 | 0.18 | 待标定 |
| 24 | moon | 0 / 70 | 7000 | 0.18 | 同 0h，闭环 |

天气／季节只通过 `shadow.alphaGain`、`emissiveGain`、`ambient`、post 的**乘子**作用，**不改写天体几何** `[DESIGN INITIAL: P2 §1.4]`。灯数硬帽沿用 E1：每物体 ≤9 灯、WebGL 每相机按 16 保守；本轮不新增点光灯。

### 5.4 动态阴影单一生产者 `[DESIGN INITIAL: P2 §2；代码状态见 §0.2]`

| 光源 | 唯一生产者 | 禁止项 |
|---|---|---|
| 太阳／月亮 | `Flux/ShadowProjector` 贴地斜切投影 | 禁止 Global Light2D + ShadowCaster2D（Global 无 Shadows 属性） |
| 夜间路灯／招牌 | Local Light2D（Point/Spot/Freeform）+ ShadowCaster2D | 必须显式开 Shadows；轮廓取 D21 `solid` 数据盒，**禁止用 sprite alpha 自动生成**；Casting Option=`Cast Shadow`（关 Self Shadow） |

- 世界空间剪切：`shearWorld = −sunXZ · h / max(sin(el), 0.05)`，`sunXZ=(sin az, cos az)·cos el`；屏幕常数 `z × cos(60°)=0.866` 必须移除，改为世界 XZ 算完经 sprite 逆变换回对象空间 `[CANON: P2 §0.1 修复记录]`。
- `_ShadowLength = clamp(lengthGain · h/tan(el), 0, 1)`，低太阳角显式夹断并记录夹断帧；现材质 0.2，E10 dawn 0.25 / dusk 0.32 / night 0.2 `[DESIGN INITIAL]`。
- `_ShadowColor.a = preset.shadowAlpha × weather.alphaGain × seasonGain`，再乘 mask A 与 fade；E10 alpha 0.45/0.6/0.2 `[DESIGN INITIAL]`。影子主色仍是 `oxideTeal` 系暗青，不是纯黑 `[CANON]`。
- 同一 renderer 不得挂两个 projector；夜间保留月亮低 alpha 投影但不得给 Global 开阴影；both 图影子不得等于 projector-only 与 caster-only 线性相加 `[DESIGN INITIAL: P2 §2.3]`。
- **全场景烘焙 GI 明令禁止**；AO 只走独立 `_AOMap` 通道；不把阴影／AO 烘进 albedo `[CANON: P2 §2.1 + style.json.gates]`。
- 前后遮挡需按 `.depth.png` 只暗化「比投影体更远」的像素；P2 §6.2 标为当前缺件，G-E2 前必须完成。

---

## 6 晴雨雾雪 × 四季响应

### 6.1 天气四态 `[DESIGN INITIAL: P2 §3.1–§3.2；alphaGain 除 clear 外均为初值]`

| weather | `alphaGain` | 材质／通道响应 | 表现层 | 禁止 |
|---|---:|---|---|---|
| clear | 1.0 | 无覆盖；仅日月与 emissive 按 §5 | 无粒子 | — |
| rain | 0.45 | `.material.png` 标识的地面／屋顶变暗并出现受控高光（卡通 PBR、镜面克制）；积水范围由 material 通道限定 | 屏幕空间雨粒子 | **湿区不得改 albedo** |
| fog | 0.55 | `.depth.png` 驱动远处淡出；密度必须在定版机位标定，E1 的 0.0015/0.0006 禁照抄 | 晨雾／雨雾共用一套，仅浓度不同 | 标定前密度写 `NOT_ASSESSED` |
| snow | 0.65 | 法线图朝上面（`n.y` 超阈值）盖白，随季节进度加厚；地面换雪地贴图，水面换结冰材质 | 雪粒子落在朝上像素，与积雪衔接 | 逐帧几何增长、改 albedo |

状态机为显式赋值 + 固定时长交叉淡入；禁止随机逐帧抖动。天气／季节只改渲染参数与可见层，**不改 albedo 文件、不改世界数据**。

### 6.2 四季 `[DESIGN INITIAL: P2 §3.3]`

| season | 植被 | 地表 | 光／色 |
|---|---|---|---|
| spring | 落叶树花形态；常青树单独标记不换 | 嫩绿调（shader 乘子，非改 albedo） | 用 §5.2 profile |
| summer | 夏绿形态 | 深绿调 | 同上 |
| autumn | 秋黄形态＋落叶贴花层 | 枯黄调 | 同上 |
| winter | 枯枝形态 | 雪面＋结冰水面；朝上面积雪由法线驱动 | 同上；`emissiveGain` 夜间可上调（初值） |

3–4 形态是**换图／换 Prefab**，不是给同一张 albedo 上色；换图后仍须过 IoU／alpha／色板门。**基色 albedo 的 SHA256 在四季四天气下必须不变** `[DESIGN INITIAL: P2 §5 G-E3 要求，当前 PARTIAL，不是已验证事实]`。

### 6.3 交叉矩阵现状 `[CANON]`

4 时刻（0/6/12/18）×4 天气×4 季节＝64 张截图矩阵为 G-E0，**NOT_RUN**；sidecar 必须记录 hour/season/weather/cameraDigest/资产 digest/测试台版本，且截图在定版机位拍摄。本件不提供任何截图或实测值。

---

## 7 albedo 不带光 / 通道纪律

### 7.1 判据 `[CANON: style.json.gates + Q1 §2 本地实测]`

- `p95 |L_albedo − L_beauty| / 255 ≤ 0.30`，不透明像素，`L=0.299R+0.587G+0.114B`。
- `albedo = brushColor × jit`，无 AO／面明暗／时刻光；`beauty = albedo × FACE_SHADE × AO_SHADE × jit + 接触阴影 + 1px 暗描边(×0.5) + 1px 亮边(×1.14)`，**beauty 仅人眼预览，禁止作为 AI 输入条件**。
- 面明暗仅 4 轴法线：top `(128,255,128)`、front `(128,128,0)`、left `(0,128,128)`、right `(255,128,128)`；多一类即几何漂移。
- AO 仅 4 档 `[1.0, 0.78, 0.60, 0.46]`，只在引擎通道；emissive 仅 EMISSIVE 集合输出颜色，非 EMISSIVE 发光像素 = 0。

### 7.2 AI 只交 albedo `[DESIGN INITIAL: P3 §4 / Q1 §6，非已执行结论]`

| 通道 | 来源 | 处理 |
|---|---|---|
| `albedo` | AI（仅安全内区 `S_f`） | 与草模合成；边界区／外来区保留草模 |
| `beauty` | 程序 | 由新 albedo＋原 AO／面明暗／接触阴影／1px 暗线／亮边重算；绝不采用 AI 输出 |
| `normal` | 程序 | 原 4 轴值逐字节覆盖 |
| `depth` | 程序 | 原 8bit 深度覆盖；8bit≈4cm/档另行登记 |
| `mask` | 程序 | 原 alpha 覆盖，保证羽化 ≤2 px、单物体、原点行不变 |
| `material` | 程序 | 原 `matId×9` 覆盖；AI 颜色不得反推 ID |
| `emissive` | 程序 | EMISSIVE 形状锁定；如需跟随颜色，只能由程序在遮罩内从新 albedo 采样重算 |
| `ao` | 程序 | 原 4 档覆盖，防止把引擎要再算的阴影烘进底色 |

硬理由 `[CANON: P3 §4.2]`：8 通道共用 `originPx=[168,1074.74]`（样张实测），AI 输出即便 IoU 0.95 也带来亚像素错位；覆盖是构造性保对齐的唯一手段，同时杜绝双重光照与几何／语义不可逆改写。

---

## 8 材质区域重绘规则

### 8.1 三层图 `[DESIGN INITIAL: P3 §2，本地实测 + 建议初值]`

| 层 | 文件（建议命名） | 作用 | 能否被 AI 改 |
|---|---|---|---|
| A 引擎 ID 图 | `{id}-p55-x96.material.png`（现状不动） | `matId×9`、28 键、打包器／引擎读 | 否 |
| B 伪彩语义图 | `{id}-p55-x96.semseg.png`（新增） | AI 的 segmentation 条件，12 族大色距 | 否（只做条件） |
| C 逐族区域图 | `{id}-p55-x96.region-<family>.png` + `*-safe.png`（新增） | inpaint／区域 prompt 门控，内缩 2 px | 否（门控用） |

- 查表而非阈值：`fam = LUT[round(g/9)]`；`g % 9 != 0` 或族不存在 → 边界类 `#3F3F3F`，不参与 30° 约束。
- 12 族色相固定 `0°,30°,…,330°`，HSV 统一 `S=255,V=255`；**颜色只是标签，不是外观颜色**，不得泄漏进输出 albedo。族→语义映射见 P3 §2.3 表（F00 砖／F01 木／F02 hazard·lamp／F03 暗地面／F04 叶草／F05 石／F06 glass·sign／F07 teal／F08 roof／F09 wall·trim／F10 metal／F11 skin／`—` 边界）。
- 重采样只允许 `nearest-exact`（或 Pillow `NEAREST`）；禁止 bilinear／bicubic／area／lanczos。VAE 潜在空间仍会插值 → 必须叠 Layer C＋程序化回写，不能靠提高分辨率解决。
- 区域定义：`S_f=erode(R_f, 3×3, 2)`（AI 可自由画）；`B_f=R_f\S_f`（只许改色不许改形）；`O_f=全图\R_f`（保留原 albedo，用 `ImageCompositeMasked` 合成）。小于 3×3 的孤立族块全视为 `B_f`。侵蚀不做羽化；成品 alpha 羽化仍 ≤2 px。
- 96 px·m⁻¹ 下 2 px≈0.021 m，小于 0.25 m 结构体素（24 px），属子体素安全边。
- 若 30° 相邻色实跑混淆，降级为 10 族 36° 并把 skin/hazard 并入暖色族；**不得用增加明度／饱和度差补色相** `[DESIGN INITIAL: P3 §2.3]`。

### 8.2 模型路由与失败事实 `[CANON: P3 §3.3 / §6.1 记录]`

- 首选 A 路线：SDXL + ControlNet Union（segment/depth，必要时 canny），A2 是「语义条件是否成立」最小实验；A3 加 depth，A4 加区域，A5 加 canny；一次只换一个变量。
- 次选 B 路线：Qwen-Image-Edit 2511（B4 低清 512×640 + `--lowvram` 先行），A 路线过闸后再试。
- 失败记录原样保留：A0 / F-1 作业 `18282532-24fa-42c3-a20d-40de5fbfbbf9` 为 `status=error`、`execution_interrupted` @ node 9 `KSampler`、无 output，**不计成功**；B3 `[BLOCKED]`（本机缺 4-step Lightning LoRA）；`QwenImageDiffsynthControlnet` 因 model_patches 空而 BLOCKED。

### 8.3 验收候选（全部 `[未测]`，不是通过记录）`[DESIGN INITIAL: P3 §5]`

| 维度 | 口径 | 门槛 |
|---|---|---|
| 剪影 IoU | AI 合成 albedo alpha vs 草模 mask alpha；原点行偏移 0 px；占地变化 ≤1 体素 | ≥0.90 |
| 材质一致率 | `S_f` 内 AI 像素归最近 192 色板色后取族，族号==区域族号占比 | ≥0.95；跨区渐变 ≤1% |
| 自带光影 | `p95(|L_albedo−L_beauty|/255)`；另报相关系数 `r≤0.30` 作交叉判据 | ≤0.30 |
| 50% 缩略记忆钩 | bbox 裁切缩至 50%，边缘能量保留 ≥0.7，3/5 评审可指认 | 保留 ≥0.7 且钩可辨 |
| alpha／预算／发光／色数／描边 | 羽化 ≤2 px；≤4,194,304 B；非 EMISSIVE 发光=0；16–96 色／192；1px 连续无双线 | 同左 |

**Reject Checklist（任一命中即拒收，不进 G3）** `[DESIGN INITIAL: P3 §5.1]`：剪影越界／第二物体／原点偏移；`S_f` 外出现 AI 新笔触；伪彩色泄漏；跨材质渐变或一致率 <0.95；albedo 自带高光／接触影／AO；出现第 5 种法线／深度断层／材质 ID 被改；非 EMISSIVE neon；alpha 羽化 >2 px／描边断开或双线；文字／logo／人物／动物；50% 缩略记忆钩不可辨；CLIP type 或 VAE 混用；**没有 history receipt 却声称某参数组「通过」**。

---

## 9 灰度 / 缩略 / 高饱和审计

> 三审计均为呈图前必查；本件只列口径与候选阈值，**不报告任何实测结果**。

| 审计 | 口径 | 门槛 | 标签 |
|---|---|---|---|
| 灰度桥 | 转灰度后按明度三档分层；亮组（瓦面补丁／帆布）面积 10–20%，暗组（洞口）15–25%；黑剪影下仍可认出「斜吊臂＋破屋脊＋深洞口」 | 三档分层且面积在区间 | `[DESIGN INITIAL: COLOR-DIRECTION-v2 §5 / AESTHETIC §2.3 暗部 12–18%]` |
| 缩略 | 96 px 高与 50% 缩略：三段剪影逐段可认、主色角色、1 个记忆钩；256 px 第一落点仍在维修位（不是齿轮徽或雨棚）；边缘能量保留 ≥0.7 | 第一落点＝维修位；保留 ≥0.7 | `[DESIGN INITIAL: COLOR-DIRECTION-v2 §5 / AESTHETIC §8]` |
| 高饱和 | 统计 `s>0.35` 像素占比；只允许落在夹爪接触点／徽章／挂槽提示／底座斜条；其余 `s≤0.22`；非 EMISSIVE 发光=0 | `s>0.35` 占比 ≤5%；非 EMISSIVE 发光=0 | `[DESIGN INITIAL: COLOR-DIRECTION-v2 §3/§5]` + `[CANON: style.json 发光纪律]` |
| 六面分卡 | 剪影／光／色／材质／接口叙事／现实映射六面独立 0–5 分，不合并；每面写「缺陷一句＋改成什么＋怎么验」 | 候选通过线：三席中 ≥2 席每面 ≥4 且无红线 | `[DESIGN INITIAL: AESTHETIC §14]` |

红线优先级 `[CANON: AESTHETIC §9/§13]`：命中红线即不交付；技术门 PASS 不覆盖美学判负，盲评判负也不由技术门 PASS 抵消。

---

## 10 Seedream Pro 提示词片段

### 10.1 标签与边界

`[INFERRED]` — 八份上游件**没有任何 Seedream Pro 运行记录或参数标定**；以下片段是把 `style.json.prompt` 的 CANON 前缀／后缀与 `COLOR-DIRECTION-v2.md` §4 的 `[DESIGN INITIAL]` v5 核心段组装成的**待验提示词**，不是已验证配方。生成参数（尺寸／seed／步数）不在本件范围内。任何参数组在拿到 history receipt 与实测值前不得声称通过（承 P3 §5.1 最后一条）。

### 10.2 正向片段（组装稿 `[INFERRED]`）

```text
[风格前缀 · CANON, style.json.prompt.stylePrefix]
wasteland light science-fiction game asset, Western AAA Studio-style fixed orthographic top-down view,
brush-painted heavy impasto texture, cartoon PBR, anime-leaning colour palette,
isolated modular world asset

[70/20/10 核心段 · DESIGN INITIAL, COLOR-DIRECTION-v2 §4 原文]
Mature restrained production concept art, museum-grade stylized game environment, NOT candy coloured,
NOT pastel, NOT bright teal-orange toy. Controlled 70/20/10 colour script: 70% desaturated ashConcrete
#8B8577 and sootCharcoal #202624, 20% muted slateTeal #4A5D5B, 10% patinaCream #C8BEA6 highlights,
only 2-3% muted rust #8A4A32 and ochre #B89346 accents, signal cyan #6FD3D6 under 1% on badge and
three slots. Hard-edged selection-like material zones, no cross-material gradient, brush edges visible
only at native resolution. Value hierarchy first: deep readable charcoal garage bay, mid-tone teal
machine wall, narrow cream highlights on patched roof. No uniform saturation, no secondary hue family,
no bright orange awning stripes, no glossy plastic, no cute mascot proportions.

[形状／叙事段 · CANON 重组, PROFESSIONAL-ART-STUDY-v1.md §3]
One dominant asymmetrical silhouette: broken offset roof ridge with two unequal chimneys, one long
diagonal articulated repair arm piercing into a deep dark garage bay, the arm grips a single open-cased
hub. The garage opening is the deepest value mass and the only focal point. Functional clutter clusters:
three empty hanging slots, one tool rail, one removed panel leaning against the bench, one unlettered
gear enamel badge.

[按族区域段 · DESIGN INITIAL, P3 §2.3 语义提示词 + AESTHETIC §5]
metal: rust brick / chipped enamel over oxidized steel, visible brush drag, edge wear;
galvanized sheet: riveted, matte cartoon-PBR, restrained specular;
concrete: weathered, dust in joints, short dab strokes, sage weeds in seams;
canvas: heavy awning, folded seams, long impasto strokes;
resin shell: painted joint seams, oxide teal seams, no second highlight band.

[通道后缀 · CANON, style.json.prompt.styleSuffix]
albedo base-colour layer only with visible brushwork, light and ambient occlusion delivered as separate
channels, 48 to 64 colour roles with 3 to 5 value ramps each, one object only, transparent background
with real alpha
```

### 10.3 负向片段（组装稿 `[INFERRED]`）

```text
[CANON, style.json.prompt.negative]
photorealistic, 3d render, octane, text, letters, watermark, logo, signature, people, characters,
animals, perspective distortion, fisheye, multiple objects, grid, frame, border, background scenery,
landscape, sky, neon, heavy black outline, blurry, low quality, jpeg artifacts, flat vector,
pure flat colour, no brush texture, baked shadow, contact shadow, window glow

[分组补词 · DESIGN INITIAL, Q1 §5.2 A/B/C/D；保留 heavy black outline 不删]
plastic, waxy, airbrushed, beauty filter, over-smoothed, glossy, oily sheen,
specular gradient in base color, baked highlight, HDR bloom, CGI, oversaturated,
extra parts, floating pieces, altered silhouette, shifted anchor, warped edges, new protrusion,
jittered outline, double outline, broken contour,
cross-material gradient, blended materials, wrong material region, random glow, unlit emissive,
smooth fill, micro-photo detail, photo artifacts, noise grain
```

### 10.4 使用纪律

- 一次只改一个变量（方向／明度档／磨损形态择一）`[CANON: AESTHETIC §6.6]`。
- 形态与色脚本冲突时：机位 digest、门 1.6×2.2 m、原点行、占地、material ID、normal 4 轴、AO 4 档、emissive 区域**程序化锁死**，提示词只影响 albedo 表面 `[CANON: Q1 §6.1 / P3 §4]`。
- 伪彩色相只进条件图；成品 albedo 出现与 semseg 同形同色相的紫／红／青块即 Reject `[DESIGN INITIAL: P3 §5.1]`。

---

## 11 落地顺序与未决

### 11.1 顺序（继承 P2 §6.1 `[DESIGN INITIAL]`）

1. 固化环境契约为只读 JSON 并登记 digest（字段与相机解耦）。
2. 接表现层时钟（Asia/Shanghai 或 testRig 覆盖），只读世界 `day`，不写世界数据。
3. 扩展 `FluxTimeOfDay`：三预设降为测试快捷入口，主路径按 §5 关键帧采样插值写入现有 shader／Volume 字段。
4. 修投影器（已移除 0.866），`_BaseY` 由 gb.json 派生；跑 G-E1。
5. 局部灯阴影：Point Light 开 Shadows，按 D21 数据盒配 caster；Global 不开；跑 G-E2。
6. 天气与四季层：按 §6 加粒子／雾／湿面／积雪／植被换图，albedo 不变；跑 G-E0＋G-E3。
7. 前后遮挡：接 `.depth.png` 比较，影子不覆盖前景贴片（当前缺件）。
8. 机检接入 G-E0…G-E5 至 `verify-pin.mjs` / `art_world_check.py` 证据链，样本须变异测试。
9. Profiler／Memory 实测后才更新 G-E4；此前恒 NOT_ASSESSED。

### 11.2 未决（本件不自造结论）`[CANON: WORLD-UNDERSTANDING-v1.md §10 / AESTHETIC §16]`

- v5 替代色板未进 style.json；`sootCharcoal` 主导暗部与 `charcoalOpenings`「不得当阴影色」冲突，按权威层级分别生效。
- 人口三口径 12661 / 12361 / 创始 27 不可混用；组织数 39 vs 34；天数 371/573/685（现恢复 day573，day685 数据缺失）；CHARTER v1.0 vs D13 v2.0；FluxVerse 与硅基地球两条世界线待用户裁决。
- 势力目标／冲突为反推，未升格正典，不用于配色论证。
- `runtimeBudget: NOT_ASSESSED`；16 套件仍是 60/0 遗留（D22 R5 deferred），本件只约束新出图／新样件，不宣称全仓已统一。
- 24h 关键帧、季节 profile、天气 alphaGain、30°/10 族、笔触宽度带、饱和度阈值全部尚未标定或 A/B。

### 11.3 收尾声明

本件只写 `silicon-earth/world/ugc/CONCEPT/COLOR-LIGHT-SCRIPT-v1.md`，未改任何代码、契约、style.json 或门禁配置；未提交任何生成作业；未产生 64 张截图矩阵或 Profiler 报告。**所有 `[DESIGN INITIAL]` 与 `[INFERRED]` 项在 gate-rigor 六问（标定依据／负控／能力边界／唯一判据／失效条件／验证记录）与 A/B 补齐前，不是门禁、不是通过记录。**
