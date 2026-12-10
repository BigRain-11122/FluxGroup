# Qwen-Image-2512 · v7 结构化提示词规范 v1

> 2026-12-06。用于 Qwen-2512 Turbo 2steps 链（`wf_qwen_image_2512_2steps.json` 配方）。
> 与 v6 master prompts 的区别：v6 是给 SDXL 权重语法写的；Qwen 吃**自然语言的清洁分层描述**，
> 不认 `(xxx:1.2)` 权重括号，且对"笔触物理感/材质分区/光位"这些词敏感。本件把 v7 拆成可拼装四段。

## 拼装公式

```
[S] 主体 + [F] 形体 + [T] 科技 + [B] 笔触 + [L] 光色 + [subsidiaries/cph4/tools/asset_index.py] 材质 + [Q] 质感强化 + [N] 负面
```

顺序不可乱。Qwen 对前 60 个 token 权重最高，`[S]` 必须永远第一。

## 段定义

### [S] 主体（必填，第一）
```
one isolated modular <类型> exterior on a weathered concrete apron,
single standalone building, whole structure visible, three-quarter aerial view, centered
```
类型池：`repair garage` / `service kiosk` / `energy distribution hut` / `transit shelter` / `memory archive kiosk`。

### [F] 形体（管剪影）
```
clean readable silhouette, simple large masses, flat roof plates and chamfered corners,
grounded solid base, one deep dark opening as the focal void, 3-5 value bands, no fussy micro-shape
```

### [T] 科技（至少三件）
```
one small unlettered cyan indicator light, one empty module slot, one flush rivet row,
exposed conduit harness, cable trays, replaceable filter cartridge, ordered tool rail,
patch panel, visible fasteners, function before decoration, tech hidden in use-logic
```
> 2026-12-06 修正：原写 `cyan status strip` 被 Qwen 放大成 cyan 条纹铺满整栋建筑（踩一票否决红线）。
> 必须用 `small ... indicator light`，绝不用 `strip/band/trim` 这类会被放大成整条的词。

### [B] 笔触（v7 核心，欧美 3A 工作室厚涂）
```
Western AAA Studio-style thick oil-on-canvas brushwork, visible painterly strokes 8-16px along material
direction, layered impasto texture, hard-edged brush breaks at form changes,
hand-painted concept art feel, NOT digital airbrush, NOT smooth vector
```
> 关键：用 `oil-on-canvas` / `impasto` 才能把 Qwen 从"干净数字绘"推向"厚涂油画"。
> 这是 V4Q-REPAIR 缺失的那一项。

### [L] 光色（v7 核心，日式手绘动画导演配色）
```
dominant warm cream and sunlit light concrete, 70 percent warm neutral palette,
Studio Japanese Hand-drawn Animation Studio-inspired soft natural palette, warm cream #E8DCC4 and light concrete dominant,
soft sky-teal shadows limited to recesses, warm golden-hour highlights, high-key sunny daylight,
under 10 percent cool accent, clean resting areas, near-black zero
```
> 2026-12-06 修正：暖调必须前置且重复，sky-teal 限定 `limited to recesses`。
> 原版把 teal shadow 与 warm 并列写，Qwen 会平均用力导致整体偏冷偏灰。

### [subsidiaries/cph4/tools/asset_index.py] 材质分区（互不糊）
```
distinct hard-edged material zones: anodized alloy, ceramic composite panel, sealed concrete,
technical fabric, thin resin, 1-3 brush clusters each, clean boundaries, materials never blend
```

### [Q] 质感强化（去 AI 感）
```
built-world object with tool marks and repairable wear, dust only in joints, one patched panel,
one missing module, subtle film grain, lived-in but maintained, premium hand-painted game concept
```
> 2026-12-06 修正：`optical film grain` → `subtle film grain`，避免整图过脏压低干净度面。

### [N] 负面（固定）
```
text, readable letters, logo, watermark, signature, IP characters, known franchises,
neon, cyberpunk saturation, full cyan band, cyan stripe across building, cool grey cast,
plastic sheen, airbrushed smoothness, photorealistic micro-detail,
near-black, gloomy, clutter, scrap piles, grime fog, wooden stalls, pottery, bread, gable roof,
flat vector fill, cartoon chibi, multiple buildings, interior cutaway
```
> 2026-12-06 新增：`full cyan band` / `cyan stripe across building` / `cool grey cast`——针对 impasto 首测的配色失控。

## 与 V4Q-REPAIR 的差异（本版要验证的假设）

V4Q-REPAIR 用的是旧 prompt（无 `[B]` 的 impasto/oil-on-canvas、无 `[L]` 的 Japanese Hand-drawn Animation Studio 命名、无 `[Q]` 的 film grain）。
本版新增三段的目的是把"干净数字绘"推向"厚涂 + 胶片感"。**假设需实测验证**，不得预先宣称成立。

## 出图参数（锁死）

```
UNET: qwen_image_2512_fp8_e4m3fn
CLIP: qwen_2.5_vl_7b_fp8_scaled (type=qwen_image)
VAE:  qwen_image_vae
LoRA: Wuli-Qwen-Image-2512-Turbo-LoRA-2steps-V1.0-bf16 @ 1.0
Sampling: ModelSamplingAuraFlow shift=3.0
KSampler: steps=2, cfg=1.0, euler/simple, denoise=1.0
Size: 1024x1024 (EmptySD3LatentImage)
```

## 验收

过 `EVALUATION-Rubric-v1.md` 六面 ≥4 / 均分 ≥4.3 / 一票否决 0；
同一 prompt 跑 ≥2 seed 稳定者才进 shortlist。产物=G-DESIGN 概念候选。
