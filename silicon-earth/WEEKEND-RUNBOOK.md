# 周末无人值守运行手册

> 已布置，可直接睡。回来先看本页。

---

## 一 现在在跑什么

| 件 | 是什么 | 频率 |
|---|---|---|
| **计划任务** `SiliconEarth-Weekend` | 启动 `weekend.cmd`（隐藏窗口） | 每 10 分钟 |
| `tools/supervisor.py` | 监督智能体：体检、自愈、补队列、记录他线活动 | 每轮 |
| `tools/autoloop.py --once` | 从 `ROADMAP.md` 取一条 todo，跑 run → verify → 提交 | 每轮 |
| `tools/supervisor.py` 维护池 | 队列快空时自动补 3 条可执行的活 | 需要时 |

**队列永不见底**：维护池里有推进、刷新人物页、刷新地球页、仓库体检、日报瘦身、每日一轮。

---

## 二 停止与恢复

```powershell
# 立即停（下一轮看到 STOP 就退出）
New-Item -ItemType File D:\FluxGroup\silicon-earth\.state\STOP

# 恢复
Remove-Item D:\FluxGroup\silicon-earth\.state\STOP
```

计划任务本身：

```powershell
schtasks /end /tn "SiliconEarth-Weekend"
schtasks /change /tn "SiliconEarth-Weekend" /disable
schtasks /change /tn "SiliconEarth-Weekend" /enable
```

---

## 三 回来先看这四处

1. `silicon-earth/.state/supervisor.json` —— 最近一次体检结论
2. `silicon-earth/REPORTS/SUPERVISOR-<日期>.md` —— 逐轮发现与处理
3. `silicon-earth/ROADMAP.md` —— 哪些 done、哪些 blocked
4. `git log --oneline -20` —— 它替你提交了什么

```powershell
cd D:\FluxGroup\silicon-earth
python tools/status.py        # 一页总览
python tools/ready.py         # 10 项体检
```

---

## 四 它会自己做什么（不会做什么）

**会**：推进世界、重算派生、刷新总览与两个页面、跑校验、补队列、提交、记录。
**不会**：改契约、改别人的模块、动 `DESIGN/`、push 到远端、安装任何东西、启动 GUI。

**已知边界（诚实）**：

- 计划任务是 **Interactive only**：只在你的登录会话里跑。**注销/关机就停**。原因是 S4U 注册需要管理员权限（`Register-ScheduledTask` 返回 Access denied）。
- 如果机器睡眠，任务会在唤醒后继续；不会补跑错过的轮次。
- 它只用确定性脚本，不会写新代码；遇到需要改逻辑的活会标 `blocked` 等人。

---

## 五 并行方

`DESIGN/` 有另一个会话在推进入口页（`.autopilot.lock` 等）。两条线通过路径隔离共存：
本线只写 `tools/ modules/ CONTRACTS/ ROADMAP.md`，`supervisor` 只记录它的改动，不干预。
