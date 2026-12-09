# W4 世界级美术标杆 · 可机检基准（2026-12-06）

> 席位：W4 美术标杆席（job 16）。授权边界：**只研究与写报告**；本轮未改任何代码、工具、契约、`style.json` 或 `DECISIONS.md`。唯一写入文件 = 本件。
> 正身：`silicon-earth/docs/WORLD-CLASS-BARS-v1.md` §4；裁决链 `DECISIONS.md` D18/D22/D23/D24；风格正典 `silicon-earth/world/ugc/style.json`；翻案包 `REVISION-20261205/REVERSAL-D24-CAMERA-STYLE.md`。
> 证据口径：`[既有]` = 仓内已落文档/JSON 的实测；`[新测]` = 本轮对既有产物做的只读测量（写了公式）；`[外部]` = 公开报道/访谈事实，只作参照不照搬；`[提案]` = 未标定、暂不进判决的门槛。

## 〇 一句话

把"每个块面世界级"落成 **5 个维度 × 3 类证据**：机器数值（色数/机位/通道/字节）、人工锚点（剪影/记忆钩/六面分）、禁止项（烘焙光/假绿/候选冒充资产）。任何一维只有"PASS 字样"而无数字与命令输出，按 WORLD-CLASS-BARS §0 判 **NOT ASSESSED**，不计完成。

---

## 一、对标对象与可量化维度

### 1.1 五个对标对象（公开事实，非我方实测）

| # | 对象 | 可直接核对的外部事实 | 对应维度 |
|---|---|---|---|
| B1 | **Disco Elysium**（ZA/UM, 2019） | 固定等距视角；美术负责人 Rostov：等距图"是平的……可以把整张游戏当作一幅画来设计"；笔触"厚、有目的"，调色低饱和；法线贴图用手工绘制而非程序生成 [外部：PC Gamer 访谈 / The Making of Disco Elysium Part Four] | 笔触保留、色板角色 |
| B2 | **Hades**（Supergiant / Jen Zee, 2020） | 约等距 + 轻微下俯的 2.5D；角色 3D 绑定、贴图在 Substance Painter 手绘并压平，"看起来像 2D"；2D 资产 Photoshop、3D Maya；项目前期从 painterly 转向 pen-and-ink [外部：MCVUK 访谈 / Supergiant 风格资料] | 缩略识别、PBR 响应 |
| B3 | **Diablo II: Resurrected**（Western AAA Studio / Vicarious Visions, 2021） | 原 2000 版是 2D 精灵；重制是**完整 3D 但相机锁在等距角**；70:30 保留原则（70% 原样、30% 提升）；一键切回 2000 原画面对照 [外部：Eurogamer / Polygon / Diablo Wiki] | 剪影可读性、PBR 响应 |
| B4 | **Bastion**（Supergiant / Jen Zee, 2011） | 2D 等距相机 + 手绘彩色环境；Jen Zee 明确用手绘"软化等距游戏常见的锐利感"和废土题材的无色 harsh 感 [外部：Wikipedia / Supergiant 公告 / Gamedeveloper 访谈] | 色板角色、剪影可读性 |
| B5 | **Hyper Light Drifter**（Heart Machine, 2016） | 俯视像素；相邻色相互相拉开对比；用模糊表示景深；逐帧手绘动画；Steam 10,775 条英文评测 93% 好评 [外部：Steam 商店页 / 像素艺术讨论] | 色板角色、缩略识别 |

> 说明：以上只给**可复查的公开事实来源**，不取任何像素、色值或资产；不代表这些游戏公布过与本仓相同的阈值。

### 1.2 五个可量化维度（定义 → 现有口径 → 标定状态 → 判不了什么）

| 维度 | 机检量（写死公式） | 现有口径 / 基线 | 标定状态 | 能力边界 |
|---|---|---|---|---|
| **D1 剪影可读性** | 同一件 `albedo` alpha 掩膜在 1152² 与 50%→576²（最近邻回采到 1152²）的 IoU；另记 alpha 非透明像素占比 | `minIoU≥0.9` [既有 style.json.gates]；A 轨构造 IoU=1，`art_world_check` 16/16、digest `db601ffa…`；AI 草模 G3 IoU **0/15，均值 0.385** [既有 ROADMAP §三条管线] | 全分辨率 IoU 已标定；**50% 缩放 IoU 无样本，判不了** [提案] | IoU 只量形状一致，不判断形状是否有意义；记忆钩必须人眼确认 |
| **D2 色板角色** | ①非透明像素唯一 RGB 数；②色值落在 `palette.mjs` 192 色基色 ±5%（或 ≤10/255，取大）带内的像素占比；③同义色两两 Δh/Δs/ΔV | 角色 48–64 / 像素色 96–256 / 每角色 3–5 档 [既有 style.json]；`palette.mjs` 48 角色×4 档=**192 色** [既有 STATUS]；橙三义须 Δh≥15° 或 Δs≥0.12 或 ΔV≥25/255 [既有 REPAIR-SHOP §二] | 全局调色板已实测；**"96–256"是全局还是单件未定义** → 见 §2.2 口径冲突 | 色数达标不等于角色语义不撞色；撞色需人工 Δh/Δs/ΔV 抽验 |
| **D3 笔触保留** | 每角色明度档数（目标 3–5）；非基档像素占比；256² 下相邻档最小 ΔV | `BRUSH_LEVELS=[0.84,0.95,1.06,1.17]` 固定 4 档；`brush[i]=h%4` 逐体素确定性；`jit=1±3.6%` [既有 voxel-render2.mjs / palette.mjs] | 档数代码级可验；**"50% 下笔触可辨"无实测样本** [提案] | 机器只能验档存在与分离度，不能判笔触是否"厚"或好不好看 |
| **D4 PBR 响应** | 8 通道齐备；albedo 不含朝向/AO/投影；albedo↔beauty 亮度差统计量；normal 仅 4 轴编码；material 灰度=序号×9 | `maxBakedLightContrast≤0.3`、`alphaFeather≤2px`、`minIoU≥0.9`、`maxAssetBytes=4,194,304` [既有 style.json.gates]；A 轨 8 通道 [既有 voxel-render2]；HY3D 仅 baseColor [既有 STATUS] | 阈值已落文但**"max"取 max 还是 p95 未定义** → 见 §2.4 | 2.5D 精灵 PBR 是投影，不适用于 3D/PBR 支线；不能判材质写实度 |
| **D5 缩略识别** | 256² 与 50% 两档；第一落点 ROI（维修位）命中；记忆钩 ≥1 个可指认；评审人签名 + 图片 sha256 | 美术口径"缩到 256² 第一眼落点是门洞内维修台" [既有 REPAIR-SHOP §二]；D24 翻案条件 4 规定 50%/256² 丢剪影即局部回退 [既有 DECISIONS D24] | **零证据**：全仓仅 `assets/voxel/camera/sheet-56.png`（1024×512、256 格、12,420 B）属机位对照，不是缩略验收 [新测：文件名/尺寸扫描] | 机器判不了"第一眼落点"，必须人工 5 人内测并留签名 |

---

## 二、当前与标杆的差距（只用实测数）

### 2.1 机位与元数据：工具已对齐，已发产物没对齐

| 项 | 实测 | 判定 |
|---|---|---|
| 已交付 16 套件 `*.gb.json` | **16/16 为 pitch 60 / yaw 0；0/16 带 `cameraDigest`** [新测：逐文件解析] | 与 D18/D24 的 55/25 + `db601ffa…` 不一致 |
| `ugc-package.schema.json` L66–67 | `pitchDeg const 60`、`yawDeg const 0` [既有] | 按 schema 造的包全数偏离定版 |
| `tools/palette.mjs` / `voxel-render2.mjs` | 默认 from `style.json` → **55/25/PPU96/digest** [既有源码] | 工具默认值已改，不等于重烘已完成 |
| `camera-sheet.mjs` 产物 | `decided{ main:56, near:40, yaw:-12 }`；`sheet-56.png` 12,420 B / `sheet-40.png` 12,029 B [既有 `camera-sheets.json`] | 第三套机位数值，与 55/25 并存 |
| `camera-check.json` 三张 | 参考图 63/26 fit0.23 **pass=false**；优化版 58/27 fit0.36 pass=true；`bld-repair-01-p55-x96-s42-q56` 51/23 fit0.36 pass=true [既有] | "PASS"只表示落在容差内，**不是 55/25**；D24 R4 要求同时输出 pitch/yaw/fitError/tol/工具版本/图片 sha256 |
| 引擎侧 | A4 ortho8/PPU32、FluxStreet 60°/yaw0/dist7.4/PPU192 [既有 PANEL-VERDICT / ENGINE-INTERFACE] | 目标 55/25/ortho13/PPU96 未落到工程 |

**差距结论**：B1/B3 的"单一锁定视角"在我方只到**工具默认值层**；数据层（16 套件、schema、camera sheet、两个工程相机）仍是 4 套不同数值。不得宣称"已统一"。

### 2.2 色板角色：全局达标，单件口径未定义；AI 轨超 100 倍

| 路线 | 实测色数 | 对照 192 基色带 |
|---|---|---|
| A 轨体素原生（16 套件 albedo） | 唯一 RGB **16–85，中位 35.5**；`shop-repair` 85 色 [新测：1152² 全像素 Counter] | **16/16 件的全部非透明色都落在 192 基色 ±5% 带内** [新测：逐色匹配] |
| 本地 ComfyUI | **190 色 RGBA**，相机闸 53°/23° PASS [既有 STATUS] | 接近目标但 depth/normal 作业挂住，通道链未通 |
| 概念图 `5a1860e3…` | **约 23,678 色**（256² 采样）[既有 REPAIR-SHOP §一] | 无 alpha、1536²，非资产 |
| 云端二版 `repair-shop-optimized-seedream` | **约 24,858 色** [既有 REPAIR-SHOP §六] | 仍有喷笔渐变 + 烘焙光、夹爪空载、地面橙条未去 |
| 口径冲突 | `ART-PIPELINE` 记"量化 55 色候选 PASS"，`STATUS` 记"190 色 RGBA"；两者未桥接为同一资产，G3/G4 判 NOT ASSESSED [既有 ROADMAP §三条管线] | 不得取任一色数作通过结论 |

**差距结论**：B4/B5 的"有限色板 + 相邻色对比"在 A 轨以 192 基色实现且同源可机检；但 `style.json` 的 `pixelColors 96–256` 没写清是**调色板总量**还是**单件使用量**。若按单件，16/16 件（16–85 色）全部低于下限 96；若按全局，192 达标但**单件没有色数下限**。这是假绿高风险点，须先定唯一判据。

### 2.3 笔触保留与缩略识别：零验收证据

- `style.json.detailDensity` 明写"silhouette legible at 96px / brushwork must survive 50% downscale" [既有]；D24 翻案条件 4 明写"50% 缩放或 256² 缩略图下丢失剪影/记忆钩 → 局部回退该资产笔触档" [既有]。
- 全仓扫描**没有** 50% 缩略或 256² 可读性验收产物 [新测：文件名含 thumb/缩略/256 的资产仅 `sheet-56.png`，且其性质是机位对照]。
- 六面批判基线（概念图）：构图 2 / 光 2 / 色 3 / 材质 3 / 表演 1 / 叙事 1，满分 5 [既有 REPAIR-SHOP §二]。叙事缺陷是可指认的：三处同级焦点、功能核心在暗部、前景空地约 1/3、夹爪空载。B2/B3 的可读性在我方**没有可复算证据**。

### 2.4 PBR 响应：通道齐但口径与体积冲突

- A 轨 8 通道齐备：`beauty/albedo/normal/depth/mask/material/emissive/ao`，1152²、PPU96、supersample 2 [既有 `voxel-render2.mjs` 与 16 套 `.gb.json`]。
- `albedo` 代码路径只乘 brush 色与 `jit`，不乘 AO/朝向/时刻光；接触阴影、描线、亮边只进 `beauty` [既有源码]。
- `maxBakedLightContrast≤0.3` **未定义统计量**。本轮诊断（新测，非官方门）：`shop-repair-p60-x96` 的不透明像素上，`L=0.299R+0.587G+0.114B`，统计 `|L_albedo−L_beauty|/255`，隔行采样 n=209,304：mean **0.0636**、p50 **0**、p95 **0.2566**、max **0.7107**、>0.3 占 **3.26%**。同一件在 p95 口径过闸（0.2566≤0.3），在 max 口径不过（0.7107>0.3）。**必须先定统计量，否则任一结论都是假绿**。
- 体积口径冲突：概念图 1536² RGB8 原始 6.75 MiB、补 alpha 9.00 MiB → G4 FAIL；但该文件 PNG 实存 **3,252,860 B**（<4,194,304 B）[既有 REPAIR-SHOP §一 + 新测 `Get-Item`]。A 轨 16 套 PNG 单通道 5,625–38,338 B [新测：文件大小]。**G4 到底量文件字节还是解压内存未定义**。
- 3D/PBR 支线：HY3D 耗 1200 积分、GLB 17,282,028 B / 3,998 tris / 1 mesh / 1 material / **仅 baseColor**，尺寸 0.795×0.77×0.566 未归一到 4 m / 0.25 m 体素；Blender 5.1 出 GLB 13,884 B + albedo/normal/roughness/AO 四图（缺 metal），未过 G3/G4 [既有 STATUS / ROADMAP]。

### 2.5 差距总表

| 维度 | 标杆事实 | 我方实测 | 判定 |
|---|---|---|---|
| 剪影可读性 | B3/B4 单锁等距 | 16/16 旧套件 60/0、0/16 digest；schema 60/0 | **FAIL（机位不统一）** |
| 色板角色 | B4/B5 有限色 + 相邻色对比 | 全局 192 色、16/16 同源；单件 16–85 色；AI 轨 23,678/24,858 色 | **部分 PASS（口径未定）** |
| 笔触保留 | B1 厚笔触、手绘法线 | 4 档代码级存在；50% 下无实测 | **NOT ASSESSED** |
| PBR 响应 | B2 手绘贴图 + 压平 AO | 8 通道齐；统计量与体积口径冲突；HY3D 仅 baseColor | **部分 PASS / 口径冲突** |
| 缩略识别 | B2 小尺寸可读 | 零验收产物；概念图六面 2/2/3/3/1/1 | **NOT ASSESSED** |

---

## 三、样件验收清单（样件 = `shop-repair`，须 55/25 重出后逐条留回执）

> 判定只认三样：**命令 + 输出 + 图片 sha256**。无输出写 NOT ASSESSED，不写 PASS。

| ID | 检查项 | 判据（数值） | 当前状态（实测） | 回执要求 |
|---|---|---|---|---|
| A0 | 身份与来源 | 有 WorkId/Version/Digest/生成器版本/seed/recipe；候选不得冒充资产 | 旧套件无 cameraDigest；概念图 provenance 全 `NOT ASSESSED` | 路径 + sha256 + 生成命令 |
| A1 | 机位 | `pitchDeg=55`、`yawDeg=25`、`|pitch−55|≤4`、`|yaw−25|≤4`、`fitError≤0.36`、`cameraDigest=sha256:db601ffa…`，并记 `tol`、工具版本、图片 sha256 | **FAIL**（旧件 60/0、无 digest） | `silicon_camera_check.py --tol 4 --json` 输出 |
| A2 | 8 通道同源 | `beauty/albedo/normal/depth/mask/material/emissive/ao` 8/8 齐；同 1152²、同 `originPx`、同 cameraDigest | 通道 8/8 PASS；digest 0/16 FAIL | 8 个 PNG sha256 + `.gb.json` |
| A3 | 色数 | 全局角色 48–64、像素色 96–256、每角色 3–5 档；**先声明判据是全局还是单件**；≥95% 非透明像素落在 192 基色 ±5% 带内 | 全局 192 PASS；同源带内 16/16 PASS；单件 16–85 色，口径未定 | 唯一 RGB 计数 + 带内占比 |
| A4 | 无烘焙光 | albedo 无投影/AO/朝向明暗；`maxBakedLightContrast≤0.3`，**统计量定为 p95**（提案，须先标定）；同时报 max 备查 | 诊断 p95 0.2566 / max 0.7107；口径未定 | 公式 + 采样数 + p50/p95/max |
| A5 | 50% 缩略 | 1152²→576²；alpha 掩膜 IoU≥0.9（沿用既有 `minIoU`）；记忆钩 ≥1 且可指认；评审签名 | **NOT ASSESSED**（零产物） | 两张图 sha256 + IoU + 签名 |
| A6 | 256² | Lanczos 缩至 256²；唯一 RGB ≤256；alpha 羽化 ≤2px；第一落点 ROI=门洞内维修台（人工 5 人，≥4 人一致） | **NOT ASSESSED** | 256² PNG + 落点命中数/5 |
| A7 | 六面批判 | 构图/光/色/材质/表演/叙事各 0–5 独立记分，不合并；本轮硬缺陷清单：夹爪空载、地面橙条、三处同级焦点、bay_core<35/255 占比>0 | 概念图 2/2/3/3/1/1；二版仍夹爪空载+橙条 | 逐面分 + 缺陷一句 + 改法 + 验法 |
| A8 | 体积 | 单通道 PNG ≤4,194,304 B（**先定文件字节还是解压内存**）或明写压缩分档 | A 轨 5,625–38,338 B PASS；概念图未压缩 9.00 MiB FAIL / PNG 3.25 MB PASS | `Get-Item` 字节数 + 口径声明 |
| A9 | 负控 | 至少一个**应被拒**样件（如喷笔渐变+烘焙光的二版概念图）在同一门下判 FAIL；否则门不算验过 | 无负控记录 | 负控文件名 + FAIL 输出 |

**门控原则（gate-rigor）**：A1/A3/A4/A8 的口径冲突未解决前，相关项不得进判决，只出报告；任何新阈值须先用 16 套件正样本 + 二版概念图负样本跑出 p10/p50/p90 并写进本件后才生效。

---

## 四、下轮美术迭代优先级

| 优先 | 动作 | 完成判据（可机检） | 依赖 / 不做什么 |
|---|---|---|---|
| **P0-1** | 统一机位元数据口径 | schema L66–67 改 55/25；16 套件重烘或明确标记 legacy；`camera-sheet` 56/40/-12 与 55/25 二选一；新样件 A1 PASS | D22 R5 deferred 需 CEO 裁决；**不改 55/25 本身**（D24 第 1 条） |
| **P0-2** | 消除四个假绿口径 | `pixelColors` 全局/单件、`maxBakedLightContrast` max/p95、G4 文件/内存、`signalCyan` 与旧 Reject Checklist"禁青"冲突，四项各写一处唯一判据 | 旧 Reject Checklist 的"禁青/禁渐变"已被 D24 限定，`style.json.paletteRoles.signalCyan #6FD3D6` 是新正典，不能并存 |
| **P0-3** | 建缩略验收与负控 | A5/A6 跑通；正样本 16 套件、负样本二版概念图；阈值标定后写入 pin（101→>101）并过 `mutation-test`（现 13/13） | 无标定不判决；不新增"美学分"进机器门 |
| **P1-1** | `shop-repair` 55/25 重出样件 | A1–A6 全有输出；8 通道 + cameraDigest + 4 档笔触 + 无烘焙光 | 只重出单件，不启动 16 套件全量重烘（D22） |
| **P1-2** | 通道链贯通 | ComfyUI 路线 depth/normal 预处理器不再挂住；190 色收敛到角色化 48–64；若仍挂住保持 NOT ASSESSED | 不把 B/C 轨候选登记为 Work |
| **P2-1** | PBR 支线归一 | HY3D/Blender 产出归一到 1 单位=1 米、0.25 m 体素、footprint 4 m；补 normal/roughness/metal/AO 五图 | HY3D 已耗 1200 积分；任何新增 >500 积分须 CEO 确认 |
| **P2-2** | 表演/叙事锚点 | 夹爪夹住 30–50px@1536 工件；3 个空挂槽；20–30px 引导线；雨棚净高 ≥165px@1536；256² 第一落点命中 ≥4/5 | 对应 A7 硬缺陷，逐条复测 |
| **P3** | 六面分收敛 | 概念图基线 2/2/3/3/1/1 逐面提升，每面带"改成什么→怎么验"；不合并总分 | 审美判负不得被技术闸 PASS 覆盖 |

---

## 五、能力边界 / 失效条件（本件判不了什么）

1. **机器判不了"世界级"**：本件只判一致性、渠道完整、数值达标、缩略形状与人工锚点是否留证；笔触美感、色彩情绪、"像不像欧美 3A 工作室"交 art-critique 六面人工席。
2. **不适用项**：概念图不是 Work/交付件，不适用 8 通道与 G4；HY3D/Blender 属 3D/PBR 支线，不适用精灵 8 通道口径；`camera-sheet` 是机位对照，不是缩略验收。
3. **失效条件**（任一成立即停，回到 NOT ASSESSED）：新样件两轮仍 `|pitch−55|>4` 或 `|yaw−25|>4` 或 `fitError>0.36`；新增风格门未进 pin 或变异测试下仍 PASS；50%/256² 丢剪影或记忆钩；>500 积分未确认；产物无命令/输出/digest 路径。
4. **证据冲突未消**：参考图 63/26 vs 31.33/44.18；概念图 23,678 vs 二版 24,858 vs ComfyUI 190 vs `ART-PIPELINE` 55；60/0 vs 55/25 vs 56/-12；4 MB 文件 vs 9 MiB 内存。以上均按冲突如实保留，不取其一当通过结论。

---

## 六、复算入口（本轮只用只读命令）

```
# 机位实测 JSON（既有）
Get-Content K:\Fluxgroup\.codely-cli\tmp\camera-check.json -Encoding UTF8 -Raw
Get-Content K:\Fluxgroup\.codely-cli\tmp\qa-audit-20261205\ugc\assets\voxel\camera\camera-sheets.json -Encoding UTF8 -Raw

# 16 套件机位/digest 统计（新测）
Get-ChildItem K:\Fluxgroup\FluxGroup\world\ugc\assets\voxel\kits16\*.gb.json |
  ForEach-Object { Get-Content $_.FullName -Raw | ConvertFrom-Json } |
  Group-Object pitchDeg,yawDeg   # 结果：60/0 ×16；cameraDigest 非空 0

# 单件色数（新测）
python -c "from PIL import Image; from collections import Counter; \
 im=Image.open(r'...\shop-repair-p60-x96.albedo.png').convert('RGB'); print(len(set(im.getdata())))"
# 结果 85；16 件 min16 / max85 / median35.5

# 同源色带（新测）：node 导入 palette.mjs 的 PIXEL_COLORS（192 色），
# 逐色匹配 ±5%（或 ≤10/255）——16/16 件全部落在带内

# albedo↔beauty 亮度差诊断（新测，非官方门）
# |L_albedo-L_beauty|/255, L=0.299R+0.587G+0.114B, 隔行 n=209304
# mean .0636 / p50 0 / p95 .2566 / max .7107 / >.3 = 3.26%

# 官方闸（本轮未改）
cd K:\Fluxgroup\FluxGroup\world\ugc
node tools\verify-pin.mjs ; node tools\judge.mjs --json --level unit
python K:\Fluxgroup\FluxGroup\silicon-earth\tools\art_world_check.py --json
node tools\asset-check.mjs samples\repair-shop\assets.json
```

---

生成：2026-12-06 · W4 美术标杆席（job 16）· 只研究与写报告；未改代码/工具/契约/其他文件。
