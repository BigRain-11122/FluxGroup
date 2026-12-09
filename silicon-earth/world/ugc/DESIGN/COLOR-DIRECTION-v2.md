# 硅基世界配色修正 v2（2026-12-06）

> 用户判负：v4 概念图「配色和美学很垃圾，一点不高级」。本件把不可执行的“高级”拆成可测规则，并给出替代色板。
> 不改机位、cameraDigest、门尺寸、UGC 接口；改的是色相、饱和度、明度分布、材质叙事与呈图判据。

## 1. 对 v4 图的六面批判（独立，不合并）

| 面 | 分 | 缺陷一句 | 修改指令 → 验收 |
|---|---|---|---|
| 构图 | 4/5 | 斜吊臂与深洞口成立，但台基前景空 28–32%，视觉重量偏下 | 裁掉 15% 前景 slab，把维修台上移；验收：256px 第一落点仍在洞口 |
| 光 | 3/5 | 图里烘了接触阴影与顶光，违反 albedo 不带光 | 只保留形体明度分离；验收：`p95 |L_albedo−L_beauty| ≤0.30` |
| 色 | 2/5 | 青绿墙 + 米白顶 + 橙黄底座是糖果三色，色相过亮且分布平均 | 改 70/20/10 灰-dominant 色脚本；验收：低饱和主色占 ≥70%，点缀色 ≤10% |
| 材质 | 3/5 | 金属/混凝土/帆布都偏塑料干净，磨损像贴纸 | 用同一磨损逻辑贯穿边缘与接缝；验收：选区边界硬、跨材质渐变 ≤1% |
| 表演 | 4/5 | 机器人姿态可读，但过于可爱玩具化 | 加强工具接触点与 worker-worn 比例；验收：工具—工件—台面垂足交一点 |
| 叙事 | 4/5 | “在修”读得出，但“长期在这里修”不够 | 加可指认的重复动作痕迹（工具轨、拆下面板、空挂槽）；验收：叙事四问全可指 |

结论：**按指令改**，不通过。

## 2. 专业来源与规则

- Gamine《Environment Concept Art for Games》：`Great environment concept art relies on palette hierarchy, not unlimited color`，比例 `70% dominant family / 20% secondary family / 10% accent color`；交付前查 `Grayscale readability`、`Small thumbnail legibility`、`Accent color clarity on key focal points`。
- Wayline 有限色板指南：`Limiting color forces artists to be more deliberate ... stronger, more unified visual style`；若所有颜色明度相近，`the image will appear flat and lack depth`。
- 80.lv 手绘环境：选区让色彩更可读、画面更干净；风格化要夸张大形而不是堆细节。
- 已判负的“糖果色”根因：三组高饱和互补色平均铺开（teal / cream / orange），缺少 70% 低饱和主导色与 10% 精准点缀。

## 3. 新色脚本（替代 style.json 中当前高饱和取值，仅用于概念图 v5）

| 角色 | 旧值 | 新值 | 占比 | 用途 |
|---|---|---|---|---|
| `ashConcrete` 主导 | dustConcrete `#A7A196` | `#8B8577` | 45% | 台基、石阶、主体灰泥 |
| `sootCharcoal` 主导暗部 | charcoalOpenings `#262A2C` | `#202624` | 20% | 洞口、窗槽、深阴影体块 |
| `slateTeal` 次主导 | oxideTeal `#4A7C82` | `#4A5D5B` | 20% | 墙、机械臂、屋瓦阴影；降饱和 |
| `patinaCream` 次高光 | animeCream `#E8DCC4` | `#C8BEA6` | 10% | 瓦面补丁、受光边、帆布 |
| `rustAccent` 点缀 | rustEnamel `#C65A2E` | `#8A4A32` | 3% | 夹爪、关节、少量掉漆 |
| `ochreAccent` 点缀 | hazardOchre `#D8A93A` | `#B89346` | 2% | 底座警示斜条 |
| `signalAccent` 点缀 | signalCyan `#6FD3D6` | `#6FD3D6` | ≤1% | 仅齿轮徽与 3 个挂槽提示 |
| `sageWeeds` | `#7E8B6A` | `#68725E` | ≤2% | 接缝草，不铺满 |

**总律**：
- 70% 低饱和灰/炭/板岩色，20% 次级结构色，≤10% 点缀。
- 任何高饱和像素只允许出现在：夹爪接触点、徽章、挂槽提示、底座斜条；其余区域饱和度 s ≤0.22。
- 明度三档必须分开：亮（瓦面补丁/帆布）≈180–200，中（墙/臂/台基）≈95–145，暗（洞口）≈35–70；暗部不是纯黑。
- 灰度图黑剪影测试仍成立；灰度下三档明度仍分层。

## 4. v5 prompt 核心段

```text
Mature restrained production concept art, museum-grade stylized game environment, NOT candy coloured, NOT pastel, NOT bright teal-orange toy. Controlled 70/20/10 colour script: 70% desaturated ashConcrete #8B8577 and sootCharcoal #202624, 20% muted slateTeal #4A5D5B, 10% patinaCream #C8BEA6 highlights, only 2-3% muted rust #8A4A32 and ochre #B89346 accents, signal cyan #6FD3D6 under 1% on badge and three slots. Hard-edged selection-like material zones, no cross-material gradient, brush edges visible only at native resolution. Value hierarchy first: deep readable charcoal garage bay, mid-tone teal machine wall, narrow cream highlights on patched roof. No uniform saturation, no secondary hue family, no bright orange awning stripes, no glossy plastic, no cute mascot proportions.
```

## 5. 验收增量
- 灰度桥：转灰度后仍能分出亮/中/暗三组；亮组面积 10–20%，暗组 15–25%。
- 饱和度审计：s>0.35 像素占比 ≤5%，且只落在允许点缀区。
- 三档缩略：256px 第一落点仍是维修位；主色不再“青橙抢眼”。
- 叙事四问：谁修、修什么、用什么、修到哪步，必须能从表面痕迹指出。
- 技术闸仍按既有 G0–G4；本件不降低任何硬闸。
