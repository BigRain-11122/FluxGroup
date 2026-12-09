# LoRA 微调专家结论 v1（本地出图天花板专项）

> 2026-12-06。结论先行：本机训练链跑通过但**不是 Qwen-2512**；Qwen LoRA 技术可行但成本高；ROI 判断=先提示词+参考图，漂移>50%才训。

## 一、本机训练器真相
| 训练器 | 状态 | 成功证据 |
|---|---|---|
| sd-scripts | 完全跑通（SDXL） | jman_v4(45图/rank32/1600步/84min)、ljher_v1(15图/800步/38min) |
| musubi-tuner | Krea-2/Qwen同族跑通 | jman_v1_640(Krea-2/lora, 32图×8, 3072步, 640², fp8_base+swap8, 54秒/步) |
| ai-toolkit | Qwen arch 今天刚修、未验证成功 | qwen 配置报错、krea2 70秒/步无产物 |
| ComfyUI python | 只推理，**不要用来训练** | — |

**没有任何已完成的 Qwen-Image-2512 LoRA。**

## 二、Qwen-2512 LoRA 在 16GB 的可行性
- **权重阻塞**：本地 qwen2512 是 fp8_e4m3fn（不能直接训）、TE 只有 fp8_scaled（musubi 文档禁止训练）。稳妥需下 bf16 源（~40GB DiT + ~16.6GB TE），D盘够。
- **显存**：musubi 文档 1024² fp8_base+fp8_scaled≈30GB，blocks_to_swap45→12GB。建议 640-768²/rank16/swap32-40。
- **速度**：同架构 Krea-2 本机 54-70秒/步 → Qwen-2512 800步≈12-16小时。
- **许可**：Qwen 模型 Apache-2.0；musubi-tuner 无 LICENSE（商用注意）；ai-toolkit MIT、sd-scripts Apache-2.0。

## 三、数据集评估
- 可用池约30-60张合风格（CONCEPT/images 59、LOCAL-QUALITY 24、handpainted-v1 等），**0张带caption**。
- MVP 40-60张/正式80-150张；必须筛掉接触表/法线贴图/平滑3D/旧v4-v7风格/草地背景。
- Caption 策略：固定触发词 `siliconhp` + 逐字复用风格短句（style bible 第四节），删背景/光线词，`caption_dropout_rate 0.05-0.1`，`shuffle_tokens false`。

## 四、可执行方案
- **路线A（主线）**：musubi-tuner + 下bf16 + 40图/600-800步 MVP。准备4-8h + 下载1-3h + 训练12-16h + 评估2h = 2-3天。参数：768²/rank16/blocks_to_swap36/fp8_base+fp8_scaled/fp8_vl/AdamW8bit/lr1e-4/cosine/800步。
- **路线B（快速）**：sd-scripts SDXL LoRA 1-2h，**不能迁移到Qwen链**。

## 五、ROI 判断（核心）
| 方案 | 成本 | 判断 |
|---|---|---|
| 提示词+固定风格段+种子/参考图 | 0元/0.5-2h | **首选**——已有 style bible 可逐字复用段，STYLE-MATRIX 已证 checkpoint+prompt 能拉差异 |
| ControlNet/参考锁几何 | 一次配置 | 次选——机位/主体漂移是主痛点时 |
| Qwen-2512 LoRA | 60GB下载+2-3天 | 有条件——先40图MVP，盲评命中率明显超prompt-only才继续 |
| SDXL LoRA | 1-2h | 性价比最高但不兼容Qwen链，别当主线 |

**最终建议**：不要先训。先做一轮20图 A/B（prompt-only vs prompt+参考图）。真正杠杆是筛选后的风格纯数据集；若本地风格漂移>50%再启动Qwen LoRA MVP。

## 六、执行落地
与六专家融合结论一致：当前 CEIL-S1/S2 实测有手绘/3D 风格漂移（约 1/2 seed 偏3D），未到>50%但需警惕。先按提示词工程 v2（黄黑降级+手绘锁死）和 ComfyUI 专家 W1/W2 节点链做 A/B；若漂移持续，再按路线A准备数据集训练。
