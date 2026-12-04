# 本地产线寻优闭环（怎么把本地水平拉上去）

> CEO 2026-12-03 三条令：①不靠一次堆量，靠不断换提示词 / 模型 / 节点 / 参数，测出最优版本，不断复盘总结；
> ②出来的必须背景干净、直接能用；③UGC 工具、体素工具、本地产图必须是一条线。

## 一、一条线长什么样

```
体素草模 ──G-buffer──▶ 深度 / 朝向 / 遮罩 ──ControlNet──▶ AI 上皮 ──分割抠底──▶ 干净底 + 质检分
   ▲                                                                        │
   └──────────── 草模不够好就回去改草模 ◀── 复盘 ◀── 对照板 + 指标 ◀──────────┘
```

每一步都有工具，都能单独重跑：

| 步 | 工具 | 产物 |
|---|---|---|
| 草模 | `tools/voxel-models.mjs` | 体素几何 |
| 机位 / 距离 / 多通道 | `tools/voxel-gbuffer.mjs --pitch 60 --pxm 96 --tile 12` | 颜色占位、预览、深度、法线、遮罩、世界原点映射 |
| 上皮 | `tools/sd/gen.py`（`--control-dir` / `--lora` / `--ti`） | 768px 或 1152px 贴片 + manifest |
| 干净底 | `tools/sd/matt.py` | 透明底 RGBA + `qc.json` |
| 对照板 | `tools/sd/sheet.py` | 一张图看全组 |
| 复盘 | `work/sd-lab/LEDGER.md` + `recipes.json` | 结论与当前最优配方 |

## 二、一轮实验怎么跑

1. **一次只换一个变量**：提示词措辞 / 底模 / LoRA / 负面嵌入 / ControlNet 强度 / 步数 / 采样器 …
2. **固定种子**（默认 42、7），2–3 个代表性主体，每组 4–6 张——够比，不浪费。
3. **跑客观分**（`matt.py`）：

| 指标 | 含义 | 合格线 |
|---|---|---|
| border_clean | 四边是否干净（物体不贴边、背景抠净） | ≥ 0.995 |
| components | 是不是单个物体 | = 1 |
| largest_ratio | 最大块占前景比例 | ≥ 0.98 |
| iou_ref | 与体素草模遮罩的贴合度（用了 ControlNet 才有） | ≥ 0.80 |

4. **人眼评分**（导演席，1–5 分，写进台账）：形准、风格、干净、可直接用。四项都 ≥ 4 才算候选。
5. **复盘一行**：换了什么 → 指标怎么变 → 采用 / 否决 → 一句话经验。
6. **沉淀**：采用的做法写回 `asset.prompts.json` 与 `recipes.json`，并把经验升成单测锁死
   （例：`no color cast` 会让一半资产变灰，已锁进 `test/unit/asset-prompts.mjs`）。

```bash
cd E:\Flux\world\ugc
set HF_HUB_OFFLINE=1
py=E:\Flux\tools\sd\.venv\Scripts\python.exe
node tools\voxel-gbuffer.mjs --out tmp\sd\gb\ctl --pitch 60 --pxm 48 --tile 12 --passes depth,mask --models shop-01
%py% tools\sd\gen.py --batch asset.prompts.json --size 576 --only bld-shop-02 --seeds 42,7 ^
      --control-dir tmp\sd\gb\ctl --control-strength 0.9 --outdir tmp\sd\lab\e1
%py% tools\sd\matt.py --dir tmp\sd\lab\e1 --manifest tmp\sd\lab\e1\manifest.json
%py% tools\sd\sheet.py --dir tmp\sd\lab\e1-cut --out tmp\sd\lab\e1-board.png --cols 4
```

## 三、和 UGC 工具怎么接

编辑器里加一个「AI 皮肤」动作：玩家或策划摆好体素草模 → 出深度图 → 按当前最优配方本地生成 →
遮罩直接取草模（像素级对齐，不靠猜）→ 回填到资产面板。玩家造的东西和官方资产走同一条线、同一套机位，
这也是「UGC 工具同时是官方程序化生成底座」的落点。

## 四、已沉淀的经验（持续追加，详表见 work/sd-lab/LEDGER.md）

- 风格词放最前、提示词要短；基础版 SD1.5 不合用，选 Yntec/Voxel。
- 不能写 `no warm or cool color cast`：模型理解成黑白灰。
- 地面走平铺纹理模板，道具 / 人物走独立镜头措辞。
- 靠措辞压俯角最陡只到约 50° 且不稳；严格 60° 要靠体素草模 + ControlNet。
- 颜色差抠底对径向渐变 / 发光背景会留边；改用分割模型。
