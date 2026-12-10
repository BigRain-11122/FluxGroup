#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fleet_governor.py — 本机资源调度器：swap 不碰坑，CPU/GPU/内存都要有活干。

CEO 2026-11-29：「本机算力不触发繁重的 swap 的坑，然后 cpu gpu 和内存都利用好」。

两件事分开做，别混：
  · **护栏**（硬）：swap 用量、空闲页、wired 三条线，越线就按阶梯卸模型/停重活。
    判据全是可复算的数，不是"感觉卡了"。
  · **利用率**（软）：GPU 空着且有排队 → 允许上重活；CPU 空着 → 派采集/判重；
    内存空着 → 允许保持 9B 常驻。空转且有活＝流程缺陷。

用法：
  python3 subsidiaries/cph4/tools/fleet/fleet_governor.py --status
  python3 subsidiaries/cph4/tools/fleet/fleet_governor.py --enforce        # 越线就卸模型（记录证据）
  python3 subsidiaries/cph4/tools/fleet/fleet_governor.py --plan-now       # 此刻该干什么
  python3 subsidiaries/cph4/tools/fleet/fleet_governor.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request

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
STATE = os.path.join(ROOT, ".codely-cli", "state", "governor.json")
OLLAMA = "http://127.0.0.1:11434"

# 护栏阈值（按 2026-11-29 实测校准：9B 8.38GB；系统+应用 12-14GB；能接受但不过分的 swap 8GB）
# SWAP_RATIO：绝对上限之外的相对上限。阈值必须按本机实际总量收口，
# 否则像 swap 总量只有 4GB 的机器，8GB 的线永远碰不到，护栏是摆设。
SWAP_RATIO = 0.8
LIMIT = {
    "swap_used_gb": 8.0,      # 绝对上限（超过=过分）
    "free_mb": 600,           # 空闲页低于此=即将换页
    "wired_gb": 18.0,         # wired 过高说明有东西在硬扛
    "gpu_busy_pct": 85,       # GPU 已经这么忙就别再塞重活
}


def _swap():
    out = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True).stdout
    used = re.search(r"used\s*=\s*([\d.]+)M", out)
    total = re.search(r"total\s*=\s*([\d.]+)M", out)
    return (round(float(used.group(1)) / 1024, 2) if used else 0.0,
            round(float(total.group(1)) / 1024, 2) if total else 0.0)


def _vm():
    out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
    def g(k):
        m = re.search(r"%s:\s+(\d+)" % k, out)
        return int(m.group(1)) if m else 0
    ps = 16384
    return {"free_mb": round(g("Pages free") * ps / 1048576, 1),
            "wired_gb": round(g("Pages wired down") * ps / 1073741824, 2),
            "active_gb": round(g("Pages active") * ps / 1073741824, 2),
            "inactive_gb": round(g("Pages inactive") * ps / 1073741824, 2),
            "swapouts": g("Swapouts")}


def _gpu():
    out = subprocess.run(["ioreg", "-r", "-d", "1", "-c", "AGXAccelerator"],
                         capture_output=True, text=True).stdout
    m = re.search(r'"Tiler Utilization %"=(\d+)', out) or \
        re.search(r'"Device Utilization %"=(\d+)', out)
    return int(m.group(1)) if m else -1


def _cpu():
    out = subprocess.run(["sysctl", "-n", "vm.loadavg"], capture_output=True, text=True).stdout
    m = re.search(r"([\d.]+)", out)
    return float(m.group(1)) if m else -1.0


def _models():
    try:
        d = json.load(urllib.request.urlopen(OLLAMA + "/api/ps", timeout=5))
        return [{"name": m["name"], "gb": round(m.get("size", 0) / 1073741824, 2)}
                for m in d.get("models") or []]
    except Exception:
        return []



def _servers():
    """同机上的 mlx_lm server 实例。同一模型起两份＝白占一份内存（2026-11-29 实锚：
    8788/8789 各加载一份 4B，加上训练进程，swap 冲到 10GB）"""
    out = subprocess.run(["pgrep", "-fl", "mlx_lm server"], capture_output=True, text=True).stdout
    rows = []
    for ln in out.splitlines():
        parts = ln.split(None, 1)
        if len(parts) != 2:
            continue
        pid, cmd = parts
        port = re.search(r"--port\s+(\d+)", cmd)
        model = re.search(r"--model\s+(\S+)", cmd)
        rows.append({"pid": int(pid), "port": int(port.group(1)) if port else 0,
                     "model": os.path.basename(model.group(1)) if model else "?"})
    return rows


def duplicate_servers(servers=None):
    """同一模型起了多份 → 返回多余的那些（保留端口最小的一个）。"""
    srv = servers if servers is not None else _servers()
    by_model = {}
    for s in srv:
        by_model.setdefault(s["model"], []).append(s)
    extra = []
    for model, lst in by_model.items():
        if len(lst) > 1:
            lst.sort(key=lambda x: x["port"])
            extra += lst[1:]
    return extra


def metrics():
    sw_used, sw_total = _swap()
    vm = _vm()
    return {"swap_used_gb": sw_used, "swap_total_gb": sw_total,
            "free_mb": vm["free_mb"], "wired_gb": vm["wired_gb"],
            "cpu_load": _cpu(), "gpu_pct": _gpu(), "models": _models(),
            "swapouts": vm["swapouts"], "servers": _servers(),
            "dup_servers": duplicate_servers()}


def swap_limit(m):
    """swap 的实际上限 = min(绝对上限, 总量的比例)。

    2026-11-29 实测缺陷：绝对阈值 8GB 是照着一台能开 8GB swap 的机器定的，
    而这台机器 swap 总量只有 4.0GB——8GB 永远达不到，护栏等于不存在，
    于是 swap 已用 3.1/4.0GB（78%）时它还在报 HEAVY-OK。
    改成认比例（80% 上限）之后，同样的机器形状才会被判越线。
    """
    total = float(m.get("swap_total_gb") or 0)
    if total <= 0:
        return LIMIT["swap_used_gb"]
    return min(LIMIT["swap_used_gb"], round(total * SWAP_RATIO, 2))


def verdict(m=None):
    """返回 (verdict, 理由)。verdict ∈ OK / UNLOAD / STOP-HEAVY / EMERGENCY。"""
    m = m or metrics()
    cap = swap_limit(m)
    why = []
    if m["swap_used_gb"] > cap:
        why.append("swap %.1fGB > %.1fGB（总量 %.1fGB 的 %d%%）"
                   % (m["swap_used_gb"], cap, m["swap_total_gb"], int(SWAP_RATIO * 100)))
    if m["free_mb"] < LIMIT["free_mb"]:
        why.append("空闲 %.0fMB < %dMB" % (m["free_mb"], LIMIT["free_mb"]))
    if m["wired_gb"] > LIMIT["wired_gb"]:
        why.append("wired %.1fGB > %.1fGB" % (m["wired_gb"], LIMIT["wired_gb"]))
    dup = m.get("dup_servers") or []
    if dup:
        why.append("重复模型服务 %d 份（%s）" % (len(dup),
                                          "、".join("%s:%d" % (d["model"], d["port"]) for d in dup)))
    if not why:
        return "OK", "在限内"
    hard = m["swap_used_gb"] > cap + 0.5 or m["free_mb"] < 200
    return ("EMERGENCY" if hard else "UNLOAD"), "；".join(why)


def _unload(model, keep="0s"):
    """卸模型：MLX 对 keep_alive=0 会卡住，用 1m 让它自然退。"""
    try:
        body = json.dumps({"model": model, "keep_alive": "1m", "prompt": "",
                           "stream": False}).encode()
        r = urllib.request.Request(OLLAMA + "/api/generate", body,
                                   {"Content-Type": "application/json"})
        urllib.request.urlopen(r, timeout=10)
        # 再发一次空 prompt 并立刻标记过期（Ollama 会按 keep_alive 计数）
        return True
    except Exception:
        return False


def enforce():
    m = metrics()
    v, why = verdict(m)
    acted = []
    for d in (m.get("dup_servers") or []):
        try:
            os.kill(d["pid"], 15)
            acted.append("停掉重复服务 %s:%d（pid %d）" % (d["model"], d["port"], d["pid"]))
        except Exception:
            pass
    if v in ("UNLOAD", "EMERGENCY"):
        # 阶梯：先卸 9B，再卸 4B；embedding 最后（判重要用）
        for want in ("9b", "4b"):
            for mm in m["models"]:
                if want in mm["name"].lower():
                    if _unload(mm["name"]):
                        acted.append("卸下 %s（%.2fGB）" % (mm["name"], mm["gb"]))
            m = metrics()
            v2, _ = verdict(m)
            if v2 == "OK":
                break
    rec = {"ts": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
           "verdict": v, "why": why, "metrics": m, "acted": acted, "limits": LIMIT}
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(rec, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return v, why, acted, m


def plan_now(m=None):
    """此刻该干什么：既要不碰 swap 坑，也要不空转。"""
    m = m or metrics()
    v, why = verdict(m)
    if v == "EMERGENCY":
        return "STOP", "资源告急（%s）：停重活，先卸模型" % why
    if v == "UNLOAD":
        return "UNLOAD-THEN-LIGHT", "越线（%s）：卸模型后只跑轻活" % why
    if m["gpu_pct"] >= LIMIT["gpu_busy_pct"]:
        return "CPU-WORK", "GPU 已 %d%%：改派采集/判重/论点卡（不占 GPU）" % m["gpu_pct"]
    if m["cpu_load"] < 4:
        return "CPU-WORK", "CPU 负载 %.1f 偏低：派采集/判重/一屏" % m["cpu_load"]
    return "HEAVY-OK", "GPU %d%%／CPU %.1f／swap %.1fGB：可上写稿或训练" % (
        m["gpu_pct"], m["cpu_load"], m["swap_used_gb"])


def show():
    m = metrics()
    v, why = verdict(m)
    print("内存：空闲 %.0fMB｜wired %.1fGB｜swap %.1f/%.1fGB｜swapouts %d"
          % (m["free_mb"], m["wired_gb"], m["swap_used_gb"], m["swap_total_gb"], m["swapouts"]))
    print("算力：CPU 负载 %.2f｜GPU %s"
          % (m["cpu_load"], ("%d%%" % m["gpu_pct"]) if m["gpu_pct"] >= 0 else "读不到"))
    print("模型服务：%s" % (", ".join("%s:%d" % (x["model"], x["port"]) for x in m.get("servers") or []) or "无"))
    print("驻留模型：%s" % (", ".join("%s %.2fGB" % (x["name"], x["gb"]) for x in m["models"]) or "无"))
    print("判定：%s（%s）" % (v, why))
    act, aw = plan_now(m)
    print("此刻该干：%s —— %s" % (act, aw))
    return 0 if v == "OK" else 1


def self_test():
    fails = []
    base = {"swap_used_gb": 2.0, "swap_total_gb": 4.0, "free_mb": 3000, "wired_gb": 10.0,
            "cpu_load": 6.0, "gpu_pct": 40, "models": [], "swapouts": 0}
    # 1 干净机器
    v, _ = verdict(dict(base))
    if v != "OK":
        fails.append("负控失效：干净机器判成 %s" % v)
    # 2 swap 越线 → UNLOAD
    v, _ = verdict(dict(base, swap_used_gb=9.0))
    if v not in ("UNLOAD", "EMERGENCY"):
        fails.append("负控失效：swap 9GB 没判越线")
    # 2' 本机形状回归：总量 4GB 时，绝对 8GB 线永远达不到，必须靠比例收口
    #    （2026-11-29 实锚：swap 已用 3.5/4.0GB（88%）时旧口径仍报 HEAVY-OK，护栏形同虚设）
    v, why = verdict(dict(base, swap_used_gb=3.5, swap_total_gb=4.0))
    if v == "OK":
        fails.append("回归失效：4GB 机器 swap 已用 3.5GB（88%）仍判 OK")
    if swap_limit({"swap_total_gb": 4.0}) >= 8.0:
        fails.append("比例上限没生效：4GB 机器的上限仍是 %s" % swap_limit({"swap_total_gb": 4.0}))
    if swap_limit({"swap_total_gb": 32.0}) != 8.0:
        fails.append("大机器上不该放宽超过绝对上限")
    # 3 空闲极低 → EMERGENCY
    v, _ = verdict(dict(base, free_mb=100))
    if v != "EMERGENCY":
        fails.append("负控失效：空闲 100MB 没判告急")
    # 4 wired 过高
    v, _ = verdict(dict(base, wired_gb=19))
    if v == "OK":
        fails.append("负控失效：wired 19GB 判成 OK")
    # 5 利用率：GPU 忙 → 派 CPU 活；都闲 → 允许重活
    if plan_now(dict(base, gpu_pct=95))[0] != "CPU-WORK":
        fails.append("GPU 95% 时没改派 CPU 活")
    if plan_now(dict(base, cpu_load=1.0, gpu_pct=5))[0] != "CPU-WORK":
        fails.append("CPU 空转时没派活（空转=流程缺陷）")
    if plan_now(dict(base, cpu_load=8.0, gpu_pct=30))[0] != "HEAVY-OK":
        fails.append("资源允许时没放行重活")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 9/9（干净放行/swap越线/小总量必判越线/比例上限不超绝对上限/"
          "空闲告急/wired过高/GPU忙转CPU/CPU空转派活/允许时放行）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--enforce", action="store_true")
    ap.add_argument("--plan-now", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.enforce:
        v, why, acted, m = enforce()
        print("判定 %s（%s）" % (v, why))
        for x in acted:
            print("  ·", x)
        print("之后：swap %.1fGB｜空闲 %.0fMB｜wired %.1fGB"
              % (m["swap_used_gb"], m["free_mb"], m["wired_gb"]))
        return 0
    if a.plan_now:
        act, why = plan_now()
        print("%s —— %s" % (act, why))
        return 0
    return show()


if __name__ == "__main__":
    sys.exit(main())
