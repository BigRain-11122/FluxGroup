# CLEANUP-bm-c-20261203 — 只留自媒体+金融：游戏仓下线回执（bm-c 本机）

> 令：CEO 2026-12-03 口头令，对传家宝（bm-c）会话下达，**仅本机执行，非机队令，他机勿自领**：
> 「你好好整理一下我本地的flux相关，你现在只有2个方向，一个是自媒体 一个是金融，其他的都给我删了」
> 「游戏仓都给我干掉」
> 时间：2026-12-03 17:44–2026-12-03 18:13｜机器：传家宝（bm-c / visual）｜repo `K:\Fluxgroup\FluxGroup`｜branch main｜HEAD 起点 `0dae3257b04b`

## 一、动作（全部可回，零硬删）

| 项 | 件数 | 体积 | 去向（同盘 rename） |
|---|---|---|---|
| `K:\Fluxgroup\MiniGame`（MiniGame 游戏仓克隆，GitHub 远端 0 未推送） | 62,031 | 5.30GB | `_attic/trash/20261203-games/MiniGame` |
| `FluxGroup\gaming`（FluxVerse 仓，远端 12-03 已删） | 28,821 | 2.42GB | `_attic/trash/20261203-games/FluxGroup-gaming` |
| `K:\Fluxgroup\projects`（16 个小游戏仓，其中 8 个无远端） | 7,467 | 2.41GB | `_attic/trash/20261203-games/projects` |
| `K:\Fluxgroup\Graybox`（SandReveal 灰盒） | 451 | 0.01GB | `_attic/trash/20261203-games/Graybox` |
| `K:\Fluxgroup\data\city-assets`（旧像素城市资产，subsidiaries/cph4/tools/cph4 零引用） | 270 | 0.19GB | `_attic/trash/20261203-games/data-city-assets` |
| 合计 | **99,040** | **10.32GB / 18 仓** | 清单 `_attic/trash/20261203-games/MANIFEST.json` |

- 联接 1 处：`FluxGroup\subsidiaries\gaming\work` → `K:\Fluxgroup\MiniGame`（R1 先判联接；只摘链接，目标完好后再整体搬走）。
- 计划任务：注销 16 个 MiniGame* 游戏任务（原状态全部为 Disabled；XML 已导出到 `_attic/trash/20261203-games/scheduled-tasks/`，可原样注册回来）。
- 保活迁移：`MiniGameComfyKeepAlive` 的脚本原在 MiniGame 仓内 → 迁到 `K:\Fluxgroup\.codely-cli\comfy\ComfyKeepAlive_C.ps1`，任务名不变（`night_run.py` / `machine-state.ps1` 按名引用），实跑 `lastResult=0x0`。
- 空壳 `K:\Fluxgroup\Design`（0 文件）已删。

## 二、探针

- 源路径 5/5 不存在、目标 5/5 在位；`K:\Fluxgroup` 顶层现为 archive / data（仅 BigMoney-data）/ FluxGroup / .tools / .codely-cli / .fleet-worker。
- HQ 仓 tracked 面零变化：清理前后 `git status` 对比只有既有的 `?? cph4 / ?? silicon-earth / subsidiaries/cph4/tools/asset_index.py cph4 / subsidiaries/cph4/tools/asset_index.py Tools`（`gaming` 本就不在版本库，`_attic/` 被 .gitignore:403 忽略）。
- 产线无感：ComfyUI 0.46.0 `/system_stats` OK；MV-Loop-Tick 18:06 续提交 BURN768；quant watchdog 18:07 心跳；quant 日志近 15 分钟零条提及被下线路径。
- `lines_check.py` rc=0（条线=11 顶层项=22，通过）；`subrepo_probe.py` 错误=1 为既有项（GimmeAll 在 bm-a，本机路径从未存在），非本次引入。

## 三、没动的（等 CEO 一句话）

- `silicon-earth` / `life` / `domain` / `compute`：ORG-V3 定为主营 + 居民域 + 商业化域 + 算力，不是游戏子公司；本机合计 0.31GB。
- `subsidiaries/cph4/fleet/game-v1`（155 处代码引用）/ `game-v2` / `car-gaming-v1`：版本库内跟踪件，要先改引用。
- 远端 MiniGame 仓与其它机器：正典 `NESTED-REPOS-v1.md`（12-03 16:26）仍把 MiniGame 列为 active（L6），本机未动机队。
- 冷归档 `K:\Fluxgroup\archive\_legacy`（旧游戏原型 2.31GB）。

## 四、规则自查

R1 先判联接 = yes；R3 删除默认可回（Move 到 _attic/trash）= yes；R7 未 `git add -A`、只点名路径 = yes；R8 动手前报影响面/可回性/探针 = yes。未硬删、未 force、未动 production/ 与 queue-receipts/。

## 五、续办（18:43）：MV 自循环改连续流

清理复核时发现自媒体循环每步做完要等下一个 2 分钟节拍才提交下一步（实测 18:15:37 收片 → 18:17:37 才提交），违背 CEO「每个完成以后马上下一个，不要等」；且同日发生过一次队列覆盖事故（17:18 并入的风之回旋 10 镜被一个长轮询实例的旧快照整表覆盖，28 行 → 18 行）。

- 根因：`mv-keeper.ps1`（daemon 保活）从未注册成任务，daemon 16h 寿命到点后无人拉，白天一直退化成节拍模式；四个写者（节拍 / daemon / sweep / 看门狗 R4-R5）共写 `shotqueue.jsonl` 且无互斥。
- 修法：①`mv_loop.py` 加全循环互斥锁（daemon 与节拍每次 tick 期间持有、步间释放；外部可在间隙写入）+ 合并写（只写回本 tick 改过的行，其余保留磁盘最新版）；②`loop_watchdog.py` R0/R1/R2 改为拉起 / 保活 daemon，daemon 在位时 R2b 不再因「队列空 + GPU 低」误杀，R4/R5 写队列须持锁；③`mv_sweep.py` 入口持锁；④节拍任务保留为兜底（锁被占即静默让位），daemon 进度同步写 `mv-loop-tick.log`。
- 自查：补丁 2 漏记「取下一条并推进」路径的已改动行，造成 `KF_GATE FAIL stone-Q11` 原地循环约 2 分钟（磁盘未损坏），18:39 补上并重启后恢复（18:39:35 提交 KF_A → 18:41:26 完成 → 18:41:27 提交 KF_B）。
- 探针：合并写 / 互斥锁 / 节拍让位三项单元验证在临时路径全过；步骤间隔 2 分钟 → 1 秒；看门狗日志只剩 start-daemon 与 observe；daemon.err 0 字节；丢失的风之回旋 10 镜持锁调用引擎 `refill()` 找回（18 → 28 行，原 18 行逐行未变）。
- 文件：`subsidiaries/cph4/tools/selfsubsidiaries/media/{mv_loop,loop_watchdog,mv_sweep}.py`；`K:\Fluxgroup\.codely-cli\mv-loop-tick.ps1`。

## 六、续办 2（19:14）：MV 自循环的闸与四项根因

复核 Q11 闸误杀时发现不是单镜问题，是四件事叠在一起。均已修，临时路径单元验证 19 项全过（`mv_loop.py` 13 处、`loop_watchdog.py` R4 重构）。

- **标定改了尺子，没改用尺子的行**：行内 `gate_type` 决定闸用哪把尺子；下午标定只放宽了 `place`，而 `stone-Q11`、`xq-X05` 两行仍写 `face`，引擎照旧判挂。导演裁决：Q11 是河面碎光空镜（无人脸），按 `place` 复验 A/B 双帧 rc=0，复用原帧直接进烧片（A 帧 19:03 被自动重出覆盖，已从 ComfyUI 输出目录 `mvloop_00103_` 找回）；X05 是夜路街灯设计，同改 `place`。
- **自动修正词在改坏片子**：闸连挂后，引擎和看门狗往提示词追加「smaller flame / 琥珀暖光 / 单光源」——这套词是给《石刻之约》的琥珀黑底写的，当天把河面反光、街灯、《风之回旋》冷灰晨光三镜都往错方向拽；看门狗解封无上限（Q11/X05 各被追加 3 次以上）。改为：连挂 3 次**终止阻塞**（`block_reason` + 失败项交导演席），提示词改写须按行显式开启（`auto_fix`）；看门狗 R4 只对无标记的瞬态失败做原阶段纯重试，每行最多 2 次。
- **LoRA 写死男主**：`lora_wf()` 不看行里的角色词，永远加载 `jman_v4`，女主镜 xq-X05 的 B 帧因此出成「台灯旁的男人」；闸只量曝光亮点、不认人，判了 PASS。改为 LoRA 跟角色词（`ljher` → `ljher_v1`，模型库已有），X05 的 kfB 补触发词后重出。
- **长镜与无限重试**：《风之回旋》10 镜均为 10–15 秒，同款 345 帧镜头 11 月已三次压死 ComfyUI；原引擎在「烧片无产出 / 尾帧不中」两处没有上限。改为：超过 240 帧在提交前拦为 `LONG_SHOT`（留 `long_probe` 口子：仅 480 档、预算放宽到 1 小时，供单镜探针）；烧片无产出 3 次、尾帧不中 2 次后终止阻塞。

停机窗口 19:03:58–19:13:55（引擎停、两节拍任务暂停），队列改前备份 `shotqueue.jsonl.bak-20261203-1913`，旧帧留存 `subsidiaries/media/mv-album-001-jay/kf-loop/_keep-20261203/`。19:13:55 起看门狗拉起单一引擎：Q11 烧 480 档，X05 首帧预取在队。

**导演席待办（不占 CEO）**：《风之回旋》10 镜现为 `BLOCKED[GATE-FILM]`——闸阈值是拿《石刻之约》的帧标的，对冷灰调片子每镜必挂（色温/高光占比/亮点团）。需先做按片标定（正控取已出片的风之回旋关键帧），再定长镜拆段方案；这两件做完之前不要手动解封，否则会重演「往冷调片子里塞火苗」。

## 七、20:50 CEO 终裁：回收站硬删 + 方向定谳

CEO 原话：「K:\Fluxgroup\FluxGroup\_attic\trash\20261203-games\ 删了 以后你就是金融和自媒体了！」

- **硬删已执行**（20:48:03–20:50:21，137 秒）：122,040 件 / 10,319 目录 / 14.1GB，零失败、零残留，目录已不存在。删前核对：无连接点、不在 git 跟踪面（`_attic/` 被忽略）、仓内零引用。
- **删前留档**：`DELETED-20261203-games.json`（18:05 清理清单原件 + 各游戏仓分支/上游/未提交数）。各仓相对远端**无未推送提交**（FluxVerse 0 领先；MiniGame 的「领先 9794」是相对早已失效的本地镜像 `dlocal`），丢掉的只有未提交的游戏改动。
- **本机游戏线计划任务**：18:13 已停 16 个；20:5x 复核 55 个启用任务，无游戏线残留。
- **方向**：以后只做金融、自媒体两条线，游戏线退役。远端 GitHub 游戏仓与软著申请材料未动，等 CEO 一句话。
