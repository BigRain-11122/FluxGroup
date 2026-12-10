# 新机 30 分钟接入清单 · silicon-earth

> 面向：一台新机器 / 一个新会话，从零到能领活、能交付。
> 用法：按 1→5 顺序执行。每步都有**可复制命令**与**期望输出**；不装任何东西。
> 想一条命令核对：`python modules/m-f5-onboard/check_onboard.py`（6 项全 PASS 才算就绪，rc=0）。
> 命令默认在 **`silicon-earth/`** 目录下执行（不是仓库根）。下文只写 `python`；macOS / Linux 换成 `python3`。

**时间预算**：环境 5′ → 仓库 8′ → 契约与数据 8′ → 领活 4′ → 交付 5′。

---

## 0 先看：哪些步骤因机器不同而不同

| 项 | Windows | macOS | Linux |
|---|---|---|---|
| Python 命令 | `python` | `python3` | `python3` |
| 一次性 git 钩子配置 | `powershell -ExecutionPolicy Bypass -File subsidiaries\cph4\tools\git-setup.ps1` | `sh subsidiaries/cph4/tools/git-setup.sh` | `sh subsidiaries/cph4/tools/git-setup.sh` |
| 控制台编码 | 默认 **cp936/GBK**；先 `$env:PYTHONUTF8=1` | 默认 UTF-8 | 默认 UTF-8 |
| 路径写法 | `D:\...`（脚本内部会自己推导，命令里少写死路径） | `/Users/...` | `/home/...` |
| 运行 POSIX 钩子需要 | Git for Windows 自带的 `sh.exe` | 系统自带 | 系统自带 |
| 换行 | 仓库对 `*.py`/`*.sh` 已强制 LF；**别改** `core.autocrlf` | 同左 | 同左 |

> ⚠ **编码这条是真踩过的坑（B25）**：Windows 控制台/`locale` 默认 GBK。子进程若以 `text=True` 捕获而不指定 `encoding`，输出里一旦出现 `✓`、emoji 等非 GBK 字符，读线程就抛 `UnicodeDecodeError`（结果 rc 仍正确，但报错、输出被吞）。仓库工具已统一 `encoding="utf-8", errors="replace"`；你自己写工具时照这个口径，否则就是复发。
>
> 只要不写 `text=True` 却漏 `encoding`，跨平台就是一致的。

---

## 1 环境确认（约 5 分钟）

### 1.1 Python ≥ 3.8

```bash
python --version
```

期望：`Python 3.8.x` 或更高（本机实测 `Python 3.14.10`）。低于 3.8 直接升级，别绕。

macOS / Linux：

```bash
python3 --version
```

### 1.2 git 可用

```bash
git --version
git rev-parse --is-inside-work-tree
```

期望：`git version 2.x`；第二条在**克隆目录内**返回 `true`（新机器还没 clone 时先跳过第二条）。

### 1.3 控制台编码（仅 Windows 需要）

```powershell
$env:PYTHONUTF8=1
python -c "import sys; print(sys.stdout.encoding)"
```

期望：`utf-8`。
若显示 `gbk`，说明没生效：用上面的 `$env:PYTHONUTF8=1`（只影响本窗口），或 `chcp 65001`。

macOS / Linux 一般已是 `utf-8`，同样跑一次确认即可。

---

## 2 仓库就位（约 8 分钟）

### 2.1 clone 整个集团仓库（不是只 clone silicon-earth）

```bash
git clone git@github.com:BigRain-11122/FluxGroup.git
cd FluxGroup
```

期望：clone 完成；`ls`（Windows `dir`）能看到 `silicon-earth/`、`subsidiaries/cph4/tools/`、`subsidiaries/cph4/` 等顶层目录。

### 2.2 装 git 钩子（新克隆必须做一次，幂等）

Windows：

```powershell
powershell -ExecutionPolicy Bypass -File subsidiaries\cph4\tools\git-setup.ps1
```

macOS / Linux：

```bash
sh subsidiaries/cph4/tools/git-setup.sh
```

期望（末行）：

```
结论：本克隆已按集团规则配好
```

中间应出现 `OK core.hooksPath=subsidiaries/cph4/tools/hooks`。**不做这步 = 体积门禁/路径门禁全部失效。**

### 2.3 建独立工作区（一任务一分支，别在主工作树直接改）

推荐用 worktree（本仓库的并行方式）：

```bash
git worktree add ../wt/<你的名字> -b feat/<车道a|b|c|d|e>-<主题> origin/silicon-earth
cd ../wt/<你的名字>/silicon-earth
```

期望：`Preparing worktree (new branch 'feat/...')` + `HEAD is now at ...`，然后你位于 `.../wt/<你的名字>/silicon-earth`。

也可以直接在克隆里开分支（适合单人串行）：

```bash
git switch -c codex/<任务名> origin/silicon-earth
cd silicon-earth
```

> 差异点：worktree 的根是**克隆根**，项目目录是它下面的 `silicon-earth/`（两条路径别搞混）。

### 2.4 确认站位

```bash
git rev-parse --abbrev-ref HEAD
git rev-parse --short HEAD
```

期望：分支名是你的 `feat/...` 或 `codex/...`；短 sha 与总控给你的基线一致。

---

## 3 契约与数据就绪（约 8 分钟）

### 3.1 初始化开发世界（仅首次；生成的都是 .gitignore 里的运行态）

```bash
python tools/setup.py
```

期望（二选一）：

```
✓ 已初始化：events.jsonl、time.json
✓ 运行时状态齐全，无需初始化
```

> 为什么需要：`time.json` / `state.json` / `people.json` 等运行态**不进 git**，新克隆本来就没有。

### 3.2 契约文件在位

```bash
python -c "import os; print(sorted(os.listdir('CONTRACTS')))"
```

期望：包含 `world.schema.json`、`module.schema.json`、`verify.json`（共 9 个 `.json`）。
缺任何一个 → 不要手补，重新 `git fetch origin` 并 checkout `origin/silicon-earth`，或找总控。

### 3.3 契约与数据校验

```bash
python tools/world_ops.py validate
```

期望：最后一行以 `✓` 开头且含「全部通过」，rc=0：

```
  区域 9 · 人 …… · 记忆 …… · 事件 …… · 关系 ……
  模块 19 个登记，其中可执行 9 个

✓ 19 个模块 · 契约 · 单写者 · 外键 · 事件流 全部通过
```

> 数字随开发世界不同，**只认 `✓` 那行和 rc=0**。
> 若报 `✗ 发现 N 个问题：- 缺 people.json` → 回 3.1 跑 `setup.py`。

### 3.4 派生内容与重算一致

```bash
python tools/check_state.py
```

期望：`✓ state.json 与重算一致（第 0 天 · 9 块区域）`

### 3.5 模块并行计划自洽

```bash
python tools/plan_check.py
```

期望：

```
模块=19  在飞=1/4  机器=5
结论：通过
```

### 3.6 车道看板（注意 rc 语义）

```bash
python tools/lanes.py --check
```

期望：打印看板。**退出码**：

| rc | 含义 | 能不能开工 |
|---|---|---|
| `0` | 干净 | 能 |
| `1` | 有告警（分支落后 / 看板过期 / 有未提交改动） | 能，但先看告警 |
| `2` | 有撞车（两条分支改同一文件 / 模块写集相交） | **停**，找总控 |

> 差异点：Windows PowerShell 查看上一条退出码用 `$LASTEXITCODE`；bash 用 `echo $?`。

---

## 4 领活（约 4 分钟）

### 4.1 领一个已分派的任务（2 小时租约）

```bash
python tools/world_ops.py claim T03 agent-<你的名字>
```

期望：`✓ T03 已由 agent-<你的名字> 领取，租约 2 小时`，rc=0。

常见拒绝（都不是环境问题，是流程）：

| 输出 | 含义 |
|---|---|
| `✗ T03 的前置未完成：[...]` | 先做前置任务 |
| `✗ T03 已被 xxx 领走，租约到 …` | 等租约到期或用 `takeover` |
| `✗ 模块 m-xxx 已由 xxx 持有（T..），同模块同时只许一人` | 同模块串行 |

### 4.2 看自己的活

```bash
python tools/agent_ops.py status agent-<你的名字>
```

期望：列出该读什么、该跑什么、只许写哪些路径。没活时输出「手上没有活。去 TASKS.json 里找 status=todo 的，用 claim 领。」

---

## 5 交付（约 5 分钟）

### 5.1 每步查一次越界

```bash
python tools/agent_ops.py guard --agent agent-<你的名字>
```

期望：`✓ 全部在授权范围内`（rc=0）。红了会列出越界文件，说明写了 `module.json` 的 `writes` 之外的文件。

### 5.2 三道门（guard + 派生一致 + verify）

```bash
python tools/deliver.py T03 agent-<你的名字>
```

期望：`✓ T03 交付通过：改动 N 个文件，verify rc=0，状态 done`，**rc=0**。

> 贴输出不算交付，退出码 0 才算。交付会自动刷新 `HANDOFF.md`。

### 5.3 提交（只在 silicon-earth 里暂存）

```bash
git add -A -- .
git commit -m "T03: <一句话说清意图>"
```

期望：commit 成功。**禁止在仓库根执行 `git add -A`**（会把其他线的东西一起带进来）。

---

## 6 一键核对 + 红灯速查

只读核对（任何机器、任何时刻都能跑，不装东西、不改文件）：

```bash
python modules/m-f5-onboard/check_onboard.py
```

期望：

```
PASS  Python ≥ 3.8  · 3.x.y · <解释器路径>
PASS  git 可用且在仓库内  · <分支> @ <短sha> · 根 <仓库根>
PASS  仓库结构  · 12/12 关键路径齐全
PASS  CONTRACTS 存在  · 3/3 必需契约存在（CONTRACTS 共 9 个 .json）
PASS  validate 可跑  · rc=0 · ✓ ... 全部通过
PASS  TASKS 可读  · N 任务（todo a / doing b / done c）· 可领 ...

结论：就绪 6/6
```

rc=0 就绪；rc=1 时每项 FAIL 下面直接给出「修：…」。

| 红灯 | 原因 | 处理 |
|---|---|---|
| `Python 3.7` | 版本太老 | 装 3.8+ |
| `git 命令不可用` | 没装/不在 PATH | 装 git（Windows: Git for Windows；macOS: `xcode-select --install`） |
| `不在 git 工作树内` | 在解压目录里跑 | 从 clone 后的目录进 |
| `仓库结构 · 缺 ...` | 克隆不全 / 分支不对 | `git fetch origin` 后 checkout `origin/silicon-earth` |
| `validate · 缺 people.json` | 没初始化运行态 | `python tools/setup.py` |
| `validate · 单写者冲突` | 两个模块声明了同一路径 | 找总控改 `module.json`，别自己改契约 |
| `lanes rc=2` | 两条分支撞车 | 停，找总控收口 |
| 乱码 / `UnicodeDecodeError` | Windows 控制台 GBK | `$env:PYTHONUTF8=1`；工具侧口径是 `encoding="utf-8", errors="replace"` |

---

## 7 验收记录（本清单实测）

在本仓库 Windows 11 / Python 3.14.10 / 控制台 cp936 的新工作树上按上述顺序实跑：

| 步骤 | 命令 | 结果 |
|---|---|---|
| 3.1 | `python tools/setup.py` | `✓ 已初始化：events.jsonl、time.json` |
| 3.3 | `python tools/world_ops.py validate` | `✓ 19 个模块 · 契约 · 单写者 · 外键 · 事件流 全部通过`，rc=0 |
| 3.4 | `python tools/check_state.py` | `✓ state.json 与重算一致（第 0 天 · 9 块区域）` |
| 3.5 | `python tools/plan_check.py` | `结论：通过`，rc=0 |
| 3.6 | `python tools/lanes.py --check` | rc=1（仅有分支陈旧/未标车道告警，非冲突） |
| 6 | `python modules/m-f5-onboard/check_onboard.py` | `结论：就绪 6/6`，rc=0 |

> 换机器后若 `lanes` 从 1 变成 2，先别看新代码——那是两条分支真的撞了，找总控。

---

**维护**：本页属于 `m-f5-onboard`。改动流程/门禁后同步更新本页与 `check_onboard.py` 的检查项，并在交付里写「改了哪些文件、怎么跑、输出长什么样」。
