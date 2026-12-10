# EXPERT-风格气质参数 — 80/90 港台 MV 风格气质标定（v10 可执行件）

> 席：80/90 港台 MV 风格气质参数席 · 落盘 2026-12-05 · 机器 bm-c
> 性质：**只写研究交付件，不改产线代码**。文中所有实参是给 v10 装配器/ComfyUI 的输入建议，不触碰 v6/v9 脚本。
> 上位令：CEO 2026-12-17「80/90 港台 MV 导演体系和风格气质」+ 创作三律（高级/去烂俗/去 AI 感）+ 2026-10 多次申斥（AI 油腻味/太韩化/不够唯美/灯太多抢主角）。
> 现状锚（用户本轮实测，权威）：v1-master YAVG 61.5 / 暗部 0%；v6 YAVG 49.2 / 暗部 34%；**v9 YAVG 57.3 / 暗部 15.7%**。`V9-PANEL-R1.md` 另记 62.7/8%（取样口径不同：前 30s vs 全片），本件以用户本轮数为准，不合并两个口径。

---

## 0. 底稿核对与口径声明

| 指定底稿 | 实况 |
|---|---|
| `R-20261008-mv-era-taiwan00s-01.md` | 已读。用其 §一色彩场/字卡制度、§二意境七律 |
| `R-20261019-mv-directors-full-01.md` §三 | 已读。五维判据正确值（质感行=5279 夜/5246 日·halation σ10–18·颗粒 20–40·黑场 4.5%·24fps 原生）为本件母尺 |
| `ERA-MV-GRAMMAR-v1.md` | **仓内未找到**（全仓 `Get-ChildItem -Recurse -Filter ERA-MV-GRAMMAR*` 零命中）。替代来源：`R-20261016-mv-edit-grammar-01`（9 点 XF 表）、`R-20261017-mv-fx-transitions-01`（17 FX 伴切点）、`R-20261008-mv-craft-deep-01` §三（halation/颗粒实测链）、`STONE/V9-GRAMMAR.md`。**不冒称该文件存在** |
| `40-GATES.md` / `kf-gate-thresholds.stone.json` | 已读。luma 0.10–0.58、contrast≥0.07、hot/blobs 分线、古今 warmth 线全部继承，不改 |
| `light_audit.py` / `aesthetic_panel.py` / `kf_gate.py` / `face_audit.py` | 已读。机械闸全部复用其量法，不新造口径 |

**三条纪律**：①阈值必须给出算式和取数窗口；②无本机标注样本者标「需标定」，不把经验当实测；③给实参（数字/ffmpeg 串/提示词字面），不给形容词。

**统一量测口径**（全件通用，复算脚本见 §7.1）：192×108 取样、t=0.4s 起每 0.5s 一帧、RGB→luma `0.299R+0.587G+0.114B`、YAVG 为 0–255 code、暗部= luma<40 的帧占比、色温代理 `warmth=(R̄−B̄)`（0–255 code，**不是** light_audit 的 0–1 归一化值；换算 `warmth_code ≈ warmth_norm×255`）。

---

## 1. 胶片指纹：5279 夜 / 5246 日 → v10 实参

### 1.1 目标数值带（全部可复算）

| 指纹项 | 5279 夜（火光/石室/书房） | 5246 日（展柜/现代线） | 量法 |
|---|---|---|---|
| 胶片底 | Kodak Vision2 500T 5279（钨丝平衡 3200K，±200K） | Kodak Vision2 250D 5246（日光 5500K） | 提示词字面 + 分段 chain |
| 颗粒 σ（中调 code 64–192） | **2.2–3.0**（取 2.6） | **1.5–2.2**（取 1.8） | `hp=L−GaussianBlur(L,σ=1.0)`，`σ=std(hp[mid])×255` |
| 颗粒 σ（黑位 code<32） | <1.0 | <0.8 | 同上，mask 换黑位 |
| 颗粒 σ（高光 code>224） | <1.5 | <1.2 | 同上 |
| halation 高光闸 | 0.62（code 158，实测 164 才出第一段 +7 code） | 0.66（code 168，展柜射灯更硬） | `curves=all` 输入断点 |
| halation gblur σ @1344×768 | **16**（域 14–18） | **10**（域 10–12） | 高倍率按 `σ_px=σ₇₆₈×W/1344`（2160p→×1.607） |
| 黑位 lift | `0/0.048` → **p1≈12 code (4.7%)** | `0/0.042` → **p1≈11 code (4.3%)** | 全局 p1 分位数；禁 `eq=brightness` 抬黑 |
| 高光滚降 | `1/0.97` → p99≈247，clip(code≥250)=0 | `1/0.975` → p99≈249，clip=0 | p99 分位数 |
| 肤色颊部 R−B | **+60~+85 code**（火光反射），R>G>B | **+40~+65 code**（冷柜灯下仍为正） | insightface bbox 内中央 40%×[25%,55%] 高度 |
| 三带非肤色 R−B | shadow +24~+32 / mid +110~+130 / high +20~+35 | 同左，但 high 上限 +28 | 分带 mask：shadow<64 / mid 64–192 / high>192 |
| 饱和度上限 | `eq=saturation ≤ 1.08`，**SATAVG ≤ 18**（0–255） | `≤1.04`，SATAVG ≤ 15 | ffmpeg `signalstats` SATAVG；v18=14.0、v9=1.12 是上沿 |
| 暗角角部跌落 | −12~−20%（v10 试 `angle=0.26`） | −12~−16%（`angle=0.22`） | 四角 32×32 均值 vs 中心 32×32 均值 |
| 帧率/时序 | 24fps 原生；慢放须 `minterpolate` 48fps，禁 120fps | 同左 | — |

> 反直觉注记：`vignette=0.10`（v9 现值）实测约 −5%，**低于 era 带 −12~−20%**，是「博物馆平光」成因之一。v10 把暗角加回 0.22–0.26，同时靠黑位 lift 保暗部帧 ≤15%，二者不矛盾。

### 1.2 v10 装配器实参（沿用 v6 的 GRADE/BLOOM 写法，可直接替换常量）

```python
# 夜：5279。W,H,FPS = 1344,768,24
GRADE_5279 = ("eq=contrast=1.02:saturation=1.08,"
              "curves=all='0/0.048 0.25/0.27 0.5/0.52 0.78/0.79 1/0.97',"
              "colorbalance=rm=0.14:gm=0.02:bm=-0.16:rh=0.03:bh=-0.03:pl=1")
BLOOM_5279 = ("split[bs][bb];[bb]curves=all='0/0 0.62/0 0.88/0.55 1/1',"
              "gblur=sigma=16:steps=2,colorbalance=rm=0.32:gm=0.05:bm=-0.28[bg];"
              "[bs][bg]blend=all_mode=screen:all_opacity=0.10:shortest=1")
GRAIN_SOFTLIGHT = ("[1:v]format=gbrp,noise=alls=60:allf=t+u[grain];"
                   "[graded][grain]blend=all_mode=softlight:all_opacity=0.45[grained]")
VIG_5279 = "vignette=angle=0.26:dither=1"

# 日：5246
GRADE_5246 = ("eq=contrast=1.01:saturation=1.04,"
              "curves=all='0/0.042 0.25/0.27 0.5/0.52 0.78/0.79 1/0.975',"
              "colorbalance=rm=0.06:gm=0.01:bm=-0.05:rh=0.02:bh=-0.02:pl=1")
BLOOM_5246 = ("split[bs][bb];[bb]curves=all='0/0 0.66/0 0.90/0.50 1/1',"
              "gblur=sigma=10:steps=2,colorbalance=rm=0.24:gm=0.03:bm=-0.20[bg];"
              "[bs][bg]blend=all_mode=screen:all_opacity=0.06:shortest=1")
VIG_5246 = "vignette=angle=0.22:dither=1"
```

完整滤镜序（**铁序不可换**：归一 → 分带/曲线 → halation → 颗粒 → 暗角 → 字幕；颗粒后禁锐化）：

```
[0:v]scale=1344:768,format=gbrp,<GRADE_5279>[base];
[base]split[bs][bb];
[bb]curves=all='0/0 0.62/0 0.88/0.55 1/1',gblur=sigma=16:steps=2,
    colorbalance=rm=0.32:gm=0.05:bm=-0.28[bg];
[bs][bg]blend=all_mode=screen:all_opacity=0.10:shortest=1[graded];
[1:v]format=gbrp,noise=alls=60:allf=t+u[grain];
[graded][grain]blend=all_mode=softlight:all_opacity=0.45[grained];
[grained]vignette=angle=0.26:dither=1,tpad=stop_mode=clone:stop_duration=0.9,
    ass=stone-subs-v10.ass,format=yuv420p[v]
```

`[1:v]` = `-f lavfi -i color=c=gray:s=1344x768:r=24`。**不要**用 `noise=alls=30` 直加在 curves 之后（实测全带 σ5.7=数字噪声）；直加只许放 curves 之前。闪白/过曝帧（D08）用 `enable='between(t,a,b)'` 排除 halation。

### 1.3 ComfyUI 实参（Krea2 / Qwen-Image + MiniMax-H3 i2v）

**禁否定句纪律**（40-GATES ③）：以下提示词字面零 `no/not/never/without/avoid/don't`。

```
# KF / 资产板 · 夜（5279）
35mm Kodak Vision2 500T 5279 tungsten negative, 2001 Taiwanese music video still,
one practical oil lamp in frame at screen left 45 degrees, 2200K warm key,
four-to-one lighting ratio, forty-centimetre paper shade two metres from her face,
exposed for her face with the stone wall three stops under,
warm red-orange halation around the lamp only, fine midtone film grain, 24fps

# KF / 资产板 · 现代（5246）
35mm Kodak Vision2 250D 5246 daylight negative, 2001 Taiwanese music video still,
one museum case light from above camera right, 5400K, four-to-one lighting ratio,
exposed for her face with the cold hall two stops under,
restrained halation on the case highlight only, fine film grain, 24fps

# MiniMax-H3 i2v 运动句（两线通用，逐镜复用同一光块）
steady locked framing, extremely slow dolly-in, one visible breath in her eyelids,
the flame bends once, her face remains inside the same single pool of light, 24fps
```

`light_audit.py` 侧每槽量测：`hot=lum>0.82`、`hot_blobs` 4 邻域连通数、`key_lr=left−right`、`warmth=(R−B)`（0–1）。v10 夜线 `warmth ≥ 0.00`（古代线原闸）、现代线沿用 40-GATES `warmth ≤ 0.08`；**该 0.08 的量纲（0–1 归一 vs 0–255 code）存在两读，先用已签板回归确认，见 §7.3 待标定**——本件不擅自把它换算成 code。

---

## 2. 布光：五槽规格 + 五个灯位预设

### 2.1 五槽字段定义（缺一退稿，承 `mv-lighting` SKILL）

| 槽 | 字段名 | 必填内容 | 反例（不计分） |
|---|---|---|---|
| SOURCE | `src` | 唯一主光名词，practical 或天体；第二光只许反射/小面积 practical（<10% 画面） | `cinematic lighting`、`softbox`、`studio lighting` |
| DIRECTION | `dir` | **相机相对方位** + 角度数，如 `45 degrees screen right` | `dramatic angle` |
| QUALITY | `qual` | 灯具尺寸 + 距离 + 边缘硬度，如 `40cm paper shade, 2m, soft falloff` | `soft light` |
| RATIO | `ratio` | 光比数字：室内单源 4:1 / 夜外 8:1–16:1 / 剪影 ≥32:1 / 日 2:1 | `moody`、`chiaroscuro` |
| KELVIN | `kelvin` | 色温数字：火光 1900–2200K / 柜灯 5200–5600K / 钨丝 2800–3200K | `warm`、`cool` |

附：测光点必须写死（`exposed for her face, the wall three stops under`）；halation 必须与入画光源或压边 15% 同句。

### 2.2 五灯位预设（每槽给灯位与量测判据）

坐标 `(x,y)` 为画面归一化；量测全部用 `light_audit.py` 的 192×108 / t=0.4s 口径。`YMAX` = luma p99.9 ×255（保留 `clip=0`）；`hot_blobs` 按类型取 `40-GATES` 分线。

| 槽 | 用途 / 故事线 | SOURCE | DIRECTION | QUALITY / RATIO / KELVIN | 灯位 (x,y) | 量测判据 |
|---|---|---|---|---|---|---|
| **L1** | 港台 MV 导演式火塘主光 · 古代 | 画内火把/油灯（practical） | screen left 45°，略高于眼 | 40cm 火焰面积，2m；4:1；**2000–2200K** | (0.25, 0.35) | `hot_blobs ≤12`(face)/`≤24`(light)；`YMAX ≤210`；`warmth_norm ≥0.00`；`key_lr ≥+0.06`；`contrast ≥0.07` |
| **L2** | 火光反射打脸（无直射） · 古代 | 火塘反射（第二光源=反射） | screen left 30°，低于眼 | 墙面反射，>2m；8:1；**1900–2100K** | (0.18, 0.52) | 脸 ROI `catchlight ≤1`；`R−B +60~+85 code`；`warmth_norm ≥0.00`；`hot_blobs ≤12`；`YMAX ≤210` |
| **L3** | 现代柜灯主光 · 现代 | 画内射灯/柜灯（practical） | screen right 60°，高于头顶 | 15cm 窄束，1.5m；4:1；**5200–5600K** | (0.68, 0.18) | `warmth_norm ≤0.08`（现代线闸）；`hot_blobs ≤24`(light)/`≤40`(place)；`YMAX ≤210`；`key_tb ≥+0.05`；青绿像素 <5% |
| **L4** | 冷青环境（玻璃/地面反射，不加灯） · 现代 | 柜灯在抛光地面的反射 | 由 L3 反射决定，screen right | 反射面 1.5m；8:1；**5200–5400K** | (0.78, 0.72) | 冷青色相 H 170–200°/S 0.10–0.30 像素占 **8–18%**；`warmth_norm ≤0.08`；`hot_blobs ≤40`(place) |
| **L5** | 女神显影逆光（唯一爆发） · 桥段 | 将熄的火把（practical） | 正后 180°，压人物边缘 15% | 火苗 20cm，1.2m；**≥32:1**；**1900–2000K** | (0.50, 0.30) | halation 只在此槽 + L1 出现；`hot_blobs ≤12`(face)；`YMAX ≤210`；`clip=0`；暗部帧 <10% |

**同场连续镜 catchlight 位置一致率 = 100%**（`mv-lighting` 验收 3）；同场 L1/L2 光向不得左右互换（300ms 内左右跳=越轴，对应 v9 A5 208–210 删镜）。

**一镜一主光硬闸**：光源名词计数 ≤2，其中 ≥1 为 practical/天体；对称 key+fill 直接判负。这是 CEO「灯太多抢主角」的机械化。

---

## 3. 去 AI 感机械闸（五项）

| # | 病灶 | 代理指标（可 Python/ffmpeg 算） | 阈值 | 判定 |
|---|---|---|---|---|
| 1 | 皮肤蜡感（高频能量缺失） | 脸 ROI（insightface bbox 内缩 15%）的 Laplacian 能量 `E=(1/N)Σ(4I−I_up−I_down−I_left−I_right)²`，在 1344×768 KF 上算，归一到 0–1 | `E ≥ 0.0018` 且 `E ≤ 0.0120`（低于=蜡像磨皮，高于=数字噪点）；颊部 σ 同时落 §1.1 颗粒带 | 半自动（需 bbox）；阈值**需标定**（本机无「蜡感人标集」，先用已签 KF 板回归） |
| 2 | 对称度过完美 | 中心 60% 宽 ROI 的镜像误差 `S = 1 − mean(|I(x,y)−I(W−1−x,y)|)/mean(I)`，192×108 取数 | 人物镜 `S ≤ 0.90`；`text/place` 静物镜免检（黄中平对称定格是合法风格） | 可全自动；**需标定**（对称构图本来就是本片语法，需按镜型分尺） |
| 3 | 发丝碎片 / 边缘抖动 | 上部 1/3 ROI 逐帧极差 `F=|I_t−I_{t+1}|`；`frag = mean(F>40/255)`（192×108，24fps） | `frag ≤ 0.005`（0.5% 像素）且 `freezedetect(n=0.001:d=0.3)=0` | 半自动；阈值**需标定**（真实火焰/沙尘也会触发，需按 L1/L5 分线） |
| 4 | 眼神焦点（catchlight / 凝视） | 眼 ROI = bbox 内 x∈[25%,75%]、y∈[25%,45%]；V>0.90 的 4 邻域亮斑数（面积 4–80px @1344×768） | `catchlight 数 = 1`；连续镜位置偏差 ≤6px；凝视方向由 eye landmark 判定 | **只能人眼判**方向一致性；亮度斑数可半自动，阈值**需标定** |
| 5 | 塑料高光 | 脸 ROI 内 `V>0.90 且 (R−B)<10 code` 的中性亮斑面积 / 脸 ROI 面积 | `≤0.005`（0.5%）；越界说明高光变塑料白片而非暖渗透 | 可全自动；阈值**需标定**（与 L3 冷柜灯的合法中性高光冲突，须分古今线） |

**执行纪律**：① 1–3、5 先只做「记录不拦」，跑满 20 张已签资产板 + 6 张标定片后再把阈值转硬闸（承 40-GATES 正控教训：「自家已签板被判负 = 尺错，不是板错」）；② 4 的方向项永远人眼，禁止伪自动化；③ 任一指标都不得单独否决导演席 PASS，只做证据。

---

## 4. 字法：2000 台湾 MV 规格 → ASS 修正

### 4.1 年代规格（帧级 A 源：R-20261008 §一「字卡制度」）

| 项 | 2000 台湾 MV 正确值 | 当前 v6/v9 ASS | v10 处方 |
|---|---|---|---|
| 字体 | 片名=宋体/明体类衬线；职员=黑体类无衬线；字幕=无衬线白字带描边 | `Noto Serif SC` / `Noto Sans SC`（**本机已验证字体族存在**：NotoSerifSC-VF.ttf / NotoSansSC-VF.ttf） | 保留字体族，改字号/描边 |
| 字形 | **繁体**：「詞 词作者　曲 周杰倫」、片名「愛在西元前」 | 简体「词 词作者　曲 原创男声」「石刻之约」 | 全部转繁体（年代硬伤） |
| 排布 | 首帧**职员字卡**横排 + 竖排片名字卡；0s/15s 双次烧录 | 片名横排 `pos(672,318)`，0.9–5.6s 仅一次；无 15s 二次 | 片名 `\N` 竖排；补 0.0s 与 15.0s 双卡 |
| 字号 | 片名 90–100px（≈7% 画高）；职员 24–28px；歌词 36–40px（≈5%） | 96 / 26 / 40 | 92 / 24 / 38 |
| 字距 | 片名 0.08–0.12em；职员 0.25em + 全角空格；歌词 0.06–0.08em | Title `Spacing=26`（0.28em 偏散）；Lyric `Spacing=1.6` 且 `\fsp1.6` 双重设 | 片名 8px、职员 6px、歌词 3px（单一来源） |
| 行距 | 竖排行距≈1.0×字号；歌词两行时 1.25–1.35×字号 | 未定义 | 竖排 `\N` 逐字；歌词单行优先，双行用 `\N` + 49px 行距 |
| 描边 | 歌词 **1.5–2px 描边 + 2px 软阴影**（深色 &H00101010） | `Outline=0, Shadow=2` → **无描边**，白字压亮背景会糊 | `Outline=2, Shadow=2` |
| 安全区 | x∈[84,1260]（6.25% 边距），y∈[48,720]；歌词基线 y≤708 | Tag `pos(1050,724)` **越过底部安全区 4px** | Tag 改 `pos(1240,700)`，右对齐 |
| 淡入淡出 | 片名 700/800ms；职员 500/700ms；歌词 220/260ms（词尾留白） | 歌词 `fad(170,190)` 偏急 | 按左列改 |
| 特效 | 轻模糊 ≤0.6px 可用；禁花字/emoji/圆角贴片 | `\blur0.6`（歌词）合规，保留 | 保留 ≤0.6 |

### 4.2 v10 ASS 修正块（可直接替换装配器 `head`/`events`）

```ass
[Script Info]
ScriptType: v4.00+
PlayResX: 1344
PlayResY: 768
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Noto Serif SC,92,&H00FFFFFF,&H00FFFFFF,&H00101010,&H00000000,0,0,0,0,100,100,8,0,1,2,0,5,84,84,0,1
Style: Credits,Noto Sans SC,24,&H00E8E2D6,&H00E8E2D6,&H00000000,&H00000000,0,0,0,0,100,100,6,0,1,1,0,5,84,84,0,1
Style: Lyric,Noto Sans SC,38,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,3,0,1,2,2,2,84,84,60,1
Style: Tag,Noto Sans SC,16,&H40FFFFFF,&H40FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,2,0,1,0,0,7,72,72,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:05.60,Title,,0,0,0,,{\pos(672,300)\fad(700,800)}愛\N在\N西\N元\N前
Dialogue: 0,0:00:00.20,0:00:05.60,Credits,,0,0,0,,{\pos(672,588)\fad(500,700)}詞 词作者　曲 周杰倫
Dialogue: 0,0:00:15.00,0:00:18.20,Credits,,0,0,0,,{\pos(672,600)\fad(500,700)}詞 词作者　曲 周杰倫　導演 鄺盛
Dialogue: 0,0:00:00.00,0:03:54.25,Tag,,0,0,0,,{\pos(1240,700)}AI 生成
```

歌词行仍沿用 v6 词级时间轴（不随切点改），事件头改为：
`Dialogue: 0,<st>,<en>,Lyric,,0,0,0,,{\fad(220,260)\fsp3\blur0.6}<繁体歌词>`

> 竖排用 `\N` 模拟（libass 无原生竖排），行距=字号×1.0=92px；5 字共 460px，中心 y=300 → 占 y≈70–530，安全区内。15s 双卡沿用「開不了口」0s/15s 帧级 A 制度；`導演 鄺盛` 只写 15s 卡（本人归属仍为 C+C 推测，**不在此处冒升为已确认**）。

---

## 5. 转场链：港台 MV 导演式 9 点 xfade 落点表（XFS 草案）

### 5.1 正典 9 点来源

`R-20261016-mv-edit-grammar-01` §四：XF 表从 2 点扩至 9 点 = T 桥×2 / 47.50 / 102.88 / 110.52 / 187.26 / 219.84 = `fade`（7 点）+ 80.18 / 131.72 = `hblur`（2 点）；软转场 ≤9 处、fade ≤1.4s、其余拍点硬切。`R-20261017` 给 17 个 FX 伴切位点，本表只取 9 个软边界，FX 层另挂。

### 5.2 落点表（时间锚 = 成片秒；`mode=center` → `offset=t_anchor−D/2`）

| # | 锚 | 过渡窗 | 算法 | D | 为什么讲这个故事 |
|---|---|---|---|---:|---|
| XF1 | 38.42 | 38.22–38.62 | `fade` | 0.40 | T 桥入：金字楔痕带扫入，刻的动作从书房承到碑 |
| XF2 | 40.02 | 39.82–40.22 | `fade` | 0.40 | T 桥出：镜像扫回，桥双翼视为**一个语义位点** |
| XF3 | 47.50 | 47.00–48.00 | `fade` | 1.00 | 首渡巴比伦：现代→古代，J-cut 中点落拍 |
| XF4 | 80.18 | 79.88–80.48 | `hblur` | 0.60 | 风沙糊面：誓言入土，物质化过渡（禁模板 wipe） |
| XF5 | 102.88 | 102.58–103.18 | `fade` | 0.60 | 「那已风化千年的誓言」——快叠化=时间本身 |
| XF6 | 110.52 | 109.82–111.22 | `fade` | 1.40 | 千年主渡（全片最长）：盛期→风化后，J-cut 中点落拍 |
| XF7 | 131.72 | 131.47–131.97 | `hblur` | 0.50 | 地下金线→展柜出土光，尘光接尘光 |
| XF8 | 187.26 | 186.81–187.71 | `fade` | 0.90 | 余烬→「一切又重演」回环锚（与 0:02 同构图） |
| XF9 | 219.84 | 219.24–220.44 | `fade` | 1.20 | 人退场·世界独存：收束语，字比人活得久 |

### 5.3 XFS 表草案（v10 装配器输入）

```python
XFS = [
 dict(id="XF1", t=38.42, tr="fade",  d=0.40, mode="center", zone="ancient", fx="wedge_band_LR"),
 dict(id="XF2", t=40.02, tr="fade",  d=0.40, mode="center", zone="ancient", fx="wedge_band_RL"),
 dict(id="XF3", t=47.50, tr="fade",  d=1.00, mode="center", zone="cross",   fx="warm_leak", jcut=True),
 dict(id="XF4", t=80.18, tr="hblur", d=0.60, mode="center", zone="ancient", fx="smoke"),
 dict(id="XF5", t=102.88,tr="fade",  d=0.60, mode="center", zone="ancient", fx="gold_dust"),
 dict(id="XF6", t=110.52,tr="fade",  d=1.40, mode="center", zone="cross",   fx="smoke+warm_leak", jcut=True),
 dict(id="XF7", t=131.72,tr="hblur", d=0.50, mode="center", zone="cross",   fx="gold_dust"),
 dict(id="XF8", t=187.26,tr="fade",  d=0.90, mode="center", zone="ancient", fx="freeze_ghost"),
 dict(id="XF9", t=219.84,tr="fade",  d=1.20, mode="center", zone="modern",  fx="smoke"),
]
# 参数：offset = t - d/2；链式 offset_k = offset_{k-1} + len_{k-1} - d_k
# 输入须同分辨率/同帧率/同 timebase/CFR；前置 scale,fps,format=yuv420p,settb=AVTB
# 禁用族：fadewhite / fadeblack / circleopen / wipe* / zoomin / squeeze*（片尾 fade out 0.6s 白名单例外）
```

**时长守恒**：ΣD = 0.40+0.40+1.00+0.60+0.60+1.40+0.50+0.90+1.20 = **7.00s**。每处前后各延 `D/2`，Σ延长 = 7.00s，成片总长仍 234.25s；若只插值不延长，成片短 **7.00s → 227.25s，交付闸必败**。

**密度核算**：9/63 软边界 = 14.3%；全片平均间隔 234.25/9 ≈ 26s，符合 R-20261016 §二。T 桥双翼（38.42/40.02 间距 1.6s）按一位点处理；**已知例外**：XF5→XF6 间距 7.64s < 8s/20s 律，属「风化→主渡」同一语义连渡（同 T 桥判例），若装配器强制 ≥20s，需导演席裁定把 XF5 改硬切——标**需标定**。

---

## 6. 反模式：v9 为什么像「红酒广告 / 博物馆宣传片」

| 症状 | 数值成因（可复算） | 修法（v10 实参） | 验收 |
|---|---|---|---|
| 暖橙统一但无冷青对位 | v9 `GRADE` 全局 `colorbalance=rm=0.02:bm=0.0` + `saturation=1.12`，古今同档；`V9-PANEL-R1` 调色席 6/10、摄影席 6/10 点名「缺古代黑金/现代冷青双调」 | 按 `zone` 分档：`GRADE_5279`（暖）/ `GRADE_5246`（冷），现代段 `warmth_norm ≤0.08`、目标 −0.02~+0.04；冷青像素 H170–200°/S0.10–0.30 占 8–18%；古今色温差 ≥2300K 不变 | 抽 12 帧（古今各 6） warmth 双峰分离；现代线不得出现全片暖罩 |
| 文物占比过高 | 碑/字/展柜镜占主镜库多数（59 镜主叙事中人物镜不足），`V9-PANEL-R1`「现代爱情线起伏弱」；无人物=无情感主体 | 每 30s 至少 1 个人物呼吸镜；人物镜 `face_bbox 面积/画幅 ≥2%` 的镜头数占比 ≥25%；静态文物镜连排 ≤3 镜 | 用 `face_audit.py` bbox 面积 + 镜表统计；**阈值需标定**（本机未跑全片 bbox 统计） |
| 无人物呼吸 | 人物镜硬切 2.46–4.4s，镜内仅 zoompan drift；表演席 5/10「凝视偏僵」；CEO「太韩化/不够唯美」=缺微表情 | i2v 运动句逐镜复用 §1.3（one visible breath in her eyelids）；人物镜内运动量 `frame_diff@4fps ∈[0.8,3.0]`，静止人物镜连续 ≤2 个 | `aesthetic_panel.py` 的 `d` 统计 + 人眼复评表演席 ≥6.5 |
| 「博物馆平光」 | v9 `vignette=0.10` ≈ −5%，低于 era 带 −12~−20%；YAVG 57.3 但对比不足 | `vignette=0.26`（夜）/ `0.22`（日）+ 黑位 lift 0.048/0.042；暗角角部 −12~−20%，暗部帧仍 ≤15% | 四角 32×32 vs 中心 32×32 亮度跌落 |
| 「红酒广告」高光 | BLOOM 全图 `gblur=sigma=11` 无高光闸（v6/v9 的 `[bb]gblur` 直接 screen 0.04/0.13），等于整片柔光；`hot_blobs` 灯镜 12–21 团 | 换 §1.2 `BLOOM_5279`：先 `curves` 闸 0.62 再 gblur σ16，screen opacity 0.10；入画光源 ≤2、halation 必有源 | 灯镜 `hot_blobs ≤24`、脸镜 `≤12`、`YMAX ≤210`、`clip=0` |
| 女主偏橙 | 全局 rm=0.02 + sat 1.12；`V9-PANEL-R1` A4 已要求去橙 | 夜线颊部 `R−B +60~+85`、现代线 `+40~+65`；肤色镜走 `rm=0.14/bm=-0.16` 保护档（减半），禁全片 rm=0.28 | 颊部采样 + 跨镜 ΔE2000<2 |

**一句话病根**：v9 把「亮起来了」当成「像 2000 台湾 MV 了」；era 味不在 YAVG，而在**双调分离 + 单源光 + 描边繁体字 + 9 点克制转场 + 人物呼吸**。

---

## 7. 复算总表 / 待办

### 7.1 通用复算片段（只读，不写产线）

```python
# python core_stats.py <mp4>  —— 输出 YAVG/dark%/YMAX/SATAVG/warmth_code
import subprocess, sys, numpy as np
p = sys.argv[-1]; W, H = 192, 108
r = subprocess.run(["ffmpeg","-v","error","-ss","0.4","-i",p,
                    "-vf",f"scale={W}:{H},fps=2","-f","rawvideo","-pix_fmt","rgb24","-"],
                   capture_output=True)
n = len(r.stdout)//(W*H*3)
a = np.frombuffer(r.stdout[:n*W*H*3], np.uint8).reshape(n,H,W,3).astype(np.float32)/255.0
L = a[...,0]*0.299 + a[...,1]*0.587 + a[...,2]*0.114
print("YAVG=%.1f dark%%=%.1f YMAX=%.1f clip%%=%.2f SATAVG=%.1f warmth_code=%+.1f" % (
    L.mean()*255, (L<40/255).mean()*100, np.percentile(L,99.9)*255,
    (L>=250/255).mean()*100, (a.max(2)-a.min(2)).mean()*255,
    (a[...,0]-a[...,2]).mean()*255))
```
其余量法：颗粒 σ / 对称度 / 碎片率 / 塑料高光见 §3 表内算式；`hot_blobs`/`key_lr`/`key_tb` 直接跑 `python subsidiaries/cph4/tools/selfsubsidiaries/media/light_audit.py`；人脸 bbox 用 `face_audit.py`（insightface antelopev2）。

### 7.2 交付闸建议（v10 装配后逐条判）

| 指标 | 闸 | 依据 |
|---|---|---|
| YAVG / 暗部帧 | 55–62 / ≤15% | 用户 v9 实测 + `DIAGNOSIS-20261205` |
| luma / contrast | 0.10–0.58 / ≥0.07 | 40-GATES |
| 黑位 p1 / 高光 p99 / clip | 10–14 / 247–251 / 0 | SEAT-colorist |
| 肤色颊部 R−B | 夜 +60~+85 / 日 +40~+65 | SEAT-colorist + A4 |
| 颗粒 σ 中调 / 黑位 | 2.2–3.0 / <1.0（夜）；1.5–2.2 / <0.8（日） | SEAT-colorist |
| 暗角角部跌落 | −12~−20% | SEAT-colorist（0.10 太弱） |
| hot_blobs / YMAX | face ≤12 / light ≤24 / place,macro ≤40；YMAX ≤210 | 40-GATES + A2 |
| 古今 warmth | 古 ≥0.00 / 今 ≤0.08（归一）；色温差 ≥2300K | kf-gate-thresholds + 10-FILM |
| 软转场 | 9 处、fade ≤1.4s、ΣD=7.00s、总长 234.25±0.1s | R-20261016 + 40-GATES |
| 字幕 | 繁体 / 竖排 / 0s+15s 双卡 / Outline=2 / 安全区 / fad 220/260 | R-20261008 §一 |
| 复读 / 冻结 | 0 / 0（片尾 2s 定格白名单） | 40-GATES |

### 7.3 标「需标定」的五项（不许当硬闸用）

1. **40-GATES 现代线 `warmth ≤0.08` 的量纲**：`kf-gate-thresholds.stone.json` 实测现代板 −0.106~+0.067（0–1 归一），而本件 §1.1 用 code（0–255）。两者差 255 倍，必须先用已签板跑一次确认量纲再写硬闸。
2. §3 蜡感/对称/发丝/塑料高光四项阈值：无蜡感人标集，先用已签 20 板 + 6 标定片回归（正控纪律）。
3. 眼神方向一致性：只能人眼判，不自动化。
4. XF5→XF6 间距 7.64s 的密度例外是否放行：需导演席裁定。
5. 人物占比 ≥25% / 呼吸镜 ≥1 每 30s：需先跑全片 face_audit bbox 统计确认可达。

---

> 交付边界：本件是**参数标定与证据**，不是产线改动。`ERA-MV-GRAMMAR-v1.md` 未找到已如实记录；所有「需标定」项在标定前不得升级为判负闸。
