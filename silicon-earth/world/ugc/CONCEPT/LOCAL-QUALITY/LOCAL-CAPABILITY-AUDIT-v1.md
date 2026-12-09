# 本机 ComfyUI 能力只读审计 v1

- 审计时间：2026-12-06（Asia/Shanghai）｜模式：**只读**｜未安装、未改系统、未改任何其他文件
- 取证面：`http://127.0.0.1:8188/object_info`（HTTP 200，3,828,985 字节，1,630 个已注册节点）、`/system_stats`、进程命令行、`D:\ComfyUI` 文件系统枚举、`nvidia-smi`、`Get-CimInstance`、`Get-PSDrive`
- 服务对象：`LOCAL-QUALITY/EVALUATION-RUBRIC-v1.md` 所述的「干净未来科技废土·单体建筑外景·厚笔触」本地稳定流程选型

---

## 1. 结论速览

1. 本机 ComfyUI **可用且在跑**：v0.47.0 / embedded Python 3.13.14 / torch 2.11.0+cu130，1,630 节点，30 个 custom_nodes 目录。
2. **底座是 SDXL 系**：3 个可用 SDXL checkpoint + sdxl_vae + 2 个 SDXL ControlNet + 2 个本地超分模型；ControlNet 预处理器（线稿/深度/边缘）齐全但**只落地了少量权重**。
3. **三个指定项确实缺失**：无 IPAdapter 节点、无 InstantStyle、无 Kohya HRFix；`style_models/` 与 `latent_upscale_models/` 为空。风格一致性只能靠 checkpoint + LoRA + prompt + ControlNet，不能靠参考图风格锁。
4. 建筑/单体概念图可走「**ControlNet 结构锁定 → 二段式高分辨率 → DetailDaemon 细节 → 平铺 VAE 解码 + 4x 超分**」纯本地链路；无需安装即可开跑。
5. 资源：RTX 3070（nvidia-smi 报 16,384 MiB，已用 2,961 / 空闲 13,217 MiB）；`D:` 余 198.25 GB（ComfyUI 所在盘）；RAM 空闲约 24 GB。容量够，但 `--disable-smart-memory` 常驻模型会吃 VRAM。

---

## 2. 运行环境与资源（实测）

| 项 | 实测值 |
|---|---|
| 服务 | `http://127.0.0.1:8188/object_info` → 200；1,630 节点；`/system_stats` comfyui_version=**0.47.0**，frontend 1.61.13，local-portable |
| 进程 | PID 16836：`D:\ComfyUI\python_embeded\python.exe -s D:\ComfyUI\ComfyUI\main.py --listen 127.0.0.1 --port 8188 --disable-smart-memory` |
| Python / torch | embedded Python 3.13.14；PyTorch 2.11.0+cu130；CUDA UMD 13.5；nvidia-smi 621.47 |
| GPU | NVIDIA GeForce RTX 3070；总 16,384 MiB / 已用 2,961 MiB / 空闲 13,217 MiB；利用率 0%**（审计时无生图任务在跑）** |
| RAM | CIM：总 55.92 GB / 空闲 24.83 GB；ComfyUI `/system_stats`：ram_total 60,039,303,168 B / ram_free 23,997,120,512 B |
| 磁盘 | `C:` 余 1,268.85 GB；`D:` 余 **198.25 GB**（ComfyUI 根，模型约 181 GB）；`E:` 余 877.26 GB；`J:` 余 534.75 GB；`K:` 余 487.44 GB |
| custom_nodes | 30 个目录（含 `comfyui_controlnet_aux`, `ComfyUI-KJNodes`, `ComfyUI-Detail-Daemon`, `ComfyUI-rgthree`, `ComfyUI-IC-Light`, `ComfyUI-PuLID`, `ComfyUI-Manager`, `ComfyUI-Custom-Scripts`, `ComfyUI-GGUF`, `ComfyUI-VideoHelperSuite`, `ComfyUI-Florence2` 等；`FreeVideo.disabled` 已禁用） |

注：`--disable-smart-memory` 表示模型不会自动卸载，长批次多 checkpoint/LoRA 切换时 VRAM 会累积；与「重批后先 /free 卸载」的既有运维经验一致（本次未调用 /free，只读）。

---

## 3. 能力清单（节点 + 权重双重确认）

### 3.1 模型底座

| 类别 | 节点 registered 项 | 磁盘实况 |
|---|---|---|
| Checkpoint | `CheckpointLoaderSimple` / `CheckpointLoaderKJ` / `CheckpointLoader` / `CheckpointLoader\|pysssss` 等 9 个节点 | 4 条 combo：`DreamShaperXL_Lightning-SFW.safetensors` 6,617.8 MB、`animagine-xl-4.0.safetensors` 6,617 MB、`sd_xl_base_1.0.safetensors` 6,616.7 MB、`_chunk.bin` 2 MB（**非有效 checkpoint，勿选**） |
| VAE | `VAELoader`, `VAELoaderKJ`, `VAEDecodeTiled`, `VAEEncodeTiled`, `VAEMergeKJ` 等 27 个 | combo 10 项；实盘 7 文件：`sdxl_vae.safetensors` 319.1 MB、`qwen_image_vae.safetensors` 242 MB、`qwen_image_2.1_vae_bf16.safetensors` 644.2 MB、`Wan2.2_VAE.safetensors` 1,344.1 MB、`minimax_h3_video_vae_fp16.safetensors` 4,966.6 MB 等；`taesd/taesdxl/taef1/pixel_space` 为内建 |
| CLIP / 文本编码 | `CLIPLoader`, `DualCLIPLoader`, `TripleCLIPLoader`, `QuadrupleCLIPLoader` + GGUF 变体、`CLIPVisionLoader`, `CLIPTextEncodeSDXL`, `CLIPTextEncodeFlux` 等 35 个 | **4 个全是 Qwen 系**：`qwen3vl_32b_...nvfp4_awq` 14,960 MB、`qwen_2.5_vl_7b_fp8_scaled` 8,950 MB、`qwen3vl_8b_w4a8` 6,020 MB、`qwen3vl_4b_fp8_scaled` 5,000 MB（在 `text_encoders/`）；`models/clip/` **空**。SDXL 文本编码随 checkpoint 内置可用，**独立 CLIP-L/CLIP-G 文件缺失** |
| ControlNet | `ControlNetLoader`, `DiffControlNetLoader`, `ControlNetApply`, `ControlNetApplyAdvanced`, `ControlNetPreprocessorSelector`, `ExecuteAllControlNetPreprocessors` 等 19 个 | 仅 2 个 SDXL 权重：`controlnet_union_sdxl_promax.safetensors` 2,396.9 MB、`controlnet-canny-sdxl-1.0-fp16.safetensors` 2,386.2 MB |
| LoRA | `LoraLoader`, `LoraLoaderModelOnly`, `Power Lora Loader (rgthree)`, `Lora Loader Stack (rgthree)`, `FluxBlockLoraSelect`, `TrainLoraNode` 等 30 个 | 45 个注册 LoRA（48 文件 / 14.02 GB）；主体是人物身份系（`jayman_v1-v4`, `heroine_*`, `xugirl_*`, `face_*`, `2000s_Flash_Portrait`）与视频 turbo（`Wuli-Qwen-Image-2512-Turbo-LoRA` 2,250 MB、`minimax_h3_fl2v_turbo` 1,866 MB、`qwen_image_2.1_turbo` 871 MB）；**无建筑/材质/笔触专用 LoRA** |
| 扩散模型（非 SDXL） | `UNETLoader`, `StyleModelLoader`, `ModelPatchLoader` 等 | `diffusion_models/` 104.88 GB：krea2_turbo、qwen_image_2512/2.1、minimax_h3 等 7 个可见；`model_patches/` 空 |

### 3.2 指定能力逐项判定

| 指定项 | 状态 | 证据 |
|---|---|---|
| **checkpoints / VAE / CLIP** | ✅ 有（CLIP 仅 Qwen 系，无独立 SDXL CLIP 文件） | 见 3.1 |
| **ControlNet** | ✅ 有，但仅 canny-sdxl + union-sdxl 两种权重 | 节点 19 个；权重 2 个 |
| **LoRA** | ✅ 有 45 个，但题材偏人物/视频，不覆盖建筑 | `loras/` 14.02 GB |
| **custom_nodes** | ✅ 30 个目录，风格/细节/结构类基本齐 | `D:\ComfyUI\ComfyUI\custom_nodes` |
| **IPAdapter** | ❌ **缺失** | 全量节点名含 `ipadapter` = **0**；custom_nodes 无 `ComfyUI_IPAdapter_plus` 目录；仅有 PuLID 用的 `models/pulid/ip-adapter_pulid_sdxl_fp16.safetensors` 754.7 MB（身份保持，**不等于通用 IPAdapter**） |
| **InstantStyle** | ❌ **缺失** | 节点名含 `instantstyle` = 0；`style_models/` 只有占位文件，`StyleModelLoader.style_model_name` = **[]** |
| **Kohya HRFix** | ❌ **缺失** | 节点名含 `kohya` / `hrfix` = 0；须用「LatentUpscaleBy + 二次 KSampler」替代（见 §4-B） |
| **UPSCALER** | ✅ 有（空间超分），⚠️ 潜空间超分模型缺失 | `UpscaleModelLoader` = [`4x-UltraSharp.pth` 63.9 MB, `RealESRGAN_x4plus.pth` 63.9 MB]；`ImageUpscaleWithModel`, `LatentUpscale`, `LatentUpscaleBy`, `VAEDecodeTiled`, `HyperTile` 在位；`LatentUpscaleModelLoader` 存在但 options = **[]** |
| **LineArt** | ✅ 节点齐，⚠️ 权重按需下载 | `LineArtPreprocessor`, `AnimeLineArtPreprocessor`, `AnyLineArtPreprocessor_aux`, `LineartStandardPreprocessor`, `Manga2Anime_LineArt_Preprocessor`, `TTPlanet_TileGF/TileSimple_Preprocessor`, `DiffusionEdge_Preprocessor` |
| **Depth** | ✅ 节点齐，✅ 主力权重已落地 | `DepthAnythingV2Preprocessor`（权重 `depth_anything_v2_vitl.pth` 1,279.3 MB 已缓存）、`DepthAnythingPreprocessor`, `MiDaS`, `Zoe`, `LeReS`, `Metric3D`, `MeshGraphormer`；`DSINE-NormalMapPreprocessor` 亦有 `dsine.pt` 277.8 MB |
| **Segmentation** | ⚠️ 部分本地、部分云 | 本地：`SemSegPreprocessor`, `OneFormer-ADE20K/COCO-SemSegPreprocessor`, `AnimeFace_SemSegPreprocessor`, `SAMPreprocessor`, `RemoveBackground`（`models/rmbg/model.safetensors` 168.2 MB 在位）, `Florence2Run`；云/需密钥：`SAM3_Detect`/`SAM3_TrackToMask`, `TripoSegmentNode`, `BriaRemoveImageBackground`, `RecraftRemoveBackgroundNode` |

预处理器权重缓存实况（`custom_nodes/comfyui_controlnet_aux/ckpts/`）：`dw-ll_ucoco_384.onnx` 128.2 MB、`yolox_l.onnx` 206.7 MB、`depth_anything_v2_vitl.pth` 1,279.3 MB、`dsine.pt` 277.8 MB；**其余 LineArt / OpenPose / SoftEdge / Scribble 权重尚未下载，首次使用会联网拉取**（本次未触发）。

---

## 4. 当前可直接使用的「建筑 / 单体概念图提质」节点组合

以下组合**只使用已注册节点 + 已落地权重**，按 `EVALUATION-RUBRIC-v1.md` 的六面（构图 / 未来科技 / 废土可读性 / 干净度 / 笔触 / 情绪）对应。

### A. 结构锁定组（稳构图、压主体漂移）— 对应「构图」「主体不漂移」
```
LineArtPreprocessor 或 DepthAnythingV2Preprocessor(参考图)
   → ControlNetApplyAdvanced(positive, negative, strength≈0.6~0.9, end≈0.8)
        ↑ ControlNetLoader(controlnet_union_sdxl_promax.safetensors)
        ↑ CLIPTextEncodeSDXL(CheckpointLoaderSimple 出的 CLIP)
   → KSampler → VAEDecodeTiled → SaveImage
```
- 备选：`controlnet-canny-sdxl-1.0-fp16.safetensors` + `CannyEdgePreprocessor` 抓硬边，适合模块化槽/工程面板的硬轮廓。
- 一次跑多预处理器可用 `ControlNetPreprocessorSelector` / `ExecuteAllControlNetPreprocessors` 批量对比，避免手改连线。
- 注意：线稿权重未缓存，首次运行会下载；Depth 权重已在本地，优先用 Depth。

### B. 二段式高分辨率组（Kohya HRFix 的等价替代）— 对应「干净度」「边界清楚」
```
第 1 段：EmptyLatentImage(1024×1024) → KSampler(steps 25~30, karras, dpmpp_2m, denoise 1.0)
第 2 段：LatentUpscaleBy(1.5 或 2.0) → KSamplerAdvanced(denoise 0.45~0.60, 同采样器)
   → VAEDecodeTiled(tile_size 512~768) → SaveImage
```
- 也可用 `VAEEncodeTiled` 走图像域二次 img2img；8~16 GB VRAM 下优先 Latent 域，省显存。
- `LatentUpscaleModelLoader` 无可用模型，**不要**依赖 `LatentUpscaleWithModel` 路线。

### C. 细节 / 笔触注入组 — 对应「笔触 8–16 px 可指认」「未来科技小件」
```
SamplerCustomAdvanced
   ├ sampler = DetailDaemonSamplerNode(base sampler, detail_amount 0.1~0.3, start 0.2, end 0.8, bias 0.5)
   └ sigmas = DetailDaemonGraphSigmasNode / BasicScheduler
   → KSampler(或 KSamplerAdvanced) → VAEDecodeTiled
```
- 叠加 `Power Lora Loader (rgthree)` 控 LoRA 强度；现有 LoRA 偏人物，**建筑题材建议 strength ≤0.3 或不用**，避免身份特征污染。
- 负面提示词配合 `CLIPSetLastLayer` 微调文本层，抑制「空气刷/塑料蜡感」。

### D. 超分收尾组 — 对应「50% 缩略仍可读」「大面干净」
```
VAEDecodeTiled → ImageUpscaleWithModel(UpscaleModelLoader = 4x-UltraSharp.pth)
   → ImageScaleBy(lanczos, 0.5~1.0 回调到目标尺寸) → ImageCompositeMasked / SaveImage
```
- `4x-UltraSharp` 对人像/硬边建筑均可用；`RealESRGAN_x4plus` 偏通用照片，笔触类图需目测二选一。
- 4x 直接把 2048→8192 会爆显存；**先出 1024→1.5/2x→超分**，并保留 tiled decode。

### E. 抠图 / 局部改图 / 合成组 — 对应「单体外景、主体占 60–80%」
```
RemoveBackground(models/rmbg/model.safetensors) → GrowMask/FeatherMask
   → VAEEncodeForInpaint(或 InpaintModelConditioning) → KSamplerAdvanced(denoise 0.3~0.5)
   → ImageCompositeMasked(或 PorterDuffImageComposite) → SaveImage
```
- 主体定位可用 `SAM3_Detect` / `Florence2Run`，但 SAM3 为云端/需密钥路径；离线优先 `RemoveBackground` + `Florence2Run`（本地已装 Florence2 节点，LoRA 需下载）。
- 批量裁切/留白可用 `ImagePadForOutpaintMasked`、`ImageCropByMask`、`BatchCropFromMask`。

### F. 运维/复算辅助（非画质但保证可批量可复算）
`KSampler Config (rgthree)` + `ComfyUI-Crystools`（耗时/VRAM 显示）+ `ComfyUI-Custom-Scripts`（seed 记录）+ `SaveImage` 命名带 seed；两 seed 起步对照，符合 rubric §2「至少 2 个 seed」。

**不建议使用**：`Bria*` / `Recraft*` / `Magnific*` / `Wavespeed*` / `Tripo*` 等节点——它们走云端 API，需密钥且数据出机，不满足「纯本地、可复算、无 IP 风险」。

---

## 5. 缺失项与影响

| 缺失 | 对建筑/单体概念图的实际影响 | 本地替代 |
|---|---|---|
| IPAdapter 节点 + 通用 IPAdapter 权重 | 无法用参考图做风格/构图锁；风格漂移只能靠 prompt 反复试 | §A 的 ControlNet 线稿/深度锁结构；靠 checkpoint + LoRA 锁风格 |
| InstantStyle + StyleModel（空） | 无「参考图风格向量」注入，笔触/色板一致性弱 | 固定 checkpoint(sd_xl_base_1.0 / DreamShaperXL_Lightning) + 固定负面词 + §C 细节注入 |
| Kohya HRFix | 无一键高分辨率修复节点 | §B 二段式 LatentUpscaleBy + 低 denoise 二次采样 |
| 独立 SDXL CLIP-L / CLIP-G 文件（`models/clip/` 空） | `DualCLIPLoader(type=sdxl)` 无权重可选；双文本编码细调受限 | `CheckpointLoaderSimple` 内置 CLIP → `CLIPTextEncodeSDXL` |
| SDXL depth / lineart / tile ControlNet 权重（只有 canny + union） | §A 只能用 union 承载深度/线稿，专精权重效果更弱 | union-sdxl-promax 多条件复用 + 预处理器调参 |
| 建筑 / 材质 / 笔触专用 LoRA | 现有 45 个 LoRA 全是人物身份或视频 turbo，题材不对口 | checkpoint 选择 + prompt 工程；不要拿人物 LoRA 硬套建筑 |
| latent upscale models（空）、style_models（空）、model_patches（空） | 潜空间超分与风格模型路线不可用 | 空间超分（§D）+ 二段式（§B） |
| 多数 LineArt/OpenPose/Scribble 预处理权重未缓存 | 首次使用需联网下载，审计中未触发 | 优先 DepthAnythingV2（已缓存 1.28 GB）；其余按需 |
| `style_models/`、`background_removal/` 仅占位 | 相应节点无本地模型 | 用 `models/rmbg/model.safetensors`（168 MB）走 `RemoveBackground` |

---

## 6. 安装风险（本次一律未执行）

1. **系统改动风险**：`ComfyUI-Manager` 已在位，装 IPAdapter / InstantStyle / Kohya HRFix 会写入 `custom_nodes/` 并需**重启 ComfyUI**，且 Manager 更新可能连带升级核心包（0.47.0 当前稳定）；任何安装都必须单独授权、避开生产批次。
2. **权重体积与下载风险**：通用 SDXL IPAdapter 权重约 0.5–2 GB/个，InstantStyle 还要 style model；`models/clip/` 补 CLIP-L/CLIP-G 约 1.2 GB；`D:` 余 198 GB 够，但大文件下载存在历史瞬断（既有经验：断点续传重试），且会改变系统状态。
3. **VRAM 风险**：RTX 3070 报 16,384 MiB，启动参数 `--disable-smart-memory` 使模型常驻；同时加载 SDXL checkpoint(6.6 GB) + ControlNet(2.4 GB) + DepthAnythingV2(1.3 GB) + 超分再叠加，接近上限。建议分批跑、必要时 `/free` 卸载（本次只读未调用），4x 超分只对小图做。
4. **兼容风险**：ComfyUI 0.47.0 / Python 3.13 / torch 2.11，老节点（尤其未适配新版 API 的 Kohya/InstantStyle 分支）可能启动报错或节点注册失败；第三方目录型节点的相对导入需 `__package__` 兼容（本机已有相关踩坑记录）。
5. **云节点风险**：`SAM3_*`, `Tripo*`, `Bria*`, `Recraft*`, `Magnific*`, `Wavespeed*`, `ByteDanceSeedream*` 等需 API key / 联网，存在数据出机、计费与不可复算问题，不适合 rubric 的「无 IP 风险、可复算」目标。
6. **误导项**：`_chunk.bin`（2 MB）出现在 checkpoint 下拉框里但**不是 checkpoint**；误选会加载失败。PuLID 目录下的 `ip-adapter_pulid_sdxl_fp16.safetensors` 是身份保持用途，**不能**当作 IPAdapter 风格锁。

---

## 7. 审计边界

- 只读：`GET /object_info`、`GET /system_stats`、进程/文件/磁盘枚举；**未安装任何节点或模型、未调用生成或修改接口、未改动系统、未写本报告以外的任何文件**。
- 节点存在性以 `/object_info` 注册名为准；权重存在性以文件系统为准（避免「有节点无模型」的假可用）。
- 未做实际生图验证（那会产生文件并改状态）；§4 的组合是「节点与权重齐备」意义上的可执行链路，参数需按 rubric 自评流程实跑调参。
