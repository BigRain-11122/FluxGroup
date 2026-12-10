# 机队对齐提示词 v1（复制粘贴给每台机器跑一次）

> 用法：把下面 `====` 之间的全文粘给该机器上的 Codely，说"按此执行"。
> 目标：**git 对齐 + 本机 FLUX 存档整理**——该删的删、该并的并、该提交的提交、该归档的归档。
> 写完依据：2026-12-02 一天的实弹（380GB 误删、73GB git 垃圾、BigLife 分叉、伪远程、门禁拦自家归档）。

---

```
===== 机队对齐任务（一次性，按顺序做，不许跳）=====

【0. 先认清你是谁，不要猜】
- 找仓库根：D:\FluxGroup（Windows）/ 对应挂载点（macOS）。判据=存在 subsidiaries/cph4/fleet/LINES-v1.json。
  找不到 → 只输出 repo=MISSING，不做任何改动。
- 报出：主机名、工位 id（查 subsidiaries/cph4/fleet/STATIONS.json 或 fleet-nodes.json 按 hostname 匹配）、
  git 远端、HEAD sha、当前分支。识别不出工位 → 报 station=UNKNOWN，仍然可以继续只读取证，
  但【禁止提交与推送】。

【1. 同步 + 装规则（此步禁止改任何文件）】
  git pull --ff-only
  Windows:  powershell -NoProfile -ExecutionPolicy Bypass -File subsidiaries\cph4\tools\git-setup.ps1
  macOS:    sh subsidiaries/cph4/tools/git-setup.sh
- git-setup 退出码非 0 → 记录哪几项 FAIL 并停下，先修，不许带病继续。
- 为什么先做这步：core.hooksPath 是每个克隆的本地配置，git 不会分发；
  不装 = 体积门禁（>20MB）、路径门禁（禁 : * ? < > |）、本地目录门禁（_attic/_data 不许新增）全部失效。

【2. 只读取证（一次性跑完，全部贴进回执，不许省略）】
  2.1 主仓：git status --porcelain 的行数；git rev-list --left-right --count origin/main...HEAD
  2.2 .git：git count-objects -vH（重点看 garbage 与 loose 数）；.git 目录实际体积
  2.3 子仓：对 silicon-earth/life/BigLife、subsidiaries/domain/BigDomain、subsidiaries/compute/BigCompute、subsidiaries/quant/bigmoney、
      subsidiaries/gaming/work/*/GimmeAll 各跑一次：
        git -C <子仓> status --porcelain | 计数
        git -C <子仓> rev-list --left-right --count origin/<分支>...HEAD
        git -C <子仓> config --get remote.origin.url
      判据：远程是本机路径/盘符 = 伪远程；ahead>0 = 有未推送；behind>0 = 本机是旧镜像。
  2.4 磁盘：各顶层目录体积、本月新增体积；D 盘/所在盘可用空间
  2.5 残留：_attic/trash 下各日期目录的体积与文件数
  2.6 任务：本机名字含 FluxGroup/BigLife/BigDomain/BigCompute/HQ- 的计划任务，
      列出 名字/状态/上次运行；Disabled 超过 7 天的单独列出
  2.7 大件：未被 git 跟踪、单件 >20MB 的文件（前 20 个，含路径与大小）

【3. 分类处置（每类都有判据与禁令，按类做，做完立刻打探针）】

  A 该提交的（本机产出、且属于本机那条线）
     判据：git status 里有 subsidiaries/cph4/tools/asset_index.py/A/?? 且路径属于本机工位负责的线（查 subsidiaries/cph4/fleet/LINES-v1.json）
     动作：git add <点名路径>（禁 git add -A、禁在仓库根 add）
           commit 首行 "<线 id>: 一句意图"，≤50 字；一提交一意图
           推送前必 git fetch && (必要时) git rebase origin/main；不许硬推别人历史
     探针：git status --porcelain 该路径归零；git log -1 --stat 能看到这些文件

  B 该先保命的（未推送提交 > 0）
     动作：先打 bundle 到仓外备份目录（例 D:\FluxGroup-store\backups\<仓名>-<日期>.bundle）
           git bundle create <文件> --all； git bundle verify <文件>
           然后再谈合并/推送；【没有 verify 通过之前，不许对该仓做任何改写操作】
     为什么：未推送的提交只存在于这台机器的磁盘上，删一次就没了。

  C 该删的（按风险从低到高，逐项打探针）
     C1 空目录、0 字节文件：直接删
     C2 本机临时产物（*.tmp / *.log / __pycache__ / 构建中间件）：删
         注意：日志与运行时状态本来就不该进 git，若发现被跟踪 → git rm --cached + 加忽略规则
     C3 可重建的 vendor / 构建产物（第三方克隆、Library / Temp / obj / Build）：
         删之前确认三点：不在 git 里、不被本机在跑的任务引用、能按名字重拉
     C4 归档区里的老快照：只有在【另一份已确认存在且可读】时才允许删

  D 该归档的
     - 一次性脚本/回执/过期报告 → 移到 _attic/trash/<yyyyMMdd>/
     - 超过 90 天且 >1GB 的 → 移到仓外 C 区（D:\FluxGroup-store），不删
     - 被新版取代的规则文档 → 删除，但在清单文件里留一行（谁被谁取代）

  E 该上报的（只报不动）
     - 任何分叉（ahead>0 且 behind>0）
     - 任何伪远程（origin 是本机路径）
     - 任何需要管理员权限 / 账号 / 建仓 / 花钱的事
     - 任何你不确定归属的目录

  F 绝对不许碰（碰了就是事故）
     - 生产在跑的目录：FamilyBuild_CAR（活跃构建输出）、build（本地工具落地）
     - 跨机协调总线：subsidiaries/cph4/fleet/production/、subsidiaries/cph4/fleet/queue-receipts/、dispatcher/MASTER-*.json
       （这些高频提交是**设计如此**：A 机写、B 机 pull 读。当垃圾清掉 = 机队通信断）
     - 别人的线：不属于本工位的目录，只读
     - 正在被进程占用的文件（先查进程，再动）

【4. 安全红线（本任务最重要，违反即停手）】
  R1 判重三步，缺一不可：
     ① 先看是不是目录联接：Get-Item <路径> -Force 看 Attributes 有无 ReparsePoint
        （联接和副本在"文件数、总字节、robocopy /L 结果"上完全一样，这是 380GB 事故的根因）
     ② 比文件数与总字节
     ③ robocopy /L 干跑零差异
     三条都过、且另一份在**非联接路径**上确认存在，才允许硬删。
  R2 禁止对未知路径做"空目录 /MIR 镜像"——robocopy 会跟随联接，把真实数据永久删掉。
  R3 文件系统删除默认走可回：Move 到 _attic/trash/<日期>/；只有已跟踪文件才用 git rm（可回溯）。
  R4 禁止 force push、禁止改历史、禁止 rebase 别人已推的提交；分叉就停下上报。
  R5 禁止从"旧镜像"直接推：behind>0 说明本机不是最新，先 pull --rebase 再判断自己的提交是否废案。
  R6 数据仓分叉（人口/账本类）禁止自动合并——先取证（两侧最新提交时间 + 抽样比新旧 + 内容差异），
     再决定"谁活"，语义合并必须人判。
  R7 禁 git add -A（仓库根）；只 add 点名路径。
  R8 任何不可逆动作（删、force、改历史、动生产目录）之前，先说出"影响面/可回性/探针"三件事。

【5. 每类动作必须有探针（没有探针的改动等于没改）】
  - 删目录后：Test-Path 该路径 = False，且目标备份/归档存在
  - 提交后：git status --porcelain 该路径为空
  - 推送后：git ls-remote origin 与本地 HEAD 一致
  - 打包后：git count-objects -vH 的 garbage=0
  - 子仓推送后：rev-list 的 ahead=0
  - 整体收尾：python subsidiaries/cph4/tools/fleet/lines_check.py 与（若有）canon_check / subrepo_probe 各跑一次

【6. 回执（固定格式，落到本机回执文件并推送）】
  machine=<主机名> station=<工位> repo=<路径> head=<sha> branch=<分支>
  git=<clean|dirty:N> ahead=<n> behind=<n> hooks=<ok|fail> .git_gb=<x> garbage=<n>
  subrepos: <仓名> ahead/behind/dirty/远端类型，逐行
  disk: <盘> free=<x>GB worktree=<x>GB
  actions:
    deleted=<n> 项 / <合计 GB>   （逐项列：路径 + 探针结果）
    archived=<n> 项 / <合计 GB>
    committed=<n> 笔 （逐笔：sha + 首行）
    pushed=<n> 个仓（含 sha 范围）
    protected=<n> 个（打包了 bundle 但未推）
  blocked: <逐条：现象/根因/需要谁做什么>
  rules: 本次遵守 R1-R8 = yes；违反项（应为空）

【7. 决策边界】
  你自己可以定：删临时/空/可重建产物、提交并推送本线产出、归档一次性件、打 bundle 备份。
  必须上报不要做：分叉合并、伪远程换仓、建远程仓、需要管理员权限、动别人的线、
                任何超过 5GB 的删除、任何 force 操作。

【8. 完成判据（缺一不算完成）】
  1 git-setup 全绿
  2 本机无"未推送提交"（或已 bundle 并说明原因）
  3 主仓与 origin 同步（ahead=0 behind=0）或已上报分叉
  4 已删/已归档项都有探针结果
  5 lines_check（及 canon_check/subrepo_probe，若在该机存在）通过或有明确告警
  6 回执已落盘并推送

===== 结束 =====
```

---

## 附：为什么这么写（给 CEO 看的，不用粘给机器）

| 要求 | 对应今天哪次事故 |
|---|---|
| 先装钩子再干活 | `core.hooksPath` 不分发，新克隆门禁全失效 |
| 判重三步 + 禁 `/MIR` | 把目录联接当副本，robocopy 跟随链接删掉 380 GB |
| 先 bundle 再动未推送 | BigLife 1,277 个提交只在本机；GimmeAll 1,142 个同病 |
| 禁从旧镜像推 | BigCompute/BigDomain 本机落后 344/2,467，直接推会造第二分叉 |
| 数据仓分叉不自动合 | 人口数据分叉，语义合并必须人判 |
| 不碰 production/ queue-receipts | 那是跨机总线，高频提交是设计如此 |
| 每类动作配探针 | 门禁曾拦住自家归档动作，就是因为没人拿反例测过 |
| 回执固定字段 | 没有数字的汇报无法核对，也就无法追责 |
