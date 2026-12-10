# 文件管理政策 v1（全仓唯一）

> 立：2026-12-02 决策委员会 C-20261202-03。冲突时以本件为准，改本件须记一行在 `subsidiaries/cph4/docs/orders.md`。

---

## 一、三个区（东西只能待在一个区）

| 区 | 位置 | 进 git？ | 放什么 |
|---|---|---|---|
| **A 工作区** | `D:\FluxGroup\<业务线>` | **进** | 代码、契约、文档、配置、小体积数据（单件 <20MB） |
| **B 仓内本地** | `D:\FluxGroup\{media,subsidiaries\media\cangku\repos,subsidiaries\media\cangku\inbox,subsidiaries\media\cangku\logs,_attic,_data,build}` | **不进**（gitignore） | 归档、缓存、产物、媒体、仓管克隆。**不提交，只引用** |
| **C 仓外** | `D:\FluxGroup-store\`（worktrees / mirrors）/ `D:\ComfyUI\` | 不属于任何仓 | 超过 50GB 的东西、外置备份、第三方大依赖（模型/环境） |

判定一句话：**"别人 clone 之后要不要"**——要，放 A；只是本机要用，放 B；本机也嫌重，放 C。

### 顶层白名单（2026-12-09 校订，pre-commit 只告警不拦）

**目录（17，2026-12-09 实测）**：`cph4`（中枢：治理/调度/正典）、`docs`（令台账/决策，知识库在 `subsidiaries/cph4/docs/AI-KB`）、`Tools`（共享脚本与门禁，含 hooks/）、`skills`（技能库）、`agents`（智能体库）、`silicon-earth`（**线1 硅基宇宙**：`engine/` 团结 URP 工程 + `world/` UGC 内容侧）、`media`（媒体产物，主体 gitignored）、`cangku`（自媒体仓管+雷达；仅 README/RADAR/INDEX/RADAR-LOG 跟踪）、`quant`（BigMoney 金融线，独立 git）、`compute`/`domain`/`life`/`gaming`（各线子仓壳，主仓不跟踪其内容）、`_attic`/`_data`/`build`（仓内本地，不入库）、`.codely-cli`（AI 状态）

> 2026-12-09 校订：上一版（12-05）写「收口为两条线、silicon-earth 已删除」——**与 CEO 2026-12-08 令相反**（切 3D 管线·URP·团结最新引擎，`silicon-earth/engine` 为现役工程）。本节按 `git ls-files` 实测恢复，并登记 `world` `skills` `agents` 三个此前无主的顶层目录。
> 仓内但不入库（B 区）：`_attic` `_data` `build` `media` 大件 `silicon-earth/engine/.codely-cli`（UnityInsight 索引单件曾 5.5GB）。
> 独立 git 子仓（主仓只登记）：`subsidiaries/compute/BigCompute` `subsidiaries/domain/BigDomain` `silicon-earth/life/BigLife` `subsidiaries/quant/bigmoney` `subsidiaries/gaming/work/GimmeAll`（远端 `BigGame`）→ `NESTED-REPOS-v1.md`；**谁写哪个仓、怎么推、撞车怎么办 → `GIT-GOVERNANCE-v1.md`**。

**根文件（8）**：`.gitattributes` `.gitignore` `AI.md` `CODELY.md` `NOW.md` `README.md` `REPO-MAP.md` `RULES.md`（`BRAND.md` 可选保留）

**新长出来的东西往哪放**：能力/工具 → `subsidiaries/cph4/tools/`；文档 → `subsidiaries/cph4/docs/`；自媒体仓库 → `subsidiaries/media/cangku/repos/`；产线产物 → `subsidiaries/media/`；金融 → `subsidiaries/quant/bigmoney/`；超过 50GB 或安装副本 → `.tools/` 或 `D:\ComfyUI\`（C 区）。

**允许的例外**：一次性的脚本、快照可以临时出现在顶层，但**当天必须归位**；pre-commit 会对白名单外的顶层项告警。

---

## 二、绝不进 git（pre-commit 会拒）

| 类别 | 例子 | 原因 |
|---|---|---|
| 体积 | 单件 >20MB（>5MB 警告） | 仓库膨胀不可逆 |
| 路径非法 | 含 `:` `*` `?` `<` `>` `|` 或首尾空格 | **Windows 无法检出，全机队拉不动** |
| 仓内本地区 | `_attic/` `_data/` `subsidiaries/media/` 下任何文件 | 300GB 挂在 `git add` 枪口上 |
| 引擎产物 | `Library/` `Temp/` `obj/` `Build/` `.csproj` | 单工程几十 GB |
| 密钥 | token / cookie / .env | 安全红线 |
| 冲突标记 | `<<<<<<<` 行首 | 已有门禁 |

例外：确需入库的大件，用 `git commit --no-verify` 并在提交正文写一行"为什么允许"，同时登记到 `subsidiaries/cph4/fleet/REPO-SLIM` 台账。

---

## 三、命名

1. 目录与文件**一律英文**，短横线连接：`m-a1-tile`、`tile-12m-001.png`。
2. **禁止**冒号、星号、问号、尖括号、竖线、首尾空格、连续空格、以点结尾。
3. 中文只允许出现在**内容**里，不出现在路径里；历史中文路径不强制改（改名会断引用），但新文件不许再产生。
4. 版本用序号不用日期堆：`tile-12m-001`，不用 `tile-12m-20261202-final-final`。

---

## 四、删除纪律（2026-12-02 血案后立）

| 动作 | 允许？ | 前置 |
|---|---|---|
| `git rm -r <path>` | 允许 | 内容在 git 历史里，可 `git restore --source=<sha>` 回滚 |
| 文件系统删除（`Remove-Item` / `robocopy /MIR` 空目录） | **默认禁止** | 必须先 `Move-Item` 到 `_attic/trash/<日期>/`，或走回收站 |
| 对目录联接执行删除 | 只能 `cmd /c rd`（只删链接） | 先 `Get-Item -Force` 看 `ReparsePoint` |
| 批量清理脚本 | 允许 | 脚本第一步必须打印每一项的 `Attributes`／`LinkType`／真实目标，并打印"将删除 N 项、合计 X GB" |

**判重三步**：①看 `ReparsePoint`（联接不是副本）②比文件数与总字节 ③`robocopy /L` 干跑零差异。三步都过才能说"这是重复"。

---

## 五、仓内本地区（B 区）规矩

1. `_attic`：只增不删，按日期分层 `_attic/trash/<yyyyMMdd>/`、`_attic/retired/<批次>/`。
2. `_data`：缓存/中间产物，可清，但清之前确认没有在用进程。
3. `media`：媒体产物只在本机，交付一律给绝对路径（CEO 2026-10-08 令）。
4. 三区都必须在 `.gitignore` 里，且 pre-commit 兜底拦截。

---

## 六、嵌套仓

主仓里存在独立 git 仓时，必须登记到 `NESTED-REPOS-v1.md`，写明：路径、类型（自有/第三方/归档）、remote、谁负责。
**未登记的嵌套仓视为违规**——主仓 `git status` 干净不代表它干净。

---

## 七、监控（每日）

| 指标 | 阈值 | 动作 |
|---|---|---|
| `.git` garbage | >0 | 立即清（tmp_pack 残留） |
| 松散对象 | >5000 | 跑 `subsidiaries/cph4/tools/repo-slim.ps1`（唯一打包点） |
| `.git` 总体积 | 周增 >2GB | 查是谁提交了大件 |
| 自有子仓未推送提交 | >0 连续 3 天 | 报警到主控 |

---

## 八、一图记住

```
要 clone 的人要不要？ ── 要 ──> A 工作区（进 git，单件<20MB，英文名）
        │
        不要
        │
本机要不要留？ ── 要 ──> B 仓内本地（_attic/_data/media，不进 git，门禁兜底）
        │
      太重
        │
        └──> C 仓外（D:\FluxGroup-store，外置备份、大依赖）
```
