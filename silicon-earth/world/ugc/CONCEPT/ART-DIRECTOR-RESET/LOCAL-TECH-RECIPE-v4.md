# 本地技术配方 v4：从「干净设备」到「赛博未来废土科技 · 细节密度」

> 2026-12-06（Asia/Shanghai）· **本轮只写本文件**；未安装节点/模型、未改脚本、未跑生成、未改任何其他文件。
> 适用对象：本地 ComfyUI 单体建筑外景概念图（55/25 正交读感），不是资产，不是 G-ART 通过件。

---

## 0. 证据链与判定边界

已读（`K:\Fluxgroup\FluxGroup\world\ugc\CONCEPT\LOCAL-QUALITY\`）：
`LOCAL-CAPABILITY-AUDIT-v1.md`、`EVALUATION-v1.json`、`EVALUATION-v2.json`；
已读（同盘 `world\ugc\tools\`）：`local_quality_pipeline_v2.py`、`local_quality_pipeline_v3.py`；
另只读核对：`EVALUATION-RUBRIC-v1.md`、`DESIGN-DIRECTION-v5-CLEAN-FUTURE-WASTELAND.md`、`BRUSHWORK-REFERENCE-v1.md`、`jobs-v2.json`、`jobs-v3.json`。

| 来源 | 事实 | 对 v4 的约束 |
|---|---|---|
| AUDIT v1 | ComfyUI 0.47.0、1,630 节点；SDXL checkpoint 3 个可用；ControlNet 仅 `controlnet-canny-sdxl-1.0-fp16.safetensors` 与 `controlnet_union_sdxl_promax.safetensors`；`4x-UltraSharp.pth` 与 `RealESRGAN_x4plus.pth` 在位；`--disable-smart-memory` 常驻 | 链路必须走 Canny + 二段 hires + tiled VAE + 4x 回调；不依赖缺失项 |
| EVALUATION v1 | `ALL_REJECTED`。Depth 来自 voxel beauty → 平面立面、墙板、杆状道具；二段 hires 放大了平 | 弃用 Depth 主锁；参考图选「已可读的单体外景」，不选体素渲染 beauty |
| EVALUATION v2 | `RELATIVE_SHORTLIST`，未全过 strict gate。Top3：`LQ2-DS-KIOSK` 4.0（future_tech 5 / clean 5，但「slightly sterile」）、`LQ2-SDXL-ENERGY` 4.0（future_tech 5，但暗角）、`LQ2-DS-REPAIR` 3.83。**六张 brushwork 全部 = 3** | v4 主攻：科技密度 + 废土可修复痕迹 + 笔触过 4；不牺牲 v2 已得的构图与干净 |
| v3 脚本 | node 12 已接入 `DetailDaemonSamplerNode(detail_amount=0.35)`，node 18–20 为 4x 超分回调 | 采用 v3 为基线；但 `output` 仅见 `lqp3_LQ3-DS-REPAIR_00001_.png`，无 `EVALUATION-v3.json` → **DetailDaemon 效果尚未被严格评估，不得声称已过闸** |

**「赛博未来废土科技」在本配方的定义**：系统级工程密度（接口、模块槽、线束走向、可拆换件、状态灯组、栅格/紧固件），**不是**赛博朋克霓虹。RUBRIC 一票否决项继续有效：`cyberpunk neon` / 紫粉青高饱和铺满 / near-black / 可读文字 / 中世纪道具 / 塑料蜡感 / 多视图拼板 一律不许。高 key 干净底子保留，只把「无菌设备」改成「被使用过、可修复、信息量高的工程外景」。

**本次额外只读核验（2026-12-06，未写）**：`GET /object_info/{node}` 确认 `DetailDaemonSamplerNode` 参数范围（detail_amount −5~5、start/end 0~1、bias 0~1、exponent 0~10、fade 0~1、cfg_scale_override 0=自动）、`CannyEdgePreprocessor` 阈值 0~255 / resolution 64~16384、`UpscaleModelLoader` 选项为 `4x-UltraSharp.pth` + `RealESRGAN_x4plus.pth`、`ControlNetLoader` 仅上述 2 个权重。参考图 `silicon_ref2_{kiosk,energy,repair}.png` 实测均 1152×1152，已在 `D:\ComfyUI\ComfyUI\input\`。

---

## 1. 固定底座：只走 v3 已落地的 21 节点链

| 节点 ID | class_type | v4 设置 |
|---|---|---|
| 1 | `CheckpointLoaderSimple` | 主 `DreamShaperXL_Lightning-SFW.safetensors`；对照 `sd_xl_base_1.0.safetensors`。**勿选 `_chunk.bin`**（非 checkpoint） |
| 2 | `LoadImage` | 见 §3 参考图 |
| 3 | `CannyEdgePreprocessor` | `low_threshold=100`、`high_threshold=200`、`resolution=1152`；B 变体 60/160（更多轮廓）或 140/240（更少） |
| 4 | `ControlNetLoader` | `controlnet-canny-sdxl-1.0-fp16.safetensors` |
| 5 / 6 | `CLIPTextEncodeSDXL` | 1152×1152、crop 0、target 1152；node5=正、node6=负；走 checkpoint 内置 CLIP（无独立 CLIP-L/G，见 AUDIT §5） |
| 7 | `ControlNetApplyAdvanced` | `start_percent=0.0`、`end_percent=0.8`，`strength` 见 §2；vae 接 node1 输出 2 |
| 8 | `VAEEncode` | 参考图 1152² → latent；img2img 起点 |
| 9 | `RandomNoise` | `noise_seed=seed` |
| 10 | `CFGGuider` | `cfg` 见 §2 |
| 11 | `KSamplerSelect` | `dpmpp_2m`（B 变体 `dpmpp_2m_sde_gpu`，需同步改 node16） |
| 12 | `DetailDaemonSamplerNode` | §2 DetailDaemon 行；`cfg_scale_override=0` 表示沿用 node10 的 cfg |
| 13 | `BasicScheduler` | `karras`、`steps`、`denoise`=img2img denoise |
| 14 | `SamplerCustomAdvanced` | stage1 采样 |
| 15 | `LatentUpscaleBy` | `bislerp`，`scale_by` 见 §2 |
| 16 | `KSamplerAdvanced` | stage2：`add_noise=enable`、`noise_seed=seed+1`、同 sampler/scheduler、`start_at_step=max(1, steps//3)`、`end_at_step=steps` |
| 17 | `VAEDecodeTiled` | `tile_size=512`、`overlap=64`、`temporal_size=64`、`temporal_overlap=8`（不可改回普通 Decode，3070 16 GB） |
| 18 / 19 / 20 | `UpscaleModelLoader` → `ImageUpscaleWithModel` → `ImageScaleBy` | `4x-UltraSharp.pth` → lanczos 回调，见 §5 |
| 21 | `SaveImage` | `filename_prefix=lqp4_<id>`；manifest 必须带 seed 与全部参数 |

**不用/禁用的路径**：Depth 主锁（v1 已判负）、IPAdapter、InstantStyle、Kohya HRFix、`LatentUpscaleWithModel`（潜空间超分模型为空）、任何 `SAM3_*` / `Bria*` / `Recraft*` / `Magnific*` / `Wavespeed*` / `Tripo*` 云端节点（需密钥、数据出机、不可复算）。

---

## 2. 可执行参数总表

「jobs 键」= 可通过 `jobs-v4.json` 直接传给 `local_quality_pipeline_v3.py`；「脚本内」= v3 的 `build()` 硬编码，**本轮不改脚本**，要 A/B 这些项需另行授权改 `build()` 或直接提交 `/prompt`（见 §6 注）。

| 项 | v4 默认 | 推荐区间 / A-B-C | 位置 | 依据与失效条件 |
|---|---|---|---|---|
| **Canny strength** | **0.60** | A=0.45（放开重构）/ B=0.60 / C=0.75（强锁剪影） | jobs `canny_strength` → node7 | v2/v3 已用 0.60 得构图 4；>0.85 会把 v1 的「平立面」锁死，<0.40 易丢 55/25 单栋读感。`end_percent=0.8` 固定 |
| **img2img denoise** | **0.45** | 0.35（保构图）/ 0.45 / 0.55（换风格） | jobs `denoise` → node13 | v2 用 0.45 得到外景；>0.60 回到 v1 漂移，<0.30 留着「干净设备」味 |
| **DetailDaemon detail_amount** | **0.50** | 0.35（v3 基线）/ **0.50（v4 主推）** / 0.65（上限试探） | jobs `detail_amount` → node12 | v2 六图 brushwork 均 3；v3 的 0.35 未过严格评估。0.65+ 若出现噪点充当笔触或 clean 掉到 <4，立即退回 0.50 |
| **DetailDaemon start / end** | **0.20 / 0.80** | 保守 0.25/0.75；加强 0.15/0.85 | 脚本内 node12 | 0.20→0.80 覆盖中段 sigma，避免早期破坏大构图、晚期只加高频噪。bias=0.5、exponent=1.0、smooth=true、fade=0、cfg_scale_override=0 固定 |
| **steps** | **28**（DSXL）/ **30**（SDXL base） | 24–36 | jobs `steps` → node13/16 | v2 已验证组合；DetailDaemon 下盲目加步数会放大噪点，先守住 28 |
| **cfg** | **6.5**（DSXL）/ **7.0**（SDXL base） | 5.5–7.5 | jobs `cfg` → node10/16 | >7.5 易高饱和与硬对比，撞 RUBRIC「高饱和≤10%、暗组≤8%」 |
| **sampler / scheduler** | **dpmpp_2m / karras** | B：`dpmpp_2m_sde_gpu / karras`（两处同步改） | 脚本内 node11+node16 / node13 | v2/v3 同款最稳；SDE 只在 dpmpp_2m 出「无菌光滑」时试，且必须固定 seed 对照 |
| **hires scale** | **1.50** | 1.35（省显存）/ 1.50 / 1.75（细节多但风险高） | jobs `scale_by` → node15 | 1152→1728；配合 tiled decode。1.75→2016→4x 8064，3070 上不推荐 |
| **stage2 start_at_step** | `max(1, steps//3)` = **9 @28步 / 10 @30步** | 更轻重绘：11 @28步（≈0.61 denoise） | 脚本内 node16 | v2/v3 没有显式 `denoise` 字段，二次重绘强度由此步数决定；改值属脚本改动，需授权 |
| **4x 模型与回调** | `4x-UltraSharp.pth` + lanczos `0.25/scale` | 见 §5 公式 | 脚本内 node18–20 | 4x 硬边优于通用照片模型；回调系数写错会把 6912 原尺寸直接交付，爆显存/文件 |
| **seed** | 42 | 42 / 1337（至少 2 个，RUBRIC §2） | jobs `seed` | node16 用 `seed+1`；winner 必须双 seed 稳定 |

可直接复制的 S2 起手 jobs（**本轮未创建该文件**，仅示例；运行命令同 v3：`python ...\local_quality_pipeline_v3.py --jobs <该文件> --out <输出目录>`）：

```json
[
  {"id":"LQ4-DS-KIOSK-D035","checkpoint":"DreamShaperXL_Lightning-SFW.safetensors","reference":"silicon_ref2_kiosk.png","seed":42,"steps":28,"cfg":6.5,"denoise":0.45,"canny_strength":0.60,"scale_by":1.5,"detail_amount":0.35,"positive":"<§4 P_TECH>","negative":"<§4 NEG>"},
  {"id":"LQ4-DS-KIOSK-D050","checkpoint":"DreamShaperXL_Lightning-SFW.safetensors","reference":"silicon_ref2_kiosk.png","seed":42,"steps":28,"cfg":6.5,"denoise":0.45,"canny_strength":0.60,"scale_by":1.5,"detail_amount":0.50,"positive":"<§4 P_TECH>","negative":"<§4 NEG>"},
  {"id":"LQ4-DS-KIOSK-D065","checkpoint":"DreamShaperXL_Lightning-SFW.safetensors","reference":"silicon_ref2_kiosk.png","seed":42,"steps":28,"cfg":6.5,"denoise":0.45,"canny_strength":0.60,"scale_by":1.5,"detail_amount":0.65,"positive":"<§4 P_TECH>","negative":"<§4 NEG>"}
]
```

---

## 3. 参考图选择（`LoadImage` 只填文件名）

| 文件（均在 `D:\ComfyUI\ComfyUI\input\`） | 尺寸 | 用法 | 理由 |
|---|---|---|---|
| **`silicon_ref2_kiosk.png`** | 1152² | **首选** | 对应 `LQ2-DS-KIOSK`（EVAL v2 最高并列 4.0，future_tech 5 / clean 5），模块框架 + 折板雨棚的硬轮廓最适合往「科技密度」加细节；注意它 v2 被评「slightly sterile」，正需要 v4 的笔触/废土痕迹 |
| `silicon_ref2_energy.png` | 1152² | 第二参考 | 对应 `LQ2-SDXL-ENERGY`（4.0，强斜线 + 警示带）；补「一条强斜线」与工程感。若出暗角，靠 prompt 与 high-key 压，别靠降 Canny |
| `silicon_ref2_repair.png` | 1152² | 第三参考 | 对应 `LQ2-DS-REPAIR`（3.83，最好的维修铺外景）；车库深洞口可读，但 bay 偏暗，废土评分虽 4 仍要盯「暗组≤8%」 |
| `silicon_ref_{kiosk,repair,energy}.png`（75–85 KB） | 1152² | **不用** | v1/v2 早期小图，v1 depth 路线已判负 |
| `bld-repair-01-p55-x96-s42-q56.png`、`shop-repair-canny.png` | 1152² | **不用** | voxel beauty / 线稿中间产物，正是 v1「平面立面」的根因 |
| `LOCAL-QUALITY/shortlist/LQ2-*.png` | — | 仅第三轮可选 | 拿已过构图的短名单当参考可稳住单栋剪影，但会自我强化「干净设备」味；若用，必须标 `ref_source=shortlist` 并回原始 ref2 复核 |

**选图硬条件**：单栋外景、55/25 正交读感、主体占 60–80%、一个深洞口/负空间、一条强斜线、≥25% 留白。参考只锁结构，风格和细节由 checkpoint + prompt + DetailDaemon 承担。

---

## 4. Prompt（复制段）

**P_TECH = 结构段 + 科技密度段 + 废土段 + 笔触段 + 基调段**

```text
one isolated building exterior, orthographic three-quarter reading around 55/25 camera,
single main subject filling 60-80 percent of frame, one deep open bay negative space,
one strong diagonal, at least 25 percent clean resting area,

dense engineered surface information, layered modular alloy assembly, visible panel seams,
integrated unlettered cyan diagnostic light strips, empty module slots with inner rails,
exposed but ordered cable channels, replaceable filter cartridges, perforated vent grids,
flush rivets and small fasteners, bolted access hatches, one status indicator cluster,
no lettering and no signage pole,

clean future-tech wasteland, one patched panel, one missing module with visible mounting points,
fine dust only in joints and edges, no large rust fields, repairable not derelict,

hard-edged brush strokes, 8-16 px primary strokes 3-6 px secondary edge wear,
brush drag follows material direction, 3-5 value ramps per material, strokes survive 50 percent thumbnail,
no airbrush and no plastic smoothness,

bright sunny high-key, warm white and light concrete dominating, pale slate and muted teal accents,
small ochre engineering warning band only, optimistic mood, concept art not product render
```

**P_CLEAN（对照组，v2 原文风格）**：`jobs-v2.json` 中 `LQ2-DS-KIOSK` 的 positive，原样使用，用于 §6 S3 的 A 组。

**NEG（v4 负面词，整段复制）**

```text
text, letters, glyphs, logo, watermark, signage pole, readable sign,
medieval, rustic, wooden cart, wood, pottery, bread, thatch, cobblestone, fantasy banner,
grime, heavy rust, oily machinery, cluttered scrap, dark smoky sky, gloomy, near-black,
cyberpunk neon, candy neon, purple pink cyan saturation, glowing billboard,
sterile device, spotless lab, showroom appliance, clean gadget product shot,
flat empty surfaces, flat front elevation, wall panel fragment, multi-view sheet, collage,
multiple objects, interior, prop sheet, crowd,
plastic, airbrushed, waxy, over-smoothed, photo micro-detail, noise grain,
flat vector, pure flat colour, smooth fill, no brush texture, blurry brushwork
```

**为什么加 `sterile device / spotless lab / showroom appliance / clean gadget product shot`**：EVAL v2 的 `LQ2-DS-KIOSK` 明确「slightly sterile」、`LQ2-SDXL-KIOSK`「very clean, slightly sterile」；这组词专打 v4 要离开的「干净设备」读感，同时不碰 v5 的 high-key 干净底线。

---

## 5. 4x-UltraSharp 使用与回调（node 18 → 19 → 20 → 21）

```
VAEDecodeTiled(17)  →  ImageUpscaleWithModel(19, model=UpscaleModelLoader(18):4x-UltraSharp.pth)
                   →  ImageScaleBy(20, upscale_method=lanczos, scale_by=CALLBACK)
                   →  SaveImage(21)
```

**回调公式**：`CALLBACK = target_final_px / (base_px × hires_scale × 4)`。base = 1152（参考图实测）。

| hires scale | 解码后 | 4x 后 | CALLBACK | 最终尺寸 |
|---|---|---|---|---|
| 1.35 | 1555 | 6221 | `0.18519` | 1152 |
| **1.50（默认）** | **1728** | **6912** | **`0.16667`（= v3 的 `0.25/1.5`）** | **1152** |
| 1.50 | 1728 | 6912 | `0.22222` | 1536 |
| 1.50 | 1728 | 6912 | `0.29630` | 2048 |
| 1.75 | 2016 | 8064 | `0.14286` | 1152（**不建议**，3070 16 GB 风险高） |

操作规则：
1. 先按 `0.25/scale` 回到 1152 做视觉判定（缩略笔触、硬边、有无振铃）；只有在 winner 需要大图交付时才把 callback 调大到 1536/2048 目标。
2. `4x-UltraSharp.pth` 为主；`RealESRGAN_x4plus.pth` 只作为一次对照（同为已落地权重），不要在同一 A/B 中同时换 checkpoint、prompt 和超分模型。
3. 回调后必看 50% 缩略：笔触方向仍可指认且大面不糊才算有效；出现锐化光晕/白边即降 detail_amount 或回调尺寸。
4. 超分前保持 `VAEDecodeTiled`；`--disable-smart-memory` 下不连续堆多模型，长批先 `/free`（运维动作，需另行授权）。

---

## 6. 分阶段 A/B 测试矩阵

**公共固定项**（除被测变量外全锁）：checkpoint=`DreamShaperXL_Lightning-SFW.safetensors`、reference=`silicon_ref2_kiosk.png`、seed=42、steps=28、cfg=6.5、sampler/scheduler=`dpmpp_2m`/`karras`、denoise=0.45、canny=0.60、scale_by=1.5、detail start/end=0.20/0.80、4x 回调=0.16667。每阶段只动一个变量；每阶段产图进 `candidates/`（不删）。

| 阶段 | ID | A | B | C | 过闸判据 | 不过闸动作 |
|---|---|---|---|---|---|---|
| S0 预检 | PRE-01 | 只读核验节点/权重/参考图（**本次已完成**） | — | — | 节点与权重齐备、无新安装 | 若缺项则标「待安装」，不得假设可用 |
| S1 构图锁 | Canny | 0.45 | **0.60** | 0.75 | RUBRIC 构图≥4；单栋、55/25、深洞口、斜线、留白；否决 0 | 平立面/杆状道具 → 回到 0.60 并换 ref2 图 |
| S1b 重绘量 | Denoise | 0.35 | **0.45** | 0.55 | 构图≥4 且 future_tech≥4 | >0.55 漂移 → 停；≤0.35 太像原图 → 抬到 0.50 |
| S2 细节注入 | DetailDaemon | 0.35 | **0.50** | 0.65 | brushwork≥4 **且** clean≥4；50% 缩略仍见笔触方向；无噪点充当笔触 | 0.65 脏 → 退 0.50；全体仍 3 → 试 start/end=0.15/0.85（脚本改动待授权） |
| S3 科技/废土密度 | Prompt | P_CLEAN（v2） | **P_TECH** | P_TECH − `sterile` 负面（隔离测试负面词组） | future_tech≥4 且 wasteland≥4；可指认≥3 项（槽/状态灯/工程材料/可替换件）；无霓虹、无文字 |  sterile 回归 → 强化 §4 负面词；废土不足 → 只加 patched/missing module，不加锈 |
| S4 高分辨/超分 | Hires+4x | 1.35 / callback 0.18519 | **1.50 / 0.16667** | 1.50 / callback 0.22222（1536 终稿） | 边界清楚、无锐化光晕、50% 缩略可读；显存无 OOM | OOM → 降 1.35 并保持 tiled decode；光晕 → 降 detail_amount |
| S5 采样器对照（可选） | Sampler | **dpmpp_2m/karras** | dpmpp_2m_sde_gpu/karras | — | 两 seed 下六面差 ≤1；不引入塑料感 | SDE 漂移大 → 弃用，保 dpmpp_2m |
| S6 稳定性 | Seed | 42 | 1337 | （可加 2026） | 每个 winner 至少 2 seed；六面均≥4 且平均≥4.3 才进 `shortlist/` | 任一面波动 >1 → 该配置判不稳定，不呈审 |

**呈审总闸**（RUBRIC §2）：六面均 ≥4、平均 ≥4.3、一票否决 0、≥2 seed 稳定、manifest 记录完整。EVALUATION-v4.json 需补记当前脚本 **未写入 manifest** 的项：`steps / cfg / sampler / scheduler / hires_scale / detail start,end,bias / callback / 4x model / 参考图来源`；否则不可复算。

**脚本边界（重要）**：`local_quality_pipeline_v3.py` 的 jobs 只暴露 `checkpoint, reference, positive, negative, seed, steps, cfg, denoise, canny_strength, scale_by, detail_amount`。DetailDaemon 的 start/end、sampler 名、stage2 `start_at_step`、4x 回调系数、Canny 阈值均硬编码在 `build()`。**本轮不修改脚本**；S1b/S2 的 start/end 变体、S5、S4 的非默认回调需另行授权改 `build()`，或按 §1 节点表直接提交 `/prompt`。未授权前不得声称这些 A/B 已跑。

---

## 7. 明确标为「待安装」的项（v4 完全不依赖，本轮未安装）

| 项 | 状态 | 若未来要用需先做 |
|---|---|---|
| IPAdapter（节点 + 通用权重） | **待安装**；本机仅有 PuLID 身份权重，非通用风格锁 | 授权安装 `ComfyUI_IPAdapter_plus` + SDXL 权重 + 重启 |
| InstantStyle / StyleModel | **待安装**；`style_models/` 空 | 授权安装节点 + style model + 重启 |
| Kohya HRFix | **待安装**；节点名 0 命中 | 授权安装；当前用 §1 的 LatentUpscaleBy + 二次 KSampler 等价替代 |
| 独立 SDXL CLIP-L / CLIP-G | **待安装**；`models/clip/` 空 | 下载权重；当前用 checkpoint 内置 CLIP + `CLIPTextEncodeSDXL` |
| SDXL depth / lineart / tile ControlNet 权重 | **待安装**；当前只有 canny + union | 下载权重；v1 已证明 depth beauty 路线会翻车，优先级低 |
| latent upscale models | **待安装**；目录空 | 当前只走空间超分 |

---

## 8. 交付判定清单（每次呈审前逐条打勾）

- [ ] 单栋外景、55/25、主体 60–80%、深洞口、强斜线、≥25% 留白；
- [ ] 科技密度可指认 ≥3 项；废土痕迹是补丁/缺模块/缝隙积尘，不是锈污堆料；
- [ ] 笔触 8–16 px 主笔 + 3–6 px 次笔，50% 缩略可辨；clean 与 brushwork 同时 ≥4；
- [ ] 无文字/霓虹/近黑/中世纪道具/塑料蜡感；高饱和 ≤10%、暗组 ≤8%；
- [ ] 至少 2 seed 过闸；manifest 含 seed、任务 ID、checkpoint、参考图、全部 §2 参数与 §5 回调；
- [ ] 只使用 §1 已有节点；任何「待安装」项均未在本流程中偷用。

> 本件是**技术配方与参数计划**，不是「已过闸」证明。v3 目前仅 1 张产物且无 `EVALUATION-v3.json`；§6 矩阵跑完并填写 EVALUATION-v4.json 之后，才能给出质量结论。
