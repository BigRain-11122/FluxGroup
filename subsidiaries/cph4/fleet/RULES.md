# 集团规则总纲（唯一入口）

> 2026-12-02 立，2026-12-03 增 §〇（CEO 令「没有所谓的总控电脑」）。**以后找规则只看这一页**；每节末尾指向正身件，正文不复述细节。
> **想知道"每条线现在什么样、教训是什么" → 看 `subsidiaries/cph4/canon/MASTER.md`（总正典）与各线分正典。**
> 旧规则文档已移入 `_attic/trash/20261202-subsidiaries/cph4/docs/`（该目录已于同日随 `_attic` 整块删除），清单见 `subsidiaries/cph4/fleet/DELETED-20261202.md`。

---

## 〇、谁指挥（2026-12-03 CEO 令，最高条）

1. **CEO 是唯一总控。没有总控电脑、没有主控机**——所有机器都是机队一份子，地位平等。
2. CEO 可能在**任意一台机器、任意时间**下令：每台机器自己盯令台账（`subsidiaries/cph4/docs/orders.md`）与本机会话，令一到即最高优先。
3. CEO 不下令时，**各机各司其职、自动化运作**——不等、不问、不请示（对外 / 花钱 / 不可逆三类仍停下请示，见一.6）。
4. 任何文档里的「总控 / 主控」一律读作**职责**（谁按计划领到集成、契约、任务板这件活谁承担），不是某台机器；要裁决的事只有 CEO 能定。

---

## 一、七个不可违背

1. **一个路径只属于一条线**，一条线同一时刻只有一个写者。
2. **一个仓库只有一个推送者**，其他克隆只读。
3. **重要的结论必须有机器能复算的证据**（数字/命令输出/文件），不许"我觉得"。
4. **独占的责任必须有心跳**（谁负责，就得证明它还活着）。
5. **删除默认可回**：能 `git rm` 就不硬删；硬删前先证明"这是联接不是副本"。
6. **对外、花钱、不可逆**三件事必须停下请示，其余默认放行。
7. **不新建第二份真理**：新规则先查重，有覆盖就执行旧法。

---

## 一之二、两条反膨胀铁律（2026-12-02 CEO 令「不要膨胀，也不能瞎搞」）

**A. 规则只许变瘦，不许变胖。**
- 新增一份规则文件，必须同时删掉或合并掉至少一份旧的；删不掉就写清"为什么这条不能并进 RULES.md"。
- 正典有硬预算：每份分正典 ≤ **80 行**、总正典 ≤ **160 行**、`subsidiaries/cph4/canon/` ≤ **40 个文件**、教训台账 ≤ **400 条**（超了按年归档）。超预算 `canon_check.py` 每天报。
- 任何一份规则文档连续两个季度没被引用（`git grep` 零命中），自动进删除候选。

**B. 不许瞎搞：改之前先证明三件事。**
1. **影响面**：`git grep -l <你要改的名字>`，列出会受影响的文件；≥1 处就必须逐个看完再动手。
2. **可回性**：能不能 `git revert` / `git rm` 回滚？不能的话先做备份（bundle 或 `_attic/trash/<日期>/`）。
3. **探针**：改完用什么命令证明它对？没有探针的改动 = 没改。

**C. 现状：现在最大的膨胀不在规则，在历史包袱。**
- `subsidiaries/cph4/tools/` + `subsidiaries/cph4/tools/fleet/` 共 **803 个 .py**，`subsidiaries/cph4/fleet` 根 **101 份 md**。
- 这两处不清理，任何"不要膨胀"都是空话；但清理它们要连代码引用一起改，属于独立一批活，不许夹在别的任务里顺手做。

---

## 二、条线（谁能写哪）

- 11 条线：硅基世界 / 居民域 / 商业化域 / 内容 / 量化 / 游戏 / 算力 / 中枢 / 工具 / 仓内本地 / 集团根。
- 机检：`python subsidiaries/cph4/tools/fleet/lines_check.py`（路径重叠 / 顶层无主 / 循环重复）。
- 正身：`LINES-v1.json`（机读）+ `LINES-v1.md`（人读）。

## 三、文件放哪（三区）

| 区 | 位置 | 进 git |
|---|---|---|
| A 工作区 | 各条线目录 | 要（单件 <20MB，英文名） |
| B 仓内本地 | `_attic` `_data` `media` `build` `FamilyBuild_CAR` | 不要 |
| C 仓外 | `D:\FluxGroup-store` | 不属于任何仓 |

- 顶层白名单 17 目录 + 10 根文档；新增必须登记。
- 正身：`FILE-MANAGEMENT-v1.md`

## 四、git 怎么用（每台机器）

```powershell
git pull --ff-only
powershell -NoProfile -ExecutionPolicy Bypass -File subsidiaries\cph4\tools\git-setup.ps1    # Windows
sh subsidiaries/cph4/tools/git-setup.sh                                                      # macOS
```

- 退出码非 0 = 先修再干活（钩子不装，三道门禁全失效）。
- 路径禁 `:` `*` `?` `<` `>` `|`——这类路径进主干后所有 Windows 机器拉不动。
- 推之前先 `fetch`；分叉就 `rebase`，不许硬推别人的历史。
- 正身：`FLEET-GIT-RULES-v1.md` + `subsidiaries/cph4/tools/hooks/pre-commit`

## 五、仓库与子仓

- 主仓内 35 个嵌套仓，必须登记（`NESTED-REPOS-v1.md`），未登记即违规。
- 主仓 `git status` 干净 **不代表** 子仓干净：`python subsidiaries/cph4/tools/fleet/subrepo_probe.py`
- **禁止从旧镜像直接推**——会制造第二分叉。先 `pull --rebase` 再决定。

## 六、删东西（380 GB 换来的）

1. `Get-Item <path> -Force` 看 `ReparsePoint`（联接不是副本）
2. 比文件数与总字节
3. `robocopy /L` 干跑零差异
4. 三条都过、且另一份确认存在，才允许硬删；否则 `Move-Item` 到 `_attic/trash/<日期>/`
- **禁用**：对未知路径做「空目录 `/MIR` 镜像」——会跟随联接把真实数据永久删掉。

## 七、每日自动体检（已挂计划任务）

| 任务 | 时间 | 干什么 |
|---|---|---|
| `FluxGroup-RepoSlim` | 09:03 | 唯一打包点（`git gc`）+ 体积告警 |
| `FluxGroup-StructureCheck` | 09:17 | 条线 + 增量 + 子仓 + `.git` 体积 |

## 八、治理与汇报

- 令台账唯一：`subsidiaries/cph4/docs/orders.md`；决策案卷：`subsidiaries/cph4/council/`
- 汇报：编号列表、大白话、先结论；交付件给绝对路径。
- 内容/合规：发布前才严格介入；内部生产零合规摩擦。
- 正身：`subsidiaries/cph4/docs/governance.md`

## 九、组织与产线

- 四层：集团 / 主营（硅基未来世界）/ 子公司（内容·量化·游戏）/ 中枢 + 机队。
- 引擎定案：团结 2022.3 系；现役基座 2022.3.62t19（2026-12-03 CEO 令「最新版本」，D16），公司生产力机为引擎块主责机器。
- 正身：`ORG-V3-20261202.md`、`silicon-earth/docs/CHARTER.md`、`silicon-earth/PLAN.json`

## 十、增长怎么办（增量）

- 新东西进门要登记：人（`STATIONS.json`）、线（`LINES`）、仓（`NESTED-REPOS`）、任务（台账）。
- 老东西出门要归档：`_attic` 周增 >20 GB 告警；>90 天且 >1 GB 移 C 区。
- 跑着的东西每天被量到：`python subsidiaries/cph4/tools/fleet/increment_probe.py --days 7 --write`
- 正身：`INCREMENT-READINESS-v1.md`

## 十一、出错时

1. 先停手，别带病跑。
2. 留下证据（命令 + 输出 + 时间）。
3. 同一错误两次 → 写根因；第三次不许再试。
4. 报告格式：**现象 / 根因 / 已做 / 待决**。

## 十二、复盘与教训

- 最近一次总复盘：`RETRO-V2-20261202.md`（11 条实锚 + 6 条根性缺陷 + 未守住清单）。
- 教训只进这一份，不再每次新开一文。

---

**维护**：本页只在规则本身变化时改；改一次在 `subsidiaries/cph4/docs/orders.md` 记一行。
**过期检查**：每季度重看一遍，把与现实不符的条目删掉——规则变瘦，不变胖。
