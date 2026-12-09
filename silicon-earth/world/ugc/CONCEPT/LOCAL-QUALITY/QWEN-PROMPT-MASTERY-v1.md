# Qwen-Image-2512 提示词精通 v1（本机源码实证）

> 2026-12-07。用户令「本地提示词技巧/节点/LoRA 去调研研究、测试后落地」。
> 证据：本机 ComfyUI v0.47 源码（comfy/text_encoders/qwen_image.py、sd1_clip.py）+ 2026 社区资料（Unsloth/PromptMaster/Civitai/fal）。

## 一、改变打法的 5 条铁律（源码实证）

1. **`(word:1.2)` 权重语法完全无效且变字面文本**：本机 `qwen_image.py` 的 `tokenize_with_weights(disable_weights=True)` → 括号冒号被当普通字符送入 Qwen2.5-VL。改用自然语言强调+顺序（关键属性置句首）。
2. **CFG=1 时负面词根本不参与计算**：ComfyUI 公式在 CFG=1 退化为 `output=conditional`；本机 2512 链（Wuli 2-step 与保存的 8step）都是 CFG=1 → **之前 1000+ 字符负面词全白写**。这解释了 "striped awning/window glow/cast shadow" 全犯。
3. **负面改为正面化（RSA）**：把"不要青蓝"写成"要暖赭石/奶油/厚涂"；真需要负面时用一句自然语言（Unsloth：堆关键词反而更差）。
4. **类别化短句 > 长散文**：编码器 system prompt 按 color/shape/size/texture/quantity/text/spatial 描述；Civitai 自测 1-3 句/31词优于 82 词（构图准确率）。用 `主体→结构→材质笔触→光照→视角` 2-4 短句 ≤70 词。
5. **本机独有深招 `<|im_start|>` system 指令**：`qwen_image.py` 有 `if text.startswith('<|im_start|>'): skip_template=True`，system turn 参与因果隐藏状态影响后续编码，但被 `template_end` 丢弃、不当图像条件 token → **只调渲染意图不往画面塞字**。模板：
```
<|im_start|>system
Describe a game concept-art rendering. Prioritize tactile thick brush marks and a warm earth palette; keep the building silhouette and perspective exact.<|im_end|>
<|im_start|>user
<原提示词><|im_end|>
<|im_start|>assistant
```
（格式严格，同种子 A/B，异常就退回普通写法）

## 二、节点能力判定（哪些能用）
- **Krea2PromptWeight / Krea2T-Enhancer / Krea2AttentionWeightedPhraseEncoder**：❌ 只认 Krea2 架构（源码硬校验 blocks/txtfusion），Qwen2512 用会失效。
- **ClioStyleEncode**：✅ 但实现是整段 ConditioningAverage——0.6 冲结构属必然（已实测失败）。低强度 0.15-0.3 或用 **"Brushwork Emphasis"**（原文含 maintaining structural cohesion）可用。
- **Stylebook 5 节点**：✅ 纯 STRING 输出，模型无关。**最适合单轴调**：Style=Painting类 + strength=subtle，Modifier=color_grade(Warm Amber/Muted Earth)。
- **ConditioningAverage / ConditioningConcat**：✅ **只增强笔触不碰构图的正确工具**——两条 CLIPTextEncode（plain vs plain+笔触短语）混合 0.25-0.4。
- **DetailDaemon**：✅ 通用 sigma 调度，2步链窗口太窄，二遍 img2img 用。
- **TextEncodeQwenImage21**：❌ 是 2.1/Qwen3-VL 编码器，2512 混用会错。

## 三、LoRA 判定（读了全部 48 个 safetensors 头）
**对 2512 生效的只有 3 个，且无一是风格/细节：**
- Wuli-Turbo-2steps（加速，已用；V1.0 社区称色彩不如 V2.0——可能与偏青蓝有关）
- qwen_image_2.1_turbo_lora（2.1 架构，不兼容）
- qwen_image_union_diffsynth_lora（ControlNet 条件类，需配套 patch，本机缺）
其余全是 SDXL 角色/Flux/Krea2/H3，**不要试叠加**。结论：**本机无风格/细节 LoRA 可用，文本注入是唯一风格杠杆**。

## 四、TOP5 立即测试（固定种子/分辨率，单变量）
1. `<|im_start|>` system 指令 vs 原提示词 → 笔触+构图保持
2. Clio "Brushwork Emphasis" + ConditioningAverage 0.2/0.3（替代失败的 Impasto 0.6）→ 笔触不冲结构
3. 正面 palette 句 + StylebookModifier color_grade=Warm Amber/subtle → 去青蓝
4. 双 CLIPTextEncode + ConditioningAverage 0.25/0.4 只混笔触短语 → 只加笔触不碰构图
5. 二遍 img2img denoise 0.35-0.45 + DetailDaemon → 表面细节

**额外确认**：当前链是否真挂 Wuli LoRA（steps=2/cfg=1）；保存的工作流是 8步无LoRA——若实际跑那个，本身就是笔触不足根因。

## 五、落地状态
待 TOP5 实测结果回写。任何有效项固化进 art_line.py 默认配方。
