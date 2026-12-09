# GitHub 美学节点专家结论 v1（本地出图天花板专项）

> 2026-12-07。用户令「GitHub 找控图/美学高评价项目逐个测」。本件=美学类寻源结论（gh api 认证直查 repo 元数据/源码/license）。
> 三个纠正：stylebook 只有16★非高星但文本针对性强；Prompt-Styler 不存在(404)；aesthetic-select 无对应 repo。

## 项目清单（★/pushed/license/Qwen兼容/判定）
| 项目 | ★/pushed | License | Qwen兼容 | 判定 |
|---|---|---|---|---|
| lumenastrum/clio-style-preview | 206/11-30 | MIT | **专为Qwen长上下文设计**，输出styled_prompt+ClioStyleEncode(conditioning平均调强度) | **高优先** |
| EnragedAntelope/comfyui-stylebook | 16/12-04 | MIT | 纯文本零依赖，模型无关 | **高优先** |
| chflame163/ComfyUI_LayerStyle | 3233/11-27 | MIT | 后处理模型无关 | **高优先(去影)** |
| 45uee/ComfyUI-Color_Transfer | 42/03-28 | MIT | 本地后处理 | **高优先(换色)** |
| SlavaSexton/ComfyUI-OCIO | 119/11-02 | Apache-2.0 | 静态图可用偏重 | 备选调色 |
| strimmlarn/Aesthetic-Score | 35/2024-06 | Apache-2.0 | 只排序不修图、停更 | 第六项测量工具 |
| EricRollei/Local_LLM_Prompt_Enhancer | 50/10-31 | NOASSERTION | 支持Qwen但需LLM服务 | 备选 |
| twri/sdxl_prompt_styler | 918/2024-05 | MIT | SDXL遗物停更2年 | 不推荐 |
| nkxx188/ComfyUI-Krea2-StyleTransfer | 259/07-21 | MIT | **只认Krea2** | 排除(不兼容) |
| SKBv0/ComfyUI_PaletteDirector | 12/07-02 | MIT | 需Flux.2 Klein LoRA | 排除 |
| princepainter/PainterQwenImageEdit | 84/02-07 | 无 | 需Qwen-Image-Edit模型(本机无) | 排除 |

## TOP5 必测
1. **clio-style-preview**：impasto×13/brushwork×39 风格库，ClioStyleEncode strength 0.3/0.6/1.0 三档。预期=把"干净线稿"推向厚涂，strength 是保护构图的闸。注意 Qwen3-VL 不认 `(style:0.8)` 括号权重，要用 conditioning 平均。
2. **comfyui-stylebook**：painting/impasto + cool/green/matte/shadow 修饰，Stylebook Sheet 一次40风格接触表。user_styles.json 可固化灰绿配色抗 git pull。
3. **ComfyUI_LayerStyle**：Shadow&Highlight Mask 圈地面影→Color of Shadow/AutoAdjustV2(mask) 压掉；GetColorToneV2 取主色。**去地面影唯一确定性手段**+分区调色。
4. **ComfyUI-Color_Transfer**：README 示例灰绿 RGB `[(30,32,30),(60,61,55),(105,117,101),(236,223,204)]` 直接当起点。青蓝→灰绿最可量化。
5. ComfyUI-OCIO：ASC CDL 连续调色，#4 换色感太强时用。

## 特别回答：有无高星节点直给 Qwen-2512 加厚涂/精确分区？
**没有**——高星方案全错配（Krea2只认Krea2、PaletteDirector要Flux LoRA、Qwen编辑类要Edit模型无license、brushstrokes只1★WIP）。
最接近可行替代两条：
- 厚涂→提示词层：clio ClioStyleEncode + stylebook painting/impasto，零模型改动全离线MIT。
- 精确分区→后处理层：LayerStyle mask 锁区域 + Color_Transfer 钉主色簇。

## 实测进度
见 GITHUB-NODE-TEST-LEDGER.md。美学TOP4 待逐个安装实测。
