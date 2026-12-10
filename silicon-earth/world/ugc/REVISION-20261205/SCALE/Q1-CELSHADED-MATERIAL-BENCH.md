# Q1 三渲二材质工艺基准 × 体素通道约束重绘研究报告

> 日期：2026-12-06 · 性质：**纯研究报告，不改代码、不改契约**
> 委托背景：现有体素资产"材质 / 模型细节太烂"，需判断两条路线——(A) 参考公认三渲二（cel-shaded / anime-styled 3D）标杆工艺做程序化提质；(B) 用体素通道图 + 材质区域遮罩驱动 AI 受约束重绘。
> 判据来源：公开技术资料（GDC / 开发者访谈 / 社区逆向 / 论文）+ 本地四份正身文件（`voxel-render2.mjs`、`palette.mjs`、`UGC-ASSET-FRAMEWORK-v1.md`、`WORLD-CLASS-BARS-v1.md`）与 `style.json`。
> **数字分级**：本文 `[事实]` = 公开资料可查；`[本地]` = 本地文件实测 / 配置；`[建议初值]` = 需 A/B 验证的起点，**不是门槛**（立闸前须过 gate-rigor 六问）。

---

## 0. 执行摘要（先看结论）

1. **标杆共同的工艺不是"更多细节"，而是"更受控的少数细节"**：2–4 个色阶 + 1 条受控高光带 + 1 px 级描边 + 按材质分区的贴图通道 + **手工修过的法线**。`[事实]`
2. **我们缺的不是 AI，而是"可约束的通道"**：本地已有 8 通道像素对齐底图，但 `mask` 只是覆盖率（非语义分区）、`material` 是灰度序号×9（相邻档只差 9，AI 插值会跨区）、`normal` 只有 4 个轴对齐面（无微法线）。这三点不补，AI 重绘必然油腻 + 几何漂移。
3. **可行性结论**：G3 是 go/no-go。框架自记"深度 ControlNet 贴合度只有 0.63" `[本地]`，单靠 depth 不够；应改走 **mask(区域) + segmentation(material) 双硬约束 + depth 中约束 + normal/albedo 软参考** 的多控制组合，并把 8 通道拆成"程序化锁定层 / AI 可绘层"两类。
4. **细节归属裁决**：几何、原点行、机位、材质语义、AO、深度、自发光区域、色板角色 **必须程序化**；笔触方向、色阶内的色差、边缘磨损形态、尘埃斑点、可辨识记忆钩 **可交给 AI**，但只能在材质区域内、且不改剪影。

---

## 1. 六个三渲二 / NPR 标杆的可量化工艺

选择理由：只取"有公开技术实现细节、且对 2.5D 固定机位资产有可迁移价值"的标杆。Hades / Palia 偏手绘水彩而非 cel-shaded，排除。

| 标杆 | 色阶 / 明暗带 | 高光带 | 描边 | 材质分区 | 贴图密度 | 法线使用 | 磨损 / 笔触保留 |
|---|---|---|---|---|---|---|---|
| **开放世界二次元游戏 Open-world Anime Game Impact**（miHoYo） | N·L 经 `smoothstep(0, 0.1)`，**刻意不做极硬边**；亮/暗两档 lerp 着色，另加一次偏移 N·L 的"外部小阴影"，过渡更硬、颜色不同 `[事实]`；人工 SSS：亮侧黄梯度、暗侧红梯度，每角色一张 Color Ramp `[事实]` | 头发高光**画进贴图再当 specular mask** 用；各向异性头发按 Schlick Fresnel 近似；`_SpecularColor/_Shininess/_SpecMulti`、金属 matcap `[事实]` | 实体倒壳（Solidify/负厚度 + 反面剔除），**按材质给描边染色**；另有后处理 Sobel 读 Depth+Normal 提边；面部靠改深度值压掉描边 `[事实]` | 打包阴影渐变图 `256×20`（一行一个材质区）、Lightmap 定"哪里受阴影"、FaceMap R/G 分别管 0–180°/180–360° 脸部阴影；金属图、顶点色 AO 开关 `[事实]` | 每个角色按 body/hair/face 拆独立 color + lightmap + shadow ramp + metal 组 `[事实]`；世界共享 toon01–toon10 ramp `[事实]` | 法线进入 N·L 和法线场景纹理（描边后处理）；有 normal map 参与 metallic `[事实]` | 高光形状和脸部阴影形状是**画出来的**，不是算出来的；这是"手绘意图"抗 AI 味的核心 `[事实]` |
| **崩坏：星穹铁道 HSR**（miHoYo） | 与米哈游同族 cel shading；画质降档会**同时降 texture 分辨率并简化 cell shading**（阴影/高光被简化）`[事实]` | 由 LightMap/Diffuse 的 alpha 与材质选择驱动 `[事实]` | 顶点色 `COLOR`(Face Corner, Byte Color) 的 **alpha 决定描边宽度**；法线决定描边壳；`Z Offset ≈ -1e-5 ~ -1e-4` 治描边抖动 `[事实]` | 着色器拆 Body / Body(Transparent) / EyeShadow / Face / FaceMask / Hair；**Diffuse alpha 标发光、LightMap alpha 选材质**、StockingMap 独立 `[事实]` | `TEXCOORD.xy` 贴图 UV，`TEXCOORD1.xy` 保留原值不动 `[事实]` | 法线参与光照与描边壳；阴影痤疮用 `Depth Bias/Normal Bias ≈ -0.01` 同量级修正 `[事实]` | 画质档位把"细节"定义在**贴图与 cell 复杂度**上，而非堆几何 `[事实]` |
| **Guilty Gear Xrd / -STRIVE-**（Arc System Works） | 把 cel shading 拆成**三个可控量：阈值 / 光向量 / 法线向量**；step 函数定明暗，基准阈值 90°，每角色独立 `[事实]`；Strive 用"即使夸张姿势也不易视觉崩"的计算做渐变，消除单调 `[事实]` | 按部位**强制控制**手、腿、武器的明暗与受光 `[事实]` | 传统 inverted hull：沿法线外扩第二层暗色多边形；面部另做遮罩 `[事实]` | 用**顶点法线 / 顶点色 / UV 存数据**以维持极近特写的高分辨率；GG Strive 工作流额外加纹理槽，顶点色 0–1 驱动效果 `[事实]` | 从 480p 2D 精灵改造到 1080p 3D 模型，仍按"高分辨率"目标存数据 `[事实]` | **法线是头号难点**："最小的法线不一致在 cel shading 下都会变成明显瑕疵"；自动算法结果常不符美术意图，需手工修 `[事实]` | 面部有"纵向 / 多方向"两张阴影遮罩贴图；smear frame、有限动画、2D 分镜驱动 3D——**手绘意图优先于物理正确** `[事实]` |
| **探索冒险游戏 旷野之息 / 王国之泪**（Japanese Game Company） | 延迟渲染里按**9 种材质类型**逐像素决定是否套 cel shading；**地形不 cel，角色 cel** `[事实]` | 法线图参与部分高光 `[事实]` | 描边 / 明暗线被**烘进 AO 图，作为会对光反应的纹理** `[事实]` | 材质号在延迟阶段决定后半程是否做 cel（昂贵步骤只在可见像素上做）`[事实]` | 卡通色洗 + 较写实比例，靠材质分类而非全域卡通 `[事实]` | 局部肌肉等用 normal map 出 spec，其余靠 AO/光照引擎 `[事实]` | "AO 图里放卡通阴影与线"= **把笔触当数据通道**，正是我们 region mask 的近亲 `[事实]` |
| **Hi-Fi RUSH**（Tango Gameworks, GDC 2024） | **全场景**（角色 + 环境）延后式 toon；comic shader / toon light / 动态+静态阴影图 / light probe GI 全部进后处理 volume `[事实]` | 静态阴影图 + 动态阴影图双策略 `[事实]` | comic shader 统一风格化 `[事实]` | 脸部阴影：用纹理"抬高/压低"形状，结合**顶点法线 + threshold map**；烘焙光照与纹理烘焙之间**留一道美术直觉调整步** `[事实]` | 原生分辨率 60fps 前提下的材质预算 `[事实]` | 顶点法线**直接参与**阈值着色 `[事实]` | "美术中间调整步"是人为保笔触意图的制度设计 `[事实]` |
| **Team Fortress 2**（Valve, NPAR 2007） | 用 **1D ramp 纹理**采样 N·L 当 UV，每角色手绘 ramp；可连色相一起变（暖高光 / 冷阴影）`[事实]` | 独立 rim：`ambient cube × 美术遮罩 kr × Fresnel × max(n·u,0)`，只对朝上面法线生效 `[事实]` | 靠明暗分区与轮廓造型，非粗黑描边 `[事实]` | 手绘 albedo 为主，抽象化设计 `[事实]` | 早期真水彩画布扫描；后期照片参考 + 滤镜 + 数字笔刷；**抽象手绘在放大时比照片素材更耐看、无照片伪影** `[事实]` | 高频几何/贴图细节会压过关卡构图与玩法可读性，故主动限制 `[事实]` | **笔触被当作"触觉品质"明确保留**，且证明"少而有意"优于"多而杂" `[事实]` |

### 1.1 从标杆抽出的 7 条可执行规律

1. **色阶不是越多越高级**：2–4 档（`Hi-Fi RUSH`/通用 NPR）与开放世界二次元游戏 `smoothstep(0,0.1)` 的软边，说明"边界受控"比"档数多"重要。我们 style.json 已有 3–5 笔触档 `[本地]`，方向正确。
2. **高光是"贴图形状"而非"光照结果"**：开放世界二次元游戏头发 shine、TF2 ramp、HSR diffuse alpha，一致指向"高光必须能被材质区域遮罩定位"。
3. **描边按材质分区、按部位豁免**：开放世界二次元游戏面部压深度、GG 面部遮罩——**描边不是全局一条后处理就完事**。
4. **法线必须手工意图化**：GG 明确说法线自动计算会毁 cel shading。我们 `normal` 只有 4 个面法线（见 §3.2），恰是"意图明确但精度不足"。
5. **材质号是延迟渲染的开关**：BotW 9 种材质、HSR LightMap.alpha 选材质——**材质分区是 cel 流程的骨架，不是附属图**。
6. **笔触要抗放大**：TF2 结论直接支持我们"50% 缩略仍读得出笔触"的门槛 `[本地]`。
7. **美术中间调整步不可省**：Hi-Fi RUSH 在光照烘焙与贴图烘焙间留人工调整——对应我们 G3 之后的风格定稿纪律 `[本地]`。

---

## 2. 本地现状核对（读文件所得，作为所有建议的地基）

| 项 | 实测 | 含义 |
|---|---|---|
| 机位 | 正交 / pitch 55° / yaw 25° / ortho13 / digest `sha256:db60…` / 96 px·m⁻¹ / 12 m 画幅 = 1152² `[本地]` | 12m 画幅；`yaw` 只是声明，真实光线投射在 `render3.mjs` `[本地]` |
| 8 通道 | `beauty, albedo, normal, depth, mask, material, emissive, ao`，同源同矩形、2× 超采样后最近邻取材质/面/笔触 `[本地]` | 可作为多条件控制的输入；但通道语义需补齐（见下） |
| `albedo` | `brushColor × jit`，**无 AO / 无面明暗 / 无时刻光** `[本地]` | 已满足 "颜色图不带光"，G3 的 `bakedLightContrast ≤0.3` 有地基 `[本地]` |
| `beauty` | albedo × FACE_SHADE × AO_SHADE × jit + 接触阴影 + 1px 暗描边(×0.5) + 1px 亮边(×1.14) `[本地]` | **仅预览，不可当 AI 输入颜色条件**，否则把 AO/面明暗烘回 albedo |
| `normal` | 4 个轴对齐值：top `(128,255,128)`、front `(128,128,0)`、left `(0,128,128)`、right `(255,128,128)` `[本地]` | 语义干净、无微法线；适合硬约束，不适合当"细节来源" |
| `material` | 灰度 = `matId × 9`，28 个材质键 `[本地]` | 相邻材质灰度只差 9 → 双线性/扩散插值会跨区混材质 |
| `mask` | `[255,255,255,alpha]`，alpha = 覆盖率 `[本地]` | **只是覆盖遮罩，不是语义分区**；`G2 边界洁净 ≥0.995` 靠它 `[本地]` |
| `emissive` | 仅 `EMISSIVE` 集合内的材质输出颜色，其余为 0 `[本地]` | 天然是"发光区域遮罩"，可当 AI 禁用/保留区 |
| `ao` | 4 档 `[1.0, 0.78, 0.60, 0.46]` × 255 `[本地]` | 引擎侧再算光，**AI 不得把它画进 albedo** |
| 调色板 | 9 家族 → 48 角色 × 4 笔触档 = 192 色；`BRUSH_LEVELS=[0.84,0.95,1.06,1.17]`；digest 可追 `[本地]` | 与 style.json `pixelColors.target=192` 完全对齐 `[本地]` |
| 门槛 | `minIoU 0.9`、`bakedLightContrast p95 ≤0.3`、`alphaFeather ≤2px`、`≤4MB/件` `[本地]` | 已有硬闸，新增判据应挂在这些旁边而非另立 |
| 已知风险 | 框架自记"深度 ControlNet 贴合度 0.63"；"去光靠启发式"；8bit 深度约 4cm/档 `[本地]` | 单 depth 条件不可行；必须多条件 + 区域遮罩 |

> ⚠️ **文档冲突（本次只报告、不修）**：`UGC-ASSET-FRAMEWORK-v1.md` §一与 §八写"正交 60°"，而 `style.json` / `voxel-render2.mjs` / `WORLD-CLASS-BARS-v1.md` 均为 **55°/25°/ortho13**。契约与实现不一致，后续任何 AI 条件都必须绑定 `cameraDigest`，不能绑文档文字。

---

## 3. ① 体素 8 通道 → ControlNet 条件 / 区域遮罩映射

### 3.1 总原则

- **硬条件**（决定几何/位置，AI 不得改）：`mask` → inpaint/segmentation；`material` → segmentation；`depth` → depth。
- **软条件**（决定风格/表面，权重低）：`normal` → normal map；`albedo` → color/tile 参考。
- **只进引擎、不进 AI**：`ao`（防二次烘焙）、`emissive`（当禁区/保留区遮罩，不当颜色条件）、`beauty`（绝不输入，含预览光）。
- 多条件组合时按 HuggingFace 多 ControlNet 规范：**控制图全部 resize 到管线尺寸、逐条件设 `controlnet_conditioning_scale`、重叠区域互相遮罩** `[事实]`。区域门控可参照 Z-Image 的 ImpactSwitch 模式：**遮罩内走 ControlNet 引导，遮罩外保留原图** `[事实]`；Qwen-Image 2.1 Fun ControlNet Union 用 129 通道把 control latents + keep-mask + masked-image 塞进同一分支，可在一次调用里同时做控制与局部重绘 `[事实]`。

### 3.2 逐通道映射表

| 通道 | 推荐 ControlNet 类型 | 预处理 | 建议起始权重 `[建议初值]` | 角色 | 注意 |
|---|---|---|---|---|---|
| `mask` | **Inpaint / Segmentation**（首选） | alpha 二值化；2px 内缩得"安全内区"，原 alpha 作"边界区" | 1.0（硬） | 锁定剪影与覆盖率；G2/G3 的 IoU 基准 | 当前只有覆盖率，语义分区需从 material 派生（§4） |
| `material` | **Segmentation**（色相编码后） | 序号×9 灰度 → 大色距伪彩；最近邻缩放，**禁止双线性** | 1.0（硬） | 锁"哪块是金属/木/玻璃" | 灰度相邻差 9 必混区，必须重编码 |
| `depth` | Depth | 直接用 8bit；高楼场景优先 16bit 或竖向分段 | 0.8–1.2（中硬） | 前后遮挡/体积 | 已知 0.63 贴合度，单独不可信；与 mask 联合 |
| `normal` | Normal Map | 4 轴值直接用；可选择性补"微法线"但不得改面朝向 | 0.4–0.7（软） | 顶/立面分级，防止 AI 画出假斜面 | 只允许 4 类法线，多一类即几何漂移 |
| `albedo` | Color / Tile（低权）或仅作 palette reference | 保持无光；不加任何 shading | 0.2–0.4（软） | 把 192 色 / 4 笔触档带进去 | 权重过高会把"平色"锁死，笔触出不来 |
| `ao` | **不进 ControlNet**；仅作后期校验/引擎通道 | — | 0 | 防止 AI 把阴影画进 albedo | 若作参考，≤0.1 且只作"哪里该暗"的弱提示 |
| `emissive` | Inpaint **保留/禁用区**；或二值 Seg | 非 0 区域 = 发光区 | 0（颜色）；1.0（遮罩） | 只允许 EMISSIVE 材质发光 | 防止 AI 全图乱加霓虹/灯光 |
| `beauty` | **禁止输入** | — | — | 仅人眼预览 | 含接触阴影+描边+亮边，输入=烘焙光回灌 |

### 3.3 推荐执行顺序（受约束重绘流水线）

1. A–B 段照旧出 8 通道草模底图（G1 已过，确定性可复算）`[本地]`。
2. 由 `material` 生成**语义分区伪彩图**与**逐材质区域二值 mask**（§4），由 `mask` alpha 生成 inpaint 内区/边界区。
3. 组多条件：inpaint(mask) + segmentation(material) 双硬；depth 中；normal + albedo 软。按区域门控，让不同材质区带不同 prompt 段（如"chipped enamel / brush drag" vs "weathered concrete / dust in joints"）。
4. 产出后**程序化回写**：8 通道中的 depth / normal / ao / emissive / material / mask 一律用原草模版本覆盖，只保留 AI 的 albedo（+ 必要时它派生的 roughness）。**这是防几何漂移的硬手段**——AI 永远拿不到写几何的权利。
5. 过 G2（边界洁净 ≥0.995 / 单物体 / 最大块 ≥0.98）→ G3（IoU ≥0.90、自带光影 ≤0.3）→ 新增 §5 判据 → G4 预算。

---

## 4. ② 材质区域 mask 的编码建议

### 4.1 现状问题

- 现编码 `bm × 9`，28 个材质 → 0…243；8bit 单通道 `[本地]`。扩散模型的下采样/上采样与 VAE 潜在空间都是**连续插值**，相邻 ID 只差 9/255 ≈ 3.5%，必然在边界产生"介于金属与木"的中间材质 = AI 油腻 + 语义漂移。
- 现有 `mask` 通道是覆盖率，不带语义；无法做"只重绘金属区、木区保持"的区域 prompt。

### 4.2 建议编码（三层，互不替代）

**Layer A — 引擎 ID 图（保持不动）**
`material.png` 灰度仍为 `matId × 9`，供引擎与打包器读；`PALETTE_DIGEST` 继续追来源。稳定压倒一切。

**Layer B — AI 条件用伪彩语义图（新增，独立文件）**
- 按**材质家族**分 8–12 组（对齐 style.json `at most 12 materials per asset` `[本地]`），每组分配**色相间距 ≥30°** 的高辨识色，明度统一（避免 AI 把明度当明暗带）。
- **最近邻重采样**，ID 图不模糊；边界处允许 1px 过渡带单独标为"边界类"。
-  rename 建议：`{id}-semseg.png`，写入 `.gb.json` 的 `channels` 表与 digest。

**Layer C — 逐区域二值 mask（新增，按族一张）**
- `{id}-region-<family>.png`：区域内 255、外 0；**内缩 2px** 得"安全内区"（AI 可自由绘），原区域减安全区得"边界区"（AI 只可微调颜色、不可改形）。
- 通道预算：12 族 ≤12 张 1bit/8bit mask，配合 style.json `≤4MB/件` 需评估压缩分档 `[本地]`；可先只给"高频出错的 4 族"（metal / wood / glass / sign-lamp）出 mask。

### 4.3 通道内语义细分（可选，Layer A 的增强）

在保持 `material` 灰度不变的前提下，额外一张 `props.png` RGBA：

| 通道 | 语义 | 编码 |
|---|---|---|
| R | 材质族 coarse ID | `familyId × 16`（0–240），大间距 |
| G | 子型 / 表面处理 | 0=原色、64=磨损边、128=积尘、192=湿/反光 |
| B | 材质属性位 | bit0 wet、bit1 snow、bit2 flammable、bit3 rough（对齐框架 `materialProps` `[本地]`） |
| A | 覆盖 | 与 mask alpha 同源 |

> 这套编码对应 BotW 的"9 种材质号决定后续 shading" `[事实]` 与 HSR 的"LightMap alpha 选材质 / Diffuse alpha 标发光" `[事实]`——**把材质当控制开关，而不是当颜色**。

### 4.4 判别规则（何时必须重编码）

- 若任意两材质的 ID 灰度差 < 16 → 必须上 Layer B；
- 若一次重绘只许改某族 → 必须上 Layer C；
- 若 AI 出现"跨材质渐变"（金属渐变到布）→ 检查 B/C 是否被插值模糊。

---

## 5. ③ 避免"AI 油腻 / 几何漂移"的负面词与验收判据

### 5.1 术语定义（先定义才能立闸）

- **油腻**：albedo 自带高光/渐变/空气刷/塑料蜡感；材质分区被插值糊掉；全图统一 gloss；出现非 EMISSIVE 区域的辉光；颜色溢出 192 色板。
- **几何漂移**：剪影超草模容差；原点行/占地变化；出现第二个物体；面朝向从 4 轴变成任意角；材质区错位；描边断开/双线。

### 5.2 负面词（分组，避免堆 40 个互相打架的词）

公开资料一致指出：不要塞一堆冲突负面词，要精确打击致因 `[事实]`；albedo 提示词里出现"光影/glossy/dramatic light"会把光烘进底色，是生产失败首因 `[事实]`。

```
# A 油腻/塑料（针对扩散模型默认"美化"倾向）
plastic, waxy, airbrushed, beauty filter, over-smoothed, glossy, oily sheen,
specular gradient in base color, baked shadow, baked highlight, contact shadow,
HDR bloom, octane render, 3d render, CGI, photorealistic, oversaturated

# B 几何漂移/结构
perspective distortion, fisheye, multiple objects, extra parts, floating pieces,
altered silhouette, shifted anchor, skewed grid, warped edges, new protrusion,
jittered outline, double outline, broken contour

# C 分区/语义漂移
cross-material gradient, blended materials, wrong material region, random glow,
unlit emissive, neon, text, letters, watermark, logo, signature, people, animals

# D 笔触丢失
flat vector, pure flat colour, no brush texture, smooth fill, micro-photo detail,
photo artifacts, noise grain
```

> 与现有 `style.json.negative` 对齐并补 B/C/D 三组；**保留** `heavy black outline` 负面——我们要的是"暗青色阴影块、不是纯黑描边" `[本地]`。

### 5.3 验收判据（在既有 G2/G3 旁边新增，标 `[建议初值]` 待 A/B）

| 维度 | 判据 | 依据 / 来源 |
|---|---|---|
| 剪影几何 | AI albedo 的 alpha 与草模 `mask` IoU ≥0.90；**原点行偏移 ≤0 px**；占地变化 ≤1 体素 | 框架 G3 `[本地]`；WORLD-CLASS-BARS `[本地]` |
| 自带光影 | `p95 |L_albedo − L_beauty|/255 ≤ 0.3`（现有公式直接复用） | style.json gates `[本地]` |
| alpha 羽化 | ≤2 px | style.json gates `[本地]` |
| 材质分区 | 每材质族分类一致率 ≥0.95（AI 输出 vs `material` 重编码）；跨区渐变像素占比 ≤1% | `[建议初值]`；对应 HSR/BotW 的材质开关思想 `[事实]` |
| 色阶受控 | 单材质区内 albedo 亮度直方图**主平台数 3–5**（不许出现连续长尾） | style.json `3–5 value ramps` `[本地]`；NPR 2–4 色阶 `[事实]` |
| 笔触存活 | 50% 缩略后边缘能量保留 ≥0.7；每资产 ≤96 色、全局 ≤256 | WORLD-CLASS-BARS `[本地]` |
| 描边 | 1 px 轮廓连续、无双线；面部/玻璃区按材质豁免（对齐开放世界二次元游戏面部压深度） | `[事实]` + `[建议初值]` |
| 发光 | 非 EMISSIVE 材质区发光像素 = 0 | `[本地]` EMISSIVE 集合 |
| 预算 | 单件 ≤4 MB（源 PNG） | style.json gates `[本地]` |

> 这些阈值**不是已经立好的闸**：按 gate-rigor 要求，定稿前须补标定依据、负控样本、失效条件与 A/B 记录；当前一律视为候选。

---

## 6. ④ 细节归属：程序化保留 vs 交给 AI

### 6.1 必须程序化（几何真相 / 引擎真相）

| 类别 | 项目 | 理由 |
|---|---|---|
| 几何 | 占地、体素数、原点行 `originPx`、part 层级与 sortKey、LOD、破损碎块 | 框架："几何以草模为准" `[本地]` |
| 相机 | 正交 55/25、96 px/m、12m 画幅、`cameraDigest` | 唯一机位是不可破坏前提 `[本地]` |
| 通道 | depth、normal(4 轴)、material ID、mask alpha、ao(4 档)、emissive 区域 | 引擎重打光/投影/雨湿/积雪全靠它们；AI 写这些 = 双重光照 |
| 语义 | 材质键 → 颜色角色映射、48 角色 ×4 笔触档、`PALETTE_DIGEST` | 可复算、可追溯、可回滚 `[本地]` |
| 来源 | contentHash / recipe@hash / namespace / lineage / license | 框架身份证不可变 `[本地]` |
| 季节/风/破损 | 预烘变体、swayMask、damage states | 玩家机不做运行时 AI `[本地]` |

### 6.2 可交给 AI（外观真相，限区域内）

- **笔触方向 / 笔刷拖拽**：磨损边漆、帆布折缝的 impasto、混凝土接缝的草屑——style.json materials 里已列 `[本地]`，TF2 证明手绘笔触抗放大 `[事实]`。
- **色阶内的色差**：在 4 个 brush level 之间做确定性 + AI 混合，但不得新增第 5 档以外的亮度平台。
- **高光形状**：头发 shine / 招牌反光形状可在 emissive/材质区内绘，但**必须能被材质遮罩定位**（开放世界二次元游戏做法 `[事实]`）。
- **微装饰**：铆钉暗示、灰尘斑点、边缘缺口——**不得越出材质区域、不得改剪影**。
- **非结构性附属**：屋檐、招牌等容差内 protrusion；框架允许"保留外观、底图从最近草模像素外推、不硬裁" `[本地]`。
- **一个可读记忆钩**：style.json `detailDensity` 要求 `[本地]`，AI 在此发挥最划算。

### 6.3 硬边界（AI 不得越）

1. 不改机位 / 投影 / 原点 / 占地。
2. 不改材质语义与 ID 图。
3. 不把光 / 阴影 / AO 画进 albedo（去光在 G3，风格定稿在 G3 之后）`[本地]`。
4. 不生成新颜色超出 192 色板 / 单件 96 色。
5. 不生成文字、logo、人物、第二个物体（现有 negative 已列 `[本地]`）。
6. 不生成非 EMISSIVE 发光。

---

## 7. 路线裁决建议（不改代码前提下）

1. **先补通道，再谈重绘**：`mask` 语义化 + `material` 大色距重编码 + `props.png`，是 B 路线的前置条件；没有它们，AI 只能在"猜"里漂移。
2. **走"程序化回写"而非"AI 全通道生成"**：AI 只交 albedo，其余 7 通道用草模覆盖。`G3 的 go/no-go` 保持 `[本地]`。
3. **A/B 优先验证组合**：先跑 2 件资产 × 2 种子，对比 (a) depth-only、(b) mask+seg+depth、(c) +normal/albedo 软条件，用 §5 判据打分，再决定配方。框架要求"一次只换一个变量" `[本地]`。
4. **风格锚**：开放世界二次元游戏式"软阈值 0.1 + 贴图高光遮罩 + 按材质染色描边"是最贴近我们 `animeCream/oxideTeal` 色板与"暗青阴影块、非黑描边"的参考 `[本地]`+`[事实]`；GG 的法线纪律用于守住 4 轴法线不漂移。
5. **未解项仍需实验**：去光 LoRA、16bit 深度、通道分档内存、HSR 式 alpha 材质选择如何映射到我们 8 通道——本次只登记，不裁决。

---

## 8. 参考来源

**公开资料**
- Open-world Anime Game NPR 复刻与 A-SSS / 描边：https://www.bjayers.com/blog/9oOD/blender-npr-recreating-the-genshin-impact-shader
- 开放世界二次元游戏角色着色器分解（Unity URP，含 smoothstep 0.1 / 面阴影通道 / 后处理描边）：https://juejin.cn/post/7206577654933569596
- 开放世界二次元游戏打包阴影渐变图 256×20 / ramp 行：https://esposter.com/subsidiaries/cph4/docs/genshin/characters/shading
- GG Xrd GDC 演讲报道（480p→1080p、kill everything 3D）：https://www.polygon.com/2015/5/26/8663003/guilty-gear-xrd-cel-shading-making-of
- Arc System Works 三要素 / 顶点属性存数据 / 手修法线（视频章节稿）：https://www.youtube.com/watch?v=c2xJRZxymCc
- GG Strive 按部位强制控制明暗：https://www.unrealengine.com/developer-interviews/how-guilty-gear--strive--hits-an-ultra-combo-with-groundbreaking-visuals-and-gameplay
- HSR UV / 顶点色 alpha 描边宽度 / Diffuse alpha 发光 / LightMap alpha 选材质：https://wiki.divineskins.gg/en/subsidiaries/cph4/docs/honkai-star-rail/models/uvs-and-vertex-colors
- HSR NPR Shader 文档（Z Offset / Depth Bias）：https://srshader.stalomeow.com/v2.10/character/material
- BotW 9 材质类型 / AO 图里放卡通阴影：https://setsideb.com/breath-of-the-wild-cel-shading-break-glitch
- Hi-Fi RUSH GDC 2024 延后式 toon / 面部阴影 threshold map / 美术调整步：https://gdcvault.com/play/1034251/3D-Toon-Rendering-in-Hi
- TF2 Illustrative Rendering 论文（手绘笔触 / ramp / rim 遮罩 / 主动限制高频）：https://cdn.fastly.steamstatic.com/apps/valve/2007/NPAR07_IllustrativeRenderingInTeamFortress2.pdf
- 通用 NPR 色阶 2–4 / ramp 256×1 / 描边 1–5px：https://pixune.com/blog/what-is-non-photorealistic-rendering-npr
- HuggingFace 多 ControlNet（逐条件 scale + 遮罩重叠）：https://huggingface.co/subsidiaries/cph4/docs/diffusers/en/using-diffusers/controlnet
- Qwen-Image 2.1 ControlNet Union 129 通道（control + keep-mask + masked-image）：https://comfyui-wiki.com/en/news/2026-09-24-qwen-image-2-1-fun-controlnet-union
- Z-Image 区域门控（遮罩内 ControlNet / 遮罩外原图）：https://zimage.run/ar-EG/blog/zi-007-controlnet-inpainting-en-20260429
- 负面词"精确打击、忌堆词"与"描述表面不描述光"：https://customuse.com/learn/ai-texture-generator-for-3d-assets 、https://www.virtuachat.com/blog/why-ai-images-look-plastic-and-how-to-fix-it-3944

**本地正身**
- `K:\Fluxgroup\FluxGroup\world\ugc\tools\voxel-render2.mjs`
- `K:\Fluxgroup\FluxGroup\world\ugc\tools\palette.mjs`
- `K:\Fluxgroup\FluxGroup\world\ugc\UGC-ASSET-FRAMEWORK-v1.md`
- `K:\Fluxgroup\FluxGroup\silicon-earth\WORLD-CLASS-BARS-v1.md`
- `K:\Fluxgroup\FluxGroup\world\ugc\style.json`（风格锁与 gates 的唯一数值来源）

---

*本报告为研究交付；所有 `[建议初值]` 在 A/B 验证与 gate-rigor 补正前不得写进契约或门禁。*
