# REPO-MAP — 给机队的总图（2026-12-02 重写）

> 只写指针与判据，不复述内容。**规则只读 `cph4/fleet/RULES.md`**（唯一入口）。
> 本页回答三件事：东西在哪 / 谁说了算 / 怎么自查。

---

## 一、动手前三步

```bash
python Tools/fleet/lines_check.py        # 1 条线自洽（11 条线，一个路径一个写者）
python Tools/fleet/prechange.py          # 2 同步闸（只读；READY 才动手）
powershell -File Tools\git-setup.ps1     # 3 装钩子（新克隆必做，macOS 用 git-setup.sh）
```

---

## 二、顶层 17 个目录（唯一合法集合）

| 目录 | 是什么 | 归属线 | 产出 |
|---|---|---|---|
| `silicon-earth/` | **主营业务：硅基未来世界** | L1 | 团结工程 + tile + 世界内核 |
| `life/` | 居民域（人口/户籍/基因） | L2 | census 户籍 |
| `domain/` | 商业化域 | L3 | 归属感经济 / 定价 |
| `gaming/` | BigGame 游戏（**主项目 GimmeAll / 吸嘟嘟车机**） | L6 | 可玩包 |
| `FamilyBuild_CAR/` | 车机工程构建输出（活工程，勿搬） | L6 | 构建产物 |
| `quant/` | BigMoney 量化 | L5 | 回测 / 策略 |
| `compute/` | 算力与本地模型 | L7 | 模型服务 / 批处理 |
| `cph4/` | 中枢（调度/记忆/审计/法务） | L8 | 台账与治理 |
| `Tools/` | 全集团共享脚本与门禁 | L9 | 工具 |
| `docs/` | 文档与令台账 | L8 | 说明 |
| `AI-KB/` | 知识库 | L8 | 索引 |
| `fleet-inbox/` | 机队通告投递口 | L8 | 通告 |
| `media/` | 媒体产物（不进 git） | L10 | 素材 |
| `_attic/` | 归档区（不进 git，2026-12-02 已清空） | L10 | 历史 |
| `_data/` | 缓存（不进 git） | L10 | 中间件 |
| `build/` | 本地工具落地（不进 git，可再生） | L10 | 工具解压 |
| `.codely-cli/` | AI 工具状态 | L11 | 会话/记忆 |

**根文件**：`.gitattributes` `.gitignore` `AI.md` `CODELY.md` `NOW.md` `README.md` `REPO-MAP.md` `RULES.md` `BRAND.md` `CANON-INDEX-20261020.md`

---

## 三、谁说了算

| 问题 | 看哪里 |
|---|---|
| 规则 | `cph4/fleet/RULES.md`（唯一入口） |
| 条线与写者 | `cph4/fleet/LINES-v1.json` |
| 文件放哪 / 能不能进 git | `cph4/fleet/FILE-MANAGEMENT-v1.md` |
| git 用法 / 门禁 | `cph4/fleet/FLEET-GIT-RULES-v1.md` + `Tools/hooks/` |
| 子仓归属 | `cph4/fleet/NESTED-REPOS-v1.md` |
| 组织与产线 | `cph4/fleet/ORG-V3-20261202.md` |
| 令台账 | `docs/orders.md` |
| 教训 | `cph4/fleet/RETRO-V2-20261202.md` |
| 增长怎么办 | `cph4/fleet/INCREMENT-READINESS-v1.md` |

---

## 四、自查仪器

| 器 | 作用 |
|---|---|
| `Tools/fleet/lines_check.py` | 路径重叠 / 顶层无主 / 循环重复 |
| `Tools/fleet/increment_probe.py --days 7` | 未登记仓 / 周增体积 / 文档失效路径 |
| `Tools/fleet/subrepo_probe.py` | 子仓未推送 / 伪远程 |
| `Tools/repo_audit.py --scan` | 零引用 / 重复 / 绝对路径 |
| `Tools/fleet/structure-check.ps1` | 上面几件合成一屏（每日 09:17 自动跑） |
| `Tools/repo-slim.ps1` | 唯一打包点（每日 09:03） |

---

## 五、三条铁律

1. **一个路径只属于一条线**，一条线同一时刻只有一个写者。
2. **重要的结论必须有机器能复算的证据**，不许"我觉得"。
3. **删除默认可回**；硬删前先证明"这是联接不是副本"。
