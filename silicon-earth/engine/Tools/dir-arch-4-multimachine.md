# 多机并行 git 结构（dir-arch-4）

> 只读体检 2026-12-08，未改工程、未起引擎。【实测】=本次命令输出，【推断】=据此判断，【正典】=memory/cph4 既有结论。
> 上位：`.codely-cli/memory/topics/silicon-earth-git-topology-20261207.md`、`fleet-repo-governance-20261130-1203.md`、`subsidiaries/cph4/fleet/NESTED-REPOS-v1.md`。

## 1 现状：engine 是超级仓的子目录，不是独立仓【实测】

- `silicon-earth/engine/.git` 不存在；`git -C engine rev-parse --show-toplevel` = `D:/FluxGroup`，git-dir = `D:/FluxGroup/.git`；分支 `silicon-earth`，HEAD `41409e8d1`（12-08）。仓根无 `.gitmodules` → 不是 submodule。
- 分叉：`silicon-earth` 对 `origin/main` 领先 **743**、落后 **392**，merge-base `ad7203609`；标题以 `loop(plan)` 开头 **538** 条（正典 12-07 记 725，口径未注明，量级一致）。`66c33666b`（backup/silicon-earth-local-20261207）是祖先，其后仅 2 条。
- **`origin/main` 中 `silicon-earth/engine` 跟踪文件 = 0**：引擎只活在本机分叉分支；12-07 的 main 对齐 worktree（`D:\FluxGroup-store\worktrees\silicon-earth-main-20261207`）里没有 engine → 任何"对齐 main"都不能当引擎基线。
- 入库面：engine 跟踪 **202** 路径 / **27.6MB** / 最大单件 14.8MB；engine 历史 **9** 条提交（首条 12-03 `dc5f8e2f8` "独立到 silicon-earth/engine"），去重 **292** 对象 / **27.7MB**。
- 未入库面：`Assets` 磁盘 7,560MB / 192,392 文件；`ThirdParty` 7,250MB / 190,916 文件 / **0 跟踪**；`Art` 124MB / 418 文件 / 仅 3 跟踪；`Library` 18,761MB 已被 ignore。`git status -uall -- engine` = **192,201** 行。
- 仓体量：`.git` 5,200MB，pack 5.00GiB / 250,510 对象；`.git/lfs` = 0MB（LFS 已安装、从未使用）。
- 文档与现实脱节：`engine/README.md`/`OWNERS.json` 要求 `origin/engine-baseline`，`branch -a` 无此分支；`engine_guard.py` 以 `SE=..` + `engine/` 前缀判越界，绑死"父仓 + 子目录"。
- 编辑器：`ProjectVersion.txt` = 2022.3.62t19 / 1.11.2；实际可执行在 `D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe`，README 写的 `C:\Program Files\...\Tuanjie.exe` 实测不存在（该目录只剩 `Editor/Data`）；62t15 同处并存。

## 2 多机结构建议：一条基线 + 短分支 + 每机一个 worktree

- 基线：`main`（即 engine-baseline 落地后的名字）受保护，只由集成席 `--no-ff` 合并；功能分支 `feat/<Feature>/<machine>`，寿命 ≤3 天；功能机不直提基线。
- worktree：每机只检出自己那条分支：`git worktree add D:\FluxGroup-store\worktrees\<machine>-<feature> -b feat/<Feature>/<machine> origin/main`。路径禁中文/冒号（冒号路径会让所有 Windows 机 checkout 失败，正典已判）。
- 大文件三分类（红线：单件 **>95MB 一律禁入 git（LFS 也不解锁）**；单批 push **≤200MB**）：
  - 生成物 `Library/ Temp/ Logs/ obj/ Build/ UserSettings/ *.csproj *.sln` 保持 ignore，另补 `MemoryCaptures/`。
  - 第三方包与参考资产（实测 7.25GB，含 .psd/.unitypackage/.fbx 原始件）：**不入库**。改为 `subsidiaries/cph4/tools/thirdparty.lock.json`（包名/版本/文件数/sha256）+ 本机安装脚本 + `SE_ASSET_CACHE` 共享缓存；只入库导出件 + manifest。这是"别的机器打不开工程"的根因。
  - 自产二进制：优先"管线产物 + manifest"（OWNERS 规则 >20MB）；确需版本化的少量 <95MB 文件才进普通存储，按目录分批推。
- LFS 取舍：**不开**（除三条件同时成立：必须版本化、50–95MB、无法管线化）。理由：`.git/lfs` 0MB 说明无存量；LFS 只改存放位置，clone 后仍需 `git lfs pull`，机队跨网更慢；GitHub LFS 配额按账户计费页为准。若开，只在 `.gitattributes` 显式列扩展名，禁 `*` 通配。
- push 纪律：直投一律 `git push origin <sha>:main`（必须带 `origin`，否则 `<sha>:main` 会被当成远程名）；批量前用 `git rev-list --objects A..B | git cat-file --batch-check` 求总字节，超 200MB 拆批。**禁 `reset --hard`**（743 条本地提交 + 75 件未提交现场只有这一份，正典）。

## 3 与上层仓解耦：过渡用同仓分支，终局独立仓

- 耦合清单【实测】：`silicon-earth/CONTRACTS/snapshot.schema.json`、`modules/m-a4-engine/subsidiaries/cph4/docs/{engine_base_check,verify_region_view}.py`、`silicon-earth/tools/engine_guard.py`（SE=父目录）、`REPORTS/` 集成记录。解耦=把这四项做成"版本化契约 + 冻结副本"，不是删掉。
- 方案 A（可立即做，零审批）：仓不变，`git subtree split --prefix=silicon-earth/engine -b engine-baseline`。git 2.56 自带 subtree（实测命令存在），`filter-repo` 未安装。产物：9 条提交 / 292 对象 / 27.7MB，远低于 200MB 单批；只写对象、不动工作树。代价：克隆仍背 5.2GB `.git`，第三方包仍要本机装。
- 方案 B（终局，需 CEO 批建仓）：新仓 `SiliconEarth`，`main` = A 的分支历史，单批 27.7MB 可推；主仓只留 `ENGINE-REF`（一行 sha）或 submodule 指针。收益：loop 提交与业务正典不再污染引擎，clone 从 5.2GB 降到 ≈28MB（实测历史 27.7MB）。成本：`OWNERS.json`/`engine_guard.py` 的 `engine/` 前缀要改（split 后树根即 engine），契约需冻结副本；建仓属"账号/建仓"保留面（NESTED-REPOS-v1 §四.1），不代决。
- 不建议"原仓 submodule 原地化"：主仓 5.2GB + 743 条分叉提交的 clone 成本不会因 submodule 消失，反多一层指针同步。先用 `ENGINE-REF`，需要锁版本时再升 submodule。
- 数据面边界：世界状态/事件流/快照实现留在 Python 单写者；engine 仓只读契约，契约变更 = engine 的 D 级裁决，不许顺手改 schema。

## 4 模块锁 / 工位 claim：目录即锁，分支即锁

- 锁粒度 = `Assets/<Feature>/`（必须自带 `.asmdef` + `Tests/`）。现有 **22** 个 asmdef（自有：RegionView、SiliconWeather、UGC、VoxelForge 各 2–3 个；其余为 MK/Cozy/StylizedWater2 第三方）。`Assets/Art/`、`Assets/SiliconToon/` 尚无 asmdef → 迁移时补齐，否则"一目录一机器"没有编译边界可依。
- 三层 claim：
  1. 静态所有权：`OWNERS.json` + `engine_guard.py`（越界 rc=1，可 `--selftest`），已有，直接复用。
  2. 动态工位：分支名 `feat/<Feature>/<machine>` 即锁；开工在 `_data/engine-queue.jsonl` 追加 `{module,branch,machine,start,ttl:12h}`，合并即关行。**不入库**（每机都改同一文件必冲突）。
  3. 合并串行：集成席独占 shared 段，三闸全绿才进基线；红则退回分支，不改基线。
- 不阻塞：TTL 到期自动可抢；抢前必须 `git fetch` 确认对方分支未合并；**未 push 的本地提交不算持有**（正典：改完立刻 push）。
- shared 段（`_Core/ Scenes/ Editor/ Packages/ ProjectSettings/ OWNERS.json`）只有集成席写；功能机跨功能只走 `_Core` 契约，不引用别家内部类型。

## 5 迁移分步（每步可回滚；禁 reset --hard）

| # | 动作 | 验证判据（全绿才进下一步） | 回滚 |
|---|---|---|---|
| 0 | 封存：`git tag -a pre-engine-split-20261208 41409e8d1`；确认 `backup/silicon-earth-local-20261207` = 66c33666b；整仓 bundle 落 `D:\FluxGroup-store\backups\`（离线、文件名禁冒号） | `rev-parse HEAD` 仍 41409e8d1；`status -uall -- engine` 仍 192,201 行；`git bundle verify` 通过 | 删 tag（无副作用） |
| 1 | 切基线：`git subtree split --prefix=silicon-earth/engine -b engine-baseline`（只写对象，不动工作树） | 提交数 = 9；`ls-tree -r` = 202 文件；最大 blob = 14.8MB；历史 292 对象 / 27.7MB；`silicon-earth` HEAD 未动 | `git branch -D engine-baseline` |
| 2 | 首机 worktree：`git worktree add D:\FluxGroup-store\worktrees\engine-main engine-baseline` | 编辑器打开无 missing script、Console 0 `error CS`；`Tuanjie.exe -batchmode -nographics -quit -projectPath <wt> -runTests -testPlatform EditMode` rc=0；`engine_base_check.py` rc=0；`verify_region_view.py` rc=0（需快照）；`silicon-earth/tools/ready.py` 10/10（先跑 `setup.py`，否则顺序假红） | `git worktree remove --force`；原树未动 |
| 3 | 结构提交①（只结构）：补 `.gitignore`、`thirdparty.lock.json` + 安装脚本、`OWNERS`/guard 路径适配、契约冻结副本、pre-push 大件闸（按对象 cat-file，>95MB 拒） | 纯文本提交，`git show --stat` 无二进制；guard `--selftest` 全 PASS；无 >95MB 对象；JSON 均可解析 | `git revert <sha>` |
| 4 | 内容提交②（只内容）：按目录补必需自产资产，单批 ≤200MB；ThirdParty 仍不入库 | 每批实测字节 ≤200MB；`ls-tree -l` 无单件 >95MB；重开工程 0 missing；EditMode 仍绿 | `git revert` 或弃分支 |
| 5 | 独立仓（可选，需批）：建仓 → `git push origin engine-baseline:main` → 各机改 remote；主仓写 `ENGINE-REF` | 新仓 `ls-remote` 与本地 sha 一致；全新 clone（≈28MB）能开工程并跑绿第 2 步全部判据；`ENGINE-REF` 的 sha 在新仓可达 | 各机 `remote set-url` 回原仓；revert `ENGINE-REF` |

- 两次提交分界必须干净：①只有结构、②只有内容；任何一步红，停在该步，不推下一步。判"绿"只认退出码 rc=0，不认日志观感。
- 单批上限按 push 实测字节算，不按文件个数估；engine 全历史 27.7MB，A/B 两方案都能一次推完。
- 回滚永不使用 `reset --hard`：本机 743 条提交与 75 件未提交现场（正典）只此一份。
- 编辑器路径先校准：本机实际为 `D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe`，README 的 C 盘路径已失效，第 2 步前必须先改文档或改用环境变量 `TUANJIE_EXE`，否则"引擎能否打开"无法被机械验证。

## 结论

- 现在：engine = "5.2GB 超级仓里的 202 个跟踪文件"，引擎内容绝大部分在磁盘而不在 git 里，多机复制无法靠 clone 完成。
- 先做 A（同仓 `engine-baseline` + worktree + 第三方 lock，零审批、当天可做），再申请 B（独立仓，clone 降到 ≈28MB）。B 不做，多机并行只是"多台机器各自拥有一份只有自己有的工程"。
