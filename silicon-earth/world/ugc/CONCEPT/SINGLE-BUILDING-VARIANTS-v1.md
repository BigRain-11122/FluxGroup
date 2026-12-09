# 单体建筑变体 Prompt 卡 v1（12 张）

> 日期：2026-12-06 · 性质：**概念候选 prompt 卡**。只写本件；不改代码、契约、门禁、世界数据，不出图、不冒充 G-ART 通过。
> 参考图：`C:\Users\Dasheng\.codely\temp\0f997b51-4c1a-576f-9ec7-9bb47061a35c\image.png`（只读研究，未改动）。
> 先读依据：`DESIGN-DIRECTION-v5-CLEAN-FUTURE-WASTELAND.md`、`BRUSHWORK-REFERENCE-v1.md`、`STYLE-MATRIX-v1.md`、`FACTION-VISUAL-SYSTEM-v1.md`、`REGION-KEY-ART-v1.md`。
> 权威链沿用 `REGION-KEY-ART-v1.md §0`：`art-world-v1.json` > `style.json` > D24 > WORLD-UNDERSTANDING / SILICON-WORLD-PLAY > 本目录上游件 > 本件。数值冲突向上让位。
> 范围：**单栋可复用建筑**，不是区域关键场景 vignette；每张卡只出一件主体，透明底、无背景、无人。

---

## 0 共用口径（十二张卡逐张继承）

### 0.1 参考图可取 / 不可取

**只取四件事**（用户指定）：

1. **厚笔触**：混凝土短促点擦、金属横向拖拽、织物沿折缝长线；硬边选区式材质分区，笔触沿受力方向，不靠噪点做旧。
2. **模块化**：包边、铆接、面板拼接、可替换件的体块逻辑；不同材质互不互糊。
3. **功能痕迹**：尘只在缝里，掉漆只在关节与磨损角，一块补丁板、一处缺模块；留白区域干净。
4. **维修叙事**：开口维修位、可拆件、被反复改过的工位——"能修、正在修、还没修完"。

**明确不取**（照搬即判负）：

参考图上的齿轮圆牌与任何可读文字、橙白条纹篷、卫星碟、黄黑底座的橙色关节机械臂、画面中的小机器人角色、屋顶四只带字风扇的具体造型、藤蔓覆盖面积、那块斜靠的告示牌。只保留笔触语言与功能逻辑，不保留具体道具与图形。

### 0.2 硬锁

| 项 | 值 |
|---|---|
| 投影 / 机位 | orthographic，Euler X55 / Y25 / Z0，零透视收敛；orthoSize 13，distance 44 m；只许 pan，禁 zoom/yaw |
| 栅格 / 尺寸 | 结构 0.25 m、细节 0.125 m、路缘 0.15 m、高度吸附 0.05 m；朝向仅 0/90/180/270°；PPU 96；正方形 1:1 / 1152×1152；真透明 alpha |
| 门尺度 | 通行 / 维修开口恒为 1.6×2.2 m，不随风格缩放 |
| 三段剪影 | ①地面接触线 ②中段功能槽（唯一强斜线所在层）③顶部记忆钩（全件恰好 1 个，占不透明像素 3–12%，只在上半部） |
| 明度 | 平均 key 155–190；亮组 55–70%；暗组 ≤8%，近黑 0–1%；三档 180–200 / 95–145 / 35–70，暗为暗青不是纯黑 |
| 色脚本 | 70/20/10：70% `ashConcrete #8B8577`、`sootCharcoal #202624`、`slateTeal #4A5D5B`；20% `patinaCream #C8BEA6`；≤10% 点缀 `rustAccent #8A4A32`（仅关节/掉漆）、`ochreAccent #B89346`（仅工程警示）、`sageWeeds #68725E`（≤2%，仅缝内）；`signalAccent #6FD3D6` ≤1% 且只在唯一 EMISSIVE 接口槽，哑光 |
| 科技可读性 | 每栋至少 1 个无字接口、1 个空模块槽、1 条低饱和青状态带或状态点；科技藏在使用逻辑里 |
| 废土可读性 | 一块补丁板 + 一处缺模块 + 缝内积尘；**不用大面积锈蚀、不用垃圾堆** |
| 留白 / 笔触 | ≥20%（v5 主体建议 ≥25%）不透明面积为无笔触留白；主笔 8–24 px（洁净面板优先 8–16 px）、次笔 3–8 px；每材质区 1–3 簇、全件 ≤8 簇；50% 缩略仍可指认方向 |
| albedo | 只含基色 + 笔触；不带光、AO、接触影、投影、窗光；跨材质渐变 ≤1% |
| 材质族 | 每栋 ≤6 族且 ⊆ 六族：掉漆搪瓷/氧化钢、铆接镀锌板、风化混凝土、厚帆布篷、铸树脂机器人壳、阴影语言 |
| 势力口径 | 建筑语言/材料/强调色为【DESIGN】提案，势力目标与冲突为【INFERRED】，均不进正典；不新增势力、不改数值 |

### 0.3 共用负面词（英文，十二张卡逐张整段继承）

```text
photorealistic, 3d render, octane, CGI, plastic, waxy, airbrushed, beauty filter,
glossy, oily sheen, oversaturated, candy colours, pastel palette, rainbow tones,
neon, cyberpunk, holographic sign, glowing billboard, HDR bloom, window glow,
baked shadow, baked highlight, contact shadow, cast shadow in base colour,
cross-material gradient, blended materials, wrong material region, random glow,
text, letters, glyphs, numbers, symbols, unreadable lettering, mojibake,
pseudo-text, fake characters, logo, watermark, signature, people, characters, animals,
perspective distortion, fisheye, multiple objects, extra parts, floating pieces,
altered silhouette, new protrusion, double outline, broken contour, heavy black outline,
flat vector, pure flat colour, no brush texture, micro-photo detail, noise grain,
grid, frame, border, background scenery, landscape, sky, blurry, low quality, jpeg artifacts,
heavy rust, rust overload, cluttered scrap, oily machinery, medieval props, wooden cart,
pottery, bread, thatch, cobblestone, gable cottage, dark smoky sky, grimy alley
```

### 0.4 出图参数建议

- **Seedream Pro**：直接粘贴每张卡的英文 prompt；`auto_route=false` 如需锁定风格路线。
- **本地通用**：`sd_xl_base_1.0 / 30 steps / cfg7 / dpmpp_2m-karras` 为基准（STYLE-C 材质诚实路线），提示词中的 high-key 段必须保留；`animagine-xl-4.0 / 28 steps / cfg6` 可得干净赛璐璐变体。
- **避坑**：`DreamShaperXL_Lightning / 8 steps / cfg2` 在本组 prompt 下实测易回暗偏工业（STYLE-A 反例）；若必须使用，把 `bright optimistic sunny high-key, average key 155-190` 前置并加权。
- 全部结果写入概念候选区，标注 `[INFERRED]` / `[DESIGN]`，不作为资产采用。

---

## 01 · 维修铺（Repair Bay）

**归属 / 一句话**：跨区可复用的开放维修位；功能母题 = 修。参照 v5 §5 第二重出主体，但**不复刻参考图那只橙色机械臂与条纹篷**。

**参考图可取元素**：混凝土坪与金属包边上方向明确的厚笔触；面板拼接与包边逻辑；缝内积尘与一块补丁板；敞开洞口内"正在修、还没修完"的状态。不取齿轮牌、条纹篷、卫星碟、黄黑底座臂、小机器人、任何文字。

**v5 改写**：高 key 雨后初晴，开放式维修口；氧化钢与密封复合板，无重锈、无油污；三个空挂槽 + 一条浅青状态带只落在唯一接口；一只无字三段服务臂夹持通用模块（抽象服务工具，不是参考图道具）；≥25% 干净留白。

**三件套剪影**
1. 地面接触线：风化混凝土维修坪，0.15 m 路缘，正面 1.6×2.2 m 开放维修口；右侧整块留白不落笔触。
2. 中段功能槽：三段式氧化钢服务臂从侧墙斜插向维修口，夹一枚无字通用模块；**全件唯一强斜线**，长度超过门宽一半；臂下三只空挂槽。
3. 顶部记忆钩：屋顶一块**偏置**无字规格板，仅几何分区与 3–5 档明度，占不透明像素 3–12%。

**材质 / 色位**：70% 混凝土坪 + 板岩青钢 + 炭青洞口；20% 旧 cream 檐衬与规格板受光边；≤10% rust 只在臂关节与掉漆边、ochre 只在维修口警示角、sage ≤2% 只在坪缝；signal cyan ≤1% 只在唯一挂槽（EMISSIVE，哑光）。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `striped awning, gear roundel, satellite dish, orange articulated robot arm, hazard-ring base, mascot robot, written shop sign, greasy tools, heavy rust patch, oil puddle`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: an open repair bay of a clean future-tech wasteland, bright optimistic sunny high-key. A weathered concrete repair apron with a 0.15 m curb and one 1.6 by 2.2 metre open maintenance bay cut into its front face; the right side is clean resting space. A three-segment oxidised-steel service arm juts diagonally from the side wall toward the bay and holds one unlettered generic module; this is the only strong diagonal in the image, longer than half the door width. Three empty hanging slots sit under the arm. On the roof, one offset unlettered specification plate with geometric divisions only. The silhouette reads as apron, diagonal service arm, offset plate. Engineered surfaces, one patched panel, one missing module, dust only in joints, no heavy rust.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on plate lit edge and awning lining; accents under 10% total, rust #8A4A32 only on arm joints and chipped edges, ochre #B89346 only on bay warning corner, sage #68725E under 2% in apron joints, one signal cyan #6FD3D6 mark under 1% on the single slot only, matte. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190, bright 55-70%, dark under 8%.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along metal and concrete direction, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no watermark, no people, no striped awning, no gear sign, no satellite dish, no orange robot arm, no mascot, no neon, no candy colours.
```

---

## 02 · 街角服务亭（Corner Service Kiosk）

**归属 / 一句话**：R06 / 通用街角小体量服务点；功能母题 = 帮。无主小生意的干净版本，不是旧集市摊车。

**参考图可取元素**：转角体块与厚包边的块面笔触；技术织物檐的折缝长线；服务开口内的空槽与可取放痕迹；缝内草与尘只落在功能位。不取条纹篷、圆牌、可读价签、具体商品。

**v5 改写**：切角小亭，密封复合板与铆接镀锌板；一条低饱和青状态带只在一个服务槽；一处空模块槽；一处补丁板；亭前保留大面积干净留白。

**三件套剪影**
1. 地面接触线：切角风化混凝土基座，0.15 m 路缘，1.6×2.2 m 服务开口；正面留白 ≥25%。
2. 中段功能槽：一侧上翻技术织物檐，檐下一根斜撑指向服务台——**全件唯一强斜线**，长度超过台宽一半；台上三只空槽。
3. 顶部记忆钩：顶一只**偏置**无字信号片，几何分区、不发光，占不透明像素 3–12%。

**材质 / 色位**：70% 混凝土 + 板岩青金属 + 炭青檐下；20% cream 织物折面；≤10% rust 只在檐关节、ochre 只在切角警示、sage ≤2% 只在基座缝；cyan ≤1% 只在服务槽。三档明度保留。

**负向词**：公共整段 + `striped awning, round gear badge, shop sign, written price tag, merchandise pile, vending screen, night-market glow, festive bunting, toy-cute proportions`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: a small corner service kiosk of a clean future-tech wasteland, bright optimistic sunny high-key. A chamfered weathered-concrete plinth with a 0.15 m curb and one 1.6 by 2.2 metre service opening; the front is mostly clean resting space. A folded technical-fabric visor lifts on one side, supported by one diagonal strut aiming at the counter; this is the only strong diagonal in the image and is longer than half the counter width. Three empty slots sit on the counter. On top, one offset unlettered signal tab with geometric divisions, not glowing. The silhouette reads as chamfered plinth, diagonal strut, offset tab. Sealed composite panels, riveted sheet, one patched panel, one missing module, dust only in joints, no heavy rust.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on fabric lit folds; accents under 10% total, rust #8A4A32 only on visor joints, ochre #B89346 only on the chamfer warning corner, sage #68725E under 2% in plinth joints, one signal cyan #6FD3D6 mark under 1% on the single service slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along folds and panel edges, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no striped awning, no gear badge, no merchandise, no neon, no candy colours.
```

---

## 03 · 能源站（Compact Energy Node）

**归属 / 一句话**：R04 能量方新站路线的紧凑模块版本；功能母题 = 修班次（空值班位）。

**参考图可取元素**：屋顶设备块的横向拖拽笔触与包边；管线的方向性笔触；接缝积尘与一处补丁；"灯还亮着但没人看护"的功能痕迹。不取卫星碟、橙色臂、可读表字、重锈桶。

**v5 改写**：紧凑绝缘白站体 + 电导黄工程警示（哑光，不烧白）；侧挂可更换滤波匣；一处空值班位（无人）；青色只在唯一接口，不做发光厂房。

**三件套剪影**
1. 地面接触线：混凝土场坪，0.15 m 路缘，1.6×2.2 m 通行开口；坪上一只**空凳位标记**与大面积留白。
2. 中段功能槽：紧凑站体侧面一条水平导管与一只可更换滤波匣；一根斜向检修撑杆——**全件唯一强斜线**，长于门宽一半。
3. 顶部记忆钩：顶一只**单只**偏置排热帽（避免对称双烟囱），仅几何分区，占不透明像素 3–12%。

**材质 / 色位**：70% 混凝土 + 板岩青钢管 + 炭青管槽；20% 绝缘 cream 陶瓷与帽沿受光边；≤10% rust 只在管关节、ochre 只在一道哑光警示带、sage ≤2% 只在坪缝；cyan ≤1% 只在 `meter` 型唯一接口槽（本卡不画字）。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `glowing telecom tower, cyan neon sign, lit windows, glowing switchboard, two equal chimneys, rust drums, a person seated, worker figure, electric arc, holographic meter, symmetrical transformer yard`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: a compact energy node of a clean future-tech wasteland, bright optimistic sunny high-key. A concrete yard with a 0.15 m curb and one 1.6 by 2.2 metre passage opening; on the yard one empty unoccupied stool marker and mostly clean resting space. A compact insulated station block carries one horizontal conduit and one replaceable filter cartridge on its flank; one diagonal inspection strut leans against it, the only strong diagonal in the image, longer than half the door width. On top sits one offset single exhaust cowl, never a symmetrical pair, with geometric divisions only. The silhouette reads as yard with an empty seat, conduit and strut, one cowl. One patched panel, one missing module, dust only in joints, no heavy rust, no lit windows.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on insulator ceramic and cowl lit edge; accents under 10% total, rust #8A4A32 only on conduit joints, ochre #B89346 only on one matte warning band, sage #68725E under 2% in yard joints, one signal cyan #6FD3D6 mark under 1% on the single meter slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along pipe and panel direction, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no neon, no glowing tower, no rust drums, no candy colours.
```

---

## 04 · 协议校准庭（Protocol Calibration Court）

**归属 / 一句话**：R01 协议方；功能母题 = 教规格。v5 §5 第三重出主体，按 REGION-KEY-ART R01 缩为单栋。

**参考图可取元素**：三级台基与金属包边的块面笔触；面板几何分区；关节处掉漆与缝内积尘；"校准即维修"的功能叙事。不取齿轮圆牌、条纹篷、可读证书与编号。

**v5 改写**：高 key 中性色露天校准庭，冷灰混凝土 + 阳极氧化铝 + 硅片银；规格青只标标准件且仅在唯一槽；无字标准板；一块补丁板、一处缺模块。

**三件套剪影**
1. 地面接触线：三级风化混凝土台基，0.15 m 路缘，正面 1.6×2.2 m 入门闸；台基一侧留白 ≥25%。
2. 中段功能槽：瘦高氧化钢校准门框；一条单侧斜臂从框顶插向入门闸并夹住一枚无字通用样件——**全件唯一强斜线**，长于框宽一半。
3. 顶部记忆钩：门框顶一块**偏置**开口标准板，无字，仅 3–5 档几何明度，占不透明像素 3–12%。

**材质 / 色位**：70% 冷灰混凝土 + 炭青框暗部 + 板岩青金属；20% cream 标准板受光边与教学檐内衬；≤10% rust 只在斜臂关节、ochre 只在台基警示角、sage ≤2% 只在台基缝；cyan ≤1% 只在入门闸安装槽。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `lettered certificate, stamped serial number, glowing chip screen, holographic code rain, symmetrical twin arms, second awning, mascot robot, bright teal-and-orange wash, written verdict`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: an open-air calibration court of a standards authority in a clean future-tech wasteland, bright optimistic sunny high-key. A three-step weathered concrete dais with a 0.15 m curb and one 1.6 by 2.2 metre entry gate in its front face; one side of the dais is clean resting space. A tall narrow oxidised-steel calibration frame rises from the dais; a single diagonal arm descends from the frame top toward the gate and grips one unlettered generic sample piece; this is the only strong diagonal in the image and is longer than half the frame width. On top of the frame sits one offset open standard plate, geometric divisions only, no writing. The silhouette reads as dais, diagonal arm, offset plate. Cold grey concrete, anodised aluminium, one patched panel, one missing module, dust only in joints, no heavy rust.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on the plate lit edge and teaching-viser lining; accents under 10% total, rust #8A4A32 only on arm joints and chipped edges, ochre #B89346 only on dais warning corners, sage #68725E under 2% in dais joints, one signal cyan #6FD3D6 mark under 1% on the single installation slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along concrete and steel direction, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no written certificate, no glowing screen, no neon, no candy colours.
```

---

## 05 · 居住单元（Modular Dwelling Unit）

**归属 / 一句话**：R06 新人落脚的模块化居住单元；功能母题 = 在场（有人住过、还没住稳）。

**参考图可取元素**：模块墙板的拼接笔触与包边；折缝方向的织物笔触；缝内尘与一块补丁板；"被使用沉淀而成"的居住痕迹。不取门牌文字、生活小道具堆料、人物、可读字。

**v5 改写**：单人/双人密封复合舱，外挂设备轨与三只空挂槽；窗槽为暗青不发光；一处缺模块、一块补丁板；低饱和再生色只做补丁差异，不做贫困符号。

**三件套剪影**
1. 地面接触线：小混凝土台基，0.15 m 路缘，1.6×2.2 m 入口；入口旁整块留白。
2. 中段功能槽：侧向外挂设备轨 + 一片折叠织物雨檐；一根斜撑——**全件唯一强斜线**，长于门宽一半；轨上三只空槽。
3. 顶部记忆钩：顶一只**偏置**无字设备帽，仅几何分区，占不透明像素 3–12%。

**材质 / 色位**：70% 混凝土 + 板岩青复合板 + 炭青窗槽；20% cream 织物与舱板受光边；≤10% rust 只在轨关节、ochre 只在门槛警示角、sage ≤2% 只在台基缝；cyan ≤1% 只在唯一外挂槽。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `written doorplate, number tag, furniture clutter, glowing window, warm lamp in window, person at door, laundry lines, slum pile, pastel interior, toy-dollhouse proportions`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: one modular dwelling unit of a clean future-tech wasteland, bright optimistic sunny high-key. A small weathered-concrete plinth with a 0.15 m curb and one 1.6 by 2.2 metre entrance; clean resting space beside the entrance. A sealed composite pod carries an external equipment rail and a folded technical-fabric rain visor; one diagonal strut supports the visor, the only strong diagonal in the image and longer than half the door width. Three empty slots on the rail. On top, one offset unlettered equipment cap, geometric divisions only. The silhouette reads as plinth, rail with diagonal strut, offset cap. Dark teal unlit window recess, one patch panel, one missing module, dust only in joints, no heavy rust, no people.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on fabric folds and pod lit edges; accents under 10% total, rust #8A4A32 only on rail joints, ochre #B89346 only on threshold warning corner, sage #68725E under 2% in plinth joints, one signal cyan #6FD3D6 mark under 1% on the single rail slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along panel and fold direction, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no written doorplate, no lit window, no neon, no candy colours.
```

---

## 06 · 储能站（Cartridge Storage Node）

**归属 / 一句话**：R04 能量方储能模块；功能母题 = 替班与缺口（少一格）。

**参考图可取元素**：屋顶成组方块的包边与横向笔触——**只抽象为密封匣阵列**，不复刻其数量、风扇造型与可读标记；金属与混凝土的硬边分区；缝内积尘与补丁；"缺一件"的维修叙事。不取卫星碟、具体仪器、文字。

**v5 改写**：一排密封储能匣阵列，一格被抽出成空位、一格补丁板；低饱和绝缘白与板岩青；青色只在承托槽；无发光电池、无霓虹充能条。

**三件套剪影**
1. 地面接触线：混凝土基座，0.15 m 路缘，1.6×2.2 m 检修口；基座右侧留白 ≥25%。
2. 中段功能槽：一排密封匣中**一只被抽出并斜向悬停**，露出暗青空腔——**全件唯一强斜线**，长于匣宽一半；下方为承托槽。
3. 顶部记忆钩：顶一只**偏置**无字汇流帽，不做对称双塔，占不透明像素 3–12%。

**材质 / 色位**：70% 混凝土 + 板岩青匣壳 + 炭青空腔；20% cream 匣面受光边与织物遮蔽；≤10% rust 只在匣滑轨、ochre 只在承托警示角、sage ≤2% 只在基座缝；cyan ≤1% 只在唯一承托槽。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `glowing battery, electric arc, neon charge bar, holographic readout, numbers on cartridges, symmetric twin towers, exposed cables clutter, written warning stencil, second extracted cartridge, lit screen`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: a cartridge storage node of a clean future-tech wasteland, bright optimistic sunny high-key. A concrete plinth with a 0.15 m curb and one 1.6 by 2.2 metre maintenance opening; the right side is clean resting space. A row of sealed storage cartridges on a rack; one single cartridge is pulled out and suspended at a diagonal angle revealing a dark teal empty cavity, the only strong diagonal in the image and longer than half a cartridge width. A cradle sits below. On top, one offset unlettered bus cap, never a symmetrical pair of towers. The silhouette reads as plinth, one pulled diagonal cartridge, offset cap. One patch panel, one missing module, dust only in joints, no glowing battery, no heavy rust.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on cartridge lit edges and canvas cover; accents under 10% total, rust #8A4A32 only on cartridge rails, ochre #B89346 only on cradle warning corners, sage #68725E under 2% in plinth joints, one signal cyan #6FD3D6 mark under 1% on the single cradle slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag across cartridge faces and concrete, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no glowing battery, no neon charge bar, no candy colours.
```

---

## 07 · 边境闸站（Three-Gate Checkpoint）

**归属 / 一句话**：R09 边境帮派；功能母题 = 三重管束（活 / 终 / 忆），缺口式治理。

**参考图可取元素**：模块化门架与铆接包边的厚笔触；缝内草与尘；被反复加固的功能痕迹；"管事的只有三个人"用空位而非人物表达。不取条纹篷、圆牌、可读标牌、人物与旗帜。

**v5 改写**：三座高低不等的镀锌闸框，第三座向前倾（唯一强斜线）；一条排队坡道上只有无字随身物件与绳栏；高杆挂三片无字标牌；不发光、不画人。

**三件套剪影**
1. 地面接触线：长排队坡道，0.15 m 路缘，尽头三闸共用一道 1.6×2.2 m 通行尺度；坡道留白 ≥25%。
2. 中段功能槽：三座**高低不等**闸框，第三座向前倾——**全件唯一强斜线**，长于单闸宽度；另两闸直立。
3. 顶部记忆钩：高杆上**三片高低不同的无字标牌**，几何分区，占不透明像素 3–12%。

**材质 / 色位**：70% 混凝土坡道 + 炭青闸内暗部 + 板岩青闸框；20% cream 标牌受光边与队尾织物棚；≤10% rust 只在闸关节、ochre 只在分道警示角、sage ≤2% 只在坡道缝；cyan ≤1% 只在倾斜闸的唯一安装槽。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `border control signage, written permit, passport stamp, glowing checkpoint light, neon customs gate, flag emblem, armed guard figure, queue of people, symmetrical three gates, second leaning gate, illuminated tab board, prison fence`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: a three-gate border checkpoint of a clean future-tech wasteland, bright optimistic sunny high-key. A long queued concrete ramp with a 0.15 m curb leading to three adjacent gates sharing one 1.6 by 2.2 metre passage scale; on the ramp only unlettered personal objects and rope barriers, no people, and mostly clean resting space. The three galvanised gate frames are of unequal height; the third leans forward at a diagonal, the only strong diagonal in the image and longer than the width of one gate frame, while the other two stay upright. A tall pole carries three unlettered badge tabs at different heights. The silhouette reads as ramp, three unequal gates with one leaning, three tabs. One patch panel, one missing module, dust only in joints, no heavy rust.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on tab lit edges and queue-tail canopy; accents under 10% total, rust #8A4A32 only on gate joints, ochre #B89346 only on lane-division warnings, sage #68725E under 2% in ramp joints, one signal cyan #6FD3D6 mark under 1% on the single leaning-gate slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along ramp and gate frames, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no flag, no neon checkpoint, no candy colours.
```

---

## 08 · 裂谷中转站（Rift Transfer Post）

**归属 / 一句话**：R07 裂谷派系；功能母题 = 修路与中立传闻。保持中立，不判定归属。

**参考图可取元素**：两侧材料拼贴带来的笔触差异；接缝草与尘；临时修补与"没修好"的功能痕迹；织物棚沿折缝长线。不取卫星碟、可读路牌、具体道具与旗帜。

**v5 改写**：断口路板 + 一座微上仰窄钢桥 + 中转棚 + 中性灰电台横杆；两侧材料各半但都干净、都符合密封工程逻辑；路断在争议线前而不是废墟。

**三件套剪影**
1. 地面接触线：水泥路板在画面中断开，0.15 m 路缘切进空处；断口下方为 `sootCharcoal` 暗青负空间（非纯黑）；近侧 1.6×2.2 m 无字标记门框；留白 ≥25%。
2. 中段功能槽：窄钢桥跨断口并**微上仰**——**全件唯一强斜线**，长于路板宽度一半；桥面一只无字标记桩，无灯。
3. 顶部记忆钩：细电台杆顶一根**无字横杆**，几何分区，占不透明像素 3–12%，不发光。

**材质 / 色位**：70% 混凝土路板 + 炭青断口 + 板岩青桥体；20% cream 桥面受光边与中间人织物棚；≤10% rust 只在桥锚、ochre 只在断口警示角、sage ≤2% 只在近侧板缝；cyan ≤1% 只在唯一桥锚槽。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `glowing radio antenna, red signal light, lit billboard, national flag, faction insignia with lettering, grand suspension bridge, symmetrical twin bridges, canyon landscape, mountain background, second crossbar, person on the bridge, written warning sign`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: a small rift transfer post at a contested road break in a clean future-tech wasteland, bright optimistic sunny high-key. A weathered concrete road slab ends abruptly with a 0.15 m curb cut into open air; the void reads as deep charcoal-teal, never pure black. A 1.6 by 2.2 metre unlettered marker gate stands on the near side. A narrow steel plank bridge crosses the gap at a slight upward angle, the only strong diagonal in the image and longer than half the slab width; its deck carries one unlettered marker post, no lamp. A slender radio mast carries one unlettered crossbar, geometric divisions only, not glowing. A clean canvas shelter stands at one side. The silhouette reads as broken slab, angled narrow bridge, radio crossbar. Two cleanly joined material languages, one patch panel, one missing module, dust only in joints, no heavy rust.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on bridge deck lit edge and canvas shelter; accents under 10% total, rust #8A4A32 only on bridge anchors, ochre #B89346 only on broken-edge warning corners, sage #68725E under 2% in near-side joints, one signal cyan #6FD3D6 mark under 1% on the single bridge-anchor slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along slab and bridge direction, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no flag, no canyon landscape, no neon, no candy colours.
```

---

## 09 · 封锁区自造工坊（Self-Build Workshop）

**归属 / 一句话**：R08 封锁区；功能母题 = 自造与封存。"别人没有的东西"内容无正典 → 留空，不猜、不命名、不发光。

**参考图可取元素**：混凝土与氧化钢上的厚笔触；拼件接口与包边；缝内尘与一块补丁；反复改过的工位与被使用过的痕迹。不取橙色机械臂、齿轮牌、可读字、任何具体"独有物"内容。

**v5 改写**：压实废料坪但**不堆满小零件**；不匹配旧件拼成的门架（接缝硬边、不做渐变）；斜撑插入承托架；一只封住的无字容器，钝角封边、内容不露。

**三件套剪影**
1. 地面接触线：压实坪，0.25 m 栅格堆叠痕迹，0.15 m 路缘，1.6×2.2 m 工坊开口；坪面留白 ≥25%。
2. 中段功能槽：不匹配旧件拼成的自造门架，一条斜撑插入低承托架——**全件唯一强斜线**，长于容器宽度一半。
3. 顶部记忆钩：一只**超尺寸封住容器**，钝角封边 + 一块无字珐琅补片，占不透明像素 3–12%；不发光、不露内容。

**材质 / 色位**：70% 板岩青氧化钢 + 混凝土坪 + 炭青门架内暗部；20% cream 补片受光边与遮蔽织物；≤10% rust 只在拼件接口与掉漆边、ochre 只在承托警示角、sage ≤2% 只在外沿缝；cyan ≤1% 只在唯一承托槽。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `open container, revealed artefact, glowing artifact, glowing crate, hologram projection, black-market neon sign, written label on crate, serial number, warning stencil, scrap pile covering the whole yard, dense small parts, second container, underground bunker`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: a self-build workshop sealing platform of a clean future-tech wasteland, bright optimistic sunny high-key. A compacted scrap concrete yard with visible 0.25 m stacking marks, a 0.15 m curb and one 1.6 by 2.2 metre workshop opening; most of the yard is clean resting space, not a scrap pile. A gantry assembled from mismatched but clean old parts carries one diagonal brace into a low cradle, the only strong diagonal in the image and longer than half the container width. On the cradle sits one oversized sealed container with blunt sealed edges and one unlettered enamel patch, no glow, no visible contents, no writing. The silhouette reads as yard, mismatched diagonal gantry, oversized sealed container. One patch panel, one missing module, dust only in joints, no gradients between mismatched parts, no heavy rust overload.
Colour 70/20/10: 70% slateTeal #4A5D5B, ashConcrete #8B8577 and sootCharcoal #202624; 20% patinaCream #C8BEA6 on enamel patch lit edge and canvas shelter; accents under 10% total, rust #8A4A32 only on part joints and chipped edges, ochre #B89346 only on cradle warning corners, sage #68725E under 2% in outer yard joints, one signal cyan #6FD3D6 mark under 1% on the single cradle slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag across reclaimed metal and concrete, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no open container, no revealed artefact, no neon, no candy colours.
```

---

## 10 · 法规档案站（Archive & Retrieval Station）

**归属 / 一句话**：R03 法规方；功能母题 = 删过头之后找人。空位表达"找回"，不画人、不写字。

**参考图可取元素**：混凝土台面与钢柜的硬边厚笔触；抽屉槽的几何分区（无字）；封边缺角与滑轨磨损等功能痕迹；缝内尘与补丁。不取齿轮圆牌、条纹篷、可读文件与封条文字。

**v5 改写**：高 key 中性档案站，窗口式服务间 + 一排空位长凳；一只抽屉盘斜向抽出，用"抽出来还空着"表达找回未完成；深墨青只作档案带，印章红不写、只用极小暖旧色块暗示。

**三件套剪影**
1. 地面接触线：低矮风化混凝土长凳排，其中**一个空位缺口**；0.15 m 路缘；侧面 1.6×2.2 m 登记开口；留白 ≥25%。
2. 中段功能槽：瘦高档案框架，密集无字抽屉槽；一只抽屉盘被抽出并斜向悬停——**全件唯一强斜线**，长于凳排三分之一；盘内只有暗青空腔与一枚无字通用片。
3. 顶部记忆钩：框架顶一块**缺角**无字封印板，仅几何分区，占不透明像素 3–12%。

**材质 / 色位**：70% 混凝土长凳与登记台 + 炭青框暗部 + 板岩青抽屉盘；20% cream 抽出盘受光边与临时织物棚；≤10% rust 只在抽屉滑轨、ochre 只在登记台警戒角、sage ≤2% 只在凳缝；cyan ≤1% 只在唯一登记槽。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `redaction bars with lettering, legal document, written verdict, stamped seal text, dossier pile, prison bars, glowing archive screen, symmetrical drawer stacks, second seal plate, hollow cartoon face, ghost figure`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: an archive and retrieval station of a clean future-tech wasteland, bright optimistic sunny high-key. A low row of weathered concrete benches with exactly one empty gap where a seat should be, a 0.15 m curb and a 1.6 by 2.2 metre registration opening on the side; mostly clean resting space. Behind the benches a tall narrow archive frame filled with dense unlettered drawer slots. One drawer tray is pulled out and suspended at a diagonal angle, the only strong diagonal in the image and longer than one third of the bench row; its cavity holds one unlettered generic token against dark teal. On top sits one chipped-corner unlettered seal plate with geometric divisions only. The silhouette reads as bench row with a gap, one pulled diagonal tray, chipped seal plate. One patch panel, one missing module, dust only in joints, no heavy rust.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on the pulled tray lit edge and temporary canvas shelter; accents under 10% total, rust #8A4A32 only on drawer rails, ochre #B89346 only on registration warning corners, sage #68725E under 2% in bench joints, one signal cyan #6FD3D6 mark under 1% on the single registration slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along bench and drawer direction, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no written document, no glowing archive screen, no neon, no candy colours.
```

---

## 11 · 资本结算亭（Settlement Kiosk）

**归属 / 一句话**：R05 资本方；功能母题 = 空置也被计价、留下的人还在等。不画排队人、不写价签。

**参考图可取元素**：转角体块与硬边包边的块面笔触；金属卷帘/面板的横向拖拽笔触；接缝积尘与补丁；"放下卷帘"的功能痕迹。不取条纹篷、圆牌、可读价签、商品与霓虹楼体。

**v5 改写**：小型结算柜台，广场被一道硬边切成无缝半面与接缝长草半面（不做渐变）；右翼一只镀锌卷帘斜向放下；顶上一只倾斜空框；评级保持中性、无发光数字。

**三件套剪影**
1. 地面接触线：小广场一道硬直分割线分成两半，0.15 m 路缘，1.6×2.2 m 结算口正落在分割线上；留白 ≥25%。
2. 中段功能槽：对称柜台体块，右翼被一只**斜向放下的镀锌卷帘**封住——**全件唯一强斜线**，长于柜台面宽一半；左翼留白。
3. 顶部记忆钩：瘦桅杆顶一只**倾斜空框**，无字、仅 3–5 档明度，占不透明像素 3–12%。

**材质 / 色位**：70% 混凝土广场与柜台 + 炭青卷帘下暗部 + 板岩青桅杆；20% cream 左翼柜台受光边与等待织物棚；≤10% rust 只在卷帘滑轨、ochre 只在分割线警示角、sage ≤2% 只在长草半面缝内（不越线）；cyan ≤1% 只在唯一结算槽。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `stock ticker, lit scoreboard, glowing rating number, written ledger, bank logo, phone image, skyscraper skyline, neon corporate sign, luxury showroom, gradient across the plaza split, people waiting in queue`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: a small settlement kiosk of a clean future-tech wasteland, bright optimistic sunny high-key. A small paved plaza split by one hard straight line into two halves: one seamless smooth concrete, one jointed slabs with sparse weeds in the joints; a 0.15 m curb and a 1.6 by 2.2 metre settlement opening sit exactly on the dividing line, no gradient across the split. A symmetrical low counter block behind the line; its right wing is sealed by one galvanised roll-down shutter lowered at a diagonal, the only strong diagonal in the image and longer than half the counter width; the left wing is clean resting space. A slender rating mast rises above, topped by one tilted empty frame, geometric divisions only, no writing, not glowing. The silhouette reads as split plaza, lowered diagonal shutter, tilted empty frame. One patch panel, one missing module, dust only in joints, no heavy rust.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on left counter lit edge and waiting canopy; accents under 10% total, rust #8A4A32 only on shutter rails, ochre #B89346 only on dividing-line warning corners, sage #68725E under 2% in the weedy half joints only, one signal cyan #6FD3D6 mark under 1% on the single settlement slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along pavement and shutter slats, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no stock ticker, no glowing rating number, no neon skyline, no candy colours.
```

---

## 12 · 新洲互助棚（Mutual-Aid Shed）

**归属 / 一句话**：R06 无主 / 互助会；功能母题 = 帮与教。热闹但无根，用"临时棚 + 固定内核"表达，不画人。

**参考图可取元素**：厚帆布沿折缝长线的笔触；模块化拼装与挂槽；缝内草与尘、一块补丁板；共食/互助的功能痕迹与维修叙事。不取条纹篷、齿轮圆牌、可读字、具体货物与人物。

**v5 改写**：高低不等的技术织物棚 + 一条斜拉绳 + 无字行会牌杆；棚下只有无字货箱与空挂槽；内核为风化混凝土，门口唯一青色状态点；不做旧集市。

**三件套剪影**
1. 地面接触线：一排密集但可读的棚位线，0.15 m 路缘；互助内核 1.6×2.2 m 门；棚间留白 ≥25%，不做满铺。
2. 中段功能槽：高低不等的叠层织物棚；**一条斜拉绳**从最高棚顶拉向地面锚点——**全件唯一强斜线**，长于棚排宽度一半；棚下无字货箱与空挂槽。
3. 顶部记忆钩：细杆顶一块**无字行会牌**，几何形状、不发光，占不透明像素 3–12%。

**材质 / 色位**：70% 板岩青棚架 + 混凝土内核 + 炭青棚间暗缝；20% cream 棚面受光折与牌片补色；≤10% rust 只在棚架关节、ochre 只在内核门槛警示角、sage ≤2% 只在内核墙缝；cyan ≤1% 只在内核唯一安装槽。三档明度 180–200 / 95–145 / 35–70。

**负向词**：公共整段 + `neon night market, glowing stall signs, festive bunting, pastel canopy rainbow, crowd of people, mascot vendor, written price tags, currency symbols, overloaded small props, second badge pole, toy-cute proportions`

**英文 Seedream / 本地通用 prompt**

```text
One self-contained single building on a fully transparent field, no background scenery, no sky. Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, PPU 96, square 1:1 1152x1152.
Subject: a mutual-aid shed of a clean future-tech wasteland, bright optimistic sunny high-key. A dense but legible row of stall bays with a 0.15 m curb and a 1.6 by 2.2 metre doorway in a small weathered concrete core building; spaces between bays are clean resting area, at least 25 percent. Layered technical-fabric awnings at unequal heights; one single diagonal guy-line runs from the highest awning top down to a ground anchor, the only strong diagonal in the image and longer than half the awning row. Under the awnings only unlettered cargo crates and empty hanging slots. A slender pole at one end carries one unlettered guild badge board with geometric shapes only, not glowing. The silhouette reads as stall row, one diagonal guy-line, badge board on a pole. One patch panel, one missing module, dust only in joints, no heavy rust, no people.
Colour 70/20/10: 70% slateTeal #4A5D5B, ashConcrete #8B8577 and sootCharcoal #202624; 20% patinaCream #C8BEA6 on awning lit folds and badge board; accents under 10% total, rust #8A4A32 only on awning joints, ochre #B89346 only on core doorway warning corner, sage #68725E under 2% in core wall joints, one signal cyan #6FD3D6 mark under 1% on the single core slot only, matte. s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Visible heavy brushwork, hard-edged selection-like material zones, 8-24 px primary brush drag along fabric folds and panel edges, 3-8 px secondary edge wear, 3-5 value ramps per role, at least 25% clean resting area, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact or cast shadow in base colour, no key light, no glow except the single matte cyan slot, no window glow. No text, no letters, no glyphs, no numbers, no symbols, no logo, no people, no neon night market, no written price tags, no striped awning, no candy colours.
```

---

## 附录：十二张卡的交界与自检

| 卡 | 势力 / 区 | 唯一强斜线 | 顶部记忆钩 | 第一落点 |
|---|---|---|---|---|
| 01 维修铺 | 跨区 / 修 | 服务臂夹通用模块 | 偏置规格板 | 开放维修口 |
| 02 街角服务亭 | R06 / 通用 | 织物檐斜撑 | 偏置信号片 | 服务开口 |
| 03 能源站 | R04 能量方 | 检修斜撑杆 | 单只排热帽 | 空凳位标记 |
| 04 协议校准庭 | R01 协议方 | 斜臂夹样件 | 偏置标准板 | 入门闸 |
| 05 居住单元 | R06 新洲 | 雨檐斜撑 | 偏置设备帽 | 入口与外挂轨 |
| 06 储能站 | R04 能量方 | 抽出斜悬的匣 | 偏置汇流帽 | 空腔承托槽 |
| 07 边境闸站 | R09 边境帮派 | 前倾的记忆闸 | 三片无字标牌 | 前倾闸 |
| 08 裂谷中转站 | R07 裂谷派系 | 微上仰窄桥 | 无字电台横杆 | 桥的远端落点 |
| 09 封锁区自造工坊 | R08 封锁区 | 门架斜撑入承托架 | 封住的无字容器 | 承托架 |
| 10 法规档案站 | R03 法规方 | 抽出的斜抽屉盘 | 缺角封印板 | 抽出盘与空位缺口 |
| 11 资本结算亭 | R05 资本方 | 斜向放下的卷帘 | 倾斜空框 | 卷帘缺口 |
| 12 新洲互助棚 | R06 无主 | 斜拉绳 | 无字行会牌 | 内核门口 |

**逐卡自检（出图后执行，不新增门禁）**：①黑剪影下三件套逐段可指认；②256px 缩略三段与一个记忆钩仍成立、边缘能量 ≥0.7；③灰度亮/中/暗三层分开、暗不是纯黑；④s>0.35 像素 ≤5% 且只在允许点缀区；⑤零文字/数字/logo/拟字笔画；⑥跨材质渐变 ≤1%、非 EMISSIVE 发光像素 = 0；⑦叙事四问（谁在这里、靠什么活、谁维护、哪件事没做完）能从表面痕迹指出；⑧未照搬参考图可读文字与具体道具。

**标签与边界**：全部建筑语言、材料、剪影为【DESIGN】概念提案；势力职能与冲突为【INFERRED】；R08 独有物内容、R02 短板、R04 替班人等正典空缺保持 `[NEEDS CEO]`，不在本件填补。本件不是资产，不代表 G-ART 通过，不改动任何世界数据或代码。
