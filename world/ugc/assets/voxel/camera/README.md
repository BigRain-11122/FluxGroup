# 相机俯角对照图（M38）

同一批 8 件体素模型（`tools/voxel-models.mjs` 的 `MODELS`），同一 yaw（-12°），
只改俯角各出一张 sheet：

| 文件 | pitch | 用途 |
|---|---|---|
| `sheet-56.png` | 56° | 主视角（SC2 初始档 / War3 源码值，`CAMERA-PARAMS-RESEARCH-v1` §二/§三） |
| `sheet-40.png` | 40° | 近档（SC2 `Distance 18` 档），只在拉近看细节时用 |
| `camera-sheets.json` | — | 两张图的尺寸 / sha256 / 墨量 / 件序，以及本次决策（main 56 / near 40） |

## 重出

```bash
node tools/camera-sheet.mjs                 # 默认 assets/voxel/camera，单格 256
node tools/camera-sheet.mjs --size 512      # 更大单格（文件也更大）
node tools/camera-sheet.mjs --out tmp/cam   # 出到别的目录做临时试验
```

落盘幂等：内容没变不重写；`camera-sheets.json` 记录 sha256，`verifySheets()` 回读对账，
图与 manifest 不一致（例如改了体素形状没重出图）时自检直接判红。

## 口径

- 几何只来自 `tools/voxel-models.mjs`，本目录不出手填尺寸。
- 投影 / 光栅 / PNG 编码来自 `tools/voxel-render.mjs`，与图集出图（`tools/render-voxel.mjs`）同源，
  两张 sheet 之间只允许「pitch 不同」这一个变量。
- 决策行：`work/loop/PROCESS-LEDGER.md` R46。
