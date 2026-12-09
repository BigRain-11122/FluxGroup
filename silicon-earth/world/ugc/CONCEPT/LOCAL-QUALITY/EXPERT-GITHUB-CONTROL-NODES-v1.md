# GitHub 控图节点专家结论 v1（本地出图天花板专项）

> 2026-12-07。重大纠正：本机 ComfyUI v0.47.0 **已具备 Qwen ControlNet 代码**，缺的是权重不是节点。
> 方法：gh CLI 认证直查官方 ComfyUI v0.47.0 tag 源码(nodes_model_patch.py/comfy/controlnet.py)、官方 workflow_templates、HF/Comfy Hub。

## 一、核心纠正
- `QwenImageDiffsynthControlnet` 节点本机就有，下拉为空是因为 `models/model_patches/` 目录空——**不是节点缺失**。
- 官方模板 `templates/image_qwen_Image_2512_controlnet.json` 子图「ControlNet (Qwen-Image 2512)」只用 `ControlNetLoader + ControlNetApplyAdvanced + Canny`，权重 `Qwen-Image-2512-Fun-Controlnet-Union-2602.safetensors`。
- PR#16519(2.1 Fun) 只扩展已有节点，没新增节点类；本机 v0.47.0 已包含。

## 二、项目清单（★/pushed/license/Qwen可用/权重）
| 项目 | ★/推送 | License | Qwen可用 | 判定 |
|---|---|---|---|---|
| Comfy-Org/ComfyUI 核心 | 150214/12-06 | GPL-3.0 | **是，主角**，v0.47已装 | 用权重即可 |
| modelscope/DiffSynth-Studio | 13470/12-01 | Apache-2.0 | 权重被核心原生支持 | 权重下载 |
| aigc-apps/VideoX-Fun | 2354/12-05 | Apache-2.0 | Fun控制原始实现 | 权重下载 |
| Fannovel16/controlnet_aux | 4312/活跃 | Apache-2.0 | 前处理可用(canny/depth/pose/mlsd) | 已装 |
| Kosinkadink/Advanced-ControlNet | 1024/07-28 | GPL-3.0 | 部分(Qwen inpaint示例) | 备选 |
| cubiq/IPAdapter_plus | 6204/2025-04 | GPL-3.0 | **否**(0处qwen,maintenance) | 不建议 |
| Shakker/IPAdapter-Flux | 478/2025-06 | Apache-2.0 | **否**(Flux only) | 排除 |

## 三、Qwen 控图权重表
| 权重 | 底座 | 路径/节点 | 大小 | License |
|---|---|---|---|---|
| Qwen-Image-2512-Fun-Controlnet-Union-2602 | **2512** | models/controlnet → ControlNetLoader+ApplyAdvanced | 3.27GB | Apache-2.0 |
| Qwen-Image-InstantX-ControlNet-Union | Qwen/2512 | 同上 | 3.29GB | Apache-2.0 |
| qwen_image_canny/depth/inpaint_diffsynth | Qwen/2512 | models/model_patches → QwenImageDiffsynthControlnet | ~2.27GB | Apache |
| qwen_image_union_diffsynth_lora | Qwen/2512 | models/loras | 944MB | Apache |
| Qwen-Image-2.1-Fun-Controlnet-Union | **仅2.1** | model_patches → DiffsynthControlnet | 7.03GB | Qwen Research(非商用) |

## 四、TOP5 必测
1. **2512 Fun Union 2602 + 官方模板**（最高）：建筑线稿→Canny/MLSD/Depth hint，strength 0.6/0.8/1.0 扫。零新节点，一次下 3.3GB。失败模式：Wuli-Turbo-2steps 仅2步控制注入弱，建议先换4-step/常规步数验证。
2. DiffSynth model patch(canny/depth/inpaint)+Union LoRA：最轻量结构锁，可装卸。
3. InstantX Union(+Inpainting)：对比 Fun 的直线保持力，Advanced-ControlNet effect_mask 分段。
4. 2.1 Fun Union + 本机 qwen2.1_turbo_int8：8控制+RGBA，但非商用license。
5. 已装 controlnet_aux 双控叠加：canny0.7+depth0.5，零安装成本。

## 五、特别回答
**结构锁：能，不用装新节点**——下 3.3GB 2512 Fun Union 放 models/controlnet，官方模板即可，换 Depth/MLSD 只换前处理节点。
**IPAdapter 风格参考：不能加在同一 Qwen 链**——所有 IPAdapter 只支持 SD/Flux，无 Qwen 版权重。替代：①Qwen-Edit-2511/2.1 turbo 多参考图(TextEncodeQwenImageEditPlus)；②训小风格 LoRA(10-30张)；③Krea2 style reference(457MB,仅Krea2链)；④另起SDXL/Flux分支跨链。

## 六、实测进度
IPAdapter_plus 已装但确认 Qwen 用不上(保留SDXL备用)。2512 Fun Union 权重待下载实测——这是下一个最高优先动作。
