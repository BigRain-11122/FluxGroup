#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_job.py — 单个任务的执行壳（由 hub.py 以 pythonw 拉起，零控制台窗口）。

职责：跑一条命令 → 落回执 JSON（rc/耗时/日志尾）→ 退出。
不负责调度、不抢锁：并发与去重全在 hub.py。

用法：pythonw run_job.py --job <job_id>
"""
import argparse
import json
import os
import subprocess
import sys
import time

def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
STATE = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "selfmedia")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    a = ap.parse_args()

    qpath = os.path.join(STATE, "queue.jsonl")
    job = None
    for line in open(qpath, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        j = json.loads(line)
        if j["id"] == a.job:
            job = j
            break
    if job is None:
        return 2

    logdir = os.path.join(STATE, "logs")
    os.makedirs(logdir, exist_ok=True)
    logp = os.path.join(logdir, a.job + ".log")
    t0 = time.time()
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"

    rc = -1
    try:
        with open(logp, "w", encoding="utf-8", errors="replace") as lf:
            p = subprocess.run(
                job["cmd"], shell=True, cwd=job.get("cwd") or ROOT,
                stdout=lf, stderr=subprocess.STDOUT, env=env,
                timeout=job.get("timeout_s") or 5400,
            )
            rc = p.returncode
    except subprocess.TimeoutExpired:
        rc = -9
    except Exception as e:
        with open(logp, "a", encoding="utf-8", errors="replace") as lf:
            lf.write("\nRUNNER-EXCEPTION: %s\n" % e)
        rc = -1

    secs = round(time.time() - t0, 1)
    deliverable = job.get("deliverable")
    got = bool(deliverable) and os.path.exists(os.path.join(ROOT, deliverable))

    tail = ""
    try:
        lines = open(logp, encoding="utf-8", errors="replace").read().splitlines()
        tail = "\n".join(lines[-12:])
    except Exception:
        pass

    ok = (rc == 0) and (got or not deliverable)
    rec = {
        "id": a.job, "rc": rc, "seconds": secs, "ok": ok,
        "deliverable": deliverable, "deliverable_found": got,
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "log": os.path.relpath(logp, ROOT), "tail": tail,
    }
    rdir = os.path.join(STATE, "receipts")
    os.makedirs(rdir, exist_ok=True)
    with open(os.path.join(rdir, a.job + ".json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
