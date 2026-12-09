# 天花板级融合提示词 v1（三专家合流·提示词工程产出）

> 2026-12-06。用户令拉起全专家做本地天花板。本件=提示词工程维度，融合三份专家结论：
> 美式三维动画工作室美学(EXPERT-WESTERN-3D-STUDIO-AESTHETICS-v1) + 建筑结构(EXPERT-ARCH-STRUCTURE-v1) + 色彩概念(EXPERT-COLOR-CONCEPT-v1)。
> 未融合的 ComfyUI 节点链 / LoRA 微调专家结论回来后补 §五。

## 融合逻辑（三专家如何互补）

| 专家 | 贡献维度 | 解决什么 |
|---|---|---|
| 美式三维动画工作室 | 形状语言/Appeal/notan/暖反弹光/禁品牌词 | **艺术性**——为什么"高级"不"玩具" |
| 建筑结构 | 力传递可见/70-30留白/尺度线索/搭接三级/8母题 | **可信度**——为什么"真实可建造"不"AI糊堆" |
| 色彩概念 | 精确hex/三面L矩阵/色相微移/暗部降饱和 | **精度**——为什么"低饱和但不脏" |

三者共用一条主线：**层级靠明度+色温，不靠饱和；光叙事在物体表面，不在地面投影；结构讲史，细节只在功能带**。这与用户定稿风格圣经完全一致，无冲突。

## 融合后的正向段（可直接拼装，[S]置顶）

```
[S-主体] one isolated modular <type> exterior, single standalone building, whole structure visible,
three-quarter aerial view from front-left, centered, grounded on a short heavy hazard-striped concrete plinth,
clean empty neutral background, no ground shadow.

[FX-形状语言与Appeal] premium feature-animation concept art, strong shape language: square-dominant squat mass
with large generous chamfered corners, one circular focal vent as a friendly counterpoint, one rising diagonal
eave cap giving direction; appealing utilitarian character, weighted lower base, slightly overhanging cap like a brow,
magnetic and memorable, bold readable silhouette that still reads at 50 percent thumbnail, one deep dark opening
as the focal void, large simple masses, no fussy micro-shape, never cute or toy-like, never a prop sheet.

[ST-结构逻辑与尺度] the building reads as a functioning machine: load-bearing chamfered corner posts, continuous
deep roof coping wrapping all four sides with deliberate weight transfer roof-to-corners-to-foundation, large
desaturated teal-gray-green steel panels with crisp seams, every seam bridged by a raised cover strip, overlapping
lap plates fixed with exposed bolt rows, protective corner guards, detail concentrated only at joints hatches and
equipment mounts, 70 percent clean wall fields; visible intake and exhaust, conduit runs with proper bends and clamps
returning into the wall, a hinged maintenance hatch, a two-meter access door and one-meter safety railing giving
human scale, no floating parts, tight dark contact shadow under the base.

[PAL-精确色板] strictly limited low-chroma palette: dominant blue-gray-green wall cladding [lit #94A89A, mid
#7A9083, shaded #586B66] 55 percent, warm-gray concrete trim [#C9BFAD, #A89E8E, #7E7669] 24 percent, dark brown
rusted structural metal [#6E5342, #4E3B32, #382C27] 10 percent, sparse warm orange accents [#D98A4E, #B96F3C]
under 9 percent concentrated only at door and warning bands, high-key highlights [#E4E0D3, #E8B27A] 2 percent;
muted earthy low saturation, clean not muddy, no gray wash, no pure black.

[SH-三面分区与光叙事] three large flat value planes only — lit face mid-tone face shadow face — separated by hard
structural edges at corners trim returns and panel seams, notan-style value grouping, value ladder L62 L52 L38 with
adjacent gap 10-14 and total span 24, no soft gradients no airbrush no glow; structural self-shadow: overhang window
returns and inset panels cast exact hard-edged shadow shapes, ambient occlusion only inside seams; warm-cool contrast
carried by tiny hue drift never added saturation — sunlit faces shift toward yellow-green, shadow faces shift toward
cyan-green while chroma stays equal or lower, warm bounced reflected light as one discrete hard-edged block low in
the dark face, one thin cool rim light along upper chamfers, one readable matte highlight plane no glossy specular dot;
light narrative lives on the object, NO external cast sun shadow, no ground shadow, no baked daylight.

[B-手绘笔触] thick hand-painted game illustration, layered impasto and flat fill combined; large faces laid with
soft-edge flat brush, visible brush marks and slight paint overlap, paint never smoothed flat, each face keeps 2-3
value blocks following the form; outer silhouette and chamfer edges closed with confident hard brush strokes and
clear pauses, subtle line-weight variation, interior structure carried by value changes not black contour; concrete
dry-brushed grain, metal long strokes dragged along structure direction, fabric wrinkle-following weave strokes,
controlled painterly edge variation, imperfect hand-drawn edge, never vector-clean.

[AGE-叙事性旧化] the building itself tells the story: a door frame rebuilt three times in misaligned nested outlines,
a retrofitted open cable tray bolted crookedly with cables entering a cut hole, one former window sealed with
slightly different concrete, warm safety orange open markers on hatches; rust blooming outward and downward from
every bolt head and seam as two or three broad flat patches, never scattered dots, polished traffic band on one
corner, bright clean resting areas dominant, derelict feeling from structure and material not dirt.
```

## 负面段（三专家负面合并去重）
```
Western 3D Animation Studio-brand look, Western Animation Studio-style character, generic cute 3D toy, plastic figurine, chibi, mascot, prop sheet,
object collection, multiple buildings, airbrushed gradient, soft-focus falloff, smooth 3D render, waxy subsurface
blur, glossy specular bloom, wet shine, cast sun shadow, long ground shadow, baked daylight shadow, drop shadow
on floor, high saturation, neon, neon cyan strip, cyan band across building, pure cyan band, cool grey cast,
purple-pink wash, near-black shadow, crushed blacks, photo texture, photorealistic micro-detail, uniform noise
grain, scattered white dots, digital smudge, flat vector fill, thin black outline everywhere, floating parts,
hovering, detached shadow, intersecting geometry, impossible overlaps, unclosable seams, plates passing through
walls, random greeble noise, visual clutter, tangents, gable roof, wooden stall, pottery, bread, text, glyph,
logo, watermark, cropped edges
```

## 执行参数（EVALUATION-v5 机械实测甜点）
qwen2512_fp8 + Wuli-Turbo-2steps + AuraFlow shift3 + steps4 + cfg1.0 + euler + 1536² + 纯底；
概念稿再过 4x-UltraSharp。每变体 ≥2 seed，过 rubric 六面≥4/均分≥4.3/一票否决0才呈审。

## 五、待补（ComfyUI/LoRA 专家回来后）
- 节点链专家：DetailDaemon / IC-Light / 两阶段超分 / CFG 调度能否进一步拉精度
- LoRA 专家：是否训一个建筑风格 LoRA 固化风格（vs 只优化提示词的 ROI）
