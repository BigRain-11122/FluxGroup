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
| `K:\Fluxgroup\data\city-assets`（旧像素城市资产，Tools/cph4 零引用） | 270 | 0.19GB | `_attic/trash/20261203-games/data-city-assets` |
| 合计 | **99,040** | **10.32GB / 18 仓** | 清单 `_attic/trash/20261203-games/MANIFEST.json` |

- 联接 1 处：`FluxGroup\gaming\MiniGame` → `K:\Fluxgroup\MiniGame`（R1 先判联接；只摘链接，目标完好后再整体搬走）。
- 计划任务：注销 16 个 MiniGame* 游戏任务（原状态全部为 Disabled；XML 已导出到 `_attic/trash/20261203-games/scheduled-tasks/`，可原样注册回来）。
- 保活迁移：`MiniGameComfyKeepAlive` 的脚本原在 MiniGame 仓内 → 迁到 `K:\Fluxgroup\.codely-cli\comfy\ComfyKeepAlive_C.ps1`，任务名不变（`night_run.py` / `machine-state.ps1` 按名引用），实跑 `lastResult=0x0`。
- 空壳 `K:\Fluxgroup\Design`（0 文件）已删。

## 二、探针

- 源路径 5/5 不存在、目标 5/5 在位；`K:\Fluxgroup` 顶层现为 archive / data（仅 BigMoney-data）/ FluxGroup / .tools / .codely-cli / .fleet-worker。
- HQ 仓 tracked 面零变化：清理前后 `git status` 对比只有既有的 `?? cph4 / ?? silicon-earth / M cph4 / M Tools`（`gaming` 本就不在版本库，`_attic/` 被 .gitignore:403 忽略）。
- 产线无感：ComfyUI 0.46.0 `/system_stats` OK；MV-Loop-Tick 18:06 续提交 BURN768；quant watchdog 18:07 心跳；quant 日志近 15 分钟零条提及被下线路径。
- `lines_check.py` rc=0（条线=11 顶层项=22，通过）；`subrepo_probe.py` 错误=1 为既有项（GimmeAll 在 bm-a，本机路径从未存在），非本次引入。

## 三、没动的（等 CEO 一句话）

- `silicon-earth` / `life` / `domain` / `compute`：ORG-V3 定为主营 + 居民域 + 商业化域 + 算力，不是游戏子公司；本机合计 0.31GB。
- `cph4/fleet/game-v1`（155 处代码引用）/ `game-v2` / `car-gaming-v1`：版本库内跟踪件，要先改引用。
- 远端 MiniGame 仓与其它机器：正典 `NESTED-REPOS-v1.md`（12-03 16:26）仍把 MiniGame 列为 active（L6），本机未动机队。
- 冷归档 `K:\Fluxgroup\archive\_legacy`（旧游戏原型 2.31GB）。

## 四、规则自查

R1 先判联接 = yes；R3 删除默认可回（Move 到 _attic/trash）= yes；R7 未 `git add -A`、只点名路径 = yes；R8 动手前报影响面/可回性/探针 = yes。未硬删、未 force、未动 production/ 与 queue-receipts/。
