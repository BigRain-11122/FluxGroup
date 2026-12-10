#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hub.py — 本机自媒体总控（tick 式调度，不常驻、不弹窗）。

设计（为什么这么写）：
  - **不常驻**：每次 tick 只做一次调度并退出，由计划任务每 3 分钟唤起。
    常驻 daemon 在 CLI/计划任务被杀时会连坐死掉（历史判例），tick 式没有这个问题。
  - **零控制台**：子进程一律用 pythonw 拉起 run_job.py（无 console），
    绝不 spawn powershell/cmd 弹窗。
  - **三道并行**：gpu(1)/cpu(3)/io(2)。GPU 独占，CPU/IO 在同一 tick 内并行铺满，
    饿不着也不会互抢（烧批时 GPU 满、CPU 仍在剪/编/转）。
  - **科学排满**：OPEN 任务按 prio 降序 + 依赖就绪 + 车道空位挑选；
    排不满时如实写 IDLE 原因，绝不造假活。

任务卡（queue.jsonl，一行一 JSON）：
  {id, title, line, lane, cmd, cwd, deliverable, deps:[id...], prio, timeout_s, note}

用法：
  python hub.py tick      # 调度一次（计划任务调这个）
  python hub.py status    # 打印看板
  python hub.py add       # 从 jobs/seed.jsonl 追加任务
Exit: 0 正常运行；1 有守卫阻止（pause/comfy 不在）
"""
import argparse
import json
import os
import socket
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
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "lanes.json"), encoding="utf-8"))
STATE = os.path.join(ROOT, CFG["paths"]["state_dir"])
QUEUE = os.path.join(STATE, "queue.jsonl")
STATEJSON = os.path.join(STATE, "state.json")
BOARD = os.path.join(STATE, "BOARD.md")
RECEIPTS = os.path.join(STATE, "receipts")
LOGS = os.path.join(STATE, "logs")

PYW = r"C:\Users\Dasheng\AppData\Local\Programs\Python\Python313\pythonw.exe"


# ---------------- 基础 ----------------
def ensure_dirs():
    for d in (STATE, RECEIPTS, LOGS):
        os.makedirs(d, exist_ok=True)


def load_queue():
    rows = []
    if os.path.exists(QUEUE):
        for line in open(QUEUE, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def save_queue(rows):
    tmp = QUEUE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, QUEUE)


def load_state():
    if os.path.exists(STATEJSON):
        try:
            return json.load(open(STATEJSON, encoding="utf-8"))
        except Exception:
            pass
    return {"running": {}, "last_tick": None, "ticks": 0}


def save_state(st):
    tmp = STATEJSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATEJSON)


# ---------------- 守卫 ----------------
def pid_alive(pid):
    try:
        out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"],
                             capture_output=True, text=True, timeout=15).stdout
        return str(pid) in out
    except Exception:
        return False


def port_open(p):
    s = socket.socket()
    s.settimeout(0.8)
    try:
        return s.connect_ex(("127.0.0.1", p)) == 0
    finally:
        s.close()


def comfy_alive():
    return any(port_open(p) for p in CFG["guards"]["comfy_ports"])


def is_paused():
    f = CFG["guards"]["pause_flag"]
    if not os.path.exists(f):
        return False
    try:
        txt = open(f, encoding="utf-8", errors="replace").read().strip().lower()
        return "paused" in txt
    except Exception:
        return False


def free_ram_gb():
    import ctypes

    class MS(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    m = MS()
    m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 1e9


def free_vram_mb():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=15).stdout.strip().splitlines()
        return int(out[0].strip()) if out else 0
    except Exception:
        return 0



def comfy_free():
    """请 ComfyUI 卸载模型腾显存（BOARD 里会显示是否触发）。"""
    import urllib.request
    for p in CFG["guards"]["comfy_ports"]:
        try:
            req = urllib.request.Request(
                "http://127.0.0.1:%d/free" % p, data=b'{"unload_models":true,"free_memory":true}',
                headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=20).read()
            return p
        except Exception:
            continue
    return None

# ---------------- 调度 ----------------
def finalize(rows, st):
    """回收已结束的任务：有回执→按结果落状态；无回执且进程死→判失败。"""
    changed = False
    for jid, info in list(st["running"].items()):
        rp = os.path.join(RECEIPTS, jid + ".json")
        if os.path.exists(rp):
            try:
                rec = json.load(open(rp, encoding="utf-8"))
            except Exception:
                rec = {}
            for r in rows:
                if r["id"] == jid:
                    r["state"] = "DONE" if rec.get("ok") else "FAILED"
                    r["rc"] = rec.get("rc")
                    r["seconds"] = rec.get("seconds")
                    r["finished_at"] = rec.get("finished_at")
                    if r["state"] == "FAILED":
                        r["fails"] = int(r.get("fails", 0)) + 1
                    changed = True
            st["running"].pop(jid, None)
            changed = True
            continue
        # 没有回执：看进程是否还活着
        if not pid_alive(info["pid"]):
            elapsed = time.time() - info["started"]
            if elapsed > 20:                      # 给 pythonw 一点启动时间
                for r in rows:
                    if r["id"] == jid:
                        r["state"] = "FAILED"
                        r["rc"] = "no-receipt"
                        r["fails"] = int(r.get("fails", 0)) + 1
                        changed = True
                st["running"].pop(jid, None)
                changed = True
    return changed


def deps_ok(job, by_id):
    for d in job.get("deps") or []:
        if (by_id.get(d) or {}).get("state") != "DONE":
            return False
    return True


def lane_free(lane, st):
    cap = CFG["lanes"][lane]["concurrency"]
    used = sum(1 for jid, inf in st["running"].items() if inf["lane"] == lane)
    return used < cap


def spawn(job):
    logp = os.path.join(LOGS, job["id"] + ".hub.log")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    with open(logp, "ab") as lf:
        p = subprocess.Popen(
            [PYW, os.path.join(HERE, "run_job.py"), "--job", job["id"]],
            cwd=ROOT, env=env, stdout=lf, stderr=lf,
            creationflags=0x08000000,          # CREATE_NO_WINDOW
            close_fds=True,
        )
    return p.pid


def tick():
    ensure_dirs()
    rows = load_queue()
    st = load_state()
    by_id = {r["id"]: r for r in rows}
    st["ticks"] = int(st.get("ticks", 0)) + 1
    st["last_tick"] = time.strftime("%Y-%m-%dT%H:%M:%S")

    finalize(rows, st)

    paused = is_paused()
    comfy = comfy_alive()
    ram = free_ram_gb()
    vram = free_vram_mb()

    started = []
    for lane in ("gpu", "io", "cpu"):          # GPU 优先占坑
        while lane_free(lane, st):
            cands = [r for r in rows
                     if r.get("state") == "OPEN" and r.get("lane") == lane
                     and deps_ok(r, by_id)
                     and int(r.get("fails", 0)) < 3]
            if not cands:
                break
            cands.sort(key=lambda r: (-int(r.get("prio", 5)), r["id"]))
            job = cands[0]

            cfg = CFG["lanes"][lane]
            if cfg.get("respect_pause") and paused:
                job["blocked_reason"] = "machine paused（CEO 用机让路）"
                break
            if cfg.get("needs_comfy") and not comfy:
                job["blocked_reason"] = "ComfyUI 未监听（8188/8189 都不通）"
                break
            if lane == "gpu" and vram < int(cfg.get("needs_vram_mb", 0)):
                port = comfy_free()
                time.sleep(2)
                vram2 = free_vram_mb()
                if vram2 >= int(cfg["needs_vram_mb"]):
                    vram = vram2
                else:
                    job["blocked_reason"] = ("显存不足 free=%dMB < %dMB（已请求 ComfyUI /free@%s）"
                                             % (vram2, cfg["needs_vram_mb"], port))
                    break
            if ram < float(CFG["guards"]["min_free_ram_gb"]):
                job["blocked_reason"] = "内存不足 free=%.1fGB" % ram
                break

            job["blocked_reason"] = ""
            job["state"] = "RUNNING"
            job["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            pid = spawn(job)
            st["running"][job["id"]] = {"pid": pid, "lane": lane, "started": time.time()}
            started.append(job["id"])

    save_queue(rows)
    save_state(st)
    write_board(rows, st, paused, comfy, ram, vram)
    print("TICK ok started=%s running=%d paused=%s comfy=%s ram=%.1fG vram=%dM"
          % (started or "none", len(st["running"]), paused, comfy, ram, vram))
    return 0


# ---------------- 看板 ----------------
def write_board(rows, st, paused, comfy, ram, vram):
    from collections import Counter
    cnt = Counter(r.get("state", "OPEN") for r in rows)
    lane_slots = {l: (sum(1 for i in st["running"].values() if i["lane"] == l), c["concurrency"])
                  for l, c in CFG["lanes"].items()}

    L = []
    L.append("# 本机自媒体总控 · 看板")
    L.append("")
    L.append("更新时间：%s　｜　第 %d 次 tick" % (st["last_tick"], st.get("ticks", 0)))
    L.append("")
    L.append("## 环境闸")
    L.append("")
    L.append("| 项 | 状态 |")
    L.append("|---|---|")
    L.append("| CEO 用机让路 | %s |" % ("**已暂停**（GPU 全让路）" if paused else "正常"))
    L.append("| ComfyUI | %s |" % ("在线" if comfy else "**离线**（GPU 车道停摆）"))
    L.append("| 内存空闲 | %.1f GB |" % ram)
    L.append("| 显存空闲 | %d MB |" % vram)
    L.append("")
    L.append("## 车道")
    L.append("")
    L.append("| 车道 | 占用 | 运行中 |")
    L.append("|---|---|---|")
    for l, (used, cap) in lane_slots.items():
        names = [j for j, i in st["running"].items() if i["lane"] == l]
        L.append("| %s | %d/%d | %s |" % (l, used, cap, "、".join(names) or "—"))
    L.append("")
    L.append("## 队列（%s）" % "　".join("%s=%d" % (k, cnt.get(k, 0))
                                      for k in ("OPEN", "RUNNING", "DONE", "FAILED")))
    L.append("")
    L.append("| 优先级 | 任务 | 线 | 道 | 状态 | 说明 |")
    L.append("|---:|---|---|---|---|---|")
    order = {"RUNNING": 0, "OPEN": 1, "FAILED": 2, "DONE": 3}
    for r in sorted(rows, key=lambda x: (order.get(x.get("state"), 9), -int(x.get("prio", 5)))):
        if r.get("state") in ("DONE",) and len([x for x in rows if x.get("state") == "DONE"]) > 12:
            continue
        L.append("| %s | %s | %s | %s | %s | %s |"
                 % (r.get("prio", 5), r.get("title", r["id"]), r.get("line", ""),
                    r.get("lane", ""), r.get("state", ""),
                    (r.get("blocked_reason") or r.get("note") or "").replace("|", "/")))
    L.append("")
    L.append("## 最近回执")
    L.append("")
    recs = []
    if os.path.isdir(RECEIPTS):
        for f in sorted(os.listdir(RECEIPTS))[-8:]:
            try:
                recs.append(json.load(open(os.path.join(RECEIPTS, f), encoding="utf-8")))
            except Exception:
                pass
    L.append("| 任务 | 结果 | 耗时 | 产物 |")
    L.append("|---|---|---:|---|")
    for r in reversed(recs):
        L.append("| %s | %s | %ss | %s |"
                 % (r.get("id"), "OK" if r.get("ok") else "FAIL(rc=%s)" % r.get("rc"),
                    r.get("seconds"), "有" if r.get("deliverable_found") else "—"))
    L.append("")
    L.append("*由 hub.py 自动生成，勿手改。*")
    open(BOARD, "w", encoding="utf-8").write("\n".join(L))


def status():
    ensure_dirs()
    st = load_state()
    print(open(BOARD, encoding="utf-8").read() if os.path.exists(BOARD) else "尚无看板，先跑 tick")
    return 0


def add_from_seed():
    ensure_dirs()
    seed = os.path.join(HERE, "jobs", "seed.jsonl")
    rows = load_queue()
    have = {r["id"] for r in rows}
    n = 0
    for line in open(seed, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        j = json.loads(line)
        if j["id"] in have:
            continue
        j.setdefault("state", "OPEN")
        j.setdefault("fails", 0)
        rows.append(j)
        n += 1
    save_queue(rows)
    print("ADDED %d jobs, queue=%d" % (n, len(rows)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tick", "status", "add"])
    a = ap.parse_args()
    if a.cmd == "tick":
        return tick()
    if a.cmd == "status":
        return status()
    return add_from_seed()


if __name__ == "__main__":
    sys.exit(main())
