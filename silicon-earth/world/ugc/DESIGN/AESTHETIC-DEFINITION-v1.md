# 硅基世界 · 美学定义 v1（D0 上位约束）

> 日期：2026-12-06 · 席位：D0 美学定义席 · 性质：**只做研究与上位约束，不改代码、不改契约、不改门禁**
> 方向来源：`silicon-earth/docs/DECISIONS.md` D24（CEO 原话：废土轻科幻 / 欧美 3A 工作室游戏固定俯视 / 带笔触的厚重贴图画法 / 卡通 PBR / 配色偏二次元；差异化：硅基世界 / 可生长 / 可参与 / 映射现实高于现实）。
> 数值权威顺序：`silicon-earth/CONTRACTS/art-world-v1.json` > `silicon-earth/world/ugc/style.json` > `DECISIONS.md` D24 > 本件。本件出现的任何新阈值都标 `[建议初值]`，**未经 gate-rigor 六问与 A/B 验证不得写进契约或阻断门禁**。

## 0. 阅读规则

| 标签 | 含义 |
|---|---|
| `[M-Lock]` | 已生效的机检判据，来自契约 / style.json / D24，不得降 |
| `[subsidiaries/cph4/tools/asset_index.py]` | 本件推导的机检判据，可由现有工具复算，但未入 pin |
| `[M*]` | 本件提出的候选机检阈值 `[建议初值]`，需标定后才可作为门禁 |
| `[B]` | 盲评判据：按 §14 协议执行，结论必须带图路径 / sha256 |
| `[B*]` | 候选盲评阈值 `[建议初值]` |

**用词禁令**：本件及后续按本件写的规格书，禁止出现「高级 / 更好看 / 电影感 / 氛围感 / 精致 / 质感拉满 / 炫酷 / 史诗 / 干净 / 脏 / 有味道 / 到位」等不可指认的词。方向词只可在「来源」栏出现一次，旁边必须跟可执行定义。任何形容词必须绑定一个数值、一个工具或一个可指认的画面位置。

---

## 1. 方向词 → 可执行定义

| 方向词（仅溯源） | 可执行定义 | 判据 | 标签 |
|---|---|---|---|
| 废土轻科幻 | 材质族限定为 §5 的 6 族；结构件有 0.25 m 倍数的切角与外露支撑；发光只允许 `signalCyan` 且落在 `EMISSIVE` 材质区；不出现霓虹、全息、纯黑阴影 | 材质族集合 ⊆ 6 族；非 EMISSIVE 发光像素 = 0；阴影主色 = `oxideTeal #4A7C82` 而非 `#000000` | `[subsidiaries/cph4/tools/asset_index.py]` |
| 欧美 3A 工作室游戏固定俯视 | 正交投影、euler(55,25,0)、orthoSize 13、distance 44 m、cameraDigest `sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`；只允许 pan，不允许 zoom / yaw 变化；世界朝向只允许 0/90/180/270° | `art_world_check.py` 16/16；每张交付图记录 pitch/yaw/fitError/tol/图片 sha256，`|pitch−55|≤4`、`|yaw−25|≤4` | `[M-Lock]` |
| 带笔触的厚重贴图画法 | 每个颜色角色 3–5 档明度；主笔触宽 8–24 px、次笔触 3–8 px（96 px·m⁻¹ 下即 0.08–0.25 m / 0.03–0.08 m）；笔触方向按材质族绑定（§6）；albedo 只含基色 + 笔触 | 单材质区亮度直方图主平台数 3–5；50% 缩略边缘能量保留 ≥0.7；每资产笔触簇 ≤8 | `[M-Lock]` + `[M*]` |
| 卡通 PBR | albedo 不带光；面明暗只允许 4 轴法线对应的 4 个朝向；AO 4 档 `[1.0, 0.78, 0.60, 0.46]` 只在引擎通道；镜面由材质族遮罩定位，不做全图统一 gloss | `p95 |L_albedo − L_beauty| / 255 ≤ 0.3`（不透明像素，L=0.299R+0.587G+0.114B）；normal 轴数 = 4；AO 通道值只允许 4 档 | `[M-Lock]` |
| 二次元配色 | 9 个色角色 hex 锁定（§4）；色角色总数 48–64（target 56）、每角色 3–5 档、全局像素色 96–256（target 192）、单件 16–96 色 | 色板成员检查；色角色数区间；单件像素色计数 | `[M-Lock]` |

**「碾压 Steam 头部」在本席的翻译**（不是承诺，是设计方向的可检代理）：家族内跨件零漂移（机位 digest、色 hex、描边宽度、笔触宽度带一致）；单件 ≤12 材质族、≤96 色、≤4,194,304 B；50% 缩略仍能读出剪影 + 一个记忆钩；每栋建筑至少 1 个可参与接口与 ≥3 个生长状态。上述都不是口碑指标，口碑不在本件范围。

---

## 2. 四个差异化轴的视觉交付

| 轴 | 每栋建筑必须出现的视觉证据 | 判据 | 标签 |
|---|---|---|---|
| 硅基世界 | ≥1 个 `install` 或 `anchor` 类接口体块；≥1 个氧化金属 / 铸树脂材质族；接口在 50% 缩略图仍可指认 | 五几何与四占位字段齐全；盲评三席中 ≥2 席能指出接口位置 | `[subsidiaries/cph4/tools/asset_index.py]` + `[B*]` |
| 可生长 | ≥3 个状态（intact / damaged / grown 或 adopted），状态间 `originPx`、`fourOccupancy`、门 1.6×2.2 m 不变；几何变化限于 0.125 m 附属或 0.25 m 结构格且有 `voxelRef` | 逐状态字段比对：原点行偏移 0 px、占位变化 ≤1 体素、门尺寸不变 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 可参与 | ≥1 个 `eventHooks[]`；玩家动作在事件流 / 记忆 / 区域数值三处留痕；接口处有 0.25 m 网格的可见安装槽 | `tools/act.py --verify` 三处留痕；接口槽位机检存在 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 映射现实高于现实 | `realityMap{source, abstraction, exaggeration}` 三字段齐全；门维持 1.6×2.2 m 的可信尺度；夸张只加在顶部记忆钩与色角色面积，不加在通行尺度上 | 三字段非空；门尺寸 = 契约值；盲评三席中 ≥2 席能说出原型与改写点 | `[subsidiaries/cph4/tools/asset_index.py]` + `[B*]` |

---

## 3. 形状语言与剪影

### 3.1 形状语法（体素栅格内可实现）

1. **主体量**：切角长方体，所有切角量为 0.25 m 的整数倍；主体量落在 `structureM=0.25` 栅格上，附属件落在 `detailM=0.125` 栅格上。
2. **三段剪影**：① 地面接触线（落 `groundRowPx`，`heightSnapM=0.05`）；② 中段功能槽（门 1.6×2.2 m、路缘 0.15 m、上台阶容差 ≤0.2 m）；③ 顶部记忆钩（全资产唯一，面积占不透明像素 3–12%，位于上半部）。任一段在缩略中消失即不交付。
3. **负空间**：开口用 `charcoalOpenings #262A2C`，不得用纯黑；开口深度按 0.25 m 倍数表达；净空用 `clearance` 占位声明，不得靠 alpha 猜碰撞。
4. **支撑逻辑**：外露斜撑 / 竖撑不少于 2 处，方向与主体量切角同向；不得出现无支撑悬空体块。
5. **朝向**：世界旋转仅 0/90/180/270°；相机 yaw 25° 只用于投影，不进世界朝向。

### 3.2 剪影判据

| 判据 | 方法 | 标签 |
|---|---|---|
| AI albedo 的 alpha 与草模 `mask` IoU ≥0.90；原点行偏移 = 0 px；占地变化 ≤1 体素 | `asset-check.mjs` / G3 同款公式 | `[M-Lock]` |
| 只出现一个物体；最大连通块 ≥0.98；边界洁净 ≥0.995 | G2 口径 | `[M-Lock]` |
| 96 px 高缩略与 50% 缩略下，三段剪影可逐段指认；记忆钩仍在 | 盲评，按 §14 | `[B*]` |
| 切角量为 0.25 m 整数倍；外露支撑数 ≥2；门宽高 = 1.6×2.2 m | 草模体素数 / 字段比对 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 出现透视收敛、鱼眼、第二个物体、新增突起、描边断裂或双线 | 命中即判负，不进入盲评 | `[subsidiaries/cph4/tools/asset_index.py]` |

---

## 4. 色彩角色

| 角色 | hex | 语义用途 | 单栋面积带（占不透明像素）`[建议初值]` |
|---|---|---|---|
| `rustEnamel` | `#C65A2E` | 主体结构漆面、掉漆边 | 15–40% |
| `oxideTeal` | `#4A7C82` | 氧化金属、暗部阴影体块 | 10–30% |
| `signalCyan` | `#6FD3D6` | 可交互 / 发光，仅限 EMISSIVE 区 | ≤5%，非 EMISSIVE 区 = 0 |
| `dustConcrete` | `#A7A196` | 中性基底、混凝土 | 20–45% |
| `charcoalOpenings` | `#262A2C` | 洞口、凹槽；不得当阴影色 | ≤10% |
| `animeCream` | `#E8DCC4` | 受光面、手绘高光形状 | 5–20% |
| `hazardOchre` | `#D8A93A` | 危险 / 警示标识 | ≤5% |
| `sageWeeds` | `#7E8B6A` | 自然侵入、生长态 | ≤10% |
| `skinWarm` | `#E8B89A` | 人物尺度接触件；建筑本体仅接触处 | ≤3% |

**锁定规则**：色角色 48–64（target 56）；全局像素色 96–256（target 192）；单件 16–96 色；每角色 3–5 档明度，由 `palette.mjs` 的 `BRUSH_LEVELS=[0.84,0.95,1.06,1.17]` 与 `PALETTE_DIGEST` 复算；不得出现色板外颜色；同一材质区内两个 hex 的 RGB 欧氏距离 <12 的颜色对不得同时出现 `[M*]`；相邻材质区之间不得出现连续渐变带（见 §5 跨材质渐变 ≤1%）。

**判据**：色板成员检查 `[M-Lock]`；单材质区亮度直方图主平台数 3–5 `[M*]`；面积带偏离 → 记录但先不阻断，累计 5 件偏差同方向才触发配方复审 `[M*]`；盲评能按角色说出「哪块是可交互、哪块是阴影」 `[B*]`。

---

## 5. 材质语法

| 材质族 | 表面规则（可指认） | 禁止 |
|---|---|---|
| 掉漆搪瓷 / 氧化钢 | 可见笔刷拖拽方向；边缘 0.03–0.08 m 掉漆带；底色 `rustEnamel`，露底 `oxideTeal` | 全图统一 gloss、空气刷过渡 |
| 铆接镀锌板 | 亚光卡通 PBR；铆钉按 0.125 m 栅格暗示；镜面只在 `animeCream` 笔触带 | 照片级反射、彩色反光 |
| 风化混凝土 | 接缝积尘、裂缝、缝内 `sageWeeds`；短促点擦笔触 | 真实微细节、噪点颗粒 |
| 厚帆布篷 | 折缝沿受力方向；长线 impasto 笔触；折面 3–5 档明度 | 布料物理褶皱照片 |
| 铸树脂机器人壳 | 涂装接缝按体素边界；接缝用 `oxideTeal`；无第二种高光带 | 金属拉丝、镀铬 |
| 阴影语言 | 暗青色阴影体块（`oxideTeal` 系），不是纯黑描边；轮廓只在明度分离失败处加 1 px 暗线，且仅存在于 beauty 预览 | albedo 内烘焙阴影 / 接触影 / 窗光 |

**分区规则**：单件材质族 ≤12；引擎 ID 图保持 `material = matId × 9` 不动；AI 条件使用独立伪彩语义图（族间色相间距 ≥30°、明度一致、最近邻缩放，禁止双线性）；逐族二值区域 mask 内缩 2 px 为安全区，边界区只许改色不许改形；跨材质渐变像素 ≤1%、分区一致率 ≥0.95 `[M*]`；任意两材质灰度差 <16 或出现跨材质渐变时，必须启用伪彩语义图。

---

## 6. 笔触密度

1. **方向绑定**：金属横向拖拽；混凝土短促点擦；帆布沿折缝长线；树脂壳沿接缝短线；招牌高光为手绘形状且必须能被材质遮罩定位。
2. **宽度带**：主笔触 8–24 px、次笔触 3–8 px；<2 px 的高频噪点不计入笔触，并在 50% 缩略检查中视为丢失 `[M*]`。
3. **簇数**：每个材质区 1–3 个笔触簇；全资产 ≤8 簇；至少 20% 可面积保持无笔触留白，供剪影与功能槽读取 `[M*]`。
4. **记忆钩**：每资产恰好 1 个可读记忆钩（面积 3–12% 不透明像素，与 §3.1 顶部钩同位）；不得靠增加钩数来补偿可读性。
5. **存活**：50% 缩略后边缘能量保留 ≥0.7；缩略下笔触方向仍可指认 `[M*]` + `[B*]`。
6. **一次只改一个变量**：编辑通过只改笔触方向 / 只改明度档 / 只改磨损形态择一，禁止「整体再润一遍」式重绘。

---

## 7. 光照与阴影

| 项 | 定义 | 判据 | 标签 |
|---|---|---|---|
| albedo | 只含基色 + 笔触；无 AO、无面明暗、无时刻光 | `p95 |L_albedo − L_beauty| / 255 ≤ 0.3` | `[M-Lock]` |
| beauty | 仅人眼预览，禁止作为 AI 输入条件 | 输入清单中不得出现 beauty 路径 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 面明暗 | 仅 4 轴法线：top `(128,255,128)`、front `(128,128,0)`、left `(0,128,128)`、right `(255,128,128)` | normal 轴数 = 4，多一类即几何漂移 | `[subsidiaries/cph4/tools/asset_index.py]` |
| AO | 4 档 `[1.0,0.78,0.60,0.46]`，只在引擎通道 | AO 值集合 ⊆ 4 档；不进 albedo | `[subsidiaries/cph4/tools/asset_index.py]` |
| 描边 | 1 px 连续；明度分离足够时不加；玻璃 / 开口按材质豁免 | 无双线、无断线；描边色非纯黑 | `[subsidiaries/cph4/tools/asset_index.py]` + `[B*]` |
| 高光 | 画进贴图的形状，按材质遮罩定位；镜面克制 | 高光像素只落在 `animeCream` 或 EMISSIVE `signalCyan` 区，面积 ≤8% 不透明像素 `[M*]` | `[M*]` |
| 发光 | 仅 `EMISSIVE` 材质集合输出颜色 | 非 EMISSIVE 区发光像素 = 0 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 轮廓亮边 | beauty 中 1 px ×1.14 亮边仅预览 | 不得出现在 albedo / 交付基色层 | `[subsidiaries/cph4/tools/asset_index.py]` |

---

## 8. 细节层级（三距离）

| 距离 | 必须读出的内容 | 判据 |
|---|---|---|
| 缩略：96 px 高与 50%（1152→576） | 剪影三段、主色角色、1 个记忆钩、可走 / 不可走 | `[B*]` + 边缘能量保留 ≥0.7 `[M*]` |
| 原生：1152²（96 px·m⁻¹，12 m 块） | 门 1.6×2.2 m、材质分区、3–5 档明度、笔触方向、接口槽 | 机检尺寸 + `[B*]` |
| 场景：16:9、46.2222×26 m 视口、地面 31.7424 m 深 | 与邻件不混、净空可见、事件接口位置可指认、地面接触线成立 | 实机截图 + `[B*]` |

禁止「只在放大后成立」的资产；放大只允许检验笔触质量，不允许补出缩略缺失的信息。

---

## 9. 反油腻 / 反漂移红线

### 9.1 油腻（外观真相被污染）

| 现象 | 机检 | 盲评 |
|---|---|---|
| albedo 自带高光 / 渐变 / 空气刷 / 蜡感 | `p95 |L_albedo − L_beauty|/255 ≤0.3`；亮度直方图无连续长尾 | 指认造成蜡感的区域 |
| 材质分区被插值糊掉 | 跨材质渐变像素 ≤1%；分区一致率 ≥0.95 `[M*]` | 能说出每块材质归属 |
| 全图统一 gloss / 非 EMISSIVE 辉光 | 非 EMISSIVE 发光像素 = 0；高光落在允许角色内 | 高光形状无法指认到材质遮罩时判负 |
| 色板外颜色 / 浑浊中间色 | 色板成员检查；单件 16–96 色 | 色角色可数、可命名 |
| 照片级微细节、噪点颗粒 | <2 px 高频能量占比 `[M*]` | 缩略下是否只剩噪点 |

### 9.2 漂移（几何 / 引擎真相被改写）

| 现象 | 机检 | 处置 |
|---|---|---|
| 机位漂移 | cameraDigest 不一致；`|pitch−55|>4` 或 `|yaw−25|>4` | 判负，重出图，不改契约 |
| 原点 / 占地漂移 | 原点行偏移 ≠0 px；占地变化 >1 体素 | 判负 |
| 剪影漂移 | IoU <0.90；最大块 <0.98；出现第二物体 / 新突起 | 判负 |
| 法线漂移 | normal 轴数 ≠4；出现假斜面 | 判负，回写草模 normal |
| 材质语义漂移 | 材质族集合越界；ID 图被 AI 改写 | 判负，程序化回写 7 通道 |
| 描边漂移 | 宽度 ≠1 px；双线 / 断线；纯黑描边 | 判负 |
| 旋转漂移 | 世界朝向不在 0/90/180/270° | 判负 |
| 家族漂移 | 同族跨件色 hex、笔触宽度带、描边宽度不一致 | 判负，回到已批准 seed 做受约束编辑 |

**红线优先级**：命中任一红线即不交付；技术门 PASS 不得覆盖美学判负，盲评判负也不得由技术门 PASS 抵消。

---

## 10. 概念设计流程（S0–S9）

| 步 | 输入 | 输出 | 出口判据 |
|---|---|---|---|
| S0 读锁 | `art-world-v1.json`、`style.json`、D24、本件 | 一页参数卡：机位 digest、96 px·m⁻¹、9 角色 hex、格 0.5/0.25/0.125 m | 参数卡与契约逐字段一致 `[subsidiaries/cph4/tools/asset_index.py]` |
| S1 参考拆解 | 参考图（sha256 钉住）+ 公开工艺资料 | 属性表：剪影段、色角色占比、笔触宽、材质族、高光形状；不写作者姓名 | 每个属性可指认到图上坐标或数值 `[B]` |
| S2 形状候选 | 属性表 + 0.25 m 栅格 | 3 个剪影候选（同机位、同占地） | 三段剪影齐全；缩略可逐段指认 `[B*]` |
| S3 色角色绑定 | 选中剪影 + 9 角色 | 每栋 5–7 个角色及面积带；阴影角色 = `oxideTeal` | 面积带在 §4 区间；色板成员检查 `[M*]` |
| S4 材质分区 | 剪影 + 角色 | ≤12 族分区图、伪彩语义图、逐族 region mask | 族间色相 ≥30°；内缩 2 px；ID 图不变 `[subsidiaries/cph4/tools/asset_index.py]` |
| S5 笔触标定板 | 分区图 | 一材质一板；主/次笔宽、方向、3–5 档明度样张 | 50% 缩略边缘能量 ≥0.7 `[M*]`；方向可指认 `[B*]` |
| S6 去光与通道分离 | 标定板 + 草模 8 通道 | albedo（无光）+ 7 个原草模通道回写 | G3：IoU ≥0.90、baked ≤0.30、羽化 ≤2 px `[M-Lock]` |
| S7 样件盲评 | 一栋完整样件，三距离 | 六面分卡 + 「改成什么→怎么验」清单 | 每面 ≥4 且无红线 `[B*]`；风格在此之后才冻结 |
| S8 家族批量 | 冻结 seed + 参数卡 | 同族变体，一次只换一个变量 | 家族漂移项全部为零 `[subsidiaries/cph4/tools/asset_index.py]` |
| S9 交付登记 | 样件 + 全部字段 | §11 字段清单、`flux.sd-manifest/1` 记录、pin 条目 + 变异测试结果 | `asset-check` / `art_world_check` / `verify-pin.mjs` 全绿 `[M-Lock]` |

**制度点**：风格定稿必须在 G3 之后；G3 是整个路线的 go/no-go；未过 G3 不得因外观好看而放行。

---

## 11. 每栋建筑必须交付的字段清单

> 表中字段是**交付要求**，不修改任何既有 schema；落库时映射到 `flux.sd-manifest/1`。缺失任一必填字段 = 不交付。

| 组 | 字段 | 值域 / 来源 | 检查 |
|---|---|---|---|
| 身份 | `id` | `^[a-z][a-z0-9-]{2,47}$` | `[subsidiaries/cph4/tools/asset_index.py]` |
| 身份 | `namespace` | `official:` 或 `u:<user>:<id>` | `[subsidiaries/cph4/tools/asset_index.py]` |
| 身份 | `lineage` / `supersedes` | 派生自谁、取代谁；无则空数组 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 身份 | `contentHash` / `recipeHash` / `modelHash` / `seed` / `generatorVersion` / `license` | 不可变；禁「最新版」指针 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 身份 | `realityMap{source, abstraction, exaggeration}` | 三项非空字符串；`exaggeration` 只作用在顶部钩与色面积 | `[subsidiaries/cph4/tools/asset_index.py]` + `[B*]` |
| 机位 | `cameraDigest` | `sha256:db601ffa…` | `[M-Lock]` |
| 机位 | `projection` / `eulerDeg` / `orthographicSize` / `distanceM` | orthographic / (55,25,0) / 13 / 44 | `[M-Lock]` |
| 机位 | `cameraCheck{pitchDeg,yawDeg,fitError,tol,imageSha256}` | `|pitch−55|≤4`、`|yaw−25|≤4`；记录实际 tol | `[M-Lock]` |
| 定位 | `anchor.groundRowPx` / `originPx` / `spriteRect` / `boundsPx` | 整数像素；原点行偏移 0 | `[M-Lock]` |
| 定位 | `footprintM` / `heightM` | 0.25 m 栅格整数倍 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 定位 | `fiveGeometries[]` / `fourOccupancy[]` | 五几何 = solid/walkable/install/clearance/anchor；四占位 = solid/walkable/install/clearance | `[subsidiaries/cph4/tools/asset_index.py]` |
| 定位 | `rotationsAllowed` | ⊆ [0,90,180,270] | `[M-Lock]` |
| 层级 | `parts[]{name,role,sortKey}` | 每 part 有唯一 sortKey；跨块实例用 oneInstanceId | `[subsidiaries/cph4/tools/asset_index.py]` |
| 通道 | `channels{beauty,albedo,normal,depth,mask,material,emissive,ao}` | 每通道 path / 分辨率 / 格式 / 色彩空间 / digest；矩形同源 | `[M-Lock]` |
| 通道 | `normalSpace` / `normalAxes` | `view` / 4 轴 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 通道 | `aoLevels` | `[1.0,0.78,0.60,0.46]` | `[subsidiaries/cph4/tools/asset_index.py]` |
| 通道 | `emissiveSet` | ⊆ 允许 EMISSIVE 材质集合 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 通道 | `semsegPath` / `regionMasks[]` | 伪彩色相 ≥30°、最近邻；内缩 2 px 安全区 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 通道 | `paletteDigest` / `albedoColorCount` | digest 可复算；16 ≤ count ≤ 96 | `[M-Lock]` |
| 美学 | `paletteRolesUsed[]` | ⊆ 9 角色 hex；每项带面积百分比 | `[M*]` |
| 美学 | `colorRoleCount` / `valueRampsPerRole` | 48–64 / 3–5 | `[M-Lock]` |
| 美学 | `pixelColorsGlobal` | 96–256（target 192） | `[M-Lock]` |
| 美学 | `materialFamilies[]` | ⊆ 6 族，长度 ≤12 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 美学 | `brushLevels` | `[0.84,0.95,1.06,1.17]` 或等价 3–5 档 | `[M-Lock]` |
| 美学 | `strokeWidthPx{primary,secondary}` | 8–24 / 3–8 | `[M*]` |
| 美学 | `memoryHook{id,positionPx,areaPct}` | 恰好 1 个；3–12% 不透明像素；上半部 | `[M*]` + `[B*]` |
| 美学 | `shadowColorRole` / `specularMaskSource` | `oxideTeal` / 材质族遮罩 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 尺度 | `doorWidthM` / `doorHeightM` / `stepUpToleranceM` / `curbHeightM` | 1.6 / 2.2 / ≤0.2 / 0.15 | `[M-Lock]` |
| 差异化 | `growthStates[]{name,voxelRef,originPx,occupancy}` | ≥3 态；原点与门尺寸跨态不变 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 差异化 | `installSlots[]{type,clearanceM,positionPx}` | ≥1；净空被占时禁用能力并给原因 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 差异化 | `eventHooks[]` / `participationTrace` | ≥1 hook；事件 / 记忆 / 区域数值三处留痕 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 变体 | `seasons{}` / `damage{states,chunkCount,debrisMat}` / `wind{swayMask,stiffness,freq}` | 变体不改 cameraDigest、originPx、门尺寸 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 变体 | `materialProps{wet,snow,flammable,rough}` / `lighting{emissiveCurve,lampRadius}` | 属性位与材质族一致 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 表现 | `lod[]` / `streamingTier` | 绑缩放档；district-overview / area-edit / local-detail | `[subsidiaries/cph4/tools/asset_index.py]` |
| 验收 | `gates{minIoU,bakedLightContrastP95,alphaFeatherPx,assetBytes}` | ≥0.90 / ≤0.30 / ≤2 / ≤4,194,304 B | `[M-Lock]` |
| 验收 | `brushEdgeRetention50` | ≥0.7 `[建议初值]` | `[M*]` |
| 验收 | `blindScorecard{sixFaces,reviewerIds,imageSha256,verdict}` | 六面独立分；结论为通过 / 按指令改 / 重做 | `[B]` |
| 验收 | `pinEntry` / `mutationTestResult` | 新增风格门须入 `verify-pin.mjs` 且变异测试被拦 | `[M-Lock]` |
| 验收 | `status` | `candidate` 或 `approved`；未过 S7/S9 不得写 `approved` | `[subsidiaries/cph4/tools/asset_index.py]` |

---

## 12. 参考库（只取设计语言，不取角色或具体资产）

> **使用边界**：以下来源仅用于提炼形状、色板、材质分区、笔触、光与阴影、细节密度的可观察规则。**禁止照搬其中任何角色、机体、建筑、标志、贴图或具体资产**；本库不授权任何作品形象的使用。每个来源都写明了可复查入口；规则一栏只写可迁移属性，不写作品名作风格标签。
> **服从关系**：五类参考冲突时，一律按 CEO 方向裁决——废土轻科幻 + 固定俯视 55/25/ortho13 + 厚重笔触 + 卡通 PBR + 二次元配色 + 硅基世界可生长 / 可参与 / 映射现实高于现实。参考只提供属性，不提供豁免。

### 12.1 废土二次元

| 可复查来源 | 从来源抽出的可执行规则 |
|---|---|
| 《幻塔》手游官网《美术风格介绍：何为"废土轻科幻"？》2020-12-01 `https://ht.wanmei.com/news/gamenews/20201201/228173.html` | 原文可查：「废土+科幻」定调；用卡通渲染 / 三渲二中和废土压抑感；参考工装风与机能风，「每一个装备配件都有合理的功能性」；加入磨损、破旧；旧时代工业机器人用阀门、废金属拼接，轨道交通元素暗示旧繁华 |
| 开放世界二次元游戏 NPR 复刻工艺（Q1 报告已列公开来源）`https://juejin.cn/post/7206577654933569596`、`https://www.bjayers.com/blog/9oOD/blender-npr-recreating-the-genshin-impact-shader` | `smoothstep(0,0.1)` 软阈值；共享 ramp 按材质分行；高光形状画进贴图再当遮罩 |

| 轴 | 可量化规则 | 标签 |
|---|---|---|
| 形状语言 | 每个附属件必须能说出功能；切角为 0.25 m 整数倍；外露支撑 ≥2 处 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 色板 | 废土不做全灰：9 角色中至少 5 个实际出现；亮暗 3–5 档 | `[M-Lock]` + `[M*]` |
| 材质分区 | 锈蚀金属与拼接按 `rustEnamel` / `oxideTeal` 分区；≤12 族/件；跨材质渐变 ≤1% | `[subsidiaries/cph4/tools/asset_index.py]` + `[M*]` |
| 笔触 | 磨损、破旧表现为 3–8 px 次笔触与主笔拖拽，不新增明度档 | `[M*]` |
| 光与阴影 | 软阈值 + 贴图高光遮罩；暗部 `oxideTeal`，不出现纯黑 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 细节密度 | 旧时代功能只给 1 个记忆钩（3–12% 不透明像素），不堆第二钩 | `[M*]` + `[B*]` |

### 12.2 未来科学

| 可复查来源 | 从来源抽出的可执行规则 |
|---|---|
| GamesIndustry.biz《Exploring new frontiers of color with The Outer Worlds》`https://www.gamesindustry.biz/exploring-new-frontiers-of-color-with-the-outer-worlds` | 原文可查：把「heavy industrial feel」与 Art Nouveau 广告色板结合；引用 Mucha 与 Moebius；用色彩区分企业品牌；边疆镇与城市用两套色彩语言 |
| GDC Vault《Translating Art into Technology: Physically Inspired Shading in Destiny 2》`https://gdcvault.com/play/1025382/Translating-Art-into-Technology-Physically` | 公开讲课摘要可查：physically inspired material / lighting pipeline、gbuffer 选择、内容正确性验证、为玩法美术导演最终帧 |
| GDC 2026 IGDA《Designing POIs for The Outer Worlds 2: Visual, Psychology, and Intuition》`https://igda.org/event/gdc-2026` | 公开简介可查：用 shape language、affordance、视觉母题引导玩家 |

| 轴 | 可量化规则 | 标签 |
|---|---|---|
| 形状语言 | 工业骨架 + 单一装饰母题；中轴对齐；主体量上窄下宽；不得纯方盒 | `[subsidiaries/cph4/tools/asset_index.py]` + `[B*]` |
| 色板 | 功能色编码：每区只用 1 个 `signalCyan` 或 `hazardOchre`；面积带见 §4 | `[M*]` |
| 材质分区 | 6 族固定；材质号是着色开关而非颜色；PBR 通道来自程序化回写 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 笔触 | 工业面仍保留 8–24 px 主笔；高光形状贴图定位 | `[M*]` |
| 光与阴影 | albedo 无光；最终帧由独立光 / AO 通道控制；不做全图统一 gloss | `[M-Lock]` |
| 细节密度 | 过度建造只放到顶部钩；笔触簇 ≤8，留白 ≥20% | `[M*]` |

### 12.3 赛博机体

| 可复查来源 | 从来源抽出的可执行规则 |
|---|---|
| 80.lv 对 CDPR 美术总监访谈《Night City Built by Hand》`https://80.lv/articles/interview-how-cyberpunk-2077-s-night-city-was-built-almost-entirely-by-hand` | 原文可查：四段年代风格、「rule of contrast」、分区色编码、保留 negative space、details 要形成 reading groups；作者自评「sometimes that went into noisy territory… making the image harder to read」 |
| Guilty Gear Xrd / Strive 公开技术资料（Q1 报告已列）`https://www.polygon.com/2015/5/26/8663003/guilty-gear-xrd-cel-shading-making-of`、`https://www.unrealengine.com/developer-interviews/how-guilty-gear--strive--hits-an-ultra-combo-with-groundbreaking-visuals-and-gameplay` | 阈值 / 光向量 / 法线向量三要素；按部位强制明暗；法线必须手工意图化；倒壳描边 + 部位豁免 |

| 轴 | 可量化规则 | 标签 |
|---|---|---|
| 形状语言 | 功能外露但体量统一；外露支撑 ≥2；每附属件有功能；不堆全身管线 | `[subsidiaries/cph4/tools/asset_index.py]` + `[B*]` |
| 色板 | 分区色编码，不靠发光密度；`signalCyan` ≤5% 且仅 EMISSIVE；`hazardOchre` ≤5% | `[M*]` |
| 材质分区 | 机体接缝按 0.125 m 边界；铸树脂 / 镀锌板族；不跨材质渐变 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 笔触 | 高光为画出的形状且可被遮罩定位；不用镜面反光替代笔触 | `[M*]` |
| 光与阴影 | 按部位控制明暗；normal 仅 4 轴；描边 1 px、按材质豁免 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 细节密度 | 留白 ≥20%；出现 reading group 不可读即判负 | `[M*]` + `[B*]` |

### 12.4 美式三维动画工作室

| 可复查来源 | 从来源抽出的可执行规则 |
|---|---|
| Western 3D Animation Studio RenderMan 官方《Stylization at Western 3D Animation Studio》`https://renderman.pixar.com/stories/stylization-at-pixar` | 原文可查：风格化「from abstracting shapes to generating line work」；材质服务于故事；「Creating a memorable character silhouette and conveying ideas through set design」；灯光「bend the rules of physics」；《Luca》的影子被 tint 并 art direct 以匹配概念图 |
| Western 3D Animation Studio Color Script 公开整理 `https://note.com/wild_cats/n/n78292b05b4d5?hl=en` | 可查：color script 把情绪曲线转成颜色参数，作为前期设计文档；用于统一全片光照与色彩 |
| Shape language 公开拆解（第三方，可复查其图例）`https://www.youtube.com/watch?v=C1V4t0wBGwM` | 圆 / 方 / 三角分别承担友好 / 稳定 / 指向的语义；组合产生功能差异 |

| 轴 | 可量化规则 | 标签 |
|---|---|---|
| 形状语言 | 圆 / 方 / 三角只作功能语义：主体切角长方体 = 稳定，顶部钩 = 指向，开口圆角 ≤0.25 m；禁止全圆润与幼态比例 | `[subsidiaries/cph4/tools/asset_index.py]` + `[B*]` |
| 色板 | 每栋 1 个主导角色 + 1 个对比角色，面积带见 §4；全家族色 hex 不许漂移 | `[M*]` |
| 材质分区 | 每族对应一个功能叙事；族数 ≤12；分区边界对齐体素 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 笔触 | 从剪影到线稿：笔触方向跟随剪影，不覆盖功能槽 | `[B*]` |
| 光与阴影 | 影子颜色与形状可美术指定：`oxideTeal` 系，不许纯黑 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 细节密度 | 记忆钩 3–12%；不得用幼态附属补细节 | `[M*]` + `[B*]` |

### 12.5 欧美 3A 工作室

| 可复查来源 | 从来源抽出的可执行规则 |
|---|---|
| Western AAA Studio News《Diablo IV Quarterly Update—June 2021》`https://news.blizzard.com/en-us/article/23665024/diablo-iv-quarterly-updatejune-2021` | 原文可查：「the game camera is one of our top priorities」；「bigger shapes on the armor, and we tend to reduce things that affect readability」；「colors need to group well, silhouettes need to stand out」；近景细节靠 detail mapping，不靠堆叠主体细节 |
| 80.lv 对 GDC 12 Christian Lichtner 讲的整理 `https://80.lv/articles/blizzard-art-philosophy-in-diablo-iii` | 可查原则：Style over realism、Strong Silhouettes、Bold Use of Color、Painterly Style；环境配色与故事事件绑定 |
| Western AAA Studio 可读性访谈合集 `https://www.youtube.com/watch?v=qEQrHnldwqw` | 可查：俯视下锥形 / 金字塔形可读面最多，因此体量向上收；细节要有眼睛休息处 |

| 轴 | 可量化规则 | 标签 |
|---|---|---|
| 形状语言 | 主体量上窄下宽、切角 0.25 m；正交不收敛；三段剪影在 96 px 高可读 | `[subsidiaries/cph4/tools/asset_index.py]` + `[B*]` |
| 色板 | 每角色面积带见 §4；饱和对比只给 `signalCyan` / `hazardOchre` | `[M*]` |
| 材质分区 | Painterly 靠 6 族分区 + 笔触，不靠真实微纹理 | `[subsidiaries/cph4/tools/asset_index.py]` |
| 笔触 | 主笔 8–24 px；50% 缩略边缘能量 ≥0.7 | `[M*]` |
| 光与阴影 | 1 px 暗线只在明度分离失败处；暗青阴影块；albedo 不带光 | `[M-Lock]` + `[subsidiaries/cph4/tools/asset_index.py]` |
| 细节密度 | 笔触簇 ≤8、留白 ≥20%；细节不进入功能槽 | `[M*]` + `[B*]` |

---

## 13. 反例边界（会把方向带跑的元素）

| 反例 | 来自哪类参考的误读 | 机检拦截 | 盲评拦截 |
|---|---|---|---|
| 赛博霓虹油腻：紫粉青高饱和铺满、HDR bloom、发光贴片 | 赛博 | 非 EMISSIVE 发光像素 = 0；`signalCyan` ≤5%；高光只在允许角色且 ≤8%；色板成员检查 | 高光无法指认到材质遮罩即判负 |
| 机体管线堆砌：全身外露线路、密集小零件 | 赛博 + 机甲 | 材质族 ≤12；笔触簇 ≤8；留白 ≥20%；50% 缩略边缘能量 ≥0.7 | 96 px 下三段剪影不可逐段指认即判负 |
| 美式三维动画工作室过度圆润幼态：主体全圆、大头小身、幼儿比例、光滑塑料 | 美式三维动画工作室 | 主体量切角长方体、圆角 ≤0.25 m；`plastic/waxy/airbrushed` 命中油腻红线 | 三席中 ≥1 席指认幼态即判负 |
| 机甲过度复杂：零件数/描边层数失控 | 赛博 + 未来科学 | 材质族 >12；描边 ≠1 px 或双线；normal 轴 ≠4；第二物体检测 | 缩略下记忆钩与功能槽不可分辨即判负 |
| 废土脏到看不清：全图低明度、污渍覆盖主体 | 废土 | 曝光均值 35–190/255；暗部主体轮廓可辨（<35/255 不可辨）；材质区面积带不越界 | 主体、开口、接口三处有任一不可指认即判负 |
| 二次元脸谱化：固定表情模板、人物/脸进入建筑资产 | 废土二次元 | `people/characters` 在 negative；建筑资产不得含人物像素；`realityMap` 三字段非空 | 出现脸谱或人物即判负 |
| 未来科学过度写实：照片 PBR、真实反射、微细节 | 未来科学 | albedo 无光 `p95 ≤0.30`；色板成员；跨材质渐变 ≤1%；<2 px 高频占比 | 高光形状不可指认即判负 |
| 把欧美 3A 工作室俯视误读成透视 / 60° / yaw0 | 欧美 3A 工作室 | cameraDigest 不一致；`|pitch−55|>4` 或 `|yaw−25|>4`；出现透视收敛 | 不做盲评，直接判负 |
| 平色复古回流：无渐变 / 无喷笔 / 56 平色口径复活 | 旧口径（D24 已限定） | 直方图主平台数 3–5；笔触簇 ≥1；边缘能量保留 ≥0.7 | 笔触方向不可指认即判负 |
| 厚重笔触退化为噪点：<2 px 高频、喷笔渐变 | 厚重笔触误读 | 边缘能量保留 <0.7 判负；直方图出现连续长尾判负 | 缩略下只剩颗粒即判负 |
| 映射现实丢失：纯装饰、无现实原型 | 任何一类 | `realityMap{source, abstraction, exaggeration}` 任一为空判负；门尺寸 ≠1.6×2.2 m 判负 | 三席中 ≥2 席说不出原型与改写点即判负 |

**拦截优先级**：§9 红线 > §13 反例 > 六面分卡。任一命中即不交付；参考库不构成豁免，技术门 PASS 不覆盖。

---

## 14. 盲评协议

1. 三名评审，作者回避；资产打散、隐去来源与工具名；统一背景与 55/25/ortho13 预览。
2. 三个距离各看一遍：缩略、原生、场景。不得用联系表代替单张看，不得用抽帧代替逐张。
3. 六面独立打分 0–5：剪影 / 光 / 色 / 材质 / 接口叙事 / 现实映射。**不合并成一个总分**。
4. 每面必须写「缺陷一句 + 改成什么 + 怎么验」；引用具体图写路径与 sha256，不写「某一张」。
5. 结论只给一个：通过 / 按指令改 / 重做。候选通过线：三席中 ≥2 席每面 ≥4 且无红线 `[B*]`。
6. 禁止词见 §0；出现禁止词的评审卡作废重填。

---

## 15. 复算入口

```
# 机位（记录 pitch/yaw/fitError/tol/图片 sha256）
python K:\Fluxgroup\FluxGroup\world\ugc\tools\silicon_camera_check.py <image> --tol 4 --json <out.json>

# 风格 / 契约参数
python K:\Fluxgroup\FluxGroup\silicon-earth\tools\art_world_check.py
K:\Fluxgroup\FluxGroup\silicon-earth\CONTRACTS\art-world-v1.json
K:\Fluxgroup\FluxGroup\world\ugc\style.json

# 资产与包
node K:\Fluxgroup\FluxGroup\world\ugc\tools\asset-check.mjs
node K:\Fluxgroup\FluxGroup\world\ugc\tools\pkg-check.mjs
node K:\Fluxgroup\FluxGroup\world\ugc\tools\verify-pin.mjs

# 工艺依据
K:\Fluxgroup\FluxGroup\world\ugc\REVISION-20261205\SCALE\Q1-CELSHADED-MATERIAL-BENCH.md
K:\Fluxgroup\FluxGroup\silicon-earth\WORLD-CLASS-BARS-v1.md
K:\Fluxgroup\FluxGroup\silicon-earth\docs\DECISIONS.md D24
```

---

## 16. 边界与未决（诚实披露）

1. 本件**未改**任何代码、契约、style.json、门禁；所有 `[M*]` / `[B*]` 阈值在 gate-rigor 六问（标定依据 / 负控 / 能力边界 / 唯一判据 / 失效条件 / 验证记录）与 A/B 之前不是门禁。
2. `runtimeBudget` 在 `style.json` 中仍为 `NOT_ASSESSED`；本件不提出运行时内存预算。
3. 16 套件仍是 60/0 遗留（D22 R5 deferred）；本件只约束**新出图 / 新样件**，不宣称全仓已统一。
4. Q1 报告中标记 `[事实]` 的标杆工艺是公开资料转述；本件只取其中与我们格网 / 通道兼容的部分，未做 A/B 的项目已标 `[建议初值]`。
5. 本件不评估 Steam 口碑、CCU 或成本；D26/D27 的产品侧门与本件美术判据互不替代。
