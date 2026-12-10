# 美式三维动画工作室级美学专家结论 v1（本地出图天花板专项）

> 2026-12-06。用户令「拉高精度和艺术性，拉起所有专家」。本件=美式三维动画工作室美学专家深研结论，
> 证据源：Western 3D Animation Studio Research 2003 SIGGRAPH(SSS)、RenderMan Stylization at Western 3D Animation Studio、Cartoon Brew Painterly CG、
> The Art of Western 3D Animation Studio Colorscripts、Western Animation Studio 十二原则 Appeal、学院派 notan 三值；本地 EVALUATION-v5 / STYLE-MATRIX-v1 / STYLE-BIBLE-v1。

## 一、12 条原理→AI 可执行 token（浓缩版）

| 原理 | 关键 token |
|---|---|
| 形状语言 | `square-dominant mass with large generous chamfered corners, one circular focal vent as friendly counterpoint, one rising diagonal eave, friendly yet sturdy, never toy-like` |
| 剪影可读性 | `bold readable silhouette, one deep dark opening as focal void, one strong diagonal, thumbnail-legible` |
| Appeal（记忆钩） | `appealing utilitarian character, weighted lower base, slightly overhanging cap like a brow, one asymmetric hook, magnetic and memorable` |
| notan 三值 | `notan-style three-value grouping per mass, light/mid/dark face, 3-5 value steps, hierarchy by value not saturation` |
| form≠cast shadow | `structural form shadow and core shadow only, AO in seams, NO external cast sun shadow, no ground shadow` |
| 暖反弹光 GI | `warm bounced reflected light as a discrete block inside the dark face, one thin cool rim on upper chamfers` |
| SSS 风格化译法 | `one warmer opaque band on the fabric panel at grazing edge, hard-edged, never blurred`（不写 literal subsurface scattering） |
| 色彩脚本 | `one reserved warm accent concentrated at focal zone, subdued surrounding masses` |
| 风格化材质 | `hand-painted clean colour transitions, minimal noise, stylized material truth over photographic detail` |
| 手绘不完美 | `confident outer edge with subtle line-weight variation, controlled painterly edge variation` |
| 叙事性旧化 | `two or three broad flat wear patches at friction points, chipped paint reveals base coat` |
| 功能先于装饰 | `replaceable filter cartridge, flush rivet row, exposed conduit, ordered tool rail` |

## 二、完整正向提示词（变体 A · 造型 Appeal 主用）

```
[S] one isolated modular repair garage exterior, single standalone building, whole structure visible,
three-quarter aerial view, centered, grounded on a short heavy base, clean empty background, no ground shadow.
[FX] premium feature-animation concept art, strong shape language: square-dominant mass with large generous
chamfered corners, one circular focal vent as a friendly counterpoint, one rising diagonal eave cap giving direction;
appealing utilitarian character, weighted lower base, slightly overhanging cap like a brow, one asymmetric hook,
magnetic and memorable, never bland, never cute or toy-like; bold readable silhouette that still reads at 50 percent
thumbnail, one deep dark opening as the focal void, large simple masses, no fussy micro-shape,
replaceable filter cartridge and flush rivet row, function before decoration.
[PAL] limited low-saturation palette: desaturated grey-green wall panels dominant, warm orange used only as small
accent, warm concrete grey as structural trim, deep brown and dark rust for metal and shadow areas; muted colours,
warm and cool separated only between lit and shadow sides, no vivid pure colour.
[SH] form built from large flat colour blocks, notan-style three-value grouping per mass: light face, mid face,
dark face, 3-5 value steps total; transitions by stacked colour blocks, never soft gradient or airbrush blur;
shadows are structural self-shadow and contact AO in seams only, NO external cast sun shadow on the ground,
no long cast shadow, no baked daylight; warm bounced reflected light as one discrete block inside the dark face,
one thin cool rim along upper chamfers, one matte light-catching plane but no glossy specular dot.
[B] thick hand-painted game illustration, layered impasto and flat fill combined; large faces laid with soft-edge
flat brush, visible brush marks and slight paint overlap, paint never smoothed flat, each face keeps 2-3 value
blocks following the form; outer silhouette and chamfer edges closed with confident hard brush strokes and clear
pauses, subtle line-weight variation, interior structure carried by value changes not black contour; flat brush
dry-texture for concrete grain, metal with strokes along structure direction, fabric with wrinkle-following weave
strokes, plants as simple point clusters.
[subsidiaries/cph4/tools/asset_index.py] distinct clean material zones: painted wall panel, bare concrete trim, dark metal fittings, fabric canopy,
rust accents; each zone keeps its own brush direction, boundaries hard-edged, materials never blend into each
other, hand-painted clean colour transitions, minimal noise, stylized material truth over photographic detail.
[AGE] wear, rust and moss only in logical places: bottom edges, corners, seams, friction points; two or three
broad flat patches, never scattered dots, never covering the whole surface, chipped paint reveals base coat;
bright and clean overall, derelict feeling comes from structure and material, not from dirt.
```
（变体 B=强化光叙事明暗、变体 C=强化材质可信度，全文见本轮专家输出；可按需拼装）

## 三、负面词增量（拼进现有 [N]）
- 品牌漂移：`Western 3D Animation Studio-brand look, Western Animation Studio-style character, generic cute 3D toy, plastic figurine, chibi, mascot, prop sheet, object collection, multiple buildings`
- 柔焦塑料：`airbrushed gradient, soft-focus falloff, smooth 3D render, waxy subsurface blur, glossy specular bloom, wet shine`
- 投影违规：`cast sun shadow, long ground shadow, baked daylight shadow, drop shadow on floor`
- 色板失控：`high saturation, neon cyan strip, cyan band across building, cool grey cast, purple-pink wash, near-black shadow`
- 结构漂移：`floating parts, intersecting panels, gable roof, wooden stall, pottery, text, logo`

## 四、10 个冲突点的核心结论（详见专家输出）

1. **永不写品牌词 `Western 3D Animation Studio-like`**——本地 STYLE-MATRIX STYLE-D 已实证主体漂移成道具表；全部换成描述性 token。
2. **光叙事移到物体表面**：form/core shadow + 暗面暖反弹块 + 上倒角冷边光——完美规避"不画外部投影"约束。
3. **低sat下的层级靠明度+色温**，不靠饱和；暖橙只集中焦点洞口。
4. **反弹光离散成硬边色块**，不写 literal SSS/airbrush。
5. **保留结构逻辑、放弃照片微细节**。
6. **深褐暗锈≠near-black**：暗面偏暖不死黑。
7. **大倒角=方与圆的桥**，加一个圆形焦点通风口作亲和载体，`never toy-like`。
8. **旧化从面积改为位置叙事**，exactly two broad flat wear patches。
9. **matte 亮面替代塑料高光点**。
10. **量化 token**（one/two or three/under 10 percent），关键否定词前置。

## 五、执行口径（等其余专家融合后统一出图）
链锁 qwen2512 + Wuli-Turbo-2steps，steps=4/cfg=1.0/euler/shift=3（EVALUATION-v5 甜点）；1536² + 4x-UltraSharp；
每变体 ≥2 seed，过 rubric 六面 ≥4、均分 ≥4.3、一票否决 0 才呈审；G-DESIGN 概念候选。
