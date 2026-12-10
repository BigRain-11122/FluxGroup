# -*- coding: utf-8 -*-
"""loop_watchdog.py — 自诊断 + 自修复（每 2 分钟由计划任务调用）。

它回答三个问题，不许甩给人：
  1) 现在该动吗？（队列里有可推进的活）
  2) 是否在动？（心跳、GPU/CPU 实测、ComfyUI 队列深度）
  3) 没在动 -> 我该怎么修？（规则化动作 + 记账）

规则（命中即执行，动作与前后指标一起写进 selfheal.jsonl）：
  R1 心跳过期（>180s）且有活      -> 杀掉僵死 worker，重起 sweep
  R2 GPU 空转（<15%）且有待烧活   -> 无 worker 则起；有 worker 无 ComfyUI 活则重启 worker
  R3 ComfyUI 队列空 + 有待办        -> 主动 poke 一次 sweep（补队列）
  R4 BLOCKED 行（无 block_reason 的瞬态失败）-> 原阶段纯重试，每行最多 2 次；带 block_reason 的等导演裁决
  R5 队列空且无可推进               -> refill；refill 也空 -> 记 PRODUCER-VIOLATION
  R6 显存塌到 <4GB 且有待烧活       -> 记 MODEL-EVICT（诊断用，不重启，避免打断在飞任务）
"""
import io, json, os, subprocess, sys, time
import ctypes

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
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
HEART = os.path.join(JAY, "loop-heartbeat.json")
QUEUE = os.path.join(JAY, "shotqueue.jsonl")
LEDGER = os.path.join(JAY, "selfheal.jsonl")
PY = sys.executable
COMFY = "http://127.0.0.1:8188"
_MV = None  # mv_loop module handle for the shared loop lock


def now():
    return time.strftime("%F %T")


def rec(rule, action, detail, before, after):
    row = {"ts": now(), "rule": rule, "action": action, "detail": detail,
           "before": before, "after": after}
    with io.open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps(row, ensure_ascii=False))


def load_q():
    if not os.path.exists(QUEUE):
        return []
    return [json.loads(x) for x in io.open(QUEUE, encoding="utf-8") if x.strip()]


def save_q(rows):
    io.open(QUEUE, "w", encoding="utf-8").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def metrics():
    m = {"gpu": None, "vram": None, "comfy_q": None, "cpu": None, "hb_age": None}
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=20)
        u, v = [int(x.strip()) for x in r.stdout.strip().split(",")[:2]]
        m["gpu"], m["vram"] = u, v
    except Exception:
        pass
    try:
        import urllib.request
        q = json.load(urllib.request.urlopen(COMFY + "/queue", timeout=8))
        m["comfy_q"] = len(q.get("queue_running", [])) + len(q.get("queue_pending", []))
    except Exception:
        m["comfy_q"] = -1
    try:
        i = ctypes.c_ulonglong(); k = ctypes.c_ulonglong(); u2 = ctypes.c_ulonglong()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u2))
        a = (i.value, k.value, u2.value); time.sleep(1.5)
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u2))
        b = (i.value, k.value, u2.value)
        di, dk, du = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        tot = dk + du
        m["cpu"] = round(100 * (tot - di) / tot) if tot else None
    except Exception:
        pass
    if os.path.exists(HEART):
        try:
            hb = json.load(io.open(HEART, encoding="utf-8"))
            m["hb_age"] = round(time.time() - hb.get("ts", 0))
        except Exception:
            pass
    return m


def workers(pattern="mv_sweep|mv_loop.py.+daemon"):
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
                        "Where-Object { $_.CommandLine -match '%s' }).ProcessId" % pattern],
                       capture_output=True, text=True)
    ids = [x.strip() for x in (r.stdout or "").splitlines() if x.strip().isdigit()]
    return ids


def kill(pid):
    subprocess.run(["powershell", "-NoProfile", "-Command", "Stop-Process -Id %s -Force" % pid],
                   capture_output=True)


def start_sweep():
    subprocess.Popen([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_sweep.py"), "auto"],
                     cwd=ROOT, creationflags=0x00000008,
                     stdout=io.open(r"K:\Fluxgroup\.codely-cli\mv-sweep.out.log", "a", encoding="utf-8"),
                     stderr=subprocess.STDOUT)


def loop_lock():
    """Shared loop lock (non-blocking): False = the engine is inside a tick, so this round yields."""
    global _MV
    if _MV is None:
        sys.path.insert(0, os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia"))
        import importlib.util as il
        spec = il.spec_from_file_location("mvloop", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_loop.py"))
        _MV = il.module_from_spec(spec); spec.loader.exec_module(_MV)
    return _MV.acquire_loop_lock()


def loop_unlock():
    if _MV is not None:
        _MV.release_loop_lock()


def start_daemon():
    """Resident continuous engine (tick + 8s polling); it takes the loop lock per tick, so duplicates yield."""
    subprocess.Popen([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_loop.py"), "daemon", "16"],
                     cwd=ROOT, creationflags=0x00000008,
                     stdout=io.open(r"K:\Fluxgroup\.codely-cli\mv-loop-daemon.out.log", "a", encoding="utf-8"),
                     stderr=io.open(r"K:\Fluxgroup\.codely-cli\mv-loop-daemon.err.log", "a", encoding="utf-8"))

def r4_auto_unblock(m0):
    """Transient failures only. Rows carrying a block_reason wait for a director ruling and are never auto-unblocked.

    A plain retry keeps the stage the row was blocked at (the prompt is never rewritten) and is capped at two per row.
    The queue write needs the loop lock; busy means the engine is inside a tick, so this round yields.
    """
    rows = load_q()
    todo = [r for r in rows if r["state"] == "BLOCKED" and not r.get("block_reason") and (r.get("unblocks") or 0) < 2]
    if not todo or not loop_lock():
        return
    try:
        rows = load_q()
        for r in rows:
            if r["state"] == "BLOCKED" and not r.get("block_reason") and (r.get("unblocks") or 0) < 2:
                r["unblocks"] = (r.get("unblocks") or 0) + 1
                r["state"] = r.get("block_state") if r.get("block_state") not in (None, "BLOCKED") else "NEW"
                r["tries"] = 0
                rec("R4", "unblock", "plain retry %d/2 for %s at %s (no prompt rewrite)" % (r["unblocks"], r["id"], r["state"]), m0, m0)
        save_q(rows)
    finally:
        loop_unlock()


def actionable(rows):
    return [r for r in rows if r["state"] not in ("DONE",)]


def main():
    rows = load_q()
    act = actionable(rows)
    m0 = metrics()
    w = workers()

    # R0 没有 worker 但有活 -> 立刻拉活（GPU 再忙也没人收片，必须补人）
    if not w and act:
        start_daemon()
        time.sleep(6)
        rec("R0", "start-daemon", "no worker with %d actionable -> started daemon" % len(act), m0, metrics())
        return

    # R5 队列空 / 无活 -> 补货
    if not act:
        sys.path.insert(0, os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia"))
        import importlib.util as il
        if loop_lock():
            try:
                added = _MV.refill()
            finally:
                loop_unlock()
        else:
            added = -1
        m1 = metrics()
        rec("R5", "refill", "queue empty -> refill +%d (-1 = loop lock busy, retry next round)" % added, m0, m1)
        if added == 0:
            rec("R5b", "escalate", "PRODUCER-VIOLATION: 无新镜头设计可补", m0, m1)
        return

    r4_auto_unblock(m0)

    # R1 心跳过期
    if (m0["hb_age"] or 0) > 180:
        for pid in w:
            kill(pid)
        start_daemon()
        time.sleep(8)
        rec("R1", "restart-daemon", "heartbeat stale %ss -> killed %d worker(s), restarted daemon" % (m0["hb_age"], len(w)), m0, metrics())
        return

    # R2 GPU 空转但有活
    if m0["gpu"] is not None and m0["gpu"] < 15 and act:
        if not w:
            start_daemon()
            rec("R2a", "start-daemon", "no worker while %d actionable" % len(act), m0, metrics())
        elif workers("mv_loop.py.+daemon"):
            # Daemon alive: an empty queue with a low GPU is the normal gap between two steps.
            rec("R2c", "observe", "daemon alive, queue empty (between steps / model load)", m0, m0)
        elif (m0["comfy_q"] or 0) <= 0:
            for pid in w:
                kill(pid)
            start_daemon()
            time.sleep(6)
            rec("R2b", "restart-daemon", "only sweeps alive but comfy queue empty -> restart as daemon", m0, metrics())
        else:
            rec("R2c", "observe", "queue busy, gpu low (model load/swap)", m0, m0)
        return

    # R6 显存塌陷（诊断，不动手）
    if m0["vram"] is not None and m0["vram"] < 4000 and act:
        rec("R6", "diagnose", "vram collapsed (model evicted between jobs)", m0, m0)
        return

    rec("OK", "noop", "healthy: gpu=%s vram=%s comfy_q=%s cpu=%s hb=%s" %
        (m0["gpu"], m0["vram"], m0["comfy_q"], m0["cpu"], m0["hb_age"]), m0, m0)


if __name__ == "__main__":
    main()
