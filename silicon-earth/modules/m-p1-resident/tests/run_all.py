# -*- coding: utf-8 -*-
"""居民模块全量测试入口：单测 → 数据闸 → 高强度压测。

跑法：
  python modules/m-p1-resident/tests/run_all.py            # 标准强度
  python modules/m-p1-resident/tests/run_all.py --quick    # 快速（2 轮小世界）
  python modules/m-p1-resident/tests/run_all.py --rounds 20 --people 500 --days 800

判定：任何一层失败即 rc=1。真实数据只读。
"""
import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
CLI = os.path.join(MODULE, "cli.py")
PY = sys.executable

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def stage(name, argv):
    print("\n" + "=" * 60)
    print("▶ " + name)
    print("=" * 60, flush=True)
    t0 = time.time()
    rc = subprocess.call([PY] + argv)
    dt = time.time() - t0
    print("◀ %s rc=%d (%.1fs)" % (name, rc, dt), flush=True)
    return name, rc, dt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--rounds", type=int, default=None)
    ap.add_argument("--people", type=int, default=None)
    ap.add_argument("--days", type=int, default=None)
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args()

    rounds = a.rounds if a.rounds is not None else (2 if a.quick else 5)
    people = a.people if a.people is not None else (80 if a.quick else 200)
    days = a.days if a.days is not None else (120 if a.quick else 300)
    threads = a.threads if a.threads is not None else 8
    seed = a.seed if a.seed is not None else 1

    stress_args = [os.path.join(HERE, "stress.py"),
                   "--rounds", str(rounds), "--people", str(people),
                   "--days", str(days), "--threads", str(threads),
                   "--seed", str(seed)]

    stages = [
        ("规则单测", [os.path.join(HERE, "test_rules.py")]),
        ("跨度时效", [os.path.join(HERE, "test_span.py")]),
        ("记忆单测", [os.path.join(HERE, "test_memory.py")]),
        ("关系单测", [os.path.join(HERE, "test_bonds.py")]),
        ("行为派生", [os.path.join(HERE, "test_behavior.py")]),
        ("CLI 冒烟", [os.path.join(HERE, "test_cli.py")]),
        ("快照契约", [os.path.join(HERE, "test_snapshot.py")]),
        ("包装闸", [os.path.join(HERE, "test_packaging.py")]),
        ("原子写回归", [os.path.join(HERE, "test_atomic.py")]),
        ("世界内核三动作与幂等", [os.path.join(HERE, "test_world_core.py")]),
        ("数据与规格闸", [CLI, "selftest"]),
        ("高强度压测", stress_args),
    ]

    results = []
    for name, argv in stages:
        results.append(stage(name, argv))

    print("\n" + "=" * 60)
    print("总表")
    print("=" * 60)
    bad = 0
    for name, rc, dt in results:
        print("  %-12s %s  (%.1fs)" % (name, "PASS" if rc == 0 else "FAIL", dt))
        bad += 0 if rc == 0 else 1
    total = sum(dt for _, _, dt in results)
    print("  %-12s %.1fs" % ("总耗时", total))
    print("")
    if bad:
        print("结果：%d 层失败" % bad)
        return 1
    print("结果：全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
