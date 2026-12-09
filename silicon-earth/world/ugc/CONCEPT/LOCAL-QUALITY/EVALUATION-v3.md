# 本地生图评估 v3 · Qwen v7 impasto 假设验证

> 2026-12-06。对象：V4Q-REPAIR（旧词表）vs V7I-S1（新六段式词表），同一 Qwen-2512 Turbo 2steps 链。
> 判据：`EVALUATION-Rubric-v1.md` 六面 0–5，均分 ≥4.3、六面 ≥4、一票否决 0 才呈审。

## 1. 对照结果

| 图 | 词表 | 构图 | 未来科技 | 废土可读 | 干净度 | 笔触 | 情绪 | 均分 | 一票否决 |
|---|---|---|---|---|---|---|---|---|---|
| V4Q-REPAIR | 旧（短 prompt） | 4.5 | 4.5 | 4 | 4.5 | 3.5 | 4.5 | 4.25 | 无 |
| V7I-S1 | 新六段式 impasto | 4.5 | 4 | 3.5 | 3.5 | **4.5** | 3.5 | 3.92 | cyan 铺满接近红线 |

## 2. 诚实结论

**厚涂假设：部分成立。**
- ✅ `oil-on-canvas` / `impasto` / `hard-edged brush breaks` 确实把 Qwen 从"干净数字绘"推向厚涂：V7I-S1 的地砖、墙面、工具架有明显笔刷纹理与边缘碎笔，笔触面从 3.5→4.5。
- ❌ **配色失控**：新词表里 `one unlettered cyan status strip` 被 Qwen 放大成**大面积 cyan 条纹铺满整个建筑**，踩到 rubric 一票否决「赛博霓虹高饱和铺满」的边界；同时暖 cream 主导被削弱，整体偏冷偏灰，日式手绘动画导演暖调丢失，情绪面从 4.5→3.5。
- ❌ 废土可读与干净度下降：新加的 `film grain` / `tool marks` 让画面略脏，但没有明确的"补丁/缺失模块"焦点。

**净结果：新词表笔触赢、配色输，均分反而低于旧词表，不呈审。**

## 3. 修正动作（下一轮）

1. `[T]` 段：`one unlettered cyan status strip` → `one small unlettered cyan indicator light`（strip→small light，防止放大成整条带）。
2. `[L]` 段：提高暖调权重，前置 `dominant warm cream and sunlit concrete`；把 `70% warm neutral` 提前到段首。
3. `[Q]` 段：`optical film grain` 降为 `subtle film grain`，避免过脏。
4. 加负面：`full cyan band, cyan stripe across building, cool grey cast`。
5. 同一 seed 252101/252102 重跑 2 张，验证配色回归后再判。

## 4. 门禁状态

- 两张均为 G-DESIGN 概念候选，**不呈 CEO、不冒充 G-ART/资产**。
- B7 保持 CONCERNS（本地质量链仍在迭代，未过 rubric）。
- 机位 digest 不变，本评估不翻 D24。
