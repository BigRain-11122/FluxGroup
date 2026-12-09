# 笔触参考回归 v1（用户建议采纳）

> 2026-12-06 · 用户指出：喜欢最初参考图的笔触感。此条作为 v4 明亮正向之上的**风格加法**，不回到灰暗低饱和。
> 参考图：`C:\Users\Dasheng\.codely\temp\0f997b51-4c1a-576f-9ec7-9bb47061a35c\image.png`
> 本件不改机位、栅格、世界数据；只强化材质表面的手绘笔触语言。

## 0. 参考图的可取之处

- 混凝土、金属、帆布、屋顶瓦面都有**可见刷痕与块面笔触**，不是均匀 CG 材质。
- 笔触是结构性的：沿受力与材质方向走，边缘保留硬边，不靠噪点堆旧。
- 掉漆、尘斑、接缝草都落在功能位置，说明“被使用过”。
- 主体仍读得清；笔触没有盖掉剪影和洞口。

## 1. 硬规则（进入新出图）

| 项 | 规则 |
|---|---|
| 主笔触 | 8–24 px（96 px·m⁻¹ 下 0.08–0.25 m），金属横向拖拽、混凝土短促点擦、帆布沿折缝长线、树脂沿接缝短线 |
| 次笔触 | 3–8 px，只用于掉漆边、积尘、磨损角；<2 px 高频噪点禁止充当笔触 |
| 簇数 | 每材质区 1–3 簇，全件 ≤8 簇；至少 20% 留白 |
| 存活 | 50% 缩略后仍可指认笔触方向；不得变成纯噪点 |
| 明度 | 每角色 3–5 档明度；笔触只在档内变化，不新增连续长尾 |
| albedo | 只含基色 + 笔触；不得把阴影、AO、窗光、接触影画进底色 |
| 与 v4 关系 | v4 负责阳光亮版；本件负责让亮版表面“有手绘触感” |

## 2. Prompt 必加段

```text
visible heavy brushwork, hand-painted blocky strokes, brush drag follows material direction,
8-24 px primary strokes and 3-8 px secondary edge wear, hard-edged selection-like material zones,
3-5 value ramps per role, chipped paint and dust only at functional joints, no airbrush,
no plastic smoothness, no photo micro-detail.
```

## 3. 负面词增量

`flat vector, pure flat colour, smooth fill, no brush texture, airbrushed, plastic, waxy, over-smoothed, micro-photo detail, noise grain`

## 4. 验收
1. 原生尺寸能指出至少 3 个材质区各自的笔触方向。
2. 50% 缩略后笔触仍能读，剪影和记忆钩不被盖。
3. 高饱和 ≤允许范围，亮版 v4 明度结构不破。
4. 无可读文字、无 IP 角色/道具、无近黑、无霓虹。
5. 仍是概念候选，不冒充 G-ART 通过。
