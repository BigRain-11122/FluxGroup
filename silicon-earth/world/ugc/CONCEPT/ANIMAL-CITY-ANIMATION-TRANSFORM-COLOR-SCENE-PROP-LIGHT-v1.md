# 动物都市方法改造硅基世界：配色 / 场景 / 道具 / 灯光全表 v1

> 日期：2026-12-06 · 性质：按用户令将 `RESEARCH-ANIREPO-REPO-subsidiaries/cph4/tools/Bsubsidiaries\cph4\tools\BM-B-PERF-MAX.cmd-B-PERF-subsidiaries\cph4\tools\BM-B-PERF-MAX.cmdAX.cmdAP.mdAP.mdAL-CITY-ANIREPO-REPO-subsidiaries/cph4/tools/Bsubsidiaries\cph4\tools\BM-B-PERF-MAX.cmd-B-PERF-subsidiaries\cph4\tools\BM-B-PERF-MAX.cmdAX.cmdAP.mdAP.mdATION-*` 的可迁移规则落到硅基世界具体美术元素。
> 边界：只迁移机制，不照搬角色、地名、配色、气候墙、微缩围栏、具体镜头语言或任何 IP 专属设定。
> 本件不改正典；所有 [INFERRED] 需 CEO 裁决后才可升格。硬约束来自 `art-world-v1.json`、`style.json`、`COLOR-DIRECTION-v2.md`、`CANON-AUDIT-v1.md`。

## 0. 总法

1. **配色不是换色，是公共服务的结果**（V1/V5/V6）：每区先回答“这里的气候/带宽/温度/带宽/陪伴问题怎么被设施解决”，再定色。
2. **场景不是背景，是市民一天的可行走证据**（R3/V5）：从进门、办事、等待、离开四步反推设施。
3. **道具不是装饰，是尺度与职能的实体化**（V18）：把手、踏面、挂牌高度必须按使用者分档；制造下限让小尺度件显得偏大是可信细节。
4. **灯光属于引擎，不属于 albedo**（本工程硬门）：色脚本只定基色面积与明度档；光/AO/影子全部独立通道。
5. **每区一个强斜线、一个深洞口、一个记忆钩**：不靠多焦点堆砌。

## 1. 九区配色表（70/20/10）

| 区 | 70% 主导（低饱和） | 20% 次级 | ≤10% 点缀（位置唯一） | 色温/情绪 `[INFERRED]` |
|---|---|---|---|---|
| R01 协议洲 | `ashConcrete #8B8577` + `sootCharcoal #202624` | `slateTeal #4A5D5B` | `signalCyan #6FD3D6` ≤1%，仅标准接口 | 中性偏冷；均匀、可测量 |
| R02 产能洲 | `slateTeal #4A5D5B` + `ashConcrete` | `patinaCream #C8BEA6` | `rustEnamel #8A4A32` 关节/掉漆；`hazardOchre #B89346` ≤2% 警示 | 中性偏暖；工业密度高 |
| R03 法规洲 | `sootCharcoal` + `ashConcrete` | `patinaCream` 补片 | `signalCyan` ≤1% 记忆槽；封条痕用 `rustEnamel` 极小 | 冷、低照度，但洞口不为黑 |
| R04 能量洲 | `ashConcrete` + `sootCharcoal` | `slateTeal` | `hazardOchre` 警示带；唯一暖白灯芯 | 冷暖对位；缺人感由空位表达 |
| R05 资本洲 | `ashConcrete` + `sootCharcoal` | `patinaCream` 亮组 | `signalCyan` ≤1% 结算徽 | 中性、留白大；权力靠层级高度 |
| R06 新洲 | `slateTeal` + `ashConcrete` | `patinaCream` 帆布 | `rustEnamel`/`hazardOchre` 各小面积；`signalCyan` ≤1% 核心槽 | 热闹但主调不散；无根感由可移动物表达 |
| R07 裂谷 | `sootCharcoal` + `ashConcrete` | `slateTeal` | `signalCyan` ≤1% 桥锚点 | 灰、边界感；不用阵营色站队 |
| R08 封锁区 | `slateTeal` + `sootCharcoal` | `ashConcrete` | `rustEnamel` 废料；`hazardOchre` 自造标记 | 暗、封闭；独有物不靠发光 |
| R09 边境 | `ashConcrete` + `sootCharcoal` | `slateTeal` | `hazardOchre` 队列标记；`signalCyan` ≤1% 记忆闸 | 纵向队列感；三窗口不等高 |

硬规则：非 EMISSIVE 区发光像素 = 0；高饱和 `s>0.35` 像素 ≤5%；单件色数 ≤96；亮/中/暗三档必须在灰度下分离。

## 2. 九区场景表（市民的一天）

| 区 | 进门 | 办事 | 等待 | 离开/后果 |
|---|---|---|---|---|
| R01 | 多尺度入口、规格化台基 | 校准台给芯片样本定标 | 教学棚下留白 | 校准结果影响谁能进协议接口 |
| R02 |  conveyor 入口 + 小门嵌大门 | 吊臂夹壳体入维修位 | 工会墙/工票墙 | 工票欠账进入关系与账 |
| R03 | 登记口、封条痕 | 档案托盘抽出记忆令牌 | 长椅有一个空位 | 找回/找不到写入记忆与传闻 |
| R04 | 闸门、管道线 | 替班工位（空凳） | 值班痕、暖灯芯 | 缺班导致断电，记忆断段 |
| R05 | 分割广场一条硬线 | 结算窗口、评级桅杆 | 空置半边的等待棚 | 价格/抽成写入产能与交换 |
| R06 | 可移动摊车、双层入口 | 互助会挂点、货箱 | 斜拉绳下的通行留白 | 外来者被吸收或保持无主 |
| R07 | 断头路、窄桥 | 中立电台、修路队 | 中间人棚 | 路是否修好改变区域状态 |
| R08 | 门禁院墙、内院 | 自造龙门封存独有物 | 黑市遮挡区 | 独有物进入黑市传闻 |
| R09 | 长队坡道、三闸 | 活/死/记忆三窗口 | 队尾帆布棚 | 排队结果改写通行与记忆 |

每区场景硬证：①能回答“谁建的/谁维护/谁受益/谁被排除”；②至少一处机械界面（桥、闸、管道、卷帘、门中门）；③至少一处“被使用过”的痕迹；④至少一处负空间（洞口/留白/缺口）；⑤禁止可读文字。

## 3. 道具表（职能化）

| 道具族 | 所属区 | 职能 | 尺度/制造下限 | 视觉证据 |
|---|---|---|---|---|
| 校准框 + 芯片样本 | R01 | 定标准/身份 | 小件嵌大框 | 无字几何刻度、单一 cyan 接口 |
| 传送带 + 多尺度门 | R02 | 物流/通行 | 门中门、坡道 |  conveyor  spine、吊臂夹壳 |
| 档案托盘 + 记忆令牌 | R03 | 清账/找回 | 抽屉可抽出 | 深青腔体、令牌亮边 |
| 阀门挂牌 + 空凳 | R04 | 替班/维修 | 凳高 0.45m | 空凳完整可见、唯一暖灯 |
| 评级桅杆 + 倾斜空框 | R05 | 评级/空置 | 框高 >人 | 无字几何分割、不放霓虹 |
| 摊车 + 行会牌 | R06 | 互助/以物易物 | 可移动、把手分档 | 层叠帆布、斜拉绳 |
| 窄钢桥 + 电台横杆 | R07 | 通行/传闻 | 桥宽仅单人 | 材料接缝、无阵营色 |
| 自造龙门 + 封存箱 | R08 | 自造/藏物 | 拼装件偏大 | 使用痕迹、不可见内容 |
| 三闸 + 三标牌 | R09 | 通行/记忆处置 | 三闸不等高 | 队列脊线、无字标牌 |

道具硬规则：不得增加第 13 个材质族；不得让道具带可读文字；不得用发光代替表面变化；不得为镜头改尺度。

## 4. 灯光表（引擎侧，不进 albedo）

| 状态 | 主方向 | 色温/色彩响应 | 阴影/发光 | 验收 |
|---|---|---|---|---|
| 0h 夜 | 无太阳，环境冷 | 墙压向 `sootCharcoal`，暗部可辨 | 无直射投影；仅 EMISSIVE 徽/槽/灯芯 | p10 ≥65/255；非 EMISSIVE 发光=0 |
| 6h 晨 | 低角度左上 | 2000–3500K，暖扫檐口/瓦脊 | 长影向左下，雨棚下可读 | 影子方向与太阳方位一致 |
| 12h 午 | 高处 | 5500–6500K，色板最准 | 短影贴墙脚，洞口仍最暗 | 色簇稳定；无双阴影 |
| 18h 昏 | 低角度右上转左上 | 2700–4000K，暖橙压顶 | 长影回归，机械臂影可分离 | 2 秒内可与 12h 区分 |
| 晴/雨 | 单一主光/湿面降一档 | albedo 不变 | 湿面仅改 roughness/镜面克制 | 不画水渍进 albedo |
| 雾/雪 | 深度雾≤30%去饱和 / 朝面积雪 | albedo 不变 | 雪只落 top 法线区 | 立面与洞口不积雪 |

灯光硬规则：Global Light2D 无 Shadows 属性；太阳/月亮只用 `Flux/ShadowProjector`，ShadowCaster2D 只给局部灯；禁全场景 GI bake；禁 albedo 带光。

## 5. 色彩脚本与情绪曲线（V24–V28 改造）

- 三档模式：**基准**（日常/熟悉，中性低饱和）/ **类型**（冲突/悬疑，降饱和 + 单色点）/ **情绪**（记忆峰值，仅改面积与明度，不新增 hex）。
- 每区一张情绪曲线：x=事件阶段（进/办/等/离），y=明度重心与点缀面积；曲线必须能映射到事件流。
- 调色验收：观众说不出哪里变了，但能感到“修好了/没等到/被记住/被忘了”；被注意到的修正回退。
- 与 Animal City Animation 的差别：我们不用冷暖分区法，不照搬霓虹夜景；用**公共服务 + 记忆状态**驱动色彩。

## 6. Seedream Pro 升级 prompt 模板（直接可用）

```text
AAA game pre-production key art, premium restrained stylized 2.5D, fixed orthographic
camera Euler X 55 / Y 25 / Z 0, orthoSize 13, PPU 96, 1152x1152, transparent alpha.
Subject: [one district public-service vignette from §2]. One dominant asymmetric silhouette,
one deep charcoal-teal negative space as focal point, one functional diagonal interface,
one unlettered memory hook. Props from §3 with parallel access heights and manufacturing
minimums. Colour script 70/20/10 from §1; accents only in allowed small zones; three value
bands readable in grayscale; no pure black. Hard-edged selection-like material zones,
brush edges visible at native size only, at least 20% clean resting area. Albedo only:
no cast shadow, no contact shadow, no baked AO, no window glow, no key light, no rim light.
No text, no glyphs, no logos, no neon, no candy colours, no specific IP characters or districts.
```

## 7. 呈图前检查（一票否决）
1. 是否出现 IP 专属角色/地名/配色/气候墙/微缩围栏/口号？有即重做。
2. 是否能从图中回答“谁用/谁建/谁维护/谁被排除”？不能即退。
3. 是否有且只有一条强斜线、一个最深负空间、一个记忆钩？否则退。
4. 70/20/10 是否成立？高饱和像素是否 ≤5%？
5. albedo 是否带光/AO/窗光/接触影？带即退。
6. 道具是否职能化、无字、尺度一致？否则退。

来源：`RESEARCH-ANIMAL-CITY-ANIMATION-WORLD-v1.md`、`RESEARCH-ANIMAL-CITY-ANIMATION-VISUAL-v1.md`、`RESEARCH-ANIMAL-CITY-ANIMATION-CHARACTER-v1.md`、`RESEARCH-ANIMAL-CITY-ANIMATION-NARRATIVE-v1.md`、`RESEARCH-ANIMAL-CITY-ANIMATION-AUDIENCE-v1.md`；本工程正典见 `CONCEPT/CANON-AUDIT-v1.md`。
