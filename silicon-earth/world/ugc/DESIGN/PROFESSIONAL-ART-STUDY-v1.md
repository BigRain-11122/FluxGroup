# 专业美术学习纪要 v1 — 为什么当前图“没意思”，以及怎么改

> 日期：2026-12-06 · 目的：把 Steam / ArtStation / GDC / 80.lv / VSQUAD 的可复查原则转成硅基世界可执行的美术修正，不照搬任何 IP。
> 权威关系：本件不改 `AESTHETIC-DEFINITION-v1.md` 的硬锁；只修正“形状语言、价值结构、细节层级、材质叙事”的可执行描述。机位、cameraDigest、色板 hex、门尺寸、UGC 接口不变。

## 0. 结论先行：当前图为什么无聊

当前维修铺候选图是“干净的通用等距小屋”：轮廓接近普通 gable house；雨棚、齿轮、双烟囱、机器人都在，但都属于**装饰清单**，没有形成一个主导的视觉主张。专业作品第一眼不是“物品齐全”，而是**一个大形状 + 一个价值中心 + 一个叙事矛盾**。

三句诊断：
1. **剪影没有矛盾**：屋顶对称、两个烟囱等高感强、正面平开，缺少一个打破规则的大件。
2. **价值结构平均**：青绿墙、米白檐、灰地差不多亮，暗洞口不够深，视觉中心散。
3. **材质叙事缺失**：磨损/掉漆只像贴图噪点，没有说明“谁在这里修什么、修多久、靠什么设备修”。

## 1. 专业来源与可迁移规则

### 1.1 80.lv — Stylized hand-painted workflow
来源：`https://80.lv/articles/studying-hand-painted-texturing-workflow-for-stylized-art`
- 流程顺序：`thumbnails → concept → blockout → phase 1 lighting → full modeling → unwrapping → critique → high poly → baking → texturing → lighting → critique`。** thumbnails 与 critique 是工序，不是可选项。**
- 原文：`Rather than using Substance Painter generators to add detail, we would use AO and Curvature maps as masks for fill layers.` → 我们的通道图应该做**遮罩与分区**，不是让 AI 把细节糊满。
- 原文：`Stylized PBR ... you can be more creative with the colors by adding stronger hues, saturation, contrast` → 卡通 PBR 不是“低饱和干净”，而是受控的强色相/对比。

迁移：草模 8 通道必须作为**分区/遮罩/形状**输入；AI 只负责颜色与笔触，不能决定结构。

### 1.2 80.lv — Hand-painted stylized environment
来源：`https://80.lv/articles/004adk-studying-a-hand-painted-stylized-environment`
- 原文：`started with basic shapes. Then I densified the geometry until I got the perfect silhouettes.` → 先大形再密度。
- 原文：`Using the selection tools ... improve the design and make your artwork less dirty. Selections will also separate the colors making your textures more readable.` → **选区式硬边分区**是“专业感”的来源；边界糊=脏。
- 原文：`The easiest way to achieve a stylized look is to deform your objects. You can bend or scale them ... to overstate the shapes.` → 夸张要作用在大形，不是加小零件。

迁移：维修铺需要一个被“拉伸/压扁/错位”的大部件（例如偏置吊臂/抬高破屋脊），不是更多小贴纸。

### 1.3 80.lv — Realistic vs. Stylized
来源：`https://80.lv/articles/realistic-vs-stylized-technique-overview`
- 原文：`Over-exaggerated Stylization is a play on shape and silhouette, the focus is on larger details and shapes rather than small details and microsurface details`.
- 原文：`Defining the silhouette of an asset is the most important when you start sculpting ... it is easier to correct and adjust larger shapes before you dive into details.`

迁移：50%/256px 缩略下必须读出“维修机器”，不是“一栋有机器人的房子”。

### 1.4 VSQUAD — Eduard Kolokolov 访谈
来源：`https://vsquad.art/blog/articles/eduard-kolokolov-stylized-environment-art`
- 原文：`readable shapes, clear composition, controlled detail, color harmony, and mood`。
- 原文：`players often recognize environments through silhouettes long before they notice textures or small details`。
- 原文：`composition, color hierarchy, silhouette clarity, and focal points become extremely important`。
- 原文：`mood comes from lighting, composition, color relationships, and controlled detail rather than pure complexity`。

迁移：把情绪交给**价值对比 + 色彩层级 + 焦点**，不要再堆细节。

### 1.5 GDC/Valve 可读性原则（经公开资料转述）
来源：GDC 2008 `Stylization With a Purpose`、NPAR 2007 `Illustrative Rendering in Team Fortress 2`；公开引文见 `gamestack` 的 art-direction-and-readability 指南。
- 功能目标：`Gameplay, Readability, Branding`。
- 剪影测试：黑色填充后仍可识别。
- 迁移：我们的建筑也要过“黑剪影测试”，不是“彩色后看细节”。

### 1.6 Steam / ArtStation 观察边界
Steam 标签页与 ArtStation 检索显示：风格化/等距/像素/2.5D 是持续赛道，但“能卖”的不是风格标签，而是**一眼识别的视觉身份**（强轮廓、强色阶、强焦点）。ArtStation 的专业资产包强调 modular、hand-painted PBR、cohesive set；可迁移的是**成族一致性与模块复用**，不是具体建筑或贴图。

## 2. 修正后的维修铺设计主张（覆盖旧“整洁小屋”口径）

### 2.1 一句话
**不再是一栋维修铺，而是一台被砖墙和雨棚包住的半报废维修机：屋顶歪、吊臂斜、洞口深，玩家一眼知道“这里能修东西，而且现在正卡着一件没修完的工件”。**

### 2.2 大形三件套（必须在 256px 可读）
1. **破屋脊**：保留双烟囱，但一高一低且屋脊局部塌陷/错层；顶部轮廓不再左右对称。
2. **斜吊臂**：机械臂从右侧底座斜插入车库口，夹住轮毂；臂体是全件唯一强斜线，长度超过雨棚宽度的一半。
3. **深洞口**：车库口暗部占正面面积 12–18%，p10 65–85/255，内部只亮维修台与轮毂；这是唯一第一落点。

### 2.3 价值结构（不是平均亮度）
- 亮：animeCream 檐口与受光瓦脊，占 15–20%。
- 中：oxideTeal 墙/臂、dustConcrete 台基，占 55–65%。
- 暗：charcoalOpenings 洞口、深青阴影块，占 15–20%，**不做纯黑**。
- 点色：rustEnamel 只在夹爪/关节/掉漆边；signalCyan 只在齿轮徽与 3 个挂槽提示；hazardOchre 只在底座斜条。

### 2.4 细节层级
- 宏观：破屋脊 + 斜吊臂 + 深洞口，三选一作为记忆钩（主钩=斜吊臂夹轮毂）。
- 中观：三个空挂槽、工具轨、被拆下的面板、门头无字齿轮徽。
- 微观：硬边掉漆、接缝草、瓦垄笔触；只在原生尺寸读，不参与缩略识别。

### 2.5 禁止回滚到无聊
- 三雨棚、对称双烟囱等高、圆润卡通小屋、满墙橙黄条纹、过多绿植、全科幻小零件。
- 所有“细节”必须能回答：谁修、修什么、用什么修、修到哪一步。回答不了就删。

## 3. 可直接用于生成的强化 prompt 段

```text
Professional production concept art, not a cute isometric house. One dominant asymmetrical
silhouette: broken offset roof ridge with two unequal chimneys, one long diagonal articulated
repair arm piercing into a deep dark garage bay, the arm grips a single open-cased hub. The
garage opening is the deepest value mass and the only focal point. Functional clutter clusters:
three empty hanging slots, one tool rail, one removed panel leaning against the bench, one
unlettered gear enamel badge. Hard-edged selection-like material zones, hand-painted brush
edges, controlled detail, strong value hierarchy (bright cream roof highlights, mid teal walls,
deep charcoal-teal bay), no uniform pastel wash, no mascot proportions, no second awning.
```

## 4. 验收增量（呈图前必查）
- 黑剪影测试：把图填黑，仍能认出“斜吊臂 + 破屋脊 + 深洞口”。
- 256px 测试：第一眼落在车库维修位，不是齿轮徽或雨棚。
- 价值三档统计：亮/中/暗占比落在 §2.3 区间，暗部不是纯黑。
- 叙事四问：谁修、修什么、用什么、修到哪一步，全部能从图上指出。
- 仍须过 `art_world_check`、asset-check、alpha IoU、色数与 G3/G4；本件不改变任何硬闸。
