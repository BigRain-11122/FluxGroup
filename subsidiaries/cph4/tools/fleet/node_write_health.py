#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""node_write_health.py - 区分「推不上来」和「没干活」。

为什么（2026-11-11 实锚）：bm-a 领先 32 个提交、reset 卡连失败、连兜底的 node/<机>
分支都推不上，但它确实在执行任务、产出文件——活全留在本地。主控只看到「ahead 在涨」，
分不清是"机器在干活但推不回来"还是"机器没动"。
回执文件写入是 git 推送成功的直接证据：有在跑的卡、却没有新回执 = 写链路断了。

2026-11-14 通道迁移：判据原来读 queue-receipts/（旧链路，2723 份在库、每跑一张卡提交一次，
是各机分叉的燃料）与 PRODUCTION-QUEUE.jsonl（11-11 已退役归档）。现改为 v3 通道：
回执看 rt/<station>/receipts/，"谁在跑"看 rt/<station>/queue.jsonl 分片。
旧目录只保留历史、不再新增，因此也不再作为判据。

用法：python3 subsidiaries/cph4/tools/fleet/node_write_health.py [--minutes 40] [--json]
Exit: 0 全健康 / 2 有节点写链路可疑
"""
import argparse
import glob
import json
import os
import sys
import time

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
F = os.path.join(ROOT, "subsidiaries", "cph4", "fleet")
NODES = ("bm-a", "bm-b", "bm-c")
# 节点 → 工位。同一映射另有 fleet_control.STATION_OF / night_plan.NODE2ST /
# master_patrol.NODE 三处副本（已知技术债：四写一改就得四处同步）。
NODE2ST = {"bm-a": "delivery", "bm-b": "audio", "bm-c": "visual",
           "bm-d": "brain", "bm-m": "control"}


def _live_rows():
    """当前执行面 = rt/<station>/queue.jsonl 五片（读不到才回落旧队列）。"""
    rows = []
    try:
        import station_shards as _ss
        for st in _ss.STATIONS:
            rows += _ss.read_queue(st)
        if rows:
            return rows
    except Exception:
        pass
    try:
        for ln in open(os.path.join(F, "PRODUCTION-QUEUE.jsonl"), encoding="utf-8"):
            ln = ln.strip()
            if ln:
                rows.append(json.loads(ln))
    except Exception:
        pass
    return rows


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=int, default=40)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rows = _live_rows()
    cutoff = time.time() - a.minutes * 60
    out = []
    for n in NODES:
        # 该工位分片目录下窗口内的任何回执：能出现在这里 = 这台机写成并推上来了。
        rec = [p for p in glob.glob(os.path.join(F, "rt", NODE2ST.get(n, "control"),
                                                 "receipts", "*.json"))
               if os.path.getmtime(p) >= cutoff]
        running = [r["id"] for r in rows if r.get("owner") == n and r.get("state") == "RUNNING"]
        last = max((os.path.getmtime(p) for p in rec), default=0)
        age_h = round((time.time() - last) / 3600, 1) if last else None
        # 2026-11-11：原来"没在跑"也报"正常"，把 bm-b（不可达、零回执）算成健康。
        # 三态：可疑=有在跑无回执；未知=无在跑也无回执（可能空闲也可能哑了）；正常=窗口内有回执。
        if (not rec) and running:
            status = "SUSPECT"
        elif not rec:
            status = "UNKNOWN"
        else:
            status = "OK"
        out.append({"node": n, "receipts_in_window": len(rec), "running": len(running),
                    "last_receipt_age_h": age_h, "status": status,
                    "write_suspect": status == "SUSPECT"})
    bad = [x["node"] for x in out if x["write_suspect"]]
    unknown = [x["node"] for x in out if x["status"] == "UNKNOWN"]
    if a.json:
        print(json.dumps({"suspect": bad, "nodes": out}, ensure_ascii=False))
    else:
        print("[write-health] 窗口 %d 分钟 · 可疑=%s" % (a.minutes, bad or "无"))
        for x in out:
            print("  %-5s 回执 %2d · 在跑 %2d · 最近回执 %s · %s" % (
                x["node"], x["receipts_in_window"], x["running"],
                ("%.1fh" % x["last_receipt_age_h"]) if x.get("last_receipt_age_h") is not None else "无",
                {"OK": "正常", "SUSPECT": "写链路可疑", "UNKNOWN": "未知(无在跑/无回执)"}[x["status"]]))
    if bad:
        return 2
    if unknown:
        return 0          # 未知不报警，只在屏幕上标出来，避免把"空闲"当故障


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
