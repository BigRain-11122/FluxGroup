# -*- coding: utf-8 -*-
"""loop_watchdog · 自动线的自愈守护（2026-12-04 复盘：循环死了/堆了都没人恢复）。

每 5 分钟由计划任务 SiliconEarth-LoopGuard 跑一次（隐藏窗口），检查四件并自愈：
  ① 计划任务 SiliconEarth-Weekend 是否在运行（不在→启动）
  ② weekend.cmd 循环实例是否恰好 1 个（0→启动；>1→杀多余只留最新）
  ③ weekend.log / review.log 是否新鲜（>20 分钟没动→重启循环）
  ④ .state/STOP 存在=CEO 主动停，不自愈，只记录
写 .state/loop-guard.json；rc=0 正常 / 1 做了自愈动作 / 2 无法自愈（STOP 或启动失败）。
"""
import datetime
import json
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(SE, ".state", "loop-guard.json")
TASK = "SiliconEarth-Weekend"
STALE_MIN = 20


def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")


def loop_pids():
    r = ps("Get-CimInstance Win32_Process -Filter \"Name='cmd.exe'\" | Where-Object { $_.CommandLine -like '*weekend.cmd*' } | ForEach-Object { $_.ProcessId }")
    return [int(x) for x in r.stdout.split() if x.strip().isdigit()]


def task_state():
    r = ps("(Get-ScheduledTask -TaskName '%s').State" % TASK)
    return r.stdout.strip()


def start_task():
    ps("Start-ScheduledTask -TaskName '%s'" % TASK)


def kill(pid):
    ps("Stop-Process -Id %d -Force -ErrorAction SilentlyContinue" % pid)


def fresh(path):
    return os.path.exists(path) and (time.time() - os.path.getmtime(path)) / 60.0 <= STALE_MIN


def main():
    acts = []
    stop = os.path.exists(os.path.join(SE, ".state", "STOP"))
    state = task_state()
    pids = loop_pids()
    if stop:
        acts.append("STOP 文件存在：CEO 主动停，不自愈")
    else:
        if not pids:
            start_task()
            time.sleep(8)
            pids = loop_pids()
            acts.append("循环 0 个实例 → 已启动（现 %d 个）" % len(pids))
        elif len(pids) > 1:
            for p in sorted(pids)[:-1]:
                kill(p)
            acts.append("循环 %d 个实例 → 杀多余留 1" % len(pids))
        elif state != "Running":
            start_task()
            acts.append("任务状态 %s → 已重启" % state)
        else:
            if not fresh(os.path.join(SE, ".state", "weekend.log")) and not fresh(os.path.join(SE, ".state", "review.log")):
                for p in pids:
                    kill(p)
                start_task()
                acts.append("日志 >%d 分钟不动 → 已重启循环" % STALE_MIN)
    rc = 2 if stop else (1 if acts else 0)
    if stop and not pids:
        rc = 2
    elif stop:
        rc = 2
    rec = {"ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "task_state": task_state(), "loops": len(loop_pids()), "actions": acts, "rc": rc}
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main())
