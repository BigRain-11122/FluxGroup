# FluxGroup — 超体宇宙集团 / FLUX Group

> This repository is the brand and project root for the group.
> Any AI or human opening this file should immediately understand who we are.
>
> CEO 宣言（2026-09-23）：**这就是我的 FLUX 集团——创新元宇宙，超体能量。**
> 运转模式（CEO 定）：**AI 赋能自治** —— CEO 只做决策、发号施令、定方向；子公司自动运作、运转、迭代。

> **要干活/要查东西，先看 [REPO-MAP.md](./REPO-MAP.md)** —— 那是给机队的操作总图
> （东西在哪 / 谁说了算 / 怎么自查 / 已知缺口）。本文件只讲品牌与身份。

## Identity at a glance

| Layer | English | Chinese | Role |
|---|---|---|---|
| Group (parent) | FLUX Group | 超体宇宙集团 | Main brand — flow of data / capital / traffic |
| R&D core | CPH4 Labs | CPH4 实验室 | AI engine / origin explosion |
| Line 1 | Silicon Universe | 硅基宇宙 | 团结 URP 世界 + 居民人口（silicon-earth / world） |
| Line 2 | Subsidiary lines | 子公司条线 | 金融 · 自媒体 · 游戏 · CPH4 实验室（实验室含雷达/技能库/专家库） |

Full naming rationale and rules: see [BRAND.md](./BRAND.md).

## Core philosophy (超体 canon · Rain 润泽万物)

- Time is our only real currency.
- Knowledge is unbounded — passed on, never hoarded.
- 无处不在：超体的完成态是化入日常。
- Rain 润泽万物：流到之处，万物生长。

FLUX = the flowing process (data flow, capital flow, traffic flow).
CPH4 = the origin substance that triggers the explosion (our AI engine).
Narrative: from one drop of CPH4, flow outward into the infinite universe.

## Slogans

- Flux is Everything (流即万物)
- Nourish everything (润泽万物 · Rain)
- From origin to infinity (从原点流向无限)

## Visual tone

Minimal black/white, monospaced sans-serif, large whitespace.
Reference: OpenAI / Anthropic restraint.
Mark: a single point (CPH4) radiating outward into flow (FLUX).

## Directory layout

```
FluxGroup/                     （2026-12-09 实测；完整总图见 REPO-MAP.md）
├── README.md                  <- this file (entry point)
├── BRAND.md RULES.md NOW.md CODELY.md AI.md
├── REPO-MAP.md                <- 给机队的操作总图（东西在哪/谁说了算/怎么自查）
├── subsidiaries/cph4/                      <- CPH4 Labs 中枢：治理/调度/记忆/审计/正典（L0）
├── subsidiaries/cph4/docs/                      <- 令台账 orders.md / 决策 / 文档（L0）
├── subsidiaries/cph4/docs/AI-KB/                     <- 知识库（L0）
├── subsidiaries/cph4/tools/                     <- 全集团共享脚本与 git 门禁 hooks/（L9）
├── subsidiaries/cph4/skills/  subsidiaries/cph4/agents/           <- 技能库（321）/ 智能体库（121）（L9）
├── silicon-earth/             <- 线1 硅基宇宙（L1）
│   ├── engine/                <-   团结 URP 工程（世界本体）
│   └── world/                 <-   UGC 内容侧：概念/资产/测试/tuanjie 原型
├── subsidiaries/media/                     <- 自媒体素材与产线（主体 gitignored，只跟踪清单）（L4）
├── subsidiaries/media/cangku/                    <- 自媒体仓管 + 仓库雷达（L4）
├── subsidiaries/quant/                     <- BigMoney 量化（独立 git，主仓只登记）（L5）
└── .codely-cli/               <- AI 工具状态（会话/记忆）

仓内本地、不入 git：_attic/ _data/ build/ subsidiaries/media/ 大件 .codely/ silicon-earth/engine/.codely-cli/
独立 git 子仓（主仓只登记）：subsidiaries/compute/BigCompute subsidiaries/domain/BigDomain silicon-earth/life/BigLife
                              subsidiaries/quant/bigmoney subsidiaries/gaming/work/.../GimmeAll
```

When an AI or human joins, read in this order:
1. `/README.md`
2. `/BRAND.md`
3. `/subsidiaries/cph4/docs/philosophy.md`
4. `/RULES.md`
5. The target line's `README.md`

HQ-layer operators additionally read: `/subsidiaries/cph4/docs/governance.md`.
