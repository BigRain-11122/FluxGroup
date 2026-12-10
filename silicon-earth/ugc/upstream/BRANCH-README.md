# 硅基未来世界（Flux）

> 现实与硅基双向嵌入、可持续运行的虚拟世界。城市是首域（Domain-01）。

## 目录

| 目录 | 内容 |
|---|---|
| `world/` | 世界模型、UGC 战略与工具 |
| `silicon-earth/world/ugc/` | **地块工坊**（UGC 编辑器、规则引擎、测试） |
| `research/` | 调研（团结引擎、暴雪编辑器、非 Unity 方案） |
| `commerce/` | 商业化（交换层） |
| `subsidiaries/cph4/` | 机队与治理 |
| `hardware/` | 硬件档案 |

## 快速开始：地块工坊

双击 `silicon-earth/world/ugc/demo/index.html`（零依赖，浏览器直接打开）。

- 左键放置 / 右键删除 / 滚轮缩放 / 中键平移
- 点已有物体 = 选中，`V` 换配色、`Ctrl+D` 复制、`Del` 删除
- 顶栏「高度」切换街区/区域/世界视角

## 校验与测试

```bash
cd silicon-earth/world/ugc
node test/run-tests.mjs        # 规则回归（17 用例）
node test/run-all.mjs --level unit
node tools/judge.mjs           # 自动判官（测试 + 契约）
```

## 开发循环（自动化）

- `Flux-UGCDevLoop`：每分钟生成任务单（静默）
- `Flux-UGCLoopGuard`：每 15 分钟守护（心跳/自愈）
- `tools/ugc-auto-worker.ps1`：用 Codely 无头执行任务单（带七道护栏）
- 队列：`silicon-earth/world/ugc/work/loop/QUEUE.md`

## 文档索引

| 主题 | 文件 |
|---|---|
| UGC 战略 | `silicon-earth/world/ugc/UGC-STRATEGY-v1.md` |
| 尺度阶梯 | `silicon-earth/world/ugc/UGC-SCALE-LADDER-v1.md` |
| 平台架构 | `silicon-earth/world/ugc/UGC-PLATFORM-ARCH-v2.md` |
| 决策委员会 | `silicon-earth/world/ugc/UGC-DECISION-COUNCIL-v2.md` |
| 测试策略 | `silicon-earth/world/ugc/TEST-STRATEGY-v1.md` |
| 24h 风险模型 | `silicon-earth/world/ugc/UGC-24H-RISK-MODEL.md` |
| 需求台账 | `silicon-earth/world/ugc/REQUIREMENTS-TRACKER.md` |

## 机器间同步：硅基世界 UGC 产线（2026-12-03 起，其他机器从这里接）

> 本机 bm-b 产出，全部已推到 `FluxGroup` 的 `codex/ugc-import` 分支（目录 `silicon-earth/world/ugc/`）。拉取后先读下面三份。

| 主题 | 文件 |
|---|---|
| **总目标与路线图** | `silicon-earth/world/ugc/NORTH-STAR-v1.md` |
| **UGC 资产底层框架**（一件资产是什么、七段五关、三条闭环、已定裁决） | `silicon-earth/world/ugc/UGC-ASSET-FRAMEWORK-v1.md` |
| **本地产线寻优闭环**（怎么跑实验、指标、配方） | `silicon-earth/world/ugc/UGC-LOCAL-LINE-LOOP-v1.md` |
| **实验台账 / 当前最优配方** | `silicon-earth/world/ugc/work/sd-lab/LEDGER.md` · `recipes.json` |
| 活的世界：24h / 实时阴影 / 四季 / 天气 | `silicon-earth/world/ugc/UGC-DYNAMIC-LIGHT-WEATHER-v1.md` |
| 资产分类：平铺 / 散布 / 模块 / 定制 | `silicon-earth/world/ugc/UGC-ASSET-TAXONOMY-v1.md` |
| 体素 G-buffer 工具（机位与距离参数化） | `silicon-earth/world/ugc/tools/voxel-gbuffer.mjs` |
| 本地生图工具（批量 / ControlNet / LoRA / 重绘 / 干净底） | `silicon-earth/world/ugc/tools/sd/README.md` |
| 进度唯一真源 | `silicon-earth/world/ugc/work/loop/QUEUE.md`（阶段八：M58–M73） |

口径：机位 60° 正北、正交；源密度 96 px/m（tile 12m = 1152px）；资产必须机位一致、背景干净、不带时刻色。

## 红线

- 不卖胜负、不卖焦虑、不做概率抽卡、不卖地
- 凭证文件（`*.properties`）永不入库
