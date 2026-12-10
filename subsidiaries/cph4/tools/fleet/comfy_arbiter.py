#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""comfy_arbiter.py — 单卡 ComfyUI 8188 的统一提交排队 + 空闲补位总控。

为什么要有（2026-12-06 实测根因）：
  bm-c 只有一张 3070/一个 ComfyUI 8188。多个产线（MV 的 h3_i2v_album、硅基美术的
  Qwen 批、PulID/探针、以及各一次性脚本）各自直接 POST /prompt，谁都不排队。
  后果实测两宗：① H3 批跑完后队列空转 28 分钟没人补位；② 硅基美术 Qwen 提交后
  被 H3 runner 再次提交挤到队尾，一直 PENDING。
  根因不是插队（各 runner 注释都写"FIFO 共服不动他窗队列项"），而是**缺一个统一的
  提交仲裁层**：谁都能往同一个 FIFO 塞，且没有人在空闲时补位。

这一层做什么（不重复造轮子）：
  · 不新造 GPU 锁——gpu_lease.py 是 POSIX flock 且语义是"抢不到就让路"，不适用于
    Windows 的 ComfyUI 提交排队；comfy_guard.py 已在做服务保活 + 单批次补位，本件
    补的是"多批次统一 backlog + 空闲补下一个"。
  · 让路：读 machine-state.flag，非 resumed 一律不动（CEO 打游戏/暂停时静默）。
  · 显存闸：ComfyUI /system_stats 的 vram_free 低于 floor 时不提交新任务。
  · 防双提交：backlog 条目带 owner+dedup_key，同一 key 只允许一个 queued/running。
  · 一次只补一个：ComfyUI running+pending>0 时不动，空了才提交队首。

用法：
  # 登记一个任务（wf 为一个 JSON 文件路径，内容就是 ComfyUI /prompt 的 prompt 对象）
  python comfy_arbiter.py --enqueue --owner silicon-art --key v4-qwen-repair \
      --wf <path/to/wf.json> --prefix V4Q-REPAIR --priority 50 --outdir <dir>
  # 仲裁一跳（供 15s 计划任务/循环调用；单次执行完即退出）
  python comfy_arbiter.py --tick
  # 查看状态
  python comfy_arbiter.py --status
  # 自检
  python comfy_arbiter.py --self-test

退出码：0 正常；2 让路/闸未过（非错误）；3 参数/数据错误；4 自检失败。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import uuid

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
STATE = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "state")
BACKLOG = os.path.join(STATE, "comfy-backlog.jsonl")
STATUS = os.path.join(STATE, "comfy-arbiter.json")
EVENTS = os.path.join(STATE, "comfy-arbiter-events.jsonl")
PAUSE = os.path.join(ROOT, ".codely-cli", "machine-state.flag")
COMFY = "http://127.0.0.1:8188"
VRAM_FLOOR_MB = int(os.environ.get("FLUX_ARBITER_VRAM_FLOOR", "3000"))
# 在飞任务超过这个时长没进 history，视为卡住，标 stale 并把队首补上（不杀在飞的，只记录）
STALE_S = int(os.environ.get("FLUX_ARBITER_STALE_S", "1800"))


# ---------------------------------------------------------------- 基础 I/O

def _atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    return out


def _write_jsonl(path, rows):
    _atomic_write(path, "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + ("\n" if rows else ""))


def _event(kind, **kw):
    row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind}
    row.update(kw)
    try:
        os.makedirs(os.path.dirname(EVENTS), exist_ok=True)
        with open(EVENTS, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _http_json(path, payload=None, timeout=20):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(COMFY + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _paused():
    if not os.path.exists(PAUSE):
        return False, "no-pause-flag"
    try:
        s = open(PAUSE, encoding="utf-8", errors="replace").read().strip().lower()
    except Exception:
        return True, "pause-flag-unreadable"
    if s.startswith("resumed"):
        return False, "resumed"
    return True, "pause-flag=" + s[:40]


# ---------------------------------------------------------------- ComfyUI 探测

def comfy_state():
    """返回 (ok, running, pending, vram_free_mb)。"""
    try:
        q = _http_json("/queue", timeout=15)
        run = len(q.get("queue_running", []))
        pend = len(q.get("queue_pending", []))
    except Exception:
        return False, -1, -1, -1
    vram = -1
    try:
        st = _http_json("/system_stats", timeout=15)
        dev = (st.get("devices") or [{}])[0]
        vram = round(float(dev.get("vram_free") or 0) / 1048576)
    except Exception:
        pass
    return True, run, pend, vram


# ---------------------------------------------------------------- backlog 操作

def enqueue(owner, key, wf_path, prefix, outdir, priority=50, meta=None):
    if not os.path.isfile(wf_path):
        print("ERR wf not found: %s" % wf_path, file=sys.stderr)
        return 3
    try:
        wf = json.load(open(wf_path, encoding="utf-8-sig"))
    except Exception as e:
        print("ERR wf unreadable: %s" % e, file=sys.stderr)
        return 3
    rows = _read_jsonl(BACKLOG)
    for r in rows:
        if r.get("key") == key and r.get("status") in ("queued", "running"):
            print("DEDUP skip existing %s status=%s" % (key, r["status"]))
            return 0
    row = {
        "id": uuid.uuid4().hex[:12], "key": key, "owner": owner,
        "priority": int(priority), "status": "queued",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "wf": wf, "prefix": prefix, "outdir": outdir,
        "meta": meta or {},
    }
    rows.append(row)
    _write_jsonl(BACKLOG, rows)
    _event("enqueue", key=key, owner=owner, priority=priority)
    print("ENQUEUED %s id=%s key=%s priority=%d" % (prefix, row["id"], key, priority))
    return 0


def _pull_images(pid, row, timeout=120):
    """从 history 拉产物到 outdir；history 被 ComfyGuard 清掉时扫 output 目录兜底。"""
    outdir = row.get("outdir") or ""
    prefix = row.get("prefix") or ""
    saved = []
    try:
        h = _http_json("/history/" + pid, timeout=20)
        item = h.get(pid) or {}
        for node in (item.get("outputs") or {}).values():
            for im in node.get("images", []):
                q = urllib.parse.urlencode({"filename": im["filename"],
                                            "subfolder": im.get("subfolder", ""),
                                            "type": im.get("type", "output")})
                data = urllib.request.urlopen(COMFY + "/view?" + q, timeout=timeout).read()
                if outdir:
                    os.makedirs(outdir, exist_ok=True)
                dest = os.path.join(outdir, im["filename"])
                with open(dest, "wb") as f:
                    f.write(data)
                saved.append({"path": dest, "bytes": len(data)})
        st = item.get("status") or {}
        if st.get("status_str") == "error" and not saved:
            return [], "error: " + json.dumps(st.get("messages", []))[:400]
    except Exception as e:
        return [], "history err: " + str(e)[:160]
    return saved, None


def _scan_output_fallback(row):
    outdir = row.get("outdir") or ""
    prefix = row.get("prefix") or ""
    comfy_out = r"D:\ComfyUI\ComfyUI\output"
    if not prefix or not os.path.isdir(comfy_out):
        return []
    hits = []
    for n in os.listdir(comfy_out):
        if n.startswith(prefix) and n.lower().endswith((".png", ".mp4", ".jpg")):
            src = os.path.join(comfy_out, n)
            try:
                if os.stat(src).st_size < 10000:
                    continue
            except Exception:
                continue
            if outdir:
                os.makedirs(outdir, exist_ok=True)
                dst = os.path.join(outdir, n)
                if not os.path.exists(dst):
                    import shutil
                    shutil.copyfile(src, dst)
                hits.append({"path": dst, "bytes": os.stat(dst).st_size})
            else:
                hits.append({"path": src, "bytes": os.stat(src).st_size})
    return hits


def tick(apply=True):
    """仲裁一跳。apply=False 为 dry-run（只读，不提交）。"""
    paused, why = _paused()
    if paused:
        _event("stand-down", why=why)
        print("STAND-DOWN %s" % why)
        return 2
    ok, run, pend, vram = comfy_state()
    if not ok:
        _event("comfy-unreachable")
        print("COMFY-UNREACHABLE")
        return 2
    rows = _read_jsonl(BACKLOG)

    # 1) 先推进已 running 的任务：完成则拉产物落盘 + 标 done
    for r in rows:
        if r.get("status") != "running" or not r.get("pid"):
            continue
        saved, err = _pull_images(r["pid"], r)
        if saved:
            r["status"] = "done"
            r["saved"] = saved
            r["done_ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            _event("done", key=r.get("key"), files=len(saved))
        elif err and "error" in err:
            r["status"] = "failed"
            r["error"] = err
            _event("failed", key=r.get("key"), error=err[:200])
        else:
            # 还没出图；扫 output 兜底（history 被清的情况）
            saved = _scan_output_fallback(r)
            if saved:
                r["status"] = "done"
                r["saved"] = saved
                r["done_ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                _event("done-recovered", key=r.get("key"), files=len(saved))
            elif time.time() - float(r.get("run_ts_epoch") or time.time()) > STALE_S:
                r["status"] = "stale"
                _event("stale", key=r.get("key"))
    _write_jsonl(BACKLOG, rows) if apply else None

    # 2) ComfyUI 忙 -> 本跳不动（在飞的产线拥有 GPU）
    if run > 0 or pend > 0:
        _write_status(rows, comfy={"run": run, "pend": pend, "vram_free_mb": vram}, action="busy")
        print("BUSY run=%d pend=%d vram=%dMB" % (run, pend, vram))
        return 0

    # 3) 队列空 -> 从 backlog 取最高优先级 queued 任务补位
    cands = [r for r in rows if r.get("status") == "queued"]
    if not cands:
        _write_status(rows, comfy={"run": run, "pend": pend, "vram_free_mb": vram}, action="idle-empty")
        print("IDLE backlog empty")
        return 0
    if vram >= 0 and vram < VRAM_FLOOR_MB:
        _event("vram-gate", vram=vram, floor=VRAM_FLOOR_MB)
        print("VRAM-GATE %dMB < %dMB" % (vram, VRAM_FLOOR_MB))
        return 2
    cands.sort(key=lambda r: (-int(r.get("priority", 0)), r.get("ts", "")))
    top = cands[0]
    if not apply:
        print("DRY would submit key=%s prefix=%s" % (top.get("key"), top.get("prefix")))
        return 0
    try:
        resp = _http_json("/prompt", {"prompt": top["wf"], "client_id": "arbiter-" + top["id"]}, timeout=60)
    except Exception as e:
        _event("submit-fail", key=top.get("key"), error=str(e)[:200])
        print("SUBMIT-FAIL %s" % str(e)[:160], file=sys.stderr)
        return 2
    if resp.get("node_errors"):
        top["status"] = "failed"
        top["error"] = "node_errors: " + json.dumps(resp["node_errors"], ensure_ascii=False)[:600]
        _write_jsonl(BACKLOG, rows)
        _event("node-errors", key=top.get("key"))
        return 3
    pid = resp.get("prompt_id")
    top["status"] = "running"
    top["pid"] = pid
    top["run_ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    top["run_ts_epoch"] = time.time()
    _write_jsonl(BACKLOG, rows)
    _event("submit", key=top.get("key"), owner=top.get("owner"), pid=pid)
    _write_status(rows, comfy={"run": 1, "pend": 0, "vram_free_mb": vram}, action="submitted")
    print("SUBMITTED key=%s prefix=%s pid=%s" % (top.get("key"), top.get("prefix"), pid))
    return 0


def _write_status(rows, comfy, action):
    counts = {}
    for r in rows:
        counts[r.get("status", "?")] = counts.get(r.get("status", "?"), 0) + 1
    snap = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "action": action,
        "comfy": comfy,
        "counts": counts,
        "queue": [{"key": r.get("key"), "owner": r.get("owner"), "priority": r.get("priority"),
                   "status": r.get("status"), "prefix": r.get("prefix")} for r in rows],
    }
    _atomic_write(STATUS, json.dumps(snap, ensure_ascii=False, indent=1))


def self_test():
    # 用临时目录隔离，不碰线上 backlog
    global BACKLOG, STATUS, EVENTS, PAUSE
    td = tempfile.mkdtemp(prefix="comfy-arbiter-selftest-")
    BACKLOG = os.path.join(td, "backlog.jsonl")
    STATUS = os.path.join(td, "status.json")
    EVENTS = os.path.join(td, "events.jsonl")
    PAUSE = os.path.join(td, "no-pause-flag")
    fails = []
    # 1) enqueue 两条不同 key
    wf = os.path.join(td, "wf.json")
    with open(wf, "w", encoding="utf-8") as f:
        json.dump({"1": {"class_type": "EmptyLatentImage", "inputs": {"width": 64, "height": 64}}}, f)
    if enqueue("t", "k1", wf, "P1", td, priority=10) != 0:
        fails.append("enqueue k1")
    if enqueue("t", "k2", wf, "P2", td, priority=90) != 0:
        fails.append("enqueue k2")
    rows = _read_jsonl(BACKLOG)
    if len(rows) != 2:
        fails.append("2 rows expected")
    # 2) dedup：同 key 再入一次应跳过
    enqueue("t", "k1", wf, "P1", td, priority=10)
    if len(_read_jsonl(BACKLOG)) != 2:
        fails.append("dedup failed")
    # 3) 优先级排序：k2 应排前
    cands = [r for r in _read_jsonl(BACKLOG) if r.get("status") == "queued"]
    cands.sort(key=lambda r: (-int(r.get("priority", 0)), r.get("ts", "")))
    if cands[0]["key"] != "k2":
        fails.append("priority order failed")
    # 4) 让路：pause 旗标置位时 tick 应 STAND-DOWN(2)
    PAUSE = os.path.join(td, "pause")
    with open(PAUSE, "w", encoding="utf-8") as f:
        f.write("paused test")
    rc = tick(apply=False)
    # ComfyUI 在线且忙/空都会先让路，rc=2 即让路生效
    if rc != 2:
        fails.append("pause gate failed rc=%d" % rc)
    if fails:
        print("SELFTEST FAIL: " + "; ".join(fails), file=sys.stderr)
        return 4
    print("SELFTEST PASS (dedup / priority / pause-gate / isolation)")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--enqueue", action="store_true")
    ap.add_argument("--tick", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="tick 只读不提交")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--owner", default="")
    ap.add_argument("--key", default="")
    ap.add_argument("--wf", default="")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--outdir", default="")
    ap.add_argument("--priority", type=int, default=50)
    a = ap.parse_args()

    if a.self_test:
        return self_test()
    if a.enqueue:
        if not (a.owner and a.key and a.wf and a.prefix and a.outdir):
            print("ERR enqueue needs --owner --key --wf --prefix --outdir", file=sys.stderr)
            return 3
        return enqueue(a.owner, a.key, a.wf, a.prefix, a.outdir, a.priority)
    if a.status:
        if os.path.exists(STATUS):
            print(open(STATUS, encoding="utf-8").read())
        else:
            print("NO STATUS (never ticked)")
        rows = _read_jsonl(BACKLOG)
        for r in rows:
            print("%-12s %-12s p=%-3s %-8s %s" % (r.get("key"), r.get("owner"),
                  r.get("priority"), r.get("status"), r.get("prefix")))
        return 0
    if a.tick or a.dry_run:
        return tick(apply=not a.dry_run)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
