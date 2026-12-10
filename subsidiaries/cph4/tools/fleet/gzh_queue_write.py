#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_queue_write.py — 排队等算力，空了就写（不杀别人的活）。

CEO 2026-11-29「持续 继续」＋「上 9b 可以让别人线暂停让路」。
但让路只该影响"下一拍要不要开新活"，不该腰斩正在跑的训练。
所以这里的做法是**等而不是抢**：
  · 每 60 秒看一眼租约持有者与内存/swap；
  · 租约空出来（或持有者不是 train）就立刻出稿；
  · 一直等不到就按 --max-min 退出，并把原因写进日志，绝不假称"写过"。

每 60 秒打印一次心跳，避免被外层工具当成无输出杀掉。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_queue_write.py --slug "土星-..." --topic "土星：..." --max-min 120
退出码：0 已出稿 / 3 等不到算力 / 1 出稿失败
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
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
LEASE = os.path.join(ROOT, ".codely-cli", "state", "subsidiaries", "compute", "lease.json")


def holder():
    try:
        d = json.load(open(LEASE, encoding="utf-8"))
        return d.get("owner") or "?"
    except Exception:
        return ""


def swap_gb():
    try:
        out = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True,
                             text=True, timeout=5).stdout
        import re
        m = re.search(r"used\s*=\s*([\d.]+)M", out)
        return round(float(m.group(1)) / 1024, 1) if m else 0.0
    except Exception:
        return 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--topic", required=True)
    ap.add_argument("--kind", default="short", choices=["short", "long"])
    ap.add_argument("--max-min", type=int, default=120)
    a = ap.parse_args()
    t0 = time.time()
    while (time.time() - t0) / 60 < a.max_min:
        who = holder()
        sw = swap_gb()
        left = int(a.max_min - (time.time() - t0) / 60)
        print("[等] 持有者=%s｜swap %.1fGB｜剩余 %d 分钟" % (who or "空闲", sw, left), flush=True)
        if who in ("", "gzh"):
            break
        time.sleep(60)
    else:
        print("[等] 超时：%d 分钟内一直拿不到算力（持有者=%s）" % (a.max_min, holder()), flush=True)
        return 3
    print("[写] 租约空了，开始出稿：%s" % a.topic, flush=True)
    p = subprocess.run([sys.executable, os.path.join(HERE, "gzh_pipeline.py"),
                        "--slug", a.slug, "--topic", a.topic, "--kind", a.kind],
                       capture_output=True, text=True, timeout=1800)
    out = (p.stdout or "") + (p.stderr or "")
    print(out[-2500:], flush=True)
    print("[完] rc=%d" % p.returncode, flush=True)
    return p.returncode


if __name__ == "__main__":
    sys.exit(main())
