# 机队 git 新规 v1（2026-12-02 起，全机队照此执行）

> 一句话：**仓库里长什么样、谁能写哪、怎么提交、删东西怎么办，以后只认这一页 + 三个正身件。**
> 正身：`FILE-MANAGEMENT-v1.md`（三区与白名单）· `LINES-v1.json`（条线）· `NESTED-REPOS-v1.md`（子仓）· 本页（接入动作）

---

## 一、每台机器 / 每个 AI 进场必须做的两件（缺一不许干活）

```powershell
# Windows
git pull --ff-only
powershell -NoProfile -ExecutionPolicy Bypass -File subsidiaries\cph4\tools\git-setup.ps1
```

```bash
# macOS / Linux
git pull --ff-only
sh subsidiaries/cph4/tools/git-setup.sh
```

**为什么要跑**：`core.hooksPath` 是**每个克隆的本地配置**，git 不会随仓库分发。不跑 = 体积门禁、路径门禁、本地目录门禁**全部失效**，你的提交和别人的提交都不受保护。

`git-setup` 会做六件事并逐项报 OK/FAIL：装钩子路径 → 钩子必须 LF 且可执行 → 报行尾口径 → 检查四份新规则文件在不在 → 跑条线自检 → 实地造一个暂存面验证钩子真的会动。

---

## 二、新规矩（三条最容易踩的）

| 规矩 | 具体 | 违反会怎样 |
|---|---|---|
| **路径不许带非法字符** | 文件名禁 `:` `*` `?` `<` `>` `|` | pre-commit 直接拒。这类路径进主干后，**所有 Windows 机器 pull 都失败**（2026-12-02 实锤） |
| **`_attic/` `_data/` 不许新增文件** | 这两处是仓内本地磁盘（300 GB），只准把已跟踪文件 `git mv` 进去归档 | pre-commit 拒绝「新增」；`git mv` 进来是允许的 |
| **顶层只准白名单** | 17 个目录 + 10 个根文档，见 `FILE-MANAGEMENT-v1.md §一` | 告警（不拦），但当天必须归位 |

---

## 三、一条线一个写者（这是"不再冲突"的根本）

- 一个路径只属于一条线；同一时刻**只有一个**写者（人 / 机器 / 循环）。
- 一个仓库**只有一个推送者**，其他克隆只读；要改先提卡给该线 owner。
- 跨线只读引用，**不许直接改对方数据**。

条线表在 `LINES-v1.json`（11 条线）；任何时刻跑 `python subsidiaries/cph4/tools/fleet/lines_check.py` 就能知道结构有没有被破坏。

---

## 四、删东西：先判断，再动手（380 GB 的教训）

1. **先看是不是目录联接**：`Get-Item <path> -Force` 看 `Attributes` 有没有 `ReparsePoint`——联接和副本在体积、提交号上完全一样。
2. 再比文件数与总字节。
3. 最后 `robocopy /L` 干跑零差异。
4. 三步都过，且**双胞胎在别处确认存在**，才允许硬删；否则一律 `Move-Item` 到 `_attic/trash/<日期>/`。

**禁用**：对未知路径做「空目录 `/MIR` 镜像」——robocopy 会跟随联接，把真实数据永久删掉。

---

## 五、子仓单独算账

主仓 `git status` 干净 **不代表** 子仓干净。33 个嵌套仓在 `NESTED-REPOS-v1.md` 登记。
每台机器跑一次 `python subsidiaries/cph4/tools/fleet/subrepo_probe.py` 就知道：谁有未推送、谁在分叉、谁的远程是假的。
**不许从旧镜像直接推**（会制造第二分叉）——先 `pull --rebase` 再决定。

---

## 六、每日自动体检（已挂计划任务，不用你手动）

| 任务 | 时间 | 内容 |
|---|---|---|
| `FluxGroup-RepoSlim` | 每天 09:03 | 唯一打包点：`git gc` + 体积告警（loose>5000 报警） |
| `FluxGroup-StructureCheck` | 每天 09:17 | 条线自洽 + 子仓巡检 + `.git` 体积，出一屏报告 |

报告：`subsidiaries/cph4/fleet/STRUCTURE-CHECK.md`（不进 git）。

---

## 七、给其他机器的话

你们不用记本页所有内容，只要记住两条：

1. **拉完先跑 `git-setup`**，它绿了再干活。
2. **只写自己那条线的路径**，别人的线只读。

出了冲突：**后到者停手**，把情况写进自己工位的回执，让该线 owner 裁决——不要两边各改各的。
