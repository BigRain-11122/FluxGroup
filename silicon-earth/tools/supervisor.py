# -*- coding: utf-8 -*-
"""
supervisor · 监督智能体（无人值守时保秩序）

职责：
  1 健康检查：契约/世界/目录/路线是否一致
  2 故障自愈：能修的当场修（派生重算、结算、总览刷新）
  3 队列补给：路线表快空了，就按维护池补几条可自动执行的活
  4 守边界：只碰本线路径；发现他线在写不干预，只记录
  5 留证据：每次写 REPORTS/SUPERVISOR-<日期>.md 与 .state/supervisor.json

运行：python tools/supervisor.py [--seed]
"""
import io
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PY = sys.executable
STATE = os.path.join(ROOT, ".state")
ROADMAP = os.path.join(ROOT, "ROADMAP.md")
LOG = os.path.join(ROOT, "REPORTS", "SUPERVISOR-%s.md" % time.strftime("%Y%m%d"))

POOL = [
    # D21 节律（2026-12-04）：世界一天 ≈ 现实一小时——回访看得见变化，又不会"离开一天世界过了一年"
    # 2026-12-04 复盘修正：世界心跳不再走"任务行"，否则工作区一有在制件（autoloop 的 dirty 闸）世界就停。
    # 心跳改由 supervisor 自己每轮直接打（见 world_tick）：推进只写 gitignore 的运行时数据，不碰任何代码。
    ("刷新人物页", "python modules/m-v3-interact/build_people.py", "python modules/m-v3-interact/check_people.py"),
    ("仓库规范体检", "python tools/repo_check.py", "python tools/repo_check.py"),
    ("日报归档瘦身", "python tools/prune_daily.py", "python tools/prune_daily.py"),
    ("每日一轮", "python tools/daily_cycle.py", "python tools/world_ops.py validate"),
]

TICK_MINUTES = 55   # 世界一天 ≈ 现实一小时（D21）：超过这个间隔没推进，就由心跳补一天


def sh(args):
    p = subprocess.run([PY] + args, cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, ((p.stdout or "") + (p.stderr or ""))


def rows():
    out = []
    if not os.path.exists(ROADMAP):
        return out
    for line in io.open(ROADMAP, encoding="utf-8"):
        s = line.strip()
        if s.startswith("| S") and s.count("|") >= 6:
            out.append(s)
    return out


def todo_count():
    return sum(1 for r in rows() if r.rstrip().endswith("| todo |"))


def world_tick():
    """世界心跳（2026-12-04 复盘）：超过 TICK_MINUTES 没推进就补一天。

    只写 gitignore 的运行时数据（time/events/state/…），不碰代码，所以**不看工作区是否干净**——
    此前心跳是一条"任务行"，被 autoloop 的 dirty 闸卡住：谁在改代码，世界就停（当天实锤停 1.5h）。
    .state/STOP 存在 = CEO 主动停，不推进（与 loop_watchdog 同一判据）。返回一行说明或 None（不需要推进）。
    """
    if os.path.exists(os.path.join(STATE, "STOP")):
        return "世界心跳：STOP 在位，不动"
    tp = os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json")
    if os.path.exists(tp) and (time.time() - os.path.getmtime(tp)) < TICK_MINUTES * 60:
        return None
    rc, out = sh(["tools/advance.py", "1"])
    if rc != 0:
        last = (out.strip().splitlines() or [""])[-1]
        return "世界心跳失败 rc=%d：%s" % (rc, last[:120])
    day = "?"
    try:
        day = json.load(io.open(tp, encoding="utf-8")).get("day", "?")
    except Exception:
        pass
    return "世界心跳：推进到第 %s 天" % day


def seed(n=3):
    existing = set()
    for r in rows():
        existing.add(r.split("|")[1].strip())
    added = 0
    for title, run, verify in POOL:
        if added >= n:
            break
        sid = "S" + time.strftime("%m%d%H%M") + str(added)
        if sid in existing:
            continue
        line = f"| {sid} | {title} | `{run}` | `{verify}` | todo |\n"
        with io.open(ROADMAP, "a", encoding="utf-8") as f:
            f.write(line)
        added += 1
    return added


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(STATE, exist_ok=True)
    findings, actions = [], []

    # 0 世界心跳（先于一切：世界不能因为有人在改代码就停）
    tick = world_tick()
    if tick:
        (actions if tick.startswith("世界心跳：") else findings).append(tick)

    # 1 契约与世界
    rc, out = sh(["tools/world_ops.py", "validate"])
    if rc != 0:
        findings.append("validate 红")
        for cmd in (["modules/m-w3-settle/settle.py"], ["modules/m-p1-resident/cli.py", "derive"]):
            sh(cmd)
        rc2, out2 = sh(["tools/world_ops.py", "validate"])
        if rc2 == 0:
            actions.append("自愈：重算派生后校验恢复")
        else:
            findings.append("自愈失败：" + out2.strip().splitlines()[-1])

    # 2 世界是否还在走
    tp = os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json")
    if os.path.exists(tp):
        idle_h = (time.time() - os.path.getmtime(tp)) / 3600.0
        if idle_h > 3:
            findings.append(f"世界已 {idle_h:.1f} 小时未推进")

    # 3 队列补给
    n = todo_count()
    if n < 2:
        added = seed(3)
        if added:
            actions.append(f"补队列 {added} 条")

    # 4 总览新鲜度
    rc3, _ = sh(["tools/status.py", "--check"])
    if rc3 != 0:
        sh(["tools/status.py"])
        actions.append("重生成 STATUS.md")

    # 4b 车道看板（信息同步：每轮刷一次，撞车立刻可见，不等有人问）
    lrc, lout = sh(["tools/lanes.py"])
    tail = (lout or "").strip().splitlines()
    clash = [x.strip() for x in tail if "✗ 撞车" in x]
    if clash:
        findings.append("车道撞车 %d 处：%s" % (len(clash), clash[0][:100]))
    if lrc == 2:
        findings.append("车道看板判红（rc=2）：先收口再派活")

    # 5 他线在写（只记录）
    p = subprocess.run(["git", "status", "--porcelain", "--", "silicon-earth/docs/design"],
                       cwd=os.path.dirname(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    other = [x for x in (p.stdout or "").splitlines() if x.strip()]
    if other:
        findings.append(f"他线 DESIGN/ 有 {len(other)} 处改动（不干预）")

    state = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "todo": todo_count(),
             "findings": findings, "actions": actions}
    json.dump(state, io.open(os.path.join(STATE, "supervisor.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with io.open(LOG, "a", encoding="utf-8") as f:
        f.write(f"\n## {state['at']} · 待办 {state['todo']}\n")
        for x in findings:
            f.write(f"- 发现：{x}\n")
        for x in actions:
            f.write(f"- 处理：{x}\n")
        if not findings and not actions:
            f.write("- 一切正常\n")

    print(f"监督：待办 {state['todo']} · 发现 {len(findings)} · 处理 {len(actions)}")
    for x in findings:
        print("  ! " + x)
    for x in actions:
        print("  + " + x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
