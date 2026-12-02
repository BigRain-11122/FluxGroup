# 归档台账 · 2026-11-30（CEO「先把所有的都整理一下，该停的停，该删的删」＋「你一次性全部解决」）

> 原则：先归档可回滚，只有真垃圾与可再生件真删。
> 状态：git 工作区已清零，`main` 与 `origin/main` 已合流（ahead 52 / behind 0）。

## 一、停（配置层）

| 项 | 动作 | 恢复方式 |
|---|---|---|
| 8 条本地 lane | `.codely-cli/state/LANES-PAUSED`（设计态总开关） | 删该文件 |
| 账号自动发送 `AUTOPILOT-v1.json` | `kill_switch=true`、`tier2_enabled=false` | 改回 false；原件=`config-backup/` |
| 公众号后台 UI 自动化 `gzh_publish.py` | 加运行护栏：未设 `FLUX_ALLOW_GZH_UI_PUBLISH=1` 即 `exit 4`（已实测拦截） | 设环境变量 |
| FluxGroup LaunchAgent | 早前已 bootout+disable，归档至 `~/Library/LaunchAgents/disabled/20261130-ceo-stop/` | 拷回 + enable + bootstrap |
| Ollama | 已退出 | `open -a Ollama` |

## 二、归档后已删权重（释放 2696MB）

训练 22/24 批移入 `social-train/` 后，本日进一步删除其中 `*.safetensors`／`ckpt*`／`optimizer*`，只留 `train.log`、`RUN.json` 等元数据（193 个文件 / 3MB）。
保留依据：145 次配对评测胜率 54%（不显著）、78 份权重已丢、41 轮裁决仅 4 KEEP、`ACTIVE.json` 指向批仍留在工作区。

## 三、移动归档（可回滚）

| 原位置 | 现位置 |
|---|---|
| `cph4/fleet/social/train/RUNS/` 22 批 | `social-train/`（权重已删，元数据留） |
| `~/cph4`、`~/ai-lab`、`~/deliverables`、`~/FluxInbox`、`~/models` | `stray/` |
| `FluxGroup/K:`、`FluxGroup/gaming/`（107 件） | `stray/`（gaming 与副本逐文件一致后移出） |
| `queue-receipts/biz-mv-publish-checklist-20261130.md`（转义乱码）、`biz-car-gaming-20261130.md`（截断） | `receipts-bad/` |
| 全部分支快照（56 个） | `branch-snapshot-20261130.txt` |

## 四、真删除（不可回滚，均可再生/垃圾）

| 项 | 体量 |
|---|---:|
| 归档区 22 批训练权重 | 2696MB |
| `~/BigLoom/gzh/vendor/md/node_modules` | 1230MB |
| `.git/objects/pack/tmp_pack_*` 2 个 | 14MB |
| `__pycache__` 12 个目录 | — |

## 五、git 手术（解决"44 ahead / 7 behind"）

1. 卡死的 49 步 interactive rebase：先建保底分支 `rebase-result-20261130`(05d8317e9)，再 `--abort` 回到 34221280e
2. 改用 `git merge origin/main`：6 个冲突全是运行时产物（`lanes/bm-*.json`、`PRODUCTION-*-*.jsonl`），一律取 origin 版并校验 JSON 语法 0 坏行
3. 合并后两个整理提交：`5f11fc45c`（归档/停用/忽略）、`258878f24`（移出与残留落库）
4. 删除已并入主干的 5 个分支；其余 51 个 rescue/backup 分支保留（内容未并入，删除即永久丢失）
5. `git repack -adf --depth=250 --window=250` 重压缩（非破坏性）

## 六、未做（需要 CEO 决定或属跨机动作）

1. **`.git` 历史瘦身到 GB 级以下**：7.2GiB 是**可达历史**里的大文件（旧视频/权重），`gc`/`repack` 删不掉。真瘦身＝`git filter-repo` 重写历史 → **4 台机器的 clone 全部失效、必须重克隆**，属跨机不可逆动作
2. 51 个 `rescue/rebase-abort-*`、`backup/*` 分支：内容未并入主干，删即丢，等 CEO 定
3. `media/mv0001-handover` 与 `cph4/fleet/mv0001-handover`：**经比对不是重复**（前者仅 1 个 873B 的 `v731/i2v-e05.json`，后者 1221 文件），保留
4. `BigLoom/gzh/vendor/md` 剩余的 `install.sh`／`UPSTREAM.json`／`apps` 保留（重装入口）

---

## 七、最终实况（2026-11-30 收口）

| 项 | 值 |
|---|---|
| git 工作区 | 未提交 0 |
| 与远端 | ahead 51 / behind 0（分叉已合流） |
| HEAD | `622c46196`（合并 `b480bf3cd` 之上一个整理提交） |
| HEAD 树内 safetensors | **0**（误入的两个提交已软回退重做，未留权重） |
| `.git` | 8658MB（pack 7.2GiB + 松散约 1.24GiB） |
| FluxGroup 总体 | 11682MB（整理前 13148MB） |
| 磁盘可用 | 207Gi |

### 关于 `.git` 为何瘦不下来（重要）

1. 本仓是 **partial clone**（`remote.origin.promisor=true`）：缺对象时 `repack`/`gc`/`prune` 会自动联网补对象，表现为**长时间无任何输出**（两次实测各挂 5–8 分钟无进展）
2. 松散对象里 29MB 级的 blob 经 `cat-file` 确认**可达**（历史里就有训练权重），`prune` 无权删除
3. 因此非破坏性手段已到顶。真瘦身＝`git filter-repo` 重写历史，代价是 **4 台机器的 clone 全部失效、必须重克隆**，属跨机不可逆动作，留待 CEO 决定

### 分支现状

- 删除：5 个已并入主干的分支
- 保留：51 个 `rescue/rebase-abort-*`、`backup/*`（内容未并入主干，删即永久丢失）
- 全量快照：`branch-snapshot-20261130.txt`
