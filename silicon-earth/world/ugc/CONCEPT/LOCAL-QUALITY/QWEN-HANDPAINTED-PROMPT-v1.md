# Qwen 手绘卡通写实 · 可执行提示词段 v1

> 2026-12-06。中文风格锚正身=`../HAND-PAINTED-STYLE-BIBLE-v1.md`（用户定稿）。
> 本件把中文设定转成 Qwen-2512 Turbo 能执行的英文段。拼装公式 `[S]+[F]+[PAL]+[SH]+[B]+[subsidiaries/cph4/tools/asset_index.py]+[AGE]+[N]`。
> Qwen 对前 60 token 权重最高，`[S]` 永远第一；每段独立，换单体只改 `[S]`。

## [S] 主体（换单体只改这段）
```
one isolated modular <type> exterior, single standalone building, whole structure visible,
three-quarter aerial view, centered, grounded on a short heavy base
```
类型池：`repair garage` / `service kiosk` / `energy distribution hut` / `transit shelter` / `memory archive kiosk`。

## [F] 形体母题（造型语言）
```
hand-painted cartoon-realistic game concept art, simple grounded volumes, right-angle blocks
with large chamfered corners, eave cap lips, corner armour pieces, panel seams, exposed rivets,
short sturdy masses with a weighted base, parts connected by overlap and anchor logic,
no floating or intersecting pieces
```

## [PAL] 有限色板（低饱和，青灰绿主+暖橙点缀）
```
limited low-saturation palette: desaturated grey-green wall panels dominant,
warm orange used only as small accent, warm concrete grey as structural trim,
deep brown and dark rust for metal and shadow areas; muted colours,
warm and cool separated only between lit and shadow sides, no vivid pure colour
```

## [SH] 明暗（大色块三面，结构自阴影，关键）
```
form built from large flat colour blocks, three clear value zones per mass: light face,
mid face, dark face; transitions by stacked colour blocks, never soft gradient or airbrush blur;
shadows are structural self-shadow and contact AO in seams only,
NO external cast sun shadow on the ground, no long cast shadow, no baked daylight
```

## [B] 笔触（用户逐字锁死，最强权重段）
```
thick hand-painted game illustration, layered impasto and flat fill combined;
large faces laid with soft-edge flat brush, visible brush marks and slight paint overlap,
paint never smoothed flat, each face keeps 2-3 value blocks following the form;
outer silhouette and chamfer edges closed with confident hard brush strokes and clear pauses,
inner structure lines obey the light and dark zones, never black outlined;
flat brush dry-texture for concrete grain and weathering, smooth metal with strokes along
structure direction, fabric with wrinkle-following weave strokes, plants as simple point clusters
```

## [subsidiaries/cph4/tools/asset_index.py] 材质分区
```
distinct clean material zones: painted wall panel, bare concrete trim, dark metal fittings,
fabric canopy, rust accents; each zone keeps its own brush direction, boundaries hard-edged,
materials never blend into each other
```

## [AGE] 旧化（成片状，合理位置，明快）
```
wear, rust and moss only in logical places: bottom edges, corners, seams, friction points;
broad flat patches, never scattered dots, never covering the whole surface;
bright and clean overall, derelict feeling comes from structure and material, not from dirt
```

## [N] 负面（禁止项全在这里）
```
smooth 3D gradient, plastic specular highlight, even noise grain, scattered white dots,
photo texture, photorealistic micro-detail, hard-outlined thin lines everywhere, digital smudge,
soft gradient blur, airbrushed, waxy, neon, cyberpunk saturation, pure cyan band, cool grey cast,
text, letters, logo, watermark, IP characters, known franchises, wooden stalls, pottery, bread,
gable roof, near-black, gloomy, clutter, scrap piles, grime fog, flat vector, cartoon chibi,
multiple buildings, interior cutaway, long external sun shadow, cast shadow on ground
```

## 与 QWEN-V7-PROMPT-SPEC-v1 的关键差异（本版要验证）

| 项 | v7 旧 | 本版（用户定稿） |
|---|---|---|
| 主色 | warm cream dominant | 青灰绿 dominant + 暖橙点缀，低饱和 |
| 阴影结构 | high-key sunny + grounded contact shadow | **结构自阴影 + 贴缝 AO，禁外部日光投影** |
| 过渡 | Japanese Hand-drawn Animation Studio soft natural palette | 大色块三面，色块叠加，禁柔光渐变 |
| 旧化 | subtle film grain | 成片状磨损，合理位置，明快不脏 |

> 假设需实测验证，不得预先宣称成立。出图过 `EVALUATION-Rubric-v1.md` 后才呈审。

## 出图参数（锁死，与其他概念批一致）
```
qwen_image_2512_fp8_e4m3fn + Wuli-Turbo-2steps@1.0 + AuraFlow shift=3.0
qwen_2.5_vl_7b_fp8_scaled(type=qwen_image) + qwen_image_vae
steps=2 cfg=1.0 euler/simple denoise=1.0 1024²
```
