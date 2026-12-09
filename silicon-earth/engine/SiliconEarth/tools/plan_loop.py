# -*- coding: utf-8 -*-
"""plan_loop · 10 分钟一轮的计划执行器（CEO 2026-12-05 令：每 10 分钟一轮，按计划队列执行）

一轮只做三件事：
  1 从 PLAN-QUEUE.json 里挑**到期**的任务（按 every_min + 上次跑的时间），最多 2 条；
  2 跑 run → 跑 verify（verify 红则记 FAIL，不提交、不假装成功）；
  3 绿了就只提交该任务声明的 writes（pathspec 限定，绝不卷别人在制件），并把证据写进 .state/plan-loop.json。

硬规矩：
  - 世界推进不在这里（D21 节律：世界一天≈一小时，心跳归 supervisor/world_tick），plan_loop 只做"外围生产与体检"。
  - 需要本地模型的条目（needs=ollama）在 11434 不通时直接跳过，不算失败。
  - verify 红 = 该条 blocked，写清 rc 与末行输出；同一轮最多 2 条，避免一轮干太久拖过 10 分钟。
  - 不改任何模块代码、不改契约；本轮只跑现成命令。

用法：
  python tools/plan_loop.py --once        # 跑一轮（循环用）
  python tools/plan_loop.py --status      # 看每条任务的上次结果与到期时间
"""
import argparse
import datetime
import json
import os
import socket
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
REPO = os.path.abspath(os.path.join(ROOT, ".."))
QUEUE = os.path.join(ROOT, "PLAN-QUEUE.json")
STATE_DIR = os.path.join(ROOT, ".state")
STATE = os.path.join(STATE_DIR, "plan-loop.json")
LOG = os.path.join(STATE_DIR, "plan-loop.log")
MAX_PER_ROUND = 2


def now():
    return datetime.datetime.now()


def load_state():
    try:
        with open(STATE, encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return {"version": "1.0", "tasks": {}}


def save_state(st):
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, STATE)


def logline(text):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write("[%s] %s\n" % (now().strftime("%Y-%m-%d %H:%M:%S"), text))


def sh(cmd, cwd=ROOT, timeout=600):
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return p.returncode, ((p.stdout or "") + (p.stderr or ""))


def ollama_up():
    try:
        s = socket.create_connection(("127.0.0.1", 11434), timeout=1.5)
        s.close()
        return True
    except OSError:
        return False


def due(task, rec, cur):
    every = int(task.get("every_min") or 10)
    last = (rec or {}).get("last_run")
    if not last:
        return True, "从未跑过"
    try:
        last_dt = datetime.datetime.strptime(last, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return True, "时间戳坏"
    gap = (cur - last_dt).total_seconds() / 60.0
    return gap >= every, "距上次 %.0f 分钟（门槛 %d）" % (gap, every)


def commit(writes, tid):
    if not writes:
        return "（无产出需提交）"
    paths = ["silicon-earth/" + w.rstrip("/") for w in writes]
    rc, out = sh("git add -- " + " ".join('"%s"' % p for p in paths), cwd=REPO)
    if rc != 0:
        return "add rc=%d" % rc
    rc2, out2 = sh('git commit -q -m "loop(plan): %s（10 分钟轮）" -- ' % tid
                   + " ".join('"%s"' % p for p in paths), cwd=REPO)
    if rc2 == 0:
        return "已提交"
    tail = (out2 or "").strip().splitlines()[-1][:90] if (out2 or "").strip() else ""
    return "无需提交（" + tail + "）"


def one_round():
    if not os.path.exists(QUEUE):
        print("✗ 缺 PLAN-QUEUE.json")
        return 1
    with open(QUEUE, encoding="utf-8-sig") as f:
        queue = json.load(f)
    st = load_state()
    cur = now()
    if os.path.exists(os.path.join(STATE_DIR, "STOP")):
        print("· STOP 在位，本轮不动")
        return 0

    cand = []
    for t in queue.get("tasks") or []:
        rec = (st.get("tasks") or {}).get(t.get("id"))
        ok, why = due(t, rec, cur)
        if ok:
            cand.append((t, why))
    # 排序：先到期的、再按声明顺序；需要模型的排后（避免占住一轮）
    cand.sort(key=lambda x: 1 if (x[0].get("needs") == "ollama" and not ollama_up()) else 0)

    done = 0
    for t, why in cand:
        if done >= MAX_PER_ROUND:
            break
        tid = t["id"]
        rec = dict((st.get("tasks") or {}).get(tid) or {})
        rec.update({"last_run": cur.strftime("%Y-%m-%d %H:%M:%S"), "why": why})
        if t.get("needs") == "ollama" and not ollama_up():
            rec.update({"last_result": "skip", "detail": "ollama 未启动（11434 不通）"})
            st.setdefault("tasks", {})[tid] = rec
            print("· %s 跳过：本地模型未启动" % tid)
            logline("%s SKIP ollama-down" % tid)
            continue
        rc, out = sh(t["run"])
        tail = (out.strip().splitlines() or [""])[-1][:120]
        ok_rc = t.get("ok_rc") or [0]
        if rc not in ok_rc:
            rec.update({"last_result": "run-red", "rc": rc, "detail": tail})
            st.setdefault("tasks", {})[tid] = rec
            print("✗ %s run rc=%d · %s" % (tid, rc, tail))
            logline("%s RUN-RED rc=%d %s" % (tid, rc, tail))
            done += 1
            continue
        if t.get("verify"):
            vrc, vout = sh(t["verify"])
            vtail = (vout.strip().splitlines() or [""])[-1][:100]
        else:
            vrc, vtail = 0, "（无 verify）"
        if vrc != 0:
            rec.update({"last_result": "verify-red", "rc": vrc, "detail": vtail})
            st.setdefault("tasks", {})[tid] = rec
            print("✗ %s verify rc=%d · %s" % (tid, vrc, vtail))
            logline("%s VERIFY-RED rc=%d %s" % (tid, vrc, vtail))
            done += 1
            continue
        cm = commit(t.get("writes") or [], tid)
        rec.update({"last_result": "ok", "detail": tail, "commit": cm})
        st.setdefault("tasks", {})[tid] = rec
        print("✓ %s · %s · %s" % (tid, tail[:60], cm))
        logline("%s OK %s | %s" % (tid, tail, cm))
        done += 1
    st["last_round"] = cur.strftime("%Y-%m-%d %H:%M:%S")
    save_state(st)
    if not done:
        print("· 本轮没有到期的活（下一条到期见 --status）")
        logline("ROUND idle")
    return 0


def status():
    if not os.path.exists(QUEUE):
        print("✗ 缺 PLAN-QUEUE.json")
        return 1
    with open(QUEUE, encoding="utf-8-sig") as f:
        queue = json.load(f)
    st = load_state()
    cur = now()
    print("计划队列 · 上轮 %s" % (st.get("last_round") or "从未"))
    for t in queue.get("tasks") or []:
        rec = (st.get("tasks") or {}).get(t.get("id")) or {}
        ok, why = due(t, rec, cur)
        print("  %-16s %-2s %s  every=%smin  上次=%s  %s"
              % (t["id"], t.get("lane"), "到期" if ok else "等",
                 t.get("every_min"), rec.get("last_run") or "-", rec.get("last_result") or "-"))
        print("      %s · %s" % (t.get("what", ""), rec.get("detail") or why))
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description="10 分钟一轮的计划执行器")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args(argv)
    if args.status:
        return status()
    return one_round()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
