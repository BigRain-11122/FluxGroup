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
| `tools/review.py` | **复盘/纠错**：世界健康卡 + 回归旗（只认正典阈值：D15 在长>6、T6 代价占比<10%、validate rc、3 小时未推进）；旗响即往 `subsidiaries/cph4/canon/LESSONS.jsonl` 落一行「待落点」，次晨 `canon_check` 逐条报出 | 每轮 |

**队列永不见底**：维护池里有推进、刷新人物页、刷新地球页、仓库体检、日报瘦身、每日一轮。

**每轮闭环**：审查（supervisor 体检 + validate）→ 执行（autoloop 跑一条 ROADMAP）→ 复盘（review 出卡、旗响落台账）。
**每次会话闭环**：读 `HANDOFF.md` → `python tools/review.py` 看趋势 → 领 1 件路线活（TASKS）→ 推进 1 件设计/创新件（BACKLOG B24/B26 这类）→ `deliver` → 教训落一行 LESSONS（有 `landed`）→ 提交。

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
2. `silicon-earth/docs/reports/SUPERVISOR-<日期>.md` —— 逐轮发现与处理
3. `silicon-earth/docs/ROADMAP.md` —— 哪些 done、哪些 blocked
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
