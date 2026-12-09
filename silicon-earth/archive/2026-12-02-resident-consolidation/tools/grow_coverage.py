# -*- coding: utf-8 -*-
"""grow_coverage · 推进世界直到覆盖率达标（分块推进，最多 N 天）

用法：python tools/grow_coverage.py [--target 30] [--max-days 400]
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PY = sys.executable


def cov():
    p = subprocess.run([PY, "tools/check_coverage.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return p.returncode == 0, (p.stdout or "").strip()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    target = 30.0
    if "--target" in sys.argv:
        target = float(sys.argv[sys.argv.index("--target") + 1])
    max_days = 400
    if "--max-days" in sys.argv:
        max_days = int(sys.argv[sys.argv.index("--max-days") + 1])

    ok, line = cov()
    if ok:
        print("已经达标：" + line)
        return 0

    spent = 0
    while spent < max_days:
        step = min(100, max_days - spent)
        p = subprocess.run([PY, "tools/advance.py", str(step)], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            print("✗ 推进失败\n" + (p.stdout or "")[-300:])
            return 1
        spent += step
        ok, line = cov()
        print(f"推进 {spent} 天 · {line}")
        if ok:
            return 0
    print(f"✗ 推进 {max_days} 天后仍未达标（目标 {target:.0f}%）")
    return 1


if __name__ == "__main__":
    sys.exit(main())
