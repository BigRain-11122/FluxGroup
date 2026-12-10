# Clio Impasto 注入评估 v1（质量门负例）

> 2026-12-07。对象 QUAL-IMPASTO（ClioStyleEncode style=Impasto strength=0.6 替换正向 conditioning + 六专家prompt + W1两阶段 + 2048²）。
> 产物 `subsidiaries/media/silicon-art/local-quality-test/quality-first/QUAL-IMPASTO.png`。

## 判定：FAIL —— Clio Impasto 0.6 是失败配方，不作为产线默认

### 实测退化（对比 CEIL2 基底）
| 维度 | CEIL2 基底 | QUAL-IMPASTO | 判定 |
|---|---|---|---|
| 机位/剪影 | three-quarter 等距、单栋完整 | **侧面平视、主体被切成两栋** | 严重退化 |
| 色板 | 低饱和青灰绿+暖橙点缀 | **高饱和青蓝+橙红横梁** | 严重退化 |
| 地面/背景 | 纯米白底淡影 | **完整地面+草+电线杆** | 退化 |
| 笔触 | 干净线稿偏平 | 云层/墙板有笔刷感 | 唯一改善 |

### 根因
ClioStyleEncode 的 Impasto 风格 prompt（`Style: Impasto: ...`）在 strength 0.6 下**冲掉了六专家 prompt 的结构/配色约束**——风格 token 权重过高，Qwen 优先执行"厚涂风格"而牺牲了机位/色板/构图。这与美式三维动画工作室专家"品牌词导致主体漂移"是同类现象：强风格描述会盖过结构描述。

### 对产线的价值
这是**质量门负例**：证明"局部维度改善（笔触）但整体退化"的图必须被拦住。产线的机械闸必须包含：
- 机位/剪影闸：主体占屏比 + 是否单栋（可用边缘密度+连通域代理）
- 色板闸：mean_sat 超阈值（本图 sat 会远高于 CEIL2 的 ~21）直接判负
- 背景闸：纯底 vs 有地面（像素直方图下部区域方差）

### 产线默认配方决定
**不用 Clio**。默认=六专家 CEILING-PROMPT-v1 + W1 两阶段超分（CEIL2 配方），质量稳定且两 seed 一致。厚涂残留列为已知限制，不再用会破坏整体的强风格注入去换。若后续要解决厚涂，走 LoRA 微调路线（专家判定需 2-3 天），不在无人产线里冒险。
