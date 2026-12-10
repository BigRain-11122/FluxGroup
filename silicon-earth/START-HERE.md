# START HERE · 新 AI / 新机器，只读这一页

> 读完约 5 分钟。读完先跑一条命令：**`python tools/ready.py`**。
> 它说"就绪"，你才开工；它说"未就绪"，照它给的下一步做。

---

## 一 三十秒：这是什么

硅基地球是一款团结引擎驱动、Steam 优先、面向多平台的文明生活游戏。真人与硅基居民在同一世界生活和行动。世界会自主生长，玩家创作通过实际采用成为历史。

接手先看 [CHARTER](CHARTER.md) 的世界公理与首个可玩验证，再看 [DECISIONS D13](DECISIONS.md#d13-产品方向与首个可玩验证2026-12-03) 和 [ROADMAP](ROADMAP.md) 的当前优先级。六个体验入口仍可供设计选用。
---

## 二 五分钟：世界最短设定

| 概念 | 一句话 |
|---|---|
| 区域 | 九块：六块住人的 + 三块烂地 |
| 状态 | 在长 / 在修 / 在等 / 在散 / 停摆；由数值推导，**不许手填** |
| 人 | 居民户籍涵盖创始 27 人及后续人口，每位居民有自己的处境 |
| 时间 | 一天一拍，逐日推进；空拍也算数 |
| 事件 | 每天一条，分建/帮/传/修/天气/断电；同区事件挂因果 |
| 记忆 | 记得什么、缺了哪段、缺了之后认不出谁 |

**两条不能违背的**：硅基生命由人类的使用沉淀而成；死亡是记忆断裂，不是消失。

---

## 三 你现在能做什么，不能做什么（硬边界）

**先分清你手上是哪种活：改代码，还是推进世界。**

| 你手上的活 | 能做 | 不能做 |
|---|---|---|
| 改代码（模块开发） | **按模块并行**：独立分支与工作区，只写各自 `module.json` 的 `writes` | 跨模块写别人的目录；改 `CONTRACTS/` |
| 推进世界（engine / settle / derive） | 一台机器、一个会话、串行 | 两台机器各自推进世界；两个会话同时推进 |
| 提交合并 | 一任务一分支，总控 `--no-ff` 合 | 自己合进 main；rebase 别人已推的历史 |

**超出边界的任何做法，不是效率问题，是数据问题。** 原因见 `DECISIONS.md` D3/D7，并行细则见 `PARALLEL.md`。

---

## 四 仓库在哪

- git 根：**本机 FluxGroup 克隆根目录**（远程 `git@github.com:BigRain-11122/FluxGroup.git`）
- 本项目：**克隆根下的 `silicon-earth/`**
- **所有命令都在 `silicon-earth` 目录下执行。**

```bash
cd silicon-earth  # 从实际的 FluxGroup 克隆根进入
python tools/ready.py
```

---

### Git 获取入口

- `origin/silicon-earth` 是硅基世界的远端交付基线，按可验收提交更新。新任务从总控指明的发布提交建独立分支。
- `origin/main` 是集团集成线。硅基世界发布以集团最新基线为起点，只纳入本项目和对应正典的改动。
- `origin/silicon-earth-state-20261127` 是历史运行数据交接记录。代码从交付基线获取。正式世界运行数据由指定写者另行交接。

在已有 FluxGroup 克隆中执行 `git fetch origin`，再用 `git switch -c codex/<任务名> origin/silicon-earth` 建开发分支。接手时核对任务本身要求的提交；首次就绪检查生成本地开发世界。

## 五 接手与交付

先取得总控指定的基线提交和任务号。在完整集团克隆根按集团规则运行 `subsidiaries/cph4/tools/git-setup.ps1`（macOS 用 `subsidiaries/cph4/tools/git-setup.sh`），再进入本目录做自检。就绪初始化生成的是开发世界；真实世界交接需要另外取得运行时备份并由指定 writer 恢复。总控统一登记和串行更新共享任务板，各独立机器用本地任务副本或经总控交接。现有任务板上的任务是运营验收，首街区域视图集成须由总控先登记任务和权威验收，再领取。

## 文档导航与命名

- **现行正典**：CHARTER 定方向，DECISIONS 定生效裁决，ROADMAP 定当前阶段。DOMAINS 记录上下游与商业验证。
- **开工与交付**：START-HERE、HANDBOOK、PARALLEL。模块名按 `modules/m-<域>-<序号>-<职责>/`，目录内由 `module.json` 声明读写与验收，`MODULE.md` 留给交接。
- **详细设计与版本历史**：DESIGN 放候选或专项稿，旧稿标题保留历史与现行指针。CONTRACTS 是跨模块协议。REPORTS 收验证证据，archive 与 DESIGN/_archive 收已退役材料。
- **机器生成与本地状态**：MODULES 由工具生成，STATUS、世界运行数据、缓存和构建产物遵守 .gitignore。新建文件用 ASCII 名称，版本稿沿用既有文件名规则，已有引用用 Git 跟踪迁移。

以下命令中的任务号和身份由实参替换。

```bash
# 0 就绪自检：环境、契约、数据、派生内容一次查完
python tools/ready.py

# 1 读（只读三样，别通读全仓）
#   START-HERE.md → modules/<你的模块>/module.json → CONTRACTS/

# 2 领活（2 小时租约）
python tools/world_ops.py claim <已分派任务号> agent-你的名字

# 3 看自己的活：该读什么、该跑什么、只许写哪里
python tools/agent_ops.py status agent-你的名字

# 4 做：只写 module.json 里 writes 声明的路径；每步查一次越界
python tools/agent_ops.py guard --agent agent-你的名字

# 5 交：guard + 派生一致性 + verify 三道门都过才算交付
python tools/deliver.py <已分派任务号> agent-你的名字

# 6 提交：不提交会挡住下一个领活的人
git add -A -- .          # 只暂存 silicon-earth；禁止在仓库根用 git add -A
git commit -m "T03: <一句话说清意图>"
```

**接别人没做完的活**：`python tools/agent_ops.py takeover T03 agent-你的名字 "接手说明"`
**做不完要交班**：`python tools/agent_ops.py handoff T03 agent-你的名字 "做到哪、卡在哪、下一步"`

---

## 六 五条红线

1. **只写自己模块 `writes` 里的路径。** `guard` 会查。
2. **不领活不开工。**
3. **不手写派生数据**（记忆、结算、关系）——它们是程序从事件流派生的。
4. **不为了变绿改验收标准。**
5. **真实世界只有一个 writer**（模块代码可以独立并行）。

---

## 七 交付长什么样

一条命令 + 一个退出码，其余由工具给：

```
python tools/deliver.py <已分派任务号> agent-你的名字
→ ✓ T03 交付通过（... → rc=0），状态 done
```

**贴输出不算交付，退出码为 0 才算。**

---

## 八 卡住了找谁

| 情况 | 找谁 |
|---|---|
| 要改 `CONTRACTS/`、`MODULES.md`、`HANDBOOK.md` | 总控 |
| 要改别人的模块 | 总控 |
| `verify` 和验收标准打架 | 总控 |
| 新增开发机器 | 总控登记到 PLAN 和任务板 |
| 没实现的愿景 | 看 `BACKLOG.md`，不是今天的活 |

---

## 九 想知道"为什么会这样"

按需读，不要默认全读：

- `DECISIONS.md` —— 六条硬裁决（布局、状态不进 git、单 writer、并行撤回…）
- `HANDBOOK.md` —— 流程 / 分工 / 仓库 / 提交，全在一页
- `HANDBOOK.md` 第八节 —— 哪些旧规矩已经接进代码
- `modules/m-p1-resident/README.md` —— 居民智能体接手第一页（户籍/记忆/关系/行为）
- `REPORTS/` —— 测试与评审记录
