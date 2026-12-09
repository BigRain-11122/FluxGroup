# ComfyUI 节点链专家结论 v1（本地出图天花板专项）

> 2026-12-06。证据：本机 /object_info（1630 节点）+ 自定义节点源码实读，脚本在 `K:\Fluxgroup\.codely-cli\comfy_research\`。
> 5 套骨架离线校验通过（完整 JSON=该目录 workflows.json）。

## 一、五个关键结论（推翻若干旧假设）

1. **DetailDaemon 不注入噪点**，是 sampler wrapper：每步把 sigma 乘 `1-schedule[i]*0.1*cfg`。start/end=采样步比例，bias 定峰值，exponent 调形，smooth 余弦平滑。**CFG=1 的 turbo 链必须显式 `cfg_scale_override`(4~6)，否则回落1几乎无效**；4步图只有2-3有效步，DetailDaemon 应放二阶段12步精修。推荐 amount .18~.3/start .35~.5/end .95/bias .8/exponent 1.5/smooth true。

2. **Krea2 的 style reference 是云付费 API 节点**（is_api_node=true，上传参考图到 ComfyAPI）——本地链完全用不上。本地可用 `Krea2T-Enhancer(-Advanced)`（只提文字遵循度，不增笔触，Qwen 自动跳过）、`Krea2PromptWeight`（attention value token 加权，要求 sampler CFG=1，删除概念可靠/强调较松）、`Krea2TurboReferenceSigmaSchedulerFromLatent`（强制 shift1.15、8步、宽高16倍数，不要再接 shift 节点）。**建筑结论：结构/透视/窗格 Qwen2512+Qwen-Edit 三参考更强；Krea2 偏绘画性/氛围/速度，做风格分支不做结构主力**。

3. **IC-Light 不可用**：源码硬编码 `if "SD15" not in type_str: raise`，本机无 SD1.5 权重。"结构自阴影不画投影"改用 **Qwen-Edit-2511 + 三参考图(原图/Canny/Depth)低降噪 + 负向 `cast shadow, drop shadow` + DetailTransfer 只注入高频**。QwenImageDiffsynthControlnet 需 MODEL_PATCH（目录不存在），controlnet 只有 SDXL canny/union → **Qwen/Krea2 无 ControlNet 结构锁，无 IPAdapter**。

4. **两阶段链优于直接高分辨率**：4步低分辨率→`UpscaleModelLoader(4x-UltraSharp.pth)`→`ImageUpscaleWithModel`→`ImageScaleBy(0.5,lanczos)`回2K→`VAEEncodeTiled(512/64)`→`SamplerCustom(add_noise=false, denoise .22~.30, steps 10~12, cfg 1~2.5)`→`VAEDecodeTiled`。4x超分补边缘/纹理先验，二阶段低降噪补语义一致细节；直接高分辨率在16GB上让19GB的Qwen2512更依赖CPU offload且细节多为插值。UltraSharp更锐易过锐、RealESRGAN更稳，可按图切换。

5. **分段CFG可行**：KSamplerAdvanced 两段（前段 cfg5.5 end_at_step7 带 leftover，后段 cfg1.3 add_noise=false）最简单但不能套 DetailDaemon；要同时用则 `SamplerCustomAdvanced + BasicScheduler(20) + SplitSigmas(step7) + 两个CFGGuider(5.5/1.3) + RandomNoise/DisableNoise`。ScheduledCFGGuidance 只在窗口内用设定CFG。

## 二、显存事实与时间
qwen2512_fp8 19.03GiB / qwen_edit_2511 19.09GiB（>16GB 会 CPU offload）；qwen2.1turbo_int8 6.76GiB（最舒适）；krea2_fp8 12.24GiB；CLIP qwen_2.5_vl_7b_fp8 8.74GiB→**必须 CLIPLoader(device="cpu")**，qwen3vl_4b_fp8 4.88GiB。单图估1-3min，Krea2 8步15-40s。

## 三、五套工作流骨架（详见 comfy_research/workflows.json）
- **W1 Qwen2512 turbo + DetailDaemon + 4x两段**（精度天花板对照，~1-3min）
- **W2 Qwen-Edit-2511 三参考结构锁 + 自阴影控制**（首推：只改光影笔触不动结构，最慢）
- **W3 本地 Krea2 Turbo 风格分支**（绘画性/氛围/速度，勿接云付费 style ref）
- **W4 分段CFG调度**（early cfg5.5锁构图→late cfg1.3保细节）
- **W5 DetailTransfer 细节供体注入**（6节点、显存~0、秒级，W2结构图+W1细节图 soft_light 0.25）

## 四、执行建议（等 LoRA 专家回来后定最终跑批）
1. 目标"结构自阴影不画投影" → 首推 W2→W5。
2. 精度天花板对照 → W1（DetailDaemon 在二阶段精修段生效）。
3. 风格对照 → W3。CFG消融 → W4。
4. LoadImage 占位名必须换成 object_info 里真实存在的文件名。
5. 若启用 Qwen 原生 ControlNet，需先补 models/model_patch 的 DiffSynth Qwen 权重 + Qwen 版 controlnet（当前做不到）。
