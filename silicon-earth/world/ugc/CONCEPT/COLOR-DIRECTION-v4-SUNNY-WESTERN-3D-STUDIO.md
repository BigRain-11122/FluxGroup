# 配色与气质 v4：正向 / 阳光 / 科技 / 美式三维动画工作室感 / 动物都市式活力

> 2026-12-06 用户定谳：不要阴暗，要“正向的、阳光的、科技的、美式三维动画工作室的、风动物都市”。
> 本件取代 v2 的灰暗低饱和与 v3 的偏冷克制口径；保留硬门：不照搬 IP、无伪文字、机位 55/25/ortho13、albedo 不带光、EMISSIVE ≤1%、世界数据不伪造。

## 0. 一句话目标

做一个**阳光、可信、可亲近的硅基文明**：像美式三维动画工作室/动物都市那样第一眼明亮、有生命力、有城市活力，但底层仍是算力/温度/带宽/陪伴与记忆机制驱动的硅基世界。

## 1. 气质四支柱

| 词 | 可执行定义 |
|---|---|
| 正向 | 主角与场景的第一情绪是“能修好、有人帮、明天会更好”；冲突元素面积 ≤10% |
| 阳光 | 12h 基准为暖白日光，亮组 ≥55%，暗组 ≤8%，近黑 ≈0；阴影是浅暖灰/浅青，不是黑 |
| 科技 | 每区有可指认的公共服务设施与柔性界面；科技藏在使用痕迹里，不做霓虹赛博、不做冷黑面板 |
| 美式三维动画工作室感 | 形状语言圆角/切角结合、大眼式可读性、亲切比例、材质有触感；但不幼态、不玩具化、不照搬角色 |
| 动物都市式活力 | 每区色相/作息/产业/尺度可辨，城市像角色；但不照搬气候墙、区名、角色与配色 |

## 2. 新明度与色彩目标

| 指标 | v4 目标 |
|---|---|
| 平均明度 | 155–190 / 255 |
| 亮组（175–225） | 55–70% |
| 中组（110–175） | 25–40% |
| 暗组（60–110） | ≤8% |
| 近黑（<40） | 0–1%，仅极小开口深芯 |
| 高饱和 s>0.45 | ≤18%，只落在交互、警示、织物与主色小面积 |
| 留白 | ≥25%，明亮干净休息区 |
| 色角色 | 48–64；单件 16–96 |

## 3. 亮色板（沿用 style.json 角色，使用高 ramp）

- 主导亮色：`animeCream #E8DCC4` 与 `dustConcrete #A7A196` 高 ramp，用于墙、瓦、台基、帆布。
- 结构色：`oxideTeal #4A7C82`（明亮档）、`sageWeeds #7E8B6A`、`rustEnamel #C65A2E` 中档。
- 点缀：`signalCyan #6FD3D6` ≤1% 仅 EMISSIVE；`hazardOchre #D8A93A` ≤5% 警示；rust 高 ramp ≤5% 关节/掉漆。
- 暗部：`charcoalOpenings #262A2C` 只做小开口，并用亮 ramp 保证 p10 ≥85/255。

## 4. 九区明亮基因 [INFERRED]

| 区 | 阳光主色 | 结构色 | 点缀 |
|---|---|---|---|
| R01 | cream + pale concrete | bright oxideTeal | cyan 校准接口 |
| R02 | warm cream + concrete | oxideTeal + rust | ochre 警示、rust 工痕 |
| R03 | cream + pale concrete | oxideTeal | cyan 记忆槽、小 rust 封条 |
| R04 | cream + concrete | oxideTeal + sage | ochre 警示、暖灯芯 |
| R05 | cream 高 ramp | oxideTeal | cyan 结算徽、ochre 分隔 |
| R06 | cream + rust 暖帆布 | oxideTeal + sage | rust/ochre 小面积热闹 |
| R07 | light concrete + cream | oxideTeal + sage | cyan 桥锚点 |
| R08 | pale concrete + cream | oxideTeal + rust | ochre 自造标记 |
| R09 | light concrete + cream | oxideTeal | ochre 队列、cyan 记忆闸 |

## 5. Prompt 必写段

```text
bright optimistic sunny high-key, friendly Western 3D Animation Studio-like shape language, stylized 3D sensibility
translated to fixed orthographic 2.5D, warm daylight, clean cream and light concrete dominance,
lively but controlled district identity, soft dark-teal shadows never black, hopeful mood,
clear silhouette and readable face/object shapes, technology hidden in friendly public service
infrastructure, not cyberpunk, not gloomy, not near-black, not candy oversaturated.
```

## 6. 硬禁
- 阴暗、低 key、灰炭主导、近黑大块。
- 冷黑科技面板、霓虹赛博、紫粉青高饱和铺满。
- 美式三维动画工作室式幼态大头小身、玩具塑料感、 celebrity face。
- 动物都市角色/地名/配色/气候墙/口号/具体道具。
- 可读文字、伪字形、logo、水印。

所有旧图与规格中“灰炭主导 / sootCharcoal 70% / 近黑 12%”口径全部作废，以本件为准。
