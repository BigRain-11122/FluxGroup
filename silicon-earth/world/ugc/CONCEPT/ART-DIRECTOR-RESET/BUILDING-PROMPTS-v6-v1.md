# 单体建筑 Prompt 卡 v6（赛博未来废土科技 · 12 张）

> 日期：2026-12-06 · 性质：概念候选 prompt 卡（美术总监重置席）。**只写本件**；不改代码、契约、门禁、世界数据；不出图、不冒充 G-ART 通过。
> 先读依据：`FACTION-VISUAL-SYSTEM-v1.md`、`REGION-KEY-ART-v1.md`、`SINGLE-BUILDING-VARIANTS-v1.md`、`LOCAL-QUALITY/LOCAL-CAPABILITY-AUDIT-v1.md`。
> 权威链沿用 `REGION-KEY-ART-v1.md §0`：`art-world-v1.json` > `style.json` > D24 > `WORLD-UNDERSTANDING` / `SILICON-WORLD-PLAY` > 本目录上游件 > 本件。数值冲突向上让位。
> 与 v5 的关系：v5「干净的未来科技废土」的高 key、留白、硬边厚笔触**保留**；方向**重置为「赛博未来废土科技」**——科技读法从"集成干净界面"改为"外露工程设施 + 模块/导管/传感节点 + 哑光青状态接口"，废土读法仍靠可修复痕迹，不靠重锈与垃圾堆。仅本件采用该读法，不回写上游规格。
> 赛博边界：只取"外露工程科技"的赛博读法，**不做赛博朋克霓虹战场**；发光像素仍只落在唯一接口槽，政治与战乱仍是天气、占约一成。

---

## 0. 新方向定义与全局硬锁（十二张卡逐张继承）

### 0.1 「赛博未来废土科技」的三条可读判据

1. **赛博 = 外露工程科技**：模块匣、导管束、槽轨、传感节点、无字状态接口；哑光青只作状态标记。不靠霓虹、全息、发光窗、满屏数字。
2. **废土 = 可修复痕迹**：每栋恰好两类痕迹（补丁板 / 缺模块 / 关节掉漆 / 缝内积尘 / 压实堆叠痕 / 临时加固），留白区干净；不用大面积锈蚀、不用垃圾堆、不用旧集市道具。
3. **干净 = 分区与留白**：硬边选区式材质分区，跨材质渐变 ≤1%；≥25% 不透明面积为无笔触留白；主笔 8–16 px、次笔 3–6 px，沿受力方向。

### 0.2 硬锁（不随新方向改动）

| 项 | 锁定值 |
|---|---|
| 投影 / 机位 | orthographic；Euler **X55 / Y25 / Z0**，零透视收敛、无鱼眼；orthoSize **13**，distance 44 m；只许 pan，禁 zoom / yaw |
| 像素密度 | **PPU 96**（96 px·m⁻¹），12 m 块 = 1152 px；正方形 1:1 / 1152×1152；真透明 alpha |
| 栅格 / 尺寸 | 结构 0.25 m、细节 0.125 m、路缘 0.15 m、高度吸附 0.05 m；朝向仅 0/90/180/270° |
| 门尺度 | 通行 / 维修 / 服务开口恒为 **1.6×2.2 m**，不随风格缩放 |
| 三段剪影 | ① 地面接触线 ② 中段功能槽（**唯一强斜线**与**深洞口**所在层）③ 顶部记忆钩（全件恰好 1 个，占不透明像素 3–12%，只在上半部） |
| 唯一强斜线 | 每栋**恰好一条**强斜线；其余结构只走水平 / 垂直；出现第二条即判负 |
| 深洞口 | 每栋**恰好一处** 1.6×2.2 m 级深洞口；内壁为暗青 `sootCharcoal` 空腔，明度 35–70，不发黑、不发光 |
| 明度 | 平均 key 155–190；亮组 55–70%；暗组 ≤8%；三档 180–200 / 95–145 / 35–70，暗为暗青不是纯黑 |
| 色脚本 | 70/20/10：70% `ashConcrete #8B8577`、`sootCharcoal #202624`、`slateTeal #4A5D5B`；20% `patinaCream #C8BEA6`；≤10% 点缀 `rustAccent #8A4A32`（仅关节/掉漆）、`ochreAccent #B89346`（仅工程警示）、`sageWeeds #68725E`（≤2%，仅缝内）；`signalAccent #6FD3D6` ≤1% 且只在唯一接口槽，哑光 |
| 材质族 | 每栋 ≤6 族且 ⊆ 六族：掉漆搪瓷/氧化钢、铆接镀锌板、风化混凝土、厚帆布篷、铸树脂机器人壳、阴影语言 |
| albedo | 只含基色 + 笔触；不带光、AO、接触影、投影、窗光；非 EMISSIVE 发光像素 = 0 |
| 禁用 | 零可读文字 / 数字 / logo / 拟字笔画 / 乱码；不画人、不画动物；不取动物都市或其他 IP 的具体道具、角色、配色；不取中世纪道具与旧集市堆料 |

### 0.3 每张卡的固定字段

`主体一句话` · `唯一强斜线` · `深洞口` · `科技外露设施（3类）` · `废土痕迹（2类）` · `色位` · `材质` · `负面词（10）` · `英文通用 prompt`。
负面词每卡**恰好 10 个**：前 5 个为通用底线（可读文字 / IP 道具 / 霓虹 / 照片级 3D / 人物动物），后 5 个为该卡专属；英文 prompt 的 `Negative:` 行与中文 10 词一一对应。

### 0.4 本地链路提示（据 LOCAL-CAPABILITY-AUDIT-v1，只读结论）

本机 SDXL 系可用、无 IPAdapter / InstantStyle / HRFix；因此风格一致性靠固定 checkpoint（`sd_xl_base_1.0`）+ 固定负面词 + prompt 结构，结构稳定靠 ControlNet（union-sdxl / canny-sdxl）+ 二段式潜空间放大 + tiled VAE 解码。本件只提供 prompt，不声明任何生成结果已通过机检。

---

## 01 · 维修铺（Repair Bay）

**主体一句话**：赛博未来废土里的开放式维修位——风化混凝土坪、一条深维修洞口、一根夹持可换模块的服务臂，顶上一块偏置无字规格板，一眼读出"这里修东西，而且还没修完"。
**唯一强斜线**：三段式氧化钢服务臂从侧墙斜插向深维修口，末端夹一枚无字通用模块；**全件唯一强斜线**，长于门宽一半，其余结构只走水平 / 垂直。
**深洞口**：正面 1.6×2.2 m 深维修洞口，内壁为暗青导轨与空腔，明度 35–70，不发黑、不发光。
**科技外露设施（3类）**：① 空挂槽轨 ② 导管束 ③ 可换模块匣。
**废土痕迹（2类）**：① 一块补丁板 ② 缝内积尘。
**色位**：70% 混凝土坪 + 板岩青钢 + 炭青洞口；20% cream 规格板受光边与檐衬；≤10% rust 只在臂关节与掉漆边、ochre 只在维修口警示角、sage ≤2% 只在坪缝；signal cyan ≤1% 只在唯一挂槽接口（哑光）。三档 180–200 / 95–145 / 35–70。
**材质**：风化混凝土 · 掉漆搪瓷/氧化钢 · 铆接镀锌板 · 铸树脂机器人壳 · 阴影语言（5 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `striped awning` · `gear roundel` · `orange articulated robot arm` · `heavy rust patch` · `oil puddle`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: an open repair bay in a cyber-future technology wasteland, bright optimistic sunny high-key. A weathered concrete repair apron with a 0.15 m curb; one deep 1.6 by 2.2 metre maintenance opening with a dark charcoal-teal interior, never pure black, never glowing. A three-segment oxidised-steel service arm juts diagonally from the side wall toward the opening and grips one unlettered generic module; this is the only strong diagonal in the image, longer than half the door width, all other structure strictly horizontal or vertical. Exposed tech categories: (1) an empty tool rail, (2) a visible conduit harness, (3) one replaceable cartridge. Wasteland traces: (1) one patch panel, (2) dust only in joints. On the roof, one offset unlettered specification plate with geometric divisions only. Silhouette reads as apron, one deep opening, single diagonal arm, offset plate. At least 25 percent clean resting area.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on plate lit edge and lining; accents under 10% total, rust #8A4A32 only on arm joints and chipped edges, ochre #B89346 only on the opening warning corner, sage #68725E under 2% in apron joints, one signal cyan #6FD3D6 mark under 1% on the single tool slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along metal and concrete direction, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, striped awning, gear roundel, orange articulated robot arm, heavy rust patch, oil puddle.
```

---

## 02 · 街角服务亭（Corner Service Kiosk）

**主体一句话**：赛博未来废土里的切角小体量服务点——织物檐下一处深服务口、台面三只空槽、顶上一枚偏置无字信号片，一眼读出"这里能换到东西，但柜台大多空着"。
**唯一强斜线**：一侧上翻技术织物檐由一根斜撑指向服务台；**全件唯一强斜线**，长于台宽一半，亭体与基座只走水平 / 垂直。
**深洞口**：正面 1.6×2.2 m 深服务洞口，暗青内壁内见空槽，明度 35–70，不发黑、不发光。
**科技外露设施（3类）**：① 台面空槽阵列 ② 传感短杆 ③ 哑光青状态接口带（仅一槽）。
**废土痕迹（2类）**：① 檐关节掉漆 ② 基座缝内积尘与稀疏草。
**色位**：70% 混凝土基座 + 板岩青金属 + 炭青檐下；20% cream 织物折面；≤10% rust 只在檐关节、ochre 只在切角警示、sage ≤2% 只在基座缝；cyan ≤1% 只在服务槽。三档 180–200 / 95–145 / 35–70。
**材质**：风化混凝土 · 铆接镀锌板 · 厚帆布篷 · 掉漆搪瓷/氧化钢 · 阴影语言（5 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `vending screen` · `written price tag` · `merchandise pile` · `festive bunting` · `toy-cute proportions`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: a small chamfered corner service kiosk in a cyber-future technology wasteland, bright optimistic sunny high-key. A weathered concrete plinth with a 0.15 m curb and one deep 1.6 by 2.2 metre service opening with a dark charcoal-teal interior, never pure black, never glowing. A folded technical-fabric visor lifts on one side, supported by one diagonal strut aiming at the counter; this is the only strong diagonal in the image, longer than half the counter width, all other structure strictly horizontal or vertical. Exposed tech categories: (1) three empty counter slots, (2) one sensor stub, (3) one matte cyan status band on the single slot. Wasteland traces: (1) chipped paint at visor joints, (2) dust and sparse weeds only in plinth joints. On top, one offset unlettered signal tab with geometric divisions. Silhouette reads as chamfered plinth, one deep opening, single diagonal strut, offset tab. Front at least 25 percent clean resting area.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on fabric lit folds; accents under 10% total, rust #8A4A32 only on visor joints, ochre #B89346 only on the chamfer warning corner, sage #68725E under 2% in plinth joints, one signal cyan #6FD3D6 mark under 1% on the single service slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along folds and panel edges, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, vending screen, written price tag, merchandise pile, festive bunting, toy-cute proportions.
```

---

## 03 · 能源站（Compact Energy Node）

**主体一句话**：赛博未来废土里的紧凑能源模块站——场坪上一只空凳位标记、一处深通行洞口、一根斜向检修撑杆，顶上一只单只偏置排热帽，一眼读出"电还够，但没人替班"。
**唯一强斜线**：一根检修撑杆斜靠在可换滤波匣上；**全件唯一强斜线**，长于门宽一半，导管与站体只走水平 / 垂直。
**深洞口**：正面 1.6×2.2 m 深通行洞口，内部为暗青管槽与空腔，明度 35–70，不发黑、不发光、不做发光窗。
**科技外露设施（3类）**：① 水平导管与可换滤波匣 ② 汇流母线条 ③ 无字计量接口槽（本卡不画字）。
**废土痕迹（2类）**：① 一处补丁板 ② 坪缝积尘。
**色位**：70% 混凝土场坪 + 板岩青钢管 + 炭青管槽；20% 绝缘 cream 陶瓷与帽沿受光边；≤10% rust 只在管关节、ochre 只在一道哑光警示带、sage ≤2% 只在坪缝；cyan ≤1% 只在唯一计量接口。三档 180–200 / 95–145 / 35–70。
**材质**：风化混凝土 · 铆接镀锌板 · 掉漆搪瓷/氧化钢 · 铸树脂机器人壳 · 阴影语言（5 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `glowing switchboard` · `lit windows` · `two equal chimneys` · `rust drums` · `holographic meter`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: a compact energy node in a cyber-future technology wasteland, bright optimistic sunny high-key. A concrete yard with a 0.15 m curb, one empty unoccupied stool marker and one deep 1.6 by 2.2 metre passage opening with a dark charcoal-teal conduit cavity, never pure black, never glowing. A diagonal inspection strut leans against a replaceable filter cartridge on the station flank; this is the only strong diagonal in the image, longer than half the door width, all conduits and blocks strictly horizontal or vertical. Exposed tech categories: (1) horizontal conduit and replaceable filter cartridge, (2) a visible bus-bar run, (3) one unlettered meter interface slot. Wasteland traces: (1) one patch panel, (2) dust only in yard joints. On top sits one offset single exhaust cowl, never a symmetrical pair, with geometric divisions only. Silhouette reads as yard with an empty seat, one deep opening, single leaning strut, one cowl. At least 25 percent clean resting area.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on insulator ceramic and cowl lit edge; accents under 10% total, rust #8A4A32 only on conduit joints, ochre #B89346 only on one matte warning band, sage #68725E under 2% in yard joints, one signal cyan #6FD3D6 mark under 1% on the single meter slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along pipe and panel direction, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, glowing switchboard, lit windows, two equal chimneys, rust drums, holographic meter.
```

---

## 04 · 协议校准庭（Protocol Calibration Court）

**主体一句话**：赛博未来废土里的露天校准庭——三级台基、一条深入门闸、一根从框顶插下的斜臂夹住无字样件，顶上一块偏置无字标准板，一眼读出"规矩在这里被教出去"。
**唯一强斜线**：单侧斜臂从校准门框顶插向入门闸并夹住一枚无字通用样件；**全件唯一强斜线**，长于框宽一半，台基与框只走水平 / 垂直。
**深洞口**：正面 1.6×2.2 m 深入门闸，暗青空腔内可见刻度量规轨，明度 35–70，不发黑、不发光。
**科技外露设施（3类）**：① 刻度量规轨 ② 样件夹持接口槽 ③ 侧向线束导管。
**废土痕迹（2类）**：① 斜臂关节掉漆 ② 台基缝内积尘。
**色位**：70% 冷灰混凝土 + 炭青框暗部 + 板岩青金属；20% cream 标准板受光边与教学檐内衬；≤10% rust 只在斜臂关节、ochre 只在台基警示角、sage ≤2% 只在台基缝；cyan ≤1% 只在入门闸安装槽。三档 180–200 / 95–145 / 35–70。
**材质**：风化混凝土 · 掉漆搪瓷/氧化钢 · 铆接镀锌板 · 铸树脂机器人壳 · 阴影语言（5 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `lettered certificate` · `glowing chip screen` · `symmetrical twin arms` · `second awning` · `stamped serial number`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: an open-air calibration court in a cyber-future technology wasteland, bright optimistic sunny high-key. A three-step weathered concrete dais with a 0.15 m curb and one deep 1.6 by 2.2 metre entry gate with a dark charcoal-teal interior, never pure black, never glowing. A tall narrow oxidised-steel calibration frame rises from the dais; a single diagonal arm descends from the frame top toward the gate and grips one unlettered generic sample piece; this is the only strong diagonal in the image, longer than half the frame width, all other structure strictly horizontal or vertical. Exposed tech categories: (1) a graduated gauge rail, (2) one sample-clamp interface slot, (3) a visible side conduit run. Wasteland traces: (1) chipped paint at the arm joint, (2) dust only in dais joints. On top of the frame sits one offset open standard plate, geometric divisions only, no writing of any kind. Silhouette reads as dais, one deep gate, single diagonal arm, offset plate. One side of the dais at least 25 percent clean resting area.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on the plate lit edge and visor lining; accents under 10% total, rust #8A4A32 only on the arm joint and chipped edges, ochre #B89346 only on dais warning corners, sage #68725E under 2% in dais joints, one signal cyan #6FD3D6 mark under 1% on the single installation slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along concrete and steel direction, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, lettered certificate, glowing chip screen, symmetrical twin arms, second awning, stamped serial number.
```

---

## 05 · 居住单元（Modular Dwelling Unit）

**主体一句话**：赛博未来废土里的模块化居住舱——小台基、一处深入口、外挂设备轨与暗青不发光窗槽，顶上一只偏置无字设备帽，一眼读出"有人住过，但还没住稳"。
**唯一强斜线**：一片折叠技术织物雨檐由一根斜撑托起；**全件唯一强斜线**，长于门宽一半，舱体与轨道只走水平 / 垂直。
**深洞口**：正面 1.6×2.2 m 深入口，暗青内壁与空腔，明度 35–70，不发黑、不发光；窗槽同为炭青不发光。
**科技外露设施（3类）**：① 外挂设备轨与三只空槽 ② 侧面导管 ③ 无字传感节点。
**废土痕迹（2类）**：① 一块补丁板 ② 轨缝积尘。
**色位**：70% 混凝土台基 + 板岩青复合板 + 炭青窗槽；20% cream 织物折面与舱板受光边；≤10% rust 只在轨关节、ochre 只在门槛警示角、sage ≤2% 只在台基缝；cyan ≤1% 只在唯一外挂槽。三档 180–200 / 95–145 / 35–70。
**材质**：风化混凝土 · 铆接镀锌板 · 厚帆布篷 · 铸树脂机器人壳 · 阴影语言（5 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `written doorplate` · `glowing window` · `furniture clutter` · `laundry lines` · `dollhouse proportions`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: one modular dwelling unit in a cyber-future technology wasteland, bright optimistic sunny high-key. A small weathered concrete plinth with a 0.15 m curb and one deep 1.6 by 2.2 metre entrance with a dark charcoal-teal interior, never pure black, never glowing; window recesses are equally dark teal and unlit. A sealed composite pod carries an external equipment rail and a folded technical-fabric rain visor; one diagonal strut supports the visor, the only strong diagonal in the image and longer than half the door width, all other structure strictly horizontal or vertical. Exposed tech categories: (1) an external rail with three empty slots, (2) a side conduit, (3) one unlettered sensor node. Wasteland traces: (1) one patch panel, (2) dust only in rail joints. On top, one offset unlettered equipment cap with geometric divisions only. Silhouette reads as plinth, one deep entrance, single diagonal strut, offset cap. Clean resting space beside the entrance, at least 25 percent.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on fabric folds and pod lit edges; accents under 10% total, rust #8A4A32 only on rail joints, ochre #B89346 only on the threshold warning corner, sage #68725E under 2% in plinth joints, one signal cyan #6FD3D6 mark under 1% on the single rail slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along panel and fold direction, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, written doorplate, glowing window, furniture clutter, laundry lines, dollhouse proportions.
```

---

## 06 · 储能站（Cartridge Storage Node）

**主体一句话**：赛博未来废土里的密封匣储能站——混凝土基座、一处深检修洞口、一排匣中一只被抽出斜悬露出暗青空腔，顶上一只偏置无字汇流帽，一眼读出"少了一格，还没补上"。
**唯一强斜线**：一只密封匣被抽出并斜向悬停在承托槽上方；**全件唯一强斜线**，长于匣宽一半，匣架与基座只走水平 / 垂直。
**深洞口**：正面 1.6×2.2 m 深检修洞口，内部即匣架暗青空腔，明度 35–70，不发黑、不发光；不做第二只抽出匣。
**科技外露设施（3类）**：① 密封匣阵列与承托槽 ② 汇流母线 ③ 无字状态接口槽。
**废土痕迹（2类）**：① 匣滑轨磨损掉漆 ② 基座缝内积尘。
**色位**：70% 混凝土基座 + 板岩青匣壳 + 炭青空腔；20% cream 匣面受光边与织物遮蔽；≤10% rust 只在匣滑轨、ochre 只在承托警示角、sage ≤2% 只在基座缝；cyan ≤1% 只在唯一承托槽。三档 180–200 / 95–145 / 35–70。
**材质**：风化混凝土 · 铆接镀锌板 · 掉漆搪瓷/氧化钢 · 厚帆布篷 · 阴影语言（5 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `glowing battery` · `neon charge bar` · `second extracted cartridge` · `exposed cable clutter` · `lit screen`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: a sealed-cartridge storage node in a cyber-future technology wasteland, bright optimistic sunny high-key. A concrete plinth with a 0.15 m curb and one deep 1.6 by 2.2 metre maintenance opening whose interior is the dark charcoal-teal cavity of the cartridge rack, never pure black, never glowing. A row of sealed cartridges on the rack; exactly one single cartridge is pulled out and suspended at a diagonal angle above its cradle, the only strong diagonal in the image and longer than half a cartridge width, all other structure strictly horizontal or vertical. Exposed tech categories: (1) sealed cartridge array and cradle, (2) a visible bus-bar run, (3) one unlettered status interface slot. Wasteland traces: (1) chipped paint on cartridge rails, (2) dust only in plinth joints. On top, one offset unlettered bus cap, never a symmetrical pair of towers. Silhouette reads as plinth, one deep opening, single pulled diagonal cartridge, offset cap. Right side at least 25 percent clean resting area.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on cartridge lit edges and canvas cover; accents under 10% total, rust #8A4A32 only on cartridge rails, ochre #B89346 only on cradle warning corners, sage #68725E under 2% in plinth joints, one signal cyan #6FD3D6 mark under 1% on the single cradle slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary across cartridge faces and concrete, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, glowing battery, neon charge bar, second extracted cartridge, exposed cable clutter, lit screen.
```

---

## 07 · 边境闸站（Three-Gate Checkpoint）

**主体一句话**：赛博未来废土里的三闸关口——长排队坡道、三座高低不等闸框、第三闸前倾，高杆上三片高低不同的无字标牌，一眼读出"队越来越长，管事的位子却空着"。
**唯一强斜线**：第三座闸框向前倾；**全件唯一强斜线**，长于单闸宽度，另两闸与坡道只走水平 / 垂直。
**深洞口**：三闸共用一道 1.6×2.2 m 深通行洞口，暗青内腔与通道，明度 35–70，不发黑、不发光；不做发光口岸灯。
**科技外露设施（3类）**：① 闸框状态槽 ② 传感短杆 ③ 无字通行片插槽。
**废土痕迹（2类）**：① 闸关节掉漆 ② 坡道缝内草与尘。
**色位**：70% 混凝土坡道 + 炭青闸内暗部 + 板岩青闸框；20% cream 标牌受光边与队尾织物棚；≤10% rust 只在闸关节、ochre 只在分道警示角、sage ≤2% 只在坡道缝；cyan ≤1% 只在倾斜闸的唯一安装槽。三档 180–200 / 95–145 / 35–70。
**材质**：铆接镀锌板 · 风化混凝土 · 掉漆搪瓷/氧化钢 · 厚帆布篷 · 铸树脂机器人壳 · 阴影语言（6 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `written permit` · `passport stamp` · `flag emblem` · `armed guard figure` · `symmetrical three gates`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: a three-gate checkpoint in a cyber-future technology wasteland, bright optimistic sunny high-key. A long queued concrete ramp with a 0.15 m curb leading to three adjacent gates that share one deep 1.6 by 2.2 metre passage opening with a dark charcoal-teal interior, never pure black, never glowing; only unlettered personal objects and rope barriers on the ramp, no people. The three galvanised gate frames are of unequal height; the third leans forward, the only strong diagonal in the image and longer than the width of one gate frame, while the other two stay upright and the ramp remains strictly horizontal or vertical. Exposed tech categories: (1) gate-frame status slots, (2) one sensor stub, (3) an unlettered passage-token slot. Wasteland traces: (1) chipped paint at gate joints, (2) dust and sparse weeds only in ramp joints. A tall pole carries three unlettered badge tabs at different heights. Silhouette reads as queued ramp, three unequal gates with one leaning, three tabs. At least 25 percent clean resting area.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on tab lit edges and queue-tail canopy; accents under 10% total, rust #8A4A32 only on gate joints, ochre #B89346 only on lane-division warnings, sage #68725E under 2% in ramp joints, one signal cyan #6FD3D6 mark under 1% on the single leaning-gate slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along ramp and gate frames, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, written permit, passport stamp, flag emblem, armed guard figure, symmetrical three gates.
```

---

## 08 · 裂谷中转站（Rift Transfer Post）

**主体一句话**：赛博未来废土里的断口中转点——近侧无字标记深门框、一座微上仰窄钢桥跨向对岸、细杆顶一根无字电台横杆，一眼读出"路断在争议线前，桥还在被用"。
**唯一强斜线**：窄钢桥跨断口并微上仰；**全件唯一强斜线**，长于路板宽度一半，路板与棚架只走水平 / 垂直。
**深洞口**：近侧 1.6×2.2 m 无字标记深门框，内为暗青负空间；断口下方同为暗青，不发黑、不发光。
**科技外露设施（3类）**：① 桥锚固槽 ② 无字电台横杆与传感短杆 ③ 两侧材料拼贴的模块接口。
**废土痕迹（2类）**：① 桥锚掉漆 ② 路板缝内草与尘。
**色位**：70% 混凝土路板 + 炭青断口 + 板岩青桥体；20% cream 桥面受光边与中性织物棚；≤10% rust 只在桥锚、ochre 只在断口警示角、sage ≤2% 只在近侧板缝；cyan ≤1% 只在唯一桥锚槽。三档 180–200 / 95–145 / 35–70。
**材质**：风化混凝土 · 铆接镀锌板 · 掉漆搪瓷/氧化钢 · 厚帆布篷 · 铸树脂机器人壳 · 阴影语言（6 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `canyon landscape` · `national flag` · `grand suspension bridge` · `written warning sign` · `second crossbar`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: a small rift transfer post at a contested road break in a cyber-future technology wasteland, bright optimistic sunny high-key. A weathered concrete road slab ends abruptly with a 0.15 m curb; a 1.6 by 2.2 metre unlettered marker gate on the near side reads as one deep opening with a dark charcoal-teal interior, never pure black, never glowing, and the void below the break is the same dark teal. A narrow steel plank bridge crosses the gap at a slight upward angle, the only strong diagonal in the image and longer than half the slab width, while slab and shelter stay strictly horizontal or vertical. Exposed tech categories: (1) bridge-anchor slots, (2) an unlettered radio crossbar with a sensor stub, (3) clean module joints where two material languages meet. Wasteland traces: (1) chipped paint at bridge anchors, (2) dust and sparse weeds only in near-side slab joints. A slender mast carries one unlettered crossbar with geometric divisions only, not glowing. Silhouette reads as broken slab, one deep marker gate, single angled narrow bridge, radio crossbar. At least 25 percent clean resting area.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on bridge deck lit edge and neutral canvas shelter; accents under 10% total, rust #8A4A32 only on bridge anchors, ochre #B89346 only on broken-edge warning corners, sage #68725E under 2% in near-side joints, one signal cyan #6FD3D6 mark under 1% on the single bridge-anchor slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along slab and bridge direction, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, canyon landscape, national flag, grand suspension bridge, written warning sign, second crossbar.
```

---

## 09 · 封锁区自造工坊（Self-Build Workshop）

**主体一句话**：赛博未来废土里的自造封存台——压实废料坪、拼件门架、一条斜撑插入低承托架、架上一只超大钝角封住容器，一眼读出"他们攒出了东西，而且藏起来了"。
**唯一强斜线**：拼件门架的一条斜撑插入低承托架；**全件唯一强斜线**，长于容器宽度一半，坪面与拼件接口只走水平 / 垂直。
**深洞口**：正面 1.6×2.2 m 深工坊洞口，门架内腔为暗青，明度 35–70，不发黑、不发光；容器不露内容。
**科技外露设施（3类）**：① 不匹配旧件拼成的接口法兰 ② 承托槽 ③ 遮蔽织物下的导管束。
**废土痕迹（2类）**：① 拼件接口掉漆 ② 坪外沿缝内积尘。
**色位**：70% 板岩青氧化钢 + 混凝土坪 + 炭青门架内暗部；20% cream 补片受光边与遮蔽织物；≤10% rust 只在拼件接口、ochre 只在承托警示角、sage ≤2% 只在外沿缝；cyan ≤1% 只在唯一承托槽。三档 180–200 / 95–145 / 35–70。
**材质**：掉漆搪瓷/氧化钢 · 铆接镀锌板 · 风化混凝土 · 厚帆布篷 · 铸树脂机器人壳 · 阴影语言（6 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `open container` · `revealed artefact` · `glowing crate` · `scrap pile covering the yard` · `dense small parts`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: a self-build workshop sealing platform in a cyber-future technology wasteland, bright optimistic sunny high-key. A compacted scrap concrete yard with visible 0.25 m stacking marks, a 0.15 m curb and one deep 1.6 by 2.2 metre workshop opening with a dark charcoal-teal gantry interior, never pure black, never glowing; most of the yard is clean resting space, not a scrap pile. A gantry assembled from mismatched but clean old parts carries one diagonal brace into a low cradle, the only strong diagonal in the image and longer than half the container width; all other structure strictly horizontal or vertical. Exposed tech categories: (1) mismatched old-part interface flanges, (2) a low cradle slot, (3) a conduit bundle under a canvas cover. Wasteland traces: (1) chipped paint at part joints, (2) dust only in outer yard joints. On the cradle sits one oversized sealed container with blunt sealed edges and one unlettered enamel patch, no glow, no writing, no visible contents. Silhouette reads as scrap yard, one deep opening, single diagonal brace, sealed container. At least 25 percent clean resting area.
Colour 70/20/10: 70% slateTeal #4A5D5B, ashConcrete #8B8577 and sootCharcoal #202624; 20% patinaCream #C8BEA6 on enamel patch lit edge and canvas cover; accents under 10% total, rust #8A4A32 only on part joints and chipped edges, ochre #B89346 only on cradle warning corners, sage #68725E under 2% in outer yard joints, one signal cyan #6FD3D6 mark under 1% on the single cradle slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; no gradient between mismatched parts.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary across reclaimed metal and concrete, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, open container, revealed artefact, glowing crate, scrap pile covering the yard, dense small parts.
```

---

## 10 · 法规档案站（Archive & Retrieval Station）

**主体一句话**：赛博未来废土里的档案与找回站——一排有一个空位的长凳、一只斜向抽出的抽屉盘、框架顶一块缺角封印板，一眼读出"删过头的那件事还没做完"。
**唯一强斜线**：一只抽屉盘被抽出并斜向悬停，盘内只有暗青空腔与一枚无字通用片；**全件唯一强斜线**，长于凳排三分之一，框架与凳排只走水平 / 垂直。
**深洞口**：侧面 1.6×2.2 m 深登记洞口，暗青空腔与密集无字抽屉槽，明度 35–70，不发黑、不发光。
**科技外露设施（3类）**：① 密集无字抽屉槽轨 ② 滑轨传感节点 ③ 登记接口槽。
**废土痕迹（2类）**：① 抽屉滑轨磨损掉漆 ② 凳缝积尘。
**色位**：70% 混凝土长凳与登记台 + 炭青框暗部 + 板岩青抽屉盘；20% cream 抽出盘受光边与临时织物棚；≤10% rust 只在抽屉滑轨、ochre 只在登记台警戒角、sage ≤2% 只在凳缝；cyan ≤1% 只在唯一登记槽。三档 180–200 / 95–145 / 35–70。
**材质**：风化混凝土 · 铆接镀锌板 · 掉漆搪瓷/氧化钢 · 厚帆布篷 · 铸树脂机器人壳 · 阴影语言（6 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `written document` · `redaction bars with lettering` · `glowing archive screen` · `prison bars` · `ghost figure`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: an archive and retrieval station in a cyber-future technology wasteland, bright optimistic sunny high-key. A low row of weathered concrete benches with exactly one empty gap where a seat should be, a 0.15 m curb and a deep 1.6 by 2.2 metre registration opening on the side with a dark charcoal-teal interior, never pure black, never glowing. Behind the benches a tall narrow archive frame filled with dense unlettered drawer slots. One drawer tray is pulled out and suspended at a diagonal angle, the only strong diagonal in the image and longer than one third of the bench row; its cavity holds one unlettered generic token against dark teal, and all other structure strictly horizontal or vertical. Exposed tech categories: (1) dense unlettered drawer rails, (2) a rail sensor node, (3) one registration interface slot. Wasteland traces: (1) chipped paint on drawer rails, (2) dust only in bench joints. On top sits one chipped-corner unlettered seal plate with geometric divisions only. Silhouette reads as bench row with a gap, one deep opening, single pulled diagonal tray, chipped seal plate. At least 25 percent clean resting area.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on pulled tray lit edge and temporary canvas shelter; accents under 10% total, rust #8A4A32 only on drawer rails, ochre #B89346 only on registration warning corners, sage #68725E under 2% in bench joints, one signal cyan #6FD3D6 mark under 1% on the single registration slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along bench and drawer direction, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, written document, redaction bars with lettering, glowing archive screen, prison bars, ghost figure.
```

---

## 11 · 资本结算亭（Settlement Kiosk）

**主体一句话**：赛博未来废土里的小结算柜台——广场被一道硬直线分成无缝半面与接缝长草半面、右翼斜向放下的卷帘、桅杆顶一只倾斜空框，一眼读出"走掉的一半还挂在账上"。
**唯一强斜线**：右翼一只镀锌卷帘斜向放下封住柜台；**全件唯一强斜线**，长于柜台面宽一半，广场分割线为硬直水平边，不做第二条斜线。
**深洞口**：1.6×2.2 m 深结算洞口正落在分割线上，卷帘下为暗青内腔，明度 35–70，不发黑、不发光、不做数字屏。
**科技外露设施（3类）**：① 卷帘滑轨 ② 无字结算接口槽 ③ 评级桅杆传感节点。
**废土痕迹（2类）**：① 卷帘滑轨掉漆 ② 仅长草半面缝内的草与尘（不越分割线）。
**色位**：70% 混凝土广场与柜台 + 炭青卷帘下暗部 + 板岩青桅杆；20% cream 左翼柜台受光边与等待织物棚；≤10% rust 只在卷帘滑轨、ochre 只在分割线警示角、sage ≤2% 只在长草半面缝内；cyan ≤1% 只在唯一结算槽。三档 180–200 / 95–145 / 35–70。
**材质**：风化混凝土 · 铆接镀锌板 · 掉漆搪瓷/氧化钢 · 厚帆布篷 · 铸树脂机器人壳 · 阴影语言（6 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `stock ticker` · `glowing rating number` · `bank logo` · `neon skyline` · `people waiting in queue`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: a small settlement kiosk in a cyber-future technology wasteland, bright optimistic sunny high-key. A small paved plaza split by one hard straight line into two halves: one seamless smooth concrete, one jointed slabs with sparse weeds in the joints, no gradient across the split. A 0.15 m curb and a deep 1.6 by 2.2 metre settlement opening sit exactly on the dividing line; the interior under the shutter is dark charcoal-teal, never pure black, never glowing, with no numeric screen. A symmetrical low counter block stands behind the line; its right wing is sealed by one galvanised roll-down shutter lowered at a diagonal, the only strong diagonal in the image and longer than half the counter width, all other structure strictly horizontal or vertical. Exposed tech categories: (1) shutter rails, (2) one unlettered settlement interface slot, (3) a rating-mast sensor node. Wasteland traces: (1) chipped paint on shutter rails, (2) dust and sparse weeds only in the weedy half joints, never crossing the line. A slender mast carries one tilted empty frame with geometric divisions only, no writing, not glowing. Silhouette reads as split plaza, one deep opening, single lowered diagonal shutter, tilted empty frame. Left wing at least 25 percent clean resting area.
Colour 70/20/10: 70% ashConcrete #8B8577, sootCharcoal #202624 and slateTeal #4A5D5B; 20% patinaCream #C8BEA6 on left counter lit edge and waiting canopy; accents under 10% total, rust #8A4A32 only on shutter rails, ochre #B89346 only on dividing-line warning corners, sage #68725E under 2% in the weedy half joints only, one signal cyan #6FD3D6 mark under 1% on the single settlement slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; no gradient across the plaza split.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along pavement and shutter slats, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, stock ticker, glowing rating number, bank logo, neon skyline, people waiting in queue.
```

---

## 12 · 新洲互助棚（Mutual-Aid Shed）

**主体一句话**：赛博未来废土里的互助棚——高低不等的技术织物棚、一条斜拉绳拉向地面锚点、固定混凝土内核的一处深门洞、细杆顶一块无字行会牌，一眼读出"这里最热闹，也最没根基"。
**唯一强斜线**：一条斜拉绳从最高棚顶拉向地面锚点；**全件唯一强斜线**，长于棚排宽度一半，棚架与内核只走水平 / 垂直。
**深洞口**：内核 1.6×2.2 m 深门洞，暗青内壁与空腔，明度 35–70，不发黑、不发光；棚下无字货箱不使用发光条。
**科技外露设施（3类）**：① 棚下空挂槽 ② 无字货箱模块接口 ③ 内核安装槽与传感短杆。
**废土痕迹（2类）**：① 棚架关节掉漆 ② 内核墙缝草与尘。
**色位**：70% 板岩青棚架 + 混凝土内核 + 炭青棚间暗缝；20% cream 棚面受光折与牌片补色；≤10% rust 只在棚架关节、ochre 只在内核门槛警示角、sage ≤2% 只在内核墙缝；cyan ≤1% 只在内核唯一安装槽。三档 180–200 / 95–145 / 35–70。
**材质**：厚帆布篷 · 铆接镀锌板 · 风化混凝土 · 掉漆搪瓷/氧化钢 · 铸树脂机器人壳 · 阴影语言（6 族）。

**负面词（10）**：`readable text` · `Animal City Animation or other IP props` · `neon signage` · `photorealistic 3D render` · `people or animals` · `written price tags` · `currency symbols` · `neon night market` · `mascot vendor` · `overloaded small props`

**英文通用 prompt**
```text
One self-contained single building on a fully transparent field, no background scenery, no sky.
Fixed orthographic top-down three-quarter view, camera Euler X55 Y25 Z0 degrees, zero perspective convergence, no lens distortion, orthographic size 13, distance 44 m, 96 px per world metre (PPU 96), square 1:1 1152x1152.
Subject: a mutual-aid shed in a cyber-future technology wasteland, bright optimistic sunny high-key. A dense but legible row of stall bays with a 0.15 m curb; a small weathered concrete core building carries one deep 1.6 by 2.2 metre doorway with a dark charcoal-teal interior, never pure black, never glowing. Layered technical-fabric awnings at unequal heights; one single diagonal guy-line runs from the highest awning top down to a ground anchor, the only strong diagonal in the image and longer than half the awning row, while all frames and the core stay strictly horizontal or vertical. Exposed tech categories: (1) empty hanging slots under the awnings, (2) unlettered cargo-crate module joints, (3) a core installation slot with a sensor stub. Wasteland traces: (1) chipped paint at awning joints, (2) dust and sparse weeds only in core wall joints. Under the awnings only unlettered crates and empty slots, no glowing strips. A slender pole at one end carries one unlettered guild badge board with geometric shapes only, not glowing. Silhouette reads as stall row, one deep core doorway, single diagonal guy-line, badge board on a pole. Spaces between bays at least 25 percent clean resting area.
Colour 70/20/10: 70% slateTeal #4A5D5B, ashConcrete #8B8577 and sootCharcoal #202624; 20% patinaCream #C8BEA6 on awning lit folds and badge board; accents under 10% total, rust #8A4A32 only on awning joints, ochre #B89346 only on core doorway warning corner, sage #68725E under 2% in core wall joints, one signal cyan #6FD3D6 mark under 1% on the single core slot only, matte, not glowing. Saturation s at most 0.22 outside accents. Three value bands 180-200 / 95-145 / 35-70, never pure black; average key 155-190.
Hard-edged selection-like material zones, controlled visible brushwork 8-16 px primary and 3-6 px secondary along fabric folds and panel edges, 3-5 value ramps per role, dark teal shadow mass instead of black outline, no airbrush, no plastic smoothness, no photo micro-detail.
Albedo / base colour only: no baked light, no ambient occlusion, no contact shadow, no cast shadow, no key light, no glow except the single matte cyan interface, no window glow.
Negative: readable text, Animal City Animation or other IP props, neon signage, photorealistic 3D render, people or animals, written price tags, currency symbols, neon night market, mascot vendor, overloaded small props.
```

---

## 附录：十二张卡的交界与自检（不新增门禁）

| 卡 | 归属 / 功能母题 | 唯一强斜线 | 深洞口 | 顶部记忆钩 | 第一落点 |
|---|---|---|---|---|---|
| 01 维修铺 | 跨区 / 修 | 服务臂夹通用模块 | 深维修口 | 偏置规格板 | 深维修口 |
| 02 街角服务亭 | R06 / 通用服务 | 织物檐斜撑 | 深服务口 | 偏置信号片 | 深服务口与空槽 |
| 03 能源站 | R04 能量方 | 检修斜撑杆 | 深通行洞口 | 单只排热帽 | 空凳位与斜撑 |
| 04 协议校准庭 | R01 协议方 | 斜臂夹样件 | 深入门闸 | 偏置标准板 | 深入门闸 |
| 05 居住单元 | R06 新洲 | 雨檐斜撑 | 深入口 | 偏置设备帽 | 深入口与外挂轨 |
| 06 储能站 | R04 能量方 | 抽出斜悬的匣 | 深检修洞口 | 偏置汇流帽 | 空腔承托槽 |
| 07 边境闸站 | R09 边境帮派 | 前倾的记忆闸 | 三闸共用深通行洞口 | 三片无字标牌 | 前倾闸 |
| 08 裂谷中转站 | R07 裂谷派系 | 微上仰窄桥 | 无字标记深门框 | 无字电台横杆 | 桥的远端落点 |
| 09 封锁区自造工坊 | R08 封锁区 | 门架斜撑入承托架 | 深工坊洞口 | 钝角封住容器 | 承托架 |
| 10 法规档案站 | R03 法规方 | 抽出斜抽屉盘 | 深登记洞口 | 缺角封印板 | 抽出盘与空位缺口 |
| 11 资本结算亭 | R05 资本方 | 斜向放下的卷帘 | 深结算洞口 | 倾斜空框 | 卷帘缺口 |
| 12 新洲互助棚 | R06 无主 | 斜拉绳 | 内核深门洞 | 无字行会牌 | 内核门口 |

**逐卡自检（出图后执行）**：① 黑剪影下地面接触线—深洞口—唯一强斜线—顶部记忆钩逐段可指认，强斜线只有一条；② 25%/256px 缩略三段与一个记忆钩仍成立，边缘能量 ≥0.7；③ 灰度亮/中/暗三层分开，暗是暗青不是纯黑；④ 三类科技外露设施与两类废土痕迹都能在画面上指出；⑤ 零可读文字 / 零 IP 具体道具 / 零霓虹；⑥ 跨材质渐变 ≤1%，非 EMISSIVE 发光像素 = 0；⑦ 机位记录 pitch≈55、yaw≈25、orthoSize 13、PPU 96 后仍可复算；⑧ 机位与像素口径不因新方向改变。

**标签与边界**：全部建筑语言、材料、剪影、色彩为【DESIGN】概念提案；势力职能与冲突为【INFERRED】；R08 独有物内容、R02 短板、R04 替班人等正典空缺仍为 `[NEEDS CEO]`，本件不填补。本件不是资产，不代表 G-ART 通过，不改动任何世界数据或代码。
