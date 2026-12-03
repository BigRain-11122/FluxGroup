# -*- coding: utf-8 -*-
"""m-p1-resident · 本地 CPU 深压测机（fuzz lab）

目的：把这台多核机器的空闲 CPU 变成质量资产。随机世界对账（stress.py 的不变量 +
九种坏数据负控 + 推演确定性 + 并发只读一致）是最适合并行烧 CPU 的活——纯本地计算，
不碰网络、不调模型、真实数据只读。

架构：
  · N 个独立 worker 进程，每个吃 1 个逻辑核的忙活（不同种子 → 不同随机世界）；
  · 每个 worker = stress.py --minutes <剩余时长> --seed <base+i> --report <json>；
  · 主进程只监督与聚合，任何 worker 一失败立即整体 rc=1（并把失败详情打出来）；
  · 报告与日志全部落 data/behavior/fuzz_lab/（派生区，不进 git，随时可删）。

跑法：
  python modules/m-p1-resident/tests/fuzz_lab.py                      # 短程演示（默认 2 分钟）
  python modules/m-p1-resident/tests/fuzz_lab.py --minutes 240        # 夜间长压 4 小时
  python modules/m-p1-resident/tests/fuzz_lab.py --workers 12 --minutes 240 --base-seed 99

安全边界（不许破）：
  · 真实 data/ 只读（worker 内部沿用 stress.py 的临时目录纪律）；
  · 默认 workers = 逻辑核 - 8，给系统/编辑器/其他会话留足余量；
  · 停止即杀进程树，不留孤儿；重跑覆盖旧报告。
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
STRESS = os.path.join(HERE, "stress.py")
LAB_DIR = os.path.join(MODULE, "data", "behavior", "fuzz_lab")
PY = sys.executable


def default_workers():
    n = os.cpu_count() or 8
    return max(2, n - 8)          # 32 逻辑核 → 24 上限；再被调用方可压低


def one_round_report(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=default_workers())
    ap.add_argument("--minutes", type=float, default=2.0)
    ap.add_argument("--base-seed", type=int, default=7)
    ap.add_argument("--people", type=int, default=400)
    ap.add_argument("--days", type=int, default=600)
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()

    os.makedirs(LAB_DIR, exist_ok=True)
    workers = max(1, a.workers)
    print("深压测机：%d worker · %.1f 分钟 · 基种子 %d · 每世界 %d 人/%d 天"
          % (workers, a.minutes, a.base_seed, a.people, a.days))

    procs, reports = [], []
    t0 = time.time()
    for i in range(workers):
        rep = os.path.join(LAB_DIR, "worker_%02d.json" % i)
        log = os.path.join(LAB_DIR, "worker_%02d.log" % i)
        reports.append(rep)
        # 每个 worker 的世界规模随种子变化，探索不同区间
        people = a.people + (i % 4) * 150
        days = a.days + (i % 3) * 200
        cmd = [PY, STRESS, "--seed", str(a.base_seed * 100 + i),
               "--rounds", "100000", "--minutes", str(a.minutes + 0.5),
               "--people", str(people), "--days", str(days),
               "--threads", str(a.threads), "--real-sweeps", "0",
               "--report", rep]
        procs.append((i, subprocess.Popen(cmd, stdout=open(log, "w", encoding="utf-8"),
                                          stderr=subprocess.STDOUT), rep))
    print("已启动 %d 个 worker，日志在 %s" % (workers, LAB_DIR))

    deadline = t0 + a.minutes * 60 + 90   # 给 worker 自身预算收尾的宽限
    failed = []
    while any(p.poll() is None for _, p, _ in procs) and time.time() < deadline:
        time.sleep(5)
    for i, p, rep in procs:
        if p.poll() is None:              # 超宽限仍活着：杀
            p.kill()
            failed.append((i, "超时无退出，已终止"))
        elif p.returncode != 0:
            failed.append((i, "rc=%d，见 worker_%02d.log" % (p.returncode, i)))

    total_rounds = 0
    total_fails = 0
    for i, rep in enumerate(reports):
        r = one_round_report(rep)
        if r:
            total_rounds += r.get("rounds_done", 0)
            total_fails += len(r.get("fails", []))
    summary = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "workers": workers, "minutes": a.minutes, "base_seed": a.base_seed,
        "rounds_total": total_rounds, "fail_rounds": total_fails,
        "worker_failures": ["w%d:%s" % (i, msg) for i, msg in failed],
        "wall_seconds": round(time.time() - t0, 1),
    }
    with open(os.path.join(LAB_DIR, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)

    print("完成：%d worker · 合计 %d 轮随机世界 · 失败轮 %d · worker 异常 %d · 用时 %.0fs"
          % (workers, total_rounds, total_fails, len(failed), time.time() - t0))
    for line in summary["worker_failures"]:
        print("  ✗ " + line)
    return 1 if (failed or total_fails) else 0


if __name__ == "__main__":
    sys.exit(main())
