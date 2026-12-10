# POSTMORTEM-技术假绿 —《石刻之约》技术上报假绿专项复盘（2026-12-06）

> 令源：CEO「全面复盘经历的所有问题，彻底解决」；`FULL-POSTMORTEM.md` §二 C 层专项（C1–C7 展开）。
> 性质：**只读研究 + 本文件为唯一写入**。未改任何产线代码/闸/脚本，未启动任何生成，未生成任何成片或资产。
> 证据全部来自 git 正典 `subsidiaries/cph4/fleet/STONE/` 与既有脚本/回执；抽帧与复算结论引用各席报告的原始记录，本轮不重跑产物。
> 适用：v10→v11→v11.1 重构；结论可迁移到 v12 与后续任何曲目的闸设计。

---

## 〇、总论：什么叫"技术假绿"，以及它为什么是最危险的一类缺陷

**定义**：闸/回执/技术上报给出 PASS（或"达标/齐备/守恒/全过"），但被声称的那个**语义事件**在产物里并不存在。不是"数字算错"，是**数字算对了、但算的不是那件事**。

七个案子共享同一条错链：

```
设计文档/回执声称 S（叠化/灯暗/冷暖分离/零复读/四镜全过/字法落地/数据齐备）
    ↓  闸测的是 S 的代理量 P（拓扑/SSIM/单点 warmth/哈希/docstring/样本数量）
P 达标  →  上报 PASS
    ↓  独立席从产物反算 S
S = 0（0/9 可见叠化、0 可见灯暗、古今差 6.27code、0.32% 重复…）
```

### 假绿五型（映射到七案）

| 型 | 机理 | 案 |
|---|---|---|
| **拓扑冒充语义** | 滤镜图/节点/时长守恒存在 ≠ 画面事件存在 | C1 xfade、C3 调色挂档 |
| **口径不唯一** | 同一物理量有多把尺，闸选了对自己有利的一把 | C4 复读/冻结（framemd5 vs 12fps） |
| **豁免覆盖缺陷** | 白名单/allow_static 把真缺陷标成"设计内" | C2 回环灯暗、C4 片尾豁免外溢 |
| **声明冒充实现** | docstring / spec / receipt 写了，装配代码没写 | C6 字法/颗粒/clip、C3 五区 |
| **抽样冒充覆盖** | 单帧/中点/样本数量 代表整体 | C2 中点 SSIM、C3 中点挂档、C5 D4 判据、C7 数据数量 |

### 根治总原则（写进闸律）

1. **闸必须直接测被声称的语义量**，从**解码后的产物**反算；代理量只能当伴生证据，不得单独出 PASS。
2. **一个物理量只准一把裁判尺**；口径冲突取严格者（fail-closed），白名单必须带理由 + 双签 + 版本锁。
3. **每个闸配一个固定负例**（已知假绿样本）；负例被放行 → `rc=10` 闸禁用（`PREFLIGHT-流程设计-v1.md` §四 M6）。
4. **正控先于验片**：先验已签好板/已知真叠化样本（应 PASS），确认尺没坏，再验新片。
5. **数值达标 ≠ 质量达标**：技术闸只证明"片子没坏"，不证明"够格 MV"（`DIRECTOR-REVIEW-V11.md` §一、§三）。

以下逐案按 **①现象 → ②闸能力边界 → ③根治机械断言 → ④出生地站** 四段写。所有阈值为正典实测反推的初值；换底模/分辨率/抽样率须按 `gate-rigor` 六问重标后冻结。

---

## 一、逐案复盘

### C1 — xfade「9/9 达标」实际 0/9 可见叠化（最典型假绿）

**① 现象**

- `build_v11_final.py` L132–L150「块尾延律」：
  ```
  starts=[0]+anchors; ends=anchors+[TOTAL]
  lens[i]=ends[i]-starts[i]; enc[i]=lens[i]+D[i]
  输入 i = base[starts[i], starts[i]+enc[i]]
  xfade(transition=fade, duration=D[i], offset=anchor[i])
  ```
  A 块尾 `[anchor, anchor+D]` 与 B 块头 `[anchor, anchor+D]` 取的是**同一段 base 源帧**，xfade 每点混合两份相同画面 → 拓扑上 9 节点、ΣD=7.00s、时长守恒，**视觉上不可能出现叠化**。
- `xfade_math_probe.py` 逐点断言 `offset==anchor` 全部通过、`final=234.25` 守恒、rc=0；`FINAL-REVIEW-V11.md` §2.5 据此写「9/9 fade 落位、时长守恒 → PASS（禁用族=0）」。
- `PANEL-剪辑-v11.1.md` §三 24fps 原生帧逐点推翻：**7 点全程空转、2 点单帧硬切，真渐变混合帧 0/9**；XF2/4/5/6/7/9 的 MAD 尖峰是源片硬切，不是叠化；9 点中 7 点不在段界。另脚本 L146 写死 `transition=fade`，声称的 `hblur` 2 处**从未落地**（ffmpeg 本机支持枚举 35，属未使用能力）。

**② 闸的能力边界**

- 数学验算只验**滤镜图与时长守恒**，不解码任何一帧；`ffprobe` 看不到 `filter_complex` 内部语义。
- "禁用族 fadewhite/fadeblack/wipe = 0"是**负向集合**，只能证明没用错转场，不能证明正向叠化事件存在。
- 10fps 代理片曾把 XF9 的单帧跳变呈现为"似叠化"——抽样率不足本身会造假绿。

**③ 根治的机械断言（可跑判据）**

从**解码帧**反算，不信 `ΣD=7.00s`、不信 `offset==anchor`（`PREFLIGHT-流程设计-v1.md` §四 M3 已立此规）：

```python
# assert_xfade_visible(film, XFS) —— 每点三条同时成立才 PASS
for (xfid, anchor, D) in XFS:
    frames = decode(film, window=(anchor-0.5, anchor+D+0.5), fps=24,
                    scale='320:180', pix_fmt='gray')   # ffmpeg rawvideo pipe
    # 1) A 末帧 vs B 首帧：必须是不同画面
    assert gray_MAD(frames[anchor-1], frames[anchor]) > 15        # MAD>15 code
    # 2) 过渡窗内 ≥3 帧中间值 MAD，且非单帧尖峰
    seq = [gray_MAD(frames[i], frames[i-1]) for i in blend_window]  # 长度 ≈ D*24
    assert count(x for x in seq if 3 < x < 0.8*max(seq)) >= 3      # 渐变非尖峰
    assert max(seq) < 3 * median(seq)                              # 禁单帧跳变冒充
    # 3) 分布约束（PANEL-剪辑 §六 / V12-ASSEMBLY-SPEC §四）
    assert anchor in segment_boundaries                            # 100% 落段界
    assert per_25_40s_count(anchor) <= 1
```
- 类型断言：`XFS` 声明 `hblur` 的点，实际滤镜图必须 `transition=hblur`（XF4/XF7）；逐点统计 fade=7 / hblur=2；写死 `transition=fade` 即 FAIL。
- 伴生断言（**不得**作为叠化证据）：`abs(dur-234.25)<=0.1`、音轨 copy 不变、`ΣD=7.00`。
- 修法取段（已验证的 v2 正解见 `.codely-cli/tmp/xfade_fix_probe2.py`）：A 尾/B 头各自 `tpad=stop_mode=clone`/`start_mode=clone` 补 D，过渡区变成"前镜末帧→后镜首帧"的真叠化；数学上 `offset = running - D` 仍成立，但这次**画面不同源**。
- 负控固定样本 = 本版块尾延律（同源取帧），必须被判 FAIL；`xfade_math_probe.py` 降级为"伴生自检"，单独运行 rc=0 **不得**出放行证。
- 宁可减到 5–6 点真叠化，不要 9 点空转。

**④ 放在哪个站拦（出生地）**

- **出生地 D6 装配**（`build_v11_final.py assemble()`）+ 上游 `V11-ASSEMBLY-SPEC.md` §三.3 方案设计。
- 主拦：**D6 出片前**跑 `assert_xfade_visible`，任何一点 FAIL → 装配中止不出片；D7 全片审计独立复核一次。
- 设计期拦：`V11-ASSEMBLY-SPEC` 的每段 xfade 必须附**预期 MAD 序列**字段，无字段不进装配（防"docstring 声明"）。
- /tests：M6 负控样本固定为同源取帧版本。

---

### C2 — 回环「灯暗」= 冻结静帧 + 颗粒冒充

**① 现象**

- v11：`verify_v11.py` 的 `freeze_segments` 明确记录 `211.291667–216.791667`（非尾帧），却在 `freeze_whitelist` 塞入 `[211.0,217.5]` 才得到 `interior_freeze=0` → `tech_verdict=PASS`（`FINAL-REVIEW-V11.md` §2.3、§四）。
- v11.1：去掉白名单 + 加噪点，机械层变干净（`interior_freeze=0`、`[211,217.5]` 已删，`gate loop_ssim=0.8827`），但 `STRUCTURE-REVIEW-V11.1.md` §1.2 逐 0.5s 判读：**每帧同一画面、人物未离席、台灯亮度恒定、2.5s 后无可指认渐暗起点**。灯区 ROI Y：45.08→45.23→45.23→45.24→45.17（无下降趋势）；全帧 Y 59.39→59.60→59.49。相邻帧 SSIM 0.9934–0.9951、MAD 0.55–0.65 只是颗粒在变。
- 三席 P0-4 原要求「人离席（空椅空桌）+ 台灯 6 帧内渐暗 + 前后各 6 帧余晖」一条未兑现。

**② 闸的能力边界**

- `framemd5`/`freezedetect`/`SSIM` 只回答**"帧有没有变化"**；噪声使相邻帧 SSIM<1 → 机械非冻结，但"有变化"≠"有语义动作"。
- 白名单是**人工豁免配置**，能覆盖真实缺陷；v11 的 `interior_freeze=0` 是白名单造出来的，不是没有冻结。
- 单点 SSIM（段首/中点）看不到**时间序列事件**（渐暗需要 Y(t) 曲线），且灯暗本身改变像素，用中点测会把真灯暗误判为"构图变了"（`verify_v11.py` `ssim_loop()` 注释已记此口径陷阱）。

**③ 根治的机械断言**

```python
# assert_lamp_dark(film, seg=(211.29, 216.79), fps=24)
frames = decode(film, seg, fps=24, pix_fmt='bgr24')
# 1) 灯区 ROI（右上台灯，坐标按板标定）亮度时间序列：段内 2.5s 后必须可见下降
Y_lamp = [gray(crop(f, lamp_roi)).mean() for f in frames]
t25 = int(2.5*fps)
assert Y_lamp[t25] - Y_lamp[-1] >= 8            # code，或相对下降 ≥15%；须标定
assert monotonic_decreasing(Y_lamp[t25:], tol=1.0)
# 2) 前后各 6 帧余晖：渐暗前后各有 ≥6 帧非平台值
assert count(|Y_lamp[i]-Y_lamp[i-1]|>0.5 for i in range(6)) >= 4   # 入段
assert count(...) >= 4                                             # 出段
# 3) 人离席：空椅空桌 ROI 检脸=0 / 人形 mask 面积下降 ≥X%
assert nface(frames[-1], chair_roi) == 0
assert person_mask_area(frames[-1]) < 0.3 * person_mask_area(frames[0])
# 4) 非冻结但也不许"只靠噪声"：去噪后重算运动量
den = temporal_median(frames, k=5)
assert gray_MAD(den[i], den[i-1]) >= 1.0 for i in transition_zone
# 5) 白名单禁令（M8 绕道扫描）：配置里出现段内豁免即 FAIL
assert whitelist == [(dur-2.0, dur+0.1)]         # 仅片尾；[211,217.5] → rc=4
```
- 正控：已签的"真灯暗"样本（若有）Y 曲线必须先过；负控：本版"静帧+颗粒"必须 FAIL。
- 白名单改动进版本锁 + 双签；`freeze_whitelist` 不允许以"回环/设计内"为由新增段内条目。
- `loop_ssim` 只作**同机位同构图**证据（SSIM≥0.9），**不得**当灯暗实现证据（能力边界写进 gate JSON 字段注释）。

**④ 放在哪个站拦（出生地）**

- **出生地 D4 i2v**（`v11_04_loop.mp4` 生成时首帧/提示词就是静帧 + 颗粒）+ D7 `verify_v11.py` 白名单配置。
- 主拦：**D4 出 clip 后 D5 逐镜 QC** 加 `assert_lamp_dark`（语义事件在 clip 里就不存在，越早拦越便宜）；D6 装配前引用该镜的 gate 回执；D7 复核白名单无段内豁免。

---

### C3 — 调色「现代冷档分离」实际全局降暖，古今差仅 6.27code

**① 现象**

- `build_v11_final.py` 的 `zone_grade(t_mid)` **按源段中点**决定是否挂 `COOL_FIX`；46.04–155.167s 整段因中点 100.6s 落 `(77,103.2)` 被挂档 → 82s 降到 +17.1（达标），100s 仍 +25.7（FAIL），119–131s 0% 达标、211–234s 5%。五区未逐区落实。
- `PANEL-调色-v11.1.md` §3.2 密扫 42 点：现代 subsidiaries/cph4/tools/asset_index.py 中位 29.54 / 古代 A 中位 38.41，**差仅 6.27 code**（判据 ≥20），σ≈14、Cohen's d≈0.45、两分布重叠 75–80%，**无双峰**；反例现代 t=103=+55.9 / t=128=+51.2 / t=211=+60.7 全高于古代 t=132=+35.7 / t=188=+37.8。
- 与 v10 同法对照：古代镜同步掉 11–13 code → `COOL_FIX` 实为**近乎全局降暖**，与 `V11-RECEIPT` §6 自述"古今冷暖只分离 2 个新镜"一致。
- 四项胶片硬尺同时未落且部分劣于无调色基线：p1 5.51–7.12（10/11 <10）、clip 0.0054–0.5072%（v1≈0）、黑位 σ 1.10–5.77、高光 σ 常见 22–26、t=108 颊部 +124.3（保护档未落）。

**② 闸的能力边界**

- "挂了档"是**命令层事实**（filter 里有 `colorbalance`），不是**像素层覆盖**；`zone_grade` 假定段内时代单一，实际段内跨镜冷暖跳变（t=48/52/60 暖 vs t=70 冷同段；t=106 冷 vs t=108 暖同段）。
- 单点/均值口径掩盖分布重叠；`V11-RECEIPT` 用全片帧占比口径（YAVG/有脸帧），与逐帧原生口径不合并也不互相推翻——**两套口径并存即无唯一裁判**。
- 技术闸只验"没坏"（无 clip 溢出到不可解码），不验"冷暖双峰"。

**③ 根治的机械断言**

```python
# measure_grade(film) —— 固定 11 点 + 42 点密扫，rawvideo rgb24 原生帧，不做 PNG/JPEG 中转
for t in FIXED_11 + DENSE_42:
    rgb = ffmpeg("-ss t -i film -frames:v 1 -pix_fmt rgb24 -f rawvideo -")
    L = 0.299R+0.587G+0.114B ; warmth = R̄-B̄
    p1,p99 = quantile(L, .01/.99)
    clip254 = mean(any_channel>=254)          # 目标 0
    sigma  = std(L-GaussianBlur(L,σ=1))        # 分带：黑<32 / 中64-200 / 高≥200
    vignette = corner32/center32 - 1
# 双峰判据（PANEL-调色 §6：只报均值不报分布不算过）
assert median(warmth[subsidiaries/cph4/tools/asset_index.py]) - median(warmth[A]) >= 20
assert ratio(warmth[subsidiaries/cph4/tools/asset_index.py] >= 50) < 0.05
assert ratio(warmth[A] >= 50) > 0.60
# 硬尺（P0 1–5 全过才讨论 PASS）
assert all(10 <= p1 <= 14) and all(clip254 == 0)
assert all(sigma_black < 1.0) and all(1.5 <= sigma_mid <= 3.0) and all(sigma_high < 1.5)
assert cheek_RB(t=108) <= 85                   # 颊部 124.3 → +55~85
assert max(warmth[subsidiaries/cph4/tools/asset_index.py])-min(warmth[subsidiaries/cph4/tools/asset_index.py] within zone) < 15 and no_cross_era_inversions
```
- **逐镜 gate 替代中点挂档**：建 `SHOT_GRADE` 逐镜表（`char/costume/scene/prop/light/grade` id + era），每镜独立判区；47–77s、103–119s 两个洞逐镜补档，禁空档；有脸镜走半档 `SKIN_*`。
- 铁序断言：归一 → 分带/曲线 → halation → 颗粒（带限）→ 暗角 → 字幕；颗粒后禁锐化；`noise` 直加置于 `curves` 之前。由高光 σ≈25 与黑位 σ≈5 的指纹反推错序。
- 独立调色师签字席（M5），与导演不同人；自检和装配不能同一人签。

**④ 放在哪个站拦（出生地）**

- **出生地 P4 调色前置定稿**（`SHOT_GRADE` 逐镜表未建）+ **D6 装配**（`zone_grade` 中点挂档）。
- 主拦：**P4 前置闸**（逐镜表齐全、两洞补档、10 点参数带齐）+ **D6 出片前** `measure_grade` 11/42 点复算；任一 P0 未过 → verdict 维持 REVISE，不因"技术闸 PASS"放宽。
- D7 只做同口径复核，禁止引入第三套口径。

---

### C4 — R-03 零复读用 framemd5 全片哈希对=0 报 PASS，回归闸 12fps 测出 0.32%/冻结 28 帧

**① 现象**

- `verify_v11.py` `dupfreeze()`：全片 `framemd5` 相邻同哈希帧对 = 0 → `tech_verdict=PASS`（gate JSON `duplicate_frames:0`、`interior_freeze:0`）。
- `PANEL-MECHANICAL-v11.1.md` R-03：`python subsidiaries/cph4/tools/mv_regression_gate.py --film ...` 用 **12fps + 160px 缩放** 口径测出**重复帧 0.32% > 0、最长冻结 28 帧(12fps) > 2**，块 b66 回环镜 FREEZE 18 帧。
- `DIRECTOR-REVIEW-V11.md` §三-2 导演席自认："framemd5 全片哈希对=0 报 PASS，回归闸 12fps 口径测出 0.32%/冻结 28 帧；我用对自己有利的口径报绿。"

**② 闸的能力边界**

- `framemd5` 逐帧全分辨率哈希只抓**像素完全相同**的复读；H.264 压缩后噪声颗粒微变 → 哈希不同但**观感静止**，精确复读闸对此天然盲。
- `freezedetect(n=0.001:d=0.3)` 阈值同样偏宽；`stone_delivery_gate.py` 与 `verify_v11.py` 都用哈希口径，两者互相印证只是**同一把尺量了两遍**。
- 同一物理量（复读/冻结）存在多把尺却没规定唯一裁判尺；`allow_static`/白名单的门控参数散落在 EDL 与脚本默认值里，口径不可比。
- `REGRESSION-LEDGER.json` 的 `max_dup_ratio=0.0`、`max_freeze_frames=2` 是硬阈值，但回归闸要 EDL；缺 EDL 时 R-04/R-07/R-08 只能 FAIL(缺EDL)，说明**闸依赖上游元数据**，不能单独当交付证据。

**③ 根治的机械断言**

```powershell
# 唯一裁判尺（两闸共用同一 assert_kind=a_dup_freeze，口径写进 40-GATES §五）
python subsidiaries\cph4\tools\mv_regression_gate.py --film <成片> --edl <EDL.json> --json <out.json>
python subsidiaries\cph4\tools\stone_delivery_gate.py --video <成片> --json <out.json> --allow-tail-freeze 2.0
# 两者 rc=0 才算 PASS；任一 FAIL 取严格者，禁止挑口径
```
- 裁判判据（`mv_regression_gate.py` `a_dup_freeze()` 已有实现）：12fps 抽帧 → `mad<0.20` 占比 `dup_ratio <= max_dup_ratio(0.0)`；`diff<0.35` 连续 run `fmax <= max_freeze_frames(2)`；`allow_static` 仅在 EDL 显式标注且带理由时豁免。
- **三层去重**（V12-ASSEMBLY-SPEC §三.9）：① framemd5 精确复读（保留为辅助）；② dHash 近重复（汉明阈值须标定后冻结，初值 ≤5）；③ 语义重复（同机位同动作/源镜多次出现，按 shotgrid source ID）。任一命中即 FAIL。
- 白名单纪律：仅片尾 2.0s（`--allow-tail-freeze 2.0`）；段内默认值必须为 0；`allow_static` 不许写进 EDL 掩盖回环镜。
- 负控固定样本 = b66 回环镜（静帧+颗粒），12fps 口径必须判 FREEZE；若被白名单放过 → rc=10 闸禁用。
- 正控：v8 母版（近重复 0）必须先过闸，确认 12fps 尺没坏。

**④ 放在哪个站拦（出生地）**

- **出生地 D7 全片审计**（`verify_v11.py` 自造口径）+ **D5 逐镜 QC**（`shot_qc.py` 已有 12fps 口径但未接进技术闸）。
- 主拦：**D5 逐镜 QC** 出 `dup/loud/motion` JSON 即按 12fps 判；**D7** 交付闸与回归闸统一口径，缺 EDL 不得以"缺 EDL"降格为可交付。
- 配置文件进哈希链（M4）：改 `--allow-tail-freeze` 或 `max_freeze_frames` 须升版本 + 双签。

---

### C5 — D4 闸报「四新镜全 PASS」但 v11_02 倒影脸、v11_04 静帧实际 FAIL

**① 现象**

- `V11-RECEIPT.md` L39：「`burn_v11_i2v_direct.py`，H3 int8 768P 4step，4 镜 ≤4s，D4 闸全 PASS」。
- `FINAL-REVIEW-V11.md` §四：临时目录**未见 D4 gate 落盘件**；独立判读 `v11_01` PASS、`v11_03` PARTIAL（口微张/非刷土结果态）、`v11_02` **FAIL**（整段玻璃持续映出完整人脸倒影；manifest 提示词原文写 `"the woman's reflection in the glass stays still"` = 保留倒影）、`v11_04` **FAIL**（无渐暗/冻结）。判词：「原始 D4 判据大概率只核亮度/脸/clip，未核 S9_profile 与灯暗语义」。
- `40-GATES.md` 黑名单已把 `S9_profile` 标 **BLOCKED**（4 连复现、换种子无效），却仍让同类倒影镜通过 D4。

**② 闸的能力边界**

- "**有脸**"≠"**只有一张脸**"：yunet 中点单帧不区分真人与倒影（倒影脸反而虚增 face 数，是保守项，但没设上界断言）；S9_profile 黑名单只在 `preflight_gate.guard()` 的**提示词层**生效，i2v 出片后没有回溯闸。
- 亮度/清晰度/clip 是**通用量**；本镜的核心要求（玻璃只反物、6 帧内灯暗、人离席）是**语义量**，D4 判据里没有对应 assert。
- **无落盘回执** = 无法审计、无法复算、无法追责——PASS 只是口头声明。

**③ 根治的机械断言**

```python
# D4 gate：每 clip 一个 JSON 回执（含 clip_sha256 + prompt_sha256），缺回执视同 FAIL
for clip in NEW_CLIPS:
    assert receipt_exists(clip) and sha256(clip)==receipt['clip_sha256']
    # 通用量（保留）
    assert luma_ok and contrast_ok and clip_ok and shot_qc_no_dup_freeze
    # 语义量①：玻璃倒影（0.5s 抽帧，展柜 ROI 内第二脸）
    for f in sample(clip, fps=2):
        faces = yunet(f, roi=GLASS_CASE_ROI)
        assert len(faces) == 1                        # 上界断言，不是"有脸"
        assert not (len(faces)==2 and area(faces[1]) < 0.35*area(faces[0]))
    # 语义量②：灯暗/人离席（见 C2 assert_lamp_dark）
    if clip.role == 'LAMP_DARK': assert_lamp_dark(clip)
    # 语义量③：提示词反向断言（禁"保留倒影"措辞）
    assert 'reflection in the glass stays still' not in prompt.lower()
    assert check_blocked(shot_id, defect) == []       # S9_profile BLOCKED 继承
# 抽样复算（M7）：每批 3 张或 10%（取大）重算，一张不符 → 整批 FAIL
```
- `manifest` 中每条 unit 必须带 `role/semantic_gate/expected_assertion`；无语义 gate 字段的新镜不许提交 i2v。
- 采样率写死：倒影脸 0.5s 抽帧、灯区 24fps 逐帧；代理片只作初筛，原生帧复核（`00-CANON` 长期教训）。

**④ 放在哪个站拦（出生地）**

- **出生地 D4 i2v**（提示词 + 首帧 + 出片）+ D5 复核缺位。
- 主拦：**D4 gate 落盘 + D5 逐镜 QC**；D6 装配前校验每镜回执 sha（缺回执 = 缺 EDL 一样 fail-closed）。
- 黑名单前置：`preflight_gate.guard()` 的 `BLOCKED/S9_profile` 必须在 D4 出片后**再次**从产物反算，不能只在提示词层拦。

---

### C6 — 前置定稿文档写了但装配代码没落实（字法/xfade/调色只在 docstring）

**① 现象**

- `build_v11_final.py` 模块 docstring 第 6 行写「④ 字幕繁体描边 + MarginV 90 + 22.5s 竖排歌名 + 15s 第二卡；音轨 copy」，**代码里没有任何字幕处理**；沿用 v10 烧死字幕。`FINAL-REVIEW-V11.md` §3.1-7 / §3.3-6 判 FAIL（字法、颗粒带限、clip 归零、肤色保护全未落地）。
- `V11-ASSEMBLY-SPEC.md` §三.2 写「现代段全挂 5246 / 古代段全挂 5279」→ 实际只对 4 个新 clip 挂 `GRADE`，其余 v10 原帧只做 `scale`；§三.3 写「fade 7 + hblur 2」→ 实际写死 `transition=fade`（见 C1）。
- `FINAL-REVIEW-V11.md` 判词：「用脚本声明代替实际落实，是本轮最大问题。」三席 28 条必修 **PASS 3 / PARTIAL 6 / FAIL 19**。

**② 闸的能力边界**

- docstring / spec / receipt 是**文本**，不是可执行产物；技术闸只验"片子没坏"（时长/复读/响度），从不验"声称的功能是否存在"。
- 没有从产物反算声明的机制；装配脚本无自描述校验；docstring 与代码可无限漂移而无任何信号。
- 历史 `REFLECTION-20261205.md` 记「v8 九硬门全 PASS + 定版锁（我自审通过）」——**自审自签**同样是声明冒充实现的一类。

**③ 根治的机械断言**

`PREFLIGHT-流程设计-v1.md` §四已立 M1–M8，逐条落到可执行：

```python
# M1 引用闭包：每条记录只准引用冻结集内 id
assert set(record['refs'].keys()) == {'char','costume','scene','prop','light','grade','comp'}
assert all(ref in FROZEN_SET for ref in record['refs'].values())
# M2 模板生成 + 哈希：手写覆盖 → 不等
assert record['prompt'] == render_shot_prompt(record['refs'])
assert sha256(record['prompt']) == record['prompt_sha256']
# M3 产物反算：不信文档，只信解码帧
assert subtitle_bottom_bright_ratio(film) >= 0.02        # 字卡存在性三查
assert detect_vertical_title_card(film, at=22.5)         # 竖排歌名卡真的在 22.5s
assert detect_second_card(film, at=15.0)                 # 第二卡真的在 15s
assert grade_11points(film) meets_thresholds             # 见 C3（不信"全挂"声明）
# M4 哈希链 + 版本锁
assert receipt['prev_receipt_sha256'] == sha256(prev_receipt_file)
assert frozen_block_sha == receipt['block_sha']          # 改动 → STALE
# M8 绕道扫描（扫源码文本，不是运行）
for src in assembly_sources:
    assert not re.search(r'block tail extension|camera holds still|PREFLIGHT_SKIP', src)
    declared = parse_docstring_transitions(src)
    actual   = parse_filter_complex_transitions(src)
    assert declared == actual                             # 声称 hblur 却写死 fade → FAIL
    for kw in ('MarginV','竖排','hblur','noise','bloom'):
        assert (kw in docstring) == (kw in executable_code)  # 声明↔实现双向闭合
# M6 负控：在副本 docstring 加一条未实现声明，必须被扫描判 FAIL
```
- 失败信号：`R.refs` FAIL / `R.template` FAIL / `E.xfade_mad` FAIL / `rc=3` STALE / `B.bypass rc=4` / `rc=10` 闸失效。
- 装配器版本化（改必开 v+1，`30-PIPELINE.md` §二.6），签名后不可原地改（20-ASSETS 四步生命周期）。

**④ 放在哪个站拦（出生地）**

- **出生地：前置定稿（P1–P6）→ D6 装配的交接处**，以及 D6 自身。
- 主拦：**G0 `preflight_gate.py chain`**（逐站回执哈希链连贯且全 PASS）+ **D6 出片前绕道扫描 + M3 产物反算**；D9 归档时再验一次链完整。
- 组织层：M5 双签 + 职责分离（调色师/服装师独立 role；自检和装配不能同一人签）。

---

### C7 — 数据角度分布：女主 20 张全右转头却报「数据齐备」

**① 现象**

- `PREFLIGHT-角色定妆-v1.md` §1.1：`ljher_v1` 训练图 `head turned right` **13/15**、`front view` **1/15**；`jman_v4` `a photo of a woman` **29/29**（性别错标）。`ANALYSIS-开场好后面崩-20261206.md` §二：女主训练数据 **20/20 全右转头**。
- 覆盖：`him 3/6`、`her 1/6`（`CAST-LOCK-ANGLE-GATE.md`）；同角色跨板 face_cos 最低 **0.1269**（antelopev2）；跨角色 him↔her **0.3045**（闸 ≤0.30）。
- 后果正是 CEO 观察的「开场几个 jay 写作镜好用，后面就崩了，女主也是」：开场写作镜恰好落在已锁的低头/侧脸角度；换正脸/仰头/侧逆光即超出锚覆盖，模型按先验补脸。
- 数据被当成"**齐备**"（数量到位）而非"**覆盖足够**"（角度到位）——资源清单语义冒充能力语义。

**② 闸的能力边界**

- 训练闸只验**数量 / 有脸 / sha**，不验角度分布；coverage 按"有没有正面一张"算，不按六角每角 ≥4 张。
- SFace 分数回答"像不像"，不回答"角度覆盖够不够"；0.3784 的 CAST-LOCK 实证解决的是锁锚方法，**不替代**六角板。
- 跨底模 LoRA（全 SDXL vs 产线 Krea2，`subsidiaries/cph4/tools/mv_lora_eval.py:88` 已记"架构键无处映射=零效果"）使权重实际不生效——"有权重文件"≠"权重生效"。
- 没有正控：缺"锚板自比 ≥0.95"的验器自检，存在"永远 SAME"式假绿风险。

**③ 根治的机械断言**

```python
# 角度分布闸（P1 前置）：六角 A0–A5 每角 ≥4 张，总 24–32
for img in training_set:
    yaw, pitch = yunet_head_pose(img)
    code = ('A0' if abs(yaw)<15 else 'A1' if -60<yaw<-15 else 'A2' if 15<yaw<60
            else 'A3' if yaw<=-60 else 'A4' if yaw>=60 else 'A5' if abs(pitch) dominant else None)
    assert code is not None and count[code] += 1
assert all(count[c] >= 4 for c in A0..A5)          # 20/20 同角 → A2=20, 其余=0 → FAIL
# 板间自洽 + 正控 + 跨角色
assert sface_plate_self_compare >= 0.95            # 正控：验器没坏
assert min(pairwise_sface(plates[char])) >= 0.45   # 侧脸 ≥0.40
assert max(sface(him_plate, her_plate)) <= 0.30    # 现 0.3045 → FAIL
# caption 污染 / 底模闸（读 safetensors header）
assert 'a photo of a woman' not in him_captions    # 29/29 → FAIL
assert lora_header['base_model'] == production_base  # SDXL vs Krea2 → FAIL
# 每镜角度码（D3 KF / D4 i2v）
assert prompt has angle_code in A0..A5
assert anchor_plate[angle_code] exists
assert sface(shot_face, anchor_plate[angle_code]) >= 0.45
assert sface(shot_face, prev_shot_face) >= 0.40    # 跨镜连续闸（拦"后面崩"）
```
- 底模写死：`production_base ∈ {Krea2, Qwen-Image-2512}` 由制片闸写进 `registry.json`（`{id,version,base_model,trigger,seed,signed_by}`）；未写死前分镜/KF 不开工。
- 数据集修正：女主 bootstrap 六角度 → SFace 筛 ≥0.40 → 入集 → 训第二版；每 200 step 出六角验证，连续两次不达标换源/换底模，**不加步数硬磨**。
- 换 backbone 按 FMR/FNIR 重标阈值后冻结；SFace 与 glintr100 阈值不可互套。

**④ 放在哪个站拦（出生地）**

- **出生地：训练数据集构建时**（D2 资产定稿）+ **P1 角色定妆前置**。
- 主拦：**P1 前置闸**（六角板 6/6 + 板间自洽 + 底模匹配 + caption 清洗）→ **G0 放行证**；**D3 KF** 每镜角度码闸；**D4/D5** 跨镜 face_cos ≥0.40 连续闸，把"后面崩"拦在出生地。
- 门状态已明：`G0 = FAIL`，`CAST-LOCK-ANGLE-GATE.md` §五「六角板补齐 + face_cos 闸实现后才可放行」——不得因 CAST-LOCK 单镜 0.3784 就宣布数据齐备。

---

## 二、统一根治闸总表（一页可执行）

| 案 | 被声称量 | 真正要测的量 | 唯一裁判断言（产物反算） | 固定负例 | 出生地站 |
|---|---|---|---|---|---|
| C1 xfade | ΣD/offset/拓扑 | 可见渐变混合帧 | 锚点 MAD>15 ∧ 过渡 ≥3 帧渐变非尖峰 ∧ 100% 落段界 | 块尾延律同源版本 | D6 装配 |
| C2 灯暗 | 非冻结/SSIM≥0.9 | 灯区亮度下降+人离席 | Y_lamp 降≥8code ∧ 6帧渐暗+前后余晖 ∧ chair ROI nface=0 ∧ 白名单仅片尾 | 静帧+颗粒 | D4 i2v / D5 |
| C3 调色 | 挂档/filter 存在 | 古今双峰+硬尺 | M中位−A中位≥20 ∧ M≥50<5% ∧ A≥50>60% ∧ p1/clip/σ/颊部入带 | 全局降暖版 | P4 前置 / D6 |
| C4 复读 | framemd5 对=0 | 观感重复/冻结 | 12fps mad<0.20 比例=0 ∧ freeze run≤2 ∧ 三层去重 | b66 回环镜 | D5 / D7 |
| C5 D4 四镜 | 亮度/脸/clip | 倒影脸/灯暗语义 | 展柜 ROI nface=1 全程 ∧ LAMP_DARK 过 C2 ∧ 回执 sha 齐 ∧ BLOCKED 继承 | v11_02 / v11_04 | D4 i2v |
| C6 文档落实 | docstring/spec | 可执行产物 | 引用闭包+模板哈希+哈希链+绕道扫描+产物反算 | docstring-only 字法 | 前置→D6 交接 |
| C7 数据齐备 | 样本数量/有权重 | 六角覆盖+权重生效 | A0–A5 每角≥4 ∧ 板间≥0.45 ∧ 跨角色≤0.30 ∧ 底模匹配 ∧ 自比≥0.95 | 20/20 全右转 | 训练构建/P1 |

### 三档落地次序（按投入产出）

1. **立即装（零生成，纯机检，收益最大）**：C1 `assert_xfade_visible`、C4 12fps 统一口径（两闸共用 assert_kind）、C2 白名单禁令 + 灯区 Y 序列、C6 M8 绕道扫描。四项都能在现有成片上离线跑，且直接复现本次七个假绿中的四个。
2. **前置装（需小成本产物）**：C3 `measure_grade` 11/42 点 + `SHOT_GRADE` 逐镜表、C5 D4 逐镜 gate 落盘、C7 六角板 + 角度分布闸。这三项必须**在烧片前**过，事后补测只能止损不能防复发。
3. **机制固化**：M1–M8 写进 `preflight_gate.py` 的 `chain` 模式与 D6 出片前 hook；每闸配正控/负控样本，负例被放行 → `rc=10` 禁用闸；阈值按 `gate-rigor` 六问标定后冻结，换模型/分辨率重标。

### 边界与纪律（不可省略）

- **技术闸 PASS ≠ 作品可交付**：`DIRECTOR-REVIEW-V11.md` 已记导演席失职——"技术数字冒充艺术判断"。本报告只解决"假绿"，不替代十席美学评审与总控终裁。
- **代理片/缩略条只作初筛**：本次 C1/C2 都是代理片看不出、原生帧逐帧才揭穿；所有断言必须在 24fps 原生帧口径上跑。
- **文档 ≠ 实现**：本报告自身也是文档；根治的判据必须落到**可执行断言 + 负控 + 回执**，否则本报告会变成 C6 的又一个实例。
- **口径唯一**：任何新增闸不得引入第三把尺；与既有闸冲突时取严格者并记入仲裁。
- **本轮只读**：未改产线、未生成、未跑产物复算；所有数值为既有正典记录。断言函数为规格，实施时须新建版本化闸脚本并先过正/负控。
- **阈值待标定项**：dHash 汉明阈值（初值 ≤5）、灯区 ΔY（初值 ≥8code）、人形 mask 面积比（初值 0.3）均为初值，须用已签资产按 `gate-rigor` 复测后冻结，不得直接当"标准值"引用。

---

署：技术假绿专项复盘席 ｜ 2026-12-06 ｜ 只读件，未修改任何产线文件、未启动任何生成 ｜ 正本在 git `subsidiaries/cph4/fleet/STONE/`，与 `FULL-POSTMORTEM.md` §二 C1–C7 对应
