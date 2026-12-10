# Git 治理正典 v1（2026-12-09 立）

> 一件事：**谁写哪个仓的哪个目录，用什么方式提交，撞车了怎么办**——本件是唯一入口。
> 机读正身 `GIT-GOVERNANCE-v1.json`；校验器 `python subsidiaries/cph4/tools/fleet/git_gov_check.py`。
> 与 `FILE-MANAGEMENT-v1.md`（东西放哪）、`NAMING-v1.md`（叫什么）、`ARCHITECTURE-v1.json`（分几层）配套，冲突时以本件为准。

---

## 一、仓拓扑：1 主 + 5 子 + 2 归档

| # | 仓 | 本地路径 | 远端 | 默认分支 | 角色 |
|---|---|---|---|---|---|
| 1 | FluxGroup | `D:\FluxGroup` | `BigRain-11122/FluxGroup` | main | **主仓**：组织、法条、文档、工具、技能、智能体、世界层（`silicon-earth/` 除 engine 外的全部） |
| 2 | BigCompute | `subsidiaries\compute\BigCompute` | `BigRain-11122/BigCompute` | main | 算力线（本地模型批处理、语料） |
| 3 | BigDomain | `subsidiaries\domain\BigDomain` | `BigRain-11122/BigDomain` | main | 领域线（城市数据/商业） |
| 4 | BigLife | `silicon-earth\life\BigLife` | `BigRain-11122/Biglife` | main | 居民线（居民生成/年轮/事件流） |
| 5 | BigMoney | `subsidiaries\quant\bigmoney` | `BigRain-11122/BigMoney` | main | 金融线 |
| 6 | BigGame | `subsidiaries\gaming\work\GimmeAll` | `BigRain-11122/BigGame` | main | 游戏线（吸嘟嘟车机 Unity 工程） |
| — | MiniGame | — | `BigRain-11122/MiniGame` | master | **已归档**（旧 8 小游戏 monorepo，2.7 GB） |
| — | BigMoney-data | — | `BigRain-11122/BigMoney-data` | main | **已归档**（旧数据通道） |
| — | SILICONVERSE | 本机不驻留 | `BigRain-11122/SILICONVERSE` | main | **已归档（2026-12-10）**：engine 裁定为主仓子目录（ADR-20261210 ADR-1），只读保留 |
| — | engine（非仓） | `silicon-earth/engine` | — | — | 主仓跟踪 1975 件、无 `.git`；团结编辑器物理单实例（持有者 bm-c）；机检 `engine_state_check.py` |

**铁律 1（主仓不看子仓）**：5 个子仓路径在 `.gitignore` 里整条忽略，主仓 `git ls-files` 对它们必须是 **0 件**。
**铁律 2（子仓路径写死）**：上表本地路径不许改——几十个脚本里有绝对路径，改名等于全机队断链。

---

## 二、所有权：一个目录只有一个写者

| 面 | 写者（机器） | 只读方 | 门禁 |
|---|---|---|---|
| 主仓 `subsidiaries/cph4/`（法条/调度/正典） | 公司生产力机（bm-a） | 全机 | module_map / doc_map / arch_check |
| 主仓 `subsidiaries/cph4/docs/`（令台账/决策） | 各机只追加自己那行 | 全机 | 冲突标记闸 |
| 主仓 `subsidiaries/cph4/tools/`（门禁脚本） | 公司生产力机 | 全机 | 自检脚本 + pre-commit |
| 主仓 `subsidiaries/cph4/skills/` `subsidiaries/cph4/agents/` | 公司生产力机 | 全机 | naming_check |
| 主仓 `silicon-earth/`（世界层/契约/模块） | 公司生产力机 + MacBook（契约） | 全机 | module_map / slices / plan_check / world_health |
| `silicon-earth/engine/` | **传家宝（bm-c）唯一** | 全机只读 | 单实例 |
| `subsidiaries/compute/BigCompute` | 算力大脑（bm-d） | 全机 | 本仓自检 |
| `subsidiaries/domain/BigDomain` | 公司生产力机 | 全机 | 本仓自检 |
| `silicon-earth/life/BigLife` | 传家宝 | 全机 | 本仓自检 |
| `subsidiaries/quant/bigmoney` | 小钢炮（bm-b） | 全机 | 本仓自检 |
| `subsidiaries/gaming/work/GimmeAll` | 游戏线本机 | 全机 | 模块门禁 + plan_check |

写者 = 唯一有权 `git push` 到该面的人；只读方只能 pull + 在自己的 worktree 改，改完交写者合。

---

## 三、并发三层：模块 → 切片 → 租约

| 层 | 单位 | 载体 | 判据 | 工具 |
|---|---|---|---|---|
| L1 模块 | 一个目录树 | `module.json` 的 `writes` | 写集互不相交 | `silicon-earth/tools/plan_check.py` |
| L2 切片 | 模块内一片 | `module.json` 的 `slices` | 一片一 owner，不重叠不越界 | `silicon-earth/tools/slices.py` |
| L3 任务 | 一次改动 | `TASKS.json` | 2 小时租约，过期自动可抢 | `plan_check.py` 在飞检查 |

**开工前必领租约**；改别人切片里的文件，先领那片或等过期。三条一起用，才做到「同机不同模块并行、不同机不同线并行」。

### 物理单实例面（并行不进来）

| 资源 | 限制 | 结论 |
|---|---|---|
| 团结编辑器 | 单实例 | `silicon-earth/engine` 只许一台机器开 |
| 世界推进（settle / derive） | 单机串行 | 同机不得并行两个推进 |
| GPU | 单卡 | 长批用自愈循环 runner，禁裸 Start-Process 承载 |
| 分支 | 一分支一推送者 | 见第四节 |

---

## 四、提交与推送律（七条，全部可机检）

1. **按路径提交**：主仓一律 `git add -- <具体路径>`；禁裸 `git add -A`（会把别人在飞的改动卷进来，2026-12-09 已实踩一次）。
2. **一分支一推送者**：每个仓的 `main` 只有登记写者能推；其他人走 worktree + 交写者合。
3. **禁 force-push**：例外只有「历史重建战役」，须 CEO 令 + 令注一行，且推完广播全队重 clone。
4. **禁 `--no-verify`**：例外须令注一行，写明哪道闸、为什么。
5. **历史不改**：`subsidiaries/cph4/docs/orders*` `decisions*` `audits/` `fleet-notices/` `evolution-ledger*` `research/` `subsidiaries/cph4/docs/AI-KB/` 里的旧名、旧路径、旧数字一律保留原样。
6. **推前必跑九闸、推后必验 0/0**：`rev-list --left-right --count origin/main...HEAD` 必须 `0/0`。
7. **同步只用 fast-forward**：`git merge --ff-only origin/main`；出现分叉即停、上报，不许自行 merge/rebase 造分叉。

### 提交信息格式

```
<type>(<scope>): <一句话中文结论> [YYYY-MM-DD]

<为什么 + 依据（实测/台账/令号）>
```

type = feat / fix / refactor / docs / chore / test / release。scope = 线或目录（silicon-earth、gaming、fleet、repo…）。

---

## 五、体积与大件

| 阈值 | 动作 |
|---|---|
| 单件 > 20 MB | **拦**（pre-commit REPO-BLOAT-GATE） |
| 单件 > 5 MB | 警（进 repo-slim 日报） |
| 单件 > 95 MB | **绝对禁入**（U187 红线） |
| 单批 push > 200 MB | 拆批 |
| mp3 / wav / 视频 / 模型权重 | 不进 git，走 `subsidiaries/media/` 本地 + 绝对路径交付 |

---

## 六、撞车了怎么办（三步止血）

1. **发现同目录有别人在飞**（`git status` 出现非自己的改动）→ 立刻停手，不 `add -A`、不 stash 别人的。
2. **要改同一片** → 领该片租约；拿不到就开 worktree：`D:\FluxGroup-store\worktrees\<线>-<任务>`，绿了再交写者合。
3. **已经分叉** → 停推，报「本地 N 提交 / 远端 M 提交 + 双方各一条 title」，由写者决定 rebase 还是丢弃。

---

## 七、机检

```bash
python subsidiaries/cph4/tools/fleet/git_gov_check.py            # 一屏：六仓拓扑/远端/分支/忽略/分叉/大件
python subsidiaries/cph4/tools/fleet/git_gov_check.py --check    # rc 0 通过 / 2 有错（pre-commit 可接）
python subsidiaries/cph4/tools/fleet/git_gov_check.py --selftest # 负控：远端不符/未忽略/分叉 必须红
```

**为什么不接 pre-commit**：新机器只 clone 了主仓时，6 个子仓不全，这个闸必然红——它属于「入网验收 + 周巡检」用，不进提交路径。

判据（每条都有负控）：①每仓 origin 与登记一致；②默认分支与登记一致；③主仓对 5 个子仓路径全部 `check-ignore` 命中且跟踪件为 0；④分叉（上游与本地同时有独有提交）判错；⑤最新提交单件 >20MB 判错；⑥`subsidiaries/cph4/tools/hooks/pre-commit` 存在且可执行位正确。

---

## 八、新机器入网（三步）

1. 按 `GIT-GOVERNANCE-v1.json` 的 `repos[].path` 克隆全部 6 个仓（子仓路径不许改名）。
2. 跑 `git_gov_check.py --check`，必须 0 错。
3. 在本机 `CODELY.md` 记一行：机器名 / node / 归属仓 / 是否写者；把这一行报给总控登记。**缺这步就不许推。**

---

## 九、违规分级

| 级 | 例子 | 处置 |
|---|---|---|
| 警 | 顶层白名单外新增项、>5MB 单件 | 告警，当天归位 |
| 拦 | 大件、冲突标记、非法路径、命名退役名、架构/文档/切片闸不过 | 拒提交（`--no-verify` 需令注） |
| 停线 | force-push、历史改写、把子仓灌进主仓、替别人推分支 | 停该线推送权，报 CEO |
