# V11-GRADE — v11 调色与字法实参（来自调色席 REVIEW-风格调色-v10.md）


> ⛔ **已作废·仅历史证据**：调色实参未生效（p1 10/11 点不落带）；禁当现行调色规格。现行=PREFLIGHT-调色-v1.md。
> 本件保留仅为复盘引用链，禁当现行正典/执行依据。

> 来源：风格气质与调色独立评审席 `REVIEW-风格调色-v10.md` §4（可直接替换 v10 常量，数值为复算起点）。
> 纪律：每档改完用同一 10 时间点复算 p1/p99/clip/σ 回贴，未达标不升级定稿。

## 一、夜线 5279（火光/石室/书房，含 82–110s、188–220s）

```python
GRADE_5279_REV = ("eq=contrast=1.02:saturation=1.04,"
  "curves=all='0/0.072 0.25/0.28 0.5/0.52 0.78/0.79 1/0.96',"
  "colorbalance=rm=0.10:gm=0.02:bm=-0.13:rh=0.02:bh=-0.02:pl=1")
BLOOM_5279_REV = ("split[bs][bb];[bb]curves=all='0/0 0.62/0 0.88/0.55 1/1',"
  "gblur=sigma=16:steps=2,colorbalance=rm=0.32:gm=0.05:bm=-0.28[bg];"
  "[bs][bg]blend=all_mode=screen:all_opacity=0.07:shortest=1")
GRAIN_REV = ("[graded][gmb]blend=all_mode=softlight:all_opacity=0.32[grained]")  # 配中通带限 mask
VIG_5279_REV = "vignette=angle=0.24:dither=1"
```

## 二、日线 5246（现代展柜/书房亮场，含 27–47s、48s）

```python
GRADE_5246_REV = ("eq=contrast=1.01:saturation=1.00,"
  "curves=all='0/0.066 0.25/0.27 0.5/0.52 0.78/0.79 1/0.965',"
  "colorbalance=rm=-0.06:gm=0.00:bm=0.10:rh=-0.02:bh=0.03:pl=1")
BLOOM_5246_REV = "... gblur=sigma=10:steps=2 ... screen:all_opacity=0.04:shortest=1"
VIG_5246_REV = "vignette=angle=0.20:dither=1"
SKIN_PROTECT_5246 = "colorbalance=rm=-0.03:gm=0:bm=0.05:rh=0.01:bh=0.01:pl=1"
```

## 三、分段挂档表

| 时间段 | 档 | 特殊处理 |
|---|---|---|
| 0–15.5s 书房 | 5279 夜（字卡段画面不重调） | 单光源复核 |
| 15.5–26s 新烧她入画镜 | 5246 日 | SKIN_PROTECT |
| 27–47s 碑文/橱窗/抚泥板 | **5246 日（整段）** | t=39 SKIN_PROTECT，目标 warmth ≤+20 |
| 48s 强光文献 | 5246 日 | 黑点 `0/0.050` |
| 50–110s 古代火光 | 5279 夜 | t=108 单独 `rm=0.07:bm=-0.08`，颊部 R−B 回 +60~85 |
| 132s、188–220s | 5279 夜 + GRAIN_REV | clip→0，角部不过压 |
| 220–234s 收束 | 5279 夜 | — |

## 四、字法修订（P1-4）

- Title：`Outline=2, Shadow=2, blur≤0.6, Spacing=8, size=92`，竖排歌名用 `\N`
- 补 15s 第二字卡
- 歌词：`42→38px`，`fad(220,260)`，MarginV `66→90`
- **导演栏留空，禁写港台 MV 导演**（原版归属仅 C+C 推测）

## 五、复评门槛

1–5（黑位/颗粒/clip/冷档/肤色）改完先复算 10 点对照表；6–8（字法/转场/单源）导演席双签后呈。任一项未过维持 REVISE。
