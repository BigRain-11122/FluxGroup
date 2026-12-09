# 质量优先攻坚 v1（用户令 2026-12-07）

> 用户原话「我现在要的是质量，你不要管产量，把质量做好后再说」。
> 本件=从"穷举产量探索"转向"单张极致质量"的决策记录与执行口径。

## 一、已执行的"停产量"动作
- 停掉质量矩阵收割脚本（pythonw PID 已 kill）。
- 清掉 ComfyUI 队列里的 C04/D05 探索任务。
- 禁用 `FluxGroup-ComfyArbiter` 定时任务（State=Disabled），避免继续补 backlog 量产任务。
- 后续只跑单张精修，出图→自评→不过门继续调，不达质量不呈用户。

## 二、当前最佳基底与 3 残留
基底=CEIL2-S1/S2（2048²，六专家融合 prompt + W1 两阶段链），已达本地最高水准、跨 seed 稳定。
三残留（诚实）：①偏青蓝不够灰绿 ②笔触偏干净线稿不够厚涂 ③淡地面影。

## 三、质量攻坚手段（逐个上，不批量）
1. **①厚涂** → Clio 节点的 `Impasto` 风格（415种风格库，专为 Qwen 长上下文设计），ClioStyleEncode strength 0.6 注入 conditioning，保留六专家 prompt 的结构/配色只加厚涂。已提交 `qual_impasto.json`（QUAL-IMPASTO），冒烟 0 errors，等待出图。
2. **②灰绿** → ColorTransfer 节点（reinhard_lab 法）把成图主色匹配到灰绿参考板 `workflows/sage-green-ref.png`（色彩专家 hex 三面：#7A9083/#94A89A/#586B66 + 混凝土 #A89E8E）。
3. **③去影** → LayerStyle 3233★ 加载失败（其 __init__.py `except:pass` 吞掉子模块依赖错误），改用 PIL 后期处理遮罩去影（v7_postprocess.py 可扩展）或 prompt 层继续压制。
4. Stylebook（5节点已加载）：painting/impasto 风格 + cool/green finish modifier 作为 Clio 的补充或替代方案，视 #1 效果决定。

## 四、验收（不放宽）
过 `EVALUATION-Rubric-v1.md` 六面≥4、均分≥4.3、一票否决0，且三残留明显改善，才自评 PASS 呈用户。
不达标就继续调，不凑数、不批量铺量。

## 五、状态
2026-12-07 00:4x：QUAL-IMPASTO 出图中（Clio Impasto 0.6 + sage green prompt 修正 + 两阶段超分）。
