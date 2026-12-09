# UGC 文生图 · 提示词规范 v1

> 日期：2026-12-01
> 用途：让玩家用提示词生成地块资产，同时保证整个世界观感统一。
> 核心原则：**给玩家自由，但出口只有一条后处理链。** 提示词是入口，后处理是闸门。

---

## 一、风格锚（所有提示词必须带）

英文（模型对英文更稳）：

```
isometric 45 degree top-down view, single isolated object, clean readable silhouette,
flat cel shading, one soft light from top-left, subtle ambient occlusion,
muted desaturated palette, transparent background, game asset, no text
```

中文对照（供玩家理解，不直接喂模型）：
等距 45° 俯视、单个独立物体、剪影清晰、平涂卡通着色、左上单一柔光、轻 AO、低饱和配色、透明底、游戏资产、无文字。

**这一段是固定的，玩家只在中间插"物体描述"。**

---

## 二、视角与构图规则

| 规则 | 要求 |
|---|---|
| 视角 | 等距 45°，禁止透视/鱼眼 |
| 数量 | 一张图**只出一件**，禁止组图/拼贴 |
| 构图 | 物体居中，四周留 8% 透明边 |
| 朝向 | 默认正面朝屏幕左下（与地块坐标一致） |
| 地面 | 地面 tile 例外：正交正俯视、无缝平铺 |

---

## 三、光照规则（统一才不"拼贴感"）

- 单一光源：**左上**入射
- 阴影：落向右下，柔和
- 环境光遮蔽：轻，仅接触面
- 禁止：多点光、霓虹自发光（除非该类资产特许）、强反射

---

## 四、固定负面提示词（必带，不可删）

```
photorealistic, 3d render, octane, text, letters, watermark, logo, signature,
people, characters, animals, perspective distortion, fisheye, multiple objects,
grid, frame, border, background scenery, landscape, sky, oversaturated, neon,
heavy black outline, anime face, blurry, low quality, jpeg artifacts
```

---

## 五、分类模板

### 5.1 建筑

```
{建筑风格} {层数} story {类型} building, {墙体材质} walls, {屋顶形态} roof,
windows with warm interior light, {装饰}, {风格锚}
```
示例：
```
modern low-rise 3 story residential building, concrete walls, flat roof,
small windows with warm interior light, rooftop water tank, isometric 45 degree top-down view, ...
```

### 5.2 道具

```
{物体} , {材质} , {状态} , {风格锚}
```
示例：`street tree with round canopy, simple trunk, muted green, isometric 45 degree top-down view, ...`

### 5.3 地面 tile

```
seamless tiling texture, top-down orthographic, {材质} , flat lighting, no shadows,
no perspective, tileable edges
```
示例：`seamless tiling texture, top-down orthographic, asphalt road with faint lane markings, flat lighting, tileable edges`

### 5.4 地标（允许三渲二/高精度）

```
{地标描述} , iconic silhouette, isometric, clean shading, {风格锚}
```

---

## 六、生成参数（写死，玩家不可改）

| 项 | 值 |
|---|---|
| 模型 | SDXL 1.0（8G 可跑），兜底 SD1.5 |
| 分辨率 | 1024×1024（建筑/道具/地标），768×768（批量省显存） |
| 步数 | 28~32 |
| CFG | 6.0~7.0 |
| 采样器 | DPM++ 2M Karras |
| 种子 | 记录并公开（可复现） |
| 批量 | 单次 ≤4 张（8G 显存安全线） |

---

## 七、后处理链（唯一风格闸，玩家不可跳过）

```
1. 去背      rembg / u2net，保留 alpha
2. 色板量化  量化到世界 16 色板（lab 空间最近邻），超差 >ΔE 12 判不合格
3. 描边      可选，1px 深色，透明度 60%
4. 缩放      Lanczos → 目标尺寸（建筑 256 / 道具 128 / tile 256）
5. 羽化      边缘 1px 半透明，去锯齿
6. 入图集    按材质类打 Sprite Atlas
```

**为什么必须统一后处理**：不同玩家、不同提示词、不同种子出的图，色温/饱和度/描边会差很多；量化到同一色板后，观感立刻收敛——这是"自由创作"不毁"世界一致"的技术保证。

---

## 八、机检标准（自动，秒级）

| 项 | 判据 |
|---|---|
| 尺寸 | 精确等于目标尺寸 |
| alpha | 覆盖率 20%~80%（防全透明/满屏） |
| 剪影 | 灰度阈值后主体连通，可辨 |
| 色板 | 95% 像素落在世界色板 ΔE 12 内 |
| 文字 | OCR 无文字（或人工复核） |
| 合规 | 敏感内容过滤命中数 = 0 |
| 文件 | ≤ 256KB，PNG |

---

## 九、合规与版权

1. 只用**可商用**的模型与权重；玩家投稿须勾选"我有权使用该输出"。
2. 敏感内容（暴力/色情/政治/宗教符号/真人肖像）自动过滤，命中即退回。
3. 禁止生成真实品牌 logo、真实人物。
4. 生成记录（提示词/种子/模型版本）随资产留存，便于追溯。

---

## 十、三条给玩家的话（编辑器内提示）

1. 写"这是什么"，不要写"好看一点"。
2. 一次只要一件东西，多了会糊。
3. 不满意就换种子重抽，别硬改提示词。
