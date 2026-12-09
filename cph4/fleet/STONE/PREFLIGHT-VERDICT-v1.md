# PREFLIGHT-VERDICT-v1 — 前置总闸裁决（2026-12-06）

> 依据：CEO 令「男女主/场景/灯光/构图/调色/服化道全部前置，然后分镜/KF」。
> 五席定稿：PREFLIGHT-角色定妆-v1.md / 场景服化道-v1.md / 灯光构图-v1.md / 调色-v1.md / 流程设计-v1.md。

## 总裁决：**G0 前置总闸 = FAIL — 不放行分镜/KF**

按 fail-closed：任一前置维度未过闸 → 全停。本轮 5 维无一可无条件放行。

| 维 | verdict | 能否冻结 | 关键缺口 |
|---|---|---|---|
| P0 立意 | PASS | ✅ 已冻结 | — |
| P1 角色 | **FAIL** | ❌ | 只有男主有 Krea2 权重（jman_v1_640，provisional）；女主无同底模权重必须重训；SFace him↔ref-jay 0.176 / her↔ref-xu 0.152（闸≥0.40）；六角3/6+1/6；costume 0 资产 |
| P2 场景 | 骨架可冻结 | ⚠️ 部分 | 4 物理空间锚定；板映射+缺口板待补 |
| P3 灯光 | 参数层PASS/成片层REVISE | ⚠️ 参数可冻结 | 光锁表 K1-K11 可冻结；A类5镜未重烧复测 |
| P4 构图 | 参数层PASS | ⚠️ 可冻结 | 注视链反打几何写定；待成片验视线 |
| P5 调色 | 实参可冻结/机械未验 | ⚠️ 部分 | SHOT_GRADE 逐镜表未建；B1黑点/B2 clip/B3逐镜表装配前阻塞 |
| P6 服化道 | **REVISE** | ❌ | 服装三板未独立签名、现代男装撞素T无配饰、stele v3 字层清晰可读、蓝光平板/可读纸卡未清 |

## 导演席决定：按阻塞程度排序执行，不跳过

**第一优先：P1 角色重训（真正的根因）**
1. 用 `D:\ComfyUI\python_embeded\python.exe`（torch 2.11+cu130 cuda=True，已实测）装 ai-toolkit 依赖。
2. 男主：Krea2 底模重训（jman_v1_640 路线），数据集用已筛的年轻档锚，caption 修 jman_v4 的 "a photo of a woman" 污染。
3. 女主：Krea2 底模从零训（face_xuruoyan_v1 是 SDXL，不能跨底模用）。
4. 验收：SFace 六角中位≥0.40/最低≥0.28、跨角色≤0.30、六角覆盖 6/6；不过不进分镜。

**第二优先：P6 服化道补签**
- 三套 costume 独立板+签名（COSTUME-M01/F01/S01），部件级锚已写定；
- stele v3 字层虚焦重出板（OCR 成字=0）；清蓝光平板/可读纸卡帧。

**第三优先：P5 调色逐镜表 + 装配复算**
- 建 SHOT_GRADE 逐镜表替换 zone_grade 中点挂档；B1/B2/B3 装配前必过。

**第四优先：P3 灯光 A 类五镜重烧复测。**

## 放行条件

G0 放行证 `PREFLIGHT-PASS-STONE-v1.json` 仅在以下条件全部满足时由导演席+制监席双签发放：
- P1 SFace 六角闸全 PASS（角色重训完成）
- P6 costume 三板签名 + stele 虚焦板 + 蓝光平板清除
- P5 SHOT_GRADE 逐镜表 + measure_grade 复算达标
- P3 A 类五镜重烧后 blue%≤2% + p1 落带 + 光源名词=1

**未发放放行证前，D1 分镜/D2 KF 一律不得开工。** 已烧的 8 个 v12 候选镜只作素材库，不进装配。

---

署：导演席（主会话，负全责）｜ 审＝五席前置定稿
