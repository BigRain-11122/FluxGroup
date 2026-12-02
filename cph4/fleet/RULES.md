# 集团规则总纲（唯一入口）

> 2026-12-02 立。**以后找规则只看这一页**；每节末尾指向正身件，正文不复述细节。
> **想知道"每条线现在什么样、教训是什么" → 看 `cph4/canon/MASTER.md`（总正典）与各线分正典。**
> 旧规则文档已移入 `_attic/trash/20261202-docs/`（该目录已于同日随 `_attic` 整块删除），清单见 `cph4/fleet/DELETED-20261202.md`。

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

## 二、条线（谁能写哪）

- 11 条线：硅基世界 / 居民域 / 商业化域 / 内容 / 量化 / 游戏 / 算力 / 中枢 / 工具 / 仓内本地 / 集团根。
- 机检：`python Tools/fleet/lines_check.py`（路径重叠 / 顶层无主 / 循环重复）。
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
powershell -NoProfile -ExecutionPolicy Bypass -File Tools\git-setup.ps1    # Windows
sh Tools/git-setup.sh                                                      # macOS
```

- 退出码非 0 = 先修再干活（钩子不装，三道门禁全失效）。
- 路径禁 `:` `*` `?` `<` `>` `|`——这类路径进主干后所有 Windows 机器拉不动。
- 推之前先 `fetch`；分叉就 `rebase`，不许硬推别人的历史。
- 正身：`FLEET-GIT-RULES-v1.md` + `Tools/hooks/pre-commit`

## 五、仓库与子仓

- 主仓内 35 个嵌套仓，必须登记（`NESTED-REPOS-v1.md`），未登记即违规。
- 主仓 `git status` 干净 **不代表** 子仓干净：`python Tools/fleet/subrepo_probe.py`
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

- 令台账唯一：`docs/orders.md`；决策案卷：`cph4/council/`
- 汇报：编号列表、大白话、先结论；交付件给绝对路径。
- 内容/合规：发布前才严格介入；内部生产零合规摩擦。
- 正身：`docs/governance.md`

## 九、组织与产线

- 四层：集团 / 主营（硅基未来世界）/ 子公司（内容·量化·游戏）/ 中枢 + 机队。
- 引擎定案：团结 2022.3.62t17。
- 正身：`ORG-V3-20261202.md`、`silicon-earth/CHARTER.md`、`silicon-earth/PLAN.json`

## 十、增长怎么办（增量）

- 新东西进门要登记：人（`STATIONS.json`）、线（`LINES`）、仓（`NESTED-REPOS`）、任务（台账）。
- 老东西出门要归档：`_attic` 周增 >20 GB 告警；>90 天且 >1 GB 移 C 区。
- 跑着的东西每天被量到：`python Tools/fleet/increment_probe.py --days 7 --write`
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

**维护**：本页只在规则本身变化时改；改一次在 `docs/orders.md` 记一行。
**过期检查**：每季度重看一遍，把与现实不符的条目删掉——规则变瘦，不变胖。
