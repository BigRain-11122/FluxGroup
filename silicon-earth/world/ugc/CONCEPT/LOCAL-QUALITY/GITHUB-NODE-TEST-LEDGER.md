# GitHub 高评价 ComfyUI 节点·寻源与实测台账

> 2026-12-07。用户令「去GitHub找针对本地ComfyUI控图和美学相关的，全部一个个测试高性评价的」。
> 本机：ComfyUI v0.47.0 / RTX3070 16GB / 主力 Qwen-Image-2512_fp8 + Wuli-Turbo-2steps。
> 寻源：GitHub API（search 接口 60/h 限额，core 可用）+ web_search；实测=逐项安装/加载/出图验证。

## 一、寻源结果（GitHub API 2026-12-06 实搜）

| 项目 | ★ | 更新 | License | 类别 | 本机状态 |
|---|---|---|---|---|---|
| cubiq/ComfyUI_IPAdapter_plus | 6204 | 12-06 | GPL-3.0 | 控图 | **已装(待重启)** |
| Fannovel16/comfyui_controlnet_aux | 4312 | 12-06 | Apache-2.0 | 控图 | 已装 |
| Suzie1/ComfyUI_Comfyroll_CustomNodes | 1359 | 12-05 | None | 控图 | 未测 |
| Kosinkadink/ComfyUI-Advanced-ControlNet | 1024 | 11-30 | GPL-3.0 | 控图 | 未测 |
| Shakker-Labs/ComfyUI-IPAdapter-Flux | 478 | 11-14 | Apache-2.0 | 控图 | 未测 |
| yedp123/ComfyUI-Yedp-Action-Director | 397 | 12-01 | MIT | 控图(3D姿态) | 未测 |
| EnragedAntelope/comfyui-stylebook | — | 2026活跃 | — | 美学(700+风格/1050+艺术家,离线零依赖) | 未测 |
| Qwen-Image Fun ControlNet Union | — | PR#16519 核心合并 | — | 控图(Qwen8合1) | 本机v0.47无此节点 |

## 二、逐个实测记录

### #1 cubiq/ComfyUI_IPAdapter_plus（6204★）
- 安装：`git clone --depth 1` 成功，节点文件在 `D:\ComfyUI\ComfyUI\custom_nodes\ComfyUI_IPAdapter_plus`。
- **兼容性判定：只支持 SDXL/SD1.5**（README 明确，权重 `ip-adapter_sdxl_vit-h` 等），**不支持 Qwen-2512/Krea2**。
- 结论：对本机主力链无直接价值；作为 SDXL 备用链资产保留（需另下 SDXL IPAdapter 权重）。待重启 ComfyUI 验证节点加载。
- 实测状态：PARTIAL（装了但主力链用不上，未出对比图）。

### #2 控图专家重大纠正（2026-12-07）
本机 v0.47.0 **已有 Qwen ControlNet 代码**，缺的是权重不是节点（详见 EXPERT-GITHUB-CONTROL-NODES-v1.md）。
- `QwenImageDiffsynthControlnet` 下拉空 = `models/model_patches/` 目录空，非节点缺失。
- 官方模板 `image_qwen_Image_2512_controlnet.json` = ControlNetLoader + ControlNetApplyAdvanced + Canny，权重放 `models/controlnet/`。
- IPAdapter 全系（cubiq 6204★ / Shakker 478★）**0处qwen**，Qwen 链用不上——#1 判定确认。
- **权重已下载成功**（2026-12-07 00:2x）：`models/model_patches/qwen_image_canny_diffsynth_controlnet.safetensors`(2161.8MB) + `depth`(2161.8MB) + `models/loras/qwen_image_union_diffsynth_lora.safetensors`(900.2MB)，全来自 hf-mirror Comfy-Org 官方仓库，Apache-2.0，字节校验通过。
- **实测 #2 完成 ✅**：`ctrl_canny_test.json` = CEIL2 W1 两阶段链 + LoadImage(CEIL2-S1) → CannyEdgePreprocessor(100/200/1024) → ModelPatchLoader(canny) → QwenImageDiffsynthControlnet(strength 0.7)，两个 SamplerCustom 都改接 controlnet 输出。冒烟 node_errors=0，**真跑 status=success**（约20min，19GB模型offload慢），产物 `subsidiaries/media/silicon-art/local-quality-test/controlnet-test/CTRL-CANNY-TEST.png`（2048²）+ 缩略。
- **实测结论**：结构锁成立——对比参考图 CEIL2-S1，折线屋顶/圆窗/管线走向/门护栏/基座分块全部精确对齐，Canny hint 控图有效。副作用=strength 0.7 偏强导致更"线稿化"（黑边重、笔触少），建议降到 0.4-0.5 换回笔触自由度。用法：需要"锁死结构只改风格/材质"时用此链；不需要锁结构时用普通 CEIL2 W1。
- 坑：官方口径的 `alibaba-pai/Qwen-Image-2512-Fun-Controlnet-Union-2602` 仓库 404（专家文件行需核实）；hf-mirror search API 403 但 model API 可用；DiffSynth 走 model_patches 而非 controlnet 目录。

### #3-6 美学 TOP4（逐项安装中）
- comfyui-stylebook(16★ MIT)：已 clone 成功(25文件)，纯文本零依赖，painting/impasto 风格。
- ComfyUI_LayerStyle(3233★ MIT)：已 clone 成功(23文件)，去地面影+分区调色唯一确定性手段。
- ComfyUI-Color_Transfer(42★ MIT)：已 clone 成功(rc0)，RGB列表精确换主色。
- clio-style-preview(206★ MIT)：**clone 失败**（git clone 超时/仓库异常），只有空目录——待用 gh api tarball 或换源重装；若仍失败则判负。
- **已重启 ComfyUI 验证**：IPAdapter 35节点加载成功（#1 安装确认）；LayerStyle/Stylebook/ColorTransfer 节点需下次重启验证（当前 object_info 未刷新出新节点，说明重启发生在部分 clone 之前）。
- 待 clio 处理完，重启一次验证全部节点，再用统一测试图逐个出图对比。

### 避坑记录
- GitHub API search 接口 60/h 限额易耗尽（core 接口独立可用）；unauthenticated HEAD huggingface.co 超时，hf-mirror.com 可达。
- `alibaba-pai/Qwen-Image-2512-Fun-Controlnet-Union-2602` 仓库 404（专家给的文件名需核实），改用官方存在的 `Comfy-Org/Qwen-Image-DiffSynth-ControlNets`。
- 批量 git clone 走前台会撞 5 分钟无输出取消 → 改后台运行。

## 三、关键判据
1. 必须真支持 Qwen-2512/2.1 或能离线独立工作——云API节点（如 Krea2StyleReference）判死。
2. License 排除 AGPL（商用风险）；GPL 仅自用可装。
3. 16GB 显存可承载；权重来源可达（huggingface/modelscope）。
4. 实测需出对比图 + manifest 参数，不能只看 README。
