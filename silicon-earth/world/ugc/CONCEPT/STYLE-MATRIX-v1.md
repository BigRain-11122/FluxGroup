# 硅基世界风格矩阵 v1（LoRA / checkpoint / 提示词 / 模型版本）

> 2026-12-06 · 用户令：继续概念设计特色，做不同 LoRA、模型风格、提示词，生成更多版本。
> 硬方向：v4 明亮正向、基于现实高于现实、全年龄、Steam 一眼识别；禁阴暗近黑、赛博霓虹、IP 照搬、伪文字。
> 本题固定同一主体：R06 新洲「互助市场与 newcomer courtyard」，便于横向比较风格差异。

## 0. 本地能力盘点（实测）

- checkpoint：`DreamShaperXL_Lightning-SFW.safetensors`、`animagine-xl-4.0.safetensors`、`sd_xl_base_1.0.safetensors`。
- LoRA 总数 45，按 pixel/style/clay/toon/anime/water/lowpoly/tech/concept/art/paint/sketch/isometric/voxel/cel 过滤后 **零命中**；可用者多为 MV 角色/人脸 LoRA（jayman/jman/ljher/heroine/face_*）与 `2000s_Flash_Portrait`。
- 结论：当前本地没有适合建筑/场景的风格 LoRA，不能声称「换了风格 LoRA」；本轮用 **checkpoint + sampler + steps/cfg + 提示词** 做本地变体，云端用不同模型/提示词做补充。

## 1. 矩阵

| ID | 路线 | 模型/参数 | 风格目标 | 输出 |
|---|---|---|---|---|
| A | Painterly Fast | DreamShaperXL_Lightning / 8 steps / cfg2 / euler-normal | 快、厚笔触、暖光 | 本地 `STYLE-A` |
| B | Anime Cel | animagine-xl-4.0 / 28 steps / cfg6 / dpmpp_2m-karras | 干净赛璐璐、二次元向 | 本地 `STYLE-B` |
| C | Neutral PBR Concept | sd_xl_base_1.0 / 30 steps / cfg7 / dpmpp_2m-karras | 材质诚实、接近真实光照概念 | 本地 `STYLE-C` |
| D | Premium Western 3D Animation Studio-like | Seedream Pro | 圆润可信、温暖亲和、3A 概念 | 云端 `STYLE-D` |
| E | Storybook Watercolor | Seedream 5.5 / auto_route=false | 水彩概念稿、柔和边界 | 云端 `STYLE-E` |
| F | HD-2D Pixel | Seedream 5.5 / auto_route=false | 像素块面 + 立体光 | 云端 `STYLE-F` |
| G | Clay Diorama | Seedream 5.5 / auto_route=false | 手工黏土/定格质感、明亮 | 云端 `STYLE-G` |
| H | Tech Blueprint + Colour Key | Seedream 5.5 / auto_route=false | 工程信息 + 色稿，非可读文字 | 云端 `STYLE-H` |

## 2. 共用主体提示词（英文核心）

```text
One newcomer mutual-aid courtyard and market of a silicon-earth civilization,
fixed orthographic top-down three-quarter view, camera Euler 55/25/0, orthoSize 13,
PPU 96, 1152x1152, transparent alpha. Lively and welcoming, not gloomy: layered canvas
awnings, one diagonal guy-line, movable carts, blank guild badge board, empty hanging
slots, reachable handles, multi-scale door-in-door, shared food table, barter ledger.
Cream #E8DCC4 and light concrete #A7A196 dominate, oxide teal #4A5D5B structure,
small rust #C65A2E and ochre #D8A93A accents, signal cyan #6FD3D6 under 1 percent.
High-key 55-70 percent bright, dark under 8 percent, soft shadows never black,
at least 25 percent clean resting space, no text, no glyphs, no logos, no neon,
no candy oversaturation, no specific IP characters or districts.
```

## 3. 风格增量提示词

- A：`brush-painted heavy impasto texture, warm daylight, painterly edge`
- B：`clean cel-shaded anime look, crisp value bands, controlled specular, friendly proportions`
- C：`physically inspired concept art, honest metal/concrete/canvas response, restrained PBR`
- D：`premium Western 3D Animation Studio-like shape language, stylized 3D sensibility, warm cinematic daylight`
- E：`storybook watercolor concept painting, soft granulation, clean silhouette, bright palette`
- F：`HD-2D pixel-art interpretation, limited palette, crisp pixel clusters, orthographic depth`
- G：`claymation diorama, handmade tactile surfaces, soft fingerprints, sunny studio light`
- H：`technical design sheet with exploded logic and colour keys, no readable text, diagram-like but artistic`

## 4. 验收

- 任何版本若出现阴暗近黑、霓虹赛博、可读文字、IP 角色/道具、伪字形，判负。
- 八张必须一眼认出是同一个 R06 主体；风格差异来自材料/色阶/网格/笔触，不是换世界设定。
- 结果写 `images/STYLE-*.png|jpg` 与 `STYLE-MATRIX-MANIFEST.json`；全部是概念候选，不是资产。

## 5 本轮结果（16:20 左右）

接触表：`images/STYLE-MATRIX-CONTACT-SHEET.jpg`

| ID | 文件 | 初判 |
|---|---|---|
| A Painterly | `STYLE-A-PAINTERLY.png` | 笔触厚，但偏暗偏工业，不符合 v4 亮版；保留作反例 |
| B Anime Cel | `STYLE-B-ANIME.png` | 干净可爱但漂移成小店集合，主体不一致；反例 |
| C PBR Concept | `STYLE-C-PBR.png` | 灰模材质诚实，但无 v4 色彩与阳光；反例 |
| D Western 3D Animation Studio Pro | `STYLE-D-PIXAR-PRO.png` | 只剩道具、缺场景主体；判负，需重出 |
| E Watercolor | `STYLE-E-WATERCOLOR.png` | 明亮、结构清楚、主体一致；可作正向候选 |
| F HD-2D Pixel | `STYLE-F-HD2D.png` | 明亮可爱但偏中世纪集市，科技/硅基读感不足；候选但需约束 |
| G Clay Diorama | `STYLE-G-CLAY.png` | 明亮、触感好、主体一致；强候选 |
| H Blueprint | `STYLE-H-BLUEPRINT.png` | 技术信息可读、亮版、主体一致；强候选，适合做设计交付 |

**结论**：v4 亮版下，E/G/H 最接近目标；A/C 是“旧暗调路径”的反证，B/F 说明提示词约束仍要收紧，D 判负需重出。所有结果仍是概念候选，不是 G-ART 通过。
