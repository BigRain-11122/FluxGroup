#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""master_solver.py - the master's "fix it" leg (dispatch / supervise / coordinate / solve).

Supervision without action is just a nicer log. This leg takes the problems the supervisor
already sees and applies a bounded whitelist of fixes; anything outside the whitelist is
escalated with owner + the decision needed, never worked around.

Whitelist (each action is reversible, evidence-backed, and capped):
  A1 node repo behind / line BLOCKED on git divergence -> queue a sync card to that node
     (the only channel that exists: no SSH/WinRM to the production boxes, CEO 2026-10-23)
  A2 FAILED card with a retryable error -> requeue once per card, max 2 attempts
  A3 lane STARVED for >3 rounds -> arm that line's recurring work (real rows only)
  A4 ollama/pulse/caffeinate down -> already auto-repaired inline by master_pulse.checks()

Everything else (blocked on a human decision, a machine that is off, a physical item) is
escalated in SOLVER.md as "谁 / 缺什么 / 怎么解".

Usage: python3 subsidiaries/cph4/tools/fleet/master_solver.py [--dry]
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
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
FLEET = os.path.join(ROOT, "subsidiaries", "cph4", "fleet")
QUEUE = os.path.join(FLEET, "PRODUCTION-QUEUE.jsonl")
BACKLOG = os.path.join(FLEET, "PRODUCTION-BACKLOG.jsonl")
STATE = os.path.join(FLEET, "dispatcher", "MASTER-STATE.json")
OUT = os.path.join(FLEET, "dispatcher", "SOLVER.md")
# 阈值统一来自 CARD-POLICY-v1.json：重试上限 = max_attempts - 1
import card_policy as _cp
MAX_RETRY = max(1, _cp.max_attempts() - 1)


def load(p, default):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return default


def jl(p):
    out = []
    if os.path.exists(p):
        for ln in open(p, encoding="utf-8"):
            ln = ln.strip()
            if ln:
                try:
                    out.append(json.loads(ln))
                except Exception:
                    pass
    return out


def append_card(p, card):
    """积压只有一个写入口（2026-11-02）：交给 fleet_lane 加锁按 id 合并。

    旧写法自己 open(...,'a') 追加，并发时同一 id 会被写两遍，读方按 id 覆盖时
    先写进来的状态就没了（与队列整表覆盖是同一类丢更新）。"""
    import fleet_lane as _fl
    return _fl.merge_jsonl(p, [card])


def sync_card(node, why, dry):
    day = datetime.now().strftime("%Y%m%d")
    jid = "Q-SYNC-%s-%s" % (node.upper().replace("-", ""), day)
    have = {r.get("id") for r in jl(BACKLOG) + jl(QUEUE)}
    if jid in have:
        return None
    card = {"id": jid, "title": "%s 工作树收口（fetch+ff-only，禁 rebase）" % node,
            # 2026-11-04：原卡是 `git pull --rebase --autostash`，实测在多机同推的共享工作树上
            # 反复留下冲突标记（主控仓被卡在 98 步 rebase、队列静默少 21 行）。收口只做 fetch+
            # 快进，收不动的交给主控脉按 merge 口径处理，绝不在执行机改写历史。
            "cmd": "git fetch --prune origin && git merge --ff-only origin/main", "cwd": "",
            "requires": [], "needs": "cpu", "nodes": [node], "prio": "P2", "day_ok": True,
            "why": why, "created_by": "master_solver:A1",
            "created_at": datetime.now().isoformat(timespec="seconds")}
    if not dry:
        append_card(BACKLOG, card)
    return jid


def main() -> int:
    dry = "--dry" in sys.argv
    st = load(STATE, {})
    lanes = st.get("lanes") or {}
    rows = jl(QUEUE)
    fixes, escalate = [], []

    # A1 - a line blocked because a node's tree is stale/diverged
    for ln in (st.get("lines") or {}).values():
        pass  # verdict detail lives in PULSE/NEED-SUPPLY; node-level check below is enough
    for n, v in lanes.items():
        if not v.get("online"):
            continue
        reason = (v.get("idle_reason") or "")
        if "SELF-DISPATCH" in reason and (v.get("idle_rounds") or 0) > 3:
            # A3: starving with no declared work -> only a real recurring row may feed it
            fixes.append("%s 连续 %d 轮无活：只允许做真活，已交 line_agents 续卡（本机无该线输入则报 NO-DATA）"
                         % (n, v.get("idle_rounds") or 0))

    # A1b - bm-b/bm-c style divergence: the queue is the only remote channel we have
    for n in ("bm-b", "bm-c", "bm-a"):
        if n in lanes and lanes[n].get("online") and lanes[n].get("tree_dirty"):
            jid = sync_card(n, "工作树脏/分叉：远端无法执行，只能由本机 lane 跑一次 rebase", dry)
            if jid:
                fixes.append("已开同步卡 %s -> %s" % (jid, n))

    # A2 - retry failed cards, capped
    changed_rows = []
    for r in rows:
        if r.get("state") != "FAILED":
            continue
        tries = int(r.get("retries") or 0)
        if tries >= MAX_RETRY:
            escalate.append("%s 已失败 %d 次：%s —— 需改卡或人工定性（不放行第 3 次）"
                            % (r.get("id"), tries, (r.get("failure") or "")[:60]))
            continue
        if not dry:
            r["state"] = "OPEN"
            r["retries"] = tries + 1
            r["owner"] = None
            r["requeued_at"] = datetime.now().isoformat(timespec="seconds")
            changed_rows.append(r)
        fixes.append("重派 %s（第 %d 次）" % (r.get("id"), tries + 1))
    if changed_rows:
        # 单写入口（2026-11-02）：只合并改过的行；旧的 save_jl 已删，直接调用会在
        # 这里 NameError（实测让 solver 阶段每轮都红）。
        import fleet_lane as _fl
        _fl.merge_jsonl(QUEUE, changed_rows)

    q = st.get("queue") or {}
    lines = ["# 主控解题 %s" % datetime.now().strftime("%Y-%m-%d %H:%M"), "",
             "- 队列 open=%s running=%s failed=%s · 在线 %d 台"
             % (q.get("open"), q.get("running"), q.get("failed"),
                sum(1 for v in lanes.values() if v.get("online"))),
             "", "## 本轮已处理"]
    lines += ["- " + f for f in fixes] or ["- 无自动动作（没有可自解的堵点）"]
    lines += ["", "## 需人/需资源（主控不越权）"]
    lines += ["- " + e for e in escalate] or ["- 无"]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("[solver] fixes=%d escalate=%d%s" % (len(fixes), len(escalate), " (dry)" if dry else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
