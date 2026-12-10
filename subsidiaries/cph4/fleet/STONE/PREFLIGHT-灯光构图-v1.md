# PREFLIGHT-灯光构图-v1 —《石刻之约》v12 灯光+构图前置定稿

> 性质：只读研究 + 写定稿文档。未改产线脚本、未改 EDL/镜头表、未启动任何生成。
> 立：2026-12-06（Asia/Shanghai）｜席位：灯光/构图前置定稿席｜前置项：CEO 令「灯光+构图前置定稿」。
> 正典：`mv-lighting/SKILL.md`（五槽/一镜一主光/practical 入画/钠灯不校正/halation 有源/光比 2:1·4:1·8–16:1）；`PANEL-灯光-v11.1.md`（A 类硬伤 147–149 / 150–152 / 172–176 / 212–214）；`EXPERT-邝盛意境空镜衔接-20261206.md`（L 光引 / 视线代入 / 负空间）；`ERA-2000s-港台MV-20261206.md`（原版暖橙低调 + 近黑火光，不是青灰；R3 单光源 Δ≥2300K）；`INTENT-词曲本意-爱在西元前-20261206.md` §7（注视链六步 / 现代冷旁观·古代暖想象）；`10-FILM.md` §二 §三（四道闸 / 11 段时间锚）；`V12-SHOTLIST-v1.md`；`EXPERT-风格气质参数.md` §2（L1–L5 灯位）；`40-GATES.md` §三。
> 口径：全文简体；参数级；不写形容词判据（cinematic/dramatic/moody/chiaroscuro 等裸词一律不计分）。

---

## 0. 口径统一（消除双定义，唯一判据）

v11.1 灯光席与 10-FILM/ERA 的色温表有冲突，本件一次性锁定；下表即唯一值，其余文档数字与本表不一致时以本表为准。

| 项 | 锁定值 | 来源 | 被取代的旧值 |
|---|---|---|---|
| 古代火光主光 | **2200K**（带 2000–2200K）不校正 | 10-FILM §二；ERA R3；PANEL F2–F4 | — |
| 现代展柜/冷光主光 | **5400K**（带 5200–5600K） | 10-FILM §二；ERA R3；风格气质 L3 | PANEL F7 的 4000K 冷绿（与 §二 5200–5600K 及「青绿<5%」闸冲突，作废） |
| 书房台灯 | **3000K** 钨丝（40cm 纸罩、距脸 2m） | PANEL F1 | v11.1 实测 3200–3500K |
| 楔形文字自发光板 | **3200K** 钨丝 | PANEL F8（文字墙唯一 practical） | 顶展柜灯（灭） |
| 玻璃对视背景灯箱 | **3800K** 暖白，入画，180° 逆光 | PANEL F10 / E4 | — |
| 天窗（天体） | **5500K** sky，矩形开口入画 | 风格气质 L「天窗」；PANEL F4 | 5500–6500K 上沿 |
| 光比 | 日 **2:1** / 室内单源 **4:1** / 夜外 **8:1–16:1** / 剪影 **≥32:1** | mv-lighting；PANEL §4 | — |
| 黑位 p1 | **7.7–12.8 code**（L=0.299R+0.587G+0.114B，code 0–255，3–5%） | PANEL §0 | v11.1 多数 3.6–7.5（压死）、D8 16.9（抬升） |
| 古今分色 | ΔCCT **≥2300K**；颊部 R−B 中位差 **≥20 code** | 10-FILM §二；ASSEMBLY §四 | — |
| 钠灯 | 本片无钠灯街景；若出现，**2100K 不校正**，禁 `neutral white balance` | PANEL §1 | — |

**冷旁观 ≠ 青灰脸**：现代侧冷只落在背景/表面（5400K 柜灯），肤色颊部 R−B 仍为正（+40~+65 code）；D5 蓝斑 9.3–10.5%、E2 蓝斑 3.1–4.0% 属被禁的「无源青灰」，不是现代侧。ERA 的「暖橙低调 + 近黑火光」由古代侧火光镜承载，现代侧不得整片洗青。

---

## 1. 常量表（闸与主流程共用同一处定义，gate-rigor「唯一判据」）

| 号 | 阈值 | 标定依据 |
|---|---|---|
| K1 | p1 ∈ [7.7, 12.8] code；同场相邻镜 p1 极差 ≤2.0 code；clip(L≥254.5)=0 | PANEL §1 夜戏黑位带 + D8/E1/E3 反例实测 |
| K2 | luma 均值 0.10–0.58；YMAX(p99.9) ≤210 | 40-GATES §三 |
| K3 | 古代颊部 R−B +60~+85 code（R>G>B）；现代 +40~+65 code；warmth_norm(现代,归一) ≤0.08 | 风格气质 §1.1/§2.2；ERA R3 |
| K4 | 古代蓝像素 blue% ≤2.0（焰根自然蓝 ≤0.45 放行），超限须声明天体/画内光源 | PANEL D5/D8/D10/E2 实测 |
| K5 | 光源名词：主光 =1；第二名词只允许 `ambient/reflection` 且标注 −2/−3 档；对称左右双灯 =FAIL | mv-lighting 一镜一主光；PANEL §1 |
| K6 | hot_blobs ≤12(face)/24(light)/40(place) @192×108, t=0.4s；|key_lr| ≥0.06；左右镜像双亮斑（面积比 0.8–1.25、质心对称 ±0.05）=对称双光 FAIL | 40-GATES §三；风格气质 §3；light_audit.py 口径 |
| K7 | catchlight =1/眼；眼 ROI=face bbox 内 x∈[25%,75%],y∈[25%,45%]；V>0.90、4 邻域、面积 4–80px@1344×768；连续镜位移 ≤6px；同场一致率 100% | mv-lighting 验收；风格气质 §3#4 |
| K8 | 视线：[1][2] 视线水平分量同号（均 screen_left 向碑），俯角差 ≤5°；gaze=camera 全片 ≤1、注视链内她=0；300ms 内 key_lr/gaze 左右翻转 =越轴 FAIL | INTENT §7.2；ERA R2；风格气质 §2.2 |
| K9 | face bbox ≥1.5% 画幅（她脸/贴边人形）；≥2%（演唱镜、占 25% 子集）；face+person ≥60% 时长；object ≤20%；27 句 27 脸 | V12-SHOTLIST §注视链；风格气质 §3#5；ERA R1 |
| K10 | 碑文（第三者）占画幅 3–8%，左三分之一/玻璃反射；跨镜位置漂移 ≤3% 画幅；虚焦不可读 | INTENT §7.2/§7.4；EXPERT §2.4 物质接力 |
| K11 | 意境空镜：单镜 ≤3.0s（段界 T/E ≤4.5s 须列 ID）；连续 ≤2 镜且合计 ≤3.0s；全片 14–18%；每镜有 L/subsidiaries/cph4/tools/asset_index.py/T/E/S/W 标签 + link_in/out | EXPERT §2.3/§5.2 |

---

## 2. 全曲光锁表（11 段时间锚 × 现代/古代双档）

### 2.1 光句模板与「一镜一主光」落法

光句字段顺序固定：`SOURCE → DIRECTION → QUALITY → RATIO → KELVIN`，另附「测光点」。每镜写死，不写 `soft light / dramatic angle / warm / moody`。

- 一镜一主光落法：每镜 **1 个** active practical/天体名词入画（或压边 15% 给 halation）；若需第二名词，只允许 `reflection/ambient` 并标 −2/−3 档，禁 fill fixture；测光点每镜唯一；catchlight 位置随该唯一主光，跨镜不换侧。
- 古今切换：切点落词首；古今不交叉溶解；同场内色温不渐变。
- halation：仅当入画光源（台灯罩/火焰/天窗/字板/灯箱）或压边 15% 时写，同句给过曝理由；无源 glow/bloom 不写。

### 2.2 11 段锁表

| 段 | 时窗(s) | 侧 | SOURCE | DIRECTION（相机相对） | QUALITY（尺寸+距离） | RATIO | KELVIN | 测光点（写死） |
|---|---|---|---|---|---|---|---|---|
| 1 前奏 | 0.00–31.14 | 现（主） | `one in-frame case spot practical` | 45° screen right, above eye | 15cm narrow beam, 1.5m | 4:1 | 5400K | `exposed for the stele face, the hall three stops under` |
| 1 前奏 | 0.00–31.14 | 古（≤1s W 纹理） | `one off-frame torch grazing` | 45° screen right grazing | 1.5m torch stand, 1.5m from sand | 8:1 | 2100K | `exposed for the sand shadow, night four stops under` |
| 2 主歌1 | 31.14–61.98 | 古（王与刻痕） | `one in-frame oil torch` | 45° screen right | 1.5m stand, 1.5m from stone | 8:1 | 2200K | `exposed for the hand and carving, the wall three stops under` |
| 2 主歌1 | 31.14–61.98 | 现（注视链[1][2]） | `one in-frame vitrine strip practical` | 60° screen right, above head | 15cm strip, 1.5m | 4:1 | 5400K | `exposed for her face, the hall two stops under` |
| 3 预副歌1 | 61.98–77.34 | 古（文字墙·火光） | `one in-frame torch grazing the wall` | 45° screen right grazing | 20cm flame, 1.5m | 8:1 | 2200K | `exposed for the wall and flame, the night four stops under` |
| 3 预副歌1 | 61.98–77.34 | 现（[3]三者叠） | `one in-frame vitrine strip practical` | 60° screen right | 15cm strip, 1.5m | 4:1 | 5400K | `exposed for her side face first touched by light, the hall two stops under` |
| 4 副歌1 | 77.34–108.22 | 古（刻·埋 阶梯1·手） | `one in-frame oil torch` | 45° screen right | 1.5m stand, 1.5m from stone | 8:1 | 2200K | `exposed for the hand and stone, the wall three stops under` |
| 4 副歌1 | 77.34–108.22 | 现（SING1） | `one in-frame vitrine practical` | 60° screen right, above head | 15cm strip, 1.5m | 4:1 | 5400K | `exposed for his face, the hall two stops under` |
| 5 主歌2 | 108.22–126.32 | 现（她转身·神像） | `one in-frame vitrine practical` | 60° screen right | 15cm strip, 1.5m | 4:1 | 5400K | `exposed for her face, the aisle two stops under` |
| 6 预副歌2 | 126.32–141.76 | 古（金字墙·递缩） | `one in-frame torch grazing along the wall` | 45° screen right grazing | 20cm flame, 1.5m | 8:1 | 2200K | `exposed for the wall, the night four stops under` |
| 7 副歌2 | 141.76–172.50 | 古（刷土·水·女神 阶梯2·沙） | `one in-frame oil torch` | 45° screen right only | 1.5m stand, 1.5m from stone | 8:1 | 2200K | `exposed for the revealed mark and hand, the wall three stops under` |
| 7 尾 172.00–172.50 | 172.00–172.50 | 古（D12 头） | `one in-frame torch, screen right only` | 45° screen right | 20cm flame, 1.5m | 8:1 | 2200K | `exposed for his profile, the far wall three stops under` |
| 8 桥段 | 172.50–187.26 | 现（[4]视线落空） | `one warm backlit panel in frame` | 180° behind | panel 1.2m, 2m behind face | ≥32:1 剪影（见脸则 4:1） | 3800K | `exposed for the panel, his face held as silhouette` |
| 9 副歌3 | 187.26–205.10 | 现（[5]重演·她走回 / SING3） | `one in-frame vitrine practical` | 60° screen right | 15cm strip, 1.5m | 4:1 | 5400K | `exposed for her face, the hall two stops under` |
| 9 副歌3 | 187.26–205.10 | 古（重演对位·刻字人抬眼） | `one in-frame oil torch` | 45° screen right | 1.5m stand, 1.5m | 8:1 | 2200K | `exposed for his lifted eyes, the wall three stops under` |
| 10 副歌4 | 205.10–219.84 | 现（风化·灯暗 回环锚B / 212–214） | `one 40cm paper-shaded tungsten desk bulb` | 45° screen right | 40cm paper shade, 2m from face | 4:1 | 3000K | `exposed for his face, the desk two stops under` |
| 11 尾声 | 219.84–234.25 | 现（[6]尾奏·字留人走） | `one in-frame case spot practical` | 45° screen right, receding | 15cm narrow beam, 1.5m | 4:1 | 5400K | `exposed for the stele, the hall three stops under` |

**重演闸（段 9）**：古今两镜同机位同构图（SSIM ≥0.9），只换 SOURCE/KELVIN 两槽（5400K ↔ 2200K，Δ=3200K ≥2300K）；其余方位、距离、测光点逐字复用。人换/光换，观众须认出「这是刚才那次」。

**演唱镜（SING1–4）**：全部归现代侧 5400K（叙述者「我」=现代旁观），face bbox ≥2%、时长 ≥1.5s、gaze≠camera。原版暖橙演唱特写给古代侧火光镜承载，不迁移到叙述者脸；此为本件对 ERA 与 INTENT 冲突的显式裁决。

### 2.3 v11.1 灯光 A 类硬伤逐条修法

| # | 时间 | v11.1 判词 | 修法（参数级） | 落段 |
|---|---|---|---|---|
| A1 | **147–149s** | 无归属 5500–6500K 冷主光压过火光（blue%=9.3–10.5），等效 6500K 人工冷源，缺 SOURCE/KELVIN | 灭冷主光。只留画面右一支火把 2200K、相机右 45°、距石壁 1.5m；石壁测光、脸/手吃反射；8:1（夜外）；halation 只由入画焰尖给出。若剧情必留冷，只能写天体月光并给画内月/窗依据，且不得压过火把 | 7 副歌2 |
| A2 | **150–152s** | ≥4 火把、左右对称双光，面侧 L/R 115.7/145.9 双侧受光 | 收成 1 源：保留画面**右**一支火把 2200K，其余熄灭或压至 −3 档（≤8:1 以下，不成夹光）；侧脸测光，高光侧统一画面右 | 7 副歌2 |
| A3 | **172–176s** | 左右火把对称双光 | 172.00–172.50 同 A2 收右单火把；**172.50–176.00 归桥段现代侧**：删除全部火把，改单盏入画背景灯箱 3800K、180° 逆光、≥32:1 剪影。对称火光由重新分段消除，不是靠减支数 | 7尾/8 桥段 |
| A4 | **212–214.5s** | 冷蓝投影=第二无源光源（等效 6500K 冷填，blue%=3.1–4.0）、黑位与 E1/E3 不一致 | 删除冷蓝投影。只留右上入画台灯 3000K、40cm 纸罩、距脸 2m、4:1；`exposed for his face, the desk two stops under`；215–216s 渐暗 p1 连续落在 7.7–12.8 code，禁从 6.2% 跳到 1.6% | 10 副歌4 |
| A5（附加 A 类） | 77–79 / 97–99 / 182–186s | 天窗 + 双列火盆，多源对称光阵 | 双列火盆改单侧一列（画面右），对侧熄灭/余烬；天窗保留为唯一天体顶光；光源名词=2（天窗 + 单火盆），8:1–16:1；天窗开口入画给 halation | 1/4/7 全景镜 |

---

## 3. 构图规范

### 3.1 各段景别 / 机位 / 银幕方向

银幕方向基线：**screen_left = 碑/古代注视方向；screen_right = 主 practical 方位**。所有机位 stay on the aisle/public side of the glass（180° 线一侧），不跨轴。景别码：ELS 大远景 / LS 全景 / MS 中景 / MCU 中近景 / CU 特写 / ECU 大特写。

| 段 | 景别（主） | 机位 | 银幕方向 / 视线匹配规则 |
|---|---|---|---|
| 1 前奏 | ECU→LS（单灯/反光） | 平视 1.55m，机位固定；导光先到、人后入 | 光池质心 screen_right；回环锚 A（0:02 灯亮）机位与句 24 灯暗逐帧同构图 |
| 2 主歌1 | MCU/CU（[1][2]）+ ECU（刻痕） | [1] 他肩后 1.60m、50mm；[2] 轴线同侧移机 1.55m | [1] 她视线 screen_left 向碑、俯角 8–12°；[2] 他视线 screen_left 向她，俯角差 ≤5°；不跨轴 |
| 3 预副歌1 | CU（她侧脸）+ W 空镜 | 平视 1.55m；空镜机位贴墙 | 光引：前镜柜灯区质心 → 空镜位移 ≤10% 画幅 → 后镜人从光斑位入画 |
| 4 副歌1 | CU（SING1）+ ECU（手/凿） | 演唱 85mm CU，非 gaze=camera；手部 ECU 俯 30° | 凿的运动出画方向 = 入画方向夹角 ≤30°；切在词首前 2 帧 |
| 5 主歌2 | MS→CU（她转身、神像局部） | 平视 1.55m；人群虚焦 | 她向 screen_left 转，主光高光侧不变；神像只给局部，不给全景 |
| 6 预副歌2 | CU（虚焦刻痕→她抬眼） | 平视 1.55m | 物→人转场；字不可读；镜长递缩 3→2→1.5s |
| 7 副歌2 | MCU（火把）+ ECU（拂尘/刻痕） | 1.55m；火把压画面右 | 拂尘露出同一道刻痕 → 玻璃上她指尖同位（位置偏差 ≤3% 画幅）；火把不在左 |
| 8 桥段 | MS/LS（她走开、玻璃倒影） | 平视 1.55m，全片最慢 | 视线落空：她出画 screen_left，玻璃只剩他倒影 + 碑；不拍哭脸；灯箱逆光 180° |
| 9 副歌3 | CU（SING3）+ MS（[5]重演） | 与段 2 [1][2] 同机位同构图 | 重演：同构图、人换光换（5400K↔2200K）；她走回方向 = 段 2 走出方向反向但仍在同侧轴 |
| 10 副歌4 | CU（SING4）+ CU（手贴玻璃） | 45° screen right 台灯，平视 1.55m | 手贴玻璃位置与古代刻痕重合；灯暗不作终结，L 光引保留「字还在」 |
| 11 尾声 | CU（眼神）→LS（实拍光退） | 平视 1.55m，末镜同段 1 机位 | 光从 screen_right 退走；她微侧头不回头、不 gaze=camera；情绪落眼神，不停署名 |

### 3.2 注视链 [1][2] 反打：同一空间 + 视线匹配

这是受众席首要缺口（PANEL-受众盲评 §2「全片没有她看碑、他看她的视线匹配或反打」）。定稿规则如下，全部可查：

1. **空间轴**：展柜空间定一条轴 = 碑心 → 她眼 → 他，碑在 **screen_left 三分之一**（x≈0.18–0.25 画幅），她在 x≈0.50–0.60，他在 x≈0.75–0.85 或肩后。所有机位在该轴的 **aisle/public side**，不跨到碑的另一侧。
2. **镜 [1] 她看碑**：相机在他肩后（x≈0.70）、眼高 1.60m、50mm；她 ¾ 侧脸/背侧；视线矢量由眼指向碑（screen_left、俯角 8–12°），eyeline 出画左；碑在左三分之一或玻璃反射内（K10）。
3. **镜 [2] 我看她（反打）**：相机 **留在同侧**，沿轴平移到 x≈0.30（仍在 public side），拍他的 face 望向 screen_left（朝她/碑方向）；她的背/侧或玻璃反射入他镜前景，证明同一空间。他的 eyeline 俯角与 [1] 差 ≤5°（K8）。**不是 180° 越轴反打**。
4. **视线禁止项**：她 gaze=camera =0（「她不知道」）；他 gaze=camera 在注视链内 =0，全片允许 ≤1 且不得落在此链；两镜不得各自出神无焦点。
5. **光随视线锁**：两镜共用同一盏 5400K 柜灯、同侧 screen_right 60°、同一测光点 → 高光侧与 catchlight 位置跨镜一致（K5/K7）；反打不得换光侧，否则判越轴。
6. **玻璃三者叠（[3]）**：玻璃只反物（碑/灯带）不反脸（玻璃反脸=0）；她在玻璃前、他侧后，碑反射在左三分之一；对应 v11.1 复验 PASS 的 40.83–46.04s 清倒影镜（ASSEMBLY §基线）。

### 3.3 碑文作为第三者的构图位置

- 在场镜：[1][2][3][5] 及段 11 尾镜，碑必须在画面内——实体占 x≈0.18–0.25 左三分之一，或玻璃反射内；占画幅 **3–8%**（K10）。
- 不在中央、不作主体；跨镜位置漂移 ≤3% 画幅（物质接力）；始终虚焦不可读（INTENT §7.5），禁清晰可读伪字。
- 视线几何：她的眼线延长线必须落到碑的 bbox 内；[2] 中他的眼线延长线先落到她、再延伸到碑，构成三点一线。

### 3.4 港台 MV 导演法意境空镜：负空间 + 人物贴边（可读下限）

- 负空间：留白 ≥60% 画幅；主体为光/影/火/空位，人不在但「刚在/将到」；类型码限 L/subsidiaries/cph4/tools/asset_index.py/T/E/S/W，per EXPERT §2.2。
- 人物贴边的两类：
  - **纯空位**（subject=none）：无人；不承担 face 闸；必须有 link_in/link_out 与母题归属（A/B/C/D/E），时长 0.8–3.0s（段界 T/E ≤4.5s 须列 ID）。
  - **贴边人形**（subject=person）：人贴画面左/右缘（x∈[0.10,0.22] 或 [0.78,0.90]），身体 10–18% 画幅高，**face bbox ≥1.5% 画幅（1344×768 下 ≥145×105px）**——这是「不能人太小看不清」的硬下限，低于此判废（K9）。
- 密度闸：连续 ≤2 镜且合计 ≤3.0s；全片 14–18%；夹在人物镜之间换气，不替代脸镜（K11）。冲突时按 R01：删空镜，不缩脸镜。
- L 光引衔接：光源区质心跨镜位移 ≤10% 画幅；亮度比前镜末帧 0.8–1.3 倍；后镜人从光斑位置入画。

---

## 4. 机械闸（可跑判据）

统一取帧口径：`ffmpeg -v error -ss 0.4 -i <FILM> -frames:v 1 -f rawvideo -pix_fmt rgb24 -s 1344x768 -`；light_audit 口径 192×108 / t=0.4s。所有阈值只在 §1 定义一次。

### 4.1 灯光闸

| 闸 | 断言 | 可跑判据 |
|---|---|---|
| L-A | 光源数 ≤1（K5） | 静态：EDL `light` 字段正则计数 active 名词 {torch, lamp, vitrine, skylight, panel, moon}，主光=1；出现 `left` 与 `right` 同时修饰灯具 → FAIL。像素：hot_blobs ≤12/24/40；左右两半各 ≥1 个亮斑且面积比 0.8–1.25、质心关于 x=0.5 对称 ±0.05 → 对称双光 FAIL（K6） |
| L-B | 色温带（K3/K4） | 颊部 ROI=bbox 内中央 40%×[25%,55%] 高度：古代 R−B∈[60,85] code 且 R>G>B；现代 R−B∈[40,65]、warmth_norm ≤0.08、青绿(H140–200°,S>0.1)占比 <5%；古今 R−B 中位差 ≥20 code。古代 blue%=mean(B>1.12R & B>1.05G & L>50) ≤2%（>2% 且无天体/入画光源声明 → FAIL，直接抓 D5/E2） |
| L-C | 亮度 p1（K1/K2） | 逐镜取 t=0.4s（或每 1s 抽样）：`L=.299R+.587G+.114B; p1=np.percentile(L,1); p999=np.percentile(L,99.9); clip=(L>=254.5).mean()`；断言 p1∈[7.7,12.8]、p999≤210、clip=0、luma∈[0.10,0.58]；同场相邻镜 p1 极差 ≤2.0 code |
| L-D | catchlight ≤1（K7） | face bbox → 眼 ROI x∈[25%,75%],y∈[25%,45%]；4 邻域 V>0.90、面积 4–80px@1344×768 连通域计数 =1；连续镜质心位移 ≤6px；同场一致率 100%。**方向一致性只能人眼判，不伪自动化**（能力边界） |
| L-E | halation 有源 | EDL `light` 字段须含入画光源词 {shade, flame, skylight, panel} 或 `edge15%`，且同句有过曝理由；无源 `glow/bloom/halation` 词 → FAIL |
| L-F | 五槽完整 | 每镜 `light` 字段须含：角度数 + `screen left/right/above/behind`、K 值、光比数字、尺寸(cm/m) + 距离(m)、`exposed for` 测光点；缺任一槽 → 退稿（mv-lighting 硬尺） |

命令行（L-C/L-B 可合跑）：
```
ffmpeg -v error -ss 0.4 -i FILM -frames:v 1 -f rawvideo -pix_fmt rgb24 -s 1344x768 - | python -c "import sys,numpy as np; a=np.frombuffer(sys.stdin.buffer.read(),np.uint8).reshape(-1,1344,3).astype(float); L=.299*a[:,:,0]+.587*a[:,:,1]+.114*a[:,:,2]; print('p1',round(np.percentile(L,1),2),'p999',round(np.percentile(L,99.9),1),'clip',round((L>=254.5).mean(),5),'blue%',round(100*((a[:,:,2]>1.12*a[:,:,0])&(a[:,:,2]>1.05*a[:,:,1])&(L>50)).mean(),2))"
```
`light_audit.py`（hot_blobs/key_lr/warmth）与 `face_audit.py`（insightface antelopev2 bbox）现有脚本硬编码 v5 路径；本次只读不改工具，v12 复跑须由装配席重新指向 v12 EDL（见 §5 缺口 G4）。

### 4.2 构图闸

| 闸 | 断言 | 可跑判据 |
|---|---|---|
| C-A | 视线匹配（K8） | EDL `gaze` ∈{screen_left,screen_right,camera,down,stele}；注视链 [1][2] 水平分量同号（screen_left）且俯角差 ≤5°；`gaze=camera` 全片计数 ≤1、链内她=0；碑 bbox 与她眼线延长线相交 |
| C-B | 银幕方向（K8） | 同场相邻镜：gaze 左右符号不翻转（无轴切标记则 FAIL）；key_lr 符号 300ms 内不翻转（越轴）；运动出画/入画方向夹角 ≤30°（match-on-action）；`axis_side` 字段同场恒定 |
| C-C | face bbox 占比（K9） | face_audit.py 取每镜中间帧 bbox：她脸/贴边人形 ≥1.5% 画幅；演唱镜 ≥2% 且时长 ≥1.5s；face+person 帧 ≥60% 时长、object ≤20%；27 句 27 脸覆盖；低于下限镜重烧，不靠调色救 |
| C-D | 碑文第三者（K10） | [1][2][3][5]/尾镜：碑 bbox 面积 3–8% 画幅、x∈[0.18,0.25] 或玻璃反射；跨镜质心漂移 ≤3% 画幅；虚焦（bbox 内 Laplacian 低于清晰阈值）；缺碑镜 FAIL |
| C-E | 空镜密度（K11） | EDL subject 序列：连续 none/person 空镜 ≤2 且合计 ≤3.0s；空镜总长/234.25 ∈[0.14,0.18]；每空镜 `empty_type`∈{L,M,T,E,S,W} 且 link_in/link_out 非空 |

### 4.3 闸的六问（gate-rigor 自检）

1. **标定依据**：K1–K11 全部指到 PANEL-灯光 v11.1 实帧（D5 blue%=9.3–10.5、D8 p1=16.9、E3 p1=4.1）、ERA R1–R6 原版抽帧、风格气质 L1–L5 / §3、40-GATES §三；无「拍脑袋」阈值。
2. **负控/反例**：v11.1 即现成反例集——A1(D5 冷源)、A2/A3(D6/D12 对称)、A4(E2 蓝投影)、D8(无源补光)、C6/D13(多源) 必须被 L-A/L-B/L-C 判红；本机尚未跑 v12 反例回归（缺口 G5）。
3. **能力边界**：眼神方向一致性、表演「她不知道」、clean match-cut 的观感——只能人眼判，闸只给亮斑数/位移/重合度；`warmth_norm` 0–1 归一 vs 0–255 code 两读未统一前，只用 R−B code 作判决、归一值仅记录。
4. **唯一判据**：全部阈值集中在 §1 常量表；L-A~F / C-A~E 只引用不重定义。
5. **失效条件**：剪影镜（≥32:1）免 p1 带但须 clip=0 且声明入画灯箱；日外景用 2:1 不用 8:1；`scene=museum` 不得含 torchlit/godray（40-GATES ④）；subject=none 空镜免 face 闸；玻璃反射镜免 catchlight 计数。
6. **验证记录**：K1/K4 的正反数值已在 PANEL-灯光 v11.1 §1–§3 落表（正：A/B/C 火把镜；负：D5/D6/D8/D12/E2）；v12 复测数字待装配席回填（缺口 G5）。

---

## 5. VERDICT 与缺口

**VERDICT：参数层 PREFLIGHT-LOCK = PASS（本件可定稿为 v12 灯光+构图前置基准）；成片层 = REVISE / 不可定稿。**

可定稿：11 段光锁表（含五槽+相机相对方位+K+光比+灯具尺寸距离+测光点）、古今双档与重演闸、v11.1 A 类五条修法、构图规范（注视链反打几何、碑文第三者、港台 MV 导演空镜可读下限）、L/C 机械闸判据。此件即前置定稿，可直接作为 v12 烧镜提示词的 light/composition 字段来源。

不可定稿的缺口（按阻塞度）：

| 号 | 缺口 | 阻塞对象 | 需谁补 |
|---|---|---|---|
| G1 | v12 成片未装配；SING1–4 / GAZE_HER / GAZE_HIM / TOUCH_HAND / WIDE_MUSEUM 仍在烧制（V12-SHOTLIST） | 成片层 PASS | 生成/装配席 |
| G2 | 无 v12 EDL：PANEL-MECHANICAL R-04/07/08 缺 EDL FAIL；L-A/L-E/L-F/C-A/C-B/C-D/C-E 静态断言无输入 | 全部静态闸 | 装配席出 EDL（含 light/gaze/axis_side/empty_type/link_in/out 字段） |
| G3 | v11.1 A 类五镜（147–149 / 150–152 / 172–176 / 212–214 / 天窗双火盆）尚未重烧复测 | 成片层 PASS | 生成席，按 §2.3 修法 |
| G4 | `light_audit.py` / `face_audit.py` 硬编码 v5 路径；v12 无法直接跑 | L-A/C-C 自动闸 | 工具席（本件不改产线） |
| G5 | 阈值反例回归未跑：v12 正反样例的 p1/blue%/hot_blobs/catchlight 数字未回填（gate-rigor 第 2/6 问） | 闸生效 | 装配 + 机械席 |
| G6 | 调色联签未落：PANEL-调色记全片降暖 10–22 code，可能把 2200K 火光拉向 ≥2800K，触「火光不校正」 | §0 色温闸 | 灯光席 + 调色席联签后定稿（承 PANEL-灯光 §5 交叉提示） |
| G7 | 演唱镜归现代侧 5400K 与 ERA 原版暖橙演唱特写有意料冲突；本件按 INTENT「现代冷旁观」裁决，需导演席背书 | 立意-光色一致性 | 导演席终审 |

**过闸条件**：G1–G6 关闭后，重抽 147–149 / 150–152 / 172–176 / 212–214 / 天窗全景五点，复测 blue% 回落 ≤2%、p1 落 7.7–12.8 code、每镜光源名词=1 且含 practical/天体、catchlight=1、注视链 [1][2] 视线同号且碑在画，再由本席复审成片层。仅调色不收源，维持 REVISE。

> 交叉提示（非本席裁决）：G6 若把 R−B 拉出古代 +60~+85 code 带，K3/K4 与「火光不校正」同时失效；灯光与调色须就 §2.3 A1–A4 联签后再交付导演席。
