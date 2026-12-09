# 云端 Seedream Pro vs 本地 Qwen2512 严格对比 v1

> 2026-12-07。用户令「云端 seedpro 满意、本地不行，自己对比，要求本地还原甚至超越」。
> 方法：**同一 prompt 原样**（SINGLE-BUILDING-VARIANTS-v1.md §01 维修铺，2232字符工程规格）
> 云端 `seedream_pro`（task 6b159831...，透明底1024²） vs 本地 `Qwen2512+W1两阶段`（2048²）各出一张。
> 证据：`compare/CLOUD-seedpro-repair.png`、`compare/CMP-LOCAL-SEEDPRO-prompt_00001_.png`、`compare/SIDE-BY-SIDE.jpg`、`compare/compare.json`。

## 一、机械指标
| 指标 | 云端 | 本地 | 解读 |
|---|---|---|---|
| mean_sat | 32.99 | 33.76 | 饱和几乎一致——不是色彩参数问题 |
| teal_green占比 | 0.708 | 0.841 | 本地更偏青绿（过） |
| dark_ratio | 0.088 | 0.034 | 本地偏亮、缺深度 |
| 透明底 | 0.621 | 0.0 | 本地完全不透明（但这是工作流没开透明，非模型问题） |
| center_edge | 5.11 | 6.32 | 本地边缘密度高=更多硬线，不是更多笔触 |

## 二、目视差距（并排图直接可指认）
| 维度 | 云端 | 本地 | 差距根因 |
|---|---|---|---|
| 笔触 | 厚涂油画、色块堆叠、有笔痕方向 | 平涂CG、硬线描边 | 模型对"visible heavy brushwork"执行弱 |
| 配色 | 青灰绿+暖奶油+锈，克制高级 | 蓝白高饱和+青绿条纹篷 | **负面词 striped awning 被无视** |
| 光 | 洞口深、自阴影、无强投影 | 玻璃窗发光、巨大地面投影 | **负面词 window glow/cast shadow 被无视** |
| 结构细节 | 工具板/管线/补丁真实感 | 机械臂简陋、细节像画线 | 细节密度与"工程可信度"弱 |
| 整体气质 | 高级、被使用过、留白干净 | 廉价、玩具感、满 | 综合 |

## 三、核心根因（关键发现）
**同 prompt 下本地全面落于下风，但本地模型能力不差**（CEIL2 用六专家 prompt 出过高质量图）。
差异根源不是模型，是 **prompt 遵循力**：
- 工程规格长 prompt（2232字符、70-20-10色板、三段剪影、3-5 value bands、一堆 hex）超出了 Qwen2512 的有效指令容量；
- 负面词里明确写的 `striped awning / window glow / cast shadow in base colour` 全被无视——长负面词尾部指令权重衰减；
- 云端 Seedream Pro 对这类结构化长 prompt 遵循力强得多。

## 四、下一步（调研→测试→落地）
1. **提示词专家深研中**：Qwen 家族 prompt 敏感度/权重语法/负面词策略/本机节点增强（Krea2PromptWeight/Stylebook）。
2. **测试短描述性 prompt**：把工程规格压缩成 Qwen 训练分布内的描述性语言（主体+风格+色板+3个禁止项，<600字符），看遵循力是否回升。
3. **测试负面词精简**：把 1000+ 字符负面词压到核心 5-8 项前置。
4. **透明底**：在工作流加 isSegmentation 或抠图节点（rmbg_matte 本机有）。
5. 目标是本地 ≥ 云端，用并排图说话，不过门不呈。

## 五、门禁
本对比是 G-DESIGN 研究，最终产物仍不冒充 G-ART/资产。所有图/指标/并排板在 `CONCEPT/LOCAL-QUALITY/compare/`。
