# 定时任务治理审计（2026-12-06，CEO 全面授权）

> 本次只动 Windows 计划任务；Cowork 的 7×24 巡查 `cfae3b22-4371-48d3-9447-37f2852b0906` 保留（每 120 分钟 autonomous）。
> 原则：有证据才停；可逆优先；第三方/系统任务不越权强改。

## 已执行处置

| 任务 | 处置 | 依据 | 结果 |
|---|---|---|---|
| `SiliconWorldOpen` | End + Delete | 一次性 Unity 启动任务，自 12-05 23:59 一直 Running，`LastTaskResult=2147946720`（运行中码），属于卡住的启动器；编辑器实际已独立存活（PID 32724） | 已删除；编辑器进程仍在，未受影响 |
| `Bigmoney-SmokeOnce-2224` | Delete | 2026-11-28 一次性 smoke，`LastTaskResult=1`，无下次运行 | 已删除 |
| `Bigmoney-SmokeOnce-bmc` | Delete | 2026-12-05 23:59 一次性 smoke，已完成 | 已删除 |
| `Bigmoney-SmokeOnce-r1913` | Delete | 2026-11-21 一次性 smoke，已完成 | 已删除 |
| `Bigmoney-SmokeOneShot3` | Delete | 2026-12-03 一次性 smoke，`LastTaskResult=1` | 已删除 |
| `Bmc-Supervisor` | Disable | 每 10 分钟跑，但三个生产席位（BmcIdleGuard/ProdFinalize/ProdIterate）已 Disabled，日志连续 AMBER「心跳 STALE 1500+ min、GPU 忙但无己方在飞」，持续假告警 | 已 Disabled |
| `ximalaya-message-push` | 尝试 Disable | 已知第三方 toast 弹窗源（历史判例），但 `schtasks /Change` 返回 `Access is denied` | **未成功**，仍 Ready；需管理员或用户侧处理 |
| `ximalaya-message-push-onstart` | 尝试 Disable | 同上，登录自启推送 | **未成功**，仍 Ready；需管理员或用户侧处理 |

## 保留（有在跑证据/不越权）

| 任务 | 状态 | 理由 |
|---|---|---|
| `Bmc-Orchestrator` | Ready | `LastTaskResult=0`，每分钟 tick，当前生产调度心脏 |
| `Bmc-ReviewFeedbackLoop` | Ready | `LastTaskResult=0`，评审反馈闭环在役 |
| `Bmc-DailyMaintenance` | Ready | 每日 03:30 系统维护 |
| `FluxGroup-ComfyGuard` | Ready | ComfyUI 8188 假死自愈，产线必需 |
| `SelfMedia-Hub-Tick` | Ready | `LastTaskResult=0`，自媒体线在役，非本轮目标 |
| `Cangku-Radar-Daily` | Ready | 仓库雷达日扫 |
| BigMoney 各生产任务（IterationLoop/CpuFill/ArbiterAudit/StrategyBench/LineArbiter 等） | Ready | 金融线在役，`LastTaskResult=0`，CPU 常开授权 |
| `Bigmoney-SatEngine-bm-b` | Ready | 虽名含 bm-b，但动作指向本机 bigmoney/saturation_engine.py tick，`LastTaskResult=0`；无证据证明错位，保留并观察 |
| 大量已 Disabled 旧任务（MV/JD-NZ/HQ/HQ-SilenceGuard 等） | Disabled | 保持原状，不反复启停 |
| 系统/厂商任务（Office/NVIDIA/OneDrive/AMD 等） | 原状 | 非本次授权范围，不改 |

## 复核命令

```powershell
Get-ScheduledTask -TaskName SiliconWorldOpen -ErrorAction SilentlyContinue   # 应 ABSENT
Get-ScheduledTask -TaskName Bmc-Supervisor | Select State                     # Disabled
Get-CimInstance Win32_Process -Filter "Name='Tuanjie.exe'"                     # 编辑器仍在
```

## 后续

- 两个喜马拉雅推送任务需要管理员权限才能禁用；若仍弹窗，建议用户侧卸载/禁用启动项，或提权后执行 `Disable-ScheduledTask -TaskName 'ximalaya-message-push*'`。
- 若后续重新启用 bm-c 四生产席位，需同步恢复 `Bmc-Supervisor`，否则其 AMBER 会重新出现。
- 本审计只改计划任务，未改任何仓内产物、未提交。

生成：2026-12-06 · CEO 授权「该停的停，该改的改」。
