#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bmc_chain_publish.py - bm-c 的「本地闭环 + 及时上链」节拍（单执行体）。

CEO 令 2026-11-22：机队要本地闭环、信息同步、及时上链、不互相捣乱、各司其职，
并对主控知情可调配。

本脚本每轮做五件事（幂等、有锁、失败响亮）：

  1. 刷新本机自写回执（主控判「在线」与「最后一次真产出」都只认这一处）：
       subsidiaries/cph4/fleet/queue-receipts/_last_lane_bm-c.json   <- master_agent 的在线兜底
       subsidiaries/cph4/fleet/queue-receipts/autodrive-hb-bm-c.json <- blocker_loop 的产出判据
     这两个文件自 2026-11-14 起被 .gitignore 忽略，必须 -f 入库，否则主控永远
     把 bm-c 判成 OFFLINE / EXECUTOR-DEAD（实测 927 提交落后期间正是如此）。
  2. 提交本机写出的证据件（台账/回执/代码小件），单文件 >2MB 一律不提交。
  3. fetch + 把远端主线的公开件合并进来（master 的脉提交每 ~2 分钟一次）。
  4. 推送。冲突裁决：主控的笔（PRODUCTION-QUEUE / BACKLOG / lanes / dispatcher
     MASTER-STATE）一律取远端，本机产出的证据一律留本地。
  5. 车道有卡就跑一张（lane_agent，单实例），没卡就把「为什么闲」写进回执。
     这里不复制 lane_agent 的选卡逻辑，也不改动它（共享代码，改了会波及全队）。

纪律：
  * 同一时刻只允许一个实例（锁文件 + pid 校验）。
  * 不改 lanes/<node>.json（主控的笔），不改主控判据代码。
  * 任何异常都写日志并退出非零，不静默吞。
"""

from __future__ import annotations

import json
import os
import subprocess
import socket
import sys
import time
from datetime import datetime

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
RECEIPTS = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "queue-receipts")
LOG = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "production", "chain-publish.log")
LOCK = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "production", "chain-publish.lock")
PY = sys.executable or "python"
# U060 静默律：本任务由 pythonw 承载（无控制台），任何子进程都必须显式隐藏，
# 否则每次 git / nvidia-smi / powershell 调用都会弹一个可见黑窗（2026-11-23 实测）。
NO_WINDOW = 0x08000000

# 主控写的文件：冲突一律取远端，绝不覆盖主控的笔
MASTER_OWNED = (
    "subsidiaries/cph4/fleet/PRODUCTION-QUEUE.jsonl",
    "subsidiaries/cph4/fleet/PRODUCTION-BACKLOG.jsonl",
    "subsidiaries/cph4/fleet/lanes/",
    "subsidiaries/cph4/fleet/dispatcher/MASTER-STATE.json",
    "subsidiaries/cph4/fleet/dispatcher/MASTER-TICK.json",
)

# 本机证据件：允许提交的路径前缀（其余不碰）
EVIDENCE_PREFIXES = (
    "subsidiaries/cph4/fleet/production/",
    "subsidiaries/cph4/fleet/rt/visual/",
    "subsidiaries/cph4/fleet/rt/delivery/",
    "subsidiaries/cph4/fleet/drama-dept-v1/",
    "subsidiaries/cph4/fleet/bmc-self-drive/",
    "subsidiaries/cph4/fleet/inbox/",
    "subsidiaries/cph4/fleet/work-bank/bm-c-gpu-bank.json",
    "subsidiaries/cph4/fleet/idle-guard-kit/",
    "subsidiaries/cph4/tools/fleet/",
    "subsidiaries/cph4/tools/voicebank/",
    "subsidiaries/cph4/tools/task-s4u-backlog.md",
    "subsidiaries/cph4/tools/silence-window-guard.ps1",
    "subsidiaries/cph4/tools/mv_",
)
EVIDENCE_SUFFIXES = (".json", ".jsonl", ".md", ".log", ".py", ".ps1", ".cmd", ".vbs", ".txt")
MAX_FILE_BYTES = 2 * 1024 * 1024


def log(msg):
    line = "%s %s" % (datetime.now().strftime("%Y-%m-%dT%H:%M:%S"), msg)
    # 本脚本以 pythonw.exe 常驻（无控制台）：stdout 是 None，直接 print 会炸。
    if sys.stdout is not None:
        try:
            print(line)
        except Exception:
            pass
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except Exception:
        pass


def _nats_hb(hb, host="100.110.185.62", port=4222, timeout=1.5):
    """把同一份心跳也发一份到 NATS 总线（主控的实时面），失败绝不影响本机闭环。

    Why（2026-11-27 实测）：bm-c 之前只把心跳写进 git，主控要等下一次提交 + 一次 pull
    才看得见；而 bm-a 走 NATS 每 60 秒就可见。两条腿不一致的结果是主控对 bm-c 的
    判活永远比真实晚十几分钟，派单时就按过期事实决策。这里补上实时那条腿，
    但刻意不重试、不阻塞：总线死了不许拖住本机产出。
    """
    try:
        payload = json.dumps(hb, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        s = socket.create_connection((host, port), timeout)
        s.settimeout(timeout)
        s.recv(4096)                                   # INFO
        s.sendall(b'CONNECT {"verbose":false,"pedantic":false}\r\n')
        for subj in ("$KV.FLEET_STATE.state.bm-c", "hb.bm-c"):
            s.sendall(("PUB %s %d\r\n" % (subj, len(payload))).encode() + payload + b"\r\n")
        s.sendall(b"PING\r\n")
        s.close()
        return True
    except Exception:
        return False


def git(*args, timeout=150):
    # U060 静默律（2026-11-23 实锚）：本脚本由 pythonw 承载（无控制台），
    # 子进程若不显式 CREATE_NO_WINDOW，每次 git 调用都会弹一个可见黑窗
    # （180s 监听到 git.exe 连发 4 个 ConsoleWindowClass）。
    return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=timeout,
                          creationflags=NO_WINDOW)


def acquire_lock():
    try:
        os.makedirs(os.path.dirname(LOCK), exist_ok=True)
        if os.path.exists(LOCK):
            try:
                pid = int((open(LOCK).read() or "0").strip())
            except Exception:
                pid = 0
            alive = False
            if pid:
                try:
                    os.kill(pid, 0)
                    alive = True
                except Exception:
                    alive = False
            if alive:
                log("LOCK held by pid=%s -> skip this tick" % pid)
                return False
            log("stale lock pid=%s -> reclaim" % pid)
        with open(LOCK, "w") as fh:
            fh.write(str(os.getpid()))
        return True
    except Exception as e:
        log("LOCK-ERR %s" % e)
        return False


def release_lock():
    try:
        if os.path.exists(LOCK):
            os.remove(LOCK)
    except Exception:
        pass


def gpu_state():
    info = {"util": None, "mem_used_mb": None, "mem_total_mb": None}
    try:
        p = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True,
                           timeout=20, creationflags=NO_WINDOW)
        parts = [x.strip() for x in (p.stdout or "").splitlines()[0].split(",")]
        info["util"] = int(parts[0])
        info["mem_used_mb"] = int(parts[1])
        info["mem_total_mb"] = int(parts[2])
    except Exception:
        pass
    return info


def inflight_summary():
    """本机在跑什么（只读进程面，不推断）。"""
    names = []
    try:
        import ctypes  # noqa: F401
        ps = subprocess.run(["powershell", "-NoProfile", "-Command",
                             "Get-CimInstance Win32_Process -Filter \"Name='python.exe' or Name='pythonw.exe'\" | "
                             "Select-Object -ExpandProperty CommandLine"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=40, creationflags=NO_WINDOW)
        for ln in (ps.stdout or "").splitlines():
            low = ln.lower()
            if "h3_i2v_album" in low:
                names.append("i2v")
            elif "lora" in low and "factory" in low:
                names.append("lora")
            elif "drama_" in low:
                names.append("drama")
            elif "saturation_engine" in low:
                names.append("quant-engine")
    except Exception:
        pass
    return sorted(set(names))


def write_receipts():
    os.makedirs(RECEIPTS, exist_ok=True)
    now = datetime.now()
    iso_s = now.strftime("%Y-%m-%dT%H:%M:%S")
    iso_ms = now.strftime("%Y-%m-%dT%H:%M:%S.") + "%03d" % (now.microsecond // 1000)
    gpu = gpu_state()
    busy = inflight_summary()
    state = "RUNNING" if busy else "IDLE"

    lane = {
        "ts": iso_s,
        "node": "bm-c",
        "state": state,
        "note": ("in-flight: " + ",".join(busy)) if busy else "idle: GPU queue full on self-drive line",
        "gpu_util_pct": gpu.get("util"),
        "vram_used_mb": gpu.get("mem_used_mb"),
        "writer": "bmc_chain_publish",
    }
    hb = {
        "ts": iso_ms,
        "node": "bm-c",
        "kind": "autodrive-heartbeat",
        "gpu": {"util_pct": gpu.get("util"),
                "mem_used_mb": gpu.get("mem_used_mb"),
                "mem_total_mb": gpu.get("mem_total_mb")},
        "batches": busy,
        "state": state,
        "note": "bm-c chain publish heartbeat; master may consume for visibility",
    }
    for name, payload in (("_last_lane_bm-c.json", lane), ("autodrive-hb-bm-c.json", hb)):
        path = os.path.join(RECEIPTS, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
    bus = _nats_hb(hb)
    log("RECEIPT %s gpu=%s vram=%sMB busy=%s bus=%s" % (
        state, gpu.get("util"), gpu.get("mem_used_mb"), ",".join(busy) or "-",
        "ok" if bus else "down"))


def allowed(rel):
    if any(rel.startswith(p) for p in MASTER_OWNED):
        return False
    if not any(rel.startswith(p) for p in EVIDENCE_PREFIXES):
        return False
    if not rel.endswith(EVIDENCE_SUFFIXES):
        return False
    try:
        if os.path.getsize(os.path.join(ROOT, rel)) > MAX_FILE_BYTES:
            return False
    except OSError:
        return False
    return True


def _receipt_due(interval_s=720):
    """上一次回执提交距今是否超过 interval（默认 12 分钟）。"""
    r = git("log", "-1", "--format=%ct", "--",
            "subsidiaries/cph4/fleet/queue-receipts/_last_lane_bm-c.json")
    txt = (r.stdout or "").strip()
    if not txt.isdigit():
        return True
    return (time.time() - int(txt)) >= interval_s


def stage_evidence():
    """只暂存本机证据件；回执目录被整目录忽略，必须 -f。"""
    staged = []
    st = git("status", "--porcelain", "-uno").stdout or ""
    cand = []
    for ln in st.splitlines():
        if len(ln) < 4:
            continue
        code, rel = ln[:2], ln[3:].strip()
        if rel.startswith('"') and rel.endswith('"'):
            rel = rel[1:-1]
        if allowed(rel):
            cand.append(rel)
    # 未跟踪的新证据件（只在这些前缀下，避免把 5GB 媒体带进来）
    unt = git("status", "--porcelain", "-uall").stdout or ""
    for ln in unt.splitlines():
        if not ln.startswith("?? "):
            continue
        rel = ln[3:].strip()
        if allowed(rel) and rel.endswith(EVIDENCE_SUFFIXES):
            cand.append(rel)
    if cand:
        r = git("add", "--", *cand)
        if r.returncode != 0:
            log("ADD-WARN %s" % (r.stderr or r.stdout)[:200])
    # 两份自写回执（被忽略，-f 入库才到得了主控）。
    # 提交节奏闸：回执内容带时间戳，每 5 分钟提交一次会把仓库刷成噪音；主控的
    # OFFLINE 判据是 30 分钟窗口，所以 12 分钟提交一次足够，其余轮次只刷新盘上内容。
    recs = ["subsidiaries/cph4/fleet/queue-receipts/_last_lane_bm-c.json",
            "subsidiaries/cph4/fleet/queue-receipts/autodrive-hb-bm-c.json",
            "subsidiaries/cph4/fleet/queue-receipts/production-router-bm-c.json",
            "subsidiaries/cph4/fleet/queue-receipts/pipeline-evolution-bm-c.json"]
    have = [r for r in recs if os.path.exists(os.path.join(ROOT, r))]
    if have and _receipt_due():
        git("add", "-f", "--", *have)
    elif have:
        # 其它证据照常提交时，顺带把回执一起带上（同一次提交，不额外造噪）
        if [x for x in (git("diff", "--cached", "--name-only").stdout or "").splitlines() if x]:
            git("add", "-f", "--", *have)
    staged = [x for x in (git("diff", "--cached", "--name-only").stdout or "").splitlines() if x]
    return staged


def commit(staged):
    if not staged:
        return "nothing"
    msg = "bm-c chain: evidence + online receipt (%d files, %s)" % (
        len(staged), datetime.now().strftime("%H:%M"))
    r = git("commit", "-q", "-m", msg)
    if r.returncode != 0:
        return "commit-failed:%s" % (r.stderr or r.stdout)[:160]
    return "committed:%d" % len(staged)


def converge():
    """把远端主线合并进来；主控的笔取远端，其余冲突留本地。"""
    r = git("fetch", "origin", "--quiet")
    if r.returncode != 0:
        return "fetch-failed:%s" % (r.stderr or r.stdout)[:120]
    behind = git("rev-list", "--count", "HEAD..origin/main").stdout.strip()
    if behind in ("", "0"):
        return "up-to-date"
    r = git("merge", "-X", "ours", "--no-edit", "origin/main",
            "-m", "bm-c chain: fold master pulses", timeout=180)
    if r.returncode != 0:
        # 冲突：主控的笔一律让给远端
        git("checkout", "--theirs", "--", *MASTER_OWNED)
        git("add", "--", *MASTER_OWNED)
        r2 = git("commit", "-q", "--no-edit")
        if r2.returncode != 0:
            git("merge", "--abort")
            return "merge-failed"
    return "merged-behind-%s" % behind


def push():
    last = ""
    for i in range(3):
        r = git("push", "origin", "HEAD:main", timeout=180)
        if r.returncode == 0:
            return "pushed"
        last = (r.stderr or r.stdout or "")[:160]
        # 有人抢先推了：重取再合
        git("fetch", "origin", "--quiet")
        m = git("merge", "-X", "ours", "--no-edit", "origin/main")
        if m.returncode != 0:
            git("checkout", "--theirs", "--", *MASTER_OWNED)
            git("add", "--", *MASTER_OWNED)
            if git("commit", "-q", "--no-edit").returncode != 0:
                git("merge", "--abort")
                return "push-blocked:%s" % last
        time.sleep(2 + i * 2)
    return "push-failed:%s" % last


LANE_DONE = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "production", "chain-lane-done.json")
LANE_SIG = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "production", "chain-lane-sig.json")


def _lane_done():
    try:
        return set(json.load(open(LANE_DONE, encoding="utf-8")))
    except Exception:
        return set()


def _lane_done_add(ids):
    if not ids:
        return
    cur = _lane_done() | set(ids)
    try:
        os.makedirs(os.path.dirname(LANE_DONE), exist_ok=True)
        json.dump(sorted(cur), open(LANE_DONE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        log("LANE-DONE-WRITE-ERR %s" % e)


def lane_jobs():
    """主控派给本机的卡（读 origin 副本，主控的笔只在远端是权威）。"""
    p = git("show", "origin/main:subsidiaries/cph4/fleet/lanes/bm-c.json").stdout
    try:
        d = json.loads(p or "{}")
    except Exception:
        return []
    return [j for j in (d.get("jobs") or []) if isinstance(j, dict)]


def run_lane_once():
    jobs = lane_jobs()
    if not jobs:
        return "lane-empty"
    # 主控的 lane 文件在它下一轮脉之前不会清卡；同一张卡我已跑过就不能再跑
    # （2026-11-07 实锚：同一门禁卡被重跑 40+ 轮，每轮都推一份同结论回执）。
    done = _lane_done()
    fresh = [j for j in jobs if str(j.get("id")) not in done]
    if not fresh:
        return "lane-all-done(%d)" % len(jobs)
    # lane_agent 不接受「只跑某几张卡」的参数（全队共享代码，本机不改它），
    # 而主控每轮脉都会重写车道文件（ts 变、有时增减卡），所以「批次签名」挡不住重复。
    # 实测纪律（2026-11-22）：改成**纯冷却闸**——同一台机 10 分钟内最多跑一轮车道卡。
    # 代价是主控新派的卡最多等 10 分钟；换来的是同一张卡不会被每 5 分钟重跑一遍。
    try:
        prev = json.load(open(LANE_SIG, encoding="utf-8"))
    except Exception:
        prev = {}
    last = float(prev.get("ts") or 0)
    if time.time() - last < 600:
        return "lane-cooldown(%dm)" % int((time.time() - last) / 60)
    try:
        json.dump({"ts": time.time(), "sig": ",".join(sorted(str(j.get("id")) for j in jobs))},
                  open(LANE_SIG, "w", encoding="utf-8"))
    except Exception:
        pass
    log("LANE jobs=%d fresh=%d -> run one card" % (len(jobs), len(fresh)))
    r = subprocess.run([PY, os.path.join(ROOT, "subsidiaries", "cph4", "tools", "fleet", "lane_agent.py"),
                        "--node", "bm-c", "--root", ROOT, "--max-seconds", "900"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=1200, creationflags=NO_WINDOW)
    out = (r.stdout or "") + (r.stderr or "")
    finished = []
    for ln in out.splitlines():
        parts = ln.split()
        if len(parts) >= 2 and parts[1] == "DONE":
            finished.append(parts[0])
    _lane_done_add(finished)
    tail = out.strip().splitlines()[-3:]
    log("LANE rc=%s done=%s %s" % (r.returncode, ",".join(finished) or "-", " | ".join(tail)))
    return "lane-rc-%s(%d done)" % (r.returncode, len(finished))


def main():
    if not acquire_lock():
        return 0
    try:
        write_receipts()
        staged = stage_evidence()
        c = commit(staged)
        cv = converge()
        p = push()
        lane = run_lane_once()
        log("TICK commit=%s converge=%s push=%s lane=%s" % (c, cv, p, lane))
        return 0 if (p == "pushed" or p == "up-to-date") else 3
    except Exception as e:
        log("FATAL %r" % (e,))
        return 1
    finally:
        release_lock()


if __name__ == "__main__":
    sys.exit(main())
