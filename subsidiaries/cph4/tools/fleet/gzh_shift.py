#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_shift.py — 公众号线的 7x24 班次执行器（一拍一件事）。

CEO 2026-12-01：「你自己全流程搞定，每篇成稿都要反复打磨…7x24 小时持续推进，
要有反思，复盘，迭代，打磨，群审等一系列的科学安排」。

一拍只做一件、做完就落账，三十分钟后下一拍。为什么不一口气跑完：
  · 大模型驻留会跟训练抢显存（2026-11-27 实锚），长跑会撞上训练窗；
  · 一拍一事出错只丢一件，不会把整晚的活一起丢掉；
  · 每拍落一行账，复盘器才统计得出"哪种活真出产物"。

优先级（照 runner 的动作表，不另立一套）：
  TRIAGE/GATED/READY（纯 CPU、几分钟）→ POLISH/EDIT/FIX（CPU）→ WRITE（重活）
  写作只在 heavy 时段、且当日未达上限时做；资源判据越线一律让位。

三条硬边界（写死，不靠记性）：
  1. 不发布：本器根本不 import gzh_publish；发布闸在 CEO 手上。
  2. 不等人：没有"等 CEO"的分支；做不了就记 NEEDS-HUMAN 并换下一篇。
  3. 不撒谎：账里只记真实 rc 与前后分数，跑失败就记失败，不写成 SKIP 了事。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_shift.py --tick       # 一拍（launchd 每 15 分钟调一次）
  python3 subsidiaries/cph4/tools/fleet/gzh_shift.py --ticks 4    # 连拍四拍（手工补进度）
  python3 subsidiaries/cph4/tools/fleet/gzh_shift.py --status     # 看今天跑了什么
  python3 subsidiaries/cph4/tools/fleet/gzh_shift.py --self-test
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE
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
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
STATE = os.path.join(GZH, "state")
SHIFT_LOG = os.path.join(STATE, "shift.jsonl")
LOCK = os.path.join(ROOT, ".codely-cli", "state", "gzh-shift.lock")
PAUSE = os.path.join(ROOT, ".codely-cli", "state", "GZH-PROD-PAUSED")
NO_PUBLISH = os.path.join(ROOT, ".codely-cli", "state", "GZH-NO-PUBLISH")

from gzh_core import gates, metrics, runner, state  # noqa: E402
import gzh_polish as P  # noqa: E402

TICK_BUDGET_S = 1500          # 一拍最多 25 分钟，留出与被别条线让路的余量
RETRO_EVERY = 4               # 每四拍复盘一次
LOCK_STALE_S = 1800


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def take_lock():
    """单例锁。拿不到返回 False（另一拍在跑，不是故障）。"""
    try:
        if os.path.exists(LOCK):
            age = time.time() - os.path.getmtime(LOCK)
            if age < LOCK_STALE_S:
                return False
            os.remove(LOCK)          # 超时的锁＝崩掉的那一拍留下的
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    except FileExistsError:
        return False
    except Exception:
        return False


def drop_lock():
    try:
        os.remove(LOCK)
    except OSError:
        pass


def rec(row):
    os.makedirs(STATE, exist_ok=True)
    row = dict(row, ts=_now())
    with open(SHIFT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def written_today():
    n = 0
    today = time.strftime("%Y-%m-%d")
    try:
        for ln in open(os.path.join(STATE, "factory.jsonl"), encoding="utf-8"):
            r = json.loads(ln)
            if (r.get("ts") or "")[:10] == today and r.get("sec"):
                n += 1
    except Exception:
        pass
    return n


def do_polish(d):
    r = P.polish(d, rounds=1, budget_s=420, log=lambda *_: None)
    f = r.get("final") or {}
    return {"action": "POLISH", "slug": os.path.basename(d),
            "rc": 0 if f.get("verdict") == "PASS" else 1,
            "score": f.get("score"), "seats": f.get("seats"),
            "quarantined": bool(r.get("quarantined"))}


def do_gate(d):
    r = gates.run(d, "admission", write=True)
    state.refresh(d, "班次过闸")
    return {"action": "GATE", "slug": os.path.basename(d),
            "rc": 0 if r["verdict"] == "PASS" else 1,
            "seats": sorted({b.get("seat") for b in r.get("blockers") or []})}


def do_ready(d):
    p = subprocess.run([sys.executable, os.path.join(TOOLS, "gzh.py"), "step", d],
                       capture_output=True, text=True, timeout=900)
    tail = (((p.stdout or "") + (p.stderr or "")).strip().splitlines() or [""])[-1]
    return {"action": "READY", "slug": os.path.basename(d),
            "rc": p.returncode, "note": tail[:120]}


def do_write():
    p = subprocess.run([sys.executable, os.path.join(TOOLS, "gzh_factory.py"),
                        "--limit", "1", "--budget-s", "600"],
                       capture_output=True, text=True, timeout=1500)
    tail = (((p.stdout or "") + (p.stderr or "")).strip().splitlines() or [""])[-1]
    return {"action": "WRITE", "rc": p.returncode, "note": tail[:120]}


def stuck_today(limit=2):
    """今天已经被打磨过 limit 次仍没起色的稿——本拍不再挑它。

    2026-12-01 实锚：不设这个轮转，同一篇「电泳」会被连挑两拍、每拍都是同一批红，
    班次看着在跑、产出为零（这就是"假转"）。宁可选下一篇，也不空转刷日志。
    """
    today = time.strftime("%Y-%m-%d")
    tried = Counter()
    try:
        for ln in open(SHIFT_LOG, encoding="utf-8"):
            r = json.loads(ln)
            if (r.get("ts") or "")[:10] != today:
                continue
            if r.get("action") in ("POLISH", "EDIT", "FIX") and r.get("rc") not in (0, None):
                tried[r.get("slug")] += 1
    except Exception:
        pass
    return {k for k, v in tried.items() if v >= limit}


def choose(plan):
    """从调度表里挑一件。CPU 活优先，写作最后（写作要抢显存）。

    只挑"能改善数值"的：NEEDS-HUMAN 类的 RESEARCH 不做（补素材要检索，不在本拍）。
    """
    skip = stuck_today()
    for want in ("TRIAGE", "GATED", "READY", "POLISH", "EDIT", "FIX", "WRITE"):
        for x in plan["do"]:
            if x["action"] != want:
                continue
            if x["action"] in ("POLISH", "EDIT", "FIX") and x["slug"] in skip:
                continue
            return x
    return None


def tick(log=print):
    if os.path.exists(PAUSE):
        log("暂停标记存在（%s），本拍不做" % os.path.basename(PAUSE))
        return {"ok": True, "why": "paused"}
    if not take_lock():
        log("另一拍在跑，跳过")
        return {"ok": True, "why": "locked"}
    try:
        t0 = time.time()
        rows = metrics.scan()
        plan = runner.plan_actions(rows, time.localtime().tm_hour,
                                   written_today=written_today())
        item = choose(plan)
        if not item:
            waiting = len(plan.get("wait") or [])
            rec({"action": "IDLE", "why": "没有可做的活（wait %d）" % waiting})
            log("本拍没有可做的活（wait %d）" % waiting)
            return {"ok": True, "why": "idle"}
        act, d = item["action"], item["dir"]
        log("[%s] %s → %s" % (time.strftime("%H:%M"), item["slug"][:30], act))
        if act in ("POLISH", "EDIT", "FIX"):
            out = do_polish(d)
        elif act in ("TRIAGE", "GATED"):
            out = do_gate(d)
        elif act == "READY":
            out = do_ready(d)
        elif act == "WRITE":
            out = do_write()
        else:
            out = {"action": act, "rc": 1, "note": "本拍不处理 %s" % act}
        out["dur_s"] = round(time.time() - t0, 1)
        rec(out)
        log("  → rc=%s %s" % (out.get("rc"), (out.get("note") or out.get("score") or "")))
        # 复盘节拍：每 RETRO_EVERY 拍跑一次，失败不影响本拍结论
        try:
            n = sum(1 for _ in open(SHIFT_LOG, encoding="utf-8"))
            if n % RETRO_EVERY == 0:
                subprocess.run([sys.executable, os.path.join(TOOLS, "gzh_retro.py")],
                               capture_output=True, timeout=300)
        except Exception:
            pass
        return {"ok": True, "did": out}
    finally:
        drop_lock()


def status(log=print):
    today = time.strftime("%Y-%m-%d")
    rows = []
    try:
        for ln in open(SHIFT_LOG, encoding="utf-8"):
            r = json.loads(ln)
            if (r.get("ts") or "")[:10] == today:
                rows.append(r)
    except Exception:
        pass
    log("今日 %d 拍｜成功 %d｜失败 %d"
        % (len(rows), sum(1 for r in rows if r.get("rc") == 0),
           sum(1 for r in rows if r.get("rc") not in (0, None))))
    for r in rows[-12:]:
        log("  %s %-7s %-28s rc=%s %s"
            % ((r.get("ts") or "")[11:16], r.get("action"), (r.get("slug") or "")[:28],
               r.get("rc"), (r.get("note") or "")[:40]))
    return 0


def self_test():
    """自检：暂停优先、单例锁、挑活顺序、不碰发布器。"""
    fails = []
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        global PAUSE, LOCK, SHIFT_LOG
        PAUSE, LOCK = os.path.join(td, "pause"), os.path.join(td, "lock")
        SHIFT_LOG = os.path.join(td, "shift.jsonl")
        open(PAUSE, "w").write("x")
        if tick(log=lambda *_: None).get("why") != "paused":
            fails.append("暂停标记没生效")
        os.remove(PAUSE)
        if not take_lock():
            fails.append("拿锁失败")
        if take_lock():
            fails.append("重入时又拿到了锁（单例失效）")
        drop_lock()
        plan = {"do": [{"action": "WRITE", "slug": "w", "dir": "/w"},
                       {"action": "POLISH", "slug": "p", "dir": "/p"}]}
        if choose(plan)["action"] != "POLISH":
            fails.append("挑活顺序错：写作应排在 CPU 活之后")
        if choose({"do": []}) is not None:
            fails.append("没有活时返回了动作")
    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    # 只核对"真会执行"的引用：import 语句与 os.path.join(..., 发布器脚本) 这类调用，
    # 文档里提到它是解释边界，不算违规（上一版按字符串搜把说明文也算成违规了）。
    import re as _re
    if _re.search(r"(?m)^\s*(?:import|from)\s+gzh_publish", src) or \
            _re.search(r'"gzh_publish\.py"', src):
        fails.append("本器不该碰发布器")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 5/5（暂停优先/单例锁/挑活顺序/空表不瞎派/不碰发布器）")
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description="公众号 7x24 班次")
    ap.add_argument("--tick", action="store_true")
    ap.add_argument("--ticks", type=int, default=0)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.status:
        return status()
    n = a.ticks or (1 if a.tick else 0)
    if not n:
        ap.print_help()
        return 2
    for _ in range(n):
        tick()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
