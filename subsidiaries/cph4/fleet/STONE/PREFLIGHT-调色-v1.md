# PREFLIGHT-调色-v1 —《石刻之约》v12 调色前置定稿

> 性质：只读研究 + 定稿文档。未改产线代码、未改素材、未启动生成。
> 立：2026-12-06（Asia/Shanghai）· 席：调色定稿席。
> 依据：`PANEL-调色-v11.1.md` §0–§6（11 点原生帧 + 42 点密扫复算）、`V11-GRADE.md` §一~三、`SEAT-colorist-20261020.md` §一~五（A 级 ffmpeg 9.0.1 带位/暗角/颗粒标定）、`ERA-2000s-港台MV-20261206.md` §〇/§2.4（原版暖橙低调＋近黑）、`INTENT-词曲本意-爱在西元前-20261206.md` §一/§二（现代冷旁观／古代暖想象；沉降不爆发）、`10-FILM.md` §三（11 段时间锚）、`build_v11_final.py` L84–L106、`build_v12.py` L20–L60。
> 文体：参数级。只写数值、滤镜名、判据、命令；不写评价性形容词。

---

## 0. 前置结论（verdict 摘要）

| 项 | 判定 |
|---|---|
| 双档实参（本件 §1） | **定稿**：可作为 v12 调色阶段的锁定候选常量，可直接替换 `build_v12.py` 的 `GRADE` 常量 |
| 挂档规则（本件 §2） | **定稿**：逐镜表未落盘前不得装配 |
| 机械复算闸（本件 §3） | **定稿**：判据与命令固定 |
| 机械 PASS 状态 | **未成立**：v11.1 复算的 6 项硬指标全败，本件实参未在成片上复算过 |
| 是否还需标定 | **需要**。§4.2 列 6 项标定阻塞，其中 B1/B2/B3 为装配前阻塞 |

---

## 1. 双档实参定稿

### 1.1 铁序与替换口径

铁序固定，不得交换：

```
Stage-0 归一(colortemperature+normalize)
  → eq → curves(黑点 toe + 白点) → colorbalance(带位)
  → halation(split/gblur/colorbalance/screen, gate 0.62)
  → grain(gray 基底 noise + softlight + 带限 mask + maskedmerge)
  → vignette(angle=0.30) → 字幕
```

- 颗粒后禁锐化；禁 `noise` 直加置于 `curves` 之后；禁闪白帧挂 halation。
- 每个源段与新烧 clip 走**同一条链**、同一 `-filter_complex`。`build_v11_final.py` L106 的 `zone_grade(s+d/2.0)` 与 `build_v12.py` `build_base()` 中源段仅 `scale,fps,setsar` 的分支作废（见 §2.2）。
- 单次挂档：源片 v11/v10 已带旧链（PI 系暗角、curves 后直加 noise、halation screen 0.07/0.10）。新链必须从 Stage-0 重建一次，不得在旧链上叠加（叠加＝双重调色，v11.1 已出现该现象）。
- 白点夜 `1/0.96`＝244.8 code、日 `1/0.965`＝246.1 code，留 8–10 code 给 halation screen；clip 归零靠 screen opacity，不靠再压白点。

### 1.2 夜线 5279（火光/石室/古代想象）— 完整可替换链

```
[0:v]scale=1344:768:flags=lanczos,fps=24,setsar=1,
 eq=contrast=1.02:saturation=1.02,
 curves=all='0/0.045 0.02/0.045 0.25/0.28 0.5/0.52 0.78/0.79 1/0.96',
 colorbalance=rs=0.10:gs=0.00:bs=-0.08:rm=0.16:gm=0.02:bm=-0.20:rh=0.02:bh=-0.02:pl=1[graded];
[graded]split=2[bs][bb];
[bb]curves=all='0/0 0.62/0 0.88/0.55 1/1',
 gblur=sigma=16:steps=2,
 colorbalance=rm=0.32:gm=0.05:bm=-0.28[bg];
[bs][bg]blend=all_mode=screen:all_opacity=0.04:shortest=1[bloomed];
[bloomed]split=3[gb][gn][gm];
[gn]format=gray,geq=lum='128',noise=alls=60:allf=t+u,format=gbrp[noisy];
[gm]format=gray,curves=all='0/0 0.22/0 0.32/1 0.68/1 0.78/0 1/0',format=gbrp[bmask];
[gb][noisy]blend=all_mode=softlight:all_opacity=0.28,format=gbrp[sl];
[gb][sl][bmask]maskedmerge[grained];
[grained]vignette=angle=0.30:dither=1[out]
```

逐值理由（对齐 `PANEL-调色-v11.1.md` 的复算发现）：

| 参数 | 值 | 理由（复算事实 → 定值） |
|---|---|---|
| `eq=contrast` | 1.02 | v11.1 p1 5.51–7.12、p99 163.78–236.90，源动态范围窄；1.02 只扩 ±2%，不改色相家族（`V11-GRADE` 原值） |
| `eq=saturation` | 1.02（`V11-GRADE` 为 1.04） | t=108 颊部 R−B=84.2/100.1/119.1/124.3；sat 1.04→1.02 先把饱和增量降 2%，红脸剩余由 SKIN 档处理 |
| `curves` 黑点 | `0/0.045 0.02/0.045` | 单点 `0/0.045` 在源 p1≈4.75–5.04（x≈0.019）处按首段插值可得 y≈0.063→16 code，越过 10–14 上沿；加平 toe 至 x=0.02 后，x∈[0,0.02] 恒映射 0.045＝11.5 code。`SEAT` §二.2 实测 0/0.045→11 code；`PANEL` §5.1 同为 0/0.045 |
| `curves` 中段 | `0.25/0.28 0.5/0.52 0.78/0.79` | 保持 `PANEL` §5.1；v11.1 三带 mid 67.4–97.0 对 +110–130 不足，靠 `colorbalance` 带位补，不靠曲线整体抬 |
| `curves` 白点 | `1/0.96` | v11.1 clip254 0.0054–0.5072%（10/11 点非零），源 v1 为 0–0.007%；白点留 10 code 给 halation |
| `colorbalance` shadow | `rs=0.10 bs=-0.08` | v11.1 夜线 shadow R−B=10.5–17.1，目标 +24–32；`SEAT` 带位表 shadow 用 rs/bs（mid 档到不了 code<32） |
| `colorbalance` mid | `rm=0.16 gm=0.02 bm=-0.20` | v11.1 夜线 mid R−B=67.4–97.0；`SEAT` 带位表 mid 只覆盖 code 32–104（峰 64），code 128 灰 dR=0；用 rm/bm 而非 `eq=brightness` 推暖 |
| `colorbalance` high | `rh=0.02 bh=-0.02` | `SEAT` 实测 code 96 以上全归 highlights；v11.1 high R−B −3.2–65.1，需小量暖推且不得碰肤色（肤色走 SKIN 档） |
| halation gate | `0.62/0` | `SEAT` A 级：0.62→0.64（164/255）出第一档 7 code；`PANEL` §5.3 闸 0.62 不动 |
| halation blur | `gblur=sigma=16:steps=2` | `V11-GRADE` 原值；火光点光源晕圈半径标定值 |
| halation color | `rm=0.32 gm=0.05 bm=-0.28` | 晕圈暖橙；原版火光 1900–2200K 不校正（`ERA-2000s` §2.4） |
| halation opacity | `0.04`（`V11-GRADE` 0.07） | v11.1 clip 劣于无调色基线，主因 halation screen；0.07→0.04 直接减 screen 溢出，白点不动 |
| grain 基底 | `geq=lum=128` + `noise=alls=60:allf=t+u` | `SEAT` 链 A：gray 基底 noise 经 softlight 得中调 σ2.6/黑位 σ0.7；直加 noise 在 curves 后得全带 σ5.7（v11.1 高光 σ22–26 即该指纹） |
| grain mask | `0/0 0.22/0 0.32/1 0.68/1 0.78/0 1/0` | `PANEL` §5.2；v11.1 黑 σ1.10–5.77、高 σ2.80–25.93；带限 0.32–0.68 之外由 `maskedmerge` 回 base，σ 不再叠加 |
| grain opacity | `0.28`（`V11-GRADE` 0.32，`SEAT` 0.45） | 线性缩放：0.45→中调 σ2.6，0.28→中调 σ≈1.6、黑 σ≈0.45；落 σ1.5–3.0 / σ<1.0 |
| vignette | `angle=0.30:dither=1`（`V11-GRADE` 0.24） | `SEAT` A 级标定：0.30→−16.9%，落 −12~−20%；0.40→−27.3%、0.50→−39.8%、PI/5→−55.5%、PI/4.6→−63.9%（PI 系禁）。v11.1 −22.1~−97.5% 由旧链重档 + 源构图叠加 |

### 1.3 日线 5246（现代展厅/冷旁观）— 完整可替换链

```
[0:v]scale=1344:768:flags=lanczos,fps=24,setsar=1,
 eq=contrast=1.01:saturation=0.98,
 curves=all='0/0.048 0.025/0.048 0.25/0.27 0.5/0.52 0.78/0.79 1/0.965',
 colorbalance=rm=-0.10:gm=0.00:bm=0.14:rh=-0.02:bh=0.03:pl=1[graded];
[graded]split=2[ds][db];
[db]curves=all='0/0 0.62/0 0.88/0.55 1/1',
 gblur=sigma=10:steps=2,
 colorbalance=rm=0.24:gm=0.03:bm=-0.22[bg];
[ds][bg]blend=all_mode=screen:all_opacity=0.03:shortest=1[bloomed];
[bloomed]split=3[gb][gn][gm];
[gn]format=gray,geq=lum='128',noise=alls=60:allf=t+u,format=gbrp[noisy];
[gm]format=gray,curves=all='0/0 0.22/0 0.32/1 0.68/1 0.78/0 1/0',format=gbrp[bmask];
[gb][noisy]blend=all_mode=softlight:all_opacity=0.28,format=gbrp[sl];
[gb][sl][bmask]maskedmerge[grained];
[grained]vignette=angle=0.30:dither=1[out]
```

逐值理由（仅列与夜线不同项）：

| 参数 | 值 | 理由 |
|---|---|---|
| `eq=saturation` | 0.98（`V11-GRADE` 1.00） | `PANEL` §3.2：现代段 warmth 中位 +29.32、6/26 点 ≤+20；降饱和 2% 配合 bm 正推，目标 ≤+20 |
| `curves` 黑点 | `0/0.048 0.025/0.048` | 源 p1≈4.75（x≈0.019）落平 toe 内→12.2 code；`PANEL` §5.1 为 0/0.048 |
| `curves` 白点 | `1/0.965` | 日线 halation opacity 0.03，余量 8.9 code |
| `colorbalance` mid | `rm=-0.10 gm=0.00 bm=0.14` | v11.1 t=100 warmth +28.41（源 +44.43），单点降暖 16 code 未入带；`V11-GRADE` rm=-0.06/bm=0.10 → 本档各加 0.04，目标 subsidiaries/cph4/tools/asset_index.py 中位再降 6–10 code |
| `colorbalance` high | `rh=-0.02 bh=0.03` | 展厅柜灯冷白 5200–5600K（`10-FILM` §二）；现代冷旁观由 `INTENT` §二曲意「冷旁观／克制」定 |
| halation blur | `gblur=sigma=10:steps=2` | 展厅射灯晕圈半径小于火把 |
| halation color/opacity | `rm=0.24 gm=0.03 bm=-0.22`, `0.03`（`V11-GRADE` 0.04） | 暖量小于夜线；screen 溢出再降 25%，clip=0 |
| vignette | `angle=0.30` | 同夜线；旧档 0.20 未在标定表内 |

两档关系：夜线中调 R−B 推暖（rm +0.16 / bm −0.20），日线中调推冷（rm −0.10 / bm +0.14）。`PANEL` §3.2 实测 subsidiaries/cph4/tools/asset_index.py 中位 +29.32、A 中位 +35.59、差 6.27、Cohen's d≈0.45；本档两端各扩约 6–12 code，目标中位差 ≥20。

### 1.4 变体档（覆盖档，同铁序；只替换主链的 `colorbalance`/`curves` 行）

```python
# 强光文献镜（t=48 型）：源 p1=16.67，输入 x≈0.065 落在 toe 之外。
# PANEL §5.1 的 0/0.048→0/0.040 只移动 x=0，不动 x=0.065；改用 toe 延伸到 0.07。
CURVES_5246_T48 = "curves=all='0/0.045 0.07/0.045 0.25/0.27 0.5/0.52 0.78/0.79 1/0.965'"

# 夜线肤色近景（t=108 型）：v11.1 颊部 +84.2/+100.1/+119.1/+124.3
# rh/bh 归零、rm/bm 相对主档再减半、sat 1.02→0.96
SKIN_5279 = ("eq=contrast=1.02:saturation=0.96,"
             "colorbalance=rm=0.03:gm=0.01:bm=-0.04:rh=0.00:bh=0.00:pl=1")

# 日线肤色镜（t=100 型，v11.1 颊部 +41.4 偏冷）：不减半，走全档
SKIN_5246 = "colorbalance=rm=-0.05:gm=0.00:bm=0.07:rh=-0.01:bh=0.02:pl=1"

# 古今同框镜：5246 主档但冻结 high 带，保住画内暖点（见 §2.3）
SAMEFRAME_5246 = ("eq=contrast=1.01:saturation=0.98,"
                  "colorbalance=rm=-0.10:gm=0.00:bm=0.14:rh=0.00:bh=0.00:pl=1")
```

t=48 复算目标：`x=0.065` 落 toe 末端→0.045＝11.5 code，入 10–14。
t=108 复算目标：颊部 R−B 由 +124.3 回 +55–85；跨镜 ΔE2000<2。
t=100 复算目标：颊部 +41.4 回 +55–70。

### 1.5 排除项

- 水洗滤镜、现代 LUT 满强度、整体蓝罩（bm 全片压蓝）、整体红脸（rm 全片 0.28）——`SEAT` §六、`mv-colorist/SKILL.md` 禁用表。
- `eq=brightness` 抬黑（实测 lift 0.010 仅 2.5 code）。
- `vignette=angle=PI/5` 或 `PI/4.6` 当轻档。
- 闪白帧挂 halation；颗粒后锐化；先降噪/超分再加颗粒。
- 逐镜各调：同段一档，段内只动明度/饱和 ±10%，不换色相家族（`SEAT` §二.8）。变体档按 §2 的逐镜表挂，不按镜头自由发挥。

---

## 2. 分段挂档表

### 2.1 按 `10-FILM.md` §三 11 段时间锚的主档 + 逐镜覆盖

| # | 段 | 时窗(s) | `10-FILM` 内容 | 主档 | 逐镜覆盖 / 变体 |
|--:|---|---|---|---|---|
| 1 | 前奏 | 0.00–31.14 | 空厅·单灯·碑面（回环锚 A） | 5246 | 0–2s 灯亮锚挂 `SAMEFRAME_5246`；27–30s 词曲字卡压书脊，档同 5246，不换色相 |
| 2 | 主歌1 | 31.14–61.98 | 王与刻痕 → 橱窗·她·他 | 5246 | 31.14–40 刻痕（古代想象）5279；40–46 注视链（她看碑／我看她）5246 + `SKIN_5246`；46–61.98 5246 |
| 3 | 预副歌1 | 61.98–77.34 | 文字墙·火光（古代侧） | 5279 | 逐镜：火光/文字墙 5279；`WIDE_MUSEUM` 若画面为展厅横移则 5246，若画面为火光文字墙则 5279（以镜内容定，不以所在段定） |
| 4 | 副歌1 | 77.34–108.22 | 刻字·埋藏（阶梯1·手） | 5279 | t≈100 若为现代注视镜则 5246 + `SKIN_5246`；t=108 古代暖光近景 5279 + `SKIN_5279`；`SING1` 5279 |
| 5 | 主歌2 | 108.22–126.32 | 她转身·神像（现代侧） | 5246 | 有脸镜 `SKIN_5246`；神像局部可挂 5246 不换档 |
| 6 | 预副歌2 | 126.32–141.76 | 金字墙·第二级加速 | 5279 | t=132 5279（`PANEL` t=132 warmth +35.67，A 档） |
| 7 | 副歌2 | 141.76–172.50 | 刷土·水·女神（阶梯2·沙） | 5279 | `SING2` 5279；水/沙镜 5279，不挂 halation 于闪白 |
| 8 | 桥段 | 172.50–187.26 | 疲倦·回不去（全片最慢） | 5246 | 现代心理冷旁观；`INTENT` §二「沉降不爆发」，本段不动饱和上限 |
| 9 | 副歌3 | 187.26–205.10 | 重演（阶梯3·刷·最快） | 5279 | t=188 5279，暗角镜按 §3.3 标注源构图债务；`SING3` 5279；同框重演镜按 §2.3 |
| 10 | 副歌4 | 205.10–219.84 | 风化·灯暗（阶梯4·光·回环锚 B） | 5246 | 回环锚 B（句24 灯暗）与 0:02 灯亮同构图、同档、同参数；`SING4`/`TOUCH_HAND` 若属古代线则 5279，按镜内容标注 |
| 11 | 尾声 | 219.84–234.25 | 走远·灯灭·字存 | 5246 | t=220 5246（`PANEL` t=220 warmth +29.66，M 档）；尾奏风沙合成器段不再加暖 |

覆盖洞（v11 未处理）：47–77s、103–119s。v12 以本表逐镜填满，无空档。
- 47–77s：47–61.98 随主歌1；61.98–77.34 随预副歌1。v11 该洞内 t=48/52/60 暖、t=70 冷同段跳变，v12 由镜内容标签消除。
- 103–119s：103.2–108.22 随副歌1；108.22–119 随主歌2。v11 该洞内 t=106 冷、t=108 暖同段跳变，v12 由镜内容标签消除。

### 2.2 `zone_grade` 按中点挂档 bug → 逐镜挂档

v11 缺陷（`build_v11_final.py`）：

```python
MODERN_ZONES = [(0,15.6),(25.8,47.0),(77.0,103.2),(119.0,131.0),(211.0,234.3)]
def zone_grade(t_mid):
    return COOL_FIX if any(lo <= t_mid < hi for lo,hi in MODERN_ZONES) else ''
...
fix = zone_grade(s + d/2.0)   # L106：一个源段只做一次判定
```

三条具体错误：

1. 判定粒度＝源段。一个 30s 源段只按中点决定整段挂档；段内跨古今界的镜全部错档。
2. 返回 `''` 表示不挂档，47–77s / 103–119s 两洞落在所有区间之外，段内现代镜完全无修正（t=48/52/60/70、t=106/108 跳变）。
3. 只挂 `COOL_FIX`（colorbalance 增量），不挂 `curves` 黑点；v10→v11.1 两轮 p1 恒为 5.5–7.1，与本条一致。日线真档 `GRADE_5246` 只进新烧 clip，源段没进。

v12 改法（逐镜挂档，替换上述函数）：

```python
# SHOT_GRADE：按 V12-SHOTLIST 每镜的时空标签生成，字段=(start,end,grade_id,variant)
# grade_id ∈ {'5279','5246'}；variant ∈ {'base','skin','t48','sameframe'}
# 生成来源：每镜的「现代展厅/古代想象」标签，不来自段时间窗、不来自中点。
SHOT_GRADE = build_from_v12_shotlist()   # 逐镜，覆盖 0.00–234.25，无空档

def grade_for_shot(t_start, t_end):
    hits = [g for g in SHOT_GRADE if g[0] <= t_start + 1e-3 and g[1] >= t_end - 1e-3]
    if len(hits) != 1:
        raise SystemExit('SHOT_GRADE 未唯一覆盖 [%.3f,%.3f]' % (t_start, t_end))
    _, _, gid, variant = hits[0]
    return gid, variant         # 调用方取 §1.2/§1.3 的全链，按 variant 替换 colorbalance/curves

# build_base() 中：每个源段按 SHOT_GRADE 的镜边界切开，逐镜走同一条 -filter_complex
# norm_clip() 中：grade_key 由 grade_for_shot(clip 起点, 终点) 给出，不再由 REPLACE 硬编码
```

- 切点必须落在镜边界；xfade 过渡区（9 点）前后两块各按自身镜标签挂档，不按锚点挂档。
- 断言：`SHOT_GRADE` 区间并集覆盖 [0,234.25]，无重叠、无空洞；每镜一个 `grade_id`。
- 断言：同一变体内 `colorbalance`/`curves` 值逐字一致；禁止逐镜自由改数值。
- 断言：回环锚 R2（0:02 与句24 灯暗）两镜 `grade_id`/`variant` 完全相同。

### 2.3 古今同框镜处理

同框＝现代观者＋古代物证＋玻璃反光同处一帧（`INTENT` §一、§3 句4–7）。原版「橱窗」是心理空间，非实景（`ERA-2000s` §2.3②）。

规则：

1. 挂档＝**5246 主档**，理由：视点 owner 是现代观者，帧的曝光基准是柜灯冷白 5200–5600K；古代物证是画内被看物，不取得独立调色权。
2. 用 `SAMEFRAME_5246`（`rh=0.00 bh=0.00`）：high 带冻结，画内暖光点（火把/金字/射灯暖斑）不被 `bh=0.03` 推冷。mid 带仍走 `rm=-0.10 bm=0.14`，使全帧 warmth 落现代带。
3. 不做画面内分区调色（无 mask 局部挂第二档）；古今差由**镜级**双档实现，不由帧内双档实现。
4. 同框镜计入现代样本 subsidiaries/cph4/tools/asset_index.py 统计；同框镜 warmth 若 >+20，按 §3.4 单独列点，不得通过放宽 subsidiaries/cph4/tools/asset_index.py 判据消解。
5. 同框镜接 halation 时 gate 仍 0.62，只作用于画内 ≥0.62 的暖点；闪白帧排除。

### 2.4 需导演席对账的挂档冲突（定稿席不自行改镜头）

| 位置 | 冲突 | 处理 |
|---|---|---|
| `build_v12.py` `WIDE_MUSEUM` 61.792s 档=5246 | 落在预副歌1（古代侧） | 按镜内容定档：展厅横移→5246，火光文字墙→5279；`SHOT_GRADE` 落盘时二选一 |
| `build_v12.py` `SING4` 205.100s 档=5279、`TOUCH_HAND` 211.292s 档=5279 | 落在副歌4（现代回环锚 B 段） | 回环锚 B 镜必须 5246；演唱/手镜按镜内时空标签定 5279 或 5246 |
| `build_v12.py` `GAZE_HER/GAZE_HIM` 31.125/35.625s 档=5246 | 与主歌1 前段「王与刻痕」（古代想象）交界 | 保持 5246（注视链属现代展厅），31.14 前的刻痕镜另挂 5279 |
| `v11_04_loop.mp4` 档=`NONE` | 原帧已调色、跳过挂档，破坏回环同档 | v12 回环两镜统一走 5246 全链一次，禁 `NONE` |

---

## 3. 机械复算闸

### 3.1 抽帧点（固定）

- 11 主点（与 `PANEL-调色-v11.1.md` §1 同点同法）：`2, 12, 27, 39, 48, 82, 100, 108, 132, 188, 220`。
- 42 点密扫（古今双峰判据）：现代 26 点、古代 16 点，按 `SHOT_GRADE` 的 `grade_id` 分层抽样；分层依据为逐镜标签，不用时间段近似。
- 洞内 6 点必测：`48, 52, 60, 70, 106, 108`。
- 同框镜：从 `SHOT_GRADE` 中筛 `variant=sameframe` 的全部镜，每镜取入点 +0.2s、中点、出点 −0.2s 三帧。
- 回环锚：0:02 与句24 灯暗各一帧，验同档同参。

抽帧口径：`ffmpeg -ss <t> -i <file> -frames:v 1 -pix_fmt rgb24 -f rawvideo -`，直接取原生字节，不经 PNG/JPEG 二次编码。被评件与无调色基线 `爱在西元前-全片-v1-master.mp4` 同点各一帧。

### 3.2 可跑量测命令

```python
# measure_grade.py — 只读，输出每帧 CSV；依赖 numpy + opencv-python
import subprocess, numpy as np, cv2, csv, sys
FF = r'C:\Program Files\ffmpeg\bin\ffmpeg.exe'
W, H = 1344, 768

def frame(path, t):
    cmd = [FF, '-v', 'error', '-ss', '%.3f' % t, '-i', path,
           '-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32)
    if a.shape != (H, W, 3):
        raise SystemExit('抽帧失败 t=%.3f %s' % (t, path))
    return a

def stats(a):
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    L = 0.299 * R + 0.587 * G + 0.114 * B
    p1, p99 = [float(x) for x in np.percentile(L, [1, 99])]
    clip254 = float(100 * np.mean((R >= 254) | (G >= 254) | (B >= 254)))
    clip250 = float(100 * np.mean((R >= 250) | (G >= 250) | (B >= 250)))
    warm = float(R.mean() - B.mean())
    n = L - cv2.GaussianBlur(L, (0, 0), 1)
    bands = {
        'blk': L < 32, 'mid': (L >= 64) & (L <= 192), 'hi': L >= 224,
        's': L < 32, 'mm': (L >= 64) & (L <= 200), 'h': L >= 200,
    }
    sig = {k: float(n[m].std()) for k, m in bands.items() if k in ('blk', 'mid', 'hi')}
    rb = {k: float((R[m] - B[m]).mean()) for k, m in bands.items() if k in ('s', 'mm', 'h')}
    c = 32; cy, cx = H // 2, W // 2
    corners = np.concatenate([L[:c,:c].ravel(), L[:c,-c:].ravel(),
                              L[-c:,:c].ravel(), L[-c:,-c:].ravel()])
    center = L[cy-c//2:cy+c//2, cx-c//2:cx+c//2]
    vig = float(100 * (corners.mean() / center.mean() - 1))
    return dict(p1=p1, p99=p99, clip254=clip254, clip250=clip250, warm=warm,
                rb_s=rb['s'], rb_m=rb['mm'], rb_h=rb['h'],
                sig_blk=sig['blk'], sig_mid=sig['mid'], sig_hi=sig['hi'], vig=vig)

def cheek(a):  # 旁证级：需本机 Haar 模型；缺失则人工框坐标传入
    xml = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    gray = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    faces = cv2.CascadeClassifier(xml).detectMultiScale(gray, 1.1, 3)
    out = []
    for (x, y, w, h) in faces:
        for (x0, x1) in ((0.22, 0.40), (0.60, 0.78)):
            patch = a[int(y+0.48*h):int(y+0.68*h), int(x+x0*w):int(x+x1*w)]
            out.append(float(patch[..., 0].mean() - patch[..., 2].mean()))
    return out

if __name__ == '__main__':
    path, pts = sys.argv[1], [float(x) for x in sys.argv[2:]]
    keys = ['t', 'p1', 'p99', 'clip254', 'clip250', 'warm',
            'rb_s', 'rb_m', 'rb_h', 'sig_blk', 'sig_mid', 'sig_hi', 'vig', 'cheek']
    wr = csv.DictWriter(sys.stdout, fieldnames=keys, lineterminator='\n'); wr.writeheader()
    for t in pts:
        s = stats(frame(path, t)); s['t'] = t
        s['cheek'] = '|'.join('%.1f' % v for v in cheek(frame(path, t)))
        wr.writerow(s)
```

运行（被评件与基线各一次）：

```
python measure_grade.py "K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\v12\STONE-v12-768p.mp4" 2 12 27 39 48 82 100 108 132 188 220 > v12_11pt.csv
python measure_grade.py "K:\Fluxgroup\FluxGroup\subsidiaries\media\mv0001-handover\deliverable\石刻之约-全片-v1-master.mp4" 2 12 27 39 48 82 100 108 132 188 220 > v1_11pt.csv
```

### 3.3 达标线（逐帧）

| 量 | 目标 | 达标线 | 来源 |
|---|---|---|---|
| 黑位 p1 | 10–14 code | 11 点全部落 [10,14]；任一点越界 FAIL | `SEAT` §五、`PANEL` §2 |
| 高光 p99 | 247–251 | 源级欠账（v1 同口径 159–234），不单独判负；须记录 | `PANEL` §2 |
| clip254 | 0 | 11 点全部 = 0；且不得 > v1 基线（v1 0–0.007%） | `PANEL` §2 |
| clip250 | 记录值 | 不作判据，用于追 halation 溢出 | `PANEL` §0 |
| 三带 R−B（仅夜线非肤色区） | s +24–32 / m +110–130 / h +20–35 | 夜线 4 点 t=48/108/132/188 逐点判；m 未达 +110 记 P1（不属本轮 6 项必达） | `PANEL` §2/§5 |
| 肤色颊部 R−B | +55–85，R>G>B，跨镜 ΔE2000<2 | t=108 主近景 ≤85 且 ≥55；t=100 ≥55；同框镜不并入 | `SEAT` §五、`PANEL` §2 |
| 颗粒 σ | 黑 <1.0 / 中 1.5–3.0 / 高 <1.5 | 11 点全带判；高光 σ>3 判颗粒带位错 | `PANEL` §2 |
| 暗角 | 角部 −12~−20% | 11 点判；t=188/220 若源构图暗角 ≤−60%，标注「源构图债务」并单列，不并入调色 FAIL | `SEAT` §二.7、`PANEL` §5.6 |
| 链生效断言 | p1 变化 ≥+4 code（相对 v1 基线） | 若 Δp1<4，判 `curves` 未进 `-vf`（查 `enable`/滤镜顺序/双重挂档） | `PANEL` §5.1 注 |

### 3.4 古今双峰判据（本轮核心）

```
M = SHOT_GRADE 中 grade_id=5246 的 26 个抽样点 warmth
A = SHOT_GRADE 中 grade_id=5279 的 16 个抽样点 warmth
dm = median(subsidiaries/cph4/tools/asset_index.py) - median(A)
判据（全部满足才算过）：
  C1  dm >= 20 code                      # 注意方向：M 更冷
  C2  subsidiaries/cph4/tools/asset_index.py 中 <=+20 占比 >= 70%             # v11.1 为 6/26=23.1%
  C3  A 中 >=+50 占比 >= 60%             # v11.1 为 4/16=25.0%
  C4  subsidiaries/cph4/tools/asset_index.py 中 >=+50 占比 < 5%               # v11.1 为 11.5%
  C5  A 中 <=+20 占比 < 10%              # v11.1 为 6.2%
  C6  Cohen's d >= 1.2，两分布重叠 < 30%  # v11.1 d≈0.45、重叠 75–80%
  C7  同框镜不并入 subsidiaries/cph4/tools/asset_index.py/A 主样本，单列一张表
```

只报均值不报分布不算过（`PANEL` §6.3）。逐镜 warmth 极差 <15 code 于 47–77s、103–119s 两洞内成立（`PANEL` §5.6 P1）。

### 3.5 装配闸（复算前的硬断言）

1. `SHOT_GRADE` 覆盖 [0,234.25] 无空洞/无重叠；每镜唯一 `grade_id`。
2. 每镜 `-filter_complex` 字符串与 §1.2/§1.3/§1.4 逐字一致；禁 `NONE` 档。
3. 回环锚 R2 两镜档名与参数字符串完全相同。
4. 白点 `1/0.96`（夜）/`1/0.965`（日）；halation gate `0.62`；screen opacity `0.04`（夜）/`0.03`（日）。
5. 颗粒链顺序：`noise` 在 `softlight` 之前、`maskedmerge` 在 `vignette` 之前；颗粒后无锐化滤镜。
6. 时长守恒 234.25±0.1s；xfade 9 点每点 ≥3 帧混合。

---

## 4. verdict

### 4.1 当前实参能不能定稿

**能作为「前置定稿」定稿，不能作为「机械 PASS 定稿」定稿。**

- 前置定稿成立：§1 双档实参、§2 逐镜挂档规则、§3 复算闸三者已写成可直接替换的常量与命令。夜线/日线的每个数值都对应 `PANEL-调色-v11.1.md` 的一条复算失败项，且带位、暗角、颗粒、halation 闸来自 `SEAT-colorist-20261020.md` 的 A 级本机标定。
- 机械 PASS 不成立：本件实参未在成片上复算过。v11.1 的 11 点原生帧证据为 p1 5.51–7.12（10/11 点）、clip 0.0054–0.5072%（10/11 点非零且劣于基线）、高光 σ 常见 22–26、t=108 颊部 +124.3、古今中位差 6.27、暗角 −22.1~−97.5%。§3 的判据一条都未在被评件上通过。
- 结论：允许将本件实参写入 v12 装配候选常量并冻结；不允许据此向 CEO 报「调色达标」。

### 4.2 还需标定项（按阻塞顺序）

| # | 标定项 | 阻塞级别 | 动作 | 判据 |
|---|---|---|---|---|
| B1 | 黑点曲线落地 | 装配前 | 用 §3.2 量 v1 基线 11 点 p1；按源 p1 设 toe 终点（夜 0.02、日 0.025、t48 0.07）。复算 Δp1≥4 且 p1∈[10,14] | §3.3 黑位行 + 链生效断言。若 Δp1<4，查 `enable`/滤镜顺序/双重挂档，不改参数蒙混 |
| B2 | clip 归零 | 装配前 | 复算 11 点 clip254；若 >0，halation screen opacity 夜 0.04→0.03、日 0.03→0.02；白点不动 | 11 点 clip254=0 |
| B3 | `SHOT_GRADE` 逐镜表 | 装配前 | 由导演席按 `V12-SHOTLIST` 给每镜「现代展厅/古代想象」标签，落盘；含 9 点 xfade 前后块、两洞、回环锚 | §3.5 断言 1–3 全过 |
| B4 | 古今双峰 | 复算后 | 42 点分层抽样，按 §3.4 报 C1–C7 全表 | C1–C7 全满足 |
| B5 | 肤色颊部口径 | 复算后 | Haar 模型本机落盘；否则人工框坐标硬编码 t=100/t=108 颊部区域；报 ΔE2000 | 颊部 +55–85、ΔE2000<2 |
| B6 | 暗角源构图债务 | 复算后 | 对 t=188/220 及角部 ≤−60% 的镜，分离「滤镜贡献」（angle=0.30→−16.9%）与「源构图贡献」 | 滤镜贡献落 −12~−20%；源构图镜单列不并入调色 FAIL |

### 4.3 交接

- 实参常量：§1.2/§1.3/§1.4（替换 `build_v12.py` 的 `GRADE`，删除 `zone_grade`/`COOL_FIX`）。
- 挂档规则：§2.1/§2.2/§2.3；冲突项 §2.4 交导演席。
- 复算闸：§3.2 脚本 + §3.3/§3.4 判据 + §3.5 装配断言。
- 本席不因「技术闸 PASS」「结构复评口径问题」放宽胶片硬尺。任一 P0 未过，verdict 维持 REVISE。

---

署：调色定稿席 · 2026-12-06 · 只读件，未修改任何产线文件
