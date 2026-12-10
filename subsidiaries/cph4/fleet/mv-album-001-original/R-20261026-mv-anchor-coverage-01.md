# R-20261026-mv-anchor-coverage-01 · 《Jay》曲库锚点四面覆盖体检 + 补货需求单

- 体检窗口：2026-10-26 23:5x（bm-b 复机后首轮·纯 CPU 零额度）
- 对象：`subsidiaries/cph4/fleet/mv-album-001-jay/anchors/` 全部 JSON/文本件（实测计数，非估计）
- 四面定义：`words`（whisper 词级锚）→ `calibrated`（行级时间窗校正）→ `beats`（madmom 拍点/下拍）→ `shotgrid`（词窗×拍点→镜头网格）

## 一、覆盖矩阵（实测）

| 曲目 | words | calibrated | beats | shotgrid | 判定 |
|---|---|---|---|---|---|
| 初见的她 | ✓ | ✓ | ✓ | ✓ | **四面齐** |
| 安静 | ✓ | ✓ | ✓ | ✓ | **四面齐** |
| 开不了口 | ✓ | ✓ | ✓ | ✓ | **四面齐** |
| 星夜晴朗 | ✓ | ✓ | ✓ | ✓ | **四面齐** |
| 朴素的爱 | ✓ | ✓ | ✓ | ✓ | **四面齐** |
| 风之回旋 | ✓ | ✓ | ✓ | ✓ | **四面齐** |
| 雨后初晴 | ✓ | — | ✓ | — | 缺 calibrated / shotgrid |
| 斗牛 | ✓ | ✓ | — | — | 缺 beats → 连带缺 shotgrid |
| 黑色幽默 | ✓ | ✓ | — | — | 缺 beats → 连带缺 shotgrid |
| 伊斯坦堡 | ✓ | — | — | — | 仅词面 |
| 印第安老斑鸠 | ✓ | — | — | — | 仅词面 |
| 反方向的钟 | ✓ | — | — | — | 仅词面 |
| 娘子 | ✓ | — | — | — | 仅词面 |
| 完美主义 | ✓ | — | — | — | 仅词面 |
| anjing / jiandanan / kaibuliaokou | — | — | — | — | 英文别名 base 件（与中文名同曲·非独立曲目） |

统计：**四面齐 6 曲 / 部分覆盖 8 曲 / 别名残留 3 组**。

## 二、缺口分级

**A 级（可本机自修，零物理件）**
1. `晴天`：补齐 calibrated + shotgrid（words+beats 已在位，跑 `anchor_shotgrid.py` 即可，无需音频重分析）。
2. 五曲「仅词面」（伊斯坦堡/印第安老斑鸠/反方向的钟/娘子/完美主义）：补齐 calibrated 需要先补 beats。

**B 级（缺音频源=物理件阻塞）**
- `斗牛`/`黑色幽默`/五曲仅词面 = 共 **7 曲缺 beats**，而 beats 需 madmom 对原始音频分析。
- **本机实测：`subsidiaries/media/` 与 `archive/` 下均无《Jay》专辑 mp3/wav/flac**（全盘按曲名检索零命中）。此前 beats 文件由较早窗口在音频在位时产出，音频源现已不在本机盘面。
- 补货需求单（CEO 物理件面）：**《Jay》专辑音频 7 曲**（斗牛/黑色幽默/伊斯坦堡/印第安老斑鸠/反方向的钟/娘子/完美主义）落在任一约定路径即可（建议 `C:\Fluxgroup\FluxGroup\subsidiaries\media\MUSIC\jay\`）；到位后本机单轮可全自动完成 beats → shotgrid 全链。

## 三、对 MV 产线的直接影响

- 四面齐的 6 曲 = 可直接进 KF/i2v 排产（星夜晴朗/初见的她已有成品谱系，风之回旋 v3 立意案 10-25 在案）。
- 8 曲部分覆盖 = **不可进 i2v 终版排产**（缺 shotgrid 即无镜头网格，切点无锚），只可做立意/剧本层工作。
- 结论：MV 曲库产能瓶颈当前不在 GPU，在**音频源物理件**。

## 四、请 bm-a 转呈 CEO 的两行

1. 需补《Jay》7 曲音频（斗牛/黑色幽默/伊斯坦堡/印第安老斑鸠/反方向的钟/娘子/完美主义）到本机。
2. 音频到位不阻塞其他曲目排产；本机随时可接「四面齐 6 曲」的 KF/装配派工。

## 五、勘误（同日实测·修正 §二 A 级一行）

初判「雨后初晴可本机自修（跑 anchor_shotgrid.py 即可）」**不成立**，实测两连证据：

1. `lyric_calibration.py 晴天` → `MISS lyrics '晴天'`：校准脚本输入是 **官方词面** `lyrics/晴天.txt`（或 .lrc），不是 whisper 词面。
2. `晴天-words.json` 的 8 行文本为 whisper 误听产物（与真实歌词不符），`anchor_shotgrid.py` 因此把雨后初晴列为 `missing: calibrated=false`，只生成 6 曲 shotgrid。

修正后缺口分级：

- **A 级（本机可自修）= 空**（雨后初晴并非可自修，前提件缺失）。
- **B 级（物理/数据件阻塞）= 8 曲**：7 曲缺音频（→beats）+ 雨后初晴缺官方歌词（→calibrated）。

补货单因此追加一行：《雨后初晴》官方歌词文本（或 .lrc）落 `subsidiaries/cph4/fleet/mv-album-001-jay/lyrics/晴天.txt` 即可，无需音频。