# 机队 git 科学管理模型 v1（2026-12-03）

> 依据：实测 40 条远端分支、两个作者身份、日提交 100–436 次、本地 main 落后 275。
> 目标：**让任何一台机器做任何一次提交时，都不会踩到别人**。

---

## 一、先看清病根（都是今天量出来的）

| 现象 | 实测 | 后果 |
|---|---|---|
| 分支泛滥 | 远端 **40 条**，main 只有 1 条 | 没人知道哪条是活的；合并时选错源 |
| 身份分裂 | `孙君晟 <sjs208@qq.com>` 与 `junsheng.sun <junsheng.sun@unity.cn>` 并存 | 追责、统计、权限全失效 |
| 提交频率 | 日 100–436 次 | 大部分是运行时状态，不是真改动 |
| 本地 main 落后 | 275 个提交 | 所有机器都从自己分支推，main 成了摆设 |
| 工作树被切分支 | 今天两次（提交落错分支） | "我刚推的东西不见了" |
| 数据仓双写 | BigLife 曾领先 1,277 / 落后 27,955 | 数据分叉，不能自动合 |

**一句话：把"传消息"和"存真相"混在了一条 git 上。**

---

## 二、三通道分离（核心）

| 通道 | 承载 | 用什么 | 频率 | 规矩 |
|---|---|---|---|---|
| **A 真相通道** | 代码、文档、契约、正典 | **git** | 低（有意图才提交） | 一个意图一个提交；推前 rebase；禁 force |
| **B 状态通道** | 心跳、回执、队列、日志 | **NATS 总线 / 本地文件** | 高（分钟级） | **不进 git**；日志已加 `*.log` 忽略 |
| **C 备份通道** | bundle、镜像、冷数据 | `D:\FluxGroup-store` | 日/周 | 不进 git，不上 GitHub |

判断口诀：**"这条数据别人 clone 下来要不要？"** 要 → A；只是"知道此刻在跑什么" → B。

---

## 三、一机一分支（工作树与分支绑定，永不切换）

| 机器 | 固定分支 | 权限 |
|---|---|---|
| 公司生产力机 bm-a | `bm-a` | 可推自己分支；**不直接推 main** |
| 传家宝 bm-c | `bm-c` | 同上 |
| 小钢炮 bm-b | `bm-b` | 同上 |
| MacBook bm-m | `bm-m` | 同上 |
| 合并机（默认 bm-a 的专用工作树） | `main` | **唯一可写 main 的工作树** |

**规则**：
1. 每台机器的 checkout 长期停在自己分支，**不许 `git checkout` 到别的分支**。
2. 需要合并时，由合并机在它的 main 工作树里 `git merge --no-ff bm-c` 并推送。
3. 分支泄漏（有人在 bm-a 工作树上切到 main 提交）= 违规，`branch_guard.py` 每日抓。

**为什么不一机多分支**：今天两次"提交落错分支"都是同一个工作树被两个会话切换造成。绑定后，物理上不可能落错。

---

## 四、身份统一（否则一切统计失真）

每台机器一次性设置：

```powershell
git config --global user.name  "孙君晟"
git config --global user.email "sjs208@qq.com"
# 或按机器区分为：孙君晟(bm-a) 等，但 email 必须统一
```

**判据**：`git log --format='%ae' | sort -u` 只应出现 **1 个** email。

---

## 五、分支回收（40 → ≤6）

保留：`main` + `bm-a` + `bm-b` + `bm-c` + `bm-m` + 至多 1 条在飞特性分支。
其余 34 条（`bm-a/pending-*`、`agent/T1x`、`codex/*`、`rescue/*`、`node/*`、一次性日期分支）→ **先打成 bundle，再删**。

判据：删分支前 `git log <分支> -1 --format=%cI`，超过 30 天且未合入 main = 可删候选。

---

## 六、合并纪律

1. **推前必 rebase**：`git fetch && git rebase origin/main`（在自己的分支上）。
2. **禁 force push**；唯一例外=新仓 stub 覆推，需 `--force-with-lease` + 记档。
3. **禁 rebase 别人已推的提交**（会改写他人历史）。
4. **冲突时后到者停手**：不解决就上报，不许两边各改各的。
5. **数据仓（人口/账本）单独治理**：一仓一写者；分叉先取证再定"谁活"，禁止语义合并。

---

## 七、机检（`subsidiaries/cph4/tools/fleet/branch_guard.py`）

| 检查 | 判据 | 违规动作 |
|---|---|---|
| 分支绑定 | 本机当前分支 == `FLEET-BRANCHES.json` 里该机的分支 | 报红，提示切回 |
| 落后程度 | `origin/main..HEAD` 落后 > 50 | 报警：该 rebase 了 |
| 未推送 | HEAD 领先 origin/<自己分支> > 0 | 报警：先推自己分支 |
| 身份 | 全仓 email 去重后 > 1 | 报警：统一身份 |
| 分支总量 | 远端分支 > 8 | 报警：该回收 |

接入每日 09:17 的 `FluxGroup-StructureCheck`。

---

## 八、三十天内要落地的三件

1. **统一身份**（每台机器一次，5 分钟）
2. **一机一分支**（配置 + branch_guard 上线）
3. **分支回收 40 → 6**（先 bundle 再删）

做完这三件，"提交落错分支""谁推的""为什么 main 落后"这三个问题会从根上消失，剩下的才是真工作量。

---

## 九、实施记录

### 2026-12-03 分支回收（40 → 7）已执行

**安全网**：全仓 `--all` bundle = `D:\FluxGroup-store\backups\fluxgroup-all-20261203.bundle`（4,933 MB / 54 refs，含全部 41 条远端分支）。删除前已确认 bundle 内含每条待删分支的 ref。

**保留 7 条**：`main` · `silicon-earth` · `codex/ugc-import-v2` · `codex/ugc-a1-hd` · `codex/ugc-import` · `codex/region-view-v1` · `work/org-domains`（后 5 条当天仍有提交）。

**删掉 34 条**：`bm-a/pending-*`(6) · `node/*`(3) · `rescue/*` · `mv-v731-rescue` · `machine/*` · `agent/T13-T15` · `bm-a-backup-20261107` · 一次性日期分支等。
判据：**已合入 main 或独有提交为 0 的直接删；有独有提交的（共 27 条）在全量 bundle 里留底后删**。

**顺带**：本地也清到 5 条（`codex×2` / `main` / `silicon-earth` / `work/resident-boundary-fix`），
其中 `backup/bm-a-art-20261201`（265 独有提交）先打 `bm-a-art-branch-20261203.bundle`（607 MB）再删。

**剩余待办**：身份统一（当前 6 种 email）、一机一分支绑定（本机仍停在 silicon-earth）。
