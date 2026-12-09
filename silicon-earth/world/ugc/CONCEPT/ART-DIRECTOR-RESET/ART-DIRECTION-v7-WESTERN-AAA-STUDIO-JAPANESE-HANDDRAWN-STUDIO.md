# 美术方向 v7：欧美 3A 工作室厚笔触 + 日式手绘动画导演二次元配色

> 2026-12-06 · 用户指定“先把欧美 3A 工作室那种厚重笔触和二次元日式手绘动画导演的配色弄出来”。本件是 v6 之上的风格锁定，不扩展世界观，不改正典机位/栅格/世界数据。
> 权威参考：Western AAA Studio Art Philosophy（GDC12/80.lv）与公开 Japanese Hand-drawn Animation Studio color design 资料；只取可迁移原则，不照搬任何角色、建筑、商标或具体场景。

## 1. 两个锚点

### Western AAA Studio 厚笔触
- 可核对原则：`Style over realism`、`Strong Silhouettes`、`Bold Use of Color`、`Painterly Style`、`Game is the Canvas`。
- 落地：大形优先，剪影强；色块成组；表面厚涂但不是乱涂；边缘有明确厚薄变化；颜色服务于阅读与叙事，不是堆写实细节。

### Japanese Hand-drawn Animation Studio 二次元配色
- 可核对原则：soft natural colors、warm earth tones、soft pastel sky、warm highlights against cool shadows、value grouping、small lived-in details。
- 落地：暖奶油/土黄/草绿/浅天蓝主导；阴影偏冷蓝绿但不黑；高光是暖白/淡金；画面像被阳光晒过，明亮、干净、有生活细节。

## 2. 硅基世界 v7 色彩锁定

| 角色 | 颜色 | 用法 |
|---|---|---|
| 主导亮面 | warm cream `#E8DCC4` + light concrete `#A7A196` | 墙、台基、设备外壳，占 60–70% |
| 次主导结构 | pale oxide teal `#4A7C82` / soft sky teal `#6FA8C7`（概念初值） | 金属框、阴影体块、窗槽，占 15–25% |
| 暖点缀 | ochre `#D8A93A` / rust `#C65A2E` | 警示、关节、掉漆边缘，≤8% |
| 冷点缀 | signal cyan `#6FD3D6` | 仅无字交互槽，≤1% |
| 阴影 | 深青蓝，不用黑 | 洞口与小缝隙；平均画面保持高 key |
| 植被/生活细节 | sage `#7E8B6A` | 仅缝隙与小盆栽，≤3% |

禁止：近黑大块、紫粉霓虹赛博、重锈垃圾堆、塑料白盒、空气刷、照片级微细节。

## 3. 笔触规则

- 主笔：8–16 px，沿金属/混凝土/帆布方向，能看出「刷过去」的动作。
- 次笔：3–6 px，用于掉漆边、积尘、接缝草、紧固件周围。
- 色阶：每个色角色 3–5 档，不用连续渐变长尾。
- 厚涂感来自笔触边界和色块厚度，不来自噪点或脏污。
- 50% 缩略仍读得出方向性笔触；小细节只在原生尺寸读。

## 4. 细节规则（欧美 3A 工作室式功能叙事）

每栋建筑必须有：
1. 一个强剪影记忆点；
2. 一个深洞口/负空间；
3. 三条可指认的功能设施：工具轨、管线/线缆、可换模块；
4. 两类使用痕迹：补丁板、缝隙积尘/掉漆；
5. 至少 25% 干净留白；
6. 一个小生活细节（盆栽/空凳/小货箱/工具），但不堆玩具感。

## 5. Prompt 核心段

```text
Western AAA Studio-style painterly thick brushwork, strong readable silhouette, bold controlled colour zones,
Studio Japanese Hand-drawn Animation Studio-inspired soft natural anime palette, warm cream and light concrete dominance,
soft sky-teal shadows, warm golden highlights, small lived-in details, high-key sunny daylight,
hard-edged brush strokes, 3-5 value ramps, clean resting areas, no near-black,
no neon cyber saturation, no plastic sheen, no airbrushed gradients, no photorealistic micro-detail.
```

## 6. 呈图判据

- 是否一眼像厚涂概念图，而不是 3D 设备渲染？
- 是否暖奶油/土黄/浅天蓝主导，暗部冷但不黑？
- 是否有至少一个生活小细节让人会心一笑？
- 是否保留硅基世界功能设施与机位 digest？
- 是否无文字、无 IP、无中世纪道具、无近黑、无霓虹铺满？

全部是概念候选，不是资产。
