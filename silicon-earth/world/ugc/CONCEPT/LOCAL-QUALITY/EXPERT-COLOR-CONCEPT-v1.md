# 色彩脚本与概念设定专家结论 v1（本地出图天花板专项）

> 2026-12-06。核心=「明度定义形体，饱和度定义重要性」；低饱和但不脏=暗部降饱和+色相偏冷、禁用纯黑。
> 来源：PixelSanctuary 色彩脚本、GamineAI 环境概念、MasterDemos 色温、Japanese Hand-drawn Animation Studio 色彩方法、Naughty Dog 环境叙事。

## 一、精确 HEX 色板（面积配比 55/24/10/9/2）

### 主色·青灰绿墙板 55%
| 面 | Hex | H/S/L | 面积 |
|---|---|---|---|
| 受光 | `#94A89A` | 138°/10%/62 | 16% |
| 中间 | `#7A9083` | 145°/9%/52 | 26% |
| 背光 | `#586B66` | 164°/10%/38 | 13%（色度0.075低于中间面→不脏） |

### 辅色·混凝土暖灰 24%
受光 `#C9BFAD`(39°/21/73) 7% / 中间 `#A89E8E`(37°/13/61) 11% / 背光 `#7E7669`(37°/9/45) 6%

### 点缀·暖橙 9%（唯一高彩度区）
主 `#D98A4E`(26°/65/58) 4% / 暗 `#B96F3C`(24°/51/48) 2.5% / 褪色 `#CD8C59` 2.5%

### 暗部·深褐锈金属 10%
`#6E5342`(35) / `#4E3B32`(25) / 最深 `#382C27`(19)——**不用纯黑**

### 高光 2%
`#E4E0D3`(粉白) / `#E8B27A`(橙尖) / `#A9B9AC`(绿边)

## 二、三面明度矩阵（数字化硬边叠加）
| 材质 | 亮L | 灰L | 暗L | 跨度 | 色相漂移 |
|---|---|---|---|---|---|
| 青灰绿墙板 | 62 | 52 | 38 | 24 | 138→145→164°（暖→冷） |
| 暖灰混凝土 | 73 | 61 | 45 | 28 | 几乎不动，靠降饱和 |
| 深褐锈金属 | 35 | 25 | 19 | 16 | 微暖→更沉 |
| 褪色篷布 | 62 | 52 | 39 | 23 | 27→25° |
| 锈斑 | 44 | 37 | 27 | 17 | 26→21° |

**硬边六步**：①三面硬边填色(0px羽化) ②相邻ΔL≥10、总跨22-28 ③色相随明度走(亮向黄8-15°/暗向青蓝10-20°)、饱和持平或更低 ④旧化=跳一级色号的硬边多边形(5-15%面积) ⑤锈从螺栓/焊缝锚点向下长 ⑥灰度测试+128px缩略测试双验。

## 三、暖冷对比核心（与美式三维动画工作室专家互证）
1. **色相微移而非饱和偏移**：受光青绿145→138°、暗面→164°；橙受光26→20-24°；饱和全程不动。这是"通透"来源。
2. **同时对比白拿冷暗部**：受光做足暖，低彩度暗面自动读冷——**不要额外往暗部塞蓝**。
3. **禁用黑**：暗部用 `#382C27`/`#586B66` 有彩色相的暗。
4. **暗部降噪**：亮面内部ΔL 10-14，暗面只6-8。
5. **色彩预算**：85%画面 chroma<0.11，橙(C0.45-0.55)全集中门/雨棚/警示(≤9%)。
6. **邻接判断**：同一色在不同邻色旁冷暖不同，永远用邻色判断。
7. **大面微漂移仍是硬边**：一面绿墙=60%中间+25%受光+15%暗面三块硬边，绝不喷笔。

## 四、8 个叙事母题（结构写史，非贴纸）
1. 被修过三次的门框（三圈错位嵌套：混凝土→青绿补板→锈钢）
2. 临时加装的线缆桥架（歪斜螺栓在墙上、线缆穿开孔露里层）
3. 被封死的旧窗（混凝土填平色差微妙、旧绿框外缘露一圈）
4. 后加雨棚与原檐口错位（两支柱一混凝土一锈钢、下方雨水冲痕）
5. 批次不同的补漆块（色号略偏、底沿流挂痕）
6. 锈从固定件向外生长（螺栓/焊缝为起点、重力向下拖硬边片）
7. 被摸亮的通行带（转角竖向磨光带、周围积灰）
8. 预留却未用的结构（空白墙锚固点+短管+空白安装板）

## 五、英文 prompt 段
**色板A**：`Strictly limited low-chroma palette: dominant blue-gray-green wall cladding [lit #94A89A, mid #7A9083, shaded #586B66] 55%; warm-gray concrete trim [#C9BFAD, #A89E8E, #7E7669] 24%; dark brown rusted metal [#6E5342, #4E3B32, #382C27] 10%; sparse warm orange [#D98A4E, #B96F3C] 8%; high-key highlights [#E4E0D3, #E8B27A] 2%. Muted, earthy, clean not muddy, no gray wash.`
**三面B**：`Three large flat value planes only — lit, mid-tone, shadow — separated by hard structural edges; value ladder L62/L52/L38, adjacent gap 10-14, span 24. Structural self-shadow: overhang, window returns and inset panels cast exact hard-edged shadow shapes. Flat color-block painting, crisp selection edges.`
**暖冷C**：`Warm-cool contrast carried by tiny hue drift, never by added saturation: sunlit faces shift 8-15 degrees toward yellow-green; shadow faces shift 10-20 toward cyan-green while chroma stays equal or lower. Simultaneous contrast does the work. Never use black; desaturate shadows toward #586B66. Keep 85% below chroma 0.11; spend color budget on orange accents at door and awning.`
**叙事D**：8母题的英文描述见专家输出（door frame rebuilt three times / retrofitted cable tray / sealed former window / mismatched canopy / repaint patch / rust from bolts / polished traffic band / unused anchor plates）。

## 六、执行建议
与美式三维动画工作室专家的"明度+色温做层级、品牌词禁用、光叙事移到物体表面"完全一致——两份可无缝融合。等 ComfyUI/LoRA 专家结论回来后统一出天花板测试批。
