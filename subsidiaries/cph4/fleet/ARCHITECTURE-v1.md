# 全集团分层架构 v1（2026-12-09）

> 本文件由 `subsidiaries/cph4/tools/fleet/arch_doc.py` 从 `ARCHITECTURE-v1.json` 渲染，**不要手改**；改架构只改 JSON 再重跑。

> 机检：`python subsidiaries/cph4/tools/fleet/arch_check.py --check`（rc 0 通过 / 2 有错）。

> 目的：全集团分层架构：两条线 → 层(L0~L6) → 模块/产线。每层可并行推进，写集按前缀独占；层是本文件与各 module.json 的机器字段，不是文档口号。

---

## 一、两条线

| 线 | 名称 | 目录 | 仓库 | 正典 |
|---|---|---|---|---|
| A | 硅基宇宙 / Silicon Universe | `silicon-earth` | 主仓 | `silicon-earth/docs/ARCHITECTURE-MODULES-v1.md` |
| B | 子公司条线 / Subsidiary Lines | 见下表 | 见下表 | 本文件 |

---

## 二、线 A：硅基宇宙（七层 · 19 模块）

模块由各 `silicon-earth/modules/*/module.json` 的 `layer` 字段定义；机检 `silicon-earth/tools/module_map.py`。

| 层 | 名称 | 模块 | 可并行 | 硬约束 |
|---|---|---|---|---|
| L0 | 契约层 | f1-contracts | 1 | 串行·冻结窗口 |
| L1 | 世界内核 | w1-regions · w2-clock · w3-settle · w4-history | 4 | 写集并行·推进串行 |
| L2 | 居民与交互 | p1-resident · v3-interact | 2 | 派生数据禁手写 |
| L3 | 内容生产 | r1-intake · r2-translate · a1-tile · a2-bake | 4 | GPU 排队 |
| L4 | 世界装配 | a3-scene · a4-engine | 2 | engine 单实例 |
| L5 | 服务与验收 | f2-service · f4-qa · f5-onboard | 3 | 门禁须自检 |
| L6 | 商业 | b1-output · b3-archive · b4-billing | 3 | 账本只追加 |

---

## 三、线 B：四个子公司

### 金融 / FLUX Quant

目录：`quant` ｜ 仓库：BigMoney ｜ 正典：`subsidiaries/quant/README.md` ｜ **可并行单元：6**

| 层 | 名称 | 模块 | 写集 |
|---|---|---|---|
| L0 | 数据 | **market-data** 行情/面板/债券/户籍数据<br>**vendor** 第三方工具栈 | `subsidiaries/quant/bigmoney/data`<br>`subsidiaries/quant/toolstack` |
| L1 | 引擎（因子/回测/执行规则） | **engine** factors/backtester/exit_rules/futures_runner | `subsidiaries/quant/bigmoney/engine` |
| L2 | 策略与配置 | **config** 参数网格/车道配置 | `subsidiaries/quant/bigmoney/config` |
| L3 | 实盘与日报 | **ops-docs** 车道记录/日报/CEO 批准 | `subsidiaries/quant/bigmoney/docs` |
| L4 | 内容交付 | **content** 内容与交付产物 | `subsidiaries/quant/bigmoney/content` |

### 自媒体 / FLUX Media

目录：`media`、`cangku` ｜ 仓库：BigStream ｜ 正典：`subsidiaries/media/README.md` ｜ **可并行单元：8**

| 层 | 名称 | 模块 | 写集 |
|---|---|---|---|
| L0 | 选题与脚本 | **script** 选题/剧本/分镜<br>**repo-ops** 仓管与雷达 | `subsidiaries/media/releases`<br>`cangku` |
| L1 | 关键帧 | **kf** 出图与选帧 | `subsidiaries/media/style-recon-20261130` |
| L2 | 动态 | **i2v** 图生视频 | `subsidiaries/media/3d-probe-20261204` |
| L3 | 剪辑与调色 | **edit** 剪辑/调色/成片 | `subsidiaries/media/StylizedTerrain` |
| L4 | 音频 | **audio** 配音/配乐/混音 | `subsidiaries/media/login-masters` |
| L5 | 包装 | **package** 字幕/封面/图集 | `subsidiaries/media/logs` |
| L6 | 发布与数据 | **publish** 分发/回执/数据 | `subsidiaries/media/silicon-earth` |

### 游戏 / FLUX Gaming

目录：`gaming` ｜ 仓库：BigGame ｜ 正典：`subsidiaries/gaming/README.md` ｜ **可并行单元：7**

| 层 | 名称 | 模块 | 写集 |
|---|---|---|---|
| L0 | 设计 | **design** GDD/关卡/数值 | `subsidiaries/gaming/pixel-bastion-live` |
| L1 | 玩法 | **gameplay** 核心循环与系统 | `subsidiaries/gaming/work/GimmeAll/Assets` |
| L2 | 表现 | **present** 美术/动画/UI | `subsidiaries/gaming/work/GimmeAll/Design` |
| L3 | 资产 | **assets** 模型/贴图/音频依赖 | `subsidiaries/gaming/work/GimmeAll/Packages` |
| L4 | 工程 | **build** 团结工程与构建 | `subsidiaries/gaming/work/GimmeAll/ProjectSettings` |
| L5 | 验收 | **qa** 测试/性能/合规 | `subsidiaries/gaming/work/GimmeAll/docs` |
| L6 | 发布 | **ship** 产物与商店物料 | `subsidiaries/gaming/work/GimmeAll/Build` |

### CPH4 实验室 / CPH4 Labs

目录：`cph4` ｜ 仓库：FluxGroup ｜ 正典：`subsidiaries/cph4/LAB-CHARTER.md` ｜ **可并行单元：7**

| 层 | 名称 | 模块 | 写集 |
|---|---|---|---|
| L0 | 契约与标准 | **contracts** 契约/标准/冻结窗口 | `subsidiaries/cph4/fleet` |
| L1 | 研究 | **research** 前沿调研与 R- 件 | `subsidiaries/cph4/research` |
| L2 | 模型与算力 | **models** 本地模型/算力调度 | `subsidiaries/cph4/oss-harvest` |
| L3 | 管线与 SOP | **pipeline** 2D/动作/城市程序化 SOP | `subsidiaries/cph4/registry` |
| L4 | 工具与门禁 | **tools** 全集团脚本与闸 | `Tools` |
| L5 | 知识资产 | **knowledge** 雷达/技能库/专家库<br>**canon** 正典与议事 | `skills`<br>`subsidiaries/cph4/canon`<br>`agents` |

---

## 四、规则（机检会拦）

- R1 一个模块只属于一层；写集按路径前缀独占，跨层只能读上层产物 + 走 L0 契约
- R2 每个子公司至少 3 层、每层至少 1 个模块；每层可并行单元数=该层模块数
- R3 新增模块五问：属哪层/写集是否相交/依赖谁/与谁并行/第一件可验收产物
- R4 物理瓶颈优先于机器数：engine 单实例、世界推进串行、GPU 单卡
- R5 本文件、LINES-v1.json、各线 README 三处必须一致（arch_check 机检）

---

## 五、并行度总账

| 线 | 可并行单元 |
|---|---|
| A 硅基宇宙 | 19 |
| B 子公司条线 | 28（金融 6 / 自媒体 8 / 游戏 7 / CPH4 实验室 7） |
| **合计** | **47** |

真实瓶颈不是单元数，是：**engine 单实例（L4=1）**、**世界推进串行（L1=1）**、**GPU 单卡**。

---

## 六、仪器

`bash`
python subsidiaries/cph4/tools/fleet/arch_check.py            # 一屏：线 → 子公司 → 层/单元
python subsidiaries/cph4/tools/fleet/arch_check.py --check    # rc 0 / 2
python subsidiaries/cph4/tools/fleet/arch_check.py --check --strict-paths  # 路径不在盘上也判错（配齐了的机器/发布前用）
python subsidiaries/cph4/tools/fleet/arch_check.py --selftest # 负控：空写集必红 / 路径缺默认记警 / --strict-paths 必红
python silicon-earth/tools/module_map.py --check  # 线 A 模块分层
``
