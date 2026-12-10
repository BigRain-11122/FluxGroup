#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""state_sync.py - 状态同步面：独立于主控脉的 commit/pull/push。

为什么（2026-11-09 根治）：
  主控脉每拍都要先同步 git（commit 状态 -> pull -> merge），任何一次冲突/脏树
  都会让整拍卡住 2 分钟，自动化等于被 git 绑住。同步不是调度的一部分。
  所以把 git 从脉里拆出来：
    - 脉：只跑阶段（PULSE_NO_PULL=1），永不碰 git；
    - 本件：每 60s 由 launchd 跑一次，失败只记日志 + 熔断，不影响调度。
  跨机可见性靠本件 push/pull；本机最坏晚 60s 看到远端状态，换来电永不被 git 卡死。

用法：python3 subsidiaries/cph4/tools/fleet/state_sync.py
退出码：0 同步成功/无变化；1 有失败（已熔断）；2 被熔断跳过。
"""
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
STATE = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "state")
HEALTH = os.path.join(STATE, "state-sync.json")
LOG = os.path.join(STATE, "state-sync.log")
BACKOFF_S = 900
MAX_FAILS = 3


def log(msg):
    line = "%s %s" % (time.strftime("%Y-%m-%dT%H:%M:%S"), msg)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def sh(args, timeout=90):
    try:
        r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def health():
    try:
        return json.load(open(HEALTH, encoding="utf-8"))
    except Exception:
        return {"fails": []}


def save(h):
    try:
        os.makedirs(STATE, exist_ok=True)
        json.dump(h, open(HEALTH, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception:
        pass


def _push_with_rebase(fails, now, label):
    """工位模式专用：先 rebase 到 origin 再推，禁止 -X ours（那会静默丢远端行）。"""
    rc, out = sh(["git", "fetch", "--quiet", "origin", "main"])
    if rc != 0:
        log("fetch-fail %s" % out[-160:])
        fails.append(now)
        return 1, out
    rc, out = sh(["git", "rebase", "--autostash", "origin/main"], timeout=120)
    if rc != 0:
        sh(["git", "rebase", "--abort"])
        log("rebase-fail %s %s" % (label, out[-160:]))
        fails.append(now)
        return 1, out
    rc, out = sh(["git", "push", "origin", "main"])
    if rc != 0:
        log("push-retry %s %s" % (label, out[-120:]))
        rc, out = sh(["git", "rebase", "--autostash", "origin/main"], timeout=120)
        if rc == 0:
            rc, out = sh(["git", "push", "origin", "main"])
    if rc != 0:
        log("push-fail %s %s" % (label, out[-160:]))
        fails.append(now)
        return 1, out
    return 0, out


def _sync_station(station, h, now, fails):
    """工位分片模式（SYNC-DESIGN-v2）：只提交自己那片，不整轮罢工。"""
    import socket
    sub = "subsidiaries/cph4/fleet/rt/%s" % station
    if not os.path.isdir(os.path.join(ROOT, sub)):
        log("station-missing %s" % sub)
        return 1
    rc, out = sh(["git", "add", "-A", sub])
    if rc != 0:
        log("add-fail %s %s" % (station, out[-160:]))
        fails.append(now)
        save({"fails": fails, "err": out[-200:]})
        return 1
    rc, out = sh(["git", "status", "--porcelain", "--", sub])
    if out.strip():
        node = socket.gethostname().split(".")[0]
        rc, out = sh(["git", "commit", "-m", "state(%s): sync [via %s]" % (station, node),
                      "--", sub])
        if rc != 0 and "nothing to commit" not in out:
            log("commit-fail %s %s" % (station, out[-160:]))
    rc, out = _push_with_rebase(fails, now, station)
    if rc != 0:
        if len(fails) >= MAX_FAILS:
            h["until"] = now + BACKOFF_S
            log("quarantine %ds after %d fails" % (BACKOFF_S, len(fails)))
        save({"fails": fails, "err": out[-200:], "until": h.get("until")})
        return 1
    save({"fails": [], "ok_ts": now, "station": station})
    return 0


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--station", default=None,
                    help="只同步该工位分片（delivery/visual/audio/brain/control）；"
                         "省略=旧的全量模式")
    a = ap.parse_args(argv)

    h = health()
    now = time.time()
    if now < float(h.get("until") or 0):
        return 2
    fails = [x for x in (h.get("fails") or []) if now - x < 1800]

    if a.station:
        return _sync_station(a.station, h, now, fails)

    # 1) 只提交生成态；subsidiaries/cph4/tools/ 等手写代码脏了不硬来
    rc, out = sh(["git", "status", "--porcelain"])
    if rc != 0:
        fails.append(now); h["fails"] = fails; h["err"] = out[-200:]; save(h)
        log("status-fail %s" % out[-120:])
        return 1
    dirty = [l[3:] for l in out.splitlines() if l.strip()]
    hand = [p for p in dirty if p.startswith(("subsidiaries/cph4/tools/", "subsidiaries/cph4/docs/"))]
    if hand:
        # 手写代码/正典 dirty：交给人或会话处理，不自动提交
        log("skip: hand-edit %s" % hand[0])
        return 0

    if dirty:
        # 2026-11-21 实锚：`add -A subsidiaries/cph4/fleet` 把 167 个 32MB 的 LoRA 权重扫进历史，
        # 远端 pre-receive 直接拒推（整目录 5.1G）。无人值守提交只许提交**状态面**，
        # 权重/向量缓存永远不进 git——用 pathspec 排除，不靠 .gitignore 一层保险。
        rc, out = sh(["git", "add", "-A", "subsidiaries/cph4/fleet",
                      ":(exclude)subsidiaries/cph4/fleet/social/train/RUNS",
                      ":(exclude)subsidiaries/cph4/fleet/social/train/RUNS/**",
                      ":(exclude)*.safetensors",
                      ":(exclude)*.npz"])
        rc, out = sh(["git", "commit", "-m", "state: sync [via state_sync]"])
        if rc != 0 and "nothing to commit" not in out:
            log("commit-fail %s" % out[-160:])

    # 2) 拉远端（快进优先，分叉用本地优先合并）
    rc, out = sh(["git", "fetch", "--quiet", "origin", "main"])
    if rc != 0:
        fails.append(now); h["fails"] = fails; h["err"] = out[-200:]; save(h)
        log("fetch-fail %s" % out[-160:])
        return 1
    rc, out = sh(["git", "pull", "--ff-only", "--autostash", "origin", "main"])
    if rc != 0:
        rc2, out2 = sh(["git", "merge", "--no-edit", "-X", "ours", "origin/main"])
        if rc2 != 0:
            sh(["git", "merge", "--abort"])
            fails.append(now)
            h["fails"] = fails
            h["err"] = (out + out2)[-200:]
            if len(fails) >= MAX_FAILS:
                h["until"] = now + BACKOFF_S
                log("quarantine %ds after %d fails" % (BACKOFF_S, len(fails)))
            save(h)
            log("merge-fail %s" % (out2 or out)[-160:])
            return 1

    # 3) 推（远端可能被别的机器刚推过：fetch+merge 重试两次）
    rc, out = sh(["git", "push", "origin", "main"])
    for attempt in (1, 2):
        if rc == 0:
            break
        log("push-retry %d %s" % (attempt, out[-120:]))
        sh(["git", "fetch", "--quiet", "origin", "main"])
        sh(["git", "merge", "--no-edit", "-X", "ours", "origin/main"])
        rc, out = sh(["git", "push", "origin", "main"])
    if rc != 0:
        log("push-fail %s" % out[-160:])
        fails.append(now); h["fails"] = fails; h["err"] = out[-200:]; save(h)
        return 1

    save({"fails": [], "ok_ts": now})
    return 0


if __name__ == "__main__":
    sys.exit(main())
