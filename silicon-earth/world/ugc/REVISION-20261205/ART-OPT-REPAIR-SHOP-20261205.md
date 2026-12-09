# 维修铺概念图 · 美术群审与优化指令（2026-12-05）

> 对象：`C:\Users\Dasheng\.codely\temp\0f997b51-4c1a-576f-9ec7-9bb47061a35c\image.png`
> 1536×1536 / RGB（无 alpha）/ 3,252,860 B / sha256 `5a1860e3aaee09b48b0b2e9ddff90d969feb56d4083fdff0504e430e435744a2`
> 席位：art-critique、technical-artist + unity-shader-specialist + 城市线灯光/装配、image prompt engineer（smixs-image-prompt）、asset-audit。

## 〇 总裁定

**按指令改**——几何骨架（两层体块、雨棚、机械臂、小机器人、屋顶风扇/天线、破损水泥基座）保留，不推翻重生成；但本图只能当**概念参考**，不是 Work、不是可交付 hero、不是验收证据。全仓 11,223 张图片零 hash 命中，PNG 无生成元数据，来源/许可/seed/配方全部 `NOT ASSESSED`。

## 一 实测事实（不靠肉眼猜）

| 项 | 实测 | 定版/判据 | 结论 |
|---|---|---|---|
| 地面轴族 | pitch≈31.33°、yaw≈44.18°（Canny+Hough 反解） | 正交 55°/25° | 偏差 −23.67°/+19.18°，不是定版机位 |
| 色彩 | 全图均值 luma≈189.7，近白背景约 63%；主体暗部 bay_core 58.7% 像素 <35/255 | art-critique 曝光 35–190；暗部需可辨 | 贴上限且暗部判负 |
| 色数 | 256² 采样约 23,678 色 | ASSET-SPEC-v2：48–64 色角色化色板 | 严重超标 |
| 通道 | RGB，无 alpha；PNG 仅 IHDR/IDAT/IEND | RGBA8、原生 alpha、≤2px 羽化 | Format Violation |
| 尺寸 | 1536²；单通道 RGB8 6.75 MiB，补 alpha 后 9.00 MiB | 1152² @96px/m；G4 单件 ≤4 MB | G4 FAIL |
| 元数据 | 无 cameraDigest / recipeHash / seed / generatorVersion | D18 anchors.requiresCameraDigest、G5 来源 | G5 FAIL |
| 同题图 | 仓内 `assets/ai/bld-repair-01.png` 等均不是本图 | — | 新外部概念图，不可冒充已登记资产 |

## 二 六面批判（art-critique，各 0–5）

构图 **2** / 光 **2** / 色 **3** / 材质 **3** / 表演 **1** / 叙事 **1**。

- **光（最先修）**：雨棚/屋顶/机械臂高光方向不一致；bay_core 58.7% <35/255。改：统一左上 45°、约 5500 K 单一主光；bay_core 与 door_core 的 p10 提到 65–85/255、<35 占比归 0；维修台上方加直径 ≤40px@1536 的局部工作灯高光（200–230/255）。验：重测两个 ROI 的 p10。
- **叙事（UGC 核心）**：现在只交代"铺子开张"，没有玩家可介入的未完成状态。改：中央大洞口=维修位，放外壳打开的维修台 + 2–3 个可换模块 + 3 个空挂槽；左侧雨棚下=主人行门洞，画 20–30px@1536 宽浅色引导线；雨棚下净高 ≥165px@1536（1.5 倍机器人身高）。验：能一眼指认"待修物 + 空槽位 + 可走路径"。
- **表演**：小机器人正对镜头空握、机械臂夹爪空载悬空=摆拍。改：机器人 3/4 背身面向维修台、手握工具接触工件、可见面部 ≤1 只眼；夹爪夹住 30–50px@1536 的轮毂/轴承，爪—工件—台面垂足交于一点。验：一句话说清"谁在修什么"。
- **构图**：三处同级焦点，功能核心在暗部，前景空地占约 1/3。改：机械臂饱和度 0.44→0.28–0.35；雨棚条纹明度差 ≤40/255；前景从 y≈1150 裁到 y≈1240。验：缩到 256² 第一眼落点是门洞内维修台。
- **色**：橙同时承担雨棚、机械臂、地面阈值条三义，另有粉色扇面与紫色天线盘游离色。改：地面条改灰蓝 s≤0.15；粉扇面改灰蓝、紫盘改氧化铜绿；橙只留关节环与警示底座。验：三处橙样本两两满足 Δh≥15° 或 Δs≥0.12 或 ΔV≥25/255。
- **材质**：机械臂与雨棚是黏土/塑料感。改：机械臂左上边缘 1 条 ≤2px@1536 连续高光线 + 3–5 处锈斑刻痕；雨棚 4–6 道折痕（明暗差 15–25/255）+ 下摆缝线；玻璃留 1 条 6–10px 环境反射条。验：100% 放大可指认 ≥3 处金属细节 + ≥3 处织物细节。

## 三 技术美术 / 落地性

G1–G5 当前判定：G1 NOT ASSESSED/FAIL（无草模）、G2 有条件不通过（阈值 t240/245 连通域 0.9995 但无 alpha）、G3 NOT ASSESSED/FAIL（含烘焙光、无 gbuffer）、**G4 FAIL**（9.00 MiB/通道）、**G5 FAIL**（无来源）。

- 机位与像素：必须按 **55/25 正交、96px/m、1152²、PPU96、cameraDigest `sha256:db601ffa…`** 重出；不可只把 1536 Lanczos 缩到 1152。
- 通道派生：`beauty` 仅参考；`albedo` 需去光（`tools/sd/align.py` 门限 IoU≥0.90、baked≤0.30，当前默认 60/48 须改 55/96）；`mask` 可作粗 matte；`normal/depth/material/emissive/ao` **必须程序化另出**（`voxel-render2.mjs` 默认 60°/yaw0 也要改 55/25）。
- 五类几何：solid=主体/屋顶设备/机械臂/路沿；walkable=地台/门前步道/卷帘门洞/雨棚下；install=雨棚挂点/机械臂法兰/屋顶基座；clearance=门口/雨棚下/机械臂回转/维修位；anchor=门 entry、雨棚 attach、维修 service。
- 已发现契约冲突：sample `aperture=2.6m` vs `art-world-v1.json doorHeightM=2.2m`，需在雨棚—门路线重排后一并裁决。
- 导入：PPU96、1152²、三线性+mip（但 mip 与 G4 4MB 冲突，须通道打包/压缩分档）；Collider **禁止**按 sprite alpha 自动生成，用毫米盒与 0.5m 通行格；世界朝向仅 0/90/180/270，相机 25° 只作投影。

## 四 可直接复制的优化提示词

```
Model: gpt-image-2.5-sunburst
Quality: high
Size / Ratio: 1536×1536 (1:1)
Background: transparent (PNG, verify real alpha)
Input role: Image 1 = source concept art, base asset only
```

```text
Scene: Image 1 is the sole base asset: a two-storey repair-shop diorama on a chipped concrete slab, isolated on a fully transparent field with no ground plane. Keep the current orthographic view: camera Euler X 55°, yaw Y 25°, roll Z 0°, zero perspective convergence, 96 px per world metre; the slab reads as a 4 m × 4 m module. Square 1:1 asset.

Subject: One maintenance shop with an open ground-floor garage bay, a band of rectangular upper windows, an orange-and-cream striped canvas awning over the entrance, one round enamel badge on the awning showing a single gear pictogram, an orange articulated arm on a circular hazard base at right, a small black robot at the garage threshold, four square roof fans plus a raised central fan housing with two exhaust stacks, and a satellite dish at rear-left. All elements keep their original positions, silhouettes and relative sizes.

Important Details: Paint the base-colour layer in hand-painted HD-2D: hard-edged colour zones, target 56 colours within a 48–64 colour total, clean drawn contours at silhouette and material boundaries, no gradients, no airbrush, no dither. Colour anchors: #E8752C powder-coated enamel on awning valance, arm segments and door trim; #6F8B8A matte painted steel on walls and roof hatches; #B9B3A6 weathered cast concrete with chipped aggregate, cracks and #6F7B4F moss in the joints; #2B3233 charcoal for openings, panel joints and fan grilles; #F2E8D5 canvas stripe and edge chips; #7E4A32 rust bloom only at seams; #C9A227 ochre hazard stripes on the arm base. Materials read as zinc primer under chipped enamel, riveted galvanized sheet, stitched heavy canvas, cast resin robot shell, pitted concrete. Depth inside the garage is a flat dark colour shape, not a painted shadow. Albedo/base-colour only: all cast shadows, ambient occlusion, key light and glow belong to a separate lighting pass outside this file.

Use Case: reusable style-anchor hero asset for a UGC first street; every listed part must stay legible at thumbnail size.

Constraints: CAMERA/SCALE — keep Euler (55°, 25°, 0°), orthographic, 96 px/m, slab footprint unchanged. COLOUR — stay inside the anchored palette, no purple, pink, neon green, or off-palette cyan; #6FD3D6 signalCyan is permitted, no extra hue family, 48–64 flat colours. LIGHT — no cast shadow under awning, arm or robot, no contact shadow on slab, no baked AO, no window glow, no rim light in this layer. TEXT — badge carries one unlettered gear pictogram only; no Latin, CJK, digits, pseudo-glyphs, QR code, barcode, signature or watermark anywhere. BACKGROUND — real alpha outside the diorama; no grey haze, vignette, checkerboard or shadow plane. CONTENT — no extra storeys, people, vehicles, signs or robots.

Change: Recolour and repaint Image 1 into the flat-colour HD-2D albedo described above, replace the white field with transparent alpha, and reduce the awning badge to a letter-free gear pictogram.

Preserve: exact silhouette and geometry; camera Euler (55°, 25°, 0°); 96 px/m scale; slab break pattern and footprint; awning drape and stripe count; articulated arm pose, joint positions and hazard base; small robot position and size; four roof fans, central fan housing and two stacks; satellite dish; window count and open garage bay.

Constraints: one repair shop only; no redesign of proportions, no camera drift, no palette drift, no lighting baked into colour, no readable text or garbled glyphs, no added scenery; repeat every line above on each iteration.
```

**生产时按三次串行 edit 做，不要一次改多项**：① 调色 + 去烘焙光 → ② 换透明底 → ③ 修徽章。每次原样重贴 `Preserve` 与 `Constraints`。

**Reject Checklist**（出现即打回）：透视收敛或 Euler 不是 55/25；色板出现粉/紫/霓虹绿或非色板青，或色数 >64（`#6FD3D6` signalCyan 是 D24 新正典，允许）；颜色层里有投影/AO/窗光/边缘高光；招牌出现任何字母数字汉字或伪字形；不是真 alpha；雨棚条纹合并、机器人消失/变人形、机械臂与墙同色糊住、屋顶风扇少一个、水泥边缘被磨平；变成通用圆角等距 icon 或 3D 渲染感。

## 五 边界与下一步

本图不得改名进 `assets/ai/local-v1/`、不得登记 `assets.registry.json`、不得作为 Work 或 A1–A10 证据。若留档：`assets/ai/reference/bld-repair-01-concept-5a1860e3.png` + provenance JSON（未知项写 NOT ASSESSED，不得猜）。若转正：按 55/25/96px/m/1152²/RGBA8 重出 8 通道 + 锚点 + cameraDigest + 新 digest + Work 包，再走 P2 加载器验证。

## 六 实跑生成结果（2026-12-05）

用上述提示词经 TJGenerators 跑了一次图生图：

- 服务实际路由模型=`doubao-seedream-5-5-261028`（**不是**专家建议的 `gpt-image-2.5-sunburst`），task=`6b142831ce3dfcf98ec578f8`，输出 `https://tuanjie-ai-prd.tos-cn-shanghai.volces.com/aigc/image/cd4d87543fcae9da24c0407052bccedc_imgv2.png`
- 本地件：`K:\Fluxgroup\.codely-cli\tmp\repair-shop-optimized-seedream.png`（1536×1536，3,200,941 B，RGBA，alpha 0–255 真通道）

**验收（对照 Reject Checklist）**：
- PASS：几何/雨棚/机械臂/小机器人/屋顶风扇/天线/水泥基座全部保留；白底换成真 alpha；车库内部出现可见维修台与货架/模块槽；暗部可读性问题明显缓解；小机器人朝向工作台。
- FAIL：颜色仍约 24,858 色（要求 48–64），仍有喷笔渐变与烘焙光；机械臂夹爪仍空载；地面橙阈值条仍在；机位未能量化到 55/25（原图反解约 31/44，生成图未重新测量）；仍 1536² 非 1152²。
- 裁定：**第二版概念图，不是 albedo/交付件**。它证明了"叙事锚点可通过提示词补上"，但 Server 路由到 Seedream 后，"平色/无烘焙光/硬约束"没被遵守。要拿 Sunburst 做三次串行 edit（或改走程序化 `voxel-render2` 重出通道），否则不要进资产链。
