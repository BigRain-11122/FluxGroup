# 配色方向 v3：明亮乐观版（修正 v2 过暗）

> 2026-12-06 · 用户判负：v2 及改造图「太阴暗了，动物都市动画不是这样的」。
> 本件取代 `COLOR-DIRECTION-v2.md` 的“低饱和灰炭主导”口径；保留其硬闸（albedo 不带光、EMISSIVE ≤1%、无伪文字、无糖果色），但重做明度与色彩结构。
> 权威：`style.json` paletteRoles、`art-world-v1.json`、`CANON-AUDIT-v1.md`。本件只改美术方向，不改 cameraDigest/栅格/世界数据。

## 0. 诊断：为什么暗了

- 过去把“高级/不油腻”误写成“低饱和 + 灰炭主导 + 大暗部”。
- 实测后果：亮组 ~4–9%、中组 ~14–19%、暗组 ~29–30%、近黑 ~12%；画面显得沉重、压抑，与 Animal City Animation 的高明亮城市感相反。
- 用户裁决：这不是目标。**高级 ≠ 暗；高级 = 明度分层清晰、色相受控、材质可信、留白充足。**

## 1. 新目标：高明亮、多色但受控

| 指标 | v3 目标 | 说明 |
|---|---|---|
| 平均明度 L | 130–175 / 255 | 明亮但不惨白 |
| 亮组（180–220） | 45–60% | animeCream / dustConcrete 高 ramp 主导 |
| 中组（110–170） | 30–45% | oxideTeal / sageWeeds / rustEnamel 中 ramp |
| 暗组（55–95） | ≤12% | 洞口/凹槽；不得纯黑 |
| 近黑（<35） | ≤1% | 只允许极小开口深芯 |
| 高饱和 s>0.45 | ≤15% | 只落在标识、交互、警示与织物小面积 |
| 色角色 | 48–64，单件 16–96 | 沿用 style.json |
| 留白 | ≥25% | 干净休息区，给眼睛休息 |

## 2. 色脚本（亮版 70/20/10）

- **70% 明亮基底**：`animeCream #E8DCC4` 与 `dustConcrete #A7A196` 的高/中 ramp；墙面、瓦面、台基、帆布。
- **20% 结构色**：`oxideTeal #4A7C82`、`sageWeeds #7E8B6A`、`rustEnamel #C65A2E` 中低饱和 ramp；金属、植物、旧漆。
- **≤10% 点缀**：`signalCyan #6FD3D6` ≤1%（仅 EMISSIVE 交互）、`hazardOchre #D8A93A` ≤5%（警示/底座）、`rustEnamel` 高 ramp ≤5%（关节/掉漆）。
- **暗色**：`charcoalOpenings #262A2C` 只做洞口与深槽；用其亮 ramp 使 p10 ≥65/255，绝不铺满画面。

## 3. 九区明亮色彩变体 [INFERRED]

| 区 | 明亮主调 | 结构色 | 点缀 | 情绪 |
|---|---|---|---|---|
| R01 协议洲 | cream + light concrete | oxideTeal | cyan 接口 | 干净、可信、可教学 |
| R02 产能洲 | light concrete + warm cream | oxideTeal + rust | ochre 警示、rust 掉漆 | 热闹、忙碌、有秩序 |
| R03 法规洲 | cream + pale concrete | oxideTeal | cyan 记忆槽、rust 封条痕 | 明亮但带空缺 |
| R04 能量洲 | cream + pale concrete | oxideTeal + sage | ochre 警示、一暖灯芯 | 清晰、工业、缺人可读 |
| R05 资本洲 | cream 高 ramp | oxideTeal | cyan 结算徽、ochre 分隔 | 开放、留白大、等待感 |
| R06 新洲 | cream + rust 暖布 | oxideTeal + sage | rust/ochre 小面积 | 热闹、年轻、无根 |
| R07 裂谷 | light concrete | oxideTeal + sage | cyan 桥锚点 | 明亮灰区，不阴暗 |
| R08 封锁区 | pale concrete + cream | oxideTeal + rust | ochre 自造标记 | 封闭但不是黑窟 |
| R09 边境 | light concrete + cream | oxideTeal | ochre 队列、cyan 记忆闸 | 有序排队、明亮治理缺口 |

禁止把九区做成“冷区/暖区 + 霓虹夜景”；我们学的是**每区有公共服务逻辑与可辨色相**，不是原作具体色板。

## 4. 价值与光的新口径

- albedo 仍不带光；引擎侧用高 key 光、浅暗青阴影、低对比但分层明确。
- 12h 基准画面应是全天最明亮、最准色板；6h/18h 暖，0h 冷但不黑。
- 洞口用 `charcoalOpenings` 亮 ramp + 内嵌小亮部，让暗部可辨；不得用近黑大面积。
- 50% 缩略仍读三段剪影与一个记忆钩；只是底色更亮、色相更丰富。

## 5. 呈图验收
1. 平均明度 130–175；亮组 ≥45%；暗组 ≤12%；近黑 ≤1%。
2. 高饱和只落允许小面积；单件色数 ≤96；无第二色系铺满。
3. 灰度三档仍分离，但整体高 key；不是灰暗一片。
4. 无可读文字、无 IP 角色/道具/配色、无霓虹赛博、无糖果全饱和。
5. cameraDigest、门尺寸、0.25/0.125 栅格、EMISSIVE ≤1% 不变。

生成 prompt 必须写：`bright optimistic high-key, clean cream and light concrete dominance, controlled colour, no gloomy low-key, no near-black, no neon`.
