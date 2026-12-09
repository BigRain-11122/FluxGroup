# 主提示词系统 v6 · 赛博未来废土科技

> 2026-12-06 · ART-DIRECTOR-RESET。方向=`赛博未来废土科技`=高 key 阳光 + 干净工程表面 + 集成科技接口 + 轻量可修复痕迹 + 受控硬笔触。
> 本件只提供**可复制、可拼装**的提示词片段；全部为 G-DESIGN 概念候选口径，非资产、非 G-ART 通过。
> 与 v5 的关系：保留 v5「干净未来科技废土」内核，把「科技」读法收硬到赛博工程接口（非霓虹），笔触收到 8–16 px 受控刷痕。

## 拼装规则（先读）

```
云端/通用 = [P] + [FORM] + [TECH] + [WASTE] + [BRUSH] + [LIGHT] + [MAT] + ( [EXT] 或 [DETAIL] ) ；负面固定挂 [N]
本地 SDXL = 直接用下方「本地 SDXL 版」整段，不逐段拼。
低清先验 = 先用「低清验证版」跑 512 验剪影/明度/笔触方向，过了再上高清。
顺序不可乱：[P] 永远第一，[N] 永远进 negative 框，[EXT] 与 [DETAIL] 二选一。
```

---

## 1. 通用正向段 `[P]`

> 定基调与干净度。每次必挂，排在最前。

```text
cyber future-tech wasteland concept art, bright optimistic high-key daylight,
premium stylized 2.5D, clean engineered surfaces, friendly readable silhouettes,
modular alloy and sealed composite construction, large clean resting areas,
hard-edged controlled brushwork, concept candidate not final asset
```

## 2. 通用负面段 `[N]`

> 十禁全在这里，永远进 negative 框；任何片段不得夹带。

```text
text, readable letters, logos, signatures, IP characters, known franchises,
wooden stalls, wooden carts, pottery jars, bread, traditional gable roofs,
near-black shadows, cyber-neon-saturated scene, plastic sheen, airbrushed smoothness,
heavy rust fields, cluttered scrap, grime fog, flat vector fill, photo micro-detail
```

## 3. 形体段 `[FORM]`

> 管剪影与明度档，先于一切科技/细节。

```text
clean readable silhouette, simple large masses, engineered geometric volumes,
flat roof plates and chamfered corners, grounded solid base, 3-5 value ramps per role,
hard-edged form breaks, no fussy micro-shape
```

## 4. 科技层级段 `[TECH]`

> 科技藏在使用逻辑里，每件主体至少三件套。

```text
one unlettered cyan status strip, one empty module slot, one flush rivet row,
integrated interface ports, replaceable filter cartridge, ordered tool rail,
solar film canopy, function before decoration, tech hidden in use-logic
```

## 5. 废土痕迹段 `[WASTE]`

> 可修复、非废墟；痕迹只在功能位。

```text
dust only in joints, one patched panel, one missing module, spare parts on rail,
light edge wear at contact points, repairable not ruined,
no large rust fields, no trash piles, no grime fog, worn but maintained
```

## 6. 笔触段 `[BRUSH]`

> 受控硬刷痕，不是大块破旧涂抹。

```text
visible hard-edged brushwork, 8-16 px primary strokes along material direction,
3-6 px secondary edge wear, 1-3 stroke clusters per material zone,
at least 20% clean resting area, strokes survive 50% thumbnail,
no airbrush, no plastic smoothness, no noise-as-texture
```

## 7. 光色段 `[LIGHT]`

> 高 key 亮版；albedo 不带光。

```text
bright high-key sunlight, average luminance 155-190, bright group 55-70%,
dark group under 8%, near-black zero, 70% warm white and light concrete,
20% oxide teal and pale slate, accent under 10%, cyan only on emissive interfaces,
albedo carries base color plus brush only, no baked shadow or AO
```

## 8. 单体外景段 `[EXT]`

> 建筑/单件外景专用；与 `[DETAIL]` 互斥。

```text
single standalone building exterior, whole structure visible, three-quarter view,
grounded contact shadow, clean open sky background, one hero object,
centered composition, no crowd, no interior cutaway, concept art not blueprint
```

## 9. 材质区域段 `[MAT]`

> 材质分区清晰，互不糊。

```text
distinct hard-edged material zones: anodized alloy, ceramic composite panel,
sealed concrete, technical fabric, thin resin, 1-3 brush clusters each,
clean boundaries, materials never blend into each other, no bare wood, no clay
```

## 10. 局部细节段 `[DETAIL]`

> 近景/材质板专用；与 `[EXT]` 互斥。

```text
macro detail pass: flush rivets, module slot lip, status strip glow edge,
panel seam dust, chipped paint on functional corner, tool rail clamp,
label-free cartridge band, hard brush edge at material boundary
```

---

## 11. 云端模型版

> 适用 seedream_pro / frontier_flare / qwen 等云端模型；整段复制，负面另框。

```text
cyber future-tech wasteland concept art, bright optimistic high-key daylight,
premium stylized 2.5D, clean engineered surfaces, friendly readable silhouettes,
modular alloy and sealed composite construction, large clean resting areas,
clean readable silhouette, flat roof plates and chamfered corners, 3-5 value ramps,
one unlettered cyan status strip, one empty module slot, one flush rivet row,
replaceable filter cartridge, ordered tool rail, dust only in joints,
one patched panel and one missing module, repairable not ruined,
8-16 px hard-edged brushwork along material direction, 20% clean resting area,
distinct material zones of anodized alloy and ceramic composite and sealed concrete,
single standalone building exterior, three-quarter view, grounded contact shadow,
70% warm white and light concrete, 20% oxide teal and pale slate, accent under 10%,
cyan only on emissive interfaces, albedo base color plus brush only
```

```
Negative: text, readable letters, logos, IP characters, wooden stalls, pottery jars,
bread, traditional gable roofs, near-black, cyber-neon-saturated scene, plastic sheen,
airbrush, heavy rust, cluttered scrap, grime fog, flat vector, photo micro-detail
建议：1:1 或 4:3；需抠底时 transparent alpha + isSegmentation=true；单体外景用 [EXT]，近景换 [DETAIL]。
```

## 12. 本地 SDXL 版

> 适用本地 SDXL / DreamShaper 类 checkpoint；权重语法，整段复制。

```text
(best quality, cyber future-tech wasteland concept art:1.2), bright high-key sunlight,
(modular alloy kiosk, sealed composite panels:1.15), clean engineered surfaces,
(unlettered cyan status strip, empty module slots, flush rivets:1.1),
(dust only in joints, one patched panel, one missing module:1.05),
(hard-edged brushwork 8-16 px:1.15), large clean resting areas,
3-5 value ramps, 70% warm white and light concrete, centered single exterior,
no text, no logo, no IP, no wooden stall, no pottery, no bread, no gable roof,
no near-black, no neon overload, no plastic, no airbrush, no grime
```

```
Negative: text, letters, logo, watermark, IP character, wooden stall, pottery jar,
bread, gable roof, near-black, neon, plastic, airbrush, heavy rust, clutter, flat vector
建议：1024×1024，steps 28-34，CFG 6.5-7.5，DPM++ 2M Karras；概念图阶段 Hires 关；主体漂移则降权重重出。
```

## 13. 低清验证版

> 512 先跑，只验剪影/明度/笔触方向，不合格直接弃，别上高清。

```text
fast thumbnail check, cyber future-tech wasteland, bright high-key sunlight,
clean readable silhouette, simple large masses, modular alloy and composite,
one empty module slot and one cyan status strip, 8-16 px hard brushwork,
3-5 value ramps, no near-black, no text, no neon, no plastic, no airbrush
```

```
Negative: text, IP, wooden stall, pottery, bread, gable roof, near-black,
neon, plastic, airbrush, grime, clutter
建议：512×512，steps 12-16，CFG 7。判据：50% 缩略后剪影可辨、笔触方向可读、无十禁元素；任一不过即弃。
```

---

## 十禁 · 中章元素（任何片段都不得夹带）

| 中文 | 负面 token（写进 `[N]`） |
|---|---|
| 文字 | `text, readable letters, logos, signatures` |
| IP 角色 | `IP characters, known franchises` |
| 木质摊位 | `wooden stalls, wooden carts` |
| 陶罐 | `pottery jars` |
| 面包 | `bread` |
| 传统人字屋 | `traditional gable roofs` |
| 近黑 | `near-black shadows` |
| 赛博霓虹铺满 | `cyber-neon-saturated scene` |
| 塑料感 | `plastic sheen, airbrushed smoothness` |
| 空气刷 | `airbrushed, airbrush` |

## 出图硬判据

1. 一眼读成「赛博工程科技」，不是旧集市、不是霓虹夜市。
2. 一眼读成「废土可修复」，不是无菌科幻、不是垃圾堆。
3. 高 key 干净、大面留白 ≥20%；笔触 50% 缩略仍读得出方向。
4. 无可读文字、无 IP、无近黑、无十禁中章元素。
5. 概念候选，不冒充资产、不冒充 G-ART 通过。
