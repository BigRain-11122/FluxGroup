# REPO-MAP — 给机队的总图（2026-12-09 重写）

> 只写指针与判据，不复述内容。**规则只读 `subsidiaries/cph4/fleet/RULES.md`**（唯一入口）。
> 本页回答三件事：东西在哪 / 谁说了算 / 怎么自查。
> 2026-12-09 校订：上一版把 `silicon-earth` 写成「已删」，与 CEO 2026-12-08 令（切 3D 管线·URP·团结最新引擎）相反；
> 本次按磁盘与 `git ls-files` 实测重写，本页所有指针均已验证存在。

---

## 一、动手前三步

```bash
python subsidiaries/cph4/tools/fleet/lines_check.py        # 1 条线自洽（一个路径一个写者）
python subsidiaries/cph4/tools/fleet/prechange.py          # 2 同步闸（只读；READY 才动手）
powershell -File subsidiaries\cph4\tools\git-setup.ps1     # 3 装钩子（新克隆必做，macOS 用 git-setup.sh）
```

> 2026-12-09 实测：`core.hooksPath=subsidiaries/cph4/tools/hooks` 但目录是空的 —— 所有 git 门禁长期失效。
> 已恢复 `pre-commit`（体积/冲突标记/非法路径/本地区/顶层）与 `pre-push`（TREE-SHRINK），
> 并修掉「`git diff | while` 子壳导致 BLOCK 但 exit 0」的 bug（21MB 负控实测 rc=1）。

---

## 一之二、组织：只有两条线（CEO 2026-12-09 口述正典）

```
FLUX 集团
├─ 线 1  硅基宇宙        silicon-earth/
│   ├─ engine/          团结 URP 世界本体
│   ├─ UGC              silicon-earth/world/（内容侧：概念/资产/规格/原型）
│   └─ 硅基居民智能体     silicon-earth/life/（BigLife 独立仓：genes/census/年轮/身份与记忆）
│       内部按七层拆（19 模块，可并行单元 19）：
│       L0 契约 → L1 世界内核(4) → L2 居民与交互(2) → L3 内容生产(4)
│       → L4 世界装配(2) → L5 服务与验收(3) → L6 商业(3)
│       正身 silicon-earth/docs/ARCHITECTURE-MODULES-v1.md；机检 tools/module_map.py
└─ 线 2  子公司条线
   ├─ 金融              subsidiaries/quant/（BigMoney，独立 git）
   ├─ 自媒体            subsidiaries/cph4/fleet/{STONE, social, mv-album-001-jay…} + subsidiaries/media/ + subsidiaries/media/cangku/
   ├─ 游戏              subsidiaries/gaming/（MiniGame · 吸嘟嘟车机）
   └─ CPH4 实验室       subsidiaries/cph4/（治理/调度/正典）+ subsidiaries/cph4/tools/ + subsidiaries/cph4/skills/ + subsidiaries/cph4/agents/
                        章程 subsidiaries/cph4/LAB-CHARTER.md；六面=AI引擎与本地模型 · 服务器端与城市运行 ·
                        研究部门 · 生产管线与SOP · 角色与动作自动化 · 程序化工具赋能；
                        知识资产=雷达（cangku 雷达 / model_radar）· 技能库（subsidiaries/cph4/skills/ 321）· 专家库（subsidiaries/cph4/agents/ 121）
                        每子公司按七层拆（subsidiaries/cph4/fleet/ARCHITECTURE-v1.json）：
                        金融 7层/8单元 · 自媒体 7/8 · 游戏 7/7 · CPH4 实验室 6/7
                        机检 subsidiaries/cph4/tools/fleet/arch_check.py；人读 ARCHITECTURE-v1.md
```

机器判据仍以 `subsidiaries/cph4/fleet/LINES-v1.json` 的 `lanes` 为准（一路径一写者）；本图是组织归口，`org` 块与 lanes 一一对应。
盘上另有 `subsidiaries/domain/BigDomain`、`subsidiaries/compute/BigCompute` 两个存量仓，**不在四条现役子公司内**，只登记不派活。

**2026-12-09 已完成迁移**：`world/` → `silicon-earth/world/`（1460 个文件，git 记为 rename）。
文档引用按「活文件」边界改写 81 份；历史存档与台账（`DECISION-LOG`/`LEDGER`/`QUEUE`/`*.jsonl`/聊天自动存档）**保持原样**，里面的 `world/` 是当时路径，不是断链。

---

## 二、顶层合法集合（11 目录 + 9 根文件，2026-12-09 实测）

| 目录 | 是什么 | 归属线 |
|---|---|---|
| `subsidiaries/cph4/` | 中枢：治理/调度/记忆/审计 + STONE/QUANT 正典 | L0 |
| `subsidiaries/cph4/docs/` | 令台账 / 决策 / 文档 | L0 |
| `subsidiaries/cph4/docs/AI-KB/` | 知识库 | L0 |
| `subsidiaries/cph4/tools/` | 全集团共享脚本与门禁（含 `hooks/`） | L9 |
| `subsidiaries/cph4/skills/` | 技能库（321 项，跨机分发） | L9 |
| `subsidiaries/cph4/agents/` | 智能体库（121 个 toml） | L9 |
| `silicon-earth/` | **线1 硅基宇宙**：`engine/` 团结 URP 工程 + `world/` UGC 内容侧（概念/资产/测试/`tuanjie/FluxStreet` 原型） | L1 |
| `subsidiaries/media/` | 媒体素材与产线（主体 gitignored，只跟踪清单） | L4 |
| `subsidiaries/media/cangku/` | 自媒体仓管 + 仓库雷达（只跟踪 README/RADAR/INDEX） | L4 |
| `subsidiaries/quant/` | BigMoney 量化仓（独立 git，主仓只见登记） | L5 |
| `.codely-cli/` | AI 工具状态（会话/记忆） | L0 |

**根文件**：`.gitattributes` `.gitignore` `AI.md` `BRAND.md` `CODELY.md` `NOW.md` `README.md` `REPO-MAP.md` `RULES.md`

**仓内但不入 git（本地区，gitignored，删了不影响 clone）**：`_attic/` `_data/` `build/` `subsidiaries/media/` 的大件 `.codely/` `silicon-earth/engine/.codely-cli/`（UnityInsight 索引，单件曾 5.5GB，GitHub 永远推不上去）

**同名但属独立 git（主仓只登记不跟踪）**：`subsidiaries/compute/BigCompute` `subsidiaries/domain/BigDomain` `silicon-earth/life/BigLife` `subsidiaries/quant/bigmoney` `subsidiaries/gaming/work/GimmeAll`
→ 登记册 `subsidiaries/cph4/fleet/NESTED-REPOS-v1.md`（含 28 个 vendor 克隆政策）

---

## 三、三条产线的正典入口

| 线 | 正典入口 | 数据/产物 |
|---|---|---|
| L1 硅基宇宙（3D·URP） | `silicon-earth/README.md` + `silicon-earth/engine/` | `silicon-earth/world/ugc/`（概念/资产/原型）、`subsidiaries/media/silicon-earth/`（本地渲染件） |
| L4 自媒体《石刻之约》 | `subsidiaries/cph4/fleet/STONE/00-CANON.md` | `subsidiaries/media/mv-album-001-jay/`、`subsidiaries/media/mv0001-handover/deliverable/`、`subsidiaries/media/cangku/` |
| L5 金融 BigMoney | `subsidiaries/cph4/fleet/QUANT/00-CANON.md` | `subsidiaries/quant/bigmoney/`、`../data/BigMoney-data/` |

---

## 四、谁说了算

| 问题 | 看哪里 |
|---|---|
| 规则 | `subsidiaries/cph4/fleet/RULES.md`（唯一入口） |
| 条线与写者 | `subsidiaries/cph4/fleet/LINES-v1.json` |
| 文件放哪 / 能不能进 git | `subsidiaries/cph4/fleet/FILE-MANAGEMENT-v1.md` |
| git 用法 / 门禁 | `subsidiaries/cph4/fleet/FLEET-GIT-RULES-v1.md` + `subsidiaries/cph4/tools/hooks/` |
| 子仓归属 | `subsidiaries/cph4/fleet/NESTED-REPOS-v1.md` |
| 组织与产线 | `subsidiaries/cph4/fleet/ORG-V3-20261202.md` |
| 令台账 | `subsidiaries/cph4/docs/orders.md` |
| 教训 | `subsidiaries/cph4/fleet/RETRO-V2-20261202.md` |

---

## 五、自查仪器

| 器 | 作用 |
|---|---|
| `subsidiaries/cph4/tools/fleet/lines_check.py` | 路径重叠 / 顶层无主 / 循环重复 |
| `subsidiaries/cph4/tools/fleet/increment_probe.py --days 7` | 未登记仓 / 周增体积 / 文档失效路径 |
| `subsidiaries/cph4/tools/fleet/subrepo_probe.py` | 子仓未推送 / 伪远程 |
| `subsidiaries/cph4/tools/repo_audit.py --scan` | 零引用 / 重复 / 绝对路径 |
| `subsidiaries/cph4/tools/fleet/structure-check.ps1` | 上面几件合成一屏 |
| `subsidiaries/cph4/tools/repo-slim.ps1` | 唯一打包点 |
| `subsidiaries/cph4/tools/stone_delivery_gate.py` | MV 成片交付闸（时长/帧率/音轨/零复读/零冻结） |

---

## 六、三条铁律

1. **一个路径只属于一条线**，一条线同一时刻只有一个写者。
2. **重要的结论必须有机器能复算的证据**，不许"我觉得"。
3. **删除默认可回**；硬删前先证明"这是联接不是副本"。
