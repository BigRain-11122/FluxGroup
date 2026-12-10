# 天花板融合提示词首测评估 v1

> 2026-12-06 23:2x。对象：CEIL-S1/S2（seed 254101/254102），`CEILING-PROMPT-v1.md` 三专家融合 prompt，
> qwen2512 + Wuli-Turbo-2steps + 1536² + s4/cfg1/euler/shift3 + 纯米白底。产物 `subsidiaries/media/silicon-art/.../output/CEIL-S*.png`。

## 一、质的飞跃（对比此前 HP/QM 批）

融合三专家后，两张都达到此前所有本地图的最高水准：
- **结构可信度**（建筑专家贡献兑现）：折线坡屋顶、圆形焦点通风口、管线带卡箍走向、检修门、空调外机、护栏、搭接压盖关系清晰——真正读成"功能机器"，不是方盒子贴零件。
- **造型 Appeal**（美式三维动画工作室专家贡献兑现）：斜屋顶+圆窗+悬挑雨棚，剪影有方向感和记忆点，50%缩略可读。
- **色板**（色彩专家贡献兑现）：青灰绿主、混凝土包边、深褐锈管线、纯米白底——低饱和干净。
- **精度**：1536² 下铆钉/格栅/管线细节清晰。

## 二、两个必须修的问题

### 问题1：黄黑警示条面积失控（两张都有）
`hazard-striped concrete plinth` 被 Qwen 放大成**基座整圈+门框+台沿全部黄黑条**，成为第二主色，违背"暖橙仅点缀≤9%"设定。
- 根因同 `cyan strip` 被放大——模型对 `striped/banded` 类词有面积放大先验。
- 修法：把 `hazard-striped concrete plinth` → `plain concrete plinth, one small yellow-black warning marker strip at one corner only`；
  负面加 `hazard stripes around entire base, repeated warning bands, yellow-black border framing`。

### 问题2：手绘感跨 seed 漂移（S1 手绘 / S2 偏3D渲染）
同 prompt 两 seed：S1 手绘厚涂感强，S2 屋顶有镜面高光、金属反光、阴影偏柔——向 3D 渲染滑。
- 根因：`one matte light-catching plane but no glossy specular dot` 的"高光面"被部分 seed 读成物理高光。
- 修法：`one matte light-catching plane` 改为 `one flat lighter colour block as highlight, no specular, no reflection, no environment map`；
  负面加 `glossy reflection, metal specular, smooth 3D render, raytraced shadow, ambient occlusion blur`。
  并把 `thick hand-painted` 提到更靠前（token 权重）。

## 三、门禁判定
均分目测：构图4.5/结构4.5/色板4（警示条扣分）/笔触4（漂移扣分）/情绪4.5 → 约4.3，**两图都在"可呈审"边缘但因两个问题不主动呈**。
按用户"用图说话"授权，作为方向确认图附上，明确标注两处待修。

## 四、下一步（等 LoRA 专家结论）
1. 修 v2 提示词（黄黑降级+手绘锁死）→ 2 seed 验证稳定性。
2. 融合 ComfyUI 专家 W1（两阶段超分+DetailDaemon 二阶段精修）→ 精度天花板对照。
3. 若 LoRA 专家判定可行，训建筑风格 LoRA 固化手绘感（解决 seed 漂移）。
