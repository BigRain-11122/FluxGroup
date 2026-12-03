# 《简单爱》复古动画风正典 v1（JD-ANIME-STYLE）

> 令源：CEO 2026-12-03 原话「简单爱你重新烧分镜吧，要多元化，比如说这个你就走纯爱复古漫画风，走那时候流行的动画风格，年轻的初高中青少年懵懂纯洁的初恋」
> 定位：**本曲专属视觉路线**（多元化＝不同曲目各走一条路线；《简单爱》＝复古动画），不改其它曲的路线。
> 状态：风格已过两轮样张验证（`media/mv-album-001-jay/jd-anime/kf-probe*/`），本件是执行正身。

## 一、风格定义（一句话）

**1990 年代末—2000 年代初的日本电视动画赛璐璐质感**：手绘细墨线 + 平涂两阶阴影 + 手绘背景 + 轻胶片颗粒，
低饱和暖土色系，画面留白多、构图安静——不是现代萌系，不是 3D。

## 二、模型与参数（本机实测）

| 项 | 值 |
|---|---|
| 模型 | `animagine-xl-4.0.safetensors`（本机 `D:\ComfyUI\ComfyUI\models\checkpoints`） |
| 分辨率 | 1344×768（16:9，与全专辑一致） |
| 采样 | steps 30 / cfg 5.0 / `euler_ancestral` / `normal`（probe2 验证值；probe1 的 dpmpp_2m+karras 偏艳） |
| 负向 | `3d, realistic, photorealistic, live action, cgi, modern anime, moe, glossy skin, neon, magenta, oversaturated, high contrast, text, watermark, signature, logo, extra people, bad anatomy, deformed hands, nsfw, mature content, adult, heavy makeup, modern city` |

## 三、Prompt 三层骨架

```
[ERA 块] + [人物块 或 空镜说明] + [场景/光/构图]
```

**ERA 块（每镜必带，逐字复用）**
```
masterpiece, best quality, very aesthetic, retro artstyle, 1990s (style), 1990s tv anime,
cel shading, flat color, hand-drawn linework, thin ink outline, hand-painted background art,
muted colors, low saturation, earthy warm palette, soft film grain, anime screencap, 16:9
```

**人物块**
- 他：`1boy, teenage boy, 16 years old, short black hair, plain white short-sleeve shirt, loose dark trousers, canvas shoes`
- 她：`1girl, teenage girl, 16 years old, long straight black hair, plain white sailor uniform with pale blue collar, knee-length pleated skirt, white socks, canvas shoes`

**场景块（台湾 2001）**
```
old Taiwanese street, weathered tile walls, metal window grilles, faded shop signs,
utility poles, tangled overhead cables, concrete paving
```

## 四、人物与尺度红线（未成年保护）

1. 年龄写死 **16 岁**，校服朴素（白短袖衬衫／水手服＋**过膝**百褶裙）、白袜帆布鞋，不化妆。
2. **禁**：任何性感化（短裙超膝、贴身透视、暴露、媚态）、禁浓妆、禁成熟身形、禁撩人姿势。
3. 情感表达走「羞涩三态」：抓袖口又放开 → 抬眼半拍 → 她先伸手；靠**手、影子、背影**承载，不靠脸特写。
4. 每张出图后按本件 §七 自检，不合格即重出（同词同种子重抽只会得到同一张坏图，要改词或换种子）。

## 五、双人镜语法（本机型硬约束）

- `animagine` 画**双人近景/对视**会**叠影或丢人**（probe1 P03/P04、probe2 Q03/Q04 四连实证）。
- 因此：**双人只允许出现在中远景背影/剪影**（probe2 Q02 成功形态：`two teenagers, 1boy on the left and 1girl with long black hair on the right, seen from behind, both visible`）。
- 近景感情戏一律拆成**正反打单人镜**或**物件特写**（手、影子、伞、积水、车座）——这正是 90 年代动画的常规语法，不是妥协。

## 六、调色与时段

| 时段 | 基调 |
|---|---|
| 晨（巷口/石板路） | 暖白侧光 + 湿地面反光，低饱和 |
| 午后（操场） | 暖黄 + 空气尘埃，阴影偏青 |
| 黄昏（河堤/骑车） | 深橙天空 + 长影，人脸半剪影 |
| 雨（伞/屋檐） | 冷青灰 + 暖池局部（店里透出的光） |
| 夜（巷口晚灯） | 大面积暗 + 钠灯单点暖橙，不做霓虹 |

## 七、出图自检（每张必过）

1. **风格**：是否赛璐璐平涂两阶阴影 + 细墨线（不是 3D、不是厚涂、不是现代萌系）。
2. **年代**：物件是否为 2001 台湾（铁窗、瓷砖墙、违章加盖、褪色招牌、老单车），有无现代物件穿帮（手机、LED、现代汽车、玻璃幕墙）。
3. **人物**：年龄读感 15-17、校服朴素、无性感化；同一角色跨镜发型/服装/脸型一致。
4. **构图**：留白够、主体不贴边、双人镜两人都在框内且不叠影。
5. **干净**：无文字/水印/签名/多余手指。

## 八、产物与台账

| 件 | 路径 |
|---|---|
| 风格探针（v1/v2） | `media/mv-album-001-jay/jd-anime/kf-probe{,2}/` |
| 30 镜分镜（A 帧） | `media/mv-album-001-jay/jd-anime/kf30/` |
| Prompt 正身（机读） | `cph4/fleet/mv-album-001-jay/JD-ANIME-KF30.json` |
| 本件（正典） | `cph4/fleet/mv-album-001-jay/JD-ANIME-STYLE-v1.md` |

## 九、待办（本线自驱）

1. 30 镜 A 帧过自检 → 出 5×6 分镜板给 CEO 过目（**先看节奏再看动静**）。
2. A 帧定稿后补 B 帧（终态句 = `One beat later: <终态>`，与龙卷风缺口同一套规则），再谈 i2v。
3. i2v 风险：本机 i2v 只有 `MiniMax-H3`（写实向），直接拿动画帧去 i2v 极可能被"照片化"。**先做 2 镜 480P 试验**（`禁假动` 与 `低清先验` 两条都适用），确认动画质感能不能保住，再决定整片走 i2v 还是走「静帧 + 剪辑」的动画书（animatic）路线。
