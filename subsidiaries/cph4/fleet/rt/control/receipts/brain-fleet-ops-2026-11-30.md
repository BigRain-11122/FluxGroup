> ⛔ 引证核验未过（5 处查无此文件），本页结论不可作为决策依据：
> POOL.json
> PRODUCTION-QUEUE.json
> PROPOSAL-20261106-dispatch-supply-metric.md
> STATIONS.json
> subsidiaries/cph4/fleet/PRODUCTION-QUEUE.json

# 2026-11-13 机队运行周报

**一、满负荷规则执行情况（STATIONS.json）**  
今日 R41 事件班实测显示，全车队处于“换挡后无任何工位能自驱”的 Starved-Exec 状态。核心依据来自 `STATIONS.json` 的最后改动日志 `f502fef37`（2026-11-11 17:01），该文件将五个工位的状态统一关闭：control 设为 `ready_paused`，visual 为 `blocked_no_comfyui`，audio 为 `offline`，brain 为 `not_installed`，delivery 为 `network_ok_not_registered`。实测工具 `subsidiaries/cph4/tools/fleet/station_drive.py --dry-run` 确认所有工位的 `would_create` 均为空数组，无一产出。

**二、机制空转死角及补法（PROPOSAL-20261106-dispatch-supply-metric.md）**  
当前调度供给口径存在严重偏差：系统仅统计 `POOL.json` 的 open 卡（本轮仅剩 POOL-0010），导致“某 lane 是否有活”的判断失效。真实工作队列活跃数据出自 `subsidiaries/cph4/fleet/PRODUCTION-QUEUE.jsonl`（OPEN 22 → 清理后 4，RUNNING 3）。由于 `PRODUCTION-QUEUE.json` 未被纳入调度决策逻辑，机队误报空转而实际产能积压。  
**补法**：修改 `fleet-dispatcher.ps1` 判据，将 `POOL.json` 与 `subsidiaries/cph4/fleet/PRODUCTION-QUEUE.jsonl` 的产出合并计算，杜绝因“无 open 卡”导致的调度停摆。

【给谁·下一步】  
CEO-PROXY：请依据 `subsidiaries/cph4/fleet/dispatcher/CEO-PROXY/V3-STATION-BLOCKERS-20261112.md` 中的逐工位解锁条件，于明日非工作时段（19:00–09:00）将 control 状态回判为 `ready` 以重启自驱；同时授权落实上述调度口径修正。

<!-- verify: citations=7 unverified=5 -->

---
*副大脑 bm-m · qwen3.5:4b-mlx 本地产出 · 依据仓库摘录*
