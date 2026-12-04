# 本地生图工具（tools/sd）

RTX 3070 8GB 上零成本出资产贴片：768px 一张约 6 秒，批量只加载一次模型（约 4 秒）。
提示词集在 `../../asset.prompts.json`（唯一来源，`test/unit/asset-prompts.mjs` 锁口径）。

## 怎么跑

解释器固定用 `E:\Flux\tools\sd\.venv\Scripts\python.exe`（torch 2.14.1+cu126）。
系统 python 与 conda base 里**没有** CUDA 版 torch，跑错解释器会直接报「看不到 CUDA」。

```bash
cd E:\Flux\world\ugc
set HF_HUB_OFFLINE=1
py=E:\Flux\tools\sd\.venv\Scripts\python.exe

%py% tools\sd\gen.py --batch asset.prompts.json --outdir tmp\sd\r1 --dry-run          # 只看拼出来的提示词
%py% tools\sd\gen.py --batch asset.prompts.json --outdir tmp\sd\r1 --seeds 42,7        # 全量 16 件 × 2 个种子
%py% tools\sd\gen.py --batch asset.prompts.json --outdir tmp\sd\x --only bld-repair-01 --camera "..."   # 换镜头措辞做对照
%py% tools\sd\sheet.py --dir tmp\sd\r1 --out tmp\sd\r1-board.png --cols 4               # 拼对照板
%py% tools\sd\cutout.py --dir tmp\sd\r1                                                # 抠透明底 → r1-cut\
```

每张图的完整参数写进 PNG 的 `parameters` 文本块，批目录下 `manifest.json` 按「同名重生成追加一条」记录。

## 模型（都在 `E:\Flux\tools\sd\models\`，不入库）

| 目录 / 文件 | 来源 | 结论 |
|---|---|---|
| `v1-5-pruned-emaonly.safetensors`（+ `-diffusers\` 本地缓存） | SD1.5 原版 | 不合用：提示词一长就丢风格、出整片场景，构图几乎只由种子决定 |
| `dreamshaper_8.safetensors` | ModelScope `digiplay/DreamShaper_8` | 画质高、风格偏手绘；建筑可出单个物体，人物/道具爱出特写 |
| `yntec-voxel\`（fp16 目录格式） | ModelScope `Yntec/Voxel` | **选用**：独立物体 + 纯色底 + 正面视角最稳；风格是干净的玩具模型质感，不是严格体素 |

下载通道实测：ModelScope 约 10MB/s；`hf-mirror.com` 单连接约 0.2MB/s；torch wheel 走 `mirror.nju.edu.cn` 约 10MB/s。

## 实测结论（2026-12-03）

- 风格词放最前、提示词短（约 100 token）：`voxel art, stylized 3D game asset sprite,` + 主体 + 镜头 + 约束。
- 主体里不写米制尺寸：图像模型不懂「8×8 米」，写进去会画出一块地或街景。
- 俯角：靠措辞多数落在 30–40°，最陡的一组约 50° 且不稳，**到不了严格 56°**——要靠「体素草模深度图 + ControlNet」（队列 M59）。
- 抠底：`cutout.py` 对平色/线性渐变背景可用；径向渐变和发光背景会留白晕或光圈，要换分割模型（M60）。

## 踩过的坑

- Python 3.14 没有 cu121 的 torch（那条线最高 2.5.1）——用 cu126 通道的 2.14.1，装在独立 venv，不动 conda base。
- SD1.5 管线默认把提示词截到 77 个 token；`gen.py` 按 75 个一段分段编码再拼接，并给短的一侧补填充段（管线要求正负向形状一致）。
- fp16 VAE 在部分尺寸下解出纯黑图：VAE 用 fp32，潜变量转 dtype 后自己解码。
- `from_single_file` 每次都要联网核对配置（镜像慢时卡好几分钟）：首次加载后转存成本地 diffusers 目录，之后离线读。
- 模型目录若声明了安全检查器/图像预处理器而没下权重，要传 `feature_extractor=None, image_processor=None`。
